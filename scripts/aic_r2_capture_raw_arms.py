"""Capture only the missing B0 raw-arm boundary for R2 diagnostics.

The V3 checkpoint stores raw-arm ranks only for identities surviving the legacy
fused top 100.  This bounded replay records each arm's official top-100 output
without running Search V2, Phase 5, X3, or any policy experiment.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.aic.atomic_io import atomic_write_text
from backend.aic.r2_paired_phase5 import canonical_json_bytes, canonical_sha256
from scripts.aic_r2_silver_benchmark import _service, _workspace_queries
from scripts.aic_searchv2_calibrate import verify_archived_authority

DEFAULT_MANIFEST = Path(
    "docs/Reports/Round2/data/r2_retrospective_paired_phase5_closeout_manifest_v3.json"
)
DEFAULT_OUT_DIR = Path("runs/r2-boundary-x3-raw-arms")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with atomic_write_text(path, newline="\n") as stream:
        stream.write(canonical_json_bytes(payload).decode("utf-8") + "\n")


def capture(*, manifest_path: Path, out_dir: Path) -> dict[str, Any]:
    if out_dir.exists():
        raise RuntimeError(f"refusing existing output directory: {out_dir}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("phase5_applicable_query_count") != 28:
        raise RuntimeError("manifest is not the frozen 28-query V3 authority")
    expected = [str(value) for value in manifest["phase5_applicable_query_ids"]]
    if "q8" in expected or "q21" in expected:
        raise RuntimeError("TRAKE leaked into raw-arm capture")
    query_manifest = {str(item["query_id"]): item for item in manifest["queries"]}
    workspace_path = Path(str(manifest["workspace"]["path"]))
    if _sha256_file(workspace_path) != str(manifest["workspace"]["sha256"]):
        raise RuntimeError("workspace authority digest drift")
    workspace = _workspace_queries(workspace_path)

    first_checkpoint = json.loads(
        Path("runs/r2-retrospective-phase5-paired-closeout-28of28/neutral/q1.json").read_text(
            encoding="utf-8"
        )
    )
    authority_record = first_checkpoint["metadata"]["authority"]
    authority = verify_archived_authority(
        Path(str(authority_record["archive_root"])),
        Path(str(authority_record["media_dir"])),
    )
    service = _service(authority)
    warmup_errors = service.warmup()
    if warmup_errors:
        raise RuntimeError(f"service warmup failed: {warmup_errors!r}")

    engine_head = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], text=True, encoding="utf-8"
    ).strip()
    captures = []
    total_arm_calls = 0
    for position, query_id in enumerate(expected, start=1):
        manifest_row = query_manifest[query_id]
        query = workspace[int(manifest_row["query_number"])]
        source_text = str(query["btc_source_text"])
        source_sha = str(query["btc_source_sha256"])
        if hashlib.sha256(source_text.encode("utf-8")).hexdigest() != source_sha:
            raise RuntimeError(f"typed source identity drift: {query_id}")
        started = time.perf_counter()
        outcome = service.search(
            query_vi=source_text,
            query_en=str(query["search_text_en"]),
            query_id=str(query["query_id"]),
            query_type=str(query["query_type"]),
            enable_search_v2=False,
        )
        arms = []
        for arm in outcome.arms:
            spec = service.arms[arm.name]
            ranked = []
            for rank, slot in enumerate(arm.slots, start=1):
                row = service.frame_row(spec.corpus_dir, slot.video_id, slot.frame_id)
                if row is None:
                    raise RuntimeError(
                        f"official identity unavailable: {query_id}/{arm.name}/"
                        f"{slot.video_id}/{slot.frame_id}"
                    )
                ranked.append(
                    {
                        "rank": rank,
                        "video_id": slot.video_id,
                        "frame_idx": slot.frame_id,
                        "official_n": row.n,
                        "shot_id": row.shot_id,
                        "score": slot.score,
                    }
                )
            arms.append(
                {
                    "name": arm.name,
                    "ok": arm.ok,
                    "candidate_count": len(ranked),
                    "elapsed_s": arm.elapsed_s,
                    "error": arm.error,
                    "ranked": ranked,
                }
            )
            total_arm_calls += 1
        if not arms or not all(arm["ok"] for arm in arms):
            raise RuntimeError(f"raw-arm replay degraded: {query_id}")
        capture_record = {
            "schema": "aic.r2.boundary_raw_arm_capture.v1",
            "query_id": query_id,
            "query_type": str(manifest_row["query_type"]),
            "runtime_query_id": str(query["query_id"]),
            "source_identity_sha256": source_sha,
            "engine_head": engine_head,
            "service_sha256": _sha256_file(Path("backend/aic/service.py")),
            "elapsed_s": time.perf_counter() - started,
            "search_v2_enabled": False,
            "arms": arms,
        }
        capture_record["capture_digest"] = canonical_sha256(capture_record)
        path = out_dir / "captures" / f"{query_id}.json"
        _write_json(path, capture_record)
        captures.append(
            {
                "query_id": query_id,
                "path": str(path),
                "sha256": _sha256_file(path),
                "capture_digest": capture_record["capture_digest"],
            }
        )
        print(
            f"RAW_ARM_CAPTURE={position}/{len(expected)} QUERY={query_id} "
            f"ARMS={len(arms)} ELAPSED_S={capture_record['elapsed_s']:.3f}",
            flush=True,
        )
    index = {
        "schema": "aic.r2.boundary_raw_arm_index.v1",
        "query_ids": expected,
        "query_count": len(captures),
        "engine_head": engine_head,
        "manifest": str(manifest_path),
        "manifest_sha256": _sha256_file(manifest_path),
        "service_sha256": _sha256_file(Path("backend/aic/service.py")),
        "total_arm_calls": total_arm_calls,
        "search_v2_enabled": False,
        "captures": captures,
    }
    index["index_digest"] = canonical_sha256(index)
    _write_json(out_dir / "index.json", index)
    return index


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = parser.parse_args()
    index = capture(manifest_path=args.manifest, out_dir=args.out_dir)
    print(f"RAW_ARM_INDEX={args.out_dir / 'index.json'}")
    print(f"RAW_ARM_CAPTURE_VALID={index['query_count'] == 28}")


if __name__ == "__main__":
    main()
