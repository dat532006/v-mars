"""One canonical temporal-order rule for review, Freeze and ZIP validation."""

from __future__ import annotations

from collections.abc import Iterable


def temporal_decrease_index(frame_ids: Iterable[int]) -> int | None:
    """Return the zero-based later event whose frame moves backward in time.

    Submission ``frame_id`` is the authority. Equal adjacent ids remain valid
    (the final validator warns about them); only a decrease reverses events.
    """

    frames = [int(value) for value in frame_ids]
    return next(
        (index for index in range(1, len(frames)) if frames[index] < frames[index - 1]),
        None,
    )
