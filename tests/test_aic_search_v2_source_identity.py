"""Phase 2B canonical semantic-source identity and full-current-year replay tests."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

import pytest

from backend.aic.search_v2.english_authority import (
    EXACT_HUMAN_OVERRIDE,
    HUMAN_APPROVED_MODEL_CANDIDATE,
    PerClueEnglishResolver,
    PerClueEnglishSourceIdentityMismatch,
    load_per_clue_english_authority,
    require_current_year_source_identity,
)
from backend.aic.search_v2.runtime import (
    STATUS_RAW_ONLY,
    SearchV2ChannelResult,
    build_search_v2_pipeline,
    execute_search_v2_runtime,
)
from backend.api.aic_models import AicSearchRequest
from scripts.aic_make_benchmark import normalize

ROOT = Path(__file__).resolve().parents[1]
CANONICAL_QUERIES = ROOT / "data" / "eval" / "queries_p1_vi2en_vinai.jsonl"
DISPLAY_BENCHMARK = ROOT / "data" / "eval" / "benchmark_r1.jsonl"
PHASE1C = ROOT / "tests" / "fixtures" / "aic_search_v2_phase1c_intents_v1.jsonl"
PHASE2A = ROOT / "tests" / "fixtures" / "aic_search_v2_phase2a_budget_v1.jsonl"


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def _current_year_inputs() -> tuple[
    dict[str, dict], dict[str, dict], dict[str, dict], dict[str, dict]
]:
    canonical = {row["id"]: row for row in _jsonl(CANONICAL_QUERIES)}
    display = {row["query_id"]: row for row in _jsonl(DISPLAY_BENCHMARK)}
    phase1c = {
        row["query_id"]: row
        for row in _jsonl(PHASE1C)
        if row.get("fixture_class") == "current_year_plan"
    }
    phase2a = {
        row["query_id"]: row
        for row in _jsonl(PHASE2A)
        if row.get("fixture_class") == "current_year_budget_simulation_candidate"
    }
    return canonical, display, phase1c, phase2a


def _planned_work(record: dict) -> dict:
    clue_plans = []
    visual_calls = 0
    ocr_calls = 0
    for clue in record["clue_plans"]:
        work_items = []
        for item in clue["execution_work_items"]:
            work_items.append(
                {
                    key: item[key]
                    for key in (
                        "call_count",
                        "capability",
                        "channel_id",
                        "evidence_record_upper_bound",
                        "returned_row_upper_bound",
                        "state",
                        "top_k",
                    )
                }
            )
            visual_calls += item["call_count"] if item["capability"] == "visual" else 0
            ocr_calls += item["call_count"] if item["capability"] == "ocr" else 0
        clue_plans.append(
            {
                "clue_id": clue["clue_id"],
                "execution_work_items": work_items,
                "requested_intents": clue["requested_intents"],
                "required": clue["required"],
                "status": clue["status"],
            }
        )
    return {
        "clue_plans": clue_plans,
        "ocr_calls": ocr_calls,
        "planned_total_calls": visual_calls + ocr_calls,
        "visual_calls": visual_calls,
    }


def test_six_mismatches_are_exactly_benchmark_whitespace_normalization() -> None:
    canonical, display, _, _ = _current_year_inputs()
    mismatched = {
        query_id
        for query_id in canonical
        if canonical[query_id]["raw"] != display[query_id]["query_vi"]
    }

    assert mismatched == {
        "query-p1-6-kis",
        "query-p1-7-kis",
        "query-p1-8-kis",
        "query-p1-14-kis",
        "query-p1-16-trake",
        "query-p1-23-kis",
    }
    for query_id in mismatched:
        assert "\r\n" in canonical[query_id]["raw"]
        assert "\r\n" not in display[query_id]["query_vi"]
        assert normalize(canonical[query_id]["raw"]) == display[query_id]["query_vi"]


def test_all_25_canonical_sources_round_trip_and_match_frozen_phase_outputs() -> None:
    canonical, display, phase1c, phase2a = _current_year_inputs()
    authority = load_per_clue_english_authority()

    assert set(canonical) == set(display) == set(phase1c) == set(phase2a)
    assert len(canonical) == len(authority.current_year_sources) == 25
    clue_count = 0
    for query_id in sorted(canonical):
        source_text = canonical[query_id]["raw"]
        text_sha256 = hashlib.sha256(source_text.encode("utf-8")).hexdigest()
        request = AicSearchRequest(
            query_id=query_id,
            query_type=phase1c[query_id]["query_type"],
            query_vi=display[query_id]["query_vi"],
            query_en="typed legacy English",
            events_vi=(
                [line for line in source_text.splitlines() if line.startswith("E")]
                if phase1c[query_id]["query_type"] == "trake"
                else []
            ),
            n_events=(3 if phase1c[query_id]["query_type"] == "trake" else None),
            semantic_source={
                "query_id": query_id,
                "text": source_text,
                "text_sha256": text_sha256,
            },
        )
        round_tripped = AicSearchRequest.model_validate_json(request.model_dump_json())
        assert round_tripped.semantic_source is not None
        assert round_tripped.semantic_source.text == source_text
        assert round_tripped.semantic_source.text_sha256 == text_sha256

        pipeline = build_search_v2_pipeline(
            query_id=query_id,
            query_type=request.query_type,
            source_text=round_tripped.semantic_source.text,
        )
        frozen_p1c = phase1c[query_id]
        frozen_p2a = phase2a[query_id]
        assert pipeline.source_plan.base_plan.source_sha256 == canonical[query_id]["source_sha256"]
        assert pipeline.source_plan.base_plan.source_sha256 == frozen_p1c["source_sha256"]
        assert pipeline.source_plan.canonical_digest == frozen_p1c["source_plan_digest"]
        assert pipeline.capability_intents.to_record() == frozen_p1c["expected_envelope"]
        execution = pipeline.execution_plan.to_record()
        assert execution["source_plan_digest"] == frozen_p2a["source_plan_digest"]
        assert execution["capability_intent_digest"] == frozen_p2a["capability_intent_digest"]
        assert execution["budget_profile_digest"] == frozen_p2a["budget_profile_digest"]
        assert execution["status"] == frozen_p2a["expected_planner_status"]
        assert execution["stop_reasons"] == frozen_p2a["expected_stop_reasons"]
        assert execution["warnings"] == frozen_p2a["expected_warnings"]
        assert _planned_work(execution) == frozen_p2a["planned_work"]
        assert require_current_year_source_identity(
            authority,
            query_id=query_id,
            source_plan_digest=pipeline.source_plan.canonical_digest,
            source_sha256=pipeline.source_plan.base_plan.source_sha256,
        )
        clue_count += len(pipeline.source_plan.semantic_clues)

    assert clue_count == 41
    assert Counter(binding.provenance for binding in authority.bindings.values()) == {
        HUMAN_APPROVED_MODEL_CANDIDATE: 19,
        EXACT_HUMAN_OVERRIDE: 22,
    }


def test_all_41_current_year_clues_execute_without_fallback_and_q16_is_not_raw_only() -> None:
    canonical, _, phase1c, _ = _current_year_inputs()
    authority = load_per_clue_english_authority()
    fallback_calls: list[str] = []
    resolver = PerClueEnglishResolver(
        authority,
        fallback_translator=lambda text: fallback_calls.append(text) or "not authorized",
    )
    executed_clues = 0
    q16_status = ""
    q16_clues = 0

    for query_id in sorted(canonical):
        pipeline = build_search_v2_pipeline(
            query_id=query_id,
            query_type=phase1c[query_id]["query_type"],
            source_text=canonical[query_id]["raw"],
        )
        result = execute_search_v2_runtime(
            query_id=query_id,
            pipeline=pipeline,
            resolver=resolver,
            visual_runner=lambda request: SearchV2ChannelResult(rows=(), returned_row_count=0),
            ocr_runner=lambda request: SearchV2ChannelResult(rows=(), returned_row_count=0),
        )
        executed_clues += len(pipeline.source_plan.semantic_clues)
        if query_id == "query-p1-16-trake":
            q16_status = result.status
            q16_clues = len(pipeline.source_plan.semantic_clues)

    assert executed_clues == 41
    assert q16_clues == 3
    assert q16_status != STATUS_RAW_ONLY
    assert resolver.fallback_call_count == 0
    assert fallback_calls == []


def test_known_source_mutations_and_cross_query_swaps_fail_closed() -> None:
    canonical, _, phase1c, _ = _current_year_inputs()
    authority = load_per_clue_english_authority()
    q6 = canonical["query-p1-6-kis"]["raw"]
    mutations = [q6.replace("\r\n", "\n"), q6 + "\n", q6 + " "]

    for source_text in mutations:
        pipeline = build_search_v2_pipeline(
            query_id="query-p1-6-kis",
            query_type="kis",
            source_text=source_text,
        )
        with pytest.raises(PerClueEnglishSourceIdentityMismatch):
            require_current_year_source_identity(
                authority,
                query_id="query-p1-6-kis",
                source_plan_digest=pipeline.source_plan.canonical_digest,
                source_sha256=pipeline.source_plan.base_plan.source_sha256,
            )

    q6_pipeline = build_search_v2_pipeline(
        query_id="query-p1-6-kis",
        query_type="kis",
        source_text=q6,
    )
    with pytest.raises(PerClueEnglishSourceIdentityMismatch):
        require_current_year_source_identity(
            authority,
            query_id="query-p1-7-kis",
            source_plan_digest=q6_pipeline.source_plan.canonical_digest,
            source_sha256=q6_pipeline.source_plan.base_plan.source_sha256,
        )

    q8 = canonical["query-p1-8-kis"]["raw"]
    assert q8 == canonical["query-p1-14-kis"]["raw"]
    q8_pipeline = build_search_v2_pipeline(
        query_id="query-p1-8-kis",
        query_type=phase1c["query-p1-8-kis"]["query_type"],
        source_text=q8,
    )
    assert (
        q8_pipeline.source_plan.base_plan.source_sha256
        == authority.current_year_sources["query-p1-14-kis"].source_sha256
    )
    with pytest.raises(PerClueEnglishSourceIdentityMismatch):
        require_current_year_source_identity(
            authority,
            query_id="query-p1-14-kis",
            source_plan_digest=q8_pipeline.source_plan.canonical_digest,
            source_sha256=q8_pipeline.source_plan.base_plan.source_sha256,
        )


def test_unseen_query_keeps_the_structuring_and_pinned_fallback_path_open() -> None:
    authority = load_per_clue_english_authority()
    pipeline = build_search_v2_pipeline(
        query_id="query-future-1-kis",
        query_type="kis",
        source_text="Một truy vấn tương lai hợp lệ.",
    )

    assert not require_current_year_source_identity(
        authority,
        query_id="query-future-1-kis",
        source_plan_digest=pipeline.source_plan.canonical_digest,
        source_sha256=pipeline.source_plan.base_plan.source_sha256,
    )
    assert pipeline.source_plan.status != "raw_only"


def test_historical_query_ids_cannot_alias_current_year_authority() -> None:
    authority = load_per_clue_english_authority()
    historical_id = "R2_OLD/q8"
    pipeline = build_search_v2_pipeline(
        query_id=historical_id,
        query_type="kis",
        source_text="Nguồn tham chiếu lịch sử không phải thẩm quyền năm hiện tại.",
    )

    assert historical_id not in authority.current_year_sources
    assert all(
        not query_id.startswith(("R2_OLD/", "R3_OLD/"))
        for query_id in authority.current_year_sources
    )
    assert not require_current_year_source_identity(
        authority,
        query_id=historical_id,
        source_plan_digest=pipeline.source_plan.canonical_digest,
        source_sha256=pipeline.source_plan.base_plan.source_sha256,
    )
