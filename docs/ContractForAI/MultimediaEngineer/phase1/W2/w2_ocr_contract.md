# 📄 CONTRACT FOR AI: VIETNAMESE OCR TRÊN KEYFRAMES (M03)

> **Role:** Multimedia Engineer
> **Phase:** 1 | **Week:** 2
> **Task:** 2.1A.0, 2.1A, 2.1B, 2.1C, 2.1D

---

## 1. 📋 Checklist Plan (Danh sách việc làm)

1. **[NEW] `pipelines/run_ocr.py`**: Viết script pipeline để chạy OCR.
   - Hỗ trợ chế độ `--sample-only` để chạy 100 frames đầu tiên (đáp ứng Task 2.1A.0) phục vụ Handoff sớm.
   - Hỗ trợ cờ `--overwrite` (mặc định là false) để resume tiến trình OCR thay vì chạy lại từ đầu.
2. **[NEW] `backend/utils/text_normalization.py`**: Thêm hàm tiện ích phục vụ chuẩn hóa tiếng Việt (chuyển đổi Unicode NFC, lowercase, unaccent).
3. **[NEW] JSON Output & QA**:
   - Xuất dữ liệu `data/ocr/<video_id>_ocr.json` hoặc `data/ocr/sample_v001_ocr_sample.json`.
   - Lập báo cáo QA (độ chính xác >80%) ghi vào `docs/Evaluation/experiment_log.md`.

---

## 2. ⚠️ Risk Assessment (Bản đánh giá rủi ro)

| Rủi ro tiềm ẩn | Mức độ | Đánh giá & Cách giải quyết |
|---|---|---|
| **Cài đặt thư viện OCR** | High | `paddleocr` và `vietocr` chưa có trong `requirements.txt`. Đặc biệt do chạy GPU, cần cài đúng bản `paddlepaddle-gpu`. → **Giải quyết:** Sẽ xin phép bổ sung vào requirements và test cài đặt. |
| **Tốc độ OCR chậm** | Medium | Chạy OCR mất nhiều thời gian. → **Giải quyết:** Triển khai tính năng resume. Cung cấp file sample trước 100 frames cho các team khác phát triển song song. |
| **Sai lệch dấu tiếng Việt** | Medium | VietOCR thỉnh thoảng có thể bắt sai dấu. → **Giải quyết:** Lưu cả 3 định dạng văn bản (raw, normalized, unaccent) trong output JSON để search bù trừ. |
| **Data Corruption** | Low | Sửa file không mong muốn. → **Giải quyết:** Không ghi vào thư mục `data/raw/` hay `data/frames/`. Chỉ thao tác trên `data/ocr/`. |

---

## 3. 💻 Code Mô phỏng (Skeleton / Pseudo-code)

**Pipeline `run_ocr.py`:**
```python
from utils.text_normalization import normalize_vietnamese
from paddleocr import PaddleOCR
from vietocr.tool.predictor import Predictor

# Cấu hình GPU vì môi trường có GPU
paddle_ocr = PaddleOCR(use_angle_cls=False, lang='en', use_gpu=True)
viet_ocr = Predictor(config)

def process_frame(frame_path):
    # 1. PaddleOCR detect BBox
    boxes = paddle_ocr.ocr(frame_path, det=True, rec=False)
    
    ocr_results = []
    for box in boxes:
        # Crop frame theo box
        cropped_img = crop_image(frame_path, box)
        
        # 2. VietOCR recognize Tiếng Việt
        text, conf = viet_ocr.predict(cropped_img)
        
        # 3. Chuẩn hóa Text
        norm_text, unaccent_text = normalize_vietnamese(text)
        
        ocr_results.append({
            "bbox": box,
            "text_raw": text,
            "text_normalized": norm_text,
            "text_unaccent": unaccent_text,
            "confidence": conf,
            "engine": "paddle_det+vietocr_rec"
        })
    return ocr_results
```

---

## 4. 🔗 Dependencies (Yêu cầu đầu vào/đầu ra)

- **Input cần:** Môi trường đã cài `paddleocr`, `vietocr` và được cấp quyền dùng GPU. Data `data/frames/` từ W1 đã sẵn sàng.
- **Output cung cấp cho Retrieval & UI:** File `data/ocr/sample_v001_ocr_sample.json` để test sớm, và sau đó là các file `data/ocr/*_ocr.json` hoàn chỉnh.

---
*(Hợp đồng đã được xác nhận)*
