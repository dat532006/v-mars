"""Deterministic R2 boundary diagnostics over frozen Phase 5 checkpoints.

This module is deliberately evaluation-only.  Silver Reference identities are
accepted as input records and are never imported by the production Search V2
runtime.  The diagnostic reuses the immutable V3 neutral checkpoints and the
frozen 5x1 replay path; it does not call retrieval models or change ranking.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any

from backend.aic.r2_paired_phase5 import (
    BASELINE_5X1,
    canonical_sha256,
    replay_policy,
    validate_neutral_checkpoint,
)

BOUNDARY_LEDGER_SCHEMA = "aic.r2.boundary_rank_ledger.v1"
BOUNDARY_SUMMARY_SCHEMA = "aic.r2.boundary_diagnostic_summary.v1"

BOUNDARY_ORDER = (
    "B0_LEGACY_RAW_ARMS",
    "B1_LEGACY_FUSED_RRF",
    "B2_PHASE2B_PER_CLUE",
    "B3_PHASE3_VIDEO_AGGREGATION",
    "B4_PHASE4_TEMPORAL_HYPOTHESES",
    "B5_PHASE5_TARGET_SELECTION",
    "B6_WITHIN_VIDEO_FULL_DEPTH",
    "B7_PHASE5_RETAIN_1_PER_CLUE",
    "B8_PHASE5_REMATCH_LOCALIZATION",
    "B9_X2_NEUTRAL",
    "B10_X3_INPUT",
    "B11_X3_FINAL_100",
    "B12_OPERATOR_OUTPUT",
)

MAJOR_RANK_DROP = 10
STRONG_X3_INPUT_MAX_RANK = 20
WITHIN_VIDEO_EXACT_WEAK_AFTER_RANK = 5
DEPTHS = (1, 3, 5, 10)


class BoundaryDiagnosticError(ValueError):
    """Frozen diagnostic evidence is incomplete or internally inconsistent."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise BoundaryDiagnosticError(message)


def _rank_tier(rank: int | None) -> int:
    if rank is None:
        return 5
    if rank <= 5:
        return 0
    if rank <= 20:
        return 1
    if rank <= 50:
        return 2
    if rank <= 100:
        return 3
    return 4


def _major_regression(before: int | None, after: int | None) -> bool:
    if before is None:
        return False
    if after is None:
        return True
    if after - before >= MAJOR_RANK_DROP:
        return True
    return _rank_tier(after) - _rank_tier(before) >= 2


def _material_improvement(before: int | None, after: int | None) -> bool:
    if after is None:
        return False
    if before is None:
        return True
    if before - after >= MAJOR_RANK_DROP:
        return True
    return _rank_tier(before) - _rank_tier(after) >= 1


def _frame_item(
    *,
    video_id: str,
    frame_idx: int,
    rank: int,
    shot_map: Mapping[tuple[str, int], int],
    official_n: int | None = None,
    source_channel: str = "",
    clue_id: str = "",
) -> dict[str, Any]:
    return {
        "video_id": video_id,
        "frame_idx": frame_idx,
        "official_n": official_n,
        "shot_id": shot_map.get((video_id, frame_idx)),
        "rank": rank,
        "source_channel": source_channel,
        "clue_id": clue_id,
    }


def _identity_metrics(
    items: Sequence[Mapping[str, Any]],
    *,
    reference_video_id: str,
    reference_frame_idx: int,
    reference_shot_id: int,
) -> dict[str, Any]:
    same_video = [item for item in items if str(item["video_id"]) == reference_video_id]
    exact = [item for item in same_video if int(item["frame_idx"]) == reference_frame_idx]
    same_shot = [
        item
        for item in same_video
        if item.get("shot_id") is not None and int(item["shot_id"]) == reference_shot_id
    ]
    nearest = min(
        same_video,
        key=lambda item: (abs(int(item["frame_idx"]) - reference_frame_idx), int(item["rank"])),
        default=None,
    )
    best_video = min((int(item["rank"]) for item in same_video), default=None)
    best_exact = min((int(item["rank"]) for item in exact), default=None)
    best_same_shot = min((int(item["rank"]) for item in same_shot), default=None)
    return {
        "reference_video_present": bool(same_video),
        "reference_video_rank": best_video,
        "exact_frame_present": bool(exact),
        "exact_frame_rank": best_exact,
        "nearest_frame_idx": int(nearest["frame_idx"]) if nearest is not None else None,
        "nearest_frame_delta": abs(int(nearest["frame_idx"]) - reference_frame_idx)
        if nearest is not None
        else None,
        "nearest_frame_rank": int(nearest["rank"]) if nearest is not None else None,
        "same_shot_present": bool(same_shot),
        "same_shot_best_rank": best_same_shot,
    }


def _boundary(
    *,
    query_id: str,
    query_type: str,
    boundary: str,
    artifact: Any,
    candidate_count: int,
    metrics: Mapping[str, Any] | None = None,
    selected: bool | None = None,
    retained: bool | None = None,
    drop_reason: str = "",
    truncation_reason: str = "",
    source_channel: str = "",
    clue_id: str = "",
    score_components: Mapping[str, Any] | None = None,
    legacy_contribution: bool | None = None,
    localization_contribution: bool | None = None,
    deterministic_tie_break_fields: Sequence[str] = (),
) -> dict[str, Any]:
    row = {
        "schema": BOUNDARY_LEDGER_SCHEMA,
        "query_id": query_id,
        "query_type": query_type,
        "boundary": boundary,
        "reference_video_present": None,
        "reference_video_rank": None,
        "exact_frame_present": None,
        "exact_frame_rank": None,
        "nearest_frame_idx": None,
        "nearest_frame_delta": None,
        "nearest_frame_rank": None,
        "same_shot_present": None,
        "same_shot_best_rank": None,
        "candidate_count": candidate_count,
        "selected": selected,
        "retained": retained,
        "drop_reason": drop_reason,
        "truncation_reason": truncation_reason,
        "source_channel": source_channel,
        "clue_id": clue_id,
        "score_components": dict(score_components or {}),
        "legacy_contribution": legacy_contribution,
        "localization_contribution": localization_contribution,
        "deterministic_tie_break_fields": list(deterministic_tie_break_fields),
        "artifact_digest": canonical_sha256(artifact),
    }
    if metrics is not None:
        row.update(metrics)
    return row


def _source_candidate_items(
    source: Mapping[str, Any],
    shot_map: Mapping[tuple[str, int], int],
) -> tuple[list[dict[str, Any]], dict[str, int], dict[str, Mapping[str, Any]]]:
    evidence = {str(item["evidence_id"]): item for item in source["evidence"]}
    candidate_rank: dict[str, int] = {}
    items: list[dict[str, Any]] = []
    for rank, candidate in enumerate(source["candidates"], start=1):
        candidate_id = str(candidate["candidate_id"])
        candidate_rank[candidate_id] = rank
        bound = [evidence[str(value)] for value in candidate["evidence_ids"]]
        official_values = {
            int(item["frame"]["official_n"])
            for item in bound
            if item["frame"].get("official_n") is not None
        }
        channels = sorted({str(item["channel_id"]) for item in bound})
        clues = sorted({str(item["clue_id"]) for item in bound})
        items.append(
            _frame_item(
                video_id=str(candidate["video_id"]),
                frame_idx=int(candidate["frame_idx"]),
                rank=rank,
                shot_map=shot_map,
                official_n=min(official_values) if official_values else None,
                source_channel=",".join(channels),
                clue_id=",".join(clues),
            )
            | {"candidate_id": candidate_id}
        )
    return items, candidate_rank, evidence


def _ranked_localization_items(
    localizations: Sequence[Any],
    shot_map: Mapping[tuple[str, int], int],
) -> list[dict[str, Any]]:
    ranked = sorted(
        localizations,
        key=lambda item: (
            -item.score,
            item.video_id,
            item.frame.frame_idx,
            item.localization_id,
        ),
    )
    output = []
    seen: set[tuple[str, int]] = set()
    for item in ranked:
        identity = (item.video_id, item.frame.frame_idx)
        if identity in seen:
            continue
        seen.add(identity)
        output.append(
            _frame_item(
                video_id=item.video_id,
                frame_idx=item.frame.frame_idx,
                official_n=item.frame.official_n,
                rank=len(output) + 1,
                shot_map=shot_map,
                source_channel="search_v2_phase5",
                clue_id=item.clue_id,
            )
            | {"score": item.score, "localization_id": item.localization_id}
        )
    return output


def analyze_checkpoint(
    checkpoint: Mapping[str, Any],
    silver: Mapping[str, Any],
    *,
    shot_map: Mapping[tuple[str, int], int],
    raw_arm_capture: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Build one complete B0-B12 trace from frozen evidence and a Silver label."""

    validate_neutral_checkpoint(checkpoint)
    query_id = str(checkpoint["query_id"])
    query_type = str(checkpoint["query_type"])
    _require(str(silver["query_id"]) == query_id, "Silver query/checkpoint mismatch")
    _require(query_type in {"KIS", "QA"}, "TRAKE must not enter boundary diagnostics")
    reference = silver["reference"]
    reference_video = str(reference["video_id"])
    reference_frame = int(reference["official_mapped_frame_idx"])
    reference_official_n = int(reference["official_n"])
    reference_shot = shot_map.get((reference_video, reference_frame))
    _require(reference_shot is not None, f"authoritative reference shot unavailable for {query_id}")
    reference_shot = int(reference_shot)

    output, outcome = replay_policy(checkpoint, BASELINE_5X1)
    rows: list[dict[str, Any]] = []
    legacy = list(checkpoint["legacy_fused"])

    raw_items: list[dict[str, Any]] = []
    raw_arm_details: dict[str, dict[str, Any]] = {}
    if raw_arm_capture is not None:
        _require(raw_arm_capture.get("query_id") == query_id, "raw-arm capture query mismatch")
        _require(raw_arm_capture.get("query_type") == query_type, "raw-arm capture type mismatch")
        _require(
            raw_arm_capture.get("source_identity_sha256")
            == checkpoint["metadata"].get(
                "source_identity_sha256", checkpoint["source"]["query"]["source_sha256"]
            ),
            "raw-arm capture source identity mismatch",
        )
        _require(
            all(bool(arm.get("ok")) for arm in raw_arm_capture["arms"]),
            "raw-arm capture contains a failed arm",
        )
        for arm in raw_arm_capture["arms"]:
            for record in arm["ranked"]:
                raw_items.append(
                    _frame_item(
                        video_id=str(record["video_id"]),
                        frame_idx=int(record["frame_idx"]),
                        official_n=int(record["official_n"]),
                        rank=int(record["rank"]),
                        shot_map=shot_map,
                        source_channel=str(arm["name"]),
                    )
                )
        raw_artifact: Any = raw_arm_capture
        raw_truncation_reason = "RAW_ARM_OUTPUT_TOP100_PER_ARM"
        raw_miss_reason = "REFERENCE_NOT_OBSERVED_IN_RAW_ARM_TOP100_OUTPUTS"
    else:
        for record in legacy:
            for arm_name, raw_rank0 in record["arm_ranks"]:
                raw_items.append(
                    _frame_item(
                        video_id=str(record["video_id"]),
                        frame_idx=int(record["frame_id"]),
                        official_n=int(record["official_n"]),
                        rank=int(raw_rank0) + 1,
                        shot_map=shot_map,
                        source_channel=str(arm_name),
                    )
                )
        raw_artifact = [record["arm_ranks"] for record in legacy]
        raw_truncation_reason = "RAW_ARMS_AVAILABLE_ONLY_FOR_LEGACY_FUSED_TOP100_IDENTITIES"
        raw_miss_reason = "REFERENCE_NOT_OBSERVED_IN_PERSISTED_RAW_ARM_SLICE"
    for arm_name in sorted({item["source_channel"] for item in raw_items}):
        arm_items = [item for item in raw_items if item["source_channel"] == arm_name]
        raw_arm_details[arm_name] = _identity_metrics(
            arm_items,
            reference_video_id=reference_video,
            reference_frame_idx=reference_frame,
            reference_shot_id=reference_shot,
        )
    raw_metrics = _identity_metrics(
        raw_items,
        reference_video_id=reference_video,
        reference_frame_idx=reference_frame,
        reference_shot_id=reference_shot,
    )
    rows.append(
        _boundary(
            query_id=query_id,
            query_type=query_type,
            boundary=BOUNDARY_ORDER[0],
            artifact=raw_artifact,
            candidate_count=len({(item["video_id"], item["frame_idx"]) for item in raw_items}),
            metrics=raw_metrics,
            selected=raw_metrics["reference_video_present"],
            retained=raw_metrics["exact_frame_present"],
            drop_reason="" if raw_metrics["exact_frame_present"] else raw_miss_reason,
            truncation_reason=raw_truncation_reason,
            source_channel="legacy_raw_arms",
            score_components={"per_arm": raw_arm_details, "rank_base": 1},
            legacy_contribution=True,
            localization_contribution=False,
            deterministic_tie_break_fields=("persisted_arm_rank", "legacy_first_seen_rank0"),
        )
    )

    legacy_items = [
        _frame_item(
            video_id=str(item["video_id"]),
            frame_idx=int(item["frame_id"]),
            official_n=int(item["official_n"]),
            rank=rank,
            shot_map=shot_map,
            source_channel="legacy_fused",
        )
        for rank, item in enumerate(legacy, start=1)
    ]
    legacy_metrics = _identity_metrics(
        legacy_items,
        reference_video_id=reference_video,
        reference_frame_idx=reference_frame,
        reference_shot_id=reference_shot,
    )
    rows.append(
        _boundary(
            query_id=query_id,
            query_type=query_type,
            boundary=BOUNDARY_ORDER[1],
            artifact=legacy,
            candidate_count=len(legacy_items),
            metrics=legacy_metrics,
            selected=legacy_metrics["reference_video_present"],
            retained=legacy_metrics["exact_frame_present"],
            drop_reason=""
            if legacy_metrics["exact_frame_present"]
            else "REFERENCE_OUTSIDE_LEGACY_FUSED_TOP100",
            truncation_reason="LEGACY_FUSED_TOP100",
            source_channel="legacy_fused",
            legacy_contribution=True,
            localization_contribution=False,
            deterministic_tie_break_fields=("rrf_score_desc", "first_seen_rank0"),
        )
    )

    source = checkpoint["source"]
    source_items, _, _ = _source_candidate_items(source, shot_map)
    source_metrics = _identity_metrics(
        source_items,
        reference_video_id=reference_video,
        reference_frame_idx=reference_frame,
        reference_shot_id=reference_shot,
    )
    per_clue_channel: dict[str, dict[str, Any]] = {}
    grouped_evidence: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for item in source["evidence"]:
        frame = item["frame"]
        grouped_evidence.setdefault((str(item["clue_id"]), str(item["channel_id"])), []).append(
            _frame_item(
                video_id=str(frame["video_id"]),
                frame_idx=int(frame["frame_idx"]),
                official_n=int(frame["official_n"])
                if frame.get("official_n") is not None
                else None,
                rank=int(item["rank"]),
                shot_map=shot_map,
                source_channel=str(item["channel_id"]),
                clue_id=str(item["clue_id"]),
            )
        )
    for (clue_id, channel), items in sorted(grouped_evidence.items()):
        per_clue_channel[f"{clue_id}/{channel}"] = _identity_metrics(
            items,
            reference_video_id=reference_video,
            reference_frame_idx=reference_frame,
            reference_shot_id=reference_shot,
        )
    rows.append(
        _boundary(
            query_id=query_id,
            query_type=query_type,
            boundary=BOUNDARY_ORDER[2],
            artifact=source,
            candidate_count=len(source_items),
            metrics=source_metrics,
            selected=source_metrics["reference_video_present"],
            retained=source_metrics["exact_frame_present"],
            drop_reason=""
            if source_metrics["exact_frame_present"]
            else "REFERENCE_NOT_IN_PHASE2B_CANONICAL_UNION",
            truncation_reason=",".join(str(value) for value in source["stop_reasons"]),
            source_channel="phase2b_per_clue",
            score_components={
                "frame_rank_semantics": "canonical_candidate_union_rank",
                "per_clue_channel": per_clue_channel,
            },
            legacy_contribution=False,
            localization_contribution=True,
            deterministic_tie_break_fields=("candidate_id", "evidence_rank", "source_identity"),
        )
    )

    aggregation = checkpoint["aggregation"]
    aggregation_videos = list(aggregation["videos"])
    included_candidate_ids: set[str] = set()
    for video in aggregation_videos:
        for contribution in video["contributions"]:
            included_candidate_ids.update(str(value) for value in contribution["candidate_ids"])
    aggregate_items = [
        item for item in source_items if str(item["candidate_id"]) in included_candidate_ids
    ]
    aggregate_metrics = _identity_metrics(
        aggregate_items,
        reference_video_id=reference_video,
        reference_frame_idx=reference_frame,
        reference_shot_id=reference_shot,
    )
    aggregation_video_rank = next(
        (
            rank
            for rank, item in enumerate(aggregation_videos, start=1)
            if item["video_id"] == reference_video
        ),
        None,
    )
    aggregate_metrics["reference_video_present"] = aggregation_video_rank is not None
    aggregate_metrics["reference_video_rank"] = aggregation_video_rank
    rows.append(
        _boundary(
            query_id=query_id,
            query_type=query_type,
            boundary=BOUNDARY_ORDER[3],
            artifact=aggregation,
            candidate_count=len(aggregation_videos),
            metrics=aggregate_metrics,
            selected=aggregation_video_rank is not None,
            retained=aggregate_metrics["exact_frame_present"],
            drop_reason=""
            if aggregation_video_rank is not None
            else "REFERENCE_VIDEO_OUTSIDE_PHASE3_TOP50",
            truncation_reason=",".join(str(value) for value in aggregation["stop_reasons"]),
            source_channel="phase3_video_aggregation",
            score_components={"frame_rank_semantics": "phase2b_canonical_rank_among_contributors"},
            legacy_contribution=False,
            localization_contribution=True,
            deterministic_tie_break_fields=("video_score_desc", "video_id"),
        )
    )

    temporal = checkpoint["temporal"]
    hypotheses = list(temporal["hypotheses"])
    temporal_items: list[dict[str, Any]] = []
    for hypothesis_rank, hypothesis in enumerate(hypotheses, start=1):
        for step in hypothesis["steps"]:
            frame = step["frame"]
            temporal_items.append(
                _frame_item(
                    video_id=str(frame["video_id"]),
                    frame_idx=int(frame["frame_idx"]),
                    official_n=int(frame["official_n"])
                    if frame.get("official_n") is not None
                    else None,
                    rank=hypothesis_rank,
                    shot_map=shot_map,
                    source_channel="phase4_temporal",
                    clue_id=str(step["clue_id"]),
                )
            )
    temporal_metrics = _identity_metrics(
        temporal_items,
        reference_video_id=reference_video,
        reference_frame_idx=reference_frame,
        reference_shot_id=reference_shot,
    )
    temporal_video_rank = next(
        (
            rank
            for rank, item in enumerate(hypotheses, start=1)
            if item["video_id"] == reference_video
        ),
        None,
    )
    temporal_metrics["reference_video_present"] = temporal_video_rank is not None
    temporal_metrics["reference_video_rank"] = temporal_video_rank
    reference_hypotheses = [item for item in hypotheses if item["video_id"] == reference_video]
    has_frame_steps = any(item["steps"] for item in reference_hypotheses)
    rows.append(
        _boundary(
            query_id=query_id,
            query_type=query_type,
            boundary=BOUNDARY_ORDER[4],
            artifact=temporal,
            candidate_count=len(hypotheses),
            metrics=temporal_metrics,
            selected=temporal_video_rank is not None,
            retained=temporal_metrics["exact_frame_present"],
            drop_reason=(
                ""
                if temporal_metrics["exact_frame_present"]
                else "FRAME_IDENTITY_NOT_MATERIALIZED_FOR_UNORDERED_HYPOTHESIS"
                if temporal_video_rank is not None and not has_frame_steps
                else "REFERENCE_FRAME_NOT_IN_TEMPORAL_STEPS"
            ),
            truncation_reason=",".join(str(value) for value in temporal["stop_reasons"]),
            source_channel="phase4_temporal",
            score_components={"frame_rank_semantics": "hypothesis_rank_when_step_materialized"},
            legacy_contribution=False,
            localization_contribution=True,
            deterministic_tie_break_fields=("hypothesis_score_desc", "video_id", "hypothesis_id"),
        )
    )

    selection = checkpoint["target_selection"]
    admitted = list(selection["admitted_video_ids"][: BASELINE_5X1.max_refinement_videos])
    target_rank = admitted.index(reference_video) + 1 if reference_video in admitted else None
    target_metrics = {
        "reference_video_present": target_rank is not None,
        "reference_video_rank": target_rank,
        "exact_frame_present": None,
        "exact_frame_rank": None,
        "nearest_frame_idx": None,
        "nearest_frame_delta": None,
        "nearest_frame_rank": None,
        "same_shot_present": None,
        "same_shot_best_rank": None,
    }
    clue_bindings = [
        str(item["clue_id"])
        for item in selection["targets"]
        if item["video_id"] == reference_video and item["video_id"] in admitted
    ]
    rows.append(
        _boundary(
            query_id=query_id,
            query_type=query_type,
            boundary=BOUNDARY_ORDER[5],
            artifact={"admitted": admitted, "targets": selection["targets"]},
            candidate_count=len(admitted),
            metrics=target_metrics,
            selected=target_rank is not None,
            retained=None,
            drop_reason=""
            if target_rank is not None
            else "REFERENCE_VIDEO_OUTSIDE_CURRENT_TOP5_TARGETS",
            truncation_reason="PHASE5_MAX_REFINEMENT_VIDEOS_5",
            source_channel="phase5_target_selection",
            clue_id=",".join(clue_bindings),
            score_components={"target_rank": target_rank, "clue_bindings": clue_bindings},
            legacy_contribution=False,
            localization_contribution=True,
            deterministic_tie_break_fields=("first_temporal_hypothesis_per_video",),
        )
    )

    full_run_records = [
        run for run in checkpoint["within_video_runs"] if run["target"]["video_id"] in admitted
    ]
    full_items: list[dict[str, Any]] = []
    reference_run_depths: list[dict[str, Any]] = []
    for run in full_run_records:
        run_items = []
        for rank, candidate in enumerate(run["observed_candidates"], start=1):
            row = candidate["row"]
            item = _frame_item(
                video_id=str(row["video_id"]),
                frame_idx=int(row["frame_idx"]),
                official_n=int(row["official_n"]),
                rank=rank,
                shot_map=shot_map,
                source_channel=str(run["arm"]),
                clue_id=str(run["target"]["clue_id"]),
            ) | {"score": float(candidate["score"])}
            full_items.append(item)
            run_items.append(item)
        if run["target"]["video_id"] == reference_video:
            metrics = _identity_metrics(
                run_items,
                reference_video_id=reference_video,
                reference_frame_idx=reference_frame,
                reference_shot_id=reference_shot,
            )
            reference_run_depths.append(
                {
                    "clue_id": str(run["target"]["clue_id"]),
                    "candidate_count": len(run_items),
                    **metrics,
                }
            )
    full_metrics = _identity_metrics(
        full_items,
        reference_video_id=reference_video,
        reference_frame_idx=reference_frame,
        reference_shot_id=reference_shot,
    )
    full_metrics["reference_video_present"] = target_rank is not None and bool(reference_run_depths)
    full_metrics["reference_video_rank"] = target_rank
    rows.append(
        _boundary(
            query_id=query_id,
            query_type=query_type,
            boundary=BOUNDARY_ORDER[6],
            artifact=full_run_records,
            candidate_count=sum(len(run["observed_candidates"]) for run in full_run_records),
            metrics=full_metrics,
            selected=target_rank is not None,
            retained=False,
            drop_reason=(
                ""
                if full_metrics["exact_frame_present"]
                else "REFERENCE_VIDEO_NOT_REACHED_BY_CURRENT_TOP5"
                if target_rank is None
                else "REFERENCE_EXACT_FRAME_NOT_IN_OBSERVED_OFFICIAL_LIST"
            ),
            truncation_reason=",".join(
                str(value) for value in checkpoint["within_video_stop_reasons"]
            ),
            source_channel="arm2_within_video",
            clue_id=",".join(item["clue_id"] for item in reference_run_depths),
            score_components={
                "frame_rank_semantics": "rank_within_video_per_clue",
                "reference_runs": reference_run_depths,
            },
            legacy_contribution=False,
            localization_contribution=True,
            deterministic_tie_break_fields=("score_desc", "official_n", "frame_idx"),
        )
    )

    retained_items: list[dict[str, Any]] = []
    for run in outcome.refinement_runs.runs:
        for frame in run.frames:
            retained_items.append(
                _frame_item(
                    video_id=frame.candidate.row.video_id,
                    frame_idx=frame.candidate.row.frame_idx,
                    official_n=frame.candidate.row.n,
                    rank=frame.rank_within_video,
                    shot_map=shot_map,
                    source_channel=frame.arm,
                    clue_id=frame.target.clue_id,
                )
            )
    retained_metrics = _identity_metrics(
        retained_items,
        reference_video_id=reference_video,
        reference_frame_idx=reference_frame,
        reference_shot_id=reference_shot,
    )
    rows.append(
        _boundary(
            query_id=query_id,
            query_type=query_type,
            boundary=BOUNDARY_ORDER[7],
            artifact=[run.target.clue_id for run in outcome.refinement_runs.runs]
            + [item for item in retained_items],
            candidate_count=len(retained_items),
            metrics=retained_metrics,
            selected=target_rank is not None,
            retained=retained_metrics["exact_frame_present"],
            drop_reason=(
                ""
                if retained_metrics["exact_frame_present"]
                else "REFERENCE_VIDEO_NOT_REACHED_BY_CURRENT_TOP5"
                if target_rank is None
                else "REFERENCE_EXACT_FRAME_REMOVED_BY_RETAIN_1"
                if full_metrics["exact_frame_present"]
                else "REFERENCE_EXACT_FRAME_NOT_AVAILABLE_BEFORE_RETAIN_1"
            ),
            truncation_reason="PHASE5_MAX_FRAMES_PER_CLUE_1",
            source_channel="phase5_retain_1",
            score_components={"frame_rank_semantics": "rank_within_video"},
            legacy_contribution=False,
            localization_contribution=True,
            deterministic_tie_break_fields=("score_desc", "official_n", "frame_idx"),
        )
    )

    localization_items = _ranked_localization_items(outcome.localization.localizations, shot_map)
    localization_metrics = _identity_metrics(
        localization_items,
        reference_video_id=reference_video,
        reference_frame_idx=reference_frame,
        reference_shot_id=reference_shot,
    )
    rows.append(
        _boundary(
            query_id=query_id,
            query_type=query_type,
            boundary=BOUNDARY_ORDER[8],
            artifact=outcome.localization.to_record(),
            candidate_count=len(localization_items),
            metrics=localization_metrics,
            selected=target_rank is not None,
            retained=localization_metrics["exact_frame_present"],
            drop_reason=(
                ""
                if localization_metrics["exact_frame_present"]
                else "REFERENCE_EXACT_FRAME_LOST_DURING_REMATCH_LOCALIZATION"
                if retained_metrics["exact_frame_present"]
                else "REFERENCE_EXACT_FRAME_ALREADY_ABSENT"
            ),
            truncation_reason=",".join(outcome.localization.stop_reasons),
            source_channel="phase5_localization",
            score_components={"frame_rank_semantics": "x3_localization_input_order"},
            legacy_contribution=False,
            localization_contribution=True,
            deterministic_tie_break_fields=(
                "score_desc",
                "video_id",
                "frame_idx",
                "localization_id",
            ),
        )
    )

    adjusted_items = _ranked_localization_items(
        outcome.adjusted_localization.localizations, shot_map
    )
    adjusted_metrics = _identity_metrics(
        adjusted_items,
        reference_video_id=reference_video,
        reference_frame_idx=reference_frame,
        reference_shot_id=reference_shot,
    )
    x2_identity = canonical_sha256(localization_items) == canonical_sha256(adjusted_items)
    _require(x2_identity, f"current X2 is not neutral for {query_id}")
    rows.append(
        _boundary(
            query_id=query_id,
            query_type=query_type,
            boundary=BOUNDARY_ORDER[9],
            artifact=outcome.adjusted_localization.to_record(),
            candidate_count=len(adjusted_items),
            metrics=adjusted_metrics,
            selected=target_rank is not None,
            retained=adjusted_metrics["exact_frame_present"],
            drop_reason=""
            if adjusted_metrics["exact_frame_present"]
            else "REFERENCE_EXACT_FRAME_ALREADY_ABSENT",
            truncation_reason="",
            source_channel="x2_neutral",
            score_components={"identity_with_b8": x2_identity, "verifier_result_count": 0},
            legacy_contribution=False,
            localization_contribution=True,
            deterministic_tie_break_fields=("prior_localization_order",),
        )
    )

    union_by_identity: dict[tuple[str, int], dict[str, Any]] = {}
    localization_rank_by_identity: dict[tuple[str, int], int] = {}
    legacy_rank_by_identity: dict[tuple[str, int], int] = {}
    for item in adjusted_items:
        identity = (str(item["video_id"]), int(item["frame_idx"]))
        localization_rank_by_identity[identity] = int(item["rank"])
    for item in legacy_items:
        identity = (str(item["video_id"]), int(item["frame_idx"]))
        legacy_rank_by_identity[identity] = int(item["rank"])
    all_identities = set(localization_rank_by_identity) | set(legacy_rank_by_identity)
    for identity in all_identities:
        ranks = [
            rank
            for rank in (
                localization_rank_by_identity.get(identity),
                legacy_rank_by_identity.get(identity),
            )
            if rank is not None
        ]
        channels = []
        if identity in localization_rank_by_identity:
            channels.append("search_v2_phase5")
        if identity in legacy_rank_by_identity:
            channels.append("legacy_fused")
        union_by_identity[identity] = _frame_item(
            video_id=identity[0],
            frame_idx=identity[1],
            rank=min(ranks),
            shot_map=shot_map,
            source_channel=",".join(channels),
        )
    x3_input_items = sorted(
        union_by_identity.values(),
        key=lambda item: (int(item["rank"]), str(item["video_id"]), int(item["frame_idx"])),
    )
    x3_input_metrics = _identity_metrics(
        x3_input_items,
        reference_video_id=reference_video,
        reference_frame_idx=reference_frame,
        reference_shot_id=reference_shot,
    )
    exact_identity = (reference_video, reference_frame)
    exact_localization_rank = localization_rank_by_identity.get(exact_identity)
    exact_legacy_rank = legacy_rank_by_identity.get(exact_identity)
    rows.append(
        _boundary(
            query_id=query_id,
            query_type=query_type,
            boundary=BOUNDARY_ORDER[10],
            artifact={
                "localization": adjusted_items,
                "legacy": legacy_items,
            },
            candidate_count=len(x3_input_items),
            metrics=x3_input_metrics,
            selected=x3_input_metrics["reference_video_present"],
            retained=x3_input_metrics["exact_frame_present"],
            drop_reason=""
            if x3_input_metrics["exact_frame_present"]
            else "REFERENCE_EXACT_FRAME_NOT_SUPPLIED_TO_X3",
            truncation_reason="NONE_PRE_MERGE",
            source_channel="x3_localization_and_legacy",
            score_components={
                "rank_semantics": "best_source_rank_before_rrf",
                "exact_localization_rank": exact_localization_rank,
                "exact_legacy_rank": exact_legacy_rank,
                "localization_candidate_count": len(adjusted_items),
                "legacy_candidate_count": len(legacy_items),
                "duplicate_identity_count": len(adjusted_items)
                + len(legacy_items)
                - len(x3_input_items),
            },
            legacy_contribution=exact_legacy_rank is not None,
            localization_contribution=exact_localization_rank is not None,
            deterministic_tie_break_fields=("source_rank", "video_id", "frame_idx"),
        )
    )

    final_items = [
        _frame_item(
            video_id=str(item["video_id"]),
            frame_idx=int(item["frame_idx"]),
            official_n=int(item["official_n"]),
            rank=int(item["rank"]),
            shot_map=shot_map,
            source_channel=",".join(str(value) for value in item["arms"]),
        )
        | {"score": float(item["score"]), "arms": list(item["arms"])}
        for item in output["ranked"]
    ]
    final_metrics = _identity_metrics(
        final_items,
        reference_video_id=reference_video,
        reference_frame_idx=reference_frame,
        reference_shot_id=reference_shot,
    )
    exact_final = next(
        (
            item
            for item in final_items
            if item["video_id"] == reference_video and item["frame_idx"] == reference_frame
        ),
        None,
    )
    rows.append(
        _boundary(
            query_id=query_id,
            query_type=query_type,
            boundary=BOUNDARY_ORDER[11],
            artifact=output,
            candidate_count=len(final_items),
            metrics=final_metrics,
            selected=final_metrics["reference_video_present"],
            retained=final_metrics["exact_frame_present"],
            drop_reason=""
            if final_metrics["exact_frame_present"]
            else "REFERENCE_EXACT_FRAME_OUTSIDE_X3_FINAL100",
            truncation_reason="X3_FINAL_TOP100",
            source_channel="x3_final",
            score_components={
                "rrf_k": 3,
                "fallback_used": bool(output["fallback_used"]),
                "shot_diversity_applied": True,
                "exact_arms": exact_final["arms"] if exact_final is not None else [],
                "exact_rank_delta": (
                    int(final_metrics["exact_frame_rank"])
                    - int(x3_input_metrics["exact_frame_rank"])
                    if final_metrics["exact_frame_rank"] is not None
                    and x3_input_metrics["exact_frame_rank"] is not None
                    else None
                ),
            },
            legacy_contribution=bool(exact_final and "legacy_fused" in exact_final["arms"]),
            localization_contribution=bool(
                exact_final and "search_v2_phase5" in exact_final["arms"]
            ),
            deterministic_tie_break_fields=(
                "rrf_score_desc",
                "first_seen_rank0",
                "shot_diversity_fill",
            ),
        )
    )

    rows.append(
        _boundary(
            query_id=query_id,
            query_type=query_type,
            boundary=BOUNDARY_ORDER[12],
            artifact=output,
            candidate_count=len(final_items),
            metrics=final_metrics,
            selected=final_metrics["reference_video_present"],
            retained=final_metrics["exact_frame_present"],
            drop_reason="IDENTITY_ALIAS_OF_VALID_X3_FINAL_BY_OPERATOR_CONTRACT",
            truncation_reason="NONE_BEYOND_X3_FINAL100",
            source_channel="operator_machine_slots",
            score_components={
                "structurally_different_from_x3": False,
                "independent_operator_run_artifact_persisted": False,
            },
            legacy_contribution=rows[-1]["legacy_contribution"],
            localization_contribution=rows[-1]["localization_contribution"],
            deterministic_tie_break_fields=("dense_x3_rank",),
        )
    )

    by_boundary = {row["boundary"]: row for row in rows}
    _require(tuple(by_boundary) == BOUNDARY_ORDER, "boundary stage ordering drift")

    depth_metrics: dict[str, Any] = {}
    for depth in DEPTHS:
        exact = any(
            item["exact_frame_rank"] is not None and int(item["exact_frame_rank"]) <= depth
            for item in reference_run_depths
        )
        same_shot = any(
            item["same_shot_best_rank"] is not None and int(item["same_shot_best_rank"]) <= depth
            for item in reference_run_depths
        )
        depth_metrics[f"exact_at_depth_{depth}"] = exact if target_rank is not None else None
        depth_metrics[f"same_shot_at_depth_{depth}"] = (
            same_shot if target_rank is not None else None
        )
    target_runs = [run for run in full_run_records if run["target"]["video_id"] == reference_video]
    depth_metrics["extra_retained_1_to_3"] = (
        sum(
            max(
                0, min(3, len(run["observed_candidates"])) - min(1, len(run["observed_candidates"]))
            )
            for run in target_runs
        )
        if target_rank is not None
        else None
    )
    depth_metrics["extra_retained_1_to_5"] = (
        sum(
            max(
                0, min(5, len(run["observed_candidates"])) - min(1, len(run["observed_candidates"]))
            )
            for run in target_runs
        )
        if target_rank is not None
        else None
    )
    depth_metrics["all_targets_extra_retained_1_to_3"] = sum(
        max(
            0,
            min(3, len(run["observed_candidates"])) - min(1, len(run["observed_candidates"])),
        )
        for run in full_run_records
    )
    depth_metrics["all_targets_extra_retained_1_to_5"] = sum(
        max(
            0,
            min(5, len(run["observed_candidates"])) - min(1, len(run["observed_candidates"])),
        )
        for run in full_run_records
    )

    first_video_loss = _first_video_loss(by_boundary)
    first_exact_loss = _first_exact_loss(by_boundary)
    first_same_shot_loss = _first_same_shot_loss(by_boundary)
    first_major = _first_major_regression(by_boundary)
    x3_class = _classify_x3(by_boundary, first_major)
    return {
        "query_id": query_id,
        "query_type": query_type,
        "reference": {
            "video_id": reference_video,
            "frame_idx": reference_frame,
            "official_n": reference_official_n,
            "shot_id": reference_shot,
        },
        "checkpoint_digest": str(checkpoint["checkpoint_digest"]),
        "engine_head": str(checkpoint["metadata"]["engine_head"]),
        "source_identity_sha256": str(
            checkpoint["metadata"].get(
                "source_identity_sha256", checkpoint["source"]["query"]["source_sha256"]
            )
        ),
        "silver_fixture_record_digest": canonical_sha256(silver),
        "boundaries": rows,
        "depth_counterfactual": depth_metrics,
        "first_video_loss_stage": first_video_loss,
        "first_exact_frame_loss_stage": first_exact_loss,
        "first_same_shot_loss_stage": first_same_shot_loss,
        "first_major_rank_regression_stage": first_major,
        "x3_causal_class": x3_class,
        "within_video_exact_weak": bool(
            target_rank is not None
            and (
                full_metrics["exact_frame_rank"] is None
                or int(full_metrics["exact_frame_rank"]) > WITHIN_VIDEO_EXACT_WEAK_AFTER_RANK
            )
        ),
        "phase5_retain1_loss": bool(
            target_rank is not None
            and (
                (
                    full_metrics["exact_frame_present"]
                    and not retained_metrics["exact_frame_present"]
                )
                or (full_metrics["same_shot_present"] and not retained_metrics["same_shot_present"])
            )
        ),
        "phase5_rematch_loss": bool(
            (
                retained_metrics["exact_frame_present"]
                and not localization_metrics["exact_frame_present"]
            )
            or (
                retained_metrics["same_shot_present"]
                and not localization_metrics["same_shot_present"]
            )
        ),
    }


def _first_video_loss(by_boundary: Mapping[str, Mapping[str, Any]]) -> str:
    raw = by_boundary[BOUNDARY_ORDER[0]]["reference_video_present"]
    legacy = by_boundary[BOUNDARY_ORDER[1]]["reference_video_present"]
    phase2b = by_boundary[BOUNDARY_ORDER[2]]["reference_video_present"]
    if not raw and not legacy and not phase2b:
        return "RAW_ARM_MISS"
    if phase2b and not by_boundary[BOUNDARY_ORDER[3]]["reference_video_present"]:
        return "PHASE3_VIDEO_AGGREGATION"
    if (
        by_boundary[BOUNDARY_ORDER[3]]["reference_video_present"]
        and not by_boundary[BOUNDARY_ORDER[4]]["reference_video_present"]
    ):
        return "PHASE4_TEMPORAL"
    if (
        by_boundary[BOUNDARY_ORDER[4]]["reference_video_present"]
        and not by_boundary[BOUNDARY_ORDER[5]]["reference_video_present"]
    ):
        return "PHASE5_TARGET_SELECTION"
    if (raw or legacy) and not phase2b:
        return "PHASE2B"
    return "NO_MAJOR_LOSS"


def _first_exact_loss(by_boundary: Mapping[str, Mapping[str, Any]]) -> str:
    raw = by_boundary[BOUNDARY_ORDER[0]]["exact_frame_present"]
    legacy = by_boundary[BOUNDARY_ORDER[1]]["exact_frame_present"]
    phase2b = by_boundary[BOUNDARY_ORDER[2]]["exact_frame_present"]
    target = by_boundary[BOUNDARY_ORDER[5]]["reference_video_present"]
    within = by_boundary[BOUNDARY_ORDER[6]]["exact_frame_present"]
    retained = by_boundary[BOUNDARY_ORDER[7]]["exact_frame_present"]
    localized = by_boundary[BOUNDARY_ORDER[8]]["exact_frame_present"]
    x3_input = by_boundary[BOUNDARY_ORDER[10]]["exact_frame_present"]
    final = by_boundary[BOUNDARY_ORDER[11]]["exact_frame_present"]
    if not raw and not legacy and not phase2b:
        return "RAW_ARM_MISS"
    if (raw or legacy) and not phase2b:
        return "PHASE2B"
    if phase2b and not target:
        return "PHASE5_TARGET_SELECTION"
    if target and not within:
        return "WITHIN_VIDEO_RANKING"
    if within and not retained:
        return "PHASE5_RETAIN_1"
    if retained and not localized:
        return "PHASE5_REMATCH"
    if x3_input and not final:
        return "X3_MERGE"
    return "NO_MAJOR_LOSS"


def _first_same_shot_loss(by_boundary: Mapping[str, Mapping[str, Any]]) -> str:
    phase2b = by_boundary[BOUNDARY_ORDER[2]]["same_shot_present"]
    target = by_boundary[BOUNDARY_ORDER[5]]["reference_video_present"]
    within = by_boundary[BOUNDARY_ORDER[6]]["same_shot_present"]
    retained = by_boundary[BOUNDARY_ORDER[7]]["same_shot_present"]
    localized = by_boundary[BOUNDARY_ORDER[8]]["same_shot_present"]
    x3_input = by_boundary[BOUNDARY_ORDER[10]]["same_shot_present"]
    final = by_boundary[BOUNDARY_ORDER[11]]["same_shot_present"]
    if phase2b and not target:
        return "PHASE5_TARGET_SELECTION"
    if target and not within:
        return "WITHIN_VIDEO_RANKING"
    if within and not retained:
        return "PHASE5_RETAIN_1"
    if retained and not localized:
        return "PHASE5_REMATCH"
    if x3_input and not final:
        return "X3_MERGE"
    if not phase2b and not x3_input:
        return "RAW_ARM_MISS"
    return "NO_MAJOR_LOSS"


def _first_major_regression(by_boundary: Mapping[str, Mapping[str, Any]]) -> str:
    comparisons = [(BOUNDARY_ORDER[0], BOUNDARY_ORDER[1], "LEGACY_FUSION")]
    target_reached = bool(by_boundary[BOUNDARY_ORDER[5]]["reference_video_present"])
    if target_reached:
        comparisons.extend(
            (
                (BOUNDARY_ORDER[2], BOUNDARY_ORDER[6], "WITHIN_VIDEO_RANKING"),
                (BOUNDARY_ORDER[6], BOUNDARY_ORDER[7], "PHASE5_RETAIN_1"),
                (BOUNDARY_ORDER[7], BOUNDARY_ORDER[8], "PHASE5_REMATCH"),
            )
        )
    comparisons.append((BOUNDARY_ORDER[10], BOUNDARY_ORDER[11], "X3_MERGE"))
    for before_name, after_name, stage in comparisons:
        before = by_boundary[before_name]
        after = by_boundary[after_name]
        if _major_regression(before["exact_frame_rank"], after["exact_frame_rank"]):
            return stage
        if before["same_shot_present"] and not after["same_shot_present"]:
            return stage
    video_loss = _first_video_loss(by_boundary)
    if video_loss != "NO_MAJOR_LOSS":
        return video_loss
    return "NO_MAJOR_LOSS"


def _classify_x3(
    by_boundary: Mapping[str, Mapping[str, Any]],
    _first_major: str,
) -> str:
    before = by_boundary[BOUNDARY_ORDER[10]]
    after = by_boundary[BOUNDARY_ORDER[11]]
    useful_before = before["exact_frame_present"] or before["same_shot_present"]
    useful_after = after["exact_frame_present"] or after["same_shot_present"]
    if not useful_before and not useful_after:
        return "X3_NOT_REACHED"
    before_rank = before["exact_frame_rank"] or before["same_shot_best_rank"]
    after_rank = after["exact_frame_rank"] or after["same_shot_best_rank"]
    regressed = _major_regression(before_rank, after_rank) or (
        bool(before["same_shot_present"]) and not bool(after["same_shot_present"])
    )
    if regressed:
        if before_rank is not None and int(before_rank) <= STRONG_X3_INPUT_MAX_RANK:
            return "X3_STRONG_CAUSAL"
        return "X3_PARTIAL_CAUSAL"
    if _material_improvement(before_rank, after_rank):
        return "X3_IMPROVES"
    return "X3_NEUTRAL"


def summarize_traces(traces: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Aggregate the deterministic 28-query causal ledger."""

    _require(len(traces) == 28, "boundary summary requires all 28 KIS/QA queries")
    query_ids = [str(trace["query_id"]) for trace in traces]
    _require(len(set(query_ids)) == 28, "duplicate query in boundary summary")
    _require("q8" not in query_ids and "q21" not in query_ids, "TRAKE leaked into diagnostics")
    first_video = Counter(str(trace["first_video_loss_stage"]) for trace in traces)
    first_major = Counter(str(trace["first_major_rank_regression_stage"]) for trace in traces)
    x3 = Counter(str(trace["x3_causal_class"]) for trace in traces)

    depth = {}
    for value in DEPTHS:
        exact_key = f"exact_at_depth_{value}"
        shot_key = f"same_shot_at_depth_{value}"
        eligible = [
            trace for trace in traces if trace["depth_counterfactual"][exact_key] is not None
        ]
        depth[f"exact_at_depth_{value}"] = sum(
            bool(trace["depth_counterfactual"][exact_key]) for trace in eligible
        )
        depth[f"same_shot_at_depth_{value}"] = sum(
            bool(trace["depth_counterfactual"][shot_key]) for trace in eligible
        )
        depth[f"eligible_at_depth_{value}"] = len(eligible)
    depth["extra_retained_1_to_3"] = sum(
        int(trace["depth_counterfactual"]["extra_retained_1_to_3"] or 0) for trace in traces
    )
    depth["extra_retained_1_to_5"] = sum(
        int(trace["depth_counterfactual"]["extra_retained_1_to_5"] or 0) for trace in traces
    )
    depth["all_targets_extra_retained_1_to_3"] = sum(
        int(trace["depth_counterfactual"]["all_targets_extra_retained_1_to_3"]) for trace in traces
    )
    depth["all_targets_extra_retained_1_to_5"] = sum(
        int(trace["depth_counterfactual"]["all_targets_extra_retained_1_to_5"]) for trace in traces
    )

    summary = {
        "schema": BOUNDARY_SUMMARY_SCHEMA,
        "query_count": len(traces),
        "query_ids": query_ids,
        "trake_excluded_query_ids": ["q8", "q21"],
        "thresholds": {
            "major_rank_drop": MAJOR_RANK_DROP,
            "tier_crossings": [
                "TOP5_TO_OUTSIDE_TOP20",
                "TOP20_TO_OUTSIDE_TOP50",
                "TOP50_TO_OUTSIDE_TOP100",
            ],
            "presence_loss": True,
            "same_shot_loss": True,
            "strong_x3_input_max_rank": STRONG_X3_INPUT_MAX_RANK,
            "within_video_exact_weak_after_rank": WITHIN_VIDEO_EXACT_WEAK_AFTER_RANK,
        },
        "root_cause_counts": {
            "raw_video_miss_count": first_video["RAW_ARM_MISS"],
            "phase2b_video_loss_count": first_video["PHASE2B"],
            "phase3_video_loss_count": first_video["PHASE3_VIDEO_AGGREGATION"],
            "phase4_video_loss_count": first_video["PHASE4_TEMPORAL"],
            "phase5_target_video_loss_count": first_video["PHASE5_TARGET_SELECTION"],
            "within_video_exact_frame_weak_count": sum(
                bool(trace["within_video_exact_weak"]) for trace in traces
            ),
            "phase5_retain1_loss_count": sum(
                bool(trace["phase5_retain1_loss"]) for trace in traces
            ),
            "phase5_rematch_loss_count": sum(
                bool(trace["phase5_rematch_loss"]) for trace in traces
            ),
            "x3_strong_causal_count": x3["X3_STRONG_CAUSAL"],
            "x3_partial_causal_count": x3["X3_PARTIAL_CAUSAL"],
            "x3_neutral_count": x3["X3_NEUTRAL"],
            "x3_improves_count": x3["X3_IMPROVES"],
            "x3_not_reached_count": x3["X3_NOT_REACHED"],
            "unknown_count": x3["UNKNOWN"] + first_major["UNKNOWN"],
            "no_major_loss_count": first_major["NO_MAJOR_LOSS"],
        },
        "first_major_rank_regression_counts": dict(sorted(first_major.items())),
        "depth_counterfactual": depth,
        "checkpoint_reuse_status": "FULL_REUSE_FOR_B1_B11;B0_PARTIAL_RAW_SLICE;B12_CONTRACT_ALIAS",
        "missing_boundary_data": [
            "B0_FULL_RAW_ARM_LISTS_OUTSIDE_LEGACY_FUSED_TOP100",
            "B12_INDEPENDENT_OPERATOR_RUN_ARTIFACT",
        ],
        "additional_runtime_required": "DETERMINISTIC_REPLAY_ONLY_NO_RETRIEVAL_OR_MODEL_CALLS",
    }
    summary["summary_digest"] = canonical_sha256(summary)
    return summary


__all__ = [
    "BOUNDARY_LEDGER_SCHEMA",
    "BOUNDARY_ORDER",
    "BOUNDARY_SUMMARY_SCHEMA",
    "BoundaryDiagnosticError",
    "analyze_checkpoint",
    "summarize_traces",
]
