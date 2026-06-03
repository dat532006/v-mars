"""Build the W2 SQLite OCR text index from OCR JSON outputs.

Usage:
    py pipelines/build_text_index.py --overwrite
    py pipelines/build_text_index.py --ocr-dir data/ocr --metadata-dir data/metadata
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.database.connection import init_database  # noqa: E402
from backend.utils.text_normalization import normalize_text, strip_accents  # noqa: E402


@dataclass(frozen=True)
class FrameInfo:
    video_id: str
    timestamp: float
    frame_path: str
    thumbnail_path: str | None
    frame_index: int
    shot_id: str | None
    release_id: str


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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build SQLite FTS index from OCR JSON")
    parser.add_argument("--ocr-dir", default="data/ocr", help="Directory containing OCR JSON")
    parser.add_argument("--metadata-dir", default="data/metadata", help="M01 metadata JSON dir")
    parser.add_argument("--db-path", default="data/vmars.db", help="SQLite database path")
    parser.add_argument("--overwrite", action="store_true", help="Rebuild existing OCR rows/FTS")
    parser.add_argument("--min-confidence", type=float, default=0.3)
    return parser.parse_args()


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
                json.dumps(sorted(video_ids), ensure_ascii=False),
            ),
        )
    conn.commit()
    return frames


def ensure_ocr_schema(conn: sqlite3.Connection) -> None:
    """Ensure non-destructive W2 OCR columns are available."""
    columns = {row["name"] for row in conn.execute("PRAGMA table_info(ocr_results)")}
    if "text_unaccent" not in columns:
        conn.execute("ALTER TABLE ocr_results ADD COLUMN text_unaccent TEXT")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_ocr_text_unaccent ON ocr_results(text_unaccent)")
    conn.commit()


def recreate_fts_table(conn: sqlite3.Connection) -> None:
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
        frame_id = frame.get("frame_id")
        for item in frame.get("ocr_results", []):
            if isinstance(item, dict):
                enriched = dict(item)
                enriched.setdefault("frame_id", frame_id)
                enriched.setdefault("video_id", video_id)
                enriched.setdefault("timestamp", frame.get("timestamp"))
                records.append(enriched)
    if records:
        return records

    if "frame_id" in data and ("text_raw" in data or "text" in data):
        return [data]
    return []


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


def normalize_record(
    raw: dict[str, Any],
    frame_lookup: dict[str, FrameInfo],
    min_confidence: float,
) -> OcrRecord | None:
    """Normalize a raw OCR JSON item into a DB-ready record."""
    frame_id = str(raw.get("frame_id") or "")
    if not frame_id:
        return None
    frame = frame_lookup.get(frame_id)
    if frame is None:
        return None

    text_raw = str(raw.get("text_raw") or raw.get("text_corrected") or raw.get("text") or "").strip()
    if not text_raw:
        return None

    confidence = parse_confidence(raw.get("confidence"))
    if confidence is not None and confidence < min_confidence:
        return None

    text_normalized = str(raw.get("text_normalized") or normalize_text(text_raw))
    text_unaccent = str(raw.get("text_unaccent") or strip_accents(text_normalized))
    return OcrRecord(
        frame_id=frame_id,
        video_id=str(raw.get("video_id") or frame.video_id),
        timestamp=float(raw.get("timestamp") if raw.get("timestamp") is not None else frame.timestamp),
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
            record = normalize_record(raw_record, frame_lookup, min_confidence)
            if record is not None:
                records.append(record)
    return records


def has_existing_ocr(conn: sqlite3.Connection) -> bool:
    row = conn.execute("SELECT COUNT(*) FROM ocr_results").fetchone()
    return bool(row and row[0] > 0)


def rebuild_fts(conn: sqlite3.Connection) -> None:
    """Populate the OCR FTS index from ocr_results."""
    conn.execute("INSERT INTO ocr_fts(ocr_fts) VALUES('rebuild')")
    conn.commit()


def build_text_index(
    *,
    ocr_dir: Path,
    metadata_dir: Path,
    db_path: str,
    overwrite: bool,
    min_confidence: float,
) -> dict[str, int]:
    """Build OCR rows and FTS index, returning summary counts."""
    ocr_files = discover_ocr_json(ocr_dir)
    if not ocr_files:
        raise SystemExit(f"No OCR JSON found in {ocr_dir}")

    conn = init_database(db_path)
    try:
        frame_lookup = insert_metadata(conn, metadata_dir)

        if has_existing_ocr(conn):
            if not overwrite:
                raise SystemExit("OCR rows already exist; rerun with --overwrite to rebuild")
            ensure_ocr_schema(conn)
            recreate_fts_table(conn)
            conn.execute("DELETE FROM ocr_results")
            conn.commit()
        else:
            ensure_ocr_schema(conn)
            recreate_fts_table(conn)

        records = load_ocr_records(ocr_files, frame_lookup, min_confidence)
        if not records:
            raise SystemExit("No OCR records matched metadata/min-confidence; index not built")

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
        rebuild_fts(conn)

        frames_with_text = len({record.frame_id for record in records})
        return {
            "ocr_files": len(ocr_files),
            "ocr_records": len(records),
            "frames_with_text": frames_with_text,
        }
    finally:
        conn.close()


def main() -> None:
    args = parse_args()
    summary = build_text_index(
        ocr_dir=Path(args.ocr_dir),
        metadata_dir=Path(args.metadata_dir),
        db_path=args.db_path,
        overwrite=args.overwrite,
        min_confidence=args.min_confidence,
    )
    print("[build_text_index] OCR index ready")
    for key, value in summary.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
