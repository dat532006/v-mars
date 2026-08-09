"""Official AIC 2026 preliminary-round scorer.

Implements the exact contract from the BTC rules PDF (``Thong tin vong So
tuyen AIC2026``, sections 2.1 and 2.2). Pure Python, no third-party deps, so
it can be imported anywhere (tests, benchmark, CLI) without pulling numpy/torch.

Query types
-----------
- **Textual KIS**  answer ``(video_id, frame_id)``;
  ``R = I(video == GT_video AND frame_id in [s, e])``.
- **Q&A**          answer ``(video_id, frame_id, answer)``;
  ``R = I(video == GT_video AND frame_id in [s, e] AND answer ~= GT_answer)``.
- **TRAKE**        answer ``(video_id, frame_id_1..N)``;
  wrong video -> 0 immediately; else ``R = (1/N) * sum_j I(frame_id_j in [s_j, e_j])``.

Final score
-----------
``R@k = max R-Score over the first k answers`` for ``k in {1, 5, 20, 50, 100}``;
``Final Score = mean(R@k)``. This is verified against the worked example in the
PDF (r1=0.5, r3=0.8, r15=0.6 -> 0.74) in ``tests/test_aic_scoring.py``.

Frame ranges ``[s, e]`` are **inclusive** on both ends, matching every example
in the rules (e.g. ``[500, 510]`` accepts 505; ``[95, 105]`` accepts 101 and 105).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field

# Official ranking thresholds for R@k (rules section 2.2).
RANK_THRESHOLDS: tuple[int, ...] = (1, 5, 20, 50, 100)

# A frame range is an inclusive [start, end] pair of original-video frame indices.
FrameRange = tuple[int, int]


# --------------------------------------------------------------------------- #
# Answer matching for Q&A
# --------------------------------------------------------------------------- #
def normalize_answer(text: str) -> str:
    """Normalize a Q&A answer for comparison.

    Lowercase, strip, collapse internal whitespace, and drop surrounding
    punctuation. Vietnamese diacritics are preserved (``"màu xanh"`` must stay
    distinct from ``"mau xanh"`` only if a stricter matcher is plugged in; the
    default keeps them). This is deliberately conservative — the semantic
    matcher is a hook (see ``AnswerMatcher``) so a smarter comparator (number
    words, synonyms, EN/VI) can be supplied without touching the scorer.
    """
    text = unicodedata.normalize("NFC", text or "")
    text = text.strip().lower()
    text = re.sub(r"\s+", " ", text)
    text = text.strip(".,;:!?\"'()[]{}")
    return text


AnswerMatcher = Callable[[str, Sequence[str]], bool]


def exact_answer_matches(submitted: str, accepted: Sequence[str]) -> bool:
    """Default matcher: **normalized equality** against any accepted answer.

    This is NOT semantic. It lowercases, trims, collapses whitespace and strips
    surrounding punctuation (``normalize_answer``), nothing more — ``"two"`` does
    not match ``"2"``, ``"hai"`` does not match ``"2"``. The official BTC Q&A
    matcher is unknown (question Q-06); until it is confirmed, callers that want
    number/synonym/EN-VI tolerance must pass ``provisional_answer_matches`` and
    label the result UNOFFICIAL. See ``AnswerMatcher`` for the injection hook.
    """
    norm = normalize_answer(submitted)
    return any(norm == normalize_answer(gt) for gt in accepted)


# Backwards-compatible alias (old name implied "semantic" but was exact).
default_answer_matches = exact_answer_matches


# Digit <-> word, English and Vietnamese, for the provisional matcher only.
_NUMBER_WORDS: dict[str, str] = {
    "zero": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
    "khong": "0",
    "mot": "1",
    "hai": "2",
    "ba": "3",
    "bon": "4",
    "nam": "5",
    "sau": "6",
    "bay": "7",
    "tam": "8",
    "chin": "9",
    "muoi": "10",
}
# yes/no across both languages, normalized to a canonical token.
_BOOL_WORDS: dict[str, str] = {
    "yes": "yes",
    "no": "no",
    "true": "yes",
    "false": "no",
    "co": "yes",
    "khong": "no",
    "dung": "yes",
    "sai": "no",
}


def _strip_diacritics(text: str) -> str:
    """Fold Vietnamese diacritics to ASCII (``màu`` -> ``mau``) for loose matching."""
    decomposed = unicodedata.normalize("NFD", text)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    return stripped.replace("đ", "d").replace("Đ", "D")


def _canonical_token(text: str) -> str:
    """Map one normalized answer to a canonical form for provisional matching."""
    norm = _strip_diacritics(normalize_answer(text))
    if norm in _NUMBER_WORDS:
        return _NUMBER_WORDS[norm]
    if norm in _BOOL_WORDS:
        return _BOOL_WORDS[norm]
    return norm


def provisional_answer_matches(submitted: str, accepted: Sequence[str]) -> bool:
    """UNOFFICIAL loose matcher: number word<->digit, EN/VI, diacritic-folded.

    A best-effort stand-in for the (unknown) official BTC Q&A comparator so
    tuning/estimates are less pessimistic than pure equality. It must never be
    presented as the official score — callers surface an UNOFFICIAL label.
    Falls back to exact normalized equality first, so it can only ever accept
    MORE than ``exact_answer_matches``, never fewer.
    """
    if exact_answer_matches(submitted, accepted):
        return True
    sub = _canonical_token(submitted)
    return any(sub == _canonical_token(gt) for gt in accepted)


# --------------------------------------------------------------------------- #
# Ground truth
# --------------------------------------------------------------------------- #
def _in_any_range(frame_id: int, ranges: Sequence[FrameRange]) -> bool:
    return any(s <= frame_id <= e for s, e in ranges)


@dataclass(frozen=True)
class KISGroundTruth:
    """Ground truth for a Textual KIS query.

    ``ranges`` is a list of inclusive ``[s, e]`` frame ranges in the *original
    video* frame index space. A submission matches if its frame falls in any
    range (the rules define a single ``[s, e]``; a list is a safe superset that
    reduces to the single-range case and lets us encode multi-segment answers).
    """

    video_id: str
    ranges: tuple[FrameRange, ...]


@dataclass(frozen=True)
class QAGroundTruth:
    """Ground truth for a Q&A query: KIS constraints + accepted answers."""

    video_id: str
    ranges: tuple[FrameRange, ...]
    accepted_answers: tuple[str, ...]


@dataclass(frozen=True)
class TrakeGroundTruth:
    """Ground truth for a TRAKE query: one inclusive range per event moment."""

    video_id: str
    event_ranges: tuple[FrameRange, ...]

    @property
    def n_events(self) -> int:
        return len(self.event_ranges)


# --------------------------------------------------------------------------- #
# Submitted answers
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class KISAnswer:
    video_id: str
    frame_id: int


@dataclass(frozen=True)
class QAAnswer:
    video_id: str
    frame_id: int
    answer: str


@dataclass(frozen=True)
class TrakeAnswer:
    video_id: str
    frame_ids: tuple[int, ...]


# --------------------------------------------------------------------------- #
# R-Score per answer
# --------------------------------------------------------------------------- #
def rscore_kis(answer: KISAnswer, gt: KISGroundTruth) -> float:
    """R-Score for one KIS answer: 1.0 iff video matches and frame in range."""
    if answer.video_id != gt.video_id:
        return 0.0
    return 1.0 if _in_any_range(answer.frame_id, gt.ranges) else 0.0


def rscore_qa(
    answer: QAAnswer,
    gt: QAGroundTruth,
    answer_matcher: AnswerMatcher = default_answer_matches,
) -> float:
    """R-Score for one Q&A answer: needs video, frame range, AND answer."""
    if answer.video_id != gt.video_id:
        return 0.0
    if not _in_any_range(answer.frame_id, gt.ranges):
        return 0.0
    return 1.0 if answer_matcher(answer.answer, gt.accepted_answers) else 0.0


def rscore_trake(answer: TrakeAnswer, gt: TrakeGroundTruth) -> float:
    """R-Score for one TRAKE answer.

    Wrong video -> 0 immediately (rules: prerequisite condition). Otherwise the
    fraction of the N event moments whose submitted frame lands in its range.
    N is taken from the ground truth; a submission with too few frames scores
    the missing moments as misses (index-aligned, moment j uses frame j).
    """
    if answer.video_id != gt.video_id:
        return 0.0
    n = gt.n_events
    if n == 0:
        return 0.0
    hits = 0
    for j, (s, e) in enumerate(gt.event_ranges):
        if j < len(answer.frame_ids) and s <= answer.frame_ids[j] <= e:
            hits += 1
    return hits / n


# --------------------------------------------------------------------------- #
# R@k and Final Score
# --------------------------------------------------------------------------- #
def r_at_k(rscores: Sequence[float], k: int) -> float:
    """Best R-Score among the first ``k`` ranked answers (rules 2.2)."""
    if k <= 0 or not rscores:
        return 0.0
    return max(rscores[:k], default=0.0)


def final_score(
    rscores: Sequence[float],
    thresholds: Sequence[int] = RANK_THRESHOLDS,
) -> float:
    """Final Score = mean of R@k over the official thresholds.

    ``rscores`` must already be in submission (rank) order: index 0 is the
    answer the team ranked first.
    """
    if not thresholds:
        return 0.0
    return sum(r_at_k(rscores, k) for k in thresholds) / len(thresholds)


@dataclass
class QueryResult:
    """Scored result for one query, with the per-rank breakdown kept for reports."""

    query_id: str
    query_type: str
    rscores: list[float] = field(default_factory=list)
    r_at_k: dict[int, float] = field(default_factory=dict)
    final: float = 0.0


def score_query(
    query_id: str,
    query_type: str,
    rscores: Sequence[float],
    thresholds: Sequence[int] = RANK_THRESHOLDS,
) -> QueryResult:
    """Bundle R@k and Final Score for one query from its ranked R-Scores."""
    per_k = {k: r_at_k(rscores, k) for k in thresholds}
    return QueryResult(
        query_id=query_id,
        query_type=query_type,
        rscores=list(rscores),
        r_at_k=per_k,
        final=(sum(per_k.values()) / len(per_k)) if per_k else 0.0,
    )


def mean_final_score(results: Sequence[QueryResult]) -> float:
    """Mean Final Score across queries — the number that decides the round."""
    if not results:
        return 0.0
    return sum(r.final for r in results) / len(results)
