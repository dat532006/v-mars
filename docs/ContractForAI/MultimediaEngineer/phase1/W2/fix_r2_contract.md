# Hợp đồng sửa lỗi Re-review #2 (R2.1, R2.2, P2, P2.3)

## 1. Checklist Plan
- [MODIFY] `docs/Evaluation/experiment_log.md`: Cập nhật bảng QA trung thực 100% dựa trên dữ liệu `text_raw` thật từ artifact. Đánh giá lại nhãn Pass/Partial/Fail theo chuẩn `w2.md`. Tạm chuyển trạng thái thành **CONDITIONAL** (sau đó sẽ đổi thành **UNBLOCKED** nếu chạy smoke test pass và QA đạt >=80%).
- [MODIFY] `pipelines/_smoke_test_fts.py`: Thêm cấu hình UTF-8 cho `sys.stdout` và `sys.stderr` để tránh lỗi `UnicodeEncodeError` trên Windows.
- [MODIFY] `pipelines/_smoke_test_fts.py`: Nâng cấp assert ở phần cuối để kiểm tra xem có query trọng điểm nào bị 0 hit không, và log chi tiết.

## 2. Risk Assessment
- Không rủi ro tốn GPU vì không chạy lại model OCR.
- Không rủi ro ghi đè dữ liệu vì chỉ tiến hành đọc file JSON artifact hiện tại để làm QA.
- Việc sửa đổi file `_smoke_test_fts.py` rất an toàn, chỉ liên quan đến encoding console và validation test.

## 3. Mô phỏng Code
**Trong `pipelines/_smoke_test_fts.py`:**
```python
import sys
import os

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    pass
# ... (Phần còn lại giữ nguyên, nâng cấp logic assert)
# Tại hàm run_smoke_queries:
# Đếm số hit của từng query, nếu query nào 0 hit thì cảnh báo hoặc raise exception tuỳ theo mức độ.
```

**Trong `docs/Evaluation/experiment_log.md`:**
- Rút trích 20 frame thực tế có chứa OCR records (sẽ ưu tiên lấy các frame có tiếng Việt có dấu).
- Cột "Trích xuất Text" phải là chuỗi `text_raw` lấy trực tiếp từ data json không chỉnh sửa.

## 4. Dependencies
- Dữ liệu OCR tại `data/ocr/video_*_ocr.json` đã có sẵn.
- Cần sự xác nhận (Approve) của User để tiến hành fix và run smoke test.
