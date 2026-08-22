"""Which queries does the media-info channel actually know the answer to?

Read-only, CPU-only, no encoder, no corpus features. Meant to be run once on a
BTC query package **before** the manual review, so a reviewer knows which
questions can be answered from BTC's own video titles/descriptions instead of by
looking at pictures.

The channel already runs in every KIS/Q&A search — ``retrieval.metadata_boost``,
BM25 over ``title + description``, weighted by ``METADATA_BOOST_WEIGHT = 0.05``.
The problem is that 0.05 x bm25 lands around +0.015 against a cosine spread of
0.2-0.4, so even a channel that is *certain* moves the ranking by a few percent.
Measured on the real round-1 package:

    query-p1-19-qa  ("... Nguyễn Trung Trực ... Kiên Giang")
        correct video L24_V011 ranks **1st of 873** on this channel alone,
        contributing +0.0152 — and the shipped system left that video at rank 15.

So the useful move today is not to re-weight anything mid-round; it is to *read*
the channel and hand the answer to the person doing the review.

Trusting it blindly would be worse than useless: BM25 always returns a #1, even
when every video scores near zero. The peak ratio (#1 / #2) separates the two
cases cleanly on the real package — p1-19 scores **1.87** while all 23 other
queries fall between **1.01 and 1.38** — which is why the report leads with it.

    py scripts/aic_entity_probe.py runs/thunghiem_p1/btc_pkg

Not a retrieval stage and not wired into one. Changing how much the pipeline
trusts this channel is an A/B to run between rounds, not a flag to flip on a
submission night.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# Vietnamese query text and Vietnamese video titles are both printed.
ensure_utf8_console()

from backend.aic.lexical import tokenize  # noqa: E402
from backend.aic.media_info import DEFAULT_MEDIA_INFO_DIR, MediaInfoStore  # noqa: E402
from backend.aic.retrieval import METADATA_BOOST_WEIGHT, metadata_boost  # noqa: E402

#: Peak ratio (#1 / #2) above which the channel is worth showing a reviewer.
#: On the round-1 package the only query whose correct video this channel ranks
#: first scores 1.87; every other query sits at 1.01-1.38. Calibrated on n=1, so
#: it is a prompt to go look, never an instruction to submit.
DEFAULT_PEAK = 1.5


def rank_videos(query_text: str, media: MediaInfoStore) -> list[tuple[float, str]]:
    """Every video scored against ``query_text``, best first."""
    tokens = set(tokenize(query_text))
    scored = [
        (metadata_boost(tokens, media, video_id), video_id) for video_id in media.bm25.doc_len
    ]
    scored.sort(reverse=True)
    return scored


def probe(query_text: str, media: MediaInfoStore, top: int = 3) -> dict:
    scored = rank_videos(query_text, media)
    if not scored:
        return {"peak": 0.0, "top": []}
    best, second = scored[0][0], (scored[1][0] if len(scored) > 1 else 0.0)
    return {
        "peak": (best / second) if second > 0 else (float("inf") if best > 0 else 0.0),
        "top": [
            {
                "video_id": video_id,
                "bm25": score,
                "boost": METADATA_BOOST_WEIGHT * score,
                "title": (
                    media.get(video_id).search_text[:70].replace("\n", " ")
                    if media.get(video_id)
                    else ""
                ),
            }
            for score, video_id in scored[:top]
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("query_dir", help="directory of BTC query .txt files")
    parser.add_argument("--media-dir", default=str(DEFAULT_MEDIA_INFO_DIR))
    parser.add_argument(
        "--peak",
        type=float,
        default=DEFAULT_PEAK,
        help="flag a query when bm25 #1/#2 is at least this (default: %(default)s)",
    )
    parser.add_argument("--top", type=int, default=3, help="videos to show per query")
    parser.add_argument("--json", help="also write the full report here")
    args = parser.parse_args()

    query_dir = Path(args.query_dir)
    files = sorted(query_dir.glob("*.txt"))
    if not files:
        print(f"ERROR: no .txt query files in {query_dir}", file=sys.stderr)
        return 2

    media = MediaInfoStore.load(args.media_dir)
    print(f"[entity] {len(files)} queries against {len(media.bm25.doc_len)} videos of media-info\n")

    results: list[dict] = []
    flagged: list[dict] = []
    for path in files:
        result = probe(path.read_text(encoding="utf-8"), media, top=args.top)
        result["query_id"] = path.stem
        results.append(result)
        if result["peak"] >= args.peak:
            flagged.append(result)

    for result in results:
        mark = "  <== TRUST" if result["peak"] >= args.peak else ""
        print(f"{result['query_id']:24} peak {result['peak']:5.2f}{mark}")
        for entry in result["top"]:
            print(
                f"      {entry['video_id']:10} bm25={entry['bm25']:.3f} "
                f"boost={entry['boost']:+.4f}  {entry['title']}"
            )

    print()
    if flagged:
        print(f"{len(flagged)} query(ies) where BTC's own metadata names the video:")
        for result in flagged:
            print(f"  {result['query_id']} -> {result['top'][0]['video_id']}")
        print("  Check these by eye first — the channel is right or obviously wrong in seconds.")
    else:
        print(f"No query reaches peak {args.peak}: metadata cannot shortcut this package.")

    if args.json:
        Path(args.json).write_text(
            json.dumps(
                {"peak_threshold": args.peak, "queries": results}, indent=2, ensure_ascii=False
            ),
            encoding="utf-8",
            newline="",
        )
        print(f"wrote {args.json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
