"""Clip-level frame helpers for W4 VLM reranking."""

from __future__ import annotations

import logging
from typing import Any

from backend.database.connection import get_connection

logger = logging.getLogger("vmars.rerank_clip")


def fetch_clip_frames(video_id: str, timestamp: float, n: int = 5) -> list[dict[str, Any]]:
    """Return up to n frames closest to timestamp in the same video.

    Frames are selected by absolute distance to the target timestamp, then
    returned in real chronological order. Missing videos or DB/schema issues are
    treated as no-data conditions and return an empty list.
    """
    if not video_id or n <= 0:
        return []
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT frame_id, video_id, timestamp, frame_path, thumbnail_path
            FROM frames
            WHERE video_id = ?
            ORDER BY ABS(timestamp - ?) ASC, timestamp ASC
            LIMIT ?
            """,
            (video_id, float(timestamp), int(n)),
        ).fetchall()
    except Exception as exc:  # pragma: no cover - defensive DB fallback
        logger.warning("fetch_clip_frames failed for %s: %s", video_id, exc)
        return []
    finally:
        conn.close()

    frames = [dict(row) for row in rows]
    return sorted(frames, key=lambda item: float(item.get("timestamp") or 0.0))


def clip_frame_paths(video_id: str, timestamp: float, n: int = 5) -> list[str]:
    """Convenience wrapper returning only non-empty frame_path strings."""
    return [
        str(frame["frame_path"])
        for frame in fetch_clip_frames(video_id, timestamp, n=n)
        if frame.get("frame_path")
    ]
