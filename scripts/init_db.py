"""Initialize V-MARS SQLite database.

Usage:
    py scripts/init_db.py                        # init empty DB
    py scripts/init_db.py --demo                  # init with demo data
    py scripts/init_db.py --db-path data/test.db  # custom path
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.database.connection import init_database, table_count


def load_manifest_info(manifest_path: str = "data/manifests/sample_manifest.csv") -> dict:
    """Đọc duration/has_audio THẬT từ manifest (fix B2: chống hardcode sai).

    Manifest là nguồn authoritative; trước đây insert_demo_data hardcode
    duration=120.0 cho video_001..005 -> sai cho v002/v003/v004/v005.
    """
    import csv

    info: dict[str, dict] = {}
    p = Path(manifest_path)
    if p.exists():
        with p.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("video_id"):
                    info[row["video_id"]] = row
    return info


def insert_demo_data(conn: sqlite3.Connection) -> None:
    """Insert demo video and frame records for W1 testing."""
    manifest = load_manifest_info()
    # Demo dataset release
    conn.execute(
        "INSERT OR IGNORE INTO dataset_releases (release_id, source, manifest_path, notes) "
        "VALUES (?, ?, ?, ?)",
        ("sample_v001", "sample", "data/manifests/sample_manifest.csv", "W1 demo data"),
    )

    # Demo scope
    demo_video_ids = [f"video_{i:03d}" for i in range(1, 6)]
    conn.execute(
        "INSERT OR IGNORE INTO data_scopes (scope_id, release_id, description, video_ids_json) "
        "VALUES (?, ?, ?, ?)",
        ("all", "sample_v001", "All sample videos", json.dumps(demo_video_ids)),
    )

    # Demo videos — duration/has_audio lấy từ manifest (KHÔNG hardcode, fix B2)
    for i in range(1, 6):
        vid = f"video_{i:03d}"
        row = manifest.get(vid, {})
        duration = float(row["duration"]) if row.get("duration") else 120.0
        has_audio = (row.get("has_audio", "true").lower() == "true") if row else True
        conn.execute(
            "INSERT OR IGNORE INTO videos "
            "(video_id, filename, filepath, duration, fps, width, height, format, has_audio) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                vid,
                f"{vid}.mp4",
                f"data/raw/sample_v001/{vid}.mp4",
                duration,
                29.97,
                1920,
                1080,
                "mp4",
                has_audio,
            ),
        )

    # Demo frames (10 per video)
    for i in range(1, 6):
        vid = f"video_{i:03d}"
        for f_idx in range(10):
            ts = float(f_idx * 12)
            fid = f"{vid}_f{f_idx:04d}"
            conn.execute(
                "INSERT OR IGNORE INTO frames "
                "(frame_id, video_id, frame_index, timestamp, frame_path, thumbnail_path) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    fid,
                    vid,
                    f_idx,
                    ts,
                    f"data/frames/{vid}/frame_{f_idx:04d}_{ts:.0f}s.jpg",
                    f"data/thumbnails/{vid}/thumb_{f_idx:04d}.jpg",
                ),
            )

    conn.commit()
    print(f"  Inserted {len(demo_video_ids)} videos, {len(demo_video_ids) * 10} frames")


def insert_from_metadata(conn: sqlite3.Connection, metadata_dir: str) -> None:
    """Insert video/frame records from M01 pipeline JSON output."""
    meta_path = Path(metadata_dir)
    if not meta_path.exists():
        print(f"  [WARN] Metadata dir not found: {metadata_dir}")
        print("  Use --demo flag for test data instead.")
        return

    loaded_video_ids: list[str] = []
    scope_release_id: str | None = None

    for json_file in sorted(meta_path.glob("*.json")):
        data = json.loads(json_file.read_text(encoding="utf-8-sig"))
        vid = data.get("video_id", json_file.stem)
        release_id = data.get("release_id", "sample_v001")
        scope_release_id = scope_release_id or release_id
        loaded_video_ids.append(vid)
        video_metadata = {
            "release_id": release_id,
            "source_url": data.get("source_url"),
            "license": data.get("license"),
            "has_audio": data.get("has_audio", True),
        }

        conn.execute(
            "INSERT OR IGNORE INTO dataset_releases (release_id, source, manifest_path, notes) "
            "VALUES (?, ?, ?, ?)",
            (
                release_id,
                data.get("source", "sample"),
                data.get("manifest_path", "data/manifests/sample_manifest.csv"),
                "Imported from M01 metadata JSON",
            ),
        )

        conn.execute(
            "INSERT OR IGNORE INTO videos "
            "(video_id, filename, filepath, duration, fps, width, height, has_audio, metadata) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                vid,
                data.get("filename", ""),
                data.get("filepath", ""),
                data.get("duration"),
                data.get("fps"),
                data.get("width"),
                data.get("height"),
                data.get("has_audio", True),
                json.dumps(video_metadata, ensure_ascii=False),
            ),
        )

        for frame_index, frame in enumerate(data.get("frames", [])):
            conn.execute(
                "INSERT OR IGNORE INTO frames "
                "(frame_id, video_id, frame_index, timestamp, frame_path, thumbnail_path, "
                "shot_id, release_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    frame["frame_id"],
                    vid,
                    frame.get("frame_index", frame_index),
                    frame["timestamp"],
                    frame["frame_path"],
                    frame.get("thumbnail_path"),
                    frame.get("shot_id"),
                    release_id,
                ),
            )

        conn.commit()
        print(f"  Loaded: {vid} ({len(data.get('frames', []))} frames)")

    if loaded_video_ids:
        conn.execute(
            "INSERT OR REPLACE INTO data_scopes "
            "(scope_id, release_id, description, video_ids_json) "
            "VALUES (?, ?, ?, ?)",
            (
                "all",
                scope_release_id or "sample_v001",
                "Default all scope",
                json.dumps(loaded_video_ids),
            ),
        )
        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Initialize V-MARS database")
    parser.add_argument("--db-path", default="data/vmars.db", help="SQLite database path")
    parser.add_argument("--metadata-dir", default="data/metadata", help="Metadata JSON directory")
    parser.add_argument("--demo", action="store_true", help="Insert demo data for testing")
    args = parser.parse_args()

    print(f"[init_db] Initializing database: {args.db_path}")
    conn = init_database(args.db_path)

    # Show table count
    tables = ["videos", "frames", "dataset_releases", "data_scopes"]
    for t in tables:
        print(f"  Table '{t}': {table_count(conn, t)} rows")

    if args.demo:
        print("[init_db] Inserting demo data...")
        insert_demo_data(conn)
    else:
        print(f"[init_db] Loading metadata from: {args.metadata_dir}")
        insert_from_metadata(conn, args.metadata_dir)

    # Final counts
    print("[init_db] Final state:")
    for t in tables:
        print(f"  Table '{t}': {table_count(conn, t)} rows")

    conn.close()
    print("[init_db] Done!")


if __name__ == "__main__":
    main()
