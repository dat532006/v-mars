# AIC Search V2 — Phase 2B Post-Remediation Semantic Replay

Date: `2026-08-27`

Status: **PASS PENDING INDEPENDENT REVIEW**

This checkpoint records execution and evidence collection only. It is not an
independent review, performance result, runtime-GO decision, or Phase 3 authorization.

## 1. Authorization

The exact latest commit containing the independent harness review is
`f5824d93f4bf92e0c0dc8d15a0db9819c204b765`, with direct parent
`d840b9f05e585f91b7abb2047f6f12ed073d5770`. The review document states:

```text
REVIEW_VERDICT=APPROVE
SEMANTIC_ONLY_REPLAY_AUTHORIZED=true
PERFORMANCE_MEASUREMENT_AUTHORIZED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
```

The authorized order and scope were followed: OFF, then ON using the exact fresh OFF
warmup artifact, both with `--measured-passes 0`.

## 2. Lineage

```text
IMPLEMENTATION_REPORT_SHA=d840b9f05e585f91b7abb2047f6f12ed073d5770
SEMANTIC_REPLAY_AUTHORIZATION_SHA=f5824d93f4bf92e0c0dc8d15a0db9819c204b765
AUTHORIZATION_PARENT=d840b9f05e585f91b7abb2047f6f12ed073d5770
MEASUREMENT_HEAD=9b651aaac51d7ac09a19f55de5a8f88402a30ba5
RUNTIME_DIFF_1D68109_TO_9B651AA=EMPTY
RUNTIME_DIFF_9B651AA_TO_AUTHORIZATION_SHA=DOCS_ONLY
RUNTIME_IDENTITY_CONFIRMED=true
```

The runtime worktree was created detached at the exact measurement HEAD:
`C:/Users/Admin/Code/AI Challenge-search-v2-postrem-semantic-01a042ac`.
Its tracked status was clean before execution.

## 3. Harness identity

```text
PATH=C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_governance_remeasure_20260827T121723/canonical_promotion_measure.py
SHA256_BEFORE=e4250ef9ac6fbeece7be1bf7cd2a186405c89bf8f9f923f934ae83b5489f7207
SHA256_AFTER_EXECUTION=e4250ef9ac6fbeece7be1bf7cd2a186405c89bf8f9f923f934ae83b5489f7207
BYTES=47467
LINES=1127
AMENDED_HARNESS_IDENTITY_MATCH=true
HARNESS_UNCHANGED_DURING_EXECUTION=true
```

The harness was not edited, copied, reconstructed, or patched.

## 4. Locked data verification

The canonical Phase 0B manifest at
`C:/Users/Admin/Code/AI Challenge-search-v2-phase0b-measurement/runs/search_v2_phase0b/20260825T1007_ec4bdb9/input_identity_manifest.json`
was re-hashed as
`f603024b033aca77b905a55116b39b525c537b63d7500b5aa8cb01dc89481f46`.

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

Three ignored junctions were created only in the isolated runtime worktree:

| Junction | Exact target |
|---|---|
| `data/aic_corpus` | `C:/Users/Admin/AppData/Local/Temp/aic_p2b_latency_gov_20260827/recovery/data/aic_corpus` |
| `data/aic_corpus_so400m_reshot` | `C:/Users/Admin/AppData/Local/Temp/aic_p2b_latency_gov_20260827/recovery/data/aic_corpus_so400m_reshot` |
| `data/media-info-aic25-b1` | `C:/Users/Admin/AppData/Local/Temp/aic_p2b_latency_gov_20260827/recovery/data/media-info-aic25-b1` |

`data/aic_corpus_siglip2_so400m` was not used. No primary data directory was
repopulated.

## 5. Environment

Environment artifact:
`C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_postrem_semantic_20260827_01a042ac/environment_and_locked_input_audit_before.json`,
SHA-256 `ea7de0e79a1432311e19b7f0e5e3bf841092366e3184e83261c78793decba2ad`.

```text
CAPTURED_AT=2026-08-27T17:07:56+07:00
CPU=Intel(R) Core(TM) Ultra 5 125H
PHYSICAL_CORES=14
LOGICAL_CORES=18
RAM_TOTAL_BYTES=33945935872
RAM_AVAILABLE_BYTES=12159782912
OS=Microsoft Windows 11 Home 10.0.26200 build 26200 64-bit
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
POWER_PLAN=Balanced
AC_POWER=true
PROCESS_COUNT=352
```

No machine setting was tuned between OFF and ON.

## 6. OFF semantic result

```text
OFF_SEMANTIC_REPLAY=PASS
QUERY_COUNT=25
SIDECAR_PRESENT_COUNT=0
SIDECAR_INVOCATION_COUNT=0
NATIVE_REQUEST_COUNT=0
LEGACY_BASELINE_INVOCATION_COUNT=25
RESOLVER_LOADED_ON_OFF_PATH=false
SEARCH_V2_OFF_PATH_EXECUTION=false
```

The OFF PASS was enforced before ON started.

## 7. ON semantic result

```text
ON_SEMANTIC_REPLAY=PASS
QUERY_COUNT=25
CLUE_COUNT=41
P1B_MISMATCH_COUNT=0
P1C_MISMATCH_COUNT=0
P2A_MISMATCH_COUNT=0
AUTHORITY_FAILURE_COUNT=0
QUERY_VI_AUTHORITY_MATCH_COUNT=25/25
SEMANTIC_SOURCE_AUTHORITY_MATCH_COUNT=25/25
CURRENT_YEAR_ENGLISH_BINDINGS=41/41
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
ACCOUNTING_MISMATCH_COUNT=0
FALSE_COMPLETE_COUNT=0
PRODUCTION_ORDER_MISMATCH_COUNT=0
PRODUCTION_IDENTITY_MISMATCH_COUNT=0
CANDIDATE_INVARIANT_FAILURE_COUNT=0
EVIDENCE_LINEAGE_FAILURE_COUNT=0
VISUAL_INPUT_CONTRACT_FAILURE_COUNT=0
PRODUCTION_ORDER_REPLACED_COUNT=0
EARLY_MODALITY_INTERSECTION_USED_COUNT=0
PHASE3_FUSION_APPLIED_COUNT=0
```

## 8. RC1 six-query authority verification

| Query | Benchmark `query_vi` SHA-256 | Canonical source SHA-256 | Source-plan digest | P1B/P1C/P2A | Status |
|---|---|---|---|---|---|
| `query-p1-6-kis` | `33a53c2765030cacf0fd1b7cd4e68b5c9240b621b8f9eedeaccc1381050ccb7e` | `c9bad3a24e3c5d41f30718e300d98a70178cdd1c714798297a06ea619277bdcf` | `88df4945d70a97c7f3492f7783cdb0829850a50b641988677f6205a7d621f05d` | true/true/true | complete |
| `query-p1-7-kis` | `7e109aff997367cd6277bdabf2a3d695073846210d544a72fa3d09e614c03008` | `5d94233c80691671fcf9a8543daec450f9b22e878b09ad815358e2f254cbfc36` | `80f3cdefdb6e40d8be9ab70720c26f655a386b4275d645b1b55e339afb1f2eb9` | true/true/true | complete |
| `query-p1-8-kis` | `cb50ee9f704444519042b1e5dd85851cff08f354b2a2b15cc1a1200e92b5ca90` | `17b72e59d780a085dd1056e891c8ec683245eba2e8a7ff3435445bbfea0708ff` | `6a7f93102c817888342c2af871f9388bdd2f045e67c9ed92e1de3ff484b460a5` | true/true/true | complete |
| `query-p1-14-kis` | `cb50ee9f704444519042b1e5dd85851cff08f354b2a2b15cc1a1200e92b5ca90` | `17b72e59d780a085dd1056e891c8ec683245eba2e8a7ff3435445bbfea0708ff` | `a1b14771270e37cd7578a4c74fed93e3690568fe0eaa4cd608bcc30537375daa` | true/true/true | complete |
| `query-p1-16-trake` | `710b61e475b326677880718b7d38a3761eee56feeb81603e1db2c85fef304dfe` | `637623310fdd62b7b927cfa2c71e84fecb31a383c7b6270584662a995bd3f075` | `dc2caf486cd3fe561a98d05762386e27accc665c29e528784b6bd53997026e79` | true/true/true | complete |
| `query-p1-23-kis` | `1df1b973722ffd543539ab20c0b4fe2b538bcfc30b61b672c5858163a1e110ce` | `a0afed85689c81a41641ddf3568d6b99c84e76db37ef34ed33a287e8531c0011` | `1d0005eae52e36b6fd6074437fc60bcb4e8fb5bc62904ca43f03e395bcff060c` | true/true/true | complete |

The separate hashes demonstrate that frozen benchmark `query_vi` bytes remained on the
legacy request field while the canonical current-year semantic source remained separately
bound. No normalization or mutation was used.

## 9. q16

```text
Q16_QUERY_TYPE=trake
Q16_QUERY_VI_SHA256=710b61e475b326677880718b7d38a3761eee56feeb81603e1db2c85fef304dfe
Q16_SEMANTIC_SOURCE_SHA256=637623310fdd62b7b927cfa2c71e84fecb31a383c7b6270584662a995bd3f075
Q16_SOURCE_PLAN_DIGEST=dc2caf486cd3fe561a98d05762386e27accc665c29e528784b6bd53997026e79
Q16_EXECUTION_PLAN_DIGEST=0e187d0be7ee8ca5e66c351f40c1a443c6d35a183ba68d2434c6cb761d8c3c17
Q16_STATUS=complete
Q16_CLUE_IDS=sem-001,sem-002,sem-003
Q16_CLUE_COUNT=3
Q16_N_EVENTS=3
Q16_NATIVE_VISUAL_CALLS=9
Q16_OCR_CALLS=0
```

## 10. q17

```text
Q17_STATUS=complete
Q17_CLUE_COUNT=2
Q17_PLANNED_OCR_CALLS=1
Q17_ACTUAL_OCR_CALLS=1
Q17_OCR_NATIVE_STARTED=true
Q17_OCR_TOP_K=300
Q17_OCR_RETURNED_ROWS=86
Q17_OCR_ERROR=None
```

The returned row count is the exact fresh value from this execution.

## 11. q12

```text
Q12_STATUS=complete
Q12_PLANNED_OCR_CALLS=0
Q12_ACTUAL_OCR_CALLS=0
```

## 12. Channel accounting

The fresh 25-query Phase 2A plan was summed independently and exactly matched native
observations:

| Channel | Planned | Actual native-started |
|---|---:|---:|
| arm1 | 41 | 41 |
| arm2 | 41 | 41 |
| arm3 | 41 | 41 |
| OCR-B | 7 | 7 |
| ASR | 0 | 0 |
| total | 130 | 130 |

```text
VISUAL_WRAPPER_EXECUTION_COUNT=123
EMBEDDING_CACHE_SIGNATURE_FAILURE_COUNT=0
SUPPLEMENTAL_RETRIEVAL_CALL_COUNT=130
ACTUAL_NATIVE_STARTED_COUNT=130
ACCOUNTING_MISMATCH_COUNT=0
```

The 123 visual observer records prove that requests crossed the corrected
`embedding_cache` wrapper boundary normally; no `TypeError` occurred.

## 13. Candidate/evidence invariants

The canonical harness checked all fresh ON sidecars and returned:

```text
EVIDENCE_LINEAGE_FAILURE_COUNT=0
CANDIDATE_INVARIANT_FAILURE_COUNT=0
VISUAL_INPUT_CONTRACT_FAILURE_COUNT=0
EARLY_MODALITY_INTERSECTION_USED_COUNT=0
PHASE3_FUSION_APPLIED_COUNT=0
```

This covers evidence-ID uniqueness, candidate identity uniqueness, existing evidence
references, canonical candidate IDs, source/execution-plan digest consistency, clue IDs,
clue-excerpt hashes, and the absence of early intersection or Phase 3 fusion.

## 14. Production order/identity

Fresh ON rows were compared to the exact fresh OFF warmup artifact supplied with
`--off-warmup`:

```text
PRODUCTION_ORDER_MISMATCH_COUNT=0
PRODUCTION_IDENTITY_MISMATCH_COUNT=0
PRODUCTION_ORDER_REPLACED_COUNT=0
```

Search V2 remained advisory; it did not replace production ordering.

## 15. Evidence hashes

| Mode | Artifact | SHA-256 |
|---|---|---|
| OFF | `semantic_off/summary.json` | `a161aba430213b607b2627434284e232cbc5bf9f40d04473f5de770e92e15752` |
| OFF | `semantic_off/semantic_gate.json` | `7f8962a1af971848880b8994839a1eb32ec8607e6690f817759c6274c3ba63cd` |
| OFF | `semantic_off/warmup_replay.jsonl` | `f8c99039a708b97d29e5332f1fd02a67b775045bce41a1b73f5ff906a0a7783b` |
| OFF | `semantic_off/rss_samples.jsonl` | `8456cd34536fb3f1e313dfa61c6389d2e5085fe9079ab7867203c65a0f5777a4` |
| ON | `semantic_on/summary.json` | `4baabdf4ae285d7f55cb79854075fd6ee518294a9c74b944246b6399f603a52d` |
| ON | `semantic_on/semantic_gate.json` | `23f6a18ea8d1b7beb6ecf958f24b5f6bee1cd6d508e4ef1631afaa43f5c69dff` |
| ON | `semantic_on/warmup_replay.jsonl` | `baa0aac519f039acfa77b5f7133c35b8232e94dd99281103a8db187bf2139cd9` |
| ON | `semantic_on/rss_samples.jsonl` | `d86ff34f268eb0a11a68f37ab1529f133b2e75103bee4887348ee92c8d71c2f5` |

The semantic evidence manifest is
`docs/Plans/AIC_SearchV2_Phase2B_PostRemediation_Semantic_Evidence_Manifest_2026-08-27.json`.

## 16. Primary safety

The canonical V2 scanner was run against
`C:/Users/Admin/Code/AI Challenge`, not against either isolated worktree.

```text
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_RECORD_COUNT=9216
PRIMARY_RACY_COUNT=0
PRIMARY_GIT_STDERR_BYTES=0
```

No primary file was written. No load-bearing artifact was deleted, moved, cleaned, or
restored in place. The recovered runtime root, Recycle Bin corpus, `data/tmp_gap12`, all
preserved harnesses, failed evidence, diagnosis evidence, and Phase 0B artifacts remain
in place.

## 17. Explicit no-performance statement

```text
MEASURED_PASSES=0
PERFORMANCE_MEASUREMENT_RUN=false
PERFORMANCE_MEASUREMENT_AUTHORIZED=false
PERFORMANCE_EVIDENCE_PUBLISHED=false
LATENCY_GATE_EVALUATED=false
OFFICIAL_RSS_GATE_EVALUATED=false
P95_CEILING_MS=2812.0
RSS_CEILING_MIB=4891.0
P95_CEILING_UNCHANGED=true
RSS_CEILING_UNCHANGED=true
```

Route durations and RSS samples emitted naturally by the semantic process are diagnostic
artifacts only. No P50, P95, 30-query extrapolation, official RSS result, or Human Latency
Decision Sheet was derived or published.

## 18. Next independent-review requirement

```text
PHASE2B_CANONICAL_HARNESS_REMEDIATION=INDEPENDENTLY_VERIFIED
POST_REMEDIATION_SEMANTIC_REPLAY=PASS_PENDING_INDEPENDENT_REVIEW
SEMANTIC_PASS_INDEPENDENTLY_VERIFIED=false
PERFORMANCE_MEASUREMENT_AUTHORIZED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE3_IMPLEMENTATION_AUTHORIZED=false
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
FIXTURES_CHANGED=false
AUTHORITIES_CHANGED=false
CANONICAL_HARNESS_CHANGED=false
NEXT_ACTION=INDEPENDENT_REVIEW_OF_POST_REMEDIATION_SEMANTIC_PASS
```

Execution stops at this checkpoint. This report does not self-review the PASS.
