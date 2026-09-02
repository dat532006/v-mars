"""Independent promotion gates for the frozen X3 A2 candidate."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import backend.aic.r2_x3_amendment as amendment
from backend.aic.r2_frame_depth_calibration import BASELINE_5X1, replay_frame_depth_policy
from backend.aic.r2_paired_phase5 import _restore_checkpoint, canonical_json_bytes, canonical_sha256
from backend.aic.r2_x3_amendment import A0_CURRENT_X3, A2_PREFIX_K10, replay_x3_policy

ROOT = Path(".")
PROTOCOL = ROOT / "docs/Reports/Round2/data/r2_x3_causal_amendment_protocol_v1.json"
FROZEN = ROOT / "runs/r2-x3-causal-amendment-ablation"
CHECKPOINT_ROOT = ROOT / "runs/r2-retrospective-phase5-paired-closeout-28of28"

EXPECTED_HASHES = {
    PROTOCOL: "09bf726689768119ca87563c55012c0dc911e3df5dad0362802473420221376b",
    FROZEN
    / "stage_ledger.jsonl": "f43b52d10ab595e6de81aefb12061902835e239fe29f68ad9729bfb4d46e540b",
    FROZEN
    / "replay_summary.json": "1f945f179b5ec1c088970a5b2ad5aea9ab1e8295ac91154a4b278e14227899c0",
    FROZEN
    / "paired_result.json": "1fb7ef9b2d17eb5ee3440be38aadfeae33ec9d22a602a94882a3fa06c0a062a3",
    FROZEN
    / "paired_query_table.csv": "07ea18aa9f7aee6044ef2fd4801a08b8e403129a4c6c5c854ce2df9fce27b912",
    CHECKPOINT_ROOT / "neutral_checkpoint_index.json": (
        "dd8ff2ecec2e416acee2ef78664711166bc345c0f30736464d5086ab4df5e885"
    ),
    ROOT / "tests/fixtures/aic_r2_silver_gt_v1.jsonl": (
        "b8bfd97e9e90bd370fb71a1c8b207e131ccecbe1b017ae7f70b7366db12216cd"
    ),
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_frozen_policy_protocol_results_and_source_checkpoints_are_intact() -> None:
    for path, expected in EXPECTED_HASHES.items():
        assert _sha256(path) == expected

    protocol = _load(PROTOCOL)
    frozen_a2 = next(
        row for row in protocol["policies"] if row["policy_id"] == A2_PREFIX_K10.policy_id
    )
    assert A2_PREFIX_K10.best_source_prefix_k == 10
    assert canonical_sha256(A2_PREFIX_K10.to_record()) == frozen_a2["policy_hash"]
    assert (
        _sha256(ROOT / "backend/aic/r2_x3_amendment.py")
        == protocol["code_sha256"]["backend/aic/r2_x3_amendment.py"]
    )

    index = _load(CHECKPOINT_ROOT / "neutral_checkpoint_index.json")
    assert index["engine_head"] == "26133b479413319cdf33631a1dc5e6b340bb5064"
    assert index["expected_query_ids"] == [row["query_id"] for row in index["checkpoints"]]
    for row in index["checkpoints"]:
        checkpoint_path = CHECKPOINT_ROOT / "neutral" / f"{row['query_id']}.json"
        checkpoint = _load(checkpoint_path)
        assert _sha256(checkpoint_path) == row["sha256"]
        assert checkpoint["checkpoint_digest"] == row["checkpoint_digest"]


def test_all_28_a0_and_a2_replays_match_frozen_bytes_and_contracts() -> None:
    index = _load(CHECKPOINT_ROOT / "neutral_checkpoint_index.json")
    for query_id in index["expected_query_ids"]:
        checkpoint = _load(CHECKPOINT_ROOT / "neutral" / f"{query_id}.json")
        a0, _ = replay_x3_policy(checkpoint, A0_CURRENT_X3)
        a2_first, _ = replay_x3_policy(checkpoint, A2_PREFIX_K10)
        a2_second, _ = replay_x3_policy(checkpoint, A2_PREFIX_K10)

        frozen_a0 = _load(FROZEN / "replays/a0_current_x3/run-1" / f"{query_id}.json")
        frozen_a2 = _load(
            FROZEN / "replays/a2_best_source_prefix_protection_k10/run-1" / f"{query_id}.json"
        )
        assert canonical_json_bytes(a0) == canonical_json_bytes(frozen_a0)
        assert canonical_json_bytes(a2_first) == canonical_json_bytes(frozen_a2)
        assert canonical_json_bytes(a2_first) == canonical_json_bytes(a2_second)

        a0_ids = {(row["video_id"], row["frame_idx"]) for row in a0["ranked"]}
        a2_ids = {(row["video_id"], row["frame_idx"]) for row in a2_first["ranked"]}
        official_ids = {
            (row["video_id"], row["official_n"], row["frame_idx"]) for row in a2_first["ranked"]
        }
        assert a2_ids == a0_ids
        assert len(a2_first["ranked"]) == len(a2_ids) == len(official_ids) == 100
        assert any("legacy_fused" in row["arms"] for row in a2_first["ranked"])
        assert a2_first["fallback_used"] is False
        assert a2_first["cost"]["final_membership_difference_from_a0"] == 0

        prefix = a2_first["protected_prefix"]
        assert len(prefix) <= 20
        assert [row["candidate_final_rank"] for row in prefix] == list(range(1, len(prefix) + 1))
        assert all(row["best_source_rank"] <= 10 for row in prefix)


def test_a2_fails_to_the_exact_current_legacy_fallback(monkeypatch) -> None:
    checkpoint = _load(CHECKPOINT_ROOT / "neutral/q4.json")
    _, outcome = replay_frame_depth_policy(checkpoint, BASELINE_5X1)
    restored = _restore_checkpoint(checkpoint)
    legacy, shot_map = restored[5], restored[7]

    cases = (
        (outcome.adjusted_localization, legacy[:10], shot_map, 100),
        (outcome.adjusted_localization, legacy, None, 100),
        (object(), legacy, shot_map, 100),
        (outcome.adjusted_localization, legacy, shot_map, 99),
    )
    for localization, baseline, shots, top in cases:
        selected = amendment.select_experimental_x3_slots(
            localization, baseline, shot_map=shots, policy=A2_PREFIX_K10, top=top
        )
        assert selected.fallback_used is True
        assert selected.slots == tuple(baseline[:top])

    monkeypatch.setattr(
        amendment, "_diversify_tail", lambda protected, tail, shot_map: [protected[0]] * 100
    )
    duplicate = amendment.select_experimental_x3_slots(
        outcome.adjusted_localization, legacy, shot_map=shot_map, policy=A2_PREFIX_K10
    )
    assert duplicate.fallback_used is True
    assert duplicate.slots == tuple(legacy[:100])


def test_frozen_result_meets_the_material_promotion_metrics() -> None:
    result = _load(FROZEN / "paired_result.json")
    a0 = result["metrics"][A0_CURRENT_X3.policy_id]
    a2 = result["metrics"][A2_PREFIX_K10.policy_id]
    paired = result["paired"][A2_PREFIX_K10.policy_id]
    le10_a0 = result["rank_protection"]["le_10"][A0_CURRENT_X3.policy_id]
    le10_a2 = result["rank_protection"]["le_10"][A2_PREFIX_K10.policy_id]

    assert (a0["top1"], a0["top5"], a0["top20"], a0["top50"], a0["top100"]) == (
        1,
        4,
        5,
        7,
        13,
    )
    assert (a2["top1"], a2["top5"], a2["top20"], a2["top50"], a2["top100"]) == (
        1,
        5,
        6,
        9,
        13,
    )
    assert (a0["same_shot_hit"], a2["same_shot_hit"]) == (19, 19)
    assert (a0["median_frame_delta"], a2["median_frame_delta"]) == (13, 13)
    assert (a0["p90_frame_delta"], a2["p90_frame_delta"]) == (422, 422)
    assert (paired["candidate_wins"], paired["baseline_wins"], paired["ties"]) == (3, 7, 18)
    assert paired["severe_regressions"] == 0
    assert le10_a0["case_count"] == le10_a2["case_count"] == 433
    assert (le10_a0["demoted_by_at_least_10"], le10_a2["demoted_by_at_least_10"]) == (22, 2)
    assert (le10_a0["outside_top20"], le10_a2["outside_top20"]) == (18, 0)


def test_a2_is_wired_only_at_the_production_x3_seam_and_defaults_remain_off() -> None:
    policy_source = (ROOT / "backend/aic/r2_x3_amendment.py").read_text(encoding="utf-8").lower()
    localization_source = (ROOT / "backend/aic/search_v2/localization.py").read_text(
        encoding="utf-8"
    )
    service_source = (ROOT / "backend/aic/service.py").read_text(encoding="utf-8")
    api_models = (ROOT / "backend/api/aic_models.py").read_text(encoding="utf-8")
    workspace_models = (ROOT / "backend/api/aic_workspace_models.py").read_text(encoding="utf-8")
    frontend = (ROOT / "frontend/src/aic/screens/ReviewScreen.tsx").read_text(encoding="utf-8")

    assert "silver" not in policy_source
    assert "q4" not in policy_source and "q26" not in policy_source
    assert "r2_x3_amendment" not in localization_source
    assert "r2_x3_amendment" not in service_source
    assert "policy_id=X3_PRODUCTION_POLICY_ID" in localization_source
    assert "X3_PRODUCTION_POLICY_ID = X3_A2_POLICY_ID" in (
        ROOT / "backend/aic/search_v2/x3_policy.py"
    ).read_text(encoding="utf-8")
    assert "experimental_search_v2: bool = False" in api_models
    assert "experimental_search_v2: bool = False" in workspace_models
    assert "useState(false)" in frontend
