# AIC Search V2 — Working State

> Canonical handoff/checkpoint index.
> This document summarizes current state but does not override exact code,
> pinned Git SHAs, frozen fixture hashes, approved authority, or test evidence.

Last updated: `2026-08-25 00:52:45 +07:00`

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
LAST_INDEPENDENTLY_VERIFIED_PHASE=PHASE_1B

CURRENT_ACTIVE_PHASE=PHASE_1C_AUTHORITY_FREEZE
NEXT_PLANNED_PHASE=PHASE_1C_IMPLEMENTATION
NEXT_ACTION=FREEZE_AND_HUMAN_LOCK_PHASE_1C_AUTHORITY

PHASE_1B_STATUS=VERIFIED

PHASE_1B_IMPLEMENTATION_COMPLETE=true
PHASE_1B_SELF_VALIDATION_PASS=true
PHASE_1B_INDEPENDENTLY_VERIFIED=true

READY_FOR_PHASE_1C=true

PHASE_1C_STATUS=HUMAN_REVIEWED_AUTHORITY_CANDIDATE
PHASE_1C_AUTHORITY_CANDIDATE_SHA=SELF — resolve as the Git commit containing this Working State
PHASE_1C_AUTHORITY_DRAFT_SHA=a988eff9b242e6e012629eba121b2c84a1cbb783
PHASE_1C_AUTHORITY_CANDIDATE_PARENT_SHA=a988eff9b242e6e012629eba121b2c84a1cbb783
PHASE_1C_HUMAN_REVIEWED_INTENT_JSONL_SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
PHASE_1C_HUMAN_REVIEW_COMPLETE=true
PHASE_1C_AUTHORITY_LOCKED=false
PHASE_1C_EXECUTABLE=false
PHASE_1C_IMPLEMENTATION_STARTED=false
READY_FOR_PHASE_1C_AUTHORITY_FREEZE=true
READY_FOR_PHASE_1C_IMPLEMENTATION=false

FINAL_INDEPENDENT_AUTHORITY_REVIEW_SKIPPED_BY_HUMAN=true
```

Phase 1B implementation has passed an exact-SHA independent implementation review and is now `VERIFIED`. This does not change the historical fact that final independent authority re-review after Round 4 was explicitly skipped by human.

## Pinned authority and implementation

```text
PHASE1A_BASE_SHA=90455e5facc88c12bfc78d303391a628c57270c8
PHASE1B_AUTHORITY_SHA=71d720601a2fda92433b31c7dafbe17feb2b426c
PHASE1B_AUTHORITY_FIXTURE_SHA256=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
PHASE1B_IMPLEMENTATION_SHA=4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f
PHASE1B_PROMOTED_FIXTURE_SHA256=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
PHASE1B_INDEPENDENT_REVIEW_REPORT=docs/Reports/AIC_SearchV2_Phase1B_Independent_Review_2026-08-24.md
```

The implementation commit has parent `71d720601a2fda92433b31c7dafbe17feb2b426c`. The authority fixture and promoted fixture have the same Git blob and the same approved SHA-256.

## Phase matrix

| Phase | Purpose | Implementation | Review | Human gate | State |
|---|---|---|---|---|---|
| 1A | Raw Query Plan Envelope | DONE | Independent PASS | GO | VERIFIED |
| 1B Authority | Lossless semantic authority | DONE | Final independent authority review skipped by human | HUMAN LOCK | HUMAN_LOCKED |
| 1B | Lossless Semantic Structurer | DONE | Independent implementation review PASS | GO | VERIFIED |
| 1C Authority | Capability-intent contract and candidate labels | HUMAN REVIEW COMPLETE | Human-reviewed; freeze/lock pending | READY_FOR_FREEZE | HUMAN_REVIEWED_AUTHORITY_CANDIDATE |
| 1C | Capability Intents | NOT STARTED | — | BLOCKED_BY_AUTHORITY | BLOCKED_BY_SEQUENCE |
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

## Test evidence — 2026-08-24 independent implementation review

This evidence is independent from the implementation self-validation above.

```text
INDEPENDENT_IMPLEMENTATION_REVIEW=PASS
REVIEW_START_SHA=ef3b87dfd395c53a3998cd93a7ce4fdbc3197a4c
REVIEWED_IMPLEMENTATION_SHA=4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f

PHASE1A_TESTS=PASS — 37 passed in 0.36s
PHASE1B_TARGETED_TESTS=PASS — 60 passed in 0.20s
AUTHORITY_FIXTURE_AUDIT=PASS — 35/35 records
SOURCE_SPAN_HASH_AUDIT=PASS — 40/40 clue spans and hashes; 22/22 constraint spans and hashes
ADVERSARIAL_PROBES=PASS — 49/49 contract cases
CANONICAL_DETERMINISM_TESTS=PASS — 400/400 repeat executions
FULL_BACKEND_TESTS=PASS — 1491 passed, 7 skipped, 407 subtests passed, 1 warning in 116.90s
LINT=PASS — ruff check backend scripts pipelines tests
FORMAT_CHECK=PASS — 258 files already formatted
DIFF_CHECK=PASS

BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=1

PHASE_1B_INDEPENDENTLY_VERIFIED=true
READY_FOR_PHASE_1C=true
FINAL_INDEPENDENT_AUTHORITY_REVIEW_SKIPPED_BY_HUMAN=true
```

The non-blocking P2 is fixture EOL portability: exact Git blobs and the LF review checkout match the locked SHA, but a Windows checkout with `core.autocrlf=true` can rewrite the two JSONL working files because `.gitattributes` has no narrow rule for them. No implementation, test or fixture byte was changed in this review.

## Phase 1C human-review evidence — 2026-08-25

```text
BASE_DRAFT_SHA=a988eff9b242e6e012629eba121b2c84a1cbb783
BASE_CHECKPOINT_SHA=0e481346a74da8f87756ffeae98b72e187fd9758
PHASE1B_VERIFIED_STATE_CONFIRMED=true
PHASE_1C_STATUS=HUMAN_REVIEWED_AUTHORITY_CANDIDATE
DETECTOR_VERSION=capability-intents-v1
INTENT_SCHEMA_VERSION=capability-intent-schema-v1

CURRENT_YEAR_RAW_QUERY_COUNT=25
CURRENT_YEAR_UNIQUE_QUERY_COUNT=24
CURRENT_YEAR_PHASE1B_VALID_PLAN_COUNT=25
CURRENT_YEAR_PHASE1B_COMPLETE_COUNT=19
CURRENT_YEAR_PHASE1B_PARTIAL_COUNT=6
CURRENT_YEAR_SEMANTIC_CLUE_COUNT=41
CURRENT_YEAR_HUMAN_REVIEWED_LABEL_ROW_COUNT=42
CURRENT_YEAR_UNRESOLVED_LABEL_COUNT=1
SYNTHETIC_FIXTURE_COUNT=18
HISTORICAL_REFERENCE_FIXTURE_COUNT=4

VISUAL_HUMAN_POSITIVE=41
MULTI_SHOT_HUMAN_POSITIVE=34
TEMPORAL_HUMAN_POSITIVE=32
OCR_HUMAN_POSITIVE=8
ASR_HUMAN_POSITIVE=1
COUNT_HUMAN_POSITIVE=13
RELATION_HUMAN_POSITIVE=22
COMPARISON_HUMAN_POSITIVE=2
NEGATION_HUMAN_POSITIVE=1
QA_HUMAN_POSITIVE=8
TRAKE_HUMAN_POSITIVE=3
SYMBOLIC_HUMAN_POSITIVE=0

PHASE_1C_HUMAN_REVIEWED_INTENT_JSONL_SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
PHASE_1C_HUMAN_REVIEWED_INTENT_JSONL_GIT_BLOB=3cdb9f9585ca328d94c7828eb77856252daa89f4
Q12_OCR_AUTHORITY=HUMAN_POSITIVE_UNRESOLVED_COVERAGE_OPTION_A
Q12_REMAINS_IN_FN_DENOMINATOR=true
CANDIDATE_IS_FROZEN_AUTHORITY=false
PHASE_1C_HUMAN_REVIEW_COMPLETE=true
PHASE_1C_AUTHORITY_LOCKED=false
PHASE_1C_EXECUTABLE=false
PHASE_1C_IMPLEMENTATION_STARTED=false
READY_FOR_PHASE_1C_AUTHORITY_FREEZE=true
READY_FOR_PHASE_1C_IMPLEMENTATION=false
```

The human-reviewed candidate covers every current-year Phase 1B semantic clue and separately retains q12's OCR-positive unresolved suffix. Human review approved 30 clue rows unchanged, modified/approved 11 rows, and kept q12 as one explicit unresolved FN. Labels are not frozen GT until the separate freeze/human-lock action. No intent may prune, suppress, replace, or otherwise disable the raw baseline.

## Known limitations

- Phase 1B does not perform retrieval.
- Phase 1B does not implement capability intents; Phase 1C currently has a human-reviewed authority candidate only.
- C007/unlabelled TRAKE prologue remains intentionally unresolved/partial according to locked authority.
- R2_NEW/R3_NEW current-year authority is not available.
- OLD datasets remain historical reference only.
- Phase 1B implementation has been independently verified at exact SHA `4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f`.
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
- Keep capability intents advisory-only; uncertain, low-confidence, missing, or failed intent output cannot disable raw-baseline retrieval.
- Do not treat the Phase 1C human-reviewed candidate hash as frozen authority before the separate final byte freeze and human lock.

# Next Agent Handoff

Immediate next action:

`FREEZE AND HUMAN-LOCK PHASE 1C AUTHORITY`

Human review is complete. The next action must pin the exact human-review commit, verify the JSONL Git-blob SHA-256/LF bytes in an EOL-robust way, run an independent authority check if requested, and obtain a separate human lock. Only after that lock may a new session authorize Phase 1C implementation. Do not jump directly to implementation or Phase 2A from this candidate state.

## Change log

### 2026-08-25 — Phase 1C human intent review complete

```text
Draft parent=a988eff9b242e6e012629eba121b2c84a1cbb783
State=HUMAN_REVIEWED_AUTHORITY_CANDIDATE
D001..D020=REVIEWED
Current-year rows=42 reviewed; 30 approved; 11 modified/approved; 1 unresolved
Q12=HUMAN_POSITIVE_UNRESOLVED_COVERAGE_OPTION_A
Human-reviewed JSONL SHA-256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
Human review complete=true
Authority locked=false
Executable=false
Implementation started=false
Next=Freeze exact bytes and obtain separate human lock
```

### 2026-08-25 — Phase 1C authority and intent-label freeze preparation

```text
Base checkpoint=0e481346a74da8f87756ffeae98b72e187fd9758
State=AUTHORITY_DRAFT
Candidate commit=SELF — the Git commit containing this Working State
Candidate JSONL SHA-256=b8f4784333a3de90e74fa658e2ce9bdf2c5bd401d61b7be344b522ee09bb55b8
Human approval=PENDING
Authority locked=false
Executable=false
Implementation started=false
Next=Human review Phase 1C authority / intent labels
```

### 2026-08-24 — Phase 1B Independent Implementation Review

```text
Reviewed implementation=4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f
Verdict=PASS
State transition=IMPLEMENTED_SELF_VALIDATED -> VERIFIED
Independent review report=docs/Reports/AIC_SearchV2_Phase1B_Independent_Review_2026-08-24.md
Next=Phase 1C gate
FINAL_INDEPENDENT_AUTHORITY_REVIEW_SKIPPED_BY_HUMAN=true
```

### 2026-08-24 — Phase 1B implementation checkpoint

```text
Authority=71d720601a2fda92433b31c7dafbe17feb2b426c
Fixture authority=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
Implementation=4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f
State=IMPLEMENTED_SELF_VALIDATED
Independent implementation review=NOT RUN
Next=Phase 1C
```
