"""Run the R2 controlled 5x1-versus-5x3 downstream frame-depth replay."""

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
from backend.aic.r2_frame_depth_calibration import (
    BASELINE_5X1,
    CANDIDATE_5X3,
    FRAME_DEPTH_POLICIES,
    MAX_EXPERIMENTAL_LOCALIZATIONS,
    policy_difference_only_max_frames_per_clue,
    replay_frame_depth_policy,
    score_frame_depth_outputs,
)
from backend.aic.r2_paired_phase5 import (
    canonical_json_bytes,
    canonical_sha256,
    validate_checkpoint_set,
)
from backend.aic.r2_silver import load_silver_gt
from backend.aic.search_v2.localization import PHASE5_CONTEST_MAX_FRAMES_PER_CLUE

REUSE_MANIFEST_SCHEMA = "aic.r2.phase5_frame_depth_reuse_manifest.v1"
REPLAY_SUMMARY_SCHEMA = "aic.r2.phase5_frame_depth_replay_summary.v1"


class CalibrationBlocked(RuntimeError):
    """The experiment cannot proceed from the exact frozen authority."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with atomic_write_text(path, newline="\n") as handle:
        handle.write(value)


def _write_json(path: Path, payload: Any, *, compact: bool = False) -> None:
    text = (
        canonical_json_bytes(payload).decode("utf-8")
        if compact
        else json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
    )
    _write_text(path, text + "\n")


def _git(*args: str) -> str:
    return subprocess.check_output(["git", *args], text=True, encoding="utf-8").strip()


def _rss_mib() -> float | None:
    try:
        import psutil

        return psutil.Process().memory_info().rss / (1024 * 1024)
    except (ImportError, OSError):
        return None


def _load_checkpoints(args: argparse.Namespace) -> tuple[list[str], dict[str, Any], dict[str, Any]]:
    source_manifest = json.loads(args.source_manifest.read_text(encoding="utf-8"))
    index = json.loads(args.checkpoint_index.read_text(encoding="utf-8"))
    query_ids = list(index["expected_query_ids"])
    checkpoints = {
        query_id: json.loads(
            (args.checkpoint_root / "neutral" / f"{query_id}.json").read_text(encoding="utf-8")
        )
        for query_id in query_ids
    }
    validate_checkpoint_set(checkpoints, query_ids)
    return query_ids, checkpoints, source_manifest


def verify(args: argparse.Namespace) -> dict[str, Any]:
    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    boundary_manifest = json.loads(args.boundary_manifest.read_text(encoding="utf-8"))
    query_ids, checkpoints, source_manifest = _load_checkpoints(args)
    if protocol.get("only_policy_difference") != "max_frames_per_clue":
        raise CalibrationBlocked("protocol policy difference drifted")
    if [policy.to_record() for policy in FRAME_DEPTH_POLICIES] != protocol.get("policies"):
        raise CalibrationBlocked("code policy definitions drifted from the frozen protocol")
    if not policy_difference_only_max_frames_per_clue():
        raise CalibrationBlocked("policies differ beyond max_frames_per_clue")
    if PHASE5_CONTEST_MAX_FRAMES_PER_CLUE != 1:
        raise CalibrationBlocked("production max_frames_per_clue is no longer one")
    if _sha256(args.source_manifest) != boundary_manifest["source_manifest_sha256"]:
        raise CalibrationBlocked("V3 source manifest digest drifted")
    if _sha256(args.checkpoint_index) != boundary_manifest["source_checkpoint_index_sha256"]:
        raise CalibrationBlocked("V3 harvester index digest drifted")
    if _sha256(args.fixture) != boundary_manifest["source_silver_fixture_sha256"]:
        raise CalibrationBlocked("Silver fixture digest drifted")
    shot_rows = Path(boundary_manifest["source_shot_rows"])
    if _sha256(shot_rows) != boundary_manifest["source_shot_rows_sha256"]:
        raise CalibrationBlocked("authoritative shot-map source drifted")

    code_hashes = {}
    for raw_path, expected in source_manifest["frozen_artifact_hashes"].items():
        path = Path(raw_path)
        actual = _sha256(path)
        if actual != expected:
            raise CalibrationBlocked(f"shared V3 code/fixture drifted: {path}")
        code_hashes[str(path)] = actual

    index_by_id = {
        row["query_id"]: row
        for row in json.loads(args.checkpoint_index.read_text(encoding="utf-8"))["checkpoints"]
    }
    top5_target_pairs = 0
    full_rows = 0
    minimum_depth = None
    source_identities = []
    for query_id in query_ids:
        path = args.checkpoint_root / "neutral" / f"{query_id}.json"
        expected = index_by_id[query_id]
        if _sha256(path) != expected["sha256"]:
            raise CalibrationBlocked(f"checkpoint file digest drifted: {query_id}")
        checkpoint = checkpoints[query_id]
        if checkpoint["checkpoint_digest"] != expected["checkpoint_digest"]:
            raise CalibrationBlocked(f"checkpoint payload digest drifted: {query_id}")
        if checkpoint["metadata"]["engine_head"] != source_manifest["frozen_from_head"]:
            raise CalibrationBlocked(f"checkpoint engine identity drifted: {query_id}")
        admitted = set(checkpoint["target_selection"]["admitted_video_ids"][:5])
        target_keys = {
            (target["video_id"], target["clue_id"])
            for target in checkpoint["target_selection"]["targets"]
            if target["video_id"] in admitted
        }
        runs = {
            (run["target"]["video_id"], run["target"]["clue_id"]): run
            for run in checkpoint["within_video_runs"]
        }
        missing = target_keys - set(runs)
        if missing:
            raise CalibrationBlocked(
                f"top-five target runs missing for {query_id}: {sorted(missing)}"
            )
        for key in target_keys:
            depth = len(runs[key]["observed_candidates"])
            if depth < 3:
                raise CalibrationBlocked(f"top-three evidence missing for {query_id}/{key}")
            minimum_depth = depth if minimum_depth is None else min(minimum_depth, depth)
            full_rows += depth
        top5_target_pairs += len(target_keys)
        source_identities.append(
            {
                "query_id": query_id,
                "source_identity_sha256": checkpoint["metadata"]["source_identity_sha256"],
                "source_bundle_digest": checkpoint["metadata"]["source_bundle_digest"],
                "aggregation_digest": checkpoint["metadata"]["aggregation_digest"],
                "temporal_digest": checkpoint["metadata"]["temporal_digest"],
                "checkpoint_digest": checkpoint["checkpoint_digest"],
            }
        )

    manifest = {
        "schema": REUSE_MANIFEST_SCHEMA,
        "start_branch": _git("branch", "--show-current"),
        "start_head": _git("rev-parse", "HEAD"),
        "origin_phase2_plus": _git("rev-parse", "origin/phase2-plus"),
        "source_engine_head": source_manifest["frozen_from_head"],
        "protocol": str(args.protocol),
        "protocol_sha256": _sha256(args.protocol),
        "source_manifest": str(args.source_manifest),
        "source_manifest_sha256": _sha256(args.source_manifest),
        "checkpoint_index": str(args.checkpoint_index),
        "checkpoint_index_sha256": _sha256(args.checkpoint_index),
        "boundary_manifest": str(args.boundary_manifest),
        "boundary_manifest_sha256": _sha256(args.boundary_manifest),
        "silver_fixture": str(args.fixture),
        "silver_fixture_sha256": _sha256(args.fixture),
        "shot_rows": str(shot_rows),
        "shot_rows_sha256": _sha256(shot_rows),
        "checkpoint_reuse_safe": True,
        "same_upstream_evidence": True,
        "same_phase5_target_videos": True,
        "same_within_video_order": True,
        "no_retrieval_or_model_calls_during_replay": True,
        "only_policy_difference_max_frames_per_clue": True,
        "query_count": len(query_ids),
        "query_ids": query_ids,
        "top5_target_clue_pair_count": top5_target_pairs,
        "minimum_ordered_candidate_depth": minimum_depth,
        "upstream_within_video_rows_scored": full_rows,
        "maximum_experimental_localizations_per_query": MAX_EXPERIMENTAL_LOCALIZATIONS,
        "shared_code_hashes": code_hashes,
        "source_identity_digest": canonical_sha256(source_identities),
        "production_max_frames_per_clue": PHASE5_CONTEST_MAX_FRAMES_PER_CLUE,
        "production_config_changed": False,
    }
    _write_json(args.out_dir / "reuse_manifest.json", manifest)
    print(f"CHECKPOINT_REUSE_SAFE=true QUERIES={len(query_ids)} TOP5_PAIRS={top5_target_pairs}")
    return manifest


def replay(args: argparse.Namespace) -> dict[str, Any]:
    query_ids, checkpoints, _ = _load_checkpoints(args)
    timings = {policy.policy_id: [] for policy in FRAME_DEPTH_POLICIES}
    memory = {policy.policy_id: [] for policy in FRAME_DEPTH_POLICIES}
    hashes = {policy.policy_id: [] for policy in FRAME_DEPTH_POLICIES}
    shared_gates = []
    for run_number in (1, 2):
        per_run_outputs: dict[str, dict[str, Any]] = {}
        for policy in FRAME_DEPTH_POLICIES:
            rss_before = _rss_mib()
            started = time.perf_counter()
            run_hashes = {}
            outputs = {}
            for query_id in query_ids:
                output, _ = replay_frame_depth_policy(checkpoints[query_id], policy)
                path = (
                    args.out_dir
                    / "replays"
                    / policy.policy_id.lower()
                    / f"run-{run_number}"
                    / f"{query_id}.json"
                )
                _write_json(path, output, compact=True)
                run_hashes[query_id] = _sha256(path)
                outputs[query_id] = output
            timings[policy.policy_id].append((time.perf_counter() - started) * 1000.0)
            memory[policy.policy_id].append(
                {"rss_mib_before": rss_before, "rss_mib_after": _rss_mib()}
            )
            hashes[policy.policy_id].append(run_hashes)
            per_run_outputs[policy.policy_id] = outputs
            print(
                f"FRAME_DEPTH_REPLAY={policy.policy_id} RUN={run_number} QUERIES={len(query_ids)} MS={timings[policy.policy_id][-1]:.1f}",
                flush=True,
            )
        for query_id in query_ids:
            baseline = per_run_outputs[BASELINE_5X1.policy_id][query_id]
            candidate = per_run_outputs[CANDIDATE_5X3.policy_id][query_id]
            shared_gates.append(
                baseline["checkpoint_digest"] == candidate["checkpoint_digest"]
                and baseline["shared_evidence"] == candidate["shared_evidence"]
            )

    baseline_identical = hashes[BASELINE_5X1.policy_id][0] == hashes[BASELINE_5X1.policy_id][1]
    candidate_identical = hashes[CANDIDATE_5X3.policy_id][0] == hashes[CANDIDATE_5X3.policy_id][1]
    if not baseline_identical or not candidate_identical:
        raise CalibrationBlocked("paired downstream replay is not byte-identical")
    if not all(shared_gates):
        raise CalibrationBlocked("paired policies did not consume identical upstream evidence")
    summary = {
        "schema": REPLAY_SUMMARY_SCHEMA,
        "query_count": len(query_ids),
        "query_ids": query_ids,
        "same_upstream_evidence": True,
        "same_phase5_target_videos": True,
        "same_within_video_order": True,
        "only_policy_difference_max_frames_per_clue": policy_difference_only_max_frames_per_clue(),
        "baseline_replay_byte_identical": baseline_identical,
        "candidate_replay_byte_identical": candidate_identical,
        "policy_hashes": hashes,
        "replay_ms": timings,
        "memory_diagnostic": memory,
        "retrieval_or_model_calls": 0,
    }
    _write_json(args.out_dir / "replay_summary.json", summary)
    return summary


def _outputs(args: argparse.Namespace, query_ids: list[str], policy_id: str) -> dict[str, Any]:
    return {
        query_id: json.loads(
            (args.out_dir / "replays" / policy_id.lower() / "run-1" / f"{query_id}.json").read_text(
                encoding="utf-8"
            )
        )
        for query_id in query_ids
    }


def _sum_cost(outputs: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    keys = (
        "target_video_count",
        "target_clue_run_count",
        "upstream_within_video_rows_scored",
        "retained_candidate_count",
        "rematch_hypothesis_count",
        "rematch_candidate_count",
        "localization_record_count",
        "localization_unique_identity_count",
        "localization_internal_dedup_count",
        "legacy_candidate_count",
        "cross_source_duplicate_identity_count",
        "x3_input_raw_occurrence_count",
        "x3_input_unique_candidate_count",
        "x3_input_dedup_count",
        "pre_diversity_slot_count",
        "final_slot_count",
        "shot_diversity_position_change_count",
        "shot_diversity_membership_removed_count",
        "shot_diversity_membership_added_count",
        "final_distinct_shot_count",
    )
    return {key: sum(int(output["cost"][key]) for output in outputs.values()) for key in keys}


def score(args: argparse.Namespace) -> dict[str, Any]:
    query_ids, checkpoints, _ = _load_checkpoints(args)
    replay_summary = json.loads((args.out_dir / "replay_summary.json").read_text(encoding="utf-8"))
    if (
        not replay_summary["baseline_replay_byte_identical"]
        or not replay_summary["candidate_replay_byte_identical"]
    ):
        raise CalibrationBlocked("cannot score non-deterministic outputs")
    baseline = _outputs(args, query_ids, BASELINE_5X1.policy_id)
    candidate = _outputs(args, query_ids, CANDIDATE_5X3.policy_id)
    records = load_silver_gt(args.fixture)
    traces = json.loads(args.boundary_traces.read_text(encoding="utf-8"))
    reference_shots = {
        str(trace["query_id"]): int(trace["reference"]["shot_id"]) for trace in traces
    }
    result = score_frame_depth_outputs(
        records,
        checkpoints,
        baseline,
        candidate,
        reference_shot_by_query=reference_shots,
    )
    result["evaluation_mode"] = "RETROSPECTIVE_SILVER_REFERENCE_FRAME_DEPTH_CALIBRATION"
    result["silver_reference"] = True
    result["engineering_reference"] = True
    result["official_gt"] = False
    result["silver_reference_source"] = "ORIGINAL_14_8_SUBMISSION"
    result["baseline_cost"] = _sum_cost(baseline)
    result["candidate_cost"] = _sum_cost(candidate)
    result["downstream_replay_ms"] = replay_summary["replay_ms"]
    result["memory_diagnostic"] = replay_summary["memory_diagnostic"]
    result["upstream_within_video_scoring_cost_changed"] = False
    result["production_config_changed"] = False
    result["production_max_frames_per_clue"] = PHASE5_CONTEST_MAX_FRAMES_PER_CLUE

    aggregate_gain = any(
        result["candidate"][metric] > result["baseline"][metric]
        for metric in ("top1", "top5", "top20", "top50", "top100", "same_shot_hit")
    )
    meaningful = (
        result["candidate_win_count"] >= 2
        and result["candidate_win_count"] > result["baseline_win_count"]
        and aggregate_gain
        and result["extra_exact_reaches_final_via_localization_count"] >= 2
        and result["severe_candidate_regressions"] == 0
        and result["candidate_cost"]["retained_candidate_count"]
        <= MAX_EXPERIMENTAL_LOCALIZATIONS * result["applicable_query_count"]
    )
    recommendation = "RECOMMEND_5X3" if meaningful else "KEEP_5X1"
    result["recommendation"] = recommendation
    if recommendation == "RECOMMEND_5X3":
        next_task = "PHASE5_FRAME_DEPTH_IMPLEMENTATION_PROMOTION_REVIEW"
    elif result["extra_exact_retained_count"]:
        next_task = "X3_AMENDMENT"
    else:
        next_task = "X3_LEGACY_FUSION_DIAGNOSTICS"
    result["next_task"] = next_task
    result["next_task_supporting_query_ids"] = [
        row["query_id"]
        for row in result["causal_ledger"]
        if row["extra_exact_retained"] or row["query_id"] in {"q2", "q4", "q11", "q28"}
    ]
    result["deep_dives"] = {
        query_id: next(row for row in result["causal_ledger"] if row["query_id"] == query_id)
        for query_id in ("q2", "q4", "q11", "q28")
    }
    result["controls"] = {
        query_id: next(row for row in result["causal_ledger"] if row["query_id"] == query_id)
        for query_id in ("q1", "q16", "q26")
    }
    result["result_digest"] = canonical_sha256(result)
    _write_json(args.out_dir / "paired_result.json", result)
    table = args.out_dir / "paired_query_table.csv"
    with table.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=list(result["paired_rows"][0]),
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(result["paired_rows"])
    _write_text(
        args.out_dir / "causal_ledger.jsonl",
        "".join(
            json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
            for row in result["causal_ledger"]
        ),
    )
    print(f"PHASE5_FRAME_DEPTH_RECOMMENDATION={recommendation}")
    print(f"NEXT_TASK={next_task}")
    return result


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify", "replay", "score", "all"))
    parser.add_argument(
        "--protocol",
        type=Path,
        default=Path("docs/Reports/Round2/data/r2_phase5_frame_depth_calibration_protocol_v1.json"),
    )
    parser.add_argument(
        "--source-manifest",
        type=Path,
        default=Path(
            "docs/Reports/Round2/data/r2_retrospective_paired_phase5_closeout_manifest_v3.json"
        ),
    )
    parser.add_argument(
        "--checkpoint-root",
        type=Path,
        default=Path("runs/r2-retrospective-phase5-paired-closeout-28of28"),
    )
    parser.add_argument(
        "--checkpoint-index",
        type=Path,
        default=Path(
            "runs/r2-retrospective-phase5-paired-closeout-28of28/neutral_checkpoint_index.json"
        ),
    )
    parser.add_argument(
        "--boundary-manifest",
        type=Path,
        default=Path("runs/r2-boundary-x3-diagnostics-official-v4/manifest.json"),
    )
    parser.add_argument(
        "--boundary-traces",
        type=Path,
        default=Path("runs/r2-boundary-x3-diagnostics-official-v4/query_traces.json"),
    )
    parser.add_argument(
        "--fixture", type=Path, default=Path("tests/fixtures/aic_r2_silver_gt_v1.jsonl")
    )
    parser.add_argument(
        "--out-dir", type=Path, default=Path("runs/r2-phase5-frame-depth-calibration-5x1-vs-5x3")
    )
    return parser


def main() -> int:
    args = _parser().parse_args()
    if args.mode in {"verify", "all"}:
        verify(args)
    if args.mode in {"replay", "all"}:
        replay(args)
    if args.mode in {"score", "all"}:
        score(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
