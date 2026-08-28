"""Measure Phase 3 and Phase 4 bounds without making any ground-truth claim.

Phase 3 sweeps ``max_videos`` and the named fusion strategies.  Phase 4 sweeps
``beam_width``, ``max_frames_per_step`` and ``order_weight`` on top of the
already-promoted Phase 3 configuration, reusing retrieval bundles that were
built once rather than re-running retrieval for every configuration.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from dataclasses import replace
from pathlib import Path
from typing import Any, Sequence

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.aic.atomic_io import atomic_write_text
from backend.aic.search_v2.aggregation import (
    DEFAULT_FUSION_STRATEGY,
    DEFAULT_MAX_VIDEOS,
    aggregate_retrieval_bundle,
)
from backend.aic.search_v2.interfaces import AggregationBundleV1, RetrievalBundleV1
from backend.aic.search_v2.query_plan import canonical_json_bytes
from backend.aic.search_v2.temporal import build_temporal_bundle

MAX_VIDEOS_SWEEP = (5, 10, 20, 50)
STRATEGY_SWEEP = (
    ("S1", "clue_rrf_sum"),
    ("S2", "normalized_soft_coverage"),
    ("S3", "weighted_coverage_penalty"),
)
#: Phase 4 sweep, fixed by T4.7: 4 x 3 x 3 = 36 configurations.
BEAM_WIDTH_SWEEP = (1, 2, 4, 8)
MAX_FRAMES_PER_STEP_SWEEP = (1, 2, 4)
ORDER_WEIGHT_SWEEP = ("neutral", "linear", "quadratic")

EXPECTED_CURRENT_YEAR_QUERIES = 25
EXPECTED_REGRESSION_CASES = 9
LOCKED_ORIGINAL_MANIFEST_SHA256 = "f603024b033aca77b905a55116b39b525c537b63d7500b5aa8cb01dc89481f46"
DURABLE_MANIFEST_SHA256 = "a3af013ddccb7c8b72e7c39254b31de1c2d1060fb6be8721b0b0f79632c0e454"


class CalibrationBlocked(RuntimeError):
    """Required retrieval authority or artifacts are unavailable."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_archived_authority(archive_root: Path, media_dir: Path) -> dict[str, Any]:
    """Verify the exact locked archive and recovered media before read-only use."""

    archive_root = archive_root.resolve()
    media_dir = media_dir.resolve()
    durable_path = archive_root / "manifest/durable_authority_manifest.json"
    original_path = archive_root / "manifest/original_input_identity_manifest.json"
    if _sha256(durable_path) != DURABLE_MANIFEST_SHA256:
        raise CalibrationBlocked("durable authority manifest SHA-256 mismatch")
    if _sha256(original_path) != LOCKED_ORIGINAL_MANIFEST_SHA256:
        raise CalibrationBlocked("original locked input manifest SHA-256 mismatch")

    durable = json.loads(durable_path.read_text(encoding="utf-8"))
    verified_archive_files = 0
    for entry in durable.get("files", []):
        path = archive_root / entry["archive_relative_path"]
        if (
            entry.get("verification_status") != "EXACT_MATCH"
            or entry.get("archive_sha256") != entry.get("locked_manifest_expected_sha256")
            or path.stat().st_size != entry.get("archive_size")
            or _sha256(path) != entry.get("locked_manifest_expected_sha256")
        ):
            raise CalibrationBlocked(f"archived authority mismatch: {entry['logical_path']}")
        verified_archive_files += 1

    original = json.loads(original_path.read_text(encoding="utf-8"))
    corpus_entries = original.get("corpus", {}).get("files", [])
    objects_meta_entry = next(
        (
            entry
            for entry in corpus_entries
            if entry.get("logical_path") == "data/aic_corpus/objects.meta.json"
        ),
        None,
    )
    if objects_meta_entry is None:
        raise CalibrationBlocked("locked manifest has no objects.meta.json identity")
    objects_meta_path = media_dir.parents[1] / "aic_corpus/objects.meta.json"
    if (
        objects_meta_path.stat().st_size != objects_meta_entry["bytes"]
        or _sha256(objects_meta_path) != objects_meta_entry["sha256"]
    ):
        raise CalibrationBlocked("recovered objects.meta.json mismatch")

    media_entries = original.get("media", {}).get("files", [])
    verified_media_files = 0
    for entry in media_entries:
        path = media_dir / Path(entry["logical_path"]).name
        if path.stat().st_size != entry["bytes"] or _sha256(path) != entry["sha256"]:
            raise CalibrationBlocked(f"recovered media mismatch: {entry['logical_path']}")
        verified_media_files += 1

    if verified_archive_files != 7 or verified_media_files != 873:
        raise CalibrationBlocked("locked runtime input count mismatch after authority verification")

    verified_model_files = 0
    models = original.get("models", [])
    for model in models:
        for entry in model.get("files", []):
            path = Path(entry["resolved_path"])
            if path.stat().st_size != entry["bytes"] or _sha256(path) != entry["sha256"]:
                raise CalibrationBlocked(f"locked model mismatch: {entry['logical_path']}")
            verified_model_files += 1
    if len(models) != 2 or verified_model_files != 21:
        raise CalibrationBlocked("locked model identity count mismatch")

    return {
        "status": "EXACT",
        "archive_root": str(archive_root),
        "media_dir": str(media_dir),
        "durable_manifest_sha256": DURABLE_MANIFEST_SHA256,
        "original_manifest_sha256": LOCKED_ORIGINAL_MANIFEST_SHA256,
        "archive_file_count": verified_archive_files,
        "recovered_corpus_file_count": 1,
        "media_file_count": verified_media_files,
        "runtime_input_count": verified_archive_files + verified_media_files + 1,
        "model_directory_count": len(models),
        "model_file_count": verified_model_files,
        "arm1_corpus_dir": str(archive_root / "files/data/aic_corpus"),
        "so400m_corpus_dir": str(archive_root / "files/data/aic_corpus_so400m_reshot"),
    }


def _jsonl_rows(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def load_current_year_rows(path: Path) -> list[dict[str, Any]]:
    return [row for row in _jsonl_rows(path) if row.get("fixture_class") == "current_year_plan"]


def load_regression_cases(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    cases = payload.get("cases")
    if not isinstance(cases, list):
        raise CalibrationBlocked("Round 1 regression set has no cases list")
    return cases


def build_live_retrieval_bundles(
    rows: Sequence[dict[str, Any]],
    *,
    authority_audit: dict[str, Any] | None = None,
) -> tuple[list[RetrievalBundleV1], list[dict[str, Any]]]:
    from backend.aic.service import DEFAULT_ARMS, AicSearchService

    if authority_audit is None:
        service = AicSearchService()
    else:
        arm1_dir = authority_audit["arm1_corpus_dir"]
        so400m_dir = authority_audit["so400m_corpus_dir"]
        arms = tuple(
            replace(
                arm,
                corpus_dir=arm1_dir if arm.name == "arm1" else so400m_dir,
                objects_index=(
                    str(Path(arm1_dir) / "objects.jsonl")
                    if arm.name == "arm1"
                    else arm.objects_index
                ),
            )
            for arm in DEFAULT_ARMS
        )
        service = AicSearchService(
            arms=arms,
            media_dir=authority_audit["media_dir"],
            verify_hash=False,
        )
    print("RETRIEVAL_WARMUP=STARTED", flush=True)
    warmup_errors = service.warmup()
    if warmup_errors:
        raise CalibrationBlocked(f"retrieval warmup failed: {warmup_errors!r}")
    print("RETRIEVAL_WARMUP=PASS", flush=True)
    bundles: list[RetrievalBundleV1] = []
    build_metrics: list[dict[str, Any]] = []
    for index, row in enumerate(rows, start=1):
        started = time.perf_counter()
        outcome = service._search_v2_sidecar_outcome(
            query_id=row["query_id"],
            query_type=row["query_type"],
            source_text=row["source_text"],
            source_text_sha256=row["source_sha256"],
        )
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        if outcome.bundle is None:
            raise CalibrationBlocked(
                f"{row['query_id']} produced no validated RetrievalBundleV1 "
                f"(status={outcome.record.get('status')!r}, "
                f"stop_reasons={outcome.record.get('stop_reasons')!r})"
            )
        outcome.bundle.validate()
        bundles.append(outcome.bundle)
        build_metrics.append(
            {
                "query_id": row["query_id"],
                "status": outcome.bundle.status,
                "candidate_count": len(outcome.bundle.candidates),
                "evidence_count": len(outcome.bundle.evidence),
                "elapsed_ms": elapsed_ms,
            }
        )
        print(
            f"RETRIEVAL_BUILD={index}/{len(rows)} QUERY_ID={row['query_id']} "
            f"STATUS={outcome.bundle.status} ELAPSED_MS={elapsed_ms:.3f}",
            flush=True,
        )
    return bundles, build_metrics


def _validate_output_dir(output_dir: Path) -> Path:
    resolved = output_dir.resolve()
    backend_dir = (Path(__file__).resolve().parents[1] / "backend").resolve()
    if resolved == backend_dir or backend_dir in resolved.parents:
        raise CalibrationBlocked("calibration output must not be written under backend/")
    return resolved


def run_sweep(
    *,
    bundles: Sequence[RetrievalBundleV1],
    regression_cases: Sequence[dict[str, Any]],
    output_dir: Path,
    max_videos_values: Sequence[int] = MAX_VIDEOS_SWEEP,
    strategies: Sequence[tuple[str, str]] = STRATEGY_SWEEP,
    retrieval_metrics: Sequence[dict[str, Any]] = (),
    authority_audit: dict[str, Any] | None = None,
) -> dict[str, Any]:
    output_dir = _validate_output_dir(output_dir)
    regression_by_query = {case["query_id"]: case for case in regression_cases}
    measurements: list[dict[str, Any]] = []

    for bundle in bundles:
        distinct_videos_before_cut = len({item.frame.video_id for item in bundle.evidence})
        case = regression_by_query.get(bundle.query.query_id)
        submitted_video_id = (
            case.get("round1_submitted", {}).get("video_id") if case is not None else None
        )
        expected_ground_truth = case.get("expected_ground_truth") if case is not None else None
        for max_videos in max_videos_values:
            for strategy_id, strategy in strategies:
                started = time.perf_counter()
                output = aggregate_retrieval_bundle(
                    bundle,
                    strategy=strategy,
                    required_clue_penalty=1.0,
                    max_videos=max_videos,
                )
                elapsed_ms = (time.perf_counter() - started) * 1000.0
                output.validate()
                video_rank = next(
                    (
                        rank
                        for rank, video in enumerate(output.videos, start=1)
                        if video.video_id == submitted_video_id
                    ),
                    None,
                )
                measurements.append(
                    {
                        "query_id": bundle.query.query_id,
                        "strategy_id": strategy_id,
                        "fusion_strategy": strategy,
                        "required_clue_penalty": 1.0,
                        "max_videos": max_videos,
                        "status": output.status,
                        "distinct_videos_before_cut": distinct_videos_before_cut,
                        "returned_videos": len(output.videos),
                        "source_truncated": bundle.bounds.truncated,
                        "phase3_video_bound_truncated": (distinct_videos_before_cut > max_videos),
                        "truncated": output.bounds.truncated,
                        "elapsed_ms": elapsed_ms,
                        "round1_submitted_video_id": submitted_video_id,
                        "video_rank_of_round1_submission": video_rank,
                        "expected_ground_truth": expected_ground_truth,
                    }
                )

    combination_summary: list[dict[str, Any]] = []
    for max_videos in max_videos_values:
        for strategy_id, strategy in strategies:
            rows = [
                row
                for row in measurements
                if row["max_videos"] == max_videos and row["strategy_id"] == strategy_id
            ]
            regression_rows = [row for row in rows if row["round1_submitted_video_id"] is not None]
            observed_ranks = [
                row["video_rank_of_round1_submission"]
                for row in regression_rows
                if row["video_rank_of_round1_submission"] is not None
            ]
            combination_summary.append(
                {
                    "strategy_id": strategy_id,
                    "fusion_strategy": strategy,
                    "required_clue_penalty": 1.0,
                    "max_videos": max_videos,
                    "query_count": len(rows),
                    "regression_case_count": len(regression_rows),
                    "round1_submission_in_bound_count": len(observed_ranks),
                    "round1_submission_not_observed_count": len(regression_rows)
                    - len(observed_ranks),
                    "worst_observed_round1_submission_rank": max(observed_ranks, default=None),
                    "phase3_video_bound_truncated_query_count": sum(
                        bool(row["phase3_video_bound_truncated"]) for row in rows
                    ),
                    "phase3_video_bound_truncated_rate": (
                        sum(bool(row["phase3_video_bound_truncated"]) for row in rows) / len(rows)
                        if rows
                        else None
                    ),
                    "source_truncated_query_count": sum(
                        bool(row["source_truncated"]) for row in rows
                    ),
                    "truncated_query_count": sum(bool(row["truncated"]) for row in rows),
                    "mean_aggregation_elapsed_ms": (
                        sum(float(row["elapsed_ms"]) for row in rows) / len(rows) if rows else None
                    ),
                }
            )

    summary = {
        "status": "MEASURED_AWAITING_HUMAN_DECISION",
        "metric_name": "video_rank_of_round1_submission",
        "metric_is_accuracy": False,
        "ground_truth_available": False,
        "evidence_limit": (
            "round1_submitted.video_id is an operator selection, not BTC ground truth"
        ),
        "retrieval_build_count": len(bundles),
        "aggregation_run_count": len(measurements),
        "regression_case_count": len(regression_cases),
        "max_videos_sweep": list(max_videos_values),
        "strategy_sweep": [item[0] for item in strategies],
        "required_clue_penalty": 1.0,
        "human_decision_pending": True,
        "combination_summary": combination_summary,
        "retrieval_metrics": list(retrieval_metrics),
        "authority_audit": authority_audit,
    }

    with atomic_write_text(output_dir / "retrieval_bundles.jsonl", newline="\n") as handle:
        for bundle in bundles:
            handle.write(canonical_json_bytes(bundle.to_record()).decode("utf-8") + "\n")
    with atomic_write_text(output_dir / "aggregation_measurements.jsonl", newline="\n") as handle:
        for row in measurements:
            handle.write(canonical_json_bytes(row).decode("utf-8") + "\n")
    with atomic_write_text(output_dir / "summary.json", newline="\n") as handle:
        handle.write(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    return summary


def load_retrieval_bundles(path: Path) -> list[RetrievalBundleV1]:
    """Load retrieval bundles a previous run already built and validated."""

    bundles = [RetrievalBundleV1.from_record(row) for row in _jsonl_rows(path)]
    for bundle in bundles:
        bundle.validate()
    if not bundles:
        raise CalibrationBlocked(f"no retrieval bundles in {path}")
    return bundles


def _phase4_ordering_stats(hypotheses: Sequence[Any]) -> dict[str, Any]:
    """Directly measurable ordering statistics, with no derived quality claim."""

    if not hypotheses:
        return {
            "mean_order_term": None,
            "mean_coverage_term": None,
            "order_violation_count": 0,
            "order_violation_rate": None,
            "full_coverage_count": 0,
            "mean_step_count": None,
            "max_repeat_positions": None,
        }
    order_terms = [float(item.extensions["order_term"]) for item in hypotheses]
    coverage_terms = [float(item.extensions["coverage_term"]) for item in hypotheses]
    violations = sum(1 for item in hypotheses if item.extensions["order_violation"])
    repeats = [
        count
        for item in hypotheses
        for count in dict(item.extensions.get("repeat_candidates", {})).values()
    ]
    return {
        "mean_order_term": sum(order_terms) / len(order_terms),
        "mean_coverage_term": sum(coverage_terms) / len(coverage_terms),
        "order_violation_count": violations,
        "order_violation_rate": violations / len(hypotheses),
        "full_coverage_count": sum(1 for value in coverage_terms if value == 1.0),
        "mean_step_count": sum(len(item.steps) for item in hypotheses) / len(hypotheses),
        "max_repeat_positions": max(repeats, default=None),
    }


def run_phase4_sweep(
    *,
    bundles: Sequence[RetrievalBundleV1],
    regression_cases: Sequence[dict[str, Any]],
    output_dir: Path,
    beam_widths: Sequence[int] = BEAM_WIDTH_SWEEP,
    max_frames_values: Sequence[int] = MAX_FRAMES_PER_STEP_SWEEP,
    order_weights: Sequence[str] = ORDER_WEIGHT_SWEEP,
    aggregation_strategy: str = DEFAULT_FUSION_STRATEGY,
    max_videos: int = DEFAULT_MAX_VIDEOS,
) -> dict[str, Any]:
    """Sweep the three Phase 4 parameters over pre-built retrieval bundles.

    Phase 3 aggregation runs once per query and is reused by every Phase 4
    configuration, so the sweep measures Phase 4 rather than re-measuring
    retrieval.
    """

    output_dir = _validate_output_dir(output_dir)
    regression_by_query = {case["query_id"]: case for case in regression_cases}

    aggregations: list[tuple[RetrievalBundleV1, AggregationBundleV1]] = []
    for bundle in bundles:
        aggregation = aggregate_retrieval_bundle(
            bundle,
            strategy=aggregation_strategy,
            required_clue_penalty=1.0,
            max_videos=max_videos,
        )
        aggregation.validate()
        aggregations.append((bundle, aggregation))

    measurements: list[dict[str, Any]] = []
    for bundle, aggregation in aggregations:
        case = regression_by_query.get(bundle.query.query_id)
        submitted_video_id = (
            case.get("round1_submitted", {}).get("video_id") if case is not None else None
        )
        expected_ground_truth = case.get("expected_ground_truth") if case is not None else None
        for beam_width in beam_widths:
            for max_frames_per_step in max_frames_values:
                for order_weight in order_weights:
                    started = time.perf_counter()
                    temporal = build_temporal_bundle(
                        aggregation,
                        bundle.evidence,
                        beam_width=beam_width,
                        max_frames_per_step=max_frames_per_step,
                        order_weight=order_weight,
                    )
                    elapsed_ms = (time.perf_counter() - started) * 1000.0
                    temporal.validate()

                    video_rank = next(
                        (
                            rank
                            for rank, hypothesis in enumerate(temporal.hypotheses, start=1)
                            if hypothesis.video_id == submitted_video_id
                        ),
                        None,
                    )
                    # A wider beam emits more hypotheses per video, which inflates
                    # hypothesis-level rank for mechanical reasons rather than for
                    # ranking-quality reasons.  Collapsing to each video best
                    # hypothesis gives a rank comparable across beam widths.
                    video_order: list[str] = []
                    for hypothesis in temporal.hypotheses:
                        if hypothesis.video_id not in video_order:
                            video_order.append(hypothesis.video_id)
                    collapsed_rank = (
                        video_order.index(submitted_video_id) + 1
                        if submitted_video_id in video_order
                        else None
                    )
                    row = {
                        "query_id": bundle.query.query_id,
                        "query_type": bundle.query.query_type,
                        "beam_width": beam_width,
                        "max_frames_per_step": max_frames_per_step,
                        "order_weight": order_weight,
                        "status": temporal.status,
                        "aggregated_video_count": len(aggregation.videos),
                        "ordered_clue_count": sum(
                            1 for clue in bundle.clues if clue.temporal_role == "event"
                        ),
                        "hypothesis_count": len(temporal.hypotheses),
                        "max_hypotheses": temporal.bounds.max_hypotheses,
                        "distinct_hypothesis_videos": len(
                            {item.video_id for item in temporal.hypotheses}
                        ),
                        "truncated": temporal.bounds.truncated,
                        "phase4_bound_truncated": (
                            "PHASE4_HYPOTHESIS_BOUND_TRUNCATED" in temporal.stop_reasons
                        ),
                        "elapsed_ms": elapsed_ms,
                        "round1_submitted_video_id": submitted_video_id,
                        "video_rank_of_round1_submission": video_rank,
                        "collapsed_video_rank_of_round1_submission": collapsed_rank,
                        "expected_ground_truth": expected_ground_truth,
                    }
                    row.update(_phase4_ordering_stats(temporal.hypotheses))
                    measurements.append(row)

    combination_summary: list[dict[str, Any]] = []
    for beam_width in beam_widths:
        for max_frames_per_step in max_frames_values:
            for order_weight in order_weights:
                rows = [
                    row
                    for row in measurements
                    if row["beam_width"] == beam_width
                    and row["max_frames_per_step"] == max_frames_per_step
                    and row["order_weight"] == order_weight
                ]
                regression_rows = [
                    row for row in rows if row["round1_submitted_video_id"] is not None
                ]
                observed_ranks = [
                    row["video_rank_of_round1_submission"]
                    for row in regression_rows
                    if row["video_rank_of_round1_submission"] is not None
                ]
                collapsed_ranks = [
                    row["collapsed_video_rank_of_round1_submission"]
                    for row in regression_rows
                    if row["collapsed_video_rank_of_round1_submission"] is not None
                ]
                order_terms = [
                    row["mean_order_term"] for row in rows if row["mean_order_term"] is not None
                ]
                combination_summary.append(
                    {
                        "beam_width": beam_width,
                        "max_frames_per_step": max_frames_per_step,
                        "order_weight": order_weight,
                        "query_count": len(rows),
                        "regression_case_count": len(regression_rows),
                        "round1_submission_in_bound_count": len(observed_ranks),
                        "round1_submission_not_observed_count": (
                            len(regression_rows) - len(observed_ranks)
                        ),
                        "worst_observed_round1_submission_rank": max(observed_ranks, default=None),
                        "mean_observed_round1_submission_rank": (
                            sum(observed_ranks) / len(observed_ranks) if observed_ranks else None
                        ),
                        "worst_collapsed_round1_submission_rank": max(
                            collapsed_ranks, default=None
                        ),
                        "mean_collapsed_round1_submission_rank": (
                            sum(collapsed_ranks) / len(collapsed_ranks) if collapsed_ranks else None
                        ),
                        "collapsed_rank_top1_count": sum(
                            1 for rank in collapsed_ranks if rank == 1
                        ),
                        "collapsed_rank_top5_count": sum(
                            1 for rank in collapsed_ranks if rank <= 5
                        ),
                        "total_hypothesis_count": sum(row["hypothesis_count"] for row in rows),
                        "max_hypothesis_count": max(
                            (row["hypothesis_count"] for row in rows), default=None
                        ),
                        "truncated_query_count": sum(bool(row["truncated"]) for row in rows),
                        "phase4_bound_truncated_query_count": sum(
                            bool(row["phase4_bound_truncated"]) for row in rows
                        ),
                        "phase4_bound_truncated_rate": (
                            sum(bool(row["phase4_bound_truncated"]) for row in rows) / len(rows)
                            if rows
                            else None
                        ),
                        "mean_order_term": (
                            sum(order_terms) / len(order_terms) if order_terms else None
                        ),
                        "order_violation_query_count": sum(
                            bool(row["order_violation_count"]) for row in rows
                        ),
                        "mean_temporal_elapsed_ms": (
                            sum(float(row["elapsed_ms"]) for row in rows) / len(rows)
                            if rows
                            else None
                        ),
                        "max_temporal_elapsed_ms": max(
                            (float(row["elapsed_ms"]) for row in rows), default=None
                        ),
                    }
                )

    summary = {
        "status": "MEASURED_AWAITING_HUMAN_DECISION",
        "phase": "phase4",
        "metric_name": "video_rank_of_round1_submission",
        "metric_is_accuracy": False,
        "ground_truth_available": False,
        "evidence_limit": (
            "round1_submitted.video_id is an operator selection, not BTC ground truth"
        ),
        "aggregation_strategy": aggregation_strategy,
        "aggregation_max_videos": max_videos,
        "retrieval_bundle_count": len(bundles),
        "temporal_run_count": len(measurements),
        "configuration_count": len(combination_summary),
        "regression_case_count": len(regression_cases),
        "beam_width_sweep": list(beam_widths),
        "max_frames_per_step_sweep": list(max_frames_values),
        "order_weight_sweep": list(order_weights),
        "human_decision_pending": True,
        "combination_summary": combination_summary,
    }

    with atomic_write_text(output_dir / "temporal_measurements.jsonl", newline="\n") as handle:
        for row in measurements:
            handle.write(canonical_json_bytes(row).decode("utf-8") + "\n")
    with atomic_write_text(output_dir / "summary.json", newline="\n") as handle:
        handle.write(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    return summary


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fixture",
        type=Path,
        default=Path("tests/fixtures/aic_search_v2_phase1c_intents_v1.jsonl"),
    )
    parser.add_argument(
        "--regression-set",
        type=Path,
        default=Path("docs/Reports/Round1/AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json"),
    )
    parser.add_argument("--out-dir", type=Path, default=Path("runs/phase3_calib"))
    parser.add_argument(
        "--mode",
        choices=("phase3", "phase4"),
        default="phase3",
        help="phase3 sweeps max_videos x fusion strategy; phase4 sweeps the temporal budgets",
    )
    parser.add_argument(
        "--bundles",
        type=Path,
        help=(
            "retrieval_bundles.jsonl from an earlier run, reused by --mode phase4 so retrieval "
            "is not re-executed once per configuration"
        ),
    )
    parser.add_argument(
        "--authority-archive-root",
        type=Path,
        help="read-only durable locked-input archive used when live corpus directories are absent",
    )
    parser.add_argument(
        "--media-dir",
        type=Path,
        help="recovered 873-file media directory paired with --authority-archive-root",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        rows = load_current_year_rows(args.fixture)
        cases = load_regression_cases(args.regression_set)
        if len(rows) != EXPECTED_CURRENT_YEAR_QUERIES:
            raise CalibrationBlocked(
                f"expected {EXPECTED_CURRENT_YEAR_QUERIES} current-year queries, got {len(rows)}"
            )
        if len(cases) != EXPECTED_REGRESSION_CASES:
            raise CalibrationBlocked(
                f"expected {EXPECTED_REGRESSION_CASES} Round 1 cases, got {len(cases)}"
            )
        if (args.authority_archive_root is None) != (args.media_dir is None):
            raise CalibrationBlocked(
                "--authority-archive-root and --media-dir must be supplied together"
            )
        if args.mode == "phase4":
            if args.bundles is None:
                raise CalibrationBlocked("--mode phase4 requires --bundles")
            phase4 = run_phase4_sweep(
                bundles=load_retrieval_bundles(args.bundles),
                regression_cases=cases,
                output_dir=args.out_dir,
            )
            print(f"RETRIEVAL_BUNDLE_COUNT={phase4['retrieval_bundle_count']}")
            print(f"CONFIGURATION_COUNT={phase4['configuration_count']}")
            print(f"TEMPORAL_RUN_COUNT={phase4['temporal_run_count']}")
            print("CALIBRATION_STATUS=MEASURED_AWAITING_HUMAN_DECISION")
            return 0
        authority_audit = (
            verify_archived_authority(args.authority_archive_root, args.media_dir)
            if args.authority_archive_root is not None
            else None
        )
        bundles, retrieval_metrics = build_live_retrieval_bundles(
            rows,
            authority_audit=authority_audit,
        )
        summary = run_sweep(
            bundles=bundles,
            regression_cases=cases,
            output_dir=args.out_dir,
            retrieval_metrics=retrieval_metrics,
            authority_audit=authority_audit,
        )
    except (CalibrationBlocked, FileNotFoundError, OSError) as exc:
        print(f"MEASUREMENT_BLOCKED={exc}", file=sys.stderr)
        return 2

    print(f"RETRIEVAL_BUILD_COUNT={summary['retrieval_build_count']}")
    print(f"AGGREGATION_RUN_COUNT={summary['aggregation_run_count']}")
    print("CALIBRATION_STATUS=MEASURED_AWAITING_HUMAN_DECISION")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
