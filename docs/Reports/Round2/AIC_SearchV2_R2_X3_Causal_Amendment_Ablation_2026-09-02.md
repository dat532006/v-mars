# AIC Search V2 — R2 X3 Causal Amendment + Paired Ablation (2026-09-02)

## 1. Kết luận điều hành

```text
EVALUATION_MODE=RETROSPECTIVE_SILVER_REFERENCE_X3_PAIRED_ABLATION
X3_AMENDMENT_STUDY_COMPLETE=true
X3_RECOMMENDATION=RECOMMEND_X3_A2
PRODUCTION_X3_CHANGED=false
CURRENT_X3_DEFAULT_UNCHANGED=true
CURRENT_PHASE5_POLICY=5x1
PHASE5_REOPENED=false
```

Phase A xác định nguyên nhân chính xác khác với giả thuyết ban đầu: RRF không phải sub-stage chôn năm ca strong/partial. Với current 5x1, `q4` đi `dedup 6 → RRF 4 → shot diversity 100`; `q26` đi `13 → 13 → 96`; `q1` đi `24 → 24 → 92`; `q6` đi `51 → 51 → 95`; `q20` đi `85 → 85 → 97`. Dominant cause của cả năm là `SHOT_DIVERSITY_REORDER`. Current shot diversity bảo toàn membership nhưng có thể đẩy một frame cùng shot với frame tốt hơn ở đầu list xuống tận cuối top100.

Hai amendment được pre-register trước final scoring. A1 bảo vệ mọi unique identity có best authoritative source rank ≤5; A2 dùng ngưỡng ≤10. Protected prefix được xếp theo `best_source_rank`, sau đó current RRF rank làm tie-break. Membership và thứ tự prefix được giữ; shot diversity không bị tắt mà tiếp tục trên tail, được seed bằng shot/frame của prefix và dùng phần capacity còn lại của các tier current.

A2 là candidate duy nhất giải quyết cả hai hard anchors: exact `q4 100→3`, `q26 96→13`. Trên toàn bộ 433 occurrences có best-source rank ≤10, số ca rơi ngoài Top20 giảm `18→0`, số ca demotion ≥10 giảm `22→2`, mean demotion giảm `6,56→3,42`. Exact aggregate tăng Top5 `4→5`, Top20 `5→6`, Top50 `7→9`; Top1/Top100 giữ `1/13`. Same-shot hit giữ `19/28`, median/P90 frame delta giữ `13/422`, final membership và distinct-shot count giữ nguyên. A2 có 3 query wins, 7 baseline wins, 18 ties và 0 severe regression; recommendation không dựa vào win count mà dựa vào causal target, TopK aggregate, guard và rank-protection breadth.

A2 chỉ được recommend cho human review. Production selector, default X3, Phase5 5x1 và Search V2 default OFF không đổi.

## 2. Git, authority và evidence reuse

```text
START_BRANCH=phase2-plus
START_HEAD=2e43523900429c759b7c1998e7217f043c85d195
ORIGIN_PHASE2_PLUS=5a9d982e5f4d70db032185af5f3a0dd78d14adb1
LOCAL_REMOTE_RELATION=LOCAL_AHEAD_BY_21_REMOTE_BEHIND_BY_0
CURRENT_PHASE5_POLICY=5x1
SAME_UPSTREAM_EVIDENCE=true
SAME_X3_INPUT_OCCURRENCES=true
X3_INPUT_REUSE_SAFE=true
ADDITIONAL_RUNTIME_REQUIRED=NONE
R2_TOTAL_QUERY_COUNT=30
PHASE5_APPLICABLE_QUERY_COUNT=28
TRAKE_EXCLUDED_QUERY_IDS=q8,q21
```

Nguồn chính là 28 policy-neutral V3 checkpoints, current 5x1 replay, Boundary/X3 v4 traces, official mapped identities/shot map và Silver fixture original 14.8/15. Mọi X3 policy dùng đúng cùng localization list và legacy list; không có retrieval, translation hay model call. `5x3` chỉ được đọc như explanatory history, không feed primary benchmark.

Silver semantics:

```text
SILVER_REFERENCE=true
ENGINEERING_REFERENCE=true
OFFICIAL_GT=false
SILVER_REFERENCE_SOURCE=ORIGINAL_14_8_SUBMISSION
```

Protected bytes trước study:

```text
runs/d1/manifest.jsonl=886445018C24638E346A945E01F841D4761C601D859D8547223432EB0F8ADDD3
runs/d1/queries.jsonl=445C507AF5C5224432B99E3F58E4ABFA0E35793BDCBB86E69937579998217F4B
```

## 3. Current X3 implementation chính xác

Current executable path trong `select_final_slots`:

1. Validate `LocalizationBundleV1`; yêu cầu legacy baseline có ít nhất 100 rows.
2. Sort localization theo `(-score, video_id, frame_idx, localization_id)`.
3. Exact-dedup localization theo `(video_id, frame_idx)`, giữ occurrence đầu.
4. Dùng legacy order hiện có làm source thứ hai; cross-source exact identity được RRF tự gộp.
5. RRF `score = Σ 1/(3 + rank0)`, tie-break bằng best zero-based source rank; cắt pre-diversity ở 100.
6. Nếu có authoritative shot map, refill các tier `(1,4,15,30,50)`: ưu tiên shot chưa dùng, rồi cho phép reuse shot nếu tier thiếu; unknown shot được coi là unique.
7. Cắt 100, yêu cầu đúng 100 unique identities và còn ít nhất một contribution `legacy_fused`.
8. Bất kỳ exception/invariant failure nào trả exact `legacy_fused[:100]` và reason `SEARCH_V2_X3_FALLBACK_TO_LEGACY`.

```text
X3_CURRENT_RRF_K=3
X3_DEDUP_ORDER=LOCALIZATION_EXACT_IDENTITY_DEDUP_THEN_CROSS_SOURCE_RRF_IDENTITY_MERGE
X3_RRF_ORDER=SUM_RECIPROCAL_RANK_THEN_BEST_SOURCE_RANK0_TIE_BREAK
X3_SHOT_DIVERSITY_ORDER=AFTER_PRE_DIVERSITY_TOP100_RRF_CUT
X3_FINAL_CUT_ORDER=AFTER_AUTHORITATIVE_SHOT_DIVERSITY
X3_FALLBACK_RULE=EXACT_LEGACY_PREFIX_ON_ANY_VALIDATION_OR_DENSITY_FAILURE
```

## 4. X3 stage ledger

Ledger deterministic cho 28 KIS/QA ghi:

```text
X0_RAW_X3_OCCURRENCES
X1_EXACT_IDENTITY_DEDUP
X2_RRF_PRE_DIVERSITY_TOP100
X3_AUTHORITATIVE_SHOT_DIVERSITY
X4_FINAL_100_VALIDATION
```

Aggregate current 5x1: 3.000 raw source occurrences, 2.914 unique candidates, 86 duplicates, 2.800 final slots và 2.566 distinct final shots. Mỗi record giữ source rank, source agreement/count, dedup rank, RRF score/rank/first-seen tie-break, official `(video_id, official_n, frame_idx)`, shot id, post-diversity/final rank và fallback state. `X3_STAGE_LEDGER_VALID=true`.

### Forensic anchors

| Query | Legacy rank | Loc rank | Dedup rank | RRF rank | Diversity rank | Final | Dominant cause |
|---|---:|---:|---:|---:|---:|---:|---|
| q4 | 2 | — | 6 | 4 | 100 | 100 | SHOT_DIVERSITY_REORDER |
| q26 | 8 | — | 13 | 13 | 96 | 96 | SHOT_DIVERSITY_REORDER |
| q1 | 21 | — | 24 | 24 | 92 | 92 | SHOT_DIVERSITY_REORDER |
| q6 | 49 | — | 51 | 51 | 95 | 95 | SHOT_DIVERSITY_REORDER |
| q20 | 83 | — | 85 | 85 | 97 | 97 | SHOT_DIVERSITY_REORDER |

`q4` cùng authoritative shot 7 với incoming rank-1 frame 676; current diversity tiêu một vote cho shot 7 ở rank 1 rồi đẩy exact frame 700 xuống rank 100. `q26` tương tự: exact đang RRF rank 13 nhưng trùng shot đã đại diện sớm hơn, nên xuống 96. Đây là behavior dự kiến của current H3 diversity rule, nhưng mâu thuẫn với yêu cầu mới là bảo vệ một identity upstream rank rất cao.

```text
RRF_SCORE_BURY_COUNT=0
DEDUP_EFFECT_COUNT=0
SHOT_DIVERSITY_CAUSAL_COUNT=5
FINAL_CUT_COUNT=0
CROSS_SOURCE_COMPETITION_COUNT=0
SINGLE_SOURCE_HIGH_RANK_NOT_PROTECTED_COUNT=2
SOURCE_AGREEMENT_UNDERUSED_COUNT=0
```

RRF hiện tại không gây material burial cho năm anchors. Vấn đề liên quan RRF là nó chỉ tạo pre-diversity order; current X3 không truyền một invariant “best-source top-K identity phải còn trong prefix” sang diversity. Cross-source agreement vẫn được RRF thưởng đúng; Phase A không chứng minh nhu cầu A3 agreement-aware.

## 5. Frozen amendment policies

| Policy | Rule | Shot diversity | Membership |
|---|---|---|---|
| A0 | Exact current X3 | current toàn list | current pre-diversity top100 |
| A1 | Prefix unique identities có best source rank ≤5 | seed bằng prefix, chạy current-order tail | không đổi |
| A2 | Prefix unique identities có best source rank ≤10 | seed bằng prefix, chạy current-order tail | không đổi |
| A3 | Không tạo | Phase A không có distinct cause | n/a |

Policy hashes:

```text
A0=4c8d7a424f5458cfb9719df5f5b438b4f86e19512fe969316fe5b1e42bbf819d
A1=2a212d4636655ff87fd1a144bc8d3c47031cc1544bf3b0448173d5849acd1bd0
A2=a1df4c495c6ac7ce156e4c33f56e1624520d89181e3af55fb35ab1062931aae7
POLICIES_FROZEN_BEFORE_FINAL_SCORING=true
```

Rule chỉ đọc identity, source provenance/rank, existing RRF rank và authoritative shot. Không hard-code query/video/frame/text/hash; không đọc Silver trong runtime hay experiment policy module. Prefix size bounded tối đa 10 unique ranks/source × 2 sources = 20; actual totals qua 28 query là A1 257 và A2 433 protected positions.

## 6. Deterministic replay và structural safety

Mỗi policy replay hai lần:

```text
A0_REPLAY_BYTE_IDENTICAL=true
A1_REPLAY_BYTE_IDENTICAL=true
A2_REPLAY_BYTE_IDENTICAL=true
A3_REPLAY_BYTE_IDENTICAL=NOT_APPLICABLE
RETRIEVAL_OR_MODEL_CALLS=0
```

Mọi output có đúng 100 unique official slots, giữ `video_id`, `official_n`, `frame_idx`, `shot_id`, có legacy contribution và không dùng fallback. Focused test cũng buộc A1 fallback về exact legacy prefix nếu baseline không đủ 100. Production path vẫn gọi current `select_final_slots`; experimental selector không được nối vào service.

## 7. Primary aggregate metrics

| Metric | A0 current | A1 K5 | A2 K10 |
|---|---:|---:|---:|
| Reference-video hit | 27 | 27 | 27 |
| Exact Top1 | 1 | 1 | 1 |
| Exact Top5 | 4 | 5 | 5 |
| Exact Top20 | 5 | 5 | 6 |
| Exact Top50 | 7 | 8 | 9 |
| Exact Top100 | 13 | 13 | 13 |
| Same-shot hit | 19 | 19 | 19 |
| Same-shot Top1/5/20/50/100 | 3/7/11/16/19 | 3/7/10/16/19 | 3/7/10/16/19 |
| Median best same-shot rank | 17 | 17 | 19 |
| Median nearest delta | 13 | 13 | 13 |
| P90 nearest delta | 422 | 422 | 422 |
| Distinct final shots | 2.566 | 2.566 | 2.566 |

Paired result:

| Candidate | Candidate wins | Baseline wins | Ties | Unresolved | Severe regressions |
|---|---:|---:|---:|---:|---:|
| A1 | 2 | 2 | 24 | 0 | 0 |
| A2 | 3 | 7 | 18 | 0 | 0 |

A2 tạo nhiều minor rank movements trong cùng membership, vì vậy strict lexicographic win count nghiêng baseline. Tuy nhiên exact threshold breadth tăng ở Top5/20/50, causal anchors được giải quyết và không có membership/same-shot-hit/nearest/severe loss. Same-shot ordering có trade-off nhẹ: median 17→19 và Top20 11→10; đây là limitation phải được human review, không bị che bởi aggregate hit count.

## 8. Rank-protection breadth

| Threshold | Policy | Cases | Mean demotion | Median | P90 | ≥10 | Outside Top20 | Outside Top50 | Outside Top100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ≤5 | A0 | 257 | 3,72 | 2 | 4 | 5 | 5 | 5 | 0 |
| ≤5 | A1 | 257 | 2,13 | 2 | 4 | 0 | 0 | 0 | 0 |
| ≤5 | A2 | 257 | 2,13 | 2 | 4 | 0 | 0 | 0 | 0 |
| ≤10 | A0 | 433 | 6,56 | 3 | 8 | 22 | 18 | 18 | 0 |
| ≤10 | A1 | 433 | 5,70 | 3 | 7 | 17 | 13 | 13 | 0 |
| ≤10 | A2 | 433 | 3,42 | 3 | 7 | 2 | 0 | 0 | 0 |
| ≤20 | A0 | 711 | 7,74 | 4 | 9 | 64 | 154 | 37 | 0 |
| ≤20 | A1 | 711 | 7,28 | 4 | 9 | 59 | 154 | 32 | 0 |
| ≤20 | A2 | 711 | 6,05 | 4 | 9 | 44 | 152 | 19 | 0 |

Vì metric được tính trên mọi authoritative input occurrence đủ threshold, không chỉ Silver exact identities, improvement là broad structural behavior chứ không chỉ hai anecdotes. K10 tạo lợi ích bổ sung có ý nghĩa trên ranks 6–10: nó cứu `q26` và loại toàn bộ 18 ca ≤10 nằm ngoài Top20. Smallest-near-best rule do đó chọn K10 thay vì K5.

## 9. Full 28-query paired table

`—` nghĩa exact absent. Shot là best authoritative same-shot rank. Severity của A1/A2 đều NONE cho mọi row.

| Q | Type | Best/Legacy/Loc | Dedup→RRF→Div | Exact A0/A1/A2 | Shot A0/A1/A2 | A1/A2 winner | Mechanism |
|---|---|---|---|---|---|---|---|
| q1 | KIS | 21/21/— | 24→24→92 | 92/92/92 | 17/17/19 | TIE/BASELINE | SHOT_DIVERSITY_REORDER |
| q2 | KIS | — | — | —/—/— | 28/28/28 | TIE/TIE | EXACT_ABSENT_INPUT |
| q3 | KIS | — | — | —/—/— | —/—/— | TIE/TIE | EXACT_ABSENT_INPUT |
| q4 | KIS | 2/2/— | 6→4→100 | 100/3/3 | 1/1/1 | CANDIDATE/CANDIDATE | SHOT_DIVERSITY_REORDER |
| q5 | KIS | 46/46/— | 49→49→43 | 43/43/44 | 43/43/44 | TIE/BASELINE | NO_MATERIAL_BURIAL |
| q6 | KIS | 49/49/— | 51→51→95 | 95/95/95 | 12/12/12 | TIE/TIE | SHOT_DIVERSITY_REORDER |
| q7 | QA | 1/1/1 | 1→1→1 | 1/1/1 | 1/1/1 | TIE/TIE | NO_MATERIAL_BURIAL |
| q9 | QA | — | — | —/—/— | 1/1/1 | TIE/TIE | EXACT_ABSENT_INPUT |
| q10 | KIS | — | — | —/—/— | —/—/— | TIE/BASELINE | EXACT_ABSENT_INPUT |
| q11 | KIS | 26/26/— | 28→28→25 | 25/25/26 | 25/25/26 | TIE/BASELINE | NO_MATERIAL_BURIAL |
| q12 | QA | — | — | —/—/— | —/—/— | TIE/TIE | EXACT_ABSENT_INPUT |
| q13 | KIS | — | — | —/—/— | —/—/— | TIE/TIE | EXACT_ABSENT_INPUT |
| q14 | KIS | 1/1/— | 6→2→2 | 2/2/2 | 2/2/2 | TIE/TIE | NO_MATERIAL_BURIAL |
| q15 | KIS | — | — | —/—/— | —/—/— | TIE/TIE | EXACT_ABSENT_INPUT |
| q16 | KIS | 63/63/— | 63→63→59 | 59/59/59 | 59/59/59 | TIE/TIE | NO_MATERIAL_BURIAL |
| q17 | KIS | — | — | —/—/— | 56/56/56 | TIE/TIE | EXACT_ABSENT_INPUT |
| q18 | KIS | — | — | —/—/— | 15/15/15 | TIE/TIE | EXACT_ABSENT_INPUT |
| q19 | QA | — | — | —/—/— | —/—/— | TIE/TIE | EXACT_ABSENT_INPUT |
| q20 | KIS | 83/83/— | 85→85→97 | 97/97/97 | 27/27/27 | TIE/TIE | SHOT_DIVERSITY_REORDER |
| q22 | KIS | — | — | —/—/— | —/—/— | BASELINE/BASELINE | EXACT_ABSENT_INPUT |
| q23 | QA | 17/17/— | 24→24→20 | 20/23/24 | 20/23/24 | BASELINE/BASELINE | NO_MATERIAL_BURIAL |
| q24 | KIS | — | — | —/—/— | 83/83/83 | TIE/TIE | EXACT_ABSENT_INPUT |
| q25 | KIS | 1/1/— | 6→2→2 | 2/2/2 | 2/2/2 | TIE/TIE | NO_MATERIAL_BURIAL |
| q26 | KIS | 8/8/— | 13→13→96 | 96/96/13 | 4/4/4 | TIE/CANDIDATE | SHOT_DIVERSITY_REORDER |
| q27 | QA | — | — | —/—/— | —/—/— | TIE/TIE | EXACT_ABSENT_INPUT |
| q28 | QA | 1/1/— | 11→3→3 | 3/2/2 | 3/2/2 | CANDIDATE/CANDIDATE | NO_MATERIAL_BURIAL |
| q29 | QA | — | — | —/—/— | 35/35/37 | TIE/BASELINE | EXACT_ABSENT_INPUT |
| q30 | QA | — | — | —/—/— | —/—/— | TIE/TIE | EXACT_ABSENT_INPUT |

Mechanical explanations và đầy đủ nearest/video/regression fields nằm trong machine CSV/JSON.

## 10. Hard anchors và guards

### q4

Current exact identity `L30_V072/700`, legacy source rank 2. Không có current 5x1 localization exact. Current stages là `dedup 6 → RRF 4 → diversity/final 100`. A1 và A2 đều đưa exact vào protected prefix rank 3; pre/post/final của candidate đều là 3. A policy claim rank protection mà để q4 quanh 100 sẽ thất bại; A1/A2 đều pass mechanism.

### q26

Current exact `L25_V062/13950`, legacy rank 8, `dedup/RRF 13 → diversity/final 96`. A1 K5 không áp dụng và giữ 96. A2 K10 áp dụng, đưa exact lên protected-prefix/final rank 13. Đây là discriminator chứng minh K10 có measurable benefit trên source ranks 6–10.

### q11 / q28

Trên primary 5x1, q11 exact/same-shot là `25`; A1 giữ `25`, A2 dịch nhẹ `26`, vẫn Top50 và không mất membership/shot. q28 cải thiện exact/same-shot `3→2` dưới cả A1/A2. Gains explanatory của 5x3 không được dùng để score primary candidate.

### q24

Exact absent ở mọi policy. Same-shot giữ nguyên rank 83, nearest delta giữ 352 và membership không đổi. Không tái hiện severe `q24` loss của 5x3.

### q2

Exact không có trong X3 input như dự đoán. Same-shot/order giữ rank 28, nearest delta giữ 60. Amendment không được thiết kế để invent exact q2.

## 11. Cost, diversity và boundedness

| Aggregate, 28 queries | A0 | A1 | A2 |
|---|---:|---:|---:|
| Raw occurrences | 3.000 | 3.000 | 3.000 |
| Unique candidates | 2.914 | 2.914 | 2.914 |
| Dedup count | 86 | 86 | 86 |
| Protected positions | 0 | 257 | 433 |
| Tail positions | 2.800 | 2.543 | 2.367 |
| Final membership differences | 0 | 0 | 0 |
| Distinct final shots | 2.566 | 2.566 | 2.566 |
| Mean offline replay per 28 queries | 12,19 s | 10,49 s | 13,24 s |

Timing gồm restore và current 5x1 reconstruction cho từng query, không phải production latency benchmark. RSS endpoint snapshots nằm khoảng 171–178 MiB, không phải peak watermark. Bounded work của A2 chỉ sort/tail refill trên current 100 candidates; không tăng candidate volume.

## 12. Validation

```text
FOCUSED_X3_AND_SHARED_TESTS=PASS (38 passed; 5.13 s)
FULL_AIC_TEST_RESULT=PASS (2131 passed, 3 skipped, 416 subtests passed; 191.23 s)
RUFF_CHECK=PASS
RUFF_FORMAT_CHECK=PASS (312 files already formatted)
GIT_DIFF_CHECK=PASS
FRONTEND_VALIDATION=NOT_RUN_NOT_TOUCHED
PROTECTED_RUNS_D1_UNCHANGED=true
```

Full suite dùng repository `.venv`, `PYTHONUTF8=1`, toàn bộ resolved `tests/test_aic*.py` và `tests/test_submission_path_guard.py`. Nó bao phủ legacy OFF behavior, promoted Phase3/4 behavior, current Phase5 5x1, q30 structurer, R1/current-year fixtures, X3 structural/operator contracts và new amendment contracts.

## 13. Recommendation

```text
X3_RECOMMENDATION=RECOMMEND_X3_A2
```

A2 thỏa causal objective và smallest-near-best rule: K5 đủ cứu q4 nhưng không thể cứu q26 rank 8; K10 có thêm lợi ích broad rõ trên 176 source-rank-6–10 occurrences, tăng exact Top20/Top50 và không tạo severe loss. Recommendation vẫn có caveat: strict paired baseline wins nhiều hơn, q11 dịch `25→26`, q23 `20→24`, q1 same-shot `17→19`, q29 same-shot `35→37`, và median same-shot 17→19. Vì vậy đây chỉ là candidate cho independent human promotion review, không phải production promotion.

## 14. Limitations

- Silver Reference là retrospective engineering reference, không phải official GT hay unseen-query proof.
- Candidate membership cố ý đóng băng ở current pre-diversity top100; study không đánh giá rescue identity nằm ngoài cut.
- Best-source protection có thể ưu tiên hai frames cùng shot trong prefix; distinct-shot count không đổi ở aggregate nhưng thứ tự vote thay đổi.
- Replay timing/RSS là diagnostics, không phải instrumented production SLA/peak.
- Không thử K20, RRF-k sweep, weights, learned ranker, per-query tuning hay A3.

## 15. Artifacts

- Protocol: `docs/Reports/Round2/data/r2_x3_causal_amendment_protocol_v1.json`
- Reuse manifest: `runs/r2-x3-causal-amendment-ablation/reuse_manifest.json`
- Stage ledger: `runs/r2-x3-causal-amendment-ablation/stage_ledger.jsonl`
- Replay proof: `runs/r2-x3-causal-amendment-ablation/replay_summary.json`
- Paired result: `runs/r2-x3-causal-amendment-ablation/paired_result.json`
- Full table: `runs/r2-x3-causal-amendment-ablation/paired_query_table.csv`

Artifact hashes:

```text
stage_ledger.jsonl=f43b52d10ab595e6de81aefb12061902835e239fe29f68ad9729bfb4d46e540b
replay_summary.json=1f945f179b5ec1c088970a5b2ad5aea9ab1e8295ac91154a4b278e14227899c0
paired_result.json=1fb7ef9b2d17eb5ee3440be38aadfeae33ec9d22a602a94882a3fa06c0a062a3
paired_query_table.csv=07ea18aa9f7aee6044ef2fd4801a08b8e403129a4c6c5c854ce2df9fce27b912
RESULT_DIGEST=81df160a8dec352aeac2b3c17991a9b2e439dafd4c05f126f3b0fea83615fa3c
```

## 16. Required machine summary

```text
START_BRANCH=phase2-plus
START_HEAD=2e43523900429c759b7c1998e7217f043c85d195

CURRENT_PHASE5_POLICY=5x1
PHASE5_REOPENED=false

CURRENT_X3_RRF_K=3
CURRENT_X3_STAGE_ORDER=X0_RAW_X3_OCCURRENCES>X1_EXACT_IDENTITY_DEDUP>X2_RRF_PRE_DIVERSITY_TOP100>X3_AUTHORITATIVE_SHOT_DIVERSITY>X4_FINAL_100_VALIDATION

X3_STAGE_LEDGER=runs/r2-x3-causal-amendment-ablation/stage_ledger.jsonl
X3_STAGE_LEDGER_VALID=true

Q4_DOMINANT_X3_CAUSE=SHOT_DIVERSITY_REORDER
Q4_INPUT_EXACT_RANK=2
Q4_AFTER_DEDUP_RANK=6
Q4_AFTER_RRF_RANK=4
Q4_AFTER_DIVERSITY_RANK=100
Q4_FINAL_RANK=100

Q26_DOMINANT_X3_CAUSE=SHOT_DIVERSITY_REORDER
Q26_INPUT_EXACT_RANK=8
Q26_AFTER_DEDUP_RANK=13
Q26_AFTER_RRF_RANK=13
Q26_AFTER_DIVERSITY_RANK=96
Q26_FINAL_RANK=96

Q1_DOMINANT_X3_CAUSE=SHOT_DIVERSITY_REORDER
Q6_DOMINANT_X3_CAUSE=SHOT_DIVERSITY_REORDER
Q20_DOMINANT_X3_CAUSE=SHOT_DIVERSITY_REORDER

RRF_SCORE_BURY_COUNT=0
DEDUP_EFFECT_COUNT=0
SHOT_DIVERSITY_CAUSAL_COUNT=5
CROSS_SOURCE_COMPETITION_COUNT=0
SINGLE_SOURCE_HIGH_RANK_NOT_PROTECTED_COUNT=2
SOURCE_AGREEMENT_UNDERUSED_COUNT=0

POLICIES_FROZEN_BEFORE_FINAL_SCORING=true
BASELINE_POLICY=A0_CURRENT_X3
A1_POLICY=BEST_SOURCE_PREFIX_PROTECTION_K5
A2_POLICY=BEST_SOURCE_PREFIX_PROTECTION_K10
A3_POLICY=NOT_JUSTIFIED_BY_PHASE_A

X3_INPUT_REUSE_SAFE=true
SAME_UPSTREAM_EVIDENCE=true
SAME_X3_INPUT_OCCURRENCES=true

A0_REPLAY_BYTE_IDENTICAL=true
A1_REPLAY_BYTE_IDENTICAL=true
A2_REPLAY_BYTE_IDENTICAL=true
A3_REPLAY_BYTE_IDENTICAL=NOT_APPLICABLE

A0_TOP1=1
A0_TOP5=4
A0_TOP20=5
A0_TOP50=7
A0_TOP100=13
A0_SAME_SHOT_HIT=19
A0_MEDIAN_DELTA=13
A0_P90_DELTA=422

A1_TOP1=1
A1_TOP5=5
A1_TOP20=5
A1_TOP50=8
A1_TOP100=13
A1_SAME_SHOT_HIT=19
A1_MEDIAN_DELTA=13
A1_P90_DELTA=422

A2_TOP1=1
A2_TOP5=5
A2_TOP20=6
A2_TOP50=9
A2_TOP100=13
A2_SAME_SHOT_HIT=19
A2_MEDIAN_DELTA=13
A2_P90_DELTA=422

A3_METRICS=NOT_APPLICABLE

A1_WIN_COUNT=2
A1_BASELINE_WIN_COUNT=2
A1_TIE_COUNT=24
A1_SEVERE_REGRESSIONS=0

A2_WIN_COUNT=3
A2_BASELINE_WIN_COUNT=7
A2_TIE_COUNT=18
A2_SEVERE_REGRESSIONS=0

A3_PAIRED_RESULT=NOT_APPLICABLE

Q4_BASELINE_RESULT=EXACT_100;SAME_SHOT_1
Q4_A1_RESULT=EXACT_3;SAME_SHOT_1
Q4_A2_RESULT=EXACT_3;SAME_SHOT_1
Q4_A3_RESULT=NOT_APPLICABLE

Q26_BASELINE_RESULT=EXACT_96;SAME_SHOT_4
Q26_A1_RESULT=EXACT_96;SAME_SHOT_4
Q26_A2_RESULT=EXACT_13;SAME_SHOT_4
Q26_A3_RESULT=NOT_APPLICABLE

Q11_GUARD_RESULT=A0_25;A1_25;A2_26;PRESENT_ALL
Q28_GUARD_RESULT=A0_3;A1_2;A2_2;IMPROVED
Q24_REGRESSION_GUARD_RESULT=SAME_SHOT_83_ALL;DELTA_352_ALL;MEMBERSHIP_UNCHANGED
Q2_ORDERING_GUARD_RESULT=SAME_SHOT_28_ALL;DELTA_60_ALL;EXACT_ABSENT_INPUT

HIGH_SOURCE_RANK_DEMOTION_BASELINE=LE10_MEAN_6.5612;MEDIAN_3;P90_8;GE10_22;OUTSIDE_TOP20_18
HIGH_SOURCE_RANK_DEMOTION_A1=LE10_MEAN_5.6998;MEDIAN_3;P90_7;GE10_17;OUTSIDE_TOP20_13
HIGH_SOURCE_RANK_DEMOTION_A2=LE10_MEAN_3.4157;MEDIAN_3;P90_7;GE10_2;OUTSIDE_TOP20_0
HIGH_SOURCE_RANK_DEMOTION_A3=NOT_APPLICABLE

FINAL_DISTINCT_SHOTS_BASELINE=2566
FINAL_DISTINCT_SHOTS_A1=2566
FINAL_DISTINCT_SHOTS_A2=2566
FINAL_DISTINCT_SHOTS_A3=NOT_APPLICABLE

X3_RECOMMENDATION=RECOMMEND_X3_A2

PRODUCTION_X3_CHANGED=false
CURRENT_X3_DEFAULT_UNCHANGED=true

NEXT_TASK=INDEPENDENT_X3_AMENDMENT_PROMOTION_REVIEW
NEXT_TASK_SUPPORTING_QUERY_IDS=q4,q26,q1,q6,q20

FULL_AIC_TEST_RESULT=PASS_2131_PASSED_3_SKIPPED_416_SUBTESTS
RUFF_CHECK=PASS
RUFF_FORMAT_CHECK=PASS_312_FILES
GIT_DIFF_CHECK=PASS

PROTECTED_RUNS_D1_UNCHANGED=true

REPORT=docs/Reports/Round2/AIC_SearchV2_R2_X3_Causal_Amendment_Ablation_2026-09-02.md
PUSHED=false

BLOCKERS=NONE
UNCERTAINTIES=RETROSPECTIVE_SILVER_NOT_OFFICIAL_GT;SAME_SHOT_MEDIAN_17_TO_19;A2_BASELINE_WINS_7_VS_CANDIDATE_WINS_3
```

## 17. Next task

```text
NEXT_TASK=INDEPENDENT_X3_AMENDMENT_PROMOTION_REVIEW
NEXT_TASK_SUPPORTING_QUERY_IDS=q4,q26,q1,q6,q20
```

ONE next task là independent review trên exact frozen base để quyết định có promote A2 hay không. Review đó không được tự động bật default, đổi Phase5, sửa Legacy Fusion, QA, TRAKE hay mở implementation frontier khác.

AIC R2 X3 AMENDMENT STUDY COMPLETE — A2 RECOMMENDED FOR HUMAN REVIEW, CURRENT X3 REMAINS UNCHANGED
