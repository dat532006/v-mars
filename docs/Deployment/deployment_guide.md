# V-MARS Deployment Guide

> **Mục đích:** Chuẩn hóa cách chạy V-MARS ổn định trước sơ tuyển/chung kết. Tài liệu này ưu tiên reproducibility hơn tốc độ thử nghiệm.

---

## 1. Deployment target

| Target | Khi dùng | Cấu hình |
|---|---|---|
| Local MVP | Tuần 1-2 | FastAPI + SQLite + FAISS + React |
| Local production | Trước sơ tuyển | FastAPI + PostgreSQL + Qdrant + React build |
| Competition offline | Khi không chắc internet/API | Local models, no external API, FAISS fallback |
| Backup UI | Khi frontend lỗi sát giờ | Streamlit/Gradio hoặc Swagger/manual API |

---

## 2. Nguyên tắc deploy

- Không deploy nếu không có `data/indexes/` version rõ ràng.
- Không rebuild index trong lúc thi nếu không bắt buộc.
- Mọi model lớn phải preload trước mock/thi.
- Rerank VLM mặc định có toggle; không bật bắt buộc cho mọi query.
- Submission export phải kiểm tra format ngay sau khi BTC công bố.

---

## 3. Docker compose production đề xuất

```yaml
services:
  backend:
    build: .
    command: uvicorn backend.app:app --host 0.0.0.0 --port 8000
    ports:
      - "8000:8000"
    env_file: .env
    volumes:
      - ./data:/app/data
      - ./models:/app/models
    depends_on:
      - postgres
      - qdrant

  postgres:
    image: postgres:16
    environment:
      POSTGRES_DB: vmars
      POSTGRES_USER: vmars
      POSTGRES_PASSWORD: vmars
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  qdrant:
    image: qdrant/qdrant:latest
    ports:
      - "6333:6333"
    volumes:
      - qdrant_data:/qdrant/storage

volumes:
  postgres_data:
  qdrant_data:
```

MVP có thể bỏ `postgres` và `qdrant`, dùng SQLite + FAISS.

---

## 4. Build và chạy

```powershell
docker compose build
docker compose up -d
docker compose ps
```

Health checks:

```powershell
Invoke-RestMethod http://localhost:8000/api/health
Invoke-RestMethod http://localhost:6333/collections
```

Frontend production:

```powershell
cd frontend
npm install
npm run build
```

Backend có thể serve `frontend/dist` hoặc dùng `npm run preview` trong mock local.

---

## 5. Index và database deployment

### FAISS MVP

```text
data/indexes/
├── openclip_v001.faiss
├── siglip_v001.faiss
├── frame_metadata_v001.json
└── v_mars_v001.db
```

Không overwrite index đang dùng. Khi rebuild:

1. Tạo version mới `v002`.
2. Chạy smoke test.
3. Chuyển symlink/config sang version mới.
4. Giữ version cũ để rollback.

### Qdrant/PostgreSQL production

- Snapshot Qdrant sau khi upload xong.
- Dump PostgreSQL schema + metadata.
- Lưu config `index_version`, `dataset_release`, `model_version`.

---

## 6. Competition offline mode

Set `.env`:

```env
ENABLE_EXTERNAL_API=false
ENABLE_VLM_RERANK=false
ENABLE_SIGLIP=true
VECTOR_BACKEND=faiss
TEXT_BACKEND=sqlite
```

Runtime kỳ vọng:

- Search không rerank: dưới 500ms đến 2s tùy corpus.
- UI grid 100 item mượt.
- Agent fallback chạy all-tools + RRF, không phụ thuộc LLM API.

---

## 7. Rollback plan

| Lỗi | Rollback |
|---|---|
| Qdrant không chạy | Chuyển `VECTOR_BACKEND=faiss` |
| PostgreSQL lỗi | Chuyển SQLite snapshot |
| VLM OOM/chậm | Tắt `ENABLE_VLM_RERANK` |
| Frontend lỗi | Dùng Swagger/backup UI |
| Metadata mismatch | Quay lại index/database version trước |
| API ngoài bị chặn | Tắt external API, dùng rule-based query parse |

---

## 8. Pre-competition checklist

- [ ] `docker compose up -d` chạy lại từ máy sạch.
- [ ] `/api/health` pass.
- [ ] UI search được 10 query mẫu.
- [ ] Search similar hoạt động.
- [ ] Preview video đúng timestamp.
- [ ] Submit/export ghi log đúng.
- [ ] Benchmark gần nhất đã chạy và lưu trong `docs/Evaluation/experiment_log.md`.
- [ ] Có bản backup index/database.
- [ ] Có chế độ offline không dùng API ngoài.
