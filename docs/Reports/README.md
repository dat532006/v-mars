# docs/Reports — chỉ dẫn đọc

File này **không mang một con số nào**. Nó chỉ nói: câu hỏi X → mở file Y. Nếu
một con số/luật/trạng thái xuất hiện ở hai nơi khác nhau trong thư mục này, đó
là lỗi — báo lại để gộp về một chủ sở hữu.

## Cấu trúc thư mục

Báo cáo được xếp theo **giai đoạn của dự án**, không theo chủ đề:

| Thư mục | Chứa gì | Chỉ mục |
|---|---|---|
| [`Round1/`](Round1/) | Toàn bộ báo cáo **thời Round 1 / trước Search V2**: kế hoạch sơ tuyển, Lane A/B, OCR T3.2, CLI/UI, eval BTC, chẩn đoán B3/B5/B7, báo cáo tuần V-MARS. Giữ lại để truy vết lịch sử. | [Round1/README.md](Round1/README.md) |
| [`Phase0/`](Phase0/) | Search V2 **Phase 0A/0B**: audit hiện trạng, quyết định CURRENT → TARGET, baseline exact-current và performance lock. | [Phase0/README.md](Phase0/README.md) |
| [`Phase1/`](Phase1/) | Search V2 **Phase 1A/1B/1C**: semantic structurer, fixtures, intent mapping. | [Phase1/README.md](Phase1/README.md) |
| [`Phase2/`](Phase2/) | Search V2 **Phase 2A/2B**: per-clue retrieval, runtime, promotion, remediation, semantic replay và đo hiệu năng. | [Phase2/README.md](Phase2/README.md) |

Mỗi thư mục phase chia tiếp làm ba loại:

- **`Implement/`** — báo cáo triển khai, báo cáo thực thi, báo cáo đo đạc
  (measurement execution), authority/lock, trạng thái triển khai đã hoàn tất.
- **`Review/`** — independent review, audit, human review, xác minh evidence,
  promotion review, PASS review.
- **`Fix/`** — remediation, chẩn đoán, điều tra sự cố, corrective implementation,
  sửa sau thất bại, vá regression.

Khi một tài liệu vừa là "implementation" vừa là "remediation" thì nó nằm ở
**`Fix/`** — mục đích của nó là sửa chữa, không phải triển khai mới.

Thư mục con nào chưa có báo cáo thì giữ một file `.gitkeep` để cấu trúc luôn đủ ba loại.

## Báo cáo cấp dự án (không thuộc phase nào)

Đây là các báo cáo về **kho mã và quy trình**, không phải về Search V2:

| Ngày | Báo cáo | Nội dung |
|---|---|---|
| 2026-08-27 | [`AIC_PushSafe_Worktree_Cleanup_2026-08-27.md`](AIC_PushSafe_Worktree_Cleanup_2026-08-27.md) | Dọn worktree an toàn, bảo toàn code lên remote, snapshot 10 vùng dữ liệu được bảo vệ. Kết quả PARTIAL. |
| 2026-08-27 | [`AIC_Canonical_Main_Consolidation_2026-08-27.md`](AIC_Canonical_Main_Consolidation_2026-08-27.md) | Gộp về một nhánh phát triển duy nhất (`develop`), chuyển primary checkout, và chính lần sắp xếp thư mục này. |

Chính sách nhánh hiện hành: [`docs/Plans/AIC_Canonical_Development_Branch_Policy_2026-08-27.md`](../Plans/AIC_Canonical_Development_Branch_Policy_2026-08-27.md).

## Muốn biết…

| Câu hỏi | Mở file |
|---|---|
| **Luật cuộc thi, công thức chấm điểm, lịch 3 đợt, định dạng nộp** | [`docs/Competition/aic2026_official_rules_digest.md`](../Competition/aic2026_official_rules_digest.md) — chủ sở hữu duy nhất của mọi luật |
| **Bắt đầu một phiên mới, chưa biết gì** | [`docs/Plans/Current/00_START_HERE.md`](../Plans/Current/00_START_HERE.md) — đọc trước, đừng đọc hết report lịch sử |
| **Trạng thái Search V2 đang ở đâu, việc gì đang mở** | [`docs/Plans/Current/CURRENT_WORKING_STATE.md`](../Plans/Current/CURRENT_WORKING_STATE.md) — bản ngắn, nguồn sự thật cho trạng thái hiện tại. Chi tiết lịch sử ở [`docs/Plans/AIC_SearchV2_Working_State.md`](../Plans/AIC_SearchV2_Working_State.md) |
| **Latency/RAM có chặn promotion không** | [`docs/Plans/Current/AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md`](../Plans/Current/AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md) — chủ sở hữu duy nhất của câu trả lời. Trần 2812 ms và 4891 MiB đã **RETIRED** |
| **Bốn bộ query lịch sử (`R1_OLD/R2_OLD/R3_OLD/R1_NEW`)** | [`docs/Competition/btc_queries_2025/`](../Competition/btc_queries_2025/) và [`docs/Competition/btc_queries_2026/R1_NEW.txt`](../Competition/btc_queries_2026/R1_NEW.txt) — **không** nằm trong `docs/Reports/` |
| **Kết quả đo hiệu năng mới nhất và người review nó nói gì** | [`Phase2/Implement/AIC_SearchV2_Phase2B_PostRemediation_Performance_Remeasurement_2026-08-27.md`](Phase2/Implement/AIC_SearchV2_Phase2B_PostRemediation_Performance_Remeasurement_2026-08-27.md) rồi tới [`Phase2/Review/AIC_SearchV2_Phase2B_PostRemediation_Performance_Evidence_Independent_Review_2026-08-27.md`](Phase2/Review/AIC_SearchV2_Phase2B_PostRemediation_Performance_Evidence_Independent_Review_2026-08-27.md) |
| **Máy nào dùng được, ai giữ máy nào, SSD/GPU đội có gì** | [`Round1/TRANG_THAI_DOI.md`](Round1/TRANG_THAI_DOI.md) |
| **Sắp thi tối nay — quy trình vận hành máy** | [`Round1/AIC_Operator_Runbook.md`](Round1/AIC_Operator_Runbook.md) |
| **Muốn trích một con số điểm (0.4880/0.5040/0.5240/…)** | [`Round1/BTC_Real_88_Eval_Final_Report.md`](Round1/BTC_Real_88_Eval_Final_Report.md) **§10** trước — mọi con số điểm trong repo đều truy được phả hệ GT ở đó. Đừng trích số từ file khác mà không kiểm lại ở đây |
| **Cách viết query Q&A/TRAKE** | [`Round1/HuongDanViet30Query.md`](Round1/HuongDanViet30Query.md) |
| **Vì sao một việc chưa làm được (blocker)** | [`Round1/Problem.md`](Round1/Problem.md) — sổ append-only |
| **Thư định gửi BTC** | [`Round1/btc_email_questions_2026-08-09.md`](Round1/btc_email_questions_2026-08-09.md) — chưa gửi |
| **Kế hoạch/báo cáo đã thực thi xong, claim đã bị bác bỏ** | [`Round1/_archive/`](Round1/_archive/) — **không phải nguồn sự thật cho bất kỳ con số nào**, chỉ để truy vết lịch sử |

## Quy tắc của thư mục này

1. Mỗi sự thật (luật, số đo, trạng thái máy) có **đúng một chủ sở hữu**. File
   khác chỉ được nhắc tới nó bằng 1 câu + link, không lặp lại giá trị.
2. Di chuyển file luôn bằng `git mv` (không xoá rồi tạo lại), để giữ lịch sử.
   Nội dung bên trong báo cáo **không sửa** — đính chính luôn được **thêm vào**,
   không viết đè. Báo cáo cũ là bằng chứng lịch sử; nếu nó đã bị một báo cáo mới
   bác bỏ thì ghi điều đó ở đây hoặc ở README của phase, không sửa thân bài.
3. Số liệu đo được (điểm, khoảng cách keyframe, coverage…) luôn ghi kèm quần
   thể đo (bao nhiêu điểm dữ liệu, đo bằng lệnh gì) — không ghi số trần trụi.
4. Các báo cáo cũ trỏ lẫn nhau bằng đường dẫn `docs/Reports/<tên file>` thời
   trước khi sắp xếp. Những liên kết đó **không được sửa** theo quy tắc 2. Vì mọi
   báo cáo đều **giữ nguyên tên file** khi chuyển, tìm theo tên file vẫn ra đúng
   tài liệu.
