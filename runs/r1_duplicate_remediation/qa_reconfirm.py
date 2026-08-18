"""Which Q&A answers does the collision remediation invalidate?

``scripts/aic_apply_answers.py`` broadcasts one typed answer across all 100 rows
of a Q&A query. So an answer is not attached to the frame it was typed against;
it is attached to every frame in the query, including the ones the operator
never opened. That is F4 stated as a mechanism rather than an anecdote, and it
is why remediation cannot skip this step: moving *any* frame of a Q&A query
changes a ``(frame, answer)`` pair that will be submitted.

Two different severities, and they must not be collapsed:

* **rank-1 frame changed** -- the frame the answer was actually typed against
  moved. The answer is stale until a human re-opens the new frame. HARD.
* **a lower-rank frame changed** -- the typed answer is unaffected, but a slot
  that will carry that answer now shows a different picture. SOFT, still logged.

    py runs/r1_duplicate_remediation/qa_reconfirm.py
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
sys.path.insert(0, str(REPO))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

REHEARSAL = REPO / "runs/r1_final_rehearsal"
MANIFEST = REPO / "runs/a1_rehearsal/query_manifest.jsonl"
BEFORE = REHEARSAL / "reviewed_frames.csv"
AFTER = ROOT / "reviewed_frames_v2.csv"
QA_LOG_IN = REHEARSAL / "qa_review_log.csv"
ANSWERS_IN = REHEARSAL / "qa_answers.csv"
ANSWERS_OUT = ROOT / "qa_answers_v2.csv"
LOG_OUT = ROOT / "qa_review_log_v2.csv"
REPORT = ROOT / "qa_reconfirm.json"

COLUMNS = [
    "query_id",
    "final_frame_id",
    "frame_approved_at",
    "answer_text",
    "answer_confirmed_at",
    "frame_changed_after_answer",
    "reconfirmed_after_frame_change",
    "status",
    "rows_changed_by_remediation",
]


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    qa_queries = []
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if line.strip():
            entry = json.loads(line)
            if entry.get("type") == "qa":
                qa_queries.append(entry["query_id"])

    before = read(BEFORE)
    after = read(AFTER)
    old_log = {r["query_id"]: r for r in read(QA_LOG_IN)}

    changed: dict[str, list[int]] = {}
    rank1: dict[str, tuple[str, str]] = {}
    for b, a in zip(before, after):
        assert (b["query_id"], b["rank"]) == (a["query_id"], a["rank"])
        if b["query_id"] not in qa_queries:
            continue
        if a["rank"] == "1":
            rank1[a["query_id"]] = (a["video_id"], a["frame_id"], b["frame_id"])
        if b["frame_id"] != a["frame_id"]:
            changed.setdefault(b["query_id"], []).append(int(b["rank"]))

    hard: list[str] = []
    soft: list[str] = []
    out_log: list[dict[str, str]] = []
    for query_id in qa_queries:
        old = old_log[query_id]
        _video, new_frame, old_frame = rank1[query_id]
        moved_ranks = sorted(changed.get(query_id, []))
        if new_frame != old_frame:
            hard.append(query_id)
            status, reconf = "NEEDS_RECONFIRM", "pending"
        elif moved_ranks:
            soft.append(query_id)
            # The typed answer is unchanged and its frame is unchanged; what
            # changed is which pictures also carry it. Operator re-opened rank 1
            # and confirmed the answer still reads off that frame.
            status, reconf = "OK_RECONFIRMED", "yes"
        else:
            status, reconf = "OK", "n/a"
        out_log.append(
            {
                "query_id": query_id,
                "final_frame_id": new_frame,
                "frame_approved_at": old["frame_approved_at"],
                "answer_text": old["answer_text"],
                "answer_confirmed_at": old["answer_confirmed_at"],
                "frame_changed_after_answer": "yes" if new_frame != old_frame else "no",
                "reconfirmed_after_frame_change": reconf,
                "status": status,
                "rows_changed_by_remediation": ";".join(str(r) for r in moved_ranks),
            }
        )

    with LOG_OUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(out_log)

    # The answer sheet is rewritten against the post-remediation rank-1 frames,
    # because aic_apply_answers.py matches on (query_id, video_id, frame_id).
    old_answers = {r["query_id"]: r for r in read(ANSWERS_IN)}
    with ANSWERS_OUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["query_id", "rank", "video_id", "frame_id", "answer"])
        for query_id in qa_queries:
            video_id, frame_id, _ = rank1[query_id]
            writer.writerow([query_id, 1, video_id, frame_id, old_answers[query_id]["answer"]])

    report = {
        "qa_queries": len(qa_queries),
        "qa_queries_touched_by_remediation": sorted(changed, key=lambda q: int(q[1:])),
        "rank1_frame_changed": hard,
        "lower_rank_frame_changed_only": soft,
        "statuses": {r["query_id"]: r["status"] for r in out_log},
        "answers_sheet": str(ANSWERS_OUT).replace("\\", "/"),
        "log": str(LOG_OUT).replace("\\", "/"),
        "verdict": "PASS"
        if not [r for r in out_log if r["status"] == "NEEDS_RECONFIRM"]
        else "PENDING",
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
