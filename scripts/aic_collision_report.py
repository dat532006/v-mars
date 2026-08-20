"""List every collision in a ranked CSV: two ranks answering with one frame.

A query has 100 slots and each one is a separate guess. Two ranks carrying the
same ``(video_id, frame_id)`` therefore spend two guesses on one identity — the
second is dead weight, and BTC never sees it. Retrieval does not produce these;
``scripts/aic_center_in_shot.py`` does, because it maps every row to a safer
frame **independently**, and two neighbouring rows in the same shot can be
nudged onto each other (finding F3). The Round 1 rehearsal shipped 44 of them
before a human recovered the slots by hand.

The prequal validator already reports each one as a ``WARN`` line. A WARN line
is not a work surface: it names the duplicate and says nothing about what the
two rows used to be, what they look like, or which of them should keep the
frame. Worse, counting WARN lines is how a group gets half-resolved — in the
rehearsal an operator fixed the group at the top of q8's list and never saw the
second group further down the same query.

This builds the surface instead. One row per member of a collision group,
carrying every identity that group covers:

    query_id, collision_group, rank, video_id
    machine_frame_id            what retrieval chose        (--machine)
    center_suggested_frame_id   where centring pushed it    (--center-report)
    current_frame_id            what the input file says
    *_pts_time                  seconds, from the corpus    (--corpus-dir)
    keyframe_image_*            the JPEG on this machine    (AIC_KEYFRAME_DIR)

    py scripts/aic_collision_report.py runs/fused_centered.csv \\
        --machine runs/fused.csv --center-report runs/center_report.json \\
        --corpus-dir data/aic_corpus_so400m_reshot \\
        --json runs/collisions.json --csv runs/collision_sheet.csv

**It does not resolve anything.** No proposed answer, no auto-assignment. The
group-pool assignment that reproduces the human's q8 decision was measured and
works (``runs/r1_duplicate_remediation/f3_strategy_sim.py``, strategy S3b), but
it is a scoring change to a frame that is about to be submitted, and three of
the six strategies that reach zero duplicates do it by throwing away a move
that a verified ground truth says was correct. Until the property tests for
that exist, the identity a slot ships with is a human's to choose; this tool's
job is to make sure the human sees all of them.

Exit code is 0 whatever it finds, so a report never fails a pipeline by
existing. ``--fail-on-collision`` turns it into a gate for the runbook.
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

# video_id/query_id are ASCII, but --csv paths and any answer_text echoed by a
# refusal message are not guaranteed to be.
ensure_utf8_console()

from backend.aic.keyframes import KEYFRAME_DIR_ENV, keyframe_file, keyframes_root  # noqa: E402

SHEET_COLUMNS = [
    "query_id",
    "query_type",
    "collision_group",
    "group_size",
    "rank",
    "video_id",
    "machine_frame_id",
    "center_suggested_frame_id",
    "current_frame_id",
    "current_pts_time",
    "machine_pts_time",
    "delta_seconds",
    "keyframe_image_current",
    "keyframe_image_machine",
]


def read_ranked(path: Path) -> list[dict[str, str]]:
    """Rows of an aic_ranked_csv, in file order."""
    if not path.is_file():
        raise SystemExit(f"ERROR: no such file: {path}")
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [
            column
            for column in ("query_id", "rank", "video_id", "frame_id")
            if column not in (reader.fieldnames or [])
        ]
        if missing:
            raise SystemExit(f"ERROR: {path} has no {', '.join(missing)} column")
        return list(reader)


def row_frames(raw: str) -> list[int]:
    """The distinct frame indices a row claims, TRAKE tuples included.

    Kept for callers that want the frames themselves (images, timestamps). It is
    **not** the identity a slot ships with -- see ``row_identity``.
    """
    seen: list[int] = []
    for part in (raw or "").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            value = int(part)
        except ValueError:
            continue
        if value not in seen:
            seen.append(value)
    return seen


def row_identity(raw: str) -> tuple[int, ...]:
    """The answer identity a row submits: its **whole ordered frame tuple** (F10).

    A KIS/Q&A row names one frame, so this is a 1-tuple and nothing about those
    two task types changes. A TRAKE row names ``n_events`` frames *in order*, and
    the scored answer is that sequence -- ``(1612, 5456, 14012, 14632)`` and
    ``(1612, 5456, 14012, 14412)`` are two different answers that happen to open
    the same way.

    This function exists because the previous rule expanded a tuple and counted
    each frame separately, which made every TRAKE row that shared an opening
    moment look like a duplicate. Measured on BTC's own 24-query round-1
    package: **1137 of 1156 reported duplicate slots were TRAKE rows that
    collide on nothing**, and ``aic_freeze`` refused the submission over them --
    on the ranking straight out of retrieval, before any centring, so no amount
    of collision review could clear it. Counting whole tuples on the same file
    reports 0 wasted TRAKE slots, which is the truth: ``aic_trake`` never emits
    one tuple twice.

    The rehearsal never caught it because its 81-query set was 71 KIS + 10 Q&A
    and held no TRAKE row at all.

    Order and repetition are preserved rather than normalised: ``(a, b, a)`` and
    ``(a, b, b)`` are different sequences, and a row naming one frame twice is a
    TRAKE cardinality fault for the validator to report, not an identity to
    silently rewrite here.
    """
    frames: list[int] = []
    for part in (raw or "").split(","):
        part = part.strip()
        if not part:
            continue
        try:
            frames.append(int(part))
        except ValueError:
            continue
    return tuple(frames)


def corpus_index(
    corpus_dir: Path,
) -> tuple[dict[tuple[str, int], int], dict[tuple[str, int], float]]:
    """``{(video, frame_idx): n}`` and ``{(video, frame_idx): pts_time}``.

    Reads ``rows.jsonl`` only — ``features.npy`` is 817 MB for the so400m reshot
    corpus and nothing here looks at a vector. ``n`` is the 1-based map-keyframes
    ordinal, which is what the JPEG on disk is named after; ``frame_idx`` is not.
    """
    rows_path = corpus_dir / "rows.jsonl"
    if not rows_path.is_file():
        raise SystemExit(f"ERROR: no corpus rows at {rows_path}")
    ordinal: dict[tuple[str, int], int] = {}
    pts: dict[tuple[str, int], float] = {}
    with rows_path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
                key = (row["video_id"], int(row["frame_idx"]))
                pts[key] = float(row["pts_time"])
                if "n" in row:
                    ordinal[key] = int(row["n"])
            except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                raise SystemExit(
                    f"ERROR: {rows_path}:{line_no}: invalid corpus row: {exc}"
                ) from exc
    return ordinal, pts


def load_center_suggestions(path: Path) -> dict[tuple[str, str], int]:
    """``{(query_id, rank): suggested frame}`` from an aic_center_in_shot report.

    Only rows that actually moved appear in the report's ``moves``; every other
    row's suggestion is its own frame, which the caller fills in.
    """
    data = json.loads(path.read_text(encoding="utf-8"))
    out: dict[tuple[str, str], int] = {}
    for move in data.get("moves", []):
        try:
            out[(str(move["query_id"]), str(move["rank"]))] = int(move["to"])
        except (KeyError, TypeError, ValueError) as exc:
            raise SystemExit(f"ERROR: {path}: unreadable move entry: {exc}") from exc
    return out


def find_groups(rows: list[dict[str, str]]) -> list[list[int]]:
    """Indices of rows sharing one submitted identity inside one query.

    Identity is ``(video_id, whole frame tuple)`` -- see ``row_identity`` for why
    a TRAKE tuple is not expanded into its moments (F10).

    Groups are ordered by the earliest rank they contain, and members within a
    group by rank, so a sheet reads top-down the way the operator's list does.
    """
    buckets: dict[str, dict[tuple[str, tuple[int, ...]], list[int]]] = collections.defaultdict(
        lambda: collections.defaultdict(list)
    )
    for index, row in enumerate(rows):
        query_id = (row.get("query_id") or "").strip()
        video_id = (row.get("video_id") or "").strip()
        if not video_id:
            continue
        identity = row_identity(row.get("frame_id", ""))
        if not identity:
            continue
        buckets[query_id][(video_id, identity)].append(index)

    def rank_of(index: int) -> int:
        try:
            return int(rows[index].get("rank", "0"))
        except ValueError:
            return 0

    groups: list[list[int]] = []
    for query in buckets.values():
        for members in query.values():
            if len(members) < 2:
                continue
            groups.append(sorted(members, key=rank_of))
    # File order, not alphabetical: the sheet is read next to the operator's own
    # ranked list, where q13 comes after q8 and rank 10 after rank 2.
    groups.sort(key=lambda members: members[0])
    return groups


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("submission", help="aic_ranked_csv to inspect (read-only)")
    parser.add_argument(
        "--machine",
        help="the pre-centring ranked CSV, to show what retrieval originally chose. "
        "Matched by (query_id, rank)",
    )
    parser.add_argument(
        "--center-report",
        help="the --report JSON aic_center_in_shot wrote, to show which frame "
        "centring suggested for each row",
    )
    parser.add_argument(
        "--corpus-dir",
        help="corpus supplying pts_time and the keyframe ordinal that names the JPEG. "
        "Without it the sheet still lists the groups, just without times or images",
    )
    parser.add_argument("--manifest", help="JSONL query manifest, to label each group's type")
    parser.add_argument("--json", dest="json_path", help="write the machine-readable report here")
    parser.add_argument("--csv", dest="csv_path", help="write the human work sheet here")
    parser.add_argument(
        "--fail-on-collision",
        action="store_true",
        help="exit 1 when any collision group exists. Off by default so a report "
        "never fails a pipeline merely by running",
    )
    args = parser.parse_args(argv)

    source = Path(args.submission)
    rows = read_ranked(source)

    machine_by_slot: dict[tuple[str, str], str] = {}
    if args.machine:
        for row in read_ranked(Path(args.machine)):
            machine_by_slot[(row["query_id"].strip(), row["rank"].strip())] = row[
                "frame_id"
            ].strip()

    suggested_by_slot: dict[tuple[str, str], int] = {}
    if args.center_report:
        suggested_by_slot = load_center_suggestions(Path(args.center_report))

    ordinal: dict[tuple[str, int], int] = {}
    pts: dict[tuple[str, int], float] = {}
    if args.corpus_dir:
        ordinal, pts = corpus_index(Path(args.corpus_dir))

    query_types: dict[str, str] = {}
    if args.manifest:
        from scripts.validate_submission import load_query_manifest

        query_types = {
            qid: spec["type"] for qid, spec in load_query_manifest(args.manifest).items()
        }

    def image(video_id: str, frame: str) -> str:
        if not frame or not ordinal:
            return ""
        try:
            n = ordinal.get((video_id, int(frame)))
        except ValueError:
            return ""
        if n is None:
            return ""
        path = keyframe_file(video_id, n)
        return path.as_posix() if path else ""

    def seconds(video_id: str, frame: str) -> str:
        if not frame or not pts:
            return ""
        try:
            value = pts.get((video_id, int(frame)))
        except ValueError:
            return ""
        return "" if value is None else f"{value:.2f}"

    groups = find_groups(rows)
    sheet: list[dict[str, str]] = []
    for number, members in enumerate(groups, start=1):
        for index in members:
            row = rows[index]
            query_id = row["query_id"].strip()
            rank = row["rank"].strip()
            video_id = row["video_id"].strip()
            current = row["frame_id"].strip()
            machine = machine_by_slot.get((query_id, rank), "")
            suggested = suggested_by_slot.get((query_id, rank))
            current_s = seconds(video_id, current)
            machine_s = seconds(video_id, machine)
            delta = ""
            if current_s and machine_s:
                delta = f"{float(current_s) - float(machine_s):.2f}"
            sheet.append(
                {
                    "query_id": query_id,
                    "query_type": query_types.get(query_id, ""),
                    "collision_group": f"G{number:03d}",
                    "group_size": str(len(members)),
                    "rank": rank,
                    "video_id": video_id,
                    "machine_frame_id": machine,
                    # A row centring never moved has no entry in the report, and
                    # its suggestion is its own frame — recorded explicitly,
                    # because "blank" would read as "centring had no opinion".
                    "center_suggested_frame_id": (
                        str(suggested)
                        if suggested is not None
                        else (machine if args.center_report and machine else "")
                    ),
                    "current_frame_id": current,
                    "current_pts_time": current_s,
                    "machine_pts_time": machine_s,
                    "delta_seconds": delta,
                    "keyframe_image_current": image(video_id, current),
                    "keyframe_image_machine": image(video_id, machine),
                }
            )

    histogram = collections.Counter(len(members) for members in groups)
    duplicate_slots = sum(len(members) - 1 for members in groups)
    affected = sorted({rows[members[0]]["query_id"].strip() for members in groups})
    with_both_images = sum(
        1 for entry in sheet if entry["keyframe_image_current"] and entry["keyframe_image_machine"]
    )

    report = {
        "source": source.as_posix(),
        "rows": len(rows),
        "duplicate_slots": duplicate_slots,
        "collision_groups": len(groups),
        "group_size_histogram": {str(size): count for size, count in sorted(histogram.items())},
        "collision_member_rows": len(sheet),
        "queries_affected": len(affected),
        "query_ids_affected": affected,
        # F1: say which media root this run is actually looking at. The rehearsal
        # concluded "this machine has no keyframes" from the repo default while
        # 873 video folders sat on another drive.
        "keyframe_root": keyframes_root().as_posix(),
        "keyframe_root_env": KEYFRAME_DIR_ENV,
        "keyframe_root_exists": keyframes_root().is_dir(),
        "rows_with_both_images": with_both_images,
        "resolved": False,
        "note": "report only -- no identity was chosen or changed",
        "groups": [
            {
                "collision_group": f"G{number:03d}",
                "query_id": rows[members[0]]["query_id"].strip(),
                "video_id": rows[members[0]]["video_id"].strip(),
                "frame_id": rows[members[0]]["frame_id"].strip(),
                "ranks": [rows[index]["rank"].strip() for index in members],
                "size": len(members),
            }
            for number, members in enumerate(groups, start=1)
        ],
    }

    if args.csv_path:
        out = Path(args.csv_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=SHEET_COLUMNS)
            writer.writeheader()
            writer.writerows(sheet)
        print(f"wrote {len(sheet)} member row(s) -> {out}")
    if args.json_path:
        out = Path(args.json_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote report -> {out}")

    print(
        f"{len(rows)} row(s): {duplicate_slots} duplicate slot(s) in "
        f"{len(groups)} collision group(s) across {len(affected)} query(ies); "
        f"sizes {dict(sorted(histogram.items()))}"
    )
    if not ordinal:
        print("  (no --corpus-dir: no pts_time and no keyframe images in the sheet)")
    elif groups and not with_both_images:
        print(
            f"  (no keyframe images resolved under {keyframes_root().as_posix()}; "
            f"set ${KEYFRAME_DIR_ENV} to judge these by eye rather than by deep link)"
        )

    if args.fail_on_collision and groups:
        print(
            f"ERROR: {duplicate_slots} duplicate slot(s) left; every group must be "
            f"resolved to one identity per rank before this file is frozen",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
