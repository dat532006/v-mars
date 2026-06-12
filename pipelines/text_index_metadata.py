"""Metadata ingestion helpers for SQLite text indexes."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class FrameInfo:
    video_id: str
    timestamp: float
    frame_path: str
    thumbnail_path: str | None
    frame_index: int
    shot_id: str | None
    release_id: str


def load_metadata(metadata_dir: Path) -> dict[str, FrameInfo]:
    """Load M01 metadata and return frame_id -> frame info."""
    frame_index: dict[str, FrameInfo] = {}
    if not metadata_dir.exists():
        return frame_index

    for path in sorted(metadata_dir.glob("*_frames.json")):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        video_id = str(data.get("video_id") or path.stem.removesuffix("_frames"))
        release_id = str(data.get("release_id") or "sample_v001")
        for index, frame in enumerate(data.get("frames", [])):
            frame_id = str(frame.get("frame_id") or "")
            if not frame_id:
                continue
            frame_index[frame_id] = FrameInfo(
                video_id=video_id,
                timestamp=float(frame.get("timestamp") or 0.0),
                frame_path=str(frame.get("frame_path") or ""),
                thumbnail_path=frame.get("thumbnail_path"),
                frame_index=int(frame.get("frame_index") or index),
                shot_id=frame.get("shot_id"),
                release_id=release_id,
            )
    return frame_index


def insert_metadata(conn: sqlite3.Connection, metadata_dir: Path) -> dict[str, FrameInfo]:
    """Insert M01 metadata into videos/frames and return frame lookup."""
    frames = load_metadata(metadata_dir)
    if not frames:
        return frames

    video_ids: dict[str, str] = {}
    for path in sorted(metadata_dir.glob("*_frames.json")):
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        video_id = str(data.get("video_id") or path.stem.removesuffix("_frames"))
        release_id = str(data.get("release_id") or "sample_v001")
        video_ids[video_id] = release_id
        conn.execute(
            "INSERT OR IGNORE INTO dataset_releases (release_id, source, manifest_path, notes) "
            "VALUES (?, ?, ?, ?)",
            (
                release_id,
                data.get("source", "sample"),
                data.get("manifest_path", "data/manifests/sample_manifest.csv"),
                "Imported by build_text_index.py",
            ),
        )
        conn.execute(
            "INSERT OR IGNORE INTO videos "
            "(video_id, filename, filepath, duration, fps, has_audio, metadata) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                video_id,
                data.get("filename", f"{video_id}.mp4"),
                data.get("filepath", f"data/raw/sample_v001/{video_id}.mp4"),
                data.get("duration"),
                data.get("fps"),
                data.get("has_audio", True),
                json.dumps({"release_id": release_id}, ensure_ascii=False),
            ),
        )

    for frame_id, frame in frames.items():
        conn.execute(
            "INSERT OR IGNORE INTO frames "
            "(frame_id, video_id, frame_index, timestamp, frame_path, thumbnail_path, "
            "shot_id, release_id) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                frame_id,
                frame.video_id,
                frame.frame_index,
                frame.timestamp,
                frame.frame_path,
                frame.thumbnail_path,
                frame.shot_id,
                frame.release_id,
            ),
        )

    if video_ids:
        conn.execute(
            "INSERT OR REPLACE INTO data_scopes "
            "(scope_id, release_id, description, video_ids_json) VALUES (?, ?, ?, ?)",
            (
                "all",
                next(iter(video_ids.values())),
                "Default all scope",
                json.dumps(sorted(video_ids)),
            ),
        )
    conn.commit()
    return frames
