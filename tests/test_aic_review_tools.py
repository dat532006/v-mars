"""The two read-only aids for the manual review round.

Neither writes anything or sits on the submission path — they exist because the
20-21/8 round-1 run measured that the points come from a human looking at each
query, and both are ways to point that human at the right thing first.

``aic_slot_diagnostics`` answers "is this ranked file wasting slots?";
``aic_entity_probe`` answers "which queries can BTC's own metadata answer?".
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from backend.aic.media_info import MediaInfo, MediaInfoStore  # noqa: E402
from scripts.aic_entity_probe import probe  # noqa: E402
from scripts.aic_slot_diagnostics import load_ranked_rows, report, wasted_within  # noqa: E402


def _store(**titles: str) -> MediaInfoStore:
    return MediaInfoStore(
        {vid: MediaInfo(video_id=vid, title=text) for vid, text in titles.items()}
    )


class WastedWithinTests(unittest.TestCase):
    shot_map = {("V1", 10): 0, ("V1", 11): 0, ("V1", 20): 1, ("V2", 10): 0}

    def test_a_second_frame_of_one_shot_is_a_wasted_slot(self) -> None:
        """Under R@k = max the two are one vote, so the second buys nothing."""
        items = [("V1", "10"), ("V1", "11"), ("V1", "20")]
        self.assertEqual(wasted_within(items, self.shot_map, 3), 1)

    def test_the_band_is_respected(self) -> None:
        items = [("V1", "10"), ("V1", "20"), ("V1", "11")]
        self.assertEqual(wasted_within(items, self.shot_map, 2), 0)
        self.assertEqual(wasted_within(items, self.shot_map, 3), 1)

    def test_same_shot_number_in_two_videos_is_two_shots(self) -> None:
        self.assertEqual(wasted_within([("V1", "10"), ("V2", "10")], self.shot_map, 2), 0)

    def test_a_frame_absent_from_the_corpus_is_skipped_not_blamed(self) -> None:
        """TRAKE tuples and interpolated ids have no shot here. Counting them as
        repeats would invent a defect out of missing information."""
        items = [("V1", "10"), ("V1", "1200,1850"), ("V1", "99999")]
        self.assertEqual(wasted_within(items, self.shot_map, 3), 0)


class ReportTests(unittest.TestCase):
    shot_map = {("V1", n): (0 if n < 20 else 1) for n in (10, 11, 12, 20, 21)}

    def test_the_last_tier_is_marked_by_design_not_as_a_defect(self) -> None:
        """fill_slots deliberately allows a repeated shot in ranks 51-100 (H1:
        an empty slot is never better than a repeated guess). Flagging that
        would send an operator chasing a non-bug on a submission night.
        """
        per_query = {"q1": [("V1", "10"), ("V1", "11")]}

        bands = {b["top"]: b for b in report(per_query, self.shot_map)["bands"]}

        self.assertTrue(bands[100]["by_design"])
        self.assertFalse(bands[5]["by_design"])
        self.assertFalse(bands[20]["by_design"])

    def test_worst_queries_are_ordered_by_how_much_they_waste(self) -> None:
        per_query = {
            "clean": [("V1", "10"), ("V1", "20")],
            "bad": [("V1", "10"), ("V1", "11"), ("V1", "12")],
        }

        band = next(b for b in report(per_query, self.shot_map)["bands"] if b["top"] == 5)

        self.assertEqual(band["total_wasted"], 2)
        self.assertEqual(band["queries_affected"], 1)
        self.assertEqual(band["worst_queries"][0]["query_id"], "bad")

    def test_rows_with_no_keyframe_in_the_corpus_are_counted_and_reported(self) -> None:
        per_query = {"q1": [("V1", "10"), ("V1", "1200,1850")]}

        self.assertEqual(report(per_query, self.shot_map)["rows_not_in_corpus"], 1)


class SlotDiagnosticsCliTests(unittest.TestCase):
    def test_it_reads_a_ranked_csv_in_rank_order(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "r.csv"
            with path.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(["query_id", "rank", "video_id", "frame_id", "answer_text"])
                writer.writerow(["q1", "10", "V1", "99", ""])
                writer.writerow(["q1", "2", "V1", "20", ""])
                writer.writerow(["q1", "1", "V1", "10", ""])

            self.assertEqual(
                load_ranked_rows(path)["q1"], [("V1", "10"), ("V1", "20"), ("V1", "99")]
            )

    def test_a_csv_without_the_required_columns_is_refused(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "r.csv"
            path.write_text("a,b\n1,2\n", encoding="utf-8", newline="")

            with self.assertRaises(SystemExit) as caught:
                load_ranked_rows(path)
            self.assertIn("frame_id", str(caught.exception))


class EntityProbeTests(unittest.TestCase):
    def test_a_query_naming_one_video_peaks_and_the_rest_do_not(self) -> None:
        """The whole point of the peak ratio: BM25 always returns a #1, even when
        every video is equally irrelevant, so #1 alone is not a signal."""
        media = _store(
            V1="đình thần Nguyễn Trung Trực Kiên Giang",
            V2="nghề đan đát Mekong",
            V3="miệt vườn Ngã Bảy",
        )

        named = probe("Nguyễn Trung Trực Kiên Giang", media)
        vague = probe("một đoạn video", media)

        self.assertEqual(named["top"][0]["video_id"], "V1")
        self.assertGreater(named["peak"], 1.5)
        self.assertLess(vague["peak"], 1.5)

    def test_the_reported_boost_is_what_retrieval_would_really_add(self) -> None:
        """Not a hypothetical weight — the number the shipped pipeline uses, which
        is the point being made: this channel is already on and already small."""
        from backend.aic.retrieval import METADATA_BOOST_WEIGHT

        media = _store(V1="cá mập Wellfleet", V2="bánh xèo")
        result = probe("cá mập Wellfleet", media)

        top = result["top"][0]
        self.assertAlmostEqual(top["boost"], METADATA_BOOST_WEIGHT * top["bm25"])

    def test_a_query_matching_nothing_at_all_reports_zero_not_a_crash(self) -> None:
        media = _store(V1="bánh xèo", V2="đan đát")

        result = probe("lausanne robot", media)

        self.assertEqual(result["peak"], 0.0)
        self.assertEqual(result["top"][0]["bm25"], 0.0)

    def test_cli_runs_over_a_query_directory(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            queries = tmp / "pkg"
            queries.mkdir()
            (queries / "query-p1-1-kis.txt").write_text("cảnh đường phố", encoding="utf-8")

            media_dir = tmp / "media-info"
            media_dir.mkdir()
            (media_dir / "L21_V001.json").write_text(
                json.dumps({"title": "cảnh đường phố Sài Gòn", "description": ""}),
                encoding="utf-8",
            )

            result = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts" / "aic_entity_probe.py"),
                    str(queries),
                    "--media-dir",
                    str(media_dir),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("query-p1-1-kis", result.stdout)

    def test_cli_refuses_a_directory_with_no_query_files(self) -> None:
        with TemporaryDirectory() as tmp:
            result = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / "aic_entity_probe.py"), tmp],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("no .txt query files", result.stderr)


if __name__ == "__main__":
    unittest.main()
