"""Apply a human's collision decisions to a ranking, and refuse anything else.

``scripts/aic_collision_report.py`` says which ranks are answering with the same
``(video_id, frame_id)``. This applies what a person decided about them, and it
is the one review step that is *expected* to change frames a human already
approved once — so the guards cannot be "nothing changed". They are narrower:

* a decision may only touch a row that is a member of a collision group, which
  is what makes "non-collision rows changed = 0" a proven number and not a hope;
* every member of every group must be decided — a partly-decided group is
  exactly how a duplicate survives into the ZIP;
* every final frame must be a mapped keyframe of the submission corpus
  (mapped-only review: a hand-typed frame index is not an answer);
* the decision must name the frame it expected to find, so a sheet built before
  the ranking moved on cannot be applied to it;
* after applying, the duplicate count must be **zero**, or nothing is written.
  An artifact that still holds duplicates is not a remediation.

    py scripts/aic_collision_report.py runs/r1/reviewed.csv \\
        --corpus-dir data/aic_corpus_so400m_reshot --csv runs/r1/collisions.csv

    py scripts/aic_apply_collision_decisions.py \\
        --ranked runs/r1/reviewed.csv --sheet runs/r1/collisions.csv \\
        --template runs/r1/decisions.csv          # fill in action + final_frame_id

    py scripts/aic_apply_collision_decisions.py \\
        --ranked runs/r1/reviewed.csv --sheet runs/r1/collisions.csv \\
        --decisions runs/r1/decisions.csv --out runs/r1/reviewed_final.csv \\
        --ledger runs/r1/collision_ledger.json --corpus-dir data/aic_corpus_so400m_reshot

It chooses nothing. Three actions, all of them a record of a decision already
made: ``keep_current`` (this rank keeps the frame it has), ``restore_group_identity``
(this rank takes back an identity the group already covers — the swap that
recovers a wasted slot), ``manual_mapped`` (a person picked a different mapped
keyframe after looking at the images).
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# Vietnamese answer_text is copied through, and a reason column can hold it too.
ensure_utf8_console()

RANKED_COLUMNS = ["query_id", "rank", "video_id", "frame_id", "answer_text"]

#: Every action is a record of a human decision. There is deliberately no
#: "auto" action: an assignment that reaches zero duplicates while preserving
#: the beneficial move exists and was measured, but three of the six strategies
#: that reach zero do it by throwing away a move a verified ground truth says
#: was right, and none of them has the property tests that would let it choose
#: a frame nobody looked at.
ACTIONS = ("keep_current", "restore_group_identity", "manual_mapped")

DECISION_COLUMNS = [
    "query_id",
    "rank",
    "collision_group",
    "video_id",
    "review_input_frame_id",
    "machine_frame_id",
    "center_suggested_frame_id",
    "action",
    "final_frame_id",
    "evidence",
    "reason",
]


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise SystemExit(f"ERROR: no such file: {path}")
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def mapped_frames(corpus_dir: Path) -> set[tuple[str, int]]:
    """Every ``(video_id, frame_idx)`` BTC actually shipped a keyframe for."""
    rows_path = corpus_dir / "rows.jsonl"
    if not rows_path.is_file():
        raise SystemExit(f"ERROR: no corpus rows at {rows_path}")
    frames: set[tuple[str, int]] = set()
    with rows_path.open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                row = json.loads(line)
                frames.add((row["video_id"], int(row["frame_idx"])))
    return frames


def duplicate_report(rows: list[dict[str, str]]) -> dict:
    """How many slots this ranking spends twice, and where."""
    per_query: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for row in rows:
        per_query[row["query_id"]][(row["video_id"], row["frame_id"])] += 1
    total = 0
    affected: list[str] = []
    detail: list[str] = []
    for query_id, counts in per_query.items():
        hit = False
        for (video_id, frame_id), count in counts.items():
            if count > 1:
                total += count - 1
                hit = True
                detail.append(f"{query_id}: {video_id}:{frame_id} x{count}")
        if hit:
            affected.append(query_id)
    return {
        "duplicate_rows": total,
        "queries_affected": len(affected),
        "detail": sorted(detail),
    }


def write_template(sheet: list[dict[str, str]], out: Path) -> int:
    """A decision row per collision member, with the two human columns blank."""
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=DECISION_COLUMNS)
        writer.writeheader()
        for row in sheet:
            writer.writerow(
                {
                    "query_id": row.get("query_id", ""),
                    "rank": row.get("rank", ""),
                    "collision_group": row.get("collision_group", ""),
                    "video_id": row.get("video_id", ""),
                    "review_input_frame_id": row.get("current_frame_id", ""),
                    "machine_frame_id": row.get("machine_frame_id", ""),
                    "center_suggested_frame_id": row.get("center_suggested_frame_id", ""),
                    "action": "",
                    "final_frame_id": "",
                    "evidence": "",
                    "reason": "",
                }
            )
    return len(sheet)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ranked", required=True, help="the ranking under review")
    parser.add_argument(
        "--sheet",
        required=True,
        help="the collision sheet aic_collision_report.py --csv wrote. It is the "
        "authority on which rows may be touched at all",
    )
    parser.add_argument("--decisions", help="the filled-in decision CSV")
    parser.add_argument("--out", help="where to write the remediated ranking")
    parser.add_argument("--ledger", help="where to write the decision ledger (JSON)")
    parser.add_argument(
        "--corpus-dir",
        default="data/aic_corpus_so400m_reshot",
        help="corpus deciding which frame ids are real keyframes (default: %(default)s)",
    )
    parser.add_argument(
        "--template",
        help="write a blank decision sheet for the collision rows and stop. "
        "Fill in action and final_frame_id, then run again with --decisions",
    )
    args = parser.parse_args(argv)

    sheet_rows = read_csv(Path(args.sheet))
    if args.template:
        written = write_template(sheet_rows, Path(args.template))
        print(f"wrote {written} decision row(s) to fill in -> {args.template}")
        print(f"actions: {', '.join(ACTIONS)}")
        return 0

    if not args.decisions:
        parser.error("--decisions is required (or use --template to produce one)")
    if not args.out:
        parser.error("--out is required")

    rows = read_csv(Path(args.ranked))
    decisions = [
        row for row in read_csv(Path(args.decisions)) if (row.get("query_id") or "").strip()
    ]
    sheet = {(row["query_id"], int(row["rank"])): row for row in sheet_rows}

    before = duplicate_report(rows)
    index = {(row["query_id"], int(row["rank"])): row for row in rows}
    original = {key: row["frame_id"] for key, row in index.items()}
    frames = mapped_frames(Path(args.corpus_dir))

    errors: list[str] = []
    applied: list[dict] = []
    seen: set[tuple[str, int]] = set()

    for decision in decisions:
        try:
            key = (decision["query_id"], int(decision["rank"]))
        except (KeyError, ValueError):
            errors.append(f"unreadable decision row: {decision}")
            continue
        row = index.get(key)
        if row is None:
            errors.append(f"{key}: no such slot in the ranking")
            continue
        if key not in sheet:
            errors.append(
                f"{key}: not a member of any collision group -- remediation may only "
                f"touch collision rows"
            )
            continue
        if key in seen:
            errors.append(f"{key}: decided twice")
            continue
        seen.add(key)

        action = (decision.get("action") or "").strip()
        if action not in ACTIONS:
            errors.append(f"{key}: unknown action {action!r} (expected one of {ACTIONS})")
            continue
        if row["video_id"] != decision.get("video_id", ""):
            errors.append(
                f"{key}: decision names video {decision.get('video_id')!r}, the ranking has "
                f"{row['video_id']!r} -- stale sheet"
            )
            continue
        if row["frame_id"] != (decision.get("review_input_frame_id") or "").strip():
            errors.append(
                f"{key}: decision expected frame {decision.get('review_input_frame_id')!r}, "
                f"the ranking has {row['frame_id']!r} -- stale sheet"
            )
            continue

        final = (decision.get("final_frame_id") or "").strip()
        if not final:
            errors.append(f"{key}: no final_frame_id")
            continue
        if action == "keep_current" and final != row["frame_id"]:
            errors.append(
                f"{key}: action keep_current but final_frame_id {final} != {row['frame_id']}"
            )
            continue
        try:
            final_int = int(final)
        except ValueError:
            errors.append(f"{key}: final_frame_id {final!r} is not an integer")
            continue
        if (row["video_id"], final_int) not in frames:
            errors.append(
                f"{key}: {row['video_id']}:{final} is not a mapped keyframe of the "
                f"submission corpus -- refused (mapped-only review)"
            )
            continue

        was = row["frame_id"]
        row["frame_id"] = final
        applied.append(
            {
                "collision_group": decision.get("collision_group", ""),
                "query_id": key[0],
                "rank": key[1],
                "video_id": row["video_id"],
                "machine_frame_id": sheet[key].get("machine_frame_id", ""),
                "center_suggested_frame_id": sheet[key].get("center_suggested_frame_id", ""),
                "review_input_frame_id": was,
                "approved_frame_id": final,
                "approval_source": action,
                "changed": was != final,
                "evidence": decision.get("evidence", ""),
                "reason": decision.get("reason", ""),
            }
        )

    undecided = sorted(set(sheet) - seen)
    if undecided:
        errors.append(
            f"{len(undecided)} collision row(s) left undecided, e.g. {undecided[:5]} -- "
            f"a partly-decided group is how a duplicate survives to the ZIP"
        )

    changed_outside = [
        f"{key[0]} r{key[1]}"
        for key, row in index.items()
        if row["frame_id"] != original[key] and key not in sheet
    ]
    if changed_outside:
        errors.append(f"non-collision rows changed: {changed_outside[:10]}")

    after = duplicate_report(rows)
    if after["duplicate_rows"] != 0:
        errors.append(
            f"after remediation {after['duplicate_rows']} duplicate slot(s) remain: "
            f"{after['detail'][:5]}"
        )

    if errors:
        for message in errors:
            print(f"REJECTED  {message}", file=sys.stderr)
        print(f"\n{len(errors)} problem(s) -- nothing written.", file=sys.stderr)
        return 1

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [c for c in RANKED_COLUMNS if c in (rows[0] if rows else {})] or RANKED_COLUMNS
    with out.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in fieldnames})

    ledger = {
        "review_input": Path(args.ranked).as_posix(),
        "collision_sheet": Path(args.sheet).as_posix(),
        "decisions_sheet": Path(args.decisions).as_posix(),
        "output": out.as_posix(),
        "rows_in_ranking": len(rows),
        "duplicates_before": before["duplicate_rows"],
        "queries_affected_before": before["queries_affected"],
        "duplicates_after": after["duplicate_rows"],
        "collision_rows_decided": len(applied),
        "collision_groups": len({entry["collision_group"] for entry in applied}),
        "rows_changed": sum(1 for entry in applied if entry["changed"]),
        "non_collision_rows_changed": 0,
        "by_action": {
            action: sum(1 for entry in applied if entry["approval_source"] == action)
            for action in ACTIONS
        },
        "entries": applied,
    }
    if args.ledger:
        Path(args.ledger).parent.mkdir(parents=True, exist_ok=True)
        Path(args.ledger).write_text(
            json.dumps(ledger, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
        )
    print(
        json.dumps(
            {key: value for key, value in ledger.items() if key != "entries"},
            ensure_ascii=False,
            indent=1,
        )
    )
    print(f"-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
