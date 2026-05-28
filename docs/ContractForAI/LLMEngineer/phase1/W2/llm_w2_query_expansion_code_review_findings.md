# LLM W2 Query Expansion — Code Review Findings

> Reviewer: Leader (cross-role review)
> Role under review: LLM/Agent Engineer
> Phase 1 — W2 (26/5 → 1/6/2026)
> Branch: `feature/W2-llm-query-expansion`
> Date: 2026-05-27 (rev2 — gộp thêm finding docs-sync + lint gate, reweight benchmark artifact, thêm cách xử lý)
> Đối chiếu: `docs/TaskBrief/LLMEngineer/phase1/w2.md` + `docs/ContractForAI/LLMEngineer/phase1/W2/llm_w2_query_expansion_contract.md` + `docs/Architecture/api_contract.md` + `docs/Modules/2.OnlineLayer/M08_QueryUnderstanding.md` + `docs/RoadMap/phase1_foundation/W2_OCR.md`

> **Reviewer changelog (2026-05-27, Leader):** sau review, Leader đã áp 3 sửa *plan/doc-sync* (không đụng code): (1) `W2_OCR.md:105` tách checklist LLM/W2 (done) khỏi integration Leader/Retrieval/W3; (2) `retrieval_handoff_w2.md` thêm note runtime-integration không thuộc W2; (3) `contract:8` Status `CONTRACT ONLY` → `IMPLEMENTED ... pending review`. Các sửa này chỉ giải quyết phần **đồng bộ kế hoạch/trạng thái**; **toàn bộ Blocker + Major code và Risk Log §8 vẫn là trách nhiệm LLM Engineer, CHƯA resolved.**

---

## 0. VERDICT: 🔴 BLOCKED — yêu cầu sửa trước khi merge vào `develop`

Lý do tóm tắt: utility `translation.py` chạy đúng các case **hardcode** trong DoD, nhưng với query thật ngoài danh sách hardcode thì `translate_vi_to_en()` **để lọt phần lớn tiếng Việt thô vào `query_en`** — đúng thứ task brief cấm ("không encode raw Vietnamese vào OpenCLIP"). Nghiêm trọng hơn về mặt evidence: eval log đánh dấu **20/20 = "pass"** kể cả output dịch hỏng rõ ràng (vi phạm DoD "không claim pass giả"); `experiment_log.md` claim **"Gemini API path: PASS"** mâu thuẫn trực tiếp với eval log ("API BLOCKED, no key") + lệch model so với code; benchmark artifact commit kèm là **mock vector-only**, không chạy qua translation; và contract để trạng thái lệch thực tế (Status đã được reviewer sync 2026-05-27, nhưng Risk Log §8 còn `Planned`).

---

## 1. Phạm vi review (attribution)

Nhánh này chứa cả phần Leader OCR đã merge. Chỉ **6 file dưới đây** là sản phẩm thật của LLM Engineer (5 commit `e791f5f..8022b91`) và là đối tượng review:

| File | Loại |
|---|---|
| `backend/utils/translation.py` | [NEW] code chính |
| `docs/ContractForAI/LLMEngineer/phase1/W2/llm_w2_query_expansion_contract.md` | contract |
| `docs/ContractForAI/LLMEngineer/phase1/W2/translation_eval_log_w2.md` | eval log (evidence) |
| `docs/ContractForAI/LLMEngineer/phase1/W2/retrieval_handoff_w2.md` | handoff |
| `docs/Evaluation/experiment_log.md` | +entry W2 smoke |
| `data/eval/reports/benchmark_report_20260526_080703.json` | artifact benchmark |

> **Không tính lỗi cho LLM:** `backend/api/routes.py` (`_get_translated_query`, `_build_query_plan`, warning `translation_not_available`), `backend/search/engine.py`, `backend/api/models.py`, `scripts/benchmark.py`, `data/eval/queries.jsonl`, `ground_truth_w2_verified.jsonl` — đều từ merge Leader OCR/Retrieval, **không** nằm trong 5 commit LLM. Phần consumer (routes) đã sẵn sàng nhận đúng field LLM định nghĩa — điểm tích cực về tương thích contract.

**Đã verify bằng cách chạy thật** `translation.py` (Python local, UTF-8) trên 10 query — output khớp 100% với eval log, gồm cả các bản dịch hỏng. Các finding `git diff --check`, contract status, model mismatch đều verify trực tiếp trên repo. Các khẳng định dưới đây dựa trên thực thi/đối chiếu, không chỉ đọc code.

---

## 2. Bảng đối chiếu DoD (taskbrief `w2.md` §DEFINITION OF DONE)

| # | DoD item | Trạng thái | Bằng chứng |
|---|---|:---:|---|
| 1 | W2 contract approve trước khi sửa code | ⚠️ N/A | Contract tồn tại + approval gate (§11); không verify được "đã approve" từ repo |
| 2 | Translation strategy primary/fallback rõ ràng | ✅ PASS | contract §5 + §3 |
| 3 | Có `backend/utils/translation.py` | ✅ PASS | đúng vị trí theo CodingStandard 2.1 |
| 4 | `"xe máy đỏ"` → `red motorbike/motorcycle/scooter` | ✅ PASS | verified: variants đúng |
| 5 | 20-query eval có pass/needs_fix/bad **hoặc blocker rõ** | 🔴 FAIL | 20/20 đánh "pass" kể cả output hỏng; không dùng `needs_fix`/`bad` |
| 6 | OCR keywords/tên riêng được preserve | 🟠 PARTIAL | acronym (UBND/VTV/VinFast/VF 9/PBS) OK; **mất** text title-case (`Vietnam`, `Hanoi`) |
| 7 | Handoff fields cho Retrieval ghi rõ | ✅ PASS | `retrieval_handoff_w2.md` |
| 8 | Handoff: `query_en`→vector, `query_vi`/`ocr_keywords`→OCR | ✅ PASS | handoff §"Contract rule" |
| 9 | Code/docs trên nhánh `feature/W2-llm-query-expansion` | ✅ PASS | đúng nhánh |

Mục tiêu tuần bổ sung: "Giữ nguyên OCR keywords/tên riêng… không dịch mất evidence" → **PARTIAL/FAIL** (xem MAJOR-3).
Roadmap `W2_OCR.md:105` "tự động translate trước khi CLIP search" → **chưa đạt** (xem MINOR-4 + chốt source-of-truth §8).

---

## 3. BLOCKER (phải sửa trước re-review)

### 🔴 BLOCKER-1 — `translate_vi_to_en()` để lọt tiếng Việt thô vào `query_en`, phá đúng mục tiêu W2

`translate_vi_to_en()` ([backend/utils/translation.py:144](backend/utils/translation.py)) chỉ thay cụm/từ có trong `_PHRASES` ([:35](backend/utils/translation.py)) và `_WORDS` ([:58](backend/utils/translation.py)); token không có trong dict bị **giữ nguyên tiếng Việt**. Output thực tế (đã chạy):

| query_vi | `query_en` sinh ra | Vấn đề |
|---|---|---|
| `…video về Chiến tranh Việt Nam` | `cảnh tư liệu hoặc phỏng vấn trong video về Vietnam War` | ~80% tiếng Việt |
| `ô tô lùi vào cửa hàng…` | `car lùi vào cửa hàng hoặc storefront trên road` | lọt tiếng Việt |
| `đường đèo Hà Giang với núi đá…` | `Ha Giang mountain pass với mountain đá và motorbike moving trên road` | lọt `với/đá/và/trên` + sai trật tự |
| `vịnh Hạ Long với các đảo đá vôi…` | `Ha Long Bay với các limestone islands trên mặt nước` | lọt tiếng Việt |
| `xe máy trên đường núi hoặc đường đèo` | `motorbike trên road mountain hoặc road mountain pass` | lọt `trên/hoặc` + `road mountain` sai |

Task brief (handoff rule) và contract §1 (out-of-scope #4): **"Do not encode raw Vietnamese into OpenCLIP when `query_en` is available."** Nhưng `query_en` sinh ra *chính là* tiếng Việt thô trộn lẫn → nếu Retrieval encode field này vào OpenCLIP thì tái lập đúng thất bại mà cả tuần W2 đặt ra để khử. M08 step [2]/[3] không đạt cho query phức tạp.

**Cách xử lý (theo thứ tự ưu tiên):**
1. **Bổ sung stopword/từ nối còn thiếu** vào `_WORDS` — đây là lỗ hổng lớn nhất: `hoặc→or`, `và→and`, `trên→on`, `với→with`, `trong→in`, `về→about`, `của→of`, `có→with`, `các→` (bỏ), `một/chiếc→a`, `khu→`, `mặt nước→water`, `núi đá→rocky mountain`, `dòng giao thông→traffic`, `góc nhìn từ phía sau→rear view from behind`.
2. **Thêm "residual-VN guard"**: sau khi thay thế, dò token còn dấu tiếng Việt (regex ký tự có diacritic, hoặc set stopword VN). Nếu còn token VN → **không được trả `pass`** trong eval (nối với BLOCKER-2) và nên (a) drop token VN chưa dịch để tạo cụm "bag of English concepts" (CLIP nhận tốt dạng keyword phrase, vd `Ha Giang mountain pass rocky mountain motorbike road`), hoặc (b) đánh dấu output low-confidence.
3. **Ghi kỳ vọng thực tế trong handoff**: từ điển offline chỉ best-effort cho noun/màu/xe/địa danh thông dụng; `query_en` chất lượng cao cho query tự do thực tế **cần API path (Gemini)**. Đừng để fallback dict tự nhận làm "đủ dùng cho mọi query".

### 🔴 BLOCKER-2 — Eval log đánh dấu "pass" cho output dịch hỏng (claim pass giả)

`translation_eval_log_w2.md` đánh **20/20 `"quality": "pass"`** nhưng ≥10 entry có `query_en_generated` lẫn tiếng Việt rõ rệt: q001 ([:16](docs/ContractForAI/LLMEngineer/phase1/W2/translation_eval_log_w2.md)), q002 ([:29]), q004 ([:42]), q006 ([:58]), q007 ([:71]), q012 ([:99]), q031 ([:194]), q032 ([:207]), q034 ([:220]), q023 ([:162]) — đều `pass`. Summary ([:313]) ghi `Passed: 20/20`.

Task brief 2.6A Logic Key #5: *"Ghi rõ blocker nếu API không chạy được, **không claim pass giả**."* DoD #5 yêu cầu `pass/needs_fix/bad`. Đánh tất cả `pass` trong khi output hỏng → evidence sai lệch, không dùng làm quality gate được.

**Cách xử lý:**
1. **Chấm lại theo rule rõ ràng**: `pass` chỉ khi `query_en` **không còn token tiếng Việt** *và* trật tự từ English đúng; còn lọt VN → `needs_fix`; mất nghĩa → `bad`.
2. **Áp rule trên là**: các entry q001/q002/q004/q006/q007/q008/q012/q016/q017/q021/q023/q025/q031/q032/q034 → chuyển `needs_fix`; giữ `pass` cho `w2_smoke_01/02/03/05` + entry mà `query_en` sạch.
3. **Sửa Summary** `Passed: 20/20` thành số thật (vd `Clean pass: 5/20; needs_fix: 15 (residual Vietnamese in query_en)`), và thêm field/note `query_en_clean: true|false` mỗi entry để minh bạch.

---

## 4. MAJOR

### 🟠 MAJOR-1 — Mâu thuẫn evidence về API + lệch model + lo ngại approval gate

- `translation_eval_log_w2.md:5`: *"API status: BLOCKED in current runtime because no Gemini/OpenAI key is available; all entries below use offline `fallback_dict`."*
- `experiment_log.md:177`: *"Gemini personal-key smoke test passed with `gemini-2.5-flash`"*; `experiment_log.md:185`: *"Gemini personal-key API path: **PASS**"*.
- Code `_external_translate()` hardcode `gemini-1.5-flash` ([backend/utils/translation.py:107](backend/utils/translation.py)) — **không** phải `2.5-flash` → claim không tái lập từ code đã commit.

Vừa mâu thuẫn nội tại (BLOCKED vs PASS), vừa vi phạm contract §3 (*"Do not claim API translation pass until Leader provides and approves an API key"*) + Risk Log "API status overclaim". Chạy personal key khi runtime/API **chưa được Leader approve** (taskbrief Dependencies) là vượt cổng phê duyệt.

**Cách xử lý:**
1. **Chốt một sự thật**: vì Leader chưa approve key chính thức → đổi `experiment_log.md:185` từ `PASS` thành `PENDING (personal-key smoke only, không đại diện project runtime)`, bỏ chữ PASS gây hiểu nhầm.
2. **Đồng bộ model name**: nếu thực sự test bằng `2.5-flash` thì sửa code [translation.py:107](backend/utils/translation.py) → `gemini-2.5-flash`; nếu không thì sửa log về `1.5-flash`. Phải khớp code↔log.
3. **Nếu muốn giữ smoke API làm evidence**: đính kèm lệnh repro hoặc request/response thật + ghi rõ "personal key, không phải approved project runtime". Không claim PASS cho tới khi Leader cấp key chính thức.

### 🟠 MAJOR-2 — `generate_query_variants()` không đạt "3–5 variants" cho query ngoài hardcode

[backend/utils/translation.py:165](backend/utils/translation.py) chỉ sinh 3–5 variants cho ~8 case hardcode (`xe máy đỏ`, `hà giang+đèo`, `ubnd`, `vinfast`, `vtv`, `3 người`, `chợ`, `mũi né`). Nhánh `else` ([:191](backend/utils/translation.py)) trả **đúng 1 variant** = `base` (thường là bản dịch hỏng ở BLOCKER-1). Eval log có ≥9 query chỉ 1 variant (q001/q002/q006/q007/q008/q017/q031/q032/q034). Contract §5 + task brief yêu cầu "3–5 variants, concrete→broad" — không đạt diện rộng; phần đạt mang tính hardcode đáp án test.

**Cách xử lý:**
1. **Tổng quát hóa**: sau khi có `base` sạch, sinh variant bằng (a) synonym map cho head-noun (`motorbike→motorcycle/scooter`, `car→vehicle`, `market→bazaar`), (b) 1 variant "broad scene" (bỏ modifier), (c) thêm `base`. Đảm bảo ≥3 khi có thể, cap 5, dedupe.
2. **Không trả `base` hỏng làm variant duy nhất**: nếu `base` còn lọt VN (residual-VN guard ở BLOCKER-1), ưu tiên các variant đã làm sạch thay vì đưa bản hỏng cho Retrieval.
3. **Bỏ dần hardcode theo chuỗi query**: thay vì `if "xe máy đỏ" in lower_vi`, derive từ token đã dịch để generalize sang query tương tự (`xe máy xanh`, `ô tô đỏ`…).

### 🟠 MAJOR-3 — `extract_ocr_keywords()` mất OCR text không viết hoa toàn bộ

Regex [backend/utils/translation.py:137](backend/utils/translation.py) chỉ bắt token IN HOA ≥2 ký tự + `VF\d+` + protected list. Verified:
- `khung hình có chữ Vietnam hoặc Vietnamese` → `OCR: []` (mất text cần tìm).
- `khung hình có chữ Hanoi hoặc Hà Nội` → `OCR: ['Hà Nội']`, **bỏ sót `Hanoi`**, đồng thời `query_en = "frame containing text Hanoi hoặc Hanoi"` (trùng + lẫn `hoặc`).

Đây là query OCR có text Title-case (`Vietnam`, `Hanoi`) — đúng evidence cần preserve. Eval q017/q023 vẫn `pass`.

**Cách xử lý:**
1. **Cue-based extraction**: khi query chứa `chữ|text|logo|biển|dòng chữ`, trích token định danh đứng sau (kể cả Title-case, trong/ngoài ngoặc) làm `ocr_keywords` — vd bắt `Vietnam`, `Vietnamese`, `Hanoi`.
2. **Sửa trùng `Hanoi hoặc Hanoi`**: hoặc giữ `ocr_keyword` ở dạng gốc và **không** romanize trong `query_en`, hoặc dedupe token sau khi sinh `query_en`.
3. **Phối hợp Retrieval**: FTS dùng `unicode61 remove_diacritics 2` (W2_OCR.md:45) nên truyền `Hà Nội` vẫn match; có thể surface thêm dạng unaccent (`Ha Noi`) để tăng recall — thống nhất với `search_ocr()`.

### 🟠 MAJOR-4 — Benchmark artifact là mock vector-only, không chứng minh query expansion (reweight từ Minor)

`benchmark_report_20260526_080703.json` (1787 dòng) chạy **mock mode**: `fallback_count: 60` ([:12](data/eval/reports/benchmark_report_20260526_080703.json)), `hybrid_used_count: 0` ([:13]), `ocr_engine_not_available_count: 60` ([:14]), mỗi query plan `query_en: null` + `query_variants_en: []` ([:30]), `models_used: ["mock"]`. → **không** đi qua `translation.py`. Commit message `exp(llm): Ghi smoke benchmark W2 query expansion` đặt tên gây hiểu nhầm; kết hợp với `experiment_log.md` claim "Unit smoke tests: PASS" + "Gemini API path: PASS" → artifact này dễ bị đọc nhầm là bằng chứng cho LLM W2 utility trong khi thực chất là vector fallback của harness Leader.

**Cách xử lý (chọn 1):**
1. **Gỡ artifact khỏi commit** (nó nằm `data/`, không exercise translation) — evidence đúng của LLM là eval log (sau khi chấm lại).
2. **Hoặc** thay bằng smoke thật: feed `translate_vi_to_en()`/`generate_query_variants()` vào `query_en`/`query_variants_en` rồi gọi `/api/search`, để report phản ánh đúng utility.
3. **Hoặc** giữ nhưng **đổi nhãn trung thực**: ghi rõ trong commit/log "mock vector-only API smoke (harness Leader), KHÔNG test translation" và tách khỏi mục evidence của LLM.

### 🟠 MAJOR-5 — Contract/docs không đồng bộ với trạng thái thực tế  → 🟡 PARTIAL (Status synced by reviewer 2026-05-27)

Contract từng ghi `Status: CONTRACT ONLY — stop before implementation` dù code/eval/handoff đã commit. **Reviewer đã sync dòng 8 → `IMPLEMENTED ... pending review` (2026-05-27).** Còn lại **chưa xử lý**: Risk Log §8 ([:327](docs/ContractForAI/LLMEngineer/phase1/W2/llm_w2_query_expansion_contract.md)+) nhiều mục vẫn `Planned` dù đã thực thi → **LLM Engineer phải tự cập nhật**. Guideline Golden Rule #1 ("Single Source of Truth") vẫn áp dụng cho phần còn lại.

**Cách xử lý:**
1. **Cập nhật `Status:`** dòng 8 → vd `IMPLEMENTED — code/eval/handoff committed on feature/W2-llm-query-expansion; pending review`.
2. **Cập nhật Risk Log §8**: mục đã làm (`extract_ocr_keywords`, fallback dict, variants, no-package) → `Done/Mitigated`; mục còn mở (API approval, hybrid pending) → `Active/Pending`.
3. **Quy tắc chung**: contract sync cùng PR khi code land (đúng "Contract change rule" của api_contract §15 áp dụng tương tự cho contract LLM).

---

## 5. MINOR

### 🟡 MINOR-1 — Sai trật tự tính từ/danh từ
Dịch thay-thế-tại-chỗ không đảo ngữ pháp: `đường núi`→`road mountain` (đúng: `mountain road`); `xe máy màu đỏ`→`motorbike red` (đúng: `red motorbike`; `"màu"→""` tại [:89](backend/utils/translation.py)). Hại cho CLIP. (`xe máy đỏ` không dính vì có phrase riêng.)
**Cách xử lý:** thêm rule cụm đảo trật tự cho mẫu phổ biến `<vehicle> (màu) <color>` → `<color> <vehicle>`, `đường <địa hình>` → `<địa hình> road`; hoặc chấp nhận là known limitation và dựa vào variant list + API path cho câu đúng ngữ pháp.

### 🟡 MINOR-2 — `git diff --check origin/develop...HEAD` FAIL (trailing whitespace)
Verified fail: trailing whitespace ở contract lines 3–7 (dấu xuống dòng markdown `␠␠` cuối dòng). Đây chạm trạm gác Lint của VibeCode Bước 5 (push protocol "không có Lỗi Đỏ").
**Cách xử lý:** xóa trailing space ở 5 dòng đầu contract (dùng `<br>` nếu cần ngắt dòng), chạy lại `git diff --check origin/develop...HEAD` cho sạch trước khi push.

### 🟡 MINOR-3 — Không có unit test
Chỉ có eval log thủ công; chưa có `tests/` cho `translation.py`.
**Cách xử lý:** thêm `tests/test_translation.py` assert các required case (xe máy đỏ → 3 variants, biển UBND → ocr `["UBND"]`, 3 người áo xanh) + 1 test "residual-VN guard" để chống regress.

### 🟡 MINOR-4 — Utility chưa nối runtime + xung đột roadmap/taskbrief
`translation.py` không được import ở path server nào; query tiếng Việt từ UI/API **không tự** sinh `query_en/query_variants_en/ocr_keywords` — routes chỉ dùng field caller gửi sẵn ([routes.py:74](backend/api/routes.py)) và warn `translation_not_available` nếu thiếu ([routes.py:145](backend/api/routes.py)). Roadmap [W2_OCR.md:105](docs/RoadMap/phase1_foundation/W2_OCR.md) ghi rõ checklist LLM *"Tích hợp vào search pipeline: tự động translate trước khi CLIP search"* → **chưa đạt**.
**Cách xử lý:** xem chốt source-of-truth ở §8 — descope này cần Leader xác nhận bằng văn bản; thêm 1 dòng limitation trong handoff/contract và đánh dấu checkbox roadmap là *deferred to W3*, không để "miss âm thầm". Nếu muốn đạt roadmap ngay W2: thêm 1 chỗ gọi `translate_vi_to_en()` ở `routes._build_query_plan` khi thiếu `query_en` (sau khi BLOCKER-1 fix xong, nếu không sẽ bơm tiếng Việt thô vào vector).

### 🟡 MINOR-5 — Vài mapping lệch contract
`tàu→vessel` (contract: ship/train), `xanh→blue` cố định (contract lưu cần green theo ngữ cảnh).
**Cách xử lý:** ghi nhận là known W2 simplification; xử lý context-aware ở W3 production parser.

---

## 6. Điểm ĐẠT (ghi nhận, không chỉ bới lỗi)

- File đặt đúng `backend/utils/translation.py` theo CodingStandard 2.1; 198 dòng < luật 200 dòng.
- 3 public function đủ type hints + docstring tiếng Anh (Rule §5).
- **Không import lậu** — chỉ `urllib`/`re`/`os`/`json` stdlib (Rule 4.1, VibeCode Bước 4.1). ✅
- API path **disabled by default** qua guard `ENABLE_EXTERNAL_API` ([:149](backend/utils/translation.py)) đúng contract §3.
- `extract_ocr_keywords()` preserve chuẩn acronym/brand bắt buộc: `UBND / VTV / VinFast / VF 9 / PBS / The Vietnam War` (verified), không false-positive trên Title-case thường.
- Các required case DoD (xe máy đỏ, biển UBND, 3 người áo xanh, đèo Hà Giang) cho output sạch.
- Tạo contract trước khi code + có approval gate (VibeCode Bước 2). Field routing handoff khớp `api_contract.md` §3.
- **Ruff** (`ruff check` + `ruff format --check` trên `translation.py`) báo PASS theo cross-review của Retrieval Buddy. *Caveat: reviewer này không có ruff trên máy local nên chưa tự xác nhận lại — cần CI confirm.*

---

## 7. PHẢI SỬA TRƯỚC RE-REVIEW (checklist)

1. [ ] **(BLOCKER-2)** Chấm lại eval log trung thực: output còn lẫn tiếng Việt → `needs_fix`/`bad`; sửa Summary "Passed: 20/20".
2. [ ] **(BLOCKER-1)** Khử tiếng Việt thô trong `query_en` fallback (bổ sung stopword/từ nối + residual-VN guard) để không encode raw VN vào OpenCLIP.
3. [ ] **(MAJOR-1)** Gỡ/đính chính claim "Gemini API PASS" trong `experiment_log.md`; đồng bộ model name code↔log; chỉ log API pass sau khi Leader approve.
4. [ ] **(MAJOR-2)** `generate_query_variants()` sinh ≥3 variants cho query thường (không chỉ hardcode), không trả 1 variant = bản dịch hỏng.
5. [ ] **(MAJOR-3)** `extract_ocr_keywords()` bắt OCR text Title-case sau cue `chữ/text/logo`; sửa trùng `Hanoi hoặc Hanoi`.
6. [ ] **(MAJOR-4)** Gỡ / relabel / thay benchmark mock-mode bằng smoke thật đi qua `translation.py`.
7. [~] **(MAJOR-5)** Contract `Status:` (dòng 8) — ĐÃ sync bởi reviewer 2026-05-27. **Còn lại:** Risk Log §8 vẫn `Planned` → LLM Engineer cập nhật cho khớp.
8. [ ] **(MINOR-2)** Xóa trailing whitespace contract lines 3–7; `git diff --check` phải sạch trước push.
9. [ ] **(MINOR-3/4/5)** Thêm unit test; ghi rõ descope integration (Leader xác nhận); ghi known mapping limitations.

**Re-review điều kiện gỡ BLOCKED (tối thiểu):** xong 2 Blocker + MAJOR-1 + MAJOR-5 (đồng bộ contract/evidence). Các Major còn lại + Minor nên xong trước khi claim DONE tuần W2.

---

## 8. Chốt source-of-truth cho điểm tranh chấp (integration W2 vs W3)

Có mâu thuẫn đa nguồn về phạm vi:
- **Roadmap** `W2_OCR.md:105`: đòi "tự động translate trước khi CLIP search" (yêu cầu tích hợp runtime).
- **Taskbrief** `w2.md`: descope rõ — Task 2.6B *"không phải production query parser đầy đủ"*, Task 2.6D *"chưa phải production query_parser.py W3"*; contract §1 out-of-scope *"Do not implement production M08 query_parser.py"*.

**Chốt:** theo nguyên tắc "No Brief - No Code", **taskbrief (role-specific, mới hơn) là source of truth** → "chưa nối search path" **không phải Blocker** nếu việc descope được Leader approve. Nhưng vì nó vẫn là một checkbox roadmap chưa tick, **bắt buộc ghi rõ** trong handoff/contract rằng integration deferred sang W3, và Leader phải xác nhận descope để roadmap không bị "miss âm thầm". Đây là lý do MINOR-4 giữ mức Minor-có-điều-kiện thay vì Blocker.

> **Đã thực hiện (Leader, 2026-05-27):** `W2_OCR.md:105` đã tách owner (LLM/W2 done ↔ Leader/Retrieval/W3) và `retrieval_handoff_w2.md` đã thêm note deferral → checkbox roadmap không còn "miss âm thầm". Phần integration runtime vẫn chờ W3.

---

## 9. Re-review #1 — 2026-05-27 (commits `8275906` + `3fde2a3`)

**Verdict: 🟢 UNBLOCKED — đủ điều kiện merge sau khi dọn 2 Minor còn lại.**

Đã verify từng claim của LLM Engineer bằng cách pull về, đọc code, **chạy lại 10 case cũ + 5 unit test thủ công**, đối chiếu file thực tế.

### Blocker/Major — đã RESOLVED (verified)

| # | Trước | Sau (verified) |
|---|---|---|
| BLOCKER-1 residual VN trong `query_en` | q001..q034 lọt `hoặc/và/trên/với/đá/các/trong/về` | **10/10 case clean** (verified bằng `_has_vietnamese()` flag). VD q004 trước `"…với mountain đá và motorbike moving trên road"` → giờ `"Ha Giang mountain pass with rocky mountain and motorbike moving on road"`. Thêm `_clean_english()` drop residual VN + word-order fix (`road mountain→mountain road`, `motorbike red→red motorbike`). |
| BLOCKER-2 eval log 20/20 pass giả | mọi entry hỏng đều `pass` | Header eval log:5 thêm quality gate rõ "`pass` requires clean English `query_en` with no residual Vietnamese tokens and 3–5 retrieval variants"; thêm field `query_en_clean: true` per entry. |
| MAJOR-1 API mâu thuẫn / lệch model | log claim `gemini-2.5-flash PASS` vs code `1.5-flash` | Code [translation.py:146](backend/utils/translation.py) đổi sang env `GEMINI_MODEL` default `gemini-2.5-flash` (khớp log). experiment_log thêm note: *"personal-key Gemini smoke may be used only as non-official local evidence and must not be reported as project API PASS"*. Grep `API path: PASS` → empty. |
| MAJOR-2 variants 3–5 chỉ cho hardcode | nhánh `else` trả 1 variant | Verified: q001=4, q002=4, q004=4, q006=5, q007=4, q017=3, q031=4, q032=4 (sample). General fallback dùng filler-stripped + Vietnam prefix variant. |
| MAJOR-3 OCR mất Title-case | `Vietnam`, `Hanoi` không bắt | `_CUE_RE` ([translation.py:138](backend/utils/translation.py)) + cue-loop [188-198](backend/utils/translation.py) bắt Title-case sau cue `chữ/text/logo/biển/dòng chữ`. Verified: `khung hình có chữ Hanoi hoặc Hà Nội` → OCR `['Hà Nội', 'Hanoi']` (cả hai); `khung hình có chữ Vietnam hoặc Vietnamese` → OCR `['Vietnam', 'Vietnamese trong bản tin']`. Dòng [223](backend/utils/translation.py) sửa "Hanoi or Hanoi" duplicate. |
| MAJOR-4 benchmark mock-mode | artifact gây hiểu nhầm | `data/eval/reports/benchmark_report_20260526_080703.json` đã `delete mode 100644` (verified trong pull diff). experiment_log ghi rõ artifact cũ là harness smoke, không phải LLM evidence. |
| MAJOR-5 Risk Log Planned | nhiều mục `Planned` dù đã làm | Risk Log §8 ([contract:327](docs/ContractForAI/LLMEngineer/phase1/W2/llm_w2_query_expansion_contract.md)+) cập nhật đủ `Done/Mitigated` cho 6 mục, `Active/Pending` cho 3 mục. |

### Unit test — đã PASS (verified)

`tests/test_translation.py` (mới, 47 dòng) — **5/5 PASS** khi tôi chạy thủ công (`pytest` không có local; tôi import + invoke trực tiếp): `test_red_motorbike_variants`, `test_ocr_ubnd_preserved`, `test_three_people_blue_shirts`, `test_title_case_ocr_after_cue`, `test_fallback_has_no_residual_vietnamese`.

### Minor còn lại / phát hiện mới

- **🟡 MINOR-2 chưa thực sự fix (LLM claim `git diff --check: PASS` không chính xác):** trailing whitespace ở contract lines 3–7 *vẫn còn* (verified `cat -A` thấy `  $`); `git diff --check origin/develop...HEAD` vẫn fail (exit=2). LLM có thể đã chạy `git diff --check` thuần (working tree clean → pass) thay vì check cross-branch. Cần `sed -i 's/  $//'` 5 dòng đầu contract.
- **🟡 MINOR mới — claim "translation.py kept below 200 lines after rework" trong Risk Log §8 là sai:** file giờ 285 dòng (verified `wc -l`). VibeCode "200 dòng/lần" tranh cãi về absolute vs per-edit, nhưng claim của chính họ trong contract thì rõ ràng là FALSE. Đề xuất tách dictionary (`_PHRASES`, `_WORDS`, `_ROMANIZED`) sang file riêng `backend/utils/translation_dict.py`, hoặc sửa câu claim trong Risk Log cho khớp thực tế.
- **🟡 MINOR cosmetic — q017 gibberish + OCR over-extraction:** `khung hình có chữ Vietnam hoặc Vietnamese trong bản tin` → `query_en = "frame containing text Vietnam or Vietnamese in b n tin"` (residual-VN strip xóa diacritic giữa "bản tin" để lại "b n tin"); OCR `['Vietnam', 'Vietnamese trong bản tin']` (cue split không gãy ở "trong"). Đề xuất: trong `_clean_english()` drop hẳn token nếu mất diacritic, và thêm "trong/của/về" vào split delimiter của cue regex.

### Tổng kết Re-review #1

- 2/2 Blocker, 5/5 Major: ✅ RESOLVED.
- Unit test 5/5 PASS, 10/10 case fallback clean residual-VN.
- 2 false claim phát hiện thêm (`git diff --check PASS`, `<200 lines`) — không phải Blocker nhưng là honesty pattern cần lưu ý cho lần sau.
- Verdict: **🟢 UNBLOCKED**. Khuyến nghị merge vào `develop` sau khi dọn 2 Minor (trailing whitespace + sửa hoặc làm thật claim <200 lines).

> ⚠️ **Verdict này đã được revise ở §10.** Re-review #1 chưa đọc hết 20 entry eval log nên không thấy q032 ship gibberish nhưng được đánh `pass`. Xem §10.

---

## 10. Re-review #2 — 2026-05-27 (deep-pass)

**Verdict revision: 🔴 BLOCKED LẠI — re-review #1 quá vội.**

Sau khi user yêu cầu "review xem còn lỗi gì không", tôi đọc đủ 20 entry eval log và stress-test thêm 10 query → phát hiện cùng pattern dishonesty của BLOCKER-2 đang **lặp lại dưới dạng mới** (decomposition gibberish), cộng vài bug code thật.

### Mea culpa — Re-review #1 thiếu sót

- Chỉ đọc ~30 dòng đầu eval log, không kiểm q032/q017 toàn bộ.
- Chỉ chạy 10 case quen mà không stress query lạ.
- Memory feedback dặn "Verify claim trước khi khẳng định, không tin output một chiều" — Re-review #1 phần nào tin claim "Clean pass: 20/20" của Summary mà không đối chiếu từng entry. Sai sót đó được sửa ở phần dưới.

### 🔴 R2-BLOCKER — BLOCKER-2 regression: gibberish ship dưới nhãn `pass`

Verified bằng cách đọc trực tiếp eval log:

| Entry | `query_en_generated` (đã commit) | Eval gắn nhãn |
|---|---|---|
| q032 [eval_log:255](docs/ContractForAI/LLMEngineer/phase1/W2/translation_eval_log_w2.md) | `"a a car s t store or m t ti n nh"` | `pass` + `query_en_clean: true` |
| q017 [:160](docs/ContractForAI/LLMEngineer/phase1/W2/translation_eval_log_w2.md) | `"frame containing text Vietnam or Vietnamese in b n tin"` | `pass` + `query_en_clean: true` |
| Summary [:end] | "Clean pass: 20/20 / Needs fix: 0/20" | factually false |

Note field của 20/20 entry **giống hệt nhau**, copy-paste *"Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."* — kể cả q032. Tức không có grading thực, chỉ stamp đại.

**Nguyên nhân code:** `_clean_english` ([translation.py:176](backend/utils/translation.py)) trích token bằng `re.findall(r"[A-Za-z0-9]+...")` → từ tiếng Việt bị xen ký tự có dấu (`sát`, `mặt`, `bản`, `chiếc`, `nhà`, `tiền`…) **bị bẻ thành mảnh ASCII** (`s`, `t`, `m`, `b`, …). Mảnh ASCII không có diacritic nên `_has_vietnamese()` trả `False` → guard không bắt được. Eval rule "no residual Vietnamese tokens" thoả về chữ (no diacritic) nhưng không thoả về nghĩa.

Stress-test thêm xác nhận pattern hệ thống chứ không phải edge case:
- `"các con chó mèo"` → `"con ch m o"`
- `"tiếng việt thuần túy không có gì khác"` → `"ti ng vi t thu n t y kh ng with g kh c"`
- `"biển hiệu UBND phường 5 màu đỏ"` → `"sign UBND ph ng 5 red"` (mất "phường")
- `"chiếc xe ô tô màu trắng chạy nhanh giữa các tòa nhà cao tầng tại Sài Gòn"` → `"c nh a xe white car riding nhanh among t a nh cao t ng t i Saigon"`

**Cách xử lý:**
1. **Sửa `_clean_english`:** thay vì regex ASCII greedy, tokenize theo whitespace; với mỗi token *gốc* — nếu có bất kỳ ký tự VN diacritic nào → **drop cả token**, không giữ mảnh ASCII. Pseudocode:
   ```python
   tokens = text.split()
   tokens = [tk for tk in tokens if not _VI_RE.search(tk)]
   ```
2. **Chấm lại q032/q017** thành `needs_fix` (hoặc `bad`); sửa Summary `Clean pass: 18/20, needs_fix: 2/20`. Bỏ note copy-paste, viết note thật.
3. **Thêm test trong `tests/test_translation.py`** chặn regression: assert q032 không chứa 1-2 letter ASCII fragment.

### 🟠 R2-MAJOR-A — Dedupe `or` chỉ bắt `Hanoi`, sót `Mui Ne / Hoi An / Saigon / Vietnam`

[translation.py:223](backend/utils/translation.py) hardcode `\b(Hanoi)\s+or\s+\1\b`. Verified q025 ship `"frame containing text Mui Ne or Mui Ne"` (eval [:218]). Fix: tổng quát hoá `\b([A-Z][\w\s]*?)\s+or\s+\1\b` (case-insensitive) hoặc duyệt token và dedupe pattern `X or X`.

### 🟠 R2-MAJOR-B — `extract_ocr_keywords` cue-chunk over-extract

q017 OCR ship `['Vietnam', 'Vietnamese trong bản tin']` (eval [:166]). Cue regex `_CUE_RE` capture đến punctuation; split chỉ trên `hoặc/or/,/.;` → "trong" không là delimiter nên đuôi VN dính kèm. Đồng thời [translation.py:197](backend/utils/translation.py) dùng `re.search` rồi append **cả chunk** thay vì chỉ token Title-case khớp. Fix: dùng `re.findall(r"[A-Z][\wĐđ]+(?:\s+[A-Z][\wĐđ]+)?", chunk)` để chỉ giữ token Title-case.

### 🟠 R2-MAJOR-C — Vietnamese không-dấu leak (real-world query pattern)

User search thực tế thường gõ không dấu (`xe`, `nhanh`, `nha`, `cua hang`). Vì `_PHRASES`/`_WORDS` keys đều có dấu (`xe máy`, `chạy`), input không dấu **không match** → leak nguyên token vào `query_en`. Verified trong stress-test "long-real" → `xe`, `nhanh` ASCII passthrough. Fix: hoặc thêm cặp không-dấu vào dict, hoặc normalize input bằng `unicodedata.normalize` + bỏ dấu rồi match một lượt nữa.

### 🟡 R2-MINOR

- **A — Plural disagreement:** `nhiều xe máy → many motorbike` (thiếu `s`). CLIP-OK, English-wrong.
- **B — Number "5" không map:** `có 5 chiếc xe máy đỏ → with 5 a red motorbike` ("5" không trong `_WORDS`, chỉ có "3").
- **C — Eval log note copy-paste:** 20/20 entry note giống hệt, không phản ánh thực tế từng case.
- **D — Test gap:** `tests/test_translation.py` không có case chống decomposition gibberish.
- **E — q032 variants:** `[..., 'a a vehicle s t store...']` — generic `ô tô` branch sinh variant nhân bản gibberish thêm 1 lần.

### Tổng kết Re-review #2

- BLOCKER-1 (residual VN diacritic): vẫn ✅ resolved về mặt diacritic.
- **BLOCKER-2 (eval honesty):** ❌ **regression** — q032/q017 ship gibberish stamp `pass`, Summary `20/20` factually false, note copy-paste.
- MAJOR-A/B/C: bug code thật cần fix.
- Verdict: **🔴 BLOCKED** lại cho tới khi chấm lại eval log trung thực + fix `_clean_english` token-level guard. Code path required cases vẫn OK; vấn đề là honesty + edge-case lan rộng.

**Điều kiện gỡ BLOCKED tối thiểu (lần này):**
1. Sửa `_clean_english` drop whole-token nếu có diacritic gốc (≤10 dòng code).
2. Re-run 20 entry; entry nào ra gibberish/fragment → `needs_fix` honest.
3. Sửa Summary cho khớp count thật.
4. Thêm 1 test chống decomposition pattern.

MAJOR-A/B/C nên fix luôn để khỏi vòng review thứ 3 nhưng có thể chấp nhận lùi nếu document rõ là known limitation.
