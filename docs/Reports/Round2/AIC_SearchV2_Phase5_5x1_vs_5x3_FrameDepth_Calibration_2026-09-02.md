# AIC Search V2 — Phase5 5x1 vs 5x3 Frame-Depth Calibration (2026-09-02)

## 1. Kết luận điều hành

```text
EVALUATION_MODE=RETROSPECTIVE_SILVER_REFERENCE_FRAME_DEPTH_CALIBRATION
PHASE5_FRAME_DEPTH_RECOMMENDATION=KEEP_5X1
PRODUCTION_CONFIG_CHANGED=false
PRODUCTION_MAX_FRAMES_PER_CLUE=1
NEXT_TASK=X3_AMENDMENT
```

5x3 đã làm đúng điều counterfactual trước đó dự đoán: exact frame mới của `q4`, `q11`, `q28` sống qua retain, rematch và đi vào X3 bằng cả localization lẫn legacy evidence. Tuy nhiên cải thiện cuối không đủ rộng và đi kèm regression đáng kể. `q11` tăng exact rank `25→8`, `q28` tăng `3→1`, nhưng `q4` chỉ tăng `100→95` dù exact localization đứng rank 4 trước X3. Trên 28 query, 5x3 thắng 5, 5x1 thắng 18, hòa 5; trong 5 candidate wins chỉ 3 là exact-rank wins, còn `q9,q19` chỉ cải thiện nearest-frame diagnostic.

Aggregate exact Top1 tăng `1→2`, nhưng Top5/20/50/100 không đổi; same-shot giảm `19→18`, P90 delta xấu `422→560`, và `q24` là severe regression vì same-shot `83→absent`. K3 vì vậy chưa được biện minh làm candidate promotion. Production tiếp tục 5x1. Causal frontier kế tiếp là `X3_AMENDMENT`, không phải tăng frame depth tự động.

## 2. Mục tiêu, authority và provenance

Thí nghiệm trả lời đúng một câu hỏi: giữ ba ordered within-video candidates hiện có thay vì một có tạo cải thiện downstream sau rematch, X2 neutral và X3 current hay không. Không thay đổi số target videos, Phase3, Phase4, scorer, X2, X3, legacy RRF, QA, TRAKE, q30, OCR/ASR hay video rescue.

```text
START_BRANCH=phase2-plus
START_HEAD=be468b55fb3a5f24c10a07a3ccf9020248b4e943
ORIGIN_PHASE2_PLUS=5a9d982e5f4d70db032185af5f3a0dd78d14adb1
LOCAL_REMOTE_RELATION=LOCAL_AHEAD_BY_17_REMOTE_BEHIND_BY_0
CHECKPOINT_ENGINE_HEAD=26133b479413319cdf33631a1dc5e6b340bb5064
R2_TOTAL_QUERY_COUNT=30
PHASE5_APPLICABLE_QUERY_COUNT=28
TRAKE_EXCLUDED_QUERY_IDS=q8,q21
SILVER_REFERENCE=true
ENGINEERING_REFERENCE=true
OFFICIAL_GT=false
SILVER_REFERENCE_SOURCE=ORIGINAL_14_8_SUBMISSION
```

Protected bytes lúc bắt đầu và sau validation:

```text
runs/d1/manifest.jsonl=886445018C24638E346A945E01F841D4761C601D859D8547223432EB0F8ADDD3
runs/d1/queries.jsonl=445C507AF5C5224432B99E3F58E4ABFA0E35793BDCBB86E69937579998217F4B
```

Authority chain gồm immutable closeout V3, Boundary/X3 v4, Silver fixture original 14.8/15, authoritative shot rows và exact frozen code hashes. Current shared runtime bytes khớp toàn bộ 15 hashes trong V3 manifest, kể cả current dirty `service.py`; module/script calibration mới không sửa shared runtime.

## 3. Vì sao chọn K3

Boundary diagnostic trước đó cho thấy exact preservation ở reached reference videos tăng `1/14→4/14` khi K1→K3 và không tăng thêm ở K5. Ba exact cases mới là `q4,q11,q28`; same-shot mới là `q11,q28`. K3 vì vậy là depth nhỏ nhất có direct evidence. K5 và 10x1 không được mở lại trong task này.

## 4. Hai policy đóng băng và win rules

| Policy | Videos | Clues/video | Frames/clue | Retain order | Shot-diverse retain |
|---|---:|---:|---:|---|---:|
| `BASELINE_5X1` | 5 | 3 | 1 | current ordered prefix | false |
| `CANDIDATE_5X3` | 5 | 3 | 3 | current ordered prefix | false |

`ONLY_POLICY_DIFFERENCE_MAX_FRAMES_PER_CLUE=true`.

Protocol được freeze trước scoring. Winner ưu tiên: exact presence/rank, rồi authoritative same-shot presence/rank, rồi nearest delta/rank như diagnostic yếu. Severe regression là exact present→absent, exact rank giảm ít nhất 10, crossing Top5→ngoài Top20 / Top20→ngoài Top50 / Top50→ngoài Top100, hoặc same-shot present→absent. Nearest improvement không thể lấn át exact/same-shot regression.

## 5. Evidence reuse

```text
CHECKPOINT_REUSE_SAFE=true
SAME_UPSTREAM_EVIDENCE=true
SAME_PHASE5_TARGET_VIDEOS=true
SAME_WITHIN_VIDEO_ORDER=true
NO_RETRIEVAL_OR_MODEL_CALLS_DURING_REPLAY=true
```

V3 có đủ 28/28 checkpoints. Trong current top-5 có 200 target/clue runs; không thiếu run, ordered list ngắn nhất có 41 candidates, dài nhất 632, nên mọi K3 cut đều có evidence thật. Cùng checkpoint digest, target-pair digest, full-order digest và 49.774 scored rows feed hai policy. Source plan, Phase2B, Phase3, Phase4, top-5 targets, clue bindings, official identities, shot IDs, scores và tie-break order đều bất biến.

## 6. Boundedness và interface safety

Worst case K3 là `5 videos × 3 clues/video × 3 frames/clue = 45` localizations/query. Existing experimental function arguments và dynamic `ResourceBoundsV1` biểu diễn capacity 45 mà không sửa `LocalizationBundleV1`, global interface hay production constant. Actual retained totals là 200 (K1) và 600 (K3), đúng 1/3 frame cho 200 runs.

Replay fail closed nếu một top-5 target/clue run thiếu hoặc không có đủ ba ordered candidates. Mọi row giữ nguyên `(video_id, official_n)` từ authoritative corpus, `frame_idx` submission identity và `shot_id`; không synthesize FPS/PTS và không collapse ordinal/frame identity.

## 7. Deterministic downstream replay

Mỗi policy chạy hai lần qua real current path: retain → refinement bundle → Phase3/4 rematch → X2 empty-neutral → X3 RRF/shot diversity → 100 official slots.

```text
BASELINE_5X1_REPLAY_BYTE_IDENTICAL=true
CANDIDATE_5X3_REPLAY_BYTE_IDENTICAL=true
BASELINE_REPLAY_MS=7908.986,8173.423
CANDIDATE_REPLAY_MS=8677.308,8871.655
```

Per-query output SHA-256 giống hệt giữa run 1 và run 2 cho cả 56 policy/query pairs. Timing và RSS diagnostics không nằm trong canonical policy output.

## 8. Full 28-query paired result

`—` nghĩa absent, không phải rank 101. Shot là best authoritative same-shot final rank. Winner có thể dùng nearest rank sau khi các metric mạnh hơn hòa.

| Q | Type | Ref video | Exact 5x1 | Exact 5x3 | Delta 5x1 | Delta 5x3 | Shot 5x1 | Shot 5x3 | Ret exact 5x1/5x3 | X3 input 5x1/5x3 | Winner | Severity |
|---|---|---|---:|---:|---:|---:|---:|---:|---|---|---|---|
| q1 | KIS | L24_V035 | 92 | 94 | 0 | 0 | 17 | 24 | N/N | 21/21 | BASELINE_WIN | NONE |
| q2 | KIS | L21_V013 | — | — | 60 | 60 | 28 | 38 | N/N | —/— | BASELINE_WIN | NONE |
| q3 | KIS | L24_V044 | — | — | 38 | 38 | — | — | N/N | —/— | BASELINE_WIN | NONE |
| q4 | KIS | L30_V072 | 100 | 95 | 0 | 0 | 1 | 1 | N/Y | 2/2 | CANDIDATE_WIN | NONE |
| q5 | KIS | L21_V022 | 43 | 48 | 0 | 0 | 43 | 48 | N/N | 46/46 | BASELINE_WIN | NONE |
| q6 | KIS | L22_V024 | 95 | 97 | 0 | 0 | 12 | 16 | N/N | 49/49 | BASELINE_WIN | NONE |
| q7 | QA | L21_V009 | 1 | 1 | 0 | 0 | 1 | 1 | Y/Y | 1/1 | TIE | NONE |
| q9 | QA | L26_V161 | — | — | 145 | 121 | 1 | 1 | N/N | —/— | CANDIDATE_WIN | NONE |
| q10 | KIS | L26_V120 | — | — | 128 | 128 | — | — | N/N | —/— | BASELINE_WIN | NONE |
| q11 | KIS | L26_V392 | 25 | 8 | 0 | 0 | 25 | 8 | N/Y | 26/7 | CANDIDATE_WIN | NONE |
| q12 | QA | L26_V192 | — | — | 94 | 94 | — | — | N/N | —/— | BASELINE_WIN | NONE |
| q13 | KIS | L26_V422 | — | — | 13 | 13 | — | — | N/N | —/— | TIE | NONE |
| q14 | KIS | L23_V010 | 2 | 2 | 0 | 0 | 2 | 2 | N/N | 1/1 | TIE | NONE |
| q15 | KIS | L26_V074 | — | — | — | — | — | — | N/N | —/— | TIE | NONE |
| q16 | KIS | L29_V014 | 59 | 63 | 0 | 0 | 59 | 63 | N/N | 63/63 | BASELINE_WIN | NONE |
| q17 | KIS | L30_V026 | — | — | 40 | 40 | 56 | 63 | N/N | —/— | BASELINE_WIN | NONE |
| q18 | KIS | L23_V017 | — | — | 32 | 32 | 15 | 17 | N/N | —/— | BASELINE_WIN | NONE |
| q19 | QA | L30_V043 | — | — | 422 | 75 | — | — | N/N | —/— | CANDIDATE_WIN | NONE |
| q20 | KIS | L25_V060 | 97 | 98 | 0 | 0 | 27 | 29 | N/N | 83/83 | BASELINE_WIN | NONE |
| q22 | KIS | L26_V470 | — | — | 237 | 237 | — | — | N/N | —/— | BASELINE_WIN | NONE |
| q23 | QA | L25_V012 | 20 | 21 | 0 | 0 | 20 | 21 | N/N | 17/17 | BASELINE_WIN | NONE |
| q24 | KIS | L23_V013 | — | — | 352 | 1471 | 83 | — | N/N | —/— | BASELINE_WIN | **SEVERE** |
| q25 | KIS | L25_V045 | 2 | 2 | 0 | 0 | 2 | 2 | N/N | 1/1 | TIE | NONE |
| q26 | KIS | L25_V062 | 96 | 97 | 0 | 0 | 4 | 4 | N/N | 8/8 | BASELINE_WIN | NONE |
| q27 | QA | L24_V026 | — | — | 744 | 744 | — | — | N/N | —/— | BASELINE_WIN | NONE |
| q28 | QA | L26_V450 | 3 | 1 | 0 | 0 | 3 | 1 | N/Y | 1/1 | CANDIDATE_WIN | NONE |
| q29 | QA | L26_V439 | — | — | 25 | 25 | 35 | 45 | N/N | —/— | BASELINE_WIN | NONE |
| q30 | QA | L26_V254 | — | — | 560 | 560 | — | — | N/N | —/— | BASELINE_WIN | NONE |

Candidate wins: `q4,q9,q11,q19,q28`. Baseline wins: `q1,q2,q3,q5,q6,q10,q12,q16,q17,q18,q20,q22,q23,q24,q26,q27,q29,q30`. Ties: `q7,q13,q14,q15,q25`. Unresolved: none.

## 9. q2 / q4 / q11 / q28 deep dives

### q2

Exact within-video rank 10 và same-shot rank 5, nên K3 không trực tiếp giữ được evidence hỗ trợ. Exact vẫn absent sau rematch/X3; same-shot final giảm rank `28→38`. q2 không hỗ trợ K3 downstream.

### q4

```text
within-video exact          2
5x1 retained exact          false
5x3 retained exact          true
5x3 after rematch exact     true
5x3 X3 localization rank    4
legacy X3 rank              2
5x1 final exact             100
5x3 final exact              95
```

5x3 thật sự đưa exact localization vào X3, và exact final slot ghi cả hai sources `search_v2_phase5,legacy_fused`. Tuy nhiên X3 chỉ nâng 5 bậc và vẫn chôn exact ở rank 95. Đây là causal proof rằng retain depth giải quyết survival nhưng không giải quyết final ranking cho q4.

### q11

Exact/same-shot within rank 2. K1 mất cả hai; K3 giữ, rematch giữ, localization đưa exact vào X3 rank 7 cạnh legacy rank 26. Final exact/same-shot tăng `25→8`. q11 là lợi ích downstream rõ ràng của K3.

### q28

Exact/same-shot within rank 3. K1 mất cả hai; K3 giữ và exact localization vào X3 rank 4 cạnh legacy rank 1. Final tăng `3→1`. q28 cũng hưởng lợi rõ ràng.

## 10. q1 / q16 / q26 controls

- `q1`: exact within rank 7, đúng kỳ vọng K3 không giữ. Exact final xấu nhẹ `92→94`, same-shot `17→24`; thay đổi do extra localization cạnh tranh trong X3, không phải direct exact rescue.
- `q16`: exact within rank 45, K3 không giữ. Exact final `59→63`; không có claim rescue.
- `q26`: reference video ngoài top-5, cả hai policy không chạy within-video reference. Exact final `96→97`, same-shot giữ rank 4; không claim K3 sửa q26.

Ngoài supporting set, `q9` và `q19` cải thiện chỉ ở nearest delta (`145→121`, `422→75`) mà không có exact rescue; đây là weak diagnostics. `q24` regress severe dù reference video ngoài top-5: extra candidates từ các target khác đổi competition/order trong X3, làm same-shot rank 83 biến mất và nearest delta thành 1.471.

## 11. Final-output metrics

| Metric | 5x1 | 5x3 |
|---|---:|---:|
| Reference-video hit | 27/28 | 27/28 |
| Exact Top1 | 1/28 | 2/28 |
| Exact Top5 | 4/28 | 4/28 |
| Exact Top20 | 5/28 | 5/28 |
| Exact Top50 | 7/28 | 7/28 |
| Exact Top100 | 13/28 | 13/28 |
| Median nearest delta | 13 | 13 |
| P90 nearest delta | 422 | 560 |
| Authoritative same-shot hit | 19/28 | 18/28 |
| Wins | 18 | 5 |
| Ties | 5 | 5 |
| Severe candidate regressions | — | 1 |

5x3 không tăng video coverage, Top5/20/50/100 hay same-shot. Top1 +1 đến từ q28; q11 tăng mạnh nhưng vẫn ở Top20. Aggregate chất lượng không biện minh K3.

## 12. Retained-evidence causal metrics

| Query | Exact within | Retained 1/3 | After rematch 1/3 | X3 input 1/3 | X3 final 1/3 | Same-shot final 1/3 |
|---|---:|---|---|---|---|---|
| q4 | 2 | N/Y | N/Y | 2/2 | 100/95 | 1/1 |
| q11 | 2 | N/Y | N/Y | 26/7 | 25/8 | 25/8 |
| q28 | 3 | N/Y | N/Y | 1/1 | 3/1 | 3/1 |

Tổng cộng có 3 new exact-retained cases và cả 3 đi đến final slot với localization contribution. Nhưng chỉ q11/q28 đạt meaningful rank gain; q4 vẫn bị X3 chôn. Causal ledger đầy đủ ghi exact/same-shot ở WITHIN_VIDEO → RETAIN → REMATCH → X3_INPUT → X3_FINAL cho cả 28 query.

## 13. Downstream cost

| Cost aggregate, 28 queries | 5x1 | 5x3 |
|---|---:|---:|
| Upstream within-video rows scored | 49.774 | 49.774 |
| Target/clue runs | 200 | 200 |
| Retained candidates | 200 | 600 |
| Rematch localization candidates | 200 | 600 |
| Rematch hypotheses | 140 | 165 |
| Localization records / unique | 200 / 195 | 600 / 574 |
| X3 raw input occurrences | 2.995 | 3.374 |
| X3 unique input candidates | 2.914 | 3.184 |
| X3 dedup count | 81 | 190 |
| Final slots | 2.800 | 2.800 |
| Distinct final shots | 2.566 | 2.487 |

Average offline downstream replay là 8.041 ms cho 5x1 và 8.774 ms cho 5x3, tăng khoảng 9,12%, không phải 3x. Endpoint RSS snapshots nằm khoảng 171,9–182,2 MiB; đây không phải peak watermark. Upstream row scoring không đổi vì full ordered lists đã được chấm trước retention. Extra cost nằm ở bundle/rematch/X3 processing của thêm 400 retained records.

Existing X3 shot diversity chỉ đổi thứ tự trong incoming final-100 sets ở replay này, không đổi membership: position changes cộng dồn `2.067→2.572`, membership add/remove đều 0. K3 giảm distinct final shots, phù hợp với việc thêm nhiều same-video/same-clue candidates mà không có retain-level shot diversification.

## 14. Historical regression và validation

```text
FOCUSED_FRAME_DEPTH_AND_SHARED_TESTS=PASS (30 passed; 2.16 s)
FULL_AIC_TEST_RESULT=PASS (2120 passed, 3 skipped, 415 subtests passed; 191.20 s)
RUFF_CHECK=PASS
RUFF_FORMAT_CHECK=PASS (308 files already formatted)
GIT_DIFF_CHECK=PASS
FRONTEND_VALIDATION=NOT_RUN_NOT_TOUCHED
```

Focused gates cover production K1 unchanged, K3 exact ordered prefix, same evidence/targets/order, deterministic replay, official identities, capacity 45, missing depth fail-closed, Silver isolation, q8/q21 exclusion và q30 structurer/fixture hash identity. Full current AIC suite covers legacy OFF, identity contracts, promoted Phase3/4 behavior, current-year/R1 fixtures, q30 structurer and X3 structure.

## 15. Limitations

- Đây là retrospective engineering Silver Reference, không phải official BTC GT hay unseen-query generalization.
- Winner counts nhạy với strict lexicographic rank; `q9,q19` là nearest-only wins và không được coi ngang exact wins.
- Replay timing/RSS là process diagnostics, không phải production latency/RSS benchmark.
- Không thử K5, 10x1, shot-diverse retain hay X3 amendment; trộn chúng sẽ phá causal isolation.
- Current shared code bytes được hash-bind vào V3; new experiment tooling không phải production runtime.

## 16. Recommendation

```text
PHASE5_FRAME_DEPTH_RESULT=KEEP_5X1
MEANINGFUL_FINAL_OUTPUT_IMPROVEMENT=false
EXTRA_EXACT_RETENTION_SURVIVED_DOWNSTREAM=true
GAINS_LIMITED_TO_SUPPORTING_QUERIES=false
SEVERE_CANDIDATE_REGRESSIONS=1
DOWNSTREAM_COST_BOUNDED=true
PRODUCTION_CONFIG_CHANGED=false
PRODUCTION_MAX_FRAMES_PER_CLUE=1
```

K3 có causal value thật ở q11/q28 và làm q4 exact sống đến X3, nhưng system-level tradeoff không đạt gate recommendation: exact breadth gần như không đổi, same-shot/P90 xấu hơn, baseline thắng đa số và có severe q24 regression. Giữ production 5x1.

## 17. Exact next task

```text
NEXT_TASK=X3_AMENDMENT
NEXT_TASK_SUPPORTING_QUERY_IDS=q2,q4,q11,q28
```

Một task kế tiếp duy nhất là amendment study cho X3. Trọng tâm là vì sao q4 có legacy rank 2 + localization rank 4 nhưng final vẫn 95, đồng thời bảo toàn gain q11/q28 và tránh q24 regression. Không implement task đó trong session này.

## 18. Artifacts

- Frozen protocol: `docs/Reports/Round2/data/r2_phase5_frame_depth_calibration_protocol_v1.json`
- Reuse manifest: `runs/r2-phase5-frame-depth-calibration-5x1-vs-5x3/reuse_manifest.json`
- Replay summary: `runs/r2-phase5-frame-depth-calibration-5x1-vs-5x3/replay_summary.json`
- Paired result: `runs/r2-phase5-frame-depth-calibration-5x1-vs-5x3/paired_result.json`
- Full paired table: `runs/r2-phase5-frame-depth-calibration-5x1-vs-5x3/paired_query_table.csv`
- Full causal ledger: `runs/r2-phase5-frame-depth-calibration-5x1-vs-5x3/causal_ledger.jsonl`

AIC R2 PHASE5 FRAME-DEPTH CALIBRATION COMPLETE — EXTRA EVIDENCE SURVIVES RETENTION BUT X3 REMAINS THE NEXT CAUSAL FRONTIER
