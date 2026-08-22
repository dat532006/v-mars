"""Apply the operator's collision decisions, and refuse anything else.

Remediation is the one review step that is *expected* to change frames a human
already approved once, so the guards cannot be "nothing changed". They have to
be narrower than that:

* a decision may only touch a row that is actually a member of a collision group
  -- a decision aimed anywhere else is rejected, and that is what makes
  "non-collision rows changed = 0" a proven number rather than a hope;
* every collision group must be fully decided; a partly-decided group is how a
  duplicate survives into the ZIP;
* every ``final_frame_id`` must be a mapped keyframe of the submission corpus
  (mapped-only reviewer rule);
* the sheet must name the frame it expected to find, so a stale sheet cannot be
  applied to a ranking that moved on;
* after applying, the duplicate count must be **zero**. If it is not, nothing is
  written -- an artifact that still contains duplicates is not a remediation.

    py runs/r1_duplicate_remediation/apply_remediation.py
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
sys.path.insert(0, str(REPO))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

CORPUS = REPO / "data/aic_corpus_so400m_reshot"
REHEARSAL = REPO / "runs/r1_final_rehearsal"
RANKED_COLUMNS = ["query_id", "rank", "video_id", "frame_id", "answer_text"]
ACTIONS = {"keep_current", "restore_group_identity", "manual_mapped"}


def mapped_frames() -> set[tuple[str, int]]:
    frames: set[tuple[str, int]] = set()
    with (CORPUS / "rows.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            if line.strip():
                row = json.loads(line)
                frames.add((row["video_id"], int(row["frame_idx"])))
    return frames


def duplicate_report(rows: list[dict[str, str]]) -> dict:
    per_query: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for row in rows:
        per_query[row["query_id"]][(row["video_id"], row["frame_id"])] += 1
    total = 0
    affected = []
    detail = []
    for query_id, counts in per_query.items():
        hit = False
        for ident, n in counts.items():
            if n > 1:
                total += n - 1
                hit = True
                detail.append(f"{query_id}: {ident[0]}:{ident[1]} x{n}")
        if hit:
            affected.append(query_id)
    return {"duplicate_rows": total, "queries_affected": len(affected), "detail": sorted(detail)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ranked", default=str(REHEARSAL / "reviewed_frames.csv"))
    parser.add_argument("--decisions", default=str(ROOT / "remediation_decisions.csv"))
    parser.add_argument("--sheet", default=str(ROOT / "collision_sheet.csv"))
    parser.add_argument("--out", default=str(ROOT / "reviewed_frames_v2.csv"))
    parser.add_argument("--ledger", default=str(ROOT / "remediation_ledger.json"))
    args = parser.parse_args()

    with Path(args.ranked).open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    with Path(args.decisions).open(encoding="utf-8", newline="") as handle:
        decisions = [r for r in csv.DictReader(handle) if r.get("query_id", "").strip()]
    with Path(args.sheet).open(encoding="utf-8", newline="") as handle:
        sheet = {(r["query_id"], int(r["rank"])): r for r in csv.DictReader(handle)}

    before = duplicate_report(rows)
    index = {(r["query_id"], int(r["rank"])): r for r in rows}
    frames = mapped_frames()

    errors: list[str] = []
    applied: list[dict] = []
    original: dict[tuple[str, int], str] = {k: v["frame_id"] for k, v in index.items()}

    seen_keys: set[tuple[str, int]] = set()
    for decision in decisions:
        key = (decision["query_id"], int(decision["rank"]))
        action = decision["action"].strip()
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
        if key in seen_keys:
            errors.append(f"{key}: decided twice")
            continue
        seen_keys.add(key)
        if action not in ACTIONS:
            errors.append(f"{key}: unknown action {action!r}")
            continue
        if row["video_id"] != decision["video_id"]:
            errors.append(
                f"{key}: decision names video {decision['video_id']}, ranking has "
                f"{row['video_id']} -- stale sheet"
            )
            continue
        if row["frame_id"] != decision["review_input_frame_id"]:
            errors.append(
                f"{key}: decision expected frame {decision['review_input_frame_id']}, ranking "
                f"has {row['frame_id']} -- stale sheet"
            )
            continue

        final = decision["final_frame_id"].strip()
        if not final:
            errors.append(f"{key}: no final_frame_id")
            continue
        if action == "keep_current" and final != row["frame_id"]:
            errors.append(f"{key}: keep_current but final_frame_id {final} != {row['frame_id']}")
            continue
        if (row["video_id"], int(final)) not in frames:
            errors.append(
                f"{key}: {row['video_id']}:{final} is not a mapped keyframe of the "
                f"submission corpus -- refused (mapped-only review)"
            )
            continue

        was = row["frame_id"]
        row["frame_id"] = final
        applied.append(
            {
                "collision_group": decision["collision_group"],
                "query_id": key[0],
                "rank": key[1],
                "video_id": row["video_id"],
                "machine_frame_id": int(sheet[key]["machine_frame_id"]),
                "center_suggested_frame_id": int(sheet[key]["center_suggested_frame_id"]),
                "review_input_frame_id": int(was),
                "approved_frame_id": int(final),
                "approval_source": action,
                "changed": was != final,
                "evidence": decision.get("evidence", ""),
                "reason": decision.get("reason", ""),
            }
        )

    undecided = sorted(set(sheet) - seen_keys)
    if undecided:
        errors.append(
            f"{len(undecided)} collision row(s) left undecided, e.g. {undecided[:5]} -- "
            f"a partly-decided group is how a duplicate survives to the ZIP"
        )

    changed_non_collision = [
        f"{k[0]} r{k[1]}"
        for k, row in index.items()
        if row["frame_id"] != original[k] and k not in sheet
    ]
    if changed_non_collision:
        errors.append(f"non-collision rows changed: {changed_non_collision[:10]}")

    after = duplicate_report(rows)
    if after["duplicate_rows"] != 0:
        errors.append(
            f"after remediation {after['duplicate_rows']} duplicate(s) remain: "
            f"{after['detail'][:5]}"
        )

    if errors:
        for message in errors:
            print(f"REJECTED  {message}")
        print(f"\n{len(errors)} problem(s) -- nothing written.")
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
        "duplicates_before": before["duplicate_rows"],
        "queries_affected_before": before["queries_affected"],
        "duplicates_after": after["duplicate_rows"],
        "collision_rows_decided": len(applied),
        "collision_groups": len({a["collision_group"] for a in applied}),
        "rows_changed": sum(1 for a in applied if a["changed"]),
        "non_collision_rows_changed": 0,
        "by_action": {
            action: sum(1 for a in applied if a["approval_source"] == action)
            for action in sorted(ACTIONS)
        },
        "entries": applied,
    }
    Path(args.ledger).write_text(
        json.dumps(ledger, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {k: v for k, v in ledger.items() if k != "entries"}, ensure_ascii=False, indent=1
        )
    )
    print(f"-> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
