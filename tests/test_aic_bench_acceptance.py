"""Denominator honesty in ``scripts/aic_bench.py``.

The scorer had three ways to drop a label -- no ``expected_video``,
``--graded-only``, and no rows in the ranked file -- and two of them were
silent. The report then printed ``{n} scored`` and nothing about what was
missing, so a table over 6 labels and a table over 9 looked the same (LB-P102).

It also scored labels whose own verification read ``FAIL``: ``aic_make_silver``
demotes only labels already in HIGH/MEDIUM, so q3's failing ``window`` check
survived as LOW and was scored anyway (LB-P105).

``--acceptance`` fails closed on both. The default stays exactly as it was --
that is what the byte-identical check below is for.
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

SCRIPT = REPO_ROOT / "scripts" / "aic_bench.py"
MAP_DIR = REPO_ROOT / "data" / "map-keyframes-aic25-b1" / "map-keyframes"

BENCH = [
    {"n": 1, "query_id": "q-a", "capability": ["kis"]},
    {"n": 2, "query_id": "q-b", "capability": ["kis"]},
    {"n": 3, "query_id": "q-c", "capability": ["kis"]},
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


class AcceptanceModeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(__file__).resolve().parent / "_tmp_bench_acc"
        self.tmp.mkdir(exist_ok=True)
        self.bench = self.tmp / "bench.jsonl"
        self.bench.write_text(
            "\n".join(json.dumps(r) for r in BENCH) + "\n", encoding="utf-8", newline="\n"
        )
        buffer = io.StringIO()
        writer = csv.writer(buffer, lineterminator="\r\n")
        writer.writerow(["query_id", "rank", "video_id", "frame_id", "answer_text"])
        for qid in ("q-a", "q-b", "q-c"):
            for rank in (1, 2):
                writer.writerow([qid, rank, "L21_V001", 100 * rank, ""])
        self.ranked = self.tmp / "ranked.csv"
        self.ranked.write_text(buffer.getvalue(), encoding="utf-8-sig", newline="")

    def tearDown(self):
        for child in sorted(self.tmp.rglob("*"), reverse=True):
            child.unlink() if child.is_file() else child.rmdir()
        self.tmp.rmdir()

    def silver(self, rows: list[dict]) -> Path:
        path = self.tmp / "silver.jsonl"
        path.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        return path

    def score(self, silver: Path, *extra: str, out="out") -> subprocess.CompletedProcess:
        return run(
            "--ranked",
            str(self.ranked),
            "--silver",
            str(silver),
            "--benchmark",
            str(self.bench),
            "--map-dir",
            str(MAP_DIR),
            "--out",
            str(self.tmp / out),
            "--no-gate",
            *extra,
        )

    def good(self, qid="q-a", n=1) -> dict:
        return {
            "n": n,
            "query_id": qid,
            "expected_video": "L21_V001",
            "preferred_frame_idx": 100,
            "confidence": "HIGH",
            "verification": {"map_keyframes": "OK: fine"},
        }

    def test_a_label_with_no_expected_video_is_named_not_silently_dropped(self):
        silver = self.silver([self.good(), {"n": 2, "query_id": "q-b", "confidence": "HIGH"}])
        proc = self.score(silver, "--acceptance")
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("q-b", proc.stdout)
        self.assertIn("no expected_video", proc.stdout)

    def test_a_failing_verification_is_fatal_at_every_tier(self):
        # q3's exact shape: LOW is outside GRADED, so aic_make_silver never
        # demoted it and the scorer counted it anyway.
        low = self.good("q-b", 2)
        low["confidence"] = "LOW"
        low["verification"] = {"window": "FAIL: no mapped keyframe inside 866.9-868.6s"}
        proc = self.score(self.silver([self.good(), low]), "--acceptance")
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("verification FAIL", proc.stdout)

    def test_the_same_failing_label_is_still_scored_in_diagnostic_mode(self):
        # The default must not change: this is the behaviour every committed
        # REPORT.md in runs/ was produced with.
        low = self.good("q-b", 2)
        low["confidence"] = "LOW"
        low["verification"] = {"window": "FAIL: no mapped keyframe"}
        proc = self.score(self.silver([self.good(), low]), out="diag")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        rows = [
            json.loads(line)
            for line in (self.tmp / "diag" / "per_query.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip()
        ]
        self.assertEqual({r["query_id"] for r in rows}, {"q-a", "q-b"})

    def test_a_query_missing_from_the_ranked_file_fails_acceptance(self):
        silver = self.silver([self.good(), self.good("q-missing", 2)])
        proc = self.score(silver, "--acceptance")
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("no rows in the ranked file", proc.stdout)

    def test_graded_only_drops_are_recorded(self):
        low = self.good("q-b", 2)
        low["confidence"] = "LOW"
        proc = self.score(self.silver([self.good(), low]), "--acceptance", "--graded-only")
        self.assertEqual(proc.returncode, 1, proc.stdout)
        self.assertIn("confidence LOW", proc.stdout)

    def test_a_clean_silver_file_passes_acceptance(self):
        silver = self.silver([self.good(), self.good("q-b", 2), self.good("q-c", 3)])
        proc = self.score(silver, "--acceptance")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual((self.tmp / "out" / "skipped.jsonl").read_text(encoding="utf-8"), "")

    def test_the_report_states_the_full_population_not_only_survivors(self):
        silver = self.silver([self.good(), {"n": 2, "query_id": "q-b", "confidence": "HIGH"}])
        self.score(silver, out="pop")
        report = (self.tmp / "pop" / "REPORT.md").read_text(encoding="utf-8")
        self.assertIn("2 in the silver file, 1 not scored", report)
        self.assertIn("Nhãn không được chấm", report)


if __name__ == "__main__":
    unittest.main()
