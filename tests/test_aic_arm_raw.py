"""Provenance helpers for versioned retrieval/OCR benchmark runs."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.aic_arm_raw import directory_identity
from scripts.aic_eval_common import git_blob_sha256


def test_directory_identity_is_order_stable_and_byte_sensitive(tmp_path: Path) -> None:
    first = tmp_path / "tree-a"
    second = tmp_path / "tree-b"
    first.mkdir()
    second.mkdir()
    (first / "b.json").write_text("two", encoding="utf-8")
    (first / "a.json").write_text("one", encoding="utf-8")
    (second / "a.json").write_text("one", encoding="utf-8")
    (second / "b.json").write_text("two", encoding="utf-8")

    identity_a = directory_identity(first)
    identity_b = directory_identity(second)

    assert identity_a["files"] == identity_b["files"] == 2
    assert identity_a["tree_sha256"] == identity_b["tree_sha256"]
    (second / "b.json").write_text("changed", encoding="utf-8")
    assert directory_identity(second)["tree_sha256"] != identity_a["tree_sha256"]


def test_directory_identity_refuses_a_missing_input(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="input directory is missing"):
        directory_identity(tmp_path / "missing")


def test_external_input_has_no_repository_blob_instead_of_crashing(tmp_path: Path) -> None:
    external = tmp_path / "external.json"
    external.write_text("read-only input", encoding="utf-8")

    assert git_blob_sha256(external) is None
