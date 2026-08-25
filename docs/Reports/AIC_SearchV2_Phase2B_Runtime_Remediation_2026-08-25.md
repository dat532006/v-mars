# AIC Search V2 — Phase 2B Runtime Remediation

Ngày remediation: `2026-08-25`

## 1. Kết luận và phạm vi

Ba P1 của independent review đã được tái hiện trên exact checkpoint chưa sửa,
được remediation bằng thay đổi hẹp và đã qua self-test. Trạng thái đúng sau
session này là `REMEDIATED_PENDING_INDEPENDENT_REVIEW`, không phải independently
verified và không phải runtime GO.

```text
REMEDIATION_BASE_SHA=b3feaa745c4ecf11f4ec6b6dd241aabd550e6d1d
REMEDIATION_WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase2b-remediation
REMEDIATION_BRANCH=codex/search-v2-phase2b-remediation
HEAD_AT_START=b3feaa745c4ecf11f4ec6b6dd241aabd550e6d1d
UPSTREAM=NONE
HEAD_AT_START_EXACT=true
LINEAGE_VALID=true
INDEPENDENT_REVIEW_CHECKPOINT_EXACT=true
```

Không chạy semantic replay, performance promotion hoặc benchmark P95/RSS chính
thức. Search V2 vẫn opt-in; không thay production ranking/default, không triển
khai ASR runtime hoặc Phase 3, không push và không merge.

## 2. Exact lineage và authority preflight

Direct-parent lineage được xác minh:

```text
096f7fa45db919e9c4953ae30c1758c5c7bb0339
-> 912fe41fcbb15559b45ac8e29e5fe8178e47e125
-> 6cc3b74c1251c4c90dc0d3b771ac7bc6b92c4846
-> f5a5f061fd8cbf0f633646ba87dcd6bbaff011de
-> b3feaa745c4ecf11f4ec6b6dd241aabd550e6d1d
```

Pre-edit authority validation:

- Per-Clue English loader: 41 bindings, freeze canonical digest
  `1d479b2581422c69eccbdcd2a712e96e3829c20264bdd50167b43c746e395823`.
- Phase 2A profile: `P2A-PROFILE-SAFE-CANDIDATE-V1`, digest
  `035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756`.
- q16: `n_events=3`, three exact E-lines.
- Exact pre-edit authority tests: `14 passed`.

```text
PER_CLUE_ENGLISH_AUTHORITY_EXACT=true
PHASE2A_AUTHORITY_EXACT=true
Q16_AUTHORITY_EXACT=true
```

## 3. Independent-review findings và reproduction trước fix

### P2B-IR-P1-001

Path/symbol: `backend/aic/search_v2/runtime.py::_invoke_channel`.

Root cause: mỗi adapter tạo một `ThreadPoolExecutor(max_workers=1)` riêng; caller
timeout gọi `cancel()`/`shutdown(wait=False)`, nhưng native function đã chạy thì
không bị dừng. Không có admission cap toàn cục, vì vậy timeout lặp lại tạo worker
và native work sống sót không giới hạn.

Deterministic pre-fix probe:

```text
timeouts=9
native_started_before_release=9
native_active_before_release=9
live_worker_threads=9
max_native_active=9
completed_before_release=0
completed_after_release=9
P1_001_REPRODUCED=true
```

Contract bị vi phạm: caller-visible deadline không đồng nghĩa với bounded
resource envelope; work sống sót có thể vượt planned resource use.

### P2B-IR-P1-002

Path/symbol:
`backend/aic/search_v2/english_authority.py::PinnedLocalVinaiFallback.__call__`.

Root cause: shared fallback kiểm tra `_translator is None`, khởi tạo model và gọi
`translate()` không có concurrency guard, trong khi `VinaiTranslator` tuyên bố
không thread-safe.

Deterministic pre-fix probe với 6 concurrent first-use calls:

```text
model_initialization_count=6
max_concurrent_translator_calls=6
result_count=6
P1_002_REPRODUCED=true
```

Contract bị vi phạm: lazy load/inference không serialized, có thể race và nhân
RAM/model state.

### P2B-IR-P1-003

Path/symbol: `backend/aic/service.py::_search_v2_ocr_channel` và
`backend/aic/search_v2/runtime.py::execute_search_v2_runtime`.

Root cause: Phase 2A đã authorize q17 OCR-B nhưng adapter áp lại legacy
`is_text_bearing_query`; runtime đồng thời tăng usage trước khi biết
`OcrIndex.search` có thực sự được gọi.

Real q17 pre-fix probe:

```text
plan_state=authorized
plan_top_k=300
legacy_text_gate=false
native_ocr_calls=0
accounted_ocr_calls=1
status=complete
stop_reasons=[]
P1_003_REPRODUCED=true
```

Contract bị vi phạm: `ExecutionPlanEnvelopeV1` không còn là execution authority,
usage/status không phản ánh native execution thực tế.

## 4. P1-001 — bounded native execution

Implementation thêm admission controller toàn cục với safety cap nhỏ:

```text
PHASE2B_NATIVE_MAX_IN_FLIGHT=4
SOURCE_OF_VALUE=explicit Phase2B implementation resource-safety cap
MAX_WAITING_NATIVE_TASKS=0
```

`K=4` là operational cap, không thay hoặc sao chép Phase 2A per-request budget.
Mỗi native task phải acquire non-blocking slot trước khi executor/thread được
tạo. Mỗi admitted executor có đúng một worker và đúng một task, vì vậy không có
shared submission queue. Khi đủ 4 slot, call mới bị từ chối trước submission với
`NATIVE_CAPACITY_EXHAUSTED` và actual call count bằng 0.

Slot chỉ được callback release sau khi future thực sự done. Caller timeout đánh
dấu request abandoned, không release slot, không retry và không đọc late result.
Callback hoàn tất chỉ shutdown executor và release admission; nó không giữ hoặc
commit candidate/evidence/usage/stop reason của request.

Native code không bị hard-kill và có thể tiếp tục sau caller timeout. Điều này
được chấp nhận vì live native work bị chặn cứng ở `K=4`, queue bằng 0 và late
result bị bỏ.

## 5. P1-001 stress và request isolation

Deterministic K+3 test:

```text
K=4
requests=7
timeout_started_calls=4
capacity_refusals=3
calls_submitted_after_capacity_exhaustion=0
max_observed_native_in_flight=4
native_in_flight_while_timed_out_workers_blocked=4
late_result_committed_count=0
auto_retry_count=0
native_in_flight_after_release=0
post_stress_fresh_request=PASS
```

Thread assertion chỉ đếm `aic-search-v2_` native workers và giữ count không vượt
4. Repeated timeout không tạo thêm worker khi capacity đã đầy. Result payload
sống muộn cũng bị giới hạn bởi cùng K; không có unbounded retained result set.
Đây là correctness/resource stress bằng mock, không phải promotion RSS benchmark.

Concurrent two-request test dùng shared resolver nhưng khẳng định candidate,
evidence `query_id`, frame identity, usage và stop reasons hoàn toàn tách biệt.

```text
K_PLUS_3_TIMEOUT_STRESS=PASS
POST_STRESS_RECOVERY=PASS
P1_001_RESOURCE_STRESS_TEST=PASS
CROSS_REQUEST_RESULT_CONTAMINATION=false
P1_001_REMEDIATED=true
```

## 6. P1-002 — serialized pinned translator fallback

Pinned fallback nay dùng một dedicated single-worker executor. Admission tối đa
2 gồm một active task và tối đa một queued task:

```text
PHASE2B_TRANSLATOR_MAX_IN_FLIGHT=2
PHASE2B_TRANSLATOR_MAX_WAITING_TASKS=1
CONCURRENT_TRANSLATOR_INFERENCE_MAX=1
CONCURRENT_MODEL_LOAD_MAX=1
```

Executor duy nhất serialized cả lazy initialization và inference trên shared
translator. Caller thứ ba bị từ chối ngay thay vì tạo unbounded waiter. Queued
caller dùng remaining total deadline; queued future hết deadline được cancel
trước inference. Nếu running inference hết deadline, caller fail closed nhưng
capacity chỉ release khi translator thực sự trả về, và late translation bị bỏ.

Runtime bắt đầu total deadline trước authority resolution và chuyển exact
monotonic deadline vào production pinned fallback. Frozen lookup vẫn return trước
fallback branch, không submit executor và không chạm synchronization path.

Concurrency/deadline tests:

- hai admitted concurrent unseen clues đều thành công với exact
  `PINNED_TRANSLATOR_FALLBACK` provenance;
- model initialization count `1`, max inference concurrency `1`;
- max observed admitted translator tasks `2`;
- một queued caller hết deadline trong bounded time; một caller thừa bị từ chối
  dưới `0.1 s`; canceled queued translation không chạy muộn;
- 41/41 current-year bindings gọi translator `0` lần;
- snapshot lookup giữ exact revision và `local_files_only=true`.

```text
PINNED_TRANSLATOR_FALLBACK_SERIALIZED=true
TRANSLATOR_WAIT_DEADLINE_BOUNDED=true
CURRENT_YEAR_FROZEN_BINDING_RESOLUTION=41/41 PASS
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
NETWORK_USED=false
FUZZY_CACHE_IMPLEMENTED=false
FULL_QUERY_ENGLISH_REUSED_PER_CLUE=false
P1_002_REMEDIATED=true
```

## 7. P1-003 — Phase 2A OCR authority và exact accounting

Search V2 OCR adapter không còn gọi legacy text-bearing heuristic. Legacy OCR
path trong `AicSearchService.search(..., enable_ocr=...)` vẫn giữ gate cũ; chỉ
adapter của Phase 2B tuân trực tiếp work item đã được Phase 2A authorize.

Một atomic native-call lifecycle phân biệt:

- executor/adaptor task được admitted;
- exact `OcrIndex.search` boundary đã bắt đầu;
- caller đã abandon trước boundary.

Adapter resolve `ocr_query_text` và OCR index trước boundary. Nếu index không có,
runtime trả `OCR_INDEX_UNAVAILABLE`, actual OCR count `0`. Ngay trước
`index.search`, adapter atomically mark native start; nếu caller đã timeout thì
search không được bắt đầu muộn. Timeout/error sau marker giữ actual count `1`.

q17 exact evidence:

```text
Q17_PHASE2A_OCR_AUTHORIZED=true
Q17_OCR_PLAN_TOP_K=300
Q17_LEGACY_TEXT_GATE_RESULT=false
Q17_NATIVE_OCR_CALL_COUNT=1
Q17_ACTUAL_OCR_USAGE_CALL_COUNT=1
Q17_REQUEST_STATUS=complete
Q17_STOP_REASONS=[]
```

Failure/accounting matrix:

```text
OCR_UNAVAILABLE_NATIVE_CALL_COUNT=0
OCR_UNAVAILABLE_ACTUAL_USAGE_CALL_COUNT=0
OCR_UNAVAILABLE_STATUS=raw_only
OCR_UNAVAILABLE_STOP_REASON=OCR_INDEX_UNAVAILABLE
OCR_TIMEOUT_NATIVE_CALL_COUNT=1
OCR_TIMEOUT_ACTUAL_USAGE_CALL_COUNT=1
OCR_TIMEOUT_STATUS=raw_only
OCR_TIMEOUT_STOP_REASON=CHANNEL_TIMEOUT
OCR_ERROR_NATIVE_CALL_COUNT=1
OCR_ERROR_ACTUAL_USAGE_CALL_COUNT=1
OCR_ERROR_STATUS=raw_only
OCR_ERROR_STOP_REASON=CHANNEL_FAILURE
Q12_UNAUTHORIZED_OCR_CALL_COUNT=0
```

Required OCR failure áp dụng required failure semantics: trả `raw_only`, xóa
supplemental candidates/evidence đã stage và không báo false `complete`.
T3.2 `OcrIndex.search`, `(video_id,n)` source occurrence và one-to-many evidence
mapping vẫn được giữ nguyên.

```text
PHASE2A_AUTHORIZED_OCR_NOT_VETOED_BY_LEGACY_GATE=true
NO_FALSE_COMPLETE_STATUS=true
OCR_B_REUSES_T3_2=true
OCR_ONE_TO_MANY_PRESERVED=true
P1_003_REMEDIATED=true
```

## 8. Regression evidence

Tất cả test chạy trong clean process, cache disabled, dùng external writable
`TEMP/TMP`. Frozen JSONL được test trong detached exact-LF worktree của exact code
head để tránh known Windows CRLF P2.

Targeted matrix:

```text
486 passed, 2 skipped in 23.08s
```

Matrix bao gồm Phase 1A/1B/1C/2A, English authority, runtime, toàn bộ service API,
manifest/q16 và validator contracts.

Full backend:

```text
1743 passed, 7 skipped, 407 subtests passed, 1 warning in 135.22s
warning=pipelines/run_asr.py: faster-whisper is not installed
```

Static checks:

```text
python -m ruff check backend scripts pipelines tests
All checks passed!

python -m ruff format --check backend scripts pipelines tests
266 files already formatted

git diff --check
PASS
```

```text
RAW_BASELINE_INVOCATION_COUNT_TEST=PASS
OFF_PATH_REGRESSION=PASS
VISUAL_ARM_INPUT_CONTRACT=arm1=authoritative_en;arm2=authoritative_en;arm3=exact_vi
VISUAL_ATOMICITY_REGRESSION=PASS
PHASE2A_CAP_PROPERTY_TESTS=PASS
CALLER_VISIBLE_TOTAL_DEADLINE_BOUNDED=true
ASR_RUNTIME_IMPLEMENTED=false
ASR_RUNTIME_CALL_COUNT=0
PHASE3_FUSION_IMPLEMENTED=false
PRODUCTION_ORDER_REPLACED_BY_SEARCHV2=false
PRODUCTION_DEFAULTS_CHANGED=false
LEGACY_RANKING_CHANGED=false
SEARCH_V2_DEFAULT_ENABLED=false
```

## 9. Frozen authority integrity

Exact-LF frozen contract rerun: `307 passed`. Git-object SHA-256 revalidation:

| Authority | Git-object SHA-256 | Result |
|---|---|---|
| Phase 1B structure fixture | `bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11` | MATCH |
| Phase 1C intent fixture | `e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4` | MATCH |
| Phase 2A budget fixture | `33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26` | MATCH |
| Phase 0B reviewed manifest | `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0` | MATCH |
| q16 authority amendment | `eb3b328e39bab4fa84a301e20dd4a99721044c06aafa4f9c0f221da65faa386a` | MATCH |

Exact remediation implementation diff không chứa `data/`, frozen `docs/Plans`,
`tests/fixtures` hoặc `.gitattributes`.

```text
ALL_FROZEN_AUTHORITIES_UNCHANGED=true
```

## 10. Files changed và local commits

Implementation/test files:

- `backend/aic/search_v2/runtime.py`
- `backend/aic/search_v2/english_authority.py`
- `backend/aic/service.py`
- `tests/test_aic_search_v2_runtime.py`
- `tests/test_aic_search_v2_english_authority.py`
- `tests/test_aic_service_api.py`

Handoff files:

- `docs/Reports/AIC_SearchV2_Phase2B_Runtime_Remediation_2026-08-25.md`
- `docs/Plans/AIC_SearchV2_Working_State.md`

Local code commits:

```text
d43bda224cedd32b8dc90ab89a8ea5c2ab55195a fix(aic): bound Phase 2B native execution
fe43aa12a9982883e1235ee5effad5bde608f089 fix(aic): serialize pinned translator fallback
b219e4575502d217420c7c993123d4128dbac236 fix(aic): honor authorized OCR execution
```

Commit chứa report/Working State là documentation commit cuối của branch; exact
SHA được trả trong handoff sau khi commit được tạo. Không amend, rebase, push hoặc
merge.

## 11. Primary worktree safety

Canonical schema: `PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2`.

```text
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_SCAN_RACY_FILE_COUNT_BEFORE=0
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_SCAN_RACY_FILE_COUNT_AFTER=0
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_WORKTREE_CONTENT_WRITE_PERFORMED_BY_SESSION=false
```

## 12. Findings còn lại và phase gate

Ba P1 được self-classify là remediated trên code/test evidence, nhưng chưa có
independent remediation review. Known P2 không thuộc scope và giữ nguyên:
`CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL`.

```text
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=1
OPEN_FINDINGS=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
PHASE_2B_IMPLEMENTATION_STATUS=REMEDIATED_PENDING_INDEPENDENT_REVIEW
PHASE_2B_IMPLEMENTATION_INDEPENDENTLY_REVIEWED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
P95_LATENCY_CEILING_MS=2812
PEAK_RSS_CEILING_MIB=4891
```

Next action duy nhất:

```text
CURRENT_ACTIVE_PHASE=PHASE_2B_REMEDIATION_INDEPENDENT_REVIEW
NEXT_ACTION=INDEPENDENT_REVIEW_PHASE_2B_RUNTIME_REMEDIATION
RECOMMENDATION=READY_FOR_INDEPENDENT_PHASE2B_REMEDIATION_REVIEW
```

Không được chạy promotion dựa trên self-test này. Independent reviewer phải base
exactly trên final remediation HEAD, rerun K+3/translator/q17/q12/full backend,
reverify OFF path, frozen authority và primary safety, rồi phân loại findings độc
lập.
