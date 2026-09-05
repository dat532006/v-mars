"""Stable policy identities for the Search V2 X3 production selector."""

from __future__ import annotations

X3_A0_POLICY_ID = "search-v2-x3-current-a0-v1"
X3_A2_POLICY_ID = "search-v2-x3-best-source-prefix-k10-v1"
X3_A2_BEST_SOURCE_PREFIX_K = 10

# Deliberately code-selected rather than exposed as an operator tuning control.
# Rollback is the narrow change from A2 to the explicit A0 identity here.
X3_PRODUCTION_POLICY_ID = X3_A2_POLICY_ID
X3_SUPPORTED_POLICY_IDS = frozenset((X3_A0_POLICY_ID, X3_A2_POLICY_ID))

__all__ = [
    "X3_A0_POLICY_ID",
    "X3_A2_BEST_SOURCE_PREFIX_K",
    "X3_A2_POLICY_ID",
    "X3_PRODUCTION_POLICY_ID",
    "X3_SUPPORTED_POLICY_IDS",
]
