"""Every collision the centring step created, laid out for a human to resolve.

The rehearsal report's mitigation for F3 was "count the prequal WARN lines and
recover the slots by hand". That is the right call for Round 1, but a WARN line
is not a work surface: it names a duplicate and says nothing about what the two
rows used to be, what they look like, or which one should keep the frame.

This builds the surface. One row per member of a collision group, carrying
everything the remediation policy asks for:

    query_id, group, rank, video_id
    machine_frame_id       what retrieval chose
    center_suggested       where centring pushed it
    current_final          what is in reviewed_frames.csv right now
    pts_time               both, in seconds
    keyframe_image         the actual JPEG on this machine (F1 correction)
    url                    deep link, kept for the case where the images are not
                           enough and the operator wants motion
    proposed_final         the tool's suggestion -- a suggestion, not a decision

The proposal follows the group-pool policy that ``f3_strategy_sim.py`` measured
as the only one that both reaches zero duplicates and keeps the beneficial q8
move: the group keeps the identities it already covers, and the earliest rank
gets first claim on its centred frame.

    py runs/r1_duplicate_remediation/build_collision_sheet.py
"""

from __future__ import annotations

import collections
import csv
import itertools
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent.parent
sys.path.insert(0, str(REPO))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

from backend.aic.keyframes import keyframe_file  # noqa: E402

REHEARSAL = REPO / "runs/r1_final_rehearsal"
CORPUS = REPO / "data/aic_corpus_so400m_reshot"
OUT = ROOT / "collision_sheet.csv"
SUMMARY = ROOT / "collision_summary.json"

COLUMNS = [
    "query_id",
    "collision_group",
    "rank",
    "video_id",
    "machine_frame_id",
    "center_suggested_frame_id",
    "current_final_frame_id",
    "current_pts_time",
    "machine_pts_time",
    "delta_seconds",
    "proposed_final_frame_id",
    "proposal_source",
    "keyframe_image_current",
    "keyframe_image_machine",
    "url_current",
]


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def corpus_index() -> tuple[dict, dict]:
    """``{(video, frame_idx): n}`` and ``{(video, frame_idx): pts_time}``."""
    ordinal: dict[tuple[str, int], int] = {}
    pts: dict[tuple[str, int], float] = {}
    with (CORPUS / "rows.jsonl").open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            key = (row["video_id"], int(row["frame_idx"]))
            ordinal[key] = int(row["n"])
            pts[key] = float(row["pts_time"])
    return ordinal, pts


def image(video_id: str, frame: int, ordinal) -> str:
    n = ordinal.get((video_id, frame))
    if n is None:
        return ""
    path = keyframe_file(video_id, n)
    return str(path).replace("\\", "/") if path else ""


def propose(members: list[dict], candidates: dict[int, list[int]]) -> dict[int, int]:
    """Group-pool assignment: keep the group's identities, respect rank order."""
    pool = sorted({v for idx in candidates for v in candidates[idx]})
    best = None
    for perm in itertools.permutations(pool, len(members)):
        if len(set(perm)) != len(perm):
            continue
        score = 0
        for pos, (member, value) in enumerate(zip(members, perm)):
            weight = 10 ** (len(members) - pos)
            options = candidates[id(member)]
            if value == options[0]:
                score += 3 * weight
            elif value in options:
                score += 2 * weight
            else:
                score += 1 * weight
        if best is None or score > best[0]:
            best = (score, perm)
    return {id(m): v for m, v in zip(members, best[1])} if best else {}


def main() -> int:
    machine = read(REHEARSAL / "fused.csv")
    centered = read(REHEARSAL / "fused_centered.csv")
    current = read(REHEARSAL / "reviewed_frames.csv")
    sheet = {(r["query_id"], r["rank"]): r for r in read(REHEARSAL / "review_sheet.csv")}
    ordinal, pts = corpus_index()

    joined = []
    for m, c, f in zip(machine, centered, current):
        assert (m["query_id"], m["rank"]) == (f["query_id"], f["rank"])
        joined.append(
            {
                "query_id": f["query_id"],
                "rank": int(f["rank"]),
                "video_id": f["video_id"],
                "machine": m["frame_id"],
                "centered": c["frame_id"],
                "current": f["frame_id"],
            }
        )

    # Collisions are counted on the CENTERED artifact -- that is where centring
    # created them, and it is the number the rehearsal report recorded (44/28).
    # They are resolved on the CURRENT artifact, which already carries the six
    # human decisions the final rehearsal made.
    def groups_of(key: str) -> dict[str, dict[tuple[str, str], list[dict]]]:
        out: dict[str, dict[tuple[str, str], list[dict]]] = collections.defaultdict(
            lambda: collections.defaultdict(list)
        )
        for row in joined:
            out[row["query_id"]][(row["video_id"], row[key])].append(row)
        return out

    before = groups_of("centered")
    now = groups_of("current")

    dup_before = sum(len(v) - 1 for q in before.values() for v in q.values() if len(v) > 1)
    queries_before = sum(1 for q in before.values() if any(len(v) > 1 for v in q.values()))
    dup_now = sum(len(v) - 1 for q in now.values() for v in q.values() if len(v) > 1)
    queries_now = sum(1 for q in now.values() if any(len(v) > 1 for v in q.values()))

    rows_out: list[dict[str, str]] = []
    group_no = 0
    collision_rows: set[tuple[str, int]] = set()
    for query_id in sorted(now, key=lambda q: int(q[1:])):
        for (video_id, frame), members in sorted(
            now[query_id].items(), key=lambda kv: min(m["rank"] for m in kv[1])
        ):
            if len(members) < 2:
                continue
            group_no += 1
            members = sorted(members, key=lambda m: m["rank"])
            candidates = {}
            for member in members:
                machine_f = int(member["machine"])
                current_f = int(member["current"])
                options = [current_f]
                if machine_f != current_f:
                    options.append(machine_f)
                candidates[id(member)] = options
            proposal = propose(members, candidates)
            for member in members:
                collision_rows.add((member["query_id"], member["rank"]))
                key = (member["query_id"], str(member["rank"]))
                cur = int(member["current"])
                mach = int(member["machine"])
                proposed = proposal.get(id(member), cur)
                rows_out.append(
                    {
                        "query_id": member["query_id"],
                        "collision_group": f"G{group_no:03d}",
                        "rank": member["rank"],
                        "video_id": video_id,
                        "machine_frame_id": mach,
                        "center_suggested_frame_id": member["centered"],
                        "current_final_frame_id": cur,
                        "current_pts_time": f"{pts.get((video_id, cur), float('nan')):.2f}",
                        "machine_pts_time": f"{pts.get((video_id, mach), float('nan')):.2f}",
                        "delta_seconds": f"{pts.get((video_id, cur), 0) - pts.get((video_id, mach), 0):.2f}",
                        "proposed_final_frame_id": proposed,
                        "proposal_source": (
                            "keep_current" if proposed == cur else "restore_machine_frame"
                        ),
                        "keyframe_image_current": image(video_id, cur, ordinal),
                        "keyframe_image_machine": image(video_id, mach, ordinal),
                        "url_current": sheet.get(key, {}).get("url", ""),
                    }
                )

    with OUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows_out)

    images_present = sum(
        1 for r in rows_out if r["keyframe_image_current"] and r["keyframe_image_machine"]
    )
    summary = {
        "duplicates_in_fused_centered": dup_before,
        "queries_affected_in_fused_centered": queries_before,
        "duplicates_in_reviewed_frames": dup_now,
        "queries_affected_in_reviewed_frames": queries_now,
        "collision_groups_to_resolve": group_no,
        "collision_member_rows": len(rows_out),
        "rows_with_both_images_on_disk": images_present,
        "rows_where_proposal_differs_from_current": sum(
            1
            for r in rows_out
            if str(r["proposed_final_frame_id"]) != str(r["current_final_frame_id"])
        ),
        "sheet": str(OUT).replace("\\", "/"),
    }
    SUMMARY.write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
