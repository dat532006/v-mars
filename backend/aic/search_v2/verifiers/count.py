"""Instance-level Count verifier for bounded official frames.

The verifier consumes only a :class:`VerifierRequestV1` and the detection
source injected into its :class:`VerifierContext`.  It never imports the corpus
or retrieval service.  A count can be asserted only when the payload already
contains a machine-readable concept, operator and integer value; Phase 1B's
current literal-only quantity markers therefore abstain rather than being
reparsed here.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from backend.aic.search_v2.interfaces import OfficialFrameRefV1, VerifierRequestV1
from backend.aic.search_v2.verifiers.framework import (
    REASON_BOUND_EXHAUSTED,
    REASON_EVIDENCE_INSUFFICIENT,
    REASON_NO_EVIDENCE,
    VerifierContext,
    abstain_result,
    contradicted_result,
    supported_result,
)

COUNT_VERIFIER_VERSION = "count-verifier-v1"
COUNT_LABEL_MAP_VERSION = "openimages-count-label-map-v1"
MAX_DETECTIONS_PER_FRAME = 100
COUNT_OPERATORS = frozenset({"==", ">=", ">", "<=", "<"})

# Every accepted concept is explicit. Unknown text is never fuzzy-matched or
# translated at runtime; extending this table is an authority change with a
# version bump and tests.
COUNT_LABEL_MAP_V1: Mapping[str, str] = MappingProxyType(
    {
        "hat": "Hat",
        "person": "Person",
        "mũ": "Hat",
        "người": "Person",
        "nón": "Hat",
    }
)


@dataclass(frozen=True)
class CountConstraint:
    detector_label: str
    operator: str
    value: int


def detector_label_for_concept(concept: object) -> str | None:
    """Map one structured concept through the locked, auditable table."""
    if not isinstance(concept, str) or not concept.strip():
        return None
    return COUNT_LABEL_MAP_V1.get(concept.strip().casefold())


def _parse_constraints(
    request: VerifierRequestV1,
) -> tuple[tuple[CountConstraint, ...] | None, str]:
    raw = request.payload.get("quantity_constraints")
    if isinstance(raw, (str, bytes)) or not isinstance(raw, Sequence) or not raw:
        return None, REASON_EVIDENCE_INSUFFICIENT
    if len(raw) > request.bounds.max_clues_per_video:
        return None, REASON_BOUND_EXHAUSTED

    parsed: list[CountConstraint] = []
    for item in raw:
        if not isinstance(item, Mapping):
            return None, REASON_EVIDENCE_INSUFFICIENT
        detector_label = detector_label_for_concept(item.get("concept"))
        operator = item.get("operator")
        value = item.get("value")
        if detector_label is None or operator not in COUNT_OPERATORS:
            return None, REASON_EVIDENCE_INSUFFICIENT
        if type(value) is not int or value < 0:
            return None, REASON_EVIDENCE_INSUFFICIENT
        parsed.append(
            CountConstraint(
                detector_label=detector_label,
                operator=operator,
                value=value,
            )
        )
    return tuple(parsed), "OK"


def _compare(actual: int, operator: str, expected: int) -> bool:
    if operator == "==":
        return actual == expected
    if operator == ">=":
        return actual >= expected
    if operator == ">":
        return actual > expected
    if operator == "<=":
        return actual <= expected
    if operator == "<":
        return actual < expected
    return False


def _box(item: Any) -> tuple[float, float, float, float] | None:
    try:
        values = tuple(float(value) for value in item.box)
    except (AttributeError, TypeError, ValueError):
        return None
    if len(values) != 4 or not all(math.isfinite(value) for value in values):
        return None
    y1, x1, y2, x2 = values
    if not (0.0 <= y1 <= y2 <= 1.0 and 0.0 <= x1 <= x2 <= 1.0):
        return None
    return values


def _iou(left: Any, right: Any) -> float | None:
    left_box = _box(left)
    right_box = _box(right)
    if left_box is None or right_box is None:
        return None
    ly1, lx1, ly2, lx2 = left_box
    ry1, rx1, ry2, rx2 = right_box
    intersection_h = max(0.0, min(ly2, ry2) - max(ly1, ry1))
    intersection_w = max(0.0, min(lx2, rx2) - max(lx1, rx1))
    intersection = intersection_h * intersection_w
    left_area = (ly2 - ly1) * (lx2 - lx1)
    right_area = (ry2 - ry1) * (rx2 - rx1)
    union = left_area + right_area - intersection
    return 0.0 if union <= 0.0 else intersection / union


def _valid_detections(raw: Sequence[Any], min_score: float) -> tuple[tuple[Any, ...], bool]:
    valid: list[Any] = []
    has_parseable_detection = False
    for item in raw:
        label = getattr(item, "label", None)
        score = getattr(item, "score", None)
        if not isinstance(label, str) or not label:
            continue
        try:
            number = float(score)
        except (TypeError, ValueError):
            continue
        if not math.isfinite(number):
            continue
        has_parseable_detection = True
        if number >= min_score:
            valid.append(item)
    return tuple(valid), has_parseable_detection


def _count_instances(
    detections: Sequence[Any],
    detector_label: str,
    iou_merge: float,
) -> int | None:
    matching = [item for item in detections if item.label == detector_label]
    if iou_merge == 1.0:
        return len(matching)

    kept: list[Any] = []
    for item in matching:
        overlaps: list[float] = []
        for existing in kept:
            overlap = _iou(item, existing)
            if overlap is None:
                return None
            overlaps.append(overlap)
        if any(overlap > iou_merge for overlap in overlaps):
            continue
        kept.append(item)
    return len(kept)


def _frame_key(frame: OfficialFrameRefV1) -> tuple[str, int, int | None, str | None, int | None]:
    return (
        frame.video_id,
        frame.frame_idx,
        frame.official_n,
        frame.source_video_id,
        frame.source_n,
    )


def _evidence_for_frame(
    request: VerifierRequestV1,
    frame: OfficialFrameRefV1,
) -> tuple[str, ...]:
    key = _frame_key(frame)
    return tuple(item.evidence_id for item in request.evidence if _frame_key(item.frame) == key)


def _unique(values: Sequence[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(values))


@dataclass(frozen=True)
class CountVerifier:
    """Compare explicit quantity constraints against instance detections."""

    min_score: float
    iou_merge: float = 1.0
    verifier_type: str = field(default="count", init=False)
    verifier_version: str = field(default=COUNT_VERIFIER_VERSION, init=False)

    def __post_init__(self) -> None:
        if not math.isfinite(self.min_score) or not 0.0 <= self.min_score <= 1.0:
            raise ValueError("min_score must lie in [0, 1]")
        if not math.isfinite(self.iou_merge) or not 0.0 <= self.iou_merge <= 1.0:
            raise ValueError("iou_merge must lie in [0, 1]")

    def verify(self, request: VerifierRequestV1, context: VerifierContext):
        if request.verifier_type != self.verifier_type:
            raise ValueError("CountVerifier received a non-count request")
        if not request.evidence or not request.frames or context.detections is None:
            return abstain_result(
                request,
                reason_code=REASON_NO_EVIDENCE,
                verifier_version=self.verifier_version,
            )

        constraints, reason = _parse_constraints(request)
        if constraints is None:
            return abstain_result(
                request,
                reason_code=reason,
                verifier_version=self.verifier_version,
            )

        supporting_ids: list[str] = []
        contradicting_ids: list[str] = []
        supporting_frames: list[OfficialFrameRefV1] = []
        contradicting_frames: list[OfficialFrameRefV1] = []
        missing = False

        for frame in request.frames:
            if frame.official_n is None:
                missing = True
                continue
            raw = context.detections.get(request.video_id, frame.official_n)
            if not raw:
                missing = True
                continue
            if len(raw) > MAX_DETECTIONS_PER_FRAME:
                return abstain_result(
                    request,
                    reason_code=REASON_BOUND_EXHAUSTED,
                    verifier_version=self.verifier_version,
                )
            detections, has_parseable_detection = _valid_detections(raw, self.min_score)
            if not has_parseable_detection:
                missing = True
                continue
            evidence_ids = _evidence_for_frame(request, frame)
            if not evidence_ids:
                missing = True
                continue

            frame_satisfies = True
            frame_missing = False
            for constraint in constraints:
                actual = _count_instances(
                    detections,
                    constraint.detector_label,
                    self.iou_merge,
                )
                if actual is None:
                    missing = True
                    frame_missing = True
                    frame_satisfies = False
                    break
                if not _compare(actual, constraint.operator, constraint.value):
                    frame_satisfies = False
            if frame_satisfies:
                supporting_frames.append(frame)
                supporting_ids.extend(evidence_ids)
            elif not frame_missing:
                contradicting_frames.append(frame)
                contradicting_ids.extend(evidence_ids)

        if supporting_ids:
            return supported_result(
                request,
                supporting_evidence_ids=_unique(supporting_ids),
                contradicting_evidence_ids=_unique(contradicting_ids),
                confidence=1.0,
                verifier_version=self.verifier_version,
                frames=tuple(supporting_frames),
            )
        if missing:
            return abstain_result(
                request,
                reason_code=REASON_NO_EVIDENCE,
                verifier_version=self.verifier_version,
                contradicting_evidence_ids=_unique(contradicting_ids),
            )
        if contradicting_ids:
            return contradicted_result(
                request,
                contradicting_evidence_ids=_unique(contradicting_ids),
                confidence=1.0,
                verifier_version=self.verifier_version,
                frames=tuple(contradicting_frames),
            )
        return abstain_result(
            request,
            reason_code=REASON_EVIDENCE_INSUFFICIENT,
            verifier_version=self.verifier_version,
        )


__all__ = [
    "COUNT_LABEL_MAP_V1",
    "COUNT_LABEL_MAP_VERSION",
    "COUNT_OPERATORS",
    "COUNT_VERIFIER_VERSION",
    "MAX_DETECTIONS_PER_FRAME",
    "CountConstraint",
    "CountVerifier",
    "detector_label_for_concept",
]
