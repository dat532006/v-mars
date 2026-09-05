"""Bounded, source-order temporal reasoning for Search V2 Phase 4.

Phase 4 turns one :class:`AggregationBundleV1` into a bounded set of ordered
clue arrangements.  It reasons about order using exactly three legal signals:

1. the source order of the Phase 1B clue blocks,
2. ``ClueIdentityV1.temporal_role``,
3. :func:`frame_time_key`, the existing authoritative frame-order primitive.

No relation vocabulary beyond that exists in the current authority, so none is
invented here: this module never derives "before", "after", "first", "last",
"near" or any window from query text, and never synthesises a wall-clock time.
Ordering is a *soft* preference throughout -- a violating arrangement is scored
lower, never discarded.
"""

from __future__ import annotations

import hashlib
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, replace

from backend.aic.fusion import DEFAULT_RRF_K
from backend.aic.search_v2.aggregation import CLUES_EXTENSION_KEY
from backend.aic.search_v2.interfaces import (
    INTERFACE_SCHEMA_VERSION,
    RAW_AUTHORITATIVE_STATUSES,
    RESERVED_EXTENSION_KEYS,
    AggregationBundleV1,
    ClueIdentityV1,
    EvidenceRecordV1,
    OfficialFrameRefV1,
    ProvenanceV1,
    ResourceBoundsV1,
    TemporalBundleV1,
    TemporalHypothesisV1,
    TemporalStepV1,
    VideoAggregateV1,
)

TEMPORAL_VERSION = "phase4-temporal-v1"
TEMPORAL_PRODUCER = "search-v2-phase4-temporal"

#: The only clue role that participates in an order constraint.  ``context``
#: describes the setting of a whole clip rather than one moment, so forcing it
#: into a sequence would mis-order every hypothesis of a query like q24.
ORDERED_TEMPORAL_ROLE = "event"
UNORDERED_TEMPORAL_ROLES = frozenset({"none", "context"})

#: Named ``order_weight`` shapes swept by T4.7.  Each is ``order_term ** p``
#: for an explicit exponent, so ``neutral`` is the identity element of the same
#: one-parameter family rather than a separate hand-tuned formula.
ORDER_WEIGHT_EXPONENTS = {"neutral": 0, "linear": 1, "quadratic": 2}
ORDER_WEIGHTS = tuple(ORDER_WEIGHT_EXPONENTS)

#: Phase 4 configuration seam.  T4.3 and T4.4 deliberately shipped with no
#: default at all, because a budget nobody measured is a budget nobody approved.
#: T4.7 measured the full 36-configuration grid over 25 queries and a human
#: selected these three values on 2026-08-28, so they are recorded here as the
#: promoted configuration rather than left implicit.
#:
#: ``neutral`` is the human-selected order weight because the shaped weights
#: multiply ``evidence_term`` by exactly zero on a fully order-violating
#: hypothesis.  For the 9 of 25 queries with two or more ordered clues and no
#: unordered clue nothing survives that multiplication, which is a hard filter
#: wearing a soft constraint's clothes.  See the T4.7 calibration report.
#:
#: These are the values the top-level entrypoint falls back to.  The beam itself
#: still refuses to run without explicit budgets, so no inner code path can
#: acquire a silent default.
PHASE4_SELECTED_BEAM_WIDTH = 2
PHASE4_SELECTED_MAX_FRAMES_PER_STEP = 2
PHASE4_SELECTED_ORDER_WEIGHT = "neutral"
PHASE4_CONFIG_VERSION = "phase4-config-v1"

STOP_REASON_NO_HYPOTHESIS = "PHASE4_NO_HYPOTHESIS"
STOP_REASON_BOUND_TRUNCATED = "PHASE4_HYPOTHESIS_BOUND_TRUNCATED"


class TemporalError(ValueError):
    """Phase 4 cannot safely reason about the supplied aggregation bundle."""


# ---------------------------------------------------------------------------
# T4.1 -- shared frame ordering primitive
# ---------------------------------------------------------------------------


def frame_time_key(frame: OfficialFrameRefV1) -> tuple[int, int]:
    """Return the sortable temporal key of one official frame reference.

    ``frame_idx`` leads because it is the submittable identity; ``official_n``
    only breaks ties, which keeps this exactly equivalent to
    :func:`backend.aic.trake._time_key` on the same corpus row.

    ``official_n is None`` means the producing arm did not assert an ordinal
    (Interface Lock section 6).  The ``0`` substituted here is a *sorting
    sentinel only*: it is never an inferred ``official_n``, it is never written
    back into a frame reference, and nothing downstream may read it as one.

    No decoded frame order, presentation timestamp or frame rate is used.
    """

    return (frame.frame_idx, frame.official_n if frame.official_n is not None else 0)


# ---------------------------------------------------------------------------
# T4.2 -- ordered clue model
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OrderedClueModel:
    """Which clues carry an order constraint, in exact Phase 1B source order."""

    ordered: tuple[str, ...]
    unordered: tuple[str, ...]


def build_ordered_clue_model(clues: Sequence[ClueIdentityV1]) -> OrderedClueModel:
    """Split clues into ordered/unordered without re-reading the query text.

    Source order is preserved verbatim.  Clues are never re-sorted by score,
    and ``context`` is never promoted to ``event``.
    """

    ordered: list[str] = []
    unordered: list[str] = []
    for clue in clues:
        if clue.temporal_role == ORDERED_TEMPORAL_ROLE:
            ordered.append(clue.clue_id)
        elif clue.temporal_role in UNORDERED_TEMPORAL_ROLES:
            unordered.append(clue.clue_id)
        else:
            raise TemporalError(f"unsupported temporal_role {clue.temporal_role!r}")
    return OrderedClueModel(ordered=tuple(ordered), unordered=tuple(unordered))


def clues_from_aggregation(aggregation: AggregationBundleV1) -> tuple[ClueIdentityV1, ...]:
    """Recover the forwarded Phase 1B clue identities, failing closed.

    ``AggregationBundleV1`` carries no ``clues`` field, so Phase 3 forwards the
    records through its controlled extension area.  A bundle without them is
    refused rather than guessed at: inventing an order is the exact failure
    this phase exists to avoid.
    """

    raw = aggregation.extensions.get(CLUES_EXTENSION_KEY)
    if not isinstance(raw, Sequence) or isinstance(raw, (str, bytes)):
        raise TemporalError("aggregation bundle does not forward its source clue identities")
    clues = tuple(ClueIdentityV1.from_record(item) for item in raw)
    if not clues:
        raise TemporalError("aggregation bundle forwards an empty clue list")
    return clues


# ---------------------------------------------------------------------------
# T4.4 -- soft order weighting
# ---------------------------------------------------------------------------


def apply_order_weight(name: str, order_term: float) -> float:
    """Return the multiplier one named ``order_weight`` gives to ``order_term``.

    ``neutral`` is ``order_term ** 0 == 1.0``: order is measured and recorded
    but does not move the score at all.  It is the structurally neutral shape
    used before T4.7, so an uncalibrated Phase 4 ranks exactly as Phase 3 did.
    """

    try:
        exponent = ORDER_WEIGHT_EXPONENTS[name]
    except (KeyError, TypeError) as exc:
        raise TemporalError(f"unknown order_weight {name!r}") from exc
    return float(order_term) ** exponent


def _order_term(monotonic_flags: Sequence[bool]) -> float:
    """Fraction of consecutive step pairs that advance in frame order.

    Fewer than two steps asserts no ordering at all, so the term is vacuously
    ``1.0`` -- a single-step hypothesis must not be penalised for an order it
    never claimed.
    """

    pairs = list(monotonic_flags)
    if not pairs:
        return 1.0
    return sum(1.0 for flag in pairs if flag) / len(pairs)


# ---------------------------------------------------------------------------
# T4.3 / T4.5 -- bounded beam over ordered clues
# ---------------------------------------------------------------------------

FrameIdentity = tuple[int, int | None, int | None]


@dataclass(frozen=True)
class FrameCandidate:
    """One distinct frame a clue matched inside one video."""

    frame: OfficialFrameRefV1
    evidence_ids: tuple[str, ...]
    candidate_ids: tuple[str, ...]
    score: float

    @property
    def identity(self) -> FrameIdentity:
        return (self.frame.frame_idx, self.frame.official_n, self.frame.source_n)


@dataclass(frozen=True)
class _PartialStep:
    candidate: FrameCandidate
    clue_id: str
    monotonic: bool


def _rrf_weight(rank1: int) -> float:
    """Rank-normalised evidence weight, identical to the Phase 3 kernel."""

    if isinstance(rank1, bool) or not isinstance(rank1, int) or rank1 < 1:
        raise TemporalError("evidence rank must be an integer greater than or equal to 1")
    return 1.0 / (DEFAULT_RRF_K + (rank1 - 1))


def _require_positive_int(label: str, value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise TemporalError(f"{label} must be an integer greater than or equal to 1")
    return value


def candidate_frames(
    aggregate: VideoAggregateV1,
    clue_id: str,
    evidence_by_id: Mapping[str, EvidenceRecordV1],
) -> tuple[FrameCandidate, ...]:
    """Collect one clue's distinct frames in this video, best-scoring first.

    Distinctness follows the plan's exact identity ``(frame_idx, official_n,
    source_n)``, so an OCR one-to-many expansion stays two observations rather
    than being silently collapsed.
    """

    contribution = next(
        (item for item in aggregate.contributions if item.clue_id == clue_id),
        None,
    )
    if contribution is None:
        return ()

    grouped: dict[FrameIdentity, list[EvidenceRecordV1]] = {}
    for evidence_id in contribution.evidence_ids:
        try:
            evidence = evidence_by_id[evidence_id]
        except KeyError as exc:
            raise TemporalError(f"evidence {evidence_id!r} is not resolvable") from exc
        if evidence.frame.video_id != aggregate.video_id:
            raise TemporalError(
                f"evidence {evidence_id!r} does not belong to video {aggregate.video_id!r}"
            )
        identity = (evidence.frame.frame_idx, evidence.frame.official_n, evidence.frame.source_n)
        grouped.setdefault(identity, []).append(evidence)

    candidates = [
        FrameCandidate(
            frame=items[0].frame,
            evidence_ids=tuple(item.evidence_id for item in items),
            candidate_ids=contribution.candidate_ids,
            score=sum(_rrf_weight(item.rank) for item in items),
        )
        for items in grouped.values()
    ]
    candidates.sort(key=lambda item: (-item.score, item.identity[0], item.identity[1] or 0))
    return tuple(candidates)


def _partial_score(steps: Sequence[_PartialStep], order_weight: str) -> float:
    evidence_term = sum(step.candidate.score for step in steps)
    order_term = _order_term([step.monotonic for step in steps[1:]])
    return evidence_term * apply_order_weight(order_weight, order_term)


def _extend(
    partial: tuple[_PartialStep, ...],
    clue_id: str,
    candidates: Sequence[FrameCandidate],
) -> list[tuple[_PartialStep, ...]]:
    """Extend one partial arrangement by every still-legal frame.

    A ``frame_idx`` already spent on an earlier step is refused outright: two
    different events cannot be the same submitted frame.  Order, by contrast,
    is soft -- when no candidate advances in time the branch survives, flagged.
    """

    used_frame_idx = {step.candidate.frame.frame_idx for step in partial}
    previous_key = frame_time_key(partial[-1].candidate.frame) if partial else None

    extended: list[tuple[_PartialStep, ...]] = []
    for candidate in candidates:
        if candidate.frame.frame_idx in used_frame_idx:
            continue
        monotonic = previous_key is None or frame_time_key(candidate.frame) > previous_key
        extended.append(
            partial + (_PartialStep(candidate=candidate, clue_id=clue_id, monotonic=monotonic),)
        )
    return extended


def generate_video_hypotheses(
    aggregate: VideoAggregateV1,
    model: OrderedClueModel,
    evidence_by_id: Mapping[str, EvidenceRecordV1],
    *,
    beam_width: int,
    max_frames_per_step: int,
    order_weight: str,
) -> tuple[tuple[tuple[_PartialStep, ...], tuple[str, ...]], ...]:
    """Run the bounded beam for one video.

    Total work is at most ``beam_width * max_frames_per_step * len(ordered)``
    with ``len(ordered) <= 3``, so no query can trigger unbounded enumeration.
    """

    _require_positive_int("beam_width", beam_width)
    _require_positive_int("max_frames_per_step", max_frames_per_step)
    apply_order_weight(order_weight, 1.0)

    beam: list[tuple[_PartialStep, ...]] = [()]
    missing: list[str] = []
    for clue_id in model.ordered:
        candidates = candidate_frames(aggregate, clue_id, evidence_by_id)[:max_frames_per_step]
        if not candidates:
            missing.append(clue_id)
            continue
        nxt: list[tuple[_PartialStep, ...]] = []
        for partial in beam:
            nxt.extend(_extend(partial, clue_id, candidates))
        if not nxt:
            # Every branch had already spent these frames on an earlier step.
            missing.append(clue_id)
            continue
        nxt.sort(
            key=lambda steps: (
                -_partial_score(steps, order_weight),
                tuple(frame_time_key(step.candidate.frame) for step in steps),
            )
        )
        beam = nxt[:beam_width]

    per_branch_missing = tuple(missing)
    return tuple((steps, per_branch_missing) for steps in beam)


# ---------------------------------------------------------------------------
# T4.4 / T4.5 -- scoring and repeat accounting
# ---------------------------------------------------------------------------


def _repeat_candidates(
    aggregate: VideoAggregateV1,
    model: OrderedClueModel,
    evidence_by_id: Mapping[str, EvidenceRecordV1],
) -> dict[str, int]:
    """Count the distinct temporal positions each ordered clue matched.

    Positions are counted by :func:`frame_time_key`, not by frame identity, so
    an OCR one-to-many expansion of a single moment counts once while a clue
    that genuinely recurs -- q2's irrigation works appearing four times --
    counts four.
    """

    counts: dict[str, int] = {}
    for clue_id in model.ordered:
        positions = {
            frame_time_key(candidate.frame)
            for candidate in candidate_frames(aggregate, clue_id, evidence_by_id)
        }
        counts[clue_id] = len(positions)
    return counts


def _unordered_term(
    aggregate: VideoAggregateV1, model: OrderedClueModel
) -> tuple[float, list[str]]:
    present = {item.clue_id: item.score for item in aggregate.contributions}
    clue_ids = [clue_id for clue_id in model.unordered if clue_id in present]
    return sum(present[clue_id] for clue_id in clue_ids), clue_ids


def _score_hypothesis(
    steps: Sequence[_PartialStep],
    aggregate: VideoAggregateV1,
    model: OrderedClueModel,
    *,
    order_weight: str,
) -> tuple[float, dict[str, object]]:
    evidence_term = sum(step.candidate.score for step in steps)
    order_term = _order_term([step.monotonic for step in steps[1:]])
    coverage_term = len(steps) / len(model.ordered) if model.ordered else 1.0
    unordered_total, unordered_ids = _unordered_term(aggregate, model)

    score = evidence_term * apply_order_weight(order_weight, order_term) + unordered_total
    components: dict[str, object] = {
        "evidence_term": evidence_term,
        "order_term": order_term,
        "coverage_term": coverage_term,
        "unordered_term": unordered_total,
        "order_weight": order_weight,
        "order_weight_multiplier": apply_order_weight(order_weight, order_term),
        "order_violation": any(not step.monotonic for step in steps[1:]),
        "unordered_clue_ids": unordered_ids,
        "rrf_k": DEFAULT_RRF_K,
        "temporal_version": TEMPORAL_VERSION,
    }
    return score, components


# ---------------------------------------------------------------------------
# T4.6 -- emit TemporalBundleV1
# ---------------------------------------------------------------------------


def _temporal_provenance(source: ProvenanceV1) -> ProvenanceV1:
    return replace(
        source,
        producer=TEMPORAL_PRODUCER,
        producer_version=TEMPORAL_VERSION,
    )


def _temporal_bounds(source: ResourceBoundsV1, *, max_hypotheses: int, truncated: bool):
    return replace(source, max_hypotheses=max_hypotheses, truncated=truncated)


def _bound_hypotheses(
    hypotheses: Sequence[TemporalHypothesisV1],
    max_hypotheses: int,
) -> tuple[tuple[TemporalHypothesisV1, ...], bool]:
    """Sort deterministically, then cut to the Phase 4 declared bound."""

    ordered = sorted(
        hypotheses,
        key=lambda item: (-item.score, item.video_id, item.hypothesis_id),
    )
    was_cut = len(ordered) > max_hypotheses
    return tuple(ordered[:max_hypotheses]), was_cut


def build_temporal_bundle(
    aggregation: AggregationBundleV1,
    evidence: Iterable[EvidenceRecordV1],
    *,
    beam_width: int | None = None,
    max_frames_per_step: int | None = None,
    order_weight: str | None = None,
    clues: Sequence[ClueIdentityV1] | None = None,
) -> TemporalBundleV1:
    """Run the complete bounded Phase 4 pipeline for one aggregation bundle.

    Omitting a budget selects the promoted Phase 4 configuration recorded in
    ``PHASE4_SELECTED_*``, which a human chose from the T4.7 measurements.  It
    is a named, versioned, testable value rather than a number invented at the
    call site.  Callers may still pass any of the three explicitly, which is how
    the calibration sweep drives the whole grid.
    """

    if beam_width is None:
        beam_width = PHASE4_SELECTED_BEAM_WIDTH
    if max_frames_per_step is None:
        max_frames_per_step = PHASE4_SELECTED_MAX_FRAMES_PER_STEP
    if order_weight is None:
        order_weight = PHASE4_SELECTED_ORDER_WEIGHT

    aggregation.validate()
    if aggregation.schema_version != INTERFACE_SCHEMA_VERSION:
        raise TemporalError("aggregation bundle schema_version does not match the locked interface")
    _require_positive_int("beam_width", beam_width)
    _require_positive_int("max_frames_per_step", max_frames_per_step)
    apply_order_weight(order_weight, 1.0)

    source_digest = hashlib.sha256(aggregation.canonical_bytes()).hexdigest()
    raw_authoritative = aggregation.status in RAW_AUTHORITATIVE_STATUSES
    stop_reasons = list(aggregation.stop_reasons)

    hypotheses: list[TemporalHypothesisV1] = []
    if not raw_authoritative:
        resolved_clues = tuple(clues) if clues is not None else clues_from_aggregation(aggregation)
        model = build_ordered_clue_model(resolved_clues)
        evidence_by_id = {item.evidence_id: item for item in evidence}

        for aggregate in aggregation.videos:
            repeats = _repeat_candidates(aggregate, model, evidence_by_id)
            branches = generate_video_hypotheses(
                aggregate,
                model,
                evidence_by_id,
                beam_width=beam_width,
                max_frames_per_step=max_frames_per_step,
                order_weight=order_weight,
            )
            for steps, branch_missing in branches:
                score, components = _score_hypothesis(
                    steps, aggregate, model, order_weight=order_weight
                )
                used_clue_ids = {step.clue_id for step in steps}
                missing_clue_ids = tuple(
                    clue_id
                    for clue_id in model.ordered
                    if clue_id not in used_clue_ids or clue_id in branch_missing
                )
                extensions = dict(components)
                extensions["repeat_candidates"] = repeats
                extensions["beam_width"] = beam_width
                extensions["max_frames_per_step"] = max_frames_per_step
                if RESERVED_EXTENSION_KEYS.intersection(extensions):
                    raise TemporalError("temporal extensions use a reserved identity key")
                hypotheses.append(
                    TemporalHypothesisV1(
                        hypothesis_id="hyp-pending",
                        video_id=aggregate.video_id,
                        steps=tuple(
                            TemporalStepV1(
                                clue_id=step.clue_id,
                                order_index=order_index,
                                candidate_ids=step.candidate.candidate_ids,
                                evidence_ids=step.candidate.evidence_ids,
                                frame=step.candidate.frame,
                                score=step.candidate.score,
                            )
                            for order_index, step in enumerate(steps)
                        ),
                        missing_clue_ids=missing_clue_ids,
                        score=score,
                        extensions=extensions,
                    )
                )

    max_hypotheses = aggregation.bounds.max_videos * beam_width
    bounded, was_cut = _bound_hypotheses(hypotheses, max_hypotheses)
    numbered = tuple(
        replace(item, hypothesis_id=f"hyp-{index:06d}") for index, item in enumerate(bounded)
    )
    if was_cut and STOP_REASON_BOUND_TRUNCATED not in stop_reasons:
        stop_reasons.append(STOP_REASON_BOUND_TRUNCATED)
    if not numbered and STOP_REASON_NO_HYPOTHESIS not in stop_reasons:
        stop_reasons.append(STOP_REASON_NO_HYPOTHESIS)

    bundle = TemporalBundleV1(
        schema_version=INTERFACE_SCHEMA_VERSION,
        interface_version=aggregation.interface_version,
        query=aggregation.query,
        status=aggregation.status,
        stop_reasons=tuple(stop_reasons),
        hypotheses=numbered,
        bounds=_temporal_bounds(
            aggregation.bounds,
            max_hypotheses=max_hypotheses,
            truncated=aggregation.bounds.truncated or was_cut,
        ),
        provenance=_temporal_provenance(aggregation.provenance),
        source_bundle_digest=source_digest,
        extensions={
            "max_hypotheses_derivation": "max_videos * beam_width",
            "beam_width": beam_width,
            "max_frames_per_step": max_frames_per_step,
            "order_weight": order_weight,
            "temporal_version": TEMPORAL_VERSION,
            "config_version": PHASE4_CONFIG_VERSION,
        },
    )
    bundle.validate()
    return bundle


__all__ = [
    "CLUES_EXTENSION_KEY",
    "ORDERED_TEMPORAL_ROLE",
    "PHASE4_CONFIG_VERSION",
    "PHASE4_SELECTED_BEAM_WIDTH",
    "PHASE4_SELECTED_MAX_FRAMES_PER_STEP",
    "PHASE4_SELECTED_ORDER_WEIGHT",
    "ORDER_WEIGHTS",
    "ORDER_WEIGHT_EXPONENTS",
    "STOP_REASON_BOUND_TRUNCATED",
    "STOP_REASON_NO_HYPOTHESIS",
    "TEMPORAL_PRODUCER",
    "TEMPORAL_VERSION",
    "UNORDERED_TEMPORAL_ROLES",
    "FrameCandidate",
    "OrderedClueModel",
    "TemporalError",
    "apply_order_weight",
    "build_ordered_clue_model",
    "build_temporal_bundle",
    "candidate_frames",
    "clues_from_aggregation",
    "frame_time_key",
    "generate_video_hypotheses",
]
