"""Explicit workspace manifest authority, independent of later process defaults."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


def read_manifest(path: Path, digest: str, expected: int) -> dict[str, dict[str, Any]]:
    raw = path.read_bytes()
    if not digest or hashlib.sha256(raw).hexdigest() != digest.lower():
        raise ValueError("manifest SHA-256 does not match the bound authority")
    entries: dict[str, dict[str, Any]] = {}
    for line in raw.decode("utf-8-sig").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        if not isinstance(item, dict):
            raise ValueError("manifest entries must be JSON objects")
        qid = item.get("query_id")
        if not isinstance(qid, str) or not qid or item.get("type") not in {"kis", "qa", "trake"}:
            raise ValueError("invalid query id/type in bound manifest")
        if qid in entries:
            raise ValueError(f"duplicate query in manifest: {qid}")
        filename = item.get("source_filename")
        if filename and (
            not isinstance(filename, str)
            or "/" in filename
            or "\\" in filename
            or not filename.endswith(".txt")
            or Path(filename).stem != qid
        ):
            raise ValueError(f"unsafe or mismatched source filename for {qid}")
        entries[qid] = item
    if not entries or len(entries) != expected:
        raise ValueError(f"manifest has {len(entries)} queries; expected {expected}")
    named = sum(bool(item.get("source_filename")) for item in entries.values())
    if named not in (0, len(entries)):
        raise ValueError("manifest must name every source file or use canonical numeric query ids")
    return entries


def bind(
    *,
    workspace_id: str,
    round_id: str,
    path: Path,
    digest: str,
    expected: int,
    operator: str,
    bound_at: str,
) -> dict[str, Any]:
    entries = read_manifest(path, digest, expected)
    return {
        "schema": "aic-workspace-manifest/v1",
        "workspace_id": workspace_id,
        "round_id": round_id,
        "manifest_path": str(path.resolve()),
        "manifest_sha256": digest.lower(),
        "expected_query_count": expected,
        "query_ids": sorted(entries),
        "bound_by": operator,
        "bound_at": bound_at,
    }


def status(workspace: Any) -> dict[str, Any]:
    binding = workspace.config_snapshot.get("manifest_binding")
    result: dict[str, Any] = {
        "binding": binding,
        "authority_valid": False,
        "coverage_ok": False,
        "expected_query_count": binding.get("expected_query_count", 0) if binding else 0,
        "actual_imported_query_count": len(workspace.queries),
        "errors": [],
    }
    if not binding:
        result["errors"].append("No trusted manifest is bound to this workspace")
        return result
    try:
        if binding.get("workspace_id") != workspace.workspace_id or not binding.get("round_id"):
            raise ValueError(
                "manifest binding belongs to a different workspace or lacks round identity"
            )
        entries = read_manifest(
            Path(binding["manifest_path"]),
            binding["manifest_sha256"],
            binding["expected_query_count"],
        )
        if sorted(entries) != binding["query_ids"]:
            raise ValueError("manifest query identities differ from the bound snapshot")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result["errors"].append(str(exc))
        return result
    result["authority_valid"] = True
    missing = sorted(set(entries) - set(workspace.queries))
    extra = sorted(set(workspace.queries) - set(entries))
    if missing or extra:
        result["errors"].append(
            f"coverage is {len(workspace.queries)}/{len(entries)}; missing={missing}; extra={extra}"
        )
    for qid, query in workspace.queries.items():
        spec = entries.get(qid)
        if not spec:
            continue
        if spec["type"] != query.query_type:
            result["errors"].append(f"{qid}: query type differs from bound manifest")
        if spec.get("source_sha256") and spec["source_sha256"] != query.btc_source_sha256:
            result["errors"].append(f"{qid}: immutable source hash differs from bound manifest")
        if spec.get("n_events") is not None and spec["n_events"] != query.n_events:
            result["errors"].append(f"{qid}: event count differs from bound manifest")
    result["coverage_ok"] = not result["errors"]
    return result
