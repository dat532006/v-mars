"""Tests for W4 similar-frame search."""

from __future__ import annotations

import unittest

from backend.search.similar_search import search_similar


class StubEngine:
    engine_name = "mock"

    def search_by_frame(self, frame_id: str, top_k: int = 20) -> list[dict]:
        return [
            {"frame_id": frame_id, "video_id": "v1", "timestamp": 1, "rank": 1, "score": 1.0},
            {"frame_id": "v1_f0002", "video_id": "v1", "timestamp": 2, "rank": 2, "score": 0.9},
            {"frame_id": "v2_f0001", "video_id": "v2", "timestamp": 1, "rank": 3, "score": 0.8},
        ][:top_k]


class SiglipStubEngine(StubEngine):
    def search_siglip_by_frame(self, frame_id: str, top_k: int = 20) -> list[dict]:
        return [
            {
                "frame_id": "v1_f0003",
                "video_id": "v1",
                "timestamp": 3,
                "rank": 1,
                "score": 0.95,
                "channel_scores": {"siglip": 0.95},
            }
        ][:top_k]


class SiglipAnchorMissingStubEngine(StubEngine):
    """SigLIP index available but anchor frame is not indexed — returns empty list."""

    siglip_available = True

    def search_siglip_by_frame(self, frame_id: str, top_k: int = 20) -> list[dict]:
        return []


class SimilarSearchTest(unittest.TestCase):
    def test_filters_anchor_and_scope(self) -> None:
        results = search_similar("v1_f0001", top_k=5, video_ids=["v1"], engine=StubEngine())

        self.assertEqual([item["frame_id"] for item in results], ["v1_f0002"])
        self.assertEqual(results[0]["rank"], 1)

    def test_unknown_model_falls_back_to_openclip(self) -> None:
        warnings: list[str] = []

        results = search_similar(
            "v1_f0001",
            top_k=5,
            model="unknown",
            engine=StubEngine(),
            warnings=warnings,
        )

        self.assertEqual(warnings, ["similar_model_defaulted_to_openclip"])
        self.assertEqual(results[0]["frame_id"], "v1_f0002")

    def test_siglip_model_uses_siglip_index_when_available(self) -> None:
        results = search_similar("v1_f0001", top_k=5, model="siglip", engine=SiglipStubEngine())

        self.assertEqual(results[0]["frame_id"], "v1_f0003")
        self.assertEqual(results[0]["channel_scores"], {"siglip": 0.95})

    def test_siglip_missing_warns_and_falls_back(self) -> None:
        warnings: list[str] = []

        results = search_similar(
            "v1_f0001",
            top_k=5,
            model="siglip",
            engine=StubEngine(),
            warnings=warnings,
        )

        self.assertEqual(warnings, ["siglip_data_not_available"])
        self.assertEqual(results[0]["frame_id"], "v1_f0002")

    def test_siglip_anchor_not_indexed_warns_and_falls_back_to_openclip(self) -> None:
        """Anchor not in SigLIP index → warn siglip_anchor_not_indexed + use OpenCLIP results."""
        warnings: list[str] = []

        results = search_similar(
            "v1_f0001",
            top_k=5,
            model="siglip",
            engine=SiglipAnchorMissingStubEngine(),
            warnings=warnings,
        )

        self.assertIn("siglip_anchor_not_indexed", warnings)
        self.assertNotIn("siglip_data_not_available", warnings)
        # fallback should return OpenCLIP results (non-empty, anchor excluded)
        self.assertGreater(len(results), 0)
        self.assertEqual(results[0]["frame_id"], "v1_f0002")


if __name__ == "__main__":
    unittest.main()
