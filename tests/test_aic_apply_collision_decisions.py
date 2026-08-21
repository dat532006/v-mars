"""Phase 3a — a human resolves every collision group, or nothing is written.

This is the one review step that is *expected* to change frames a human already
approved once, so "nothing changed" cannot be the guard. The four drills at the
bottom are the ones run against the rehearsal artifact: a decision aimed outside
a collision group, a hand-typed frame that is not a keyframe, a group left
half-decided, and a sheet built before the ranking moved on. All four must exit
non-zero having written nothing.
"""

from __future__ import annotations

import csv
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from backend.aic.corpus import Corpus, CorpusRow, save_corpus
from scripts.aic_apply_collision_decisions import (
    ACTIONS,
    DECISION_COLUMNS,
    duplicate_report,
    main,
)

#: The q8 shape, in miniature and with the same numbers. Rank 1 was nudged onto
#: rank 2's own frame, so the collision is between a row that moved and a row
#: that never did — which is why "skip the move when the target is taken" cannot
#: fix it: rank 2 has no move to skip.
Q8_MACHINE = {1: 2986, 2: 3010}
Q8_CENTERED = {1: 3010, 2: 3010}


def _write_csv(path: Path, columns: list[str], rows: list[dict]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in columns})
    return path


class DuplicateReportTests(unittest.TestCase):
    def test_it_counts_wasted_slots_not_groups(self) -> None:
        rows = [
            {"query_id": "q1", "video_id": "V1", "frame_id": "10"},
            {"query_id": "q1", "video_id": "V1", "frame_id": "10"},
            {"query_id": "q1", "video_id": "V1", "frame_id": "10"},
        ]
        report = duplicate_report(rows)
        self.assertEqual(report["duplicate_rows"], 2)
        self.assertEqual(report["queries_affected"], 1)

    def test_a_clean_ranking_reports_nothing(self) -> None:
        rows = [
            {"query_id": "q1", "video_id": "V1", "frame_id": "10"},
            {"query_id": "q1", "video_id": "V1", "frame_id": "20"},
        ]
        self.assertEqual(duplicate_report(rows)["duplicate_rows"], 0)


class ApplyDecisionsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

        self.corpus = self.tmp / "corpus"
        rows = [
            CorpusRow(
                row=i,
                video_id="L30_V017",
                n=i + 1,
                frame_idx=frame,
                pts_time=frame / 25.0,
                shot_id=0,
            )
            for i, frame in enumerate((2986, 3010, 3050))
        ]
        save_corpus(
            Corpus(features=np.zeros((len(rows), 2), dtype=np.float32), rows=rows), self.corpus
        )

        # The ranking under review: rank 1 and rank 2 both on 3010, plus an
        # untouched third rank that must survive the whole exercise unchanged.
        self.ranked = _write_csv(
            self.tmp / "reviewed.csv",
            ["query_id", "rank", "video_id", "frame_id", "answer_text"],
            [
                {"query_id": "q8", "rank": 1, "video_id": "L30_V017", "frame_id": 3010},
                {"query_id": "q8", "rank": 2, "video_id": "L30_V017", "frame_id": 3010},
                {"query_id": "q8", "rank": 3, "video_id": "L30_V017", "frame_id": 3050},
            ],
        )
        self.sheet = _write_csv(
            self.tmp / "collisions.csv",
            [
                "query_id",
                "collision_group",
                "rank",
                "video_id",
                "machine_frame_id",
                "center_suggested_frame_id",
                "current_frame_id",
            ],
            [
                {
                    "query_id": "q8",
                    "collision_group": "G001",
                    "rank": rank,
                    "video_id": "L30_V017",
                    "machine_frame_id": Q8_MACHINE[rank],
                    "center_suggested_frame_id": Q8_CENTERED[rank],
                    "current_frame_id": 3010,
                }
                for rank in (1, 2)
            ],
        )
        self.out = self.tmp / "reviewed_final.csv"
        self.ledger = self.tmp / "ledger.json"

    def _decision(self, rank: int, action: str, final: int, **overrides) -> dict:
        row = {
            "query_id": "q8",
            "rank": rank,
            "collision_group": "G001",
            "video_id": "L30_V017",
            "review_input_frame_id": 3010,
            "machine_frame_id": Q8_MACHINE.get(rank, ""),
            "center_suggested_frame_id": Q8_CENTERED.get(rank, ""),
            "action": action,
            "final_frame_id": final,
            "evidence": "keyframe_jpeg_reviewed",
            "reason": "test",
        }
        row.update(overrides)
        return row

    def _run(self, decisions: list[dict]) -> int:
        path = _write_csv(self.tmp / "decisions.csv", DECISION_COLUMNS, decisions)
        return main(
            [
                "--ranked",
                str(self.ranked),
                "--sheet",
                str(self.sheet),
                "--decisions",
                str(path),
                "--out",
                str(self.out),
                "--ledger",
                str(self.ledger),
                "--corpus-dir",
                str(self.corpus),
            ]
        )

    def _rows(self) -> list[dict[str, str]]:
        with self.out.open(encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def test_the_human_swap_that_recovers_the_wasted_slot_is_expressible(self) -> None:
        """rank 1 keeps the centred frame; rank 2 takes back the one it vacated.

        No per-row rule can produce this — rank 2 never "owned" 2986. The
        decision is about the group, which is why a person makes it.
        """
        code = self._run(
            [
                self._decision(1, "keep_current", 3010),
                self._decision(2, "restore_group_identity", 2986),
            ]
        )

        self.assertEqual(code, 0)
        self.assertEqual([row["frame_id"] for row in self._rows()], ["3010", "2986", "3050"])
        ledger = json.loads(self.ledger.read_text(encoding="utf-8"))
        self.assertEqual(ledger["duplicates_before"], 1)
        self.assertEqual(ledger["duplicates_after"], 0)
        self.assertEqual(ledger["rows_changed"], 1)
        self.assertEqual(ledger["non_collision_rows_changed"], 0)
        self.assertEqual(len(ledger["entries"]), 2)

    def test_every_change_names_where_the_frame_came_from(self) -> None:
        self._run(
            [
                self._decision(1, "keep_current", 3010),
                self._decision(2, "restore_group_identity", 2986),
            ]
        )
        entries = {
            entry["rank"]: entry
            for entry in json.loads(self.ledger.read_text(encoding="utf-8"))["entries"]
        }
        self.assertEqual(entries[2]["machine_frame_id"], "3010")
        self.assertEqual(entries[2]["center_suggested_frame_id"], "3010")
        self.assertEqual(entries[2]["review_input_frame_id"], "3010")
        self.assertEqual(entries[2]["approved_frame_id"], "2986")
        self.assertEqual(entries[2]["approval_source"], "restore_group_identity")
        self.assertEqual(entries[2]["evidence"], "keyframe_jpeg_reviewed")

    def test_a_row_outside_any_collision_group_cannot_be_touched(self) -> None:
        """Drill 1. This is what makes non_collision_rows_changed = 0 provable."""
        code = self._run(
            [
                self._decision(1, "keep_current", 3010),
                self._decision(2, "restore_group_identity", 2986),
                self._decision(3, "manual_mapped", 2986, review_input_frame_id=3050),
            ]
        )
        self.assertEqual(code, 1)
        self.assertFalse(self.out.exists())

    def test_a_frame_that_is_not_a_mapped_keyframe_is_refused(self) -> None:
        """Drill 2. Mapped-only review: a typed frame index is not an answer."""
        code = self._run(
            [
                self._decision(1, "keep_current", 3010),
                self._decision(2, "manual_mapped", 3744),
            ]
        )
        self.assertEqual(code, 1)
        self.assertFalse(self.out.exists())

    def test_a_half_decided_group_is_refused(self) -> None:
        """Drill 3. This is precisely how a duplicate survives into the ZIP."""
        code = self._run([self._decision(1, "keep_current", 3010)])
        self.assertEqual(code, 1)
        self.assertFalse(self.out.exists())

    def test_a_stale_sheet_is_refused(self) -> None:
        """Drill 4. The ranking moved on after the sheet was built."""
        code = self._run(
            [
                self._decision(1, "keep_current", 3010, review_input_frame_id=2986),
                self._decision(2, "restore_group_identity", 2986),
            ]
        )
        self.assertEqual(code, 1)
        self.assertFalse(self.out.exists())

    def test_decisions_that_leave_a_duplicate_behind_write_nothing(self) -> None:
        """Both ranks decided, both keeping 3010: still a wasted slot."""
        code = self._run(
            [
                self._decision(1, "keep_current", 3010),
                self._decision(2, "keep_current", 3010),
            ]
        )
        self.assertEqual(code, 1)
        self.assertFalse(self.out.exists())

    def test_keep_current_must_actually_keep_the_current_frame(self) -> None:
        code = self._run(
            [
                self._decision(1, "keep_current", 2986),
                self._decision(2, "keep_current", 3010),
            ]
        )
        self.assertEqual(code, 1)
        self.assertFalse(self.out.exists())

    def test_an_unknown_action_is_refused(self) -> None:
        code = self._run(
            [
                self._decision(1, "auto_resolve", 3010),
                self._decision(2, "restore_group_identity", 2986),
            ]
        )
        self.assertEqual(code, 1)
        self.assertFalse(self.out.exists())

    def test_there_is_no_automatic_action(self) -> None:
        """The tool records decisions; it never makes one."""
        self.assertEqual(ACTIONS, ("keep_current", "restore_group_identity", "manual_mapped"))

    def test_the_template_lists_every_collision_row_with_the_answers_blank(self) -> None:
        template = self.tmp / "template.csv"
        code = main(
            ["--ranked", str(self.ranked), "--sheet", str(self.sheet), "--template", str(template)]
        )

        self.assertEqual(code, 0)
        with template.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 2)
        self.assertEqual([row["action"] for row in rows], ["", ""])
        self.assertEqual([row["final_frame_id"] for row in rows], ["", ""])
        self.assertEqual([row["review_input_frame_id"] for row in rows], ["3010", "3010"])
        # A template is not an application: it must not have written a ranking.
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
