# AIC Search V2 — Phase 3+ Detailed Planning và chia làn 32 GB / 24 GB

**Ngày:** 2026-08-28
**Loại:** Implement — planning execution report
**Phiên:** PLANNING ONLY. Không sửa production code, không sửa test.

```text
START_BRANCH=phase2-plus
START_HEAD=b8575555b4dffff49b1cf86344bc91a839c24d68
REMOTE_START_MATCH=true
PHASE2B_RUNTIME_GO=true
PHASE2B_5_INTERFACE_LOCK=PASS
INTERFACE_LOCK_VERSION=search-v2-interface-lock-v1
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
PHASE3_IMPLEMENTATION_STARTED=false
```

## Vì sao báo cáo này nằm ở `Phase2/Implement/`

`docs/Reports/README.md` xếp báo cáo **theo giai đoạn dự án**, và `Phase3/` chưa
tồn tại vì Phase 3 chưa bắt đầu. Phiên này là `NEXT_ACTION` được ghi ở cuối
[Phase 2B.5 Interface Lock Implementation](AIC_SearchV2_Phase2B5_Interface_Lock_Implementation_2026-08-28.md)
§15, tức nó **đóng** chuỗi Phase 2 chứ chưa mở Phase 3. Đặt cạnh báo cáo 2B.5
giữ nguyên mạch đọc: interface lock → kế hoạch tiêu thụ interface đó.

Thư mục `docs/Reports/Phase3/` sẽ do **T3.8** tạo, khi Phase 3 thật sự chạy.

---

## 1. State đầu phiên — đã xác minh, không lấy từ trí nhớ

```bash
git fetch origin
git branch --show-current      # phase2-plus
git rev-parse HEAD             # b8575555b4dffff49b1cf86344bc91a839c24d68
git ls-remote origin refs/heads/phase2-plus
```

```text
LOCAL_HEAD  = b8575555b4dffff49b1cf86344bc91a839c24d68
REMOTE_HEAD = b8575555b4dffff49b1cf86344bc91a839c24d68   -> khớp
origin/develop = 303ef056a5aa8b1b74074a9ec059a238b8b4327a
```

Brief nêu SHA `8e281eb…` là "Phase2B final review docs commit". HEAD thật là
`b857555` (`docs(aic): record phase2b5 interface lock`), tức **sau** hai commit
2B.5. `START_HEAD` trong kế hoạch lấy từ repo, không lấy từ brief.

### File được bảo vệ — hash trước/sau

```text
886445018c24638e346a945e01f841d4761c601d859d8547223432eb0f8addd3  runs/d1/manifest.jsonl
445c507af5c5224432b99e3f58e4abfa0e35793bdcbb86e69937579998217f4b  runs/d1/queries.jsonl
aa8fe36f1ced87a293b6f757a962838ba32f70e2975a2ed8a101d3deb6c308ff  docs/Reports/R1_OLD.txt
0687d9a611664ca5115da704965a661f9de3b74d73e08e1dd8e2639eed8fa06f  docs/Reports/R2_OLD.txt
f569b64335e0d997491f00c1574af433de4a818f7b87f7d061dbd433cfac2c11  docs/Reports/R3_OLD.txt
```

```text
RUNS_D1_FILES_TOUCHED=false
PREEXISTING_UNTRACKED_DUPLICATES_TOUCHED=false
```

---

## 2. Vùng codebase đã audit

Kế hoạch được viết từ **code thật**, không từ tài liệu.

| Vùng | File | Cái gì đã xác lập |
|---|---|---|
| Interface lock | `backend/aic/search_v2/interfaces.py` (1931 dòng) | 15 contract I01–I15; đọc toàn bộ validator |
| Phase 2B runtime | `backend/aic/search_v2/runtime.py` | `_candidate_evidence()`, `_union_candidates()`, `SearchV2RuntimeResult`, 5 status |
| Phase 2A budget | `backend/aic/search_v2/execution_budget.py` | profile đã khoá + `DownstreamCapsV1` |
| Phase 1B/1C | `semantic_structurer.py`, `capability_intents.py`, `query_plan.py` | `temporal_role`, `SemanticConstraintV1`, `C3_INTENT_ORDER` |
| Sidecar seam | `backend/aic/service.py` | `search_v2_sidecar`, hai channel adapter, `search_within_video` |
| Frame identity | `backend/aic/frame_identity.py` | `AuthoritativeFrameResolver` |
| Fusion/slots | `backend/aic/fusion.py`, `slots.py` | `rrf_detailed`, `diversify_by_shot`, `DEFAULT_TIER_SIZES` |
| TRAKE | `backend/aic/trake.py`, `query_manifest.py` | `build_trake_answers`, `_time_key`, authority q16 |
| OCR | `ocr_index.py`, `ocr_channel.py`, `ocr_provenance.py` | `OcrHit.source_occurrences` one-to-many |
| Object | `backend/aic/objects.py` + `data/objects-aic25-b1/objects` | index đã lossy vs artifact gốc đầy đủ |
| Submission | `backend/aic/submission.py`, `scoring.py` | `KISAnswer`/`QAAnswer`/`TrakeAnswer`, `MAX_ANSWER_CHARS` |
| API | `backend/api/aic_models.py`, `aic_workspace_routes.py` | `AicSearchV2Sidecar`, đường QA người gõ |
| Test | `tests/test_aic_search_v2_interfaces.py` + 80 file `test_aic_*` | harness tái dùng được |

---

## 3. Năm phát hiện làm đổi kế hoạch

### 3.1 Adapter Interface Lock chưa nối vào production

`service.py:1377` trả `execute_search_v2_runtime(...).to_record()` — một `dict`.
`build_retrieval_bundle_v1` cần **object**. Không đường production nào gọi nó.
Báo cáo 2B.5 §13 nói đúng như vậy.

→ Task đầu tiên **T3.1** là nối seam này, không phải "bắt đầu fusion".

### 3.2 API model khoá cứng cờ Phase 3

`backend/api/aic_models.py:392-395`, `AicSearchV2Sidecar` có
`model_config = ConfigDict(extra="forbid")` cùng `phase3_fusion_applied:
Literal[False]`. Không thể nhét kết quả Phase 3+ vào sidecar record.

→ Phơi API là task riêng **X4**, dùng field **mới** trên `AicSearchResponse`;
`AicSearchV2Sidecar` không đổi một dòng.

### 3.3 `max_hypotheses = 9480` là con số đúng nhưng gán sai chỗ

`interfaces.py:1010` map `max_hypotheses = caps.max_rows_scored = 9480`.
`docs/Plans/AIC_SearchV2_Phase2A_Authority_Packet_DRAFT_2026-08-25.md:375` ghi
nguồn gốc: `5 videos × 3 clues/video × 632 current-corpus max mapped rows/video`.

Đo độc lập trong phiên này trên `data/map-keyframes-aic25-b1/map-keyframes`
(873 video, 177 321 official keyframe):

```text
rows/video: min 24 | p50 163 | p90 401 | p99 558 | max 632 | mean 203.1
632 × 5 × 3 = 9480   ✔
```

→ `9480` là **ngân sách chấm điểm within-video của Phase 5**, không phải trần
hypothesis của Phase 4. Phase 4 (**T4.6**) phải tự khai
`max_hypotheses = max_videos × beam_width`, và có test tường minh khẳng định
`bounds.max_hypotheses != 9480`.

Đây **không** phải interface contradiction: Interface Lock §17 đã nói con số
Phase 3+ thuộc detailed plan.

### 3.4 Bằng chứng cho verifier đang bị index vứt bỏ

BTC ship `data/objects-aic25-b1/objects/<video>/<n:03d>.json` — **873 video** có
mặt trên máy này, mỗi keyframe 100 detection kèm `detection_scores` và
`detection_boxes` (`[y1,x1,y2,x2]` normalized).

`ObjectIndex` (`objects.py:90-136`) giữ **chỉ** `(video_id, n) -> tuple[label]`,
**dedupe theo nhãn**, cắt `top_n=10`, bỏ hết score và box.

```text
đếm instance      -> KHÔNG làm được từ ObjectIndex
quan hệ không gian -> KHÔNG làm được từ ObjectIndex
```

→ **T7.0** dựng store mới giữ instance + box, **không** đụng `ObjectIndex`
(nó là soft boost của retrieval; đổi = đổi ranking). Khác ASR ở chỗ: dữ liệu đã
có, chỉ index là lossy — nên đây là task thực thi được, không phải quyết định
authority.

### 3.5 Phase 1B không phát ra typed temporal relation

Plan REVIEWED C9 liệt kê `BEFORE/AFTER/FIRST/LAST/NEAR/APPROX_GAP/SAME_SHOT`.
Code thật (`semantic_structurer.py:451-482`) chỉ phát:

```text
temporal_role ∈ {"none", "event", "context"}
constraint.kind ∈ {"temporal_marker", "quantity_marker"}
```

→ Phase 4 dùng **thứ tự clue trong nguồn** + `temporal_role`, và tái dùng khoá
thời gian `(frame_idx, official_n)` của `trake._time_key`. Mở rộng vocabulary =
đổi Phase 1B = authority mới → `DEFERRED` (D-2).

---

## 4. Đo phân bố thật của 25 query current-year

Chạy `build_search_v2_pipeline` trên `tests/fixtures/aic_search_v2_phase1c_intents_v1.jsonl`
(`fixture_class == "current_year_plan"`):

```text
clue/query:    1 clue = 11 | 2 clue = 12 | 3 clue = 2
temporal_role: event=23  none=17  context=1   (41 clue)
plan intents:  multi_shot=18/25  qa=4  trake=1  symbolic=0
clue intents:  visual=41 temporal=32 relation=22 count=13
               ocr=7 comparison=2 negation=1 asr=1
```

Đây là cơ sở **đo được** cho việc xếp ưu tiên:

| Kết luận | Bằng chứng |
|---|---|
| Phase 3/4 là critical path | `multi_shot` = 18/25 |
| Count là verifier ROI cao nhất | `count` = 13 clue |
| Relation đứng thứ hai | `relation` = 22 clue (nhưng cần box, xem 3.4) |
| Negation/Comparison là `OPTIONAL` | 1 và 2 clue |
| Symbolic là `DEFERRED` | **0** query có `plan:symbolic` |
| ASR hoãn gần như không mất gì | `asr` = 1 clue |

---

## 5. Kiến trúc — quyết định đã chốt

| Quyết định | Nội dung | Cơ sở |
|---|---|---|
| Đánh số phase | Phase 3 = aggregation (không phải candidate bundle) | Interface Lock `I07 = Aggregation boundary (3→4)`; old Phase 3 đã do 2B + 2B.5 thực hiện |
| Chuẩn hoá điểm | Rank-based RRF, tái dùng `DEFAULT_RRF_K` của `fusion.py` | Raw cosine của 3 encoder + điểm lexical OCR không so sánh được; invariant 8 |
| **Phase 6** | `ABSORBED_INTO_PHASE5` | `search_within_video` đã chấm **toàn bộ** official row của video → không còn tầng thô để tinh chỉnh; rematch chuyển vào T5.5; raw-frame localization đổi identity nộp bài → `DEFERRED` D-4 |
| **ASR** | `DEFERRED_UNTIL_AUTHORITY` | AIC không có artifact ASR; `data/asr` là namespace V-MARS (`video_001_asr.json`), không phải `L21_V001`; `AicSearchV2Evidence.capability` là `Literal["visual","ocr"]` |
| Evidence Phase 5 | Phát refinement `RetrievalBundleV1` thứ hai (D-P5-EVIDENCE) | `LocalizationBundleV1` không có field `evidence`; thêm field = breaking; nhét vào `extensions` = giấu provenance (§19.10) |
| Trigger verifier | `CapabilityIntentEnvelopeV1` của Phase 1C | `C3_INTENT_ORDER` đã có count/relation/negation/comparison/symbolic/qa/trake |
| Bound Phase 5 | Dẫn xuất, không phát minh | `632 × 5 × 3 = 9480 = max_rows_scored` đã khoá ở Phase 2A |

Điều chỉnh ownership duy nhất so với dự kiến ban đầu: **X1 (fan-out
localization → VerifierRequest) giao 24 GB**, vì `payload` là vùng riêng của
từng verifier; nếu 32 GB giữ, mỗi verifier mới lại phải handoff ngược. Bù lại
**X2 (verdict → điểm cuối) thuộc 32 GB** vì nó chạm thứ tự kết quả.

---

## 6. Số lượng task

```text
TOTAL_IMPLEMENTATION_TASK_COUNT=54

PHASE3_TASK_COUNT=10
PHASE4_TASK_COUNT=9
PHASE5_TASK_COUNT=9
PHASE6_DECISION=ABSORBED_INTO_PHASE5
PHASE6_TASK_COUNT=0
VERIFIER_FRAMEWORK_TASK_COUNT=6
PHASE7_TASK_COUNT=6        (T7.5 = DEFERRED)
PHASE8A_TASK_COUNT=4
PHASE8B_TASK_COUNT=4
CROSS_LANE_INTEGRATION_TASK_COUNT=6

OWNER_32GB_TASK_COUNT=33
OWNER_24GB_TASK_COUNT=21
```

---

## 7. Dependency graph — tóm tắt

Chuỗi tuyến tính trong từng phase, rẽ nhánh ở ba chỗ:

```text
T3.7 ─┬→ T3.8/T3.9/T3.10   (đóng Phase 3)
      ├→ X6                (fixture → mở làn 24 GB)
      └→ T4.1              (mở Phase 4)

X6 ─┬→ TVF.1 → … → TVF.6
    └→ T7.0

{T5.6, TVF.6} → X1 → {T7.1..T7.4} → X2 → X3 → X4 → X5
{TVF.6, T5.6} → T8A.* và T8B.* → X5
```

**Critical path A** (end-to-end độ chính xác cao, 17 node):
`T3.1→T3.2→T3.3→T3.4→T3.5→T3.6→T3.7→T4.2→T4.3→T4.4→T4.6→T5.1→T5.2→T5.3→T5.6→X3→X5`

**Critical path B** (verifier dùng được đầu tiên, 8 node):
`T3.1→T3.7→X6→TVF.1→TVF.2→TVF.3→T7.0→T7.1`

`LOGICAL_PARALLELISM` tồn tại (`{T4.*, T5.*} ⟂ {TVF.*, T7.0}`) nhưng
`GIT_EXECUTION_ORDER` là tuần tự vì `PARALLEL_WRITERS_ALLOWED=false`. Kế hoạch
dùng song song logic **chỉ** để xếp batch handoff, không để chạy song song.

---

## 8. Lịch bàn giao

```text
HANDOFF_CHECKPOINT_COUNT=6
FIRST_HANDOFF_CHECKPOINT=H1

H0  32GB   T3.1…T3.10 + X6              11 task
H1 →24GB   TVF.1…TVF.6 + T7.0            7 task
H2 →32GB   T4.1…T4.9 + T5.1…T5.9        18 task
H3 →24GB   X1 + T7.1…T7.4                5 task
H4 →32GB   X2 + X3 + X4                  3 task
H5 →24GB   T8A.1…T8A.4 + T8B.1…T8B.4     8 task
H6 →32GB   X5 + báo cáo hoàn tất         1 task
```

Chỉ 6 lần đổi máy cho 54 task; không lần nào cắt giữa một phase.

24 GB được thả sớm ở **H1** vì `VerifierRequestV1`/`VerifierResultV1`/
`LocalizationBundleV1` đã đóng băng ở 2B.5 — làn đó chỉ cần **hình dạng**, và X6
cung cấp hình dạng đó dưới dạng fixture đã validate. Không phải chờ hết Phase 5.

Mọi `HANDOFF_SHA` trong kế hoạch để **trống**, điền lúc chạy thật. Không SHA nào
bị bịa.

---

## 9. Validation

### Đường dẫn

```text
EXISTING_PATH_REFERENCES=169
VALID_EXISTING_PATH_REFERENCES=169
INVALID_EXISTING_PATH_REFERENCES=0
NEW_FILE_PROPOSED_DECLARED=38 (đường dẫn repo)
MISLABELLED_AS_NEW=0
```

Lần chạy validator **đầu tiên** báo `0 invalid` một cách sai: heredoc của shell
nuốt một dấu `\` làm hỏng character class, nên phần quét inline path không chạy.
Viết lại validator ra file rồi chạy mới lộ ra 27 mục cần xử lý:

- 13 mục là trích dẫn `path:line` hợp lệ → validator được sửa để bỏ hậu tố dòng;
- 13 mục là file tương lai → gom vào **registry `NEW_FILE_PROPOSED`** (§28 của
  kế hoạch), khai báo đúng một lần thay vì gắn thẻ rải rác;
- 1 mục là lỗi thật trong bản thảo: artifact của `ObjectIndex` được nhắc như thể
  đang tồn tại, nhưng đường dẫn mặc định của nó (hằng số
  `DEFAULT_OBJECTS_INDEX_PATH` trong `backend/aic/objects.py`) **chưa được build
  trên máy này**. Kế hoạch đã sửa để gọi theo tên hằng số, và T7.0 nay yêu cầu
  test xử lý cả trường hợp file vắng mặt — kể cả khẳng định T7.0 không được tự
  build nó.

### Interface Lock

```text
INTERFACE_CONTRADICTION_COUNT=0
FROZEN_MODULE_MODIFICATION_COUNT=0
```

10 lớp vi phạm được kiểm tường minh — mỗi lớp phải có câu cấm trong kế hoạch,
không chỉ vắng mặt: phụ thuộc `Mapping[str,Any]` nội bộ · lẫn `n` với
`frame_idx` · intersect modality sớm · thu gọn OCR one-to-many · bịa ASR ·
list không bound · đổi chủ raw fallback · mở interface V2 · synthesize thời gian
· tái đánh số evidence.

Mọi type name trong kế hoạch được resolve ngược về code: 31/37 nằm trong
`interfaces.__all__`; 3 nằm đúng module gốc (`CapabilityIntentEnvelopeV1`,
`SemanticClueV1`, `SemanticConstraintV1`); 3 còn lại là nhãn trường của chính
kế hoạch, không phải symbol.

`FILES_EXPECTED_TO_MODIFY` trên toàn bộ 54 task chạm đúng 13 đường dẫn, **không
đường nào** thuộc nhóm đóng băng (`runtime.py`, `execution_budget.py`,
`query_plan.py`, `english_authority.py`, `semantic_structurer.py`,
`capability_intents.py`, `interfaces.py`, `frame_identity.py`, `trake.py`,
`fusion.py`, `objects.py`, `submission.py`).

### Gate repo

Chính sách repo yêu cầu đủ ba lệnh trước mọi push. Đã chạy tại `START_HEAD`:

```text
ruff check backend/ scripts/ pipelines/ tests/       -> All checks passed!
ruff format --check backend/ scripts/ pipelines/ tests/ -> 272 files already formatted
PYTHONUTF8=1 pytest tests/test_aic_*.py tests/test_submission_path_guard.py -q
   -> 1719 passed, 3 skipped, 407 subtests passed in 164.01s
   -> exit code 0
```

Baseline không đổi so với sau 2B.5 — đúng như mong đợi cho một phiên chỉ ghi tài liệu.

---

## 10. Task đầu tiên

```text
FIRST_IMPLEMENTATION_OWNER=32GB
FIRST_IMPLEMENTATION_TASK_ID=T3.1
FIRST_IMPLEMENTATION_TASK_TITLE=Nối build_retrieval_bundle_v1 vào seam sidecar
FIRST_24GB_TASK_ID=TVF.1
FIRST_24GB_REQUIRED_CHECKPOINT=H1
```

T3.1 là node duy nhất không có phụ thuộc, nằm trên **cả hai** critical path, có
phạm vi nhỏ nhất trong nhóm CRITICAL, và hoàn toàn additive — dict sidecar không
đổi, số lần gọi retrieval không đổi, thứ tự kết quả không đổi.

---

## 11. Verdict

```text
PHASE3_PLUS_DETAILED_PLAN=COMPLETE
PHASE3_PLUS_NUMERICAL_BOUNDS_STATUS=DERIVED_OR_CALIBRATION_TASK_ASSIGNED
UNBOUNDED_PHASE_COUNT=0
INTERFACE_CONTRADICTION_COUNT=0
INVALID_EXISTING_PATH_REFERENCES=0
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
PHASE3_IMPLEMENTATION_STARTED=false
PHASE3_AUTHORIZED=false
HANDOFF_24GB_RELEASED=false
NEXT_ACTION=IMPLEMENT_T3.1
```

Kế hoạch **không** tự cấp phép bắt đầu Phase 3. `PHASE3_AUTHORIZED` vẫn `false`
cho tới khi người quyết định. Làn 24 GB vẫn chưa được bàn giao; nó chỉ được thả
tại **H1**, sau khi Phase 3 đóng gate và X6 phát fixture.

## Tham chiếu

- Kế hoạch chi tiết (authority của Phase 3+):
  [`docs/Plans/Current/AIC_SearchV2_Phase3Plus_Detailed_Implementation_Plan_2026-08-28.md`](../../../Plans/Current/AIC_SearchV2_Phase3Plus_Detailed_Implementation_Plan_2026-08-28.md)
- Interface Lock:
  [`docs/Plans/Current/AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md`](../../../Plans/Current/AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md)
- Báo cáo triển khai 2B.5:
  [`AIC_SearchV2_Phase2B5_Interface_Lock_Implementation_2026-08-28.md`](AIC_SearchV2_Phase2B5_Interface_Lock_Implementation_2026-08-28.md)
- Accuracy-First policy:
  [`docs/Plans/Current/AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md`](../../../Plans/Current/AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md)
- Handoff 32 GB: [`docs/Handoff/32GB/NEXT_TASK.md`](../../../Handoff/32GB/NEXT_TASK.md)
- Handoff 24 GB: [`docs/Handoff/24GB/NEXT_TASK.md`](../../../Handoff/24GB/NEXT_TASK.md)
