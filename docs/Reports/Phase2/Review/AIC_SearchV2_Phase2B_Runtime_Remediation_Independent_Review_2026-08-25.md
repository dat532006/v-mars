# AIC Search V2 — Phase 2B Runtime Remediation Independent Review

Ngày review: `2026-08-25`

## Kết luận

Independent remediation review **FAIL** tại exact remediation HEAD
`10a7494dcef511f44c1eb961b3d0a85e62ff4684`.

Remediation đã đóng đúng root cause của P1-002 và P1-003. Admission cap của
P1-001 cũng chặn được worker/queue tích lũy sau timeout trên normal path: K+3 và
multi-wave độc lập đều PASS, tối đa bốn native worker, queue bằng zero, late
result không commit và recovery sau khi worker kết thúc hoạt động đúng.

Tuy nhiên P1-001 vẫn mở. `_invoke_channel` acquire global native slot trước khi
tạo `ThreadPoolExecutor`, nhưng constructor executor nằm ngoài `try` có release.
Khi constructor raise, slot không được trả. Probe độc lập với cap 1 tái hiện
`in_flight=1` sau lỗi và request sạch kế tiếp bị
`SearchV2NativeCapacityExhausted`. Với cap production 4, bốn lỗi constructor có
thể làm mất vĩnh viễn toàn bộ native capacity cho đến khi process restart.

Vì còn `P1_COUNT=1`, không được chạy semantic replay/performance promotion,
không được bật Search V2 mặc định và không được triển khai Phase 3.

```text
REVIEW_BASE_SHA=10a7494dcef511f44c1eb961b3d0a85e62ff4684
PHASE_2B_IMPLEMENTATION_INDEPENDENTLY_REVIEWED=false
PHASE_2B_REMEDIATION_INDEPENDENTLY_REVIEWED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=1
P2_COUNT=1
```

## 1. Exact review base, worktree và start state

```text
REVIEW_WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase2b-remediation-independent-review
REVIEW_BRANCH=codex/search-v2-phase2b-remediation-independent-review
HEAD_AT_START=10a7494dcef511f44c1eb961b3d0a85e62ff4684
STATUS_AT_START=CLEAN
UPSTREAM=NONE
HEAD_AT_START_EXACT=true
```

Primary checkout `C:/Users/Admin/Code/AI Challenge` chỉ được đọc. Mọi probe/test
chạy trong review worktree hoặc detached exact-LF temp checkout; không reset,
rebase, merge, stash, clean, amend, push hay ghi content vào primary.

## 2. Exact remediation lineage

Direct-parent verification độc lập:

```text
096f7fa45db919e9c4953ae30c1758c5c7bb0339
-> 912fe41fcbb15559b45ac8e29e5fe8178e47e125
-> 6cc3b74c1251c4c90dc0d3b771ac7bc6b92c4846
-> f5a5f061fd8cbf0f633646ba87dcd6bbaff011de
-> b3feaa745c4ecf11f4ec6b6dd241aabd550e6d1d
-> d43bda224cedd32b8dc90ab89a8ea5c2ab55195a
-> fe43aa12a9982883e1235ee5effad5bde608f089
-> b219e4575502d217420c7c993123d4128dbac236
-> 10a7494dcef511f44c1eb961b3d0a85e62ff4684

FAILED_REVIEW_CHECKPOINT=b3feaa745c4ecf11f4ec6b6dd241aabd550e6d1d
REMEDIATION_LINEAGE_VALID=true
```

## 3. Complete remediation diff inventory

Exact diff:
`b3feaa745c4ecf11f4ec6b6dd241aabd550e6d1d..10a7494dcef511f44c1eb961b3d0a85e62ff4684`.

| Path | Commit | Type | Finding addressed | Why required | Review risk |
|---|---|---|---|---|---|
| `backend/aic/search_v2/runtime.py` | `d43bda22`, `fe43aa12`, `b219e457` | MODIFIED | P1-001/P1-002/P1-003 | Native admission/lifecycle, total deadline handoff, OCR accounting/failure semantics | HIGH |
| `backend/aic/search_v2/english_authority.py` | `fe43aa12` | MODIFIED | P1-002 | Single-worker pinned fallback, finite admission, deadline-aware resolution | HIGH |
| `backend/aic/service.py` | `b219e457` | MODIFIED | P1-003 | Remove legacy gate from Search V2 OCR adapter and mark exact native boundary | HIGH |
| `tests/test_aic_search_v2_runtime.py` | `d43bda22`, `fe43aa12`, `b219e457` | MODIFIED | P1-001/P1-002/P1-003 | Timeout/capacity/accounting/q17/q12/cross-request regression | MEDIUM |
| `tests/test_aic_search_v2_english_authority.py` | `fe43aa12` | MODIFIED | P1-002 | First-load, serialization, finite queue and deadline tests | MEDIUM |
| `tests/test_aic_service_api.py` | `b219e457` | MODIFIED | P1-003 | Exact T3.2 adapter and unavailable pre-boundary tests | MEDIUM |
| `docs/Reports/AIC_SearchV2_Phase2B_Runtime_Remediation_2026-08-25.md` | `10a7494d` | ADDED | Handoff | Self-validation report | LOW |
| `docs/Plans/AIC_SearchV2_Working_State.md` | `10a7494d` | MODIFIED | Handoff | Pending-review state | LOW |

Không có authority, `data/`, index, corpus, frontend, `.gitattributes`, frozen
fixture, production arm/ranking hoặc raw RRF change.

```text
REMEDIATION_DIFF_SCOPE_VALID=true
FRONTEND_CHANGED=false
```

## 4. Frozen authority integrity

SHA-256 được tính trực tiếp trên `HEAD:path` Git-object bytes, không dựa vào
working-copy CRLF.

| Authority artifact | Git blob | Bytes | SHA-256 | Result |
|---|---|---:|---|---|
| Phase 1B structure fixture | `9f5ad66aba4af30fcbdee8604ba99d9a877fbd39` | 72,930 | `bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11` | MATCH |
| Phase 1C reviewed intent JSONL | `3cdb9f9585ca328d94c7828eb77856252daa89f4` | 102,528 | `e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4` | MATCH |
| Phase 2A reviewed budget JSONL | `c655c8bba771fe66d0b85ba201af9486353b15b6` | 68,491 | `33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26` | MATCH |
| Phase 0B reviewed manifest | `b733127b8658f16cc9ab9b4014d5cb537ddab45c` | 27,282 | `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0` | MATCH |
| q16 authority amendment | `f2b3dd1d17e991dd7b971ad4535692b8c01def4f` | 1,384 | `eb3b328e39bab4fa84a301e20dd4a99721044c06aafa4f9c0f221da65faa386a` | MATCH |
| Per-Clue English lock | `73a4ce6ec2fe3bb10e98b6b6b94f23b598898d8e` | 8,278 | `f7ab35be3758465d7eec2561d3c9f92f234f2cd7ebdc607dbf5db08038a8eefa` | MATCH |
| Per-Clue English freeze | `e83671d25453f68c0b6f882fc15cf777a72bf731` | 4,824 | `43db27da19e7b928fcdf266bc8beaba1c947288565c033c44761804a152ba963` | MATCH |
| Per-Clue English fixture | `be13ae1f8005c32dfa70c49a6b73dbe346e1c8d2` | 289,674 | `a97708c0545295a0677fb9fde30f709d995e28c48c1dfc551e4508d97fa0c3b2` | MATCH |
| Per-Clue English manifest | `1772d2d504d6f038b83cec984e685f3ec76cc502` | 24,843 | `b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908` | MATCH |

Independent canonical recomputation also matched:

```text
PER_CLUE_ENGLISH_FREEZE_CANONICAL_DIGEST=1d479b2581422c69eccbdcd2a712e96e3829c20264bdd50167b43c746e395823
PHASE2A_PROFILE_ID=P2A-PROFILE-SAFE-CANDIDATE-V1
PHASE2A_PROFILE_CANONICAL_DIGEST=035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756
Q16_CANONICAL_DIGEST=8f16bd451d49fe8020809d50c376711498cf8bb757415c6d56b9063780ac16fe
Q16_N_EVENTS=3
Q16_REQUIRED_FRAME_ID_COUNT=3
PER_CLUE_ENGLISH_AUTHORITY_EXACT=true
PHASE2A_AUTHORITY_EXACT=true
Q16_AUTHORITY_EXACT=true
ALL_FROZEN_AUTHORITIES_UNCHANGED=true
```

## 5. Previous finding contracts

Failed review được đọc đầy đủ. Ba root cause cần đóng là:

1. `P2B-IR-P1-001`: repeated caller timeout không được tích lũy native worker
   hoặc deferred queue vô hạn, và mọi admission exit phải release chính xác.
2. `P2B-IR-P1-002`: một shared pinned VinAI fallback không được concurrent load
   hay inference trên translator không thread-safe.
3. `P2B-IR-P1-003`: Phase 2A authorized OCR-B không được legacy gate veto và
   usage/status phải phản ánh đúng exact `OcrIndex.search` boundary.

## 6. P1-001 static architecture review

```text
PHASE2B_NATIVE_MAX_IN_FLIGHT=4
MAX_WAITING_NATIVE_TASKS=0
ADMISSION_PRIMITIVE=threading.BoundedSemaphore(4) + locked in-flight counters
CAPACITY_ACQUIRE_POSITION=runtime.py::_invoke_channel lines 298-303, before executor construction/submission
CAPACITY_RELEASE_POSITION=runtime.py::_invoke_channel release_after_native_completion callback lines 319-321
```

Normal path đúng ở các điểm:

- zero-wait acquire trước submission;
- mỗi admitted call tạo đúng một executor/worker và submit đúng một task;
- không có work item ngoài admission count và không có shared waiting queue;
- timeout chỉ abandon/cancel, không release sớm;
- future-done callback shutdown executor và release slot;
- late result không được đọc/commit; không retry.

Nhưng `executor = ThreadPoolExecutor(...)` tại `runtime.py:303` nằm sau acquire
và trước `try` bảo vệ `submit`. Vì vậy executor-construction failure bỏ qua mọi
release. Callback cũng gọi `shutdown` trước `admission.release` mà không có
`finally`; standard executor path không tái hiện callback failure, nhưng
constructor branch một mình đã đủ chứng minh leak.

```text
CAPACITY_DOUBLE_RELEASE_POSSIBLE=false
CAPACITY_LEAK_POSSIBLE=true
CALLER_TIMEOUT_DOES_NOT_RELEASE_CAPACITY_EARLY=true
CAPACITY_RELEASED_ONLY_AFTER_NATIVE_COMPLETION=true
CAPACITY_EXHAUSTION_SUBMITS_NATIVE_CALL=false
NATIVE_QUEUE_BOUNDED=true
```

## 7. P1-001 independent executor-construction failure reproduction

Probe thay riêng module-local executor constructor bằng deterministic raising
stub và dùng admission cap 1; production/test code không đổi.

```text
FIRST_EXCEPTION=OSError:independent executor construction failure
IN_FLIGHT_AFTER_EXECUTOR_CREATION_FAILURE=1
FRESH_CALL_AFTER_FAILURE=SearchV2NativeCapacityExhausted
CAPACITY_LEAK_REPRODUCED=true
```

Contract impact: một lỗi tạo executor làm giảm capacity thực tế từ K xuống
K-1 vĩnh viễn. Lặp K lần làm mọi authorized visual/OCR native work bị từ chối
cho đến process restart. Đây là availability/resource-lifecycle defect ở đúng
P1-001 closure branch mà brief yêu cầu review.

## 8. Independent K+3 stress

Probe dùng bảy concurrent caller, bốn native function block qua caller timeout,
và ba caller thừa cạnh tranh cùng lúc.

```text
K=4
REQUESTS=7
STARTED=4
ACTIVE_WHILE_BLOCKED=4
MAX_ACTIVE=4
CALLER_TIMEOUTS=4
CAPACITY_REFUSALS=3
IN_FLIGHT_WHILE_BLOCKED=4
LIVE_NATIVE_WORKERS=4
CALLS_SUBMITTED_AFTER_EXHAUSTION=0
LATE_RESULT_COMMITTED_COUNT=0
AUTO_RETRY_COUNT=0
IN_FLIGHT_AFTER_RELEASE=0
POST_STRESS_FRESH_REQUEST=PASS
P1_001_K_PLUS_3_INDEPENDENT_STRESS=PASS
```

## 9. Independent multi-wave stress

Wave 1 fill đủ bốn slot. Sáu request khi full đều bị refuse. Chỉ hai Wave-1
worker được release; in-flight giảm đúng xuống hai. Ba attempt tiếp theo chỉ
hai được admit/start và một bị refuse. Release phần còn lại đưa in-flight về
zero; fresh request PASS.

```text
WAVE1_STARTED=4
WHILE_FULL_REFUSED=6
AFTER_TWO_RELEASES_IN_FLIGHT=2
PARTIAL_WAVE_RESULTS=timeout,timeout,refused
PARTIAL_WAVE_STARTED=2
FINAL_IN_FLIGHT=0
POST_MULTI_WAVE_FRESH_REQUEST=PASS
P1_001_MULTI_WAVE_STRESS=PASS
```

## 10. Native lifecycle, abandonment và accounting

Visual native boundary được claim trong admitted worker trước runner. OCR native
boundary được claim trong service adapter ngay trước `OcrIndex.search`. Usage
tăng ở `execute_search_v2_runtime.invoke_accounted` chỉ khi
`request.native_call_started=true`.

Caller timeout có thể để native function chạy tiếp, nhưng normal-path live work
bị giới hạn bốn. Future result chỉ thuộc local request/future closure; runtime
không đọc nó sau timeout. Independent OCR timeout trả `raw_only`, zero candidate,
sau đó late worker hoàn tất mà zero late candidate được commit.

```text
CAN_NATIVE_RETRIEVAL_CONTINUE_AFTER_CALLER_TIMEOUT=true
MAX_NATIVE_RETRIEVALS_SURVIVING_TIMEOUT=4
CAN_REPEATED_TIMEOUTS_ACCUMULATE_UNBOUNDED_WORKERS=false
CAN_REPEATED_TIMEOUTS_ACCUMULATE_UNBOUNDED_QUEUE=false
CAN_LATE_RESULT_MUTATE_RESPONSE=false
CAN_LATE_RESULT_MUTATE_SEARCHV2_SHARED_RESULT_STATE=false
CROSS_REQUEST_RESULT_CONTAMINATION=false
THREAD_POOL_EXHAUSTION_RISK=LOW
RSS_GROWTH_RISK=LOW
```

Resource risks are LOW rather than NONE because up to four non-cancellable
native calls may retain threads/native state after caller timeout. The open P1
is permanent capacity loss on construction failure, not unbounded worker/RSS
growth.

## 11. Multi-arm contention semantics

Global cap 4 can service one three-arm visual clue plus one concurrent native
call. Contention refusal is explicit:

- required visual failure -> `raw_only` + `NATIVE_CAPACITY_EXHAUSTED` and staged
  clue evidence is discarded;
- optional visual/OCR failure -> `partial` with explicit reason;
- required q17 OCR failure -> `raw_only`, not false `complete`;
- capacity refusal occurs before native boundary and usage stays zero.

Cap remains an operational safety guard; it does not rewrite Phase 2A work
items, order, top-K or budget authority.

## 12. P1-001 verdict

Normal timeout accumulation root cause is bounded, but the mandatory no-leak
closure condition fails.

```text
NATIVE_WORK_CONCURRENCY_BOUNDED=true
NATIVE_QUEUE_BOUNDED=true
MAX_OBSERVED_NATIVE_IN_FLIGHT=4
CAPACITY_LEAK_POSSIBLE=true
P1_001_STATUS=OPEN
P1_001_REVIEW_SEVERITY=P1
```

## 13. P1-002 synchronization architecture

`PinnedLocalVinaiFallback` owns one service-scoped
`ThreadPoolExecutor(max_workers=1)` and outer `BoundedSemaphore(2)`:

```text
TRANSLATOR_EXECUTOR_WORKERS=1
TRANSLATOR_ADMISSION_CAP=2
TRANSLATOR_MAX_WAITING=1
TRANSLATOR_INITIALIZATION_GUARD=single-worker executor
TRANSLATOR_INFERENCE_GUARD=single-worker executor
```

Maximum two admitted tasks means exactly one active + at most one queued. Third
caller is refused before `submit`. Lazy `_translator is None` construction and
all inference run in the same serialized worker. No native admission is held
while translator admission is acquired.

## 14. P1-002 first-load and concurrency evidence

Six simultaneous unseen bindings hit a cold fallback. The active translator was
held until all callers attempted admission.

```text
MODEL_INITIALIZATION_COUNT=1
MAX_CONCURRENT_TRANSLATOR_INFERENCE=1
MAX_TRANSLATOR_ADMITTED=2
MAX_TRANSLATOR_WAITING=1
SUCCESSFUL_CALLERS=2
BOUNDED_REFUSALS=4
P1_002_CONCURRENCY_STRESS=PASS
```

## 15. P1-002 deadline behavior and frozen bindings

With A active and B queued, B's deadline expired, its future canceled and its
slot released. C beyond admission was refused immediately. After A release,
only A appeared in translator call evidence; B never executed late. A separate
running-timeout probe returned control in 0.06 s while its admission stayed at
one until completion; actual inference count remained one and retry zero.

```text
TRANSLATOR_WAIT_DEADLINE_BOUNDED=true
QUEUED_EXPIRED_TRANSLATION_EXECUTED_LATE=false
RUNNING_TRANSLATION_TIMEOUT_IN_FLIGHT_WHILE_RUNNING=1
RUNNING_TRANSLATION_AUTO_RETRY_COUNT=0
CURRENT_YEAR_BINDING_REVIEW=41/41 PASS
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
TRANSLATOR_EXECUTOR_SUBMISSION_COUNT_FOR_FROZEN=0
```

Static identity review confirms `VinaiTranslator`, model
`vinai/vinai-translate-vi2en-v2`, revision
`ae7baa85da07dbe8e23ac26a9f5ef560c17e2138`, exact snapshot digest, beams 5,
CPU, `local_files_only=true`; no remote/model fallback was introduced.

```text
PINNED_TRANSLATOR_IDENTITY_EXACT=true
NETWORK_USED=false
```

The executor has no explicit service shutdown hook, but it is single,
service-scoped, idle workers are handled by standard `ThreadPoolExecutor`
process-exit machinery, and running inference remains bounded to one. No
runaway executor creation occurs on this path.

## 16. P1-002 verdict

```text
PINNED_TRANSLATOR_FALLBACK_SERIALIZED=true
P1_002_STATUS=CLOSED
P1_002_REVIEW_SEVERITY=NONE
```

## 17. P1-003 OCR authority ownership

Real current-year q17 produces exactly one `ocr_b` item:

```text
QUERY_ID=query-p1-17-qa
CLUE_ID=sem-001
Q17_PHASE2A_OCR_AUTHORIZED=true
Q17_OCR_PLAN_TOP_K=300
Q17_OCR_REQUIRED=true
Q17_LEGACY_TEXT_GATE_RESULT=false
```

Search V2 `_search_v2_ocr_channel` no longer calls
`is_text_bearing_query`. Its plan-authorized work proceeds directly through
`ocr_query_text`, index resolution and the exact native marker. The legacy OFF
path still retains `enable_ocr && query_vi && is_text_bearing_query(query_vi)`
at `service.py:1395`.

```text
SEARCHV2_OCR_LEGACY_GATE_VETO_PRESENT=false
LEGACY_OCR_GATE_BEHAVIOR_CHANGED=false
```

## 18. q17 real-path success evidence

Using the real service OCR adapter with a mocked available T3.2 index:

```text
OCR_INDEX_SEARCH_CALL_COUNT=1
OCR_INDEX_SEARCH_TOP_K=300
Q17_NATIVE_OCR_CALL_COUNT=1
Q17_ACTUAL_OCR_USAGE_CALL_COUNT=1
Q17_REQUEST_STATUS=complete
Q17_STOP_REASONS=NONE
```

## 19. OCR unavailable, timeout, error và pre-start accounting

Independent matrix:

| Case | Native call | Actual usage | Status | Reason | Late commit |
|---|---:|---:|---|---|---:|
| Index unavailable before boundary | 0 | 0 | `raw_only` | `OCR_INDEX_UNAVAILABLE` | 0 |
| Caller timeout after boundary | 1 | 1 | `raw_only` | `CHANNEL_TIMEOUT` | 0 |
| Native error after boundary | 1 | 1 | `raw_only` | `CHANNEL_FAILURE` | 0 |
| Caller timeout before boundary | 0 | 0 | `raw_only` | `CHANNEL_TIMEOUT` | 0 |

Pre-start probe delayed the OCR precondition beyond caller timeout. Later
`mark_native_call_started()` returned false, so no late `OcrIndex.search` could
begin and capacity recovered to zero.

```text
OCR_UNAVAILABLE_HAS_STOP_REASON=true
NO_FALSE_COMPLETE_STATUS=true
OCR_USAGE_INCREMENT_LOCATION=runtime.execute_search_v2_runtime.invoke_accounted after service._search_v2_ocr_channel marks immediately before OcrIndex.search
```

## 20. q12 and T3.2 lineage regression

Real q12 has zero authorized OCR work items; OCR runner call count and usage are
both zero. Search V2 does not derive detached OCR from the legacy heuristic.

The service adapter still calls the sealed `OcrIndex.search`; each
`OcrSourceOccurrence(video_id,n)` becomes a distinct evidence row while final
candidate identity remains `(video_id,frame_idx)`. The targeted service test
preserved two source occurrences for one final frame.

```text
Q12_UNAUTHORIZED_OCR_CALL_COUNT=0
OCR_B_REUSES_T3_2=true
OCR_ONE_TO_MANY_PRESERVED=true
```

## 21. Cross-finding lock order, deadlock và lifetime

Lock order is acyclic:

1. authority resolution/translator admission occurs before native work loops;
2. translator capacity is released by its own future callback and never nests
   native admission;
3. native admission is non-blocking;
4. service `_load_lock` may be acquired inside a native visual/OCR worker, but
   `search_v2_sidecar` releases `_load_lock` before calling runtime;
5. no reverse native-capacity -> translator-capacity path exists.

Native executors are per-admitted-call and callback-shutdown; translator executor
is one service-scoped instance. Independent concurrent native/translator probes
completed without deadlock.

```text
NATIVE_IN_FLIGHT_DURING_INTERACTION=4
TRANSLATOR_WHILE_NATIVE_FULL=PASS
Q17_WHILE_NATIVE_FULL=raw_only;NATIVE_CAPACITY_EXHAUSTED;OCR_CALLS=0
Q17_AFTER_NATIVE_RELEASE=complete;OCR_CALLS=1
DEADLOCK_OBSERVED=false
LOCK_ORDER_DEADLOCK_RISK=NONE
```

## 22. OFF path and raw baseline proof

`experimental_search_v2` remains absent/false by default. The entire service/API
OFF regression and full backend pass. Static flow still constructs the sidecar
only after the legacy fused result and only when `enable_search_v2=true`.
Runtime never calls the baseline. Failure records preserve
`raw_baseline_invocation_count=1`.

Normal, capacity-exhausted, timeout, OCR-unavailable, OCR-timeout and translator
failure evidence all retain the one-baseline invariant; no retry/rescue baseline
exists.

```text
RAW_BASELINE_INVOCATION_COUNT_REVIEW=PASS
OFF_PATH_REGRESSION=PASS
SEARCH_V2_OFF_PATH_EXECUTION=false
```

## 23. Phase 2A, visual, OCR, ASR và production regression

```text
VISUAL_ARM_INPUT_REVIEW=PASS
VISUAL_ARM_ORDER=arm1(authoritative_en),arm2(authoritative_en),arm3(exact_vi)
VISUAL_CALL_COUNTS=1 clue:3;2 clues:6;3 clues:9
VISUAL_ATOMICITY_REGRESSION=PASS
PHASE2A_CAP_PROPERTY_REVIEW=PASS
ASR_RUNTIME_IMPLEMENTED=false
ASR_RUNTIME_CALL_COUNT=0
PHASE3_FUSION_IMPLEMENTED=false
PRODUCTION_ORDER_REPLACED_BY_SEARCHV2=false
PRODUCTION_DEFAULTS_CHANGED=false
LEGACY_RANKING_CHANGED=false
SEARCH_V2_DEFAULT_ENABLED=false
```

## 24. Independent tests and static checks

All authoritative test results used detached exact-LF checkout of exact HEAD,
fresh process, disabled pytest cache/bytecode and external writable TEMP/TMP.

```text
TARGETED_REMEDIATION_REVIEW_TESTS=PASS
TARGETED_REMEDIATION_REVIEW_TEST_COUNT=42 passed

PHASE2B_TARGETED_MATRIX=PASS
PHASE2B_TARGETED_TEST_COUNT=486 passed;2 skipped

FULL_BACKEND_TESTS=PASS
BACKEND_TEST_COUNT=1743 passed;7 skipped;407 subtests passed
BACKEND_WARNING=faster-whisper is not installed

LINT=PASS — All checks passed
FORMAT_CHECK=PASS — 266 files already formatted
DIFF_CHECK=PASS — working diff and exact remediation range
```

Default Windows checkout independently reproduced exactly the known three CRLF
fixture failures: Phase 1B promoted fixture hash, Phase 1C promoted fixture
hash and Phase 2A LF-byte reconstruction. The same exact HEAD passed the full
exact-LF matrix. Không có EOL failure mới và `.gitattributes` không đổi.

## 25. Primary worktree safety

Canonical schema `PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2`:

```text
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_SCAN_RACY_FILE_COUNT_BEFORE=0
PRIMARY_RECORD_COUNT_BEFORE=9216
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_SCAN_RACY_FILE_COUNT_AFTER=0
PRIMARY_RECORD_COUNT_AFTER=9216
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_WORKTREE_CONTENT_WRITE_PERFORMED_BY_REVIEW=false
```

## 26. Findings

### P2B-IR-P1-001 — OPEN / P1

```text
ID=P2B-IR-P1-001
SEVERITY=P1
PATH=backend/aic/search_v2/runtime.py
SYMBOL=_invoke_channel
CONTRACT=Every acquired native slot must release exactly once; executor creation failure must not leak capacity
EVIDENCE=ThreadPoolExecutor constructor occurs after admission acquire and outside the protected release path
REPRODUCTION=cap 1; raising constructor -> in_flight 1; next fresh call SearchV2NativeCapacityExhausted
IMPACT=Permanent capacity shrink; after K failures all Search V2 native visual/OCR work is unavailable until process restart
REMEDIATION_REQUIRED=Guard executor construction and every callback/setup exit with exactly-once release; add deterministic constructor/callback-failure regression
```

### CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL — OPEN / P2

```text
ID=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
SEVERITY=P2
PATH=three hashed Phase1B/Phase1C/Phase2A JSONL working-copy fixtures
SYMBOL=Windows checkout materialization
CONTRACT=Exact-byte test portability
EVIDENCE=default checkout 3/3 targeted hash/LF failures; same HEAD exact-LF 486 passed, 2 skipped
IMPACT=No authority/runtime bypass; noisy default Windows test checkout
REMEDIATION_REQUIRED=Separate narrow EOL-hygiene task; do not alter frozen bytes in this review
```

```text
FINDING_COUNT=2
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=1
P2_COUNT=1
OPEN_FINDINGS=P2B-IR-P1-001;CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
```

## 27. Final verdict

```text
P1_001_STATUS=OPEN
P1_002_STATUS=CLOSED
P1_003_STATUS=CLOSED

PHASE_2B_IMPLEMENTATION_STATUS=INDEPENDENT_REMEDIATION_REVIEW_FAILED_REMEDIATION_REQUIRED
PHASE_2B_IMPLEMENTATION_INDEPENDENTLY_REVIEWED=false
PHASE_2B_REMEDIATION_INDEPENDENTLY_REVIEWED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
CURRENT_ACTIVE_PHASE=PHASE_2B_IMPLEMENTATION_REMEDIATION
NEXT_ACTION=REMEDIATE_PHASE_2B_REMAINING_INDEPENDENT_FINDINGS
RECOMMENDATION=PHASE2B_REMEDIATION_REVIEW_FAILED
```

## 28. Next action and hard stop

Tạo đúng một remediation hẹp cho P1-001 từ docs-only review checkpoint chứa
report này. Không chạy semantic replay, P95/RSS promotion, không bật Search V2,
không đổi ranking/default, không Phase 3/ASR và không đổi authority. Sau
remediation phải mở một independent review mới, tái hiện constructor-failure
branch cùng K+3/multi-wave/full backend trước khi cân nhắc promotion.

Exact docs-only review checkpoint SHA không thể tự nhúng vào chính commit của
nó; SHA được trả trong final handoff sau khi commit tạo xong.

SEARCH V2 PHASE 2B REMEDIATION INDEPENDENT REVIEW FAILED — REMEDIATION REQUIRED
