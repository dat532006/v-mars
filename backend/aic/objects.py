"""Object-detection soft-boost index (A6, Tier-1 data).

BTC ships per-keyframe Faster R-CNN (OpenImages V4) detections under
``objects/<video_id>/<n>.json``, one JSON file per keyframe. Verified against
real shipped data (3 sample videos, 176/162/446 files): ``n`` is the same
1-indexed ordinal as the ``n`` column of ``map-keyframes/<video>.csv`` and
the filename is ``{n:03d}.json`` — 3-digit, 1-indexed. This differs from the
BTC PDF's own example (``0000.json``, 4-digit, 0-indexed), so this loader
parses ``int(stem)`` rather than assuming a fixed zero-pad width or offset.

Schema per file (100 raw detections, mostly low-confidence, string-encoded
numbers — a quirk of the TensorFlow Object Detection export format the PDF
points to)::

    detection_scores:          list[str]  stringified floats, e.g. "0.87"
    detection_class_entities:  list[str]  human-readable label, e.g. "Person"
    detection_class_names:     list[str]  OpenImages mid, e.g. "/m/01g317"
    detection_class_labels:    list[str]  numeric label id
    detection_boxes:           list[[y1, x1, y2, x2]]  normalized 0-1

Like metadata (see ``retrieval.py`` module docstring), object labels are a
**soft boost only** — never a hard filter, so a low-confidence or absent
detection can never remove the correct answer from the candidate pool.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_OBJECTS_DIR = Path("data/objects-aic25-b1/objects")
DEFAULT_OBJECTS_INDEX_PATH = Path("data/aic_corpus/objects.jsonl")

DEFAULT_MIN_SCORE = 0.3
DEFAULT_TOP_N = 10


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _objects_meta_path(jsonl_path: Path) -> Path:
    """Sibling integrity-manifest path for a compiled ``objects.jsonl``.

    ``objects.jsonl`` -> ``objects.meta.json``, next to it. Deliberately a
    separate file from the corpus's own ``meta.json`` (P0-05 residual, see
    docs/Reports/Round1/Problem.md): objects.jsonl has its own build step
    (``pipelines/build_aic_objects.py``) and its own refresh cadence — a
    corpus rebuild does not rebuild it, so coupling its hash into the
    corpus's meta.json would make every objects-only update also require
    touching the corpus artifact just to keep the recorded hash honest.
    """
    return jsonl_path.with_suffix(".meta.json")


def write_objects_meta(jsonl_path: Path | str, meta_path: Path | str | None = None) -> dict:
    """Write/refresh the integrity manifest for a compiled ``objects.jsonl``.

    Records sha256 + row/video counts; ``ObjectIndex.load`` verifies this
    fail-closed by default. Called automatically by ``build_objects_jsonl``/
    ``build_objects_jsonl_from_manifest`` after every write, so the normal
    build path always leaves a matching manifest behind. Call this directly
    to backfill a manifest for an ``objects.jsonl`` that predates the
    integrity gate (e.g. one restored from a backup/Drive copy) — that is
    exactly what closed the P0-05 residual gap for the batch-1 artifact.
    """
    jsonl_path = Path(jsonl_path)
    meta_path = Path(meta_path) if meta_path is not None else _objects_meta_path(jsonl_path)
    index = ObjectIndex.load(jsonl_path, verify_hash=False)
    meta = {
        "objects_sha256": _sha256(jsonl_path),
        "n_rows": len(index),
        "n_videos": len(index.videos_covered),
    }
    meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")
    return meta


def parse_object_labels(
    data: dict,
    min_score: float = DEFAULT_MIN_SCORE,
    top_n: int = DEFAULT_TOP_N,
) -> tuple[str, ...]:
    """Filter+sort one keyframe's raw detections into up to ``top_n`` labels.

    Keeps detections with ``score >= min_score``, sorted best-first,
    deduplicated by label text (the same object class can appear multiple
    times at different boxes). Malformed/non-numeric scores are skipped
    rather than raised, since the source is BTC-provided data outside our
    control.
    """
    scores = data.get("detection_scores") or []
    entities = data.get("detection_class_entities") or []

    scored: list[tuple[float, str]] = []
    for score_raw, label in zip(scores, entities):
        try:
            score = float(score_raw)
        except (TypeError, ValueError):
            continue
        if score >= min_score and label:
            scored.append((score, str(label).strip()))
    scored.sort(key=lambda p: p[0], reverse=True)

    labels: list[str] = []
    for _, label in scored:
        if label not in labels:
            labels.append(label)
        if len(labels) >= top_n:
            break
    return tuple(labels)


@dataclass(frozen=True)
class ObjectIndex:
    """Compiled ``(video_id, n) -> filtered label tuple`` lookup.

    Built once by ``pipelines/build_aic_objects.py`` from the raw per-
    keyframe JSON (177k+ small files — too slow to read at query time) and
    loaded back here as a flat in-memory dict.
    """

    labels: dict[tuple[str, int], tuple[str, ...]]
    videos_covered: frozenset[str]

    def __len__(self) -> int:
        return len(self.labels)

    def get(self, video_id: str, n: int) -> tuple[str, ...]:
        return self.labels.get((video_id, n), ())

    @classmethod
    def load(
        cls, path: Path | str = DEFAULT_OBJECTS_INDEX_PATH, *, verify_hash: bool = True
    ) -> ObjectIndex:
        """Load a compiled index; tolerates a missing file (empty index).

        Objects are optional Tier-1 data (strategy doc §7) — a query pipeline
        must run identically with or without them, just without the boost. A
        missing *file* is therefore fine (empty index, no error). A *stale*
        file is not: ``pipelines/build_aic_objects.py`` writes a sibling
        ``objects.meta.json`` recording sha256 + row/video counts, and this
        verifies it by default — the P0-05 residual gap this closes is a
        detection getting silently attributed to the wrong keyframe because
        ``objects.jsonl`` was overwritten/truncated/swapped without anyone
        noticing (same failure class the corpus's own hash check guards
        against). Pass ``verify_hash=False`` only to inspect a legacy
        artifact that predates this gate, or one you are about to re-manifest
        with ``write_objects_meta``.
        """
        path = Path(path)
        if not path.exists():
            return cls(labels={}, videos_covered=frozenset())

        if verify_hash:
            meta_path = _objects_meta_path(path)
            if not meta_path.exists():
                raise ValueError(
                    f"{path}: no integrity manifest ({meta_path.name}) -- this objects.jsonl "
                    "predates the hash-verification gate (P0-05 residual) or was copied in "
                    "without one. Run backend.aic.objects.write_objects_meta(path) to backfill "
                    "a manifest for a trusted file, or pass verify_hash=False to inspect it "
                    "unverified."
                )
            recorded = json.loads(meta_path.read_text(encoding="utf-8"))
            actual_sha256 = _sha256(path)
            if recorded.get("objects_sha256") != actual_sha256:
                raise ValueError(
                    f"{path}: sha256 mismatch against {meta_path.name} "
                    f"(recorded {recorded.get('objects_sha256')!r}, actual {actual_sha256!r}) "
                    "-- the file changed since the manifest was written. Rebuild with "
                    "pipelines/build_aic_objects.py or refresh via write_objects_meta if the "
                    "change is trusted."
                )

        labels: dict[tuple[str, int], tuple[str, ...]] = {}
        videos: set[str] = set()
        with path.open(encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                data = json.loads(line)
                key = (data["video_id"], int(data["n"]))
                labels[key] = tuple(data["labels"])
                videos.add(data["video_id"])

        if verify_hash:
            n_rows, n_videos = len(labels), len(videos)
            if recorded.get("n_rows") != n_rows or recorded.get("n_videos") != n_videos:
                raise ValueError(
                    f"{path}: row/video count mismatch against {meta_path.name} "
                    f"(manifest says {recorded.get('n_rows')} rows/{recorded.get('n_videos')} "
                    f"videos, file has {n_rows} rows/{n_videos} videos) -- same content hash but "
                    "different parsed shape is not expected; treat as untrusted and rebuild."
                )

        return cls(labels=labels, videos_covered=frozenset(videos))
