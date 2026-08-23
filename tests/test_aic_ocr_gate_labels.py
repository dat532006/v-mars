"""The independent-label path for the 7 text-bearing questions.

The gate exists because ``silver_r1.jsonl`` cannot support it: it scores 3 of
the 7, q4's label was grounded on the OCR artifact, and q3 ships a label whose
own ``window`` check reads ``FAIL``. These tests pin the three properties that
make the replacement worth trusting -- it fails closed, it cannot cite OCR, and
a failing check is fatal at every confidence tier.

Subprocess-driven so exit codes are covered too: 0 green, 1 red, 2 blocked.
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

SCRIPT = REPO_ROOT / "scripts" / "aic_ocr_gate_labels.py"
EXIT_OK, EXIT_GATE_RED, EXIT_BLOCKED = 0, 1, 2

PROTOCOL = {
    "schema_version": 1,
    "seed": 4242,
    "query_ids": ["q-t1", "q-t2"],
    "benchmark_path": "",  # filled in by setUp
    "benchmark_sha256": "",
    "ranked_path": "r.csv",
    "ranked_sha256": "0" * 64,
    "sheets": {},
    "evidence_kinds": [
        "rank_sheet",
        "contact_sheet",
        "keyframe_jpg",
        "media_info",
        "map_keyframes",
    ],
    "excluded_inputs": [{"path": "runs/ocr/ocr_keyframes.jsonl", "sha256": None, "reason": "x"}],
}

BENCH = [
    {
        "n": 1,
        "query_id": "q-t1",
        "query_vi": "biển hiệu zzzzqqqq wwwwvvvv trong khung hình",
        "capability": ["qa", "text_on_screen"],
    },
    {
        "n": 2,
        "query_id": "q-t2",
        "query_vi": "bảng chữ xxxxyyyy uuuutttt trong khung hình",
        "capability": ["kis", "text_on_screen"],
    },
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


class GateLabelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(__file__).resolve().parent / "_tmp_gate_labels"
        self.tmp.mkdir(exist_ok=True)
        self.bench = self.tmp / "bench.jsonl"
        self.bench.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in BENCH) + "\n", encoding="utf-8"
        )
        self.sheet = self.tmp / "sheet.jpg"
        self.sheet.write_bytes(b"not really a jpeg")
        self.sheets = {}
        for qid in ("q-t1", "q-t2"):
            path = self.tmp / f"{qid}_rank.jpg"
            path.write_bytes(f"not really a jpeg for {qid}".encode())
            self.sheets[qid] = path

        import hashlib

        protocol = dict(PROTOCOL)
        protocol["benchmark_path"] = str(self.bench.relative_to(REPO_ROOT).as_posix())
        protocol["benchmark_sha256"] = hashlib.sha256(self.bench.read_bytes()).hexdigest()
        self.protocol = self.tmp / "protocol.json"
        self.protocol.write_text(json.dumps(protocol), encoding="utf-8", newline="\n")

    def tearDown(self):
        for child in sorted(self.tmp.rglob("*"), reverse=True):
            child.unlink() if child.is_file() else child.rmdir()
        self.tmp.rmdir()

    def adj(self, rows: list[dict], name="adj.jsonl") -> Path:
        path = self.tmp / name
        path.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        return path

    def good_row(self, qid="q-t1", n=1) -> dict:
        return {
            "n": n,
            "query_id": qid,
            "verdict": "GROUNDED",
            "expected_video": "L21_V023",
            "window_kf": [203, 206],
            "confidence": "HIGH",
            "answer_text": "5",
            "evidence": [self.sheet_evidence(qid)],
            "adjudicator": "tester",
            "adjudicated_utc": "2026-08-23T14:00:00Z",
            "protocol_seed": 4242,
        }

    def sheet_evidence(self, qid="q-t1") -> dict:
        """A sheet citation that names the query and pins the bytes."""
        import hashlib

        path = self.sheets[qid]
        return {
            "kind": "rank_sheet",
            "path": path.relative_to(REPO_ROOT).as_posix(),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }

    def check(self, path: Path) -> subprocess.CompletedProcess:
        return run("check", "--adjudication", str(path), "--protocol", str(self.protocol))

    # -- fails closed -------------------------------------------------------- #
    def test_an_unadjudicated_template_is_red_not_green(self):
        rows = [
            {"n": 1, "query_id": "q-t1", "verdict": None},
            {"n": 2, "query_id": "q-t2", "verdict": None},
        ]
        proc = self.check(self.adj(rows))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("not adjudicated yet", proc.stdout)

    def test_a_missing_query_is_named_not_dropped(self):
        proc = self.check(self.adj([self.good_row()]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("q-t2", proc.stdout)
        self.assertIn("missing from the adjudication file", proc.stdout)

    def test_a_wrong_seed_blocks(self):
        row = self.good_row()
        row["protocol_seed"] = 1
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("protocol_seed", proc.stdout)

    def test_a_benchmark_that_changed_since_sealing_blocks(self):
        self.bench.write_text(json.dumps(BENCH[0]) + "\n", encoding="utf-8")
        proc = self.check(self.adj([self.good_row()]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("benchmark bytes changed", proc.stdout)

    def test_a_missing_protocol_blocks(self):
        proc = run(
            "check",
            "--adjudication",
            str(self.adj([self.good_row()])),
            "--protocol",
            str(self.tmp / "nope.json"),
        )
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)

    # -- cannot cite OCR ----------------------------------------------------- #
    def test_ocr_expect_is_refused_outright(self):
        # This is the key that would reach verify()'s ocr_corroboration branch.
        row = self.good_row()
        row["ocr_expect"] = ["london zoo"]
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("ocr_expect", proc.stdout)

    def test_the_ocr_artifact_is_not_an_allowed_evidence_kind(self):
        row = self.good_row()
        row["evidence"] = [{"kind": "ocr_jsonl", "path": "runs/ocr/ocr_keyframes.jsonl"}]
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("ocr_jsonl", proc.stdout)

    def test_evidence_that_changed_since_it_was_cited_blocks(self):
        row = self.good_row()
        row["evidence"] = [
            {
                "kind": "rank_sheet",
                "path": self.sheet.relative_to(REPO_ROOT).as_posix(),
                "sha256": "0" * 64,
            }
        ]
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("has changed since it was cited", proc.stdout)

    def test_evidence_that_does_not_exist_blocks(self):
        row = self.good_row()
        row["evidence"] = [{"kind": "rank_sheet", "path": "runs/ocr_gate/sheets/nope.jpg"}]
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)

    # -- a grounded label has to be a real label ----------------------------- #
    def test_grounded_without_a_sheet_is_red(self):
        row = self.good_row()
        row["evidence"] = []
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("needs at least one sheet", proc.stdout)

    def test_grounded_without_a_window_is_red(self):
        # q3's shape: a preferred frame the map does not contain is not a moment.
        row = self.good_row()
        row["window_kf"] = None
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("window_kf", proc.stdout)

    def test_grounded_without_an_adjudicator_is_red(self):
        row = self.good_row()
        row["adjudicator"] = ""
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)

    def test_an_unknown_verdict_blocks(self):
        row = self.good_row()
        row["verdict"] = "PROBABLY"
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)

    # -- the not-found verdicts are reported, but they are not passes -------- #
    def test_not_in_corpus_is_named_but_does_not_pass_the_gate(self):
        """NOT_IN_CORPUS is an honest verdict and still not a green light.

        The earlier contract took a floor of 5 of 7, so a run could go green
        while two questions were never grounded at all. The gate is exact now:
        the verdict is still printed by name -- never a silent hole in the
        denominator -- but it keeps the gate red.
        """
        row = {
            "n": 2,
            "query_id": "q-t2",
            "verdict": "NOT_IN_CORPUS",
            "evidence": [self.sheet_evidence("q-t2")],
            "adjudicator": "tester",
            "adjudicated_utc": "2026-08-23T14:00:00Z",
            "protocol_seed": 4242,
        }
        proc = self.check(self.adj([self.good_row(), row]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("NOT_IN_CORPUS", proc.stdout)
        self.assertIn("q-t2", proc.stdout)
        self.assertIn("not passes", proc.stdout)

    # -- what the pre-T3.2 audit found missing ------------------------------- #
    def test_a_duplicate_row_blocks_instead_of_growing_the_denominator(self):
        """Two rows for one question: refuse rather than pick one."""
        proc = self.check(self.adj([self.good_row(), self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("appears more than once", proc.stdout)

    def test_an_n_that_disagrees_with_the_benchmark_blocks(self):
        """``build`` copies ``n`` into the label, so a wrong ``n`` mislabels."""
        row = self.good_row()
        row["n"] = 99
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("but the benchmark says", proc.stdout)

    def test_evidence_without_a_sha256_blocks(self):
        """A path alone does not pin the bytes the adjudicator looked at."""
        row = self.good_row()
        row["evidence"] = [
            {"kind": "rank_sheet", "path": self.sheets["q-t1"].relative_to(REPO_ROOT).as_posix()}
        ]
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("cites no sha256", proc.stdout)

    def test_citing_another_questions_sheet_is_red(self):
        """A sheet is evidence for the question it was rendered for."""
        row = self.good_row()
        row["evidence"] = [self.sheet_evidence("q-t2")]
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("no cited sheet belongs to this query", proc.stdout)

    def test_a_circularity_check_that_cannot_run_is_red_not_silent(self):
        """A query with nothing to key on leaves the check unrun -- so, red.

        The quoted-string-only detector returned ``None`` for every real
        question and that ``None`` read as a pass. A check that did not run must
        not be indistinguishable from one that did.
        """
        bench = [dict(row) for row in BENCH]
        bench[0]["query_vi"] = "một ai đó"  # every token folds under 4 chars
        self.bench.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in bench) + "\n", encoding="utf-8"
        )
        import hashlib

        protocol = json.loads(self.protocol.read_text(encoding="utf-8"))
        protocol["benchmark_sha256"] = hashlib.sha256(self.bench.read_bytes()).hexdigest()
        self.protocol.write_text(json.dumps(protocol), encoding="utf-8", newline="\n")

        proc = self.check(self.adj([self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("circularity check could not run", proc.stdout)

    def test_an_override_with_a_reason_is_loud_but_not_fatal(self):
        """The override exists to be usable; without a reason it is not one."""
        row = self.good_row()
        row["circularity_override"] = {"reason": "re-grounded from the contact sheet"}
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_OK, proc.stdout)
        self.assertIn("re-grounded from the contact sheet", proc.stdout)

    def test_an_override_without_a_reason_is_red(self):
        row = self.good_row()
        row["circularity_override"] = {"reason": "   "}
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("no reason is not an override", proc.stdout)

    def test_a_fully_adjudicated_file_is_green(self):
        proc = self.check(self.adj([self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_OK, proc.stdout)
        self.assertIn("GATE GREEN", proc.stdout)


if __name__ == "__main__":
    unittest.main()
