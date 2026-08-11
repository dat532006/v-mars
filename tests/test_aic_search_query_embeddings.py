"""``aic_search --query-embedding-file`` (Plan4GB U6): search with no text tower loaded.

The producer half (``scripts/aic_precompute_queries.py``,
``backend/aic/query_embeddings.py``) already existed; this is the consumer
flag that lets a 4 GB machine run a real submission from cached vectors
instead of loading SigLIP2-so400m. Two layers of proof:

* in-process: ``run_query_from_vector`` returns the exact same slots as
  ``run_query`` when fed the vector that encoder would have produced --
  bypassing the tower changes nothing about the retrieval math.
* CLI subprocess: fail-closed on every integrity gate the artifact carries
  (space mismatch, uncovered query, edited source file), and the happy path
  never prints an "encoder=" line -- proof no tower was built.
"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from backend.aic.corpus import Corpus, CorpusRow, load_corpus, save_corpus
from backend.aic.densify import MAPPED_ONLY_DENSITY_PLAN, NeighborSpans
from backend.aic.media_info import MediaInfoStore
from backend.aic.query_embeddings import save_query_embeddings, sha256_file
from backend.aic.service import run_query, run_query_from_vector

REPO_ROOT = Path(__file__).resolve().parent.parent
SEARCH_CLI = REPO_ROOT / "scripts" / "aic_search.py"

CORPUS_EMBED_SPACE = "openai-clip-vit-b32"  # load_corpus's fallback for a "" meta value


class _StubEncoder:
    embed_space = CORPUS_EMBED_SPACE
    handles_vietnamese = True

    def encode_one(self, text: str) -> np.ndarray:
        return np.array([1.0, 0.0], dtype=np.float32)


def _tiny_corpus_dir(tmp_path: Path) -> Path:
    rows = [
        CorpusRow(
            row=i,
            video_id="L21_V001",
            n=i + 1,
            frame_idx=1000 + i * 25,
            pts_time=float(i),
            shot_id=i // 3,
        )
        for i in range(30)
    ]
    features = np.zeros((len(rows), 2), dtype=np.float32)
    features[:, 0] = np.linspace(1.0, 0.5, len(rows))
    out = tmp_path / "corpus"
    save_corpus(Corpus(features=features, rows=rows), out)
    return out


class RunQueryFromVectorParityTests(unittest.TestCase):
    """In-process: bypassing the tower must not change the retrieval output."""

    def test_matches_run_query_given_the_same_vector(self) -> None:
        with TemporaryDirectory() as tmp:
            corpus = load_corpus(_tiny_corpus_dir(Path(tmp)))
            spans = NeighborSpans.from_corpus(corpus)
            media = MediaInfoStore({})
            stub = _StubEncoder()
            text = "a news anchor in a studio"

            via_encoder = run_query(
                "q1", text, stub, corpus, media, spans, MAPPED_ONLY_DENSITY_PLAN, lexical_text=text
            )
            via_vector = run_query_from_vector(
                stub.encode_one(text),
                corpus,
                media,
                spans,
                MAPPED_ONLY_DENSITY_PLAN,
                lexical_text=text,
            )

            self.assertEqual(via_encoder, via_vector)


class QueryEmbeddingFileCliTests(unittest.TestCase):
    def _setup(self, tmp: Path, *, ids: list[str]) -> tuple[Path, Path, Path]:
        corpus_dir = _tiny_corpus_dir(tmp)
        media_dir = tmp / "media"
        media_dir.mkdir()
        queries_path = tmp / "queries.jsonl"
        queries_path.write_text(
            "\n".join(json.dumps({"id": q, "query_en": f"query {q}"}) for q in ids) + "\n",
            encoding="utf-8",
        )
        return corpus_dir, media_dir, queries_path

    def _artifact(
        self,
        tmp: Path,
        queries_path: Path,
        ids: list[str],
        *,
        embed_space: str = CORPUS_EMBED_SPACE,
        cover_ids: list[str] | None = None,
        source_sha256: str | None = None,
    ) -> Path:
        cover_ids = ids if cover_ids is None else cover_ids
        rng = np.random.default_rng(0)
        vectors = rng.normal(size=(len(cover_ids), 2)).astype(np.float32)
        vectors = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
        out = tmp / "artifact"
        save_query_embeddings(
            out,
            cover_ids,
            vectors,
            embed_space=embed_space,
            model_name="stub-tower",
            source_file=str(queries_path),
            source_sha256=(sha256_file(queries_path) if source_sha256 is None else source_sha256),
        )
        return out

    def _run(self, tmp: Path, corpus_dir: Path, media_dir: Path, extra_args: list[str]):
        out = tmp / "out.csv"
        return subprocess.run(
            [
                sys.executable,
                str(SEARCH_CLI),
                "--corpus-dir",
                str(corpus_dir),
                "--media-dir",
                str(media_dir),
                "-o",
                str(out),
                *extra_args,
            ],
            capture_output=True,
            text=True,
        ), out

    def test_happy_path_writes_submission_with_no_encoder_loaded(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ids = ["q1", "q2"]
            corpus_dir, media_dir, queries_path = self._setup(tmp_path, ids=ids)
            artifact_dir = self._artifact(tmp_path, queries_path, ids)

            res, out = self._run(
                tmp_path,
                corpus_dir,
                media_dir,
                ["--queries-file", str(queries_path), "--query-embedding-file", str(artifact_dir)],
            )

            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("NO text tower loaded", res.stdout)
            self.assertNotIn("[aic_search] encoder=", res.stdout)
            self.assertTrue(out.exists())
            rows = out.read_text(encoding="utf-8").strip().splitlines()[1:]  # skip header
            covered_ids = {row.split(",")[0] for row in rows}
            self.assertEqual(covered_ids, set(ids))

    def test_accepts_the_npy_file_path_directly(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ids = ["q1"]
            corpus_dir, media_dir, queries_path = self._setup(tmp_path, ids=ids)
            artifact_dir = self._artifact(tmp_path, queries_path, ids)

            res, out = self._run(
                tmp_path,
                corpus_dir,
                media_dir,
                [
                    "--queries-file",
                    str(queries_path),
                    "--query-embedding-file",
                    str(artifact_dir / "query_embeddings.npy"),
                ],
            )

            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertTrue(out.exists())

    def test_space_mismatch_is_rejected(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ids = ["q1"]
            corpus_dir, media_dir, queries_path = self._setup(tmp_path, ids=ids)
            artifact_dir = self._artifact(
                tmp_path, queries_path, ids, embed_space="siglip2-so400m-patch14-384"
            )

            res, out = self._run(
                tmp_path,
                corpus_dir,
                media_dir,
                ["--queries-file", str(queries_path), "--query-embedding-file", str(artifact_dir)],
            )

            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("rejected", res.stdout)
            self.assertFalse(out.exists())

    def test_uncovered_query_is_rejected(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ids = ["q1", "q2"]
            corpus_dir, media_dir, queries_path = self._setup(tmp_path, ids=ids)
            # Artifact only has q1 -- q2 is uncovered.
            artifact_dir = self._artifact(tmp_path, queries_path, ids, cover_ids=["q1"])

            res, out = self._run(
                tmp_path,
                corpus_dir,
                media_dir,
                ["--queries-file", str(queries_path), "--query-embedding-file", str(artifact_dir)],
            )

            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("no precomputed embedding", res.stdout)
            self.assertFalse(out.exists())

    def test_edited_queries_file_is_rejected(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ids = ["q1"]
            corpus_dir, media_dir, queries_path = self._setup(tmp_path, ids=ids)
            artifact_dir = self._artifact(tmp_path, queries_path, ids)
            # Edit the queries file after the artifact was built against it.
            queries_path.write_text(
                json.dumps({"id": "q1", "query_en": "a completely different query"}) + "\n",
                encoding="utf-8",
            )

            res, out = self._run(
                tmp_path,
                corpus_dir,
                media_dir,
                ["--queries-file", str(queries_path), "--query-embedding-file", str(artifact_dir)],
            )

            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("does not match the file", res.stdout)
            self.assertFalse(out.exists())

    def test_ad_hoc_query_string_is_rejected(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ids = ["q1"]
            corpus_dir, media_dir, queries_path = self._setup(tmp_path, ids=ids)
            artifact_dir = self._artifact(tmp_path, queries_path, ids)

            res = subprocess.run(
                [
                    sys.executable,
                    str(SEARCH_CLI),
                    "a news anchor",
                    "--corpus-dir",
                    str(corpus_dir),
                    "--media-dir",
                    str(media_dir),
                    "--queries-file",
                    str(queries_path),
                    "--query-embedding-file",
                    str(artifact_dir),
                ],
                capture_output=True,
                text=True,
            )

            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertIn("batch mode only", res.stderr)

    def test_missing_queries_file_is_rejected(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            ids = ["q1"]
            corpus_dir, media_dir, queries_path = self._setup(tmp_path, ids=ids)
            artifact_dir = self._artifact(tmp_path, queries_path, ids)

            res = subprocess.run(
                [
                    sys.executable,
                    str(SEARCH_CLI),
                    "a news anchor",
                    "--corpus-dir",
                    str(corpus_dir),
                    "--media-dir",
                    str(media_dir),
                    "--query-embedding-file",
                    str(artifact_dir),
                ],
                capture_output=True,
                text=True,
            )

            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertIn("requires --queries-file", res.stderr)


if __name__ == "__main__":
    unittest.main()
