"""W4 Leader fix tests (per w3_milestone_system_review_and_fix_contract.md).

Covers Leader-owned changes only:
- LD-P1-1: /api/search autoparse wiring (query_parser fallback when the caller
  sends no query_en) + translation warning on every path.
- LD-P2-1: /api/video/{id}/preview resolution helper.
Channel/fusion logic stays Retrieval-owned; parser internals stay LLM-owned.
"""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from backend.api import routes
from backend.api.models import SearchFilters, SearchRequest

SCHEMA_SQL = Path("backend/database/schema.sql").read_text(encoding="utf-8")


def _fresh_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA_SQL)
    return conn


class AutoparseTest(unittest.TestCase):
    def test_caller_payload_skips_autoparse(self) -> None:
        request = SearchRequest(query="xe máy", query_en="a motorbike")
        warnings: list[str] = []
        self.assertIsNone(routes._autoparse_search_payload(request, warnings))
        self.assertEqual(warnings, [])

    def test_vietnamese_query_autoparses_to_english(self) -> None:
        request = SearchRequest(query="xe máy màu đỏ trên đường")
        warnings: list[str] = []
        payload = routes._autoparse_search_payload(request, warnings)
        self.assertIsNotNone(payload)
        self.assertTrue(payload["query_en"])
        self.assertNotIn("translation_not_available", warnings)
        # Raw Vietnamese must not be the vector query anymore.
        self.assertEqual(routes._get_vector_query(request, payload), payload["query_en"])

    def test_parser_failure_warns_and_falls_back(self) -> None:
        request = SearchRequest(query="xe máy màu đỏ")
        warnings: list[str] = []
        with mock.patch(
            "backend.search.query_parser.build_search_payload",
            side_effect=RuntimeError("boom"),
        ):
            payload = routes._autoparse_search_payload(request, warnings)
        self.assertIsNone(payload)
        self.assertIn("translation_not_available", warnings)
        self.assertEqual(routes._get_vector_query(request, payload), request.query)

    def test_query_plan_carries_parser_fields_additively(self) -> None:
        request = SearchRequest(query="xe máy màu đỏ trên đường")
        warnings: list[str] = []
        payload = routes._autoparse_search_payload(request, warnings)
        plan = routes._build_query_plan(request, payload)
        # W2/W3 contract keys keep their meaning.
        self.assertEqual(plan["query_type"], "hybrid")  # default filters: multichannel
        # Wired post LLM-P1-1: parser labels are detector-safe (COCO subset).
        self.assertEqual(plan["objects"], ["motorcycle"])
        # Additive W4 fields are present for transparency/RT-P1-1 consumption.
        self.assertEqual(plan["parse_method"], "regex_fallback")
        self.assertIn("boost_visual", plan["search_strategy"])
        self.assertEqual(plan["query_en"], payload["query_en"])

    def test_vector_only_filters_keep_visual_query_type(self) -> None:
        request = SearchRequest(
            query="xe máy",
            filters=SearchFilters(use_ocr=False, use_asr=False, use_objects=False),
        )
        plan = routes._build_query_plan(request, None)
        self.assertEqual(plan["query_type"], "visual")


class ObjectCriteriaWiringTest(unittest.TestCase):
    """LD follow-up sau LLM-P1-1: wire query_plan.objects vào object_filter."""

    def _payload(self, query: str) -> dict:
        request = SearchRequest(query=query)
        return request, routes._autoparse_search_payload(request, [])

    def test_parser_labels_become_filter_criteria(self) -> None:
        request, payload = self._payload("xe máy màu đỏ trên đường")
        criteria = routes._get_object_criteria(request, payload)
        self.assertEqual(criteria, [{"label": "motorcycle"}])

    def test_object_counts_map_to_min_count(self) -> None:
        request, payload = self._payload("Tìm cảnh có 2 xe máy trên đường")
        criteria = routes._get_object_criteria(request, payload)
        self.assertEqual(criteria, [{"label": "motorcycle", "min_count": 2}])

    def test_caller_filters_objects_take_precedence(self) -> None:
        request = SearchRequest(
            query="xe máy màu đỏ",
            filters=SearchFilters(objects=[{"label": "person", "min_count": 3}]),
        )
        payload = routes._autoparse_search_payload(request, [])
        criteria = routes._get_object_criteria(request, payload)
        self.assertEqual(criteria, [{"label": "person", "min_count": 3}])

    def test_no_parser_no_criteria(self) -> None:
        request = SearchRequest(query="a red motorbike", query_en="a red motorbike")
        self.assertEqual(routes._get_object_criteria(request, None), [])

    def test_parser_criteria_enable_object_warning(self) -> None:
        # Channel enabled via parser criteria but contributed nothing -> warn.
        request = SearchRequest(query="xe máy màu đỏ")
        results = [{"frame_id": "f1", "channel_scores": {"openclip": 0.8, "asr": 0.6}}]
        warnings: list[str] = []
        routes._ensure_channel_warnings(
            request, results, warnings, [{"label": "motorcycle"}]
        )
        self.assertIn("object_data_not_available", warnings)


class VideoPreviewTest(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = _fresh_conn()
        self.tmp = tempfile.TemporaryDirectory()
        self.video_root = Path(self.tmp.name)
        clipped_dir = self.video_root / "sample_v001_clipped"
        clipped_dir.mkdir(parents=True)
        (clipped_dir / "v1.mp4").write_bytes(b"fake")
        self.conn.execute(
            "INSERT INTO videos(video_id,filename,filepath,duration) "
            "VALUES('v1','v1.mp4',?,120.0)",
            (str(self.video_root / "sample_v001" / "v1.mp4"),),
        )
        self.conn.execute(
            "INSERT INTO videos(video_id,filename,filepath,duration) "
            "VALUES('v2','v2.mp4',?,60.0)",
            (str(self.video_root / "sample_v001" / "v2.mp4"),),
        )
        self.conn.commit()
        self._patch = mock.patch.object(routes.settings, "video_dir", str(self.video_root))
        self._patch.start()

    def tearDown(self) -> None:
        self._patch.stop()
        self.conn.close()
        self.tmp.cleanup()

    def test_prefers_clipped_release_file(self) -> None:
        data, warning = routes._resolve_video_preview(self.conn, "v1", 30.0, 10.0)
        self.assertIsNone(warning)
        self.assertEqual(data["video_url"], "/videos/sample_v001_clipped/v1.mp4")
        self.assertEqual(data["start"], 30.0)
        self.assertEqual(data["end"], 40.0)

    def test_window_clamped_to_duration(self) -> None:
        data, _ = routes._resolve_video_preview(self.conn, "v1", 115.0, 10.0)
        self.assertEqual(data["end"], 120.0)

    def test_missing_file_warns(self) -> None:
        data, warning = routes._resolve_video_preview(self.conn, "v2", 0.0, 10.0)
        self.assertIsNone(data)
        self.assertEqual(warning, "video_file_not_available")

    def test_missing_video_row(self) -> None:
        data, warning = routes._resolve_video_preview(self.conn, "nope", 0.0, 10.0)
        self.assertIsNone(data)
        self.assertIsNone(warning)


class DemoDurationFromManifestTest(unittest.TestCase):
    """B2: init_db --demo phải lấy duration THẬT từ manifest, không hardcode 120."""

    def test_demo_durations_match_manifest(self) -> None:
        import csv

        from scripts import init_db

        conn = _fresh_conn()
        init_db.insert_demo_data(conn)
        db = dict(conn.execute("SELECT video_id, duration FROM videos"))
        man = {
            r["video_id"]: float(r["duration"])
            for r in csv.DictReader(
                Path("data/manifests/sample_manifest.csv").open(encoding="utf-8")
            )
        }
        # v002..v005 từng bị hardcode 120 -> phải khớp manifest sau fix
        for vid in ("video_002", "video_003", "video_004", "video_005"):
            self.assertAlmostEqual(db[vid], man[vid], places=2)
        self.assertNotEqual(db["video_002"], 120.0)
        conn.close()


class BenchmarkClassifierW4Test(unittest.TestCase):
    """RT-P2-1: systemic data-missing vs per-query no-match."""

    def test_systemic_missing_flags_fallback(self) -> None:
        from scripts.benchmark import missing_requested_channel

        self.assertTrue(
            missing_requested_channel({"asr"}, {"asr": 60}, 60),
        )

    def test_single_query_no_match_is_not_fallback(self) -> None:
        from scripts.benchmark import missing_requested_channel

        self.assertFalse(
            missing_requested_channel({"asr", "ocr", "object"}, {"asr": 1}, 60),
        )

    def test_unrequested_channel_ignored(self) -> None:
        from scripts.benchmark import missing_requested_channel

        self.assertFalse(
            missing_requested_channel({"ocr"}, {"asr": 60}, 60),
        )

    def test_zero_completed_queries_safe(self) -> None:
        from scripts.benchmark import missing_requested_channel

        self.assertFalse(missing_requested_channel({"asr"}, {"asr": 0}, 0))


if __name__ == "__main__":
    unittest.main()
