"""Absolute filesystem paths must not cross the submission API boundary."""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

from backend.config import settings
from backend.services import submission_service
from backend.services.submission_service import (
    SubmissionService,
    _logical_path,
    _redact_paths,
)


def _messages(result: dict) -> list[str]:
    messages = [
        error["message"]
        for error in result.get("errors", [])
        if isinstance(error, dict) and isinstance(error.get("message"), str)
    ]
    for warning in result.get("warnings", []):
        if isinstance(warning, str):
            messages.append(warning)
        elif isinstance(warning, dict) and isinstance(warning.get("message"), str):
            messages.append(warning["message"])
    return messages


def test_logical_path_reads_submission_root_at_call_time(monkeypatch, tmp_path: Path) -> None:
    first_root = tmp_path / "first"
    second_root = tmp_path / "second"
    first_root.mkdir()
    second_root.mkdir()
    target = second_root / "nested" / "answer.csv"

    monkeypatch.setattr(settings, "submission_dir", str(first_root))
    assert _logical_path(target) == "answer.csv"

    monkeypatch.setattr(settings, "submission_dir", str(second_root))
    assert _logical_path(target) == "nested/answer.csv"


def test_redact_paths_replaces_windows_and_posix_spellings(monkeypatch, tmp_path: Path) -> None:
    root = tmp_path / "submissions"
    root.mkdir()
    real_path = root / "nested" / "answer.csv"
    monkeypatch.setattr(settings, "submission_dir", str(root))
    result = {
        "valid": False,
        "errors": [{"message": f"File not found: {real_path}"}],
        "warnings": [f"Could not read {real_path.as_posix()}"],
    }

    redacted = _redact_paths(result, real_path)

    assert _messages(redacted) == [
        "File not found: nested/answer.csv",
        "Could not read nested/answer.csv",
    ]


def test_export_returns_logical_file_path(monkeypatch, tmp_path: Path) -> None:
    root = tmp_path / "submissions"
    root.mkdir()
    monkeypatch.setattr(settings, "submission_dir", str(root))
    connection = MagicMock()
    connection.execute.return_value.fetchall.return_value = [
        {
            "query_id": "q1",
            "query_text": "query",
            "selected_answer": json.dumps({"video_id": "v1", "frame_id": 7}),
            "confidence": 0.9,
        }
    ]
    monkeypatch.setattr(submission_service, "get_connection", lambda: connection)
    request = SimpleNamespace(
        adapter="generic_csv",
        batch_id="b1",
        output_path="nested/export.csv",
        include_confidence=True,
    )

    result, error = SubmissionService.export_submission(request)

    assert error is None
    assert result is not None
    assert result["file"] == "nested/export.csv"


def test_validate_redacts_all_absolute_paths(monkeypatch, tmp_path: Path) -> None:
    root = tmp_path / "submissions"
    root.mkdir()
    monkeypatch.setattr(settings, "submission_dir", str(root))

    def fake_validate(filepath: str, db_path: str | None = None) -> dict:
        del db_path
        real_path = Path(filepath)
        return {
            "valid": False,
            "errors": [{"message": f"File not found: {real_path}"}],
            "warnings": [f"parse warning for {real_path.as_posix()}"],
        }

    monkeypatch.setattr("scripts.validate_submission.validate_csv", fake_validate)
    request = SimpleNamespace(adapter="generic_csv", file="nested/missing.csv")

    result = SubmissionService.validate_submission(request, db_path="unused.db")

    for message in _messages(result):
        assert str(root) not in message
        assert root.as_posix() not in message
        assert re.search(r"[A-Za-z]:[\\/]", message) is None
        assert not message.startswith(("/", "\\"))
        assert "nested/missing.csv" in message
