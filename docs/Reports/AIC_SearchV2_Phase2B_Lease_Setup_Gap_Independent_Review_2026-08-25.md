# AIC Search V2 — Phase 2B Lease-Setup Gap Independent Review

Ngày review: `2026-08-25`

## Kết luận

Independent review **PASS** tại exact remediation HEAD
`caefa38c2f2e140a235aa90011d8a6fedec2f90c`.

`P2B-IR-P1-001` đã đóng. `_invoke_channel` xây dựng đầy đủ release-once
lock/state/closure, executor sentinel và native finalizer trước native admission.
`try_acquire()` chỉ chạy sau khi owner này tồn tại; sau successful acquire,
control đi thẳng vào `try` bảo vệ executor construction và submit. Không có
operation nào nằm giữa successful acquire và một owner hợp lệ vì owner đã hoàn
chỉnh từ trước admission.

Probe độc lập, không dùng remediation test helper, xác minh 12 lease-setup
failures có acquire/release/native bằng `0/0/0`, constructor và submit failure
đều release đúng `1/1`, toàn bộ lifecycle matrix release exactly once, K+3 và
multi-wave đều không queue hoặc submit native dư. P1-002/P1-003, OFF path, raw
baseline, visual/Phase2A/OCR boundaries, full backend và frozen authorities đều
không regression.

PASS này chỉ cho phép chuyển sang semantic replay và performance promotion
gates. Search V2 vẫn mặc định tắt; runtime GO vẫn false và promotion chưa được
đánh giá.

```text
P1_001_STATUS=CLOSED
P1_002_STATUS=CLOSED
P1_003_STATUS=CLOSED
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
```

## 1. Exact base, worktree và lineage

```text
REVIEW_BASE_SHA=caefa38c2f2e140a235aa90011d8a6fedec2f90c
REVIEW_WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase2b-lease-gap-independent-review
REVIEW_BRANCH=codex/search-v2-phase2b-lease-gap-independent-review
HEAD_AT_START=caefa38c2f2e140a235aa90011d8a6fedec2f90c
HEAD_AT_START_EXACT=true
STATUS_AT_START=CLEAN
LINEAGE_VALID=true
```

Direct-parent tail được xác minh từ Git objects:

```text
da82966d64e7c35a796f137d9904b747c8e59b68
-> 7077e5561dac7ae25886ec61b26de7952e37aa06
-> 3c78e0fde9f3efbc847464c60213a8cc3b48022e
-> caefa38c2f2e140a235aa90011d8a6fedec2f90c
```

Primary checkout chỉ được đọc để lấy canonical fingerprint V2. Không reset,
clean, stash, rebase, merge, amend, push hoặc thay working-copy content ở
primary.

## 2. Evidence và exact diff

Đã đọc đầy đủ:

- `docs/Reports/AIC_SearchV2_Phase2B_Final_P1_Independent_Review_2026-08-25.md`;
- `docs/Reports/AIC_SearchV2_Phase2B_Lease_Setup_Gap_Remediation_2026-08-25.md`;
- `docs/Plans/AIC_SearchV2_Working_State.md`.

Exact diff `7077e556...caefa38c` gồm đúng bốn path:

| Path | Change |
|---|---|
| `backend/aic/search_v2/runtime.py` | `_invoke_channel` owner moved before admission |
| `tests/test_aic_search_v2_runtime.py` | lease-setup order/failure và mixed capacity regressions |
| `docs/Reports/AIC_SearchV2_Phase2B_Lease_Setup_Gap_Remediation_2026-08-25.md` | self-remediation evidence |
| `docs/Plans/AIC_SearchV2_Working_State.md` | pending-review handoff |

Không có diff ở authority, `.gitattributes`, service, translator, OCR adapter,
ranking, frontend, feature default, ASR hoặc Phase 3.

## 3. Static capacity-ownership invariant

Exact source order ở `runtime.py::_invoke_channel`:

```text
release_lock = threading.Lock()
capacity_released = False
define release_capacity_once
executor = None
define run_admitted with nested release finally
admission.try_acquire()
try:
    construct executor
    submit run_admitted
except BaseException:
    cleanup and release once
```

`release_capacity_once` sets its boolean under the release lock, releases that
lock, rồi mới gọi `admission.release()`. Admission refusal exits before any
release path. Constructor/submit cleanup và submitted wrapper có thể cùng chạm
owner nhưng locked boolean làm release idempotent.

```text
LEASE_SETUP_BEFORE_ADMISSION=true
FALLIBLE_OPERATIONS_BETWEEN_ACQUIRE_AND_OWNER_COUNT=0
POST_ACQUIRE_PRE_OWNER_OPERATIONS=NONE
CAPACITY_LEAK_POSSIBLE=false
DOUBLE_RELEASE_POSSIBLE=false
```

## 4. Independent failure injection

Probe tạm được chạy từ clean Python process, import exact reviewed runtime và
không dùng test helper hoặc sửa repository file.

### Lease/setup failure

Module-local release-lock construction bị buộc raise 12 lần liên tiếp, cap 1.
Sau mỗi failure, admission không được gọi và native runner không chạy. Restore
normal lock/executor rồi fresh call acquire/release đúng một lần và PASS.

```text
LEASE_SETUP_FAILURE_INDEPENDENT_TEST=PASS
LEASE_SETUP_FAILURE_ITERATIONS=12
ADMISSION_ACQUIRE_COUNT_DURING_FAILURES=0
ADMISSION_RELEASE_COUNT_DURING_FAILURES=0
MAX_IN_FLIGHT_DURING_SETUP_FAILURES=0
NATIVE_CALL_COUNT_DURING_SETUP_FAILURES=0
POST_SETUP_FAILURE_RECOVERY=PASS
```

### Executor constructor và submit failure

Constructor raise sau admission cho `acquire/release=1/1`, in-flight về zero,
fresh call PASS. Submit raise cho `1/1`; executor nhận đúng cleanup
`shutdown(wait=false,cancel_futures=true)`, in-flight về zero và fresh call
PASS.

```text
EXECUTOR_CONSTRUCTOR_FAILURE_INDEPENDENT_TEST=PASS
EXECUTOR_SUBMIT_FAILURE_INDEPENDENT_TEST=PASS
```

## 5. Exactly-once ownership matrix

| Lifecycle | Independent result |
|---|---|
| lease setup failure | acquire 0 / release 0 |
| admission refusal | acquire-success 0 / release 0 / native 0 |
| executor constructor failure | 1 / 1 |
| submit failure | 1 / 1; cleanup PASS |
| native success | 1 / 1 |
| native exception | 1 / 1 |
| caller timeout while native alive | release 0 at timeout; eventual 1 |
| capacity exhaustion | excess native submission 0 |

```text
CAPACITY_EXACTLY_ONCE_RELEASE=PASS
CALLER_TIMEOUT_RELEASES_CAPACITY_EARLY=false
CAPACITY_RELEASED_ONLY_AFTER_NATIVE_COMPLETION=true
CAPACITY_EXHAUSTION_SUBMITS_NATIVE_CALL=false
LATE_RESULT_COMMIT_COUNT=0
AUTO_RETRY_COUNT=0
```

## 6. Independent stress regression

K+3 started four native jobs that outlived caller timeout. Ba attempts dư đều
refuse trước executor/native submission. Sau release, in-flight về zero và fresh
request PASS.

Multi-wave fill bốn, release đúng hai, rồi chạy ba attempts tuần tự: hai request
được admit và timeout trong khi native còn sống, request thứ ba bị refuse. Sau
release toàn bộ, acquire/release tổng bằng `6/6`, in-flight zero và fresh request
PASS.

```text
PHASE2B_NATIVE_MAX_IN_FLIGHT=4
MAX_WAITING_NATIVE_TASKS=0
MAX_OBSERVED_NATIVE_IN_FLIGHT=4
EXCESS_SUBMISSIONS=0
EXCESS_QUEUE=0
FINAL_IN_FLIGHT=0
K_PLUS_3_STRESS=PASS
MULTI_WAVE_STRESS=PASS
```

## 7. P1-002 và P1-003 focused non-regression

Focused exact-LF suite PASS `11/11`. Các tests giữ đúng assertions:

```text
P1_002_STATUS=CLOSED
PINNED_TRANSLATOR_FALLBACK_SERIALIZED=true
MODEL_INITIALIZATION_COUNT=1
MAX_CONCURRENT_TRANSLATOR_INFERENCE=1
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0

P1_003_STATUS=CLOSED
Q17_NATIVE_OCR_CALL_COUNT=1
Q17_ACTUAL_OCR_USAGE_CALL_COUNT=1
Q17_REQUEST_STATUS=complete
OCR_UNAVAILABLE_NATIVE_CALL_COUNT=0
OCR_UNAVAILABLE_USAGE_CALL_COUNT=0
Q12_UNAUTHORIZED_OCR_CALL_COUNT=0
```

## 8. Critical regressions

Phase2B targeted matrix bao gồm service OFF/ON sidecar equivalence, raw-baseline
accounting, visual atomicity, Phase2A caps, OCR T3.2 adapter/source occurrences,
ASR requested-unavailable và capacity refusal.

```text
RAW_BASELINE_INVOCATION_COUNT=1
RAW_BASELINE_INVOCATION_REVIEW=PASS
OFF_PATH_REGRESSION=PASS
SEARCH_V2_OFF_PATH_EXECUTION=false
VISUAL_REGRESSION=PASS
PHASE2A_CAP_PROPERTY_REVIEW=PASS
OCR_B_REUSES_T3_2=true
OCR_ONE_TO_MANY_PRESERVED=true
ASR_RUNTIME_IMPLEMENTED=false
ASR_RUNTIME_CALL_COUNT=0
PHASE3_FUSION_IMPLEMENTED=false
PRODUCTION_DEFAULTS_CHANGED=false
LEGACY_RANKING_CHANGED=false
SEARCH_V2_DEFAULT_ENABLED=false
```

## 9. Test và static-check evidence

Authoritative suites chạy từ detached exact-LF clone của exact review base,
`core.autocrlf=false`, fresh pytest process, disabled pytest cache/bytecode và
external TEMP/TMP.

```text
TARGETED_LEASE_CAPACITY=PASS;9 passed
P1_002_P1_003_FOCUSED=PASS;11 passed
PHASE2B_TARGETED_MATRIX=PASS;494 passed;2 skipped
FULL_BACKEND_TESTS=PASS;1751 passed;7 skipped;407 subtests passed
BACKEND_WARNING=faster-whisper is not installed
LINT=PASS;All checks passed
FORMAT_CHECK=PASS;266 files already formatted
DIFF_CHECK=PASS
```

## 10. Frozen authorities

SHA-256 được recompute độc lập từ exact `git cat-file blob` bytes tại review
base; mỗi object cũng tồn tại đúng path trong `git ls-tree -r HEAD`.

| Authority | Git blob | Bytes | SHA-256 | Result |
|---|---|---:|---|---|
| Phase1B | `9f5ad66aba4af30fcbdee8604ba99d9a877fbd39` | 72,930 | `bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11` | MATCH |
| Phase1C | `3cdb9f9585ca328d94c7828eb77856252daa89f4` | 102,528 | `e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4` | MATCH |
| Phase2A | `c655c8bba771fe66d0b85ba201af9486353b15b6` | 68,491 | `33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26` | MATCH |
| Phase0B | `b733127b8658f16cc9ab9b4014d5cb537ddab45c` | 27,282 | `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0` | MATCH |
| q16 | `f2b3dd1d17e991dd7b971ad4535692b8c01def4f` | 1,384 | `eb3b328e39bab4fa84a301e20dd4a99721044c06aafa4f9c0f221da65faa386a` | MATCH |
| Per-Clue English lock | `73a4ce6ec2fe3bb10e98b6b6b94f23b598898d8e` | 8,278 | `f7ab35be3758465d7eec2561d3c9f92f234f2cd7ebdc607dbf5db08038a8eefa` | MATCH |
| Per-Clue English freeze | `e83671d25453f68c0b6f882fc15cf777a72bf731` | 4,824 | `43db27da19e7b928fcdf266bc8beaba1c947288565c033c44761804a152ba963` | MATCH |
| Human-reviewed fixture | `be13ae1f8005c32dfa70c49a6b73dbe346e1c8d2` | 289,674 | `a97708c0545295a0677fb9fde30f709d995e28c48c1dfc551e4508d97fa0c3b2` | MATCH |
| Human-reviewed manifest | `1772d2d504d6f038b83cec984e685f3ec76cc502` | 24,843 | `b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908` | MATCH |

```text
ALL_FROZEN_AUTHORITIES_UNCHANGED=true
```

## 11. Primary safety

Canonical `PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2` scan dùng exact regular
file bytes, link-target bytes, porcelain-v2 semantics và racy-file rejection.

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

## 12. Findings và verdict

Known Windows checkout EOL hygiene P2 vẫn mở. Exact-LF Git-object bytes và tests
PASS; `.gitattributes` không đổi trong review này.

```text
FINDING_COUNT=1
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=1
OPEN_FINDINGS=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL

PHASE_2B_IMPLEMENTATION_STATUS=INDEPENDENTLY_VERIFIED_PENDING_SEMANTIC_REPLAY_AND_PROMOTION_GATES
PHASE_2B_IMPLEMENTATION_INDEPENDENTLY_REVIEWED=true
PHASE_2B_REMEDIATION_INDEPENDENTLY_REVIEWED=true
PHASE_2B_OPEN_REVIEW_P1_COUNT=0
CURRENT_ACTIVE_PHASE=PHASE_2B_SEMANTIC_REPLAY_AND_PROMOTION_PREP
NEXT_ACTION=RUN_PHASE_2B_SEMANTIC_REPLAY_AND_PERFORMANCE_PROMOTION_GATES
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
```

Không semantic replay, performance promotion, enable Search V2, Phase 3, push
hoặc merge được thực hiện trong review này.

SEARCH V2 PHASE 2B CAPACITY OWNERSHIP INDEPENDENTLY VERIFIED — READY FOR SEMANTIC REPLAY AND PROMOTION GATES
