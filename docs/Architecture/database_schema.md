# 🗄️ DATABASE SCHEMA — V-MARS

> **Version:** 1.2 (W3: ASR/object multi-channel gate)
> **Source:** Plan P2 §6.4 + validation against M01-M13 module requirements
> **Owner:** Leader / System Architect
> **DB Engine:** SQLite (MVP W1-W2) → PostgreSQL (W3+)
> **W3 changelog:** thêm `ocr_results.text_unaccent` + `asr_segments.transcript_unaccent`; `ocr_fts`/`asr_fts` chốt tokenizer `unicode61 remove_diacritics 2` + cột unaccent (khớp runtime `build_text_index.py`, xoá drift W2); chốt hợp đồng ingest `objects` = 1 row/instance.
> **W3 decision (2026-06-09, Leader):** ASR liên kết frame theo **timestamp span**, KHÔNG khóa `frame_id`. `asr_segments` cố ý **không có cột `frame_id`** và pipeline `run_asr.py` **không** xuất `frame_id` (Hướng 1). Bảng map `asr_frame_map(segment_id, frame_id)` (Hướng 2) **bị từ chối** — không consumer ở cả 3 tầng: backend join động `WHERE start_time<=? AND end_time>=?` (`routes.py:450-463`), type `AsrSegment` (frontend) không có `frame_id`, UI tua video theo giây (`VideoPreview.tsx`). Brief Task 3.1.3 "map frame_id" được **waive** cho ASR. Nhu cầu tương lai (transcript→frame) suy ra từ timestamp tại query-time, không đổi schema (YAGNI).

---

## 1. ENTITY RELATIONSHIP DIAGRAM

```
┌──────────┐     ┌──────────────┐     ┌──────────────┐
│  videos  │────<│    frames     │────<│  ocr_results │
│          │     │              │     └──────────────┘
│          │     │              │────<┌──────────────┐
│          │     │              │     │   objects     │
│          │     │              │     └──────────────┘
│          │     │              │────<┌──────────────┐
│          │     │              │     │   captions   │
└──────────┘     └──────────────┘     └──────────────┘
      │
      └─────────<┌──────────────┐
                 │ asr_segments │
                 └──────────────┘

┌──────────────┐     ┌───────────────┐
│ search_logs  │     │ embeddings    │
│ (analytics)  │     │ (vector refs) │
└──────────────┘     └───────────────┘

┌───────────────────┐
│ submission_log    │
│ (competition)     │
└───────────────────┘
```

---

## 2. BẢNG CHI TIẾT

### 2.1. videos — Thông tin video gốc

```sql
CREATE TABLE videos (
    video_id    TEXT PRIMARY KEY,        -- 'video_001', 'L01_V001'
    filename    TEXT NOT NULL,           -- 'video_001.mp4'
    filepath    TEXT NOT NULL,           -- 'data/raw/video_001.mp4'
    duration    REAL,                    -- giây (VD: 125.4)
    fps         REAL,                    -- 29.97
    width       INTEGER,                -- 1920
    height      INTEGER,                -- 1080
    filesize    INTEGER,                -- bytes
    format      TEXT DEFAULT 'mp4',     -- 'mp4', 'avi', 'mkv'
    has_audio   BOOLEAN DEFAULT TRUE,
    metadata    TEXT,                    -- JSON mở rộng (SQLite) / JSONB (PostgreSQL)
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE INDEX idx_videos_filename ON videos(filename);
```

**Validation:**
- ✅ M01 cần: video_id, filepath, duration, fps
- ✅ M04 cần: has_audio (biết video nào có audio để chạy ASR)
- ✅ M12 cần: duration (hiển thị timeline)

---

### 2.2. frames — Keyframe đã extract

```sql
CREATE TABLE frames (
    frame_id        TEXT PRIMARY KEY,    -- 'video_001_f0001'
    video_id        TEXT NOT NULL REFERENCES videos(video_id),
    frame_index     INTEGER NOT NULL,    -- thứ tự frame trong video
    timestamp       REAL NOT NULL,       -- giây (VD: 12.5)
    frame_path      TEXT NOT NULL,       -- 'data/frames/video_001/frame_0001_12.5s.jpg'
    thumbnail_path  TEXT,                -- 'data/thumbnails/video_001/thumb_0001.jpg'
    shot_id         TEXT,                -- 'video_001_shot_003'
    scene_type      TEXT,                -- 'outdoor', 'indoor', 'news_studio'
    is_keyframe     BOOLEAN DEFAULT TRUE,
    extraction_method TEXT DEFAULT 'scene_detect', -- 'scene_detect', 'fixed_interval'
    release_id      TEXT,                -- data/index release, VD: 'sample_v001'
    metadata        TEXT,                -- JSON mở rộng
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX idx_frames_video ON frames(video_id);
CREATE INDEX idx_frames_timestamp ON frames(video_id, timestamp);
CREATE INDEX idx_frames_shot ON frames(shot_id);
```

**Validation:**
- ✅ M01 cần: frame_path, thumbnail_path, shot_id, timestamp
- ✅ M02 cần: frame_id, frame_path (input cho embedding)
- ✅ M03 cần: frame_id, frame_path (input cho OCR)
- ✅ M05 cần: frame_id, frame_path (input cho object detection)
- ✅ M12 cần: thumbnail_path, timestamp (hiển thị grid + timeline)

---

### 2.3. ocr_results — Kết quả OCR

```sql
CREATE TABLE ocr_results (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    frame_id        TEXT NOT NULL REFERENCES frames(frame_id),
    text_raw        TEXT NOT NULL,       -- text OCR gốc
    text_normalized TEXT NOT NULL,       -- lowercase, unicode chuẩn, bỏ ký tự lạ
    text_unaccent   TEXT,                -- bỏ dấu (BM25 khử dấu); W3 đưa vào canonical
    bbox_x          REAL,               -- tọa độ bounding box
    bbox_y          REAL,
    bbox_w          REAL,
    bbox_h          REAL,
    confidence      REAL,               -- 0.0 → 1.0
    language        TEXT DEFAULT 'vi',   -- 'vi', 'en', 'mixed'
    ocr_engine      TEXT DEFAULT 'paddleocr+vietocr',
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX idx_ocr_frame ON ocr_results(frame_id);
CREATE INDEX idx_ocr_text ON ocr_results(text_normalized);
-- idx_ocr_text_unaccent created at index-build time (build_text_index.py) after
-- the additive text_unaccent column exists; not in startup schema to stay safe
-- against older DBs not yet migrated.
```

**FTS Index cho OCR search:**
```sql
-- SQLite FTS5 — single source of truth, khớp pipelines/build_text_index.py runtime.
-- Populated/rebuilt by offline indexing pipeline; no auto-sync triggers in W1.
CREATE VIRTUAL TABLE ocr_fts USING fts5(
    frame_id UNINDEXED,
    text_normalized,
    text_unaccent,
    content='ocr_results',
    content_rowid='id',
    tokenize='unicode61 remove_diacritics 2'
);

-- PostgreSQL FTS (khi migrate)
-- CREATE INDEX idx_ocr_fts ON ocr_results 
--   USING GIN (to_tsvector('simple', text_normalized));
```

**Validation:**
- ✅ M03 cần: text_raw, text_normalized, bbox, confidence
- ✅ M09 cần: FTS index cho BM25 search
- ✅ M12 cần: text_raw + bbox (highlight OCR text trên UI)
- ✅ M13 cần: ocr_search tool query FTS

---

### 2.4. asr_segments — Transcript từ ASR

```sql
CREATE TABLE asr_segments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id        TEXT NOT NULL REFERENCES videos(video_id),
    start_time      REAL NOT NULL,       -- giây bắt đầu
    end_time        REAL NOT NULL,       -- giây kết thúc
    transcript      TEXT NOT NULL,       -- text gốc
    transcript_normalized TEXT NOT NULL,  -- lowercase, unicode chuẩn
    transcript_unaccent TEXT,            -- bỏ dấu (BM25 khử dấu); W3 đưa vào canonical, khớp text_unaccent OCR
    language        TEXT DEFAULT 'vi',   -- 'vi', 'en'
    confidence      REAL,               -- 0.0 → 1.0
    speaker_id      TEXT,               -- speaker diarization (optional)
    asr_model       TEXT DEFAULT 'faster-whisper-large-v3',
    created_at      TEXT DEFAULT (datetime('now'))
);

-- NOTE (W3, Leader 2026-06-09): KHÔNG có cột frame_id. Liên kết frame↔ASR
-- là time-based: join frame.timestamp vào [start_time, end_time] qua idx_asr_time.
-- Pipeline run_asr.py không xuất frame_id (Hướng 1); asr_frame_map bị từ chối.
CREATE INDEX idx_asr_video ON asr_segments(video_id);
CREATE INDEX idx_asr_time ON asr_segments(video_id, start_time);
-- idx_asr_unaccent created at index-build time after transcript_unaccent exists
-- (mirrors OCR; keeps startup safe on older DBs not yet migrated).
```

**FTS Index cho ASR search:**
```sql
-- Single source of truth; khớp ocr_fts pattern + runtime recreate trong build_text_index.py.
-- Populated/rebuilt by offline indexing pipeline; no auto-sync triggers in W1.
CREATE VIRTUAL TABLE asr_fts USING fts5(
    video_id UNINDEXED,
    transcript_normalized,
    transcript_unaccent,
    content='asr_segments',
    content_rowid='id',
    tokenize='unicode61 remove_diacritics 2'
);
```

**Validation:**
- ✅ M04 cần: transcript, timestamps, confidence
- ✅ M09 cần: FTS index cho BM25 ASR search
- ✅ M12 cần: transcript (hiển thị subtitle khi preview video)
- ⚠️ **Thêm:** `speaker_id` (speaker diarization) — Plan không mention nhưng hữu ích

---

### 2.5. objects — Kết quả object detection

```sql
CREATE TABLE objects (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    frame_id        TEXT NOT NULL REFERENCES frames(frame_id),
    label           TEXT NOT NULL,       -- 'person', 'car', 'bicycle'
    bbox_x          REAL,
    bbox_y          REAL,
    bbox_w          REAL,
    bbox_h          REAL,
    confidence      REAL,               -- 0.0 → 1.0
    color_primary   TEXT,               -- 'red', 'blue', 'white'
    color_secondary TEXT,               -- optional
    area_ratio      REAL,               -- bbox_area / frame_area (0.0 → 1.0)
    position        TEXT,               -- 'left', 'center', 'right', 'top', 'bottom'
    detector        TEXT DEFAULT 'yolov8m',
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX idx_objects_frame ON objects(frame_id);
CREATE INDEX idx_objects_label ON objects(label);
CREATE INDEX idx_objects_color ON objects(color_primary);
```

**Aggregated view cho filter nhanh:**
```sql
CREATE VIEW frame_object_summary AS
SELECT 
    frame_id,
    GROUP_CONCAT(DISTINCT label) as labels,
    COUNT(*) as total_objects,
    SUM(CASE WHEN label = 'person' THEN 1 ELSE 0 END) as num_people,
    SUM(CASE WHEN label IN ('car', 'truck', 'bus', 'motorcycle') THEN 1 ELSE 0 END) as num_vehicles,
    GROUP_CONCAT(DISTINCT color_primary) as colors
FROM objects
WHERE confidence >= 0.5
GROUP BY frame_id;
```

**⚖️ Hợp đồng ingest (CHỐT W3 — gate Multimedia ↔ Retrieval):**
- Bảng `objects` **KHÔNG có cột `count`**. Mỗi instance phát hiện = **1 row**.
- `count >= N` theo label suy ra bằng `COUNT(*) ... GROUP BY frame_id, label` (xem view `frame_object_summary`).
- `pipelines/run_objects.py` (Multimedia) PHẢI emit **1 record/instance** — KHÔNG pre-aggregate. Field `count?` trong JSON handoff chỉ là hint, không map vào DB.
- `bbox [x,y,w,h]`, `color_primary`, `confidence` là per-instance.

**Validation:**
- ✅ M05 cần: label, bbox, confidence, color
- ✅ M09 cần: object filter (WHERE label IN (...) AND COUNT(*) >= N)
- ✅ M10 cần: object_score cho fusion
- ✅ M12 cần: object labels (hiển thị tags trên UI)
- ✅ M13 cần: object_filter tool
- ⚠️ **Thêm:** `position` (spatial: left/right/center) — hỗ trợ spatial query
- ⚠️ **Thêm:** `area_ratio` — phân biệt object to/nhỏ

---

### 2.6. captions — Image captioning

```sql
CREATE TABLE captions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    frame_id        TEXT NOT NULL REFERENCES frames(frame_id),
    caption_en      TEXT NOT NULL,       -- English caption (BLIP-2 output)
    caption_vi      TEXT,               -- Vietnamese translation (optional)
    caption_model   TEXT DEFAULT 'blip2',
    confidence      REAL,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX idx_captions_frame ON captions(frame_id);
```

**FTS cho caption search:**
```sql
-- Populated/rebuilt by offline indexing pipeline; no auto-sync triggers in W1.
CREATE VIRTUAL TABLE caption_fts USING fts5(
    frame_id,
    caption_en,
    content=captions,
    content_rowid=id
);
```

**Validation:**
- ✅ M06 cần: caption_en, model info
- ✅ M09 cần: FTS index cho caption BM25 search
- ✅ M10 cần: caption_score cho fusion

---

### 2.7. embeddings — Vector embedding references

```sql
CREATE TABLE embeddings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    frame_id        TEXT NOT NULL REFERENCES frames(frame_id),
    model_name      TEXT NOT NULL,       -- 'openclip_vitl14', 'siglip_base'
    vector_dim      INTEGER NOT NULL,    -- 768, 512
    vector_path     TEXT NOT NULL,       -- 'data/embeddings/openclip/video_001.npy'
    vector_index    INTEGER NOT NULL,    -- row index trong .npy file
    norm            REAL,               -- L2 norm of vector
    created_at      TEXT DEFAULT (datetime('now')),
    UNIQUE(frame_id, model_name)
);

CREATE INDEX idx_emb_frame ON embeddings(frame_id);
CREATE INDEX idx_emb_model ON embeddings(model_name);
```

> **Lưu ý:** Vectors thực tế lưu trong `.npy` files hoặc Qdrant/FAISS. Bảng này chỉ là **reference mapping** để biết frame nào đã embed bằng model nào.

**Validation:**
- ✅ M02 cần: tracking embedding status per model
- ✅ M07 cần: mapping frame_id ↔ vector index trong index
- ✅ M09 cần: biết model nào đã embed (multi-model fusion)
- ⚠️ **THÊM MỚI** — Plan P2 không có bảng này nhưng cần cho multi-model tracking

---

### 2.8. search_logs — Analytics & learning

```sql
CREATE TABLE search_logs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id      TEXT,               -- group queries trong 1 session
    query_raw       TEXT NOT NULL,       -- query gốc user nhập
    query_parsed    TEXT,               -- JSON output từ M08 query parser
    search_mode     TEXT DEFAULT 'manual', -- 'manual', 'agent'
    retrieval_channels TEXT,            -- JSON: channels đã dùng
    fusion_weights  TEXT,               -- JSON: weights đã dùng
    results_top10   TEXT,               -- JSON: top 10 frame_ids + scores
    selected_result TEXT,               -- frame_id user chọn submit
    was_correct     BOOLEAN,            -- feedback: đáp án đúng không?
    total_time_ms   INTEGER,            -- tổng thời gian query
    notes           TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX idx_search_session ON search_logs(session_id);
CREATE INDEX idx_search_time ON search_logs(created_at);
```

**Validation:**
- ✅ M12 cần: ghi lại mọi search action
- ✅ M13 cần: agent search logs
- ✅ Benchmark cần: was_correct + results → tính precision/recall
- ⚠️ **MỞ RỘNG** từ Plan: thêm `search_mode`, `fusion_weights`, `was_correct`

---

### 2.9. submission_log — Nộp bài thi đấu

```sql
CREATE TABLE submission_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id        TEXT,               -- batch/query file hiện tại, nếu có
    query_id        TEXT,               -- ID query từ BTC (nếu có)
    query_type      TEXT DEFAULT 'unknown', -- kis, qa, temporal, unknown
    query_text      TEXT NOT NULL,
    dataset_scope   TEXT DEFAULT 'all', -- scope_id hoặc 'all'
    submitted_frame TEXT NOT NULL,       -- frame_id đã nộp
    submitted_video TEXT,               -- video_id
    submitted_time  REAL,               -- timestamp trong video
    answer_text     TEXT,               -- cho Q&A/text answer nếu BTC yêu cầu
    confidence      REAL,               -- confidence score
    submission_rank INTEGER,            -- lần nộp thứ mấy cho query này
    is_correct      BOOLEAN,            -- kết quả (fill sau)
    time_to_submit  INTEGER,            -- ms từ lúc nhận query → submit
    method          TEXT DEFAULT 'manual', -- 'manual', 'agent'
    adapter         TEXT,               -- generic_csv, generic_jsonl, manual_web_form, ...
    export_file     TEXT,               -- file/version đã export hoặc upload
    config_version  TEXT,               -- fusion/query config version
    index_version   TEXT,               -- vector/text index version
    public_score    REAL,
    private_score_if_available REAL,
    created_at      TEXT DEFAULT (datetime('now'))
);
```

> **Lưu ý:** Format chính xác phụ thuộc BTC công bố 25/6. Bảng này lưu internal submission record linh hoạt để adapter map sang CSV/JSONL/API/web-form chính thức.

**Validation:**
- ✅ M12 cần: ghi lại submission
- ✅ Competition cần: tracking score + timing
- ⚠️ **THÊM MỚI** — Plan P2 không có nhưng BẮT BUỘC cho thi đấu

---

### 2.10. dataset_releases — Phiên bản data/index

```sql
CREATE TABLE dataset_releases (
    release_id      TEXT PRIMARY KEY,   -- 'sample_v001', 'btc_prequal_2026_v001'
    source          TEXT NOT NULL,      -- 'sample', 'btc', 'team'
    manifest_path   TEXT NOT NULL,
    created_at      TEXT DEFAULT (datetime('now')),
    notes           TEXT
);
```

**Validation:**
- ✅ Data pipeline cần: biết index/feature được build từ release nào
- ✅ Evaluation cần: log benchmark theo dataset release
- ✅ Submission cần: truy vết file nộp dùng data/index nào

---

### 2.11. data_scopes — Scope batch/range video

```sql
CREATE TABLE data_scopes (
    scope_id        TEXT PRIMARY KEY,   -- 'all', 'batch_1_l21_l30'
    release_id      TEXT NOT NULL REFERENCES dataset_releases(release_id),
    description     TEXT,
    video_ids_json  TEXT NOT NULL,      -- JSON array of video ids
    created_at      TEXT DEFAULT (datetime('now'))
);
```

**Validation:**
- ✅ Search API cần: `filters.scope_id` / `filters.video_ids`
- ✅ UI cần: hiển thị scope hiện tại để tránh nộp nhầm ngoài batch
- ✅ Competition cần: đổi batch/range bằng config, không hard-code 2025

---

### 2.12. query_batches — Truy vấn theo đợt thi

```sql
CREATE TABLE query_batches (
    batch_id        TEXT PRIMARY KEY,
    source_type     TEXT NOT NULL,      -- 'csv', 'xlsx', 'json', 'platform_file'
    source_path     TEXT,
    scope_id        TEXT REFERENCES data_scopes(scope_id),
    total_queries   INTEGER DEFAULT 0,
    status          TEXT DEFAULT 'imported',
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE query_items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    query_id        TEXT NOT NULL,
    batch_id        TEXT NOT NULL REFERENCES query_batches(batch_id),
    query_text      TEXT NOT NULL,
    query_type      TEXT DEFAULT 'unknown', -- kis, qa, temporal, unknown
    status          TEXT DEFAULT 'todo',
    selected_answer TEXT,                    -- JSON: frame/time/answer_text
    confidence      REAL,
    notes           TEXT,
    updated_at      TEXT DEFAULT (datetime('now')),
    UNIQUE(batch_id, query_id)
);

CREATE INDEX idx_query_items_batch ON query_items(batch_id);
CREATE INDEX idx_query_items_status ON query_items(status);
```

**Validation:**
- ✅ Query batch workflow cần: import, status, selected answer
- ✅ Submission export cần: đọc state từ query batch
- ✅ Q&A mode cần: `selected_answer.answer_text` + evidence

---

## 3. SO SÁNH VỚI PLAN GỐC

| Bảng | Plan P2 §6.4 | Schema v1.1 | Thay đổi |
|------|:------------:|:-----------:|----------|
| videos | ✅ | ✅ | Thêm: width, height, filesize, format, has_audio |
| frames | ✅ | ✅ | Thêm: frame_index, extraction_method, is_keyframe, release_id |
| ocr_results | ✅ | ✅ | Thêm: language, ocr_engine, text_unaccent (W3). Tách bbox thành 4 cột |
| asr_segments | ✅ | ✅ | Thêm: speaker_id, asr_model, transcript_unaccent (W3) |
| objects | ✅ | ✅ | Thêm: color_secondary, area_ratio, position, detector |
| captions | ✅ | ✅ | Thêm: caption_vi, confidence |
| search_logs | ✅ | ✅ | Mở rộng: search_mode, fusion_weights, was_correct |
| **embeddings** | ❌ | ✅ | **MỚI** — tracking multi-model embeddings |
| **submission_log** | ❌ | ✅ | **MỚI** — competition submission tracking |
| **dataset_releases** | ❌ | ✅ | **MỚI** — data/index versioning |
| **data_scopes** | ❌ | ✅ | **MỚI** — batch/range scope filter |
| **query_batches/query_items** | ❌ | ✅ | **MỚI** — workflow sơ tuyển theo file truy vấn |

---

## 4. MIGRATION PLAN

| Giai đoạn | DB | Khi nào |
|-----------|----|---------| 
| MVP (W1-W2) | **SQLite** | File-based, zero config, FTS5 built-in |
| Production (W3+) | **PostgreSQL** | JSONB, GIN index, concurrent writes |
| Competition | PostgreSQL | Đã ổn định, không đổi |

**Migration script:** `scripts/migrate_sqlite_to_pg.py` (tạo W3)

---

## 5. KẾT LUẬN VALIDATION

### Schema đáp ứng đủ 13 modules?

| Module | Bảng liên quan | Đủ? |
|--------|---------------|:----:|
| M01 Keyframe | videos, frames | ✅ |
| M02 Embedding | frames, embeddings | ✅ |
| M03 OCR | frames, ocr_results, ocr_fts | ✅ |
| M04 ASR | videos, asr_segments, asr_fts | ✅ |
| M05 Object | frames, objects, frame_object_summary | ✅ |
| M06 Caption | frames, captions, caption_fts | ✅ |
| M07 Indexing | embeddings (ref), FTS tables | ✅ |
| M08 Query | search_logs (log parsed query) | ✅ |
| M09 Hybrid | Tất cả FTS + object + embeddings | ✅ |
| M10 Fusion | search_logs (log fusion weights) | ✅ |
| M11 Rerank | search_logs (log rerank results) | ✅ |
| M12 UI | frames (thumbnail), search_logs | ✅ |
| M13 Agent | search_logs (agent mode), submission_log | ✅ |
| Competition support | dataset_releases, data_scopes, query_batches, query_items, submission_log | ✅ |

**✅ Schema v1.1 đáp ứng đủ 13/13 modules và contract scope/query batch/submission mới.**
