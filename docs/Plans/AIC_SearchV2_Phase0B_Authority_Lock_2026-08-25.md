# AIC Search V2 — Phase 0B Authority Lock

Ngày lock: 2026-08-25

```text
LOCK_TYPE=HUMAN_AUTHORITY_LOCK

PHASE0B_AUTHORITY_LOCKED=true
PHASE0B_AUTHORITY_LOCKED_BY_HUMAN=true
PHASE0B_MEASUREMENT_AUTHORITY_PRESENT=true
PHASE0B_HUMAN_REVIEW_COMPLETE=true
PHASE0B_HUMAN_APPROVAL_COMPLETE=true
PHASE0B_MEASUREMENT_AUTHORITY_STATUS=HUMAN_LOCKED
```

## Exact lineage

```text
PHASE0B_MEASUREMENT_BASE_SHA=ec4bdb940190ce4379674520b6b6106c381c6c65
PHASE0B_MEASUREMENT_CANDIDATE_SHA=056acdcb837ff353d1adb87435462e38f9d6a212
PHASE0B_HUMAN_REVIEW_SHA=d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60
PHASE0B_LOCKED_AUTHORITY_CONTENT_SHA=d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60
PHASE0B_AUTHORITY_LOCK_COMMIT_PARENT_SHA=d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60
```

Ba SHA đầu tạo thành direct-parent chain. Commit docs-only chứa lock record này là
direct child của `d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60`; SHA của commit đó được ghi
trong post-commit verification thay vì tự nhúng vào chính bytes của commit.
Lock-record commit không thay thế authority-content SHA.

## Frozen reviewed artifacts

Các identity sau được đọc từ Git-object bytes tại
`d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60`; không normalize trước khi hash.

| Artifact | Path | Git blob | SHA-256 | Bytes | LF | CRLF | Final LF | BOM |
|---|---|---|---|---:|---:|---:|---|---|
| Authority packet | `docs/Plans/AIC_SearchV2_Phase0B_Measurement_Authority_Packet_DRAFT_2026-08-25.md` | `ace3fd1ee433322d8a972866eec97c3a2fd7e0e2` | `521f45211e47f253dd3b0733396294e470bdc1b7d9912faff9284da3e061a175` | 20773 | 257 | 0 | true | false |
| Reviewed manifest | `docs/Plans/AIC_SearchV2_Phase0B_Measurement_Manifest_CANDIDATE_2026-08-25.json` | `b733127b8658f16cc9ab9b4014d5cb537ddab45c` | `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0` | 27282 | 367 | 0 | true | false |
| Human decision sheet | `docs/Plans/AIC_SearchV2_Phase0B_Human_Decision_Sheet_DRAFT_2026-08-25.md` | `a4cf01fea886e9b708c537f3f5bf5a3ec64ab57d` | `e30eded86d72c917e6d7a5b4fdb7816a76d247d73f6f2bd905f4ac0890e3cad0` | 22282 | 363 | 0 | true | false |
| Exact-current baseline report | `docs/Reports/Phase0/Implement/AIC_SearchV2_Phase0B_Exact_Current_Baseline_2026-08-25.md` | `910c845454379d1654e398beb8f62a5d56f3989f` | `11a072177c0821bd0ef61cc1c2ee9394b5bbc058615d863b5dea9802d54eb672` | 14899 | 239 | 0 | true | false |

The pre-lock Working State was reviewed as a handoff input and is intentionally
updated by this lock action; it is not one of the four frozen authority
artifacts:

```text
PRE_LOCK_WORKING_STATE_PATH=docs/Plans/AIC_SearchV2_Working_State.md
PRE_LOCK_WORKING_STATE_GIT_BLOB=5de63057ea3929028077e79b553fb4b23b8363f9
PRE_LOCK_WORKING_STATE_SHA256=7e4d976afd980476c99f715ee3686fdcd6f230081dba182e837969b7ab3f0d9e
PRE_LOCK_WORKING_STATE_BYTES=48109
PRE_LOCK_WORKING_STATE_LF_COUNT=972
PRE_LOCK_WORKING_STATE_CRLF_COUNT=0
PRE_LOCK_WORKING_STATE_FINAL_LF=true
PRE_LOCK_WORKING_STATE_BOM=false
```

## Reviewed manifest

```text
PHASE0B_REVIEWED_MANIFEST_SHA256=27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0
PHASE0B_REVIEWED_MANIFEST_CANONICAL_DIGEST=be6c9e098ac321d492659c718571ddb72376db591577c35e0bcf00d59607fd6b
```

Canonical digest được recompute độc lập từ `authority_core` bằng UTF-8 JSON,
sorted keys, compact separators, `ensure_ascii=false`, không trailing newline.

## Run artifacts

Run directory `runs/search_v2_phase0b/20260825T1007_ec4bdb9` là mutable path,
không phải immutable seal. Authority chỉ dựa trên 15 exact identities sau:

| Path | SHA-256 | Bytes |
|---|---|---:|
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/input_identity_manifest.json` | `f603024b033aca77b905a55116b39b525c537b63d7500b5aa8cb01dc89481f46` | 341500 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/cold_trial_1.json` | `3c18acbf7ed7a13aa60dfdf0ff78223d88dce7cc17af0a13a4646ab136d7b3fb` | 5290 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/cold_trial_1_rss.jsonl` | `84bcbb698fedddaa971e1a14a727334225e17efbb5520c29b8c15a81132c35d6` | 127211 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/cold_trial_2.json` | `ea620866f074c8883aa743b15ea4320de97bd0e71c48bf34e82dc91feae0f61c` | 5290 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/cold_trial_2_rss.jsonl` | `c30916781c154e139c6f37486c9ed8578c956a8f89e2864d5cd32027013c5d3e` | 38523 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/cold_trial_3.json` | `86eb7176e8555d9a77cfef7a134bde111b603ebaf43a9b4cb7f85b630c888f1c` | 5290 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/cold_trial_3_rss.jsonl` | `8e4028952ce0f146697fa9cb26de90f8f560ca58196260e83c6fd9768677bb4a` | 38972 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/warm/semantic_warmup.json` | `93966303278eada0637f4f88d29b3cf337cbdd1d270bb9ea9e2ace67a3797971` | 2030971 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/warm/semantic_measured_pass_1.json` | `8e2c7213ff62a31a88ce6b8904e71b5c4fa9147194ed4387df196f4084d3362f` | 2031126 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/warm/semantic_measured_pass_2.json` | `3272e31e6d7403318f4d2bdad0a551fdbacb97572626cdcb837e6f7a3e8fab85` | 2031126 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/warm/semantic_measured_pass_3.json` | `14ebf83010c634dae7d83f7615a116b8e8998d8680b5a35c888dee179814d90c` | 2031126 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/warm/warmup_timings.jsonl` | `fecd907fe2c475f0291c8bb80a1e84da7aeebceb1fd0e92bbc98fed8719f49ba` | 26501 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/warm/measured_timings.jsonl` | `62381ec14d9f49c25bc53883476af1cd52ac2eeb7cdabaf3268d6bfb8573d06a` | 79802 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/warm/rss_samples.jsonl` | `6321239892867f33fb6b94cfaf3a025c58740efb3bbba2aa17ea4aeb05ec22bf` | 228626 |
| `runs/search_v2_phase0b/20260825T1007_ec4bdb9/warm/warm_summary.json` | `a90618a7843fc23468e91b9b7a3b1961df8ab24db196329c9b783536310e4aa6` | 8836 |

```text
RUN_ARTIFACTS_15_15_VERIFIED=true
```

## Query authority

| Role | Path | Git blob | SHA-256 | Bytes | Records |
|---|---|---|---|---:|---:|
| Current-year benchmark | `data/eval/benchmark_r1.jsonl` | `38c3f34aaaf9c29ca5a53dee8e21ed2b84df3e75` | `615331ba50d3172ab6a029141441a15bb4c5ba33b7733390b67a285cdb425563` | 27027 | 25 |
| Frozen English companion | `data/eval/queries_p1_vi2en_vinai.jsonl` | `84f7ebc6cca59a86d46aa14fb270227a404c6f69` | `20eee212d55df3d968030eb17fcffa724051093dedbd452fe687062d0170245f` | 33936 | 25 |

```text
QUERY_UNIQUE_COUNT=24
Q8_Q14_PRESERVED_SEPARATELY=true
ENGLISH_ALIGNMENT=25/25
QUERY_AUTHORITY_EXACT=true
```

## Corpus, media, model, and effective-config authority

```text
CORPUS_FILE_COUNT=8
CORPUS_TOTAL_BYTES=1238094371
CORPUS_TREE_SHA256=aae11fceaffb905cc8faa6e8cb24502d4f8e595739ce232f8cbe41bbf541aa37

MEDIA_METADATA_FILE_COUNT=873
MEDIA_METADATA_TOTAL_BYTES=1952990
MEDIA_METADATA_TREE_SHA256=637f32c8a79cb156d87d545cef8f23ba37e2f5a84dccbd116b540bd92941fcb5

ARM1_MODEL_REVISION=a6f597a30f7b82c51704746581f9a4e41421e878
ARM1_MODEL_TREE_SHA256=7b48330d9998011b967fe9cdb690e2e2d540946ad5ef21c06694543c16f37ec9
ARM1_MODEL_WEIGHT_SHA256=e6d1bd7789aa45192b3bf90570a789b478bae1b74ebcce7eddd908e83a2b7c31

ARM2_ARM3_MODEL_REVISION=e8e487298228002f3d8a82e0cd5c8ea9c567f57f
ARM2_ARM3_MODEL_TREE_SHA256=591e37a1150eeecb86c04de073d65c89534b60b980fc7f6abd5805c228f8d00b
ARM2_ARM3_MODEL_WEIGHT_SHA256=9f4f4a49f908ef0c979bce8ff5a5c0e88882dc6c5dc4304387cbbd152558e2c2

CORPUS_AUTHORITY_EXACT=true
MODEL_AUTHORITY_EXACT=true
EFFECTIVE_CONFIG_EXACT=true
```

Effective config giữ nguyên three-arm legacy path: pool `3000/arm`, return
`100/arm`, RRF `k=3`, raw top `100`, production shot diversification on,
center max rank `5`, no per-video slot cap, arm3 mean chunking; Search V2,
OCR và ASR execution đều off. Exact runtime-code Git objects verified `14/14`.

## Human decisions

```text
P0B-D001=APPROVE_EXACT_IDENTITIES
P0B-D002=APPROVE_TREE_AND_PER_FILE_HASHES
P0B-D003=APPROVE_EXACT_CURRENT
P0B-D004=APPROVE_REFERENCE_MACHINE
P0B-D005=APPROVE_MINIMAL_SCHEMA
P0B-D006=APPROVE_SEPARATE_PRODUCTION_HASH
P0B-D007=APPROVE_3_REPLAYS
P0B-D008=APPROVE_PROCESS_COLD
P0B-D009=APPROVE_ONE_COMPLETE_PASS
P0B-D010=APPROVE_75
P0B-D011=APPROVE_NEAREST_RANK
P0B-D012=APPROVE_PROCESS_RSS
P0B-D013=APPROVE_50_MS
P0B-D014=ACCEPT_EVIDENCE
P0B-D015=ACCEPT_EVIDENCE
P0B-D016=CUSTOM_2812_MS_HUMAN_APPROVED
P0B-D017=CUSTOM_4891_MIB_HUMAN_APPROVED
P0B-D018=REFERENCE_ONLY_NO_GATE
P0B-D019=BEFORE_OCR_ENABLED_GO
P0B-D020=YES_AFTER_EXPLICIT_LOCK
P0B-D021=FULL_GATE_SET
P0B-D022=STRICT_IDENTITY_INVALIDATION
P0B-D023=ANY_CONSUMED_FILE_DRIFT_INVALIDATES
P0B-D024=SEMANTIC_REPLAY_PLUS_PERFORMANCE_REMEASURE
P0B-D025=AUTHORIZE_AFTER_ALL_DECISIONS_COMPLETE

HUMAN_DECISION_COUNT=25
HUMAN_APPROVED_DECISION_COUNT=25
HUMAN_PENDING_DECISION_COUNT=0
```

## Performance gates

Measured evidence remains separate from human policy ceilings:

```text
MEASURED_PRODUCTION_P50_MS=1356.393
MEASURED_PRODUCTION_P95_MS=2556.1643
MEASURED_PRODUCTION_MAX_MS=3685.9931
P95_LATENCY_CEILING_MS=2812
LATENCY_HEADROOM_MS=255.8357
LATENCY_HEADROOM_PERCENT=10.01

MEASURED_PEAK_RSS_BYTES=4661489664
MEASURED_PEAK_RSS_MIB=4445.543
PEAK_RSS_CEILING_MIB=4891
PEAK_RSS_CEILING_BYTES=5128585216
PEAK_RSS_CEILING_UNIT=MiB
RSS_HEADROOM_MIB=445.457
RSS_HEADROOM_PERCENT=10.02
```

## Policies

```text
COLD_POLICY=REFERENCE_ONLY_NO_GATE
OCR_MEASUREMENT_POLICY=BEFORE_OCR_ENABLED_GO
PHASE2B_IMPLEMENTATION_POLICY=YES_AFTER_EXPLICIT_LOCK
PHASE2B_RUNTIME_GATE_POLICY=FULL_GATE_SET
IDENTITY_INVALIDATION_POLICY=STRICT_IDENTITY_INVALIDATION
CORPUS_INVALIDATION_POLICY=ANY_CONSUMED_FILE_DRIFT_INVALIDATES
MACHINE_PORTABILITY_POLICY=SEMANTIC_REPLAY_PLUS_PERFORMANCE_REMEASURE
```

Cold evidence `98477.5023`, `30122.1542`, `30663.5836 ms` remains diagnostic
only and does not participate in the warm P95 gate. OCR incremental cost remains
`NOT_MEASURED`; this does not block adapter implementation while OCR stays off,
but it blocks OCR-enabled runtime promotion. ASR remains unavailable/off and
requires separate execution evidence and authority before any ASR-enabled GO.

`FULL_GATE_SET` requires all of the following before Phase 2B runtime GO:

1. Implementation complete.
2. Self-validation PASS.
3. Independent implementation review PASS.
4. Flags and fail-closed behavior PASS.
5. Raw full-query baseline executes exactly once per query.
6. Raw baseline semantic no-regression PASS.
7. Full current-year query coverage.
8. Required clue coverage and bounded execution are correct.
9. Retrieval-call caps are respected.
10. Returned-row and candidate caps are respected.
11. Evidence-record and evidence-byte caps are enforced by their owner.
12. No silent required-clue drop.
13. No dynamic top-K without new authority.
14. No dynamic visual-arm subsetting without new authority.
15. Warm production P95 is at most `2812 ms`.
16. Peak process RSS is at most `4891 MiB`.
17. OCR incremental latency/RSS evidence exists before OCR-enabled GO.
18. ASR execution evidence and authority exist before ASR-enabled GO.
19. Exact code/query/corpus/model/config benchmark provenance is present.
20. Production defaults are not promoted before every gate passes.

## Phase 2B permission state

```text
READY_FOR_PHASE0B_AUTHORITY_FREEZE=false
READY_FOR_PHASE_2B=true
READY_FOR_PHASE_2B_IMPLEMENTATION=true
PHASE_2B_IMPLEMENTATION_STARTED=false
PHASE2B_IMPLEMENTATION_AUTHORITY_BLOCKER_COUNT=0
PHASE2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
READY_FOR_PHASE_2B_RUNTIME_GO=false
```

Authority lock này chỉ cho phép một session sau bắt đầu Phase 2B implementation
under flags. Nó không phải implementation evidence, self-validation,
independent review, performance remeasurement hoặc runtime-promotion PASS.

## Explicit non-authorizations

```text
PHASE2B_IMPLEMENTATION_PERFORMED_IN_THIS_LOCK_ACTION=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
OCR_RUNTIME_GO=false
ASR_RUNTIME_GO=false
PRODUCTION_DEFAULTS_CHANGED=false
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
PHASE2B_CODE_CHANGED=false
RUNTIME_SEARCH_V2_WIRING_CHANGED=false
RETRIEVAL_EXECUTED=false
OCR_EXECUTED=false
ASR_EXECUTED=false
PUSHED=false
MERGED=false
```

## Findings

```text
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=1
P2_DETAIL=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
```

Known P2 không block exact Git-object freeze này. `.gitattributes` không được sửa
trong lock action.
