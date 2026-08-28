"""Pre-real-Phase5 smoke for X1 through Count/Relation dispatch."""

from __future__ import annotations

from backend.aic.detections import DetectionStore
from backend.aic.search_v2.verifiers.count import CountVerifier
from backend.aic.search_v2.verifiers.framework import (
    VerifierRegistry,
    prepare_bonus_verifier_requests,
    run_verifiers_with_usage,
)
from backend.aic.search_v2.verifiers.relation import RelationVerifier
from tests.test_aic_search_v2_capability_intents import _actual_for_query
from tests.test_aic_search_v2_verifiers import _pair


def test_x1_count_relation_dispatch_abstains_on_current_literal_only_authority() -> None:
    refinement, localization = _pair("query-p1-12-kis")
    source, envelope = _actual_for_query("query-p1-12-kis")
    requests = prepare_bonus_verifier_requests(
        localization,
        refinement,
        envelope,
        source.semantic_clues,
    )
    registry = VerifierRegistry()
    registry.register("count", CountVerifier(min_score=0.5, iou_merge=1.0))
    registry.register("relation", RelationVerifier(min_score=0.5, margin=0.0))

    outcome = run_verifiers_with_usage(
        requests,
        registry,
        detections=DetectionStore({}),
    )

    assert [result.verifier_type for result in outcome.results] == ["count", "relation"]
    assert {result.verdict for result in outcome.results} == {"abstain"}
    assert {result.reason_code for result in outcome.results} == {"EVIDENCE_INSUFFICIENT"}
    assert outcome.usage.verifiers_run == 2
    assert outcome.usage.abstained == 2
    assert outcome.usage.contradicted == 0
    assert outcome.failures == ()
    for result in outcome.results:
        result.validate()
        assert not hasattr(result, "rank")
        assert not hasattr(result, "score_delta")
