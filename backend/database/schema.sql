-- V-MARS Database Schema (SQLite MVP)
-- Source: docs/Architecture/database_schema.md v1.1
-- Engine: SQLite with FTS5

-- ============================================================
-- 1. CORE DATA TABLES
-- ============================================================

CREATE TABLE IF NOT EXISTS videos (
    video_id    TEXT PRIMARY KEY,
    filename    TEXT NOT NULL,
    filepath    TEXT NOT NULL,
    duration    REAL,
    fps         REAL,
    width       INTEGER,
    height      INTEGER,
    filesize    INTEGER,
    format      TEXT DEFAULT 'mp4',
    has_audio   BOOLEAN DEFAULT TRUE,
    metadata    TEXT,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_videos_filename ON videos(filename);

CREATE TABLE IF NOT EXISTS frames (
    frame_id        TEXT PRIMARY KEY,
    video_id        TEXT NOT NULL REFERENCES videos(video_id),
    frame_index     INTEGER NOT NULL,
    timestamp       REAL NOT NULL,
    frame_path      TEXT NOT NULL,
    thumbnail_path  TEXT,
    shot_id         TEXT,
    scene_type      TEXT,
    is_keyframe     BOOLEAN DEFAULT TRUE,
    extraction_method TEXT DEFAULT 'scene_detect',
    release_id      TEXT,
    metadata        TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_frames_video ON frames(video_id);
CREATE INDEX IF NOT EXISTS idx_frames_timestamp ON frames(video_id, timestamp);
CREATE INDEX IF NOT EXISTS idx_frames_shot ON frames(shot_id);

-- ============================================================
-- 2. FEATURE TABLES (populated by offline pipelines)
-- ============================================================

CREATE TABLE IF NOT EXISTS ocr_results (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    frame_id        TEXT NOT NULL REFERENCES frames(frame_id),
    text_raw        TEXT NOT NULL,
    text_normalized TEXT NOT NULL,
    text_unaccent   TEXT,
    bbox_x          REAL,
    bbox_y          REAL,
    bbox_w          REAL,
    bbox_h          REAL,
    confidence      REAL,
    language        TEXT DEFAULT 'vi',
    ocr_engine      TEXT DEFAULT 'paddleocr+vietocr',
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_ocr_frame ON ocr_results(frame_id);
CREATE INDEX IF NOT EXISTS idx_ocr_text ON ocr_results(text_normalized);
-- idx_ocr_text_unaccent: created at index-build time after the additive
-- text_unaccent column exists (see pipelines/build_text_index.py), so a fresh
-- start against an older DB does not fail on a not-yet-migrated column.

CREATE TABLE IF NOT EXISTS asr_segments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id        TEXT NOT NULL REFERENCES videos(video_id),
    start_time      REAL NOT NULL,
    end_time        REAL NOT NULL,
    transcript      TEXT NOT NULL,
    transcript_normalized TEXT NOT NULL,
    transcript_unaccent TEXT,
    language        TEXT DEFAULT 'vi',
    confidence      REAL,
    speaker_id      TEXT,
    asr_model       TEXT DEFAULT 'faster-whisper-large-v3',
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_asr_video ON asr_segments(video_id);
CREATE INDEX IF NOT EXISTS idx_asr_time ON asr_segments(video_id, start_time);
-- idx_asr_unaccent: created at index-build time after transcript_unaccent exists
-- (mirrors OCR; keeps startup safe on a not-yet-migrated older DB).

CREATE TABLE IF NOT EXISTS objects (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    frame_id        TEXT NOT NULL REFERENCES frames(frame_id),
    label           TEXT NOT NULL,
    bbox_x          REAL,
    bbox_y          REAL,
    bbox_w          REAL,
    bbox_h          REAL,
    confidence      REAL,
    color_primary   TEXT,
    color_secondary TEXT,
    area_ratio      REAL,
    position        TEXT,
    detector        TEXT DEFAULT 'yolov8m',
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_objects_frame ON objects(frame_id);
CREATE INDEX IF NOT EXISTS idx_objects_label ON objects(label);
CREATE INDEX IF NOT EXISTS idx_objects_color ON objects(color_primary);

CREATE TABLE IF NOT EXISTS captions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    frame_id        TEXT NOT NULL REFERENCES frames(frame_id),
    caption_en      TEXT NOT NULL,
    caption_vi      TEXT,
    caption_model   TEXT DEFAULT 'blip2',
    confidence      REAL,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_captions_frame ON captions(frame_id);

CREATE TABLE IF NOT EXISTS embeddings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    frame_id        TEXT NOT NULL REFERENCES frames(frame_id),
    model_name      TEXT NOT NULL,
    vector_dim      INTEGER NOT NULL,
    vector_path     TEXT NOT NULL,
    vector_index    INTEGER NOT NULL,
    norm            REAL,
    created_at      TEXT DEFAULT (datetime('now')),
    UNIQUE(frame_id, model_name)
);

CREATE INDEX IF NOT EXISTS idx_emb_frame ON embeddings(frame_id);
CREATE INDEX IF NOT EXISTS idx_emb_model ON embeddings(model_name);

-- ============================================================
-- 3. LOGGING & COMPETITION TABLES
-- ============================================================

CREATE TABLE IF NOT EXISTS search_logs (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id      TEXT,
    query_raw       TEXT NOT NULL,
    query_parsed    TEXT,
    search_mode     TEXT DEFAULT 'manual',
    retrieval_channels TEXT,
    fusion_weights  TEXT,
    results_top10   TEXT,
    selected_result TEXT,
    was_correct     BOOLEAN,
    total_time_ms   INTEGER,
    notes           TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_search_session ON search_logs(session_id);
CREATE INDEX IF NOT EXISTS idx_search_time ON search_logs(created_at);

CREATE TABLE IF NOT EXISTS submission_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id        TEXT,
    query_id        TEXT,
    query_type      TEXT DEFAULT 'unknown',
    query_text      TEXT NOT NULL,
    dataset_scope   TEXT DEFAULT 'all',
    submitted_frame TEXT NOT NULL,
    submitted_video TEXT,
    submitted_time  REAL,
    answer_text     TEXT,
    confidence      REAL,
    submission_rank INTEGER,
    is_correct      BOOLEAN,
    time_to_submit  INTEGER,
    method          TEXT DEFAULT 'manual',
    adapter         TEXT,
    export_file     TEXT,
    config_version  TEXT,
    index_version   TEXT,
    public_score    REAL,
    private_score_if_available REAL,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS dataset_releases (
    release_id      TEXT PRIMARY KEY,
    source          TEXT NOT NULL,
    manifest_path   TEXT NOT NULL,
    created_at      TEXT DEFAULT (datetime('now')),
    notes           TEXT
);

CREATE TABLE IF NOT EXISTS data_scopes (
    scope_id        TEXT PRIMARY KEY,
    release_id      TEXT NOT NULL REFERENCES dataset_releases(release_id),
    description     TEXT,
    video_ids_json  TEXT NOT NULL,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS query_batches (
    batch_id        TEXT PRIMARY KEY,
    source_type     TEXT NOT NULL,
    source_path     TEXT,
    scope_id        TEXT REFERENCES data_scopes(scope_id),
    total_queries   INTEGER DEFAULT 0,
    status          TEXT DEFAULT 'imported',
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS query_items (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    query_id        TEXT NOT NULL,
    batch_id        TEXT NOT NULL REFERENCES query_batches(batch_id),
    query_text      TEXT NOT NULL,
    query_type      TEXT DEFAULT 'unknown',
    status          TEXT DEFAULT 'todo',
    selected_answer TEXT,
    confidence      REAL,
    notes           TEXT,
    updated_at      TEXT DEFAULT (datetime('now')),
    UNIQUE(batch_id, query_id)
);

CREATE INDEX IF NOT EXISTS idx_query_items_batch ON query_items(batch_id);
CREATE INDEX IF NOT EXISTS idx_query_items_status ON query_items(status);

-- ============================================================
-- 4. FULL-TEXT SEARCH INDEXES (FTS5)
-- ============================================================

-- FTS tables are populated or rebuilt by the offline indexing pipeline.
-- They intentionally do not use triggers in the SQLite MVP so bulk imports
-- stay deterministic and can rebuild text indexes explicitly per release.

-- ocr_fts / asr_fts use the unicode61 remove_diacritics 2 tokenizer plus a
-- *_unaccent column so accent-insensitive Vietnamese BM25 matches. This
-- definition is the single source of truth and must match what the offline
-- index builder recreates (see pipelines/build_text_index.py).
CREATE VIRTUAL TABLE IF NOT EXISTS ocr_fts USING fts5(
    frame_id UNINDEXED,
    text_normalized,
    text_unaccent,
    content='ocr_results',
    content_rowid='id',
    tokenize='unicode61 remove_diacritics 2'
);

CREATE VIRTUAL TABLE IF NOT EXISTS asr_fts USING fts5(
    video_id UNINDEXED,
    transcript_normalized,
    transcript_unaccent,
    content='asr_segments',
    content_rowid='id',
    tokenize='unicode61 remove_diacritics 2'
);

CREATE VIRTUAL TABLE IF NOT EXISTS caption_fts USING fts5(
    frame_id,
    caption_en,
    content=captions,
    content_rowid=id
);

-- ============================================================
-- 5. AGGREGATED VIEWS
-- ============================================================

CREATE VIEW IF NOT EXISTS frame_object_summary AS
SELECT
    frame_id,
    GROUP_CONCAT(DISTINCT label) AS labels,
    COUNT(*) AS total_objects,
    SUM(CASE WHEN label = 'person' THEN 1 ELSE 0 END) AS num_people,
    SUM(CASE WHEN label IN ('car','truck','bus','motorcycle') THEN 1 ELSE 0 END) AS num_vehicles,
    GROUP_CONCAT(DISTINCT color_primary) AS colors
FROM objects
WHERE confidence >= 0.5
GROUP BY frame_id;
