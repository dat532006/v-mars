from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from backend.aic.query_manifest import (
    DEFAULT_BTC_TRAKE_AUTHORITY_PATH,
    build_query_manifest,
    parse_n_events_overrides,
    write_query_manifest,
)

ROUND1_DIR = Path("docs/De_Thi/SOTUYEN1-bo-de-thi")
ROUND1_MANIFEST = Path("data/eval/manifest_r1.jsonl")
Q16_SOURCE = (
    "Đoạn video bắt đầu bằng ảnh cận đầu một con lân trắng, mũi đỏ, bên cạnh lá cờ "
    "trắng viền đỏ.\r\n"
    "E1 Khoảnh khắc đầu tiên xuất hiện đầy đủ hai con rồng vàng đang xoay vòng.\r\n"
    "E2 Khoảnh khắc đầu tiên con lân hoàn tất cú xoay người trên các thanh trụ "
    "(thời điểm đâu tiên các chân của lân đặt trên trụ sau khi xoay).\r\n"
    "E3 Khoảnh khắc đầu tiên dùi chạm vào kẻng đồng múa lân."
)


def _write(path: Path, text: str = "Nội dung truy vấn") -> None:
    path.write_text(text, encoding="utf-8")


def _canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")


def _write_authority(path: Path, document: dict) -> None:
    core = {key: value for key, value in document.items() if key != "canonical_digest"}
    document["canonical_digest"] = hashlib.sha256(_canonical_json_bytes(core)).hexdigest()
    path.write_bytes(_canonical_json_bytes(document))


def _q16_source_dir(tmp_path: Path) -> Path:
    source = tmp_path / "queries"
    source.mkdir()
    (source / "query-p1-16-trake.txt").write_bytes(Q16_SOURCE.encode("utf-8"))
    return source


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


def test_official_q16_authority_resolves_exact_source_to_three_only(tmp_path: Path) -> None:
    source = _q16_source_dir(tmp_path)
    _write(source / "query-p2-1-trake.txt", "E1 khác. E2 khác.")

    rows = build_query_manifest(source)

    q16 = next(row for row in rows if row["query_id"] == "query-p1-16-trake")
    unrelated = next(row for row in rows if row["query_id"] == "query-p2-1-trake")
    assert q16["source_sha256"] == (
        "637623310fdd62b7b927cfa2c71e84fecb31a383c7b6270584662a995bd3f075"
    )
    assert q16["observed_event_labels"] == ["E1", "E2", "E3"]
    assert q16["observed_n_events"] == q16["n_events"] == 3
    assert q16["required_frame_id_count"] == 3
    assert q16["n_events_status"] == "resolved"
    assert q16["n_events_authority_source"] == "official_btc_clarification"
    assert "context_is_event" not in q16
    assert unrelated["observed_n_events"] == 2
    assert unrelated["n_events"] is None
    assert unrelated["n_events_status"] == "unresolved"


def test_q16_old_operator_context_policy_is_rejected(tmp_path: Path) -> None:
    source = _q16_source_dir(tmp_path)

    with pytest.raises(ValueError, match="conflicts with authoritative 3"):
        build_query_manifest(source, n_events_overrides={"query-p1-16-trake": 4})
    with pytest.raises(ValueError, match="context-is-event.*is superseded"):
        build_query_manifest(
            source,
            context_event_query_ids={"query-p1-16-trake"},
        )


@pytest.mark.parametrize(
    ("mutation", "message"),
    [
        ("wrong_query_id", "required query amendment.*missing"),
        ("wrong_task_type", "task_type must be 'trake'"),
        ("width_mismatch", "must equal required_frame_id_count"),
        ("invalid_schema", "schema_version must be 1"),
        ("unknown_field", "fields differ"),
        ("conflicting_duplicate", "conflicting duplicate query_id"),
        ("source_mismatch", "source identity mismatch"),
    ],
)
def test_q16_authority_artifact_fails_closed(tmp_path: Path, mutation: str, message: str) -> None:
    source = _q16_source_dir(tmp_path)
    document = json.loads(DEFAULT_BTC_TRAKE_AUTHORITY_PATH.read_text(encoding="utf-8"))
    amendment = document["amendments"][0]
    if mutation == "wrong_query_id":
        amendment["query_id"] = "query-p1-999-trake"
    elif mutation == "wrong_task_type":
        amendment["task_type"] = "kis"
    elif mutation == "width_mismatch":
        amendment["required_frame_id_count"] = 4
    elif mutation == "invalid_schema":
        document["schema_version"] = 2
    elif mutation == "unknown_field":
        amendment["unexpected"] = True
    elif mutation == "conflicting_duplicate":
        duplicate = dict(amendment)
        duplicate["amendment_id"] = "CONFLICTING-DUPLICATE"
        document["amendments"].append(duplicate)
    elif mutation == "source_mismatch":
        amendment["source_sha256"] = "0" * 64
    authority = tmp_path / "authority.json"
    _write_authority(authority, document)

    with pytest.raises(ValueError, match=message):
        build_query_manifest(source, authority_path=authority)


def test_q16_authority_missing_corrupt_and_digest_mismatch_fail_closed(tmp_path: Path) -> None:
    source = _q16_source_dir(tmp_path)
    with pytest.raises(ValueError, match="cannot read"):
        build_query_manifest(source, authority_path=tmp_path / "missing.json")

    corrupt = tmp_path / "corrupt.json"
    corrupt.write_bytes(b"{")
    with pytest.raises(ValueError, match="invalid JSON"):
        build_query_manifest(source, authority_path=corrupt)

    document = json.loads(DEFAULT_BTC_TRAKE_AUTHORITY_PATH.read_text(encoding="utf-8"))
    document["canonical_digest"] = "0" * 64
    mismatch = tmp_path / "digest-mismatch.json"
    mismatch.write_bytes(_canonical_json_bytes(document))
    with pytest.raises(ValueError, match="canonical_digest mismatch"):
        build_query_manifest(source, authority_path=mismatch)


@pytest.mark.skipif(not ROUND1_DIR.is_dir(), reason="local immutable Round 1 package unavailable")
def test_real_round1_package_has_expected_identity_and_authoritative_trake() -> None:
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
    assert trake[0]["n_events"] == 3
    assert trake[0]["n_events_status"] == "resolved"


@pytest.mark.skipif(not ROUND1_DIR.is_dir(), reason="local immutable Round 1 package unavailable")
def test_real_round1_old_context_decision_is_superseded() -> None:
    with pytest.raises(ValueError, match="conflicts with authoritative 3"):
        build_query_manifest(
            ROUND1_DIR,
            n_events_overrides={"query-p1-16-trake": 4},
            context_event_query_ids={"query-p1-16-trake"},
        )


def test_checked_in_round1_manifest_preserves_historical_context_decision() -> None:
    rows = [json.loads(line) for line in ROUND1_MANIFEST.read_text(encoding="utf-8").splitlines()]
    trake = next(row for row in rows if row["query_id"] == "query-p1-16-trake")
    assert trake["context_is_event"] is True
    assert trake["n_events"] == 4
    assert trake["n_events_status"] == "resolved"
