# AIC Search V2 — Phase 3 Technical Implementation

**Ngày:** 2026-08-28

**Phạm vi:** `T3.1 → T3.2 → T3.3 → T3.4 → T3.5 → T3.6 → T3.7 → T3.9 → X6 → T3.8 → T3.10`.

```text
PHASE3_TECHNICAL_IMPLEMENTATION=COMPLETE
PHASE3_IMPLEMENTATION_STATUS=COMPLETE
T3_10_STATUS=PASS
PHASE3_PROMOTION_DECISION=APPROVED
PHASE3_STATUS=GO
HUMAN_DECISION_REQUIRED=true
HUMAN_DECISION_PRESENT=true
PHASE3_SELECTED_MAX_VIDEOS=50
PHASE3_SELECTED_FUSION=S2_normalized_soft_coverage
HANDOFF_24GB_RELEASED=true
H1_READY=true
CURRENT_OWNER_MACHINE=24GB
CURRENT_BATCH=H1
CURRENT_TASK=TVF.1
NEXT_ACTION=24GB_RECEIVE_H1_AND_IMPLEMENT_TVF1
```

Technical completion không phải `G-PHASE3=GO`. Phần §1–§5 dưới đây là bằng
chứng kỹ thuật của batch H0. Verdict `GO` chỉ có hiệu lực nhờ §7 (independent
review) và §8 (quyết định của người) — không phải do báo cáo tự ký.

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
X6_FIXTURE_VALIDATES=true
X6_DIGEST_STABLE=true
```

X6 được phát lại ở §8 sau khi người chốt cấu hình. Digest trong batch H0 và
digest cuối:

```text
X6_BYTES_H0=41102
X6_SHA256_H0=65b7c2c23fbc34add7bcb1547051317b270e1119d1c096cba4f42eba39d7c2f9
X6_BYTES_FINAL=41144
X6_SHA256_FINAL=f76da431374682776bad5459c1288f8c75de6249fc794ec0b9280f14116e72a4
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

Đây là gate của batch H0 tại `bd6ede3`. Gate sau khi áp cấu hình đã chốt nằm ở
§8.

## 6. G-3.10 và ranh giới quyết định

Mọi gate kỹ thuật G-3.1…G-3.9 đã PASS. Điều đó đủ để đặt implementation vào
trạng thái chờ review, không đủ để tự chọn bound/fusion hoặc tự phát `GO`.

```text
G-3.10_TECHNICAL_EVIDENCE=PASS
```

Trạng thái kỹ thuật này được giữ nguyên tại `bd6ede3` cho tới khi có §7 và §8.

## 7. Independent review (2026-08-28)

Review độc lập chạy lại toàn bộ số đo từ artifact thô, không trích prose.

```text
PHASE3_IMPLEMENTATION_REVIEW=PASS
CALIBRATION_REVIEW=PASS
BLOCKING_FINDING_COUNT=0
ADVISORY_FINDING_COUNT=5
REVIEWED_HEAD=bd6ede3bcd7929301e37a30490c5227966109a9b
```

Đã tái lập độc lập:

- 300 dòng đo = 25 query × 12 tổ hợp, **mỗi tổ hợp đúng 25 dòng**; retrieval
  dựng đúng 1 lần/query (`run_sweep` lặp trên list bundle đã có).
- Retention: `5→6/9`, `10→7/9`, `20→8/9`, `50→9/9` — khớp tuyệt đối §3 của báo
  cáo calibration.
- S2 vs S1 trên 36 so sánh: **better=6, worse=0, same=30**. S2 vs S3: **0 khác
  biệt** trên cả 300 run.
- RRF parity thật: `backend/aic/fusion.py` `1.0/(k+rank0)` ↔
  `aggregation.rrf_weight` `1.0/(DEFAULT_RRF_K+(rank1-1))`. `score_groups`
  không đọc `item.score`.
- Phase 3 chạm đúng 7 file; `interfaces.py`, `execution_budget.py`,
  `runtime.py` có **diff rỗng**.
- Full gate chạy lại tại `bd6ede3`: `1788 passed, 3 skipped, 408 subtests`,
  exit 0; ruff check/format PASS; `git diff --check` exit 0.

Năm advisory (không chặn merge):

| # | Vị trí | Nội dung |
|---|---|---|
| A1 | `backend/aic/service.py:1412-1437` | `except Exception:` ngoài nay bao cả `build_retrieval_bundle_v1` (1429); inner try chỉ bắt `InterfaceLockError`. Một exception khác khi dựng bundle sẽ biến record Phase 2B thành công thành `STATUS_REFUSED/CHANNEL_FAILURE`. Nên bọc riêng bundle building. |
| A2 | `aggregation.py` | Không có seam `max_videos` của riêng Phase 3 — bound thừa kế `max_videos_for_refinement` của Phase 2A, vốn là ngân sách Phase 5. **Đã xử lý ở §8.** |
| A3 | báo cáo calibration §1 | S2 = S1 × coverage / hằng-số-mỗi-query. Toàn bộ lợi thế đến từ hệ số coverage, không phải từ chuẩn hoá. |
| A4 | `CURRENT_WORKING_STATE.md` | Còn ghi `1719 passed / 407 subtests` — lệch với số đã verify. **Đã sửa ở §8.** |
| A5 | `test_all_25_current_year_queries_aggregate_losslessly` | "25/25" chạy qua fake runner (báo cáo có nói rõ). Bằng chứng live 25-query duy nhất là T3.8. |

A1 và A5 vẫn mở, chuyển sang lane sở hữu `service.py` xử lý sau; A3 được ghi
nhận ngay tại bảng này.

## 8. Quyết định của người và promotion

```text
HUMAN_DECISION=APPROVE_RECOMMENDATION
HUMAN_DECISION_DATE=2026-08-28
PHASE3_SELECTED_MAX_VIDEOS=50
PHASE3_SELECTED_FUSION=S2_normalized_soft_coverage
CONFIG_CHANGED=true
```

### Seam đã dùng

Cấu hình được áp ở **đúng một file thuộc Phase 3**,
`backend/aic/search_v2/aggregation.py`:

```text
DEFAULT_FUSION_STRATEGY="normalized_soft_coverage"   (trước: "clue_rrf_sum")
DEFAULT_MAX_VIDEOS=50                                (hằng số mới, Phase-3-owned)
```

`DEFAULT_MAX_VIDEOS` thay cho đường rơi cũ `prepared.bundle.bounds.max_videos`.
Đó là cách sửa advisory A2: Phase 3 không còn mượn
`max_videos_for_refinement=5` của Phase 2A — con số đó là ngân sách chấm điểm
trong-video của Phase 5, không phải độ rộng phễu của Phase 3.

Không đụng: locked budget profile Phase 2A, runtime Phase 2B, Interface Lock
V1, `service.py`, sidecar dict công khai.

Hệ quả downstream phải được hiệu chỉnh riêng, **không thừa kế ngầm**: master
plan dẫn xuất Phase 4 `max_hypotheses = max_videos × beam_width` và Phase 5
target `≤ max_videos × max_clues_per_video`. Với bound 50, hai giá trị đó thuộc
T4.7 / T5.x.

### X6 phát lại

```text
X6_REGENERATED=true
X6_SHA256_OLD=65b7c2c23fbc34add7bcb1547051317b270e1119d1c096cba4f42eba39d7c2f9
X6_SHA256_FINAL=f76da431374682776bad5459c1288f8c75de6249fc794ec0b9280f14116e72a4
X6_BYTES_OLD=41102
X6_BYTES_FINAL=41144
X6_RECORD_COUNT=12
X6_DETERMINISTIC_REGENERATION=true (byte-identical khi chạy lại)
```

Phát lại bằng chính code (`_golden_records()` + `canonical_json_bytes`), không
sửa tay giá trị kỳ vọng. Cả 12 record validate; 4 query q12/q16/q17/q22 × ba
bundle; UTF-8, LF, không CR. Bốn `AggregationBundleV1` nay mang
`max_videos=50` và `fusion_strategy=normalized_soft_coverage`.

### Gate sau promotion

```text
TARGETED_TEST_RESULT=60 passed (tests/test_aic_search_v2_aggregation.py)
FULL_AIC_TEST_RESULT=1790 passed, 3 skipped, 408 subtests passed
FULL_AIC_TEST_EXIT_CODE=0
RUFF_CHECK=PASS (All checks passed)
RUFF_FORMAT_CHECK=PASS (276 files already formatted)
GIT_DIFF_CHECK=PASS
```

Delta `1788 → 1790` là **đúng hai test mới** khoá cấu hình đã chốt:
`test_phase3_owns_its_video_bound_instead_of_inheriting_phase2a` và
`test_promoted_default_fusion_strategy_is_normalized_soft_coverage`. Subtest
giữ nguyên 408. Không test nào đỏ.

### Non-regression Phase 2A / 2B

```text
PHASE2B_PRODUCTION_DICT_UNCHANGED=true
PHASE2B_RETRIEVAL_LOGIC_CHANGED=false
PHASE2B_ROUTING_CHANGED=false
PHASE2A_LOCKED_PROFILE_CHANGED=false
RAW_FALLBACK_CHANGED=false
PRODUCTION_ORDER_CHANGED=false
INTERFACE_LOCK_V1_CHANGED=false
```

Commit promotion chạm đúng ba file: `aggregation.py`, X6 fixture, và test
aggregation. `git diff` của `interfaces.py`, `execution_budget.py`,
`runtime.py`, `service.py` đều rỗng.

### Verdict

```text
G-3.10=PASS
T3_10_STATUS=PASS
PHASE3_PROMOTION_DECISION=APPROVED
PHASE3_STATUS=GO
HUMAN_DECISION_PRESENT=true
HANDOFF_24GB_RELEASED=true
H1_READY=true
CURRENT_OWNER_MACHINE=24GB
CURRENT_BATCH=H1
CURRENT_TASK=TVF.1
T4_1_IMPLEMENTED=false
TVF_1_IMPLEMENTED=false
NEXT_ACTION=24GB_RECEIVE_H1_AND_IMPLEMENT_TVF1
```

`LAST_HANDOFF_SHA` chính xác được ghi ở khối đầu Draft PR #66 — không ghi vào
file này để tránh commit tự tham chiếu.

Giới hạn bằng chứng vẫn nguyên: metric `video_rank_of_round1_submission` là
lựa chọn của người vận hành, **không phải ground truth BTC**. `50` là giá trị
nhỏ nhất trong sweep giữ đủ chín lựa chọn Round 1, không phải bound "không mất
gì" — nó vẫn cắt 22/25 query.
