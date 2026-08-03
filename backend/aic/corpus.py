"""Corpus assembly — merge 873 per-video CLIP feature files into one searchable
matrix aligned with the keyframe map.

The provided ``clip-features-32/<video>.npy`` files are float16, one row per
keyframe, already L2-normalized (verified: ||v|| ~= 1.0). We stack them into a
single ``(N, 512)`` float32 matrix and a parallel row table so retrieval hits
map straight back to ``(video_id, ordinal n, official frame_id)``.

Shot grouping: BTC gives no shot boundaries, so we derive a lightweight
``shot_id`` per keyframe from adjacent-cosine similarity plus a time gap.
This feeds the 100-slot builder's dedupe step (answers in the same shot are the
same "vote" under the R@k max, so we must diversify across shots).

Artifacts are written under ``data/aic_corpus/`` (git-ignored):
    features.npy       float32 (N, 512), L2-normalized
    rows.parquet-less: rows.jsonl  (row -> video_id, n, frame_idx, pts_time, shot_id)
    meta.json          build metadata + integrity counts
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from backend.aic.keyframe_map import KeyframeMap

DEFAULT_FEATURES_DIR = Path("data/clip-features-32-aic25-b1/clip-features-32")
DEFAULT_CORPUS_DIR = Path("data/aic_corpus")

# Shot-grouping defaults. A new shot starts when adjacent-keyframe cosine drops
# below SHOT_COS_THRESHOLD or the time gap exceeds SHOT_TIME_GAP_S. Tunable.
SHOT_COS_THRESHOLD = 0.80
SHOT_TIME_GAP_S = 8.0


@dataclass
class CorpusRow:
    """One row of the corpus, aligned with feature matrix row index."""

    row: int
    video_id: str
    n: int
    frame_idx: int
    pts_time: float
    shot_id: int


def _assign_shots(
    features: np.ndarray,
    pts_times: list[float],
    cos_threshold: float,
    time_gap_s: float,
) -> list[int]:
    """Assign a per-video shot id to each keyframe (0-indexed within video)."""
    shot_ids: list[int] = []
    current = 0
    for i in range(len(pts_times)):
        if i == 0:
            shot_ids.append(0)
            continue
        cos = float(features[i] @ features[i - 1])
        gap = pts_times[i] - pts_times[i - 1]
        if cos < cos_threshold or gap > time_gap_s:
            current += 1
        shot_ids.append(current)
    return shot_ids


@dataclass
class Corpus:
    """In-memory corpus: feature matrix + aligned row table."""

    features: np.ndarray  # (N, 512) float32, L2-normalized
    rows: list[CorpusRow]

    def __len__(self) -> int:
        return len(self.rows)

    @property
    def dim(self) -> int:
        return int(self.features.shape[1])

    def search(self, query_vec: np.ndarray, top_k: int) -> list[tuple[int, float]]:
        """Cosine search: return ``(row, score)`` for the top_k rows.

        ``query_vec`` must be L2-normalized (encoder does this). Since corpus
        features are normalized, the dot product is cosine similarity.
        """
        scores = self.features @ query_vec.astype(np.float32)
        k = min(top_k, scores.shape[0])
        # argpartition for top-k, then sort just those.
        idx = np.argpartition(-scores, k - 1)[:k]
        idx = idx[np.argsort(-scores[idx])]
        return [(int(i), float(scores[i])) for i in idx]


def build_corpus(
    keyframe_map: KeyframeMap,
    features_dir: Path | str = DEFAULT_FEATURES_DIR,
    cos_threshold: float = SHOT_COS_THRESHOLD,
    time_gap_s: float = SHOT_TIME_GAP_S,
) -> Corpus:
    """Assemble the corpus matrix + row table from per-video npy files.

    Enforces the npy<->CSV alignment invariant (row count must match) so a
    silent misalignment can never corrupt the frame_id mapping.
    """
    features_dir = Path(features_dir)
    feature_blocks: list[np.ndarray] = []
    rows: list[CorpusRow] = []
    row_cursor = 0

    for video in keyframe_map.iter_videos():
        npy_path = features_dir / f"{video.video_id}.npy"
        if not npy_path.exists():
            raise FileNotFoundError(f"missing features for {video.video_id}: {npy_path}")
        block = np.load(npy_path).astype(np.float32)
        if block.shape[0] != len(video):
            raise ValueError(
                f"row mismatch for {video.video_id}: "
                f"npy has {block.shape[0]} rows, map-keyframes has {len(video)}"
            )
        # Defensive re-normalization after float16 -> float32.
        norms = np.linalg.norm(block, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        block = block / norms

        pts_times = [kf.pts_time for kf in video.keyframes]
        shot_ids = _assign_shots(block, pts_times, cos_threshold, time_gap_s)

        for local_i, kf in enumerate(video.keyframes):
            rows.append(
                CorpusRow(
                    row=row_cursor,
                    video_id=kf.video_id,
                    n=kf.n,
                    frame_idx=kf.frame_idx,
                    pts_time=kf.pts_time,
                    shot_id=shot_ids[local_i],
                )
            )
            row_cursor += 1
        feature_blocks.append(block)

    features = np.vstack(feature_blocks).astype(np.float32)
    return Corpus(features=features, rows=rows)


def save_corpus(corpus: Corpus, out_dir: Path | str = DEFAULT_CORPUS_DIR) -> dict:
    """Persist the corpus to disk; return the build metadata dict."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    np.save(out_dir / "features.npy", corpus.features)
    with (out_dir / "rows.jsonl").open("w", encoding="utf-8") as handle:
        for row in corpus.rows:
            handle.write(json.dumps(asdict(row), ensure_ascii=False) + "\n")
    meta = {
        "n_rows": len(corpus.rows),
        "dim": corpus.dim,
        "n_videos": len({r.video_id for r in corpus.rows}),
        "n_shots": len({(r.video_id, r.shot_id) for r in corpus.rows}),
        "dtype": str(corpus.features.dtype),
    }
    (out_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return meta


def load_corpus(corpus_dir: Path | str = DEFAULT_CORPUS_DIR) -> Corpus:
    """Load a previously built corpus from disk."""
    corpus_dir = Path(corpus_dir)
    features = np.load(corpus_dir / "features.npy").astype(np.float32)
    rows: list[CorpusRow] = []
    with (corpus_dir / "rows.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            data = json.loads(line)
            rows.append(CorpusRow(**data))
    return Corpus(features=features, rows=rows)


def concat_corpora(corpora: list[Corpus]) -> Corpus:
    """Merge multiple per-batch corpora into one, renumbering row indices.

    Raises if any ``video_id`` appears in more than one input corpus — video
    ids are assumed globally unique across AIC batches (batch 1 is
    ``L21_Vxxx``..``L30_Vxxx``; later batches are expected to use disjoint
    ranges). A collision here means two batches actually shipped the same
    video, which would silently corrupt every downstream frame_id lookup if
    merged naively rather than caught.
    """
    seen_videos: set[str] = set()
    for corpus in corpora:
        video_ids = {r.video_id for r in corpus.rows}
        dup = video_ids & seen_videos
        if dup:
            raise ValueError(f"video_id(s) present in more than one batch: {sorted(dup)}")
        seen_videos |= video_ids

    features = np.vstack([c.features for c in corpora]).astype(np.float32)

    rows: list[CorpusRow] = []
    row_cursor = 0
    for corpus in corpora:
        for r in corpus.rows:
            rows.append(
                CorpusRow(
                    row=row_cursor,
                    video_id=r.video_id,
                    n=r.n,
                    frame_idx=r.frame_idx,
                    pts_time=r.pts_time,
                    shot_id=r.shot_id,
                )
            )
            row_cursor += 1
    return Corpus(features=features, rows=rows)
