from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.aic.query_manifest import build_query_manifest, write_query_manifest
from scripts.aic_preflight import run_preflight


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
    corpus = tmp_path / "corpus"
    corpus.mkdir()
    (corpus / "meta.json").write_text(
        json.dumps({"n_rows": 2, "n_shots": 1, "n_videos": 1}), encoding="utf-8"
    )
    rows = [
        {"row": 0, "video_id": "L21_V001", "n": 1, "frame_idx": 100, "pts_time": 1.0, "shot_id": 0},
        {"row": 1, "video_id": "L21_V001", "n": 2, "frame_idx": 200, "pts_time": 2.0, "shot_id": 0},
    ]
    (corpus / "rows.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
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
    assert "validator + ZIP PASS" in checks[-1].detail


@pytest.mark.parametrize(
    "broken", ["query_path", "manifest_path", "manifest_identity", "query_en", "corpus"]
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

    checks = _run(config)
    assert any(not check.ok for check in checks), checks
