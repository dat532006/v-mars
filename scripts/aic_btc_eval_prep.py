"""Turn the verified BTC-style query set into an aic_search queries file + GT.

``data/eval/queries_btc.jsonl`` holds realistic long Vietnamese BTC-style queries
(q101..) each with ``query_en``/``query_vi`` and a *verified* single-keyframe
ground truth ``{video_id, n, frame_idx, timestamp}``. Its ``type`` field
(counting/visual/event/ocr) describes the query *intent*, not the AIC answer
shape — every one is a frame-answer KIS query.

This emits two files the existing tooling already understands:
    - ``queries_btc_kis.jsonl``   : {id, query_en, query_vi, type:"kis"} for aic_search
    - ``gt_timestamps_btc.jsonl`` : {query_id, type:"kis", video_id, t, w} for aic_make_gt

Run aic_make_gt.py on the second to get the official frame-range ground truth,
using each video's real fps from map-keyframes (never assumed).

Usage:
    py scripts/aic_btc_eval_prep.py --half-width 2.0
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

DEFAULT_SRC = Path("data/eval/queries_btc.jsonl")


def main() -> None:
    parser = argparse.ArgumentParser(description="Prep BTC query set for eval")
    parser.add_argument("--src", default=str(DEFAULT_SRC))
    parser.add_argument("--queries-out", default="data/eval/queries_btc_kis.jsonl")
    parser.add_argument("--gt-timestamps-out", default="data/eval/gt_timestamps_btc.jsonl")
    parser.add_argument(
        "--half-width",
        type=float,
        default=2.0,
        help="GT tolerance half-width in seconds (matches the ~150-frame window "
        "of the original 10-query GT at ~30fps).",
    )
    args = parser.parse_args()

    src = Path(args.src)
    entries = [
        json.loads(line) for line in src.read_text(encoding="utf-8").splitlines() if line.strip()
    ]

    queries_rows: list[dict] = []
    gt_rows: list[dict] = []
    skipped: list[str] = []
    for entry in entries:
        qid = entry.get("id") or entry.get("query_id")
        gts = entry.get("ground_truth") or []
        if not qid or not gts or entry.get("ground_truth_status") != "verified":
            skipped.append(str(qid))
            continue
        gt = gts[0]
        queries_rows.append(
            {
                "id": qid,
                "query_en": entry.get("query_en", ""),
                "query_vi": entry.get("query_vi", ""),
                "type": "kis",
            }
        )
        gt_rows.append(
            {
                "query_id": qid,
                "type": "kis",
                "video_id": gt["video_id"],
                "t": float(gt["timestamp"]),
                "w": args.half_width,
            }
        )

    Path(args.queries_out).write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in queries_rows) + "\n", encoding="utf-8"
    )
    Path(args.gt_timestamps_out).write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in gt_rows) + "\n", encoding="utf-8"
    )
    print(f"[prep] {len(queries_rows)} queries -> {args.queries_out}")
    print(f"[prep] {len(gt_rows)} gt timestamps -> {args.gt_timestamps_out}")
    if skipped:
        print(f"[prep] skipped {len(skipped)} unverified/empty: {', '.join(skipped)}")


if __name__ == "__main__":
    main()
