# Round 1 — kho báo cáo lịch sử

Đây là **báo cáo thời Round 1 và trước Search V2**. Chúng có trước cấu trúc phase
chuẩn (`Phase0/`, `Phase1/`, `Phase2/`) và được giữ lại **để truy vết lịch sử**.

Đọc chúng như bằng chứng của thời điểm viết, không phải như mô tả hệ thống hiện
tại. Việc phát triển hiện nay đi theo các báo cáo Phase 0 trở đi và
[`docs/Plans/AIC_SearchV2_Working_State.md`](../../Plans/AIC_SearchV2_Working_State.md).

Nhiều claim ở đây đã bị các báo cáo Search V2 về sau bổ sung hoặc bác bỏ — đáng
chú ý nhất là bản audit
[`Phase0/Review/AIC_Current_Architecture_PostT32_Audit_2026-08-24.md`](../Phase0/Review/AIC_Current_Architecture_PostT32_Audit_2026-08-24.md),
kết luận rằng HEAD lúc đó là kiến trúc **pre-T3.2** chứ không phải runtime
post-T3.2. Nội dung các báo cáo dưới đây **không bị sửa** để khớp với kết luận
mới; đính chính nằm ở báo cáo mới, không viết đè lên báo cáo cũ.

## Chỉ mục theo thời gian

Ngày có dấu `~` là **ngày file được thêm vào repo** (tên file không mang ngày),
không nhất thiết là ngày viết nội dung.

| Ngày | Báo cáo |
|---|---|
| ~2026-08-04 | [Problem.md](Problem.md) — sổ append-only các việc chưa sửa được bằng kỹ thuật hiện tại |
| 2026-08-09 | [btc_email_questions_2026-08-09.md](btc_email_questions_2026-08-09.md) — thư hỏi BTC (chưa gửi) |
| ~2026-08-10 | [AIC_Operator_Runbook.md](AIC_Operator_Runbook.md) — sổ tay vận hành đêm thi trên máy 32 GB |
| ~2026-08-10 | [HuongDanViet30Query.md](HuongDanViet30Query.md) — hướng dẫn viết query Q&A + TRAKE |
| ~2026-08-12 | [BTC_Real_88_Eval_Final_Report.md](BTC_Real_88_Eval_Final_Report.md) — chủ sở hữu phả hệ GT của mọi con số điểm |
| ~2026-08-12 | [KeHoach_SoTuyen.md](KeHoach_SoTuyen.md) — lịch, ngân sách, backlog mở |
| ~2026-08-12 | [Plan32GB_5Tasks_Final_Report.md](Plan32GB_5Tasks_Final_Report.md) |
| ~2026-08-12 | [Prequal_21Aug_Readiness_Final_Report.md](Prequal_21Aug_Readiness_Final_Report.md) |
| ~2026-08-12 | [TRANG_THAI_DOI.md](TRANG_THAI_DOI.md) — máy, người, thiết bị |
| ~2026-08-12 | [latency-o-th-n-o-delightful-codd.md](latency-o-th-n-o-delightful-codd.md) — plan thực thi 5 việc trên máy 32 GB |
| ~2026-08-13 | [B3_r1q18_stage1_diagnosis.md](B3_r1q18_stage1_diagnosis.md) — vì sao stage 1 đánh mất `r1q18` |
| ~2026-08-13 | [B5_latency_1p9x_diagnosis.md](B5_latency_1p9x_diagnosis.md) — vì sao đường service nóng chậm 1,9× so với runbook |
| ~2026-08-13 | [B7_Blind_GT_Protocol.md](B7_Blind_GT_Protocol.md) — thiên lệch của GT và giao thức annotate mù |
| 2026-08-14 | [KeHoach_14_16_8_2026.md](KeHoach_14_16_8_2026.md) |
| ~2026-08-14 | [Plan32GB_5Tasks_Working_State.md](Plan32GB_5Tasks_Working_State.md) — working state phiên máy 32 GB (B3 → B7 → B5 → B4) |
| 2026-08-16 | [btc_questions_2026-08-16.md](btc_questions_2026-08-16.md) — câu hỏi BTC buổi tập huấn |
| 2026-08-17→21 | [Brief_May32GB_17_21_8_2026.md](Brief_May32GB_17_21_8_2026.md) |
| 2026-08-18 | [18-8-24GB.md](18-8-24GB.md) — việc máy 24 GB + RTX 5060, máy dựng dense corpus |
| 2026-08-18 | [18-8-32GB.md](18-8-32GB.md) — việc máy 32 GB, máy fallback/đo fusion/nộp bài |
| 2026-08-18 | [CLI_Pinned_Human_Review_Investigation_2026-08-18.md](CLI_Pinned_Human_Review_Investigation_2026-08-18.md) |
| 2026-08-18 | [CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md](CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md) |
| 2026-08-18 | [Densify_1fps_Analysis_18_8_2026.md](Densify_1fps_Analysis_18_8_2026.md) — có nên trích lại frame ở 1 fps |
| 2026-08-18 | [Round1_Baseline_Final_Rehearsal_2026-08-18.md](Round1_Baseline_Final_Rehearsal_2026-08-18.md) |
| ~2026-08-19 | [CURRENT_SYSTEM_ARCHITECTURE.md](CURRENT_SYSTEM_ARCHITECTURE.md) — ảnh chụp kiến trúc thời Round 1 |
| 2026-08-20 | [AIC_UI_CLI_Round1_Operational_Audit_2026-08-20.md](AIC_UI_CLI_Round1_Operational_Audit_2026-08-20.md) — audit vận hành UI ↔ CLI trước vòng thi; chốt `PRIMARY = CLI`, `FALLBACK = UI /aic` |
| 2026-08-21 | [21-8-24GB_OCR_Rerank_Density.md](21-8-24GB_OCR_Rerank_Density.md) |
| 2026-08-21 | [21-8-Dense1s_ChayLai_24GB.md](21-8-Dense1s_ChayLai_24GB.md) |
| 2026-08-21 | [AIC_BTC_Round1_Postmortem_2026-08-21.md](AIC_BTC_Round1_Postmortem_2026-08-21.md) — nghiệm thu sau đêm thi thật; verdict `ROOT CAUSES PARTIALLY IDENTIFIED`, chưa lên được `READY FOR SEARCH IMPROVEMENT` vì thiếu ground truth per-query |
| 2026-08-21 | [AIC_BTC_Round1_Query_Forensics_2026-08-21.csv](AIC_BTC_Round1_Query_Forensics_2026-08-21.csv) — phụ lục dữ liệu 25 câu của postmortem (1 dòng/query) |
| 2026-08-21 | [AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json](AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json) — bộ case hồi quy rút từ đêm thi. `ground_truth_available: false` — **không** dùng làm oracle |
| 2026-08-21 | [AIC_CLI_E2E_Acceptance_2026-08-21.md](AIC_CLI_E2E_Acceptance_2026-08-21.md) — nghiệm thu tuyến CLI trên gói thử nghiệm 24 câu; 0,8 điểm tăng đo vòng soi bằng mắt, không đo năng lực truy vấn |
| 2026-08-21 | [AIC_Cleanup_PrePinnedUI_2026-08-21.md](AIC_Cleanup_PrePinnedUI_2026-08-21.md) |
| 2026-08-21 | [AIC_UI_Only_EndToEnd_Implementation_2026-08-21.md](AIC_UI_Only_EndToEnd_Implementation_2026-08-21.md) |
| 2026-08-21 | [BanGiao_SauThuNghiem_21_8_2026.md](BanGiao_SauThuNghiem_21_8_2026.md) |
| 2026-08-21 | [SoiMat_24Cau_Dem_21_8_2026.md](SoiMat_24Cau_Dem_21_8_2026.md) — sổ tay người duyệt đêm thi |
| 2026-08-22 | [AIC_LaneA_32GB_Implementation_2026-08-22.md](AIC_LaneA_32GB_Implementation_2026-08-22.md) |
| ~2026-08-22 | [Dot1fix.md](Dot1fix.md) — xác minh toàn bộ báo cáo lỗi Đợt 1 |
| ~2026-08-22 | [PlanSauDot1.md](PlanSauDot1.md) — kế hoạch vá sau Đợt 1, hai làn song song |
| 2026-08-23 | [AIC_LaneA_PreT32_Remediation_2026-08-23.md](AIC_LaneA_PreT32_Remediation_2026-08-23.md) |
| 2026-08-23 | [AIC_LaneA_PreT32_Review_Fixes_2026-08-23.md](AIC_LaneA_PreT32_Review_Fixes_2026-08-23.md) — bản đối xứng Làn A của `AIC_LaneB_PreT32_Review_Fixes`; kết luận `ACCEPTANCE GATE INCOMPLETE — BLOCKING DESIGN DECISION` |
| 2026-08-23 | [AIC_LaneB_24GB_Implementation_2026-08-23.md](AIC_LaneB_24GB_Implementation_2026-08-23.md) |
| 2026-08-23 | [AIC_LaneB_PreT32_Remediation_2026-08-23.md](AIC_LaneB_PreT32_Remediation_2026-08-23.md) — chủ sở hữu trạng thái vá và hợp đồng byte-equality 18 câu giao cho Làn A |
| 2026-08-23 | [AIC_LaneB_PreT32_Review_Fixes_2026-08-23.md](AIC_LaneB_PreT32_Review_Fixes_2026-08-23.md) |
| 2026-08-23 | [AIC_LaneB_Provenance_Addenda_2026-08-23.md](AIC_LaneB_Provenance_Addenda_2026-08-23.md) — gồm cả các mục `UNKNOWN` không recover được |
| 2026-08-23 | [AIC_OCR_A2_Amendment_2026-08-23.md](AIC_OCR_A2_Amendment_2026-08-23.md) — vì sao cổng A2 chỉ bắt được một trong hai chuỗi |
| 2026-08-23 | [AIC_PostLaneAB_RemainingPlan_Implementation_2026-08-23.md](AIC_PostLaneAB_RemainingPlan_Implementation_2026-08-23.md) |
| 2026-08-24 | [AIC_OCR_Gate_R3_Operator_History_2026-08-24.md](AIC_OCR_Gate_R3_Operator_History_2026-08-24.md) |
| 2026-08-24 | [AIC_PostLaneAB_PR65_Reaudit_2026-08-24.md](AIC_PostLaneAB_PR65_Reaudit_2026-08-24.md) |
| 2026-08-24 | [AIC_PostLaneAB_PR65_R2_Packet_Reaudit_2026-08-24.md](AIC_PostLaneAB_PR65_R2_Packet_Reaudit_2026-08-24.md) |
| 2026-08-24 | [AIC_T32_OCR_Experimental_Implementation_2026-08-24.md](AIC_T32_OCR_Experimental_Implementation_2026-08-24.md) |
| 2026-08-24 | [AIC_T32_OCR_P0_Remediation_2026-08-24.md](AIC_T32_OCR_P0_Remediation_2026-08-24.md) |

## Thư mục con

| Thư mục | Nội dung |
|---|---|
| [`phase1/`](phase1/) | Báo cáo tuần V-MARS Phase 1 Foundation (W1→W4) và hai báo cáo tối ưu OCR W2. Đây là "Phase 1" của **V-MARS**, không liên quan tới Search V2 Phase 1. |
| [`_archive/`](_archive/) | Kế hoạch/báo cáo đã thực thi xong hoặc claim đã bị bác bỏ. **Không phải nguồn sự thật cho bất kỳ con số nào.** Xem [`_archive/README.md`](_archive/README.md). |

## Cảnh báo khi trích số

Dự án này từng dính overclaim. Trước khi trích bất kỳ con số điểm nào từ thư mục
Round1, kiểm lại ở [`BTC_Real_88_Eval_Final_Report.md`](BTC_Real_88_Eval_Final_Report.md)
**§10** — nơi giữ phả hệ GT của mọi con số điểm trong repo.

Các báo cáo ở đây trỏ lẫn nhau bằng đường dẫn `docs/Reports/<tên file>` của thời
trước khi sắp xếp. Những liên kết đó cố tình **không bị sửa**, vì thân bài báo cáo
lịch sử là bất biến. Mọi file đều giữ nguyên tên khi chuyển, nên tìm theo tên file
vẫn ra đúng tài liệu.
