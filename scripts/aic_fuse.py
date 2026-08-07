"""RRF late-fusion of several aic_ranked_csv submissions into one 100-slot file.

Retrievers that live in *different* embedding spaces cannot be score-averaged —
a CLIP cosine and a SigLIP2 cosine are not comparable numbers. Reciprocal Rank
Fusion only needs the rank, so it merges them without any calibration.

Measured on the 100-query BTC set (docs/Reports/netcafe_session_2026-08-07.md):
fusing vinai→CLIP+objects, vinai→so400m and raw-VI→so400m gives 0.4880 vs 0.3920
for the best single retriever. Small ``k`` favours the very top of each list;
k=1..5 all scored 0.480–0.488, k=8 dropped to 0.466.

Usage:
    py scripts/aic_fuse.py a.csv b.csv c.csv -o fused.csv --k 3
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

FIELDNAMES = ["query_id", "rank", "video_id", "frame_id", "answer_text"]


def load_ranked(path: str | Path) -> dict[str, list[tuple[str, str]]]:
    """Read a submission into ``{query_id: [(video_id, frame_id), ...]}`` by rank."""
    per_query: dict[str, list[tuple[str, str]]] = defaultdict(list)
    with open(path, encoding="utf-8", newline="") as handle:
        rows = sorted(csv.DictReader(handle), key=lambda r: (r["query_id"], int(r["rank"])))
        for row in rows:
            per_query[row["query_id"]].append((row["video_id"], row["frame_id"]))
    return per_query


def rrf(ranked_lists: list[list[tuple[str, str]]], k: int, top: int) -> list[tuple[str, str]]:
    """Reciprocal Rank Fusion: score = sum(1 / (k + rank0)) over the input lists."""
    score: dict[tuple[str, str], float] = defaultdict(float)
    first_seen: dict[tuple[str, str], int] = {}
    for ranked in ranked_lists:
        for rank0, item in enumerate(ranked):
            score[item] += 1.0 / (k + rank0)
            first_seen.setdefault(item, rank0)
    # Ties break by best rank in any input list, so fusion never reorders
    # equally-scored candidates arbitrarily between runs.
    return sorted(score, key=lambda item: (-score[item], first_seen[item]))[:top]


def fuse(sources: list[str], out_path: str | Path, *, k: int = 3, top: int = 100) -> int:
    loaded = [load_ranked(path) for path in sources]
    query_ids = sorted({qid for per_query in loaded for qid in per_query})
    with open(out_path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(FIELDNAMES)
        for query_id in query_ids:
            fused = rrf([per_query.get(query_id, []) for per_query in loaded], k=k, top=top)
            for rank, (video_id, frame_id) in enumerate(fused, start=1):
                writer.writerow([query_id, rank, video_id, frame_id, ""])
    return len(query_ids)


def main() -> None:
    parser = argparse.ArgumentParser(description="RRF-fuse aic_ranked_csv submissions")
    parser.add_argument("submissions", nargs="+", help="two or more aic_ranked_csv files")
    parser.add_argument("-o", "--output", required=True)
    parser.add_argument(
        "--k",
        type=int,
        default=3,
        help="RRF damping; smaller trusts each list's very top more (default: %(default)s)",
    )
    parser.add_argument("--top", type=int, default=100, help="slots to emit per query")
    args = parser.parse_args()

    if len(args.submissions) < 2:
        parser.error("fusion needs at least two submissions")

    n_queries = fuse(args.submissions, args.output, k=args.k, top=args.top)
    print(
        f"[aic_fuse] wrote {args.output}: {n_queries} queries x {args.top} slots "
        f"from {len(args.submissions)} runs (k={args.k})"
    )


if __name__ == "__main__":
    main()
