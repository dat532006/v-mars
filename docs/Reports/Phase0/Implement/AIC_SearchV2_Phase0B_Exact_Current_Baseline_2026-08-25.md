# AIC Search V2 — Phase 0B Exact-Current Baseline

Ngày: 2026-08-25

Checkpoint: `ec4bdb940190ce4379674520b6b6106c381c6c65`

Verdict đo: `COMPLETE_AND_REPRODUCIBLE`

Authority: `HUMAN_REVIEWED_AUTHORITY_CANDIDATE`, chưa human-lock.

## Exact-current state

Đây là measurement-only baseline của legacy path tại exact Phase 2A independent-review checkpoint. Nó đo ba full-query arms hiện tại, raw RRF và exact production ordering/decorators. Nó không chạy Phase 2A per-clue plans, không triển khai Phase 2B, không bật Search V2 runtime wiring, OCR hoặc ASR.

Measured path cho mỗi query:

1. `backend.api.aic_routes.aic_search` nhận frozen Vietnamese + frozen English, ba arms, `k=3`, `top=100`, OCR off.
2. Route gọi đúng một `AicSearchService.search`; service chạy arm1, arm2, arm3 và raw `rrf_detailed`.
3. Route áp dụng production `diversify_by_shot`, center suggestions và response decoration, rồi trả final ordered list.
4. External harness thu raw arm/RRF từ return value của cùng service invocation và final order từ route response. Không có lần retrieval thứ hai.

Q16 có source type TRAKE nhưng full-query control cố ý dùng KIS-like single-frame three-arm path cho đủ 25 rows, đúng current raw baseline. Task-aware TRAKE là path khác và không được trộn vào authority này.

## Measurement protocol

| Thành phần | Protocol đã dùng |
|---|---|
| Clock | `time.perf_counter_ns` |
| Cold | 3 process mới tuần tự; q1 sentinel; chưa import runtime/load service/model/corpus/index; không clear OS cache |
| Warm-up | đúng 1 pass hoàn chỉnh × 25 query, frozen order |
| Warm measurement | 3 pass × 25 query = 75 production samples trong cùng process |
| Percentile | nearest-rank; không interpolate |
| Duration boundary | trước route invocation đến final ordered/decorated response |
| Retry | không retry; không loại sample |
| RSS | exact route process; `psutil.Process(pid).memory_info().rss`; 50 ms |
| Semantic replay | 3 measured passes; arm1/2/3/raw RRF/production order |

External harness `phase0b_measure.py` có SHA-256 `ce2646e3a0aef75258a68dee850401882ae0956cc441afe40a802cf80cd55f7b`; nó chỉ orchestration/timing/RSS/serialization/artifact-writing. Exact commands và path nằm trong authority packet và manifest candidate.

## Current query authority

| Input | Identity |
|---|---|
| Query package | `data/eval/benchmark_r1.jsonl` |
| Git blob | `38c3f34aaaf9c29ca5a53dee8e21ed2b84df3e75` |
| SHA-256 | `615331ba50d3172ab6a029141441a15bb4c5ba33b7733390b67a285cdb425563` |
| Count | 25 records / 24 unique query texts |
| Duplicate | q8 và q14 được giữ riêng, không dedupe |
| English companion | `data/eval/queries_p1_vi2en_vinai.jsonl`; blob `84f7ebc6cca59a86d46aa14fb270227a404c6f69`; SHA-256 `20eee212d55df3d968030eb17fcffa724051093dedbd452fe687062d0170245f` |
| Manifest | `data/eval/manifest_r1.jsonl`; blob `0a2835d8b3789ffef068f436dd9ca1b6c448e8f6`; SHA-256 `c71815c61b068fa8873c446f96c7fe080ca895ee9d9280d1b116ef74e0141367` |

Manifest seals upstream package 25 files / SHA-256 `eb6c364e1292a988b4d77df13f052277abbaaffcbf10523bde51db5243c88069`. Upstream physical package không có trong pinned checkout và không được runtime tiêu thụ; benchmark + companion ở trên là consumed query inputs.

`manifest_r1.jsonl` có dual EOL identity được full input artifact pin rõ: exact measurement-checkout CRLF bytes là `10917 bytes`, SHA-256 `c71815c61b068fa8873c446f96c7fe080ca895ee9d9280d1b116ef74e0141367`; exact Git blob `0a2835d8...` là `10892 bytes`, SHA-256 `5ea16026071764c7856b130d81a6d7f9be63618b0f467f6b454d84add22ee0eb`. File này `runtime_consumed=false`; difference là known EOL-hygiene P2, không phải drift của benchmark/English authorities đã dùng.

## Corpus, model và artifact identities

Arm1 dùng CLIP corpus 177321 rows, dim 512; features SHA-256 `b906a7ecf47c42ca3fb725bde5b4dfdc2f6d79140e90ba102c639c2fb17fb933`, rows `debaed2ab0c2d30e2b59dee63bd9bc6a9d9373946ac1f17b711026dbf2170f4c`, object index `67d17af839460bd75ff82e2ac879c3e11f05ab970ad84eea5d9940007feb28d5`.

Arm2/3 dùng SO400M reshot corpus 177321 rows, dim 1152; features SHA-256 `34c698e0ed4f9eb8374bd305a984e4661d6778134fe7e153d325c4cfcac9686f`, rows `0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532`.

Tổng 8 corpus files là `1238094371 bytes`, tree digest `aae11fceaffb905cc8faa6e8cb24502d4f8e595739ce232f8cbe41bbf541aa37`. Production route đọc 873 media-metadata files, tree digest `637f32c8a79cb156d87d545cef8f23ba37e2f5a84dccbd116b540bd92941fcb5`. Exact từng-file identity nằm trong `runs/search_v2_phase0b/20260825T1007_ec4bdb9/input_identity_manifest.json`, SHA-256 `f603024b033aca77b905a55116b39b525c537b63d7500b5aa8cb01dc89481f46`.

| Model | Revision | Snapshot tree digest | Weight SHA-256 |
|---|---|---|---|
| `ViT-B-32-quickgelu/openai` | `a6f597a30f7b82c51704746581f9a4e41421e878` | `7b48330d9998011b967fe9cdb690e2e2d540946ad5ef21c06694543c16f37ec9` | `e6d1bd7789aa45192b3bf90570a789b478bae1b74ebcce7eddd908e83a2b7c31` |
| `google/siglip2-so400m-patch14-384` | `e8e487298228002f3d8a82e0cd5c8ea9c567f57f` | `591e37a1150eeecb86c04de073d65c89534b60b980fc7f6abd5805c228f8d00b` | `9f4f4a49f908ef0c979bce8ff5a5c0e88882dc6c5dc4304387cbbd152558e2c2` |

Environment: Windows 11 build 26200; Intel Core Ultra 5 125H, 14/18 cores; `33945935872 bytes` RAM; Python 3.14.2; NumPy 2.4.5; Torch 2.12.0 CPU; OpenCLIP 3.3.0; Transformers 5.14.1. GPU là Intel Arc nhưng Torch CUDA unavailable, nên VRAM không có authority.

## Raw-core replay

Semantic schema cho mỗi family chỉ gồm query identity/order, rank, `video_id`, `frame_idx`; latency/RSS/metadata loại khỏi hash.

| Family | Canonical SHA-256 | Passes | 25/25 | Kết quả |
|---|---|---:|---:|---|
| arm1 | `3ea3b6210f2bec55716667162840e5fea25a850328ebb082952d464a8239f8c5` | 3 | yes | MATCH |
| arm2 | `ee5bc3cf9bbd1de17417ce0f61d57ce47d23110656ed7684317bf08512756f9b` | 3 | yes | MATCH |
| arm3 | `b4bcd7beb02e82bf918f3a8a42406165a2c7a0e9b9dbb2edd04eabccdb863f7b` | 3 | yes | MATCH |
| raw RRF | `5f976eb8fd6a2ef43eb22f9d60625d80b7e6eeb943dc5fb5a29bb9bbff7777a4` | 3 | yes | MATCH |

Warm-up semantic payload cũng khớp ba measured passes. Không có nondeterminism.

## Production-order replay

| Family | Canonical SHA-256 | Passes | 25/25 | Kết quả |
|---|---|---:|---:|---|
| Exact production order | `f61a3a6cc04908d1fbef32e613144e639abcacbe0fefe9f6b128e05cc675b711` | 3 | yes | MATCH |

Verifier riêng recompute canonical hashes và gọi chính current `diversify_by_shot` trên raw RRF artifacts: PASS 25/25. Production order khác raw RRF ở 23 queries và 1607/2500 positions; chỉ q4 và q18 giữ nguyên. Vì thế raw RRF là raw-core evidence, không phải production result.

## Semantic reproducibility

- Semantic replay count: 3 measured passes.
- Query coverage: 25/25 trong từng pass; q8/q14 vẫn là hai executions.
- Expected measured arm calls: 225; success: 225; failure: 0.
- Degraded queries: 0.
- Warm-up-to-measured parity: true.
- Independent artifact hash verifier: PASS.
- Relevant current tests: `152 passed in 49.17s`.

## Cold-start results

Cold là process-cold, không phải system-cache-cold. OS page cache không bị xóa và không có thao tác giả lập cold.

| Trial | Sentinel | Production ms | Peak RSS bytes | Arms | Degraded | Semantic parity |
|---:|---|---:|---:|---|---:|---|
| 1 | q1 | 98477.5023 | 4647276544 | 3/3 OK | 0 | MATCH |
| 2 | q1 | 30122.1542 | 4656693248 | 3/3 OK | 0 | MATCH |
| 3 | q1 | 30663.5836 | 4658151424 | 3/3 OK | 0 | MATCH |

Biến thiên cold lớn; library cũng phát warning về unauthenticated HF Hub resolution. Vì protocol chỉ định process-cold, số cold được báo riêng và không dùng để suy luận warm P95/ceiling.

## Warm latency results

| Metric | Value |
|---|---:|
| Samples | 75 |
| Min | 900.8568 ms |
| P50 / median | 1356.3930 ms |
| P95 | 2556.1643 ms |
| Max | 3685.9931 ms |

P50/P95 dùng nearest-rank trên cả 75 production-route durations. Không sample nào bị bỏ.

## Per-arm results

Per-arm elapsed là exact `ArmResult.elapsed_s` được current service đo quanh arm execution; các số này authoritative cho arm layer, không thay production duration.

| Arm | Min ms | P50 ms | P95 ms | Max ms |
|---|---:|---:|---:|---:|
| arm1 | 72.0190 | 97.1915 | 161.3848 | 364.4083 |
| arm2 | 336.9658 | 400.5044 | 626.5372 | 1929.9388 |
| arm3 | 362.3090 | 775.6802 | 1717.1397 | 2823.0551 |

Arm3 là thành phần tail lớn nhất ở phần lớn slow samples. Không có Phase 2B tuning nào được thử.

## RSS results

| Milestone | RSS bytes | MiB |
|---|---:|---:|
| Before runtime import/load | 28639232 | 27.312 |
| After first complete route/load | 4629774336 | 4415.297 |
| After exact warm-up | 4649451520 | 4434.062 |
| After measured run | 4650479616 | 4435.043 |
| Peak measured warm | 4661489664 | 4445.543 |

RSS sampler chạy mỗi 50 ms trên cùng PID; 1766 samples thuộc measured passes, 2772 samples toàn process. Measured peak vẫn là observation `4661489664 bytes` (`4445.543 MiB`); human policy ceiling riêng biệt là đúng `4891 MiB` = `5128585216 bytes`. Report chỉ dùng MiB (`bytes / 1048576`), không dùng decimal MB. GPU memory không authoritative vì runtime CPU-only.

## Candidate-count distributions

| Family | Min | Median | Max |
|---|---:|---:|---:|
| arm1 | 100 | 100 | 100 |
| arm2 | 100 | 100 | 100 |
| arm3 | 100 | 100 | 100 |
| raw RRF | 100 | 100 | 100 |
| production order | 100 | 100 | 100 |

Candidate pool nội bộ là 3000/arm; bảng trên là returned ranked list length, đúng quantity được semantic replay và production response tiêu thụ.

## Tail-query table

| Rank tail | Pass | Query | Production ms | Status |
|---:|---|---|---:|---|
| 1 | measured 3 | `query-p1-17-qa` | 3685.9931 | OK |
| 2 | measured 3 | `query-p1-22-kis` | 2734.4024 | OK |
| 3 | measured 2 | `query-p1-20-kis` | 2651.7421 | OK |
| 4 | measured 3 | `query-p1-18-kis` | 2556.1643 | OK |
| 5 | measured 1 | `query-p1-18-kis` | 2509.6249 | OK |

## Historical comparison — reference only

Các số sau không cùng authority/protocol/query package nên không dùng để pass/fail Phase 0B:

| Historical artifact | Historical | Exact-current delta | Lý do chỉ tham khảo |
|---|---|---|---|
| `runs/t1_service/latency_fused_typed_en.json` | 100-query P50 1551.5 ms; P95 2158.2 ms | current P50 -12.58%; P95 +18.44% | không pin exact code/corpus/config như Phase 0B; query package khác |
| `runs/a1_rehearsal/scale/scale_bench_baseline.json` | 30-query P50 2339.2 ms; P95 9408.5 ms | current P50 -42.01%; P95 -72.83% | historical scale protocol/corpus context khác |

Không claim improvement/regression từ hai so sánh này.

## Findings

1. Exact-current semantic output deterministic qua warm-up + 3 measured replays.
2. Raw RRF và production order phải giữ hai authority hashes riêng.
3. Warm production P95 `2556.1643 ms`; peak warm RSS `4661489664 bytes`; đây là observations, không phải ceilings.
4. Current baseline coverage đầy đủ và không degraded.
5. OCR incremental cost không đo vì OCR off; ASR absent/off; GPU memory không authoritative.
6. Protocol deviation: none.
7. Severity: BLOCKER 0, P0 0, P1 0, P2 1 (`CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL`). Tracked JSONL authority dùng Git-blob bytes; `.gitattributes` không đổi.

## Human Performance-Gate Decisions

Human đã phê duyệt P0B-D001..D025 sau khi exact measurement evidence được xác minh. Measured observations ở các phần trước không bị sửa hoặc thay bằng ceilings.

| Contract | Measured evidence | Human policy ceiling | Headroom |
|---|---:|---:|---:|
| Warm production P95 | `2556.1643 ms` | `2812 ms` | `255.8357 ms` ≈ `10.01%` |
| Peak process RSS | `4661489664 bytes` = `4445.543 MiB` | `5128585216 bytes` = `4891 MiB` | `445.457 MiB` ≈ `10.02%` |

Ceilings là promotion gates cho exact reference performance environment và approved successor benchmark protocol. Chúng không phải universal machine-independent SLO. Nếu Phase 2B vượt ceiling, không tự động tăng ceiling; phải optimize hoặc quay lại explicit human performance-policy review.

Approved policy:

- `D001..D015`: exact query/corpus/model/config/environment, semantic schemas, replay/warm/percentile/RSS protocols và measured evidence đều được accept đúng như đã ghi.
- `D016=CUSTOM_2812_MS_HUMAN_APPROVED`.
- `D017=CUSTOM_4891_MIB_HUMAN_APPROVED`; unit bắt buộc `MiB`.
- `D018=REFERENCE_ONLY_NO_GATE`: process-cold là reference/diagnostic, không phải warm promotion gate.
- `D019=BEFORE_OCR_ENABLED_GO`: OCR incremental latency/RSS evidence bắt buộc trước OCR-enabled GO; không block adapter implementation khi OCR vẫn off.
- `D020=YES_AFTER_EXPLICIT_LOCK`: Phase 2B implementation chỉ được phép sau separate explicit Phase 0B authority lock.
- `D021=FULL_GATE_SET`: runtime GO phải pass implementation, self-validation, independent review, fail-closed, raw-baseline semantic no-regression, coverage, call/row/candidate/evidence bounds, P95/RSS, enabled OCR/ASR evidence, exact provenance và no-default-promotion gates.
- `D022=STRICT_IDENTITY_INVALIDATION`.
- `D023=ANY_CONSUMED_FILE_DRIFT_INVALIDATES`.
- `D024=SEMANTIC_REPLAY_PLUS_PERFORMANCE_REMEASURE` trên machine/software environment khác.
- `D025=AUTHORIZE_AFTER_ALL_DECISIONS_COMPLETE`: candidate được authorize cho separate exact-byte freeze; review commit này chưa phải lock.

## Phase 2B gate state

- `PHASE0B_MEASUREMENT_RUN_COMPLETE=true`.
- `PHASE0B_MEASUREMENT_REPRODUCIBLE=true`.
- `PHASE0B_MEASUREMENT_AUTHORITY_STATUS=HUMAN_REVIEWED_AUTHORITY_CANDIDATE`.
- `PHASE0B_MEASUREMENT_AUTHORITY_PRESENT=false`.
- `PHASE0B_HUMAN_REVIEW_COMPLETE=true`.
- `PHASE0B_HUMAN_APPROVAL_COMPLETE=true`.
- `P95_LATENCY_CEILING_MS=2812`.
- `PEAK_RSS_CEILING_MIB=4891`.
- `PEAK_RSS_CEILING_BYTES=5128585216`.
- `PEAK_RSS_CEILING_UNIT=MiB`.
- `READY_FOR_PHASE0B_HUMAN_REVIEW=false`.
- `READY_FOR_PHASE0B_AUTHORITY_FREEZE=true`.
- `READY_FOR_PHASE_2B=false`.
- `READY_FOR_PHASE_2B_RUNTIME_GO=false`.

Remaining blocker: `PHASE0B_HUMAN_REVIEWED_CANDIDATE_NOT_YET_LOCKED`. `NO_HUMAN_APPROVED_P95_RSS_CEILINGS` đã được giải quyết bởi exact human decisions `2812 ms` và `4891 MiB`.

Original pre-review manifest SHA-256/digest: `8755bb810eaa030af16735ab0cdc1877922ab78b106cb41f1a1ef10bc3b0c622` / `aa17a81c5d7af98908fb9428aa10aed2b59d308e3dafd34c5bd2b9686132bdde`.

Human-reviewed manifest candidate SHA-256: `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0`; canonical authority-core digest: `be6c9e098ac321d492659c718571ddb72376db591577c35e0bcf00d59607fd6b`.
