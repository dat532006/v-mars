# 📜 CONTRACT — Leader W2: OCR API + Benchmark Integration

> **Người tạo:** Leader / System Architect
> **Nhánh:** `feature/W2-leader-ocr-api-benchmark`
> **Ngày tạo:** 2026-05-24
> **Trạng thái:** ✅ APPROVED (2026-05-24)
> **Ref:** `docs/TaskBrief/Leader/phase1/w2.md`

---

## 🗂️ NHÓM MICRO-TASK

| # | Nhóm | Files | Ước lượng |
|---|------|-------|-----------|
| A | Route dispatch + `/api/frame` OCR detail | `backend/api/routes.py` [MODIFY] | 0.75 ngày |
| B | Schema verify + FTS5 smoke-test | Không sửa file — chỉ verify + SQL test | 0.5 ngày |
| C | Benchmark `--use-ocr` + experiment log | `scripts/benchmark.py` [MODIFY], `docs/Evaluation/experiment_log.md` [MODIFY] | 0.5 ngày |

**Tổng:** ~1.75 ngày code + review/integration xen kẽ

---

## 📝 NHÓM A: Route dispatch + `/api/frame` OCR detail

### Checklist Plan

- [ ] **[MODIFY] `backend/api/routes.py`**
  - [ ] A1. `/api/search` (line 80-121): Thêm dispatch hook cho hybrid engine
  - [ ] A2. `/api/frame/{frame_id}` (line 139-167): Query `ocr_results` table, trả OCR detail

**Không sửa:**
- `backend/api/models.py` — `use_ocr: bool = True` đã đúng tại line 20
- `backend/search/engine.py` — VectorSearchEngine interface giữ nguyên (query, top_k, video_ids)
- `backend/search/provider.py` — Singleton pattern giữ nguyên

### Risk Assessment

| Rủi ro | Mức | Giải pháp |
|--------|-----|-----------|
| Hybrid engine chưa tồn tại khi code | Cao | Import guard `try/except ImportError`, fallback vector-only + warning |
| Merge conflict với Retrieval `hybrid_search.py` | Medium | Leader chỉ viết dispatch hook ở `routes.py`; Retrieval viết toàn bộ `hybrid_search.py` |
| OCR data chưa import khi test `/api/frame` | Cao | Trả `ocr: []` + warning `"ocr_data_not_available"`, không fail request |

### Mô phỏng Code

#### A1. `/api/search` route dispatch (routes.py line 80-121)

```python
# --- HIỆN TẠI (line 95) ---
results = engine.search_by_text(request.query, request.top_k, video_ids=video_ids)

# --- SAU KHI SỬA ---
# Dispatch: nếu use_ocr=true VÀ hybrid engine available → gọi hybrid
# Nếu không → giữ nguyên vector-only path
models_used = [engine.engine_name]
search_warnings = list(warnings)  # copy scope warnings

if request.filters.use_ocr:
    try:
        from backend.search.hybrid_search import hybrid_search  # Retrieval W2

        results = hybrid_search(
            query=request.query,
            top_k=request.top_k,
            video_ids=video_ids,
            filters=request.filters,
        )
        models_used.append("ocr_bm25")
    except ImportError:
        # Retrieval chưa deliver hybrid_search.py
        results = engine.search_by_text(
            request.query, request.top_k, video_ids=video_ids
        )
        search_warnings.append("ocr_engine_not_available")
else:
    results = engine.search_by_text(
        request.query, request.top_k, video_ids=video_ids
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
        "bbox": {
            "x": r["bbox_x"],
            "y": r["bbox_y"],
            "w": r["bbox_w"],
            "h": r["bbox_h"],
        },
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

- [ ] B1. Verify `schema.sql` `ocr_results` (line 50-63) khớp `database_schema.md` (line 106-119)
- [ ] B2. Verify `database/models.py` `OcrRecord` (line 45-57) khớp schema.sql
- [ ] B3. Verify FTS5 available: `PRAGMA compile_options` chứa `ENABLE_FTS5`
- [ ] B4. Smoke-test FTS5: insert sample → MATCH query → delete sample
- [ ] B5. Verify scope safety: OCR query cần JOIN `frames` table cho `video_id` filter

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

- [ ] **[MODIFY] `scripts/benchmark.py`**
  - [ ] C1. Thêm CLI arg `--use-ocr` (default: không gửi, dùng API default)
  - [ ] C2. `search_api()` (line 46-51) gửi `filters.use_ocr` khi specified
  - [ ] C3. Report ghi rõ `use_ocr` setting
- [ ] **[MODIFY] `docs/Evaluation/experiment_log.md`**
  - [ ] C4. Thêm W2 entry với benchmark results hoặc blockers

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

- [ ] `routes.py` dispatch: hybrid khi available, vector-only + warning khi không
- [ ] `/api/frame/{frame_id}` trả OCR từ `ocr_results` hoặc `ocr: []` + warning
- [ ] VectorSearchEngine interface **không bị sửa**
- [ ] Schema `ocr_results` **không bị sửa** — khớp `database_schema.md`
- [ ] FTS5 smoke-test PASS
- [ ] `benchmark.py --use-ocr false` gửi `filters.use_ocr=false` thành công
- [ ] Experiment log W2 entry ghi rõ limitation
- [ ] Lint pass: `ruff check backend/api/routes.py scripts/benchmark.py`
- [ ] Code trên nhánh `feature/W2-leader-ocr-api-benchmark`
