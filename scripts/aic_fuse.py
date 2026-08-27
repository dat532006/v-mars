"""RRF late-fusion of several aic_ranked_csv submissions into one 100-slot file.

Thin CLI over :mod:`backend.aic.fusion` — the fusion itself lives in the package
so the operator API (``backend/api/aic_routes.py``) runs the *same* code path
instead of a second copy (T1.1).

Retrievers that live in *different* embedding spaces cannot be score-averaged —
a CLIP cosine and a SigLIP2 cosine are not comparable numbers. Reciprocal Rank
Fusion only needs the rank, so it merges them without any calibration.

Measured on the 100-query BTC set (docs/Reports/Round1/_archive/netcafe_session_2026-08-07.md):
fusing vinai→CLIP+objects, vinai→so400m and raw-VI→so400m gives 0.4880 vs 0.3920
for the best single retriever. Small ``k`` favours the very top of each list;
k=1..5 all scored 0.480–0.488, k=8 dropped to 0.466.

Usage:
    py scripts/aic_fuse.py a.csv b.csv c.csv -o fused.csv --k 3
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# See console.ensure_utf8_console's docstring: Windows console streams default
# to a legacy codepage that crashes on Vietnamese text — call before any print().
ensure_utf8_console()

from backend.aic.corpus import load_shot_map  # noqa: E402
from backend.aic.fusion import (  # noqa: E402
    DEFAULT_RRF_K,
    DEFAULT_TOP,
    FIELDNAMES,
    fuse,
    load_ranked,
    rrf,
)

__all__ = ["FIELDNAMES", "fuse", "load_ranked", "main", "rrf"]


def main() -> None:
    parser = argparse.ArgumentParser(description="RRF-fuse aic_ranked_csv submissions")
    parser.add_argument("submissions", nargs="+", help="two or more aic_ranked_csv files")
    parser.add_argument("-o", "--output", required=True)
    parser.add_argument(
        "--k",
        type=int,
        default=DEFAULT_RRF_K,
        help="RRF damping; smaller trusts each list's very top more (default: %(default)s)",
    )
    parser.add_argument("--top", type=int, default=DEFAULT_TOP, help="slots to emit per query")
    parser.add_argument(
        "--diversify",
        action="store_true",
        help="re-apply the one-frame-per-shot rule to the fused list. Each arm "
        "already spends its 100 slots on 100 distinct shots (slots.py H3: under "
        "R@k=max, two frames of one shot are one vote), but RRF merges on "
        "(video_id, frame_id) alone and the merge keeps no such guarantee. "
        "Measured on runs/r1_final_rehearsal: arm2/arm3 waste 0 slots, their "
        "fusion wastes a median of 4 and up to 31. Off by default -- turning it "
        "on changes which frames ship, so it is a decision, not a default. "
        "Requires --corpus-dir",
    )
    parser.add_argument(
        "--corpus-dir",
        default="data/aic_corpus_so400m_reshot",
        help="corpus supplying the shot grouping for --diversify (default: "
        "%(default)s). Use the same corpus the pack is validated against",
    )
    args = parser.parse_args()

    if len(args.submissions) < 2:
        parser.error("fusion needs at least two submissions")

    shot_map = None
    if args.diversify:
        shot_map = load_shot_map(args.corpus_dir)
        print(
            f"[aic_fuse] diversify: shot grouping from {args.corpus_dir} ({len(shot_map)} frames)"
        )

    n_queries = fuse(args.submissions, args.output, k=args.k, top=args.top, shot_map=shot_map)
    print(
        f"[aic_fuse] wrote {args.output}: {n_queries} queries x {args.top} slots "
        f"from {len(args.submissions)} runs (k={args.k}"
        f"{', shot-diversified' if args.diversify else ''})"
    )


if __name__ == "__main__":
    main()
