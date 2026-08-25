# AIC Search V2 — Phase 0B Human Decision Sheet (HUMAN REVIEW COMPLETE)

Ngày chuẩn bị evidence: 2026-08-25

Measurement base: `ec4bdb940190ce4379674520b6b6106c381c6c65`

Original measurement manifest SHA-256 trước human review: `8755bb810eaa030af16735ab0cdc1877922ab78b106cb41f1a1ef10bc3b0c622`

Original canonical authority-core digest trước human review: `aa17a81c5d7af98908fb9428aa10aed2b59d308e3dafd34c5bd2b9686132bdde`

Human-reviewed manifest SHA-256: `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0`

Human-reviewed canonical authority-core digest: `be6c9e098ac321d492659c718571ddb72376db591577c35e0bcf00d59607fd6b`

Human đã phê duyệt chính xác P0B-D001..D025 và hai performance ceilings trong review brief ngày 2026-08-25. Tài liệu này ghi lại quyết định cuối cùng sau khi exact evidence được xác minh độc lập. Đây là `HUMAN_REVIEWED_AUTHORITY_CANDIDATE`, chưa phải Phase 0B Authority Lock.

## Evidence summary

- Exact-current semantic replays: 3 × 25; arm1/2/3/raw RRF/production order đều hash-match.
- Coverage: 75/75 warm query samples; 225/225 arm calls; 0 degraded/failure.
- Warm production: P50 `1356.393 ms`; P95 `2556.1643 ms`; max `3685.9931 ms`.
- Peak measured warm RSS: `4661489664 bytes` = `4445.543 MiB`.
- Cold q1: `98477.5023`, `30122.1542`, `30663.5836 ms`; semantic parity true.
- BLOCKER/P0/P1: `0/0/0`; P2: `CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL`.
- Authority status: `HUMAN_REVIEWED_AUTHORITY_CANDIDATE`; `PHASE0B_MEASUREMENT_AUTHORITY_PRESENT=false`; Phase 2B implementation và runtime GO vẫn false cho đến separate lock và các gate tiếp theo.

## P0B-D001 — Current-year eval package identity

- QUESTION: Approve hay modify current-year eval identity: benchmark blob/SHA, 25 records, 24 unique, preserved q8/q14 duplicate và frozen English companion?
- OPTIONS: `APPROVE_EXACT_IDENTITIES`; `MODIFY_WITH_NEW_PIN_AND_REMEASURE`; `REJECT`.
- RECOMMENDATION: `APPROVE_EXACT_IDENTITIES` vì runtime inputs được pin bằng Git blob + SHA-256 và coverage 25/25.
- EVIDENCE: benchmark blob `38c3f34...`, SHA-256 `615331ba...`; English blob `84f7ebc6...`, SHA-256 `20eee212...`; q8/q14 chạy riêng.
- RISK: Sửa/dedupe package sau lock làm semantic/latency authority không còn đúng.
- FINAL_DECISION=APPROVE_EXACT_IDENTITIES
- APPROVED_RULE=Pin exact benchmark/English Git blobs, SHA-256, 25-record order, 24 unique texts và giữ q8/q14 thành hai executions.
- HUMAN_STATUS=APPROVED

## P0B-D002 — Corpus/artifact identity set

- QUESTION: Approve hay modify 8 corpus files, 873 media files và model input identity set?
- OPTIONS: `APPROVE_TREE_AND_PER_FILE_HASHES`; `REQUIRE_ADDITIONAL_ARTIFACTS`; `MODIFY_AND_REMEASURE`; `REJECT`.
- RECOMMENDATION: `APPROVE_TREE_AND_PER_FILE_HASHES`; full manifest đã pin từng file và resolved path.
- EVIDENCE: corpus tree `aae11fce...`; media tree `637f32c8...`; full identity artifact `f603024b...`.
- RISK: Directory-name-only authority hoặc artifact drift có thể đổi ranking/load/RSS.
- FINAL_DECISION=APPROVE_TREE_AND_PER_FILE_HASHES
- APPROVED_RULE=Pin exact per-file/tree identities cho 8 corpus files, 873 consumed media files và hai model snapshots.
- HUMAN_STATUS=APPROVED

## P0B-D003 — Effective config authority

- QUESTION: Approve hay modify exact legacy config: three arms, pool 3000, returned 100, RRF k=3/top=100, arm3 mean chunking, production shot diversity, OCR/Search V2/ASR off?
- OPTIONS: `APPROVE_EXACT_CURRENT`; `MODIFY_AND_REMEASURE`; `REJECT`.
- RECOMMENDATION: `APPROVE_EXACT_CURRENT`; bất kỳ tuning nào là baseline khác.
- EVIDENCE: current service/routes at exact HEAD; semantic/prod hashes and 152 tests.
- RISK: Đổi một default làm cả semantic và performance evidence mất hiệu lực.
- FINAL_DECISION=APPROVE_EXACT_CURRENT
- APPROVED_RULE=Pin exact three-arm legacy config đã đo; Search V2, OCR và ASR execution vẫn off.
- HUMAN_STATUS=APPROVED

## P0B-D004 — Machine/software environment authority

- QUESTION: Approve máy/phần mềm hiện tại làm reference performance authority hay yêu cầu target machine khác?
- OPTIONS: `APPROVE_REFERENCE_MACHINE`; `REQUIRE_TARGET_MACHINE_REMEASUREMENT`; `REJECT_ENVIRONMENT`.
- RECOMMENDATION: `APPROVE_REFERENCE_MACHINE` cho candidate này, đồng thời áp dụng D024 để remeasure khi target machine đổi.
- EVIDENCE: Windows build 26200; Core Ultra 5 125H; 32 GiB-class RAM; exact package versions; CPU-only Torch.
- RISK: P95/RSS không portable tuyệt đối qua hardware, driver, OS, thread/runtime changes.
- FINAL_DECISION=APPROVE_REFERENCE_MACHINE
- APPROVED_RULE=Dùng exact Windows CPU-only environment làm reference performance environment, không coi là universal portable SLO.
- HUMAN_STATUS=APPROVED

## P0B-D005 — Raw-core semantic payload schema

- QUESTION: Approve schema raw family gồm `query_id`, `query_ordinal`, `rank`, `video_id`, `frame_idx`, loại timing/RSS/metadata?
- OPTIONS: `APPROVE_MINIMAL_SCHEMA`; `ADD_SEMANTIC_FIELD_AND_REHASH`; `REJECT`.
- RECOMMENDATION: `APPROVE_MINIMAL_SCHEMA`; đây là identity/rank tối thiểu đủ chứng minh deterministic output.
- EVIDENCE: cả arm1/2/3/raw RRF match qua 3 passes và warm-up.
- RISK: Thêm volatile fields tạo false mismatch; thiếu identity/rank không chứng minh ranking.
- FINAL_DECISION=APPROVE_MINIMAL_SCHEMA
- APPROVED_RULE=Raw semantic family chỉ hash query identity/order, rank, video_id và frame_idx.
- HUMAN_STATUS=APPROVED

## P0B-D006 — Production-order payload schema

- QUESTION: Approve cùng minimal schema riêng cho final production ordering?
- OPTIONS: `APPROVE_SEPARATE_PRODUCTION_HASH`; `MERGE_WITH_RAW_NOT_RECOMMENDED`; `MODIFY_AND_REHASH`; `REJECT`.
- RECOMMENDATION: `APPROVE_SEPARATE_PRODUCTION_HASH`.
- EVIDENCE: production khác raw ở 23/25 queries và 1607/2500 positions; production hash `f61a3a6c...`.
- RISK: Dùng raw hash thay production hash che mất decorator-order drift.
- FINAL_DECISION=APPROVE_SEPARATE_PRODUCTION_HASH
- APPROVED_RULE=Production order phải có exact hash riêng, không được thay bằng raw RRF hash.
- HUMAN_STATUS=APPROVED

## P0B-D007 — Replay count/protocol

- QUESTION: Ba measured semantic replays × 25, cộng warm-up parity, có đủ để lock candidate?
- OPTIONS: `APPROVE_3_REPLAYS`; `REQUIRE_MORE_REPLAYS`; `MODIFY_PROTOCOL_AND_RERUN`; `REJECT`.
- RECOMMENDATION: `APPROVE_3_REPLAYS` cho deterministic gate này.
- EVIDENCE: 5/5 families match ở tất cả passes; independent recompute PASS.
- RISK: Quá ít replay có thể bỏ sót nondeterminism hiếm; thêm replay tăng chi phí nhưng không đổi schema.
- FINAL_DECISION=APPROVE_3_REPLAYS
- APPROVED_RULE=Ba measured replays × 25 và matching warm-up semantic families là protocol được duyệt.
- HUMAN_STATUS=APPROVED

## P0B-D008 — Cold definition/protocol

- QUESTION: Approve cold = fresh process trước runtime/model/corpus/process caches, không clear OS page cache?
- OPTIONS: `APPROVE_PROCESS_COLD`; `REQUIRE_SYSTEM_CACHE_COLD`; `DROP_COLD_AUTHORITY`; `REJECT`.
- RECOMMENDATION: `APPROVE_PROCESS_COLD` và luôn gắn nhãn process-cold.
- EVIDENCE: ba process độc lập, q1, exact one route call/trial; durations/RSS/semantic parity recorded.
- RISK: Nhầm process-cold với disk/system-cold dẫn đến ceiling/operator expectation sai.
- FINAL_DECISION=APPROVE_PROCESS_COLD
- APPROVED_RULE=Cold là fresh process trước runtime/model/corpus/process caches, không clear OS page cache.
- HUMAN_STATUS=APPROVED

## P0B-D009 — Warm-up definition

- QUESTION: Approve đúng một complete 25-query pass trong cùng process làm warm-up?
- OPTIONS: `APPROVE_ONE_COMPLETE_PASS`; `REQUIRE_FIXED_EXTRA_WARMUP`; `MODIFY_AND_RERUN`; `REJECT`.
- RECOMMENDATION: `APPROVE_ONE_COMPLETE_PASS`; nó deterministic, đơn giản và đã pin.
- EVIDENCE: after-warmup RSS point; warm-up semantic hashes khớp measured.
- RISK: Warm-up khác làm latency/RSS distribution không so sánh được.
- FINAL_DECISION=APPROVE_ONE_COMPLETE_PASS
- APPROVED_RULE=Warm-up là đúng một complete 25-query pass theo frozen order trong cùng process.
- HUMAN_STATUS=APPROVED

## P0B-D010 — Warm sample count

- QUESTION: Approve 75 warm production samples (3 × 25) cho current baseline?
- OPTIONS: `APPROVE_75`; `REQUIRE_125_OR_MORE`; `MODIFY_QUERY_MIX_AND_RERUN`; `REJECT`.
- RECOMMENDATION: `APPROVE_75` cho Phase 0B candidate; Phase 2B promotion có thể yêu cầu sample count cao hơn nếu human chọn.
- EVIDENCE: frozen balanced current-year package, 25 IDs mỗi pass, không missing sample.
- RISK: Tail estimate từ 75 samples vẫn nhạy với machine noise.
- FINAL_DECISION=APPROVE_75
- APPROVED_RULE=Warm gate evidence dùng 75 production samples từ 3 × 25 measured passes.
- HUMAN_STATUS=APPROVED

## P0B-D011 — Percentile convention

- QUESTION: Approve nearest-rank P50/P95, không interpolation?
- OPTIONS: `APPROVE_NEAREST_RANK`; `USE_ANOTHER_PINNED_CONVENTION_AND_RECOMPUTE`; `REJECT`.
- RECOMMENDATION: `APPROVE_NEAREST_RANK`.
- EVIDENCE: P50 là rank 38/75 = `1356.393 ms`; P95 là rank 72/75 = `2556.1643 ms`.
- RISK: So sánh percentile từ convention khác có thể tạo false pass/fail gần ceiling.
- FINAL_DECISION=APPROVE_NEAREST_RANK
- APPROVED_RULE=P50/P95 dùng nearest-rank, không interpolation.
- HUMAN_STATUS=APPROVED

## P0B-D012 — RSS process scope/method

- QUESTION: Approve RSS của exact route/harness PID qua `psutil.Process(pid).memory_info().rss`?
- OPTIONS: `APPROVE_PROCESS_RSS`; `REQUIRE_PROCESS_TREE_RSS`; `REQUIRE_OS_WORKING_SET_CROSSCHECK`; `REJECT`.
- RECOMMENDATION: `APPROVE_PROCESS_RSS`; process chứa models/corpora/route và không spawn retrieval workers.
- EVIDENCE: milestone RSS + sampled peak trong cùng PID.
- RISK: Future worker/process architecture phải re-define scope và remeasure.
- FINAL_DECISION=APPROVE_PROCESS_RSS
- APPROVED_RULE=RSS đo trên exact route/harness PID bằng psutil.Process(pid).memory_info().rss.
- HUMAN_STATUS=APPROVED

## P0B-D013 — RSS sampling interval

- QUESTION: Approve fixed 50 ms interval?
- OPTIONS: `APPROVE_50_MS`; `REQUIRE_FASTER_INTERVAL`; `REQUIRE_PROFILER`; `REJECT`.
- RECOMMENDATION: `APPROVE_50_MS` cho baseline; 1766 measured samples và không vượt authority max interval 100 ms.
- EVIDENCE: raw RSS JSONL + exact sample counts.
- RISK: Peak ngắn hơn interval có thể bị miss; faster sampling có overhead.
- FINAL_DECISION=APPROVE_50_MS
- APPROVED_RULE=Process RSS được sample ở fixed interval 50 ms.
- HUMAN_STATUS=APPROVED

## P0B-D014 — Accept measured P50/P95 as reproducible evidence

- QUESTION: Accept P50 `1356.393 ms` và P95 `2556.1643 ms` làm exact-current reproducible evidence?
- OPTIONS: `ACCEPT_EVIDENCE`; `REQUIRE_REMEASUREMENT`; `REJECT_EVIDENCE`.
- RECOMMENDATION: `ACCEPT_EVIDENCE`, nhưng không đồng nghĩa duyệt ceiling.
- EVIDENCE: 75 samples, 0 failure, frozen protocol, semantic parity, independent verifier.
- RISK: Acceptance bị hiểu nhầm thành performance budget approval.
- FINAL_DECISION=ACCEPT_EVIDENCE
- APPROVED_RULE=Accept exact-current P50/P95 làm reproducible measured evidence, tách biệt human policy ceilings.
- HUMAN_STATUS=APPROVED

## P0B-D015 — Accept peak RSS as reproducible evidence

- QUESTION: Accept peak `4661489664 bytes` (`4445.543 MiB`) làm exact-current evidence?
- OPTIONS: `ACCEPT_EVIDENCE`; `REQUIRE_RSS_RERUN`; `REJECT_EVIDENCE`.
- RECOMMENDATION: `ACCEPT_EVIDENCE`, subject to D012/D013/D024.
- EVIDENCE: same PID, 50 ms, startup/load/warm-up/measured milestones, raw samples.
- RISK: Field name `MB` có thể gây nhầm decimal MB và MiB; human lock phải pin unit.
- FINAL_DECISION=ACCEPT_EVIDENCE
- APPROVED_RULE=Accept exact-current peak process RSS làm reproducible measured evidence, tách biệt human policy ceiling.
- HUMAN_STATUS=APPROVED

## P0B-D016 — P95_LATENCY_CEILING_MS

- QUESTION: Chọn human-approved warm production P95 ceiling nào?
- OPTIONS: `2557_MS_OBSERVED_ROUNDED`; `2684_MS_PLUS_5_PERCENT`; `2812_MS_PLUS_10_PERCENT`; `3068_MS_PLUS_20_PERCENT`; `CUSTOM`; `UNRESOLVED`.
- HUMAN_POLICY: Human đã chọn chính xác `2812 ms` cho exact reference environment; không làm tròn lại, thay thế hoặc tự động nới ceiling.
- EVIDENCE: measured P95 `2556.1643 ms`.
- RISK: Ceiling quá sát gây false fail do noise; quá rộng che regression.
- FINAL_DECISION=CUSTOM_2812_MS_HUMAN_APPROVED
- APPROVED_RULE=Warm production P95 ceiling là đúng 2812 ms trên exact reference environment; không tự động nới ceiling.
- MEASURED_P95_MS=2556.1643
- P95_LATENCY_CEILING_MS=2812
- LATENCY_HEADROOM_MS=255.8357
- LATENCY_HEADROOM_PERCENT≈10.01%
- HUMAN_STATUS=APPROVED

| Option | Ceiling ms | Headroom vs measured P95 | Ưu điểm | Rủi ro |
|---|---:|---:|---|---|
| Observed rounded | 2557 | 0.03% | strict | gần như không có noise margin |
| +5% | 2684 | 5.00% | ít headroom | nhạy với machine variation |
| +10% | 2812 | 10.01% | moderate candidate | có thể chấp nhận regression nhỏ |
| +20% | 3068 | 20.02% | robust hơn với noise | gate lỏng hơn |

## P0B-D017 — PEAK_RSS_CEILING_MIB

- QUESTION: Chọn human-approved peak RSS ceiling nào và pin unit nào?
- OPTIONS: `4446_MIB_OBSERVED_ROUNDED`; `4668_MIB_PLUS_5_PERCENT`; `4891_MIB_PLUS_10_PERCENT`; `5335_MIB_PLUS_20_PERCENT`; `CUSTOM`; `UNRESOLVED`.
- HUMAN_POLICY: Human đã chọn chính xác `4891 MiB` và pin unit `MiB`; không dùng decimal MB, thay thế hoặc tự động nới ceiling.
- EVIDENCE: measured peak `4661489664 bytes` = `4445.543 MiB`.
- RISK: Unit ambiguity hoặc headroom quá rộng/sát làm gate sai.
- FINAL_DECISION=CUSTOM_4891_MIB_HUMAN_APPROVED
- APPROVED_RULE=Peak process RSS ceiling là đúng 4891 MiB = 5128585216 bytes; không dùng decimal MB và không tự động nới ceiling.
- MEASURED_PEAK_RSS_BYTES=4661489664
- MEASURED_PEAK_RSS_MIB=4445.543
- PEAK_RSS_CEILING_MIB=4891
- PEAK_RSS_CEILING_BYTES=5128585216
- PEAK_RSS_CEILING_UNIT=MiB
- RSS_HEADROOM_MIB=445.457
- RSS_HEADROOM_PERCENT≈10.02%
- HUMAN_STATUS=APPROVED

| Option | Ceiling MiB | Ceiling bytes tương đương | Headroom | Ưu điểm | Rủi ro |
|---|---:|---:|---:|---|---|
| Observed rounded | 4446 | 4661968896 | 0.01% | strict | gần như không có allocator/noise margin |
| +5% | 4668 | 4894740480 | 5.00% | ít headroom | nhạy portability |
| +10% | 4891 | 5128585216 | 10.02% | moderate candidate | cho phép tăng memory nhỏ |
| +20% | 5335 | 5594152960 | 20.01% | robust hơn | gate lỏng hơn |

## P0B-D018 — Separate cold-start ceiling

- QUESTION: Có cần cold-start ceiling riêng không?
- OPTIONS: `YES_SEPARATE_CEILING`; `REFERENCE_ONLY_NO_GATE`; `NO_COLD_REQUIREMENT`.
- RECOMMENDATION: `REFERENCE_ONLY_NO_GATE` cho Phase 2B implementation; chỉ tạo ceiling riêng nếu operator startup SLO là requirement thật.
- EVIDENCE: cold trials 30.1–98.5 s, semantic stable nhưng process/network/cache conditions biến thiên.
- RISK: Gộp cold vào warm P95 làm gate không diễn giải được; bỏ cold hoàn toàn có thể che startup UX issue.
- FINAL_DECISION=REFERENCE_ONLY_NO_GATE
- APPROVED_RULE=Cold timings là reference/diagnostic evidence, không phải warm promotion gate.
- HUMAN_STATUS=APPROVED

## P0B-D019 — OCR incremental measurement timing

- QUESTION: OCR incremental cost phải đo trước Phase 2B implementation hay chỉ trước OCR-enabled runtime GO?
- OPTIONS: `BEFORE_IMPLEMENTATION`; `BEFORE_OCR_ENABLED_GO`; `NOT_REQUIRED_IF_OCR_REMAINS_OFF`.
- RECOMMENDATION: `BEFORE_OCR_ENABLED_GO`; không block adapter implementation nếu OCR vẫn off, nhưng bắt buộc trước mọi OCR-enabled promotion.
- EVIDENCE: Phase 0B exact baseline OCR off; `OCR_INCREMENTAL_RUNTIME_COST=NOT_MEASURED`.
- RISK: Bật OCR mà chưa đo có thể vi phạm latency/RSS ceilings.
- FINAL_DECISION=BEFORE_OCR_ENABLED_GO
- APPROVED_RULE=Phải có OCR incremental latency/RSS evidence trước OCR-enabled GO; không block adapter implementation khi OCR vẫn off.
- HUMAN_STATUS=APPROVED

## P0B-D020 — Phase 2B implementation after measurement lock

- QUESTION: Sau khi human lock Phase 0B, Phase 2B implementation có được bắt đầu dưới flags không?
- OPTIONS: `YES_AFTER_EXPLICIT_LOCK`; `NO_REQUIRE_ADDITIONAL_AUTHORITY`; `REJECT_PHASE2B_IMPLEMENTATION`.
- RECOMMENDATION: `YES_AFTER_EXPLICIT_LOCK`, chỉ sau D001..D025/ceilings được chốt và session riêng tạo lock.
- EVIDENCE: Phase 2A verified; Phase 0B candidate complete/reproducible.
- RISK: Bắt đầu trước lock khiến implementation target/budgets trôi.
- FINAL_DECISION=YES_AFTER_EXPLICIT_LOCK
- APPROVED_RULE=Chỉ được bắt đầu Phase 2B implementation sau separate explicit Phase 0B human authority lock.
- HUMAN_STATUS=APPROVED

## P0B-D021 — Phase 2B runtime GO prerequisites

- QUESTION: Chốt prerequisites nào trước runtime GO?
- OPTIONS: `FULL_GATE_SET`; `CUSTOM_GATE_SET`; `REJECT_RUNTIME_GO`.
- RECOMMENDATION: `FULL_GATE_SET`: implementation complete; flags/fail-closed; independent review; semantic no-regression; quality/call/candidate bounds; P95/RSS under approved ceilings; OCR/ASR channel evidence nếu enabled; exact-head CI.
- EVIDENCE: Phase 2A plan tách implementation permission khỏi runtime promotion.
- RISK: Thiếu một gate có thể promote nondeterministic, degraded hoặc unbounded runtime.
- FINAL_DECISION=FULL_GATE_SET
- APPROVED_RULE=Runtime GO phải pass toàn bộ implementation, review, fail-closed, semantic, coverage, bounds, provenance, P95/RSS và enabled-channel gates.
- HUMAN_STATUS=APPROVED

## P0B-D022 — Re-measurement invalidation conditions

- QUESTION: Thay đổi nào bắt buộc remeasure?
- OPTIONS: `STRICT_IDENTITY_INVALIDATION`; `MATERIAL_CHANGE_ONLY`; `CUSTOM`.
- RECOMMENDATION: `STRICT_IDENTITY_INVALIDATION` cho code/query/config/model/corpus/runtime dependencies; machine-only change theo D024.
- EVIDENCE: authority được pin bằng exact bytes/hashes và effective defaults.
- RISK: Quy tắc lỏng cho phép dùng stale performance/semantic evidence.
- FINAL_DECISION=STRICT_IDENTITY_INVALIDATION
- APPROVED_RULE=Mọi consumed code/query/config/model/corpus/metadata/dependency/measured-runtime identity drift đều invalidate stale authority.
- HUMAN_STATUS=APPROVED

## P0B-D023 — Corpus-change invalidation rule

- QUESTION: Bất kỳ consumed corpus/media artifact hash drift nào có invalidate authority không?
- OPTIONS: `ANY_CONSUMED_FILE_DRIFT_INVALIDATES`; `FEATURES_ROWS_ONLY`; `CUSTOM`.
- RECOMMENDATION: `ANY_CONSUMED_FILE_DRIFT_INVALIDATES`; media metadata tham gia production decoration.
- EVIDENCE: 8 corpus + 873 media per-file identities và tree digests.
- RISK: Bỏ qua metadata/object drift có thể đổi ranking, response work hoặc memory.
- FINAL_DECISION=ANY_CONSUMED_FILE_DRIFT_INVALIDATES
- APPROVED_RULE=Bất kỳ consumed corpus/object/integrity/media-metadata file hash drift nào cũng bắt buộc remeasure/review.
- HUMAN_STATUS=APPROVED

## P0B-D024 — Machine-change portability policy

- QUESTION: Authority được dùng thế nào trên machine/software khác?
- OPTIONS: `SEMANTIC_REPLAY_PLUS_PERFORMANCE_REMEASURE`; `FULL_REMEASURE`; `PORTABLE_WITHOUT_REMEASURE_NOT_RECOMMENDED`.
- RECOMMENDATION: `SEMANTIC_REPLAY_PLUS_PERFORMANCE_REMEASURE`; nếu core software/model/corpus đổi thì áp dụng full invalidation D022.
- EVIDENCE: semantic hashes deterministic trên machine hiện tại; P95/RSS chịu hardware/runtime noise.
- RISK: Reuse ceiling evidence không remeasure có thể sai trên target machine.
- FINAL_DECISION=SEMANTIC_REPLAY_PLUS_PERFORMANCE_REMEASURE
- APPROVED_RULE=Machine/software environment khác phải replay semantic hashes và remeasure latency/RSS; identity khác còn áp dụng D022.
- HUMAN_STATUS=APPROVED

## P0B-D025 — Measurement authority freeze/lock authorization

- QUESTION: Có authorize freeze/lock exact Phase 0B candidate bytes ngay bây giờ không?
- OPTIONS: `AUTHORIZE_AFTER_ALL_DECISIONS_COMPLETE`; `REQUIRE_REMEDIATION`; `REJECT`.
- HUMAN_POLICY: `AUTHORIZE_AFTER_ALL_DECISIONS_COMPLETE`; D001..D024 và ceilings hiện đã complete nên separate exact-byte freeze được authorize, nhưng review commit hiện tại chưa phải lock.
- EVIDENCE: candidate manifest/report/packet complete; authority status vẫn `HUMAN_REVIEW_PENDING`.
- RISK: Lock trước human decisions tự biến recommendation thành authority.
- FINAL_DECISION=AUTHORIZE_AFTER_ALL_DECISIONS_COMPLETE
- APPROVED_RULE=Authorize separate exact-byte freeze sau khi đủ 25 decisions; review commit hiện tại chưa phải authority lock.
- HUMAN_STATUS=APPROVED

## Human-approved decision record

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
P95_LATENCY_CEILING_MS=2812
PEAK_RSS_CEILING_MIB=4891
PEAK_RSS_CEILING_BYTES=5128585216
PEAK_RSS_CEILING_UNIT=MiB
HUMAN_REVIEW_SOURCE=EXACT_POLICY_IN_PHASE0B_REVIEW_BRIEF
HUMAN_REVIEW_DATE=2026-08-25
```

`D001_D025_REVIEW_COMPLETE=true`; `PHASE0B_HUMAN_APPROVAL_COMPLETE=true`; `READY_FOR_PHASE0B_AUTHORITY_FREEZE=true`. Exact candidate bytes vẫn phải được freeze/lock trong session riêng, vì vậy `PHASE0B_MEASUREMENT_AUTHORITY_PRESENT=false`, `READY_FOR_PHASE_2B=false` và `READY_FOR_PHASE_2B_RUNTIME_GO=false`.
