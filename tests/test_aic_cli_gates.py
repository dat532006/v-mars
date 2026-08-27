"""CLI-level gates for F3 (``--only-type``) and F4 (``--query-embedding-file`` + ``--translate``).

Both fixes shipped in commit ``8b6e101`` verified only by running the commands
by hand. An independent review (see
``docs/Reports/Round1/_archive/Plan50Query_Codex_Review_Verification.md``, finding F-08) found
no automated coverage for either, meaning both could regress silently while the
full suite stayed green. These tests exercise the real argument parsers through
a subprocess, so they fail if the flag is dropped or its semantics drift.

The two properties that matter are not "the flag exists":

* ``--only-type`` must filter **before** validation. If it merely dropped
  unwanted types from the output, a half-annotated TRAKE row would still abort a
  Q&A-only run -- which is exactly the workflow the flag exists to enable.
* ``--translate`` must be refused **before** anything is loaded. Ignoring it
  silently would hand the operator untranslated text; honouring it would load
  the NMT model, the one cost ``--query-embedding-file`` exists to avoid.
"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

REPO_ROOT = Path(__file__).resolve().parent.parent
MAKE_GT_CLI = REPO_ROOT / "scripts" / "aic_make_gt.py"
SEARCH_CLI = REPO_ROOT / "scripts" / "aic_search.py"

VIDEO_ID = "L21_V001"


def _map_dir(tmp: Path) -> Path:
    """A one-video map-keyframes dir: 30 fps, one keyframe per second."""
    out = tmp / "map"
    out.mkdir()
    lines = ["n,pts_time,fps,frame_idx"]
    lines += [f"{i + 1},{float(i)},30.0,{i * 30}" for i in range(60)]
    (out / f"{VIDEO_ID}.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def _qa_row(qid: str, t: float = 2.0) -> dict:
    return {
        "query_id": qid,
        "type": "qa",
        "video_id": VIDEO_ID,
        "t": t,
        "w": 2.0,
        "answers": ["06:44:26"],
    }


def _trake_row(qid: str, times: list[float | None]) -> dict:
    return {
        "query_id": qid,
        "type": "trake",
        "video_id": VIDEO_ID,
        "events": [{"t": t, "w_frames": 4} for t in times],
    }


def _write_jsonl(path: Path, rows: list[dict]) -> Path:
    path.write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8"
    )
    return path


def _run_make_gt(ts: Path, out: Path, map_dir: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [
            sys.executable,
            str(MAKE_GT_CLI),
            str(ts),
            "-o",
            str(out),
            "--map-dir",
            str(map_dir),
            *extra,
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=REPO_ROOT,
    )


def _entries(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


class OnlyTypeFilterTests(unittest.TestCase):
    """F3: one timestamp file must be able to produce a per-type GT."""

    def test_emits_only_the_requested_type(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            md = _map_dir(tmp_path)
            ts = _write_jsonl(
                tmp_path / "ts.jsonl",
                [_qa_row("q1"), _qa_row("q2", 3.0), _trake_row("q51", [5.0, 10.0, 15.0])],
            )
            out = tmp_path / "gt_qa.jsonl"
            proc = _run_make_gt(ts, out, md, "--only-type", "qa")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            got = _entries(out)
            self.assertEqual([e["query_id"] for e in got], ["q1", "q2"])
            self.assertTrue(all(e["type"] == "qa" for e in got))

    def test_filters_before_validation_not_after(self) -> None:
        """The property the flag exists for.

        A TRAKE row still awaiting annotation (``t: null``) must not be able to
        abort a Q&A-only run. If filtering happened after validation, the run
        below would fail and per-type GT would be impossible until every row of
        every type was finished.
        """
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            md = _map_dir(tmp_path)
            ts = _write_jsonl(
                tmp_path / "ts.jsonl",
                [_qa_row("q1"), _trake_row("q51", [5.0, None, 15.0])],
            )

            unfiltered = _run_make_gt(ts, tmp_path / "all.jsonl", md)
            self.assertEqual(
                unfiltered.returncode, 1, "the broken TRAKE row must fail an unfiltered run"
            )
            self.assertIn("no output written", unfiltered.stdout)

            out = tmp_path / "gt_qa.jsonl"
            filtered = _run_make_gt(ts, out, md, "--only-type", "qa")
            self.assertEqual(filtered.returncode, 0, filtered.stdout + filtered.stderr)
            self.assertEqual([e["query_id"] for e in _entries(out)], ["q1"])

    def test_per_type_counts_sum_to_the_unfiltered_run(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            md = _map_dir(tmp_path)
            rows = [
                _qa_row("q1"),
                _qa_row("q2", 3.0),
                _trake_row("q51", [5.0, 10.0, 15.0]),
                _trake_row("q52", [6.0, 11.0, 16.0]),
            ]
            ts = _write_jsonl(tmp_path / "ts.jsonl", rows)

            counts = {}
            for label, extra in (
                ("qa", ("--only-type", "qa")),
                ("trake", ("--only-type", "trake")),
                ("all", ()),
            ):
                out = tmp_path / f"gt_{label}.jsonl"
                proc = _run_make_gt(ts, out, md, *extra)
                self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
                counts[label] = len(_entries(out))

            self.assertEqual(counts["qa"], 2)
            self.assertEqual(counts["trake"], 2)
            self.assertEqual(counts["qa"] + counts["trake"], counts["all"])

    def test_duplicate_ids_still_rejected_within_the_filtered_type(self) -> None:
        """Filtering early must not also skip the duplicate-id check."""
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            md = _map_dir(tmp_path)
            ts = _write_jsonl(tmp_path / "ts.jsonl", [_qa_row("q1"), _qa_row("q1", 4.0)])
            proc = _run_make_gt(ts, tmp_path / "gt.jsonl", md, "--only-type", "qa")
            self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
            self.assertIn("duplicate query_id", proc.stdout)


class TranslateWithPrecomputedVectorsTests(unittest.TestCase):
    """F4: --translate alongside --query-embedding-file must be refused early."""

    def test_exits_two_before_loading_corpus_or_nmt(self) -> None:
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            queries = _write_jsonl(
                tmp_path / "q.jsonl", [{"id": "q1", "query_en": "a news studio", "type": "kis"}]
            )
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SEARCH_CLI),
                    "--queries-file",
                    str(queries),
                    "--query-embedding-file",
                    str(tmp_path / "vectors"),
                    "--translate",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                cwd=REPO_ROOT,
            )
            self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
            self.assertIn("--translate", proc.stderr)

            # The point of the guard is the cost it avoids: nothing may be loaded
            # before it fires. The corpus banner is printed after the guard, so
            # its absence is the proof.
            combined = proc.stdout + proc.stderr
            self.assertNotIn("loading corpus", combined)

    def test_precomputed_vectors_without_translate_gets_past_the_guard(self) -> None:
        """Control: the guard must fire on the flag pair, not on the artifact flag alone."""
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            queries = _write_jsonl(
                tmp_path / "q.jsonl", [{"id": "q1", "query_en": "a news studio", "type": "kis"}]
            )
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SEARCH_CLI),
                    "--queries-file",
                    str(queries),
                    "--query-embedding-file",
                    str(tmp_path / "vectors"),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                cwd=REPO_ROOT,
            )
            # It still fails (the vector artifact is not real), but *not* at the
            # argument parser -- so exit 2 here would mean the guard over-fired.
            self.assertNotEqual(proc.returncode, 2, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
