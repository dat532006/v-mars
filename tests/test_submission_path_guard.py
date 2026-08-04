"""Path-traversal guards on the submission export/validate endpoints (NEW-1/2).

Two layers are asserted independently:
- the pydantic request models reject ``..`` / absolute paths up front, and
- ``submission_service._resolve_under`` contains any path under the configured
  submission root so a value that slips past the model still cannot escape.

Critically: a rejected export must create **no** directory on disk — the old
code ran ``mkdir(parents=True)`` unconditionally before any validation.
"""

from __future__ import annotations

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from backend.services.submission_service import SubmissionService, _resolve_under


class ResolveUnderTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self.root = Path(self._tmp.name) / "submissions"
        self.root.mkdir()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_plain_relative_path_ok(self) -> None:
        resolved = _resolve_under(self.root, "sub_001.csv")
        assert resolved is not None
        assert resolved == (self.root / "sub_001.csv").resolve()

    def test_nested_relative_path_ok(self) -> None:
        resolved = _resolve_under(self.root, "batch/sub_001.csv")
        assert resolved is not None
        assert resolved.parent == (self.root / "batch").resolve()

    def test_dotdot_traversal_rejected(self) -> None:
        assert _resolve_under(self.root, "../../etc/evil.csv") is None

    def test_deep_dotdot_traversal_rejected(self) -> None:
        assert _resolve_under(self.root, "../" * 12 + "tmp/pwned/evil.csv") is None

    def test_absolute_posix_path_rejected(self) -> None:
        assert _resolve_under(self.root, "/etc/passwd") is None

    def test_absolute_windows_path_rejected(self) -> None:
        # On non-Windows this is treated as a relative name, but it must still
        # resolve *inside* root (never escape); on Windows it is absolute-elsewhere.
        resolved = _resolve_under(self.root, r"C:\Windows\System32\evil.csv")
        if resolved is not None:
            assert resolved.is_relative_to(self.root.resolve())


class ModelValidatorTests(unittest.TestCase):
    def test_export_model_rejects_dotdot(self) -> None:
        from pydantic import ValidationError

        from backend.api.models import SubmissionExportRequest

        with pytest.raises(ValidationError):
            SubmissionExportRequest(batch_id="b1", output_path="../../evil.csv")

    def test_export_model_rejects_absolute(self) -> None:
        from pydantic import ValidationError

        from backend.api.models import SubmissionExportRequest

        with pytest.raises(ValidationError):
            SubmissionExportRequest(batch_id="b1", output_path="/etc/evil.csv")

    def test_export_model_accepts_plain_name(self) -> None:
        from backend.api.models import SubmissionExportRequest

        req = SubmissionExportRequest(batch_id="b1", output_path="sub.csv")
        assert req.output_path == "sub.csv"

    def test_validate_model_rejects_dotdot(self) -> None:
        from pydantic import ValidationError

        from backend.api.models import SubmissionValidateRequest

        with pytest.raises(ValidationError):
            SubmissionValidateRequest(file="../../secret.txt")


class ExportNoDirCreatedTests(unittest.TestCase):
    """A rejected export path must not create any directory (mkdir-before-check bug)."""

    class _Req:
        # Bypasses the pydantic layer on purpose, to prove the service's own
        # guard holds even if a bad value reaches it directly.
        adapter = "generic_csv"
        batch_id = "b1"
        output_path = "../../pwned/evil.csv"
        include_confidence = True

    def test_rejected_export_creates_no_directory(self) -> None:
        with TemporaryDirectory() as tmp:
            from backend import config

            marker = Path(tmp) / "submissions"
            marker.mkdir()
            escaped = Path(tmp) / "pwned"

            original = config.settings.submission_dir
            config.settings.submission_dir = str(marker)
            try:
                data, error = SubmissionService.export_submission(self._Req())
            finally:
                config.settings.submission_dir = original

            assert data is None
            assert error is not None and "Invalid output_path" in error
            assert not escaped.exists()


if __name__ == "__main__":
    unittest.main()
