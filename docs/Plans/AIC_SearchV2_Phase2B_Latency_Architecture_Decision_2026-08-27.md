# AIC Search V2 — Phase 2B Latency Architecture Decision

> Survey + measurement + architecture decision only.
> No production code, test code, defaults, ceilings or runtime data were changed.
> This document does not authorize implementation.

Date: `2026-08-27`

## 1. Exact lineage

```text
PLAN_BASE_SHA=22cc4309d1e120e95f160959fde6e35f5d5f0377
IMPLEMENTATION_HEAD=1d6810903d0fde4b21c7956742b01e3556289ad7
INDEPENDENT_REVIEW_SHA=22cc4309d1e120e95f160959fde6e35f5d5f0377
PHASE_2B_IMPLEMENTATION_CODE_HEAD=3c78e0fde9f3efbc847464c60213a8cc3b48022e
SURVEY_BRANCH=local/search-v2-phase2b-latency-architecture-decision
SURVEY_WORKTREE_CLEAN_AT_CHECKOUT=true
PRIMARY_WORKTREE_TOUCHED=false
```

`22cc430` resolves to the 40-character SHA above and is the tip of
`codex/search-v2-bounded-performance-independent-review`. Its first parent is
`1d68109`, the bounded-performance implementation head. The short checkpoint is a
docs-only commit (`docs/Plans/AIC_SearchV2_Working_State.md` +
`docs/Reports/Phase2/Review/AIC_SearchV2_Phase2B_Bounded_Performance_Independent_Review_2026-08-27.md`,
2 files, +692/-8), so it is the canonical Working-State checkpoint and was used as
the survey base. Direct chain:

```text
22cc430 docs(aic): independently review bounded performance remediation
1d68109 docs(aic): record corpus-free semantic invariant recomputation
956e447 docs(aic): record exact remediation commit SHAs
bd6d4e3 docs(aic): record Phase 2B bounded performance remediation
83e2bd1 test(aic): cover persistent workers and local reuse
475bf8a perf(aic): reuse exact request-local embeddings
27c6484 fix(aic): reuse bounded native worker slots
da0e7f1 docs(aic): record Phase 2B promotion rerun
```

## 2. Current verified Phase 2B state

```text
CURRENT_PHASE=PHASE_2B_LATENCY_ARCHITECTURE_DECISION
CURRENT_WORKING_STATE=docs/Plans/AIC_SearchV2_Working_State.md
LAST_INDEPENDENTLY_VERIFIED_PHASE=PHASE_2B_BOUNDED_PERFORMANCE_REMEDIATION
PHASE2B_RUNTIME_GO_STATUS=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE3_IMPLEMENTATION_AUTHORIZED=false
SEARCH_V2_DEFAULT_ENABLED=false
RSS_LEAK_MECHANISM_FIXED=true
OFFICIAL_RSS_PROMOTION_GATE=NOT_RERUN
OPEN_P1=ON_P95_LATENCY_EXCEEDS_LOCKED_CEILING
OPEN_P1_SECONDARY=ON_PEAK_RSS_EXCEEDS_LOCKED_CEILING (remediation verified, official gate not re-run)
OPEN_P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
OPEN_P2_NEW=CEILING_REFERENCE_ENVIRONMENT_NOT_REPRODUCED_BY_PROMOTION_HARNESS (this session, §12.4)
```

Verified remediation A (persistent four-slot native workers) and B (request-local
exact embedding reuse) are taken as given from the independent review at
`22cc430` and were not re-measured here. Verified invariants —
`PHASE2B_NATIVE_MAX_IN_FLIGHT=4`, `MAX_WAITING_NATIVE_TASKS=0`, zero queued native
waiting work, capacity exhaustion starts zero native work, slot returns before
capacity release, caller timeout does not release capacity early, late completion
allowed with zero late commit, no capacity/slot leak, no double release, correct
worker-defect classification — are carried forward unchanged and are **not**
modified by anything proposed here.

## 3. Official failed promotion

```text
                P50 (ms)      P95 (ms)       max (ms)   peak RSS (MiB)
OFF           1083.6860     1637.6527      1908.6801     4663.89453125
ON            2630.5869     4240.8833      5092.4306     5768.64062500
CEILING              --     2812.0000             --     4891.00000000
MARGIN               --    -1428.8833             --     -877.64062500
```

Semantic/correctness gates passed: semantic promotion PASS (25 queries, 41 clues),
`PHASE1B_MISMATCH_COUNT=0`, `PHASE1C_MISMATCH_COUNT=0`,
`PHASE2A_FROZEN_PLAN_MISMATCH_COUNT=0`. Only latency and RSS failed. A+B are
expected to close the RSS mechanism; latency remains structurally near `~4097 ms`
P95 and is the subject of this decision.

## 4. Accepted profiling evidence (taken as given, not re-measured)

Per official 25-query workload pass:

| Work | Count |
|---|---:|
| legacy-route so400m text forwards | 73 |
| Search V2 sidecar so400m text forwards | 93 |
| — exact same-request duplicates of legacy work | 22 |
| sidecar CLIP text forwards | 41 |
| — exact same-request duplicates | 3 |

Official-telemetry-derived so400m unit cost: `221–344 ms` per text encode. The P95
driver carries as many as 6 sidecar so400m encodes. Fix B removes the 22 + 3 exact
duplicates; the remaining ~71 sidecar so400m forwards are genuine incremental clue
work under the current architecture.

Previously tested and rejected, not re-opened here: fresh-executor overhead
(~3.31 ms/call, immaterial); request-scoped batching (~1.41x achieved at n=6 vs
~4.51x then-required); intra-request parallel arms (~57 ms modeled margin, breaks
K=4 fairness); process-wide embedding cache (repeat-benchmark artifact, no
first-seen benefit); same-thread model execution (breaks timeout/late-completion
lifecycle).

## 5. Latency call graph (exact, from code at `22cc430`)

Public route `POST /aic/search` → `AicSearchService.search()`
(`backend/aic/service.py:1392`).

```text
search(enable_search_v2=True)
├─ embedding_cache = RequestEmbeddingCache()        # request-local ONLY (fix B)
├─ translate() if query_en missing                  # cached/typed; not per-clue
├─ [LEGACY BASELINE]  for spec in (arm1, arm2, arm3):        # SEQUENTIAL
│    run_arm(spec) ─ with self._encoder_lock(arm) ─ run_query(...)
│      ├─ encode_chunked_query(encoder, vector_text, mode)   # PHYSICAL FORWARD
│      ├─ retrieve_candidates(vec, corpus, top_k=3000)
│      │    ├─ Corpus.search  = features @ q  + argpartition(3000)
│      │    ├─ metadata_boost (BM25, cached per video_id)
│      │    └─ object_boost   (arm1 only, per candidate)
│      └─ fill_slots_dense(candidates, spans, MAPPED_ONLY_DENSITY_PLAN) → 100 slots
├─ rrf_detailed(...) → fused                        # legacy production order
└─ [SIDECAR] search_v2_sidecar(embedding_cache=<same cache>)
     ├─ build_search_v2_pipeline()                  # PURE/OFFLINE planner (1B/1C/2A)
     ├─ load_per_clue_english_authority()           # frozen, cached on service
     ├─ resolver.resolve(clue) for every required visual clue   # BEFORE first call
     └─ execute_search_v2_runtime():
          for clue_plan in plan.clue_plans:                     # SEQUENTIAL
            for item in ("arm1","arm2","arm3"):                 # SEQUENTIAL
              _invoke_channel → _NATIVE_WORK_ADMISSION.try_acquire()   # K=4, no queue
                             → persistent worker slot
                             → _search_v2_visual_channel
                             → run_arm(...)  ← SAME function, SAME encoder, SAME lock
                             → rows = outcome.slots[:top_k]     # top_k = 100
          → _candidate_evidence(...) → to_record()
```

Representative queries (clue counts from the locked Phase 2A plan:
`P50_CURRENT_YEAR_PLANNED_CALLS=6`, `P95_CURRENT_YEAR_PLANNED_CALLS=9`,
`MAX_CURRENT_YEAR_PLANNED_CALLS=9`; 41 clues over 25 queries):

| | 1-clue query | 2-clue query (P50) | 3-clue query (P95) |
|---|---:|---:|---:|
| legacy physical so400m forwards | 2 (+chunks) | 2 (+chunks) | 2 (+chunks) |
| legacy physical CLIP forwards | 1 | 1 | 1 |
| sidecar logical channel calls | 3 | 6 | 9 |
| sidecar physical so400m forwards | 2 | 4 | 6 (7 with one 2-chunk arm3) |
| sidecar physical CLIP forwards | 1 | 2 | 3 |
| sidecar vector searches | 3 | 6 | 9 |
| sidecar `fill_slots_dense` calls | 3 | 6 | 9 |

Two structural facts established by reading the code, both load-bearing below:

1. **arm2 and arm3 share one encoder and one lock.** `AicSearchService.encoder()`
   keys the cache on `(arm.encoder, arm.corpus_dir)`; arm2 and arm3 are both
   `("auto", "data/aic_corpus_so400m_reshot")`. `_encoder_lock()` uses the same
   key, and `run_arm` holds it across the **whole** `run_query` (encode + search +
   slot fill). Every so400m operation in the process is therefore already
   serialized by a process-wide mutex, independently of the K=4 admission.
2. **The sidecar reuses the legacy arm path verbatim.** `_search_v2_visual_channel`
   calls the same `run_arm`, which builds a 3000-candidate pool and a full
   100-slot dense fill, and then keeps only `slots[:100]`.

## 6. P95 budget reconstruction

Method: official OFF/ON telemetry is the authority for absolute latency. This
session's component probes are used only for **shares and ratios**, never as
official latency, because the hardware state differs (the same fp32 so400m encode
measured 276.08 / 307.46 / 530.77 ms median in three probes on this machine
depending on memory pressure).

### 6.1 Measured component costs (this session)

Shape-faithful synthetic corpus, 177,321 rows, `CANDIDATE_POOL_SIZE=3000`,
`MAPPED_ONLY_DENSITY_PLAN`, real production `retrieve_candidates` /
`fill_slots_dense`. Synthetic on purpose — the locked corpora are empty and the
one available so400m copy is not digest-equivalent, so no top-K or semantic claim
is made or possible. Shape and dtype, not content, drive these costs.

| Stage | arm2/arm3 (dim 1152) | arm1 (dim 512, +objects) |
|---|---:|---:|
| `Corpus.search` (matmul + argpartition 3000) | 20.30 ms | 14.86 ms |
| post-search Python (BM25/object boost + sort) | 13.43 ms | 14.00 ms |
| `fill_slots_dense` → 100 slots | 0.45 ms | 0.21 ms |
| **total post-encode per channel call** | **34.17 ms** | **29.07 ms** |

Isolated primitive at the same shape: so400m search 35.15 ms, CLIP search 13.96 ms.

Evidence materialization + JSON serialization for a full 3-clue query
(900 rows → 900 candidate dicts + 900 evidence dicts + per-row SHA-256 + `to_record`
copies + `json.dumps` of a 739 KiB payload): **≈ 4 ms total** (1.50 ms materialize,
2.46 ms serialize). Negligible.

### 6.2 Solving the so400m unit cost `U` from official telemetry

`incremental = n_so400m·U + n_clip·c + retrieval + materialization`, with
retrieval measured above, `c ≈ 10 ms` (CLIP text tower, ~63M params) and
materialization ≈ 4 ms.

```text
INCREMENTAL_P50 = 2630.5869 - 1083.6860 = 1546.9009 ms   (2 clues: 4 so400m, 2 CLIP, 6 calls)
INCREMENTAL_P95 = 4240.8833 - 1637.6527 = 2603.2306 ms   (3 clues: 6 so400m, 3 CLIP, 9 calls)

retrieval_P50 = 4(34.17) + 2(29.07) = 194.82 ms
retrieval_P95 = 6(34.17) + 3(29.07) = 292.23 ms

U from P50 = (1546.9009 - 194.82 - 20 - 4) / 4 = 332.0 ms
U from P95 = (2603.2306 - 292.23 - 30 - 4) / 6 = 379.5 ms
U from P95 if the P95 driver runs 7 so400m texts (one 2-chunk arm3) = 325.4 ms
```

Both independent derivations converge on **U ≈ 325–332 ms**, at or just above the
top of the accepted `221–344 ms` official band — which is what one expects, since
the P95 driver is the expensive tail. Central estimate used below: **U = 330 ms**.

The P95-minus-P95 subtraction is a first-order estimate, not a paired per-query
difference: the query at rank 72/75 of the ON distribution need not be the query at
rank 72/75 of the OFF distribution. The P50 derivation is the more conservative of
the two and is the one that anchors the central estimate.

### 6.3 Budget

```text
CURRENT_P95_BUDGET_MS=4240.8833
IRREDUCIBLE_LEGACY_FLOOR_MS=1637.6527
SEARCH_V2_INCREMENTAL_P95_MS=2603.2306
REQUIRED_INCREMENTAL_REDUCTION_MS=1428.8833
REMAINING_INCREMENTAL_BUDGET_AT_2812_MS=1174.3473
REQUIRED_TOTAL_SPEEDUP_RATIO=1.5081x
REQUIRED_INCREMENTAL_SPEEDUP_RATIO=2.2167x
REQUIRED_INCREMENTAL_SPEEDUP_AT_2662_MS=2.5414x
REQUIRED_INCREMENTAL_SPEEDUP_AT_2612_MS=2.6718x
```

Stage-level split of the 2603.23 ms P95 increment (U = 330):

| Stage | ms | share |
|---|---:|---:|
| ARM2_ENCODE + ARM3_ENCODE sidecar (6 forwards) | 1980.0 | 76.06% |
| ARM1_ENCODE sidecar (3 forwards) | 30.0 | 1.15% |
| ARM1/2/3_SEARCH sidecar (9 vector searches) | 252.8 | 9.71% |
| post-search boost/sort/slot fill (9) | 39.4 | 1.51% |
| MATERIALIZATION + SERIALIZATION | 4.0 | 0.15% |
| OTHER (route overhead, lock contention, GC, noise) | 297.0 | 11.41% |

```text
ENCODE_SHARE_OF_INCREMENTAL_LATENCY=77.2%
SEARCH_SHARE=9.7%
POSTPROCESS_SHARE=1.7%
OTHER=11.4%
```

`LEGACY_COST` = 1637.6527 ms and is out of scope: changing it changes OFF
behavior, which is explicitly forbidden. `PHASE1B/1C/2A_COST` is the pure offline
planner and is not a runtime latency term; `OCR_COST` is zero because OCR remains
disabled in the promotion configuration.

## 7. First-query vs repeat-query

Every candidate below is classified `FIRST_QUERY_BENEFIT`, `REPEAT_QUERY_BENEFIT`
or `BOTH`. The decision criterion is **first-seen**.

The three cases must not be conflated:

* **process-wide cache** — benefit only on the *second and later* search of the
  *same* query text. A novel contest query gets nothing. Rejected (§4).
* **request-local reuse (fix B, shipped)** — benefit within one request, on the
  first search, but only where the sidecar's encoder input is byte-identical to
  the legacy baseline's. That is 22/93 so400m and 3/41 CLIP forwards per pass.
* **pre-search precomputation** — benefit on the *first* search of a *never-seen*
  query, provided the query text reached the system before the operator pressed
  Search. This is a different thing from a cache and must be argued on the
  operator lifecycle, not on the benchmark (§8, §18).

```text
FIRST_QUERY_P95_PROJECTION=2230.9 ms   (recommended architecture, prepared path)
REPEAT_QUERY_P95_PROJECTION=2230.9 ms  (identical - the artifact does not reward repetition)
BENCHMARK_REPEAT_SENSITIVITY=none for the recommendation; the artifact is keyed by
  clue identity produced before first search, not by search history. The residual
  sensitivity is to PREPARATION, not to REPETITION, and is handled in §22.
```

## 8. Option A — precomputed query/clue embeddings

### 8.1 The seam already exists and is hardened

`backend/aic/query_embeddings.py` (475 lines) is a complete, fail-closed
precomputed-embedding artifact: `schema_version`, `features_sha256`,
`bundle_sha256` over canonicalized metadata (so the row→id mapping is protected),
`embed_space`, `model_name`, `text_field`, `query_chunking`, `source_file`,
`source_sha256`, `RESERVED_META_KEYS` (so `extra` cannot overwrite schema fields),
staged atomic publish, `require_space` / `require_covers` / `require_source`, and
`verify_mapping_against_source`. `backend/aic/service.py:333::run_query_from_vector`
is the matching consumer that skips `encode_chunked_query` entirely.

Two artifacts already exist on this machine and are exactly the two so400m arm
shapes:

```text
data/query_embeddings/so400m_en_off/    100 rows, dim 1152, text_field=query_en, chunking=off   (arm2 shape)
data/query_embeddings/so400m_vi_mean/   100 rows, dim 1152, text_field=query_vi, chunking=mean  (arm3 shape)
encode_seconds = 63.03 and 106.79 for 100 queries
```

Current wiring: producer `scripts/aic_precompute_queries.py`, verifier
`scripts/aic_verify_precompute.py`, consumer `scripts/aic_search.py:415`. **Not**
wired into the HTTP route or the sidecar. Two gaps for Phase 2B: the artifact is
keyed by `query_id` (Phase 2B needs `clue_id`), and it records `model_name` but not
model revision / weight digest / tokenizer digest.

### 8.2 When does the encoder input become known?

The sidecar's exact encoder inputs are, per clue:

* arm1, arm2 → `binding.query_en`, from `PerClueEnglishResolver.resolve()`;
* arm3 → `clue.clue_text` (Vietnamese), from `pipeline.source_plan`.

Both are computable without any runtime model work for the current-year set:

* `build_search_v2_pipeline()` is the Phase 1B/1C/2A planner, independently
  verified as **pure/offline** — no I/O, no retrieval, no runtime wiring. Clue
  texts are a deterministic function of the query source text.
* The English binding comes from the **human-locked** per-clue authority
  (`AIC_SearchV2_Phase2B_PerClueEnglish_Fixtures_HUMAN_REVIEWED_CANDIDATE_2026-08-25.jsonl`).
  Its manifest records `current_year_binding_resolved_count=41`,
  `current_year_binding_failed_count=0`,
  `binding_canonical_digest_validation="41/41 PASS"`. During the official pass the
  `PinnedLocalVinaiFallback` never fires.

```text
WHEN_DOES_QUERY_TEXT_BECOME_AVAILABLE = at workspace import (POST /workspace/{id}/import)
                                        or at operator paste (POST /workspace/{id}/query)
CAN_EMBEDDINGS_BE_COMPUTED_AT_IMPORT_TIME = true
CAN_THEY_BE_COMPUTED_ASYNCHRONOUSLY_BEFORE_SEARCH = true
WOULD_THAT_LATENCY_MOVE_OUTSIDE_THE_USER_PERCEIVED_SEARCH_BOUNDARY = true
IS_THAT_OPERATIONALLY_LEGITIMATE = conditional (see §8.4)
IS_IT_VALID_FOR_NOVEL_QUERIES = yes for the import path; no for paste-then-search-immediately
```

Case split:

| Case | Text known before Search? | Precompute helps? |
|---|---|---|
| A1 official query known only at runtime, pasted and searched immediately | no | **no** — falls back to runtime encode, latency unchanged |
| A2 imported BTC package, operator reviews then searches | yes | **yes** — genuine first-seen benefit |
| A3 frozen current-year benchmark set | yes | yes, but this is the benchmark-methodology case (§8.4) |
| A4 future unseen query via import | yes | yes, via the same path as A2 |

`backend/aic/query_intake.py` and `POST /workspace/{id}/import` establish that A2
is a real, implemented, distinct step in the operator lifecycle: BTC ships
`query-<id>-<type>.txt` files, the operator drops them, the preview table is
reviewed, and only then is `POST /workspace/{id}/query/{query_id}/search` called.

### 8.3 Projection

Precompute removes the sidecar encode term entirely rather than scaling it:

```text
removed at P95 = 6U + 3c = 6(330) + 30 = 2010.0 ms
new incremental = 2603.2306 - 2010.0 = 593.2 ms
FIRST_QUERY_P95_PROJECTION = 1637.6527 + 593.2 = 2230.9 ms
P95_PROJECTED_MARGIN_MS = +581.1
```

Sensitivity over the whole plausible `U` range:

| U (ms) | new incremental | projected P95 | margin to 2812 |
|---:|---:|---:|---:|
| 221 (band floor) | 1247.2 | 2884.9 | **-72.9** |
| 233.2 (break-even) | 1174.3 | 2812.0 | 0.0 |
| 280 | 893.2 | 2530.9 | +281.1 |
| 300 | 773.2 | 2410.9 | +401.1 |
| **330 (central)** | **593.2** | **2230.9** | **+581.1** |
| 344 (band top) | 509.2 | 2146.9 | +665.1 |
| 380 | 293.2 | 1930.9 | +881.1 |

Break-even is `U = 233.15 ms`. Both independent telemetry derivations (§6.2) put
`U` at 325–332 ms, ~40% above break-even, and the measured retrieval/materialization
costs rule out the alternative explanation (for `U` to fall to 233 ms,
materialization would have to consume ~400 ms; it measures 4 ms). The projection
also passes a relative reading: `2230.9 / 1637.6527 = 1.362x` the same-session OFF
control, against a ceiling that is `1.717x` that control.

**Stated plainly: the single quantitative risk to this recommendation is that the
true `U` is at the very bottom of the accepted band. Two independent derivations
and three measured stages say it is not.**

### 8.4 Precomputation methodology check

This is the part that must not be finessed. Precompute does **not** make the system
faster; it moves ~2010 ms of P95 encode work out of the search call and into the
import step. Whether that is a production improvement or timer-moving depends
entirely on the operator lifecycle:

* The real lifecycle is `import BTC → parse query → human initiates search`, and
  it is implemented as two distinct HTTP calls separated by human review.
  Preparation therefore has a real place to live, and the operator's *perceived*
  Search latency genuinely falls.
* Preparation cost is bounded and one-off per package: measured 63.03 s / 106.79 s
  per 100 queries per space; projected ~2 minutes for a 100-query package at clue
  granularity, ~30 s for the 25-query current-year set.
* Machine LOCK / human review semantics are preserved: preparation touches no
  authority, produces a digest-bound artifact, and is invalidated by any query edit.
* But if the operator imports and searches immediately, the work has nowhere to
  hide and latency reverts to today's.

```text
PRECOMPUTE_OPERATIONALLY_LEGITIMATE=conditional
  (legitimate for the import lifecycle A2/A4; provides nothing for A1)
PRECOMPUTE_BENCHMARK_METHODOLOGY_CHANGE_REQUIRED=true
  (the official promotion method must include preparation cost and must publish the
   zero-gap case; promoting on the current method would measure the timer, not the system)
```

## 9. Option B — faster text tower

### 9.1 Model facts (read from the pinned snapshot)

```text
MODEL=google/siglip2-so400m-patch14-384
REVISION=e8e487298228002f3d8a82e0cd5c8ea9c567f57f
WEIGHT_SHA256=9f4f4a49f908ef0c979bce8ff5a5c0e88882dc6c5dc4304387cbbd152558e2c2  (recomputed this session: MATCH)
TEXT_TOWER_PARAMS=707.78M      VISION_TOWER_PARAMS=428.23M
text_config: hidden 1152, 27 layers, intermediate 4304, heads 16, vocab 256000
EMBEDDING_DIM=1152             NORMALIZATION=L2 on get_text_features
TOKENIZER=SiglipProcessor, padding="max_length", truncation=True, fixed 64 tokens
```

Consequence, measured: **encode cost is independent of text length**. A 14-token
input measured 530.77 ms median and a 42-token input 537.11 ms in the same probe,
because `padding="max_length"` makes every encode a fixed 64-token forward. There
is no shorter-text win available, and SigLIP's fixed-length padding is semantically
required — it is how the model was trained.

**Can the text tower change without rebuilding the image corpus?** **No.** The
text tower must emit into the same embedding space as the indexed visual
embeddings. `build_encoder()` enforces `encoder.embed_space == corpus.embed_space`
and exits fatally otherwise; `Corpus` and `QueryEmbeddings` both carry
`embed_space` for exactly this reason. Any different model (B5 distilled tower, B6
smaller encoder) requires re-embedding all 177,321 keyframes and a full accuracy
re-validation — and the locked corpus is currently unavailable, so it cannot even
be rebuilt today. Only weight-preserving transformations (quantization, execution
backend) keep the space.

### 9.2 Measured variants (torch 2.12.0+cpu only; nothing installed)

| Variant | encode (ms, median) | speedup | mean cos vs fp32 | min cos | max abs diff | verdict |
|---|---:|---:|---:|---:|---:|---|
| fp32 production baseline | 307.46 / 276.08 | 1.000 | 1.0 | 1.0 | 0 | reference |
| bfloat16 weights | 5429.53 | **0.057** | 0.999959 | 0.999949 | 0.00188 | numerically fine, **17x slower** |
| dynamic int8, per-tensor | 172.52 | 1.782 | **0.8736** | 0.8574 | 0.2070 | **accuracy destroyed** |
| dynamic int8, per-channel | 214.71 | 1.286 | **0.8708** | 0.8299 | 0.2141 | slower *and* accuracy destroyed |
| `torch.compile` / inductor | n/a | n/a | n/a | n/a | n/a | **unavailable**: `Compiler: cl is not found` |

```text
B1_QUANTIZATION           ENCODE_SPEEDUP=1.782  NUMERICAL_MAX_DIFF=0.2070   EMBEDDING_COSINE_DIFF=0.1264   INDEX_REBUILD_REQUIRED=false  TOPK_EQUIVALENCE_VERIFIABLE=false
B2_REDUCED_PRECISION      ENCODE_SPEEDUP=0.057  NUMERICAL_MAX_DIFF=0.00188  EMBEDDING_COSINE_DIFF=0.000041 INDEX_REBUILD_REQUIRED=false  TOPK_EQUIVALENCE_VERIFIABLE=false
B3_TORCH_COMPILE          UNAVAILABLE on this platform (no MSVC toolchain)
B4_ONNXRUNTIME/OPENVINO   NOT INSTALLED; installing production deps is out of scope this session
B5_DISTILLED_TOWER        INDEX_REBUILD_REQUIRED=true
B6_SMALLER_ENCODER        INDEX_REBUILD_REQUIRED=true
B7_ARCH_SPECIFIC          no length-based win available (fixed 64-token padding)
```

A cosine of 0.87 between the quantized and fp32 query vector is not a rounding
difference; it is a different query. `TOPK_EQUIVALENCE_VERIFIABLE=false` for every
variant because the locked corpus is unavailable — but for int8 the drift is large
enough that top-K equivalence is implausible regardless. The drift is consistent
across per-tensor and per-channel weight observers, which points at activation
outliers in the text tower rather than at the weight quantizer; fixing that needs
SmoothQuant/AWQ-class calibration, i.e. new dependencies, and would still not reach
the required ratio.

RAM cost of the two weight-transforming variants, measured in the same process:
int8 conversion took RSS from 2291.30 → 3215.01 MiB (+923.71); a second bf16 model
took it to 4477.27 MiB (+2185.97). Both also defeat the memory-mapping property
noted in §13.

### 9.3 Required unit cost (the number every tower proposal must beat)

Non-encode sidecar increment at P95 = `2603.2306 - 6(330) = 623.23 ms`.

```text
CURRENT_UNIT_COST_MS=330            (official band 221-344; telemetry-solved 325-332)
TARGET_UNIT_COST_2812_MS=91.85      REQUIRED_UNIT_COST_SPEEDUP=3.59x
TARGET_UNIT_COST_2662_MS=66.85      REQUIRED_UNIT_COST_SPEEDUP=4.94x
TARGET_UNIT_COST_2612_MS=58.52      REQUIRED_UNIT_COST_SPEEDUP=5.64x
BEST_MEASURED_TOWER_OPTION=1.782x (dynamic int8, per-tensor) - and it fails accuracy
BEST_MEASURED_TOWER_OPTION_WITH_ACCEPTABLE_ACCURACY=none
```

Batching (1.41x accepted) combined with int8 (1.782x) is 2.51x at best, still short
of 3.59x, and still carries the 0.87 cosine. **No tower-preserving optimization
available without new dependencies reaches the required ratio.**

## 10. Option C — legacy/sidecar physical unification

The sidecar was added as a deliberate migration sidecar, so the suspicion of
duplicated physical work is well founded — but after fix B the remaining
duplication is close to zero, and the reason is textual, not architectural:

| Encoder input | legacy | sidecar |
|---|---|---|
| arm1 (CLIP) | whole-query `query_en` | per-clue `binding.query_en` |
| arm2 (so400m) | whole-query `query_en` | per-clue `binding.query_en` |
| arm3 (so400m) | whole-query `query_vi` | per-clue `clue.clue_text` |

These coincide only when a clue's text is byte-identical to the whole query — i.e.
single-clue queries. That is exactly the 22 so400m + 3 CLIP duplicates the profiler
found, and fix B already reuses all of them. The asymmetry is explained: arm3's
Vietnamese clue text equals the whole Vietnamese query far more often (≈19 cases)
than the per-clue English authority equals the whole-query English companion
(3 cases), because the locked per-clue English is a separately human-reviewed
string.

```text
LEGACY_SIDECAR_PHYSICAL_UNIFICATION_FEASIBLE=false (already exhausted by fix B)
P95_REDUCTION_ESTIMATE_MS=~0
SEMANTIC_RISK=n/a
IMPLEMENTATION_RISK=n/a
```

`PHYSICAL_COMPUTE_COUNT` vs `LOGICAL_RETRIEVAL_COUNT`: for a 3-clue query, 9
logical channel calls map to 9 physical searches and 9 physical encodes; only 0–2
of those encodes are ever exact repeats of legacy work, and fix B already reuses
those. There is no exact-operation reuse left to harvest, and approximate or fuzzy
reuse is excluded by contract.

## 11. Option D — retrieval topology, and Option E — index/corpus economics

Measured shares (§6.3): encode 77.2%, vector search 9.7%, post-search 1.7%.

**Option E is not worth pursuing as the primary fix.** The whole search stage is
252.8 ms of a 2603 ms increment. Even eliminating vector search entirely leaves
2350 ms, still 1176 ms over budget. The index is a dense brute-force matmul
(`features @ q` + `argpartition`) over 177,321×1152 float32 — 35.15 ms measured,
already efficient for its shape. No index change is justified by evidence.

**Option D likewise cannot reach the ceiling**, because every alternative topology
still needs one text vector per clue per embedding space, and the encode is the
cost. Recorded for completeness:

| Alternative | current semantics | proposed semantics | accuracy risk | top-K impact | requires new promotion/ablation |
|---|---|---|---|---|---|
| cheap first stage → bounded rerank | 3000-pool, boosted, 100 slots, per clue | narrower first stage | MEDIUM | changes candidate identity | true |
| shared candidate generation → per-clue scoring | independent pool per channel | one pool, per-clue rescoring | HIGH — per-clue provenance/accounting changes | yes | true |
| video-first → clue verification | frame-level throughout | two-stage | HIGH | yes | true |
| one encoder + multiple indexes | 2 spaces, 2 towers | — | — | — | does not remove any encode |
| reduce arms or clues per query | 3 arms × N clues | fewer | HIGH | yes | **forbidden without re-authorization** |

The only Option D variant with real headroom is trimming the sidecar's
3000-candidate pool and 100-slot dense fill, since the sidecar keeps only
`slots[:100]`: worth ~30 ms/call, ~200–290 ms/query. That is not needed given the
581 ms margin in §8.3, and it changes candidate identity. **Not bundled.**

```text
RETRIEVAL_TOPOLOGY_CHANGE_REQUIRED=false
```

## 12. Option F — performance ceiling governance

### 12.1 Exact provenance

`P0B-D016` in `docs/Plans/AIC_SearchV2_Phase0B_Human_Decision_Sheet_DRAFT_2026-08-25.md`
offered exactly these options: `2557_MS_OBSERVED_ROUNDED`, `2684_MS_PLUS_5_PERCENT`,
`2812_MS_PLUS_10_PERCENT`, `3068_MS_PLUS_20_PERCENT`, `CUSTOM`, `UNRESOLVED`. The
human chose `CUSTOM_2812_MS_HUMAN_APPROVED`.

```text
MEASURED_P95_MS=2556.1643      (Phase 0B, exact-current, Search V2 OFF, base ec4bdb9)
P95_LATENCY_CEILING_MS=2812
LATENCY_HEADROOM_MS=255.8357   LATENCY_HEADROOM_PERCENT=10.01
APPROVED_RULE="Warm production P95 ceiling là đúng 2812 ms trên exact reference
               environment; không tự động nới ceiling."
```

**What did 2812 represent?** A **relative regression allowance** — the Phase 0B
exact-current *production* (OFF) P95 plus 10% — pinned to an exact reference
environment. The options table itself describes +10% as "moderate candidate / có
thể chấp nhận regression nhỏ". It was explicitly separated from measured evidence
("Measured evidence remains separate from human policy ceilings"), and it is **not**
an absolute operator SLA: `P0B-D018` declined a cold-start ceiling as
`REFERENCE_ONLY_NO_GATE`, saying a separate ceiling should exist "chỉ nếu operator
startup SLO là requirement thật" — i.e. no operator throughput SLO was ever
established.

### 12.2 Does the supplemental workload invalidate the comparison?

Phase 0B measured an architecture that performs, per 25-query pass, 73 so400m and
25 CLIP text forwards. Phase 2B ON adds 93 so400m and 41 CLIP forwards — work that
did not exist in the measured baseline. A ceiling defined as "baseline + 10%" is by
construction a *no-regression* allowance for the same workload, not a budget for a
2.3x-larger encode workload. So:

```text
CEILING_REDERIVATION_TECHNICALLY_JUSTIFIABLE=true
CEILING_REDERIVATION_GOVERNANCE_REQUIRED=true
```

### 12.3 Separation of statements

* **A — what the architecture measures.** Current Phase 2B ON P95 is
  `4240.8833 ms`, `1428.8833 ms` over the locked ceiling. With Option A it projects
  to `~2230.9 ms`. Statement A does not depend on any ceiling.
* **B — what latency should be accepted.** `2812 ms` is human-locked and is not
  changed by this document. Re-deriving it is technically defensible but is a
  separate human decision.

**The recommendation in §14 does not require the ceiling to move.** Option F is
recorded as an available governance lever, explicitly *not* as the basis for
claiming the architecture passes. Should the human ever choose to open it, the
governance packet must contain: the original ceiling origin (§12.1), the old
architecture workload (73 + 25 forwards/pass), the new architecture workload
(+93 + 41 forwards/pass), the incremental required work (§6.3), the measured
first-query performance (§3), the human/operator latency impact, proposed new
ceiling candidates, the risk of accepting a slower Search V2, and the alternative
technical costs (§9.3, §15). The final decision remains human.

### 12.4 New P2 — the ceiling's reference environment is not reproduced

| | Phase 0B (ceiling basis) | Promotion rerun (gate evidence) |
|---|---:|---:|
| OFF P50 | 1356.393 | 1083.686 |
| OFF P95 | 2556.1643 | 1637.6527 |
| OFF max | 3685.9931 | 1908.6801 |
| ceiling / OFF P95 | 1.100x | 1.717x |

The OFF control moved by 918.5 ms (1.56x) and the distribution tightened sharply.
Under `P0B-D024` (`SEMANTIC_REPLAY_PLUS_PERFORMANCE_REMEASURE`) and the "exact
reference environment" pinning, this means the gate compared ON on one machine
state against a ceiling derived from another. This **does not excuse** the failure —
the promotion machine was *faster*, so the gap would be worse on the Phase 0B
reference machine — but it must be recorded, and the recommended promotion rerun
must capture OFF and ON in the same session (§17) and re-state both readings.

## 13. Resource impact

```text
PEAK_RSS_CEILING_MIB=4891  (unchanged, not modified by this document)
```

| Candidate | additional model residency | duplicate weights | new libraries | cache/artifact memory | worker/thread effects | RSS verdict |
|---|---|---|---|---|---|---|
| A precompute | none | none | none | 41 clues × (1152+1152+512) × 4 B ≈ **462 KiB**; ~1.8 MiB for a 100-query package | none | **neutral** |
| B1 int8 | quantized tower alongside fp32 during conversion | yes, transiently | none | — | none | measured **+923.71 MiB** |
| B2 bf16 | second full model | yes | none | — | none | measured **+2185.97 MiB** |
| B5/B6 new tower | new weights; old tower still needed for legacy arms until cutover | yes | possibly | — | none | high risk |
| D pool trim | none | none | none | — | none | small win |

The so400m tower must stay resident regardless of Option A, because legacy arm2/arm3
still encode at runtime. Option A therefore neither helps nor hurts RSS. Note from
the probes: safetensors is memory-mapped, so the 428.23M-param vision tower is never
paged in by the search process (RSS after full model load was 709.24 MiB, rising to
2290.23 MiB only once text encodes touched the text-tower pages). Any change that
forces full materialization — quantization included — loses that property, which is
a second, independent reason to reject Option B under a 4891 MiB ceiling.

```text
RECOMMENDED_ARCHITECTURE_PEAK_RSS_PROJECTION_MIB=unchanged from the A+B verified path
OFFICIAL_RSS_GATE_STILL_REQUIRED=true  (locked corpus unavailable; not re-run)
```

## 14. Concurrency impact

| Question | Option A (recommended) |
|---|---|
| Does it create new workers? | **No** — precompute runs on the existing persistent four-slot pool, from the import request |
| Does it create a queue? | **No** — `MAX_WAITING_NATIVE_TASKS=0` preserved; import precompute uses the same non-blocking `try_acquire` |
| Does it increase per-request slot occupancy? | **No** at search time (fewer native ops); at import time it occupies slots the same way any request does |
| Does it move model execution outside native admission? | **No** — precompute must go through the same admission path |
| Does it change timeout behavior? | **No** — per-channel timeout and late-completion lifecycle untouched |
| Does it create global mutable state? | **No process-wide cache.** It creates a **workspace-scoped, digest-bound, on-disk artifact** |
| Does it create cross-request reuse? | **Yes, deliberately and only via that artifact** — the one contract change, needing explicit human authorization |
| Does it change K=4? | **No** |
| Does it affect fairness? | Import-time precompute can occupy native slots concurrently with another operator's search. Must be bounded (§16 T6) |

```text
OPTION_A_REQUIRES_CONCURRENCY_CONTRACT_CHANGE=false  (K=4, zero-wait, timeout, late-commit all unchanged)
OPTION_A_REQUIRES_NEW_STATE_AUTHORIZATION=true       (request-spanning artifact; NOT a process-wide query cache)
OPTION_C_PARALLEL_ARMS=NOT PROPOSED
```

The distinction that matters, and that must survive review: a **cache** is keyed by
whatever happened to be searched before and rewards repetition; this **artifact** is
keyed by `(source_plan_digest, clue_id, clue_excerpt_sha256, encoder identity,
chunking mode)`, is produced deliberately for the queries of one workspace before
they are searched, and rewards preparation rather than repetition. It is
nevertheless cross-request state, and the standing rule forbids a process-wide query
cache, so it is raised as blocking open decision OD-1 rather than assumed.

## 15. Comparative scorecard

| | A precompute | B1 int8 tower | C distilled/smaller tower | D legacy/sidecar unification | E topology redesign | F ceiling re-derivation |
|---|---|---|---|---|---|---|
| FIRST_QUERY_LATENCY_GAIN | **HIGH** (import path) | MEDIUM | HIGH | ~0 | MEDIUM | none (policy) |
| REPEAT_QUERY_LATENCY_GAIN | HIGH | MEDIUM | HIGH | ~0 | MEDIUM | none |
| EXPECTED_P95_MS | **2230.9** | ~3419 | unknown until rebuilt | ~4241 | ~3950 | 4240.9 |
| P95_MARGIN_TO_2812 | **+581.1** | -607 | unknown | -1429 | -1138 | policy-dependent |
| RSS_EFFECT | neutral | +923.71 MiB measured | high risk | none | none | none |
| INDEX_REBUILD_REQUIRED | **false** | false | **true** | false | false | false |
| MODEL_CHANGE_REQUIRED | **false** | weights transformed | **true** | false | false | false |
| SEMANTIC_RISK | LOW (exact-identity binding) | **CRITICAL** (cos 0.87) | HIGH | none | HIGH | none |
| ACCURACY_RISK | LOW (bit-exact reuse achievable) | **CRITICAL** | HIGH | none | MEDIUM-HIGH | none |
| CONCURRENCY_RISK | LOW-MEDIUM (new artifact state) | LOW | LOW | none | MEDIUM | none |
| METHODOLOGY_RISK | **HIGH — must not hide preparation** | LOW | LOW | none | LOW | **HIGH** |
| IMPLEMENTATION_COMPLEXITY | MEDIUM | LOW | XL | n/a | L | none (docs) |
| TEST_COMPLEXITY | MEDIUM-HIGH | MEDIUM | XL | n/a | HIGH | LOW |
| ROLLBACK_COMPLEXITY | **LOW** (flag off → runtime encode) | LOW | HIGH | n/a | MEDIUM | LOW |
| TIME_TO_VALIDATE | **M** | S | XL | S | L | S |
| PROMOTION_RISK | MEDIUM (methodology) | **BLOCKING** (accuracy) | **BLOCKING** (no corpus) | n/a | HIGH | **BLOCKING** (human-only) |

### 15.1 Rejected options and why

* **B1/B2 quantization or reduced precision** — measured 1.782x (need 3.59x) with
  mean cosine 0.8736 vs fp32; per-channel is worse on both axes; bf16 is 17x slower.
  Rejected on *both* speed and accuracy.
* **B3 `torch.compile`** — inductor cannot build on this machine (`cl is not found`).
  Unavailable, not merely slow.
* **B4 ONNX Runtime / OpenVINO** — not installed; installing production dependencies
  is out of scope for this session. Recorded as EXTERNAL RESEARCH in §16, not as a
  measured option, and not compatibility-verified against the local implementation.
* **B5/B6 distilled or smaller tower** — different embedding space ⇒ full
  177,321-frame index rebuild ⇒ impossible today (locked corpus unavailable) and a
  complete accuracy re-validation. Not a Phase 2B remediation.
* **C legacy/sidecar unification** — exhausted by fix B; the remaining texts
  genuinely differ. ~0 ms available.
* **D/E topology and index economics** — encode is 77.2% of the increment; search is
  9.7%. Cannot reach the ceiling, and the variants that would help change candidate
  identity or remove clue work.
* **Process-wide embedding cache** — repeat-benchmark artifact, no first-seen
  benefit. Re-rejected.
* **Parallel arms / K change / top-K reduction / clue removal** — forbidden by the
  standing contract and not proposed.
* **F ceiling re-derivation as the primary answer** — technically justifiable (§12)
  but it is a human governance decision and must not substitute for a technical fix
  that exists.

## 16. EXTERNAL RESEARCH (clearly separated, not verified locally)

Not used in the decision; recorded so a future session does not have to rediscover
it. Local repository and pinned model identity remain the primary authority, and
none of this is claimed compatible until verified against the local implementation.

* CPU int8 for large transformer text towers generally requires outlier-aware
  calibration (SmoothQuant / AWQ / GPTQ-class) rather than plain dynamic
  quantization; this is consistent with the ~0.87 cosine measured here for both
  weight-observer variants.
* ONNX Runtime and OpenVINO are the usual CPU acceleration paths for SigLIP-family
  text towers and typically report ~1.5–3x over eager PyTorch CPU. Even the
  optimistic end of that range is below the 3.59x required, so a backend swap alone
  would not close this gate — it would at best reduce the preparation cost of
  Option A.
* Both would add a production dependency, a second weight artifact and a second
  numerical implementation to bind into the identity chain.

## 17. Selected recommendation

```text
RECOMMENDED_ARCHITECTURE=IMPORT_TIME_PRECOMPUTED_PER_CLUE_EMBEDDING_AUTHORITY
                         (Option A; runtime encode retained as fail-open fallback)
```

Rationale, one line each:

1. It is the only audited candidate that reaches the ceiling: projected P95
   `~2230.9 ms`, margin `+581.1 ms`, versus a required 3.59x tower speedup that no
   available option delivers.
2. It takes the encode term to zero instead of scaling it, so it is insensitive to
   the exact value of `U` across the whole plausible band (break-even 233 ms vs
   telemetry-solved 325–332 ms).
3. It preserves everything that is frozen: same model, same embedding space, same
   index, same top-K, same clue set, same evidence, same K=4 zero-wait contract,
   same provenance identity, OFF path bit-identical.
4. It reuses a hardened, already-reviewed artifact schema and an existing consumer
   seam (`query_embeddings.py`, `run_query_from_vector`).
5. It fails open: a missing, stale or mismatched artifact falls back to today's
   runtime encode, so the worst case is current latency, never worse.
6. Rollback is a flag.

**And the honest limits, which must travel with the recommendation:**

* It does **not** make the system faster. It moves ~2010 ms of P95 encode work from
  the search call into the import step. Total work is unchanged.
* It delivers no benefit in the paste-then-search-immediately path (A1).
* Promoting it under the *current* methodology would measure the timer, not the
  system. The promotion methodology **must** be amended (T9, §18) to include
  preparation cost and the zero-gap case, and that amendment is a human decision.

```text
PRECOMPUTE_FEASIBLE=true
PRECOMPUTE_OPERATIONALLY_LEGITIMATE=conditional
PRECOMPUTE_METHODOLOGY_CHANGE_REQUIRED=true
FIRST_QUERY_BENEFIT=true (import path A2/A4); false (immediate-paste path A1)
REPEAT_QUERY_BENEFIT=true
```

### 17.1 Required design

| Question | Answer |
|---|---|
| WHEN computation occurs | During `POST /workspace/{id}/import` (and on query create/update), before the operator can press Search |
| WHO owns the artifact | The workspace. One artifact directory per workspace, written atomically, never mutated in place |
| WHAT exact text identity binds it | `(source_plan_digest, clue_id, clue_excerpt_sha256, query_en_sha256, channel_id, embed_space, model_name, model_revision, weights_sha256, tokenizer_config_sha256, chunking_mode, dim, dtype, normalization, schema_version)` — plus `bundle_sha256` over the canonicalized metadata |
| HOW stale embeddings fail | Fail **closed** to the runtime encode path: any mismatch on any field above ⇒ artifact ignored for that clue, `physical_encoder_forward_count` increments, diagnostics record the miss reason. Never a silent substitution |
| HOW unseen queries are handled | Runtime encode, exactly as today. Precompute is an accelerator, never a precondition |
| HOW the latency timer should treat preparation | Preparation is reported as a separate, named measurement alongside search P50/P95, and the promotion record must publish both |
| WHAT happens if import and Search are immediate | Search does not block on preparation. It encodes at runtime and pays today's latency. This case must be measured and published, not hidden |
| HOW long preparation takes | Measured artifacts: 63.03 s and 106.79 s for 100 queries per space. Projected Phase 2B per-clue cost for a 100-query package: ~164 clues × (1 CLIP + ~2.3 so400m forwards) ≈ **~2 minutes**; for the 25-query current-year set, ~30 s |
| WHETHER operator UX improves | Yes in the A2 lifecycle: the operator waits ~2 min once at import instead of ~2 s extra on every search |
| WHETHER official promotion methodology must include preparation | **Yes. Mandatory.** |

## 18. Implementation plan

Not authorized by this document. Handoff-ready for a new implementation agent.

```text
IMPLEMENTATION_TASK_COUNT=9
PRODUCTION_CHANGE_ALLOWED_ONLY_AFTER=HUMAN_IMPLEMENTATION_AUTHORIZATION
```

### T1 — Per-clue embedding artifact schema
* **GOAL** Extend the artifact contract from query-keyed to clue-keyed with full encoder identity.
* **FILES / SYMBOLS EXPECTED** new `backend/aic/search_v2/clue_embeddings.py`; reuse helpers from `backend/aic/query_embeddings.py` (`bundle_digest`, `sha256_file`, the `RESERVED_META_KEYS` pattern). Do **not** modify `query_embeddings.py` behavior.
* **INPUT CONTRACT** clue rows `(source_plan_digest, clue_id, clue_excerpt_sha256, channel_id, vector_text, chunking_mode)`.
* **OUTPUT CONTRACT** `clue_embeddings.npy` + `.meta.json`; `schema_version=1`; `features_sha256`; `bundle_sha256`; encoder identity block including `model_revision` and `weights_sha256`.
* **DEPENDENCIES** none. **PRODUCTION CHANGE** additive, unreferenced at runtime.
* **TESTS** round-trip; every identity-field mismatch rejected; tampered row→clue mapping rejected; non-normalized vectors rejected; `extra` cannot overwrite reserved keys.
* **RESOURCE TEST** n/a. **SEMANTIC TEST** n/a. **ACCURACY TEST** n/a.
* **DONE CRITERIA** the artifact fails its own loader on every mutation class.
* **REVIEW GATE** schema review. **ROLLBACK** delete file.

### T2 — Offline producer
* **GOAL** Build the artifact for a set of queries using the exact pinned towers.
* **FILES** new `scripts/aic_precompute_clues.py`.
* **INPUT CONTRACT** query source texts + `PerClueEnglishResolver`.
* **OUTPUT CONTRACT** T1 artifact + a producer report (per-clue counts, encode seconds, tower identity with recomputed `weights_sha256`).
* **DEPENDENCIES** T1. **PRODUCTION CHANGE** none (script).
* **TESTS** deterministic given fixed inputs; refuses to write if any clue fails to resolve; `weights_sha256` recomputed, never asserted from metadata.
* **RESOURCE TEST** peak RSS during production recorded.
* **DONE CRITERIA** produces a loadable artifact for the 25 current-year queries.
* **REVIEW GATE** producer review. **ROLLBACK** delete script.

### T3 — Fail-closed loader + lookup
* **GOAL** Resolve one clue+channel to a vector, or miss.
* **FILES** `backend/aic/search_v2/clue_embeddings.py`.
* **INPUT CONTRACT** the same identity tuple used at production time.
* **OUTPUT CONTRACT** `lookup(...) -> np.ndarray | None`; returns a **fresh writable copy**; returns `None` (never raises into the search path) on any identity mismatch, recording a typed miss reason.
* **DEPENDENCIES** T1. **PRODUCTION CHANGE** additive, still unreferenced.
* **TESTS** each mismatch class returns `None` with the right reason; returned arrays never alias; two lookups are independent.
* **DONE CRITERIA** no mismatch can ever return a vector. **ROLLBACK** unreferenced.

### T4 — Runtime consumption seam
* **GOAL** Let `run_query` consume a supplied vector instead of encoding, without changing anything after the encode.
* **FILES / SYMBOLS** `backend/aic/service.py` — `run_query(..., precomputed_vector=None)`, `run_arm`, `_search_v2_visual_channel`. Mirror the existing `RequestEmbeddingCache` seam shape.
* **INPUT CONTRACT** optional vector; `None` ⇒ today's behavior exactly.
* **OUTPUT CONTRACT** identical `list[SlotFrame]` to a freshly encoded run given the same vector.
* **CRITICAL CONTRACT** the vector is consumed **inside** the normal channel invocation, inside native admission, holding the same `_encoder_lock`. No model work is hoisted; K=4 / timeout / late-commit untouched.
* **DEPENDENCIES** T3. **PRODUCTION CHANGE** yes — the one real runtime edit.
* **TESTS** with a vector supplied, `physical_encoder_forward_count` is 0 for that channel and slots are identical; `enable_search_v2=False` path byte-identical; OFF path unchanged.
* **SEMANTIC TEST** Phase1B/1C/2A mismatch counts remain 0.
* **ACCURACY TEST** per §19 bit-exactness gate.
* **REVIEW GATE** P0 review of the OFF path. **ROLLBACK** parameter defaults to `None` ⇒ today's behavior.

### T5 — Import-time preparation
* **GOAL** Produce the workspace artifact during import.
* **FILES** `backend/api/aic_workspace_routes.py::import_queries`, `create_query`, `update_query`; `backend/aic/workspace.py`.
* **INPUT CONTRACT** imported query texts. **OUTPUT CONTRACT** workspace artifact + preparation status in the import response.
* **CONTRACT** preparation is best-effort and never fails the import.
* **DEPENDENCIES** T2, T3. **PRODUCTION CHANGE** yes, behind a flag.
* **TESTS** import succeeds when preparation fails; artifact appears for every imported query; editing a query invalidates its clue rows.
* **DONE CRITERIA** a fresh import yields a complete artifact and a truthful status.
* **ROLLBACK** feature flag `experimental_search_v2_precompute=false`.

### T6 — Bounded preparation concurrency
* **GOAL** Preparation must not starve a concurrent operator search.
* **FILES** `backend/aic/search_v2/runtime.py` callers only; no change to the pool or admission primitives.
* **CONTRACT** preparation uses the existing four-slot pool through the existing non-blocking admission, never queues, and yields between clues; `MAX_WAITING_NATIVE_TASKS=0` preserved.
* **DEPENDENCIES** T5.
* **TESTS** a search issued during preparation still admits; capacity/slot-leak tests extended to the preparation caller; no double release.
* **RESOURCE TEST** thread and RSS slope during preparation.
* **REVIEW GATE** concurrency review against the verified A-invariants.
* **ROLLBACK** flag.

### T7 — Diagnostics and honesty counters
* **GOAL** Make preparation visible and un-hideable.
* **OUTPUT CONTRACT** per request `precomputed_vector_hit_count`, `precomputed_vector_miss_count` + typed reasons, `physical_encoder_forward_count`; per workspace `preparation_seconds`, `prepared_clue_count`, artifact digest.
* **DEPENDENCIES** T4, T5.
* **TESTS** counters sum to logical channel calls; a hit never changes logical accounting.
* **DONE CRITERIA** a promotion record cannot be produced without these fields.
* **ROLLBACK** additive.

### T8 — Flags and defaults
* **GOAL** Everything off by default.
* **CONTRACT** `experimental_search_v2` stays `false`; the precompute flag is separate and also `false`. No production default changes.
* **TESTS** default-off asserted; both flags independently togglable.
* **REVIEW GATE** defaults review. **ROLLBACK** n/a.

### T9 — Promotion harness methodology amendment
* **GOAL** Measure and publish preparation, and the zero-gap case.
* **FILES** the Phase 0B-compatible promotion harness / measurement tooling.
* **OUTPUT CONTRACT** three published measurement classes — PREPARED-FIRST-SEEN, UNPREPARED-FIRST-SEEN (zero gap), REPEATED — plus preparation wall-clock.
* **DEPENDENCIES** OD-2 approved.
* **DONE CRITERIA** the promotion record cannot be produced without preparation cost in it.
* **REVIEW GATE** human approval of the amended methodology **before** any promotion run.
* **ROLLBACK** n/a (measurement only).

## 19. Test / ablation plan

Ladder — each rung is a separate gate, and none may be skipped:

| Rung | Change | P95 | RSS | recall/accuracy | semantic invariants | concurrency | candidate/evidence identity |
|---|---|---|---|---|---|---|---|
| 0 | baseline current Phase 2B (A+B) | record | record | record | 1B/1C/2A = 0 | K=4 | record |
| 1 | T4 seam wired, artifact absent | **must equal rung 0** | equal | equal | 0 | K=4 | equal |
| 2 | artifact present, current-year set | ≤2812 target | ≤4891 | **must be identical** | 0 | K=4 | equal |
| 3 | preparation under concurrent search | no starvation | ≤4891 | equal | 0 | `MAX_WAITING=0` | equal |
| 4 | zero-gap (import→search immediate) | = rung 1 | equal | equal | 0 | K=4 | equal |

Accuracy measurement. Because Option A reuses **the same tower on the same text**,
the correct acceptance bar is not "close" but **bit-exact**:

* **Primary gate — exact vector equality.** For every clue and channel, the
  precomputed vector must be `np.array_equal` to the vector the runtime tower
  produces for the same input on the same machine, or the artifact is rejected.
  If bit-exactness proves unattainable across BLAS/threading configurations, the
  fallback bar is cosine ≥ 0.9999999 **and** identical top-100
  `(video_id, frame_idx)` ordering per channel — never a looser bar (OD-6).
* **Retrieval preservation.** Per-clue top-K overlap = 100%, video recall unchanged,
  score drift = 0 under the primary gate.
* **Named cases that must be re-checked explicitly:** q16 (TRAKE authority
  amendment, 3 events / 3 submission frame ids), q8/q14 (duplicate text, separate
  query identities — must remain separate artifact rows), q12 (upstream-limited,
  zero OCR calls), q22 (the sole `partial` plan, ASR `requested_unavailable`),
  OCR-heavy and multi-shot cases, and hard negatives.
* Current-year data is the only current-year authority. Historical data is
  supplementary evaluation only and is never treated as current-year authority.

## 20. Independent review plan

No same-agent self-certification for final promotion. An independent reviewer must
verify, from exact artifacts and not from any report:

1. **Lineage** — base SHA, direct commit chain, no rebase/amend, no force.
2. **Scope** — production diff confined to the declared allowlist; `.gitattributes`,
   Phase 1B/1C/2A, frozen authorities and fixtures unchanged (re-hash them).
3. **OFF path is bit-identical** — the single highest-value check.
4. **Semantic invariants** — Phase1B/1C/2A mismatch = 0 recomputed, not quoted.
5. **Model/artifact identity** — recompute `weights_sha256` and the artifact
   `features_sha256` / `bundle_sha256`; confirm every mismatch class fails closed by
   executing each one.
6. **Bit-exact vector reuse** — independently re-encode a sample and compare arrays.
7. **First-query latency** — PREPARED and UNPREPARED classes, reported separately.
8. **Repeat-query latency** — reported separately; confirm no process-wide cache
   exists.
9. **RSS** — full-process peak vs 4891 MiB; confirm no duplicate weights.
10. **K=4 behavior** — `PHASE2B_NATIVE_MAX_IN_FLIGHT=4`,
    `MAX_WAITING_NATIVE_TASKS=0`, capacity exhaustion starts zero native work, slot
    returns before capacity release, no leak, no double release — re-run against the
    preparation caller too.
11. **Timeouts** — caller timeout does not release capacity early; late completion
    allowed; late commit = 0.
12. **Candidate/evidence preservation** — counts, ordering, provenance, `official_n`.
13. **Accuracy/recall** — per §19, including q16 / q8 / q14 / q12 / q22.
14. **Frozen authorities** — unchanged, re-hashed.
15. **Preparation cost is published**, not hidden.
16. **Primary safety** — full backend suite, lint, format check.

## 21. Promotion plan

Preconditions: implementation complete; independent review PASS; **exact locked
runtime data restored and digest-verified (§23)**; **human approval of the amended
methodology (T9 / OD-2)**.

Exact Phase 0B-compatible method, unchanged: semantic replay; OFF = 25 queries,
1 warmup, 75 measured, 3 repetitions/query; ON = same exact method; nearest-rank
P50/P95; process RSS sampled at 50 ms; report P50, P95, max, peak RSS. OFF and ON
must be captured in the same session (§12.4).

Added classification — mandatory, and the promotion record is invalid without it:

```text
CLASS_1_PREPARED_FIRST_SEEN     artifact built at import; each query searched for the first time
CLASS_2_UNPREPARED_FIRST_SEEN   zero gap; no artifact; runtime encode  (expected ~= today)
CLASS_3_REPEATED                repeat searches after warmup           (reported, never the gate)
PREPARATION_WALL_CLOCK_SECONDS  published alongside, per package
```

**Gate = CLASS_1 for the operator lifecycle, with CLASS_2 published as the worst
case.** CLASS_3 is never the basis of a pass. Preparation cost is never hidden.

Success gates (all required): semantic replay PASS; Phase1B mismatch = 0; Phase1C
mismatch = 0; Phase2A mismatch = 0; q16 correct; English authority exact; OCR
authority correct; candidate/evidence invariants PASS; **P95 ≤ 2812 ms**; **peak RSS
≤ 4891 MiB**; no K=4 regression; no timeout regression; no frozen-authority change;
primary safety PASS.

New architecture-specific quality gates: bit-exact vector reuse; every artifact
mismatch class fails closed; preparation does not starve concurrent search;
preparation cost published; CLASS_2 published.

## 22. Rollback plan

| Level | Action | Effect |
|---|---|---|
| 0 | delete/rename the workspace artifact | every clue misses ⇒ runtime encode ⇒ today's behavior |
| 1 | `experimental_search_v2_precompute=false` | no artifact read or written |
| 2 | `experimental_search_v2=false` (current default) | sidecar off entirely; OFF path |
| 3 | revert T4–T7 commits | code returns to `1d68109` behavior |

Rollback is non-destructive at every level, requires no data migration, and level 0
is available to an operator at runtime.

## 23. Locked-data recovery requirement

```text
LOCKED_RUNTIME_DATA_AVAILABLE=false
data/aic_corpus                  FILES=0
data/aic_corpus_so400m_reshot    FILES=0
data/media-info-aic25-b1         FILES=0
```

Independently re-confirmed this session, including the near-miss copy:
`data/aic_corpus_siglip2_so400m/meta.json` records
`features_sha256=34c698e0…9686f`, which **matches** the locked arm2/3 features
digest, but `rows_sha256=d2a7abed…0859c6` against the locked
`0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532` — **mismatch**.
It must not be substituted. Nothing was repopulated, downloaded or mutated.

What **is** intact and verified: the pinned so400m weights.
`D:\hf-cache\hub\models--google--siglip2-so400m-patch14-384\blobs\9f4f…e2c2`,
4,544,143,072 bytes, SHA-256 recomputed this session =
`9f4f4a49f908ef0c979bce8ff5a5c0e88882dc6c5dc4304387cbbd152558e2c2` = locked
`ARM2_ARM3_MODEL_WEIGHT_SHA256`. **MATCH.** Revision
`e8e487298228002f3d8a82e0cd5c8ea9c567f57f`. The tower needed to *produce* the
recommended artifact is therefore available even though the corpora are not.

Required assets and their authoritative digests:

| Asset | Authority | Possible source on this machine |
|---|---|---|
| arm1 CLIP corpus, 177321×512 | features `b906a7ec…fb933`, rows `debaed2a…70f4c` | `data/clip-features-32-aic25-b1.zip` (168,173,583 B) is the upstream input, **not** the built corpus |
| arm2/3 so400m corpus, 177321×1152 | features `34c698e0…9686f`, rows `0604b3bf…74532` | features present in the non-equivalent copy; **rows.jsonl must be recovered or rebuilt** |
| object index | `67d17af8…b28f5` | `data/objects-aic25-b1.zip` (640,116,970 B) upstream input |
| media-info, 873 files | tree `637f32c8…1fcb5` | `data/media-info-aic25-b1.zip` (1,111,755 B) |
| keyframe map | — | `data/map-keyframes-aic25-b1.zip` (1,604,272 B) |
| all 8 corpus files | tree `aae11fce…41aa37`, 1,238,094,371 bytes | — |
| per-file identity | `runs/search_v2_phase0b/20260825T1007_ec4bdb9/input_identity_manifest.json`, SHA-256 `f603024b…481f46` | present |
| arm1 model | revision `a6f597a30f7b82c51704746581f9a4e41421e878`, weights `e6d1bd77…b7e31` | HF cache |
| arm2/3 model | revision `e8e4872…7f57f`, weights `9f4f4a49…e2c2` | **verified present** |

Safe procedure, to be executed in a separate authorized session:

1. **Locate** read-only. Search for exact-byte copies; never accept a near match.
2. **Verify** every file against `input_identity_manifest.json`, then the two tree
   digests, before anything is used.
3. **Mount** into an isolated runtime location; do not repopulate primary in place.
4. **Revalidate** — recompute `features_sha256` / `rows_sha256` and the tree digests
   after mounting.
5. **Never mutate** the authority. If only `rows.jsonl` is missing, rebuilding it
   must reproduce `0604b3bf…74532` exactly or the result is not the locked corpus.
6. No destructive recovery, no silent download, no substitution.

Until this completes: no official promotion benchmark, no exact top-K equivalence
claim, no fabricated real replay. Component-level measurement (as done here)
remains valid.

## 24. Pre-mortem

Assume the chosen latency architecture failed after implementation.

| # | Cause | Early detection | Prevention | Rollback |
|---|---|---|---|---|
| 1 | Precomputed vector is not bit-identical to the runtime encode (BLAS/threading nondeterminism) | T4 exact-equality test fails in CI | Make bit-exactness the artifact acceptance gate at production time (T2); pin thread counts in the producer | Level 1 flag |
| 2 | Preparation merely moved the cost; operator sees no gain because the import→search gap is ~0 | CLASS_2 measurement in T9 | Publish CLASS_2 as the worst case from the start; never gate on CLASS_1 alone | Level 1 |
| 3 | `U` is really at the band floor (221 ms) and precompute leaves P95 at ~2885 ms | Rung-2 ablation P95 | Two independent telemetry derivations already put `U` at 325–332; re-derive on the promotion machine before promoting | Level 1; escalate to §12 governance |
| 4 | Artifact goes stale after a query edit and a wrong vector is served | Identity-mismatch tests; `precomputed_vector_miss_count` reasons | Fail **closed** to runtime encode on any mismatch; bind `clue_excerpt_sha256` + `query_en_sha256` + model digests | Level 0 |
| 5 | The artifact is judged a process-wide query cache and refused at review | Review gate | Design and document it as a workspace-scoped digest-bound artifact (§14); obtain OD-1 **before** implementing | Level 1 |
| 6 | Preparation starves a concurrent operator search | T6 concurrency tests | Non-blocking admission, no queue, yield between clues | Level 1 |
| 7 | Exact locked corpus, once restored, reveals a semantic difference | Rung-2 on the real corpus | Bit-exact vector gate makes retrieval identical by construction; verify anyway | Level 1 |
| 8 | RSS regresses from artifact/producer memory | Rung-2/3 RSS sampling | Artifact is ~462 KiB; producer runs within the same process budget | Level 1 |
| 9 | Legacy and sidecar diverge because only the sidecar is precomputed | Rung-1 OFF-identity test | Legacy path untouched by design; assert byte-identical OFF | Level 2 |
| 10 | The 581 ms margin disappears under promotion-machine noise | Compare the OFF control against Phase 0B (§12.4) | Margin is ~3.9x the 150 ms requirement; publish both absolute and relative readings | §12 governance |
| 11 | Current-year accuracy falls | §19 accuracy gates incl. q16/q8/q14/q12/q22 | Bit-exact reuse cannot change accuracy; test it rather than assume it | Level 1 |
| 12 | Promotion methodology amendment is refused by governance | Raise OD-2 **before** implementation | Treat the amendment as a precondition, not a deliverable | Do not promote; fall back to §12 |
| 13 | q8/q14 duplicate texts collapse into one artifact row and lose separate query identity | T1 schema tests | Key on `clue_id` + `source_plan_digest`, never on text alone | Level 0 |
| 14 | A new model revision silently invalidates every stored vector | Loader mismatch reason counter spikes to 100% | `model_revision` + `weights_sha256` are part of the key; misses are typed and visible | Level 0 |

The pre-mortem does not reveal an uncontrolled P0/P1 risk that invalidates the
recommendation. Items 2, 5 and 12 are governance-shaped and are hoisted into §25 as
blocking open decisions rather than carried as implementation risk.

## 25. Open decisions (human)

```text
OD-1 Authorize a workspace-scoped, digest-bound, request-spanning embedding
     artifact. This is NOT a process-wide query cache, but it IS cross-request
     state and the standing rule forbids the latter. REQUIRED BEFORE T1.
OD-2 Approve the amended promotion methodology (T9): preparation cost published,
     CLASS_1 / CLASS_2 / CLASS_3 reported separately, CLASS_3 never the gate.
     REQUIRED BEFORE ANY PROMOTION RUN.
OD-3 Confirm the operator lifecycle assumption: BTC packages are imported before
     searching (A2), so preparation has somewhere to live.
OD-4 Decide whether ceiling re-derivation (§12) proceeds as a SEPARATE governance
     item. It is technically justifiable and NOT required by the recommendation.
OD-5 Authorize the locked-data recovery session (§23) in its own session.
OD-6 Decide the accuracy bar if bit-exactness is unattainable across BLAS
     configurations (proposed fallback: cosine >= 0.9999999 AND identical top-100).
OD-7 Confirm the sidecar 3000-candidate pool / 100-slot dense fill stays as-is
     (Option D trim explicitly NOT bundled).
```

## 26. Decision quality gate

```text
EXACT_STATE_VERIFIED=true
LATENCY_BUDGET_RECONSTRUCTED=true
FIRST_QUERY_METRIC_EXPLICIT=true
REPEAT_QUERY_BIAS_EXPLICIT=true
PRECOMPUTE_FEASIBILITY_AUDITED=true
FASTER_TOWER_FEASIBILITY_AUDITED=true
LEGACY_SIDECAR_UNIFICATION_AUDITED=true
RETRIEVAL_TOPOLOGY_AUDITED=true
CEILING_PROVENANCE_AUDITED=true
RESOURCE_IMPACT_AUDITED=true
CONCURRENCY_IMPACT_AUDITED=true
ACCURACY_PLAN_DEFINED=true
OPTION_SCORECARD_COMPLETE=true
IMPLEMENTATION_PLAN_COMPLETE=true
INDEPENDENT_REVIEW_PLAN_COMPLETE=true
PROMOTION_PLAN_COMPLETE=true
ROLLBACK_PLAN_COMPLETE=true
PREMORTEM_COMPLETE=true
ARCHITECTURE_DECISION_READY=true
```

## 27. Session safety attestation

```text
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
PRODUCTION_DEFAULTS_CHANGED=false
SEARCH_V2_DEFAULT_ENABLED=false
PHASE3_IMPLEMENTED=false
CEILINGS_CHANGED=false
LOCKED_DATA_REPOPULATED=false
DEPENDENCIES_INSTALLED=false
PRIMARY_WORKTREE_WRITTEN=false
RESET_CLEAN_STASH_REBASE_AMEND_MERGE=none
PUSHED=false
MERGED=false
```

Measurement scripts used in this session live outside the repository, in the session
scratchpad, and are deliberately not part of this commit. Every number attributed to
this session is reproducible from the described shapes and the pinned model; every
number attributed to official telemetry is quoted, not re-measured.
