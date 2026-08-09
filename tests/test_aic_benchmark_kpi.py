"""Regression pins for the official Final Score benchmark gate."""

from __future__ import annotations

import inspect

from scripts.benchmark import evaluate_kpi


def test_kpi_passes_at_or_above_final_score_threshold() -> None:
    assert evaluate_kpi(True, 50, 0.60) == (True, True)


def test_kpi_fails_below_final_score_threshold() -> None:
    assert evaluate_kpi(True, 50, 0.49) == (True, False)


def test_kpi_without_sufficient_ground_truth_has_no_verdict() -> None:
    assert evaluate_kpi(True, 49, 0.60) == (False, None)


def test_kpi_signature_has_no_legacy_hit_or_mrr_input() -> None:
    parameter_names = inspect.signature(evaluate_kpi).parameters

    assert not any("hit" in name or "mrr" in name for name in parameter_names)
