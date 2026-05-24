# CONTRACT REVIEW - Leader W2 OCR API + Benchmark

> **Role:** Leader / System Architect  
> **Tuần:** W2 - Phase 1  
> **Nhánh review:** `feature/W2-leader-ocr-api-benchmark`  
> **Commit review:** `72e4d76 feat(leader): W2 OCR API dispatch + benchmark --use-ocr + contract`  
> **Ngày review:** 2026-05-24  
> **Trạng thái:** APPROVED + IMPLEMENTED SOURCE FIXES - RUNTIME BENCHMARK PENDING  
> **Loại contract:** Review/bugfix contract, tạo sau implement để ghi lỗi và hướng xử lý  

---

## 1. Phạm vi review

Review đối chiếu với:

- `docs/VibeCode.md`
- `docs/TaskBrief/Leader/phase1/w2.md`
- `docs/TaskBrief/RetrievalEngineer/phase1/w2.md`
- `docs/TaskBrief/LLMEngineer/phase1/w2.md`
- `docs/TaskBrief/UIEngineer/phase1/w2.md`
- `docs/TaskBrief/phase1_w2_dependency_map.md`
- `docs/Architecture/api_contract.md`
- `docs/Architecture/database_schema.md`
- Contract implement: `docs/ContractForAI/Leader/phase1/W2/leader_w2_ocr_api_benchmark_contract.md`
- Code diff W2 Leader:
  - `backend/api/routes.py`
  - `scripts/benchmark.py`

Không sửa source code trong review này. Theo VibeCode, các fix bên dưới cần được approve trước khi code.

---

## 2. Kiểm tra đã chạy

| Lệnh / probe | Kết quả |
|---|---|
| `git status --short` | Có 1 contract implement đang modified, untracked `$PWD/`, untracked `logs/` |
| `git diff --stat develop...HEAD` | 3 files: `backend/api/routes.py`, contract implement, `scripts/benchmark.py` |
| `.venv\Scripts\ruff.exe check backend/api/routes.py scripts/benchmark.py` | PASS |
| `.venv\Scripts\python.exe -m compileall backend/api/routes.py scripts/benchmark.py` | PASS |
| `git diff --check` | PASS, chỉ warning LF -> CRLF cho contract implement |
| `backend/search` file list | Chưa có `hybrid_search.py`, chưa có `ocr_search.py` |
| Runtime probe `_dispatch_hybrid()` | Khi `hybrid_search.py` chưa có, trả warning `ocr_engine_not_available` |
| Runtime probe `_query_ocr_evidence()` | Trả `bbox` dạng object `{x,y,w,h}` |
| `.venv\Scripts\python.exe -m pytest --version` | FAIL: `.venv` chưa có `pytest` |

---

## 3. Findings cần xử lý

### CR-01 - P1 - Benchmark `--use-ocr` không chứng minh được OCR/hybrid đã chạy

**Evidence**

- `backend/api/routes.py` có fallback warning khi chưa có hybrid: `_dispatch_hybrid()` bắt `ImportError` và thêm `ocr_engine_not_available`.
- `scripts/benchmark.py` chỉ ghi per-query: `query_id`, `query`, `num_results`, `latency_ms`, `top5_frames`.
- Report không ghi `resp.success`, `resp.message`, `resp.meta.warnings`, `resp.meta.models_used`, `data.query_plan`.

**Impact**

Nếu chạy `scripts/benchmark.py --use-ocr true` trong trạng thái hiện tại, report có thể nhìn như benchmark OCR/hybrid nhưng thực tế đang vector-only fallback. Điều này vi phạm yêu cầu W2: benchmark/log phải ghi rõ OCR status, blocker, limitation; không overclaim khi OCR/index chưa sẵn sàng.

**Hướng xử lý**

- Trong `scripts/benchmark.py`, thêm vào mỗi entry:
  - `success`
  - `message`
  - `warnings`
  - `models_used`
  - `query_plan`
  - `search_mode` hoặc `ocr_status`
- Thêm aggregate:
  - `fallback_count`
  - `ocr_engine_not_available_count`
  - `hybrid_used_count`
- Khi `--use-ocr true` mà warning có `ocr_engine_not_available`, report phải ghi `ocr_status: fallback_vector_only`.
- Experiment log W2 chỉ claim runtime/schema nếu OCR data/index/ground truth chưa đủ.

---

### CR-02 - P1 - `/api/frame/{frame_id}` trả `bbox` sai shape với API contract và UI W2

**Evidence**

- `docs/Architecture/api_contract.md` yêu cầu OCR bbox dạng array: `"bbox": [10, 20, 100, 40]`.
- `docs/TaskBrief/Leader/phase1/w2.md` OCR evidence minimum cũng dùng `"bbox": [10, 20, 100, 40]`.
- `docs/TaskBrief/UIEngineer/phase1/w2.md` type mong đợi: `bbox?: [number, number, number, number]`.
- `backend/api/routes.py` hiện trả:
  - `"bbox": {"x": ..., "y": ..., "w": ..., "h": ...}`

**Impact**

UI W2 detail/snippet có thể không render bbox đúng type. Contract API bị lệch với downstream UI/Retrieval handoff.

**Hướng xử lý**

- Đổi response trong `_query_ocr_evidence()` về:
  - `"bbox": [bbox_x, bbox_y, bbox_w, bbox_h]`
- Nếu muốn giữ object cho dễ đọc, chỉ thêm field phụ như `bbox_xywh` sau khi update API contract/UI type. Không đổi ngầm shape đã contract.
- Add probe/test nhỏ: insert sample OCR row, gọi `_query_ocr_evidence()`, assert `bbox == [10.0, 20.0, 100.0, 40.0]`.

---

### CR-03 - P2 - `query_plan` đang hard-code raw query thành `query_en`, không thể hiện fallback translation

**Evidence**

- `backend/api/routes.py` response đang set:
  - `query_en: request.query`
  - `query_type: "visual"`
  - `ocr_keywords: []`
- Leader W2 yêu cầu `/api/search` phân biệt `query_en` cho vector và `query_vi`/`ocr_keywords` cho OCR khi translation utility bật.
- Retrieval W2 yêu cầu nếu chưa có translation output thì fallback raw query và ghi warning `translation_not_available`.
- LLM W2 yêu cầu handoff `query_vi`, `query_en`, `query_variants_en`, `ocr_keywords`.

**Impact**

API response hiện tại có thể tạo cảm giác đã có English query plan, trong khi chưa có translation/keyword extraction. Khi LLM utility được merge, request model hiện tại cũng chưa có field để nhận `query_en`, `query_variants_en`, `ocr_keywords`.

**Hướng xử lý**

- Ngắn hạn:
  - Nếu chưa có translation utility, giữ `query_en: null` hoặc `query_en: request.query` kèm warning `translation_not_available`.
  - Ghi `query_vi: request.query`.
  - Ghi `ocr_keywords: []` kèm warning nếu `filters.use_ocr=true` và keyword extractor chưa sẵn sàng.
- Tích hợp W2:
  - Thêm field optional vào `SearchRequest` hoặc agreed payload:
    - `query_vi`
    - `query_en`
    - `query_variants_en`
    - `ocr_keywords`
  - Vector channel dùng `query_en`/variant khi có.
  - OCR channel dùng `query_vi`/`ocr_keywords`.

---

### CR-04 - P2 - `_dispatch_hybrid()` bắt `ImportError` quá rộng, có thể che mất lỗi Retrieval

**Evidence**

- `backend/api/routes.py` import `backend.search.hybrid_search` trong `try`.
- `except ImportError` fallback vector-only và warning `ocr_engine_not_available`.
- Retrieval W2 sẽ tạo `backend/search/hybrid_search.py` và có thể import thêm dependency/file khác.

**Impact**

Nếu `hybrid_search.py` tồn tại nhưng bị lỗi import nội bộ, API sẽ im lặng fallback vector-only. Leader có thể tưởng "OCR engine not available" thay vì phát hiện bug integration cần sửa.

**Hướng xử lý**

- Dùng `importlib.util.find_spec("backend.search.hybrid_search")` để phân biệt file chưa tồn tại với module tồn tại nhưng lỗi.
- Chỉ fallback `ocr_engine_not_available` khi module thực sự chưa có.
- Nếu module có nhưng import/call lỗi:
  - log exception rõ ràng
  - warning `ocr_engine_failed`
  - cân nhắc trả vector-only fallback nhưng không được che mất lỗi trong log/report.

---

### CR-05 - P2 - Benchmark error handling và latency aggregate có thể gây report sai

**Evidence**

- `scripts/benchmark.py` bắt exception và append `{query_id, error}` nhưng không tính riêng failed/skipped.
- `avg_latency_ms` đang lấy `total_time / len(queries)`, trong khi `total_time` chỉ cộng cho query gọi API thành công.
- Nếu API trả `success=false`, script vẫn lấy `data.results` rỗng và không ghi `message`/`success`.

**Impact**

Benchmark W2 có thể báo latency trung bình thấp hơn thực tế nếu có skipped/error queries. API failure có thể bị ghi như query có 0 result thay vì failed.

**Hướng xử lý**

- Thêm counters:
  - `completed_queries`
  - `failed_queries`
  - `skipped_queries`
- `avg_latency_ms` tính trên `completed_queries`.
- Nếu `resp.success is false`, entry phải có `status: "api_failed"`, `message`, `warnings`, không tính vào metric retrieval.
- Nếu có ground truth, chỉ tính metric trên query completed và response success.

---

### CR-06 - P3 - Search log chưa lưu metadata channel/warning theo schema mở rộng

**Evidence**

- `docs/Architecture/database_schema.md` mô tả `search_logs` có `retrieval_channels`, `fusion_weights`.
- `backend/services/search_log_service.py` hiện insert `query_parsed`, `search_mode`, `results_top10`, `total_time_ms`, `notes`.
- `backend/api/routes.py` truyền `filters=request.filters.model_dump()` vào `query_parsed`, nhưng không truyền `models_used`, `warnings`, `retrieval_channels`, `fusion_weights`.

**Impact**

Nếu chỉ xem database log, khó truy vết query nào là vector-only, hybrid, hay OCR fallback. Đây là lỗi auditability, đặc biệt khi W2 benchmark cần log blocker và channel status.

**Hướng xử lý**

- Ngắn hạn: đảm bảo benchmark report và experiment log ghi đủ `models_used`/`warnings`.
- Sau approve: mở rộng `SearchLogService.log_search()` để nhận optional:
  - `retrieval_channels`
  - `fusion_weights`
  - `warnings`
- Insert vào các cột schema sẵn có nếu table hiện tại có cột. Nếu local DB cũ thiếu cột thì cần migration/guard.

---

### CR-07 - P3 - Contract implement đang tick acceptance runtime khi thực tế mới code-only

**Evidence**

- Contract implement tick `[x] benchmark.py --use-ocr false gửi filters.use_ocr=false`.
- Cùng dòng ghi "code done, chờ runtime test".
- C4 benchmark run và 2.4D integration test vẫn pending.

**Impact**

Doc status có thể bị hiểu thành acceptance đã verify runtime. VibeCode yêu cầu status contract phải khớp thực tế, nhất là với W2 còn phụ thuộc OCR/FTS/hybrid/UI.

**Hướng xử lý**

- Đổi acceptance thành một trong hai cách:
  - `[x] code path sends filters.use_ocr=false`, và thêm item riêng `[ ] runtime benchmark verified`.
  - Hoặc bỏ tick cho đến khi API server benchmark run thành công.
- Sau khi fix code và chạy benchmark, update `docs/Evaluation/experiment_log.md` với limitation rõ.

---

### CR-08 - P3 - Worktree hygiene cần dọn trước PR

**Evidence**

- `git status --short` hiện:
  - modified `docs/ContractForAI/Leader/phase1/W2/leader_w2_ocr_api_benchmark_contract.md`
  - untracked `$PWD/`
  - untracked `logs/`
- `.gitignore` đang ignore `docs/ContractForAI/**` nhưng unignore file có `review`/`findings`; contract review này có thể track được, contract implement đã là tracked file.

**Impact**

Dễ stage nhầm logs/temp folder hoặc quên commit contract status update.

**Hướng xử lý**

- Kiểm tra nội dung `$PWD/` và `logs/` trước khi PR.
- Không stage logs nếu chỉ là artifact runtime local.
- Stage contract implement update nếu muốn giữ status, và stage contract review này sau khi user approve nội dung.

---

## 4. Fix plan để approve

### Fix group A - API response contract

Files dự kiến:

- `backend/api/routes.py`

Actions:

- Đổi `/api/frame/{frame_id}` OCR `bbox` về array `[x, y, w, h]`.
- Chỉnh `query_plan` để không overclaim `query_en` khi chưa có translation.
- Thêm warning `translation_not_available` khi `filters.use_ocr=true` và query split chưa sẵn sàng.
- Đổi hybrid import guard để phân biệt module missing với import failure.

### Fix group B - Benchmark truthfulness

Files dự kiến:

- `scripts/benchmark.py`

Actions:

- Ghi per-query `success`, `message`, `warnings`, `models_used`, `query_plan`.
- Thêm aggregate counts cho fallback/hybrid/errors.
- Tính avg latency trên completed query.
- Nếu response `success=false`, ghi `api_failed` thay vì xem như 0 result.

### Fix group C - Logging/status docs

Files dự kiến:

- `backend/services/search_log_service.py` (optional nếu approve mở rộng log)
- `docs/ContractForAI/Leader/phase1/W2/leader_w2_ocr_api_benchmark_contract.md`
- `docs/Evaluation/experiment_log.md` sau khi có benchmark run

Actions:

- Nếu không sửa service log ngay, ít nhất phải để benchmark report và experiment log ghi đủ warning/channel.
- Chỉnh contract implement để tách `code done` và `runtime verified`.
- Chạy benchmark sau khi API server start; nếu OCR/hybrid chưa có, ghi blocker thay vì claim quality.

---

## 5. Verification gate sau fix

Bắt buộc trước khi mark done:

- `ruff check backend/api/routes.py scripts/benchmark.py`
- `python -m compileall backend/api/routes.py scripts/benchmark.py`
- Probe `_query_ocr_evidence()` assert bbox array.
- Probe `_dispatch_hybrid()`:
  - missing `hybrid_search.py` => warning `ocr_engine_not_available`
  - import failure trong module => warning/log `ocr_engine_failed`, không che mất thành missing.
- Chạy API server và benchmark:
  - `scripts/benchmark.py --use-ocr false`
  - `scripts/benchmark.py --use-ocr true`
- Report phải có:
  - `warnings`
  - `models_used`
  - fallback counts
  - completed/failed/skipped counts
- Update `docs/Evaluation/experiment_log.md`:
  - nếu OCR/hybrid chưa sẵn sàng: `BLOCKED`/`fallback_vector_only`
  - nếu OCR/hybrid sẵn sàng: runtime + limitations, không claim p@k khi ground truth pending.

---

## 6. DoD cho bugfix contract

- [x] CR-01 fixed: benchmark report phân biệt hybrid vs fallback bằng `warnings`, `models_used`, `query_plan`, `ocr_status`, aggregate fallback counts.
- [x] CR-02 fixed: OCR bbox shape khớp API/UI contract (`[x, y, w, h]`).
- [x] CR-03 fixed: query plan không overclaim translation; có warning `translation_not_available` khi thiếu `query_en`/`query_variants_en`.
- [x] CR-04 fixed: hybrid import guard không che mất import bug; module missing dùng `ocr_engine_not_available`, import/call lỗi dùng `ocr_engine_failed`.
- [x] CR-05 fixed: benchmark success/error/latency aggregate đúng ở source path.
- [x] CR-06 implemented: search log nhận optional `retrieval_channels`, `fusion_weights`, warnings trong `notes`.
- [x] CR-07 fixed: contract implement đã cập nhật trạng thái bugfix và không claim runtime benchmark đã chạy.
- [x] CR-08 checked: worktree artifacts `$PWD/`, `logs/` vẫn untracked; chưa stage trong lượt này.
- [x] Source verification gate pass: ruff, compileall, diff-check, helper probes.
- [ ] Runtime benchmark gate pass: chờ start API server và dữ liệu/hybrid từ Retrieval/Multimedia.

---

## 7. Approval + implementation log

| Thời điểm | Action | Kết quả |
|-----------|--------|---------|
| 2026-05-24 | User/Leader approve bugfix contract | ✅ Approved |
| 2026-05-24 | Sửa API route/model/search log/benchmark | ✅ Source fixes implemented |
| 2026-05-24 | `ruff check backend/api/routes.py backend/api/models.py backend/services/search_log_service.py scripts/benchmark.py` | ✅ PASS |
| 2026-05-24 | `python -m compileall backend/api/routes.py backend/api/models.py backend/services/search_log_service.py scripts/benchmark.py` | ✅ PASS |
| 2026-05-24 | `git diff --check` | ✅ PASS, chỉ warning CRLF |
| 2026-05-24 | Helper probes `_dispatch_hybrid()`, `_query_ocr_evidence()`, `SearchLogService.log_search()`, `classify_ocr_status()` | ✅ PASS |
| 2026-05-24 | `python -m pytest --version` | ⚠️ `.venv` chưa có `pytest` |

Runtime API benchmark và experiment log vẫn pending vì chưa start API server trong lượt fix này.
