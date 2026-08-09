"""AIC 2026 sơ tuyển — correctness spine + CPU baseline.

This package implements the official AIC 2026 preliminary-round contract:
Textual KIS, Q&A, and TRAKE query types, the R-Score / R@k / Final Score
metric, the corpus/keyframe-id mapping, retrieval, and the 100-slot
answer builder. It is self-contained and does not depend on backend/search
so the team can develop it in parallel with the legacy retrieval stack.

Ground truth for scoring is a frame *range* ``[s, e]`` per the official rules,
not a set of discrete frames.
"""
