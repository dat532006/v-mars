"""Focused contracts for the bounded, default-off R2 X3 amendment study."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from backend.aic.r2_frame_depth_calibration import BASELINE_5X1, replay_frame_depth_policy
from backend.aic.r2_paired_phase5 import _restore_checkpoint, canonical_json_bytes
from backend.aic.r2_x3_amendment import (
    A0_CURRENT_X3,
    A1_PREFIX_K5,
    A2_PREFIX_K10,
    X3_POLICIES,
    replay_x3_policy,
    select_experimental_x3_slots,
)
from backend.aic.search_v2.localization import PHASE5_CONTEST_MAX_FRAMES_PER_CLUE

CHECKPOINT_ROOT = Path("runs/r2-retrospective-phase5-paired-closeout-28of28/neutral")


@lru_cache(maxsize=None)
def _checkpoint(query_id: str) -> dict:
    return json.loads((CHECKPOINT_ROOT / f"{query_id}.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def _replay(query_id: str, policy_id: str) -> tuple[dict, dict]:
    policy = next(policy for policy in X3_POLICIES if policy.policy_id == policy_id)
    return replay_x3_policy(_checkpoint(query_id), policy)


def _candidate(ledger: dict, video_id: str, frame_idx: int) -> dict:
    return next(
        row
        for row in ledger["candidates"]
        if row["video_id"] == video_id and row["frame_idx"] == frame_idx
    )


def _rank(output: dict, video_id: str, frame_idx: int) -> int | None:
    row = next(
        (
            row
            for row in output["ranked"]
            if row["video_id"] == video_id and row["frame_idx"] == frame_idx
        ),
        None,
    )
    return None if row is None else int(row["rank"])


def test_a0_exactly_reconstructs_current_x3() -> None:
    checkpoint = _checkpoint("q4")
    expected, _ = replay_frame_depth_policy(checkpoint, BASELINE_5X1)
    observed, _ = _replay("q4", A0_CURRENT_X3.policy_id)
    assert canonical_json_bytes(observed["ranked"]) == canonical_json_bytes(expected["ranked"])


def test_stage_ledger_locates_q4_burial_at_shot_diversity() -> None:
    _, ledger = _replay("q4", A0_CURRENT_X3.policy_id)
    exact = _candidate(ledger, "L30_V072", 700)
    assert exact["legacy_rank"] == exact["best_source_rank"] == 2
    assert exact["rank_after_identity_dedup"] == 6
    assert exact["rrf_rank"] == 4
    assert exact["shot_diversity_rank"] == exact["final_rank"] == 100


def test_stage_ledger_locates_q26_burial_at_shot_diversity() -> None:
    _, ledger = _replay("q26", A0_CURRENT_X3.policy_id)
    exact = _candidate(ledger, "L25_V062", 13950)
    assert exact["legacy_rank"] == exact["best_source_rank"] == 8
    assert exact["rank_after_identity_dedup"] == exact["rrf_rank"] == 13
    assert exact["shot_diversity_rank"] == exact["final_rank"] == 96


def test_candidate_replay_is_deterministic_and_preserves_membership() -> None:
    first, _ = replay_x3_policy(_checkpoint("q4"), A2_PREFIX_K10)
    second, _ = replay_x3_policy(_checkpoint("q4"), A2_PREFIX_K10)
    baseline, _ = _replay("q4", A0_CURRENT_X3.policy_id)
    assert canonical_json_bytes(first) == canonical_json_bytes(second)
    assert {(row["video_id"], row["frame_idx"]) for row in first["ranked"]} == {
        (row["video_id"], row["frame_idx"]) for row in baseline["ranked"]
    }


def test_k5_protects_q4_and_k10_protects_q26() -> None:
    q4, _ = _replay("q4", A1_PREFIX_K5.policy_id)
    q26_k5, _ = _replay("q26", A1_PREFIX_K5.policy_id)
    q26_k10, _ = _replay("q26", A2_PREFIX_K10.policy_id)
    assert _rank(q4, "L30_V072", 700) <= 5
    assert _rank(q26_k5, "L25_V062", 13950) > 20
    assert _rank(q26_k10, "L25_V062", 13950) <= 20


def test_protected_prefix_is_unique_bounded_and_ordered_by_best_source_rank() -> None:
    output, _ = _replay("q4", A2_PREFIX_K10.policy_id)
    prefix = output["protected_prefix"]
    identities = [(row["video_id"], row["frame_idx"]) for row in prefix]
    assert len(prefix) <= 20
    assert len(identities) == len(set(identities))
    assert [row["candidate_final_rank"] for row in prefix] == list(range(1, len(prefix) + 1))
    assert [row["best_source_rank"] for row in prefix] == sorted(
        row["best_source_rank"] for row in prefix
    )


def test_every_policy_emits_100_unique_official_identities_and_keeps_fallback() -> None:
    checkpoint = _checkpoint("q4")
    restored = _restore_checkpoint(checkpoint)
    baseline_output, outcome = replay_frame_depth_policy(checkpoint, BASELINE_5X1)
    legacy, shot_map = restored[5], restored[7]
    for policy in X3_POLICIES:
        output, _ = _replay("q4", policy.policy_id)
        identities = [
            (row["video_id"], row["official_n"], row["frame_idx"]) for row in output["ranked"]
        ]
        assert len(identities) == len(set(identities)) == 100
        assert output["fallback_used"] is False
    fallback = select_experimental_x3_slots(
        outcome.adjusted_localization,
        legacy[:10],
        shot_map=shot_map,
        policy=A1_PREFIX_K5,
    )
    assert fallback.fallback_used is True
    assert fallback.slots == legacy[:10]
    assert baseline_output["fallback_used"] is False


def test_experiment_keeps_production_depth_and_contains_no_label_or_identity_hardcode() -> None:
    source = Path("backend/aic/r2_x3_amendment.py").read_text(encoding="utf-8")
    assert PHASE5_CONTEST_MAX_FRAMES_PER_CLUE == 1
    assert "silver" not in source.lower()
    for forbidden in ("q4", "q26", "L30_V072", "L25_V062", "query_hash"):
        assert forbidden not in source


def test_policy_set_has_only_two_amendments_and_no_a3_without_distinct_cause() -> None:
    assert [policy.policy_id for policy in X3_POLICIES] == [
        "A0_CURRENT_X3",
        "A1_BEST_SOURCE_PREFIX_PROTECTION_K5",
        "A2_BEST_SOURCE_PREFIX_PROTECTION_K10",
    ]
