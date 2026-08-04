"""Tests for the aic_ranked_csv submission validator (scripts/validate_submission.py).

Additive format alongside the pre-existing ``generic_csv`` validator — see
that file's module docstring for why these two are deliberately separate
(duplicate query_id is a bug in one format, the entire point in the other).
"""

from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.validate_submission import validate_aic_ranked_csv  # noqa: E402


def _write_rows(path: Path, rows: list[dict]) -> None:
    fieldnames = ["query_id", "rank", "video_id", "frame_id", "answer_text"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({**{f: "" for f in fieldnames}, **row})


class ValidAicRankedCsv(unittest.TestCase):
    def test_valid_100_slot_submission(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub.csv"
            rows = [
                {"query_id": "q1", "rank": i, "video_id": "L01_V001", "frame_id": str(i * 10)}
                for i in range(1, 101)
            ]
            _write_rows(path, rows)
            result = validate_aic_ranked_csv(str(path))
            self.assertTrue(result["valid"], result["errors"])
            self.assertEqual(result["total_rows"], 100)

    def test_repeated_query_id_is_not_an_error(self) -> None:
        # This is the core behavioral difference from generic_csv.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub.csv"
            rows = [
                {"query_id": "q1", "rank": 1, "video_id": "v1", "frame_id": "10"},
                {"query_id": "q1", "rank": 2, "video_id": "v1", "frame_id": "20"},
                {"query_id": "q1", "rank": 3, "video_id": "v1", "frame_id": "30"},
            ]
            _write_rows(path, rows)
            result = validate_aic_ranked_csv(str(path))
            self.assertTrue(result["valid"], result["errors"])

    def test_trake_comma_separated_frame_ids(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub.csv"
            rows = [{"query_id": "q1", "rank": 1, "video_id": "v1", "frame_id": "101,156,203,251"}]
            _write_rows(path, rows)
            result = validate_aic_ranked_csv(str(path))
            self.assertTrue(result["valid"], result["errors"])

    def test_over_100_slots_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub.csv"
            rows = [
                {"query_id": "q1", "rank": i, "video_id": "v1", "frame_id": str(i)}
                for i in range(1, 102)
            ]
            _write_rows(path, rows)
            result = validate_aic_ranked_csv(str(path))
            self.assertFalse(result["valid"])
            self.assertTrue(any("ceiling" in e["message"] for e in result["errors"]))

    def test_duplicate_rank_within_query_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub.csv"
            rows = [
                {"query_id": "q1", "rank": 1, "video_id": "v1", "frame_id": "10"},
                {"query_id": "q1", "rank": 1, "video_id": "v1", "frame_id": "20"},
            ]
            _write_rows(path, rows)
            result = validate_aic_ranked_csv(str(path))
            self.assertFalse(result["valid"])
            self.assertTrue(any("duplicate rank" in e["message"] for e in result["errors"]))

    def test_non_integer_frame_id_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub.csv"
            rows = [{"query_id": "q1", "rank": 1, "video_id": "v1", "frame_id": "not_a_number"}]
            _write_rows(path, rows)
            result = validate_aic_ranked_csv(str(path))
            self.assertFalse(result["valid"])

    def test_empty_video_id_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub.csv"
            rows = [{"query_id": "q1", "rank": 1, "video_id": "", "frame_id": "10"}]
            _write_rows(path, rows)
            result = validate_aic_ranked_csv(str(path))
            self.assertFalse(result["valid"])

    def test_missing_required_column(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub.csv"
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=["query_id", "video_id"])
                writer.writeheader()
                writer.writerow({"query_id": "q1", "video_id": "v1"})
            result = validate_aic_ranked_csv(str(path))
            self.assertFalse(result["valid"])

    def test_missing_file(self) -> None:
        result = validate_aic_ranked_csv("does/not/exist.csv")
        self.assertFalse(result["valid"])

    def test_non_contiguous_ranks_are_errors(self) -> None:
        # P0-04: a rank gap silently mis-tiers R@k, so it must be an error now.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sub.csv"
            rows = [
                {"query_id": "q1", "rank": 1, "video_id": "v1", "frame_id": "10"},
                {"query_id": "q1", "rank": 3, "video_id": "v1", "frame_id": "20"},
            ]
            _write_rows(path, rows)
            result = validate_aic_ranked_csv(str(path))
            self.assertFalse(result["valid"])
            self.assertTrue(any("not contiguous" in e["message"] for e in result["errors"]))


if __name__ == "__main__":
    unittest.main()
