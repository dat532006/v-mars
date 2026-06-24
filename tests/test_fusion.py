"""Tests for W3 retrieval fusion utilities."""

from __future__ import annotations

import copy
import unittest

from backend.search.fusion import (
    fuse_channel_results,
    resolve_fusion_weights,
    rrf,
    rrf_fuse,
    weighted_fuse,
)


class RrfFusionTest(unittest.TestCase):
    def test_rrf_is_deterministic_by_rank(self) -> None:
        fused = rrf([["f1", "f2"], ["f2", "f3"]], k=60)

        self.assertEqual([frame_id for frame_id, _ in fused], ["f2", "f1", "f3"])
        self.assertAlmostEqual(fused[0][1], 1 / 62 + 1 / 61)
        self.assertAlmostEqual(fused[1][1], 1 / 61)

    def test_rrf_fuse_preserves_scores_evidence_and_input(self) -> None:
        channel_results = {
            "openclip": [
                {
                    "frame_id": "f1",
                    "video_id": "v1",
                    "timestamp": 1.0,
                    "rank": 1,
                    "score": 0.9,
                    "thumbnail_url": "/thumbs/f1.jpg",
                    "frame_url": "/frames/f1.jpg",
                    "channel_scores": {"openclip": 0.9},
                    "evidence": {"ocr_matches": []},
                },
                {
                    "frame_id": "f2",
                    "video_id": "v1",
                    "timestamp": 2.0,
                    "rank": 2,
                    "score": 0.8,
                    "channel_scores": {"openclip": 0.8},
                    "evidence": {},
                },
            ],
            "ocr": [
                {
                    "frame_id": "f2",
                    "video_id": "v1",
                    "timestamp": 2.0,
                    "rank": 1,
                    "score": 0.7,
                    "channel_scores": {"ocr": 0.7},
                    "evidence": {"ocr_matches": [{"text": "UBND"}]},
                }
            ],
        }
        original = copy.deepcopy(channel_results)

        fused = rrf_fuse(channel_results, top_k=10, k=60)

        self.assertEqual(channel_results, original)
        self.assertEqual([item["frame_id"] for item in fused], ["f2", "f1"])
        self.assertEqual(fused[0]["rank"], 1)
        self.assertAlmostEqual(fused[0]["score"], 1 / 62 + 1 / 61)
        self.assertEqual(fused[0]["channel_scores"], {"openclip": 0.8, "ocr": 0.7})
        self.assertEqual(fused[0]["evidence"]["ocr_matches"], [{"text": "UBND"}])

    def test_weighted_fuse_normalizes_per_channel_and_preserves_input(self) -> None:
        channel_results = {
            "openclip": [
                {"frame_id": "f1", "video_id": "v1", "timestamp": 1, "score": 0.9},
                {"frame_id": "f2", "video_id": "v1", "timestamp": 2, "score": 0.8},
            ],
            "ocr": [
                {
                    "frame_id": "f2",
                    "video_id": "v1",
                    "timestamp": 2,
                    "score": 42.0,
                    "channel_scores": {"ocr": 42.0},
                    "evidence": {"ocr_matches": [{"text": "VINFAST"}]},
                }
            ],
        }
        original = copy.deepcopy(channel_results)

        fused = weighted_fuse(channel_results, {"openclip": 0.3, "ocr": 0.7}, top_k=10)

        self.assertEqual(channel_results, original)
        self.assertEqual([item["frame_id"] for item in fused], ["f2", "f1"])
        self.assertEqual(fused[0]["fusion_method"], "weighted")
        # W5-F-1 (P0-2): max-normalization: OCR single hit → 42/42=1.0 (unchanged);
        # openclip f2 → 0.8/0.9≈0.889; f2 score = 0.7*1.0 + 0.3*0.889 ≈ 0.967.
        # (Old min-max gave f2=0.7 because openclip contribution was 0 at the min.)
        self.assertGreater(fused[0]["score"], fused[1]["score"])  # f2 still ranks first
        self.assertAlmostEqual(fused[0]["score"], 0.7 * 1.0 + 0.3 * (0.8 / 0.9), places=5)
        self.assertEqual(fused[0]["evidence"]["ocr_matches"], [{"text": "VINFAST"}])

    def test_weight_config_applies_query_strategy_boosts(self) -> None:
        weights = resolve_fusion_weights(
            "visual",
            {"boost_visual": 1.0, "boost_ocr": 10.0, "boost_asr": 0.0},
        )

        self.assertGreater(weights["ocr"], weights["openclip"])
        self.assertEqual(weights["asr"], 0.0)
        self.assertAlmostEqual(sum(weights.values()), 1.0)

    def test_fuse_channel_results_uses_default_preset_for_unknown_query_type(self) -> None:
        # W5-F-6 (P1-3): "unknown" now resolves via "default" preset (openclip-dominant weighted).
        # RRF fallback only fires when NO preset at all resolves (e.g. nil config).
        fused = fuse_channel_results(
            {
                "openclip": [{"frame_id": "f1", "video_id": "v1", "timestamp": 1, "score": 0.9}],
                "ocr": [{"frame_id": "f2", "video_id": "v1", "timestamp": 2, "score": 0.9}],
            },
            method="auto",
            query_type="unknown",
        )

        self.assertEqual(fused[0]["fusion_method"], "weighted")


if __name__ == "__main__":
    unittest.main()
