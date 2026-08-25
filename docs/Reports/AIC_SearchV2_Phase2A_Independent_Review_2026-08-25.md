# AIC Search V2 Phase 2A — Independent Implementation Review

## Verdict

`PASS` — the implementation at
`613cf9c140973985d03c9801a12a0fd3922f737e` faithfully implements the
human-locked Phase 2A authority at
`ae1af4def81c6d5170308312ec4c9eeefd5b8ab9`.

```text
PHASE_2A_INDEPENDENTLY_VERIFIED=true
PHASE_2A_AUTHORITY_LOCKED_BY_HUMAN=true
PHASE_2A_AUTHORITY_INDEPENDENTLY_VERIFIED=false
READY_FOR_PHASE_2B=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
```

The review found no BLOCKER, P0, or P1. One known checkout-EOL portability P2
remains. Phase 2B runtime is still blocked by the two measurement gates listed
below.

## Exact reviewed state

```text
REVIEW_WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase2a-review
REVIEW_BRANCH=codex/search-v2-phase2a-review
HEAD_AT_REVIEW_START=7b7269b0e430a3d78e5169672a7d22b16fe3b3d9
UPSTREAM=NONE

Authority content SHA=ae1af4def81c6d5170308312ec4c9eeefd5b8ab9
Authority lock SHA=0847e57c29594faf1b85184a41b334bedd77ab38
Pinned design-source SHA=0e4a006eac3b9228d25905525bebd1bdf9b3b5a3
Implementation SHA=613cf9c140973985d03c9801a12a0fd3922f737e
Pre-review Working State SHA=7b7269b0e430a3d78e5169672a7d22b16fe3b3d9

Locked review JSONL Git blob=c655c8bba771fe66d0b85ba201af9486353b15b6
Locked review JSONL SHA256=33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26
Promoted fixture Git blob=1c45018e26ec42fd587f86d308c7f11b8b12cbe6
Promoted fixture SHA256=1d055110711713af58e9c2d86c6dff6362979a77dca1f5ebb4c30dd974c3e3df
Locked profile digest=035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756
```

The three lineage links are direct-parent relationships:

```text
ae1af4def81c6d5170308312ec4c9eeefd5b8ab9
  -> 0847e57c29594faf1b85184a41b334bedd77ab38
  -> 613cf9c140973985d03c9801a12a0fd3922f737e
  -> 7b7269b0e430a3d78e5169672a7d22b16fe3b3d9
```

The final checkpoint diff contains only
`docs/Plans/AIC_SearchV2_Working_State.md`. The implementation diff contains
only the locked four-path allowlist:

1. `backend/aic/search_v2/execution_budget.py`
2. `backend/aic/search_v2/__init__.py`
3. `tests/test_aic_search_v2_execution_budget.py`
4. `tests/fixtures/aic_search_v2_phase2a_budget_v1.jsonl`

## Scope

- Profile and closed schema validation
- Execution-plan and nested contracts
- Required/optional deterministic allocation
- Call, row, unique-candidate, and evidence bounds
- Fixture promotion and oracle independence
- Current-year replay and synthetic contract audit
- q12, ASR, raw-only, source-failed, and detector-failed mappings
- Canonical serialization, digests, ordering, and repeat determinism
- Pure/offline boundary, runtime-wiring boundary, and Phase 2B boundary
- Phase 1A/1B/1C/2A and full-backend regression

No retrieval, OCR, ASR, model, corpus, or feature-matrix execution was run.
No Phase 2B code or runtime wiring was implemented.

## Frozen authority and profile reproduction

Git-object reads independently reproduced all frozen identities:

| Artifact | Git blob | SHA-256 | Bytes | LF | CRLF | Final LF | BOM |
|---|---|---|---:|---:|---:|---|---|
| Authority packet | `37219bffbe1a1aacff44db0033f6ddfd3bdb1659` | `09d6e4dadd9d5a4f5092063d6eb9fb7672f7bf15bfca108ee8f6207f81907676` | 34,504 | 680 | 0 | yes | no |
| Decision sheet | `3aa4872129cc8ce29a22da576cba0040528ff915` | `86149ac0b36e1f455f869f5596c4c8f2a072675a3c2fc705ec0e4b940a32fa22` | 13,487 | 120 | 0 | yes | no |
| Locked review JSONL | `c655c8bba771fe66d0b85ba201af9486353b15b6` | `33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26` | 68,491 | 56 | 0 | yes | no |

The profile has exactly 21 fields. Independent compact sorted-key UTF-8
serialization, excluding only `canonical_digest`, reproduced
`035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756`.
Adversarial validation rejected bool-as-int, zero/negative caps, float, NaN,
Infinity, channel/order/key violations, zero top-K/timeouts/deadline, a deadline
shorter than the per-channel timeout, digest tampering, and unknown fields.

## Execution-plan contract audit

The implementation has the exact closed top-level schema and exact nested
schemas for `ClueExecutionPlanV1`, `ExecutionWorkItemV1`, `DownstreamCapsV1`,
`UsageUpperBoundsV1`, and `RawBaselineInvariantV1`. The status registry is
exactly `complete`, `partial`, `raw_only`, `refused`; the stop-reason registry
contains the 12 locked codes in locked order; the warning registry contains
only `SOURCE_PLAN_PARTIAL_COVERAGE`.

Independent malformed-plan probes rejected unknown fields at every nesting
level, a fifth status, unknown warnings/reasons, clue/work reordering,
non-profile top-K, usage-total tampering, downstream-cap tampering, raw-baseline
tampering, and detached source/intent/profile bindings. Malformed input creates
no canonical plan and no plan digest.

The exact raw-baseline object remained:

```json
{"execution_count_in_phase2a":0,"future_runtime_invocation_count":1,"owner":"legacy_raw_baseline_runtime","per_clue_call_budget_included":false,"unchanged":true}
```

## Allocation, overflow, and property audit

All required visual clues retained exact `arm1,arm2,arm3` order and profile K;
no dynamic top-K or visual-arm subsetting was observed. Non-executable advisory
intents created no work items. OCR was optional clue-bound work; ASR remained a
zero-call `requested_unavailable` item.

Independent probes passed all five OCR-only overflow classes:

- Per-clue optional-channel cap
- Total retrieval-call cap
- Returned-row cap
- Unique-candidate cap
- Evidence-record cap

Each retained the required three-arm visual work, omitted only OCR, and returned
`partial` with `OCR_OPTIONAL_OMITTED` plus the applicable cap reason.

Independent probes passed all six required-visual overflow classes:

- Required-clue count
- Visual-arm count
- Total retrieval-call cap
- Returned-row cap
- Unique-candidate cap
- Evidence-record cap

Each returned `refused`, authorized zero structured calls, and preserved the
raw-baseline invariant. Additional probes covered exact-fit boundaries, two OCR
requests where only the first fits, required plus optional clues, optional-clue
OCR, OCR plus ASR on one clue, source-partial plus OCR omission, raw-text suffix
tampering, profile channel-order tampering, usage tampering, and raw-baseline
tampering.

Property evidence:

```text
GENERATED_PROFILE_PLANS=768
MONOTONIC_CAP_PAIRS=162
CALL_CAP_PROPERTY=PASS
ROW_CAP_PROPERTY=PASS
UNIQUE_CANDIDATE_CAP_PROPERTY=PASS
EVIDENCE_RECORD_CAP_PROPERTY=PASS
REQUIRED_CLUE_NON_DROP=PASS
VISUAL_ARM_ATOMICITY=PASS
MONOTONICITY_PROPERTIES=PASS
RAW_BASELINE_INVARIANCE=PASS
```

`max_evidence_bytes` was copied only as a downstream hard cap; Phase 2A made no
predicted/actual byte-use claim. The refinement caps `5`, `3`, and `9480` were
copied exactly and executed zero refinement work. Per-channel timeout was copied
to each authorized item; the planner started no timer and treated the total
deadline as profile metadata only.

## Fixture promotion and test-oracle audit

The promoted fixture was reconstructed outside tracked repo files without
calling the production planner to generate expected semantics. The independent
procedure constructed the fixed promotion manifest from the documented rule,
preserved locked rows 2–56 in exact order, and serialized compact sorted-key
UTF-8 JSONL with LF and final LF.

```text
PROMOTED_FIXTURE_RECORD_COUNT=56
PROMOTION_RECONSTRUCTED_INDEPENDENTLY=true
PROMOTION_SEMANTIC_MATCH=true
PROMOTION_BYTE_MATCH=true
PROMOTED_FIXTURE_SHA_MATCH=true
```

The tests consume expected current-year and synthetic semantics from the locked
authority rows. They do not dump the production planner into the fixture or use
the production allocator as the expected-output generator. Independent
reconstruction and semantic assertions close the remaining promotion-oracle
risk.

## Current-year result

```text
CURRENT_YEAR_QUERY_COUNT=25
CURRENT_YEAR_CLUE_COUNT=41
CURRENT_YEAR_REQUIRED_CLUE_COUNT=41
CURRENT_YEAR_OPTIONAL_CLUE_COUNT=0

CURRENT_YEAR_COMPLETE=24
CURRENT_YEAR_PARTIAL=1
CURRENT_YEAR_RAW_ONLY=0
CURRENT_YEAR_REFUSED=0
CURRENT_YEAR_PARTIAL_QUERY_IDS=query-p1-22-kis

MAX_CURRENT_YEAR_PLANNED_CALLS=9
P50_CURRENT_YEAR_PLANNED_CALLS=6
P95_CURRENT_YEAR_PLANNED_CALLS=9
MAX_CURRENT_YEAR_RETURNED_ROWS=1200
MAX_CURRENT_YEAR_EVIDENCE_RECORDS=1200
```

The percentile convention was nearest rank. Every aggregate was independently
recomputed from work items rather than accepted from plan totals or fixture
aggregates.

q12 exact evidence: Phase 1B emitted only `sem-001` at source span `[0,147)`;
Phase 2A returned `complete` with warning `SOURCE_PLAN_PARTIAL_COVERAGE`, three
visual calls, zero OCR calls, no fake clue, no plan-level OCR, and no detached
raw-suffix scan. All six current-year source-partial plans remained planner
`complete` because all emitted requested work fit.

q22 was the only planner `partial`: its ASR item was
`requested_unavailable`, with `call_count=0`, `top_k=null`, `timeout_ms=null`,
zero rows, zero evidence, and reason `ASR_EXECUTION_UNAVAILABLE`.

## Synthetic and determinism result

All `P2A-E001..E030` locked synthetic cases passed exact expected validation,
status, reason, and boundary behavior, including human-modified E003 and
E018–E021.

Independent canonical JSON reproduced exact profile and representative plan
bytes/digests for complete, OCR-partial, ASR-partial, raw-only, refused, q12,
three-clue, and multi-OCR shapes. Reversed mapping insertion order and reversed
fixture enumeration did not change semantic objects, bytes, or digests; unsafe
work-item reordering was rejected.

```text
REPEAT_DETERMINISM=PASS — 800 representative executions
HIGH_VOLUME_DETERMINISM=PASS — 10,000 planner calls, one digest
ITERATION_ORDER_INDEPENDENT=true
PLAN_CANONICALIZATION_EXACT=true
PLAN_DIGEST_EXACT=true
```

## Purity, scope, and regression

AST/import and source-token audits found only standard-library imports plus the
pure Phase 1B/1C contracts. A clean-process import loaded no API, service, OCR,
model, network, NumPy, or Torch modules. No retrieval dispatch, RRF, candidate
union, Evidence Bundle construction, timer, filesystem write, randomness, or
refinement exists in the Phase 2A module. No production route imports the
planner.

```text
PHASE2A_PURE_EXECUTION=true
PHASE2B_LOGIC_LEAKED=false
RUNTIME_SEARCH_WIRING_CHANGED=false
PRODUCTION_DEFAULTS_CHANGED=false
RANKING_CHANGED=false
FRONTEND_CHANGED=false
GITATTRIBUTES_CHANGED=false
```

Independent regression results:

```text
PHASE1A_TESTS=PASS — 37 passed in 0.36s
PHASE1B_TESTS=PASS — 60 passed in 0.20s
PHASE1C_TESTS=PASS — 86 passed in 0.65s
PHASE2A_TARGETED_TESTS=PASS — 110 passed in 11.02s
FULL_BACKEND_TESTS=PASS — 1687 passed, 7 skipped, 407 subtests passed, 1 warning in 136.94s
LINT=PASS — All checks passed
FORMAT_CHECK=PASS — 262 files already formatted
DIFF_CHECK=PASS
```

The single full-suite warning is the unchanged optional
`faster-whisper is not installed` warning from `pipelines/run_asr.py`.

## Findings

```text
BLOCKER=0
P0=0
P1=0
P2=1
```

### P2 — Checkout EOL hygiene for hashed JSONL

- Severity: P2
- File: `.gitattributes` (no matching narrow rule); affected locked and promoted Phase 2A JSONL paths
- Exact issue: `git check-attr text eol` reports both attributes unspecified. With Windows `core.autocrlf=true`, a default checkout can rewrite frozen LF JSONL bytes to CRLF.
- Why it matters: working-copy byte-hash tests can fail even though the frozen Git objects and planner semantics are correct.
- Required correction: in a separately authorized portability change, add narrow EOL policy for the hashed JSONL fixtures and revalidate frozen identities. Do not change authority history. This review intentionally did not modify `.gitattributes`.

Git-object provenance, the LF review checkout, independent reconstruction, and
all semantic tests pass; production planning does not read mutable fixture
bytes. Therefore this remains nonblocking P2.

## Phase 2B blockers

```text
PHASE0B_MEASUREMENT_AUTHORITY_PRESENT=false
P95_LATENCY_CEILING_MS=UNRESOLVED
PEAK_RSS_CEILING_MB=UNRESOLVED
PHASE2B_RUNTIME_GO_BLOCKED_BY_MEASUREMENT_AUTHORITY=true
PHASE2B_RUNTIME_GO_BLOCKED_BY_RESOURCE_CEILINGS=true
PHASE2B_RUNTIME_BLOCKER_COUNT=2

PHASE2B_RUNTIME_BLOCKER_1=NO_EXACT_PHASE0B_MEASUREMENT_AUTHORITY
PHASE2B_RUNTIME_BLOCKER_2=NO_HUMAN_APPROVED_P95_RSS_CEILINGS
```

## State transition

```text
PHASE_2A_STATUS=VERIFIED
PHASE_2A_IMPLEMENTATION_COMPLETE=true
PHASE_2A_SELF_VALIDATION_PASS=true
PHASE_2A_INDEPENDENTLY_VERIFIED=true
LAST_INDEPENDENTLY_VERIFIED_PHASE=PHASE_2A
LAST_COMPLETED_PHASE=PHASE_2A
CURRENT_ACTIVE_PHASE=PHASE_2B_GATE
NEXT_PLANNED_PHASE=PHASE_2B
NEXT_ACTION=RESOLVE_PHASE0B_AND_PHASE2B_RUNTIME_PROMOTION_GATES

READY_FOR_PHASE_2A_IMPLEMENTATION=false
READY_FOR_PHASE_2B=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
```

Phase 2A is independently verified. Phase 2B remains not started and blocked
until exact-current Phase 0B measurement authority and human-approved P95/RSS
promotion ceilings exist.
