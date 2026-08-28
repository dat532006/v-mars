"""Bounded, lineage-preserving Phase 3 aggregation for Search V2."""

from __future__ import annotations

import math
from dataclasses import dataclass

from backend.aic.fusion import DEFAULT_RRF_K
from backend.aic.search_v2.interfaces import (
    CHANNEL_ORDER,
    INTERFACE_SCHEMA_VERSION,
    RESERVED_EXTENSION_KEYS,
    AggregationBundleV1,
    CandidateRecordV1,
    ClueContributionV1,
    ClueIdentityV1,
    EvidenceRecordV1,
    ProvenanceV1,
    ResourceBoundsV1,
    RetrievalBundleV1,
    VideoAggregateV1,
)
from backend.aic.search_v2.query_plan import canonical_payload_sha256


class AggregationError(ValueError):
    """Phase 3 cannot safely aggregate the supplied locked bundle."""


@dataclass(frozen=True)
class AggregationInput:
    """Validated Phase 3 input and its insertion-ordered identity indexes."""

    bundle: RetrievalBundleV1
    evidence_by_id: dict[str, EvidenceRecordV1]
    candidate_by_id: dict[str, CandidateRecordV1]
    permitted: bool


GroupKey = tuple[str, str]


@dataclass(frozen=True)
class GroupedEvidence:
    """Lossless producer-ordered evidence grouped by video and clue."""

    groups: dict[GroupKey, list[EvidenceRecordV1]]
    candidate_ids_by_group: dict[GroupKey, tuple[str, ...]]
    present_clue_ids_by_video: dict[str, set[str]]
    missing_clue_ids_by_video: dict[str, tuple[str, ...]]


ChannelScoreKey = tuple[str, str, str]


@dataclass(frozen=True)
class AggregationScores:
    """Rank-normalized scores without changing observed retrieval scores."""

    channel_scores: dict[ChannelScoreKey, float]
    clue_scores: dict[GroupKey, float]


FUSION_STRATEGIES = (
    "clue_rrf_sum",
    "normalized_soft_coverage",
    "weighted_coverage_penalty",
)
DEFAULT_FUSION_STRATEGY = "normalized_soft_coverage"
FUSION_VERSION = "phase3-fusion-v1"

#: Phase 3 owns its own funnel width.  It deliberately does **not** inherit
#: ``bounds.max_videos`` from the source bundle: that value is Phase 2A's
#: ``max_videos_for_refinement``, which is a Phase 5 within-video scoring budget
#: and not the number of videos Phase 3 may forward.  Calibration T3.8 measured
#: {5, 10, 20, 50}; 50 is the only swept value that kept every Round 1 selection
#: inside the bound.  Callers may still pass an explicit ``max_videos``.
DEFAULT_MAX_VIDEOS = 50

#: ``AggregationBundleV1`` has no ``clues`` field, so Phase 3 forwards the exact
#: ``ClueIdentityV1`` records it was given under this controlled extension key.
#: Phase 4 needs ``temporal_role`` and the source clue order to decide which
#: clues carry an order constraint, and re-parsing the query text to recover
#: them would invent an ordering the authority never asserted.  The records are
#: kept in list-of-record form because ``clue_id`` is a reserved extension key
#: and must never appear as a top-level extension name.
CLUES_EXTENSION_KEY = "clues"


def prepare(bundle: RetrievalBundleV1) -> AggregationInput:
    """Validate and index one locked retrieval bundle, failing closed.

    Raw-authoritative statuses deliberately return empty indexes.  Their
    supplemental collections are not available to any later Phase 3 step.
    """

    bundle.validate()
    if bundle.schema_version != INTERFACE_SCHEMA_VERSION:
        raise AggregationError(
            "retrieval bundle schema_version does not match the locked interface"
        )

    observed_digest = canonical_payload_sha256(bundle.to_record(include_digest=False))
    if observed_digest != bundle.canonical_digest:
        raise AggregationError("retrieval bundle canonical_digest does not match its content")

    if not bundle.downstream_permitted():
        return AggregationInput(
            bundle=bundle,
            evidence_by_id={},
            candidate_by_id={},
            permitted=False,
        )

    evidence_by_id = {item.evidence_id: item for item in bundle.evidence}
    candidate_by_id = {item.candidate_id: item for item in bundle.candidates}
    if len(evidence_by_id) != len(bundle.evidence):
        raise AggregationError("retrieval bundle contains duplicate evidence_id values")
    if len(candidate_by_id) != len(bundle.candidates):
        raise AggregationError("retrieval bundle contains duplicate candidate_id values")

    return AggregationInput(
        bundle=bundle,
        evidence_by_id=evidence_by_id,
        candidate_by_id=candidate_by_id,
        permitted=True,
    )


def group_evidence(prepared: AggregationInput) -> GroupedEvidence:
    """Group evidence without deduplication, sorting, or identity conversion."""

    if not prepared.permitted:
        return GroupedEvidence(
            groups={},
            candidate_ids_by_group={},
            present_clue_ids_by_video={},
            missing_clue_ids_by_video={},
        )

    candidate_ids_by_evidence: dict[str, list[str]] = {}
    for candidate in prepared.candidate_by_id.values():
        for evidence_id in candidate.evidence_ids:
            candidate_ids_by_evidence.setdefault(evidence_id, []).append(candidate.candidate_id)

    groups: dict[GroupKey, list[EvidenceRecordV1]] = {}
    candidate_ids_by_group_mutable: dict[GroupKey, list[str]] = {}
    present: dict[str, set[str]] = {}
    for item in prepared.bundle.evidence:
        key = (item.frame.video_id, item.clue_id)
        groups.setdefault(key, []).append(item)
        present.setdefault(item.frame.video_id, set()).add(item.clue_id)

        candidate_ids = candidate_ids_by_evidence.get(item.evidence_id)
        if not candidate_ids:
            raise AggregationError(
                f"evidence {item.evidence_id!r} is not reachable from a candidate"
            )
        grouped_candidate_ids = candidate_ids_by_group_mutable.setdefault(key, [])
        for candidate_id in candidate_ids:
            if candidate_id not in grouped_candidate_ids:
                grouped_candidate_ids.append(candidate_id)

    clue_ids = tuple(clue.clue_id for clue in prepared.bundle.clues)
    missing = {
        video_id: tuple(clue_id for clue_id in clue_ids if clue_id not in present_clue_ids)
        for video_id, present_clue_ids in present.items()
    }
    candidate_ids_by_group = {
        key: tuple(candidate_ids) for key, candidate_ids in candidate_ids_by_group_mutable.items()
    }
    return GroupedEvidence(
        groups=groups,
        candidate_ids_by_group=candidate_ids_by_group,
        present_clue_ids_by_video=present,
        missing_clue_ids_by_video=missing,
    )


def rrf_weight(rank1: int) -> float:
    """Return the existing RRF kernel weight for a locked 1-based rank."""

    if isinstance(rank1, bool) or not isinstance(rank1, int) or rank1 < 1:
        raise AggregationError("evidence rank must be an integer greater than or equal to 1")
    return 1.0 / (DEFAULT_RRF_K + (rank1 - 1))


def score_groups(grouped: GroupedEvidence) -> AggregationScores:
    """Normalize evidence by rank, then sum the modality union per clue."""

    channel_scores: dict[ChannelScoreKey, float] = {}
    clue_scores: dict[GroupKey, float] = {}
    for (video_id, clue_id), items in grouped.groups.items():
        clue_score = 0.0
        for item in items:
            key = (video_id, clue_id, item.channel_id)
            weight = rrf_weight(item.rank)
            channel_scores[key] = channel_scores.get(key, 0.0) + weight
            clue_score += weight
        clue_scores[(video_id, clue_id)] = clue_score
    return AggregationScores(channel_scores=channel_scores, clue_scores=clue_scores)


def build_contributions(
    prepared: AggregationInput,
    grouped: GroupedEvidence,
    scores: AggregationScores,
) -> dict[str, tuple[ClueContributionV1, ...]]:
    """Build one validated contribution per present video/clue pair."""

    if not prepared.permitted:
        return {}

    contributions_by_video: dict[str, tuple[ClueContributionV1, ...]] = {}
    for video_id in grouped.present_clue_ids_by_video:
        contributions: list[ClueContributionV1] = []
        for clue in prepared.bundle.clues:
            key = (video_id, clue.clue_id)
            items = grouped.groups.get(key)
            if items is None:
                continue
            try:
                score = scores.clue_scores[key]
                candidate_ids = grouped.candidate_ids_by_group[key]
            except KeyError as exc:
                raise AggregationError(f"aggregation data is incomplete for group {key!r}") from exc

            observed_channels = {item.channel_id for item in items}
            contribution = ClueContributionV1(
                clue_id=clue.clue_id,
                candidate_ids=candidate_ids,
                evidence_ids=tuple(item.evidence_id for item in items),
                channel_ids=tuple(
                    channel for channel in CHANNEL_ORDER if channel in observed_channels
                ),
                score=score,
            )
            contribution.validate()
            contributions.append(contribution)
        contributions_by_video[video_id] = tuple(contributions)
    return contributions_by_video


def _score_clue_rrf_sum(
    contributions: tuple[ClueContributionV1, ...],
    _max_score_by_clue: dict[str, float],
    _coverage: float,
) -> float:
    return sum(item.score for item in contributions)


def _score_normalized_soft_coverage(
    contributions: tuple[ClueContributionV1, ...],
    max_score_by_clue: dict[str, float],
    coverage: float,
) -> float:
    denominator = sum(max_score_by_clue.values())
    if denominator == 0.0:
        return 0.0
    return (sum(item.score for item in contributions) / denominator) * coverage


def fuse_video_aggregates(
    contributions_by_video: dict[str, tuple[ClueContributionV1, ...]],
    missing_clue_ids_by_video: dict[str, tuple[str, ...]],
    clues: tuple[ClueIdentityV1, ...],
    *,
    strategy: str,
    required_clue_penalty: float = 1.0,
) -> tuple[VideoAggregateV1, ...]:
    """Fuse per-clue support into validated video aggregates.

    ``strategy`` is deliberately mandatory.  The top-level Phase 3 entrypoint
    chooses the conservative default explicitly rather than hiding a fallback
    inside this function.
    """

    if strategy not in FUSION_STRATEGIES:
        raise AggregationError(f"unknown Phase 3 fusion strategy {strategy!r}")
    if (
        isinstance(required_clue_penalty, bool)
        or not isinstance(required_clue_penalty, (int, float))
        or not math.isfinite(float(required_clue_penalty))
        or not 0.0 <= float(required_clue_penalty) <= 1.0
    ):
        raise AggregationError("required_clue_penalty must be finite and within [0, 1]")

    clue_by_id = {clue.clue_id: clue for clue in clues}
    max_score_by_clue = {clue.clue_id: 0.0 for clue in clues}
    for contributions in contributions_by_video.values():
        for contribution in contributions:
            if contribution.clue_id not in clue_by_id:
                raise AggregationError(
                    f"contribution references unknown clue {contribution.clue_id!r}"
                )
            max_score_by_clue[contribution.clue_id] = max(
                max_score_by_clue[contribution.clue_id], contribution.score
            )

    aggregates: list[VideoAggregateV1] = []
    for video_id, contributions in contributions_by_video.items():
        missing = missing_clue_ids_by_video.get(video_id)
        if missing is None:
            raise AggregationError(f"missing-clue accounting absent for video {video_id!r}")
        present_ids = {item.clue_id for item in contributions}
        unknown_missing = set(missing) - set(clue_by_id)
        if unknown_missing:
            raise AggregationError(f"unknown missing clue ids for video {video_id!r}")
        if present_ids.intersection(missing):
            raise AggregationError(f"video {video_id!r} marks a contributing clue as missing")

        coverage = len(present_ids) / len(clues) if clues else 0.0
        if strategy == "clue_rrf_sum":
            score = _score_clue_rrf_sum(contributions, max_score_by_clue, coverage)
        else:
            score = _score_normalized_soft_coverage(contributions, max_score_by_clue, coverage)
            if strategy == "weighted_coverage_penalty":
                missing_required_count = sum(
                    1 for clue_id in missing if clue_by_id[clue_id].required
                )
                score *= float(required_clue_penalty) ** missing_required_count

        extensions = {
            "fusion_strategy": strategy,
            "fusion_version": FUSION_VERSION,
            "rrf_k": DEFAULT_RRF_K,
            "clue_scores": {item.clue_id: item.score for item in contributions},
            "coverage": coverage,
            "required_clue_penalty": float(required_clue_penalty),
        }
        if RESERVED_EXTENSION_KEYS.intersection(extensions):
            raise AggregationError("fusion extensions use a reserved identity key")
        aggregate = VideoAggregateV1(
            video_id=video_id,
            contributions=contributions,
            missing_clue_ids=missing,
            score=score,
            extensions=extensions,
        )
        aggregate.validate()
        aggregates.append(aggregate)
    return tuple(aggregates)


def _aggregation_bounds(
    source: ResourceBoundsV1,
    *,
    max_videos: int,
    truncated: bool,
) -> ResourceBoundsV1:
    return ResourceBoundsV1(
        max_unique_candidates=source.max_unique_candidates,
        max_evidence_records=source.max_evidence_records,
        max_evidence_bytes=source.max_evidence_bytes,
        max_videos=max_videos,
        max_clues_per_video=source.max_clues_per_video,
        max_hypotheses=source.max_hypotheses,
        total_deadline_ms=source.total_deadline_ms,
        truncated=truncated,
    )


def _aggregation_provenance(source: ProvenanceV1) -> ProvenanceV1:
    return ProvenanceV1(
        producer="search-v2-phase3-aggregation",
        producer_version="phase3-aggregation-v1",
        budget_profile_id=source.budget_profile_id,
        budget_profile_digest=source.budget_profile_digest,
        authority_lock_sha=source.authority_lock_sha,
        authority_fixture_sha256=source.authority_fixture_sha256,
        authority_manifest_sha256=source.authority_manifest_sha256,
        authority_manifest_digest=source.authority_manifest_digest,
        authority_freeze_digest=source.authority_freeze_digest,
    )


def build_aggregation_bundle(
    prepared: AggregationInput,
    videos: tuple[VideoAggregateV1, ...],
    *,
    max_videos: int | None = None,
) -> AggregationBundleV1:
    """Sort, bound, provenance-chain, and validate the Phase 3 output."""

    if not prepared.permitted and videos:
        raise AggregationError("raw-authoritative retrieval status cannot aggregate videos")

    if max_videos is None:
        effective_max_videos = DEFAULT_MAX_VIDEOS
    elif isinstance(max_videos, bool) or not isinstance(max_videos, int) or max_videos < 0:
        raise AggregationError("max_videos must be an integer greater than or equal to 0")
    else:
        effective_max_videos = max_videos

    ordered = sorted(videos, key=lambda item: (-item.score, item.video_id))
    was_cut = len(ordered) > effective_max_videos
    bounded_videos = tuple(ordered[:effective_max_videos]) if prepared.permitted else ()
    stop_reasons = list(prepared.bundle.stop_reasons)
    if was_cut and "PHASE3_VIDEO_BOUND_TRUNCATED" not in stop_reasons:
        stop_reasons.append("PHASE3_VIDEO_BOUND_TRUNCATED")

    aggregation = AggregationBundleV1(
        schema_version=INTERFACE_SCHEMA_VERSION,
        interface_version=prepared.bundle.interface_version,
        query=prepared.bundle.query,
        status=prepared.bundle.status,
        stop_reasons=tuple(stop_reasons),
        videos=bounded_videos,
        bounds=_aggregation_bounds(
            prepared.bundle.bounds,
            max_videos=effective_max_videos,
            truncated=prepared.bundle.bounds.truncated or was_cut,
        ),
        provenance=_aggregation_provenance(prepared.bundle.provenance),
        source_bundle_digest=prepared.bundle.canonical_digest,
        extensions={CLUES_EXTENSION_KEY: [clue.to_record() for clue in prepared.bundle.clues]},
    )
    aggregation.validate()
    return aggregation


def aggregate_retrieval_bundle(
    bundle: RetrievalBundleV1,
    *,
    strategy: str = DEFAULT_FUSION_STRATEGY,
    required_clue_penalty: float = 1.0,
    max_videos: int | None = None,
) -> AggregationBundleV1:
    """Run the complete bounded Phase 3 aggregation pipeline."""

    prepared = prepare(bundle)
    if not prepared.permitted:
        return build_aggregation_bundle(prepared, (), max_videos=max_videos)
    grouped = group_evidence(prepared)
    contributions = build_contributions(prepared, grouped, score_groups(grouped))
    videos = fuse_video_aggregates(
        contributions,
        grouped.missing_clue_ids_by_video,
        bundle.clues,
        strategy=strategy,
        required_clue_penalty=required_clue_penalty,
    )
    return build_aggregation_bundle(prepared, videos, max_videos=max_videos)


__all__ = [
    "AggregationError",
    "AggregationInput",
    "AggregationScores",
    "ChannelScoreKey",
    "CLUES_EXTENSION_KEY",
    "DEFAULT_FUSION_STRATEGY",
    "DEFAULT_MAX_VIDEOS",
    "FUSION_STRATEGIES",
    "FUSION_VERSION",
    "GroupedEvidence",
    "GroupKey",
    "aggregate_retrieval_bundle",
    "build_aggregation_bundle",
    "build_contributions",
    "fuse_video_aggregates",
    "group_evidence",
    "prepare",
    "rrf_weight",
    "score_groups",
]
