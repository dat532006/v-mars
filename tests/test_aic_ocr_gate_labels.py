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
REAL_Q3_ID = "query-p1-3-qa"

PROTOCOL = {
    "schema_version": 2,
    "seed": 4242,
    "query_ids": ["q-t1", "q-t2"],
    "corpus_authority": "test-corpus",
    "ranked_authority": "production_order",
    "benchmark_path": "",  # every path/sha below is filled in by setUp, because
    "benchmark_sha256": "",  # the validator now rehashes all of them
    "ranked_path": "",
    "ranked_sha256": "",
    "sheets": {},
    "evidence_kinds": [
        "rank_sheet",
        "contact_sheet",
        "keyframe_jpg",
        "media_info",
        "map_keyframes",
    ],
    "override_authorities": {},
    "excluded_inputs": [],
}


def sha256_bytes(data: bytes) -> str:
    import hashlib

    return hashlib.sha256(data).hexdigest()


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


def run(*args: str, ocr_artifact: Path | None = None) -> subprocess.CompletedProcess:
    import os

    env = dict(os.environ)
    if ocr_artifact is not None:
        env["AIC_OCR_ARTIFACT"] = str(ocr_artifact)
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )


#: A naive OCR pass keyed on q-t1's two nonsense tokens hits n=10 and n=20, so
#: the window it implies is [10, 20]. q-t2's tokens appear nowhere, so it stays
#: on the no-hits path. Two lines is enough to make both branches reachable
#: without touching the real 34 MB artifact.
OCR_FIXTURE = [
    {"video_id": "L21_V023", "n": 10, "text": "zzzzqqqq wwwwvvvv"},
    {"video_id": "L21_V023", "n": 20, "text": "zzzzqqqq wwwwvvvv again"},
    {"video_id": "L21_V023", "n": 15, "text": "nothing relevant here"},
]


class GateLabelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(__file__).resolve().parent / "_tmp_gate_labels"
        self.tmp.mkdir(exist_ok=True)
        self.bench = self.tmp / "bench.jsonl"
        self.bench.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in BENCH) + "\n", encoding="utf-8"
        )
        # The ranked file the protocol pins. Contents are irrelevant to these
        # tests; that it is rehashed at check time is the point.
        self.ranked = self.tmp / "ranked.csv"
        self.ranked.write_text("query_id,rank,video_id,frame_id,answer_text\n", encoding="utf-8")
        self.ocr = self.tmp / "ocr_fixture.jsonl"
        self.ocr.write_text(
            "\n".join(json.dumps(r) for r in OCR_FIXTURE) + "\n", encoding="utf-8", newline="\n"
        )

        self.sheet = self.tmp / "sheet.jpg"
        self.sheet.write_bytes(b"not really a jpeg")
        self.sheets: dict[str, Path] = {}
        self.indexes: dict[str, Path] = {}
        for qid in ("q-t1", "q-t2"):
            self.add_sheet(qid)

        self.protocol = self.tmp / "protocol.json"
        self.write_protocol()

    def write_protocol(self, **overrides):
        """Seal the protocol over the fixture files, honouring any override."""
        protocol = json.loads(json.dumps(PROTOCOL))  # deep copy
        query_ids = overrides.get("query_ids", protocol["query_ids"])
        protocol["benchmark_path"] = self.rel(self.bench)
        protocol["benchmark_sha256"] = sha256_bytes(self.bench.read_bytes())
        protocol["ranked_path"] = self.rel(self.ranked)
        protocol["ranked_sha256"] = sha256_bytes(self.ranked.read_bytes())
        protocol["sheets"] = {
            qid: {
                "jpg": self.rel(self.sheets[qid]),
                "jpg_sha256": sha256_bytes(self.sheets[qid].read_bytes()),
                "index": self.rel(self.indexes[qid]),
                "index_sha256": sha256_bytes(self.indexes[qid].read_bytes()),
            }
            for qid in query_ids
        }
        protocol["excluded_inputs"] = [
            {
                "path": self.rel(self.ocr),
                "sha256": sha256_bytes(self.ocr.read_bytes()),
                "reason": "the OCR artifact may not ground the OCR gate",
            }
        ]
        protocol.update(overrides)
        self.protocol.write_text(json.dumps(protocol), encoding="utf-8", newline="\n")
        return protocol

    def add_sheet(self, qid: str) -> None:
        jpg = self.tmp / f"{qid}_rank.jpg"
        jpg.write_bytes(f"not really a jpeg for {qid}".encode())
        self.sheets[qid] = jpg
        index = self.tmp / f"{qid}_rank.json"
        index.write_text(json.dumps({"query_id": qid}), encoding="utf-8", newline="\n")
        self.indexes[qid] = index

    @staticmethod
    def rel(path: Path) -> str:
        return path.resolve().relative_to(REPO_ROOT).as_posix()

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
        """A citation of the exact sheet the protocol sealed for this query."""
        path = self.sheets[qid]
        return {
            "kind": "rank_sheet",
            "path": self.rel(path),
            "sha256": sha256_bytes(path.read_bytes()),
        }

    def authority_document(
        self,
        authority_id="q3_manual_non_ocr_fallback_r3",
        *,
        approved_by="gate-owner",
    ) -> dict:
        return {
            "schema_version": 1,
            "authority_id": authority_id,
            "decision": "ALLOW_MANUAL_NON_OCR_FALLBACK",
            "scope": {
                "query_ids": [REAL_Q3_ID],
                "allowed_bases": ["no_query_signal"],
                "forbidden_bases": [
                    "no_artifact",
                    "quoted",
                    "tokens",
                    "ocr_window_equal",
                    "ocr_window_subset",
                ],
            },
            "benchmark_sha256": sha256_bytes(self.bench.read_bytes()),
            "ranked_sha256": sha256_bytes(self.ranked.read_bytes()),
            "requirements": [
                "new named reviewer",
                "exact sealed q3 sheet cited",
                "official keyframes/map/full context reviewed",
                "no runs/ocr input",
                "no old silver/history/expected answer",
            ],
            "independence": {
                "approver_must_differ_from_adjudicator": True,
                "approval_precedes_protocol_seal": True,
            },
            "approved_by": approved_by,
            "approved_utc": "2026-08-24T03:00:00Z",
            "rationale": "Manual non-OCR fallback for a query with no usable token signal.",
        }

    def seal_authority(
        self,
        *,
        authority_id="q3_manual_non_ocr_fallback_r3",
        approved_by="gate-owner",
        protocol_overrides: dict | None = None,
    ) -> tuple[Path, dict]:
        authority = self.authority_document(authority_id, approved_by=approved_by)
        path = self.tmp / f"{authority_id}.json"
        path.write_text(json.dumps(authority), encoding="utf-8", newline="\n")
        overrides = dict(protocol_overrides or {})
        overrides["override_authorities"] = {
            authority_id: {"path": self.rel(path), "sha256": sha256_bytes(path.read_bytes())}
        }
        self.write_protocol(**overrides)
        return path, authority

    def use_real_q3_shape(self) -> dict:
        real_rows = [
            json.loads(line)
            for line in (REPO_ROOT / "data" / "eval" / "benchmark_r1.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
            if line.strip()
        ]
        real_q3 = next(row for row in real_rows if row["query_id"] == REAL_Q3_ID)
        self.bench.write_text(
            json.dumps(real_q3, ensure_ascii=False)
            + "\n"
            + json.dumps(BENCH[1], ensure_ascii=False)
            + "\n",
            encoding="utf-8",
            newline="\n",
        )
        self.add_sheet(REAL_Q3_ID)
        return real_q3

    @staticmethod
    def schema3_overrides() -> dict:
        return {
            "schema_version": 3,
            "packet_version": "r3",
            "sealed_utc": "2026-08-24T04:00:00Z",
            "query_ids": [REAL_Q3_ID, "q-t2"],
            "notes": ["Use only sealed non-OCR evidence."],
        }

    def reseal_authority_file(self, path: Path, authority_id="q3_manual_non_ocr_fallback_r3"):
        protocol = json.loads(self.protocol.read_text(encoding="utf-8"))
        protocol["override_authorities"][authority_id]["sha256"] = sha256_bytes(path.read_bytes())
        self.protocol.write_text(json.dumps(protocol), encoding="utf-8", newline="\n")

    def write_reusable_indexes(self, *, answer_text="", title="clean reviewer title") -> None:
        for qid in ("q-t1", "q-t2"):
            index = {
                "query_id": qid,
                "ranked_csv": self.rel(self.ranked),
                "sheet": self.rel(self.sheets[qid]),
                "tiles": 1,
                "missing_images": [],
                "rows": [
                    {
                        "rank": 1,
                        "video_id": "L21_V023",
                        "frame_id": 123,
                        "image": True,
                        "title": title,
                        "answer_text": answer_text,
                    }
                ],
            }
            self.indexes[qid].write_text(json.dumps(index), encoding="utf-8", newline="\n")
        self.write_protocol()

    def check(self, path: Path) -> subprocess.CompletedProcess:
        return run(
            "check",
            "--adjudication",
            str(path),
            "--protocol",
            str(self.protocol),
            ocr_artifact=self.ocr,
        )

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
        self.assertIn("benchmark: bytes changed since the protocol was sealed", proc.stdout)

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
        self.assertIn("no cited sheet matches the sealed path+sha256", proc.stdout)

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

    def test_a_free_form_override_reason_cannot_authorise_itself(self):
        """A typed sentence is not authority to bypass the circularity check.

        This is the shape the re-audit rejected: the one control between an
        OCR-derived window and a green gate could be cleared by writing prose
        into the same row it excused.
        """
        row = self.good_row()
        row["circularity_override"] = {"reason": "re-grounded from the contact sheet"}
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("needs an `authority`", proc.stdout)

    def test_an_override_citing_an_unsealed_authority_is_red(self):
        row = self.good_row()
        row["circularity_override"] = {"reason": "approved offline", "authority": "made-up"}
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("which the protocol did not seal", proc.stdout)

    def test_an_override_backed_by_a_sealed_authority_is_accepted_and_loud(self):
        """A scoped authority opens only the no-query-signal manual path."""
        self.use_real_q3_shape()
        self.seal_authority(
            authority_id="LB-OVERRIDE-1",
            protocol_overrides={"query_ids": [REAL_Q3_ID, "q-t2"]},
        )
        row = self.good_row(REAL_Q3_ID, 3)
        row["evidence"] = [self.sheet_evidence(REAL_Q3_ID)]
        row["circularity_override"] = {
            "reason": "re-grounded from the contact sheet",
            "authority": "LB-OVERRIDE-1",
        }
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_OK, proc.stdout)
        self.assertIn("re-grounded from the contact sheet", proc.stdout)

    def test_an_override_without_a_reason_is_red(self):
        row = self.good_row()
        row["circularity_override"] = {"reason": "   "}
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("no reason is not an override", proc.stdout)

    def test_a_non_object_override_is_red_not_a_crash(self):
        row = self.good_row()
        row["circularity_override"] = ["not", "an", "object"]
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("circularity_override must be an object", proc.stdout)

    def test_authority_approver_cannot_be_the_adjudicator(self):
        self.use_real_q3_shape()
        self.seal_authority(
            approved_by="tester",
            protocol_overrides={"query_ids": [REAL_Q3_ID, "q-t2"]},
        )
        row = self.good_row(REAL_Q3_ID, 3)
        row["evidence"] = [self.sheet_evidence(REAL_Q3_ID)]
        row["circularity_override"] = {
            "reason": "manual non-OCR review",
            "authority": "q3_manual_non_ocr_fallback_r3",
        }
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("approver and adjudicator must be different", proc.stdout)

    def test_q3_authority_cannot_be_used_by_another_query(self):
        self.use_real_q3_shape()
        # Make q-t2 no-query-signal before authority/protocol hashes are sealed,
        # so scope -- not a token hit or tamper -- is the reason it fails.
        bench_rows = [json.loads(line) for line in self.bench.read_text().splitlines()]
        bench_rows[1]["query_vi"] = "một ai đó"
        self.bench.write_text("\n".join(json.dumps(r) for r in bench_rows) + "\n")
        self.seal_authority(protocol_overrides={"query_ids": [REAL_Q3_ID, "q-t2"]})
        row = self.good_row("q-t2", 2)
        row["circularity_override"] = {
            "reason": "wrong query",
            "authority": "q3_manual_non_ocr_fallback_r3",
        }
        q3 = self.good_row(REAL_Q3_ID, 3)
        q3["evidence"] = [self.sheet_evidence(REAL_Q3_ID)]
        q3["circularity_override"] = {
            "reason": "correct q3 scope",
            "authority": "q3_manual_non_ocr_fallback_r3",
        }
        proc = self.check(self.adj([q3, row]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("is not scoped to query q-t2", proc.stdout)

    def test_scoped_authority_cannot_authorise_a_token_or_ocr_window_basis(self):
        self.use_real_q3_shape()
        bench_rows = [json.loads(line) for line in self.bench.read_text().splitlines()]
        bench_rows[0]["query_vi"] = "biển hiệu zzzzqqqq wwwwvvvv trong khung hình"
        self.bench.write_text("\n".join(json.dumps(r) for r in bench_rows) + "\n")
        self.seal_authority(protocol_overrides={"query_ids": [REAL_Q3_ID, "q-t2"]})
        row = self.good_row(REAL_Q3_ID, 3)
        row["evidence"] = [self.sheet_evidence(REAL_Q3_ID)]
        row["window_kf"] = [10, 20]
        row["circularity_override"] = {
            "reason": "must not cover an OCR hit",
            "authority": "q3_manual_non_ocr_fallback_r3",
        }
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("does not allow circularity basis 'tokens'", proc.stdout)

    def test_real_q3_has_a_presealed_manual_path_to_green(self):
        real_q3 = self.use_real_q3_shape()
        from scripts.aic_ocr_gate_labels import _content_tokens

        self.assertEqual(_content_tokens(real_q3["query_vi"]), ["loai"])
        self.seal_authority(
            protocol_overrides=self.schema3_overrides(),
        )
        row = self.good_row(REAL_Q3_ID, 3)
        row["evidence"] = [self.sheet_evidence(REAL_Q3_ID)]
        row["circularity_override"] = {
            "reason": "independently grounded from sealed non-OCR evidence",
            "authority": "q3_manual_non_ocr_fallback_r3",
        }
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_OK, proc.stdout)
        self.assertIn("GATE GREEN", proc.stdout)
        self.assertIn("circularity_override recorded", proc.stdout)

    def test_real_q3_without_authority_remains_red(self):
        self.use_real_q3_shape()
        self.write_protocol(query_ids=[REAL_Q3_ID, "q-t2"])
        row = self.good_row(REAL_Q3_ID, 3)
        row["evidence"] = [self.sheet_evidence(REAL_Q3_ID)]
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("circularity check could not run", proc.stdout)

    def test_schema3_without_q3_authority_is_blocked_before_review(self):
        self.use_real_q3_shape()
        self.write_protocol(**self.schema3_overrides())
        proc = self.check(self.adj([]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("requires a pre-sealed q3", proc.stdout)

    def test_schema3_without_r3_packet_version_is_blocked(self):
        self.use_real_q3_shape()
        overrides = self.schema3_overrides()
        overrides.pop("packet_version")
        self.seal_authority(protocol_overrides=overrides)
        proc = self.check(self.adj([]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("packet_version must be 'r3'", proc.stdout)

    def test_reviewer_protocol_with_operator_history_is_blocked(self):
        self.use_real_q3_shape()
        overrides = self.schema3_overrides()
        overrides["notes"] = ["Old silver_r1 result mentioned ZSL."]
        self.seal_authority(protocol_overrides=overrides)
        proc = self.check(self.adj([]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("contains operator history", proc.stdout)

    def test_q3_authority_with_answer_leakage_is_blocked(self):
        self.use_real_q3_shape()
        authority_path, authority = self.seal_authority(protocol_overrides=self.schema3_overrides())
        authority["private_hint"] = {"expected_video": "must never be reviewer-visible"}
        authority_path.write_text(json.dumps(authority), encoding="utf-8", newline="\n")
        self.reseal_authority_file(authority_path)
        proc = self.check(self.adj([]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("answer/label keys", proc.stdout)

    def test_q3_authority_for_a_different_query_is_blocked(self):
        self.use_real_q3_shape()
        authority_path, authority = self.seal_authority(protocol_overrides=self.schema3_overrides())
        authority["scope"]["query_ids"] = ["q-t2"]
        authority_path.write_text(json.dumps(authority), encoding="utf-8", newline="\n")
        self.reseal_authority_file(authority_path)
        proc = self.check(self.adj([]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("scope.query_ids must be exactly", proc.stdout)

    def test_malformed_q3_authority_scope_is_blocked_not_a_crash(self):
        self.use_real_q3_shape()
        authority_path, authority = self.seal_authority(protocol_overrides=self.schema3_overrides())
        authority["scope"] = ["not", "an", "object"]
        authority_path.write_text(json.dumps(authority), encoding="utf-8", newline="\n")
        self.reseal_authority_file(authority_path)
        proc = self.check(self.adj([]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("scope must be an object", proc.stdout)

    def test_q3_approval_after_protocol_seal_is_blocked(self):
        self.use_real_q3_shape()
        overrides = self.schema3_overrides()
        overrides["sealed_utc"] = "2026-08-24T02:00:00Z"
        self.seal_authority(protocol_overrides=overrides)
        proc = self.check(self.adj([]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("approved_utc must not be later", proc.stdout)

    def test_changed_q3_authority_is_blocked_proactively(self):
        self.use_real_q3_shape()
        authority_path, _ = self.seal_authority(protocol_overrides=self.schema3_overrides())
        authority_path.write_text("{}\n", encoding="utf-8", newline="\n")
        proc = self.check(self.adj([]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("changed since sealing", proc.stdout)

    def test_missing_q3_authority_is_blocked_proactively(self):
        self.use_real_q3_shape()
        authority_path, _ = self.seal_authority(protocol_overrides=self.schema3_overrides())
        authority_path.unlink()
        proc = self.check(self.adj([]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("is missing", proc.stdout)

    def test_hash_valid_clean_sheets_can_be_copied_into_an_r3_path(self):
        from scripts.aic_ocr_gate_labels import _reuse_sealed_sheets

        self.write_reusable_indexes()
        out_dir = self.tmp / "r3_packet"
        sheets, problems = _reuse_sealed_sheets(
            self.rel(self.protocol),
            out_dir=out_dir,
            query_ids=["q-t1", "q-t2"],
            top=1,
            benchmark_sha256=sha256_bytes(self.bench.read_bytes()),
            ranked_path=self.ranked,
            ranked_sha256=sha256_bytes(self.ranked.read_bytes()),
            corpus_authority="test-corpus",
            ranked_authority="production_order",
        )
        self.assertEqual(problems, [])
        self.assertEqual(set(sheets), {"q-t1", "q-t2"})
        for qid in sheets:
            copied_jpg = REPO_ROOT / sheets[qid]["jpg"]
            copied_index = REPO_ROOT / sheets[qid]["index"]
            self.assertEqual(copied_jpg.read_bytes(), self.sheets[qid].read_bytes())
            self.assertEqual(json.loads(copied_index.read_text())["sheet"], self.rel(copied_jpg))

    def test_reused_sheet_index_with_an_answer_is_blocked_before_copy(self):
        from scripts.aic_ocr_gate_labels import _reuse_sealed_sheets

        self.write_reusable_indexes(answer_text="leaked answer")
        _, problems = _reuse_sealed_sheets(
            self.rel(self.protocol),
            out_dir=self.tmp / "r3_answer_leak",
            query_ids=["q-t1", "q-t2"],
            top=1,
            benchmark_sha256=sha256_bytes(self.bench.read_bytes()),
            ranked_path=self.ranked,
            ranked_sha256=sha256_bytes(self.ranked.read_bytes()),
            corpus_authority="test-corpus",
            ranked_authority="production_order",
        )
        self.assertTrue(any("leaks non-empty answer_text" in problem for problem in problems))
        self.assertFalse((self.tmp / "r3_answer_leak" / "sheets").exists())

    def test_reused_sheet_index_with_operator_history_is_blocked_before_copy(self):
        from scripts.aic_ocr_gate_labels import _reuse_sealed_sheets

        self.write_reusable_indexes(title="old ZSL history")
        _, problems = _reuse_sealed_sheets(
            self.rel(self.protocol),
            out_dir=self.tmp / "r3_history_leak",
            query_ids=["q-t1", "q-t2"],
            top=1,
            benchmark_sha256=sha256_bytes(self.bench.read_bytes()),
            ranked_path=self.ranked,
            ranked_sha256=sha256_bytes(self.ranked.read_bytes()),
            corpus_authority="test-corpus",
            ranked_authority="production_order",
        )
        self.assertTrue(any("contains operator history" in problem for problem in problems))
        self.assertFalse((self.tmp / "r3_history_leak" / "sheets").exists())

    # -- sealed inputs are rehashed, not trusted ----------------------------- #
    def test_a_missing_ranked_file_blocks(self):
        """The seal pins the ranking the sheets were rendered from."""
        self.ranked.unlink()
        proc = self.check(self.adj([self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("ranked: sealed path", proc.stdout)

    def test_a_changed_ranked_file_blocks(self):
        self.ranked.write_text("query_id,rank,video_id,frame_id,answer_text\nx,1,y,2,\n")
        proc = self.check(self.adj([self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("ranked: bytes changed", proc.stdout)

    def test_a_changed_sheet_blocks(self):
        """The reviewer must be looking at the bytes that were sealed."""
        self.sheets["q-t1"].write_bytes(b"a different image entirely")
        proc = self.check(self.adj([self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("sealed jpg", proc.stdout)

    def test_a_missing_sheet_index_blocks(self):
        self.indexes["q-t2"].unlink()
        proc = self.check(self.adj([self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("sealed index", proc.stdout)

    def test_an_extra_sheet_outside_query_ids_blocks(self):
        protocol = json.loads(self.protocol.read_text(encoding="utf-8"))
        protocol["sheets"]["not-a-sealed-query"] = protocol["sheets"]["q-t1"]
        self.protocol.write_text(json.dumps(protocol), encoding="utf-8", newline="\n")
        proc = self.check(self.adj([self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("sheet set does not equal query_ids", proc.stdout)

    def test_a_missing_excluded_artifact_blocks(self):
        """Independence is claimed against specific bytes; they must exist."""
        self.ocr.unlink()
        proc = self.check(self.adj([self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("excluded input", proc.stdout)

    def test_a_changed_excluded_artifact_blocks(self):
        self.ocr.write_text('{"video_id": "L21_V023", "n": 1, "text": "tampered"}\n')
        proc = self.check(self.adj([self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("excluded input", proc.stdout)

    def test_an_excluded_artifact_sealed_as_null_blocks(self):
        """v1 sealed sha256=null, which made the claim unfalsifiable."""
        self.write_protocol(
            excluded_inputs=[{"path": self.rel(self.ocr), "sha256": None, "reason": "x"}]
        )
        proc = self.check(self.adj([self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("cannot be identified", proc.stdout)

    # -- evidence paths cannot leave the sealed tree ------------------------- #
    def test_an_absolute_evidence_path_blocks(self):
        row = self.good_row()
        row["evidence"] = [
            {
                "kind": "rank_sheet",
                "path": str(self.sheets["q-t1"].resolve()),
                "sha256": sha256_bytes(self.sheets["q-t1"].read_bytes()),
            }
        ]
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("is not a safe", proc.stdout)

    def test_a_traversing_evidence_path_blocks(self):
        row = self.good_row()
        row["evidence"] = [
            {
                "kind": "rank_sheet",
                "path": "tests/../tests/_tmp_gate_labels/../../etc/passwd",
                "sha256": "0" * 64,
            }
        ]
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_BLOCKED, proc.stdout)
        self.assertIn("is not a safe", proc.stdout)

    # -- circularity: the window cases --------------------------------------- #
    def test_a_window_equal_to_the_naive_ocr_window_is_red(self):
        row = self.good_row()
        row["window_kf"] = [10, 20]
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("equals what a naive OCR grounding gives", proc.stdout)

    def test_a_window_inside_the_naive_ocr_window_is_red(self):
        """Narrowing the OCR-suggested span does not make it independent."""
        row = self.good_row()
        row["window_kf"] = [12, 18]
        proc = self.check(self.adj([row, self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("sits inside", proc.stdout)

    def test_a_window_outside_the_naive_ocr_window_passes(self):
        proc = self.check(self.adj([self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_OK, proc.stdout)
        self.assertIn("differs from the naive OCR window", proc.stdout)

    def test_a_query_with_too_few_content_tokens_is_red(self):
        """q3's shape: one token against a threshold of two.

        The detector cannot hit, so it used to fall through to the non-fatal
        no-hits note -- a check that could never run, reported as one that
        found nothing.
        """
        bench = json.loads(json.dumps(BENCH))
        bench[0]["query_vi"] = "một con cá và ai đó"  # one surviving content token
        self.bench.write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in bench) + "\n", encoding="utf-8"
        )
        self.write_protocol()
        proc = self.check(self.adj([self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_GATE_RED, proc.stdout)
        self.assertIn("circularity check could not run", proc.stdout)

    def test_a_fully_adjudicated_file_is_green(self):
        proc = self.check(self.adj([self.good_row(), self.good_row("q-t2", 2)]))
        self.assertEqual(proc.returncode, EXIT_OK, proc.stdout)
        self.assertIn("GATE GREEN", proc.stdout)


if __name__ == "__main__":
    unittest.main()
