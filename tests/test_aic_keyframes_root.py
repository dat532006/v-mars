"""Where the keyframe archive is allowed to live.

``KEYFRAMES_ROOT`` used to be a hardcoded relative ``data/keyframes`` with no
env var and no flag. The archive is ~200 GB and never lives inside a checkout,
so on any real machine the parity gate could only ever return BLOCKED — and it
did, on a machine that had 26 GB of BTC keyframe zips sitting on D:. The gate
was not measuring parity; it was measuring the constant.

``AIC_VIDEO_DIR`` already solved this for the videos. These tests hold the
keyframe side to the same contract: explicit argument > env > repo default,
resolved per call so a runbook or a test can redirect it without a reimport.
"""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from backend.aic.keyframes import (  # noqa: E402
    KEYFRAME_DIR_ENV,
    KEYFRAMES_ROOT,
    keyframe_file,
    keyframes_root,
)


class KeyframesRootTests(unittest.TestCase):
    def test_default_is_the_repo_relative_path(self) -> None:
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(KEYFRAME_DIR_ENV, None)
            self.assertEqual(keyframes_root(), KEYFRAMES_ROOT)

    def test_env_var_overrides_the_default(self) -> None:
        with mock.patch.dict(os.environ, {KEYFRAME_DIR_ENV: r"D:\aic_keyframes\keyframes"}):
            self.assertEqual(keyframes_root(), Path(r"D:\aic_keyframes\keyframes"))

    def test_explicit_argument_beats_the_env_var(self) -> None:
        with mock.patch.dict(os.environ, {KEYFRAME_DIR_ENV: r"D:\wrong"}):
            self.assertEqual(keyframes_root("/right"), Path("/right"))

    def test_blank_env_var_falls_back(self) -> None:
        """An exported-but-empty variable must not resolve to the cwd."""
        with mock.patch.dict(os.environ, {KEYFRAME_DIR_ENV: "   "}):
            self.assertEqual(keyframes_root(), KEYFRAMES_ROOT)

    def test_resolved_per_call_not_bound_at_import(self) -> None:
        with mock.patch.dict(os.environ, {KEYFRAME_DIR_ENV: "/first"}):
            first = keyframes_root()
        with mock.patch.dict(os.environ, {KEYFRAME_DIR_ENV: "/second"}):
            second = keyframes_root()
        self.assertNotEqual(first, second)


class KeyframeFileUsesTheRootTests(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile

        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        video = self.root / "L27_V014"
        video.mkdir()
        (video / "050.jpg").write_bytes(b"not really a jpeg")
        self.addCleanup(self._tmp.cleanup)

    def test_finds_the_image_through_the_env_var(self) -> None:
        with mock.patch.dict(os.environ, {KEYFRAME_DIR_ENV: str(self.root)}):
            found = keyframe_file("L27_V014", 50)
        self.assertIsNotNone(found)
        self.assertEqual(found.name, "050.jpg")

    def test_missing_ordinal_is_none_not_an_error(self) -> None:
        with mock.patch.dict(os.environ, {KEYFRAME_DIR_ENV: str(self.root)}):
            self.assertIsNone(keyframe_file("L27_V014", 999))

    def test_traversal_out_of_the_root_is_refused(self) -> None:
        """The root is redirectable now, so the escape check has to still hold."""
        with mock.patch.dict(os.environ, {KEYFRAME_DIR_ENV: str(self.root)}):
            self.assertIsNone(keyframe_file("../../etc", 1))


if __name__ == "__main__":
    unittest.main()
