"""Run the retrospective Round 2 5x1-vs-10x1 paired Phase 5 benchmark.

Execution is deliberately split into freeze, generate, replay, and score.  The
neutral generation stage never writes evaluation labels.  Replay loads only
the neutral checkpoints and performs no retrieval or model call.  Scoring is
the first stage that opens the engineering Silver Reference.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import subprocess
import sys
import time
from collections.abc import Mapping
from pathlib import Path
from typing import Any

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.aic.atomic_io import atomic_write_text
from backend.aic.corpus import load_shot_map
from backend.aic.r2_paired_phase5 import (
    BASELINE_5X1,
    CANDIDATE_10X1,
    PAIRED_POLICIES,
    build_neutral_checkpoint,
    canonical_json_bytes,
    canonical_sha256,
    policy_difference_only_max_videos,
    replay_policy,
    score_paired_outputs,
    validate_checkpoint_set,
    validate_neutral_checkpoint,
)
from backend.aic.r2_silver import load_silver_gt
from backend.aic.request_embeddings import RequestEmbeddingCache
from backend.aic.search_v2.aggregation import aggregate_retrieval_bundle
from backend.aic.search_v2.localization import (
    PHASE5_MAX_ROWS_SCORED,
    run_within_video_refinement,
    select_refinement_targets,
)
from backend.aic.search_v2.temporal import build_temporal_bundle
from scripts.aic_r2_silver_benchmark import (
    _service,
    _verify_submission_source,
    _workspace_queries,
)
from scripts.aic_searchv2_calibrate import CalibrationBlocked, verify_archived_authority

BENCHMARK_MANIFEST_SCHEMA = "aic.r2.retrospective_paired_manifest.v2"
CHECKPOINT_INDEX_SCHEMA = "aic.r2.phase5_neutral_checkpoint_index.v2"
REPLAY_SUMMARY_SCHEMA = "aic.r2.phase5_paired_replay_summary.v2"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with atomic_write_text(path, newline="\n") as handle:
        handle.write(text)


def _write_json(path: Path, payload: Any, *, compact: bool = False) -> None:
    if compact:
        text = canonical_json_bytes(payload).decode("utf-8") + "\n"
    else:
        text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    _write_text(path, text)


def _head() -> str:
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], text=True, encoding="utf-8"
    ).strip()


def _rss_mib() -> float | None:
    try:
        import psutil

        return psutil.Process().memory_info().rss / (1024 * 1024)
    except (ImportError, OSError):
        return None


def _query_source_file_hash(record: Any) -> str:
    path = Path(str(record.query["path"]))
    source_file_sha = record.query.get("source_file_sha256")
    expected = str(source_file_sha or record.query["sha256"])
    if not path.is_file() or _sha256(path) != expected:
        raise CalibrationBlocked(f"exact query source mismatch for {record.query_id}: {path}")
    with path.open("r", encoding="utf-8", newline="") as handle:
        text = handle.read()
    if (
        source_file_sha is None
        and hashlib.sha256(text.encode("utf-8")).hexdigest() != record.query["sha256"]
    ):
        raise CalibrationBlocked(f"decoded query source mismatch for {record.query_id}: {path}")
    if text != record.query["text"]:
        raise CalibrationBlocked(f"query text bytes drifted for {record.query_id}: {path}")
    return expected


def freeze_manifest(args: argparse.Namespace) -> dict[str, Any]:
    records = load_silver_gt(args.fixture)
    if len(records) != 30 or tuple(record.query_number for record in records) != tuple(
        range(1, 31)
    ):
        raise CalibrationBlocked("Round 2 fixture is not the complete ordered 30-query set")
    source_audit = _verify_submission_source(
        records,
        submission_dir=args.submission_dir,
        submission_zip=args.submission_zip,
    )
    workspace = _workspace_queries(args.workspace)
    query_rows = []
    for record in records:
        if not record.query.get("available"):
            raise CalibrationBlocked(f"query identity is unavailable for {record.query_id}")
        raw_hash = _query_source_file_hash(record)
        if record.query_type != "TRAKE" and record.query_number not in workspace:
            raise CalibrationBlocked(f"typed semantic authority is missing for {record.query_id}")
        query_rows.append(
            {
                "query_id": record.query_id,
                "query_number": record.query_number,
                "query_type": record.query_type,
                "source_path": record.query["path"],
                "semantic_source_sha256": record.query["sha256"],
                "source_file_sha256": raw_hash,
                "phase5_applicable": record.query_type in {"KIS", "QA"},
            }
        )

    old_marker = json.loads(args.old_holdout_marker.read_text(encoding="utf-8"))
    if (
        old_marker.get("status") != "CONSUMED_INCOMPLETE"
        or old_marker.get("comparison_valid") is not False
        or old_marker.get("baseline_5x1_available") is not False
    ):
        raise CalibrationBlocked("old holdout historical state no longer matches the invalid gate")

    code_paths = (
        Path("backend/aic/r2_paired_phase5.py"),
        Path("backend/aic/request_embeddings.py"),
        Path("backend/aic/search_v2/aggregation.py"),
        Path("backend/aic/search_v2/capability_intents.py"),
        Path("backend/aic/search_v2/english_authority.py"),
        Path("backend/aic/search_v2/execution_budget.py"),
        Path("backend/aic/search_v2/interfaces.py"),
        Path("backend/aic/search_v2/localization.py"),
        Path("backend/aic/search_v2/query_plan.py"),
        Path("backend/aic/search_v2/runtime.py"),
        Path("backend/aic/search_v2/semantic_structurer.py"),
        Path("backend/aic/search_v2/temporal.py"),
        Path("backend/aic/service.py"),
        Path("scripts/aic_r2_phase5_paired.py"),
        Path("tests/fixtures/aic_r2_silver_gt_v1.jsonl"),
    )
    manifest = {
        "schema": BENCHMARK_MANIFEST_SCHEMA,
        "evaluation_mode": "RETROSPECTIVE_SILVER_REFERENCE_PAIRED_BENCHMARK",
        "r2_total_query_count": 30,
        "phase5_applicable_query_count": 28,
        "phase5_applicable_query_ids": [
            record.query_id for record in records if record.query_type in {"KIS", "QA"}
        ],
        "trake_control_query_ids": [
            record.query_id for record in records if record.query_type == "TRAKE"
        ],
        "queries": query_rows,
        "policies": [policy.to_record() for policy in PAIRED_POLICIES],
        "only_policy_difference": "max_refinement_videos",
        "max_clues_per_video": 3,
        "max_rows_scored": PHASE5_MAX_ROWS_SCORED,
        "neutral_checkpoint_schema": "aic.r2.phase5_neutral_checkpoint.v2",
        "policy_output_schema": "aic.r2.phase5_policy_output.v2",
        "metric_definitions": {
            "reference_video_hit": "Reference video appears anywhere in the final 100 slots.",
            "top_k": "Exact official mapped reference frame has final rank no greater than K.",
            "nearest_frame_delta": "Minimum absolute frame-index delta in the reference video.",
            "same_shot_hit": "A final frame shares the authoritative shot ID with the mapped reference frame.",
            "winner": "Lexicographic exact-frame presence/rank, then nearest delta/rank.",
        },
        "silver_reference": {
            "fixture": str(args.fixture),
            "fixture_sha256": _sha256(args.fixture),
            "source": "ORIGINAL_14_8_SUBMISSION",
            "source_zip_sha256": source_audit["zip_sha256"],
            "complete": source_audit["verified_csv_count"] == 30,
            "engineering_reference": True,
            "official_gt": False,
        },
        "workspace": {
            "path": str(args.workspace),
            "sha256": _sha256(args.workspace),
            "typed_applicable_queries": len(workspace),
        },
        "old_holdout": {
            "status": "CONSUMED_INCOMPLETE",
            "comparison_valid": False,
            "reused": False,
            "marker": str(args.old_holdout_marker),
            "marker_sha256": _sha256(args.old_holdout_marker),
        },
        "protocol": {
            "path": str(args.protocol),
            "sha256": _sha256(args.protocol),
        },
        "frozen_from_head": _head(),
        "frozen_artifact_hashes": {str(path): _sha256(path) for path in code_paths},
        "claims_not_allowed": [
            "official BTC accuracy",
            "unseen-query generalization proof",
            "independent holdout",
        ],
    }
    _write_json(args.manifest, manifest)
    print(f"R2_PAIRED_MANIFEST={args.manifest}")
    return manifest


def _load_manifest(args: argparse.Namespace) -> dict[str, Any]:
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    if manifest.get("schema") != BENCHMARK_MANIFEST_SCHEMA:
        raise CalibrationBlocked("unexpected retrospective manifest schema")
    if manifest.get("r2_total_query_count") != 30:
        raise CalibrationBlocked("retrospective manifest does not retain all 30 queries")
    if manifest.get("phase5_applicable_query_count") != 28:
        raise CalibrationBlocked("retrospective manifest does not identify all 28 KIS/QA queries")
    if manifest.get("trake_control_query_ids") != ["q8", "q21"]:
        raise CalibrationBlocked("TRAKE control identities drifted")
    if manifest.get("old_holdout", {}).get("reused") is not False:
        raise CalibrationBlocked("old invalid holdout must not be reused")
    if not policy_difference_only_max_videos():
        raise CalibrationBlocked("frozen paired policies differ beyond max refinement videos")
    return manifest


def generate_neutral(args: argparse.Namespace) -> dict[str, Any]:
    manifest = _load_manifest(args)
    workspace = _workspace_queries(args.workspace)
    authority = verify_archived_authority(args.authority_archive_root, args.media_dir)
    service = _service(authority)
    warmup = service.warmup()
    if warmup:
        raise CalibrationBlocked(f"service warmup failed: {warmup!r}")
    arm_name = "arm2" if "arm2" in service.arms else next(iter(service.arms))
    arm = service.arms[arm_name]
    shot_map = service.shot_map(arm.corpus_dir)
    engine_head = _head()
    expected_ids = manifest["phase5_applicable_query_ids"]
    query_manifest = {row["query_id"]: row for row in manifest["queries"]}
    index_rows = []
    blockers = []
    for position, query_id in enumerate(expected_ids, start=1):
        path = args.out_dir / "neutral" / f"{query_id}.json"
        if path.exists():
            saved = json.loads(path.read_text(encoding="utf-8"))
            validate_neutral_checkpoint(saved)
            if saved.get("metadata", {}).get("engine_head") != engine_head:
                raise CalibrationBlocked(f"stale neutral checkpoint engine for {query_id}")
            index_rows.append(
                {
                    "query_id": query_id,
                    "path": str(path),
                    "sha256": _sha256(path),
                    "checkpoint_digest": saved["checkpoint_digest"],
                }
            )
            print(
                f"R2_NEUTRAL={position}/{len(expected_ids)} QUERY={query_id} CHECKPOINT=REUSED",
                flush=True,
            )
            continue

        row = query_manifest[query_id]
        number = int(row["query_number"])
        query = workspace[number]
        source_text = str(query["btc_source_text"])
        source_sha = str(query["btc_source_sha256"])
        if (
            source_sha != row["semantic_source_sha256"]
            or hashlib.sha256(source_text.encode("utf-8")).hexdigest() != source_sha
        ):
            raise CalibrationBlocked(f"typed source identity mismatch for {query_id}")

        rss_before = _rss_mib()
        started = time.perf_counter()
        legacy_started = time.perf_counter()
        legacy = service.search(
            query_vi=source_text,
            query_en=str(query["search_text_en"]),
            query_id=str(query["query_id"]),
            query_type=str(query["query_type"]),
            enable_search_v2=False,
        )
        legacy_ms = (time.perf_counter() - legacy_started) * 1000.0
        sidecar_started = time.perf_counter()
        sidecar = service._search_v2_sidecar_outcome(
            query_id=str(query["query_id"]),
            query_type=str(query["query_type"]),
            source_text=source_text,
            source_text_sha256=source_sha,
        )
        sidecar_ms = (time.perf_counter() - sidecar_started) * 1000.0
        if sidecar.bundle is None or sidecar.resolver is None:
            blockers.append(
                {
                    "query_id": query_id,
                    "stage": "PHASE2B",
                    "status": sidecar.record.get("status"),
                    "stop_reasons": sidecar.record.get("stop_reasons", []),
                    "reason": "Validated Phase2B bundle is unavailable; no neutral checkpoint can be reconstructed.",
                }
            )
            print(
                f"R2_NEUTRAL={position}/{len(expected_ids)} QUERY={query_id} CHECKPOINT=BLOCKED STOP_REASONS={sidecar.record.get('stop_reasons', [])}",
                flush=True,
            )
            continue
        phase34_started = time.perf_counter()
        aggregation = aggregate_retrieval_bundle(sidecar.bundle)
        temporal = build_temporal_bundle(
            aggregation,
            sidecar.bundle.evidence,
            clues=sidecar.bundle.clues,
        )
        selection = select_refinement_targets(
            temporal,
            source_clues=sidecar.bundle.clues,
            clue_text_by_id=sidecar.clue_text_by_id,
            resolver=sidecar.resolver,
            max_videos=10,
        )
        phase34_ms = (time.perf_counter() - phase34_started) * 1000.0
        within_started = time.perf_counter()
        full_runs = run_within_video_refinement(
            service,
            selection,
            max_frames_per_clue=1,
            max_rows_scored=PHASE5_MAX_ROWS_SCORED,
            arm_name=arm_name,
            embedding_cache=RequestEmbeddingCache(),
            shot_map=shot_map,
            shot_diverse=False,
        )
        within_ms = (time.perf_counter() - within_started) * 1000.0
        total_ms = (time.perf_counter() - started) * 1000.0
        checkpoint = build_neutral_checkpoint(
            query_id=query_id,
            query_type=str(row["query_type"]),
            source=sidecar.bundle,
            aggregation=aggregation,
            temporal=temporal,
            selection=selection,
            full_runs=full_runs,
            legacy_fused=legacy.fused,
            official_row_lookup=lambda video_id, frame_idx: service.frame_row(
                arm.corpus_dir, video_id, frame_idx
            ),
            metadata={
                "engine_head": engine_head,
                "engine_code_hashes": manifest["frozen_artifact_hashes"],
                "source_identity_sha256": source_sha,
                "source_bundle_digest": sidecar.bundle.canonical_digest,
                "aggregation_digest": canonical_sha256(aggregation.to_record()),
                "temporal_digest": canonical_sha256(temporal.to_record()),
                "authority": authority,
                "frame_resolver_corpus": arm.corpus_dir,
                "frame_resolver_class": "AuthoritativeFrameResolver",
                "model_encoder": arm.encoder,
                "model_query_source": arm.query_source,
                "phase5_max_rows_scored": PHASE5_MAX_ROWS_SCORED,
            },
            generation_cost={
                "legacy_ms": legacy_ms,
                "phase2b_ms": sidecar_ms,
                "phase3_phase4_target_ms": phase34_ms,
                "within_video_superset_ms": within_ms,
                "total_ms": total_ms,
                "target_videos": len(selection.admitted_video_ids),
                "target_pairs": len(selection.targets),
                "within_video_calls": len(full_runs.runs),
                "rows_scored": full_runs.rows_scored,
                "rss_mib_before": rss_before,
                "rss_mib_after": _rss_mib(),
                "stop_reasons": list(full_runs.stop_reasons),
            },
        )
        _write_json(path, checkpoint, compact=True)
        index_rows.append(
            {
                "query_id": query_id,
                "path": str(path),
                "sha256": _sha256(path),
                "checkpoint_digest": checkpoint["checkpoint_digest"],
            }
        )
        print(
            f"R2_NEUTRAL={position}/{len(expected_ids)} QUERY={query_id} ROWS={full_runs.rows_scored} CALLS={len(full_runs.runs)} TOTAL_MS={total_ms:.1f}",
            flush=True,
        )

    completed_ids = [row["query_id"] for row in index_rows]
    missing_ids = [query_id for query_id in expected_ids if query_id not in completed_ids]
    index = {
        "schema": CHECKPOINT_INDEX_SCHEMA,
        "engine_head": engine_head,
        "manifest": str(args.manifest),
        "manifest_sha256": _sha256(args.manifest),
        "query_count": len(index_rows),
        "expected_query_ids": expected_ids,
        "completed_query_ids": completed_ids,
        "missing_query_ids": missing_ids,
        "checkpoints": index_rows,
        "blockers": blockers,
        "valid": not missing_ids,
        "main_paired_benchmark_valid": not missing_ids,
    }
    _write_json(args.out_dir / "neutral_checkpoint_index.json", index)
    print(f"NEUTRAL_CHECKPOINT_INDEX={args.out_dir / 'neutral_checkpoint_index.json'}")
    return index


def _load_checkpoints(
    args: argparse.Namespace,
    manifest: Mapping[str, Any],
    *,
    expected_query_ids: list[str] | None = None,
) -> dict[str, Any]:
    checkpoints = {}
    expected = expected_query_ids or manifest["phase5_applicable_query_ids"]
    for query_id in expected:
        path = args.out_dir / "neutral" / f"{query_id}.json"
        if path.exists():
            checkpoints[query_id] = json.loads(path.read_text(encoding="utf-8"))
    validate_checkpoint_set(checkpoints, expected)
    return checkpoints


def replay(args: argparse.Namespace) -> dict[str, Any]:
    manifest = _load_manifest(args)
    checkpoint_index = json.loads(
        (args.out_dir / "neutral_checkpoint_index.json").read_text(encoding="utf-8")
    )
    replay_query_ids = list(checkpoint_index["completed_query_ids"])
    checkpoints = _load_checkpoints(
        args,
        manifest,
        expected_query_ids=replay_query_ids,
    )
    timings: dict[str, list[float]] = {policy.policy_id: [] for policy in PAIRED_POLICIES}
    hashes: dict[str, list[dict[str, str]]] = {policy.policy_id: [] for policy in PAIRED_POLICIES}
    for run_number in (1, 2):
        for policy in PAIRED_POLICIES:
            run_hashes = {}
            started = time.perf_counter()
            for query_id in replay_query_ids:
                output, _ = replay_policy(checkpoints[query_id], policy)
                path = (
                    args.out_dir
                    / "replays"
                    / policy.policy_id.lower()
                    / f"run-{run_number}"
                    / f"{query_id}.json"
                )
                _write_json(path, output, compact=True)
                run_hashes[query_id] = _sha256(path)
            elapsed_ms = (time.perf_counter() - started) * 1000.0
            timings[policy.policy_id].append(elapsed_ms)
            hashes[policy.policy_id].append(run_hashes)
            print(
                f"R2_POLICY_REPLAY={policy.policy_id} RUN={run_number} QUERIES={len(run_hashes)} MS={elapsed_ms:.1f}",
                flush=True,
            )

    baseline_identical = hashes[BASELINE_5X1.policy_id][0] == hashes[BASELINE_5X1.policy_id][1]
    candidate_identical = hashes[CANDIDATE_10X1.policy_id][0] == hashes[CANDIDATE_10X1.policy_id][1]
    summary = {
        "schema": REPLAY_SUMMARY_SCHEMA,
        "manifest_sha256": _sha256(args.manifest),
        "query_count": len(checkpoints),
        "expected_query_count": manifest["phase5_applicable_query_count"],
        "query_ids": replay_query_ids,
        "missing_query_ids": checkpoint_index["missing_query_ids"],
        "blockers": checkpoint_index["blockers"],
        "main_paired_benchmark_valid": checkpoint_index["main_paired_benchmark_valid"],
        "same_checkpoint_feeds_both_policies": True,
        "only_policy_difference_max_videos": policy_difference_only_max_videos(),
        "baseline_replay_byte_identical": baseline_identical,
        "candidate_replay_byte_identical": candidate_identical,
        "policy_hashes": hashes,
        "replay_ms": timings,
    }
    if not baseline_identical or not candidate_identical:
        raise CalibrationBlocked("paired policy replay is not byte-identical")
    _write_json(args.out_dir / "replay_summary.json", summary)
    print(f"R2_REPLAY_SUMMARY={args.out_dir / 'replay_summary.json'}")
    return summary


def _policy_outputs(
    args: argparse.Namespace,
    query_ids: list[str],
    policy_id: str,
) -> dict[str, Any]:
    outputs = {}
    for query_id in query_ids:
        path = args.out_dir / "replays" / policy_id.lower() / "run-1" / f"{query_id}.json"
        outputs[query_id] = json.loads(path.read_text(encoding="utf-8"))
    return outputs


def score(args: argparse.Namespace) -> dict[str, Any]:
    manifest = _load_manifest(args)
    replay_summary = json.loads((args.out_dir / "replay_summary.json").read_text(encoding="utf-8"))
    if not (
        replay_summary.get("baseline_replay_byte_identical")
        and replay_summary.get("candidate_replay_byte_identical")
    ):
        raise CalibrationBlocked("cannot score non-deterministic paired outputs")
    completed_query_ids = list(replay_summary["query_ids"])
    baseline = _policy_outputs(args, completed_query_ids, BASELINE_5X1.policy_id)
    candidate = _policy_outputs(args, completed_query_ids, CANDIDATE_10X1.policy_id)
    all_records = load_silver_gt(args.fixture)
    records = tuple(
        record
        for record in all_records
        if record.query_id in completed_query_ids or record.query_type == "TRAKE"
    )
    authority = verify_archived_authority(args.authority_archive_root, args.media_dir)
    shot_map = load_shot_map(authority["so400m_corpus_dir"])
    result = score_paired_outputs(
        records,
        baseline,
        candidate,
        reference_shot_map=shot_map,
    )

    def cost(outputs: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
        rows = sum(int(output["cost"]["rows_scored"]) for output in outputs.values())
        calls = sum(int(output["cost"]["within_video_calls"]) for output in outputs.values())
        return {
            "target_videos": sum(
                int(output["cost"]["target_videos"]) for output in outputs.values()
            ),
            "within_video_calls": calls,
            "rows_scored": rows,
            "truncated_queries": sum(
                bool(output["cost"]["truncated"]) for output in outputs.values()
            ),
        }

    result["baseline_expected_live_cost"] = cost(baseline)
    result["candidate_expected_live_cost"] = cost(candidate)
    result["replay_cost_ms"] = replay_summary["replay_ms"]
    result["old_holdout_reused"] = False
    result["official_gt"] = False
    result["evaluation_mode"] = "RETROSPECTIVE_SILVER_REFERENCE_PAIRED_BENCHMARK"
    result["expected_applicable_query_count"] = manifest["phase5_applicable_query_count"]
    result["evaluated_applicable_query_count"] = len(completed_query_ids)
    result["missing_query_ids"] = replay_summary["missing_query_ids"]
    result["blockers"] = replay_summary["blockers"]
    result["main_paired_benchmark_valid"] = replay_summary["main_paired_benchmark_valid"]
    by_id = {record.query_id: record for record in all_records}
    for query_id in replay_summary["missing_query_ids"]:
        record = by_id[query_id]
        result["paired_rows"].append(
            {
                "query_id": query_id,
                "query_type": record.query_type,
                "silver_reference_video": record.video_id,
                "silver_reference_frame": record.mapped_frame_ids[0],
                "baseline_video_present": None,
                "candidate_video_present": None,
                "baseline_nearest_frame_delta": None,
                "candidate_nearest_frame_delta": None,
                "baseline_final_rank": None,
                "candidate_final_rank": None,
                "baseline_top5": None,
                "candidate_top5": None,
                "baseline_top20": None,
                "candidate_top20": None,
                "baseline_top100": None,
                "candidate_top100": None,
                "baseline_same_shot": None,
                "candidate_same_shot": None,
                "winner": "UNRESOLVED",
                "regression_severity": "UNRESOLVED",
                "notes": "Neutral checkpoint unavailable: REQUIRED_CLUES_EXCEED_CAP.",
            }
        )
    result["paired_rows"].sort(key=lambda row: int(row["query_id"][1:]))
    result["unresolved_count"] += len(replay_summary["missing_query_ids"])
    result["result_digest"] = canonical_sha256(result)

    candidate_better = any(
        result["candidate"][metric] > result["baseline"][metric]
        for metric in ("reference_video_hit", "top1", "top5", "top20", "top50", "top100")
    )
    multi_query_benefit = result["candidate_win_count"] >= 2
    regressions_bounded = (
        result["severe_candidate_regressions"] == 0
        and result["candidate_win_count"] >= result["baseline_win_count"]
    )
    baseline_rows = max(1, result["baseline_expected_live_cost"]["rows_scored"])
    cost_practical = (
        result["candidate_expected_live_cost"]["rows_scored"] <= baseline_rows * 2
        and result["candidate_expected_live_cost"]["rows_scored"]
        <= PHASE5_MAX_ROWS_SCORED * result["applicable_query_count"]
    )
    if not result["main_paired_benchmark_valid"]:
        recommendation = "INCONCLUSIVE"
    elif candidate_better and multi_query_benefit and regressions_bounded and cost_practical:
        recommendation = "RECOMMEND_10X1"
    elif result["unresolved_count"] or not result["applicable_query_count"]:
        recommendation = "INCONCLUSIVE"
    else:
        recommendation = "KEEP_5X1"
    result["recommendation_before_historical_regression"] = recommendation
    result["production_config_changed"] = False

    _write_json(args.out_dir / "paired_result.json", result)
    csv_path = args.out_dir / "paired_query_table.csv"
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(result["paired_rows"][0]))
        writer.writeheader()
        writer.writerows(result["paired_rows"])
    print(f"R2_PAIRED_RESULT={args.out_dir / 'paired_result.json'}")
    print(f"R2_PAIRED_TABLE={csv_path}")
    print(f"PHASE5_PRELIMINARY_RECOMMENDATION={recommendation}")
    return result


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("freeze", "generate", "replay", "score", "all"))
    parser.add_argument(
        "--fixture", type=Path, default=Path("tests/fixtures/aic_r2_silver_gt_v1.jsonl")
    )
    parser.add_argument(
        "--workspace",
        type=Path,
        default=Path("runs/workspaces/ws-20260828-123645-6ca82a/workspace.json"),
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path("docs/Reports/Round2/data/r2_retrospective_paired_phase5_manifest_v2.json"),
    )
    parser.add_argument(
        "--protocol",
        type=Path,
        default=Path("docs/Reports/Round2/data/r2_retrospective_paired_phase5_protocol_v2.json"),
    )
    parser.add_argument(
        "--old-holdout-marker",
        type=Path,
        default=Path("runs/r2-silver-calibration/HOLDOUT_OPENED.json"),
    )
    parser.add_argument(
        "--submission-dir", type=Path, default=Path(r"C:\Users\Admin\Downloads\submission14_8")
    )
    parser.add_argument(
        "--submission-zip",
        type=Path,
        default=Path(r"C:\Users\Admin\Downloads\submission14_8.zip"),
    )
    parser.add_argument("--out-dir", type=Path, default=Path("runs/r2-retrospective-phase5-paired"))
    parser.add_argument(
        "--authority-archive-root",
        type=Path,
        default=Path(r"D:\AIC_Authority_Archive\SearchV2_Phase2B_LockedInputs_2026-08-27"),
    )
    parser.add_argument(
        "--media-dir",
        type=Path,
        default=Path(
            r"C:\Users\Admin\AppData\Local\Temp\aic_p2b_latency_gov_20260827\recovery\data\media-info-aic25-b1\media-info"
        ),
    )
    return parser


def main() -> int:
    args = _parser().parse_args()
    if args.mode in {"freeze", "all"}:
        freeze_manifest(args)
    if args.mode in {"generate", "all"}:
        generate_neutral(args)
    if args.mode in {"replay", "all"}:
        replay(args)
    if args.mode in {"score", "all"}:
        score(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
