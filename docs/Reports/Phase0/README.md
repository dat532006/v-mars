# Search V2 — Phase 0

Phase 0 là phần **chốt hiện trạng** trước khi viết bất kỳ dòng code Search V2
nào: audit kiến trúc đang chạy, quyết định CURRENT → TARGET, và đo baseline
exact-current để làm trần (ceiling) cho các phase sau.

Mọi con số latency/RSS mà Phase 2 đối chiếu đều truy về baseline Phase 0B ở đây.

## Thứ tự đọc

| # | Ngày | Loại | Báo cáo | Trạng thái báo cáo tự tuyên bố |
|---:|---|---|---|---|
| 1 | 2026-08-24 | Review | [AIC Current Architecture Post-T3.2 Audit](Review/AIC_Current_Architecture_PostT32_Audit_2026-08-24.md) | Audit/plan, không phải phê duyệt triển khai. Verdict: CURRENT tại checkout là kiến trúc **pre-T3.2** có seam chuẩn bị OCR, **không** phải runtime post-T3.2 |
| 2 | 2026-08-24 | Review | [AIC Search V2 — CURRENT → TARGET Gap](Review/AIC_SearchV2_Current_Target_Gap_2026-08-24.md) | Quyết định target/gap cho human review. Verdict v1.1: **ACCEPT AS BACKBONE, MODIFY BEFORE FINAL TARGET** |
| 3 | 2026-08-25 | Implement | [Phase 0B Exact-Current Baseline](Implement/AIC_SearchV2_Phase0B_Exact_Current_Baseline_2026-08-25.md) | Verdict đo: `COMPLETE_AND_REPRODUCIBLE`. Authority: `HUMAN_REVIEWED_AUTHORITY_CANDIDATE`, **chưa** human-lock tại thời điểm viết |

`Fix/` trống — Phase 0 không phát sinh remediation nào.

## Lưu ý

- Mục **1** giữ chữ "PostT32" trong tên file theo deliverable được yêu cầu, nhưng
  chính báo cáo kết luận rằng HEAD được audit là **pre-T3.2**. Đừng suy ra trạng
  thái T3.2 từ tên file.
- Mục **3** là measurement-only trên legacy path; nó **không** bật Search V2
  runtime wiring, OCR hay ASR.
- Việc human-lock trần Phase 0B nằm ở
  [`docs/Plans/AIC_SearchV2_Phase0B_Authority_Lock_2026-08-25.md`](../../Plans/AIC_SearchV2_Phase0B_Authority_Lock_2026-08-25.md),
  không nằm trong thư mục này.
