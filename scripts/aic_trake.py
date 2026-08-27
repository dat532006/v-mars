"""TRAKE query -> 100-slot submission CSV, end to end, on CPU.

Implements the two-stage pipeline from the strategy doc §6.3 / plan A2:

Stage 1 — video selection (sai video = 0 tuyệt đối, nên dồn trọng số vào đây):
    1. Encode all N event descriptions -> (N, 512), one matmul against the
       whole corpus gives every keyframe's score against every event.
    2. Cheap prefilter: rank videos by Σ_j max_i score(i, j) (order-agnostic)
       and keep the top ``--stage1-videos``.
    3. Exact re-rank via a temporal-order DP: TRAKE's events happen in
       sequence, so a video that matches all N events out of order is not a
       real match. ``dp[j][i] = score[i][j] + max(dp[j-1][i'] for i' < i)``
       finds the best strictly-increasing index path, run with prefix-max so
       it's O(N*K) per video instead of O(N*K^2).

Stage 2 — per-event candidates, windowed by the winning video's DP path
    (event j's candidates must lie strictly between the path index of event
    j-1 and event j+1 — this is what keeps stage 2 from picking, say, an
    event-3-shaped frame from *before* event 1's chosen frame). Depths follow
    ``backend.aic.trake.depth_plan`` (unchanged, already tested); the
    Cartesian-hedge/Hamming-ordering logic is reused verbatim from
    ``build_trake_answers``.

Leftover slots (e.g. depth_plan(4) = 81 of 100) are filled by repeating stage
2 for the second-ranked video (``--hedge-second-video``, default on) — a free
bet on "we got the right general event but ranked the wrong video," which
costs nothing since those slots would otherwise sit empty. ``--hedge-videos``
extends that bet past rank 2, and ``--min-slots-per-video`` reserves slots so
the lower ranks are actually reached; both default to today's behaviour. They
matter because stage 1 can find the right video and still lose it: on r1q04
the DP re-rank puts ``L26_V194`` at rank 3, which no ``--stage1-videos`` value
can rescue, since only the served videos ever produce a row.

Usage (batch, one JSON object per line with "id"/"events" or
"events_en"/"events_vi", each a list of N per-moment descriptions in order):
    py scripts/aic_trake.py data/eval/trake_sample.jsonl -o submissions/trake.csv

Usage (ad hoc, one query):
    py scripts/aic_trake.py --query-id t1 --event "..." --event "..." --event "..."
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Iterable
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.console import ensure_utf8_console  # noqa: E402

# See console.ensure_utf8_console's docstring: Windows console streams default
# to a legacy codepage that crashes on Vietnamese query/CLIP text, *after* the
# submission CSV has already been written — call this before any print(). This
# module's --help is Vietnamese too, so the crash lands before any work at all.
ensure_utf8_console()

from backend.aic.corpus import DEFAULT_CORPUS_DIR, Corpus, CorpusRow, load_corpus  # noqa: E402
from backend.aic.densify import NeighborSpans, densify_candidates  # noqa: E402
from backend.aic.encoder import (  # noqa: E402
    ClipTextEncoder,
    MultilingualClipTextEncoder,
    SiglipTextEncoder,
)
from backend.aic.lexical import tokenize  # noqa: E402
from backend.aic.media_info import DEFAULT_MEDIA_INFO_DIR, MediaInfoStore  # noqa: E402
from backend.aic.query_lang import (  # noqa: E402
    event_texts,
    query_texts,
    summarize_query_languages,
)
from backend.aic.retrieval import (  # noqa: E402
    DEFAULT_LEXICAL_MODE,
    METADATA_BOOST_WEIGHT,
    Candidate,
    metadata_boost,
)
from backend.aic.scoring import TrakeAnswer  # noqa: E402
from backend.aic.service import build_encoder, require_vietnamese_capable  # noqa: E402
from backend.aic.submission import export_answers_aic_ranked_csv  # noqa: E402
from backend.aic.trake import RANKING_STRATEGIES, build_trake_answers, depth_plan  # noqa: E402

DEFAULT_STAGE1_VIDEOS = 50
MAX_SLOTS = 100

#: How many stage-1 videos may put answers in the 100 slots. 2 = the winner
#: plus the long-standing second-video hedge; the default keeps that exactly.
DEFAULT_HEDGE_VIDEOS = 2

#: RRF constant. 20 measured best of {10, 20, 30, 60} on the two TRAKE queries
#: with a known video; the curve is flat enough that the choice barely matters
#: (r1q18 lands 6-7 across all four).
DEFAULT_RRF_K = 20

#: How loudly the visual channel votes in RRF. 1.0 = one vote each, which moved
#: the served set on 5/5 of the untargeted TRAKE queries; 3.0 confines the
#: lexical channels to breaking near-ties and moved 0/5. Defaulting to 1.0 would
#: be tuning on n=2, so the flag defaults to the conservative end.
DEFAULT_RRF_VISION_WEIGHT = 3.0

#: Any tower ``build_encoder`` can hand back. This used to be spelled
#: ``ClipTextEncoder`` because the script constructed that one class directly;
#: since Plan32 §1.3 the tower follows --encoder/--corpus-dir, so the annotation
#: has to admit the SigLIP2 and multilingual towers too.
TextEncoder = ClipTextEncoder | MultilingualClipTextEncoder | SiglipTextEncoder


def group_rows_by_video(corpus: Corpus) -> dict[str, list[CorpusRow]]:
    """Group corpus rows by video_id, each list sorted by keyframe ordinal ``n``."""
    by_video: dict[str, list[CorpusRow]] = {}
    for row in corpus.rows:
        by_video.setdefault(row.video_id, []).append(row)
    for rows in by_video.values():
        rows.sort(key=lambda r: r.n)
    return by_video


def dp_align(event_scores: np.ndarray) -> tuple[float, list[int]]:
    """Best strictly-increasing per-event index path through one video's keyframes.

    ``event_scores`` is ``(K, N)``: row i is keyframe i's score against each
    of the N events, keyframes already in temporal order. Returns
    ``(best_total_score, path)`` where ``path[j]`` is the chosen keyframe
    index for event j and ``path`` is strictly increasing. If ``K < N`` no
    valid path exists and ``best_total_score`` is ``-inf``.
    """
    k, n = event_scores.shape
    neg = float("-inf")
    dp = [[neg] * k for _ in range(n)]
    back = [[-1] * k for _ in range(n)]

    for i in range(k):
        dp[0][i] = float(event_scores[i, 0])

    for j in range(1, n):
        best_val = neg
        best_idx = -1
        for i in range(k):
            if i > 0 and dp[j - 1][i - 1] > best_val:
                best_val = dp[j - 1][i - 1]
                best_idx = i - 1
            if best_idx == -1:
                continue
            dp[j][i] = float(event_scores[i, j]) + best_val
            back[j][i] = best_idx

    best_i = max(range(k), key=lambda i: dp[n - 1][i])
    best_score = dp[n - 1][best_i]
    if best_score == neg:
        return neg, []

    path = [0] * n
    path[n - 1] = best_i
    for j in range(n - 1, 0, -1):
        path[j - 1] = back[j][path[j]]
    return best_score, path


def metadata_prior(
    media: MediaInfoStore,
    video_ids: Iterable[str],
    lexical_text: str,
    mode: str = DEFAULT_LEXICAL_MODE,
) -> dict[str, float]:
    """BM25 of the query's **Vietnamese** text against each video's BTC metadata.

    Same channel ``retrieval.search_candidates`` already gives KIS, exposed
    per-video so TRAKE stage 1 can use it too. Values are in ``[0, 1]``.

    The text must be Vietnamese. BTC's ``media-info`` titles/descriptions are
    Vietnamese, so scoring the machine-translated ``events_en`` against them
    does not merely fail to help, it actively misleads: measured on the two
    BTC TRAKE queries whose video is known, ``events_en`` ranks the target
    328/873 (r1q18) and 794/873 (r1q04) — worse than chance — because the only
    tokens that survive translation are ones like "the"/"moment" that match
    the L21 news boilerplate. The same queries' Vietnamese text ranks them
    4/873 and 29/873. This is why ``run_trake_query`` takes ``lexical_text``
    separately from ``events`` instead of reusing the event strings.
    """
    tokens = set(tokenize(lexical_text))
    if not tokens:
        return {}
    return {vid: metadata_boost(tokens, media, vid, mode=mode) for vid in video_ids}


def _rrf_fuse(
    dp_ranked: list[tuple[str, float, list[int]]],
    channels: list[dict[str, float]],
    k: int,
    vision_weight: float,
) -> list[tuple[str, float, list[int]]]:
    """Reciprocal-rank fusion of the DP ordering with lexical channels.

    Rank fusion is here because the additive prior measurably could not do the
    job: swept 0.0 -> 2.0 it moves ``r1q18``'s target 129 -> 14 and breaks
    ``r1q04`` (3 -> 6) on the way. The two channels are a sum of cosines and a
    BM25 score; no single multiplier puts them on one scale. RRF throws the
    scales away and keeps only the orderings.

    ``vision_weight`` buys back the veto that discarding the scores gives up:
    at 1.0 a lexical channel can outvote the visual one, at 3.0 it can only
    break near-ties. Measured blast radius on the five TRAKE queries with no
    known target: 5/5 served sets change at 1.0, 0/5 at 3.0.

    The DP score is kept as the tiebreaker inside a fused score so the ordering
    stays total.
    """
    order = {video_id: i + 1 for i, (video_id, _s, _p) in enumerate(dp_ranked)}
    channel_ranks: list[dict[str, int]] = []
    for channel in channels:
        ordered = sorted(order, key=lambda v: -channel.get(v, 0.0))
        channel_ranks.append({v: i + 1 for i, v in enumerate(ordered)})

    fused: list[tuple[str, float, list[int]]] = []
    for video_id, score, path in dp_ranked:
        value = vision_weight / (k + order[video_id])
        for ranks in channel_ranks:
            value += 1.0 / (k + ranks[video_id])
        fused.append((video_id, value, path))
    fused.sort(key=lambda t: t[1], reverse=True)
    return fused


def rank_candidate_videos(
    scores_all: np.ndarray,
    by_video: dict[str, list[CorpusRow]],
    n_events: int,
    stage1_videos: int,
    prior: dict[str, float] | None = None,
    prior_weight: float = 0.0,
    fusion: str = "additive",
    rrf_channels: list[dict[str, float]] | None = None,
    rrf_k: int = DEFAULT_RRF_K,
    rrf_vision_weight: float = DEFAULT_RRF_VISION_WEIGHT,
) -> list[tuple[str, float, list[int]]]:
    """Stage-1 prefilter + stage-1b exact DP re-rank.

    Returns ``(video_id, dp_score, dp_path)`` sorted best-first, limited to
    videos with a valid path (dp_score finite). ``dp_path`` indexes into that
    video's own row list from ``by_video`` (already sorted by ``n``).

    ``prior`` is an optional per-video score in ``[0, 1]`` (see
    ``metadata_prior``) folded into *both* the cheap prefilter and the DP
    re-rank as ``n_events * prior_weight * prior[video]``. Three properties
    matter:

    * **Both stages, or neither.** Boosting only the prefilter would surface
      the video into the top-``stage1_videos`` window and then let the DP drop
      it again — no net effect on what gets served.
    * **Scaled by ``n_events``.** Both stage-1 scores are a *sum over events*
      of a cosine, while KIS boosts a *single* cosine by
      ``METADATA_BOOST_WEIGHT``. Multiplying by ``n_events`` keeps
      ``prior_weight`` on the same per-event scale as the KIS knob, so the two
      channels stay comparable across query types.
    * **Constant per video**, so it shifts videos against each other without
      changing which frame path the DP picks inside any one video.

    ``prior_weight=0.0`` (the default) is a no-op and leaves every existing
    result byte-identical.

    ``fusion="rrf"`` replaces the additive step with reciprocal-rank fusion over
    ``rrf_channels`` (see ``_rrf_fuse``); ``fusion="additive"`` (the default)
    ignores those arguments entirely.
    """
    prior = prior or {}
    offset = (
        {vid: n_events * prior_weight * value for vid, value in prior.items()}
        if prior_weight
        else {}
    )

    quick_scores: list[tuple[str, float]] = []
    for video_id, rows in by_video.items():
        if len(rows) < n_events:
            continue  # cannot possibly host a strictly-increasing N-path
        idx = [r.row for r in rows]
        sub = scores_all[idx, :]
        quick_scores.append((video_id, float(sub.max(axis=0).sum()) + offset.get(video_id, 0.0)))

    quick_scores.sort(key=lambda t: t[1], reverse=True)
    top_videos = quick_scores[:stage1_videos]

    ranked: list[tuple[str, float, list[int]]] = []
    for video_id, _ in top_videos:
        rows = by_video[video_id]
        idx = [r.row for r in rows]
        sub = scores_all[idx, :]
        dp_score, path = dp_align(sub)
        if dp_score == float("-inf"):
            continue
        ranked.append((video_id, dp_score + offset.get(video_id, 0.0), path))

    ranked.sort(key=lambda t: t[1], reverse=True)
    if fusion == "rrf" and rrf_channels:
        ranked = _rrf_fuse(ranked, rrf_channels, rrf_k, rrf_vision_weight)
    return ranked


def stage2_event_candidates(
    rows: list[CorpusRow],
    sub_scores: np.ndarray,
    path: list[int],
    spans: NeighborSpans | None = None,
    density: int = 1,
) -> list[list[Candidate]]:
    """Build ranked per-event candidate lists, windowed by the DP path.

    Event j's window is ``(path[j-1], path[j+1])`` exclusive at both ends
    (the full video at the edges) — frames must fall strictly between the
    neighboring events' chosen anchors to respect the sequence.

    ``density > 1`` (needs ``spans``) expands each windowed keyframe into up to
    ``density`` interpolated frame_ids via ``densify.densify_candidates`` before
    the depth cut, so a narrow event window has a chance of landing a frame_id
    inside it even where BTC's keyframes are sparse. Interpolated ids are not
    shipped keyframes (Q-05), so this stays opt-in — see the CLI ``--density``.
    Enough extra candidates are kept before the cut (``depth * density``) that
    the densified frames are not truncated away by the same-depth slice.
    """
    n_events = len(path)
    k = len(rows)
    depths = depth_plan(n_events, MAX_SLOTS)

    event_candidates: list[list[Candidate]] = []
    for j in range(n_events):
        lo = path[j - 1] + 1 if j > 0 else 0
        hi = path[j + 1] - 1 if j < n_events - 1 else k - 1
        window = list(range(lo, hi + 1))
        window.sort(key=lambda i: sub_scores[i, j], reverse=True)
        keep = min(depths[j] * max(density, 1), len(window))
        cands = [Candidate(row=rows[i], score=float(sub_scores[i, j])) for i in window[:keep]]
        if density > 1 and spans is not None:
            cands = densify_candidates(cands, spans, density)
        event_candidates.append(cands)
    return event_candidates


def slot_budget(
    index: int,
    n_videos: int,
    used: int,
    min_slots_per_video: int,
    max_slots: int = MAX_SLOTS,
) -> int:
    """How many of the remaining slots the video at ``index`` may take.

    Greedy with rollover — a video that cannot fill its share leaves the rest
    to the next one — minus a reserve so the videos still to come cannot be
    starved. With ``min_slots_per_video=0`` the reserve is nil and the top
    video keeps taking everything it can, which is exactly the behaviour this
    generalises: at the default ``--hedge-videos 2 --min-slots-per-video 0``
    the output is byte-identical to the primary+hedge code it replaces
    (verified: ``runs/trake_regress.csv`` == ``runs/trake_so400m.csv``, md5
    ad3f2708).

    A non-zero reserve is not free. ``build_trake_answers`` re-runs
    ``depth_plan`` on whatever ``max_total`` it is given, so a smaller budget
    changes the *order* the top video's tuples are emitted in, not just how
    many survive.

    The reserve exists because a starving hedge is not hypothetical:
    ``--density 3`` inflates the primary's candidate pool enough to fill all
    100 slots on every measured query, which silently deleted the second-video
    hedge (``runs/trake_dense.csv``: one video per query, against two at
    ``--density 1``).
    """
    reserve = min_slots_per_video * (n_videos - index - 1)
    return max(0, max_slots - used - reserve)


def run_trake_query(
    events: list[str],
    encoder: TextEncoder,
    corpus: Corpus,
    by_video: dict[str, list[CorpusRow]],
    stage1_videos: int = DEFAULT_STAGE1_VIDEOS,
    hedge_second_video: bool = True,
    ranking: str = "hamming",
    spans: NeighborSpans | None = None,
    density: int = 1,
    hedge_videos: int = DEFAULT_HEDGE_VIDEOS,
    min_slots_per_video: int = 0,
    media: MediaInfoStore | None = None,
    lexical_text: str = "",
    prior_weight: float = 0.0,
    fusion: str = "additive",
    context_text: str = "",
    rrf_k: int = DEFAULT_RRF_K,
    rrf_vision_weight: float = DEFAULT_RRF_VISION_WEIGHT,
) -> list[TrakeAnswer]:
    n_events = len(events)
    if n_events == 0:
        return []

    event_vecs = encoder.encode(events)  # (N, 512), L2-normalized
    scores_all = corpus.features @ event_vecs.T  # (rows, N)

    prior: dict[str, float] | None = None
    if media is not None and prior_weight and lexical_text.strip():
        prior = metadata_prior(media, by_video.keys(), lexical_text)

    # ``context_vi`` is a separate channel, not more words appended to the
    # query: BTC's video-level sentence is the single strongest signal measured
    # for r1q18 (4/873 on its own, against 15/873 for the query text), and
    # concatenating it would let the longer query text dilute it away.
    rrf_channels: list[dict[str, float]] | None = None
    if fusion == "rrf" and media is not None:
        rrf_channels = [
            metadata_prior(media, by_video.keys(), text)
            for text in (lexical_text, context_text)
            if text.strip()
        ] or None

    ranked_videos = rank_candidate_videos(
        scores_all,
        by_video,
        n_events,
        stage1_videos,
        prior=prior,
        prior_weight=prior_weight,
        fusion=fusion,
        rrf_channels=rrf_channels,
        rrf_k=rrf_k,
        rrf_vision_weight=rrf_vision_weight,
    )
    if not ranked_videos:
        return []

    n_videos = max(1, hedge_videos) if hedge_second_video else 1
    chosen = ranked_videos[:n_videos]

    answers: list[TrakeAnswer] = []
    for index, (video_id, _score, path) in enumerate(chosen):
        budget = slot_budget(index, len(chosen), len(answers), min_slots_per_video)
        if budget <= 0:
            break
        rows = by_video[video_id]
        sub = scores_all[[r.row for r in rows], :]
        candidates = stage2_event_candidates(rows, sub, path, spans, density)
        answers.extend(
            build_trake_answers(video_id, candidates, max_total=budget, strategy=ranking)
        )

    return answers[:MAX_SLOTS]


def main() -> None:
    parser = argparse.ArgumentParser(description="AIC TRAKE query -> 100-slot submission")
    parser.add_argument("queries_file", nargs="?", help="JSONL of {id, events: [str, ...]}")
    parser.add_argument(
        "--event", action="append", help="ad hoc: repeat --event '...' per moment, in order"
    )
    parser.add_argument("--query-id", default="t_adhoc")
    parser.add_argument(
        "--lexical-text",
        default="",
        help="ad hoc: Vietnamese text scored against BTC media-info when "
        "--stage1-metadata-weight is on. The batch path takes this from each "
        "entry's query_vi automatically; there is no sane default here because "
        "--event strings are usually the translated English ones.",
    )
    parser.add_argument("--corpus-dir", default=str(DEFAULT_CORPUS_DIR))
    parser.add_argument(
        "--skip-corpus-hash-check",
        action="store_true",
        help="skip corpus sha256 verification for legacy/ad-hoc inspection only",
    )
    parser.add_argument("-o", "--output", default="submissions/aic_trake_output.csv")
    parser.add_argument("--stage1-videos", type=int, default=DEFAULT_STAGE1_VIDEOS)
    parser.add_argument(
        "--encoder",
        choices=["auto", "clip", "multilingual", "siglip"],
        default="clip",
        help="event text tower, same meaning as scripts/aic_search.py. Until "
        "Plan32 §1.3 this script hard-coded the English-only OpenAI tower, so "
        "TRAKE could never reach the SigLIP2-so400m corpus that lifted KIS to "
        "0.5240 -- pair 'auto' with --corpus-dir data/aic_corpus_so400m_reshot "
        "to run so400m. The default stays 'clip' so this flag alone changes no "
        "existing result: on the legacy CLIP corpus 'auto' would resolve to the "
        "multilingual tower, which is a different tower and a different score.",
    )
    parser.add_argument(
        "--hedge-second-video",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="fill leftover slots with the second-ranked video's alignment (default: on)",
    )
    parser.add_argument(
        "--hedge-videos",
        type=int,
        default=DEFAULT_HEDGE_VIDEOS,
        help="how many top stage-1 videos may put answers in the 100 slots "
        "(default 2 = winner + the second-video hedge, i.e. unchanged). Raise "
        "this only together with --min-slots-per-video: on its own it changes "
        "nothing, because the first two videos already consume every slot. "
        "--no-hedge-second-video wins over this and forces 1 video.",
    )
    parser.add_argument(
        "--min-slots-per-video",
        type=int,
        default=0,
        help="slots reserved for each video that has not been served yet "
        "(default 0 = no reserve, the pre-existing greedy split). NOT free: the "
        "reserve lowers the top video's max_total, and build_trake_answers "
        "re-plans its depths from that number, so the winner's tuples come out "
        "in a different ORDER and a smaller count. Measured on the 7 BTC TRAKE "
        "queries at '--hedge-videos 4 --min-slots-per-video 15': the winner is "
        "capped at 55, so queries whose winner used to take more lose the "
        "surplus (81->55, 95->55, and r3q01 100->55). Slots 1-5 are unchanged "
        "in all 7 (the k=1 and k=5 terms hold) but ranks from 6 on are "
        "reshuffled, so k=20/50 can move either way. You are trading the "
        "winner's tail for other videos' heads: worth it only when you believe "
        "the winner may be the wrong video. Use it when stage 1 finds the right "
        "video but ranks it 3rd or 4th -- it does NOT fix a video the DP "
        "re-rank never surfaces.",
    )
    parser.add_argument(
        "--stage1-metadata-weight",
        type=float,
        default=0.0,
        help="fold BTC media-info BM25 into stage-1 video selection, per event "
        f"(0.0 = off, the default and byte-identical to today; KIS uses "
        f"{METADATA_BOOST_WEIGHT} on a single cosine). TRAKE stage 1 is currently "
        "pure vision, which is why it misses both BTC TRAKE queries whose video "
        "metadata identifies uniquely: on r1q18 the title 'CỦ NĂNG OM NẤM CHAY' "
        "is the only one of 873 containing 'củ năng', yet the vision prefilter "
        "ranks it 150/873. Scored against the Vietnamese query text only — see "
        "metadata_prior. UNVALIDATED: no weight has been measured against real "
        "TRAKE ground truth, and there is none yet (B1/B2).",
    )
    parser.add_argument(
        "--media-info-dir",
        default=str(DEFAULT_MEDIA_INFO_DIR),
        help="BTC media-info directory feeding --stage1-metadata-weight",
    )
    parser.add_argument(
        "--stage1-fusion",
        choices=("additive", "rrf"),
        default="additive",
        help="how the metadata channels join stage-1 video selection. 'additive' "
        "(default, byte-identical to today when --stage1-metadata-weight is 0) "
        "adds a weighted BM25 score to the DP score. 'rrf' fuses the ORDERINGS "
        "instead, which is what the measurement asked for: the additive prior "
        "swept 0.0-2.0 moves r1q18's target 129 -> 14 and never reaches the "
        "served set, while breaking r1q04 (3 -> 6) at the top of the range, "
        "because a sum of cosines and a BM25 score have no common scale. RRF "
        "gets r1q18 to 6 and r1q04 to 1. Still UNVALIDATED: 6 is not 2, so this "
        "does not by itself serve r1q18, and n=2 known videos cannot validate "
        "any setting (B1/B2).",
    )
    parser.add_argument(
        "--stage1-rrf-k",
        type=int,
        default=DEFAULT_RRF_K,
        help=f"RRF constant (default {DEFAULT_RRF_K}; measured flat over 10-60)",
    )
    parser.add_argument(
        "--stage1-rrf-vision-weight",
        type=float,
        default=DEFAULT_RRF_VISION_WEIGHT,
        help=f"how many votes the visual ordering gets in RRF (default "
        f"{DEFAULT_RRF_VISION_WEIGHT}). Lowering it to 1.0 improves r1q18 (22 -> 6) "
        "and moved the served set on 5/5 of the TRAKE queries with no known "
        "video; the default moved 0/5. This trade is the whole decision and "
        "there is no ground truth to settle it.",
    )
    parser.add_argument(
        "--ranking",
        choices=RANKING_STRATEGIES,
        default="hamming",
        help="tuple ordering: 'hamming' (default) or 'expected_gain' (confidence-"
        "aware, UNVALIDATED on real GT — see docs/Reports/Round1/Problem.md)",
    )
    parser.add_argument(
        "--density",
        type=int,
        default=1,
        help="per-event frame density. Default 1 submits ONLY real keyframe "
        "frame_ids (mapped-only, safe). >1 interpolates extra frame_ids between "
        "keyframes into each event's candidates so a narrow [s,e] event window "
        "can be hit where keyframes are sparse — but those ids have no shipped "
        "keyframe and BTC may reject them (Q-05); see docs/Reports/Round1/Problem.md.",
    )
    args = parser.parse_args()

    if args.hedge_videos < 1:
        parser.error("--hedge-videos must be >= 1")
    if args.min_slots_per_video < 0:
        parser.error("--min-slots-per-video must be >= 0")
    if args.min_slots_per_video * (args.hedge_videos - 1) >= MAX_SLOTS:
        parser.error(
            f"--min-slots-per-video {args.min_slots_per_video} x "
            f"({args.hedge_videos} - 1) reserved videos leaves the top video "
            f"nothing of the {MAX_SLOTS} slots"
        )

    if args.stage1_metadata_weight < 0:
        parser.error("--stage1-metadata-weight must be >= 0")
    # Same class of silent no-op as the --density/--hedge pair below: the flag is
    # accepted, the run succeeds, and the prior is never applied because there is
    # no Vietnamese text to score. Say so instead.
    if args.stage1_metadata_weight and args.event and not args.lexical_text.strip():
        parser.error(
            "--stage1-metadata-weight needs --lexical-text on the ad-hoc --event path: "
            "the metadata prior scores Vietnamese query text against BTC media-info, "
            "and --event strings carry none. Without it the prior would silently be a no-op."
        )

    # Same trap, same answer: with no Vietnamese text there is no lexical
    # ordering to fuse, so RRF would degrade to the identity and the run would
    # look like it had fused something.
    if args.stage1_fusion == "rrf" and args.event and not args.lexical_text.strip():
        parser.error(
            "--stage1-fusion rrf needs --lexical-text on the ad-hoc --event path: with "
            "no Vietnamese text there is no second ordering to fuse and RRF silently "
            "reduces to the vision ranking it was supposed to correct."
        )

    if args.stage1_rrf_k < 1:
        parser.error("--stage1-rrf-k must be >= 1")
    if args.stage1_rrf_vision_weight < 0:
        parser.error("--stage1-rrf-vision-weight must be >= 0")

    if args.density > 1:
        print(
            f"[aic_trake] WARNING: --density {args.density} interpolates frame_ids with no "
            "shipped keyframe; BTC may reject them (Q-05). Use --density 1 for mapped-only."
        )
        # R7-04 (Codex F-TRK-001): the second warning nobody was getting. On all
        # 7 BTC TRAKE queries, --density 3 inflated the top video's candidate
        # pool enough to fill all 100 slots, leaving exactly ONE video per query
        # — the hedge silently deleted (runs/trake_dense.csv, one distinct video
        # per query, against two at --density 1). Adding a reserve brought it
        # back (runs/trake_dense_reserve.csv). Two features that quietly cancel
        # must say so; the operator is trading away the protection against
        # stage 1 picking the wrong video, and until there is real TRAKE ground
        # truth nobody knows whether the trade pays.
        hedging = args.hedge_second_video and args.hedge_videos > 1
        if hedging and args.min_slots_per_video == 0:
            print(
                f"[aic_trake] WARNING: --density {args.density} with "
                f"--hedge-videos {args.hedge_videos} and --min-slots-per-video 0: the top "
                f"video's densified candidates can take all {MAX_SLOTS} slots, which "
                f"deletes the hedge (measured: 1 distinct video per query on all 7 BTC "
                f"TRAKE queries). Pass --min-slots-per-video 15 to reserve slots for the "
                f"other videos, or --density 1 to keep the hedge as-is."
            )

    if not args.queries_file and not args.event:
        parser.error("provide a queries file or repeated --event flags")

    print(f"[aic_trake] loading corpus from {args.corpus_dir} ...")
    corpus = load_corpus(args.corpus_dir, verify_hash=not args.skip_corpus_hash_check)
    by_video = group_rows_by_video(corpus)
    spans = NeighborSpans.from_corpus(corpus) if args.density > 1 else None
    # build_encoder also rejects an encoder/corpus embed-space mismatch, which
    # the old hard-coded ClipTextEncoder() could not: pointing --corpus-dir at
    # the so400m corpus used to search a 1152-d space with 512-d query vectors.
    encoder = build_encoder(args.encoder, corpus)

    media: MediaInfoStore | None = None
    if args.stage1_metadata_weight or args.stage1_fusion == "rrf":
        media = MediaInfoStore.load(args.media_info_dir)
        if args.stage1_metadata_weight:
            print(
                f"[aic_trake] stage-1 metadata prior ON: weight {args.stage1_metadata_weight} "
                f"per event over {len(media)} media-info docs (UNVALIDATED, no TRAKE GT)"
            )
        if args.stage1_fusion == "rrf":
            print(
                f"[aic_trake] stage-1 fusion = RRF: k={args.stage1_rrf_k}, vision weight "
                f"{args.stage1_rrf_vision_weight}, over {len(media)} media-info docs "
                f"(UNVALIDATED, no TRAKE GT — measured only on the 2 queries with a "
                f"known video)"
            )

    query_answers: dict[str, list] = {}

    if args.event:
        t0 = time.time()
        answers = run_trake_query(
            args.event,
            encoder,
            corpus,
            by_video,
            args.stage1_videos,
            args.hedge_second_video,
            ranking=args.ranking,
            spans=spans,
            density=args.density,
            hedge_videos=args.hedge_videos,
            min_slots_per_video=args.min_slots_per_video,
            media=media,
            lexical_text=args.lexical_text or "",
            prior_weight=args.stage1_metadata_weight,
            fusion=args.stage1_fusion,
            rrf_k=args.stage1_rrf_k,
            rrf_vision_weight=args.stage1_rrf_vision_weight,
        )
        dt = time.time() - t0
        print(f"[aic_trake] {args.query_id}: {len(answers)} slots in {dt:.2f}s")
        for a in answers[:5]:
            print(f"  {a.video_id} frames={list(a.frame_ids)}")
        query_answers[args.query_id] = answers
    else:
        language_records = []
        vi_query_ids: list[str] = []
        with open(args.queries_file, encoding="utf-8") as handle:
            entries = [json.loads(line) for line in handle if line.strip()]
        for entry in entries:
            qid = entry.get("id") or entry.get("query_id")
            selected_events = event_texts(entry)
            events = list(selected_events.vector_texts)
            language_records.append(selected_events)
            if selected_events.vector_lang == "vi":
                vi_query_ids.append(str(qid or "<missing query_id>"))
            if not qid or not events:
                print(f"[aic_trake] skipping malformed entry: {entry}")
                continue
            answers = run_trake_query(
                events,
                encoder,
                corpus,
                by_video,
                args.stage1_videos,
                args.hedge_second_video,
                ranking=args.ranking,
                spans=spans,
                density=args.density,
                hedge_videos=args.hedge_videos,
                min_slots_per_video=args.min_slots_per_video,
                media=media,
                # Vietnamese only, by the same rule the KIS path uses: BTC's
                # media-info is Vietnamese, and metadata_prior documents how
                # badly the translated events score against it.
                lexical_text=query_texts(entry).lexical_text,
                prior_weight=args.stage1_metadata_weight,
                fusion=args.stage1_fusion,
                # The field the diagnosis found written by two importers and read
                # by nobody. It is BTC's own video-level sentence, and on r1q18
                # it ranks the target 4/873 where the query text manages 15.
                context_text=entry.get("context_vi") or "",
                rrf_k=args.stage1_rrf_k,
                rrf_vision_weight=args.stage1_rrf_vision_weight,
            )
            query_answers[qid] = answers
            print(f"[aic_trake] {qid}: {len(answers)} slots ({len(events)} events)")
        language_counts = summarize_query_languages(language_records)
        language_summary = ", ".join(
            f"{count} {language}" for language, count in language_counts.items() if count
        )
        print(f"[aic_trake] CLIP event language: {language_summary or '0 queries'}")
        # Was a warning only, while the KIS path raised on the same condition
        # (service.require_vietnamese_capable). A warning scrolls past in a
        # 25-query batch and the run still writes a submission -- the 0.0000
        # failure that guard exists to stop. Now both paths use the one guard,
        # so a Vietnamese-capable tower (auto/multilingual/siglip) passes and an
        # English-only one stops instead of silently scoring zero.
        require_vietnamese_capable(encoder, vi_query_ids)

    # R7-04: how many videos each query actually hedges across, printed for every
    # run. The hedge is the protection against stage 1 picking the wrong video,
    # and "1" means there is none left — a fact that was previously only visible
    # by post-processing the CSV, which is how --density deleted it unnoticed.
    distinct = {qid: len({a.video_id for a in answers}) for qid, answers in query_answers.items()}
    if distinct:
        collapsed = sorted(qid for qid, n in distinct.items() if n < 2)
        summary = ", ".join(f"{qid}={n}" for qid, n in sorted(distinct.items()))
        print(f"[aic_trake] distinct videos per query: {summary}")
        if collapsed:
            print(
                f"[aic_trake] WARNING: {len(collapsed)}/{len(distinct)} query(ies) ended up "
                f"with ONE video and no hedge: {', '.join(collapsed[:8])}"
                f"{' ...' if len(collapsed) > 8 else ''}"
            )

    out_path = export_answers_aic_ranked_csv(query_answers, args.output)
    print(f"[aic_trake] wrote {out_path} ({len(query_answers)} queries)")


if __name__ == "__main__":
    main()
