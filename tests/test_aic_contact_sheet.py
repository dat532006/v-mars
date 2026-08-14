"""The contact sheet's CLI, and the callers that generate calls into it.

These exist because of a specific failure: ``scripts/aic_gt_blind.py`` writes
``probe_commands.txt``, the file an annotator is told to run to see the 321
pooled entry points, and 273 of those lines called ``--center-frame``/
``--radius`` -- flags ``aic_contact_sheet.py`` never defined. Every one exited 2
in argparse. The B7 protocol document costed the round at "321 contact sheets, a
morning's work" without anyone having successfully rendered one.

A generated command line is an interface between two files, and nothing was
checking it. That is what the first test here does.
"""

from __future__ import annotations

import importlib.util
import shlex
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

_SPEC = importlib.util.spec_from_file_location(
    "aic_contact_sheet", REPO_ROOT / "scripts" / "aic_contact_sheet.py"
)
assert _SPEC and _SPEC.loader
contact_sheet = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(contact_sheet)

PROBE_COMMANDS = REPO_ROOT / "runs" / "blind_r1" / "probe_commands.txt"


class GeneratedCommandsParseTests(unittest.TestCase):
    """Every command another tool writes must be one this tool accepts."""

    @unittest.skipUnless(PROBE_COMMANDS.exists(), "blind r1 round not present")
    def test_every_sealed_probe_command_parses(self) -> None:
        parser = contact_sheet.build_parser()
        lines = [
            line.strip()
            for line in PROBE_COMMANDS.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        self.assertTrue(lines, "probe_commands.txt is empty")
        for line in lines:
            argv = shlex.split(line)
            # drop "python scripts/aic_contact_sheet.py"
            self.assertEqual(Path(argv[1]).name, "aic_contact_sheet.py", line)
            with self.subTest(command=line):
                args = parser.parse_args(argv[2:])
                self.assertTrue(args.out)
                self.assertTrue(args.video_id)


class CentreWindowTests(unittest.TestCase):
    def test_window_is_symmetric_in_frames(self) -> None:
        start, end = contact_sheet.centre_window(1000, 15, 25.0)
        self.assertAlmostEqual(start, 985 / 25.0)
        self.assertAlmostEqual(end, 1015 / 25.0)

    def test_window_clamps_at_the_start_of_the_video(self) -> None:
        """A candidate near frame 0 must not ask for a negative timestamp."""
        start, end = contact_sheet.centre_window(5, 15, 25.0)
        self.assertEqual(start, 0.0)
        self.assertAlmostEqual(end, 20 / 25.0)

    def test_zero_fps_is_refused_not_divided_by(self) -> None:
        with self.assertRaises(contact_sheet.FrameProbeError):
            contact_sheet.centre_window(1000, 15, 0.0)

    def test_plan_indices_covers_the_requested_window(self) -> None:
        """The tiles must span the window, endpoints included."""
        start, end = contact_sheet.centre_window(1000, 15, 25.0)
        idx = contact_sheet.plan_indices(25.0, 10_000, start, end, 24)
        self.assertEqual(idx[0], 985)
        self.assertEqual(idx[-1], 1015)


if __name__ == "__main__":
    unittest.main()
