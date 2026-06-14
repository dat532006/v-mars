"""Unit tests cho logic trim ASR theo duration (đóng MM-P1-1).

Test hàm thuần `clamp_segment` — không cần model faster-whisper, nên closure
logic trim verify được kể cả khi chưa rerun batch nặng.
"""

from __future__ import annotations

import os
import tempfile
import unittest

from pipelines.run_asr import clamp_segment, discover_videos


class ClampSegmentTest(unittest.TestCase):
    def test_within_duration_unchanged(self) -> None:
        self.assertEqual(clamp_segment(1.0, 5.0, 120.0), (1.0, 5.0))

    def test_end_trimmed_to_max(self) -> None:
        # segment vượt duration -> end bị cắt về max (đúng case video_001: 149.98 -> 120)
        self.assertEqual(clamp_segment(118.0, 149.98, 120.0), (118.0, 120.0))

    def test_segment_fully_outside_dropped(self) -> None:
        # start nằm ngoài duration -> bỏ hẳn segment
        self.assertIsNone(clamp_segment(121.0, 149.98, 120.0))

    def test_start_equals_clamped_end_dropped(self) -> None:
        self.assertIsNone(clamp_segment(120.0, 130.0, 120.0))

    def test_boundary_exact_end_kept(self) -> None:
        self.assertEqual(clamp_segment(119.0, 120.0, 120.0), (119.0, 120.0))


class DiscoverVideosTest(unittest.TestCase):
    """C2: cùng video_id ở raw lẫn clipped -> dedup, ưu tiên clipped (gốc MM-P1-1)."""

    def test_dedup_prefers_clipped(self) -> None:
        d = tempfile.mkdtemp()
        os.makedirs(os.path.join(d, "sample_v001"))
        os.makedirs(os.path.join(d, "sample_v001_clipped"))
        for sub in ("sample_v001", "sample_v001_clipped"):
            open(os.path.join(d, sub, "video_001.mp4"), "w").close()
        res = discover_videos(d)
        self.assertEqual(len(res), 1)
        self.assertIn("clipped", res[0].replace("\\", "/"))


if __name__ == "__main__":
    unittest.main()
