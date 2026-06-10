"""Normalize ASR JSON handoff records for text index ingestion."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from backend.utils.text_normalization import normalize_text, strip_accents


@dataclass(frozen=True)
class AsrRecord:
    video_id: str
    start_time: float
    end_time: float
    transcript: str
    transcript_normalized: str
    transcript_unaccent: str
    language: str
    confidence: float | None
    speaker_id: str | None
    asr_model: str


def iter_asr_segments(data: Any, *, fallback_video_id: str | None = None) -> list[dict[str, Any]]:
    """Extract flat ASR segment records from known W3 JSON variants."""
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if not isinstance(data, dict):
        return []

    video_id = str(data.get("video_id") or fallback_video_id or "")
    for key in ("segments", "asr_segments", "records"):
        if isinstance(data.get(key), list):
            records = []
            for segment in data[key]:
                if isinstance(segment, dict):
                    enriched = dict(segment)
                    enriched.setdefault("video_id", video_id)
                    records.append(enriched)
            return records

    has_text = "text_raw" in data or "transcript" in data or "text" in data
    return [data] if "video_id" in data and has_text else []


def _parse_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _frame_ids(raw_value: Any) -> list[str]:
    if isinstance(raw_value, list):
        return [str(item) for item in raw_value if str(item or "").strip()]
    return [str(raw_value)] if raw_value else []


def _video_id_from_frames(frame_ids: list[str], frame_lookup: dict[str, Any]) -> str | None:
    for frame_id in frame_ids:
        frame = frame_lookup.get(frame_id)
        if frame is not None:
            return str(frame.video_id)
    return None


def _time_value(raw: dict[str, Any], *keys: str) -> float | None:
    for key in keys:
        if key in raw:
            return _parse_float(raw[key])
    return None


def normalize_asr_record(
    raw: dict[str, Any],
    frame_lookup: dict[str, Any],
    min_confidence: float,
    fallback_video_id: str | None = None,
    known_video_ids: set[str] | None = None,
) -> AsrRecord | None:
    """Normalize ASR JSON into one asr_segments row.

    Args:
        raw: A single raw ASR segment dict from the handoff JSON.
        frame_lookup: Mapping of frame_id to frame objects (used for video_id
            resolution when ``raw`` does not carry one directly).
        min_confidence: Segments with confidence below this threshold are
            dropped.  Pass ``0.0`` to keep all segments regardless of score.
        fallback_video_id: Video ID to use when neither ``raw`` nor
            ``frame_lookup`` can resolve one.
        known_video_ids: Pre-computed set of valid video IDs derived from
            ``frame_lookup``.  When ``None`` (backward-compatible default for
            callers that do not supply it, e.g. existing unit tests) the set is
            computed from ``frame_lookup`` on each call.  Callers processing
            many records should compute this once and pass it in to avoid an
            O(n×m) rebuild per record.
    """
    frame_ids = _frame_ids(raw.get("frame_id"))
    if known_video_ids is None:
        known_video_ids = {str(frame.video_id) for frame in frame_lookup.values()}
    video_id = str(raw.get("video_id") or "").strip()
    if not video_id:
        video_id = _video_id_from_frames(frame_ids, frame_lookup) or str(fallback_video_id or "")
    if not video_id or (known_video_ids and video_id not in known_video_ids):
        return None

    start_time = _time_value(raw, "t_start", "start_time", "start")
    end_time = _time_value(raw, "t_end", "end_time", "end")
    if start_time is None:
        return None
    if end_time is None:
        end_time = start_time
    if end_time < start_time:
        return None

    transcript = str(raw.get("text_raw") or raw.get("transcript") or raw.get("text") or "").strip()
    confidence = _parse_float(raw.get("confidence"))
    if not transcript or (confidence is not None and confidence < min_confidence):
        return None

    normalized = str(
        raw.get("text_normalized") or raw.get("transcript_normalized") or normalize_text(transcript)
    )
    unaccent = str(
        raw.get("text_unaccent") or raw.get("transcript_unaccent") or strip_accents(normalized)
    )
    return AsrRecord(
        video_id=video_id,
        start_time=start_time,
        end_time=end_time,
        transcript=transcript,
        transcript_normalized=normalized,
        transcript_unaccent=unaccent,
        language=str(raw.get("language") or "vi"),
        confidence=confidence,
        speaker_id=raw.get("speaker_id"),
        asr_model=str(raw.get("asr_model") or raw.get("model") or "faster-whisper"),
    )


def load_asr_records(
    asr_files: list[Path],
    frame_lookup: dict[str, Any],
    min_confidence: float,
) -> tuple[list[AsrRecord], int]:
    """Load and normalize ASR records, returning records and skipped count."""
    # Compute once; reuse for every record to avoid O(n×m) rebuild.
    known_video_ids: set[str] = {str(frame.video_id) for frame in frame_lookup.values()}
    records: list[AsrRecord] = []
    skipped = 0
    for path in asr_files:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        fallback_video_id = path.stem.removesuffix("_asr")
        for raw_record in iter_asr_segments(data, fallback_video_id=fallback_video_id):
            record = normalize_asr_record(
                raw_record,
                frame_lookup,
                min_confidence,
                fallback_video_id,
                known_video_ids=known_video_ids,
            )
            if record is None:
                skipped += 1
            else:
                records.append(record)
    return records, skipped
