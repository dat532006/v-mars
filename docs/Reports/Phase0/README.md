# Search V2 — Phase 0

Phase 0 là phần **chốt hiện trạng** trước khi viết bất kỳ dòng code Search V2
nào: audit kiến trúc đang chạy, quyết định CURRENT → TARGET, và đo baseline
exact-current để làm trần (ceiling) cho các phase sau.

Mọi con số latency/RSS mà Phase 2 đối chiếu đều truy về baseline Phase 0B ở đây.

## Thứ tự đọc

| # | Ngày | Loại | Báo cáo | Trạng thái báo cáo tự tuyên bố |
|---:|---|---|---|---|
| 1 | 2026-08-24 | Review | [AIC R2/R3 Research & Architecture Report v1.1](Review/AIC_R2_R3_Research_Architecture_Report_v1.1_2026-08-24.md) | `APPROVE WITH MATERIAL AMENDMENTS` đối với report v1.0. Là **architecture proposal**, không phải implementation plan và không phải phê duyệt promotion |
| 2 | 2026-08-24 | Review | [AIC Current Architecture Post-T3.2 Audit](Review/AIC_Current_Architecture_PostT32_Audit_2026-08-24.md) | Audit/plan, không phải phê duyệt triển khai. Verdict: CURRENT tại checkout là kiến trúc **pre-T3.2** có seam chuẩn bị OCR, **không** phải runtime post-T3.2 |
| 3 | 2026-08-24 | Review | [AIC Search V2 — CURRENT → TARGET Gap](Review/AIC_SearchV2_Current_Target_Gap_2026-08-24.md) | Quyết định target/gap cho human review. Verdict v1.1: **ACCEPT AS BACKBONE, MODIFY BEFORE FINAL TARGET** |
| 4 | 2026-08-24 | Review | [Search V2 Implementation Plan — Independent Pre-Implementation Review](Review/AIC_SearchV2_Implementation_Plan_Independent_Review_2026-08-24.md) | `PLAN NEEDS REVISION — DO NOT IMPLEMENT YET`. Đây là nguồn gốc của [`docs/Plans/AIC_SearchV2_Implementation_Plan_REVIEWED_2026-08-24.md`](../../Plans/AIC_SearchV2_Implementation_Plan_REVIEWED_2026-08-24.md) |
| 5 | 2026-08-25 | Implement | [Phase 0B Exact-Current Baseline](Implement/AIC_SearchV2_Phase0B_Exact_Current_Baseline_2026-08-25.md) | Verdict đo: `COMPLETE_AND_REPRODUCIBLE`. Authority: `HUMAN_REVIEWED_AUTHORITY_CANDIDATE`, **chưa** human-lock tại thời điểm viết |

`Fix/` trống — Phase 0 không phát sinh remediation nào.

Mục **1** và **4** được đưa vào chỉ mục ngày 2026-08-27 (trước đó là file
untracked ở gốc `docs/Reports/`). Chúng có trước Phase 0A/0B về thời gian nhưng
thuộc cùng một việc: chốt hiện trạng và chốt target trước khi viết code Search V2.

## Lưu ý

- Mục **1** phân tích bốn bộ query lịch sử `R1_OLD/R2_OLD/R3_OLD/R1_NEW`. Ba bộ
  `OLD` nằm ở [`docs/Competition/btc_queries_2025/`](../../Competition/btc_queries_2025/),
  bộ current-year nằm ở [`docs/Competition/btc_queries_2026/R1_NEW.txt`](../../Competition/btc_queries_2026/R1_NEW.txt).
  Con số "tối đa 111 query unique" chỉ kiểm lại được khi đọc đúng bốn file đó.
- Mục **2** giữ chữ "PostT32" trong tên file theo deliverable được yêu cầu, nhưng
  chính báo cáo kết luận rằng HEAD được audit là **pre-T3.2**. Đừng suy ra trạng
  thái T3.2 từ tên file.
- Mục **5** là measurement-only trên legacy path; nó **không** bật Search V2
  runtime wiring, OCR hay ASR.
- Việc human-lock trần Phase 0B nằm ở
  [`docs/Plans/AIC_SearchV2_Phase0B_Authority_Lock_2026-08-25.md`](../../Plans/AIC_SearchV2_Phase0B_Authority_Lock_2026-08-25.md),
  không nằm trong thư mục này.
