# 📜 CONTRACT C5 — Search Engine Integration (FAISS → API)

> **Role:** Leader / System Architect
> **Phase:** 1 — Foundation | **Tuần:** W1
> **Task Brief ref:** `docs/TaskBrief/Leader/phase1/w1.md` → Task 1.5c,d
> **Retrieval ref:** `docs/TaskBrief/RetrievalEngineer/phase1/w1.md` → Task 1.7
> **Ngày tạo:** 17/5/2026
> **Trạng thái:** ✅ ĐÃ APPROVE (17/5/2026 16:30)

---

## 1. MỤC TIÊU

Tạo **search engine abstraction layer** để:
- Retrieval Engineer có interface rõ ràng để implement (`VectorSearchEngine`)
- API routes gọi search engine thật thay vì mock data
- Hỗ trợ **mock mode** (khi chưa có FAISS index) và **real mode** (khi có)
- Kết nối database để enrich search results với frame metadata

---

## 2. CHECKLIST PLAN

| # | Việc | File | Status |
|---|------|------|--------|
| 1 | Tạo `backend/search/__init__.py` | `[NEW]` | ⬜ |
| 2 | Tạo `backend/search/engine.py` — Abstract base + MockSearchEngine + VectorSearchEngine skeleton | `[NEW]` | ⬜ |
| 3 | Tạo `backend/search/provider.py` — Singleton provider: auto-detect mock vs real mode | `[NEW]` | ⬜ |
| 4 | Modify `backend/api/routes.py` — `/api/search` gọi engine thay vì mock | `[MODIFY]` | ⬜ |
| 5 | Modify `backend/app.py` — Lifespan init search engine | `[MODIFY]` | ⬜ |
| 6 | Xóa `backend/search/.gitkeep` | `[DELETE]` | ⬜ |
| 7 | Verify: server chạy mock mode khi chưa có index | Test | ⬜ |
| 8 | Verify: API response format không đổi | Test | ⬜ |

**Tổng: 3 files [NEW], 2 files [MODIFY], 1 file [DELETE]**

---

## 3. RISK ASSESSMENT

| Rủi ro | Xác suất | Tác động | Giải pháp |
|--------|----------|----------|-----------|
| FAISS index chưa có | Cao (W1) | Thấp | MockSearchEngine trả demo data từ DB |
| OpenCLIP model quá nặng load | Trung bình | Trung bình | Lazy load trong provider, timeout warning |
| Retrieval Engineer code conflict | Thấp | Trung bình | Leader tạo interface, Retrieval implement `search_by_text()` |
| Mock → Real chuyển đổi thiếu field | Trung bình | Trung bình | Cùng return type `list[SearchResult]` |

---

## 4. MÔ PHỎNG CODE

### 4.1. `backend/search/engine.py` (~120 dòng)

```python
class BaseSearchEngine(ABC):
    @abstractmethod
    def search_by_text(self, query, top_k, video_ids=None) -> list[dict]: ...

    @abstractmethod
    def search_by_frame(self, frame_id, top_k) -> list[dict]: ...

class MockSearchEngine(BaseSearchEngine):
    """Uses database demo data when no FAISS index available."""
    def search_by_text(self, query, top_k, video_ids=None):
        # Query frames from DB, return as SearchResult format
        ...

class VectorSearchEngine(BaseSearchEngine):
    """Real FAISS-based search — Retrieval Engineer implements details."""
    def __init__(self, index_path, metadata_path, model_name, pretrained):
        # Load FAISS index + OpenCLIP model
        ...
```

### 4.2. `backend/search/provider.py` (~40 dòng)

```python
_engine: BaseSearchEngine | None = None

def init_search_engine() -> BaseSearchEngine:
    """Auto-detect: if FAISS index exists → VectorSearchEngine, else → MockSearchEngine."""

def get_search_engine() -> BaseSearchEngine:
    """Get singleton search engine instance."""
```

### 4.3. `backend/api/routes.py` changes

```python
# BEFORE (mock):
results = _mock_results(request.query, request.top_k)

# AFTER (engine):
from backend.search.provider import get_search_engine
engine = get_search_engine()
results = engine.search_by_text(request.query, request.top_k, video_ids=...)
```

### 4.4. `backend/app.py` lifespan changes

```python
@asynccontextmanager
async def lifespan(app: FastAPI):
    from backend.search.provider import init_search_engine
    init_search_engine()  # auto-detect mock vs real
    yield
```

---

## 5. DEPENDENCIES

| Cần từ | Ai cung cấp | Trạng thái |
|--------|-------------|-----------|
| API routes (C2) | Leader | ✅ Done |
| Database + demo data (C3) | Leader | ✅ Done |
| FAISS index | Retrieval Engineer | ⬜ Chưa có → auto-fallback MockEngine |
| `frame_metadata.json` | Retrieval Engineer | ⬜ Chưa có → dùng DB |

---

## 6. VERIFY CHECKLIST

```powershell
# 1. Server khởi động (mock mode — no FAISS index)
.venv\Scripts\python.exe -m uvicorn backend.app:app --port 8000
# Log phải ghi: "[search] Mode: mock (FAISS index not found)"

# 2. Search API trả kết quả từ DB
# POST /api/search {"query": "test", "top_k": 5}
# Response: success=true, data.results có frame_id từ demo data

# 3. Response format không đổi
# Vẫn có: success, data.results[], data.total, meta.query_time_ms

# 4. Health endpoint hiển thị search mode
# GET /api/health → models_loaded: [] (mock mode)
```

---

## ⏸️ WAIT FOR APPROVE
