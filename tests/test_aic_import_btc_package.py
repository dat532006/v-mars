"""``scripts/aic_import_btc_package.py`` -- the 2026-shaped BTC package importer.

Distinct from ``aic_import_btc_real.py`` (which cuts many questions out of
three gathered 2025 sheets by a ``"N/"`` head) because 2026 ships nothing to
cut: one flat ``.txt`` file per query, type given by the filename's own
suffix. Confirmed against the real round-1 rehearsal package
(``THUNGHIEM-bo-de-thi.zip``, 24 entries, ids like ``query-p1-5-kis`` that
skip numbers and carry a phase prefix) -- these tests use smaller synthetic
packages of the same shape.
"""

from __future__ import annotations

import json
import sys
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.aic_import_btc_package import build_rows, main  # noqa: E402


class ImportBtcPackageTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.source = self.tmp / "btc_pkg"
        self.source.mkdir()
        self.out_queries = self.tmp / "queries.jsonl"
        self.out_manifest = self.tmp / "manifest.jsonl"

    def _write(self, name: str, text: str) -> None:
        # newline="" so the bytes on disk are exactly `text` -- Windows'
        # default text-mode write would translate "\n" to "\r\n" and throw
        # off the sha256-of-raw-bytes assertion below.
        (self.source / name).write_text(text, encoding="utf-8", newline="")

    def _run(self, source: Path | None = None, *extra: str) -> int:
        argv = [
            "aic_import_btc_package.py",
            str(source if source is not None else self.source),
            "--out-queries",
            str(self.out_queries),
            "--out-manifest",
            str(self.out_manifest),
            *extra,
        ]
        original, sys.argv = sys.argv, argv
        try:
            return main()
        finally:
            sys.argv = original

    def _read_jsonl(self, path: Path) -> list[dict]:
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def test_mixed_types_produce_matching_queries_and_manifest(self) -> None:
        self._write("query-p1-1-kis.txt", "canh duong pho\n")
        self._write("query-p1-3-qa.txt", "co bao nhieu nguoi?\n")
        self._write(
            "query-p1-4-trake.txt",
            "E1: bat dau\nE2: giua chung\nE3: ket thuc\n",
        )

        self.assertEqual(self._run(), 0)

        queries = {row["id"]: row for row in self._read_jsonl(self.out_queries)}
        manifest = {row["query_id"]: row for row in self._read_jsonl(self.out_manifest)}

        self.assertEqual(set(queries), {"query-p1-1-kis", "query-p1-3-qa", "query-p1-4-trake"})
        self.assertEqual(set(manifest), set(queries))

        self.assertEqual(queries["query-p1-1-kis"]["type"], "kis")
        self.assertEqual(manifest["query-p1-1-kis"]["type"], "kis")
        self.assertNotIn("n_events", manifest["query-p1-1-kis"])

        self.assertEqual(queries["query-p1-3-qa"]["type"], "qa")
        self.assertNotIn("n_events", manifest["query-p1-3-qa"])

        self.assertEqual(queries["query-p1-4-trake"]["type"], "trake")
        self.assertEqual(
            queries["query-p1-4-trake"]["events_vi"], ["bat dau", "giua chung", "ket thuc"]
        )
        trake = manifest["query-p1-4-trake"]
        self.assertEqual(trake["observed_n_events"], 3)
        self.assertIsNone(trake["n_events"])
        self.assertEqual(trake["n_events_status"], "unresolved")

    def test_query_id_equals_the_btc_filename_stem(self) -> None:
        """Load-bearing for --query-files: the importer must not invent a
        numeric id the way BTC's own filenames sometimes cannot support.
        """
        self._write("query-p1-25-kis.txt", "mo ta\n")
        self.assertEqual(self._run(), 0)
        queries = self._read_jsonl(self.out_queries)
        self.assertEqual(queries[0]["id"], "query-p1-25-kis")
        self.assertEqual(queries[0]["source"], "query-p1-25-kis.txt")

    def test_duplicate_e_labels_are_kept_verbatim_with_a_note(self) -> None:
        """Real bug seen in round 1's own query-p1-18-trake.txt: two E2s, no E3."""
        self._write(
            "query-p1-18-trake.txt",
            "E1: cat nam\nE2: cat cu nang\nE2: cat dau hu\nE4: bat lua\n",
        )
        self.assertEqual(self._run(), 0)
        row = self._read_jsonl(self.out_queries)[0]
        self.assertEqual(row["event_labels"], ["E1", "E2", "E2", "E4"])
        self.assertEqual(len(row["events_vi"]), 4)
        self.assertIn("notes", row)
        self.assertIn("E2", row["notes"][0])

    def test_trake_with_no_event_heads_is_refused(self) -> None:
        self._write("query-p1-9-trake.txt", "khong co nhan su kien nao ca\n")
        with self.assertRaises(SystemExit):
            self._run()
        self.assertFalse(self.out_queries.exists())

    def test_unrecognised_suffix_is_refused_not_guessed(self) -> None:
        self._write("query-p1-1-mystery.txt", "khong biet loai gi\n")
        with self.assertRaises(SystemExit):
            self._run()
        self.assertFalse(self.out_queries.exists())

    def test_two_zip_entries_with_the_same_name_are_refused(self) -> None:
        """A directory can't have two files of one name; a zip can."""
        import warnings

        zip_path = self.tmp / "dup.zip"
        with warnings.catch_warnings():
            # zipfile itself warns about the duplicate name; writing one is
            # the point of the test.
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr("query-p1-1-kis.txt", "mot\n")
                archive.writestr("query-p1-1-kis.txt", "mot phien ban khac\n")

        with self.assertRaises(SystemExit):
            self._run(zip_path)
        self.assertFalse(self.out_queries.exists())

    def test_works_from_a_zip_as_well_as_a_directory(self) -> None:
        zip_path = self.tmp / "pkg.zip"
        with zipfile.ZipFile(zip_path, "w") as archive:
            archive.writestr("query-p1-1-kis.txt", "canh duong pho\n")
            archive.writestr("query-p1-2-kis.txt", "canh khac\n")

        self.assertEqual(self._run(zip_path), 0)

        queries = self._read_jsonl(self.out_queries)
        self.assertEqual({row["id"] for row in queries}, {"query-p1-1-kis", "query-p1-2-kis"})

    def test_source_sha256_is_the_hash_of_the_raw_bytes(self) -> None:
        import hashlib

        text = "noi dung can kiem tra hash\n"
        self._write("query-p1-1-kis.txt", text)
        self.assertEqual(self._run(), 0)
        row = self._read_jsonl(self.out_queries)[0]
        self.assertEqual(row["source_sha256"], hashlib.sha256(text.encode("utf-8")).hexdigest())
        self.assertEqual(row["query_vi"], text)

    def test_translate_populates_every_query_and_trake_event_without_changing_vi(self) -> None:
        kis = "một mô tả  có hai khoảng trắng\n"
        trake = "Bối cảnh gốc.\nE1 con lân xoay\nE2: dùi chạm kẻng\n"
        self._write("query-p1-1-kis.txt", kis)
        self._write("query-p1-2-trake.txt", trake)

        calls: list[list[str]] = []

        def fake_translate(texts: list[str]) -> list[str]:
            calls.append(list(texts))
            return [f"EN::{text.strip()}" for text in texts]

        rows = build_rows(self.source, translator=fake_translate)
        by_id = {row["id"]: row for row in rows}

        self.assertEqual(len(calls), 1, "the model should load/run as one batch")
        self.assertEqual(by_id["query-p1-1-kis"]["query_vi"], kis)
        self.assertTrue(by_id["query-p1-1-kis"]["query_en"])
        self.assertEqual(
            by_id["query-p1-2-trake"]["events_vi"],
            [
                "con lân xoay",
                "dùi chạm kẻng",
            ],
        )
        self.assertEqual(
            by_id["query-p1-2-trake"]["events_en"],
            [
                "EN::con lân xoay",
                "EN::dùi chạm kẻng",
            ],
        )

    def test_context_event_decision_updates_queries_and_manifest_together(self) -> None:
        self._write(
            "query-p2-16-trake.txt",
            "Bối cảnh mở đầu.\nE1: một.\nE2: hai.\nE3: ba.\n",
        )

        self.assertEqual(
            self._run(
                None,
                "--resolve-n-events",
                "query-p2-16-trake=4",
                "--context-is-event",
                "query-p2-16-trake",
            ),
            0,
        )

        query = self._read_jsonl(self.out_queries)[0]
        manifest = self._read_jsonl(self.out_manifest)[0]
        self.assertTrue(query["context_is_event"])
        self.assertEqual(query["event_labels"], ["E1", "E2", "E3"])
        self.assertEqual(query["events_vi"], ["Bối cảnh mở đầu.", "một.", "hai.", "ba."])
        self.assertTrue(manifest["context_is_event"])
        self.assertEqual(manifest["observed_n_events"], 3)
        self.assertEqual(manifest["n_events"], 4)

        translated = build_rows(
            self.source,
            translator=lambda texts: [f"EN::{text.strip()}" for text in texts],
            context_event_query_ids={"query-p2-16-trake"},
        )[0]
        self.assertEqual(translated["context_en"], "EN::Bối cảnh mở đầu.")
        self.assertEqual(translated["events_en"][0], translated["context_en"])
        self.assertEqual(len(translated["events_en"]), 4)


if __name__ == "__main__":
    unittest.main()
