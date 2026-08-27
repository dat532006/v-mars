"""Density-aware slot filling — the fix for the narrow-``[s, e]``-window risk.

The BTC rules score a submission as correct iff ``frame_id in [s, e]``, and
the worked example in the PDF uses an 11-frame window (``[500, 510]``). The
provided keyframes are sparse: measured over the full batch-1 corpus, only
**14.7%** of 11-frame windows contain a keyframe BTC actually shipped (see
``docs/Competition/corpus_batch1_report.md``). ``slots.py`` submits keyframe
frame_ids only, so under a narrow window the KIS ceiling is ~0.147 regardless
of retrieval quality.

The opt-in interpolation strategy treats ``frame_id`` as an integer and
expands an anchor into ids between neighboring keyframes. Whether BTC accepts
an id with no shipped keyframe/image remains unresolved (Q-05), so this module
does not claim those ids are officially legal. It retains the strategy for
explicit experiments after rules confirmation; the production default stays
mapped-only. If enabled, interpolation can improve coverage of a narrow window
when the true keyframe density is much sparser than that window.

Design (strategy doc R-01 + plan A1): ``R@k = max`` over the first ``k``
answers, so **tiers 1-3 (the first 20 slots) are left at density 1** — R@1/
R@5/R@20 cannot regress no matter how narrow or wide the true window turns
out to be. Only tiers 4-5 (ranks 21-100, the cheap slots) trade some shot
diversity for frame density. ``INTERPOLATING_DENSITY_PLAN`` is an opt-in plan, not a
hard-coded assumption, because the true window width is still an open
question to BTC (Q-01 in the strategy doc) — flip it to all-1s to reproduce
``slots.fill_slots`` exactly, or push density higher once Q-01 is answered.
The mapped-only plan is the domain default while BTC Q-05 remains unresolved.
On the measured real corpus, the interpolating plan emitted 48/100 frame ids
that were not shipped keyframes, so enabling it is a deliberate rules/quality
trade-off rather than a safe default.
"""

from __future__ import annotations

from dataclasses import dataclass

from backend.aic.corpus import Corpus
from backend.aic.retrieval import Candidate
from backend.aic.slots import DEFAULT_TIER_SIZES, pick_diverse

# Frames submitted per anchor, by tier (same tier order as DEFAULT_TIER_SIZES:
# rank bands 1 / 2-5 / 6-20 / 21-50 / 51-100). Tiers 1-3 stay at density 1 so
# R@1/R@5/R@20 can never regress (see module docstring); 4-5 densify.
INTERPOLATING_DENSITY_PLAN: tuple[int, ...] = (1, 1, 1, 2, 3)

# Safe production default: submit ONLY real keyframe frame_ids. Interpolated ids
# (density > 1) are frame indices with no shipped keyframe/image; whether BTC
# accepts them is unresolved (Q-05), and an unmapped id could fail the whole
# file. aic_search defaults to this; a user can opt into INTERPOLATING_DENSITY_PLAN
# (or any plan) explicitly once Q-05 is answered. See docs/Reports/Round1/Problem.md.
MAPPED_ONLY_DENSITY_PLAN: tuple[int, ...] = (1, 1, 1, 1, 1)


@dataclass(frozen=True)
class SlotFrame:
    """One submitted (video_id, frame_id) slot, possibly interpolated.

    Unlike ``Candidate``, this is not necessarily a real keyframe — ``offset``
    is 0 for the anchor's own keyframe and nonzero for an interpolated frame
    generated between it and a neighboring keyframe.
    """

    video_id: str
    frame_id: int
    anchor_row: int
    offset: int
    score: float

    @property
    def is_interpolated(self) -> bool:
        """True when this slot's frame_id has no shipped keyframe (Q-05)."""
        return self.offset != 0


def count_interpolated(slots: list[SlotFrame]) -> int:
    """Count slots that contain an interpolated rather than mapped frame id."""
    return sum(slot.is_interpolated for slot in slots)


@dataclass(frozen=True)
class NeighborSpans:
    """Per-row lookup of the neighboring keyframe's frame_id within the same video.

    ``prev_frame[row]``/``next_frame[row]`` is ``None`` at a video's first/last
    keyframe — there is no data-backed bound to interpolate against there, so
    ``expand_anchor`` treats that side as closed (no expansion past the
    anchor itself on that side).
    """

    prev_frame: dict[int, int | None]
    next_frame: dict[int, int | None]

    @classmethod
    def from_corpus(cls, corpus: Corpus) -> NeighborSpans:
        by_video: dict[str, list] = {}
        for row in corpus.rows:
            by_video.setdefault(row.video_id, []).append(row)

        prev_frame: dict[int, int | None] = {}
        next_frame: dict[int, int | None] = {}
        for rows in by_video.values():
            rows.sort(key=lambda r: r.n)
            for i, row in enumerate(rows):
                prev_frame[row.row] = rows[i - 1].frame_idx if i > 0 else None
                next_frame[row.row] = rows[i + 1].frame_idx if i < len(rows) - 1 else None
        return cls(prev_frame=prev_frame, next_frame=next_frame)


def expand_anchor(candidate: Candidate, spans: NeighborSpans, k: int) -> list[int]:
    """Expand one anchor keyframe into up to ``k`` frame_ids, closest-first.

    Bounded to the open interval ``(prev_keyframe_frame_id, next_keyframe_frame_id)``.
    Note this does NOT make adjacent anchors' outputs disjoint: anchor A's window
    reaches up to ``next(A)-1`` and its neighbor B (== next(A)) reaches down to
    ``prev(B)+1 == A+1``, so the two windows overlap around the shared boundary.
    Duplicate frame_ids are instead removed at fill time via ``used_dense_frames``
    in ``fill_slots_dense``. ``k <= 1`` returns just the anchor's own frame_id.
    """
    anchor = candidate.frame_id
    if k <= 1:
        return [anchor]

    row_idx = candidate.row.row
    prev_fid = spans.prev_frame.get(row_idx)
    next_fid = spans.next_frame.get(row_idx)
    left = prev_fid + 1 if prev_fid is not None else anchor
    right = next_fid - 1 if next_fid is not None else anchor

    pool: list[int] = []
    if right > left:
        # Evenly spaced sample across the full open gap — oversample (more
        # points than k-1) so there are enough distinct integers to choose
        # from even in a short gap, then keep the k-1 closest to the anchor.
        n_samples = max((k - 1) * 4, 8)
        step = (right - left) / (n_samples - 1) if n_samples > 1 else 0.0
        seen = {anchor}
        for i in range(n_samples):
            fid = round(left + i * step)
            fid = min(max(fid, left), right)
            if fid not in seen:
                seen.add(fid)
                pool.append(fid)

    pool.sort(key=lambda f: abs(f - anchor))
    frames = [anchor] + pool[: k - 1]
    frames.sort(key=lambda f: abs(f - anchor))
    return frames


def densify_candidates(
    candidates: list[Candidate], spans: NeighborSpans, per_anchor: int
) -> list[Candidate]:
    """Expand each keyframe candidate into up to ``per_anchor`` frame candidates.

    Used by the TRAKE pipeline (``aic_trake``) to give each event's candidate
    list interpolated frame_ids, not just the sparse real keyframes. Each input
    ``Candidate`` becomes one candidate for its own keyframe plus up to
    ``per_anchor - 1`` interpolated frames from ``expand_anchor``, every one
    carrying the anchor's row and score (so temporal ordering and stage-2
    windowing keep working) with ``frame_override`` set to the emitted id.

    ``per_anchor <= 1`` is the identity transform — the list comes back
    unchanged, so this is safe to call unconditionally with the default plan.
    The result is re-sorted by score so the densified list stays best-first for
    the depth cut in ``build_trake_answers``; interpolated frames inherit their
    anchor's score and thus sit adjacent to it. Frame ids are de-duplicated
    within the returned list.
    """
    if per_anchor <= 1:
        return candidates

    out: list[Candidate] = []
    seen: set[tuple[str, int]] = set()
    for cand in candidates:
        for fid in expand_anchor(cand, spans, per_anchor):
            key = (cand.video_id, fid)
            if key in seen:
                continue
            seen.add(key)
            override = None if fid == cand.frame_id else fid
            out.append(Candidate(row=cand.row, score=cand.score, frame_override=override))
    out.sort(key=lambda c: c.score, reverse=True)
    return out


def fill_slots_dense(
    candidates: list[Candidate],
    spans: NeighborSpans,
    tier_sizes: tuple[int, ...] = DEFAULT_TIER_SIZES,
    density_plan: tuple[int, ...] = MAPPED_ONLY_DENSITY_PLAN,
) -> list[SlotFrame]:
    """Fill up to ``sum(tier_sizes)`` slots, densifying anchors within each tier.

    For each tier, pick enough diverse anchor keyframes via ``pick_diverse``
    (the exact same call ``slots.fill_slots`` makes per tier) to cover
    ``size`` slots at that tier's density, then expand each anchor into up to
    ``density`` frame_ids via ``expand_anchor``. A ``density_plan`` of all 1s
    reproduces ``fill_slots`` output verbatim, row for row — anchor selection
    at density 1 doesn't depend on the density value at all, and
    ``expand_anchor(..., k=1)`` always returns just the anchor's own frame_id.


    The mapped-only plan is the safe default while Q-05 remains unresolved.
    The explicit interpolating plan emitted 48/100 unmapped frame ids in the
    measured real-corpus run and is therefore a deliberate quality/rules trade-off.
    If a tier still falls short of ``size`` after exhausting its anchors at
    the planned density, squeeze more interpolated frames out of those same
    anchors (higher per-anchor ``k``) before falling back to plain keyframes
    from the pool — H1 (never leave a slot unfilled) always wins over strict
    per-anchor density, and squeezing existing anchors keeps whatever shot
    diversity was achieved instead of discarding it.
    """
    if len(tier_sizes) != len(density_plan):
        raise ValueError("tier_sizes and density_plan must have the same length")
    if any(d < 1 for d in density_plan):
        raise ValueError("density_plan entries must be >= 1")

    used_shots: set[tuple[str, int]] = set()
    used_anchor_frames: set[tuple[str, int]] = set()
    used_dense_frames: set[tuple[str, int]] = set()
    result: list[SlotFrame] = []

    for size, density in zip(tier_sizes, density_plan):
        if size <= 0:
            continue

        anchors_needed = -(-size // density)  # ceil(size / density)
        anchors = pick_diverse(candidates, anchors_needed, used_shots, used_anchor_frames)

        tier_count = 0
        for anchor in anchors:
            if tier_count >= size:
                break
            for fid in expand_anchor(anchor, spans, density):
                if tier_count >= size:
                    break
                key = (anchor.video_id, fid)
                if key in used_dense_frames:
                    continue
                used_dense_frames.add(key)
                result.append(
                    SlotFrame(
                        video_id=anchor.video_id,
                        frame_id=fid,
                        anchor_row=anchor.row.row,
                        offset=fid - anchor.frame_id,
                        score=anchor.score,
                    )
                )
                tier_count += 1

        # Still short after the planned density: squeeze more interpolated
        # frames out of the same anchors (grow k round-robin) before giving
        # up their shot diversity. Bounded so a fully saturated gap (no more
        # distinct integers to interpolate) terminates instead of looping.
        if tier_count < size and anchors:
            extra_k = density
            k_cap = size + density + 4
            while tier_count < size and extra_k < k_cap:
                extra_k += 1
                progressed = False
                for anchor in anchors:
                    if tier_count >= size:
                        break
                    for fid in expand_anchor(anchor, spans, extra_k):
                        if tier_count >= size:
                            break
                        key = (anchor.video_id, fid)
                        if key in used_dense_frames:
                            continue
                        used_dense_frames.add(key)
                        result.append(
                            SlotFrame(
                                video_id=anchor.video_id,
                                frame_id=fid,
                                anchor_row=anchor.row.row,
                                offset=fid - anchor.frame_id,
                                score=anchor.score,
                            )
                        )
                        tier_count += 1
                        progressed = True
                if not progressed:
                    break

        # H1 top-up: still short (thin pool, or every anchor's gap is fully
        # saturated) -> fall back to plain, non-densified keyframes.
        if tier_count < size:
            for c in candidates:
                if tier_count >= size:
                    break
                key = (c.video_id, c.frame_id)
                if key in used_dense_frames:
                    continue
                used_dense_frames.add(key)
                result.append(
                    SlotFrame(
                        video_id=c.video_id,
                        frame_id=c.frame_id,
                        anchor_row=c.row.row,
                        # Derive the offset instead of assuming 0: a candidate
                        # carrying a frame_override (pre-densified list) is
                        # already interpolated, and count_interpolated must
                        # keep seeing it as such.
                        offset=c.frame_id - c.row.frame_idx,
                        score=c.score,
                    )
                )
                tier_count += 1

    return result
