"""Phase 2A execution-budget contract, fixture, and property tests."""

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
import backend.aic.search_v2.execution_budget as budget_module
from backend.aic.search_v2.capability_intents import detect_capability_intents
from backend.aic.search_v2.execution_budget import (
    ASR_EXECUTION_UNAVAILABLE,
    BUDGET_SCOPE,
    EVIDENCE_RECORD_CAP_EXCEEDED,
    EXECUTION_PLAN_SCHEMA_VERSION,
    INTENT_DETECTOR_FAILED,
    LOCKED_PROFILE_DIGEST,
    LOCKED_PROFILE_ID,
    OCR_OPTIONAL_OMITTED,
    OPTIONAL_CLUES_OMITTED,
    PLAN_STATUS_ORDER,
    PLANNER_VERSION,
    RAW_BASELINE_RECORD,
    REQUIRED_CLUES_EXCEED_CAP,
    RETURNED_ROW_CAP_EXCEEDED,
    SOURCE_PLAN_FAILED,
    SOURCE_PLAN_PARTIAL_COVERAGE,
    SOURCE_PLAN_RAW_ONLY,
    STOP_REASON_ORDER,
    TOTAL_CALL_CAP_EXCEEDED,
    UNIQUE_CANDIDATE_CAP_EXCEEDED,
    VISUAL_ARM_CAP_INSUFFICIENT,
    VISUAL_ARM_ORDER,
    ExecutionBudgetProfileV1,
    ExecutionBudgetValidationError,
    ExecutionPlanEnvelopeV1,
    ExecutionPlanValidationError,
    Phase2AInputError,
    locked_execution_budget_profile_v1,
    plan_execution,
)
from backend.aic.search_v2.query_plan import (
    build_query_plan,
    canonical_payload_sha256,
)
from backend.aic.search_v2.semantic_structurer import structure_query_plan

FIXTURE_PATH = Path(__file__).parent / "fixtures" / "aic_search_v2_phase2a_budget_v1.jsonl"
SOURCE_REVIEW_PATH = (
    Path(__file__).parents[1]
    / "docs"
    / "Plans"
    / "AIC_SearchV2_Phase2A_Budget_Fixtures_CANDIDATE_2026-08-25.jsonl"
)
PHASE1C_FIXTURE_PATH = Path(__file__).parent / "fixtures" / "aic_search_v2_phase1c_intents_v1.jsonl"
PROMOTED_FIXTURE_SHA256 = "1d055110711713af58e9c2d86c6dff6362979a77dca1f5ebb4c30dd974c3e3df"
SOURCE_REVIEW_SHA256 = "33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26"
PROMOTION_VERSION = "phase2a-locked-review-metadata-v1"


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


FIXTURE_ROWS = _rows(FIXTURE_PATH)
MANIFEST = FIXTURE_ROWS[0]
CURRENT_YEAR_ROWS = [
    row
    for row in FIXTURE_ROWS
    if row["fixture_class"] == "current_year_budget_simulation_candidate"
]
SYNTHETIC_ROWS = [row for row in FIXTURE_ROWS if row["fixture_class"] == "synthetic_contract_edge"]
CURRENT_BY_QUERY = {row["query_id"]: row for row in CURRENT_YEAR_ROWS}
PHASE1C_ROWS = _rows(PHASE1C_FIXTURE_PATH)
PHASE1C_BY_QUERY = {
    row["query_id"]: row for row in PHASE1C_ROWS if row["fixture_class"] == "current_year_plan"
}


def _canonical_line(record: dict) -> bytes:
    return (
        json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
        + b"\n"
    )


def _source_sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _source_and_intents(query_id: str):
    row = PHASE1C_BY_QUERY[query_id]
    source = structure_query_plan(
        build_query_plan(
            query_id=row["query_id"],
            query_type=row["query_type"],
            source_text=row["source_text"],
            source_sha256=row["source_sha256"],
        )
    )
    intents = detect_capability_intents(source)
    assert source.canonical_digest == row["source_plan_digest"]
    assert intents.to_record() == row["expected_envelope"]
    return source, intents


def _source_from_text(
    text: str,
    *,
    query_id: str = "synthetic-phase2a-kis",
    query_type: str = "kis",
):
    source = structure_query_plan(
        build_query_plan(
            query_id=query_id,
            query_type=query_type,
            source_text=text,
            source_sha256=_source_sha(text),
        )
    )
    return source, detect_capability_intents(source)


def _four_clue_source():
    return _source_from_text("A. Sau đó, B. Sau đó, C. Sau đó, D.")


def _profile(**updates) -> ExecutionBudgetProfileV1:
    record = locked_execution_budget_profile_v1().to_record()
    record.update(updates)
    record["canonical_digest"] = canonical_payload_sha256(record)
    return ExecutionBudgetProfileV1.from_record(record)


def _invalid_profile_record(**updates) -> dict:
    record = locked_execution_budget_profile_v1().to_record()
    record.update(updates)
    record["canonical_digest"] = canonical_payload_sha256(record)
    return record


def _recompute_plan(record: dict) -> dict:
    record["canonical_digest"] = canonical_payload_sha256(record)
    return record


def _load_external(record: dict, source, intents, profile):
    return ExecutionPlanEnvelopeV1.from_record(
        record,
        source_plan=source,
        capability_intents=intents,
        budget_profile=profile,
    )


def _project_work_item(item: dict) -> dict:
    keys = (
        "call_count",
        "capability",
        "channel_id",
        "evidence_record_upper_bound",
        "returned_row_upper_bound",
        "state",
        "top_k",
    )
    return {key: item[key] for key in keys}


def test_promoted_fixture_is_exact_deterministic_non_oracle_transformation() -> None:
    raw = FIXTURE_PATH.read_bytes()
    source_raw = subprocess.run(
        ["git", "cat-file", "blob", "c655c8bba771fe66d0b85ba201af9486353b15b6"],
        check=True,
        capture_output=True,
    ).stdout
    assert hashlib.sha256(source_raw).hexdigest() == SOURCE_REVIEW_SHA256
    source_rows = [json.loads(line) for line in source_raw.splitlines()]
    reconstructed = b"".join(
        [_canonical_line(MANIFEST), *(_canonical_line(row) for row in source_rows[1:])]
    )

    assert raw == reconstructed
    assert hashlib.sha256(raw).hexdigest() == PROMOTED_FIXTURE_SHA256
    assert raw.count(b"\n") == 56
    assert raw.count(b"\r\n") == 0
    assert raw.endswith(b"\n")
    assert not raw.startswith(b"\xef\xbb\xbf")
    assert len(FIXTURE_ROWS) == 56
    assert Counter(row["fixture_class"] for row in FIXTURE_ROWS) == {
        "promotion_manifest": 1,
        "current_year_budget_simulation_candidate": 25,
        "synthetic_contract_edge": 30,
    }
    assert MANIFEST["promotion_version"] == PROMOTION_VERSION
    assert MANIFEST["source_frozen_review_jsonl_sha256"] == SOURCE_REVIEW_SHA256
    assert MANIFEST["budget_profile_id"] == LOCKED_PROFILE_ID
    assert MANIFEST["budget_profile_digest"] == LOCKED_PROFILE_DIGEST
    assert MANIFEST["budget_profile"] == locked_execution_budget_profile_v1().to_record()
    assert "planner" not in " ".join(MANIFEST["mechanical_rules"]).lower()


def test_locked_profile_schema_values_digest_and_canonical_bytes_are_exact() -> None:
    profile = locked_execution_budget_profile_v1()
    assert len(profile.to_record()) == 21
    assert profile.profile_id == LOCKED_PROFILE_ID
    assert profile.canonical_digest == LOCKED_PROFILE_DIGEST
    assert profile.visual_arm_order == VISUAL_ARM_ORDER
    assert profile.optional_channel_order == ("ocr_b",)
    assert dict(profile.top_k_per_channel) == {
        "arm1": 100,
        "arm2": 100,
        "arm3": 100,
        "ocr_b": 300,
    }
    assert hashlib.sha256(profile.canonical_bytes(include_digest=False)).hexdigest() == (
        LOCKED_PROFILE_DIGEST
    )
    assert not profile.canonical_bytes().endswith(b"\n")
    assert not profile.canonical_bytes().startswith(b"\xef\xbb\xbf")
    assert b'": ' not in profile.canonical_bytes()
    profile.validate()


@pytest.mark.parametrize(
    "mutation,match",
    [
        (lambda record: record.update(extra=True), "fields mismatch"),
        (lambda record: record.pop("max_clues"), "fields mismatch"),
        (lambda record: record.update(schema_version=True), "plain integer|integer 1"),
        (lambda record: record.update(max_clues=1.5), "plain integer"),
        (lambda record: record.update(max_clues=-1), "positive"),
        (lambda record: record.update(max_optional_channels_per_clue=-1), "nonnegative"),
        (lambda record: record.update(per_channel_timeout_ms=0), "positive"),
        (lambda record: record.update(total_deadline_ms=0), "positive"),
        (
            lambda record: record.update(total_deadline_ms=9999),
            "greater than or equal",
        ),
        (lambda record: record.update(visual_arm_order=["arm1", "arm2"]), "canonical"),
        (lambda record: record.update(optional_channel_order=[]), "canonical"),
        (
            lambda record: record["top_k_per_channel"].update(extra=1),
            "keys must exactly",
        ),
        (lambda record: record["top_k_per_channel"].update(arm1=True), "plain integer"),
        (lambda record: record.update(canonical_digest="0" * 64), "does not match"),
    ],
)
def test_profile_validator_rejects_closed_schema_type_and_digest_errors(
    mutation, match: str
) -> None:
    record = locked_execution_budget_profile_v1().to_record()
    mutation(record)
    if record.get("canonical_digest") != "0" * 64:
        record["canonical_digest"] = canonical_payload_sha256(record)
    with pytest.raises(ExecutionBudgetValidationError, match=match):
        ExecutionBudgetProfileV1.from_record(record)


@pytest.mark.parametrize(
    "row", CURRENT_YEAR_ROWS, ids=[row["query_id"] for row in CURRENT_YEAR_ROWS]
)
def test_all_25_current_year_plans_match_independently_promoted_expectations(
    row: dict,
) -> None:
    source, intents = _source_and_intents(row["query_id"])
    profile = locked_execution_budget_profile_v1()
    plan = plan_execution(source, intents, profile)
    record = plan.to_record()

    assert source.canonical_digest == row["source_plan_digest"]
    assert source.status == row["source_plan_status"]
    assert intents.canonical_digest == row["capability_intent_digest"]
    assert plan.status == row["expected_planner_status"]
    assert list(plan.stop_reasons) == row["expected_stop_reasons"]
    assert list(plan.warnings) == row["expected_warnings"]
    assert len(plan.clue_plans) == row["clue_count"]
    assert plan.budget_profile_id == row["budget_profile_candidate_id"]
    assert plan.budget_profile_digest == row["budget_profile_digest"]
    assert record["execution_plan_schema_version"] == EXECUTION_PLAN_SCHEMA_VERSION
    assert record["planner_version"] == PLANNER_VERSION
    assert record["budget_scope"] == BUDGET_SCOPE
    assert record["raw_baseline"] == RAW_BASELINE_RECORD

    expected_clues = row["planned_work"]["clue_plans"]
    actual_clues = record["clue_plans"]
    for actual, expected in zip(actual_clues, expected_clues, strict=True):
        assert actual["clue_id"] == expected["clue_id"]
        assert actual["required"] is expected["required"]
        assert actual["requested_intents"] == expected["requested_intents"]
        assert actual["status"] == expected["status"]
        assert [_project_work_item(item) for item in actual["execution_work_items"]] == (
            expected["execution_work_items"]
        )
        for item in actual["execution_work_items"]:
            if item["state"] == "authorized":
                assert item["required"] is expected["required"]
                assert item["timeout_ms"] == 10000
                assert item["stop_reasons"] == []

    assert (
        plan.usage_upper_bounds.planned_retrieval_calls
        == row["planned_work"]["planned_total_calls"]
    )
    assert plan.usage_upper_bounds.planned_visual_calls == row["planned_work"]["visual_calls"]
    assert plan.usage_upper_bounds.planned_optional_calls == row["planned_work"]["ocr_calls"]
    assert (
        plan.usage_upper_bounds.returned_row_upper_bound
        == row["usage_upper_bounds"]["returned_rows"]
    )
    assert (
        plan.usage_upper_bounds.evidence_record_upper_bound
        == row["usage_upper_bounds"]["evidence_records"]
    )
    assert (
        plan.canonical_digest
        == hashlib.sha256(plan.canonical_bytes(include_digest=False)).hexdigest()
    )
    plan.validate(
        source_plan=source,
        capability_intents=intents,
        budget_profile=profile,
    )


def test_current_year_summary_call_distribution_q12_and_asr_are_exact() -> None:
    plans = []
    for row in CURRENT_YEAR_ROWS:
        source, intents = _source_and_intents(row["query_id"])
        plans.append(plan_execution(source, intents, locked_execution_budget_profile_v1()))
    statuses = Counter(plan.status for plan in plans)
    calls = sorted(plan.usage_upper_bounds.planned_retrieval_calls for plan in plans)

    assert len(plans) == 25
    assert sum(len(plan.clue_plans) for plan in plans) == 41
    assert statuses == {"complete": 24, "partial": 1}
    assert max(calls) == 9
    assert calls[12] == 6
    assert calls[23] == 9
    assert max(plan.usage_upper_bounds.returned_row_upper_bound for plan in plans) == 1200
    assert max(plan.usage_upper_bounds.evidence_record_upper_bound for plan in plans) == 1200

    q12 = plans[list(CURRENT_BY_QUERY).index("query-p1-12-kis")]
    assert q12.status == "complete"
    assert q12.warnings == (SOURCE_PLAN_PARTIAL_COVERAGE,)
    assert tuple(clue.clue_id for clue in q12.clue_plans) == ("sem-001",)
    assert not any(item.capability == "ocr" for item in q12.clue_plans[0].execution_work_items)
    assert q12.usage_upper_bounds.planned_visual_calls == 3

    q22 = plans[list(CURRENT_BY_QUERY).index("query-p1-22-kis")]
    assert q22.status == "partial"
    assert q22.stop_reasons == (ASR_EXECUTION_UNAVAILABLE,)
    asr = [item for item in q22.clue_plans[0].execution_work_items if item.capability == "asr"]
    assert len(asr) == 1
    assert asr[0].state == "requested_unavailable"
    assert asr[0].call_count == 0
    assert asr[0].top_k is None
    assert q22.usage_upper_bounds.asr_requested_unavailable_count == 1


def _assert_expected_plan(plan, row: dict) -> None:
    assert plan.status == row["expected_planner_status"]
    assert list(plan.stop_reasons) == row["expected_stop_reasons"]
    assert plan.raw_baseline.to_record() == RAW_BASELINE_RECORD


@pytest.mark.parametrize("row", SYNTHETIC_ROWS, ids=[row["fixture_id"] for row in SYNTHETIC_ROWS])
def test_all_30_locked_synthetic_contract_rows(row: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    fixture_id = row["fixture_id"]
    profile = locked_execution_budget_profile_v1()
    visual_source, visual_intents = _source_and_intents("query-p1-1-kis")
    ocr_source, ocr_intents = _source_and_intents("query-p1-23-kis")
    three_source, three_intents = _source_and_intents("query-p1-24-kis")

    if fixture_id == "P2A-E001":
        with pytest.raises(ExecutionBudgetValidationError):
            ExecutionBudgetProfileV1.from_record(_invalid_profile_record(max_clues=0))
        return
    if fixture_id == "P2A-E002":
        plan = plan_execution(visual_source, visual_intents, _profile(max_clues=1))
    elif fixture_id == "P2A-E003":
        demands = tuple(
            budget_module._ClueDemandV1(f"sem-{index:03d}", index < 4, ("visual",))
            for index in range(1, 5)
        )
        plan = budget_module._plan_demands_v1(
            source_plan_digest="1" * 64,
            source_plan_status="complete",
            capability_intent_digest="2" * 64,
            capability_intent_status="complete",
            requested_plan_intents=(),
            demands=demands,
            profile=profile,
        )
        assert [clue.status for clue in plan.clue_plans] == [
            "authorized",
            "authorized",
            "authorized",
            "omitted_optional",
        ]
    elif fixture_id == "P2A-E004":
        source, intents = _four_clue_source()
        plan = plan_execution(source, intents, profile)
    elif fixture_id == "P2A-E005":
        plan = plan_execution(visual_source, visual_intents, _profile(max_visual_arms_per_clue=3))
    elif fixture_id == "P2A-E006":
        plan = plan_execution(visual_source, visual_intents, _profile(max_visual_arms_per_clue=2))
    elif fixture_id == "P2A-E007":
        plan = plan_execution(ocr_source, ocr_intents, _profile(max_optional_channels_per_clue=1))
    elif fixture_id == "P2A-E008":
        plan = plan_execution(ocr_source, ocr_intents, _profile(max_optional_channels_per_clue=0))
    elif fixture_id == "P2A-E009":
        source, intents = _source_and_intents("query-p1-22-kis")
        plan = plan_execution(source, intents, profile)
    elif fixture_id == "P2A-E010":
        plan = plan_execution(ocr_source, ocr_intents, profile)
    elif fixture_id == "P2A-E011":
        source, intents = _source_from_text("TRAKE không có nhãn sự kiện.", query_type="trake")
        plan = plan_execution(source, intents, profile)
    elif fixture_id == "P2A-E012":
        source, intents = _source_and_intents("query-p1-12-kis")
        plan = plan_execution(source, intents, profile)
        assert plan.warnings == (SOURCE_PLAN_PARTIAL_COVERAGE,)
    elif fixture_id == "P2A-E013":
        text = "Nguồn hợp lệ nhưng query id rỗng."
        source = structure_query_plan(
            build_query_plan(
                query_id="",
                query_type="kis",
                source_text=text,
                source_sha256=_source_sha(text),
            )
        )
        intents = detect_capability_intents(source)
        plan = plan_execution(source, intents, profile)
    elif fixture_id == "P2A-E014":
        source, _ = _source_and_intents("query-p1-1-kis")

        def explode(_source):
            raise RuntimeError("detector failure fixture")

        monkeypatch.setattr(intent_module, "_classify_valid_source", explode)
        intents = detect_capability_intents(source)
        plan = plan_execution(source, intents, profile)
    elif fixture_id == "P2A-E015":
        record = visual_source.to_record()
        record["canonical_digest"] = "0" * 64
        with pytest.raises(Phase2AInputError, match="INVALID_SOURCE_PLAN"):
            plan_execution(record, visual_intents, profile)
        return
    elif fixture_id == "P2A-E016":
        record = visual_intents.to_record()
        record["canonical_digest"] = "0" * 64
        with pytest.raises(Phase2AInputError, match="INVALID_CAPABILITY_INTENT"):
            plan_execution(visual_source, record, profile)
        return
    elif fixture_id == "P2A-E017":
        record = profile.to_record()
        record["canonical_digest"] = "0" * 64
        with pytest.raises(Phase2AInputError, match="INVALID_BUDGET_PROFILE"):
            plan_execution(visual_source, visual_intents, record)
        return
    elif fixture_id == "P2A-E018":
        plan = plan_execution(
            three_source,
            three_intents,
            _profile(
                max_total_retrieval_calls=9,
                max_total_returned_rows=900,
                max_unique_candidates=900,
                max_evidence_records=900,
            ),
        )
    elif fixture_id == "P2A-E019":
        plan = plan_execution(
            three_source,
            three_intents,
            _profile(
                max_total_retrieval_calls=8,
                max_total_returned_rows=899,
                max_unique_candidates=899,
                max_evidence_records=899,
            ),
        )
    elif fixture_id == "P2A-E020":
        plan = plan_execution(
            ocr_source,
            ocr_intents,
            _profile(
                max_total_retrieval_calls=4,
                max_total_returned_rows=600,
                max_unique_candidates=600,
                max_evidence_records=600,
            ),
        )
    elif fixture_id == "P2A-E021":
        plan = plan_execution(
            ocr_source,
            ocr_intents,
            _profile(
                max_total_retrieval_calls=3,
                max_total_returned_rows=599,
                max_unique_candidates=599,
                max_evidence_records=599,
            ),
        )
    elif fixture_id == "P2A-E022":
        plan = plan_execution(
            visual_source,
            visual_intents,
            _profile(
                max_videos_for_refinement=0,
                max_clues_per_video=0,
                max_rows_scored=0,
            ),
        )
        assert plan.downstream_caps.max_rows_scored == 0
    elif fixture_id == "P2A-E023":
        with pytest.raises(ExecutionBudgetValidationError):
            ExecutionBudgetProfileV1.from_record(_invalid_profile_record(per_channel_timeout_ms=0))
        return
    elif fixture_id == "P2A-E024":
        with pytest.raises(ExecutionBudgetValidationError):
            ExecutionBudgetProfileV1.from_record(_invalid_profile_record(total_deadline_ms=0))
        return
    elif fixture_id == "P2A-E025":
        first = plan_execution(visual_source, visual_intents, profile)
        second = plan_execution(
            OrderedDict(reversed(visual_source.to_record().items())),
            OrderedDict(reversed(visual_intents.to_record().items())),
            OrderedDict(reversed(profile.to_record().items())),
        )
        assert first.to_record() == second.to_record()
        plan = first
    elif fixture_id == "P2A-E026":
        record = profile.to_record()
        record["extra"] = True
        with pytest.raises(Phase2AInputError, match="INVALID_BUDGET_PROFILE"):
            plan_execution(visual_source, visual_intents, record)
        return
    elif fixture_id == "P2A-E027":
        record = plan_execution(visual_source, visual_intents, profile).to_record()
        record["stop_reasons"] = ["UNKNOWN_REASON"]
        _recompute_plan(record)
        with pytest.raises(ExecutionPlanValidationError, match="unknown"):
            _load_external(record, visual_source, visual_intents, profile)
        return
    elif fixture_id == "P2A-E028":
        with pytest.raises(ExecutionBudgetValidationError):
            ExecutionBudgetProfileV1.from_record(_invalid_profile_record(max_clues=True))
        return
    elif fixture_id == "P2A-E029":
        source, intents = _source_and_intents("query-p1-2-kis")
        record = plan_execution(source, intents, profile).to_record()
        record["clue_plans"].append(deepcopy(record["clue_plans"][0]))
        _recompute_plan(record)
        with pytest.raises(ExecutionPlanValidationError, match="duplicate|order"):
            _load_external(record, source, intents, profile)
        return
    elif fixture_id == "P2A-E030":
        source, intents = _source_and_intents("query-p1-2-kis")
        record = plan_execution(source, intents, profile).to_record()
        record["clue_plans"].pop(0)
        _recompute_plan(record)
        with pytest.raises(ExecutionPlanValidationError, match="coverage|order"):
            _load_external(record, source, intents, profile)
        return
    else:  # pragma: no cover - manifest count test closes the registry
        raise AssertionError(f"uncovered synthetic fixture {fixture_id}")

    _assert_expected_plan(plan, row)


@pytest.mark.parametrize(
    "query_id",
    [
        "query-p1-1-kis",
        "query-p1-2-kis",
        "query-p1-15-qa",
        "query-p1-22-kis",
        "query-p1-23-kis",
        "query-p1-24-kis",
    ],
)
def test_generated_profiles_never_exceed_caps_or_drop_required_clues(query_id: str) -> None:
    source, intents = _source_and_intents(query_id)
    for index in range(48):
        profile = _profile(
            max_clues=1 + index % 4,
            max_visual_arms_per_clue=1 + index % 3,
            max_optional_channels_per_clue=index % 2,
            max_total_retrieval_calls=(1, 3, 4, 6, 8, 9, 12)[index % 7],
            max_total_returned_rows=(100, 299, 300, 599, 600, 899, 900, 1200, 1800)[index % 9],
            max_unique_candidates=(100, 299, 300, 599, 600, 899, 900, 1200, 1800)[(index * 2) % 9],
            max_evidence_records=(100, 299, 300, 599, 600, 899, 900, 1200, 1800)[(index * 3) % 9],
        )
        plan = plan_execution(source, intents, profile)
        usage = plan.usage_upper_bounds
        assert usage.planned_clue_count <= profile.max_clues
        assert usage.planned_retrieval_calls <= profile.max_total_retrieval_calls
        assert usage.returned_row_upper_bound <= profile.max_total_returned_rows
        assert usage.returned_row_upper_bound <= profile.max_unique_candidates
        assert usage.evidence_record_upper_bound <= profile.max_evidence_records
        assert plan.raw_baseline.to_record() == RAW_BASELINE_RECORD
        if plan.status == "refused":
            assert usage.planned_retrieval_calls == 0
            assert all(clue.status == "refused" for clue in plan.clue_plans)
        elif plan.status in {"complete", "partial"}:
            source_required = {clue.clue_id for clue in source.semantic_clues if clue.required}
            planned_required = {
                clue.clue_id
                for clue in plan.clue_plans
                if clue.required and clue.status in {"authorized", "partial"}
            }
            assert planned_required == source_required
            for clue in plan.clue_plans:
                visual = tuple(
                    item.channel_id
                    for item in clue.execution_work_items
                    if item.capability == "visual" and item.state == "authorized"
                )
                assert visual in {(), VISUAL_ARM_ORDER}
                for item in clue.execution_work_items:
                    if item.state == "authorized":
                        assert item.top_k == profile.top_k_per_channel[item.channel_id]


@pytest.mark.parametrize(
    "caps,reason",
    [
        ({"max_total_retrieval_calls": 3}, TOTAL_CALL_CAP_EXCEEDED),
        ({"max_total_returned_rows": 599}, RETURNED_ROW_CAP_EXCEEDED),
        ({"max_unique_candidates": 599}, UNIQUE_CANDIDATE_CAP_EXCEEDED),
        ({"max_evidence_records": 599}, EVIDENCE_RECORD_CAP_EXCEEDED),
    ],
)
def test_optional_ocr_overflow_one_cap_at_a_time_retains_required_visual(
    caps: dict, reason: str
) -> None:
    source, intents = _source_and_intents("query-p1-23-kis")
    plan = plan_execution(source, intents, _profile(**caps))
    assert plan.status == "partial"
    assert OCR_OPTIONAL_OMITTED in plan.stop_reasons
    assert reason in plan.stop_reasons
    assert plan.usage_upper_bounds.planned_visual_calls == 3
    assert plan.usage_upper_bounds.planned_optional_calls == 0
    assert plan.usage_upper_bounds.planned_retrieval_calls == 3
    ocr = [item for item in plan.clue_plans[0].execution_work_items if item.capability == "ocr"]
    assert len(ocr) == 1 and ocr[0].state == "omitted_optional"


@pytest.mark.parametrize(
    "source_kind,caps,reason",
    [
        ("four", {"max_clues": 3}, REQUIRED_CLUES_EXCEED_CAP),
        ("three", {"max_visual_arms_per_clue": 2}, VISUAL_ARM_CAP_INSUFFICIENT),
        ("three", {"max_total_retrieval_calls": 8}, TOTAL_CALL_CAP_EXCEEDED),
        ("three", {"max_total_returned_rows": 899}, RETURNED_ROW_CAP_EXCEEDED),
        ("three", {"max_unique_candidates": 899}, UNIQUE_CANDIDATE_CAP_EXCEEDED),
        ("three", {"max_evidence_records": 899}, EVIDENCE_RECORD_CAP_EXCEEDED),
    ],
)
def test_required_visual_overflow_refuses_zero_structured_work(
    source_kind: str, caps: dict, reason: str
) -> None:
    source, intents = (
        _four_clue_source() if source_kind == "four" else _source_and_intents("query-p1-24-kis")
    )
    plan = plan_execution(source, intents, _profile(**caps))
    assert plan.status == "refused"
    assert reason in plan.stop_reasons
    assert plan.usage_upper_bounds.planned_retrieval_calls == 0
    assert plan.usage_upper_bounds.returned_row_upper_bound == 0
    assert all(not clue.execution_work_items for clue in plan.clue_plans)
    assert plan.raw_baseline.to_record() == RAW_BASELINE_RECORD


def test_cap_monotonicity_and_optional_capacity_do_not_remove_required_visual() -> None:
    source, intents = _source_and_intents("query-p1-23-kis")
    call_plans = [
        plan_execution(source, intents, _profile(max_total_retrieval_calls=cap))
        for cap in (3, 4, 5, 12)
    ]
    assert [plan.usage_upper_bounds.planned_retrieval_calls for plan in call_plans] == [
        3,
        4,
        4,
        4,
    ]
    assert all(plan.usage_upper_bounds.planned_visual_calls == 3 for plan in call_plans)
    assert all(
        tuple(
            item.channel_id
            for item in plan.clue_plans[0].execution_work_items
            if item.capability == "visual"
        )
        == VISUAL_ARM_ORDER
        for plan in call_plans
    )

    optional_plans = [
        plan_execution(source, intents, _profile(max_optional_channels_per_clue=cap))
        for cap in (0, 1)
    ]
    assert [plan.usage_upper_bounds.planned_optional_calls for plan in optional_plans] == [0, 1]
    assert all(plan.usage_upper_bounds.planned_visual_calls == 3 for plan in optional_plans)
    assert all(plan.raw_baseline.to_record() == RAW_BASELINE_RECORD for plan in optional_plans)


def _mutate_extra(record: dict) -> None:
    record["extra"] = True


def _mutate_unknown_status(record: dict) -> None:
    record["status"] = "degraded"


def _mutate_wrong_clue_order(record: dict) -> None:
    record["clue_plans"].reverse()


def _mutate_wrong_requested(record: dict) -> None:
    record["clue_plans"][0]["requested_intents"] = ["visual", "ocr"]


def _mutate_duplicate_work(record: dict) -> None:
    record["clue_plans"][0]["execution_work_items"].append(
        deepcopy(record["clue_plans"][0]["execution_work_items"][0])
    )


def _mutate_wrong_topk(record: dict) -> None:
    record["clue_plans"][0]["execution_work_items"][0]["top_k"] = 99


def _mutate_wrong_timeout(record: dict) -> None:
    record["clue_plans"][0]["execution_work_items"][0]["timeout_ms"] = 9999


def _mutate_usage(record: dict) -> None:
    record["usage_upper_bounds"]["planned_retrieval_calls"] += 1


def _mutate_raw(record: dict) -> None:
    record["raw_baseline"]["unchanged"] = False


def _mutate_downstream(record: dict) -> None:
    record["downstream_caps"]["max_rows_scored"] -= 1


def _mutate_clue_required(record: dict) -> None:
    record["clue_plans"][0]["required"] = False


def _mutate_clue_count_bool(record: dict) -> None:
    record["clue_plans"][0]["planned_call_count"] = True


@pytest.mark.parametrize(
    "mutation,match,recompute",
    [
        (_mutate_extra, "fields mismatch", True),
        (_mutate_unknown_status, "unknown planner status", True),
        (_mutate_wrong_clue_order, "order", True),
        (_mutate_wrong_requested, "requested intents", True),
        (_mutate_duplicate_work, "duplicate work", True),
        (_mutate_wrong_topk, "top_k", True),
        (_mutate_wrong_timeout, "timeout", True),
        (_mutate_usage, "usage totals", True),
        (_mutate_raw, "raw baseline", True),
        (_mutate_downstream, "downstream cap", True),
        (_mutate_clue_required, "required flag", True),
        (_mutate_clue_count_bool, "plain integer", True),
        (lambda record: record.update(canonical_digest="0" * 64), "allocation|digest", False),
    ],
)
def test_external_plan_validator_rejects_malformed_or_detached_envelopes(
    mutation, match: str, recompute: bool
) -> None:
    source, intents = _source_and_intents("query-p1-2-kis")
    profile = locked_execution_budget_profile_v1()
    record = plan_execution(source, intents, profile).to_record()
    mutation(record)
    if recompute and "canonical_digest" in record:
        _recompute_plan(record)
    with pytest.raises(ExecutionPlanValidationError, match=match):
        _load_external(record, source, intents, profile)


def test_canonical_but_required_visual_disabled_intent_is_rejected_before_planning() -> None:
    source, intents = _source_and_intents("query-p1-1-kis")
    record = intents.to_record()
    visual = record["clue_intents"][0]["intents"][0]
    visual.update(
        enabled=False,
        confidence="unknown",
        reason_codes=["NO_AUTHORIZED_SIGNAL"],
    )
    record["canonical_digest"] = canonical_payload_sha256(record)
    with pytest.raises(Phase2AInputError, match="INVALID_CAPABILITY_INTENT"):
        plan_execution(source, record, locked_execution_budget_profile_v1())


def test_execution_plan_and_nested_closed_field_sets_are_exact() -> None:
    source, intents = _source_and_intents("query-p1-23-kis")
    record = plan_execution(source, intents, locked_execution_budget_profile_v1()).to_record()
    assert set(record) == budget_module._PLAN_FIELDS
    assert set(record["clue_plans"][0]) == budget_module._CLUE_PLAN_FIELDS
    assert all(
        set(item) == budget_module._WORK_ITEM_FIELDS
        for item in record["clue_plans"][0]["execution_work_items"]
    )
    assert set(record["downstream_caps"]) == budget_module._DOWNSTREAM_CAP_FIELDS
    assert set(record["usage_upper_bounds"]) == budget_module._USAGE_FIELDS
    assert set(record["raw_baseline"]) == budget_module._RAW_BASELINE_FIELDS


def test_canonical_serialization_digest_binding_and_mapping_order_are_exact() -> None:
    source, intents = _source_and_intents("query-p1-23-kis")
    profile = locked_execution_budget_profile_v1()
    expected = plan_execution(source, intents, profile)
    actual = plan_execution(
        OrderedDict(reversed(source.to_record().items())),
        OrderedDict(reversed(intents.to_record().items())),
        OrderedDict(reversed(profile.to_record().items())),
    )
    assert actual.to_record() == expected.to_record()
    assert actual.canonical_bytes() == expected.canonical_bytes()
    assert actual.canonical_digest == expected.canonical_digest
    assert not actual.canonical_bytes().startswith(b"\xef\xbb\xbf")
    assert not actual.canonical_bytes().endswith(b"\n")
    assert b'": ' not in actual.canonical_bytes()
    assert b", " not in actual.canonical_bytes()
    assert "không" not in actual.canonical_bytes().decode("utf-8")

    changed = actual.to_record()
    changed["budget_profile_digest"] = "f" * 64
    assert canonical_payload_sha256(changed) != actual.canonical_digest
    changed = actual.to_record()
    changed["canonical_digest"] = "f" * 64
    assert canonical_payload_sha256(changed) == actual.canonical_digest


def test_repeat_determinism_at_least_800_representative_executions() -> None:
    complete = _source_and_intents("query-p1-1-kis")
    q12 = _source_and_intents("query-p1-12-kis")
    asr = _source_and_intents("query-p1-22-kis")
    ocr = _source_and_intents("query-p1-23-kis")
    three = _source_and_intents("query-p1-24-kis")
    raw = _source_from_text("TRAKE không có nhãn sự kiện.", query_type="trake")
    cases = [
        (*complete, locked_execution_budget_profile_v1()),
        (*ocr, _profile(max_total_retrieval_calls=3)),
        (*asr, locked_execution_budget_profile_v1()),
        (*raw, locked_execution_budget_profile_v1()),
        (*three, _profile(max_total_retrieval_calls=8)),
        (*q12, locked_execution_budget_profile_v1()),
        (*three, locked_execution_budget_profile_v1()),
        (*_source_and_intents("query-p1-15-qa"), locked_execution_budget_profile_v1()),
    ]
    expected = [plan_execution(*case) for case in cases]
    assert {plan.status for plan in expected} == {
        "complete",
        "partial",
        "raw_only",
        "refused",
    }
    for _ in range(100):
        for case, target in zip(cases, expected, strict=True):
            actual = plan_execution(*case)
            assert actual.canonical_bytes() == target.canonical_bytes()
            assert actual.canonical_digest == target.canonical_digest


def test_high_volume_10000_planner_calls_have_one_result_and_digest() -> None:
    source, intents = _source_and_intents("query-p1-1-kis")
    profile = locked_execution_budget_profile_v1()
    expected = plan_execution(source, intents, profile)
    digests = {plan_execution(source, intents, profile).canonical_digest for _ in range(10000)}
    assert digests == {expected.canonical_digest}


def test_status_reason_warning_and_raw_registries_are_exact() -> None:
    assert PLAN_STATUS_ORDER == ("complete", "partial", "raw_only", "refused")
    assert STOP_REASON_ORDER == (
        SOURCE_PLAN_RAW_ONLY,
        SOURCE_PLAN_FAILED,
        INTENT_DETECTOR_FAILED,
        REQUIRED_CLUES_EXCEED_CAP,
        OPTIONAL_CLUES_OMITTED,
        VISUAL_ARM_CAP_INSUFFICIENT,
        OCR_OPTIONAL_OMITTED,
        TOTAL_CALL_CAP_EXCEEDED,
        RETURNED_ROW_CAP_EXCEEDED,
        UNIQUE_CANDIDATE_CAP_EXCEEDED,
        EVIDENCE_RECORD_CAP_EXCEEDED,
        ASR_EXECUTION_UNAVAILABLE,
    )
    assert len(STOP_REASON_ORDER) == 12
    assert budget_module.WARNING_ORDER == (SOURCE_PLAN_PARTIAL_COVERAGE,)
    assert RAW_BASELINE_RECORD == {
        "execution_count_in_phase2a": 0,
        "future_runtime_invocation_count": 1,
        "owner": "legacy_raw_baseline_runtime",
        "per_clue_call_budget_included": False,
        "unchanged": True,
    }


def test_module_import_stays_pure_offline_and_has_no_runtime_or_model_imports() -> None:
    script = """
import json
import sys
import backend.aic.search_v2.execution_budget
forbidden = [
    name for name in sys.modules
    if name in {"torch", "numpy", "requests", "socket"}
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


def test_module_source_has_no_phase2b_dispatch_timer_randomness_or_filesystem_write() -> None:
    source = Path(budget_module.__file__).read_text(encoding="utf-8")
    forbidden_tokens = (
        "OcrIndex",
        "search_within_video",
        "rrf_detailed",
        "retrieve_candidates",
        "EvidenceBundle",
        "time.time",
        "perf_counter",
        "random.",
        "socket.",
        "open(",
        "write_text(",
        "write_bytes(",
    )
    assert not any(token in source for token in forbidden_tokens)
