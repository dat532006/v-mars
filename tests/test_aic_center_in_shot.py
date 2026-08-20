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

from scripts.aic_center_in_shot import center_rows, shot_centers  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
