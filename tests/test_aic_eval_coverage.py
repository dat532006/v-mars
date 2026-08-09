"""Evaluator coverage & matcher honesty (P0-01, P0-02, P2-02).

The mean Final Score must be taken over the full ground-truth set: a query
missing from the submission scores 0, not dropped from the denominator. The
Q&A matcher must be honest — exact by default, provisional only when asked and
clearly labeled.
"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from backend.aic.groundtruth import GroundTruthStore
from backend.aic.scoring import exact_answer_matches, provisional_answer_matches

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_CLI = REPO_ROOT / "scripts" / "aic_eval.py"


def _run_eval(sub: Path, gt: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(EVAL_CLI), str(sub), "--gt", str(gt), *extra],
        capture_output=True,
        text=True,
    )


class MissingQueryDenominatorTests(unittest.TestCase):
    def _fixtures(self, tmp: Path) -> tuple[Path, Path]:
        gt = tmp / "gt.jsonl"
        gt.write_text(
            json.dumps({"query_id": "easy", "type": "kis", "video_id": "V1", "ranges": [[10, 20]]})
            + "\n"
            + json.dumps(
                {"query_id": "hard", "type": "kis", "video_id": "V2", "ranges": [[10, 20]]}
            )
            + "\n",
            encoding="utf-8",
        )
        sub = tmp / "sub.csv"
        sub.write_text(
            "query_id,rank,video_id,frame_id,answer_text\neasy,1,V1,15,\n", encoding="utf-8"
        )
        return sub, gt

    def test_missing_query_pulls_mean_to_half(self) -> None:
        with TemporaryDirectory() as tmp:
            sub, gt = self._fixtures(Path(tmp))
            res = _run_eval(sub, gt)
            assert "Mean Final Score: 0.5000" in res.stdout
            assert "Coverage: 1/2" in res.stdout

    def test_incomplete_coverage_exits_nonzero_by_default(self) -> None:
        with TemporaryDirectory() as tmp:
            sub, gt = self._fixtures(Path(tmp))
            res = _run_eval(sub, gt)
            assert res.returncode != 0

    def test_no_require_coverage_still_scores_but_exits_zero(self) -> None:
        with TemporaryDirectory() as tmp:
            sub, gt = self._fixtures(Path(tmp))
            res = _run_eval(sub, gt, "--no-require-full-coverage")
            assert "Mean Final Score: 0.5000" in res.stdout
            assert res.returncode == 0

    def test_unknown_submitted_qid_is_error(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            _, gt = self._fixtures(tmp_path)
            sub = tmp_path / "bad.csv"
            sub.write_text(
                "query_id,rank,video_id,frame_id,answer_text\nghost,1,V1,15,\neasy,1,V1,15,\n",
                encoding="utf-8",
            )
            res = _run_eval(sub, gt)
            assert res.returncode == 1
            assert "no ground truth" in res.stdout


class MatcherTests(unittest.TestCase):
    def test_exact_does_not_match_word_vs_digit(self) -> None:
        assert exact_answer_matches("two", ("2",)) is False

    def test_exact_still_normalizes_case_and_punct(self) -> None:
        assert exact_answer_matches(" Two. ", ("two",)) is True

    def test_provisional_matches_word_and_digit(self) -> None:
        assert provisional_answer_matches("two", ("2",)) is True

    def test_provisional_matches_vietnamese_number(self) -> None:
        assert provisional_answer_matches("hai", ("2",)) is True

    def test_provisional_folds_diacritics(self) -> None:
        assert provisional_answer_matches("mau xanh", ("màu xanh",)) is True

    def test_provisional_never_narrower_than_exact(self) -> None:
        # anything exact accepts, provisional must accept too
        assert provisional_answer_matches("red", ("red",)) is True

    def test_provisional_matcher_flag_prints_unofficial(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            gt = tmp_path / "gt.jsonl"
            gt.write_text(
                json.dumps(
                    {
                        "query_id": "q",
                        "type": "qa",
                        "video_id": "V1",
                        "ranges": [[10, 20]],
                        "answers": ["2"],
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            sub = tmp_path / "sub.csv"
            sub.write_text(
                "query_id,rank,video_id,frame_id,answer_text\nq,1,V1,15,two\n", encoding="utf-8"
            )
            res = _run_eval(sub, gt, "--matcher", "provisional")
            assert "UNOFFICIAL" in res.stdout
            assert "Mean Final Score: 1.0000" in res.stdout


class GroundTruthValidationTests(unittest.TestCase):
    def _write(self, tmp: Path, *lines: str) -> Path:
        gt = tmp / "gt.jsonl"
        gt.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return gt

    def test_duplicate_query_id_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            gt = self._write(
                Path(tmp),
                json.dumps({"query_id": "q", "type": "kis", "video_id": "V1", "ranges": [[1, 2]]}),
                json.dumps({"query_id": "q", "type": "kis", "video_id": "V2", "ranges": [[1, 2]]}),
            )
            with pytest.raises(ValueError, match="duplicate query_id"):
                GroundTruthStore.load(gt)

    def test_inverted_range_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            gt = self._write(
                Path(tmp),
                json.dumps(
                    {"query_id": "q", "type": "kis", "video_id": "V1", "ranges": [[20, 10]]}
                ),
            )
            with pytest.raises(ValueError, match="inverted"):
                GroundTruthStore.load(gt)

    def test_empty_ranges_raises(self) -> None:
        with TemporaryDirectory() as tmp:
            gt = self._write(
                Path(tmp),
                json.dumps({"query_id": "q", "type": "kis", "video_id": "V1", "ranges": []}),
            )
            with pytest.raises(ValueError, match="non-empty"):
                GroundTruthStore.load(gt)


if __name__ == "__main__":
    unittest.main()
