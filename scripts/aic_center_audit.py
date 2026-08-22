"""Judge each centring move: did it help, hurt, or change nothing that matters?

``scripts/aic_center_in_shot.py`` nudges an answer frame off a shot boundary
because BTC re-extracts the frame and can throw out a blurry one. That is a bet,
and this is how the bet gets checked without opening 600 images: for each move,
how far it went in *seconds*, how long its shot is, and how much room is left to
the nearest boundary afterwards.

    py scripts/aic_center_audit.py runs/center_report.json \\
        --corpus-dir data/aic_corpus_so400m_reshot --csv runs/center_audit.csv

Read-only. It classifies moves; it never rewrites a ranking.

**Rule order is the whole finding (F2).** The first version of this audit asked
"did the move consume more than 60% of its shot?" before asking "was the move
smaller than half a second?", and called 12 two-frame nudges WORSE. They lived
inside shots 0.08 s long — shots that exist only because the re-shot cosine
threshold split two near-identical keyframes — so a 0.08 s move is 100% of the
shot and still cannot be a different moment. Reordering the two rules moved the
WORSE count from 14 to 2. Absolute time is the physical fact; the fraction is a
proxy for it, and a proxy must never be consulted before the thing it stands in
for. The order below is therefore load-bearing, and
``tests/test_aic_center_audit.py`` pins it.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

ensure_utf8_console()

#: Below this many seconds a move cannot show a different moment, whatever
#: fraction of its shot it happens to be. Checked FIRST — see the module
#: docstring and finding F2.
SMALL_MOVE_S = 0.5

#: Above this fraction of its shot, a move long enough to matter has crossed
#: most of the scene it was supposed to stay inside.
SHOT_FRACTION = 0.6

#: A centred frame this close to the other boundary hopped edge to edge — it
#: traded one cut for the opposite cut.
MIN_MARGIN_S = 0.2

BETTER, EQUIVALENT, WORSE = "BETTER", "EQUIVALENT", "WORSE"

COLUMNS = [
    "query_id",
    "rank",
    "video_id",
    "from_frame",
    "to_frame",
    "delta_seconds",
    "shot_id",
    "shot_keyframes",
    "shot_span_s",
    "centered_margin_s",
    "verdict",
    "reason",
]


def classify_move(delta_s: float, shot_span_s: float, centered_margin_s: float) -> tuple[str, str]:
    """``(verdict, reason)`` for one move, by the ordered rules above.

    ``delta_s`` is the absolute distance moved, ``shot_span_s`` the length of the
    shot the frame landed in, ``centered_margin_s`` the distance from the landed
    frame to the nearer boundary of that shot.
    """
    delta_s = abs(delta_s)
    if delta_s < SMALL_MOVE_S:
        return (
            EQUIVALENT,
            f"sub-half-second nudge ({delta_s:.3f}s) inside a {shot_span_s:.3f}s shot; "
            f"too short to be a different moment",
        )
    if shot_span_s > 0 and delta_s > SHOT_FRACTION * shot_span_s:
        return (
            WORSE,
            f"move consumed {100 * delta_s / shot_span_s:.0f}% of a {shot_span_s:.3f}s "
            f"shot -- the centred frame is a materially different moment",
        )
    if centered_margin_s < MIN_MARGIN_S:
        return (
            WORSE,
            f"centred frame sits {centered_margin_s:.3f}s from the other boundary -- "
            f"hopped edge to edge",
        )
    return (
        BETTER,
        f"off the cut by {delta_s:.3f}s inside a {shot_span_s:.3f}s shot; margin to the "
        f"nearest boundary is now {centered_margin_s:.3f}s",
    )


def load_shots(corpus_dir: Path):
    """``(shots, frame_shot)`` read from ``rows.jsonl`` — no feature vectors."""
    rows_path = corpus_dir / "rows.jsonl"
    if not rows_path.is_file():
        raise SystemExit(f"ERROR: no corpus rows at {rows_path}")
    shots: dict[tuple[str, int], list[tuple[float, int]]] = {}
    frame_shot: dict[tuple[str, int], tuple[str, int]] = {}
    with rows_path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
                key = (row["video_id"], int(row["shot_id"]))
                shots.setdefault(key, []).append((float(row["pts_time"]), int(row["frame_idx"])))
                frame_shot[(row["video_id"], int(row["frame_idx"]))] = key
            except (json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                raise SystemExit(
                    f"ERROR: {rows_path}:{line_no}: invalid corpus row: {exc}"
                ) from exc
    for members in shots.values():
        members.sort()
    return shots, frame_shot


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("report", help="the --report JSON aic_center_in_shot wrote")
    parser.add_argument(
        "--corpus-dir",
        default="data/aic_corpus_so400m_reshot",
        help="corpus supplying the shot grouping and pts_time (default: %(default)s)",
    )
    parser.add_argument("--csv", dest="csv_path", help="write the per-move audit here")
    parser.add_argument("--json", dest="json_path", help="write the summary here")
    parser.add_argument(
        "--fail-on-worse",
        action="store_true",
        help="exit 1 when any move is judged WORSE. Off by default: the audit is a "
        "reading, and a handful of WORSE moves out of hundreds is a decision for a "
        "human, not a build break",
    )
    args = parser.parse_args(argv)

    report_path = Path(args.report)
    if not report_path.is_file():
        print(f"ERROR: no such report: {report_path}", file=sys.stderr)
        return 2
    report = json.loads(report_path.read_text(encoding="utf-8"))
    moves = report.get("moves", [])

    shots, frame_shot = load_shots(Path(args.corpus_dir))
    pts = {
        (video_id, frame): time
        for (video_id, _shot), members in shots.items()
        for time, frame in members
    }

    audited: list[dict] = []
    for move in moves:
        video_id = move["video_id"]
        src, dst = int(move["from"]), int(move["to"])
        key = frame_shot.get((video_id, dst))
        members = shots.get(key, [])
        times = [time for time, _ in members]
        span = round(max(times) - min(times), 3) if times else 0.0
        dst_pts = pts.get((video_id, dst))
        src_pts = pts.get((video_id, src))
        margin = (
            round(min(dst_pts - min(times), max(times) - dst_pts), 3)
            if times and dst_pts is not None
            else 0.0
        )
        delta = abs(dst_pts - src_pts) if (dst_pts is not None and src_pts is not None) else 0.0
        verdict, reason = classify_move(delta, span, margin)
        audited.append(
            {
                "query_id": move.get("query_id", ""),
                "rank": move.get("rank", ""),
                "video_id": video_id,
                "from_frame": src,
                "to_frame": dst,
                "delta_seconds": round(delta, 3),
                "shot_id": key[1] if key else "",
                "shot_keyframes": len(members),
                "shot_span_s": span,
                "centered_margin_s": margin,
                "verdict": verdict,
                "reason": reason,
            }
        )

    counts = {
        verdict: sum(1 for row in audited if row["verdict"] == verdict)
        for verdict in (BETTER, EQUIVALENT, WORSE)
    }
    summary = {
        "report": report_path.as_posix(),
        "corpus_dir": args.corpus_dir,
        "moves_audited": len(audited),
        "verdicts": counts,
        "rule_order": [
            f"1. |delta| < {SMALL_MOVE_S}s -> EQUIVALENT (absolute before relative, F2)",
            f"2. |delta| > {SHOT_FRACTION} x shot span -> WORSE",
            f"3. margin < {MIN_MARGIN_S}s -> WORSE",
            "4. otherwise -> BETTER",
        ],
    }

    if args.csv_path:
        out = Path(args.csv_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=COLUMNS)
            writer.writeheader()
            writer.writerows(audited)
        print(f"wrote {len(audited)} audited move(s) -> {out}")
    if args.json_path:
        out = Path(args.json_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote summary -> {out}")

    print(
        f"{len(audited)} move(s): {counts[BETTER]} BETTER, {counts[EQUIVALENT]} EQUIVALENT, "
        f"{counts[WORSE]} WORSE"
    )
    if args.fail_on_worse and counts[WORSE]:
        print(f"ERROR: {counts[WORSE]} move(s) judged WORSE", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
