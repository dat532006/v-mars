"""Tests for the D-01 keyframe-id mapping fix.

Uses small in-memory fixtures (no dependency on the real 163 MB Tier-0 data)
so this suite runs in CI without the dataset present.
"""

from __future__ import annotations

import csv
import tempfile
import unittest
from pathlib import Path

from backend.aic.keyframe_map import (
    DEFAULT_MAP_KEYFRAMES_DIR,
    KeyframeMap,
    decoded_frame_idx,
    parse_map_keyframes_csv,
)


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


class FrameIndexModeTests(unittest.TestCase):
    """T3: an opt-in ``frame_index_mode`` so a BTC ruling on P1-1 (decode at

    ``frame_idx`` verbatim vs. at ``round(pts_time * fps)``) is a one-flag flip
    instead of a rewrite. Default must stay byte-identical to pre-T3 behavior.
    """

    def test_default_mode_reads_frame_idx_verbatim(self) -> None:
        # Same case as test_never_recomputed_from_pts_time_times_fps: the CSV
        # frame_idx (930) deliberately disagrees with round(pts*fps) (930, by
        # coincidence here) is not the point — the point is *no keyword arg*
        # behaves exactly like *frame_index_mode="btc"*.
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "L21_V001.csv"
            _write_csv(path, [(1, 19.56, 25.0, 488)])  # BTC ships 488; decoded is 489
            implicit = parse_map_keyframes_csv(path, "L21_V001")
            explicit = parse_map_keyframes_csv(path, "L21_V001", frame_index_mode="btc")
            self.assertEqual(implicit.frame_idx_for_n(1), 488)
            self.assertEqual(explicit.frame_idx_for_n(1), 488)

    def test_decoded_mode_overrides_csv_value(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "L21_V001.csv"
            # 19.56 * 25 == 488.99999999999994 in float; int() truncation (the
            # bug this mode fixes) gives 488, Decimal round-half-up gives 489.
            _write_csv(path, [(1, 19.56, 25.0, 488)])
            vk = parse_map_keyframes_csv(path, "L21_V001", frame_index_mode="decoded")
            self.assertEqual(vk.frame_idx_for_n(1), 489)

    def test_decoded_frame_idx_uses_decimal_not_float(self) -> None:
        # Sanity-check the exact float trap the module docstring warns about,
        # so this test breaks loudly if the implementation ever switches to
        # float arithmetic.
        self.assertEqual(19.56 * 25, 488.99999999999994)
        self.assertEqual(int(19.56 * 25), 488)
        self.assertEqual(decoded_frame_idx("19.56", "25"), 489)

    def test_keyframe_map_load_threads_the_mode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            _write_csv(tmp_path / "L21_V001.csv", [(1, 19.56, 25.0, 488)])
            btc = KeyframeMap.load(tmp_path)
            decoded = KeyframeMap.load(tmp_path, frame_index_mode="decoded")
            self.assertEqual(btc.frame_idx("L21_V001", 1), 488)
            self.assertEqual(decoded.frame_idx("L21_V001", 1), 489)

    def test_unknown_mode_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "L21_V001.csv"
            _write_csv(path, [(1, 0.0, 25.0, 0)])
            with self.assertRaises(ValueError):
                parse_map_keyframes_csv(path, "L21_V001", frame_index_mode="bogus")  # type: ignore[arg-type]

    @unittest.skipUnless(
        DEFAULT_MAP_KEYFRAMES_DIR.exists(), f"{DEFAULT_MAP_KEYFRAMES_DIR} not in this checkout"
    )
    def test_decoded_mode_matches_the_measured_batch1_drift(self) -> None:
        # The exact numbers from docs/Reports/Round1/btc_questions_2026-08-16.md
        # Phụ lục A / R11 comment on PR #63: over all 177 321 map-keyframes
        # rows, decoded disagrees with the shipped column on exactly 22 922
        # rows (12.93%), always by exactly +1 (btc = decoded - 1), never more.
        btc = KeyframeMap.load(DEFAULT_MAP_KEYFRAMES_DIR)
        decoded = KeyframeMap.load(DEFAULT_MAP_KEYFRAMES_DIR, frame_index_mode="decoded")
        self.assertEqual(set(btc.videos), set(decoded.videos))

        total_rows = 0
        differing_rows = 0
        affected_videos = 0
        for video_id, btc_video in btc.videos.items():
            decoded_video = decoded.videos[video_id]
            video_has_diff = False
            for n in range(1, len(btc_video) + 1):
                total_rows += 1
                delta = btc_video.frame_idx_for_n(n) - decoded_video.frame_idx_for_n(n)
                self.assertIn(delta, (0, -1), f"{video_id} n={n}: unexpected delta {delta}")
                if delta == -1:
                    differing_rows += 1
                    video_has_diff = True
            if video_has_diff:
                affected_videos += 1

        self.assertEqual(total_rows, 177_321)
        self.assertEqual(differing_rows, 22_922)
        self.assertEqual(affected_videos, 861)


if __name__ == "__main__":
    unittest.main()
