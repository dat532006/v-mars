"""Tests for the aic_ranked_csv submission adapter."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from backend.aic.scoring import KISAnswer, QAAnswer, TrakeAnswer
from backend.aic.submission import (
    MAX_SLOTS_PER_QUERY,
    export_answers_aic_ranked_csv,
    load_answers_aic_ranked_csv,
)


class ExportAicRankedCsv(unittest.TestCase):
    def test_roundtrip_kis(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sub.csv"
            export_answers_aic_ranked_csv(
                {"q1": [KISAnswer("L01_V001", 505), KISAnswer("L01_V001", 600)]}, out
            )
            grouped = load_answers_aic_ranked_csv(out)
            self.assertEqual(len(grouped["q1"]), 2)
            self.assertEqual(grouped["q1"][0]["rank"], "1")
            self.assertEqual(grouped["q1"][0]["frame_id"], "505")

    def test_qa_answer_text_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sub.csv"
            export_answers_aic_ranked_csv({"q1": [QAAnswer("L05_V005", 888, "màu xanh")]}, out)
            grouped = load_answers_aic_ranked_csv(out)
            self.assertEqual(grouped["q1"][0]["answer_text"], "màu xanh")

    def test_trake_frame_ids_joined(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sub.csv"
            export_answers_aic_ranked_csv(
                {"q1": [TrakeAnswer("L10_V010", (101, 156, 203, 251))]}, out
            )
            grouped = load_answers_aic_ranked_csv(out)
            self.assertEqual(grouped["q1"][0]["frame_id"], "101,156,203,251")

    def test_rejected_export_leaves_no_file(self) -> None:
        answers = [KISAnswer("v1", i) for i in range(MAX_SLOTS_PER_QUERY + 1)]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sub.csv"
            with self.assertRaises(ValueError):
                export_answers_aic_ranked_csv({"q1": answers}, out)

            self.assertFalse(out.exists())

    def test_failed_export_preserves_previous_submission(self) -> None:
        answers = [KISAnswer("v1", i) for i in range(MAX_SLOTS_PER_QUERY + 1)]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sub.csv"
            out.write_text("previous submission", encoding="utf-8")

            with self.assertRaises(ValueError):
                export_answers_aic_ranked_csv({"q1": answers}, out)

            self.assertEqual(out.read_text(encoding="utf-8"), "previous submission")

    def test_exactly_100_slots_allowed(self) -> None:
        answers = [KISAnswer("v1", i) for i in range(MAX_SLOTS_PER_QUERY)]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sub.csv"
            export_answers_aic_ranked_csv({"q1": answers}, out)
            grouped = load_answers_aic_ranked_csv(out)
            self.assertEqual(len(grouped["q1"]), 100)

    def test_multiple_queries(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sub.csv"
            export_answers_aic_ranked_csv(
                {
                    "q1": [KISAnswer("v1", 1)],
                    "q2": [KISAnswer("v2", 2), KISAnswer("v2", 3)],
                },
                out,
            )
            grouped = load_answers_aic_ranked_csv(out)
            self.assertEqual(set(grouped.keys()), {"q1", "q2"})
            self.assertEqual(len(grouped["q2"]), 2)


if __name__ == "__main__":
    unittest.main()
