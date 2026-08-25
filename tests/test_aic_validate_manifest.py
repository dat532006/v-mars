"""Schema-aware + corpus-aware submission validation (P0-04, P1-04, P1-09, P1-10).

The base validator now treats a rank gap as an error. With a query manifest it
also checks coverage, empty Q&A answers, and TRAKE frame cardinality; with a
built corpus it checks video_id membership and (mapped-only) frame membership.
"""

from __future__ import annotations

import csv
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from backend.aic.corpus import Corpus, CorpusRow, save_corpus
from scripts.validate_submission import load_query_manifest, validate_aic_ranked_csv

FIELDNAMES = ["query_id", "rank", "video_id", "frame_id", "answer_text"]


def _write(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDNAMES)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDNAMES})


class ManifestTests(unittest.TestCase):
    def test_checked_in_q16_manifest_is_effectively_authoritative_three(self) -> None:
        loaded = load_query_manifest(Path("data/eval/manifest_r1.jsonl"))
        q16 = loaded["query-p1-16-trake"]

        self.assertEqual(q16["n_events"], 3)
        self.assertEqual(q16["required_frame_id_count"], 3)
        self.assertEqual(q16["n_events_status"], "resolved")
        self.assertFalse(q16["context_is_event"])
        self.assertEqual(q16["n_events_authority_source"], "official_btc_clarification")

    def test_q16_exact_three_frame_ids_pass(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "q16.csv"
            _write(
                path,
                [
                    {
                        "query_id": "query-p1-16-trake",
                        "rank": 1,
                        "video_id": "V1",
                        "frame_id": "10,20,30",
                    }
                ],
            )
            loaded = load_query_manifest(Path("data/eval/manifest_r1.jsonl"))
            manifest = {"query-p1-16-trake": loaded["query-p1-16-trake"]}

            result = validate_aic_ranked_csv(str(path), manifest=manifest)

            self.assertTrue(result["valid"], result["errors"])

    def test_q16_four_two_and_zero_frame_ids_are_rejected(self) -> None:
        loaded = load_query_manifest(Path("data/eval/manifest_r1.jsonl"))
        manifest = {"query-p1-16-trake": loaded["query-p1-16-trake"]}
        cases = (("10,20,30,40", "4 frames, expected 3"), ("10,20", "2 frames, expected 3"))
        with TemporaryDirectory() as tmp:
            for index, (frame_ids, message) in enumerate(cases):
                path = Path(tmp) / f"q16-{index}.csv"
                _write(
                    path,
                    [
                        {
                            "query_id": "query-p1-16-trake",
                            "rank": 1,
                            "video_id": "V1",
                            "frame_id": frame_ids,
                        }
                    ],
                )

                result = validate_aic_ranked_csv(str(path), manifest=manifest)

                self.assertFalse(result["valid"])
                self.assertTrue(any(message in error["message"] for error in result["errors"]))

            zero = Path(tmp) / "q16-zero.csv"
            _write(
                zero,
                [
                    {
                        "query_id": "query-p1-16-trake",
                        "rank": 1,
                        "video_id": "V1",
                        "frame_id": "",
                    }
                ],
            )
            result = validate_aic_ranked_csv(str(zero), manifest=manifest)
            self.assertFalse(result["valid"])

    def test_missing_query_is_coverage_error(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "s.csv"
            _write(p, [{"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "10"}])
            manifest = {
                "q1": {"type": "kis", "n_events": None},
                "q2": {"type": "kis", "n_events": None},
            }
            res = validate_aic_ranked_csv(str(p), manifest=manifest)
            assert res["valid"] is False
            assert any("missing query" in e["message"] for e in res["errors"])

    def test_query_not_in_manifest_is_error(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "s.csv"
            _write(p, [{"query_id": "ghost", "rank": 1, "video_id": "V1", "frame_id": "10"}])
            manifest = {"q1": {"type": "kis", "n_events": None}}
            res = validate_aic_ranked_csv(str(p), manifest=manifest)
            assert res["valid"] is False
            assert any("not in manifest" in e["message"] for e in res["errors"])

    def test_empty_qa_answer_is_error(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "s.csv"
            _write(p, [{"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "10"}])
            manifest = {"q1": {"type": "qa", "n_events": None}}
            res = validate_aic_ranked_csv(str(p), manifest=manifest)
            assert res["valid"] is False
            assert any("empty qa answer" in e["message"] for e in res["errors"])

    def test_qa_with_answer_ok(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "s.csv"
            _write(
                p,
                [
                    {
                        "query_id": "q1",
                        "rank": 1,
                        "video_id": "V1",
                        "frame_id": "10",
                        "answer_text": "2",
                    }
                ],
            )
            manifest = {"q1": {"type": "qa", "n_events": None}}
            res = validate_aic_ranked_csv(str(p), manifest=manifest)
            assert res["valid"] is True

    def test_trake_wrong_cardinality_is_error(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "s.csv"
            # GT has 4 events; submit 3 frames -> error (P1-10)
            _write(p, [{"query_id": "t1", "rank": 1, "video_id": "V1", "frame_id": "10,20,30"}])
            manifest = {"t1": {"type": "trake", "n_events": 4}}
            res = validate_aic_ranked_csv(str(p), manifest=manifest)
            assert res["valid"] is False
            assert any("expected 4" in e["message"] for e in res["errors"])

    def test_trake_correct_cardinality_ok(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "s.csv"
            _write(p, [{"query_id": "t1", "rank": 1, "video_id": "V1", "frame_id": "10,20,30,40"}])
            manifest = {"t1": {"type": "trake", "n_events": 4}}
            res = validate_aic_ranked_csv(str(p), manifest=manifest)
            assert res["valid"] is True

    def test_manifest_loader_rejects_trake_without_n_events(self) -> None:
        with TemporaryDirectory() as tmp:
            m = Path(tmp) / "m.jsonl"
            m.write_text('{"query_id": "t1", "type": "trake"}\n', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_query_manifest(m)

    def test_explicit_unresolved_trake_loads_only_for_diagnostics(self) -> None:
        with TemporaryDirectory() as tmp:
            m = Path(tmp) / "m.jsonl"
            m.write_text(
                '{"query_id":"t1","type":"trake","n_events":null,'
                '"n_events_status":"unresolved","observed_n_events":3}\n',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "unresolved n_events"):
                load_query_manifest(m)
            loaded = load_query_manifest(m, allow_unresolved=True)
            self.assertEqual(loaded["t1"]["observed_n_events"], 3)

    def test_unresolved_trake_manifest_dict_fails_ranked_validation(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "s.csv"
            _write(p, [{"query_id": "t1", "rank": 1, "video_id": "V1", "frame_id": "10,20,30"}])
            manifest = {"t1": {"type": "trake", "n_events": None}}
            result = validate_aic_ranked_csv(str(p), manifest=manifest)
            self.assertFalse(result["valid"])
            self.assertTrue(any("unresolved" in error["message"] for error in result["errors"]))


class SlotCountTests(unittest.TestCase):
    def test_expect_slots_warns_by_default(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "s.csv"
            _write(p, [{"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "10"}])
            res = validate_aic_ranked_csv(str(p), expect_slots=100)
            assert res["valid"] is True
            assert any("slots < expected" in w for w in res["warnings"])

    def test_expect_slots_errors_when_strict(self) -> None:
        with TemporaryDirectory() as tmp:
            p = Path(tmp) / "s.csv"
            _write(p, [{"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "10"}])
            res = validate_aic_ranked_csv(str(p), expect_slots=100, strict_slots=True)
            assert res["valid"] is False


class CorpusMembershipTests(unittest.TestCase):
    def _build_corpus(self, d: Path) -> None:
        rows = [CorpusRow(row=0, video_id="V1", n=1, frame_idx=100, pts_time=0.0, shot_id=0)]
        save_corpus(Corpus(features=np.zeros((1, 512), dtype=np.float32), rows=rows), d)

    def test_unknown_video_id_is_error(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            self._build_corpus(d)
            p = Path(tmp) / "s.csv"
            _write(p, [{"query_id": "q1", "rank": 1, "video_id": "GHOST", "frame_id": "100"}])
            res = validate_aic_ranked_csv(str(p), corpus_dir=d)
            assert res["valid"] is False
            assert any("unknown video_id" in e["message"] for e in res["errors"])

    def test_mapped_only_rejects_interpolated_frame(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            self._build_corpus(d)
            p = Path(tmp) / "s.csv"
            # 101 is between keyframes, not a mapped frame_id
            _write(p, [{"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "101"}])
            res = validate_aic_ranked_csv(str(p), corpus_dir=d, mapped_only=True)
            assert res["valid"] is False
            assert any("not a mapped keyframe" in e["message"] for e in res["errors"])

    def test_mapped_only_accepts_real_frame(self) -> None:
        with TemporaryDirectory() as tmp:
            d = Path(tmp) / "corpus"
            self._build_corpus(d)
            p = Path(tmp) / "s.csv"
            _write(p, [{"query_id": "q1", "rank": 1, "video_id": "V1", "frame_id": "100"}])
            res = validate_aic_ranked_csv(str(p), corpus_dir=d, mapped_only=True)
            assert res["valid"] is True


if __name__ == "__main__":
    unittest.main()
