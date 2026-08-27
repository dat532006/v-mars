# AIC Search V2 — Phase 2B Post-Remediation Performance Evidence — Independent Review

Date: `2026-08-27`
Reviewer role: Independent Principal Performance Reviewer + Filesystem Safety Forensics Engineer
Review base: `6ffac18e9d29b8e5af5b582a8c70c4fe5a400390` (measurement docs checkpoint)

Mode: **review and forensics only.** No performance rerun, no semantic replay, no Search
execution, no harness/runtime/test/fixture/authority modification, no ceiling change, no
file restoration, no deletion, no Human Latency Decision Sheet, no Runtime GO, no Phase 3.

Every number below was recomputed from raw artifacts. Reports, manifests and the
measurement session's own `independent_recomputation.json` were treated as claims, never as
calculation input.

---

## 1. Authorization and lineage

All eight SHAs resolve. Ancestry was verified pairwise with `git merge-base --is-ancestor`.

```text
9b651aaac51d7ac09a19f55de5a8f88402a30ba5  docs(aic): decide Phase 2B latency architecture             10:49:29
110d76c1a4484b386a4ce987fa1c5a55f33eb4c3  docs(aic): record Phase 2B remeasurement semantic failure    12:29:51
0d7247eb5047ae41fc6d4fe00db28cef46b8e852  docs(aic): diagnose Phase 2B semantic replay failure         15:05:12
d840b9f05e585f91b7abb2047f6f12ed073d5770  docs(aic): record canonical harness remediation              15:26:45
f5824d93f4bf92e0c0dc8d15a0db9819c204b765  docs(aic): review canonical harness remediation              15:54:22
368e2e2c03f9e317ab2bd2f10f7b63f4f2c55726  docs(search-v2): record post-remediation semantic replay     17:21:38
adfa34a7d73790058b4ffb87964e771fa0cca601  docs(search-v2): review post-remediation semantic PASS       17:48:39
6ffac18e9d29b8e5af5b582a8c70c4fe5a400390  docs(search-v2): record post-remediation performance remeas. 18:26:07
```

Each link returned `ANCESTOR_OK`. `git rev-parse 6ffac18^` = `adfa34a…`, so the measurement
docs checkpoint is a direct child of the authorization checkpoint.

`git diff --name-only 9b651aa 6ffac18` returns **ten files, all under `docs/`**
(4 871 insertions, 0 deletions). Filtering out `^docs/` leaves an empty set.

```text
PERFORMANCE_AUTHORIZATION_SHA=adfa34a7d73790058b4ffb87964e771fa0cca601
PERFORMANCE_MEASUREMENT_DOCS_SHA=6ffac18e9d29b8e5af5b582a8c70c4fe5a400390
PERFORMANCE_MEASUREMENT_DOCS_PARENT=adfa34a7d73790058b4ffb87964e771fa0cca601
LINEAGE_VALID=true
NON_DOC_RUNTIME_DRIFT=none
```

`adfa34a` is the independent semantic-PASS review; it records `REVIEW_VERDICT=APPROVE` and
`PERFORMANCE_MEASUREMENT_AUTHORIZED=true` while explicitly withholding policy, Runtime GO
and Phase 3. The performance remeasurement was therefore authorized.

**Topology note.** The primary checkout `C:/Users/Admin/Code/AI Challenge` sits on branch
`Cuong/aic-prelim-r1` at `0cf6576…`, which is *not* a descendant of `6ffac18`. The Search V2
lineage lives entirely in sibling worktrees — the measured runtime in
`…-search-v2-postrem-performance-20260827T175632` at `9b651aa` (detached), the docs in
`…-search-v2-postrem-performance-docs-20260827T175825` at `6ffac18`. This is expected and is
why the primary was untouched throughout.

---

## 2. Raw artifact identities

SHA-256 was computed over every file in the evidence root **before** any analysis.

Evidence root: `C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_postrem_performance_20260827T175825`

| Mode | Artifact | Recomputed SHA-256 | Reported | Match |
|---|---|---|---|---|
| OFF | `summary.json` | `0e61baa471680434faf3fad99eff9517772ddf21815a74765eb6bacc30dc124d` | same | OK |
| OFF | `semantic_gate.json` | `7f8962a1af971848880b8994839a1eb32ec8607e6690f817759c6274c3ba63cd` | same | OK |
| OFF | `warmup_replay.jsonl` | `576d1115a90939a501ccd702cbb73d1388a88107b5b0235a89582859a4e87b98` | same | OK |
| OFF | `measured_timings.jsonl` | `d9c3b0e49a060cff43c0c021242f41512bb86a4a211a1b8a0ae84905ef9a523b` | same | OK |
| OFF | `rss_samples.jsonl` | `08b9424769036768bbcfbf67e80083cf21086d01ecb32de71f98bc85af6633fe` | same | OK |
| ON | `summary.json` | `f958a511ec26c5806e8d9f3a5beaabb72ec074d04b91def80365a5dc0303f414` | same | OK |
| ON | `semantic_gate.json` | `6476483c5280db1410f0d7c4e131c30e71bf249608d1650cf23c3d59c4bf8451` | same | OK |
| ON | `warmup_replay.jsonl` | `f945d9ea81b97b389d0b3237c8c523184951ee6e384e8cbe844e24a70e552ffc` | same | OK |
| ON | `measured_timings.jsonl` | `a13d27113cd313c4d1bd607db42c47d94aadacd8313491a58a391da0b456d7bb` | same | OK |
| ON | `rss_samples.jsonl` | `f567625ffba3c79093ccab63f188ab14ade68718b01adc0220de9cd26f9b3ee0` | same | OK |

The root holds **33 files** in total. Beyond the ten above it contains the two environment
audits, five primary-fingerprint captures (`before`, `after_off`, `after_on`,
`after_docs_checkpoint`, `final`) with their stdout/stderr, and the measurement session's own
`analyze_performance_evidence.py` / `independent_recomputation.json`. All five primary
fingerprint JSONs share one hash,
`89d3ad980e79b6c4d966b0013ac6817e9cf590435a970eec9b70cd64fb6104c2`, proving the primary was
byte-identical at every checkpoint. All seven `.stderr` files are zero-length (`e3b0c442…`,
the empty-string digest).

```text
RAW_ARTIFACT_COUNT=33
RAW_ARTIFACT_HASH_MATCH_COUNT=10
RAW_ARTIFACT_HASH_MISMATCH_COUNT=0
```

Also located and read: `environment_before_off.json` / `environment_before_on.json`
(locked-input + environment audits, 881 corpus/media entries and 21 model files each), the
four primary fingerprint pairs, and `session_paths.txt` in the preserved rejected root
`…_20260827T175632`. **No stdout/stderr from the harness processes themselves and no launch
log exist in the evidence root** — see Finding P2-5.

---

## 3. Harness identity

```text
path   = C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_governance_remeasure_20260827T121723/canonical_promotion_measure.py
SHA256 = e4250ef9ac6fbeece7be1bf7cd2a186405c89bf8f9f923f934ae83b5489f7207   (expected: identical)
BYTES  = 47467                                                              (expected: identical)
LINES  = 1127                                                               (expected: identical)
mtime  = 2026-08-27 15:21:13.042522900 +0700
```

The file's last modification time (15:21:13) precedes the OFF launch (17:59:07) by more than
two and a half hours and has not moved since; the manifest's recorded `sha256_before` and
`sha256_after` are both this exact digest.

```text
HARNESS_IDENTITY_MATCH=true
HARNESS_UNCHANGED_DURING_MEASUREMENT=true
```

---

## 4. Methodology reconstruction

Reconstructed by reading the harness source, not by trusting the `protocol` block it emits.

| Property | Required | Source of proof | Verdict |
|---|---|---|---|
| warmup = 1 full 25-query pass | yes | line 898 `set_phase("warmup_pass")`, single `for … in benchmark` loop | OK |
| measured_passes = 3 | yes | line 985 `for pass_index in range(1, args.measured_passes + 1)`, CLI default `3` | OK |
| samples = 75/mode | yes | 3 x 25; recount returns exactly 75 rows | OK |
| source order 1..25 | yes | passes iterate `benchmark` directly; ordinals verified `[1..25]` in every pass | OK |
| clock = `time.perf_counter_ns` | yes | lines 638/640 bracket the route call | OK |
| route boundary unchanged | yes | `started_ns` … `aic_routes.aic_search(request)` … `ended_ns`, nothing between | OK |
| nearest-rank percentile | yes | line 269 `nearest_rank`, `math.ceil(percentile * len(ordered))` | OK |
| P95 rank for 75 = 72 | yes | `ceil(0.95 x 75) = ceil(71.25) = 72` | OK |
| no interpolation | yes | `nearest_rank` indexes the sorted list directly | OK |
| no retry | yes | measured pass is a bare list comprehension; a failure raises | OK |
| no exclusion | yes | no filter between capture and `timing_summary` | OK |
| same route PID RSS | yes | `RssSampler.__init__` -> `psutil.Process(os.getpid())` inside the route process | OK |
| RSS interval 50 ms | yes | line 887 `RssSampler(interval_ms=50)` | OK |
| official RSS = measured passes only | yes | line 1017 `row["phase"].startswith("measured_pass_")` | OK |
| ON uses this session's OFF warmup | yes | line 908 `if args.off_warmup is None: raise`; corroborated below | OK |
| frozen query types | yes | type read from the pinned authority blob `38c3f34a…` | OK |
| q16 TRAKE `n_events=3` | yes | line 507 `n_events=len(events_vi)`; both summaries record `q16_clue_count = 3` | OK |

```text
METHODOLOGY_RECONSTRUCTION_PASS=true
```

Two behaviours that look like anomalies but are correct by design, verified in source:

* `service_search_invocation_count` sums to **72, not 75**, in *both* modes. Line 646 sets
  `expected_capture = 0 if query["type"] == "trake" else 1`: TRAKE routes through
  `trake_search`, not `AicSearchService.search`. The missing three are q16 x 3 passes, and
  the deficit is identical OFF and ON, so the route boundary is symmetric.
* `legacy_route_invocation_count` sums to exactly **75** in both modes — one legacy route
  invocation per measured query, as required.

**Independent corroboration that ON consumed this session's OFF warmup.** Rather than trust
the CLI argument, both warmup files were compared row-by-row: the 25 `query_id`s are in the
same order, and `production_results_sha256` and `production_identity_sha256` are equal for
all 25 pairs. OFF warmup carries 0 sidecars and 0 native requests; ON warmup carries 25
sidecars and 130 native requests. That is exactly the OFF-baseline-preserving relationship
`validate_on` enforces.

---

## 5. OFF timing — full independent recomputation

Structural integrity of `off/measured_timings.jsonl`:

```text
ROW_COUNT=75
PASS_COUNTS={measured_pass_1: 25, measured_pass_2: 25, measured_pass_3: 25}
DISTINCT_QUERY_IDS=25
DUPLICATE_PASS_QUERY_PAIRS=0
MISSING_SAMPLES=0
FROZEN_SOURCE_ORDER_OK=true          (ordinals 1..25 in every pass, identical id sequence)
DEGRADED_TRUE_COUNT=0
NS_MS_INCONSISTENT_COUNT=0           (production_duration_ns/1e6 == production_duration_ms, all 75)
```

Statistics over `production_duration_ms`:

```text
OFF_SAMPLE_COUNT=75
OFF_MIN_MS=718.8706
OFF_MEAN_MS=2437.1120346666667
OFF_MEDIAN_MS=2148.4309
OFF_P50_MS=2148.4309          (nearest rank 38)
OFF_P90_MS=4411.1070          (nearest rank 68)
OFF_P95_MS=5621.9167          (nearest rank 72)
OFF_P99_MS=9013.2861          (nearest rank 75)
OFF_MAX_MS=9013.2861
OFF_STDDEV_MS=1403.5088       (sample, n-1)   |  1394.1207 (population)
OFF_CV=0.575890               (sample)        |  0.572038  (population)
OFF_SUMMARY_MATCH=true
```

Every value the summary reports (`sample_count`, `min`, `median`, `p50`, `p95`, `max`) is
reproduced bit-for-bit from the raw rows. `summary.json` was not used as an input.

---

## 6. ON timing — full independent recomputation

```text
ROW_COUNT=75
PASS_COUNTS={measured_pass_1: 25, measured_pass_2: 25, measured_pass_3: 25}
DISTINCT_QUERY_IDS=25
DUPLICATE_PASS_QUERY_PAIRS=0
MISSING_SAMPLES=0
FROZEN_SOURCE_ORDER_OK=true
DEGRADED_TRUE_COUNT=0
NS_MS_INCONSISTENT_COUNT=0
SIDECAR_INVOCATION_SUM=75            (exactly one advisory sidecar per measured query)
```

```text
ON_SAMPLE_COUNT=75
ON_MIN_MS=936.0845
ON_MEAN_MS=4833.015310666667
ON_MEDIAN_MS=4142.6774
ON_P50_MS=4142.6774           (nearest rank 38)
ON_P90_MS=8049.2689           (nearest rank 68)
ON_P95_MS=11254.9410          (nearest rank 72)
ON_P99_MS=14079.0409          (nearest rank 75)
ON_MAX_MS=14079.0409
ON_STDDEV_MS=2758.0446        (sample, n-1)   |  2739.5959 (population)
ON_CV=0.570667                (sample)        |  0.566850  (population)
ON_SUMMARY_MATCH=true
```

Both modes have an almost identical coefficient of variation (0.576 vs 0.571). The spread is
not an ON-specific property; it is a property of the machine on which both ran.

---

## 7. Pass-level distributions — the aggregate P95 is not what it looks like

Per-pass nearest-rank percentiles for n = 25 use rank 23 (P90), 24 (P95), 25 (P99).

**OFF**

| Pass | n | mean | P50 | P90 | P95 | max | CV |
|---|---:|---:|---:|---:|---:|---:|---:|
| measured_pass_1 | 25 | 2097.7164 | 2067.1319 | 3857.9326 | **4411.1070** | 5423.5318 | 0.590 |
| measured_pass_2 | 25 | 2106.5609 | 2123.5720 | 2731.3445 | **2793.9986** | 2806.6683 | 0.223 |
| measured_pass_3 | 25 | 3107.0589 | 2422.3426 | 5870.8549 | **6232.4867** | 9013.2861 | 0.612 |

**ON**

| Pass | n | mean | P50 | P90 | P95 | max | CV |
|---|---:|---:|---:|---:|---:|---:|---:|
| measured_pass_1 | 25 | 4998.7060 | 3915.9278 | 9823.8078 | **12810.7016** | 12831.8403 | 0.623 |
| measured_pass_2 | 25 | 4775.7998 | 4124.5334 | 8929.4988 | **9301.6141** | 14079.0409 | 0.595 |
| measured_pass_3 | 25 | 4724.5401 | 4910.4891 | 7583.7603 | **7689.0020** | 11254.9410 | 0.503 |

```text
OFF_PASS1_P95_MS=4411.1070
OFF_PASS2_P95_MS=2793.9986
OFF_PASS3_P95_MS=6232.4867
ON_PASS1_P95_MS=12810.7016
ON_PASS2_P95_MS=9301.6141
ON_PASS3_P95_MS=7689.0020

IS_OFF_TAIL_CONCENTRATED_IN_ONE_PASS=YES (measured_pass_3)
IS_ON_TAIL_CONCENTRATED_IN_ONE_PASS=NO   (spread across all three)
PASS_TO_PASS_DRIFT_PRESENT=YES (OFF: strong, late; ON: mild, declining)
```

The OFF aggregate P95 is produced almost entirely by pass 3. Of the seven slowest OFF samples
(ranks 69–75), **six are from `measured_pass_3`**, and the P95 sample itself (rank 72) is a
pass-3 row. Meanwhile **OFF `measured_pass_2` never exceeded 2806.6683 ms — below the frozen
2812 ms ceiling for all 25 of its samples** — with a CV of 0.223, less than half either other
pass.

ON drifts in the opposite direction: pass 1 is the *worst* (mean 4998.7) and pass 3 the best
(mean 4724.5), consistent with continued warming rather than degradation.

---

## 8. Query-level distributions

Per-query statistics across each query's three measured repetitions. Full table computed; the
ranked extracts follow.

**Top 10 by OFF mean** — 23-kis 4753.3 · 24-kis 3728.0 · 19-kis 3465.0 · 20-kis 3286.3 ·
21-kis 3256.2 · 6-kis 3170.9 · 4-kis 2789.7 · 1-kis 2741.8 · 5-kis 2741.3 · 17-qa 2495.3

**Top 10 by OFF max** — 23-kis 9013.3 · 19-kis 6232.5 · 24-kis 5870.9 · 20-kis 5621.9 ·
1-kis 5423.5 · 21-kis 5215.1 · 25-kis 4442.7 · 6-kis 4411.1 · 5-kis 3857.9 · 4-kis 3822.1

**Top 10 by ON mean** — 4-kis 11122.4 · 24-kis 8259.9 · 15-qa 7706.8 · 17-qa 6776.1 ·
3-qa 6291.6 · 2-kis 5947.7 · 5-kis 5611.9 · 23-kis 5483.8 · 20-kis 5210.7 · 12-kis 5111.1

**Top 10 by ON max** — 15-qa 14079.0 · 24-kis 12831.8 · 4-kis 12810.7 · 11-kis 9823.8 ·
3-qa 8929.5 · 12-kis 8049.3 · 2-kis 7819.4 · 5-kis 7689.0 · 17-qa 7583.8 · 20-kis 7358.0

**Top 10 by ON-minus-OFF mean** — 4-kis +8332.7 · 15-qa +5811.6 · 24-kis +4531.9 ·
17-qa +4280.8 · 3-qa +4277.4 · 2-kis +4177.6 · 9-qa +3330.4 · 12-kis +3218.2 ·
11-kis +3117.8 · 16-trake +3108.6

### Who occupies the tail ranks

**OFF ranks 66–75**

```text
rank 66   3822.1188  query-p1-4-kis    measured_pass_1
rank 67   3857.9326  query-p1-5-kis    measured_pass_1
rank 68   4411.1070  query-p1-6-kis    measured_pass_1
rank 69   4442.7284  query-p1-25-kis   measured_pass_3
rank 70   5215.0708  query-p1-21-kis   measured_pass_3
rank 71   5423.5318  query-p1-1-kis    measured_pass_1
rank 72   5621.9167  query-p1-20-kis   measured_pass_3   <== OFF P95
rank 73   5870.8549  query-p1-24-kis   measured_pass_3
rank 74   6232.4867  query-p1-19-kis   measured_pass_3
rank 75   9013.2861  query-p1-23-kis   measured_pass_3
```

**ON ranks 66–75**

```text
rank 66   7689.0020  query-p1-5-kis    measured_pass_3
rank 67   7819.3689  query-p1-2-kis    measured_pass_2
rank 68   8049.2689  query-p1-12-kis   measured_pass_1
rank 69   8929.4988  query-p1-3-qa     measured_pass_2
rank 70   9301.6141  query-p1-4-kis    measured_pass_2
rank 71   9823.8078  query-p1-11-kis   measured_pass_1
rank 72  11254.9410  query-p1-4-kis    measured_pass_3   <== ON P95
rank 73  12810.7016  query-p1-4-kis    measured_pass_1
rank 74  12831.8403  query-p1-24-kis   measured_pass_1
rank 75  14079.0409  query-p1-15-qa    measured_pass_2
```

The two tails have different characters:

* **ON is query pathology.** `query-p1-4-kis` occupies ranks 70, 72 and 73 — it is slow in
  *every* pass (12810.7 / 9301.6 / 11254.9, mean 11122.4, 3.99x its OFF mean). The ON P95 is
  literally a q4 sample. `query-p1-24-kis` and `query-p1-15-qa` behave similarly. These are
  reproducible, workload-driven costs.
* **OFF is episodic contention.** The pass-3 rows in the OFF tail are *not* slow queries. The
  full ordinal sequence shows a clean step:

```text
OFF measured_pass_3 by ordinal (ms)
 ord 1..18 : 1400.7 1363.2 1549.3 2381.0 2137.0 2307.5 2022.2 2534.9 1474.0
             2028.9 2404.5 2520.7 1451.6 2136.5 2430.9 2648.1 2422.3 2509.1    (all <= 2648)
 ord 19..25: 6232.5 5621.9 5215.1 3557.9 9013.3 5870.9 4442.7                   (all >= 3557)

the same seven queries in pass 1 : 2103.8 2148.4 2067.1 1376.9 2546.8 2506.5 1329.3
the same seven queries in pass 2 : 2058.7 2088.5 2486.4 1881.2 2699.7 2806.7 1460.6
```

Queries 19–25 ran at roughly 2.0–2.8 s in passes 1 and 2 and at 3.5–9.0 s in pass 3. The
discontinuity is sharp, sustained to the end of the run, and **time-localized rather than
query-localized**. Reconstructing wall clock from the RSS `perf_counter_ns` stream, pass 3
spanned +243.50 s to +321.33 s from process start; the first 18 ordinals consumed about
38.8 s, placing the onset near +282 s — roughly **18:03:50 to 18:04:29 local**, the final
~39 seconds of the OFF process.

Three queries were *faster* under ON than OFF (`ON_MEAN - OFF_MEAN < 0`): q1 -382.7,
q19 -1046.8, q25 -630.3. Search V2 cannot make the route faster; these are precisely the
queries whose OFF means were inflated by the pass-3 event. That is independent confirmation
that the OFF control, not the ON arm, carries the anomaly.

No sample was removed anywhere in this review.

---

## 9. Same-environment review

Both environment audits were diffed field by field.

```text
SAME_ENV_STATIC_IDENTITY=true
SAME_ENV_CONFIGURATION=true
```

Identical across OFF and ON: CPU (`Intel(R) Core(TM) Ultra 5 125H`), 14 physical / 18 logical
cores, `Windows-11-10.0.26200-SP0`, Python 3.14.2 from
`C:/Users/Admin/Code/AI Challenge/.venv/Scripts/python.exe`, all twelve recorded package
versions (torch 2.12.0, transformers 5.14.1, numpy 2.4.5, open-clip-torch 3.3.0,
psutil 7.2.2, …), `ram_total_bytes = 33945935872`, `HF_HOME = D:\hf-cache`, every one of
`HF_HUB_OFFLINE / TRANSFORMERS_OFFLINE / OMP_NUM_THREADS / MKL_NUM_THREADS / PYTHONHASHSEED /
CUDA_VISIBLE_DEVICES` unset, power plan `Balanced (381b4222-…)`, AC connected, battery 100 %,
`cpu_frequency {current: 1200.0, max: 1200.0, min: 0.0}`.

**The complete set of differences between the two audits is three fields:**

```text
captured_at          OFF 2026-08-27T17:58:58+0700   ON 2026-08-27T18:05:43+0700
process_count        OFF 362                        ON 353
ram_available_bytes  OFF 12785971200 (11.91 GiB)    ON 12957814784 (12.07 GiB)
```

```text
OFF_AVAILABLE_RAM=12785971200
ON_AVAILABLE_RAM=12957814784
OFF_PROCESS_COUNT=362
ON_PROCESS_COUNT=353
OFF_ON_WALLCLOCK_GAP=80.6912802 s   (OFF ended 18:04:34.1050410, ON started 18:05:54.7963212)
KNOWN_ENVIRONMENT_DRIFT=none material
```

ON began with *slightly more* free RAM and *fewer* processes than OFF. The same-environment
contract holds, and the drift that does exist runs against the ON arm's disadvantage rather
than for it.

One caveat on the CPU field: WMI `CurrentClockSpeed` and psutil both report a flat 1200 MHz
(the part's base clock) in both audits. This is a static nominal reading, not a live
measurement, so it carries **no** information about turbo behaviour or throttling.

---

## 10. Historical OFF context (context only — not used as the ON control)

The Phase 0B human-locked warm control was recomputed from its own raw file,
`…-search-v2-phase0b-measurement/runs/search_v2_phase0b/20260825T1007_ec4bdb9/warm/measured_timings.jsonl`
(75 rows, 3 x 25, same nearest-rank method):

```text
PHASE0B_N=75        MIN=900.8568   MEAN=1481.6269066666666  MEDIAN=1356.393
PHASE0B_P50=1356.393   P90=2094.8793   P95=2556.1643   P99=3685.9931   MAX=3685.9931
PHASE0B_STDDEV=493.9071   CV=0.3334
PHASE0B_PEAK_MEASURED_WARM_RSS=4661489664 bytes = 4445.54296875 MiB
```

These reproduce the quoted reference values exactly.

```text
CURRENT_OFF_HISTORICAL_P50_RATIO=1.5839295101051094
CURRENT_OFF_HISTORICAL_P95_RATIO=2.199356551533092
CURRENT_OFF_HISTORICAL_MAX_RATIO=2.4452802421143978
CURRENT_OFF_HISTORICAL_MEAN_RATIO=1.644889157790493
CURRENT_OFF_HISTORICAL_RSS_RATIO=1.0495861813842693
CURRENT_OFF_ENVIRONMENTAL_TAIL_ANOMALY=YES
```

Two further observations that matter for governance:

1. **Phase 0B shows the same late-run drift, far milder.** Its per-pass means rise
   1338.9 -> 1453.2 -> 1652.8 and its per-pass P95 rises 2030.0 -> 2094.9 -> 2734.4. A pass-3
   penalty is systematic on this machine; what is new in the current OFF is its *magnitude*
   (pass-3 mean +48 % over pass 1, versus +23 % historically) and its step shape.
2. **The current OFF baseline is genuinely elevated even in its quiet window.** OFF pass 2 —
   the clean pass — still sits at 1.42x the Phase 0B mean and 1.57x its P50. Its P95 is only
   1.09x Phase 0B's, however, and its maximum (2806.6683 ms) clears the frozen 2812 ms
   ceiling by 5.33 ms.

So the elevation is real but has two separable components: a modest broad baseline shift
(visible in pass 2) and a large episodic tail event (confined to late pass 3). Only the first
is a candidate for a legitimate "current machine baseline". This distinction is exactly what
must be resolved before any absolute ceiling is chosen, and it is not resolvable from the
artifacts now in hand.

One methodological delta is recorded for completeness: the Phase 0B control deliberately
forced KIS for all 25 queries, whereas the current runs use the frozen current-year type, so
q16 is TRAKE. That is 1 of 25 queries and is documented in both `protocol` blocks; it does
not account for the ratios above.

---

## 11. System-contention evidence

Assembled strictly from recorded artifacts plus passive, read-only current-state queries. No
process was terminated, no setting changed, nothing re-tuned.

**What the artifacts and passive state do show:**

* `C:` is at **14.62 GiB free of 299.77 GiB — 4.88 %**. This is the documented automatic
  trigger condition for Windows Storage Sense, and Storage Sense is enabled
  (`HKCU:\…\StorageSense\Parameters\StoragePolicy` -> `01 = 1`).
* Storage Sense **did fire during this session**, at `StoragePoliciesLastTrigger =
  2026-08-27 18:15:37` — eleven minutes after the OFF pass-3 event and one minute after ON
  finished. See §22.
* Of 31.62 GiB total RAM, only about 11.9–12.1 GiB was free before either arm; about
  19.6 GiB was already resident in other processes, with **353–362 processes running**.
* By the end of each arm the harness recorded `ram_available_bytes_at_start` inside
  `machine_state` (captured at summary time): OFF 8785358848 (8.18 GiB), ON 7898210304
  (7.36 GiB) — free memory fell by about 3.7 GiB and 4.7 GiB as the route process grew.
* Wider maintenance context: Security-SPP activity at 18:02:37 and 18:03:08, a scheduled
  Defender quick scan (trigger `Scheduled maintenance`) at 18:19:09, a security-intelligence
  update at 18:20, and the `SilentCleanup` task last run at 18:23:42.

**What the artifacts do *not* contain:** any per-sample CPU frequency, CPU utilisation,
thermal, pagefile/commit, or disk-queue measurement taken *during* either run; any harness
stdout/stderr; and any record of concurrently running processes. The two SPP events sit near
but not inside the 18:03:50–18:04:29 window, and SPP is lightweight.

```text
SYSTEM_CONTENTION_EVIDENCE=MODERATE
```

**EVIDENCE:** the *shape* argument is strong and rests entirely on recorded data — a sharp,
sustained step at a fixed wall-clock point, affecting seven consecutive queries that were
2.0–2.8 s in both earlier passes, with three of them measuring *faster* under ON minutes
later. Workload cannot produce that; only the environment can. The *causal* argument is
circumstantial: a chronically full disk, a heavily loaded machine and a demonstrated
background-maintenance subsystem that provably ran in this session, but no instrument
sampling the machine at 18:03:50. I decline to name a specific contending process, because no
artifact records one.

---

## 12. Incremental ON-over-OFF cost

```text
ON_MINUS_OFF_MEAN_MS=2395.903276
ON_MINUS_OFF_P50_MS=1994.2465
ON_MINUS_OFF_P95_MS=5633.0243
ON_MINUS_OFF_MAX_MS=5065.7548
ON_TO_OFF_MEAN_RATIO=1.9830911512969067
ON_TO_OFF_P50_RATIO=1.9282339497165117
ON_TO_OFF_P95_RATIO=2.001975767446003
```

Paired per-query incremental cost, `ON_MEAN(q) - OFF_MEAN(q)` over the 25 queries:

```text
n=25   min=-1046.8239   median=2757.7360   mean=2395.9033
P90=4531.9116   P95=5811.6146   max=8332.6778
ratio: min=0.698  median=2.358  P90=3.660  P95=3.987  max=4.067
NEGATIVE_DELTA_QUERIES=3   (q1, q19, q25)
```

The paired view is more trustworthy than the aggregate difference because each query is its
own control. It gives a **median incremental cost of about 2.76 s and a median ratio of about
2.36x**, concentrated in a minority of queries: five queries carry deltas above 4 s while
three show negative deltas that are artefacts of OFF-side contention.

Note that the aggregate `ON_MINUS_OFF_P95_MS = 5633.0` is a difference between two percentiles
drawn from different rows — an OFF pass-3 contention sample and an ON q4 sample. It is
arithmetically correct and reported as required, but it is **not** a measure of Search V2's
cost at the 95th percentile, and should not be used as one.

---

## 13. RSS — independent recomputation

Filter: `phase.startswith("measured_pass_")`, exactly as the harness does.

```text
OFF_MEASURED_RSS_SAMPLE_COUNT=2934          (846 + 859 + 1229)
OFF_PEAK_MEASURED_WARM_RSS_BYTES=4892635136
OFF_PEAK_MEASURED_WARM_RSS_MIB=4665.98046875

ON_MEASURED_RSS_SAMPLE_COUNT=5676           (1929 + 1878 + 1869)
ON_PEAK_MEASURED_WARM_RSS_BYTES=5144039424
ON_PEAK_MEASURED_WARM_RSS_MIB=4905.73828125

ON_MINUS_OFF_PEAK_RSS_BYTES=251404288
ON_MINUS_OFF_PEAK_RSS_MIB=239.7578125
RSS_RECOMPUTATION_MATCH=true
```

In both modes `process_peak_all_phases_bytes == process_peak_measured_warm_bytes`, so the
process maximum occurred inside the measured window and no warmup artefact inflates it. The
sample counts match the summaries' `sample_count_measured_warm` exactly, and the total line
counts (5059 OFF, 8157 ON) match `sample_count_all_phases` — neither file is truncated.

### ON excess above the ceiling — shape

```text
ON_RSS_SAMPLES_ABOVE_CEILING=1389 / 5676   (24.47 % of all measured samples)
ON_RSS_MAX_EXCESS_BYTES=15454208
ON_RSS_MAX_EXCESS_MIB=14.73828125
first sample above ceiling: index 3343 of 5676, inside measured_pass_2
last  sample above ceiling: index 5675 — the final sample of the run
above-ceiling span (first->last): 148299.9 ms of a 363687.1 ms measured window
ON_RSS_EXCESS_DURATION_APPROX_MS=69450   (1389 samples x 50 ms of accumulated time above)
above by phase: {measured_pass_2: 364, measured_pass_3: 1025}
contiguous runs above ceiling: 50
RSS_FAILURE_SHAPE=SUSTAINED
```

This is the finding that the headline "only 14.74 MiB over" conceals. The per-pass envelope
climbs monotonically:

| Pass | OFF min -> max (MiB) | ON min -> max (MiB) | ON last sample |
|---|---|---|---|
| measured_pass_1 | 4644.90 -> 4660.27 | 4843.81 -> 4876.16 | 4861.57 |
| measured_pass_2 | 4648.80 -> 4665.98 | 4860.43 -> 4900.66 | 4893.65 |
| measured_pass_3 | 4652.24 -> 4664.94 | 4882.98 -> **4905.74** | **4898.30** |

The ON **floor** rises 4843.81 -> 4860.43 -> 4882.98 MiB — about **39 MiB of growth across
three passes** — and the run *ends* above the ceiling rather than falling back. OFF over the
same three passes drifts only about 7 MiB and stays flat. The 50 contiguous runs are the
signature of a value oscillating a few MiB around the threshold while its baseline climbs,
not of a spike.

The correct reading is therefore neither "a transient blip to be waived" nor "a proven
structural regression", but: **ON exhibits unbounded-looking RSS growth under repetition, and
three passes were merely enough to cross the line.** A fourth pass would very likely have gone
higher. Whether the growth plateaus is unknown from this evidence and is the single most
governance-relevant open question about the RSS gate.

---

## 14. Frozen gate results

Recomputed against the unmodified constants read from harness source
(`P95_CEILING_MS = 2812.0`, `RSS_CEILING_MIB = 4891.0`, `RSS_CEILING_BYTES = 5_128_585_216`).

```text
CURRENT_LATENCY_CEILING_MS=2812.0
ON_P95_MS=11254.9410
CURRENT_LATENCY_MARGIN_MS=-8442.941
CURRENT_LATENCY_GATE=FAIL

CURRENT_RSS_CEILING_MIB=4891
CURRENT_RSS_CEILING_BYTES=5128585216
ON_PEAK_RSS_BYTES=5144039424
CURRENT_RSS_MARGIN_BYTES=-15454208
CURRENT_RSS_MARGIN_MIB=-14.73828125
CURRENT_RSS_GATE=FAIL
```

Both frozen gate results are confirmed exactly as reported. For context, and changing nothing:
the OFF arm also fails the latency gate (`2812 - 5621.9167 = -2809.9167`) while passing the
RSS gate (4665.98 MiB, 225.02 MiB of headroom). **Neither ceiling was modified.**

---

## 15. Semantic validity throughout measurement

```text
OFF_WARMUP_SEMANTIC_GATE=PASS            (failure_count 0, search_v2_off_path_execution false)
ON_WARMUP_SEMANTIC_GATE=PASS             (failure_count 0)
ON_MEASURED_PASS_1_VALIDATION=PASS
ON_MEASURED_PASS_2_VALIDATION=PASS
ON_MEASURED_PASS_3_VALIDATION=PASS
MEASUREMENT_SEMANTIC_VALIDITY=PASS
```

Counters independently confirmed from raw artifacts where the artifacts permit:

```text
channel_calls              arm1=41 arm2=41 arm3=41 asr=0 ocr_b=7
clue total                 41
evidence_records           13080        returned_rows 13080
unique_candidates          10978
timeouts                   0
translator_fallback_calls  0
production_identity_mismatch_count      0
production_order_mismatch_count         0
candidate_invariant_failure_count       0
evidence_lineage_failure_count          0
visual_input_contract_failure_count     0
actual_usage_accounting_mismatch_count  0
false_complete_count                    0
degraded rows (OFF / ON)                0 / 0
```

The strongest single piece of evidence sits in `semantic_hashes_by_measured_pass`. All three
OFF passes and all three ON passes report the *same* pair:

```text
production_results  = bcc170f8347ad218312c6b7dcbf17b2b342a858ad49301dc4cf9eb3d381fa6f2
production_identity = f5dd20999521d88027f2f4ca4133be5dc7477d061894aee3b7347f63eba84c39
```

Six passes across two modes produced byte-identical production output. The sidecar digest
differs (OFF `1681b99e…` for the null sidecar, ON `e789392d…`), and is identical across all
three ON passes. Search V2 remained strictly advisory and perfectly deterministic. Any
semantic failure would have invalidated this evidence; none occurred.

---

## 16. F1 — provenance sub-guard (known P2, re-audited)

The inert guard is real and was located in source at line 774 of the canonical harness:

```python
or native["binding_provenance"] == "original_vi"
```

The runtime emits uppercase enum values, so this comparison can never be true — the sub-guard
is dead code. **It was not fixed here.**

The property it was meant to protect was re-checked externally, case-correct, using only the
fresh ON warmup `native_requests` (130 records):

```text
arm1   total=41   HUMAN_APPROVED_MODEL_CANDIDATE=19   EXACT_HUMAN_OVERRIDE=22   ORIGINAL_VI=0
arm2   total=41   HUMAN_APPROVED_MODEL_CANDIDATE=19   EXACT_HUMAN_OVERRIDE=22   ORIGINAL_VI=0
arm3   total=41   ORIGINAL_VI=41                       (by design: arm3 is the Vietnamese-native arm)
ocr_b  total=7    ORIGINAL_VI_OCR=7                    (by design)

F1_ARM1_AUTHORIZED_PROVENANCE_COUNT=41/41
F1_ARM2_AUTHORIZED_PROVENANCE_COUNT=41/41
F1_ARM1_ORIGINAL_VI_COUNT=0
F1_ARM2_ORIGINAL_VI_COUNT=0
arm1/arm2 query_en missing-or-hash-mismatch count = 0   (all 82 recomputed sha256 match)
F1_EXTERNAL_AUDIT_PASS=true
```

The audit is stronger than a simple set-membership check. The measured runtime at `9b651aa`,
`backend/aic/search_v2/english_authority.py:429-433`, hard-enforces the exact per-provenance
accounting of the 41 human-reviewed bindings:

```python
if provenance_counts != {
    HUMAN_APPROVED_MODEL_CANDIDATE: 19,
    EXACT_HUMAN_OVERRIDE: 22,
}:
    raise PerClueEnglishAuthorityError("human-review binding accounting mismatch")
```

The independently observed split on each of arm1 and arm2 is exactly **19 / 22** — it matches
the frozen authority's declared accounting per arm, not merely the authorized set. The third
declared provenance, `PINNED_TRANSLATOR_FALLBACK`, appears **zero** times, consistent with
`translator_fallback_call_count = 0`. The arm3 `ORIGINAL_VI` count of 41 is not a violation:
harness line 779 independently requires arm3 to carry *no* `query_en`, which it does not.

The property holds on the evidence. **F1 remains P2 / non-blocking.**

---

## 17. F2 — status distribution (known P2, re-audited)

```text
STATUS_COUNTS={complete: 24, partial: 1}
PARTIAL_QUERY_IDS=[query-p1-22-kis]
STOP_REASON_COUNTS={ASR_EXECUTION_UNAVAILABLE: 1, ASR_REQUESTED_UNAVAILABLE: 1}
q22 per_channel_calls    = {arm1: 1, arm2: 1, arm3: 1, asr: 0, ocr_b: 0}
q22 unavailable_channels = {arm1: 0, arm2: 0, arm3: 0, asr: 1, ocr_b: 0}
Q22_AUTHORITY_CONFORMANT=true
```

The runtime side is confirmed against raw artifacts here. The authority side was independently
reconstructed in the semantic-PASS review at `adfa34a` — which rebuilt the Phase 2A plan from
frozen fixture blobs at `9b651aa` via `build_search_v2_pipeline`, with no retrieval, corpora
or models — and found planner status `partial` with `ASR_EXECUTION_UNAVAILABLE` is exactly
what the authority expects for q22. Observed matches expected; ASR is legitimately unavailable
and the runtime declared it rather than reporting a false `complete`
(`false_complete_count = 0`).

The original F2 complaint was a *reporting omission* in the semantic replay report. The
remeasurement report at `6ffac18` §19 now states `STATUS_COUNTS`, the partial query id and
both stop reasons explicitly. **F2 is discharged as reporting hygiene; nothing contradicts the
authority.**

---

## 18. F3 — q16 legacy TRAKE warning (known P2, re-audited)

Exact byte comparison of the serialized `warnings` arrays:

```text
OFF q16 warnings: 120 bytes, sha256 7682b47adccb10cc58a344b24d0402edb99ddcb0b459a24b8c65ea6cfa770036
ON  q16 warnings: 120 bytes, sha256 7682b47adccb10cc58a344b24d0402edb99ddcb0b459a24b8c65ea6cfa770036

Q16_WARNING_OFF_ON_EQUAL=true
Q16_PRODUCTION_RESULTS_EQUAL=true    (5a3fba6e51fcc856b255e119e5c30044db5a30170083cba63dd8ee55ec9c997f)
Q16_PRODUCTION_IDENTITY_EQUAL=true   (8de42852833bb0efb338dccc5a747540b1e28723fe994594f83e76b63a303132)
```

Text: `TRAKE runs one tower, not a fusion: ran arm2 (the measured TRAKE arm) rather than the
3-arm profile arm1, arm2, arm3`. It is the only warning emitted anywhere in either warmup (one
occurrence per mode). Pre-existing legacy production-route behaviour, identical on both arms,
unrelated to Search V2. **F3 remains informational P2.**

---

## 19. The seven missing recovery files — exact list

Independently recounted by re-hashing every one of the 881 locked-runtime entries recorded in
`environment_before_on.json`:

```text
REQUIRED=881          RECORDED_MATCH_BEFORE_ON=881
NOW_PRESENT_AND_EXACT=874
NOW_ABSENT=7
NOW_PRESENT_BUT_HASH_MISMATCH=0
```

The 874 survivors — 873 `media-info` files plus `objects.meta.json` — still hash byte-exact to
their locked values. **MISSING_FILE_COUNT = 7**, confirming the reported figure.

Common to all seven: `PRESENT_BEFORE_OFF = true`, `PRESENT_BEFORE_ON = true` (both audits
hashed them exact at 17:58:58 and 18:05:43), `FIRST_OBSERVED_MISSING_AT = 2026-08-27 ~18:19
(post-ON junction audit)`, `WAS_FILE_REQUIRED_BY_OFF_RUNTIME = true`,
`WAS_FILE_REQUIRED_BY_ON_RUNTIME = true`. Recovery root is
`C:/Users/Admin/AppData/Local/Temp/aic_p2b_latency_gov_20260827/recovery`.

| # | LOGICAL_LOCKED_PATH | EXPECTED_BYTES | EXPECTED_SHA256 | FILE_ROLE |
|---|---|---:|---|---|
| 1 | `data/aic_corpus/features.npy` | 363153536 | `b906a7ecf47c42ca3fb725bde5b4dfdc2f6d79140e90ba102c639c2fb17fb933` | CORPUS (arm1) |
| 2 | `data/aic_corpus/rows.jsonl` | 21213345 | `debaed2ab0c2d30e2b59dee63bd9bc6a9d9373946ac1f17b711026dbf2170f4c` | CORPUS (arm1) |
| 3 | `data/aic_corpus/meta.json` | 321 | `7de7d256c48557648fc1597e7cf3ad55e16f77c10c650a41b8d4d0408b43ba3a` | CORPUS (arm1) |
| 4 | `data/aic_corpus/objects.jsonl` | 15417436 | `67d17af839460bd75ff82e2ac879c3e11f05ab970ad84eea5d9940007feb28d5` | OBJECT_INDEX |
| 5 | `data/aic_corpus_so400m_reshot/features.npy` | 817095296 | `34c698e0ed4f9eb8374bd305a984e4661d6778134fe7e153d325c4cfcac9686f` | CORPUS (so400m) |
| 6 | `data/aic_corpus_so400m_reshot/rows.jsonl` | 21213880 | `0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532` | CORPUS (so400m) |
| 7 | `data/aic_corpus_so400m_reshot/meta.json` | 424 | `3f6394dd5dc1a5965579b5781efee055764caa21555d42efc7605fb19533c12a` | CORPUS (so400m) |

`EXPECTED_RECOVERY_PATH` for each is the recovery root joined with the logical path, e.g.
`…\aic_p2b_latency_gov_20260827\recovery\data\aic_corpus\features.npy`.

Current directory state: `recovery\data\aic_corpus\` retains **only** `objects.meta.json`;
`recovery\data\aic_corpus_so400m_reshot\` **no longer exists at all**;
`recovery\data\media-info-aic25-b1\` is fully intact and untouched. Total deleted volume is
about **1 238 MiB**.

---

## 20. Disappearance timeline

Directory `LastWriteTime` on NTFS changes when entries are added or removed, so it dates the
deletion directly.

```text
17:56:32-17:56:35  measurement worktree created; three junctions established
17:58:35.001       primary_v2_before.json written              PRIMARY digest c4b2b760…
17:58:58.196       environment_before_off.json  -> 881/881 exact, all seven files hashed
17:59:07.686       OFF process starts
18:03:50 +/- 10 s  OFF pass-3 latency step change begins (reconstructed, §8)
18:04:29.785       OFF artifacts written (summary.json last)
18:04:34.105       OFF process exits, code 0
18:05:21.277       primary_v2_after_off.json written           PRIMARY digest unchanged
18:05:44.123       environment_before_on.json   -> 881/881 exact, all seven files hashed again
18:05:54.796       ON process starts
18:14:40.446       ON artifacts written (summary.json last)
18:14:43.805       ON process exits, code 0
18:15:03.573       after-ON primary scan starts
18:15:15.528       primary_v2_after_on.json written            PRIMARY digest unchanged
18:15:37           *** Windows Storage Sense triggers (StoragePoliciesLastTrigger) ***
18:15:40           *** recovery\data\aic_corpus LastWriteTime — four files removed ***
18:15:41           *** recovery\data LastWriteTime — aic_corpus_so400m_reshot removed ***
~18:19             post-ON junction audit observes 874/881
                   (objects.meta.json LastAccessTime = 18:19:48 — the audit reading it)
18:18:10 / 18:18:17 measurement session's own analyze script and recomputation written
18:25:53 / 18:26:32 primary scans after docs checkpoint and final — digest unchanged
```

```text
LAST_CONFIRMED_PRESENT_TIMESTAMP=2026-08-27T18:05:44+0700   (pre-ON audit, all 7 hashed exact)
FIRST_CONFIRMED_MISSING_TIMESTAMP=2026-08-27T18:15:40+0700  (filesystem metadata)
MISSING_WINDOW_START=2026-08-27T18:15:37+0700               (Storage Sense trigger)
MISSING_WINDOW_END=2026-08-27T18:15:41+0700
DISAPPEARANCE_OCCURED_AFTER_PRE_ON_AUDIT=true
DISAPPEARANCE_OCCURED_AFTER_ON_PROCESS_EXIT=true            (56.6 s after)
```

The window is bounded to **four seconds**.

---

## 21. Read-only search for the seven files

No file was moved, copied, restored or deleted. The recovery ledger at
`…\aic_p2b_latency_gov_20260827\recovery_ledger.json` names the original source of every
asset, and each source was located and hashed in place.

```text
MISSING_FILES_FOUND_ELSEWHERE_COUNT=7   (7 / 7)
FOUND_SHA256_MATCH=7 / 7
RECYCLE_BIN_MATCH=none for the deleted copies (see below)
```

| # | Logical path | FOUND_PATHS | Source SHA-256 | Match |
|---|---|---|---|---|
| 1 | `data/aic_corpus/features.npy` | `C:\$Recycle.Bin\S-1-5-21-3939218747-1503474855-2622002996-1000\$RRPV694\aic_corpus_clip_backup\features.npy` | `b906a7ec…fb17fb933` | OK |
| 2 | `data/aic_corpus/rows.jsonl` | same `$RRPV694\aic_corpus_clip_backup\` | `debaed2a…f2170f4c` | OK |
| 3 | `data/aic_corpus/meta.json` | same `$RRPV694\aic_corpus_clip_backup\` | `7de7d256…8b43ba3a` | OK |
| 4 | `data/aic_corpus/objects.jsonl` | same `$RRPV694\aic_corpus_clip_backup\` | `67d17af8…07feb28d5` | OK |
| 5 | `data/aic_corpus_so400m_reshot/features.npy` | `C:\Users\Admin\Code\AI Challenge\data\tmp_gap12\features.npy` | `34c698e0…cac9686f` | OK |
| 6 | `data/aic_corpus_so400m_reshot/rows.jsonl` | `…\data\tmp_gap12\rows.jsonl` | `0604b3bf…3fc74532` | OK |
| 7 | `data/aic_corpus_so400m_reshot/meta.json` | `…\data\tmp_gap12\meta.json` | `3f6394dd…9533c12a` | OK |

All seven are exact, byte-for-byte, with matching lengths. **No near-match was used or
accepted anywhere.**

The Recycle Bin was searched for the *deleted copies* by length; the only hits are the four
`$RRPV694` source files, dated 2026-08-09, which are the originals rather than recycled copies.
**No Recycle Bin entry anywhere was created after 18:00 on 2026-08-27** — the deletion
bypassed the Recycle Bin entirely and was permanent.

`data/tmp_gap12` was read only. Nothing in the Recycle Bin was emptied, moved or altered.

---

## 22. Deletion-cause analysis

### Static code search

Both the canonical harness (`canonical_promotion_measure.py`, 1127 lines) and the audit script
(`audit_locked_inputs_and_environment.py`) were searched for `unlink`, `remove`, `rmtree`,
`delete`, `cleanup`, `TemporaryDirectory`, `NamedTemporaryFile`, `shutil`, `os.replace`,
`Path.replace`, `rmdir`.

```text
HARNESS_DELETE_PATH_FOUND=false     (zero matches in either file — no deletion primitive exists)
```

The backend runtime contains exactly three deletion sites:

```text
backend/aic/atomic_io.py:40      os.replace(temp_path, path)          — atomic write
backend/aic/atomic_io.py:47      temp_path.unlink()                   — on failure, its own mkstemp sibling
backend/aic/query_embeddings.py:254-255  staged_features.unlink(missing_ok=True) / staged_meta.unlink(...)
```

All three act only on dot-prefixed temporary files they themselves created. The
`query_embeddings` pair is in a *writer* used by `scripts/aic_precompute_queries.py`, not on
the search route; its `out_dir` is a query-embedding directory. The measurement worktree's
`data/query_embeddings/` contents still carry their original 17:56:32 timestamps, proving
nothing wrote there during either run.

```text
RUNTIME_DELETE_PATH_FOUND=false (none reachable from the measured route, none targeting corpus paths)
```

### Was the worktree written to at all?

Every file in the measurement worktree modified after 17:57 was enumerated. **All 44 are
`__pycache__/*.pyc` bytecode files**, written 17:59:08–18:00:41 as Python imported modules —
the last being `trake.cpython-314.pyc` at 18:00:41, exactly when q16 TRAKE first executed in
the OFF warmup. No source file, no data file, no junction was modified.

### Junction-follow risk

```text
JUNCTION_FOLLOW_DELETE_RISK=not the vector here
```

The three junctions (`data/aic_corpus`, `data/aic_corpus_so400m_reshot`,
`data/media-info-aic25-b1`) all survive intact with their original 17:56:34 timestamps and
still resolve to the recovery root. Nothing traversed them to delete. This matters because the
recovery root **is itself inside `%LOCALAPPDATA%\Temp`** — a deleter did not need to follow a
junction to reach it. The junction is why the *runtime* could see the files; it is not why they
were removed.

The theoretical risk remains real for future work and should be recorded: a junction inside a
git worktree makes `git clean -xdf` or any recursive cleanup in that worktree capable of
destroying the external target. That did not happen here, but nothing prevents it.

### Antivirus

```text
ANTIVIRUS_QUARANTINE_EVIDENCE=none
```

`Microsoft-Windows-Windows Defender/Operational` for 18:10–18:25 contains no detection
(1006/1007), no action-taken (1116/1117) and no quarantine event. The only entries are a
scheduled quick scan started **and immediately skipped** at 18:19:09 (`Stop Reason: Scheduled
scan was skipped because the last successful scan was within the last 7 days`), a
security-intelligence update at 18:20:11, and configuration-change notices at 18:20:12 — all
*after* the deletion.

### External OS deletion

```text
OS_EXTERNAL_DELETION_EVIDENCE=strong
```

The decisive artefact:

```text
HKCU:\Software\Microsoft\Windows\CurrentVersion\StorageSense\Parameters\StoragePolicy
  01   = 1        Storage Sense ENABLED
  04   = 1        temporary-file cleanup enabled
  08   = 1        Recycle Bin cleanup enabled
  256  = 30       Recycle Bin retention: 30 days
  128  = 30       Downloads retention: 30 days
  StoragePoliciesLastTrigger = 2026-08-27 18:15:37
```

**Storage Sense last triggered at 18:15:37; the files vanished at 18:15:40–41 — a three- to
four-second gap.** The volume it was cleaning, `C:`, stands at 4.88 % free (14.62 GiB of
299.77 GiB), which is the low-disk condition that makes Storage Sense run automatically rather
than on its 30-day schedule. The deleted set was the largest content in `%LOCALAPPDATA%\Temp`
(about 1 238 MiB, dominated by two `features.npy` files of 817 MB and 363 MB). Storage Sense
deletes permanently and does not route through the Recycle Bin — consistent with the complete
absence of post-18:00 Recycle Bin entries. No file was created anywhere under `%TEMP%` between
18:15:15.55 and 18:17:50.84, so no script was staged and run in the window; and no
Claude/codex session transcript was written between 18:12 and 18:20, so no agent was acting
either.

The `SilentCleanup` scheduled task shows `LastRunTime = 18:23:42` with
`LastTaskResult = 2147946720` — after the fact and unsuccessful; the 18:15:37 policy trigger is
the operative event, not that task.

One detail is not fully explained and is reported as such: `objects.meta.json` (133 B) in
`aic_corpus` survived while `meta.json` (321 B) in the same directory did not. The two differ
in provenance — `objects.meta.json` is the only asset the ledger records as
`DETERMINISTIC_RECONSTRUCTION` rather than a copy — but no artefact establishes that Storage
Sense used provenance as a criterion, and I will not assert a mechanism the evidence does not
show. It does not affect the conclusion: six of the seven deletions have no competing
explanation, and the timing correlation is decisive.

```text
CAUSE_CLASSIFICATION=OS_EXTERNAL
CAUSE_DETAIL=Windows Storage Sense low-disk-space automatic cleanup of %LOCALAPPDATA%\Temp
CAUSE_CONFIDENCE=HIGH
```

Ruled out with evidence: RUNTIME (no reachable delete path; no worktree writes but `.pyc`),
HARNESS (no delete primitive exists in 1127 lines), JUNCTION_CLEANUP (junctions intact, target
reachable directly), USER_ACTION (no session activity in the window; the measurement report's
statement that no delete/clean/purge was issued is consistent with every artefact examined).

---

## 23. Measurement-validity impact

The question is whether the seven files were present for as long as the two processes needed
them. They were, and this is provable three independent ways.

**Ordering.** The pre-OFF audit hashed all seven exact at 17:58:58; the pre-ON audit hashed all
seven exact again at 18:05:44. The OFF process ran 17:59:07 -> 18:04:34 and the ON process
18:05:54 -> 18:14:43. The deletion occurred at 18:15:40 — **11 minutes 6 seconds after OFF
exited and 56.6 seconds after ON exited.** Every artifact in the evidence root was already
written by 18:14:40.446, a minute before the deletion.

**Windows file semantics.** On Windows a file that is open or memory-mapped without
`FILE_SHARE_DELETE` cannot be unlinked. `features.npy` is loaded via NumPy and held for the
process lifetime. The deletion *succeeding* is therefore itself proof that both processes had
already released every handle — that the files outlived all runtime use of them.

**Behavioural evidence.** No file-not-found or IO error appears anywhere: `degraded` is false
on all 150 measured rows across both modes; both semantic gates and all three ON measured-pass
validations returned `failure_count = 0`; `evidence_records = 13080`, `returned_rows = 13080`
and `unique_candidates = 10978` are full, not degraded; `arm1 = arm2 = arm3 = 41` channel calls
each — arm1 is precisely the channel backed by the deleted `data/aic_corpus`, and it served all
41 calls; and the production result and identity digests are byte-identical across all six
passes in both modes. Data loss during the run would have moved at least one of these.

```text
MISSING_FILES_COULD_HAVE_AFFECTED_OFF=false
MISSING_FILES_COULD_HAVE_AFFECTED_ON=false
MEASUREMENT_NUMERIC_VALIDITY_IMPACT=NONE
```

---

## 24. Future reproducibility impact

```text
FUTURE_REPRODUCIBILITY_IMPACT=PROVEN
```

The recovered runtime root is now **874/881**. Any rerun against it would fail its own
locked-input audit before importing the route — which is the harness behaving correctly, but it
means **no further OFF/ON measurement can be executed until the seven files are restored under
human authorization.** Every diagnostic step this review might otherwise recommend is gated
behind that restoration.

**And a materially worse risk has been uncovered.** Four of the seven — the entire arm1 corpus
and the object index — now exist in exactly **one** place on this machine:

```text
C:\$Recycle.Bin\S-1-5-21-3939218747-1503474855-2622002996-1000\$RRPV694\aic_corpus_clip_backup\
```

That is inside the Recycle Bin, on a volume at 4.88 % free, on a machine whose Storage Sense
policy has Recycle Bin cleanup **enabled with a 30-day retention** (`08 = 1`, `256 = 30`) and
which has already demonstrated today that it will permanently delete load-bearing data without
warning or Recycle Bin fallback. Those files are dated **2026-08-09**, so they reach the 30-day
threshold around **2026-09-08**.

If that cleanup runs, the arm1 locked corpus — a Phase 0B measurement authority — is
**irrecoverably lost**, and with it the ability to reproduce or re-baseline any Search V2
measurement. This is the most serious finding in this review and it is not about the completed
measurement at all. It is raised as **P0-1** below.

The so400m sources in `C:\Users\Admin\Code\AI Challenge\data\tmp_gap12\` are outside `%TEMP%`
and outside the Recycle Bin, and are not Storage-Sense-eligible; they are comparatively safe.

```text
RESTORATION_PERFORMED=false
RESTORATION_PLAN_REQUIRED=true
```

A restoration plan with exact sources, hashes and destinations is set out in the companion
forensics report. **No restoration was performed and none is authorized by this review;** it
requires separate human authorization.

---

## 25. Governance-readiness assessment

```text
PERFORMANCE_EVIDENCE_CLASSIFICATION=B) PERFORMANCE_EVIDENCE_VALID_BUT_GOVERNANCE_CONTEXT_INCOMPLETE
```

**Why the evidence is valid.** Ten of ten raw hashes match. Every reported statistic reproduces
exactly from raw rows. The harness is byte-identical before and after and contains no deletion
primitive. The methodology was reconstructed from source and satisfies all seventeen required
properties. Semantics are perfect across six passes in two modes, with byte-identical
production output throughout. The same-environment contract holds with three trivial dynamic
differences that favour neither arm. The primary checkout is provably untouched at every
checkpoint. The seven-file deletion is proven to have occurred after both processes exited and
cannot have touched a single number.

**Why the governance context is nevertheless incomplete.** Three things stand between this
evidence and a defensible absolute latency ceiling:

1. **The OFF control is contaminated.** Its aggregate P95 of 5621.9 ms is manufactured by a
   39-second environmental event confined to late pass 3; the same queries ran at 2.0–2.8 s
   minutes earlier, and three queries measured *faster* under ON. A ceiling anchored to
   `ON_P95 = 11254.9` inherits that contamination, because the ON arm ran on the same degraded
   machine and its own tail cannot be cleanly separated from it.
2. **The RSS failure is sustained and growing, not a 14.74 MiB blip.** 24.47 % of ON measured
   samples sit above the ceiling, the floor climbs about 39 MiB across three passes, and the
   run *ends* above the line. Whether this plateaus is unknown, and it determines whether the
   RSS question is "raise the ceiling slightly" or "fix a leak".
3. **The machine cannot currently produce a trustworthy baseline.** `C:` at 4.88 % free with
   Storage Sense actively firing, about 19.6 GiB of RAM already committed by other processes,
   and no in-run contention instrumentation, is not a measurement platform. And the locked
   runtime is at 874/881, so nothing can be re-measured at all until restoration.

The measurement engineer did the right thing in refusing to self-review the anomaly and in
declining to guess its cause. Both frozen gates genuinely FAIL, and that FAIL is a valid result
of a valid run — it is not a reason to reject the evidence. But a FAIL of this shape, produced
against a control this noisy, is not yet a sound basis for choosing a number that will govern
contest-night behaviour.

---

## 26. Findings

Classified independently. Prior classifications were re-examined, not inherited.

### P0 — 1 finding

**P0-1 — The arm1 locked corpus now has a single surviving copy, and it is stored where Windows
is configured to delete it automatically.**
`data/aic_corpus/{features.npy, rows.jsonl, meta.json, objects.jsonl}` — a Phase 0B measurement
authority — exists only at
`C:\$Recycle.Bin\S-1-5-21-…-1000\$RRPV694\aic_corpus_clip_backup\`. Storage Sense is enabled
with Recycle Bin cleanup at 30 days (`08 = 1`, `256 = 30`); the files are dated 2026-08-09 and
become eligible around 2026-09-08; the volume is at 4.88 % free, which makes automatic runs
likely well before then; and the same subsystem permanently destroyed 1 238 MiB of load-bearing
data on this machine today at 18:15:40 with no Recycle Bin fallback.
*Evidence:* §19, §21, §22, §24. *Impact:* irreversible loss of a locked authority and of all
future Search V2 measurement reproducibility. *Fix (human-authorized, out of scope here):* copy
the four files to a durable location outside `%TEMP%` and outside the Recycle Bin — ideally on
`D:` (270 GiB free) — verify by SHA-256, and record the new location in the recovery ledger.
*Verify:* re-hash at the new path against the four digests in §19.

### P1 — 3 findings

**P1-1 — The OFF control is contaminated by a time-localized contention event, so the current
OFF/ON pair cannot anchor an absolute latency ceiling.**
Six of the seven slowest OFF samples, including the P95 sample itself, come from
`measured_pass_3` ordinals 19–25 — a sharp step from <= 2648 ms to >= 3557 ms sustained to the
end of the run, in queries that measured 2.0–2.8 s in both earlier passes. OFF
`measured_pass_2` had a maximum of 2806.67 ms, under the 2812 ms ceiling for all 25 samples,
with CV 0.223. *Evidence:* §7, §8, §10, §11. *Impact:* governance-blocking — any ceiling derived
from `ON_P95` inherits the contamination. *Fix:* a bounded re-baseline on a quiescent machine
(see §28), not a ceiling chosen from these numbers.

**P1-2 — The ON RSS failure is sustained with monotonic growth, not a single spike.**
1389 of 5676 measured samples (24.47 %) exceed the ceiling, beginning in `measured_pass_2` and
running to the final sample; the per-pass RSS floor rises 4843.81 -> 4860.43 -> 4882.98 MiB.
*Evidence:* §13. *Impact:* the "only 14.74 MiB over" framing materially understates the problem;
a fourth pass would probably have gone higher, and the governance question is not whether to
grant 15 MiB but whether growth is bounded. *Fix:* an N-pass RSS growth characterisation under
ON before any RSS ceiling decision.

**P1-3 — The measurement records no in-run contention instrumentation, so the OFF anomaly
cannot be causally attributed from the artifacts.**
`cpu_frequency` is captured once per arm and reports a static nominal 1200 MHz in both; there is
no per-sample CPU utilisation, thermal, pagefile/commit, disk-queue or concurrent-process data,
and no harness stdout/stderr in the evidence root. *Evidence:* §9, §11. *Impact:* forced this
review to classify contention as MODERATE on shape evidence alone. *Fix:* sample CPU frequency,
utilisation and commit charge alongside RSS on the existing 50 ms cadence, and persist harness
stdout/stderr.

### P2 — 5 findings

**P2-1 — F1 provenance sub-guard is inert (pre-existing, non-blocking).** Harness line 774
compares `binding_provenance` against lowercase `"original_vi"` while the runtime emits
uppercase enums. Re-audited case-correct: arm1 41/41 and arm2 41/41 authorized in the exact
authority-declared 19/22 split, ORIGINAL_VI 0 on both, 82/82 `query_en` hashes exact. Property
holds. *Fix (future harness work):* compare against the uppercase enum or assert set membership.

**P2-2 — F2 status distribution: discharged.** `STATUS_COUNTS = {complete: 24, partial: 1}`,
`PARTIAL_QUERY_IDS = [query-p1-22-kis]`, both ASR stop reasons — all now stated explicitly in
the remeasurement report §19, and confirmed authority-conformant. Retained only as a standing
reporting-hygiene requirement given this project's overclaim history.

**P2-3 — F3 q16 legacy TRAKE warning (informational).** Byte-identical on both arms (120 bytes,
`7682b47a…`), with identical q16 production results and identity. Pre-existing legacy route
behaviour, unrelated to Search V2.

**P2-4 — `on/rss_samples.jsonl` lacks the `after_run` phase row that `off/rss_samples.jsonl`
has.** Harness line 1014 sets the phase then sleeps 50 ms before `sampler.close()`; the
sampler's own wait is 50 ms and observed intervals ran about 63 ms, so whether a final row
lands is a race. Both files' line counts match their summaries' `sample_count_all_phases`
exactly (5059 / 8157), no data is missing, and official RSS uses only `measured_pass_*` rows.
Cosmetic asymmetry only. *Fix:* take an explicit final snapshot instead of relying on a tick.

**P2-5 — No harness stdout/stderr or launch log is preserved in the evidence root.** The
harness prints a JSON result line on completion; it is not captured. Folded into P1-3's fix.

```text
REVIEW_FINDING_COUNT=9
P0_COUNT=1
P1_COUNT=3
P2_COUNT=5
```

---

## 27. Verdict

```text
REVIEW_VERDICT=APPROVE_EVIDENCE_ONLY_MORE_CONTEXT_REQUIRED
PERFORMANCE_EVIDENCE_INDEPENDENTLY_VERIFIED=true
HUMAN_LATENCY_GOVERNANCE_AUTHORIZED=false
HUMAN_LATENCY_POLICY_DECISION_READY=false
```

The measurement itself is sound and is accepted: `REJECT_INVALID_MEASUREMENT` would be wrong,
and a frozen-gate FAIL is not a review REJECT.

`BLOCKED_SAFETY_INCIDENT` was seriously considered and is not chosen, for one reason: the
seven-file deletion is *proven* not to have touched the completed measurement, and a valid
completed measurement can coexist with a serious future-reproducibility incident. Conflating
them would misreport what the evidence shows. Human governance should note, however, that the
two verdicts converge in practice — the diagnostic step named below **cannot begin until
restoration happens**, so nothing is executable either way until a human acts. A human is free
to escalate to `BLOCKED_SAFETY_INCIDENT` on the strength of P0-1; this review does not object
to that reading and considers P0-1 to warrant action on its own timescale, independent of
Search V2.

No ceiling was chosen, proposed, or hinted at. `2812` and `4891` are untouched.

---

## 28. Exact next authorization

Authorized by this review — and only this:

1. **Human-authorized preservation of the arm1 corpus (P0-1).** Copy the four
   `$RRPV694\aic_corpus_clip_backup\` files to a durable location outside `%TEMP%` and outside
   the Recycle Bin, verify by SHA-256 against §19, and record the destination. This is a
   data-safety action, not a Search V2 action, and should not wait on anything else.
2. **Human-authorized restoration of the seven recovery files** per the plan in the companion
   forensics report, followed by a fresh independent 881/881 locked-input audit. Until this
   completes, no measurement of any kind can run.
3. **A bounded environment-and-baseline diagnostic**, after (2): re-establish a *quiescent* OFF
   baseline on the same locked inputs and same harness, with the P1-3 instrumentation added,
   and with the disk-space condition addressed first. Its purpose is to answer one question —
   *what is this machine's real current OFF baseline when it is not contended?* — and to
   characterise ON RSS growth over more than three passes (P1-2).

Explicitly **not** authorized: any latency or RSS ceiling change; a Human Latency Decision
Sheet; Phase 2B Runtime GO; Phase 3; precompute implementation; any rerun before restoration;
any production, test, fixture, authority or harness modification.

```text
LATENCY_CEILING_CHANGED=false
RSS_CEILING_CHANGED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE3_IMPLEMENTATION_AUTHORIZED=false
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
FIXTURES_CHANGED=false
AUTHORITIES_CHANGED=false
CANONICAL_HARNESS_CHANGED=false
USER_FILES_DELETED_BY_REVIEW=false
RESTORATION_PERFORMED=false
PUSHED=false
MERGED=false
NEXT_ACTION=HUMAN_AUTHORIZED_RECOVERY_FILE_PRESERVATION_AND_RESTORATION_THEN_BOUNDED_BASELINE_DIAGNOSTIC
```

---

## Primary safety

The canonical V2 fingerprint scanner was run against the read-only primary checkout before and
after this review.

```text
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_RECORD_COUNT=9216
PRIMARY_RACY_COUNT=0
PRIMARY_GIT_STDERR_BYTES=0
PRIMARY_STABLE=true
```

This matches the expected historical stable digest and the digest recorded at all five
measurement checkpoints. The after-review value is recorded in the session summary accompanying
this report. This review wrote nothing to `C:/Users/Admin/Code/AI Challenge`; its own output
lives in a separate detached worktree at `6ffac18`.
