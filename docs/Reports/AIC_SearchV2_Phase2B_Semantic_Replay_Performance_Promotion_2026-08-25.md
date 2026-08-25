# AIC Search V2 — Phase 2B Semantic Replay / Performance Promotion

Ngày đánh giá: `2026-08-25`

## 1. Kết luận

```text
PHASE_2B_RUNTIME_PROMOTION_STATUS=FAILED
PHASE_2B_PROMOTION_GATES_PASSED=false
SEMANTIC_REPLAY_PROMOTION_GATE=FAIL
LATENCY_PROMOTION_GATE=NOT_EVALUATED
RSS_PROMOTION_GATE=NOT_EVALUATED
READY_FOR_PHASE_2B_RUNTIME_GO=false
CURRENT_ACTIVE_PHASE=PHASE_2B_PROMOTION_FINDINGS_REMEDIATION
NEXT_ACTION=REMEDIATE_PHASE_2B_PROMOTION_FINDINGS
```

Promotion fail-closed ở semantic gate. Exact Phase0B benchmark bytes làm lệch
source identity của 6/25 query so với frozen Phase1B/1C/2A authority. Hệ quả quan
trọng nhất:

- q16 phát `0` clue và `raw_only`, không phải Human-Locked `3` E-lines/clues;
- 5 query còn lại dùng plan digest ngoài frozen authority và gây `8` VinAI
  translator fallback calls thay vì `0`;
- current replay chỉ phát `38` required clues thay vì frozen `41`;
- vì semantic gate không PASS, official 75-sample OFF/ON latency/RSS benchmark
  không được phép chạy.

Không có code/test/default/ceiling/Phase3 change trong session này.

## 2. Exact base, worktree và lineage

```text
PROMOTION_BASE_SHA=2937b91e32ca538c1d24ef7c435c16c7b7db67d4
PROMOTION_WORKTREE=C:\Users\Admin\Code\AI Challenge-search-v2-phase2b-promotion
PROMOTION_BRANCH=codex/search-v2-phase2b-promotion
HEAD_AT_START=2937b91e32ca538c1d24ef7c435c16c7b7db67d4
HEAD_AT_START_EXACT=true
COMMIT_PARENT_EXPECTED=2937b91e32ca538c1d24ef7c435c16c7b7db67d4
LINEAGE_VALID=true
UPSTREAM=NONE
TRACKED_WORKTREE_AT_START=CLEAN
```

Primary dirty checkout không được dùng để chạy review và không bị reset, clean,
stash, rebase, merge hay sửa file.

## 3. Phase0B lock và methodology reconstruction

Human-Locked authority content SHA là
`d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60`; lock-record SHA là
`c7a8838f1b8ec118326b0326df1ce7de4ff1cfcb`.

```text
PHASE0B_LOCK_EXACT=true
PHASE0B_METHOD_RECONSTRUCTED=true
PHASE0B_QUERY_COUNT=25
PHASE0B_SAMPLE_COUNT=75
PHASE0B_REPETITIONS_PER_QUERY=3
PHASE0B_WARMUP_METHOD=EXACTLY_ONE_COMPLETE_25_QUERY_PASS_IN_SOURCE_ORDER
PHASE0B_LATENCY_BOUNDARY=time.perf_counter_ns immediately before/after backend.api.aic_routes.aic_search, including final production decorators
PHASE0B_RSS_METHOD=psutil.Process(same route PID).memory_info().rss every 50 ms from startup through load/warmup/measured passes
PHASE0B_PERCENTILE_METHOD=NEAREST_RANK_NO_INTERPOLATION
PHASE0B_EXCLUSIONS=NONE
PHASE0B_RETRIES=0
PHASE0B_REQUEST_TIMEOUT_INJECTED=false
PHASE0B_PROCESS_LIFECYCLE=ONE_PROCESS_FOR_LOAD_ONE_WARMUP_AND_75_MEASURED_SAMPLES
```

Historical Phase0B deliberately forced the full-query q16 control through the
three-arm KIS route. The semantic promotion replay used the frozen current-year
query type, so q16 used public TRAKE with `n_events=3`. This authority-driven
delta is recorded explicitly; no performance comparison was attempted after the
semantic failure.

Locked reference and immutable ceilings:

| Metric | Phase0B reference | Promotion ceiling |
|---|---:|---:|
| warm P50 | 1356.393 ms | descriptive only |
| warm P95 | 2556.1643 ms | 2812 ms |
| warm max | 3685.9931 ms | descriptive only |
| warm peak RSS | 4661489664 bytes / 4445.543 MiB | 4891 MiB / 5128585216 bytes |

## 4. Comparability proof

```text
PROMOTION_ENVIRONMENT_COMPARABLE=true
COMPARABILITY_MISMATCHES=NONE_MATERIAL
NO_UNEXPECTED_NETWORK_ACCESS=true
```

Exact live comparison với Human-Locked input manifest:

| Authority | Locked | Live | Result |
|---|---|---|---|
| Windows | 11 / build 26200 | 11 / build 26200 | MATCH |
| CPU | Intel Core Ultra 5 125H; 14C/18T | same | MATCH |
| total RAM | 33945935872 bytes | 33945935872 bytes | MATCH |
| power plan | Balanced | Balanced | MATCH |
| Python | 3.14.2 | 3.14.2 | MATCH |
| packages | NumPy 2.4.5; Torch 2.12.0 CPU; OpenCLIP 3.3.0; Transformers 5.14.1; psutil 7.2.2; FastAPI 0.136.1; Pydantic 2.13.4 | same | MATCH |
| corpus | 8 files; 1238094371 bytes; digest `aae11fce...aa37` | same | MATCH |
| media | 873 files; 1952990 bytes; digest `637f32c8...fcb5` | same | MATCH |
| OpenCLIP | revision `a6f597...`; digest `7b48330d...7ec9` | same | MATCH |
| SigLIP2 | revision `e8e487...`; digest `591e37a1...d00b` | same | MATCH |
| VinAI fallback | revision `ae7baa...`; exact snapshot/runtime validation | same; local-only; model initially unloaded | MATCH |
| OCR | SHA-256 `afee009c...e0b24`; 177321/177321; complete | same | MATCH |
| original Phase0B run artifacts | 15 required files | 15/15 exact bytes/SHA | MATCH |

Available RAM at audit capture was `11658539008` bytes versus
`17288491008` bytes in Phase0B. Đây là live-load observation, không phải machine
identity drift; nó vẫn lớn hơn locked peak RSS. `HF_HUB_OFFLINE=1` và
`TRANSFORMERS_OFFLINE=1` được thêm như command-local network safety, dùng đúng
local snapshots; không đổi model bytes.

Current input identity audit artifact:

```text
PATH=C:\Users\Admin\AppData\Local\Temp\aic_search_v2_phase2b_promotion_2937b91\current_input_identity_manifest.json
BYTES=341464
SHA256=52f1062f61804c9842d36b45e95ac573c65322e6ed5bd8bda67d4139959c52c3
```

## 5. Query/dataset identity

```text
CURRENT_YEAR_QUERY_COUNT=25
CURRENT_YEAR_UNIQUE_QUERY_TEXT_COUNT=24
CURRENT_YEAR_FROZEN_CLUE_COUNT=41
CURRENT_YEAR_RUNTIME_EMITTED_CLUE_COUNT=38
QUERY_IDENTITY_PRESERVED=false
QUERY_GIT_BLOB=38c3f34aaaf9c29ca5a53dee8e21ed2b84df3e75
QUERY_SHA256=615331ba50d3172ab6a029141441a15bb4c5ba33b7733390b67a285cdb425563
ENGLISH_GIT_BLOB=84f7ebc6cca59a86d46aa14fb270227a404c6f69
ENGLISH_SHA256=20eee212d55df3d968030eb17fcffa724051093dedbd452fe687062d0170245f
Q8_Q14_DUPLICATE_PRESERVED=true
```

Benchmark Git-object bytes và source order đều đúng Phase0B. Mismatch nằm giữa
`benchmark_r1.jsonl.query_vi` đã flatten newline và frozen semantic source text
có CRLF boundaries.

| query | benchmark source SHA-256 | frozen source SHA-256 | runtime clues | frozen consequence |
|---|---|---|---:|---|
| q6 | `33a53c27...ccb7e` | `c9bad3a2...bdcf` | 1 | plan/bindings drift |
| q7 | `7e109aff...3008` | `5d94233c...fc36` | 2 | plan/bindings drift |
| q8 | `cb50ee9f...ca90` | `17b72e59...20f` | 2 | plan/bindings drift |
| q14 | `cb50ee9f...ca90` | `17b72e59...20f` | 2 | query-specific plan/bindings drift |
| q16 | `710b61e4...dfe` | `63762331...f075` | 0 | `raw_only`; locked three events lost |
| q23 | `1df1b973...10ce` | `a0afed85...011` | 1 | plan/bindings drift |

```text
CURRENT_YEAR_QUERY_REPLAY_FAILURE_COUNT=6
MISMATCH_QUERY_IDS=query-p1-6-kis,query-p1-7-kis,query-p1-8-kis,query-p1-14-kis,query-p1-16-trake,query-p1-23-kis
```

## 6. OFF control replay

OFF chạy public route một lần cho mỗi query trong clean process; q16 chạy đúng
legacy TRAKE branch. Search V2 resolver không load, sidecar/native/OCR-B
SearchV2/translator đều không chạy.

```text
OFF_CONTROL_REPLAY=PASS
SEARCH_V2_OFF_PATH_EXECUTION=false
RAW_BASELINE_INVOCATION_COUNT=1_PER_QUERY
OFF_SIDECAR_INVOCATION_COUNT=0
OFF_NATIVE_SEARCHV2_CALL_COUNT=0
OFF_TRANSLATOR_FALLBACK_CALL_COUNT=0
OFF_RESOLVER_LOADED=false
```

OFF semantic artifact set:

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `semantic_off/summary.json` | 21169 | `fe6faf33e80520169683451ce61bbbcbd14f5268eaba065d6792843aa4432bf1` |
| `semantic_off/warmup_replay.jsonl` | 1946579 | `9824608692df08eafc35c2589226cb46f619d6c4d49aef2efcec2c9f6af52eae` |
| `semantic_off/rss_samples.jsonl` | 173987 | `7633d62cfc4c543e6fa714bcd9dd3a85886bffe57ec124e118be39615f551d37` |

## 7. ON semantic replay

ON chạy same query bytes, query IDs, ordering, corpus/index và public route config,
chỉ đổi `experimental_search_v2=true`.

```text
ON_SEMANTIC_REPLAY=FAIL
RAW_BASELINE_INVOCATION_COUNT_REVIEW=PASS;1_PER_QUERY
ON_OFF_PRODUCTION_ORDER_EQUIVALENT=true
ON_OFF_PRODUCTION_RESULT_IDENTITY_EQUIVALENT=true
PRODUCTION_RESULT_FAMILY_SHA256=bcc170f8347ad218312c6b7dcbf17b2b342a858ad49301dc4cf9eb3d381fa6f2
```

ON artifacts:

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| `semantic_on/semantic_gate.json` | 1853 | `98e3c38cf091abe4a47fe1ca7fc537f18617897636e7cdff9d2538b40a1b6421` |
| `semantic_on/warmup_replay.jsonl` | 11812412 | `0f6a6a9b06791326eb7b5a49ff1d26782f78dd302d2408d4e770a354f38ff191` |
| `semantic_on/rss_samples.jsonl` | 171548 | `9ff0b0bfc30d2de1198e08aa35deaac5132740249faaa5e1c32201e6e34800ab` |

External orchestration-only harness:

```text
PATH=C:\Users\Admin\AppData\Local\Temp\aic_search_v2_phase2b_promotion_2937b91\promotion_measure.py
BYTES=45621
SHA256=ffb04d12dbecf53b32539a3f71cb291106966ff7f883310bbec35f8ca7d4905e
```

## 8. Phase1B / Phase1C / Phase2A real replay

```text
PHASE1B_REAL_REPLAY=FAIL;6_MISMATCHES
PHASE1C_REAL_REPLAY=FAIL;6_MISMATCHES
PHASE2A_REAL_REPLAY=FAIL;6_MISMATCHES
PHASE1B_CURRENT_YEAR_STRUCTURE_MISMATCH_COUNT=6
PHASE1C_CURRENT_YEAR_INTENT_MISMATCH_COUNT=6
PHASE2A_PLAN_VALIDATION_FAILURE_COUNT=0
PHASE2A_FROZEN_PLAN_MISMATCH_COUNT=6
PLAN_CAP_VIOLATION_COUNT=0
Q16_EXPECTED_CLUE_COUNT=3
Q16_ACTUAL_CLUE_COUNT=0
Q16_STATUS=raw_only
```

Runtime-generated envelopes đều self-valid theo current input bytes; failure là
không khớp frozen authorities, không phải validator crash/cap overflow.

## 9. Per-clue English bindings

Frozen authority vẫn đúng `41/41`: `19` Human-approved model candidates và `22`
exact Human overrides. Real route replay không chạm đủ 41 frozen identities.

```text
CURRENT_YEAR_ENGLISH_BINDINGS=FROZEN_41_OF_41;RUNTIME_EXACT_HITS_30;RUNTIME_FALLBACK_8;NOT_EMITTED_3
MODEL_APPROVED_BINDINGS=19
EXACT_OVERRIDE_BINDINGS=22
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=8
FULL_QUERY_ENGLISH_REUSED_PER_CLUE=false
VINAI_MODEL_LOAD_TRIGGERED=true
```

Expected promotion contract yêu cầu translator call count `0`; result `8` là
semantic gate failure. Translator snapshot vẫn exact/local-only; failure không do
model substitution.

## 10. Visual execution và usage accounting

Executed-call language routing vẫn đúng về cấu trúc: arm1/arm2 nhận English,
arm3 nhận exact current runtime clue VI. Tuy nhiên 8 arm1/arm2 bindings đến từ
fallback ngoài frozen Human-accepted set, vì vậy authoritative visual contract
không PASS.

```text
VISUAL_INPUT_ROUTING_STRUCTURAL_CHECK=PASS
VISUAL_INPUT_CONTRACT=FAIL
VISUAL_USAGE_ACCOUNTING_MISMATCH_COUNT=0
NATIVE_USAGE_ACCOUNTING_MISMATCH_COUNT=0
ACTUAL_VISUAL_NATIVE_CALLS=114
ARM1_CALLS=38
ARM2_CALLS=38
ARM3_CALLS=38
VISUAL_ATOMICITY_OBSERVED=true
```

## 11. OCR q17/q12 và resource accounting

```text
Q17_PHASE2A_OCR_AUTHORIZED=true
Q17_OCR_TOP_K=300
Q17_NATIVE_OCR_CALL_COUNT=1
Q17_ACTUAL_OCR_USAGE_CALL_COUNT=1
Q12_UNAUTHORIZED_OCR_CALL_COUNT=0
OCR_PLAN_NATIVE_ACCOUNTING=PASS
TOTAL_OCR_NATIVE_CALLS=7
TOTAL_OCR_USAGE_CALLS=7
OCR_ARTIFACT_COMPLETE=true
OCR_ARTIFACT_SHA256=afee009ca0b5c8014a1942025eda52101ab5e5bb88d1850285cbc836f92e0b24
OFFICIAL_VIDEO_N_LINEAGE_PRESERVED=true
```

q17 giữ `86` OCR evidence records, `86` unique official candidate identities và
`86` source occurrences. q15 chứng minh one-to-many: `201` evidence records trên
`190` candidate identities/source occurrences.

## 12. ASR behavior

```text
ASR_RUNTIME_IMPLEMENTED=false
ASR_RUNTIME_CALL_COUNT=0
ASR_REQUESTED_UNAVAILABLE_QUERY_COUNT=1
ASR_QUERY=query-p1-22-kis
ASR_STOP_REASONS=ASR_EXECUTION_UNAVAILABLE,ASR_REQUESTED_UNAVAILABLE
```

## 13. Candidate/evidence invariants

```text
CANONICAL_CANDIDATE_INVARIANTS=PASS
CANDIDATE_INVARIANT_FAILURE_COUNT=0
EVIDENCE_LINEAGE_FAILURE_COUNT=0
ONE_TO_MANY_EVIDENCE_PRESERVED=true
EARLY_MODALITY_INTERSECTION_USED=false
PHASE3_FUSION_IMPLEMENTED=false
PRODUCTION_ORDER_REPLACED_BY_SEARCHV2=false
```

Warm semantic replay descriptive totals:

| Metric | Value |
|---|---:|
| returned rows | 12180 |
| unique candidates | 10221 |
| evidence records | 12180 |
| canonical evidence bytes, summed per query | 9704952 |

Đây không phải accuracy benchmark và không tạo Recall/MRR/score gate mới.

## 14. Status và stop-reason accounting

```text
STATUS_COMPLETE_COUNT=23
STATUS_PARTIAL_COUNT=1
STATUS_RAW_ONLY_COUNT=1
STATUS_REFUSED_COUNT=0
STATUS_AUTHORITY_FAILURE_COUNT=0
FALSE_COMPLETE_COUNT=0
MISSING_REQUIRED_STOP_REASON_COUNT=0
TIMEOUT_COUNT=0
UNAVAILABLE_ASR_COUNT=1
```

q16 `raw_only` có `SOURCE_PLAN_RAW_ONLY`; q22 `partial` có hai exact ASR
unavailable reasons. Không có silent false-complete.

## 15. Descriptive route observations — không phải official performance

Semantic correctness processes gồm cold load và chỉ một 25-query pass, nên các
số sau không được dùng cho latency/RSS promotion:

| Process | Query count | median route ms | max route ms | peak RSS bytes | peak RSS MiB |
|---|---:|---:|---:|---:|---:|
| OFF semantic | 25 | 972.7741 | 91885.0198 | 4886708224 | 4660.328 |
| ON semantic | 25 | 2678.8080 | 20974.8469 | 7240663040 | 6905.234 |

ON diagnostic RSS bao gồm forbidden VinAI model load; nó không phải clean official
candidate measurement.

## 16. Official OFF/ON performance measurements

Gate order quy định chỉ chạy performance sau semantic PASS. Semantic FAIL nên
official measurement bị skip, không suy diễn số từ correctness process.

```text
OFF_SAMPLE_COUNT=0
OFF_P50_LATENCY_MS=NOT_RUN
OFF_P95_LATENCY_MS=NOT_RUN
OFF_MAX_LATENCY_MS=NOT_RUN
OFF_PEAK_RSS_BYTES=NOT_RUN
OFF_PEAK_RSS_MIB=NOT_RUN

ON_SAMPLE_COUNT=0
ON_SUCCESSFUL_SAMPLE_COUNT=0
ON_FAILED_SAMPLE_COUNT=0
ON_P50_LATENCY_MS=NOT_RUN
ON_P95_LATENCY_MS=NOT_RUN
ON_MAX_LATENCY_MS=NOT_RUN
ON_PEAK_RSS_BYTES=NOT_RUN
ON_PEAK_RSS_MIB=NOT_RUN

P95_LATENCY_CEILING_MS=2812
PEAK_RSS_CEILING_MIB=4891
ON_MINUS_OFF_P50_MS=NOT_EVALUATED
ON_MINUS_OFF_P95_MS=NOT_EVALUATED
ON_MINUS_OFF_PEAK_RSS_MIB=NOT_EVALUATED
LATENCY_PROMOTION_GATE=NOT_EVALUATED
RSS_PROMOTION_GATE=NOT_EVALUATED
OFF_MEASUREMENT_PROCESS_CLEAN=NOT_CREATED
ON_MEASUREMENT_PROCESS_CLEAN=NOT_CREATED
```

## 17. Native concurrency/resource stability

Separate exact-LF stress process chạy established K+3, multi-wave, release-once,
constructor/submit/cleanup failure và concurrent isolation cases.

```text
RESOURCE_STRESS_TESTS=PASS;11 passed in 1.06s
PHASE2B_NATIVE_MAX_IN_FLIGHT=4
MAX_WAITING_NATIVE_TASKS=0
MAX_OBSERVED_NATIVE_IN_FLIGHT=4
FINAL_NATIVE_IN_FLIGHT=0
UNBOUNDED_NATIVE_QUEUE_OBSERVED=false
CAPACITY_LEAK_OBSERVED=false
DOUBLE_RELEASE_OBSERVED=false
LATE_RESULT_COMMIT_COUNT=0
AUTO_RETRY_COUNT=0
K_PLUS_3_REFUSED_COUNT=3
MULTI_WAVE_NEWLY_ADMITTED_COUNT=2
MULTI_WAVE_THIRD_REFUSED=true
NATIVE_RESOURCE_STABILITY_GATE=PASS
```

Translator focused stress chứng minh một model initialization và tối đa một
concurrent inference; synthetic stress không chạy trong semantic route process.

```text
MAX_CONCURRENT_TRANSLATOR_INFERENCE=1
MODEL_INITIALIZATION_COUNT=1
TRANSLATOR_STRESS=PASS
```

## 18. Full backend, lint, format và diff

Default Windows cp1252 full run ban đầu có 2 UTF-8 decode failures trong
`test_aic_ocr_gate_labels.py`; targeted rerun `2/2` PASS với `PYTHONUTF8=1`.
Full clean exact-LF rerun dùng repo UTF-8 contract:

```text
FULL_BACKEND_TESTS=PASS
BACKEND_TEST_COUNT=1751 passed;7 skipped;407 subtests passed;1 warning
FULL_BACKEND_DURATION=128.25s
LINT=PASS;ruff check backend scripts pipelines tests
FORMAT_CHECK=PASS;266 files already formatted
DIFF_CHECK=PASS
```

`ruff check .` ngoài established tracked source scope tìm 38 lỗi lịch sử trong
`runs/**`; session không sửa các run artifacts đó. Established source scope khớp
review trước và PASS.

## 19. Frozen authority integrity

Exact SHA-256 được recompute từ `git cat-file blob HEAD:<path>` bytes:

| Authority | Git blob | Bytes | SHA-256 | Result |
|---|---|---:|---|---|
| Phase1B | `9f5ad66aba4af30fcbdee8604ba99d9a877fbd39` | 72930 | `bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11` | MATCH |
| Phase1C | `3cdb9f9585ca328d94c7828eb77856252daa89f4` | 102528 | `e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4` | MATCH |
| Phase2A | `c655c8bba771fe66d0b85ba201af9486353b15b6` | 68491 | `33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26` | MATCH |
| Phase0B | `b733127b8658f16cc9ab9b4014d5cb537ddab45c` | 27282 | `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0` | MATCH |
| q16 amendment | `f2b3dd1d17e991dd7b971ad4535692b8c01def4f` | 1384 | `eb3b328e39bab4fa84a301e20dd4a99721044c06aafa4f9c0f221da65faa386a` | MATCH |
| Per-Clue lock | `73a4ce6ec2fe3bb10e98b6b6b94f23b598898d8e` | 8278 | `f7ab35be3758465d7eec2561d3c9f92f234f2cd7ebdc607dbf5db08038a8eefa` | MATCH |
| Per-Clue freeze | `e83671d25453f68c0b6f882fc15cf777a72bf731` | 4824 | `43db27da19e7b928fcdf266bc8beaba1c947288565c033c44761804a152ba963` | MATCH |
| reviewed fixture | `be13ae1f8005c32dfa70c49a6b73dbe346e1c8d2` | 289674 | `a97708c0545295a0677fb9fde30f709d995e28c48c1dfc551e4508d97fa0c3b2` | MATCH |
| reviewed manifest | `1772d2d504d6f038b83cec984e685f3ec76cc502` | 24843 | `b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908` | MATCH |

```text
ALL_FROZEN_AUTHORITIES_UNCHANGED=true
CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL=P2
```

## 20. Primary safety

Canonical V2 before scan:

```text
PRIMARY_FINGERPRINT_SCHEMA=PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_SCAN_RACY_FILE_COUNT_BEFORE=0
PRIMARY_SCAN_RACY_FILE_COUNT_AFTER=0
PRIMARY_RECORD_COUNT_BEFORE=9216
PRIMARY_RECORD_COUNT_AFTER=9216
PRIMARY_SCAN_STABLE_BEFORE=true
PRIMARY_SCAN_STABLE_AFTER=true
```

Session chỉ đọc primary corpus/media qua validated junctions; tracked OCR
artifacts đã có sẵn ở exact isolated worktree base. Primary semantic
path/status/content identity không đổi.

## 21. Findings

### P1 — Phase0B benchmark source bytes không bind được frozen semantic authority

Root cause evidence: 6 query strings trong benchmark mất CRLF boundaries so với
Phase1B/1C source identity. Runtime đúng thiết kế hiện tại khi hash exact request
text; vì vậy plan digest đổi, q16 hard-stops và resolver phải fallback.

Impact:

- semantic promotion gate FAIL;
- current frozen `41/41` bindings không replay được qua real request payload;
- q16 Human-Locked three-event semantics không chạy;
- performance gate không được phép bắt đầu;
- runtime GO tiếp tục false.

Remediation/tuning bị cấm trong session này. Follow-up phải reconcile request
source bytes với frozen authority without manual translation invention, full-query
English reuse, changed corpus/model/ceilings, or Phase3 work; sau đó rerun toàn bộ
promotion từ exact base mới.

### P2 — checkout EOL hygiene

Historical bounded P2 giữ nguyên: hashed JSONL phải verify từ Git-object bytes hoặc
exact-LF checkout. Nó không phải root cause của benchmark-vs-semantic source drift
nêu trên.

```text
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=1
P2_COUNT=1
OPEN_FINDINGS=P1_PHASE0B_BENCHMARK_SOURCE_IDENTITY_INCOMPATIBLE_WITH_FROZEN_PHASE1B_1C_2A;P2_CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
```

## 22. Promotion verdict và runtime-GO governance

```text
SEMANTIC_REPLAY_PROMOTION_GATE=FAIL
OFF_CONTROL_REPLAY=PASS
LATENCY_PROMOTION_GATE=NOT_EVALUATED
RSS_PROMOTION_GATE=NOT_EVALUATED
NATIVE_RESOURCE_STABILITY_GATE=PASS
PROMOTION_ENVIRONMENT_COMPARABLE=true
PHASE_2B_PROMOTION_GATES_PASSED=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=FAILED
READY_FOR_PHASE_2B_RUNTIME_GO=false
RUNTIME_GO_STATE_AUTHORITY=NO_AUTOMATIC_GO_RULE;SEMANTIC_FAILURE_REQUIRES_FALSE
```

Không có authority cho phép semantic FAIL chuyển sang GO. Không có Human runtime-GO
decision mới trong session. Phase3 không được bắt đầu.

## 23. Next action

```text
CURRENT_ACTIVE_PHASE=PHASE_2B_PROMOTION_FINDINGS_REMEDIATION
NEXT_ACTION=REMEDIATE_PHASE_2B_PROMOTION_FINDINGS
PHASE3_START_AUTHORIZED=false
PRODUCTION_DEFAULTS_CHANGED=false
LEGACY_RANKING_CHANGED=false
SEARCH_V2_DEFAULT_ENABLED=false
PRODUCTION_CODE_CHANGED_BY_SESSION=false
TEST_CODE_CHANGED_BY_SESSION=false
PUSHED=false
MERGED=false
```
