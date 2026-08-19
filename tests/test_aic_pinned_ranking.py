"""U1–U3 — pinning a CLI ranking into the review layer, without trusting it.

The ranking with measured numbers behind it is a file, not a ``/search`` call:
arm1/arm2 read an EN-only query file and arm3 a VI-only one, and handing those
same arms a merged EN+VI file changes 6460 of 8100 rows while leaving 0 of 81
queries in the same order. So the review screen has to be able to take the file.

A file is also something anyone can edit, which is why almost every test here is
about a refusal.
"""

from __future__ import annotations

import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.aic.pinned import (
    MAX_SLOTS,
    PINNED_ARM,
    PinnedSourceError,
    build_pinned,
    read_ranked_csv,
    resolve_source,
)
from backend.aic.snapshot import (
    identity_digest,
    is_pinned_snapshot,
    matches_identity,
    pinned_snapshot_id,
    snapshot_id,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


class _FakeService:
    """Only what ``_result_item`` consults: the media table and a row lookup.

    Deliberately no ``search``: an attribute error here would be a test failing
    for the right reason.
    """

    def media(self):
        return {}

    def frame_row(self, corpus_dir, video_id, frame_idx):
        return None


def _write(path: Path, rows: list[tuple[str, int, str, str]]) -> Path:
    # csv.writer, not an f-string: a TRAKE frame_id is a comma-joined tuple and
    # has to be quoted, which is the shape aic_fuse actually writes.
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["query_id", "rank", "video_id", "frame_id", "answer_text"])
        for query_id, rank, video_id, frame_id in rows:
            writer.writerow([query_id, rank, video_id, frame_id, ""])
    return path


class SnapshotTests(unittest.TestCase):
    """U3 — a pinned token names its source, and stays readable to /export."""

    def test_a_pinned_token_differs_from_a_searched_one_for_the_same_query(self) -> None:
        searched = snapshot_id(query_id="q8", query_type="kis", query_vi="x", top=100)
        pinned = pinned_snapshot_id(
            query_id="q8", query_type="kis", source_sha256="a" * 64, top=100
        )
        self.assertNotEqual(searched, pinned)

    def test_changing_the_source_hash_changes_the_token(self) -> None:
        """The property /export leans on: the token is about the bytes."""
        one = pinned_snapshot_id(query_id="q8", query_type="kis", source_sha256="a" * 64, top=100)
        two = pinned_snapshot_id(query_id="q8", query_type="kis", source_sha256="b" * 64, top=100)
        self.assertNotEqual(one, two)

    def test_pinning_the_same_file_twice_is_the_same_review_session(self) -> None:
        args = {"query_id": "q8", "query_type": "kis", "source_sha256": "a" * 64, "top": 100}
        self.assertEqual(pinned_snapshot_id(**args), pinned_snapshot_id(**args))

    def test_the_identity_half_is_untouched(self) -> None:
        """Changing it would invalidate every list an operator is part-way through."""
        pinned = pinned_snapshot_id(
            query_id="q8", query_type="kis", source_sha256="a" * 64, top=100
        )
        self.assertTrue(pinned.startswith(identity_digest("q8", "kis")))
        self.assertTrue(matches_identity(pinned, "q8", "kis"))
        self.assertFalse(matches_identity(pinned, "q9", "kis"))

    def test_a_pinned_token_is_recognisable_without_a_lookup(self) -> None:
        pinned = pinned_snapshot_id(
            query_id="q8", query_type="kis", source_sha256="a" * 64, top=100
        )
        searched = snapshot_id(query_id="q8", query_type="kis", query_vi="x", top=100)
        self.assertTrue(is_pinned_snapshot(pinned))
        self.assertFalse(is_pinned_snapshot(searched))
        self.assertFalse(is_pinned_snapshot(""))


class ResolveSourceTests(unittest.TestCase):
    """U1 — pinning is the one place an HTTP request names a file on disk."""

    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_a_path_outside_the_repo_root_is_refused(self) -> None:
        outside = _write(self.tmp / "elsewhere.csv", [("q1", 1, "V1", "10")])
        with self.assertRaises(PinnedSourceError) as caught:
            resolve_source(str(outside), REPO_ROOT)
        self.assertIn("under the repo root", str(caught.exception))

    def test_climbing_out_with_dot_dot_is_refused(self) -> None:
        with self.assertRaises(PinnedSourceError):
            resolve_source("../../etc/passwd.csv", REPO_ROOT)

    def test_a_non_csv_is_refused(self) -> None:
        with self.assertRaises(PinnedSourceError) as caught:
            resolve_source("README.md", REPO_ROOT)
        self.assertIn("aic_ranked_csv", str(caught.exception))

    def test_a_missing_file_is_refused(self) -> None:
        with self.assertRaises(PinnedSourceError) as caught:
            resolve_source("runs/does-not-exist.csv", REPO_ROOT)
        self.assertIn("no such ranked CSV", str(caught.exception))

    def test_an_empty_source_is_refused(self) -> None:
        with self.assertRaises(PinnedSourceError):
            resolve_source("   ", REPO_ROOT)


class BuildPinnedTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.service = _FakeService()

    def _build(self, rows, types=None, layout="standalone"):
        path = _write(self.tmp / "ranked.csv", rows)
        return build_pinned(
            self.service,
            ranked_csv=path,
            query_types=types or {"q1": "kis"},
            corpus_dir="",
            layout=layout,
        )

    def test_a_merged_layout_is_refused_with_the_lineage_as_the_reason(self) -> None:
        """U1: the exact mistake that already happened once, named in the refusal."""
        with self.assertRaises(PinnedSourceError) as caught:
            self._build([("q1", 1, "V1", "10")], layout="merged")
        message = str(caught.exception)
        self.assertIn("standalone", message)
        self.assertIn("6460", message)

    def test_an_unstated_layout_is_refused_too(self) -> None:
        with self.assertRaises(PinnedSourceError):
            self._build([("q1", 1, "V1", "10")], layout="")

    def test_ranks_with_a_gap_are_refused(self) -> None:
        with self.assertRaises(PinnedSourceError) as caught:
            self._build([("q1", 1, "V1", "10"), ("q1", 3, "V1", "20")])
        self.assertIn("not contiguous", str(caught.exception))

    def test_ranks_that_start_at_zero_are_refused(self) -> None:
        with self.assertRaises(PinnedSourceError):
            self._build([("q1", 0, "V1", "10"), ("q1", 1, "V1", "20")])

    def test_more_than_a_hundred_rows_for_one_query_is_refused(self) -> None:
        rows = [("q1", i, "V1", str(i)) for i in range(1, MAX_SLOTS + 2)]
        with self.assertRaises(PinnedSourceError) as caught:
            self._build(rows)
        self.assertIn("slot ceiling", str(caught.exception))

    def test_exactly_a_hundred_rows_is_fine(self) -> None:
        rows = [("q1", i, "V1", str(i)) for i in range(1, MAX_SLOTS + 1)]
        (query,) = self._build(rows)
        self.assertEqual(len(query.results), MAX_SLOTS)

    def test_a_query_absent_from_the_manifest_is_refused(self) -> None:
        with self.assertRaises(PinnedSourceError) as caught:
            self._build([("qZ", 1, "V1", "10")])
        self.assertIn("not in the manifest", str(caught.exception))

    def test_a_kis_row_with_a_frame_tuple_is_refused(self) -> None:
        """A comma-joined frame under a KIS type would pack as one mangled answer."""
        with self.assertRaises(PinnedSourceError) as caught:
            self._build([("q1", 1, "V1", "10,20")])
        self.assertIn("2 frames", str(caught.exception))

    def test_a_trake_row_keeps_its_whole_event_tuple(self) -> None:
        (query,) = self._build([("t1", 1, "V1", "10,20,30")], types={"t1": "trake"})
        self.assertEqual(query.results[0].frame_ids, [10, 20, 30])
        self.assertEqual(query.results[0].frame_id, 10)

    def test_an_empty_frame_id_is_refused(self) -> None:
        with self.assertRaises(PinnedSourceError) as caught:
            self._build([("q1", 1, "V1", "")])
        self.assertIn("empty frame_id", str(caught.exception))

    def test_a_file_that_is_not_a_ranked_csv_is_refused(self) -> None:
        path = self.tmp / "other.csv"
        path.write_text("a,b\n1,2\n", encoding="utf-8")
        with self.assertRaises(PinnedSourceError) as caught:
            read_ranked_csv(path)
        self.assertIn("not an aic_ranked_csv", str(caught.exception))


class ParityTests(unittest.TestCase):
    """U2 — the acceptance bar is *identical*, not "high overlap"."""

    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def test_rank_video_and_frame_survive_the_trip_untouched(self) -> None:
        rows = [("q1", i, f"V{i % 3}", str(1000 + i)) for i in range(1, 51)]
        path = _write(self.tmp / "ranked.csv", rows)

        (query,) = build_pinned(
            _FakeService(),
            ranked_csv=path,
            query_types={"q1": "kis"},
            corpus_dir="",
            layout="standalone",
        )

        self.assertEqual(
            [(item.rank, item.video_id, item.frame_id) for item in query.results],
            [(rank, video, int(frame)) for _q, rank, video, frame in rows],
        )

    def test_a_pinned_row_carries_no_invented_score(self) -> None:
        """RRF sums mean nothing outside their own run; a number would be sortable."""
        path = _write(self.tmp / "ranked.csv", [("q1", 1, "V1", "10")])
        (query,) = build_pinned(
            _FakeService(),
            ranked_csv=path,
            query_types={"q1": "kis"},
            corpus_dir="",
            layout="standalone",
        )
        self.assertEqual(query.results[0].score, 0.0)
        self.assertEqual(query.results[0].arms, [PINNED_ARM])

    def test_the_source_hash_is_computed_from_the_bytes_not_supplied(self) -> None:
        from backend.aic.pinned import sha256_file

        path = _write(self.tmp / "ranked.csv", [("q1", 1, "V1", "10")])
        (query,) = build_pinned(
            _FakeService(),
            ranked_csv=path,
            query_types={"q1": "kis"},
            corpus_dir="",
            layout="standalone",
        )
        self.assertEqual(query.source_sha256, sha256_file(path))

    def test_two_queries_get_two_different_snapshots(self) -> None:
        path = _write(self.tmp / "ranked.csv", [("q1", 1, "V1", "10"), ("q2", 1, "V1", "20")])
        pinned = build_pinned(
            _FakeService(),
            ranked_csv=path,
            query_types={"q1": "kis", "q2": "kis"},
            corpus_dir="",
            layout="standalone",
        )
        tokens = {query.query_id: query.snapshot_id for query in pinned}
        self.assertNotEqual(tokens["q1"], tokens["q2"])
        self.assertTrue(matches_identity(tokens["q1"], "q1", "kis"))
        self.assertFalse(matches_identity(tokens["q1"], "q2", "kis"))


if __name__ == "__main__":
    unittest.main()
