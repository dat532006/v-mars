"""V-MARS Submission Validator — check file format before upload.

Two independent formats, two independent validators:

- ``generic_csv``    interactive-round single-answer format (one row per
                      query_id: video_id, frame_id, timestamp, confidence,
                      method). A duplicate query_id here is a real bug
                      (double submission) and stays an error.
- ``aic_ranked_csv``  AIC 2026 preliminary-round batch format (up to 100
                      ranked rows per query_id: rank, video_id, frame_id,
                      answer_text — see backend/aic/submission.py). Repeated
                      query_id across rows is the *entire point* of this
                      format, not a bug — validation here checks rank
                      contiguity and the 100-slot ceiling instead.

Usage:
    py scripts/validate_submission.py submissions/sub_001.csv
    py scripts/validate_submission.py submissions/sub_001.csv --format generic_csv
    py scripts/validate_submission.py submissions/sub_001.csv --format aic_ranked_csv
    py scripts/validate_submission.py submissions/sub_001.csv --db-path data/vmars.db
"""

from __future__ import annotations

import argparse
import csv
import json
import sqlite3
import sys
from pathlib import Path
from typing import Any

REQUIRED_COLUMNS_CSV = {"query_id", "frame_id", "video_id"}
OPTIONAL_COLUMNS_CSV = {"timestamp", "confidence", "answer_text"}


def validate_csv(filepath: str, db_path: str | None = None) -> dict[str, Any]:
    """Validate a generic CSV submission file."""
    errors: list[dict] = []
    warnings: list[str] = []
    path = Path(filepath)

    if not path.exists():
        return {
            "valid": False,
            "errors": [{"row": 0, "field": "", "message": f"File not found: {filepath}"}],
            "warnings": [],
        }

    # Read CSV
    try:
        with path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                return {
                    "valid": False,
                    "errors": [{"row": 0, "field": "", "message": "Empty CSV file"}],
                    "warnings": [],
                }

            headers = set(reader.fieldnames)
            missing = REQUIRED_COLUMNS_CSV - headers
            if missing:
                errors.append(
                    {
                        "row": 0,
                        "field": ",".join(missing),
                        "message": f"Missing required columns: {missing}",
                    }
                )
                return {"valid": False, "errors": errors, "warnings": warnings}

            extra = headers - REQUIRED_COLUMNS_CSV - OPTIONAL_COLUMNS_CSV
            if extra:
                warnings.append(f"Extra columns will be ignored: {extra}")

            rows = list(reader)
    except Exception as e:
        return {
            "valid": False,
            "errors": [{"row": 0, "field": "", "message": f"CSV parse error: {e}"}],
            "warnings": [],
        }

    if not rows:
        errors.append({"row": 0, "field": "", "message": "CSV has no data rows"})
        return {"valid": False, "errors": errors, "warnings": warnings}

    # Check for duplicates
    query_ids = [r.get("query_id", "") for r in rows]
    seen = set()
    for i, qid in enumerate(query_ids):
        if qid in seen:
            errors.append(
                {"row": i + 2, "field": "query_id", "message": f"Duplicate query_id: {qid}"}
            )
        seen.add(qid)

    # Check empty fields
    for i, row in enumerate(rows):
        for col in REQUIRED_COLUMNS_CSV:
            if not row.get(col, "").strip():
                errors.append(
                    {"row": i + 2, "field": col, "message": f"Empty required field: {col}"}
                )

    # Validate frame_ids against DB if available
    if db_path and Path(db_path).exists():
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.execute("SELECT frame_id FROM frames")
            valid_frames = {r[0] for r in cursor.fetchall()}
            conn.close()
            for i, row in enumerate(rows):
                fid = row.get("frame_id", "").strip()
                if fid and fid not in valid_frames:
                    errors.append(
                        {"row": i + 2, "field": "frame_id", "message": f"Unknown frame_id: {fid}"}
                    )
        except Exception:
            warnings.append("Could not validate frame_ids against database")

    return {
        "valid": len(errors) == 0,
        "total_rows": len(rows),
        "errors": errors,
        "warnings": warnings,
    }


AIC_RANKED_CSV_REQUIRED_COLUMNS = {"query_id", "rank", "video_id", "frame_id"}
AIC_RANKED_CSV_MAX_SLOTS = 100


def validate_aic_ranked_csv(filepath: str) -> dict[str, Any]:
    """Validate an aic_ranked_csv submission (AIC 2026 preliminary round).

    Unlike ``validate_csv``, a repeated ``query_id`` is expected — every
    query may have up to 100 ranked rows. What must hold instead:

    - ``rank`` values for a query are exactly ``1..N`` with no gaps/dupes
      (rank order is what the R@k tiering reads back).
    - at most ``AIC_RANKED_CSV_MAX_SLOTS`` (100) rows per query.
    - ``frame_id`` parses as an int, or a comma-separated list of ints for
      TRAKE (``rules 2.1.3``: one frame per event moment).
    - ``video_id`` is non-empty.
    """
    path = Path(filepath)
    errors: list[dict] = []
    warnings: list[str] = []

    if not path.exists():
        return {
            "valid": False,
            "errors": [{"row": 0, "field": "", "message": f"File not found: {filepath}"}],
            "warnings": [],
        }

    try:
        with path.open(encoding="utf-8") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames is None:
                return {
                    "valid": False,
                    "errors": [{"row": 0, "field": "", "message": "Empty CSV file"}],
                    "warnings": [],
                }
            headers = set(reader.fieldnames)
            missing = AIC_RANKED_CSV_REQUIRED_COLUMNS - headers
            if missing:
                return {
                    "valid": False,
                    "errors": [
                        {
                            "row": 0,
                            "field": ",".join(missing),
                            "message": f"Missing required columns: {missing}",
                        }
                    ],
                    "warnings": [],
                }
            rows = list(reader)
    except Exception as e:
        return {
            "valid": False,
            "errors": [{"row": 0, "field": "", "message": f"CSV parse error: {e}"}],
            "warnings": [],
        }

    if not rows:
        return {
            "valid": False,
            "errors": [{"row": 0, "field": "", "message": "CSV has no data rows"}],
            "warnings": [],
        }

    by_query: dict[str, list[tuple[int, dict]]] = {}
    for i, row in enumerate(rows):
        qid = row.get("query_id", "").strip()
        if not qid:
            errors.append({"row": i + 2, "field": "query_id", "message": "Empty query_id"})
            continue
        if not row.get("video_id", "").strip():
            errors.append({"row": i + 2, "field": "video_id", "message": "Empty video_id"})
        try:
            rank = int(row.get("rank", ""))
        except (TypeError, ValueError):
            errors.append(
                {"row": i + 2, "field": "rank", "message": f"rank not an int: {row.get('rank')!r}"}
            )
            continue
        frame_id_raw = row.get("frame_id", "").strip()
        if frame_id_raw:
            for part in frame_id_raw.split(","):
                try:
                    int(part)
                except ValueError:
                    errors.append(
                        {
                            "row": i + 2,
                            "field": "frame_id",
                            "message": f"frame_id segment not an int: {part!r}",
                        }
                    )
                    break
        else:
            errors.append({"row": i + 2, "field": "frame_id", "message": "Empty frame_id"})
        by_query.setdefault(qid, []).append((i + 2, row))

    for qid, entries in by_query.items():
        if len(entries) > AIC_RANKED_CSV_MAX_SLOTS:
            errors.append(
                {
                    "row": entries[0][0],
                    "field": "query_id",
                    "message": f"{qid}: {len(entries)} rows exceeds the "
                    f"{AIC_RANKED_CSV_MAX_SLOTS}-slot ceiling",
                }
            )
        ranks_seen: set[int] = set()
        for row_no, row in entries:
            try:
                rank = int(row["rank"])
            except (KeyError, ValueError):
                continue
            if rank in ranks_seen:
                errors.append(
                    {"row": row_no, "field": "rank", "message": f"{qid}: duplicate rank {rank}"}
                )
            ranks_seen.add(rank)
        expected = set(range(1, len(entries) + 1))
        if ranks_seen and ranks_seen != expected and len(entries) <= AIC_RANKED_CSV_MAX_SLOTS:
            warnings.append(f"{qid}: ranks {sorted(ranks_seen)} are not contiguous 1..N")

    return {
        "valid": len(errors) == 0,
        "total_rows": len(rows),
        "total_queries": len(by_query),
        "errors": errors,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="V-MARS Submission Validator")
    parser.add_argument("file", help="Submission file path")
    parser.add_argument(
        "--format",
        default="generic_csv",
        choices=["generic_csv", "aic_ranked_csv"],
        help="Submission format",
    )
    parser.add_argument(
        "--db-path", default="data/vmars.db", help="Database for frame_id validation"
    )
    args = parser.parse_args()

    print(f"[validate] Checking: {args.file} (format: {args.format})")
    result: dict[str, Any]
    if args.format == "aic_ranked_csv":
        result = validate_aic_ranked_csv(args.file)
    else:
        result = validate_csv(args.file, db_path=args.db_path)

    if result["valid"]:
        print(f"[validate] OK VALID -- {result.get('total_rows', 0)} rows")
    else:
        print(f"[validate] INVALID -- {len(result['errors'])} errors")
        for err in result["errors"][:10]:
            print(f"  Row {err['row']}: [{err['field']}] {err['message']}")

    if result["warnings"]:
        for w in result["warnings"]:
            print(f"  WARN: {w}")

    # Export result
    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(0 if result["valid"] else 1)


if __name__ == "__main__":
    main()
