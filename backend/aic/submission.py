"""Submission export — behind an adapter, because the exact Codabench file
format is not yet confirmed by BTC (strategy doc Q-03).

The internal representation (query_id, ranked list of answers) is adapter-
agnostic. ``aic_ranked_csv`` is the only adapter implemented now — one row per
submitted slot, explicit ``rank`` column (1-indexed) so the R@k tiering is
unambiguous on read-back, regardless of what the final Codabench column names
turn out to be. Swapping in the real adapter later is a new function behind
the same ``export_answers_*`` naming, not a rewrite of the callers.

Deliberately named ``aic_ranked_csv``, not ``generic_csv`` — the pre-existing
``scripts/validate_submission.py`` / ``backend/services/submission_service.py``
already use ``generic_csv`` for a *different* shape (one row per query, no
rank column) backing the interactive-round single-answer workflow. Reusing
the name across two incompatible schemas would be a standing trap for anyone
wiring up a validator or CLI flag later.
"""

from __future__ import annotations

import csv
from pathlib import Path

from backend.aic.atomic_io import atomic_write_text
from backend.aic.scoring import KISAnswer, QAAnswer, TrakeAnswer

Answer = KISAnswer | QAAnswer | TrakeAnswer

MAX_SLOTS_PER_QUERY = 100


def _answer_row(rank: int, answer: Answer) -> dict[str, str]:
    if isinstance(answer, KISAnswer):
        return {
            "rank": str(rank),
            "video_id": answer.video_id,
            "frame_id": str(answer.frame_id),
            "answer_text": "",
        }
    if isinstance(answer, QAAnswer):
        return {
            "rank": str(rank),
            "video_id": answer.video_id,
            "frame_id": str(answer.frame_id),
            "answer_text": answer.answer,
        }
    if isinstance(answer, TrakeAnswer):
        return {
            "rank": str(rank),
            "video_id": answer.video_id,
            "frame_id": ",".join(str(f) for f in answer.frame_ids),
            "answer_text": "",
        }
    raise TypeError(f"unsupported answer type: {type(answer)!r}")


def _validate_answers(query_answers: dict[str, list[Answer]]) -> None:
    """Validate the complete payload before creating an output artifact."""
    supported = (KISAnswer, QAAnswer, TrakeAnswer)
    for query_id, answers in query_answers.items():
        if len(answers) > MAX_SLOTS_PER_QUERY:
            raise ValueError(
                f"{query_id}: {len(answers)} answers exceeds the {MAX_SLOTS_PER_QUERY}-slot ceiling"
            )
        for answer in answers:
            if not isinstance(answer, supported):
                raise TypeError(f"unsupported answer type: {type(answer)!r}")


def export_answers_aic_ranked_csv(
    query_answers: dict[str, list[Answer]],
    output_path: Path | str,
) -> Path:
    """Write ranked answers for every query to a single CSV: aic_ranked_csv adapter.

    One row per submitted slot: ``query_id, rank, video_id, frame_id, answer_text``.
    ``rank`` is 1-indexed submission order (rank 1 = the answer we believe most).
    Enforces the 100-slot-per-query ceiling (rules 2.2: "tối đa 100 câu trả lời").
    """
    _validate_answers(query_answers)
    output_path = Path(output_path)

    with atomic_write_text(output_path) as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["query_id", "rank", "video_id", "frame_id", "answer_text"]
        )
        writer.writeheader()
        for query_id, answers in query_answers.items():
            for rank, answer in enumerate(answers, start=1):
                row = _answer_row(rank, answer)
                writer.writerow({"query_id": query_id, **row})
    return output_path


def load_answers_aic_ranked_csv(path: Path | str) -> dict[str, list[dict[str, str]]]:
    """Read back an aic_ranked_csv submission, grouped by query_id in rank order."""
    path = Path(path)
    grouped: dict[str, list[dict[str, str]]] = {}
    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            grouped.setdefault(row["query_id"], []).append(row)
    for rows in grouped.values():
        rows.sort(key=lambda r: int(r["rank"]))
    return grouped
