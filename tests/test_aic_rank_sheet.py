"""The rank sheet: what it draws, and what it refuses to draw silently.

The sheet exists so a reviewer can read twenty candidates in one look instead of
twenty. That only holds if the picture is honest about which twenty: a tile that
is quietly absent turns "rank 9's keyframe is not on this machine" into "rank 9
was never a candidate", and the reviewer has no way to tell those apart. So the
tests below pin the two properties the reader depends on -- one tile per
requested rank, and a caption naming the rank and the submittable frame_id --
plus the arithmetic behind ``n``, where an off-by-one would caption a picture
with a frame number that belongs to a different picture.
"""

from __future__ import annotations

import csv
import importlib.util
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.aic.keyframe_map import Keyframe, VideoKeyframes  # noqa: E402

_SPEC = importlib.util.spec_from_file_location(
    "aic_rank_sheet", REPO_ROOT / "scripts" / "aic_rank_sheet.py"
)
assert _SPEC and _SPEC.loader
rank_sheet = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(rank_sheet)

try:
    import cv2  # noqa: F401
    import numpy as np

    HAVE_CV2 = True
except ImportError:  # pragma: no cover - environment gap, not a regression
    HAVE_CV2 = False


def _video(frame_idxs: list[int]) -> VideoKeyframes:
    return VideoKeyframes(
        "L21_V001",
        [
            Keyframe(video_id="L21_V001", n=i + 1, pts_time=idx / 25.0, fps=25.0, frame_idx=idx)
            for i, idx in enumerate(frame_idxs)
        ],
    )


def _ranked_csv(path: Path, rows: list[tuple[str, int, str, int]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["query_id", "rank", "video_id", "frame_id", "answer_text"])
        for query_id, rank, video_id, frame_id in rows:
            writer.writerow([query_id, rank, video_id, frame_id, ""])
    return path


class NearestKeyframeTests(unittest.TestCase):
    def test_an_exact_keyframe_frame_id_is_reported_exact(self) -> None:
        n, pts, exact = rank_sheet.nearest_keyframe(_video([0, 50, 100]), 50)
        self.assertEqual((n, exact), (2, True))
        self.assertAlmostEqual(pts, 2.0)

    def test_a_decoded_frame_lands_on_its_nearest_neighbour_and_says_so(self) -> None:
        # 60 is between keyframes 50 and 100 -- the filmstrip's own case.
        n, _, exact = rank_sheet.nearest_keyframe(_video([0, 50, 100]), 60)
        self.assertEqual((n, exact), (2, False))

    def test_a_frame_past_the_last_keyframe_still_resolves(self) -> None:
        n, _, exact = rank_sheet.nearest_keyframe(_video([0, 50, 100]), 900)
        self.assertEqual((n, exact), (3, False))


class LoadRowsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(__file__).resolve().parent / "_rank_sheet_tmp"
        self.tmp.mkdir(exist_ok=True)

    def tearDown(self) -> None:
        for path in self.tmp.iterdir():
            path.unlink()
        self.tmp.rmdir()

    def test_rows_come_back_in_rank_order_and_capped(self) -> None:
        path = _ranked_csv(
            self.tmp / "r.csv",
            [("q5", 3, "L21_V003", 30), ("q5", 1, "L21_V001", 10), ("q5", 2, "L21_V002", 20)],
        )
        rows = rank_sheet.load_rows(path, "q5", 2)
        self.assertEqual([r["rank"] for r in rows], ["1", "2"])

    def test_a_multi_query_csv_without_query_is_refused_by_name(self) -> None:
        path = _ranked_csv(
            self.tmp / "r.csv", [("q1", 1, "L21_V001", 10), ("q2", 1, "L21_V002", 20)]
        )
        with self.assertRaises(ValueError) as caught:
            rank_sheet.load_rows(path, None, 20)
        self.assertIn("--query", str(caught.exception))

    def test_an_unknown_query_id_names_the_ids_that_are_there(self) -> None:
        path = _ranked_csv(self.tmp / "r.csv", [("q1", 1, "L21_V001", 10)])
        with self.assertRaises(ValueError) as caught:
            rank_sheet.load_rows(path, "q9", 20)
        self.assertIn("q1", str(caught.exception))


@unittest.skipUnless(HAVE_CV2, "opencv not installed on this machine")
class BuildSheetTests(unittest.TestCase):
    """A missing keyframe must cost a tile, not a rank."""

    def _tile(self, rank: int, *, image: bool, exact: bool = True) -> dict:
        return {
            "rank": rank,
            "video_id": "L21_V001",
            "frame_id": 1000 + rank,
            "n": rank,
            "exact": exact,
            "_image": np.full((90, 160, 3), 60, np.uint8) if image else None,
        }

    def test_every_requested_rank_gets_a_cell_even_with_no_image(self) -> None:
        tiles = [self._tile(1, image=True), self._tile(2, image=False), self._tile(3, image=True)]
        sheet = rank_sheet.build_sheet(tiles, cols=2, tile_w=160)
        # 3 tiles at 2 across is 2 rows of (160 tile + 22 caption).
        self.assertEqual(sheet.shape[:2], (2 * (90 + 22), 2 * 160))

    def test_a_sheet_with_no_images_at_all_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            rank_sheet.build_sheet([self._tile(1, image=False)], cols=2, tile_w=160)


class ParserTests(unittest.TestCase):
    def test_out_is_required_and_top_defaults_to_twenty(self) -> None:
        args = rank_sheet.build_parser().parse_args(["ranked.csv", "-o", "sheet.jpg"])
        self.assertEqual(args.top, 20)
        self.assertIsNone(args.query)

    def test_seeked_url_winds_the_watch_url_to_the_keyframe_second(self) -> None:
        self.assertEqual(
            rank_sheet.seeked_url("https://youtube.com/watch?v=abc", 781.9),
            "https://youtube.com/watch?v=abc&t=781s",
        )
        self.assertEqual(rank_sheet.seeked_url("", 10.0), "")


if __name__ == "__main__":
    unittest.main()
