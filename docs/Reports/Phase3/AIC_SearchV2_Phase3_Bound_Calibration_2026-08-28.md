# AIC Search V2 — Phase 3 Bound Calibration

**Ngày đo:** 2026-08-28

**Task:** `T3.8`

**Phạm vi:** đo bound và ba chiến lược fusion của Phase 3; không đổi production
default; không dùng lựa chọn Round 1 làm ground truth.

```text
CALIBRATION_STATUS=MEASURED_AWAITING_HUMAN_DECISION
CURRENT_YEAR_QUERY_COUNT=25
ROUND1_REGRESSION_CASE_COUNT=9
RETRIEVAL_BUILD_COUNT=25
AGGREGATION_RUN_COUNT=300
MAX_VIDEOS_SWEEP=5,10,20,50
STRATEGY_SWEEP=S1,S2,S3
METRIC=video_rank_of_round1_submission
METRIC_IS_ACCURACY=false
GROUND_TRUTH_AVAILABLE=false
REQUIRED_CLUE_PENALTY=1.0
BOUND_APPLIED=false
FUSION_DEFAULT_CHANGED=false
HUMAN_DECISION_PENDING=true
```

## 1. Kết luận kỹ thuật

- `max_videos=5` giữ được video người vận hành đã nộp ở **6/9** case.
- `max_videos=10` giữ được **7/9** case.
- `max_videos=20` giữ được **8/9** case.
- `max_videos=50` là mức duy nhất trong sweep giữ được **9/9** case.
- Với cùng bound, S2 xếp ba video được quan sát tốt hơn S1: q21 `8→7`, q3
  `17→13`, q16 `23→21`; sáu case còn lại không đổi.
- S3 dùng penalty trung tính `1.0`, vì vậy cho đúng cùng thứ tự với S2. Phép đo
  này **không** cung cấp bằng chứng để đặt một penalty khác `1.0`.

Đề xuất kỹ thuật để người quyết định xem xét:

```text
TECHNICAL_PROPOSAL_MAX_VIDEOS=50
TECHNICAL_PROPOSAL_RANGE=20..50 (endpoints measured; 21..49 not swept)
TECHNICAL_PROPOSAL_FUSION=S2_normalized_soft_coverage
TECHNICAL_PROPOSAL_APPLIED=false
FINAL_SELECTION_AUTHORITY=HUMAN
```

Khoảng `20..50` ở đây chỉ là khoảng suy xét kỹ thuật: các endpoint `20` và `50`
đã được đo trực tiếp, còn các giá trị `21..49` chưa được sweep.

Đây không phải quyết định promotion. `max_videos=5` kế thừa từ Phase 2A và S1
vẫn là default hiện hành. X6 chưa phát lại với bound khác vì chưa có lựa chọn của
người.

## 2. Authority và phương pháp

Live default corpus directories không còn chứa các file runtime bắt buộc. Phép
đo không thay bằng fixture giả và không phục hồi/copy/relink dữ liệu. Nó đọc bản
archive bền ở chế độ read-only sau khi xác minh:

```text
AUTHORITY_AUDIT=EXACT
LOCKED_RUNTIME_INPUTS=881/881
ARCHIVED_CORPUS_FILES=7/7
RECOVERED_CORPUS_FILES=1/1
RECOVERED_MEDIA_FILES=873/873
LOCKED_MODEL_DIRECTORIES=2/2
LOCKED_MODEL_FILES=21/21
ORIGINAL_MANIFEST_SHA256=f603024b033aca77b905a55116b39b525c537b63d7500b5aa8cb01dc89481f46
DURABLE_MANIFEST_SHA256=a3af013ddccb7c8b72e7c39254b31de1c2d1060fb6be8721b0b0f79632c0e454
```

Quy trình:

1. Warm ba arm từ đúng bytes đã khoá.
2. Chạy seam T3.1 đúng một lần cho mỗi trong 25 query current-year.
3. Validate 25 `RetrievalBundleV1`; kết quả là 24 `complete`, q22 `partial` do
   ASR unavailable đúng contract.
4. Tái dùng 25 bundle đó cho `4 × 3 = 12` tổ hợp, tổng đúng 300 lần aggregation.
5. Với chín case Round 1, tìm hạng của
   `round1_submitted.video_id` trong `AggregationBundleV1.videos`.

Không chạy lại retrieval cho từng tổ hợp. Thời gian trong bảng chỉ là thời gian
aggregation trên bundle đã có, không phải latency tìm kiếm end-to-end.

## 3. Kết quả sweep

| Bound | Strategy | Video đã nộp nằm trong bound | Không quan sát trong bound | Hạng xấu nhất đã quan sát | Query bị cắt bởi Phase 3 | Mean aggregation (ms) |
|---:|---|---:|---:|---:|---:|---:|
| 5 | S1 | 6/9 | 3 | 2 | 25/25 | 25.149 |
| 5 | S2 | 6/9 | 3 | 2 | 25/25 | 24.616 |
| 5 | S3 | 6/9 | 3 | 2 | 25/25 | 22.284 |
| 10 | S1 | 7/9 | 2 | 8 | 25/25 | 22.311 |
| 10 | S2 | 7/9 | 2 | 7 | 25/25 | 23.375 |
| 10 | S3 | 7/9 | 2 | 7 | 25/25 | 23.536 |
| 20 | S1 | 8/9 | 1 | 17 | 25/25 | 22.872 |
| 20 | S2 | 8/9 | 1 | 13 | 25/25 | 23.542 |
| 20 | S3 | 8/9 | 1 | 13 | 25/25 | 24.002 |
| 50 | S1 | 9/9 | 0 | 23 | 22/25 | 24.930 |
| 50 | S2 | 9/9 | 0 | 21 | 22/25 | 24.062 |
| 50 | S3 | 9/9 | 0 | 21 | 22/25 | 24.317 |

`Query bị cắt bởi Phase 3` được tính riêng bằng
`distinct_videos_before_cut > max_videos`; nó không trộn với cờ truncation đã
có từ bundle nguồn. Một trong 25 bundle nguồn có `source_truncated=true` ở mọi
tổ hợp.

## 4. Chín case Round 1

Hạng dưới đây là hạng video người vận hành từng chọn, không phải hạng video đúng
theo BTC.

| Query | Video khác nhau trước cắt | S1 @5/10/20/50 | S2 @5/10/20/50 | S3 |
|---|---:|---|---|---|
| q1 | 90 | `1/1/1/1` | `1/1/1/1` | bằng S2 |
| q2 | 106 | `1/1/1/1` | `1/1/1/1` | bằng S2 |
| q3 | 282 | `—/—/17/17` | `—/—/13/13` | bằng S2 |
| q7 | 251 | `1/1/1/1` | `1/1/1/1` | bằng S2 |
| q8 | 286 | `1/1/1/1` | `1/1/1/1` | bằng S2 |
| q14 | 286 | `1/1/1/1` | `1/1/1/1` | bằng S2 |
| q16 | 48 | `—/—/—/23` | `—/—/—/21` | bằng S2 |
| q17 | 147 | `2/2/2/2` | `2/2/2/2` | bằng S2 |
| q21 | 160 | `—/8/8/8` | `—/7/7/7` | bằng S2 |

`—` nghĩa là video đã nộp nằm ngoài bound đang đo.

## 5. Giới hạn bằng chứng

```text
EXPECTED_GROUND_TRUTH=NEEDS_GROUND_TRUTH (9/9 Round 1 cases)
NON_REGRESSION_ROWS_GROUND_TRUTH=null (không được diễn giải là ground truth)
ROUND1_SUBMITTED_IS_OPERATOR_SELECTION=true
ABSOLUTE_CORRECTNESS_CLAIM_ALLOWED=false
ACCURACY_CLAIM_ALLOWED=false
AUTO_PROMOTION_ALLOWED=false
```

Vì không có ground truth per-query của BTC, phép đo chỉ trả lời video người vận
hành từng chọn đang nằm ở đâu trong ranking Phase 3 hiện tại. Nó không chứng
minh video đó đúng, không đo recall/accuracy tuyệt đối, và không đủ để tự chọn
bound/fusion.

`max_videos=50` vẫn cắt 22/25 query, nên nó không phải bound "không mất gì".
Nó chỉ là mức nhỏ nhất trong bốn giá trị đã đo giữ đủ chín lựa chọn Round 1.

## 6. Artifact không commit

Các artifact đo nằm dưới `runs/phase3_calib/` và được giữ untracked:

| Artifact | Dòng | Bytes | SHA-256 |
|---|---:|---:|---|
| `retrieval_bundles.jsonl` | 25 | 10,605,076 | `fb4ed2949742aceb58694b97a25cc0f7ed567881a65f8491a1c253f322820937` |
| `aggregation_measurements.jsonl` | 300 | 127,657 | `f62f20873320ddc3db92067e5814fab8608678dd6526fc48514e080248ad10c2` |
| `summary.json` | 409 | 12,922 | `58812f49928043f592f9cec0518c7a076c1d62ec400d89f85f1273317c26b408` |

## 7. Gate T3.8

```text
G-3.8_MEASURED_NOT_INVENTED=PASS
G-3.8_NO_GT_OVERCLAIM=PASS
G-3.8_HUMAN_DECISION_PENDING=PASS
T3.8_STATUS=DONE_AWAITING_HUMAN_DECISION
NEXT_TASK=T3.10 / HUMAN_GATE
```
