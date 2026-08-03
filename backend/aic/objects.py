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

import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_OBJECTS_DIR = Path("data/objects-aic25-b1/objects")
DEFAULT_OBJECTS_INDEX_PATH = Path("data/aic_corpus/objects.jsonl")

DEFAULT_MIN_SCORE = 0.3
DEFAULT_TOP_N = 10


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
    def load(cls, path: Path | str = DEFAULT_OBJECTS_INDEX_PATH) -> ObjectIndex:
        """Load a compiled index; tolerates a missing file (empty index).

        Objects are optional Tier-1 data (strategy doc §7) — a query pipeline
        must run identically with or without them, just without the boost.
        """
        path = Path(path)
        if not path.exists():
            return cls(labels={}, videos_covered=frozenset())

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
        return cls(labels=labels, videos_covered=frozenset(videos))
