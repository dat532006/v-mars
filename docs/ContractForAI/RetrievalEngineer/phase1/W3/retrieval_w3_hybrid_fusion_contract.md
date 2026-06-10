# CONTRACT - Retrieval W3 Hybrid Fusion

> **Role:** AI Retrieval Engineer
> **Phase / Week:** Phase 1 - Foundation / W3 (2026-06-02 -> 2026-06-08)
> **Branch:** `feature/W3-retrieval-hybrid-fusion`
> **Review Buddy:** Leader
> **Trạng thái:** ✅ APPROVED (2026-06-11)
> **Source brief:** `docs/TaskBrief/RetrievalEngineer/phase1/w3.md`

## Leader sign-off (2026-06-11)

- **QĐ-1:** Chuyển giao Task 3.6.1 (ASR/object ingest trong `pipelines/build_text_index.py`)
  Leader → Retrieval. Verified: guard `--overwrite` (`fail_if_existing_rows`) chạy **trước**
  mọi FTS recreate, OCR W2 không bị phá (test suite 50 pass, `test_no_overwrite_guard_*`).
- **QĐ-2:** Ratify `backend/database/connection.py` SQLITE_JOURNAL_MODE env override
  (file Leader-owned, nhập hạ tầng). Follow-up P2: log warning khi fallback journal mode,
  xem xét bỏ nấc MEMORY.
- **QĐ-3:** Chốt semantics `channel_scores`: key vắng mặt = 0.0 (sparse hợp lệ);
  Leader cập nhật `api_contract.md` trên nhánh Leader.
- **Nợ chuyển tiếp:** benchmark GPU 4 cấu hình `vector_only/ocr_only/hybrid/hybrid-RRF-ablation`
  trên 28 verified GT (Leader Task 3.7) + batch P2 (P2-3 doc, P2-4 docstring, P2-6 docstring,
  P2-7 exception semantics, QĐ-2 follow-up) giao `fix-implementer` sau merge.
  **Cấm claim quality** tới khi report có `quality_claimable=true` và
  `hybrid mean_p@10 >= vector_only mean_p@10`.
- **Bằng chứng review:** gates ruff/compileall/pytest(50)/CER 25.7% + reproduction P1-a
  (graceful 3 kênh thiếu data) + P1-d (scope `video_ids`) chạy thật 2026-06-11,
  verdict reviewer BLOCKED→CONDITIONAL đã giải quyết P0-1/P1-1 bằng sign-off này.

### Bổ sung sau chất vấn Leader (2026-06-11, cùng ngày) — ĐIỀU KIỆN MERGE

- **P1-2 (ĐÃ ĐÓNG 2026-06-11, fix-implementer + Leader verify):**
  `backend/search/object_filter.py` — `_query_criterion` áp `LIMIT top_k*5` **trước**
  khi intersect đa tiêu chí → frame thỏa TẤT CẢ tiêu chí bị loại oan nếu rớt khỏi
  top-N của 1 tiêu chí. Reproduction chạy thật: 2 tiêu chí person+car, frame duy nhất
  có cả hai → `filter_by_objects` trả `[]`.
  **Fix đã áp:** `limit=None` (bỏ LIMIT per-criterion) khi `len(criteria) > 1`,
  giữ LIMIT fast-path khi 1 tiêu chí; top_k chỉ cắt sau intersection. Regression test
  `test_multi_criterion_intersection_not_truncated_by_per_criterion_limit` (6 decoy
  person-only + 1 target person+car, top_k=1).
  **Leader verify lại độc lập:** repro trả `['v1_f0099']` (target) ✅, ruff/compileall
  pass ✅, suite **51 passed** ✅.
- **QĐ-7:** Hybrid chạy kênh TUẦN TỰ thay vì `asyncio.gather` (roadmap Task 3.3 / M09).
  Leader chấp nhận cho W3 (kênh sync SQLite, gather không song song hoá sync call);
  parallelization + đo latency M09 (<200ms) dời W4, ghi nợ experiment_log.
- **P2 bổ sung (gộp batch fix-implementer):** (a) `asr_search._search_fts` LIMIT trước
  khi group cùng lớp rủi ro với P1-2 ở quy mô BTC — review lại W4; (b) vòng lặp thừa
  `for variant in [term]` trong `_search_like`; (c) `normalize_asr_record` rebuild
  `known_video_ids` mỗi record (O(n×m)); (d) `insert_metadata` đọc JSON 2 lần.

## Goal

Implement the W3 retrieval-owned search layer for hybrid candidates:

- Extract RRF into `backend/search/fusion.py`.
- Add ASR BM25/FTS search in `backend/search/asr_search.py`.
- Add object metadata filtering in `backend/search/object_filter.py`.
- Refactor `backend/search/hybrid_search.py` to combine OpenCLIP, OCR, ASR, object, and an empty caption placeholder.
- Extend the text index builder to ingest ASR/object JSON handoff into SQLite for W3 smoke and benchmark readiness.

## Ownership Boundary

Retrieval owns:

- `backend/search/fusion.py`
- `backend/search/hybrid_search.py`
- `backend/search/asr_search.py`
- `backend/search/object_filter.py`
- ASR/object ingest support in `pipelines/build_text_index.py`
- Retrieval-focused tests under `tests/`

Retrieval does not own in this task:

- `backend/database/schema.sql`
- `backend/api/routes.py`
- `GET /api/frame/{frame_id}` expansion
- ASR/object offline pipelines
- LLM query parser output
- UI preview/temporal components

## Interface Contract

### Fusion

```python
def rrf(ranked_lists: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    ...

def rrf_fuse(
    channel_results: dict[str, list[dict]],
    top_k: int = 100,
    k: int = 60,
) -> list[dict]:
    ...
```

RRF uses `1 / (k + rank)`, keeps unique `frame_id`, preserves `channel_scores` and `evidence`, and must not mutate input results.

### ASR

```python
class AsrIndexUnavailable(RuntimeError):
    ...

def search_asr(
    keywords: list[str],
    top_k: int = 200,
    video_ids: list[str] | None = None,
) -> list[dict]:
    ...
```

ASR searches `asr_fts` first, falls back to `LIKE`, joins segments to frames by `video_id` and timestamp coverage, and returns `evidence.asr_matches`.

### Object

```python
class ObjectIndexUnavailable(RuntimeError):
    ...

def filter_by_objects(
    objects: list[dict],
    top_k: int = 200,
    video_ids: list[str] | None = None,
) -> list[dict]:
    ...
```

Object filtering follows the Leader schema: one detected instance per row; `min_count` is computed with `COUNT(*)`, not a stored `count` column.

### W3 Text Index Build

```powershell
.venv\Scripts\python.exe pipelines\build_text_index.py `
  --channels ocr,asr,objects `
  --ocr-dir data\ocr `
  --asr-dir data\asr `
  --objects-dir data\objects `
  --metadata-dir data\metadata `
  --db-path data\vmars.db `
  --overwrite
```

The builder preserves W2 OCR behavior and adds channel-specific ASR/object ingest:

- `asr_segments` is rebuilt from `*_asr.json`, then `asr_fts` is rebuilt with `unicode61 remove_diacritics 2`.
- `objects` is rebuilt from `*_objects.json`; each detected instance is one row, and JSON `count` hints are not mapped to DB columns.
- Missing ASR/object directories are a data handoff blocker, not a code failure when another requested channel has files.
- `--channels asr,objects` must work without OCR JSON.

## Failure Semantics

- Missing ASR data/table/index -> `asr_data_not_available`.
- Missing object data/table/index -> `object_data_not_available`.
- Missing OCR index keeps W2 behavior -> `ocr_data_not_available`.
- A missing channel must not discard results from available channels.
- `models_used` must only claim ASR/object when those channels contribute scores.

## Non-Goals

- No weighted fusion default in W3 day 1.
- No real SigLIP implementation in W3 day 1.
- No caption search implementation; return an empty caption channel.
- No VLM rerank or event/temporal endpoint.
- No real OpenCLIP quality claim unless run on non-mock artifacts with sufficient GPU/RAM.
- No generated ASR/object JSON, SQLite DB, benchmark reports, frames, raw videos, embeddings, or FAISS artifacts committed.

## Acceptance Criteria

- RRF has deterministic unit tests.
- ASR/object services have fixture tests for match, video scope, and data-missing behavior.
- W2 OCR hybrid tests continue to pass.
- W3 Leader integration tests continue to pass.
- ASR/object index builder fixture tests cover import, FTS, object filtering, and no-overwrite guards.
- Ruff, compileall, and CodeGraph sync pass before PR.
