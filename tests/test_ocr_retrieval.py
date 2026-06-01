"""Fixture tests for W2 OCR text index/search/hybrid retrieval."""

from __future__ import annotations

import json
import shutil
import unittest
from pathlib import Path


class OcrRetrievalTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(".tmp_tests/ocr_retrieval").resolve()
        if self.root.exists():
            shutil.rmtree(self.root, ignore_errors=True)
        self.root.mkdir(parents=True, exist_ok=True)
        self.metadata_dir = self.root / "metadata"
        self.ocr_dir = self.root / "ocr"
        self.metadata_dir.mkdir()
        self.ocr_dir.mkdir()
        self.db_path = self.root / "vmars_test.db"

        frames = [
            {
                "frame_id": "video_001_f0000",
                "timestamp": 1.0,
                "frame_path": "data/frames/video_001/frame_0000_1.000s.jpg",
                "thumbnail_path": "data/thumbnails/video_001/thumb_0000.jpg",
            },
            {
                "frame_id": "video_001_f0001",
                "timestamp": 2.0,
                "frame_path": "data/frames/video_001/frame_0001_2.000s.jpg",
                "thumbnail_path": "data/thumbnails/video_001/thumb_0001.jpg",
            },
            {
                "frame_id": "video_002_f0000",
                "timestamp": 3.0,
                "frame_path": "data/frames/video_002/frame_0000_3.000s.jpg",
                "thumbnail_path": "data/thumbnails/video_002/thumb_0000.jpg",
            },
        ]
        (self.metadata_dir / "video_001_frames.json").write_text(
            json.dumps(
                {"video_id": "video_001", "release_id": "sample_v001", "frames": frames[:2]}
            ),
            encoding="utf-8",
        )
        (self.metadata_dir / "video_002_frames.json").write_text(
            json.dumps(
                {"video_id": "video_002", "release_id": "sample_v001", "frames": frames[2:]}
            ),
            encoding="utf-8",
        )
        (self.ocr_dir / "sample_v001_ocr_sample.json").write_text(
            json.dumps(
                {
                    "release_id": "sample_v001",
                    "ocr_details": [
                        {
                            "frame_id": "video_001_f0000",
                            "video_id": "video_001",
                            "timestamp": 1.0,
                            "bbox": [10, 20, 100, 40],
                            "text_raw": "UBND PH\u01af\u1edcNG 5",
                            "text_normalized": "ubnd ph\u01b0\u1eddng 5",
                            "text_unaccent": "ubnd phuong 5",
                            "confidence": 0.92,
                            "engine": "fixture",
                        },
                        {
                            "frame_id": "video_001_f0001",
                            "video_id": "video_001",
                            "timestamp": 2.0,
                            "bbox": [1, 2, 3, 4],
                            "text_raw": "Ph\u1edf b\u00f2 \u0110\u00e0 N\u1eb5ng",
                            "text_normalized": "ph\u1edf b\u00f2 \u0111\u00e0 n\u1eb5ng",
                            "text_unaccent": "pho bo da nang",
                            "confidence": 0.88,
                            "engine": "fixture",
                        },
                        {
                            "frame_id": "video_002_f0000",
                            "video_id": "video_002",
                            "timestamp": 3.0,
                            "bbox": [5, 6, 7, 8],
                            "text_raw": "VinFast showroom",
                            "text_normalized": "vinfast showroom",
                            "text_unaccent": "vinfast showroom",
                            "confidence": 0.95,
                            "engine": "fixture",
                        },
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )

        from backend.config import settings
        from pipelines.build_text_index import build_text_index

        self._old_db_path = settings.db_path
        settings.db_path = str(self.db_path)
        build_text_index(
            ocr_dir=self.ocr_dir,
            metadata_dir=self.metadata_dir,
            db_path=str(self.db_path),
            overwrite=True,
            min_confidence=0.3,
        )

    def tearDown(self) -> None:
        from backend.config import settings

        if hasattr(self, "_old_db_path"):
            settings.db_path = self._old_db_path
        shutil.rmtree(self.root, ignore_errors=True)

    def test_ocr_search_exact_unaccent_and_scope(self) -> None:
        from backend.search.ocr_search import search_ocr

        self.assertEqual(search_ocr(["UBND"], top_k=1)[0]["frame_id"], "video_001_f0000")
        self.assertEqual(search_ocr(["ubnd"], top_k=1)[0]["frame_id"], "video_001_f0000")
        self.assertEqual(search_ocr(["uy ban"], top_k=1)[0]["frame_id"], "video_001_f0000")
        self.assertEqual(
            search_ocr(["ph\u01b0\u1eddng"], top_k=1)[0]["frame_id"], "video_001_f0000"
        )
        self.assertEqual(
            search_ocr(["Ph\u01b0\u1eddng"], top_k=1)[0]["frame_id"], "video_001_f0000"
        )
        self.assertEqual(search_ocr(["ph\u1edf"], top_k=1)[0]["frame_id"], "video_001_f0001")
        self.assertEqual(search_ocr(["pho"], top_k=1)[0]["frame_id"], "video_001_f0001")
        self.assertEqual(
            search_ocr(["\u0110\u00e0 N\u1eb5ng"], top_k=1)[0]["frame_id"], "video_001_f0001"
        )
        self.assertEqual(search_ocr(["da nang"], top_k=1)[0]["frame_id"], "video_001_f0001")
        self.assertEqual(search_ocr(["VinFast"], top_k=1)[0]["frame_id"], "video_002_f0000")
        self.assertEqual(search_ocr(["VinFast"], top_k=5, video_ids=["video_001"]), [])
        self.assertEqual(
            search_ocr(["UBND"], top_k=1)[0]["evidence"]["ocr_matches"][0]["language"], "vi"
        )

    def test_build_without_overwrite_preserves_existing_fts(self) -> None:
        from backend.search.ocr_search import search_ocr
        from pipelines.build_text_index import build_text_index

        self.assertEqual(search_ocr(["UBND"], top_k=1)[0]["frame_id"], "video_001_f0000")
        with self.assertRaises(SystemExit):
            build_text_index(
                ocr_dir=self.ocr_dir,
                metadata_dir=self.metadata_dir,
                db_path=str(self.db_path),
                overwrite=False,
                min_confidence=0.3,
            )
        self.assertEqual(search_ocr(["UBND"], top_k=1)[0]["frame_id"], "video_001_f0000")

    def test_hybrid_preserves_ocr_scores_and_evidence(self) -> None:
        from backend.search.hybrid_search import hybrid_search

        class FakeVectorEngine:
            def search_by_text(self, query, top_k=20, video_ids=None):
                return [
                    {
                        "frame_id": "video_002_f0000",
                        "video_id": "video_002",
                        "timestamp": 3.0,
                        "rank": 1,
                        "score": 0.5,
                        "thumbnail_url": "/thumbnails/video_002/thumb_0000.jpg",
                        "frame_url": "/frames/video_002/frame_0000_3.000s.jpg",
                        "channel_scores": {"openclip": 0.5},
                        "evidence": {},
                    }
                ]

        results = hybrid_search(
            query="tim UBND",
            query_vi="t\u00ecm UBND",
            vector_query="government office",
            ocr_keywords=["UBND"],
            top_k=5,
            vector_engine=FakeVectorEngine(),
        )
        by_frame = {result["frame_id"]: result for result in results}
        self.assertIn("video_001_f0000", by_frame)
        self.assertIn("ocr", by_frame["video_001_f0000"]["channel_scores"])
        self.assertTrue(by_frame["video_001_f0000"]["evidence"]["ocr_matches"])
        self.assertEqual(
            by_frame["video_001_f0000"]["evidence"]["ocr_matches"][0]["language"], "vi"
        )

    def test_hybrid_empty_ocr_index_returns_vector_with_data_warning(self) -> None:
        from backend.config import settings
        from backend.database.connection import init_database
        from backend.search.hybrid_search import hybrid_search

        class FakeVectorEngine:
            def search_by_text(self, query, top_k=20, video_ids=None):
                return [
                    {
                        "frame_id": "video_002_f0000",
                        "video_id": "video_002",
                        "timestamp": 3.0,
                        "rank": 1,
                        "score": 0.5,
                        "thumbnail_url": "/thumbnails/video_002/thumb_0000.jpg",
                        "frame_url": "/frames/video_002/frame_0000_3.000s.jpg",
                        "channel_scores": {"openclip": 0.5},
                        "evidence": {},
                    }
                ]

        empty_db = self.root / "empty_ocr.db"
        conn = init_database(str(empty_db))
        conn.close()
        settings.db_path = str(empty_db)

        warnings: list[str] = []
        results = hybrid_search(
            query="tim UBND",
            query_vi="t\u00ecm UBND",
            ocr_keywords=["UBND"],
            top_k=5,
            vector_engine=FakeVectorEngine(),
            warnings=warnings,
        )
        self.assertEqual(results[0]["frame_id"], "video_002_f0000")
        self.assertIn("ocr_data_not_available", warnings)
        self.assertNotIn("ocr", results[0]["channel_scores"])


if __name__ == "__main__":
    unittest.main()
