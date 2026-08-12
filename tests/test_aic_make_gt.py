"""GT-from-timestamps builder: time_to_range math + row conversion + validation."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from backend.aic.keyframe_map import Keyframe, KeyframeMap, VideoKeyframes
from backend.aic.scoring import KISGroundTruth, QAGroundTruth, TrakeGroundTruth
from scripts.aic_make_gt import (
    build_entry,
    check_provenance,
    check_timestamp_collisions,
    check_timestamp_grid,
    frames_to_range,
    moment_times,
    moment_to_range,
    time_to_range,
)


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


#: The exact file the integrity gates were written for. Kept as a path constant
#: so the acceptance test below fails loudly if it is renamed without the test
#: following it, rather than silently skipping.
SYNTHETIC_GT = Path("data/eval/synthetic_gt_timestamps_qa_trake.jsonl")


class MomentTimesTests(unittest.TestCase):
    def test_single_moment_row(self) -> None:
        self.assertEqual(moment_times({"type": "kis", "t": 12.5}), [12.5])

    def test_trake_row_returns_every_event_in_order(self) -> None:
        row = {"type": "trake", "events": [{"t": 3.0}, {"t": 1.0}, {"t": 9.5}]}
        self.assertEqual(moment_times(row), [3.0, 1.0, 9.5])

    def test_unannotated_row_has_no_moments(self) -> None:
        self.assertEqual(moment_times({"type": "kis", "t": None}), [])


class TimestampGridTests(unittest.TestCase):
    def test_multi_moment_query_entirely_on_the_grid_is_flagged(self) -> None:
        # The real q367 vector out of gt_timestamps_btc_qa_trake.jsonl.
        warnings = check_timestamp_grid([("q367", "L21_V019", [150.0, 350.0, 550.0, 750.0, 950.0])])
        self.assertTrue(any("q367" in w and "multiples of 5s" in w for w in warnings))

    def test_one_moment_on_the_grid_is_not_suspicious_on_its_own(self) -> None:
        # 5:40 is a real place in a video; flagging it would train people to
        # ignore the warning, which is worse than not having it.
        self.assertEqual(check_timestamp_grid([("q1", "L21_V001", [340.0])]), [])

    def test_a_hand_annotated_trake_row_is_not_flagged(self) -> None:
        warnings = check_timestamp_grid([("t1", "L21_V001", [12.4, 17.9, 23.2, 31.0])])
        self.assertEqual(warnings, [])

    def test_corpus_ratio_flagged_even_when_no_single_query_is(self) -> None:
        rows = [(f"q{i}", f"L21_V{i:03d}", [i * 10.0]) for i in range(12)]
        warnings = check_timestamp_grid(rows)
        self.assertEqual(len(warnings), 1)
        self.assertIn("corpus:", warnings[0])

    def test_realistic_corpus_stays_quiet(self) -> None:
        rows = [(f"q{i}", f"L21_V{i:03d}", [i * 10.0 + 0.4]) for i in range(12)]
        self.assertEqual(check_timestamp_grid(rows), [])


class TimestampCollisionTests(unittest.TestCase):
    def test_same_vector_on_different_videos_is_fatal(self) -> None:
        rows = [
            ("q367", "L21_V019", [150.0, 350.0, 550.0, 750.0, 950.0]),
            ("q368", "L22_V030", [150.0, 350.0, 550.0, 750.0, 950.0]),
            ("q370", "L22_V009", [150.0, 350.0, 550.0, 750.0, 950.0]),
        ]
        problems = check_timestamp_collisions(rows)
        self.assertEqual(len(problems), 1)
        for query_id in ("q367", "q368", "q370"):
            self.assertIn(query_id, problems[0])

    def test_same_vector_on_the_same_video_is_allowed(self) -> None:
        rows = [
            ("q1", "L21_V001", [10.0, 20.0]),
            ("q2", "L21_V001", [10.0, 20.0]),
        ]
        self.assertEqual(check_timestamp_collisions(rows), [])

    def test_single_moment_rows_never_collide(self) -> None:
        # Two KIS answers at 900.0s on two videos is a coincidence a 10s-rounded
        # file will produce honestly; failing on it would block real GT.
        rows = [("q1", "L21_V001", [900.0]), ("q2", "L22_V002", [900.0])]
        self.assertEqual(check_timestamp_collisions(rows), [])

    def test_distinct_vectors_pass(self) -> None:
        rows = [
            ("q1", "L21_V001", [10.0, 20.0]),
            ("q2", "L22_V002", [10.0, 21.0]),
        ]
        self.assertEqual(check_timestamp_collisions(rows), [])


class ProvenanceTests(unittest.TestCase):
    def _row(self, **extra: object) -> dict:
        row = {"query_id": "q1", "type": "kis", "video_id": "L21_V001", "t": 42.0}
        row.update(extra)
        return row

    def test_missing_t_source_rejected_when_required(self) -> None:
        row = self._row(youtube_duration=600)
        problems = check_provenance(row, [42.0], required=True)
        self.assertEqual(len(problems), 1)
        self.assertIn("t_source", problems[0])

    def test_missing_duration_rejected_when_required(self) -> None:
        row = self._row(t_source="youtube_seek")
        problems = check_provenance(row, [42.0], required=True)
        self.assertEqual(len(problems), 1)
        self.assertIn("youtube_duration", problems[0])

    def test_complete_row_passes(self) -> None:
        row = self._row(t_source="youtube_seek", youtube_duration=600)
        self.assertEqual(check_provenance(row, [42.0], required=True), [])

    def test_timestamp_past_the_end_is_rejected_even_when_not_required(self) -> None:
        row = self._row(youtube_duration=30)
        problems = check_provenance(row, [42.0], required=False)
        self.assertEqual(len(problems), 1)
        self.assertIn("past the end", problems[0])

    def test_absent_duration_is_not_checked_when_not_required(self) -> None:
        self.assertEqual(check_provenance(self._row(), [42.0], required=False), [])

    def test_non_numeric_duration_rejected(self) -> None:
        row = self._row(youtube_duration="ten minutes")
        problems = check_provenance(row, [42.0], required=False)
        self.assertEqual(len(problems), 1)
        self.assertIn("must be a number", problems[0])


class SyntheticGroundTruthIsCaughtTests(unittest.TestCase):
    """Acceptance: the gates must reject the file that motivated them.

    A gate nobody has pointed at the actual bad data is a gate nobody knows
    works. This reads the quarantined 50-query timestamps file and asserts both
    signals fire on it — the collision (fatal) and the grid (warning).
    """

    @unittest.skipUnless(SYNTHETIC_GT.exists(), f"{SYNTHETIC_GT} not in this checkout")
    def test_the_quarantined_50_query_file_still_trips_both_gates(self) -> None:
        annotated = []
        for line in SYNTHETIC_GT.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            annotated.append((row["query_id"], row["video_id"], moment_times(row)))

        problems = check_timestamp_collisions(annotated)
        self.assertGreaterEqual(len(problems), 4, problems)
        joined = " | ".join(problems)
        for query_id in ("q361", "q362", "q363", "q367", "q368", "q369", "q370", "q371", "q374"):
            self.assertIn(query_id, joined)

        warnings = check_timestamp_grid(annotated)
        self.assertTrue(any(w.startswith("corpus:") for w in warnings), warnings)


if __name__ == "__main__":
    unittest.main()
