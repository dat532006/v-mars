"""Authoritative mapped-frame identity resolution.

Any evidence channel whose source rows are keyed by BTC's keyframe ordinal must
cross this boundary before it can become a candidate.  The source identity is
``(video_id, n)``; the submittable identity is the exact ``frame_idx`` shipped
in the authoritative :class:`~backend.aic.corpus.CorpusRow`.

``pts_time`` is deliberately absent from :class:`MappedFrameIdentity`.  It is
useful for display and temporal navigation, but it is never an input to frame
identity.  In particular this module does not know FPS and cannot reconstruct
``frame_idx`` from PTS, decoded-frame order, or JPEG enumeration.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from backend.aic.corpus import CorpusRow


class FrameIdentityError(ValueError):
    """The authoritative corpus cannot resolve one source identity safely."""


@dataclass(frozen=True)
class MappedFrameIdentity:
    """Canonical source and submission identity for one mapped keyframe."""

    video_id: str
    n: int
    frame_idx: int


class AuthoritativeFrameResolver:
    """Resolve ``(video_id, n)`` through a validated set of corpus rows.

    Multiple ordinals may legitimately resolve to the same final
    ``(video_id, frame_idx)``.  Ambiguity exists only when more than one row
    claims the same primary ``(video_id, n)`` identity, which fails closed at
    construction time.
    """

    def __init__(self, rows: Iterable[CorpusRow]) -> None:
        self._by_ordinal: dict[tuple[str, int], CorpusRow] = {}
        for row in rows:
            key = (row.video_id, row.n)
            if key in self._by_ordinal:
                raise FrameIdentityError(
                    f"ambiguous authoritative frame identity: video_id={row.video_id!r}, n={row.n}"
                )
            self._by_ordinal[key] = row

    def resolve_row(self, video_id: str, n: int) -> CorpusRow:
        """Return the sole authoritative row, or fail closed when missing."""
        try:
            return self._by_ordinal[(video_id, n)]
        except KeyError as exc:
            raise FrameIdentityError(
                f"missing authoritative frame identity: video_id={video_id!r}, n={n}"
            ) from exc

    def resolve(self, video_id: str, n: int) -> MappedFrameIdentity:
        """Return the exact shipped candidate/export identity for ``(video_id, n)``."""
        row = self.resolve_row(video_id, n)
        return MappedFrameIdentity(video_id=row.video_id, n=row.n, frame_idx=row.frame_idx)
