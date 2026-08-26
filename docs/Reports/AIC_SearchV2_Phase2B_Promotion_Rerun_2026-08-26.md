# AIC Search V2 — Phase 2B Promotion Rerun — 2026-08-26

## 1. Promotion verdict

The full promotion rerun is **FAILED**. The semantic replay, native-resource,
correctness, frozen-authority, and primary-safety gates passed, but official ON
P95 latency and ON peak RSS both exceeded their Human-Locked Phase 0B ceilings.
No production/test remediation, threshold change, retry of official samples,
default enablement, Phase 3 work, push, or merge was performed.

```text
PHASE_2B_RUNTIME_PROMOTION_STATUS=FAILED
PHASE_2B_PROMOTION_GATES_PASSED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
CURRENT_ACTIVE_PHASE=PHASE_2B_PROMOTION_FINDINGS_REMEDIATION
NEXT_ACTION=REMEDIATE_PHASE_2B_PROMOTION_FINDINGS
```

## 2. Exact start and lineage

```text
PROMOTION_RERUN_BASE_SHA=9e5031d5965d64568a4d1ff63a0b43b449a64425
WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase2b-promotion-rerun
BRANCH=codex/search-v2-phase2b-promotion-rerun
HEAD_AT_START=9e5031d5965d64568a4d1ff63a0b43b449a64425
HEAD_AT_START_EXACT=true
STATUS_AT_START=CLEAN
LINEAGE_VALID=true
DIRECT_PARENT=0af23f9d73fb5408c2eeaf3c83bcf4efb0ef81bf
DIRECT_GRANDPARENT=d6b09286acaf65a69704309103917dfaa1ecdf7d
REPORT_PATH=docs/Reports/AIC_SearchV2_Phase2B_Promotion_Rerun_2026-08-26.md
COMMIT_PARENT_SHA=9e5031d5965d64568a4d1ff63a0b43b449a64425
```

The isolated checkout was recreated at the same exact SHA with
`core.autocrlf=false` after an initial regression preflight exposed the known
checkout-EOL P2 on three hashed JSONL fixtures. The environmental preflight
result (`3 failed, 500 passed, 2 skipped`) is retained in external evidence.
The authoritative exact-LF matrix subsequently passed. Official OFF/ON samples
were not retried.

## 3. Forensic CASE_A state

```text
FORENSIC_CLASSIFICATION=CASE_A
FORENSIC_RECONCILIATION=CASE_A_NO_CONTENT_DRIFT
HISTORICAL_PRIMARY_EQUALITY_GATE=FAILED
PRIMARY_CONTENT_DRIFT=false
PRIMARY_SAFETY_INCIDENT=false
```

The historical V2 mismatch remains a failed historical equality gate. The
independent forensic result established that the 7,752 additional visible
`runs/` paths pre-existed and that the discrepancy came from unreliable Git
untracked enumeration, not content drift. This rerun did not weaken or modify
the canonical scanner.

## 4. Phase 0B methodology reconstruction

The Human-Locked method was reconstructed before execution: exact production
route with decorators, `time.perf_counter_ns`, one complete 25-query warm-up,
three measured source-order passes (75 samples), nearest-rank percentiles, no
interpolation, exclusions, retries, or outlier removal, and same-PID RSS sampled
every 50 ms. The historical Phase 0B full-query control deliberately forced KIS
for all 25 queries; current authority correctly keeps q16 as TRAKE with
`n_events=3`.

```text
PHASE0B_METHOD_RECONSTRUCTED=true
PHASE0B_REFERENCE_P50_MS=1356.393
PHASE0B_REFERENCE_P95_MS=2556.1643
PHASE0B_REFERENCE_MAX_MS=3685.9931
PHASE0B_REFERENCE_PEAK_RSS_MIB=4445.543
P95_LATENCY_CEILING_MS=2812
PEAK_RSS_CEILING_MIB=4891
```

## 5. Environment comparability

The live environment matched the locked measurement identity: Windows 11
`10.0.26200`, Intel Core Ultra 5 125H (`14` physical / `18` logical cores),
33,945,935,872 total RAM bytes, Balanced power plan, Python `3.14.2`, and the
locked package/model snapshots. Hugging Face and Transformers were offline.

```text
PROMOTION_ENVIRONMENT_COMPARABLE=true
COMPARABILITY_MISMATCHES=NONE
CURRENT_INPUT_IDENTITY_MANIFEST_SHA256=d0f1c92db376d923bab0076952855491d7b0203412685c038686757f60406b38
CORPUS_FILE_COUNT=8
CORPUS_BYTES=1238094371
CORPUS_DIGEST=aae11fce071810966b45247171602a51a58cd60d374b591aa05734786670aa37
MEDIA_FILE_COUNT=873
MEDIA_BYTES=1952990
MEDIA_DIGEST=637f32c876c3d79702dc98581211348332623942411d878f4442a9ff5593fcb5
OPENCLIP_FILE_COUNT=12
OPENCLIP_BYTES=1820629592
OPENCLIP_DIGEST=7b48330d07115e8ad30f5506962042c36e25dff14ca6355dfcbfb683276a7ec9
SIGLIP_FILE_COUNT=9
SIGLIP_BYTES=4582800818
SIGLIP_DIGEST=591e37a1494dca7fa733b33f1addcb75f6fd2d87d5b249218de1562853f2d00b
VINAI_REVISION=ae7baa85da07dbe8e23ac26a9f5ef560c17e2138
```

## 6. Dataset and source identity

The replay consumed the 25 frozen records of `data/eval/benchmark_r1.jsonl` in
exact source order. There are 24 unique query texts because q8 and q14
deliberately share text while retaining distinct query IDs and plans.

```text
CURRENT_YEAR_QUERY_COUNT=25
CURRENT_YEAR_UNIQUE_QUERY_COUNT=24
CURRENT_YEAR_CLUE_COUNT=41
SOURCE_TEXT_ROUNDTRIP=25/25 PASS
QUERY_IDENTITY_PRESERVED=true
CURRENT_YEAR_QUERY_REPLAY_FAILURE_COUNT=0
```

## 7. Semantic OFF replay

The OFF replay ran in a fresh process (`PID 20868`) with zero measured passes.
It executed the exact legacy path once per query and emitted no Search V2
sidecar/native/fallback work.

```text
OFF_CONTROL_REPLAY=PASS
OFF_LEGACY_ROUTE_ONCE_PER_QUERY=true
OFF_SIDECAR_CALL_COUNT=0
OFF_NATIVE_CALL_COUNT=0
OFF_TRANSLATOR_FALLBACK_COUNT=0
```

## 8. Semantic ON replay

The ON semantic replay ran in a separate fresh process (`PID 6376`) with zero
measured passes. All 25 query envelopes and all 41 clues completed according to
their frozen authorities; 24 queries were `complete` and q22 was correctly
`partial` only for unavailable ASR execution.

```text
ON_SEMANTIC_REPLAY=PASS
STATUS_COUNTS=complete:24;partial:1;raw_only:0
TIMEOUT_COUNT=0
CAPACITY_REFUSAL_COUNT=0
PRODUCTION_ORDER_MISMATCH_COUNT=0
PRODUCTION_IDENTITY_MISMATCH_COUNT=0
```

## 9. Phase 1B / 1C / 2A real replay

```text
PHASE1B_REAL_REPLAY=PASS
PHASE1B_MISMATCH_COUNT=0
PHASE1C_REAL_REPLAY=PASS
PHASE1C_MISMATCH_COUNT=0
PHASE2A_REAL_REPLAY=PASS
PHASE2A_FROZEN_PLAN_MISMATCH_COUNT=0
CURRENT_YEAR_RUNTIME_EMITTED_CLUE_COUNT=41
PLAN_VALIDATION_FAILURE_COUNT=0
```

## 10. q16 authority

```text
Q16_CLUE_COUNT=3
Q16_N_EVENTS=3
Q16_STATUS=complete
Q16_VISUAL_CALL_COUNT=9
Q16_AUTHORITY_CHANGED=false
```

## 11. Per-Clue English 41/41

All current-year clue bindings resolved through exact frozen authority: 19
Human-Approved model candidates and 22 exact Human overrides. No full-query
reuse, manual repair, translator inference, fallback, or VinAI load occurred.

```text
CURRENT_YEAR_ENGLISH_BINDINGS=41/41
RUNTIME_FROZEN_EXACT_HITS=41/41
HUMAN_APPROVED_MODEL_CANDIDATE_HITS=19
EXACT_HUMAN_OVERRIDE_HITS=22
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
RUNTIME_FALLBACK_COUNT=0
VINAI_MODEL_LOAD_TRIGGERED=false
```

## 12. Visual, OCR, and ASR contracts

```text
VISUAL_INPUT_CONTRACT=PASS
VISUAL_ARM1_CALL_COUNT=41
VISUAL_ARM2_CALL_COUNT=41
VISUAL_ARM3_CALL_COUNT=41
NATIVE_VISUAL_CALL_COUNT=123
UNAUTHORIZED_VISUAL_CALL_COUNT=0
Q17_NATIVE_OCR_CALL_COUNT=1
Q17_ACTUAL_OCR_USAGE_CALL_COUNT=1
Q12_UNAUTHORIZED_OCR_CALL_COUNT=0
ASR_RUNTIME_CALL_COUNT=0
```

## 13. Candidate, evidence, and accounting

Canonical candidate and evidence lineage passed with one-to-many evidence
preserved.

| Observation | Min/query | Median/query | Max/query | Total |
|---|---:|---:|---:|---:|
| Supplemental candidates | 142 | 480 | 734 | 10978 |
| Unique videos | 31 | 142 | 286 | 3634 |
| Evidence records | 300 | 600 | 900 | 13080 |
| OCR records | 0 | 0 | 201 | 780 |
| Visual records | 300 | 600 | 900 | 12300 |

```text
CANONICAL_CANDIDATE_INVARIANTS=PASS
ONE_TO_MANY_EVIDENCE_PRESERVED=true
FALSE_COMPLETE_COUNT=0
NATIVE_USAGE_ACCOUNTING_MISMATCH_COUNT=0
RAW_BASELINE_INVOCATION_COUNT_REVIEW=PASS;1_PER_QUERY
ON_OFF_PRODUCTION_ORDER_EQUIVALENT=true
ON_OFF_PRODUCTION_RESULT_IDENTITY_EQUIVALENT=true
```

## 14. Semantic promotion gate

```text
SEMANTIC_REPLAY_PROMOTION_GATE=PASS
SEMANTIC_FAILURE_COUNT=0
TRANSLATOR_FALLBACK_COUNT=0
EARLY_MODALITY_INTERSECTION_USED=false
PHASE3_FUSION_IMPLEMENTED=false
```

Only after this gate passed were the official OFF and ON performance processes
run.

## 15. Official OFF measurement

The official OFF process (`PID 3204`) used exactly one 25-query warm-up and
three measured passes. All 75 samples succeeded and all three measured-pass
production identity/result hashes were identical.

```text
OFF_SAMPLE_COUNT=75
OFF_SUCCESSFUL_SAMPLE_COUNT=75
OFF_FAILED_SAMPLE_COUNT=0
OFF_P50_LATENCY_MS=1083.686
OFF_P95_LATENCY_MS=1637.6527
OFF_MAX_LATENCY_MS=1908.6801
OFF_PEAK_RSS_BYTES=4890447872
OFF_PEAK_RSS_MIB=4663.89453125
OFF_MEASURED_RSS_SAMPLE_COUNT=1423
```

## 16. Official ON measurement

The official ON process (`PID 31996`) independently used exactly one 25-query
warm-up and three measured source-order passes. All 75 samples succeeded; each
pass preserved identical production identity, production results, and sidecar
hashes. No timeout, fallback, order mismatch, or accounting mismatch occurred.

```text
ON_SAMPLE_COUNT=75
ON_SUCCESSFUL_SAMPLE_COUNT=75
ON_FAILED_SAMPLE_COUNT=0
ON_P50_LATENCY_MS=2630.5869
ON_P95_LATENCY_MS=4240.8833
ON_MAX_LATENCY_MS=5092.4306
ON_PEAK_RSS_BYTES=6048858112
ON_PEAK_RSS_MIB=5768.640625
ON_MEASURED_RSS_SAMPLE_COUNT=3514
```

## 17. P50, P95, and maximum latency

| Mode | Samples | P50 ms | P95 ms | Max ms |
|---|---:|---:|---:|---:|
| OFF | 75 | 1083.686 | 1637.6527 | 1908.6801 |
| ON | 75 | 2630.5869 | 4240.8833 | 5092.4306 |

```text
ON_MINUS_OFF_P50_MS=1546.9009
ON_MINUS_OFF_P95_MS=2603.2306
ON_DIV_OFF_P95=2.58961091
```

## 18. Peak RSS

| Mode | Peak bytes | Peak MiB |
|---|---:|---:|
| OFF | 4890447872 | 4663.89453125 |
| ON | 6048858112 | 5768.640625 |

The RSS sampler used `psutil.Process(pid).memory_info().rss` every 50 ms against
the same exact route-process PID.

## 19. Latency gate and margin

```text
P95_LATENCY_CEILING_MS=2812
ON_P95_LATENCY_MS=4240.8833
P95_MARGIN_TO_CEILING_MS=-1428.8833
LATENCY_PROMOTION_GATE=FAIL
```

The margin is the locked formula `2812 - ON_P95_LATENCY_MS`. No additional
tolerance or delta threshold was introduced.

## 20. RSS gate and margin

```text
PEAK_RSS_CEILING_MIB=4891
ON_PEAK_RSS_MIB=5768.640625
RSS_MARGIN_TO_CEILING_MIB=-877.640625
ON_MINUS_OFF_PEAK_RSS_MIB=1104.74609375
RSS_PROMOTION_GATE=FAIL
```

No extra tolerance was applied.

## 21. Native resource stability

Resource stress ran separately from official performance. The established
constructor/submit/cleanup, mixed-failure, success/exception, K+3, multi-wave,
refusal, and concurrent-isolation tests all passed.

```text
PHASE2B_NATIVE_MAX_IN_FLIGHT=4
MAX_WAITING_NATIVE_TASKS=0
MAX_OBSERVED_NATIVE_IN_FLIGHT=4
FINAL_NATIVE_IN_FLIGHT=0
UNBOUNDED_NATIVE_QUEUE_OBSERVED=false
CAPACITY_LEAK_OBSERVED=false
DOUBLE_RELEASE_OBSERVED=false
LATE_RESULT_COMMIT_COUNT=0
AUTO_RETRY_COUNT=0
K_PLUS_3_STRESS=PASS;3_REFUSED
MULTI_WAVE_STRESS=PASS;2_NEWLY_ADMITTED;THIRD_REFUSED
NATIVE_RESOURCE_STABILITY_GATE=PASS
```

## 22. Full regressions and static checks

```text
PHASE2B_TARGETED_MATRIX=PASS;503 passed;2 skipped;23.50s
FULL_BACKEND_TESTS=PASS
BACKEND_TEST_COUNT=1760 passed;7 skipped;407 subtests passed;1 warning;143.16s
BACKEND_WARNING=pipelines/run_asr.py: faster-whisper is not installed
LINT=PASS;All checks passed
FORMAT_CHECK=PASS;267 files already formatted
DIFF_CHECK=PASS
```

The first full-suite setup attempt omitted `PYTHONUTF8=1`; two OCR-label tests
therefore failed in the Windows `cp1252` decoder before logic execution. The
authoritative exact-LF/UTF-8 full suite above passed. These setup corrections did
not alter code or official performance samples.

## 23. Frozen authorities

Exact SHA-256 values were recomputed from `git cat-file blob` output bytes.

| Authority | Git blob | Bytes | Exact-byte SHA-256 | Result |
|---|---|---:|---|---|
| Phase 1B | `9f5ad66aba4af30fcbdee8604ba99d9a877fbd39` | 72930 | `bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11` | MATCH |
| Phase 1C | `3cdb9f9585ca328d94c7828eb77856252daa89f4` | 102528 | `e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4` | MATCH |
| Phase 2A | `c655c8bba771fe66d0b85ba201af9486353b15b6` | 68491 | `33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26` | MATCH |
| Phase 0B | `b733127b8658f16cc9ab9b4014d5cb537ddab45c` | 27282 | `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0` | MATCH |
| q16 amendment | `f2b3dd1d17e991dd7b971ad4535692b8c01def4f` | 1384 | `eb3b328e39bab4fa84a301e20dd4a99721044c06aafa4f9c0f221da65faa386a` | MATCH |
| Per-Clue English lock | `73a4ce6ec2fe3bb10e98b6b6b94f23b598898d8e` | 8278 | `f7ab35be3758465d7eec2561d3c9f92f234f2cd7ebdc607dbf5db08038a8eefa` | MATCH |
| Per-Clue English freeze | `e83671d25453f68c0b6f882fc15cf777a72bf731` | 4824 | `43db27da19e7b928fcdf266bc8beaba1c947288565c033c44761804a152ba963` | MATCH |
| Human-reviewed fixture | `be13ae1f8005c32dfa70c49a6b73dbe346e1c8d2` | 289674 | `a97708c0545295a0677fb9fde30f709d995e28c48c1dfc551e4508d97fa0c3b2` | MATCH |
| Human-reviewed manifest | `1772d2d504d6f038b83cec984e685f3ec76cc502` | 24843 | `b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908` | MATCH |

```text
ALL_FROZEN_AUTHORITIES_UNCHANGED=true
KNOWN_EOL_P2_REMAINS=true
```

## 24. Primary safety

The same canonical `PRIMARY_WORKTREE_FINGERPRINT_V2` scanner ran before and
after the session. Full JSON artifacts are byte-identical with SHA-256
`89d3ad980e79b6c4d966b0013ac6817e9cf590435a970eec9b70cd64fb6104c2`.
Explicit Git traversal stderr and scanner stderr were empty before and after.

```text
PRIMARY_SCAN_STDERR_CLEAN_BEFORE=true
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_RECORD_COUNT_BEFORE=9216
PRIMARY_RACY_COUNT_BEFORE=0
PRIMARY_SCAN_STDERR_CLEAN_AFTER=true
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_RECORD_COUNT_AFTER=9216
PRIMARY_RACY_COUNT_AFTER=0
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_SEMANTIC_SNAPSHOT_BEFORE_EQUALS_AFTER=true
PRIMARY_CONTENT_WRITE_OCCURRED=false
```

## 25. Findings

### P1 — ON P95 latency exceeds the Human-Locked ceiling

The measured ON P95 is `4240.8833 ms`, exceeding `2812 ms` by
`1428.8833 ms`. This independently fails the objective latency gate.

### P1 — ON peak RSS exceeds the Human-Locked ceiling

The measured ON peak is `5768.640625 MiB`, exceeding `4891 MiB` by
`877.640625 MiB`. This independently fails the objective RSS gate.

### P2 — checkout EOL hygiene

The existing bounded `CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL` finding remains.
It was handled by an exact-LF evaluation checkout and was not remediated here.

```text
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=2
P2_COUNT=1
OPEN_FINDINGS=P1_ON_P95_LATENCY_EXCEEDS_LOCKED_CEILING;P1_ON_PEAK_RSS_EXCEEDS_LOCKED_CEILING;P2_CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
```

## 26. Promotion verdict

```text
SEMANTIC_REPLAY_PROMOTION_GATE=PASS
LATENCY_PROMOTION_GATE=FAIL
RSS_PROMOTION_GATE=FAIL
NATIVE_RESOURCE_STABILITY_GATE=PASS
PHASE2B_TARGETED_MATRIX=PASS
FULL_BACKEND_TESTS=PASS
PHASE_2B_PROMOTION_GATES_PASSED=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=FAILED
```

## 27. Runtime-GO governance

There is no automatic GO rule, and an objective promotion failure requires
runtime GO to remain false. Search V2 remains default-off; Phase 3 remains
unauthorized and unimplemented.

```text
READY_FOR_PHASE_2B_RUNTIME_GO=false
RUNTIME_GO_STATE_AUTHORITY=NO_AUTOMATIC_GO_RULE;OBJECTIVE_PROMOTION_FAILURE_REQUIRES_FALSE
SEARCH_V2_DEFAULT_ENABLED=false
PHASE3_FUSION_IMPLEMENTED=false
```

## 28. Next action

Stop at the separately gated findings-remediation phase. Any remediation must
be independently authorized and must preserve the exact semantic source
contract, all frozen authorities, q16, Per-Clue English 41/41, K=4 with zero
waiting native tasks, corpus/index/model identities, locked ceilings, raw
baseline, production order/ranking, and primary safety.

```text
CURRENT_ACTIVE_PHASE=PHASE_2B_PROMOTION_FINDINGS_REMEDIATION
NEXT_ACTION=REMEDIATE_PHASE_2B_PROMOTION_FINDINGS
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
PUSHED=false
MERGED=false
```

SEARCH V2 PHASE 2B PROMOTION RERUN FAILED — RUNTIME GO BLOCKED
