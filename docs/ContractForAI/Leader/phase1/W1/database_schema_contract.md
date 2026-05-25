# 📜 CONTRACT C3 — Database Schema (SQLite MVP)

> **Role:** Leader / System Architect
> **Phase:** 1 — Foundation | **Tuần:** W1
> **Task Brief ref:** `docs/TaskBrief/Leader/phase1/w1.md` → Task 1.4
> **Schema ref:** `docs/Architecture/database_schema.md`
> **Ngày tạo:** 17/5/2026
> **Trạng thái:** ✅ ĐÃ APPROVE (17/5/2026 16:22)

---

## 1. CHECKLIST PLAN

| # | Việc | File | Status |
|---|------|------|--------|
| 1 | Tạo `backend/database/__init__.py` | `[NEW]` | ⬜ |
| 2 | Tạo `backend/database/schema.sql` — DDL cho 13 tables + FTS + views bám `database_schema.md` v1.1 | `[NEW]` | ⬜ |
| 3 | Tạo `backend/database/models.py` — Pydantic models: Video, Frame, OcrResult, AsrSegment, ObjectDetection, SearchLog, SubmissionLog | `[NEW]` | ⬜ |
| 4 | Tạo `backend/database/connection.py` — SQLite connection helper, init schema | `[NEW]` | ⬜ |
| 5 | Tạo `scripts/init_db.py` — Đọc metadata JSON từ M01 → insert vào SQLite | `[NEW]` | ⬜ |
| 6 | Xóa `backend/database/.gitkeep` | `[DELETE]` | ⬜ |
| 7 | Verify: DB init + query frames by video_id | Manual test | ⬜ |

**Tổng: 5 files [NEW], 1 file [DELETE]**

---

## 2. RISK ASSESSMENT

| Rủi ro | Xác suất | Tác động | Giải pháp |
|--------|----------|----------|-----------|
| FTS5 không available trên SQLite build | Thấp | Cao | Python 3.11+ SQLite mặc định có FTS5. Fallback: skip FTS, dùng LIKE |
| Schema quá lớn 1 file | Trung bình | Thấp | `schema.sql` ~200 dòng DDL, vẫn trong giới hạn VibeCode |
| Metadata JSON chưa có (chờ Multimedia) | Cao | Thấp | `init_db.py` hỗ trợ demo data nếu chưa có JSON thật |
| `*.db` bị commit nhầm | Thấp | Thấp | `.gitignore` đã có `*.db` (C1) |

**Không có rủi ro data:** Contract này tạo DB trống hoặc insert từ JSON metadata. Không đụng `data/raw/`.

---

## 3. MÔ PHỎNG CODE

### 3.1. `backend/database/schema.sql` (~190 dòng)

13 tables bám `docs/Architecture/database_schema.md` v1.1:

```
videos, frames, ocr_results, asr_segments, objects, captions,
embeddings, search_logs, submission_log,
dataset_releases, data_scopes, query_batches, query_items
```

Plus: `ocr_fts`, `asr_fts`, `caption_fts` (FTS5), `frame_object_summary` (VIEW)

Notes:
- `query_items` dùng internal `id` và `UNIQUE(batch_id, query_id)` để tránh đụng `q001` giữa nhiều batch.
- `submission_log` lưu batch/scope/adapter/export/config/index/public-private score fields để bám `docs/Competition/submission_strategy.md`.
- FTS tables do offline indexing pipeline populate/rebuild; W1 không dùng trigger auto-sync để bulk import dễ kiểm soát.

### 3.2. `backend/database/models.py` (~100 dòng)

Pydantic models cho các entity chính — dùng cho API response và DB insert:
- `VideoRecord`, `FrameRecord`, `CaptionRecord`, `DatasetReleaseRecord`, `DataScopeRecord`
- `QueryBatchRecord`, `QueryItemRecord`, `SearchLogRecord`, `SubmissionLogRecord`

### 3.3. `backend/database/connection.py` (~60 dòng)

```python
def get_db() -> sqlite3.Connection:
    """Get SQLite connection, init schema if needed."""

def init_database(db_path: str) -> None:
    """Create tables from schema.sql if not exist."""
```

### 3.4. `scripts/init_db.py` (~80 dòng)

```
Usage: py scripts/init_db.py [--metadata-dir data/metadata] [--db-path data/vmars.db] [--demo]
  --demo: insert 5 fake video/frame records for testing
```

---

## 4. DEPENDENCIES

| Cần từ | Ai cung cấp | Trạng thái |
|--------|-------------|-----------|
| `backend/config.py` (DB_PATH) | Contract C2 | ✅ Done |
| `database_schema.md` | Docs | ✅ Available |
| Metadata JSON từ M01 | Multimedia Engineer | ⬜ Chưa có → dùng `--demo` mode |

---

## ⏸️ WAIT FOR APPROVE
