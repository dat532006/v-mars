"""T7.2 deterministic relation geometry and verifier contract tests."""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from backend.aic.detections import Detection, DetectionStore
from backend.aic.search_v2.verifiers.framework import (
    REASON_BOUND_EXHAUSTED,
    REASON_EVIDENCE_INSUFFICIENT,
    build_context,
)
from backend.aic.search_v2.verifiers.relation import (
    SUPPORTED_RELATIONS,
    RelationVerifier,
    relation_holds,
)
from tests.test_aic_search_v2_verifiers import assert_verifier_contract, make_request


def _frame_key(frame) -> tuple:
    return (
        frame.video_id,
        frame.frame_idx,
        frame.official_n,
        frame.source_video_id,
        frame.source_n,
    )


def _request(
    relation: str,
    *,
    subject: str = "person",
    object_: str = "hat",
    with_evidence: bool = True,
):
    request = make_request("relation", with_evidence=with_evidence)
    frame = request.frames[0]
    evidence = tuple(
        item for item in request.evidence if _frame_key(item.frame) == _frame_key(frame)
    )
    narrowed = replace(
        request,
        frames=(frame,),
        evidence=evidence,
        bounds=replace(
            request.bounds,
            max_unique_candidates=1,
            max_evidence_records=len(evidence),
        ),
        payload={
            "relation_constraints": [
                {
                    "subject_concept": subject,
                    "object_concept": object_,
                    "relation": relation,
                }
            ]
        },
    )
    narrowed.validate()
    return narrowed


def _detection(label: str, box: tuple[float, float, float, float]) -> Detection:
    return Detection(
        label=label,
        score=0.9,
        y1=box[0],
        x1=box[1],
        y2=box[2],
        x2=box[3],
    )


RELATION_BOXES = {
    "left": ((0.2, 0.1, 0.4, 0.3), (0.2, 0.6, 0.4, 0.8)),
    "right": ((0.2, 0.6, 0.4, 0.8), (0.2, 0.1, 0.4, 0.3)),
    "above": ((0.1, 0.2, 0.3, 0.4), (0.6, 0.2, 0.8, 0.4)),
    "below": ((0.6, 0.2, 0.8, 0.4), (0.1, 0.2, 0.3, 0.4)),
    "contains": ((0.1, 0.1, 0.9, 0.9), (0.2, 0.2, 0.4, 0.4)),
    "adjacent": ((0.2, 0.1, 0.4, 0.3), (0.2, 0.3, 0.4, 0.5)),
}


def _store(request, relation: str) -> DetectionStore:
    frame = request.frames[0]
    assert frame.official_n is not None
    subject_box, object_box = RELATION_BOXES[relation]
    return DetectionStore(
        {
            (request.video_id, frame.official_n): (
                _detection("Person", subject_box),
                _detection("Hat", object_box),
            )
        }
    )


def _verify(verifier: RelationVerifier, request, store):
    return verifier.verify(request, build_context(request, detections=store))


@pytest.mark.parametrize("relation", sorted(SUPPORTED_RELATIONS))
def test_every_supported_relation_uses_two_synthetic_boxes(relation: str) -> None:
    request = _request(relation)
    result = _verify(
        RelationVerifier(min_score=0.5, margin=0.0),
        request,
        _store(request, relation),
    )

    assert result.verdict == "supported"
    assert result.supporting_evidence_ids
    assert result.frames == request.frames


def test_left_and_right_are_exact_inverses() -> None:
    left_box, right_box = RELATION_BOXES["left"]
    left = _detection("Person", left_box)
    right = _detection("Hat", right_box)

    assert relation_holds(left, right, "left", margin=0.0)
    assert relation_holds(right, left, "right", margin=0.0)


def test_above_and_below_are_exact_inverses() -> None:
    above_box, below_box = RELATION_BOXES["above"]
    above = _detection("Person", above_box)
    below = _detection("Hat", below_box)

    assert relation_holds(above, below, "above", margin=0.0)
    assert relation_holds(below, above, "below", margin=0.0)


def test_contains_direction_is_not_reversible() -> None:
    outer_box, inner_box = RELATION_BOXES["contains"]
    outer = _detection("Person", outer_box)
    inner = _detection("Hat", inner_box)

    assert relation_holds(outer, inner, "contains", margin=0.0)
    assert not relation_holds(inner, outer, "contains", margin=0.0)


def test_wrong_contains_direction_is_contradicted() -> None:
    request = _request("contains")
    frame = request.frames[0]
    assert frame.official_n is not None
    outer_box, inner_box = RELATION_BOXES["contains"]
    store = DetectionStore(
        {
            (request.video_id, frame.official_n): (
                _detection("Person", inner_box),
                _detection("Hat", outer_box),
            )
        }
    )

    result = _verify(RelationVerifier(min_score=0.5, margin=0.0), request, store)

    assert result.verdict == "contradicted"
    assert result.contradicting_evidence_ids


def test_missing_required_label_abstains() -> None:
    request = _request("left")
    frame = request.frames[0]
    assert frame.official_n is not None
    store = DetectionStore(
        {(request.video_id, frame.official_n): (_detection("Person", RELATION_BOXES["left"][0]),)}
    )

    result = _verify(RelationVerifier(min_score=0.5, margin=0.0), request, store)

    assert result.verdict == "abstain"
    assert result.reason_code == "NO_EVIDENCE"


def test_missing_box_abstains_instead_of_using_labels_alone() -> None:
    request = _request("left")
    frame = request.frames[0]
    assert frame.official_n is not None

    class _Store:
        def get(self, video_id: str, n: int):
            assert (video_id, n) == (request.video_id, frame.official_n)
            return (
                SimpleNamespace(label="Person", score=0.9),
                _detection("Hat", RELATION_BOXES["left"][1]),
            )

    result = _verify(RelationVerifier(min_score=0.5, margin=0.0), request, _Store())

    assert result.verdict == "abstain"
    assert result.reason_code == "NO_EVIDENCE"


def test_empty_x1_relation_payload_abstains_until_typed_authority_exists() -> None:
    request = replace(_request("left"), payload={})
    request.validate()

    result = _verify(
        RelationVerifier(min_score=0.5, margin=0.0),
        request,
        _store(request, "left"),
    )

    assert result.verdict == "abstain"
    assert result.reason_code == REASON_EVIDENCE_INSUFFICIENT


def test_more_than_one_hundred_detections_exhausts_the_bound() -> None:
    request = _request("left")
    frame = request.frames[0]
    assert frame.official_n is not None
    detections = tuple(
        _detection("Person" if index % 2 == 0 else "Hat", (0.1, 0.1, 0.2, 0.2))
        for index in range(101)
    )
    store = DetectionStore({(request.video_id, frame.official_n): detections})

    result = _verify(RelationVerifier(min_score=0.5, margin=0.0), request, store)

    assert result.verdict == "abstain"
    assert result.reason_code == REASON_BOUND_EXHAUSTED


def test_relation_passes_the_common_verifier_contract() -> None:
    request = _request("left")
    result = assert_verifier_contract(
        RelationVerifier(min_score=0.5, margin=0.0),
        request,
        detections=_store(request, "left"),
    )

    assert result.verdict == "supported"


def test_missing_request_evidence_abstains_even_with_boxes() -> None:
    request = _request("left", with_evidence=False)
    result = _verify(
        RelationVerifier(min_score=0.5, margin=0.0),
        request,
        _store(request, "left"),
    )

    assert result.verdict == "abstain"
    assert result.supporting_evidence_ids == ()
