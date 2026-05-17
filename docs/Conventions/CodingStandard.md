# 📜 V-MARS: TIÊU CHUẨN MÃ NGUỒN & GIT (CODING & GIT STANDARD)

> **[DÀNH CHO AI AGENT & DEVELOPER]**
> Toàn bộ code phải tuân thủ tài liệu này. PR vi phạm sẽ bị Reject.

---

## 1. 🌿 QUY ƯỚC GIT & GITHUB

### 1.1. Cấu trúc Nhánh
* **`main`:** Production. Cấm push code trực tiếp, trừ tài liệu docs chung.
* **`develop`:** Staging. Toàn bộ feature merge vào đây để test.

#### 📐 Quy tắc đặt tên nhánh

| Loại | Format | Ví dụ |
|:-----|:-------|:------|
| Feature tuần | `feature/W<tuần>-<tên>-<mô-tả>` | `feature/W1-dat-keyframe-extraction` |
| Pipeline | `pipeline/<module>-<mô-tả>` | `pipeline/ocr-paddleocr-vietocr` |
| Hotfix | `fix/<module>-<tên-lỗi>` | `fix/search-faiss-index-corrupt` |
| Docs | Push thẳng `main` | — |

#### 🚨 Anti-Branch Sprawl
1. **Quy tắc 1-1-1:** Mỗi người chỉ **1 nhánh feature sống** cùng lúc.
2. **Vòng đời:** Tạo đầu tuần → Code + Push → Cuối tuần tạo PR → Merge → Xóa nhánh.

### 1.2. Conventional Commits
Format: `<type>(<scope>): <Mô tả tiếng Việt>`

| Type | Khi nào |
|------|---------|
| `feat` | Thêm tính năng mới |
| `fix` | Sửa lỗi |
| `refactor` | Tái cấu trúc không đổi hành vi |
| `docs` | Cập nhật tài liệu |
| `chore` | Config, Docker, CI/CD |
| `data` | Thay đổi data pipeline/schema |
| `exp` | Experiment/benchmark |

**Ví dụ:**
```
feat(embedding): Thêm SigLIP model song song OpenCLIP
fix(search): Sửa lỗi normalize score trước RRF fusion
data(ocr): Chạy PaddleOCR batch cho 50k frames
exp(rerank): Benchmark Qwen2.5-VL vs MiniCPM-V
```

### 1.3. Pull Request
* PR **không quá 500 dòng thay đổi**.
* **Squash and Merge** khi gộp vào `develop`.

---

## 2. 🐍 QUY ƯỚC VIẾT CODE PYTHON

### 2.1. Cấu trúc Backend (FastAPI)
```
backend/
├── app.py              # FastAPI app initialization
├── config.py           # Settings, environment variables
├── api/
│   └── routes.py       # API endpoints (CHỈ nhận request, gọi service)
├── search/
│   ├── vector_search.py
│   ├── ocr_search.py
│   ├── asr_search.py
│   ├── hybrid_search.py
│   ├── fusion.py       # Score fusion / RRF
│   └── rerank.py       # VLM reranking
├── database/
│   ├── schema.sql
│   └── models.py
├── competition/
│   ├── query_batch.py
│   └── scope.py
├── submission/
│   ├── adapters/
│   ├── validator.py
│   └── exporter.py
└── utils/
    ├── embedding.py    # Model loading, encoding
    └── translation.py  # VI↔EN translation
```

### 2.2. Naming Convention

| Đối tượng | Quy tắc | Ví dụ |
|-----------|---------|-------|
| File/module | `snake_case` | `vector_search.py` |
| Class | `PascalCase` | `HybridSearchEngine` |
| Function | `snake_case` + bắt đầu bằng **động từ** | `search_by_text()`, `extract_frames()` |
| Constant | `UPPER_SNAKE_CASE` | `OPENCLIP_MODEL_NAME` |
| Variable | `snake_case` | `frame_embeddings` |

### 2.3. Type Hints (BẮT BUỘC)
```python
# ✅ Đúng
def search_frames(query: str, top_k: int = 20) -> list[dict]:
    ...

# ❌ Sai — thiếu type hints
def search_frames(query, top_k=20):
    ...
```

### 2.4. API Response Format
```json
{
  "success": true,
  "data": {
    "results": [...],
    "total": 150
  },
  "message": "Tìm kiếm thành công",
  "meta": {
    "query_time_ms": 342,
    "models_used": ["openclip", "ocr_bm25"]
  }
}
```

---

## 3. ⚛️ QUY ƯỚC FRONTEND (REACT)

### 3.1. Component Structure
```
frontend/src/
├── components/
│   ├── SearchBox.tsx
│   ├── ResultGrid.tsx
│   ├── VideoPreview.tsx
│   ├── FilterPanel.tsx
│   └── SubmitPanel.tsx
├── hooks/
│   └── useSearch.ts
├── stores/
│   └── searchStore.ts    # Zustand
├── utils/
│   └── api.ts
└── App.tsx
```

### 3.2. Rules
* **Zustand** cho state management (không Redux).
* Mọi API call bọc trong custom hook.
* Grid phải dùng **virtualization** (react-window) khi >50 items.
* **Keyboard shortcuts** phải hoạt động: Ctrl+Enter = search, Arrow keys = navigate, Enter = select.

---

## 4. 📊 QUY ƯỚC DATA & PIPELINE

### 4.1. Pipeline Scripts
* Mỗi script = 1 file = 1 nhiệm vụ duy nhất.
* Đầu mỗi script phải có docstring mô tả Input/Output.
* Progress bar bắt buộc (dùng `tqdm`).
* Lưu kết quả intermediate để resume nếu bị crash.

### 4.2. Data Directory
```
data/
├── raw/            # Video/ảnh gốc — KHÔNG CHỈNH SỬA
├── manifests/      # Dataset release + sample/BTC manifests
├── frames/         # Keyframe extracted
├── thumbnails/     # Thumbnail nhỏ cho UI
├── audio/          # Audio tracks extracted
├── metadata/       # JSON metadata
├── embeddings/     # .npy hoặc .pkl
├── indexes/        # FAISS/Qdrant snapshots
└── eval/           # queries.jsonl + benchmark reports
```

**Quy tắc:** Thư mục `raw/` là **read-only**. Không bao giờ sửa/xóa file trong raw/.
Mọi API search/submit phải nhận `scope_id` hoặc `video_ids` theo `docs/Architecture/api_contract.md`.
