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


__all__ = ["AggregationError", "AggregationInput", "prepare"]
