# AIC Search V2 — Phase 0B Measurement Authority Packet (HUMAN-REVIEWED AUTHORITY CANDIDATE)

Ngày đo: 2026-08-25

Trạng thái: `HUMAN_REVIEWED_AUTHORITY_CANDIDATE`

Authority hiện diện: `false`

Phạm vi: exact-current legacy baseline measurement; không triển khai Phase 2B.

## Kết luận authority candidate

Measurement candidate hoàn tất và tái lập được trên exact checkpoint `ec4bdb940190ce4379674520b6b6106c381c6c65`: 3 semantic replays × 25 query có cùng hash cho arm1, arm2, arm3, raw RRF và exact production-order; 75/75 warm samples thành công; 225/225 arm calls thành công; không có degraded query. Independent human-gate review đã xác minh 15/15 run artifacts, toàn bộ query/corpus/media/model/runtime-code identity và exact measurement arithmetic mà không chạy lại retrieval.

Measured evidence vẫn là production warm P50 `1356.393 ms`, P95 `2556.1643 ms`, max `3685.9931 ms` và peak RSS `4661489664 bytes` (`4445.543 MiB`). Human policy riêng biệt đặt P95 ceiling đúng `2812 ms` và peak RSS ceiling đúng `4891 MiB` = `5128585216 bytes` cho exact reference environment.

P0B-D001..D025 đều `HUMAN_STATUS=APPROVED`. Candidate này sẵn sàng cho separate exact-byte authority freeze; nó không tự tạo Phase 0B human lock, không cho phép Phase 2B trước lock và không cho phép runtime GO.

## Lineage và ranh giới

| Authority | SHA | Trạng thái |
|---|---|---|
| Phase 2A authority content | `ae1af4def81c6d5170308312ec4c9eeefd5b8ab9` | ancestor đã pin |
| Phase 2A authority lock | `0847e57c29594faf1b85184a41b334bedd77ab38` | ancestor đã pin |
| Phase 2A implementation | `613cf9c140973985d03c9801a12a0fd3922f737e` | ancestor đã pin |
| Phase 2A self-validation | `7b7269b0e430a3d78e5169672a7d22b16fe3b3d9` | ancestor đã pin |
| Independent review / Phase 0B base | `ec4bdb940190ce4379674520b6b6106c381c6c65` | exact HEAD lúc bắt đầu đo |

- Worktree: `C:/Users/Admin/Code/AI Challenge-search-v2-phase0b-measurement`.
- Branch: `codex/search-v2-phase0b-measurement`.
- Tracked tree trước đo: clean.
- Primary checkout không được dùng làm nơi sửa/commit; ba runtime data directories được nối read-only vào measurement worktree bằng ignored junctions sau khi kiểm tra target nằm dưới primary `data/`.
- Không đổi production code, test code, Search V2 code, defaults, ranking, frontend hoặc `.gitattributes`.

## Query authority

| Vai trò | Path | Git blob | SHA-256 | Records | Unique |
|---|---|---|---|---:|---:|
| Current-year eval authority | `data/eval/benchmark_r1.jsonl` | `38c3f34aaaf9c29ca5a53dee8e21ed2b84df3e75` | `615331ba50d3172ab6a029141441a15bb4c5ba33b7733390b67a285cdb425563` | 25 | 24 |
| Source manifest | `data/eval/manifest_r1.jsonl` | `0a2835d8b3789ffef068f436dd9ca1b6c448e8f6` | `c71815c61b068fa8873c446f96c7fe080ca895ee9d9280d1b116ef74e0141367` | 25 | 25 IDs |
| Frozen English companion | `data/eval/queries_p1_vi2en_vinai.jsonl` | `84f7ebc6cca59a86d46aa14fb270227a404c6f69` | `20eee212d55df3d968030eb17fcffa724051093dedbd452fe687062d0170245f` | 25 | 25 IDs |

Source order `n=1..25` được giữ nguyên. `query-p1-8-kis` và `query-p1-14-kis` là duplicate có chủ ý, được chạy riêng và không dedupe. Manifest khai báo upstream source package 25 files với SHA-256 `eb6c364e1292a988b4d77df13f052277abbaaffcbf10523bde51db5243c88069`; physical package không có tại pinned checkout và không phải runtime input. Consumed runtime query inputs là benchmark và English companion ở bảng trên.

EOL provenance note: SHA-256 `c71815c6...` của `manifest_r1.jsonl` là exact measurement-checkout bytes (`10917 bytes`, CRLF-materialized); exact Git blob `0a2835d8...` có `10892 bytes` và SHA-256 `5ea16026071764c7856b130d81a6d7f9be63618b0f467f6b454d84add22ee0eb`. Dual identity này được pin trong `input_identity_manifest.json`. File đó `runtime_consumed=false`; benchmark và English companion consumed authorities có working/Git bytes trùng khớp. Đây là known P2 `CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL`, không phải query-authority drift.

## Corpus và artifact identity

Full per-file identity nằm tại `runs/search_v2_phase0b/20260825T1007_ec4bdb9/input_identity_manifest.json`, SHA-256 `f603024b033aca77b905a55116b39b525c537b63d7500b5aa8cb01dc89481f46`, `341500 bytes`.

| Path | Bytes | SHA-256 | Vai trò |
|---|---:|---|---|
| `data/aic_corpus/features.npy` | 363153536 | `b906a7ecf47c42ca3fb725bde5b4dfdc2f6d79140e90ba102c639c2fb17fb933` | arm1 CLIP features |
| `data/aic_corpus/rows.jsonl` | 21213345 | `debaed2ab0c2d30e2b59dee63bd9bc6a9d9373946ac1f17b711026dbf2170f4c` | arm1 row identity |
| `data/aic_corpus/meta.json` | 321 | `7de7d256c48557648fc1597e7cf3ad55e16f77c10c650a41b8d4d0408b43ba3a` | arm1 integrity metadata |
| `data/aic_corpus/objects.jsonl` | 15417436 | `67d17af839460bd75ff82e2ac879c3e11f05ab970ad84eea5d9940007feb28d5` | arm1 object index |
| `data/aic_corpus/objects.meta.json` | 133 | `06e90b6819e51750eaa52d7ac248f649bdc351b964339131966a2cabd981669d` | object integrity metadata |
| `data/aic_corpus_so400m_reshot/features.npy` | 817095296 | `34c698e0ed4f9eb8374bd305a984e4661d6778134fe7e153d325c4cfcac9686f` | arm2/3 SigLIP2 features |
| `data/aic_corpus_so400m_reshot/rows.jsonl` | 21213880 | `0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532` | arm2/3 row identity |
| `data/aic_corpus_so400m_reshot/meta.json` | 424 | `3f6394dd5dc1a5965579b5781efee055764caa21555d42efc7605fb19533c12a` | arm2/3 integrity metadata |

Corpus tree digest: `aae11fceaffb905cc8faa6e8cb24502d4f8e595739ce232f8cbe41bbf541aa37` over 8 files / `1238094371 bytes`. Production decoration cũng đọc 873 media-metadata files / `1952990 bytes`; tree digest `637f32c8a79cb156d87d545cef8f23ba37e2f5a84dccbd116b540bd92941fcb5`. Exact path/hash/size của từng file nằm trong full identity artifact.

## Model và effective config

| Arm | Query | Encoder/model | Corpus | Chunking | Lexical/object |
|---|---|---|---|---|---|
| arm1 | frozen English | `ViT-B-32-quickgelu/openai` | `data/aic_corpus` | `off` | vector-text + object index |
| arm2 | frozen English | `google/siglip2-so400m-patch14-384` | `data/aic_corpus_so400m_reshot` | `off` | vector-text, no object index |
| arm3 | raw Vietnamese | same SigLIP2 instance | same SO400M corpus | `mean` | Vietnamese lexical text |

- OpenCLIP snapshot revision `a6f597a30f7b82c51704746581f9a4e41421e878`; 12 files / `1820629592 bytes`; tree digest `7b48330d9998011b967fe9cdb690e2e2d540946ad5ef21c06694543c16f37ec9`; selected safetensors SHA-256 `e6d1bd7789aa45192b3bf90570a789b478bae1b74ebcce7eddd908e83a2b7c31`.
- SigLIP2 snapshot revision `e8e487298228002f3d8a82e0cd5c8ea9c567f57f`; 9 files / `4582800818 bytes`; tree digest `591e37a1150eeecb86c04de073d65c89534b60b980fc7f6abd5805c228f8d00b`; weight SHA-256 `9f4f4a49f908ef0c979bce8ff5a5c0e88882dc6c5dc4304387cbbd152558e2c2`.
- Candidate pool `3000/arm`; each arm trả 100; RRF `k=3`, `top=100`; production `diversify_by_shot=true`; center suggestion band `rank<=5`; `max_slots_per_video=null`.
- Full-query legacy control cố ý gọi KIS-like three-arm route cho cả 25 source records, kể cả q16 TRAKE control, đúng path của current full-query baseline; task-aware TRAKE không thuộc Phase 0B raw-core authority này.
- `experimental_search_v2=false`, `experimental_ocr=false`, `ASR=false`. `OCR_INCREMENTAL_RUNTIME_COST=NOT_MEASURED`.
- Không inject Phase 2A 10-second timeout; current legacy path không có request timeout tương đương.

## Environment authority

- Windows 11 build 26200, AMD64; Intel Core Ultra 5 125H, 14 physical / 18 logical cores; RAM `33945935872 bytes`.
- Intel Arc Graphics driver `32.0.101.8243`; Torch `2.12.0` CPU-only, CUDA unavailable. GPU/VRAM không phải authority.
- Python `3.14.2`; NumPy `2.4.5`; OpenCLIP `3.3.0`; Transformers `5.14.1`; psutil `7.2.2`; FastAPI `0.136.1`; Pydantic `2.13.4`.
- `HF_HOME=D:/hf-cache`; `AIC_DIVERSIFY`, `AIC_OFFICIAL_CORPUS`, `AIC_CENTER_MAX_RANK`, `AIC_MAPPED_ONLY`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS`, `PYTHONHASHSEED` đều unset. Effective values do code defaults quyết định.
- Windows power scheme: Balanced.

## Harness và commands

External harness: `C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase0b_ec4bdb9_20260825T1007/phase0b_measure.py`, `35050 bytes`, SHA-256 `ce2646e3a0aef75258a68dee850401882ae0956cc441afe40a802cf80cd55f7b`. Harness chỉ orchestration, `perf_counter_ns`, RSS sampling, semantic serialization và artifact writing; không chứa retrieval/ranking logic. Một route invocation gọi chính xác một `AicSearchService.search`, rồi harness thu arm outputs/raw RRF từ return value của cùng invocation và production order từ `AicSearchResponse`.

Warm/raw/prod replay command (phải dùng output directory mới):

```powershell
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
& 'C:\Users\Admin\Code\AI Challenge\.venv\Scripts\python.exe' 'C:\Users\Admin\AppData\Local\Temp\aic_search_v2_phase0b_ec4bdb9_20260825T1007\phase0b_measure.py' warm-run --worktree 'C:\Users\Admin\Code\AI Challenge-search-v2-phase0b-measurement' --measured-passes 3 --rss-interval-ms 50 --output-dir '<NEW_UNIQUE_OUTPUT_DIR>'
```

Cold trial command, chạy ba process tuần tự với `<TRIAL>=1..3` và output mới:

```powershell
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
& 'C:\Users\Admin\Code\AI Challenge\.venv\Scripts\python.exe' 'C:\Users\Admin\AppData\Local\Temp\aic_search_v2_phase0b_ec4bdb9_20260825T1007\phase0b_measure.py' cold-trial --worktree 'C:\Users\Admin\Code\AI Challenge-search-v2-phase0b-measurement' --trial <TRIAL> --sentinel-ordinal 1 --rss-interval-ms 50 --output '<NEW_TRIAL_JSON>' --rss-output '<NEW_TRIAL_RSS_JSONL>'
```

## Measurement protocol

- Clock: `time.perf_counter_ns`.
- Cold: 3 fresh OS processes, q1 sentinel, trước runtime import và trước service/model/corpus/index/process cache; không xóa OS page cache.
- Warm: cùng một process, đúng một complete 25-query warm-up pass; tiếp theo 3 measured passes × 25 = 75 samples; source order cố định.
- Production duration boundary: ngay trước gọi `backend.api.aic_routes.aic_search` đến khi trả final ordered/decorated response.
- Raw arm/RRF và production order đến từ cùng một retrieval invocation/query; không chạy retrieval lặp để tạo các family.
- Percentile: nearest-rank. Không loại outlier, không retry, không bỏ failed sample; thực tế không có failure.
- RSS: `psutil.Process(pid).memory_info().rss` trên đúng process route/harness, interval 50 ms, từ startup qua load/warm-up/measured run.

## Semantic ranking hash contract

Mỗi family là mảng records theo frozen query order và rank, mỗi record chỉ gồm `query_id`, `query_ordinal`, `rank`, `video_id`, `frame_idx`. Serialize canonical UTF-8 JSON với object keys sorted, compact separators, không trailing newline; hash SHA-256. Latency, RSS, timestamp, path, debug, score và warning không tham gia semantic hash.

| Family | Pass 1 | Pass 2 | Pass 3 | Reproducible |
|---|---|---|---|---|
| arm1 | `3ea3b6210f2bec55716667162840e5fea25a850328ebb082952d464a8239f8c5` | same | same | yes |
| arm2 | `ee5bc3cf9bbd1de17417ce0f61d57ce47d23110656ed7684317bf08512756f9b` | same | same | yes |
| arm3 | `b4bcd7beb02e82bf918f3a8a42406165a2c7a0e9b9dbb2edd04eabccdb863f7b` | same | same | yes |
| raw RRF | `5f976eb8fd6a2ef43eb22f9d60625d80b7e6eeb943dc5fb5a29bb9bbff7777a4` | same | same | yes |
| production order | `f61a3a6cc04908d1fbef32e613144e639abcacbe0fefe9f6b128e05cc675b711` | same | same | yes |

Warm-up hashes cũng khớp measured pass 1. Independent artifact hash recompute PASS; independent `diversify_by_shot` recompute khớp production response 25/25. Production decorator đổi order ở 23/25 queries, 1607/2500 rank positions; vì vậy raw RRF không được dùng thay production order.

## Latency, coverage và RSS

| Layer | Samples | Min ms | P50 ms | P95 ms | Max ms |
|---|---:|---:|---:|---:|---:|
| Exact production route | 75 | 900.8568 | 1356.3930 | 2556.1643 | 3685.9931 |
| arm1 | 75 | 72.0190 | 97.1915 | 161.3848 | 364.4083 |
| arm2 | 75 | 336.9658 | 400.5044 | 626.5372 | 1929.9388 |
| arm3 | 75 | 362.3090 | 775.6802 | 1717.1397 | 2823.0551 |

Candidate counts min/median/max đều `100/100/100` cho arm1, arm2, arm3, raw RRF và production order. Coverage: 25/25 source queries trong mỗi pass; 225/225 measured arm calls OK; 0 degraded, 0 failure.

Cold production durations: `98477.5023`, `30122.1542`, `30663.5836 ms`; semantic outputs giống nhau; peak RSS lần lượt `4647276544`, `4656693248`, `4658151424 bytes`. Cold được báo riêng và không tham gia warm P95.

Warm RSS points: before load `28639232`; after first complete route/load `4629774336`; after warm-up `4649451520`; after run `4650479616`; measured warm peak `4661489664 bytes` (`4445.543 MiB`). Có 1766 measured-phase samples và 2772 samples toàn process.

## Raw artifacts

Run directory duy nhất: `runs/search_v2_phase0b/20260825T1007_ec4bdb9/`. Các files không được overwrite và hiện không tracked. Authority candidate không gọi run directory là immutable seal; thay vào đó manifest candidate pin chính xác 15 artifact paths, SHA-256, bytes và semantic role. Muốn tái tạo phải dùng output directory mới.

Original pre-review manifest SHA-256 là `8755bb810eaa030af16735ab0cdc1877922ab78b106cb41f1a1ef10bc3b0c622`; original canonical authority-core digest là `aa17a81c5d7af98908fb9428aa10aed2b59d308e3dafd34c5bd2b9686132bdde`. Sau khi ghi human policy, manifest candidate tại `docs/Plans/AIC_SearchV2_Phase0B_Measurement_Manifest_CANDIDATE_2026-08-25.json` có SHA-256 `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0` và canonical authority-core digest `be6c9e098ac321d492659c718571ddb72376db591577c35e0bcf00d59607fd6b`.

## Warnings, deviations và severity

Canonical warnings: `OCR_INCREMENTAL_COST_NOT_MEASURED`, `GPU_MEMORY_NOT_AUTHORITATIVE`. Protocol deviations: none.

Trong lúc resolve cached Hugging Face models, library phát warning về unauthenticated Hub requests và CLIP token IDs; model snapshots/weights được load thành công và exact identities đã được pin. Đây là prose observation, không phải canonical warning hay failure.

- BLOCKER: 0.
- P0: 0.
- P1: 0.
- P2: 1 — `CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL`. Git-blob bytes là authority cho tracked JSONL; không sửa `.gitattributes` trong session này.
- Relevant tests: `152 passed in 49.17s`.

## Human performance-gate review

Measured evidence và human policy không được trộn lẫn:

| Loại | P95 latency | Peak RSS |
|---|---:|---:|
| Exact-current measured evidence | `2556.1643 ms` | `4661489664 bytes` = `4445.543 MiB` |
| Human promotion ceiling | `2812 ms` | `5128585216 bytes` = `4891 MiB` |
| Headroom | `255.8357 ms` ≈ `10.01%` | `445.457 MiB` ≈ `10.02%` |

Ceilings áp dụng cho exact reference performance environment và Phase 2B promotion benchmark protocol bắt nguồn từ authority sẽ được lock. Chúng không phải universal machine-independent SLO và không được tự động nới nếu Phase 2B vượt gate; khi đó phải optimize hoặc quay lại explicit human performance-policy review.

## P0B-D001..D025 final decisions

| ID | Final decision | Canonical rule |
|---|---|---|
| D001 | `APPROVE_EXACT_IDENTITIES` | Exact query blobs/hashes/order; q8/q14 vẫn là hai executions. |
| D002 | `APPROVE_TREE_AND_PER_FILE_HASHES` | Exact per-file/tree corpus, media và model identities. |
| D003 | `APPROVE_EXACT_CURRENT` | Exact measured three-arm legacy config; Search V2/OCR/ASR execution off. |
| D004 | `APPROVE_REFERENCE_MACHINE` | Pinned environment là reference performance environment, không portable tuyệt đối. |
| D005 | `APPROVE_MINIMAL_SCHEMA` | Minimal raw semantic identity/order/rank/video/frame schema. |
| D006 | `APPROVE_SEPARATE_PRODUCTION_HASH` | Production order có hash riêng với raw RRF. |
| D007 | `APPROVE_3_REPLAYS` | Ba measured replays và matching warm-up. |
| D008 | `APPROVE_PROCESS_COLD` | Fresh-process cold, không clear OS page cache. |
| D009 | `APPROVE_ONE_COMPLETE_PASS` | Một complete 25-query warm-up pass. |
| D010 | `APPROVE_75` | 75 warm production samples. |
| D011 | `APPROVE_NEAREST_RANK` | Nearest-rank P50/P95. |
| D012 | `APPROVE_PROCESS_RSS` | Exact route/harness PID RSS. |
| D013 | `APPROVE_50_MS` | Fixed 50 ms RSS interval. |
| D014 | `ACCEPT_EVIDENCE` | Accept measured P50/P95, không đồng nhất với ceiling. |
| D015 | `ACCEPT_EVIDENCE` | Accept measured peak RSS, không đồng nhất với ceiling. |
| D016 | `CUSTOM_2812_MS_HUMAN_APPROVED` | Exact P95 ceiling `2812 ms`; không auto-loosen. |
| D017 | `CUSTOM_4891_MIB_HUMAN_APPROVED` | Exact RSS ceiling `4891 MiB` = `5128585216 bytes`; không decimal MB/auto-loosen. |
| D018 | `REFERENCE_ONLY_NO_GATE` | Cold là reference/diagnostic only. |
| D019 | `BEFORE_OCR_ENABLED_GO` | OCR incremental latency/RSS evidence trước OCR-enabled GO. |
| D020 | `YES_AFTER_EXPLICIT_LOCK` | Phase 2B implementation chỉ sau separate explicit Phase 0B lock. |
| D021 | `FULL_GATE_SET` | Mọi runtime GO gate dưới đây phải PASS. |
| D022 | `STRICT_IDENTITY_INVALIDATION` | Consumed identity drift invalidate stale authority. |
| D023 | `ANY_CONSUMED_FILE_DRIFT_INVALIDATES` | Mọi consumed corpus/media file hash drift bắt buộc remeasure/review. |
| D024 | `SEMANTIC_REPLAY_PLUS_PERFORMANCE_REMEASURE` | Machine/software khác phải semantic replay + latency/RSS remeasure. |
| D025 | `AUTHORIZE_AFTER_ALL_DECISIONS_COMPLETE` | Authorize separate exact-byte freeze; review commit hiện tại chưa phải lock. |

## Cold, OCR và invalidation policy

- `COLD_POLICY=REFERENCE_ONLY_NO_GATE`.
- `OCR_MEASUREMENT_POLICY=BEFORE_OCR_ENABLED_GO`; OCR off trong baseline hiện tại, và thiếu OCR incremental measurement không block adapter implementation nhưng block mọi OCR-enabled runtime promotion.
- ASR vẫn unavailable/off; mọi ASR-enabled GO cần execution evidence và authority riêng.
- `IDENTITY_INVALIDATION_POLICY=STRICT_IDENTITY_INVALIDATION` cho code, query, English companion, config, model/revision/weights, corpus, objects, consumed media metadata và dependency/runtime ảnh hưởng measured path.
- `CORPUS_INVALIDATION_POLICY=ANY_CONSUMED_FILE_DRIFT_INVALIDATES`.
- `MACHINE_PORTABILITY_POLICY=SEMANTIC_REPLAY_PLUS_PERFORMANCE_REMEASURE`; nếu các identity khác cũng đổi thì full D022 invalidation áp dụng.

## Full Phase 2B runtime GO gates

Phase 2B runtime GO chỉ được xem xét khi tất cả điều kiện sau PASS:

1. Implementation complete.
2. Self-validation PASS.
3. Independent implementation review PASS.
4. Feature flags/fail-closed PASS.
5. Raw full-query baseline vẫn đúng một lần/query.
6. Raw baseline semantic no-regression với locked hashes hoặc approved successor.
7. Current-year query coverage complete.
8. Required clue coverage/bounded execution correct.
9. Retrieval-call caps respected.
10. Returned-row/candidate caps respected.
11. Evidence-record/evidence-byte caps được owning downstream stage enforce.
12. Không silent drop required clue.
13. Không dynamic top-K nếu chưa có authority mới.
14. Không dynamic visual-arm subsetting nếu chưa có authority mới.
15. Warm production P95 `<= 2812 ms`.
16. Peak process RSS `<= 4891 MiB`.
17. Có OCR incremental latency/RSS evidence trước OCR-enabled GO.
18. Có ASR execution evidence/authority trước ASR-enabled GO.
19. Exact code/query/corpus/model/config benchmark provenance.
20. Không promote production defaults trước khi toàn bộ gates PASS.

## Phase 2B implications

Human-approved ceilings đã giải quyết blocker `NO_HUMAN_APPROVED_P95_RSS_CEILINGS`. Blocker còn lại trước lock là `PHASE0B_HUMAN_REVIEWED_CANDIDATE_NOT_YET_LOCKED`.

```text
PHASE0B_HUMAN_REVIEW_COMPLETE=true
PHASE0B_HUMAN_APPROVAL_COMPLETE=true
PHASE0B_MEASUREMENT_AUTHORITY_STATUS=HUMAN_REVIEWED_AUTHORITY_CANDIDATE
PHASE0B_MEASUREMENT_AUTHORITY_PRESENT=false
READY_FOR_PHASE0B_AUTHORITY_FREEZE=true
PHASE2B_IMPLEMENTATION_POLICY=YES_AFTER_EXPLICIT_LOCK
READY_FOR_PHASE_2B=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE2B_RUNTIME_BLOCKER_COUNT=1
PHASE2B_RUNTIME_BLOCKER_1=PHASE0B_HUMAN_REVIEWED_CANDIDATE_NOT_YET_LOCKED
```

Next action phải là new session trên exact human-review commit: verify exact reviewed bytes, create separate Human Authority Lock, rồi dừng. Không implement Phase 2B trong review này.
