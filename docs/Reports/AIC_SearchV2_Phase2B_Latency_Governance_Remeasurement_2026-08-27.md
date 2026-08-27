# AIC Search V2 — Phase 2B Latency Governance Remeasurement

Date: `2026-08-27`

Status: **FAILED CLOSED AT SEMANTIC REPLAY; PERFORMANCE NOT RUN**

This is a measurement-governance report, not a runtime-GO record. No production
code, test code, ceiling, default, model, corpus, retrieval policy, Phase 3 state,
or primary-worktree content was changed.

## 1. Lineage

```text
MEASUREMENT_HEAD=9b651aaac51d7ac09a19f55de5a8f88402a30ba5
BOUNDED_PERFORMANCE_IMPLEMENTATION=1d6810903d0fde4b21c7956742b01e3556289ad7
BOUNDED_PERFORMANCE_INDEPENDENT_REVIEW=22cc4309d1e120e95f160959fde6e35f5d5f0377
IMPLEMENTATION_IS_ANCESTOR=true
INDEPENDENT_REVIEW_IS_ANCESTOR=true
RUNTIME_DIFF_1D68109_TO_9B651AA_EMPTY=true
```

`git diff --name-status 1d68109..9b651aa -- backend scripts pipelines tests`
returned no paths. Commits after `1d68109` on this chain are docs-only for the
requested runtime surface.

## 2. Harness blocker resolution

The surviving original harness was verified before copying. A new external
canonical copy was made and only `EXPECTED_HEAD` was repinned. This establishes
a current harness identity; it does not recover the missing historical
`9e5031d` harness.

```text
HISTORICAL_RERUN_HARNESS_IDENTITY_RECOVERED=false
NEW_CANONICAL_REPINNED_HARNESS_ESTABLISHED=true
HARNESS_REPIN_REASON=MEASURE_CURRENT_INDEPENDENTLY_VERIFIED_A_PLUS_B_RUNTIME
```

## 3. Original harness identity

```text
PATH=C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_promotion_2937b91/promotion_measure.py
SHA256=ffb04d12dbecf53b32539a3f71cb291106966ff7f883310bbec35f8ca7d4905e
BYTES=45621
LINES=1086
IDENTITY_MATCH=true
```

The original was not edited, moved, or deleted.

## 4. Repinned harness identity

```text
PATH=C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_governance_remeasure_20260827T121723/canonical_promotion_measure.py
SHA256=32c250e54f4d72b7a143244127b9c4a9cf9a9e10c34581578eb5ea7ff7f55bf9
BYTES=45621
LINES=1086
HARNESS_PARENT_SHA256=ffb04d12dbecf53b32539a3f71cb291106966ff7f883310bbec35f8ca7d4905e
```

## 5. Exact one-line diff

```diff
-EXPECTED_HEAD = "2937b91e32ca538c1d24ef7c435c16c7b7db67d4"
+EXPECTED_HEAD = "9b651aaac51d7ac09a19f55de5a8f88402a30ba5"
```

```text
HARNESS_CHANGED_LINE_COUNT=1
HARNESS_CHANGED_SYMBOLS=EXPECTED_HEAD
HARNESS_ONLY_EXPECTED_HEAD_CHANGED=true
BYTE_FOR_BYTE_EXPECTED_SUBSTITUTION_ONLY=true
P95_CEILING_MS=2812.0
RSS_CEILING_MIB=4891.0
RSS_CEILING_BYTES=5128585216
EXPECTED_QUERY_BLOB_UNCHANGED=true
EXPECTED_ENGLISH_BLOB_UNCHANGED=true
EXPECTED_ARMS_UNCHANGED=true
```

Because the full byte stream equals the original after exactly one 40-byte
substitution, query ordering, warmup/measured pass counts, percentile code, RSS
sampling, route call, query-type policy, timeout behavior, and failure/retry
behavior are unchanged.

## 6. Protocol equivalence

Static protocol audit: `PASS`.

| Field | Audited value |
|---|---|
| route | `backend.api.aic_routes.aic_search` with production decorators |
| clock | `time.perf_counter_ns` |
| warmup | one complete deterministic 25-query source-order pass |
| measured | three passes / 75 query samples |
| percentile | nearest-rank, no interpolation |
| exclusions / retries | none / none |
| legacy route | once per query |
| RSS | same PID, `psutil.Process(pid).memory_info().rss`, 50 ms |
| query type | frozen current-year type; q16 TRAKE, `n_events=3` |
| timeout | no request timeout injected; Phase 2A ON deadlines authoritative |

```text
PROTOCOL_EQUIVALENCE_TO_RECORDED_PROMOTION_METHOD=PASS
```

This static PASS did not override the mandatory executable semantic gate. That
gate failed and therefore invalidated all later measurement stages.

## 7. Exact locked data verification

The recovered root was re-hashed against the exact locked Phase 0B input identity
manifest before warmup.

```text
FULL_LOCKED_RUNTIME_READY=true
LOCKED_RUNTIME_FILE_MATCH_COUNT=881/881
ARM1_CORPUS_EXACT=true
SO400M_CORPUS_EXACT=true
OBJECT_INDEX_EXACT=true
MEDIA_INFO_EXACT=true
MODEL_IDENTITY_MATCH_COUNT=21/21
MODEL_IDENTITIES_EXACT=true
CURRENT_YEAR_QUERY_AUTHORITY_EXACT=true
NEAR_MATCH_SUBSTITUTION_USED=false
```

The disallowed `data/aic_corpus_siglip2_so400m` path was not used. The isolated
measurement worktree used junctions to the recovered exact roots; primary data was
not repopulated.

## 8. Environment manifest

Pre-warmup environment artifact:
`environment_and_locked_input_audit_before.json`, SHA-256
`731f63cc090c971ffe5ca6515d284b2afab8bf46575d1a465fc083685df1c347`.

Observed environment:

```text
CPU=Intel64 Family 6 Model 170 Stepping 4
PHYSICAL_CORES=14
LOGICAL_CORES=18
RAM_TOTAL_BYTES=33945935872
RAM_AVAILABLE_BYTES=13247094784
POWER_PLAN=Balanced
AC_POWER=true
BATTERY_PERCENT=100
PROCESS_COUNT=349
PYTHON=3.14.2
TORCH=2.12.0
TRANSFORMERS=5.14.1
NUMPY=2.4.5
OPENCLIP=3.3.0
PSUTIL=7.2.2
HF_HOME=D:/hf-cache
HF_HUB_OFFLINE=1
TRANSFORMERS_OFFLINE=1
OMP_NUM_THREADS=<UNSET>
MKL_NUM_THREADS=<UNSET>
PYTHONHASHSEED=<UNSET>
CUDA_VISIBLE_DEVICES=<UNSET>
```

No machine setting was changed to reproduce historical Phase 0B.

## 9. Semantic replay

OFF semantic replay passed. ON semantic replay failed before any performance run.

```text
OFF_SEMANTIC_REPLAY=PASS
ON_SEMANTIC_REPLAY=FAIL
QUERY_COUNT=25
SEMANTIC_FAILURE_COUNT=3
PHASE1B_MISMATCH_COUNT=6
PHASE1C_MISMATCH_COUNT=6
PHASE2A_MISMATCH_COUNT=6
ACCOUNTING_MISMATCH_COUNT=19
Q17_OCR_NATIVE_CALL_COUNT=0
Q12_UNAUTHORIZED_OCR_CALL_COUNT=0
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
FALSE_COMPLETE_COUNT=0
PRODUCTION_ORDER_MISMATCH_COUNT=0
PRODUCTION_IDENTITY_MISMATCH_COUNT=0
Q16_STATUS=authority_failure
Q16_CLUE_COUNT=0
Q16_N_EVENTS=3
```

Exact failures:

```text
accounting_mismatch=19
q17_ocr_calls=0
frozen_pipeline_authority_mismatch={"p1b":6,"p1c":6,"p2a":6}
```

ON status distribution was `authority_failure=6`, `raw_only=19`. Six queries
stopped with `CANONICAL_SEMANTIC_SOURCE_IDENTITY_MISMATCH`; the other nineteen
stopped with `CHANNEL_FAILURE` and `REQUIRED_VISUAL_RUNTIME_FAILURE`. This
report does not diagnose or remediate those failures.

Primary semantic artifacts:

| Artifact | SHA-256 |
|---|---|
| OFF summary | `634c570379f0fdaeca9c843ac3c9975b5ec0b1f68480b54e82141d8dd3eaf2f5` |
| OFF warmup replay | `22f9fc404f6b186883e728cce6d1929e61eba6505849e53198124d464dda5182` |
| ON semantic gate | `64db178e28a31e1ba8843a5073967e0422f3d1ad698d9c17f93d2c1f1421408e` |
| ON warmup replay | `20844867f11366f32dcbebcc624cf92bac7c553f99b0acc2bb138305526f1db8` |

## 10. OFF measurement

```text
CURRENT_AB_OFF_SAMPLE_COUNT=0
CURRENT_AB_OFF_FAILURE_COUNT=NOT_EVALUATED
CURRENT_AB_OFF_P50_MS=NOT_RUN
CURRENT_AB_OFF_P95_MS=NOT_RUN
CURRENT_AB_OFF_MEAN_MS=NOT_RUN
CURRENT_AB_OFF_MAX_MS=NOT_RUN
CURRENT_AB_OFF_PEAK_RSS_MIB=NOT_RUN
```

The successful OFF semantic warmup is not re-labelled as performance evidence.

## 11. ON measurement

```text
CURRENT_AB_ON_SAMPLE_COUNT=0
CURRENT_AB_ON_FAILURE_COUNT=NOT_EVALUATED
CURRENT_AB_ON_P50_MS=NOT_RUN
CURRENT_AB_ON_P95_MS=NOT_RUN
CURRENT_AB_ON_MEAN_MS=NOT_RUN
CURRENT_AB_ON_MAX_MS=NOT_RUN
CURRENT_AB_ON_PEAK_RSS_MIB=NOT_RUN
ON_MINUS_OFF_P50_MS=NOT_EVALUATED
ON_MINUS_OFF_P95_MS=NOT_EVALUATED
ON_MINUS_OFF_MEAN_MS=NOT_EVALUATED
ON_TO_OFF_P95_RATIO=NOT_EVALUATED
```

No cross-environment comparison was used as a gate.

## 12. RSS

```text
RSS_CEILING_MIB=4891
RSS_CEILING_BYTES=5128585216
RSS_MARGIN_TO_4891_MIB=NOT_EVALUATED
RSS_GATE=NOT_EVALUATED
```

Semantic-process RSS is diagnostic only and is not promotion evidence.

## 13. Practical 25/30-query runtime

Not derived because there are no fresh valid 75-sample ON/OFF timing sets.

```text
SEARCH_RUNTIME_ONLY=true
ESTIMATED_25_QUERY_TOTAL_MEAN_SECONDS=NOT_EVALUATED
ESTIMATED_30_QUERY_TOTAL_MEAN_SECONDS=NOT_EVALUATED
ESTIMATED_30_QUERY_P50_REFERENCE_SECONDS=NOT_EVALUATED
ESTIMATED_30_QUERY_TAIL_SECONDS=NOT_EVALUATED
```

## 14. Existing 2812 ms provenance

```text
OLD_LATENCY_CEILING_MS=2812
PHASE0B_REFERENCE_OFF_P95_MS=2556.1643
CEILING_WAS_ABSOLUTE_OPERATOR_SLA=false
CEILING_WAS_RELATIVE_REGRESSION_ALLOWANCE=true
CEILING_REFERENCE_ENVIRONMENT_SCOPED=true
P95_CEILING_UNCHANGED=true
```

The existing lock remains visible and unchanged.

## 15. Human Decision Sheet options

The prerequisites were not met, so no Human Decision Sheet was created and no
option B–E value was derived.

```text
HUMAN_CEILING_DECISION_READY=false
RECOMMENDED_HUMAN_DECISION=NONE_AGENT_MUST_NOT_CHOOSE
```

## 16. Precompute deferral

```text
PRECOMPUTE_IMPLEMENTATION_STATUS=DEFERRED_PERFORMANCE_OPTIMIZATION
DO_NOT_IMPLEMENT_T1_T9=true
```

No precompute artifact, import path, cross-request vector, cache, or runtime vector
path was added.

## 17. Technical debt proposal

Open a separately authorized diagnostic/remediation phase to explain all three
semantic failures against the hash-locked harness and exact recovered inputs. The
scope must preserve the current source-identity contract, q16 `n_events=3`,
q17 OCR authority, runtime accounting, K/top-K/arms/models/corpora, ceilings, and
default-off behavior. No diagnosis in this report authorizes a harness or runtime
change.

## 18. Primary safety

```text
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_RECORD_COUNT_BEFORE=9216
PRIMARY_RECORD_COUNT_AFTER=9216
PRIMARY_RACY_COUNT_BEFORE=0
PRIMARY_RACY_COUNT_AFTER=0
PRIMARY_GIT_STDERR_BEFORE_BYTES=0
PRIMARY_GIT_STDERR_AFTER_BYTES=0
```

The primary worktree remained read-only. No cleanup or deletion occurred.

## 19. Open findings

1. **P1:** current ON semantic replay fails six exact-source authority identities.
2. **P1:** nineteen ON rows fail runtime accounting.
3. **P1:** q17 executes zero authorized OCR-B calls.
4. Historical canonical `9e5031d` harness identity remains unrecoverable.
5. Performance/RSS/environment-hygiene closure remains unevaluated because the
   semantic gate stopped the run.

No historical discrepancy was erased. The future same-environment rule remains
sound, but `CEILING_REFERENCE_ENVIRONMENT_NOT_REPRODUCED_BY_PROMOTION_HARNESS`
cannot be proposed closed from this failed run.

## 20. Exact next action

```text
PERFORMANCE_EVIDENCE_MANIFEST=NOT_CREATED_SEMANTIC_GATE_FAILED
HUMAN_DECISION_SHEET=NOT_CREATED_SEMANTIC_GATE_FAILED
READY_FOR_PHASE_2B_RUNTIME_GO=false
NEXT_ACTION=HUMAN_AUTHORIZE_SEPARATE_TECHNICAL_DIAGNOSIS_AND_REMEDIATION_OF_SEMANTIC_REPLAY_FAILURES
```

Stop here. Do not run the 75-sample OFF/ON measurement until a separately
authorized change is independently reviewed and the exact semantic replay passes.
