"""Instance-level detection evidence: every box, every score, nothing merged.

This is deliberately *not* :mod:`backend.aic.objects`.  ``ObjectIndex`` exists to
soft-boost retrieval, and to do that it deduplicates labels, keeps the top ten by
score and then discards the scores and boxes entirely.  That is the right shape
for a boost and the wrong shape for a verifier: once duplicate labels are merged
you can no longer count instances, and once boxes are gone you can no longer say
anything about where things are relative to each other.

So this module keeps what the other one throws away.  The source files already
ship roughly 100 detections per keyframe with a score and a normalized box each;
nothing new is computed here, it is simply not discarded.

Three rules follow from that, and each is a decision rather than an oversight:

* **No deduplication and no top-N.**  Three separate "Person" boxes are three
  people, and collapsing them to one label is exactly the bug that makes counting
  impossible.
* **``min_score`` belongs to the query, not the store.**  A threshold baked in at
  load time cannot be varied by a verifier that needs a different one, and cannot
  be measured against.
* **Missing data is not absence.**  An unknown ``(video_id, n)`` returns an empty
  tuple, and the caller must treat that as "I could not look", never as "there is
  nothing there".  A negation verifier that confuses the two reports a confident
  wrong answer, which is worse than reporting nothing.

Boxes keep the normalized ``[y1, x1, y2, x2]`` order the source ships.  They are
not converted to ``xywh`` here: a coordinate convention that changes halfway
through a pipeline is a defect that surfaces as slightly-wrong geometry rather
than as an error.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:  # pragma: no cover - typing only
    from backend.aic.frame_identity import AuthoritativeFrameResolver, MappedFrameIdentity

#: Source layout shipped by the organisers: one JSON per keyframe ordinal, in a
#: directory per video.  Same convention ``pipelines/build_aic_objects.py`` reads.
DEFAULT_RAW_DETECTIONS_DIR = Path("data/objects-aic25-b1/objects")

#: Compiled artifact.  Deliberately a different path from
#: ``objects.jsonl``: that file is production retrieval input and this module
#: must never write it.
DEFAULT_DETECTIONS_INDEX_PATH = Path("data/aic_corpus/detections.jsonl")

DETECTIONS_SCHEMA_VERSION = 1
DETECTIONS_VERSION = "aic-detections-v1"


class DetectionsError(ValueError):
    """A compiled detection artifact failed its own integrity check."""


@dataclass(frozen=True)
class Detection:
    """One detected instance, with the score and box the source shipped."""

    label: str
    score: float
    y1: float
    x1: float
    y2: float
    x2: float

    @property
    def box(self) -> tuple[float, float, float, float]:
        """Normalized ``(y1, x1, y2, x2)``, in the source's own order."""
        return (self.y1, self.x1, self.y2, self.x2)

    def to_record(self) -> dict[str, Any]:
        return {"label": self.label, "score": self.score, "box": list(self.box)}

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> Detection:
        y1, x1, y2, x2 = record["box"]
        return cls(
            label=record["label"],
            score=float(record["score"]),
            y1=float(y1),
            x1=float(x1),
            y2=float(y2),
            x2=float(x2),
        )


def _as_float(value: object) -> float | None:
    """Coerce one exported field to float, or ``None`` when it is unusable.

    Scores and box edges arrive as strings in the source export.  A malformed
    entry is skipped rather than raised on, matching
    :func:`backend.aic.objects.parse_object_labels`: the data comes from outside
    this repository and one bad row must not make a whole video unreadable.
    """
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def _as_box(value: object) -> tuple[float, float, float, float] | None:
    if not isinstance(value, Sequence) or isinstance(value, (str, bytes)) or len(value) != 4:
        return None
    edges = [_as_float(edge) for edge in value]
    if any(edge is None for edge in edges):
        return None
    y1, x1, y2, x2 = edges
    return (y1, x1, y2, x2)  # type: ignore[return-value]


def parse_detections(data: Mapping[str, Any]) -> tuple[Detection, ...]:
    """Parse one raw keyframe export into detections, in the order it ships.

    Order is preserved because the export is score-ordered and a verifier may
    legitimately care which detection came first.  Nothing is filtered, merged or
    truncated; a detection is dropped only when its score or box cannot be read
    at all, which would otherwise put a ``None`` where a float is required.
    """
    labels = data.get("detection_class_entities") or []
    scores = data.get("detection_scores") or []
    boxes = data.get("detection_boxes") or []

    detections: list[Detection] = []
    for label, raw_score, raw_box in zip(labels, scores, boxes):
        score = _as_float(raw_score)
        box = _as_box(raw_box)
        if score is None or box is None or not label:
            continue
        y1, x1, y2, x2 = box
        detections.append(
            Detection(label=str(label).strip(), score=score, y1=y1, x1=x1, y2=y2, x2=x2)
        )
    return tuple(detections)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def detections_meta_path(jsonl_path: Path | str) -> Path:
    """``detections.jsonl`` -> ``detections.meta.json``, next to it."""
    return Path(jsonl_path).with_suffix(".meta.json")


class DetectionStore:
    """``(video_id, n) -> tuple[Detection, ...]``, with nothing merged away.

    The key is the source identity ``(video_id, n)``.  ``frame_idx`` is not
    stored and is never derived here: it comes only from
    :meth:`resolve_frame`, which asks the authoritative resolver.  Computing it
    from ``n`` arithmetically is the exact mistake
    :mod:`backend.aic.frame_identity` exists to prevent.
    """

    def __init__(self, by_key: Mapping[tuple[str, int], tuple[Detection, ...]]) -> None:
        self._by_key = dict(by_key)

    def __len__(self) -> int:
        return len(self._by_key)

    @property
    def videos_covered(self) -> frozenset[str]:
        return frozenset(video_id for video_id, _ in self._by_key)

    def get(
        self,
        video_id: str,
        n: int,
        *,
        min_score: float | None = None,
    ) -> tuple[Detection, ...]:
        """Detections for one keyframe; empty when this key is not indexed.

        Empty means "not indexed", never "nothing is present in that frame". A
        caller that cannot tell the two apart must abstain.

        ``min_score`` filters this call only.  It is a query parameter because a
        threshold fixed at load time cannot be varied per verifier, and a count
        that silently depends on an invisible default cannot be reproduced.
        """
        found = self._by_key.get((video_id, n), ())
        if min_score is None:
            return found
        return tuple(item for item in found if item.score >= min_score)

    def resolve_frame(
        self,
        resolver: AuthoritativeFrameResolver,
        video_id: str,
        n: int,
    ) -> MappedFrameIdentity:
        """The only sanctioned way to turn ``(video_id, n)`` into a ``frame_idx``.

        Delegates to the authoritative resolver and lets
        :class:`~backend.aic.frame_identity.FrameIdentityError` propagate. An
        unresolvable ordinal must fail closed: guessing here would put a frame
        the organisers never shipped into a submission.
        """
        return resolver.resolve(video_id, n)

    @classmethod
    def from_raw_dir(
        cls,
        objects_dir: Path | str,
        *,
        videos: Iterable[str] | None = None,
    ) -> DetectionStore:
        """Build from the shipped ``<objects_dir>/<video_id>/<n>.json`` tree.

        Filenames are read with ``int(stem)`` so a zero-padded ``001.json`` and a
        bare ``1.json`` land on the same ordinal, matching the convention in
        ``pipelines/build_aic_objects.py``.  A missing directory yields an empty
        store rather than raising, because absent input is a reportable state
        here, not a crash.
        """
        objects_dir = Path(objects_dir)
        wanted = set(videos) if videos is not None else None
        by_key: dict[tuple[str, int], tuple[Detection, ...]] = {}
        if not objects_dir.is_dir():
            return cls(by_key)

        for video_dir in sorted(objects_dir.iterdir()):
            if not video_dir.is_dir():
                continue
            if wanted is not None and video_dir.name not in wanted:
                continue
            for json_path in sorted(video_dir.glob("*.json")):
                try:
                    n = int(json_path.stem)
                except ValueError:
                    continue  # unexpected filename: count nothing, guess nothing
                try:
                    data = json.loads(json_path.read_text(encoding="utf-8"))
                except (json.JSONDecodeError, OSError):
                    continue
                detections = parse_detections(data)
                if detections:
                    by_key[(video_dir.name, n)] = detections
        return cls(by_key)

    @classmethod
    def load(
        cls,
        path: Path | str = DEFAULT_DETECTIONS_INDEX_PATH,
        *,
        verify_hash: bool = True,
    ) -> DetectionStore:
        """Load a compiled artifact, checking its manifest by default.

        Fail-closed on a hash mismatch, the same posture ``ObjectIndex.load``
        takes: a detection index that silently disagrees with its manifest would
        make every verdict built on it unreproducible.
        """
        path = Path(path)
        if not path.is_file():
            return cls({})
        if verify_hash:
            meta_path = detections_meta_path(path)
            if meta_path.is_file():
                meta = json.loads(meta_path.read_text(encoding="utf-8"))
                actual = _sha256(path)
                if meta.get("detections_sha256") != actual:
                    raise DetectionsError(
                        f"{path} does not match {meta_path}: "
                        f"recorded {meta.get('detections_sha256')}, actual {actual}"
                    )

        by_key: dict[tuple[str, int], tuple[Detection, ...]] = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            by_key[(record["video_id"], int(record["n"]))] = tuple(
                Detection.from_record(item) for item in record["detections"]
            )
        return cls(by_key)

    def iter_records(self) -> Iterable[dict[str, Any]]:
        """Rows for the compiled artifact, ordered so a rebuild is byte-stable."""
        for video_id, n in sorted(self._by_key):
            yield {
                "video_id": video_id,
                "n": n,
                "detections": [item.to_record() for item in self._by_key[(video_id, n)]],
            }


def write_detections_meta(jsonl_path: Path | str) -> dict[str, Any]:
    """Write the integrity manifest beside a compiled ``detections.jsonl``.

    Modelled on :func:`backend.aic.objects.write_objects_meta`, and kept a
    separate file for the same reason: this artifact has its own build step and
    its own refresh cadence, so binding its hash into a neighbour's manifest
    would make every unrelated rebuild also have to touch this one.
    """
    jsonl_path = Path(jsonl_path)
    store = DetectionStore.load(jsonl_path, verify_hash=False)
    meta = {
        "schema_version": DETECTIONS_SCHEMA_VERSION,
        "detections_version": DETECTIONS_VERSION,
        "detections_sha256": _sha256(jsonl_path),
        "n_rows": len(store),
        "n_videos": len(store.videos_covered),
    }
    detections_meta_path(jsonl_path).write_text(
        json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return meta


__all__ = [
    "DEFAULT_DETECTIONS_INDEX_PATH",
    "DEFAULT_RAW_DETECTIONS_DIR",
    "DETECTIONS_SCHEMA_VERSION",
    "DETECTIONS_VERSION",
    "Detection",
    "DetectionStore",
    "DetectionsError",
    "detections_meta_path",
    "parse_detections",
    "write_detections_meta",
]
