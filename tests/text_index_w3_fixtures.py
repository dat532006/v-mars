"""Fixture writers for W3 text index tests."""

from __future__ import annotations

import json
from pathlib import Path


def write_metadata(metadata_dir: Path) -> None:
    v1_frames = [
        {
            "frame_id": "v1_f0001",
            "timestamp": 5.0,
            "frame_path": "data/frames/v1/f1.jpg",
            "thumbnail_path": "data/thumbnails/v1/t1.jpg",
        },
        {
            "frame_id": "v1_f0002",
            "timestamp": 9.0,
            "frame_path": "data/frames/v1/f2.jpg",
            "thumbnail_path": "data/thumbnails/v1/t2.jpg",
        },
    ]
    v2_frames = [
        {
            "frame_id": "v2_f0001",
            "timestamp": 5.0,
            "frame_path": "data/frames/v2/f1.jpg",
            "thumbnail_path": "data/thumbnails/v2/t1.jpg",
        }
    ]
    for video_id, frames in {"v1": v1_frames, "v2": v2_frames}.items():
        (metadata_dir / f"{video_id}_frames.json").write_text(
            json.dumps(
                {"video_id": video_id, "release_id": "sample_v001", "frames": frames},
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )


def write_asr(asr_dir: Path) -> None:
    (asr_dir / "v1_asr.json").write_text(
        json.dumps(
            {
                "video_id": "v1",
                "segments": [
                    {
                        "t_start": 4.0,
                        "t_end": 6.0,
                        "text_raw": "Xin ch\u00e0o th\u00e0nh ph\u1ed1",
                        "transcript_normalized": "xin ch\u00e0o th\u00e0nh ph\u1ed1",
                        "transcript_unaccent": "xin chao thanh pho",
                        "frame_id": ["v1_f0001"],
                        "confidence": 0.9,
                    },
                    {
                        "t_start": 8.0,
                        "t_end": 10.0,
                        "transcript": "VinFast \u0111ang ch\u1ea1y",
                        "confidence": 0.8,
                    },
                    {"t_start": 1.0, "t_end": 2.0, "transcript": "low", "confidence": 0.1},
                    {
                        "video_id": "missing",
                        "t_start": 1.0,
                        "t_end": 2.0,
                        "transcript": "unknown video",
                        "confidence": 0.9,
                    },
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def write_objects(objects_dir: Path) -> None:
    records = [
        {
            "frame_id": "v1_f0001",
            "label": "person",
            "bbox": [1, 2, 30, 40],
            "confidence": 0.9,
            "color": "red",
            "count": 2,
        },
        {
            "frame_id": "v1_f0001",
            "label": "person",
            "bbox": [4, 5, 10, 12],
            "confidence": 0.8,
            "color_primary": "red",
        },
        {"frame_id": "v1_f0001", "label": "car", "bbox": [6, 7, 20, 30], "confidence": 0.7},
        {"frame_id": "v2_f0001", "label": "person", "bbox": [1, 1, 8, 8], "confidence": 0.95},
        {"frame_id": "v1_f0002", "label": "person", "confidence": 0.1},
        {"frame_id": "missing_f0001", "label": "person", "confidence": 0.9},
    ]
    (objects_dir / "v1_objects.json").write_text(
        json.dumps({"video_id": "v1", "objects": records}, ensure_ascii=False),
        encoding="utf-8",
    )
