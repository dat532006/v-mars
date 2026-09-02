"""Frozen-result checks for the R2 X3 paired ablation."""

from __future__ import annotations

import json
from pathlib import Path

from backend.aic.r2_x3_amendment import A2_PREFIX_K10


def test_frozen_full_result_covers_28_non_trake_queries_and_supports_a2() -> None:
    result = json.loads(
        Path("runs/r2-x3-causal-amendment-ablation/paired_result.json").read_text(encoding="utf-8")
    )
    assert result["applicable_query_count"] == 28
    assert result["trake_excluded_query_ids"] == ["q8", "q21"]
    assert result["recommendation"] == "RECOMMEND_X3_A2"
    assert result["paired"][A2_PREFIX_K10.policy_id]["severe_regressions"] == 0
    assert result["rank_protection"]["le_10"][A2_PREFIX_K10.policy_id]["outside_top20"] == 0


def test_silver_labels_remain_outside_production_and_experimental_policy_module() -> None:
    for path in (
        Path("backend/aic/search_v2/localization.py"),
        Path("backend/aic/r2_x3_amendment.py"),
    ):
        source = path.read_text(encoding="utf-8").lower()
        assert "aic_r2_silver_gt" not in source
        assert "silver_reference" not in source
