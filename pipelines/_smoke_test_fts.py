"""Smoke test FTS5 import for OCR results (Gate Handoff M5)."""

import glob
import json
import os
import sqlite3
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    pass

# Fix P1.2 — hỗ trợ direct invocation
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.utils.text_normalization import normalize_vietnamese

DB_PATH = "data/db/smoke_test_ocr.db"


def setup_db():
    """Tạo DB SQLite + FTS5 table cho smoke test."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE ocr_results (
            ocr_id INTEGER PRIMARY KEY AUTOINCREMENT,
            video_id TEXT NOT NULL,
            frame_id TEXT NOT NULL,
            bbox_x INTEGER NOT NULL,
            bbox_y INTEGER NOT NULL,
            bbox_w INTEGER NOT NULL,
            bbox_h INTEGER NOT NULL,
            text_raw TEXT NOT NULL,
            text_normalized TEXT NOT NULL,
            text_unaccent TEXT NOT NULL,
            confidence REAL,
            engine TEXT
        )
    """)
    c.execute("""
        CREATE VIRTUAL TABLE fts_ocr USING fts5(
            text_unaccent,
            text_raw,
            content='ocr_results',
            content_rowid='ocr_id'
        )
    """)
    return conn


def import_data(conn):
    """Import OCR JSON vào SQLite. Trả về số records."""
    c = conn.cursor()
    records = []

    for fp in glob.glob("data/ocr/video_*_ocr.json"):
        with open(fp, encoding="utf-8") as f:
            data = json.load(f)

        for r in data["ocr_details"]:
            bbox = r["bbox"]
            records.append(
                (
                    r["video_id"],
                    r["frame_id"],
                    bbox[0],
                    bbox[1],
                    bbox[2],
                    bbox[3],
                    r["text_raw"],
                    r["text_normalized"],
                    r["text_unaccent"],
                    r["confidence"],
                    r["engine"],
                )
            )

    c.executemany(
        """
        INSERT INTO ocr_results(
            video_id, frame_id, bbox_x, bbox_y, bbox_w, bbox_h,
            text_raw, text_normalized, text_unaccent, confidence, engine
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """,
        records,
    )

    c.execute("""
        INSERT INTO fts_ocr(rowid, text_unaccent, text_raw)
        SELECT ocr_id, text_unaccent, text_raw FROM ocr_results
    """)

    conn.commit()
    print(f"Imported {len(records)} records into SQLite FTS5.")
    return len(records)


def run_smoke_queries(conn):
    """Chạy smoke queries, trả tổng số hits."""
    c = conn.cursor()
    queries = ["VINFAST", "REPORTEURS", "TET", "CẦU GỖ", "THỜI TRANG", "HỢP TÁC"]
    total_hits = 0
    zero_hit_queries = []

    print("\n--- SMOKE TEST FTS QUERIES ---")
    for q in queries:
        _, unaccent_q = normalize_vietnamese(q)

        c.execute(
            """
            SELECT frame_id, ocr_results.text_raw, confidence
            FROM fts_ocr
            JOIN ocr_results ON fts_ocr.rowid = ocr_results.ocr_id
            WHERE fts_ocr MATCH ?
            LIMIT 3
        """,
            (unaccent_q,),
        )

        results = c.fetchall()
        total_hits += len(results)
        print(f"\nQuery: '{q}' (FTS match: '{unaccent_q}') -> {len(results)} hits:")
        if len(results) == 0:
            zero_hit_queries.append(q)
        for frame_id, text_raw, conf in results:
            # Fix P2.1 — guard confidence=None
            conf_str = f"{conf:.4f}" if conf is not None else "n/a"
            print(f"  {frame_id:25s} | conf={conf_str} | {text_raw}")

    return total_hits, zero_hit_queries


if __name__ == "__main__":
    conn = setup_db()

    # Fix P1.4 — assert thật, không PASS vô điều kiện
    total = import_data(conn)
    if total == 0:
        conn.close()
        raise SystemExit("FAIL: 0 OCR records imported (data/ocr/*.json rỗng?)")

    hits, zero_hit_queries = run_smoke_queries(conn)
    conn.close()

    if hits == 0:
        raise SystemExit("FAIL: smoke queries không có hit nào")

    if zero_hit_queries:
        print(f"\nWARNING: Các query sau có 0 hit: {', '.join(zero_hit_queries)}")
        # Raise exception if we want strict gate, but prompt says "hoặc log rõ query nào 0 hit để theo dõi"
        # Since these are key queries, let's keep it as a warning so it doesn't hard-fail if OCR misses one.

    print(f"\n[M5: Smoke Test Gate Handoff] -> PASS — {total} records, {hits} hits")
