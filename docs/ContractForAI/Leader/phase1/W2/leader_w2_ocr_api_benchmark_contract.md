# 📜 CONTRACT — Leader W2: OCR API + Benchmark Integration

> **Người tạo:** Leader / System Architect
> **Nhánh:** `feature/W2-leader-ocr-api-benchmark`
> **Ngày tạo:** 2026-05-24
> **Trạng thái:** ✅ APPROVED (2026-05-24)
> **Tiến độ:** 🟡 A+B+C + review bugfix code done — chờ C4 benchmark run + 2.4D integration test
> **Commit gốc:** `72e4d76` trên `feature/W2-leader-ocr-api-benchmark`
> **Bugfix sau review:** `leader_w2_ocr_api_benchmark_review_contract.md` đã approve và implement local
> **Ref:** `docs/TaskBrief/Leader/phase1/w2.md`

---

## 🗂️ NHÓM MICRO-TASK

| # | Nhóm | Files | Ước lượng |
|---|------|-------|-----------|
| A | Route dispatch + `/api/frame` OCR detail | `backend/api/routes.py` [MODIFY], `backend/api/models.py` [MODIFY], `backend/services/search_log_service.py` [MODIFY] | 0.75 ngày |
| B | Schema verify + FTS5 smoke-test | Không sửa file — chỉ verify + SQL test | 0.5 ngày |
| C | Benchmark `--use-ocr` + experiment log | `scripts/benchmark.py` [MODIFY], `docs/Evaluation/experiment_log.md` [MODIFY] | 0.5 ngày |

**Tổng:** ~1.75 ngày code + review/integration xen kẽ

---

## 📝 NHÓM A: Route dispatch + `/api/frame` OCR detail

### Checklist Plan

- [x] **[MODIFY] `backend/api/routes.py`** — commit `72e4d76` + bugfix review
  - [x] A1. `/api/search`: `_dispatch_hybrid()` import-guard → hybrid khi available, vector-only + `"ocr_engine_not_available"` warning khi chưa
  - [x] A2. `/api/frame/{frame_id}`: `_query_ocr_evidence()` query `ocr_results` (bbox_x/y/w/h, language), trả `bbox: [x, y, w, h]` theo API/UI contract hoặc `ocr: []`
  - [x] A3. `query_plan`: không overclaim translation; có `query_vi`, `query_en`, `query_variants_en`, `vector_query`, `ocr_keywords`
- [x] **[MODIFY] `backend/api/models.py`** — thêm optional `query_vi`, `query_en`, `query_variants_en`, `ocr_keywords`
- [x] **[MODIFY] `backend/services/search_log_service.py`** — log optional `retrieval_channels`, `fusion_weights`, warnings trong `notes`

**Không sửa:**
- `backend/search/engine.py` — VectorSearchEngine interface giữ nguyên (query, top_k, video_ids)
- `backend/search/provider.py` — Singleton pattern giữ nguyên

### Risk Assessment

| Rủi ro | Mức | Giải pháp |
|--------|-----|-----------|
| Hybrid engine chưa tồn tại khi code | Cao | `find_spec()` guard, fallback vector-only + warning |
| Hybrid module tồn tại nhưng import/call lỗi | Medium | Log exception + warning `"ocr_engine_failed"`, không che thành `"ocr_engine_not_available"` |
| Merge conflict với Retrieval `hybrid_search.py` | Medium | Leader chỉ viết dispatch hook ở `routes.py`; Retrieval viết toàn bộ `hybrid_search.py` |
| OCR data chưa import khi test `/api/frame` | Cao | Trả `ocr: []` + warning `"ocr_data_not_available"`, không fail request |

### Mô phỏng Code

#### A1. `/api/search` route dispatch (routes.py line 80-121)

```python
# --- HIỆN TẠI (line 95) ---
results = engine.search_by_text(request.query, request.top_k, video_ids=video_ids)

# --- SAU KHI SỬA + BUGFIX REVIEW ---
# Dispatch: nếu use_ocr=true VÀ hybrid engine available → gọi hybrid
# Nếu không có module → vector-only + ocr_engine_not_available
# Nếu module có nhưng import/call lỗi → vector-only + ocr_engine_failed
models_used = [engine.engine_name]
search_warnings = list(warnings)  # copy scope warnings
query_plan = _build_query_plan(request)

if request.filters.use_ocr:
    results = _dispatch_hybrid(
        request, engine, video_ids, models_used, search_warnings
    )
else:
    results = engine.search_by_text(
        _get_vector_query(request), request.top_k, video_ids=video_ids
    )
```

**Lưu ý:** `hybrid_search` function sẽ do Retrieval viết trong `backend/search/hybrid_search.py`. Leader chỉ viết import guard + dispatch. Nếu Retrieval thay đổi function signature → sửa dispatch, không sửa VectorSearchEngine.

#### A2. `/api/frame/{frame_id}` OCR detail (routes.py line 139-167)

```python
# --- HIỆN TẠI (line 142-150) ---
conn = get_connection()
try:
    row = conn.execute(
        "SELECT frame_id, video_id, timestamp, frame_path, thumbnail_path "
        "FROM frames WHERE frame_id = ?",
        (frame_id,),
    ).fetchone()
finally:
    conn.close()

# --- SAU KHI SỬA ---
conn = get_connection()
try:
    row = conn.execute(
        "SELECT frame_id, video_id, timestamp, frame_path, thumbnail_path "
        "FROM frames WHERE frame_id = ?",
        (frame_id,),
    ).fetchone()

    ocr_rows = []
    ocr_warning = None
    if row:
        try:
            ocr_rows = conn.execute(
                "SELECT text_raw, text_normalized, "
                "bbox_x, bbox_y, bbox_w, bbox_h, "
                "confidence, language "
                "FROM ocr_results WHERE frame_id = ?",
                (frame_id,),
            ).fetchall()
        except Exception:
            ocr_warning = "ocr_table_query_failed"
finally:
    conn.close()

# --- Response (line 155-167) ---
ocr_matches = [
    {
        "text": r["text_raw"],
        "normalized": r["text_normalized"],
        "bbox": [r["bbox_x"], r["bbox_y"], r["bbox_w"], r["bbox_h"]],
        "confidence": r["confidence"],
        "language": r["language"],
    }
    for r in ocr_rows
]

frame_warnings = []
if not ocr_matches and ocr_warning is None:
    frame_warnings.append("ocr_data_not_available")
if ocr_warning:
    frame_warnings.append(ocr_warning)

return ApiResponse(
    data={
        "frame_id": row["frame_id"],
        "video_id": row["video_id"],
        "timestamp": row["timestamp"],
        "frame_url": _static_url(row["frame_path"], "frames"),
        "thumbnail_url": _static_url(row["thumbnail_path"], "thumbnails"),
        "ocr": ocr_matches,
        "asr": [],
        "objects": [],
        "caption": None,
    },
    meta=ApiMeta(warnings=frame_warnings),
)
```

**Schema reference:** `ocr_results` table dùng `bbox_x`, `bbox_y`, `bbox_w`, `bbox_h`, `confidence`, `language`, `ocr_engine` — khớp `schema.sql:50-63` và `database_schema.md:106-119`.

### Dependencies

| Chờ | Từ ai | Blocking? |
|-----|-------|-----------|
| `backend/search/hybrid_search.py` | Retrieval W2 | Không — import guard fallback |
| `data/ocr/*.json` imported vào DB | Multimedia + Retrieval | Không — trả `ocr: []` |
| `backend/utils/translation.py` | LLM W2 | Không — dùng raw query + warning |

---

## 📝 NHÓM B: Schema verify + FTS5 smoke-test

### Checklist Plan

- [x] B1. Verify `schema.sql` `ocr_results` (line 50-63) khớp `database_schema.md` (line 106-119) — ✅ 12 cột khớp chính xác
- [x] B2. Verify `database/models.py` `OcrRecord` (line 45-57) khớp schema.sql — ✅ khớp
- [x] B3. Verify FTS5 available: `ENABLE_FTS5` có trong `PRAGMA compile_options` — ✅
- [x] B4. Smoke-test FTS5: `MATCH 'ubnd'` → 1 hit, `MATCH 'phuong'` → 1 hit — ✅ PASS
- [x] B5. Verify scope safety: `SELECT ... FROM ocr_results o INNER JOIN frames f ON o.frame_id = f.frame_id WHERE f.video_id IN (?)` — ✅ PASS

**⚠️ KHÔNG sửa file nào.** Chỉ verify + ghi kết quả. Nếu phát hiện lệch → tạo contract riêng.

**⛔ OWNERSHIP:** Leader KHÔNG viết:
- `pipelines/build_text_index.py` (Retrieval sở hữu)
- `backend/search/ocr_search.py` (Retrieval sở hữu)
- OCR import logic trong `scripts/init_db.py`

### Risk Assessment

| Rủi ro | Mức | Giải pháp |
|--------|-----|-----------|
| FTS5 tokenizer không xử lý tốt dấu tiếng Việt | Medium | `ocr_fts` hiện dùng default tokenizer. Nếu cần unaccent → Retrieval normalize trong `build_text_index.py`, không sửa schema |
| `ocr_results` schema lệch | Low | Schema.sql đã khớp database_schema.md; verified 2026-05-24 |

### Mô phỏng Code (SQL verify)

```sql
-- B1. Verify ocr_results schema
PRAGMA table_info(ocr_results);
-- Expected: id, frame_id, text_raw, text_normalized,
--           bbox_x, bbox_y, bbox_w, bbox_h,
--           confidence, language, ocr_engine, created_at

-- B3. Verify FTS5
PRAGMA compile_options;
-- Should contain: ENABLE_FTS5

-- B4. Smoke-test
INSERT INTO ocr_results (frame_id, text_raw, text_normalized, confidence)
VALUES ('_test_smoke', 'UBND PHƯỜNG 5', 'ubnd phuong 5', 0.92);

INSERT INTO ocr_fts (rowid, frame_id, text_normalized)
VALUES (last_insert_rowid(), '_test_smoke', 'ubnd phuong 5');

-- Test exact
SELECT * FROM ocr_fts WHERE text_normalized MATCH 'ubnd';
-- Test partial
SELECT * FROM ocr_fts WHERE text_normalized MATCH 'phuong';

-- Cleanup
DELETE FROM ocr_fts WHERE frame_id = '_test_smoke';
DELETE FROM ocr_results WHERE frame_id = '_test_smoke';
```

### Dependencies

| Chờ | Từ ai | Blocking? |
|-----|-------|-----------|
| Không chờ ai | — | — |

---

## 📝 NHÓM C: Benchmark `--use-ocr` + experiment log

### Checklist Plan

- [x] **[MODIFY] `scripts/benchmark.py`** — commit `72e4d76` + bugfix review
  - [x] C1. Thêm CLI arg `--use-ocr` (choices: true/false, default: None = API default)
  - [x] C2. `search_api()` gửi `filters.use_ocr` khi specified; report ghi `top_k` + `use_ocr`
  - [x] C3. Report ghi rõ `use_ocr`, `top_k`, per-query `warnings`, `models_used`, `query_plan`, `ocr_status`, completed/failed/skipped counts
- [ ] **[MODIFY] `docs/Evaluation/experiment_log.md`**
  - [ ] C4. ⏳ Chờ start API server → chạy benchmark 20 query → ghi W2 entry

### Risk Assessment

| Rủi ro | Mức | Giải pháp |
|--------|-----|-----------|
| OCR/hybrid chưa sẵn khi benchmark | Cao | Chạy baseline vector-only (`--use-ocr false`), ghi blocker |
| Ground truth chưa verified | Cao | Log runtime/latency, KHÔNG claim p@k quality |

### Mô phỏng Code

#### C1-C2. benchmark.py thêm `--use-ocr`

```python
# --- HIỆN TẠI (line 88-94) ---
parser.add_argument("--queries", default="data/eval/sample_queries.jsonl")
parser.add_argument("--ground-truth", default=None, ...)
parser.add_argument("--api-url", default="http://localhost:8000")
parser.add_argument("--top-k", type=int, default=20)
parser.add_argument("--output-dir", default="data/eval/reports")

# --- SAU KHI SỬA ---
parser.add_argument("--queries", default="data/eval/queries.jsonl")  # đổi default
parser.add_argument("--ground-truth", default=None, ...)
parser.add_argument("--api-url", default="http://localhost:8000")
parser.add_argument("--top-k", type=int, default=20)
parser.add_argument("--output-dir", default="data/eval/reports")
parser.add_argument(
    "--use-ocr",
    type=str,
    default=None,
    choices=["true", "false"],
    help="Explicit use_ocr filter (default: use API default)",
)
```

```python
# --- HIỆN TẠI search_api (line 46-51) ---
def search_api(api_url: str, query: str, top_k: int) -> dict:
    body = json.dumps({"query": query, "top_k": top_k}).encode("utf-8")
    ...

# --- SAU KHI SỬA ---
def search_api(
    api_url: str,
    query: str,
    top_k: int,
    use_ocr: bool | None = None,
) -> dict:
    """Call POST /api/search and return response."""
    payload: dict[str, Any] = {"query": query, "top_k": top_k}
    if use_ocr is not None:
        payload["filters"] = {"use_ocr": use_ocr}
    body = json.dumps(payload).encode("utf-8")
    req = Request(
        f"{api_url}/api/search",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode("utf-8"))
```

```python
# --- Caller (line 133) ---
# HIỆN TẠI:
resp = search_api(args.api_url, query_text, args.top_k)

# SAU KHI SỬA:
ocr_flag = None
if args.use_ocr is not None:
    ocr_flag = args.use_ocr == "true"
resp = search_api(args.api_url, query_text, args.top_k, use_ocr=ocr_flag)
```

#### C4. Experiment log W2 entry template

```markdown
### [2026-05-XX] W2 OCR API + benchmark
- **Người:** Leader
- **Nhánh:** `feature/W2-leader-ocr-api-benchmark`
- **Module:** M07/M09/M12 OCR integration
- **Thay đổi:** API dispatch hybrid khi available, /api/frame trả OCR detail, benchmark --use-ocr
- **Config:** ...
- **Dataset:** sample_v001, 1185 frames, 20 queries
- **Kết quả:**
  | Metric | Baseline (vector-only) | Hybrid (vector+OCR) | Delta |
  |--------|----------------------|---------------------|-------|
  | Avg query time (ms) | | | |
  | p@5 | N/A | N/A | N/A |
- **Limitation:** Ground truth `pending_annotation`. OCR data [available/pending].
- **Kết luận:** ...
```

### Dependencies

| Chờ | Từ ai | Blocking? |
|-----|-------|-----------|
| Hybrid engine cho compare | Retrieval W2 | Không — chạy baseline vector-only nếu chưa sẵn |
| Ground truth verified | LLM + Leader | Không — log `N/A` |

---

## 🚧 CROSS-TEAM DEPENDENCY MAP

```
Leader Contract A (route dispatch)
  └── import guard: backend.search.hybrid_search
       └── Retrieval tạo: backend/search/hybrid_search.py
            └── cần: OCR data từ Multimedia → build_text_index.py

Leader Contract A (frame OCR detail)
  └── query: ocr_results table
       └── Retrieval populate: pipelines/build_text_index.py
            └── cần: data/ocr/*.json từ Multimedia run_ocr.py

Leader Contract C (benchmark)
  └── API /api/search → dispatch hybrid hoặc vector-only
       └── Independent: chạy được ngay với vector-only baseline
```

---

## ⛔ OWNERSHIP BOUNDARIES (BẮT BUỘC TUÂN THỦ)

| Scope | Owner | Leader làm | Leader KHÔNG làm |
|-------|-------|-----------|-----------------|
| `backend/search/hybrid_search.py` | Retrieval | Import guard + dispatch ở `routes.py` | Viết hybrid logic |
| `backend/search/ocr_search.py` | Retrieval | Review PR | Viết OCR search |
| `pipelines/build_text_index.py` | Retrieval | Review schema | Viết index builder |
| `pipelines/run_ocr.py` | Multimedia | Verify JSON output | Viết OCR pipeline |
| `backend/utils/translation.py` | LLM | Review + integrate output | Viết translation logic |
| `backend/search/engine.py` | Retrieval (original) | KHÔNG SỬA | Thay đổi VectorSearchEngine interface |
| `backend/api/routes.py` | Leader ✅ | Sửa dispatch + frame detail | — |
| `scripts/benchmark.py` | Leader ✅ | Thêm --use-ocr | — |

---

## ✅ ACCEPTANCE CRITERIA

- [x] `routes.py` dispatch: `_dispatch_hybrid()` — hybrid khi available, vector-only + warning khi không
- [x] `/api/frame/{frame_id}` trả OCR từ `ocr_results` với `bbox: [x,y,w,h]` hoặc `ocr: []` + warning
- [x] `query_plan` không overclaim translation; fallback có warning `translation_not_available`
- [x] Benchmark report phân biệt hybrid/fallback qua `warnings`, `models_used`, `ocr_status`
- [x] VectorSearchEngine interface **không bị sửa** — confirmed giữ nguyên `(query, top_k, video_ids)`
- [x] Schema `ocr_results` **không bị sửa** — verified khớp `database_schema.md` (12 cột)
- [x] FTS5 smoke-test PASS — `MATCH 'ubnd'` ✅, `MATCH 'phuong'` ✅
- [x] `benchmark.py --use-ocr false` gửi `filters.use_ocr=false` — code done, chờ runtime test
- [ ] Experiment log W2 entry ghi rõ limitation — ⏳ chờ benchmark run
- [x] Lint pass: `ruff check backend/api/routes.py backend/api/models.py backend/services/search_log_service.py scripts/benchmark.py` All checks passed!
- [x] Compile pass: `python -m compileall backend/api/routes.py backend/api/models.py backend/services/search_log_service.py scripts/benchmark.py`
- [x] Source probes pass: hybrid missing/import-failure fallback, OCR bbox array, search log metadata, benchmark OCR status classifier
- [ ] Runtime benchmark verified with API server — ⏳ chưa chạy trong lượt bugfix
- [x] Code trên nhánh `feature/W2-leader-ocr-api-benchmark` — commit `72e4d76`

---

## 📊 EXECUTION LOG

| Thời điểm | Action | Kết quả |
|-----------|--------|--------|
| 2026-05-24 22:54 | Contract approved | ✅ |
| 2026-05-24 22:56 | A1+A2 code routes.py | ✅ `_dispatch_hybrid()` + `_query_ocr_evidence()` |
| 2026-05-24 22:57 | C1-C3 code benchmark.py | ✅ `--use-ocr`, `search_api(use_ocr=)`, report fields |
| 2026-05-24 23:00 | Lint `ruff check` | ✅ All checks passed |
| 2026-05-24 23:00 | B1-B5 FTS5 smoke-test | ✅ Schema khớp, FTS5 MATCH works, scope JOIN works |
| 2026-05-24 23:03 | Commit `72e4d76` | ✅ 3 files, +533/-12 lines |
| 2026-05-24 | Review bugfix contract approved | ✅ `leader_w2_ocr_api_benchmark_review_contract.md` |
| 2026-05-24 | Review bugfix code | ✅ bbox array, query_plan fallback, hybrid guard, benchmark truthfulness, search log metadata |
| 2026-05-24 | Source verification gates | ✅ ruff, compileall, diff-check, helper probes |
| 2026-05-24 | Pytest availability | ⚠️ `.venv` chưa có `pytest` |
| — | C4 benchmark run | ⏳ Chờ start API server |
| — | 2.4D integration test | ⏳ Chờ Multimedia OCR + Retrieval FTS |
