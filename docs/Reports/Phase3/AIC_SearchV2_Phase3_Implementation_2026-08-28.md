# AIC Search V2 — Phase 3 Technical Implementation

**Ngày:** 2026-08-28

**Phạm vi:** `T3.1 → T3.2 → T3.3 → T3.4 → T3.5 → T3.6 → T3.7 → T3.9 → X6 → T3.8 → T3.10`.

```text
PHASE3_TECHNICAL_IMPLEMENTATION=COMPLETE
PHASE3_IMPLEMENTATION_STATUS=TECHNICALLY_COMPLETE
T3_10_STATUS=TECHNICALLY_COMPLETE_AWAITING_HUMAN_DECISION
PHASE3_PROMOTION_DECISION=PENDING_HUMAN_DECISION
PHASE3_STATUS=AWAITING_HUMAN_DECISION
HUMAN_DECISION_REQUIRED=true
HUMAN_DECISION_PRESENT=false
HANDOFF_24GB_RELEASED=false
H1_READY=false
CURRENT_OWNER_MACHINE=32GB
CURRENT_BATCH=H0
CURRENT_TASK=T3.10 / HUMAN_GATE
NEXT_ACTION=HUMAN_REVIEW_PHASE3_CALIBRATION_AND_PROMOTION
```

Technical completion không phải `G-PHASE3=GO`. Báo cáo này không tự ký thay
người quyết định, không mở H1, không cho phép TVF.1/T4.1, và không đổi production
ordering.

## 1. Checkpoint theo task

| Task | Commit | Kết quả kỹ thuật |
|---|---|---|
| T3.1 | `cd9bbd98c785b31778d18716f55f23e1b0371d61` | Seam nội bộ phát record + bundle từ đúng một runtime execution; public dict và call count không đổi |
| T3.2 | `7207ff70a87114ea4ea472f03b062c67016e16dc` | Validate/digest/status gate fail-closed; raw-authoritative không dựng index |
| T3.3 | `82717f1cd912c03037eb929b764705abc3702a28` | Group `(video_id, clue_id)` lossless; OCR one-to-many giữ nguyên |
| T3.4 | `217a76a51e71c03b42f62fe455fb12ea600dbdd1` | RRF rank kernel parity; không cộng raw score khác không gian |
| T3.5 | `26d05d4e769b3955c8f55db0355eb35c4917984e` | `ClueContributionV1` validate, lineage đầy đủ, channel order ổn định |
| T3.6 | `5a3bbecf6272e259938ebe34c56eedf41a044b21` | S1/S2/S3 có tên + version; S1 mặc định; penalty chưa đo giữ `1.0` |
| T3.7 | `ce3fee12c3e67c276c0039c81ae608542da0af56` | `AggregationBundleV1` bounded, deterministic, truncation có tín hiệu, provenance nối đúng |
| T3.9 | `11801d50612ba062ccdcaca3ec833572bf724773` | 25/25 current-year query replay qua fake runner, gồm q24/q22/q16/q17 |
| X6 | `13ce44dc5d0440376717bb50e394e8df2774cce1` | 12 canonical JSONL records validate và byte-stable |
| T3.8 | `b5156dbe1a6dad08beda9d6b22d939c9318058dc` + `c676e2164ac95302d1232d3588308b85754f74a0` | 25 live retrieval builds + 300 aggregation runs; báo cáo không overclaim ground truth |
| T3.10 | commit chứa báo cáo này | Technical gate tổng hợp; quyết định promotion để người ký |

Không task nào sửa các module Phase 1/2A/2B đã đóng băng. `phase3_fusion_applied`
trên đường production vẫn `false`. Aggregation được import qua module trực tiếp;
package-level export vẫn lazy để giữ import purity/offline contract của Phase 2B.

## 2. Bảng gate G-3.1…G-3.9

| Gate | Bằng chứng thực thi | Verdict kỹ thuật |
|---|---|---|
| G-3.1 | Public sidecar dict không đổi; retrieval call count không tăng; bundle q12/q16/q17/q22 validate; full gate checkpoint `1727 passed, 3 skipped, 407 subtests` | PASS |
| G-3.2 | 5/5 status đi đúng nhánh; canonical digest tamper bị từ chối; raw-authoritative không chạy Phase 3 | PASS |
| G-3.3 | Evidence count bảo toàn; q17 giữ hai OCR occurrence `source_n=7,8`; q22 visual không bị intersect | PASS |
| G-3.4 | `rrf_weight` parity với kernel hiện hữu tới `1e-12`; đổi raw score không đổi derived score | PASS |
| G-3.5 | Contribution round-trip, evidence/candidate IDs đầy đủ, `CHANNEL_ORDER` deterministic | PASS |
| G-3.6 | Ba strategy explicit/versioned; unknown strategy fail-closed; default S1; S3 penalty trung tính `1.0` | PASS |
| G-3.7 | Sort `(-score, video_id)`; bound/truncation reason; source digest + authority provenance; raw output rỗng | PASS |
| G-3.8 | 881/881 runtime inputs, 21/21 model files; 25 bundles; 12 combinations; 300 rows; metric không gọi là accuracy | PASS — HUMAN DECISION PENDING |
| G-3.9 | 25/25 query integration replay; q24 context, q22 partial, q16 ba clue, q17 OCR đều xanh | PASS |
| G-X6 | 12 canonical records cho q12/q16/q17/q22 × Retrieval/Aggregation/Localization; validate và byte regeneration ổn định | PASS |

## 3. X6

```text
X6_PATH=tests/fixtures/aic_search_v2_phase3plus_bundles_v1.jsonl
X6_RECORD_COUNT=12
X6_QUERY_COUNT=4
X6_BUNDLE_TYPES=RetrievalBundleV1,AggregationBundleV1,LocalizationBundleV1
X6_BYTES=41102
X6_SHA256=65b7c2c23fbc34add7bcb1547051317b270e1119d1c096cba4f42eba39d7c2f9
X6_FIXTURE_VALIDATES=true
X6_DIGEST_STABLE=true
```

Fixture gồm q12/q16/q17/q22 × ba bundle. `LocalizationBundleV1` được dựng tay
chỉ để đóng băng shape cho làn 24 GB; frame/evidence đều lấy nguyên từ locked
retrieval evidence, không suy `official_n`, FPS, PTS hay timestamp.

## 4. Calibration T3.8

Báo cáo đầy đủ:
[`AIC_SearchV2_Phase3_Bound_Calibration_2026-08-28.md`](AIC_SearchV2_Phase3_Bound_Calibration_2026-08-28.md).

```text
RETRIEVAL_BUILD_COUNT=25
AGGREGATION_RUN_COUNT=300
ROUND1_REGRESSION_CASE_COUNT=9
METRIC=video_rank_of_round1_submission
GROUND_TRUTH_AVAILABLE=false
MAX5_IN_BOUND=6/9
MAX10_IN_BOUND=7/9
MAX20_IN_BOUND=8/9
MAX50_IN_BOUND=9/9
TECHNICAL_PROPOSAL_MAX_VIDEOS=50
TECHNICAL_PROPOSAL_RANGE=20..50 (endpoints measured; 21..49 not swept)
TECHNICAL_PROPOSAL_FUSION=S2_normalized_soft_coverage
PROPOSAL_APPLIED=false
```

S2 cải thiện hạng quan sát của q21 `8→7`, q3 `17→13`, q16 `23→21` so với
S1 và giữ nguyên sáu case còn lại. S3 bằng S2 vì penalty trung tính `1.0`; chưa
có bằng chứng để đặt penalty khác.

`round1_submitted.video_id` là lựa chọn của người vận hành, không phải đáp án
BTC. Vì vậy các số trên không phải accuracy, recall hay ground-truth promotion
evidence. Chín dòng regression có nhãn `NEEDS_GROUND_TRUTH`; các query không
thuộc regression có giá trị ground-truth `null`, không phải ground truth.

## 5. Final full AIC gate

Khối này được điền từ lần chạy cuối trên toàn bộ trạng thái kỹ thuật + authority
state của T3.10:

```text
RUFF_CHECK=PASS (All checks passed)
RUFF_FORMAT=PASS (276 files already formatted)
FULL_AIC_TEST=1788 passed, 3 skipped, 408 subtests passed
FULL_AIC_TEST_EXIT_CODE=0
SUBTESTS=408
GIT_DIFF_CHECK=PASS
```

## 6. G-3.10 và ranh giới quyết định

Mọi gate kỹ thuật G-3.1…G-3.9 đã PASS. Điều đó đủ để đặt implementation vào
trạng thái chờ review, không đủ để tự chọn bound/fusion hoặc tự phát `GO`.

```text
G-3.10_TECHNICAL_EVIDENCE=PASS
PHASE3_PROMOTION_DECISION=PENDING_HUMAN_DECISION
PHASE3_STATUS=AWAITING_HUMAN_DECISION
HUMAN_DECISION_REQUIRED=true
HUMAN_DECISION_PRESENT=false
HUMAN_SELECTED_MAX_VIDEOS=NOT_SET
HUMAN_SELECTED_FUSION_STRATEGY=NOT_SET
CURRENT_MAX_VIDEOS=5
CURRENT_FUSION_STRATEGY=clue_rrf_sum
HANDOFF_24GB_RELEASED=false
H1_READY=false
LAST_HANDOFF_SHA=NOT_SET
T4.1_AUTHORIZED=false
TVF.1_AUTHORIZED=false
NEXT_ACTION=HUMAN_REVIEW_PHASE3_CALIBRATION_AND_PROMOTION
```

Nếu người quyết định chọn bound khác, X6 phải được phát lại với giá trị đã chọn
và full gate phải chạy lại trước khi H1 có thể được xem xét. Nếu chưa có quyết
định rõ ràng, trạng thái trong block trên là trạng thái cuối bắt buộc.
