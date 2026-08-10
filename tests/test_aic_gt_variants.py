"""Anti-bias GT variant generation (scripts.aic_gt_variants)."""

from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.aic.keyframe_map import Keyframe, KeyframeMap, VideoKeyframes  # noqa: E402
from scripts.aic_gt_variants import (  # noqa: E402
    _bracket,
    build_variant,
    shift_center,
)


def _kmap(video_id: str, frame_indices: list[int], fps: float = 10.0) -> KeyframeMap:
    keyframes = [
        Keyframe(video_id=video_id, n=i + 1, pts_time=fi / fps, fps=fps, frame_idx=fi)
        for i, fi in enumerate(frame_indices)
    ]
    return KeyframeMap({video_id: VideoKeyframes(video_id, keyframes)})


class TestBracket:
    def test_returns_gap_around_interior_point(self):
        assert _bracket([1.0, 2.0, 3.0, 4.0], 2.5) == (2.0, 3.0)

    def test_point_on_a_keyframe_still_yields_a_nondegenerate_gap(self):
        # The whole point of the tool: a center sitting exactly on a keyframe
        # (86/100 of the real GT) must still get a real gap to move within,
        # else every shift is a silent no-op reproducing the bias.
        lo, hi = _bracket([1.0, 2.0, 3.0], 2.0)
        assert lo < hi
        assert lo <= 2.0 <= hi

    def test_point_past_the_last_keyframe_is_pinned_at_the_end(self):
        assert _bracket([1.0, 2.0, 3.0], 9.0) == (2.0, 3.0)

    def test_empty_times_degenerate(self):
        assert _bracket([], 5.0) == (5.0, 5.0)


class TestShiftCenter:
    def test_keyframe_mode_is_identity(self):
        assert shift_center(2.0, [1.0, 2.0, 3.0], "keyframe", random.Random(0)) == 2.0

    def test_midpoint_moves_a_keyframe_center_off_the_grid(self):
        # center exactly on keyframe 2.0 -> midpoint of its bracketing gap,
        # landing strictly between keyframes (off the grid), never on one.
        moved = shift_center(2.0, [1.0, 2.0, 3.0], "midpoint", random.Random(0))
        assert moved not in {1.0, 2.0, 3.0}
        assert 1.0 < moved < 3.0

    def test_random_stays_within_the_bracketing_gap(self):
        rng = random.Random(0)
        lo, hi = _bracket([1.0, 2.0, 3.0], 2.0)
        for _ in range(50):
            moved = shift_center(2.0, [1.0, 2.0, 3.0], "random", rng)
            assert lo <= moved <= hi

    def test_random_is_reproducible_under_a_seed(self):
        a = shift_center(2.0, [1.0, 2.0, 3.0], "random", random.Random(7))
        b = shift_center(2.0, [1.0, 2.0, 3.0], "random", random.Random(7))
        assert a == b


class TestBuildVariant:
    def test_keyframe_center_reproduces_input_ranges(self):
        kmap = _kmap("V1", [10, 20, 30])
        rows = [{"query_id": "q1", "type": "kis", "video_id": "V1", "t": 2.0, "w": 0.5}]
        entries, problems = build_variant(rows, kmap, "keyframe", None, seed=0)
        assert not problems
        # t=2.0s, fps=10 -> frame 20; w=0.5s -> +/-5 frames.
        assert entries["q1"].gt.ranges == ((15, 25),)

    def test_width_override_widens_the_range(self):
        kmap = _kmap("V1", [10, 20, 30])
        rows = [{"query_id": "q1", "type": "kis", "video_id": "V1", "t": 2.0, "w": 0.5}]
        entries, _ = build_variant(rows, kmap, "keyframe", width=2.0, seed=0)
        # w overridden to 2.0s -> +/-20 frames around frame 20.
        assert entries["q1"].gt.ranges == ((0, 40),)

    def test_midpoint_shift_changes_the_range_vs_keyframe(self):
        kmap = _kmap("V1", [10, 20, 30])
        rows = [{"query_id": "q1", "type": "kis", "video_id": "V1", "t": 2.0, "w": 0.5}]
        kf, _ = build_variant(rows, kmap, "keyframe", None, seed=0)
        mid, _ = build_variant(rows, kmap, "midpoint", None, seed=0)
        assert kf["q1"].gt.ranges != mid["q1"].gt.ranges

    def test_width_frames_override_is_fps_independent(self):
        rows = [{"query_id": "q1", "type": "kis", "video_id": "V1", "t": 2.0, "w": 0.5}]
        for fps in (25.0, 30.0):
            kmap = _kmap("V1", [10, 20, 30], fps=fps)
            entries, problems = build_variant(rows, kmap, "keyframe", None, seed=0, width_frames=4)
            assert not problems
            ((s, e),) = entries["q1"].gt.ranges
            assert e - s + 1 == 9, f"fps={fps} gave {e - s + 1} frames"

    def test_seconds_sweep_overrides_a_row_that_already_carries_w_frames(self):
        # The trap: w_frames wins over w in aic_make_gt, and every TRAKE row has
        # one. If --width-seconds did not clear it, the sweep would report the
        # identical range at every width -- a flat curve that looks like a result.
        kmap = _kmap("V1", [10, 20, 30])
        rows = [
            {
                "query_id": "t1",
                "type": "trake",
                "video_id": "V1",
                "events": [{"t": 2.0, "w_frames": 4}],
            }
        ]
        narrow, _ = build_variant(rows, kmap, "keyframe", width=0.5, seed=0)
        wide, _ = build_variant(rows, kmap, "keyframe", width=2.0, seed=0)
        assert narrow["t1"].gt.event_ranges != wide["t1"].gt.event_ranges
        # fps=10: w=0.5s -> +/-5 frames, w=2.0s -> +/-20 frames around frame 20.
        assert narrow["t1"].gt.event_ranges == ((15, 25),)
        assert wide["t1"].gt.event_ranges == ((0, 40),)

    def test_bad_row_is_collected_as_a_problem_not_raised(self):
        kmap = _kmap("V1", [10, 20, 30])
        rows = [{"query_id": "q1", "type": "kis", "video_id": "MISSING", "t": 2.0, "w": 0.5}]
        entries, problems = build_variant(rows, kmap, "keyframe", None, seed=0)
        assert not entries
        assert len(problems) == 1 and "q1" in problems[0]
