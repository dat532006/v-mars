"""W4 Leader fix tests (per w3_milestone_system_review_and_fix_contract.md).

Covers Leader-owned changes only:
- LD-P1-1: /api/search autoparse wiring (query_parser fallback when the caller
  sends no query_en) + translation warning on every path.
Channel/fusion logic stays Retrieval-owned; parser internals stay LLM-owned.
"""

from __future__ import annotations

import unittest
from unittest import mock

from backend.api import routes
from backend.api.models import SearchFilters, SearchRequest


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
        self.assertEqual(plan["objects"], [])  # gated until LLM-P1-1 lexicon fix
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


if __name__ == "__main__":
    unittest.main()
