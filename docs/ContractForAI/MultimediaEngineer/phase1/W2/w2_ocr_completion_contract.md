# 📄 CONTRACT FOR AI: HOÀN THIỆN VIETNAMESE OCR (M03) - PHẦN CÒN LẠI

> **Role:** Multimedia Engineer
> **Phase:** 1 | **Week:** 2
> **Task:** 2.1A, 2.1C, 2.1D (Completion)

---

## 1. 📋 Checklist Plan (Danh sách việc làm)

1. **[x] [MODIFY] `pipelines/run_ocr.py`**:
   - [x] Tích hợp logic **Crop Image**: Dùng `cv2` (hoặc `numpy` + `PIL`) để trích xuất ảnh dựa trên tọa độ 4 điểm (polygon/bbox) trả về từ `paddle_det`.
   - [x] Nối **VietOCR**: Feed ảnh đã crop vào `viet_rec.predict(img)` để lấy text và confidence thực tế thay vì dùng "Mock Text Tiếng Việt".
   - [x] **Sửa Timestamp**: Parse `timestamp` từ filename thực tế (ví dụ: `frame_0000_3.871s.jpg` -> `3.871`s).
   - [x] **Tối ưu hóa**: Bỏ qua (skip) các frame không có text (PaddleOCR không detect được bbox nào) để giảm dung lượng file JSON và tăng tốc.
   - [x] **Xử lý lỗi**: Ghi các lỗi phát sinh (nếu có) vào `data/ocr/ocr_errors.jsonl` theo yêu cầu Task 2.1C.
2. **[x] [EXECUTE] Chạy Data Thật**:
   - [x] Chạy pipeline đã sửa (với `--overwrite` nếu cần) để sinh ra `sample_v001_ocr_sample.json` và JSON của các video với data thật (Real OCR).
3. **[x] [MODIFY] `docs/Evaluation/experiment_log.md`**:
   - [x] Chọn ra 20 frames có chứa văn bản từ tập kết quả.
   - [x] Đánh giá chất lượng thực tế (QA) với các nhãn `pass|partial|fail` và điền báo cáo vào sổ nhật ký thí nghiệm.

---

## 2. ⚠️ Risk Assessment (Bản đánh giá rủi ro)

| Rủi ro tiềm ẩn | Mức độ | Đánh giá & Cách giải quyết |
|---|---|---|
| **Cắt ảnh sai (Out of Bounds / Tứ giác lệch)** | High | PaddleOCR trả về tọa độ 4 góc của đa giác, có thể chéo hoặc vượt viền ảnh. → **Giải quyết:** Tìm bounding box chữ nhật (min x, min y, max x, max y) bao trọn 4 điểm và dùng hàm `clip` để không vượt quá chiều rộng/cao của ảnh gốc. |
| **Crash do thiếu thư viện** | Medium | Cần `opencv-python` (`cv2`) hoặc `Pillow` để xử lý ảnh. → **Giải quyết:** Kiểm tra thư viện trong script, nếu chưa có sẽ thông báo để cài bổ sung vào `requirements.txt`. |
| **Frame không có chữ** | Low | Frame vắng chữ sẽ trả mảng rỗng. → **Giải quyết:** Bỏ qua (skip) hoặc không ghi object vào mảng nếu PaddleOCR không tìm thấy bounding box. |

---

## 3. 💻 Code Mô phỏng (Skeleton / Pseudo-code)

**Cập nhật `run_ocr.py`:**
```python
import cv2
import numpy as np
from PIL import Image

# Đọc ảnh gốc một lần cho mỗi frame
img = cv2.imread(frame_path)
if img is None:
    continue

# PaddleOCR detect
result = paddle_det.ocr(frame_path, det=True, rec=False)
boxes = result[0] if result and len(result) > 0 else []

for box in boxes:
    # box có dạng [[x1, y1], [x2, y2], [x3, y3], [x4, y4]]
    # Tìm bounding box chữ nhật đơn giản
    box_pts = np.array(box).astype(int)
    x_min, y_min = np.min(box_pts, axis=0)
    x_max, y_max = np.max(box_pts, axis=0)
    
    # Clip tránh lỗi out of bounds
    x_min, y_min = max(0, x_min), max(0, y_min)
    x_max, y_max = min(img.shape[1], x_max), min(img.shape[0], y_max)
    
    # Crop ảnh
    cropped_img_cv2 = img[y_min:y_max, x_min:x_max]
    if cropped_img_cv2.size == 0:
         continue
         
    # Convert cv2 sang PIL để feed cho VietOCR
    cropped_img_pil = Image.fromarray(cv2.cvtColor(cropped_img_cv2, cv2.COLOR_BGR2RGB))
    
    # Recognize Tiếng Việt
    text, conf = viet_rec.predict(cropped_img_pil)
    
    # ... phần normalization & JSON append giữ nguyên ...
```

---

## 4. 🔗 Dependencies (Yêu cầu đầu vào/đầu ra)

- Cần chạy code trên tập `data/frames/` thực sự đang có sẵn.
- Sau khi chạy xong, output thực sự (không mock) sẽ nằm ở `data/ocr/`.

---
*(Đã chạy data thật — chờ re-review sau fix blockers từ code review)*
