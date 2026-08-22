"""Rehearse the Q&A rule: the frame is settled first, the answer is typed after.

Nothing in the software enforces this today -- ``answer_text`` is a column next
to ``frame_id``, not a value bound to it (rehearsal report B4). So the rule is a
process rule, and a process rule needs an artifact that shows it was followed.

This drives the two steps in order and timestamps each one:

1. read the frame decisions out of ``reviewed_frames.csv`` and hash that file --
   that hash IS the "frames are settled" claim;
2. write the answer sheet against those exact frames, then re-hash
   ``reviewed_frames.csv``. Same hash after as before means no frame moved while
   the answers were being typed.

``scripts/aic_apply_answers.py`` matches a typed answer on the exact triple
``(query_id, video_id, frame_id)``. That is what makes the ordering checkable
rather than merely asserted: an answer written against a frame that later moves
stops matching, and the row silently falls back to the most common answer of
that query instead of failing loudly. The drill in ``--drill`` mode shows that.

    py runs/r1_final_rehearsal/qa_ordering_rehearsal.py
    py runs/r1_final_rehearsal/qa_ordering_rehearsal.py --drill
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
sys.path.insert(0, str(REPO))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

REVIEWED = ROOT / "reviewed_frames.csv"
MANIFEST = REPO / "runs/a1_rehearsal/query_manifest.jsonl"
ANSWERS = ROOT / "qa_answers.csv"
LOG = ROOT / "qa_review_log.csv"

# Rehearsal placeholders. There are no BTC keyframe images or videos in this
# checkout, so nobody on this machine can read the real answer off the frame.
# The gate under test is the ORDERING, not answer correctness -- these strings
# stand in for what an operator would type while watching the final frame.
PLACEHOLDER = {
    "q13": "Hà Nội",
    "q15": "13",
    "q17": "Hà Nội",
    "q23": "15",
    "q24": "Hà Nội",
    "q40": "17",
    "q60": "Hà Nội",
    "q67": "19",
    "q78": "Hà Nội",
    "q81": "21",
}

LOG_COLUMNS = [
    "query_id",
    "final_frame_id",
    "frame_approved_at",
    "answer_text",
    "answer_confirmed_at",
    "frame_changed_after_answer",
    "reconfirmed_after_frame_change",
    "status",
]


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def qa_queries() -> list[str]:
    out = []
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        if line.strip():
            entry = json.loads(line)
            if entry.get("type") == "qa":
                out.append(entry["query_id"])
    return out


def rank1(path: Path) -> dict[str, tuple[str, str]]:
    picks: dict[str, tuple[str, str]] = {}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["rank"] == "1":
                picks[row["query_id"]] = (row["video_id"], row["frame_id"])
    return picks


def drill() -> int:
    """Show what happens when a frame moves AFTER its answer was typed."""
    work = ROOT / "_qa_reconfirm_drill"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir()
    ranked = work / "ranked.csv"
    shutil.copy(REVIEWED, ranked)

    picks = rank1(ranked)
    query = "q60"
    video_id, frame_id = picks[query]

    # The whole sheet, so --require-complete is satisfied and the only thing
    # under test is what happens to the one answer whose frame moved.
    sheet = work / "answers.csv"
    shutil.copy(ANSWERS, sheet)
    typed_at = now()

    # The operator changes their mind about the frame after typing the answer.
    rows = list(csv.DictReader(ranked.open(encoding="utf-8", newline="")))
    moved_to = None
    for row in rows:
        if row["query_id"] == query and row["rank"] == "2":
            moved_to = row["frame_id"]
    for row in rows:
        if row["query_id"] == query and row["rank"] == "1":
            row["frame_id"] = moved_to
    with ranked.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["query_id", "rank", "video_id", "frame_id", "answer_text"]
        )
        writer.writeheader()
        writer.writerows(rows)
    changed_at = now()

    applied = work / "applied.csv"
    result = subprocess.run(
        [
            str(REPO / ".venv/Scripts/python.exe"),
            "scripts/aic_apply_answers.py",
            str(ranked),
            str(sheet),
            "--query-manifest",
            str(MANIFEST),
            "-o",
            str(applied),
        ],
        cwd=REPO,
        capture_output=True,
        text=True,
    )

    packed = ""
    if applied.exists():
        with applied.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                if row["query_id"] == query and row["rank"] == "1":
                    packed = row["answer_text"]
                    break

    report = {
        "query": query,
        "frame_when_answer_typed": frame_id,
        "answer_typed_at": typed_at,
        "answer_typed": PLACEHOLDER[query],
        "frame_changed_to": moved_to,
        "frame_changed_at": changed_at,
        "apply_answers_exit": result.returncode,
        "apply_answers_stdout_tail": result.stdout.strip().splitlines()[-4:],
        "answer_packed_against_the_new_frame": packed,
        "observed": (
            "the typed answer no longer matches (query_id, video_id, frame_id). "
            "aic_apply_answers.py does not fail: the exact-match arm misses and the "
            "row falls back to the most common answer typed for that query, so the "
            "same string is packed against a frame nobody looked at while typing it"
        ),
        "process_consequence": (
            "nothing in the tooling raises -- the ordering violation is only visible "
            "if the operator logs it. status NEEDS_RECONFIRM; operator re-opens the "
            "final frame and re-types"
        ),
    }
    (work / "drill_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=1))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--drill", action="store_true", help="run the reconfirm drill instead")
    args = parser.parse_args()
    if args.drill:
        return drill()

    # Step 1 -- frames are settled.
    frames_sha_before = sha256(REVIEWED)
    frame_approved_at = now()
    picks = rank1(REVIEWED)
    queries = qa_queries()

    missing = [q for q in queries if q not in PLACEHOLDER]
    if missing:
        raise SystemExit(f"no rehearsal answer prepared for: {missing}")

    # Step 2 -- answers typed against those exact frames, afterwards.
    with ANSWERS.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["query_id", "rank", "video_id", "frame_id", "answer"])
        for query in queries:
            video_id, frame_id = picks[query]
            writer.writerow([query, 1, video_id, frame_id, PLACEHOLDER[query]])
    answer_confirmed_at = now()

    frames_sha_after = sha256(REVIEWED)
    unchanged = frames_sha_before == frames_sha_after

    with LOG.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=LOG_COLUMNS)
        writer.writeheader()
        for query in queries:
            _, frame_id = picks[query]
            writer.writerow(
                {
                    "query_id": query,
                    "final_frame_id": frame_id,
                    "frame_approved_at": frame_approved_at,
                    "answer_text": PLACEHOLDER[query],
                    "answer_confirmed_at": answer_confirmed_at,
                    "frame_changed_after_answer": "no" if unchanged else "yes",
                    "reconfirmed_after_frame_change": "n/a",
                    "status": "OK" if unchanged else "NEEDS_RECONFIRM",
                }
            )

    print(
        json.dumps(
            {
                "qa_queries": len(queries),
                "frame_approved_at": frame_approved_at,
                "answer_confirmed_at": answer_confirmed_at,
                "reviewed_frames_sha256_before_answers": frames_sha_before,
                "reviewed_frames_sha256_after_answers": frames_sha_after,
                "frames_unchanged_while_answering": unchanged,
                "ordering_ok": f"{len(queries)}/{len(queries)}" if unchanged else "VIOLATED",
                "answers_sheet": str(ANSWERS).replace("\\", "/"),
                "log": str(LOG).replace("\\", "/"),
            },
            indent=1,
        )
    )
    return 0 if unchanged else 1


if __name__ == "__main__":
    raise SystemExit(main())
