"""Check the ZIP against the remediated decisions -- and against zero duplicates.

Same three comparisons the final rehearsal ran, plus the one this tail rehearsal
exists for: the archive itself must contain no repeated ``(video_id, frame_id)``
inside any query. A validator that reports VALID says nothing about that; the
official profile emitted zero warnings on a package with 43 duplicated slots.

    py runs/r1_duplicate_remediation/zip_spot_check_v2.py
"""

from __future__ import annotations

import collections
import csv
import io
import json
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
sys.path.insert(0, str(REPO))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

ZIP = ROOT / "pack" / "submission.zip"
OUT = ROOT / "zip_spot_check_v2.json"


def rows_from_zip() -> dict[str, list[list[str]]]:
    out: dict[str, list[list[str]]] = {}
    with zipfile.ZipFile(ZIP) as archive:
        for name in archive.namelist():
            if not name.lower().endswith(".csv"):
                continue
            parts = Path(name).stem.split("-")
            if len(parts) < 2 or parts[0] != "query":
                raise SystemExit(f"unexpected member name in the ZIP: {name}")
            text = archive.read(name).decode("utf-8-sig")
            out[f"q{parts[1]}"] = [
                row for row in csv.reader(io.StringIO(text)) if row and any(c.strip() for c in row)
            ]
    return out


def main() -> int:
    zip_rows = rows_from_zip()

    with (ROOT / "reviewed_FINAL_v2.csv").open(encoding="utf-8", newline="") as handle:
        reviewed = list(csv.DictReader(handle))
    ledger = json.loads((ROOT / "remediation_ledger.json").read_text(encoding="utf-8"))
    with (ROOT / "qa_review_log_v2.csv").open(encoding="utf-8", newline="") as handle:
        qa_log = list(csv.DictReader(handle))

    by_query: dict[str, list[dict]] = {}
    for row in reviewed:
        by_query.setdefault(row["query_id"], []).append(row)
    for rows in by_query.values():
        rows.sort(key=lambda r: int(r["rank"]))

    row_mismatches: list[str] = []
    checked = 0
    for query_id, rows in by_query.items():
        submitted = zip_rows.get(query_id)
        if submitted is None:
            row_mismatches.append(f"{query_id}: no CSV in the ZIP")
            continue
        if len(submitted) != len(rows):
            row_mismatches.append(
                f"{query_id}: ZIP has {len(submitted)} rows, reviewed has {len(rows)}"
            )
            continue
        for rank, (want, got) in enumerate(zip(rows, submitted), start=1):
            checked += 1
            if got[0] != want["video_id"] or got[1] != want["frame_id"]:
                row_mismatches.append(
                    f"{query_id} r{rank}: ZIP {got[0]}:{got[1]} != reviewed "
                    f"{want['video_id']}:{want['frame_id']}"
                )
            if len(got) > 2 and got[2] != (want.get("answer_text") or ""):
                row_mismatches.append(f"{query_id} r{rank}: ZIP answer differs")

    # the point of this rehearsal
    zip_duplicates: list[str] = []
    for query_id, rows in zip_rows.items():
        counts = collections.Counter((r[0], r[1]) for r in rows)
        for ident, n in counts.items():
            if n > 1:
                zip_duplicates.append(f"{query_id}: {ident[0]}:{ident[1]} x{n}")

    decision_checks = []
    for entry in ledger["entries"]:
        query_id, rank = entry["query_id"], int(entry["rank"])
        submitted = zip_rows.get(query_id, [])
        got = submitted[rank - 1] if len(submitted) >= rank else None
        ok = bool(got) and got[0] == entry["video_id"] and got[1] == str(entry["approved_frame_id"])
        decision_checks.append(
            {
                "collision_group": entry["collision_group"],
                "query_id": query_id,
                "rank": rank,
                "machine_frame_id": entry["machine_frame_id"],
                "center_suggested_frame_id": entry["center_suggested_frame_id"],
                "review_input_frame_id": entry["review_input_frame_id"],
                "approved_frame_id": entry["approved_frame_id"],
                "approval_source": entry["approval_source"],
                "frame_in_zip": got[1] if got else None,
                "match": ok,
            }
        )

    qa_checks = []
    for entry in qa_log:
        query_id = entry["query_id"]
        submitted = zip_rows.get(query_id, [])
        got = submitted[0] if submitted else None
        frame_ok = bool(got) and got[1] == entry["final_frame_id"]
        answer_ok = bool(got) and len(got) > 2 and got[2] == entry["answer_text"]
        qa_checks.append(
            {
                "query_id": query_id,
                "final_frame_id": entry["final_frame_id"],
                "frame_in_zip": got[1] if got else None,
                "frame_match": frame_ok,
                "answer_match": answer_ok,
                "status": entry["status"],
            }
        )

    report = {
        "zip": str(ZIP).replace("\\", "/"),
        "queries_in_zip": len(zip_rows),
        "rows_checked": checked,
        "row_mismatches": row_mismatches,
        "duplicate_slots_inside_zip": len(zip_duplicates),
        "duplicate_detail": zip_duplicates,
        "remediation_decisions_checked": len(decision_checks),
        "remediation_decision_mismatches": [d for d in decision_checks if not d["match"]],
        "remediation_decisions": decision_checks,
        "qa_checked": len(qa_checks),
        "qa_mismatches": [q for q in qa_checks if not (q["frame_match"] and q["answer_match"])],
        "qa": qa_checks,
        "verdict": (
            "PASS"
            if not row_mismatches
            and not zip_duplicates
            and all(d["match"] for d in decision_checks)
            and all(q["frame_match"] and q["answer_match"] for q in qa_checks)
            else "FAIL"
        ),
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {k: v for k, v in report.items() if k not in ("remediation_decisions", "qa")},
            ensure_ascii=False,
            indent=1,
        )
    )
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
