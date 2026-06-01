# Contract: W2 OCR Final Clean & Cascade Accuracy Boost

## 1. Checklist Plan
- [x] Sửa `docs/Evaluation/experiment_log.md`: Đổi `UNBLOCKED` thành `CONDITIONAL`.
- [x] Tách file `pipelines/ocr_utils.py` (>200 dòng): Chuyển `process_cascade_batch`, `batch_recognize`, `needs_vietocr` sang `pipelines/ocr_cascade.py` `[NEW]`.
- [x] Áp dụng Đề xuất A: Sửa `needs_vietocr` bỏ threshold `0.95` và dùng regex thuần Latin để giữ kết quả PaddleOCR cho từ tiếng Anh/số.
- [x] Thử nghiệm Đề xuất C: Viết hàm `merge_boxes` gộp các từ cùng dòng theo tọa độ y trước khi nhận diện.
- [x] Chạy `ruff check pipelines/ --fix` dọn dẹp linting (I001, W293) ở `ocr_engine.py` `[MODIFY]` và `ocr_utils.py` `[MODIFY]`.
- [x] Đánh giá CER lại: chạy batch 15 videos, sau đó eval CER với `eval_ocr_cer.py`. Cập nhật ground truth `video_002_f0025` và thêm 1 mẫu QA cho đủ 20 `[MODIFY]`.
- [x] Nén kết quả thành `OCRV2.zip`.

## 2. Risk Assessment
- Việc gộp Box (Đề xuất C) có thể gây tác dụng phụ nếu 2 từ ở xa nhau hoặc khác font bị gộp chung. Phương pháp: chỉ gộp khi chênh lệch tọa độ y nhỏ (cùng dòng) và khoảng cách x không quá xa. Nếu làm giảm CER, sẽ rollback logic merge box.
- Việc tách file sang `ocr_cascade.py` không thay đổi logic nhưng yêu cầu import đúng để module `ocr_engine.py` chạy không bị crash.

## 3. Pseudo-code
- **needs_vietocr (mới)**:
  ```python
  import re
  _LATIN_NUM = re.compile(r'^[a-zA-Z0-9\s\.,\-\!\?]+$')

  def needs_vietocr(paddle_text, conf):
      if paddle_text and _LATIN_NUM.match(paddle_text):
          return False
      return True
  ```
- **merge_boxes**:
  ```python
  def merge_boxes(boxes_and_texts):
      # Sort theo y_min
      # Gộp các box có khoảng cách y < thresh và x cách nhau < thresh
      # ...
  ```

## 4. Dependencies
- Module yêu cầu: Cài đặt đúng đường dẫn của backend, PaddleOCR, VietOCR đã có sẵn.
- Cần file dataset `ocr_ground_truth.jsonl` hiện có.
