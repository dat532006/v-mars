# AIC Search V2 — Working State

> Canonical handoff/checkpoint index.
> This document summarizes current state but does not override exact code,
> pinned Git SHAs, frozen fixture hashes, approved authority, or test evidence.

Last updated: `2026-08-24 23:23:21 +07:00`

## Authority hierarchy

1. Exact code at pinned Git SHA.
2. Independently verified evidence where available.
3. Human-approved pinned authority.
4. This Working State.
5. Older reports/plans.
6. Inference.

## Executive state

```text
SEARCH_V2_STATUS=IN_PROGRESS

LAST_COMPLETED_PHASE=PHASE_1B
LAST_SELF_VALIDATED_PHASE=PHASE_1B
LAST_INDEPENDENTLY_VERIFIED_PHASE=PHASE_1A

CURRENT_ACTIVE_PHASE=PHASE_1B_CHECKPOINT
NEXT_PLANNED_PHASE=PHASE_1C

PHASE_1B_STATUS=IMPLEMENTED_SELF_VALIDATED

PHASE_1B_IMPLEMENTATION_COMPLETE=true
PHASE_1B_SELF_VALIDATION_PASS=true
PHASE_1B_INDEPENDENTLY_VERIFIED=false

FINAL_INDEPENDENT_AUTHORITY_REVIEW_SKIPPED_BY_HUMAN=true
```

Phase 1B is implemented and self-validated only. No independent implementation review has occurred, so this document does not mark Phase 1B as `VERIFIED`.

## Pinned authority and implementation

```text
PHASE1A_BASE_SHA=90455e5facc88c12bfc78d303391a628c57270c8
PHASE1B_AUTHORITY_SHA=71d720601a2fda92433b31c7dafbe17feb2b426c
PHASE1B_AUTHORITY_FIXTURE_SHA256=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
PHASE1B_IMPLEMENTATION_SHA=4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f
PHASE1B_PROMOTED_FIXTURE_SHA256=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
```

The implementation commit has parent `71d720601a2fda92433b31c7dafbe17feb2b426c`. The authority fixture and promoted fixture have the same Git blob and the same approved SHA-256.

## Phase matrix

| Phase | Purpose | Implementation | Review | Human gate | State |
|---|---|---|---|---|---|
| 1A | Raw Query Plan Envelope | DONE | Independent PASS | GO | VERIFIED |
| 1B Authority | Lossless semantic authority | DONE | Final review skipped by human | HUMAN LOCK | LOCKED |
| 1B | Lossless Semantic Structurer | DONE | Self-validation PASS | Human accepted implementation path | IMPLEMENTED_SELF_VALIDATED |
| 1C | Capability Intents | NOT STARTED | — | — | NEXT |
| 2A | Execution Budget | NOT STARTED | — | — | BLOCKED_BY_SEQUENCE |
| 2B | Per-Clue Retrieval | NOT STARTED | — | — | BLOCKED_BY_SEQUENCE |
| 3 | Candidate/Evidence Bundle | NOT STARTED | — | — | BLOCKED_BY_SEQUENCE |
| 4 | Video Aggregation/Coarse Temporal | NOT STARTED | — | — | BLOCKED_BY_SEQUENCE |
| 5 | Within-Video/Rematch | NOT STARTED | — | — | BLOCKED_BY_SEQUENCE |

## Phase 1B implementation summary

- Preserves the exact validated Phase 1A `base_plan`, including complete-plan `raw-1` and the intake-lineage `source_sha256`.
- Implements the exact finite sentence grammar and deterministic left-to-right block structuring without NLP/model dependencies.
- Applies H001 before B001/B002/B003, including the first lexical unit, and never resumes after the hard stop.
- Runs W002/W004 whole-source warning pre-scan independently of later hard-stop control flow.
- Uses the closed warning registry, logical-set deduplication, frozen total order, and plan-only warning placement.
- Extracts only the frozen literal temporal/quantity constraints, resolves overlap deterministically, and assigns IDs after collision selection.
- Derives `complete`, `partial`, `raw_only`, and valid-failed `failed` states from the locked rules.
- Distinguishes malformed/tampered V1 input (typed `INVALID_BASE_PLAN`, no V2) from a valid failed V1 (canonical failed V2).
- Validates exact Unicode-code-point spans, exact UTF-8 excerpt hashes, non-overlapping serialized constraints, V2 schema, canonical serialization, and digest.
- Promotes the exact approved 35-record fixture bytes without modifying expectations.

## Test evidence — 2026-08-24 implementation session

```text
PHASE1A_TESTS=PASS — 37 passed in 0.27s
PHASE1B_TARGETED_TESTS=PASS — 60 passed in 0.20s
AUTHORITY_FIXTURE_TESTS=PASS — 35/35 records covered (11 current-year core, 18 synthetic, 6 historical reference)
CANONICAL_DETERMINISM_TESTS=PASS — 3 passed, 57 deselected in 0.12s
FULL_BACKEND_TESTS=PASS — 1491 passed, 7 skipped, 407 subtests passed, 1 warning in 113.83s
LINT=PASS — ruff check backend scripts pipelines tests
FORMAT_CHECK=PASS — ruff format --check backend scripts pipelines tests; 258 files already formatted
DIFF_CHECK=PASS — git diff --cached --check

PRODUCTION_DEFAULTS_CHANGED=false
RUNTIME_SEARCH_WIRING_CHANGED=false
FRONTEND_CHANGED=false
```

The one full-suite warning is the existing optional `faster-whisper is not installed` environment warning from `pipelines/run_asr.py`; the suite had zero failures.

## Known limitations

- Phase 1B does not perform retrieval.
- Phase 1B does not implement capability intents.
- C007/unlabelled TRAKE prologue remains intentionally unresolved/partial according to locked authority.
- R2_NEW/R3_NEW current-year authority is not available.
- OLD datasets remain historical reference only.
- Phase 1B independent implementation review has NOT occurred.
- Final independent authority review was explicitly skipped by human.

These are intentional contract boundaries and are not evidence of an implementation defect.

## Locked invariants

- Preserve exact `raw-1` for every valid complete V1 base.
- Keep `span_unit=unicode_codepoint_v1`.
- Keep `source_sha256` as intake byte-lineage identity; do not recompute it from decoded UTF-8.
- Do not normalize before source-span indexing.
- Keep the parser finite and conservative; do not add NLP/model inference.
- Apply H001 before B001/B002/B003 and never resume after H001.
- Keep warning canonicalization deterministic and plan-level only.
- Keep constraint collision selection and post-selection IDs deterministic.
- Keep OLD data distinct from current-year authority.
- Do not change production defaults without a separate promotion gate.
- Do not reset, clean, stash, rebase, or merge the dirty primary worktree.
- Do not add AI/model attribution to new commits.

# Next Agent Handoff

Immediate next task:

`SEARCH V2 PHASE 1C — CAPABILITY INTENTS AUTHORITY / IMPLEMENTATION GATE`

Do not implement Phase 1C from this checkpoint session. The next agent must read and verify, in order:

1. `docs/Plans/AIC_SearchV2_Working_State.md`.
2. The locked Phase 1B authority packet at authority SHA `71d720601a2fda92433b31c7dafbe17feb2b426c`.
3. The Phase 1B implementation at exact SHA `4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f`.
4. The reviewed Search V2 master plan/ticket.

Verify every pinned SHA before acting. Phase 1C must consume Phase 1B output. Do not redesign Phase 1B unless an actual incompatibility or regression is proven with executable evidence.

## Change log

### 2026-08-24 — Phase 1B implementation checkpoint

```text
Authority=71d720601a2fda92433b31c7dafbe17feb2b426c
Fixture authority=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
Implementation=4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f
State=IMPLEMENTED_SELF_VALIDATED
Independent implementation review=NOT RUN
Next=Phase 1C
```
