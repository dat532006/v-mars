"""Tests for W3 ASR and object retrieval channels."""

from __future__ import annotations

import shutil
import sqlite3
import unittest
import uuid
from pathlib import Path
from unittest import mock

from backend.search.asr_search import AsrIndexUnavailable, search_asr
from backend.search.hybrid_search import hybrid_search
from backend.search.object_filter import ObjectIndexUnavailable, filter_by_objects

SCHEMA_SQL = Path("backend/database/schema.sql").read_text(encoding="utf-8")


class RetrievalChannelDbTest(unittest.TestCase):
    def setUp(self) -> None:
        Path(".tmp_tests").mkdir(exist_ok=True)
        self.root = Path(".tmp_tests") / f"asr_object_{uuid.uuid4().hex}"
        self.root.mkdir(parents=True, exist_ok=True)
        self.db_path = str(self.root / "vmars_test.db")
        conn = self._connect()
        conn.executescript(SCHEMA_SQL)
        self._seed_frames(conn)
        conn.commit()
        conn.close()

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA journal_mode=TRUNCATE")
        conn.row_factory = sqlite3.Row
        return conn

    def _seed_frames(self, conn: sqlite3.Connection) -> None:
        conn.execute(
            "INSERT INTO videos(video_id, filename, filepath) VALUES('v1', 'v1.mp4', 'raw/v1.mp4')"
        )
        conn.execute(
            "INSERT INTO videos(video_id, filename, filepath) VALUES('v2', 'v2.mp4', 'raw/v2.mp4')"
        )
        conn.execute(
            "INSERT INTO frames(frame_id, video_id, frame_index, timestamp, frame_path, thumbnail_path) "
            "VALUES('v1_f0001', 'v1', 1, 5.0, 'data/frames/v1/f1.jpg', "
            "'data/thumbnails/v1/t1.jpg')"
        )
        conn.execute(
            "INSERT INTO frames(frame_id, video_id, frame_index, timestamp, frame_path, thumbnail_path) "
            "VALUES('v1_f0002', 'v1', 2, 9.0, 'data/frames/v1/f2.jpg', "
            "'data/thumbnails/v1/t2.jpg')"
        )
        conn.execute(
            "INSERT INTO frames(frame_id, video_id, frame_index, timestamp, frame_path, thumbnail_path) "
            "VALUES('v2_f0001', 'v2', 1, 5.0, 'data/frames/v2/f1.jpg', "
            "'data/thumbnails/v2/t1.jpg')"
        )

    def _seed_asr(self) -> None:
        conn = self._connect()
        conn.execute(
            "INSERT INTO asr_segments(video_id, start_time, end_time, transcript, "
            "transcript_normalized, transcript_unaccent, confidence) "
            "VALUES('v1', 4.0, 6.0, 'Xin chào thành phố', 'xin chào thành phố', "
            "'xin chao thanh pho', 0.9)"
        )
        conn.execute(
            "INSERT INTO asr_segments(video_id, start_time, end_time, transcript, "
            "transcript_normalized, transcript_unaccent, confidence) "
            "VALUES('v2', 4.0, 6.0, 'Xin chào video khác', 'xin chào video khác', "
            "'xin chao video khac', 0.8)"
        )
        conn.execute("INSERT INTO asr_fts(asr_fts) VALUES('rebuild')")
        conn.commit()
        conn.close()

    def _seed_objects(self) -> None:
        conn = self._connect()
        conn.execute(
            "INSERT INTO objects(frame_id, label, confidence, color_primary) "
            "VALUES('v1_f0001', 'person', 0.9, 'red')"
        )
        conn.execute(
            "INSERT INTO objects(frame_id, label, confidence, color_primary) "
            "VALUES('v1_f0001', 'person', 0.8, 'red')"
        )
        conn.execute(
            "INSERT INTO objects(frame_id, label, confidence, color_primary) "
            "VALUES('v1_f0002', 'person', 0.7, 'red')"
        )
        conn.execute(
            "INSERT INTO objects(frame_id, label, confidence, color_primary) "
            "VALUES('v2_f0001', 'person', 0.9, 'red')"
        )
        conn.commit()
        conn.close()

    def test_asr_fts_search_matches_segment_frames_and_video_scope(self) -> None:
        self._seed_asr()

        with mock.patch("backend.search.asr_search.get_connection", self._connect):
            results = search_asr(["chao"], top_k=10, video_ids=["v1"])

        self.assertEqual([item["frame_id"] for item in results], ["v1_f0001"])
        self.assertEqual(results[0]["channel_scores"]["asr"], results[0]["score"])
        self.assertEqual(results[0]["evidence"]["asr_matches"][0]["start_time"], 4.0)

    def test_asr_like_fallback_when_fts_missing(self) -> None:
        self._seed_asr()
        conn = self._connect()
        conn.execute("DROP TABLE asr_fts")
        conn.commit()
        conn.close()

        with (
            mock.patch("backend.search.asr_search.get_connection", self._connect),
            mock.patch("backend.search.asr_search.logger.warning") as warning,
        ):
            results = search_asr(["thanh pho"], top_k=10, video_ids=["v1"])

        warning.assert_called_once()
        self.assertEqual([item["frame_id"] for item in results], ["v1_f0001"])

    def test_asr_empty_data_raises_unavailable(self) -> None:
        with mock.patch("backend.search.asr_search.get_connection", self._connect):
            with self.assertRaises(AsrIndexUnavailable):
                search_asr(["hello"], top_k=10)

    def test_object_filter_matches_count_color_and_video_scope(self) -> None:
        self._seed_objects()

        with mock.patch("backend.search.object_filter.get_connection", self._connect):
            results = filter_by_objects(
                [{"label": "person", "min_count": 2, "color": "red"}],
                top_k=10,
                video_ids=["v1"],
            )

        self.assertEqual([item["frame_id"] for item in results], ["v1_f0001"])
        # W5-F-4 (P1-1): channel_scores.object is now the real matched-count score
        # (discriminative for fusion) instead of the fixed 1.0.  The seeded frame has
        # 2 matching 'person' rows, so the aggregated score is 2.0.
        self.assertGreater(results[0]["channel_scores"]["object"], 0.0)
        self.assertEqual(len(results[0]["evidence"]["objects"]), 2)

    def test_object_empty_data_raises_unavailable(self) -> None:
        with mock.patch("backend.search.object_filter.get_connection", self._connect):
            with self.assertRaises(ObjectIndexUnavailable):
                filter_by_objects([{"label": "person"}], top_k=10)

    def test_multi_criterion_intersection_not_truncated_by_per_criterion_limit(
        self,
    ) -> None:
        """Regression: multi-criterion query must not drop target frame due to
        per-criterion LIMIT.

        Seed setup:
        - 6 decoy frames each with 10 'person' instances (no 'car').
        - 1 target frame with 1 'person' AND 1 'car'.

        With top_k=1 the old LIMIT was max(1*5, 1)=5, which excluded the
        target from the 'person' hit set (it ranked 7th on person count).
        The fixed code omits the LIMIT for multi-criterion queries and applies
        top_k only after intersection, so the target is always returned.
        """
        conn = self._connect()
        # Insert a fresh video to hold all test frames.
        conn.execute(
            "INSERT INTO videos(video_id, filename, filepath) VALUES('vt', 'vt.mp4', 'raw/vt.mp4')"
        )
        # 6 decoy frames: 10 'person' each, no 'car'.
        for i in range(1, 7):
            fid = f"vt_decoy{i:02d}"
            conn.execute(
                "INSERT INTO frames(frame_id, video_id, frame_index, timestamp, "
                "frame_path, thumbnail_path) VALUES(?, 'vt', ?, ?, ?, ?)",
                (fid, i, float(i), f"data/frames/vt/d{i}.jpg", f"data/thumbnails/vt/d{i}.jpg"),
            )
            for _ in range(10):
                conn.execute(
                    "INSERT INTO objects(frame_id, label, confidence) VALUES(?, 'person', 0.9)",
                    (fid,),
                )
        # 1 target frame: 1 'person' + 1 'car'.
        conn.execute(
            "INSERT INTO frames(frame_id, video_id, frame_index, timestamp, "
            "frame_path, thumbnail_path) VALUES('vt_target', 'vt', 10, 10.0, "
            "'data/frames/vt/target.jpg', 'data/thumbnails/vt/target.jpg')"
        )
        conn.execute(
            "INSERT INTO objects(frame_id, label, confidence) VALUES('vt_target', 'person', 0.85)"
        )
        conn.execute(
            "INSERT INTO objects(frame_id, label, confidence) VALUES('vt_target', 'car', 0.95)"
        )
        conn.commit()
        conn.close()

        with mock.patch("backend.search.object_filter.get_connection", self._connect):
            results = filter_by_objects(
                [{"label": "person", "min_count": 1}, {"label": "car", "min_count": 1}],
                top_k=1,
            )

        frame_ids = [r["frame_id"] for r in results]
        self.assertIn(
            "vt_target",
            frame_ids,
            "Target frame (person+car) must not be dropped by per-criterion LIMIT",
        )

    def test_asr_clamp_excludes_frame_beyond_video_duration(self) -> None:
        """W5-F-7 (P1-8): the duration clamp must drop frames whose timestamp
        exceeds the video duration even when the ASR segment overruns it.

        Seed setup:
        - Video 'vc' with duration=10.0.
        - Frame 'vc_in' at ts=8.0 (within duration).
        - Frame 'vc_out' at ts=15.0 (beyond duration but within segment span).
        - One ASR segment start=4.0, end=20.0 (overruns the 10.0 duration).

        The clamp ``fr.timestamp <= MIN(s.end_time, COALESCE(v.duration, s.end_time))``
        caps the upper bound at min(20.0, 10.0)=10.0, so 'vc_out' (15.0) is
        excluded while 'vc_in' (8.0) is kept.
        """
        conn = self._connect()
        conn.execute(
            "INSERT INTO videos(video_id, filename, filepath, duration) "
            "VALUES('vc', 'vc.mp4', 'raw/vc.mp4', 10.0)"
        )
        conn.execute(
            "INSERT INTO frames(frame_id, video_id, frame_index, timestamp, "
            "frame_path, thumbnail_path) VALUES('vc_in', 'vc', 1, 8.0, "
            "'data/frames/vc/in.jpg', 'data/thumbnails/vc/in.jpg')"
        )
        conn.execute(
            "INSERT INTO frames(frame_id, video_id, frame_index, timestamp, "
            "frame_path, thumbnail_path) VALUES('vc_out', 'vc', 2, 15.0, "
            "'data/frames/vc/out.jpg', 'data/thumbnails/vc/out.jpg')"
        )
        conn.execute(
            "INSERT INTO asr_segments(video_id, start_time, end_time, transcript, "
            "transcript_normalized, transcript_unaccent, confidence) "
            "VALUES('vc', 4.0, 20.0, 'Xin chào thành phố', 'xin chào thành phố', "
            "'xin chao thanh pho', 0.9)"
        )
        conn.execute("INSERT INTO asr_fts(asr_fts) VALUES('rebuild')")
        conn.commit()
        conn.close()

        with mock.patch("backend.search.asr_search.get_connection", self._connect):
            results = search_asr(["chao"], top_k=10, video_ids=["vc"])

        frame_ids = [item["frame_id"] for item in results]
        self.assertIn("vc_in", frame_ids, "Frame within duration must be kept")
        self.assertNotIn(
            "vc_out",
            frame_ids,
            "Frame beyond video duration must be excluded by the clamp",
        )


class HybridChannelFallbackTest(unittest.TestCase):
    def test_missing_asr_object_keeps_vector_results(self) -> None:
        class _Engine:
            def search_by_text(self, query: str, top_k: int, video_ids=None) -> list[dict]:
                return [
                    {
                        "frame_id": "f1",
                        "video_id": "v1",
                        "timestamp": 1.0,
                        "rank": 1,
                        "score": 0.8,
                        "channel_scores": {"openclip": 0.8},
                        "evidence": {},
                    }
                ]

        warnings: list[str] = []
        with (
            mock.patch(
                "backend.search.hybrid_search.search_asr",
                side_effect=AsrIndexUnavailable("missing"),
            ),
            mock.patch(
                "backend.search.hybrid_search.filter_by_objects",
                side_effect=ObjectIndexUnavailable("missing"),
            ),
        ):
            results = hybrid_search(
                "red person speaking",
                top_k=10,
                filters={
                    "use_ocr": False,
                    "use_asr": True,
                    "use_objects": True,
                    "objects": [{"label": "person"}],
                },
                vector_engine=_Engine(),
                warnings=warnings,
            )

        self.assertEqual([item["frame_id"] for item in results], ["f1"])
        self.assertEqual(warnings, ["asr_data_not_available", "object_data_not_available"])
        self.assertEqual(results[0]["channel_scores"], {"openclip": 0.8})


if __name__ == "__main__":
    unittest.main()
