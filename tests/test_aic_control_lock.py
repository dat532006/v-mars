"""The 18-control byte-equality gate.

The gate replaces a "did not decrease" claim that needs 18 labels with a
"came back byte-identical" claim that needs none. That trade is only sound if
the comparison ignores everything which is not the ranking and refuses
everything it cannot compare -- these tests pin both halves.

Stdlib plus numpy (which CI installs); no real corpus, no cv2, no network.
"""

import csv
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

SCRIPT = REPO_ROOT / "scripts" / "aic_control_lock.py"

EXIT_OK, EXIT_GATE_RED, EXIT_BLOCKED = 0, 1, 2

#: Two text-bearing questions and three controls, tagged the way
#: ``aic_make_benchmark.py`` tags the real 25.
BENCH = [
    {"n": 1, "query_id": "q-t1", "capability": ["qa", "text_on_screen"]},
    {"n": 2, "query_id": "q-c1", "capability": ["kis", "multi_scene"]},
    {"n": 3, "query_id": "q-c2", "capability": ["kis"]},
    {"n": 4, "query_id": "q-t2", "capability": ["kis", "text_on_screen"]},
    {"n": 5, "query_id": "q-c3", "capability": ["kis", "person_attribute"]},
]

BASE_ROWS = [
    ("q-t1", 1, "L21_V001", 100),
    ("q-t1", 2, "L21_V001", 200),
    ("q-c1", 1, "L22_V001", 300),
    ("q-c1", 2, "L22_V002", 400),
    ("q-c2", 1, "L23_V001", 500),
    ("q-c2", 2, "L23_V002", 600),
    ("q-t2", 1, "L24_V001", 700),
    ("q-t2", 2, "L24_V002", 800),
    ("q-c3", 1, "L25_V001", 900),
    ("q-c3", 2, "L25_V002", 1000),
]


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


class ControlLockTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(__file__).resolve().parent / "_tmp_control_lock"
        self.tmp.mkdir(exist_ok=True)
        self.bench = self.tmp / "bench.jsonl"
        self.bench.write_text(
            "\n".join(json.dumps(row, ensure_ascii=False) for row in BENCH) + "\n",
            encoding="utf-8",
        )
        self.lock = self.tmp / "lock.json"
        self.base = self.write_ranked("base.csv", BASE_ROWS)

    def tearDown(self):
        for child in sorted(self.tmp.rglob("*"), reverse=True):
            child.unlink() if child.is_file() else child.rmdir()
        self.tmp.rmdir()

    def write_ranked(self, name, rows, *, encoding="utf-8", newline="\r\n") -> Path:
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator=newline)
        writer.writerow(["query_id", "rank", "video_id", "frame_id", "answer_text"])
        writer.writerows(rows)
        path = self.tmp / name
        path.write_bytes(buffer.getvalue().encode(encoding))
        return path

    def lock_base(self, **kw) -> subprocess.CompletedProcess:
        args = [
            "lock",
            "--ranked",
            str(self.base),
            "--benchmark",
            str(self.bench),
            "--channel",
            "raw_core",
            "--out",
            str(self.lock),
        ]
        args += kw.pop("extra", [])
        return run(*args)

    def verify(self, ranked: Path, *extra: str) -> subprocess.CompletedProcess:
        return run(
            "verify",
            "--lock",
            str(self.lock),
            "--ranked",
            str(ranked),
            "--channel",
            "raw_core",
            *extra,
        )

    # -- the split ---------------------------------------------------------- #
    def test_the_control_set_comes_from_the_capability_tag(self):
        proc = self.lock_base()
        self.assertEqual(proc.returncode, EXIT_OK, proc.stderr)
        record = json.loads(self.lock.read_text(encoding="utf-8"))
        channel = record["channels"]["raw_core"]
        self.assertEqual(channel["control_ids"], ["q-c1", "q-c2", "q-c3"])
        self.assertEqual(channel["text_ids"], ["q-t1", "q-t2"])

    # -- green -------------------------------------------------------------- #
    def test_an_identical_run_is_green(self):
        self.lock_base()
        self.assertEqual(self.verify(self.base).returncode, EXIT_OK)

    def test_a_bom_and_crlf_reshuffle_is_still_green(self):
        # aic_arm_raw.py writes utf-8-sig, submission.py writes utf-8. Neither
        # is a change to the ranking, and a gate that fired on it would be
        # useless on the first run lane A did through a different writer.
        self.lock_base()
        other = self.write_ranked("bom.csv", BASE_ROWS, encoding="utf-8-sig", newline="\n")
        self.assertEqual(self.verify(other).returncode, EXIT_OK)

    def test_review_filling_in_answer_text_is_still_green(self):
        self.lock_base()
        reviewed = [
            (row[0], row[1], row[2], row[3], "đáp án") if row[0] == "q-c1" else row
            for row in BASE_ROWS
        ]
        self.assertEqual(self.verify(self.write_ranked("rev.csv", reviewed)).returncode, EXIT_OK)

    # -- red ---------------------------------------------------------------- #
    def test_one_moved_control_turns_the_gate_red(self):
        self.lock_base()
        moved = list(BASE_ROWS)
        moved[3] = ("q-c1", 2, "L29_V099", 400)
        proc = self.verify(self.write_ranked("moved.csv", moved), "--baseline", str(self.base))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("q-c1", proc.stdout)
        self.assertIn("GATE RED", proc.stdout)

    def test_the_report_names_the_first_diverging_rank_and_both_rows(self):
        self.lock_base()
        moved = list(BASE_ROWS)
        moved[3] = ("q-c1", 2, "L29_V099", 400)
        report = self.tmp / "GATE.md"
        self.verify(
            self.write_ranked("moved2.csv", moved),
            "--baseline",
            str(self.base),
            "--report",
            str(report),
        )
        text = report.read_text(encoding="utf-8")
        self.assertIn("rank 2", text)
        self.assertIn("L22_V002/400", text)  # what was locked
        self.assertIn("L29_V099/400", text)  # what came back
        self.assertIn("GATE RED", text)

    # -- text-bearing is recorded, not gated -------------------------------- #
    def test_moving_a_text_question_does_not_fail_the_gate(self):
        # The 7 are supposed to move -- that is the point of the channel. The
        # gate is only the 18.
        self.lock_base()
        moved = list(BASE_ROWS)
        moved[1] = ("q-t1", 2, "L29_V099", 200)
        proc = self.verify(self.write_ranked("textmove.csv", moved))
        self.assertEqual(proc.returncode, EXIT_OK, proc.stdout)
        self.assertIn("text-bearing   changed", proc.stdout)

    # -- blocked ------------------------------------------------------------ #
    def test_a_missing_control_is_blocked_not_passed(self):
        self.lock_base()
        partial = [row for row in BASE_ROWS if row[0] != "q-c2"]
        proc = self.verify(self.write_ranked("partial.csv", partial))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("q-c2", proc.stdout)

    def test_a_changed_slot_count_is_blocked_not_scored(self):
        self.lock_base()
        truncated = [row for row in BASE_ROWS if not (row[0] == "q-c1" and row[1] == 2)]
        proc = self.verify(self.write_ranked("trunc.csv", truncated))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("RANK_COUNT_CHANGED", proc.stdout)

    def test_relocking_a_channel_needs_an_explicit_replace(self):
        self.lock_base()
        again = self.lock_base()
        self.assertEqual(again.returncode, EXIT_BLOCKED, again.stdout)
        self.assertIn("already locked", again.stdout)
        forced = self.lock_base(extra=["--replace"])
        self.assertEqual(forced.returncode, EXIT_OK, forced.stdout)

    def test_a_benchmark_that_changed_bytes_is_blocked(self):
        self.lock_base()
        self.bench.write_text(
            "\n".join(json.dumps(row) for row in BENCH[:-1]) + "\n", encoding="utf-8"
        )
        proc = self.lock_base(extra=["--replace"])
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)

    def test_a_missing_channel_is_blocked(self):
        self.lock_base()
        proc = run(
            "verify",
            "--lock",
            str(self.lock),
            "--ranked",
            str(self.base),
            "--channel",
            "production_order",
        )
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)

    # -- canon -------------------------------------------------------------- #
    def test_canon_prints_only_the_requested_subset(self):
        proc = run(
            "canon",
            "--ranked",
            str(self.base),
            "--benchmark",
            str(self.bench),
            "--subset",
            "control",
        )
        self.assertEqual(proc.returncode, EXIT_OK, proc.stderr)
        lines = [line for line in proc.stdout.splitlines() if line.strip()]
        self.assertEqual(len(lines), 6)
        self.assertTrue(all(line.startswith("q-c") for line in lines), lines)


class ProductionOrderChannelTests(unittest.TestCase):
    """The second ordering: what the operator route returns, derived offline."""

    def setUp(self):
        self.tmp = Path(__file__).resolve().parent / "_tmp_prod_channel"
        self.tmp.mkdir(exist_ok=True)
        self.bench = self.tmp / "bench.jsonl"
        self.bench.write_text("\n".join(json.dumps(row) for row in BENCH) + "\n", encoding="utf-8")
        # A corpus where q-c1's two slots share a shot, so diversify has to move
        # the second one down. meta.json must agree with rows.jsonl or
        # load_shot_map refuses it.
        self.corpus = self.tmp / "corpus"
        self.corpus.mkdir(exist_ok=True)
        rows = [
            {"row": 0, "video_id": "L22_V001", "n": 1, "frame_idx": 300, "shot_id": 7},
            {"row": 1, "video_id": "L22_V002", "n": 2, "frame_idx": 400, "shot_id": 7},
        ]
        (self.corpus / "rows.jsonl").write_text(
            "\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8"
        )
        (self.corpus / "meta.json").write_text(
            json.dumps({"n_rows": 2, "n_shots": 2}), encoding="utf-8"
        )

    def tearDown(self):
        for child in sorted(self.tmp.rglob("*"), reverse=True):
            child.unlink() if child.is_file() else child.rmdir()
        self.tmp.rmdir()

    def test_production_order_needs_a_corpus(self):
        ranked = self.tmp / "r.csv"
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\n")
        writer.writerow(["query_id", "rank", "video_id", "frame_id", "answer_text"])
        writer.writerows(BASE_ROWS)
        ranked.write_text(buffer.getvalue(), encoding="utf-8")
        proc = run(
            "canon",
            "--ranked",
            str(ranked),
            "--benchmark",
            str(self.bench),
            "--channel",
            "production_order",
        )
        self.assertNotEqual(proc.returncode, EXIT_OK)
        self.assertIn("corpus-dir", proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
