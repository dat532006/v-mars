"""Keyframe-id mapping — the fix for D-01.

The single most important correctness fact of the whole submission pipeline:
the official ``frame_id`` we must submit is the **original video frame index**
(e.g. ``L21_V001, 37566``), NOT our internal keyframe ordinal.

BTC provides the bridge in ``map-keyframes/<video>.csv`` with columns::

    n, pts_time, fps, frame_idx

- ``n``          1-indexed keyframe ordinal within the video.
- ``pts_time``   presentation timestamp in seconds.
- ``fps``        frames-per-second of the source video (NOT uniform: 25.0,
                 29.97, 30.0, 26.44 all occur in batch 1).
- ``frame_idx``  the original-video frame index == the official ``frame_id``.

Row ``i`` (0-based) of ``clip-features-32/<video>.npy`` corresponds to CSV row
``n = i + 1``. We therefore map ``npy_row -> frame_idx`` straight from the CSV.

Rule: **never recompute ``frame_idx`` from ``pts_time * fps``.** The CSV value
is ground truth and is used verbatim by default (``frame_index_mode="btc"``).

That default is a policy choice, not a mathematical one, and the policy is
unresolved: measured over the full batch-1 map-keyframes (177 321 rows),
22 922 rows (12.93%, 861/873 videos) have ``frame_idx == round(pts_time * fps)
- 1`` — the shipped column is systematically one frame earlier than the
keyframe image BTC serves for the same ``n``. Whether that costs points
depends on whether BTC's ground truth was authored against this column or
against decode time (see docs/Reports/Round1/btc_questions_2026-08-16.md P1-1) — an
open question for the organizers, not something this repo should guess at by
changing the default. ``frame_index_mode="decoded"`` recomputes via
``round(pts_time * fps)`` using exact decimal arithmetic (float reproduces the
same truncation bug this mode exists to correct) and is opt-in only, so the
answer can be applied by flipping one flag instead of rewriting output.
"""

from __future__ import annotations

import csv
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Literal

DEFAULT_MAP_KEYFRAMES_DIR = Path("data/map-keyframes-aic25-b1/map-keyframes")

FrameIndexMode = Literal["btc", "decoded"]


def decoded_frame_idx(pts_time_str: str, fps_str: str) -> int:
    """Derive ``frame_idx`` as ``round(pts_time * fps)`` with exact decimal math.

    Takes the raw CSV strings, not already-parsed floats: multiplying the
    float-rounded ``pts_time``/``fps`` back together can reintroduce binary
    representation error (e.g. ``19.56 * 25`` as float truncated via ``int()``
    gives 488 instead of 489) — the exact bug this function exists to correct
    for the ``decoded`` frame-index mode.
    """
    pts = Decimal(pts_time_str)
    fps = Decimal(fps_str)
    return int((pts * fps).to_integral_value(rounding=ROUND_HALF_UP))


@dataclass(frozen=True)
class Keyframe:
    """One keyframe row from a map-keyframes CSV."""

    video_id: str
    n: int  # 1-indexed ordinal within the video
    pts_time: float
    fps: float
    frame_idx: int  # original-video frame index == official frame_id


class VideoKeyframes:
    """All keyframes of a single video, indexed by ordinal ``n``."""

    def __init__(self, video_id: str, keyframes: list[Keyframe], duplicate_frames: int = 0) -> None:
        self.video_id = video_id
        self.keyframes = keyframes
        # Count of adjacent keyframes sharing a frame_idx (see
        # parse_map_keyframes_csv) — surfaced, not swallowed.
        self.duplicate_frames = duplicate_frames
        # Fast lookups.
        self._by_n: dict[int, Keyframe] = {kf.n: kf for kf in keyframes}
        self.fps: float = keyframes[0].fps if keyframes else 0.0

    def __len__(self) -> int:
        return len(self.keyframes)

    def frame_idx_for_n(self, n: int) -> int:
        """Official frame_id for keyframe ordinal ``n`` (1-indexed)."""
        return self._by_n[n].frame_idx

    def frame_idx_for_row(self, row: int) -> int:
        """Official frame_id for npy row ``row`` (0-indexed): n = row + 1."""
        return self.keyframes[row].frame_idx

    def keyframe_for_row(self, row: int) -> Keyframe:
        return self.keyframes[row]


def parse_map_keyframes_csv(
    path: Path, video_id: str, *, frame_index_mode: FrameIndexMode = "btc"
) -> VideoKeyframes:
    """Parse one ``map-keyframes/<video>.csv`` into a VideoKeyframes.

    The map is the ordinal<->official-frame_id bridge; a corrupt CSV here
    silently mis-maps every submission (P2-01). Validate rather than trust:
    ``n`` must be a contiguous 1..N with no duplicates, ``frame_idx`` must be
    **non-decreasing** and non-negative (keyframes are in temporal order), and
    ``fps`` must be consistent within a video. Any violation raises with the
    file and line.

    ``frame_idx`` is checked non-decreasing, **not** strictly increasing:
    measured over real batch-1 map-keyframes, 192 of 873 videos (22%) contain
    adjacent keyframes that share a ``frame_idx`` — two frames ~33 ms apart at
    30 fps both round to the same original-frame index — for 614 duplicate
    pairs total, 604 of them mid-video, and zero true inversions. A
    strictly-increasing rule would reject nearly a quarter of the shipped data;
    it is the *decrease* that signals corruption, and that still raises. The
    number of duplicate pairs is surfaced on ``VideoKeyframes.duplicate_frames``
    for observability rather than silently swallowed (P2-01/P3-02).

    ``frame_index_mode``: ``"btc"`` (default) reads ``frame_idx`` verbatim from
    the CSV, unchanged behavior. ``"decoded"`` overrides it with
    ``decoded_frame_idx(pts_time, fps)`` — see module docstring for why this is
    opt-in.
    """
    if frame_index_mode not in ("btc", "decoded"):
        raise ValueError(f"unknown frame_index_mode: {frame_index_mode!r}")

    keyframes: list[Keyframe] = []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for line_no, row in enumerate(reader, start=2):  # +1 header, +1 to 1-index
            try:
                frame_idx = (
                    decoded_frame_idx(row["pts_time"], row["fps"])
                    if frame_index_mode == "decoded"
                    else int(row["frame_idx"])
                )
                kf = Keyframe(
                    video_id=video_id,
                    n=int(row["n"]),
                    pts_time=float(row["pts_time"]),
                    fps=float(row["fps"]),
                    frame_idx=frame_idx,
                )
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(f"{path}:{line_no}: invalid keyframe row: {exc}") from exc
            keyframes.append(kf)

    if not keyframes:
        raise ValueError(f"{path}: no keyframe rows")

    keyframes.sort(key=lambda kf: kf.n)

    fps0 = keyframes[0].fps
    prev_frame_idx = -1
    duplicate_frames = 0
    for i, kf in enumerate(keyframes):
        if kf.n != i + 1:
            raise ValueError(
                f"{path}: keyframe ordinal 'n' not contiguous 1..N (position {i + 1} has n={kf.n})"
            )
        if kf.frame_idx < 0:
            raise ValueError(f"{path}: negative frame_idx {kf.frame_idx} at n={kf.n}")
        if kf.frame_idx < prev_frame_idx:
            raise ValueError(
                f"{path}: frame_idx decreases at n={kf.n} "
                f"({kf.frame_idx} < {prev_frame_idx}) — keyframes must be in temporal order"
            )
        if kf.frame_idx == prev_frame_idx:
            duplicate_frames += 1
        if kf.fps != fps0:
            raise ValueError(
                f"{path}: inconsistent fps within video (n={kf.n} has {kf.fps}, expected {fps0})"
            )
        prev_frame_idx = kf.frame_idx

    return VideoKeyframes(video_id, keyframes, duplicate_frames=duplicate_frames)


class KeyframeMap:
    """Corpus-wide keyframe map across all videos.

    Loads every ``map-keyframes/<video>.csv`` under a directory and exposes
    the ordinal <-> official-frame_id mapping needed to turn retrieval hits
    into submittable ``(video_id, frame_id)`` pairs.
    """

    def __init__(self, videos: dict[str, VideoKeyframes]) -> None:
        self.videos = videos

    @classmethod
    def load(
        cls,
        map_dir: Path | str = DEFAULT_MAP_KEYFRAMES_DIR,
        *,
        frame_index_mode: FrameIndexMode = "btc",
    ) -> KeyframeMap:
        map_dir = Path(map_dir)
        if not map_dir.exists():
            raise FileNotFoundError(f"map-keyframes dir not found: {map_dir}")
        videos: dict[str, VideoKeyframes] = {}
        for csv_path in sorted(map_dir.glob("*.csv")):
            video_id = csv_path.stem
            videos[video_id] = parse_map_keyframes_csv(
                csv_path, video_id, frame_index_mode=frame_index_mode
            )
        if not videos:
            raise FileNotFoundError(f"no map-keyframes CSVs under {map_dir}")
        return cls(videos)

    def __len__(self) -> int:
        return len(self.videos)

    def __contains__(self, video_id: str) -> bool:
        return video_id in self.videos

    def __getitem__(self, video_id: str) -> VideoKeyframes:
        return self.videos[video_id]

    def total_keyframes(self) -> int:
        return sum(len(v) for v in self.videos.values())

    def total_duplicate_frames(self) -> int:
        """Corpus-wide count of adjacent keyframes sharing a frame_idx."""
        return sum(v.duplicate_frames for v in self.videos.values())

    def iter_videos(self) -> Iterator[VideoKeyframes]:
        for video_id in sorted(self.videos):
            yield self.videos[video_id]

    def frame_idx(self, video_id: str, n: int) -> int:
        """Official frame_id for ``(video_id, ordinal n)``."""
        return self.videos[video_id].frame_idx_for_n(n)
