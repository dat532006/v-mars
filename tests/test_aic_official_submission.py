"""Official upload format — export adapter and validator (Q-03).

The internal ``aic_ranked_csv`` is *not* uploadable: it has a header and
``query_id``/``rank`` columns the official reader does not expect. These tests
pin the real layout recovered from Codabench comp. 10187 (AIC 2025 Bảng A):
one headerless CSV per query, rank implied by row order, inside a folder named
``submission``, zipped.

The validator half is deliberately negative-heavy — it exists to catch the five
mistakes BTC calls out, and a validator that never fails is worthless. Note the
stakes: an invalid upload still burns one of the three attempts per pack.
"""

from __future__ import annotations

import csv
import io
import unittest
import warnings
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.aic.scoring import KISAnswer, QAAnswer, TrakeAnswer
from backend.aic.submission import (
    MAX_ANSWER_CHARS,
    SUBMISSION_DIR_NAME,
    export_answers_aic_official,
    official_filename,
)
from scripts.aic_pack_submission import btc_filenames
from scripts.validate_submission import load_btc_query_files, validate_official_submission


def _read(zip_path: Path, name: str) -> str:
    with zipfile.ZipFile(zip_path) as archive:
        return archive.read(f"{SUBMISSION_DIR_NAME}/{name}").decode("utf-8")


class OfficialFilenameTests(unittest.TestCase):
    def test_trailing_integer_becomes_the_query_number(self):
        self.assertEqual(official_filename("q101", "kis"), "query-101-kis.csv")
        self.assertEqual(official_filename("q140", "qa"), "query-140-qa.csv")

    def test_query_id_without_digits_is_rejected(self):
        # Used to fall back to the raw id (``query-alpha-trake.csv``), a name no
        # BTC reader can attribute to a query — a silent zero (R07).
        with self.assertRaises(ValueError):
            official_filename("alpha", "trake")

    def test_ids_that_are_not_canonical_are_rejected(self):
        for bad in ("q104 ", " q104", "q-104b", "safe/../../pwned", "q104.csv", "q12345", ""):
            with self.subTest(query_id=bad), self.assertRaises(ValueError):
                official_filename(bad, "kis")

    def test_query_numbers_never_collide_across_similar_ids(self):
        # NEW-02's collision set: the old suffix matcher treated these as equal.
        names = [
            official_filename(q, "kis") for q in ("q1", "q9", "q10", "q11", "q91", "q109", "q110")
        ]
        self.assertEqual(len(set(names)), len(names))
        self.assertEqual(names[0], "query-1-kis.csv")
        self.assertEqual(names[4], "query-91-kis.csv")

    def test_unknown_type_rejected(self):
        with self.assertRaises(ValueError):
            official_filename("q1", "vkis")


class OfficialExportTests(unittest.TestCase):
    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_no_header_and_rank_is_row_order(self):
        answers = {"q101": [KISAnswer("L01_V028", 10), KISAnswer("L01_V028", 20)]}
        out = export_answers_aic_official(answers, {"q101": "kis"}, self.tmp)
        text = (out / "query-101-kis.csv").read_text(encoding="utf-8")
        rows = list(csv.reader(io.StringIO(text, newline="")))
        # No header: the first row is already an answer, and rank 1 is row 1.
        self.assertEqual(rows, [["L01_V028", "10"], ["L01_V028", "20"]])

    def test_qa_quotes_only_when_required(self):
        answers = {
            "q140": [
                QAAnswer("L21_V001", 900, "ba bon"),
                QAAnswer("L21_V001", 901, "ba, bon"),
                QAAnswer("L21_V001", 902, 'noi "xin chao"'),
            ]
        }
        out = export_answers_aic_official(answers, {"q140": "qa"}, self.tmp)
        lines = (out / "query-140-qa.csv").read_text(encoding="utf-8").splitlines()
        self.assertEqual(lines[0], "L21_V001,900,ba bon")  # plain answer: no quotes
        self.assertEqual(lines[1], 'L21_V001,901,"ba, bon"')  # comma: quoted
        self.assertEqual(lines[2], 'L21_V001,902,"noi ""xin chao"""')  # quote: doubled

    def test_trake_frames_are_inline_columns(self):
        answers = {"q160": [TrakeAnswer("L26_V361", (100, 200, 300))]}
        out = export_answers_aic_official(answers, {"q160": "trake"}, self.tmp)
        text = (out / "query-160-trake.csv").read_text(encoding="utf-8")
        self.assertEqual(text.strip(), "L26_V361,100,200,300")

    def test_zip_contains_the_submission_folder_not_loose_files(self):
        answers = {"q101": [KISAnswer("L01_V028", 10)]}
        zip_path = self.tmp / "submission.zip"
        export_answers_aic_official(answers, {"q101": "kis"}, self.tmp, zip_path=zip_path)
        with zipfile.ZipFile(zip_path) as archive:
            names = archive.namelist()
        self.assertEqual(names, ["submission/query-101-kis.csv"])

    def test_zip_is_byte_reproducible(self):
        answers = {"q101": [KISAnswer("L01_V028", 10)]}
        first = self.tmp / "a.zip"
        second = self.tmp / "b.zip"
        for target in (first, second):
            export_answers_aic_official(answers, {"q101": "kis"}, self.tmp, zip_path=target)
        self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_over_100_slots_rejected(self):
        answers = {"q101": [KISAnswer("L01_V028", i) for i in range(101)]}
        with self.assertRaises(ValueError):
            export_answers_aic_official(answers, {"q101": "kis"}, self.tmp)

    def test_long_answer_rejected(self):
        answers = {"q140": [QAAnswer("L21_V001", 1, "x" * (MAX_ANSWER_CHARS + 1))]}
        with self.assertRaises(ValueError):
            export_answers_aic_official(answers, {"q140": "qa"}, self.tmp)

    def test_mp4_extension_rejected(self):
        answers = {"q101": [KISAnswer("L01_V028.mp4", 1)]}
        with self.assertRaises(ValueError):
            export_answers_aic_official(answers, {"q101": "kis"}, self.tmp)

    def test_answer_type_must_match_the_manifest(self):
        answers = {"q101": [QAAnswer("L01_V028", 1, "x")]}
        with self.assertRaises(ValueError):
            export_answers_aic_official(answers, {"q101": "kis"}, self.tmp)

    def test_missing_query_type_rejected(self):
        answers = {"q101": [KISAnswer("L01_V028", 1)]}
        with self.assertRaises(ValueError):
            export_answers_aic_official(answers, {}, self.tmp)

    def test_empty_qa_answer_rejected(self):
        # NEW-01: well-formed CSV, scores 0. Rejected before any byte is written.
        for blank in ("", "   ", "\t"):
            with self.subTest(answer=blank):
                answers = {"q140": [QAAnswer("L21_V001", 900, blank)]}
                with self.assertRaises(ValueError):
                    export_answers_aic_official(answers, {"q140": "qa"}, self.tmp)
        self.assertFalse((self.tmp / SUBMISSION_DIR_NAME / "query-140-qa.csv").exists())

    def test_a_filename_override_cannot_escape_the_submission_folder(self):
        answers = {"q101": [KISAnswer("L01_V028", 1)]}
        with self.assertRaises(ValueError):
            export_answers_aic_official(
                answers, {"q101": "kis"}, self.tmp, filenames={"q101": "../pwned-kis.csv"}
            )
        self.assertFalse((self.tmp.parent / "pwned-kis.csv").exists())


class OfficialValidatorTests(unittest.TestCase):
    """One test per failure mode BTC lists, plus the round-trip."""

    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def _zip(self, entries: dict[str, bytes], name: str = "s.zip") -> str:
        path = self.tmp / name
        with zipfile.ZipFile(path, "w") as archive:
            for entry, blob in entries.items():
                archive.writestr(entry, blob)
        return str(path)

    def _messages(self, result: dict) -> str:
        return " | ".join(e["message"] for e in result["errors"])

    def test_exported_submission_round_trips_as_valid(self):
        answers = {
            "q101": [KISAnswer("L01_V028", 10)],
            "q140": [QAAnswer("L21_V001", 900, "ba, bon")],
            "q160": [TrakeAnswer("L26_V361", (100, 200, 300))],
        }
        types = {"q101": "kis", "q140": "qa", "q160": "trake"}
        zip_path = self.tmp / "submission.zip"
        export_answers_aic_official(answers, types, self.tmp, zip_path=zip_path)
        manifest = {
            "q101": {"type": "kis", "n_events": None},
            "q140": {"type": "qa", "n_events": None},
            "q160": {"type": "trake", "n_events": 3},
        }
        result = validate_official_submission(str(zip_path), manifest=manifest)
        self.assertTrue(result["valid"], self._messages(result))
        self.assertEqual(result["total_rows"], 3)

    def test_loose_csvs_without_submission_folder(self):
        path = self._zip({"query-101-kis.csv": b"L01_V028,1\r\n"})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("submission/", self._messages(result))

    def test_header_row_detected(self):
        path = self._zip({"submission/query-101-kis.csv": b"video_id,frame_id\r\nL01_V028,1\r\n"})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("header", self._messages(result))

    def test_row_ceiling_enforced(self):
        blob = b"".join(b"L01_V028,%d\r\n" % i for i in range(101))
        path = self._zip({"submission/query-101-kis.csv": blob})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("100-row ceiling", self._messages(result))

    def test_excel_file_rejected(self):
        path = self._zip({"submission/query-101-kis.xlsx": b"PK-not-a-csv"})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("Excel", self._messages(result))

    def test_non_utf8_rejected(self):
        path = self._zip({"submission/query-140-qa.csv": b"L21_V001,900,ba b\xf4n\r\n"})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("UTF-8", self._messages(result))

    def test_unquoted_comma_in_answer_flagged(self):
        path = self._zip({"submission/query-140-qa.csv": b"L21_V001,900,ba, bon\r\n"})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("unquoted comma", self._messages(result))

    def test_trake_cardinality_checked_against_manifest(self):
        path = self._zip({"submission/query-160-trake.csv": b"L26_V361,100,200\r\n"})
        manifest = {"q160": {"type": "trake", "n_events": 3}}
        result = validate_official_submission(path, manifest=manifest)
        self.assertFalse(result["valid"])
        self.assertIn("requires 3", self._messages(result))

    def test_unresolved_trake_manifest_is_an_error(self):
        path = self._zip({"submission/query-160-trake.csv": b"L26_V361,100,200,300\r\n"})
        manifest = {"q160": {"type": "trake", "n_events": None}}
        result = validate_official_submission(path, manifest=manifest)
        self.assertFalse(result["valid"])
        self.assertIn("unresolved", self._messages(result))

    def test_bad_filename_rejected(self):
        path = self._zip({"submission/answers.csv": b"L01_V028,1\r\n"})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("query-<N>", self._messages(result))

    def test_unpacked_folder_validates_the_same(self):
        answers = {"q101": [KISAnswer("L01_V028", 10)]}
        export_answers_aic_official(answers, {"q101": "kis"}, self.tmp)
        result = validate_official_submission(str(self.tmp))
        self.assertTrue(result["valid"], self._messages(result))

    def test_missing_manifest_query_is_an_error_by_default(self):
        """R04: a short pack used to print OK VALID and exit 0."""
        answers = {"q101": [KISAnswer("L01_V028", 10)]}
        export_answers_aic_official(answers, {"q101": "kis"}, self.tmp)
        manifest = {
            "q101": {"type": "kis", "n_events": None},
            "q999": {"type": "kis", "n_events": None},
        }
        result = validate_official_submission(str(self.tmp), manifest=manifest)
        self.assertFalse(result["valid"])
        self.assertIn("no file", self._messages(result))
        self.assertEqual(result["missing_queries"], ["q999"])

    def test_allow_partial_downgrades_coverage_to_a_warning(self):
        answers = {"q101": [KISAnswer("L01_V028", 10)]}
        export_answers_aic_official(answers, {"q101": "kis"}, self.tmp)
        manifest = {
            "q101": {"type": "kis", "n_events": None},
            "q999": {"type": "kis", "n_events": None},
        }
        result = validate_official_submission(str(self.tmp), manifest=manifest, allow_partial=True)
        self.assertTrue(result["valid"], self._messages(result))
        self.assertTrue(any("no file" in w for w in result["warnings"]))

    def test_every_missing_query_is_named_not_just_one(self):
        """NEW-02: 10 missing queries used to produce a warning naming 1.

        ``"q91".endswith("1")`` matched the file ``query-1-kis.csv``, so nine of
        the ten absent queries were counted as covered.
        """
        answers = {f"q{i}": [KISAnswer("L01_V001", i)] for i in range(1, 91)}
        types = dict.fromkeys(answers, "kis")
        export_answers_aic_official(answers, types, self.tmp)
        manifest = {f"q{i}": {"type": "kis", "n_events": None} for i in range(1, 101)}

        result = validate_official_submission(str(self.tmp), manifest=manifest)

        self.assertFalse(result["valid"])
        self.assertEqual(result["missing_queries"], [f"q{i}" for i in range(91, 101)])

    def test_similar_query_numbers_do_not_cover_each_other(self):
        answers = {"q1": [KISAnswer("L01_V001", 1)]}
        export_answers_aic_official(answers, {"q1": "kis"}, self.tmp)
        manifest = {
            "q1": {"type": "kis", "n_events": None},
            "q11": {"type": "kis", "n_events": None},
            "q91": {"type": "kis", "n_events": None},
            "q109": {"type": "kis", "n_events": None},
        }
        result = validate_official_submission(str(self.tmp), manifest=manifest)
        self.assertEqual(result["missing_queries"], ["q11", "q91", "q109"])

    def test_a_file_outside_the_manifest_is_named_as_such(self):
        """The other half of NEW-02: no more type errors against a random entry.

        ``query-1-kis.csv`` used to be matched against the manifest entry
        ``q101`` and reported as "manifest says type 'qa', filename says 'kis'".
        """
        answers = {"q1": [KISAnswer("L01_V001", 1)]}
        export_answers_aic_official(answers, {"q1": "kis"}, self.tmp)
        manifest = {"q101": {"type": "qa", "n_events": None}}

        result = validate_official_submission(str(self.tmp), manifest=manifest)

        self.assertFalse(result["valid"])
        self.assertIn("belongs to no manifest query", self._messages(result))
        self.assertNotIn("manifest says type", self._messages(result))

    def test_wrong_type_for_a_real_manifest_query_is_reported_once(self):
        answers = {"q101": [KISAnswer("L01_V001", 1)]}
        export_answers_aic_official(answers, {"q101": "kis"}, self.tmp)
        manifest = {"q101": {"type": "qa", "n_events": None}}

        result = validate_official_submission(str(self.tmp), manifest=manifest)

        self.assertFalse(result["valid"])
        self.assertIn("manifest says type 'qa' for q101", self._messages(result))
        self.assertEqual(result["missing_queries"], [])

    def test_a_manifest_id_with_no_official_number_is_reported(self):
        answers = {"q101": [KISAnswer("L01_V001", 1)]}
        export_answers_aic_official(answers, {"q101": "kis"}, self.tmp)
        manifest = {
            "q101": {"type": "kis", "n_events": None},
            "alpha": {"type": "kis", "n_events": None},
        }

        result = validate_official_submission(str(self.tmp), manifest=manifest)

        self.assertFalse(result["valid"])
        self.assertIn("no official query number", self._messages(result))

    def test_two_manifest_ids_mapping_to_one_number_are_reported(self):
        answers = {"q7": [KISAnswer("L01_V001", 1)]}
        export_answers_aic_official(answers, {"q7": "kis"}, self.tmp)
        manifest = {
            "q7": {"type": "kis", "n_events": None},
            "q007": {"type": "kis", "n_events": None},
        }

        result = validate_official_submission(str(self.tmp), manifest=manifest)

        self.assertFalse(result["valid"])
        self.assertIn("both map to query-7", self._messages(result))

    def test_empty_qa_answer_in_the_pack_is_an_error(self):
        path = self._zip({"submission/query-140-qa.csv": b"L21_V001,900,\r\nL21_V002,901,\r\n"})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("empty Q&A answer", self._messages(result))

    def test_a_filename_that_is_not_query_number_is_rejected(self):
        path = self._zip({"submission/query-q104 -kis.csv": b"L01_V028,1\r\n"})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("query-<N>", self._messages(result))

    def test_two_files_for_the_same_query_number_are_rejected(self):
        path = self._zip(
            {
                "submission/query-101-kis.csv": b"L01_V028,1\r\n",
                "submission/query-101-qa.csv": b"L01_V028,1,answer\r\n",
            }
        )
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("two files for query 101", self._messages(result))

    # -- R3-01 / R3-06: rows and archives that used to pass ------------------ #

    def test_empty_video_name_is_rejected(self):
        """``,-1`` validated clean and was reported upload-ready."""
        path = self._zip({"submission/query-101-kis.csv": b",1\r\n"})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("empty video name", self._messages(result))

    def test_negative_frame_id_is_rejected(self):
        """The old check was ``cell.lstrip("-").isdigit()`` — it read -1 as 1."""
        path = self._zip({"submission/query-101-kis.csv": b"L01_V028,-1\r\n"})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("negative", self._messages(result))

    def test_negative_frame_id_is_rejected_in_a_trake_tuple(self):
        path = self._zip({"submission/query-160-trake.csv": b"L26_V361,100,-200,300\r\n"})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("negative", self._messages(result))

    def test_trake_frames_out_of_temporal_order_are_rejected(self):
        """Rules: event frame ids must follow the events' time order."""
        path = self._zip({"submission/query-160-trake.csv": b"L26_V361,300,100,200\r\n"})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("not in temporal order", self._messages(result))

    def test_trake_frames_in_order_are_accepted(self):
        path = self._zip({"submission/query-160-trake.csv": b"L26_V361,100,200,300\r\n"})
        result = validate_official_submission(path)
        self.assertTrue(result["valid"], self._messages(result))

    def test_trake_two_events_on_the_same_frame_is_a_warning_not_an_error(self):
        """A fast cut can genuinely put two events on one keyframe."""
        path = self._zip({"submission/query-160-trake.csv": b"L26_V361,100,100,200\r\n"})
        result = validate_official_submission(path)
        self.assertTrue(result["valid"], self._messages(result))
        self.assertTrue(any("share frame" in w for w in result["warnings"]), result["warnings"])

    def test_a_zip_with_two_members_of_the_same_name_is_rejected(self):
        """Two entries, one name: which one BTC scores depends on their unzip."""
        path = self.tmp / "dup.zip"
        with warnings.catch_warnings():
            # zipfile warns about the duplicate name; writing one is the point.
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("submission/query-101-kis.csv", b"L01_V028,1\r\n")
                archive.writestr("submission/query-101-kis.csv", b"L99_V999,999\r\n")
        result = validate_official_submission(str(path))
        self.assertFalse(result["valid"])
        self.assertIn("appears twice", self._messages(result))


class BtcQueryFilenameTests(unittest.TestCase):
    """`query-<N>-<type>.csv` is our reconstruction; BTC's own names are the rule.

    At the 16/8/2026 session BTC said the answer file pairs with the query file
    by name (2:11:31) and that the name carries a round prefix (2:12:06). A
    prefix breaks the start-anchored pattern this module has always enforced, so
    a correctly named pack would have been reported INVALID — the validator
    telling the operator to rename a file BTC named.
    """

    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.queries = self.tmp / "queries"
        self.queries.mkdir()

    def _ship(self, *names: str) -> str:
        """Write the query .txt files BTC hands out, return the directory."""
        for name in names:
            (self.queries / name).write_text("mo ta truy van\n", encoding="utf-8")
        return str(self.queries)

    def _zip(self, entries: dict[str, bytes], name: str = "s.zip") -> str:
        path = self.tmp / name
        with zipfile.ZipFile(path, "w") as archive:
            for entry, blob in entries.items():
                archive.writestr(entry, blob)
        return str(path)

    def _messages(self, result: dict) -> str:
        return " | ".join(e["message"] for e in result["errors"])

    def test_round_prefixed_name_is_accepted_when_btc_shipped_it(self):
        names = load_btc_query_files(self._ship("pack1_query-1-kis.txt"))
        path = self._zip({"submission/pack1_query-1-kis.csv": b"L01_V028,10\r\n"})
        result = validate_official_submission(path, btc_names=names)
        self.assertTrue(result["valid"], self._messages(result))
        self.assertTrue(any("BTC's name" in w for w in result["warnings"]), result["warnings"])

    def test_same_prefixed_name_is_still_rejected_without_the_query_files(self):
        """The strict default path is unchanged — the flag is what relaxes it."""
        path = self._zip({"submission/pack1_query-1-kis.csv": b"L01_V028,10\r\n"})
        result = validate_official_submission(path)
        self.assertFalse(result["valid"])
        self.assertIn("filename must be", self._messages(result))

    def test_type_is_read_off_the_tail_of_a_prefixed_name(self):
        """A prefixed TRAKE file still gets the TRAKE row checks, not KIS ones."""
        names = load_btc_query_files(self._ship("pack1_query-160-trake.txt"))
        path = self._zip({"submission/pack1_query-160-trake.csv": b"L26_V361,100,200\r\n"})
        manifest = {"q160": {"type": "trake", "n_events": 3}}
        result = validate_official_submission(path, manifest=manifest, btc_names=names)
        self.assertFalse(result["valid"])
        self.assertIn("requires 3", self._messages(result))

    def test_a_query_with_no_answer_file_is_an_error(self):
        names = load_btc_query_files(self._ship("query-1-kis.txt", "query-2-qa.txt"))
        path = self._zip({"submission/query-1-kis.csv": b"L01_V028,10\r\n"})
        result = validate_official_submission(path, btc_names=names)
        self.assertFalse(result["valid"])
        self.assertIn("query-2-qa.csv", self._messages(result))

    def test_a_file_btc_never_asked_for_is_an_error(self):
        names = load_btc_query_files(self._ship("query-1-kis.txt"))
        path = self._zip(
            {
                "submission/query-1-kis.csv": b"L01_V028,10\r\n",
                "submission/query-9-kis.csv": b"L01_V028,10\r\n",
            }
        )
        result = validate_official_submission(path, btc_names=names)
        self.assertFalse(result["valid"])
        self.assertIn("matches no query file", self._messages(result))
        # And only that: "rename it to query-<N>-<type>.csv" would be advice
        # toward a name BTC still did not ask for.
        self.assertNotIn("filename must be", self._messages(result))

    def test_names_that_already_match_our_pattern_produce_no_warning(self):
        names = load_btc_query_files(self._ship("query-101-kis.txt"))
        path = self._zip({"submission/query-101-kis.csv": b"L01_V028,10\r\n"})
        result = validate_official_submission(path, btc_names=names)
        self.assertTrue(result["valid"], self._messages(result))
        self.assertEqual(result["warnings"], [])

    def test_a_2026_style_id_is_covered_when_query_id_equals_the_btc_stem(self):
        """Round 1's own ids (query-p1-5-kis) skip numbers and carry a phase
        prefix, so query_number() cannot parse them at all -- there is no "N"
        to bridge through. The importer sets query_id equal to BTC's file
        stem instead, and coverage must resolve through that filename bridge
        directly rather than the numeric one.
        """
        names = load_btc_query_files(self._ship("query-p1-5-kis.txt"))
        path = self._zip({"submission/query-p1-5-kis.csv": b"L21_V001,10\r\n"})
        manifest = {"query-p1-5-kis": {"type": "kis", "n_events": None}}
        result = validate_official_submission(path, manifest=manifest, btc_names=names)
        self.assertTrue(result["valid"], self._messages(result))
        self.assertEqual(result["missing_queries"], [])

    def test_a_2026_style_missing_query_is_listed_without_crashing_the_sort(self):
        """Regression: query_number() used to be the sort key for every
        missing id, unconditionally -- crashing here since "query-p1-6-kis"
        does not parse as one.
        """
        names = load_btc_query_files(self._ship("query-p1-5-kis.txt", "query-p1-6-kis.txt"))
        path = self._zip({"submission/query-p1-5-kis.csv": b"L21_V001,10\r\n"})
        manifest = {
            "query-p1-5-kis": {"type": "kis", "n_events": None},
            "query-p1-6-kis": {"type": "kis", "n_events": None},
        }
        result = validate_official_submission(path, manifest=manifest, btc_names=names)
        self.assertFalse(result["valid"])
        self.assertEqual(result["missing_queries"], ["query-p1-6-kis"])

    def test_query_files_accepts_a_glob_as_well_as_a_directory(self):
        self._ship("query-1-kis.txt", "query-2-qa.txt")
        by_glob = load_btc_query_files(str(self.queries / "*-qa.txt"))
        self.assertEqual(by_glob, {"query-2-qa.csv": "query-2-qa.txt"})

    def test_an_empty_query_directory_raises_rather_than_passing_everything(self):
        """Silently yielding {} would make every pack 'complete' by vacuum."""
        with self.assertRaises(ValueError):
            load_btc_query_files(str(self.queries))


class PackerBtcFilenameTests(unittest.TestCase):
    """The packer must be able to *produce* BTC's names, not only accept them.

    ``validate_submission.py --query-files`` taught the validator to accept a
    round-prefixed name; the packer could still only write our reconstruction of
    it. That left exactly one way to ship ``pack1_query-1-kis.csv`` on the night:
    edit code. ``aic_pack_submission.btc_filenames`` closes that by pairing each
    manifest query to the query file BTC shipped for it.
    """

    def setUp(self):
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.queries = self.tmp / "queries"
        self.queries.mkdir()

    def _ship(self, *names: str) -> str:
        for name in names:
            (self.queries / name).write_text("mo ta truy van\n", encoding="utf-8")
        return str(self.queries)

    def test_pairs_each_manifest_query_to_the_file_btc_shipped(self):
        spec = self._ship("pack1_query-1-kis.txt", "pack1_query-2-qa.txt")
        names = btc_filenames(spec, {"q1": "kis", "q2": "qa"})
        self.assertEqual(names, {"q1": "pack1_query-1-kis.csv", "q2": "pack1_query-2-qa.csv"})

    def test_type_must_match_not_just_the_number(self):
        """A KIS answer under a Q&A query file is a silent zero, not a rename."""
        spec = self._ship("pack1_query-1-qa.txt")
        with self.assertRaises(ValueError) as caught:
            btc_filenames(spec, {"q1": "kis"})
        self.assertIn("has no query file", str(caught.exception))

    def test_a_query_file_with_no_manifest_query_is_refused(self):
        spec = self._ship("pack1_query-1-kis.txt", "pack1_query-9-kis.txt")
        with self.assertRaises(ValueError) as caught:
            btc_filenames(spec, {"q1": "kis"})
        self.assertIn("no manifest query", str(caught.exception))

    def test_a_manifest_query_with_no_file_is_refused(self):
        """Falling back to the guessed name here is the failure worth avoiding."""
        spec = self._ship("pack1_query-1-kis.txt")
        with self.assertRaises(ValueError) as caught:
            btc_filenames(spec, {"q1": "kis", "q2": "kis"})
        self.assertIn("q2", str(caught.exception))

    def test_leading_zeros_pair_the_same_query(self):
        spec = self._ship("pack1_query-0007-kis.txt")
        self.assertEqual(btc_filenames(spec, {"q7": "kis"}), {"q7": "pack1_query-0007-kis.csv"})


if __name__ == "__main__":
    unittest.main()
