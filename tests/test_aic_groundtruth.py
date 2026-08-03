"""Tests for the official-format (range-based) ground truth store."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from backend.aic.groundtruth import (
    GroundTruthStore,
    ground_truth_entry_to_json,
    parse_ground_truth_line,
)
from backend.aic.scoring import KISGroundTruth, QAGroundTruth, TrakeGroundTruth


class ParseGroundTruthLine(unittest.TestCase):
    def test_kis_row(self) -> None:
        entry = parse_ground_truth_line(
            {"query_id": "q1", "type": "kis", "video_id": "L01_V001", "ranges": [[500, 510]]}
        )
        self.assertIsInstance(entry.gt, KISGroundTruth)
        self.assertEqual(entry.gt.video_id, "L01_V001")
        self.assertEqual(entry.gt.ranges, ((500, 510),))

    def test_qa_row(self) -> None:
        entry = parse_ground_truth_line(
            {
                "query_id": "q2",
                "type": "qa",
                "video_id": "L05_V005",
                "ranges": [[800, 900]],
                "answers": ["màu xanh", "blue"],
            }
        )
        self.assertIsInstance(entry.gt, QAGroundTruth)
        self.assertEqual(entry.gt.accepted_answers, ("màu xanh", "blue"))

    def test_trake_row(self) -> None:
        entry = parse_ground_truth_line(
            {
                "query_id": "q3",
                "type": "trake",
                "video_id": "L10_V010",
                "event_ranges": [[95, 105], [145, 155], [195, 205], [245, 255]],
            }
        )
        self.assertIsInstance(entry.gt, TrakeGroundTruth)
        self.assertEqual(entry.gt.n_events, 4)

    def test_unknown_type_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_ground_truth_line({"query_id": "q1", "type": "bogus", "video_id": "v1"})


class RoundtripJson(unittest.TestCase):
    def test_kis_roundtrip(self) -> None:
        entry = parse_ground_truth_line(
            {"query_id": "q1", "type": "kis", "video_id": "L01_V001", "ranges": [[500, 510]]}
        )
        data = ground_truth_entry_to_json(entry)
        entry2 = parse_ground_truth_line(data)
        self.assertEqual(entry, entry2)


class GroundTruthStoreLoadSave(unittest.TestCase):
    def test_load_save_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "gt.jsonl"
            path.write_text(
                '{"query_id": "q1", "type": "kis", "video_id": "L01_V001", "ranges": [[500, 510]]}\n'
                '{"query_id": "q2", "type": "trake", "video_id": "L10_V010", '
                '"event_ranges": [[95, 105], [145, 155]]}\n',
                encoding="utf-8",
            )
            store = GroundTruthStore.load(path)
            self.assertEqual(len(store), 2)
            self.assertIn("q1", store)
            self.assertEqual(store["q1"].query_type, "kis")
            self.assertEqual(len(store.by_type("trake")), 1)

            out_path = Path(tmp) / "gt_out.jsonl"
            store.save(out_path)
            store2 = GroundTruthStore.load(out_path)
            self.assertEqual(len(store2), 2)

    def test_missing_file_raises(self) -> None:
        with self.assertRaises(FileNotFoundError):
            GroundTruthStore.load("data/eval/does_not_exist.jsonl")


if __name__ == "__main__":
    unittest.main()
