"""W3 Leader integration tests: schema gate, /api/frame ASR/object detail,
multi-channel dispatch warnings, no-overclaim channel reporting, benchmark honesty.

Covers Leader-owned W3 changes only (schema.sql, backend/api/routes.py,
scripts/benchmark.py). Channel logic inside backend/search/* is Retrieval-owned.
"""

from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path

from backend.api import routes
from backend.api.models import SearchFilters, SearchRequest

SCHEMA_SQL = Path("backend/database/schema.sql").read_text(encoding="utf-8")


def _fresh_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_SQL)
    return conn


def _seed(conn: sqlite3.Connection) -> None:
    conn.execute(
        "INSERT INTO videos(video_id,filename,filepath) VALUES('v1','v1.mp4','data/raw/v1.mp4')"
    )
    conn.execute(
        "INSERT INTO frames(frame_id,video_id,frame_index,timestamp,frame_path) "
        "VALUES('v1_f0001','v1',1,5.0,'p.jpg')"
    )
    conn.execute(
        "INSERT INTO frames(frame_id,video_id,frame_index,timestamp,frame_path) "
        "VALUES('v1_f0002','v1',2,99.0,'p2.jpg')"
    )
    conn.commit()


class SchemaGateTest(unittest.TestCase):
    def test_unaccent_columns_present(self) -> None:
        conn = _fresh_conn()
        ocr_cols = {r["name"] for r in conn.execute("PRAGMA table_info(ocr_results)")}
        asr_cols = {r["name"] for r in conn.execute("PRAGMA table_info(asr_segments)")}
        self.assertIn("text_unaccent", ocr_cols)
        self.assertIn("transcript_unaccent", asr_cols)
        conn.close()

    def test_asr_fts_accent_insensitive_match(self) -> None:
        conn = _fresh_conn()
        _seed(conn)
        conn.execute(
            "INSERT INTO asr_segments(video_id,start_time,end_time,transcript,"
            "transcript_normalized,transcript_unaccent) "
            "VALUES('v1',0,2,'Xin chao','xin chào','xin chao')"
        )
        conn.execute("INSERT INTO asr_fts(asr_fts) VALUES('rebuild')")
        with_accent = conn.execute(
            "SELECT count(*) FROM asr_fts WHERE asr_fts MATCH 'chào'"
        ).fetchone()[0]
        no_accent = conn.execute(
            "SELECT count(*) FROM asr_fts WHERE asr_fts MATCH 'chao'"
        ).fetchone()[0]
        self.assertEqual(with_accent, 1)
        self.assertEqual(no_accent, 1)
        conn.close()


class FrameEvidenceTest(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = _fresh_conn()
        _seed(self.conn)
        self.conn.execute(
            "INSERT INTO asr_segments(video_id,start_time,end_time,transcript,"
            "transcript_normalized,transcript_unaccent) VALUES('v1',4.0,6.0,'A','a','a')"
        )
        self.conn.execute(
            "INSERT INTO objects(frame_id,label,bbox_x,bbox_y,bbox_w,bbox_h,confidence,"
            "color_primary,area_ratio,position) VALUES('v1_f0001','person',1,2,3,4,0.9,'red',0.2,'center')"
        )
        self.conn.execute(
            "INSERT INTO objects(frame_id,label,confidence) VALUES('v1_f0001','car',0.8)"
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()

    def test_asr_covering_segment(self) -> None:
        matches, warning = routes._query_asr_evidence(self.conn, "v1", 5.0)
        self.assertEqual(len(matches), 1)
        self.assertIsNone(warning)
        self.assertEqual(matches[0]["start_time"], 4.0)

    def test_asr_no_cover_but_video_has_data(self) -> None:
        matches, warning = routes._query_asr_evidence(self.conn, "v1", 99.0)
        self.assertEqual(matches, [])
        self.assertIsNone(warning)  # data exists, frame just silent

    def test_asr_missing_video(self) -> None:
        matches, warning = routes._query_asr_evidence(self.conn, "v_missing", 1.0)
        self.assertEqual(matches, [])
        self.assertEqual(warning, "asr_data_not_available")

    def test_objects_per_instance(self) -> None:
        matches, warning = routes._query_object_evidence(self.conn, "v1_f0001")
        self.assertEqual(len(matches), 2)  # one row per instance, count derives from COUNT(*)
        self.assertEqual({m["label"] for m in matches}, {"person", "car"})
        self.assertIsNone(warning)

    def test_objects_missing_frame(self) -> None:
        matches, warning = routes._query_object_evidence(self.conn, "v1_f0002")
        self.assertEqual(matches, [])
        self.assertEqual(warning, "object_data_not_available")


class NeighborContextTest(unittest.TestCase):
    """Temporal neighbor strip for /api/frame (Leader W3 frame-neighbors)."""

    def setUp(self) -> None:
        self.conn = _fresh_conn()
        self.conn.execute(
            "INSERT INTO videos(video_id,filename,filepath) VALUES('v9','v9.mp4','data/raw/v9.mp4')"
        )
        # 8 frames at ts=1..8; shot_a for f1-f4, shot_b for f5-f8 (boundary before f5).
        for i in range(1, 9):
            shot = "shot_a" if i <= 4 else "shot_b"
            self.conn.execute(
                "INSERT INTO frames(frame_id,video_id,frame_index,timestamp,"
                "frame_path,thumbnail_path,shot_id) VALUES(?,?,?,?,?,?,?)",
                (f"v9_f{i:04d}", "v9", i, float(i), f"f{i}.jpg", f"t{i}.jpg", shot),
            )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()

    def test_mid_strip_caps_and_current(self) -> None:
        ctx, warning = routes._query_neighbor_context(self.conn, "v9", 6.0, "v9_f0006")
        self.assertIsNone(warning)
        self.assertIsNotNone(ctx)
        self.assertEqual(
            [n["frame_id"] for n in ctx["before"]],
            ["v9_f0001", "v9_f0002", "v9_f0003", "v9_f0004", "v9_f0005"],
        )
        self.assertEqual(ctx["current"]["frame_id"], "v9_f0006")
        self.assertEqual([n["frame_id"] for n in ctx["after"]], ["v9_f0007", "v9_f0008"])

    def test_before_ascending_order(self) -> None:
        ctx, _ = routes._query_neighbor_context(self.conn, "v9", 6.0, "v9_f0006")
        ts = [n["timestamp"] for n in ctx["before"]]
        self.assertEqual(ts, sorted(ts))

    def test_shot_boundary_flag(self) -> None:
        ctx, _ = routes._query_neighbor_context(self.conn, "v9", 6.0, "v9_f0006")
        strip = ctx["before"] + [ctx["current"]] + ctx["after"]
        flags = {n["frame_id"]: n.get("is_shot_boundary_before", False) for n in strip}
        self.assertTrue(flags["v9_f0005"])  # shot_a -> shot_b
        self.assertFalse(flags["v9_f0006"])  # both shot_b
        self.assertFalse(flags["v9_f0001"])  # first item has no predecessor

    def test_start_of_video_fewer_before(self) -> None:
        ctx, warning = routes._query_neighbor_context(self.conn, "v9", 1.0, "v9_f0001")
        self.assertIsNone(warning)
        self.assertEqual(ctx["before"], [])
        self.assertEqual(ctx["current"]["frame_id"], "v9_f0001")
        self.assertEqual(len(ctx["after"]), 5)

    def test_missing_anchor_returns_none_no_warning(self) -> None:
        ctx, warning = routes._query_neighbor_context(self.conn, "v9", 1.0, "v9_fmissing")
        self.assertIsNone(ctx)
        self.assertIsNone(warning)

    def test_query_failure_warning(self) -> None:
        self.conn.close()  # force an operational error inside the helper
        ctx, warning = routes._query_neighbor_context(self.conn, "v9", 1.0, "v9_f0001")
        self.assertIsNone(ctx)
        self.assertEqual(warning, "neighbors_query_failed")


class ChannelReportingTest(unittest.TestCase):
    def _req(self) -> SearchRequest:
        return SearchRequest(
            query="q", filters=SearchFilters(use_ocr=True, use_asr=True, use_objects=True)
        )

    def test_no_overclaim_on_vector_only(self) -> None:
        results = [{"frame_id": "f1", "channel_scores": {"openclip": 0.8, "ocr": 0.5}}]
        models = ["mock"]
        routes._report_channels(self._req(), results, models, [])
        self.assertIn("ocr_bm25", models)
        self.assertNotIn("asr_bm25", models)
        self.assertNotIn("object_filter", models)

    def test_reports_channels_with_real_scores(self) -> None:
        results = [
            {"frame_id": "f1", "channel_scores": {"openclip": 0.8, "asr": 0.6, "object": 1.0}}
        ]
        models = ["mock"]
        routes._report_channels(self._req(), results, models, [])
        self.assertEqual(set(models), {"mock", "ocr_bm25", "asr_bm25", "object_filter"})

    def test_ensure_channel_warnings_emits_data_missing(self) -> None:
        # W4 RT-P2-1: object warning only fires when the request carries object
        # criteria; a plain-text query gets the ASR warning only.
        results = [{"frame_id": "f1", "channel_scores": {"openclip": 0.8}}]
        warnings: list[str] = []
        routes._ensure_channel_warnings(self._req(), results, warnings)
        self.assertIn("asr_data_not_available", warnings)
        self.assertNotIn("object_data_not_available", warnings)

    def test_ensure_channel_warnings_object_with_criteria(self) -> None:
        request = SearchRequest(
            query="q",
            filters=SearchFilters(
                use_ocr=True,
                use_asr=True,
                use_objects=True,
                objects=[{"label": "car"}],
            ),
        )
        results = [{"frame_id": "f1", "channel_scores": {"openclip": 0.8, "asr": 0.6}}]
        warnings: list[str] = []
        routes._ensure_channel_warnings(request, results, warnings)
        self.assertIn("object_data_not_available", warnings)

    def test_ensure_channel_warnings_skips_contributed(self) -> None:
        results = [{"frame_id": "f1", "channel_scores": {"openclip": 0.8, "asr": 0.6}}]
        warnings: list[str] = []
        routes._ensure_channel_warnings(self._req(), results, warnings)
        self.assertNotIn("asr_data_not_available", warnings)
        self.assertNotIn("object_data_not_available", warnings)  # no criteria sent

    def test_ensure_channel_warnings_skips_engine_failure(self) -> None:
        results = [{"frame_id": "f1", "channel_scores": {"openclip": 0.8}}]
        warnings = ["ocr_engine_failed"]
        routes._ensure_channel_warnings(self._req(), results, warnings)
        self.assertEqual(warnings, ["ocr_engine_failed"])


class BenchmarkClassifierTest(unittest.TestCase):
    def test_data_missing_classified(self) -> None:
        from scripts.benchmark import classify_ocr_status

        status = classify_ocr_status("true", ["ocr_data_not_available"], ["openclip_faiss"])
        self.assertEqual(status, "fallback_data_missing")

    def test_use_ocr_false_builds_clean_vector_only_filters(self) -> None:
        from scripts.benchmark import build_search_filters, requested_channels

        filters = build_search_filters(None, "false")
        self.assertEqual(
            filters,
            {
                "use_openclip": True,
                "use_siglip": False,
                "use_ocr": False,
                "use_asr": False,
                "use_objects": False,
                "use_caption": False,
            },
        )
        self.assertEqual(requested_channels(filters), set())

    def test_hybrid_config_requests_all_w3_text_channels(self) -> None:
        from scripts.benchmark import build_search_filters, requested_channels

        filters = build_search_filters("hybrid", None)
        self.assertEqual(requested_channels(filters), {"ocr", "asr", "object"})


if __name__ == "__main__":
    unittest.main()
