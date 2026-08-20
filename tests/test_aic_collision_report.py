"""U4 — the collision detector sees every group, not the ones at the top.

Finding F3: ``aic_center_in_shot`` maps each row to a safer frame
independently, so two ranks in the same shot can be nudged onto one
``(video_id, frame_id)``. The Round 1 rehearsal shipped 44 such duplicate slots
across 43 groups, and the operator's only surface was counting ``WARN`` lines —
which is how q8's *second* collision group survived a human review that fixed
its first one.

The bar these tests hold the detector to is the shape of that corpus:
44 duplicate slots, 43 groups, sizes ``{2: 42, 3: 1}``.
"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from scripts.aic_collision_report import find_groups, main, row_frames  # noqa: E402


def _rows(*specs: tuple[str, int, str, str]) -> list[dict[str, str]]:
    return [{"query_id": q, "rank": str(r), "video_id": v, "frame_id": f} for q, r, v, f in specs]


class RowFramesTests(unittest.TestCase):
    def test_a_trake_tuple_contributes_each_distinct_frame(self) -> None:
        self.assertEqual(row_frames("10,20,30"), [10, 20, 30])

    def test_a_frame_repeated_inside_one_row_counts_once(self) -> None:
        # Two ranks sharing a frame is a wasted slot; one row naming the same
        # frame twice is a TRAKE cardinality problem, which the validator owns.
        self.assertEqual(row_frames("10,10"), [10])

    def test_unparseable_parts_are_left_to_the_validator(self) -> None:
        self.assertEqual(row_frames("abc"), [])


class FindGroupsTests(unittest.TestCase):
    def test_a_clean_ranking_has_no_groups(self) -> None:
        rows = _rows(("q1", 1, "V1", "10"), ("q1", 2, "V1", "20"))
        self.assertEqual(find_groups(rows), [])

    def test_the_same_frame_in_two_ranks_is_one_group(self) -> None:
        rows = _rows(("q1", 1, "V1", "10"), ("q1", 2, "V1", "10"))
        self.assertEqual(find_groups(rows), [[0, 1]])

    def test_the_same_frame_in_a_different_video_is_not_a_collision(self) -> None:
        rows = _rows(("q1", 1, "V1", "10"), ("q1", 2, "V2", "10"))
        self.assertEqual(find_groups(rows), [])

    def test_the_same_frame_in_a_different_query_is_not_a_collision(self) -> None:
        # Each query is scored on its own 100 slots.
        rows = _rows(("q1", 1, "V1", "10"), ("q2", 1, "V1", "10"))
        self.assertEqual(find_groups(rows), [])

    def test_three_ranks_on_one_frame_is_one_group_of_three(self) -> None:
        rows = _rows(("q1", 1, "V1", "10"), ("q1", 2, "V1", "10"), ("q1", 3, "V1", "10"))
        self.assertEqual(find_groups(rows), [[0, 1, 2]])

    def test_trake_tuples_sharing_a_moment_are_not_a_collision(self) -> None:
        """F10: a TRAKE answer's identity is the whole ordered tuple.

        Round-1 shape, from BTC's own package: ``aic_trake`` walks the last
        moment while the opening three hold, so 100 distinct answers share
        frames pairwise. Comparing moment-by-moment called that 1137 duplicate
        slots and ``aic_freeze`` refused the submission over it.
        """
        rows = _rows(
            ("t1", 1, "L24_V011", "1612,5456,14012,14632"),
            ("t1", 2, "L24_V011", "1612,5456,14012,14412"),
            ("t1", 3, "L24_V011", "1612,5456,14012,14212"),
        )
        self.assertEqual(find_groups(rows), [])

    def test_two_identical_trake_tuples_are_a_group(self) -> None:
        """The other half of F10: real waste must still be caught."""
        rows = _rows(
            ("t1", 1, "L24_V011", "1612,5456,14012,14632"),
            ("t1", 2, "L24_V011", "1612,5456,14012,14632"),
        )
        self.assertEqual(find_groups(rows), [[0, 1]])

    def test_the_same_frames_in_a_different_order_are_different_answers(self) -> None:
        rows = _rows(("t1", 1, "V1", "10,20,30"), ("t1", 2, "V1", "30,20,10"))
        self.assertEqual(find_groups(rows), [])

    def test_a_single_frame_row_still_collides_with_an_identical_one(self) -> None:
        """KIS/Q&A is a 1-tuple, so nothing about those two task types moved."""
        rows = _rows(("q1", 1, "V1", "10"), ("q1", 2, "V1", "10"))
        self.assertEqual(find_groups(rows), [[0, 1]])

    def test_a_kis_frame_does_not_collide_with_a_trake_moment(self) -> None:
        """One frame is not the same answer as a tuple that happens to open on it."""
        rows = _rows(("t1", 1, "V1", "10"), ("t1", 2, "V1", "10,20,30"))
        self.assertEqual(find_groups(rows), [])

    def test_a_query_can_hold_more_than_one_group(self) -> None:
        """The q8 shape: a group at the top of the list and another far down it."""
        rows = _rows(
            ("q8", 1, "V1", "3010"),
            ("q8", 2, "V1", "3010"),
            ("q8", 10, "V1", "3695"),
            ("q8", 90, "V1", "3695"),
        )
        self.assertEqual(find_groups(rows), [[0, 1], [2, 3]])

    def test_members_are_ordered_by_rank(self) -> None:
        rows = _rows(("q1", 90, "V1", "10"), ("q1", 2, "V1", "10"))
        self.assertEqual(find_groups(rows), [[1, 0]])


class CollisionReportCliTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _write(self, name: str, rows: list[tuple[str, int, str, str]]) -> Path:
        path = self.tmp / name
        lines = ["query_id,rank,video_id,frame_id,answer_text"]
        lines += [f"{q},{r},{v},{f}," for q, r, v, f in rows]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path

    def test_the_report_counts_slots_groups_and_sizes(self) -> None:
        ranked = self._write(
            "ranked.csv",
            [
                ("q1", 1, "V1", "10"),
                ("q1", 2, "V1", "10"),
                ("q1", 3, "V1", "20"),
                ("q1", 4, "V1", "20"),
                ("q1", 5, "V1", "20"),
            ],
        )
        report = self.tmp / "collisions.json"
        self.assertEqual(main([str(ranked), "--json", str(report)]), 0)
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(data["duplicate_slots"], 3)
        self.assertEqual(data["collision_groups"], 2)
        self.assertEqual(data["group_size_histogram"], {"2": 1, "3": 1})
        self.assertEqual(data["queries_affected"], 1)

    def test_it_resolves_nothing(self) -> None:
        """No proposed frame, anywhere. Choosing an identity is Phase 3's job."""
        ranked = self._write("ranked.csv", [("q1", 1, "V1", "10"), ("q1", 2, "V1", "10")])
        sheet = self.tmp / "sheet.csv"
        report = self.tmp / "collisions.json"
        self.assertEqual(main([str(ranked), "--csv", str(sheet), "--json", str(report)]), 0)

        header = sheet.read_text(encoding="utf-8").splitlines()[0]
        self.assertNotIn("proposed", header)
        data = json.loads(report.read_text(encoding="utf-8"))
        self.assertFalse(data["resolved"])
        # The input is untouched: this tool only ever reads.
        self.assertEqual(
            ranked.read_text(encoding="utf-8").count("q1,2,V1,10"),
            1,
        )

    def test_a_clean_file_exits_zero_even_under_the_gate(self) -> None:
        ranked = self._write("ranked.csv", [("q1", 1, "V1", "10"), ("q1", 2, "V1", "20")])
        self.assertEqual(main([str(ranked), "--fail-on-collision"]), 0)

    def test_the_gate_is_opt_in(self) -> None:
        ranked = self._write("ranked.csv", [("q1", 1, "V1", "10"), ("q1", 2, "V1", "10")])
        # A report must not fail a pipeline merely by running...
        self.assertEqual(main([str(ranked)]), 0)
        # ...but the runbook needs it to be able to.
        self.assertEqual(main([str(ranked), "--fail-on-collision"]), 1)

    def test_the_machine_ranking_shows_what_retrieval_chose(self) -> None:
        """The q8 shape end to end: r1 was moved onto r2's own frame."""
        machine = self._write(
            "machine.csv", [("q8", 1, "L30_V017", "2986"), ("q8", 2, "L30_V017", "3010")]
        )
        centered = self._write(
            "centered.csv", [("q8", 1, "L30_V017", "3010"), ("q8", 2, "L30_V017", "3010")]
        )
        report_json = self.tmp / "center_report.json"
        report_json.write_text(
            json.dumps(
                {
                    "moves": [
                        {
                            "query_id": "q8",
                            "rank": "1",
                            "video_id": "L30_V017",
                            "from": 2986,
                            "to": 3010,
                        }
                    ]
                }
            ),
            encoding="utf-8",
        )
        sheet = self.tmp / "sheet.csv"
        self.assertEqual(
            main(
                [
                    str(centered),
                    "--machine",
                    str(machine),
                    "--center-report",
                    str(report_json),
                    "--csv",
                    str(sheet),
                ]
            ),
            0,
        )
        import csv as _csv

        with sheet.open(encoding="utf-8", newline="") as handle:
            rows = list(_csv.DictReader(handle))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["machine_frame_id"], "2986")
        self.assertEqual(rows[0]["center_suggested_frame_id"], "3010")
        # r2 never moved: its suggestion is its own frame, stated rather than
        # left blank, because blank reads as "centring had no opinion".
        self.assertEqual(rows[1]["machine_frame_id"], "3010")
        self.assertEqual(rows[1]["center_suggested_frame_id"], "3010")


class RehearsalCorpusTests(unittest.TestCase):
    """The number this tool exists to reproduce, on the artifact that produced it."""

    CENTERED = REPO_ROOT / "runs/r1_final_rehearsal/fused_centered.csv"

    @unittest.skipUnless(CENTERED.is_file(), "Round 1 rehearsal artifact not on this machine")
    def test_the_round1_centered_ranking_has_44_slots_in_43_groups(self) -> None:
        with TemporaryDirectory() as tmp:
            report = Path(tmp) / "collisions.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts/aic_collision_report.py"),
                    str(self.CENTERED),
                    "--json",
                    str(report),
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(data["rows"], 8100)
        self.assertEqual(data["duplicate_slots"], 44)
        self.assertEqual(data["collision_groups"], 43)
        self.assertEqual(data["group_size_histogram"], {"2": 42, "3": 1})
        self.assertEqual(data["queries_affected"], 28)

    REMEDIATED = REPO_ROOT / "runs/r1_duplicate_remediation/reviewed_FINAL_v2.csv"

    @unittest.skipUnless(REMEDIATED.is_file(), "Round 1 rehearsal artifact not on this machine")
    def test_the_remediated_ranking_has_none(self) -> None:
        with TemporaryDirectory() as tmp:
            report = Path(tmp) / "collisions.json"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts/aic_collision_report.py"),
                    str(self.REMEDIATED),
                    "--json",
                    str(report),
                    "--fail-on-collision",
                ],
                capture_output=True,
                text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            data = json.loads(report.read_text(encoding="utf-8"))
        self.assertEqual(data["duplicate_slots"], 0)
        self.assertEqual(data["collision_groups"], 0)


if __name__ == "__main__":
    unittest.main()
