"""Normalize object JSON handoff records for text index ingestion."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class ObjectRecord:
    frame_id: str
    label: str
    bbox: tuple[float | None, float | None, float | None, float | None]
    confidence: float | None
    color_primary: str | None
    color_secondary: str | None
    area_ratio: float | None
    position: str | None
    detector: str


def iter_object_records(data: Any, *, fallback_video_id: str | None = None) -> list[dict[str, Any]]:
    """Extract flat object records from known W3 JSON variants."""
    if isinstance(data, list):
        return [item for item in data if isinstance(item, dict)]
    if not isinstance(data, dict):
        return []

    video_id = str(data.get("video_id") or fallback_video_id or "")
    records: list[dict[str, Any]] = []
    if isinstance(data.get("objects"), list):
        for item in data["objects"]:
            if isinstance(item, dict):
                enriched = dict(item)
                enriched.setdefault("video_id", video_id)
                if data.get("frame_id"):
                    enriched.setdefault("frame_id", data.get("frame_id"))
                records.append(enriched)
        if records:
            return records

    for frame in data.get("frames", []):
        if not isinstance(frame, dict):
            continue
        for item in frame.get("objects", []):
            if isinstance(item, dict):
                enriched = dict(item)
                enriched.setdefault("frame_id", frame.get("frame_id"))
                enriched.setdefault("video_id", frame.get("video_id") or video_id)
                records.append(enriched)
    if records:
        return records
    return [data] if "frame_id" in data and "label" in data else []


def _parse_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_bbox(
    raw: dict[str, Any],
) -> tuple[float | None, float | None, float | None, float | None]:
    value = raw.get("bbox")
    if isinstance(value, (list, tuple)) and len(value) >= 4:
        parsed = [_parse_float(item) for item in value[:4]]
        return (parsed[0], parsed[1], parsed[2], parsed[3])
    return (
        _parse_float(raw.get("bbox_x")),
        _parse_float(raw.get("bbox_y")),
        _parse_float(raw.get("bbox_w")),
        _parse_float(raw.get("bbox_h")),
    )


def _clean_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip().lower()
    return text or None


def _first_present(raw: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in raw:
            return raw[key]
    return None


def _count_hint_ignored(raw: dict[str, Any]) -> bool:
    count = _parse_float(raw.get("count"))
    return bool(count and count > 1)


def normalize_object_record(
    raw: dict[str, Any],
    frame_lookup: dict[str, Any],
    min_confidence: float,
) -> tuple[ObjectRecord | None, bool]:
    """Normalize one object JSON record and flag ignored count hints."""
    count_ignored = _count_hint_ignored(raw)
    frame_id = str(raw.get("frame_id") or "").strip()
    label = _clean_text(raw.get("label") or raw.get("class") or raw.get("name"))
    if not frame_id or frame_id not in frame_lookup or not label:
        return None, count_ignored

    confidence = _parse_float(_first_present(raw, "confidence", "score"))
    if confidence is not None and confidence < min_confidence:
        return None, count_ignored

    return (
        ObjectRecord(
            frame_id=frame_id,
            label=label,
            bbox=_parse_bbox(raw),
            confidence=confidence,
            color_primary=_clean_text(raw.get("color_primary") or raw.get("color")),
            color_secondary=_clean_text(raw.get("color_secondary")),
            area_ratio=_parse_float(raw.get("area_ratio")),
            position=_clean_text(raw.get("position")),
            detector=str(raw.get("detector") or raw.get("model") or "yolov8m"),
        ),
        count_ignored,
    )


def load_object_records(
    object_files: list[Path],
    frame_lookup: dict[str, Any],
    min_confidence: float,
) -> tuple[list[ObjectRecord], int, int]:
    """Load object records, returning records, skipped count, ignored count hints."""
    records: list[ObjectRecord] = []
    skipped = 0
    ignored_count_hints = 0
    for path in object_files:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        fallback_video_id = path.stem.removesuffix("_objects")
        for raw_record in iter_object_records(data, fallback_video_id=fallback_video_id):
            record, ignored_count = normalize_object_record(
                raw_record, frame_lookup, min_confidence
            )
            ignored_count_hints += int(ignored_count)
            if record is None:
                skipped += 1
            else:
                records.append(record)
    return records, skipped, ignored_count_hints
