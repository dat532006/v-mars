"""Versioned deployment authority and effective configuration snapshot."""

from __future__ import annotations

import hashlib
import json
import os
import re
from collections.abc import Mapping, MutableMapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from backend.aic.offline import configure_dependency_offline, parse_bool

SCHEMA_VERSION = 1
REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MANIFEST_PATH = REPO_ROOT / "config" / "aic_deployment.json"
MANIFEST_ENV = "AIC_DEPLOYMENT_MANIFEST"

# This is the complete, explicit root-override policy for the contest app.
# Unlisted environment variables cannot silently replace a deployment root.
PATH_ENVIRONMENT = {
    "video_root": "AIC_VIDEO_DIR",
    "keyframe_root": "AIC_KEYFRAME_DIR",
    "map_root": "AIC_MAP_KEYFRAMES_DIR",
    "official_corpus_root": "AIC_OFFICIAL_CORPUS",
    "arm1_corpus_root": "AIC_ARM1_CORPUS_ROOT",
    "arm2_corpus_root": "AIC_ARM2_CORPUS_ROOT",
    "arm3_corpus_root": "AIC_ARM3_CORPUS_ROOT",
    "objects_index": "AIC_ARM1_OBJECTS_INDEX",
    "media_info_root": "AIC_MEDIA_INFO_ROOT",
    "ocr_artifact": "AIC_OCR_ARTIFACT",
    "ocr_meta": "AIC_OCR_META",
    "workspace_root": "AIC_WORKSPACE_ROOT",
    "export_root": "AIC_EXPORT_ROOT",
    "cache_root": "HF_HOME",
}

REQUIRED_STRING_FIELDS = (
    "deployment_id",
    *PATH_ENVIRONMENT,
)
REQUIRED_COUNT_FIELDS = (
    "expected_video_count",
    "expected_map_video_count",
    "expected_keyframe_rows",
)
_DEPLOYMENT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$")
_INJECTED_ENVIRONMENT: dict[str, str] = {}


class DeploymentAuthorityError(ValueError):
    """The server-side deployment authority is absent or malformed."""


def _manifest_path(
    path: Path | str | None = None, environment: Mapping[str, str] | None = None
) -> Path:
    values = os.environ if environment is None else environment
    raw = str(path or values.get(MANIFEST_ENV, "") or DEFAULT_MANIFEST_PATH).strip()
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = REPO_ROOT / candidate
    return candidate.resolve()


def _canonical_path(value: str, *, field: str) -> str:
    if not value or "\x00" in value:
        raise DeploymentAuthorityError(f"{field} must be a non-empty safe path")
    candidate = Path(value)
    if not candidate.is_absolute():
        candidate = (REPO_ROOT / candidate).resolve()
        try:
            candidate.relative_to(REPO_ROOT)
        except ValueError as exc:
            raise DeploymentAuthorityError(
                f"relative {field} escapes the repository: {value!r}"
            ) from exc
    else:
        candidate = candidate.resolve()
    return str(candidate)


def load_manifest(
    path: Path | str | None = None, environment: Mapping[str, str] | None = None
) -> tuple[Path, dict[str, Any]]:
    manifest_path = _manifest_path(path, environment)
    try:
        raw = json.loads(manifest_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise DeploymentAuthorityError(f"deployment manifest not found: {manifest_path}") from exc
    except UnicodeDecodeError as exc:
        raise DeploymentAuthorityError(f"deployment manifest is not UTF-8: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise DeploymentAuthorityError(f"deployment manifest is not valid JSON: {exc}") from exc
    if not isinstance(raw, dict):
        raise DeploymentAuthorityError("deployment manifest must be a JSON object")
    if raw.get("schema_version") != SCHEMA_VERSION:
        raise DeploymentAuthorityError(
            f"deployment schema_version must be {SCHEMA_VERSION}; got {raw.get('schema_version')!r}"
        )
    for field in REQUIRED_STRING_FIELDS:
        if not isinstance(raw.get(field), str) or not raw[field].strip():
            raise DeploymentAuthorityError(f"deployment field {field!r} must be a non-empty string")
    if not _DEPLOYMENT_ID_RE.fullmatch(raw["deployment_id"]):
        raise DeploymentAuthorityError("deployment_id is not a safe identifier")
    for field in REQUIRED_COUNT_FIELDS:
        value = raw.get(field)
        if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
            raise DeploymentAuthorityError(f"deployment field {field!r} must be a positive integer")
    if not isinstance(raw.get("offline_mode"), bool):
        raise DeploymentAuthorityError("deployment field 'offline_mode' must be boolean")
    if not isinstance(raw.get("identities"), dict):
        raise DeploymentAuthorityError("deployment field 'identities' must be an object")
    models = raw.get("models")
    if not isinstance(models, list) or not models:
        raise DeploymentAuthorityError("deployment field 'models' must be a non-empty list")
    for index, model in enumerate(models):
        if not isinstance(model, dict):
            raise DeploymentAuthorityError(f"models[{index}] must be an object")
        for field in ("name", "repo_id", "revision", "cache_dir", "required_files"):
            if field not in model:
                raise DeploymentAuthorityError(f"models[{index}] missing {field!r}")
        if not isinstance(model["required_files"], list) or not all(
            isinstance(item, str) and item for item in model["required_files"]
        ):
            raise DeploymentAuthorityError(f"models[{index}].required_files must be strings")
    for field in PATH_ENVIRONMENT:
        _canonical_path(raw[field].strip(), field=field)
    return manifest_path, raw


@dataclass(frozen=True)
class DeploymentSnapshot:
    manifest_path: str
    schema_version: int
    deployment_id: str
    configured: dict[str, Any]
    effective: dict[str, Any]
    sources: dict[str, str]
    overrides: list[dict[str, Any]]
    config_drift: bool
    identities: dict[str, Any]
    models: list[dict[str, Any]]
    runtime: dict[str, Any]
    digest: str

    def as_dict(self) -> dict[str, Any]:
        return {
            "manifest_path": self.manifest_path,
            "schema_version": self.schema_version,
            "deployment_id": self.deployment_id,
            "configured": self.configured,
            "effective": self.effective,
            "sources": self.sources,
            "overrides": self.overrides,
            "config_drift": self.config_drift,
            "identities": self.identities,
            "models": self.models,
            "runtime": self.runtime,
            "deployment_digest": self.digest,
        }


def effective_deployment(
    *,
    path: Path | str | None = None,
    environment: Mapping[str, str] | None = None,
) -> DeploymentSnapshot:
    values = os.environ if environment is None else environment
    manifest_path, manifest = load_manifest(path, values)
    configured: dict[str, Any] = {}
    effective: dict[str, Any] = {}
    sources: dict[str, str] = {}
    overrides: list[dict[str, Any]] = []

    for field, env_name in PATH_ENVIRONMENT.items():
        configured_value = _canonical_path(manifest[field].strip(), field=field)
        configured[field] = configured_value
        env_value = str(values.get(env_name, "")).strip()
        if env_value:
            effective_value = _canonical_path(env_value, field=env_name)
            injected = (
                values is os.environ
                and _INJECTED_ENVIRONMENT.get(env_name) == env_value
                and env_value == configured_value
            )
            if injected:
                sources[field] = "manifest"
            else:
                same = effective_value == configured_value
                sources[field] = "environment_override"
                overrides.append(
                    {
                        "field": field,
                        "environment": env_name,
                        "configured": configured_value,
                        "effective": effective_value,
                        "status": "MATCH" if same else "CONFIG_DRIFT",
                    }
                )
        else:
            effective_value = configured_value
            sources[field] = "manifest"
        effective[field] = effective_value

    configured_offline = manifest["offline_mode"]
    configured["offline_mode"] = configured_offline
    raw_offline = str(values.get("AIC_OFFLINE", "")).strip()
    if raw_offline:
        effective_offline = parse_bool(raw_offline, name="AIC_OFFLINE")
        injected = (
            values is os.environ
            and _INJECTED_ENVIRONMENT.get("AIC_OFFLINE") == raw_offline
            and effective_offline == configured_offline
        )
        if injected:
            sources["offline_mode"] = "manifest"
        else:
            sources["offline_mode"] = "environment_override"
            overrides.append(
                {
                    "field": "offline_mode",
                    "environment": "AIC_OFFLINE",
                    "configured": configured_offline,
                    "effective": effective_offline,
                    "status": "MATCH"
                    if effective_offline == configured_offline
                    else "CONFIG_DRIFT",
                }
            )
    else:
        effective_offline = configured_offline
        sources["offline_mode"] = "manifest"
    effective["offline_mode"] = effective_offline

    for field in REQUIRED_COUNT_FIELDS:
        configured[field] = manifest[field]
        effective[field] = manifest[field]
        sources[field] = "manifest"
    if "expected_media_video_count" in manifest:
        configured["expected_media_video_count"] = manifest["expected_media_video_count"]
        effective["expected_media_video_count"] = manifest["expected_media_video_count"]
        sources["expected_media_video_count"] = "manifest"

    digest_payload = {
        "schema_version": manifest["schema_version"],
        "deployment_id": manifest["deployment_id"],
        "manifest_path": str(manifest_path),
        "effective": effective,
        "identities": manifest["identities"],
        "models": manifest["models"],
    }
    digest = hashlib.sha256(
        json.dumps(
            digest_payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
    ).hexdigest()
    return DeploymentSnapshot(
        manifest_path=str(manifest_path),
        schema_version=manifest["schema_version"],
        deployment_id=manifest["deployment_id"],
        configured=configured,
        effective=effective,
        sources=sources,
        overrides=overrides,
        config_drift=any(row["status"] == "CONFIG_DRIFT" for row in overrides),
        identities=dict(manifest["identities"]),
        models=[dict(row) for row in manifest["models"]],
        runtime=dict(manifest.get("runtime") or {}),
        digest=digest,
    )


def bootstrap_deployment(
    environment: MutableMapping[str, str] | None = None,
) -> dict[str, Any]:
    """Apply manifest values to the legacy env-based resolvers exactly once.

    The application still has one authority: this adapter exists so mature
    resolver code can consume it without introducing a second config system.
    Existing values are explicit overrides and are never silently replaced.
    """

    values = os.environ if environment is None else environment
    try:
        snapshot = effective_deployment(environment=values)
    except (DeploymentAuthorityError, ValueError) as exc:
        configure_dependency_offline(values)
        return {"valid": False, "error": str(exc)}

    for field, env_name in PATH_ENVIRONMENT.items():
        if not str(values.get(env_name, "")).strip():
            value = str(snapshot.effective[field])
            values[env_name] = value
            if values is os.environ:
                _INJECTED_ENVIRONMENT[env_name] = value
    if not str(values.get("AIC_OFFLINE", "")).strip():
        value = "1" if snapshot.effective["offline_mode"] else "0"
        values["AIC_OFFLINE"] = value
        if values is os.environ:
            _INJECTED_ENVIRONMENT["AIC_OFFLINE"] = value
    dependency = configure_dependency_offline(values)
    refreshed = effective_deployment(environment=values)
    return {"valid": True, "deployment": refreshed.as_dict(), "dependency_offline": dependency}


def workspace_deployment_identity() -> dict[str, str | None]:
    """Backward-compatible identity recorded inside a new workspace snapshot."""

    try:
        snapshot = effective_deployment()
    except (DeploymentAuthorityError, ValueError):
        return {"deployment_id": None, "deployment_digest": None, "deployment_manifest": None}
    return {
        "deployment_id": snapshot.deployment_id,
        "deployment_digest": snapshot.digest,
        "deployment_manifest": snapshot.manifest_path,
    }
