# Search V2 — Phase 1

Phase 1 dựng lớp **semantic structurer** của Search V2: Phase 1A (khung + input
contract fail-closed), Phase 1B (structure fixtures, source clue / constraint
slices), Phase 1C (capability intent mapping).

Thư mục này chỉ chứa **review độc lập** của Phase 1B và 1C. Báo cáo triển khai
Phase 1A/1B/1C không được viết thành file riêng trong `docs/Reports` — authority
packet và fixtures tương ứng nằm trong [`docs/Plans/`](../../Plans/).

## Thứ tự đọc

| # | Ngày | Loại | Báo cáo | Trạng thái báo cáo tự tuyên bố |
|---:|---|---|---|---|
| 1 | 2026-08-24 | Review | [Phase 1B Independent Implementation Review](Review/AIC_SearchV2_Phase1B_Independent_Review_2026-08-24.md) | Xác minh implementation. Các bảng gate đều PASS (frozen authority `35/35`, source clue slices/hashes `40/40`, constraint slices/hashes `22/22`, adversarial `49/49`). Báo cáo nói rõ nó **không** hồi tố authority re-review mà human đã bỏ qua, và **không** ghi `INDEPENDENT_AUTHORITY_REVIEW_ROUND4_PASS=true` |
| 2 | 2026-08-25 | Review | [Phase 1C Independent Implementation Review](Review/AIC_SearchV2_Phase1C_Independent_Review_2026-08-25.md) | `STATUS_MAPPING_ALL_PASS=true`; bảng theo capability (visual/multi_shot/temporal/ocr/asr/count/relation) đều PASS, riêng `ocr` PASS với đúng một false negative được cho phép (`P1C-U001`) |

`Implement/` và `Fix/` trống — không có báo cáo triển khai hay remediation riêng
cho Phase 1 trong thư mục này.

## Lưu ý

- Đừng đọc mục **1** như một dấu APPROVE cho authority. Nó chỉ xác minh
  implementation khớp fixtures đã đóng băng.
- Phase 2A dựng trực tiếp trên kết quả Phase 1C; xem [Phase2/README.md](../Phase2/README.md) mục 1.
