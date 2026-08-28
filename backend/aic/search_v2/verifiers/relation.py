"""Deterministic spatial-relation verifier over normalized detection boxes."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from backend.aic.search_v2.interfaces import OfficialFrameRefV1, VerifierRequestV1
from backend.aic.search_v2.verifiers.count import (
    MAX_DETECTIONS_PER_FRAME,
    detector_label_for_concept,
)
from backend.aic.search_v2.verifiers.framework import (
    REASON_BOUND_EXHAUSTED,
    REASON_EVIDENCE_INSUFFICIENT,
    REASON_NO_EVIDENCE,
    VerifierContext,
    abstain_result,
    contradicted_result,
    supported_result,
)

RELATION_VERIFIER_VERSION = "relation-verifier-v1"
SUPPORTED_RELATIONS = frozenset({"left", "right", "above", "below", "contains", "adjacent"})


@dataclass(frozen=True)
class RelationConstraint:
    subject_label: str
    object_label: str
    relation: str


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


def relation_holds(subject: Any, object_: Any, relation: str, *, margin: float) -> bool:
    """Evaluate one supported predicate using only normalized box geometry.

    ``adjacent`` means two boxes are separated on exactly one axis by at most
    ``margin`` and overlap with positive length on the other axis. At the
    structural-safe ``margin=0.0`` this requires edge contact; overlapping boxes
    are not silently called adjacent.
    """
    subject_box = _box(subject)
    object_box = _box(object_)
    if subject_box is None or object_box is None:
        raise ValueError("relation geometry requires valid normalized boxes")
    if not math.isfinite(margin) or margin < 0.0:
        raise ValueError("margin must be a finite non-negative number")

    sy1, sx1, sy2, sx2 = subject_box
    oy1, ox1, oy2, ox2 = object_box
    if relation == "left":
        return sx2 + margin <= ox1
    if relation == "right":
        return ox2 + margin <= sx1
    if relation == "above":
        return sy2 + margin <= oy1
    if relation == "below":
        return oy2 + margin <= sy1
    if relation == "contains":
        return (
            sy1 + margin <= oy1
            and sx1 + margin <= ox1
            and sy2 - margin >= oy2
            and sx2 - margin >= ox2
        )
    if relation == "adjacent":
        vertical_overlap = min(sy2, oy2) - max(sy1, oy1)
        horizontal_overlap = min(sx2, ox2) - max(sx1, ox1)
        horizontal_gap = ox1 - sx2 if sx2 <= ox1 else sx1 - ox2 if ox2 <= sx1 else None
        vertical_gap = oy1 - sy2 if sy2 <= oy1 else sy1 - oy2 if oy2 <= sy1 else None
        return bool(
            (horizontal_gap is not None and horizontal_gap <= margin and vertical_overlap > 0.0)
            or (vertical_gap is not None and vertical_gap <= margin and horizontal_overlap > 0.0)
        )
    return False


def _parse_constraints(
    request: VerifierRequestV1,
) -> tuple[tuple[RelationConstraint, ...] | None, str]:
    raw = request.payload.get("relation_constraints")
    if isinstance(raw, (str, bytes)) or not isinstance(raw, Sequence) or not raw:
        return None, REASON_EVIDENCE_INSUFFICIENT
    if len(raw) > request.bounds.max_clues_per_video:
        return None, REASON_BOUND_EXHAUSTED

    parsed: list[RelationConstraint] = []
    for item in raw:
        if not isinstance(item, Mapping):
            return None, REASON_EVIDENCE_INSUFFICIENT
        subject_label = detector_label_for_concept(item.get("subject_concept"))
        object_label = detector_label_for_concept(item.get("object_concept"))
        relation = item.get("relation")
        if subject_label is None or object_label is None or relation not in SUPPORTED_RELATIONS:
            return None, REASON_EVIDENCE_INSUFFICIENT
        parsed.append(
            RelationConstraint(
                subject_label=subject_label,
                object_label=object_label,
                relation=relation,
            )
        )
    return tuple(parsed), "OK"


def _valid_detections(raw: Sequence[Any], min_score: float) -> tuple[Any, ...]:
    valid: list[Any] = []
    for item in raw:
        label = getattr(item, "label", None)
        score = getattr(item, "score", None)
        if not isinstance(label, str) or not label or _box(item) is None:
            continue
        try:
            number = float(score)
        except (TypeError, ValueError):
            continue
        if math.isfinite(number) and number >= min_score:
            valid.append(item)
    return tuple(valid)


def _constraint_holds(
    detections: Sequence[Any],
    constraint: RelationConstraint,
    *,
    margin: float,
) -> bool | None:
    subjects = [
        (index, item)
        for index, item in enumerate(detections)
        if item.label == constraint.subject_label
    ]
    objects = [
        (index, item)
        for index, item in enumerate(detections)
        if item.label == constraint.object_label
    ]
    if not subjects or not objects:
        return None
    pairs = (
        (subject, object_)
        for subject_index, subject in subjects
        for object_index, object_ in objects
        if subject_index != object_index
    )
    observed_pair = False
    for subject, object_ in pairs:
        observed_pair = True
        if relation_holds(subject, object_, constraint.relation, margin=margin):
            return True
    return False if observed_pair else None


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
class RelationVerifier:
    """Verify typed spatial constraints without interpreting query text."""

    min_score: float
    margin: float
    verifier_type: str = field(default="relation", init=False)
    verifier_version: str = field(default=RELATION_VERIFIER_VERSION, init=False)

    def __post_init__(self) -> None:
        if not math.isfinite(self.min_score) or not 0.0 <= self.min_score <= 1.0:
            raise ValueError("min_score must lie in [0, 1]")
        if not math.isfinite(self.margin) or self.margin < 0.0:
            raise ValueError("margin must be a finite non-negative number")

    def verify(self, request: VerifierRequestV1, context: VerifierContext):
        if request.verifier_type != self.verifier_type:
            raise ValueError("RelationVerifier received a non-relation request")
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
            detections = _valid_detections(raw, self.min_score)
            evidence_ids = _evidence_for_frame(request, frame)
            if not evidence_ids:
                missing = True
                continue

            frame_satisfies = True
            frame_missing = False
            for constraint in constraints:
                holds = _constraint_holds(detections, constraint, margin=self.margin)
                if holds is None:
                    missing = True
                    frame_missing = True
                    frame_satisfies = False
                    break
                if not holds:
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
    "RELATION_VERIFIER_VERSION",
    "SUPPORTED_RELATIONS",
    "RelationConstraint",
    "RelationVerifier",
    "relation_holds",
]
