"""Pydantic models for database records.

Used for type-safe DB operations and API serialization.
Bám theo docs/Architecture/database_schema.md.
"""

from __future__ import annotations

from pydantic import BaseModel


class VideoRecord(BaseModel):
    """Record in videos table."""

    video_id: str
    filename: str
    filepath: str
    duration: float | None = None
    fps: float | None = None
    width: int | None = None
    height: int | None = None
    filesize: int | None = None
    format: str = "mp4"
    has_audio: bool = True
    metadata: str | None = None


class FrameRecord(BaseModel):
    """Record in frames table."""

    frame_id: str
    video_id: str
    frame_index: int
    timestamp: float
    frame_path: str
    thumbnail_path: str | None = None
    shot_id: str | None = None
    scene_type: str | None = None
    is_keyframe: bool = True
    extraction_method: str = "scene_detect"
    release_id: str | None = None
    metadata: str | None = None


class OcrRecord(BaseModel):
    """Record in ocr_results table."""

    frame_id: str
    text_raw: str
    text_normalized: str
    bbox_x: float | None = None
    bbox_y: float | None = None
    bbox_w: float | None = None
    bbox_h: float | None = None
    confidence: float | None = None
    language: str = "vi"
    ocr_engine: str = "paddleocr+vietocr"


class AsrRecord(BaseModel):
    """Record in asr_segments table."""

    video_id: str
    start_time: float
    end_time: float
    transcript: str
    transcript_normalized: str
    language: str = "vi"
    confidence: float | None = None
    speaker_id: str | None = None
    asr_model: str = "faster-whisper-large-v3"


class ObjectRecord(BaseModel):
    """Record in objects table."""

    frame_id: str
    label: str
    bbox_x: float | None = None
    bbox_y: float | None = None
    bbox_w: float | None = None
    bbox_h: float | None = None
    confidence: float | None = None
    color_primary: str | None = None
    color_secondary: str | None = None
    area_ratio: float | None = None
    position: str | None = None
    detector: str = "yolov8m"


class CaptionRecord(BaseModel):
    """Record in captions table."""

    frame_id: str
    caption_en: str
    caption_vi: str | None = None
    caption_model: str = "blip2"
    confidence: float | None = None


class SearchLogRecord(BaseModel):
    """Record in search_logs table."""

    session_id: str | None = None
    query_raw: str
    query_parsed: str | None = None
    search_mode: str = "manual"
    retrieval_channels: str | None = None
    fusion_weights: str | None = None
    results_top10: str | None = None
    selected_result: str | None = None
    was_correct: bool | None = None
    total_time_ms: int | None = None
    notes: str | None = None


class SubmissionLogRecord(BaseModel):
    """Record in submission_log table."""

    batch_id: str | None = None
    query_id: str | None = None
    query_type: str = "unknown"
    query_text: str
    dataset_scope: str = "all"
    submitted_frame: str
    submitted_video: str | None = None
    submitted_time: float | None = None
    answer_text: str | None = None
    confidence: float | None = None
    submission_rank: int | None = None
    is_correct: bool | None = None
    time_to_submit: int | None = None
    method: str = "manual"
    adapter: str | None = None
    export_file: str | None = None
    config_version: str | None = None
    index_version: str | None = None
    public_score: float | None = None
    private_score_if_available: float | None = None


class DatasetReleaseRecord(BaseModel):
    """Record in dataset_releases table."""

    release_id: str
    source: str
    manifest_path: str
    notes: str | None = None


class DataScopeRecord(BaseModel):
    """Record in data_scopes table."""

    scope_id: str
    release_id: str
    description: str | None = None
    video_ids_json: str = "[]"


class QueryBatchRecord(BaseModel):
    """Record in query_batches table."""

    batch_id: str
    source_type: str
    source_path: str | None = None
    scope_id: str | None = None
    total_queries: int = 0
    status: str = "imported"


class QueryItemRecord(BaseModel):
    """Record in query_items table."""

    query_id: str
    batch_id: str
    query_text: str
    query_type: str = "unknown"
    status: str = "todo"
    selected_answer: str | None = None
    confidence: float | None = None
    notes: str | None = None


class EmbeddingRecord(BaseModel):
    """Record in embeddings table."""

    frame_id: str
    model_name: str
    vector_dim: int
    vector_path: str
    vector_index: int
    norm: float | None = None
