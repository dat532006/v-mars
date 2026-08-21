"""Where is a ranked CSV wasting its 100 slots?

Read-only. Writes nothing, changes nothing, and is safe to run against the file
you are about to pack.

Under ``R@k = max`` (backend/aic/scoring.py) a query's score is decided by the
*best* answer inside each threshold band, so two slots in the same shot are one
vote and the second is free coverage thrown away. ``slots.py`` (H3) enforces one
frame per shot for ranks 1-50 inside each arm, but ``aic_fuse.py`` merges the
arms on ``(video_id, frame_id)`` alone and the merge keeps no such guarantee —
which is how a fused file can arrive at the packer with top-20 slots spent twice
on the same shot.

Measured on ``runs/r1_final_rehearsal`` (81 queries):

    arm2.csv, arm3.csv    0 wasted slots anywhere
    fused.csv             10 wasted in top-5   (9/81 queries)
                          72 wasted in top-20 (41/81 queries)
                         214 wasted in top-50 (61/81 queries)

Run it on tonight's fused file before packing; ``scripts/aic_fuse.py
--diversify`` is the fix if the numbers are not zero.

    py scripts/aic_slot_diagnostics.py runs/fused.csv \\
        --corpus-dir data/aic_corpus_so400m_reshot

Add ``--per-query`` to see which queries to look at first.
"""

from __future__ import annotations

import argparse
import collections
import csv
import json
import statistics
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# Query ids and video ids are ASCII, but --json echoes the source path, which
# can sit under a Vietnamese directory name.
ensure_utf8_console()

from backend.aic.corpus import load_shot_map  # noqa: E402
from backend.aic.scoring import RANK_THRESHOLDS  # noqa: E402


def load_ranked_rows(path: Path) -> dict[str, list[tuple[str, str]]]:
    """``{query_id: [(video_id, frame_id), ...]}`` in rank order."""
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [
            c
            for c in ("query_id", "rank", "video_id", "frame_id")
            if c not in (reader.fieldnames or [])
        ]
        if missing:
            raise SystemExit(f"ERROR: {path} has no {', '.join(missing)} column")
        rows = list(reader)

    per_query: dict[str, list[tuple[str, str]]] = collections.defaultdict(list)
    for row in sorted(rows, key=lambda r: (r["query_id"], int(r["rank"]))):
        per_query[row["query_id"]].append((row["video_id"], row["frame_id"]))
    return dict(per_query)


def wasted_within(
    items: list[tuple[str, str]], shot_map: dict[tuple[str, int], int], upto: int
) -> int:
    """Slots among the first ``upto`` that repeat a shot an earlier slot already took.

    A frame with no entry in ``shot_map`` — a TRAKE tuple, an interpolated id, a
    frame from a different corpus — is skipped rather than counted. Not knowing
    a row's shot is not evidence that it repeats one.
    """
    seen: set[tuple[str, int]] = set()
    wasted = 0
    for video_id, frame_id in items[:upto]:
        try:
            shot = shot_map[(video_id, int(frame_id))]
        except (KeyError, ValueError):
            continue
        if (video_id, shot) in seen:
            wasted += 1
        else:
            seen.add((video_id, shot))
    return wasted


def report(
    per_query: dict[str, list[tuple[str, str]]],
    shot_map: dict[tuple[str, int], int],
    thresholds: tuple[int, ...] = RANK_THRESHOLDS,
) -> dict:
    bands: list[dict] = []
    for upto in thresholds:
        if upto <= 1:
            continue  # a single slot cannot repeat anything
        wasted = {qid: wasted_within(items, shot_map, upto) for qid, items in per_query.items()}
        hit = sorted((q for q, w in wasted.items() if w), key=lambda q: -wasted[q])
        bands.append(
            {
                "top": upto,
                # The final tier is *allowed* to revisit a shot: fill_slots
                # spends ranks 51-100 on frame coverage once distinct shots run
                # out, because an empty slot is never better than a repeated
                # guess (H1). Repeats there are the design working, not a
                # defect, so they are reported without being flagged.
                "by_design": upto == max(thresholds),
                "total_wasted": sum(wasted.values()),
                "median": statistics.median(wasted.values()) if wasted else 0,
                "max": max(wasted.values(), default=0),
                "queries_affected": len(hit),
                "worst_queries": [{"query_id": q, "wasted": wasted[q]} for q in hit[:10]],
            }
        )

    concentration = {
        qid: max(collections.Counter(v for v, _ in items).values(), default=0)
        for qid, items in per_query.items()
    }
    unmapped = sum(
        1
        for items in per_query.values()
        for v, f in items
        if not (f.isdigit() and (v, int(f)) in shot_map)
    )
    return {
        "queries": len(per_query),
        "rows": sum(len(v) for v in per_query.values()),
        "rows_not_in_corpus": unmapped,
        "bands": bands,
        "max_slots_on_one_video": {
            "median": statistics.median(concentration.values()) if concentration else 0,
            "max": max(concentration.values(), default=0),
            "worst_query": max(concentration, key=lambda q: concentration[q], default=None),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("submission", help="aic_ranked_csv to inspect")
    parser.add_argument(
        "--corpus-dir",
        default="data/aic_corpus_so400m_reshot",
        help="corpus supplying the shot grouping (default: %(default)s)",
    )
    parser.add_argument("--per-query", action="store_true", help="list the worst queries per band")
    parser.add_argument("--json", help="also write the full report here")
    args = parser.parse_args()

    source = Path(args.submission)
    if not source.exists():
        print(f"ERROR: no such file: {source}", file=sys.stderr)
        return 2

    shot_map = load_shot_map(args.corpus_dir)
    per_query = load_ranked_rows(source)
    result = report(per_query, shot_map)

    print(f"{source}: {result['queries']} queries, {result['rows']} rows")
    if result["rows_not_in_corpus"]:
        print(
            f"  {result['rows_not_in_corpus']} row(s) have no keyframe in {args.corpus_dir} "
            f"(TRAKE tuples and interpolated ids land here) — not counted below"
        )

    clean = True
    for band in result["bands"]:
        if band["by_design"]:
            flag = "  (tier 5 may reuse a shot by design — H1, not a defect)"
        elif band["total_wasted"]:
            flag = "  <-- fix with aic_fuse.py --diversify"
            clean = False
        else:
            flag = ""
        print(
            f"  top-{band['top']:<4} wasted {band['total_wasted']:4} slot(s) on an "
            f"already-voted shot  (median {band['median']:.0f}, max {band['max']}, "
            f"{band['queries_affected']}/{result['queries']} queries){flag}"
        )
        if args.per_query and not band["by_design"]:
            for entry in band["worst_queries"]:
                print(f"        {entry['query_id']}: {entry['wasted']}")

    conc = result["max_slots_on_one_video"]
    print(
        f"  slots on a single video: median {conc['median']:.0f}, max {conc['max']}"
        f" ({conc['worst_query']})"
    )
    if clean:
        print("  OK: every scoring band spends its slots on distinct shots")

    if args.json:
        Path(args.json).write_text(
            json.dumps({"source": str(source), **result}, indent=2), encoding="utf-8", newline=""
        )
        print(f"  wrote {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
