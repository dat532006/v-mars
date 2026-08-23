from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.aic.query_manifest import (
    build_query_manifest,
    parse_n_events_overrides,
    write_query_manifest,
)

ROUND1_DIR = Path("docs/De_Thi/SOTUYEN1-bo-de-thi")
ROUND1_MANIFEST = Path("data/eval/manifest_r1.jsonl")


def _write(path: Path, text: str = "Nội dung truy vấn") -> None:
    path.write_text(text, encoding="utf-8")


def test_builds_dynamic_manifest_and_preserves_filename_types(tmp_path: Path) -> None:
    source = tmp_path / "queries"
    source.mkdir()
    _write(source / "query-round-1-kis.txt")
    _write(source / "query-round-2-qa.txt")
    _write(source / "query-round-3-trake.txt", "Mở đầu. E1 cảnh một. E2 cảnh hai.")

    rows = build_query_manifest(source)

    assert [row["type"] for row in rows] == ["kis", "qa", "trake"]
    trake = rows[2]
    assert trake["observed_n_events"] == 2
    assert trake["n_events"] is None
    assert trake["n_events_status"] == "unresolved"
    assert len({row["source_package_sha256"] for row in rows}) == 1


def test_human_override_resolves_only_the_named_trake_query(tmp_path: Path) -> None:
    _write(tmp_path / "query-p2-1-trake.txt", "Bối cảnh. E1 một. E2 hai. E3 ba.")

    rows = build_query_manifest(
        tmp_path,
        n_events_overrides={"query-p2-1-trake": 4},
        context_event_query_ids={"query-p2-1-trake"},
    )

    assert rows[0]["observed_n_events"] == 3
    assert rows[0]["n_events"] == 4
    assert rows[0]["n_events_status"] == "resolved"
    assert rows[0]["context_is_event"] is True


def test_context_event_decision_requires_context_and_matching_width(tmp_path: Path) -> None:
    path = tmp_path / "query-p2-1-trake.txt"
    _write(path, "E1 một. E2 hai. E3 ba.")
    with pytest.raises(ValueError, match="requires non-empty text before E1"):
        build_query_manifest(tmp_path, context_event_query_ids={path.stem})

    _write(path, "Bối cảnh. E1 một. E2 hai. E3 ba.")
    with pytest.raises(ValueError, match="conflicts with context"):
        build_query_manifest(
            tmp_path,
            n_events_overrides={path.stem: 3},
            context_event_query_ids={path.stem},
        )


@pytest.mark.parametrize(
    ("filename", "message"),
    [
        ("bad.txt", "malformed query filename"),
        ("query-p1-1-other.txt", "malformed query filename"),
    ],
)
def test_malformed_filename_is_a_hard_error(tmp_path: Path, filename: str, message: str) -> None:
    _write(tmp_path / filename)
    with pytest.raises(ValueError, match=message):
        build_query_manifest(tmp_path)


def test_empty_and_missing_directories_are_hard_errors(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="contains no .txt"):
        build_query_manifest(tmp_path)
    with pytest.raises(ValueError, match="does not exist"):
        build_query_manifest(tmp_path / "missing")


def test_duplicate_query_ids_are_a_hard_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "query-p1-1-kis.txt"
    _write(path)
    monkeypatch.setattr(Path, "glob", lambda self, pattern: iter([path, path]))
    with pytest.raises(ValueError, match="duplicate query_id"):
        build_query_manifest(tmp_path)


def test_unreadable_or_non_utf8_source_is_a_hard_error(tmp_path: Path) -> None:
    (tmp_path / "query-p1-1-kis.txt").write_bytes(b"\xff")
    with pytest.raises(ValueError, match="cannot read UTF-8"):
        build_query_manifest(tmp_path)


def test_trake_labels_must_exist_and_be_contiguous(tmp_path: Path) -> None:
    _write(tmp_path / "query-p1-1-trake.txt", "E1 một. E3 ba.")
    with pytest.raises(ValueError, match="not contiguous"):
        build_query_manifest(tmp_path)


def test_output_is_deterministic_jsonl(tmp_path: Path) -> None:
    source = tmp_path / "queries"
    source.mkdir()
    _write(source / "query-p1-1-kis.txt")
    rows = build_query_manifest(source)
    first = tmp_path / "first.jsonl"
    second = tmp_path / "second.jsonl"
    write_query_manifest(rows, first)
    write_query_manifest(rows, second)
    assert first.read_bytes() == second.read_bytes()
    assert json.loads(first.read_text(encoding="utf-8"))["query_id"] == "query-p1-1-kis"


def test_override_parser_fails_closed() -> None:
    assert parse_n_events_overrides(["query-p1-16-trake=3"]) == {"query-p1-16-trake": 3}
    with pytest.raises(ValueError, match="expected QUERY_ID=N"):
        parse_n_events_overrides(["q16"])
    with pytest.raises(ValueError, match="positive integer"):
        parse_n_events_overrides(["q16=0"])


@pytest.mark.skipif(not ROUND1_DIR.is_dir(), reason="local immutable Round 1 package unavailable")
def test_real_round1_package_has_expected_identity_and_unresolved_trake() -> None:
    rows = build_query_manifest(ROUND1_DIR)
    assert len(rows) == 25
    assert len({row["source_normalized_sha256"] for row in rows}) == 24
    assert {row["type"] for row in rows} == {"kis", "qa", "trake"}
    assert rows[0]["source_package_sha256"] == (
        "eb6c364e1292a988b4d77df13f052277abbaaffcbf10523bde51db5243c88069"
    )
    trake = [row for row in rows if row["type"] == "trake"]
    assert len(trake) == 1
    assert trake[0]["query_id"] == "query-p1-16-trake"
    assert trake[0]["observed_n_events"] == 3
    assert trake[0]["n_events_status"] == "unresolved"


@pytest.mark.skipif(not ROUND1_DIR.is_dir(), reason="local immutable Round 1 package unavailable")
def test_real_round1_human_context_decision_resolves_q16_to_four_events() -> None:
    rows = build_query_manifest(
        ROUND1_DIR,
        n_events_overrides={"query-p1-16-trake": 4},
        context_event_query_ids={"query-p1-16-trake"},
    )
    trake = next(row for row in rows if row["query_id"] == "query-p1-16-trake")
    assert trake["observed_n_events"] == 3
    assert trake["context_is_event"] is True
    assert trake["n_events"] == 4
    assert trake["n_events_status"] == "resolved"


def test_checked_in_round1_manifest_records_the_human_context_decision() -> None:
    rows = [json.loads(line) for line in ROUND1_MANIFEST.read_text(encoding="utf-8").splitlines()]
    trake = next(row for row in rows if row["query_id"] == "query-p1-16-trake")
    assert trake["context_is_event"] is True
    assert trake["n_events"] == 4
    assert trake["n_events_status"] == "resolved"
