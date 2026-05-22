# Contract Review Fix — LLM Engineer W1

> Role: LLM/Agent Engineer
> Phase: 1 — Foundation
> Week: W1 — 19/05/2026 → 25/05/2026
> Review target: `feature/W1-llm-query-research` đã merge vào `develop`
> Review date: 2026-05-22
> Trạng thái: **ACTION REQUIRED**

---

## 0. Phạm vi review

Review này đối chiếu code/artifact hiện tại với:

- `docs/VibeCode.md`
- `docs/TaskBrief/LLMEngineer/phase1/w1.md`
- `docs/ContractForAI/LLMEngineer/phase1/W1/llm_w1_research_queries_contract.md`
- `docs/Evaluation/evaluation_protocol.md`
- `docs/Data/query_batch_workflow.md`
- `docs/Competition/codabench_submission_guide.md`
- `docs/Modules/2.OnlineLayer/M08_QueryUnderstanding.md`
- `docs/Modules/2.OnlineLayer/M13_AgentMode.md`

W1 của LLM/Agent là research/query/prompt prototype. Không đánh lỗi vì chưa có production `backend/search/query_parser.py`, vì task brief ghi rõ M08 production bắt đầu W3.

Ghi chú runtime hiện tại: phần prompt/translation/prototype sẽ dùng Gemini API hoặc ChatGPT/OpenAI API. Không yêu cầu chạy local model trong lượt fix W1 này.

---

## 1. Tóm tắt lỗi cần sửa

| Mức | Lỗi | File/phần ảnh hưởng | Kết luận |
|---|---|---|---|
| [Critical] | Query seed thiếu nhóm `qa` và `temporal` rõ ràng | `data/eval/queries.jsonl` | Chưa đạt DoD diversity của LLM W1 |
| [Critical] | Thiếu prompt template + test log 20 query + accuracy ≥15/20 | Contract/output LLM W1 | Không chứng minh được prompt prototype hoạt động |
| [High] | Thiếu translation strategy và note public/private score + Q&A caveat ở artifact riêng | Contract/output LLM W1 | Thiếu phần research bắt buộc của Task 1.8D/1.8D2 |
| [High] | Contract gốc vẫn `WAITING FOR APPROVAL` dù deliverable đã merge | `llm_w1_research_queries_contract.md` | Audit trail mâu thuẫn với trạng thái thực tế |

---

## 2. [Critical] Query seed thiếu `qa` và `temporal`

### Bằng chứng

- `data/eval/queries.jsonl` hiện có 50 dòng JSONL parse được.
- Phân bổ hiện tại:
  - `visual`: 15
  - `ocr`: 10
  - `asr`: 5
  - `object`: 10
  - `mixed`: 10
  - `qa`: 0
  - `temporal`: 0
- Task brief yêu cầu có 5 query Q&A và phân loại thêm `kis`, `qa`, `temporal`, `unknown`.

### Ảnh hưởng

Nếu không có query `qa`, team chưa test được:

- `answer_mode="text"`
- `answer_text`
- evidence frame/segment cho câu trả lời
- validator/export logic cho Q&A
- Q&A live-score caveat

Nếu không có query `temporal`, team chưa test được:

- `answer_mode="segment"`
- `start_time` / `end_time`
- temporal expansion quanh anchor frame
- query dạng trước/sau/sau khi/trong lúc

### Đề xuất chỉnh sửa chi tiết

Ưu tiên cách ít phá nhất: append thêm 10 query mới để đạt `>=50` thay vì xóa query hiện có.

File cần sửa:

- `[MODIFY] data/eval/queries.jsonl`

Thêm nhóm Q&A:

| ID đề xuất | type | answer_mode | expected_signals | Nội dung nên có |
|---|---|---|---|---|
| `q051` | `qa` | `text` | `["ocr_bm25","caption"]` | Hỏi chữ/đơn vị trên biển hiệu hoặc tiêu đề |
| `q052` | `qa` | `text` | `["ocr_bm25","asr_bm25"]` | Hỏi video/bản tin nói về chủ đề gì |
| `q053` | `qa` | `text` | `["ocr_bm25","openclip"]` | Hỏi tên thương hiệu/địa danh xuất hiện trên màn hình |
| `q054` | `qa` | `text` | `["asr_bm25","caption"]` | Hỏi người dẫn/voice-over nhắc đến nội dung nào |
| `q055` | `qa` | `text` | `["ocr_bm25","asr_bm25","openclip"]` | Q&A mixed cần evidence từ frame |

Thêm nhóm temporal:

| ID đề xuất | type | answer_mode | expected_signals | Nội dung nên có |
|---|---|---|---|---|
| `q056` | `temporal` | `segment` | `["asr_bm25","temporal_expand"]` | Đoạn sau khi narrator nhắc một chủ đề |
| `q057` | `temporal` | `segment` | `["openclip","temporal_expand"]` | Cảnh trước/sau khi xe hoặc người xuất hiện |
| `q058` | `temporal` | `segment` | `["ocr_bm25","temporal_expand"]` | Đoạn quanh khung hình có chữ cụ thể |
| `q059` | `temporal` | `segment` | `["object_filter","temporal_expand"]` | Đoạn có thay đổi từ ít người sang đông người |
| `q060` | `temporal` | `segment` | `["openclip","asr_bm25","temporal_expand"]` | Đoạn vừa có visual anchor vừa có lời nói |

Mẫu JSONL bắt buộc cho Q&A:

```json
{"id":"q051","query_vi":"Biển hiệu hoặc tiêu đề trong khung hình nói về đơn vị/chủ đề nào?","query_en":"What organization or topic is written on the sign or title in the frame?","type":"qa","expected_signals":["ocr_bm25","caption"],"difficulty":"medium","answer_mode":"text","ground_truth":[],"ground_truth_status":"pending_annotation","notes":"Q&A seed; requires answer_text and evidence_frame_id after OCR/caption exist."}
```

Mẫu JSONL bắt buộc cho temporal:

```json
{"id":"q056","query_vi":"Tìm đoạn sau khi người thuyết minh nhắc đến biến đổi khí hậu.","query_en":"Find the segment after the narrator mentions climate change.","type":"temporal","expected_signals":["asr_bm25","temporal_expand"],"difficulty":"hard","answer_mode":"segment","ground_truth":[],"ground_truth_status":"pending_annotation","notes":"Temporal seed; requires start_time/end_time after ASR and frame alignment exist."}
```

### Acceptance check

Sau khi sửa, chạy kiểm tra:

```powershell
$records = Get-Content -Encoding UTF8 data/eval/queries.jsonl | ForEach-Object { $_ | ConvertFrom-Json }
$records.Count
$records | Group-Object type | Sort-Object Name
$records | Group-Object answer_mode | Sort-Object Name
```

Kết quả tối thiểu:

- `count >= 60` nếu chọn append.
- Có `type=qa` ít nhất 5.
- Có `type=temporal` ít nhất 5.
- Có `answer_mode=text` ít nhất 5.
- Query temporal có `answer_mode=segment`.

---

## 3. [Critical] Thiếu prompt template và test log 20 query

### Bằng chứng

Task brief yêu cầu:

- Viết prompt template cho query decomposition.
- Test trên 20 query bằng Gemini API hoặc ChatGPT/OpenAI API.
- Đánh giá JSON parse được, phân loại đúng, objects đúng.
- Definition of Done yêu cầu prompt template v2+ đạt ≥15/20 query parse đúng.

Trong tree hiện tại không có artifact prompt template hoặc prompt engineering log được track cùng contract W1.

### Ảnh hưởng

Không có artifact này thì LLM W1 mới chỉ có query seed, chưa có bằng chứng prompt prototype. W3 khi implement M08 sẽ thiếu:

- prompt v1/v2 đã được review
- schema parse ổn định
- test cases và lỗi edge-case
- metric tối thiểu để biết prompt đủ dùng

### Đề xuất chỉnh sửa chi tiết

Tạo 2 file mới trong contract folder để tránh phụ thuộc `docs/notes/`:

- `[NEW] docs/ContractForAI/LLMEngineer/phase1/W1/query_decomposition_prompt_v1.md`
- `[NEW] docs/ContractForAI/LLMEngineer/phase1/W1/prompt_engineering_log.md`

`query_decomposition_prompt_v1.md` cần có:

- Mục tiêu prompt.
- Model/API hiện tại: Gemini API hoặc ChatGPT/OpenAI API.
- Ghi rõ: không cần Qwen/local model trong lượt fix W1 này.
- System/task instruction bằng tiếng Việt.
- Output schema JSON bắt buộc:
  - `main_description_en`
  - `objects`
  - `object_counts`
  - `attributes`
  - `scene`
  - `action`
  - `ocr_keywords`
  - `asr_keywords`
  - `query_type`
  - `answer_mode`
  - `query_variants_en`
  - `search_strategy`
- Ràng buộc: chỉ trả valid JSON, không markdown, không giải thích ngoài JSON.
- 3 few-shot examples:
  - visual/object
  - OCR/Q&A
  - temporal/mixed

`prompt_engineering_log.md` cần có bảng 20 query:

| query_id | prompt_version | model | valid_json | type_correct | objects_correct | answer_mode_correct | pass | notes |
|---|---|---|---|---|---|---|---|---|

Metric cần ghi:

- `valid_json`: X/20
- `query_type_correct`: X/20
- `answer_mode_correct`: X/20
- `overall_pass`: X/20

Nếu chưa chạy API được, không được ghi là pass. Phải ghi rõ:

- `model`: `not_run`
- `reason`: ví dụ thiếu API key Gemini/OpenAI hoặc chưa approve runtime
- `status`: `BLOCKED`

### Acceptance check

- Có file prompt template được track.
- Có log 20 query hoặc ghi blocker rõ ràng.
- Nếu claim pass, `overall_pass >= 15/20`.
- Không dùng API/model ngoài Gemini API hoặc ChatGPT/OpenAI API nếu chưa có approve riêng.

---

## 4. [High] Thiếu translation strategy và public/private score caveat

### Bằng chứng

Task brief yêu cầu:

- Translation approach decided + documented.
- Có note về Q&A mode và public/private score caveat.
- Đề xuất field `score_visibility`, `answer_mode`, `evidence_required`.

Contract gốc có nêu kế hoạch, nhưng không có artifact kết quả để chứng minh đã hoàn tất.

### Ảnh hưởng

Thiếu phần này làm W2/W3 dễ triển khai sai:

- Dịch VI→EN có thể làm mất keyword OCR tiếng Việt.
- Q&A có thể bị xử lý như frame search thay vì text answer.
- Public leaderboard partial có thể khiến team tune mù.
- Submission/query log thiếu field cần thiết để audit về sau.

### Đề xuất chỉnh sửa chi tiết

Tạo file:

- `[NEW] docs/ContractForAI/LLMEngineer/phase1/W1/translation_score_caveat_notes.md`

Nội dung bắt buộc:

1. Translation strategy:
   - Primary: Gemini API hoặc ChatGPT/OpenAI API.
   - Không yêu cầu local Qwen trong W1 fix này.
   - Fallback không gọi model: phrase dictionary cho object/color/location/common scene nếu API tạm thời không dùng được.
   - Quy tắc giữ nguyên OCR keyword tiếng Việt/chữ trên biển hiệu trong `ocr_keywords`.
   - Không dịch mất tên riêng: `VTV World`, `VinFast`, `Hà Nội`, `Hội An`, `Mũi Né`.

2. Bảng test 20 câu VI→EN:
   - `query_id`
   - `query_vi`
   - `query_en_expected_or_manual`
   - `method`
   - `quality`: `good|needs_fix|bad`
   - `notes`

3. Q&A/public-private caveat:
   - Public score có thể chỉ dùng partial ground truth.
   - Không tune toàn bộ prompt/fusion chỉ vì public score tăng/giảm nhỏ.
   - Q&A có thể không hiện điểm live theo format tham khảo 2025.
   - Q&A phải có `answer_text` và evidence.

4. Field proposal:
   - `score_visibility`: `public|private_only|unknown`
   - `answer_mode`: `frame|text|segment`
   - `evidence_required`: `true|false`
   - `evidence_frame_id`
   - `evidence_segment`
   - `public_score`
   - `private_score_if_available`
   - `validator_status`

### Acceptance check

- Có file note translation/score caveat.
- Có quyết định primary/fallback rõ ràng.
- Có ít nhất 20 câu VI→EN được đánh giá hoặc blocker cụ thể.
- Có field proposal dùng được cho query/submission log W2+.

---

## 5. [High] Contract gốc mâu thuẫn trạng thái thực tế

### Bằng chứng

`docs/ContractForAI/LLMEngineer/phase1/W1/llm_w1_research_queries_contract.md` vẫn ghi:

- `Trạng thái: WAITING FOR APPROVAL`
- Stop condition yêu cầu dừng sau khi tạo contract trước khi tạo/sửa `queries.jsonl`.

Nhưng `data/eval/queries.jsonl` đã được tạo và PR đã merge vào `develop`.

### Ảnh hưởng

Audit trail không còn đáng tin:

- Người review không biết contract đã được approve hay chưa.
- Không có ranh giới giữa plan, implementation và post-review fix.
- Lần review sau có thể hiểu nhầm contract vẫn chưa được phép triển khai.

### Đề xuất chỉnh sửa chi tiết

Không xóa stop condition cũ. Thêm phần fix log cuối file contract gốc:

```markdown
---

## 9. Implementation / Review Status

- Contract ban đầu: WAITING FOR APPROVAL.
- Implementation đã được merge qua PR #15 vào `develop`.
- Review ngày 2026-05-22 phát hiện các gap còn lại:
  - Thiếu `qa` và `temporal` query type.
  - Thiếu prompt template/test log.
  - Thiếu translation/public-private/Q&A caveat artifact.
- Trạng thái hiện tại: IMPLEMENTED WITH REQUIRED FIXES.
```

Đồng thời đổi dòng trạng thái đầu file thành:

```markdown
> Trạng thái: **IMPLEMENTED WITH REQUIRED FIXES**
```

### Acceptance check

- Contract gốc không còn tự nhận `WAITING FOR APPROVAL` như trạng thái hiện tại.
- Có fix log sau review.
- Không xóa lịch sử stop condition; chỉ làm rõ rằng implementation đã xảy ra và còn gap phải sửa.

---

## 6. Checklist sửa cuối cùng

- [ ] `data/eval/queries.jsonl` có ≥5 `qa`.
- [ ] `data/eval/queries.jsonl` có ≥5 `temporal`.
- [ ] Query Q&A dùng `answer_mode="text"`.
- [ ] Query temporal dùng `answer_mode="segment"`.
- [ ] Có prompt template tracked trong `docs/ContractForAI/LLMEngineer/phase1/W1/`.
- [ ] Có prompt test log 20 query, hoặc blocker rõ nếu chưa chạy được.
- [ ] Nếu claim prompt pass, `overall_pass >= 15/20`.
- [ ] Có translation strategy note.
- [ ] Có public/private score + Q&A caveat note.
- [ ] Có field proposal `score_visibility`, `answer_mode`, `evidence_required`.
- [ ] Contract gốc có status/fix log khớp trạng thái sau merge.

---

## 7. Không nằm trong scope sửa lần này

- Không implement production `backend/search/query_parser.py` trong W1.
- Không thêm package/model ngoài approved stack.
- Không thay đổi schema DB nếu chưa có contract riêng.
- Không annotate ground truth thật nếu chưa có đủ frame/ASR/OCR evidence.
