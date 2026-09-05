# AIC Search V2 — Phase 4 Bound Calibration (T4.7)

**Ngày:** 2026-08-28

**Phạm vi:** đo `beam_width` × `max_frames_per_step` × `order_weight` của Phase 4.

```text
T4_7_STATUS=MEASURED
MEASURED_NOT_INVENTED=true
HUMAN_DECISION_PENDING=true
CALIBRATION_CONFIG_COUNT=36
CALIBRATION_PHASE4_EXECUTION_COUNT=900
CURRENT_YEAR_QUERY_COUNT=25
REGRESSION_CASE_COUNT=9
GROUND_TRUTH_STATUS=NEEDS_GROUND_TRUTH
METRIC_IS_ACCURACY=false
PHASE4_STATUS=AWAITING_HUMAN_DECISION
```

Báo cáo này **đo và đề xuất**. Nó không tự chọn tham số, không tự promote, và
không gọi bất kỳ con số nào là "accuracy".

## 1. Thiết lập đo

Sweep chạy qua `scripts/aic_searchv2_calibrate.py --mode phase4`, mở rộng đúng
công cụ calibration của T3.8 chứ không dựng framework thứ hai.

```text
beam_width           ∈ {1, 2, 4, 8}
max_frames_per_step  ∈ {1, 2, 4}
order_weight         ∈ {neutral, linear, quadratic}
                     = 4 × 3 × 3 = 36 cấu hình
25 query × 36        = 900 lần chạy Phase 4
```

Input là 25 `RetrievalBundleV1` **đã dựng sẵn** ở T3.8
(`runs/phase3_calib/retrieval_bundles.jsonl`, 25 dòng, 10 605 076 byte). Mỗi
query được aggregate **một lần** dưới cấu hình Phase 3 đã promote
(`max_videos=50`, `normalized_soft_coverage`), rồi bundle aggregation đó được
dùng lại cho cả 36 cấu hình. Retrieval **không** chạy lại 36 lần.

Artifact đo: `runs/phase4_calib/temporal_measurements.jsonl` (900 dòng) +
`runs/phase4_calib/summary.json`. Cả hai để **untracked**, không xoá.

### Hai cột rank, và vì sao cần cả hai

`video_rank_of_round1_submission` đếm theo **hypothesis**. Beam rộng hơn phát
nhiều hypothesis hơn cho mỗi video, nên rank theo hypothesis **tự động xấu đi**
vì lý do cơ học, không phải vì chất lượng xếp hạng kém đi. Ví dụ `neutral`, cùng
một thứ tự video y hệt:

```text
beam_width=1  →  mean hypothesis-rank 10.33
beam_width=8  →  mean hypothesis-rank 36.33     (cùng mean video-rank 10.33)
```

Vì vậy sweep ghi thêm `collapsed_video_rank_of_round1_submission`: rank của
video theo hypothesis tốt nhất của chính nó. **Chỉ cột collapsed mới so sánh
được giữa các `beam_width`.** Mọi kết luận dưới đây dùng cột collapsed.

## 2. Bảng đo đầy đủ — 36 cấu hình

`vrank_*` = collapsed video rank của video Round 1 (9 case). `top1`/`top5` =
số case có collapsed rank = 1 / ≤ 5. `order_term` = trung bình trên toàn bộ
hypothesis. Thời gian tính bằng ms cho một lần chạy Phase 4 một query.

| beam_width | max_frames_per_step | order_weight | hyp_total | hyp_max | vrank_worst | vrank_mean | top1 | top5 | order_term | ms_mean | ms_max |
|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1 | `neutral` | 1218 | 50 | 31 | 10.333 | 2 | 6 | 0.8762 | 8.44 | 47.10 |
| 1 | 1 | `linear` | 1218 | 50 | 40 | 26.889 | 1 | 2 | 0.8762 | 8.25 | 49.34 |
| 1 | 1 | `quadratic` | 1218 | 50 | 40 | 27.111 | 1 | 2 | 0.8762 | 8.40 | 43.30 |
| 1 | 2 | `neutral` | 1218 | 50 | 31 | 10.444 | 2 | 6 | 0.8638 | 9.50 | 52.50 |
| 1 | 2 | `linear` | 1218 | 50 | 41 | 26.111 | 1 | 2 | 0.8820 | 10.17 | 53.00 |
| 1 | 2 | `quadratic` | 1218 | 50 | 41 | 25.667 | 1 | 2 | 0.8820 | 9.80 | 45.80 |
| 1 | 4 | `neutral` | 1218 | 50 | 31 | 10.444 | 2 | 6 | 0.8638 | 9.98 | 53.83 |
| 1 | 4 | `linear` | 1218 | 50 | 41 | 17.222 | 2 | 3 | 0.8978 | 10.40 | 75.51 |
| 1 | 4 | `quadratic` | 1218 | 50 | 41 | 16.889 | 2 | 3 | 0.8982 | 15.24 | 194.98 |
| 2 | 1 | `neutral` | 1218 | 50 | 31 | 10.333 | 2 | 6 | 0.8762 | 16.55 | 236.51 |
| 2 | 1 | `linear` | 1218 | 50 | 40 | 26.889 | 1 | 2 | 0.8762 | 8.51 | 30.38 |
| 2 | 1 | `quadratic` | 1218 | 50 | 40 | 27.111 | 1 | 2 | 0.8762 | 8.19 | 32.21 |
| 2 | 2 | `neutral` | 1700 | 99 | 31 | 10.333 | 2 | 6 | 0.8597 | 9.39 | 35.03 |
| 2 | 2 | `linear` | 1700 | 99 | 47 | 28.333 | 1 | 2 | 0.8922 | 10.08 | 44.28 |
| 2 | 2 | `quadratic` | 1700 | 99 | 47 | 27.889 | 1 | 2 | 0.8924 | 9.88 | 50.75 |
| 2 | 4 | `neutral` | 1708 | 99 | 31 | 10.333 | 2 | 6 | 0.8583 | 9.36 | 38.15 |
| 2 | 4 | `linear` | 1708 | 99 | 47 | 18.333 | 2 | 3 | 0.9080 | 9.07 | 31.80 |
| 2 | 4 | `quadratic` | 1708 | 99 | 47 | 18.000 | 2 | 3 | 0.9093 | 8.36 | 30.18 |
| 4 | 1 | `neutral` | 1218 | 50 | 31 | 10.333 | 2 | 6 | 0.8762 | 7.94 | 26.88 |
| 4 | 1 | `linear` | 1218 | 50 | 40 | 26.889 | 1 | 2 | 0.8762 | 7.82 | 26.24 |
| 4 | 1 | `quadratic` | 1218 | 50 | 40 | 27.111 | 1 | 2 | 0.8762 | 7.49 | 27.21 |
| 4 | 2 | `neutral` | 2074 | 167 | 31 | 10.333 | 2 | 6 | 0.8481 | 9.55 | 37.14 |
| 4 | 2 | `linear` | 2074 | 167 | 47 | 28.778 | 1 | 2 | 0.8506 | 10.06 | 36.81 |
| 4 | 2 | `quadratic` | 2074 | 167 | 47 | 28.000 | 1 | 2 | 0.8508 | 10.08 | 31.27 |
| 4 | 4 | `neutral` | 2451 | 183 | 31 | 10.333 | 2 | 6 | 0.8503 | 11.58 | 41.25 |
| 4 | 4 | `linear` | 2451 | 183 | 47 | 16.333 | 2 | 3 | 0.8990 | 13.07 | 44.38 |
| 4 | 4 | `quadratic` | 2451 | 183 | 47 | 16.000 | 2 | 3 | 0.9004 | 12.18 | 41.56 |
| 8 | 1 | `neutral` | 1218 | 50 | 31 | 10.333 | 2 | 6 | 0.8762 | 8.01 | 19.57 |
| 8 | 1 | `linear` | 1218 | 50 | 40 | 26.889 | 1 | 2 | 0.8762 | 7.70 | 18.02 |
| 8 | 1 | `quadratic` | 1218 | 50 | 40 | 27.111 | 1 | 2 | 0.8762 | 8.00 | 22.49 |
| 8 | 2 | `neutral` | 2148 | 241 | 31 | 10.333 | 2 | 6 | 0.8471 | 9.76 | 24.32 |
| 8 | 2 | `linear` | 2148 | 241 | 47 | 28.778 | 1 | 2 | 0.8471 | 9.77 | 22.91 |
| 8 | 2 | `quadratic` | 2148 | 241 | 47 | 28.000 | 1 | 2 | 0.8471 | 9.66 | 23.11 |
| 8 | 4 | `neutral` | 3088 | 324 | 31 | 10.333 | 2 | 6 | 0.8445 | 12.17 | 38.49 |
| 8 | 4 | `linear` | 3088 | 324 | 47 | 16.444 | 2 | 3 | 0.8739 | 13.14 | 36.60 |
| 8 | 4 | `quadratic` | 3088 | 324 | 47 | 16.111 | 2 | 3 | 0.8749 | 13.38 | 65.93 |

Hai fact đúng ở **cả 36** cấu hình:

```text
round1_submission_in_bound_count = 9 / 9      (không cấu hình nào làm mất video)
phase4_bound_truncated_query_count = 0 / 25   (bound Phase 4 chưa bao giờ cắt)
```

## 3. Phát hiện quan trọng nhất — `linear`/`quadratic` triệt tiêu điểm

Công thức T4.4 là `score = evidence_term × order_weight(order_term) +
unordered_term`. Với `order_weight ∈ {linear, quadratic}` = `order_term**1` và
`order_term**2`, một hypothesis vi phạm thứ tự hoàn toàn có `order_term = 0.0`,
nên `evidence_term` bị **nhân 0**.

Khi query **không có clue `unordered`**, `unordered_term = 0`, và điểm cuối
cùng đúng bằng `0.0`. Hypothesis vẫn tồn tại — nhưng điểm của nó bị xoá sạch.
Về hình thức đó là soft constraint; về hiệu quả xếp hạng đó là **hard filter**,
đúng thứ mà R2 §5.2 và `MUST_NOT_DO` của T4.4 cấm.

Với 2 clue `event`, `order_term` chỉ nhận hai giá trị `{0.0, 1.0}` (một cặp
liên tiếp duy nhất), nên không có vùng "phạt nhẹ" nào cả.

**9 / 25 query có hình dạng dễ bị triệt tiêu** (≥2 clue `ordered`, 0 clue
`unordered`):

```text
query-p1-2-kis   query-p1-4-kis   query-p1-5-kis   query-p1-7-kis
query-p1-8-kis   query-p1-14-kis  query-p1-16-trake
query-p1-20-kis  query-p1-21-kis
```

Tỉ lệ hypothesis bị đưa về đúng `0.0`, đo trên toàn bộ 25 query:

| order_weight | bw=1, mfs=1 | bw=2, mfs=2 | bw=8, mfs=4 |
|:---|---:|---:|---:|
| `neutral` | 0 / 1218 (0.0%) | 0 / 1700 (0.0%) | 0 / 3088 (0.0%) |
| `linear` | 143 / 1218 (11.7%) | 217 / 1700 (12.8%) | 580 / 3088 (18.8%) |
| `quadratic` | 143 / 1218 (11.7%) | 217 / 1700 (12.8%) | 580 / 3088 (18.8%) |

### Bằng chứng runtime trực tiếp — q7

```text
q7 clue roles: [('sem-001','event'), ('sem-002','event')]   → 0 clue unordered
video Round 1 đã nộp: L26_V041

 neutral: n=93  zero_score=0  (0.0%)
          L26_V041 best score = 0.883908   order_term=0.0  violation=True
          top-3: [('L26_V041', 0.88391), ('L26_V041', 0.86667), ('L26_V171', 0.46923)]

  linear: n=93  zero_score=19 (20.4%)
          L26_V041 best score = 0.000000   order_term=0.0  violation=True
          top-3: [('L26_V171', 0.46923), ('L26_V171', 0.4602), ('L26_V345', 0.4596)]
```

Cùng một bundle, cùng evidence: `neutral` xếp video người nộp ở **hạng 1**;
`linear` xoá điểm của nó về `0.0` và đẩy xuống **hạng 44**.

## 4. Rank từng case Round 1 (bw=2, mfs=2)

| query | clue `ordered` | video Round 1 | `neutral` | `linear` | `quadratic` |
|:---|---:|:---|---:|---:|---:|
| query-p1-1-kis | 0 | L30_V046 | 1 | 1 | 1 |
| query-p1-2-kis | 2 | L21_V003 | **3** | 47 | 47 |
| query-p1-3-qa | 1 | L21_V023 | 26 | 26 | 26 |
| query-p1-7-kis | 2 | L26_V041 | **1** | 44 | 44 |
| query-p1-8-kis | 2 | L26_V171 | **4** | 38 | 38 |
| query-p1-14-kis | 2 | L26_V171 | **4** | 38 | 38 |
| query-p1-16-trake | 3 | L24_V043 | 31 | 18 | **14** |
| query-p1-17-qa | 0 | L22_V008 | 2 | 2 | 2 |
| query-p1-21-kis | 2 | L26_V212 | **21** | 41 | 41 |

Đọc bảng này một cách trung thực:

- **3 case** (`q1`, `q3`, `q17`) có `< 2` clue `ordered` nên `order_weight`
  **không áp dụng được**; rank giống hệt nhau. Chúng không phải bằng chứng cho
  bên nào.
- **6 case** thực sự chịu tác động. `neutral` tốt hơn ở **5**, xấu hơn ở **1**.
- Case duy nhất `linear`/`quadratic` thắng là **`q16`** — query `trake` duy nhất,
  3 clue `event`, tức là query mà **thứ tự thực sự là một phần của nhiệm vụ**
  chứ không chỉ là mô tả. Ở đó `order_term` nhận cả giá trị `0.5`, nên trọng số
  hoạt động như một phạt mềm thật, không phải công tắc.

Đây là một tín hiệu có thật và **không nên bị vứt đi**: nó gợi ý rằng trọng số
thứ tự đúng chỗ cho `trake`, và sai chỗ cho `kis` 2 clue. Nhưng bằng chứng chỉ
là **1 case**, và §7 nói rõ vì sao chưa được kết luận từ đó.

## 5. `beam_width` và `max_frames_per_step`

**Dưới `neutral`, hai tham số này không thay đổi thứ hạng video, một chút nào:**

```text
neutral, mọi (bw, mfs) với bw ≥ 2 :  vrank_mean = 10.333, vrank_worst = 31,
                                     top1 = 2, top5 = 6
neutral, bw = 1, mfs ∈ {2, 4}     :  vrank_mean = 10.444   (khác biệt duy nhất)
```

Chúng chỉ thay đổi **số lượng hypothesis giữ lại cho Phase 5**:

| beam_width | max_frames_per_step | hyp/25 query | hyp tối đa 1 query | bound |
|---:|---:|---:|---:|---:|
| 1 | bất kỳ | 1218 | 50 | 50 |
| 2 | 2 | 1700 | 99 | 100 |
| 2 | 4 | 1708 | 99 | 100 |
| 4 | 4 | 2451 | 183 | 200 |
| 8 | 4 | 3088 | 324 | 400 |

Hai quan sát cấu trúc:

1. **`max_frames_per_step = 1` làm `beam_width` mất tác dụng hoàn toàn.** Với
   một ứng viên frame duy nhất mỗi step, beam không thể phân nhánh: 4 dòng
   `mfs=1` của `bw ∈ {1,2,4,8}` giống nhau **từng con số**. Chọn `mfs=1` là
   chọn greedy, bất kể `beam_width` ghi là bao nhiêu.
2. `mean_order_term` **giảm** khi beam rộng ra (0.8762 → 0.8445). Các nhánh
   thêm vào có chất lượng thứ tự thấp hơn nhánh đầu — đúng như kỳ vọng của một
   beam, và là lý do beam rộng chỉ đáng giá nếu Phase 5 thật sự dùng
   alternatives.

Thời gian: mọi cấu hình nằm trong khoảng **7.5 – 16.6 ms** trung bình mỗi query.
Giá trị `ms_max` lớn (194.98 ms ở `bw=1,mfs=4,quadratic`; 236.51 ms ở
`bw=2,mfs=1,neutral`) là **nhiễu đo trên máy chia sẻ**, không tương quan với
kích thước cấu hình — cấu hình lớn nhất (`bw=8, mfs=4`) chỉ có `ms_max` 38.49 ms.
Runtime **không phải** tiêu chí phân biệt ở đây.

## 6. Bound Phase 4

```text
max_hypotheses = max_videos × beam_width = 50 × beam_width
                 (KHÔNG kế thừa 9480 = Phase 2A max_rows_scored)

bw=1 → 50    bw=2 → 100    bw=4 → 200    bw=8 → 400
quan sát tối đa: 50, 99, 183, 324
phase4_bound_truncated: 0 / 900 lần chạy
```

Bound đủ rộng ở mọi cấu hình được sweep. Nó dẫn xuất từ `max_videos` mà người
đã chốt ở Phase 3, không phải một con số nghĩ ra.

## 7. Giới hạn của bằng chứng

Phải đọc mọi con số trên với các giới hạn sau:

1. **Không có ground truth.** `round1_submitted.video_id` là **lựa chọn của
   người vận hành** ở Round 1, không phải đáp án BTC. Mọi case đều mang
   `expected_ground_truth=NEEDS_GROUND_TRUTH`. Vì vậy không con số nào ở đây
   được gọi là accuracy, correctness hay recall.
2. **n = 9, và chỉ 6 case có hiệu lực.** 3/9 case không có ràng buộc thứ tự nên
   không phân biệt được `order_weight`. Kết luận `neutral` tốt hơn dựa trên
   **6 quan sát**.
3. **Chỉ 1 case `trake`.** `q16` là bằng chứng duy nhất cho hướng ngược lại. Một
   case không đủ để kết luận "trọng số thứ tự tốt cho trake", nhưng cũng không
   đủ để bác bỏ.
4. **16/25 query không có case Round 1**, nên chúng chỉ đóng góp vào thống kê
   bound/thời gian/`order_term`, không vào rank.
5. **`beam_width` và `max_frames_per_step` chưa có phép đo phân biệt.** Dưới
   `neutral` chúng cho rank giống hệt nhau. Giá trị thật của beam rộng là
   *alternatives cho Phase 5*, mà Phase 5 **chưa tồn tại** — nên lợi ích đó
   hiện **chưa đo được**, chỉ suy luận được từ brief §17.
6. **Sweep không chứa trọng số có sàn.** Bằng chứng §3 chỉ thẳng rằng vấn đề của
   `linear`/`quadratic` là chúng về 0, và một dạng `floor + (1-floor)·t**p` sẽ
   phạt mà không xoá. Dạng đó **không nằm trong 3 tên được cho phép**, nên nó
   **không được đo** và không được đề xuất ở đây. Ghi lại như việc của một vòng
   calibration sau, do người mở.

## 8. Đề xuất

```text
RECOMMENDED_BEAM_WIDTH=2
RECOMMENDED_MAX_FRAMES_PER_STEP=2
RECOMMENDED_ORDER_WEIGHT=neutral
RECOMMENDATION_CONFIDENCE=MEDIUM
```

**`order_weight = neutral` — confidence HIGH.** Đây là phần chắc chắn nhất của
đề xuất. Trên 6 case có hiệu lực, `neutral` tốt hơn ở 5 và tệ hơn ở 1; nó giữ
`top5 = 6/9` so với `2/9` hoặc `3/9`; và §3 cho thấy cơ chế gây ra khác biệt đó
là sự triệt tiêu điểm — một hard filter trá hình, đúng thứ kiến trúc cấm.
`neutral` cũng là hành vi trung tính về cấu trúc: Phase 4 đo và ghi lại thứ tự
trong `extensions` nhưng không dùng nó để xếp hạng, nên xếp hạng giữ nguyên như
Phase 3 đã được promote.

**`beam_width = 2`, `max_frames_per_step = 2` — confidence LOW.** Không có phép
đo nào phân biệt chúng dưới `neutral`. Lý do chọn là cấu trúc, không phải số đo:

- `max_frames_per_step ≥ 2` là điều kiện cần để `beam_width` có nghĩa (§5.1);
  chọn `mfs=1` là chọn greedy và làm `beam_width` thành trang trí.
- `beam_width = 2` giữ một phương án thay thế cho mỗi video — điều brief §17 yêu
  cầu ("không collapse hết evidence về một frame nếu Phase 5 vẫn cần
  alternatives") — với chi phí 9.39 ms trung bình và 99 hypothesis tối đa, còn
  xa bound 100.
- Đi rộng hơn (`bw=4` hoặc `8`) **chưa mua được gì đo được**: rank y hệt, chỉ
  thêm hypothesis có `order_term` thấp hơn.

**`RETAIN_STRUCTURAL_MINIMUM` (`1/1/neutral`) là một lựa chọn hợp lệ và gần
tương đương.** Nó cho `vrank_mean = 10.333`, `top5 = 6/9`, giống hệt `2/2/neutral`,
với 1218 hypothesis thay vì 1700. Khác biệt duy nhất là không còn phương án thay
thế nào cho Phase 5. Nếu người muốn giữ Phase 4 tối thiểu nhất có thể cho tới
khi Phase 5 tồn tại và chứng minh cần alternatives, lựa chọn đó **không mâu
thuẫn với bằng chứng nào** trong báo cáo này.

```text
EVIDENCE_FOR_RECOMMENDATION=
  36 configurations x 25 queries = 900 measured Phase 4 executions;
  collapsed video rank on 9 Round 1 operator selections, of which 6 carry an
  order constraint; neutral better on 5 of 6, worse on 1 (q16, trake);
  neutral keeps top5 = 6/9 versus 2/9 (linear) and 3/9 (quadratic);
  linear and quadratic drive 11.7% to 18.8% of hypotheses to exactly 0.0;
  q7 runtime evidence: operator video rank 1 (neutral) versus rank 44 (linear);
  bound never truncated in any of the 900 runs.

LIMITATIONS=
  no BTC ground truth, metric is an operator selection;
  effective n = 6 for order_weight, n = 1 for the trake counter-signal;
  beam_width and max_frames_per_step are rank-indistinguishable under neutral,
  so their choice rests on preserving Phase 5 alternatives, which cannot be
  measured until Phase 5 exists;
  a floored order weight is not in the authorised sweep and was not measured.
```

## 9. Quyết định thuộc về người

`T4.7` dừng ở đây. Người chọn đúng một trong:

```text
APPROVE_RECOMMENDATION
APPROVE_CUSTOM beam_width=<1|2|4|8> max_frames_per_step=<1|2|4> order_weight=<neutral|linear|quadratic>
RETAIN_STRUCTURAL_MINIMUM
BLOCK_PHASE4
```

Cho tới lúc đó `PHASE4_STATUS=AWAITING_HUMAN_DECISION` và không giá trị nào được
ghi vào code như default sản xuất.
