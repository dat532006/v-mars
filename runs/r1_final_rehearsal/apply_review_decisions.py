"""Apply the operator's frame decisions to the centred ranking -- and only those.

The human artifact is ``review_decisions.csv``: one row per slot the operator
touched, with the action they chose and why. Everything they did not touch keeps
the centred frame, which is what "accept the suggestion" means.

Three guards, because this is the step where a wrong answer becomes a submitted
answer:

* every ``final_frame_id`` must be a **mapped keyframe of that video** in the
  submission corpus -- a hand-typed frame that never existed is rejected here,
  not silently packed (mapped-only reviewer rule, rehearsal report B7);
* the decision must name the frame it expected to find in the ranking, and that
  frame must actually be there, so a stale decision sheet cannot be applied to a
  ranking that has moved on;
* ``revert_original`` must match ``center_trace.csv`` -- you can only revert to
  the frame centering actually moved away from.

    py runs/r1_final_rehearsal/apply_review_decisions.py
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
sys.path.insert(0, str(REPO))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

CORPUS = REPO / "data" / "aic_corpus_so400m_reshot"
RANKED_COLUMNS = ["query_id", "rank", "video_id", "frame_id", "answer_text"]
ACTIONS = {"accept_centered", "revert_original", "manual_mapped"}


def mapped_frames() -> set[tuple[str, int]]:
    frames: set[tuple[str, int]] = set()
    with (CORPUS / "rows.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                row = json.loads(line)
                frames.add((row["video_id"], int(row["frame_idx"])))
    return frames


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ranked", default=str(ROOT / "fused_centered.csv"))
    parser.add_argument("--decisions", default=str(ROOT / "review_decisions.csv"))
    parser.add_argument("--trace", default=str(ROOT / "center_trace.csv"))
    parser.add_argument("--out", default=str(ROOT / "reviewed_frames.csv"))
    parser.add_argument("--ledger", default=str(ROOT / "approval_ledger.json"))
    args = parser.parse_args()

    with Path(args.ranked).open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    with Path(args.decisions).open(encoding="utf-8", newline="") as handle:
        decisions = [r for r in csv.DictReader(handle) if r.get("query_id", "").strip()]
    with Path(args.trace).open(encoding="utf-8", newline="") as handle:
        trace = {(r["query_id"], int(r["rank"])): r for r in csv.DictReader(handle)}

    index = {(r["query_id"], int(r["rank"])): r for r in rows}
    frames = mapped_frames()
    errors: list[str] = []
    applied: list[dict] = []

    for decision in decisions:
        key = (decision["query_id"], int(decision["rank"]))
        action = decision["action"].strip()
        row = index.get(key)
        if row is None:
            errors.append(f"{key}: no such slot in the ranking")
            continue
        if action not in ACTIONS:
            errors.append(f"{key}: unknown action {action!r}")
            continue
        if row["video_id"] != decision["video_id"]:
            errors.append(
                f"{key}: decision names video {decision['video_id']}, ranking has "
                f"{row['video_id']} -- stale decision sheet"
            )
            continue
        if row["frame_id"] != decision["review_input_frame_id"]:
            errors.append(
                f"{key}: decision expected machine frame {decision['review_input_frame_id']}, "
                f"ranking has {row['frame_id']} -- stale decision sheet"
            )
            continue

        moved = trace.get(key)
        if action == "accept_centered":
            final = row["frame_id"]
            if moved is None:
                errors.append(f"{key}: accept_centered but this row was never centred")
                continue
        elif action == "revert_original":
            if moved is None:
                errors.append(f"{key}: revert_original but this row was never centred")
                continue
            final = moved["original_frame_id"]
        else:
            final = decision["final_frame_id"].strip()
            if not final:
                errors.append(f"{key}: manual_mapped needs final_frame_id")
                continue

        if (row["video_id"], int(final)) not in frames:
            errors.append(
                f"{key}: {row['video_id']}:{final} is not a mapped keyframe of the "
                f"submission corpus -- refused (mapped-only review)"
            )
            continue

        before = row["frame_id"]
        row["frame_id"] = str(final)
        applied.append(
            {
                "query_id": key[0],
                "rank": key[1],
                "video_id": row["video_id"],
                "machine_frame_id": moved["original_frame_id"] if moved else before,
                "center_suggested_frame_id": moved["centered_frame_id"] if moved else None,
                "approved_frame_id": int(final),
                "approval_source": action,
                "changed_from_review_input": before != str(final),
                "reason": decision.get("reason", ""),
            }
        )

    if errors:
        for message in errors:
            print(f"REJECTED  {message}")
        print(f"\n{len(errors)} decision(s) rejected -- nothing written.")
        return 1

    out = Path(args.out)
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=RANKED_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in RANKED_COLUMNS})

    ledger = {
        "review_input": str(Path(args.ranked)).replace("\\", "/"),
        "decisions_sheet": str(Path(args.decisions)).replace("\\", "/"),
        "rows_in_ranking": len(rows),
        "decisions_applied": len(applied),
        "rows_changed_vs_review_input": sum(1 for a in applied if a["changed_from_review_input"]),
        "by_source": {
            action: sum(1 for a in applied if a["approval_source"] == action)
            for action in sorted(ACTIONS)
        },
        "entries": applied,
    }
    Path(args.ledger).write_text(
        json.dumps(ledger, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )

    print(json.dumps({k: v for k, v in ledger.items() if k != "entries"}, indent=1))
    print(f"-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
