"""Merge human-typed Q&A answers from a review sheet back into a submission.

Q&A scoring requires all three of ``(video_id, frame_id in range, answer
match)`` -- ``backend/aic/scoring.py::rscore_qa``. ``aic_search.py --type qa``
exports a 100-slot submission with an empty ``answer_text`` column plus a
review sheet (``--review-out``) of the reviewable (real-keyframe) slots for a
human to fill in. This script folds the filled-in review sheet back into the
submission:

- An exact ``(query_id, video_id, frame_id)`` match in the review sheet uses
  that typed answer verbatim.
- Every other slot of the same query (unreviewed anchors, or interpolated
  frames from densify.py that were never reviewable to begin with) falls
  back to the most common answer a human typed for that query -- H1: an
  empty ``answer_text`` is a guaranteed 0, a plausible guess is not.
- ``--hedge-answers`` (default off -- strategy doc Q-02, not yet confirmed by
  BTC) cycles through the *distinct* answers typed for a query across its
  unmatched slots instead of always repeating the single most common one, in
  case a query has genuine ambiguity ("4 or 5 people").

``--query-manifest`` matters on a **mixed** pack. A BTC round is ~15 KIS / 4 Q&A
/ 1 TRAKE in one file, and a KIS row is *supposed* to carry an empty
``answer_text``. Without the manifest this script cannot tell "KIS, correctly
empty" from "Q&A, still blank", so ``--require-complete`` fires on every KIS
query and the operator's only exit is ``--no-require-complete`` -- which also
switches off the one check that catches a genuinely unanswered Q&A. Given the
manifest, only ``type: qa`` queries are held to the rule.

Usage:
    py scripts/aic_apply_answers.py submissions/qa.csv submissions/qa_review.csv \\
        -o submissions/qa_final.csv --query-manifest data/eval/query_manifest_btc.jsonl
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# See console.ensure_utf8_console's docstring: Windows console streams default
# to a legacy codepage that crashes on Vietnamese answer text — call before any
# print(), which here happens after the submission CSV is already written.
ensure_utf8_console()

from backend.aic.atomic_io import atomic_write_text  # noqa: E402
from backend.aic.submission import load_answers_aic_ranked_csv  # noqa: E402
from scripts.validate_submission import load_query_manifest  # noqa: E402

SUBMISSION_FIELDNAMES = ["query_id", "rank", "video_id", "frame_id", "answer_text"]


class IncompleteAnswersError(ValueError):
    """Raised before output when required Q&A answers are still incomplete."""

    def __init__(self, query_ids: list[str]) -> None:
        self.query_ids = sorted(query_ids)
        super().__init__(f"incomplete Q&A answers for queries: {self.query_ids}")


def load_review_answers(review_path: Path | str) -> dict[tuple[str, str, int], str]:
    """Non-empty typed answers, keyed by exact (query_id, video_id, frame_id)."""
    mapping: dict[tuple[str, str, int], str] = {}
    with open(review_path, encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            answer = (row.get("answer") or "").strip()
            if not answer:
                continue
            try:
                frame_id = int(row["frame_id"])
            except (KeyError, ValueError):
                continue
            mapping[(row["query_id"], row["video_id"], frame_id)] = answer
    return mapping


def _fallback_pools(
    review_map: dict[tuple[str, str, int], str],
) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Per-query (mode answer, distinct-answers-in-first-seen-order)."""
    counts: dict[str, Counter] = {}
    distinct: dict[str, list[str]] = {}
    for (query_id, _video_id, _frame_id), answer in review_map.items():
        counts.setdefault(query_id, Counter())[answer] += 1
        bucket = distinct.setdefault(query_id, [])
        if answer not in bucket:
            bucket.append(answer)
    mode = {qid: c.most_common(1)[0][0] for qid, c in counts.items()}
    return mode, distinct


def apply_answers(
    submission_path: Path | str,
    review_path: Path | str,
    output_path: Path | str,
    hedge_answers: bool = False,
    *,
    require_complete: bool = False,
    answer_required_ids: set[str] | None = None,
) -> tuple[Path, list[str]]:
    """Fold typed review answers into every slot; write output_path.

    Returns ``(output_path, empty_answer_query_ids)`` — the list of query_ids
    that still have at least one empty ``answer_text`` after propagation (a Q&A
    row with no answer is a guaranteed 0). The CLI turns a non-empty list into a
    failure under ``--require-complete``.

    ``answer_required_ids`` restricts that list to the queries that actually owe
    an answer (the ``type: qa`` rows of a manifest). ``None`` keeps the original
    behaviour of holding every query to the rule, which is right for a Q&A-only
    submission and wrong for a mixed one.
    """
    grouped = load_answers_aic_ranked_csv(submission_path)
    review_map = load_review_answers(review_path)
    mode_by_query, distinct_by_query = _fallback_pools(review_map)

    incomplete: set[str] = set()
    out_rows: list[dict[str, str]] = []
    for query_id, rows in grouped.items():
        pool = distinct_by_query.get(query_id, [])
        pool_idx = 0
        for row in rows:
            frame_id: int | None
            try:
                frame_id = int(row["frame_id"])
            except (KeyError, ValueError):
                frame_id = None  # TRAKE-shaped comma list -- not a QA row

            key = (query_id, row["video_id"], frame_id) if frame_id is not None else None
            if key is not None and key in review_map:
                answer = review_map[key]
            elif hedge_answers and pool:
                answer = pool[pool_idx % len(pool)]
                pool_idx += 1
            elif query_id in mode_by_query:
                answer = mode_by_query[query_id]
            else:
                answer = row.get("answer_text", "")

            owes_answer = answer_required_ids is None or query_id in answer_required_ids
            if owes_answer and not (answer or "").strip():
                incomplete.add(query_id)

            out_rows.append(
                {
                    "query_id": query_id,
                    "rank": row["rank"],
                    "video_id": row["video_id"],
                    "frame_id": row["frame_id"],
                    "answer_text": answer,
                }
            )

    incomplete_ids = sorted(incomplete)
    if require_complete and incomplete_ids:
        raise IncompleteAnswersError(incomplete_ids)

    output_path = Path(output_path)
    with atomic_write_text(output_path) as handle:
        writer = csv.DictWriter(handle, fieldnames=SUBMISSION_FIELDNAMES)
        writer.writeheader()
        writer.writerows(out_rows)
    return output_path, incomplete_ids


def main() -> None:
    parser = argparse.ArgumentParser(description="Fold reviewed Q&A answers into a submission")
    parser.add_argument(
        "submission", help="aic_ranked_csv submission (from aic_search.py --type qa)"
    )
    parser.add_argument("review", help="filled-in review sheet (from aic_search.py --review-out)")
    parser.add_argument("-o", "--output", default="submissions/aic_qa_final.csv")
    parser.add_argument(
        "--hedge-answers",
        action="store_true",
        help="cycle through distinct typed answers per query instead of always using the mode "
        "(default off -- strategy doc Q-02 not yet confirmed by BTC)",
    )
    parser.add_argument(
        "--require-complete",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="exit nonzero if any query still has an empty answer_text after "
        "propagation -- a Q&A row with no answer is a guaranteed 0 (default: on)",
    )
    parser.add_argument(
        "--query-manifest",
        default="",
        help="JSONL query manifest. On a mixed pack this is what tells KIS rows "
        "(correctly empty) apart from unanswered Q&A rows, so --require-complete "
        "stays usable instead of having to be switched off wholesale",
    )
    args = parser.parse_args()

    answer_required_ids: set[str] | None = None
    if args.query_manifest:
        manifest = load_query_manifest(args.query_manifest)
        answer_required_ids = {qid for qid, spec in manifest.items() if spec["type"] == "qa"}
        print(
            f"[aic_apply_answers] manifest {args.query_manifest}: "
            f"{len(answer_required_ids)}/{len(manifest)} query(ies) owe an answer"
        )

    try:
        out_path, incomplete = apply_answers(
            args.submission,
            args.review,
            args.output,
            args.hedge_answers,
            require_complete=args.require_complete,
            answer_required_ids=answer_required_ids,
        )
    except IncompleteAnswersError as exc:
        print(
            f"[aic_apply_answers] WARNING: {len(exc.query_ids)} query(ies) still have an "
            f"empty answer: {exc.query_ids[:10]}"
        )
        print("[aic_apply_answers] FAIL: incomplete Q&A answers (use --no-require-complete)")
        sys.exit(1)

    print(f"[aic_apply_answers] wrote {out_path}")
    if incomplete:
        print(
            f"[aic_apply_answers] WARNING: {len(incomplete)} query(ies) still have an "
            f"empty answer: {incomplete[:10]}"
        )


if __name__ == "__main__":
    main()
