"""Pre-T3.2 contract for resolving ordinal-keyed evidence to mapped frames."""

from __future__ import annotations

import pytest

from backend.aic.corpus import CorpusRow
from backend.aic.frame_identity import AuthoritativeFrameResolver, FrameIdentityError
from backend.aic.keyframes import btc_keyframe_path


def _row(row: int, n: int, frame_idx: int, pts_time: float) -> CorpusRow:
    return CorpusRow(
        row=row,
        video_id="L21_V001",
        n=n,
        frame_idx=frame_idx,
        pts_time=pts_time,
        shot_id=0,
    )


def test_ordinal_resolves_through_the_authoritative_corpus_row() -> None:
    shipped = _row(0, n=7, frame_idx=585, pts_time=19.56)
    resolver = AuthoritativeFrameResolver([shipped])

    assert resolver.resolve_row("L21_V001", 7) is shipped
    assert resolver.resolve("L21_V001", 7).frame_idx == 585


def test_fractional_fps_or_pts_cannot_change_the_shipped_identity() -> None:
    # 19.56 * 29.97 rounds to 586, deliberately different from BTC's shipped
    # frame_idx=585.  The resolver has no FPS input and returns the row verbatim.
    shipped = _row(0, n=7, frame_idx=585, pts_time=19.56)
    assert round(shipped.pts_time * 29.97) == 586

    assert AuthoritativeFrameResolver([shipped]).resolve("L21_V001", 7).frame_idx == 585


def test_missing_primary_identity_fails_closed() -> None:
    resolver = AuthoritativeFrameResolver([_row(0, n=1, frame_idx=100, pts_time=4.0)])

    with pytest.raises(FrameIdentityError, match="missing authoritative"):
        resolver.resolve("L21_V001", 2)


def test_ambiguous_primary_identity_fails_closed() -> None:
    rows = [
        _row(0, n=1, frame_idx=100, pts_time=4.0),
        _row(1, n=1, frame_idx=101, pts_time=4.04),
    ]

    with pytest.raises(FrameIdentityError, match="ambiguous authoritative"):
        AuthoritativeFrameResolver(rows)


def test_distinct_ordinals_may_share_one_final_frame_without_ambiguity() -> None:
    resolver = AuthoritativeFrameResolver(
        [
            _row(0, n=1, frame_idx=100, pts_time=4.00),
            _row(1, n=2, frame_idx=100, pts_time=4.03),
        ]
    )

    first = resolver.resolve("L21_V001", 1)
    second = resolver.resolve("L21_V001", 2)
    assert first.n != second.n
    assert first.frame_idx == second.frame_idx == 100
    assert btc_keyframe_path(first.video_id, first.n).endswith("/001.jpg")
    assert btc_keyframe_path(second.video_id, second.n).endswith("/002.jpg")
