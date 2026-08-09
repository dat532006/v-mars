from __future__ import annotations

import csv
from pathlib import Path

import pytest

from backend.aic.atomic_io import atomic_write_text


def _temp_files(parent: Path, destination: Path) -> list[Path]:
    return list(parent.glob(f".{destination.name}.*"))


def test_atomic_write_replaces_destination(tmp_path: Path) -> None:
    destination = tmp_path / "artifact.txt"
    destination.write_text("old", encoding="utf-8")

    with atomic_write_text(destination) as handle:
        handle.write("new")

    assert destination.read_text(encoding="utf-8") == "new"
    assert _temp_files(tmp_path, destination) == []


def test_atomic_write_exception_creates_no_destination(tmp_path: Path) -> None:
    destination = tmp_path / "artifact.txt"

    with pytest.raises(RuntimeError, match="write failed"):
        with atomic_write_text(destination) as handle:
            handle.write("partial")
            raise RuntimeError("write failed")

    assert not destination.exists()
    assert _temp_files(tmp_path, destination) == []


def test_atomic_write_exception_preserves_existing_destination(tmp_path: Path) -> None:
    destination = tmp_path / "artifact.txt"
    destination.write_text("old", encoding="utf-8")

    with pytest.raises(RuntimeError, match="write failed"):
        with atomic_write_text(destination) as handle:
            handle.write("partial")
            raise RuntimeError("write failed")

    assert destination.read_text(encoding="utf-8") == "old"
    assert _temp_files(tmp_path, destination) == []


def test_atomic_write_creates_parent_directory(tmp_path: Path) -> None:
    destination = tmp_path / "nested" / "artifact.txt"

    with atomic_write_text(destination) as handle:
        handle.write("content")

    assert destination.read_text(encoding="utf-8") == "content"


def test_atomic_write_csv_has_no_doubled_carriage_returns(tmp_path: Path) -> None:
    destination = tmp_path / "artifact.csv"

    with atomic_write_text(destination) as handle:
        writer = csv.writer(handle)
        writer.writerow(["query_id", "rank"])
        writer.writerow(["q1", 1])

    raw = destination.read_bytes()
    assert b"\r\r\n" not in raw
    assert raw.count(b"\r\n") == 2
