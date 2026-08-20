"""Coverage and official-manifest gates on the CLI packing path (R04, R5-01).

``scripts/aic_pack_submission.py`` is the only path that has ever produced a
full 100-query pack. Two things it used to do silently:

- print a WARNING and ``return 0`` when manifest queries had no answers
  (R04) — everything above it (shell scripts, the runbook's "exit code 0
  means the pack is good" step, a tired operator) read that as success, and
  under ``Force_Last`` uploading the short pack overwrites a complete
  submission with an incomplete one;
- accept *any* ``--manifest`` with no concept of "official" at all (R5-01) —
  ``/api/aic/export`` refuses a pack judged against anything but the
  configured official manifest, but this script, which the runbook's own "UI
  is down" section sends an operator to, did not.

Most tests here declare their manifest official via ``_declare_official`` so
the coverage assertions below aren't incidentally exercising the R5-01 gate
instead; the R5-01 gate itself has its own tests at the bottom of this file.
"""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.aic_pack_submission import main  # noqa: E402


def _write_manifest(path: Path, query_ids: list[str], qtype: str = "kis") -> None:
    path.write_text(
        "\n".join(json.dumps({"query_id": q, "type": qtype}) for q in query_ids) + "\n",
        encoding="utf-8",
    )


#: The two frames ``_write_ranked_csv`` emits. They must be real keyframes in
#: ``_build_fixture_corpus`` — since R7-01 the packer's provenance gate is an
#: AND term of ``upload_ready``, so a fixture full of invented frame ids would
#: make every coverage test here fail for an unrelated reason.
_FIXTURE_FRAMES = (10, 20)


def _write_ranked_csv(path: Path, query_ids: list[str], answer_text: str = "") -> None:
    lines = ["query_id,rank,video_id,frame_id,answer_text"]
    for query_id in query_ids:
        for rank in (1, 2):
            lines.append(f"{query_id},{rank},L01_V001,{rank * 10},{answer_text}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _build_fixture_corpus(corpus_dir: Path) -> None:
    """A corpus that really contains L01_V001's frames 10 and 20.

    The provenance gate (R7-01) is satisfied here rather than switched off: a
    test that packs with the safety gate disabled proves nothing about the path
    an operator actually runs.
    """
    import numpy as np

    from backend.aic.corpus import Corpus, CorpusRow, save_corpus

    rows = [
        CorpusRow(row=i, video_id="L01_V001", n=i + 1, frame_idx=f, pts_time=f / 25.0, shot_id=i)
        for i, f in enumerate(_FIXTURE_FRAMES)
    ]
    save_corpus(
        Corpus(features=np.zeros((len(rows), 512), dtype=np.float32), rows=rows), corpus_dir
    )


class PackCoverageTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.manifest = self.tmp / "manifest.jsonl"
        self.ranked = self.tmp / "fused.csv"
        self.out_dir = self.tmp / "pack"
        self.corpus_dir = self.tmp / "corpus"
        _build_fixture_corpus(self.corpus_dir)
        # Isolate AIC_OFFICIAL_MANIFEST / AIC_EXPECTED_QUERIES per test rather
        # than leaking whatever a previous test (or the real shell) set.
        self._env_patch = mock.patch.dict(os.environ, {}, clear=False)
        self._env_patch.start()
        self.addCleanup(self._env_patch.stop)
        os.environ.pop("AIC_OFFICIAL_MANIFEST", None)
        os.environ.pop("AIC_EXPECTED_QUERIES", None)
        os.environ.pop("AIC_OFFICIAL_MANIFEST_SHA256", None)

    def _declare_official(self, count: int) -> None:
        """Tell the packer *this* file, at this length, is the manifest.

        Mirrors ``_make_official`` in ``tests/test_aic_service_api.py``: since
        R5-01 no manifest is official merely by being passed via ``--manifest``.
        """
        os.environ["AIC_OFFICIAL_MANIFEST"] = str(self.manifest)
        os.environ["AIC_EXPECTED_QUERIES"] = str(count)

    def _run(self, *extra: str) -> int:
        argv = [
            "aic_pack_submission.py",
            str(self.ranked),
            "--manifest",
            str(self.manifest),
            "--out-dir",
            str(self.out_dir),
            "--corpus-dir",
            str(self.corpus_dir),
            *extra,
        ]
        original, sys.argv = sys.argv, argv
        try:
            return main()
        finally:
            sys.argv = original

    def test_complete_pack_exits_zero(self) -> None:
        _write_manifest(self.manifest, ["q101", "q102"])
        _write_ranked_csv(self.ranked, ["q101", "q102"])
        self._declare_official(2)

        self.assertEqual(self._run("--zip", str(self.out_dir / "submission.zip")), 0)
        self.assertEqual(
            sorted(p.name for p in (self.out_dir / "submission").iterdir()),
            ["query-101-kis.csv", "query-102-kis.csv"],
        )
        verdict = json.loads((self.out_dir / "pack_verdict.json").read_text(encoding="utf-8"))
        self.assertTrue(verdict["upload_ready"])
        self.assertTrue(verdict["manifest_is_official"])

    def test_incomplete_pack_fails_and_writes_nothing(self) -> None:
        _write_manifest(self.manifest, [f"q{i}" for i in range(101, 111)])
        _write_ranked_csv(self.ranked, ["q101", "q102"])
        self._declare_official(10)

        self.assertEqual(self._run(), 2)
        self.assertFalse(self.out_dir.exists())

    def test_allow_partial_is_the_explicit_way_to_pack_a_subset(self) -> None:
        _write_manifest(self.manifest, [f"q{i}" for i in range(101, 111)])
        _write_ranked_csv(self.ranked, ["q101", "q102"])
        self._declare_official(10)

        self.assertEqual(self._run("--allow-partial"), 0)
        self.assertEqual(len(list((self.out_dir / "submission").iterdir())), 2)
        # R5-01: --allow-partial only bypasses the "unanswered" refusal above;
        # it does not make a short pack against the official manifest
        # upload-ready. coverage_ok requires nothing missing.
        verdict = json.loads((self.out_dir / "pack_verdict.json").read_text(encoding="utf-8"))
        self.assertFalse(verdict["coverage_ok"])
        self.assertFalse(verdict["upload_ready"])

    def test_a_submitted_query_absent_from_the_manifest_still_fails(self) -> None:
        _write_manifest(self.manifest, ["q101"])
        _write_ranked_csv(self.ranked, ["q101", "q999"])
        self._declare_official(1)

        self.assertEqual(self._run(), 2)
        self.assertFalse(self.out_dir.exists())

    def test_dry_run_writes_nothing_but_still_enforces_coverage(self) -> None:
        _write_manifest(self.manifest, ["q101", "q102"])
        _write_ranked_csv(self.ranked, ["q101"])
        self._declare_official(2)

        self.assertEqual(self._run("--dry-run"), 2)
        self.assertFalse(self.out_dir.exists())

    def test_empty_qa_answers_are_refused(self) -> None:
        _write_manifest(self.manifest, ["q140"], qtype="qa")
        _write_ranked_csv(self.ranked, ["q140"], answer_text="")
        self._declare_official(1)

        # A refusal, not a traceback: the operator needs the reason on one line.
        self.assertEqual(self._run(), 2)
        self.assertFalse((self.out_dir / "submission").exists())

    def test_a_query_id_with_no_official_number_is_refused(self) -> None:
        _write_manifest(self.manifest, ["alpha"])
        _write_ranked_csv(self.ranked, ["alpha"])
        self._declare_official(1)

        self.assertEqual(self._run(), 2)
        self.assertFalse(self.out_dir.exists())

    def test_filled_qa_answers_pack_normally(self) -> None:
        _write_manifest(self.manifest, ["q140"], qtype="qa")
        _write_ranked_csv(self.ranked, ["q140"], answer_text="mau xanh")
        self._declare_official(1)

        self.assertEqual(self._run(), 0)
        text = (self.out_dir / "submission" / "query-140-qa.csv").read_text(encoding="utf-8")
        self.assertIn("mau xanh", text)


class PackOfficialManifestGateTests(unittest.TestCase):
    """R5-01: the CLI packer refuses a non-official manifest exactly like
    ``/api/aic/export`` does, unless told ``--debug-pack``.
    """

    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.manifest = self.tmp / "manifest.jsonl"
        self.ranked = self.tmp / "fused.csv"
        self.out_dir = self.tmp / "pack"
        self.corpus_dir = self.tmp / "corpus"
        _build_fixture_corpus(self.corpus_dir)
        self._env_patch = mock.patch.dict(os.environ, {}, clear=False)
        self._env_patch.start()
        self.addCleanup(self._env_patch.stop)
        os.environ.pop("AIC_OFFICIAL_MANIFEST", None)
        os.environ.pop("AIC_EXPECTED_QUERIES", None)
        os.environ.pop("AIC_OFFICIAL_MANIFEST_SHA256", None)
        # A different file is "the official one" for these tests, so
        # self.manifest itself is never official by construction.
        self.official_manifest = self.tmp / "official.jsonl"
        _write_manifest(self.official_manifest, ["q1"])
        os.environ["AIC_OFFICIAL_MANIFEST"] = str(self.official_manifest)
        os.environ["AIC_EXPECTED_QUERIES"] = "1"

    def _run(self, *extra: str) -> int:
        argv = [
            "aic_pack_submission.py",
            str(self.ranked),
            "--manifest",
            str(self.manifest),
            "--out-dir",
            str(self.out_dir),
            "--corpus-dir",
            str(self.corpus_dir),
            *extra,
        ]
        original, sys.argv = sys.argv, argv
        try:
            return main()
        finally:
            sys.argv = original

    def test_a_non_official_manifest_is_refused_and_writes_nothing(self) -> None:
        _write_manifest(self.manifest, ["q101"])
        _write_ranked_csv(self.ranked, ["q101"])

        self.assertEqual(self._run(), 2)
        self.assertFalse(self.out_dir.exists())

    def test_debug_pack_writes_but_is_never_upload_ready(self) -> None:
        _write_manifest(self.manifest, ["q101"])
        _write_ranked_csv(self.ranked, ["q101"])
        zip_path = self.out_dir / "submission.zip"

        self.assertEqual(self._run("--debug-pack", "--zip", str(zip_path)), 0)

        # R6-03: this used to assert `zip_path.exists()` — i.e. that a pack which
        # can never be upload-ready still sat on disk under the name a hurried
        # operator uploads. The sentinel was asserted; the filename was not, and
        # the filename is what a person actually reads. Now the zip is renamed,
        # so the submission name is gone and the refusing one is there instead.
        self.assertFalse(zip_path.exists(), "a debug pack kept the submission name")
        renamed = self.out_dir / "submission_DEBUG_DO_NOT_UPLOAD.zip"
        self.assertTrue(renamed.exists())

        verdict = json.loads((self.out_dir / "pack_verdict.json").read_text(encoding="utf-8"))
        self.assertFalse(verdict["upload_ready"])
        self.assertFalse(verdict["manifest_is_official"])
        self.assertTrue(verdict["debug_pack"])
        self.assertEqual(verdict["zip_path"], str(renamed), "verdict points at the pre-rename path")
        self.assertTrue((self.out_dir / "DO_NOT_UPLOAD.txt").exists())

    def test_an_incomplete_pack_loses_the_submission_name_too(self) -> None:
        """R6-02/R6-03: the failure that is *not* --debug-pack.

        ``--allow-partial`` is the documented way to pack a deliberate subset,
        and it exits 0. But a subset is still not upload-ready, and before this
        it produced a file called ``submission.zip`` with no sentinel anywhere —
        the single most uploadable-looking wrong artifact the pipeline can make.
        """
        _write_manifest(self.manifest, ["q101", "q102", "q103"])
        _write_ranked_csv(self.ranked, ["q101"])
        # This class deliberately keeps self.manifest non-official; here the
        # manifest must be the *right* one so the only failing gate is coverage.
        os.environ["AIC_OFFICIAL_MANIFEST"] = str(self.manifest)
        os.environ["AIC_EXPECTED_QUERIES"] = "3"
        zip_path = self.out_dir / "submission.zip"

        self.assertEqual(self._run("--allow-partial", "--zip", str(zip_path)), 0)

        self.assertFalse(zip_path.exists(), "an incomplete pack kept the submission name")
        self.assertTrue((self.out_dir / "submission_NOT_READY_DO_NOT_UPLOAD.zip").exists())

        verdict = json.loads((self.out_dir / "pack_verdict.json").read_text(encoding="utf-8"))
        self.assertFalse(verdict["upload_ready"])
        self.assertTrue(verdict["manifest_is_official"], "the manifest itself was fine")
        self.assertFalse(verdict["debug_pack"], "no debug flag was passed")
        self.assertEqual(verdict["missing_queries"], ["q102", "q103"])

        sentinel = self.out_dir / "DO_NOT_UPLOAD.txt"
        self.assertTrue(sentinel.exists())
        self.assertIn("q102", sentinel.read_text(encoding="utf-8"))

    def test_a_pack_without_zip_still_gets_a_sentinel(self) -> None:
        """R6-04: the sentinel used to require ``--zip`` as well as --debug-pack.

        Without --zip the pack is a directory of CSVs, which is just as
        uploadable (zip it yourself) and had nothing on disk saying not to.
        """
        _write_manifest(self.manifest, ["q101"])
        _write_ranked_csv(self.ranked, ["q101"])

        self.assertEqual(self._run("--debug-pack"), 0)

        self.assertTrue((self.out_dir / "DO_NOT_UPLOAD.txt").exists())

    def test_the_real_official_manifest_reaches_upload_ready(self) -> None:
        _write_ranked_csv(self.ranked, ["q1"])
        zip_path = self.out_dir / "submission.zip"

        self.assertEqual(
            self._run("--manifest", str(self.official_manifest), "--zip", str(zip_path)), 0
        )
        verdict = json.loads((self.out_dir / "pack_verdict.json").read_text(encoding="utf-8"))
        self.assertTrue(verdict["upload_ready"])
        self.assertTrue(verdict["manifest_is_official"])
        # The positive case: an upload-ready pack *keeps* the submission name.
        self.assertTrue(zip_path.exists(), "a valid pack lost its name")
        self.assertFalse((self.out_dir / "submission_NOT_READY_DO_NOT_UPLOAD.zip").exists())
        self.assertFalse((self.out_dir / "DO_NOT_UPLOAD.txt").exists())


def _write_btc_query_files(dir_path: Path, stems: list[str]) -> None:
    """One ``<stem>.txt`` per id, mirroring what BTC's 2026 round actually ships."""
    dir_path.mkdir(parents=True, exist_ok=True)
    for stem in stems:
        (dir_path / f"{stem}.txt").write_text("noi dung khong quan trong o day\n", encoding="utf-8")


class PackQueryFilesTests(unittest.TestCase):
    """``--query-files``: BTC's own filenames as the naming authority (R-p1-01).

    2026's round-1 rehearsal shipped ids like ``query-p1-5-kis`` — a phase
    prefix, numbers that skip (2, then 4, no 3). ``query_number()`` requires
    an optional short letter prefix then *only* digits
    (``^[A-Za-z]{0,4}([0-9]{1,4})$``), so it cannot parse that id at all, and
    neither can ``official_filename()`` which is built on it — see
    ``test_a_2026_style_id_cannot_be_packed_without_query_files`` below for the
    failure that motivates this whole flag.
    """

    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.manifest = self.tmp / "manifest.jsonl"
        self.ranked = self.tmp / "fused.csv"
        self.out_dir = self.tmp / "pack"
        self.corpus_dir = self.tmp / "corpus"
        self.query_files = self.tmp / "btc_pkg"
        _build_fixture_corpus(self.corpus_dir)
        self._env_patch = mock.patch.dict(os.environ, {}, clear=False)
        self._env_patch.start()
        self.addCleanup(self._env_patch.stop)
        os.environ.pop("AIC_OFFICIAL_MANIFEST", None)
        os.environ.pop("AIC_EXPECTED_QUERIES", None)
        os.environ.pop("AIC_OFFICIAL_MANIFEST_SHA256", None)

    def _declare_official(self, count: int) -> None:
        os.environ["AIC_OFFICIAL_MANIFEST"] = str(self.manifest)
        os.environ["AIC_EXPECTED_QUERIES"] = str(count)

    def _run(self, *extra: str) -> int:
        argv = [
            "aic_pack_submission.py",
            str(self.ranked),
            "--manifest",
            str(self.manifest),
            "--out-dir",
            str(self.out_dir),
            "--corpus-dir",
            str(self.corpus_dir),
            *extra,
        ]
        original, sys.argv = sys.argv, argv
        try:
            return main()
        finally:
            sys.argv = original

    def test_a_2026_style_id_cannot_be_packed_without_query_files(self) -> None:
        """The failure --query-files exists to fix, pinned as its own test."""
        _write_manifest(self.manifest, ["query-p1-5-kis"])
        _write_ranked_csv(self.ranked, ["query-p1-5-kis"])
        self._declare_official(1)

        self.assertEqual(self._run(), 2)
        self.assertFalse(self.out_dir.exists(), "a pack that can't even name its files wrote some")

    def test_query_files_names_the_csv_after_the_btc_stem(self) -> None:
        _write_manifest(self.manifest, ["query-p1-5-kis"])
        _write_ranked_csv(self.ranked, ["query-p1-5-kis"])
        _write_btc_query_files(self.query_files, ["query-p1-5-kis"])
        self._declare_official(1)
        zip_path = self.out_dir / "submission.zip"

        rc = self._run("--query-files", str(self.query_files), "--zip", str(zip_path))

        self.assertEqual(rc, 0)
        self.assertEqual(
            sorted(p.name for p in (self.out_dir / "submission").iterdir()),
            ["query-p1-5-kis.csv"],
        )
        verdict = json.loads((self.out_dir / "pack_verdict.json").read_text(encoding="utf-8"))
        self.assertTrue(verdict["upload_ready"], verdict)

    def test_query_files_disagreeing_with_the_manifest_is_refused_first(self) -> None:
        """Wrong-round manifest and wrong-round query files must not silently pack."""
        _write_manifest(self.manifest, ["query-p1-5-kis"])
        _write_ranked_csv(self.ranked, ["query-p1-5-kis"])
        # A different round's query files -- disjoint stem from the manifest.
        _write_btc_query_files(self.query_files, ["query-p1-6-kis"])
        self._declare_official(1)

        rc = self._run("--query-files", str(self.query_files))

        self.assertEqual(rc, 2)
        self.assertFalse(self.out_dir.exists(), "a name mismatch still wrote a pack")

    def test_dry_run_with_query_files_does_not_crash_on_an_unparseable_id(self) -> None:
        _write_manifest(self.manifest, ["query-p1-5-kis"])
        _write_ranked_csv(self.ranked, ["query-p1-5-kis"])
        _write_btc_query_files(self.query_files, ["query-p1-5-kis"])
        self._declare_official(1)

        # Without --query-files this same manifest fails via the ValueError
        # path proven above; --dry-run must not hit that path a second way
        # (the dry-run branch used to call official_filename() unconditionally).
        rc = self._run("--query-files", str(self.query_files), "--dry-run")

        self.assertEqual(rc, 0)
        self.assertFalse(self.out_dir.exists(), "--dry-run must still write nothing")


class PackExpectRankedShaTests(unittest.TestCase):
    """U14 / U10: the packer refuses the wrong input, and records the ruler.

    Round 1 shipped with a substitute for this gate: an operator comparing
    ``freeze.json``'s ``reviewed_final_sha256`` with ``pack_verdict.json``'s
    ``ranked_sha256`` by eye, *after* the pack already existed. Both halves of
    that are wrong — it is checked by a human, and it is checked too late.
    """

    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.manifest = self.tmp / "manifest.jsonl"
        self.ranked = self.tmp / "fused.csv"
        self.out_dir = self.tmp / "pack"
        self.corpus_dir = self.tmp / "corpus"
        _build_fixture_corpus(self.corpus_dir)
        self._env_patch = mock.patch.dict(os.environ, {}, clear=False)
        self._env_patch.start()
        self.addCleanup(self._env_patch.stop)
        _write_manifest(self.manifest, ["q101", "q102"])
        _write_ranked_csv(self.ranked, ["q101", "q102"])
        os.environ["AIC_OFFICIAL_MANIFEST"] = str(self.manifest)
        os.environ["AIC_EXPECTED_QUERIES"] = "2"
        os.environ.pop("AIC_OFFICIAL_MANIFEST_SHA256", None)

    def _run(self, *extra: str) -> int:
        argv = [
            "aic_pack_submission.py",
            str(self.ranked),
            "--manifest",
            str(self.manifest),
            "--out-dir",
            str(self.out_dir),
            "--corpus-dir",
            str(self.corpus_dir),
            "--zip",
            str(self.out_dir / "submission.zip"),
            *extra,
        ]
        original, sys.argv = sys.argv, argv
        try:
            return main()
        finally:
            sys.argv = original

    def _ranked_sha(self) -> str:
        from backend.aic.official import sha256_file

        return sha256_file(self.ranked)

    def test_matching_hash_packs_normally(self) -> None:
        self.assertEqual(self._run("--expect-ranked-sha256", self._ranked_sha()), 0)
        verdict = json.loads((self.out_dir / "pack_verdict.json").read_text(encoding="utf-8"))
        self.assertTrue(verdict["upload_ready"])
        self.assertEqual(verdict["ranked_sha256"], self._ranked_sha())

    def test_uppercase_hash_is_still_the_same_hash(self) -> None:
        self.assertEqual(self._run("--expect-ranked-sha256", self._ranked_sha().upper()), 0)

    def test_mismatching_hash_exits_non_zero_and_writes_no_zip(self) -> None:
        wrong = "0" * 64
        self.assertNotEqual(self._run("--expect-ranked-sha256", wrong), 0)

        # U14's real assertion: not merely "no submission.zip", but *nothing* —
        # no renamed zip, no half-written submission/ folder, no verdict file
        # that a later reader could mistake for a judgement on these bytes.
        self.assertFalse(self.out_dir.exists(), f"packer wrote {list(self.out_dir.rglob('*'))}")

    def test_a_file_that_changed_after_freeze_is_refused(self) -> None:
        frozen = self._ranked_sha()
        self.ranked.write_text(
            self.ranked.read_text(encoding="utf-8").replace("L01_V001,20", "L01_V001,10"),
            encoding="utf-8",
        )
        self.assertNotEqual(self._run("--expect-ranked-sha256", frozen), 0)
        self.assertFalse(self.out_dir.exists())

    def test_no_flag_keeps_todays_behaviour(self) -> None:
        self.assertEqual(self._run(), 0)
        verdict = json.loads((self.out_dir / "pack_verdict.json").read_text(encoding="utf-8"))
        self.assertTrue(verdict["upload_ready"])
        self.assertEqual(verdict["expect_ranked_sha256"], "")

    def test_the_official_ruler_lands_in_the_verdict(self) -> None:
        """U10/F6: three AIC_OFFICIAL_* values in the artifact, not just stdout."""
        from backend.aic.official import sha256_file

        self.assertEqual(self._run(), 0)
        verdict = json.loads((self.out_dir / "pack_verdict.json").read_text(encoding="utf-8"))
        self.assertEqual(verdict["official_manifest"], Path(self.manifest).resolve().as_posix())
        self.assertEqual(verdict["expected_queries"], 2)
        self.assertEqual(verdict["official_manifest_sha256"], sha256_file(self.manifest))
        # Unset pin is recorded as null, not as the file's own hash: "no pin was
        # configured" and "the pin matched" must stay distinguishable.
        self.assertIsNone(verdict["official_manifest_sha256_pin"])

    def test_a_configured_sha_pin_is_recorded_as_configured(self) -> None:
        from backend.aic.official import sha256_file

        pin = sha256_file(self.manifest)
        os.environ["AIC_OFFICIAL_MANIFEST_SHA256"] = pin
        self.assertEqual(self._run(), 0)
        verdict = json.loads((self.out_dir / "pack_verdict.json").read_text(encoding="utf-8"))
        self.assertEqual(verdict["official_manifest_sha256_pin"], pin)
        self.assertEqual(verdict["official_manifest_sha256"], pin)


if __name__ == "__main__":
    unittest.main()
