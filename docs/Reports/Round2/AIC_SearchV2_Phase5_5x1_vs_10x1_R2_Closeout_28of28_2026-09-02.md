# AIC Search V2 — Phase5 5x1 vs 10x1 R2 Closeout 28/28 (2026-09-02)

## 1. Kết luận điều hành

```text
EVALUATION_MODE=RETROSPECTIVE_SILVER_REFERENCE_PAIRED_BENCHMARK
MAIN_PAIRED_BENCHMARK_VALID=true
PHASE5_RECOMMENDATION=KEEP_5X1
PRODUCTION_CONFIG_CHANGED=false
```

q30 bị từ chối không phải vì query có hơn ba yêu cầu ngữ nghĩa độc lập, cũng không phải do lệch authority hay đánh dấu required/optional sai. Root cause là structurer tách ba câu QA liên tiếp cùng bắt đầu bằng `Sau đó` thành ba required clues riêng, dù chúng tạo thành một chuỗi sự kiện answer-bearing liên tục. Cộng với clue ngữ cảnh và clue câu hỏi cuối, kế hoạch thành 5 required clues và Phase2B fail closed trước retrieval vì locked cap là 3.

Fix hẹp gộp một run QA có ít nhất hai block liên tiếp cùng literal chuyển tiếp `Sau đó` hoặc `Ngay sau` thành một clue liên tục. Raw query, digest, toàn bộ văn bản, union source span và ba marker span vẫn nguyên vẹn. Không đổi global `max_clues`, không có nhánh q30/query-id/text/hash, và query synthetic thực sự vượt cap vẫn bị từ chối.

Sau fix, toàn bộ 28 KIS/QA query tạo được neutral checkpoint và paired benchmark hợp lệ. Kết quả đầy đủ: 5x1 thắng 17, 10x1 thắng 2, hòa 9, unresolved 0. Reference-video hit không đổi 27/28; Top100 không đổi 13/28; same-shot giảm 19→18 và P90 frame delta xấu 422→560 với 10x1. 10x1 dùng gấp đôi calls và 1,959 lần rows. Vì vậy giữ 5x1; không tự động đổi production config; mọi promotion vẫn cần human review.

## 2. Git và authority snapshot

```text
START_BRANCH=phase2-plus
START_HEAD=d8db27d1a58eff4660bb0c0cc937bbae033cfc07
ORIGIN_PHASE2_PLUS=5a9d982e5f4d70db032185af5f3a0dd78d14adb1
LOCAL_REMOTE_RELATION=LOCAL_AHEAD_BY_10
Q30_FIX_ENGINE_HEAD=26133b479413319cdf33631a1dc5e6b340bb5064
CHECKPOINT_ENGINE_HEAD=26133b479413319cdf33631a1dc5e6b340bb5064
PUSHED=false
```

Protected files được fingerprint trước khi làm việc và không được sửa/stage/restore/stash:

```text
runs/d1/manifest.jsonl=886445018C24638E346A945E01F841D4761C601D859D8547223432EB0F8ADDD3
runs/d1/queries.jsonl=445C507AF5C5224432B99E3F58E4ABFA0E35793BDCBB86E69937579998217F4B
```

Worktree ban đầu đã có các thay đổi không thuộc task trong `backend/aic/service.py`, `backend/aic/trake.py`, `scripts/aic_trake.py`, `tests/test_aic_trake.py` cùng nhiều untracked artifacts. Chúng được giữ nguyên và không đưa vào commit của closeout này. Manifest V3 ghi exact hashes của code/corpus/model/resolver/protocol đang dùng, kể cả working-tree byte identity liên quan đến runtime.

## 3. q30 forensic diagnosis

### 3.1 Raw source và QueryPlanEnvelope

```text
Q30_RAW_SOURCE=runs/d2/btc_src/query-p2-30-qa.txt
Q30_RAW_BYTE_COUNT=394
Q30_RAW_CODEPOINT_COUNT=298
Q30_RAW_SHA256=56ecbc4fa75371ab17656d7b5e52e60e985d8cdec0c5205d1a0b3cdd90860887
Q30_QUERY_TYPE=QA
Q30_QUERY_PLAN_ID=query-p2-30-qa
Q30_QUERY_PLAN_SOURCE_SPAN=[0,298)
```

Exact raw query:

> Một cô gái đeo tạp dề màu trắng, bên cạnh là một lọ hoa riềng tía. Sau đó cô gái này đặt lên 1 dĩa trắng 4 con X, được biết X là nguyên liệu cho món ăn trong tập này. Sau đó người này lại cầm lên 2 con X. Sau đó người này đối thoại với một người đối diện để xem hôm nay nấu món gì. Hỏi X là con gì?

Base `QueryPlanEnvelopeV1` giữ một raw clue `[0,298)`, `raw_only=true`, và digest đúng bằng raw bytes. Structurer trước fix tạo:

| Clue | Source span | Role | Required | Nội dung |
|---|---:|---|---:|---|
| sem-001 | `[0,66)` | none | true | ngữ cảnh cô gái/tạp dề/lọ hoa |
| sem-002 | `[67,166)` | event | true | đặt 4 con X lên đĩa |
| sem-003 | `[167,204)` | event | true | cầm lên 2 con X |
| sem-004 | `[205,281)` | event | true | đối thoại về món nấu hôm nay |
| sem-005 | `[282,298)` | none | true | câu hỏi X là con gì |

Do đó:

```text
Q30_STRUCTURED_CLUE_COUNT_BEFORE=5
Q30_REQUIRED_CLUE_COUNT_BEFORE=5
Q30_OPTIONAL_CLUE_COUNT_BEFORE=0
Q30_CURRENT_MAX_CLUES=3
```

### 3.2 Intent, cap và refusal path

Các semantic clues đều được structurer đánh required. Sau fix, capability envelope vẫn yêu cầu plan intents `multi_shot,qa`; sem-001 có `visual,relation`, sem-002 có `visual,temporal`, sem-003 có `visual`. Không có OCR/ASR intent cho q30.

Cap authority là `locked_execution_budget_profile_v1()` trong `backend/aic/search_v2/execution_budget.py`, profile `P2A-PROFILE-SAFE-CANDIDATE-V1`, `max_clues=3`. Refusal xảy ra trong cùng module:

```text
Q30_REFUSAL_SITE=backend/aic/search_v2/execution_budget.py:996-997
Q30_REFUSAL_FUNCTION=_plan_demands_v1
Q30_REFUSAL_REASON=REQUIRED_CLUES_EXCEED_CAP
```

Điều kiện chính xác là `len(required) > profile.max_clues`. Nó chạy ở Phase2A planning và làm Phase2B trả `status=refused` trước mọi retrieval call.

### 3.3 Root-cause classification

```text
Q30_ROOT_CAUSE_CLASS=A. STRUCTURER_OVER_SPLIT
```

Evidence:

- Ba block `[67,166)`, `[167,204)`, `[205,281)` là một run QA liên tục, cùng transition literal `Sau đó`, cùng chủ thể và cùng mục tiêu xác định X trong một tập nấu ăn.
- Hợp đồng semantic clue đã cho phép một clue chứa nhiều temporal-marker constraints với exact source offsets; vì vậy chuỗi này biểu diễn losslessly trong một clue mà không tăng cap.
- q30 không có clue advisory rõ ràng để đổi sang optional; xóa hoặc hạ required sẽ làm thay đổi ý nghĩa.
- Locked profile và fixture cùng thống nhất `max_clues=3`; không có authority mismatch.
- Mixed-transition synthetic query vẫn tạo 5 independent clues và vẫn fail closed, chứng minh fix không biến cap thành soft limit.

## 4. Resolution và source identity

Thay đổi trong `semantic_structurer.py` thêm `_coalesce_repeated_qa_transitions`. Rule chỉ áp dụng cho QA và chỉ gộp run từ hai non-terminal blocks trở lên bắt đầu bằng cùng literal thuộc tập hữu hạn `Sau đó`, `Ngay sau`. Terminal QA block không được gộp. Không có query-id, video-id, raw query, source hash hay answer cố định.

Post-fix semantic plan:

| Clue | Source span | Role | Required | Preserved constraint spans |
|---|---:|---|---:|---|
| sem-001 | `[0,66)` | none | true | — |
| sem-002 | `[67,281)` | event | true | `[67,73)`, `[167,173)`, `[205,211)` |
| sem-003 | `[282,298)` | none | true | — |

Merged span `[67,281)` là exact contiguous union của cả ba block; text tại span bằng byte-decoded clue text. Khoảng trắng duy nhất giữa các clues vẫn nằm trong raw source và base plan. Ba temporal markers giữ exact offsets và individual excerpt digests.

Translation lineage được giữ tại từng target: cả ba clues q30 dùng `PINNED_TRANSLATOR_FALLBACK`, lưu `query_vi`, `query_en`, `clue_excerpt_sha256` và `query_en_sha256`. Merged clue không tái sử dụng full-query English authority và không mất source binding.

```text
Q30_RESOLUTION=GENERAL_QA_REPEATED_TRANSITION_RUN_COALESCING
GLOBAL_MAX_CLUES_CHANGED=false
Q30_RAW_IDENTITY_PRESERVED=true
Q30_SOURCE_SPANS_PRESERVED=true
Q30_NO_QUERY_SPECIFIC_HARDCODE=true
```

## 5. q30 focused tests và bounded execution

Focused regression mới chứng minh:

1. exact q30 fixture tái hiện 5-clue refusal khi tắt coalescing;
2. authorized path sau fix không còn `REQUIRED_CLUES_EXCEED_CAP`;
3. raw bytes/SHA/base source plan không đổi;
4. toàn bộ clue text và semantic coverage còn đủ;
5. merged union span cùng ba marker spans được giữ;
6. q16 special structurer behavior vẫn pass trong existing fixtures;
7. q12 OCR intent behavior vẫn pass;
8. existing R1/current-year query-plan fixtures không đổi;
9. synthetic mixed-transition genuinely-over-cap vẫn fail closed;
10. implementation source không chứa q30 id hay digest.

Focused semantic/capability/budget suite: `260 passed`. Paired Phase5 unit suite: `9 passed`.

Planner và live q30 work:

| Layer | Bounded work |
|---|---:|
| Semantic clues | 3 required, 0 optional |
| Phase2A visual calls | 9 = 3 clues × 3 arms |
| Optional calls | 0 |
| Top-k | 100/arm/clue |
| Phase2B returned/evidence rows | 900/900 |
| Phase2B unique candidates | 839 |
| Phase2B evidence bytes | 726.693 |
| Phase3 video rows | 50 |
| Phase4 hypotheses | 63 |
| 5x1 targets/calls/rows | 5 videos / 15 calls / 4.569 rows |
| 10x1 targets/calls/rows | 10 videos / 30 calls / 8.754 rows |
| Phase5 hard row cap | 9.480 |

Live Phase2B status là `complete`, không stop reason, không timeout, 0 OCR và 0 ASR call. Phase3 có expected `PHASE3_VIDEO_BOUND_TRUNCATED`; đây là finite cap behavior, không phải q30 refusal.

```text
Q30_EXECUTION_BUDGET=3 clues; 9 visual calls; 0 optional; top_k=100; 900 returned; 839 unique; Phase3=50; Phase4=63; Phase5=4569 rows (5x1) / 8754 rows (10x1)
Q30_BUDGET_WITHIN_AUTHORITY=true
```

## 6. Checkpoint compatibility và regeneration

```text
CHECKPOINT_REUSE_SAFE=false
CHECKPOINT_REGENERATION_SCOPE=ALL_28_PHASE5_APPLICABLE_R2_QUERIES
NEUTRAL_CHECKPOINT_COUNT=28
```

Fix nằm trong shared semantic structurer nên về nguyên tắc có thể thay đổi structuring/Phase2A budget của QA query khác. Vì vậy không trộn 27 checkpoint cũ với q30 mới. Toàn bộ 28 checkpoint được regenerate từ đầu dưới cùng code graph/manifest V3 và engine HEAD `26133b4`.

Index mới có 28 expected IDs, 28 completed IDs, `missing_query_ids=[]`, `blockers=[]`, `valid=true`, `main_paired_benchmark_valid=true`. q8 và q21 vẫn là TRAKE controls, không nằm trong neutral set. q30 checkpoint digest là `2e28bb0e04871d36057de3df0dc16eb744cf139000872aea2e52c56b5e0b041c`.

## 7. Frozen deterministic replay

| Policy | max refinement videos | frames/clue | shot diverse |
|---|---:|---:|---:|
| BASELINE_5X1 | 5 | 1 | false |
| CANDIDATE_10X1 | 10 | 1 | false |

`ONLY_POLICY_DIFFERENCE_MAX_VIDEOS=true`. Cùng neutral checkpoint feed cả hai policy. Replay chỉ khôi phục frozen interface objects và gọi deterministic downstream logic; không có retrieval/model calls.

| Replay | Run 1 | Run 2 | Byte-identical |
|---|---:|---:|---:|
| 5x1, 28 queries | 6,385 s | 5,726 s | true |
| 10x1, 28 queries | 6,050 s | 5,229 s | true |

## 8. Full 28-query paired table

`Video 5/10`, `Δ 5/10` và `exact rank 5/10` so baseline/candidate. `—` nghĩa exact reference frame không có trong final 100. Winner dùng exact-frame rank, rồi nearest-frame evidence theo protocol V2.

| Query | Type | Silver video | Silver frame | Video 5/10 | Δ 5/10 | Exact rank 5/10 | Winner | Severity |
|---|---|---|---:|---|---|---|---|---|
| q1 | KIS | L24_V035 | 656 | Y / Y | 0 / 0 | 92 / 92 | TIE | NONE |
| q2 | KIS | L21_V013 | 22605 | Y / Y | 60 / 60 | — / — | BASELINE_WIN | NONE |
| q3 | KIS | L24_V044 | 264 | Y / Y | 38 / 38 | — / — | BASELINE_WIN | NONE |
| q4 | KIS | L30_V072 | 700 | Y / Y | 0 / 0 | 100 / 100 | TIE | NONE |
| q5 | KIS | L21_V022 | 26076 | Y / Y | 0 / 0 | 43 / 44 | BASELINE_WIN | NONE |
| q6 | KIS | L22_V024 | 20760 | Y / Y | 0 / 0 | 95 / 91 | CANDIDATE_WIN | NONE |
| q7 | QA | L21_V009 | 21090 | Y / Y | 0 / 0 | 1 / 1 | TIE | NONE |
| q9 | QA | L26_V161 | 2567 | Y / Y | 145 / 145 | — / — | TIE | NONE |
| q10 | KIS | L26_V120 | 4352 | Y / Y | 128 / 128 | — / — | BASELINE_WIN | NONE |
| q11 | KIS | L26_V392 | 3696 | Y / Y | 0 / 0 | 25 / 26 | BASELINE_WIN | NONE |
| q12 | QA | L26_V192 | 5446 | Y / Y | 94 / 94 | — / — | BASELINE_WIN | NONE |
| q13 | KIS | L26_V422 | 4480 | Y / Y | 13 / 13 | — / — | TIE | NONE |
| q14 | KIS | L23_V010 | 625 | Y / Y | 0 / 0 | 2 / 1 | CANDIDATE_WIN | NONE |
| q15 | KIS | L26_V074 | 722 | N / N | — / — | — / — | TIE | NONE |
| q16 | KIS | L29_V014 | 20250 | Y / Y | 0 / 0 | 59 / 62 | BASELINE_WIN | NONE |
| q17 | KIS | L30_V026 | 4427 | Y / Y | 40 / 40 | — / — | BASELINE_WIN | NONE |
| q18 | KIS | L23_V017 | 2579 | Y / Y | 32 / 32 | — / — | BASELINE_WIN | NONE |
| q19 | QA | L30_V043 | 3697 | Y / Y | 422 / 422 | — / — | BASELINE_WIN | NONE |
| q20 | KIS | L25_V060 | 34350 | Y / Y | 0 / 0 | 97 / 97 | TIE | NONE |
| q22 | KIS | L26_V470 | 3215 | Y / Y | 237 / 237 | — / — | BASELINE_WIN | NONE |
| q23 | QA | L25_V012 | 18742 | Y / Y | 0 / 0 | 20 / 26 | BASELINE_WIN | NONE |
| q24 | KIS | L23_V013 | 7950 | Y / Y | 352 / 1471 | — / — | BASELINE_WIN | NONE |
| q25 | KIS | L25_V045 | 16500 | Y / Y | 0 / 0 | 2 / 2 | TIE | NONE |
| q26 | KIS | L25_V062 | 13950 | Y / Y | 0 / 0 | 96 / 96 | TIE | NONE |
| q27 | QA | L24_V026 | 372 | Y / Y | 744 / 744 | — / — | BASELINE_WIN | NONE |
| q28 | QA | L26_V450 | 6018 | Y / Y | 0 / 0 | 3 / 4 | BASELINE_WIN | NONE |
| q29 | QA | L26_V439 | 1408 | Y / Y | 25 / 25 | — / — | BASELINE_WIN | NONE |
| q30 | QA | L26_V254 | 550 | Y / Y | 560 / 560 | — / — | BASELINE_WIN | NONE |

q30 cụ thể: reference video `L26_V254` có ở cả hai output qua `legacy_fused`; observed frame là 1110 thay vì Silver frame 550. Reference-video row xếp rank 42 ở 5x1 và 56 ở 10x1; exact frame không có trong top100 và cả hai không same-shot. Vì rank của cùng evidence tốt hơn ở baseline, q30 là `BASELINE_WIN`.

## 9. Aggregate metrics 28/28

Silver semantics không đổi:

```text
SILVER_REFERENCE=true
ENGINEERING_REFERENCE=true
OFFICIAL_GT=false
SILVER_REFERENCE_SOURCE=ORIGINAL_14_8_SUBMISSION
```

| Metric | 5x1 | 10x1 |
|---|---:|---:|
| Reference video hit | 27/28 | 27/28 |
| Top1 exact frame | 1/28 | 2/28 |
| Top5 exact frame | 4/28 | 4/28 |
| Top20 exact frame | 5/28 | 4/28 |
| Top50 exact frame | 7/28 | 7/28 |
| Top100 exact frame | 13/28 | 13/28 |
| Median nearest frame delta | 13 | 13 |
| P90 nearest frame delta | 422 | 560 |
| Same-shot hit | 19/28 | 18/28 |
| Candidate wins | — | 2 |
| Baseline wins | 17 | — |
| Ties | 9 | 9 |
| Unresolved | 0 | 0 |
| Severe candidate regressions | — | 0 |

## 10. Năm target video bổ sung có cứu coverage không?

Trong 28 query, Silver reference video nằm trong target 1–5 ở 14 query, target 6–10 ở 5 query (`q3,q6,q14,q23,q26`), và ngoài cả top10 targets ở 9 query. Tuy nhiên cả 5 query có reference tại target 6–10 đã có reference video trong output 5x1 qua legacy path. `OUTPUT_COVERAGE_CHANGED=[]`: không query nào chuyển từ video miss ở 5x1 sang video hit ở 10x1.

Hai candidate wins là q6 (exact rank 95→91) và q14 (2→1). Đây là rank movement sau khi correct video/frame đã hiện diện trong baseline, không phải rescue của previously missed correct video. Ngược lại q3 và q23 là baseline wins dù reference video thuộc extra targets; q26 hòa.

Kết luận: 10x1 không tăng reference-video coverage. Phần lớn failure nằm sau video retrieval: 27/28 đã có đúng video nhưng chỉ 13/28 có exact frame trong top100, 5/28 hoặc 4/28 vào top20, và same-shot chỉ 19/28 hoặc 18/28. Evidence vì vậy chỉ sang boundary/frame selection/final ranking, không sang global target-video breadth.

## 11. Cost và resource evidence

| Cost | 5x1 | 10x1 |
|---|---:|---:|
| Target-video budget across 28 queries | 140 | 280 |
| Within-video calls | 200 | 400 |
| Rows scored | 49.774 | 97.528 |
| Queries carrying truncation | 28 | 28 |
| Estimated live total | 2.152.470 ms | 2.162.211 ms |

10x1 dùng đúng 2 lần calls và 1,959 lần rows. Neutral 10-video generation thực tế mất 2.162.210,506 ms (~36,04 phút): legacy 51.209,036 ms, Phase2B 237.733,610 ms, Phase3/4/target 1.853.375,683 ms và within-video superset 19.891,960 ms. Estimate 5x1 giữ shared measured stages và scale within-video time theo observed row ratio; chênh lệch estimated total khoảng 9,74 giây trên batch. Đây là cost estimate trên cùng retrospective run, không phải independent production latency benchmark.

RSS snapshot lớn nhất sau query là 6.448,293 MiB; đây không phải instrumented peak watermark. Offline replay 5–6 giây/policy không phải live retrieval cost.

## 12. Validation

```text
FOCUSED_Q30_AND_SHARED_CONTRACT_TESTS=PASS (260 passed)
PAIRED_PHASE5_TESTS=PASS (9 passed)
FULL_AIC_TEST_RESULT=PASS (2097 passed, 3 skipped; 225.43 s)
RUFF_CHECK=PASS
RUFF_FORMAT_CHECK=PASS (301 files already formatted)
GIT_DIFF_CHECK=PASS
FRONTEND_VALIDATION=NOT_RUN_NOT_TOUCHED
```

Full suite được gọi với `PYTHONUTF8=1` và 96 resolved `test_aic*.py` files. Lần gọi `python` đầu tiên dừng trước collection vì interpreter ngoài repo không có pytest; authoritative run dùng `.venv` và pass. Frontend không bị chạm nên không chạy hoặc claim frontend validation.

## 13. Interpretation và recommendation

1. q30 không đảo chiều kết luận. Nó biến benchmark từ incomplete/inconclusive 27/28 thành main-valid 28/28 và tự nó là một baseline win, nâng tổng baseline wins 16→17.
2. 10x1 không tăng reference-video coverage: 27/28 ở cả hai policy.
3. Năm target video thêm không rescue bất kỳ previously missed reference video nào; cả năm extra-target reference cases đã hiện diện trong baseline qua legacy.
4. Failure chủ yếu xảy ra sau khi correct video đã có: exact-frame depth, within-video boundary và final X3 ordering là bottleneck quan sát được.
5. Evidence ủng hộ đưa Boundary/X3 diagnostics thành priority kế tiếp, nhưng session này dừng ở closeout và không thay đổi X3 để giữ causal separation.

```text
PHASE5_RECOMMENDATION=KEEP_5X1
PRODUCTION_CONFIG_CHANGED=false
HUMAN_REVIEW_REQUIRED=true
NEXT_PRIORITY=BOUNDARY_X3_DIAGNOSTICS_ONLY_AS_A_SEPARATE_AUTHORIZED_TASK
```

## 14. Limitations

- Silver Reference 14.8/15 là engineering reference, không phải official GT.
- R2 là retrospective set đã được xem; kết quả không chứng minh generalization sang BTC query chưa thấy.
- q30 fix được chứng minh bằng contract/fixture và full regeneration, nhưng mọi thay đổi production/default vẫn cần independent human approval.
- Same-shot dùng authoritative current shot map; không suy diễn shot từ frame delta.
- Không biết official BTC scoring formula; report không invent score/15.
- Timing/RSS là measured diagnostic evidence, không phải SLA hay peak profiler.

## 15. Artifacts

- Protocol V2: `docs/Reports/Round2/data/r2_retrospective_paired_phase5_protocol_v2.json`
- Manifest V3: `docs/Reports/Round2/data/r2_retrospective_paired_phase5_closeout_manifest_v3.json`
- Checkpoint index V3: `docs/Reports/Round2/data/r2_retrospective_paired_phase5_closeout_checkpoint_index_v3.json`
- Replay summary V3: `docs/Reports/Round2/data/r2_retrospective_paired_phase5_closeout_replay_summary_v3.json`
- Paired result V3: `docs/Reports/Round2/data/r2_retrospective_paired_phase5_closeout_result_v3.json`
- Paired CSV V3: `docs/Reports/Round2/data/r2_retrospective_paired_phase5_closeout_query_table_v3.csv`
- Full neutral checkpoints/replays: `runs/r2-retrospective-phase5-paired-closeout-28of28/`

Result digest: `5057380c50aa4794ce50570edcc9d2ee484c096449418fbfffad10e6d76743b1`.

AIC R2 PHASE5 CLOSEOUT COMPLETE — 5X1 RETAINED, GLOBAL 10X1 NOT SUPPORTED, NEXT FRONTIER IS BOUNDARY/X3
