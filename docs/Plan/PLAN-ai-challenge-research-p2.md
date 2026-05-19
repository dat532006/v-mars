# AI Challenge HCMC 2026 — Research & Implementation Plan (Part 2/3)

> **Phần 2: Ý tưởng tối ưu + Thiết kế kỹ thuật + Thuật toán ranking**

---

# Phần 5. Ý tưởng hệ thống tối ưu nhất

## 5.1. Tên hệ thống

> **V-MARS: Vietnamese Multimedia AI Retrieval System**

## 5.2. One-sentence pitch

> Trợ lý AI truy xuất multimedia tiếng Việt, kết hợp multi-model visual search (OpenCLIP + SigLIP), OCR tiếng Việt, ASR, object detection, LLM query understanding và VLM reranking để tìm chính xác nội dung trong kho dữ liệu lớn — hỗ trợ cả thi thủ công lẫn tự động.

## 5.3. Vấn đề hệ thống giải quyết

- **Người dùng cần tìm:** Một frame/đoạn video/ảnh cụ thể trong kho hàng trăm nghìn frame, dựa trên mô tả tự nhiên bằng tiếng Việt
- **Dữ liệu phức tạp:** Multimedia gồm video, ảnh, âm thanh, văn bản — mỗi loại cần pipeline riêng
- **Search thông thường không đủ:** CLIP đơn lẻ fail với chữ cụ thể, tiếng Việt, màu sắc chính xác, quan hệ không gian
- **Cần hybrid multimodal:** Kết hợp nhiều tín hiệu (visual + OCR + ASR + object + caption) mới đạt accuracy cao

## 5.4. Kiến trúc tổng thể

```
Raw Multimedia Data (Video/Image/Audio/Text)
    ↓
[Data Contracts]
    ├── Dataset manifest + dataset_releases
    ├── Scope filter: scope_id / video_ids
    └── Query batch import từ file/spreadsheet/nền tảng thi
    ↓
[Offline Layer: M01-M07]
    ├── M01 Keyframe Extraction (ffmpeg + PySceneDetect)
    ├── M02 Visual Embedding (OpenCLIP ViT-L/14 + SigLIP)
    ├── M03 OCR tiếng Việt (PaddleOCR detect + VietOCR recognize)
    ├── M04 ASR (faster-whisper large-v3)
    ├── M05 Object Detection (YOLOv8)
    ├── M06 Captioning (BLIP-2 cho keyframe chọn lọc)
    └── M07 Indexing
    ↓
[Offline] Multimodal Indexing
    ├── Vector Index (Qdrant HNSW)
    ├── Text Index (SQLite FTS5 → PostgreSQL FTS)
    └── Metadata DB (PostgreSQL)
    ↓
[Online Layer: M08-M11 + M13]
    ├── M08 LLM Query Understanding
    │   ├── Parse: object, action, scene, OCR, ASR keywords
    │   ├── Expand: Vietnamese ↔ English, synonyms
    │   └── Output: structured QueryPlan JSON
    ├── M09 Parallel Hybrid Retrieval
    │   ├── Vector search (OpenCLIP + SigLIP)
    │   ├── BM25 OCR search
    │   ├── BM25 ASR search
    │   ├── Object/metadata filter
    │   └── Caption search
    ├── M10 Score Fusion (Dynamic Weighted + RRF)
    ├── M11 VLM Reranking (Qwen2.5-VL 7B, top 30-50)
    └── M13 Agent Mode (planner + tool executor + evaluator)
    ↓
[Temporal Expansion] ±10s, shot grouping
    ↓
[Interface Layer: M12]
    ├── Manual search UI, result grid, preview, filters, shortcuts
    ├── Submit/export/validate qua adapter
    └── Public/private score log nếu nền tảng thi hỗ trợ
```

## 5.5. Các module chính

> Chuẩn module chính thức của docs hiện tại là **M01-M13**. Data ingestion, dataset scope, query batch và submission adapter là contract thi đấu bắt buộc nhưng không tách thành module Mxx riêng.

### M01: Keyframe Extraction
- **Input:** Video MP4, ảnh JPG/PNG, audio WAV/MP3, text metadata từ data manifest
- **Thuật toán:** Fixed 1-2s sampling + PySceneDetect ContentDetector
- **Output:** frames/, thumbnails/, `frame_id` ↔ `video_id` ↔ `timestamp` mapping
- **Công nghệ:** ffmpeg, PySceneDetect, OpenCV, ffprobe
- **Repo học:** PySceneDetect, VISIONE
- **Độ ưu tiên:** P0 (tuần 1)

### M02: Visual Embedding
- **Model:** OpenCLIP ViT-L/14 (chính) + SigLIP base (phụ)
- **Index:** Qdrant HNSW (production) / FAISS IndexFlatIP (MVP)
- **Search:** Cosine similarity, top-K retrieval
- **Repo học:** clip-retrieval, open_clip, Multimodal-Video-Search
- **Độ ưu tiên:** P0 (tuần 1)

### M03: OCR tiếng Việt
- **Model:** PaddleOCR (detect) + VietOCR (recognize)
- **Normalization:** lowercase, chuẩn hóa Unicode, sửa lỗi OCR phổ biến
- **Search:** BM25 / SQLite FTS5, fuzzy matching
- **Repo học:** bmd1905/vietnamese-ocr, NaiveNotNice AIC24
- **Độ ưu tiên:** P0 (tuần 2)

### M04: ASR/Audio Transcript
- **Model:** faster-whisper large-v3
- **Timestamp:** Segment-level alignment, map về frame/video
- **Search:** BM25 trên transcript, semantic embedding
- **Repo học:** faster-whisper, WhisperX
- **Độ ưu tiên:** P1 (tuần 3)

### M05: Object/Scene Detection
- **Model:** YOLOv8 (nhanh, offline) + Grounding DINO (on-demand)
- **Metadata:** objects[], num_people, colors[], scene type
- **Filter:** SQL WHERE trên metadata
- **Repo học:** ultralytics, Grounded-SAM-2
- **Độ ưu tiên:** P1 (tuần 3)

### M06: Captioning
- **Model:** BLIP-2 (keyframe chọn lọc) hoặc Qwen2.5-VL
- **Khi nào dùng:** Caption mỗi shot representative, caption top results after retrieval
- **Search:** BM25 + embedding trên caption text
- **Độ ưu tiên:** P2 (tuần 5)

### M07: Indexing
- **Input:** Embeddings + OCR + ASR + objects + captions + metadata
- **Output:** Qdrant/FAISS vector index, PostgreSQL/SQLite FTS index, metadata DB
- **Scope:** Index phải gắn `release_id`, `scope_id`/`video_ids` để lọc batch/range khi thi
- **Script:** `pipelines/build_index.py`, `pipelines/build_text_index.py`
- **Độ ưu tiên:** P0 (tuần 1-2, iterative)

### M08: LLM Query Understanding
- **Input:** Vietnamese natural language query
- **Output JSON:** `{main_subject, objects, attributes, scene, spatial, ocr_keywords, asr_keywords, query_variants[], scope_id}`
- **Translation:** Vietnamese ↔ English tự động
- **Model:** Gemini Flash API nếu được phép API, hoặc Qwen2.5 7B local. Model/API khác chỉ dùng khi có approve riêng theo `docs/Conventions/Rule.md`.
- **Độ ưu tiên:** P1 (tuần 3)

### M09: Hybrid Retrieval
- **Vector search:** OpenCLIP + SigLIP parallel
- **Keyword search:** BM25 trên OCR + ASR + caption
- **Metadata:** Object filter, color filter, time range
- **Scope:** Mọi channel phải nhận `scope_id` hoặc `video_ids`, không trả kết quả ngoài scope hiện tại
- **Độ ưu tiên:** P1 (tuần 3-4)

### M10: Score Fusion / RRF
- **Fusion:** Dynamic weighted + RRF fallback
- **Tuning:** Chỉnh trọng số theo query type, log experiment vào `docs/Evaluation/experiment_log.md`
- **Public/private:** Không tune chỉ theo public score; phải so với internal validation trước khi đổi config
- **Repo học:** ranx library
- **Độ ưu tiên:** P1 (tuần 3-4)

### M11: VLM Reranking
- **Input:** Top 30-50 candidates + original query
- **Model:** Qwen2.5-VL 7B (local) — hỗ trợ tiếng Việt tốt
- **Prompt:** "Does this image match: {query}? Score 0-10."
- **Khi nào:** Chỉ rerank top candidates, không chạy toàn bộ corpus
- **Độ ưu tiên:** P2 (tuần 4-5)

### M12: Interactive Search UI (Manual Mode)
- **Search box:** Text input + filter toggles
- **Result grid:** Virtualized grid 50-100 results
- **Video preview:** Click frame → play video ±10s
- **Timeline:** Show frames around timestamp
- **Filters:** Dataset scope, object, color, time range, OCR text
- **Query batch:** Import/view query batch, chọn câu hiện tại, gắn `scope_id`/`video_ids`
- **Search similar:** Click frame → find similar
- **Submit/export:** One-click submit, export file, validate format trước khi nộp
- **Keyboard shortcuts:** Ctrl+Enter search, arrow keys navigate, Enter submit
- **Repo học:** VISIONE UI, ReactPlayer, Searchkit
- **Độ ưu tiên:** P0-P1 (tuần 2-4, iterative)

### M13: Agent Mode (Auto-Search)
- **Planner:** LLM phân tích query → chọn search strategy
- **Tool calling:** semantic_search, ocr_search, asr_search, object_filter, vlm_rerank
- **Auto-rerank:** Tự chạy pipeline → đề xuất top 5
- **Scope safety:** Agent phải truyền `scope_id`/`video_ids` xuống mọi tool search
- **Explain:** Giải thích vì sao chọn mỗi kết quả
- **Fallback:** Nếu agent sai hoặc chậm, quay về M12 manual UI
- **Độ ưu tiên:** P2 (prototype tuần 4, production tuần 5-8)

### Competition Support Contracts

| Contract | File chuẩn | Trách nhiệm |
|---|---|---|
| Dataset release + scope filter | `docs/Data/data_pipeline.md` | Manifest, `scope_id`, `video_ids`, batch/range filter |
| Query batch workflow | `docs/Data/query_batch_workflow.md` | Import query file, theo dõi status, selected answer |
| Submission adapter | `docs/Competition/submission_strategy.md` | Export/validate theo format BTC, không hard-code platform |
| Codabench tham khảo 2025 | `docs/Competition/codabench_submission_guide.md` | Adapter tùy chọn nếu 2026 dùng format tương tự |
| Evaluation/public-private score | `docs/Evaluation/evaluation_protocol.md` | Benchmark, score log, chống overfit public leaderboard |

---

# Phần 6. Thiết kế kỹ thuật chi tiết

## 6.1. Backend

| Giai đoạn | Stack | Lý do |
|-----------|-------|-------|
| MVP (tuần 1-2) | Python + FastAPI + SQLite + FAISS | Nhanh nhất để có demo |
| Production (tuần 3+) | Python + FastAPI + PostgreSQL + Qdrant | Metadata filter tốt, scale được |
| Job queue | Celery + Redis (nếu cần) | Batch processing offline |
| Container | Docker + docker-compose | Reproducible, deploy dễ |

## 6.2. Frontend

| Component | Công nghệ | Lý do |
|-----------|-----------|-------|
| Framework | React + Vite | Nhanh, ecosystem lớn |
| Styling | Tailwind CSS | Prototype nhanh |
| Video player | ReactPlayer | Đa nguồn, customizable |
| Grid | CSS Grid + react-window (virtualization) | Performance với 100+ results |
| Shortcuts | Mousetrap.js | Keyboard shortcut library nhẹ |
| State | Zustand | Đơn giản hơn Redux |

## 6.3. Model Layer

| Vai trò | Model | GPU/RAM | Fallback nếu yếu |
|---------|-------|---------|-------------------|
| Visual embedding | OpenCLIP ViT-L/14 | 4GB VRAM | ViT-B/32 (1.5GB) |
| Visual embedding 2 | SigLIP base-patch16 | 3GB VRAM | Bỏ, dùng OpenCLIP đơn |
| OCR detect | PaddleOCR DBNet | 1GB VRAM / CPU | CPU mode |
| OCR recognize | VietOCR Transformer | 1GB VRAM / CPU | CPU mode |
| ASR | faster-whisper large-v3 | 4GB VRAM | medium model (2GB) |
| Object detection | YOLOv8m | 2GB VRAM | YOLOv8n (0.5GB) |
| Captioning | BLIP-2 | 8GB VRAM | Skip, dùng LLM describe |
| LLM | Qwen2.5 7B hoặc API | 8GB VRAM / API | Gemini Flash API |
| VLM rerank | Qwen2.5-VL 7B | 8GB VRAM | MiniCPM-V 2B (3GB) |

**Tổng VRAM cần thiết tối thiểu:** 8-12GB cho inference lần lượt (không song song)
**Khuyến nghị:** GPU 16GB+ (RTX 4060 Ti 16GB hoặc tương đương)

## 6.4. Data Schema

> **Không dùng block SQL bên dưới để generate DDL.** Đây là core schema rút gọn để giải thích plan; source of truth cho schema đầy đủ là `docs/Architecture/database_schema.md`.

```sql
CREATE TABLE videos (
    video_id TEXT PRIMARY KEY,
    filename TEXT NOT NULL,
    duration REAL,
    fps REAL,
    path TEXT,
    metadata JSONB
);

CREATE TABLE frames (
    frame_id TEXT PRIMARY KEY,
    video_id TEXT REFERENCES videos(video_id),
    timestamp REAL,
    frame_path TEXT,
    thumbnail_path TEXT,
    shot_id TEXT,
    scene_id TEXT
);

CREATE TABLE ocr_results (
    id SERIAL PRIMARY KEY,
    frame_id TEXT REFERENCES frames(frame_id),
    text TEXT,
    bbox JSONB,
    confidence REAL,
    normalized_text TEXT
);

CREATE TABLE asr_segments (
    id SERIAL PRIMARY KEY,
    video_id TEXT REFERENCES videos(video_id),
    start_time REAL,
    end_time REAL,
    transcript TEXT,
    normalized_transcript TEXT
);

CREATE TABLE objects (
    id SERIAL PRIMARY KEY,
    frame_id TEXT REFERENCES frames(frame_id),
    label TEXT,
    bbox JSONB,
    confidence REAL,
    color TEXT
);

CREATE TABLE captions (
    id SERIAL PRIMARY KEY,
    frame_id TEXT REFERENCES frames(frame_id),
    caption TEXT
);

CREATE TABLE search_logs (
    id SERIAL PRIMARY KEY,
    query TEXT,
    query_json JSONB,
    retrieval_results JSONB,
    selected_result TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    notes TEXT
);
```

Latest schema update after review:

- Bổ sung `dataset_releases` để version data/index theo release.
- Bổ sung `data_scopes` để lọc batch/range qua `scope_id` hoặc `video_ids`.
- Bổ sung `query_batches` và `query_items` để quản lý file truy vấn sơ tuyển; `query_items` phải chống trùng bằng `UNIQUE(batch_id, query_id)`.
- Bổ sung `submission_log` để trace mọi lần export/upload theo batch/scope/adapter/config/index, gồm public/private score nếu nền tảng hỗ trợ.
- Chi tiết triển khai nằm ở `docs/Architecture/database_schema.md`; phần SQL trên là core schema rút gọn, không còn là schema đầy đủ cuối cùng.

---

# Phần 7. Thuật toán Ranking/Fusion

## 7.1. Score Fusion mặc định

```
final_score =
  0.30 * openclip_score
  + 0.15 * siglip_score
  + 0.15 * ocr_score
  + 0.10 * asr_score
  + 0.10 * object_score
  + 0.10 * caption_score
  + 0.05 * temporal_score
  + 0.05 * rerank_score
```

## 7.2. Dynamic Weighting

| Loại query | Chiến lược |
|------------|-----------|
| Có chữ cụ thể (bảng hiệu, UBND) | OCR ×3, visual ×0.5 |
| Có lời nói/âm thanh | ASR ×3, visual ×0.7 |
| Mô tả cảnh chung | Visual ×1.5, caption ×1.2 |
| Có object rõ (3 người, xe xanh) | Object ×2, visual ×1.0 |
| Quan hệ phức tạp | VLM rerank ×3 |

**Cách detect loại query:** LLM query decomposition output có trường `query_type` hoặc dựa vào `ocr_keywords`, `asr_keywords` có rỗng hay không.

## 7.3. RRF (Reciprocal Rank Fusion)

```python
def rrf(ranked_lists, k=60):
    scores = defaultdict(float)
    for ranked_list in ranked_lists:
        for rank, doc_id in enumerate(ranked_list, 1):
            scores[doc_id] += 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)
```

**Khi nào dùng RRF thay weighted fusion:**
- Khi score từ các model khác scale (CLIP cosine vs BM25 score)
- Khi không muốn tune trọng số
- Khi muốn baseline ổn định

**Khuyến nghị:** Dùng RRF làm default, sau đó thử weighted fusion với tuned weights.

## 7.4. Reranking Pipeline

```
Parallel retrieval (OpenCLIP + SigLIP + OCR + ASR + Object)
    ↓ mỗi channel trả top 200
RRF fusion → top 100 unique candidates
    ↓
Dynamic weighted fusion → top 50
    ↓
VLM reranking (Qwen2.5-VL) → top 20
    ↓
Temporal expansion (±10s, show neighboring frames)
    ↓
UI display top 100 (sorted by final score)
    ↓
Human verify → Submit
```
