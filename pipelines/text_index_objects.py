"""Object detection handoff ingestion helpers for build_text_index.py."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from pipelines.text_index_object_records import ObjectRecord


def discover_object_json(objects_dir: Path) -> list[Path]:
    """Find object detection handoff JSON files, excluding manifests/errors."""
    if not objects_dir.exists():
        return []
    files = []
    for path in sorted(objects_dir.glob("*.json")):
        name = path.name.lower()
        if name == "objects_run_manifest.json" or name.endswith("_errors.json"):
            continue
        if name.endswith("_objects.json"):
            files.append(path)
    return files


def has_existing_objects(conn: sqlite3.Connection) -> bool:
    row = conn.execute("SELECT COUNT(*) FROM objects").fetchone()
    return bool(row and row[0] > 0)


def ensure_object_schema(conn: sqlite3.Connection) -> None:
    """Ensure object lookup indexes exist."""
    conn.execute("CREATE INDEX IF NOT EXISTS idx_objects_frame ON objects(frame_id)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_objects_label ON objects(label)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_objects_color ON objects(color_primary)")
    conn.commit()


def insert_object_records(conn: sqlite3.Connection, records: list[ObjectRecord]) -> None:
    conn.executemany(
        """
        INSERT INTO objects
        (frame_id, label, bbox_x, bbox_y, bbox_w, bbox_h, confidence, color_primary,
         color_secondary, area_ratio, position, detector)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                record.frame_id,
                record.label,
                record.bbox[0],
                record.bbox[1],
                record.bbox[2],
                record.bbox[3],
                record.confidence,
                record.color_primary,
                record.color_secondary,
                record.area_ratio,
                record.position,
                record.detector,
            )
            for record in records
        ],
    )
    conn.commit()
