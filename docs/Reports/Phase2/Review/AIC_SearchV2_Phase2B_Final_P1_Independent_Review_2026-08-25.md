# AIC Search V2 — Phase 2B Final P1 Independent Review

Ngày review: `2026-08-25`

## Kết luận

Independent review **FAIL** tại exact base
`da82966d64e7c35a796f137d9904b747c8e59b68`.

Fix cuối đã đóng đúng hai nhánh được nêu tên: 12 lỗi constructor executor liên
tiếp và lỗi `submit()` đều trả capacity chính xác; success, native exception,
cleanup exception, timeout, refusal, K+3, multi-wave và mixed stress cũng PASS.
P1-002/P1-003 không regression; Phase2B matrix và full backend đều PASS.

Tuy nhiên `P2B-IR-P1-001` chưa thể đóng. `_invoke_channel` acquire native slot ở
`runtime.py:299`, sau đó mới tạo `threading.Lock()` cho release-once lease ở
`runtime.py:304`; cleanup `try` chỉ bắt đầu ở `runtime.py:331`. Vì vậy failure
trong chính lease setup xảy ra sau acquire nhưng trước mọi release guard. Probe
độc lập cap 1 buộc lock constructor raise, quan sát `in_flight=1`, và fresh call
kế tiếp bị `SearchV2NativeCapacityExhausted`. Đây vẫn là permanent capacity
shrink cùng impact với root cause ban đầu, chỉ chuyển sang một setup branch hẹp
hơn.

```text
REVIEW_BASE_SHA=da82966d64e7c35a796f137d9904b747c8e59b68
P1_001_STATUS=OPEN
P1_002_STATUS=CLOSED
P1_003_STATUS=CLOSED
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=1
P2_COUNT=1
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
```

## 1. Exact base, worktree và lineage

```text
REVIEW_WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase2b-final-p1-independent-review
REVIEW_BRANCH=codex/search-v2-phase2b-final-p1-independent-review
HEAD_AT_START=da82966d64e7c35a796f137d9904b747c8e59b68
HEAD_AT_START_EXACT=true
STATUS_AT_START=CLEAN
```

Direct-parent tail được xác minh bằng Git object:

```text
10a7494dcef511f44c1eb961b3d0a85e62ff4684
-> a9e9359255e873df4f23ed026341f589faab7c85
-> 3a39d88ab0e728f78a7a6ff822ecca6a018ca8ec
-> da82966d64e7c35a796f137d9904b747c8e59b68

LINEAGE_VALID=true
```

Earlier Phase2B tail từ per-clue English human lock qua implementation,
independent review và ba remediation commit vẫn là direct-parent chain, không có
rewrite hoặc merge chen giữa.

## 2. Exact diff inventory

Exact diff:
`a9e9359255e873df4f23ed026341f589faab7c85..da82966d64e7c35a796f137d9904b747c8e59b68`.

| Path | Loại | Review |
|---|---|---|
| `backend/aic/search_v2/runtime.py` | modified | release-once ownership trong `_invoke_channel` |
| `tests/test_aic_search_v2_runtime.py` | modified | constructor/submit/cleanup/exactly-once/K+3/multi-wave regressions |
| `docs/Reports/AIC_SearchV2_Phase2B_Final_P1_Remediation_2026-08-25.md` | added | self-remediation report |
| `docs/Plans/AIC_SearchV2_Working_State.md` | modified | pending-review handoff |

Không có change ở service, translator, authority, data, frontend, ranking,
`.gitattributes`, Phase2A planner hoặc default flag.

```text
REMEDIATION_DIFF_SCOPE_VALID=true
PRODUCTION_CHANGE_SCOPE=backend/aic/search_v2/runtime.py::_invoke_channel only
```

## 3. Original leak và required evidence

Đã đọc đầy đủ:

- failed review
  `docs/Reports/AIC_SearchV2_Phase2B_Runtime_Remediation_Independent_Review_2026-08-25.md`;
- final remediation report
  `docs/Reports/AIC_SearchV2_Phase2B_Final_P1_Remediation_2026-08-25.md`;
- `docs/Plans/AIC_SearchV2_Working_State.md`.

Failed review trước chứng minh cap 1 đổi từ available 1 xuống 0 khi executor
constructor raise; `in_flight` giữ ở 1 và fresh request bị refuse. Với K=4, bốn
failure có thể exhaust toàn bộ Search V2 native capacity đến process restart.

## 4. Static ownership review

Implementation hiện tại dùng một boolean release-once bảo vệ bởi lock:

```text
PHASE2B_NATIVE_MAX_IN_FLIGHT=4
MAX_WAITING_NATIVE_TASKS=0
INTENDED_CAPACITY_OWNERSHIP_MODEL=LOCKED_RELEASE_ONCE_LEASE;CALLER_BEFORE_SUBMIT;NATIVE_TASK_FINALIZER_AFTER_SUBMIT
```

Các nhánh sau đúng:

- executor constructor failure sau khi lease đã được tạo: caller release một lần;
- `submit()` failure trước Future owner: shutdown `cancel_futures=true`, rồi
  release trong `finally`;
- successful submit: task wrapper release trong nested `finally` sau runner;
- success/native exception/cleanup exception: release một lần;
- caller timeout chỉ abandon request, không cancel/shutdown/release sớm;
- capacity refusal trước acquire không release và không gọi runner;
- callback ownership cũ đã bị loại bỏ, nên không còn callback-registration gap.

Nhưng acquisition chưa có exception-safe owner ngay lập tức. Các operation tạo
lease (`threading.Lock()` và closure setup) nằm sau acquire và trước protected
`try`. Nếu setup raise, không nhánh nào gọi `admission.release()`.

```text
CAPACITY_LEAK_POSSIBLE=true
DOUBLE_RELEASE_POSSIBLE=false
OWNERSHIP_TRANSFER_RACE_FOUND=false
```

## 5. Independent constructor-failure probe

Probe tạm độc lập, không import test helper, thay module-local executor
constructor bằng raising stub, dùng cap 1 và lặp 12 lần. Sau mỗi failure:

```text
IN_FLIGHT_AFTER_FAILURE=0
RELEASE_DELTA=1
```

Restore executor thật rồi fresh native call PASS.

```text
EXECUTOR_CONSTRUCTOR_FAILURE_INDEPENDENT_TEST=PASS
CONSTRUCTOR_FAILURE_ITERATIONS=12
MAX_IN_FLIGHT_AFTER_CONSTRUCTOR_FAILURE=0
POST_CONSTRUCTOR_FAILURE_SUCCESS=PASS
```

## 6. Independent submit-failure probe

Executor giả construct thành công nhưng `submit()` raise trước khi tạo Future.
Kết quả:

```text
SHUTDOWN_CALL=(wait=false,cancel_futures=true)
RELEASE_DELTA=1
IN_FLIGHT_AFTER_FAILURE=0
SURVIVING_WORKER_COUNT=0
FRESH_NATIVE_CALL=PASS
EXECUTOR_SUBMIT_FAILURE_INDEPENDENT_TEST=PASS
```

## 7. Exactly-once release proof

Counting admission độc lập cho kết quả:

| Lifecycle | Admitted | Release khi caller trả về | Final release |
|---|---:|---:|---:|
| success | 1 | 1 | 1 |
| native exception | 1 | 1 | 1 |
| executor constructor failure | 12 | 12 | 12 |
| executor submit failure | 1 | 1 | 1 |
| cleanup/shutdown failure | 1 | 1 | 1 |
| caller timeout, native còn chạy | 1 | 0 | 1 sau native completion |
| capacity refusal | 0 | 0 | 0 |
| **release-lease setup failure** | **1** | **0** | **0** |

Bảy lifecycle được self-test liệt kê đều đúng, nhưng required invariant “mỗi
admitted call release đúng một lần” vẫn FAIL vì setup failure release zero.

```text
CAPACITY_EXACTLY_ONCE_RELEASE_INDEPENDENT_TEST=FAIL
```

## 8. New deterministic lease-setup reproduction

Probe tạo request và admission cap 1 trước, sau đó buộc module-local
`threading.Lock()` raise đúng tại `release_lock = threading.Lock()` sau admission:

```text
FIRST_EXCEPTION=OSError:independent release-lease setup failure
IN_FLIGHT_AFTER_LEASE_SETUP_FAILURE=1
FRESH_CALL_EXCEPTION=SearchV2NativeCapacityExhausted
FINAL_IN_FLIGHT=1
RELEASE_LEASE_SETUP_FAILURE_LEAK_REPRODUCED=true
```

Đây không phải false positive từ Windows EOL, test oracle hoặc report. Nó chạy
trực tiếp production `_invoke_channel` ở exact reviewed code.

## 9. Ownership-transfer race review

Sau successful `submit`, cleanup nằm trong chính submitted wrapper; caller
timeout không gọi release. Release lock được nhả trước khi lấy admission lock,
nên không có nested lock-order inversion. Không thấy window callback/caller
double-release hoặc no-owner sau successful submit.

```text
OWNERSHIP_TRANSFER_RACE_FOUND=false
```

Finding nằm trước transfer: lease chưa được xây xong ngay sau acquire.

## 10. Timeout regression

Probe độc lập giữ native runner qua caller deadline:

```text
CALLER_TIMEOUT_RELEASES_CAPACITY_EARLY=false
IN_FLIGHT_WHILE_NATIVE_RUNNING=1
RELEASE_COUNT_WHILE_NATIVE_RUNNING=0
RELEASE_COUNT_AFTER_NATIVE_COMPLETION=1
NATIVE_WORK_CAN_CONTINUE_AFTER_CALLER_TIMEOUT=true
LATE_RESULT_COMMIT_COUNT=0
AUTO_RETRY_COUNT=0
```

Targeted runtime tests cũng xác minh late results không được commit vào response
và không retry.

## 11. K+3 independent stress

Actual K=4, bốn native jobs outlive caller timeout; ba attempt dư bị refuse.

```text
NATIVE_STARTED=4
CALLER_TIMEOUTS=4
MAX_ACTIVE=4
EXCESS_ADMITTED=0
EXCESS_QUEUED=0
CAPACITY_REFUSALS=3
IN_FLIGHT_AFTER_RELEASE=0
POST_STRESS_FRESH_REQUEST=PASS
K_PLUS_3_INDEPENDENT_STRESS=PASS
```

## 12. Multi-wave independent stress

Wave 1 fill bốn slot; ba attempt khi full đều refuse. Release đúng hai worker,
sau đó ba attempt mới cho kết quả `timeout,timeout,refused`. Release toàn bộ trả
in-flight về zero và fresh call PASS.

```text
AFTER_TWO_RELEASES_IN_FLIGHT=2
PARTIAL_WAVE_STARTED=2
FINAL_IN_FLIGHT=0
MULTI_WAVE_INDEPENDENT_STRESS=PASS
```

## 13. Mixed failure/timeout stress

Cùng một admission cap 4 được tái sử dụng qua constructor failure, submit
failure, success, native exception, timed-out workers, capacity refusals và
multi-wave reuse.

```text
ACQUIRE_COUNT=11
RELEASE_COUNT=11
MIN_OBSERVED_NATIVE_IN_FLIGHT=0
MAX_OBSERVED_NATIVE_IN_FLIGHT=4
FINAL_NATIVE_IN_FLIGHT=0
POST_MIXED_STRESS_FRESH_REQUEST=PASS
MIXED_FAILURE_TIMEOUT_CAPACITY_STRESS=PASS
```

Probe này cover các runtime branches sau khi lease setup thành công; reproduction
ở mục 8 chứng minh branch còn thiếu.

## 14. Deadlock và lock order

Release-once lock không được giữ trong `admission.release()`. Native admission
zero-wait; task shutdown dùng `wait=false`. Translator authority/fallback được
resolve trước native execution loop, và translator capacity không nest native
admission. Service `_load_lock` được nhả trước sidecar runtime; không thấy reverse
order từ service/translator về release lease.

```text
DEADLOCK_OBSERVED=false
LOCK_ORDER_DEADLOCK_RISK=NONE
LIVE_PROBE_NATIVE_WORKERS_AFTER_COMPLETION=0
```

## 15. P1-001 verdict

Constructor/submit sub-fixes PASS, nhưng closure contract yêu cầu cả
`CAPACITY_LEAK_POSSIBLE=false` và exactly-once cho mọi admitted call. Hai điều đó
không đạt.

```text
P1_001_STATUS=OPEN
P1_001_SEVERITY=P1
```

## 16. P1-002 non-regression

Static architecture vẫn là một service-scoped executor worker, admission cap 2
và tối đa một waiting task. Exact-LF runtime/translator/OCR suite PASS 159/159;
full Phase2B matrix và full backend cũng PASS.

```text
PINNED_TRANSLATOR_FALLBACK_SERIALIZED=true
MODEL_INITIALIZATION_COUNT=1
MAX_CONCURRENT_TRANSLATOR_INFERENCE=1
MAX_TRANSLATOR_ADMITTED=2
MAX_TRANSLATOR_WAITING=1
TRANSLATOR_WAIT_DEADLINE_BOUNDED=true
CURRENT_YEAR_BINDINGS=41/41
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
NETWORK_USED=false
P1_002_STATUS=CLOSED
P1_002_REGRESSION=PASS
```

## 17. P1-003 non-regression

Real q17 Phase2A plan vẫn authorizes một required OCR-B item top-K 300. Native
success là 1 call/1 usage/`complete`. Index unavailable trước native boundary là
0 call/0 usage/explicit reason. q12 không có authorized OCR work và gọi zero.

```text
Q17_NATIVE_OCR_CALL_COUNT=1
Q17_ACTUAL_OCR_USAGE_CALL_COUNT=1
Q17_STATUS=complete
OCR_UNAVAILABLE_NATIVE_CALL_COUNT=0
OCR_UNAVAILABLE_USAGE_CALL_COUNT=0
Q12_UNAUTHORIZED_OCR_CALL_COUNT=0
P1_003_STATUS=CLOSED
P1_003_REGRESSION=PASS
```

## 18. OFF path, raw baseline và production behavior

Search V2 vẫn opt-in; API model default là false. Diff không thay service,
ranking, raw baseline hoặc frontend. Exact-LF tests giữ một raw-baseline
invocation, không sidecar execution khi OFF, và response production order không
bị thay.

```text
RAW_BASELINE_INVOCATION_REVIEW=PASS
OFF_PATH_REGRESSION=PASS
SEARCH_V2_OFF_PATH_EXECUTION=false
PRODUCTION_DEFAULTS_CHANGED=false
LEGACY_RANKING_CHANGED=false
PRODUCTION_ORDER_REPLACED=false
SEARCH_V2_DEFAULT_ENABLED=false
FRONTEND_CHANGED=false
```

## 19. Phase2A, visual, OCR, ASR và Phase3 boundary

```text
VISUAL_ARM_ORDER=arm1(authoritative_en),arm2(authoritative_en),arm3(exact_vi)
VISUAL_ATOMICITY_UNCHANGED=true
VISUAL_REGRESSION=PASS
PHASE2A_CAP_PROPERTY_REVIEW=PASS
OCR_B_REUSES_T3_2=true
OCR_ONE_TO_MANY_PRESERVED=true
ASR_RUNTIME_IMPLEMENTED=false
ASR_RUNTIME_CALL_COUNT=0
PHASE3_FUSION_IMPLEMENTED=false
```

## 20. Frozen authority proof

SHA-256 được tính trực tiếp từ exact `HEAD` Git-object bytes; `git ls-tree`
đồng thời xác nhận từng blob ở đúng path.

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

## 21. Targeted and full test results

Authoritative tests chạy fresh process ở detached exact-LF clone của exact base,
`PYTHONDONTWRITEBYTECODE=1`, pytest cache disabled và external TEMP/TMP.

```text
TARGETED_FINAL_P1_REVIEW_TESTS=PASS;9 passed
TARGETED_RUNTIME_TRANSLATOR_OCR=PASS;159 passed
PHASE2B_TARGETED_MATRIX=PASS;491 passed;2 skipped
FULL_BACKEND_TESTS=PASS;1748 passed;7 skipped;407 subtests passed
BACKEND_WARNING=faster-whisper is not installed
```

## 22. Static checks

```text
LINT=PASS;All checks passed
FORMAT_CHECK=PASS;266 files already formatted
DIFF_CHECK=PASS;exact remediation range and review docs
```

## 23. Windows EOL P2

Default Windows checkout của exact same HEAD tái hiện đúng ba known failures:
Phase1B promoted fixture hash, Phase1C promoted fixture hash và Phase2A LF-byte
reconstruction. Ba test tương ứng PASS 3/3 ở exact-LF checkout; full exact-LF
matrix PASS 491/491 với hai skip. `.gitattributes` không đổi và không có EOL
failure mới.

```text
CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL=OPEN_P2
```

## 24. Primary safety

Canonical `PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2` scan trước/sau dùng exact
regular-file bytes, link targets, porcelain-v2 status và racy-file rejection.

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

## 25. Findings

### P2B-IR-P1-001 — OPEN / P1

```text
ID=P2B-IR-P1-001
SEVERITY=P1
PATH=backend/aic/search_v2/runtime.py
SYMBOL=_invoke_channel
CONTRACT=Every admitted native slot has an exception-safe owner immediately after acquire and releases exactly once
EVIDENCE=release_lock construction and closure setup occur after acquire but before protected try
REPRODUCTION=cap 1; release-lock constructor raises; in_flight remains 1; fresh call refused
IMPACT=Permanent capacity shrink; repeated failures can exhaust all four native slots until process restart
REMEDIATION_REQUIRED=Create the lease/guard before acquire or protect every post-acquire setup instruction; add a deterministic lease-setup-failure regression
```

### CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL — OPEN / P2

```text
ID=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
SEVERITY=P2
CONTRACT=Exact-byte fixture portability on Windows
EVIDENCE=default checkout exact three CRLF failures; same HEAD exact-LF 3/3 and full matrix PASS
REMEDIATION_REQUIRED=Separate narrow EOL task; do not alter frozen bytes here
```

```text
FINDING_COUNT=2
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=1
P2_COUNT=1
OPEN_FINDINGS=P2B-IR-P1-001;CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
```

## 26. Final state and verdict

```text
PHASE_2B_IMPLEMENTATION_STATUS=INDEPENDENT_FINAL_P1_REVIEW_FAILED_REMEDIATION_REQUIRED
PHASE_2B_IMPLEMENTATION_INDEPENDENTLY_REVIEWED=false
PHASE_2B_REMEDIATION_INDEPENDENTLY_REVIEWED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
CURRENT_ACTIVE_PHASE=PHASE_2B_IMPLEMENTATION_REMEDIATION
NEXT_ACTION=REMEDIATE_PHASE_2B_REMAINING_INDEPENDENT_FINDINGS
```

## 27. Next action and hard stop

Remediate only the post-acquire lease-setup gap from this docs-only review
checkpoint, then open another exact-base independent review. Không chạy semantic
replay, P95/RSS promotion, không bật Search V2, không đổi K, translator, OCR,
Phase2A, authority, ranking, `.gitattributes`, ASR hoặc Phase3.

Exact docs-only review commit không thể tự nhúng SHA của chính nó; SHA được trả
trong final handoff.

SEARCH V2 PHASE 2B FINAL CAPACITY FIX INDEPENDENT REVIEW FAILED — REMEDIATION REQUIRED
