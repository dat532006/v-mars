"""Phase 2B persistent native worker/slot lifecycle contract tests.

These cover the remediation that replaced the per-call
``ThreadPoolExecutor(max_workers=1)``: four long-lived workers, one per bounded
native slot, with the K=4 zero-wait admission semantics unchanged. The point of
the change is resource lifecycle -- a fresh master thread per native call left a
resident ~13-thread OpenMP team behind every time -- so the assertions here are
about slot ownership, capacity ownership and thread bounding, not about speed.
"""

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

import backend.aic.search_v2.runtime as runtime_module
from backend.aic.search_v2.runtime import (
    SearchV2ChannelRequest,
    SearchV2ChannelResult,
    SearchV2ChannelTimeout,
    SearchV2NativeCapacityExhausted,
    SearchV2RetrievedRow,
)

LIMIT = runtime_module.PHASE2B_NATIVE_MAX_IN_FLIGHT


@pytest.fixture(autouse=True)
def pool(monkeypatch):
    """One fresh persistent pool per test, matching the production worker count."""
    fresh = runtime_module._PersistentNativeWorkerPool(
        runtime_module.PERSISTENT_NATIVE_WORKER_COUNT
    )
    monkeypatch.setattr(runtime_module, "_NATIVE_WORKER_POOL", fresh)
    yield fresh
    fresh.shutdown(timeout=0.5)


@pytest.fixture
def admission(monkeypatch):
    fresh = runtime_module._NativeWorkAdmission(LIMIT)
    monkeypatch.setattr(runtime_module, "_NATIVE_WORK_ADMISSION", fresh)
    return fresh


def _request(index: int, *, timeout_ms: int = 500) -> SearchV2ChannelRequest:
    return SearchV2ChannelRequest(
        query_id=f"synthetic-worker-{index}",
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


def _one_row(request: SearchV2ChannelRequest) -> SearchV2ChannelResult:
    row = SearchV2RetrievedRow(video_id="L01_V001", frame_idx=1, rank=1, score=1.0, official_n=1)
    return SearchV2ChannelResult(rows=(row,), returned_row_count=1)


def _invoke(runner, index: int, *, timeout_ms: int = 500, deadline_ms: float = 500.0):
    return runtime_module._invoke_channel(
        runner, _request(index, timeout_ms=timeout_ms), remaining_deadline_ms=deadline_ms
    )


# --------------------------------------------------------------------------- #
# pool construction and identity
# --------------------------------------------------------------------------- #
def test_production_pool_is_a_single_four_worker_module_singleton() -> None:
    assert runtime_module.PERSISTENT_NATIVE_WORKER_COUNT == LIMIT == 4
    assert isinstance(
        runtime_module._NATIVE_WORKER_POOL, runtime_module._PersistentNativeWorkerPool
    )
    assert runtime_module._NATIVE_WORKER_POOL.size == LIMIT
    # Re-importing the module hands back the same pool object, so no second
    # four-worker set can exist for the same runtime authority.
    import importlib

    again = importlib.import_module("backend.aic.search_v2.runtime")
    assert again._NATIVE_WORKER_POOL is runtime_module._NATIVE_WORKER_POOL


def test_pool_starts_lazily_exactly_once_and_reuses_the_same_threads(pool, admission) -> None:
    assert not pool.started
    assert pool.worker_count == 0

    _invoke(_one_row, 1)
    assert pool.started
    assert pool.worker_count == LIMIT
    first_names = sorted(worker.name for worker in pool._workers)
    first_ids = {id(worker) for worker in pool._workers}

    for index in range(2, 12):
        _invoke(_one_row, index)

    assert pool.worker_count == LIMIT
    assert sorted(worker.name for worker in pool._workers) == first_names
    assert {id(worker) for worker in pool._workers} == first_ids
    assert pool.live_thread_count == LIMIT


def test_repeated_service_construction_does_not_build_a_second_pool(pool, admission) -> None:
    from backend.aic.service import AicSearchService

    AicSearchService()
    AicSearchService()
    assert runtime_module._NATIVE_WORKER_POOL is pool
    assert pool.worker_count == 0  # nothing constructed a pool without a native call


def test_partial_pool_initialization_is_fully_unwound() -> None:
    started: list[runtime_module._NativeWorkerSlot] = []

    class PartialPool(runtime_module._PersistentNativeWorkerPool):
        def ensure_started(self) -> None:
            workers = []
            try:
                for index in range(self.size):
                    if index == 2:
                        raise OSError("deterministic partial init")
                    worker = runtime_module._NativeWorkerSlot(self, f"partial_{index}")
                    worker.start()
                    workers.append(worker)
            except BaseException:
                for worker in workers:
                    worker.stop()
                    worker.join(0.5)
                started.extend(workers)
                raise

    partial = PartialPool(LIMIT)
    with pytest.raises(OSError, match="deterministic partial init"):
        partial.ensure_started()

    assert not partial.started
    assert partial.worker_count == 0
    assert len(started) == 2
    assert all(not worker.alive for worker in started)


def test_shutdown_stops_every_worker_thread(pool, admission) -> None:
    _invoke(_one_row, 1)
    workers = list(pool._workers)
    assert all(worker.alive for worker in workers)

    pool.shutdown(timeout=2.0)

    assert not pool.started
    assert pool.worker_count == 0
    assert all(not worker.alive for worker in workers)


# --------------------------------------------------------------------------- #
# K=4 admission, zero waiting, slot reuse
# --------------------------------------------------------------------------- #
def test_four_simultaneous_native_calls_all_run(pool, admission) -> None:
    release = threading.Event()
    entered = threading.Semaphore(0)
    active = 0
    max_active = 0
    lock = threading.Lock()

    def slow(_request):
        nonlocal active, max_active
        with lock:
            active += 1
            max_active = max(max_active, active)
        entered.release()
        release.wait(3.0)
        with lock:
            active -= 1
        return SearchV2ChannelResult(rows=(), returned_row_count=0)

    with ThreadPoolExecutor(max_workers=LIMIT) as driver:
        futures = [
            driver.submit(_invoke, slow, index, timeout_ms=3_000, deadline_ms=3_000.0)
            for index in range(LIMIT)
        ]
        for _ in range(LIMIT):
            assert entered.acquire(timeout=3.0)
        assert max_active == LIMIT
        assert admission.in_flight == LIMIT
        assert pool.busy_count == LIMIT
        assert pool.idle_count == 0
        assert pool.waiting_native_tasks == 0
        release.set()
        for future in futures:
            future.result(timeout=3.0)

    assert admission.in_flight == 0
    assert pool.idle_count == LIMIT
    assert admission.max_observed == LIMIT


@pytest.mark.parametrize("extra", [1, 3])
def test_calls_beyond_k_are_refused_immediately_with_zero_native_start(
    pool, admission, extra
) -> None:
    release = threading.Event()
    entered = threading.Semaphore(0)
    refused_native_calls = 0

    def occupy(_request):
        entered.release()
        release.wait(3.0)
        return SearchV2ChannelResult(rows=(), returned_row_count=0)

    def must_not_run(_request):
        nonlocal refused_native_calls
        refused_native_calls += 1
        return SearchV2ChannelResult(rows=(), returned_row_count=0)

    with ThreadPoolExecutor(max_workers=LIMIT) as driver:
        futures = [
            driver.submit(_invoke, occupy, index, timeout_ms=3_000, deadline_ms=3_000.0)
            for index in range(LIMIT)
        ]
        for _ in range(LIMIT):
            assert entered.acquire(timeout=3.0)

        refusals = 0
        started = time.perf_counter()
        for index in range(extra):
            with pytest.raises(SearchV2NativeCapacityExhausted):
                _invoke(must_not_run, 100 + index, timeout_ms=3_000, deadline_ms=3_000.0)
            refusals += 1
        # Refusal is non-blocking: it must not wait on the occupied slots.
        assert time.perf_counter() - started < 0.5

        assert refusals == extra
        assert refused_native_calls == 0
        assert pool.waiting_native_tasks == 0
        assert pool.idle_count == 0
        release.set()
        for future in futures:
            future.result(timeout=3.0)

    assert admission.in_flight == 0
    assert pool.idle_count == LIMIT


def test_no_task_ever_waits_behind_a_running_native_task(pool, admission) -> None:
    release = threading.Event()
    entered = threading.Semaphore(0)
    observations: list[int] = []

    def occupy(_request):
        entered.release()
        while not release.is_set():
            observations.append(pool.waiting_native_tasks)
            time.sleep(0.001)
        return SearchV2ChannelResult(rows=(), returned_row_count=0)

    with ThreadPoolExecutor(max_workers=LIMIT) as driver:
        futures = [
            driver.submit(_invoke, occupy, index, timeout_ms=3_000, deadline_ms=3_000.0)
            for index in range(LIMIT)
        ]
        for _ in range(LIMIT):
            assert entered.acquire(timeout=3.0)
        for index in range(6):
            with pytest.raises(SearchV2NativeCapacityExhausted):
                _invoke(_one_row, 200 + index)
            assert pool.waiting_native_tasks == 0
        release.set()
        for future in futures:
            future.result(timeout=3.0)

    assert observations
    assert set(observations) == {0}
    assert pool.waiting_native_tasks == 0


def test_a_busy_slot_refuses_a_second_task(pool, admission) -> None:
    pool.ensure_started()
    worker = pool.checkout()
    assert worker is not None
    handle = runtime_module._NativeTaskHandle(lambda: _one_row(_request(1)), lambda: None)
    other = runtime_module._NativeTaskHandle(lambda: _one_row(_request(2)), lambda: None)

    # Stop the worker first so the task stays pending and the slot stays loaded.
    worker._stopping = True
    worker.hand_off(handle)
    with pytest.raises(runtime_module.SearchV2NativeWorkerDefect, match="already holds a task"):
        worker.hand_off(other)


def test_completed_slot_becomes_reusable_across_waves(pool, admission) -> None:
    waves = 5
    for wave in range(waves):
        with ThreadPoolExecutor(max_workers=LIMIT) as driver:
            futures = [
                driver.submit(_invoke, _one_row, wave * 10 + index) for index in range(LIMIT)
            ]
            for future in futures:
                assert future.result(timeout=3.0).returned_row_count == 1
        assert admission.in_flight == 0
        assert pool.idle_count == LIMIT

    assert pool.worker_count == LIMIT
    assert pool.checkout_count == pool.checkin_count == waves * LIMIT
    assert pool.slot_return_failure_count == 0


def test_slot_returns_to_the_idle_set_before_its_capacity_permit(pool, admission) -> None:
    """The ordering that keeps a granted permit backed by a real idle worker."""
    events: list[str] = []

    class OrderedPool(runtime_module._PersistentNativeWorkerPool):
        def checkin(self, worker) -> None:
            super().checkin(worker)
            events.append("SLOT_RETURNED")

    class OrderedAdmission(runtime_module._NativeWorkAdmission):
        def release(self) -> None:
            events.append("CAPACITY_RELEASED")
            super().release()

    ordered_pool = OrderedPool(LIMIT)
    ordered_admission = OrderedAdmission(LIMIT)
    runtime_module._NATIVE_WORKER_POOL = ordered_pool
    runtime_module._NATIVE_WORK_ADMISSION = ordered_admission
    try:
        for index in range(6):
            _invoke(_one_row, index)
    finally:
        ordered_pool.shutdown(timeout=0.5)
        runtime_module._NATIVE_WORKER_POOL = pool
        runtime_module._NATIVE_WORK_ADMISSION = admission

    assert events == ["SLOT_RETURNED", "CAPACITY_RELEASED"] * 6


# --------------------------------------------------------------------------- #
# timeout, late completion and exactly-once ownership
# --------------------------------------------------------------------------- #
def test_caller_timeout_holds_capacity_and_slot_until_native_completion(pool, admission) -> None:
    entered = threading.Event()
    release = threading.Event()

    def late(_request):
        entered.set()
        release.wait(3.0)
        return _one_row(_request)

    with pytest.raises(SearchV2ChannelTimeout):
        _invoke(late, 1, timeout_ms=40, deadline_ms=100.0)

    assert entered.is_set()
    assert admission.in_flight == 1
    assert pool.busy_count == 1
    assert pool.idle_count == LIMIT - 1

    release.set()
    deadline = time.monotonic() + 3.0
    while admission.in_flight and time.monotonic() < deadline:
        time.sleep(0.005)

    assert admission.in_flight == 0
    assert pool.idle_count == LIMIT
    assert pool.checkout_count == pool.checkin_count == 1


def test_late_completion_never_commits_a_result(pool, admission) -> None:
    entered = threading.Event()
    release = threading.Event()
    handles: list[runtime_module._NativeTaskHandle] = []
    real_handle = runtime_module._NativeTaskHandle

    def capture(call, release_capacity):
        handle = real_handle(call, release_capacity)
        handles.append(handle)
        return handle

    runtime_module._NativeTaskHandle = capture
    try:

        def late(request):
            entered.set()
            release.wait(3.0)
            return _one_row(request)

        with pytest.raises(SearchV2ChannelTimeout):
            _invoke(late, 1, timeout_ms=40, deadline_ms=100.0)
    finally:
        runtime_module._NativeTaskHandle = real_handle

    assert len(handles) == 1
    handle = handles[0]
    assert handle.abandoned is True
    assert handle.committed is False

    release.set()
    deadline = time.monotonic() + 3.0
    while not handle.completed and time.monotonic() < deadline:
        time.sleep(0.005)

    assert handle.completed is True
    assert handle.committed is False
    assert admission.in_flight == 0


def test_native_exception_returns_slot_and_capacity_exactly_once(pool, admission) -> None:
    def failing(_request):
        raise ValueError("deterministic native failure")

    for _ in range(6):
        with pytest.raises(ValueError, match="deterministic native failure"):
            _invoke(failing, 1)

    assert admission.in_flight == 0
    assert pool.checkout_count == pool.checkin_count == 6
    assert pool.idle_count == LIMIT
    assert pool.slot_return_failure_count == 0


def test_lifecycle_counters_reconcile_across_every_outcome(pool, admission) -> None:
    """CAPACITY_ACQUIRE/RELEASE, NATIVE_START, RESULT_COMMIT and SLOT_RETURN."""
    native_starts = 0
    commits = 0

    def ok(request):
        nonlocal native_starts
        native_starts += 1
        return _one_row(request)

    def boom(_request):
        nonlocal native_starts
        native_starts += 1
        raise RuntimeError("deterministic native failure")

    entered = threading.Event()
    release = threading.Event()

    def late(request):
        nonlocal native_starts
        native_starts += 1
        entered.set()
        release.wait(3.0)
        return _one_row(request)

    commits += bool(_invoke(ok, 1))
    with pytest.raises(RuntimeError):
        _invoke(boom, 2)
    with pytest.raises(SearchV2ChannelTimeout):
        _invoke(late, 3, timeout_ms=40, deadline_ms=100.0)
    assert entered.is_set()
    release.set()
    deadline = time.monotonic() + 3.0
    while admission.in_flight and time.monotonic() < deadline:
        time.sleep(0.005)

    assert native_starts == 3
    assert commits == 1  # the timed-out call never handed a result back
    assert admission.in_flight == 0
    assert pool.checkout_count == 3
    assert pool.checkin_count == 3
    assert pool.slot_return_failure_count == 0
    assert pool.idle_count == LIMIT


# --------------------------------------------------------------------------- #
# thread bounding: the actual point of the remediation
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("calls", [41, 82])
def test_repeated_waves_add_no_thread_per_call(pool, admission, calls) -> None:
    baseline = threading.active_count()
    _invoke(_one_row, 0)
    after_warmup = threading.active_count()

    for index in range(1, calls):
        _invoke(_one_row, index)

    after_calls = threading.active_count()

    assert pool.worker_count == LIMIT
    assert pool.live_thread_count == LIMIT
    # Warm-up builds the four persistent masters once...
    assert after_warmup - baseline <= LIMIT
    # ...and the remaining calls build nothing at all.
    assert after_calls == after_warmup
    assert pool.checkout_count == pool.checkin_count == calls


def test_cross_request_native_state_does_not_contaminate(pool, admission) -> None:
    def runner_for(tag: str):
        def runner(request):
            assert request.query_id == tag
            row = SearchV2RetrievedRow(video_id=tag, frame_idx=7, rank=1, score=1.0, official_n=1)
            return SearchV2ChannelResult(rows=(row,), returned_row_count=1)

        return runner

    def call(index: int):
        tag = f"synthetic-worker-{index}"
        return runtime_module._invoke_channel(
            runner_for(tag), _request(index), remaining_deadline_ms=3_000.0
        )

    with ThreadPoolExecutor(max_workers=LIMIT) as driver:
        futures = {index: driver.submit(call, index) for index in range(12)}
        for index, future in futures.items():
            result = future.result(timeout=5.0)
            assert result.rows[0].video_id == f"synthetic-worker-{index}"

    assert admission.in_flight == 0
    assert pool.idle_count == LIMIT
