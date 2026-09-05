from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.aic import workspace as ws
from backend.aic.ocr_provenance import (
    OcrProvenanceError,
    canonical_ocr_evidence,
    canonical_ocr_provenance,
    ocr_evidence_fingerprint,
    ocr_provenance_digest,
)
from backend.aic.snapshot import snapshot_id
from backend.api.aic_models import AicSearchResponse


def _enabled_provenance(**overrides) -> dict:
    value = {
        "ocr_enabled": True,
        "ocr_gate_reason": "query-id:q3 is text-bearing",
        "ocr_gate_config": "aic-ocr-text-gate-v1",
        "ocr_detector_version": "paddleocr-v3",
        "ocr_artifact_sha256": "a" * 64,
        "ocr_schema_version": 1,
        "ocr_artifact_complete": True,
        "ocr_score_config": "bm25-v1:minmax-v1",
    }
    value.update(overrides)
    return value


def _gate_off_provenance(**overrides) -> dict:
    value = {
        "ocr_enabled": False,
        "ocr_gate_reason": "query-id:q1 is not text-bearing",
        "ocr_gate_config": "aic-ocr-text-gate-v1",
        "ocr_detector_version": "",
        "ocr_artifact_sha256": "",
        "ocr_schema_version": None,
        "ocr_artifact_complete": False,
        "ocr_score_config": "",
    }
    value.update(overrides)
    return value


def _evidence(provenance: dict | None = None, *, occurrences: list[dict] | None = None) -> dict:
    provenance = provenance or _enabled_provenance()
    sources = occurrences or [
        {
            "source_video_id": "L01_V001",
            "source_n": 7,
            "resolved_frame_idx": 100,
            "ocr_rank": 1,
            "ocr_score": 0.7,
            "ocr_score_contribution": 0.1,
            "ocr_text": "visible sign",
            "ocr_conf": 0.9,
            "ocr_n_boxes": 1,
            "selected_for_candidate_score": True,
        }
    ]
    return {
        "schema_version": 2,
        "candidate_video_id": "L01_V001",
        "candidate_frame_idx": 100,
        "visual_score": 0.42,
        "ocr_score": 0.7,
        "ocr_score_contribution": 0.1,
        "ocr_text": "visible sign",
        "ocr_conf": 0.9,
        "ocr_n_boxes": 1,
        "ocr_provenance_digest": ocr_provenance_digest(provenance),
        "occurrences": sources,
    }


def _snapshot(provenance: dict | None = None) -> str:
    return snapshot_id(
        query_id="q1",
        query_type="kis",
        query_vi="x",
        query_en="y",
        arms=["arm2", "arm1"],
        k=3,
        top=100,
        chunking="off",
        ocr_provenance=provenance,
    )


def _result(ocr_evidence: dict | None = None) -> dict:
    return {
        "rank": 1,
        "video_id": "L01_V001",
        "frame_id": 100,
        "frame_ids": [100],
        "score": 0.5,
        "ocr_evidence": ocr_evidence,
    }


def _response(provenance: dict, evidence: dict | None = None) -> dict:
    return {
        "query_id": "q1",
        "query_type": "kis",
        "snapshot_id": _snapshot(provenance),
        "query_vi": "x",
        "query_en": "y",
        "translation_source": "operator",
        "k": 3,
        "top": 100,
        "degraded": False,
        "elapsed_ms": 1,
        "results": [_result(evidence)],
        "ocr_provenance": provenance,
    }


def test_non_ocr_snapshot_retains_its_exact_legacy_bytes() -> None:
    assert _snapshot() == "8c39377563bd-583549ac2871bbf0e67c"


def test_same_ocr_provenance_is_stable_and_artifact_sha_is_bound() -> None:
    provenance = _enabled_provenance()
    assert _snapshot(provenance) == _snapshot(dict(reversed(list(provenance.items()))))
    assert _snapshot(provenance) != _snapshot(_enabled_provenance(ocr_artifact_sha256="b" * 64))


def test_gate_and_score_configuration_are_bound_into_the_snapshot() -> None:
    original = _enabled_provenance()
    changed_gate = _enabled_provenance(ocr_gate_config="aic-ocr-text-gate-v2")
    changed_score = _enabled_provenance(ocr_score_config="bm25-v2:minmax-v1")
    assert len({_snapshot(original), _snapshot(changed_gate), _snapshot(changed_score)}) == 3


def test_gate_off_provenance_cannot_claim_artifact_or_result_evidence() -> None:
    off = _gate_off_provenance()
    canonical = canonical_ocr_provenance(off)
    assert canonical["ocr_enabled"] is False
    assert canonical["ocr_artifact_sha256"] == ""

    with pytest.raises(OcrProvenanceError, match="must not claim"):
        canonical_ocr_provenance(_gate_off_provenance(ocr_artifact_sha256="a" * 64))
    with pytest.raises(ValidationError, match="enabled, complete OCR provenance"):
        AicSearchResponse.model_validate(_response(off, _evidence()))


def test_multi_source_evidence_is_canonical_and_fully_fingerprinted() -> None:
    winner, other = (
        _evidence()["occurrences"][0],
        {
            "source_video_id": "L01_V001",
            "source_n": 8,
            "resolved_frame_idx": 100,
            "ocr_rank": 2,
            "ocr_score": 0.5,
            "ocr_score_contribution": 0.0,
            "ocr_text": "other sign",
            "ocr_conf": 0.8,
            "ocr_n_boxes": 1,
            "selected_for_candidate_score": False,
        },
    )
    forward = _evidence(occurrences=[winner, other])
    reversed_input = _evidence(occurrences=[other, winner])

    assert canonical_ocr_evidence(forward) == canonical_ocr_evidence(reversed_input)
    assert ocr_evidence_fingerprint(forward) == ocr_evidence_fingerprint(reversed_input)
    tampered = canonical_ocr_evidence(forward)
    tampered["occurrences"][1]["source_n"] = 9
    assert ocr_evidence_fingerprint(tampered) != ocr_evidence_fingerprint(forward)


def test_ocr_snapshot_change_uses_existing_qa_stale_and_reconfirmation_model() -> None:
    old_snapshot = _snapshot(_enabled_provenance())
    new_snapshot = _snapshot(_enabled_provenance(ocr_score_config="bm25-v2:minmax-v1"))
    query = ws.RoundQuery(query_id="q1", query_type="qa", locked=True)
    query.slots = [{"rank": 1, "video_id": "L01_V001", "frame_id": 100}]
    query.answer = "answer"
    query.lock = {"snapshot_id": new_snapshot}
    query.answer_confirmation = {
        "answer": "answer",
        "video_id": "L01_V001",
        "frame_id": 100,
        "snapshot_id": old_snapshot,
        "confirmed_at": "2026-08-23T00:00:00+00:00",
        "visual_selection_sha256": ws.qa_visual_digest(query.slots),
    }
    assert ws.qa_status(query)[0] == "stale"
    query.answer_confirmation["snapshot_id"] = new_snapshot
    assert ws.qa_status(query)[0] == "ok"
