"""Deterministic, experiment-only R2 X3 stage ledger and rank protection.

The production selector remains :func:`select_final_slots`.  This module restores
the frozen 5x1 evidence and compares that exact behavior with two bounded
protected-prefix permutations of the same current pre-diversity top 100.  It
does not retrieve, infer, translate, change membership, or mutate a production
default.
"""

from __future__ import annotations

import math
import statistics
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from backend.aic.fusion import (
    DEFAULT_RRF_K,
    DEFAULT_TOP,
    FusedItem,
    diversify_by_shot,
    rrf_detailed,
)
from backend.aic.r2_frame_depth_calibration import (
    BASELINE_5X1,
    _identity_record,
    replay_frame_depth_policy,
)
from backend.aic.r2_paired_phase5 import _restore_checkpoint, canonical_sha256
from backend.aic.scoring import RANK_THRESHOLDS
from backend.aic.search_v2.localization import (
    STOP_X3_FALLBACK,
    FinalSlotSelection,
    LocalizationError,
)

X3_STAGE_LEDGER_SCHEMA = "aic.r2.x3_stage_ledger.v1"
X3_POLICY_OUTPUT_SCHEMA = "aic.r2.x3_policy_output.v1"
X3_RESULT_SCHEMA = "aic.r2.x3_amendment_result.v1"


@dataclass(frozen=True)
class X3Policy:
    policy_id: str
    best_source_prefix_k: int | None
    preserve_protected_order_through_diversity: bool

    def to_record(self) -> dict[str, Any]:
        return {
            "policy_id": self.policy_id,
            "best_source_prefix_k": self.best_source_prefix_k,
            "preserve_protected_order_through_diversity": (
                self.preserve_protected_order_through_diversity
            ),
            "tail_policy": "CURRENT_X3_RRF_ORDER_WITH_SEEDED_SHOT_DIVERSITY",
            "membership_policy": "CURRENT_X3_PRE_DIVERSITY_TOP100_UNCHANGED",
        }


A0_CURRENT_X3 = X3Policy("A0_CURRENT_X3", None, False)
A1_PREFIX_K5 = X3Policy("A1_BEST_SOURCE_PREFIX_PROTECTION_K5", 5, True)
A2_PREFIX_K10 = X3Policy("A2_BEST_SOURCE_PREFIX_PROTECTION_K10", 10, True)
X3_POLICIES = (A0_CURRENT_X3, A1_PREFIX_K5, A2_PREFIX_K10)


class X3AmendmentError(ValueError):
    """Frozen X3 evidence cannot be replayed without guessing."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise X3AmendmentError(message)


def _identity(item: FusedItem) -> tuple[str, int]:
    try:
        return item.video_id, int(item.frame_id)
    except ValueError as exc:
        raise X3AmendmentError("X3 experiment only supports official frame identities") from exc


def _source_state(localization: Any, legacy: Sequence[FusedItem]) -> dict[str, Any]:
    ranked_localizations = sorted(
        localization.localizations,
        key=lambda item: (-item.score, item.video_id, item.frame.frame_idx, item.localization_id),
    )
    raw: list[dict[str, Any]] = []
    localization_ranked: list[tuple[str, str]] = []
    localization_ranks: dict[tuple[str, int], int] = {}
    for raw_rank, item in enumerate(ranked_localizations, start=1):
        key = (item.video_id, item.frame.frame_idx)
        raw.append(
            {
                "source": "search_v2_phase5",
                "source_raw_rank": raw_rank,
                "video_id": key[0],
                "frame_idx": key[1],
                "score": float(item.score),
                "localization_id": item.localization_id,
            }
        )
        if key not in localization_ranks:
            localization_ranks[key] = len(localization_ranked) + 1
            localization_ranked.append((key[0], str(key[1])))

    legacy_ranked: list[tuple[str, str]] = []
    legacy_ranks: dict[tuple[str, int], int] = {}
    for raw_rank, item in enumerate(legacy, start=1):
        key = _identity(item)
        raw.append(
            {
                "source": "legacy_fused",
                "source_raw_rank": raw_rank,
                "video_id": key[0],
                "frame_idx": key[1],
                "score": float(item.score),
                "legacy_arms": list(item.arms),
            }
        )
        if key not in legacy_ranks:
            legacy_ranks[key] = len(legacy_ranked) + 1
            legacy_ranked.append((key[0], str(key[1])))

    ordered_union = list(localization_ranks)
    ordered_union.extend(key for key in legacy_ranks if key not in localization_ranks)
    union_rank = {key: rank for rank, key in enumerate(ordered_union, start=1)}
    return {
        "raw": raw,
        "localization_ranked": localization_ranked,
        "localization_ranks": localization_ranks,
        "legacy_ranked": legacy_ranked,
        "legacy_ranks": legacy_ranks,
        "ordered_union": ordered_union,
        "union_rank": union_rank,
    }


def _rrf_top100(state: Mapping[str, Any]) -> list[FusedItem]:
    return rrf_detailed(
        [list(state["localization_ranked"]), list(state["legacy_ranked"])],
        k=DEFAULT_RRF_K,
        top=DEFAULT_TOP,
        names=["search_v2_phase5", "legacy_fused"],
    )


def build_current_x3_stage_ledger(
    localization: Any,
    legacy: Sequence[FusedItem],
    *,
    shot_map: Mapping[tuple[str, int], int],
    official_n: Mapping[tuple[str, int], int],
) -> dict[str, Any]:
    """Decompose current X3 without changing any stage behavior."""

    localization.validate()
    state = _source_state(localization, legacy)
    pre = _rrf_top100(state)
    post = diversify_by_shot(pre, dict(shot_map))
    final = post[:DEFAULT_TOP]
    pre_rank = {_identity(item): rank for rank, item in enumerate(pre, start=1)}
    post_rank = {_identity(item): rank for rank, item in enumerate(post, start=1)}
    final_rank = {_identity(item): rank for rank, item in enumerate(final, start=1)}

    candidates: list[dict[str, Any]] = []
    for key in state["ordered_union"]:
        loc_rank = state["localization_ranks"].get(key)
        legacy_rank = state["legacy_ranks"].get(key)
        sources = [
            source
            for source, present in (
                ("search_v2_phase5", loc_rank is not None),
                ("legacy_fused", legacy_rank is not None),
            )
            if present
        ]
        rrf_item = next((item for item in pre if _identity(item) == key), None)
        candidates.append(
            _identity_record(
                video_id=key[0],
                frame_idx=key[1],
                official_n=official_n,
                shot_map=shot_map,
                source_count=len(sources),
                source_agreement=len(sources) > 1,
                sources=sources,
                localization_rank=loc_rank,
                legacy_rank=legacy_rank,
                best_source_rank=min(value for value in (loc_rank, legacy_rank) if value),
                rank_after_identity_dedup=state["union_rank"][key],
                rrf_rank=pre_rank.get(key),
                rrf_score=None if rrf_item is None else float(rrf_item.score),
                rrf_first_seen_rank0=None if rrf_item is None else int(rrf_item.first_seen_rank0),
                shot_diversity_rank=post_rank.get(key),
                final_rank=final_rank.get(key),
            )
        )

    pre_ids = [_identity(item) for item in pre]
    post_ids = [_identity(item) for item in post]
    return {
        "schema": X3_STAGE_LEDGER_SCHEMA,
        "rrf_k": DEFAULT_RRF_K,
        "stage_order": [
            "X0_RAW_X3_OCCURRENCES",
            "X1_EXACT_IDENTITY_DEDUP",
            "X2_RRF_PRE_DIVERSITY_TOP100",
            "X3_AUTHORITATIVE_SHOT_DIVERSITY",
            "X4_FINAL_100_VALIDATION",
        ],
        "raw_occurrences": state["raw"],
        "candidates": candidates,
        "counts": {
            "raw_occurrence_count": len(state["raw"]),
            "localization_raw_count": len(localization.localizations),
            "localization_unique_count": len(state["localization_ranks"]),
            "legacy_raw_count": len(legacy),
            "legacy_unique_count": len(state["legacy_ranks"]),
            "unique_candidate_count": len(state["ordered_union"]),
            "duplicate_count": len(state["raw"]) - len(state["ordered_union"]),
            "pre_diversity_count": len(pre),
            "post_diversity_count": len(post),
            "final_count": len(final),
            "distinct_final_shots": len({(key[0], shot_map[key]) for key in final_rank}),
            "shot_diversity_position_changes": sum(
                left != right for left, right in zip(pre_ids, post_ids, strict=True)
            ),
        },
        "fallback_state": "NOT_USED",
    }


def _remaining_tier_sizes(prefix_size: int) -> tuple[int, ...]:
    previous = 0
    sizes: list[int] = []
    for threshold in RANK_THRESHOLDS:
        consumed = max(0, min(prefix_size, threshold) - previous)
        remaining = (threshold - previous) - consumed
        if remaining:
            sizes.append(remaining)
        previous = threshold
    _require(sum(sizes) == DEFAULT_TOP - prefix_size, "protected prefix exceeded final bound")
    return tuple(sizes)


def _shot_key(
    item: FusedItem,
    shot_map: Mapping[tuple[str, int], int],
    *,
    unknown_ordinal: int,
) -> tuple[str, int]:
    key = _identity(item)
    return (key[0], int(shot_map[key])) if key in shot_map else (key[0], -unknown_ordinal)


def _diversify_tail(
    protected: Sequence[FusedItem],
    tail: Sequence[FusedItem],
    *,
    shot_map: Mapping[tuple[str, int], int],
) -> list[FusedItem]:
    used_frames = {_identity(item) for item in protected}
    used_shots = {
        _shot_key(item, shot_map, unknown_ordinal=index + 1) for index, item in enumerate(protected)
    }
    selected: list[FusedItem] = list(protected)
    tail_list = list(tail)
    for size in _remaining_tier_sizes(len(protected)):
        picked: list[FusedItem] = []
        for index, item in enumerate(tail_list):
            key = _identity(item)
            shot = _shot_key(item, shot_map, unknown_ordinal=DEFAULT_TOP + index + 1)
            if len(picked) >= size:
                break
            if key in used_frames or shot in used_shots:
                continue
            picked.append(item)
            used_frames.add(key)
            used_shots.add(shot)
        if len(picked) < size:
            for item in tail_list:
                key = _identity(item)
                if len(picked) >= size:
                    break
                if key in used_frames:
                    continue
                picked.append(item)
                used_frames.add(key)
        selected.extend(picked)
    return selected


def select_experimental_x3_slots(
    localization: Any,
    legacy: Sequence[FusedItem],
    *,
    shot_map: Mapping[tuple[str, int], int] | None,
    policy: X3Policy,
    top: int = DEFAULT_TOP,
) -> FinalSlotSelection:
    """Apply a frozen experimental policy; A0 delegates to production code."""

    if policy is A0_CURRENT_X3:
        from backend.aic.search_v2.localization import select_final_slots

        return select_final_slots(localization, legacy, shot_map=shot_map, top=top)
    _require(policy in X3_POLICIES, "unregistered X3 policy")
    reasons: list[str] = []
    baseline = tuple(legacy)
    try:
        localization.validate()
        if top != DEFAULT_TOP or len(baseline) < top or shot_map is None:
            raise LocalizationError(
                "experimental rank protection requires current dense official top100"
            )
        state = _source_state(localization, baseline)
        pre = _rrf_top100(state)
        _require(len(pre) == top, "current X3 pre-diversity list is not dense")
        rank_by_id = {_identity(item): rank for rank, item in enumerate(pre, start=1)}
        threshold = int(policy.best_source_prefix_k or 0)

        def best_source_rank(item: FusedItem) -> int:
            key = _identity(item)
            return min(
                value
                for value in (
                    state["localization_ranks"].get(key),
                    state["legacy_ranks"].get(key),
                )
                if value is not None
            )

        protected = [item for item in pre if best_source_rank(item) <= threshold]
        protected.sort(key=lambda item: (best_source_rank(item), rank_by_id[_identity(item)]))
        protected_ids = {_identity(item) for item in protected}
        tail = [item for item in pre if _identity(item) not in protected_ids]
        merged = _diversify_tail(protected, tail, shot_map=shot_map)[:top]
        identities = [_identity(item) for item in merged]
        if len(identities) != top or len(set(identities)) != top:
            raise LocalizationError("experimental X3 did not produce 100 unique slots")
        if set(identities) != {_identity(item) for item in pre}:
            raise LocalizationError("experimental X3 changed current top100 membership")
        if not any("legacy_fused" in item.arms for item in merged):
            raise LocalizationError("experimental X3 lost the legacy baseline")
        return FinalSlotSelection(tuple(merged), False, True, tuple(reasons))
    except Exception:
        reasons.append(STOP_X3_FALLBACK)
        return FinalSlotSelection(baseline[:top], True, bool(baseline), tuple(reasons))


def replay_x3_policy(
    checkpoint: Mapping[str, Any], policy: X3Policy
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Replay only X3 over the exact current 5x1 localization and legacy evidence."""

    baseline_output, outcome = replay_frame_depth_policy(checkpoint, BASELINE_5X1)
    restored = _restore_checkpoint(checkpoint)
    legacy, shot_map, official_n = restored[5], restored[7], restored[8]
    ledger = build_current_x3_stage_ledger(
        outcome.adjusted_localization,
        legacy,
        shot_map=shot_map,
        official_n=official_n,
    )
    selected = select_experimental_x3_slots(
        outcome.adjusted_localization,
        legacy,
        shot_map=shot_map,
        policy=policy,
    )
    _require(not selected.fallback_used, "frozen X3 replay unexpectedly used fallback")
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
        for rank, item in enumerate(selected.slots, start=1)
    ]
    final_rank = {(row["video_id"], row["frame_idx"]): row["rank"] for row in ranked}
    threshold = policy.best_source_prefix_k
    protected = [
        row
        for row in ledger["candidates"]
        if threshold is not None
        and row["rrf_rank"] is not None
        and row["best_source_rank"] <= threshold
    ]
    output = {
        "schema": X3_POLICY_OUTPUT_SCHEMA,
        "query_id": str(checkpoint["query_id"]),
        "query_type": str(checkpoint["query_type"]),
        "checkpoint_digest": str(checkpoint["checkpoint_digest"]),
        "policy": policy.to_record(),
        "policy_hash": canonical_sha256(policy.to_record()),
        "same_upstream_evidence": True,
        "same_x3_input_occurrences": True,
        "stage_ledger_digest": canonical_sha256(ledger),
        "protected_prefix": sorted(
            (
                {
                    "video_id": row["video_id"],
                    "frame_idx": row["frame_idx"],
                    "best_source_rank": row["best_source_rank"],
                    "baseline_rrf_rank": row["rrf_rank"],
                    "candidate_final_rank": final_rank[(row["video_id"], row["frame_idx"])],
                }
                for row in protected
            ),
            key=lambda row: (row["candidate_final_rank"], row["video_id"], row["frame_idx"]),
        ),
        "ranked": ranked,
        "fallback_used": selected.fallback_used,
        "baseline_used": selected.baseline_used,
        "stop_reasons": list(selected.stop_reasons),
        "cost": {
            "raw_occurrence_count": ledger["counts"]["raw_occurrence_count"],
            "unique_candidate_count": ledger["counts"]["unique_candidate_count"],
            "dedup_count": ledger["counts"]["duplicate_count"],
            "protected_prefix_size": len(protected),
            "tail_candidate_count": DEFAULT_TOP - len(protected),
            "distinct_final_shots": len({(row["video_id"], row["shot_id"]) for row in ranked}),
            "final_membership_difference_from_a0": len(
                set(final_rank)
                ^ {(row["video_id"], row["frame_idx"]) for row in baseline_output["ranked"]}
            ),
        },
    }
    return output, ledger


def _stage_metrics(
    rows: Sequence[Mapping[str, Any]],
    *,
    video_id: str,
    target_frames: Sequence[int],
    target_shot: int,
    rank_key: str,
) -> dict[str, Any]:
    same_video = [row for row in rows if row["video_id"] == video_id]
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


def _quality(metrics: Mapping[str, Any]) -> tuple[int, int, int, int, int]:
    return tuple(
        10**12 if value is None else int(value)
        for value in (
            metrics["exact_rank"],
            metrics["exact_rank"],
            metrics["same_shot_rank"],
            metrics["nearest_delta"],
            metrics["nearest_rank"],
        )
    )


def _severe(baseline: Mapping[str, Any], candidate: Mapping[str, Any]) -> bool:
    left, right = baseline["exact_rank"], candidate["exact_rank"]
    return bool(
        (left is not None and right is None)
        or (left is not None and right is not None and right - left >= 10)
        or (
            left is not None
            and (
                (left <= 5 and (right is None or right > 20))
                or (left <= 20 and (right is None or right > 50))
                or (left <= 50 and (right is None or right > 100))
            )
        )
        or (baseline["same_shot_rank"] is not None and candidate["same_shot_rank"] is None)
    )


def _aggregate(rows: Sequence[Mapping[str, Any]], policy_id: str) -> dict[str, Any]:
    metrics = [row["policies"][policy_id] for row in rows]
    deltas = sorted(
        int(row["nearest_delta"]) for row in metrics if row["nearest_delta"] is not None
    )
    shot_ranks = sorted(
        int(row["same_shot_rank"]) for row in metrics if row["same_shot_rank"] is not None
    )
    return {
        "reference_video_hit": sum(row["video_present"] for row in metrics),
        "top1": sum(row["exact_rank"] == 1 for row in metrics),
        "top5": sum(row["exact_rank"] is not None and row["exact_rank"] <= 5 for row in metrics),
        "top20": sum(row["exact_rank"] is not None and row["exact_rank"] <= 20 for row in metrics),
        "top50": sum(row["exact_rank"] is not None and row["exact_rank"] <= 50 for row in metrics),
        "top100": sum(row["exact_rank"] is not None for row in metrics),
        "same_shot_hit": len(shot_ranks),
        "same_shot_top1": sum(rank <= 1 for rank in shot_ranks),
        "same_shot_top5": sum(rank <= 5 for rank in shot_ranks),
        "same_shot_top20": sum(rank <= 20 for rank in shot_ranks),
        "same_shot_top50": sum(rank <= 50 for rank in shot_ranks),
        "same_shot_top100": sum(rank <= 100 for rank in shot_ranks),
        "median_same_shot_rank": statistics.median(shot_ranks) if shot_ranks else None,
        "median_frame_delta": statistics.median(deltas) if deltas else None,
        "p90_frame_delta": deltas[max(0, math.ceil(0.9 * len(deltas)) - 1)] if deltas else None,
    }


def score_x3_outputs(
    records: Sequence[Any],
    outputs: Mapping[str, Mapping[str, Mapping[str, Any]]],
    ledgers: Mapping[str, Mapping[str, Any]],
    *,
    reference_shot_by_query: Mapping[str, int],
) -> dict[str, Any]:
    applicable = tuple(record for record in records if record.query_type in {"KIS", "QA"})
    expected = {record.query_id for record in applicable}
    _require(set(ledgers) == expected, "stage ledger coverage is incomplete")
    for policy in X3_POLICIES:
        _require(
            set(outputs[policy.policy_id]) == expected, f"{policy.policy_id} coverage incomplete"
        )

    rows: list[dict[str, Any]] = []
    for record in applicable:
        query_id = record.query_id
        target_frames = tuple(int(value) for value in record.mapped_frame_ids)
        target_shot = int(reference_shot_by_query[query_id])
        policy_metrics = {
            policy.policy_id: _stage_metrics(
                outputs[policy.policy_id][query_id]["ranked"],
                video_id=record.video_id,
                target_frames=target_frames,
                target_shot=target_shot,
                rank_key="rank",
            )
            for policy in X3_POLICIES
        }
        candidate = next(
            (
                item
                for item in ledgers[query_id]["candidates"]
                if item["video_id"] == record.video_id and int(item["frame_idx"]) in target_frames
            ),
            None,
        )
        baseline = policy_metrics[A0_CURRENT_X3.policy_id]
        paired = {}
        for policy in (A1_PREFIX_K5, A2_PREFIX_K10):
            current = policy_metrics[policy.policy_id]
            left, right = _quality(baseline), _quality(current)
            paired[policy.policy_id] = {
                "winner": "TIE"
                if left == right
                else ("CANDIDATE_WIN" if right < left else "BASELINE_WIN"),
                "severe_regression": _severe(baseline, current),
            }
        rows.append(
            {
                "query_id": query_id,
                "query_type": record.query_type,
                "reference_video": record.video_id,
                "reference_frames": list(target_frames),
                "reference_shot": target_shot,
                "best_source_rank": None if candidate is None else candidate["best_source_rank"],
                "legacy_rank": None if candidate is None else candidate["legacy_rank"],
                "localization_rank": None if candidate is None else candidate["localization_rank"],
                "source_count": 0 if candidate is None else candidate["source_count"],
                "source_agreement": False if candidate is None else candidate["source_agreement"],
                "rank_after_identity_dedup": None
                if candidate is None
                else candidate["rank_after_identity_dedup"],
                "rrf_rank": None if candidate is None else candidate["rrf_rank"],
                "shot_diversity_rank": None
                if candidate is None
                else candidate["shot_diversity_rank"],
                "final_rank": None if candidate is None else candidate["final_rank"],
                "policies": policy_metrics,
                "paired": paired,
            }
        )

    rank_protection: dict[str, Any] = {}
    for threshold in (5, 10, 20):
        per_policy: dict[str, Any] = {}
        cases = [
            (query_id, candidate)
            for query_id, ledger in ledgers.items()
            for candidate in ledger["candidates"]
            if candidate["best_source_rank"] <= threshold
        ]
        for policy in X3_POLICIES:
            demotions: list[int] = []
            final_ranks: list[int] = []
            for query_id, candidate in cases:
                ranks = {
                    (row["video_id"], row["frame_idx"]): row["rank"]
                    for row in outputs[policy.policy_id][query_id]["ranked"]
                }
                final = int(ranks.get((candidate["video_id"], candidate["frame_idx"]), 101))
                final_ranks.append(final)
                demotions.append(final - int(candidate["best_source_rank"]))
            ordered = sorted(demotions)
            per_policy[policy.policy_id] = {
                "case_count": len(cases),
                "mean_final_demotion": statistics.mean(demotions) if demotions else None,
                "median_final_demotion": statistics.median(demotions) if demotions else None,
                "p90_final_demotion": ordered[max(0, math.ceil(0.9 * len(ordered)) - 1)]
                if ordered
                else None,
                "demoted_by_at_least_10": sum(value >= 10 for value in demotions),
                "outside_top20": sum(value > 20 for value in final_ranks),
                "outside_top50": sum(value > 50 for value in final_ranks),
                "outside_top100": sum(value > 100 for value in final_ranks),
            }
        rank_protection[f"le_{threshold}"] = per_policy

    paired_aggregate = {}
    for policy in (A1_PREFIX_K5, A2_PREFIX_K10):
        entries = [row["paired"][policy.policy_id] for row in rows]
        paired_aggregate[policy.policy_id] = {
            "candidate_wins": sum(row["winner"] == "CANDIDATE_WIN" for row in entries),
            "baseline_wins": sum(row["winner"] == "BASELINE_WIN" for row in entries),
            "ties": sum(row["winner"] == "TIE" for row in entries),
            "unresolved": 0,
            "severe_regressions": sum(row["severe_regression"] for row in entries),
        }
    return {
        "schema": X3_RESULT_SCHEMA,
        "applicable_query_count": len(applicable),
        "trake_excluded_query_ids": [
            record.query_id for record in records if record.query_type == "TRAKE"
        ],
        "query_rows": rows,
        "metrics": {policy.policy_id: _aggregate(rows, policy.policy_id) for policy in X3_POLICIES},
        "paired": paired_aggregate,
        "rank_protection": rank_protection,
    }


__all__ = [
    "A0_CURRENT_X3",
    "A1_PREFIX_K5",
    "A2_PREFIX_K10",
    "X3_POLICIES",
    "X3AmendmentError",
    "build_current_x3_stage_ledger",
    "replay_x3_policy",
    "score_x3_outputs",
    "select_experimental_x3_slots",
]
