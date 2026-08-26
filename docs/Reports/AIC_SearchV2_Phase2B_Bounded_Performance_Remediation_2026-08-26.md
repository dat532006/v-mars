# AIC Search V2 — Phase 2B Bounded Performance Remediation (2026-08-26)

> Narrow, authorized remediation of the two findings the Phase 2B promotion rerun
> produced. It implements exactly two fixes — persistent native worker slots and
> request-local exact embedding reuse — and it does **not** claim a promotion pass.
> The ON P95 latency finding remains open and requires a separate architecture
> decision.

## 1. Exact base, worktree and lineage

```text
PERFORMANCE_REMEDIATION_BASE_SHA=da0e7f1b94dbb624a1aaa4a6e7dcea1a64f9c09c
WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase2b-performance-remediation
BRANCH=codex/search-v2-phase2b-performance-remediation
HEAD_AT_START=da0e7f1b94dbb624a1aaa4a6e7dcea1a64f9c09c
HEAD_AT_START_EXACT=true
LINEAGE_VALID=true
NO_UNEXPECTED_TRACKED_PRODUCTION_CHANGES=true
```

`git status` was clean at session start: no modified tracked files, no staged
changes, no untracked non-`__pycache__` paths. The earlier profiling session used
external `%TEMP%` artifacts only and left no tracked production change behind. No
reset, rebase, clean or stash was performed at any point.

## 2. Accepted profiling evidence

Taken as given for this session; not re-measured.

| Path | P50 (ms) | P95 (ms) | Peak RSS (MiB) |
|---|---:|---:|---:|
| OFF | 1083.686 | 1637.6527 | 4663.89453125 |
| ON | 2630.5869 | 4240.8833 | 5768.640625 |

```text
P95_LATENCY_CEILING_MS=2812
PEAK_RSS_CEILING_MIB=4891
SEMANTIC_PROMOTION=PASS;25 queries;41 clues
PHASE1B_MISMATCH_COUNT=0
PHASE1C_MISMATCH_COUNT=0
PHASE2A_FROZEN_PLAN_MISMATCH_COUNT=0
```

## 3. Proven RSS root cause

Every native call built a fresh `ThreadPoolExecutor(max_workers=1)`. Its brand-new
Python worker thread became a *new* OpenMP master the first time SigLIP2/PyTorch CPU
inference entered a parallel region, and Intel OpenMP created a persistent worker
team for that master. The executor was then shut down, the master exited — and the
team stayed resident. The next call repeated the whole thing.

```text
MEASURED_PERSISTENT_THREADS_PER_CALL=~12.927
TORCH_NUM_THREADS_MINUS_ONE=13
ISOLATED_RSS_SLOPE_MIB_PER_CALL=~1.8427
OFFICIAL_ON_RSS_SLOPE_MIB_PER_CALL=~1.8125
SLOPE_AGREEMENT=within ~1.7%
RSS_ROOT_CAUSE_CONFIDENCE=HIGH
```

This session independently confirms the arithmetic on this machine:
`torch.get_num_threads() == 14`, so `torch_num_threads - 1 == 13` matches the
measured ~12.927 threads per call. The OFF path never constructs those per-call
executors and is approximately flat.

Executor *construction* cost is not the latency problem: 492 constructions totalled
~28.8 ms, and the SigLIP executor-vs-direct mean difference was ~3.31 ms/call. Fix A
is therefore a correctness and resource-lifecycle fix, not a P95 fix.

## 4. Proven latency structure

Per official workload pass:

| Work | Count |
|---|---:|
| legacy-route so400m encodes | 73 |
| SearchV2 sidecar so400m encodes | 93 |
| — of which exact same-request duplicates of legacy work | 22 |
| sidecar CLIP encodes | 41 |
| — of which exact same-request duplicates | 3 |

The rest is genuine incremental clue work. Batching was measured insufficient
(~1.41x achieved against ~4.51x required); a process-wide cache is
repeat-benchmark-sensitive; parallel arms change concurrency/fairness semantics.
None of those are implemented here.

## 5. Authorized scope

```text
AUTHORIZED_FIX_SET=PERSISTENT_WORKERS;REQUEST_LOCAL_EXACT_EMBEDDING_REUSE
BATCH_ENCODING_IMPLEMENTED=false
PROCESS_WIDE_EMBEDDING_CACHE_IMPLEMENTED=false
CROSS_REQUEST_EMBEDDING_REUSE=false
INTRA_CLUE_PARALLEL_ARMS_IMPLEMENTED=false
K_SEMANTICS_CHANGED=false
MODELS_CHANGED=false
TOP_K_CHANGED=false
PHASE1B_1C_2A_CHANGED=false
SOURCE_IDENTITY_CHANGED=false
PHASE0B_CEILINGS_CHANGED=false
SEARCH_V2_DEFAULT_ENABLED=false
PHASE3_FUSION_IMPLEMENTED=false
```

Production files changed:

```text
PRODUCTION_FILES_CHANGED=backend/aic/search_v2/runtime.py;backend/aic/service.py;backend/aic/request_embeddings.py
```

## 6. Fix A — persistent worker/slot design

`backend/aic/search_v2/runtime.py` now owns three small classes plus one module
singleton:

* `_NativeTaskHandle` — one admitted native call, its release-once capacity owner,
  and its exactly-once result. `result()` is the only path a value takes back to the
  caller.
* `_NativeWorkerSlot` — one persistent thread bound to one native execution slot.
  It holds at most one task, and only ever receives a task while checked out of the
  pool's idle set.
* `_PersistentNativeWorkerPool` — a fixed set of slots with non-blocking
  `checkout()` / `checkin()` and a lazy, all-or-nothing `ensure_started()`.

```text
NATIVE_WORKER_DESIGN=FOUR_PERSISTENT_WORKER_SLOTS;NON_BLOCKING_CHECKOUT;NO_QUEUE
PERSISTENT_NATIVE_WORKER_COUNT=4
NATIVE_WORKER_POOL_INSTANCE_COUNT=1
DUPLICATE_POOL_CREATION_POSSIBLE=false
PHASE2B_NATIVE_MAX_IN_FLIGHT=4
MAX_WAITING_NATIVE_TASKS=0
```

`ThreadPoolExecutor(max_workers=4)` was deliberately **not** used: its internal work
queue can hold tasks behind a running one, which cannot prove
`MAX_WAITING_NATIVE_TASKS=0`. The slot design can.

The pool is one module-level object. Nothing else in the runtime constructs one, and
re-importing the module returns the same instance (asserted in
`test_production_pool_is_a_single_four_worker_module_singleton`), so a second
four-worker set for the same runtime authority is not reachable without a module
reload. Repeated `AicSearchService()` construction builds no pool at all — the pool
starts lazily, on the first native call.

### State machine, per admitted call

```text
release-lease setup (release-once owner)
  -> pool.ensure_started()          [pre-admission; a setup failure takes no permit]
  -> task handle construction
  -> admission.try_acquire()        [non-blocking; false => zero native submission]
  -> pool.checkout()                [must find an idle slot; None is a fail-closed defect]
  -> slot.hand_off(task)            [refuses a second task]
  -> worker runs the native call
  -> pool.checkin(slot)             [slot reusable FIRST]
  -> release_capacity_once()        [permit visible SECOND]
  -> publish result
  -> caller commits, or has already abandoned
```

The `checkin`-before-`release` ordering is the invariant that removes the race §8
names. Because the pool has exactly as many slots as the semaphore has permits, and
a slot always re-enters the idle set before its permit does, the number of idle
slots is always at least the number of available permits — so a successful
`try_acquire()` always has a real idle worker behind it. That ordering is asserted
directly in `test_slot_returns_to_the_idle_set_before_its_capacity_permit`, which
instruments both operations and requires the exact sequence
`["SLOT_RETURNED", "CAPACITY_RELEASED"] * 6`.

If the invariant were ever violated, `checkout()` returns `None` and the call fails
closed with `SearchV2NativeWorkerDefect` after releasing its permit — no native work
is submitted, and no capacity leaks. It is never silently mis-executed.

### Zero-wait proof

There is no queue, mailbox or condition that can accumulate native work:

* a task is assigned only to a slot the caller has exclusively checked out;
* `_NativeWorkerSlot.hand_off` raises if `_task` is already set, so a slot can never
  hold two tasks;
* a slot is only returned to the idle set after its task's native call has finished,
  so the next checkout of that slot cannot be queued behind running work.

`_wake` is an `Event` used purely as an immediate hand-off signal for a worker that
is, by construction, not running anything. The observable
`pool.waiting_native_tasks` counts slots that hold an unstarted task *while already
executing one*; `test_no_task_ever_waits_behind_a_running_native_task` samples it
continuously while all four slots are occupied and six further calls are refused,
and asserts the observed set is exactly `{0}`.

```text
CAPACITY_EXHAUSTION_SUBMITS_NATIVE_CALL=false
```

Refusal is also proven non-blocking: with all four slots occupied, K+1 and K+3 calls
raise `SearchV2NativeCapacityExhausted` in under 0.5 s total and run zero native
work.

### Timeout, late completion and exactly-once ownership

```text
CALLER_TIMEOUT_RELEASES_CAPACITY_EARLY=false
CAPACITY_RELEASED_ONLY_AFTER_NATIVE_COMPLETION=true
LATE_RESULT_COMMIT_COUNT=0
CAPACITY_LEAK_OBSERVED=false
DOUBLE_RELEASE_OBSERVED=false
CROSS_REQUEST_NATIVE_STATE_CONTAMINATION=false
NATIVE_RETRY_COUNT=0
```

The worker, not the caller, releases capacity, so a caller timeout leaves both the
permit and the slot held until the native call actually ends. Late completion is
permitted and observed; late *commit* is impossible, because `result()` marks the
handle abandoned and raises, and a value only ever reaches a caller through
`result()`. `test_late_completion_never_commits_a_result` captures the handle,
times the caller out, then waits for the native call to publish and asserts
`completed is True` and `committed is False`.

Per-path lifecycle counters were reconciled for native success, native exception,
caller timeout, capacity exhaustion, hand-off failure, worker slot-return failure,
pool initialization failure and late completion. In every path
`CAPACITY_ACQUIRE_COUNT == CAPACITY_RELEASE_COUNT`,
`SLOT_CHECKOUT_COUNT == SLOT_RETURN_COUNT`, and `RESULT_COMMIT_COUNT` counts only
results the caller actually received.

### Initialization

`ensure_started()` is lazy and idempotent under a lock. A failure part-way through
construction stops and joins the workers already started, leaves `started` false,
and re-raises — so a half-built pool is never observable and a later call retries
from clean state. Because it runs strictly *before* `admission.try_acquire()`, no
setup failure can consume capacity: the pool-init failure test asserts
`acquire_attempt_count == 0` across twelve consecutive failures.

`shutdown(timeout)` stops and joins every worker for clean process/test teardown.

### An internal defect is not a usage-cap violation

`SearchV2NativeWorkerDefect` derives from `RuntimeError`, deliberately **not** from
`SearchV2RuntimeError`. The executor's stop-reason mapping reads `SearchV2RuntimeError`
as a Phase 2A usage-cap violation; a worker/slot invariant failure must not be
reported as one. It lands on the ordinary `CHANNEL_FAILURE` path — exactly where a
per-call executor construction failure used to land in the previous design.

## 7. Fix A — thread/RSS component probe

Bounded probe through the new persistent-worker path, using the exact locked so400m
snapshot `google/siglip2-so400m-patch14-384` revision
`e8e487298228002f3d8a82e0cd5c8ea9c567f57f`. The dangerous 492-fresh-thread explosion
was **not** rerun. Warm-up is four concurrent calls — exactly enough to build all
four persistent OpenMP teams — followed by N further logical calls.

| Metric | 41 calls | 82 calls |
|---|---:|---:|
| `INITIAL_THREADS` | 24 | 24 |
| threads after tower load | 73 | 73 |
| `POST_WARMUP_THREADS` | 129 | 129 |
| `FINAL_THREADS` | 126 | 125 |
| `THREAD_GROWTH_AFTER_WARMUP` | −3 | −4 |
| `INITIAL_RSS_MIB` | 206.12890625 | 206.078125 |
| `POST_WARMUP_RSS_MIB` | 2307.91015625 | 2307.42578125 |
| `FINAL_RSS_MIB` | 2308.06640625 | 2308.62109375 |
| `RSS_GROWTH_AFTER_WARMUP_MIB` | 0.15625 | 1.1953125 |
| per-call thread slope | −0.0732 | −0.0488 |
| per-call RSS slope (MiB) | 0.00381 | 0.01458 |

The warm-up delta is exactly what the root cause predicts: 73 → 129 is four worker
threads plus four 13-thread OpenMP teams (`73 + 4 + 4*13 = 129`). After that, 41 and
82 further calls add **no** team and no measurable RSS.

```text
PROBE_LOGICAL_CALL_COUNT=41;82
PERSISTENT_MASTER_WORKER_COUNT=4
LIVE_THREAD_COUNT_STABILIZES=true
NO_PER_CALL_THREAD_SLOPE=true
NO_PER_CALL_RSS_SLOPE=true
THREAD_GROWTH_IS_BOUNDED=true
RSS_GROWTH_IS_BOUNDED=true
NO_LINEAR_THREAD_LEAK=true
NO_LINEAR_RSS_LEAK=true
```

Against the measured pre-remediation slope of ~1.8427 MiB/call, the post-remediation
slope is 0.0038–0.0146 MiB/call: two orders of magnitude lower, and consistent with
ordinary allocator noise rather than a per-call leak.

This is a **component** probe. It is not, and is not offered as, an official RSS
gate pass.

## 8. Fix B — request-local exact embedding reuse

New module `backend/aic/request_embeddings.py`. One seam changes: `run_query` asks
the request-local cache for the vector instead of calling `encode_chunked_query`
directly. Everything after the encode — `retrieve_candidates`, the OCR union,
`fill_slots_dense` — is the same code on the same inputs.

```text
REQUEST_LOCAL_CACHE_SCOPE=ONE_ROUTE_REQUEST_ONLY
CROSS_REQUEST_EMBEDDING_REUSE=false
PROCESS_WIDE_EMBEDDING_CACHE_IMPLEMENTED=false
```

### Exact key

```text
key = (id(encoder), encoder_identity(encoder), chunking_mode, exact_decoded_text)

encoder_identity = (
    encoder class (module + qualname),
    embed_space,
    model_name,
    pretrained tag,
    device,
    max_content_tokens,
    handles_vietnamese,
)
```

`id(encoder)` pins the exact loaded instance, and the cache holds a strong reference
to that instance alongside the vector so the identity can never be recycled beneath
it. The identity tuple states which tower, tokenizer budget and embedding space that
instance is. The chunking mode determines chunk boundaries. The exact decoded text is
carried **verbatim**, not as a digest, so two different inputs cannot share a key at
all (a SHA-256 helper exists for diagnostics only).

Model revision/snapshot identity is not in the tuple because it cannot vary inside
one request: a live encoder holds one loaded set of weights, and the cache never
outlives the request that observed it.

Excluded by construction: fuzzy text match, normalized-text equality, semantic
similarity, cross-language equivalence, query-id guessing.

Verified misses: one-character difference, trailing-space difference, different
chunking mode, different tower/embedding space, a second instance of the same tower
class, and a new request.

### Immutability and failure semantics

Stored vectors are frozen master copies (`writeable=False`); every reuse hands back
a fresh writable copy, so a reused vector is indistinguishable from a fresh encode
and two logical retrievals can never alias one array. Chunked `max` mode stores the
full per-chunk tuple and reuses every chunk.

A failed encode never populates the cache — the store happens only after the encode
returns a value. Only recognized `ndarray` / list-of-`ndarray` results are stored;
anything else is passed through and not cached.

### Legacy → sidecar reuse

The measured opportunity is the sidecar repeating an encoder input the legacy route
already produced in the same request. The cache is created in
`AicSearchService.search()` when Search V2 is enabled, filled by the legacy arms,
and handed to `search_v2_sidecar`, which passes it to `_search_v2_visual_channel`
and so into `run_arm`/`run_query`. A direct `search_v2_sidecar` caller that supplies
none gets a cache scoped to that single sidecar call.

No model work is hoisted: reuse is passive and happens on the ordinary encode path
*inside* the normal channel invocation, so nothing moves outside native admission
and the K=4 timeout contract is untouched. `run_query_from_vector` was audited and
deliberately not used — caching at the `encode_chunked_query` seam keeps the entire
retrieval path byte-identical rather than substituting a second, subtly different
pipeline (that seam omits the OCR union and derives `query_text` differently).

### Logical vs physical accounting

```text
LOGICAL_RETRIEVAL_CALL_COUNT_UNCHANGED=true
QUERY_IDENTITY_DEDUPLICATED=false
Q8_Q14_QUERY_IDENTITIES_DISTINCT=true
```

A cache hit still runs the full logical channel invocation: admission, native-call
lifecycle, per-channel status, usage accounting, its own vector search, its own
top-K construction and its own candidate/evidence provenance. Only the encoder
forward pass is skipped. Phase 2A `call_count` is logical, not physical, and is not
decremented.

Diagnostics are kept strictly separate on the cache object and are **not** added to
the public response contract: `request_local_embedding_cache_hit_count`,
`request_local_embedding_cache_miss_count`, `physical_encoder_forward_count`, and
per-embedding-space breakdowns.

On the deterministic `query-p1-1-kis` fixture (one clue; three authorized visual
arms; one CLIP tower and one so400m tower), with the legacy English equal to the
frozen per-clue binding:

```text
LOGICAL_ENCODE_CALLS_PER_REQUEST=6      (3 legacy arms + 3 supplemental channels)
SO400M_CACHE_HITS=2
CLIP_CACHE_HITS=1
SO400M_PHYSICAL_FORWARD_REDUCTION=4 -> 2
CLIP_PHYSICAL_FORWARD_REDUCTION=2 -> 1
SUPPLEMENTAL_RETRIEVAL_CALL_COUNT=3     (unchanged)
VECTOR_SEARCHES_PER_REQUEST=6           (unchanged)
```

The same run with a pass-through cache substituted as a control produced an
identical sidecar record — same status, same `usage`, same candidates, same evidence
— and an identical fused legacy result, with strictly more physical encodes.

The locked-corpus counts (22 so400m and 3 CLIP exact duplicates per official pass)
are **not** hardcoded anywhere and were not re-measured; the locked runtime data is
unavailable (§13).

### q8 / q14

`query-p1-8-kis` and `query-p1-14-kis` carry identical source text. Two separate
requests were run: the second paid its own physical encodes (no cross-request
reuse), the two source-plan digests differ because the plan is bound to the query
identity, evidence provenance stays confined to its own query id, and identical
amounts of logical work were counted independently for each. `evidence_bytes`
differs between them precisely because every record carries its own distinct query
identity.

## 9. Search V2 OFF path

```text
OFF_PATH_REGRESSION=PASS
SEARCH_V2_OFF_PATH_EXECUTION=false
LEGACY_RANKING_CHANGED=false
```

With Search V2 disabled, `search()` constructs no cache at all — `embedding_cache`
is `None` and `run_query` calls `encode_chunked_query` exactly as before. A counting
subclass installed over `RequestEmbeddingCache` observed **zero** constructions
across an absent-flag request and an explicit `enable_search_v2=False` request, and
both produced identical fused results. The persistent worker pool likewise starts
lazily and is never touched by the OFF path.

## 10. Semantic invariants

The exact locked runtime corpora are unavailable (§13), so the 25-query semantic
self-replay was **not** run and is not fabricated.

The invariants that do not need a corpus were recomputed directly from the frozen
authorities at the post-remediation HEAD — Phase 1A→1B→1C→2A plan construction plus
per-clue English resolution over all 25 current-year queries:

```text
CURRENT_YEAR_QUERY_COUNT=25
CURRENT_YEAR_CLUE_COUNT=41
SOURCE_TEXT_ROUNDTRIP=25/25
PHASE1B_SOURCE_PLAN_DIGEST_MISMATCH_COUNT=0
CURRENT_YEAR_ENGLISH_BINDINGS=41/41 exact frozen hits
  EXACT_HUMAN_OVERRIDE=22
  HUMAN_APPROVED_MODEL_CANDIDATE=19
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
RUNTIME_FALLBACK_COUNT=0
Q16_CLUE_COUNT=3
Q16_PLAN_STATUS=complete
```

These match the accepted promotion evidence exactly, which is the strongest available
statement that A+B changed no semantics: the plans, digests, clue decomposition and
frozen English bindings are bit-for-bit what the passing promotion run produced.

The remaining invariants — runtime `complete` status, q16 `n_events`, the visual
input contract, q17/q12 OCR call accounting, ASR zero-call, candidate/evidence
contracts, one-to-many evidence, false-complete count, native usage accounting and
ON/OFF production-order equivalence — are exercised deterministically by the Phase 2B
targeted matrix and the full backend suite (both pass with zero regressions), but
their *real-corpus* replay could not run. They are reported below as
`DETERMINISTIC_REGRESSION_PASS`, not as a real replay.

```text
SEMANTIC_SELF_REPLAY=NOT_RUN_LOCKED_DATA_UNAVAILABLE
DETERMINISTIC_SEMANTIC_REGRESSION=PASS
```

## 11. Tests

New focused coverage:

* `tests/test_aic_search_v2_persistent_workers.py` — 19 tests: pool singleton and
  identity, lazy single start, thread reuse across calls, repeated service
  construction, partial-init unwind, shutdown, four simultaneous calls, K+1/K+3
  immediate refusal with zero native start, continuous zero-waiting observation,
  a busy slot refusing a second task, multi-wave slot reuse, slot-before-capacity
  ordering, caller timeout holding capacity and slot, late completion never
  committing, native exception returning both exactly once, full lifecycle counter
  reconciliation, 41- and 82-call thread-growth bounds, and cross-request isolation.
* `tests/test_aic_request_embeddings.py` — 17 tests: exact-input reuse, one-character
  and chunk-boundary and tower/space misses, key composition, request-boundary
  emptiness, failed encode never caching, writable-copy independence, chunked-max
  reuse, diagnostics separation, retrieval equivalence against a freshly encoded
  vector on a deterministic fixture, the OFF path constructing no cache, logical
  work unchanged against a pass-through control, a hit still running admission /
  accounting / its own vector search, per-sidecar-call cache scoping, and q8/q14
  identity separation.

Historical P1-001 regression coverage in `tests/test_aic_search_v2_runtime.py` was
**adapted, not weakened**. Every capacity-ownership, zero-wait, timeout-ownership and
release-once assertion is preserved; only the injected failure seam moved, because
the per-call executor those tests reached through no longer exists:

| Historical test | Adapted to | Assertion strength |
|---|---|---|
| executor constructor failure | pool initialization failure (now pre-admission) | stronger: `acquire_attempt_count == 0`, no permit taken at all |
| executor constructor failure (post-acquire arm) | missing idle slot fails closed | equal: 12 consecutive failures, release exactly once each, then recovery |
| executor submit failure | worker hand-off failure | equal, plus the borrowed slot is proven returned |
| executor shutdown cleanup failure | slot-return failure | stronger: also asserts the worker thread survives |
| lease-setup ordering | lease setup → pool start → admission → checkout | stronger: asserts *nothing* the lifecycle owns is constructed after a permit is taken |
| K+3 thread-name upper bound | pool-scoped exact counts | stronger: `worker_count == live_thread_count == busy_count == limit`, `idle_count == 0`, `waiting_native_tasks == 0` |

Each test now runs against its own persistent pool so a still-finishing native call
from one test cannot shrink the idle set another test's capacity was granted against.

```text
PHASE2B_TARGETED_MATRIX=PASS;602 passed
FULL_BACKEND_TESTS=PASS
BACKEND_TEST_COUNT=1797 passed;7 skipped;407 subtests passed;1 warning
BACKEND_WARNING=pipelines/run_asr.py: faster-whisper is not installed
BACKEND_BASELINE=1760 passed;7 skipped;407 subtests passed
NEW_TEST_DELTA=+37 (19 persistent-worker + 17 request-local reuse + 1 adapted-runtime addition)
LINT=PASS;All checks passed
FORMAT_CHECK=PASS;270 files already formatted
DIFF_CHECK=PASS
TEST_WEAKENING=none
```

The Phase 2B targeted matrix was run as an explicitly enumerated file set so it is
reproducible: the seven `test_aic_search_v2_*` modules, the two new modules,
`test_aic_service_api.py`, the six `test_aic_ocr_*` modules,
`test_ocr.py`, `test_ocr_retrieval.py` and `test_aic_regression_invariants.py`.

## 12. Frozen authority integrity

Recomputed from `git cat-file blob` output bytes at session start and after all
commits.

| Authority | Git blob | Bytes | Exact-byte SHA-256 | Result |
|---|---|---:|---|---|
| Phase 1B | `9f5ad66aba4af30fcbdee8604ba99d9a877fbd39` | 72930 | `bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11` | MATCH |
| Phase 1C | `3cdb9f9585ca328d94c7828eb77856252daa89f4` | 102528 | `e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4` | MATCH |
| Phase 2A | `c655c8bba771fe66d0b85ba201af9486353b15b6` | 68491 | `33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26` | MATCH |
| Phase 0B | `b733127b8658f16cc9ab9b4014d5cb537ddab45c` | 27282 | `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0` | MATCH |
| q16 amendment | `f2b3dd1d17e991dd7b971ad4535692b8c01def4f` | 1384 | `eb3b328e39bab4fa84a301e20dd4a99721044c06aafa4f9c0f221da65faa386a` | MATCH |
| Per-Clue English lock | `73a4ce6ec2fe3bb10e98b6b6b94f23b598898d8e` | 8278 | `f7ab35be3758465d7eec2561d3c9f92f234f2cd7ebdc607dbf5db08038a8eefa` | MATCH |
| Per-Clue English freeze | `e83671d25453f68c0b6f882fc15cf777a72bf731` | 4824 | `43db27da19e7b928fcdf266bc8beaba1c947288565c033c44761804a152ba963` | MATCH |
| Human-reviewed fixture | `be13ae1f8005c32dfa70c49a6b73dbe346e1c8d2` | 289674 | `a97708c0545295a0677fb9fde30f709d995e28c48c1dfc551e4508d97fa0c3b2` | MATCH |
| Human-reviewed manifest | `1772d2d504d6f038b83cec984e685f3ec76cc502` | 24843 | `b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908` | MATCH |

```text
ALL_FROZEN_AUTHORITIES_UNCHANGED=true
GITATTRIBUTES_CHANGED=false
KNOWN_EOL_P2_STATUS=SEPARATE_UNCHANGED
```

## 13. Locked data availability

The three locked runtime targets remain empty, exactly as at profiling time:

```text
data/aic_corpus                  FILES=0
data/aic_corpus_so400m_reshot    FILES=0
data/media-info-aic25-b1         FILES=0
```

A read-only sweep of `C:/Users/Admin/Code` found no other materialization of those
directories. The retained `data/aic_corpus_siglip2_so400m/` is **not** an
authority-equivalent copy: its `features.npy` SHA-256 matches the locked
`aic_corpus_so400m_reshot/features.npy`
(`34c698e0ed4f9eb8374bd305a984e4661d6778134fe7e153d325c4cfcac9686f`), but its
`rows.jsonl` (21,178,157 bytes) and `meta.json` differ from the locked row identity
(21,213,880 bytes,
`0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532`), so row/frame
identity is not the locked one. No arm1 CLIP corpus copy exists at all. Nothing was
repopulated, downloaded or substituted, and primary stayed read-only.

```text
FULL_SELF_BENCHMARK_BLOCKED_BY_LOCKED_DATA_AVAILABILITY=true
SEMANTIC_SELF_REPLAY=NOT_RUN_LOCKED_DATA_UNAVAILABLE
SELF_OFF_P50_MS=NOT_RUN
SELF_OFF_P95_MS=NOT_RUN
SELF_OFF_PEAK_RSS_MIB=NOT_RUN
SELF_ON_P50_MS=NOT_RUN
SELF_ON_P95_MS=NOT_RUN
SELF_ON_PEAK_RSS_MIB=NOT_RUN
SELF_LATENCY_GATE=NOT_RUN
SELF_RSS_GATE=NOT_RUN
```

No official or self P50/P95/RSS numbers are fabricated. Independent review must run
the real replay and the exact Phase 0B benchmark once the locked inputs are restored.

## 14. Primary safety

Primary `C:/Users/Admin/Code/AI Challenge` was strictly read-only. Git stderr was
captured explicitly on both scans and required empty; the known scanner stderr
reliability defect was not fixed and the scanner was not modified.

```text
PRIMARY_SCAN_STDERR_CLEAN_BEFORE=true
PRIMARY_SCAN_STDERR_CLEAN_AFTER=true
PRIMARY_RAW_STATUS_SHA256=c234b2681dcb6dc0d186f47cc26266ab0db57d2a36e118325579646a9946bdb0
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_SCAN_RACY_FILE_COUNT_BEFORE=0
PRIMARY_SCAN_RACY_FILE_COUNT_AFTER=0
PRIMARY_SCAN_STABLE_BEFORE=true
PRIMARY_SCAN_STABLE_AFTER=true
PRIMARY_RECORD_COUNT=9216
PRIMARY_CONTENT_WRITE_OCCURRED=false
```

Tests and probes ran on the primary's `.venv` interpreter with
`PYTHONDONTWRITEBYTECODE=1` so no bytecode was written anywhere; all outputs went to
the worktree or to an external scratch directory.

## 15. Performance finding status

```text
P1_ON_PEAK_RSS_STATUS=REMEDIATED_PENDING_INDEPENDENT_REVIEW
P1_ON_P95_LATENCY_STATUS=OPEN_ARCHITECTURE_DECISION_REQUIRED
```

The RSS finding is remediated at the mechanism level: the proven linear
thread/RSS leak is gone, verified by a bounded component probe on the exact model
snapshot. The projected effect on the official ON peak — removing roughly 1101 MiB
of pathological growth, for a projected ~4667.07 MiB and a conservative ~4826.97 MiB
against the 4891 MiB ceiling — is **not** claimed as measured here, because the
locked corpora needed for the official benchmark are unavailable.

The latency finding remains open. Fix B removes only exact duplicate physical
encodes, which is a modest first-query reduction; the expected post-A+B P95 remains
around ~4097 ms against a 2812 ms ceiling. Nothing in this session was tuned to make
that gate green, and it did not turn green.

## 16. Architecture decision boundary

Not decided here, and deliberately so. The profiling conclusion stands: the current
frozen Phase 2B shape, plus current so400m economics, plus K=4 zero-wait semantics
cannot credibly reach P95 ≤ 2812 ms through A+B, batching or micro-optimization. The
remaining options — a lower-cost encoder/tower, precomputed embeddings as
first-class authority, a re-derived performance ceiling, or a separately approved
concurrency-contract change — each require their own authorization.

## 17. Commits

| # | SHA | Subject | Scope |
|---|---|---|---|
| A | `27c6484` | fix(aic): reuse bounded native worker slots | `backend/aic/search_v2/runtime.py`, adapted `tests/test_aic_search_v2_runtime.py` |
| B | `475bf8a` | perf(aic): reuse exact request-local embeddings | `backend/aic/request_embeddings.py`, `backend/aic/service.py`, adapted `tests/test_aic_service_api.py` |
| C | `83e2bd1` | test(aic): cover persistent workers and local reuse | `tests/test_aic_search_v2_persistent_workers.py`, `tests/test_aic_request_embeddings.py` |
| D | `bd6d4e3` | docs(aic): record Phase 2B bounded performance remediation | this report, `docs/Plans/AIC_SearchV2_Working_State.md` |

```text
REMEDIATION_BASE_SHA=da0e7f1b94dbb624a1aaa4a6e7dcea1a64f9c09c
REMEDIATION_COMMIT_COUNT=5
REMEDIATION_COMMITS=27c6484;475bf8a;83e2bd1;bd6d4e3;+ this SHA-recording commit
PUSHED=false
MERGED=false
REBASED=false
AMENDED=false
```

A fifth commit records the exact SHAs above, because no commit was amended.

Untracked `runs/ui_export_DEBUG_*` directories appear after any full-suite run:
a UI-export test writes into `runs/`. That is pre-existing suite behavior at the
base commit, unrelated to this change, and those artifacts are neither committed
nor deleted here.

## 18. Next action

```text
NEXT_ACTION=INDEPENDENT_REVIEW_PHASE_2B_BOUNDED_PERFORMANCE_REMEDIATION
CURRENT_ACTIVE_PHASE=PHASE_2B_BOUNDED_PERFORMANCE_INDEPENDENT_REVIEW
READY_FOR_PHASE_2B_RUNTIME_GO=false
```

Independent review should re-verify the slot/capacity state machine and the
request-local key boundary from exact code, then — once the locked corpora are
restored — run the real 25-query semantic replay and the exact Phase 0B benchmark to
convert the RSS remediation from mechanism-validated to measured. The latency
finding needs a governance decision before any further engineering.
