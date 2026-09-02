"""Generate the R2 Boundary/X3 diagnostic ledger from frozen V3 evidence."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.aic.corpus import load_shot_map
from backend.aic.r2_boundary_diagnostics import analyze_checkpoint, summarize_traces
from backend.aic.r2_paired_phase5 import canonical_json_bytes, canonical_sha256

DEFAULT_CHECKPOINT_ROOT = Path("runs/r2-retrospective-phase5-paired-closeout-28of28")
DEFAULT_SILVER_FIXTURE = Path("tests/fixtures/aic_r2_silver_gt_v1.jsonl")
DEFAULT_MANIFEST = Path(
    "docs/Reports/Round2/data/r2_retrospective_paired_phase5_closeout_manifest_v3.json"
)
DEFAULT_RAW_ARM_ROOT = Path("runs/r2-boundary-x3-raw-arms")
DEFAULT_OUT_DIR = Path("runs/r2-boundary-x3-diagnostics")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: Any) -> None:
    path.write_bytes(canonical_json_bytes(payload) + b"\n")


def _load_silver(path: Path) -> list[dict[str, Any]]:
    records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    applicable = [record for record in records if record["query_type"] in {"KIS", "QA"}]
    if len(records) != 30 or len(applicable) != 28:
        raise RuntimeError("Silver fixture must contain 30 total and 28 KIS/QA records")
    if any(record["query_id"] in {"q8", "q21"} for record in applicable):
        raise RuntimeError("TRAKE leaked into the boundary diagnostic set")
    return applicable


def _row(trace: dict[str, Any]) -> dict[str, Any]:
    stages = {item["boundary"]: item for item in trace["boundaries"]}
    depth = trace["depth_counterfactual"]

    def rank(boundary: str, key: str = "exact_frame_rank") -> Any:
        return stages[boundary][key]

    return {
        "query_id": trace["query_id"],
        "query_type": trace["query_type"],
        "reference_video_id": trace["reference"]["video_id"],
        "reference_frame_idx": trace["reference"]["frame_idx"],
        "reference_official_n": trace["reference"]["official_n"],
        "reference_shot_id": trace["reference"]["shot_id"],
        "raw_exact_rank": rank("B0_LEGACY_RAW_ARMS"),
        "legacy_exact_rank": rank("B1_LEGACY_FUSED_RRF"),
        "phase2b_exact_rank": rank("B2_PHASE2B_PER_CLUE"),
        "phase3_video_rank": rank("B3_PHASE3_VIDEO_AGGREGATION", "reference_video_rank"),
        "phase4_video_rank": rank("B4_PHASE4_TEMPORAL_HYPOTHESES", "reference_video_rank"),
        "phase5_target_rank": rank("B5_PHASE5_TARGET_SELECTION", "reference_video_rank"),
        "within_video_exact_rank": rank("B6_WITHIN_VIDEO_FULL_DEPTH"),
        "retain1_exact_rank": rank("B7_PHASE5_RETAIN_1_PER_CLUE"),
        "rematch_exact_rank": rank("B8_PHASE5_REMATCH_LOCALIZATION"),
        "x3_input_exact_rank": rank("B10_X3_INPUT"),
        "x3_final_exact_rank": rank("B11_X3_FINAL_100"),
        "x3_input_same_shot_rank": rank("B10_X3_INPUT", "same_shot_best_rank"),
        "x3_final_same_shot_rank": rank("B11_X3_FINAL_100", "same_shot_best_rank"),
        "first_video_loss_stage": trace["first_video_loss_stage"],
        "first_exact_frame_loss_stage": trace["first_exact_frame_loss_stage"],
        "first_same_shot_loss_stage": trace["first_same_shot_loss_stage"],
        "first_major_rank_regression_stage": trace["first_major_rank_regression_stage"],
        "x3_causal_class": trace["x3_causal_class"],
        "exact_depth_1": depth["exact_at_depth_1"],
        "exact_depth_3": depth["exact_at_depth_3"],
        "exact_depth_5": depth["exact_at_depth_5"],
        "exact_depth_10": depth["exact_at_depth_10"],
        "same_shot_depth_1": depth["same_shot_at_depth_1"],
        "same_shot_depth_3": depth["same_shot_at_depth_3"],
        "same_shot_depth_5": depth["same_shot_at_depth_5"],
        "same_shot_depth_10": depth["same_shot_at_depth_10"],
        "extra_retained_1_to_3": depth["extra_retained_1_to_3"],
        "extra_retained_1_to_5": depth["extra_retained_1_to_5"],
        "checkpoint_digest": trace["checkpoint_digest"],
    }


def generate(
    *,
    checkpoint_root: Path,
    silver_fixture: Path,
    manifest_path: Path,
    raw_arm_root: Path,
    out_dir: Path,
) -> dict[str, Any]:
    if out_dir.exists():
        raise RuntimeError(f"refusing existing output directory: {out_dir}")
    index_path = checkpoint_root / "neutral_checkpoint_index.json"
    index = _load_json(index_path)
    if not index.get("valid") or not index.get("main_paired_benchmark_valid"):
        raise RuntimeError("frozen V3 checkpoint index is not valid")
    if int(index.get("query_count", -1)) != 28:
        raise RuntimeError("frozen V3 checkpoint index is not 28/28")
    if _sha256_file(manifest_path) != str(index["manifest_sha256"]):
        raise RuntimeError("frozen V3 manifest digest drift")
    records = _load_silver(silver_fixture)
    labels = {str(record["query_id"]): record for record in records}
    expected = [str(value) for value in index["expected_query_ids"]]
    if expected != [str(record["query_id"]) for record in records]:
        raise RuntimeError("Silver/checkpoint query order drift")

    first_checkpoint = _load_json(checkpoint_root / "neutral" / f"{expected[0]}.json")
    corpus_dir = Path(str(first_checkpoint["metadata"]["frame_resolver_corpus"]))
    rows_path = corpus_dir / "rows.jsonl"
    if not rows_path.is_file():
        raise RuntimeError(f"authoritative shot-map rows unavailable: {rows_path}")
    shot_map = load_shot_map(corpus_dir)

    raw_index_path = raw_arm_root / "index.json"
    raw_index = _load_json(raw_index_path)
    if raw_index.get("schema") != "aic.r2.boundary_raw_arm_index.v1":
        raise RuntimeError("unexpected raw-arm diagnostic index schema")
    if raw_index.get("query_ids") != expected:
        raise RuntimeError("raw-arm diagnostic query order drift")
    raw_by_query = {str(item["query_id"]): item for item in raw_index["captures"]}

    checkpoint_by_query = {str(item["query_id"]): item for item in index["checkpoints"]}
    traces = []
    for query_id in expected:
        checkpoint_path = Path(str(checkpoint_by_query[query_id]["path"]))
        checkpoint = _load_json(checkpoint_path)
        if _sha256_file(checkpoint_path) != str(checkpoint_by_query[query_id]["sha256"]):
            raise RuntimeError(f"checkpoint file digest drift: {query_id}")
        if str(checkpoint["checkpoint_digest"]) != str(
            checkpoint_by_query[query_id]["checkpoint_digest"]
        ):
            raise RuntimeError(f"checkpoint payload digest drift: {query_id}")
        raw_path = Path(str(raw_by_query[query_id]["path"]))
        if _sha256_file(raw_path) != str(raw_by_query[query_id]["sha256"]):
            raise RuntimeError(f"raw-arm capture digest drift: {query_id}")
        raw_capture = _load_json(raw_path)
        traces.append(
            analyze_checkpoint(
                checkpoint,
                labels[query_id],
                shot_map=shot_map,
                raw_arm_capture=raw_capture,
            )
        )

    summary = summarize_traces(traces)
    summary["checkpoint_reuse_status"] = (
        "B0_MINIMAL_RAW_ARM_REPLAY;B1_B11_FULL_V3_REUSE;B12_CONTRACT_ALIAS"
    )
    summary["missing_boundary_data"] = ["B12_INDEPENDENT_OPERATOR_RUN_ARTIFACT"]
    summary["additional_runtime_required"] = (
        f"B0_ONLY_RAW_ARM_REPLAY_{int(raw_index['total_arm_calls'])}_ARM_CALLS;"
        "B1_B11_DETERMINISTIC_NO_RETRIEVAL_OR_MODEL_CALLS"
    )
    summary.pop("summary_digest", None)
    summary["summary_digest"] = canonical_sha256(summary)
    out_dir.mkdir(parents=True)
    trace_path = out_dir / "query_traces.json"
    ledger_path = out_dir / "boundary_ledger.jsonl"
    table_path = out_dir / "query_summary.csv"
    summary_path = out_dir / "summary.json"
    _write_json(trace_path, traces)
    with ledger_path.open("wb") as stream:
        for trace in traces:
            for boundary in trace["boundaries"]:
                stream.write(canonical_json_bytes(boundary) + b"\n")
    table_rows = [_row(trace) for trace in traces]
    with table_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(table_rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(table_rows)
    _write_json(summary_path, summary)

    artifact_manifest = {
        "schema": "aic.r2.boundary_diagnostic_artifact_manifest.v1",
        "source_checkpoint_index": str(index_path),
        "source_checkpoint_index_sha256": _sha256_file(index_path),
        "source_manifest": str(manifest_path),
        "source_manifest_sha256": _sha256_file(manifest_path),
        "source_silver_fixture": str(silver_fixture),
        "source_silver_fixture_sha256": _sha256_file(silver_fixture),
        "source_raw_arm_index": str(raw_index_path),
        "source_raw_arm_index_sha256": _sha256_file(raw_index_path),
        "source_shot_rows": str(rows_path),
        "source_shot_rows_sha256": _sha256_file(rows_path),
        "checkpoint_engine_head": str(index["engine_head"]),
        "query_count": len(traces),
        "retrieval_or_model_calls": int(raw_index["total_arm_calls"]),
        "production_ranking_changed": False,
        "artifacts": {},
    }
    for path in (trace_path, ledger_path, table_path, summary_path):
        artifact_manifest["artifacts"][path.name] = {
            "path": str(path),
            "sha256": _sha256_file(path),
            "bytes": path.stat().st_size,
        }
    artifact_manifest["manifest_digest"] = canonical_sha256(artifact_manifest)
    _write_json(out_dir / "manifest.json", artifact_manifest)
    return {"summary": summary, "manifest": artifact_manifest}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint-root", type=Path, default=DEFAULT_CHECKPOINT_ROOT)
    parser.add_argument("--silver-fixture", type=Path, default=DEFAULT_SILVER_FIXTURE)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--raw-arm-root", type=Path, default=DEFAULT_RAW_ARM_ROOT)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    args = parser.parse_args()
    result = generate(
        checkpoint_root=args.checkpoint_root,
        silver_fixture=args.silver_fixture,
        manifest_path=args.manifest,
        raw_arm_root=args.raw_arm_root,
        out_dir=args.out_dir,
    )
    print(f"BOUNDARY_LEDGER={args.out_dir / 'boundary_ledger.jsonl'}")
    print(f"BOUNDARY_LEDGER_VALID={result['summary']['query_count'] == 28}")
    print(f"SUMMARY_DIGEST={result['summary']['summary_digest']}")


if __name__ == "__main__":
    main()
