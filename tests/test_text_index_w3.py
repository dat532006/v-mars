"""Fixture tests for W3 ASR/object index ingestion."""

from __future__ import annotations

import shutil
import sqlite3
import unittest
from pathlib import Path

from tests.text_index_w3_fixtures import write_asr, write_metadata, write_objects


class W3TextIndexIngestTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(".tmp_tests/text_index_w3").resolve()
        if self.root.exists():
            shutil.rmtree(self.root, ignore_errors=True)
        self.root.mkdir(parents=True, exist_ok=True)
        self.metadata_dir = self._mkdir("metadata")
        self.ocr_dir = self._mkdir("ocr")
        self.asr_dir = self._mkdir("asr")
        self.objects_dir = self._mkdir("objects")
        self.db_path = self.root / "vmars_test.db"
        write_metadata(self.metadata_dir)
        write_asr(self.asr_dir)
        write_objects(self.objects_dir)

        from backend.config import settings

        self._old_db_path = settings.db_path
        settings.db_path = str(self.db_path)

    def tearDown(self) -> None:
        from backend.config import settings

        settings.db_path = self._old_db_path
        shutil.rmtree(self.root, ignore_errors=True)

    def _mkdir(self, name: str) -> Path:
        path = self.root / name
        path.mkdir()
        return path

    def _build(self, *, overwrite: bool = True) -> dict[str, int]:
        from pipelines.build_text_index import build_text_index

        return build_text_index(
            ocr_dir=self.ocr_dir,
            asr_dir=self.asr_dir,
            objects_dir=self.objects_dir,
            metadata_dir=self.metadata_dir,
            db_path=str(self.db_path),
            overwrite=overwrite,
            min_confidence=0.3,
            min_asr_confidence=0.2,
            min_object_confidence=0.25,
            channels="asr,objects",
        )

    def test_imports_asr_and_object_channels_without_ocr_json(self) -> None:
        summary = self._build()
        self.assertEqual(summary["ocr_files"], 0)
        self.assertEqual(summary["asr_segments"], 2)
        self.assertEqual(summary["asr_skipped_records"], 2)
        self.assertEqual(summary["object_instances"], 4)
        self.assertEqual(summary["object_skipped_records"], 2)
        self.assertEqual(summary["object_count_hints_ignored"], 1)

        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM asr_segments").fetchone()[0], 2)
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM objects").fetchone()[0], 4)
            self.assertEqual(self._asr_match_count(conn, "ch\u00e0o"), 1)
            self.assertEqual(self._asr_match_count(conn, "chao"), 1)
        finally:
            conn.close()

    def _asr_match_count(self, conn: sqlite3.Connection, query: str) -> int:
        return int(
            conn.execute(
                "SELECT COUNT(*) FROM asr_fts WHERE asr_fts MATCH ?",
                (query,),
            ).fetchone()[0]
        )

    def test_search_services_use_imported_rows(self) -> None:
        self._build()

        from backend.search.asr_search import search_asr
        from backend.search.object_filter import filter_by_objects

        asr_results = search_asr(["chao"], top_k=10, video_ids=["v1"])
        self.assertEqual([item["frame_id"] for item in asr_results], ["v1_f0001"])
        self.assertIn("asr_matches", asr_results[0]["evidence"])

        object_results = filter_by_objects(
            [{"label": "person", "min_count": 2, "color": "red"}],
            top_k=10,
            video_ids=["v1"],
        )
        self.assertEqual([item["frame_id"] for item in object_results], ["v1_f0001"])
        self.assertEqual(len(object_results[0]["evidence"]["objects"]), 2)

    def test_no_overwrite_guard_preserves_asr_and_object_rows(self) -> None:
        self._build()
        with self.assertRaises(SystemExit):
            self._build(overwrite=False)

        from backend.search.asr_search import search_asr

        self.assertEqual(search_asr(["vinfast"], top_k=1)[0]["frame_id"], "v1_f0002")


if __name__ == "__main__":
    unittest.main()
