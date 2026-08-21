"""Nudging an answer off a shot boundary — the rows that must move, and must not.

BTC eyeballs every submitted frame and can throw out a blurry / scene-transition
one even when the segment is right (training session 16/8/2026, 1:04:48 and
1:05:20). scripts/aic_center_in_shot.py steps a boundary keyframe one frame
inwards, capped at 2 s. The interesting cases are all the ones it leaves alone —
TRAKE rows, human-decoded frames, and any move long enough to leave the ~4 s
answer window it is supposed to protect.
"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

REPO_ROOT = Path(__file__).resolve().parent.parent

from scripts.aic_center_in_shot import (  # noqa: E402
    center_rows,
    duplicate_slots,
    shot_centers,
    shot_index,
)


def _write_corpus(tmp: Path, rows: list[dict]) -> Path:
    """Minimal corpus dir: rows.jsonl only, which is all shot_centers reads."""
    corpus = tmp / "corpus"
    corpus.mkdir()
    (corpus / "rows.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8"
    )
    return corpus


def _kf(video_id: str, shot_id: int, frame_idx: int, pts_time: float) -> dict:
    return {
        "video_id": video_id,
        "shot_id": shot_id,
        "frame_idx": frame_idx,
        "pts_time": pts_time,
    }


def _row(query_id: str, rank: int, video_id: str, frame_id: str, answer: str = ""):
    return {
        "query_id": query_id,
        "rank": str(rank),
        "video_id": video_id,
        "frame_id": frame_id,
        "answer_text": answer,
    }


class CenterMaxRankTests(unittest.TestCase):
    """--max-rank: pay for centring only where a slot is worth something.

    On the 20/8 round-1 run centring moved 163 rows, of which exactly 1 was at
    rank 1 and 13 were in the top 10 — and produced 19 duplicate slots that
    cost a 37-row manual review. The cheap slots bought almost nothing and
    caused almost all of it.
    """

    centers = {("L21_V001", 100): 150, ("L21_V001", 200): 150}
    types = {"q1": "kis"}

    def _rows(self):
        return [
            _row("q1", 1, "L21_V001", "100"),
            _row("q1", 2, "L21_V001", "200"),
            _row("q1", 60, "L21_V001", "100"),
        ]

    def test_rows_past_the_cap_keep_their_original_frame(self) -> None:
        out, moves = center_rows(self._rows(), self.types, self.centers, max_rank=5)

        self.assertEqual([r["frame_id"] for r in out], ["150", "150", "100"])
        self.assertEqual([m["rank"] for m in moves], ["1", "2"])

    def test_no_cap_reproduces_the_previous_behaviour_exactly(self) -> None:
        capped, _ = center_rows(self._rows(), self.types, self.centers, max_rank=None)
        default, _ = center_rows(self._rows(), self.types, self.centers)

        self.assertEqual(capped, default)
        self.assertEqual([r["frame_id"] for r in default], ["150", "150", "150"])

    def test_an_unreadable_rank_is_left_alone_rather_than_centred(self) -> None:
        """Guessing a rank here would rewrite a frame the operator did not ask
        to touch; validate_submission is what reports the bad rank."""
        rows = [_row("q1", 1, "L21_V001", "100")]
        rows[0]["rank"] = "first"

        out, moves = center_rows(rows, self.types, self.centers, max_rank=5)

        self.assertEqual(out[0]["frame_id"], "100")
        self.assertEqual(moves, [])

    def test_max_rank_below_one_is_refused_by_the_cli(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "s.csv").write_text(
                "query_id,rank,video_id,frame_id,answer_text\nq1,1,L21_V001,100,\n",
                encoding="utf-8",
                newline="",
            )
            (tmp / "m.jsonl").write_text(
                json.dumps({"query_id": "q1", "type": "kis"}) + "\n",
                encoding="utf-8",
                newline="",
            )
            result = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts" / "aic_center_in_shot.py"),
                    str(tmp / "s.csv"),
                    "--manifest",
                    str(tmp / "m.jsonl"),
                    "--max-rank",
                    "0",
                    "--dry-run",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("--max-rank must be at least 1", result.stderr)


class CenterRowsTests(unittest.TestCase):
    # A prepared map, so these cases test the row rewriting alone: 100 and 200
    # are boundary keyframes pointing inwards at 150, which has no entry itself.
    centers = {
        ("L21_V001", 100): 150,
        ("L21_V001", 200): 150,
    }

    def test_a_kis_frame_on_a_shot_edge_is_moved_to_its_mapped_target(self):
        rows, moves = center_rows([_row("q1", 1, "L21_V001", "100")], {"q1": "kis"}, self.centers)
        self.assertEqual(rows[0]["frame_id"], "150")
        self.assertEqual(len(moves), 1)
        self.assertEqual((moves[0]["from"], moves[0]["to"]), (100, 150))

    def test_a_frame_with_no_target_is_left_alone_and_not_reported(self):
        rows, moves = center_rows([_row("q1", 1, "L21_V001", "150")], {"q1": "kis"}, self.centers)
        self.assertEqual(rows[0]["frame_id"], "150")
        self.assertEqual(moves, [])

    def test_trake_rows_are_never_moved(self):
        """TRAKE windows are ~3-10 frames — narrower than a shot (1:52:19)."""
        rows, moves = center_rows(
            [_row("q4", 1, "L21_V001", "100,150,200")], {"q4": "trake"}, self.centers
        )
        self.assertEqual(rows[0]["frame_id"], "100,150,200")
        self.assertEqual(moves, [])

    def test_a_single_trake_frame_is_not_moved_either(self):
        """A one-moment TRAKE has no comma to give it away; the type must."""
        rows, moves = center_rows([_row("q4", 1, "L21_V001", "100")], {"q4": "trake"}, self.centers)
        self.assertEqual(rows[0]["frame_id"], "100")
        self.assertEqual(moves, [])

    def test_a_frame_that_is_not_a_mapped_keyframe_is_left_alone(self):
        """An A4 filmstrip pick: a human decoded and chose that exact frame."""
        rows, moves = center_rows([_row("q1", 1, "L21_V001", "137")], {"q1": "kis"}, self.centers)
        self.assertEqual(rows[0]["frame_id"], "137")
        self.assertEqual(moves, [])

    def test_qa_answer_text_and_rank_survive_the_rewrite(self):
        rows, _ = center_rows(
            [_row("q2", 7, "L21_V001", "200", "Donald Trump")], {"q2": "qa"}, self.centers
        )
        self.assertEqual(rows[0]["answer_text"], "Donald Trump")
        self.assertEqual(rows[0]["rank"], "7")
        self.assertEqual(rows[0]["frame_id"], "150")

    def test_row_count_and_order_are_preserved(self):
        given = [
            _row("q1", 1, "L21_V001", "100"),
            _row("q4", 1, "L21_V001", "100,200"),
            _row("q1", 2, "L21_V001", "200"),
        ]
        rows, _ = center_rows(given, {"q1": "kis", "q4": "trake"}, self.centers)
        self.assertEqual(len(rows), 3)
        self.assertEqual([r["query_id"] for r in rows], ["q1", "q4", "q1"])

    def test_a_video_absent_from_the_corpus_is_left_alone(self):
        rows, moves = center_rows([_row("q1", 1, "L99_V999", "100")], {"q1": "kis"}, self.centers)
        self.assertEqual(rows[0]["frame_id"], "100")
        self.assertEqual(moves, [])


class ShotCenterMapTests(unittest.TestCase):
    """The map itself: what gets a target, and how far it is allowed to travel."""

    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_only_the_first_and_last_keyframe_of_a_shot_are_remapped(self):
        corpus = _write_corpus(
            self.tmp,
            [
                _kf("L21_V001", 0, 100, 0.0),
                _kf("L21_V001", 0, 125, 0.5),
                _kf("L21_V001", 0, 150, 1.0),
                _kf("L21_V001", 0, 175, 1.5),
            ],
        )
        centers = shot_centers(corpus)
        self.assertEqual(centers[("L21_V001", 100)], 125)
        self.assertEqual(centers[("L21_V001", 175)], 150)
        # The interior frames are already clear of the cut.
        self.assertNotIn(("L21_V001", 125), centers)
        self.assertNotIn(("L21_V001", 150), centers)

    def test_a_shot_of_two_keyframes_is_all_boundary_so_nothing_moves(self):
        corpus = _write_corpus(
            self.tmp, [_kf("L21_V001", 0, 100, 0.0), _kf("L21_V001", 0, 150, 1.0)]
        )
        self.assertEqual(shot_centers(corpus), {})

    def test_a_move_beyond_max_shift_is_refused(self):
        """A long static 'shot' must not drag an answer out of a ~4 s window."""
        corpus = _write_corpus(
            self.tmp,
            [
                _kf("L21_V001", 0, 100, 0.0),
                _kf("L21_V001", 0, 2500, 100.0),
                _kf("L21_V001", 0, 5000, 200.0),
            ],
        )
        self.assertEqual(shot_centers(corpus, max_shift_s=2.0), {})
        # Same corpus, cap lifted: the move exists, it was the distance that
        # disqualified it.
        self.assertEqual(shot_centers(corpus, max_shift_s=1000.0)[("L21_V001", 100)], 2500)

    def test_shots_are_not_merged_across_videos_that_share_a_shot_id(self):
        corpus = _write_corpus(
            self.tmp,
            [
                _kf("L21_V001", 0, 100, 0.0),
                _kf("L21_V001", 0, 125, 0.5),
                _kf("L21_V001", 0, 150, 1.0),
                _kf("L99_V999", 0, 100, 0.0),
                _kf("L99_V999", 0, 125, 0.5),
            ],
        )
        centers = shot_centers(corpus)
        self.assertEqual(centers, {("L21_V001", 100): 125, ("L21_V001", 150): 125})

    def test_a_rows_file_disagreeing_with_its_meta_is_refused_as_stale(self):
        corpus = _write_corpus(
            self.tmp,
            [
                _kf("L21_V001", 0, 100, 0.0),
                _kf("L21_V001", 0, 125, 0.5),
                _kf("L21_V001", 0, 150, 1.0),
            ],
        )
        (corpus / "meta.json").write_text(json.dumps({"n_rows": 999}), encoding="utf-8")
        with self.assertRaises(SystemExit) as caught:
            shot_centers(corpus)
        self.assertIn("stale", str(caught.exception))


class CenterInShotCliTests(unittest.TestCase):
    """The CLI must refuse rather than guess, and must survive a cp1252 console."""

    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _run(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "aic_center_in_shot.py"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(REPO_ROOT),
        )

    def test_help_runs_under_a_legacy_codepage_console(self):
        """The gate from commit 730f3b1 — --help must not die on cp1252."""
        proc = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "aic_center_in_shot.py"), "--help"],
            capture_output=True,
            text=True,
            encoding="cp1252",
            errors="replace",
            cwd=str(REPO_ROOT),
            env={**__import__("os").environ, "PYTHONIOENCODING": "cp1252"},
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_an_unknown_query_id_is_refused_not_defaulted_to_kis(self):
        """Defaulting an unknown type to KIS would move TRAKE frames."""
        csv_path = self.tmp / "ranked.csv"
        csv_path.write_text(
            "query_id,rank,video_id,frame_id,answer_text\nqZ,1,L21_V001,100,\n",
            encoding="utf-8",
        )
        manifest = self.tmp / "m.jsonl"
        manifest.write_text('{"query_id": "q1", "type": "kis"}\n', encoding="utf-8")
        proc = self._run(
            str(csv_path),
            "--manifest",
            str(manifest),
            "--out",
            str(self.tmp / "o.csv"),
            "--dry-run",
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("not in the manifest", proc.stderr)

    def test_out_is_required_without_dry_run(self):
        csv_path = self.tmp / "ranked.csv"
        csv_path.write_text("query_id,rank,video_id,frame_id\n", encoding="utf-8")
        manifest = self.tmp / "m.jsonl"
        manifest.write_text('{"query_id": "q1", "type": "kis"}\n', encoding="utf-8")
        proc = self._run(str(csv_path), "--manifest", str(manifest))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("--out is required", proc.stderr)


class DuplicateSlotAccountingTests(unittest.TestCase):
    """F3, stated as a number the script prints about its own output.

    Centring maps every row on its own, so two ranks in one shot can be nudged
    onto the same ``(video_id, frame_id)``. Round 1 shipped 44 such slots and
    nothing upstream of the validator said so.
    """

    def test_a_clean_ranking_spends_no_slot_twice(self):
        rows = [_row("q1", 1, "L21_V001", "100"), _row("q1", 2, "L21_V001", "200")]
        self.assertEqual(duplicate_slots(rows), 0)

    def test_two_ranks_on_one_frame_is_one_wasted_slot(self):
        rows = [_row("q1", 1, "L21_V001", "150"), _row("q1", 2, "L21_V001", "150")]
        self.assertEqual(duplicate_slots(rows), 1)

    def test_the_same_frame_in_another_query_is_not_a_collision(self):
        rows = [_row("q1", 1, "L21_V001", "150"), _row("q2", 1, "L21_V001", "150")]
        self.assertEqual(duplicate_slots(rows), 0)

    def test_one_trake_row_naming_a_frame_twice_is_not_counted(self):
        """Counted the validator's way, or the two tools report different totals."""
        self.assertEqual(duplicate_slots([_row("q4", 1, "L21_V001", "100,100")]), 0)

    def test_centring_two_boundary_rows_inwards_creates_the_collision(self):
        """The q8 shape in miniature: both edges of a shot point at its interior."""
        centers = {("L21_V001", 100): 150, ("L21_V001", 200): 150}
        given = [_row("q1", 1, "L21_V001", "100"), _row("q1", 2, "L21_V001", "200")]
        out, _ = center_rows(given, {"q1": "kis"}, centers)
        self.assertEqual(duplicate_slots(given), 0)
        self.assertEqual(duplicate_slots(out), 1)


class RichReportTests(unittest.TestCase):
    """A move report a human can judge: seconds and shot geometry, not just ids."""

    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.corpus = _write_corpus(
            self.tmp,
            [
                _kf("L21_V001", 1, 100, 4.0),
                _kf("L21_V001", 1, 150, 5.0),
                _kf("L21_V001", 1, 200, 6.0),
            ],
        )

    def test_a_move_carries_both_timestamps_the_delta_and_its_shot(self):
        index = shot_index(self.corpus)
        _, moves = center_rows(
            [_row("q1", 1, "L21_V001", "100")], {"q1": "kis"}, index.centers, index=index
        )
        (move,) = moves
        self.assertEqual(move["from_pts_time"], 4.0)
        self.assertEqual(move["to_pts_time"], 5.0)
        self.assertEqual(move["delta_s"], 1.0)
        self.assertEqual(move["shot_id"], 1)
        self.assertEqual(move["shot_span_s"], 2.0)

    def test_the_delta_is_signed_so_a_backward_nudge_reads_as_one(self):
        index = shot_index(self.corpus)
        _, moves = center_rows(
            [_row("q1", 1, "L21_V001", "200")], {"q1": "kis"}, index.centers, index=index
        )
        self.assertEqual(moves[0]["delta_s"], -1.0)

    def test_without_an_index_the_move_is_exactly_what_it_always_was(self):
        """center_rows keeps its old contract: runs/ helpers still import it."""
        index = shot_index(self.corpus)
        _, moves = center_rows([_row("q1", 1, "L21_V001", "100")], {"q1": "kis"}, index.centers)
        self.assertEqual(sorted(moves[0]), ["from", "query_id", "rank", "to", "video_id"])

    def test_shot_centers_still_returns_just_the_map(self):
        self.assertEqual(shot_centers(self.corpus), shot_index(self.corpus).centers)


class SuggestOnlyTests(unittest.TestCase):
    """Suggestions must be impossible to mistake for a centred ranking."""

    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        _write_corpus(
            self.tmp,
            [
                _kf("L21_V001", 1, 100, 4.0),
                _kf("L21_V001", 1, 150, 5.0),
                _kf("L21_V001", 1, 200, 6.0),
            ],
        )
        self.ranked = self.tmp / "ranked.csv"
        self.ranked.write_text(
            "query_id,rank,video_id,frame_id,answer_text\nq1,1,L21_V001,100,\nq1,2,L21_V001,200,\n",
            encoding="utf-8",
        )
        self.manifest = self.tmp / "m.jsonl"
        self.manifest.write_text('{"query_id": "q1", "type": "kis"}\n', encoding="utf-8")
        self.report = self.tmp / "report.json"

    def _run(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts" / "aic_center_in_shot.py"),
                str(self.ranked),
                "--manifest",
                str(self.manifest),
                "--corpus-dir",
                str(self.tmp / "corpus"),
                *args,
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(REPO_ROOT),
        )

    def test_suggest_only_writes_the_report_and_no_ranking(self):
        before = self.ranked.read_bytes()
        proc = self._run("--suggest-only", "--report", str(self.report))

        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertTrue(self.report.is_file())
        self.assertEqual(self.ranked.read_bytes(), before, "the input was rewritten")
        self.assertEqual(
            sorted(p.name for p in self.tmp.iterdir()),
            ["corpus", "m.jsonl", "ranked.csv", "report.json"],
        )

    def test_the_suggestions_are_the_same_moves_the_overwrite_mode_makes(self):
        """Suggest-only changes what is *written*, never what is *computed*."""
        centred = self.tmp / "centred.csv"
        full_report = self.tmp / "full.json"
        self.assertEqual(
            self._run("--out", str(centred), "--report", str(full_report)).returncode, 0
        )
        self.assertEqual(self._run("--suggest-only", "--report", str(self.report)).returncode, 0)

        full = json.loads(full_report.read_text(encoding="utf-8"))
        suggested = json.loads(self.report.read_text(encoding="utf-8"))
        self.assertEqual(full["moves"], suggested["moves"])
        self.assertFalse(full["suggest_only"])
        self.assertTrue(suggested["suggest_only"])

    def test_suggest_only_refuses_out_so_it_cannot_look_like_a_centring_pass(self):
        proc = self._run(
            "--suggest-only", "--report", str(self.report), "--out", str(self.tmp / "o.csv")
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn("--suggest-only writes no ranking", proc.stderr)
        self.assertFalse((self.tmp / "o.csv").exists())

    def test_suggest_only_without_a_report_has_no_output_at_all(self):
        proc = self._run("--suggest-only")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("needs --report", proc.stderr)

    def test_the_duplicate_slots_it_would_create_are_counted_and_warned_about(self):
        """Both boundary rows land on frame 150 — one of q1's slots is now dead."""
        proc = self._run("--suggest-only", "--report", str(self.report))

        report = json.loads(self.report.read_text(encoding="utf-8"))
        self.assertEqual(report["duplicate_slots_before"], 0)
        self.assertEqual(report["duplicate_slots_after"], 1)
        self.assertEqual(report["duplicate_slots_created"], 1)
        self.assertIn("would create 1 duplicate", proc.stderr)

    def test_the_overwrite_mode_warns_that_it_created_them(self):
        proc = self._run("--out", str(self.tmp / "centred.csv"), "--report", str(self.report))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("created 1 duplicate", proc.stderr)
        self.assertIn("aic_collision_report.py", proc.stderr)


if __name__ == "__main__":
    unittest.main()
