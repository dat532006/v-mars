"""Deterministic R2 5x1-versus-5x3 replay over immutable Phase 5 evidence.

This module is experiment-only.  It restores the V3 policy-neutral checkpoints,
retains the current ordered prefix at depth one or three, and then calls the
unchanged rematch, neutral X2, and X3 functions.  It performs no retrieval,
model inference, translation, or production configuration mutation.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any

from backend.aic.fusion import DEFAULT_RRF_K, DEFAULT_TOP, rrf_detailed
from backend.aic.r2_paired_phase5 import (
    Phase5Policy,
    _restore_checkpoint,
    canonical_sha256,
)
from backend.aic.search_v2.localization import (
    PHASE5_MAX_ROWS_SCORED,
    Phase3PlusContestOutcome,
    RefinementRuns,
    RetainedFrame,
    TargetSelection,
    WithinVideoRun,
    apply_verifier_adjustments,
    build_localization_bundle,
    build_refinement_bundle,
    rematch_refinement,
    retain_within_video_candidates,
    select_final_slots,
)

FRAME_DEPTH_OUTPUT_SCHEMA = "aic.r2.phase5_frame_depth_policy_output.v1"
FRAME_DEPTH_RESULT_SCHEMA = "aic.r2.phase5_frame_depth_calibration_result.v1"
MAX_EXPERIMENTAL_LOCALIZATIONS = 5 * 3 * 3

BASELINE_5X1 = Phase5Policy("BASELINE_5X1", 5, 1, False)
CANDIDATE_5X3 = Phase5Policy("CANDIDATE_5X3", 5, 3, False)
FRAME_DEPTH_POLICIES = (BASELINE_5X1, CANDIDATE_5X3)


class FrameDepthCalibrationError(ValueError):
    """The paired frame-depth replay cannot proceed without guessing."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise FrameDepthCalibrationError(message)


def policy_difference_only_max_frames_per_clue(
    baseline: Phase5Policy = BASELINE_5X1,
    candidate: Phase5Policy = CANDIDATE_5X3,
) -> bool:
    left = baseline.to_record()
    right = candidate.to_record()
    differences = {key for key in left if left[key] != right[key] and key != "policy_id"}
    return differences == {"max_frames_per_clue"}


def _identity_record(
    *,
    video_id: str,
    frame_idx: int,
    official_n: Mapping[tuple[str, int], int],
    shot_map: Mapping[tuple[str, int], int],
    **values: Any,
) -> dict[str, Any]:
    key = (video_id, frame_idx)
    _require(key in official_n, f"official_n unavailable for {key!r}")
    _require(key in shot_map, f"authoritative shot unavailable for {key!r}")
    return {
        "video_id": video_id,
        "frame_idx": frame_idx,
        "official_n": official_n[key],
        "shot_id": shot_map[key],
        **values,
    }


def _x3_diagnostics(
    localization: Any,
    legacy: Sequence[Any],
    final: Any,
    *,
    official_n: Mapping[tuple[str, int], int],
    shot_map: Mapping[tuple[str, int], int],
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    ranked_localizations = sorted(
        localization.localizations,
        key=lambda item: (
            -item.score,
            item.video_id,
            item.frame.frame_idx,
            item.localization_id,
        ),
    )
    localization_ranked: list[tuple[str, str]] = []
    localization_ranks: dict[tuple[str, int], int] = {}
    for item in ranked_localizations:
        key = (item.video_id, item.frame.frame_idx)
        if key in localization_ranks:
            continue
        localization_ranks[key] = len(localization_ranked) + 1
        localization_ranked.append((item.video_id, str(item.frame.frame_idx)))

    legacy_ranked = [(item.video_id, str(item.frame_id)) for item in legacy]
    legacy_ranks: dict[tuple[str, int], int] = {}
    for rank, item in enumerate(legacy, start=1):
        legacy_ranks.setdefault((item.video_id, int(item.frame_id)), rank)

    ordered_union = list(localization_ranks)
    ordered_union.extend(key for key in legacy_ranks if key not in localization_ranks)
    inputs = []
    for key in ordered_union:
        localization_rank = localization_ranks.get(key)
        legacy_rank = legacy_ranks.get(key)
        inputs.append(
            _identity_record(
                video_id=key[0],
                frame_idx=key[1],
                official_n=official_n,
                shot_map=shot_map,
                localization_rank=localization_rank,
                legacy_rank=legacy_rank,
                best_source_rank=min(
                    value for value in (localization_rank, legacy_rank) if value is not None
                ),
                sources=[
                    source
                    for source, present in (
                        ("search_v2_phase5", localization_rank is not None),
                        ("legacy_fused", legacy_rank is not None),
                    )
                    if present
                ],
            )
        )

    pre_diversity = rrf_detailed(
        [localization_ranked, legacy_ranked],
        k=DEFAULT_RRF_K,
        top=DEFAULT_TOP,
        names=["search_v2_phase5", "legacy_fused"],
    )
    pre_ids = [(item.video_id, int(item.frame_id)) for item in pre_diversity]
    final_ids = [(item.video_id, int(item.frame_id)) for item in final.slots]
    diagnostics = {
        "localization_record_count": len(localization.localizations),
        "localization_unique_identity_count": len(localization_ranks),
        "localization_internal_dedup_count": len(localization.localizations)
        - len(localization_ranks),
        "legacy_candidate_count": len(legacy_ranks),
        "cross_source_duplicate_identity_count": len(set(localization_ranks) & set(legacy_ranks)),
        "x3_input_raw_occurrence_count": len(localization_ranks) + len(legacy_ranks),
        "x3_input_unique_candidate_count": len(set(localization_ranks) | set(legacy_ranks)),
        "x3_input_dedup_count": len(localization_ranks)
        + len(legacy_ranks)
        - len(set(localization_ranks) | set(legacy_ranks)),
        "pre_diversity_slot_count": len(pre_ids),
        "final_slot_count": len(final_ids),
        "shot_diversity_position_change_count": sum(
            left != right for left, right in zip(pre_ids, final_ids, strict=True)
        ),
        "shot_diversity_membership_removed_count": len(set(pre_ids) - set(final_ids)),
        "shot_diversity_membership_added_count": len(set(final_ids) - set(pre_ids)),
        "final_distinct_shot_count": len(
            {(video_id, shot_map[(video_id, frame_idx)]) for video_id, frame_idx in final_ids}
        ),
    }
    return inputs, diagnostics


def replay_frame_depth_policy(
    checkpoint: Mapping[str, Any],
    policy: Phase5Policy,
) -> tuple[dict[str, Any], Phase3PlusContestOutcome]:
    """Replay K=1 or K=3 from the same frozen top-five evidence."""

    _require(policy in FRAME_DEPTH_POLICIES, "only frozen 5x1 and 5x3 policies are allowed")
    _require(policy.max_refinement_videos == 5, "frame-depth replay must keep five videos")
    _require(policy.max_frames_per_clue in {1, 3}, "frame depth must be one or three")
    _require(policy.shot_diverse is False, "frame-depth replay must preserve prefix ordering")
    (
        source,
        aggregation,
        temporal,
        selection,
        full_runs,
        legacy,
        resolver,
        shot_map,
        official_n,
    ) = _restore_checkpoint(checkpoint)

    admitted_ids = selection.admitted_video_ids[:5]
    admitted = frozenset(admitted_ids)
    cut_selection = TargetSelection(
        targets=tuple(target for target in selection.targets if target.video_id in admitted),
        stop_reasons=selection.stop_reasons,
        admitted_video_ids=admitted_ids,
    )
    required_keys = {(target.video_id, target.clue_id) for target in cut_selection.targets}
    full_by_key = {(run.target.video_id, run.target.clue_id): run for run in full_runs.runs}
    missing = sorted(required_keys - set(full_by_key))
    _require(not missing, f"frozen within-video evidence is missing target/clue runs: {missing}")

    derived_runs: list[WithinVideoRun] = []
    for key in sorted(required_keys, key=lambda value: (admitted_ids.index(value[0]), value[1])):
        run = full_by_key[key]
        _require(
            len(run.observed_candidates) >= policy.max_frames_per_clue,
            f"frozen run cannot represent depth {policy.max_frames_per_clue}: {key!r}",
        )
        retained, truncated = retain_within_video_candidates(
            run.observed_candidates,
            max_frames_per_clue=policy.max_frames_per_clue,
            shot_map=shot_map,
            shot_diverse=False,
        )
        derived_runs.append(
            replace(
                run,
                frames=tuple(
                    RetainedFrame(
                        target=run.target,
                        candidate=candidate,
                        rank_within_video=rank,
                        arm=run.arm,
                    )
                    for rank, candidate in retained
                ),
                truncated=truncated,
            )
        )
    runs = RefinementRuns(
        runs=tuple(derived_runs),
        rows_scored=sum(run.rows_scored for run in derived_runs),
        stop_reasons=full_runs.stop_reasons,
        embedding_cache_diagnostics=full_runs.embedding_cache_diagnostics,
    )
    refinement = build_refinement_bundle(
        source,
        temporal,
        runs,
        frame_resolver=resolver,
        max_videos=5,
        max_frames_per_clue=policy.max_frames_per_clue,
        max_rows_scored=PHASE5_MAX_ROWS_SCORED,
    )
    rematch = rematch_refinement(refinement, temporal, max_videos=5)
    localization = build_localization_bundle(
        refinement,
        rematch,
        max_frames_per_clue=policy.max_frames_per_clue,
    )
    adjusted = apply_verifier_adjustments(localization, ())
    final = select_final_slots(adjusted, legacy, shot_map=shot_map)
    _require(not final.fallback_used, "frozen frame-depth replay unexpectedly used X3 fallback")
    _require(
        len(refinement.evidence) <= MAX_EXPERIMENTAL_LOCALIZATIONS,
        "experimental refinement exceeded capacity 45",
    )
    _require(
        len(adjusted.localizations) <= MAX_EXPERIMENTAL_LOCALIZATIONS,
        "experimental localization exceeded capacity 45",
    )
    _require(len(final.slots) == DEFAULT_TOP, "X3 did not emit the exact final-100 bound")

    outcome = Phase3PlusContestOutcome(
        source_candidate_count=len(source.candidates),
        aggregation=aggregation,
        temporal=temporal,
        target_selection=cut_selection,
        refinement_runs=runs,
        refinement=refinement,
        rematch=rematch.bundle,
        localization=localization,
        adjusted_localization=adjusted,
        final_selection=final,
    )
    retained_records = [
        _identity_record(
            video_id=frame.candidate.row.video_id,
            frame_idx=frame.candidate.row.frame_idx,
            official_n=official_n,
            shot_map=shot_map,
            clue_id=run.target.clue_id,
            rank_within_video=frame.rank_within_video,
            score=float(frame.candidate.score),
        )
        for run in runs.runs
        for frame in run.frames
    ]
    rematch_records = [
        _identity_record(
            video_id=item.video_id,
            frame_idx=item.frame.frame_idx,
            official_n=official_n,
            shot_map=shot_map,
            clue_id=item.clue_id,
            rank=rank,
            score=float(item.score),
        )
        for rank, item in enumerate(adjusted.localizations, start=1)
    ]
    x3_inputs, x3_diagnostics = _x3_diagnostics(
        adjusted,
        legacy,
        final,
        official_n=official_n,
        shot_map=shot_map,
    )
    ranked = [
        _identity_record(
            video_id=item.video_id,
            frame_idx=int(item.frame_id),
            official_n=official_n,
            shot_map=shot_map,
            rank=rank,
            score=float(item.score),
            arms=list(item.arms),
        )
        for rank, item in enumerate(final.slots, start=1)
    ]
    within_order_payload = [
        {
            "video_id": run.target.video_id,
            "clue_id": run.target.clue_id,
            "ordered": [
                [candidate.row.video_id, candidate.row.n, candidate.row.frame_idx, candidate.score]
                for candidate in run.observed_candidates
            ],
        }
        for run in runs.runs
    ]
    output = {
        "schema": FRAME_DEPTH_OUTPUT_SCHEMA,
        "query_id": str(checkpoint["query_id"]),
        "query_type": str(checkpoint["query_type"]),
        "checkpoint_digest": str(checkpoint["checkpoint_digest"]),
        "policy": policy.to_record(),
        "shared_evidence": {
            "admitted_video_ids": list(admitted_ids),
            "target_pairs_digest": canonical_sha256(
                [[target.video_id, target.clue_id] for target in cut_selection.targets]
            ),
            "within_video_order_digest": canonical_sha256(within_order_payload),
            "upstream_rows_scored": runs.rows_scored,
        },
        "retained": retained_records,
        "after_rematch": rematch_records,
        "x3_input": x3_inputs,
        "ranked": ranked,
        "cost": {
            "target_video_count": len(admitted_ids),
            "target_clue_run_count": len(runs.runs),
            "upstream_within_video_rows_scored": runs.rows_scored,
            "retained_candidate_count": len(retained_records),
            "rematch_hypothesis_count": len(rematch.bundle.hypotheses),
            "rematch_candidate_count": len(rematch_records),
            **x3_diagnostics,
        },
        "fallback_used": final.fallback_used,
        "baseline_used": final.baseline_used,
        "stop_reasons": list(final.stop_reasons),
    }
    return output, outcome


def _stage_metrics(
    rows: Sequence[Mapping[str, Any]],
    *,
    video_id: str,
    target_frames: Sequence[int],
    target_shot: int,
    rank_key: str,
) -> dict[str, Any]:
    same_video = [row for row in rows if str(row["video_id"]) == video_id]
    exact = [row for row in same_video if int(row["frame_idx"]) in target_frames]
    same_shot = [row for row in same_video if int(row["shot_id"]) == target_shot]
    nearest = min(
        same_video,
        key=lambda row: (
            min(abs(int(row["frame_idx"]) - target) for target in target_frames),
            int(row[rank_key]),
        ),
        default=None,
    )
    return {
        "video_present": bool(same_video),
        "exact_rank": min((int(row[rank_key]) for row in exact), default=None),
        "same_shot_rank": min((int(row[rank_key]) for row in same_shot), default=None),
        "nearest_delta": None
        if nearest is None
        else min(abs(int(nearest["frame_idx"]) - target) for target in target_frames),
        "nearest_rank": None if nearest is None else int(nearest[rank_key]),
    }


def _final_quality(metrics: Mapping[str, Any]) -> tuple[int, int, int, int, int]:
    exact = metrics["exact_rank"]
    same_shot = metrics["same_shot_rank"]
    delta = metrics["nearest_delta"]
    near_rank = metrics["nearest_rank"]
    return (
        0 if exact is not None else 1,
        int(exact) if exact is not None else 10**12,
        int(same_shot) if same_shot is not None else 10**12,
        int(delta) if delta is not None else 10**12,
        int(near_rank) if near_rank is not None else 10**12,
    )


def _severe_regression(baseline: Mapping[str, Any], candidate: Mapping[str, Any]) -> bool:
    left = baseline["exact_rank"]
    right = candidate["exact_rank"]
    exact_loss = left is not None and right is None
    rank_drop = left is not None and right is not None and right - left >= 10
    tier_crossing = bool(
        left is not None
        and (
            (left <= 5 and (right is None or right > 20))
            or (left <= 20 and (right is None or right > 50))
            or (left <= 50 and (right is None or right > 100))
        )
    )
    shot_loss = baseline["same_shot_rank"] is not None and candidate["same_shot_rank"] is None
    return exact_loss or rank_drop or tier_crossing or shot_loss


def score_frame_depth_outputs(
    records: Sequence[Any],
    checkpoints: Mapping[str, Mapping[str, Any]],
    baseline_outputs: Mapping[str, Mapping[str, Any]],
    candidate_outputs: Mapping[str, Mapping[str, Any]],
    *,
    reference_shot_by_query: Mapping[str, int],
) -> dict[str, Any]:
    """Score all KIS/QA outputs and retain the full causal stage chain."""

    applicable = tuple(record for record in records if record.query_type in {"KIS", "QA"})
    controls = [record.query_id for record in records if record.query_type == "TRAKE"]
    expected = {record.query_id for record in applicable}
    _require(set(checkpoints) == expected, "checkpoint coverage is incomplete")
    _require(set(baseline_outputs) == expected, "baseline output coverage is incomplete")
    _require(set(candidate_outputs) == expected, "candidate output coverage is incomplete")
    _require(set(reference_shot_by_query) == expected, "reference shot coverage is incomplete")

    rows: list[dict[str, Any]] = []
    causal: list[dict[str, Any]] = []
    for record in applicable:
        query_id = record.query_id
        target_frames = tuple(int(value) for value in record.mapped_frame_ids)
        target_shot = int(reference_shot_by_query[query_id])
        checkpoint = checkpoints[query_id]
        admitted = set(baseline_outputs[query_id]["shared_evidence"]["admitted_video_ids"])
        within_rows = [
            {
                "video_id": item["row"]["video_id"],
                "frame_idx": int(item["row"]["frame_idx"]),
                "shot_id": int(item["row"]["shot_id"]),
                "rank_within_video": rank,
            }
            for run in checkpoint["within_video_runs"]
            if run["target"]["video_id"] in admitted
            for rank, item in enumerate(run["observed_candidates"], start=1)
        ]
        within = _stage_metrics(
            within_rows,
            video_id=record.video_id,
            target_frames=target_frames,
            target_shot=target_shot,
            rank_key="rank_within_video",
        )

        policy_metrics: dict[str, dict[str, dict[str, Any]]] = {}
        for name, output in (
            ("baseline", baseline_outputs[query_id]),
            ("candidate", candidate_outputs[query_id]),
        ):
            policy_metrics[name] = {
                "retained": _stage_metrics(
                    output["retained"],
                    video_id=record.video_id,
                    target_frames=target_frames,
                    target_shot=target_shot,
                    rank_key="rank_within_video",
                ),
                "after_rematch": _stage_metrics(
                    output["after_rematch"],
                    video_id=record.video_id,
                    target_frames=target_frames,
                    target_shot=target_shot,
                    rank_key="rank",
                ),
                "x3_input": _stage_metrics(
                    output["x3_input"],
                    video_id=record.video_id,
                    target_frames=target_frames,
                    target_shot=target_shot,
                    rank_key="best_source_rank",
                ),
                "final": _stage_metrics(
                    output["ranked"],
                    video_id=record.video_id,
                    target_frames=target_frames,
                    target_shot=target_shot,
                    rank_key="rank",
                ),
            }
        baseline_final = policy_metrics["baseline"]["final"]
        candidate_final = policy_metrics["candidate"]["final"]
        left_quality = _final_quality(baseline_final)
        right_quality = _final_quality(candidate_final)
        winner = (
            "TIE"
            if left_quality == right_quality
            else ("CANDIDATE_WIN" if right_quality < left_quality else "BASELINE_WIN")
        )
        severe = _severe_regression(baseline_final, candidate_final)
        candidate_exact_sources = next(
            (
                item["arms"]
                for item in candidate_outputs[query_id]["ranked"]
                if item["video_id"] == record.video_id and int(item["frame_idx"]) in target_frames
            ),
            [],
        )
        extra_exact_retained = (
            policy_metrics["baseline"]["retained"]["exact_rank"] is None
            and policy_metrics["candidate"]["retained"]["exact_rank"] is not None
        )
        causal_note_parts = []
        if extra_exact_retained:
            causal_note_parts.append("5x3 retained new exact evidence")
        if (
            policy_metrics["baseline"]["retained"]["same_shot_rank"] is None
            and policy_metrics["candidate"]["retained"]["same_shot_rank"] is not None
        ):
            causal_note_parts.append("5x3 retained new same-shot evidence")
        if "search_v2_phase5" in candidate_exact_sources:
            causal_note_parts.append("exact final slot has localization contribution")
        if winner == "TIE":
            causal_note_parts.append("final output tied")
        elif winner == "CANDIDATE_WIN":
            causal_note_parts.append("5x3 improved final ordering")
        else:
            causal_note_parts.append("5x3 regressed final ordering")

        rows.append(
            {
                "query_id": query_id,
                "query_type": record.query_type,
                "reference_video": record.video_id,
                "baseline_exact_final_rank": baseline_final["exact_rank"],
                "candidate_exact_final_rank": candidate_final["exact_rank"],
                "baseline_nearest_delta": baseline_final["nearest_delta"],
                "candidate_nearest_delta": candidate_final["nearest_delta"],
                "baseline_same_shot_rank": baseline_final["same_shot_rank"],
                "candidate_same_shot_rank": candidate_final["same_shot_rank"],
                "baseline_retained_exact": policy_metrics["baseline"]["retained"]["exact_rank"]
                is not None,
                "candidate_retained_exact": policy_metrics["candidate"]["retained"]["exact_rank"]
                is not None,
                "baseline_x3_input_exact_rank": policy_metrics["baseline"]["x3_input"][
                    "exact_rank"
                ],
                "candidate_x3_input_exact_rank": policy_metrics["candidate"]["x3_input"][
                    "exact_rank"
                ],
                "winner": winner,
                "regression_severity": "SEVERE" if severe else "NONE",
                "causal_note": "; ".join(causal_note_parts),
            }
        )
        causal.append(
            {
                "query_id": query_id,
                "query_type": record.query_type,
                "reference": {
                    "video_id": record.video_id,
                    "frame_idx": target_frames[0],
                    "shot_id": target_shot,
                },
                "exact_within_rank": within["exact_rank"],
                "same_shot_within_rank": within["same_shot_rank"],
                "exact_retained_5x1": policy_metrics["baseline"]["retained"]["exact_rank"]
                is not None,
                "exact_retained_5x3": policy_metrics["candidate"]["retained"]["exact_rank"]
                is not None,
                "same_shot_retained_5x1": policy_metrics["baseline"]["retained"]["same_shot_rank"]
                is not None,
                "same_shot_retained_5x3": policy_metrics["candidate"]["retained"]["same_shot_rank"]
                is not None,
                "exact_after_rematch_5x1": policy_metrics["baseline"]["after_rematch"]["exact_rank"]
                is not None,
                "exact_after_rematch_5x3": policy_metrics["candidate"]["after_rematch"][
                    "exact_rank"
                ]
                is not None,
                "same_shot_after_rematch_5x1": policy_metrics["baseline"]["after_rematch"][
                    "same_shot_rank"
                ],
                "same_shot_after_rematch_5x3": policy_metrics["candidate"]["after_rematch"][
                    "same_shot_rank"
                ],
                "exact_rank_x3_input_5x1": policy_metrics["baseline"]["x3_input"]["exact_rank"],
                "exact_rank_x3_input_5x3": policy_metrics["candidate"]["x3_input"]["exact_rank"],
                "same_shot_rank_x3_input_5x1": policy_metrics["baseline"]["x3_input"][
                    "same_shot_rank"
                ],
                "same_shot_rank_x3_input_5x3": policy_metrics["candidate"]["x3_input"][
                    "same_shot_rank"
                ],
                "exact_rank_x3_final_5x1": baseline_final["exact_rank"],
                "exact_rank_x3_final_5x3": candidate_final["exact_rank"],
                "same_shot_rank_x3_final_5x1": baseline_final["same_shot_rank"],
                "same_shot_rank_x3_final_5x3": candidate_final["same_shot_rank"],
                "candidate_exact_final_sources": candidate_exact_sources,
                "extra_exact_retained": extra_exact_retained,
                "extra_exact_reaches_final_via_localization": extra_exact_retained
                and "search_v2_phase5" in candidate_exact_sources,
            }
        )

    def aggregate(prefix: str) -> dict[str, Any]:
        exact_key = f"{prefix}_exact_final_rank"
        delta_key = f"{prefix}_nearest_delta"
        shot_key = f"{prefix}_same_shot_rank"
        deltas = [int(row[delta_key]) for row in rows if row[delta_key] is not None]
        ordered = sorted(deltas)
        return {
            "reference_video_hit": sum(row[delta_key] is not None for row in rows),
            "top1": sum(row[exact_key] == 1 for row in rows),
            "top5": sum(row[exact_key] is not None and row[exact_key] <= 5 for row in rows),
            "top20": sum(row[exact_key] is not None and row[exact_key] <= 20 for row in rows),
            "top50": sum(row[exact_key] is not None and row[exact_key] <= 50 for row in rows),
            "top100": sum(row[exact_key] is not None and row[exact_key] <= 100 for row in rows),
            "median_frame_delta": statistics.median(deltas) if deltas else None,
            "p90_frame_delta": ordered[max(0, math.ceil(0.9 * len(ordered)) - 1)]
            if ordered
            else None,
            "same_shot_hit": sum(row[shot_key] is not None for row in rows),
        }

    return {
        "schema": FRAME_DEPTH_RESULT_SCHEMA,
        "applicable_query_count": len(applicable),
        "trake_excluded_query_ids": controls,
        "paired_rows": rows,
        "causal_ledger": causal,
        "baseline": aggregate("baseline"),
        "candidate": aggregate("candidate"),
        "candidate_win_count": sum(row["winner"] == "CANDIDATE_WIN" for row in rows),
        "baseline_win_count": sum(row["winner"] == "BASELINE_WIN" for row in rows),
        "tie_count": sum(row["winner"] == "TIE" for row in rows),
        "unresolved_count": 0,
        "severe_candidate_regressions": sum(row["regression_severity"] == "SEVERE" for row in rows),
        "extra_exact_retained_count": sum(row["extra_exact_retained"] for row in causal),
        "extra_exact_reaches_final_via_localization_count": sum(
            row["extra_exact_reaches_final_via_localization"] for row in causal
        ),
    }


__all__ = [
    "BASELINE_5X1",
    "CANDIDATE_5X3",
    "FRAME_DEPTH_POLICIES",
    "FrameDepthCalibrationError",
    "MAX_EXPERIMENTAL_LOCALIZATIONS",
    "policy_difference_only_max_frames_per_clue",
    "replay_frame_depth_policy",
    "score_frame_depth_outputs",
]
