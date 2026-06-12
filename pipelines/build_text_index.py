"""Build SQLite text indexes from OCR/ASR/object JSON outputs.

Usage:
    py pipelines/build_text_index.py --overwrite
    py pipelines/build_text_index.py --channels asr,objects --overwrite
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.database.connection import init_database  # noqa: E402
from pipelines.text_index_asr import discover_asr_json  # noqa: E402
from pipelines.text_index_channel_builders import (  # noqa: E402
    build_asr,
    build_objects,
    build_ocr,
    empty_summary,
    fail_if_existing_rows,
)
from pipelines.text_index_metadata import insert_metadata  # noqa: E402
from pipelines.text_index_objects import discover_object_json  # noqa: E402
from pipelines.text_index_ocr import discover_ocr_json  # noqa: E402

CHANNEL_ALIASES = {"object": "objects"}
VALID_CHANNELS = {"ocr", "asr", "objects"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build SQLite text/metadata indexes from JSON")
    parser.add_argument("--ocr-dir", default="data/ocr", help="Directory containing OCR JSON")
    parser.add_argument("--asr-dir", default="data/asr", help="Directory containing ASR JSON")
    parser.add_argument("--objects-dir", default="data/objects")
    parser.add_argument("--metadata-dir", default="data/metadata", help="M01 metadata JSON dir")
    parser.add_argument("--db-path", default="data/vmars.db", help="SQLite database path")
    parser.add_argument("--overwrite", action="store_true", help="Rebuild existing rows/FTS")
    parser.add_argument("--channels", default="ocr,asr,objects")
    parser.add_argument("--min-confidence", type=float, default=0.3)
    parser.add_argument("--min-asr-confidence", type=float, default=0.0)
    parser.add_argument("--min-object-confidence", type=float, default=0.25)
    return parser.parse_args()


def normalize_channels(channels: str | Sequence[str]) -> tuple[str, ...]:
    """Normalize CLI/function channel input into canonical channel names."""
    raw_channels = channels.split(",") if isinstance(channels, str) else list(channels)
    normalized = []
    for raw in raw_channels:
        channel = CHANNEL_ALIASES.get(str(raw).strip().lower(), str(raw).strip().lower())
        if not channel:
            continue
        if channel not in VALID_CHANNELS:
            expected = ", ".join(sorted(VALID_CHANNELS))
            raise SystemExit(f"Unknown channel '{raw}'. Expected one of: {expected}")
        if channel not in normalized:
            normalized.append(channel)
    if not normalized:
        raise SystemExit("No index channels requested")
    return tuple(normalized)


def _discover_requested_files(
    *,
    requested: tuple[str, ...],
    ocr_dir: Path,
    asr_dir: Path,
    objects_dir: Path,
) -> tuple[list[Path], list[Path], list[Path]]:
    ocr_files = discover_ocr_json(ocr_dir) if "ocr" in requested else []
    asr_files = discover_asr_json(asr_dir) if "asr" in requested else []
    object_files = discover_object_json(objects_dir) if "objects" in requested else []
    return ocr_files, asr_files, object_files


def build_text_index(
    *,
    ocr_dir: Path,
    metadata_dir: Path,
    db_path: str,
    overwrite: bool,
    min_confidence: float,
    asr_dir: Path | None = None,
    objects_dir: Path | None = None,
    channels: str | Sequence[str] = ("ocr",),
    min_asr_confidence: float = 0.0,
    min_object_confidence: float = 0.25,
) -> dict[str, int]:
    """Build requested text/object indexes, returning summary counts."""
    requested = normalize_channels(channels)
    asr_dir = asr_dir or Path("data/asr")
    objects_dir = objects_dir or Path("data/objects")
    ocr_files, asr_files, object_files = _discover_requested_files(
        requested=requested,
        ocr_dir=ocr_dir,
        asr_dir=asr_dir,
        objects_dir=objects_dir,
    )
    if not any([ocr_files, asr_files, object_files]):
        if requested == ("ocr",):
            raise SystemExit(f"No OCR JSON found in {ocr_dir}")
        raise SystemExit("No OCR/ASR/object JSON found")

    conn = init_database(db_path)
    try:
        frame_lookup = insert_metadata(conn, metadata_dir)
        fail_if_existing_rows(
            conn,
            ocr_files=ocr_files,
            asr_files=asr_files,
            object_files=object_files,
            overwrite=overwrite,
        )
        summary = empty_summary(
            ocr_files=len(ocr_files),
            asr_files=len(asr_files),
            object_files=len(object_files),
        )
        if ocr_files:
            build_ocr(conn, ocr_files, frame_lookup, min_confidence, overwrite, summary)
        if asr_files:
            build_asr(conn, asr_files, frame_lookup, min_asr_confidence, overwrite, summary)
        if object_files:
            build_objects(
                conn,
                object_files,
                frame_lookup,
                min_object_confidence,
                overwrite,
                summary,
            )
        return summary
    finally:
        conn.close()


def main() -> None:
    args = parse_args()
    summary = build_text_index(
        ocr_dir=Path(args.ocr_dir),
        asr_dir=Path(args.asr_dir),
        objects_dir=Path(args.objects_dir),
        metadata_dir=Path(args.metadata_dir),
        db_path=args.db_path,
        overwrite=args.overwrite,
        min_confidence=args.min_confidence,
        channels=args.channels,
        min_asr_confidence=args.min_asr_confidence,
        min_object_confidence=args.min_object_confidence,
    )
    print("[build_text_index] Index build ready")
    for key, value in summary.items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
