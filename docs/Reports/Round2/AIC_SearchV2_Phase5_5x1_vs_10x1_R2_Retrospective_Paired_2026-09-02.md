# AIC Search V2 — Phase5 5x1 vs 10x1 R2 Retrospective Paired (2026-09-02)

## 1. Kết luận điều hành

```text
EVALUATION_MODE=RETROSPECTIVE_SILVER_REFERENCE_PAIRED_BENCHMARK
MAIN_PAIRED_BENCHMARK_VALID=false
PHASE5_RECOMMENDATION=INCONCLUSIVE
PRODUCTION_CONFIG_CHANGED=false
```

Benchmark chính không đủ điều kiện kết luận vì q30, một query QA áp dụng cho đường KIS/QA Search V2, bị Phase2B hiện hành từ chối với `REQUIRED_CLUES_EXCEED_CAP`. Vì không có `RetrievalBundleV1`, q30 không thể dựng Phase3/Phase4/neutral checkpoint mà không sửa upstream contract. Theo completeness gate, 27/28 không được gọi là main result đầy đủ.

Secondary analysis trên 27 query tái tạo được không ủng hộ việc tự động chuyển sang 10x1: 10x1 thắng 2 query, 5x1 thắng 16, hòa 9; Top1 tăng 1→2 nhưng Top20 giảm 5→4, same-shot giảm 19→18 và P90 frame delta xấu từ 352 lên 422. 10x1 dùng gần gấp đôi within-video rows/calls. Các số này là chẩn đoán retrospective, không phải verdict promotion vì q30 vẫn unresolved.

## 2. Vì sao không có independent R2 holdout mới

R2 là bộ 30 query BTC thực duy nhất của giai đoạn thi này. Không có bộ R2 thứ hai độc lập. Tách lại 30 query đã xem rồi gọi phần tách là “independent” sẽ tạo tuyên bố sai. Protocol V2 vì vậy thay thế yêu cầu bất khả thi bằng paired benchmark trên cùng real R2 evidence, nhưng giữ giới hạn tuyên bố rõ ràng.

Old holdout không dùng được: `runs/r2-silver-calibration/HOLDOUT_OPENED.json` ghi `CONSUMED_INCOMPLETE`, chỉ còn bảy candidate checkpoints, thiếu q28/q30 và không có baseline 5x1. Kết quả candidate-only 4/9 không chứng minh 10x1 tốt hơn 5x1. Marker và protocol V1 được giữ nguyên làm historical evidence; `OLD_HOLDOUT_REUSED=false`.

## 3. Silver Reference và provenance

- Original 14.8/15 ZIP tồn tại tại `C:\Users\Admin\Downloads\submission14_8.zip`, SHA-256 `70269a5ebc4db13767a74d1edfaaeb19dd41e9d4bcb7ce248310deb028d88d56`.
- 30/30 CSV gốc khớp byte count, CSV SHA-256 và first row trong frozen fixture.
- Source q21 gốc được tìm thấy trong `SOTUYEN2-bo-de-thi`, byte-preserve vào repo với SHA-256 `6107b3d7259557bce1cf044d4b7b6671e51234e508f6286005148afd59872c9c`.
- 30 query identities/types đầy đủ: 19 KIS, 9 QA, 2 TRAKE.
- TRAKE controls là q8 và q21; cả hai có `PHASE5_POLICY_NOT_APPLICABLE` và không vào aggregate 5x1-vs-10x1.

Semantics bắt buộc:

```text
SILVER_REFERENCE=true
ENGINEERING_REFERENCE=true
OFFICIAL_GT=false
SILVER_REFERENCE_SOURCE=ORIGINAL_14_8_SUBMISSION
SILVER_REFERENCE_COMPLETE=true
```

## 4. Benchmark coverage và hard gate

| Hạng mục | Kết quả |
|---|---:|
| R2 total | 30 |
| KIS/QA expected applicable | 28 |
| Neutral checkpoints hợp lệ | 27 |
| TRAKE controls | q8, q21 |
| Missing applicable query | q30 |
| Main benchmark valid | **false** |

q30 có exact query/source/reference identity, nhưng runtime hiện hành trả:

```text
stage=PHASE2B
status=refused
stop_reasons=[REQUIRED_CLUES_EXCEED_CAP]
```

Đây không phải missing artifact có thể ước lượng. Không nới clue cap, không sửa QueryPlan và không hạ yêu cầu coverage trong session này. q30 được giữ trong paired table dưới trạng thái `UNRESOLVED`.

## 5. Shared neutral checkpoint

27 checkpoint nằm dưới `runs/r2-retrospective-phase5-paired/neutral/`, được tạo từ engine HEAD `65438fc58acee052936e42a8a9a521ea366853be`. Mỗi checkpoint chứa:

- exact query/source digest và canonical Phase2B bundle;
- complete legacy fused baseline với official `video_id/frame_idx/official_n/shot_id`;
- validated Phase3 aggregation và Phase4 temporal bundles;
- ordered superset ít nhất 10 distinct target videos;
- exact target/clue authority bindings;
- toàn bộ ordered within-video candidates thực sự được scorer quan sát dưới hard budget 9.480 rows;
- deterministic tie-break inputs `score`, `official_n`, `frame_idx`;
- corpus/model/encoder/frame-resolver/code identities;
- rows, calls, truncation, stop reasons, timing và RSS snapshots.

Checkpoint validator chứng minh:

```text
LEGACY_BASELINE_COMPLETE=true
PHASE3_STATE_COMPLETE=true
PHASE4_STATE_COMPLETE=true
TOP10_TARGET_SUPERSET_COMPLETE=true
WITHIN_VIDEO_EVIDENCE_COMPLETE=true
SHOT_IDS_COMPLETE=true
OFFICIAL_IDENTITIES_COMPLETE=true
IDENTITY_HASHES_COMPLETE=true
NO_SILVER_LABELS_IN_NEUTRAL_CHECKPOINT=true
```

Không checkpoint nào chứa `reference`, `silver_gt`, `answer`, confidence hay source-submission labels. Silver Reference chỉ được mở sau khi policy outputs đã replay và đóng băng.

## 6. Deterministic paired replay

Hai policy frozen:

| Policy | max refinement videos | frames/clue | shot diverse |
|---|---:|---:|---:|
| BASELINE_5X1 | 5 | 1 | false |
| CANDIDATE_10X1 | 10 | 1 | false |

`ONLY_POLICY_DIFFERENCE_MAX_VIDEOS=true`. Cùng một checkpoint feed cả hai policy. Replay khôi phục locked interface objects rồi gọi lại current Phase5 refinement bundle, rematch, localization, neutral X2 và X3; không có retrieval/model call.

| Replay | Run 1 | Run 2 | Byte-identical |
|---|---:|---:|---:|
| 5x1, 27 queries | 5.879 s | 5.353 s | true |
| 10x1, 27 queries | 5.223 s | 4.954 s | true |

## 7. Query-by-query paired table

`Video 5/10`, `Δ 5/10` và `exact rank 5/10` lần lượt so baseline/candidate. Exact rank là rank của official mapped reference frame; `—` nghĩa là exact frame không có trong final 100. Winner còn dùng nearest-frame rank làm deterministic tie-break khi exact frame cùng vắng mặt.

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
| q30 | QA | L26_V254 | 550 | — / — | — / — | — / — | UNRESOLVED | UNRESOLVED |

10x1 improvements: q6 exact rank 95→91 và q14 exact rank 2→1. Regressions nổi bật: q23 exact rank 20→26, q24 nearest delta 352→1.471, q28 exact rank 3→4, cùng nhiều rank tie-break nhỏ hơn cho 5x1. Không regression nào đạt rule `SEVERE`, nhưng pattern tổng thể không cho thấy năm video thêm đang tạo benefit rộng.

## 8. Aggregate metrics

Aggregate dưới đây chỉ là secondary 27-query analysis; denominator chính expected vẫn là 28.

| Metric | 5x1 | 10x1 |
|---|---:|---:|
| Reference video hit | 26/27 | 26/27 |
| Top1 exact frame | 1/27 | 2/27 |
| Top5 exact frame | 4/27 | 4/27 |
| Top20 exact frame | 5/27 | 4/27 |
| Top50 exact frame | 7/27 | 7/27 |
| Top100 exact frame | 13/27 | 13/27 |
| Median nearest frame delta | 6.5 | 6.5 |
| P90 nearest frame delta | 352 | 422 |
| Same-shot hit | 19/27 | 18/27 |
| Candidate wins | — | 2 |
| Baseline wins | 16 | — |
| Ties | 9 | 9 |
| Unresolved main queries | 1 | 1 |
| Severe candidate regressions | — | 0 |

## 9. Performance và resource cost

| Cost | 5x1 | 10x1 |
|---|---:|---:|
| Target-video budget across 27 queries | 135 | 270 |
| Within-video calls | 185 | 370 |
| Rows scored | 45.205 | 88.774 |
| Queries carrying truncation | 27 | 27 |
| Estimated live total under shared measured timings | 1.836.483 ms | 1.845.384 ms |

Neutral generation cho 27 queries mất 1.845.384 ms (~30,76 phút): legacy 44.038 ms, Phase2B 212.752 ms, Phase3/4/target selection 1.570.309 ms và within-video 10-video superset 18.285 ms. Vì Phase3/4 chiếm phần lớn thời gian, rows/calls gần gấp đôi nhưng estimated end-to-end runtime chỉ tăng khoảng 8,9 giây trên toàn bộ 27-query batch. Đây là estimate từ cùng measured shared run, không phải một production benchmark độc lập.

RSS snapshot lớn nhất sau query là 6.473,50 MiB. Đây là observed post-stage RSS, không phải instrumented peak-memory watermark.

Offline replay chỉ mất khoảng 5 giây/policy/27 query và không được nhầm với production runtime.

## 10. Historical/current regression

```text
FULL_AIC_TEST_RESULT=PASS (2104 passed, 3 skipped, 412 subtests passed; 212.90 s)
RUFF_CHECK=PASS
RUFF_FORMAT_CHECK=PASS (300 files already formatted)
GIT_DIFF_CHECK=PASS for benchmark/report paths before commit
FRONTEND_VALIDATION=NOT_RUN_NOT_TOUCHED
```

Suite bao gồm current R1/current-year identity, boundedness, legacy OFF và ranking-quality fixtures hiện hữu. Không có production config change trong benchmark. Frontend không bị chạm nên không chạy và không claim frontend validation.

## 11. Limitations

> These results demonstrate measured behavior on the real R2 retrospective Silver Reference benchmark. They do not prove generalization to unseen BTC queries.

- Silver Reference 14.8/15 không phải official GT.
- R2 đã được xem trong postmortem và candidate selection; đây không phải independent holdout.
- Main coverage thiếu q30 do current upstream refusal; 27-query aggregate chỉ là secondary analysis.
- Same-shot dùng authoritative current shot map; không suy diễn shot từ frame delta.
- Không biết official BTC scoring formula; report không invent estimated score/15.
- Estimated live timing tách khỏi actual offline replay; RSS là snapshot, không phải peak profiler.

## 12. Recommendation và next action

```text
PHASE5_RECOMMENDATION=INCONCLUSIVE
WORKING_STATE=PHASE5_COMPARISON_INCONCLUSIVE
PRODUCTION_CONFIG_CHANGED=false
```

Không promote 10x1 và cũng không dùng secondary 27-query subset để tuyên bố main `KEEP_5X1`. Bước kế tiếp nên là một amendment riêng, có human authority, để xử lý/định nghĩa q30 `REQUIRED_CLUES_EXCEED_CAP` mà không làm mờ source identity; sau đó rerun đúng protocol/checkpoint coverage 28/28.

Về giá trị kỹ thuật tiếp theo, secondary evidence ưu tiên boundary/X3 work hơn mở rộng target-video toàn cục: q1/q4 vẫn bị chôn ở 92/100 dưới cả hai policy, q23/q24/q28 xấu hơn với 10x1, và reference-video hit không đổi. QA answer layer, TRAKE và symbolic/video-rescue vẫn là các task riêng; session này không thay đổi chúng.

## 13. Machine-readable artifacts

- Protocol: `docs/Reports/Round2/data/r2_retrospective_paired_phase5_protocol_v2.json`
- Manifest: `docs/Reports/Round2/data/r2_retrospective_paired_phase5_manifest_v2.json`
- Checkpoint index: `docs/Reports/Round2/data/r2_retrospective_paired_phase5_checkpoint_index_v2.json`
- Replay summary: `docs/Reports/Round2/data/r2_retrospective_paired_phase5_replay_summary_v2.json`
- Paired result: `docs/Reports/Round2/data/r2_retrospective_paired_phase5_result_v2.json`
- Paired CSV: `docs/Reports/Round2/data/r2_retrospective_paired_phase5_query_table_v2.csv`
- Full neutral checkpoints and replay outputs: `runs/r2-retrospective-phase5-paired/`

AIC R2 RETROSPECTIVE PHASE5 PAIRED BENCHMARK INCONCLUSIVE — NO PRODUCTION PARAMETER CHANGE IS JUSTIFIED
