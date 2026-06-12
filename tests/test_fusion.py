"""Tests for W3 retrieval fusion utilities."""

from __future__ import annotations

import copy
import unittest

from backend.search.fusion import rrf, rrf_fuse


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


if __name__ == "__main__":
    unittest.main()
