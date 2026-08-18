"""Open the official CSVs inside the ZIP and check them against what a human decided.

The validator says the package is well-formed. It cannot say the package still
contains the operator's answers -- that is a different question, and it is the
one that matters, because every silent-rewrite bug found on this project so far
would have passed a format validator.

Three comparisons, all against the bytes actually inside the ZIP:

* every one of the 8100 rows, ``reviewed_FINAL.csv`` vs the ZIP;
* the six explicit decisions in ``approval_ledger.json``, by ``(query_id, rank)``;
* the ten Q&A answers in ``qa_review_log.csv``, answer text AND the frame it was
  typed against.

    py runs/r1_final_rehearsal/zip_spot_check.py
"""

from __future__ import annotations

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
OUT = ROOT / "zip_spot_check.json"


def rows_from_zip() -> dict[str, list[list[str]]]:
    """``{query_id: [[video_id, frame_id, answer_text?], ...]}`` in submitted order.

    The archive uses BTC's own filenames (``submission/query-<N>-<type>.csv``),
    so the query id has to be reconstructed from the name -- which is itself part
    of what this check verifies: a row landing under the wrong filename is the
    same failure as a row carrying the wrong frame.
    """
    out: dict[str, list[list[str]]] = {}
    with zipfile.ZipFile(ZIP) as archive:
        for name in archive.namelist():
            if not name.lower().endswith(".csv"):
                continue
            parts = Path(name).stem.split("-")
            if len(parts) < 2 or parts[0] != "query":
                raise SystemExit(f"unexpected member name in the ZIP: {name}")
            query_id = f"q{parts[1]}"
            text = archive.read(name).decode("utf-8-sig")
            out[query_id] = [
                row for row in csv.reader(io.StringIO(text)) if row and any(c.strip() for c in row)
            ]
    return out


def main() -> int:
    zip_rows = rows_from_zip()

    with (ROOT / "reviewed_FINAL.csv").open(encoding="utf-8", newline="") as handle:
        reviewed = list(csv.DictReader(handle))
    ledger = json.loads((ROOT / "approval_ledger.json").read_text(encoding="utf-8"))
    with (ROOT / "qa_review_log.csv").open(encoding="utf-8", newline="") as handle:
        qa_log = list(csv.DictReader(handle))

    by_query: dict[str, list[dict]] = {}
    for row in reviewed:
        by_query.setdefault(row["query_id"], []).append(row)
    for rows in by_query.values():
        rows.sort(key=lambda r: int(r["rank"]))

    # 1) every row
    row_mismatches = []
    checked = 0
    for query_id, rows in by_query.items():
        submitted = zip_rows.get(query_id)
        if submitted is None:
            row_mismatches.append(f"{query_id}: no CSV in the ZIP")
            continue
        if len(submitted) != len(rows):
            row_mismatches.append(
                f"{query_id}: ZIP has {len(submitted)} rows, reviewed_FINAL has {len(rows)}"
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
                row_mismatches.append(
                    f"{query_id} r{rank}: ZIP answer {got[2]!r} != reviewed "
                    f"{want.get('answer_text')!r}"
                )

    # 2) the six explicit human decisions
    decision_checks = []
    for entry in ledger["entries"]:
        query_id, rank = entry["query_id"], int(entry["rank"])
        submitted = zip_rows.get(query_id, [])
        got = submitted[rank - 1] if len(submitted) >= rank else None
        ok = bool(got) and got[0] == entry["video_id"] and got[1] == str(entry["approved_frame_id"])
        decision_checks.append(
            {
                "query_id": query_id,
                "rank": rank,
                "video_id": entry["video_id"],
                "machine_frame_id": entry["machine_frame_id"],
                "center_suggested_frame_id": entry["center_suggested_frame_id"],
                "approved_frame_id": entry["approved_frame_id"],
                "approval_source": entry["approval_source"],
                "frame_in_zip": got[1] if got else None,
                "match": ok,
            }
        )

    # 3) the ten Q&A answers, and the frame each was typed against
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
                "answer_typed": entry["answer_text"],
                "answer_in_zip": got[2] if got and len(got) > 2 else None,
                "answer_match": answer_ok,
                "ordering_status": entry["status"],
            }
        )

    report = {
        "zip": str(ZIP).replace("\\", "/"),
        "queries_in_zip": len(zip_rows),
        "rows_checked": checked,
        "row_mismatches": row_mismatches,
        "human_decisions_checked": len(decision_checks),
        "human_decision_mismatches": [d for d in decision_checks if not d["match"]],
        "human_decisions": decision_checks,
        "qa_checked": len(qa_checks),
        "qa_mismatches": [q for q in qa_checks if not (q["frame_match"] and q["answer_match"])],
        "qa": qa_checks,
        "verdict": (
            "PASS"
            if not row_mismatches
            and all(d["match"] for d in decision_checks)
            and all(q["frame_match"] and q["answer_match"] for q in qa_checks)
            else "FAIL"
        ),
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {k: v for k, v in report.items() if k not in ("human_decisions", "qa")},
            ensure_ascii=False,
            indent=1,
        )
    )
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
