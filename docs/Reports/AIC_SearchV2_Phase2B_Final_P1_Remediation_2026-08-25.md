# AIC Search V2 — Phase 2B Final P1 Remediation

Ngày remediation: `2026-08-25`

## 1. Exact base và phạm vi

Session bắt đầu từ exact docs-only independent-review checkpoint và giữ nguyên
direct-parent lineage:

```text
FINAL_P1_REMEDIATION_BASE_SHA=a9e9359255e873df4f23ed026341f589faab7c85
DIRECT_PARENT_SHA=10a7494dcef511f44c1eb961b3d0a85e62ff4684
WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase2b-final-p1-remediation
BRANCH=codex/search-v2-phase2b-final-p1-remediation
HEAD_AT_START=a9e9359255e873df4f23ed026341f589faab7c85
HEAD_AT_START_EXACT=true
LINEAGE_VALID=true
LATEST_INDEPENDENT_REVIEW_EXACT=true
```

Primary checkout chỉ được đọc. Không reset, rebase, merge, stash, clean, amend,
push, promotion, semantic replay, default enable, Phase 3 hoặc authority edit.

## 2. Latest independent-review finding

Đã đọc đầy đủ:

- `docs/Reports/AIC_SearchV2_Phase2B_Runtime_Remediation_Independent_Review_2026-08-25.md`;
- `docs/Reports/AIC_SearchV2_Phase2B_Runtime_Remediation_2026-08-25.md`;
- `docs/Plans/AIC_SearchV2_Working_State.md`.

Review tại remediation HEAD `10a7494dcef511f44c1eb961b3d0a85e62ff4684`
đóng P1-002/P1-003 nhưng giữ `P2B-IR-P1-001` mở: `_invoke_channel`
acquire native admission trước khi gọi constructor `ThreadPoolExecutor`, trong
khi constructor nằm ngoài cleanup region. Constructor raise làm mất slot vĩnh
viễn.

## 3. Pre-fix reproduction

Probe chạy trước mọi edit, thay module-local executor constructor bằng raising
stub deterministic và thay admission bằng cap 1:

```text
FIRST_EXCEPTION=OSError:deterministic executor construction failure
PRE_FIX_CAPACITY_BEFORE_FAILURE=1
PRE_FIX_IN_FLIGHT_BEFORE_FAILURE=0
PRE_FIX_CAPACITY_AFTER_FAILURE=0
PRE_FIX_IN_FLIGHT_AFTER_FAILURE=1
SUBSEQUENT_EXCEPTION=SearchV2NativeCapacityExhausted
EXECUTOR_CONSTRUCTOR_FAILURE_REPRODUCED=true
SUBSEQUENT_REQUEST_BLOCKED_BY_LEAK=true
```

Probe khôi phục module globals sau khi ghi evidence; không để state probe tồn tại
trong process khác.

## 4. Ownership root cause

Lifecycle cũ là:

```text
acquire slot
-> construct executor outside protected region
-> submit
-> register done callback
-> callback shutdown executor
-> callback release slot
```

Không có owner exception-safe ngay sau acquire. Constructor failure bỏ qua toàn
bộ release. Ngoài ra callback cũ gọi `shutdown()` trước `release()` mà không có
`finally`, nên một cleanup exception cũng có thể ngăn release.

## 5. Exact exception-safe fix

Production change duy nhất là
`backend/aic/search_v2/runtime.py::_invoke_channel`.

Sau acquire, hàm tạo một release-once lease cục bộ, được bảo vệ bởi lock. Trước
successful submission, caller-side setup giữ ownership. Constructor failure trả
slot ngay. Submit failure shutdown executor với `cancel_futures=true` và trả slot
trong `finally`.

Sau successful submit, native task wrapper giữ ownership tới completion. Wrapper
luôn shutdown executor rồi release trong nested `finally`, nên success, native
exception và executor-cleanup exception đều trả slot đúng một lần. Caller timeout
chỉ atomically abandon request và trả lỗi; không cancel future, không shutdown
executor và không release capacity.

Done callback và `future.add_done_callback(...)` được loại bỏ hoàn toàn. Vì vậy
không còn operation có thể raise giữa successful submit và callback ownership;
standard submitted task wrapper tự sở hữu cleanup. Nếu task chưa bắt đầu khi
caller timeout, nó vẫn được scheduled, quan sát `abandoned`, không gọi native
runner và release từ task finalizer.

```text
CAPACITY_OWNERSHIP_MODEL=LOCKED_RELEASE_ONCE_LEASE;CALLER_OWNS_BEFORE_SUBMIT;NATIVE_TASK_FINALIZER_OWNS_AFTER_SUBMIT
CALLER_TIMEOUT_DOES_NOT_RELEASE_CAPACITY_EARLY=true
CAPACITY_RELEASED_ONLY_AFTER_NATIVE_COMPLETION=true
CAPACITY_EXHAUSTION_SUBMITS_NATIVE_CALL=false
CAN_NATIVE_RETRIEVAL_CONTINUE_AFTER_CALLER_TIMEOUT=true
```

## 6. Executor-constructor failure regression

`test_executor_constructor_failure_recovers_capacity_without_progressive_leak`
forces 12 consecutive constructor failures at cap 1. Sau mỗi failure:

```text
IN_FLIGHT=0
RELEASE_DELTA_FOR_ADMITTED_CALL=1
```

Sau failure thứ 12, restore real executor và fresh native call PASS. Final
release count là 13 cho đúng 13 admitted calls.

```text
EXECUTOR_CONSTRUCTOR_FAILURE_CAPACITY_RECOVERY=PASS
REPEATED_CONSTRUCTOR_FAILURE_COUNT=12
MAX_IN_FLIGHT_AFTER_FAILURE=0
POST_FAILURE_SUCCESS_CALL=PASS
```

## 7. Executor-submit failure regression

`test_executor_submit_failure_cleans_up_and_recovers_capacity_exactly_once`
dùng executor construct thành công nhưng `submit()` raise. Probe xác nhận:

```text
EXECUTOR_SHUTDOWN_CALL=(wait=false,cancel_futures=true)
RELEASE_COUNT_AFTER_SUBMIT_FAILURE=1
IN_FLIGHT_AFTER_SUBMIT_FAILURE=0
FRESH_SUBSEQUENT_CALL=PASS
EXECUTOR_SUBMIT_FAILURE_CAPACITY_RECOVERY=PASS
```

## 8. Exactly-once release proof

`_CountingNativeWorkAdmission` instrument release count trên các lifecycle:

| Lifecycle | Admitted | Release trong caller-visible wait | Final release count |
|---|---:|---:|---:|
| success | 1 | N/A | 1 |
| native exception | 1 | N/A | 1 |
| constructor failure | 12 | N/A | 12, mỗi call đúng 1 |
| submit failure | 1 | N/A | 1 |
| executor cleanup failure | 1 | N/A | 1 |
| caller timeout, native còn chạy | 1 | 0 | 1 sau native completion |
| capacity rejection | 0 | 0 | 0 attributable to rejected call |

Cleanup-failure test làm native result hoàn tất rồi buộc executor shutdown raise;
capacity vẫn được trả trong inner `finally`, và fresh call sau đó PASS.

```text
CAPACITY_EXACTLY_ONCE_RELEASE_TEST=PASS
CAPACITY_LEAK_POSSIBLE=false
DOUBLE_RELEASE_POSSIBLE=false
```

## 9. Repeated failure leak stress

Constructor-failure stress dùng `K * 3 = 12` failures. Không có progressive
capacity shrink; `in_flight` trở lại zero sau từng failure, max in-flight sau
failure bằng zero và post-failure success PASS.

## 10. K+3 timeout regression

Existing hard-bound stress được rerun:

```text
K=4
REQUESTS=7
CALLER_TIMEOUTS=4
CAPACITY_REFUSALS=3
NATIVE_CALLS_STARTED=4
MAX_NATIVE_ACTIVE=4
IN_FLIGHT_WHILE_BLOCKED=4
CALLS_SUBMITTED_AFTER_EXHAUSTION=0
IN_FLIGHT_AFTER_NATIVE_COMPLETION=0
POST_STRESS_FRESH_CALL=PASS
LATE_RESULT_COMMITTED_COUNT=0
AUTO_RETRY_COUNT=0
K_PLUS_3_TIMEOUT_STRESS=PASS
```

## 11. Multi-wave regression

Targeted multi-wave test fill bốn slots, refuse sáu attempts khi full, release
đúng hai slots, rồi chỉ admit đúng hai trong ba attempts mới:

```text
WAVE1_STARTED=4
WHILE_FULL_REFUSED=6
AFTER_TWO_RELEASES_IN_FLIGHT=2
PARTIAL_WAVE_RESULTS=timeout,timeout,refused
PARTIAL_WAVE_STARTED=2
FINAL_IN_FLIGHT=0
POST_MULTI_WAVE_FRESH_CALL=PASS
MULTI_WAVE_TIMEOUT_STRESS=PASS
```

## 12. P1-002/P1-003 non-regression

Pre-edit closed-finding suite PASS `10/10`. Post-fix runtime, English authority
và service API suite PASS `159/159`.

```text
P1_002_REGRESSION=PASS
PINNED_TRANSLATOR_FALLBACK_SERIALIZED=true
MODEL_INITIALIZATION_COUNT=1
MAX_CONCURRENT_TRANSLATOR_INFERENCE=1
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
NETWORK_USED=false

P1_003_REGRESSION=PASS
Q17_PHASE2A_OCR_AUTHORIZED=true
Q17_NATIVE_OCR_CALL_COUNT=1
Q17_ACTUAL_OCR_USAGE_CALL_COUNT=1
Q17_REQUEST_STATUS=complete
OCR_UNAVAILABLE_NATIVE_CALL_COUNT=0
OCR_UNAVAILABLE_USAGE_CALL_COUNT=0
OCR_UNAVAILABLE_HAS_STOP_REASON=true
Q12_UNAUTHORIZED_OCR_CALL_COUNT=0
```

Không đổi `english_authority.py`, `service.py`, translator identity/config,
OCR authority hoặc legacy OFF behavior.

## 13. Test matrix và full backend

Tests authoritative chạy trong detached exact-LF clone của exact code commit
`3a39d88ab0e728f78a7a6ff822ecca6a018ca8ec`, dùng fresh process,
`PYTHONDONTWRITEBYTECODE=1`, disabled pytest cache và external writable TEMP/TMP.

```text
TARGETED_FINAL_P1_TESTS=PASS;9 passed
TARGETED_RUNTIME_TRANSLATOR_OCR=PASS;159 passed
PHASE2B_TARGETED_MATRIX=PASS;491 passed;2 skipped
FULL_BACKEND_TESTS=PASS;1748 passed;7 skipped;407 subtests passed
BACKEND_WARNING=faster-whisper is not installed
LINT=PASS;All checks passed
FORMAT_CHECK=PASS;266 files already formatted
DIFF_CHECK=PASS
```

Matrix giữ:

```text
RAW_BASELINE_INVOCATION_COUNT_REVIEW=PASS
OFF_PATH_REGRESSION=PASS
SEARCH_V2_OFF_PATH_EXECUTION=false
VISUAL_REGRESSION=PASS
VISUAL_ARM_ORDER=arm1(authoritative_en),arm2(authoritative_en),arm3(exact_vi)
VISUAL_ATOMICITY_REGRESSION=PASS
PHASE2A_CAP_PROPERTY_TESTS=PASS
PHASE2B_NATIVE_MAX_IN_FLIGHT=4
MAX_WAITING_NATIVE_TASKS=0
PRODUCTION_DEFAULTS_CHANGED=false
LEGACY_RANKING_CHANGED=false
SEARCH_V2_DEFAULT_ENABLED=false
```

## 14. Frozen-authority integrity

SHA-256 được tính trực tiếp từ Git blob bytes tại code commit:

| Authority | Git blob | SHA-256 | Result |
|---|---|---|---|
| Phase 1B | `9f5ad66aba4af30fcbdee8604ba99d9a877fbd39` | `bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11` | MATCH |
| Phase 1C | `3cdb9f9585ca328d94c7828eb77856252daa89f4` | `e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4` | MATCH |
| Phase 2A | `c655c8bba771fe66d0b85ba201af9486353b15b6` | `33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26` | MATCH |
| Phase 0B | `b733127b8658f16cc9ab9b4014d5cb537ddab45c` | `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0` | MATCH |
| q16 | `f2b3dd1d17e991dd7b971ad4535692b8c01def4f` | `eb3b328e39bab4fa84a301e20dd4a99721044c06aafa4f9c0f221da65faa386a` | MATCH |
| Per-Clue English lock | `73a4ce6ec2fe3bb10e98b6b6b94f23b598898d8e` | `f7ab35be3758465d7eec2561d3c9f92f234f2cd7ebdc607dbf5db08038a8eefa` | MATCH |
| Per-Clue English freeze | `e83671d25453f68c0b6f882fc15cf777a72bf731` | `43db27da19e7b928fcdf266bc8beaba1c947288565c033c44761804a152ba963` | MATCH |
| Per-Clue English fixture | `be13ae1f8005c32dfa70c49a6b73dbe346e1c8d2` | `a97708c0545295a0677fb9fde30f709d995e28c48c1dfc551e4508d97fa0c3b2` | MATCH |
| Per-Clue English manifest | `1772d2d504d6f038b83cec984e685f3ec76cc502` | `b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908` | MATCH |

```text
ALL_FROZEN_AUTHORITIES_UNCHANGED=true
```

Known P2 `CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL` giữ nguyên; `.gitattributes`
không đổi. Exact-LF checkout của ba promoted fixtures khớp cả ba expected SHA.

## 15. Primary safety

Canonical `PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2`:

```text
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

## 16. Commits

Code/test commit:

```text
3a39d88ab0e728f78a7a6ff822ecca6a018ca8ec fix(aic): close native capacity ownership leak
```

Report/Working State commit là commit documentation kế tiếp chứa chính report
này; exact SHA được trả trong final handoff. Không amend, rebase, push hoặc merge.

## 17. Final self-remediation state

Đây là self-remediation PASS, chưa phải independent verification:

```text
PHASE_2B_IMPLEMENTATION_STATUS=FINAL_P1_REMEDIATED_PENDING_INDEPENDENT_REVIEW
PHASE_2B_IMPLEMENTATION_INDEPENDENTLY_REVIEWED=false
PHASE_2B_REMEDIATION_INDEPENDENTLY_REVIEWED=false
PHASE_2B_OPEN_REVIEW_P1_COUNT=0
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
P95_LATENCY_CEILING_MS=2812
PEAK_RSS_CEILING_MIB=4891
CURRENT_ACTIVE_PHASE=PHASE_2B_FINAL_P1_INDEPENDENT_REVIEW
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=1
OPEN_FINDINGS=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
```

## 18. Next action

```text
NEXT_ACTION=INDEPENDENT_REVIEW_PHASE_2B_FINAL_P1_CAPACITY_FIX
RECOMMENDATION=READY_FOR_INDEPENDENT_FINAL_P1_CAPACITY_REVIEW
```

Independent reviewer phải base chính xác trên final remediation HEAD trong
handoff, tập trung constructor failure, submit failure, exactly-once release,
K+3, multi-wave, P1-002/P1-003, Phase2B/full backend, frozen authorities và
primary safety. Chỉ review độc lập `BLOCKER=0`, `P0=0`, `P1=0` mới cho phép cân
nhắc session promotion riêng.

SEARCH V2 PHASE 2B FINAL P1 REMEDIATED — READY FOR INDEPENDENT CAPACITY-FIX REVIEW
