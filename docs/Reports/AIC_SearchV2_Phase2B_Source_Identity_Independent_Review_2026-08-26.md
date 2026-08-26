# AIC Search V2 Phase 2B — Source Identity Independent Review

Date: `2026-08-26`

## Verdict

```text
REVIEW_VERDICT=PASS
REVIEW_BASE_SHA=0af23f9d73fb5408c2eeaf3c83bcf4efb0ef81bf
REVIEWED_REMEDIATION_HEAD=d6b09286acaf65a69704309103917dfaa1ecdf7d
HEAD_AT_START_EXACT=true
LINEAGE_VALID=true
STATUS_AT_START=CLEAN

BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=1
OPEN_FINDINGS=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL

PHASE_2B_IMPLEMENTATION_STATUS=SOURCE_IDENTITY_REMEDIATION_INDEPENDENTLY_VERIFIED
PHASE_2B_RUNTIME_PROMOTION_STATUS=FAILED_PENDING_PROMOTION_RERUN
READY_FOR_PHASE_2B_RUNTIME_GO=false
LATENCY_PROMOTION_GATE=NOT_EVALUATED
RSS_PROMOTION_GATE=NOT_EVALUATED
```

The remediation passes independent source-identity review. This checkpoint does
not authorize runtime GO, Search V2 default enablement, Phase 3, or any
performance claim. The previously failed promotion must be rerun under its
separate gate.

## Scope and lineage

The review ran in the isolated worktree
`C:/Users/Admin/Code/AI Challenge-search-v2-source-identity-independent-review`
on branch `codex/search-v2-source-identity-independent-review`.

The exact linear tail was verified:

```text
c33868fc9934dfdf9ca8bbde3b4ca8f4a878f2e2
  -> d22113b9c6a6111c38a4a8d331a040a6275a1eae
  -> 26ac2b56d3b0956ced8f683eebd845a9480e14bc
  -> 77d73b08a05a5c141090866c25f4c4b7a097fd8a
  -> d6b09286acaf65a69704309103917dfaa1ecdf7d
  -> 0af23f9d73fb5408c2eeaf3c83bcf4efb0ef81bf
```

`0af23f9d` has `d6b09286` as its direct parent. The review did not push,
merge, rebase, amend, enable Search V2, implement Phase 3, run an official
75-sample benchmark, or modify production/test code or frozen authority.

## Accepted forensic checkpoint

The following reports/plans were read in full:

- `docs/Reports/AIC_Primary_V2_Fingerprint_Reconciliation_2026-08-26.md`
- `docs/Reports/AIC_SearchV2_Phase2B_Source_Identity_Remediation_2026-08-25.md`
- `docs/Plans/AIC_SearchV2_Working_State.md`

The accepted checkpoint is:

```text
FORENSIC_CLASSIFICATION=CASE_A
PRIMARY_CONTENT_DRIFT=false
PRIMARY_SAFETY_INCIDENT=false
HISTORICAL_FINGERPRINT_EQUALITY_GATE=FAILED
PROCEED_TO_SOURCE_IDENTITY_INDEPENDENT_REVIEW=true
```

The historical equality gate remains `FAILED`. This review did not reopen the
CASE_A classification and did not change the known-defective scanner.

## Exact remediation diff

The exact remediation range
`c33868fc9934dfdf9ca8bbde3b4ca8f4a878f2e2..d6b09286acaf65a69704309103917dfaa1ecdf7d`
contains these ten changed files:

```text
backend/aic/search_v2/english_authority.py
backend/aic/search_v2/runtime.py
backend/aic/service.py
backend/api/aic_models.py
backend/api/aic_routes.py
backend/api/aic_workspace_routes.py
backend/tests/test_aic_search_v2_source_identity.py
backend/tests/test_aic_service_api.py
docs/Plans/AIC_SearchV2_Working_State.md
docs/Reports/AIC_SearchV2_Phase2B_Source_Identity_Remediation_2026-08-25.md
```

Production changes are confined to exact semantic-source transport,
query/source validation, authority resolution, and sidecar plumbing. The one
runtime edit propagates `query_id` to exact English-authority resolution. Test
changes add coverage and adapt API fixtures to the mandatory source envelope;
no material assertion or gate was weakened. No unrelated production change was
found.

## Root cause and source contract

`scripts/aic_make_benchmark.py::normalize` applies NFC and
`re.sub(r"\s+", " ", ...).strip()`, and `read_package` invokes it. It therefore
collapses CRLF/newline structure in benchmark `query_vi`.

Independent comparison against the authoritative imported BTC text reproduced
exactly six mismatches:

```text
q6 q7 q8 q14 q16 q23
```

For each mismatch, the exact source and its flattened form are distinct while
both map to the same normalized benchmark string. The flattened value is thus
non-injective and cannot losslessly reconstruct the semantic source.

The remediation introduces a query-bound `AicSemanticSource` carrying exact
decoded UTF-8 text and SHA-256 over the exact UTF-8 bytes. The runtime request is
populated from immutable imported `RoundQuery.btc_source_text`; imported
filename and raw source-byte SHA-256 remain available in round provenance.
Legacy `query_vi` remains a separate display/retrieval input.

```text
ROOT_CAUSE_VERIFIED=true
SEMANTIC_SOURCE_SEPARATION_VALID=true
SOURCE_HASH_NORMALIZATION_WEAKENED=false
FUZZY_SOURCE_MATCHING=false
MANUAL_QUERY_SPECIAL_CASES=false
PHASE1B_SOURCE_IDENTITY_WEAKENED=false
FROZEN_AUTHORITY_MODIFIED=false
FULL_QUERY_ENGLISH_USED_AS_PER_CLUE_TRANSLATION=false
```

No normalized hash, fuzzy source match, six-query hardcoding, or current-year
authority alias was found.

## Identity behavior

Actual service-sidecar probes against real authority verified that a known
current-year `query_id` with the exact source resolves, while each of the
following fails with
`CANONICAL_SEMANTIC_SOURCE_IDENTITY_MISMATCH` before translator fallback or
native supplemental work:

- one-character source mutation;
- CRLF-to-LF mutation;
- trailing-space mutation;
- wrong `query_id`;
- q8-plan/q14-identity swap.

The q8 and q14 authoritative decoded texts remain byte-identical while their
query identities remain distinct.

An unseen synthetic imported query was exercised through
`parse_query_file -> AicSearchRequest -> service sidecar`. Its CRLF text and
exact UTF-8 hash survived the path; it structured and executed normally, did
not resolve or imitate a frozen current-year plan, and used one legitimate
pinned-translator fallback for its one unseen clue. It did not alias any
current-year authority.

```text
KNOWN_ID_WRONG_SOURCE_FAILS_CLOSED=PASS
CROSS_QUERY_IDENTITY_SWAP_REJECTED=PASS
UNSEEN_QUERY_PATH_REGRESSION=PASS
HISTORICAL_TO_CURRENT_AUTHORITY_ALIASING=false
```

## Lossless round trip and semantic replay

All 25 current-year imported decoded texts were independently passed through
the request/source envelope and matched the semantic source consumed by
Phase 1B exactly, including exact UTF-8 SHA-256 identity.

The real current-year replay used the production-order service path, real
frozen authorities, offline/no-network controls, and zero measured performance
passes. Self-report values were not accepted as replay evidence.

```text
SOURCE_TEXT_ROUNDTRIP=25/25 PASS
QUERY_IDENTITY_PRESERVED=true
Q8_Q14_DUPLICATE_TEXT_PRESERVED=true
Q8_Q14_QUERY_IDS_DISTINCT=true

CURRENT_YEAR_QUERY_COUNT=25
CURRENT_YEAR_RUNTIME_EMITTED_CLUE_COUNT=41
CURRENT_YEAR_QUERY_REPLAY_FAILURE_COUNT=0

PHASE1B_REAL_REPLAY=PASS
PHASE1B_MISMATCH_COUNT=0
PHASE1C_REAL_REPLAY=PASS
PHASE1C_MISMATCH_COUNT=0
PHASE2A_REAL_REPLAY=PASS
PHASE2A_FROZEN_PLAN_MISMATCH_COUNT=0

Q16_CLUE_COUNT=3
Q16_N_EVENTS=3
Q16_STATUS=complete
```

No historical q16=4 behavior or source-identity `raw_only` result was observed.

## English, visual, OCR, and ASR contracts

```text
CURRENT_YEAR_ENGLISH_BINDINGS=41/41 PASS
RUNTIME_FROZEN_EXACT_HITS=41
MODEL_APPROVED_BINDINGS=19
EXACT_OVERRIDE_BINDINGS=22
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
RUNTIME_FALLBACK_COUNT=0
NOT_EMITTED_FROZEN_CLUES=0
ENGLISH_FUZZY_BINDING=false
NETWORK_USED=false

VISUAL_INPUT_CONTRACT=PASS
ARM1_INPUT=AUTHORITATIVE_ENGLISH
ARM2_INPUT=AUTHORITATIVE_ENGLISH
ARM3_INPUT=EXACT_VI_CLUE
Q17_NATIVE_OCR_CALL_COUNT=1
Q17_ACTUAL_OCR_USAGE_CALL_COUNT=1
Q12_UNAUTHORIZED_OCR_CALL_COUNT=0
ASR_RUNTIME_IMPLEMENTED=false
ASR_RUNTIME_CALL_COUNT=0
```

The P1-002/P1-003 closures did not regress.

## Candidate, accounting, raw, and off-path contracts

```text
CANONICAL_CANDIDATE_INVARIANTS=PASS
ONE_TO_MANY_EVIDENCE_PRESERVED=true
EARLY_MODALITY_INTERSECTION_USED=false
FALSE_COMPLETE_COUNT=0
NATIVE_USAGE_ACCOUNTING_MISMATCH_COUNT=0
PHASE3_FUSION_IMPLEMENTED=false

RAW_BASELINE_INVOCATION_COUNT=1_PER_QUERY
OFF_PATH_REGRESSION=PASS
SEARCH_V2_OFF_PATH_EXECUTION=false
ON_OFF_PRODUCTION_ORDER_EQUIVALENT=true
ON_OFF_PRODUCTION_RESULT_IDENTITY_EQUIVALENT=true
PRODUCTION_ORDER_REPLACED_BY_SEARCHV2=false
```

The replay produced 10,978 canonical candidate groups and 13,080 evidence
records; 1,684 candidates retained multiple evidence rows (maximum six),
confirming one-to-many evidence preservation.

## Focused P1 non-regression and native capacity

```text
P1_001_STATUS=CLOSED
P1_002_STATUS=CLOSED
P1_003_STATUS=CLOSED
PHASE2B_NATIVE_MAX_IN_FLIGHT=4
MAX_WAITING_NATIVE_TASKS=0
```

The focused runtime and capacity coverage is included in the passing Phase 2B
matrix. No new P1 regression appeared.

## Independent tests and static gates

Tests ran from a fresh exact-LF clone at the review base, with cache/bytecode
directed outside the repository.

```text
TARGETED_SOURCE_IDENTITY_TESTS=6 passed
NEGATIVE_FAIL_CLOSED_TESTS=4 passed
UNSEEN_QUERY_REGRESSION_TESTS=2 passed
SEMANTIC_25_QUERY_REPLAY=PASS
PHASE2B_TARGETED_MATRIX=503 passed; 2 skipped
FULL_BACKEND_TESTS=1760 passed; 7 skipped; 407 subtests passed; 1 warning
RUFF_CHECK=PASS
RUFF_FORMAT_CHECK=PASS; 267 files already formatted
GIT_DIFF_CHECK=PASS
```

The sole backend warning reported unavailable optional `faster-whisper`; ASR
was not invoked. The official 75-sample OFF/ON benchmark was not run.

## Frozen Git-object authority audit

Exact Git-object bytes at `c33868fc` and `0af23f9d` were independently compared
for all required authorities:

| Authority | Git blob | Bytes | Exact-byte SHA-256 |
|---|---|---:|---|
| Phase 1B | `9f5ad66aba4af30fcbdee8604ba99d9a877fbd39` | 72930 | `bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11` |
| Phase 1C | `3cdb9f9585ca328d94c7828eb77856252daa89f4` | 102528 | `e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4` |
| Phase 2A | `c655c8bba771fe66d0b85ba201af9486353b15b6` | 68491 | `33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26` |
| Phase 0B | `b733127b8658f16cc9ab9b4014d5cb537ddab45c` | 27282 | `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0` |
| q16 amendment | `f2b3dd1d17e991dd7b971ad4535692b8c01def4f` | 1384 | `eb3b328e39bab4fa84a301e20dd4a99721044c06aafa4f9c0f221da65faa386a` |
| Per-Clue English lock | `73a4ce6ec2fe3bb10e98b6b6b94f23b598898d8e` | 8278 | `f7ab35be3758465d7eec2561d3c9f92f234f2cd7ebdc607dbf5db08038a8eefa` |
| Per-Clue English freeze | `e83671d25453f68c0b6f882fc15cf777a72bf731` | 4824 | `43db27da19e7b928fcdf266bc8beaba1c947288565c033c44761804a152ba963` |
| Human-reviewed fixture | `be13ae1f8005c32dfa70c49a6b73dbe346e1c8d2` | 289674 | `a97708c0545295a0677fb9fde30f709d995e28c48c1dfc551e4508d97fa0c3b2` |
| Human-reviewed manifest | `1772d2d504d6f038b83cec984e685f3ec76cc502` | 24843 | `b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908` |

```text
ALL_FROZEN_AUTHORITIES_UNCHANGED=true
KNOWN_EOL_P2_REMAINS=true
```

## Primary safety

The canonical scanner V2 was used read-only without modification. Because the
scanner has a known Git-stderr reliability defect, explicit Git porcelain-v2
enumerations were run immediately around both current scans and their stderr
was inspected. The scanner invocation stderr was also empty. Both scans were
stable, contained 9,216 records, had zero racy paths, and produced identical
semantic snapshots.

```text
PRIMARY_SCAN_STDERR_CLEAN_BEFORE=true
PRIMARY_SCAN_STDERR_CLEAN_AFTER=true
CURRENT_PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
CURRENT_PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
CURRENT_PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_CONTENT_WRITE_OCCURRED=false
HISTORICAL_PRIMARY_EQUALITY_GATE=FAILED
```

Two matching scans are used here only together with clean independent Git
enumeration stderr and exact semantic-snapshot equality; they do not repair or
retroactively pass the historical equality gate.

## Performance and handoff

```text
OFFICIAL_75_SAMPLE_OFF_BENCHMARK=NOT_RUN
OFFICIAL_75_SAMPLE_ON_BENCHMARK=NOT_RUN
LATENCY_PROMOTION_GATE=NOT_EVALUATED
RSS_PROMOTION_GATE=NOT_EVALUATED
P95_CEILING_MS=2812
RSS_CEILING_MIB=4891
SEARCH_V2_DEFAULT_ENABLED=false
PHASE3_AUTHORIZED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false

CURRENT_ACTIVE_PHASE=PHASE_2B_PROMOTION_RERUN_PREP
NEXT_ACTION=RERUN_PHASE_2B_SEMANTIC_REPLAY_AND_PERFORMANCE_PROMOTION_GATES
```

The next action is a new, separately gated promotion rerun. This independent
review does not itself authorize that action beyond recording readiness to
prepare it.
