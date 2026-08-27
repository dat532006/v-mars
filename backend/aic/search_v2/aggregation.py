"""Bounded, lineage-preserving Phase 3 aggregation for Search V2."""

from __future__ import annotations

from dataclasses import dataclass

from backend.aic.fusion import DEFAULT_RRF_K
from backend.aic.search_v2.interfaces import (
    CHANNEL_ORDER,
    INTERFACE_SCHEMA_VERSION,
    CandidateRecordV1,
    ClueContributionV1,
    EvidenceRecordV1,
    RetrievalBundleV1,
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


__all__ = [
    "AggregationError",
    "AggregationInput",
    "AggregationScores",
    "ChannelScoreKey",
    "GroupedEvidence",
    "GroupKey",
    "build_contributions",
    "group_evidence",
    "prepare",
    "rrf_weight",
    "score_groups",
]
