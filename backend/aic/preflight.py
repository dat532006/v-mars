"""Consolidated, bounded AIC contest-readiness preflight."""

from __future__ import annotations

import importlib.metadata
import json
import os
import shutil
import sys
import tempfile
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from backend.aic.deployment import (
    DeploymentAuthorityError,
    DeploymentSnapshot,
    effective_deployment,
)
from backend.aic.offline import (
    DEPENDENCY_OFFLINE_FLAGS,
    network_guard_status,
    parse_bool,
)

READY = "READY"
WARNING = "WARNING"
INVALID = "INVALID"
_VIDEO_SUFFIXES = {".mp4", ".mkv", ".webm", ".avi"}
_KEYFRAME_SUFFIXES = {".jpg", ".jpeg", ".png"}


def _result(
    name: str,
    status: str,
    summary: str,
    *,
    resolved: str = "",
    details: Any = None,
    action: str = "",
    required: bool = True,
) -> dict[str, Any]:
    return {
        "name": name,
        "status": status,
        "summary": summary,
        "resolved": resolved,
        "details": details if details is not None else {},
        "action": action,
        "required": required,
    }


def _count_files(root: Path, suffixes: set[str]) -> tuple[int, set[str]]:
    count = 0
    parents: set[str] = set()
    for current, _dirs, files in os.walk(root, followlinks=False):
        for name in files:
            if Path(name).suffix.lower() not in suffixes:
                continue
            count += 1
            parents.add(Path(current).name)
    return count, parents


def _count_map_rows(root: Path) -> tuple[int, int]:
    files = sorted(root.glob("*.csv"))
    rows = 0
    for path in files:
        with path.open("r", encoding="utf-8", newline="") as handle:
            nonempty = sum(1 for line in handle if line.strip())
        rows += max(0, nonempty - 1)
    return len(files), rows


def _dataset_checks(snapshot: DeploymentSnapshot) -> list[dict[str, Any]]:
    effective = snapshot.effective
    expected_videos = int(effective["expected_video_count"])
    expected_maps = int(effective["expected_map_video_count"])
    expected_rows = int(effective["expected_keyframe_rows"])
    checks: list[dict[str, Any]] = []

    video_root = Path(effective["video_root"])
    try:
        if not video_root.is_dir():
            raise FileNotFoundError(f"directory not found: {video_root}")
        video_count, _ = _count_files(video_root, _VIDEO_SUFFIXES)
        ok = video_count == expected_videos
        checks.append(
            _result(
                "Video dataset",
                READY if ok else INVALID,
                f"{video_count}/{expected_videos} source videos",
                resolved=str(video_root),
                details={
                    "observed_video_count": video_count,
                    "expected_video_count": expected_videos,
                },
                action=""
                if ok
                else "Mount or select the authority video archive; do not search with a partial set.",
            )
        )
    except OSError as exc:
        checks.append(
            _result(
                "Video dataset",
                INVALID,
                str(exc),
                resolved=str(video_root),
                action="Restore the manifest-pinned video root before Search All.",
            )
        )

    keyframe_root = Path(effective["keyframe_root"])
    try:
        if not keyframe_root.is_dir():
            raise FileNotFoundError(f"directory not found: {keyframe_root}")
        keyframe_rows, keyframe_videos = _count_files(keyframe_root, _KEYFRAME_SUFFIXES)
        ok = keyframe_rows == expected_rows and len(keyframe_videos) == expected_videos
        checks.append(
            _result(
                "Keyframe dataset",
                READY if ok else INVALID,
                f"{keyframe_rows}/{expected_rows} images; {len(keyframe_videos)}/{expected_videos} videos",
                resolved=str(keyframe_root),
                details={
                    "observed_keyframe_rows": keyframe_rows,
                    "expected_keyframe_rows": expected_rows,
                    "observed_video_count": len(keyframe_videos),
                    "expected_video_count": expected_videos,
                },
                action="" if ok else "Restore the complete authority keyframe archive.",
            )
        )
    except OSError as exc:
        checks.append(
            _result(
                "Keyframe dataset",
                INVALID,
                str(exc),
                resolved=str(keyframe_root),
                action="Restore the manifest-pinned keyframe root before review.",
            )
        )

    map_root = Path(effective["map_root"])
    try:
        if not map_root.is_dir():
            raise FileNotFoundError(f"directory not found: {map_root}")
        map_count, map_rows = _count_map_rows(map_root)
        ok = map_count == expected_maps and map_rows == expected_rows
        checks.append(
            _result(
                "Map authority",
                READY if ok else INVALID,
                f"{map_count}/{expected_maps} maps; {map_rows}/{expected_rows} rows",
                resolved=str(map_root),
                details={
                    "observed_map_video_count": map_count,
                    "expected_map_video_count": expected_maps,
                    "observed_keyframe_rows": map_rows,
                    "expected_keyframe_rows": expected_rows,
                },
                action=""
                if ok
                else "Restore the complete map-keyframes authority; do not rebuild during contest.",
            )
        )
    except (OSError, UnicodeError) as exc:
        checks.append(
            _result(
                "Map authority",
                INVALID,
                str(exc),
                resolved=str(map_root),
                action="Restore the manifest-pinned map authority.",
            )
        )
    return checks


def _read_json(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"{path} must contain a JSON object")
    return raw


def _identity_differences(actual: dict[str, Any], expected: dict[str, Any]) -> dict[str, Any]:
    return {
        key: {"expected": value, "observed": actual.get(key)}
        for key, value in expected.items()
        if actual.get(key) != value
    }


def _check_corpus(
    name: str,
    root: Path,
    expected: dict[str, Any],
) -> dict[str, Any]:
    try:
        if not root.is_dir():
            raise FileNotFoundError(f"directory not found: {root}")
        required = [root / name for name in ("meta.json", "rows.jsonl", "features.npy")]
        missing = [str(path) for path in required if not path.is_file()]
        if missing:
            raise FileNotFoundError(f"missing required corpus files: {missing}")
        meta = _read_json(root / "meta.json")
        differences = _identity_differences(meta, expected)
        if (root / "rows.jsonl").stat().st_size <= 0 or (root / "features.npy").stat().st_size <= 0:
            differences["nonempty_files"] = {"expected": True, "observed": False}
        ok = not differences
        return _result(
            name,
            READY if ok else INVALID,
            "required corpus files and pinned metadata identity match"
            if ok
            else f"pinned corpus identity mismatch in {len(differences)} field(s)",
            resolved=str(root),
            details={"meta": meta, "differences": differences},
            action=""
            if ok
            else "Restore the corpus matching the deployment manifest; do not rebuild or repoint silently.",
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        return _result(
            name,
            INVALID,
            str(exc),
            resolved=str(root),
            action="Restore the manifest-pinned corpus and its meta/rows/features files.",
        )


def _retrieval_checks(snapshot: DeploymentSnapshot) -> list[dict[str, Any]]:
    effective = snapshot.effective
    identities = snapshot.identities
    official = _check_corpus(
        "Official corpus",
        Path(effective["official_corpus_root"]),
        dict(identities.get("official_corpus") or {}),
    )
    arm1 = _check_corpus(
        "Arm 1 corpus",
        Path(effective["arm1_corpus_root"]),
        dict(identities.get("arm1_corpus") or {}),
    )

    problems: list[str] = []
    observed: dict[str, Any] = {}
    objects_path = Path(effective["objects_index"])
    objects_meta_path = objects_path.with_suffix(".meta.json")
    try:
        if not objects_path.is_file() or not objects_meta_path.is_file():
            raise FileNotFoundError("objects index or objects.meta.json missing")
        objects_meta = _read_json(objects_meta_path)
        expected_objects = dict(identities.get("objects_index") or {})
        normalized_objects = {
            "sha256": objects_meta.get("objects_sha256"),
            "n_rows": objects_meta.get("n_rows"),
            "n_videos": objects_meta.get("n_videos"),
        }
        differences = _identity_differences(normalized_objects, expected_objects)
        if differences:
            problems.append(f"objects identity mismatch: {differences}")
        observed["objects"] = normalized_objects
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        problems.append(str(exc))

    ocr_path = Path(effective["ocr_artifact"])
    ocr_meta_path = Path(effective["ocr_meta"])
    try:
        if not ocr_path.is_file() or not ocr_meta_path.is_file():
            raise FileNotFoundError("OCR artifact or metadata missing")
        ocr_meta = _read_json(ocr_meta_path)
        normalized_ocr = {
            "sha256": (ocr_meta.get("sha256") or {}).get(ocr_path.name),
            "n_rows": ocr_meta.get("total_got"),
            "n_videos": ocr_meta.get("videos_completed"),
        }
        differences = _identity_differences(normalized_ocr, dict(identities.get("ocr_index") or {}))
        if differences or not ocr_meta.get("complete") or ocr_meta.get("total_errors"):
            problems.append(f"OCR identity/completeness mismatch: {differences}")
        observed["ocr"] = normalized_ocr
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        problems.append(str(exc))

    media_root = Path(effective["media_info_root"])
    try:
        media_count = sum(1 for path in media_root.glob("*.json") if path.is_file())
        expected_media = int(effective.get("expected_media_video_count", 0))
        if not media_root.is_dir() or media_count != expected_media:
            problems.append(f"media-info count {media_count}, expected {expected_media}")
        observed["media_info_count"] = media_count
    except OSError as exc:
        problems.append(str(exc))

    # Arm 2 and 3 must be the same effective official corpus. A differing env
    # override is already visible as drift, and here becomes an unsafe asset set.
    if effective["arm2_corpus_root"] != effective["official_corpus_root"]:
        problems.append("arm2 corpus differs from official corpus")
    if effective["arm3_corpus_root"] != effective["official_corpus_root"]:
        problems.append("arm3 corpus differs from official corpus")

    assets = _result(
        "Retrieval indexes/assets",
        READY if not problems and arm1["status"] == READY else INVALID,
        "arm corpora, objects, OCR and media-info identities match"
        if not problems and arm1["status"] == READY
        else f"{len(problems) + (arm1['status'] != READY)} retrieval asset problem(s)",
        resolved=str(effective["arm1_corpus_root"]),
        details={"problems": problems, "observed": observed, "arm1": arm1},
        action=""
        if not problems and arm1["status"] == READY
        else "Restore manifest-pinned retrieval assets before Search All.",
    )
    return [official, assets]


def _model_cache_check(snapshot: DeploymentSnapshot) -> dict[str, Any]:
    cache_root = Path(snapshot.effective["cache_root"])
    missing: list[str] = []
    found: list[dict[str, Any]] = []
    if not cache_root.is_dir():
        missing.append(f"cache root missing: {cache_root}")
    else:
        for model in snapshot.models:
            model_root = cache_root / "hub" / str(model["cache_dir"])
            ref = model_root / "refs" / "main"
            revision = ""
            try:
                revision = ref.read_text(encoding="utf-8").strip()
            except OSError:
                missing.append(f"{model['repo_id']}: missing refs/main")
            if revision and revision != model["revision"]:
                missing.append(
                    f"{model['repo_id']}: cached revision {revision}, expected {model['revision']}"
                )
            snapshot_root = model_root / "snapshots" / str(model["revision"])
            absent_files = []
            for name in model["required_files"]:
                asset = snapshot_root / name
                try:
                    if not asset.is_file() or asset.stat().st_size <= 0:
                        absent_files.append(name)
                except OSError:
                    absent_files.append(name)
            if absent_files:
                missing.append(f"{model['repo_id']}: missing {absent_files}")
            found.append(
                {
                    "name": model["name"],
                    "repo_id": model["repo_id"],
                    "revision": revision,
                    "snapshot": str(snapshot_root),
                    "missing_files": absent_files,
                }
            )
    offline = bool(snapshot.effective["offline_mode"])
    status = READY if not missing else (INVALID if offline else WARNING)
    return _result(
        "Model cache",
        status,
        f"{len(found)} required model snapshots ready" if not missing else "; ".join(missing),
        resolved=str(cache_root),
        details={"models": found, "missing": missing, "offline_requested": offline},
        action=""
        if not missing
        else "Warm and verify the exact pinned cache before enabling contest offline mode.",
    )


def _tool_check(name: str, executable: str, which: Callable[[str], str | None]) -> dict[str, Any]:
    resolved = which(executable)
    return _result(
        name,
        READY if resolved else INVALID,
        f"resolved to {resolved}" if resolved else f"{executable!r} is not on PATH",
        resolved=resolved or executable,
        action="" if resolved else f"Install or expose {executable} before contest startup.",
    )


def _probe_workspace(root: Path) -> str | None:
    root.mkdir(parents=True, exist_ok=True)
    path = ""
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", prefix=".aic-preflight-", suffix=".tmp", dir=root, delete=False
        ) as handle:
            path = handle.name
            handle.write(b"aic-preflight")
            handle.flush()
            os.fsync(handle.fileno())
        Path(path).unlink()
        return None
    except OSError as exc:
        if path:
            try:
                Path(path).unlink(missing_ok=True)
            except OSError:
                pass
        return str(exc)


def _workspace_check(
    snapshot: DeploymentSnapshot,
    probe: Callable[[Path], str | None],
) -> dict[str, Any]:
    root = Path(snapshot.effective["workspace_root"])
    problem = probe(root)
    return _result(
        "Workspace storage",
        READY if problem is None else INVALID,
        "atomic write probe passed" if problem is None else f"write probe failed: {problem}",
        resolved=str(root),
        action=""
        if problem is None
        else "Restore write access and free space before creating a live workspace.",
    )


def _disk_check(
    snapshot: DeploymentSnapshot,
    disk_usage: Callable[[str | os.PathLike[str]], Any],
) -> dict[str, Any]:
    invalid_gb = float(snapshot.runtime.get("minimum_free_gb_invalid", 2))
    warning_gb = float(snapshot.runtime.get("minimum_free_gb_warning", 10))
    rows: list[dict[str, Any]] = []
    status = READY
    seen: set[str] = set()
    for field in ("workspace_root", "cache_root", "video_root", "keyframe_root"):
        path = Path(snapshot.effective[field])
        anchor = path if path.exists() else path.anchor
        key = str(Path(anchor).anchor or anchor).lower()
        if key in seen:
            continue
        seen.add(key)
        try:
            free_gb = disk_usage(anchor).free / (1024**3)
            row_status = (
                INVALID if free_gb < invalid_gb else WARNING if free_gb < warning_gb else READY
            )
            if row_status == INVALID:
                status = INVALID
            elif row_status == WARNING and status == READY:
                status = WARNING
            rows.append({"path": str(anchor), "free_gb": round(free_gb, 2), "status": row_status})
        except OSError as exc:
            status = INVALID
            rows.append({"path": str(anchor), "status": INVALID, "error": str(exc)})
    return _result(
        "Disk space",
        status,
        "; ".join(f"{row['path']}: {row.get('free_gb', '?')} GB" for row in rows),
        details={"volumes": rows, "warning_below_gb": warning_gb, "invalid_below_gb": invalid_gb},
        action="Free space before contest use." if status != READY else "",
    )


def _runtime_check(snapshot: DeploymentSnapshot) -> dict[str, Any]:
    required = list(snapshot.runtime.get("required_python_packages") or [])
    versions: dict[str, str] = {}
    missing: list[str] = []
    for package in required:
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            missing.append(package)
    return _result(
        "Backend runtime",
        READY if not missing else INVALID,
        f"Python {sys.version.split()[0]}; {len(versions)} required packages present"
        if not missing
        else f"missing Python packages: {missing}",
        resolved=sys.executable,
        details={"python": sys.version, "packages": versions, "missing": missing},
        action="Install the locked runtime dependencies before contest startup." if missing else "",
    )


def _offline_check(
    snapshot: DeploymentSnapshot,
    environment: Mapping[str, str],
    model_cache: dict[str, Any],
    guard: dict[str, Any],
) -> dict[str, Any]:
    requested = bool(snapshot.effective["offline_mode"])
    flags: dict[str, bool] = {}
    invalid_flags: list[str] = []
    for name in DEPENDENCY_OFFLINE_FLAGS:
        try:
            flags[name] = parse_bool(environment.get(name, ""), name=name)
        except ValueError:
            flags[name] = False
        if requested and not flags[name]:
            invalid_flags.append(name)
    problems: list[str] = []
    if requested and invalid_flags:
        problems.append(f"dependency offline flags disabled: {invalid_flags}")
    if requested and not guard.get("active"):
        problems.append("process outbound network guard is not active")
    if requested and model_cache["status"] != READY:
        problems.append("required local model cache is incomplete")
    if requested and int(guard.get("external_attempt_count", 0)):
        problems.append(
            f"{guard['external_attempt_count']} external connection attempt(s) were blocked"
        )
    status = INVALID if problems else READY
    return _result(
        "Offline/cache readiness",
        status,
        "offline requested; dependency flags/cache/guard ready; external network required: NO"
        if requested and not problems
        else "online mode requested; external model fetch remains allowed"
        if not requested
        else "; ".join(problems),
        resolved=str(snapshot.effective["cache_root"]),
        details={
            "offline_requested": requested,
            "dependency_flags": flags,
            "datasets_dependency": "NOT_USED",
            "external_network_required": False if requested and not problems else not requested,
            "network_guard": guard,
        },
        action="Resolve every offline flag/cache problem; do not allow an online fallback during contest."
        if problems
        else "",
    )


def contest_preflight(
    *,
    manifest_path: Path | str | None = None,
    environment: Mapping[str, str] | None = None,
    which: Callable[[str], str | None] = shutil.which,
    write_probe: Callable[[Path], str | None] = _probe_workspace,
    disk_usage: Callable[[str | os.PathLike[str]], Any] = shutil.disk_usage,
    guard_status: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return one effective deployment snapshot and every contest subsystem."""

    values = os.environ if environment is None else environment
    try:
        snapshot = effective_deployment(path=manifest_path, environment=values)
    except (DeploymentAuthorityError, ValueError) as exc:
        check = _result(
            "Deployment manifest",
            INVALID,
            str(exc),
            resolved=str(manifest_path or values.get("AIC_DEPLOYMENT_MANIFEST", "")),
            action="Restore a valid schema-v1 server-side deployment manifest.",
        )
        return {
            "success": True,
            "contest_ready": False,
            "CONTEST_READY": False,
            "deployment_id": "",
            "deployment_digest": "",
            "checks": [check],
            "invalid_count": 1,
            "warning_count": 0,
        }

    manifest_status = WARNING if snapshot.config_drift else READY
    checks = [
        _result(
            "Deployment manifest",
            manifest_status,
            f"schema v{snapshot.schema_version}; deployment {snapshot.deployment_id}"
            + ("; explicit configuration drift present" if snapshot.config_drift else ""),
            resolved=snapshot.manifest_path,
            details={"overrides": snapshot.overrides, "sources": snapshot.sources},
            action="Confirm or remove each differing environment override before Search All."
            if snapshot.config_drift
            else "",
        )
    ]
    checks.extend(_dataset_checks(snapshot))
    checks.extend(_retrieval_checks(snapshot))
    model_cache = _model_cache_check(snapshot)
    checks.append(model_cache)
    checks.append(_tool_check("ffmpeg", str(snapshot.runtime.get("ffmpeg", "ffmpeg")), which))
    checks.append(_tool_check("ffprobe", str(snapshot.runtime.get("ffprobe", "ffprobe")), which))
    checks.append(_workspace_check(snapshot, write_probe))
    checks.append(_disk_check(snapshot, disk_usage))
    guard = network_guard_status() if guard_status is None else guard_status
    checks.append(_offline_check(snapshot, values, model_cache, guard))
    checks.append(_runtime_check(snapshot))
    checks.append(
        _result(
            "Deployment identity",
            READY,
            f"{snapshot.deployment_id} · {snapshot.digest[:12]}",
            resolved=snapshot.manifest_path,
            details={"deployment_digest": snapshot.digest},
        )
    )

    invalid = [row for row in checks if row["required"] and row["status"] == INVALID]
    warnings = [row for row in checks if row["status"] == WARNING]
    return {
        "success": True,
        "contest_ready": not invalid,
        "CONTEST_READY": not invalid,
        "deployment_id": snapshot.deployment_id,
        "deployment_digest": snapshot.digest,
        "configured_authority": snapshot.configured,
        "effective_deployment": snapshot.effective,
        "config_overrides": snapshot.overrides,
        "config_drift": snapshot.config_drift,
        "checks": checks,
        "invalid_count": len(invalid),
        "warning_count": len(warnings),
    }
