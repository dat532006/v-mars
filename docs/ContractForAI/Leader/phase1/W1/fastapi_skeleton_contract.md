# 📜 CONTRACT C2 — FastAPI Backend Skeleton

> **Role:** Leader / System Architect
> **Phase:** 1 — Foundation | **Tuần:** W1
> **Task Brief ref:** `docs/TaskBrief/Leader/phase1/w1.md` → Task 1.3
> **Ngày tạo:** 17/5/2026
> **Trạng thái:** ✅ ĐÃ APPROVE (17/5/2026 16:08)

---

## 1. CHECKLIST PLAN

| # | Việc | File | Status |
|---|------|------|--------|
| 1 | Tạo `backend/app.py` — FastAPI init, CORS, static mount, lifespan, include router | `[NEW] backend/app.py` | ⬜ |
| 2 | Tạo `backend/config.py` — Pydantic Settings load `.env` | `[NEW] backend/config.py` | ⬜ |
| 3 | Tạo `backend/api/__init__.py` | `[NEW] backend/api/__init__.py` | ⬜ |
| 4 | Tạo `backend/api/routes.py` — 10 endpoints mock bám `api_contract.md` | `[NEW] backend/api/routes.py` | ⬜ |
| 5 | Tạo `backend/api/models.py` — Pydantic request/response schemas | `[NEW] backend/api/models.py` | ⬜ |
| 6 | Tạo `backend/__init__.py` | `[NEW] backend/__init__.py` | ⬜ |
| 7 | Xóa `.gitkeep` cũ trong `backend/`, `backend/api/` | `[DELETE] .gitkeep` x2 | ⬜ |
| 8 | Verify: `uvicorn backend.app:app --reload` → Swagger UI 10 endpoints | Manual test | ⬜ |

**Tổng: 6 files [NEW], 2 files [DELETE], 0 files [MODIFY]**

---

## 2. RISK ASSESSMENT

| Rủi ro | Xác suất | Tác động | Giải pháp |
|--------|----------|----------|-----------|
| Import lỗi circular | Thấp | Trung bình | Tách models riêng file, config singleton |
| CORS block frontend | Trung bình | Thấp | Allow all origins trong dev, restrict production |
| Static mount path sai | Thấp | Trung bình | Kiểm tra `data/thumbnails/` tồn tại, fallback 404 |
| Pydantic v2 breaking | Thấp | Thấp | Dùng `pydantic-settings` đã có trong requirements |
| Response format lệch contract | Trung bình | Cao | Dùng `ApiResponse` wrapper model, unit test format |

**Không có rủi ro data:** Contract này KHÔNG đụng `data/raw/`, index, hay embeddings.

---

## 3. MÔ PHỎNG CODE (SKELETON)

### 3.1. `backend/config.py` (~40 dòng)

```python
"""V-MARS application configuration."""
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Visual Embedding
    openclip_model: str = "ViT-L-14"
    openclip_pretrained: str = "laion2b_s32b_b82k"

    # Paths
    faiss_index_path: str = "data/indexes/openclip_sample_v001_v001.faiss"
    frame_dir: str = "data/frames"
    thumbnail_dir: str = "data/thumbnails"
    metadata_dir: str = "data/metadata"
    audio_dir: str = "data/audio"
    embedding_dir: str = "data/embeddings"
    db_path: str = "data/vmars.db"

    # Search
    top_k: int = 20

    # Dataset
    dataset_release: str = "sample_v001"
    default_scope_id: str = "all"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = True
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # External API
    enable_external_api: bool = False

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}

settings = Settings()
```

### 3.2. `backend/api/models.py` (~120 dòng)

Pydantic models bám `api_contract.md`:
- `SearchRequest` — query, top_k, filters, mode
- `SearchFilters` — scope_id, video_ids, use_openclip, use_ocr...
- `SearchResult` — frame_id, video_id, timestamp, score, rank, channel_scores, evidence
- `ApiResponse` — success, data, message, meta
- `QueryBatchImportRequest`, `QuerySelectionRequest`
- `SubmissionExportRequest`, `SubmissionValidateRequest`
- `SubmitRequest`

### 3.3. `backend/app.py` (~50 dòng)

```python
"""V-MARS FastAPI application entry point."""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from backend.config import settings
from backend.api.routes import router

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: load models/indexes here later
    yield
    # Shutdown: cleanup

app = FastAPI(
    title="V-MARS API",
    description="Vietnamese Multimedia AI Retrieval System",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS
origins = [o.strip() for o in settings.cors_origins.split(",")]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

# Static files
for name, path in [("thumbnails", settings.thumbnail_dir), ("frames", settings.frame_dir)]:
    dir_path = Path(path)
    dir_path.mkdir(parents=True, exist_ok=True)
    app.mount(f"/{name}", StaticFiles(directory=str(dir_path)), name=name)

app.include_router(router, prefix="/api")
```

### 3.4. `backend/api/routes.py` (~180 dòng)

10 endpoints mock bám `api_contract.md`:

```
GET    /api/health                 → status + dataset info
POST   /api/search                 → mock search results
POST   /api/search/similar         → mock similar results
GET    /api/frame/{frame_id}       → mock frame detail
POST   /api/submit                 → mock submission
POST   /api/query-batch/import     → mock import
GET    /api/query-batch/{batch_id} → mock batch status
PATCH  /api/query/{query_id}/selection → mock save selection
POST   /api/submission/export      → mock export
POST   /api/submission/validate    → mock validate
```

Mỗi endpoint trả `ApiResponse` wrapper chuẩn. W1 là mock data — thay thế bằng real logic ở Contract C5.

---

## 4. DEPENDENCIES

| Cần từ | Ai cung cấp | Trạng thái |
|--------|-------------|-----------|
| `requirements.txt` updated | Contract C1 | ✅ Done |
| `.env` file | Contract C1 | ✅ Done |
| `api_contract.md` | Docs (existing) | ✅ Available |
| `database_schema.md` | Docs (existing) | ✅ Available |

> **Không chặn bởi team khác** — chỉ tạo mock skeleton.

---

## 5. VERIFY CHECKLIST

```powershell
# 1. Chạy backend
uvicorn backend.app:app --reload --port 8000

# 2. Mở Swagger UI
# http://localhost:8000/docs → 10 endpoints hiển thị

# 3. Test health
# GET http://localhost:8000/api/health → {"success": true, "data": {"status": "ok", ...}}

# 4. Test search mock
# POST http://localhost:8000/api/search → body: {"query": "test", "top_k": 10}
# Response phải có: success, data.results[], data.total, meta.query_time_ms

# 5. Test static mount
# GET http://localhost:8000/thumbnails/ → directory exists (404 is OK if empty)

# 6. Lint
ruff check backend/
```

---

## ⏸️ WAIT FOR APPROVE

> **AI NGỪNG SINH CODE TẠI ĐÂY.**
> Chờ User phản hồi "Approve" trước khi tạo file.
