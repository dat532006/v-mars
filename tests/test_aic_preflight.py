from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pytest

from backend.aic.corpus import Corpus, CorpusRow, save_corpus
from backend.aic.query_manifest import (
    apply_btc_trake_authority_amendments,
    build_query_manifest,
    build_query_manifest_from_entries,
    write_query_manifest,
)
from scripts.aic_preflight import (
    _corpus_checks,
    _manifest_check,
    _pack_smoke,
    _queries_en_check,
    run_preflight,
)

Q16_SOURCE = (
    "Đoạn video bắt đầu bằng ảnh cận đầu một con lân trắng, mũi đỏ, bên cạnh lá cờ "
    "trắng viền đỏ.\r\n"
    "E1 Khoảnh khắc đầu tiên xuất hiện đầy đủ hai con rồng vàng đang xoay vòng.\r\n"
    "E2 Khoảnh khắc đầu tiên con lân hoàn tất cú xoay người trên các thanh trụ "
    "(thời điểm đâu tiên các chân của lân đặt trên trụ sau khi xoay).\r\n"
    "E3 Khoảnh khắc đầu tiên dùi chạm vào kẻng đồng múa lân."
)


def _fixture(tmp_path: Path) -> dict:
    query_dir = tmp_path / "queries"
    query_dir.mkdir()
    (query_dir / "query-p1-1-kis.txt").write_text("một cảnh đường phố\n", encoding="utf-8")
    manifest = tmp_path / "manifest.jsonl"
    write_query_manifest(build_query_manifest(query_dir), manifest)
    queries = tmp_path / "queries.jsonl"
    queries.write_text(
        json.dumps(
            {"id": "query-p1-1-kis", "type": "kis", "query_vi": "một cảnh", "query_en": "a street"},
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    rows = [
        CorpusRow(0, "L21_V001", 1, 100, 1.0, 0),
        CorpusRow(1, "L21_V001", 2, 200, 2.0, 0),
    ]
    corpus = tmp_path / "corpus"
    save_corpus(
        Corpus(
            np.zeros((2, 4), dtype=np.float32),
            rows,
            model_name="fixture",
            embed_space="fixture",
        ),
        corpus,
    )
    keyframes = tmp_path / "keyframes"
    (keyframes / "L21_V001").mkdir(parents=True)
    return {
        "env": {
            "AIC_BTC_QUERY_FILES": str(query_dir),
            "AIC_OFFICIAL_MANIFEST": str(manifest),
            "AIC_EXPECTED_QUERIES": "1",
        },
        "queries": queries,
        "corpus": corpus,
        "keyframes": keyframes,
        "scratch": tmp_path / "scratch",
        "query_dir": query_dir,
        "manifest": manifest,
    }


def _run(config: dict):
    return run_preflight(
        env=config["env"],
        queries_jsonl=config["queries"],
        corpus_dir=config["corpus"],
        keyframe_root=config["keyframes"],
        scratch_root=config["scratch"],
    )


def test_preflight_green_path_includes_isolated_pack_smoke(tmp_path) -> None:
    config = _fixture(tmp_path)
    checks = _run(config)
    assert checks and all(check.ok for check in checks), checks
    assert checks[-1].name == "export/pack smoke"
    assert "upload_ready=true" in checks[-1].detail
    assert "identity/provenance/reviewed SHA/ZIP members verified" in checks[-1].detail


@pytest.mark.parametrize(
    "broken",
    ["query_path", "manifest_path", "manifest_identity", "query_en", "corpus", "missing_keyframe"],
)
def test_every_critical_break_is_red(broken: str, tmp_path) -> None:
    config = _fixture(tmp_path)
    if broken == "query_path":
        config["env"]["AIC_BTC_QUERY_FILES"] = str(tmp_path / "missing")
    elif broken == "manifest_path":
        config["env"]["AIC_OFFICIAL_MANIFEST"] = str(tmp_path / "missing.jsonl")
    elif broken == "manifest_identity":
        rows = [
            json.loads(line) for line in config["manifest"].read_text(encoding="utf-8").splitlines()
        ]
        rows[0]["source_package_sha256"] = "0" * 64
        config["manifest"].write_text(json.dumps(rows[0]) + "\n", encoding="utf-8")
    elif broken == "query_en":
        config["queries"].write_text(
            json.dumps({"id": "query-p1-1-kis", "query_en": ""}) + "\n", encoding="utf-8"
        )
    elif broken == "corpus":
        (config["corpus"] / "meta.json").write_text(
            json.dumps({"n_rows": 2, "n_shots": 1_000}), encoding="utf-8"
        )
    elif broken == "missing_keyframe":
        config["keyframes"] = tmp_path / "missing-keyframes"

    checks = _run(config)
    assert any(not check.ok for check in checks), checks
    detail = " | ".join(check.detail for check in checks if not check.ok)
    expected_reason = {
        "query_path": "AIC_BTC_QUERY_FILES is unset/invalid/empty",
        "manifest_path": "AIC_OFFICIAL_MANIFEST is missing/not a file",
        "manifest_identity": "manifest package identity does not match BTC files",
        "query_en": "required query_en value(s) are empty",
        "corpus": "outside production range",
        "missing_keyframe": "configured keyframe root is missing",
    }[broken]
    assert expected_reason in detail


def test_manifest_matches_pack_through_the_canonical_packer(tmp_path) -> None:
    config = _fixture(tmp_path)
    manifest = [
        json.loads(line) for line in config["manifest"].read_text(encoding="utf-8").splitlines()
    ]
    corpus_checks, samples = _corpus_checks(config["corpus"], config["keyframes"])
    assert all(check.ok for check in corpus_checks)
    check = _pack_smoke(
        config["scratch"],
        samples,
        manifest_path=config["manifest"],
        manifest=manifest,
        query_dir=config["query_dir"],
        corpus_dir=config["corpus"],
        official_env=config["env"],
    )
    assert check.ok, check.detail
    assert "manifest query(s)" in check.detail


def test_preflight_rejects_bad_frame_provenance_for_the_exact_reason(tmp_path) -> None:
    config = _fixture(tmp_path)
    manifest = [
        json.loads(line) for line in config["manifest"].read_text(encoding="utf-8").splitlines()
    ]
    check = _pack_smoke(
        config["scratch"],
        [("L21_V001", 101)],
        manifest_path=config["manifest"],
        manifest=manifest,
        query_dir=config["query_dir"],
        corpus_dir=config["corpus"],
        official_env=config["env"],
    )
    assert not check.ok
    assert "not a mapped keyframe" in check.detail


def test_preflight_rejects_stale_reviewed_sha_for_the_exact_reason(tmp_path) -> None:
    config = _fixture(tmp_path)
    manifest = [
        json.loads(line) for line in config["manifest"].read_text(encoding="utf-8").splitlines()
    ]
    _checks, samples = _corpus_checks(config["corpus"], config["keyframes"])
    check = _pack_smoke(
        config["scratch"],
        samples,
        manifest_path=config["manifest"],
        manifest=manifest,
        query_dir=config["query_dir"],
        corpus_dir=config["corpus"],
        official_env=config["env"],
        expected_ranked_sha256="0" * 64,
    )
    assert not check.ok
    assert "expect-ranked-sha256 does not match" in check.detail.lower()


def test_unrelated_unresolved_trake_remains_red_when_three_events_are_observed(tmp_path) -> None:
    config = _fixture(tmp_path)
    trake_path = config["query_dir"] / "query-p2-16-trake.txt"
    trake_path.write_text("E1: open\nE2: middle\nE3: finish\n", encoding="utf-8")
    manifest = build_query_manifest(config["query_dir"])
    write_query_manifest(manifest, config["manifest"])
    config["env"]["AIC_EXPECTED_QUERIES"] = "2"
    config["queries"].write_text(
        config["queries"].read_text(encoding="utf-8")
        + json.dumps(
            {
                "id": "query-p2-16-trake",
                "type": "trake",
                "query_vi": "events",
                "query_en": "events",
                "events_en": ["open", "middle", "finish"],
            }
        )
        + "\n",
        encoding="utf-8",
    )
    checks = _run(config)
    manifest_check = next(check for check in checks if check.name == "official manifest")
    assert not manifest_check.ok
    assert "n_events policy is unresolved" in manifest_check.detail
    trake_row = next(row for row in manifest if row["query_id"] == "query-p2-16-trake")
    assert trake_row["observed_n_events"] == 3
    assert trake_row["n_events"] is None


def test_generic_resolved_trake_requires_manifest_translation_width(tmp_path) -> None:
    queries = tmp_path / "queries.jsonl"
    row = {
        "id": "query-p2-16-trake",
        "type": "trake",
        "query_en": "lion dance sequence",
        "events_en": ["dragon", "turn", "gong"],
    }
    queries.write_text(json.dumps(row) + "\n", encoding="utf-8")
    manifest = [
        {
            "query_id": "query-p2-16-trake",
            "type": "trake",
            "n_events": 4,
            "context_is_event": True,
        }
    ]

    check = _queries_en_check(queries, manifest)
    assert not check.ok
    assert "expected 4, got 3" in check.detail

    row["events_en"].insert(0, "white lion close-up beside a red-bordered flag")
    queries.write_text(json.dumps(row) + "\n", encoding="utf-8")
    assert _queries_en_check(queries, manifest).ok


def test_checked_in_round1_translation_remains_historical_four_event_evidence() -> None:
    raw_manifest = [
        json.loads(line)
        for line in Path("data/eval/manifest_r1.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    manifest = apply_btc_trake_authority_amendments(raw_manifest)
    queries_path = Path("data/eval/queries_p1_vi2en_vinai.jsonl")
    queries = [json.loads(line) for line in queries_path.read_text(encoding="utf-8").splitlines()]
    q16 = next(row for row in queries if row["id"] == "query-p1-16-trake")

    assert q16["context_is_event"] is True
    assert q16["events_vi"][0] == q16["context_vi"]
    assert q16["events_en"][0] == q16["context_en"]
    assert len(q16["events_vi"]) == len(q16["events_en"]) == 4
    check = _queries_en_check(queries_path, manifest)
    assert not check.ok
    assert "query-p1-16-trake: expected 3, got 4" in check.detail


def test_current_q16_preflight_authority_is_resolved_to_three(tmp_path: Path) -> None:
    query_dir = tmp_path / "queries"
    query_dir.mkdir()
    (query_dir / "query-p1-16-trake.txt").write_bytes(Q16_SOURCE.encode("utf-8"))
    manifest_path = tmp_path / "manifest.jsonl"
    write_query_manifest(build_query_manifest(query_dir), manifest_path)

    manifest_check, manifest = _manifest_check(query_dir, manifest_path)
    assert manifest_check.ok, manifest_check.detail
    q16 = next(row for row in manifest if row["query_id"] == "query-p1-16-trake")
    assert q16["observed_n_events"] == 3
    assert q16["n_events"] == 3
    assert q16["n_events_status"] == "resolved"
    assert "context_is_event" not in q16
    assert "unresolved" not in manifest_check.detail.lower()

    queries = tmp_path / "queries.jsonl"
    queries.write_text(
        json.dumps(
            {
                "id": "query-p1-16-trake",
                "type": "trake",
                "query_en": "lion dance events",
                "events_en": ["dragon", "turn", "gong"],
            }
        )
        + "\n",
        encoding="utf-8",
    )
    assert _queries_en_check(queries, manifest).ok


def test_diagnostic_import_manifest_cannot_authorize_preflight(tmp_path) -> None:
    config = _fixture(tmp_path)
    diagnostic = build_query_manifest_from_entries([("query-p1-1-kis.txt", b"street")])[0]
    diagnostic["schema"] = "aic-query-import-diagnostic/v1"
    diagnostic["official_source_of_truth"] = False
    config["manifest"].write_text(json.dumps(diagnostic) + "\n", encoding="utf-8")
    checks = _run(config)
    manifest_check = next(check for check in checks if check.name == "official manifest")
    assert not manifest_check.ok
    assert "diagnostic/non-official" in manifest_check.detail
