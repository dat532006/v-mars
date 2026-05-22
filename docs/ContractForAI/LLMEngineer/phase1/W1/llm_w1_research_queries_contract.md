# Contract For AI — LLM Engineer W1: Research Queries

> Role: LLM/Agent Engineer  
> Phase: 1 — Foundation  
> Week: W1 — 19/05/2026 → 25/05/2026  
> Branch bắt buộc: `feature/W1-llm-research-queries`  
> Commit format: `feat(llm): <mô tả tiếng Việt>`  
> Trạng thái: **IMPLEMENTED WITH REQUIRED FIXES**  
> Nguyên tắc: W1 là nghiên cứu, chưa code production M08/M13.

---

## 0. Tài liệu đã nạp ngữ cảnh

Đã đọc theo thứ tự yêu cầu trước khi lập contract:

1. `docs/VibeCode.md`
2. `docs/Guideline.md`
3. `docs/Modules/ModuleOverview.md`
4. `docs/Conventions/Rule.md`
5. `docs/Conventions/CodingStandard.md`
6. `docs/Architecture/architecture_overview.md`
7. `docs/TaskBrief/LLMEngineer/phase1/w1.md`
8. `docs/TaskBrief/Leader/phase1/w1.md`
9. `docs/TaskBrief/RetrievalEngineer/phase1/w1.md`
10. `docs/TaskBrief/MultimediaEngineer/phase1/w1.md`
11. `docs/Evaluation/evaluation_protocol.md`
12. `docs/Data/query_batch_workflow.md`
13. `docs/Competition/codabench_submission_guide.md`
14. `docs/Competition/competition_strategy.md`
15. `docs/Modules/2.OnlineLayer/M08_QueryUnderstanding.md`
16. `docs/Modules/2.OnlineLayer/M13_AgentMode.md`
17. `docs/RoadMap/phase1_foundation/W1_CoreRetrieval.md`

---

## 1. Planning — Micro-task theo ngày

### 19/05 — Task 1.8A: Nghiên cứu Query Patterns VBS/LSC/AIC

**Mục tiêu:** Xây taxonomy query cho V-MARS dựa trên VBS/LSC/AIC và mapping sang tín hiệu search.

**Micro-task:**

- Đọc nhanh nguồn VBS/LSC/AIC để rút ra nhóm query thường gặp: visual scene/action, object/count/color, OCR, ASR, temporal, Q&A, mixed, unknown.
- Chuẩn hóa bảng mapping: `query_type` → `expected_signals` → `answer_mode` → chiến thuật search.
- Ghi note nghiên cứu vào `docs/notes/query_patterns_research.md` hoặc tóm tắt trực tiếp vào PR nếu chưa tạo note riêng.

**Dependencies:** Không có dependency kỹ thuật bắt buộc; có thể tham khảo video mẫu nếu Multimedia đã cung cấp sớm.

**Rủi ro:** Query pattern từ 2025 chỉ là tham khảo, không được hard-code giả định cho 2026; nguồn AIC/VBS/LSC có thể không đồng nhất format.

**Output cụ thể:** Draft taxonomy query + mapping tín hiệu search dùng để sinh 50+ seed queries.

---

### 20/05 — Task 1.8B: Thu thập 50+ query mẫu tiếng Việt

**Mục tiêu:** Tạo seed query set cho W1 theo schema evaluation protocol.

**Micro-task:**

- Tạo tối thiểu 50 dòng JSONL tại `data/eval/queries.jsonl`.
- Phân bổ tối thiểu:
  - 15 visual/KIS scene-action.
  - 10 OCR text-in-frame.
  - 5 ASR speech-content.
  - 10 object/count/color.
  - 5 Q&A.
  - 5 temporal/mixed.
- Mỗi dòng có đủ field: `id`, `query_vi`, `query_en`, `type`, `expected_signals`, `difficulty`, `answer_mode`, `ground_truth`, `ground_truth_status`, `notes`.
- Với query chưa annotate, đặt `ground_truth=[]` và `ground_truth_status="pending_annotation"`.

**Dependencies:** Cần tham khảo nội dung video mẫu từ Multimedia Engineer để query sát dữ liệu hơn. Nếu chưa có video, tạo seed query tổng quát và ghi rõ trong `notes` là chờ sample frames.

**Rủi ro:** Query thiếu đa dạng, lệch quá nhiều về visual, hoặc không khớp dữ liệu sample nên khó annotate W2.

**Output cụ thể:** `data/eval/queries.jsonl` có 50+ query seed hợp lệ JSONL.

---

### 21/05–22/05 — Task 1.8C: Prompt Engineering cho Query Decomposition

**Mục tiêu:** Thiết kế prompt v1/v2 để parse query tiếng Việt thành JSON cấu trúc cho M08 sau này, nhưng chưa viết code production.

**Micro-task:**

- Viết prompt template cho parser, yêu cầu model chỉ trả valid JSON.
- Schema parse gồm: `main_description_en`, `objects`, `object_counts`, `attributes`, `scene`, `action`, `ocr_keywords`, `asr_keywords`, `query_type`, `answer_mode`, `query_variants_en`, `search_strategy`.
- Test thủ công 20 query bằng Gemini Flash API hoặc Qwen local.
- Chấm nhanh các tiêu chí: JSON parse được, query type đúng, object/attribute đúng, OCR/ASR keyword đúng, answer mode đúng.
- Ghi log kết quả prompt v1/v2 và edge cases vào `docs/notes/prompt_engineering_log.md` hoặc tóm tắt PR.

**Dependencies:** Cần 20 query đầu từ Task 1.8B. Có thể cần Search API từ Retrieval/Leader vào 23/05 để thử effectiveness, nhưng phần prompt parse không phụ thuộc API.

**Rủi ro:** LLM trả JSON lỗi, hallucinate field, dịch sai ngữ cảnh, hoặc phân loại nhầm `qa/temporal/mixed`.

**Output cụ thể:** Prompt template v1/v2 + log test 20 queries + danh sách lỗi parse cần xử lý ở W3.

---

### 23/05 — Task 1.8D: Nghiên cứu Translation VI↔EN

**Mục tiêu:** Chọn hướng dịch VI→EN phục vụ CLIP search và fallback khi API lỗi.

**Micro-task:**

- So sánh Gemini Flash API, Qwen local, dictionary/rule-based fallback, LLM-in-prompt.
- Test 20 câu VI→EN từ query set.
- Ghi nhận lỗi dịch thường gặp: tên riêng Việt Nam, chữ trên biển hiệu, từ đồng âm, query thiếu chủ ngữ, màu sắc/vị trí.
- Đề xuất primary/fallback cho W2-W3.

**Dependencies:** Cần 20 query mẫu đã có từ Task 1.8B.

**Rủi ro:** API rate limit, dịch literal làm giảm CLIP recall, không giữ keyword OCR tiếng Việt.

**Output cụ thể:** Note đề xuất translation strategy + bảng lỗi dịch cần tránh.

---

### 23/05 — Task 1.8D2: Public/Private Score & Q&A Caveat Research

**Mục tiêu:** Ghi nhận caveat từ Codabench/reference 2025 và thiết kế field log tránh overfit leaderboard.

**Micro-task:**

- Tóm tắt rule: public score có thể chỉ dựa trên partial ground truth; private score mới là final nếu nền tảng hỗ trợ.
- Ghi caveat: Q&A có thể không hiện điểm live, không kết luận sai chỉ vì public score không đổi.
- Đề xuất field: `score_visibility`, `answer_mode`, `evidence_required`, `public_score`, `private_score`, `validator_status`.

**Dependencies:** Cần bám `docs/Evaluation/evaluation_protocol.md` và `docs/Competition/codabench_submission_guide.md`.

**Rủi ro:** Hard-code Codabench 2025 vào V-MARS 2026; overfit public leaderboard.

**Output cụ thể:** Note ngắn trong research log/PR và field proposal cho future submission/query log.

---

### 24/05–25/05 — Task 1.8E: Hỗ trợ team + Chuẩn bị W2-W3

**Mục tiêu:** Dùng query set để review retrieval baseline và chuẩn bị kiến trúc M08.

**Micro-task:**

- Review kết quả top 10/top 20 của Retrieval Engineer trên một số query seed.
- Ghi nhận weakness của CLIP: OCR text, ASR speech, object count, màu sắc, quan hệ không gian, temporal anchor.
- Chuẩn bị architecture sketch cho query parser service W3: input query + filters → QueryPlan JSON → M09 hybrid retrieval.
- Phối hợp Leader annotate ít nhất 20 query đầu khi sample frames đã có.

**Dependencies:** Cần Search API/FAISS baseline từ Retrieval + Leader; cần frames/video metadata từ Multimedia.

**Rủi ro:** Search API chưa sẵn vào 23/05; chưa có đủ frames để annotate; LLM scope bị trộn sang code production quá sớm.

**Output cụ thể:** CLIP weakness notes + W2/W3 preparation notes + danh sách query ưu tiên annotate.

---

## 2. Checklist Plan — File nào tạo/sửa

### File dự kiến tạo mới `[NEW]`

- `[NEW] docs/ContractForAI/LLMEngineer/phase1/W1/llm_w1_research_queries_contract.md` — contract hiện tại.
- `[NEW] data/eval/queries.jsonl` — 50+ seed queries theo schema evaluation protocol.
- `[NEW] docs/notes/query_patterns_research.md` — note nghiên cứu VBS/LSC/AIC query patterns, nếu team đồng ý lưu note nội bộ.
- `[NEW] docs/notes/prompt_engineering_log.md` — log test prompt v1/v2, nếu team đồng ý lưu note nội bộ.
- `[NEW] docs/notes/translation_strategy_w1.md` — note translation VI↔EN và fallback, nếu team muốn tách riêng.

### File dự kiến chỉnh sửa `[MODIFY]`

- `[MODIFY] docs/Evaluation/experiment_log.md` — chỉ thêm log nếu trong W1 có test retrieval/prompt ảnh hưởng benchmark hoặc review baseline.
- `[MODIFY] README.md` hoặc PR description — chỉ tóm tắt output W1 nếu Leader yêu cầu; không bắt buộc.

### File không được đụng trong W1

- Không tạo/sửa production code cho `backend/search/query_parser.py` trong W1 nếu chưa có Approve riêng cho W3/M08.
- Không sửa/xóa `data/raw/`, embeddings, indexes, OCR/ASR outputs.
- Không tự thêm package/model ngoài approved stack.

---

## 3. Risk Assessment

| Rủi ro | Mức ảnh hưởng | Khả năng | Biện pháp kiểm soát |
|---|---:|---:|---|
| Gemini Flash API rate limit hoặc mất internet | Trung bình | Trung bình | Batch nhỏ, cache kết quả test thủ công, fallback Qwen2.5 7B local; model khác phải xin Leader approve. |
| JSON parse sai từ LLM | Cao | Trung bình | Prompt bắt buộc “Only output valid JSON”, test bằng validator JSON thủ công, ghi lỗi vào prompt log. |
| Query thiếu đa dạng | Cao | Trung bình | Theo quota evaluation protocol: visual/OCR/ASR/object/mixed; thêm `qa`, `temporal`, `unknown` theo task brief. |
| Query không khớp video sample | Trung bình | Trung bình | Nếu chưa có sample, mark `pending_annotation`; sau khi Multimedia có video/frame thì Leader + LLM annotate 20 query đầu. |
| Dịch VI→EN làm mất keyword OCR tiếng Việt | Cao | Trung bình | Giữ `query_vi`, `query_en` riêng; OCR keywords giữ nguyên tiếng Việt/chữ trên biển hiệu. |
| Hard-code format Codabench 2025 | Trung bình | Thấp | Chỉ ghi là `codabench_2025_reference`; core workflow độc lập adapter. |
| Lỡ chuyển sang code production M08 quá sớm | Cao | Thấp | Contract này giới hạn W1 ở research/query/prompt prototype; không implement backend parser. |
| File vượt 200 dòng/lần chỉnh | Trung bình | Thấp | Chia note/log thành file riêng; mỗi lần chỉnh giữ ≤200 dòng theo VibeCode. |

---

## 4. Mô phỏng schema JSONL cho `data/eval/queries.jsonl`

### 4.1. Schema seed query bắt buộc

```json
{
  "id": "q001",
  "query_vi": "người đi xe máy trên đường phố đông xe",
  "query_en": "a person riding a motorbike on a busy street",
  "type": "visual",
  "expected_signals": ["openclip", "siglip"],
  "difficulty": "easy",
  "answer_mode": "frame",
  "ground_truth": [],
  "ground_truth_status": "pending_annotation",
  "notes": "Seed query; annotate after sample_v001 frames exist."
}
```

### 4.2. Schema query đã verified sau annotation

```json
{
  "id": "q001",
  "query_vi": "người đi xe máy trên đường phố",
  "query_en": "a person riding a motorbike on a street",
  "type": "visual",
  "expected_signals": ["openclip"],
  "difficulty": "easy",
  "answer_mode": "frame",
  "ground_truth": [
    {
      "frame_id": "video_001_f0032",
      "video_id": "video_001",
      "timestamp": 32.0
    }
  ],
  "ground_truth_status": "verified",
  "notes": "Reviewed by Leader + LLM."
}
```

### 4.3. Schema query temporal/segment

```json
{
  "id": "q046",
  "query_vi": "đoạn sau khi phóng viên nói về trường đại học",
  "query_en": "the segment after the reporter talks about the university",
  "type": "temporal",
  "expected_signals": ["asr", "temporal_expand"],
  "difficulty": "hard",
  "answer_mode": "segment",
  "ground_truth": [],
  "ground_truth_status": "pending_annotation",
  "notes": "Needs start_time and end_time after ASR/frame metadata is available."
}
```

---

## 5. Mô phỏng prompt decomposition output

```json
{
  "main_description_en": "a woman standing in front of a government office sign",
  "objects": ["person", "sign"],
  "object_counts": {"person": 1},
  "attributes": {"gender_hint": "woman"},
  "scene": "outdoor government office",
  "action": "standing",
  "ocr_keywords": ["UBND"],
  "asr_keywords": [],
  "query_type": "mixed",
  "answer_mode": "frame",
  "query_variants_en": [
    "woman standing in front of UBND sign",
    "person near Vietnamese government office sign"
  ],
  "search_strategy": {
    "boost_visual": 1.0,
    "boost_ocr": 2.5,
    "boost_asr": 0.0,
    "boost_object": 1.2,
    "use_vlm_rerank": true
  }
}
```

---

## 6. Dependencies

### Chờ từ Multimedia Engineer

- `data/raw/sample_v001/` gồm 10–20 video mẫu đa dạng: tin tức, giao thông, sự kiện, phong cảnh/du lịch.
- `data/manifests/sample_manifest.csv` có `release_id`, `video_id`, `filename`, `source_url`, `license`, `duration`, `description`, `has_audio`.
- `data/frames/`, `data/thumbnails/`, `data/audio/`, `data/metadata/` sau keyframe extraction.
- Metadata frame có `frame_id`, `video_id`, `timestamp`, `frame_path`, `thumbnail_path` để annotate ground truth.

### Chờ từ Retrieval Engineer

- `data/embeddings/openclip/` và FAISS index baseline.
- `backend/search/vector_search.py` hoặc service tương đương có `search_by_text(query, top_k, video_ids=None)`.
- Search API hoạt động để review top 10/top 20 với query seed.
- Kết quả baseline trên các query visual để LLM ghi nhận CLIP weakness.

### Chờ từ Leader

- Review/approve contract trước khi tạo query/data/note.
- Phối hợp annotate tối thiểu 20 query đầu sau khi sample frames có sẵn.
- Confirm nếu muốn lưu note research thành file riêng trong `docs/notes/` hay chỉ ghi vào PR.
- Approve riêng nếu muốn dùng model/API khác ngoài Gemini Flash API hoặc Qwen local.

---

## 7. Acceptance Criteria sau khi được Approve và hoàn thành W1

- Có 50+ seed queries trong `data/eval/queries.jsonl` đúng schema, parse được từng dòng JSONL.
- Query set có đủ diversity theo quota visual/OCR/ASR/object/Q&A/temporal/mixed.
- Tất cả query chưa annotate có `ground_truth_status="pending_annotation"`.
- Prompt decomposition có template rõ, output JSON ổn định trên 20 query test.
- Có ghi nhận translation strategy VI↔EN và caveat public/private score + Q&A live-score.
- Không có code production M08/M13 được tạo trước khi có approve riêng.

---

## 8. STOP CONDITION

Sau khi tạo contract này, AI Agent phải **dừng lại** và chờ user phản hồi `Approve`, `Bắt đầu sinh code`, hoặc chỉ dẫn tương đương trước khi tạo/sửa các file tiếp theo như `queries.jsonl` hay notes.


---

## 9. Implementation / Review Status

- Contract ban đầu: WAITING FOR APPROVAL.
- Implementation đã được merge qua PR #15 vào `develop`.
- Review ngày 2026-05-22 phát hiện các gap còn lại:
  - Thiếu `qa` và `temporal` query type.
  - Thiếu prompt template/test log.
  - Thiếu translation/public-private/Q&A caveat artifact.
- Trạng thái hiện tại: IMPLEMENTED WITH REQUIRED FIXES.
- Fix artifact đi kèm:
  - `data/eval/queries.jsonl` append `q051`–`q060` cho `qa` và `temporal`.
  - `query_decomposition_prompt_v1.md`.
  - `prompt_engineering_log.md`.
  - `translation_score_caveat_notes.md`.
