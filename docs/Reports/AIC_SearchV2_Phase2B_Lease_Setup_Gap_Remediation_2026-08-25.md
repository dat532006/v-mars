# AIC Search V2 — Phase 2B Lease-Setup Gap Remediation

Ngày remediation: `2026-08-25`

## Kết luận

`P2B-IR-P1-001` đã được remediate ở mức self-validation. Release-once owner
hiện được xây dựng hoàn chỉnh trước native admission; nếu release-lock setup
raise thì admission không được gọi, native capacity vẫn bằng zero in-flight và
request hợp lệ kế tiếp thành công. Không có fallible operation nào nằm giữa một
`admission.try_acquire()` thành công và release owner vì owner đã tồn tại trước
acquire.

Đây không phải independent verification. Search V2 vẫn mặc định tắt, runtime GO
vẫn `false`, promotion vẫn `NOT_EVALUATED`, và bước kế tiếp duy nhất là review
độc lập toàn bộ capacity-ownership invariant.

```text
PHASE_2B_IMPLEMENTATION_STATUS=LEASE_SETUP_GAP_REMEDIATED_PENDING_INDEPENDENT_REVIEW
PHASE_2B_IMPLEMENTATION_INDEPENDENTLY_REVIEWED=false
PHASE_2B_REMEDIATION_INDEPENDENTLY_REVIEWED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
```

## 1. Exact base, worktree và lineage

```text
REMEDIATION_BASE_SHA=7077e5561dac7ae25886ec61b26de7952e37aa06
WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase2b-lease-gap-remediation
BRANCH=codex/search-v2-phase2b-lease-gap-remediation
HEAD_AT_START=7077e5561dac7ae25886ec61b26de7952e37aa06
HEAD_AT_START_EXACT=true
STATUS_AT_START=CLEAN
LATEST_INDEPENDENT_REVIEW_EXACT=true
LINEAGE_VALID=true
```

Git object direct-parent tail:

```text
a9e9359255e873df4f23ed026341f589faab7c85
-> 3a39d88ab0e728f78a7a6ff822ecca6a018ca8ec
-> da82966d64e7c35a796f137d9904b747c8e59b68
-> 7077e5561dac7ae25886ec61b26de7952e37aa06
```

Earlier Phase2B checkpoint `c7a8838f1b8ec118326b0326df1ce7de4ff1cfcb`
vẫn là ancestor của exact base. Không reset, rebase, merge, stash, clean hoặc
amend.

## 2. Latest independent finding

Đã đọc đầy đủ:

- `docs/Reports/AIC_SearchV2_Phase2B_Final_P1_Independent_Review_2026-08-25.md`;
- `docs/Reports/AIC_SearchV2_Phase2B_Final_P1_Remediation_2026-08-25.md`;
- `docs/Plans/AIC_SearchV2_Working_State.md`.

Review tại code HEAD `3a39d88ab0e728f78a7a6ff822ecca6a018ca8ec`
giữ `P2B-IR-P1-001` mở vì `_invoke_channel` acquire trước rồi mới tạo
`threading.Lock()` cho release-once lease. Lock constructor failure vì vậy bỏ
qua toàn bộ cleanup và làm shrink capacity vĩnh viễn.

## 3. Pre-fix release-lock reproduction

Probe tạm chạy trước mọi production edit, tạo admission cap 1 và request/lifecycle
trước khi thay đúng module-local `threading.Lock` được dùng cho release lease.
Probe buộc lock constructor raise, sau đó restore lock factory và thử một request
mới trong cùng process.

```text
PRE_FIX_CAPACITY_AVAILABLE_BEFORE=1
PRE_FIX_IN_FLIGHT_BEFORE=0
LEASE_SETUP_EXCEPTION_RAISED=true
LEASE_SETUP_EXCEPTION=OSError:deterministic release-lease setup failure
PRE_FIX_ADMISSION_ACQUIRE_CALLS=2
PRE_FIX_ADMISSION_ACQUIRE_SUCCESSES=1
PRE_FIX_ADMISSION_RELEASE_CALLS=0
PRE_FIX_IN_FLIGHT_AFTER_FAILURE=1
PRE_FIX_CAPACITY_AVAILABLE_AFTER_FAILURE=0
PRE_FIX_FRESH_REQUEST_BLOCKED=true
PRE_FIX_FRESH_EXCEPTION=SearchV2NativeCapacityExhausted
PRE_FIX_NATIVE_CALL_COUNT=0
PRE_FIX_LEASE_SETUP_CAPACITY_LEAK=true
LEASE_SETUP_FAILURE_REPRODUCED=true
```

Acquire call thứ hai là fresh-request refusal; chỉ acquire đầu tiên thành công.

## 4. Full post-acquire window audit

Pre-fix window sau successful admission và trước exception-safe owner:

| Operation | Can raise? | Vì sao |
|---|---|---|
| `threading.Lock()` | true | Native/Python lock factory có thể raise; probe đã inject deterministic `OSError`. |
| `capacity_released = False` | false trong contract này | Local boolean initialization, nhưng chưa tạo được owner nếu lock setup đã fail. |
| tạo closure `release_capacity_once` | true về mặt resource failure | Function-object/closure setup nằm sau acquire; không được dựa vào việc lỗi này hiếm. |
| `executor = None` | false trong contract này | Local sentinel assignment. |
| tạo closure `run_admitted` | true về mặt resource failure | Closure setup vẫn là post-acquire setup trước protected constructor region. |

Fix di chuyển toàn bộ năm bước trên về trước admission. Post-fix:

```text
POST_ACQUIRE_PRE_OWNER_OPERATIONS=NONE;OWNER_ALREADY_EXISTS_BEFORE_ACQUIRE
FALLIBLE_OPERATIONS_BETWEEN_ACQUIRE_AND_OWNER_COUNT=0
```

Operation đầu tiên có thể raise sau successful acquire là executor construction,
đã nằm trong `try/except BaseException` và caller-side owner release đúng một
lần.

## 5. Chosen capacity-ownership design

Production change duy nhất là
`backend/aic/search_v2/runtime.py::_invoke_channel`:

```text
prepare release lock
-> prepare released state
-> prepare locked release-once closure
-> prepare executor sentinel
-> prepare native wrapper/finalizer
-> admission.try_acquire()
-> guarded executor construction and submit
```

Model vẫn là:

```text
CAPACITY_OWNERSHIP_MODEL=PREBUILT_LOCKED_RELEASE_ONCE_OWNER;CALLER_BEFORE_SUCCESSFUL_SUBMIT;NATIVE_TASK_FINALIZER_AFTER_SUBMIT
```

Không thêm context manager có `__enter__` gap. Không thay K=4, admission policy,
timeout policy, executor queue policy, translator, OCR, ranking hoặc defaults.

## 6. Vì sao lease setup nay precedes admission

`release_lock`, `capacity_released`, `release_capacity_once`, `executor` sentinel
và `run_admitted` đều được khởi tạo trước `admission.try_acquire()`. Nếu bất kỳ
lease-setup operation nào fail, control flow chưa gọi admission. Nếu admission
refuse, function exit trước mọi release path. Nếu admission thành công, code đi
thẳng vào protected executor `try` với một release owner đã hoàn chỉnh.

```text
LEASE_SETUP_BEFORE_ADMISSION=true
LEASE_SETUP_FAILURE_OCCURS_BEFORE_ADMISSION=true
LEASE_SETUP_FAILURE_ADMISSION_ACQUIRE_COUNT=0
LEASE_SETUP_FAILURE_ADMISSION_RELEASE_COUNT=0
LEASE_SETUP_FAILURE_NATIVE_CALL_COUNT=0
LEASE_SETUP_FAILURE_CAPACITY_RECOVERY=PASS
```

## 7. Event-order proof

Regression success trace:

```text
LEASE_SETUP_BEGIN
LEASE_SETUP_COMPLETE
ADMISSION_ACQUIRE
EXECUTOR_CONSTRUCT
SUBMIT
```

Forced setup-failure trace mỗi iteration:

```text
LEASE_SETUP_BEGIN
LEASE_SETUP_FAILURE
```

Trace failure không chứa `ADMISSION_ACQUIRE`.

```text
LEASE_SETUP_EVENT_ORDER_TEST=PASS
```

## 8. Repeated setup-failure stress

Lock setup bị buộc fail 12 lần liên tiếp ở cap 1. Sau mỗi lần, acquire attempts,
acquire successes, releases, in-flight, max-observed và native calls đều bằng
zero. Restore setup rồi fresh request acquire/release đúng một lần và PASS.

```text
LEASE_SETUP_FAILURE_ITERATIONS=12
MAX_IN_FLIGHT_DURING_LEASE_SETUP_FAILURES=0
POST_LEASE_SETUP_FAILURE_SUCCESS=PASS
```

## 9. Executor-constructor regression

Existing regression tiếp tục force 12 constructor failures sau admission. Mỗi
call có một successful acquire, một release, in-flight cuối bằng zero; restore
executor rồi fresh call PASS.

```text
EXECUTOR_CONSTRUCTOR_FAILURE_CAPACITY_RECOVERY=PASS
CONSTRUCTOR_FAILURE_ITERATIONS=12
```

## 10. Executor-submit regression

Executor giả construct thành công, `submit()` raise, shutdown được gọi đúng
`wait=false,cancel_futures=true`, release đúng một lần, in-flight về zero và
fresh call PASS.

```text
EXECUTOR_SUBMIT_FAILURE_CAPACITY_RECOVERY=PASS
```

## 11. Exactly-once lifecycle matrix

| Path | Acquired? | Owner | Release trigger | Exactly once? | Can leak? |
|---|---|---|---|---|---|
| A. lease setup failure | no | not needed | none | 0 acquire / 0 release | no |
| B. admission refusal | no | prebuilt but unowned/uninvoked | none | 0 / 0 | no |
| C. executor constructor failure | yes | caller release-once closure | constructor exception handler | yes | no |
| D. executor submit failure | yes | caller release-once closure | cleanup `finally` | yes | no |
| E. native success | yes | submitted wrapper | wrapper nested `finally` | yes | no |
| F. native exception | yes | submitted wrapper | wrapper nested `finally` | yes | no |
| G. executor/shutdown cleanup exception | yes | submitted wrapper | inner release `finally` | yes | no |
| H. caller timeout + late completion | yes | submitted wrapper | native completion only | yes, eventual | no |
| I. capacity exhaustion | no | not needed | none | 0 / 0 | no |
| J. mixed reuse | per admitted call | per-invocation release-once closure | matching caller/task path | yes | no |

```text
CAPACITY_EXACTLY_ONCE_RELEASE_TEST=PASS
ALL_POST_ACQUIRE_PATHS_EXCEPTION_SAFE=true
CAPACITY_LEAK_POSSIBLE=false
```

## 12. Mixed pre/post-acquire failure stress

Deterministic sequence:

```text
setup fail
constructor fail
submit fail
setup fail
success
timeout + late completion
constructor fail
success
```

Hai setup failures gọi admission zero lần. Sáu admitted lifecycles tạo đúng sáu
releases; native runner chạy đúng ba lần (hai success, một timeout/late
completion). Tại mọi checkpoint `0 <= in_flight <= 4`; final in-flight bằng
zero.

```text
MIXED_PRE_AND_POST_ACQUIRE_FAILURE_STRESS=PASS
MIXED_ACQUIRE_SUCCESSES=6
MIXED_RELEASE_COUNT=6
MIXED_FINAL_IN_FLIGHT=0
```

## 13. K+3 và multi-wave

K+3 giữ bốn jobs native sống sau caller timeout, refuse ba request dư, không
submit/queue dư, rồi release toàn bộ và fresh call PASS.

Multi-wave fill bốn, release đúng hai, ba attempt tiếp theo nhận đúng hai timeout
admitted và một refusal; release toàn bộ rồi fresh call PASS.

```text
PHASE2B_NATIVE_MAX_IN_FLIGHT=4
MAX_WAITING_NATIVE_TASKS=0
MAX_OBSERVED_NATIVE_IN_FLIGHT=4
EXCESS_NATIVE_SUBMISSIONS=0
EXCESS_NATIVE_QUEUE=0
FINAL_IN_FLIGHT=0
POST_STRESS_FRESH_REQUEST=PASS
K_PLUS_3_TIMEOUT_STRESS=PASS
MULTI_WAVE_TIMEOUT_STRESS=PASS
```

## 14. Timeout semantics

Caller timeout chỉ gọi `abandon()` và trả `SearchV2ChannelTimeout`. Nó không
cancel future, shutdown executor hoặc release capacity. Native wrapper giữ
owner đến khi native work kết thúc; late result không được commit và không có
retry.

```text
CALLER_TIMEOUT_RELEASES_CAPACITY_EARLY=false
CAPACITY_RELEASED_ONLY_AFTER_NATIVE_COMPLETION=true
NATIVE_WORK_CAN_CONTINUE_AFTER_CALLER_TIMEOUT=true
LATE_RESULT_COMMITTED_COUNT=0
AUTO_RETRY_COUNT=0
CAPACITY_EXHAUSTION_SUBMITS_NATIVE_CALL=false
```

## 15. Double-release và deadlock analysis

Release closure được tạo trước acquire nhưng chỉ reachable từ constructor/
submit exception cleanup hoặc submitted wrapper; admission refusal exit trước
cả hai. Lock + boolean làm release idempotent nếu caller/task race hoặc cleanup
path chạm cùng owner. State flag được set dưới `release_lock`, rồi lock được nhả
trước `admission.release()`, nên không nest release lock với admission lock.

Executor shutdown từ worker dùng `wait=false`; native admission zero-wait.
Translator admission/executor không nest với native release lock. Không có
reverse lock order mới.

```text
DOUBLE_RELEASE_POSSIBLE=false
RELEASE_WITHOUT_OWNERSHIP_POSSIBLE=false
DEADLOCK_OBSERVED=false
LOCK_ORDER_DEADLOCK_RISK=NONE
```

## 16. P1-002/P1-003 non-regression

Exact-LF focused suite PASS `11/11`, gồm frozen current-year bindings,
concurrent first-load/inference serialization, bounded one-waiter fallback,
OCR one-to-many, q17 success/unavailable/timeout/error, q12 zero OCR và T3.2
service adapter boundaries.

```text
P1_002_STATUS=CLOSED
P1_002_REGRESSION=PASS
PINNED_TRANSLATOR_FALLBACK_SERIALIZED=true
MODEL_INITIALIZATION_COUNT=1
MAX_CONCURRENT_TRANSLATOR_INFERENCE=1
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
NETWORK_USED=false

P1_003_STATUS=CLOSED
P1_003_REGRESSION=PASS
Q17_NATIVE_OCR_CALL_COUNT=1
Q17_ACTUAL_OCR_USAGE_CALL_COUNT=1
Q17_REQUEST_STATUS=complete
OCR_UNAVAILABLE_NATIVE_CALL_COUNT=0
OCR_UNAVAILABLE_USAGE_CALL_COUNT=0
Q12_UNAUTHORIZED_OCR_CALL_COUNT=0
```

## 17. Phase2B matrix và full backend

Authoritative runs dùng detached exact-LF clone của code/test commit
`3c78e0fde9f3efbc847464c60213a8cc3b48022e`, `core.autocrlf=false`, fresh
pytest process, disabled cache/bytecode và external writable TEMP/TMP.

```text
TARGETED_LEASE_GAP_TESTS=PASS;9 passed
TARGETED_RUNTIME_MODULE=PASS;32 passed
P1_002_P1_003_FOCUSED=PASS;11 passed
PHASE2B_TARGETED_MATRIX=PASS;494 passed;2 skipped
FULL_BACKEND_TESTS=PASS;1751 passed;7 skipped;407 subtests passed
BACKEND_WARNING=faster-whisper is not installed
LINT=PASS;All checks passed
FORMAT_CHECK=PASS;266 files already formatted
DIFF_CHECK=PASS
```

## 18. Raw baseline, OFF path, visual, Phase2A và OCR boundaries

Phase2B matrix giữ exact legacy OFF path và raw-baseline invocation count bằng
một. Visual arm order/atomicity, Phase2A caps, OCR-B T3.2 reuse và one-to-many
source-occurrence evidence đều PASS.

```text
RAW_BASELINE_INVOCATION_COUNT_REVIEW=PASS
OFF_PATH_REGRESSION=PASS
SEARCH_V2_OFF_PATH_EXECUTION=false
VISUAL_REGRESSION=PASS
VISUAL_ARM_ORDER=arm1(authoritative_en),arm2(authoritative_en),arm3(exact_vi)
PHASE2A_CAP_PROPERTY_TESTS=PASS
OCR_B_REUSES_T3_2=true
OCR_ONE_TO_MANY_PRESERVED=true
```

## 19. ASR, Phase3 và production defaults

Diff production chỉ có `_invoke_channel`; không đổi service, translator, OCR,
ranking, frontend, feature flag hoặc authority.

```text
ASR_RUNTIME_IMPLEMENTED=false
ASR_RUNTIME_CALL_COUNT=0
PHASE3_FUSION_IMPLEMENTED=false
PRODUCTION_DEFAULTS_CHANGED=false
LEGACY_RANKING_CHANGED=false
PRODUCTION_ORDER_REPLACED=false
SEARCH_V2_DEFAULT_ENABLED=false
```

## 20. Frozen-authority proof

SHA-256 được tính từ exact `git cat-file blob` bytes tại code/test commit:

| Authority | Git blob | Bytes | SHA-256 | Result |
|---|---|---:|---|---|
| Phase1B | `9f5ad66aba4af30fcbdee8604ba99d9a877fbd39` | 72,930 | `bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11` | MATCH |
| Phase1C | `3cdb9f9585ca328d94c7828eb77856252daa89f4` | 102,528 | `e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4` | MATCH |
| Phase2A | `c655c8bba771fe66d0b85ba201af9486353b15b6` | 68,491 | `33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26` | MATCH |
| Phase0B | `b733127b8658f16cc9ab9b4014d5cb537ddab45c` | 27,282 | `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0` | MATCH |
| q16 | `f2b3dd1d17e991dd7b971ad4535692b8c01def4f` | 1,384 | `eb3b328e39bab4fa84a301e20dd4a99721044c06aafa4f9c0f221da65faa386a` | MATCH |
| Per-Clue English lock | `73a4ce6ec2fe3bb10e98b6b94f23b598898d8e` | 8,278 | `f7ab35be3758465d7eec2561d3c9f92f234f2cd7ebdc607dbf5db08038a8eefa` | MATCH |
| Per-Clue English freeze | `e83671d25453f68c0b6f882fc15cf777a72bf731` | 4,824 | `43db27da19e7b928fcdf266bc8beaba1c947288565c033c44761804a152ba963` | MATCH |
| Human-reviewed fixture | `be13ae1f8005c32dfa70c49a6b73dbe346e1c8d2` | 289,674 | `a97708c0545295a0677fb9fde30f709d995e28c48c1dfc551e4508d97fa0c3b2` | MATCH |
| Human-reviewed manifest | `1772d2d504d6f038b83cec984e685f3ec76cc502` | 24,843 | `b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908` | MATCH |

```text
ALL_FROZEN_AUTHORITIES_UNCHANGED=true
```

## 21. Primary-worktree safety

Canonical scanner `PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2` hashes dirty
tracked/untracked exact bytes, link targets and porcelain-v2 semantics, đồng
thời reject racy scans.

```text
PRIMARY_WORKTREE_FINGERPRINT_V2_SCHEMA=PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_SCAN_RACY_FILE_COUNT_BEFORE=0
PRIMARY_RECORD_COUNT_BEFORE=9216
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_SCAN_RACY_FILE_COUNT_AFTER=0
PRIMARY_RECORD_COUNT_AFTER=9216
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_WORKTREE_CONTENT_WRITE_PERFORMED_BY_SESSION=false
USER_FILES_DELETED=false
USER_FILES_OVERWRITTEN=false
```

## 22. Diff scope và commits

Code/test commit:

```text
3c78e0fde9f3efbc847464c60213a8cc3b48022e fix(aic): establish native capacity owner before admission
```

Docs commit là commit kế tiếp chứa report này và Working State; exact SHA được
trả trong final handoff vì commit không thể tự nhúng SHA của chính nó.

```text
PRODUCTION_CHANGE_SCOPE=backend/aic/search_v2/runtime.py::_invoke_channel only
TEST_CHANGE_SCOPE=tests/test_aic_search_v2_runtime.py only
DOC_CHANGE_SCOPE=report and Working State only
REMEDIATION_DIFF_SCOPE_VALID=true
PUSHED=false
MERGED=false
```

## 23. Remaining P2 và state

Known `CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL` vẫn là P2 riêng. Ba promoted
fixtures có zero CRLF và expected hashes trong exact-LF clone; `.gitattributes`
không đổi.

```text
P1_001_REMEDIATED=true
PHASE_2B_OPEN_REVIEW_P1_COUNT=0
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=1
OPEN_FINDINGS=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL

PHASE_2B_IMPLEMENTATION_STATUS=LEASE_SETUP_GAP_REMEDIATED_PENDING_INDEPENDENT_REVIEW
PHASE_2B_IMPLEMENTATION_INDEPENDENTLY_REVIEWED=false
PHASE_2B_REMEDIATION_INDEPENDENTLY_REVIEWED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
CURRENT_ACTIVE_PHASE=PHASE_2B_LEASE_SETUP_GAP_INDEPENDENT_REVIEW
NEXT_ACTION=INDEPENDENT_REVIEW_PHASE_2B_LEASE_SETUP_CAPACITY_FIX
```

## 24. Recommendation và hard stop

```text
RECOMMENDATION=READY_FOR_INDEPENDENT_LEASE_SETUP_CAPACITY_REVIEW
```

Reviewer kế tiếp phải base exact final remediation HEAD từ handoff và independently
inject/inspect mọi boundary quanh lease setup, admission, executor construction,
submit, native wrapper và cleanup. Review phải rerun exactly-once matrix, mixed
stress, K+3, multi-wave, P1-002/P1-003, Phase2B matrix, full backend, authority
hashes và primary fingerprint. Không semantic replay, promotion, enable Search
V2, ASR hoặc Phase3 trong remediation/review gate này.

SEARCH V2 PHASE 2B LEASE-SETUP GAP REMEDIATED — READY FOR INDEPENDENT CAPACITY REVIEW
