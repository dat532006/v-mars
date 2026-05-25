# CONTRACT REVIEW - W2 TaskBrief Cross-Role Risk Cleanup

> **Role owner:** Leader / System Architect
> **Tuần:** W2 - Phase 1
> **Phạm vi:** TaskBrief W2, API contract, architecture/rule stack, evaluation ground truth
> **Ngày tạo:** 2026-05-25
> **Trạng thái:** GROUP A/C/D/E APPROVED + DOCS PATCHED + REAL ANNOTATION PACKAGE DONE - GROUP B PENDING
> **Loại contract:** Review/pre-code contract để ghi lỗi taskbrief và hướng xử lý trước khi team code W2

---

## 1. Mục Tiêu Contract

Contract này ghi lại các lỗi/rủi ro đã đối chiếu trong bộ W2 brief, giải thích vì sao sai, mức ảnh hưởng, và hướng xử lý chi tiết.

Không sửa source code trong contract này. Sau khi được approve, các thay đổi nên tách thành nhóm docs/data nhỏ, ưu tiên sửa contract/brief trước khi cho từng role code.

---

## 2. Tài Liệu Đã Đối Chiếu

- `docs/VibeCode.md`
- `docs/TaskBrief/Leader/phase1/w2.md`
- `docs/TaskBrief/MultimediaEngineer/phase1/w2.md`
- `docs/TaskBrief/RetrievalEngineer/phase1/w2.md`
- `docs/TaskBrief/LLMEngineer/phase1/w2.md`
- `docs/TaskBrief/UIEngineer/phase1/w2.md`
- `docs/TaskBrief/phase1_w2_dependency_map.md`
- `docs/RoadMap/phase1_foundation/W2_OCR.md`
- `docs/Architecture/api_contract.md`
- `docs/Architecture/architecture_overview.md`
- `docs/Conventions/Rule.md`
- `docs/Evaluation/evaluation_protocol.md`
- `docs/Evaluation/experiment_log.md`
- `data/eval/queries.jsonl`

---

## 3. Tổng Kết Ưu Tiên

| ID | Vấn đề | Mức độ | Ảnh hưởng tổng |
|---|---|---:|---|
| TB-01 | OCR sample early handoff chưa thành hard gate | P0 | Rất lớn |
| TB-02 | Ground truth W2 ban đầu 0 verified / 60 pending; sau Group A annotation package đã có 28 verified / 32 pending | P0 | Rất lớn |
| TB-03 | LLM provider/API approval mơ hồ, OpenAI nằm trong brief | P1 | Lớn |
| TB-04 | Hybrid ablation có nhắc nhưng chưa có numeric gate | P1 | Lớn |
| TB-05 | UI có mock mitigation nhưng chưa có task mock-first | P1 | Lớn vừa |
| TB-06 | Vietnamese diacritics/normalization test quá mỏng | P1 | Lớn vừa |
| TB-07 | API contract example còn dùng `batch_1_l21_l30` làm mẫu chính | P2 | Vừa |
| TB-08 | UI compact competition console thiếu wireframe | P2 | Vừa |
| TB-09 | Leader benchmark wording cho phép skip metric lặp lại nợ W1 | P1 | Lớn |

---

## 4. Findings Chi Tiết

### TB-01 - P0 - OCR sample early handoff chưa thành hard gate

**Status sau patch:** Resolved by Group A patch on 2026-05-25. Finding dưới đây giữ lại làm audit trail.

**Evidence**

- `docs/TaskBrief/MultimediaEngineer/phase1/w2.md` có mitigation "chạy sample nhỏ trước full batch" và DoD "chạy được trên ít nhất sample nhỏ".
- `docs/TaskBrief/phase1_w2_dependency_map.md` nói Multimedia tạo OCR sample trước full batch để Retrieval/UI không phải chờ.
- Tuy nhiên brief Multimedia không có task riêng cho mốc 24h, không có size 100 frame, không có output path/version, không có ready signal rõ.

**Vì sao sai**

Đây là dependency mở đầu cho Retrieval text index, Leader API frame detail, UI OCR snippet/detail, và benchmark W2. Nếu chỉ ghi như risk mitigation thì Multimedia có thể ưu tiên full pipeline trước, dẫn đến cả team chờ data.

**Ảnh hưởng**

Rất lớn. Critical path W2 có thể bị tuần tự hóa: OCR full run -> text index -> OCR search -> hybrid/API -> UI/benchmark. Chỉ cần PaddleOCR/VietOCR cài chậm 1 ngày là W2 mất buffer.

**Hướng xử lý**

- Sửa `docs/TaskBrief/MultimediaEngineer/phase1/w2.md`:
  - Thêm `Task 2.1A.0: OCR sample handoff trong 24h đầu`.
  - Output bắt buộc: `data/ocr/sample_v001_ocr_sample.json` hoặc thư mục `data/ocr/sample_v001/`.
  - Size target: 100 frame hoặc tất cả frame nếu sample hiện có <100.
  - Mỗi record cần có `frame_id`, `video_id`, `timestamp`, `text_raw`, `text_normalized`, `text_unaccent`, `bbox`, `confidence`, `engine`.
  - Thêm ready signal: Retrieval/UI/Leader có thể dùng sample này để dev song song, không chờ full batch.
- Sửa `docs/TaskBrief/phase1_w2_dependency_map.md`:
  - Gắn deadline T1/T2 cho OCR sample.
  - Gắn owner Multimedia và consumers Retrieval/Leader/UI.
- DoD sau fix:
  - Có OCR sample import được vào SQLite FTS.
  - Có manifest sample nhỏ ghi model, frame count, errors.

---

### TB-02 - P0 - Ground truth W2 ban đầu 0 verified / 60 pending

**Status sau patch:** Resolved for Group A annotation package on 2026-05-25. `data/eval/queries.jsonl` hiện có 28 `verified` / 32 `pending_annotation`; `data/eval/ground_truth_w2_verified.jsonl` có 28 dòng bridge. Benchmark runtime vẫn chờ Group B.

**Evidence**

- Snapshot ban đầu khi tạo finding: `data/eval/queries.jsonl` có 60 dòng, 60 `ground_truth_status="pending_annotation"`, 0 `verified`.
- Snapshot sau Group A annotation package: `data/eval/queries.jsonl` có 60 dòng, 28 `ground_truth_status="verified"`, 32 `pending_annotation`.
- Bridge benchmark đã có: `data/eval/ground_truth_w2_verified.jsonl` với 28 dòng `query_id -> relevant_frames`.
- `docs/Evaluation/evaluation_protocol.md` quy định query `pending_annotation` không được tính vào p@5/p@10/MRR.
- Cùng file quy định W2 target: ít nhất 20 query đã annotate ground truth.
- `docs/TaskBrief/Leader/phase1/w2.md` vẫn cho phép "skip metric chính thức và ghi limitation" nếu ground truth chưa đủ.

**Vì sao sai**

W2 là tuần thêm OCR/hybrid. Nếu không có ground truth verified, team không đo được OCR/hybrid có cải thiện thật hay chỉ tạo cảm giác tốt hơn. Việc tiếp tục skip metric kéo dài nợ W1 sang W2.

**Ảnh hưởng**

Rất lớn. W3 thêm ASR/Object/Fusion sẽ không có baseline để so sánh. Fusion weights, RRF, query expansion sẽ bị tune bằng cảm tính.

**Hướng xử lý**

- Thêm task trong `docs/TaskBrief/Leader/phase1/w2.md`:
  - `Task 2.4B.5: Annotate ground truth verified cho 20-30 query trước cuối T2`.
  - Owner: Leader + LLM, Multimedia hỗ trợ frame sample.
  - Output: update `data/eval/queries.jsonl` với `ground_truth_status="verified"` cho ít nhất 20 query.
- Phạm vi annotation ưu tiên:
  - 10 query visual/object để baseline OpenCLIP.
  - 10 query OCR/mixed để đo tác dụng OCR.
  - Nếu có thời gian: thêm 10 query khó/mixed để benchmark W3.
- Format mỗi query verified:
  - `ground_truth`: có `video_id`, `frame_id`, `timestamp`.
  - Query segment thêm `start_time`, `end_time`.
  - Query Q&A thêm `answer_text` và `evidence_frame_id` nếu có.
- DoD sau fix:
  - Benchmark W2 không được ghi p@k nếu verified <20.
  - Nếu verified <20, Leader phải ghi blocker riêng, không gắn label "benchmark pass".

---

### TB-03 - P1 - LLM provider/API approval mơ hồ, OpenAI nằm trong brief

**Status sau patch:** Pending approval. Group B chưa được approve nên wording LLM provider chưa sửa.

**Evidence**

- `docs/TaskBrief/LLMEngineer/phase1/w2.md` ghi Primary: Gemini API hoặc ChatGPT/OpenAI API nếu runtime được approve/có key.
- `docs/Conventions/Rule.md` approved LLM stack chỉ ghi Qwen2.5 7B / Gemini Flash API.
- `docs/Architecture/architecture_overview.md` chỉ cho API/model khác nếu đã approve riêng.
- LLM brief cũng ghi không yêu cầu local Qwen trong W2 nếu chưa có approve riêng.

**Vì sao sai**

Brief đang mở provider ngoài approved stack ngay trong task chính. Nếu Gemini key chưa có và Qwen local không bắt buộc, LLM có thể chỉ còn dictionary fallback; fallback này không đủ cho query ngữ cảnh dài. Nếu dùng OpenAI thật mà không approve, sẽ tạo dependency khó gỡ và lệch discipline stack.

**Ảnh hưởng**

Lớn. Retrieval phụ thuộc `query_en`/`query_variants_en`; query translation kém hoặc provider lệch sẽ làm vector search sai và benchmark OCR/hybrid nhiễu.

**Hướng xử lý**

- Sửa `docs/TaskBrief/LLMEngineer/phase1/w2.md`:
  - Primary: `Gemini Flash API` nếu Leader đã approve và có key.
  - Offline fallback: dictionary/rule-based; Qwen local chỉ dùng nếu có approve riêng.
  - Provider khác, gồm OpenAI/ChatGPT API, phải có approve riêng trước khi test/code.
  - Bỏ wording "Gemini/OpenAI" khỏi mục tiêu/dependency mặc định.
- Thêm Leader decision gate:
  - Trong 48h đầu W2, Leader phải ghi rõ: Gemini key có/chưa có; ai chịu trách nhiệm xin key; fallback mode nếu không có key.
- DoD sau fix:
  - Translation log phải có `method`: `gemini_api`, `dictionary_fallback`, `qwen_local_approved`, hoặc `blocked`.
  - Nếu chỉ dictionary fallback, contract ghi `translation degraded mode`, không claim full translation pass.

---

### TB-04 - P1 - Hybrid ablation có nhắc nhưng chưa có numeric gate

**Status sau patch:** Resolved by Group C patch on 2026-05-25. Finding dưới đây giữ lại làm audit trail.

**Evidence**

- `docs/TaskBrief/RetrievalEngineer/phase1/w2.md` có yêu cầu so sánh OpenCLIP-only vs OCR/hybrid trên top results bằng report.
- `docs/RoadMap/phase1_foundation/W2_OCR.md` ghi verify query kết hợp phải tốt hơn single channel.
- Retrieval DoD chỉ yêu cầu benchmark/verification notes gửi Leader, chưa có ngưỡng p@k/MRR hoặc "không tệ hơn baseline".

**Vì sao sai**

Nếu chỉ report top results hoặc smoke "không crash", team không có gate để biết RRF OCR có giúp hay làm giảm visual queries. W3 thêm ASR/Object sẽ không biết module nào contribute.

**Ảnh hưởng**

Lớn. Ảnh hưởng trực tiếp chất lượng retrieval và fusion tuning.

**Hướng xử lý**

- Sửa `docs/TaskBrief/RetrievalEngineer/phase1/w2.md`:
  - Đổi Task 2.3B thành `Ablation OpenCLIP-only vs OpenCLIP+OCR`.
  - Metric tối thiểu nếu có >=20 verified query: p@5, p@10, recall@20, MRR.
  - Gate tối thiểu W2: `hybrid p@10 >= vector_only p@10` trên set verified; nếu không đạt phải ghi regression và để OCR off by default.
  - Nếu verified query chưa đủ: report chỉ là qualitative/smoke, không claim hybrid improvement.
- Sửa Leader benchmark task:
  - Report tách `vector_only`, `ocr_only` nếu có, `hybrid`.
  - Ghi config RRF `k=60`, top_k, filters, models_used.
- DoD sau fix:
  - Có ablation CSV/JSON trong `data/eval/reports/`.
  - `docs/Evaluation/experiment_log.md` có dòng so sánh baseline/hybrid hoặc blocker rõ.

---

### TB-05 - P1 - UI có mock mitigation nhưng chưa có task mock-first

**Status sau patch:** Resolved by Group D patch on 2026-05-25. Finding dưới đây giữ lại làm audit trail.

**Evidence**

- `docs/TaskBrief/UIEngineer/phase1/w2.md` Task 2.5A/B/C phụ thuộc Leader/Retrieval API và OCR evidence shape.
- `docs/TaskBrief/UIEngineer/phase1/w2.md` có output "UI tiện thao tác hơn cho mock OCR".
- `docs/TaskBrief/phase1_w2_dependency_map.md` cho phép UI dùng optional OCR snippet/detail với mocked optional fields.
- Nhưng UI brief không có task riêng ngay đầu tuần để dựng fake OCR data theo `OcrMatch`.

**Vì sao sai**

UI có thể bị idle chờ API/OCR thật. Khi API sẵn sàng muộn, UI chỉ còn ít thời gian để tích hợp và visual QA.

**Ảnh hưởng**

Lớn vừa. Không làm fail backend, nhưng có thể làm W2 demo/MVP integration bị dồn vào cuối tuần.

**Hướng xử lý**

- Sửa `docs/TaskBrief/UIEngineer/phase1/w2.md`:
  - Thêm `Task 2.5.0: Mock-first OCR UI scaffold`.
  - Dùng fake response đúng type `OcrMatch` trong brief.
  - Build FilterPanel, OCR snippet, detail panel/empty state trước khi API thật sẵn sàng.
  - Khi API thật có, chỉ swap data source; không đổi UI contract.
- Thêm DoD:
  - UI render được `evidence.ocr_matches` mocked.
  - UI render được `/api/frame` mocked với `ocr: []` và với OCR list.
  - Layout không giật khi OCR absent/present.

---

### TB-06 - P1 - Vietnamese diacritics/normalization test quá mỏng

**Status sau patch:** Resolved by Group C patch on 2026-05-25. Finding dưới đây giữ lại làm audit trail.

**Evidence**

- `docs/TaskBrief/RetrievalEngineer/phase1/w2.md` chỉ pin tokenizer `unicode61 remove_diacritics 2`.
- Test hiện tại chỉ rõ `"UBND"` và `"uy ban"` nếu sample có chữ phù hợp.
- `docs/RoadMap/phase1_foundation/W2_OCR.md` có unaccent test `"uy ban nhan dan"` match `"ủy ban nhân dân"`, nhưng chưa phủ edge case Unicode/OCR sai dấu.

**Vì sao sai**

Tiếng Việt có vấn đề NFC/NFD, `d`/`đ`, dấu sai vị trí, viết hoa/thường, tên riêng preserve case. OCR có thể trả về sai dấu như `"Phưòng"`; FTS pass với UBND nhưng fail query thật.

**Ảnh hưởng**

Lớn vừa. Ảnh hưởng trực tiếp OCR search quality và user trust khi operator search tiếng Việt.

**Hướng xử lý**

- Sửa `docs/TaskBrief/RetrievalEngineer/phase1/w2.md`:
  - Thêm checklist test bắt buộc:
    - `"Phở"`, `"pho"`, `"PHO"` -> cùng frame nếu data có text tương ứng.
    - `"Phưòng"` và `"phường"` -> match qua `text_unaccent`/fuzzy.
    - `"Đà Nẵng"`, `"da nang"`, `"DA NANG"` -> match.
    - `"VinFast"` -> exact/preserve named entity, không lower-case mất display text.
  - Nếu sample không có các text này, tạo fixture OCR mini trong test DB, không cần phụ thuộc data thật.
- DoD sau fix:
  - Test FTS/unaccent có fixture deterministic.
  - UI vẫn hiển thị `text_raw`, search dùng `text_normalized/text_unaccent`.

---

### TB-07 - P2 - API contract example còn dùng `batch_1_l21_l30` làm mẫu chính

**Status sau patch:** Resolved by Group E patch on 2026-05-25. Finding dưới đây giữ lại làm audit trail.

**Evidence**

- `docs/Architecture/api_contract.md` dùng `scope_id: "batch_1_l21_l30"` trong ví dụ `/api/search`, query plan, submission, query-batch import/get.
- `docs/Conventions/Rule.md` cấm hard-code batch 2025 và yêu cầu mọi search/submit tôn trọng `scope_id` hoặc `video_ids`.
- API health ví dụ hiện có `dataset_release: "sample_v001"`.

**Vì sao sai**

Đây là lỗi docs/copy-paste risk. Developer có thể copy ví dụ vào test/source và hard-code batch cũ, trong khi dataset 2026 chưa công bố và W2 default nên là `all` hoặc sample release.

**Ảnh hưởng**

Vừa. Không phải runtime bug ngay lập tức, nhưng dễ lan thành test/data assumption sai.

**Hướng xử lý**

- Sửa `docs/Architecture/api_contract.md`:
  - Đổi ví dụ W2 manual search sang `scope_id: "all"` và `video_ids: []`, hoặc `scope_id: "sample_v001_demo"` nếu DB có scope này.
  - Giữ `batch_1_l21_l30` chỉ trong note "example historical/prequal scope, không được hard-code".
  - Query-batch example dùng `default_scope_id: "all"` hoặc `sample_v001_demo`.
- DoD sau fix:
  - Không còn ví dụ primary nào khuyến khích copy hard-code batch 2025.

---

### TB-08 - P2 - UI compact competition console thiếu wireframe

**Status sau patch:** Resolved by Group D patch on 2026-05-25. Finding dưới đây giữ lại làm audit trail.

**Evidence**

- `docs/TaskBrief/UIEngineer/phase1/w2.md` yêu cầu compact header/search area để ưu tiên results.
- Không có ASCII wireframe/reference cho competition console mode.
- W1 UI review đã ghi risk demo-style/hero-style, W2 muốn dịch sang operator console.

**Vì sao sai**

"Compact" là yêu cầu chủ quan. Nếu không có wireframe, UI Engineer có thể chỉ giảm padding nhẹ, hoặc tạo top bar quá dày, vẫn không đạt mục tiêu competition workflow.

**Ảnh hưởng**

Vừa. Không chặn OCR/API, nhưng ảnh hưởng workflow thi đấu và có thể phải refactor UI layout sau.

**Hướng xử lý**

- Sửa `docs/TaskBrief/UIEngineer/phase1/w2.md`:
  - Thêm ASCII wireframe `Competition console W2`.
  - Yêu cầu top search/filter area compact, result grid là vùng chính, query batch còn truy cập được.
  - Ghi rõ mobile/tablet không mất hoàn toàn query batch.
- DoD sau fix:
  - UI screenshot desktop/mobile bám wireframe.
  - Header/search không chiếm quá nhiều chiều cao viewport.

---

### TB-09 - P1 - Leader benchmark wording cho phép skip metric lặp lại nợ W1

**Status sau patch:** Resolved by Group A patch on 2026-05-25. Finding dưới đây giữ lại làm audit trail.

**Evidence**

- `docs/TaskBrief/Leader/phase1/w2.md` Task 2.4C ghi nếu ground truth chưa đủ thì skip metric chính thức và ghi limitation.
- `docs/Evaluation/experiment_log.md` W1 đã có kết luận chưa có p@k/MRR chính thức vì ground truth pending.
- `docs/Evaluation/evaluation_protocol.md` đã có W2 target ít nhất 20 verified query.

**Vì sao sai**

Skip metric là fallback đúng trong W1, nhưng nếu để tiếp thành W2 acceptance path thì team có thể lại không trả nợ annotation. W2 cần biến annotation thành deliverable, không chỉ ghi limitation.

**Ảnh hưởng**

Lớn. Làm W2 benchmark thành runtime smoke thay vì quality benchmark.

**Hướng xử lý**

- Sửa `docs/TaskBrief/Leader/phase1/w2.md`:
  - Tách `Benchmark smoke` và `Quality benchmark`.
  - `Benchmark smoke`: có thể chạy với pending annotation, chỉ log runtime/schema/channel warnings.
  - `Quality benchmark`: chỉ pass khi có >=20 verified query.
  - Thêm blocker nếu verified <20 vào cuối T2.
- Sửa `docs/TaskBrief/phase1_w2_dependency_map.md`:
  - Thêm merge gate: không claim `benchmark pass` nếu verified <20.

---

## 5. Plan Xử Lý Sau Approve

### Group A - Critical path và ground truth

**Files dự kiến**

- `[MODIFY] docs/TaskBrief/MultimediaEngineer/phase1/w2.md`
- `[MODIFY] docs/TaskBrief/Leader/phase1/w2.md`
- `[MODIFY] docs/TaskBrief/phase1_w2_dependency_map.md`
- `[MODIFY] data/eval/queries.jsonl` sau Group A annotation package
- `[MODIFY] docs/Evaluation/experiment_log.md` sau khi chạy/ghi benchmark

**Checklist**

- [x] Thêm OCR sample 100 frame / 24h vào Multimedia brief.
- [x] Thêm Task 2.4B.5 annotate 20-30 verified query vào Leader brief.
- [x] Tách smoke benchmark và quality benchmark trong Leader brief/RoadMap.
- [x] Cập nhật dependency map với ready signal rõ.
- [x] Update `data/eval/queries.jsonl`: 28 query verified / 32 pending, chỉ dùng frame/keyframe evidence thật.
- [x] Tạo `data/eval/ground_truth_w2_verified.jsonl`: 28 dòng bridge khớp số query verified.
- [x] Tạo `data/eval/annotation_notes_w2.md`: ghi nguồn evidence, query verified, query giữ pending và lý do.

### Group B - LLM provider discipline

**Files dự kiến**

- `[MODIFY] docs/TaskBrief/LLMEngineer/phase1/w2.md`
- `[OPTIONAL MODIFY] docs/Architecture/architecture_overview.md` nếu cần clarify approval wording

**Checklist**

- [ ] Bỏ OpenAI/ChatGPT khỏi provider mặc định.
- [ ] Ghi Gemini Flash API là primary nếu đã approve/có key.
- [ ] Provider khác cần approve riêng.
- [ ] Ghi degraded mode nếu chỉ dictionary fallback.

### Group C - Retrieval eval/test quality

**Files dự kiến**

- `[MODIFY] docs/TaskBrief/RetrievalEngineer/phase1/w2.md`
- `[MODIFY] docs/RoadMap/phase1_foundation/W2_OCR.md` nếu muốn sync roadmap gate
- `[OPTIONAL NEW/MODIFY] test fixture sau approve code/test contract riêng`

**Checklist**

- [x] Đổi Task 2.3B thành ablation có numeric gate.
- [x] Thêm diacritics/unaccent edge-case tests.
- [x] Nếu ground truth chưa đủ, cấm claim hybrid improvement.

### Group D - UI mock-first và wireframe

**Files dự kiến**

- `[MODIFY] docs/TaskBrief/UIEngineer/phase1/w2.md`
- `[MODIFY] docs/TaskBrief/phase1_w2_dependency_map.md`

**Checklist**

- [x] Thêm Task 2.5.0 mock-first OCR UI.
- [x] Thêm ASCII wireframe competition console.
- [x] Thêm DoD layout/visual QA theo wireframe sau implement.

### Group E - API contract example hygiene

**Files dự kiến**

- `[MODIFY] docs/Architecture/api_contract.md`

**Checklist**

- [x] Đổi primary examples từ `batch_1_l21_l30` sang `all`.
- [x] Giữ batch 2025 chỉ như note tham khảo, không làm default.

---

## 6. Risk Assessment Khi Sửa

| Rủi ro | Xử lý |
|---|---|
| Sửa quá nhiều brief làm scope W2 phình to | Chỉ thêm gate/ready signal, không thêm module mới |
| Ground truth annotation sai vì chưa có frame/OCR đủ | Bắt đầu bằng 20 query có evidence rõ; query khó giữ pending |
| OpenAI removal gây thiếu provider test | Ghi provider khác cần approve riêng, không cấm nếu Leader approve |
| OCR sample 100 frame không có đủ text | Cho phép "tất cả frame có text phát hiện được trong sample" và ghi blocker nếu <20 text frames |
| Numeric benchmark chưa chạy vì verified <20 | Tách smoke vs quality, không overclaim |

---

## 7. Fix Log Sau Approve Một Phần

| Ngày | Nhóm | Trạng thái | Ghi chú |
|---|---|---|---|
| 2026-05-25 | Group A - Critical path và ground truth | Docs patched + annotation package done | Đã thêm OCR sample 24h, Task 2.4B.5, smoke vs quality benchmark; `queries.jsonl` đã có 28 verified / 32 pending và bridge benchmark 28 dòng |
| 2026-05-25 | Group C - Retrieval eval/test quality | Docs patched | Đã thêm ablation gate, p@10 comparison, Vietnamese edge-case tests |
| 2026-05-25 | Group D - UI mock-first và wireframe | Docs patched | Đã thêm Task 2.5.0 và competition console wireframe |
| 2026-05-25 | Group E - API contract example hygiene | Docs patched | Đã chuyển primary examples sang `scope_id="all"` và giữ batch 2025 như note lịch sử |
| 2026-05-25 | Group B - LLM provider discipline | Pending approval | User chưa approve trong lượt này; không sửa LLM provider wording |

## 8. Stop Condition

Group A/C/D/E đã được approve và patch ở mức docs; Group A annotation package cũng đã xong ở mức data. Dừng trước các phần chưa được approve hoặc cần runtime evidence:

- Group B LLM provider discipline.
- Group B benchmark smoke/quality run và `docs/Evaluation/experiment_log.md`.
- Source code/test fixture implementation.

Lệnh approve gợi ý:

```text
Approve Group B - LLM provider discipline.
```
