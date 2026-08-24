# AIC Search V2 — Working State

> Canonical handoff/checkpoint index.
> This document summarizes current state but does not override exact code,
> pinned Git SHAs, frozen fixture hashes, approved authority, or test evidence.

Last updated: `2026-08-25 01:05:39 +07:00`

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

CURRENT_ACTIVE_PHASE=PHASE_1C_IMPLEMENTATION_GATE
NEXT_PLANNED_PHASE=PHASE_1C_IMPLEMENTATION
NEXT_ACTION=IMPLEMENT_PHASE_1C

PHASE_1B_STATUS=VERIFIED

PHASE_1B_IMPLEMENTATION_COMPLETE=true
PHASE_1B_SELF_VALIDATION_PASS=true
PHASE_1B_INDEPENDENTLY_VERIFIED=true

READY_FOR_PHASE_1C=true

PHASE_1C_STATUS=HUMAN_LOCKED
PHASE_1C_AUTHORITY_CANDIDATE_SHA=a88459671832744fb9ce4804aae0d44865a96919
PHASE_1C_AUTHORITY_DRAFT_SHA=a988eff9b242e6e012629eba121b2c84a1cbb783
PHASE_1C_AUTHORITY_CANDIDATE_PARENT_SHA=a988eff9b242e6e012629eba121b2c84a1cbb783
PHASE_1C_HUMAN_REVIEWED_INTENT_JSONL_SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
PHASE_1C_LOCKED_AUTHORITY_CONTENT_SHA=a88459671832744fb9ce4804aae0d44865a96919
PHASE_1C_LOCKED_INTENT_JSONL_GIT_BLOB=3cdb9f9585ca328d94c7828eb77856252daa89f4
PHASE_1C_LOCKED_INTENT_JSONL_SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
PHASE_1C_AUTHORITY_LOCK_RECORD=docs/Plans/AIC_SearchV2_Phase1C_Authority_Lock_2026-08-25.md
HUMAN_APPROVAL_COMPLETE=true
PHASE_1C_HUMAN_REVIEW_COMPLETE=true
PHASE_1C_AUTHORITY_LOCKED=true
PHASE_1C_AUTHORITY_LOCKED_BY_HUMAN=true
PHASE_1C_AUTHORITY_INDEPENDENTLY_VERIFIED=false
PHASE_1C_EXECUTABLE=true
PHASE_1C_IMPLEMENTATION_STARTED=false
READY_FOR_PHASE_1C_AUTHORITY_FREEZE=false
READY_FOR_PHASE_1C_IMPLEMENTATION=true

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
| 1C Authority | Capability-intent contract and candidate labels | HUMAN REVIEW COMPLETE | Human-reviewed; exact-byte lock recorded | HUMAN LOCK | HUMAN_LOCKED |
| 1C Implementation | Capability Intents | NOT STARTED | — | GO / NEXT | NOT STARTED / NEXT |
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
PHASE_1C_STATUS=HUMAN_LOCKED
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
PHASE_1C_LOCKED_AUTHORITY_CONTENT_SHA=a88459671832744fb9ce4804aae0d44865a96919
PHASE_1C_LOCKED_INTENT_JSONL_GIT_BLOB=3cdb9f9585ca328d94c7828eb77856252daa89f4
PHASE_1C_LOCKED_INTENT_JSONL_SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
PHASE_1C_AUTHORITY_LOCK_RECORD=docs/Plans/AIC_SearchV2_Phase1C_Authority_Lock_2026-08-25.md
Q12_OCR_AUTHORITY=HUMAN_POSITIVE_UNRESOLVED_COVERAGE_OPTION_A
Q12_REMAINS_IN_FN_DENOMINATOR=true
Q12_RUNTIME_CLUE_BINDING=NONE
Q12_FAKE_CLUE_CREATED=false
CANDIDATE_IS_FROZEN_AUTHORITY=true
HUMAN_APPROVAL_COMPLETE=true
PHASE_1C_HUMAN_REVIEW_COMPLETE=true
PHASE_1C_AUTHORITY_LOCKED=true
PHASE_1C_AUTHORITY_LOCKED_BY_HUMAN=true
PHASE_1C_AUTHORITY_INDEPENDENTLY_VERIFIED=false
PHASE_1C_EXECUTABLE=true
PHASE_1C_IMPLEMENTATION_STARTED=false
READY_FOR_PHASE_1C_AUTHORITY_FREEZE=false
READY_FOR_PHASE_1C_IMPLEMENTATION=true

P0_REMAINING=0
P1_REMAINING=0
P2_REMAINING=1
P2_DETAIL=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
```

The exact human-reviewed content at `a88459671832744fb9ce4804aae0d44865a96919` is frozen and human-locked by the separate authority manifest. It covers every current-year Phase 1B semantic clue and separately retains q12's OCR-positive unresolved suffix. Human review approved 30 clue rows unchanged, modified/approved 11 rows, and kept q12 as one explicit unresolved FN. No intent may prune, suppress, replace, or otherwise disable the raw baseline. Phase 1C implementation is authorized but has not started.

## Known limitations

- Phase 1B does not perform retrieval.
- Phase 1B does not implement capability intents; Phase 1C authority is human-locked and its implementation has not started.
- C007/unlabelled TRAKE prologue remains intentionally unresolved/partial according to locked authority.
- R2_NEW/R3_NEW current-year authority is not available.
- OLD datasets remain historical reference only.
- Phase 1B implementation has been independently verified at exact SHA `4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f`.
- Phase 1B final independent authority review was explicitly skipped by human. Phase 1C authority was human-locked without an independent authority review in this action.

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
- Treat only exact Phase 1C authority content SHA `a88459671832744fb9ce4804aae0d44865a96919` and intent Git blob `3cdb9f9585ca328d94c7828eb77856252daa89f4` as frozen authority; the docs-only lock-record commit does not replace either identity.

# Next Agent Handoff

Immediate next action in a new session:

`IMPLEMENT PHASE 1C PURE/OFFLINE`

Base the new session on the docs-only authority-lock commit containing this Working State. Read `docs/Plans/AIC_SearchV2_Phase1C_Authority_Lock_2026-08-25.md` first, resolve the exact frozen authority content at `a88459671832744fb9ce4804aae0d44865a96919`, and verify the locked intent JSONL through Git blob bytes. Stay within the four-path implementation allowlist; deterministically promote the human-review projection according to the locked authority, pin the promoted fixture hash, test the human-reviewed FN gate, self-validate, checkpoint Working State, and obtain an independent implementation review before Phase 2A. Do not implement Phase 2A or runtime wiring in the Phase 1C implementation session.

## Change log

### 2026-08-25 — Phase 1C exact-byte authority freeze and human lock

```text
Locked authority content=a88459671832744fb9ce4804aae0d44865a96919
Locked intent Git blob=3cdb9f9585ca328d94c7828eb77856252daa89f4
Locked intent SHA-256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
State=HUMAN_LOCKED
Human approval complete=true
Authority locked by human=true
Independent Phase 1C authority verification=false
Executable=true
Implementation started=false
Next=Implement Phase 1C pure/offline in a new session
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
```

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
