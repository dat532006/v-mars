"""GT-from-timestamps builder: time_to_range math + row conversion + validation."""

from __future__ import annotations

import unittest

from backend.aic.keyframe_map import Keyframe, KeyframeMap, VideoKeyframes
from backend.aic.scoring import KISGroundTruth, QAGroundTruth, TrakeGroundTruth
from scripts.aic_make_gt import build_entry, time_to_range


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
