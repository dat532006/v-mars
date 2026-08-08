"""Score an aic_ranked_csv submission against official-format AIC ground truth.

Prints R@1/5/20/50/100 per query and the mean Final Score using
``backend/aic/scoring.py`` (the R@k/Final formula is verified against the worked
example in the BTC rules PDF — tests/test_aic_scoring.py). This is our best
internal estimate, NOT the official leaderboard number: the Q&A answer matcher
is provisional (question Q-06) and the official submission/score platform is not
wired here (question Q-03).

The mean is taken over the **full ground-truth query set** — a query missing
from the submission scores 0, it does not silently drop out of the denominator.
``--require-full-coverage`` (default on) exits nonzero when the submission does
not cover every GT query.

Usage:
    py scripts/aic_eval.py submissions/sub.csv --gt data/eval/aic_ground_truth.jsonl
    py scripts/aic_eval.py submissions/sub.csv --matcher provisional
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# See console.ensure_utf8_console's docstring: Windows console streams default
# to a legacy codepage that crashes on Vietnamese query/answer text.
ensure_utf8_console()

from backend.aic.groundtruth import DEFAULT_GT_PATH, GroundTruthStore  # noqa: E402
from backend.aic.scoring import (  # noqa: E402
    RANK_THRESHOLDS,
    AnswerMatcher,
    KISAnswer,
    KISGroundTruth,
    QAAnswer,
    QAGroundTruth,
    TrakeAnswer,
    TrakeGroundTruth,
    exact_answer_matches,
    mean_final_score,
    provisional_answer_matches,
    rscore_kis,
    rscore_qa,
    rscore_trake,
    score_query,
)
from backend.aic.submission import load_answers_aic_ranked_csv  # noqa: E402

MATCHERS: dict[str, AnswerMatcher] = {
    "exact": exact_answer_matches,
    "provisional": provisional_answer_matches,
}


def _rscore_for_row(row: dict[str, str], entry, answer_matcher: AnswerMatcher) -> float:
    gt = entry.gt
    if isinstance(gt, KISGroundTruth):
        return rscore_kis(KISAnswer(row["video_id"], int(row["frame_id"])), gt)
    if isinstance(gt, QAGroundTruth):
        return rscore_qa(
            QAAnswer(row["video_id"], int(row["frame_id"]), row.get("answer_text", "")),
            gt,
            answer_matcher=answer_matcher,
        )
    if isinstance(gt, TrakeGroundTruth):
        frame_ids = tuple(int(x) for x in row["frame_id"].split(","))
        return rscore_trake(TrakeAnswer(row["video_id"], frame_ids), gt)
    raise TypeError(f"unsupported ground truth type: {type(gt)!r}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Score an AIC submission file")
    parser.add_argument("submission", help="aic_ranked_csv submission file")
    parser.add_argument("--gt", default=str(DEFAULT_GT_PATH), help="ground truth JSONL")
    parser.add_argument(
        "--matcher",
        choices=sorted(MATCHERS),
        default="exact",
        help="Q&A answer matcher: 'exact' (normalized equality) or 'provisional' "
        "(UNOFFICIAL loose number/synonym/EN-VI). Default: exact.",
    )
    parser.add_argument(
        "--require-full-coverage",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="exit nonzero when the submission does not cover every GT query (default: on)",
    )
    args = parser.parse_args()

    answer_matcher = MATCHERS[args.matcher]
    if args.matcher != "exact":
        print(f"[aic_eval] UNOFFICIAL — using '{args.matcher}' Q&A matcher (BTC Q-06 unresolved)")

    gt_store = GroundTruthStore.load(args.gt)
    grouped = load_answers_aic_ranked_csv(args.submission)

    # A submitted query_id with no ground truth is a real error (typo, stale
    # file, wrong GT), not a silent skip — the submission would score 0 for it
    # officially and we cannot verify it here.
    unknown_qids = [qid for qid in grouped if qid not in gt_store]
    if unknown_qids:
        print(
            f"[aic_eval] ERROR: {len(unknown_qids)} submitted query_id(s) have no "
            f"ground truth: {unknown_qids[:10]}"
        )
        sys.exit(1)

    # Score the FULL ground-truth set. A GT query missing from the submission
    # scores 0 (empty rscores) — it must stay in the denominator (P0-01).
    results = []
    covered = 0
    for query_id, entry in gt_store.items():
        rows = grouped.get(query_id, [])
        if rows:
            covered += 1
        rscores = [_rscore_for_row(row, entry, answer_matcher) for row in rows]
        result = score_query(query_id, entry.query_type, rscores)
        results.append(result)
        r_at_str = " ".join(f"R@{k}={result.r_at_k[k]:.2f}" for k in RANK_THRESHOLDS)
        marker = "" if rows else "  [MISSING -> 0]"
        print(
            f"{query_id:12s} [{entry.query_type:5s}] {r_at_str}  Final={result.final:.3f}{marker}"
        )

    if not results:
        print("[aic_eval] no ground-truth queries (check --gt path)")
        sys.exit(1)

    total = len(results)
    print("-" * 60)
    print(f"Coverage: {covered}/{total} GT queries have a submission")
    print(f"Mean Final Score: {mean_final_score(results):.4f}")
    if args.matcher != "exact":
        print("[aic_eval] NOTE: score is UNOFFICIAL (provisional Q&A matcher)")

    if args.require_full_coverage and covered < total:
        print(f"[aic_eval] FAIL: {total - covered} GT query(ies) missing from submission")
        sys.exit(2)


if __name__ == "__main__":
    main()
