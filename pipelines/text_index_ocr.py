"""OCR index ingestion helpers for build_text_index.py."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from pipelines.text_index_ocr_records import OcrRecord


def discover_ocr_json(ocr_dir: Path) -> list[Path]:
    """Find OCR output JSON files, excluding manifests/errors."""
    if not ocr_dir.exists():
        return []
    files = []
    for path in sorted(ocr_dir.glob("*.json")):
        name = path.name.lower()
        if name in {"ocr_run_manifest.json"} or name.endswith("_errors.json"):
            continue
        if name.endswith("_ocr.json") or name == "sample_v001_ocr_sample.json":
            files.append(path)
    return files


def ensure_ocr_schema(conn: sqlite3.Connection) -> None:
    """Ensure non-destructive W2 OCR columns are available."""
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(ocr_results)")}
    if "text_unaccent" not in columns:
        conn.execute("ALTER TABLE ocr_results ADD COLUMN text_unaccent TEXT")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_ocr_text_unaccent ON ocr_results(text_unaccent)")
    conn.commit()


def recreate_ocr_fts_table(conn: sqlite3.Connection) -> None:
    """Recreate OCR FTS only after overwrite policy has been checked."""
    conn.execute("DROP TABLE IF EXISTS ocr_fts")
    conn.execute(
        """
        CREATE VIRTUAL TABLE ocr_fts USING fts5(
            frame_id UNINDEXED,
            text_normalized,
            text_unaccent,
            content='ocr_results',
            content_rowid='id',
            tokenize='unicode61 remove_diacritics 2'
        )
        """
    )
    conn.commit()


def has_existing_ocr(conn: sqlite3.Connection) -> bool:
    row = conn.execute("SELECT COUNT(*) FROM ocr_results").fetchone()
    return bool(row and row[0] > 0)


def rebuild_ocr_fts(conn: sqlite3.Connection) -> None:
    """Populate the OCR FTS index from ocr_results."""
    conn.execute("INSERT INTO ocr_fts(ocr_fts) VALUES('rebuild')")
    conn.commit()


def insert_ocr_records(conn: sqlite3.Connection, records: list[OcrRecord]) -> None:
    conn.executemany(
        """
        INSERT INTO ocr_results
        (frame_id, text_raw, text_normalized, text_unaccent,
         bbox_x, bbox_y, bbox_w, bbox_h, confidence, language, ocr_engine)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                record.frame_id,
                record.text_raw,
                record.text_normalized,
                record.text_unaccent,
                record.bbox[0],
                record.bbox[1],
                record.bbox[2],
                record.bbox[3],
                record.confidence,
                "vi",
                record.engine,
            )
            for record in records
        ],
    )
    conn.commit()
