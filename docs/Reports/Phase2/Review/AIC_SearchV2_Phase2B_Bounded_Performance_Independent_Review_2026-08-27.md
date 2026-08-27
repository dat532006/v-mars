# AIC Search V2 — Phase 2B Bounded Performance Remediation — Independent Review

Ngày: 2026-08-27
Vai trò: Senior Independent Concurrency / Search Runtime Reviewer
Phạm vi: REVIEW ONLY — không sửa production/test, không remediate inline.

## 1. Exact review base

```text
IMPLEMENTATION_HEAD_FULL_SHA=1d6810903d0fde4b21c7956742b01e3556289ad7
IMPLEMENTATION_WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase2b-performance-remediation
IMPLEMENTATION_BRANCH=codex/search-v2-phase2b-performance-remediation
REMEDIATION_BASE=da0e7f1b94dbb624a1aaa4a6e7dcea1a64f9c09c

REVIEW_WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-bounded-performance-independent-review
REVIEW_BRANCH=codex/search-v2-bounded-performance-independent-review
HEAD_AT_START_EXACT=true
STATUS_AT_START=CLEAN
LINEAGE_VALID=true
```

`git rev-parse 1d68109` giải ra đúng full SHA trên. Range base→HEAD chứa đúng
sáu commit remediation, và base là ancestor của HEAD (`git merge-base
--is-ancestor` exit 0):

```text
27c6484 fix(aic): reuse bounded native worker slots
475bf8a perf(aic): reuse exact request-local embeddings
83e2bd1 test(aic): cover persistent workers and local reuse
bd6d4e3 docs(aic): record Phase 2B bounded performance remediation
956e447 docs(aic): record exact remediation commit SHAs
1d68109 docs(aic): record corpus-free semantic invariant recomputation
```

Không reset, clean, stash, rebase hay amend ở bất kỳ worktree nào.

## 2. Exact diff scope

```text
PRODUCTION  backend/aic/request_embeddings.py                 (A, 185 dòng)
PRODUCTION  backend/aic/search_v2/runtime.py                  (M, +349)
PRODUCTION  backend/aic/service.py                            (M, +46)
TEST        tests/test_aic_request_embeddings.py              (A, 605)
TEST        tests/test_aic_search_v2_persistent_workers.py    (A, 519)
TEST        tests/test_aic_search_v2_runtime.py               (M)
TEST        tests/test_aic_service_api.py                     (M)
DOCS        docs/Plans/AIC_SearchV2_Working_State.md          (M)
DOCS        docs/Reports/AIC_SearchV2_Phase2B_Bounded_Performance_Remediation_2026-08-26.md (A)
OTHER       (none)

REMEDIATION_DIFF_SCOPE_VALID=true
```

Không có thay đổi nào ngoài phạm vi A+B. `tests/fixtures/**` không bị đụng trong
range (xác minh bằng `git diff --name-only ... -- tests/fixtures/` → rỗng).

## 3. Persistent worker design

Đọc trực tiếp `backend/aic/search_v2/runtime.py:341-463` và `:581-648`.

```text
PERSISTENT_NATIVE_WORKER_COUNT=4
NATIVE_WORKER_POOL_INSTANCE_COUNT=1
POOL_SETUP_BEFORE_ADMISSION=true
POOL_INITIALIZATION_ALL_OR_NOTHING=true
DUPLICATE_POOL_CREATION_POSSIBLE=false
```

`_PersistentNativeWorkerPool` thay `ThreadPoolExecutor(max_workers=1)` per-call.
Không có hàng đợi: `checkout()` lấy slot ra khỏi idle set dưới lock, `hand_off()`
từ chối task thứ hai (`runtime.py:308-320`), nên không tồn tại cấu trúc nào để
native work xếp hàng sau một call đang chạy.

`ensure_started()` (`:369-391`) dựng đủ 4 worker hoặc unwind toàn bộ; pool nửa
vời không bao giờ observable. Quan trọng: `pool.ensure_started()` được gọi
**trước** `admission.try_acquire()` (`:616-624`), nên setup failure không tiêu
tốn permit nào.

Module chỉ tạo đúng một pool (`_NATIVE_WORKER_POOL`, `:463`); `gc` sweep lúc
runtime xác nhận đúng 1 instance.

## 4. Zero-wait contract — bằng chứng độc lập

Probe độc lập (không sửa production), 4 native call bị chặn đồng thời rồi thử
K+1/K+2/K+3:

```text
FOUR_SIMULTANEOUS_NATIVE_OBSERVED=true
in_flight_at_saturation=4
idle_slots_at_saturation=0
WAITING_NATIVE_TASKS_at_saturation=0
K_PLUS_REFUSALS=[REFUSED, REFUSED, REFUSED]
REFUSAL_ELAPSED_MS=0.031          (ba lần từ chối, tổng cộng)
refused_native_start_count=0
```

Sampler nguyên tử (giữ `pool._lock` rồi `adm._lock`; không path production nào
lồng hai lock này) chạy song song 150 wave x 7 caller:

```text
samples=30,945,335
cap_free_no_idle_atomic=0
waiting_gt_0=0
in_flight_gt_4=0
per_slot_native_overlap=0
global_native_peak=4
ADMITTED_FOUND_NO_IDLE_SLOT_DEFECT_COUNT=0
checkout_count=1036  checkin_count=1036  slot_return_failure_count=0
```

```text
SLOT_RETURN_BEFORE_CAPACITY_RELEASE=true
WAITING_NATIVE_TASK_POSSIBLE=false
CAPACITY_AVAILABLE_WITH_NO_IDLE_SLOT_POSSIBLE=false
MAX_WAITING_NATIVE_TASKS_OBSERVED=0
CAPACITY_EXHAUSTION_SUBMITS_NATIVE_CALL=false
```

Lý do cấu trúc: `_NativeTaskHandle.execute` (`:204-230`) gọi
`worker.pool.checkin(worker)` **rồi** mới `self._release_capacity()` trong
`finally`. Vì slot luôn về idle trước khi permit hiện lại, tại mọi thời điểm
`#idle_slots >= #free_permits`, nên một permit được cấp luôn có slot rỗi đứng sau.

Ghi chú trung thực: một lần chạy sơ bộ với sampler **không nguyên tử** (đọc
`idle` và `in_flight` ở hai thời điểm) báo 60 lần `cap_free_no_idle`, và một biến
thể có wrapper ghi event làm giãn đoạn bookkeeping báo `waiting_native_tasks==1`.
Cả hai đều là artifact đo đạc của probe: đọc lại nguyên tử, không wrapper, cho
0/0 trên 30.9 triệu mẫu. Bằng chứng quyết định là functional — production tự
raise `SearchV2NativeWorkerDefect` nếu một caller được admit mà không thấy slot
rỗi, và defect đó không hề bắn trong 1,036 lần admit.

## 5. Slot/capacity event order

120 wave x 6 caller, ghi lifecycle event có timestamp:

```text
SLOT_CHECKED_OUT=718  NATIVE_FINISHED=718  SLOT_RETURNED=718  CAPACITY_RELEASED=718
ordered_pairs_checked=718
EVENT_ORDER_TEST=PASS
EVENT_ORDER_VIOLATION_COUNT=0
```

Mọi `CAPACITY_RELEASED` đều có `SLOT_RETURNED` đứng ngay trước trên cùng thread.

## 6. Caller timeout contract

```text
CALLER_TIMEOUT_RELEASES_CAPACITY_EARLY=false
CALLER_TIMEOUT_RETURNS_SLOT_EARLY=false
CAPACITY_RELEASED_ONLY_AFTER_NATIVE_COMPLETION=true
LATE_RESULT_COMMIT_COUNT=0
```

Caller timeout 120 ms trên native call 20 s: caller raise
`SearchV2ChannelTimeout` sau 136.2 ms, trong khi native vẫn chạy:

```text
inflight_during_abandoned_native=1     (capacity vẫn bị giữ)
idle_during_abandoned_native=3         (slot vẫn bận)
release_count_before_native_end=0
checkin_count_before_native_end=0
release_count_after_native_end=1       (đúng một lần)
checkin_count_after_native_end=1       (đúng một lần)
```

`_NativeTaskHandle.result` (`:232-248`) là đường duy nhất giá trị về tay caller và
nó từ chối vĩnh viễn sau timeout, nên late completion được phép còn late commit
thì không.

## 7. Failure path matrix

| Path | Kết quả | Capacity | Slot |
|---|---|---|---|
| pool setup failure | raise trước admission | không tiêu permit | — |
| capacity exhaustion | `SearchV2NativeCapacityExhausted` | không acquire | không checkout |
| abandoned trước native start | `SearchV2ChannelTimeout`, native_started=false | trả đủ | trả đủ |
| native success | giá trị verbatim | 1 acquire / 1 release | 1/1 |
| native exception | propagate verbatim | 1/1 | 1/1 |
| caller timeout | timeout, native tiếp tục | release sau native | checkin sau native |
| handoff failure | `SearchV2NativeWorkerDefect` | recover | recover |
| double slot return | `SearchV2NativeWorkerDefect`, đếm vào `slot_return_failure_count` | — | từ chối |
| release without ownership | `RuntimeError` (guard `_in_flight < 0`) | từ chối | — |
| multi-wave reuse | 6 wave, không thread mới | cân bằng | cân bằng |

```text
CAPACITY_LEAK_OBSERVED=false        (acquire=31, release=31)
DOUBLE_RELEASE_OBSERVED=false
RELEASE_WITHOUT_OWNERSHIP_OBSERVED=false
SLOT_LEAK_OBSERVED=false            (checkout=33, checkin=33, idle về 4)
DOUBLE_SLOT_RETURN_OBSERVED=false
```

## 8. Worker defect classification

Claim của implementation được kiểm chứng **end-to-end**, không chỉ đọc code. Ép
`pool.checkout` trả `None` rồi chạy `execute_search_v2_runtime` thật:

```text
no_idle_slot_stop_reasons    = [CHANNEL_FAILURE, REQUIRED_VISUAL_RUNTIME_FAILURE]
workerdefect_stop_reasons    = [CHANNEL_FAILURE, REQUIRED_VISUAL_RUNTIME_FAILURE]
searchv2runtimeerror_reasons = [ACTUAL_USAGE_CAP_EXCEEDED, REQUIRED_VISUAL_RUNTIME_FAILURE]

SearchV2NativeWorkerDefect_is_SearchV2RuntimeError=false
WORKER_DEFECT_CLASSIFICATION_CORRECT=true
WORKER_DEFECT_MISREPORTED_AS_USAGE_CAP=false
```

Chuỗi handler (`runtime.py:1093-1140`) bắt `SearchV2RuntimeError` →
`ACTUAL_USAGE_CAP_EXCEEDED` trước `Exception` → `CHANNEL_FAILURE`. Vì
`SearchV2NativeWorkerDefect` kế thừa `RuntimeError` chứ không phải
`SearchV2RuntimeError`, lỗi hạ tầng slot/worker rơi đúng vào CHANNEL_FAILURE.
Hierarchy không bị thay đổi trong review.

## 9. Thread/RSS post-fix probe

Chạy trên **đúng tower so400m** (`google/siglip2-so400m-patch14-384`, dim 1152,
load offline). Warm 4 worker (gồm một wave 4 call đồng thời), rồi 41 call, rồi 41
call:

```text
RESOURCE_PROBE_LOGICAL_CALLS=90

INITIAL_THREAD_COUNT=73
POST_WARMUP_THREAD_COUNT=129
AFTER_41_THREAD_COUNT=129
AFTER_82_THREAD_COUNT=126

INITIAL_RSS_MIB=2292.3906
POST_WARMUP_RSS_MIB=2310.7422
AFTER_41_RSS_MIB=2313.4531
AFTER_82_RSS_MIB=2313.5000

THREAD_SLOPE_AFTER_WARMUP_PER_CALL=-0.036585
RSS_SLOPE_AFTER_WARMUP_MIB_PER_CALL=0.033632
RSS_SLOPE_SECOND_41_MIB_PER_CALL=0.001144
```

Warm-up tốn đúng +56 thread = 4 worker x (13 OpenMP + 1 master) — chi phí một
lần, có biên.

**Positive control (bắt buộc, để chứng minh probe không bị mù).** Cùng process,
cùng tower, nhưng dùng lại cơ chế pre-fix `ThreadPoolExecutor(max_workers=1)` mới
mỗi call:

```text
CTRL_INITIAL_THREAD_COUNT=126   CTRL_AFTER_31_THREAD_COUNT=529
CTRL_INITIAL_RSS_MIB=2313.50    CTRL_AFTER_31_RSS_MIB=2372.2969
CTRL_THREAD_SLOPE_PER_CALL=13.0
CTRL_RSS_SLOPE_MIB_PER_CALL=1.896674
```

Control tái hiện **chính xác** cơ chế đã hồ sơ hoá: 13.0 thread/call, và 1.8967
MiB/call so với ~1.8427 (isolated) / ~1.8125 (official ON) — lệch 2.9–4.7%. Cùng
probe, cùng process, đường persistent-worker cho slope ~0.

```text
NO_LINEAR_THREAD_LEAK=true
NO_LINEAR_RSS_LEAK=true
RESOURCE_LIFECYCLE_REMEDIATION_VERIFIED=true
```

## 10. KHÔNG claim official RSS pass

```text
LOCKED_RUNTIME_DATA_AVAILABLE=false
OFFICIAL_RSS_PROMOTION_GATE=NOT_RERUN
```

Kiểm chứng độc lập, không tin report:

```text
data/aic_corpus                  FILES=0
data/aic_corpus_so400m_reshot    FILES=0
data/media-info-aic25-b1         FILES=0
```

`data/aic_corpus_siglip2_so400m/features.npy` có SHA-256
`34c698e0ed4f9eb8374bd305a984e4661d6778134fe7e153d325c4cfcac9686f` (khớp locked),
nhưng `rows.jsonl` = 21,178,157 bytes /
`d2a7abed29866c77d23b95ab30516e89943f74e7626e34397909dfe0010859c6`, khác locked
row identity (21,213,880 bytes / `0604b3bf...`). Row/frame identity **không** phải
bản locked, nên digest equivalence không thành lập. Component probe chứng minh cơ
chế đã được sửa; nó **không** tự chứng minh official peak RSS <= 4891 MiB.

## 11. Request-local embedding reuse

```text
CACHE_SCOPE=ONE_ROUTE_REQUEST_ONLY
CACHE_LIFETIME_ONE_ROUTE_REQUEST=true
CROSS_REQUEST_EMBEDDING_REUSE=false
PROCESS_WIDE_EMBEDDING_CACHE=false
GLOBAL_LRU_CACHE=false
```

Quét toàn bộ `backend/`: `RequestEmbeddingCache` chỉ được khởi tạo ở hai chỗ, đều
là biến cục bộ — `service.py:1421` (`search()`, chỉ khi `enable_search_v2`) và
`service.py:1316` (sidecar gọi trực tiếp). Không có instance module-level, không
gán lên `self`, không `lru_cache`. Với Search V2 tắt thì không có cache nào được
dựng và đường encode legacy y nguyên.

### Reuse key

```text
key = (id(encoder), encoder_identity(encoder), mode, vector_text)
REQUEST_LOCAL_CACHE_KEY_COMPLETE=true
CACHE_FALSE_HIT_POSSIBLE=false
```

Đầu vào vật lý của encoder trong `run_query` chỉ gồm đúng ba thứ: `encoder`,
`vector_text`, `query_chunking` (`service.py:294-298`). Key phủ cả ba cộng
identity tuple. Model revision/snapshot, tokenizer, normalization, device, dtype,
tower mode, embedding dim đều là thuộc tính bất biến của instance đã load, mà
`id(encoder)` ghim chính xác instance đó; cache lại không sống quá một request
nên instance không thể đổi weights giữa chừng. Cache giữ strong reference tới
encoder cạnh vector nên `id()` không thể bị tái sử dụng. `lexical_text` không nằm
trong key và đúng như vậy — nó chỉ ảnh hưởng BM25 boost sau bước encode.

### Negative cases

```text
same exact text/encoder/mode        → HIT
one-character difference            → MISS
trailing whitespace                 → MISS
case difference                     → MISS
chunking-mode difference            → MISS
different encoder instance          → MISS
different tower identity            → MISS
request boundary (cache mới)        → MISS
sau encode lỗi                      → MISS

CACHE_NEGATIVE_CASES=PASS
```

### Fresh writable copy

```text
CACHE_RETURNS_SHARED_MUTABLE_ARRAY=false
CROSS_LOGICAL_CALL_VECTOR_MUTATION=false
```

Master lưu với `setflags(write=False)`; mỗi lần reuse trả `np.array(copy=True)`.
Test: retrieval A normalize in-place rồi ghi `a[0]=999`; B và lần reuse thứ ba vẫn
đọc `[1.0, 2.0, 3.0]`. Đường list-of-chunks cũng cô lập tương tự và vẫn writable.

### Cache population

```text
FAILED_ENCODE_POPULATES_CACHE=false
PARTIAL_VECTOR_POPULATES_CACHE=false
```

Encode raise → exception propagate, không entry, retry encode lại. Giá trị không
phải ndarray/list-of-ndarray → `_freeze` trả `None` → không lưu.

## 12. Logical vs physical accounting

Fixture tất định, cùng plan, chạy hai lần: (A) pass-through, (B) request-local
reuse.

```text
SIDECAR_RECORDS_IDENTICAL=true
status_equal=true  usage_equal=true  stop_reasons_equal=true
candidates_equal=true  evidence_equal=true  candidate_order_equal=true

logical_call_count_OFF=3     logical_call_count_ON=3
logical_sequences_identical=true
physical_encode_count_OFF=3  physical_encode_count_ON=2   (1 forward bị loại)

LOGICAL_RETRIEVAL_CALL_COUNT_UNCHANGED=true
USAGE_ACCOUNTING_UNCHANGED=true
VECTOR_SEARCH_STILL_EXECUTES_ON_CACHE_HIT=true
PROVENANCE_REMAINS_INDEPENDENT=true
SIDECAR_EQUIVALENCE_WITH_REUSE=PASS
```

`usage` giống hệt hai bên (`supplemental_retrieval_call_count=3`,
`per_channel_calls arm1/arm2/arm3 = 1/1/1`, `returned_rows=3`,
`unique_candidates=2`, `evidence_bytes=2334`). Cache hit loại đúng một forward
pass vật lý và không loại bất kỳ work item logic nào.

q8/q14 duplicate text: vector vật lý bằng nhau, nhưng là hai object khác nhau và
hai identity logic riêng biệt.

```text
Q8_Q14_QUERY_IDENTITIES_DISTINCT=true
QUERY_IDENTITY_DEDUPLICATED=false
```

## 13. Legacy → sidecar reuse

```text
LEGACY_SIDECAR_REUSE_EXACT_ONLY=true
UNSAFE_LEGACY_SIDECAR_REUSE_COUNT=0
```

Cả legacy arm lẫn sidecar đều đi qua cùng `run_arm` → `run_query`, nên cùng ba
trường quyết định key. Reuse chỉ xảy ra khi encoder instance, chunking mode và văn
bản encoder **verbatim** trùng khớp tuyệt đối. Chuỗi query người dùng giống nhau
là không đủ: `arm.query_source` chọn `query_en` hay `query_vi`, và
`arm.query_chunking` khác nhau đều cho MISS.

## 14. Không có tối ưu ngoài phạm vi

```text
PROCESS_WIDE_CACHE_IMPLEMENTED=false
CROSS_REQUEST_REUSE=false
BATCH_ENCODING_IMPLEMENTED=false
INTRA_CLUE_PARALLEL_ARMS_IMPLEMENTED=false
PHASE2B_NATIVE_MAX_IN_FLIGHT=4
TOP_K_AUTHORITY_CHANGED=false
MODEL_SNAPSHOT_CHANGED=false
```

`ThreadPoolExecutor` chỉ còn xuất hiện trong docstring mô tả cơ chế đã bị thay thế.

## 15. Semantic regression

```text
LOCKED_RUNTIME_DATA_AVAILABLE=false
SEMANTIC_REAL_REPLAY=NOT_RUN_LOCKED_DATA_UNAVAILABLE
CORPUS_FREE_SEMANTIC_AUTHORITY_CHECK=PASS
```

Không nguỵ tạo replay thật. Tự tính lại độc lập các invariant không cần corpus:

```text
CURRENT_YEAR_QUERY_COUNT=25
CURRENT_YEAR_CLUE_COUNT=41
SOURCE_TEXT_ROUNDTRIP=25/25
PHASE1B_DIGEST_MISMATCH=0
CURRENT_YEAR_ENGLISH_BINDINGS=41/41 exact frozen
  EXACT_HUMAN_OVERRIDE=22
  HUMAN_APPROVED_MODEL_CANDIDATE=19
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
Q16_CLUE_COUNT=3
Q16_EXECUTION_PLAN_STATUS=complete
```

Các invariant còn lại (q17 OCR 1/1, q12 OCR 0, ASR 0, visual contract,
candidate/evidence, false-complete=0) nằm trong full suite bên dưới và đều pass.

## 16. Tests, lint, format

```text
TARGETED_REVIEW_MATRIX=608 passed
FULL_BACKEND_TESTS=1797 passed, 7 skipped, 407 subtests passed
LINT=PASS               (ruff check backend scripts pipelines tests — All checks passed)
FORMAT_CHECK=PASS       (270 files already formatted)
DIFF_CHECK=PASS         (git diff --check, exit 0)
```

Con số full backend trùng khớp chính xác con số implementation báo cáo
(1797/7/407), tái lập độc lập chứ không dựa vào report.

**Ghi chú quan trọng về lần chạy đầu.** Lần chạy full suite đầu tiên trong review
worktree mới báo 3 FAILED:

```text
tests/test_aic_search_v2_capability_intents.py::test_promoted_fixture_provenance_counts_and_lf_policy_are_exact
tests/test_aic_search_v2_execution_budget.py::test_promoted_fixture_is_exact_deterministic_non_oracle_transformation
tests/test_aic_search_v2_semantic_structurer.py::test_promoted_fixture_hash_counts_and_authority_tiers_are_exact
```

Nguyên nhân đã truy tận gốc và **không** phải regression của A+B:

- assertion thất bại là `At index 1867 diff: b'\r' != b'\n'` — thuần CRLF;
- `core.autocrlf=true` (global) và `.gitattributes` chỉ bảo vệ `runs/**` bằng
  `-text`, `tests/fixtures/**` thì không, nên worktree mới checkout ra CRLF;
- ba fixture đó **không nằm trong** diff remediation (`git diff --name-only ...
  -- tests/fixtures/` rỗng);
- cùng ba test **PASS** trong implementation worktree tại đúng SHA đó;
- nội dung sau khi strip CR giữa hai worktree là **giống hệt**.

Sau khi đặt `core.autocrlf=false` cục bộ và checkout lại đúng fixture, byte
worktree khớp chính xác blob HEAD (`git cat-file blob HEAD:<path>`) và full suite
cho 1797 passed. Đây chính là `KNOWN_EOL_P2_REMAINS` đã ghi nhận từ trước, mang
sang review này như P2.

## 17. Frozen authorities

Xác minh từ Git-object bytes (`git cat-file -s` + sha256 nội dung blob):

| Authority | Blob | Bytes | SHA-256 khớp |
|---|---|---:|---|
| Phase 0B | `b733127b...` | 27,282 | yes |
| Phase 1B | `9f5ad66a...` | 72,930 | yes |
| Phase 1C | `3cdb9f95...` | 102,528 | yes |
| Phase 2A | `c655c8bb...` | 68,491 | yes |
| q16 amendment | `f2b3dd1d...` | 1,384 | yes |
| Per-Clue English lock | `73a4ce6e...` | 8,278 | yes |
| Per-Clue English freeze | `e83671d2...` | 4,824 | yes |
| Human-reviewed fixture | `be13ae1f...` | 289,674 | yes |
| Human-reviewed manifest | `1772d2d5...` | 24,843 | yes |

```text
ALL_FROZEN_AUTHORITIES_UNCHANGED=true
```

## 18. Primary safety

Primary `C:/Users/Admin/Code/AI Challenge` chỉ đọc. Dùng đúng canonical scanner V2
(`fingerprint_v2.py`, SHA-256
`9f5d04d1995562429c0fb0638dc2812cc9b9fa5878aee270364939827315f163`, 12,168 bytes),
không sửa. Vì scanner có defect nuốt Git stderr, chạy thêm enumeration
porcelain-v2 độc lập ngay trước/sau mỗi scan và kiểm tra stderr rỗng tường minh.

```text
PRIMARY_SCAN_STDERR_CLEAN_BEFORE=true    (git enum stderr 0 bytes, scan stderr 0 bytes)
PRIMARY_SCAN_STDERR_CLEAN_AFTER=true     (git enum stderr 0 bytes, scan stderr 0 bytes)
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_AFTER =c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
RECORD_COUNT=9216   RACY_COUNT=0   STABLE=true   (cả hai lần)
PRIMARY_CONTENT_WRITE_OCCURRED=false
```

## 19. runs/ui_export_DEBUG_* artifacts

```text
UI_EXPORT_DEBUG_ARTIFACT_COUNT=4
UI_EXPORT_DEBUG_TRACKED=false
USER_ARTIFACTS_DELETED=false
```

Bốn thư mục do full suite sinh ra trong **review worktree**, tất cả untracked
(`??`), không có file nào tracked (`git ls-files runs/ | grep ui_export_DEBUG` →
0). Hành vi này đã tồn tại từ base. Không xoá, không clean. Chúng nằm ngoài
tracked diff và không chạm production hay frozen authority.

## 20. Findings

```text
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=3
```

- **P2-1 (mang sang, EOL).** `.gitattributes` bảo vệ `runs/**` bằng `-text` nhưng
  không bảo vệ `tests/fixtures/**`. Trên Windows với `core.autocrlf=true`,
  worktree mới checkout fixture ra CRLF và làm hỏng 3 test byte-identity (§16).
  Không do A+B gây ra. Fix đề xuất: thêm `tests/fixtures/** -text` vào
  `.gitattributes`. Verify: `git worktree add` mới rồi
  `pytest tests/test_aic_search_v2_execution_budget.py -q`.

- **P2-2 (docstring accuracy).** `_NativeWorkerSlot.queued_task_count`
  (`runtime.py:290-296`) ghi "Structurally always zero". Tồn tại một cửa sổ hẹp
  giữa `checkin()` và `_executing = False` trong đó một task vừa hand-off khiến
  accessor trả 1. Đo 0/30.9 triệu mẫu khi không có wrapper, và bất biến an toàn
  thật vẫn đúng — `checkin()` chỉ chạy **sau** khi `self._call()` đã return, nên
  không bao giờ có native work xếp hàng sau một native call **đang chạy**. Chỉ là
  câu chữ docstring hơi tuyệt đối hơn cấu trúc.

- **P2-3 (informational).** Nhiều encode trùng text chạy đồng thời trong cùng một
  request đều MISS (8 đồng thời → 8 forward, 1 entry; `setdefault` giữ bản đầu).
  Hành vi này **đúng** và bảo thủ (không hit sai), chỉ là cơ hội reuse bị bỏ lỡ.
  Trong production ảnh hưởng gần như bằng không vì truy cập encoder đã được
  serialize bởi `self._encoder_lock(arm)`.

```text
OPEN_FINDINGS=P2-1 (EOL, carried), P2-2 (docstring), P2-3 (informational)
```

## 21. Verdict

```text
REVIEW_VERDICT=PASS

RSS_REMEDIATION_REVIEW_STATUS=INDEPENDENTLY_VERIFIED
OFFICIAL_RSS_PROMOTION_GATE=NOT_RERUN
LATENCY_P1_STATUS=OPEN_ARCHITECTURE_DECISION_REQUIRED
READY_FOR_PHASE_2B_RUNTIME_GO=false
```

Latency nằm ngoài phạm vi và không được đóng. A+B không làm xấu semantics
latency: không có cache benchmark gaming (cache chết theo request nên query
benchmark lặp lại không được warm-start hơn query thi thật), không đổi fairness
ba arm, không đổi model. Ước lượng cấu trúc ~4097 ms vs trần 2812 ms vẫn mở.

```text
PRODUCTION_CODE_CHANGED_BY_REVIEW=false
TEST_CODE_CHANGED_BY_REVIEW=false
PUSHED=false
MERGED=false
```
