"""Phase 1C capability-intent contract, authority, and determinism tests."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from collections import Counter, OrderedDict
from copy import deepcopy
from pathlib import Path

import pytest

import backend.aic.search_v2.capability_intents as intent_module
from backend.aic.search_v2.capability_intents import (
    C3_INTENT_ORDER,
    CLUE_INTENT_ORDER,
    DETECTOR_FAILURE_INTENTS_IGNORED,
    NON_RUNTIME_REASON_CODES,
    PLAN_INTENT_ORDER,
    REASON_CODE_ORDER,
    SOURCE_PLAN_FAILED,
    CapabilityIntentEnvelopeV1,
    CapabilityIntentValidationError,
    Phase1CInputError,
    detect_capability_intents,
)
from backend.aic.search_v2.query_plan import (
    build_query_plan,
    canonical_payload_sha256,
)
from backend.aic.search_v2.semantic_structurer import structure_query_plan

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "aic_search_v2_phase1c_intents_v1.jsonl"
PROMOTED_FIXTURE_SHA256 = "737bf2aa9964d4f1e7a905d10bcac341b03c41a648270fbb7cfe53ba92dcf996"
SOURCE_FROZEN_REVIEW_JSONL_SHA256 = (
    "e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4"
)
PROMOTION_VERSION = "phase1c-locked-review-fixed-expansion-v1"


def _fixture_rows() -> list[dict]:
    return [json.loads(line) for line in FIXTURE_PATH.read_text(encoding="utf-8").splitlines()]


FIXTURE_ROWS = _fixture_rows()
MANIFEST = FIXTURE_ROWS[0]
CURRENT_YEAR_PLANS = [row for row in FIXTURE_ROWS if row["fixture_class"] == "current_year_plan"]
SYNTHETIC_ROWS = [row for row in FIXTURE_ROWS if row["fixture_class"] == "synthetic_contract_edge"]
HISTORICAL_ROWS = [row for row in FIXTURE_ROWS if row["fixture_class"] == "historical_reference"]
CURRENT_BY_QUERY = {row["query_id"]: row for row in CURRENT_YEAR_PLANS}
SYNTHETIC_BY_ID = {row["fixture_id"]: row for row in SYNTHETIC_ROWS}


def _source_sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _build_source(
    text: str,
    *,
    query_id: str = "synthetic-p1c-kis",
    query_type: str = "kis",
    source_sha256: str | None = None,
):
    return structure_query_plan(
        build_query_plan(
            query_id=query_id,
            query_type=query_type,
            source_text=text,
            source_sha256=source_sha256 or _source_sha(text),
        )
    )


def _source_for_current(row: dict):
    source = _build_source(
        row["source_text"],
        query_id=row["query_id"],
        query_type=row["query_type"],
        source_sha256=row["source_sha256"],
    )
    assert source.canonical_digest == row["source_plan_digest"]
    return source


def _actual_for_query(query_id: str):
    row = CURRENT_BY_QUERY[query_id]
    source = _source_for_current(row)
    return source, detect_capability_intents(source)


def _plan_map(envelope) -> dict[str, object]:
    return {record.intent: record for record in envelope.plan_intents}


def _clue_map(envelope) -> dict[str, dict[str, object]]:
    return {
        clue_set.clue_id: {record.intent: record for record in clue_set.intents}
        for clue_set in envelope.clue_intents
    }


def _canonical_digest(record: dict) -> str:
    payload = dict(record)
    payload.pop("canonical_digest", None)
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _recompute(record: dict) -> dict:
    record["canonical_digest"] = _canonical_digest(record)
    return record


def test_promoted_fixture_provenance_counts_and_lf_policy_are_exact() -> None:
    raw = FIXTURE_PATH.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == PROMOTED_FIXTURE_SHA256
    assert raw.count(b"\n") == 48
    assert raw.count(b"\r\n") == 0
    assert raw.endswith(b"\n")
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert len(FIXTURE_ROWS) == 48
    assert Counter(row["fixture_class"] for row in FIXTURE_ROWS) == {
        "promotion_manifest": 1,
        "current_year_plan": 25,
        "synthetic_contract_edge": 18,
        "historical_reference": 4,
    }
    assert MANIFEST == {
        "fixture_id": "P1C-MANIFEST",
        "fixture_class": "promotion_manifest",
        "promotion_version": PROMOTION_VERSION,
        "source_locked_authority_content_sha": ("a88459671832744fb9ce4804aae0d44865a96919"),
        "source_frozen_review_jsonl_path": (
            "docs/Plans/AIC_SearchV2_Phase1C_Intent_Fixtures_CANDIDATE_2026-08-24.jsonl"
        ),
        "source_frozen_review_jsonl_git_blob": ("3cdb9f9585ca328d94c7828eb77856252daa89f4"),
        "source_frozen_review_jsonl_sha256": SOURCE_FROZEN_REVIEW_JSONL_SHA256,
        "source_record_count": 64,
        "current_year_review_row_count": 42,
        "current_year_plan_count": 25,
        "current_year_semantic_clue_count": 41,
        "synthetic_contract_case_count": 18,
        "historical_metadata_case_count": 4,
        "promoted_case_count": 47,
        "mechanical_rules": [
            "collapse plan-positive review duplicates by exact query identity",
            "bind clue positives only to the exact reviewed Phase 1B clue id",
            "expand successful output to fixed four plan and eight clue records",
            "fill every non-positive successful record with NO_AUTHORIZED_SIGNAL",
            "retain P1C-U001 only as unresolved evaluation metadata",
            "retain synthetic and historical rows only as non-runtime test metadata",
        ],
    }


@pytest.mark.parametrize(
    "row", CURRENT_YEAR_PLANS, ids=[row["query_id"] for row in CURRENT_YEAR_PLANS]
)
def test_all_25_current_year_plans_match_independently_promoted_envelopes(row: dict) -> None:
    source = _source_for_current(row)
    source_before = source.to_record()
    result = detect_capability_intents(source)

    assert result.to_record() == row["expected_envelope"]
    assert source.to_record() == source_before
    assert len(result.plan_intents) == 4
    assert tuple(record.intent for record in result.plan_intents) == PLAN_INTENT_ORDER
    assert tuple(clue.clue_id for clue in result.clue_intents) == tuple(
        clue.clue_id for clue in source.semantic_clues
    )
    assert all(len(clue.intents) == 8 for clue in result.clue_intents)
    assert all(
        tuple(record.intent for record in clue.intents) == CLUE_INTENT_ORDER
        for clue in result.clue_intents
    )
    result.validate(source)


def test_current_year_human_positive_fn_gate_and_denominators_are_exact() -> None:
    positives = Counter()
    detected = Counter()
    false_negatives: list[tuple[str, str]] = []
    plan_positive_queries: dict[str, set[str]] = {
        "multi_shot": set(),
        "qa": set(),
        "trake": set(),
        "symbolic": set(),
    }
    label_rows = 0
    clue_rows = 0

    for row in CURRENT_YEAR_PLANS:
        result = detect_capability_intents(_source_for_current(row))
        plan_records = _plan_map(result)
        clue_records = _clue_map(result)
        for label in row["review_labels"]:
            label_rows += 1
            if label["clue_id"] is not None:
                clue_rows += 1
            for expected in label["proposed_plan_intents"]:
                intent = expected["intent"]
                positives[intent] += 1
                plan_positive_queries[intent].add(row["query_id"])
                if plan_records[intent].enabled:
                    detected[intent] += 1
                else:
                    false_negatives.append((label["fixture_id"], intent))
            for expected in label["proposed_clue_intents"]:
                intent = expected["intent"]
                positives[intent] += 1
                actual = clue_records[label["clue_id"]][intent]
                if actual.enabled:
                    detected[intent] += 1
                else:
                    false_negatives.append((label["fixture_id"], intent))
            for unresolved in label["unresolved_intents"]:
                intent = unresolved["intent"]
                positives[intent] += 1
                false_negatives.append((label["fixture_id"], intent))

    assert label_rows == 42
    assert clue_rows == 41
    assert positives == {
        "visual": 41,
        "multi_shot": 34,
        "temporal": 32,
        "ocr": 8,
        "asr": 1,
        "count": 13,
        "relation": 22,
        "comparison": 2,
        "negation": 1,
        "qa": 8,
        "trake": 3,
    }
    assert detected == {
        "visual": 41,
        "multi_shot": 34,
        "temporal": 32,
        "ocr": 7,
        "asr": 1,
        "count": 13,
        "relation": 22,
        "comparison": 2,
        "negation": 1,
        "qa": 8,
        "trake": 3,
    }
    assert false_negatives == [("P1C-U001", "ocr")]
    assert {intent: len(queries) for intent, queries in plan_positive_queries.items()} == {
        "multi_shot": 18,
        "qa": 4,
        "trake": 1,
        "symbolic": 0,
    }


def test_q12_keeps_exact_one_ocr_fn_without_fake_or_detached_intent() -> None:
    row = CURRENT_BY_QUERY["query-p1-12-kis"]
    source = _source_for_current(row)
    source_before = source.to_record()
    result = detect_capability_intents(source)

    assert source.status == "partial"
    assert len(source.semantic_clues) == 1
    assert source.semantic_clues[0].source_span == (0, 147)
    assert source.base_plan.source_text[147:269].endswith(
        "Có thông tin về giá dầu mazut được hiển thị trong khung hình."
    )
    assert result.status == "partial"
    assert result.warnings == ("SOURCE_PLAN_PARTIAL",)
    assert tuple(clue.clue_id for clue in result.clue_intents) == ("sem-001",)
    assert _clue_map(result)["sem-001"]["ocr"].enabled is False
    assert "ocr" not in _plan_map(result)
    assert source.to_record() == source_before
    unresolved = [label for label in row["review_labels"] if label["fixture_id"] == "P1C-U001"]
    assert len(unresolved) == 1
    assert unresolved[0]["clue_id"] is None
    assert unresolved[0]["unresolved_intents"][0]["intent"] == "ocr"


def _assert_enabled_combination(query_id: str, clue_id: str, intents: set[str]) -> None:
    _, result = _actual_for_query(query_id)
    records = _clue_map(result)[clue_id]
    assert {intent for intent in intents if records[intent].enabled} == intents
    assert not any(
        code in NON_RUNTIME_REASON_CODES
        for intent in intents
        for code in records[intent].reason_codes
    )


@pytest.mark.parametrize("row", SYNTHETIC_ROWS, ids=[row["fixture_id"] for row in SYNTHETIC_ROWS])
def test_all_18_synthetic_contract_edges_have_exact_non_circular_coverage(
    row: dict, monkeypatch: pytest.MonkeyPatch
) -> None:
    fixture_id = row["fixture_id"]
    review = row["source_review_row"]
    assert row["promotion_mode"] == "non_runtime_contract_metadata"
    assert row["synthetic_reason_forbidden_in_runtime"] is True
    assert review["label_authority"] == "synthetic_contract"

    if fixture_id == "P1C-E001":
        result = detect_capability_intents(
            _build_source(review["source_text"], query_id=review["query_id"])
        )
        visual = _clue_map(result)["sem-001"]["visual"]
        assert visual.enabled is True
        assert visual.confidence == "conservative"
        assert visual.reason_codes == ("CONSERVATIVE_VISUAL_DEFAULT",)
    elif fixture_id == "P1C-E002":
        _assert_enabled_combination("query-p1-3-qa", "sem-002", {"visual", "ocr"})
    elif fixture_id == "P1C-E003":
        _assert_enabled_combination("query-p1-4-kis", "sem-002", {"visual", "count"})
    elif fixture_id == "P1C-E004":
        _assert_enabled_combination("query-p1-23-kis", "sem-001", {"visual", "ocr", "count"})
    elif fixture_id == "P1C-E005":
        result = detect_capability_intents(
            _build_source(review["source_text"], query_id=review["query_id"])
        )
        assert _clue_map(result)["sem-002"]["temporal"].enabled is True
        assert _plan_map(result)["multi_shot"].enabled is True
    elif fixture_id == "P1C-E006":
        _assert_enabled_combination(
            "query-p1-1-kis", "sem-001", {"visual", "relation", "comparison"}
        )
    elif fixture_id == "P1C-E007":
        _assert_enabled_combination("query-p1-15-qa", "sem-002", {"negation"})
    elif fixture_id == "P1C-E008":
        result = detect_capability_intents(
            _build_source(
                review["source_text"],
                query_id=review["query_id"],
                query_type="qa",
            )
        )
        assert _plan_map(result)["qa"].enabled is True
        assert _plan_map(result)["qa"].reason_codes == ("QUERY_TYPE_QA",)
    elif fixture_id == "P1C-E009":
        result = detect_capability_intents(
            _build_source(
                review["source_text"],
                query_id=review["query_id"],
                query_type="trake",
            )
        )
        assert _plan_map(result)["trake"].enabled is True
    elif fixture_id == "P1C-E010":
        result = detect_capability_intents(
            _build_source(review["source_text"], query_id=review["query_id"])
        )
        symbolic = _plan_map(result)["symbolic"]
        assert symbolic.enabled is False
        assert symbolic.confidence == "unknown"
        assert symbolic.reason_codes == ("NO_AUTHORIZED_SIGNAL",)
    elif fixture_id == "P1C-E011":
        source = _build_source(
            review["source_text"],
            query_id=review["query_id"],
            query_type="trake",
        )
        result = detect_capability_intents(source)
        assert source.status == "raw_only"
        assert result.status == "raw_only"
        assert result.clue_intents == ()
        assert len(result.plan_intents) == 4
        assert _plan_map(result)["trake"].enabled is True
    elif fixture_id == "P1C-E012":
        source = _build_source(review["source_text"], query_id=review["query_id"])
        result = detect_capability_intents(source)
        assert source.status == "partial"
        assert result.status == "partial"
        assert result.warnings == ("SOURCE_PLAN_PARTIAL",)
        assert len(result.clue_intents) == len(source.semantic_clues) == 1
    elif fixture_id == "P1C-E013":
        base = build_query_plan(
            query_id="",
            query_type="kis",
            source_text=review["source_text"],
            source_sha256=review["source_sha256"],
        )
        source = structure_query_plan(base)
        result = detect_capability_intents(source)
        assert source.status == "failed"
        assert result.status == "source_failed"
        assert result.plan_intents == ()
        assert result.clue_intents == ()
        assert result.warnings == (SOURCE_PLAN_FAILED,)
        assert len(result.canonical_digest) == 64
    elif fixture_id == "P1C-E014":
        source, _ = _actual_for_query("query-p1-1-kis")
        record = source.to_record()
        record["canonical_digest"] = "0" * 64
        with pytest.raises(Phase1CInputError, match="INVALID_SOURCE_PLAN"):
            detect_capability_intents(record)
    elif fixture_id == "P1C-E015":
        _, result = _actual_for_query("query-p1-23-kis")
        ocr = _clue_map(result)["sem-001"]["ocr"]
        assert ocr.reason_codes == ("LEXICAL_OCR_SLIDE_STRUCTURE",)
        malformed = result.to_record()
        malformed["clue_intents"][0]["intents"][2]["reason_codes"] *= 2
        _recompute(malformed)
        with pytest.raises(CapabilityIntentValidationError, match="unique"):
            CapabilityIntentEnvelopeV1.from_record(malformed)
    elif fixture_id == "P1C-E016":
        source, expected = _actual_for_query("query-p1-23-kis")
        monkeypatch.setattr(
            intent_module,
            "_OCR_LITERAL_FAMILIES",
            tuple(reversed(intent_module._OCR_LITERAL_FAMILIES)),
        )
        actual = detect_capability_intents(OrderedDict(reversed(source.to_record().items())))
        assert actual.to_record() == expected.to_record()
        assert actual.canonical_digest == expected.canonical_digest
    elif fixture_id == "P1C-E017":
        source, result = _actual_for_query("query-p1-1-kis")
        malformed = result.to_record()
        malformed["plan_intents"][0]["intent"] = "object"
        _recompute(malformed)
        with pytest.raises(CapabilityIntentValidationError, match="unknown intent"):
            CapabilityIntentEnvelopeV1.from_record(malformed, source_plan=source)
    elif fixture_id == "P1C-E018":
        source, _ = _actual_for_query("query-p1-1-kis")
        source_before = source.to_record()

        def explode(_source):
            raise RuntimeError("detector test injection")

        monkeypatch.setattr(intent_module, "_classify_valid_source", explode)
        result = detect_capability_intents(source)
        assert result.status == "detector_failed"
        assert result.plan_intents == ()
        assert result.clue_intents == ()
        assert result.warnings == (DETECTOR_FAILURE_INTENTS_IGNORED,)
        assert source.to_record() == source_before
        result.validate(source)
    else:  # pragma: no cover - fixture count/provenance test closes this registry
        raise AssertionError(f"uncovered synthetic fixture: {fixture_id}")


def test_historical_rows_remain_disabled_metadata_without_runtime_authority() -> None:
    assert len(HISTORICAL_ROWS) == 4
    for row in HISTORICAL_ROWS:
        assert row["promotion_mode"] == "historical_metadata_only"
        assert row["runtime_authority"] is False
        source = row["source_review_row"]
        assert source["label_authority"] == "historical_reference_only"
        assert source["current_year"] is False
        assert all(
            record["enabled"] is False
            and record["reason_codes"] == ["HISTORICAL_ARCHITECTURE_STRESS"]
            for record in source["proposed_plan_intents"] + source["proposed_clue_intents"]
        )


def _base_valid_envelope_record():
    source, result = _actual_for_query("query-p1-1-kis")
    return source, result.to_record()


def _extra_top(record: dict) -> None:
    record["extra"] = True


def _missing_top(record: dict) -> None:
    record.pop("warnings")


def _schema_bool(record: dict) -> None:
    record["schema_version"] = True


def _bad_source_digest_shape(record: dict) -> None:
    record["source_plan_digest"] = "BAD"


def _source_digest_mismatch(record: dict) -> None:
    record["source_plan_digest"] = "f" * 64


def _unknown_source_status(record: dict) -> None:
    record["source_plan_status"] = "other"


def _unknown_sidecar_status(record: dict) -> None:
    record["status"] = "other"


def _wrong_plan_scope(record: dict) -> None:
    record["plan_intents"][0]["intent"] = "visual"


def _unknown_intent(record: dict) -> None:
    record["clue_intents"][0]["intents"][0]["intent"] = "object"


def _unknown_confidence(record: dict) -> None:
    record["clue_intents"][0]["intents"][0]["confidence"] = "high"


def _unknown_reason(record: dict) -> None:
    record["clue_intents"][0]["intents"][0]["reason_codes"] = ["UNKNOWN_REASON"]


def _positive_ocr_reason(record: dict, reason: str) -> None:
    target = record["clue_intents"][0]["intents"][2]
    target.update(enabled=True, confidence="exact", reason_codes=[reason])


def _review_reason(record: dict) -> None:
    _positive_ocr_reason(record, "LEXICAL_OCR_PRICE_TEXT_UNSTRUCTURED")


def _synthetic_reason(record: dict) -> None:
    _positive_ocr_reason(record, "SYNTHETIC_CONTRACT_EXPECTATION")


def _historical_reason(record: dict) -> None:
    _positive_ocr_reason(record, "HISTORICAL_ARCHITECTURE_STRESS")


def _duplicate_intent(record: dict) -> None:
    record["plan_intents"].append(deepcopy(record["plan_intents"][-1]))


def _missing_fixed_intent(record: dict) -> None:
    record["plan_intents"].pop()


def _wrong_envelope_detector(record: dict) -> None:
    record["detector_version"] = "other"


def _wrong_record_detector(record: dict) -> None:
    record["plan_intents"][0]["detector_version"] = "other"


def _empty_reasons(record: dict) -> None:
    record["clue_intents"][0]["intents"][0]["reason_codes"] = []


def _duplicate_reasons(record: dict) -> None:
    record["clue_intents"][0]["intents"][0]["reason_codes"] *= 2


def _disabled_noncanonical(record: dict) -> None:
    record["plan_intents"][1]["reason_codes"] = ["QUERY_TYPE_QA"]


def _enabled_unknown(record: dict) -> None:
    record["plan_intents"][1].update(
        enabled=True,
        confidence="unknown",
        reason_codes=["QUERY_TYPE_QA"],
    )


def _invalid_clue_id(record: dict) -> None:
    record["clue_intents"][0]["clue_id"] = "raw-1"


def _warning_status_mismatch(record: dict) -> None:
    record["warnings"] = ["SOURCE_PLAN_PARTIAL"]


def _intent_extra_field(record: dict) -> None:
    record["plan_intents"][0]["extra"] = True


def _clue_extra_field(record: dict) -> None:
    record["clue_intents"][0]["extra"] = True


def _bool_enabled(record: dict) -> None:
    record["clue_intents"][0]["intents"][0]["enabled"] = 1


@pytest.mark.parametrize(
    "mutation,match,recompute",
    [
        (_extra_top, "fields mismatch", True),
        (_missing_top, "fields mismatch", True),
        (_schema_bool, "integer 1", True),
        (_bad_source_digest_shape, "lowercase 64-hex", True),
        (_source_digest_mismatch, "does not match source plan", True),
        (_unknown_source_status, "unknown source_plan_status", True),
        (_unknown_sidecar_status, "unknown sidecar status", True),
        (_wrong_plan_scope, "order/scope", True),
        (_unknown_intent, "unknown intent", True),
        (_unknown_confidence, "unknown confidence", True),
        (_unknown_reason, "unknown code", True),
        (_review_reason, "non-runtime reason", True),
        (_synthetic_reason, "non-runtime reason", True),
        (_historical_reason, "non-runtime reason", True),
        (_duplicate_intent, "count mismatch", True),
        (_missing_fixed_intent, "count mismatch", True),
        (_wrong_envelope_detector, "detector_version mismatch", True),
        (_wrong_record_detector, "intent detector_version mismatch", True),
        (_empty_reasons, "non-empty", True),
        (_duplicate_reasons, "unique", True),
        (_disabled_noncanonical, "disabled representation", True),
        (_enabled_unknown, "unknown confidence", True),
        (_invalid_clue_id, "invalid semantic clue_id", True),
        (_warning_status_mismatch, "warning/status", True),
        (_intent_extra_field, "intent fields mismatch", True),
        (_clue_extra_field, "clue intent fields mismatch", True),
        (_bool_enabled, "boolean", True),
        (lambda record: record.update(canonical_digest="0" * 64), "canonical_digest", False),
    ],
)
def test_low_level_validator_rejects_malformed_envelopes(
    mutation, match: str, recompute: bool
) -> None:
    source, record = _base_valid_envelope_record()
    mutation(record)
    if recompute and "canonical_digest" in record:
        _recompute(record)
    with pytest.raises(CapabilityIntentValidationError, match=match):
        CapabilityIntentEnvelopeV1.from_record(record, source_plan=source)


def test_validator_rejects_clue_order_and_reason_order_mismatches() -> None:
    source, result = _actual_for_query("query-p1-2-kis")
    wrong_clues = result.to_record()
    wrong_clues["clue_intents"].reverse()
    _recompute(wrong_clues)
    with pytest.raises(CapabilityIntentValidationError, match="exact Phase 1B clue order"):
        CapabilityIntentEnvelopeV1.from_record(wrong_clues, source_plan=source)

    wrong_reasons = result.to_record()
    temporal = wrong_reasons["clue_intents"][1]["intents"][1]
    assert len(temporal["reason_codes"]) == 2
    temporal["reason_codes"].reverse()
    _recompute(wrong_reasons)
    with pytest.raises(CapabilityIntentValidationError, match="canonical order"):
        CapabilityIntentEnvelopeV1.from_record(wrong_reasons, source_plan=source)


def test_invalid_source_validation_precedes_detector_failure_fallback(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source, _ = _actual_for_query("query-p1-1-kis")
    record = source.to_record()
    record["canonical_digest"] = "0" * 64

    def explode(_source):
        raise RuntimeError("must not run")

    monkeypatch.setattr(intent_module, "_classify_valid_source", explode)
    with pytest.raises(Phase1CInputError, match="INVALID_SOURCE_PLAN"):
        detect_capability_intents(record)


def test_canonical_bytes_digest_and_semantic_binding_are_exact() -> None:
    source, result = _actual_for_query("query-p1-23-kis")
    encoded = result.canonical_bytes()
    decoded = encoded.decode("utf-8")

    assert set(result.to_record()) == {
        "schema_version",
        "source_plan_digest",
        "source_plan_status",
        "intent_schema_version",
        "detector_version",
        "status",
        "plan_intents",
        "clue_intents",
        "warnings",
        "canonical_digest",
    }
    assert not encoded.startswith(b"\xef\xbb\xbf")
    assert not encoded.endswith(b"\n")
    assert b'": ' not in encoded
    assert b", " not in encoded
    assert "Slide bài giảng" not in decoded
    assert "\\u" not in decoded
    assert json.loads(encoded) == result.to_record()
    assert (
        result.canonical_digest
        == hashlib.sha256(result.canonical_bytes(include_digest=False)).hexdigest()
    )
    result.validate(source)

    changed = result.to_record()
    changed["source_plan_digest"] = "f" * 64
    assert _canonical_digest(changed) != result.canonical_digest
    changed = result.to_record()
    changed["canonical_digest"] = "f" * 64
    assert _canonical_digest(changed) == result.canonical_digest


def test_literal_registry_iteration_and_mapping_order_cannot_change_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source, expected = _actual_for_query("query-p1-23-kis")
    monkeypatch.setattr(
        intent_module,
        "_OCR_LITERAL_FAMILIES",
        tuple(reversed(intent_module._OCR_LITERAL_FAMILIES)),
    )
    monkeypatch.setattr(
        intent_module,
        "_COUNT_OBJECT_LITERALS",
        tuple(reversed(intent_module._COUNT_OBJECT_LITERALS)),
    )
    monkeypatch.setattr(
        intent_module,
        "_RELATION_LITERALS",
        tuple(reversed(intent_module._RELATION_LITERALS)),
    )
    reversed_source = OrderedDict(reversed(source.to_record().items()))
    actual = detect_capability_intents(reversed_source)
    assert actual.to_record() == expected.to_record()
    assert actual.canonical_bytes() == expected.canonical_bytes()
    assert actual.canonical_digest == expected.canonical_digest


def test_repeat_determinism_100_times_across_all_required_status_and_query_shapes() -> None:
    representative_sources = [
        _actual_for_query("query-p1-1-kis")[0],
        _actual_for_query("query-p1-12-kis")[0],
        _actual_for_query("query-p1-3-qa")[0],
        _actual_for_query("query-p1-16-trake")[0],
        _actual_for_query("query-p1-23-kis")[0],
        _build_source(
            "TRAKE không có nhãn sự kiện.",
            query_id="synthetic-repeat-raw-only",
            query_type="trake",
        ),
        structure_query_plan(
            build_query_plan(
                query_id="",
                query_type="kis",
                source_text="Nguồn failed hợp lệ.",
                source_sha256=_source_sha("Nguồn failed hợp lệ."),
            )
        ),
    ]
    expected = [detect_capability_intents(source) for source in representative_sources]
    assert {result.status for result in expected} == {
        "complete",
        "partial",
        "raw_only",
        "source_failed",
    }

    for _ in range(100):
        for source, target in zip(representative_sources, expected, strict=True):
            actual = detect_capability_intents(source)
            assert actual.canonical_bytes() == target.canonical_bytes()
            assert actual.canonical_digest == target.canonical_digest


def test_detector_failure_is_canonical_and_repeatable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    source, _ = _actual_for_query("query-p1-1-kis")

    def explode(_source):
        raise RuntimeError("deterministic test seam")

    monkeypatch.setattr(intent_module, "_classify_valid_source", explode)
    first = detect_capability_intents(source)
    for _ in range(100):
        repeated = detect_capability_intents(source)
        assert repeated.to_record() == first.to_record()
        assert repeated.canonical_digest == first.canonical_digest
    assert first.status == "detector_failed"
    assert first.warnings == (DETECTOR_FAILURE_INTENTS_IGNORED,)


def test_closed_ontology_reason_registry_and_scope_are_exact() -> None:
    assert C3_INTENT_ORDER == (
        "visual",
        "multi_shot",
        "temporal",
        "ocr",
        "asr",
        "count",
        "relation",
        "comparison",
        "negation",
        "qa",
        "trake",
        "symbolic",
    )
    assert len(C3_INTENT_ORDER) == 12
    assert PLAN_INTENT_ORDER == ("multi_shot", "qa", "trake", "symbolic")
    assert CLUE_INTENT_ORDER == (
        "visual",
        "temporal",
        "ocr",
        "asr",
        "count",
        "relation",
        "comparison",
        "negation",
    )
    assert len(REASON_CODE_ORDER) == 27
    assert REASON_CODE_ORDER[-4:] == (
        "QUERY_TYPE_TRAKE",
        "NO_AUTHORIZED_SIGNAL",
        "SYNTHETIC_CONTRACT_EXPECTATION",
        "HISTORICAL_ARCHITECTURE_STRESS",
    )
    assert "SYMBOLIC_RESERVED_NO_CURRENT_AUTHORITY" not in REASON_CODE_ORDER


def test_package_import_stays_pure_and_offline() -> None:
    script = """
import json
import sys
import backend.aic.search_v2.capability_intents
forbidden = [
    name for name in sys.modules
    if name in {"torch", "numpy", "spacy", "requests"}
    or name.startswith("backend.api")
    or name.startswith("backend.aic.service")
    or name.startswith("backend.aic.ocr")
]
print(json.dumps(sorted(forbidden)))
"""
    completed = subprocess.run(
        [sys.executable, "-c", script],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert json.loads(completed.stdout) == []


def test_source_plan_digest_recomputation_is_not_replaced_by_sidecar_validation() -> None:
    source, result = _actual_for_query("query-p1-1-kis")
    tampered_source = source.to_record()
    tampered_source["semantic_clues"][0]["clue_text"] = "tampered"
    tampered_source["canonical_digest"] = canonical_payload_sha256(tampered_source)

    with pytest.raises(Phase1CInputError, match="INVALID_SOURCE_PLAN"):
        detect_capability_intents(tampered_source)
    result.validate(source)


def test_valid_failed_source_digest_binds_all_semantic_fields() -> None:
    text = "Nguồn synthetic hợp lệ nhưng query id rỗng."
    source = structure_query_plan(
        build_query_plan(
            query_id="",
            query_type="kis",
            source_text=text,
            source_sha256=_source_sha(text),
        )
    )
    result = detect_capability_intents(source)
    assert result.status == "source_failed"
    assert result.source_plan_status == "failed"
    assert result.source_plan_digest == source.canonical_digest
    assert result.warnings == (SOURCE_PLAN_FAILED,)
    assert result.canonical_digest == _canonical_digest(result.to_record())


def test_no_runtime_envelope_contains_review_synthetic_or_historical_reasons() -> None:
    for row in CURRENT_YEAR_PLANS:
        result = detect_capability_intents(_source_for_current(row))
        reasons = {reason for record in result.plan_intents for reason in record.reason_codes} | {
            reason
            for clue in result.clue_intents
            for record in clue.intents
            for reason in record.reason_codes
        }
        assert reasons.isdisjoint(NON_RUNTIME_REASON_CODES)
