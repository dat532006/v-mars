"""Phase 3 aggregation tests against the locked Search V2 bundles."""

from __future__ import annotations

from dataclasses import replace

import pytest

from backend.aic.search_v2.aggregation import AggregationError, prepare
from backend.aic.search_v2.interfaces import (
    INTERFACE_STATUS_ORDER,
    RAW_AUTHORITATIVE_STATUSES,
)
from backend.aic.search_v2.query_plan import canonical_payload_sha256
from tests.test_aic_search_v2_interfaces import Q12, Q22, _bundle


def _replace_with_valid_digest(bundle, **changes):
    changed = replace(bundle, **changes)
    return replace(
        changed,
        canonical_digest=canonical_payload_sha256(changed.to_record(include_digest=False)),
    )


@pytest.mark.parametrize("status", INTERFACE_STATUS_ORDER)
def test_prepare_routes_all_locked_statuses(status: str) -> None:
    source = _bundle(Q22 if status == "partial" else Q12)
    changes = {"status": status}
    if status in RAW_AUTHORITATIVE_STATUSES:
        changes.update(candidates=(), evidence=())
    bundle = _replace_with_valid_digest(source, **changes)

    prepared = prepare(bundle)

    assert prepared.permitted is (status not in RAW_AUTHORITATIVE_STATUSES)
    if prepared.permitted:
        assert tuple(prepared.evidence_by_id) == tuple(item.evidence_id for item in bundle.evidence)
        assert tuple(prepared.candidate_by_id) == tuple(
            item.candidate_id for item in bundle.candidates
        )
    else:
        assert prepared.evidence_by_id == {}
        assert prepared.candidate_by_id == {}


def test_prepare_rejects_tampered_canonical_digest() -> None:
    bundle = replace(_bundle(Q12), canonical_digest="0" * 64)

    with pytest.raises(AggregationError, match="canonical_digest"):
        prepare(bundle)


def test_prepare_preserves_producer_order_and_identity() -> None:
    bundle = _bundle(Q12)
    prepared = prepare(bundle)

    assert tuple(prepared.evidence_by_id.values()) == bundle.evidence
    assert tuple(prepared.candidate_by_id.values()) == bundle.candidates
