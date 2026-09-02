# AIC Search V2 — X3 A2 Independent Promotion Review (2026-09-03)

## 1. Kết luận điều hành

```text
X3_PROMOTION_REVIEW_VERDICT=PROMOTE_A2_RECOMMENDED
X3_A2_PROMOTION_REVIEW=PASS_RECOMMEND_PROMOTION
PRODUCTION_X3_CHANGED=false
CURRENT_X3_DEFAULT_UNCHANGED=true
SEARCH_V2_DEFAULT_UNCHANGED=true
```

A2 frozen `BEST_SOURCE_PREFIX_PROTECTION_K10` đạt promotion-review gate. Candidate khớp đúng policy/protocol/code và toàn bộ evidence đã đóng băng; A0 và A2 replay hai lần trên 28 query đều byte-identical và mọi per-query hash khớp study cũ. Hai hard anchors tái hiện đúng: `q4 100→3`, `q26 96→13`. Aggregate exact cải thiện Top5/Top20/Top50 từ `4/5/7` lên `5/6/9`; Top1/Top100 giữ `1/13`; same-shot hit giữ `19`; median/P90 nearest delta giữ `13/422`; không có severe regression, membership hoặc distinct-shot loss.

Verdict này chỉ khuyến nghị mở một task promotion riêng có phê duyệt người dùng. Session hiện tại không nối A2 vào service, không bật default, không đổi Phase5, Legacy Fusion, QA, TRAKE hay Search V2.

## 2. Phạm vi và ý nghĩa “independent”

Đây là independent process/session/code/evidence audit trên retrospective R2 Silver Reference. Không có tập R2 thứ hai chưa nhìn thấy.

```text
REVIEW_TYPE=INDEPENDENT_PROCESS_PROMOTION_REVIEW
EXTERNAL_INDEPENDENT_R2_SET_AVAILABLE=false
OFFICIAL_GT=false
UNSEEN_BTC_GENERALIZATION_CLAIM=false
```

Claim được phép: A2 đã pass independent promotion review trên frozen retrospective R2 Silver Reference và historical regression suite. Review không claim official BTC score, official GT accuracy, holdout performance hoặc guaranteed submission value.

## 3. Git và bảo vệ checkout

```text
START_BRANCH=phase2-plus
START_HEAD=284f719cd18bc6c141a94df60821f84ddd9dbef7
ORIGIN_PHASE2_PLUS=5a9d982e5f4d70db032185af5f3a0dd78d14adb1
LOCAL_REMOTE_RELATION=LOCAL_AHEAD_BY_24_REMOTE_BEHIND_BY_0
REVIEW_BRANCH=codex/x3-a2-promotion-review-20260903
REVIEW_WORKTREE=C:\Users\Admin\Code\AI Challenge-x3-a2-promotion-review
```

Primary checkout có 10.162 status rows và sáu tracked edits có sẵn, gồm hai protected files. Review dùng isolated worktree từ exact `284f719`; không reset/clean/stash/rebase/merge hoặc sửa primary checkout.

Protected primary bytes trước review:

```text
runs/d1/manifest.jsonl=886445018C24638E346A945E01F841D4761C601D859D8547223432EB0F8ADDD3
runs/d1/queries.jsonl=445C507AF5C5224432B99E3F58E4ABFA0E35793BDCBB86E69937579998217F4B
```

## 4. Frozen A2 integrity

| Evidence | Expected SHA-256 | Review | Result |
|---|---|---|---|
| protocol v1 | `09bf7266…376b` | exact bytes | PASS |
| A2 policy canonical hash | `a1df4c49…aae7` | code record | PASS |
| experiment module | `76d900b6…724a` | current review HEAD | PASS |
| checkpoint index | `dd8ff2ec…e885` | exact bytes | PASS |
| 28 checkpoint files/digests | index-bound | all 28 | PASS |
| Silver fixture | `b8bfd97e…16cd` | exact bytes | PASS |
| authoritative shot rows | `0604b3bf…9532` | authority archive | PASS |
| stage ledger | `f43b52d1…540b` | regenerated | PASS |
| replay summary | `1f945f17…99c0` | frozen artifact | PASS |
| paired result | `1fb7ef9b…62a3` | frozen artifact | PASS |
| paired CSV | `07ea18aa…b912` | frozen artifact | PASS |

```text
A2_POLICY_HASH_MATCH=true
A2_PROTOCOL_HASH_MATCH=true
A2_RESULT_ARTIFACT_HASHES_MATCH=true
A2_SOURCE_EVIDENCE_HASHES_MATCH=true
FROZEN_A2_INTEGRITY=true
```

Source checkpoint metadata bind engine HEAD `26133b4` và 15 engine file hashes. Trong isolated Git HEAD, 14/15 file khớp. File còn lại là `backend/aic/service.py`: checkpoint bind một pre-existing two-line TRAKE-only `diversify_tuples` edit. Exact bytes vẫn có trong protected primary checkout và hash `fdd0c673…498be`; tracked HEAD là `096b761e…6597`. Edit không nằm trong KIS/QA X3 replay path và offline replay không gọi service/retrieval/model. Đây là limitation về self-contained Git provenance, không phải mismatch của frozen evidence hoặc A2 behavior.

## 5. Line-by-line implementation audit

| Check | Result | Evidence | Risk |
|---|---|---|---|
| authoritative deterministic `best_source_rank` | PASS | min của deduped localization/legacy source rank | LOW |
| threshold đúng `<=10` | PASS | frozen dataclass + protocol hash | LOW |
| official exact identity | PASS | `(video_id, frame_idx)`, output mang `official_n` | LOW |
| protected prefix không duplicate | PASS | source-state dedup + all-28 test | LOW |
| protected order deterministic | PASS | `(best_source_rank, current_rrf_rank)` | LOW |
| RRF chỉ là tie-break | PASS | rank map không dùng Silver/score tuning | LOW |
| shot diversity còn active ở tail | PASS | `_diversify_tail` theo current tier capacities | LOW |
| prefix seed shot usage | PASS | protected shots/frames seed used sets | LOW |
| tail capacity finite | PASS | đúng `100-prefix_size` | LOW |
| membership không expand | PASS | set equality với pre-diversity Top100 | LOW |
| không Silver/GT runtime access | PASS | module source + import audit | LOW |
| không query/video/frame/text/hash special-case | PASS | source audit/test | LOW |
| fallback đúng current legacy prefix | PASS | controlled invalid states | LOW |
| invalid state fail closed | PASS | missing shot map, malformed bundle, duplicate output, wrong top | LOW |
| 100 unique official slots | PASS | 2.800/2.800 slots, all unique | LOW |

```text
A2_CODE_AUDIT_RESULT=PASS
NO_QUERY_SPECIFIC_HARDCODE=true
NO_SILVER_RUNTIME_LEAKAGE=true
THRESHOLD_EXACTLY_10=true
PROTECTED_PREFIX_DEDUP_VALID=true
SHOT_DIVERSITY_TAIL_BEHAVIOR_VALID=true
MEMBERSHIP_UNCHANGED_BY_POLICY=true
```

## 6. Current A0 và default wiring

Production contest path trong `run_phase3_plus_contest_cut` vẫn gọi `select_final_slots` tại `backend/aic/search_v2/localization.py`; service/localization không import experiment module. API/workspace model dùng `experimental_search_v2: bool = False`; frontend khởi tạo toggle bằng `useState(false)`.

```text
CURRENT_PRODUCTION_X3=A0_CURRENT_X3
A2_NOT_WIRED_TO_SERVICE=true
A2_DEFAULT_OFF=true
SEARCH_V2_DEFAULT_OFF=true
A0_REVIEW_REPLAY_MATCHES_FROZEN_A0=true
```

## 7. Replay reproducibility

Review regenerate stage ledger và replay A0/A2 hai lần từ exact checkpoint index. Không retrieval/model call. Cả 56 A0 và 56 A2 per-query run hashes khớp original study; regenerated ledger hash cũng khớp original.

```text
A2_REVIEW_REPLAY_BYTE_IDENTICAL=true
A2_REVIEW_REPLAY_MATCHES_ORIGINAL_STUDY=true
RETRIEVAL_OR_MODEL_CALLS=0
```

Offline replay diagnostics cho 28 queries: A0 `22.403 s`, `21.982 s`; A2 `21.449 s`, `17.273 s`. RSS endpoint snapshots khoảng `171.0–176.5 MiB`; đây không phải production SLA hoặc peak watermark.

## 8. Causal anchors

| Query | Best source | Dedup | RRF | A0 diversity/final | A2 protected | A2 final |
|---|---:|---:|---:|---:|---:|---:|
| q4 | 2 | 6 | 4 | 100 | yes | 3 |
| q26 | 8 | 13 | 13 | 96 | yes | 13 |
| q1 | 21 | 24 | 24 | 92 | no | 92 |
| q6 | 49 | 51 | 51 | 95 | no | 95 |
| q20 | 83 | 85 | 85 | 97 | no | 97 |

q4 và q26 được rescue chỉ bởi generic protected-prefix behavior. Membership, official identity, authoritative shot map và upstream evidence không đổi. Không có query-specific branch.

## 9. Full 28-query review table

`—` là absent. `Minor` là bounded ordering trade-off, không crossing severe gate.

| Q | Type | Exact A0→A2 | Shot A0→A2 | Nearest Δ A0→A2 | Best src | Protected | Winner | Review |
|---|---|---|---|---|---:|---:|---|---|
| q1 | KIS | 92→92 | 17→19 | 0→0 | 21 | no | A0 | Minor |
| q2 | KIS | —→— | 28→28 | 60→60 | — | no | tie | No change |
| q3 | KIS | —→— | —→— | 38→38 | — | no | tie | No change |
| q4 | KIS | 100→3 | 1→1 | 0→0 | 2 | yes | A2 | Improvement |
| q5 | KIS | 43→44 | 43→44 | 0→0 | 46 | no | A0 | Minor |
| q6 | KIS | 95→95 | 12→12 | 0→0 | 49 | no | tie | No change |
| q7 | QA | 1→1 | 1→1 | 0→0 | 1 | yes | tie | No change |
| q9 | QA | —→— | 1→1 | 145→145 | — | no | tie | No change |
| q10 | KIS | —→— | —→— | 128→128 | — | no | A0 | Minor nearest-rank order |
| q11 | KIS | 25→26 | 25→26 | 0→0 | 26 | no | A0 | Minor |
| q12 | QA | —→— | —→— | 94→94 | — | no | tie | No change |
| q13 | KIS | —→— | —→— | 13→13 | — | no | tie | No change |
| q14 | KIS | 2→2 | 2→2 | 0→0 | 1 | yes | tie | No change |
| q15 | KIS | —→— | —→— | —→— | — | no | tie | No change |
| q16 | KIS | 59→59 | 59→59 | 0→0 | 63 | no | tie | No change |
| q17 | KIS | —→— | 56→56 | 40→40 | — | no | tie | No change |
| q18 | KIS | —→— | 15→15 | 32→32 | — | no | tie | No change |
| q19 | QA | —→— | —→— | 422→422 | — | no | tie | No change |
| q20 | KIS | 97→97 | 27→27 | 0→0 | 83 | no | tie | No change |
| q22 | KIS | —→— | —→— | 237→237 | — | no | A0 | Minor nearest-rank order |
| q23 | QA | 20→24 | 20→24 | 0→0 | 17 | no | A0 | Minor |
| q24 | KIS | —→— | 83→83 | 352→352 | — | no | tie | Guard pass |
| q25 | KIS | 2→2 | 2→2 | 0→0 | 1 | yes | tie | No change |
| q26 | KIS | 96→13 | 4→4 | 0→0 | 8 | yes | A2 | Improvement |
| q27 | QA | —→— | —→— | 744→744 | — | no | tie | No change |
| q28 | QA | 3→2 | 3→2 | 0→0 | 1 | yes | A2 | Improvement |
| q29 | QA | —→— | 35→37 | 25→25 | — | no | A0 | Minor |
| q30 | QA | —→— | —→— | 560→560 | — | no | tie | No change |

Mọi row có `membership_changed=false` và `identity_changed=false`.

## 10. Aggregate và broad rank protection

| Metric | A0 | A2 |
|---|---:|---:|
| Exact Top1 | 1 | 1 |
| Exact Top5 | 4 | 5 |
| Exact Top20 | 5 | 6 |
| Exact Top50 | 7 | 9 |
| Exact Top100 | 13 | 13 |
| Same-shot hit | 19 | 19 |
| Median same-shot rank | 17 | 19 |
| Median nearest delta | 13 | 13 |
| P90 nearest delta | 422 | 422 |

| Threshold | Policy | Cases | Mean demotion | Median | P90 | ≥10 | Outside T20 | Outside T50 | Outside T100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ≤5 | A0 | 257 | 3.724 | 2 | 4 | 5 | 5 | 5 | 0 |
| ≤5 | A2 | 257 | 2.132 | 2 | 4 | 0 | 0 | 0 | 0 |
| ≤10 | A0 | 433 | 6.561 | 3 | 8 | 22 | 18 | 18 | 0 |
| ≤10 | A2 | 433 | 3.416 | 3 | 7 | 2 | 0 | 0 | 0 |
| ≤20 | A0 | 711 | 7.744 | 4 | 9 | 64 | 154 | 37 | 0 |
| ≤20 | A2 | 711 | 6.055 | 4 | 9 | 44 | 152 | 19 | 0 |

Broad ≤10 protection reproduce trên 433 occurrences, không chỉ q4/q26. Paired result `A2 wins 3 / A0 wins 7 / ties 18` không tự động bác A2 vì winner là lexicographic per-query rank movement: bảy A0 wins đều bounded order changes, trong khi A2 cứu hai catastrophic hard anchors và tăng ba exact TopK thresholds mà không làm mất membership/same-shot hit/nearest aggregate. Baseline-win count vẫn được giữ như limitation; median same-shot `17→19` là trade-off thật.

## 11. Structural, identity, fallback và boundedness

```text
RAW_OCCURRENCES=3000
UNIQUE_INPUT_CANDIDATES=2914
A2_PROTECTED_POSITIONS=433
A2_TAIL_POSITIONS=2367
FINAL_SLOTS=2800
FINAL_MEMBERSHIP_CHANGED=0
FINAL_DISTINCT_SHOTS_BASELINE=2566
FINAL_DISTINCT_SHOTS_A2=2566
```

A2 giữ `(video_id, official_n)` locator, `frame_idx` submission identity, authoritative `shot_id`, legacy contribution và deterministic ordering. Nó không thêm candidate, model call, retrieval, external data, storage dependency hoặc unbounded work.

Controlled fallback checks pass cho insufficient legacy density, missing shot map, malformed localization, wrong final bound, duplicate invalid candidate output và invariant failure. Mọi case quay về exact current `legacy_fused[:top]` cùng authorized stop reason.

```text
STRUCTURAL_CONTRACT_RESULT=PASS
FALLBACK_REVIEW_RESULT=PASS
IDENTITY_REVIEW_RESULT=PASS
BOUNDEDNESS_REVIEW_RESULT=PASS
```

## 12. Historical regression validation

Focused promotion/X3/shared tests:

```text
31 passed in 85.45s
```

Full resolved AIC scope (`tests/test_aic*.py` + `tests/test_submission_path_guard.py`):

```text
2120 passed, 9 skipped, 415 subtests passed in 323.24s
```

Initial isolated run có một `FileNotFoundError` vì missing preserved untracked `runs/r2-silver-calibration/HOLDOUT_OPENED.json`. Exact primary artifact hash `b620b001…9677` được junction vào isolated review; test riêng pass và full rerun pass. Không sửa code/fixture để xử lý failure.

Frontend không touched và không run. Ruff/diff results được ghi ở final task output sau docs commit.

## 13. Operator value và trade-off

X3 cung cấp tối đa 100 official frames cho người vận hành. Đưa q4 từ slot 100 lên 3 và q26 từ 96 lên 13 làm hai strong-source identities xuất hiện sớm hơn đáng kể trong review list. Điều này không đảm bảo submission hoặc official score. So với đó, q11 `25→26`, q23 `20→24`, q1 same-shot `17→19`, q29 `35→37` vẫn ở trong list, không mất shot/membership và không crossing severe gate. Với mục tiêu operator triage, hard-anchor rescue và broad ≤10 protection có giá trị thực dụng lớn hơn các minor reorder đã quan sát.

## 14. Limitations

- R2 Silver Reference là retrospective engineering benchmark, không phải unseen holdout hoặc official GT.
- Strict paired A0 wins nhiều hơn A2 (`7 vs 3`); recommendation dựa trên severity/causal breadth, không che win count.
- Median same-shot rank giảm `17→19`; Top20 same-shot count lịch sử giảm `11→10` dù total hit giữ 19.
- Source-generation `service.py` exact bytes là protected uncommitted TRAKE-only edit, không self-contained trong review Git HEAD.
- Offline runtime/RSS không phải production SLA/peak measurement.
- Candidate chỉ reorder current pre-diversity Top100; không rescue identity ngoài membership đó.

## 15. Recommendation và exact next task

```text
X3_PROMOTION_REVIEW_VERDICT=PROMOTE_A2_RECOMMENDED
NEXT_TASK=EXPLICIT_HUMAN_APPROVED_A2_PRODUCTION_PROMOTION
NEXT_TASK_SUPPORTING_EVIDENCE=q4,q26;LE10_433_CASES;TOP5_TOP20_TOP50;ZERO_SEVERE;FULL_REGRESSION_PASS
```

Bước sau duy nhất là một task production promotion riêng, có explicit human approval và allowlist rõ, để nối frozen A2 vào production X3. Task đó phải giữ fallback/default/identity contracts và tự có validation/promotion gate. Review này không cấp quyền tự động thực hiện bước đó.

## 16. Required machine summary

```text
START_BRANCH=phase2-plus
START_HEAD=284f719cd18bc6c141a94df60821f84ddd9dbef7
FINAL_HEAD=RECORDED_BY_GIT_AFTER_FINAL_REVIEW_COMMIT

REVIEW_TYPE=INDEPENDENT_PROCESS_PROMOTION_REVIEW
EXTERNAL_INDEPENDENT_R2_SET_AVAILABLE=false
CURRENT_PHASE5_POLICY=5x1
CURRENT_PRODUCTION_X3=A0_CURRENT_X3
A2_POLICY=BEST_SOURCE_PREFIX_PROTECTION_K10
A2_POLICY_HASH_MATCH=true
A2_PROTOCOL_HASH_MATCH=true
A2_RESULT_ARTIFACT_HASHES_MATCH=true
A2_SOURCE_EVIDENCE_HASHES_MATCH=true
FROZEN_A2_INTEGRITY=true
A2_CODE_AUDIT_RESULT=PASS
NO_QUERY_SPECIFIC_HARDCODE=true
NO_SILVER_RUNTIME_LEAKAGE=true
THRESHOLD_EXACTLY_10=true
PROTECTED_PREFIX_DEDUP_VALID=true
SHOT_DIVERSITY_TAIL_BEHAVIOR_VALID=true
MEMBERSHIP_UNCHANGED_BY_POLICY=true
A0_REVIEW_REPLAY_MATCHES_FROZEN_A0=true
A2_REVIEW_REPLAY_BYTE_IDENTICAL=true
A2_REVIEW_REPLAY_MATCHES_ORIGINAL_STUDY=true
Q4_REPRODUCED=true
Q4_A0_EXACT_RANK=100
Q4_A2_EXACT_RANK=3
Q26_REPRODUCED=true
Q26_A0_EXACT_RANK=96
Q26_A2_EXACT_RANK=13
Q11_REVIEW_RESULT=ACCEPTABLE_MINOR_ORDER_CHANGE_25_TO_26
Q28_REVIEW_RESULT=IMPROVEMENT_3_TO_2
Q24_REVIEW_RESULT=NO_CHANGE_GUARD_PASS
Q2_REVIEW_RESULT=NO_CHANGE_GUARD_PASS
Q23_REVIEW_RESULT=ACCEPTABLE_MINOR_ORDER_CHANGE_20_TO_24
Q1_REVIEW_RESULT=ACCEPTABLE_MINOR_SAME_SHOT_17_TO_19
Q29_REVIEW_RESULT=ACCEPTABLE_MINOR_SAME_SHOT_35_TO_37
A0_TOP1=1
A0_TOP5=4
A0_TOP20=5
A0_TOP50=7
A0_TOP100=13
A0_SAME_SHOT_HIT=19
A0_MEDIAN_SAME_SHOT_RANK=17
A0_MEDIAN_DELTA=13
A0_P90_DELTA=422
A2_TOP1=1
A2_TOP5=5
A2_TOP20=6
A2_TOP50=9
A2_TOP100=13
A2_SAME_SHOT_HIT=19
A2_MEDIAN_SAME_SHOT_RANK=19
A2_MEDIAN_DELTA=13
A2_P90_DELTA=422
A2_CANDIDATE_WIN_COUNT=3
A2_BASELINE_WIN_COUNT=7
A2_TIE_COUNT=18
A2_SEVERE_REGRESSIONS=0
LE10_BASELINE_MEAN_DEMOTION=6.561200923787529
LE10_A2_MEAN_DEMOTION=3.415704387990762
LE10_BASELINE_GE10_COUNT=22
LE10_A2_GE10_COUNT=2
LE10_BASELINE_OUTSIDE_TOP20=18
LE10_A2_OUTSIDE_TOP20=0
FINAL_MEMBERSHIP_CHANGED=0
FINAL_DISTINCT_SHOTS_BASELINE=2566
FINAL_DISTINCT_SHOTS_A2=2566
STRUCTURAL_CONTRACT_RESULT=PASS
FALLBACK_REVIEW_RESULT=PASS
IDENTITY_REVIEW_RESULT=PASS
BOUNDEDNESS_REVIEW_RESULT=PASS
HISTORICAL_REGRESSION_RESULT=PASS
FULL_AIC_TEST_RESULT=PASS_2120_PASSED_9_SKIPPED_415_SUBTESTS
RUFF_CHECK=PASS
RUFF_FORMAT_CHECK=PASS_310_FILES
GIT_DIFF_CHECK=PASS
FRONTEND_VALIDATION=NOT_RUN_NOT_TOUCHED
X3_PROMOTION_REVIEW_VERDICT=PROMOTE_A2_RECOMMENDED
PRODUCTION_X3_CHANGED=false
CURRENT_X3_DEFAULT_UNCHANGED=true
SEARCH_V2_DEFAULT_UNCHANGED=true
NEXT_TASK=EXPLICIT_HUMAN_APPROVED_A2_PRODUCTION_PROMOTION
PROTECTED_RUNS_D1_UNCHANGED=true
REPORT=docs/Reports/Round2/AIC_SearchV2_X3_A2_Independent_Promotion_Review_2026-09-03.md
COMMITS=5af0ee9;FINAL_REVIEW_COMMIT_RECORDED_BY_GIT
PUSHED=false
BLOCKERS=NONE
UNCERTAINTIES=RETROSPECTIVE_SILVER_NOT_OFFICIAL_GT;MEDIAN_SAME_SHOT_17_TO_19;SOURCE_SERVICE_BYTES_UNCOMMITTED_TRAKE_ONLY
```

AIC X3 A2 INDEPENDENT PROMOTION REVIEW PASS — A2 MAY PROCEED TO EXPLICIT HUMAN-APPROVED PRODUCTION PROMOTION, CURRENT X3 REMAINS UNCHANGED
