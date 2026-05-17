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

## 2. SO SÁNH THUẬT TOÁN SEARCH (CHI TIẾT)

### 2.1 Ý tưởng Search của V-MARS

V-MARS thiết kế **Hybrid Multi-Channel Retrieval** với 4 giai đoạn:

```
Query → M08 Parse → M09 Hybrid Retrieval → M10 RRF Fusion → M11 VLM Rerank → Top K
```

**Chi tiết pipeline:**

| Giai đoạn | Module | Thuật toán | Công cụ |
|---|---|---|---|
| **1. Query Understanding** | M08 | LLM parse query → `QueryPlan{query_type, channels, filters}` | Gemini API / local Qwen |
| **2. Vector Search** | M09 ch.1 | Text → OpenCLIP encode → FAISS cosine similarity → top_k×3 | OpenCLIP `ViT-L-14` + FAISS `IndexFlatIP` |
| **3. Text Search** | M09 ch.2 | BM25 keyword match trên OCR text + ASR transcript | SQLite FTS5 (W3+) |
| **4. Object Filter** | M09 ch.3 | Metadata filter (object count, color, position) | SQLite query |
| **5. Caption Search** | M09 ch.4 | Semantic match trên caption text | SQLite FTS5 / vector (W4+) |
| **6. Fusion** | M10 | **RRF** (Reciprocal Rank Fusion) k=60, không cần normalize | Custom Python |
| **7. VLM Rerank** | M11 | VLM (Gemini/Qwen2-VL) score top 10-30 candidates | API hoặc local model |

**Code hiện tại (`engine.py`):**
```python
# W1: Chỉ có Vector Search (channel 1)
class VectorSearchEngine:
    # OpenCLIP encode text → FAISS IndexFlatIP search
    def search_by_text(query, top_k=20, video_ids=None):
        text_features = model.encode_text(tokenizer([query]))
        text_features /= text_features.norm(...)  # L2 normalize
        scores, indices = index.search(query_vec, search_k)
        # filter by video_ids nếu có
        return results

    # Reconstruct frame vector → FAISS search similar
    def search_by_frame(frame_id, top_k=20):
        vec = index.reconstruct(idx)
        scores, indices = index.search(vec, top_k + 1)
```

**RRF Fusion đã có plan (`ranking_fusion.md`):**
```python
def rrf(ranked_lists, k=60):
    scores = {}
    for ranked_list in ranked_lists:
        for rank, doc_id in enumerate(ranked_list, 1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)
```

---

### 2.2 Thuật toán Search của NaiveNotNice AIC24

NaiveNotNice dùng **Multi-Model Ensemble + Elasticsearch**, phức tạp nhất trong 3 repos:

```
Query → Translation(VI→EN) → [8 CLIP models song song] + [Elasticsearch OCR/ASR/OD] → kết quả riêng lẻ
```

**Chi tiết từ source code `main.py`:**

| Search Mode | Thuật toán | Endpoint | Models |
|---|---|---|---|
| **CLIP text search** | Text → CLIP encode → FAISS `.bin` search, k=400 | `/clip?faiss=N` | **8 models** chọn qua param `faiss` (1-7) |
| **Image similarity** | Image → CLIP encode → FAISS image search, k=400 | `/img?imgid=N&faiss=N` | Cùng 8 models |
| **OCR search** | Query → Elasticsearch `search_by_ocr()`, 180 results | `/ocr` | Elasticsearch 7.x index `ocr` |
| **ASR search** | Query → Elasticsearch `search_by_asr()` | `/asr` | Elasticsearch 7.x index `asr` |
| **Object Detection** | Query → Elasticsearch `search_by_od()` | `/od` | Elasticsearch 7.x |
| **Image Captioning** | Text → RoBERTa encode → FAISS (`robert.bin` + `is.bin`) | `/ic` | RoBERTa model |

**8 CLIP models họ load:**

| Model | Config key | Kiến trúc | Pretrained |
|---|---|---|---|
| `bigg14_laion` | `faiss=1` | ViT-bigG-14 | LAION-2B |
| `bigg14_datacomp` | `faiss=2` | ViT-bigG-14 | DataComp-1B |
| `g14_laion` | `faiss=3` | ViT-g-14 | LAION-2B |
| `h14_quickgelu` | `faiss=4` | ViT-H-14-378-quickgelu | dfn5b |
| `h14_apple` | `faiss=5` | ViT-H-14-378 | Apple DFN5B |
| `l14` | `faiss=6` | ViT-L/14@336px | OpenAI |
| `b32` | `faiss=7` | ViT-B/32 | OpenAI |
| `robert` | `faiss=0` | RoBERTa (Image Captioning) | Custom |

**⚠️ Điểm yếu của NaiveNotNice:**
- **KHÔNG có fusion tự động.** User phải chọn model bằng tay qua dropdown `faiss=1..7`.
- **KHÔNG có RRF/reranking.** Mỗi search mode trả kết quả riêng, không kết hợp.
- **Query translation thủ công.** Dùng `Translation()` class nhưng không rõ cơ chế.
- **1000+ dòng `main.py`** — code lặp lại rất nhiều (mỗi model copy-paste if/elif).

---

### 2.3 Thuật toán Search của VISIONE (VBS Champion 2024)

VISIONE là hệ thống mature nhất, dùng **Multi-Modal Router + Lucene + FAISS:**

```
Query → Router phân loại → [Text encoding | Visual similarity | Object query | Temporal] → Lucene/FAISS → UI
```

**Các search mode (từ README features):**

| Mode | Thuật toán | Chi tiết |
|---|---|---|
| **Text-to-Video** | Multilingual text → visual embedding → FAISS | Hỗ trợ nhiều ngôn ngữ |
| **Visual Similarity** | Image → visual embedding → FAISS KNN | Search by image |
| **Object Search** | Object name + count + color + position → Lucene query | Structured query trên metadata |
| **Temporal Query** | "First this, then that" → sequence matching | 2 queries liên tiếp theo thời gian |
| **Keyframe Browse** | Video → timeline → click frame | Manual browsing |

**Pipeline: `visione init → import → analyze → index → serve`**
- `visione/services/analysis/` — GPU Docker containers chạy từng analysis
- `visione/services/index/` — Build Lucene (text) + FAISS (vector) indexes
- `visione/services/router/` — Search router
- `visione/services/web-ui/` — Frontend

---

### 2.4 Thuật toán Search của trnKhanh AIC24

trnKhanh có kiến trúc đơn giản nhất, CLI-based:

```
Query → CLI search → CLIP encode → Index search → JSON output
```

**Plan trong README:**
- ✅ Import videos → Process → Index → Search → REST API
- Dùng Python 57.5% + JavaScript 42% (có WebUI)
- Folder `aic51/` chứa core logic
- Folder `keyframes/L01_V001` — sample keyframes

**Không đủ source code public** để phân tích chi tiết thuật toán. Tuy nhiên từ structure, có khả năng họ dùng CLIP + FAISS tương tự V-MARS.

---

### 2.5 So sánh tổng hợp thuật toán Search

| Tiêu chí | V-MARS | NaiveNotNice | VISIONE | trnKhanh |
|---|---|---|---|---|
| **Visual models** | OpenCLIP ViT-L-14 (1 model) | **8 CLIP models** + RoBERTa | CLIP-based (multilingual) | CLIP (1 model?) |
| **Text search** | SQLite FTS5 (planned W3) | **Elasticsearch 7.x** | **Lucene** | Không rõ |
| **OCR search** | Planned W3 | ✅ Elasticsearch `ocr` index | ✅ Lucene index | Không rõ |
| **ASR search** | Planned W3 | ✅ Elasticsearch `asr` index | ❌ Không mention | Không rõ |
| **Object search** | Planned metadata filter | ✅ Elasticsearch `od` index | ✅ Object + color + position | Không rõ |
| **Image similarity** | ✅ `search_by_frame()` | ✅ `/img` endpoint | ✅ Visual similarity | Không rõ |
| **Temporal query** | ❌ Chưa có | ❌ Không có | ✅ **"First this, then that"** | ❌ Không |
| **Fusion** | ✅ **RRF planned** | ❌ **KHÔNG CÓ** | Có (internal router) | Không rõ |
| **VLM Reranking** | ✅ **Planned (M11)** | ❌ Không có | ❌ Không rõ | ❌ Không |
| **Query Understanding** | ✅ **LLM parse (M08)** | ❌ Manual chọn mode | ❌ Manual chọn mode | ❌ N/A |
| **video_ids filter** | ✅ Có | ❌ Hardcode L01_V001-V031 | ❌ Không rõ | ❌ Không |
| **Score normalization** | RRF (không cần normalize) | ❌ Raw FAISS scores | Có (internal) | Không rõ |

---

### 2.6 Đánh giá: V-MARS tối ưu hơn ở đâu?

#### ✅ V-MARS VƯỢT TRỘI

| Điểm | So với ai | Chi tiết |
|---|---|---|
| **RRF Fusion** | NaiveNotNice | Họ KHÔNG fusion — user chọn model thủ công. V-MARS tự động merge channels |
| **Query Understanding (M08)** | Tất cả | Không repo nào dùng LLM parse query → V-MARS tự động phân loại query_type |
| **VLM Reranking (M11)** | Tất cả | Không repo nào rerank bằng VLM → lợi thế chất lượng rất lớn |
| **video_ids filter** | NaiveNotNice | Họ hardcode `L01_V001-V031` — V-MARS dùng `scope_id`/`video_ids` linh hoạt |
| **Clean architecture** | NaiveNotNice | Họ 1000+ dòng `main.py` copy-paste — V-MARS tách `engine.py`/`routes.py`/`provider.py` |
| **Abstraction layer** | Tất cả | `BaseSearchEngine` → swap MockEngine/VectorEngine dễ dàng |

#### ⚠️ NaiveNotNice VƯỢT V-MARS (cần học)

| Điểm | Chi tiết | V-MARS action |
|---|---|---|
| **8 CLIP models** | Ensemble nhiều model tăng recall | W4: Thêm SigLIP/DFN5B bên cạnh OpenCLIP |
| **Elasticsearch OCR/ASR** | Text search production-ready | W3: Thêm SQLite FTS5 (nhẹ hơn ES nhưng đủ dùng) |
| **RoBERTa captioning search** | Search trên image caption embeddings | W4: Thêm caption channel vào M09 |
| **Google Translation** | Query VI→EN tự động | W2: Integrate translation vào M08 |

#### ⚠️ VISIONE VƯỢT V-MARS (cần học)

| Điểm | Chi tiết | V-MARS action |
|---|---|---|
| **Temporal query** | "First this, then that" — sequence search | W5: Implement temporal search |
| **Object position query** | Search by object position in frame | W4: Thêm vào M05 metadata |
| **Multilingual text** | Hỗ trợ nhiều ngôn ngữ | OpenCLIP multilingual đã hỗ trợ sẵn |
| **Pipeline CLI** | `visione init/import/analyze/index/serve` | W3: Tạo CLI pipeline orchestration |

---

### 2.7 Action Items cho V-MARS Search

| Priority | Cần làm | Tuần | Lý do |
|---|---|---|---|
| 🔴 **P0** | Hoàn thiện `VectorSearchEngine` (OpenCLIP + FAISS) | W2 | Core search — đang là skeleton |
| 🔴 **P0** | Thêm `search_by_text` cho OCR/ASR (SQLite FTS5) | W3 | NaiveNotNice + VISIONE đều có text search |
| 🟡 **P1** | Implement RRF fusion (đã có code plan) | W3 | Lợi thế lớn — NaiveNotNice KHÔNG có fusion |
| 🟡 **P1** | Thêm query VI→EN translation vào M08 | W3 | CLIP performance tốt hơn với English query |
| 🟢 **P2** | Thêm SigLIP/DFN model bên cạnh OpenCLIP | W4 | Multi-model ensemble như NaiveNotNice |
| 🟢 **P2** | VLM Reranking (M11) top-10 | W4 | Không repo nào có — lợi thế competitive |
| 🔵 **P3** | Temporal query support | W5+ | Chỉ VISIONE có — đây là tính năng nâng cao |

---

## 3. So sánh chi tiết theo Task Brief yêu cầu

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

## 4. Những gì V-MARS làm TỐT HƠN repos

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

## 5. Những gì V-MARS CẦN CẢI THIỆN (học từ repos)

### 5.1 Ưu tiên cao — Nên làm W2-W3

| Gap | Học từ repo nào | Action item | Tuần |
|---|---|---|---|
| **Thiếu text/keyword search** | NaiveNotNice (Elasticsearch) | Thêm SQLite FTS5 hoặc `whoosh` cho BM25 search | W3 |
| **Thiếu GPU Docker support** | VISIONE | Thêm `deploy.resources.reservations.devices` vào docker-compose | W2 |
| **routes.py quá lớn (465 dòng)** | VISIONE (tách services) | Tách thành `backend/services/search.py`, `submission.py` | W2 |
| **Thiếu CLI pipeline tool** | trnKhanh (`aic51-cli`) | Tạo `pipelines/run_pipeline.py` thay vì chạy scripts rời | W3 |

### 5.2 Ưu tiên trung — Nên làm W4-W5

| Gap | Học từ repo nào | Action item | Tuần |
|---|---|---|---|
| **Chưa có visual similarity search** | VISIONE | Thêm search-by-image mode | W4 |
| **Chưa có temporal query** | VISIONE ("first this, then that") | Thêm temporal query support | W5 |
| **Chưa có config.yaml cho pipeline** | VISIONE | Tạo pipeline config thay vì hardcode params | W4 |

### 5.3 Không cần thay đổi

| Quyết định hiện tại | So với repos | Lý do giữ nguyên |
|---|---|---|
| SQLite thay vì Elasticsearch | NaiveNotNice dùng ES | SQLite nhẹ hơn, đủ cho W1-W4, thêm FTS5 cho text search |
| Monolith thay vì microservices | VISIONE có ~10 services | Team 5 người, không cần microservices W1-W4 |
| Python thay vì Java | VISIONE dùng Lucene (Java) | Team chỉ biết Python, Java quá nặng |
| FastAPI thay vì CLI | trnKhanh dùng CLI tool | Cần web UI cho thi live, CLI không đủ |

---

## 6. Workflow áp dụng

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

## 7. Kết luận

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
