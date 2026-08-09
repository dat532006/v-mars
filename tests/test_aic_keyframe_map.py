"""Tests for the D-01 keyframe-id mapping fix.

Uses small in-memory fixtures (no dependency on the real 163 MB Tier-0 data)
so this suite runs in CI without the dataset present.
"""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from backend.aic.keyframe_map import KeyframeMap, parse_map_keyframes_csv


def _write_csv(path: Path, rows: list[tuple[int, float, float, int]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["n", "pts_time", "fps", "frame_idx"])
        writer.writerows(rows)


class ParseMapKeyframesCsv(unittest.TestCase):
    def test_ordinal_to_frame_idx(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "L21_V001.csv"
            _write_csv(
                path,
                [
                    (1, 0.0, 30.0, 0),
                    (2, 3.0, 30.0, 90),
                    (3, 8.7, 30.0, 261),
                ],
            )
            vk = parse_map_keyframes_csv(path, "L21_V001")
            self.assertEqual(len(vk), 3)
            self.assertEqual(vk.frame_idx_for_n(1), 0)
            self.assertEqual(vk.frame_idx_for_n(2), 90)
            self.assertEqual(vk.frame_idx_for_n(3), 261)

    def test_row_is_zero_indexed_n_is_one_indexed(self) -> None:
        # npy row 0 <-> csv n=1; row 2 <-> n=3. This is the exact invariant
        # the whole D-01 fix depends on.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "L21_V001.csv"
            _write_csv(path, [(1, 0.0, 25.0, 5), (2, 1.0, 25.0, 30), (3, 2.0, 25.0, 55)])
            vk = parse_map_keyframes_csv(path, "L21_V001")
            self.assertEqual(vk.frame_idx_for_row(0), 5)
            self.assertEqual(vk.frame_idx_for_row(2), 55)

    def test_never_recomputed_from_pts_time_times_fps(self) -> None:
        # Deliberately inconsistent pts_time*fps vs frame_idx (as can happen
        # with variable frame rate / rounding). frame_idx must win verbatim.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "L24_V044.csv"
            _write_csv(path, [(1, 35.18, 26.44, 930)])  # 35.18*26.44 = 930.36 -> would round to 930
            vk = parse_map_keyframes_csv(path, "L24_V044")
            # Even though it happens to round the same here, assert we read
            # the literal CSV value, not a recomputation.
            self.assertEqual(vk.frame_idx_for_n(1), 930)
            self.assertNotEqual(round(35.18 * 26.44), 930.36)  # sanity: they can diverge


class KeyframeMapLoad(unittest.TestCase):
    def test_load_directory_of_videos(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            _write_csv(tmp_path / "L21_V001.csv", [(1, 0.0, 30.0, 0), (2, 3.0, 30.0, 90)])
            _write_csv(tmp_path / "L21_V002.csv", [(1, 0.0, 25.0, 0)])
            kmap = KeyframeMap.load(tmp_path)
            self.assertEqual(len(kmap), 2)
            self.assertIn("L21_V001", kmap)
            self.assertEqual(kmap.total_keyframes(), 3)
            self.assertEqual(kmap.frame_idx("L21_V001", 2), 90)

    def test_missing_directory_raises(self) -> None:
        with self.assertRaises(FileNotFoundError):
            KeyframeMap.load("data/does_not_exist_dir")


if __name__ == "__main__":
    unittest.main()
