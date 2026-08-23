# docs/Reports — chỉ dẫn đọc

File này **không mang một con số nào**. Nó chỉ nói: câu hỏi X → mở file Y. Nếu
một con số/luật/trạng thái xuất hiện ở hai nơi khác nhau trong thư mục này, đó
là lỗi — báo lại để gộp về một chủ sở hữu.

## Muốn biết…

| Câu hỏi | Mở file |
|---|---|
| **Luật cuộc thi, công thức chấm điểm, lịch 3 đợt, định dạng nộp** | [`docs/Competition/aic2026_official_rules_digest.md`](../Competition/aic2026_official_rules_digest.md) — chủ sở hữu duy nhất của mọi luật |
| **Máy nào dùng được, ai giữ máy nào, SSD/GPU đội có gì** | [`TRANG_THAI_DOI.md`](TRANG_THAI_DOI.md) |
| **Sắp thi tối nay — quy trình vận hành máy** | [`AIC_Operator_Runbook.md`](AIC_Operator_Runbook.md) |
| **Muốn trích một con số điểm (0.4880/0.5040/0.5240/…)** | [`BTC_Real_88_Eval_Final_Report.md`](BTC_Real_88_Eval_Final_Report.md) **§10** trước — mọi con số điểm trong repo đều truy được phả hệ GT ở đó. Đừng trích số từ file khác mà không kiểm lại ở đây |
| **Cách viết query Q&A/TRAKE** | [`HuongDanViet30Query.md`](HuongDanViet30Query.md) |
| **Việc gì đang mở, thứ tự làm, ngân sách thuê máy** | [`KeHoach_SoTuyen.md`](KeHoach_SoTuyen.md) |
| **Làn B đã vá findings trước T3.2 tới đâu, GO hay NO-GO** | [`AIC_LaneB_PreT32_Remediation_2026-08-23.md`](AIC_LaneB_PreT32_Remediation_2026-08-23.md) — chủ sở hữu của trạng thái vá **và** của hợp đồng byte-equality 18 câu giao cho Làn A |
| **Vì sao cổng A2 chỉ bắt được một trong hai chuỗi** | [`AIC_OCR_A2_Amendment_2026-08-23.md`](AIC_OCR_A2_Amendment_2026-08-23.md) |
| **Provenance producer OCR / GPU thật / model dịch** | [`AIC_LaneB_Provenance_Addenda_2026-08-23.md`](AIC_LaneB_Provenance_Addenda_2026-08-23.md) — gồm cả những mục `UNKNOWN` không recover được |
| **Vì sao một việc chưa làm được (blocker)** | [`Problem.md`](Problem.md) — sổ append-only |
| **Thư định gửi BTC** | [`btc_email_questions_2026-08-09.md`](btc_email_questions_2026-08-09.md) — chưa gửi |
| **Báo cáo tuần Phase 1 (trước khi có AIC), OCR W2** | [`phase1/`](phase1/) |
| **Kế hoạch/báo cáo đã thực thi xong, claim đã bị bác bỏ** | [`_archive/`](_archive/) — **không phải nguồn sự thật cho bất kỳ con số nào**, chỉ để truy vết lịch sử |

## Quy tắc của thư mục này

1. Mỗi sự thật (luật, số đo, trạng thái máy) có **đúng một chủ sở hữu**. File
   khác chỉ được nhắc tới nó bằng 1 câu + link, không lặp lại giá trị.
2. File đã thực thi xong hoặc đã bị một báo cáo mới bác bỏ → chuyển vào
   `_archive/` bằng `git mv` (không xoá). Nội dung bên trong **không sửa** —
   đính chính luôn được **thêm vào**, không viết đè.
3. Số liệu đo được (điểm, khoảng cách keyframe, coverage…) luôn ghi kèm quần
   thể đo (bao nhiêu điểm dữ liệu, đo bằng lệnh gì) — không ghi số trần trụi.
