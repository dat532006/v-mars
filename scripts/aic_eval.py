"""Score an aic_ranked_csv submission against official-format AIC ground truth.

Prints the exact metric the round is decided on: R@1/5/20/50/100 per query
and the mean Final Score, using ``backend/aic/scoring.py`` — the same code
verified against the 8 worked examples in the BTC rules PDF
(tests/test_aic_scoring.py).

Usage:
    py scripts/aic_eval.py submissions/sub.csv --gt data/eval/aic_ground_truth.jsonl
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.groundtruth import DEFAULT_GT_PATH, GroundTruthStore  # noqa: E402
from backend.aic.scoring import (  # noqa: E402
    RANK_THRESHOLDS,
    KISAnswer,
    KISGroundTruth,
    QAAnswer,
    QAGroundTruth,
    TrakeAnswer,
    TrakeGroundTruth,
    mean_final_score,
    rscore_kis,
    rscore_qa,
    rscore_trake,
    score_query,
)
from backend.aic.submission import load_answers_aic_ranked_csv  # noqa: E402


def _rscore_for_row(row: dict[str, str], entry) -> float:
    gt = entry.gt
    if isinstance(gt, KISGroundTruth):
        return rscore_kis(KISAnswer(row["video_id"], int(row["frame_id"])), gt)
    if isinstance(gt, QAGroundTruth):
        return rscore_qa(
            QAAnswer(row["video_id"], int(row["frame_id"]), row.get("answer_text", "")), gt
        )
    if isinstance(gt, TrakeGroundTruth):
        frame_ids = tuple(int(x) for x in row["frame_id"].split(","))
        return rscore_trake(TrakeAnswer(row["video_id"], frame_ids), gt)
    raise TypeError(f"unsupported ground truth type: {type(gt)!r}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Score an AIC submission file")
    parser.add_argument("submission", help="aic_ranked_csv submission file")
    parser.add_argument("--gt", default=str(DEFAULT_GT_PATH), help="ground truth JSONL")
    args = parser.parse_args()

    gt_store = GroundTruthStore.load(args.gt)
    grouped = load_answers_aic_ranked_csv(args.submission)

    missing_gt = [qid for qid in grouped if qid not in gt_store]
    if missing_gt:
        print(f"[aic_eval] WARNING: {len(missing_gt)} query_id(s) have no ground truth, skipped")

    results = []
    for query_id, rows in grouped.items():
        entry = gt_store.get(query_id)
        if entry is None:
            continue
        rscores = [_rscore_for_row(row, entry) for row in rows]
        result = score_query(query_id, entry.query_type, rscores)
        results.append(result)
        r_at_str = " ".join(f"R@{k}={result.r_at_k[k]:.2f}" for k in RANK_THRESHOLDS)
        print(f"{query_id:12s} [{entry.query_type:5s}] {r_at_str}  Final={result.final:.3f}")

    if not results:
        print("[aic_eval] no scoreable queries (check --gt path and query_id overlap)")
        sys.exit(1)

    print("-" * 60)
    print(f"Queries scored: {len(results)}")
    print(f"Mean Final Score: {mean_final_score(results):.4f}")


if __name__ == "__main__":
    main()
