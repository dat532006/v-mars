from __future__ import annotations

import json
import shutil
from collections import namedtuple
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.aic.deployment import (
    DeploymentAuthorityError,
    bootstrap_deployment,
    effective_deployment,
    load_manifest,
)
from backend.aic.preflight import INVALID, READY, WARNING, contest_preflight

Usage = namedtuple("Usage", "total used free")


def _write(path: Path, data: bytes = b"x") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _corpus(root: Path, identity: dict) -> None:
    root.mkdir(parents=True)
    (root / "meta.json").write_text(json.dumps(identity), encoding="utf-8")
    _write(root / "rows.jsonl", b"{}\n")
    _write(root / "features.npy")


def _fixture(tmp_path: Path, *, offline: bool = True) -> tuple[Path, dict[str, str]]:
    videos = tmp_path / "videos"
    _write(videos / "L1_V001.mp4")
    _write(videos / "L1_V002.mp4")

    keyframes = tmp_path / "keyframes"
    _write(keyframes / "L1_V001" / "001.jpg")
    _write(keyframes / "L1_V001" / "002.jpg")
    _write(keyframes / "L1_V002" / "001.jpg")

    maps = tmp_path / "maps"
    _write(maps / "L1_V001.csv", b"n,pts_time,fps,frame_idx\n1,0,25,0\n2,1,25,25\n")
    _write(maps / "L1_V002.csv", b"n,pts_time,fps,frame_idx\n1,0,25,0\n")

    official_identity = {
        "schema_version": 2,
        "n_rows": 3,
        "n_videos": 2,
        "dim": 4,
        "model_name": "model-b",
        "embed_space": "space-b",
        "rows_sha256": "rows-b",
        "features_sha256": "features-b",
    }
    arm1_identity = {
        "schema_version": 2,
        "n_rows": 3,
        "n_videos": 2,
        "dim": 2,
        "rows_sha256": "rows-a",
        "features_sha256": "features-a",
    }
    official = tmp_path / "official"
    arm1 = tmp_path / "arm1"
    _corpus(official, official_identity)
    _corpus(arm1, arm1_identity)

    objects = _write(tmp_path / "objects" / "objects.jsonl")
    objects.with_suffix(".meta.json").write_text(
        json.dumps({"objects_sha256": "objects", "n_rows": 3, "n_videos": 2}),
        encoding="utf-8",
    )
    ocr = _write(tmp_path / "ocr" / "ocr.jsonl")
    ocr_meta = tmp_path / "ocr" / "ocr_meta.json"
    ocr_meta.write_text(
        json.dumps(
            {
                "complete": True,
                "total_errors": 0,
                "total_got": 3,
                "videos_completed": 2,
                "sha256": {"ocr.jsonl": "ocr"},
            }
        ),
        encoding="utf-8",
    )
    media = tmp_path / "media"
    _write(media / "L1_V001.json")
    _write(media / "L1_V002.json")
    workspace = tmp_path / "workspaces"
    workspace.mkdir()
    exports = tmp_path / "exports"
    exports.mkdir()

    cache = tmp_path / "cache"
    models = []
    for index in range(2):
        revision = f"revision-{index}"
        cache_dir = f"models--owner--model-{index}"
        root = cache / "hub" / cache_dir
        _write(root / "refs" / "main", revision.encode())
        for filename in ("config.json", "model.bin"):
            _write(root / "snapshots" / revision / filename)
        models.append(
            {
                "name": f"model-{index}",
                "repo_id": f"owner/model-{index}",
                "revision": revision,
                "cache_dir": cache_dir,
                "required_files": ["config.json", "model.bin"],
            }
        )

    manifest = {
        "schema_version": 1,
        "deployment_id": "fixture-deployment",
        "video_root": str(videos),
        "keyframe_root": str(keyframes),
        "map_root": str(maps),
        "official_corpus_root": str(official),
        "arm1_corpus_root": str(arm1),
        "arm2_corpus_root": str(official),
        "arm3_corpus_root": str(official),
        "objects_index": str(objects),
        "media_info_root": str(media),
        "ocr_artifact": str(ocr),
        "ocr_meta": str(ocr_meta),
        "workspace_root": str(workspace),
        "export_root": str(exports),
        "cache_root": str(cache),
        "expected_video_count": 2,
        "expected_map_video_count": 2,
        "expected_keyframe_rows": 3,
        "expected_media_video_count": 2,
        "offline_mode": offline,
        "identities": {
            "official_corpus": official_identity,
            "arm1_corpus": arm1_identity,
            "objects_index": {"sha256": "objects", "n_rows": 3, "n_videos": 2},
            "ocr_index": {"sha256": "ocr", "n_rows": 3, "n_videos": 2},
        },
        "models": models,
        "runtime": {
            "ffmpeg": "ffmpeg",
            "ffprobe": "ffprobe",
            "minimum_free_gb_invalid": 2,
            "minimum_free_gb_warning": 10,
            "required_python_packages": [],
        },
    }
    path = tmp_path / "deployment.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    env = {
        "AIC_DEPLOYMENT_MANIFEST": str(path),
        "AIC_OFFLINE": "1" if offline else "0",
        "HF_HUB_OFFLINE": "1" if offline else "0",
        "TRANSFORMERS_OFFLINE": "1" if offline else "0",
        "HF_DATASETS_OFFLINE": "1" if offline else "0",
    }
    return path, env


def _run(path: Path, env: dict[str, str], **kwargs):
    return contest_preflight(
        manifest_path=path,
        environment=env,
        which=kwargs.pop("which", lambda _name: "C:/tools/tool.exe"),
        disk_usage=kwargs.pop(
            "disk_usage", lambda _path: Usage(100 * 1024**3, 1 * 1024**3, 99 * 1024**3)
        ),
        guard_status=kwargs.pop(
            "guard_status",
            {"installed": True, "active": True, "external_attempt_count": 0, "blocked_hosts": []},
        ),
        **kwargs,
    )


def _statuses(result: dict) -> dict[str, str]:
    return {row["name"]: row["status"] for row in result["checks"]}


def test_valid_manifest_and_full_preflight_are_ready(tmp_path: Path) -> None:
    path, env = _fixture(tmp_path)
    manifest_path, manifest = load_manifest(path, env)
    assert manifest_path == path.resolve()
    assert manifest["schema_version"] == 1

    result = _run(path, env)
    assert result["CONTEST_READY"] is True
    assert all(row["status"] == READY for row in result["checks"])
    assert len(result["deployment_digest"]) == 64


def test_missing_manifest_is_clear_and_fail_closed(tmp_path: Path) -> None:
    result = contest_preflight(manifest_path=tmp_path / "missing.json", environment={})
    assert result["CONTEST_READY"] is False
    assert result["checks"][0]["status"] == INVALID
    assert "not found" in result["checks"][0]["summary"]


def test_bad_schema_is_invalid(tmp_path: Path) -> None:
    path, env = _fixture(tmp_path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw["schema_version"] = 99
    path.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(DeploymentAuthorityError, match="schema_version"):
        load_manifest(path, env)
    assert contest_preflight(manifest_path=path, environment=env)["CONTEST_READY"] is False


@pytest.mark.parametrize(
    ("field", "check_name"),
    [
        ("video_root", "Video dataset"),
        ("keyframe_root", "Keyframe dataset"),
        ("map_root", "Map authority"),
        ("official_corpus_root", "Official corpus"),
    ],
)
def test_wrong_authority_root_is_invalid(tmp_path: Path, field: str, check_name: str) -> None:
    path, env = _fixture(tmp_path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw[field] = str(tmp_path / "missing" / field)
    if field == "official_corpus_root":
        raw["arm2_corpus_root"] = raw[field]
        raw["arm3_corpus_root"] = raw[field]
    path.write_text(json.dumps(raw), encoding="utf-8")
    result = _run(path, env)
    assert result["CONTEST_READY"] is False
    assert _statuses(result)[check_name] == INVALID


def test_count_mismatch_is_invalid_and_recheck_sees_repair(tmp_path: Path) -> None:
    path, env = _fixture(tmp_path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    raw["expected_video_count"] = 3
    path.write_text(json.dumps(raw), encoding="utf-8")
    assert _statuses(_run(path, env))["Video dataset"] == INVALID
    _write(Path(raw["video_root"]) / "L1_V003.mp4")
    assert _statuses(_run(path, env))["Video dataset"] == READY


def test_env_override_is_visible_and_drift_is_warning(tmp_path: Path) -> None:
    path, env = _fixture(tmp_path)
    alternate = tmp_path / "alternate-videos"
    alternate.mkdir()
    for source in Path(json.loads(path.read_text())["video_root"]).glob("*"):
        shutil.copy2(source, alternate / source.name)
    env["AIC_VIDEO_DIR"] = str(alternate)

    snapshot = effective_deployment(path=path, environment=env)
    assert snapshot.config_drift is True
    assert snapshot.overrides[0]["configured"] != snapshot.overrides[0]["effective"]
    result = _run(path, env)
    assert result["CONTEST_READY"] is True
    assert _statuses(result)["Deployment manifest"] == WARNING


def test_matching_env_override_is_visible_without_drift(tmp_path: Path) -> None:
    path, env = _fixture(tmp_path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    env["AIC_VIDEO_DIR"] = raw["video_root"]
    snapshot = effective_deployment(path=path, environment=env)
    assert snapshot.config_drift is False
    assert snapshot.overrides[0]["status"] == "MATCH"


def test_one_required_invalid_makes_contest_not_ready(tmp_path: Path) -> None:
    path, env = _fixture(tmp_path)
    result = _run(path, env, which=lambda name: None if name == "ffmpeg" else "tool.exe")
    assert result["CONTEST_READY"] is False
    assert _statuses(result)["ffmpeg"] == INVALID


def test_workspace_write_failure_is_invalid(tmp_path: Path) -> None:
    path, env = _fixture(tmp_path)
    result = _run(path, env, write_probe=lambda _root: "permission denied")
    assert result["CONTEST_READY"] is False
    assert _statuses(result)["Workspace storage"] == INVALID


def test_missing_corpus_file_is_invalid(tmp_path: Path) -> None:
    path, env = _fixture(tmp_path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    Path(raw["official_corpus_root"], "features.npy").unlink()
    result = _run(path, env)
    assert _statuses(result)["Official corpus"] == INVALID
    assert result["CONTEST_READY"] is False


def test_offline_incomplete_cache_is_invalid_without_download(tmp_path: Path) -> None:
    path, env = _fixture(tmp_path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    model = raw["models"][0]
    Path(
        raw["cache_root"],
        "hub",
        model["cache_dir"],
        "snapshots",
        model["revision"],
        model["required_files"][0],
    ).unlink()
    result = _run(path, env)
    assert _statuses(result)["Model cache"] == INVALID
    assert _statuses(result)["Offline/cache readiness"] == INVALID
    assert result["CONTEST_READY"] is False


def test_bootstrap_maps_manifest_and_forces_dependency_offline_flags(tmp_path: Path) -> None:
    path, env = _fixture(tmp_path)
    env["HF_HUB_OFFLINE"] = "0"
    result = bootstrap_deployment(env)
    assert result["valid"] is True
    assert env["AIC_VIDEO_DIR"] == json.loads(path.read_text())["video_root"]
    assert env["HF_HUB_OFFLINE"] == "1"
    assert env["TRANSFORMERS_OFFLINE"] == "1"
    assert env["HF_DATASETS_OFFLINE"] == "1"


def test_deployment_digest_is_stable_and_tracks_effective_override(tmp_path: Path) -> None:
    path, env = _fixture(tmp_path)
    first = effective_deployment(path=path, environment=env).digest
    assert effective_deployment(path=path, environment=env).digest == first
    env["AIC_VIDEO_DIR"] = str(tmp_path / "other")
    assert effective_deployment(path=path, environment=env).digest != first


def test_preflight_http_endpoint_returns_consolidated_result(monkeypatch) -> None:
    from backend.aic import preflight
    from backend.api.aic_routes import router

    expected = {
        "success": True,
        "contest_ready": True,
        "CONTEST_READY": True,
        "deployment_id": "fixture",
        "deployment_digest": "a" * 64,
        "checks": [],
        "invalid_count": 0,
        "warning_count": 0,
    }
    monkeypatch.setattr(preflight, "contest_preflight", lambda: expected)
    app = FastAPI()
    app.include_router(router, prefix="/api/aic")

    response = TestClient(app).get("/api/aic/preflight")

    assert response.status_code == 200
    assert response.json() == expected


def test_search_service_fails_closed_when_manifest_is_malformed(
    tmp_path: Path, monkeypatch
) -> None:
    from backend.api import aic_routes

    path = tmp_path / "deployment.json"
    path.write_text('{"schema_version": 99}', encoding="utf-8")
    monkeypatch.setenv("AIC_DEPLOYMENT_MANIFEST", str(path))
    aic_routes.set_service(None)

    with pytest.raises(RuntimeError, match="deployment authority is invalid; Search is disabled"):
        aic_routes.get_service()
