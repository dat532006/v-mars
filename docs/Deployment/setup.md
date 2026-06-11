# V-MARS Setup Guide

> **Mục đích:** Cho thành viên mới dựng môi trường chạy được nhanh nhất. Tài liệu này không thay thế task brief; nó chỉ chuẩn hóa cài đặt, biến môi trường và smoke test.

---

## 1. Yêu cầu máy

### Tối thiểu

- Windows 10/11 hoặc Linux.
- Python 3.11+.
- Node.js 20+ cho frontend.
- 16GB RAM.
- 30GB trống cho data mẫu, cache model và index.
- `ffmpeg` có trong PATH.

### Khuyến nghị

- GPU NVIDIA 8GB+ VRAM.
- CUDA/PyTorch tương thích GPU.
- Docker Desktop + WSL2 nếu dùng Windows.
- SSD để đọc frame/index nhanh.

### Fallback

- Không có GPU: precompute embedding/OCR/ASR trên Colab/Kaggle, tải output về `data/`.
- Không dùng được Docker: chạy backend/frontend local theo phần 4.
- Không được dùng API ngoài: dùng query parser rule-based hoặc Qwen local theo cấu hình offline.

---

## 2. Cấu trúc workspace mong đợi

```text
v-mars/
├── backend/
├── frontend/
├── pipelines/
├── scripts/
├── data/
│   ├── raw/
│   ├── frames/
│   ├── thumbnails/
│   ├── audio/
│   ├── metadata/
│   ├── manifests/
│   ├── embeddings/
│   ├── indexes/
│   └── eval/
├── docs/
├── requirements.txt
├── docker-compose.yml
└── .env
```

Nếu repo chưa có source code, dùng tài liệu này làm checklist khi tạo skeleton tuần 1.

---

## 3. Biến môi trường chuẩn

Tạo `.env` từ `.env.example`.

```env
APP_ENV=local
DATA_ROOT=data
RAW_DIR=data/raw
MANIFEST_DIR=data/manifests
FRAME_DIR=data/frames
THUMBNAIL_DIR=data/thumbnails
AUDIO_DIR=data/audio
METADATA_DIR=data/metadata
EMBEDDING_DIR=data/embeddings
INDEX_DIR=data/indexes

DATASET_RELEASE=sample_v001
DEFAULT_SCOPE_ID=all
DB_URL=sqlite:///data/indexes/v_mars.db
QDRANT_URL=http://localhost:6333
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=vmars
POSTGRES_USER=vmars
POSTGRES_PASSWORD=vmars

OPENCLIP_MODEL=ViT-L-14
OPENCLIP_PRETRAINED=laion2b_s32b_b82k
TOP_K=50
ENABLE_SIGLIP=false
ENABLE_VLM_RERANK=false
ENABLE_EXTERNAL_API=false
```

Không commit `.env` thật. Chỉ commit `.env.example`.

---

## 4. Chạy local không Docker

### Backend

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
```

Smoke test:

```powershell
Invoke-RestMethod http://localhost:8000/api/health
```

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Mở `http://localhost:5173`.

---

## 5. Chạy bằng Docker

```powershell
docker compose up --build
```

Smoke test:

- Backend Swagger: `http://localhost:8000/docs`
- Qdrant dashboard/API: `http://localhost:6333`
- Frontend: `http://localhost:5173`

Nếu Docker lỗi trên Windows:

- Bật WSL2.
- Kiểm tra Docker Desktop đang dùng Linux containers.
- Chạy `docker compose logs backend` để lấy lỗi.

---

## 6. Chuẩn bị data mẫu

Data mẫu phải có nguồn hợp lệ và được ghi manifest:

```text
data/manifests/sample_manifest.csv
release_id,video_id,filename,raw_path,source_url,license,duration,has_audio,notes
sample_v001,video_001,video_001.mp4,data/raw/sample_v001/video_001.mp4,https://...,CC-BY,120,true,"news sample"
```

Quy tắc:

- Không sửa file trong `data/raw/`.
- Không commit video, frame, embedding, index vào Git.
- Mọi output precompute phải có thể rebuild từ manifest.
- Search mặc định dùng `DEFAULT_SCOPE_ID=all`; nếu BTC giới hạn batch, tạo scope manifest theo `docs/Data/data_pipeline.md`.

---

## 7. Chạy pipeline MVP

```powershell
python pipelines/extract_frames.py --input data/raw --output-frames data/frames --output-thumbs data/thumbnails --output-audio data/audio
python pipelines/run_openclip.py --input data/frames --output data/embeddings/openclip
python pipelines/build_index.py --embeddings data/embeddings/openclip/all_embeddings.npy --output data/indexes/openclip_sample_v001_v001.faiss
```

Sau đó chạy search:

```powershell
Invoke-RestMethod -Method Post http://localhost:8000/api/search -Body '{"query":"a person riding a motorbike","top_k":20,"filters":{"scope_id":"all","video_ids":[]}}' -ContentType 'application/json'
```

### 7.1. Build text/metadata DB (W3+ — bắt buộc cho kênh OCR/ASR/object)

Hybrid search cần `data/vmars.db` đã ingest 3 kênh text. DB tạo bởi `init_database()`
khi start server **chỉ có schema rỗng** — phải chạy ingest một lần (và sau mỗi lần
artifact pipeline đổi):

```powershell
$env:PYTHONUTF8="1"
.\.venv\Scripts\python.exe pipelines\build_text_index.py --db-path data\vmars.db `
  --ocr-dir data\ocr --asr-dir data\asr --objects-dir data\objects --metadata-dir data\metadata
```

Counts kỳ vọng với `sample_v001` (artifact W3, batch 2026-06-08) để tự kiểm:

| Mục | Giá trị kỳ vọng |
|---|---|
| `ocr_records` | 1003 (533 frames có text) |
| `asr_segments` | 120 (15 video) |
| `object_instances` | 6015 ingest (6051 raw − 36 dưới ngưỡng confidence) |

Self-verify nhanh:

```powershell
.\.venv\Scripts\python.exe -c "import sqlite3; c=sqlite3.connect('data/vmars.db'); [print(t, c.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]) for t in ['ocr_results','asr_segments','objects']]"
```

---

## 8. Kiểm tra hoàn tất setup

| Check | Pass khi |
|---|---|
| Backend health | `/api/health` trả `status=ok` |
| Static thumbnail | UI load được thumbnail |
| DB schema | Có bảng `videos`, `frames` |
| FAISS index | `openclip_sample_v001_v001.faiss` tồn tại và `ntotal > 0` |
| Search API | Query text trả danh sách frame |
| UI | Gõ query, thấy grid kết quả |
| Log | `search_logs` ghi được query |
| Scope | `/api/search` nhận `filters.scope_id=all` |
| Submission mock | `/api/submission/validate` trả schema validator response |

Nếu một check fail, ghi lỗi vào `docs/Evaluation/experiment_log.md` hoặc issue/task brief tương ứng.
