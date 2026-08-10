"""Coverage gate on the CLI packing path (R04).

``scripts/aic_pack_submission.py`` is the only path that has ever produced a
full 100-query pack, and it used to print a WARNING and ``return 0`` when
manifest queries had no answers. Everything above it — shell scripts, the
runbook's "exit code 0 means the pack is good" step, a tired operator — read
that as success, and under ``Force_Last`` uploading the short pack overwrites a
complete submission with an incomplete one.
"""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.aic_pack_submission import main  # noqa: E402


def _write_manifest(path: Path, query_ids: list[str], qtype: str = "kis") -> None:
    path.write_text(
        "\n".join(json.dumps({"query_id": q, "type": qtype}) for q in query_ids) + "\n",
        encoding="utf-8",
    )


def _write_ranked_csv(path: Path, query_ids: list[str], answer_text: str = "") -> None:
    lines = ["query_id,rank,video_id,frame_id,answer_text"]
    for query_id in query_ids:
        for rank in (1, 2):
            lines.append(f"{query_id},{rank},L01_V001,{rank * 10},{answer_text}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


class PackCoverageTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.manifest = self.tmp / "manifest.jsonl"
        self.ranked = self.tmp / "fused.csv"
        self.out_dir = self.tmp / "pack"

    def _run(self, *extra: str) -> int:
        argv = [
            "aic_pack_submission.py",
            str(self.ranked),
            "--manifest",
            str(self.manifest),
            "--out-dir",
            str(self.out_dir),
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

        self.assertEqual(self._run(), 0)
        self.assertEqual(
            sorted(p.name for p in (self.out_dir / "submission").iterdir()),
            ["query-101-kis.csv", "query-102-kis.csv"],
        )

    def test_incomplete_pack_fails_and_writes_nothing(self) -> None:
        _write_manifest(self.manifest, [f"q{i}" for i in range(101, 111)])
        _write_ranked_csv(self.ranked, ["q101", "q102"])

        self.assertEqual(self._run(), 2)
        self.assertFalse(self.out_dir.exists())

    def test_allow_partial_is_the_explicit_way_to_pack_a_subset(self) -> None:
        _write_manifest(self.manifest, [f"q{i}" for i in range(101, 111)])
        _write_ranked_csv(self.ranked, ["q101", "q102"])

        self.assertEqual(self._run("--allow-partial"), 0)
        self.assertEqual(len(list((self.out_dir / "submission").iterdir())), 2)

    def test_a_submitted_query_absent_from_the_manifest_still_fails(self) -> None:
        _write_manifest(self.manifest, ["q101"])
        _write_ranked_csv(self.ranked, ["q101", "q999"])

        self.assertEqual(self._run(), 2)
        self.assertFalse(self.out_dir.exists())

    def test_dry_run_writes_nothing_but_still_enforces_coverage(self) -> None:
        _write_manifest(self.manifest, ["q101", "q102"])
        _write_ranked_csv(self.ranked, ["q101"])

        self.assertEqual(self._run("--dry-run"), 2)
        self.assertFalse(self.out_dir.exists())

    def test_empty_qa_answers_are_refused(self) -> None:
        _write_manifest(self.manifest, ["q140"], qtype="qa")
        _write_ranked_csv(self.ranked, ["q140"], answer_text="")

        # A refusal, not a traceback: the operator needs the reason on one line.
        self.assertEqual(self._run(), 2)
        self.assertFalse((self.out_dir / "submission").exists())

    def test_a_query_id_with_no_official_number_is_refused(self) -> None:
        _write_manifest(self.manifest, ["alpha"])
        _write_ranked_csv(self.ranked, ["alpha"])

        self.assertEqual(self._run(), 2)
        self.assertFalse(self.out_dir.exists())

    def test_filled_qa_answers_pack_normally(self) -> None:
        _write_manifest(self.manifest, ["q140"], qtype="qa")
        _write_ranked_csv(self.ranked, ["q140"], answer_text="mau xanh")

        self.assertEqual(self._run(), 0)
        text = (self.out_dir / "submission" / "query-140-qa.csv").read_text(encoding="utf-8")
        self.assertIn("mau xanh", text)


if __name__ == "__main__":
    unittest.main()
