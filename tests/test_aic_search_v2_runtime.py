"""Phase 2B bounded supplemental-runtime contract tests."""

from __future__ import annotations

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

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
    CHANNEL_FAILURE,
    CHANNEL_TIMEOUT,
    OCR_INDEX_UNAVAILABLE,
    OPTIONAL_VISUAL_ATOMIC_OMISSION,
    REQUIRED_VISUAL_RUNTIME_FAILURE,
    STATUS_AUTHORITY_FAILURE,
    STATUS_PARTIAL,
    STATUS_RAW_ONLY,
    SearchV2ChannelRequest,
    SearchV2ChannelResult,
    SearchV2ChannelTimeout,
    SearchV2ChannelUnavailable,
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
        assert request.mark_native_call_started()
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


def test_q17_authorized_ocr_executes_and_accounts_exact_native_call() -> None:
    pipeline = _pipeline("query-p1-17-qa")
    planned = [
        item
        for clue_plan in pipeline.execution_plan.clue_plans
        for item in clue_plan.execution_work_items
        if item.channel_id == "ocr_b"
    ]
    calls: list[SearchV2ChannelRequest] = []

    def ocr(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        assert request.mark_native_call_started()
        calls.append(request)
        return SearchV2ChannelResult(rows=(), returned_row_count=0)

    result = execute_search_v2_runtime(
        query_id="query-p1-17-qa",
        pipeline=pipeline,
        resolver=_resolver(),
        visual_runner=_one_row,
        ocr_runner=ocr,
    )

    assert [(item.state, item.top_k, item.required) for item in planned] == [
        ("authorized", 300, True)
    ]
    assert len(calls) == 1
    assert calls[0].top_k == 300
    assert result.usage["per_channel_calls"]["ocr_b"] == 1
    assert result.status == "complete"
    assert result.stop_reasons == ()


def test_q17_ocr_unavailable_before_native_call_is_zero_usage_and_not_complete() -> None:
    def unavailable(_request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        raise SearchV2ChannelUnavailable("OCR index unavailable")

    result = execute_search_v2_runtime(
        query_id="query-p1-17-qa",
        pipeline=_pipeline("query-p1-17-qa"),
        resolver=_resolver(),
        visual_runner=_one_row,
        ocr_runner=unavailable,
    )

    assert result.usage["per_channel_calls"]["ocr_b"] == 0
    assert result.usage["supplemental_retrieval_call_count"] == 6
    assert result.status == STATUS_RAW_ONLY
    assert result.candidates == ()
    assert result.evidence == ()
    assert OCR_INDEX_UNAVAILABLE in result.stop_reasons


@pytest.mark.parametrize(
    ("failure", "reason"),
    [
        (SearchV2ChannelTimeout("slow OCR"), CHANNEL_TIMEOUT),
        (ValueError("broken OCR"), CHANNEL_FAILURE),
    ],
)
def test_q17_ocr_failure_after_native_start_counts_one_and_is_not_complete(
    failure: Exception,
    reason: str,
) -> None:
    native_calls = 0

    def fail_after_start(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        nonlocal native_calls
        assert request.mark_native_call_started()
        native_calls += 1
        raise failure

    result = execute_search_v2_runtime(
        query_id="query-p1-17-qa",
        pipeline=_pipeline("query-p1-17-qa"),
        resolver=_resolver(),
        visual_runner=_one_row,
        ocr_runner=fail_after_start,
    )

    assert native_calls == 1
    assert result.usage["per_channel_calls"]["ocr_b"] == 1
    assert result.status == STATUS_RAW_ONLY
    assert result.candidates == ()
    assert result.evidence == ()
    assert reason in result.stop_reasons


def test_q12_without_authorized_ocr_never_calls_native_ocr() -> None:
    calls: list[SearchV2ChannelRequest] = []

    def forbidden(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        calls.append(request)
        raise AssertionError("q12 must not execute OCR without Phase2A authorization")

    result = execute_search_v2_runtime(
        query_id="query-p1-12-kis",
        pipeline=_pipeline("query-p1-12-kis"),
        resolver=_resolver(),
        visual_runner=_one_row,
        ocr_runner=forbidden,
    )

    assert calls == []
    assert result.usage["per_channel_calls"]["ocr_b"] == 0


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
    finished = threading.Event()

    def slow(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        nonlocal calls
        calls += 1
        time.sleep(0.15)
        finished.set()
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
    assert finished.wait(1.0)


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


_REAL_CHECKOUT = runtime_module._PersistentNativeWorkerPool.checkout
_REAL_ENSURE_STARTED = runtime_module._PersistentNativeWorkerPool.ensure_started


@pytest.fixture(autouse=True)
def isolated_native_worker_pool(monkeypatch):
    """Give each test its own persistent pool so leftovers cannot cross tests.

    Production keeps one module-level pool for the whole process; a shared pool
    across tests would let a still-finishing native call from one test shrink the
    idle set another test's capacity was granted against.
    """
    pool = runtime_module._PersistentNativeWorkerPool(runtime_module.PERSISTENT_NATIVE_WORKER_COUNT)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORKER_POOL", pool)
    yield pool
    pool.shutdown(timeout=0.5)


class _CountingNativeWorkAdmission(runtime_module._NativeWorkAdmission):
    def __init__(self, max_in_flight: int) -> None:
        super().__init__(max_in_flight)
        self._counter_lock = threading.Lock()
        self.acquire_attempt_count = 0
        self.acquire_success_count = 0
        self.release_count = 0

    def try_acquire(self) -> bool:
        with self._counter_lock:
            self.acquire_attempt_count += 1
        acquired = super().try_acquire()
        if acquired:
            with self._counter_lock:
                self.acquire_success_count += 1
        return acquired

    def release(self) -> None:
        with self._counter_lock:
            self.release_count += 1
        super().release()


def test_release_lease_setup_failure_precedes_admission_and_recovers(
    monkeypatch,
) -> None:
    admission = _CountingNativeWorkAdmission(1)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", admission)
    real_threading = runtime_module.threading
    events: list[str] = []
    native_calls = 0

    def fail_release_lease_setup():
        events.extend(("LEASE_SETUP_BEGIN", "LEASE_SETUP_FAILURE"))
        raise OSError("deterministic release-lease setup failure")

    def native(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        nonlocal native_calls
        native_calls += 1
        return _one_row(request)

    monkeypatch.setattr(
        runtime_module,
        "threading",
        SimpleNamespace(Lock=fail_release_lease_setup),
    )
    for failure_index in range(12):
        with pytest.raises(OSError, match="deterministic release-lease setup failure"):
            runtime_module._invoke_channel(
                native,
                _direct_native_request(200 + failure_index, timeout_ms=500),
                remaining_deadline_ms=500.0,
            )
        assert admission.acquire_attempt_count == 0
        assert admission.acquire_success_count == 0
        assert admission.release_count == 0
        assert admission.in_flight == 0
        assert admission.max_observed == 0

    assert events == [
        event for _ in range(12) for event in ("LEASE_SETUP_BEGIN", "LEASE_SETUP_FAILURE")
    ]
    assert "ADMISSION_ACQUIRE" not in events
    assert native_calls == 0

    monkeypatch.setattr(runtime_module, "threading", real_threading)
    recovered = runtime_module._invoke_channel(
        native,
        _direct_native_request(212, timeout_ms=500),
        remaining_deadline_ms=500.0,
    )
    assert recovered.returned_row_count == 1
    assert admission.acquire_attempt_count == 1
    assert admission.acquire_success_count == 1
    assert admission.release_count == 1
    assert admission.in_flight == 0
    assert admission.max_observed == 1
    assert native_calls == 1


def test_release_lease_setup_completes_before_admission_and_worker_setup(
    monkeypatch,
) -> None:
    events: list[str] = []

    class OrderedAdmission(_CountingNativeWorkAdmission):
        def try_acquire(self) -> bool:
            events.append("ADMISSION_ACQUIRE")
            return super().try_acquire()

    admission = OrderedAdmission(1)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", admission)

    class OrderedPool(runtime_module._PersistentNativeWorkerPool):
        def ensure_started(self) -> None:
            events.append("POOL_ENSURE_STARTED")
            super().ensure_started()

        def checkout(self):
            events.append("SLOT_CHECKOUT")
            return super().checkout()

    pool = OrderedPool(runtime_module.PERSISTENT_NATIVE_WORKER_COUNT)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORKER_POOL", pool)
    # Build the persistent workers first: this test is about ordering on an
    # ordinary warm call, not about first-call pool construction.
    pool.ensure_started()
    events.clear()

    def construct_release_lock():
        events.append("LEASE_SETUP_BEGIN")
        lock = threading.Lock()
        events.append("LEASE_SETUP_COMPLETE")
        return lock

    monkeypatch.setattr(
        runtime_module,
        "threading",
        SimpleNamespace(Lock=construct_release_lock, Event=threading.Event),
    )
    try:
        result = runtime_module._invoke_channel(
            _one_row,
            _direct_native_request(220, timeout_ms=500),
            remaining_deadline_ms=500.0,
        )
    finally:
        monkeypatch.undo()

    assert result.returned_row_count == 1
    assert events == [
        # the release-once owner's lock
        "LEASE_SETUP_BEGIN",
        "LEASE_SETUP_COMPLETE",
        "POOL_ENSURE_STARTED",
        # the admitted task handle's own lock -- still lifecycle setup
        "LEASE_SETUP_BEGIN",
        "LEASE_SETUP_COMPLETE",
        "ADMISSION_ACQUIRE",
        "SLOT_CHECKOUT",
    ]
    # Nothing the lifecycle owns is constructed after a permit is taken.
    assert events.index("ADMISSION_ACQUIRE") > max(
        index for index, event in enumerate(events) if event.startswith("LEASE_SETUP")
    )
    assert admission.acquire_success_count == admission.release_count == 1
    assert admission.in_flight == 0
    pool.shutdown(timeout=0.5)


def test_pool_initialization_failure_never_consumes_capacity(monkeypatch) -> None:
    admission = _CountingNativeWorkAdmission(1)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", admission)
    started_workers: list[runtime_module._NativeWorkerSlot] = []

    class FailingPool(runtime_module._PersistentNativeWorkerPool):
        fail = True

        def ensure_started(self) -> None:
            if not self.fail:
                super().ensure_started()
                return
            # Fail on the third worker so partial construction is exercised.
            workers = []
            try:
                for index in range(self.size):
                    if index == 2:
                        raise OSError("deterministic worker pool init failure")
                    worker = runtime_module._NativeWorkerSlot(self, f"probe_{index}")
                    worker.start()
                    workers.append(worker)
            except BaseException:
                for worker in workers:
                    worker.stop()
                    worker.join(0.5)
                started_workers.extend(workers)
                raise

    pool = FailingPool(runtime_module.PERSISTENT_NATIVE_WORKER_COUNT)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORKER_POOL", pool)

    for _ in range(12):
        with pytest.raises(OSError, match="deterministic worker pool init failure"):
            runtime_module._invoke_channel(
                _one_row,
                _direct_native_request(0, timeout_ms=500),
                remaining_deadline_ms=500.0,
            )
        # Setup precedes admission, so a failed pool never takes a permit at all.
        assert admission.acquire_attempt_count == 0
        assert admission.acquire_success_count == 0
        assert admission.release_count == 0
        assert admission.in_flight == 0

    assert not pool.started
    assert all(not worker.alive for worker in started_workers)

    FailingPool.fail = False
    try:
        recovered = runtime_module._invoke_channel(
            _one_row,
            _direct_native_request(12, timeout_ms=500),
            remaining_deadline_ms=500.0,
        )
    finally:
        FailingPool.fail = True
    assert recovered.returned_row_count == 1
    assert admission.in_flight == 0
    assert admission.max_observed == 1
    assert admission.acquire_success_count == admission.release_count == 1
    pool.shutdown(timeout=0.5)


def test_missing_idle_slot_fails_closed_and_recovers_capacity_without_leak(
    monkeypatch,
) -> None:
    admission = _CountingNativeWorkAdmission(1)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", admission)
    native_calls = 0

    def native(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        nonlocal native_calls
        native_calls += 1
        return _one_row(request)

    class EmptyPool(runtime_module._PersistentNativeWorkerPool):
        starve = True

        def checkout(self):
            if self.starve:
                return None
            return super().checkout()

    pool = EmptyPool(runtime_module.PERSISTENT_NATIVE_WORKER_COUNT)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORKER_POOL", pool)

    for failure_index in range(12):
        with pytest.raises(
            runtime_module.SearchV2NativeWorkerDefect, match="no idle persistent worker"
        ):
            runtime_module._invoke_channel(
                native,
                _direct_native_request(failure_index, timeout_ms=500),
                remaining_deadline_ms=500.0,
            )
        assert admission.in_flight == 0
        assert admission.release_count == failure_index + 1
    assert native_calls == 0

    EmptyPool.starve = False
    try:
        recovered = runtime_module._invoke_channel(
            native,
            _direct_native_request(12, timeout_ms=500),
            remaining_deadline_ms=500.0,
        )
    finally:
        EmptyPool.starve = True
    assert recovered.returned_row_count == 1
    assert native_calls == 1
    assert admission.in_flight == 0
    assert admission.max_observed == 1
    assert admission.release_count == 13
    pool.shutdown(timeout=0.5)


def test_worker_handoff_failure_cleans_up_and_recovers_capacity_exactly_once(
    monkeypatch, isolated_native_worker_pool
) -> None:
    admission = _CountingNativeWorkAdmission(1)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", admission)
    pool = isolated_native_worker_pool
    pool.ensure_started()
    native_calls = 0

    def native(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        nonlocal native_calls
        native_calls += 1
        return _one_row(request)

    def fail_hand_off(_self, _task):
        raise RuntimeError("deterministic worker hand-off failure")

    monkeypatch.setattr(runtime_module._NativeWorkerSlot, "hand_off", fail_hand_off)
    with pytest.raises(RuntimeError, match="deterministic worker hand-off failure"):
        runtime_module._invoke_channel(
            native,
            _direct_native_request(20, timeout_ms=500),
            remaining_deadline_ms=500.0,
        )

    assert native_calls == 0
    assert admission.in_flight == 0
    assert admission.release_count == 1
    # The slot the failed hand-off borrowed went straight back to the idle set.
    assert pool.idle_count == pool.worker_count == runtime_module.PERSISTENT_NATIVE_WORKER_COUNT
    assert pool.checkout_count == pool.checkin_count == 1

    monkeypatch.undo()
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", admission)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORKER_POOL", pool)
    recovered = runtime_module._invoke_channel(
        native,
        _direct_native_request(21, timeout_ms=500),
        remaining_deadline_ms=500.0,
    )
    assert recovered.returned_row_count == 1
    assert native_calls == 1
    assert admission.in_flight == 0
    assert admission.release_count == 2


def test_native_completion_cleanup_failure_still_releases_capacity_once(
    monkeypatch,
) -> None:
    admission = _CountingNativeWorkAdmission(1)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", admission)
    checkin_calls = 0

    class SlotReturnFailurePool(runtime_module._PersistentNativeWorkerPool):
        fail = True

        def checkin(self, worker) -> None:
            nonlocal checkin_calls
            if not self.fail:
                super().checkin(worker)
                return
            checkin_calls += 1
            super().checkin(worker)
            raise RuntimeError("deterministic slot return failure")

    pool = SlotReturnFailurePool(runtime_module.PERSISTENT_NATIVE_WORKER_COUNT)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORKER_POOL", pool)

    with pytest.raises(RuntimeError, match="deterministic slot return failure"):
        runtime_module._invoke_channel(
            _one_row,
            _direct_native_request(22, timeout_ms=500),
            remaining_deadline_ms=500.0,
        )

    assert checkin_calls == 1
    assert admission.in_flight == 0
    assert admission.release_count == 1
    # The worker survives a finalization defect: it must not take its thread
    # down with it, or the pool would silently shrink under load.
    assert pool.live_thread_count == runtime_module.PERSISTENT_NATIVE_WORKER_COUNT

    SlotReturnFailurePool.fail = False
    try:
        recovered = runtime_module._invoke_channel(
            _one_row,
            _direct_native_request(23, timeout_ms=500),
            remaining_deadline_ms=500.0,
        )
    finally:
        SlotReturnFailurePool.fail = True
    assert recovered.returned_row_count == 1
    assert admission.in_flight == 0
    assert admission.release_count == 2
    pool.shutdown(timeout=0.5)


def test_capacity_releases_exactly_once_for_success_exception_timeout_and_refusal(
    monkeypatch,
) -> None:
    success_admission = _CountingNativeWorkAdmission(1)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", success_admission)
    runtime_module._invoke_channel(
        _one_row,
        _direct_native_request(30, timeout_ms=500),
        remaining_deadline_ms=500.0,
    )
    assert success_admission.in_flight == 0
    assert success_admission.release_count == 1

    exception_admission = _CountingNativeWorkAdmission(1)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", exception_admission)

    def native_failure(_request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        raise ValueError("deterministic native failure")

    with pytest.raises(ValueError, match="deterministic native failure"):
        runtime_module._invoke_channel(
            native_failure,
            _direct_native_request(31, timeout_ms=500),
            remaining_deadline_ms=500.0,
        )
    assert exception_admission.in_flight == 0
    assert exception_admission.release_count == 1

    timeout_admission = _CountingNativeWorkAdmission(1)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", timeout_admission)
    timeout_entered = threading.Event()
    timeout_release = threading.Event()

    def late_native(_request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        timeout_entered.set()
        timeout_release.wait(2.0)
        return SearchV2ChannelResult(rows=(), returned_row_count=0)

    try:
        with pytest.raises(SearchV2ChannelTimeout):
            runtime_module._invoke_channel(
                late_native,
                _direct_native_request(32),
                remaining_deadline_ms=100.0,
            )
        assert timeout_entered.is_set()
        assert timeout_admission.in_flight == 1
        assert timeout_admission.release_count == 0
    finally:
        timeout_release.set()
    timeout_deadline = time.monotonic() + 2.0
    while timeout_admission.in_flight and time.monotonic() < timeout_deadline:
        time.sleep(0.005)
    assert timeout_admission.in_flight == 0
    assert timeout_admission.release_count == 1

    refusal_admission = _CountingNativeWorkAdmission(1)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", refusal_admission)
    refusal_entered = threading.Event()
    refusal_release = threading.Event()
    refused_native_calls = 0

    def occupying(_request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        refusal_entered.set()
        refusal_release.wait(2.0)
        return SearchV2ChannelResult(rows=(), returned_row_count=0)

    def must_not_run(_request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        nonlocal refused_native_calls
        refused_native_calls += 1
        return SearchV2ChannelResult(rows=(), returned_row_count=0)

    with ThreadPoolExecutor(max_workers=1) as pool:
        occupying_future = pool.submit(
            runtime_module._invoke_channel,
            occupying,
            _direct_native_request(33, timeout_ms=2_000),
            remaining_deadline_ms=2_000.0,
        )
        assert refusal_entered.wait(1.0)
        release_count_before_refusal = refusal_admission.release_count
        with pytest.raises(runtime_module.SearchV2NativeCapacityExhausted):
            runtime_module._invoke_channel(
                must_not_run,
                _direct_native_request(34, timeout_ms=500),
                remaining_deadline_ms=500.0,
            )
        assert refused_native_calls == 0
        assert refusal_admission.release_count == release_count_before_refusal == 0
        refusal_release.set()
        occupying_future.result(timeout=1.0)
    assert refusal_admission.in_flight == 0
    assert refusal_admission.release_count == 1


def test_mixed_pre_and_post_acquire_failures_reconcile_capacity(
    monkeypatch, isolated_native_worker_pool
) -> None:
    admission = _CountingNativeWorkAdmission(runtime_module.PHASE2B_NATIVE_MAX_IN_FLIGHT)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", admission)
    real_threading = runtime_module.threading
    real_hand_off = runtime_module._NativeWorkerSlot.hand_off
    pool = isolated_native_worker_pool
    native_calls = 0
    handoff_failures = 0

    def assert_bounded() -> None:
        assert 0 <= admission.in_flight <= runtime_module.PHASE2B_NATIVE_MAX_IN_FLIGHT
        assert pool.waiting_native_tasks == 0

    def native(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        nonlocal native_calls
        native_calls += 1
        return _one_row(request)

    def fail_release_lease_setup():
        raise OSError("mixed release-lease setup failure")

    def fail_pool_start(self) -> None:
        raise OSError("mixed worker pool init failure")

    def fail_hand_off(_self, _task):
        nonlocal handoff_failures
        handoff_failures += 1
        raise RuntimeError("mixed worker hand-off failure")

    def starve_checkout(_self):
        return None

    for index in (230, 233):
        monkeypatch.setattr(
            runtime_module,
            "threading",
            SimpleNamespace(Lock=fail_release_lease_setup),
        )
        with pytest.raises(OSError, match="mixed release-lease setup failure"):
            runtime_module._invoke_channel(
                native,
                _direct_native_request(index, timeout_ms=500),
                remaining_deadline_ms=500.0,
            )
        monkeypatch.setattr(runtime_module, "threading", real_threading)
        assert_bounded()

        if index == 230:
            # Post-acquire: a granted permit with no idle slot fails closed.
            monkeypatch.setattr(
                runtime_module._PersistentNativeWorkerPool, "checkout", starve_checkout
            )
            with pytest.raises(
                runtime_module.SearchV2NativeWorkerDefect, match="no idle persistent worker"
            ):
                runtime_module._invoke_channel(
                    native,
                    _direct_native_request(231, timeout_ms=500),
                    remaining_deadline_ms=500.0,
                )
            monkeypatch.setattr(
                runtime_module._PersistentNativeWorkerPool, "checkout", _REAL_CHECKOUT
            )
            assert_bounded()

            # Post-acquire: the hand-off itself fails after the slot is held.
            monkeypatch.setattr(runtime_module._NativeWorkerSlot, "hand_off", fail_hand_off)
            with pytest.raises(RuntimeError, match="mixed worker hand-off failure"):
                runtime_module._invoke_channel(
                    native,
                    _direct_native_request(232, timeout_ms=500),
                    remaining_deadline_ms=500.0,
                )
            monkeypatch.setattr(runtime_module._NativeWorkerSlot, "hand_off", real_hand_off)
            assert_bounded()
        else:
            # Pre-acquire: pool setup failure takes no permit at all.
            attempts_before = admission.acquire_attempt_count
            monkeypatch.setattr(
                runtime_module._PersistentNativeWorkerPool, "ensure_started", fail_pool_start
            )
            with pytest.raises(OSError, match="mixed worker pool init failure"):
                runtime_module._invoke_channel(
                    native,
                    _direct_native_request(2331, timeout_ms=500),
                    remaining_deadline_ms=500.0,
                )
            monkeypatch.setattr(
                runtime_module._PersistentNativeWorkerPool, "ensure_started", _REAL_ENSURE_STARTED
            )
            assert admission.acquire_attempt_count == attempts_before
            assert_bounded()

    first_success = runtime_module._invoke_channel(
        native,
        _direct_native_request(234, timeout_ms=500),
        remaining_deadline_ms=500.0,
    )
    assert first_success.returned_row_count == 1
    assert_bounded()

    timeout_entered = threading.Event()
    timeout_release = threading.Event()

    def late_native(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        nonlocal native_calls
        native_calls += 1
        timeout_entered.set()
        timeout_release.wait(2.0)
        return _one_row(request)

    try:
        with pytest.raises(SearchV2ChannelTimeout):
            runtime_module._invoke_channel(
                late_native,
                _direct_native_request(235),
                remaining_deadline_ms=100.0,
            )
        assert timeout_entered.is_set()
        assert admission.in_flight == 1
        assert_bounded()
    finally:
        timeout_release.set()
    timeout_deadline = time.monotonic() + 2.0
    while admission.in_flight and time.monotonic() < timeout_deadline:
        time.sleep(0.005)
    assert admission.in_flight == 0

    monkeypatch.setattr(runtime_module._PersistentNativeWorkerPool, "checkout", starve_checkout)
    with pytest.raises(
        runtime_module.SearchV2NativeWorkerDefect, match="no idle persistent worker"
    ):
        runtime_module._invoke_channel(
            native,
            _direct_native_request(236, timeout_ms=500),
            remaining_deadline_ms=500.0,
        )
    monkeypatch.setattr(runtime_module._PersistentNativeWorkerPool, "checkout", _REAL_CHECKOUT)
    assert_bounded()

    final_success = runtime_module._invoke_channel(
        native,
        _direct_native_request(237, timeout_ms=500),
        remaining_deadline_ms=500.0,
    )
    assert final_success.returned_row_count == 1
    assert admission.in_flight == 0
    assert admission.acquire_attempt_count == 6
    assert admission.acquire_success_count == 6
    assert admission.release_count == 6
    assert admission.max_observed <= runtime_module.PHASE2B_NATIVE_MAX_IN_FLIGHT
    assert handoff_failures == 1
    assert native_calls == 3
    # Every slot the failed post-acquire paths borrowed was returned exactly once.
    assert pool.checkout_count == pool.checkin_count
    assert pool.idle_count == pool.worker_count
    assert pool.slot_return_failure_count == 0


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
    pool = runtime_module._NATIVE_WORKER_POOL
    assert pool.worker_count == limit
    assert pool.live_thread_count == limit
    assert pool.busy_count == limit
    assert pool.idle_count == 0
    assert pool.waiting_native_tasks == 0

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


def test_multi_wave_timeouts_admit_only_newly_available_capacity(monkeypatch) -> None:
    limit = runtime_module.PHASE2B_NATIVE_MAX_IN_FLIGHT
    admission = runtime_module._NativeWorkAdmission(limit)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", admission)
    release_by_index = {index: threading.Event() for index in range(20)}
    lock = threading.Lock()
    started: list[int] = []

    def slow(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        index = int(request.query_id.rsplit("-", 1)[1])
        with lock:
            started.append(index)
        release_by_index[index].wait(3.0)
        return SearchV2ChannelResult(rows=(), returned_row_count=0)

    for index in range(limit):
        with pytest.raises(SearchV2ChannelTimeout):
            runtime_module._invoke_channel(
                slow,
                _direct_native_request(index),
                remaining_deadline_ms=100.0,
            )
    assert sorted(started) == list(range(limit))
    assert admission.in_flight == limit

    while_full_refused = 0
    for index in range(6):
        with pytest.raises(runtime_module.SearchV2NativeCapacityExhausted):
            runtime_module._invoke_channel(
                slow,
                _direct_native_request(10 + index),
                remaining_deadline_ms=100.0,
            )
        while_full_refused += 1
    assert while_full_refused == 6
    assert admission.in_flight == limit

    release_by_index[0].set()
    release_by_index[1].set()
    partial_deadline = time.monotonic() + 2.0
    while admission.in_flight != 2 and time.monotonic() < partial_deadline:
        time.sleep(0.005)
    assert admission.in_flight == 2

    partial_wave_results: list[str] = []
    for index in (10, 11, 12):
        try:
            runtime_module._invoke_channel(
                slow,
                _direct_native_request(index),
                remaining_deadline_ms=100.0,
            )
        except SearchV2ChannelTimeout:
            partial_wave_results.append("timeout")
        except runtime_module.SearchV2NativeCapacityExhausted:
            partial_wave_results.append("refused")
    assert partial_wave_results == ["timeout", "timeout", "refused"]
    assert sorted(started) == [0, 1, 2, 3, 10, 11]
    assert admission.in_flight == limit

    for index in (2, 3, 10, 11):
        release_by_index[index].set()
    final_deadline = time.monotonic() + 3.0
    while admission.in_flight and time.monotonic() < final_deadline:
        time.sleep(0.005)
    assert admission.in_flight == 0

    recovered = runtime_module._invoke_channel(
        _one_row,
        _direct_native_request(20, timeout_ms=500),
        remaining_deadline_ms=500.0,
    )
    assert recovered.returned_row_count == 1
    assert admission.in_flight == 0
    assert admission.max_observed == limit


def test_capacity_refusal_submits_no_request_native_call_and_accounts_zero(
    monkeypatch,
) -> None:
    admission = runtime_module._NativeWorkAdmission(1)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", admission)
    release = threading.Event()
    entered = threading.Event()

    def occupy(_request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
        entered.set()
        release.wait(2.0)
        return SearchV2ChannelResult(rows=(), returned_row_count=0)

    request_calls: list[SearchV2ChannelRequest] = []
    with ThreadPoolExecutor(max_workers=1) as pool:
        occupying = pool.submit(
            runtime_module._invoke_channel,
            occupy,
            _direct_native_request(100, timeout_ms=2_000),
            remaining_deadline_ms=2_000.0,
        )
        assert entered.wait(1.0)
        result = execute_search_v2_runtime(
            query_id="query-p1-1-kis",
            pipeline=_pipeline("query-p1-1-kis"),
            resolver=_resolver(),
            visual_runner=lambda request: request_calls.append(request) or _one_row(request),
            ocr_runner=_no_ocr,
        )
        release.set()
        occupying.result(timeout=1.0)

    assert request_calls == []
    assert result.status == STATUS_RAW_ONLY
    assert result.usage["raw_baseline_invocation_count"] == 1
    assert result.usage["supplemental_retrieval_call_count"] == 0
    assert runtime_module.NATIVE_CAPACITY_EXHAUSTED in result.stop_reasons
    assert admission.in_flight == 0


def test_concurrent_requests_keep_candidates_evidence_usage_and_reasons_isolated() -> None:
    resolver = _resolver()

    def execute(query_id: str, frame_idx: int):
        def visual(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
            row = SearchV2RetrievedRow(
                video_id=f"video-{query_id}",
                frame_idx=frame_idx,
                rank=1,
                score=1.0,
                official_n=1,
            )
            return SearchV2ChannelResult(rows=(row,), returned_row_count=1)

        return execute_search_v2_runtime(
            query_id=query_id,
            pipeline=_pipeline(query_id),
            resolver=resolver,
            visual_runner=visual,
            ocr_runner=_no_ocr,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        first_future = pool.submit(execute, "query-p1-1-kis", 101)
        second_future = pool.submit(execute, "query-p1-2-kis", 202)
        first = first_future.result(timeout=3.0)
        second = second_future.result(timeout=3.0)

    assert {item["query_id"] for item in first.evidence} == {"query-p1-1-kis"}
    assert {item["query_id"] for item in second.evidence} == {"query-p1-2-kis"}
    assert {item["frame_idx"] for item in first.candidates} == {101}
    assert {item["frame_idx"] for item in second.candidates} == {202}
    assert first.usage["supplemental_retrieval_call_count"] == 3
    assert second.usage["supplemental_retrieval_call_count"] == 6
    assert first.stop_reasons == second.stop_reasons == ()
