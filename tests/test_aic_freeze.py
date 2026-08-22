"""U9 — a freeze may only pin what has stopped changing (finding F5).

The Round 1 rehearsal's freeze record pinned the sha256 of
``run_manifest.json``, an append-only log that the pack and validator stages
then wrote two more entries into. Re-checking the freeze afterwards reported a
mismatch on a file nobody had touched — which reads exactly like a corrupted
submission, and appears at the hour with the least time to tell the difference.
"""

from __future__ import annotations

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.aic_freeze import build_freeze, main, verify_freeze


class FreezeTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.ranked = self.tmp / "reviewed_FINAL.csv"
        self.ranked.write_text("query_id,rank,video_id,frame_id\nq1,1,V1,10\n", encoding="utf-8")
        self.ledger = self.tmp / "approval_ledger.jsonl"
        self.ledger.write_text('{"query_id": "q1"}\n', encoding="utf-8")
        self.manifest = self.tmp / "run_manifest.json"
        self.manifest.write_text('{"stage": "review"}\n', encoding="utf-8")
        self.freeze = self.tmp / "freeze.json"

    def _freeze(self, *extra: str) -> int:
        return main(
            [
                "--out",
                str(self.freeze),
                "--ranked",
                str(self.ranked),
                "--pin",
                str(self.ledger),
                *extra,
            ]
        )

    def test_a_live_log_is_recorded_by_path_and_never_hashed(self) -> None:
        self.assertEqual(self._freeze("--live", str(self.manifest)), 0)
        record = json.loads(self.freeze.read_text(encoding="utf-8"))

        live = {entry["path"]: entry for entry in record["live"]}
        self.assertEqual(len(live), 1)
        (entry,) = live.values()
        self.assertIsNone(entry["sha256"])
        self.assertIn("appended to after the freeze", entry["note"])
        self.assertNotIn(
            "run_manifest.json", json.dumps(record["pinned"]), "a live log must not be pinned"
        )

    def test_appending_to_a_live_log_does_not_break_verify(self) -> None:
        """The whole of F5, as an exit code."""
        self.assertEqual(self._freeze("--live", str(self.manifest)), 0)
        with self.manifest.open("a", encoding="utf-8") as handle:
            handle.write('{"stage": "pack"}\n')
            handle.write('{"stage": "validate"}\n')

        problems, checked = verify_freeze(self.freeze)
        self.assertEqual(problems, [])
        self.assertEqual(checked, 2)
        self.assertEqual(main(["--verify", str(self.freeze)]), 0)

    def test_touching_a_pinned_artifact_does_break_verify(self) -> None:
        """The alarm has to still work, or silencing the false one costs nothing."""
        self.assertEqual(self._freeze("--live", str(self.manifest)), 0)
        self.ranked.write_text("query_id,rank,video_id,frame_id\nq1,1,V1,99\n", encoding="utf-8")

        problems, _ = verify_freeze(self.freeze)
        self.assertEqual(len(problems), 1)
        self.assertIn("reviewed_FINAL.csv", problems[0])
        self.assertEqual(main(["--verify", str(self.freeze)]), 1)

    def test_a_deleted_pinned_artifact_is_reported(self) -> None:
        self.assertEqual(self._freeze(), 0)
        self.ledger.unlink()
        problems, _ = verify_freeze(self.freeze)
        self.assertTrue(any("missing now" in problem for problem in problems))

    def test_pinning_and_declaring_live_at_once_is_refused(self) -> None:
        with self.assertRaises(SystemExit) as caught:
            build_freeze(ranked=None, pinned=[self.manifest], live=[self.manifest])
        self.assertIn("both --pin and --live", str(caught.exception))

    def test_a_missing_artifact_is_never_frozen(self) -> None:
        with self.assertRaises(SystemExit):
            build_freeze(ranked=self.tmp / "nope.csv", pinned=[], live=[])

    def test_the_ranked_hash_is_the_one_the_packer_consumes(self) -> None:
        from backend.aic.official import sha256_file

        self.assertEqual(self._freeze(), 0)
        record = json.loads(self.freeze.read_text(encoding="utf-8"))
        self.assertEqual(record["reviewed_final_sha256"], sha256_file(self.ranked))
        # ...and it is pinned like everything else, not merely quoted.
        self.assertIn(sha256_file(self.ranked), [entry["sha256"] for entry in record["pinned"]])

    def test_a_ranking_with_a_duplicate_slot_cannot_be_frozen(self) -> None:
        """F3: freezing is the last moment a wasted slot can still be recovered."""
        self.ranked.write_text(
            "query_id,rank,video_id,frame_id\nq8,1,L30_V017,3010\nq8,2,L30_V017,3010\n",
            encoding="utf-8",
        )

        self.assertEqual(self._freeze(), 2)
        self.assertFalse(self.freeze.exists(), "a refused freeze wrote a record anyway")

    def test_the_same_frame_under_two_queries_freezes_fine(self) -> None:
        self.ranked.write_text(
            "query_id,rank,video_id,frame_id\nq8,1,L30_V017,3010\nq9,1,L30_V017,3010\n",
            encoding="utf-8",
        )

        self.assertEqual(self._freeze(), 0)

    def test_a_trake_tuple_naming_one_frame_twice_is_not_a_collision(self) -> None:
        """That is a cardinality problem, and the validator owns it."""
        self.ranked.write_text(
            'query_id,rank,video_id,frame_id\nt1,1,L30_V017,"3010,3010"\n',
            encoding="utf-8",
        )

        self.assertEqual(self._freeze(), 0)

    def test_trake_tuples_sharing_a_moment_are_not_a_collision(self) -> None:
        """F10: a TRAKE answer's identity is its whole ordered tuple.

        Two rows that open on the same moment and part at the last one are two
        different answers. Counting each moment separately is what refused BTC's
        own round-1 package: 1137 phantom duplicates on the machine ranking,
        before any centring, so no collision review could have cleared it.
        """
        self.ranked.write_text(
            "query_id,rank,video_id,frame_id\n"
            't1,1,L24_V011,"1612,5456,14012,14632"\n'
            't1,2,L24_V011,"1612,5456,14012,14412"\n'
            't1,3,L24_V011,"1612,5456,14012,14212"\n',
            encoding="utf-8",
        )

        self.assertEqual(self._freeze(), 0)

    def test_two_identical_trake_tuples_are_still_a_collision(self) -> None:
        """The other half of F10 — the gate must not go blind to real waste."""
        self.ranked.write_text(
            "query_id,rank,video_id,frame_id\n"
            't1,1,L24_V011,"1612,5456,14012,14632"\n'
            't1,2,L24_V011,"1612,5456,14012,14632"\n',
            encoding="utf-8",
        )

        self.assertEqual(self._freeze(), 2)
        self.assertFalse(self.freeze.exists())

    def test_tuple_order_is_part_of_the_identity(self) -> None:
        """Same frames, different order, different answer."""
        self.ranked.write_text(
            "query_id,rank,video_id,frame_id\n"
            't1,1,L24_V011,"10,20,30,40"\n'
            't1,2,L24_V011,"40,30,20,10"\n',
            encoding="utf-8",
        )

        self.assertEqual(self._freeze(), 0)

    def test_verify_takes_no_other_arguments(self) -> None:
        self.assertEqual(self._freeze(), 0)
        with self.assertRaises(SystemExit):
            main(["--verify", str(self.freeze), "--ranked", str(self.ranked)])


if __name__ == "__main__":
    unittest.main()
