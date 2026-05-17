# V-MARS — Vietnamese Multimedia AI Retrieval System

Hệ thống truy vấn video đa phương thức sử dụng AI, cho phép tìm kiếm nội dung video bằng ngôn ngữ tự nhiên (tiếng Việt & tiếng Anh). V-MARS kết hợp nhiều kênh truy xuất — hình ảnh, văn bản trên khung hình (OCR), giọng nói (ASR), phát hiện đối tượng — để trả về các keyframe phù hợp nhất với câu truy vấn.

## Cuộc thi

**AI Challenge HCM City 2026** — Hạng mục: Video Retrieval (Truy vấn Video)

Hệ thống được thiết kế để tham gia vòng sơ tuyển và chung kết cuộc thi, hỗ trợ 2 dạng bài:
- **KIS (Known Item Search):** Tìm 1 khung hình cụ thể từ mô tả
- **AVS (Ad-hoc Video Search):** Tìm tập khung hình liên quan đến chủ đề

## Nhóm phát triển

**NgMienNuiChat** — Đại học Khoa học Tự nhiên TP.HCM (HCMUS)

| STT | Thành viên | Vai trò |
|-----|------------|---------|
| 1 | Nguyễn Đức Đạt | Leader / System Architect |
| 2 | Võ Văn Cường | Backend / Retrieval Engineer |
| 3 | Tô Lãng Nghị | Multimedia Processing Engineer |
| 4 | Ngô Gia Minh | UI Engineer |
| 5 | Đỗ Nguyên Tiến Phú | LLM / NLP Engineer |

## Kiến trúc hệ thống

```
┌─────────────────────────────────────────────────────┐
│                   Frontend (React)                  │
│              Search UI + Result Viewer              │
└──────────────────────┬──────────────────────────────┘
                       │ REST API
┌──────────────────────▼──────────────────────────────┐
│                FastAPI Backend (:8000)               │
│  ┌──────────┐  ┌───────────┐  ┌──────────────────┐  │
│  │  Search   │  │  Query    │  │  Submission      │  │
│  │  Engine   │  │  Batch    │  │  Export/Validate  │  │
│  └────┬─────┘  └───────────┘  └──────────────────┘  │
│       │                                              │
│  ┌────▼─────┐  ┌───────────┐  ┌──────────────────┐  │
│  │  FAISS   │  │  SQLite   │  │  Static Files    │  │
│  │  Index   │  │  Database  │  │  (thumbnails)    │  │
│  └──────────┘  └───────────┘  └──────────────────┘  │
└──────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────┐
│              Offline Pipelines                        │
│  M01 Keyframe  → M02 OpenCLIP  → M03 OCR → M04 ASR  │
│  M05 Objects   → M06 Captions  → M07 FAISS Index     │
└──────────────────────────────────────────────────────┘
```

### Thành phần chính

| Module | Mô tả | Công nghệ |
|--------|-------|-----------|
| **Backend API** | REST API xử lý search, submit, query batch | FastAPI, Pydantic v2 |
| **Search Engine** | Vector search + text search kết hợp | FAISS, OpenCLIP ViT-L/14 |
| **Database** | Lưu metadata video, frame, OCR, ASR | SQLite (WAL mode) |
| **Keyframe Extraction** | Tách khung hình từ video bằng scene detection | FFmpeg, PySceneDetect |
| **OCR Pipeline** | Nhận diện chữ tiếng Việt trên khung hình | PaddleOCR + VietOCR |
| **ASR Pipeline** | Chuyển giọng nói thành văn bản | Faster-Whisper Large V3 |
| **Object Detection** | Phát hiện đối tượng trong khung hình | YOLOv8m |
| **Frontend** | Giao diện tìm kiếm và xem kết quả | React + Vite |

## Cấu trúc thư mục

```
v-mars/
├── backend/                 # FastAPI backend
│   ├── app.py               # Entry point
│   ├── config.py             # Pydantic Settings (.env)
│   ├── api/                  # Routes + Pydantic models
│   ├── search/               # Search engine (Mock / FAISS+OpenCLIP)
│   └── database/             # SQLite schema + connection
├── frontend/                 # React UI
├── pipelines/                # Offline processing scripts (M01-M07)
├── scripts/                  # Utility scripts
│   ├── init_db.py            # Khởi tạo database + demo data
│   ├── benchmark.py          # Đánh giá P@5/P@10/MRR
│   └── validate_submission.py # Kiểm tra file nộp bài
├── data/
│   ├── raw/                  # Video gốc (READ-ONLY)
│   ├── frames/               # Keyframes đã tách
│   ├── thumbnails/           # Thumbnails 150x150
│   ├── audio/                # Audio tracks (.wav)
│   ├── metadata/             # Metadata JSON per video
│   ├── embeddings/           # Vector embeddings (.npy)
│   ├── indexes/              # FAISS index files
│   ├── manifests/            # Dataset manifest CSV
│   └── eval/                 # Queries + benchmark reports
├── docs/                     # Tài liệu kiến trúc, pipeline, đánh giá
├── submissions/              # File nộp bài cuộc thi
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## Cài đặt & Chạy

### Yêu cầu

- Python 3.11+
- FFmpeg (cho xử lý video/audio)
- Git

### Bước 1: Clone repo

```bash
git clone https://github.com/<org>/v-mars.git
cd v-mars
git checkout develop
```

### Bước 2: Tạo virtual environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux/macOS
source .venv/bin/activate
```

### Bước 3: Cài dependencies

```bash
pip install -r requirements.txt
```

### Bước 4: Cấu hình environment

```bash
cp .env.example .env
# Chỉnh sửa .env nếu cần (mặc định đã OK cho development)
```

### Bước 5: Khởi tạo database

```bash
# Tạo database với demo data (5 video, 50 frames)
python scripts/init_db.py --demo

# Hoặc tạo database trống
python scripts/init_db.py
```

### Bước 6: Chạy backend

```bash
uvicorn backend.app:app --reload --port 8000
```

Truy cập:
- **Swagger UI:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/api/health

### Chạy bằng Docker (thay thế)

```bash
docker-compose up --build
```

## API Endpoints

| Method | Endpoint | Mô tả |
|--------|----------|-------|
| `GET` | `/api/health` | Kiểm tra trạng thái hệ thống |
| `POST` | `/api/search` | Tìm kiếm bằng text query |
| `POST` | `/api/search/similar` | Tìm frame tương tự |
| `GET` | `/api/frame/{frame_id}` | Chi tiết metadata frame |
| `POST` | `/api/submit` | Ghi nhận submission |
| `POST` | `/api/query-batch/import` | Import danh sách query |
| `GET` | `/api/query-batch/{batch_id}` | Trạng thái query batch |
| `PATCH` | `/api/query/{query_id}/selection` | Lưu câu trả lời đã chọn |
| `POST` | `/api/submission/export` | Xuất file nộp bài |
| `POST` | `/api/submission/validate` | Kiểm tra file nộp bài |

## Scripts

```bash
# Benchmark: đánh giá chất lượng tìm kiếm
python scripts/benchmark.py --queries data/eval/sample_queries.jsonl

# Validate: kiểm tra file nộp bài trước khi submit
python scripts/validate_submission.py submissions/sub_001.csv
```

## Tech Stack

| Layer | Công nghệ |
|-------|-----------|
| Backend | Python 3.11, FastAPI, Pydantic v2 |
| Database | SQLite (FTS5) |
| Vector Search | FAISS (IndexFlatIP) |
| Visual Embedding | OpenCLIP ViT-L/14 |
| OCR | PaddleOCR + VietOCR |
| ASR | Faster-Whisper Large V3 |
| Object Detection | YOLOv8m |
| Frontend | React, Vite |
| Containerization | Docker, Docker Compose |

## License

Dự án phục vụ mục đích học tập và thi đấu AI Challenge HCM City 2026.
