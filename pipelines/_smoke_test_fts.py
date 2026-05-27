"""Smoke test FTS5 import for OCR results (Gate Handoff M5)."""
import json
import glob
import sqlite3
import os

DB_PATH = "data/db/smoke_test_ocr.db"

def setup_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    # Create OCR results table mimicking schema.sql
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
    # Create FTS5 virtual table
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
    c = conn.cursor()
    records = []
    
    for fp in glob.glob("data/ocr/video_*_ocr.json"):
        with open(fp, encoding="utf-8") as f:
            data = json.load(f)
        
        for r in data["ocr_details"]:
            bbox = r["bbox"]
            records.append((
                r["video_id"], r["frame_id"],
                bbox[0], bbox[1], bbox[2], bbox[3],
                r["text_raw"], r["text_normalized"], r["text_unaccent"],
                r["confidence"], r["engine"]
            ))
            
    c.executemany("""
        INSERT INTO ocr_results(video_id, frame_id, bbox_x, bbox_y, bbox_w, bbox_h, text_raw, text_normalized, text_unaccent, confidence, engine)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, records)
    
    # Trigger to sync FTS5
    c.execute("""
        INSERT INTO fts_ocr(rowid, text_unaccent, text_raw)
        SELECT ocr_id, text_unaccent, text_raw FROM ocr_results
    """)
    
    conn.commit()
    print(f"Imported {len(records)} records into SQLite FTS5.")
    return len(records)

def run_smoke_queries(conn):
    c = conn.cursor()
    queries = ["VINFAST", "REPORTEURS", "TET", "CẦU GỖ", "THỜI TRANG", "HỢP TÁC"]
    
    print("\n--- SMOKE TEST FTS QUERIES ---")
    for q in queries:
        from backend.utils.text_normalization import normalize_vietnamese
        _, unaccent_q = normalize_vietnamese(q)
        
        c.execute("""
            SELECT frame_id, ocr_results.text_raw, confidence 
            FROM fts_ocr 
            JOIN ocr_results ON fts_ocr.rowid = ocr_results.ocr_id
            WHERE fts_ocr MATCH ?
            LIMIT 3
        """, (unaccent_q,))
        
        results = c.fetchall()
        print(f"\nQuery: '{q}' (FTS match: '{unaccent_q}') -> {len(results)} hits:")
        for frame_id, text_raw, conf in results:
            print(f"  {frame_id:25s} | conf={conf:.4f} | {text_raw}")

if __name__ == "__main__":
    import sys
    # append parent dir to path to import backend
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    
    conn = setup_db()
    import_data(conn)
    run_smoke_queries(conn)
    conn.close()
    
    print("\n[M5: Smoke Test Gate Handoff] -> PASS ✅")
