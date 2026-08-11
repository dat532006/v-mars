"""GT-from-timestamps builder: time_to_range math + row conversion + validation."""

from __future__ import annotations

import unittest

from backend.aic.keyframe_map import Keyframe, KeyframeMap, VideoKeyframes
from backend.aic.scoring import KISGroundTruth, QAGroundTruth, TrakeGroundTruth
from scripts.aic_make_gt import build_entry, frames_to_range, moment_to_range, time_to_range


def _kmap(fps: float = 30.0) -> KeyframeMap:
    kfs = [Keyframe("L21_V001", n=i + 1, pts_time=i, fps=fps, frame_idx=i * 90) for i in range(5)]
    return KeyframeMap({"L21_V001": VideoKeyframes("L21_V001", kfs)})


class TimeToRangeTests(unittest.TestCase):
    def test_uses_fps_verbatim(self) -> None:
        # 30 fps: 42.5s -> [ (40.5)*30, (44.5)*30 ] = [1215, 1335]
        self.assertEqual(time_to_range(42.5, 2.0, 30.0), [1215, 1335])

    def test_ntsc_fps_not_rounded_to_30(self) -> None:
        # 29.97 must not silently behave like 30 — the frame math differs.
        self.assertEqual(time_to_range(10.0, 0.0, 29.97), [300, 300])
        self.assertEqual(time_to_range(100.0, 0.0, 29.97), [2997, 2997])

    def test_zero_width_is_a_point_range(self) -> None:
        s, e = time_to_range(4.0, 0.0, 25.0)
        self.assertEqual((s, e), (100, 100))

    def test_start_clamped_to_zero(self) -> None:
        s, e = time_to_range(0.5, 2.0, 30.0)  # t-w = -1.5s
        self.assertEqual(s, 0)
        self.assertGreaterEqual(e, s)

    def test_negative_width_rejected(self) -> None:
        with self.assertRaises(ValueError):
            time_to_range(10.0, -1.0, 30.0)


class FramesToRangeTests(unittest.TestCase):
    """F1: the TRAKE window must mean the same number of frames on every fps."""

    def test_w_frames_4_is_9_frames_on_every_fps_in_the_batch(self) -> None:
        # The whole reason w_frames exists: BTC states the tolerance in frames,
        # but batch 1 ships 25.0 / 26.44 / 29.97 / 30.0 fps. A seconds-width would
        # give a different window on each; this must not.
        for fps in (25.0, 26.44, 29.97, 30.0):
            with self.subTest(fps=fps):
                s, e = frames_to_range(10.0, 4, fps)
                self.assertEqual(e - s + 1, 9, f"fps={fps} gave {e - s + 1} frames")

    def test_seconds_width_really_does_differ_across_fps(self) -> None:
        # The control for the test above: if w=2.0 gave the same span on both, the
        # fps-independence claim would be vacuous. 25 fps -> 101, 30 fps -> 121.
        s25, e25 = time_to_range(10.0, 2.0, 25.0)
        s30, e30 = time_to_range(10.0, 2.0, 30.0)
        self.assertEqual(e25 - s25 + 1, 101)
        self.assertEqual(e30 - s30 + 1, 121)

    def test_center_is_the_annotated_moment_not_a_keyframe(self) -> None:
        # 30 fps, t=10.0 -> frame 300; +/- 4 frames.
        self.assertEqual(frames_to_range(10.0, 4, 30.0), [296, 304])

    def test_start_clamped_to_zero(self) -> None:
        self.assertEqual(frames_to_range(0.0, 4, 30.0), [0, 4])

    def test_negative_w_frames_rejected(self) -> None:
        with self.assertRaises(ValueError):
            frames_to_range(10.0, -1, 30.0)


class MomentToRangeTests(unittest.TestCase):
    """F1: w_frames takes priority over w; both may appear on one row."""

    def test_w_frames_wins_over_w(self) -> None:
        both = {"t": 10.0, "w": 2.0, "w_frames": 4}
        self.assertEqual(moment_to_range(both, 30.0, "q1"), [296, 304])

    def test_falls_back_to_seconds_when_no_w_frames(self) -> None:
        self.assertEqual(moment_to_range({"t": 10.0, "w": 2.0}, 30.0, "q1"), [240, 360])

    def test_fractional_w_frames_rejected(self) -> None:
        # Rounding half a frame silently would widen or narrow the very window the
        # TRAKE score is measured against.
        with self.assertRaises(ValueError):
            moment_to_range({"t": 10.0, "w_frames": 4.5}, 30.0, "q1")

    def test_non_numeric_w_frames_rejected(self) -> None:
        with self.assertRaises(ValueError):
            moment_to_range({"t": 10.0, "w_frames": "4"}, 30.0, "q1")

    def test_w_frames_zero_is_a_single_frame_not_a_missing_value(self) -> None:
        # 0 is falsy; a `if spec.get("w_frames")` check would silently fall through
        # to the seconds path and produce a 101-frame window instead of 1.
        self.assertEqual(
            moment_to_range({"t": 10.0, "w": 2.0, "w_frames": 0}, 30.0, "q1"), [300, 300]
        )


class BuildEntryTests(unittest.TestCase):
    def test_kis_row(self) -> None:
        entry = build_entry(
            {"query_id": "q1", "type": "kis", "video_id": "L21_V001", "t": 3.0, "w": 1.0}, _kmap()
        )
        self.assertEqual(entry.query_type, "kis")
        self.assertIsInstance(entry.gt, KISGroundTruth)
        self.assertEqual(entry.gt.ranges, ((60, 120),))

    def test_qa_row_requires_answers(self) -> None:
        row = {"query_id": "q2", "type": "qa", "video_id": "L21_V001", "t": 3.0, "w": 1.0}
        with self.assertRaises(ValueError):
            build_entry(row, _kmap())
        row["answers"] = ["màu đỏ"]
        entry = build_entry(row, _kmap())
        self.assertIsInstance(entry.gt, QAGroundTruth)
        self.assertEqual(entry.gt.accepted_answers, ("màu đỏ",))

    def test_trake_row_multiple_events(self) -> None:
        row = {
            "query_id": "t1",
            "type": "trake",
            "video_id": "L21_V001",
            "events": [{"t": 1.0, "w": 0.5}, {"t": 3.0, "w": 0.5}, {"t": 4.0, "w": 0.5}],
        }
        entry = build_entry(row, _kmap())
        self.assertIsInstance(entry.gt, TrakeGroundTruth)
        self.assertEqual(len(entry.gt.event_ranges), 3)
        # events must stay in temporal order
        starts = [r[0] for r in entry.gt.event_ranges]
        self.assertEqual(starts, sorted(starts))

    def test_trake_events_use_w_frames_end_to_end(self) -> None:
        # Same row, two fps: the shipped path (not just the helper) must produce a
        # 9-frame window on both. This is the F1 DoD.
        row = {
            "query_id": "t1",
            "type": "trake",
            "video_id": "L21_V001",
            "events": [{"t": 1.0, "w_frames": 4}, {"t": 3.0, "w_frames": 4}],
        }
        for fps in (25.0, 30.0):
            with self.subTest(fps=fps):
                entry = build_entry(row, _kmap(fps))
                spans = [e - s + 1 for s, e in entry.gt.event_ranges]
                self.assertEqual(spans, [9, 9])

    def test_qa_row_may_still_use_seconds(self) -> None:
        # Q&A keeps w=2.0: it matches BTC's own [800,900] example. Only TRAKE moved.
        entry = build_entry(
            {
                "query_id": "q2",
                "type": "qa",
                "video_id": "L21_V001",
                "t": 10.0,
                "w": 2.0,
                "answers": ["06:44:26"],
            },
            _kmap(30.0),
        )
        ((s, e),) = entry.gt.ranges
        self.assertEqual(e - s + 1, 121)

    def test_unknown_video_rejected(self) -> None:
        with self.assertRaises(ValueError):
            build_entry({"query_id": "q", "type": "kis", "video_id": "NOPE", "t": 1.0}, _kmap())

    def test_unknown_type_rejected(self) -> None:
        with self.assertRaises(ValueError):
            build_entry(
                {"query_id": "q", "type": "bogus", "video_id": "L21_V001", "t": 1.0}, _kmap()
            )

    def test_missing_timestamp_rejected(self) -> None:
        with self.assertRaises(ValueError):
            build_entry({"query_id": "q", "type": "kis", "video_id": "L21_V001"}, _kmap())

    def test_null_timestamp_rejected_cleanly(self) -> None:
        # A skeleton row awaiting human annotation ships "t": null -- this must
        # raise ValueError (caught by the batch error-collector), not TypeError
        # from float(None) escaping uncaught.
        with self.assertRaises(ValueError):
            build_entry(
                {"query_id": "q", "type": "kis", "video_id": "L21_V001", "t": None}, _kmap()
            )
        with self.assertRaises(ValueError):
            build_entry(
                {
                    "query_id": "q",
                    "type": "qa",
                    "video_id": "L21_V001",
                    "t": None,
                    "answers": ["x"],
                },
                _kmap(),
            )

    def test_trake_null_event_timestamp_rejected_cleanly(self) -> None:
        row = {
            "query_id": "t1",
            "type": "trake",
            "video_id": "L21_V001",
            "events": [{"t": 1.0, "w": 0.5}, {"t": None, "w": 0.5}],
        }
        with self.assertRaises(ValueError):
            build_entry(row, _kmap())


if __name__ == "__main__":
    unittest.main()
