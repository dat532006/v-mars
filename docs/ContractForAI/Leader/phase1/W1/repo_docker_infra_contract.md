# 📜 CONTRACT C1 — Repository & Docker Infrastructure Setup

> **Role:** Leader / System Architect
> **Phase:** 1 — Foundation | **Tuần:** W1
> **Task Brief ref:** `docs/TaskBrief/Leader/phase1/w1.md` → Task 1.1, 1.1A, 1.2
> **Ngày tạo:** 17/5/2026
> **Trạng thái:** ✅ ĐÃ APPROVE (17/5/2026 16:03)

---

## 1. CHECKLIST PLAN

### Task 1.1: Repository Infrastructure

| # | Việc | File | Status |
|---|------|------|--------|
| 1 | Cập nhật `.gitignore` — bổ sung pattern data subdir tracking | `[MODIFY] .gitignore` | ⬜ |
| 2 | Cập nhật `.env.example` — thêm DB_PATH, METADATA_DIR, AUDIO_DIR, EMBEDDING_DIR | `[MODIFY] .env.example` | ⬜ |
| 3 | Cập nhật `requirements.txt` — bổ sung packages còn thiếu theo TechStack.md (tqdm, Pillow, python-multipart, openpyxl) | `[MODIFY] requirements.txt` | ⬜ |
| 4 | Tạo `.gitkeep` cho các data subdirs cần track | Verify các thư mục `data/` | ⬜ |
| 5 | Set branch protection `main` (thủ công trên GitHub) | GitHub settings | ⬜ |
| 6 | Invite thành viên vào repo | GitHub settings | ⬜ |

### Task 1.1A: Registration Owner + Checklist

| # | Việc | File | Status |
|---|------|------|--------|
| 7 | Cập nhật `registration_checklist.md` — đánh dấu đã đăng ký, ghi owner, backup | `[MODIFY] docs/Competition/registration_checklist.md` | ⬜ |

### Task 1.2: Docker Environment

| # | Việc | File | Status |
|---|------|------|--------|
| 8 | Cập nhật `Dockerfile` — thêm `libsndfile1` cho audio processing, optimize layer caching | `[MODIFY] Dockerfile` | ⬜ |
| 9 | Cập nhật `docker-compose.yml` — mount thêm `pipelines/`, `scripts/`, `docs/` volumes, thêm restart policy | `[MODIFY] docker-compose.yml` | ⬜ |
| 10 | Tạo `.env` từ `.env.example` (local only, không commit) | `.env` (gitignored) | ⬜ |
| 11 | Verify: `docker-compose up --build` → `localhost:8000/docs` accessible | Manual test | ⬜ |

---

## 2. RISK ASSESSMENT

| Rủi ro | Xác suất | Tác động | Giải pháp |
|--------|----------|----------|-----------|
| **Docker build chậm trên Windows** (~10-20 phút lần đầu) | Cao | Trung bình | Tận dụng pip cache layer (COPY requirements.txt trước COPY .), dùng `--no-cache-dir` |
| **`faiss-cpu` build lỗi trên Docker** | Thấp | Cao | Package này có wheel sẵn cho python:3.11-slim, nếu lỗi → skip trong Docker (dùng local) |
| **`open-clip-torch` quá nặng trong Docker** (~2GB download) | Trung bình | Trung bình | W1 chỉ cần FastAPI skeleton chạy, model loading là optional. Tách `requirements-pipeline.txt` nếu cần |
| **Conflict `.gitignore` khi team push** | Thấp | Thấp | `.gitignore` chuẩn đã có, chỉ bổ sung minor |
| **`.env` bị commit nhầm** | Thấp | Cao | `.gitignore` đã có `.env`, double-check |
| **Port 8000 bị chiếm** | Thấp | Thấp | Đổi port trong docker-compose hoặc dùng `--port 8001` |

**Đặc biệt — Không có rủi ro data:**
- Contract này KHÔNG đụng vào `data/raw/` (READ-ONLY)
- KHÔNG rebuild index nào
- KHÔNG xóa file precompute nào
- Chỉ tạo/sửa file infra config

---

## 3. MÔ PHỎNG CODE (SKELETON)

### 3.1. `.env.example` (bổ sung)

```env
# === Existing ===
OPENCLIP_MODEL=ViT-L-14
OPENCLIP_PRETRAINED=laion2b_s32b_b82k
FAISS_INDEX_PATH=data/indexes/openclip_sample_v001_v001.faiss
FRAME_DIR=data/frames
THUMBNAIL_DIR=data/thumbnails
TOP_K=20
DATASET_RELEASE=sample_v001
DEFAULT_SCOPE_ID=all
ENABLE_EXTERNAL_API=false

# === New: Database ===
DB_PATH=data/vmars.db

# === New: Pipeline dirs ===
METADATA_DIR=data/metadata
AUDIO_DIR=data/audio
EMBEDDING_DIR=data/embeddings

# === New: Server ===
HOST=0.0.0.0
PORT=8000
DEBUG=true
CORS_ORIGINS=http://localhost:5173,http://localhost:3000
```

### 3.2. `requirements.txt` (bổ sung)

```txt
# Core backend
fastapi
uvicorn[standard]
pydantic
pydantic-settings
python-dotenv
python-multipart

# Data / retrieval baseline
numpy>=1.24
pandas
opencv-python
faiss-cpu
open-clip-torch>=2.24.0
Pillow>=10.0
tqdm

# Pipeline
scenedetect[opencv]

# Evaluation & fusion
ranx

# Query batch / submission adapters
openpyxl

# Linting
ruff
```

### 3.3. `Dockerfile` (cập nhật)

```dockerfile
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libgl1 \
    libsndfile1 \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Cache pip layer — chỉ rebuild khi requirements thay đổi
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

### 3.4. `docker-compose.yml` (cập nhật)

```yaml
services:
  backend:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
      - ./backend:/app/backend
      - ./pipelines:/app/pipelines
      - ./scripts:/app/scripts
    env_file:
      - .env
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/health"]
      interval: 30s
      timeout: 10s
      retries: 3
```

### 3.5. `.gitignore` (bổ sung)

```gitignore
# (append these lines)

# Database
*.db
*.sqlite
*.sqlite3

# Notebooks
.ipynb_checkpoints/
notebooks/
```

---

## 4. DEPENDENCIES

| Cần từ | Ai cung cấp | Trạng thái |
|--------|-------------|-----------|
| GitHub repo access | Leader (bản thân) | ✅ Đã có |
| Branch protection settings | Leader (thủ công trên GitHub) | ⬜ Cần làm |
| Danh sách thành viên repo | Leader | ⬜ Cần invite |
| Không phụ thuộc code từ team khác | — | ✅ |

> **Lưu ý:** Contract C1 là **không có dependency chặn** — có thể bắt đầu ngay.

---

## 5. VERIFY CHECKLIST (CHẠY SAU KHI CODE)

```powershell
# 1. Verify .env
Copy-Item .env.example .env
# Kiểm tra các biến mới có trong .env

# 2. Verify Docker build
docker-compose up --build

# 3. Verify backend chạy
# Truy cập http://localhost:8000/docs → Swagger UI hiển thị
# Truy cập http://localhost:8000/api/health → {"status": "ok"}

# 4. Verify healthcheck
docker-compose ps
# backend phải ở trạng thái "Up (healthy)"

# 5. Verify lint
ruff check .

# 6. Verify .gitignore
git status
# .env KHÔNG xuất hiện trong untracked files
```

---

## ⏸️ WAIT FOR APPROVE

> **AI NGỪNG SINH CODE TẠI ĐÂY.**
> Chờ User phản hồi "Approve" hoặc "Bắt đầu sinh code" trước khi đụng vào Source Code.

**Tóm tắt thay đổi:**
- 6 files `[MODIFY]`: `.gitignore`, `.env.example`, `requirements.txt`, `Dockerfile`, `docker-compose.yml`, `registration_checklist.md`
- 0 files `[NEW]`
- 0 files `[DELETE]`
- **Không đụng source code** (backend/, frontend/, pipelines/)
- **Không đụng data/** (READ-ONLY respected)
