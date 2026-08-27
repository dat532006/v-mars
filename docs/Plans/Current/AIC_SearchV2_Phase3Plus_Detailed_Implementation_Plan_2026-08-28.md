# AIC Search V2 — Phase 3+ Detailed Implementation Plan

**Ngày:** 2026-08-28
**Loại:** authoritative current-plan document — implementation authority cho Phase 3 trở đi
**Thay thế:** phần "Phase 3..8B" của
[`docs/Plans/AIC_SearchV2_Implementation_Plan_REVIEWED_2026-08-24.md`](../AIC_SearchV2_Implementation_Plan_REVIEWED_2026-08-24.md)
(tài liệu đó vẫn là authority cho C1–C7, invariants và feature-flag table).

```text
PLAN_VERSION=phase3plus-detailed-v1
START_BRANCH=phase2-plus
START_HEAD=b8575555b4dffff49b1cf86344bc91a839c24d68
PHASE2B_RUNTIME_GO=true
PHASE2B_RUNTIME_GO_SHA=5090a74eddf46f80b7de601f13e314da4a6c22dd
PHASE2B_5_INTERFACE_LOCK=PASS
INTERFACE_LOCK_VERSION=search-v2-interface-lock-v1
INTERFACE_SCHEMA_VERSION=1
PHASE3_IMPLEMENTATION_STARTED=false
ACTIVE_DEVELOPMENT_BRANCH=phase2-plus
PARALLEL_WRITERS_ALLOWED=false
TOTAL_IMPLEMENTATION_TASK_COUNT=54
```

---

## 1. Executive state

Phase 0 → Phase 2B đã xong và có Runtime GO. Phase 2B.5 đã đóng băng contract
cross-phase. Phase 3 trở đi **chưa viết một dòng code nào**.

```text
Phase0=DONE   Phase1A/1B/1C=DONE   Phase2A=DONE   Phase2B=DONE+RUNTIME_GO
Phase2B.5=PASS (interface only, behavior-neutral)
Phase3=NOT_STARTED   Phase4=NOT_STARTED   Phase5=NOT_STARTED
Phase6=ABSORBED_INTO_PHASE5 (xem §12)
VerifierFramework=NOT_STARTED   Phase7=NOT_STARTED
Phase8A=NOT_STARTED   Phase8B=NOT_STARTED
TEST_BASELINE=1719 passed, 3 skipped, 407 subtests passed
```

### Vấn đề Phase 3+ phải giải

Từ [`docs/Reports/Round1/AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json`](../../Reports/Round1/AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json)
— 9 case thật của đêm thi Round 1:

| failure_class | số case | rescue rank sâu nhất |
|---|---|---|
| `ranking-quality` | 5 | **91, 87, 80, 47, 36** |
| `suspected-retrieval-miss` | 1 | không cứu được |
| `suspected-retrieval-or-query-formulation` | 1 | không cứu được |
| `qa-answer + mapped-keyframe-sparsity` | 1 | 12 |
| `trake-localization` | 1 | — |

Máy chạy nhanh (median 961 ms) nhưng người phải kéo ứng viên từ hạng 91 lên
đầu. Nút thắt là **chất lượng ranking**, không phải tốc độ. Đó là lý do
Accuracy-First và là lý do Phase 3–5 tồn tại.

### Phân bố thật của 25 query current-year

Đo trực tiếp bằng `build_search_v2_pipeline` trên
[`tests/fixtures/aic_search_v2_phase1c_intents_v1.jsonl`](../../../tests/fixtures/aic_search_v2_phase1c_intents_v1.jsonl)
(`fixture_class == "current_year_plan"`, 25 dòng):

```text
clue/query:      1 clue = 11 query | 2 clue = 12 query | 3 clue = 2 query
temporal_role:   event=23  none=17  context=1     (41 clue)
plan intents:    multi_shot=18/25   qa=4   trake=1   symbolic=0
clue intents:    visual=41  temporal=32  relation=22  count=13
                 ocr=7  comparison=2  negation=1  asr=1
```

Ba hệ quả trực tiếp cho việc chia ưu tiên:

1. **`multi_shot` = 18/25.** Aggregation theo video + temporal là công việc có
   ROI cao nhất. Đây là critical path.
2. **`symbolic` = 0/25.** Symbolic-sequence verifier **không** có case nào
   trong bộ current-year. Nó là pattern của R3_OLD q30. → `DEFERRED`, có bằng
   chứng (§14, T7.5).
3. **`asr` = 1 clue / 1 query.** Hoãn ASR gần như không mất gì. → giữ nguyên
   `DEFERRED_UNTIL_AUTHORITY`.

---

## 2. Source hierarchy — cái gì thắng cái gì

Khi hai tài liệu mâu thuẫn, đi từ trên xuống:

| # | Nguồn | Thắng về |
|---|---|---|
| 1 | **Code đang chạy** (`backend/aic/**`, `tests/**`) | sự thật hành vi |
| 2 | [`interfaces.py`](../../../backend/aic/search_v2/interfaces.py) + [`test_aic_search_v2_interfaces.py`](../../../tests/test_aic_search_v2_interfaces.py) | contract cross-phase |
| 3 | [Interface Lock V1](AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md) | ý nghĩa contract |
| 4 | [Accuracy-First policy](AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md) | tiêu chí promotion |
| 5 | [`CURRENT_WORKING_STATE.md`](CURRENT_WORKING_STATE.md) | trạng thái/quyền ghi |
| 6 | **Tài liệu này** | phân rã task Phase 3+ |
| 7 | [Plan REVIEWED 2026-08-24](../AIC_SearchV2_Implementation_Plan_REVIEWED_2026-08-24.md) | C1–C7, invariants, flag table |
| 8 | [R2/R3 Research v1.1](../../Reports/Phase0/Review/AIC_R2_R3_Research_Architecture_Report_v1.1_2026-08-24.md) | bối cảnh nghiên cứu |
| 9 | `docs/Reports/**` còn lại | lịch sử, số đo tại thời điểm |

### Đánh số phase — đã dịch chuyển, đừng nhầm

Plan REVIEWED gọi **Phase 3 = "Candidate/Evidence Bundle"**. Việc đó **đã xong**:
Phase 2B tạo candidate/evidence, Phase 2B.5 đóng băng nó thành
`RetrievalBundleV1`. Interface Lock đã dùng cách đánh số mới (`I07 | Aggregation
boundary (3→4)`).

```text
Phase 3 = Video-level Aggregation / Fusion        (KHÔNG phải candidate bundle)
Phase 4 = Coarse Typed Temporal Reasoning
Phase 5 = Within-Video Localization + Temporal Rematch
Phase 6 = ABSORBED_INTO_PHASE5
Phase 7 = Specialized verifiers
Phase 8A = TRAKE       Phase 8B = QA
```

---

## 3. Interface Phase 2B.5 mà Phase 3+ tiêu thụ

Tất cả nằm trong [`backend/aic/search_v2/interfaces.py`](../../../backend/aic/search_v2/interfaces.py)
và được re-export qua [`backend/aic/search_v2/__init__.py`](../../../backend/aic/search_v2/__init__.py).

| Type | Ai tạo | Ai đọc |
|---|---|---|
| `RetrievalBundleV1` | `build_retrieval_bundle_v1` (T3.1 nối vào production) | Phase 3 |
| `AggregationBundleV1`, `VideoAggregateV1`, `ClueContributionV1` | Phase 3 (T3.7) | Phase 4 |
| `TemporalBundleV1`, `TemporalHypothesisV1`, `TemporalStepV1` | Phase 4 (T4.6) | Phase 5 |
| `LocalizationBundleV1`, `LocalizationRecordV1` | Phase 5 (T5.6) | X1, X3 |
| `VerifierRequestV1` | X1 / TVF.1 | mọi verifier |
| `VerifierResultV1` | mọi verifier | X2 |
| `QueryIdentityV1`, `ClueIdentityV1`, `OfficialFrameRefV1`, `EvidenceRecordV1`, `CandidateRecordV1`, `ProvenanceV1`, `ResourceBoundsV1` | dùng lại lồng nhau ở mọi bundle | — |

### Bảy quy tắc không được vi phạm ở bất kỳ task nào

```text
R1  Chỉ đọc RetrievalBundleV1; KHÔNG chạm SearchV2RuntimeResult.candidates/.evidence
R2  Gọi validate()/from_record() trên mọi bundle nhận vào — fail-closed
R3  Kiểm downstream_permitted() trước khi dùng nội dung bổ trợ
R4  Giữ nguyên evidence_id; không tái đánh số evidence đã có
R5  (video_id, n) là source identity; frame_idx là submittable identity — không suy ra lẫn nhau
R6  Không synthesize fps/pts/pts_time/timestamp_ms/seconds ở bất kỳ đâu (test C09 quét chuỗi)
R7  Mọi output khai bounds hữu hạn + set truncated khi cắt việc
```

### Ranh giới cứng phát hiện khi audit — mọi task phải biết

**(a) Adapter chưa nối vào production.**
[`service.py:1377`](../../../backend/aic/service.py) trả
`execute_search_v2_runtime(...).to_record()` — một `dict`. Không đường
production nào gọi `build_retrieval_bundle_v1`. Đó chính là T3.1.

**(b) API model khoá cứng cờ Phase 3.**
[`backend/api/aic_models.py:392-395`](../../../backend/api/aic_models.py):

```python
class AicSearchV2Sidecar(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ...
    production_order_replaced: Literal[False]
    early_modality_intersection_used: Literal[False]
    phase3_fusion_applied: Literal[False]
    asr_runtime_call_count: Literal[0]
```

`extra="forbid"` chặn thêm key; `Literal[False]` chặn bật cờ. **Kết quả Phase 3+
KHÔNG được nhét vào sidecar record này.** Phơi ra API là một task riêng có chủ
(X4). Cho tới X4, Phase 3–5 là internal + test-driven.

**(c) `max_hypotheses` kế thừa là con số sai ngữ nghĩa.**
[`interfaces.py:1010`](../../../backend/aic/search_v2/interfaces.py) map
`max_hypotheses = caps.max_rows_scored = 9480`. Nhưng
[Phase2A Authority Packet §375](../AIC_SearchV2_Phase2A_Authority_Packet_DRAFT_2026-08-25.md)
nói rõ `9480 = 5 videos × 3 clues/video × 632 max mapped rows/video` —
đó là **ngân sách chấm điểm within-video của Phase 5**, không phải trần
hypothesis của Phase 4.

Kiểm chứng độc lập trong phiên này trên `data/map-keyframes-aic25-b1/map-keyframes`
(873 video, 177 321 official keyframe):

```text
rows/video:  min 24 | p50 163 | p90 401 | p99 558 | max 632 | mean 203.1
632 × 5 × 3 = 9480   ✔ khớp đúng max_rows_scored
```

→ Phase 4 **phải tự khai** `max_hypotheses` chặt hơn (T4.7). Không đọc 9480 như
một ngân sách hypothesis đã được phê duyệt. Đây **không** phải interface
contradiction: Interface Lock §17 đã nói con số Phase 3+ thuộc plan này.

---

## 4. Architecture map Phase 3+

```text
RetrievalBundleV1  (≤1800 candidate, ≤1800 evidence, status ∈ {complete,partial})
        │  T3.1 tạo · T3.2 nhận + fail-closed
        ▼
  group by (video_id, clue_id)              T3.3   lineage giữ nguyên
        ▼
  rank-based channel normalization          T3.4   RRF kernel, KHÔNG cộng raw score
        ▼
  ClueContributionV1 / video                T3.5
        ▼
  video fusion (3 ablation có tên/version)  T3.6
        ▼
AggregationBundleV1  (≤ max_videos)         T3.7
        │
        ▼
  clue order = thứ tự nguồn + temporal_role T4.2   (KHÔNG bịa quan hệ BEFORE/AFTER)
  beam qua các step, bounded                T4.3
  soft scoring + missing/partial            T4.4
        ▼
TemporalBundleV1  (≤ max_hypotheses)        T4.6
        │
        ▼
  chọn video/clue bounded                   T5.1
  service.search_within_video (TÁI DÙNG)    T5.2   ≤632 official row/video
  refinement RetrievalBundleV1              T5.3   evidence mới, identity thật
  temporal rematch (engine Phase 4)         T5.5
        ▼
LocalizationBundleV1                        T5.6
        │
        ├──────────────► VerifierRequestV1  X1 + TVF.1
        │                       ▼
        │                 registry/dispatch TVF.2 ← trigger từ Phase 1C intents
        │                       ▼
        │                 count/relation/negation/comparison   T7.1–T7.4
        │                 trake T8A · qa T8B
        │                       ▼
        │                 VerifierResultV1
        ▼                       │
  final official-frame selection ◄──────────┘  X2 + X3
        ▼
  production order + snapshot + human review  (đường hiện có, KHÔNG đổi)
```

Raw baseline chạy song song và giữ quyền authoritative khi
`downstream_permitted() == False`. Không nhánh nào ở trên được phép thay thế nó
mà không qua X3 + X4.

---

## 5. Dependency DAG

`→` là "phải xong trước".

```text
T3.1 → T3.2 → T3.3 → T3.4 → T3.5 → T3.6 → T3.7 ─┬→ T3.8 ─┐
                                                 ├→ T3.9 ─┼→ T3.10
                                                 └→ X6 ───┘
X6 ─┬→ TVF.1 → TVF.2 → TVF.3 → TVF.4 → TVF.5 → TVF.6
    └→ T7.0

T3.7 → T4.1 → T4.2 → T4.3 → T4.4 → T4.5 → T4.6 ─┬→ T4.7 ─┐
                                                 └→ T4.8 ─┴→ T4.9

T4.6 → T5.1 → T5.2 → T5.3 → T5.4 → T5.5 → T5.6 ─┬→ T5.7 ─┐
                                                 └→ T5.8 ─┴→ T5.9

{T5.6, TVF.6} → X1 → {T7.1, T7.2, T7.3, T7.4}
T7.0 → {T7.1, T7.2, T7.4}
{T7.1..T7.4} → X2 → X3 → X4 → X5
{TVF.6, T5.6} → T8A.1 → T8A.2 → T8A.3 → T8A.4
{TVF.6, T5.6} → T8B.1 → T8B.2 → T8B.3 → T8B.4
{T8A.4, T8B.4} → X5
T7.5 = DEFERRED (không có node phụ thuộc)
```

### LOGICAL_PARALLELISM vs GIT_EXECUTION_ORDER

Đây là hai thứ **khác nhau** và tài liệu này tách bạch chúng.

**Song song về mặt logic** (không có cạnh phụ thuộc giữa chúng):

```text
{T4.*, T5.*}        ⟂  {TVF.*, T7.0}
{T7.1..T7.4}        ⟂  {T8A.*}  ⟂  {T8B.*}
T3.8 (calibration)  ⟂  T3.9 (integration tests)
```

**Nhưng** `PARALLEL_WRITERS_ALLOWED=false`. Hai máy dùng chung một nhánh
`phase2-plus`, một máy ghi tại một thời điểm. Vì vậy song song logic **không**
được chuyển thành song song thực thi. Nó chỉ dùng để **xếp batch handoff** sao
cho máy nhận luôn có việc không bị chặn (§22).

---

## 6. Critical path

**CP-A — tới Search V2 end-to-end độ chính xác cao** (17 node):

```text
T3.1 → T3.2 → T3.3 → T3.4 → T3.5 → T3.6 → T3.7
     → T4.2 → T4.3 → T4.4 → T4.6
     → T5.1 → T5.2 → T5.3 → T5.6
     → X3 → X5
```

**CP-B — tới verifier capability đầu tiên dùng được** (8 node):

```text
T3.1 → T3.7 → X6 → TVF.1 → TVF.2 → TVF.3 → T7.0 → T7.1
```

CP-B ngắn hơn CP-A và **chỉ cần T3.7 + fixture**, không cần Phase 4/5 chạy
thật. Đó là lý do làn 24 GB được thả sớm ở H1 thay vì chờ hết Phase 5.

### Phân loại

| Mức | Task |
|---|---|
| `CRITICAL` | T3.1–T3.7, T4.2–T4.4, T4.6, T5.1–T5.3, T5.6, X3, X6, TVF.1–TVF.3 |
| `HIGH_VALUE` | T3.8–T3.10, T4.5, T4.7–T4.9, T5.4–T5.5, T5.7–T5.9, TVF.4–TVF.6, T7.0–T7.2, T8A.*, T8B.*, X1, X2, X4, X5 |
| `OPTIONAL` | T7.3 (negation, 1 clue), T7.4 (comparison, 2 clue) |
| `DEFERRED` | T7.5 (symbolic_sequence, 0 clue), D-1..D-5 (§24) |

Accuracy-First **không** có nghĩa là làm mọi ý tưởng. T7.3/T7.4 là `OPTIONAL`
vì tổng cộng chúng chạm 3 clue trên 41; T7.5 `DEFERRED` vì chạm 0.

---

## 7. Ownership map — máy 32 GB (33 task)

```text
Phase 3  T3.1 … T3.10        (10)   aggregation/fusion
Phase 4  T4.1 … T4.9         ( 9)   temporal
Phase 5  T5.1 … T5.9         ( 9)   within-video localization
Cross    X2, X3, X4, X5, X6  ( 5)   final scoring, selection, API, E2E, fixtures
```

Lý do: cả ba phase này đọc/ghi cùng một chuỗi bundle liên tiếp và dùng chung
`service.py` + corpus. Tách chúng cho hai máy sẽ tạo ra hai người viết trên cùng
seam — đúng thứ mà `PARALLEL_WRITERS_ALLOWED=false` cấm.

## 8. Ownership map — máy 24 GB (21 task)

```text
Verifier framework  TVF.1 … TVF.6   ( 6)
Phase 7             T7.0 … T7.5     ( 6)   T7.5 = DEFERRED
Phase 8A TRAKE      T8A.1 … T8A.4   ( 4)
Phase 8B QA         T8B.1 … T8B.4   ( 4)
Cross               X1              ( 1)   localization → VerifierRequest fan-out
```

Chia làn này **giữ nguyên** dự kiến ban đầu ở
[`docs/Handoff/24GB/handoff_manifest.json`](../../Handoff/24GB/handoff_manifest.json)
(`intended_later_ownership`). Có đúng **một** điều chỉnh, nêu rõ lý do:

> **X1 (fan-out `LocalizationBundleV1` → `VerifierRequestV1`) giao cho 24 GB,
> không phải 32 GB.** Vì `VerifierRequestV1.payload` là vùng riêng của từng
> verifier, người biết payload cần gì là người viết verifier. Nếu 32 GB viết
> fan-out, mỗi lần thêm verifier lại phải handoff ngược. 32 GB chỉ cam kết
> `LocalizationBundleV1` ổn định (T5.6) — đó là contract, đủ để 24 GB tự dựng
> request.

Bù lại, X2 (`VerifierResultV1` → final scoring) thuộc 32 GB, vì nó chạm thứ tự
kết quả cuối — tài sản của làn 32 GB.

---

## 9. Phase 3 — Video-level Aggregation / Fusion (32 GB, 10 task)

### Trả lời các câu hỏi bắt buộc của Phase 3

| Câu hỏi | Trả lời (bám code thật) |
|---|---|
| Candidate được nạp thế nào? | Qua `RetrievalBundleV1` do T3.1 sản xuất. Không đường nào khác. |
| Evidence link được validate thế nào? | `validate_retrieval_bundle_v1()` đã ép: candidate→evidence tồn tại, cùng `(video_id, frame_idx)`, không evidence mồ côi, không candidate trùng identity. Phase 3 gọi `validate()` lần nữa (fail-closed) chứ không tin caller. |
| Group `(video_id, clue_id)` mà không mất gì? | Group là **index**, không phải phép chiếu. `ClueContributionV1` giữ `candidate_ids` + `evidence_ids` + `channel_ids`; `evidence_id` là khoá tra ngược về `EvidenceRecordV1` đầy đủ (rank, score, frame, provenance dịch). Bundle nguồn được ghim bằng `source_bundle_digest`. |
| Nhiều visual arm gộp thế nào? | Rank-based RRF trên từng `(clue_id, channel_id)` list — **không** cộng raw cosine giữa các arm (invariant 8 của plan REVIEWED). |
| OCR gộp thế nào mà không intersect sớm? | OCR là một `channel_id` bình đẳng trong union. Clue không có OCR hit vẫn giữ nguyên visual contribution. Không phép `∩` nào ở Phase 3. |
| Modality thiếu xử lý sao? | Không có evidence cho `(video, clue)` → clue đó vào `missing_clue_ids` của video đó. Không phải lỗi. |
| Multi-shot xử lý sao? | Chính là lý do group-by-video: clue A ở đầu video, clue C ở cuối video vẫn cộng dồn về **một** `VideoAggregateV1`. 18/25 query là `multi_shot`. |
| Đầu ra cho Phase 4 là gì? | `AggregationBundleV1.videos` đã sắp xếp, ≤ `bounds.max_videos`. |
| Bao nhiêu video sống sót? | `bounds.max_videos`; giá trị khởi điểm kế thừa Phase 2A (`max_videos_for_refinement=5`), calibration ở T3.8. |

---

### T3.1 — Nối `build_retrieval_bundle_v1` vào seam sidecar

```text
TASK_ID=T3.1   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=—                BLOCKS=T3.2, X6
ESTIMATED_SCOPE=S (1 session)
```

**GOAL** — Có một đường production tạo ra `RetrievalBundleV1` thật từ
`pipeline` + `SearchV2RuntimeResult`, mà **không đổi một byte nào** của dict
`search_v2` mà API đang trả.

**WHY_THIS_TASK_EXISTS** — Audit xác nhận:
`docs/Reports/Phase2/Implement/AIC_SearchV2_Phase2B5_Interface_Lock_Implementation_2026-08-28.md`
§13: *"Adapter chưa được nối vào đường production nào"*. Và
[`service.py:1377`](../../../backend/aic/service.py) gọi `.to_record()` rồi vứt
object đi. Không có T3.1 thì Phase 3 không có input.

**ACCURACY_RATIONALE** — Không trực tiếp tăng accuracy; nó là điều kiện cần.
Giá trị accuracy là **âm rủi ro**: nó ngăn Phase 3 đi đường tắt vào
`Mapping[str, Any]` nội bộ của Phase 2B, tức ngăn một lớp lỗi identity/provenance
mà Interface Lock sinh ra để chặn.

**INPUT_CONTRACT** — `SearchV2Pipeline` + `SearchV2RuntimeResult` (object, chưa
`.to_record()`), hoặc failure record dict từ `_search_v2_failure_record`.
**OUTPUT_CONTRACT** — `RetrievalBundleV1` đã `validate()`, hoặc bundle rỗng
hợp lệ ở status raw-authoritative.

**INTERFACE_LOCK_TYPES_USED** — `RetrievalBundleV1`, `build_retrieval_bundle_v1`,
`RAW_AUTHORITATIVE_STATUSES`, `ProvenanceV1`, `ResourceBoundsV1`.

**EXISTING_MODULES_REUSED** —
[`backend/aic/service.py`](../../../backend/aic/service.py) (`search_v2_sidecar`,
`_search_v2_failure_record`),
[`backend/aic/search_v2/interfaces.py`](../../../backend/aic/search_v2/interfaces.py),
[`backend/aic/search_v2/runtime.py`](../../../backend/aic/search_v2/runtime.py)
(chỉ đọc).

**FILES_EXPECTED_TO_MODIFY** — `backend/aic/service.py` (chỉ `search_v2_sidecar`
và một dataclass kết quả mới nội bộ).
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**

1. Thêm `@dataclass(frozen=True) SearchV2SidecarOutcome` trong `service.py`:
   `record: dict` · `bundle: RetrievalBundleV1 | None`.
2. Đổi tên thân hàm hiện tại thành `_search_v2_sidecar_outcome(...)`, trả
   `SearchV2SidecarOutcome`. Ở nhánh thành công: giữ nguyên `result` object,
   gọi `build_retrieval_bundle_v1(pipeline=pipeline, result=result)`, đặt
   `record = result.to_record()`.
3. Bọc lời gọi `build_retrieval_bundle_v1` trong `try/except InterfaceLockError`
   → `bundle = None`, **`record` không đổi**, thêm log. Bundle hỏng không được
   phép làm hỏng sidecar đang có Runtime GO.
4. Ba nhánh `_search_v2_failure_record` → `SearchV2SidecarOutcome(record=..., bundle=None)`.
5. `search_v2_sidecar(...)` giữ nguyên chữ ký cũ, trả `.record` — mọi caller cũ
   không đổi.
6. `SearchOutcome` **không** thêm field ở task này (X4 mới quyết việc phơi ra).
   Bundle được lấy qua `_search_v2_sidecar_outcome` bởi Phase 3 caller nội bộ.

**ALGORITHM/LOGIC** — Không thuật toán. Thuần refactor tách "tạo record" khỏi
"tạo bundle", cả hai từ **cùng một lần chạy retrieval**.

**MUST_PRESERVE** — `search_v2_sidecar()` trả dict giống hệt trước, byte-level.
Số lần gọi retrieval **không đổi** (`raw_baseline_invocation_count=1`,
`supplemental_retrieval_call_count` không đổi). `runtime.py` không sửa.

**MUST_NOT_DO** — Không gọi retrieval lần hai để lấy bundle. Không đổi
`AicSearchV2Sidecar` model. Không set `phase3_fusion_applied`. Không đổi thứ tự
kết quả.

**RESOURCE_BOUNDS** — Không thêm fan-out. Bộ nhớ thêm = một `RetrievalBundleV1`
≤ 1800 evidence, đã bị `max_evidence_bytes = 4 194 304` chặn từ Phase 2A.

**FAILURE_FALLBACK_BEHAVIOR** — `InterfaceLockError` khi build → `bundle=None`,
sidecar record vẫn trả bình thường. Ở status ∈ `RAW_AUTHORITATIVE_STATUSES`,
`bundle=None` là đúng và Phase 3 phải không chạy.

**TESTS_REQUIRED** (`tests/test_aic_service_api.py`, thêm mới)
1. `search_v2_sidecar()` trả dict **bằng đúng** dict trước thay đổi (so sánh với
   fixture hiện có ở `tests/test_aic_service_api.py:529`).
2. `_search_v2_sidecar_outcome()` trả bundle với `interface_version ==
   "search-v2-interface-lock-v1"` và `canonical_digest` ổn định qua 2 lần chạy.
3. Nhánh `authority_failure` → `bundle is None`, record giữ `candidates=[]`.
4. Số lần gọi visual/ocr runner **không tăng** (đếm bằng spy runner).

**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_service_api.py`,
`tests/test_aic_search_v2_runtime.py`, `tests/test_aic_search_v2_interfaces.py`,
`tests/test_aic_regression_invariants.py` phải xanh không sửa.

**DONE_CRITERIA** — Bundle thật dựng được từ đường sidecar cho q12/q16/q17/q22;
dict sidecar không đổi; full AIC suite xanh.

**PROMOTION_GATE** — G-3.1: `PRODUCTION_DICT_UNCHANGED=true`,
`RETRIEVAL_CALL_COUNT_UNCHANGED=true`, `BUNDLE_VALIDATES=true`.

**HANDOFF_IMPACT** — Không. Nằm trong batch H0.

**ROLLBACK/FAIL_CLOSED_BEHAVIOR** — Revert một commit; không có artifact/state
nào bị ghi nên rollback là no-op về dữ liệu.

---

### T3.2 — Module aggregation: nạp, validate, cổng status

```text
TASK_ID=T3.2   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T3.1             BLOCKS=T3.3
ESTIMATED_SCOPE=S
```

**GOAL** — Dựng khung `backend/aic/search_v2/aggregation.py` với đúng một cửa
vào: nhận `RetrievalBundleV1`, fail-closed, và **từ chối chạy** khi
`downstream_permitted() == False`.

**WHY_THIS_TASK_EXISTS** — Interface Lock §15: ở `raw_only`/`refused`/
`authority_failure`, raw baseline giữ quyền authoritative. Nếu cổng này không
nằm ở ngay cửa vào Phase 3, mọi task sau đều có thể vô tình "cứu" một truy vấn
đã fail và tạo ra kết quả giả.

**ACCURACY_RATIONALE** — Ngăn `SILENT_SUCCESS_ON_FAILURE`, một trong các
correctness blocker của Accuracy-First policy §5.

**INPUT_CONTRACT** — `RetrievalBundleV1`.
**OUTPUT_CONTRACT** — `AggregationInput` (nội bộ): bundle đã validate + chỉ mục
`evidence_by_id: dict[str, EvidenceRecordV1]` + `candidate_by_id` + cờ
`permitted: bool`.

**INTERFACE_LOCK_TYPES_USED** — `RetrievalBundleV1`, `InterfaceLockError`,
`DOWNSTREAM_PERMITTED_STATUSES`, `RAW_AUTHORITATIVE_STATUSES`.

**EXISTING_MODULES_REUSED** — `interfaces.py`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/__init__.py` (export).
**NEW_FILES_PROPOSED** — `backend/aic/search_v2/aggregation.py` `NEW_FILE_PROPOSED`,
`tests/test_aic_search_v2_aggregation.py` `NEW_FILE_PROPOSED`.

**IMPLEMENTATION_STEPS**
1. `AggregationError(ValueError)`.
2. `prepare(bundle) -> AggregationInput`: gọi `bundle.validate()`; nếu
   `not bundle.downstream_permitted()` → `permitted=False` và **không** dựng chỉ
   mục.
3. Dựng `evidence_by_id` / `candidate_by_id` một lần, dùng lại cho T3.3–T3.6.
4. Kiểm `bundle.schema_version == INTERFACE_SCHEMA_VERSION` (đã có trong
   `validate`, giữ assert tường minh cho thông điệp rõ).

**ALGORITHM/LOGIC** — Chỉ index hoá, O(len(evidence) + len(candidates)).

**MUST_PRESERVE** — `evidence_id` nguyên văn làm khoá. Thứ tự producer trong
`bundle.evidence` / `bundle.candidates` giữ nguyên (dùng `dict` giữ insertion
order, không `sorted`).

**MUST_NOT_DO** — Không đọc `SearchV2RuntimeResult`. Không "sửa nhẹ" bundle sai
để chạy tiếp. Không catch `InterfaceLockError` rồi tiếp tục.

**RESOURCE_BOUNDS** — ≤1800 evidence + ≤1800 candidate (Phase 2A). Không cấp
phát phụ thuộc corpus.

**FAILURE_FALLBACK_BEHAVIOR** — Bundle invalid → raise, caller giữ raw baseline.
`permitted=False` → trả `AggregationInput` rỗng, Phase 3 phát
`AggregationBundleV1` với `videos=()` và `status` copy từ bundle.

**TESTS_REQUIRED** — status `raw_only` → `permitted False` và `videos` rỗng;
bundle sửa 1 ký tự digest → raise; `complete`/`partial` → `permitted True`.
**REGRESSION_TESTS_REQUIRED** — full `tests/test_aic_*.py`.
**DONE_CRITERIA** — Module import được, 5 status đi đúng nhánh.
**PROMOTION_GATE** — G-3.2: `FAIL_CLOSED_ON_INVALID_BUNDLE=true`,
`RAW_AUTHORITATIVE_BLOCKS_PHASE3=true`.
**HANDOFF_IMPACT** — Không (H0).
**ROLLBACK** — Xoá module mới; không ai gọi nó ngoài test.

---

### T3.3 — Group theo `(video_id, clue_id)` giữ nguyên lineage

```text
TASK_ID=T3.3   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T3.2             BLOCKS=T3.4
ESTIMATED_SCOPE=S
```

**GOAL** — Từ evidence phẳng dựng chỉ mục `(video_id, clue_id) → [evidence]`
mà **không mất** một trường nào: `evidence_id`, `channel_id`, `capability`,
`rank`, `score`, `frame` (cả `frame_idx`, `official_n`, `source_video_id`,
`source_n`), `query_text_sha256`, `query_en_sha256`, `binding_provenance`.

**WHY_THIS_TASK_EXISTS** — Đây là điểm dễ mất dữ liệu nhất trong toàn Phase 3.
Interface Lock §19 cấm 12 phép biến đổi, trong đó 3 phép có thể xảy ra ngay tại
đây: thu gọn OCR one-to-many, dedupe evidence khác `source_n`, và suy
`official_n` từ `frame_idx`.

**ACCURACY_RATIONALE** — OCR one-to-many là bằng chứng thật: q17 có 2 occurrence
(`source_n=7` và `source_n=8`) cùng trỏ `frame_idx=100`. Gộp chúng làm giảm
trọng số OCR của clue đó xuống một nửa một cách tuỳ tiện.

**INPUT_CONTRACT** — `AggregationInput`.
**OUTPUT_CONTRACT** — `dict[tuple[str, str], list[EvidenceRecordV1]]` giữ thứ tự
producer, cộng `dict[str, set[str]]` video → clue có mặt.

**INTERFACE_LOCK_TYPES_USED** — `EvidenceRecordV1`, `CandidateRecordV1`,
`OfficialFrameRefV1`.
**EXISTING_MODULES_REUSED** — `aggregation.py` (T3.2).
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/aggregation.py`.
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. Duyệt `bundle.evidence` **theo đúng thứ tự**; khoá `(item.frame.video_id, item.clue_id)`.
2. Không dedupe gì cả ở bước này — validator bundle đã đảm bảo không có bản sao
   hoàn toàn trùng (`C16`).
3. Dựng `candidate_ids` cho mỗi nhóm bằng cách tra ngược qua
   `candidate_by_id`: candidate nào chứa `evidence_id` đó.
4. Ghi `missing = set(all_clue_ids) - present_clue_ids[video]` cho từng video.

**ALGORITHM/LOGIC**

```text
for ev in bundle.evidence (thứ tự producer):
    groups[(ev.frame.video_id, ev.clue_id)].append(ev)
    present[ev.frame.video_id].add(ev.clue_id)
missing[v] = [c.clue_id for c in bundle.clues if c.clue_id not in present[v]]
```

Độ phức tạp O(E). `missing` giữ đúng thứ tự `bundle.clues`, không `sorted`.

**MUST_PRESERVE** — Hai evidence khác `source_n` là **hai quan sát**. Thứ tự
producer. Một clue không được vừa `contributing` vừa `missing`
(`VideoAggregateV1.validate()` sẽ ép, nhưng ta phải đúng từ đây).

**MUST_NOT_DO** — Không `set()` trên evidence. Không gộp theo `frame_idx` rồi
bỏ `source_n`. Không dùng `official_n` để suy `frame_idx` hay ngược lại. Không
`sorted()` trên bất cứ list nào ở bước này.

**RESOURCE_BOUNDS** — ≤1800 evidence; số nhóm ≤ min(1800, videos × 3).

**FAILURE_FALLBACK_BEHAVIOR** — `evidence_id` không tra được về candidate nào →
`AggregationError` (validator đã cấm evidence mồ côi; nếu xảy ra là bug, fail
closed).

**TESTS_REQUIRED**
1. q17 với `_ocr_one_to_many` runner → nhóm `(L01_V001, sem-001)` chứa **đủ 2**
   evidence OCR với `source_n` 7 và 8, cộng evidence visual.
2. q22 (`partial`, ASR unavailable) → visual evidence còn nguyên, `missing_clue_ids`
   không chứa clue có visual.
3. Property test: `sum(len(g) for g in groups.values()) == len(bundle.evidence)`
   — không mất, không nhân bản.
4. Mọi trường của `EvidenceRecordV1` còn nguyên sau group (so sánh dataclass).

**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_search_v2_interfaces.py` (C06,
C10, C16) phải xanh.
**DONE_CRITERIA** — Property test lossless xanh trên cả 25 query fixture.
**PROMOTION_GATE** — G-3.3: `EVIDENCE_COUNT_CONSERVED=true`,
`OCR_ONE_TO_MANY_PRESERVED=true`, `NO_EARLY_INTERSECTION=true`.
**HANDOFF_IMPACT** — Không (H0).
**ROLLBACK** — Hàm thuần, xoá được.

---

### T3.4 — Chuẩn hoá điểm theo rank (RRF kernel), không cộng raw score

```text
TASK_ID=T3.4   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T3.3             BLOCKS=T3.5
ESTIMATED_SCOPE=S
```

**GOAL** — Biến `(rank, score)` của nhiều channel không cùng thang đo thành một
đại lượng cộng được, bằng **rank** chứ không bằng **raw score**.

**WHY_THIS_TASK_EXISTS** — `EvidenceRecordV1.score` đến từ arm khác nhau:
arm1/2/3 là cosine của ba encoder khác nhau, `ocr_b` là điểm lexical. Cộng
thẳng là vô nghĩa. Plan REVIEWED invariant 8 cấm việc đó, và §16 của brief cũng
cấm giả định raw score so sánh được.

**ACCURACY_RATIONALE** — RRF là chính công thức mà baseline production đang dùng
và là thứ đã đưa 3 arm về một danh sách suốt Round 1. Dùng lại kernel đã được
chứng minh thay vì phát minh một normalization mới là lựa chọn ít rủi ro nhất
cho accuracy.

**INPUT_CONTRACT** — nhóm `(video_id, clue_id) → [EvidenceRecordV1]`.
**OUTPUT_CONTRACT** — `dict[(video_id, clue_id, channel_id), float]` +
`dict[(video_id, clue_id), float]` (đã cộng qua channel).

**INTERFACE_LOCK_TYPES_USED** — `EvidenceRecordV1`, `CHANNELS`.
**EXISTING_MODULES_REUSED** — [`backend/aic/fusion.py`](../../../backend/aic/fusion.py):
`DEFAULT_RRF_K` (= 3) và **công thức** của `rrf_detailed`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/aggregation.py`.
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. `import DEFAULT_RRF_K from backend.aic.fusion` — **không** copy hằng số.
2. `rrf_weight(rank1: int) -> float = 1.0 / (DEFAULT_RRF_K + (rank1 - 1))`.
   `EvidenceRecordV1.rank` là 1-based (`>= 1`); `rrf_detailed` dùng `rank0`
   0-based. Chuyển đổi phải tường minh và có test parity.
3. Điểm channel = tổng `rrf_weight` của mọi evidence thuộc channel đó.
4. Điểm clue trong video = tổng điểm channel (union modality, không nhân).

**ALGORITHM/LOGIC**

```text
w(ev)                = 1 / (DEFAULT_RRF_K + ev.rank - 1)
channel_score(v,c,ch)= Σ w(ev)  cho ev thuộc (v, c, ch)
clue_score(v,c)      = Σ_ch channel_score(v,c,ch)
```

Cộng (không max) là có chủ ý: hai occurrence OCR khác `source_n` là hai bằng
chứng, và §19.1/19.7 cấm coi chúng là một.

**MUST_PRESERVE** — `EvidenceRecordV1.score` gốc **không bị ghi đè**; điểm chuẩn
hoá là giá trị dẫn xuất, ghi vào `extensions` ở T3.6. Tie-break dùng đúng quy
tắc của `rrf_detailed`: `(-score, first_seen_rank)`.

**MUST_NOT_DO** — Không cộng/trung bình raw cosine giữa các arm. Không min-max
normalize theo query (không ổn định giữa các lần chạy). Không sửa `fusion.py`.

**RESOURCE_BOUNDS** — O(E) = ≤1800 phép cộng float.

**FAILURE_FALLBACK_BEHAVIOR** — `rank < 1` không thể xảy ra (validator ép), nếu
xảy ra → `AggregationError`.

**TESTS_REQUIRED**
1. **Parity test**: dựng một danh sách frame-level, chạy `rrf_detailed` và chạy
   `rrf_weight` cộng tay → hai điểm bằng nhau tới `1e-12`. Đây là test chống
   trôi công thức.
2. Channel thiếu (clue không có OCR) không làm giảm điểm visual của clue đó.
3. Hai occurrence OCR khác `source_n` cho điểm > một occurrence.
4. Đổi `score` raw của evidence mà giữ nguyên `rank` → điểm chuẩn hoá **không đổi**.

**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_fuse_diversify.py`,
`tests/test_aic_scoring.py` xanh; `fusion.py` không đổi (kiểm bằng `git diff`).
**DONE_CRITERIA** — Parity test xanh; test 4 chứng minh độc lập với thang raw.
**PROMOTION_GATE** — G-3.4: `RAW_SCORE_NOT_SUMMED_ACROSS_SPACES=true`,
`RRF_KERNEL_PARITY=true`.
**HANDOFF_IMPACT** — Không (H0).
**ROLLBACK** — Hàm thuần.

---

### T3.5 — Dựng `ClueContributionV1`

```text
TASK_ID=T3.5   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T3.4             BLOCKS=T3.6
ESTIMATED_SCOPE=S
```

**GOAL** — Mỗi `(video_id, clue_id)` thành đúng một `ClueContributionV1` hợp lệ.

**WHY_THIS_TASK_EXISTS** — Đây là đơn vị mà `VideoAggregateV1` yêu cầu, và là
nơi lineage phải sống sót qua ranh giới 3→4.

**ACCURACY_RATIONALE** — Giữ `evidence_ids` đầy đủ cho phép Phase 5 và verifier
quay lại đúng bằng chứng gốc thay vì phải retrieve lại — tránh mất/lệch bằng
chứng giữa các phase.

**INPUT_CONTRACT** — nhóm T3.3 + điểm T3.4.
**OUTPUT_CONTRACT** — `tuple[ClueContributionV1, ...]` cho mỗi video.

**INTERFACE_LOCK_TYPES_USED** — `ClueContributionV1`, `CHANNELS`.
**EXISTING_MODULES_REUSED** — `aggregation.py`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/aggregation.py`.
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. `evidence_ids` = mọi `evidence_id` của nhóm, **thứ tự producer**, không sorted.
2. `candidate_ids` = candidate chứa các evidence đó, khử trùng lặp nhưng giữ thứ
   tự xuất hiện đầu tiên.
3. `channel_ids` = channel riêng biệt, sắp theo `CHANNEL_ORDER` (thứ tự xác định,
   không phải thứ tự ngẫu nhiên của `set`).
4. `score` = `clue_score(v, c)` từ T3.4.
5. Gọi `.validate()` ngay khi dựng.

**ALGORITHM/LOGIC** — Ánh xạ thuần, không quyết định.

**MUST_PRESERVE** — `evidence_ids` ≥ 1 (validator ép). `channel_ids ⊆ CHANNELS`.
**MUST_NOT_DO** — Không cắt bớt `evidence_ids` để "gọn". Không bỏ `candidate_ids`.
**RESOURCE_BOUNDS** — ≤ videos × 3 contribution.
**FAILURE_FALLBACK_BEHAVIOR** — `InterfaceLockError` từ `validate()` → bug, fail
closed, không nuốt.

**TESTS_REQUIRED** — round-trip `to_record()/from_record()`; `channel_ids` theo
`CHANNEL_ORDER` ổn định qua 2 lần chạy; contribution rỗng evidence bị từ chối.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — 25 query fixture đều dựng được contribution hợp lệ.
**PROMOTION_GATE** — G-3.5: `CONTRIBUTION_VALIDATES=true`, `LINEAGE_COMPLETE=true`.
**HANDOFF_IMPACT** — Không (H0).
**ROLLBACK** — Hàm thuần.

---

### T3.6 — Fusion mức video: 3 chiến lược có tên và version

```text
TASK_ID=T3.6   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T3.5             BLOCKS=T3.7
ESTIMATED_SCOPE=M
```

**GOAL** — Từ các `ClueContributionV1` của một video, tính `VideoAggregateV1.score`
theo **ba chiến lược đặt tên**, chọn được bằng tham số, mặc định là chiến lược
bảo thủ nhất.

**WHY_THIS_TASK_EXISTS** — Plan REVIEWED C8 yêu cầu đúng ba ablation này và hoãn
learned fusion. Interface Lock §10 nói `score` là container mờ, tham số thuật
toán ghi vào `extensions`.

**ACCURACY_RATIONALE** — 18/25 query là `multi_shot`: video đúng thường là video
**phủ nhiều clue**, không phải video có một frame điểm cao nhất. Coverage phải
vào công thức. Nhưng chưa có ground truth để chọn công thức tốt nhất (xem §19),
nên ba chiến lược cùng tồn tại và việc chọn thuộc calibration T3.8 + người.

**INPUT_CONTRACT** — contributions + `missing_clue_ids` của một video +
`bundle.clues` (để biết `required`).
**OUTPUT_CONTRACT** — `VideoAggregateV1` đã validate.

**INTERFACE_LOCK_TYPES_USED** — `VideoAggregateV1`, `ClueContributionV1`,
`ClueIdentityV1`.
**EXISTING_MODULES_REUSED** — `aggregation.py`; `ClueIdentityV1.required` từ
Phase 1B.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/aggregation.py`.
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. `FUSION_STRATEGIES = ("clue_rrf_sum", "normalized_soft_coverage", "weighted_coverage_penalty")`.
2. Mỗi chiến lược là một hàm thuần `(contributions, clues) -> float`.
3. `strategy` là **tham số bắt buộc** của hàm fuse (không default ẩn).
4. Ghi vào `VideoAggregateV1.extensions`:
   `{"fusion_strategy": ..., "fusion_version": "phase3-fusion-v1", "rrf_k": DEFAULT_RRF_K, "clue_scores": {...}, "coverage": ...}`.
5. Kiểm `RESERVED_EXTENSION_KEYS` không bị dùng (validator ép, nhưng test tường minh).

**ALGORITHM/LOGIC**

```text
S1 clue_rrf_sum                = Σ_c contribution.score
S2 normalized_soft_coverage    = (Σ_c contribution.score / Σ_c max_c) × (|present| / |clues|)
S3 weighted_coverage_penalty   = S2 × Π_{c ∈ missing, c.required} penalty
                                 penalty là tham số, mặc định cấu trúc = 1.0
                                 (tức chưa phạt) cho tới khi T3.8 hiệu chỉnh
```

`max_c` = điểm clue lớn nhất của clue `c` trên **toàn bộ** video của bundle này —
là hằng số theo query, giữ chuẩn hoá ổn định trong một truy vấn.

Mặc định = `S1` (`clue_rrf_sum`): ít giả định nhất, gần baseline RRF nhất, và
không phạt gì. `S2`/`S3` chỉ bật sau khi có bằng chứng.

**MUST_PRESERVE** — Một clue không thể vừa contributing vừa missing. Thứ tự
`contributions` theo thứ tự `bundle.clues`.
**MUST_NOT_DO** — Không learned fusion. Không tự chọn `S3` làm mặc định. Không
đặt số phạt nếu chưa có phép đo (§18). Không giấu identity vào `extensions`.
**RESOURCE_BOUNDS** — O(videos × 3).
**FAILURE_FALLBACK_BEHAVIOR** — Chiến lược lạ → `AggregationError` (không im
lặng rơi về mặc định).

**TESTS_REQUIRED**
1. Ba chiến lược cho ba thứ tự khác nhau trên một input dựng sẵn — chứng minh
   chúng thật sự khác nhau.
2. Video phủ 2/2 clue xếp trên video phủ 1/2 clue có điểm frame cao hơn, dưới
   `S2` (đây chính là hành vi `multi_shot` cần).
3. `extensions` chứa `fusion_strategy` + `fusion_version`; không chứa key nào
   thuộc `RESERVED_EXTENSION_KEYS`.
4. Determinism: chạy 2 lần cho cùng bytes output.

**REGRESSION_TESTS_REQUIRED** — full AIC suite; production ordering không đổi
(Phase 3 chưa nối vào production).
**DONE_CRITERIA** — 3 chiến lược chạy được trên 25 query, mặc định `S1`.
**PROMOTION_GATE** — G-3.6: `STRATEGY_EXPLICIT=true`, `NO_INVENTED_PENALTY=true`,
`DETERMINISTIC=true`.
**HANDOFF_IMPACT** — Không (H0).
**ROLLBACK** — Đổi `strategy` về `S1`; không cần revert code.

---

### T3.7 — Phát `AggregationBundleV1` có bound

```text
TASK_ID=T3.7   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T3.6             BLOCKS=T3.8, T3.9, X6, T4.1
ESTIMATED_SCOPE=S
```

**GOAL** — Phát `AggregationBundleV1` hợp lệ: video đã sắp xếp, cắt đúng
`bounds.max_videos`, `truncated` đúng, `source_bundle_digest` ghim bundle nguồn.

**WHY_THIS_TASK_EXISTS** — Đây là ranh giới 3→4. `AggregationBundleV1.validate()`
sẽ raise nếu `len(videos) > bounds.max_videos`, nên việc cắt phải nằm ở producer.

**ACCURACY_RATIONALE** — Cắt là nơi accuracy bị mất nếu làm sai. Vì vậy `truncated`
phải luôn đúng, và T3.8 phải đo xem `max_videos` hiện tại có cắt mất đáp án không.

**INPUT_CONTRACT** — `VideoAggregateV1` chưa sắp xếp + `RetrievalBundleV1` gốc.
**OUTPUT_CONTRACT** — `AggregationBundleV1`.

**INTERFACE_LOCK_TYPES_USED** — `AggregationBundleV1`, `VideoAggregateV1`,
`ResourceBoundsV1`, `ProvenanceV1`, `QueryIdentityV1`.
**EXISTING_MODULES_REUSED** — `interfaces.py`; `canonical_payload_sha256` từ
[`query_plan.py`](../../../backend/aic/search_v2/query_plan.py).
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/aggregation.py`.
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. Sắp video theo `(-score, video_id)` — `video_id` là tie-break xác định.
2. Cắt còn `bounds.max_videos`.
3. `bounds` = copy `bundle.bounds` với `truncated = bundle.bounds.truncated or
   (số video trước cắt > max_videos)`.
4. `provenance` = copy `bundle.provenance` với `producer="search-v2-phase3-aggregation"`,
   `producer_version="phase3-aggregation-v1"`. Các digest authority **giữ nguyên**.
5. `source_bundle_digest = bundle.canonical_digest`.
6. `status`/`stop_reasons` copy từ bundle; thêm `"PHASE3_VIDEO_BOUND_TRUNCATED"`
   vào `stop_reasons` khi có cắt.
7. `.validate()`.

**ALGORITHM/LOGIC** — Sort + slice, không heuristic.

**MUST_PRESERVE** — `source_bundle_digest` phải bằng đúng `canonical_digest` của
bundle vào. Digest authority của `ProvenanceV1` không được đổi.
**MUST_NOT_DO** — Không cắt im lặng (thiếu `truncated`/`stop_reasons`). Không
đặt `max_videos` mới trong task này (đó là T3.8). Không sort theo thứ tự không
xác định.
**RESOURCE_BOUNDS** — Output ≤ `max_videos` (khởi điểm 5, kế thừa Phase 2A
`max_videos_for_refinement`). Đây là **giá trị kế thừa, không phải số mới**.
**FAILURE_FALLBACK_BEHAVIOR** — status raw-authoritative → `videos=()` (validator
ép), `status` giữ nguyên.

**TESTS_REQUIRED**
1. `len(videos) <= bounds.max_videos` luôn đúng trên 25 query.
2. Ép 6 video với `max_videos=5` → `truncated is True` và `stop_reasons` chứa
   `PHASE3_VIDEO_BOUND_TRUNCATED`.
3. `source_bundle_digest == bundle.canonical_digest`.
4. `status='raw_only'` → `videos == ()`, validate xanh.
5. Determinism bytes qua 2 lần chạy (`canonical_bytes()`).

**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_search_v2_interfaces.py` toàn bộ.
**DONE_CRITERIA** — Bundle 3→4 phát được cho cả 25 query; digest ổn định.
**PROMOTION_GATE** — G-3.7: `BOUNDED=true`, `TRUNCATION_SIGNALLED=true`,
`PROVENANCE_CHAINED=true`, `DETERMINISTIC=true`.
**HANDOFF_IMPACT** — Đây là artifact mà X6 đóng gói cho làn 24 GB.
**ROLLBACK** — Không có state ngoài; xoá được.

---

### T3.8 — Calibration bound Phase 3 (đo, không phát minh số)

```text
TASK_ID=T3.8   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T3.7             BLOCKS=T3.10
ESTIMATED_SCOPE=M
```

**GOAL** — Trả lời bằng số đo: `max_videos = 5` có cắt mất video đúng không, và
chiến lược fusion nào (`S1`/`S2`/`S3`) xếp video đúng cao hơn.

**WHY_THIS_TASK_EXISTS** — §26 của brief cấm phát minh con số. `max_videos=5` là
giá trị **kế thừa** từ Phase 2A, chưa từng được kiểm chứng ở tầng aggregation.
Bằng chứng Round 1 cho thấy đáp án người chọn từng nằm ở hạng frame 91 — cần đo
xem điều đó tương ứng hạng **video** thứ mấy.

**ACCURACY_RATIONALE** — Nếu video đúng nằm ngoài top-5 thì Phase 4/5 không bao
giờ có cơ hội. Đây là điểm thắt cổ chai accuracy lớn nhất của toàn kế hoạch.

**INPUT_CONTRACT** — 25 query current-year + 9 case regression Round 1.
**OUTPUT_CONTRACT** — báo cáo đo dưới `docs/Reports/Phase3/` +
`runs/phase3_calib/` (artifact, không commit trừ khi được yêu cầu).

**INTERFACE_LOCK_TYPES_USED** — `AggregationBundleV1` (đọc), `ResourceBoundsV1`.
**EXISTING_MODULES_REUSED** — `aggregation.py`;
[`docs/Reports/Round1/AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json`](../../Reports/Round1/AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json);
[`AIC_BTC_Round1_Query_Forensics_2026-08-21.csv`](../../Reports/Round1/AIC_BTC_Round1_Query_Forensics_2026-08-21.csv).
**FILES_EXPECTED_TO_MODIFY** — không (chỉ thêm script + report).
**NEW_FILES_PROPOSED** — `scripts/aic_searchv2_calibrate.py` `NEW_FILE_PROPOSED`,
`docs/Reports/Phase3/AIC_SearchV2_Phase3_Bound_Calibration_<date>.md` `NEW_FILE_PROPOSED`.

**IMPLEMENTATION_STEPS**
1. Chạy Phase 2B sidecar thật cho 25 query → 25 `RetrievalBundleV1`.
2. Chạy T3.2–T3.7 với `max_videos ∈ {5, 10, 20, 50}` × `strategy ∈ {S1, S2, S3}`.
3. **Cái gì đo được:** với 9 case Round 1 có `round1_submitted.video_id`, tính
   hạng của video đó trong `AggregationBundleV1.videos`.
4. **Cái gì KHÔNG đo được:** đúng/sai tuyệt đối — `expected_ground_truth =
   NEEDS_GROUND_TRUTH` cho cả 9 case. Báo cáo **phải** ghi rõ điều này.
5. Metric chính: `video_rank_of_round1_submission` (không phải "accuracy").
6. Metric phụ: `truncated_rate`, `distinct_videos_before_cut`, thời gian.
7. Đề xuất giá trị + dải, **người** chọn và ký.

**ALGORITHM/LOGIC** — Sweep tham số, không tối ưu tự động.

**MUST_PRESERVE** — Không dùng output của Phase 3 làm ground truth cho chính
Phase 3 (invariant 15 của plan REVIEWED). `round1_submitted` là **lựa chọn của
người vận hành**, không phải đáp án BTC — báo cáo phải nói đúng như vậy.
**MUST_NOT_DO** — Không tự promote giá trị. Không gọi "accuracy" cái không có
GT. Không sửa giá trị Phase 2A profile (`LOCKED_PROFILE_DIGEST` bị pin).
**RESOURCE_BOUNDS** — 25 query × 12 tổ hợp = 300 lần chạy aggregation trên bundle
đã có sẵn (không chạy lại retrieval) → rẻ và hữu hạn.
**FAILURE_FALLBACK_BEHAVIOR** — Thiếu artifact/corpus → báo `MEASUREMENT_BLOCKED`,
không suy đoán.

**TESTS_REQUIRED** — smoke test cho script trên fixture nhỏ; test rằng script
**không** ghi vào `backend/`.
**REGRESSION_TESTS_REQUIRED** — full AIC suite (script không được đổi hành vi).
**DONE_CRITERIA** — Có bảng số thật + đề xuất giá trị + ghi rõ giới hạn bằng chứng.
**PROMOTION_GATE** — G-3.8: `MEASURED_NOT_INVENTED=true`,
`NO_GT_OVERCLAIM=true`, `HUMAN_DECISION_PENDING=true`.
**HANDOFF_IMPACT** — Không. Nhưng kết quả có thể đổi `bounds` mà làn 24 GB thấy
trong fixture X6 → nếu đổi, phải phát lại fixture.
**ROLLBACK** — Chỉ là report; không có gì để rollback.

---

### T3.9 — Integration/replay test Phase 3 trên 25 query

```text
TASK_ID=T3.9   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T3.7             BLOCKS=T3.10
ESTIMATED_SCOPE=M
```

**GOAL** — Test tầng C (integration): `RetrievalBundleV1 → AggregationBundleV1`
chạy đúng trên toàn bộ 25 query fixture, không chỉ q12/q16/q17/q22.

**WHY_THIS_TASK_EXISTS** — Interface test dùng 4 query đại diện. Phase 3 chạm
mọi hình dạng clue (1/2/3 clue, `context` role của q24, ASR-unavailable của q22).

**ACCURACY_RATIONALE** — q24 là query **duy nhất** có `temporal_role="context"`.
Nếu Phase 3 xử lý sai clue context, lỗi đó chỉ lộ ra ở q24.

**INPUT_CONTRACT** — `tests/fixtures/aic_search_v2_phase1c_intents_v1.jsonl`.
**OUTPUT_CONTRACT** — test suite.
**INTERFACE_LOCK_TYPES_USED** — tất cả của Phase 3.
**EXISTING_MODULES_REUSED** — pattern `_pipeline()` / `_bundle()` của
[`tests/test_aic_search_v2_interfaces.py:66-124`](../../../tests/test_aic_search_v2_interfaces.py)
— tái dùng, không viết harness thứ hai.
**FILES_EXPECTED_TO_MODIFY** — `tests/test_aic_search_v2_aggregation.py`.
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. `pytest.mark.parametrize` trên 25 `query_id`.
2. Với mỗi query: dựng bundle bằng fake runner (không cần corpus thật), chạy
   Phase 3, `assert` bundle hợp lệ + bounded + digest ổn định.
3. Subtest riêng cho q24 (`context`), q22 (`partial`), q16 (3 clue), q17 (OCR).
4. Property test bảo toàn evidence trên cả 25.

**ALGORITHM/LOGIC** — không.
**MUST_PRESERVE** — Dùng đúng fixture Phase 1C hiện có, không tạo fixture query mới.
**MUST_NOT_DO** — Không gọi corpus/encoder thật trong unit test (chậm và phụ
thuộc artifact).
**RESOURCE_BOUNDS** — 25 case × fake runner, < vài giây.
**FAILURE_FALLBACK_BEHAVIOR** — n/a.
**TESTS_REQUIRED** — chính nó.
**REGRESSION_TESTS_REQUIRED** — full AIC suite; số test tăng phải giải thích được.
**DONE_CRITERIA** — 25/25 xanh.
**PROMOTION_GATE** — G-3.9: `ALL_25_QUERIES_PASS=true`.
**HANDOFF_IMPACT** — Không (H0).
**ROLLBACK** — Xoá test.

---

### T3.10 — Promotion gate Phase 3

```text
TASK_ID=T3.10  OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T3.8, T3.9       BLOCKS=T4.1 (chỉ về mặt quy trình)
ESTIMATED_SCOPE=S
```

**GOAL** — Viết báo cáo Phase 3 và chốt `PHASE3_STATUS`.

**WHY_THIS_TASK_EXISTS** — Invariant 18 của plan REVIEWED: mỗi phase kết thúc
bằng `GO`/`MODIFY`/`DROP` độc lập, không tự động chạy tiếp.

**ACCURACY_RATIONALE** — Gate là nơi phát hiện overclaim trước khi nó lan sang
Phase 4.

**INPUT_CONTRACT** — output T3.1–T3.9.
**OUTPUT_CONTRACT** — `docs/Reports/Phase3/AIC_SearchV2_Phase3_Implementation_<date>.md`
`NEW_FILE_PROPOSED`.
**INTERFACE_LOCK_TYPES_USED** — không (tài liệu).
**EXISTING_MODULES_REUSED** — cấu trúc report của
`docs/Reports/Phase2/Implement/`.
**FILES_EXPECTED_TO_MODIFY** — `docs/Plans/Current/CURRENT_WORKING_STATE.md`.
**NEW_FILES_PROPOSED** — report Phase 3.

**IMPLEMENTATION_STEPS** — dán output thật (không mô tả), điền bảng gate
G-3.1…G-3.9, ghi bound đã đo, ghi cái chưa đo được, chốt verdict.

**ALGORITHM/LOGIC** — không.
**MUST_PRESERVE** — Dán output runtime thật; verdict mặc định `BLOCKED` tới khi
có bằng chứng.
**MUST_NOT_DO** — Không tự ký `APPROVED` thay người. Không trích số từ report
khác mà không kiểm lại.
**RESOURCE_BOUNDS** — n/a.
**FAILURE_FALLBACK_BEHAVIOR** — Gate nào đỏ → `PHASE3_STATUS=BLOCKED`, không sang
Phase 4.
**TESTS_REQUIRED** — không.
**REGRESSION_TESTS_REQUIRED** — full AIC suite dán vào report.
**DONE_CRITERIA** — Report có `1719+` passed thật và bảng gate đầy đủ.
**PROMOTION_GATE** — G-3.10: mọi G-3.x = PASS.
**HANDOFF_IMPACT** — Kết thúc batch H0 → chuẩn bị H1.
**ROLLBACK** — n/a.

---

## 10. Phase 4 — Coarse Typed Temporal Reasoning (32 GB, 9 task)

### Phát hiện quan trọng nhất khi audit Phase 4

Plan REVIEWED C9 liệt kê một bộ quan hệ công khai:
`BEFORE, AFTER, START_OF_VIDEO, END_OF_VIDEO, FIRST, LAST, NEAR, APPROX_GAP,
WITHIN_WINDOW, SAME_SHOT`.

**Bộ quan hệ đó chưa tồn tại trong code.** Phase 1B thật sự chỉ phát ra:

```text
SemanticClueV1.temporal_role ∈ {"none", "event", "context"}
SemanticConstraintV1.kind    ∈ {"temporal_marker", "quantity_marker"}
```

(`backend/aic/search_v2/semantic_structurer.py:451-482`,
`backend/aic/search_v2/query_plan.py:530-538`)

Đo trên 25 query: `event=23`, `none=17`, `context=1`.

**Kết luận:** Phase 4 **không được** phát minh một typed-relation vocabulary mà
Phase 1B không sinh ra được — đó sẽ là semantic overclaim (bịa ngữ nghĩa cho
truy vấn). Tín hiệu thứ tự hợp pháp duy nhất đang có là:

```text
1. thứ tự clue trong nguồn  (sem-001 → sem-002 → sem-003, theo block đọc)
2. temporal_role            (event = có thứ tự | context = nền, không thứ tự | none)
3. temporal_marker          (constraint literal, bám source span)
```

Điều đó là đủ cho pattern R2/R1_NEW thật: *"mở đầu … tiếp đó … kết thúc"* được
kể **theo đúng thứ tự đọc**. Mở rộng vocabulary quan hệ = đổi Phase 1B = authority
mới → `DEFERRED` (D-2, §24).

**Nguyên thuỷ so sánh thời gian đã có sẵn.**
[`backend/aic/trake.py:206-222`](../../../backend/aic/trake.py) định nghĩa
`_time_key(candidate) = (candidate.frame_id, candidate.row.n)` với lý do đã đo:
*"614 consecutive pairs across 192 videos share a frame_idx"* — so sánh
`frame_idx` một mình sẽ loại nhầm các cặp đó. Phase 4 **dùng lại đúng khoá này**,
không phát minh khoá thời gian mới.

---

### T4.1 — Nguyên thuỷ thứ tự thời gian dùng chung

```text
TASK_ID=T4.1   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T3.7             BLOCKS=T4.2
ESTIMATED_SCOPE=S
```

**GOAL** — Một hàm khoá thời gian duy nhất, dùng chung Phase 4 / Phase 5 / Phase 8A,
hoạt động trên `OfficialFrameRefV1`.

**WHY_THIS_TASK_EXISTS** — `trake.py._time_key` chạy trên `retrieval.Candidate`
(có `CorpusRow`). Phase 4 chỉ có `OfficialFrameRefV1` (`frame_idx` + `official_n |
None`). Cần một khoá tương đương mà **không** cần corpus, và không được lặng lẽ
đổi ngữ nghĩa so với TRAKE.

**ACCURACY_RATIONALE** — Nếu Phase 4 và TRAKE dùng hai định nghĩa "trước/sau"
khác nhau, một tuple hợp lệ với TRAKE có thể bị Phase 4 loại — mất đáp án.

**INPUT_CONTRACT** — `OfficialFrameRefV1`.
**OUTPUT_CONTRACT** — `tuple[int, int]` sắp xếp được.
**INTERFACE_LOCK_TYPES_USED** — `OfficialFrameRefV1`.
**EXISTING_MODULES_REUSED** — `backend/aic/trake.py` (chỉ đọc, làm chuẩn đối chiếu).
**FILES_EXPECTED_TO_MODIFY** — không.
**NEW_FILES_PROPOSED** — `backend/aic/search_v2/temporal.py` `NEW_FILE_PROPOSED`,
`tests/test_aic_search_v2_temporal.py` `NEW_FILE_PROPOSED`.

**IMPLEMENTATION_STEPS**
1. `def frame_time_key(frame: OfficialFrameRefV1) -> tuple[int, int]:
   return (frame.frame_idx, frame.official_n if frame.official_n is not None else 0)`.
2. Docstring nêu rõ: `official_n is None` nghĩa là *"arm không khẳng định ordinal"*
   (Interface Lock §6), và `0` ở đây là **sentinel sắp xếp**, tuyệt đối không phải
   một `n` được suy ra.
3. Test parity với `trake._time_key` trên input tương đương.

**ALGORITHM/LOGIC** — `frame_idx` dẫn (nó là thứ được nộp), `official_n` phá hoà.

**MUST_PRESERVE** — Ngữ nghĩa hệt `trake._time_key`. `frame_idx` là submittable
identity; `official_n` là source ordinal.
**MUST_NOT_DO** — Không suy `official_n` từ `frame_idx`. Không dùng `pts_time`/
`fps` (test `C09` sẽ đỏ nếu tên biến chứa các chuỗi đó). Không đổi `trake.py`.
**RESOURCE_BOUNDS** — O(1).
**FAILURE_FALLBACK_BEHAVIOR** — n/a (hàm thuần).
**TESTS_REQUIRED** — parity với `_time_key`; hai frame cùng `frame_idx` khác
`official_n` sắp xếp ổn định; `official_n=None` không crash.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_trake.py`,
`tests/test_aic_trake_ranking.py` xanh.
**DONE_CRITERIA** — parity test xanh.
**PROMOTION_GATE** — G-4.1: `TEMPORAL_KEY_PARITY_WITH_TRAKE=true`,
`NO_PTS_OR_FPS=true`.
**HANDOFF_IMPACT** — Không (H2).
**ROLLBACK** — Hàm thuần.

---

### T4.2 — Mô hình thứ tự clue từ Phase 1B

```text
TASK_ID=T4.2   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T4.1             BLOCKS=T4.3
ESTIMATED_SCOPE=S
```

**GOAL** — Quyết định clue nào tham gia thứ tự, clue nào không, và thứ tự đó là gì.

**WHY_THIS_TASK_EXISTS** — Xem phần mở đầu §10: chỉ có 3 tín hiệu hợp pháp.
q24 (`context,event,event`) là case duy nhất chứng minh `context` phải bị loại
khỏi ràng buộc thứ tự.

**ACCURACY_RATIONALE** — Nếu ép clue `context` (mô tả bối cảnh chung, không phải
một khoảnh khắc) vào chuỗi thời gian, mọi hypothesis của q24 sẽ sai thứ tự và
video đúng bị đẩy xuống.

**INPUT_CONTRACT** — `AggregationBundleV1` + `tuple[ClueIdentityV1, ...]` (từ
`RetrievalBundleV1` gốc — Phase 3 phải chuyển tiếp `clues`, xem MUST_PRESERVE).
**OUTPUT_CONTRACT** — `OrderedClueModel`: `ordered: tuple[str, ...]` (clue_id
theo thứ tự) + `unordered: tuple[str, ...]`.

**INTERFACE_LOCK_TYPES_USED** — `ClueIdentityV1`, `AggregationBundleV1`.
**EXISTING_MODULES_REUSED** — `semantic_structurer.py` (chỉ để đối chiếu ngữ nghĩa
`temporal_role`).
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/temporal.py`;
`backend/aic/search_v2/aggregation.py` (chuyển tiếp `clues` qua `extensions`).
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. `AggregationBundleV1` **không** mang `clues` (chỉ `query`). Phase 3 ghi
   `extensions["clues"] = [clue.to_record() for clue in bundle.clues]` ở T3.7 —
   đây là metadata optional hợp lệ (§4), **không** phải giấu identity: `clue_id`
   nằm trong `RESERVED_EXTENSION_KEYS` nên phải để nguyên dạng danh sách record
   `ClueIdentityV1`, không phải key top-level. *(Điều chỉnh này thuộc T3.7; T4.2
   là consumer.)*
2. `ordered` = clue có `temporal_role == "event"`, giữ thứ tự `bundle.clues`.
3. `unordered` = clue có `temporal_role ∈ {"none", "context"}`.
4. `len(ordered) < 2` → không có ràng buộc thứ tự nào áp dụng được; Phase 4 vẫn
   chạy nhưng phát đúng một hypothesis/video (xem T4.3).

**ALGORITHM/LOGIC** — Lọc + giữ thứ tự nguồn. Không NLP, không heuristic từ khoá.

**MUST_PRESERVE** — Thứ tự `bundle.clues` = thứ tự block nguồn của Phase 1B.
`clue_excerpt_sha256` không đổi.
**MUST_NOT_DO** — Không parse lại text truy vấn để đoán thứ tự. Không coi
`context` là `event`. Không sắp lại clue theo điểm.
**RESOURCE_BOUNDS** — ≤3 clue.
**FAILURE_FALLBACK_BEHAVIOR** — `extensions["clues"]` thiếu → `TemporalError`,
fail closed (không đoán thứ tự).
**TESTS_REQUIRED** — q24 → `ordered=(sem-002, sem-003)`, `unordered=(sem-001,)`;
q16 → `ordered` đủ 3; q12 (1 clue `event`) → `len(ordered)==1`; q1 (1 clue `none`)
→ `ordered` rỗng.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_search_v2_semantic_structurer.py` xanh.
**DONE_CRITERIA** — 4 hình dạng trên đều đúng.
**PROMOTION_GATE** — G-4.2: `CONTEXT_CLUE_EXCLUDED_FROM_ORDER=true`,
`SOURCE_ORDER_PRESERVED=true`, `NO_INVENTED_RELATIONS=true`.
**HANDOFF_IMPACT** — Không (H2).
**ROLLBACK** — Hàm thuần.

---

### T4.3 — Sinh hypothesis có bound (beam qua các step)

```text
TASK_ID=T4.3   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T4.2             BLOCKS=T4.4
ESTIMATED_SCOPE=M
```

**GOAL** — Với mỗi video, sinh ≤ `B` hypothesis thứ tự, với `B` là tham số bắt
buộc, **không có default ẩn**.

**WHY_THIS_TASK_EXISTS** — Enumerate đầy đủ là `F^k` (F frame/clue, k clue) —
không bounded. §26 và Accuracy-First §4 (`UNBOUNDED_QUERY_WORK`) cấm điều đó.

**ACCURACY_RATIONALE** — Beam giữ nhiều giả thuyết thay vì ép một; Phase 5 còn
cần các phương án thay thế (brief §17: *"Không collapse hết evidence về một
frame nếu Phase 5 vẫn cần alternatives"*).

**INPUT_CONTRACT** — `VideoAggregateV1` + `OrderedClueModel` + `evidence_by_id`
+ `beam_width: int`.
**OUTPUT_CONTRACT** — `list[TemporalHypothesisV1]` cho mỗi video.

**INTERFACE_LOCK_TYPES_USED** — `TemporalHypothesisV1`, `TemporalStepV1`,
`OfficialFrameRefV1`.
**EXISTING_MODULES_REUSED** — `temporal.py` (T4.1/T4.2);
`backend/aic/trake.py` chỉ làm tham chiếu khái niệm (không import solver TRAKE —
TRAKE giải bài toán khác: chọn tuple để nộp, không phải xếp hạng video).
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/temporal.py`.
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. Với video `v`, mỗi clue `c ∈ ordered`: lấy frame ứng viên = frame của evidence
   thuộc `(v, c)`, khử trùng theo `(frame_idx, official_n, source_n)`, sắp theo
   điểm chuẩn hoá giảm dần, cắt còn `max_frames_per_step` (tham số bắt buộc).
2. Duyệt `ordered` theo thứ tự; giữ tối đa `beam_width` hypothesis một phần.
3. Mở rộng: chỉ nhận frame `f` cho step `i` nếu
   `frame_time_key(f) > frame_time_key(step[i-1].frame)` — ràng buộc **mềm**:
   nếu không frame nào thoả, giữ nhánh với cờ `order_violation=True` trong
   `extensions` thay vì vứt (xem T4.4).
4. Clue `unordered` **không** thành step; chúng vào `TemporalHypothesisV1.extensions
   ["unordered_clue_ids"]` và đóng góp điểm ở T4.4.
5. Clue `ordered` không có evidence ở video này → `missing_clue_ids`, không bịa step.
6. `order_index` dense từ 0 theo đúng thứ tự step thực có (validator ép).

**ALGORITHM/LOGIC**

```text
beam = [ [] ]
for i, clue in enumerate(ordered):
    if clue has no evidence in v: missing += [clue]; continue
    nxt = []
    for partial in beam:
        for f in candidate_frames(v, clue)[:max_frames_per_step]:
            nxt.append(partial + [(clue, f, monotonic_ok(partial, f))])
    beam = top(nxt, beam_width, key=partial_score)
```

Công việc ≤ `beam_width × max_frames_per_step × len(ordered)` mỗi video,
`len(ordered) ≤ 3`.

**MUST_PRESERVE** — `evidence_ids` của mỗi step trỏ evidence thật của bundle gốc.
`order_index` dense từ 0, không trùng.
**MUST_NOT_DO** — Không default `beam_width`/`max_frames_per_step`. Không loại
cứng nhánh vi phạm thứ tự (R2 §5.2: temporal là soft constraint). Không sinh
step cho clue thiếu.
**RESOURCE_BOUNDS** — `hypotheses/video ≤ beam_width`;
`tổng ≤ max_videos × beam_width`. Giá trị cấu trúc an toàn khi chưa hiệu chỉnh:
`beam_width = 1`, `max_frames_per_step = 1` (greedy). Đó là **mức tối thiểu về
cấu trúc**, không phải một ngân sách được phát minh. Giá trị lớn hơn phải qua T4.7.
**FAILURE_FALLBACK_BEHAVIOR** — Không clue `ordered` nào có evidence → phát 1
hypothesis rỗng step với toàn bộ clue trong `missing_clue_ids`; video vẫn giữ
điểm aggregation của nó.
**TESTS_REQUIRED**
1. `beam_width` không truyền → `TypeError` (bắt buộc).
2. `beam_width=2` → ≤2 hypothesis/video.
3. Chuỗi frame ngược thứ tự → nhánh vẫn tồn tại với `order_violation=True`, không
   bị xoá.
4. q16 (3 clue `event`) → step có `order_index` 0,1,2 dense.
5. Clue thiếu evidence → vào `missing_clue_ids`, không có step giả.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — Bound tôn trọng trên 25 query với nhiều `beam_width`.
**PROMOTION_GATE** — G-4.3: `BOUNDED_HYPOTHESES=true`, `NO_DEFAULT_BUDGET=true`,
`SOFT_NOT_HARD_ORDER=true`.
**HANDOFF_IMPACT** — Không (H2).
**ROLLBACK** — `beam_width=1` là hành vi tối thiểu, an toàn.

---

### T4.4 — Chấm điểm mềm + missing/partial clue

```text
TASK_ID=T4.4   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T4.3             BLOCKS=T4.5
ESTIMATED_SCOPE=M
```

**GOAL** — Cho mỗi hypothesis một `score` phản ánh: chất lượng evidence, mức tuân
thủ thứ tự, và mức phủ clue — mà không biến temporal thành hard filter.

**WHY_THIS_TASK_EXISTS** — R2 §5.2: các từ "mở đầu/tiếp đó/kết thúc" là soft
constraint; biên clip và mô tả của người có sai số. Hard filter sẽ loại video đúng.

**ACCURACY_RATIONALE** — Đây là chỗ `ranking-quality` (5/9 case Round 1) được cải
thiện: video có đủ clue **đúng thứ tự** phải vượt video có một frame điểm cao.

**INPUT_CONTRACT** — hypothesis chưa chấm + điểm clue từ Phase 3.
**OUTPUT_CONTRACT** — `TemporalHypothesisV1.score` + `extensions` ghi thành phần.
**INTERFACE_LOCK_TYPES_USED** — `TemporalHypothesisV1`, `TemporalStepV1`.
**EXISTING_MODULES_REUSED** — điểm chuẩn hoá T3.4.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/temporal.py`.
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. `step.score` = điểm chuẩn hoá RRF của evidence được chọn cho step đó.
2. `evidence_term` = Σ `step.score`.
3. `order_term` = tỉ lệ cặp liên tiếp thoả `frame_time_key` tăng (0..1).
4. `coverage_term` = `len(steps) / len(ordered)` khi `ordered` khác rỗng, ngược
   lại 1.0.
5. `unordered_term` = Σ điểm clue của `unordered_clue_ids` có mặt ở video này.
6. `score = evidence_term × order_weight(order_term) + unordered_term`, với
   `order_weight` là hàm **tham số hoá**, mặc định cấu trúc = hằng 1.0 (chưa
   thưởng/phạt) cho tới khi T4.7 hiệu chỉnh.
7. `extensions` ghi cả 4 thành phần + `temporal_version="phase4-temporal-v1"`.

**ALGORITHM/LOGIC** — Tổ hợp tuyến tính, mọi hệ số tường minh trong `extensions`.

**MUST_PRESERVE** — Hypothesis vi phạm thứ tự vẫn tồn tại với điểm thấp hơn,
không bị xoá. `missing_clue_ids` không rỗng vẫn là kết quả hợp lệ (partial).
**MUST_NOT_DO** — Không đặt trọng số bằng trực giác (§26). Không loại hypothesis
theo ngưỡng cứng. Không dùng điểm raw cosine.
**RESOURCE_BOUNDS** — O(hypotheses × steps) ≤ `max_videos × beam_width × 3`.
**FAILURE_FALLBACK_BEHAVIOR** — Không hypothesis nào → bundle `hypotheses=()`,
`status` giữ, `stop_reasons += "PHASE4_NO_HYPOTHESIS"`.
**TESTS_REQUIRED** — thứ tự đúng ≥ thứ tự sai khi mọi thứ khác bằng nhau; thiếu
1/3 clue vẫn ra hypothesis hợp lệ; `order_weight` mặc định không đổi thứ hạng so
với chỉ `evidence_term` (chứng minh "chưa hiệu chỉnh = trung tính").
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — 3 test trên xanh; mọi hệ số hiện trong `extensions`.
**PROMOTION_GATE** — G-4.4: `SOFT_CONSTRAINT=true`, `NO_INVENTED_WEIGHTS=true`,
`PARTIAL_IS_VALID=true`.
**HANDOFF_IMPACT** — Không (H2).
**ROLLBACK** — Trọng số trung tính = hành vi Phase 3 thuần.

---

### T4.5 — Sự kiện lặp lại và multi-shot

```text
TASK_ID=T4.5   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T4.4             BLOCKS=T4.6
ESTIMATED_SCOPE=S
```

**GOAL** — Xử lý đúng khi một clue khớp nhiều thời điểm trong cùng video (sự kiện
lặp), và khi các clue nằm ở các shot cách xa nhau.

**WHY_THIS_TASK_EXISTS** — q2 mô tả *"công trình thuỷ lợi lần lượt xuất hiện bốn
lần"* — sự kiện lặp là có thật trong bộ đề. Và 18/25 query là `multi_shot`.

**ACCURACY_RATIONALE** — Nếu một clue chỉ được phép khớp một frame, hypothesis
đúng có thể bị chặn bởi một frame khớp mạnh nhưng sai vị trí thời gian.

**INPUT_CONTRACT** — beam của T4.3.
**OUTPUT_CONTRACT** — beam đã cho phép nhiều lần khớp, có đánh dấu.
**INTERFACE_LOCK_TYPES_USED** — `TemporalStepV1`, `TemporalHypothesisV1`.
**EXISTING_MODULES_REUSED** — `temporal.py`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/temporal.py`.
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. Một `frame_idx` **không** được dùng cho hai step trong cùng hypothesis (hai
   sự kiện khác nhau không thể là cùng một frame nộp).
2. Nhưng cùng một clue **được phép** xuất hiện ở nhiều hypothesis khác nhau với
   frame khác nhau — đó là cách biểu diễn sự kiện lặp.
3. `extensions["repeat_candidates"][clue_id]` ghi số vị trí thời gian riêng biệt
   mà clue đó khớp trong video (đo được, hữu ích cho verifier count sau này).
4. Multi-shot: **không** ràng buộc khoảng cách thời gian tối đa giữa các step —
   R2 chỉ ra clue có thể cách nhau cả video.

**ALGORITHM/LOGIC** — Ràng buộc `frame_idx` phân biệt trong một hypothesis; không
ràng buộc khoảng cách.
**MUST_PRESERVE** — Không giới hạn khoảng cách shot. `TrakeAnswer` cần frame phân
biệt — quy tắc (1) giữ Phase 4 tương thích với ràng buộc đó.
**MUST_NOT_DO** — Không đặt trần khoảng cách thời gian (sẽ giết multi-shot).
Không gộp các lần lặp thành một.
**RESOURCE_BOUNDS** — không tăng: vẫn `beam_width × max_frames_per_step × 3`.
**FAILURE_FALLBACK_BEHAVIOR** — Không đủ frame phân biệt cho k step → hypothesis
ngắn hơn + `missing_clue_ids`, không lỗi.
**TESTS_REQUIRED** — hai step không bao giờ chung `frame_idx`; một clue khớp 3 vị
trí → xuất hiện trong nhiều hypothesis; hai clue cách nhau 20 000 `frame_idx` vẫn
hợp lệ.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_trake.py` (ràng buộc monotonic).
**DONE_CRITERIA** — 3 test trên xanh.
**PROMOTION_GATE** — G-4.5: `DISTINCT_FRAME_PER_STEP=true`, `NO_GAP_CEILING=true`.
**HANDOFF_IMPACT** — Không (H2).
**ROLLBACK** — Hàm thuần.

---

### T4.6 — Phát `TemporalBundleV1`

```text
TASK_ID=T4.6   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T4.5             BLOCKS=T4.7, T4.8, T5.1
ESTIMATED_SCOPE=S
```

**GOAL** — Ranh giới 4→5 hợp lệ, bounded, có provenance chuỗi.

**WHY_THIS_TASK_EXISTS** — `TemporalBundleV1.validate()` ép
`len(hypotheses) <= bounds.max_hypotheses`. Giá trị kế thừa 9480 là **sai ngữ
nghĩa** (§3c) nên Phase 4 phải tự khai giá trị chặt.

**ACCURACY_RATIONALE** — Bound chặt buộc Phase 4 phải xếp hạng tốt, không đẩy
việc chọn xuống Phase 5.

**INPUT_CONTRACT** — hypothesis đã chấm + `AggregationBundleV1`.
**OUTPUT_CONTRACT** — `TemporalBundleV1`.
**INTERFACE_LOCK_TYPES_USED** — `TemporalBundleV1`, `ResourceBoundsV1`,
`ProvenanceV1`.
**EXISTING_MODULES_REUSED** — `interfaces.py`, `canonical_payload_sha256`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/temporal.py`.
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. Sắp hypothesis theo `(-score, video_id, hypothesis_id)`.
2. `bounds` = copy của aggregation bounds **với `max_hypotheses` ghi đè** bằng
   `max_videos × beam_width` (dẫn xuất, không phát minh). Ghi lý do vào
   `extensions["max_hypotheses_derivation"] = "max_videos * beam_width"`.
3. Cắt + set `truncated` + `stop_reasons += "PHASE4_HYPOTHESIS_BOUND_TRUNCATED"`.
4. `provenance.producer="search-v2-phase4-temporal"`,
   `producer_version="phase4-temporal-v1"`; digest authority giữ nguyên.
5. `source_bundle_digest = sha256(aggregation.canonical_bytes())`.
   *(Lưu ý: `AggregationBundleV1` **không** có field `canonical_digest`; nó có
   `canonical_bytes()`. Đây là khác biệt có thật so với `RetrievalBundleV1` —
   phải dùng đúng, có test.)*
6. `hypothesis_id` = `f"hyp-{index:06d}"` theo thứ tự sau khi sắp — ổn định.

**ALGORITHM/LOGIC** — Sort + slice.
**MUST_PRESERVE** — `max_hypotheses` do Phase 4 khai, **không** dùng 9480 kế thừa.
Digest chuỗi provenance.
**MUST_NOT_DO** — Không phát `hypotheses` khi status raw-authoritative *(chú ý:
`TemporalBundleV1.validate()` **không** ép điều này như `AggregationBundleV1` —
producer phải tự giữ; có test riêng)*. Không đặt `max_hypotheses` bằng số nghĩ ra.
**RESOURCE_BOUNDS** — `≤ max_videos × beam_width`.
**FAILURE_FALLBACK_BEHAVIOR** — `hypotheses=()` + `PHASE4_NO_HYPOTHESIS`.
**TESTS_REQUIRED**
1. `len(hypotheses) <= bounds.max_hypotheses` trên 25 query.
2. `bounds.max_hypotheses != 9480` (chống kế thừa nhầm) — test tường minh.
3. `source_bundle_digest` khớp `sha256(aggregation.canonical_bytes())`.
4. `status='raw_only'` → `hypotheses == ()` (producer-enforced).
5. Determinism bytes.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_search_v2_interfaces.py`.
**DONE_CRITERIA** — 5 test xanh.
**PROMOTION_GATE** — G-4.6: `BOUNDED=true`, `NO_INHERITED_9480=true`,
`RAW_AUTHORITATIVE_EMPTY=true`, `DETERMINISTIC=true`.
**HANDOFF_IMPACT** — Không (H2).
**ROLLBACK** — Xoá module.

---

### T4.7 — Calibration `beam_width`, `max_frames_per_step`, `order_weight`

```text
TASK_ID=T4.7   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T4.6             BLOCKS=T4.9
ESTIMATED_SCOPE=M
```

**GOAL** — Đo, đề xuất, để người chốt ba tham số của Phase 4.

**WHY_THIS_TASK_EXISTS** — T4.3/T4.4 cố tình không có default. Phải có phép đo
mới được chọn số.

**ACCURACY_RATIONALE** — `beam_width=1` là an toàn nhưng có thể quá tham lam;
việc mở rộng phải trả bằng bằng chứng, không bằng cảm giác.

**INPUT_CONTRACT** — 25 query + 9 case Round 1.
**OUTPUT_CONTRACT** — báo cáo đo + đề xuất dải.
**INTERFACE_LOCK_TYPES_USED** — `TemporalBundleV1` (đọc).
**EXISTING_MODULES_REUSED** — `scripts/aic_searchv2_calibrate.py` (T3.8), mở rộng.
**FILES_EXPECTED_TO_MODIFY** — `scripts/aic_searchv2_calibrate.py`.
**NEW_FILES_PROPOSED** — `docs/Reports/Phase4/AIC_SearchV2_Phase4_Bound_Calibration_<date>.md`
`NEW_FILE_PROPOSED`.

**IMPLEMENTATION_STEPS** — sweep `beam_width ∈ {1,2,4,8}` ×
`max_frames_per_step ∈ {1,2,4}` × `order_weight ∈ {neutral, linear, quadratic}`;
đo `video_rank_of_round1_submission`, `hypothesis_count`, `truncated_rate`, thời
gian; báo cáo bảng; **người** chọn.

**ALGORITHM/LOGIC** — sweep, không auto-tune.
**MUST_PRESERVE** — không GT ⇒ không gọi là "accuracy" (§19).
**MUST_NOT_DO** — không tự promote; không sửa Phase 2A profile.
**RESOURCE_BOUNDS** — 25 × 36 = 900 lần chạy trên bundle có sẵn.
**FAILURE_FALLBACK_BEHAVIOR** — thiếu artifact → `MEASUREMENT_BLOCKED`.
**TESTS_REQUIRED** — smoke test script.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — bảng số thật + đề xuất + giới hạn bằng chứng.
**PROMOTION_GATE** — G-4.7: `MEASURED_NOT_INVENTED=true`, `HUMAN_DECISION_PENDING=true`.
**HANDOFF_IMPACT** — Không (H2).
**ROLLBACK** — report.

---

### T4.8 — Integration test Phase 4

```text
TASK_ID=T4.8   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T4.6             BLOCKS=T4.9
ESTIMATED_SCOPE=S
```

**GOAL** — Test Phase 4 trên 25 query + các case thứ tự đặc thù.
**WHY_THIS_TASK_EXISTS** — q16 (3 event), q24 (context đầu), q2/q4/q5/q7/q8/q14/
q20/q21 (2 event) là 4 hình dạng thứ tự khác nhau.
**ACCURACY_RATIONALE** — 8 query `event,event` là lõi multi-shot; sai ở đây là
sai 1/3 bộ đề.
**INPUT_CONTRACT** — fixture Phase 1C. **OUTPUT_CONTRACT** — test suite.
**INTERFACE_LOCK_TYPES_USED** — toàn bộ Phase 4.
**EXISTING_MODULES_REUSED** — harness `_pipeline()`/`_bundle()`.
**FILES_EXPECTED_TO_MODIFY** — `tests/test_aic_search_v2_temporal.py`.
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — parametrize 25 query; subtest cho 4 hình dạng; property
test: mọi `evidence_id` trong step đều tồn tại trong bundle gốc.
**ALGORITHM/LOGIC** — không.
**MUST_PRESERVE** — dùng fixture có sẵn.
**MUST_NOT_DO** — không gọi corpus thật.
**RESOURCE_BOUNDS** — nhanh.
**FAILURE_FALLBACK_BEHAVIOR** — n/a.
**TESTS_REQUIRED** — chính nó.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — 25/25 xanh.
**PROMOTION_GATE** — G-4.8: `ALL_25_QUERIES_PASS=true`, `EVIDENCE_IDS_RESOLVABLE=true`.
**HANDOFF_IMPACT** — Không (H2).
**ROLLBACK** — xoá test.

---

### T4.9 — Promotion gate Phase 4

```text
TASK_ID=T4.9   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T4.7, T4.8       BLOCKS=T5.1 (quy trình)
ESTIMATED_SCOPE=S
```

Cấu trúc y hệt T3.10, đổi phạm vi sang Phase 4.
**OUTPUT_CONTRACT** — `docs/Reports/Phase4/AIC_SearchV2_Phase4_Implementation_<date>.md`
`NEW_FILE_PROPOSED`. **PROMOTION_GATE** — G-4.9: mọi G-4.x = PASS.
**MUST_NOT_DO** — không tự ký APPROVED. **HANDOFF_IMPACT** — không (H2 tiếp tục
sang Phase 5).

---

## 11. Phase 5 — Within-Video Localization + Temporal Rematch (32 GB, 9 task)

### Tài sản đã có — Phase 5 KHÔNG được viết lại

[`AicSearchService.search_within_video`](../../../backend/aic/service.py) (dòng
1723) đã tồn tại, đã có test, và làm đúng việc Phase 5 cần:

```text
- chấm điểm TOÀN BỘ official mapped keyframe của một video
- không global top-100 filter, không density fill, không shot pruning, không RRF
- sắp xếp xác định: (-score, row.n, row.frame_idx)
- trả CorpusRow → có sẵn cả n VÀ frame_idx, không phải suy ra
```

Test đã chứng minh điều Phase 5 cần nhất
([`tests/test_aic_service_api.py:369`](../../../tests/test_aic_service_api.py)):
frame `1725` **vắng mặt** trong global top-5 nhưng **vẫn tìm được** trong video.
Đó chính xác là failure mode `ranking-quality` của Round 1.

**Ngân sách đã được Phase 2A tính sẵn cho việc này.** Đo trong phiên này trên
`data/map-keyframes-aic25-b1/map-keyframes` (873 video):

```text
rows/video: min 24 | p50 163 | p90 401 | p99 558 | max 632
632 × 5 videos × 3 clues = 9480 = max_rows_scored   (Phase2A Authority Packet §375)
```

Nghĩa là Phase 5 **đã có bound hợp pháp, dẫn xuất từ corpus thật, do người khoá
ở Phase 2A** — không cần phát minh số nào cho khối lượng chấm điểm.

### Quyết định D-P5-EVIDENCE — evidence mới của Phase 5 ở đâu

Phase 5 sinh **quan sát mới** (điểm của frame chưa từng vào top-100). Nhưng:

- `LocalizationRecordV1.evidence_ids` yêu cầu ≥1 evidence;
- `LocalizationBundleV1` **không có** field `evidence`;
- thêm field required = breaking change (Interface Lock §4) → cấm;
- nhét bảng evidence vào `extensions` = giấu provenance (§19.10) → cấm.

**Quyết định:** Phase 5 phát **một `RetrievalBundleV1` thứ hai** ("refinement
bundle") chứa evidence within-video, rồi `LocalizationBundleV1.source_bundle_digest`
ghim đúng refinement bundle đó.

Vì sao hợp lệ:

- `RetrievalBundleV1` chính là "tập candidate+evidence bound theo query, có
  identity và provenance" — đúng thứ Phase 5 cần chứa;
- `ProvenanceV1.producer` là chuỗi tự do, tồn tại chính để phân biệt producer;
- validator ép nguyên vẹn mọi invariant (không mồ côi, không trùng identity,
  bounded, frame identity đúng);
- liên kết ngược về bundle Phase 2B ghi ở `extensions["parent_bundle_digest"]` —
  metadata optional, hợp lệ theo §4;
- **không** đổi một dòng nào của `interfaces.py`.

Phương án thay thế nếu người phản đối: mở `LocalizationBundleV2` có field
`evidence`. Đó là interface version mới + migration (§4) và **phải do người
quyết**, không phải agent. Ghi ở §24 D-3.

---

### T5.1 — Chọn video/clue có bound từ `TemporalBundleV1`

```text
TASK_ID=T5.1   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T4.6             BLOCKS=T5.2
ESTIMATED_SCOPE=S
```

**GOAL** — Từ hypothesis chọn ra danh sách `(video_id, clue_id)` hữu hạn để tinh
chỉnh, kèm văn bản truy vấn đúng authority cho từng clue.

**WHY_THIS_TASK_EXISTS** — `search_within_video` cần `(video_id, query_vi/query_en)`.
Việc chọn cặp nào và dùng text nào là quyết định của Phase 5, không phải của
service.

**ACCURACY_RATIONALE** — Round 1 cho thấy video đúng thường **đã** ở trong tập
ứng viên; cái sai là frame. Vì vậy tinh chỉnh phải phủ đủ video (không chỉ top-1).

**INPUT_CONTRACT** — `TemporalBundleV1` + `PerClueEnglishResolver`.
**OUTPUT_CONTRACT** — `tuple[RefinementTarget, ...]`:
`(video_id, clue_id, query_vi, query_en, query_en_sha256, binding_provenance)`.

**INTERFACE_LOCK_TYPES_USED** — `TemporalBundleV1`, `ClueIdentityV1`,
`ResourceBoundsV1`.
**EXISTING_MODULES_REUSED** —
[`backend/aic/search_v2/english_authority.py`](../../../backend/aic/search_v2/english_authority.py)
(`PerClueEnglishResolver`) — **cùng resolver** mà Phase 2B dùng, để
`binding_provenance` và `query_en_sha256` khớp nhau giữa hai phase.
**FILES_EXPECTED_TO_MODIFY** — không.
**NEW_FILES_PROPOSED** — `backend/aic/search_v2/localization.py` `NEW_FILE_PROPOSED`,
`tests/test_aic_search_v2_localization.py` `NEW_FILE_PROPOSED`.

**IMPLEMENTATION_STEPS**
1. Lấy video riêng biệt từ `bundle.hypotheses`, giữ thứ tự hypothesis (đã sắp theo
   điểm), cắt còn `bounds.max_videos`.
2. Với mỗi video, lấy clue cần tinh chỉnh = clue trong step **và** clue trong
   `missing_clue_ids` (clue thiếu chính là clue đáng đi tìm lại nhất), cắt còn
   `bounds.max_clues_per_video`.
3. Với mỗi clue, hỏi resolver để lấy đúng `query_en` + `query_en_sha256` +
   `binding_provenance` mà Phase 2B đã dùng.
4. Khử trùng `(video_id, clue_id)`.

**ALGORITHM/LOGIC** — Chọn + cắt, thứ tự xác định.
**MUST_PRESERVE** — `binding_provenance` và `query_en_sha256` **bằng đúng** giá
trị Phase 2B dùng cho clue đó. Nếu resolver không cấp được → clue đó bị bỏ qua với
`stop_reason`, không tự dịch.
**MUST_NOT_DO** — Không tự dịch, không ghép text từ nhiều clue, không dùng full
query text thay cho clue text (đó là lỗi query-tower truncation mà Phase 1B sinh
ra để tránh).
**RESOURCE_BOUNDS** — `≤ max_videos × max_clues_per_video = 5 × 3 = 15` target.
**FAILURE_FALLBACK_BEHAVIOR** — Resolver lỗi cho một clue → bỏ clue đó,
`stop_reasons += "PHASE5_CLUE_AUTHORITY_UNAVAILABLE"`, tiếp tục các clue khác.
**TESTS_REQUIRED** — ≤15 target trên mọi query; `query_en_sha256` khớp evidence
Phase 2B của cùng clue; clue `missing` vẫn được chọn để tinh chỉnh.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_search_v2_english_authority.py`.
**DONE_CRITERIA** — 3 test xanh.
**PROMOTION_GATE** — G-5.1: `BOUNDED_TARGETS=true`, `AUTHORITY_TEXT_REUSED=true`,
`NO_SELF_TRANSLATION=true`.
**HANDOFF_IMPACT** — Không (H2).
**ROLLBACK** — Hàm thuần.

---

### T5.2 — Adapter over `search_within_video` (tái dùng, không viết lại)

```text
TASK_ID=T5.2   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T5.1             BLOCKS=T5.3
ESTIMATED_SCOPE=M
```

**GOAL** — Gọi `service.search_within_video` cho từng target và thu về hàng đã
chấm điểm, có `n` và `frame_idx` thật từ `CorpusRow`.

**WHY_THIS_TASK_EXISTS** — Engine đã có. Task này là **adapter**, giống hệt vai
trò của `_search_v2_visual_channel` với `run_arm`.

**ACCURACY_RATIONALE** — Đây là bước mua lại chính xác đã mất: từ ≤100 slot toàn
cục lên tới **toàn bộ** ≤632 official frame của video được chọn.

**INPUT_CONTRACT** — `RefinementTarget` + `AicSearchService`.
**OUTPUT_CONTRACT** — `list[WithinVideoCandidate]` đã cắt bound.
**INTERFACE_LOCK_TYPES_USED** — chưa (chuyển sang locked type ở T5.3).
**EXISTING_MODULES_REUSED** — `service.search_within_video`, `service.video_rows`,
`service.corpus`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/localization.py`.
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. Gọi `service.search_within_video(video_id=..., query_vi=..., query_en=...,
   query_id=f"{query_id}:{clue_id}", arm_name=<cấu hình>, allow_nmt=False)`.
2. `allow_nmt=False` **bắt buộc**: bản dịch phải đến từ per-clue English authority
   (T5.1), không phải NMT tại chỗ.
3. Đo và ghi `len(outcome.candidates)` vào usage (số row đã chấm).
4. Cắt còn `max_frames_per_clue` (tham số bắt buộc, không default).
5. Cache theo `(video_id, clue_id)` trong một request để không gọi hai lần.

**ALGORITHM/LOGIC** — Không thêm thuật toán chấm điểm. Encoder được gọi tối đa
`≤3` lần cho `≤3` clue text và tái dùng qua các video (đo và assert).

**MUST_PRESERVE** — `WithinVideoCandidate.row` là `CorpusRow` → `row.n` và
`row.frame_idx` là giá trị **authoritative**, dùng nguyên. Sắp xếp của
`search_within_video` giữ nguyên.
**MUST_NOT_DO** — Không sửa `search_within_video`. Không bật `allow_nmt`. Không
dùng `frame_override`/densify (sinh frame không phải official keyframe — xem D-4).
Không tính `pts_time`.
**RESOURCE_BOUNDS** — Row chấm điểm `≤ 15 targets × 632 = 9480` = đúng
`max_rows_scored` của Phase 2A. Encode `≤3`. Đây là bound **dẫn xuất, đã khoá**,
không phát minh.
**FAILURE_FALLBACK_BEHAVIOR** — `KeyError` (video không có trong corpus) →
bỏ target, `stop_reasons += "PHASE5_VIDEO_NOT_IN_CORPUS"`. `TranslationUnavailable`
→ bỏ target, ghi lý do. Không target nào chạy được → Phase 5 trả bundle rỗng và
Phase 4 output giữ quyền.
**TESTS_REQUIRED**
1. Số lần gọi encoder ≤ số clue riêng biệt (spy).
2. `allow_nmt=False` được truyền (spy).
3. Tổng row chấm điểm ≤ `max_rows_scored`.
4. `row.n`/`row.frame_idx` đi thẳng, không tính toán (so với `service.frame_row`).
5. Video thiếu trong corpus → skip có lý do, không raise ra ngoài.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_service_api.py` (test
within-video hiện có phải xanh không sửa).
**DONE_CRITERIA** — 5 test xanh.
**PROMOTION_GATE** — G-5.2: `ENGINE_REUSED_NOT_REIMPLEMENTED=true`,
`ROWS_SCORED_WITHIN_PHASE2A_BUDGET=true`, `NO_NMT=true`.
**HANDOFF_IMPACT** — Không (H2).
**ROLLBACK** — Bỏ gọi adapter; Phase 4 output vẫn dùng được.

---

### T5.3 — Refinement `RetrievalBundleV1` (evidence mới, identity thật)

```text
TASK_ID=T5.3   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T5.2             BLOCKS=T5.4
ESTIMATED_SCOPE=M
```

**GOAL** — Đóng gói quan sát within-video thành `RetrievalBundleV1` hợp lệ theo
quyết định D-P5-EVIDENCE.

**WHY_THIS_TASK_EXISTS** — Xem D-P5-EVIDENCE ở đầu §11.
**ACCURACY_RATIONALE** — Evidence mới phải truy ngược được, nếu không thì
verifier và người review không kiểm chứng được đề xuất của Phase 5.

**INPUT_CONTRACT** — `WithinVideoCandidate` theo target + `RetrievalBundleV1` gốc.
**OUTPUT_CONTRACT** — refinement `RetrievalBundleV1` đã validate.
**INTERFACE_LOCK_TYPES_USED** — `RetrievalBundleV1`, `EvidenceRecordV1`,
`CandidateRecordV1`, `OfficialFrameRefV1`, `ProvenanceV1`, `ResourceBoundsV1`.
**EXISTING_MODULES_REUSED** — `interfaces.py`;
[`backend/aic/frame_identity.py`](../../../backend/aic/frame_identity.py)
(`AuthoritativeFrameResolver`) để **kiểm chứng** `(video_id, n) → frame_idx`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/localization.py`.
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. Mỗi `WithinVideoCandidate` → một `EvidenceRecordV1`:
   - `evidence_id = f"ev-p5-{index:06d}"` — namespace **riêng**, không đụng
     `ev-NNNNNN` của Phase 2B (R4: không tái đánh số evidence cũ);
   - `frame = OfficialFrameRefV1(video_id=row.video_id, frame_idx=row.frame_idx,
     official_n=row.n, source_video_id=row.video_id, source_n=row.n)`;
   - `capability="visual"`, `channel_id=<arm dùng>`;
   - `rank` = hạng trong danh sách within-video của target đó (1-based);
   - `score = candidate.score` (cosine thật, giữ nguyên);
   - `query_text_sha256 = sha256(query_en or query_vi)` — **cùng quy tắc** với
     `_candidate_evidence()` của Phase 2B;
   - `query_en_sha256`, `binding_provenance` lấy từ target (T5.1);
   - `query_id`/`source_plan_digest`/`execution_plan_digest`/`clue_id`/
     `clue_excerpt_sha256` copy từ bundle gốc — validator sẽ ép khớp.
2. Candidate: gom theo `(video_id, frame_idx)`, `candidate_id = f"cand-p5-{i:06d}"`.
3. `bounds`: `max_unique_candidates`/`max_evidence_records` do Phase 5 khai
   (= `max_videos × max_clues_per_video × max_frames_per_clue`), phần còn lại copy.
4. `provenance.producer="search-v2-phase5-localization"`,
   `producer_version="phase5-localization-v1"`; digest authority giữ nguyên.
5. `extensions = {"parent_bundle_digest": <digest bundle Phase 2B>,
   "temporal_bundle_digest": <digest bundle Phase 4>, "arm": <arm>}`.
6. `canonical_digest = canonical_payload_sha256(payload)` — cùng công thức
   `build_retrieval_bundle_v1` dùng.
7. `.validate()`.

**ALGORITHM/LOGIC** — Ánh xạ + gom, không quyết định.

**MUST_PRESERVE** —
`frame_idx` từ `CorpusRow.frame_idx` (submittable identity);
`official_n` từ `CorpusRow.n` (source ordinal). Hai giá trị **cùng đến từ một
row authoritative**, không suy ra lẫn nhau. `evidence_id` Phase 2B không đổi.
**MUST_NOT_DO** — Không đặt `official_n=None` rồi "để Phase sau đoán". Không tái
dùng `ev-NNNNNN`. Không trộn evidence Phase 2B và Phase 5 vào **cùng một** bundle
(hai bundle, một chuỗi digest). Không synthesize fps/pts.
**RESOURCE_BOUNDS** — `≤ 15 × max_frames_per_clue` evidence; khai tường minh
trong `bounds`.
**FAILURE_FALLBACK_BEHAVIOR** — `InterfaceLockError` → không phát refinement
bundle, Phase 5 trả rỗng, Phase 4 giữ quyền.
**TESTS_REQUIRED**
1. Validate xanh; không evidence mồ côi.
2. `official_n == row.n` và `frame_idx == row.frame_idx` cho mọi record; kiểm
   chéo bằng `AuthoritativeFrameResolver.resolve(video_id, n).frame_idx`.
3. `evidence_id` không giao với namespace Phase 2B.
4. `extensions["parent_bundle_digest"] == retrieval_bundle.canonical_digest`.
5. Không chuỗi `fps|pts|pts_time|timestamp_ms|seconds` trong toàn payload (tái
   dùng assertion kiểu `C09`).
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_frame_identity.py`,
`tests/test_aic_search_v2_interfaces.py`, `tests/test_aic_search_v2_source_identity.py`.
**DONE_CRITERIA** — 5 test xanh trên 25 query.
**PROMOTION_GATE** — G-5.3: `IDENTITY_FROM_CORPUS_ROW=true`,
`NO_ID_COLLISION=true`, `PROVENANCE_CHAINED=true`, `NO_SYNTHESIZED_TIME=true`.
**HANDOFF_IMPACT** — Không (H2).
**ROLLBACK** — Không phát bundle; không state ngoài.

---

### T5.4 — Cắt và xếp hạng frame trong video, có bound

```text
TASK_ID=T5.4   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T5.3             BLOCKS=T5.5
ESTIMATED_SCOPE=S
```

**GOAL** — Quyết định giữ bao nhiêu frame mỗi `(video, clue)` và theo thứ tự nào.
**WHY_THIS_TASK_EXISTS** — `search_within_video` trả **tất cả** row (tới 632).
Đưa hết xuống verifier là vô lý; cắt sai là mất đáp án.
**ACCURACY_RATIONALE** — Brief §18: *"trả nhiều official frame khả dĩ khi hữu
ích"*. Giữ >1 frame/clue là có chủ ý, không phải lãng phí.
**INPUT_CONTRACT** — refinement bundle. **OUTPUT_CONTRACT** — bundle đã cắt +
`truncated`.
**INTERFACE_LOCK_TYPES_USED** — `RetrievalBundleV1`, `ResourceBoundsV1`.
**EXISTING_MODULES_REUSED** — [`backend/aic/slots.py`](../../../backend/aic/slots.py)
`pick_diverse` **có thể** dùng để đa dạng theo shot; nếu dùng thì phải qua
`service.shot_map`, không tự tính shot.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/localization.py`.
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — sắp theo `(-score, n, frame_idx)` (đúng thứ tự
`search_within_video`); cắt `max_frames_per_clue`; set `truncated`; tuỳ chọn
`shot_diverse: bool` dùng `pick_diverse`.
**ALGORITHM/LOGIC** — sort + slice (+ tuỳ chọn diversify theo shot đã có).
**MUST_PRESERVE** — thứ tự xác định của `search_within_video`.
**MUST_NOT_DO** — không cắt im lặng; không tự tính `shot_id`; không đặt
`max_frames_per_clue` mặc định (T5.7 hiệu chỉnh).
**RESOURCE_BOUNDS** — `≤ 15 × max_frames_per_clue`.
**FAILURE_FALLBACK_BEHAVIOR** — 0 frame sau cắt là không hợp lệ → giữ tối thiểu 1.
**TESTS_REQUIRED** — bound tôn trọng; `truncated` đúng; determinism; bật/tắt
`shot_diverse` không làm mất frame (chỉ đổi thứ tự — tính chất của `diversify_by_shot`).
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_slots.py`, `tests/test_aic_fuse_diversify.py`.
**DONE_CRITERIA** — 4 test xanh.
**PROMOTION_GATE** — G-5.4: `BOUNDED=true`, `TRUNCATION_SIGNALLED=true`.
**HANDOFF_IMPACT** — Không (H2). **ROLLBACK** — hàm thuần.

---

### T5.5 — Temporal rematch trên evidence dày hơn

```text
TASK_ID=T5.5   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T5.4             BLOCKS=T5.6
ESTIMATED_SCOPE=S
```

**GOAL** — Chạy lại **đúng engine Phase 4** trên refinement bundle, không viết
engine thứ hai.
**WHY_THIS_TASK_EXISTS** — Sau khi có evidence dày hơn trong video, thứ tự có thể
đổi. Đây chính là phần "Phase 6 temporal rematch" của plan REVIEWED, nay nằm trong
Phase 5.
**ACCURACY_RATIONALE** — Frame đúng cho clue A có thể chỉ lộ ra sau khi quét toàn
video; thứ tự phải được đánh giá lại trên bằng chứng mới.
**INPUT_CONTRACT** — refinement bundle + `OrderedClueModel`.
**OUTPUT_CONTRACT** — `TemporalBundleV1` thứ hai (rematch).
**INTERFACE_LOCK_TYPES_USED** — `TemporalBundleV1`, `TemporalHypothesisV1`.
**EXISTING_MODULES_REUSED** — `backend/aic/search_v2/temporal.py` (T4.1–T4.6)
và `aggregation.py` (T3.2–T3.7) — chạy lại nguyên chuỗi trên bundle mới.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/localization.py`.
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — refinement bundle → `aggregation.prepare` → T3.3–T3.7 →
T4.2–T4.6 với **cùng** `beam_width`/`order_weight`; ghi
`extensions["rematch"]=True`.
**ALGORITHM/LOGIC** — tái dùng, không mới.
**MUST_PRESERVE** — tham số giống hệt lần chạy Phase 4 đầu (so sánh được).
**MUST_NOT_DO** — không viết engine temporal thứ hai; không đổi tham số giữa hai
lần chạy mà không ghi lại.
**RESOURCE_BOUNDS** — như Phase 4, trên input nhỏ hơn.
**FAILURE_FALLBACK_BEHAVIOR** — rematch lỗi → dùng `TemporalBundleV1` của Phase 4,
`stop_reasons += "PHASE5_REMATCH_UNAVAILABLE"`.
**TESTS_REQUIRED** — engine dùng chung (test bằng cách patch một hàm và thấy cả
hai đường đổi); rematch trên bundle rỗng không crash; tham số được ghi lại.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_search_v2_temporal.py`.
**DONE_CRITERIA** — 3 test xanh.
**PROMOTION_GATE** — G-5.5: `SINGLE_TEMPORAL_ENGINE=true`, `PARAMS_RECORDED=true`.
**HANDOFF_IMPACT** — Không (H2). **ROLLBACK** — bỏ rematch.

---

### T5.6 — Phát `LocalizationBundleV1`

```text
TASK_ID=T5.6   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T5.5             BLOCKS=T5.7, T5.8, X1, X3, T8A.1, T8B.1
ESTIMATED_SCOPE=S
```

**GOAL** — Ranh giới 5→verifier hợp lệ và **tự bound** (validator không bound hộ).

**WHY_THIS_TASK_EXISTS** — Audit phát hiện:
`LocalizationBundleV1.validate()` (interfaces.py:1580-1596) kiểm trùng
`localization_id`, nhưng **không** so `len(localizations)` với bất kỳ bound nào —
khác `AggregationBundleV1` (`max_videos`) và `TemporalBundleV1` (`max_hypotheses`).
Nó cũng **không** ép rỗng ở status raw-authoritative. Producer phải tự làm cả hai.

**ACCURACY_RATIONALE** — Không phải accuracy trực tiếp; là chống
`UNBOUNDED_QUERY_WORK` — một blocker cứng của Accuracy-First §4.

**INPUT_CONTRACT** — rematch bundle + refinement bundle.
**OUTPUT_CONTRACT** — `LocalizationBundleV1`.
**INTERFACE_LOCK_TYPES_USED** — `LocalizationBundleV1`, `LocalizationRecordV1`,
`OfficialFrameRefV1`.
**EXISTING_MODULES_REUSED** — `interfaces.py`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/localization.py`.
**NEW_FILES_PROPOSED** — không.

**IMPLEMENTATION_STEPS**
1. Mỗi `(video_id, clue_id, frame)` được giữ → một `LocalizationRecordV1`:
   `localization_id=f"loc-{i:06d}"`, `frame` copy nguyên, `evidence_ids` trỏ
   evidence của **refinement bundle**, `order_index` = `order_index` của step
   tương ứng trong rematch hypothesis (hoặc `None` nếu clue không thuộc `ordered`).
2. `frame.video_id == record.video_id` (validator ép).
3. **Tự bound**: `len(localizations) <= max_videos × max_clues_per_video ×
   max_frames_per_clue`; vượt → cắt + `truncated` + `stop_reasons`.
4. **Tự ép rỗng** khi `status ∈ RAW_AUTHORITATIVE_STATUSES`.
5. `source_bundle_digest = refinement_bundle.canonical_digest`.
6. `.validate()` + assert bound thủ công.

**ALGORITHM/LOGIC** — ánh xạ + cắt.
**MUST_PRESERVE** — `order_index` phản ánh thứ tự rematch, `None` là hợp lệ và có
nghĩa "clue không tham gia thứ tự" — không phải 0.
**MUST_NOT_DO** — Không dựa vào validator để bound. Không phát localization ở
status raw-authoritative. Không đặt `order_index=0` thay cho `None`.
**RESOURCE_BOUNDS** — `≤ 5 × 3 × max_frames_per_clue`.
**FAILURE_FALLBACK_BEHAVIOR** — rỗng + `stop_reasons`, Phase 4 giữ quyền.
**TESTS_REQUIRED**
1. Bound tự áp: dựng 1000 record giả → cắt + `truncated`.
2. `status='raw_only'` → `localizations == ()` (producer-enforced, có comment chỉ
   rõ validator không ép).
3. `order_index is None` cho clue `unordered`, không phải 0.
4. `source_bundle_digest` khớp refinement bundle.
5. Determinism bytes.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_search_v2_interfaces.py`.
**DONE_CRITERIA** — 5 test xanh.
**PROMOTION_GATE** — G-5.6: `PRODUCER_ENFORCED_BOUND=true`,
`RAW_AUTHORITATIVE_EMPTY=true`, `ORDER_INDEX_SEMANTICS_CORRECT=true`.
**HANDOFF_IMPACT** — **Đây là contract mà làn 24 GB phụ thuộc.** Sau T5.6, hình
dạng `LocalizationBundleV1` phải ổn định; đổi nó sau H3 là breaking cho 24 GB.
**ROLLBACK** — Không phát bundle.

---

### T5.7 — Calibration `max_videos` (Phase 5) và `max_frames_per_clue`

```text
TASK_ID=T5.7   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T5.6             BLOCKS=T5.9
ESTIMATED_SCOPE=M
```

**GOAL** — Đo và đề xuất hai con số còn thiếu của Phase 5.
**WHY_THIS_TASK_EXISTS** — `max_frames_per_clue` cố tình không có default (T5.2/T5.4).
**ACCURACY_RATIONALE** — Đây là đánh đổi trực tiếp giữa recall trong video và
khối lượng cho verifier.
**INPUT_CONTRACT** — 25 query + 9 case Round 1 (đặc biệt q7/q8/q14/q17/q21 —
5 case `ranking-quality` với rescue rank 91/47/36/87/80).
**OUTPUT_CONTRACT** — báo cáo + đề xuất.
**INTERFACE_LOCK_TYPES_USED** — `LocalizationBundleV1` (đọc).
**EXISTING_MODULES_REUSED** — `scripts/aic_searchv2_calibrate.py`.
**FILES_EXPECTED_TO_MODIFY** — `scripts/aic_searchv2_calibrate.py`.
**NEW_FILES_PROPOSED** — `docs/Reports/Phase5/AIC_SearchV2_Phase5_Bound_Calibration_<date>.md`
`NEW_FILE_PROPOSED`.
**IMPLEMENTATION_STEPS** — sweep `max_videos ∈ {5,10,20}` ×
`max_frames_per_clue ∈ {1,3,5,10,20}`; metric chính: **hạng của
`round1_submitted.frame_id` trong `LocalizationBundleV1` của đúng video đó**;
metric phụ: rows scored, thời gian, `truncated_rate`.
q8/q14 là case đặc biệt quý: **cùng nội dung truy vấn, cùng video `L26_V171`,
hai frame khác nhau (5760 và 5888)** — dùng để kiểm xem Phase 5 có giữ được
nhiều frame khả dĩ trong một video hay không.
**ALGORITHM/LOGIC** — sweep.
**MUST_PRESERVE** — `round1_submitted` là lựa chọn của người vận hành, **không**
phải đáp án BTC. Nói rõ trong báo cáo.
**MUST_NOT_DO** — không tự promote; không gọi là accuracy.
**RESOURCE_BOUNDS** — cần corpus + encoder thật; chạy `≤ 25 × 15` sweep, mỗi lần
`≤9480` row → tốn nhưng hữu hạn. Nếu máy không đủ artifact → `MEASUREMENT_BLOCKED`.
**FAILURE_FALLBACK_BEHAVIOR** — `MEASUREMENT_BLOCKED`, không suy đoán.
**TESTS_REQUIRED** — smoke test script.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — bảng số + đề xuất + giới hạn bằng chứng.
**PROMOTION_GATE** — G-5.7: `MEASURED_NOT_INVENTED=true`, `NO_GT_OVERCLAIM=true`.
**HANDOFF_IMPACT** — Không (H2). **ROLLBACK** — report.

---

### T5.8 — Integration test Phase 5

```text
TASK_ID=T5.8   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T5.6             BLOCKS=T5.9
ESTIMATED_SCOPE=M
```

**GOAL** — Test chuỗi `RetrievalBundle → Aggregation → Temporal → Localization`
end-to-end với service giả lập (fake corpus nhỏ), không cần artifact thật.
**WHY_THIS_TASK_EXISTS** — Phase 5 là phase đầu tiên chạm `service` thật; cần một
fake service ổn định để test tầng C mà không phụ thuộc 177k keyframe.
**ACCURACY_RATIONALE** — Test này bắt lỗi mất identity giữa 4 ranh giới liên tiếp.
**INPUT_CONTRACT** — fixture Phase 1C + fake service.
**OUTPUT_CONTRACT** — test suite.
**INTERFACE_LOCK_TYPES_USED** — toàn bộ.
**EXISTING_MODULES_REUSED** — fixture `service` của
[`tests/test_aic_service_api.py`](../../../tests/test_aic_service_api.py) — tái
dùng, không dựng corpus giả thứ hai.
**FILES_EXPECTED_TO_MODIFY** — `tests/test_aic_search_v2_localization.py`.
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — chạy chuỗi cho `≥5` query đại diện (q12, q16, q17, q22,
q24); assert identity giữ nguyên qua từng ranh giới; assert bound ở mọi bundle.
**ALGORITHM/LOGIC** — không.
**MUST_PRESERVE** — dùng fixture service có sẵn.
**MUST_NOT_DO** — không tải corpus thật trong unit test.
**RESOURCE_BOUNDS** — nhanh.
**FAILURE_FALLBACK_BEHAVIOR** — n/a.
**TESTS_REQUIRED** — chính nó.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — 5 query đại diện xanh; property test identity xanh.
**PROMOTION_GATE** — G-5.8: `IDENTITY_PRESERVED_ACROSS_4_BOUNDARIES=true`.
**HANDOFF_IMPACT** — Không (H2). **ROLLBACK** — xoá test.

---

### T5.9 — Promotion gate Phase 5

```text
TASK_ID=T5.9   OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T5.7, T5.8       BLOCKS=X1 (quy trình)
ESTIMATED_SCOPE=S
```

Cấu trúc như T3.10/T4.9.
**OUTPUT_CONTRACT** — `docs/Reports/Phase5/AIC_SearchV2_Phase5_Implementation_<date>.md`
`NEW_FILE_PROPOSED`.
**PROMOTION_GATE** — G-5.9: mọi G-5.x = PASS **và** `LOCALIZATION_CONTRACT_FROZEN=true`
(vì làn 24 GB sẽ code dựa vào nó).
**HANDOFF_IMPACT** — Kết thúc batch H2 → chuẩn bị H3.

---

## 12. Phase 6 — quyết định

```text
PHASE6_DECISION=ABSORBED_INTO_PHASE5
PHASE6_TASK_COUNT=0
```

### Bằng chứng

Plan REVIEWED định nghĩa Phase 6 = *"Optional hierarchy / raw-frame localization"*
+ temporal rematch. Audit code cho thấy cả ba thành phần đã có chỗ khác:

| Thành phần Phase 6 gốc | Trạng thái sau audit |
|---|---|
| Temporal rematch trên evidence dày hơn | **Đã chuyển vào T5.5** — cùng engine, không cần phase riêng |
| Hierarchy/coarse-to-fine trong video | **Không còn khoảng trống.** `search_within_video` chấm **toàn bộ** official row của video (`tests/test_aic_service_api.py:369` chứng minh). Không có tầng "thô" nào để tinh chỉnh thêm trong lưới official |
| Raw-frame localization (ngoài official keyframe) | **Đổi ngữ nghĩa identity nộp bài.** `densify.expand_anchor` sinh `frame_override` và `Candidate.is_interpolated`; hiện chỉ TRAKE dùng. Mở cho KIS/QA là quyết định của **người** → `DEFERRED` D-4 |

### Vì sao không giữ một "Phase 6 refinement" mơ hồ

Brief §19 yêu cầu: nếu giữ thì phải định nghĩa **chính xác** nó làm gì mà Phase 5
và verifier không làm. Sau audit, không tìm được việc nào như vậy còn lại. Thêm
một stage không có mục đích đo được là đúng thứ §19 cấm.

Phần duy nhất còn thiếu — biến `LocalizationBundleV1` thành danh sách 100 slot
cuối cùng theo production order — **không phải** "generic refinement"; nó là
tích hợp, và có chủ rõ ràng: **X3** (32 GB).

---

## 13. Verifier Framework (24 GB, 6 task)

### Hai phát hiện định hình toàn bộ làn 24 GB

**(1) Cơ chế kích hoạt verifier đã tồn tại.** Không cần xây tầng phát hiện mới.
[`capability_intents.py:32-56`](../../../backend/aic/search_v2/capability_intents.py):

```python
C3_INTENT_ORDER   = ("visual","multi_shot","temporal","ocr","asr",
                     "count","relation","comparison","negation","qa","trake","symbolic")
PLAN_INTENT_ORDER = ("multi_shot","qa","trake","symbolic")
CLUE_INTENT_ORDER = ("visual","temporal","ocr","asr",
                     "count","relation","comparison","negation")
```

Ánh xạ gần như 1:1 với `VERIFIER_TYPE_ORDER` của Interface Lock
(`count, relation, negation, comparison, symbolic_sequence, trake, qa`), khác
duy nhất `symbolic → symbolic_sequence`. Vậy **trigger condition = intent
`enabled` của Phase 1C**, đã có test, đã khoá.

**(2) Nguồn bằng chứng cho count/relation/comparison đang bị vứt bỏ.**
BTC ship sẵn detection đầy đủ tại
`data/objects-aic25-b1/objects/<video_id>/<n:03d>.json` — **873 video** có mặt
trên máy này. Mỗi file có **100 detection**:

```text
detection_scores          list[str]   "0.79673874", ...
detection_class_entities  list[str]   "Lantern", "Skyscraper", ...
detection_boxes           list[[y1,x1,y2,x2]]  normalized 0-1
detection_class_names     list[str]   OpenImages mid
detection_class_labels    list[str]
```

Nhưng index đã biên dịch — [`ObjectIndex`](../../../backend/aic/objects.py) —
giữ **chỉ** `(video_id, n) -> tuple[label, ...]`, đã **khử trùng lặp theo nhãn**
(`objects.py:90-117`), cắt còn `DEFAULT_TOP_N = 10`, `DEFAULT_MIN_SCORE = 0.3`,
và **bỏ hết score lẫn box**.

Hệ quả thẳng thắn:

```text
đếm số instance      → KHÔNG làm được từ ObjectIndex (nhãn đã dedupe)
quan hệ không gian   → KHÔNG làm được từ ObjectIndex (không có box)
có/không một nhãn    → làm được (nhưng là soft boost, không phải bằng chứng cứng)
```

Đây **không** phải blocker kiểu ASR (ASR không có artifact nào cho corpus AIC —
`data/asr` chỉ chứa 16 file đặt tên `video_001_asr.json`, thuộc namespace
V-MARS, không phải `L21_V001`). Với object, **dữ liệu có sẵn, chỉ index là lossy**.
Vì vậy T7.0 là một task thực thi được, không phải một quyết định authority.

---

### TVF.1 — Dựng `VerifierRequestV1` từ `LocalizationBundleV1`

```text
TASK_ID=TVF.1  OWNER_MACHINE=24GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=X6               BLOCKS=TVF.2
ESTIMATED_SCOPE=M
```

**GOAL** — Một builder duy nhất biến `(LocalizationBundleV1, refinement
RetrievalBundleV1, verifier_type)` thành `VerifierRequestV1` hợp lệ, bounded.

**WHY_THIS_TASK_EXISTS** — Interface Lock §13: một hình dạng input cho **mọi**
verifier. Nếu mỗi verifier tự dựng request, ràng buộc query/video/clue sẽ trôi.

**ACCURACY_RATIONALE** — Validator của `VerifierRequestV1` là hàng rào chống
"verifier trả lời cho truy vấn khác / video khác" — lỗi mà mắt người rất khó bắt.

**INPUT_CONTRACT** — `LocalizationBundleV1` + refinement `RetrievalBundleV1` +
`verifier_type ∈ VERIFIER_TYPES` + `clues`.
**OUTPUT_CONTRACT** — `tuple[VerifierRequestV1, ...]`, một request per
`(video_id, verifier_type)`.

**INTERFACE_LOCK_TYPES_USED** — `VerifierRequestV1`, `LocalizationBundleV1`,
`EvidenceRecordV1`, `OfficialFrameRefV1`, `ClueIdentityV1`, `ResourceBoundsV1`,
`VERIFIER_TYPES`.
**EXISTING_MODULES_REUSED** — `interfaces.py`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/__init__.py` (export).
**NEW_FILES_PROPOSED** — `backend/aic/search_v2/verifiers/__init__.py`
`NEW_FILE_PROPOSED`, `backend/aic/search_v2/verifiers/framework.py`
`NEW_FILE_PROPOSED`, `tests/test_aic_search_v2_verifiers.py` `NEW_FILE_PROPOSED`.

**IMPLEMENTATION_STEPS**
1. Nhóm `localizations` theo `video_id`.
2. `frames` = frame riêng biệt của video đó, giữ thứ tự localization.
3. `evidence` = evidence của refinement bundle **thuộc đúng video đó**
   (validator sẽ raise nếu lọt evidence video khác).
4. `clues` = clue được nhắc bởi localization của video đó — phải ≥1.
5. `bounds`: copy từ localization bundle nhưng **ghi đè**
   `max_unique_candidates = len(frames)` và `max_evidence_records = len(evidence)`
   sau khi đã cắt — vì validator so `len(frames) > bounds.max_unique_candidates`.
6. `request_id = f"vr-{verifier_type}-{video_id}-{i:04d}"`.
7. `source_bundle_digest = localization.source_bundle_digest`.
8. `payload = {}` — framework **không** biết payload của verifier cụ thể; verifier
   tự thêm ở T7.x.
9. `.validate()`.

**ALGORITHM/LOGIC** — nhóm + lọc + cắt.
**MUST_PRESERVE** — `evidence_id` nguyên văn. `frame_idx` + `official_n` nguyên vẹn.
Ràng buộc: mọi frame/evidence thuộc đúng `video_id`.
**MUST_NOT_DO** — Không trộn hai video vào một request. Không đưa evidence có
`clue_id` ngoài `clues`. Không giấu identity vào `payload` (§19.10).
**RESOURCE_BOUNDS** — `frames ≤ max_videos × max_clues_per_video × max_frames_per_clue`;
`evidence ≤` cùng bound; số request `≤ max_videos × len(verifier_types_enabled)`.
**FAILURE_FALLBACK_BEHAVIOR** — Video không có clue nào → bỏ request đó (validator
yêu cầu ≥1 clue), ghi `reason_code`. `InterfaceLockError` → bỏ request, không
dựng request sai.
**TESTS_REQUIRED**
1. Request luôn validate trên fixture X6.
2. Trộn video → `InterfaceLockError` (test tiêu cực).
3. `bounds` khai đủ lớn cho `frames`/`evidence` thực tế (không tự làm mình fail).
4. `payload == {}` ở tầng framework.
5. `evidence_id` không bị đánh số lại.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_search_v2_interfaces.py` (C15).
**DONE_CRITERIA** — 5 test xanh trên fixture X6.
**PROMOTION_GATE** — G-VF.1: `REQUEST_VALIDATES=true`, `QUERY_VIDEO_CLUE_BOUND=true`,
`BOUNDED=true`.
**HANDOFF_IMPACT** — Batch H1. Chỉ cần fixture X6, **không** cần Phase 5 chạy thật.
**ROLLBACK** — Module mới, xoá được.

---

### TVF.2 — Registry và dispatch theo intent Phase 1C

```text
TASK_ID=TVF.2  OWNER_MACHINE=24GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=TVF.1            BLOCKS=TVF.3
ESTIMATED_SCOPE=S
```

**GOAL** — Đăng ký verifier theo `verifier_type` và quyết định verifier nào chạy
cho một truy vấn, dựa trên `CapabilityIntentEnvelopeV1`.

**WHY_THIS_TASK_EXISTS** — Xem phát hiện (1) ở đầu §13: trigger đã có, chỉ cần nối.
**ACCURACY_RATIONALE** — Chạy verifier không liên quan là lãng phí ngân sách và
thêm nhiễu vào fusion; chạy thiếu là mất khả năng phân biệt.
**INPUT_CONTRACT** — `CapabilityIntentEnvelopeV1` + registry.
**OUTPUT_CONTRACT** — `tuple[str, ...]` verifier_type cần chạy.
**INTERFACE_LOCK_TYPES_USED** — `VERIFIER_TYPES`, `VERIFIER_TYPE_ORDER`.
**EXISTING_MODULES_REUSED** — `capability_intents.py` (`C3_INTENT_ORDER`,
`PLAN_INTENT_ORDER`, `CLUE_INTENT_ORDER`).
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/verifiers/framework.py`.
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS**
1. `INTENT_TO_VERIFIER = {"count":"count", "relation":"relation",
   "negation":"negation", "comparison":"comparison", "symbolic":"symbolic_sequence",
   "trake":"trake", "qa":"qa"}` — ánh xạ tường minh, có test khẳng định phủ hết
   `VERIFIER_TYPES`.
2. `register(verifier_type, impl)` + `resolve(verifier_type)`.
3. `select(intents) -> tuple[str,...]`: intent `enabled` (plan-scope hoặc
   clue-scope) → verifier_type, sắp theo `VERIFIER_TYPE_ORDER`.
4. Verifier chưa đăng ký nhưng được chọn → trả `VerifierResultV1` với
   `verdict="unavailable"`, `status="partial"`, `reason_code="VERIFIER_NOT_REGISTERED"`
   (§14: `unavailable` **không** được kèm `status="complete"`).
**ALGORITHM/LOGIC** — bảng tra + lọc.
**MUST_PRESERVE** — Thứ tự `VERIFIER_TYPE_ORDER` để kết quả xác định.
**MUST_NOT_DO** — Không đoán intent từ text truy vấn (Phase 1C là authority).
Không im lặng bỏ qua verifier chưa có.
**RESOURCE_BOUNDS** — `≤ len(VERIFIER_TYPES) = 7` verifier/truy vấn.
**FAILURE_FALLBACK_BEHAVIOR** — như bước 4.
**TESTS_REQUIRED** — ánh xạ phủ hết `VERIFIER_TYPES`; q1 (count+relation+comparison)
chọn đúng 3; q22 (chỉ asr) chọn 0; verifier chưa đăng ký → `unavailable`+`partial`.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_search_v2_capability_intents.py`.
**DONE_CRITERIA** — 4 test xanh.
**PROMOTION_GATE** — G-VF.2: `TRIGGER_FROM_PHASE1C=true`, `NO_SILENT_SKIP=true`,
`DETERMINISTIC_ORDER=true`.
**HANDOFF_IMPACT** — H1. **ROLLBACK** — registry rỗng = không verifier nào chạy.

---

### TVF.3 — Truy cập evidence/frame có bound

```text
TASK_ID=TVF.3  OWNER_MACHINE=24GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=TVF.2            BLOCKS=TVF.4, T7.0
ESTIMATED_SCOPE=S
```

**GOAL** — Helper để verifier tra evidence theo id, tra frame theo
`(video_id, frame_idx)`, và **không** tự đi lấy dữ liệu ngoài request.
**WHY_THIS_TASK_EXISTS** — Nếu verifier tự gọi service/corpus, ranh giới bounded
work và provenance sụp đổ.
**ACCURACY_RATIONALE** — Verifier chỉ được kết luận từ bằng chứng đã ghi trong
request → kết luận luôn audit được.
**INPUT_CONTRACT** — `VerifierRequestV1`. **OUTPUT_CONTRACT** — `VerifierContext`
(read-only view: `evidence_by_id`, `frames`, `clue_by_id`, `bounds`).
**INTERFACE_LOCK_TYPES_USED** — `VerifierRequestV1`, `EvidenceRecordV1`,
`OfficialFrameRefV1`, `ResourceBoundsV1`.
**EXISTING_MODULES_REUSED** — `interfaces.py`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/verifiers/framework.py`.
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — dựng chỉ mục một lần; expose read-only; **không** giữ
tham chiếu tới `service`/corpus; ngoại lệ duy nhất là detection store của T7.0,
được **tiêm vào** (dependency injection), không tự import.
**ALGORITHM/LOGIC** — index hoá.
**MUST_PRESERVE** — read-only; không mutate request.
**MUST_NOT_DO** — Không import `service.py` trong verifier. Không đọc file trong
verifier. Không truy vấn thêm frame ngoài `request.frames`.
**RESOURCE_BOUNDS** — bằng đúng bound đã khai trong request.
**FAILURE_FALLBACK_BEHAVIOR** — id không tra được → `KeyError` → verifier trả
`abstain` + `reason_code`, không đoán.
**TESTS_REQUIRED** — context không cho mutate; verifier không import `service`
(test tĩnh quét import); tra id sai → abstain.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — 3 test xanh, gồm test tĩnh chống import.
**PROMOTION_GATE** — G-VF.3: `NO_SERVICE_IMPORT_IN_VERIFIER=true`, `READ_ONLY=true`.
**HANDOFF_IMPACT** — H1. **ROLLBACK** — hàm thuần.

---

### TVF.4 — Hành vi unsupported / failure / fallback

```text
TASK_ID=TVF.4  OWNER_MACHINE=24GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=TVF.3            BLOCKS=TVF.5
ESTIMATED_SCOPE=S
```

**GOAL** — Một chỗ duy nhất quyết định `verdict`/`status`/`reason_code` khi
verifier không kết luận được.
**WHY_THIS_TASK_EXISTS** — Interface Lock §14 có ba invariant dễ vi phạm:
`supported` phải trích evidence; `unavailable` không được `status="complete"`;
một evidence không thể vừa ủng hộ vừa phản bác.
**ACCURACY_RATIONALE** — Accuracy-First giữ mâu thuẫn thay vì vứt; `abstain` phải
khác `contradicted`. Nhầm hai cái này làm fusion phạt oan video đúng.
**INPUT_CONTRACT** — lý do thất bại. **OUTPUT_CONTRACT** — `VerifierResultV1` hợp lệ.
**INTERFACE_LOCK_TYPES_USED** — `VerifierResultV1`, `VERDICTS`,
`INTERFACE_STATUSES`.
**EXISTING_MODULES_REUSED** — `interfaces.py`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/verifiers/framework.py`.
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS**
1. `REASON_CODES` của verifier: `NO_EVIDENCE`, `EVIDENCE_INSUFFICIENT`,
   `CAPABILITY_UNAVAILABLE`, `VERIFIER_NOT_REGISTERED`, `BOUND_EXHAUSTED`,
   `CONTRADICTORY_EVIDENCE`, `OK`.
2. `unavailable_result(...)` → `verdict="unavailable"`, `status="partial"`.
3. `abstain_result(...)` → `verdict="abstain"`, `status="partial"`, `confidence=0.0`.
4. Assert bất biến trước khi trả (gọi `.validate()`).
**ALGORITHM/LOGIC** — bảng quyết định.
**MUST_PRESERVE** — `contradicting_evidence_ids` được giữ, không vứt.
**MUST_NOT_DO** — Không trả `supported` mà không có evidence. Không dùng
`contradicted` khi thật ra là `abstain`.
**RESOURCE_BOUNDS** — O(1).
**FAILURE_FALLBACK_BEHAVIOR** — chính nó.
**TESTS_REQUIRED** — `unavailable` + `complete` bị từ chối; `supported` không
evidence bị từ chối; overlap ủng hộ/phản bác bị từ chối; `abstain` ≠ `contradicted`.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_search_v2_interfaces.py` (C15).
**DONE_CRITERIA** — 4 test xanh.
**PROMOTION_GATE** — G-VF.4: `NO_FAKE_SUPPORT=true`, `ABSTAIN_DISTINCT=true`,
`CONTRADICTIONS_RETAINED=true`.
**HANDOFF_IMPACT** — H1. **ROLLBACK** — hàm thuần.

---

### TVF.5 — Harness test dùng chung cho verifier

```text
TASK_ID=TVF.5  OWNER_MACHINE=24GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=TVF.4            BLOCKS=TVF.6
ESTIMATED_SCOPE=S
```

**GOAL** — Một bộ fixture + helper để mọi verifier T7/T8 test theo cùng khuôn.
**WHY_THIS_TASK_EXISTS** — 6 verifier viết 6 harness sẽ trôi khỏi nhau.
**ACCURACY_RATIONALE** — Khuôn chung ép mọi verifier chứng minh cùng bộ bất biến.
**INPUT_CONTRACT** — fixture X6. **OUTPUT_CONTRACT** — helper trong test module.
**INTERFACE_LOCK_TYPES_USED** — toàn bộ verifier types.
**EXISTING_MODULES_REUSED** — pattern `_pipeline()`/`_bundle()` của
`tests/test_aic_search_v2_interfaces.py`.
**FILES_EXPECTED_TO_MODIFY** — `tests/test_aic_search_v2_verifiers.py`.
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — `make_request(verifier_type, ...)`; bộ "contract test"
dùng chung mà mọi verifier phải qua: kết quả validate, bound tôn trọng, không
import service, xác định (deterministic), `abstain` khi thiếu evidence.
**ALGORITHM/LOGIC** — không.
**MUST_PRESERVE** — dùng fixture X6, không tạo query fixture mới.
**MUST_NOT_DO** — không copy harness từ file khác.
**RESOURCE_BOUNDS** — nhanh.
**FAILURE_FALLBACK_BEHAVIOR** — n/a.
**TESTS_REQUIRED** — chính nó + self-test trên một verifier giả.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — verifier giả pass toàn bộ contract test.
**PROMOTION_GATE** — G-VF.5: `SHARED_CONTRACT_SUITE_EXISTS=true`.
**HANDOFF_IMPACT** — H1. **ROLLBACK** — xoá test.

---

### TVF.6 — Thu thập `VerifierResultV1` (chưa fusion)

```text
TASK_ID=TVF.6  OWNER_MACHINE=24GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=TVF.5            BLOCKS=X1, T8A.1, T8B.1
ESTIMATED_SCOPE=S
```

**GOAL** — Chạy các verifier đã chọn và gom kết quả thành một tập có thứ tự xác
định — **không** quyết định kết quả ảnh hưởng ranking thế nào (đó là X2, của 32 GB).
**WHY_THIS_TASK_EXISTS** — Tách "sinh kết quả" khỏi "dùng kết quả" giữ ranh giới
làn rõ ràng và tránh hai máy cùng sửa logic xếp hạng.
**ACCURACY_RATIONALE** — Gom trước, hợp nhất sau, giữ được cả mâu thuẫn để X2 cân nhắc.
**INPUT_CONTRACT** — requests + registry. **OUTPUT_CONTRACT** —
`tuple[VerifierResultV1, ...]` sắp theo `(VERIFIER_TYPE_ORDER, video_id, request_id)`.
**INTERFACE_LOCK_TYPES_USED** — `VerifierRequestV1`, `VerifierResultV1`.
**EXISTING_MODULES_REUSED** — framework TVF.1–TVF.4.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/verifiers/framework.py`.
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — vòng lặp có trần; verifier ném exception → chuyển
thành `unavailable` + `reason_code`, không làm hỏng cả lượt; ghi usage
(số verifier chạy, số abstain, số contradicted).
**ALGORITHM/LOGIC** — orchestration.
**MUST_PRESERVE** — thứ tự xác định; mọi result validate.
**MUST_NOT_DO** — không đổi ranking ở đây; không nuốt exception im lặng.
**RESOURCE_BOUNDS** — `≤ 7 verifier × max_videos` lần chạy.
**FAILURE_FALLBACK_BEHAVIOR** — verifier lỗi → `unavailable`, các verifier khác
vẫn chạy.
**TESTS_REQUIRED** — verifier ném lỗi → `unavailable`, không lan; thứ tự xác định;
usage đếm đúng.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — 3 test xanh.
**PROMOTION_GATE** — G-VF.6: `ISOLATED_FAILURE=true`, `DETERMINISTIC_ORDER=true`,
`NO_RANKING_SIDE_EFFECT=true`.
**HANDOFF_IMPACT** — Kết thúc batch H1 → trả nhánh cho 32 GB (H2).
**ROLLBACK** — không chạy verifier nào.

---

## 14. Phase 7 — Specialized verifiers (24 GB, 6 task)

### T7.0 — Detection evidence index giữ instance + box

```text
TASK_ID=T7.0   OWNER_MACHINE=24GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=TVF.3            BLOCKS=T7.1, T7.2, T7.4
ESTIMATED_SCOPE=M
```

**GOAL** — Một store mới `(video_id, n) -> tuple[Detection, ...]` giữ **nguyên**
score và box của từng instance, tách hẳn khỏi `ObjectIndex` soft-boost hiện có.

**WHY_THIS_TASK_EXISTS** — Xem phát hiện (2) §13: `ObjectIndex` dedupe nhãn và
bỏ box, nên count/relation/comparison không có bằng chứng để làm việc. Dữ liệu
gốc thì có sẵn (873 video).

**ACCURACY_RATIONALE** — Nguyên tắc P7 của R2/R3 report: *"Deterministic verifier
ưu tiên trước generative oracle"*. Đếm và quan hệ không gian là hai thứ có thể
kiểm chứng bằng state cụ thể — nhưng chỉ khi giữ được instance và box.

**INPUT_CONTRACT** — `data/objects-aic25-b1/objects/<video_id>/<n:03d>.json`.
**OUTPUT_CONTRACT** — `DetectionStore` với
`Detection(label: str, score: float, y1: float, x1: float, y2: float, x2: float)`.

**INTERFACE_LOCK_TYPES_USED** — `OfficialFrameRefV1` (để nối `n → frame_idx`).
**EXISTING_MODULES_REUSED** — [`backend/aic/objects.py`](../../../backend/aic/objects.py)
(cùng quy ước parse tên file `int(stem)`, cùng cách verify hash);
[`backend/aic/frame_identity.py`](../../../backend/aic/frame_identity.py)
(`AuthoritativeFrameResolver`); [`backend/aic/atomic_io.py`](../../../backend/aic/atomic_io.py).
**FILES_EXPECTED_TO_MODIFY** — không.
**NEW_FILES_PROPOSED** — `backend/aic/detections.py` `NEW_FILE_PROPOSED`,
`tests/test_aic_detections.py` `NEW_FILE_PROPOSED`,
`scripts/aic_build_detections.py` `NEW_FILE_PROPOSED`.

**IMPLEMENTATION_STEPS**
1. Loader đọc file gốc; parse `detection_scores`/`detection_boxes` từ **string**
   (định dạng export TensorFlow) sang float, giữ nguyên **thứ tự** BTC ship.
2. **Không dedupe**, **không** cắt top-N ở tầng store. Lọc theo `min_score` là
   **tham số của truy vấn**, không phải của store.
3. Build ra artifact JSONL + `.meta` sha256 theo đúng khuôn `objects.py` (hàm
   `write_objects_meta` là mẫu), ghi bằng `atomic_write_text`.
4. `DetectionStore.get(video_id, n)`; nối sang `frame_idx` **chỉ** qua
   `AuthoritativeFrameResolver.resolve(video_id, n)`.
5. Store được **tiêm** vào `VerifierContext` (TVF.3), không import trong verifier.

**ALGORITHM/LOGIC** — parse + index, không suy luận.

**MUST_PRESERVE** — `ObjectIndex` và artifact của nó **không đổi** (chúng là soft
boost của retrieval; đổi = đổi ranking production). Artifact đó nằm ở
`DEFAULT_OBJECTS_INDEX_PATH = data/aic_corpus/objects.jsonl`
(`backend/aic/objects.py:37`) — **chưa build trên máy này**, nên kiểm "không bị
chạm" phải xử lý cả trường hợp file vắng mặt. Box giữ nguyên
hệ toạ độ normalized `[y1,x1,y2,x2]` như BTC ship — không đổi sang `xywh`.
`(video_id, n)` là khoá; `frame_idx` chỉ đến từ resolver.

**MUST_NOT_DO** — Không ghi đè `objects.jsonl`. Không dedupe nhãn. Không đặt
`min_score` cứng trong store. Không suy `frame_idx` từ `n` bằng số học. Không
dùng detection làm hard filter cho retrieval (`objects.py` docstring: *"soft boost
only — never a hard filter"*).

**RESOURCE_BOUNDS** — 100 detection/keyframe là hằng số BTC ship → mỗi frame
`≤100` instance. Verifier đọc `≤ len(request.frames)` frame → công việc
`≤ 100 × frames`, bounded theo cấu trúc, **không cần hiệu chỉnh**.
Kích thước index: 177 321 keyframe × 100 detection — build offline, có tuỳ chọn
`--videos` để build tập con.

**FAILURE_FALLBACK_BEHAVIOR** — Thiếu file/thiếu video → `DetectionStore` trả
rỗng cho khoá đó; verifier phải `abstain` với `reason_code="NO_EVIDENCE"`,
**không** kết luận "không có vật thể" (thiếu dữ liệu ≠ vắng mặt — đây là bẫy
chính của negation verifier).

**TESTS_REQUIRED**
1. Parse file thật `data/objects-aic25-b1/objects/L21_V001/001.json` → 100
   detection, score/box là float, thứ tự giữ nguyên.
2. Nhãn trùng **không** bị gộp (khác `ObjectIndex`) — test đối chiếu trực tiếp.
3. Artifact `ObjectIndex` không bị chạm — so hash trước/sau khi có file; khi
   file vắng mặt thì khẳng định nó **vẫn** vắng mặt (T7.0 không được tự build nó).
4. `frame_idx` chỉ đến từ `AuthoritativeFrameResolver`; `(video_id, n)` thiếu →
   `FrameIdentityError`, không đoán.
5. Video thiếu → rỗng, không raise.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_objects.py`,
`tests/test_aic_frame_identity.py` xanh không sửa.
**DONE_CRITERIA** — 5 test xanh; artifact build được cho ít nhất 3 video thật.
**PROMOTION_GATE** — G-7.0: `INSTANCE_LEVEL_PRESERVED=true`,
`LEGACY_OBJECT_INDEX_UNTOUCHED=true`, `IDENTITY_VIA_RESOLVER=true`,
`MISSING_DATA_IS_NOT_ABSENCE=true`.
**HANDOFF_IMPACT** — Batch H1 (độc lập với Phase 4/5).
**ROLLBACK** — Xoá artifact mới; không đường production nào phụ thuộc.

---

### T7.1 — COUNTING verifier

```text
TASK_ID=T7.1   OWNER_MACHINE=24GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=X1, T7.0         BLOCKS=X2
ESTIMATED_SCOPE=M
```

**GOAL** — Với clue có intent `count`, kiểm số lượng đối tượng trên frame ứng viên
và trả `supported`/`contradicted`/`abstain`.

**WHY_THIS_TASK_EXISTS** — `count` là intent phổ biến **nhất** trong nhóm verifier:
**13/41 clue** trên 25 query (q1, q2, q4, q12, q15, q16, q18, q19, q20, q21, q23,
q24, q25). Đây là verifier có ROI cao nhất của Phase 7.

**ACCURACY_RATIONALE** — Ví dụ thật q1: *"nhóm hơn 5 người… chỉ một người đeo
kính và ba nón đỏ"*. Embedding giỏi tương đồng dương tính nhưng không đếm. Round 1
gắn q1 là `SUSPECTED_WRONG` với ghi chú *"không có khung nào vừa 'hai tay chạm mũi
chân' vừa 3 nón đỏ"* — chính xác là lỗi đếm.

**INPUT_CONTRACT** — `VerifierRequestV1(verifier_type="count")`, `payload` chứa
`{"quantity_constraints": [...]}` trích từ `SemanticConstraintV1(kind="quantity_marker")`.
**OUTPUT_CONTRACT** — `VerifierResultV1`.

**INTERFACE_LOCK_TYPES_USED** — `VerifierRequestV1`, `VerifierResultV1`,
`OfficialFrameRefV1`, `EvidenceRecordV1`.
**EXISTING_MODULES_REUSED** — `DetectionStore` (T7.0); framework TVF.1–TVF.4;
`SemanticConstraintV1` (`kind="quantity_marker"`, `operator`, `value_text`) từ
[`query_plan.py:530`](../../../backend/aic/search_v2/query_plan.py).
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/verifiers/framework.py` (đăng ký).
**NEW_FILES_PROPOSED** — `backend/aic/search_v2/verifiers/count.py` `NEW_FILE_PROPOSED`,
`tests/test_aic_search_v2_verifier_count.py` `NEW_FILE_PROPOSED`.

**IMPLEMENTATION_STEPS**
1. Đọc `quantity_marker` constraint: `operator` (`>=`, `==`, …) + `value_text`.
2. Với mỗi frame trong request: lấy detection, lọc `score >= min_score` (tham số),
   đếm instance theo nhãn khớp.
3. Ánh xạ nhãn: từ khoá tiếng Việt/tiếng Anh của clue → nhãn OpenImages. **Bảng
   ánh xạ phải tường minh và có version**; nhãn không ánh xạ được → `abstain`
   với `reason_code="EVIDENCE_INSUFFICIENT"`, **không** đoán.
4. Occlusion/trùng vùng: gộp detection cùng nhãn có IoU > `iou_merge` (tham số)
   thành một instance. `iou_merge` phải hiệu chỉnh — cho tới khi có phép đo,
   giá trị cấu trúc an toàn là `1.0` (không gộp), và bật gộp là quyết định của người.
5. So sánh, trả verdict; `frames` = frame thoả; evidence ủng hộ = evidence của
   frame đó; evidence phản bác = evidence của frame vi phạm rõ ràng.

**ALGORITHM/LOGIC**

```text
count(frame, label) = |{d ∈ detections(frame) : d.label ≈ label ∧ d.score ≥ min_score}|
verdict = supported     nếu ∃ frame thoả ràng buộc
        = contradicted  nếu mọi frame đều vi phạm VÀ nhãn ánh xạ được
        = abstain       nếu nhãn không ánh xạ được / không có detection
```

**MUST_PRESERVE** — Thiếu detection ⇒ `abstain`, **không** `contradicted`.
`frame_idx` + `official_n` giữ nguyên trong `VerifierResultV1.frames`.
**MUST_NOT_DO** — Không dùng `ObjectIndex` (đã dedupe → đếm sai). Không đoán ánh
xạ nhãn. Không đặt `min_score`/`iou_merge` mặc định "cảm tính".
**RESOURCE_BOUNDS** — `≤ 100 detection × len(request.frames)`; frames đã bounded
bởi `bounds.max_unique_candidates`.
**FAILURE_FALLBACK_BEHAVIOR** — `abstain` + `reason_code`; verdict không bao giờ
`supported` mà thiếu evidence.
**TESTS_REQUIRED**
1. Detection dựng sẵn 3 "Hat" → ràng buộc `== 3` cho `supported`, `== 5` cho
   `contradicted`.
2. Không detection → `abstain`, **không** `contradicted` (test chống bẫy chính).
3. Nhãn ngoài bảng ánh xạ → `abstain`.
4. `min_score` cao hơn → số đếm giảm (chứng minh score được dùng thật).
5. `frames` giữ đúng `official_n`.
6. Bộ contract test dùng chung (TVF.5) xanh.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_objects.py` xanh không sửa.
**DONE_CRITERIA** — 6 test xanh.
**PROMOTION_GATE** — G-7.1: `MISSING_IS_ABSTAIN=true`, `INSTANCE_LEVEL_COUNTING=true`,
`LABEL_MAP_EXPLICIT=true`, `BOUNDED=true`.
**HANDOFF_IMPACT** — Batch H3. **ROLLBACK** — bỏ đăng ký verifier.

---

### T7.2 — RELATION verifier

```text
TASK_ID=T7.2   OWNER_MACHINE=24GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=X1, T7.0         BLOCKS=X2
ESTIMATED_SCOPE=M
```

**GOAL** — Kiểm quan hệ không gian giữa hai đối tượng trên một official frame
(trái/phải/trên/dưới/chứa/kề).

**WHY_THIS_TASK_EXISTS** — `relation` là intent **nhiều nhất**: 22/41 clue.
**ACCURACY_RATIONALE** — R3 §6.2 (q31 split-screen) và nhiều clue R1_NEW cần quan
hệ tương đối, không chỉ sự hiện diện. Box normalized cho phép kết luận
deterministic, audit được.
**INPUT_CONTRACT** — request `verifier_type="relation"`, `payload` chứa cặp nhãn
+ quan hệ mong đợi. **OUTPUT_CONTRACT** — `VerifierResultV1`.
**INTERFACE_LOCK_TYPES_USED** — như T7.1.
**EXISTING_MODULES_REUSED** — `DetectionStore`, framework.
**FILES_EXPECTED_TO_MODIFY** — `framework.py` (đăng ký).
**NEW_FILES_PROPOSED** — `backend/aic/search_v2/verifiers/relation.py`
`NEW_FILE_PROPOSED`, `tests/test_aic_search_v2_verifier_relation.py` `NEW_FILE_PROPOSED`.
**IMPLEMENTATION_STEPS** — từ box tính tâm và cạnh; quan hệ định nghĩa bằng bất
đẳng thức trên toạ độ normalized; ngưỡng biên (`margin`) là tham số, giá trị cấu
trúc an toàn = `0.0` (so sánh chặt) cho tới khi hiệu chỉnh; trả evidence của frame.
**ALGORITHM/LOGIC** — hình học thuần trên `[y1,x1,y2,x2]`, không học máy.
**MUST_PRESERVE** — hệ toạ độ normalized của BTC; thiếu một trong hai nhãn ⇒
`abstain`.
**MUST_NOT_DO** — Không suy quan hệ từ nhãn khi thiếu box. Không dùng `ObjectIndex`.
**RESOURCE_BOUNDS** — `≤ 100 × 100` cặp/frame = 10 000 phép so sánh/frame, nhân
`len(frames)` đã bounded. Cắt bằng cách chỉ xét detection có `score ≥ min_score`.
**FAILURE_FALLBACK_BEHAVIOR** — `abstain`.
**TESTS_REQUIRED** — hai box dựng sẵn cho mỗi quan hệ; thiếu một nhãn → `abstain`;
quan hệ đối xứng (A trái B ⟺ B phải A); contract test TVF.5.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — mọi quan hệ hỗ trợ có test hai chiều.
**PROMOTION_GATE** — G-7.2: `GEOMETRY_DETERMINISTIC=true`, `MISSING_IS_ABSTAIN=true`,
`BOUNDED=true`.
**HANDOFF_IMPACT** — H3. **ROLLBACK** — bỏ đăng ký.

---

### T7.3 — NEGATION verifier

```text
TASK_ID=T7.3   OWNER_MACHINE=24GB   STATUS=PLANNED   PRIORITY=OPTIONAL
DEPENDS_ON=X1, T7.0         BLOCKS=X2
ESTIMATED_SCOPE=S
```

**GOAL** — Kiểm ràng buộc "không có X" trên frame ứng viên.
**WHY_THIS_TASK_EXISTS** — `negation` = **1/41 clue** (q15). R3 §6.1 (q6 "không có
biển số") cho thấy pattern sẽ quay lại, nhưng tần suất hiện tại thấp → `OPTIONAL`.
**ACCURACY_RATIONALE** — Embedding rất kém với phủ định; một verifier đúng ở đây
đổi được kết quả của những câu mà retrieval xếp sai hoàn toàn.
**INPUT_CONTRACT/OUTPUT_CONTRACT** — như T7.1.
**INTERFACE_LOCK_TYPES_USED** — như T7.1.
**EXISTING_MODULES_REUSED** — `DetectionStore`, framework.
**NEW_FILES_PROPOSED** — `backend/aic/search_v2/verifiers/negation.py`
`NEW_FILE_PROPOSED`, `tests/test_aic_search_v2_verifier_negation.py` `NEW_FILE_PROPOSED`.
**IMPLEMENTATION_STEPS** — nhãn có detection `score ≥ min_score` → `contradicted`;
**không** có detection nào của nhãn đó **và** detector có phủ nhãn đó trong
vocabulary → `supported` với `confidence` thấp; nhãn ngoài vocabulary detector →
`abstain`.
**ALGORITHM/LOGIC** — sự vắng mặt chỉ có nghĩa khi detector *có khả năng* thấy nhãn đó.
**MUST_PRESERVE** — **Vắng bằng chứng ≠ bằng chứng vắng mặt.** Đây là bất biến
quan trọng nhất của task này.
**MUST_NOT_DO** — Không trả `supported` cho nhãn nằm ngoài vocabulary OpenImages
của detector. Không dùng `confidence` cao cho kết luận phủ định.
**RESOURCE_BOUNDS** — như T7.1.
**FAILURE_FALLBACK_BEHAVIOR** — `abstain`.
**TESTS_REQUIRED** — nhãn ngoài vocabulary → `abstain` (không `supported`); nhãn
trong vocabulary + không detection → `supported` với `confidence < 0.5`; có
detection → `contradicted`; contract test TVF.5.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — 4 test xanh, đặc biệt test đầu.
**PROMOTION_GATE** — G-7.3: `ABSENCE_REQUIRES_CAPABILITY=true`,
`LOW_CONFIDENCE_ON_NEGATIVE=true`.
**HANDOFF_IMPACT** — H3. **ROLLBACK** — bỏ đăng ký.

---

### T7.4 — COMPARISON verifier

```text
TASK_ID=T7.4   OWNER_MACHINE=24GB   STATUS=PLANNED   PRIORITY=OPTIONAL
DEPENDS_ON=X1, T7.0         BLOCKS=X2
ESTIMATED_SCOPE=S
```

**GOAL** — Kiểm so sánh tương đối giữa hai đối tượng (lớn hơn/nhỏ hơn/cao hơn).
**WHY_THIS_TASK_EXISTS** — `comparison` = **2/41 clue** (q1, q11) → `OPTIONAL`.
**ACCURACY_RATIONALE** — R3 §6.2 q31 (*"panel giữa tóc ngắn hơn hai panel còn
lại"*) là dạng khó nhất; phiên bản làm được ngay là so sánh kích thước box.
**INPUT_CONTRACT/OUTPUT_CONTRACT** — như T7.2.
**EXISTING_MODULES_REUSED** — `DetectionStore`, framework, hình học của T7.2.
**NEW_FILES_PROPOSED** — `backend/aic/search_v2/verifiers/comparison.py`
`NEW_FILE_PROPOSED`, `tests/test_aic_search_v2_verifier_comparison.py` `NEW_FILE_PROPOSED`.
**IMPLEMENTATION_STEPS** — so sánh diện tích/chiều cao box normalized; chênh lệch
dưới `margin` → `abstain` (không kết luận khi quá sát).
**ALGORITHM/LOGIC** — số học trên box.
**MUST_PRESERVE** — thuộc tính không đo được từ box (màu, độ dài tóc) → `abstain`,
**không** đoán.
**MUST_NOT_DO** — Không suy thuộc tính ngữ nghĩa từ nhãn + kích thước.
**RESOURCE_BOUNDS** — như T7.2.
**FAILURE_FALLBACK_BEHAVIOR** — `abstain`.
**TESTS_REQUIRED** — box lớn/nhỏ rõ ràng; chênh lệch < `margin` → `abstain`;
thuộc tính phi hình học → `abstain`; contract test TVF.5.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — 4 test xanh.
**PROMOTION_GATE** — G-7.4: `ONLY_GEOMETRIC_CLAIMS=true`, `TIE_IS_ABSTAIN=true`.
**HANDOFF_IMPACT** — H3. **ROLLBACK** — bỏ đăng ký.

---

### T7.5 — SYMBOLIC_SEQUENCE verifier — DEFERRED

```text
TASK_ID=T7.5   OWNER_MACHINE=24GB   STATUS=DEFERRED   PRIORITY=DEFERRED
DEPENDS_ON=—                BLOCKS=—
ESTIMATED_SCOPE=L
```

**QUYẾT ĐỊNH** — `DEFERRED`, có bằng chứng.

**Bằng chứng:** đo trên 25 query current-year, `plan:symbolic` **enabled = 0**.
Pattern này đến từ R3_OLD q30 (R2/R3 report §6.4): query tự định nghĩa một ánh xạ
không gian (đánh số chén/dĩa theo chiều kim đồng hồ) rồi yêu cầu bám chuỗi
`1 → 2 → 4 → 5 → 6 → 3 → 6 → ? → 2 → 1 → ?`. Nó cần 6 năng lực riêng: spatial
enumeration, identity persistence, event tracking, wildcard, ordered matching,
completion boundary. R2/R3 report §6.4 kết luận: *"không nên nằm trên critical
path của mọi query; cần plugin solver riêng"*, và §P8 nhắc lại.

**Ranh giới với Phase 4 — để không làm hai lần:**

| Việc | Ở đâu |
|---|---|
| Thứ tự clue theo trình tự nguồn, so sánh `(frame_idx, official_n)` | **Phase 4** (T4.1–T4.6), generic |
| Ký hiệu do query tự định nghĩa, không có trong pixel | **T7.5**, chuyên biệt |
| Wildcard `?` và hoàn tất chuỗi | **T7.5** |
| Bám danh tính đối tượng qua thời gian | **T7.5** (cần tracking, chưa có) |

Phase 4 **không** được cố giải phần dưới; T7.5 **không** được viết lại phần trên.

**ĐIỀU KIỆN GỠ DEFER** — xuất hiện ≥1 query current-year có `plan:symbolic`
enabled, hoặc người yêu cầu chuẩn bị trước cho R3. Khi đó T7.5 được phân rã thành
task con riêng; **không** implement trong kế hoạch này.

**MUST_NOT_DO** — Không implement từng phần "cho có". Không nhét logic symbolic
vào Phase 4 để lách.

---

## 15. Phase 8A — TRAKE (24 GB, 4 task)

### Tài sản đã có và authority đã đóng băng

- [`backend/aic/trake.py`](../../../backend/aic/trake.py): `build_trake_answers`,
  `depth_plan`, `generate_index_tuples`, `_time_key`, ràng buộc `monotonic`,
  hai chiến lược xếp hạng (`hamming`, `expected_gain`). **Đây là solver stage-2
  đã có, đã test.**
- [`AicSearchService.trake_search`](../../../backend/aic/service.py) (dòng 1590).
- **Authority đã khoá:**
  [`docs/Plans/AIC_SearchV2_BTC_Q16_TRAKE_Authority_Lock_2026-08-25.md`](../AIC_SearchV2_BTC_Q16_TRAKE_Authority_Lock_2026-08-25.md)
  — q16 có `n_events = required_frame_id_count = 3`, resolver duy nhất là
  `backend.aic.query_manifest.apply_btc_trake_authority_amendments`, fail-closed,
  **không** fallback sang 4 hay 3 đoán. Artifact bị pin theo sha256 + Git blob.
- `TrakeAnswer.frame_ids: tuple[int, ...]` (`backend/aic/scoring.py:210`).

Phase 8A là **adapter + verifier**, không phải solver mới.

### T8A.1 — Ràng buộc event ↔ clue ↔ frame

```text
TASK_ID=T8A.1  OWNER_MACHINE=24GB  STATUS=PLANNED  PRIORITY=HIGH_VALUE
DEPENDS_ON=TVF.6, T5.6      BLOCKS=T8A.2
ESTIMATED_SCOPE=S
```

**GOAL** — Ánh xạ `event j` của TRAKE sang `clue_id` của Phase 1B và sang
`LocalizationRecordV1`.
**WHY_THIS_TASK_EXISTS** — q16 có đúng 3 clue `event` (Phase1B) và authority nói
`n_events=3`. Hai con số này **phải** được kiểm khớp, không giả định.
**ACCURACY_RATIONALE** — Round 1 mất điểm q16 vì nộp 3 frame khi hiểu là 4
(`failure_class=trake-localization`). Ràng buộc cardinality là điểm chết người.
**INPUT_CONTRACT** — `LocalizationBundleV1` + `n_events` từ query manifest.
**OUTPUT_CONTRACT** — `tuple[tuple[LocalizationRecordV1, ...], ...]` theo event.
**INTERFACE_LOCK_TYPES_USED** — `LocalizationBundleV1`, `LocalizationRecordV1`,
`ClueIdentityV1`.
**EXISTING_MODULES_REUSED** —
[`backend/aic/query_manifest.py`](../../../backend/aic/query_manifest.py)
(`apply_btc_trake_authority_amendments`) — **chỉ đọc**.
**FILES_EXPECTED_TO_MODIFY** — không.
**NEW_FILES_PROPOSED** — `backend/aic/search_v2/verifiers/trake.py` `NEW_FILE_PROPOSED`,
`tests/test_aic_search_v2_verifier_trake.py` `NEW_FILE_PROPOSED`.
**IMPLEMENTATION_STEPS** — event `j` ↔ clue thứ `j` trong `ordered` (thứ tự nguồn);
assert `len(ordered) == n_events`, lệch → `unavailable` +
`reason_code="TRAKE_EVENT_COUNT_MISMATCH"`, **fail-closed**.
**ALGORITHM/LOGIC** — ánh xạ theo chỉ số, có kiểm.
**MUST_PRESERVE** — authority q16 (`n_events=3`); không sửa artifact bị pin.
**MUST_NOT_DO** — Không suy `n_events` từ số clue khi authority có mặt. Không
fallback im lặng.
**RESOURCE_BOUNDS** — `≤ n_events × max_frames_per_clue`.
**FAILURE_FALLBACK_BEHAVIOR** — `unavailable` + `partial`.
**TESTS_REQUIRED** — q16 → 3 event khớp 3 clue; giả lập lệch → `unavailable`;
artifact authority không bị chạm (hash trước/sau).
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_trake.py`,
`tests/test_aic_trake_pipeline.py`, `tests/test_aic_validate_manifest.py`.
**DONE_CRITERIA** — 3 test xanh.
**PROMOTION_GATE** — G-8A.1: `AUTHORITY_RESPECTED=true`, `FAIL_CLOSED_ON_MISMATCH=true`.
**HANDOFF_IMPACT** — H5. **ROLLBACK** — bỏ đăng ký.

### T8A.2 — Verifier TRAKE trên engine `build_trake_answers`

```text
TASK_ID=T8A.2  OWNER_MACHINE=24GB  STATUS=PLANNED  PRIORITY=HIGH_VALUE
DEPENDS_ON=T8A.1            BLOCKS=T8A.3
ESTIMATED_SCOPE=M
```

**GOAL** — Dùng lại `build_trake_answers` để kiểm một bộ frame có tạo thành tuple
hợp lệ (đúng số lượng, tăng nghiêm ngặt theo thời gian) hay không.
**WHY_THIS_TASK_EXISTS** — Solver đã có và đã được đo (`_time_key` docstring có
số liệu thật: 614 cặp liên tiếp chung `frame_idx` trên 192 video). Viết lại là tự
tạo rủi ro.
**ACCURACY_RATIONALE** — Dùng đúng engine nộp bài để kiểm ⇒ verifier không bao giờ
"chấp nhận" tuple mà engine nộp bài sẽ từ chối.
**INPUT_CONTRACT** — event → localization (T8A.1). **OUTPUT_CONTRACT** —
`VerifierResultV1`.
**INTERFACE_LOCK_TYPES_USED** — `VerifierRequestV1`, `VerifierResultV1`,
`OfficialFrameRefV1`.
**EXISTING_MODULES_REUSED** — `trake.build_trake_answers`, `trake._time_key`,
`retrieval.Candidate`, `service.frame_row` (để dựng `Candidate` từ `frame_idx`).
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — dựng `Candidate` từ `CorpusRow` của mỗi localization
(qua `service.frame_row`, **tiêm vào**, không import service trong verifier);
gọi `build_trake_answers(video_id, event_candidates, monotonic=True)`;
có ≥1 `TrakeAnswer` với `len(frame_ids) == n_events` → `supported`.
**ALGORITHM/LOGIC** — uỷ quyền cho engine.
**MUST_PRESERVE** — `monotonic=True`; `_time_key` không đổi; `frame_ids` là
`frame_idx` official.
**MUST_NOT_DO** — Không sửa `trake.py`. Không nới `monotonic`. Không sinh frame
nội suy.
**RESOURCE_BOUNDS** — `depth_plan(n_events, max_total=100)` đã bound sẵn tuple
`≤100`.
**FAILURE_FALLBACK_BEHAVIOR** — không tuple hợp lệ → `contradicted` với
`reason_code="NO_MONOTONIC_TUPLE"`; thiếu event → `abstain`.
**TESTS_REQUIRED** — 3 frame tăng dần → `supported`; frame nghịch thứ tự →
`contradicted`; thiếu 1 event → `abstain`; `trake.py` không đổi (`git diff`).
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_trake_ranking.py`.
**DONE_CRITERIA** — 4 test xanh.
**PROMOTION_GATE** — G-8A.2: `ENGINE_REUSED=true`, `MONOTONIC_ENFORCED=true`.
**HANDOFF_IMPACT** — H5. **ROLLBACK** — bỏ đăng ký.

### T8A.3 — Event thiếu / bằng chứng một phần

```text
TASK_ID=T8A.3  OWNER_MACHINE=24GB  STATUS=PLANNED  PRIORITY=HIGH_VALUE
DEPENDS_ON=T8A.2            BLOCKS=T8A.4
ESTIMATED_SCOPE=S
```

**GOAL** — Xử lý đúng khi chỉ tìm được `k < n_events` event.
**WHY_THIS_TASK_EXISTS** — Round 1 q16: E2 (*hai rồng vàng xoay*) và E4 chưa bao
giờ được xác minh tồn tại. Đây là trạng thái thật, phải biểu diễn được.
**ACCURACY_RATIONALE** — Nộp thiếu ID bị BTC loại vì sai định dạng; verifier phải
báo rõ thiếu để người quyết, không tự bịa frame cho đủ.
**INPUT/OUTPUT/TYPES** — như T8A.2.
**IMPLEMENTATION_STEPS** — `k < n_events` → `verdict="abstain"`,
`status="partial"`, `payload={"events_found": k, "events_required": n_events,
"missing_event_indexes": [...]}`.
**MUST_PRESERVE** — không bịa frame để đủ cardinality.
**MUST_NOT_DO** — Không lặp lại một frame cho hai event (T4.5 đã cấm ở tầng temporal).
**RESOURCE_BOUNDS** — như T8A.2.
**FAILURE_FALLBACK_BEHAVIOR** — `abstain` + `partial`.
**TESTS_REQUIRED** — 2/3 event → `abstain`+`partial`+payload đúng; không nhân bản
frame; contract test TVF.5.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_trake.py`.
**DONE_CRITERIA** — 3 test xanh.
**PROMOTION_GATE** — G-8A.3: `NO_FABRICATED_EVENT=true`, `PARTIAL_IS_EXPLICIT=true`.
**HANDOFF_IMPACT** — H5. **ROLLBACK** — bỏ đăng ký.

### T8A.4 — Test TRAKE

```text
TASK_ID=T8A.4  OWNER_MACHINE=24GB  STATUS=PLANNED  PRIORITY=HIGH_VALUE
DEPENDS_ON=T8A.3            BLOCKS=X5
ESTIMATED_SCOPE=S
```

**GOAL** — Test verifier TRAKE trên q16 + case regression `trake-localization`.
**EXISTING_MODULES_REUSED** — fixture q16; regression set Round 1.
**IMPLEMENTATION_STEPS** — chạy chuỗi đầy đủ cho q16; assert `n_events=3` đến từ
authority; assert `frame_ids` là official `frame_idx`.
**MUST_NOT_DO** — không dùng `round1_submitted` làm ground truth (nó là lựa chọn
của người, và case này BTC đã loại vì định dạng).
**TESTS_REQUIRED** — chính nó. **REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — q16 đi hết chuỗi. **PROMOTION_GATE** — G-8A.4: `Q16_END_TO_END=true`.
**HANDOFF_IMPACT** — H5. **ROLLBACK** — xoá test.

---

## 16. Phase 8B — QA (24 GB, 4 task)

### Trạng thái hiện tại

QA answer **hiện do người gõ**:
[`backend/api/aic_workspace_routes.py:1495`](../../../backend/api/aic_workspace_routes.py)
`QAAnswer(ws.export_video_id(s), ws.export_frame_id(s), query.answer)` —
`query.answer` đến từ workspace review. Có sẵn gate chặn nộp khi QA chưa có đáp
án (`tests/test_aic_qa_flow.py:613`). **Phase 8B không được thay thế đường này**;
nó chỉ được **gợi ý**.

Round 1 q17 nộp `"TÀ PỨA"` và q3 nộp `"5"` — cả hai do người đọc từ frame. q3
`failure_class = qa-answer + mapped-keyframe-sparsity`: cảnh cân chỉ kéo dài
`t=866.9–868.6s` và trong khoảng đó **chỉ có đúng 1 mapped keyframe** — tức có
những đáp án mà lưới official keyframe không chứa. Verifier phải `abstain` trong
tình huống đó, không đoán.

### T8B.1 — Ràng buộc query/video/frame/evidence cho QA

```text
TASK_ID=T8B.1  OWNER_MACHINE=24GB  STATUS=PLANNED  PRIORITY=HIGH_VALUE
DEPENDS_ON=TVF.6, T5.6      BLOCKS=T8B.2
ESTIMATED_SCOPE=S
```

**GOAL** — Dựng `VerifierRequestV1(verifier_type="qa")` gắn chặt QID ↔ video ↔
frame ↔ evidence.
**WHY_THIS_TASK_EXISTS** — Brief §24 yêu cầu chống tái dùng đáp án giữa các truy
vấn. `VerifierRequestV1.validate()` đã ép query-bound; task này dùng đúng nó.
**ACCURACY_RATIONALE** — Đáp án của q3 không bao giờ được xuất hiện ở q17.
**INPUT/OUTPUT** — như TVF.1 với `verifier_type="qa"`.
**EXISTING_MODULES_REUSED** — TVF.1.
**NEW_FILES_PROPOSED** — `backend/aic/search_v2/verifiers/qa.py` `NEW_FILE_PROPOSED`,
`tests/test_aic_search_v2_verifier_qa.py` `NEW_FILE_PROPOSED`.
**IMPLEMENTATION_STEPS** — dùng TVF.1; `payload` thêm `question_clue_id` (clue có
`temporal_role="none"` cuối = block `terminal_qa` của Phase 1B).
**MUST_PRESERVE** — `query_id` trong result bằng `query_id` request.
**MUST_NOT_DO** — Không cache đáp án theo `(video_id, frame_idx)` xuyên truy vấn.
**RESOURCE_BOUNDS** — như TVF.1.
**TESTS_REQUIRED** — evidence của truy vấn khác → `InterfaceLockError`; không state
toàn cục (chạy q3 rồi q17, kết quả q17 không chứa đáp án q3).
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_qa_flow.py`.
**DONE_CRITERIA** — 2 test xanh. **PROMOTION_GATE** — G-8B.1: `QUERY_BOUND=true`,
`NO_CROSS_QUERY_REUSE=true`. **HANDOFF_IMPACT** — H5. **ROLLBACK** — bỏ đăng ký.

### T8B.2 — Trích đáp án từ OCR/visual evidence

```text
TASK_ID=T8B.2  OWNER_MACHINE=24GB  STATUS=PLANNED  PRIORITY=HIGH_VALUE
DEPENDS_ON=T8B.1            BLOCKS=T8B.3
ESTIMATED_SCOPE=M
```

**GOAL** — Gợi ý đáp án từ evidence OCR đã có trong request; `abstain` khi không đủ.
**WHY_THIS_TASK_EXISTS** — 4/25 query là QA và cả 4 đều có intent `ocr`
(q3, q9, q15, q17). OCR là kênh đúng cho đáp án dạng chữ/số.
**ACCURACY_RATIONALE** — q17 đáp án `"TÀ PỨA"` là **text trên biển báo** — chính
là thứ OCR đọc được. Đây là ROI cao nhất của Phase 8B.
**INPUT_CONTRACT** — request QA + evidence `channel_id="ocr_b"`.
**OUTPUT_CONTRACT** — `VerifierResultV1` với `payload={"answer_candidates":[...]}`.
**EXISTING_MODULES_REUSED** — [`backend/aic/ocr_index.py`](../../../backend/aic/ocr_index.py)
(`OcrHit`, `OcrRecord`, `source_occurrences`);
[`backend/aic/ocr_provenance.py`](../../../backend/aic/ocr_provenance.py)
(`canonical_ocr_evidence`).
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — lấy evidence OCR của frame ứng viên; text OCR được
**tiêm** qua context (không đọc index trong verifier); đề xuất ứng viên kèm
`evidence_id`; không có OCR evidence → `abstain`; đáp án > `MAX_ANSWER_CHARS`
(=100, `submission.py:63`) → cắt và ghi cảnh báo.
**ALGORITHM/LOGIC** — trích chuỗi, không sinh văn bản.
**MUST_PRESERVE** — mỗi ứng viên đáp án phải trích được `evidence_id` nguồn.
`MAX_ANSWER_CHARS=100` của luật thi.
**MUST_NOT_DO** — Không sinh đáp án bằng mô hình ngôn ngữ. Không đoán khi lưới
keyframe không chứa khoảnh khắc (bài học q3). Không tự điền vào workspace.
**RESOURCE_BOUNDS** — `≤ len(evidence)` chuỗi OCR, đã bounded.
**FAILURE_FALLBACK_BEHAVIOR** — `abstain` + `reason_code="NO_EVIDENCE"`.
**TESTS_REQUIRED** — q17-like OCR evidence → ứng viên có `evidence_id`; không OCR
→ `abstain`; đáp án dài > 100 ký tự → cắt + cảnh báo; contract test TVF.5.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_ocr_provenance.py`,
`tests/test_aic_submission.py`.
**DONE_CRITERIA** — 4 test xanh.
**PROMOTION_GATE** — G-8B.2: `ANSWER_TRACEABLE_TO_EVIDENCE=true`,
`NO_GENERATED_ANSWER=true`, `LENGTH_RULE_RESPECTED=true`.
**HANDOFF_IMPACT** — H5. **ROLLBACK** — bỏ đăng ký.

### T8B.3 — Chống state cũ, giữ nguyên đường người gõ

```text
TASK_ID=T8B.3  OWNER_MACHINE=24GB  STATUS=PLANNED  PRIORITY=HIGH_VALUE
DEPENDS_ON=T8B.2            BLOCKS=T8B.4
ESTIMATED_SCOPE=S
```

**GOAL** — Đảm bảo gợi ý QA **không bao giờ** tự trở thành đáp án nộp, và đổi
ranking/evidence làm gợi ý cũ hết hạn.
**WHY_THIS_TASK_EXISTS** — Invariant 11/13 của plan REVIEWED: thay đổi
ranking/evidence/config sinh snapshot mới và làm review cũ stale; trạng thái thử
nghiệm không được thành `upload_ready=true`.
**ACCURACY_RATIONALE** — Đây là hàng rào chống chính lỗi mà dự án từng dính:
kết quả máy được coi là đã duyệt.
**INPUT_CONTRACT** — `VerifierResultV1` QA + `snapshot_id`.
**OUTPUT_CONTRACT** — gợi ý có gắn `snapshot_id`.
**EXISTING_MODULES_REUSED** — [`backend/aic/snapshot.py`](../../../backend/aic/snapshot.py)
(`snapshot_id`, `matches_identity`); [`backend/aic/workspace.py`](../../../backend/aic/workspace.py).
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — gắn `snapshot_id` vào `payload`; gợi ý có
`snapshot_id` khác snapshot hiện tại → coi là stale, không hiển thị/không dùng;
**không** ghi vào `query.answer`.
**MUST_PRESERVE** — đường `query.answer` do người gõ giữ nguyên; gate QA hiện có
giữ nguyên.
**MUST_NOT_DO** — Không auto-approve. Không set `upload_ready`. Không sửa
`workspace.py` ghi đáp án.
**RESOURCE_BOUNDS** — O(1).
**FAILURE_FALLBACK_BEHAVIOR** — stale → bỏ qua, không lỗi.
**TESTS_REQUIRED** — gợi ý không ghi vào `query.answer` (test đọc workspace);
snapshot đổi → gợi ý stale; gate QA vẫn chặn khi người chưa gõ đáp án.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_qa_flow.py`,
`tests/test_aic_workspace.py`, `tests/test_aic_submission_redaction.py`.
**DONE_CRITERIA** — 3 test xanh.
**PROMOTION_GATE** — G-8B.3: `SUGGESTION_ONLY=true`, `STALE_DETECTED=true`,
`HUMAN_PATH_UNCHANGED=true`.
**HANDOFF_IMPACT** — H5. **ROLLBACK** — tắt gợi ý.

### T8B.4 — Test QA

```text
TASK_ID=T8B.4  OWNER_MACHINE=24GB  STATUS=PLANNED  PRIORITY=HIGH_VALUE
DEPENDS_ON=T8B.3            BLOCKS=X5
ESTIMATED_SCOPE=S
```

**GOAL** — Test QA verifier trên q3, q9, q15, q17.
**IMPLEMENTATION_STEPS** — 4 query QA đi hết chuỗi; q3 phải `abstain` khi chỉ có
1 mapped keyframe trong khoảng (mô phỏng mapped-keyframe-sparsity); q17 phải đề
xuất được ứng viên từ OCR evidence.
**MUST_NOT_DO** — không dùng `round1_submitted.answer` làm ground truth.
**TESTS_REQUIRED** — chính nó. **REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — 4 query xanh, gồm case `abstain` của q3.
**PROMOTION_GATE** — G-8B.4: `ALL_QA_QUERIES_PASS=true`, `SPARSITY_ABSTAIN=true`.
**HANDOFF_IMPACT** — Kết thúc H5. **ROLLBACK** — xoá test.

---

## 17. Cross-lane integration (6 task)

Không chỗ nối nào được để lại dạng *"nối sau"*. Mỗi chỗ nối là một task có chủ.

### X6 — Golden fixture cho làn 24 GB

```text
TASK_ID=X6     OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=T3.7             BLOCKS=TVF.1, T7.0
ESTIMATED_SCOPE=S
```

**GOAL** — Bộ fixture JSON đóng băng để 24 GB code verifier **mà không cần** chạy
Phase 4/5.
**WHY_THIS_TASK_EXISTS** — Đây là thứ biến "song song logic" thành lịch handoff
dùng được (§5). Không có nó, 24 GB phải chờ hết Phase 5.
**ACCURACY_RATIONALE** — Fixture ghim hình dạng thật, chống hai làn hiểu contract
khác nhau.
**INPUT_CONTRACT** — bundle thật từ T3.1/T3.7.
**OUTPUT_CONTRACT** — `tests/fixtures/aic_search_v2_phase3plus_bundles_v1.jsonl`
`NEW_FILE_PROPOSED`, chứa cho q12/q16/q17/q22: `RetrievalBundleV1`,
`AggregationBundleV1`, và một `LocalizationBundleV1` **dựng tay** (hợp lệ theo
validator) đại diện cho output Phase 5 tương lai.
**INTERFACE_LOCK_TYPES_USED** — `RetrievalBundleV1`, `AggregationBundleV1`,
`LocalizationBundleV1`.
**EXISTING_MODULES_REUSED** — harness `_bundle()`; `canonical_json_bytes`.
**FILES_EXPECTED_TO_MODIFY** — không.
**NEW_FILES_PROPOSED** — fixture ở trên.
**IMPLEMENTATION_STEPS** — sinh bundle, `to_record()`, ghi JSONL canonical (sorted
keys, LF); thêm test khẳng định mọi dòng `from_record()` được và `canonical_digest`
khớp.
**MUST_PRESERVE** — fixture phải **round-trip** qua validator; nếu Phase 5 thật
sau này khác hình dạng, fixture phải được phát lại và 24 GB được báo.
**MUST_NOT_DO** — Không bịa giá trị vi phạm invariant. Không đặt `official_n`
suy diễn.
**RESOURCE_BOUNDS** — 4 query × 3 bundle.
**FAILURE_FALLBACK_BEHAVIOR** — n/a.
**TESTS_REQUIRED** — mọi dòng validate; digest ổn định.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — fixture commit được, test xanh.
**PROMOTION_GATE** — G-X6: `FIXTURE_VALIDATES=true`, `DIGEST_STABLE=true`.
**HANDOFF_IMPACT** — **Điều kiện tiên quyết của H1.**
**ROLLBACK** — xoá fixture.

### X1 — Fan-out `LocalizationBundleV1` → `VerifierRequestV1`

```text
TASK_ID=X1     OWNER_MACHINE=24GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T5.6, TVF.6      BLOCKS=T7.1, T7.2, T7.3, T7.4
ESTIMATED_SCOPE=S
```

**GOAL** — Nối output Phase 5 **thật** vào builder TVF.1 (trước đó chỉ chạy trên
fixture) và điền `payload` riêng cho từng `verifier_type`.
**WHY_THIS_TASK_EXISTS** — TVF.1 cố tình để `payload={}`. X1 là nơi payload từng
verifier được nạp từ `SemanticConstraintV1`.
**ACCURACY_RATIONALE** — Payload sai = verifier kiểm nhầm ràng buộc.
**INPUT_CONTRACT** — `LocalizationBundleV1` thật + `clues` + intents.
**OUTPUT_CONTRACT** — requests đã có payload.
**INTERFACE_LOCK_TYPES_USED** — `VerifierRequestV1`, `LocalizationBundleV1`.
**EXISTING_MODULES_REUSED** — TVF.1, TVF.2; `SemanticConstraintV1`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/verifiers/framework.py`.
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — với mỗi verifier_type được chọn, trích constraint liên
quan từ clue (`quantity_marker` cho count; cặp nhãn cho relation/comparison; nhãn
phủ định cho negation) và đặt vào `payload`; `payload` rỗng → verifier `abstain`.
**MUST_PRESERVE** — `payload` **không** chứa key thuộc `RESERVED_EXTENSION_KEYS`.
**MUST_NOT_DO** — Không parse lại text truy vấn ngoài `SemanticConstraintV1`
(Phase 1B là authority).
**RESOURCE_BOUNDS** — `≤ 7 × max_videos` request.
**FAILURE_FALLBACK_BEHAVIOR** — payload không dựng được → verifier đó `abstain`.
**TESTS_REQUIRED** — payload đúng cho q1 (count+relation+comparison); `payload`
rỗng → `abstain`; không key reserved.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_search_v2_interfaces.py` (C15).
**DONE_CRITERIA** — 3 test xanh trên bundle Phase 5 thật.
**PROMOTION_GATE** — G-X1: `PAYLOAD_FROM_PHASE1B_ONLY=true`, `BOUNDED=true`.
**HANDOFF_IMPACT** — Mở đầu batch H3. **ROLLBACK** — payload rỗng = mọi verifier abstain.

### X2 — `VerifierResultV1` → điểm cuối

```text
TASK_ID=X2     OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=T7.1, T7.2, T7.3, T7.4   BLOCKS=X3
ESTIMATED_SCOPE=M
```

**GOAL** — Quyết định verdict của verifier ảnh hưởng thứ hạng video/frame thế nào.
**WHY_THIS_TASK_EXISTS** — TVF.6 cố tình **không** đụng ranking. Đây là nơi duy
nhất được đụng, và nó thuộc làn 32 GB.
**ACCURACY_RATIONALE** — `contradicted` phải hạ bậc, không phải xoá — Accuracy-First
giữ mâu thuẫn (Interface Lock §14). `abstain` phải **trung tính tuyệt đối**.
**INPUT_CONTRACT** — `tuple[VerifierResultV1, ...]` + `LocalizationBundleV1`.
**OUTPUT_CONTRACT** — localization đã điều chỉnh điểm + `extensions` ghi đóng góp.
**INTERFACE_LOCK_TYPES_USED** — `VerifierResultV1`, `LocalizationBundleV1`.
**EXISTING_MODULES_REUSED** — `localization.py`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/localization.py`.
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — hệ số theo verdict là **tham số**; giá trị cấu trúc an
toàn: `supported=1.0, abstain=1.0, contradicted=1.0, unavailable=1.0` (trung tính
hoàn toàn) cho tới khi có phép đo; ghi mọi `verifier_type`/`verdict`/`confidence`
vào `extensions`; **không** xoá localization nào.
**ALGORITHM/LOGIC** — nhân hệ số, tường minh.
**MUST_PRESERVE** — không localization nào bị xoá bởi verifier; `abstain` không
đổi thứ hạng.
**MUST_NOT_DO** — Không đặt trọng số bằng trực giác. Không để verifier loại bỏ
ứng viên (Round 1 dạy: người phải kéo được ứng viên từ hạng 91 lên — xoá là mất
vĩnh viễn).
**RESOURCE_BOUNDS** — O(results × localizations).
**FAILURE_FALLBACK_BEHAVIOR** — không result → điểm không đổi.
**TESTS_REQUIRED** — `abstain` không đổi thứ hạng; `contradicted` hạ bậc nhưng
**không xoá**; hệ số trung tính = không đổi gì; mọi verdict ghi vào `extensions`.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — 4 test xanh.
**PROMOTION_GATE** — G-X2: `NO_CANDIDATE_DELETION=true`, `ABSTAIN_NEUTRAL=true`,
`WEIGHTS_EXPLICIT=true`.
**HANDOFF_IMPACT** — Mở đầu batch H4. **ROLLBACK** — hệ số trung tính.

### X3 — Chọn official frame cuối + nối production order

```text
TASK_ID=X3     OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=CRITICAL
DEPENDS_ON=X2               BLOCKS=X4
ESTIMATED_SCOPE=M
```

**GOAL** — Biến `LocalizationBundleV1` thành danh sách slot cuối theo **đúng**
production order hiện có, sau đó mới áp shot diversity và snapshot.
**WHY_THIS_TASK_EXISTS** — Đây là phần Phase 6 duy nhất còn thật (§12), và là chỗ
nối vào tài sản nộp bài.
**ACCURACY_RATIONALE** — H1/H2/H3 của `slots.py`: luôn điền đủ 100 slot; chỉ 5
ngưỡng {1,5,20,50,100} có giá trị; hai frame cùng shot là một phiếu.
**INPUT_CONTRACT** — localization đã chấm lại (X2) + fused baseline.
**OUTPUT_CONTRACT** — danh sách slot, chưa bật mặc định.
**INTERFACE_LOCK_TYPES_USED** — `LocalizationBundleV1`, `OfficialFrameRefV1`.
**EXISTING_MODULES_REUSED** — [`backend/aic/slots.py`](../../../backend/aic/slots.py)
(`fill_slots`, `pick_diverse`, `DEFAULT_TIER_SIZES`);
[`backend/aic/fusion.py`](../../../backend/aic/fusion.py) (`diversify_by_shot`);
`service.shot_map`.
**FILES_EXPECTED_TO_MODIFY** — `backend/aic/search_v2/localization.py`.
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — hợp nhất localization với fused baseline (baseline
**không** bị thay thế; đây là hypothesis hợp nhất riêng, ghi rõ); áp
`diversify_by_shot`; điền đủ 100 slot; **mặc định tắt** — chỉ bật qua cờ.
**MUST_PRESERVE** — `frame_idx` là giá trị nộp; `experimental_search_v2=false`
giữ nguyên hành vi legacy từng byte (invariant 1).
**MUST_NOT_DO** — Không đổi `DEFAULT_ARMS`, RRF `k=3`, `top=100`, mapped-only
density, production shot diversity (invariant 7). Không bật mặc định. Không set
`upload_ready`.
**RESOURCE_BOUNDS** — 100 slot.
**FAILURE_FALLBACK_BEHAVIOR** — lỗi bất kỳ → dùng fused baseline nguyên vẹn.
**TESTS_REQUIRED** — cờ tắt → output byte-identical với hiện tại; cờ bật → đủ 100
slot, không trùng frame; shot diversity được áp; baseline luôn còn dùng được.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_search_defaults.py`,
`tests/test_aic_fuse_diversify.py`, `tests/test_aic_regression_invariants.py`,
`tests/test_aic_official_submission.py`.
**DONE_CRITERIA** — 4 test xanh, đặc biệt test byte-identical khi tắt.
**PROMOTION_GATE** — G-X3: `LEGACY_BYTE_IDENTICAL_WHEN_OFF=true`,
`DEFAULT_OFF=true`, `100_SLOTS=true`, `PRODUCTION_INVARIANTS_UNCHANGED=true`.
**HANDOFF_IMPACT** — H4. **ROLLBACK** — cờ tắt.

### X4 — Phơi Phase 3+ ra API (đổi model có chủ ý)

```text
TASK_ID=X4     OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=X3               BLOCKS=X5
ESTIMATED_SCOPE=M
```

**GOAL** — Thêm một field response **mới** cho kết quả Phase 3+, **không** đụng
`AicSearchV2Sidecar`.
**WHY_THIS_TASK_EXISTS** — Xem §3(b): `extra="forbid"` + `phase3_fusion_applied:
Literal[False]` khoá cứng sidecar. Đây là ràng buộc contract thật, phải xử lý
tường minh.
**ACCURACY_RATIONALE** — Không trực tiếp; nhưng người vận hành không nhìn thấy
kết quả thì không dùng được nó trong 3 tiếng thi.
**INPUT_CONTRACT** — output X3.
**OUTPUT_CONTRACT** — field mới `search_v2_phase3` trên `AicSearchResponse`,
`None` khi tắt.
**INTERFACE_LOCK_TYPES_USED** — `AggregationBundleV1`, `TemporalBundleV1`,
`LocalizationBundleV1` (dạng record).
**EXISTING_MODULES_REUSED** — [`backend/api/aic_models.py`](../../../backend/api/aic_models.py).
**FILES_EXPECTED_TO_MODIFY** — `backend/api/aic_models.py`, `backend/aic/service.py`.
**NEW_FILES_PROPOSED** — không.
**IMPLEMENTATION_STEPS** — model mới `AicSearchV2Phase3` với `extra="forbid"`,
mọi field khớp record của bundle; `AicSearchResponse.search_v2_phase3: ... | None
= None`; **không** sửa `AicSearchV2Sidecar`; `phase3_fusion_applied` **vẫn**
`Literal[False]` vì Phase 3 fusion không xảy ra *bên trong sidecar Phase 2B*.
**MUST_PRESERVE** — `AicSearchV2Sidecar` không đổi một dòng. Response cũ khi tắt
không đổi.
**MUST_NOT_DO** — Không nới `Literal[False]`. Không thêm key vào sidecar. Không
bật mặc định.
**RESOURCE_BOUNDS** — payload bounded bởi bounds của bundle.
**FAILURE_FALLBACK_BEHAVIOR** — bundle thiếu → `None`.
**TESTS_REQUIRED** — response cũ không đổi khi tắt; `AicSearchV2Sidecar` schema
không đổi (so JSON schema); field mới validate; bật → field có, sidecar vẫn
`phase3_fusion_applied=False`.
**REGRESSION_TESTS_REQUIRED** — `tests/test_aic_service_api.py` toàn bộ.
**DONE_CRITERIA** — 4 test xanh.
**PROMOTION_GATE** — G-X4: `SIDECAR_MODEL_UNCHANGED=true`,
`LEGACY_RESPONSE_UNCHANGED=true`, `DEFAULT_OFF=true`.
**HANDOFF_IMPACT** — H4. **ROLLBACK** — field `None`.

### X5 — Harness replay end-to-end 25 query

```text
TASK_ID=X5     OWNER_MACHINE=32GB   STATUS=PLANNED   PRIORITY=HIGH_VALUE
DEPENDS_ON=X4, T8A.4, T8B.4         BLOCKS=—
ESTIMATED_SCOPE=M
```

**GOAL** — Chạy toàn chuỗi Phase 2B→8B cho 25 query và sinh một báo cáo so sánh
được giữa các lần chạy.
**WHY_THIS_TASK_EXISTS** — Tầng D của chiến lược test (§20); cũng là công cụ cho
mọi calibration sau này.
**ACCURACY_RATIONALE** — Đây là nơi duy nhất thấy được tác động tổng hợp; từng
phase xanh không bảo đảm chuỗi xanh.
**INPUT_CONTRACT** — 25 query + artifact thật.
**OUTPUT_CONTRACT** — `runs/phase3plus_replay/<timestamp>/` + report.
**EXISTING_MODULES_REUSED** — `scripts/aic_searchv2_calibrate.py`;
[`backend/aic/atomic_io.py`](../../../backend/aic/atomic_io.py).
**NEW_FILES_PROPOSED** — `scripts/aic_searchv2_replay.py` `NEW_FILE_PROPOSED`.
**IMPLEMENTATION_STEPS** — chạy từng query, ghi mọi bundle digest, usage, bound,
`truncated`, verdict verifier; so với lần chạy trước và báo cáo **delta**.
**MUST_PRESERVE** — ghi digest để tái lập; không ghi đè run cũ.
**MUST_NOT_DO** — Không coi output là ground truth. Không ghi vào `runs/d1/`.
**RESOURCE_BOUNDS** — 25 query × bound của từng phase.
**FAILURE_FALLBACK_BEHAVIOR** — query lỗi → ghi lỗi, chạy tiếp query khác.
**TESTS_REQUIRED** — smoke test trên 2 query; script không ghi ngoài `runs/`.
**REGRESSION_TESTS_REQUIRED** — full AIC suite.
**DONE_CRITERIA** — 25 query chạy hết, report có delta.
**PROMOTION_GATE** — G-X5: `ALL_25_COMPLETE=true`, `DELTA_REPORTED=true`,
`NO_RUNS_D1_WRITE=true`.
**HANDOFF_IMPACT** — Kết thúc H6. **ROLLBACK** — xoá script.

---

## 18. Kế hoạch bound / bounded work

Nguyên tắc: **không phase nào kết thúc bằng một mặc định vô hạn.** Mỗi con số
hoặc (a) dẫn xuất từ authority đã khoá, hoặc (b) là mức tối thiểu về cấu trúc,
hoặc (c) có task hiệu chỉnh gắn tên.

| Bound | Giá trị khởi điểm | Nguồn | Hiệu chỉnh |
|---|---|---|---|
| `max_unique_candidates` (2B) | 1800 | Phase 2A khoá | — |
| `max_evidence_records` (2B) | 1800 | Phase 2A khoá | — |
| `max_evidence_bytes` | 4 194 304 | Phase 2A khoá | — |
| `total_deadline_ms` | 120 000 | Phase 2A khoá | — |
| `max_clues` / `max_clues_per_video` | 3 | Phase 2A khoá; **khớp cấu trúc** (query có ≤3 clue, đo được) | — |
| `max_videos` (Phase 3) | 5 | kế thừa `max_videos_for_refinement` | **T3.8** {5,10,20,50} |
| fusion strategy | `clue_rrf_sum` | mặc định ít giả định nhất | **T3.8** |
| missing-required penalty | 1.0 (không phạt) | tối thiểu cấu trúc | **T3.8** |
| `beam_width` (Phase 4) | **bắt buộc truyền**; tối thiểu 1 | tối thiểu cấu trúc | **T4.7** {1,2,4,8} |
| `max_frames_per_step` | **bắt buộc truyền**; tối thiểu 1 | tối thiểu cấu trúc | **T4.7** {1,2,4} |
| `max_hypotheses` (Phase 4) | `max_videos × beam_width` | **dẫn xuất**, thay cho 9480 kế thừa sai ngữ nghĩa | **T4.7** |
| `order_weight` | trung tính (hằng 1.0) | tối thiểu cấu trúc | **T4.7** |
| rows scored (Phase 5) | `≤ 5 × 3 × 632 = 9480` | **đo được**: max 632 row/video trên 873 video; khớp `max_rows_scored` Phase 2A | — |
| `max_frames_per_clue` | **bắt buộc truyền** | — | **T5.7** {1,3,5,10,20} |
| `max_videos` (Phase 5) | kế thừa Phase 4 | — | **T5.7** {5,10,20} |
| encode calls (Phase 5) | `≤ 3` | = số clue riêng biệt, cache theo clue | — |
| detection/frame | `≤ 100` | **hằng số BTC ship** (100 detection/keyframe) | — |
| `min_score` (verifier) | tham số truy vấn | — | cùng T5.7/đo riêng |
| `iou_merge` (count) | 1.0 (không gộp) | tối thiểu cấu trúc | quyết định của người |
| `margin` (relation/comparison) | 0.0 (so sánh chặt) | tối thiểu cấu trúc | quyết định của người |
| verifier/truy vấn | `≤ 7` | `len(VERIFIER_TYPES)` | — |
| TRAKE tuple | `≤ 100` | `depth_plan(max_total=100)` đã có | — |
| slot cuối | 100 | luật thi + `slots.py` | — |

```text
UNBOUNDED_PHASE_COUNT=0
PHASE3_PLUS_NUMERICAL_BOUNDS_STATUS=DERIVED_OR_CALIBRATION_TASK_ASSIGNED
```

**Quy tắc "tối thiểu cấu trúc":** khi chưa có phép đo, giá trị mặc định là giá trị
làm **ít việc nhất và thay đổi hành vi ít nhất** (beam 1, không phạt, không gộp,
trọng số trung tính). Đó không phải một ngân sách được phát minh — đó là *không
tiêu ngân sách nào*. Mọi giá trị lớn hơn phải đi qua task hiệu chỉnh và chữ ký
của người.

---

## 19. Chiến lược đánh giá độ chính xác

### Ràng buộc nghiệt ngã: KHÔNG CÓ GROUND TRUTH

[`AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json`](../../Reports/Round1/AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json)
ghi rõ ngay trong file:

```text
ground_truth_available = false
"Khong co ground truth per-query cua BTC. Moi expected_ground_truth deu la
 NEEDS_GROUND_TRUTH. KHONG dung file nay lam oracle cho toi khi co dap an that."
```

Mọi `expected_ground_truth` = `NEEDS_GROUND_TRUTH`. Vì vậy **cấm** dùng từ
"accuracy" cho bất kỳ số nào sinh ra từ bộ này.

### Cái gì đo được — và gọi tên đúng

| Metric | Định nghĩa | Dùng ở |
|---|---|---|
| `video_rank_of_round1_submission` | hạng của video mà **người vận hành** đã nộp, trong `AggregationBundleV1` | T3.8 |
| `frame_rank_within_video` | hạng của frame đã nộp, trong `LocalizationBundleV1` của đúng video đó | T5.7 |
| `deepest_rescue_rank_covered` | với 5 case `ranking-quality` (rescue 91/87/80/47/36), ứng viên đó có vào `max_videos`/`max_frames_per_clue` không | T3.8, T5.7 |
| `clue_coverage_of_top_video` | video top-1 phủ bao nhiêu clue | T3.8 |
| `truncated_rate` | tỉ lệ query chạm bound | mọi calibration |
| `verifier_verdict_distribution` | supported/contradicted/abstain/unavailable | T7.x, X5 |
| `bundle_digest_delta` | bundle nào đổi giữa hai lần chạy | X5 |

**`round1_submitted` là lựa chọn của người vận hành, không phải đáp án BTC.**
Với 5/9 case, correctness được ghi là `SUSPECTED_WRONG`. Một thay đổi làm tụt
hạng của `round1_submitted` **có thể là cải thiện**. Vì vậy các metric trên là
**tín hiệu chẩn đoán**, không phải hàm mục tiêu.

### Bộ case dùng cho từng phase

| Phase | Case | Vì sao |
|---|---|---|
| 3 | cả 25 query; đặc biệt 18 query `multi_shot` | aggregation là bài toán multi-shot |
| 3 | q22 (`partial`, ASR unavailable) | union modality khi thiếu kênh |
| 3 | q17 (OCR one-to-many) | không thu gọn evidence |
| 4 | q16 (3 event), q24 (`context` đầu), 8 query `event,event` | 4 hình dạng thứ tự |
| 4 | q2 (*"lần lượt xuất hiện bốn lần"*) | sự kiện lặp |
| 5 | q7/q17/q21/q8/q14 (rescue 91/87/80/47/36) | `ranking-quality` |
| 5 | **q8 vs q14** — cùng nội dung, cùng video `L26_V171`, frame 5760 vs 5888 | giữ nhiều frame khả dĩ trong một video |
| 5 | q3 (chỉ 1 mapped keyframe trong cảnh cân) | mapped-keyframe sparsity |
| 7 | q1 (count+relation+comparison), q15 (negation), 13 clue `count` | verifier |
| 8A | q16 + case `trake-localization` | cardinality + thứ tự |
| 8B | q3, q9, q15, q17 | QA/OCR |

### Cấm

- Dùng output của một module làm GT cho chính nó (invariant 15).
- Dùng R2/R3 **năm nay** như thể đã phát hành — chúng chưa tồn tại. R2_OLD/R3_OLD
  chỉ là **stress case lịch sử**.
- Gọi bất kỳ số nào là "accuracy" khi `ground_truth_available=false`.

---

## 20. Chiến lược test

Bốn tầng, đúng như brief §38.

| Tầng | Là gì | Ở đâu |
|---|---|---|
| **A. Unit** | hàm thuần: RRF kernel, `frame_time_key`, hình học box, đếm | mỗi module test riêng |
| **B. Contract/interface** | mọi bundle `validate()`/round-trip/digest; tái dùng C01–C18 | `tests/test_aic_search_v2_interfaces.py` + module test |
| **C. Integration** | 25 query qua từng phase với fake runner/fake service | T3.9, T4.8, T5.8, TVF.5 |
| **D. End-to-end / replay** | chuỗi đầy đủ với artifact thật | X5 |

### Quy tắc

1. **Tái dùng harness sẵn có.** `_pipeline()` / `_bundle()` của
   `tests/test_aic_search_v2_interfaces.py:66-124` và fixture `service` của
   `tests/test_aic_service_api.py`. Không dựng corpus giả thứ hai.
2. **Fixture query không đổi.** `tests/fixtures/aic_search_v2_phase1c_intents_v1.jsonl`
   là authority; không thêm query giả.
3. **Mỗi phase giữ full regression.** Baseline hiện tại
   `1719 passed, 3 skipped, 407 subtests`. Số tăng phải giải thích được.
4. **Windows luôn `PYTHONUTF8=1`.** Thiếu nó, `tests/test_aic_ocr_gate_labels.py`
   đỏ giả vì locale `cp1252` — môi trường, không phải code.
5. **Test tiêu cực là bắt buộc**, không phải tuỳ chọn: mỗi invariant của §3 R1–R7
   phải có ít nhất một test chứng minh nó **fail closed**.

### Lệnh gate trước mỗi push

```bash
ruff check backend/ scripts/ pipelines/ tests/
```

```bash
ruff format --check backend/ scripts/ pipelines/ tests/
```

```bash
PYTHONUTF8=1 pytest tests/test_aic_*.py tests/test_submission_path_guard.py -q
```

`ruff` một mình **không đủ** — đã có tiền lệ ruff xanh trong khi authority test
gãy 44 case.

---

## 21. Promotion gate

Mỗi phase kết thúc bằng verdict **của người**: `GO` / `MODIFY` / `DROP`. Không tự
động chạy tiếp (invariant 18).

### Chiều đánh giá — dùng chung cho mọi phase

```text
CORRECTNESS          không mất query/clue/evidence; ngữ nghĩa đúng
AUTHORITY            digest/lock khớp; không sửa artifact bị pin
INTERFACE            mọi bundle validate; không phụ thuộc internal Phase 2B
IDENTITY             (video_id,n) và frame_idx không bị lẫn; không synthesize thời gian
PROVENANCE           truy ngược được tới evidence và authority dịch
BOUNDED_WORK         mọi list có trần; truncated báo đúng
REGRESSION           full AIC suite xanh, số test giải thích được
BEHAVIOUR            không crash / OOM / hang / rò rỉ bộ nhớ
DEFAULTS             tắt mặc định; legacy byte-identical khi tắt
```

**Không** tái lập trần latency/RSS cũ. `P95 <= 2812 ms` và `RSS <= 4891 MiB` đã
`RETIRED` và không được thay bằng con số khác
([Accuracy-First policy §2](AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md)).
Latency/RAM vẫn **đo và ghi** như thông tin chẩn đoán.

### Gate theo phase

| Gate | Phase | Điều kiện |
|---|---|---|
| `G-PHASE3` | 3 | G-3.1…G-3.10 PASS; 25 query qua; bound đo xong |
| `G-PHASE4` | 4 | G-4.1…G-4.9 PASS; `max_hypotheses` **không** = 9480 |
| `G-PHASE5` | 5 | G-5.1…G-5.9 PASS; `LOCALIZATION_CONTRACT_FROZEN` |
| `G-VF` | framework | G-VF.1…G-VF.6 PASS; verifier không import service |
| `G-PHASE7` | 7 | G-7.0…G-7.4 PASS; `MISSING_IS_ABSTAIN` ở mọi verifier |
| `G-PHASE8A` | 8A | G-8A.1…G-8A.4 PASS; authority q16 nguyên vẹn |
| `G-PHASE8B` | 8B | G-8B.1…G-8B.4 PASS; đường người gõ không đổi |
| `G-INTEGRATION` | X | G-X1…G-X6 PASS; legacy byte-identical khi tắt |

---

## 22. Lịch bàn giao tuần tự 32 GB ↔ 24 GB

```text
PARALLEL_WRITERS_ALLOWED=false
SHARED_BRANCH=phase2-plus
HANDOFF_CHECKPOINT_COUNT=6
FIRST_HANDOFF_CHECKPOINT=H1
```

Nguyên tắc xếp batch: **gộp task cùng chủ đề vào một batch dài**, để không đổi
máy sau mỗi commit nhỏ; nhưng cắt batch tại đúng điểm mà làn kia có việc không
bị chặn.

```text
H0  32GB  ████████████  T3.1…T3.10 + X6                       (11 task)
H1  →24GB ████████      TVF.1…TVF.6 + T7.0                    ( 7 task)
H2  →32GB ██████████████████  T4.1…T4.9 + T5.1…T5.9           (18 task)
H3  →24GB ██████████    X1 + T7.1…T7.4                        ( 5 task)
H4  →32GB ██████        X2 + X3 + X4                          ( 3 task)
H5  →24GB ████████      T8A.1…T8A.4 + T8B.1…T8B.4             ( 8 task)
H6  →32GB ██            X5 + báo cáo hoàn tất                 ( 1 task + report)
```

Chỉ **6 lần đổi máy** cho 54 task. Không batch nào ngắn hơn 1 task, và không lần
đổi máy nào xảy ra giữa chừng một phase.

### Vì sao 24 GB được thả sớm ở H1

Vì `VerifierRequestV1` / `VerifierResultV1` / `LocalizationBundleV1` đã **đóng
băng** ở Phase 2B.5. 24 GB chỉ cần **hình dạng**, không cần producer chạy thật.
X6 cung cấp hình dạng đó dưới dạng fixture đã validate. Đây chính là chỗ
`LOGICAL_PARALLELISM` được đổi thành lịch tuần tự có ích.

---

### H1 — 32 GB → 24 GB

```text
HANDOFF_ID=H1
FROM_MACHINE=32GB
TO_MACHINE=24GB
TASKS_COMPLETED_BEFORE_HANDOFF=T3.1,T3.2,T3.3,T3.4,T3.5,T3.6,T3.7,T3.8,T3.9,T3.10,X6
REQUIRED_TESTS_BEFORE_PUSH=
  ruff check backend/ scripts/ pipelines/ tests/
  ruff format --check backend/ scripts/ pipelines/ tests/
  PYTHONUTF8=1 pytest tests/test_aic_*.py tests/test_submission_path_guard.py -q
REQUIRED_STATE=
  PHASE3_STATUS=GO (người ký ở T3.10)
  X6 fixture đã commit và validate
  search_v2 sidecar dict KHÔNG đổi
CONTRACTS_THAT_MUST_BE_STABLE=
  RetrievalBundleV1 (đã khoá 2B.5)
  AggregationBundleV1 (đã khoá 2B.5)
  LocalizationBundleV1 fixture hình dạng (X6)
  VerifierRequestV1 / VerifierResultV1 (đã khoá 2B.5)
HANDOFF_SHA=<điền lúc chạy thật; KHÔNG bịa trong plan>
RECEIVER_FIRST_TASK=TVF.1
RECEIVER_READ_FILES=
  docs/Plans/Current/CURRENT_WORKING_STATE.md
  docs/Plans/Current/AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md
  docs/Plans/Current/AIC_SearchV2_Phase3Plus_Detailed_Implementation_Plan_2026-08-28.md §13–§14
  docs/Handoff/24GB/NEXT_TASK.md
RECEIVER_SMOKE_CHECK=
  git rev-parse HEAD == HANDOFF_SHA
  PYTHONUTF8=1 pytest tests/test_aic_search_v2_interfaces.py -q
  python -c "import json;[json.loads(l) for l in open('tests/fixtures/aic_search_v2_phase3plus_bundles_v1.jsonl',encoding='utf-8')]"
STOP_CONDITION=sau TVF.6 → dừng ghi, push, ghi HANDOFF_SHA cho H2
```

### H2 — 24 GB → 32 GB

```text
HANDOFF_ID=H2   FROM=24GB   TO=32GB
TASKS_COMPLETED_BEFORE_HANDOFF=TVF.1…TVF.6, T7.0
REQUIRED_TESTS_BEFORE_PUSH=ba lệnh gate ở §20
REQUIRED_STATE=
  G-VF.1…G-VF.6 PASS
  G-7.0 PASS; artifact ObjectIndex KHÔNG bị chạm (và không bị tự build)
CONTRACTS_THAT_MUST_BE_STABLE=VerifierRequestV1, VerifierResultV1, DetectionStore API
HANDOFF_SHA=<điền lúc chạy thật>
RECEIVER_FIRST_TASK=T4.1
RECEIVER_READ_FILES=plan §10–§11, Interface Lock §11–§12
RECEIVER_SMOKE_CHECK=HEAD khớp; pytest tests/test_aic_search_v2_verifiers.py -q
STOP_CONDITION=sau T5.9 → dừng ghi
```

### H3 — 32 GB → 24 GB

```text
HANDOFF_ID=H3   FROM=32GB   TO=24GB
TASKS_COMPLETED_BEFORE_HANDOFF=T4.1…T4.9, T5.1…T5.9
REQUIRED_TESTS_BEFORE_PUSH=ba lệnh gate
REQUIRED_STATE=
  G-PHASE4 PASS, G-PHASE5 PASS
  LOCALIZATION_CONTRACT_FROZEN=true   ← 24 GB sẽ code dựa vào nó
  nếu hình dạng LocalizationBundleV1 khác fixture X6 → PHẢI phát lại X6 và nói rõ
CONTRACTS_THAT_MUST_BE_STABLE=LocalizationBundleV1 (thật, không còn là fixture)
HANDOFF_SHA=<điền lúc chạy thật>
RECEIVER_FIRST_TASK=X1
RECEIVER_READ_FILES=plan §14, §17 (X1)
RECEIVER_SMOKE_CHECK=HEAD khớp; pytest tests/test_aic_search_v2_localization.py -q
STOP_CONDITION=sau T7.4 → dừng ghi
```

### H4 — 24 GB → 32 GB

```text
HANDOFF_ID=H4   FROM=24GB   TO=32GB
TASKS_COMPLETED_BEFORE_HANDOFF=X1, T7.1, T7.2, T7.3, T7.4
REQUIRED_TESTS_BEFORE_PUSH=ba lệnh gate
REQUIRED_STATE=G-PHASE7 PASS; mọi verifier có MISSING_IS_ABSTAIN
CONTRACTS_THAT_MUST_BE_STABLE=VerifierResultV1 payload của 4 verifier
HANDOFF_SHA=<điền lúc chạy thật>
RECEIVER_FIRST_TASK=X2
RECEIVER_READ_FILES=plan §17 (X2, X3, X4), §3(b)
RECEIVER_SMOKE_CHECK=HEAD khớp; pytest tests/test_aic_search_v2_verifier_*.py -q
STOP_CONDITION=sau X4 → dừng ghi
```

### H5 — 32 GB → 24 GB

```text
HANDOFF_ID=H5   FROM=32GB   TO=24GB
TASKS_COMPLETED_BEFORE_HANDOFF=X2, X3, X4
REQUIRED_TESTS_BEFORE_PUSH=ba lệnh gate
REQUIRED_STATE=
  G-X2, G-X3, G-X4 PASS
  LEGACY_BYTE_IDENTICAL_WHEN_OFF=true
  AicSearchV2Sidecar model KHÔNG đổi
CONTRACTS_THAT_MUST_BE_STABLE=AicSearchResponse.search_v2_phase3
HANDOFF_SHA=<điền lúc chạy thật>
RECEIVER_FIRST_TASK=T8A.1
RECEIVER_READ_FILES=plan §15–§16; TRAKE Authority Lock
RECEIVER_SMOKE_CHECK=HEAD khớp; pytest tests/test_aic_trake.py tests/test_aic_qa_flow.py -q
STOP_CONDITION=sau T8B.4 → dừng ghi
```

### H6 — 24 GB → 32 GB (chốt)

```text
HANDOFF_ID=H6   FROM=24GB   TO=32GB
TASKS_COMPLETED_BEFORE_HANDOFF=T8A.1…T8A.4, T8B.1…T8B.4
REQUIRED_TESTS_BEFORE_PUSH=ba lệnh gate
REQUIRED_STATE=G-PHASE8A PASS, G-PHASE8B PASS
CONTRACTS_THAT_MUST_BE_STABLE=toàn bộ
HANDOFF_SHA=<điền lúc chạy thật>
RECEIVER_FIRST_TASK=X5
RECEIVER_READ_FILES=plan §17 (X5), §19
RECEIVER_SMOKE_CHECK=HEAD khớp; full AIC suite
STOP_CONDITION=X5 xong + báo cáo hoàn tất → Phase 3+ DONE
```

### Giao thức bàn giao (không đổi so với `docs/Handoff/24GB/README.md`)

Máy đang giữ quyền, trước khi giao: xong đơn vị công việc (không giao giữa
chừng) → chạy đủ 3 gate → commit → `git push origin phase2-plus` → ghi exact
HEAD vào `handoff_manifest.json` → **ngừng ghi**.

Máy nhận:

```bash
git fetch origin
```

```bash
git switch phase2-plus
```

```bash
git pull --ff-only origin phase2-plus
```

```bash
git rev-parse HEAD
```

Chỉ khi `HEAD == HANDOFF_SHA` mới bắt đầu. Lệch → **dừng và hỏi**. Không merge,
không rebase, không force.

---

## 23. Thứ tự thực thi

| STEP | OWNER | TASK_IDS | WHY_NOW | BLOCKED_UNTIL | HANDOFF_AFTER? |
|---:|---|---|---|---|---|
| 1 | 32GB | T3.1 | Không có bundle thì không có Phase 3 | — | không |
| 2 | 32GB | T3.2, T3.3 | Cửa vào + group là nền của mọi bước sau | T3.1 | không |
| 3 | 32GB | T3.4, T3.5 | Chuẩn hoá điểm rồi mới dựng contribution | T3.3 | không |
| 4 | 32GB | T3.6, T3.7 | Fusion rồi phát bundle 3→4 | T3.5 | không |
| 5 | 32GB | T3.9, X6 | Test trước, rồi đóng fixture cho làn kia | T3.7 | không |
| 6 | 32GB | T3.8, T3.10 | Đo bound rồi chốt gate Phase 3 | T3.7, T3.9 | **H1** |
| 7 | 24GB | TVF.1, TVF.2, TVF.3 | Chạy trên fixture X6, không cần Phase 4/5 | H1 | không |
| 8 | 24GB | TVF.4, TVF.5, TVF.6 | Hoàn thiện framework | TVF.3 | không |
| 9 | 24GB | T7.0 | Index detection — hoàn toàn độc lập, làm khi rảnh lane | TVF.3 | **H2** |
| 10 | 32GB | T4.1, T4.2 | Khoá thời gian + mô hình thứ tự | H2 | không |
| 11 | 32GB | T4.3, T4.4, T4.5 | Sinh + chấm + lặp sự kiện | T4.2 | không |
| 12 | 32GB | T4.6, T4.8 | Phát bundle 4→5 rồi test | T4.5 | không |
| 13 | 32GB | T4.7, T4.9 | Đo bound rồi chốt gate Phase 4 | T4.6, T4.8 | không |
| 14 | 32GB | T5.1, T5.2, T5.3 | Chọn target → gọi engine → đóng gói evidence | T4.9 | không |
| 15 | 32GB | T5.4, T5.5, T5.6 | Cắt → rematch → phát bundle 5→verifier | T5.3 | không |
| 16 | 32GB | T5.8, T5.7, T5.9 | Test, đo bound, chốt gate Phase 5 | T5.6 | **H3** |
| 17 | 24GB | X1 | Nối Phase 5 thật vào builder verifier | H3 | không |
| 18 | 24GB | T7.1, T7.2 | Hai verifier ROI cao nhất (count 13, relation 22) | X1, T7.0 | không |
| 19 | 24GB | T7.3, T7.4 | Hai verifier OPTIONAL | X1, T7.0 | **H4** |
| 20 | 32GB | X2 | Verdict ảnh hưởng điểm — thuộc làn ranking | H4 | không |
| 21 | 32GB | X3 | Chọn frame cuối + production order | X2 | không |
| 22 | 32GB | X4 | Phơi API bằng field mới | X3 | **H5** |
| 23 | 24GB | T8A.1…T8A.4 | TRAKE trên engine sẵn có | H5 | không |
| 24 | 24GB | T8B.1…T8B.4 | QA gợi ý, không thay đường người gõ | TVF.6, T5.6 | **H6** |
| 25 | 32GB | X5 | Replay 25 query + báo cáo hoàn tất | H6 | không |

`T7.5` không có STEP — `DEFERRED`.

---

## 24. Việc hoãn / tuỳ chọn

| ID | Việc | Trạng thái | Bằng chứng / lý do | Ai gỡ |
|---|---|---|---|---|
| D-1 | **ASR retrieval** | `DEFERRED_UNTIL_AUTHORITY` | AIC không có artifact ASR. `data/asr` chỉ có 16 file `video_00N_asr.json` — namespace V-MARS, không phải `L21_V001`. `backend/search/asr_search.py` thuộc hệ khác. Đo được: `asr` = **1/41 clue**. `AicSearchV2Evidence.capability` là `Literal["visual","ocr"]` — API cũng chưa cho | Người, sau khi có artifact + authority |
| D-2 | **Typed temporal relation vocabulary** (`BEFORE/FIRST/LAST/NEAR/APPROX_GAP/SAME_SHOT`) | `DEFERRED` | Phase 1B chỉ phát `temporal_role ∈ {none,event,context}` + `temporal_marker`. Mở rộng = đổi Phase 1B = authority mới | Người, kèm gói authority Phase 1B mới |
| D-3 | **`LocalizationBundleV2` có field `evidence`** | `DEFERRED` | D-P5-EVIDENCE (§11) giải quyết được trong V1. Chỉ mở V2 nếu người bác cách dùng refinement bundle | Người |
| D-4 | **Raw-frame / interpolated localization cho KIS/QA** | `DEFERRED` | `densify.expand_anchor` sinh `frame_override`; `Candidate.is_interpolated`. Hiện chỉ TRAKE dùng. Mở cho KIS/QA đổi ngữ nghĩa identity nộp bài | Người |
| D-5 | **Learned fusion** | `DEFERRED` | Plan REVIEWED C8 đã hoãn; không có GT để huấn luyện (§19) | Người, sau khi có GT |
| T7.5 | **Symbolic sequence verifier** | `DEFERRED` | `plan:symbolic` = **0/25** query current-year. Pattern của R3_OLD q30 | Xuất hiện ≥1 case, hoặc người yêu cầu |
| T7.3 | Negation verifier | `OPTIONAL` | 1/41 clue | — |
| T7.4 | Comparison verifier | `OPTIONAL` | 2/41 clue | — |
| D-6 | Gộp instance theo IoU (`iou_merge`), `margin` hình học | `NEEDS_MEASUREMENT` | mặc định cấu trúc = không gộp / so sánh chặt | Người, sau phép đo |

---

## 25. Non-goals

Kế hoạch này **không** làm những việc sau, và task nào lỡ chạm vào là sai phạm vi:

```text
- KHÔNG đổi hành vi Phase 2A/2B đã có Runtime GO
- KHÔNG sửa runtime.py, execution_budget.py, query_plan.py,
        english_authority.py, semantic_structurer.py, capability_intents.py
- KHÔNG sửa AicSearchV2Sidecar (extra="forbid", Literal[False])
- KHÔNG đổi DEFAULT_ARMS, corpus mặc định, RRF k=3, top=100,
        arm3 mean chunking, mapped-only density, production shot diversity
- KHÔNG đổi default experimental_search_v2 (vẫn false)
- KHÔNG mở interface version mới (V2) — mọi thứ nằm trong V1
- KHÔNG cài VLM / mô hình sinh làm nguồn chân lý
- KHÔNG learned fusion
- KHÔNG ASR
- KHÔNG symbolic solver
- KHÔNG tái lập trần latency/RSS
- KHÔNG tạo nhánh phase/máy; KHÔNG merge vào develop; KHÔNG force push
- KHÔNG ghi vào runs/d1/
- KHÔNG attribution AI/model ở bất cứ đâu
```

---

## 26. Định nghĩa hoàn tất Phase 3+

```text
PHASE3_PLUS_COMPLETE khi VÀ CHỈ KHI:

1. 53 task PLANNED đều DONE (T7.5 giữ DEFERRED, không tính)
2. Mọi gate G-PHASE3, G-PHASE4, G-PHASE5, G-VF, G-PHASE7,
   G-PHASE8A, G-PHASE8B, G-INTEGRATION = PASS, do NGƯỜI ký
3. Full AIC suite xanh; số test tăng giải thích được
4. X5 chạy hết 25 query, có report delta
5. experimental_search_v2=false cho output byte-identical với legacy
6. UNBOUNDED_PHASE_COUNT=0; mọi bound đã hiệu chỉnh hoặc dẫn xuất
7. INTERFACE_CONTRADICTION_COUNT=0; interface vẫn ở V1
8. Không authority artifact nào bị sửa (kiểm sha256 + git blob)
9. Không crash / OOM / hang / rò rỉ bộ nhớ trong X5
10. docs/Plans/Current/CURRENT_WORKING_STATE.md phản ánh đúng trạng thái cuối
```

**Hoàn tất kế hoạch ≠ bật production.** Bật `experimental_search_v2=true` làm mặc
định là một quyết định riêng của người, ngoài phạm vi tài liệu này.

---

## 27. Bảng tổng hợp task

| TASK_ID | PHASE | TITLE | OWNER | DEPENDS_ON | PRIORITY | SCOPE | BATCH | OUTPUT | TEST_GATE |
|---|---|---|---|---|---|---|---|---|---|
| T3.1 | 3 | Nối `build_retrieval_bundle_v1` vào seam sidecar | 32GB | — | CRITICAL | S | H0 | `RetrievalBundleV1` thật | G-3.1 |
| T3.2 | 3 | Module aggregation: nạp/validate/cổng status | 32GB | T3.1 | CRITICAL | S | H0 | `aggregation.py` | G-3.2 |
| T3.3 | 3 | Group `(video_id, clue_id)` giữ lineage | 32GB | T3.2 | CRITICAL | S | H0 | chỉ mục nhóm | G-3.3 |
| T3.4 | 3 | Chuẩn hoá điểm theo rank (RRF kernel) | 32GB | T3.3 | CRITICAL | S | H0 | điểm channel/clue | G-3.4 |
| T3.5 | 3 | Dựng `ClueContributionV1` | 32GB | T3.4 | CRITICAL | S | H0 | contributions | G-3.5 |
| T3.6 | 3 | Fusion video: 3 chiến lược có version | 32GB | T3.5 | CRITICAL | M | H0 | `VideoAggregateV1` | G-3.6 |
| T3.7 | 3 | Phát `AggregationBundleV1` có bound | 32GB | T3.6 | CRITICAL | S | H0 | ranh giới 3→4 | G-3.7 |
| T3.8 | 3 | Calibration `max_videos` + chiến lược | 32GB | T3.7 | HIGH_VALUE | M | H0 | báo cáo đo | G-3.8 |
| T3.9 | 3 | Integration test 25 query | 32GB | T3.7 | HIGH_VALUE | M | H0 | test suite | G-3.9 |
| T3.10 | 3 | Promotion gate Phase 3 | 32GB | T3.8, T3.9 | HIGH_VALUE | S | H0 | report Phase 3 | G-3.10 |
| X6 | X | Golden fixture cho làn 24 GB | 32GB | T3.7 | CRITICAL | S | H0 | fixture JSONL | G-X6 |
| TVF.1 | VF | Dựng `VerifierRequestV1` | 24GB | X6 | CRITICAL | M | H1 | `verifiers/framework.py` | G-VF.1 |
| TVF.2 | VF | Registry + dispatch theo intent | 24GB | TVF.1 | CRITICAL | S | H1 | registry | G-VF.2 |
| TVF.3 | VF | Truy cập evidence/frame có bound | 24GB | TVF.2 | CRITICAL | S | H1 | `VerifierContext` | G-VF.3 |
| TVF.4 | VF | Unsupported / failure / fallback | 24GB | TVF.3 | HIGH_VALUE | S | H1 | bảng verdict | G-VF.4 |
| TVF.5 | VF | Harness test dùng chung | 24GB | TVF.4 | HIGH_VALUE | S | H1 | contract suite | G-VF.5 |
| TVF.6 | VF | Thu thập `VerifierResultV1` | 24GB | TVF.5 | HIGH_VALUE | S | H1 | orchestrator | G-VF.6 |
| T7.0 | 7 | Detection index giữ instance + box | 24GB | TVF.3 | HIGH_VALUE | M | H1 | `detections.py` | G-7.0 |
| T4.1 | 4 | Nguyên thuỷ thứ tự thời gian | 32GB | T3.7 | HIGH_VALUE | S | H2 | `frame_time_key` | G-4.1 |
| T4.2 | 4 | Mô hình thứ tự clue từ Phase 1B | 32GB | T4.1 | CRITICAL | S | H2 | `OrderedClueModel` | G-4.2 |
| T4.3 | 4 | Sinh hypothesis có bound (beam) | 32GB | T4.2 | CRITICAL | M | H2 | hypothesis | G-4.3 |
| T4.4 | 4 | Chấm điểm mềm + missing/partial | 32GB | T4.3 | CRITICAL | M | H2 | score | G-4.4 |
| T4.5 | 4 | Sự kiện lặp + multi-shot | 32GB | T4.4 | HIGH_VALUE | S | H2 | ràng buộc frame | G-4.5 |
| T4.6 | 4 | Phát `TemporalBundleV1` | 32GB | T4.5 | CRITICAL | S | H2 | ranh giới 4→5 | G-4.6 |
| T4.7 | 4 | Calibration beam/frames/order_weight | 32GB | T4.6 | HIGH_VALUE | M | H2 | báo cáo đo | G-4.7 |
| T4.8 | 4 | Integration test Phase 4 | 32GB | T4.6 | HIGH_VALUE | S | H2 | test suite | G-4.8 |
| T4.9 | 4 | Promotion gate Phase 4 | 32GB | T4.7, T4.8 | HIGH_VALUE | S | H2 | report Phase 4 | G-4.9 |
| T5.1 | 5 | Chọn video/clue có bound | 32GB | T4.6 | CRITICAL | S | H2 | `RefinementTarget` | G-5.1 |
| T5.2 | 5 | Adapter over `search_within_video` | 32GB | T5.1 | CRITICAL | M | H2 | rows đã chấm | G-5.2 |
| T5.3 | 5 | Refinement `RetrievalBundleV1` | 32GB | T5.2 | CRITICAL | M | H2 | evidence mới | G-5.3 |
| T5.4 | 5 | Cắt/xếp hạng frame trong video | 32GB | T5.3 | HIGH_VALUE | S | H2 | bundle đã cắt | G-5.4 |
| T5.5 | 5 | Temporal rematch | 32GB | T5.4 | HIGH_VALUE | S | H2 | `TemporalBundleV1` #2 | G-5.5 |
| T5.6 | 5 | Phát `LocalizationBundleV1` | 32GB | T5.5 | CRITICAL | S | H2 | ranh giới 5→verifier | G-5.6 |
| T5.7 | 5 | Calibration `max_frames_per_clue` | 32GB | T5.6 | HIGH_VALUE | M | H2 | báo cáo đo | G-5.7 |
| T5.8 | 5 | Integration test Phase 5 | 32GB | T5.6 | HIGH_VALUE | M | H2 | test suite | G-5.8 |
| T5.9 | 5 | Promotion gate Phase 5 | 32GB | T5.7, T5.8 | HIGH_VALUE | S | H2 | report Phase 5 | G-5.9 |
| X1 | X | Fan-out localization → VerifierRequest | 24GB | T5.6, TVF.6 | HIGH_VALUE | S | H3 | requests có payload | G-X1 |
| T7.1 | 7 | COUNTING verifier | 24GB | X1, T7.0 | HIGH_VALUE | M | H3 | `count.py` | G-7.1 |
| T7.2 | 7 | RELATION verifier | 24GB | X1, T7.0 | HIGH_VALUE | M | H3 | `relation.py` | G-7.2 |
| T7.3 | 7 | NEGATION verifier | 24GB | X1, T7.0 | OPTIONAL | S | H3 | `negation.py` | G-7.3 |
| T7.4 | 7 | COMPARISON verifier | 24GB | X1, T7.0 | OPTIONAL | S | H3 | `comparison.py` | G-7.4 |
| T7.5 | 7 | SYMBOLIC_SEQUENCE verifier | 24GB | — | **DEFERRED** | L | — | — | — |
| X2 | X | `VerifierResultV1` → điểm cuối | 32GB | T7.1–T7.4 | HIGH_VALUE | M | H4 | điểm điều chỉnh | G-X2 |
| X3 | X | Chọn frame cuối + production order | 32GB | X2 | CRITICAL | M | H4 | 100 slot | G-X3 |
| X4 | X | Phơi Phase 3+ ra API | 32GB | X3 | HIGH_VALUE | M | H4 | `search_v2_phase3` | G-X4 |
| T8A.1 | 8A | Ràng buộc event ↔ clue ↔ frame | 24GB | TVF.6, T5.6 | HIGH_VALUE | S | H5 | ánh xạ event | G-8A.1 |
| T8A.2 | 8A | Verifier TRAKE trên `build_trake_answers` | 24GB | T8A.1 | HIGH_VALUE | M | H5 | `verifiers/trake.py` | G-8A.2 |
| T8A.3 | 8A | Event thiếu / bằng chứng một phần | 24GB | T8A.2 | HIGH_VALUE | S | H5 | abstain/partial | G-8A.3 |
| T8A.4 | 8A | Test TRAKE (q16) | 24GB | T8A.3 | HIGH_VALUE | S | H5 | test suite | G-8A.4 |
| T8B.1 | 8B | Ràng buộc query/video/frame/evidence QA | 24GB | TVF.6, T5.6 | HIGH_VALUE | S | H5 | request QA | G-8B.1 |
| T8B.2 | 8B | Trích đáp án từ OCR/visual evidence | 24GB | T8B.1 | HIGH_VALUE | M | H5 | `verifiers/qa.py` | G-8B.2 |
| T8B.3 | 8B | Chống state cũ, giữ đường người gõ | 24GB | T8B.2 | HIGH_VALUE | S | H5 | snapshot binding | G-8B.3 |
| T8B.4 | 8B | Test QA (q3/q9/q15/q17) | 24GB | T8B.3 | HIGH_VALUE | S | H5 | test suite | G-8B.4 |
| X5 | X | Harness replay end-to-end 25 query | 32GB | X4, T8A.4, T8B.4 | HIGH_VALUE | M | H6 | `aic_searchv2_replay.py` | G-X5 |

```text
TOTAL=54    32GB=33    24GB=21
PHASE3=10   PHASE4=9   PHASE5=9   PHASE6=0
VERIFIER_FRAMEWORK=6   PHASE7=6 (1 DEFERRED)
PHASE8A=4   PHASE8B=4  CROSS_LANE=6
```

---

## 28. Registry `NEW_FILE_PROPOSED`

Mọi đường dẫn dưới đây **chưa tồn tại** tại `START_HEAD`. Đây là danh sách đầy đủ
và là nơi duy nhất khai báo chúng — khi các mục §9–§17 nhắc lại một trong các
đường dẫn này (ví dụ ở `FILES_EXPECTED_TO_MODIFY` của task sau), hiểu là file đã
được task trước tạo ra, không phải file đang tồn tại hôm nay.

| Đường dẫn | Task tạo | Loại |
|---|---|---|
| `backend/aic/search_v2/aggregation.py` | T3.2 | module |
| `backend/aic/search_v2/temporal.py` | T4.1 | module |
| `backend/aic/search_v2/localization.py` | T5.1 | module |
| `backend/aic/search_v2/verifiers/__init__.py` | TVF.1 | package |
| `backend/aic/search_v2/verifiers/framework.py` | TVF.1 | module |
| `backend/aic/search_v2/verifiers/count.py` | T7.1 | module |
| `backend/aic/search_v2/verifiers/relation.py` | T7.2 | module |
| `backend/aic/search_v2/verifiers/negation.py` | T7.3 | module |
| `backend/aic/search_v2/verifiers/comparison.py` | T7.4 | module |
| `backend/aic/search_v2/verifiers/trake.py` | T8A.1 | module |
| `backend/aic/search_v2/verifiers/qa.py` | T8B.1 | module |
| `backend/aic/detections.py` | T7.0 | module |
| `scripts/aic_searchv2_calibrate.py` | T3.8 | script |
| `scripts/aic_build_detections.py` | T7.0 | script |
| `scripts/aic_searchv2_replay.py` | X5 | script |
| `tests/test_aic_search_v2_aggregation.py` | T3.2 | test |
| `tests/test_aic_search_v2_temporal.py` | T4.1 | test |
| `tests/test_aic_search_v2_localization.py` | T5.1 | test |
| `tests/test_aic_search_v2_verifiers.py` | TVF.1 | test |
| `tests/test_aic_search_v2_verifier_count.py` | T7.1 | test |
| `tests/test_aic_search_v2_verifier_relation.py` | T7.2 | test |
| `tests/test_aic_search_v2_verifier_negation.py` | T7.3 | test |
| `tests/test_aic_search_v2_verifier_comparison.py` | T7.4 | test |
| `tests/test_aic_search_v2_verifier_trake.py` | T8A.2 | test |
| `tests/test_aic_search_v2_verifier_qa.py` | T8B.2 | test |
| `tests/test_aic_detections.py` | T7.0 | test |
| `tests/fixtures/aic_search_v2_phase3plus_bundles_v1.jsonl` | X6 | fixture |
| `docs/Reports/Phase3/` | T3.8 | thư mục report |
| `docs/Reports/Phase4/` | T4.7 | thư mục report |
| `docs/Reports/Phase5/` | T5.7 | thư mục report |
| `runs/phase3_calib/` | T3.8 | artifact (không commit) |
| `runs/phase3plus_replay/` | X5 | artifact (không commit) |

Hai artifact `runs/**` **không** được commit trừ khi người yêu cầu, và tuyệt đối
không được ghi vào `runs/d1/`.

---

## 29. Task đầu tiên

```text
FIRST_IMPLEMENTATION_OWNER=32GB
FIRST_IMPLEMENTATION_TASK_ID=T3.1
FIRST_IMPLEMENTATION_TASK_TITLE=Nối build_retrieval_bundle_v1 vào seam sidecar
```

**WHY_THIS_IS_FIRST** — Phase 2B.5 đã dựng adapter nhưng
[báo cáo triển khai §13](../../Reports/Phase2/Implement/AIC_SearchV2_Phase2B5_Interface_Lock_Implementation_2026-08-28.md)
xác nhận: *"Adapter chưa được nối vào đường production nào"*. `search_v2_sidecar`
gọi `.to_record()` rồi bỏ object đi, nên **không tồn tại** một
`RetrievalBundleV1` thật ở bất cứ đâu ngoài test. Mọi task Phase 3+ khác đều nhận
bundle làm input. T3.1 là node duy nhất không có phụ thuộc, nằm trên **cả hai**
critical path (CP-A và CP-B), và có phạm vi nhỏ nhất trong nhóm CRITICAL.

Nó cũng an toàn nhất để làm đầu tiên: hoàn toàn additive, không đổi dict trả về,
không đổi số lần gọi retrieval, không đổi thứ tự kết quả — nên nếu sai, hậu quả
bị chặn ngay tại gate G-3.1.

```text
REQUIRED_BASE_SHA=<commit của tài liệu này trên phase2-plus>
```

Chi tiết đầy đủ: §9, mục **T3.1**. Không đọc lại tài liệu Phase 0/1/2 lịch sử
trước khi bắt đầu.

