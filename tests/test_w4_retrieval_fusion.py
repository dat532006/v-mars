"""Tests for W4 retrieval fusion and keyword routing."""

from __future__ import annotations

import unittest
from unittest import mock

from backend.search import hybrid_search


class StubEngine:
    def search_by_text(self, query: str, top_k: int = 20, video_ids=None) -> list[dict]:
        return [
            {
                "frame_id": "f1",
                "video_id": "v1",
                "timestamp": 1.0,
                "rank": 1,
                "score": 0.9,
                "channel_scores": {"openclip": 0.9},
                "evidence": {},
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
        ][:top_k]


class W4HybridFusionTest(unittest.TestCase):
    def test_explicit_keywords_are_preserved(self) -> None:
        with (
            mock.patch.object(hybrid_search, "search_ocr", return_value=[]) as ocr,
            mock.patch.object(hybrid_search, "search_asr", return_value=[]) as asr,
        ):
            hybrid_search.hybrid_search(
                query="ignored",
                ocr_keywords=["UBND PHUONG 5"],
                asr_keywords=["climate change"],
                filters={
                    "use_openclip": False,
                    "use_ocr": True,
                    "use_asr": True,
                    "use_objects": False,
                    "fusion_method": "rrf",
                },
                vector_engine=StubEngine(),
            )

        self.assertEqual(ocr.call_args.args[0], ["UBND PHUONG 5"])
        self.assertEqual(asr.call_args.args[0], ["climate change"])

    def test_fallback_keywords_drop_full_phrase_stopwords_and_cap(self) -> None:
        keywords = hybrid_search._pick_ocr_keywords(  # noqa: SLF001
            "the person with a red motorbike on the road in Vietnam near market",
            None,
            None,
        )

        self.assertLessEqual(len(keywords), hybrid_search.FALLBACK_KEYWORD_LIMIT)
        self.assertNotIn("the", keywords)
        self.assertNotIn("with", keywords)
        self.assertNotIn(
            "the person with a red motorbike on the road in Vietnam near market", keywords
        )
        self.assertIn("person", keywords)

    def test_search_strategy_boost_changes_weighted_ranking(self) -> None:
        ocr_result = [
            {
                "frame_id": "f2",
                "video_id": "v1",
                "timestamp": 2.0,
                "rank": 1,
                "score": 5.0,
                "channel_scores": {"ocr": 5.0},
                "evidence": {"ocr_matches": [{"text": "VINFAST"}]},
            }
        ]
        with mock.patch.object(hybrid_search, "search_ocr", return_value=ocr_result):
            fused = hybrid_search.hybrid_search(
                query="vinfast sign",
                query_type="visual",
                filters={
                    "use_openclip": True,
                    "use_ocr": True,
                    "use_asr": False,
                    "use_objects": False,
                    "fusion_method": "weighted",
                },
                search_strategy={"boost_visual": 1.0, "boost_ocr": 10.0},
                vector_engine=StubEngine(),
            )

        self.assertEqual(fused[0]["frame_id"], "f2")
        self.assertEqual(fused[0]["fusion_method"], "weighted")

    def test_siglip_missing_warns_without_crashing(self) -> None:
        warnings: list[str] = []

        fused = hybrid_search.hybrid_search(
            query="visual query",
            filters={
                "use_openclip": True,
                "use_siglip": True,
                "use_ocr": False,
                "use_asr": False,
                "use_objects": False,
                "fusion_method": "weighted",
            },
            query_type="visual",
            vector_engine=StubEngine(),
            warnings=warnings,
        )

        self.assertIn("siglip_data_not_available", warnings)
        self.assertEqual(fused[0]["channel_scores"], {"openclip": 0.9})


if __name__ == "__main__":
    unittest.main()
