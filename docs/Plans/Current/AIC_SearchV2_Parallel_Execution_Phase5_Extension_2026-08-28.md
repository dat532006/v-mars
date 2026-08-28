# AIC Search V2 — Parallel Execution Phase 5 Extension

**Date:** 2026-08-28

**Type:** additive Git-execution governance amendment. This document extends
the existing isolated 32 GB lane on the same branch; it does not change the
architecture, task DAG, interface lock, or any promotion gate.

```text
HUMAN_DECISION=EXTEND_32GB_ISOLATED_LANE_THROUGH_PHASE5
AUTHORIZED_BRANCH=parallel/t4-32gb
AUTHORIZED_WORKTREE=C:/Users/Admin/Code/AI Challenge-t4-parallel-32gb
AUTHORIZED_TASKS=T5.1,T5.2,T5.3,T5.4,T5.5,T5.6,T5.7,T5.8,T5.9
PHASE5_START_SHA=0e55b2d6f84931fcf877bcbd9b9fb0f956f053a5
PHASE2_PLUS_OWNER=24GB
INTEGRATION_ALLOWED_BEFORE_H2=false
NEW_BRANCH_ALLOWED=false
NEW_WORKTREE_ALLOWED=false
SAME_BRANCH_PARALLEL_WRITERS_ALLOWED=false
CROSS_BRANCH_PARALLEL_EXECUTION_ALLOWED=true
```

## Authorized continuation

The 32 GB lane may continue from the promoted Phase 4 state on
`parallel/t4-32gb` through the full technical implementation of T5.1–T5.9.
It may write only Phase 5-owned files authorized by the Phase 5 brief. The
existing Phase 4 configuration remains:

```text
PHASE4_STATUS=GO
PHASE4_SELECTED_BEAM_WIDTH=2
PHASE4_SELECTED_MAX_FRAMES_PER_STEP=2
PHASE4_SELECTED_ORDER_WEIGHT=neutral
```

## Ownership and hard stops

The 24 GB lane retains exclusive ownership of `phase2-plus`, the H1 verifier
and T7.0 work, shared handoff/status documents, package export surface, and the
Draft PR #66 body. The 32 GB lane must not write `phase2-plus` or `develop`,
create another branch or worktree, integrate before H2, regenerate canonical
X6 during H1, or begin X1, T7.1+, or Phase 8.

Phase 5 technical completion does not authorize parameter promotion. After
T5.1–T5.8, real T5.7 calibration, the T5.9 technical report, and the full green
gate, the lane must stop for an explicit human Phase 5 promotion decision.

## Unchanged authorities

This extension does not modify or relax:

- Phase 2B.5 Interface Lock V1;
- the locked Phase 2A execution budget, including
  `max_rows_scored=9480`;
- the Accuracy-First Runtime Policy;
- the promoted Phase 3 configuration (`max_videos=50`,
  `normalized_soft_coverage`);
- the promoted Phase 4 configuration (`2 / 2 / neutral`);
- raw-authoritative fallback, frame identity, provenance, bounded execution,
  testing, commit, push, or human-promotion gates.

