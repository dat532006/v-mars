"""Normalize OCR JSON handoff records for text index ingestion."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from backend.utils.text_normalization import normalize_text, strip_accents
from pipelines.text_index_metadata import FrameInfo


@dataclass(frozen=True)
class OcrRecord:
    frame_id: str
    video_id: str
    timestamp: float
    text_raw: str
    text_normalized: str
    text_unaccent: str
    bbox: tuple[float | None, float | None, float | None, float | None]
    confidence: float | None
    engine: str


def iter_raw_records(data: Any, *, fallback_video_id: str | None = None) -> list[dict[str, Any]]:
    """Extract flat OCR records from known W2 OCR JSON variants."""
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if not isinstance(data, dict):
        return []

    video_id = str(data.get("video_id") or fallback_video_id or "")
    if isinstance(data.get("ocr_details"), list):
        records = []
        for record in data["ocr_details"]:
            if isinstance(record, dict):
                enriched = dict(record)
                enriched.setdefault("video_id", video_id)
                records.append(enriched)
        return records

    records = []
    for frame in data.get("frames", []):
        if not isinstance(frame, dict):
            continue
        for item in frame.get("ocr_results", []):
            if isinstance(item, dict):
                enriched = dict(item)
                enriched.setdefault("frame_id", frame.get("frame_id"))
                enriched.setdefault("video_id", video_id)
                enriched.setdefault("timestamp", frame.get("timestamp"))
                records.append(enriched)
    if records:
        return records

    has_text = "text_raw" in data or "text" in data
    return [data] if "frame_id" in data and has_text else []


def parse_bbox(value: Any) -> tuple[float | None, float | None, float | None, float | None]:
    """Parse bbox [x, y, w, h] into DB columns."""
    if not isinstance(value, (list, tuple)) or len(value) < 4:
        return (None, None, None, None)
    parsed: list[float | None] = []
    for item in value[:4]:
        try:
            parsed.append(float(item) if item is not None else None)
        except (TypeError, ValueError):
            parsed.append(None)
    return (parsed[0], parsed[1], parsed[2], parsed[3])


def parse_confidence(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def normalize_ocr_record(
    raw: dict[str, Any],
    frame_lookup: dict[str, FrameInfo],
    min_confidence: float,
) -> OcrRecord | None:
    """Normalize a raw OCR JSON item into a DB-ready record."""
    frame_id = str(raw.get("frame_id") or "")
    frame = frame_lookup.get(frame_id)
    if not frame_id or frame is None:
        return None

    text_raw = str(
        raw.get("text_raw") or raw.get("text_corrected") or raw.get("text") or ""
    ).strip()
    confidence = parse_confidence(raw.get("confidence"))
    if not text_raw or (confidence is not None and confidence < min_confidence):
        return None

    text_normalized = str(raw.get("text_normalized") or normalize_text(text_raw))
    text_unaccent = str(raw.get("text_unaccent") or strip_accents(text_normalized))
    return OcrRecord(
        frame_id=frame_id,
        video_id=str(raw.get("video_id") or frame.video_id),
        timestamp=float(
            raw.get("timestamp") if raw.get("timestamp") is not None else frame.timestamp
        ),
        text_raw=text_raw,
        text_normalized=text_normalized,
        text_unaccent=text_unaccent,
        bbox=parse_bbox(raw.get("bbox")),
        confidence=confidence,
        engine=str(raw.get("engine") or raw.get("ocr_engine") or "paddleocr+vietocr"),
    )


def load_ocr_records(
    ocr_files: list[Path],
    frame_lookup: dict[str, FrameInfo],
    min_confidence: float,
) -> list[OcrRecord]:
    """Load and normalize all OCR records from OCR JSON files."""
    records = []
    for path in ocr_files:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        fallback_video_id = path.stem.removesuffix("_ocr")
        for raw_record in iter_raw_records(data, fallback_video_id=fallback_video_id):
            record = normalize_ocr_record(raw_record, frame_lookup, min_confidence)
            if record is not None:
                records.append(record)
    return records
