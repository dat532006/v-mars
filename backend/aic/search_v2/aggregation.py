"""Bounded, lineage-preserving Phase 3 aggregation for Search V2."""

from __future__ import annotations

from dataclasses import dataclass

from backend.aic.search_v2.interfaces import (
    INTERFACE_SCHEMA_VERSION,
    CandidateRecordV1,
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


__all__ = [
    "AggregationError",
    "AggregationInput",
    "GroupedEvidence",
    "GroupKey",
    "group_evidence",
    "prepare",
]
