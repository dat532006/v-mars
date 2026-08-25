"""Phase 2B bounded supplemental-runtime contract tests."""

from __future__ import annotations

import json
import threading
import time
from dataclasses import replace
from pathlib import Path

import pytest

import backend.aic.search_v2.runtime as runtime_module
from backend.aic.search_v2.english_authority import (
    PerClueEnglishResolver,
    load_per_clue_english_authority,
)
from backend.aic.search_v2.runtime import (
    ACTUAL_USAGE_CAP_EXCEEDED,
    ASR_REQUESTED_UNAVAILABLE,
    AUTHORITY_BINDING_FAILURE,
    CHANNEL_TIMEOUT,
    OPTIONAL_VISUAL_ATOMIC_OMISSION,
    REQUIRED_VISUAL_RUNTIME_FAILURE,
    STATUS_AUTHORITY_FAILURE,
    STATUS_PARTIAL,
    STATUS_RAW_ONLY,
    SearchV2ChannelRequest,
    SearchV2ChannelResult,
    SearchV2ChannelTimeout,
    SearchV2Pipeline,
    SearchV2RetrievedRow,
    SearchV2RuntimeError,
    build_search_v2_pipeline,
    execute_search_v2_runtime,
)

PHASE1C_FIXTURE = Path(__file__).parent / "fixtures" / "aic_search_v2_phase1c_intents_v1.jsonl"


def _current_year_rows() -> dict[str, dict]:
    rows = [json.loads(line) for line in PHASE1C_FIXTURE.read_text(encoding="utf-8").splitlines()]
    return {row["query_id"]: row for row in rows if row.get("fixture_class") == "current_year_plan"}


def _pipeline(query_id: str) -> SearchV2Pipeline:
    row = _current_year_rows()[query_id]
    pipeline = build_search_v2_pipeline(
        query_id=query_id,
        query_type=row["query_type"],
        source_text=row["source_text"],
    )
    assert pipeline.source_plan.canonical_digest == row["source_plan_digest"]
    return pipeline


def _resolver(*, fallback=None) -> PerClueEnglishResolver:
    return PerClueEnglishResolver(
        load_per_clue_english_authority(),
        fallback_translator=fallback,
    )


def _one_row(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
    row = SearchV2RetrievedRow(
        video_id="L01_V001",
        frame_idx=100,
        rank=1,
        score=1.0,
        official_n=1,
    )
    return SearchV2ChannelResult(rows=(row,), returned_row_count=1)


def _no_ocr(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
    return SearchV2ChannelResult(rows=(), returned_row_count=0)


def test_one_clue_visual_set_is_atomic_and_uses_exact_language_inputs() -> None:
    pipeline = _pipeline("query-p1-1-kis")
    resolver = _resolver()
    calls: list[SearchV2ChannelRequest] = []

    def visual(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        calls.append(request)
        return _one_row(request)

    result = execute_search_v2_runtime(
        query_id="query-p1-1-kis",
        pipeline=pipeline,
        resolver=resolver,
        visual_runner=visual,
        ocr_runner=_no_ocr,
    )

    clue = pipeline.source_plan.semantic_clues[0]
    frozen = resolver.authority.bindings[
        (pipeline.source_plan.canonical_digest, clue.clue_id, clue.excerpt_sha256)
    ]
    assert [call.channel_id for call in calls] == ["arm1", "arm2", "arm3"]
    assert calls[0].query_en == calls[1].query_en == frozen.query_en
    assert calls[0].query_vi == calls[1].query_vi == calls[2].query_vi == clue.clue_text
    assert calls[2].query_en == ""
    assert [call.top_k for call in calls] == [100, 100, 100]
    assert result.usage["raw_baseline_invocation_count"] == 1
    assert result.usage["supplemental_retrieval_call_count"] == 3
    assert len(result.evidence) == 3
    assert len(result.candidates) == 1
    assert result.to_record()["production_order_replaced"] is False


@pytest.mark.parametrize(
    ("query_id", "expected_visual_calls"),
    [("query-p1-2-kis", 6), ("query-p1-16-trake", 9)],
)
def test_visual_call_count_is_exactly_three_per_clue(
    query_id: str, expected_visual_calls: int
) -> None:
    pipeline = _pipeline(query_id)
    calls: list[SearchV2ChannelRequest] = []

    def visual(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        calls.append(request)
        return _one_row(request)

    result = execute_search_v2_runtime(
        query_id=query_id,
        pipeline=pipeline,
        resolver=_resolver(),
        visual_runner=visual,
        ocr_runner=_no_ocr,
    )

    assert len(calls) == expected_visual_calls
    assert result.usage["supplemental_retrieval_call_count"] == expected_visual_calls
    assert result.usage["raw_baseline_invocation_count"] == 1
    if query_id == "query-p1-16-trake":
        assert len(pipeline.source_plan.semantic_clues) == 3
        assert len(pipeline.execution_plan.clue_plans) == 3


def test_required_binding_failure_makes_zero_supplemental_calls() -> None:
    pipeline = build_search_v2_pipeline(
        query_id="synthetic-required-kis",
        query_type="kis",
        source_text="Một người đang chạy qua quảng trường.",
    )
    calls: list[SearchV2ChannelRequest] = []

    result = execute_search_v2_runtime(
        query_id="synthetic-required-kis",
        pipeline=pipeline,
        resolver=_resolver(),
        visual_runner=lambda request: calls.append(request) or _one_row(request),
        ocr_runner=_no_ocr,
    )

    assert result.status == STATUS_AUTHORITY_FAILURE
    assert result.stop_reasons[-1] == AUTHORITY_BINDING_FAILURE
    assert calls == []
    assert result.usage["raw_baseline_invocation_count"] == 1
    assert result.usage["supplemental_retrieval_call_count"] == 0


def _make_second_clue_optional(pipeline: SearchV2Pipeline) -> SearchV2Pipeline:
    clues = list(pipeline.source_plan.semantic_clues)
    clues[1] = replace(clues[1], required=False)
    source = replace(
        pipeline.source_plan,
        semantic_clues=tuple(clues),
        canonical_digest="f" * 64,
    )
    clue_plans = list(pipeline.execution_plan.clue_plans)
    optional = clue_plans[1]
    optional_items = tuple(replace(item, required=False) for item in optional.execution_work_items)
    clue_plans[1] = replace(optional, required=False, execution_work_items=optional_items)
    plan = replace(pipeline.execution_plan, clue_plans=tuple(clue_plans))
    return replace(pipeline, source_plan=source, execution_plan=plan)


def test_optional_binding_failure_omits_all_three_arms_but_keeps_required_clue(
    monkeypatch,
) -> None:
    # Current Phase 1B authority emits required clues only. Exercise the executor's
    # forward-compatible optional branch with a synthetic envelope after bypassing
    # the current upstream validator's deliberate required=true restriction.
    monkeypatch.setattr(runtime_module, "validate_execution_plan_envelope_v1", lambda *a, **k: None)
    pipeline = _make_second_clue_optional(_pipeline("query-p1-2-kis"))
    required_text = pipeline.source_plan.semantic_clues[0].clue_text
    calls: list[SearchV2ChannelRequest] = []

    def fallback(text: str) -> str:
        if text != required_text:
            raise RuntimeError("optional binding unavailable")
        return "Pinned required-clue translation."

    def visual(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        calls.append(request)
        return _one_row(request)

    result = execute_search_v2_runtime(
        query_id="query-p1-2-kis",
        pipeline=pipeline,
        resolver=_resolver(fallback=fallback),
        visual_runner=visual,
        ocr_runner=_no_ocr,
    )

    assert result.status == STATUS_PARTIAL
    assert [call.channel_id for call in calls] == ["arm1", "arm2", "arm3"]
    assert {call.clue_id for call in calls} == {pipeline.source_plan.semantic_clues[0].clue_id}
    assert OPTIONAL_VISUAL_ATOMIC_OMISSION in result.stop_reasons
    assert AUTHORITY_BINDING_FAILURE in result.stop_reasons


def test_required_visual_runtime_failure_discards_partial_atomic_set() -> None:
    calls: list[str] = []

    def timeout_on_arm2(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        calls.append(request.channel_id)
        if request.channel_id == "arm2":
            raise SearchV2ChannelTimeout
        return _one_row(request)

    result = execute_search_v2_runtime(
        query_id="query-p1-1-kis",
        pipeline=_pipeline("query-p1-1-kis"),
        resolver=_resolver(),
        visual_runner=timeout_on_arm2,
        ocr_runner=_no_ocr,
    )

    assert result.status == STATUS_RAW_ONLY
    assert calls == ["arm1", "arm2"]
    assert result.candidates == ()
    assert result.evidence == ()
    assert result.usage["timeouts"] == 1
    assert CHANNEL_TIMEOUT in result.stop_reasons
    assert REQUIRED_VISUAL_RUNTIME_FAILURE in result.stop_reasons


def test_ocr_adapter_contract_keeps_one_to_many_union_evidence() -> None:
    ocr_calls: list[SearchV2ChannelRequest] = []

    def ocr(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        ocr_calls.append(request)
        rows = (
            SearchV2RetrievedRow(
                "L01_V001", 100, 1, 0.9, official_n=1, source_video_id="L01_V001", source_n=7
            ),
            SearchV2RetrievedRow(
                "L01_V001", 100, 2, 0.8, official_n=1, source_video_id="L01_V001", source_n=8
            ),
        )
        return SearchV2ChannelResult(rows=rows, returned_row_count=2)

    result = execute_search_v2_runtime(
        query_id="query-p1-3-qa",
        pipeline=_pipeline("query-p1-3-qa"),
        resolver=_resolver(),
        visual_runner=_one_row,
        ocr_runner=ocr,
    )

    assert len(ocr_calls) == 1
    assert ocr_calls[0].top_k == 300
    ocr_evidence = [item for item in result.evidence if item["channel_id"] == "ocr_b"]
    assert [item["source_n"] for item in ocr_evidence] == [7, 8]
    candidate = next(item for item in result.candidates if item["frame_idx"] == 100)
    assert len(candidate["evidence_ids"]) == 8
    assert result.to_record()["early_modality_intersection_used"] is False


def test_asr_requested_unavailable_has_zero_runtime_calls_and_explicit_reason() -> None:
    result = execute_search_v2_runtime(
        query_id="query-p1-22-kis",
        pipeline=_pipeline("query-p1-22-kis"),
        resolver=_resolver(),
        visual_runner=_one_row,
        ocr_runner=_no_ocr,
    )
    record = result.to_record()

    assert record["asr_runtime_call_count"] == 0
    assert result.usage["per_channel_calls"]["asr"] == 0
    assert result.usage["unavailable_channels"]["asr"] == 1
    assert ASR_REQUESTED_UNAVAILABLE in result.stop_reasons


@pytest.mark.parametrize("returned_rows", [0, 1, 100, 101])
def test_runtime_never_accepts_rows_above_per_channel_or_plan_caps(returned_rows: int) -> None:
    def bounded(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        rows = tuple(
            SearchV2RetrievedRow("L01_V001", index, index + 1, 1.0)
            for index in range(returned_rows)
        )
        return SearchV2ChannelResult(rows=rows, returned_row_count=returned_rows)

    pipeline = _pipeline("query-p1-1-kis")
    result = execute_search_v2_runtime(
        query_id="query-p1-1-kis",
        pipeline=pipeline,
        resolver=_resolver(),
        visual_runner=bounded,
        ocr_runner=_no_ocr,
    )

    usage = result.usage
    assert usage["supplemental_retrieval_call_count"] <= (
        pipeline.execution_plan.usage_upper_bounds.planned_retrieval_calls
    )
    assert (
        usage["returned_rows"]
        <= pipeline.execution_plan.usage_upper_bounds.returned_row_upper_bound
    )
    assert usage["unique_candidates"] <= pipeline.budget_profile.max_unique_candidates
    assert usage["evidence_records"] <= pipeline.budget_profile.max_evidence_records
    if returned_rows == 101:
        assert result.status == STATUS_RAW_ONLY
        assert ACTUAL_USAGE_CAP_EXCEEDED in result.stop_reasons


def test_malformed_phase2a_plan_is_refused_before_any_channel_call() -> None:
    pipeline = _pipeline("query-p1-1-kis")
    invalid = replace(pipeline.execution_plan, canonical_digest="0" * 64)
    calls: list[SearchV2ChannelRequest] = []
    result = execute_search_v2_runtime(
        query_id="query-p1-1-kis",
        pipeline=replace(pipeline, execution_plan=invalid),
        resolver=_resolver(),
        visual_runner=lambda request: calls.append(request) or _one_row(request),
        ocr_runner=_no_ocr,
    )

    assert result.status == "refused"
    assert calls == []


def test_executor_rejects_any_raw_baseline_invocation_count_other_than_one() -> None:
    with pytest.raises(SearchV2RuntimeError, match="exactly once"):
        execute_search_v2_runtime(
            query_id="query-p1-1-kis",
            pipeline=_pipeline("query-p1-1-kis"),
            resolver=_resolver(),
            visual_runner=_one_row,
            ocr_runner=_no_ocr,
            raw_baseline_invocation_count=2,
        )


def test_channel_timeout_is_wall_clock_bounded_and_never_retried() -> None:
    calls = 0

    def slow(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        nonlocal calls
        calls += 1
        time.sleep(0.15)
        return _one_row(request)

    request = SearchV2ChannelRequest(
        query_id="synthetic-timeout-kis",
        source_plan_digest="1" * 64,
        execution_plan_digest="2" * 64,
        clue_id="sem-001",
        clue_excerpt_sha256="3" * 64,
        capability="visual",
        channel_id="arm1",
        query_vi="manh mối",
        query_en="clue",
        query_en_sha256="4" * 64,
        binding_provenance="PINNED_TRANSLATOR_FALLBACK",
        top_k=100,
        timeout_ms=20,
    )
    started = time.perf_counter()

    with pytest.raises(SearchV2ChannelTimeout):
        runtime_module._invoke_channel(slow, request, remaining_deadline_ms=100.0)

    assert time.perf_counter() - started < 0.12
    assert calls == 1


def _direct_native_request(index: int, *, timeout_ms: int = 20) -> SearchV2ChannelRequest:
    return SearchV2ChannelRequest(
        query_id=f"synthetic-native-{index}",
        source_plan_digest="1" * 64,
        execution_plan_digest="2" * 64,
        clue_id=f"sem-{index:03d}",
        clue_excerpt_sha256="3" * 64,
        capability="visual",
        channel_id="arm1",
        query_vi="manh mối",
        query_en="clue",
        query_en_sha256="4" * 64,
        binding_provenance="PINNED_TRANSLATOR_FALLBACK",
        top_k=100,
        timeout_ms=timeout_ms,
    )


def test_native_success_and_exception_release_capacity(monkeypatch) -> None:
    admission = runtime_module._NativeWorkAdmission(1)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", admission)

    success = runtime_module._invoke_channel(
        _one_row,
        _direct_native_request(1, timeout_ms=500),
        remaining_deadline_ms=500.0,
    )
    assert success.returned_row_count == 1
    assert admission.in_flight == 0

    def fail(_request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        raise RuntimeError("deterministic native failure")

    with pytest.raises(RuntimeError, match="deterministic native failure"):
        runtime_module._invoke_channel(
            fail,
            _direct_native_request(2, timeout_ms=500),
            remaining_deadline_ms=500.0,
        )
    assert admission.in_flight == 0


def test_k_plus_3_timeouts_are_hard_bounded_without_queue_and_recover(monkeypatch) -> None:
    limit = runtime_module.PHASE2B_NATIVE_MAX_IN_FLIGHT
    admission = runtime_module._NativeWorkAdmission(limit)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", admission)
    release = threading.Event()
    lock = threading.Lock()
    active = 0
    max_active = 0
    calls = 0
    completed = 0

    def slow(_request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        nonlocal active, max_active, calls, completed
        with lock:
            calls += 1
            active += 1
            max_active = max(max_active, active)
        release.wait(3.0)
        with lock:
            active -= 1
            completed += 1
        return SearchV2ChannelResult(rows=(), returned_row_count=0)

    timeouts = 0
    refusals = 0
    for index in range(limit + 3):
        try:
            runtime_module._invoke_channel(
                slow,
                _direct_native_request(index),
                remaining_deadline_ms=100.0,
            )
        except SearchV2ChannelTimeout:
            timeouts += 1
        except runtime_module.SearchV2NativeCapacityExhausted:
            refusals += 1

    assert timeouts == limit
    assert refusals == 3
    assert calls == limit
    assert active == limit
    assert max_active == limit
    assert admission.in_flight == limit
    assert admission.max_observed == limit
    assert (
        sum(thread.name.startswith("aic-search-v2_") for thread in threading.enumerate()) <= limit
    )

    release.set()
    deadline = time.monotonic() + 3.0
    while admission.in_flight and time.monotonic() < deadline:
        time.sleep(0.01)
    assert admission.in_flight == 0
    assert active == 0
    assert completed == limit

    recovered = runtime_module._invoke_channel(
        _one_row,
        _direct_native_request(limit + 3, timeout_ms=500),
        remaining_deadline_ms=500.0,
    )
    assert recovered.returned_row_count == 1
    assert admission.in_flight == 0
    assert calls == limit
