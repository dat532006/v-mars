"""V-MARS Submission Validator — check file format before upload.

Usage:
    py scripts/validate_submission.py submissions/sub_001.csv
    py scripts/validate_submission.py submissions/sub_001.csv --format generic_csv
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


def main() -> None:
    parser = argparse.ArgumentParser(description="V-MARS Submission Validator")
    parser.add_argument("file", help="Submission file path")
    parser.add_argument(
        "--format", default="generic_csv", choices=["generic_csv"], help="Submission format"
    )
    parser.add_argument(
        "--db-path", default="data/vmars.db", help="Database for frame_id validation"
    )
    args = parser.parse_args()

    print(f"[validate] Checking: {args.file} (format: {args.format})")
    result: dict[str, Any] = validate_csv(args.file, db_path=args.db_path)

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
