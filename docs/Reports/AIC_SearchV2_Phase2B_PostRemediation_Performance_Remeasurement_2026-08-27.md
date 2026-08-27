# AIC Search V2 — Phase 2B Post-Remediation Performance Remeasurement

Date: `2026-08-27`

Scope: official same-environment OFF/ON performance execution and evidence collection only.
This report is **not** an independent review, does not change either frozen ceiling, and does
not authorize Runtime GO or Phase 3.

## 1. Authorization

The full authorization checkpoint is
`adfa34a7d73790058b4ffb87964e771fa0cca601`. Git proves it descends from semantic replay
docs checkpoint `368e2e2c03f9e317ab2bd2f10f7b63f4f2c55726`; that delta adds only
`docs/Reports/AIC_SearchV2_Phase2B_PostRemediation_Semantic_PASS_Independent_Review_2026-08-27.md`.
The review was read in full.

```text
REVIEW_VERDICT=APPROVE
SEMANTIC_PASS_INDEPENDENTLY_VERIFIED=true
PERFORMANCE_MEASUREMENT_AUTHORIZED=true
HUMAN_LATENCY_POLICY_DECISION_READY=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE3_IMPLEMENTATION_AUTHORIZED=false
PERFORMANCE_AUTHORIZATION_VALID=true
```

## 2. Lineage

The measured runtime is a new detached worktree at exactly
`9b651aaac51d7ac09a19f55de5a8f88402a30ba5`. Its tracked status was clean. Query authority
blob `38c3f34a…` and English authority blob `84f7ebc6…` matched their locked SHA-256 values.
`git diff 9b651aa adfa34a -- . ':(exclude)docs/**'` was empty.

```text
MEASUREMENT_HEAD=9b651aaac51d7ac09a19f55de5a8f88402a30ba5
RUNTIME_IDENTITY_CONFIRMED=true
```

## 3. Harness identity

Canonical harness:
`C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_governance_remeasure_20260827T121723/canonical_promotion_measure.py`.

```text
SHA256=e4250ef9ac6fbeece7be1bf7cd2a186405c89bf8f9f923f934ae83b5489f7207
BYTES=47467
LINES=1127
HARNESS_IDENTITY_MATCH=true
HARNESS_UNCHANGED_DURING_MEASUREMENT=true
```

The post-ON re-hash remained byte-identical. No copy-with-edit, repin, or debug patch was
used.

## 4. Exact locked inputs

Phase 0B manifest:
`C:/Users/Admin/Code/AI Challenge-search-v2-phase0b-measurement/runs/search_v2_phase0b/20260825T1007_ec4bdb9/input_identity_manifest.json`.

```text
LOCKED_MANIFEST_SHA256=f603024b033aca77b905a55116b39b525c537b63d7500b5aa8cb01dc89481f46
LOCKED_RUNTIME_FILE_MATCH_COUNT_BEFORE_OFF=881/881
LOCKED_RUNTIME_FILE_MATCH_COUNT_BEFORE_ON=881/881
MODEL_IDENTITY_MATCH_COUNT_BEFORE_OFF=21/21
MODEL_IDENTITY_MATCH_COUNT_BEFORE_ON=21/21
ARM1_CORPUS_EXACT=true
SO400M_CORPUS_EXACT=true
OBJECT_INDEX_EXACT=true
MEDIA_INFO_EXACT=true
CURRENT_YEAR_QUERY_AUTHORITY_EXACT=true
NEAR_MATCH_SUBSTITUTION_USED=false
```

Three ignored junctions in the measurement worktree resolved to the recovered arm1,
so400m-reshot, and media-info targets. Both immediately-before-mode audits hashed all
required files exact. `data/aic_corpus_siglip2_so400m` was not used.

## 5. Methodology

The harness preserved: arms `arm1, arm2, arm3`; `time.perf_counter_ns`; one exact 25-query
warmup and three measured passes per mode; 75 samples; nearest-rank percentiles without
interpolation; P95 rank 72; same-process RSS via
`psutil.Process(pid).memory_info().rss` at 50 ms; frozen order 1–25; one legacy invocation
per query; no retry, exclusion, request timeout injection, or outlier removal; current-year
query types; q16 TRAKE with three events; and locked Phase 2A deadlines when ON.

```text
METHODOLOGY_IDENTITY_PASS=true
```

The first launch at external root suffix `20260827T175632` was rejected by the unchanged
harness before route import or any query because the mode directory had been pre-created.
That root was preserved untouched and never reused. The official pair below uses a second
fresh root suffix `20260827T175825`; this was not a query retry.

## 6. Environment before OFF

```text
CPU=Intel(R) Core(TM) Ultra 5 125H
CORES_PHYSICAL=14
CORES_LOGICAL=18
RAM_TOTAL_BYTES=33945935872
RAM_AVAILABLE_BYTES=12785971200
OS=Microsoft Windows 11 Home 10.0.26200 build 26200 64-bit
PYTHON=3.14.2
TORCH=2.12.0
TRANSFORMERS=5.14.1
NUMPY=2.4.5
OPEN_CLIP_TORCH=3.3.0
PSUTIL=7.2.2
HF_HOME=D:/hf-cache
HF_HUB_OFFLINE=<UNSET>
TRANSFORMERS_OFFLINE=<UNSET>
OMP_NUM_THREADS=<UNSET>
MKL_NUM_THREADS=<UNSET>
PYTHONHASHSEED=<UNSET>
CUDA_VISIBLE_DEVICES=<UNSET>
POWER_PLAN=Balanced; 381b4222-f694-41f0-9685-ff5bb260df2e
AC_POWER=true
BATTERY_PERCENT=100
PROCESS_COUNT=362
CPU_FREQUENCY_MHZ_OBSERVED=1200.0
```

Environment artifact SHA-256:
`bf2df947892a469b98c0365b2f21065af6087cdf31c9d6de73609d95920fbde9`.

## 7. OFF execution

OFF started `2026-08-27T17:59:07.6864567+07:00` and ended
`2026-08-27T18:04:34.1050410+07:00`, exit code 0. The exact warmup gate passed, followed by
three 25-query measured passes. All 75 measured rows are fresh and valid.

## 8. OFF timing recomputation

Recomputed directly from `off/measured_timings.jsonl`; no metric was copied as evidence of
itself.

| Metric | Recomputed |
|---|---:|
| samples | 75 |
| mean ms | 2437.1120346666667 |
| median ms | 2148.4309 |
| nearest-rank P50 ms | 2148.4309 |
| nearest-rank P95 ms | 5621.9167 |
| max ms | 9013.2861 |
| min ms | 718.8706 |

Summary P50/P95/max/min/median/sample count all agree exactly within serialized precision.

```text
OFF_TIMING_SUMMARY_RECOMPUTE_MATCH=true
```

## 9. OFF RSS

Only RSS rows whose phase begins `measured_pass_` were used.

```text
OFF_PEAK_MEASURED_WARM_RSS_BYTES=4892635136
OFF_PEAK_MEASURED_WARM_RSS_MIB=4665.98046875
OFF_MEASURED_RSS_SAMPLE_COUNT=2934
OFF_RSS_SUMMARY_RECOMPUTE_MATCH=true
```

## 10. Environment before ON

The OFF process exited normally. No manual purge, cache clearing, artificial sleep, affinity
or priority change occurred. The wall-clock gap from OFF completion to ON start was
`80.6912802 s`, consumed by the required primary scan and environment/input capture.

Static platform, Python executable/version, package versions, core counts, total RAM, OS,
HF/thread variables, power plan, and AC state matched. Dynamic observations were recorded:

```text
RAM_AVAILABLE_BYTES=12957814784
PROCESS_COUNT=353
CPU_FREQUENCY_MHZ_OBSERVED=1200.0
SAME_ENV_STATIC_IDENTITY=true
SAME_ENV_CONFIGURATION=true
NO_DELIBERATE_ENVIRONMENT_TUNING=true
```

Environment artifact SHA-256:
`9876b762eb1225010bf0fe9fb6165e497c2a3567ea22a65a2d4a6d8c51f8ac5b`.

## 11. ON execution

ON started `2026-08-27T18:05:54.7963212+07:00` and ended
`2026-08-27T18:14:43.8047264+07:00`, exit code 0. It consumed this session's exact
`off/warmup_replay.jsonl`, performed one 25-query ON warmup, then three 25-query measured
passes. All semantic validations passed.

## 12. ON timing recomputation

| Metric | Recomputed |
|---|---:|
| samples | 75 |
| mean ms | 4833.015310666667 |
| median ms | 4142.6774 |
| nearest-rank P50 ms | 4142.6774 |
| nearest-rank P95 ms | 11254.9410 |
| max ms | 14079.0409 |
| min ms | 936.0845 |

```text
ON_TIMING_SUMMARY_RECOMPUTE_MATCH=true
```

## 13. ON RSS

```text
ON_PEAK_MEASURED_WARM_RSS_BYTES=5144039424
ON_PEAK_MEASURED_WARM_RSS_MIB=4905.73828125
ON_MEASURED_RSS_SAMPLE_COUNT=5676
ON_RSS_SUMMARY_RECOMPUTE_MATCH=true
```

## 14. Same-environment OFF versus ON

```text
ON_MINUS_OFF_MEAN_MS=2395.903276
ON_MINUS_OFF_P50_MS=1994.2465
ON_MINUS_OFF_P95_MS=5633.0243
ON_MINUS_OFF_MAX_MS=5065.7548
ON_TO_OFF_MEAN_RATIO=1.9830911512969067
ON_TO_OFF_P50_RATIO=1.9282339497165117
ON_TO_OFF_P95_RATIO=2.001975767446003
ON_MINUS_OFF_PEAK_RSS_MIB=239.7578125
```

The promotion control is this current OFF/ON pair, not historical Phase 0B timing.

## 15. Current 2812 ms latency gate

```text
CURRENT_LATENCY_CEILING_MS=2812.0
CURRENT_LATENCY_MARGIN_MS=-8442.941
CURRENT_LATENCY_GATE=FAIL
```

This is evidence against the existing frozen policy only. It is not called a regression and
does not select or recommend a new ceiling.

## 16. Current 4891 MiB RSS gate

```text
CURRENT_RSS_CEILING_MIB=4891
CURRENT_RSS_CEILING_BYTES=5128585216
CURRENT_RSS_MARGIN_MIB=-14.73828125
CURRENT_RSS_GATE=FAIL
```

The evaluated value is the ON measured-pass-only peak.

## 17. Semantic validity during measurement

```text
OFF_WARMUP_SEMANTIC_GATE=PASS
ON_WARMUP_SEMANTIC_GATE=PASS
ON_MEASURED_PASS_1_VALIDATION=PASS
ON_MEASURED_PASS_2_VALIDATION=PASS
ON_MEASURED_PASS_3_VALIDATION=PASS
MEASUREMENT_SEMANTIC_VALIDITY=PASS
```

Raw recomputation found OFF 25 rows, zero sidecars and zero native requests. ON had 25 rows,
41 clues, P1B/P1C/P2A mismatch 0, authority failure 0, q16 complete with three clues and
three frame IDs per production identity, q17 OCR 1, q12 OCR 0, accounting/false-complete/
production-order/production-identity/candidate/evidence-lineage/visual-contract failures 0,
phase3 fusion 0, early modality intersection 0, and ASR runtime calls 0.

## 18. F1 provenance audit

The external case-correct audit used only fresh ON warmup `native_requests`.

```text
F1_ARM1_AUTHORIZED_PROVENANCE_COUNT=41
F1_ARM2_AUTHORIZED_PROVENANCE_COUNT=41
F1_ARM1_ORIGINAL_VI_COUNT=0
F1_ARM2_ORIGINAL_VI_COUNT=0
F1_ARM3_ORIGINAL_VI_COUNT=41
F1_OCR_B_ORIGINAL_VI_OCR_COUNT=7
F1_CASE_CORRECT_PROVENANCE_AUDIT=PASS
```

## 19. F2 status distribution and q22

```text
STATUS_COUNTS={complete:24, partial:1}
PARTIAL_QUERY_IDS=[query-p1-22-kis]
STOP_REASON_COUNTS={ASR_EXECUTION_UNAVAILABLE:1, ASR_REQUESTED_UNAVAILABLE:1}
Q22_STATUS=partial
Q22_STOP_REASONS=[ASR_EXECUTION_UNAVAILABLE, ASR_REQUESTED_UNAVAILABLE]
Q22_AUTHORITY_CONFORMANT=true
```

The frozen expected partial is not converted to a measurement failure.

## 20. F3 q16 legacy warning

OFF and ON each carry the exact string:

```text
TRAKE runs one tower, not a fusion: ran arm2 (the measured TRAKE arm) rather than the 3-arm profile arm1, arm2, arm3
```

```text
Q16_LEGACY_WARNING_BYTE_IDENTICAL_OFF_ON=true
Q16_PRODUCTION_ORDER_IDENTITY_MATCH=true
Q16_PRODUCTION_IDENTITY_SHA256=8de42852833bb0efb338dccc5a747540b1e28723fe994594f83e76b63a303132
```

F1/F2/F3 remain recorded as
`KNOWN_P2_F1_PROVENANCE_SUBGUARD_INERT`, `KNOWN_P2_F2_STATUS_REPORTING_OMISSION`, and
`KNOWN_P2_F3_LEGACY_TRAKE_WARNING`, disposition
`DEFERRED_NON_BLOCKING_HARNESS_OR_REPORT_HYGIENE`. Nothing was fixed here.

## 21. Raw artifact hashes

Evidence root:
`C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_postrem_performance_20260827T175825`.

| Mode | Artifact | SHA-256 |
|---|---|---|
| OFF | `summary.json` | `0e61baa471680434faf3fad99eff9517772ddf21815a74765eb6bacc30dc124d` |
| OFF | `semantic_gate.json` | `7f8962a1af971848880b8994839a1eb32ec8607e6690f817759c6274c3ba63cd` |
| OFF | `warmup_replay.jsonl` | `576d1115a90939a501ccd702cbb73d1388a88107b5b0235a89582859a4e87b98` |
| OFF | `measured_timings.jsonl` | `d9c3b0e49a060cff43c0c021242f41512bb86a4a211a1b8a0ae84905ef9a523b` |
| OFF | `rss_samples.jsonl` | `08b9424769036768bbcfbf67e80083cf21086d01ecb32de71f98bc85af6633fe` |
| ON | `summary.json` | `f958a511ec26c5806e8d9f3a5beaabb72ec074d04b91def80365a5dc0303f414` |
| ON | `semantic_gate.json` | `6476483c5280db1410f0d7c4e131c30e71bf249608d1650cf23c3d59c4bf8451` |
| ON | `warmup_replay.jsonl` | `f945d9ea81b97b389d0b3237c8c523184951ee6e384e8cbe844e24a70e552ffc` |
| ON | `measured_timings.jsonl` | `a13d27113cd313c4d1bd607db42c47d94aadacd8313491a58a391da0b456d7bb` |
| ON | `rss_samples.jsonl` | `f567625ffba3c79093ccab63f188ab14ade68718b01adc0220de9cd26f9b3ee0` |

Independent recomputation artifact SHA-256:
`02dce6fb1b00e436e2bdbc324b7294c7b307e766637a2e66d9ae81a9e8dc865c`.

## 22. Evidence manifest

`docs/Plans/AIC_SearchV2_Phase2B_PostRemediation_Performance_Evidence_Manifest_2026-08-27.json`
contains the authorization, runtime/harness/input/environment identities, timestamps,
raw hashes, independent recomputations, semantic validations, F1/F2/F3 audits, frozen-gate
results, and primary safety evidence. It contains no Human Decision options.

## 23. Primary and data safety

The canonical V2 scanner read the primary before OFF, after OFF, and after ON:

```text
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_AFTER_OFF=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_AFTER_ON=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_RECORD_COUNT=9216
PRIMARY_RACY_COUNT=0
PRIMARY_GIT_STDERR_BYTES=0
PRIMARY_ALL_EQUAL_THROUGH_AFTER_ON=true
PRIMARY_WORKTREE_CONTENT_WRITTEN=false
```

No delete, move, clean, restore, overwrite, reset, stash, rebase, push, merge, cache purge,
or Recycle Bin operation was issued by the measurement engineer.

**Post-run safety observation requiring independent review.** After the valid ON process
completed and the after-ON primary scan passed, a read-only junction audit found only
`874/881` recovered runtime files still present. Seven external recovery files were missing:
four arm1 files (`features.npy`, `rows.jsonl`, `meta.json`, `objects.jsonl`) and all three
so400m files. Both immediate pre-OFF and pre-ON audits had hashed these exact files, so they
were present and exact for both process starts. No restoration or cleanup was attempted;
cause is `UNDETERMINED`. The raw OFF/ON artifacts and the primary remain present. The
independent evidence reviewer must assess this observation rather than this report
self-reviewing it.

## 24. Explicit no-policy-decision statement

```text
PERFORMANCE_EVIDENCE_INDEPENDENTLY_VERIFIED=false
HUMAN_LATENCY_POLICY_DECISION_READY=false
LATENCY_CEILING_CHANGED=false
RSS_CEILING_CHANGED=false
PRECOMPUTE_IMPLEMENTED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE3_IMPLEMENTATION_AUTHORIZED=false
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
FIXTURES_CHANGED=false
AUTHORITIES_CHANGED=false
CANONICAL_HARNESS_CHANGED=false
PUSHED=false
MERGED=false
```

## 25. Exact next action

```text
PHASE2B_PERFORMANCE_REMEASUREMENT=COMPLETE_PENDING_INDEPENDENT_REVIEW
NEXT_ACTION=INDEPENDENT_REVIEW_OF_POST_REMEDIATION_PERFORMANCE_EVIDENCE
```

The independent review must verify the same-environment OFF/ON evidence, both frozen-gate
FAIL results, and the post-run recovered-root disappearance observation. No Runtime GO,
Human Latency Decision Sheet, ceiling change, precompute work, or Phase 3 action is
authorized by this checkpoint.
