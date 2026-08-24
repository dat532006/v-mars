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

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from backend.aic.keyframe_map import KeyframeMap

DEFAULT_FEATURES_DIR = Path("data/clip-features-32-aic25-b1/clip-features-32")
DEFAULT_CORPUS_DIR = Path("data/aic_corpus")

# Bump when the on-disk corpus layout changes so a stale artifact fails loudly.
# v2 added the optional per-row batch_id (backward compatible: absent -> "").
CORPUS_SCHEMA_VERSION = 2


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _stale_corpus_error(corpus_dir: Path, problem: str) -> ValueError:
    """Build a fail-closed error that includes the supported recovery path."""
    return ValueError(
        f"{corpus_dir}: {problem}. Artifact predates corpus schema "
        f"v{CORPUS_SCHEMA_VERSION} or was not written by save_corpus; rebuild with "
        f"`py pipelines/build_aic_corpus.py --out {corpus_dir}` "
        f"(or inspect a legacy artifact with verify_hash=False)."
    )


# Shot-grouping defaults. A new shot starts when adjacent-keyframe cosine drops
# below SHOT_COS_THRESHOLD or the time gap exceeds SHOT_TIME_GAP_S. Tunable.
#
# WARNING: this cosine threshold is SPACE-SPECIFIC. 0.80 was tuned in the OpenAI
# CLIP space (dim 512), where it yields ~0.456 shots/frame (80 760 shots over the
# 177 321-frame batch-1 corpus). A re-embedded space has a different adjacent-
# cosine distribution, so the SAME 0.80 produces a different granularity:
# SigLIP2-so400m (dim 1152) packs adjacent frames tighter and gives only ~0.291
# shots/frame (51 642 shots) at 0.80 — ~1.6x coarser, which over-merges and makes
# the slot builder's diversify-across-shot dedupe far harsher for the so400m
# retriever. Measured effect (100 BTC VI queries, Track C'): re-shotting so400m to
# CLIP-parity granularity lifted Mean Final 0.2540 -> 0.2860. Use
# SHOT_COS_BY_EMBED_SPACE below (or scripts/aic_reshot_corpus.py --target-shots)
# when building/re-shotting a non-CLIP corpus; do NOT inherit 0.80 blindly.
SHOT_COS_THRESHOLD = 0.80
SHOT_TIME_GAP_S = 8.0

# Per-space thresholds that reproduce the CLIP ~0.456 shots/frame granularity.
# Empirically calibrated on batch-1 (177 321 frames) with SHOT_TIME_GAP_S=8.0.
SHOT_COS_BY_EMBED_SPACE = {
    "openai-clip-vit-b32": 0.80,
    "siglip2-so400m-patch14-384": 0.883,  # -> 80 776 shots; C' 0.2540 -> 0.2860
}

PRODUCTION_SHOT_RATIO_MIN = 0.40
PRODUCTION_SHOT_RATIO_MAX = 0.50


def production_shot_ratio(n_rows: int, n_shots: int) -> float:
    """Validate and return the production shot/frame granularity ratio."""
    if n_rows < 1:
        raise ValueError("n_rows must be positive")
    ratio = n_shots / n_rows
    if not PRODUCTION_SHOT_RATIO_MIN <= ratio <= PRODUCTION_SHOT_RATIO_MAX:
        raise ValueError(
            f"shot granularity {ratio:.4f} is outside production range "
            f"[{PRODUCTION_SHOT_RATIO_MIN:.2f}, {PRODUCTION_SHOT_RATIO_MAX:.2f}]"
        )
    return ratio


#: Frame count of the batch-1 corpus the thresholds above were calibrated on.
BATCH1_N_ROWS = 177321

#: Shot counts the calibrated thresholds produce on batch-1. The comment on
#: SHOT_COS_BY_EMBED_SPACE already carried these numbers; they are data here so a
#: corpus can be checked against the granularity its space is *supposed* to have.
#:
#: meta.json self-consistency is not enough on its own: a corpus built before the
#: space was calibrated hashes perfectly against its own meta and is still the
#: wrong granularity. so400m at the inherited CLIP 0.80 gives 51 642 shots, which
#: over-merges and measured worse (C' 0.2540 vs 0.2860) — see the WARNING above.
CALIBRATED_SHOTS_BATCH1 = {
    "openai-clip-vit-b32": 80760,
    "siglip2-so400m-patch14-384": 80776,
}


def shot_cos_threshold_for(embed_space: str) -> float:
    """Return the calibrated shot cosine threshold for an embedding space.

    Falls back to the CLIP-tuned default for unknown spaces, but a re-embedded
    corpus should be calibrated (scripts/aic_reshot_corpus.py --sweep) rather than
    inheriting 0.80 silently — see the WARNING on SHOT_COS_THRESHOLD.
    """
    return SHOT_COS_BY_EMBED_SPACE.get(embed_space, SHOT_COS_THRESHOLD)


def expected_shots_for(embed_space: str, n_rows: int) -> int | None:
    """Shots the calibrated threshold gives for ``embed_space`` on this corpus.

    ``None`` when there is nothing to compare against — an uncalibrated space, or
    a corpus that is not the batch-1 population the calibration was measured on.
    """
    if n_rows != BATCH1_N_ROWS:
        return None
    return CALIBRATED_SHOTS_BATCH1.get(embed_space)


@dataclass
class CorpusRow:
    """One row of the corpus, aligned with feature matrix row index."""

    row: int
    video_id: str
    n: int
    frame_idx: int
    pts_time: float
    shot_id: int
    batch_id: str = ""  # provenance; empty for single-batch / legacy artifacts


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


# Identifier for the embedding space the OpenAI CLIP ViT-B/32 corpus lives in.
# A legacy artifact (meta.json without ``embed_space``) is assumed to be this
# space, since that is what BTC ships — so the existing EN pipeline keeps working
# while the guard in scripts/aic_search.py starts catching cross-space searches
# once a re-embedded corpus (a different ``embed_space``) exists on disk.
LEGACY_EMBED_SPACE = "openai-clip-vit-b32"


@dataclass
class Corpus:
    """In-memory corpus: feature matrix + aligned row table.

    ``model_name``/``embed_space`` record which encoder produced ``features`` so
    a query encoded by a *different* text tower can be rejected before it
    silently searches the wrong embedding space (the failure class documented in
    backend/aic/encoder.py). Both default to empty for in-memory corpora built
    without provenance; ``load_corpus`` fills them from meta.json.
    """

    features: np.ndarray  # (N, dim) float32, L2-normalized
    rows: list[CorpusRow]
    model_name: str = ""
    embed_space: str = ""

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
    cos_threshold: float | None = None,
    time_gap_s: float = SHOT_TIME_GAP_S,
    batch_id: str = "",
    model_name: str = "",
    embed_space: str = "",
) -> Corpus:
    """Assemble the corpus matrix + row table from per-video npy files.

    Enforces the npy<->CSV alignment invariant (row count must match) so a
    silent misalignment can never corrupt the frame_id mapping. ``batch_id`` is
    stamped on every row for multi-batch provenance. ``model_name``/
    ``embed_space`` record which encoder produced ``features_dir`` (e.g. a
    re-embedded SigLIP 2 corpus) so a mismatched query tower can be rejected.

    ``cos_threshold`` defaults to the value calibrated for ``embed_space`` (see
    SHOT_COS_BY_EMBED_SPACE) rather than a fixed constant, so a re-embedded corpus
    is shot at its own granularity instead of silently inheriting the CLIP-tuned
    0.80. An unknown space falls back to 0.80 with a warning.
    """
    if cos_threshold is None:
        cos_threshold = shot_cos_threshold_for(embed_space)
        if embed_space and embed_space not in SHOT_COS_BY_EMBED_SPACE:
            print(
                f"[build_corpus] WARNING: embed_space {embed_space!r} has no calibrated shot "
                f"threshold; using the CLIP default {SHOT_COS_THRESHOLD}. Calibrate with "
                f"scripts/aic_reshot_corpus.py --sweep and add it to SHOT_COS_BY_EMBED_SPACE."
            )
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
                    batch_id=batch_id,
                )
            )
            row_cursor += 1
        feature_blocks.append(block)

    features = np.vstack(feature_blocks).astype(np.float32)
    return Corpus(features=features, rows=rows, model_name=model_name, embed_space=embed_space)


def save_corpus(corpus: Corpus, out_dir: Path | str = DEFAULT_CORPUS_DIR) -> dict:
    """Persist the corpus to disk; return the build metadata dict."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    features_path = out_dir / "features.npy"
    rows_path = out_dir / "rows.jsonl"
    np.save(features_path, corpus.features)
    with rows_path.open("w", encoding="utf-8") as handle:
        for row in corpus.rows:
            handle.write(json.dumps(asdict(row), ensure_ascii=False) + "\n")
    meta = {
        "schema_version": CORPUS_SCHEMA_VERSION,
        "n_rows": len(corpus.rows),
        "dim": corpus.dim,
        "n_videos": len({r.video_id for r in corpus.rows}),
        "n_shots": len({(r.video_id, r.shot_id) for r in corpus.rows}),
        "batches": sorted({r.batch_id for r in corpus.rows if r.batch_id}),
        "dtype": str(corpus.features.dtype),
        # Encoder provenance: which text-tower space this corpus must be queried
        # in. Empty is written as-is for a provenance-less in-memory corpus.
        "model_name": corpus.model_name,
        "embed_space": corpus.embed_space,
        "features_sha256": _sha256(features_path),
        "rows_sha256": _sha256(rows_path),
    }
    (out_dir / "meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return meta


def load_corpus(corpus_dir: Path | str = DEFAULT_CORPUS_DIR, *, verify_hash: bool = True) -> Corpus:
    """Load a previously built corpus, failing closed on any integrity violation.

    The load path is a trust boundary: a corrupt, stale, or mismatched artifact
    (features/rows out of sync, non-contiguous rows, duplicate identities, wrong
    dim/dtype) would silently mis-map every retrieval hit to the wrong original
    frame_id — the single worst failure mode in the pipeline (P0-05). Each check
    raises ``ValueError`` with a specific message rather than loading. Hash
    verification is on by default; pass ``verify_hash=False`` only to inspect a
    legacy artifact whose schema is not explicitly incompatible.
    """
    corpus_dir = Path(corpus_dir)
    features_path = corpus_dir / "features.npy"
    rows_path = corpus_dir / "rows.jsonl"
    meta_path = corpus_dir / "meta.json"

    features = np.load(features_path).astype(np.float32)
    if features.ndim != 2:
        raise ValueError(
            f"{features_path}: expected a 2-D feature matrix, got shape {features.shape}"
        )

    rows: list[CorpusRow] = []
    with rows_path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(CorpusRow(**json.loads(line)))
            except (json.JSONDecodeError, TypeError) as exc:
                raise ValueError(f"{rows_path}:{line_no}: invalid corpus row: {exc}") from exc

    # 1. feature/row count must match exactly (the mapping is index-aligned).
    if features.shape[0] != len(rows):
        raise ValueError(
            f"corpus artifact mismatch: features has {features.shape[0]} rows, "
            f"rows.jsonl has {len(rows)} ({corpus_dir})"
        )

    # 2. row field must be a contiguous 0..N-1 sequence (it indexes the matrix).
    for expected, row in enumerate(rows):
        if row.row != expected:
            raise ValueError(
                f"{rows_path}: row index not contiguous at line {expected + 1}: "
                f"got row={row.row}, expected {expected}"
            )

    # 3. no duplicate (video_id, n) identity — two frames claiming the same slot.
    identities = {(r.video_id, r.n) for r in rows}
    if len(identities) != len(rows):
        raise ValueError(f"{rows_path}: duplicate (video_id, n) identity in corpus rows")

    # 4. dim/count must match meta.json when present. These checks intentionally
    # precede the schema gate so an otherwise-obvious shape mismatch remains the
    # primary diagnosis for a legacy meta file.
    meta: dict | None = None
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        if meta.get("dim") is not None and int(meta["dim"]) != features.shape[1]:
            raise ValueError(
                f"corpus dim mismatch: meta says {meta['dim']}, features has {features.shape[1]}"
            )
        if meta.get("n_rows") is not None and int(meta["n_rows"]) != len(rows):
            raise ValueError(
                f"corpus n_rows mismatch: meta says {meta['n_rows']}, loaded {len(rows)}"
            )

    # 5. An explicit incompatible schema is never safe, even when the caller
    # skips the comparatively expensive file hashing.
    if meta is not None and meta.get("schema_version") is not None:
        if int(meta["schema_version"]) != CORPUS_SCHEMA_VERSION:
            raise _stale_corpus_error(
                corpus_dir,
                f"schema_version={meta['schema_version']} does not match "
                f"required schema_version={CORPUS_SCHEMA_VERSION}",
            )

    # 6. The verified production path requires complete build provenance.
    if verify_hash:
        if meta is None:
            raise _stale_corpus_error(corpus_dir, "missing meta.json")
        if meta.get("schema_version") is None:
            raise _stale_corpus_error(corpus_dir, "meta.json missing schema_version")
        for name, path in (("features_sha256", features_path), ("rows_sha256", rows_path)):
            recorded = meta.get(name)
            if not recorded:
                raise _stale_corpus_error(corpus_dir, f"meta.json missing {name}")
            if recorded != _sha256(path):
                raise _stale_corpus_error(path.parent, f"{path.name} sha256 mismatch ({name})")

    # Encoder provenance. A legacy artifact (no meta, or meta without an
    # ``embed_space``) predates re-embedding and is BTC's OpenAI CLIP corpus, so
    # default to LEGACY_EMBED_SPACE — the existing EN pipeline keeps searching it
    # unchanged, and the aic_search guard only bites once a re-embedded corpus
    # advertises a different space.
    model_name = (meta or {}).get("model_name") or ""
    embed_space = (meta or {}).get("embed_space") or LEGACY_EMBED_SPACE

    return Corpus(features=features, rows=rows, model_name=model_name, embed_space=embed_space)


def load_shot_map(corpus_dir: Path | str = DEFAULT_CORPUS_DIR) -> dict[tuple[str, int], int]:
    """``{(video_id, frame_idx): shot_id}`` for every row of a built corpus.

    Reads ``rows.jsonl`` only. :func:`load_corpus` would also pull in
    ``features.npy`` -- 817 MB for the so400m reshot corpus (177 321 x 1152
    float32) -- and the machines that fuse, centre and pack are not the machine
    that searches: the 4 GB box does all three and cannot hold that. Callers
    here need shot identity, never a feature vector, so the feature/row
    alignment checks ``load_corpus`` performs have nothing to protect. The
    counts in ``meta.json`` are still checked, because a rows file that
    disagrees with its own manifest is stale and would hand back somebody
    else's shot grouping without saying so.

    Same reasoning, and the same staleness check, as
    ``scripts/aic_center_in_shot.shot_centers``.

    One imprecision, stated rather than hidden: the corpus holds 614 rows whose
    ``(video_id, frame_idx)`` repeats an earlier row -- BTC ships the same frame
    index twice in a video when two keyframes round to it -- and 125 of those
    pairs sit in *different* shots. Keyed by identity, the last row wins. That
    is 0,07% of the map and only ever costs one slot of shot diversity, which is
    why this returns the cheap dict instead of a set-valued index.
    """
    corpus_dir = Path(corpus_dir)
    rows_path = corpus_dir / "rows.jsonl"
    if not rows_path.exists():
        raise ValueError(f"no corpus rows at {rows_path}")

    shot_map: dict[tuple[str, int], int] = {}
    shots: set[tuple[str, int]] = set()
    n_rows = 0
    with rows_path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
                shot_id = int(row["shot_id"])
                shot_map[(row["video_id"], int(row["frame_idx"]))] = shot_id
                shots.add((row["video_id"], shot_id))
            except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"{rows_path}:{line_no}: invalid corpus row: {exc}") from exc
            n_rows += 1

    meta_path = corpus_dir / "meta.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        for field, actual in (("n_rows", n_rows), ("n_shots", len(shots))):
            expected = meta.get(field)
            if expected is not None and int(expected) != actual:
                raise _stale_corpus_error(
                    corpus_dir, f"meta.json says {field}={expected}, rows.jsonl gives {actual}"
                )
    return shot_map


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

    # All batches must live in the same embedding space; merging features from
    # two different encoders would silently corrupt cosine search.
    spaces = {c.embed_space for c in corpora}
    if len(spaces) > 1:
        raise ValueError(
            f"cannot merge corpora from different embed_space values: {sorted(spaces)}"
        )
    embed_space = corpora[0].embed_space if corpora else ""
    model_name = corpora[0].model_name if corpora else ""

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
                    batch_id=r.batch_id,
                )
            )
            row_cursor += 1
    return Corpus(features=features, rows=rows, model_name=model_name, embed_space=embed_space)
