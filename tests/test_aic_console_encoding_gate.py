"""Gate: every argparse CLI must survive ``--help`` on a legacy-codepage console.

Windows console streams default to the OS legacy codepage (cp1252 on a
Vietnamese locale) unless ``PYTHONIOENCODING``/UTF-8 mode says otherwise. Our
CLIs carry Vietnamese docstrings, help strings and query text, so a plain
``print()`` — or argparse's own ``print_help()`` — dies with
``UnicodeEncodeError`` on the operator's machine while passing on any dev shell
that happens to have UTF-8 on. ``backend.aic.console.ensure_utf8_console`` fixes
this, but nothing enforced that a CLI calls it, so the bug kept reappearing:
``aic_trake.py`` (the CLI for one of the three official tasks, and the fallback
path when the UI dies), ``aic_fuse.py``, ``aic_apply_answers.py``,
``aic_frame_probe.py``, ``run_asr.py`` and ``run_objects.py`` were all found
broken this way, one at a time, by hand.

This gate reproduces the operator's console instead of approximating it: it
spawns each CLI's ``--help`` with stdio forced to cp1252 (strict) and asserts it
exits 0. The obvious cheaper check — "the source contains non-ASCII, so it must
call ensure_utf8_console" — is the wrong test: 26 modules have Vietnamese
*comments* without ever printing non-ASCII, so it would demand a no-op call in
two dozen files while still missing any CLI that prints Vietnamese loaded from
data. What matters is whether ``--help`` actually survives, so that is what runs.

cp1252 is a stdlib codec on every platform, so this gate is meaningful on Linux
CI too, not just Windows.

Scope: modules with both a ``__main__`` block and an ``ArgumentParser``. The
argparse requirement is a safety rail as much as a filter — it is what makes
``--help`` a no-op that parses and exits. Scripts without it (e.g.
``download_samples.py``) would run their actual workload on an unknown flag, so
they are deliberately excluded rather than probed.
"""

from __future__ import annotations

import os
import subprocess
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CLI_DIRS = ("scripts", "pipelines")

# A CLI whose --help cannot even import its dependencies is an environment gap
# (no cv2 on this box, no GPU stack), not an encoding regression. Skip those
# rather than fail, so the gate stays single-purpose and does not go red on a
# machine that simply lacks an optional pipeline dependency.
_ENV_GAP_MARKERS = ("ModuleNotFoundError", "ImportError")

_HELP_TIMEOUT_S = 120


def discover_clis() -> list[Path]:
    """Every module under scripts/ and pipelines/ exposing an argparse CLI."""
    found: list[Path] = []
    for directory in CLI_DIRS:
        for path in sorted((REPO_ROOT / directory).glob("*.py")):
            source = path.read_text(encoding="utf-8")
            if "__main__" in source and "ArgumentParser" in source:
                found.append(path)
    return found


def run_help_in_cp1252(path: Path) -> subprocess.CompletedProcess[bytes]:
    """Run ``<path> --help`` with stdout/stderr forced to strict cp1252."""
    env = dict(os.environ)
    env["PYTHONIOENCODING"] = "cp1252"  # strict: no errors= suffix, so it raises
    env["PYTHONUTF8"] = "0"  # defeat UTF-8 mode if the dev shell enabled it
    return subprocess.run(
        [sys.executable, str(path), "--help"],
        env=env,
        capture_output=True,
        timeout=_HELP_TIMEOUT_S,
        cwd=REPO_ROOT,
    )


class ConsoleEncodingGateTests(unittest.TestCase):
    def test_discovery_finds_the_known_offenders(self) -> None:
        """Guard the gate itself: a discovery bug would make it vacuously green."""
        names = {p.name for p in discover_clis()}
        self.assertGreater(len(names), 20, "CLI discovery collapsed; the gate would test nothing")
        for expected in (
            "aic_trake.py",  # official-task CLI, and the UI-down fallback path
            "aic_search.py",
            "aic_frame_probe.py",
            "run_asr.py",
            "build_aic_corpus.py",
        ):
            self.assertIn(expected, names)

    def test_discovery_excludes_scripts_without_argparse(self) -> None:
        """--help must be a no-op for everything probed, or the gate does real work."""
        names = {p.name for p in discover_clis()}
        self.assertNotIn("download_samples.py", names)
        self.assertNotIn("download_sample_videos.py", names)

    def test_help_survives_a_cp1252_console(self) -> None:
        clis = discover_clis()
        self.assertTrue(clis)
        for path in clis:
            rel = path.relative_to(REPO_ROOT).as_posix()
            with self.subTest(cli=rel):
                result = run_help_in_cp1252(path)
                stderr = result.stderr.decode("utf-8", "replace")

                if result.returncode == 0:
                    continue

                self.assertNotIn(
                    "UnicodeEncodeError",
                    stderr,
                    f"{rel} --help dies on a cp1252 console. Add "
                    f"ensure_utf8_console() from backend.aic.console right after "
                    f"the sys.path.insert line (see scripts/aic_search.py).\n"
                    f"{stderr[-600:]}",
                )
                if any(marker in stderr for marker in _ENV_GAP_MARKERS):
                    self.skipTest(f"{rel}: missing optional dependency, not an encoding fault")
                self.fail(f"{rel} --help exited {result.returncode}:\n{stderr[-600:]}")


if __name__ == "__main__":
    unittest.main()
