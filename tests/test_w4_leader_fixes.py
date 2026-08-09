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
        routes._ensure_channel_warnings(request, results, warnings, [{"label": "motorcycle"}])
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
            "INSERT INTO videos(video_id,filename,filepath,duration) VALUES('v1','v1.mp4',?,120.0)",
            (str(self.video_root / "sample_v001" / "v1.mp4"),),
        )
        self.conn.execute(
            "INSERT INTO videos(video_id,filename,filepath,duration) VALUES('v2','v2.mp4',?,60.0)",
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


class HitAtKTest(unittest.TestCase):
    """QĐ-W4-1: hit@10 metric — any relevant frame in top-K counts as a hit."""

    def test_hit_when_relevant_in_topk(self) -> None:
        from scripts.benchmark import hit_at_k

        retrieved = ["f1", "f2", "f9", "f4"]
        self.assertEqual(hit_at_k(retrieved, {"f9"}, 10), 1.0)

    def test_miss_when_relevant_outside_topk(self) -> None:
        from scripts.benchmark import hit_at_k

        retrieved = ["f1", "f2", "f3", "f4", "f5"]
        # Relevant only at rank 6 -> not in top-5.
        self.assertEqual(hit_at_k(retrieved, {"f6"}, 5), 0.0)

    def test_no_relevant_is_zero(self) -> None:
        from scripts.benchmark import hit_at_k

        self.assertEqual(hit_at_k(["f1"], set(), 10), 0.0)

    def test_k_zero_is_zero(self) -> None:
        from scripts.benchmark import hit_at_k

        self.assertEqual(hit_at_k(["f1"], {"f1"}, 0), 0.0)

    def test_hit_at_10_is_recall_oriented_vs_precision(self) -> None:
        from scripts.benchmark import hit_at_k, precision_at_k

        # 1 relevant among 10 retrieved: p@10 low (0.1) but hit@10 full (1.0).
        retrieved = [f"f{i}" for i in range(10)]
        self.assertEqual(precision_at_k(retrieved, {"f7"}, 10), 0.1)
        self.assertEqual(hit_at_k(retrieved, {"f7"}, 10), 1.0)


class KpiGateTest(unittest.TestCase):
    """P0 fix: milestone KPI must NOT be claimable on < 50 GT (QĐ-W4-1).

    A5 fix (2026-08-03): the BTC rules PDF supersedes QĐ-W4-1's hit@10/MRR
    gate with the official 5-step Final Score ladder (strategy doc H5) --
    `evaluate_kpi` now takes `mean_final_score` instead of
    `mean_hit10`/`mean_mrr`. This is a rules change, not a regression: the
    GT-sufficiency honesty gate these tests exist to guard is unchanged,
    only the scored quantity and its pass threshold (FINAL_SCORE_TARGET =
    0.50) are different.
    """

    def test_28_gt_real_good_numbers_is_not_claimable(self) -> None:
        from scripts.benchmark import evaluate_kpi

        # Even with a passing score, 28 GT cannot pass the milestone.
        gt_sufficient, kpi_pass = evaluate_kpi(
            quality_claimable=True, evaluated_gt_count=28, mean_final_score=0.9
        )
        self.assertFalse(gt_sufficient)
        self.assertIsNone(kpi_pass)

    def test_28_gt_real_low_score_is_null_not_false(self) -> None:
        from scripts.benchmark import evaluate_kpi

        # Low Final Score on 28 GT -> must be N/A, not FAIL, so a thin-GT
        # run never produces a milestone verdict at all.
        _, kpi_pass = evaluate_kpi(True, 28, 0.08)
        self.assertIsNone(kpi_pass)

    def test_50_gt_real_passing_score_passes(self) -> None:
        from scripts.benchmark import evaluate_kpi

        gt_sufficient, kpi_pass = evaluate_kpi(True, 50, 0.6)
        self.assertTrue(gt_sufficient)
        self.assertTrue(kpi_pass)

    def test_50_gt_real_failing_score_fails(self) -> None:
        from scripts.benchmark import evaluate_kpi

        _, kpi_pass = evaluate_kpi(True, 50, 0.4)
        self.assertFalse(kpi_pass)

    def test_50_gt_but_mock_run_is_not_claimable(self) -> None:
        from scripts.benchmark import evaluate_kpi

        # Enough GT but not an honest run (mock/fallback) -> null.
        gt_sufficient, kpi_pass = evaluate_kpi(
            quality_claimable=False, evaluated_gt_count=50, mean_final_score=0.9
        )
        self.assertTrue(gt_sufficient)
        self.assertIsNone(kpi_pass)


class RerankModeFieldTest(unittest.TestCase):
    """R1: rerank_mode must exist on SearchFilters (api_contract §2 drift fix)."""

    def test_default_is_frame(self) -> None:
        self.assertEqual(SearchFilters().rerank_mode, "frame")

    def test_clip_accepted(self) -> None:
        self.assertEqual(SearchFilters(rerank_mode="clip").rerank_mode, "clip")

    def test_invalid_mode_rejected(self) -> None:
        from pydantic import ValidationError

        with self.assertRaises(ValidationError):
            SearchFilters(rerank_mode="bogus")

    def test_rerank_mode_survives_model_dump(self) -> None:
        # routes.py dispatches filters via model_dump(); the field must carry
        # through so rerank.py (LLM) can read frame|clip.
        dumped = SearchFilters(use_rerank=True, rerank_mode="clip").model_dump()
        self.assertEqual(dumped["rerank_mode"], "clip")


class RerankDispatchWiring(unittest.TestCase):
    """W4 Bước 7: Leader-owned _dispatch_rerank hook in routes.py."""

    def _results(self) -> list[dict]:
        return [
            {
                "frame_id": "f1",
                "video_id": "v1",
                "timestamp": 1.0,
                "score": 0.9,
                "frame_path": "x.jpg",
                "channel_scores": {},
            }
        ]

    def test_vlm_unavailable_is_noop_with_warning(self) -> None:
        request = SearchRequest(query="xe máy", filters=SearchFilters(use_rerank=True))
        results = self._results()
        warnings: list[str] = []
        models: list[str] = []
        with mock.patch("backend.search.rerank_model.vlm_available", return_value=False):
            out = routes._dispatch_rerank(
                request, results, {"query_vi": "xe máy"}, warnings, models
            )
        # Skip-path preserves results exactly; no model attributed.
        self.assertEqual(out, results)
        self.assertIn("vlm_unavailable", warnings)
        self.assertEqual(models, [])

    def test_exception_falls_back_with_warning(self) -> None:
        request = SearchRequest(query="xe máy", filters=SearchFilters(use_rerank=True))
        results = self._results()
        warnings: list[str] = []
        models: list[str] = []
        with mock.patch("backend.search.rerank.rerank_results", side_effect=RuntimeError("boom")):
            out = routes._dispatch_rerank(request, results, {"query_vi": "q"}, warnings, models)
        # VLM error never fails search — fused results survive.
        self.assertEqual(out, results)
        self.assertIn("rerank_failed", warnings)

    def test_meta_warnings_and_model_are_merged(self) -> None:
        request = SearchRequest(query="xe máy", filters=SearchFilters(use_rerank=True))
        fake_out = {
            "results": [{"frame_id": "f9"}],
            "meta": {
                "model_used": "qwen2.5-vl-7b",
                "rerank_skipped": False,
                "warnings": ["clip_mode_downgraded"],
            },
        }
        warnings: list[str] = []
        models: list[str] = []
        with mock.patch("backend.search.rerank.rerank_results", return_value=fake_out):
            out = routes._dispatch_rerank(
                request, self._results(), {"query_vi": "q"}, warnings, models
            )
        self.assertEqual(out, fake_out["results"])
        self.assertIn("clip_mode_downgraded", warnings)
        self.assertIn("rerank:qwen2.5-vl-7b", models)


if __name__ == "__main__":
    unittest.main()
