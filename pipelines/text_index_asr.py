"""ASR handoff ingestion helpers for build_text_index.py."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from pipelines.text_index_asr_records import AsrRecord


def discover_asr_json(asr_dir: Path) -> list[Path]:
    """Find ASR handoff JSON files, excluding manifests/errors."""
    if not asr_dir.exists():
        return []
    files = []
    for path in sorted(asr_dir.glob("*.json")):
        name = path.name.lower()
        if name == "asr_run_manifest.json" or name.endswith("_errors.json"):
            continue
        if name.endswith("_asr.json"):
            files.append(path)
    return files


def ensure_asr_schema(conn: sqlite3.Connection) -> None:
    """Ensure ASR additive columns/indexes exist on older SQLite DBs."""
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(asr_segments)")}
    if "transcript_unaccent" not in columns:
        conn.execute("ALTER TABLE asr_segments ADD COLUMN transcript_unaccent TEXT")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_asr_unaccent ON asr_segments(transcript_unaccent)")
    conn.commit()


def recreate_asr_fts_table(conn: sqlite3.Connection) -> None:
    """Recreate ASR FTS after overwrite policy has been checked."""
    conn.execute("DROP TABLE IF EXISTS asr_fts")
    conn.execute(
        """
        CREATE VIRTUAL TABLE asr_fts USING fts5(
            video_id UNINDEXED,
            transcript_normalized,
            transcript_unaccent,
            content='asr_segments',
            content_rowid='id',
            tokenize='unicode61 remove_diacritics 2'
        )
        """
    )
    conn.commit()


def has_existing_asr(conn: sqlite3.Connection) -> bool:
    row = conn.execute("SELECT COUNT(*) FROM asr_segments").fetchone()
    return bool(row and row[0] > 0)


def rebuild_asr_fts(conn: sqlite3.Connection) -> None:
    conn.execute("INSERT INTO asr_fts(asr_fts) VALUES('rebuild')")
    conn.commit()


def insert_asr_records(conn: sqlite3.Connection, records: list[AsrRecord]) -> None:
    conn.executemany(
        """
        INSERT INTO asr_segments
        (video_id, start_time, end_time, transcript, transcript_normalized,
         transcript_unaccent, language, confidence, speaker_id, asr_model)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                record.video_id,
                record.start_time,
                record.end_time,
                record.transcript,
                record.transcript_normalized,
                record.transcript_unaccent,
                record.language,
                record.confidence,
                record.speaker_id,
                record.asr_model,
            )
            for record in records
        ],
    )
    conn.commit()
