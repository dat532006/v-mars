"""The evidence primitives the pre-T3.2 gates rest on.

Each test pins a way an earlier artifact went wrong: a dirty tree that recorded
itself as reproducible, a 7-question set kept as a literal that drifted from the
tagger, and a byte comparison that fired on a BOM instead of on the ranking.

Pure stdlib -- no corpus, no cv2, no network -- so CI's light-deps job runs it.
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

from scripts.aic_eval_common import (  # noqa: E402
    DirtyTreeError,
    RankedFormatError,
    canonical_ranked_lines,
    canonical_sha256,
    corpus_identity,
    effective_env,
    git_state,
    is_text_bearing,
    provenance_record,
    require_clean_tree,
    split_by_capability,
    write_hashes_txt,
)

RANKED_HEADER = ["query_id", "rank", "video_id", "frame_id", "answer_text"]


def write_ranked(path: Path, rows: list[tuple], *, encoding="utf-8", newline="\r\n") -> None:
    """A ranked CSV in one of the several shapes the repo actually produces.

    Quoting goes through ``csv`` because a TRAKE ``frame_id`` holds commas: a
    hand-joined line splits ``6695,6820`` into two columns, which is a bug in
    the fixture, not in the reader.
    """
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator=newline)
    writer.writerow(RANKED_HEADER)
    writer.writerows(rows)
    path.write_bytes(buffer.getvalue().encode(encoding))


TWO_QUERIES = [
    ("q-a", 1, "L21_V001", 100, ""),
    ("q-a", 2, "L21_V002", 200, ""),
    ("q-b", 1, "L22_V029", "6695,6820", ""),
]


class CanonicalRankedTests(unittest.TestCase):
    """The projection must ignore everything that is not the ranking."""

    def setUp(self):
        self.tmp = Path(__file__).resolve().parent / "_tmp_eval_common"
        self.tmp.mkdir(exist_ok=True)

    def tearDown(self):
        for child in self.tmp.glob("*"):
            child.unlink()
        self.tmp.rmdir()

    def _sha(self, name, rows, **kwargs):
        path = self.tmp / name
        write_ranked(path, rows, **kwargs)
        return canonical_sha256(canonical_ranked_lines(path, ["q-a", "q-b"]))

    def test_a_bom_does_not_change_the_hash(self):
        # aic_arm_raw.py writes utf-8-sig; submission.py writes plain utf-8.
        # A gate that saw those as different rankings would fire on every run.
        plain = self._sha("plain.csv", TWO_QUERIES, encoding="utf-8")
        bom = self._sha("bom.csv", TWO_QUERIES, encoding="utf-8-sig")
        self.assertEqual(plain, bom)

    def test_crlf_and_lf_hash_the_same(self):
        crlf = self._sha("crlf.csv", TWO_QUERIES, newline="\r\n")
        lf = self._sha("lf.csv", TWO_QUERIES, newline="\n")
        self.assertEqual(crlf, lf)

    def test_answer_text_is_not_part_of_the_ranking(self):
        reviewed = [
            ("q-a", 1, "L21_V001", 100, "5"),
            ("q-a", 2, "L21_V002", 200, "cá"),
            ("q-b", 1, "L22_V029", "6695,6820", ""),
        ]
        self.assertEqual(self._sha("bare.csv", TWO_QUERIES), self._sha("rev.csv", reviewed))

    def test_padding_and_spacing_in_frame_ids_are_absorbed(self):
        padded = [
            ("q-a", 1, "L21_V001", "00100", ""),
            ("q-a", 2, "L21_V002", 200, ""),
            ("q-b", 1, "L22_V029", "6695, 6820", ""),
        ]
        self.assertEqual(self._sha("plain2.csv", TWO_QUERIES), self._sha("pad.csv", padded))

    def test_one_swapped_video_changes_the_hash(self):
        swapped = list(TWO_QUERIES)
        swapped[1] = ("q-a", 2, "L29_V021", 200, "")
        self.assertNotEqual(self._sha("base.csv", TWO_QUERIES), self._sha("swap.csv", swapped))

    def test_a_trake_tuple_survives_canonicalisation(self):
        path = self.tmp / "trake.csv"
        write_ranked(path, TWO_QUERIES)
        lines = canonical_ranked_lines(path, ["q-b"])
        self.assertEqual(lines, ["q-b\t1\tL22_V029\t6695,6820"])

    def test_a_dropped_rank_is_refused_rather_than_renumbered(self):
        # Renumbering would repair the very regression the gate exists to catch.
        gapped = [("q-a", 1, "L21_V001", 100, ""), ("q-a", 3, "L21_V002", 200, "")]
        path = self.tmp / "gap.csv"
        write_ranked(path, gapped)
        with self.assertRaises(RankedFormatError):
            canonical_ranked_lines(path, ["q-a"])

    def test_a_missing_query_is_refused_not_skipped(self):
        path = self.tmp / "partial.csv"
        write_ranked(path, TWO_QUERIES)
        with self.assertRaises(RankedFormatError):
            canonical_ranked_lines(path, ["q-a", "q-missing"])

    def test_a_non_integer_frame_id_is_refused(self):
        path = self.tmp / "bad.csv"
        write_ranked(path, [("q-a", 1, "L21_V001", "abc", "")])
        with self.assertRaises(RankedFormatError):
            canonical_ranked_lines(path, ["q-a"])

    def test_query_order_follows_the_argument_not_the_file(self):
        path = self.tmp / "order.csv"
        write_ranked(path, TWO_QUERIES)
        forward = canonical_ranked_lines(path, ["q-a", "q-b"])
        reverse = canonical_ranked_lines(path, ["q-b", "q-a"])
        self.assertNotEqual(canonical_sha256(forward), canonical_sha256(reverse))


class CapabilitySplitTests(unittest.TestCase):
    """The 7/18 split has to come from the tagger, not from a literal."""

    def test_the_split_reads_the_capability_tag(self):
        rows = [
            {"query_id": "a", "capability": ["kis", "text_on_screen"]},
            {"query_id": "b", "capability": ["kis", "multi_scene"]},
            {"query_id": "c", "capability": []},
            {"query_id": "d"},
        ]
        text, control = split_by_capability(rows)
        self.assertEqual(text, ["a"])
        self.assertEqual(control, ["b", "c", "d"])

    def test_the_real_benchmark_still_yields_seven_and_eighteen(self):
        # If the tagger is ever loosened back to a bare `ghi`, q13 ("máy quay
        # ghi hình" -- to film, not to write) rejoins the set and this fails.
        path = REPO_ROOT / "data" / "eval" / "benchmark_r1.jsonl"
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
        text, control = split_by_capability(rows)
        self.assertEqual(len(text), 7, text)
        self.assertEqual(len(control), 18)
        self.assertEqual(
            text,
            [
                "query-p1-3-qa",
                "query-p1-4-kis",
                "query-p1-9-qa",
                "query-p1-12-kis",
                "query-p1-15-qa",
                "query-p1-17-qa",
                "query-p1-23-kis",
            ],
        )
        self.assertNotIn("query-p1-13-kis", text)

    def test_is_text_bearing_tolerates_a_row_with_no_capability(self):
        self.assertFalse(is_text_bearing({}))


class ProvenanceTests(unittest.TestCase):
    def test_git_state_reports_tracked_changes_only(self):
        commit, dirty = git_state()
        if commit is None:
            self.skipTest("not a git checkout")
        self.assertEqual(len(commit), 40)
        porcelain = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(dirty, bool(porcelain.stdout.strip()))

    def test_require_clean_tree_refuses_a_dirty_tree(self):
        commit, dirty = git_state()
        if commit is None:
            self.skipTest("not a git checkout")
        if dirty:
            with self.assertRaises(DirtyTreeError):
                require_clean_tree()
        else:
            self.assertEqual(require_clean_tree(), commit)

    def test_unset_env_is_recorded_as_none_not_omitted(self):
        # "Which corpus did you diversify against?" must have an answer even
        # when nobody exported anything.
        env = effective_env({})
        self.assertIn("AIC_DIVERSIFY", env)
        self.assertIsNone(env["AIC_DIVERSIFY"])

    def test_provenance_hashes_every_input(self):
        tmp = Path(__file__).resolve().parent / "_tmp_prov.txt"
        tmp.write_text("evidence", encoding="utf-8")
        try:
            record = provenance_record(["x.py", "--flag"], inputs={"bench": tmp}, label="t")
            self.assertEqual(record["argv"], ["x.py", "--flag"])
            self.assertEqual(len(record["inputs"]["bench"]["sha256"]), 64)
            self.assertEqual(record["inputs"]["bench"]["bytes"], 8)
        finally:
            tmp.unlink()

    def test_hashes_txt_is_sha256sum_checkable(self):
        tmp = REPO_ROOT / "_tmp_hashes_target.txt"
        out = REPO_ROOT / "_tmp_HASHES.txt"
        tmp.write_text("payload\n", encoding="utf-8")
        try:
            write_hashes_txt(out, [tmp])
            line = out.read_text(encoding="utf-8").strip()
            digest, _, rel = line.partition(" *")
            self.assertEqual(len(digest), 64)
            self.assertEqual(rel, "_tmp_hashes_target.txt")
        finally:
            tmp.unlink()
            out.unlink()


class CorpusIdentityTests(unittest.TestCase):
    def test_meta_that_disagrees_with_its_bytes_is_reported_not_trusted(self):
        tmp = Path(__file__).resolve().parent / "_tmp_corpus"
        tmp.mkdir(exist_ok=True)
        rows = tmp / "rows.jsonl"
        try:
            rows.write_text('{"row": 0}\n', encoding="utf-8")
            (tmp / "meta.json").write_text(
                json.dumps({"n_rows": 1, "n_shots": 1, "rows_sha256": "deadbeef"}),
                encoding="utf-8",
            )
            record = corpus_identity(tmp)
            self.assertFalse(record["meta_matches_bytes"])
            self.assertNotEqual(record["rows_sha256_actual"], "deadbeef")
        finally:
            for child in tmp.glob("*"):
                child.unlink()
            tmp.rmdir()

    #: The declared production authority (PR #65, 2026-08-24): so400m at the
    #: calibrated 0.883 threshold, 80 776 shots. See backend/aic/corpus.py's
    #: CALIBRATED_SHOTS_BATCH1 for the calibration itself.
    PRODUCTION_ROWS_SHA256 = "0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532"

    def test_the_production_default_path_resolves_to_the_declared_authority(self):
        """``data/aic_corpus_so400m_reshot`` must hold the calibrated corpus.

        This directory name is what backend/aic/service.py's
        DEFAULT_SO400M_CORPUS_DIR points at, so its *content* -- not just its
        meta.json -- is the production contract. A corpus built before its space
        was calibrated (0.80 inherited from CLIP -> 51 642 shots) hashes
        perfectly against its own meta.json and is still the wrong granularity,
        which is exactly the state a lock was once taken on (PR #65 Blocker 1):
        meta_matches_bytes alone would have passed here too.
        """
        reshot = REPO_ROOT / "data" / "aic_corpus_so400m_reshot"
        if not (reshot / "meta.json").exists():
            self.skipTest("corpus not present on this machine")
        record = corpus_identity(reshot)
        self.assertTrue(record["meta_matches_bytes"])
        self.assertTrue(
            record["shot_granularity_ok"],
            f"n_shots={record['n_shots']} but the calibrated granularity for "
            f"{record['embed_space']} is {record['expected_shots_calibrated']}",
        )
        self.assertEqual(record["n_shots"], 80776)
        self.assertEqual(record["rows_sha256"], self.PRODUCTION_ROWS_SHA256)

    def test_reshot_and_parity_share_features_when_both_are_present(self):
        # Not a claim that both directories must exist on every machine -- only
        # that when they do, "parity" is siglip2-so400m re-shotted to the same
        # granularity as reshot, from the same embeddings.
        reshot = REPO_ROOT / "data" / "aic_corpus_so400m_reshot"
        parity = REPO_ROOT / "data" / "aic_corpus_so400m_parity"
        if not (reshot / "meta.json").exists() or not (parity / "meta.json").exists():
            self.skipTest("corpora not present on this machine")
        a, b = corpus_identity(reshot), corpus_identity(parity)
        self.assertEqual(a["features_sha256"], b["features_sha256"])


if __name__ == "__main__":
    unittest.main()
