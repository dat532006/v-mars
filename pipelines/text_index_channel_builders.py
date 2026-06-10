"""Per-channel build helpers for build_text_index.py."""

from __future__ import annotations

from pipelines.text_index_asr import (
    ensure_asr_schema,
    has_existing_asr,
    insert_asr_records,
    rebuild_asr_fts,
    recreate_asr_fts_table,
)
from pipelines.text_index_asr_records import load_asr_records
from pipelines.text_index_object_records import load_object_records
from pipelines.text_index_objects import (
    ensure_object_schema,
    has_existing_objects,
    insert_object_records,
)
from pipelines.text_index_ocr import (
    ensure_ocr_schema,
    has_existing_ocr,
    insert_ocr_records,
    rebuild_ocr_fts,
    recreate_ocr_fts_table,
)
from pipelines.text_index_ocr_records import load_ocr_records


def empty_summary(*, ocr_files: int, asr_files: int, object_files: int) -> dict[str, int]:
    return {
        "ocr_files": ocr_files,
        "ocr_records": 0,
        "ocr_frames_with_text": 0,
        "frames_with_text": 0,
        "asr_files": asr_files,
        "asr_segments": 0,
        "asr_videos": 0,
        "asr_skipped_records": 0,
        "object_files": object_files,
        "object_instances": 0,
        "object_frames": 0,
        "object_skipped_records": 0,
        "object_count_hints_ignored": 0,
    }


def fail_if_existing_rows(conn, *, ocr_files, asr_files, object_files, overwrite: bool) -> None:
    if overwrite:
        return
    if ocr_files and has_existing_ocr(conn):
        raise SystemExit("OCR rows already exist; rerun with --overwrite to rebuild")
    if asr_files and has_existing_asr(conn):
        raise SystemExit("ASR rows already exist; rerun with --overwrite to rebuild")
    if object_files and has_existing_objects(conn):
        raise SystemExit("Object rows already exist; rerun with --overwrite to rebuild")


def build_ocr(conn, ocr_files, frame_lookup, min_confidence, overwrite, summary) -> None:
    ensure_ocr_schema(conn)
    recreate_ocr_fts_table(conn)
    if overwrite:
        conn.execute("DELETE FROM ocr_results")
        conn.commit()

    records = load_ocr_records(ocr_files, frame_lookup, min_confidence)
    if not records:
        raise SystemExit("No OCR records matched metadata/min-confidence; index not built")
    insert_ocr_records(conn, records)
    rebuild_ocr_fts(conn)
    summary["ocr_records"] = len(records)
    summary["ocr_frames_with_text"] = len({record.frame_id for record in records})
    summary["frames_with_text"] = summary["ocr_frames_with_text"]


def build_asr(conn, asr_files, frame_lookup, min_asr_confidence, overwrite, summary) -> None:
    ensure_asr_schema(conn)
    recreate_asr_fts_table(conn)
    if overwrite:
        conn.execute("DELETE FROM asr_segments")
        conn.commit()

    records, skipped = load_asr_records(asr_files, frame_lookup, min_asr_confidence)
    if not records:
        raise SystemExit("No ASR records matched metadata/min-confidence; index not built")
    insert_asr_records(conn, records)
    rebuild_asr_fts(conn)
    summary["asr_segments"] = len(records)
    summary["asr_videos"] = len({record.video_id for record in records})
    summary["asr_skipped_records"] = skipped


def build_objects(
    conn, object_files, frame_lookup, min_object_confidence, overwrite, summary
) -> None:
    ensure_object_schema(conn)
    if overwrite:
        conn.execute("DELETE FROM objects")
        conn.commit()

    records, skipped, ignored_count_hints = load_object_records(
        object_files,
        frame_lookup,
        min_object_confidence,
    )
    if not records:
        raise SystemExit("No object records matched metadata/min-confidence; index not built")
    insert_object_records(conn, records)
    summary["object_instances"] = len(records)
    summary["object_frames"] = len({record.frame_id for record in records})
    summary["object_skipped_records"] = skipped
    summary["object_count_hints_ignored"] = ignored_count_hints
