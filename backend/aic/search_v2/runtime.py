"""Bounded Phase 2B executor for the validated Phase 2A work envelope.

This module owns supplemental orchestration only.  It never invokes the legacy
raw baseline, never fuses supplemental rows into production order, and never
implements Phase 3 aggregation or temporal logic.
"""

from __future__ import annotations

import hashlib
import math
import threading
import time
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from concurrent.futures import TimeoutError as FutureTimeoutError
from dataclasses import dataclass, field
from typing import Any

from backend.aic.search_v2.capability_intents import (
    CapabilityIntentEnvelopeV1,
    detect_capability_intents_v1,
)
from backend.aic.search_v2.english_authority import (
    AUTHORITY_LOCK_SHA,
    PerClueEnglishBindingUnresolved,
    PerClueEnglishResolver,
    ResolvedEnglishBinding,
)
from backend.aic.search_v2.execution_budget import (
    AUTHORIZED,
    PARTIAL,
    RAW_ONLY,
    REFUSED,
    REQUESTED_UNAVAILABLE,
    VISUAL_ARM_ORDER,
    ExecutionBudgetProfileV1,
    ExecutionPlanEnvelopeV1,
    ExecutionPlanValidationError,
    ExecutionWorkItemV1,
    locked_execution_budget_profile_v1,
    plan_execution_v1,
    validate_execution_plan_envelope_v1,
)
from backend.aic.search_v2.query_plan import (
    QueryPlanEnvelopeV2,
    SemanticClueV1,
    build_query_plan_envelope_v1,
    canonical_json_bytes,
)
from backend.aic.search_v2.semantic_structurer import structure_query_plan_v1

RUNTIME_SCHEMA_VERSION = 1
RUNTIME_VERSION = "search-v2-phase2b-runtime-v1"

STATUS_COMPLETE = "complete"
STATUS_PARTIAL = "partial"
STATUS_RAW_ONLY = "raw_only"
STATUS_REFUSED = "refused"
STATUS_AUTHORITY_FAILURE = "authority_failure"

PHASE2B_NATIVE_MAX_IN_FLIGHT = 4
PHASE2B_MAX_WAITING_NATIVE_TASKS = 0

ORIGINAL_VI = "ORIGINAL_VI"
ORIGINAL_VI_OCR = "ORIGINAL_VI_OCR"

AUTHORITY_BINDING_FAILURE = "PER_CLUE_ENGLISH_AUTHORITY_FAILURE"
CANONICAL_SOURCE_IDENTITY_MISMATCH = "CANONICAL_SEMANTIC_SOURCE_IDENTITY_MISMATCH"
PLAN_VALIDATION_FAILURE = "PHASE2A_PLAN_VALIDATION_FAILURE"
REQUIRED_VISUAL_RUNTIME_FAILURE = "REQUIRED_VISUAL_RUNTIME_FAILURE"
OPTIONAL_VISUAL_ATOMIC_OMISSION = "OPTIONAL_VISUAL_ATOMIC_OMISSION"
CHANNEL_TIMEOUT = "CHANNEL_TIMEOUT"
CHANNEL_FAILURE = "CHANNEL_FAILURE"
TOTAL_DEADLINE_EXCEEDED = "TOTAL_DEADLINE_EXCEEDED"
NATIVE_CAPACITY_EXHAUSTED = "NATIVE_CAPACITY_EXHAUSTED"
OCR_INDEX_UNAVAILABLE = "OCR_INDEX_UNAVAILABLE"
ACTUAL_USAGE_CAP_EXCEEDED = "ACTUAL_USAGE_CAP_EXCEEDED"
EVIDENCE_BYTES_CAP_EXCEEDED = "EVIDENCE_BYTES_CAP_EXCEEDED"
OCR_GATE_NOT_ACTIVATED = "OCR_GATE_NOT_ACTIVATED"
ASR_REQUESTED_UNAVAILABLE = "ASR_REQUESTED_UNAVAILABLE"


class SearchV2RuntimeError(RuntimeError):
    """A Phase 2B executor or channel contract failed."""


class SearchV2ChannelTimeout(TimeoutError):
    """A channel adapter reached its Phase 2A per-invocation timeout."""


class SearchV2NativeCapacityExhausted(SearchV2RuntimeError):
    """No bounded Phase 2B native-work slot is currently available."""


class SearchV2ChannelUnavailable(SearchV2RuntimeError):
    """A channel precondition failed before its exact native call boundary."""


class SearchV2NativeWorkerDefect(RuntimeError):
    """A persistent native worker/slot invariant failed.

    Deliberately *not* a :class:`SearchV2RuntimeError`: the executor's stop-reason
    mapping reads that type as a Phase 2A usage-cap violation, and a resource
    defect must not be reported as one. This lands on the ordinary channel-failure
    path, exactly where a per-call executor construction failure used to land.
    """


@dataclass
class _NativeCallLifecycle:
    """Atomic hand-off between the caller and one submitted native worker."""

    _lock: threading.Lock = field(default_factory=threading.Lock)
    _started: bool = False
    _abandoned: bool = False

    def try_start(self) -> bool:
        with self._lock:
            if self._abandoned:
                return False
            self._started = True
            return True

    def abandon(self) -> bool:
        with self._lock:
            self._abandoned = True
            return self._started

    @property
    def started(self) -> bool:
        with self._lock:
            return self._started

    @property
    def abandoned(self) -> bool:
        with self._lock:
            return self._abandoned


class _NativeWorkAdmission:
    """Zero-wait admission bound held until the native function actually ends."""

    def __init__(self, max_in_flight: int) -> None:
        if type(max_in_flight) is not int or max_in_flight < 1:
            raise ValueError("max_in_flight must be a positive integer")
        self.max_in_flight = max_in_flight
        self._semaphore = threading.BoundedSemaphore(max_in_flight)
        self._lock = threading.Lock()
        self._in_flight = 0
        self._max_observed = 0

    def try_acquire(self) -> bool:
        if not self._semaphore.acquire(blocking=False):
            return False
        with self._lock:
            self._in_flight += 1
            self._max_observed = max(self._max_observed, self._in_flight)
        return True

    def release(self) -> None:
        with self._lock:
            self._in_flight -= 1
            if self._in_flight < 0:
                raise RuntimeError("native-work admission released below zero")
        self._semaphore.release()

    @property
    def in_flight(self) -> int:
        with self._lock:
            return self._in_flight

    @property
    def max_observed(self) -> int:
        with self._lock:
            return self._max_observed


_NATIVE_WORK_ADMISSION = _NativeWorkAdmission(PHASE2B_NATIVE_MAX_IN_FLIGHT)


class _NativeTaskHandle:
    """One admitted native call, its capacity owner, and its exactly-once result.

    This is where "late completion is permitted, late commit is not" becomes
    explicit: :meth:`result` is the only path a value ever takes back to the
    caller, and it refuses to hand one over once the caller has timed out.
    """

    def __init__(
        self,
        call: Callable[[], SearchV2ChannelResult],
        release_capacity: Callable[[], None],
    ) -> None:
        self._call = call
        self._release_capacity = release_capacity
        self._done = threading.Event()
        self._lock = threading.Lock()
        self._value: SearchV2ChannelResult | None = None
        self._error: BaseException | None = None
        self._abandoned = False
        self._committed = False

    def execute(self, worker: "_NativeWorkerSlot") -> None:
        """Run the native call, return the slot, release capacity, then publish.

        The slot has to be reusable *before* its capacity permit becomes visible
        again. Releasing first would let a freshly admitted caller win a permit
        with no idle worker behind it -- exactly the zero-wait race this design
        exists to prevent. ``execute`` never raises: the persistent worker thread
        must survive every native outcome.
        """
        value: SearchV2ChannelResult | None = None
        error: BaseException | None = None
        try:
            value = self._call()
        except BaseException as exc:  # noqa: BLE001 - handed to the caller verbatim
            error = exc
        try:
            worker.pool.checkin(worker)
        except BaseException as exc:  # noqa: BLE001 - a slot-return defect must surface
            if error is None:
                error = exc
                value = None
        finally:
            self._release_capacity()
        with self._lock:
            self._value = value
            self._error = error
        self._done.set()

    def result(self, timeout: float) -> SearchV2ChannelResult:
        """Return the native result, or refuse it forever once the caller times out."""

        completed = self._done.wait(timeout)
        with self._lock:
            if not completed:
                # A result published inside this window is still abandoned work:
                # the caller has already given up and must never observe it.
                self._abandoned = True
                raise FutureTimeoutError("native call exceeded the caller timeout")
            self._committed = True
            if self._error is not None:
                raise self._error
            if self._value is None:
                raise SearchV2NativeWorkerDefect("native call published no result")
            return self._value

    @property
    def completed(self) -> bool:
        return self._done.is_set()

    @property
    def abandoned(self) -> bool:
        with self._lock:
            return self._abandoned

    @property
    def committed(self) -> bool:
        with self._lock:
            return self._committed


class _NativeWorkerSlot:
    """One persistent worker thread bound to exactly one native execution slot.

    A slot holds at most one task and only ever receives one while it is checked
    out of the pool's idle set, so there is no structure here in which native
    work can accumulate behind a running call.
    """

    def __init__(self, pool: "_PersistentNativeWorkerPool", name: str) -> None:
        self.pool = pool
        self.checked_out = False
        self._task: _NativeTaskHandle | None = None
        self._executing = False
        self._wake = threading.Event()
        self._stopping = False
        self._thread = threading.Thread(target=self._run, name=name, daemon=True)

    @property
    def name(self) -> str:
        return self._thread.name

    @property
    def alive(self) -> bool:
        return self._thread.is_alive()

    @property
    def queued_task_count(self) -> int:
        """Tasks assigned to this slot while it is already running one.

        Structurally always zero -- :meth:`hand_off` refuses a second task, and
        only a caller holding this slot exclusively can reach it at all.
        """
        return 1 if (self._task is not None and self._executing) else 0

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stopping = True
        self._wake.set()

    def join(self, timeout: float | None = None) -> None:
        self._thread.join(timeout)

    def hand_off(self, task: _NativeTaskHandle) -> None:
        """Give an idle worker exactly one task; never queue behind a running one."""

        if self._task is not None:
            raise SearchV2NativeWorkerDefect("native worker slot already holds a task")
        self._task = task
        try:
            self._wake.set()
        except BaseException:
            # The worker never saw this task, so the slot stays clean for its
            # owner to return it without a capacity or slot leak.
            self._task = None
            raise

    def _run(self) -> None:
        while True:
            self._wake.wait()
            self._wake.clear()
            task = self._task
            self._task = None
            if task is None:
                if self._stopping:
                    return
                continue
            self._executing = True
            try:
                task.execute(self)
            finally:
                self._executing = False
            if self._stopping:
                return


class _PersistentNativeWorkerPool:
    """A fixed set of persistent native workers, one per bounded execution slot.

    This replaces the per-call ``ThreadPoolExecutor(max_workers=1)``. Every fresh
    master thread made PyTorch/OpenMP build another ~13-thread team that stayed
    resident after the executor was discarded, so live threads and RSS grew
    linearly with native calls (~1.81 MiB/call measured, agreeing with the
    official ON slope to ~1.7%). Four long-lived masters build four teams once.

    The pool never queues: a task is handed to a worker the caller has already
    checked out of the idle set, and a slot is returned to that set *before* its
    capacity permit is released, so an available permit always has an idle
    worker behind it.
    """

    def __init__(self, size: int, name_prefix: str = "aic-search-v2") -> None:
        if type(size) is not int or size < 1:
            raise ValueError("persistent native worker count must be a positive integer")
        self.size = size
        self._name_prefix = name_prefix
        self._lock = threading.Lock()
        self._workers: tuple[_NativeWorkerSlot, ...] = ()
        self._idle: list[_NativeWorkerSlot] = []
        self._started = False
        self.checkout_count = 0
        self.checkin_count = 0
        self.slot_return_failure_count = 0

    def ensure_started(self) -> None:
        """Build the worker set once, or fully unwind a partial construction."""

        if self._started:
            return
        with self._lock:
            if self._started:
                return
            workers: list[_NativeWorkerSlot] = []
            try:
                for index in range(self.size):
                    worker = _NativeWorkerSlot(self, f"{self._name_prefix}_{index}")
                    worker.start()
                    workers.append(worker)
            except BaseException:
                # A half-built pool must never become observable, and no capacity
                # has been taken yet, so a retry starts from a clean state.
                for worker in workers:
                    worker.stop()
                raise
            self._workers = tuple(workers)
            self._idle = list(workers)
            self._started = True

    def checkout(self) -> "_NativeWorkerSlot | None":
        with self._lock:
            if not self._started:
                raise SearchV2NativeWorkerDefect("native worker pool is not started")
            if not self._idle:
                return None
            worker = self._idle.pop()
            worker.checked_out = True
            self.checkout_count += 1
            return worker

    def checkin(self, worker: _NativeWorkerSlot) -> None:
        with self._lock:
            if not worker.checked_out:
                self.slot_return_failure_count += 1
                raise SearchV2NativeWorkerDefect("native worker slot was returned twice")
            worker.checked_out = False
            self._idle.append(worker)
            self.checkin_count += 1

    def shutdown(self, timeout: float = 1.0) -> None:
        """Stop every worker; used by process/test teardown, never on the hot path."""

        with self._lock:
            workers = self._workers
            self._workers = ()
            self._idle = []
            self._started = False
        for worker in workers:
            worker.stop()
        for worker in workers:
            worker.join(timeout)

    @property
    def started(self) -> bool:
        return self._started

    @property
    def worker_count(self) -> int:
        with self._lock:
            return len(self._workers)

    @property
    def idle_count(self) -> int:
        with self._lock:
            return len(self._idle)

    @property
    def busy_count(self) -> int:
        with self._lock:
            return len(self._workers) - len(self._idle)

    @property
    def live_thread_count(self) -> int:
        with self._lock:
            return sum(1 for worker in self._workers if worker.alive)

    @property
    def waiting_native_tasks(self) -> int:
        """Native tasks queued behind an already-running native call: always 0."""

        with self._lock:
            return sum(worker.queued_task_count for worker in self._workers)


PERSISTENT_NATIVE_WORKER_COUNT = PHASE2B_NATIVE_MAX_IN_FLIGHT

#: The single production worker pool. One module object means one pool: nothing
#: else in the runtime constructs one, so a duplicate four-worker set for the
#: same runtime authority is not reachable without reloading this module.
_NATIVE_WORKER_POOL = _PersistentNativeWorkerPool(PERSISTENT_NATIVE_WORKER_COUNT)


@dataclass(frozen=True)
class SearchV2Pipeline:
    source_plan: QueryPlanEnvelopeV2
    capability_intents: CapabilityIntentEnvelopeV1
    budget_profile: ExecutionBudgetProfileV1
    execution_plan: ExecutionPlanEnvelopeV1


def build_search_v2_pipeline(
    *, query_id: str, query_type: str, source_text: str
) -> SearchV2Pipeline:
    """Build Phase 1A→1B→1C→2A from the exact immutable request text."""

    source_sha256 = hashlib.sha256(source_text.encode("utf-8")).hexdigest()
    base = build_query_plan_envelope_v1(
        query_id=query_id,
        query_type=query_type,
        source_text=source_text,
        source_sha256=source_sha256,
    )
    source = structure_query_plan_v1(base)
    intents = detect_capability_intents_v1(source)
    profile = locked_execution_budget_profile_v1()
    plan = plan_execution_v1(source, intents, profile)
    return SearchV2Pipeline(
        source_plan=source,
        capability_intents=intents,
        budget_profile=profile,
        execution_plan=plan,
    )


@dataclass(frozen=True)
class SearchV2ChannelRequest:
    query_id: str
    source_plan_digest: str
    execution_plan_digest: str
    clue_id: str
    clue_excerpt_sha256: str
    capability: str
    channel_id: str
    query_vi: str
    query_en: str
    query_en_sha256: str | None
    binding_provenance: str
    top_k: int
    timeout_ms: int
    _native_call_lifecycle: _NativeCallLifecycle = field(
        default_factory=_NativeCallLifecycle,
        compare=False,
        repr=False,
    )

    def mark_native_call_started(self) -> bool:
        """Claim the exact native-call boundary unless the caller abandoned it."""

        return self._native_call_lifecycle.try_start()

    @property
    def native_call_started(self) -> bool:
        return self._native_call_lifecycle.started


@dataclass(frozen=True)
class SearchV2RetrievedRow:
    """One source occurrence contributing to a final supplemental candidate."""

    video_id: str
    frame_idx: int
    rank: int
    score: float
    official_n: int | None = None
    source_video_id: str | None = None
    source_n: int | None = None

    def validate(self) -> None:
        if not isinstance(self.video_id, str) or not self.video_id:
            raise SearchV2RuntimeError("retrieved row has invalid video_id")
        for name, value, minimum in (
            ("frame_idx", self.frame_idx, 0),
            ("rank", self.rank, 1),
        ):
            if type(value) is not int or value < minimum:
                raise SearchV2RuntimeError(f"retrieved row has invalid {name}")
        for name, value in (("official_n", self.official_n), ("source_n", self.source_n)):
            if value is not None and (type(value) is not int or value < 1):
                raise SearchV2RuntimeError(f"retrieved row has invalid {name}")
        if (
            isinstance(self.score, bool)
            or not isinstance(self.score, (int, float))
            or (not math.isfinite(float(self.score)))
        ):
            raise SearchV2RuntimeError("retrieved row has invalid score")


@dataclass(frozen=True)
class SearchV2ChannelResult:
    rows: tuple[SearchV2RetrievedRow, ...]
    returned_row_count: int

    def validate(self, request: SearchV2ChannelRequest) -> None:
        if type(self.returned_row_count) is not int or self.returned_row_count < 0:
            raise SearchV2RuntimeError("channel returned-row count is invalid")
        if self.returned_row_count != len(self.rows):
            raise SearchV2RuntimeError("channel returned-row accounting mismatch")
        if self.returned_row_count > request.top_k:
            raise SearchV2RuntimeError("channel returned more rows than authorized top_k")
        for row in self.rows:
            row.validate()


VisualRunner = Callable[[SearchV2ChannelRequest], SearchV2ChannelResult]
OcrRunner = Callable[[SearchV2ChannelRequest], SearchV2ChannelResult]


def _invoke_channel(
    runner: VisualRunner | OcrRunner,
    request: SearchV2ChannelRequest,
    *,
    remaining_deadline_ms: float,
) -> SearchV2ChannelResult:
    """Bound one synchronous adapter without retrying a timed-out invocation."""

    timeout_ms = min(float(request.timeout_ms), remaining_deadline_ms)
    if timeout_ms <= 0:
        raise SearchV2ChannelTimeout("Search V2 total deadline exhausted")
    admission = _NATIVE_WORK_ADMISSION
    pool = _NATIVE_WORKER_POOL

    # Fully initialize the release-once owner before native admission.  No
    # resource construction or closure setup may sit between a successful
    # try_acquire() and the guarded hand-off below.
    release_lock = threading.Lock()
    capacity_released = False

    def release_capacity_once() -> None:
        nonlocal capacity_released
        with release_lock:
            if capacity_released:
                return
            capacity_released = True
        admission.release()

    def run_admitted() -> SearchV2ChannelResult:
        if request._native_call_lifecycle.abandoned:
            raise SearchV2ChannelTimeout("Search V2 caller abandoned before native start")
        if request.channel_id != "ocr_b" and not request.mark_native_call_started():
            raise SearchV2ChannelTimeout("Search V2 caller abandoned before native start")
        return runner(request)

    # The persistent workers exist before admission, so a pool setup failure --
    # including a partially built pool -- can never strand a capacity permit.
    pool.ensure_started()
    task = _NativeTaskHandle(run_admitted, release_capacity_once)

    if not admission.try_acquire():
        raise SearchV2NativeCapacityExhausted(
            f"Search V2 native capacity is limited to {PHASE2B_NATIVE_MAX_IN_FLIGHT}"
        )

    worker: _NativeWorkerSlot | None = None
    try:
        worker = pool.checkout()
        if worker is None:
            # A granted permit always has an idle slot behind it, so this is a
            # fail-closed defect signal rather than an ordinary refusal.
            raise SearchV2NativeWorkerDefect(
                "admitted Search V2 native work found no idle persistent worker"
            )
        worker.hand_off(task)
    except BaseException:
        try:
            if worker is not None:
                pool.checkin(worker)
        finally:
            release_capacity_once()
        raise

    try:
        return task.result(timeout_ms / 1000.0)
    except FutureTimeoutError as exc:
        request._native_call_lifecycle.abandon()
        raise SearchV2ChannelTimeout(f"{request.channel_id} exceeded {int(timeout_ms)} ms") from exc


@dataclass
class _Usage:
    raw_baseline_invocation_count: int = 1
    supplemental_retrieval_call_count: int = 0
    per_channel_calls: Counter[str] = field(default_factory=Counter)
    returned_rows: int = 0
    unique_candidates: int = 0
    evidence_records: int = 0
    evidence_bytes: int = 0
    timeouts: int = 0
    unavailable_channels: Counter[str] = field(default_factory=Counter)

    def to_record(self) -> dict[str, Any]:
        return {
            "raw_baseline_invocation_count": self.raw_baseline_invocation_count,
            "supplemental_retrieval_call_count": self.supplemental_retrieval_call_count,
            "per_channel_calls": {
                channel: self.per_channel_calls.get(channel, 0)
                for channel in ("arm1", "arm2", "arm3", "ocr_b", "asr")
            },
            "returned_rows": self.returned_rows,
            "unique_candidates": self.unique_candidates,
            "evidence_records": self.evidence_records,
            "evidence_bytes": self.evidence_bytes,
            "timeouts": self.timeouts,
            "unavailable_channels": {
                channel: self.unavailable_channels.get(channel, 0)
                for channel in ("arm1", "arm2", "arm3", "ocr_b", "asr")
            },
        }


@dataclass(frozen=True)
class SearchV2RuntimeResult:
    status: str
    source_plan_digest: str
    execution_plan_digest: str
    budget_profile_id: str
    budget_profile_digest: str
    authority_fixture_sha256: str
    authority_manifest_sha256: str
    authority_manifest_digest: str
    authority_freeze_digest: str
    usage: Mapping[str, Any]
    stop_reasons: tuple[str, ...]
    candidates: tuple[Mapping[str, Any], ...]
    evidence: tuple[Mapping[str, Any], ...]

    def to_record(self) -> dict[str, Any]:
        return {
            "schema_version": RUNTIME_SCHEMA_VERSION,
            "runtime_version": RUNTIME_VERSION,
            "status": self.status,
            "source_plan_digest": self.source_plan_digest,
            "execution_plan_digest": self.execution_plan_digest,
            "budget_profile_id": self.budget_profile_id,
            "budget_profile_digest": self.budget_profile_digest,
            "authority_lock_sha": AUTHORITY_LOCK_SHA,
            "authority_fixture_sha256": self.authority_fixture_sha256,
            "authority_manifest_sha256": self.authority_manifest_sha256,
            "authority_manifest_digest": self.authority_manifest_digest,
            "authority_freeze_digest": self.authority_freeze_digest,
            "usage": dict(self.usage),
            "stop_reasons": list(self.stop_reasons),
            "candidates": [dict(candidate) for candidate in self.candidates],
            "evidence": [dict(item) for item in self.evidence],
            "production_order_replaced": False,
            "early_modality_intersection_used": False,
            "phase3_fusion_applied": False,
            "asr_runtime_call_count": 0,
        }


def _clues(source: QueryPlanEnvelopeV2) -> dict[str, SemanticClueV1]:
    return {clue.clue_id: clue for clue in source.semantic_clues}


def _visual_items(items: Sequence[ExecutionWorkItemV1]) -> tuple[ExecutionWorkItemV1, ...]:
    return tuple(item for item in items if item.capability == "visual" and item.state == AUTHORIZED)


def _authorized_ocr(items: Sequence[ExecutionWorkItemV1]) -> ExecutionWorkItemV1 | None:
    matches = [item for item in items if item.channel_id == "ocr_b" and item.state == AUTHORIZED]
    if len(matches) > 1:
        raise SearchV2RuntimeError("duplicate authorized OCR work")
    return matches[0] if matches else None


def _candidate_evidence(
    *,
    query_id: str,
    pipeline: SearchV2Pipeline,
    clue: SemanticClueV1,
    request: SearchV2ChannelRequest,
    rows: Sequence[SearchV2RetrievedRow],
    evidence_start: int,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    evidence: list[dict[str, Any]] = []
    candidates: list[dict[str, Any]] = []
    for offset, row in enumerate(rows, start=evidence_start):
        evidence_id = f"ev-{offset:06d}"
        evidence.append(
            {
                "evidence_id": evidence_id,
                "query_id": query_id,
                "source_plan_digest": pipeline.source_plan.canonical_digest,
                "execution_plan_digest": pipeline.execution_plan.canonical_digest,
                "clue_id": clue.clue_id,
                "clue_excerpt_sha256": clue.excerpt_sha256,
                "capability": request.capability,
                "channel_id": request.channel_id,
                "video_id": row.video_id,
                "frame_idx": row.frame_idx,
                "official_n": row.official_n,
                "source_video_id": row.source_video_id,
                "source_n": row.source_n,
                "rank": row.rank,
                "score": float(row.score),
                "query_text_sha256": hashlib.sha256(
                    (request.query_en or request.query_vi).encode("utf-8")
                ).hexdigest(),
                "query_en_sha256": request.query_en_sha256,
                "binding_provenance": request.binding_provenance,
            }
        )
        candidates.append(
            {
                "video_id": row.video_id,
                "frame_idx": row.frame_idx,
                "evidence_id": evidence_id,
            }
        )
    return candidates, evidence


def _union_candidates(
    raw_candidates: Sequence[Mapping[str, Any]], evidence: Sequence[Mapping[str, Any]]
) -> tuple[dict[str, Any], ...]:
    evidence_by_id = {str(item["evidence_id"]): item for item in evidence}
    grouped: dict[tuple[str, int], list[str]] = {}
    order: list[tuple[str, int]] = []
    for item in raw_candidates:
        identity = (str(item["video_id"]), int(item["frame_idx"]))
        if identity not in grouped:
            grouped[identity] = []
            order.append(identity)
        evidence_id = str(item["evidence_id"])
        if evidence_id not in evidence_by_id:
            raise SearchV2RuntimeError("candidate references missing evidence")
        grouped[identity].append(evidence_id)
    return tuple(
        {
            "candidate_id": f"cand-{index:06d}",
            "video_id": identity[0],
            "frame_idx": identity[1],
            "evidence_ids": grouped[identity],
        }
        for index, identity in enumerate(order, start=1)
    )


def _empty_result(
    *,
    status: str,
    pipeline: SearchV2Pipeline,
    resolver: PerClueEnglishResolver,
    usage: _Usage,
    stop_reasons: Sequence[str],
) -> SearchV2RuntimeResult:
    authority = resolver.authority
    usage.unique_candidates = 0
    usage.evidence_records = 0
    usage.evidence_bytes = 0
    return SearchV2RuntimeResult(
        status=status,
        source_plan_digest=pipeline.source_plan.canonical_digest,
        execution_plan_digest=pipeline.execution_plan.canonical_digest,
        budget_profile_id=pipeline.budget_profile.profile_id,
        budget_profile_digest=pipeline.budget_profile.canonical_digest,
        authority_fixture_sha256=authority.fixture_sha256,
        authority_manifest_sha256=authority.manifest_sha256,
        authority_manifest_digest=authority.manifest_canonical_digest,
        authority_freeze_digest=authority.freeze_canonical_digest,
        usage=usage.to_record(),
        stop_reasons=tuple(dict.fromkeys(stop_reasons)),
        candidates=(),
        evidence=(),
    )


def execute_search_v2_runtime(
    *,
    query_id: str,
    pipeline: SearchV2Pipeline,
    resolver: PerClueEnglishResolver,
    visual_runner: VisualRunner,
    ocr_runner: OcrRunner,
    raw_baseline_invocation_count: int = 1,
) -> SearchV2RuntimeResult:
    """Execute only validated Phase 2A supplemental work, with atomic visual output."""

    usage = _Usage(raw_baseline_invocation_count=raw_baseline_invocation_count)
    if raw_baseline_invocation_count != 1:
        raise SearchV2RuntimeError("legacy raw baseline must be invoked exactly once")
    try:
        validate_execution_plan_envelope_v1(
            pipeline.execution_plan,
            source_plan=pipeline.source_plan,
            capability_intents=pipeline.capability_intents,
            budget_profile=pipeline.budget_profile,
        )
    except ExecutionPlanValidationError:
        return _empty_result(
            status=STATUS_REFUSED,
            pipeline=pipeline,
            resolver=resolver,
            usage=usage,
            stop_reasons=(PLAN_VALIDATION_FAILURE,),
        )

    plan = pipeline.execution_plan
    if plan.status in {RAW_ONLY, REFUSED}:
        return _empty_result(
            status=STATUS_RAW_ONLY if plan.status == RAW_ONLY else STATUS_REFUSED,
            pipeline=pipeline,
            resolver=resolver,
            usage=usage,
            stop_reasons=plan.stop_reasons,
        )

    started = time.monotonic()
    deadline_monotonic = started + (pipeline.budget_profile.total_deadline_ms / 1000.0)
    source_clues = _clues(pipeline.source_plan)
    resolved: dict[str, ResolvedEnglishBinding] = {}
    optional_omitted: set[str] = set()
    stop_reasons: list[str] = list(plan.stop_reasons)

    # Resolve every required visual clue before the first supplemental call.
    # This is what makes a required binding failure a true zero-call envelope.
    for clue_plan in plan.clue_plans:
        visual = _visual_items(clue_plan.execution_work_items)
        if not visual:
            continue
        clue = source_clues[clue_plan.clue_id]
        try:
            resolved[clue.clue_id] = resolver.resolve(
                source_plan_digest=pipeline.source_plan.canonical_digest,
                clue_id=clue.clue_id,
                clue_excerpt_sha256=clue.excerpt_sha256,
                clue_text_vi=clue.clue_text,
                deadline_monotonic=deadline_monotonic,
            )
        except PerClueEnglishBindingUnresolved:
            if clue_plan.required:
                return _empty_result(
                    status=STATUS_AUTHORITY_FAILURE,
                    pipeline=pipeline,
                    resolver=resolver,
                    usage=usage,
                    stop_reasons=(*stop_reasons, AUTHORITY_BINDING_FAILURE),
                )
            optional_omitted.add(clue.clue_id)
            stop_reasons.extend((AUTHORITY_BINDING_FAILURE, OPTIONAL_VISUAL_ATOMIC_OMISSION))

    raw_candidates: list[dict[str, Any]] = []
    evidence: list[dict[str, Any]] = []
    required_runtime_failure = False
    optional_runtime_failure = bool(optional_omitted)

    def before_call() -> bool:
        elapsed_ms = (time.monotonic() - started) * 1000.0
        return elapsed_ms < pipeline.budget_profile.total_deadline_ms

    def remaining_deadline_ms() -> float:
        elapsed_ms = (time.monotonic() - started) * 1000.0
        return pipeline.budget_profile.total_deadline_ms - elapsed_ms

    def account_attempt(channel_id: str) -> None:
        usage.supplemental_retrieval_call_count += 1
        usage.per_channel_calls[channel_id] += 1

    def invoke_accounted(
        runner: VisualRunner | OcrRunner,
        request: SearchV2ChannelRequest,
    ) -> SearchV2ChannelResult:
        try:
            return _invoke_channel(
                runner,
                request,
                remaining_deadline_ms=remaining_deadline_ms(),
            )
        finally:
            if request.native_call_started:
                account_attempt(request.channel_id)

    def account_result(result: SearchV2ChannelResult) -> None:
        usage.returned_rows += result.returned_row_count
        if (
            usage.supplemental_retrieval_call_count
            > pipeline.execution_plan.usage_upper_bounds.planned_retrieval_calls
            or usage.returned_rows
            > pipeline.execution_plan.usage_upper_bounds.returned_row_upper_bound
        ):
            raise SearchV2RuntimeError(ACTUAL_USAGE_CAP_EXCEEDED)

    for clue_plan in plan.clue_plans:
        if required_runtime_failure:
            break
        visual = _visual_items(clue_plan.execution_work_items)
        if not visual or clue_plan.clue_id in optional_omitted:
            continue
        if tuple(item.channel_id for item in visual) != VISUAL_ARM_ORDER:
            return _empty_result(
                status=STATUS_REFUSED,
                pipeline=pipeline,
                resolver=resolver,
                usage=usage,
                stop_reasons=(*stop_reasons, PLAN_VALIDATION_FAILURE),
            )
        clue = source_clues[clue_plan.clue_id]
        binding = resolved[clue.clue_id]
        staged_candidates: list[dict[str, Any]] = []
        staged_evidence: list[dict[str, Any]] = []
        visual_failed = False
        for item in visual:
            if not before_call():
                usage.timeouts += 1
                usage.unavailable_channels[item.channel_id] += 1
                stop_reasons.extend((TOTAL_DEADLINE_EXCEEDED, CHANNEL_TIMEOUT))
                visual_failed = True
                break
            request = SearchV2ChannelRequest(
                query_id=query_id,
                source_plan_digest=pipeline.source_plan.canonical_digest,
                execution_plan_digest=plan.canonical_digest,
                clue_id=clue.clue_id,
                clue_excerpt_sha256=clue.excerpt_sha256,
                capability="visual",
                channel_id=item.channel_id,
                query_vi=clue.clue_text,
                query_en=binding.query_en if item.channel_id in {"arm1", "arm2"} else "",
                query_en_sha256=(
                    binding.query_en_sha256 if item.channel_id in {"arm1", "arm2"} else None
                ),
                binding_provenance=(
                    binding.provenance if item.channel_id in {"arm1", "arm2"} else ORIGINAL_VI
                ),
                top_k=int(item.top_k or 0),
                timeout_ms=int(item.timeout_ms or 0),
            )
            try:
                result = invoke_accounted(visual_runner, request)
                result.validate(request)
                account_result(result)
            except SearchV2NativeCapacityExhausted:
                usage.unavailable_channels[item.channel_id] += 1
                stop_reasons.append(NATIVE_CAPACITY_EXHAUSTED)
                visual_failed = True
                break
            except SearchV2ChannelTimeout:
                usage.timeouts += 1
                usage.unavailable_channels[item.channel_id] += 1
                stop_reasons.append(CHANNEL_TIMEOUT)
                visual_failed = True
                break
            except SearchV2RuntimeError:
                usage.unavailable_channels[item.channel_id] += 1
                stop_reasons.append(ACTUAL_USAGE_CAP_EXCEEDED)
                visual_failed = True
                break
            except Exception:
                usage.unavailable_channels[item.channel_id] += 1
                stop_reasons.append(CHANNEL_FAILURE)
                visual_failed = True
                break
            candidates, records = _candidate_evidence(
                query_id=query_id,
                pipeline=pipeline,
                clue=clue,
                request=request,
                rows=result.rows,
                evidence_start=len(evidence) + len(staged_evidence) + 1,
            )
            staged_candidates.extend(candidates)
            staged_evidence.extend(records)
        if visual_failed:
            if clue_plan.required:
                required_runtime_failure = True
                stop_reasons.append(REQUIRED_VISUAL_RUNTIME_FAILURE)
            else:
                optional_runtime_failure = True
                stop_reasons.append(OPTIONAL_VISUAL_ATOMIC_OMISSION)
            continue
        raw_candidates.extend(staged_candidates)
        evidence.extend(staged_evidence)

    if required_runtime_failure:
        return _empty_result(
            status=STATUS_RAW_ONLY,
            pipeline=pipeline,
            resolver=resolver,
            usage=usage,
            stop_reasons=stop_reasons,
        )

    for clue_plan in plan.clue_plans:
        for unavailable in clue_plan.execution_work_items:
            if unavailable.channel_id == "asr" and unavailable.state == REQUESTED_UNAVAILABLE:
                usage.unavailable_channels["asr"] += 1
                stop_reasons.append(ASR_REQUESTED_UNAVAILABLE)
        item = _authorized_ocr(clue_plan.execution_work_items)
        if item is None:
            continue
        clue = source_clues[clue_plan.clue_id]
        if not before_call():
            usage.timeouts += 1
            usage.unavailable_channels["ocr_b"] += 1
            if item.required:
                required_runtime_failure = True
            else:
                optional_runtime_failure = True
            stop_reasons.extend((TOTAL_DEADLINE_EXCEEDED, CHANNEL_TIMEOUT))
            break
        request = SearchV2ChannelRequest(
            query_id=query_id,
            source_plan_digest=pipeline.source_plan.canonical_digest,
            execution_plan_digest=plan.canonical_digest,
            clue_id=clue.clue_id,
            clue_excerpt_sha256=clue.excerpt_sha256,
            capability="ocr",
            channel_id="ocr_b",
            query_vi=clue.clue_text,
            query_en="",
            query_en_sha256=None,
            binding_provenance=ORIGINAL_VI_OCR,
            top_k=int(item.top_k or 0),
            timeout_ms=int(item.timeout_ms or 0),
        )
        try:
            result = invoke_accounted(ocr_runner, request)
            result.validate(request)
            account_result(result)
        except SearchV2NativeCapacityExhausted:
            usage.unavailable_channels["ocr_b"] += 1
            if item.required:
                required_runtime_failure = True
            else:
                optional_runtime_failure = True
            stop_reasons.append(NATIVE_CAPACITY_EXHAUSTED)
            if item.required:
                break
            continue
        except SearchV2ChannelUnavailable:
            usage.unavailable_channels["ocr_b"] += 1
            if item.required:
                required_runtime_failure = True
            else:
                optional_runtime_failure = True
            stop_reasons.append(OCR_INDEX_UNAVAILABLE)
            if item.required:
                break
            continue
        except SearchV2ChannelTimeout:
            usage.timeouts += 1
            usage.unavailable_channels["ocr_b"] += 1
            if item.required:
                required_runtime_failure = True
            else:
                optional_runtime_failure = True
            stop_reasons.append(CHANNEL_TIMEOUT)
            if item.required:
                break
            continue
        except SearchV2RuntimeError:
            usage.unavailable_channels["ocr_b"] += 1
            if item.required:
                required_runtime_failure = True
            else:
                optional_runtime_failure = True
            stop_reasons.append(ACTUAL_USAGE_CAP_EXCEEDED)
            if item.required:
                break
            continue
        except Exception:
            usage.unavailable_channels["ocr_b"] += 1
            if item.required:
                required_runtime_failure = True
            else:
                optional_runtime_failure = True
            stop_reasons.append(CHANNEL_FAILURE)
            if item.required:
                break
            continue
        candidates, records = _candidate_evidence(
            query_id=query_id,
            pipeline=pipeline,
            clue=clue,
            request=request,
            rows=result.rows,
            evidence_start=len(evidence) + 1,
        )
        raw_candidates.extend(candidates)
        evidence.extend(records)

    if required_runtime_failure:
        return _empty_result(
            status=STATUS_RAW_ONLY,
            pipeline=pipeline,
            resolver=resolver,
            usage=usage,
            stop_reasons=stop_reasons,
        )

    candidates = _union_candidates(raw_candidates, evidence)
    usage.unique_candidates = len(candidates)
    usage.evidence_records = len(evidence)
    if (
        usage.unique_candidates > pipeline.budget_profile.max_unique_candidates
        or usage.evidence_records > pipeline.budget_profile.max_evidence_records
    ):
        return _empty_result(
            status=STATUS_RAW_ONLY,
            pipeline=pipeline,
            resolver=resolver,
            usage=usage,
            stop_reasons=(*stop_reasons, ACTUAL_USAGE_CAP_EXCEEDED),
        )
    usage.evidence_bytes = len(
        canonical_json_bytes({"candidates": list(candidates), "evidence": evidence})
    )
    if usage.evidence_bytes > pipeline.budget_profile.max_evidence_bytes:
        return _empty_result(
            status=STATUS_RAW_ONLY,
            pipeline=pipeline,
            resolver=resolver,
            usage=usage,
            stop_reasons=(*stop_reasons, EVIDENCE_BYTES_CAP_EXCEEDED),
        )

    authority = resolver.authority
    status = (
        STATUS_PARTIAL if (plan.status == PARTIAL or optional_runtime_failure) else STATUS_COMPLETE
    )
    return SearchV2RuntimeResult(
        status=status,
        source_plan_digest=pipeline.source_plan.canonical_digest,
        execution_plan_digest=plan.canonical_digest,
        budget_profile_id=pipeline.budget_profile.profile_id,
        budget_profile_digest=pipeline.budget_profile.canonical_digest,
        authority_fixture_sha256=authority.fixture_sha256,
        authority_manifest_sha256=authority.manifest_sha256,
        authority_manifest_digest=authority.manifest_canonical_digest,
        authority_freeze_digest=authority.freeze_canonical_digest,
        usage=usage.to_record(),
        stop_reasons=tuple(dict.fromkeys(stop_reasons)),
        candidates=candidates,
        evidence=tuple(evidence),
    )
