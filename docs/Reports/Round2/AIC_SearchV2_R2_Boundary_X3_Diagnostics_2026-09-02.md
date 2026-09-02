# AIC Search V2 — R2 Boundary / X3 Causal Diagnostics (2026-09-02)

## 1. Kết luận điều hành

```text
EVALUATION_MODE=RETROSPECTIVE_SILVER_REFERENCE_BOUNDARY_DIAGNOSTIC
BOUNDARY_X3_DIAGNOSTIC_COMPLETE=true
BOUNDARY_DIAGNOSTIC_QUERY_COUNT=28
TRAKE_EXCLUDED_QUERY_IDS=q8,q21
CURRENT_PHASE5_POLICY=5x1
GLOBAL_10X1_REOPENED=false
PRODUCTION_RANKING_CHANGED=false
NEXT_TASK=PHASE5_FRAME_DEPTH_CALIBRATION
```

Đây là kết quả hỗn hợp, không phải một lỗi X3 đơn nhất. Trên nhánh Search V2, Silver reference video bị miss ngay ở raw arms với `q15`, rơi ở Phase3 với `q22,q29`, và nằm ngoài top-5 Phase5 target với 11 query. Trong 14 query mà reference video thực sự vào top-5 target, retain-1 làm mất exact hoặc authoritative same-shot evidence ở 13 query; 10/14 có exact frame yếu hơn rank 5 hoặc không xuất hiện trong top 5 within-video.

X3 là causal loss thực sự nhưng không phải nguyên nhân lớn nhất: 2 strong (`q4,q26`), 3 partial (`q1,q6,q20`), 13 neutral, 1 improves (`q24`), 9 not reached. Hai ca strong rất nặng: q4 exact `2→100`; q26 exact `8→96`. Tuy nhiên counterfactual retain depth có phạm vi trực tiếp rộng hơn: exact preservation tăng `1→4/14` ở depth 3, same-shot tăng `3→5/14`; depth 5 giữ same-shot `6/14`. Vì vậy task implementation kế tiếp được chọn là `PHASE5_FRAME_DEPTH_CALIBRATION`, với thí nghiệm kiểm soát tương lai `5x1 vs 5x3`; session này không chạy 5x3 và không đổi config.

Kết quả cuối cùng là verdict hỗn hợp: legacy fusion là first-major boundary phổ biến nhất (9 query), kế đến retain-1 (8), Phase5 target selection (6), Phase3 (2), raw miss (1), X3 merge (1), và no-major-loss (1). Chọn frame-depth calibration không có nghĩa phủ nhận legacy/X3 debt; nó là task hẹp tiếp theo có counterfactual trực tiếp, bounded và hỗ trợ nhiều query hơn X3 strong-only.

## 2. Scope, Git snapshot và frozen authority

```text
START_BRANCH=phase2-plus
START_HEAD=0c7871280c59c976bf412fe9bbbef763aa08d757
ORIGIN_PHASE2_PLUS=5a9d982e5f4d70db032185af5f3a0dd78d14adb1
LOCAL_REMOTE_RELATION=LOCAL_AHEAD_BY_14_REMOTE_BEHIND_BY_0
CHECKPOINT_ENGINE_HEAD=26133b479413319cdf33631a1dc5e6b340bb5064
R2_TOTAL_QUERY_COUNT=30
PHASE5_APPLICABLE_QUERY_COUNT=28
SILVER_REFERENCE=true
ENGINEERING_REFERENCE=true
OFFICIAL_GT=false
SILVER_REFERENCE_SOURCE=ORIGINAL_14_8_SUBMISSION
```

Worktree ban đầu có sẵn tracked edits ngoài task trong `backend/aic/service.py`, `backend/aic/trake.py`, `scripts/aic_trake.py`, `tests/test_aic_trake.py` và hai protected files. Diagnostic giữ nguyên các bytes đó và không stage chúng.

```text
runs/d1/manifest.jsonl=886445018C24638E346A945E01F841D4761C601D859D8547223432EB0F8ADDD3
runs/d1/queries.jsonl=445C507AF5C5224432B99E3F58E4ABFA0E35793BDCBB86E69937579998217F4B
```

Authority chính:

- Phase5 closeout 28/28 và policy `KEEP_5X1`;
- V3 manifest/checkpoint index và 28 neutral checkpoints;
- original 14.8/15 Silver fixture SHA-256 `b8bfd97e9e90bd370fb71a1c8b207e131ccecbe1b017ae7f70b7366db12216cd`;
- authoritative mapped corpus/shot rows; không suy diễn FPS/PTS;
- code/checkpoint identity tại `26133b4`; current HEAD chỉ thêm tooling/report diagnostic.

## 3. Checkpoint provenance và runtime bổ sung

```text
CHECKPOINT_REUSE_STATUS=B0_MINIMAL_RAW_ARM_REPLAY;B1_B11_FULL_V3_REUSE;B12_CONTRACT_ALIAS
MISSING_BOUNDARY_DATA=B12_INDEPENDENT_OPERATOR_RUN_ARTIFACT
ADDITIONAL_RUNTIME_REQUIRED=B0_ONLY_RAW_ARM_REPLAY_84_ARM_CALLS;B1_B11_DETERMINISTIC_NO_RETRIEVAL_OR_MODEL_CALLS
```

V3 checkpoint đã giữ B1 legacy fused top100, B2 full Phase2B bundle, B3 aggregation, B4 temporal, B5 ordered top-10 target superset, B6 full ordered official within-video candidates, và đủ state để replay B7–B11 deterministically. Nó không giữ full B0 raw-arm outputs cho identities không sống qua legacy fused top100. Vì vậy replay tối thiểu chạy đúng 28 KIS/QA × 3 raw arms với Search V2 OFF; không chạy Phase5/X3/model retrieval bổ sung ngoài B0. B1–B11 dùng checkpoint, không gọi retrieval/model.

B12 không có operator run artifact riêng. Current operator contract tiêu thụ valid dense X3 slots unchanged; ledger ghi B12 là identity alias có chứng minh contract, không nhân đôi causal analysis và không giả định một UI run chưa persist.

Artifacts chính:

- `runs/r2-boundary-x3-raw-arms/index.json` và 28 capture files;
- `runs/r2-boundary-x3-diagnostics-official-v4/boundary_ledger.jsonl`;
- `runs/r2-boundary-x3-diagnostics-official-v4/query_traces.json`;
- `runs/r2-boundary-x3-diagnostics-official-v4/query_summary.csv`;
- `runs/r2-boundary-x3-diagnostics-official-v4/summary.json`;
- summary digest `5bad1fc57856ae9d08b62e9d9eb7611ba181479ebb6565665411905187dd3de5`.

Mỗi boundary record có query/type, video/exact/nearest/same-shot state, counts, selected/retained, drop/truncation reason, channel/clue, score components khi có, legacy/localization contribution, tie-break fields và artifact digest. Mỗi query trace bind checkpoint digest, engine HEAD, source query digest và Silver record digest.

## 4. Metric definitions frozen before scoring

Major regression là một trong:

- exact rank giảm ít nhất 10;
- Top5 → ngoài Top20;
- Top20 → ngoài Top50;
- Top50 → ngoài Top100;
- present → absent;
- authoritative same-shot present → absent.

`X3_STRONG_CAUSAL` yêu cầu useful exact/same-shot evidence trước X3 ở rank ≤20 rồi material regression. `X3_PARTIAL_CAUSAL` cho upstream weakness nhưng X3 làm xấu thêm. `X3_NEUTRAL` không material change, `X3_IMPROVES` material improvement, `X3_NOT_REACHED` không có useful evidence ở hai đầu.

Frame depth K=1/3/5/10 chỉ hỏi liệu exact/same-shot evidence có sống qua within-video cut. Nó không dự đoán downstream score và không phải 5x3 production run.

`B0 exact` là best exact rank trong ba raw-arm top100 outputs; `B2 exact` là canonical Phase2B candidate-union rank. `B3/B4/B5` là video/hypothesis/target rank, không giả thành frame rank. Phase4 unordered hypotheses không materialize frame steps; ledger ghi rõ trạng thái đó thay vì copy frame rank từ Phase2B.

## 5. TABLE 1 — Query × first-loss stage

| Q | Video loss | Exact loss | Same-shot loss | First major | X3 |
|---|---|---|---|---|---|
| q1 | NO_MAJOR_LOSS | PHASE5_RETAIN_1 | PHASE5_RETAIN_1 | LEGACY_FUSION | X3_PARTIAL_CAUSAL |
| q2 | NO_MAJOR_LOSS | RAW_ARM_MISS | PHASE5_RETAIN_1 | PHASE5_RETAIN_1 | X3_NEUTRAL |
| q3 | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | X3_NOT_REACHED |
| q4 | NO_MAJOR_LOSS | PHASE2B | NO_MAJOR_LOSS | PHASE5_RETAIN_1 | X3_STRONG_CAUSAL |
| q5 | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | LEGACY_FUSION | X3_NEUTRAL |
| q6 | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | LEGACY_FUSION | X3_PARTIAL_CAUSAL |
| q7 | NO_MAJOR_LOSS | NO_MAJOR_LOSS | NO_MAJOR_LOSS | NO_MAJOR_LOSS | X3_NEUTRAL |
| q9 | NO_MAJOR_LOSS | RAW_ARM_MISS | NO_MAJOR_LOSS | PHASE5_RETAIN_1 | X3_NEUTRAL |
| q10 | PHASE5_TARGET_SELECTION | RAW_ARM_MISS | RAW_ARM_MISS | PHASE5_TARGET_SELECTION | X3_NOT_REACHED |
| q11 | NO_MAJOR_LOSS | PHASE5_RETAIN_1 | PHASE5_RETAIN_1 | LEGACY_FUSION | X3_NEUTRAL |
| q12 | NO_MAJOR_LOSS | RAW_ARM_MISS | PHASE5_RETAIN_1 | PHASE5_RETAIN_1 | X3_NOT_REACHED |
| q13 | NO_MAJOR_LOSS | PHASE2B | PHASE5_RETAIN_1 | LEGACY_FUSION | X3_NOT_REACHED |
| q14 | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | X3_NEUTRAL |
| q15 | RAW_ARM_MISS | RAW_ARM_MISS | RAW_ARM_MISS | RAW_ARM_MISS | X3_NOT_REACHED |
| q16 | NO_MAJOR_LOSS | PHASE5_RETAIN_1 | PHASE5_RETAIN_1 | LEGACY_FUSION | X3_NEUTRAL |
| q17 | NO_MAJOR_LOSS | RAW_ARM_MISS | PHASE5_RETAIN_1 | PHASE5_RETAIN_1 | X3_NEUTRAL |
| q18 | PHASE5_TARGET_SELECTION | RAW_ARM_MISS | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | X3_NEUTRAL |
| q19 | NO_MAJOR_LOSS | PHASE5_RETAIN_1 | PHASE5_RETAIN_1 | PHASE5_RETAIN_1 | X3_NOT_REACHED |
| q20 | NO_MAJOR_LOSS | PHASE2B | PHASE5_RETAIN_1 | LEGACY_FUSION | X3_PARTIAL_CAUSAL |
| q22 | PHASE3_VIDEO_AGGREGATION | RAW_ARM_MISS | RAW_ARM_MISS | PHASE3_VIDEO_AGGREGATION | X3_NOT_REACHED |
| q23 | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | LEGACY_FUSION | X3_NEUTRAL |
| q24 | PHASE5_TARGET_SELECTION | RAW_ARM_MISS | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | X3_IMPROVES |
| q25 | NO_MAJOR_LOSS | PHASE5_RETAIN_1 | PHASE5_RETAIN_1 | PHASE5_RETAIN_1 | X3_NEUTRAL |
| q26 | PHASE5_TARGET_SELECTION | PHASE2B | PHASE5_TARGET_SELECTION | X3_MERGE | X3_STRONG_CAUSAL |
| q27 | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | PHASE5_TARGET_SELECTION | LEGACY_FUSION | X3_NOT_REACHED |
| q28 | NO_MAJOR_LOSS | PHASE5_RETAIN_1 | PHASE5_RETAIN_1 | PHASE5_RETAIN_1 | X3_NEUTRAL |
| q29 | PHASE3_VIDEO_AGGREGATION | RAW_ARM_MISS | PHASE5_TARGET_SELECTION | PHASE3_VIDEO_AGGREGATION | X3_NEUTRAL |
| q30 | PHASE5_TARGET_SELECTION | RAW_ARM_MISS | RAW_ARM_MISS | PHASE5_TARGET_SELECTION | X3_NOT_REACHED |

`Exact loss` là first exact-identity loss trên stage-specific Search V2 branch; evidence có thể tái xuất hiện qua within-video hoặc còn sống ở parallel legacy branch. Vì vậy nó không đồng nghĩa final X3 miss.

## 6. TABLE 2 — Ranks across major boundaries

`—` là absent/not materialized/not reached; không phải rank 101.

| Q | B0 exact | B1 exact | B2 exact | B3 video | B4 video | B5 target | B6 exact | B7 exact | B10 exact | B11 exact |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| q1 | 10 | 21 | 17 | 1 | 1 | 1 | 7 | — | 21 | 92 |
| q2 | — | — | — | 3 | 5 | 3 | 10 | — | — | — |
| q3 | — | — | 109 | 7 | 7 | — | — | — | — | — |
| q4 | 1 | 2 | — | 1 | 1 | 1 | 2 | — | 2 | 100 |
| q5 | 15 | 46 | 109 | 32 | 32 | — | — | — | 46 | 43 |
| q6 | 25 | 49 | 37 | 8 | 8 | — | — | — | 49 | 95 |
| q7 | 1 | 1 | 101 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| q9 | — | — | — | 1 | 2 | 2 | 7 | — | — | — |
| q10 | — | — | — | 13 | 13 | — | — | — | — | — |
| q11 | 9 | 26 | 113 | 3 | 3 | 3 | 2 | — | 26 | 25 |
| q12 | — | — | — | 1 | 1 | 1 | 111 | — | — | — |
| q13 | 51 | — | — | 1 | 1 | 1 | 16 | — | — | — |
| q14 | 1 | 1 | 102 | 6 | 6 | — | — | — | 1 | 2 |
| q15 | — | — | — | — | — | — | — | — | — | — |
| q16 | 41 | 63 | 194 | 1 | 1 | 1 | 45 | — | 63 | 59 |
| q17 | — | — | — | 3 | 3 | 3 | 26 | — | — | — |
| q18 | — | — | — | 23 | 23 | — | — | — | — | — |
| q19 | — | — | 212 | 2 | 5 | 4 | 11 | — | — | — |
| q20 | 26 | 83 | — | 1 | 1 | 1 | 11 | — | 83 | 97 |
| q22 | — | — | — | — | — | — | — | — | — | — |
| q23 | 6 | 17 | 395 | 5 | 6 | — | — | — | 17 | 20 |
| q24 | — | — | — | 14 | 14 | — | — | — | — | — |
| q25 | 1 | 1 | 193 | 1 | 1 | 1 | 80 | — | 1 | 2 |
| q26 | 3 | 8 | — | 10 | 10 | — | — | — | 8 | 96 |
| q27 | 58 | — | 245 | 28 | 28 | — | — | — | — | — |
| q28 | 1 | 1 | 39 | 1 | 1 | 1 | 3 | — | 1 | 3 |
| q29 | — | — | — | — | — | — | — | — | — | — |
| q30 | — | — | — | 13 | 22 | — | — | — | — | — |

## 7. q1 / q4 / q16 forensic ladders

### q1 — `L24_V035 / frame_idx 656 / official_n 7 / shot 1`

```text
RAW best exact             10
LEGACY fused exact         21
PHASE2B exact              17
PHASE3 video                1
PHASE4 video                1 (unordered hypothesis; no frame step)
PHASE5 target               1
WITHIN_VIDEO exact          7
RETAIN_1 exact              absent; retained frame 1074, delta 418
REMATCH exact               absent
X3_INPUT exact             21 via legacy; same-shot rank 17
X3_FINAL exact             92; same-shot rank 17
FIRST_MAJOR_LOSS_STAGE=LEGACY_FUSION
X3_CAUSAL_CLASS=X3_PARTIAL_CAUSAL
```

q1 cho thấy hai causal losses độc lập: retain-1 loại exact rank 7 khỏi localization branch; legacy giữ exact rank 21 cho X3 nhưng X3 đẩy nó xuống 92. Same-shot rank 17 không đổi qua X3, nên X3 được xếp partial chứ không strong.

### q4 — `L30_V072 / frame_idx 700 / official_n 10 / shot 7`

```text
RAW best exact              1
LEGACY fused exact          2
PHASE2B exact              absent; nearest 676 delta 24, same-shot rank 1
PHASE3 video                1
PHASE4 video                1 (unordered hypothesis; no frame step)
PHASE5 target               1
WITHIN_VIDEO exact          2; same-shot rank 1
RETAIN_1 exact             absent; retained 676, same-shot rank 1
REMATCH exact              absent
X3_INPUT exact              2 via legacy; same-shot rank 1
X3_FINAL exact            100; same-shot rank 1
FIRST_MAJOR_LOSS_STAGE=PHASE5_RETAIN_1
X3_CAUSAL_CLASS=X3_STRONG_CAUSAL
```

Exact identity mất ở retain-1 trên localization branch nhưng vẫn vào X3 qua legacy rank 2. X3 chôn exact xuống 100; đây là strong causal exact-rank loss. Same-shot vẫn rank 1 nên operator còn evidence đúng shot, nhưng điều đó không xoá exact-rank regression.

### q16 — `L29_V014 / frame_idx 20250 / official_n 346 / shot 165`

```text
RAW best exact             41
LEGACY fused exact         63
PHASE2B exact             194
PHASE3 video                1
PHASE4 video                1 (unordered hypothesis; no frame step)
PHASE5 target               1
WITHIN_VIDEO exact         45
RETAIN_1 exact             absent; retained 23625, delta 3375
REMATCH exact              absent
X3_INPUT exact             63 via legacy
X3_FINAL exact             59
FIRST_MAJOR_LOSS_STAGE=LEGACY_FUSION
X3_CAUSAL_CLASS=X3_NEUTRAL
```

q16 yếu trước X3: raw 41, legacy 63, Phase2B 194, within-video 45 và retain-1 loại exact. X3 cải thiện nhẹ `63→59`, không phải nguyên nhân chôn frame q16.

## 8. q15 video-miss trace

```text
q15 reference=L26_V074 / frame_idx 722 / official_n 16 / shot 12
RAW arms top100           video absent
LEGACY fused top100       video absent
PHASE2B canonical union   video absent
PHASE3 top50              video absent
PHASE4                    video absent
PHASE5 target             not reached
X3 input/final            video absent
Q15_FIRST_VIDEO_LOSS_STAGE=RAW_ARM_MISS
```

q15 không thuộc buried-frame/X3 class. Reference video không xuất hiện trong bất kỳ raw-arm top100 output nào và cũng không được Phase2B tìm lại. Session này không implement rescue.

## 9. q30 post-fix trace

q30 chạy dưới current coalesced three-clue plan; raw/source SHA và structurer fix được giữ nguyên. Không có pre-fix comparison dùng để chấm.

```text
q30 reference=L26_V254 / frame_idx 550 / official_n 17 / shot 12
RAW exact                  absent; reference video best rank 14; nearest 703 delta 153 rank 56
LEGACY exact               absent; video rank 29; nearest 1110 delta 560 rank 29
PHASE2B exact              absent; video rank 104; nearest 482 delta 68 rank 366
PHASE3 video               13
PHASE4 video               22
PHASE5 target              outside top5, not reached
X3 input exact             absent; legacy nearest 1110
X3 final exact             absent; reference video rank 42, nearest 1110 delta 560
Q30_FIRST_MAJOR_LOSS_STAGE=PHASE5_TARGET_SELECTION
Q30_X3_CAUSAL_CLASS=X3_NOT_REACHED
```

Structurer fix giải quyết refusal và đưa q30 vào benchmark, nhưng ranking vẫn yếu trước X3. X3 không thể được gọi là causal exact-frame loss vì exact/same-shot evidence không được supply vào X3.

## 10. TABLE 3 — X3 input vs final rank delta

| Q | Exact before→after | Same-shot before→after | Class |
|---|---|---|---|
| q1 | 21→92 | 17→17 | X3_PARTIAL_CAUSAL |
| q2 | —→— | 24→28 | X3_NEUTRAL |
| q3 | —→— | —→— | X3_NOT_REACHED |
| q4 | 2→100 | 1→1 | X3_STRONG_CAUSAL |
| q5 | 46→43 | 46→43 | X3_NEUTRAL |
| q6 | 49→95 | 7→12 | X3_PARTIAL_CAUSAL |
| q7 | 1→1 | 1→1 | X3_NEUTRAL |
| q9 | —→— | 1→1 | X3_NEUTRAL |
| q10 | —→— | —→— | X3_NOT_REACHED |
| q11 | 26→25 | 26→25 | X3_NEUTRAL |
| q12 | —→— | —→— | X3_NOT_REACHED |
| q13 | —→— | —→— | X3_NOT_REACHED |
| q14 | 1→2 | 1→2 | X3_NEUTRAL |
| q15 | —→— | —→— | X3_NOT_REACHED |
| q16 | 63→59 | 63→59 | X3_NEUTRAL |
| q17 | —→— | 57→56 | X3_NEUTRAL |
| q18 | —→— | 11→15 | X3_NEUTRAL |
| q19 | —→— | —→— | X3_NOT_REACHED |
| q20 | 83→97 | 32→27 | X3_PARTIAL_CAUSAL |
| q22 | —→— | —→— | X3_NOT_REACHED |
| q23 | 17→20 | 17→20 | X3_NEUTRAL |
| q24 | —→— | 96→83 | X3_IMPROVES |
| q25 | 1→2 | 1→2 | X3_NEUTRAL |
| q26 | 8→96 | 2→4 | X3_STRONG_CAUSAL |
| q27 | —→— | —→— | X3_NOT_REACHED |
| q28 | 1→3 | 1→3 | X3_NEUTRAL |
| q29 | —→— | 29→35 | X3_NEUTRAL |
| q30 | —→— | —→— | X3_NOT_REACHED |

X3 hiện dùng RRF `k=3`, exact duplicate removal trước merge, authoritative shot diversity sau merge, và fallback không được dùng trong các replay này. B10 rank là best source rank trước RRF, không phải một proposed alternative ordering. Current X2 là byte-equivalent neutral identity ở mọi query.

## 11. TABLE 4 — Within-video K=1/3/5/10 counterfactual

Chỉ 14 query có reference video trong current top-5 target nên mới eligible. 14 query còn lại (`q3,q5,q6,q10,q14,q15,q18,q22,q23,q24,q26,q27,q29,q30`) được ghi not reached, không chấm false.

| Q | Target rank | Exact within | Exact K1/3/5/10 | Same-shot K1/3/5/10 |
|---|---:|---:|---|---|
| q1 | 1 | 7 | N/N/N/Y | N/N/N/Y |
| q2 | 3 | 10 | N/N/N/Y | N/N/Y/Y |
| q4 | 1 | 2 | N/Y/Y/Y | Y/Y/Y/Y |
| q7 | 1 | 1 | Y/Y/Y/Y | Y/Y/Y/Y |
| q9 | 2 | 7 | N/N/N/Y | Y/Y/Y/Y |
| q11 | 3 | 2 | N/Y/Y/Y | N/Y/Y/Y |
| q12 | 1 | 111 | N/N/N/N | N/N/N/N |
| q13 | 1 | 16 | N/N/N/N | N/N/N/N |
| q16 | 1 | 45 | N/N/N/N | N/N/N/N |
| q17 | 3 | 26 | N/N/N/N | N/N/N/N |
| q19 | 4 | 11 | N/N/N/N | N/N/N/N |
| q20 | 1 | 11 | N/N/N/N | N/N/N/Y |
| q25 | 1 | 80 | N/N/N/N | N/N/N/N |
| q28 | 1 | 3 | N/Y/Y/Y | N/Y/Y/Y |

Aggregate:

```text
WITHIN_VIDEO_EXACT_AT_DEPTH_1=1/14
WITHIN_VIDEO_EXACT_AT_DEPTH_3=4/14
WITHIN_VIDEO_EXACT_AT_DEPTH_5=4/14
WITHIN_VIDEO_EXACT_AT_DEPTH_10=7/14
WITHIN_VIDEO_SAME_SHOT_AT_DEPTH_1=3/14
WITHIN_VIDEO_SAME_SHOT_AT_DEPTH_3=5/14
WITHIN_VIDEO_SAME_SHOT_AT_DEPTH_5=6/14
WITHIN_VIDEO_SAME_SHOT_AT_DEPTH_10=8/14
```

Depth 3 cứu thêm exact cho `q4,q11,q28` và same-shot cho `q11,q28`. Depth 5 không cứu thêm exact so với depth 3 nhưng thêm same-shot `q2`. Trên toàn bộ 200 current 5x1 target/clue runs, counterfactual retention count là 200 ở K1, 600 ở K3 và 1.000 ở K5: extra `+400` và `+800` candidates. Đây chỉ là retention count; row scoring vẫn là full ordered list hiện có và downstream quality/cost chưa được chạy.

## 12. TABLE 5 — Root-cause aggregate counts

| Metric | Count | Supporting query IDs / note |
|---|---:|---|
| RAW_VIDEO_MISS_COUNT | 1 | q15 |
| PHASE2B_VIDEO_LOSS_COUNT | 0 | — |
| PHASE3_VIDEO_LOSS_COUNT | 2 | q22,q29 |
| PHASE4_VIDEO_LOSS_COUNT | 0 | — |
| PHASE5_TARGET_VIDEO_LOSS_COUNT | 11 | q3,q5,q6,q10,q14,q18,q23,q24,q26,q27,q30 |
| WITHIN_VIDEO_EXACT_FRAME_WEAK_COUNT | 10 | q1,q2,q9,q12,q13,q16,q17,q19,q20,q25 |
| PHASE5_RETAIN1_LOSS_COUNT | 13 | exact hoặc same-shot loss ở reached queries |
| PHASE5_REMATCH_LOSS_COUNT | 0 | rematch không tạo thêm first loss |
| X3_STRONG_CAUSAL_COUNT | 2 | q4,q26 |
| X3_PARTIAL_CAUSAL_COUNT | 3 | q1,q6,q20 |
| X3_NEUTRAL_COUNT | 13 | — |
| X3_IMPROVES_COUNT | 1 | q24 |
| X3_NOT_REACHED_COUNT | 9 | — |
| NO_MAJOR_LOSS_COUNT | 1 | q7 |
| UNKNOWN_COUNT | 0 | — |

First-major distribution dùng cho decision: legacy fusion 9, retain-1 8, Phase5 target selection 6, Phase3 video aggregation 2, raw arm miss 1, X3 merge 1, no-major-loss 1.

## 13. TABLE 6 — Recommended next task

| Candidate | Evidence | Decision |
|---|---|---|
| X3_AMENDMENT | 2 strong (`q4,q26`), 3 partial (`q1,q6,q20`); severe exact deltas 2→100 và 8→96 | Không chọn đầu tiên; giữ thành secondary causal frontier |
| PHASE5_FRAME_DEPTH_CALIBRATION | 13 retain-1 losses; K3 cứu thêm exact `q4,q11,q28`, same-shot `q11,q28`; K5 thêm same-shot `q2` | **Chọn làm ONE next task** |
| EARLIER_STAGE_DIAGNOSIS | q15 raw miss; q22/q29 Phase3 loss; 11 outside top5; legacy fusion first-major ở 9 | Cần backlog riêng; không gộp vào frame-depth experiment |
| MIXED | Multiple boundaries đã được xác nhận | Final verdict là mixed; implementation đầu tiên vẫn là frame-depth calibration |

```text
PRIMARY_CAUSAL_STAGE=LEGACY_FUSION_BY_FIRST_MAJOR_FREQUENCY
SECONDARY_CAUSAL_STAGE=PHASE5_RETAIN_1
NEXT_TASK=PHASE5_FRAME_DEPTH_CALIBRATION
NEXT_TASK_SUPPORTING_QUERY_IDS=q2,q4,q11,q28
FUTURE_CONTROLLED_EXPERIMENT=5x1_vs_5x3
```

Rationale: X3 chắc chắn cần amendment study, nhưng chỉ có 2 strong cases và 3 partial cases; retain-depth counterfactual cho thấy direct evidence preservation ở 4 distinct queries trong ranks 2–5, trên nền 13 retain-1 losses. 5x3 là test nhỏ nhất có thể kiểm chứng causal survival sau cut. Nó phải là session riêng, giữ 5 videos, không reopen 10x1, không được coi counterfactual này là downstream improvement proof.

## 14. Validation

```text
FOCUSED_DIAGNOSTIC_TESTS=PASS (6 passed)
FULL_AIC_TEST_RESULT=PASS (2114 passed, 3 skipped, 414 subtests passed; 175.99 s final rerun)
RUFF_CHECK=PASS
RUFF_FORMAT_CHECK=PASS (305 files already formatted)
GIT_DIFF_CHECK=PASS
FRONTEND_VALIDATION=NOT_RUN_NOT_TOUCHED
BOUNDARY_LEDGER_VALID=true
PROTECTED_RUNS_D1_UNCHANGED=true
```

Focused tests cover deterministic ledger generation, exact official frame identity, authoritative same-shot separation, B0–B12 ordering, missing-stage fail-closed, X3 input/output rank separation, TRAKE exclusion and Silver-label isolation from production localization code. Full AIC suite was run with repository `.venv` and `PYTHONUTF8=1` over all resolved `tests/test_aic*.py` plus `tests/test_submission_path_guard.py`.

## 15. Limitations

- Silver Reference là engineering reference retrospective, không phải official GT và không chứng minh unseen-query generalization.
- B0 replay dùng current exact service bytes đã được V3 manifest hash-bind; current worktree có pre-existing service edit nhưng hash đúng với V3 checkpoint manifest. Không có ranking/config edit trong task này.
- Phase4 unordered hypotheses không materialize frame step; ledger không invent frame rank.
- B12 dựa trên verified operator contract identity, không có independent operator-run artifact mới.
- Exact loss, same-shot loss và nearest delta là ba metrics riêng. Nearest không được coi same-shot nếu authoritative shot ID không khớp.
- K3/K5 chỉ đo survival trước cut. Không claim final-rank improvement, latency, memory, official score, hay promotion.
- X3 input rank là best upstream source rank before RRF, dùng để đo causal delta; nó không phải một candidate policy.

## 16. No-production-change statement

```text
X3_PRODUCTION_CHANGED=false
PHASE5_PRODUCTION_CHANGED=false
OTHER_RANKING_CHANGED=false
GLOBAL_10X1_REOPENED=false
MAX_FRAMES_PER_CLUE_CHANGED=false
MAX_REFINEMENT_VIDEOS_CHANGED=false
Q30_STRUCTURER_CHANGED=false
PHASE3_CHANGED=false
PHASE4_CHANGED=false
TRAKE_CHANGED=false
QA_ANSWER_LOGIC_CHANGED=false
```

Task chỉ thêm diagnostic module/scripts/tests, frozen output artifacts, report và Working State update. V3 checkpoints không bị rewrite. Không push tự động.

AIC R2 BOUNDARY DIAGNOSTICS COMPLETE — MULTIPLE LOSS BOUNDARIES CONFIRMED, NEXT TASK SELECTED BY FIRST-LOSS FREQUENCY AND SEVERITY
