# 🔍 CODE REVIEW FINDINGS — Retrieval W2: OCR BM25 Hybrid Retrieval

## 1. Metadata

| Field | Value |
|-------|-------|
| **Reviewer** | RetrievalEngineer cross-role reviewer (Leader review buddy) |
| **Branch reviewed** | `feature/W2-retrieval-ocr-bm25-hybrid` |
| **HEAD commit** | `dcdafc8` (style: format OCR search query string) |
| **Feature commit** | `2385e5e` (feat: add OCR BM25 hybrid retrieval) + `8fceaa9` (docs handoff smoke) |
| **Base** | `origin/develop` (`a2e645a`) |
| **Ngày review** | 2026-06-01 |
| **Role** | RetrievalEngineer |
| **Tuần** | phase1 / W2 |

### Nguồn đã đọc

- `docs/VibeCode.md` (luật 200 dòng §3, line 96-98)
- `docs/TaskBrief/RetrievalEngineer/phase1/w2.md` (DoD, Task 2.2A/2.2B/2.3A/2.3B)
- `docs/TaskBrief/phase1_w2_dependency_map.md`
- `docs/Architecture/api_contract.md` (`/api/search`, `SearchResult`, `OcrMatch`, warning codes — line 60-220)
- `docs/Architecture/database_schema.md` (ocr_results / ocr_fts — line 103-142)
- `docs/ContractForAI/Leader/phase1/W2/leader_w2_ocr_api_benchmark_contract.md` (✅ APPROVED 2026-05-24 — governing contract, ownership boundaries)
- `docs/ContractForAI/RetrievalEngineer/phase1/W1/retrieval_w1_openclip_faiss_code_review_contract.md` (pattern field `Trạng thái`)
- `docs/Evaluation/experiment_log.md` (W2 entries 2026-05-28, 2026-05-30)
- Source: `backend/search/ocr_search.py`, `backend/search/hybrid_search.py`, `backend/utils/text_normalization.py`, `pipelines/build_text_index.py`, `tests/test_ocr_retrieval.py`, `backend/api/routes.py` (diff), `backend/database/schema.sql` (diff)
- Artifacts: `data/vmars.db` (real), `data/ocr/` (absent), `data/metadata/`, committed benchmark reports

---

## 2. VERDICT: 🔴 **BLOCKED**

Code chất lượng tốt, có test fixture pass, experiment log trung thực. **Nhưng** branch vi phạm ranh giới ownership của contract Leader đã approve (sửa `schema.sql` + `routes.py` của Leader), gây schema drift với `database_schema.md`, có ≥2 schema/semantic mismatch với `api_contract.md` (Major), và **chưa chứng minh được acceptance gate thật** (vector chạy mock-mode do OOM). Theo nguyên tắc "mismatch schema/literal contract/api/code là Major trở lên" và "không claim PASS khi chưa có evidence runtime hợp lệ" → **BLOCKED**, cần sửa danh sách §9 trước re-review.

> ⚠️ **Lưu ý Gate 0:** Chưa có contract Retrieval W2 **đã approve** — thư mục `docs/ContractForAI/RetrievalEngineer/phase1/W2/` hiện chỉ chứa file findings này (untracked), không có `retrieval_w2_ocr_bm25_hybrid_contract.md` với literal `Trạng thái: ... APPROVED`. DoD dòng 153 yêu cầu *"W2 contract được approve trước khi sửa code"*. Contract quản trị duy nhất cho khối OCR/hybrid là `leader_w2_ocr_api_benchmark_contract.md` (✅ APPROVED), nhưng contract đó **ủy quyền** 3 file cho Retrieval và **cấm tường minh** việc sửa schema/routes — branch đã vi phạm. Contract existence ≠ approval, và approval cho Leader ≠ phạm vi cho Retrieval sửa file Leader.

---

## 3. Bảng tóm tắt findings

| ID | Severity | Vấn đề | File |
|----|----------|--------|------|
| **P0-1** | **Blocker** | Thiếu contract Retrieval W2 **đã approve**; DoD#1 + VibeCode Bước 2 (78-92) yêu cầu contract vật lý + approve trước code | thiếu `…/W2/retrieval_w2_ocr_bm25_hybrid_contract.md` có `Trạng thái: APPROVED` |
| **P0-2** | **Blocker** | `ensure_ocr_schema()` DROP `ocr_fts` **trước** guard `--overwrite` → chạy builder lần 2 không `--overwrite` phá index FTS cũ âm thầm (verified runtime) | `build_text_index.py:174,329,331` |
| P1-1 | Major | Sửa `schema.sql` (thêm `text_unaccent` + tokenizer) — vi phạm tường minh Leader contract ("không sửa schema, normalize trong build_text_index.py") | `backend/database/schema.sql` |
| P1-2 | Major | Schema drift: `schema.sql` ≠ `database_schema.md` canonical (doc không cập nhật `text_unaccent`) | `schema.sql` vs `database_schema.md` |
| P1-3 | Major | OCR index trống → `OcrIndexUnavailable` propagate → bị gắn nhãn sai `ocr_engine_failed` (api_contract: code này nghĩa là import/call lỗi) | `ocr_search.py:243`, `hybrid_search.py:124`, `routes.py:243` |
| P1-4 | Major | `OcrMatch` evidence từ search **thiếu field `language`** so với `api_contract.md` OcrMatch (line 104) | `ocr_search.py:90-98` |
| P1-5 | Major | Sửa `backend/api/routes.py` — file Leader-owned (ownership boundary) | `routes.py:236,239` |
| P2-1 | Minor | `ocr_fts` định nghĩa trong `schema.sql` ≠ trong `build_text_index.py` (`frame_id` indexed vs `UNINDEXED`) | `schema.sql:233`, `build_text_index.py:177` |
| P2-2 | Minor | Vi phạm luật 200 dòng: `ocr_search.py` +254, `build_text_index.py` +393 | xem §6 |
| P2-3 | Minor | Commit 2 benchmark JSON ~4114 dòng (mock-mode smoke) → repo bloat + nguy cơ đọc nhầm là kết quả thật | `data/eval/reports/*.json` |
| P2-4 | Minor | DoD acceptance gate (hybrid p@10 ≥ vector p@10) chưa chứng minh thật — vector là mock (OOM), p@5/MRR còn regress | `experiment_log.md` |

---

## 4. Bảng DoD (TaskBrief/RetrievalEngineer/phase1/w2.md)

| # | DoD item | Trạng thái | Evidence |
|---|----------|-----------|----------|
| 1 | W2 contract approve trước khi sửa code | ❌ FAIL | Thiếu contract Retrieval W2 **đã approve** (không có file `…contract.md` với `Trạng thái: APPROVED`); contract Leader quản trị **cấm** sửa schema/routes — đã vi phạm (P1-1, P1-5) |
| 2 | `build_text_index.py` tạo/rebuild OCR FTS từ `data/ocr/*.json` | ⚠️ PARTIAL | Code đầy đủ (`build_text_index.py:313-376`), fixture build PASS; nhưng `data/ocr/` không tồn tại trong repo → không reproduce được trên data thật |
| 3 | `ocr_search.py` search exact/unaccent được | ✅ PASS | `tests/test_ocr_retrieval.py:116-127` PASS (UBND/ubnd/uy ban/phở/pho/Đà Nẵng/da nang/VinFast + scope) |
| 4 | Hybrid v0 trả `channel_scores` + OCR evidence | ✅ PASS | `hybrid_search.py:74,135`; `test_hybrid_preserves_ocr_scores_and_evidence` PASS |
| 5 | Hybrid dùng `query_en` cho vector, `ocr_keywords`/raw VI cho OCR | ✅ PASS | `hybrid_search.py:14-40` `_pick_vector_query`/`_pick_ocr_keywords` |
| 6 | Scoped OCR/hybrid không trả result ngoài `video_ids` | ✅ PASS | `ocr_search.py:141-145` SQL `fr.video_id IN (...)`; test line 127 trả `[]` |
| 7 | Ablation vector_only vs ocr_only vs hybrid gửi Leader | ⚠️ PARTIAL | Có 2 report (vector-only + hybrid) trong `experiment_log.md`; thiếu ocr_only; vector là **mock** |
| 8 | ≥20 verified query: hybrid không thấp hơn vector p@10; nếu thấp ghi regression + không bật OCR mặc định | ⚠️ PARTIAL | 60 query chạy; p@10 0.0107 = 0.0107 (tie); **p@5 -0.0071, MRR -0.0297 regress**; nhưng vector mock → gate vô hiệu cho claim thật. Log có ghi regression/blocker (trung thực). Chưa xác nhận `use_ocr` default state |
| 9 | Edge-case test tiếng Việt có dấu/unaccent | ⚠️ PARTIAL | Có UBND/phở/pho/Đà Nẵng/da nang/VinFast (`:116-127`), **nhưng thiếu assertion `"Phưòng"`/`"phường"`** mà taskbrief:122 yêu cầu match qua text_unaccent/fuzzy |
| 10 | Code trên nhánh `feature/W2-retrieval-ocr-bm25-hybrid` | ✅ PASS | HEAD `dcdafc8` |

---

## 5. Bảng Contract Acceptance (Leader W2 OCR API + Benchmark — governing, ✅ APPROVED)

> Branch Retrieval phải tôn trọng OWNERSHIP BOUNDARIES của contract này (line 357-368) và Risk Group B (line 184).

| Acceptance / Boundary | Trạng thái | Evidence |
|-----------------------|-----------|----------|
| `backend/search/hybrid_search.py` — Retrieval viết toàn bộ | ✅ | File mới, 132 dòng |
| `backend/search/ocr_search.py` — Retrieval viết | ✅ | File mới, 254 dòng |
| `pipelines/build_text_index.py` — Retrieval viết | ✅ | File mới, 393 dòng |
| Schema `ocr_results` **KHÔNG bị sửa** (contract line 184, 379) | ❌ VIOLATED | `schema.sql` +`text_unaccent` col + FTS col + tokenizer (commit `2385e5e`) |
| "Nếu cần unaccent → normalize trong `build_text_index.py`, **không sửa schema**" (line 184) | ❌ VIOLATED | Đã sửa cả `schema.sql` lẫn `build_text_index.py` |
| `backend/api/routes.py` — Leader owns, Retrieval KHÔNG sửa (line 367) | ❌ VIOLATED | `routes.py:236,239` sửa trong commit `2385e5e` |
| Import-guard dispatch + fallback warning đúng nghĩa (line 46: lỗi import/call → `ocr_engine_failed`, KHÔNG che data-missing) | ❌ VIOLATED | OCR index trống bị gắn `ocr_engine_failed` thay vì data-not-available (P1-3) |
| `VectorSearchEngine` interface không bị sửa | ✅ | `engine.py` không trong diff |

---

## 6. Bảng luật 200 dòng (VibeCode.md §3, line 96-98)

> "Nghiêm cấm AI nhồi/sửa/ghi đè **một file duy nhất vượt quá 200 dòng code/lần**."

| File | +add | -del | Loại | Verdict |
|------|------|------|------|---------|
| `backend/search/ocr_search.py` | 254 | 0 | source | ❌ VI PHẠM (>200) |
| `pipelines/build_text_index.py` | 393 | 0 | source | ❌ VI PHẠM (>200) |
| `backend/search/hybrid_search.py` | 132 | 0 | source | ✅ OK |
| `backend/utils/text_normalization.py` | 52 | 0 | source | ✅ OK |
| `tests/test_ocr_retrieval.py` | 163 | 0 | test | ✅ OK |
| `backend/api/routes.py` | 2 | 1 | source (Leader-owned) | ✅ size OK (ownership P1-5) |
| `backend/database/schema.sql` | 4 | 1 | schema (Leader-owned) | ✅ size OK (ownership P1-1) |
| `data/eval/reports/benchmark_report_20260530_210653.json` | 1967 | 0 | generated data | ⚠️ bloat (P2-3) |
| `data/eval/reports/benchmark_report_20260530_210916.json` | 2147 | 0 | generated data | ⚠️ bloat (P2-3) |

→ 2 file source vi phạm hard limit 200 dòng/lần. Cần ghi nhận / tách commit theo rule repo.

---

## 7. Findings chi tiết

### 🔴 P0-1 (Blocker) — Không có contract Retrieval W2 đã approve

- **file:line:** Thư mục `docs/ContractForAI/RetrievalEngineer/phase1/W2/` chỉ có file findings này (untracked) — **không có** contract file (`retrieval_w2_ocr_bm25_hybrid_contract.md`) chứa literal `Trạng thái: ... APPROVED`. (W1 có contract; W2 thì không.)
- **Đối chiếu:** `docs/VibeCode.md` **Bước 2** (lines 78-92 — contract vật lý + chờ approve trước code; lưu ý §3/Bước 3 là luật 200 dòng, không phải nguồn cho finding này); `w2.md:153` DoD#1 ("W2 contract được approve trước khi sửa code").
- **Vấn đề:** Code đã ship (commit `2385e5e`) mà không có contract Retrieval W2 với literal `Trạng thái:`. Contract Leader quản trị có approve nhưng cấm Retrieval sửa schema/routes — không thay thế được contract Retrieval.
- **Fix yêu cầu:** Tạo contract W2 đúng, có literal `Trạng thái:` đã approve, trước khi giữ code.
- **Verify:** `Select-String -Path docs/ContractForAI/RetrievalEngineer/phase1/W2/*.md -Pattern 'Trạng thái:'` trả về dòng approve.

### 🔴 P0-2 (Blocker) — `ensure_ocr_schema()` phá `ocr_fts` trước guard `--overwrite`

- **file:line:** `build_text_index.py:174` (`DROP TABLE IF EXISTS ocr_fts` trong `ensure_ocr_schema`), gọi ở `:329` — **trước** guard `:331-333` (`if has_existing_ocr(...): if not overwrite: raise SystemExit`).
- **Runtime evidence (repro thật):**
  ```
  BUILD #1 (overwrite=True):  ocr_results=1  ocr_fts MATCH 'ubnd' -> 1 hit
  BUILD #2 (overwrite=False): SystemExit "OCR rows already exist; rerun with --overwrite"
  after #2:                   ocr_results=1   ocr_fts COUNT(*)=1   BUT  FTS MATCH 'ubnd' -> 0 hits   ← index đã rỗng
  ```
- **Đối chiếu:** `w2.md:49` — *"Không overwrite DB/index cũ nếu chưa có backup/version hoặc `--overwrite` rõ ràng"*.
- **Vấn đề:** Chạy lại builder không `--overwrite` (người dùng tưởng an toàn/no-op) đã `DROP`+recreate `ocr_fts` rỗng; `rebuild_fts` (`:366`) không kịp chạy vì SystemExit raise trước. Kết quả: rows OCR còn nhưng FTS index trống → OCR FTS search hỏng (rớt xuống LIKE hoặc rỗng) **âm thầm**.
- **Vì sao nghiêm trọng — cơ chế "bẫy thầm lặng":** `ocr_fts` là **external-content table** (`content=ocr_results`). Với loại này `SELECT COUNT(*) FROM ocr_fts` **không** đếm số entry đã index mà proxy sang bảng nội dung `ocr_results`. Nên sau khi `DROP`+`CREATE` mà chưa chạy `INSERT INTO ocr_fts(ocr_fts) VALUES('rebuild')`, shadow tables (`ocr_fts_data`...) rỗng → `MATCH` trả 0, **nhưng** `COUNT(*)` vẫn hiện số dòng như cũ (xem repro: `COUNT(*)=1` mà `MATCH=0`). Người vận hành nhìn COUNT tưởng index còn nguyên → mất dữ liệu index không có tín hiệu lỗi nào. Reviewer/CI chạy builder để "kiểm tra" trên DB đã có OCR sẽ vô tình phá index production-like, và `SystemExit` càng củng cố cảm giác "no-op an toàn".
- **Fix yêu cầu:** Di chuyển check `has_existing_ocr`/`--overwrite` **lên trước** `ensure_ocr_schema()`; chỉ DROP/recreate FTS sau khi đã qua policy overwrite/version. `DROP TABLE IF EXISTS ocr_fts` chỉ chạy trong nhánh overwrite.
- **Verify:** Repro lại — build lần 2 không `--overwrite` phải SystemExit **và** `FTS MATCH 'ubnd'` vẫn trả hit như trước.

### 🟠 P1-1 (Major) — Sửa `schema.sql` vi phạm tường minh Leader contract

- **file:line:** `backend/database/schema.sql:55` (`text_unaccent TEXT`), `:236-239` (`text_unaccent` FTS col + `tokenize='unicode61 remove_diacritics 2'`)
- **Đối chiếu:** Leader contract line 184 — *"Nếu cần unaccent → Retrieval normalize trong `build_text_index.py`, **không sửa schema**"*; acceptance line 379 — *"Schema `ocr_results` **không bị sửa** — verified khớp database_schema.md (12 cột)"*. Ownership line 363: `build_text_index.py` thuộc Retrieval, schema thuộc Leader/DB contract.
- **Vấn đề:** Commit `2385e5e` (Retrieval) sửa trực tiếp `schema.sql` — file đã được Leader verify & khóa.
- **Vì sao nghiêm trọng:** Vi phạm ranh giới ownership của contract đã approve; hai người cùng sửa một schema-of-record gây race & drift; `build_text_index.py:168-187 ensure_ocr_schema()` **đã** tự migrate runtime (ALTER + DROP/CREATE), nên sửa `schema.sql` vừa thừa vừa tạo drift (P1-2).
- **Fix yêu cầu:** Revert thay đổi trong `schema.sql`, để toàn bộ migration trong `ensure_ocr_schema()`; HOẶC mở contract DB/schema riêng với Leader để cập nhật đồng bộ `schema.sql` + `database_schema.md` + sign-off trước khi giữ.
- **Verify sau fix:** `git diff origin/develop...HEAD -- backend/database/schema.sql` trống (hoặc) `schema.sql` ≡ `database_schema.md` + có contract approve kèm.

### 🟠 P1-2 (Major) — Schema drift: `schema.sql` ≠ `database_schema.md`

- **file:line:** `database_schema.md:106-135` (canonical: ocr_results không có `text_unaccent`; `ocr_fts(frame_id, text_normalized)`) vs `schema.sql:55,236-239` (đã thêm `text_unaccent`).
- **Vấn đề:** Sau nhánh này tồn tại **ba** định nghĩa schema khác nhau, mỗi entry-point tạo một DB khác: `schema.sql` (CREATE TABLE: có `text_unaccent`, `ocr_fts.frame_id` indexed) ≠ `ensure_ocr_schema()` (ALTER+DROP/CREATE: có `text_unaccent`, `frame_id UNINDEXED`) ≠ `database_schema.md` canonical (**không** có `text_unaccent`). Trên develop trước đó `schema.sql ≡ database_schema.md` — drift do nhánh Retrieval tạo ra.
- **Vì sao nghiêm trọng — kịch bản crash có điều kiện (đã verify):** Đây không phải "doc lạc hậu vô hại". **Khi** DB được dựng theo `database_schema.md`/schema cũ (thiếu cột `text_unaccent`) **và** OCR search rơi vào nhánh **LIKE fallback** (`_search_like`, kích hoạt khi FTS lỗi — vd hệ quả của P0-2), thì `ocr_search.py:200`:
  ```sql
  LOWER(COALESCE(o.text_unaccent, '')) LIKE ?
  ```
  ném `sqlite3.OperationalError: no such column: o.text_unaccent` — **LIKE fallback sập hoàn toàn**, không chỉ "unaccent rỗng". (Verify bằng SQLite in-memory: bảng không có cột → `COALESCE` trên cột không tồn tại vẫn lỗi `no such column`, vì giải tên cột xảy ra trước khi `COALESCE` chạy.) Lưu ý phạm vi: query đi qua **FTS path** trên DB có cột thì **không** crash — crash chỉ xảy ra ở điều kiện kép nêu trên. Hai lỗi P0-2 + P1-2 do đó cộng hưởng: FTS bị phá *và* đường an toàn LIKE cũng chết trên DB dựng theo doc.
- **Fix yêu cầu:** Đồng bộ canonical doc nếu giữ cột; hoặc bỏ sửa `schema.sql` và để doc + ensure_ocr_schema là cặp nhất quán. Cân nhắc cho `_search_like` chịu lỗi cột thiếu (guard `PRAGMA table_info`) để fallback không sập.
- **Verify:** Diff 3 nguồn (`database_schema.md`, `schema.sql`, `ensure_ocr_schema`) khớp cột & tokenizer; dựng DB theo canonical doc rồi ép LIKE fallback → không `no such column`.

### 🟠 P1-3 (Major) — OCR index trống bị báo `ocr_engine_failed` (sai semantics + mất vector results)

- **file:line:** `ocr_search.py:242-243` (`raise OcrIndexUnavailable` khi `ocr_results` rỗng) → `hybrid_search.py:124` (`search_ocr(...)` không bắt) → `routes.py:241-243` (`except Exception` → `_append_warning(search_warnings,"ocr_engine_failed")`).
- **Runtime evidence:**
  ```
  $ python -c "...settings.db_path='data/vmars.db'; hybrid_search(query='UBND',ocr_keywords=['UBND'],...)"
  hybrid_search RAISED OcrIndexUnavailable: ocr_results is empty; run pipelines/build_text_index.py
  ```
  (DB thật hiện có `ocr_results` count = 0)
- **Đối chiếu:** `api_contract.md:208-209` — `ocr_engine_not_available` = module chưa tồn tại; `ocr_engine_failed` = *"hybrid module tồn tại nhưng import/call lỗi"*. Leader contract line 46 cấm che data-missing thành engine error. TaskBrief 2.3A.6: *"Không chạy OCR nếu OCR index chưa sẵn; ghi warning"* (đúng nghĩa).
- **Vấn đề:** State phổ biến nhất hiện tại (OCR chưa import) bị phân loại là *engine failure*. Ngoài ra exception ném ra **giữa** hybrid làm vector_results đã tính trong `hybrid_search:117` bị vứt, routes phải tính lại vector-only (lãng phí) thay vì merge graceful.
- **Vì sao nghiêm trọng:** Sai warning code → benchmark/telemetry/UI hiểu nhầm "engine hỏng" khi chỉ là thiếu data; ngược lại che lỗi engine thật khi index thiếu. Vi phạm api_contract literal.
- **Fix yêu cầu:** `hybrid_search` bắt `OcrIndexUnavailable` → tiếp tục với vector_results + emit warning data-availability (vd. `ocr_data_not_available`) qua channel report; thêm warning code này vào `api_contract.md` §error nếu chưa có. Không để empty-index nhảy vào nhánh `ocr_engine_failed`.
- **Verify:** Smoke với DB rỗng `use_ocr=true` → response vector-only + warning `ocr_data_not_available` (không phải `ocr_engine_failed`); response vẫn có vector results.

### 🟠 P1-4 (Major) — `OcrMatch` từ search thiếu field `language`

- **file:line:** `ocr_search.py:90-98` `_row_to_evidence` trả `{text, normalized, bbox, confidence, matched_terms}` — **thiếu `language`**.
- **Đối chiếu:** `api_contract.md:96-106` OcrMatch schema có `"language": "vi"`. `/api/frame` (Leader) trả đủ `language` (contract A2 line 124). → search evidence và frame evidence **không đồng schema**.
- **Vấn đề:** OcrMatch trong `/api/search` (qua hybrid → `evidence.ocr_matches`) khác OcrMatch trong `/api/frame`. Mismatch literal với api_contract.
- **Lưu ý cân bằng:** TaskBrief "OCR evidence contract tối thiểu" (w2.md:72-82) **không** liệt kê `language` → có tension taskbrief-minimal vs api_contract. Nhưng theo nguyên tắc review, mismatch với `api_contract.md` là Major trừ khi chứng minh harmless — chưa có evidence UI bỏ qua `language` ở search path.
- **Fix yêu cầu:** Thêm `"language": row["language"]` vào `_row_to_evidence`; SELECT thêm `o.language` trong `_search_fts`/`_search_like`. Hoặc Leader xác nhận bằng văn bản rằng `language` optional ở search path và cập nhật api_contract note (giống note `matched_terms` line 113).
- **Verify:** Grep `language` trong OcrMatch trả từ `/api/search`; so khớp 1-1 với `api_contract.md` OcrMatch.

### 🟠 P1-5 (Major) — Sửa `backend/api/routes.py` (Leader-owned)

- **file:line:** `routes.py:236` (`"vector_engine": engine`), `:239` (`models_used.append("ocr_bm25")` → `_append_warning(models_used,"ocr_bm25")`), commit `2385e5e`.
- **Đối chiếu:** Leader contract ownership line 367: `backend/api/routes.py` | Leader ✅ | Retrieval KHÔNG sửa.
- **Vấn đề:** Retrieval sửa dispatch của Leader để truyền `vector_engine` cho `hybrid_search`. Thay đổi *về mặt chức năng hợp lý/cần thiết* (tránh double-load engine; dedup model marker) nhưng **xuyên ranh giới ownership** mà không có dispatch-change contract từ Leader.
- **Vì sao nghiêm trọng:** Quy trình: thay đổi interface tích hợp (signature `hybrid_search(..., vector_engine=)`) phải đi qua Leader's dispatch contract, không tự sửa file Leader. Rủi ro merge-conflict/regression ngoài tầm review của owner.
- **Fix yêu cầu:** Tách thay đổi `routes.py` thành đề xuất cho Leader (hoặc contract dispatch-update) để Leader merge; Retrieval giữ `hybrid_search` chấp nhận `vector_engine` optional (đã có) nhưng không tự commit vào file Leader.
- **Verify:** `git diff origin/develop...HEAD -- backend/api/routes.py` thuộc commit của Leader, hoặc kèm contract approve.

### 🟡 P2-1 (Minor) — `ocr_fts` định nghĩa phân kỳ giữa schema.sql và builder

- **file:line:** `schema.sql:233-240` (`frame_id, text_normalized, text_unaccent, content=ocr_results, content_rowid=id`) vs `build_text_index.py:177-185` (`frame_id UNINDEXED, ..., content='ocr_results', content_rowid='id'`).
- **Vấn đề:** `frame_id` indexed (schema.sql) vs `UNINDEXED` (builder). `UNINDEXED` nghĩa là cột được lưu nhưng không đưa vào full-text index; bản indexed thì `frame_id` **có thể** làm `MATCH` hit theo token tách từ `frame_id` (vd `video_001_f0000`) ngoài ý đồ — tùy cách tokenizer tách token. Bản builder (UNINDEXED) đúng ý đồ (chỉ search text). Vì `ensure_ocr_schema` DROP/CREATE nên runtime hiện dùng bản builder, làm bản schema.sql vừa vô dụng vừa gây nhầm; DB nào dựng từ schema.sql sẽ có hành vi MATCH khác.
- **Fix:** Thống nhất một định nghĩa duy nhất (khuyến nghị chỉ giữ trong builder + revert schema.sql per P1-1).
- **Verify:** `SELECT sql FROM sqlite_master WHERE name='ocr_fts'` sau build khớp nguồn canonical.

### 🟡 P2-2 (Minor) — Vi phạm luật 200 dòng

- `ocr_search.py` +254, `build_text_index.py` +393 (xem §6). File khởi tạo lớn vượt giới hạn anti-hallucination repo.
- **Fix:** Ghi nhận ngoại lệ có lý do, hoặc tách module (vd. tách FTS query builder / LIKE fallback). Theo dõi để re-review không ghi đè >200 dòng/lần.

### 🟡 P2-3 (Minor) — Commit benchmark JSON mock-mode (~4114 dòng)

- **file:** `data/eval/reports/benchmark_report_20260530_210653.json` (1967), `..._210916.json` (2147).
- **Evidence:** cả hai `models_used=['mock']`/`['mock','ocr_bm25']` → smoke mock, không phải real OpenCLIP.
- **Vấn đề:** Bloat repo + nguy cơ đọc nhầm là kết quả quality thật.
- **Fix:** Gitignore `data/eval/reports/` (giống pattern `*.db`) hoặc xóa khỏi commit; chỉ giữ tham chiếu trong `experiment_log.md`.

### 🟡 P2-4 (Minor) — Acceptance gate chưa chứng minh thật (vector mock + regress)

- **Evidence (`experiment_log.md` 2026-05-30 + report metrics):** p@5 0.0214→0.0143 (-0.0071), p@10 0.0107→0.0107 (tie), MRR 0.1071→0.0774 (-0.0297); blocker `real_openclip_oom` (ViT-L-14 OOM → vector mock).
- **Đối chiếu DoD line 160/111:** gate `hybrid p@10 ≥ vector p@10` chỉ có nghĩa khi vector là **real**. Đây là mock → gate vô hiệu cho claim. Log ghi rõ "not a real W2 quality pass" → **trung thực, không bị tính là claim sai**, nhưng DoD chưa đạt.
- **Fix:** Chạy lại trên máy đủ RAM/GPU với real OpenCLIP + OCR đã import + `ground_truth_w2_verified.jsonl`, báo lại 3 cấu hình (vector_only / ocr_only / hybrid).
- **Verify:** Report mới `models_used` chứa `openclip` (không `mock`); so p@10 hybrid ≥ vector.

---

## 8. Cross-check Dependency Map

| Hướng | Dependency | Trạng thái | Evidence |
|-------|-----------|-----------|----------|
| **Input** | Multimedia OCR artifact `data/ocr/*.json` | ❌ ABSENT trong repo | `ls data/ocr` → No such file or directory. Log 05-30 cho biết import thủ công từ `E:/Downloads/ocr.zip` (896 records, 533 frames, 13/15 video; video_009/010 = 0; 617 error lines) — **local-only, không tái lập được** |
| **Input** | DB schema/init (Leader) | ⚠️ | `data/vmars.db` thật: ocr_results = 0 rows, **chưa có** `text_unaccent`, ocr_fts bản cũ. Branch dựa vào `ensure_ocr_schema` migrate runtime |
| **Input** | LLM `query_en`/`ocr_keywords` | ✅ optional | `hybrid_search.py:14-40` fallback raw query; `routes.py` `query_plan` warning `translation_not_available` |
| **Output** | Backend/API `/api/search` hybrid dispatch | ⚠️ | Hoạt động khi OCR có data (log: `models_used=['mock','ocr_bm25']`); nhưng empty-index → `ocr_engine_failed` sai (P1-3) |
| **Output** | UI/API `OcrMatch` evidence | ❌ | Thiếu `language` (P1-4); bbox `[x,y,w,h]` đúng (`ocr_search.py:86-87`); `matched_terms` đúng |
| **Output** | Leader benchmark `--use-ocr` | ✅ | Report phân biệt hybrid/fallback qua `hybrid_used_count`/`fallback_count`/`ocr_engine_*_count` |

---

## 9. Danh sách PHẢI SỬA trước re-review

0. **[P0-1]** Tạo contract Retrieval W2 có literal `Trạng thái:` đã approve trước khi giữ code.
0b. **[P0-2]** Chuyển guard `--overwrite` lên trước `ensure_ocr_schema()`; chỉ DROP/recreate `ocr_fts` trong nhánh overwrite. Repro: build lần 2 không cờ phải giữ nguyên FTS.
0c. **[DoD#9]** Thêm assertion test `"Phưòng"`/`"phường"` (taskbrief:122).
1. **[P1-1/P1-2]** Revert `schema.sql` (để migration trong `ensure_ocr_schema`), HOẶC cập nhật đồng bộ `schema.sql` + `database_schema.md` qua contract DB-schema có Leader approve. Hết drift 3 nguồn.
2. **[P1-3]** `hybrid_search` bắt `OcrIndexUnavailable` → giữ vector results + warning data-availability (vd `ocr_data_not_available`), bổ sung code này vào `api_contract.md`. Không nhảy vào `ocr_engine_failed`.
3. **[P1-4]** Thêm `language` vào OcrMatch evidence của search (hoặc Leader ký xác nhận optional + cập nhật note api_contract).
4. **[P1-5]** Đưa thay đổi `routes.py` về phía Leader (contract dispatch-update); Retrieval không commit vào file Leader-owned.
5. **[P2-4]** Chạy lại benchmark real OpenCLIP (không mock) + OCR imported, báo 3 cấu hình; xác nhận gate p@10.
6. **[P2-3]** Gỡ/gitignore 2 benchmark JSON mock khỏi commit.
7. **[P2-1/P2-2]** Thống nhất định nghĩa `ocr_fts`; ghi nhận/giảm thiểu vi phạm luật 200 dòng.

---

## 9b. ĐỀ XUẤT XỬ LÝ CHI TIẾT (per-finding remediation)

> Mỗi mục: owner · effort · cách sửa (code/lệnh) · verify. Thứ tự ưu tiên: P0 → P1 → P2.

### 🔴 P0-1 — Tạo contract Retrieval W2 đã approve
- **Owner:** Retrieval (soạn) + Leader (approve) · **Effort:** 0.25 ngày
- **Cách sửa:** Tạo `docs/ContractForAI/RetrievalEngineer/phase1/W2/retrieval_w2_ocr_bm25_hybrid_contract.md` theo mẫu W1, có header literal:
  ```markdown
  > **Trạng thái:** ⏳ CHỜ APPROVE   →  (sau khi Leader duyệt) ✅ APPROVED (2026-06-0X)
  ```
  Nội dung tối thiểu: scope file sở hữu (ocr_search/hybrid_search/build_text_index), điểm tích hợp routes/schema (ai sửa), acceptance, ownership boundaries. Phần sửa `schema.sql`/`routes.py` phải được Leader ký trong contract này hoặc gỡ bỏ (xem P1-1, P1-5).
- **Verify:** `Select-String -Path docs/ContractForAI/RetrievalEngineer/phase1/W2/*.md -Pattern 'Trạng thái:.*APPROVED'`

### 🔴 P0-2 — Đảo guard `--overwrite` lên trước khi mutate schema/FTS
- **Owner:** Retrieval · **Effort:** 0.25 ngày
- **Cách sửa:** Trong `build_text_index.py:build_text_index()`, di chuyển kiểm tra overwrite lên **trước** `ensure_ocr_schema()`. Chỉ DROP/recreate `ocr_fts` khi thực sự rebuild.
  ```python
  conn = init_database(db_path)
  try:
      frame_lookup = insert_metadata(conn, metadata_dir)

      # GUARD trước mọi thao tác phá hủy schema/index
      if has_existing_ocr(conn) and not overwrite:
          raise SystemExit("OCR rows already exist; rerun with --overwrite to rebuild")

      ensure_ocr_schema(conn)            # giờ chỉ chạy khi fresh hoặc overwrite

      if has_existing_ocr(conn):         # đã chắc chắn overwrite=True
          conn.execute("DELETE FROM ocr_results")
          conn.commit()
  ```
  *(Khuyến nghị thêm:* tách `ensure_ocr_schema` thành `_ensure_columns()` không phá hủy — luôn chạy `ALTER ... ADD COLUMN text_unaccent` idempotent — và `_rebuild_fts_table()` phá hủy — chỉ gọi trong nhánh overwrite.)
- **Verify:** Repro 2 lần:
  ```
  build #1 overwrite=True  → FTS MATCH 'ubnd' = 1 hit
  build #2 overwrite=False → SystemExit  AND  FTS MATCH 'ubnd' vẫn = 1 hit
  ```

### 🟠 P1-1 / P1-2 — Schema.sql ownership + drift vs database_schema.md
- **Owner:** Leader (DB-schema) + Retrieval (đề xuất) · **Effort:** 0.25 ngày
- **Cách sửa (chọn 1):**
  - **(A) Khuyến nghị:** Revert thay đổi trong `schema.sql`, để toàn bộ migration trong `build_text_index.py`. *Lưu ý:* `ensure_ocr_schema` hiện **chưa** idempotent (đang `DROP TABLE IF EXISTS ocr_fts` — phá hủy); chỉ sau khi tách `_ensure_columns()` (ALTER ADD COLUMN, idempotent) và `_rebuild_fts_table()` (DROP/CREATE, chỉ chạy khi overwrite — xem P0-2) thì phần migration mới idempotent/an toàn.
    ```
    git checkout origin/develop -- backend/database/schema.sql
    ```
  - **(B) Nếu muốn giữ trong schema canonical:** mở contract DB-schema, cập nhật **đồng bộ** cả 3 nguồn cho khớp 1-1 (cùng cột `text_unaccent`, cùng định nghĩa `ocr_fts`, cùng tokenizer):
    - `docs/Architecture/database_schema.md:106-135`
    - `backend/database/schema.sql:50-63, 233-240`
    - `build_text_index.py:ensure_ocr_schema`
    + Leader approve.
- **Verify:** Diff 3 nguồn khớp cột & tokenizer; `git diff origin/develop...HEAD -- backend/database/schema.sql` trống (phương án A) hoặc kèm contract approve (phương án B).

### 🟠 P1-3 — Empty OCR index không được gán nhãn `ocr_engine_failed`
- **Owner:** Retrieval (hybrid) + Leader (api_contract + routes warning) · **Effort:** 0.5 ngày
- **Cách sửa:**
  1. `hybrid_search.py`: bắt `OcrIndexUnavailable`, tiếp tục với vector results, đẩy warning qua sink:
     ```python
     from backend.search.ocr_search import OcrIndexUnavailable, search_ocr
     def hybrid_search(..., warnings: list[str] | None = None) -> list[dict]:
         ...
         try:
             ocr_results = search_ocr(keywords, search_k, video_ids=video_ids) if keywords else []
         except OcrIndexUnavailable:
             ocr_results = []
             if warnings is not None and "ocr_data_not_available" not in warnings:
                 warnings.append("ocr_data_not_available")
     ```
  2. `routes.py::_dispatch_hybrid`: truyền `search_warnings` vào kwargs (`"warnings": search_warnings`) để hybrid điền; chỉ giữ `ocr_engine_failed` cho exception **khác** OcrIndexUnavailable.
  3. `api_contract.md` §error codes: bổ sung `ocr_data_not_available` cho `/api/search` (hiện chỉ định nghĩa cho `/api/frame`).
- **Verify:** Smoke DB rỗng `use_ocr=true` → `meta.warnings` **chứa** `ocr_data_not_available` và **không chứa** `ocr_engine_failed`, response vẫn có vector results. *(Lưu ý: nếu request thiếu `query_en`/`query_variants_en`, warnings có thể còn `translation_not_available` — đừng assert exact list. Muốn assert chính xác `== ["ocr_data_not_available"]` thì request verify phải có sẵn `query_en`.)*

### 🟠 P1-4 — Bổ sung `language` vào OcrMatch của search
- **Owner:** Retrieval · **Effort:** 0.25 ngày
- **Cách sửa:** Thêm `o.language` vào SELECT của `_search_fts`/`_search_like`, rồi:
  ```python
  def _row_to_evidence(row, terms):
      return {
          "text": row["text_raw"],
          "normalized": row["text_normalized"],
          "bbox": _bbox_from_row(row),
          "confidence": row["confidence"],
          "language": row["language"],           # + thêm
          "matched_terms": _matched_terms(row["text_raw"], terms),
      }
  ```
  Thêm test khẳng định `evidence.ocr_matches[0]["language"] == "vi"`.
- **Verify:** `/api/search` (use_ocr=true) → `data.results[0].evidence.ocr_matches[0].language == "vi"`; khớp `api_contract.md:104`.

### 🟠 P1-5 — Trả `routes.py` về phía Leader
- **Owner:** Leader · **Effort:** 0.1 ngày
- **Cách sửa:** Tách 2 dòng thay đổi (`"vector_engine": engine`, `_append_warning(models_used,...)`) thành đề xuất/PR cho Leader merge vào dispatch của Leader, hoặc ghi vào contract dispatch-update (P0-1) để Leader ký. `hybrid_search` giữ `vector_engine` optional (đã có) nên không vỡ nếu Leader chưa truyền.
- **Verify:** `git log -- backend/api/routes.py` cho thấy thay đổi thuộc commit Leader hoặc kèm contract approve.

### 🟡 P2-1 — Thống nhất định nghĩa `ocr_fts`
- **Owner:** Retrieval · **Effort:** 0.1 ngày
- **Cách sửa:** Chọn một định nghĩa chuẩn (khuyến nghị bản builder: `frame_id UNINDEXED`), đồng bộ với phương án P1-1. Tránh 2 định nghĩa khác `frame_id` indexed/UNINDEXED.
- **Verify:** `SELECT sql FROM sqlite_master WHERE name='ocr_fts'` sau build khớp nguồn canonical đã chọn.

### 🟡 P2-2 — Luật 200 dòng
- **Owner:** Retrieval · **Effort:** 0.25–0.5 ngày — **cần xử lý hoặc có exception được approve** (VibeCode §3 là hard rule, không phải tùy chọn; severity Minor chỉ phản ánh rủi ro thấp, không miễn tuân thủ)
- **Cách sửa:** Tách `ocr_search.py` (FTS builder / LIKE fallback) và `build_text_index.py` (loader / schema / writer) thành module nhỏ hơn; hoặc ghi nhận ngoại lệ có lý do nếu repo cho phép file khởi tạo lớn.
- **Verify:** `git diff --numstat` mỗi file ≤200, hoặc có ghi chú ngoại lệ được duyệt.

### 🟡 P2-3 — Gỡ benchmark JSON mock khỏi commit
- **Owner:** Retrieval · **Effort:** 0.1 ngày
- **Cách sửa:**
  ```
  git rm --cached data/eval/reports/benchmark_report_20260530_210653.json data/eval/reports/benchmark_report_20260530_210916.json
  ```
  **Chỉ gỡ 2 file mock mới**, KHÔNG blanket-ignore cả thư mục: `data/eval/reports/` đang track có chủ ý các report W1 cũ (`benchmark_report_20260518_194524.json`, `benchmark_report_20260522_161557.json`, `human_review_top10_20260522.csv`). Nếu muốn ignore, dùng pattern hẹp (vd `data/eval/reports/benchmark_report_2026053*_2109*.json`) hoặc bỏ qua. Giữ tham chiếu kết quả trong `experiment_log.md`.
- **Verify:** `git ls-files --error-unmatch data/eval/reports/benchmark_report_20260530_210653.json data/eval/reports/benchmark_report_20260530_210916.json` phải **fail** (2 file mock đã untracked); các report W1 cũ vẫn còn trong `git ls-files data/eval/reports`.

### 🟡 P2-4 — Chạy lại benchmark real (không mock) + bổ sung ocr_only
- **Owner:** Retrieval + Leader · **Effort:** 0.5 ngày (cần máy đủ RAM/GPU)
- **Cách sửa:** Import OCR reproducible (xem **§8 — Input Multimedia OCR artifact**: hiện `data/ocr/` vắng, OCR 896-record từng import local từ `E:/Downloads/ocr.zip` ngoài repo → cần đưa sample/manifest reproducible, build index versioned), chạy 3 cấu hình `vector_only` / `ocr_only` / `hybrid` real OpenCLIP trên `ground_truth_w2_verified.jsonl`, báo p@5/p@10/recall@20/MRR.
- **Verify:** Report mới `models_used` chứa `openclip` (không `mock`); gate `hybrid p@10 ≥ vector_only p@10` được kiểm trên số liệu real.

---

### Phụ lục — Lệnh gate đã chạy & kết quả

```
git log --oneline origin/develop..HEAD        → 3 commits (2385e5e feat, 8fceaa9 docs, dcdafc8 style)
git diff --check origin/develop...HEAD         → clean (exit 0)
ruff check <changed files>                     → All checks passed!
python -m compileall <changed files>           → exit 0
python -m pytest tests/test_ocr_retrieval.py   → 2 passed (exact/unaccent/scope + hybrid evidence)
ls data/ocr                                    → No such file or directory  (input artifact absent)
sqlite PRAGMA table_info(ocr_results)@vmars.db → 12 cols, KHÔNG có text_unaccent; ocr_results count = 0
hybrid_search() trên DB rỗng                   → RAISED OcrIndexUnavailable (→ routes ocr_engine_failed)  [P1-3]
benchmark_report_*.json models_used            → ['mock'] / ['mock','ocr_bm25']  (mock vector)  [P2-3/P2-4]
```
