"""RRF fusion dropping the one-frame-per-shot rule each arm paid for.

``slots.fill_slots`` spends a query's first 50 slots on 50 *distinct* shots,
because under ``R@k = max`` two frames of one shot are one vote (slots.py H3).
``fusion.rrf_detailed`` then merges the arms on ``(video_id, frame_id)`` alone
and slices the top 100 — and nothing in that slice re-checks shots, so the
invariant is dropped at the last step before packing.

Measured on ``runs/r1_final_rehearsal`` (81 queries) before this fix:

    top-5    10 slots wasted on an already-voted shot, 9/81 queries
    top-20   72 slots wasted,                         41/81 queries
    top-50  214 slots wasted,                         61/81 queries

``--diversify`` takes all three to zero. It is opt-in: this landed during a
submission week, and a flag that silently moved the fused bytes would be the
one change nobody could roll back by *not* using it.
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

from backend.aic.corpus import load_shot_map  # noqa: E402
from backend.aic.fusion import FusedItem, diversify_by_shot, fuse  # noqa: E402


def _item(video_id: str, frame_id: str, score: float = 1.0) -> FusedItem:
    return FusedItem(
        video_id=video_id,
        frame_id=frame_id,
        score=score,
        first_seen_rank0=0,
        arm_ranks=(("arm1", 0),),
    )


def _write_ranked(path: Path, rows: list[tuple[str, int, str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["query_id", "rank", "video_id", "frame_id", "answer_text"])
        for query_id, rank, video_id, frame_id in rows:
            writer.writerow([query_id, rank, video_id, frame_id, ""])


class DiversifyByShotTests(unittest.TestCase):
    # Two frames of shot 0, then one each of shots 1 and 2. With tiers of
    # (1, 4, ...) the second shot-0 frame must not take a top-5 slot while an
    # unrepresented shot is still waiting.
    shot_map = {
        ("V1", 10): 0,
        ("V1", 11): 0,
        ("V1", 20): 1,
        ("V1", 30): 2,
    }

    def test_a_repeated_shot_is_pushed_below_an_unseen_one(self) -> None:
        items = [_item("V1", "10"), _item("V1", "11"), _item("V1", "20")]

        out = diversify_by_shot(items, self.shot_map, tier_sizes=(1, 2))

        self.assertEqual([(i.video_id, i.frame_id) for i in out][:2], [("V1", "10"), ("V1", "20")])
        self.assertEqual(out[2].frame_id, "11")

    def test_nothing_is_dropped_or_invented(self) -> None:
        """The output must be a permutation — a shorter pack is a scoring loss,
        and this runs after the slot count is already decided."""
        items = [_item("V1", f) for f in ("10", "11", "20", "30")]

        out = diversify_by_shot(items, self.shot_map, tier_sizes=(1, 1))

        self.assertEqual(len(out), len(items))
        self.assertEqual({i.frame_id for i in out}, {i.frame_id for i in items})

    def test_relative_order_survives_where_no_shot_repeats(self) -> None:
        items = [_item("V1", "10"), _item("V1", "20"), _item("V1", "30")]

        out = diversify_by_shot(items, self.shot_map, tier_sizes=(1, 4))

        self.assertEqual([i.frame_id for i in out], ["10", "20", "30"])

    def test_a_frame_missing_from_the_map_is_never_treated_as_a_duplicate(self) -> None:
        """Not knowing a row's shot is not evidence that it repeats one. A TRAKE
        tuple, an interpolated id and a frame from another corpus all land here.
        """
        items = [_item("V1", "10"), _item("V1", "1200,1850,2100"), _item("V1", "99999")]

        out = diversify_by_shot(items, self.shot_map, tier_sizes=(1, 4))

        self.assertEqual([i.frame_id for i in out], ["10", "1200,1850,2100", "99999"])

    def test_two_videos_sharing_a_shot_number_are_different_shots(self) -> None:
        shot_map = {("V1", 10): 0, ("V2", 10): 0}
        items = [_item("V1", "10"), _item("V2", "10")]

        out = diversify_by_shot(items, shot_map, tier_sizes=(1, 1))

        self.assertEqual([(i.video_id, i.frame_id) for i in out], [("V1", "10"), ("V2", "10")])


class FuseFlagTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

        self.corpus = self.tmp / "corpus"
        self.corpus.mkdir()
        rows = [
            {"video_id": "V1", "n": 1, "frame_idx": 10, "pts_time": 0.4, "shot_id": 0},
            {"video_id": "V1", "n": 2, "frame_idx": 11, "pts_time": 0.8, "shot_id": 0},
            {"video_id": "V1", "n": 3, "frame_idx": 20, "pts_time": 2.0, "shot_id": 1},
        ]
        (self.corpus / "rows.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline=""
        )
        (self.corpus / "meta.json").write_text(
            json.dumps({"n_rows": 3, "n_shots": 2}), encoding="utf-8", newline=""
        )

        self.a = self.tmp / "a.csv"
        self.b = self.tmp / "b.csv"
        _write_ranked(self.a, [("q1", 1, "V1", "10"), ("q1", 2, "V1", "11"), ("q1", 3, "V1", "20")])
        _write_ranked(self.b, [("q1", 1, "V1", "11"), ("q1", 2, "V1", "10"), ("q1", 3, "V1", "20")])

    def _frames(self, path: Path) -> list[str]:
        with path.open(encoding="utf-8", newline="") as handle:
            return [row["frame_id"] for row in csv.DictReader(handle)]

    def test_without_a_shot_map_the_bytes_do_not_move(self) -> None:
        """The default path is the one an operator is already mid-week with."""
        plain = self.tmp / "plain.csv"
        again = self.tmp / "again.csv"

        fuse([str(self.a), str(self.b)], plain, k=3, top=100)
        fuse([str(self.a), str(self.b)], again, k=3, top=100, shot_map=None)

        self.assertEqual(plain.read_bytes(), again.read_bytes())
        # 10 and 11 tie on RRF and both outrank 20, so the un-diversified list
        # spends its first two slots on one shot. That is the defect.
        self.assertEqual(self._frames(plain)[:3], ["10", "11", "20"])

    def test_a_shot_map_moves_the_repeat_below_the_unseen_shot(self) -> None:
        out = self.tmp / "div.csv"

        fuse(
            [str(self.a), str(self.b)],
            out,
            k=3,
            top=100,
            shot_map=load_shot_map(self.corpus),
        )

        self.assertEqual(self._frames(out)[:3], ["10", "20", "11"])

    def test_ranks_are_renumbered_contiguously_after_reordering(self) -> None:
        out = self.tmp / "div.csv"
        fuse([str(self.a), str(self.b)], out, k=3, top=100, shot_map=load_shot_map(self.corpus))

        with out.open(encoding="utf-8", newline="") as handle:
            ranks = [int(row["rank"]) for row in csv.DictReader(handle)]
        self.assertEqual(ranks, list(range(1, len(ranks) + 1)))

    def test_cli_diversify_flag_runs_end_to_end(self) -> None:
        out = self.tmp / "cli.csv"
        result = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts" / "aic_fuse.py"),
                str(self.a),
                str(self.b),
                "-o",
                str(out),
                "--diversify",
                "--corpus-dir",
                str(self.corpus),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("shot-diversified", result.stdout)
        self.assertEqual(self._frames(out)[:3], ["10", "20", "11"])


class LoadShotMapTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.corpus = self.tmp / "corpus"
        self.corpus.mkdir()

    def _write(self, rows: list[dict], meta: dict | None = None) -> None:
        (self.corpus / "rows.jsonl").write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8", newline=""
        )
        if meta is not None:
            (self.corpus / "meta.json").write_text(json.dumps(meta), encoding="utf-8", newline="")

    def test_a_rows_file_that_disagrees_with_its_manifest_is_refused(self) -> None:
        """A stale corpus would hand back somebody else's shot grouping and
        silently diversify against the wrong boundaries."""
        self._write(
            [{"video_id": "V1", "frame_idx": 10, "shot_id": 0}],
            meta={"n_rows": 999, "n_shots": 1},
        )

        with self.assertRaises(ValueError) as caught:
            load_shot_map(self.corpus)
        self.assertIn("n_rows", str(caught.exception))

    def test_features_npy_is_never_read(self) -> None:
        """The 4 GB box fuses, centres and packs; 817 MB of embeddings do not fit
        and are not needed to know which shot a frame is in.
        """
        self._write(
            [{"video_id": "V1", "frame_idx": 10, "shot_id": 0}], meta={"n_rows": 1, "n_shots": 1}
        )
        self.assertFalse((self.corpus / "features.npy").exists())

        self.assertEqual(load_shot_map(self.corpus), {("V1", 10): 0})

    def test_a_malformed_row_names_its_line(self) -> None:
        self._write([{"video_id": "V1", "frame_idx": 10}])

        with self.assertRaises(ValueError) as caught:
            load_shot_map(self.corpus)
        self.assertIn("rows.jsonl:1", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
