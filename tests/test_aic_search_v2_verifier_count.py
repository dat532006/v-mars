"""T7.1 Count verifier contract and fail-closed tests."""

from __future__ import annotations

from dataclasses import replace

from backend.aic.detections import Detection, DetectionStore
from backend.aic.search_v2.verifiers.count import (
    COUNT_LABEL_MAP_V1,
    COUNT_LABEL_MAP_VERSION,
    CountVerifier,
)
from backend.aic.search_v2.verifiers.framework import (
    REASON_BOUND_EXHAUSTED,
    REASON_EVIDENCE_INSUFFICIENT,
    build_context,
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


def _request(*, expected: int = 3, concept: str = "hat", with_evidence: bool = True):
    request = make_request("count", with_evidence=with_evidence)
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
            "quantity_constraints": [{"concept": concept, "operator": "==", "value": expected}]
        },
    )
    narrowed.validate()
    return narrowed


def _detection(label: str, score: float, offset: float) -> Detection:
    return Detection(
        label=label,
        score=score,
        y1=0.1,
        x1=offset,
        y2=0.3,
        x2=offset + 0.1,
    )


def _hats(request, scores=(0.95, 0.85, 0.75)) -> DetectionStore:
    frame = request.frames[0]
    assert frame.official_n is not None
    return DetectionStore(
        {
            (request.video_id, frame.official_n): tuple(
                _detection("Hat", score, 0.1 + index * 0.2) for index, score in enumerate(scores)
            )
        }
    )


def _verify(verifier: CountVerifier, request, store: DetectionStore):
    return verifier.verify(request, build_context(request, detections=store))


def test_three_hats_equal_three_is_supported_with_evidence() -> None:
    request = _request(expected=3)
    result = _verify(CountVerifier(min_score=0.5, iou_merge=1.0), request, _hats(request))

    assert result.verdict == "supported"
    assert result.supporting_evidence_ids
    assert result.frames == request.frames


def test_three_hats_equal_five_is_contradicted() -> None:
    request = _request(expected=5)
    result = _verify(CountVerifier(min_score=0.5, iou_merge=1.0), request, _hats(request))

    assert result.verdict == "contradicted"
    assert result.contradicting_evidence_ids


def test_missing_detection_data_abstains_instead_of_contradicting() -> None:
    request = _request(expected=3)
    result = _verify(
        CountVerifier(min_score=0.5, iou_merge=1.0),
        request,
        DetectionStore({}),
    )

    assert result.verdict == "abstain"
    assert result.reason_code == "NO_EVIDENCE"


def test_unknown_label_abstains_without_guessing() -> None:
    request = _request(expected=3, concept="unmapped-object")
    result = _verify(CountVerifier(min_score=0.5, iou_merge=1.0), request, _hats(request))

    assert result.verdict == "abstain"
    assert result.reason_code == REASON_EVIDENCE_INSUFFICIENT


def test_higher_min_score_reduces_the_instance_count() -> None:
    request = _request(expected=3)
    store = _hats(request, scores=(0.9, 0.7, 0.4))

    lower = _verify(CountVerifier(min_score=0.3, iou_merge=1.0), request, store)
    higher = _verify(CountVerifier(min_score=0.5, iou_merge=1.0), request, store)

    assert lower.verdict == "supported"
    assert higher.verdict == "contradicted"


def test_all_scores_below_threshold_is_a_valid_zero_count() -> None:
    request = _request(expected=0)
    store = _hats(request, scores=(0.4, 0.3, 0.2))

    result = _verify(CountVerifier(min_score=0.5, iou_merge=1.0), request, store)

    assert result.verdict == "supported"


def test_official_ordinal_is_preserved_in_result_frames() -> None:
    request = _request(expected=3)
    result = _verify(CountVerifier(min_score=0.5, iou_merge=1.0), request, _hats(request))

    assert result.frames[0].official_n == request.frames[0].official_n
    assert result.frames[0].frame_idx == request.frames[0].frame_idx


def test_the_label_map_is_explicit_versioned_and_unknown_safe() -> None:
    assert COUNT_LABEL_MAP_VERSION == "openimages-count-label-map-v1"
    assert COUNT_LABEL_MAP_V1["hat"] == "Hat"
    assert "unmapped-object" not in COUNT_LABEL_MAP_V1


def test_literal_only_x1_constraint_abstains_until_authority_is_structured() -> None:
    request = replace(
        _request(expected=3),
        payload={
            "payload_version": "x1-count-source-constraints-v1",
            "quantity_constraints": [
                {
                    "constraint_ref": "sem-001-k001",
                    "operator": "literal",
                    "value_text": "ba nón",
                }
            ],
        },
    )
    request.validate()

    result = _verify(CountVerifier(min_score=0.5, iou_merge=1.0), request, _hats(request))

    assert result.verdict == "abstain"
    assert result.reason_code == REASON_EVIDENCE_INSUFFICIENT


def test_more_than_one_hundred_detections_exhausts_the_bound() -> None:
    request = _request(expected=3)
    frame = request.frames[0]
    assert frame.official_n is not None
    detections = tuple(_detection("Hat", 0.9, 0.0) for _ in range(101))
    store = DetectionStore({(request.video_id, frame.official_n): detections})

    result = _verify(CountVerifier(min_score=0.5, iou_merge=1.0), request, store)

    assert result.verdict == "abstain"
    assert result.reason_code == REASON_BOUND_EXHAUSTED


def test_count_passes_the_common_verifier_contract() -> None:
    request = _request(expected=3)
    result = assert_verifier_contract(
        CountVerifier(min_score=0.5, iou_merge=1.0),
        request,
        detections=_hats(request),
    )

    assert result.verdict == "supported"


def test_missing_request_evidence_abstains_even_when_detections_exist() -> None:
    request = _request(expected=3, with_evidence=False)
    result = _verify(CountVerifier(min_score=0.5, iou_merge=1.0), request, _hats(request))

    assert result.verdict == "abstain"
    assert result.supporting_evidence_ids == ()
