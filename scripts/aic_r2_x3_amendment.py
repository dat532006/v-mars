"""Run the frozen R2 X3 causal ledger and paired rank-protection ablation."""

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
from backend.aic.r2_paired_phase5 import (
    canonical_json_bytes,
    canonical_sha256,
    validate_checkpoint_set,
)
from backend.aic.r2_silver import load_silver_gt
from backend.aic.r2_x3_amendment import (
    A0_CURRENT_X3,
    A1_PREFIX_K5,
    A2_PREFIX_K10,
    X3_POLICIES,
    replay_x3_policy,
    score_x3_outputs,
)
from backend.aic.search_v2.localization import (
    PHASE5_CONTEST_MAX_FRAMES_PER_CLUE,
    PHASE5_CONTEST_MAX_REFINEMENT_VIDEOS,
)

REUSE_MANIFEST_SCHEMA = "aic.r2.x3_amendment_reuse_manifest.v1"
REPLAY_SUMMARY_SCHEMA = "aic.r2.x3_amendment_replay_summary.v1"


class AmendmentBlocked(RuntimeError):
    """The study cannot proceed from exact frozen authority."""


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


def _load(args: argparse.Namespace) -> tuple[list[str], dict[str, Any], dict[str, Any]]:
    index = json.loads(args.checkpoint_index.read_text(encoding="utf-8"))
    query_ids = list(index["expected_query_ids"])
    checkpoints = {
        query_id: json.loads(
            (args.checkpoint_root / "neutral" / f"{query_id}.json").read_text(encoding="utf-8")
        )
        for query_id in query_ids
    }
    validate_checkpoint_set(checkpoints, query_ids)
    return query_ids, checkpoints, index


def verify(args: argparse.Namespace) -> dict[str, Any]:
    protocol = json.loads(args.protocol.read_text(encoding="utf-8"))
    query_ids, checkpoints, index = _load(args)
    if not protocol["frozen_before_silver_scoring"]:
        raise AmendmentBlocked("policy protocol is not frozen")
    code_policies = [policy.to_record() for policy in X3_POLICIES]
    protocol_policies = [
        {
            key: value
            for key, value in policy.items()
            if key not in {"policy_hash", "protected_order"}
        }
        for policy in protocol["policies"]
    ]
    if code_policies != protocol_policies:
        raise AmendmentBlocked("policy code drifted from frozen protocol")
    for policy, frozen in zip(X3_POLICIES, protocol["policies"], strict=True):
        if canonical_sha256(policy.to_record()) != frozen["policy_hash"]:
            raise AmendmentBlocked(f"policy hash drifted: {policy.policy_id}")
    if protocol["candidate_count"] != 2 or protocol["a3_status"] != "NOT_JUSTIFIED_BY_PHASE_A":
        raise AmendmentBlocked("candidate set was expanded after Phase A")
    if PHASE5_CONTEST_MAX_REFINEMENT_VIDEOS != 5 or PHASE5_CONTEST_MAX_FRAMES_PER_CLUE != 1:
        raise AmendmentBlocked("production 5x1 policy drifted")
    if _sha256(args.checkpoint_index) != protocol["source_checkpoint_index_sha256"]:
        raise AmendmentBlocked("checkpoint index digest drifted")
    if _sha256(args.fixture) != protocol["source_silver_fixture_sha256"]:
        raise AmendmentBlocked("Silver fixture digest drifted")
    for raw_path, expected in protocol["code_sha256"].items():
        if _sha256(Path(raw_path)) != expected:
            raise AmendmentBlocked(f"frozen policy code drifted: {raw_path}")
    index_by_id = {row["query_id"]: row for row in index["checkpoints"]}
    for query_id in query_ids:
        path = args.checkpoint_root / "neutral" / f"{query_id}.json"
        if _sha256(path) != index_by_id[query_id]["sha256"]:
            raise AmendmentBlocked(f"checkpoint file drifted: {query_id}")
        if checkpoints[query_id]["checkpoint_digest"] != index_by_id[query_id]["checkpoint_digest"]:
            raise AmendmentBlocked(f"checkpoint payload drifted: {query_id}")

    manifest = {
        "schema": REUSE_MANIFEST_SCHEMA,
        "start_branch": _git("branch", "--show-current"),
        "start_head": _git("rev-parse", "HEAD"),
        "origin_phase2_plus": _git("rev-parse", "origin/phase2-plus"),
        "query_ids": query_ids,
        "query_count": len(query_ids),
        "current_phase5_policy": "5x1",
        "checkpoint_reuse_safe": True,
        "same_upstream_evidence": True,
        "same_x3_input_occurrences": True,
        "additional_runtime_required": "NONE",
        "retrieval_or_model_calls": 0,
        "protocol": str(args.protocol),
        "protocol_sha256": _sha256(args.protocol),
        "checkpoint_index": str(args.checkpoint_index),
        "checkpoint_index_sha256": _sha256(args.checkpoint_index),
        "silver_fixture": str(args.fixture),
        "silver_fixture_sha256": _sha256(args.fixture),
        "production_x3_changed": False,
        "current_x3_default_unchanged": True,
    }
    _write_json(args.out_dir / "reuse_manifest.json", manifest)
    print("X3_INPUT_REUSE_SAFE=true")
    print("ADDITIONAL_RUNTIME_REQUIRED=NONE")
    return manifest


def ledger(args: argparse.Namespace) -> dict[str, Any]:
    query_ids, checkpoints, _ = _load(args)
    ledgers = {}
    for query_id in query_ids:
        _, current = replay_x3_policy(checkpoints[query_id], A0_CURRENT_X3)
        current["query_id"] = query_id
        current["query_type"] = checkpoints[query_id]["query_type"]
        current["checkpoint_digest"] = checkpoints[query_id]["checkpoint_digest"]
        ledgers[query_id] = current
    _write_text(
        args.out_dir / "stage_ledger.jsonl",
        "".join(
            json.dumps(ledgers[query_id], ensure_ascii=False, sort_keys=True, separators=(",", ":"))
            + "\n"
            for query_id in query_ids
        ),
    )
    summary = {
        "query_count": len(query_ids),
        "query_ids": query_ids,
        "rrf_k": 3,
        "stage_order": next(iter(ledgers.values()))["stage_order"],
        "stage_ledger_sha256": _sha256(args.out_dir / "stage_ledger.jsonl"),
        "valid": all(row["counts"]["final_count"] == 100 for row in ledgers.values()),
    }
    _write_json(args.out_dir / "stage_ledger_summary.json", summary)
    print(f"X3_STAGE_LEDGER_VALID={str(summary['valid']).lower()}")
    return summary


def replay(args: argparse.Namespace) -> dict[str, Any]:
    query_ids, checkpoints, _ = _load(args)
    hashes: dict[str, list[dict[str, str]]] = {policy.policy_id: [] for policy in X3_POLICIES}
    timings: dict[str, list[float]] = {policy.policy_id: [] for policy in X3_POLICIES}
    memory: dict[str, list[dict[str, float | None]]] = {
        policy.policy_id: [] for policy in X3_POLICIES
    }
    membership_differences: dict[str, int] = {policy.policy_id: 0 for policy in X3_POLICIES}
    for run_number in (1, 2):
        for policy in X3_POLICIES:
            started = time.perf_counter()
            before = _rss_mib()
            run_hashes = {}
            for query_id in query_ids:
                output, _ = replay_x3_policy(checkpoints[query_id], policy)
                path = (
                    args.out_dir
                    / "replays"
                    / policy.policy_id.lower()
                    / f"run-{run_number}"
                    / f"{query_id}.json"
                )
                _write_json(path, output, compact=True)
                run_hashes[query_id] = _sha256(path)
                membership_differences[policy.policy_id] += int(
                    output["cost"]["final_membership_difference_from_a0"]
                )
            timings[policy.policy_id].append((time.perf_counter() - started) * 1000.0)
            memory[policy.policy_id].append({"rss_mib_before": before, "rss_mib_after": _rss_mib()})
            hashes[policy.policy_id].append(run_hashes)
    identical = {
        policy.policy_id: hashes[policy.policy_id][0] == hashes[policy.policy_id][1]
        for policy in X3_POLICIES
    }
    if not all(identical.values()):
        raise AmendmentBlocked("X3 replay was not byte-identical")
    if any(membership_differences.values()):
        raise AmendmentBlocked("an X3 amendment changed final top100 membership")
    summary = {
        "schema": REPLAY_SUMMARY_SCHEMA,
        "query_count": len(query_ids),
        "query_ids": query_ids,
        "replay_byte_identical": identical,
        "output_hashes": hashes,
        "replay_ms": timings,
        "memory_diagnostic": memory,
        "membership_difference_count": membership_differences,
        "retrieval_or_model_calls": 0,
        "same_upstream_evidence": True,
        "same_x3_input_occurrences": True,
    }
    _write_json(args.out_dir / "replay_summary.json", summary)
    for policy in X3_POLICIES:
        print(f"{policy.policy_id}_REPLAY_BYTE_IDENTICAL=true")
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


def _load_ledgers(args: argparse.Namespace) -> dict[str, Any]:
    return {
        row["query_id"]: row
        for row in (
            json.loads(line)
            for line in (args.out_dir / "stage_ledger.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        )
    }


def _dominant_cause(row: Mapping[str, Any]) -> str:
    dedup, rrf, diversity, final = (
        row["rank_after_identity_dedup"],
        row["rrf_rank"],
        row["shot_diversity_rank"],
        row["final_rank"],
    )
    if dedup is None:
        return "OTHER"
    if rrf is None or rrf - dedup >= 10:
        return "RRF_SCORE_BURY"
    if diversity is None or diversity - rrf >= 10:
        return "SHOT_DIVERSITY_REORDER"
    if final is None or final - diversity >= 10:
        return "FINAL_CUT"
    return "OTHER"


def score(args: argparse.Namespace) -> dict[str, Any]:
    query_ids, _, _ = _load(args)
    replay_summary = json.loads((args.out_dir / "replay_summary.json").read_text(encoding="utf-8"))
    if not all(replay_summary["replay_byte_identical"].values()):
        raise AmendmentBlocked("cannot score non-deterministic replays")
    outputs = {
        policy.policy_id: _outputs(args, query_ids, policy.policy_id) for policy in X3_POLICIES
    }
    ledgers = _load_ledgers(args)
    records = load_silver_gt(args.fixture)
    traces = json.loads(args.boundary_traces.read_text(encoding="utf-8"))
    reference_shots = {
        str(trace["query_id"]): int(trace["reference"]["shot_id"]) for trace in traces
    }
    result = score_x3_outputs(records, outputs, ledgers, reference_shot_by_query=reference_shots)
    for row in result["query_rows"]:
        if row["best_source_rank"] is None:
            row["mechanical_explanation"] = "EXACT_IDENTITY_ABSENT_FROM_X3_INPUT"
        elif row["rrf_rank"] is None:
            row["mechanical_explanation"] = "FINAL_CUT"
        elif row["rrf_rank"] - row["rank_after_identity_dedup"] >= 10:
            row["mechanical_explanation"] = "RRF_SCORE_BURY"
        elif row["shot_diversity_rank"] - row["rrf_rank"] >= 10:
            row["mechanical_explanation"] = "SHOT_DIVERSITY_REORDER"
        else:
            row["mechanical_explanation"] = "NO_MATERIAL_X3_SUBSTAGE_BURIAL"
    result.update(
        {
            "evaluation_mode": "RETROSPECTIVE_SILVER_REFERENCE_X3_PAIRED_ABLATION",
            "silver_reference": True,
            "engineering_reference": True,
            "official_gt": False,
            "silver_reference_source": "ORIGINAL_14_8_SUBMISSION",
            "current_phase5_policy": "5x1",
            "same_upstream_evidence": True,
            "same_x3_input_occurrences": True,
            "production_x3_changed": False,
            "current_x3_default_unchanged": True,
            "replay_ms": replay_summary["replay_ms"],
            "memory_diagnostic": replay_summary["memory_diagnostic"],
        }
    )
    anchors = {}
    for query_id in ("q4", "q26", "q1", "q6", "q20"):
        row = next(item for item in result["query_rows"] if item["query_id"] == query_id)
        anchors[query_id] = {**row, "dominant_cause": _dominant_cause(row)}
    result["forensic_anchors"] = anchors
    result["dominant_cause_counts"] = {
        cause: sum(row["dominant_cause"] == cause for row in anchors.values())
        for cause in (
            "RRF_SCORE_BURY",
            "DEDUP_COLLAPSE_EFFECT",
            "SHOT_DIVERSITY_REORDER",
            "FINAL_CUT",
            "CROSS_SOURCE_COMPETITION",
            "SINGLE_SOURCE_HIGH_RANK_NOT_PROTECTED",
            "SOURCE_AGREEMENT_UNDERUSED",
            "OTHER",
        )
    }
    result["secondary_cause_counts"] = {
        "SINGLE_SOURCE_HIGH_RANK_NOT_PROTECTED": sum(
            row["source_count"] == 1
            and row["best_source_rank"] is not None
            and row["best_source_rank"] <= 10
            for row in anchors.values()
        ),
        "SOURCE_AGREEMENT_UNDERUSED": 0,
        "CROSS_SOURCE_COMPETITION": 0,
    }

    def guard(query_id: str) -> dict[str, Any]:
        return next(row for row in result["query_rows"] if row["query_id"] == query_id)

    result["guards"] = {query_id: guard(query_id) for query_id in ("q11", "q28", "q24", "q2")}
    a1 = result["paired"][A1_PREFIX_K5.policy_id]
    a2 = result["paired"][A2_PREFIX_K10.policy_id]
    q4, q26 = anchors["q4"], anchors["q26"]
    a1_ok = (
        a1["severe_regressions"] == 0
        and q4["policies"][A1_PREFIX_K5.policy_id]["exact_rank"] <= 5
        and result["metrics"][A1_PREFIX_K5.policy_id]["same_shot_hit"]
        >= result["metrics"][A0_CURRENT_X3.policy_id]["same_shot_hit"]
    )
    a2_ok = (
        a2["severe_regressions"] == 0
        and q4["policies"][A2_PREFIX_K10.policy_id]["exact_rank"] <= 10
        and q26["policies"][A2_PREFIX_K10.policy_id]["exact_rank"] <= 20
        and result["metrics"][A2_PREFIX_K10.policy_id]["same_shot_hit"]
        >= result["metrics"][A0_CURRENT_X3.policy_id]["same_shot_hit"]
    )
    result["recommendation"] = (
        "RECOMMEND_X3_A2" if a2_ok else ("RECOMMEND_X3_A1" if a1_ok else "KEEP_CURRENT_X3")
    )
    result["next_task"] = "INDEPENDENT_X3_AMENDMENT_PROMOTION_REVIEW"
    result["next_task_supporting_query_ids"] = ["q4", "q26", "q1", "q6", "q20"]
    result["result_digest"] = canonical_sha256(result)
    _write_json(args.out_dir / "paired_result.json", result)
    with (args.out_dir / "paired_query_table.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        flattened = []
        for row in result["query_rows"]:
            flat = {key: value for key, value in row.items() if key not in {"policies", "paired"}}
            for policy_id, metrics in row["policies"].items():
                for key, value in metrics.items():
                    flat[f"{policy_id}_{key}"] = value
            for policy_id, metrics in row["paired"].items():
                for key, value in metrics.items():
                    flat[f"{policy_id}_{key}"] = value
            flattened.append(flat)
        writer = csv.DictWriter(handle, fieldnames=list(flattened[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(flattened)
    print(f"X3_RECOMMENDATION={result['recommendation']}")
    return result


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("verify", "ledger", "replay", "score", "all"))
    parser.add_argument(
        "--protocol",
        type=Path,
        default=Path("docs/Reports/Round2/data/r2_x3_causal_amendment_protocol_v1.json"),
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
        "--boundary-traces",
        type=Path,
        default=Path("runs/r2-boundary-x3-diagnostics-official-v4/query_traces.json"),
    )
    parser.add_argument(
        "--fixture", type=Path, default=Path("tests/fixtures/aic_r2_silver_gt_v1.jsonl")
    )
    parser.add_argument(
        "--out-dir", type=Path, default=Path("runs/r2-x3-causal-amendment-ablation")
    )
    return parser


def main() -> int:
    args = _parser().parse_args()
    if args.mode in {"verify", "all"}:
        verify(args)
    if args.mode in {"ledger", "all"}:
        ledger(args)
    if args.mode in {"replay", "all"}:
        replay(args)
    if args.mode in {"score", "all"}:
        score(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
