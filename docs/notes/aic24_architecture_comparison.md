# 📝 Leader W1 — So sánh kiến trúc V-MARS vs Repos tham khảo

> **Ngày phân tích:** 17/5/2026
> **Phân tích bởi:** Leader (Nguyễn Đức Đạt)
> **Repos đã đọc:**
> 1. [NaiveNotNice AIC24](https://github.com/chisngooo/Multimodal-Video-Retrieval-Engine-with-Vision-and-Text) — Team NaiveNotNice, AIC 2024
> 2. [VISIONE](https://github.com/aimh-lab/visione) — AIMH Lab, VBS Champion 2024
> 3. [trnKhanh/AIC24](https://github.com/trnKhanh/AIC24) — Team 51 HCMUS, AIC 2024

---

## 1. So sánh tổng quan kiến trúc

### 1.1 Cấu trúc dự án

| Tiêu chí | V-MARS (hiện tại) | NaiveNotNice AIC24 | VISIONE | trnKhanh AIC24 |
|---|---|---|---|---|
| **Framework** | FastAPI | FastAPI (uvicorn) | Docker + Python services | CLI-based (`aic51-cli`) |
| **DB** | SQLite (12 tables) | Elasticsearch 7.x | Lucene + FAISS | Không rõ (flat file?) |
| **Search** | FAISS IndexFlatIP (planned) | Elasticsearch + CLIP | Lucene text + FAISS vector | CLIP + custom indexing |
| **Frontend** | React + Vite (planned) | Jinja2 templates + static | Web UI (custom) | JavaScript (42%) |
| **Deployment** | Docker Compose | pip + apt (manual) | Docker Compose + GPU | pip install (CLI tool) |
| **Project structure** | `backend/`, `scripts/`, `data/` | `data/`, `utils/`, `static/`, `templates/` | `visione/services/`, `tests/` | `aic51/`, `keyframes/` |
| **CI/CD** | GitHub Actions (lint + test) | ❌ Không có | ❌ Không có | ❌ Không có |

### 1.2 Nhận xét

> **V-MARS có CI/CD vượt trội hơn cả 3 repo tham khảo.** Không repo nào có GitHub Actions.

> **V-MARS có DB schema chi tiết hơn** — 12 tables vs flat files. Tuy nhiên, NaiveNotNice dùng Elasticsearch nên không cần schema SQL.

---

## 2. So sánh chi tiết theo Task Brief yêu cầu

### Task 1.1: Repository & Infrastructure

| Yêu cầu | V-MARS ✅/❌ | NaiveNotNice | VISIONE | trnKhanh | Nhận xét |
|---|---|---|---|---|---|
| Branch strategy | ✅ main + develop | ❌ Chỉ main | ❌ Chỉ main | ❌ Chỉ main | V-MARS tốt hơn |
| `.gitignore` | ✅ Có | ✅ Có | ✅ Có | ✅ Có | Tương đương |
| `requirements.txt` | ✅ Có | ✅ Có + `environment.yml` (conda) | ✅ Có | ❌ Dùng `pyproject.toml` | NaiveNotNice có cả conda — nên cân nhắc |
| `.env.example` | ✅ Có (13 vars) | ❌ Không có | ❌ Config qua `config.yaml` | ❌ Không có | V-MARS tốt hơn |
| Thư mục `pipelines/` | ✅ Có (placeholder) | ❌ Không tách riêng | ✅ `visione/services/analysis/` | ❌ Trong `aic51/` | VISIONE tách service rõ hơn |

**🔍 Insight từ repos:**
- VISIONE dùng `config.yaml` thay vì `.env` → linh hoạt hơn cho nhiều env. **V-MARS nên giữ `.env` cho simplicity** nhưng có thể thêm `config.yaml` cho pipeline params ở W3+.
- trnKhanh dùng `pyproject.toml` + `setup.py` → package installable. **V-MARS đã có `pyproject.toml`** — tốt.

---

### Task 1.2: Docker Environment

| Yêu cầu | V-MARS ✅/❌ | NaiveNotNice | VISIONE | trnKhanh |
|---|---|---|---|---|
| Dockerfile | ✅ python:3.11-slim | ❌ Không có Docker | ✅ Multi-container | ❌ Không có |
| docker-compose.yml | ✅ 1 service | ❌ Không có | ✅ ~10+ services | ❌ Không có |
| GPU support | ❌ Chưa có | ❌ Không | ✅ `nvidia-container-toolkit` | ❌ Không |

**🔍 Insight từ VISIONE:**
- VISIONE dùng **multi-container**: analysis, index, search, web-ui là các services riêng.
- **V-MARS W1 monolith là hợp lý** cho team 5 người. Tách microservices từ W5+ nếu cần scale.
- **⚠️ Cần thêm GPU support** vào `docker-compose.yml` cho W2+ khi chạy model:
  ```yaml
  deploy:
    resources:
      reservations:
        devices:
          - capabilities: [gpu]
  ```

---

### Task 1.3: FastAPI Backend Skeleton

| Yêu cầu | V-MARS ✅/❌ | NaiveNotNice | VISIONE | trnKhanh |
|---|---|---|---|---|
| `/api/search` | ✅ POST, có filters | ✅ uvicorn main:app | ✅ REST API | ✅ CLI search |
| `/api/health` | ✅ Có | ❌ Không | ❌ Không | ❌ Không |
| Response envelope | ✅ `{success, data, message, meta}` | ❌ Flat response | ❌ Không rõ | ❌ CLI output |
| CORS | ✅ Allow all (dev) | ❌ Không mention | ❌ Không mention | ❌ N/A |
| Static mount thumbnails | ✅ `/thumbnails/` | ✅ `/static/` | ✅ `thumbnails/` | ❌ Local files |
| Query batch endpoints | ✅ Mock có | ❌ Không | ❌ Không | ❌ Không |
| Submission endpoints | ✅ Mock có | ❌ Không | ❌ Không | ❌ Không |
| `scope_id` filter | ✅ Có | ❌ Không | ❌ Không | ❌ Không |

**🔍 Insight:**
- **V-MARS có API design hoàn chỉnh hơn cả 3 repo.** Các repo chỉ có search endpoint cơ bản.
- NaiveNotNice dùng `uvicorn main:app` → single file `main.py`. **V-MARS modular hơn** (routes.py, models.py, provider.py).
- **⚠️ NaiveNotNice dùng Elasticsearch** cho keyword search — V-MARS hiện chỉ có FAISS vector search. **Cần thêm BM25/text search từ W3** (dùng `whoosh` hoặc SQLite FTS5 thay vì Elasticsearch để giữ lightweight).

---

### Task 1.4: Database Schema

| Yêu cầu | V-MARS ✅/❌ | NaiveNotNice | VISIONE | trnKhanh |
|---|---|---|---|---|
| videos table | ✅ Có (provenance) | ❌ Elasticsearch docs | ❌ Lucene index | ❌ Không rõ |
| frames table | ✅ Có + release_id | ❌ Elasticsearch docs | ❌ Lucene index | ❌ Flat files |
| OCR/ASR tables | ✅ Có (schema.sql) | ✅ Elasticsearch index | ✅ Lucene index | ❌ Không rõ |
| query_batches | ✅ Có | ❌ Không | ❌ Không | ❌ Không |
| submission_log | ✅ Có | ❌ Không | ❌ Không | ❌ Không |
| data_scopes | ✅ Có | ❌ Không | ❌ Không | ❌ Không |
| Provenance tracking | ✅ release_id, source_url, license | ❌ Không | ❌ Không | ❌ Không |

**🔍 Insight:**
- **V-MARS DB schema phong phú nhất.** Các repo không dùng relational DB — dùng Elasticsearch/Lucene hoặc flat files.
- **Elasticsearch của NaiveNotNice** tốt cho full-text search nhưng nặng (cần Java, ~1GB RAM). **SQLite FTS5** là alternative nhẹ hơn cho V-MARS.
- VISIONE dùng Lucene (Java) — quá nặng cho team 5 người.

---

### Task 1.5: Integration & Support (Benchmark + Validate)

| Yêu cầu | V-MARS ✅/❌ | NaiveNotNice | VISIONE | trnKhanh |
|---|---|---|---|---|
| benchmark.py | ✅ P@K, MRR | ❌ Không có | ❌ Không có | ❌ Không có |
| validate_submission.py | ✅ CSV/JSONL check | ❌ Không có | ❌ Không có | ❌ Không có |
| Manifest CSV | ✅ sample_manifest.csv | ❌ Google Drive data | ❌ Auto import | ❌ Manual keyframes |

**🔍 Insight:**
- **Evaluation tooling là điểm mạnh lớn của V-MARS.** Không repo nào có benchmark scripts.
- VISIONE có pipeline `visione analyze` → tự động hoàn toàn. V-MARS cần hướng tới workflow tương tự ở W4+.

---

## 3. Những gì V-MARS làm TỐT HƠN repos

| Điểm mạnh | Chi tiết |
|---|---|
| ✅ **CI/CD** | GitHub Actions lint + smoke test — không repo nào có |
| ✅ **API Design** | Response envelope, scope filter, query batch — vượt trội |
| ✅ **DB Schema** | 12 tables, provenance tracking — chi tiết nhất |
| ✅ **Evaluation tooling** | benchmark.py + validate_submission.py — không repo nào có |
| ✅ **Config management** | `.env.example` + Pydantic Settings — professional |
| ✅ **Documentation** | Task briefs, contracts, roadmap — rất chuyên nghiệp |
| ✅ **Branch strategy** | main + develop + feature branches — đúng chuẩn |

---

## 4. Những gì V-MARS CẦN CẢI THIỆN (học từ repos)

### 4.1 Ưu tiên cao — Nên làm W2-W3

| Gap | Học từ repo nào | Action item | Tuần |
|---|---|---|---|
| **Thiếu text/keyword search** | NaiveNotNice (Elasticsearch) | Thêm SQLite FTS5 hoặc `whoosh` cho BM25 search | W3 |
| **Thiếu GPU Docker support** | VISIONE | Thêm `deploy.resources.reservations.devices` vào docker-compose | W2 |
| **routes.py quá lớn (465 dòng)** | VISIONE (tách services) | Tách thành `backend/services/search.py`, `submission.py` | W2 |
| **Thiếu CLI pipeline tool** | trnKhanh (`aic51-cli`) | Tạo `pipelines/run_pipeline.py` thay vì chạy scripts rời | W3 |

### 4.2 Ưu tiên trung — Nên làm W4-W5

| Gap | Học từ repo nào | Action item | Tuần |
|---|---|---|---|
| **Chưa có visual similarity search** | VISIONE | Thêm search-by-image mode | W4 |
| **Chưa có temporal query** | VISIONE ("first this, then that") | Thêm temporal query support | W5 |
| **Chưa có config.yaml cho pipeline** | VISIONE | Tạo pipeline config thay vì hardcode params | W4 |

### 4.3 Không cần thay đổi

| Quyết định hiện tại | So với repos | Lý do giữ nguyên |
|---|---|---|
| SQLite thay vì Elasticsearch | NaiveNotNice dùng ES | SQLite nhẹ hơn, đủ cho W1-W4, thêm FTS5 cho text search |
| Monolith thay vì microservices | VISIONE có ~10 services | Team 5 người, không cần microservices W1-W4 |
| Python thay vì Java | VISIONE dùng Lucene (Java) | Team chỉ biết Python, Java quá nặng |
| FastAPI thay vì CLI | trnKhanh dùng CLI tool | Cần web UI cho thi live, CLI không đủ |

---

## 5. Workflow áp dụng

```
Đọc repo → Lấy ý tưởng → Code → Test → Enhance/Fix nếu lỗi
```

### Ý tưởng đã lấy:

1. **NaiveNotNice:** Hybrid search (vector + keyword) → áp dụng W3 khi thêm BM25
2. **VISIONE:** Pipeline CLI (`visione init → import → analyze → index → serve`) → áp dụng W3-W4 khi tạo pipeline orchestration
3. **trnKhanh:** Installable CLI package → V-MARS đã có `pyproject.toml`, có thể mở rộng

### Ý tưởng KHÔNG lấy:

1. **NaiveNotNice:** Elasticsearch → quá nặng, thay bằng SQLite FTS5
2. **VISIONE:** Lucene text encoding → quá phức tạp, dùng FAISS + BM25 đơn giản hơn
3. **trnKhanh:** Flat file storage → V-MARS đã có SQLite tốt hơn

---

## 6. Kết luận

> **V-MARS W1 đã hoàn thành vượt mong đợi so với 3 repo tham khảo.**
> Kiến trúc V-MARS chuyên nghiệp hơn (CI, DB schema, API design, evaluation tools).
> Các gap chính cần bổ sung từ W2-W3: **text search (BM25)**, **GPU Docker**, **routes.py refactor**.

### Checklist sau khi đọc repo ✅

- [x] Kiến trúc NaiveNotNice vs V-MARS — V-MARS modular hơn, thiếu text search
- [x] DB NaiveNotNice dùng Elasticsearch — V-MARS dùng SQLite + sẽ thêm FTS5
- [x] API response format — V-MARS có envelope, repos không có
- [x] VISIONE microservices — không cần cho team 5 người W1-W4
- [x] VISIONE pipeline CLI — hay, nên áp dụng W3-W4
- [x] trnKhanh installable CLI — V-MARS đã có pyproject.toml
- [x] Output: `docs/notes/aic24_architecture_comparison.md` ← file này
