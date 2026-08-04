"""aic_search fails closed on malformed/uncovered queries (P1-08).

Uses an all-malformed queries file so the CLI never reaches the CLIP encoder
(no weight download), yet still exercises the coverage gate: problems are
collected, reported, and the process exits nonzero.
"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from backend.aic.corpus import Corpus, CorpusRow, save_corpus

REPO_ROOT = Path(__file__).resolve().parent.parent
SEARCH_CLI = REPO_ROOT / "scripts" / "aic_search.py"


class SearchCoverageGateTests(unittest.TestCase):
    def _setup(self, tmp: Path) -> tuple[Path, Path, Path]:
        corpus_dir = tmp / "corpus"
        rows = [CorpusRow(row=0, video_id="V1", n=1, frame_idx=100, pts_time=0.0, shot_id=0)]
        save_corpus(Corpus(features=np.zeros((1, 512), dtype=np.float32), rows=rows), corpus_dir)
        media_dir = tmp / "media"
        media_dir.mkdir()
        return corpus_dir, media_dir, tmp / "out.csv"

    def _run(self, tmp: Path, queries: list[dict]) -> subprocess.CompletedProcess:
        corpus_dir, media_dir, out = self._setup(tmp)
        qfile = tmp / "queries.jsonl"
        qfile.write_text("\n".join(json.dumps(q) for q in queries) + "\n", encoding="utf-8")
        return subprocess.run(
            [
                sys.executable,
                str(SEARCH_CLI),
                "--queries-file",
                str(qfile),
                "--corpus-dir",
                str(corpus_dir),
                "--media-dir",
                str(media_dir),
                "-o",
                str(out),
            ],
            capture_output=True,
            text=True,
        )

    def test_all_malformed_exits_nonzero(self) -> None:
        with TemporaryDirectory() as tmp:
            res = self._run(
                Path(tmp),
                [{"query_en": "no id here"}, {"id": "q2"}],  # missing id / empty text
            )
            assert res.returncode == 1, res.stdout + res.stderr
            assert "coverage: 0/2" in res.stdout
            assert "FAIL" in res.stdout

    def test_failed_coverage_writes_no_submission(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            res = self._run(
                tmp_path,
                [{"query_en": "missing id"}, {"id": "q2"}],
            )
            assert res.returncode == 1
            assert not (tmp_path / "out.csv").exists()

    def test_unsupported_type_is_a_problem(self) -> None:
        with TemporaryDirectory() as tmp:
            res = self._run(
                Path(tmp),
                [{"id": "t1", "query_en": "x", "type": "trake"}],
            )
            assert res.returncode == 1
            assert "unsupported type" in res.stdout


if __name__ == "__main__":
    unittest.main()
