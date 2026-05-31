# 📄 CONTRACT FOR AI: KEYFRAME EXTRACTION (M01)

> **Role:** Multimedia Engineer
> **Phase:** 1 | **Week:** 1
> **Task:** 1.4A, 1.4B, 1.4C, 1.4D

---

## 1. 📋 Checklist Plan (Danh sách việc làm)

1. **[NEW] `scripts/download_sample_videos.py`**: Viết script ngắn để tải 10 video mẫu (creative commons) về `data/raw/sample_v001/`.
2. **[NEW] `data/manifests/sample_manifest.csv`**: Tạo file manifest tương ứng cho 10 video.
3. **[MODIFY] `pipelines/extract_frames.py`**:
   - Thay thế `skimage.metrics.structural_similarity` (không có trong `requirements.txt`) bằng OpenCV Histogram Comparison (`cv2.compareHist`) hoặc MSE để hàm `is_duplicate` không bị phụ thuộc thư viện ngoài.
   - Thêm xử lý đọc cờ `has_audio` từ manifest (chuẩn bị cho module ASR).
4. **[MODIFY] `docs/Evaluation/experiment_log.md`**: Ghi log QA (thống kê khung hình, thời gian xử lý) sau khi chạy thử nghiệm xong.
5. **[NEW] `docs/notes/ocr_setup_notes.md`**: Tạo ghi chú nháp để phục vụ cài đặt PaddleOCR/VietOCR cho W2 (Nghiên cứu repo `bmd1905/vietnamese-ocr`).
6. **[NEW] `docs/notes/aic24_multimedia_analysis.md`**: Tham khảo pipeline extract frame của repo `NaiveNotNice` và `trnKhanh` để chốt các tham số threshold tối ưu và đối chiếu edge case.

---

## 2. ⚠️ Risk Assessment (Bản đánh giá rủi ro)

| Rủi ro tiềm ẩn | Mức độ | Đánh giá & Cách giải quyết |
|---|---|---|
| **Vi phạm Dependency** | High | `extract_frames.py` đang dùng `scikit-image` không hợp lệ. → **Giải quyết:** Refactor sang dùng `cv2` đã có sẵn. |
| **Disk Memory (Ổ cứng)** | Medium | Lưu trữ quá nhiều frame từ 10 video. → **Giải quyết:** Dùng PySceneDetect để loại bỏ frame dư, resize ngay lúc lưu (`336x336` và `150x150`). |
| **Data Corruption** | Low | Sửa nhầm data/raw. → **Giải quyết:** Script tải video chỉ chạy 1 lần và ghi vào `data/raw`. Thư mục này là read-only đối với extraction pipeline. |
| **Model Compatibility** | Low | Không áp dụng (chỉ gọi `ffmpeg` và `scenedetect`). |

---

## 3. 💻 Code Mô phỏng (Skeleton / Pseudo-code)

**Fixing `is_duplicate` trong `extract_frames.py`:**
```python
def is_duplicate(img1, img2, threshold: float = 0.95) -> bool:
    if img1 is None or img2 is None:
        return False
    # Use OpenCV correlation histogram comparison
    hist1 = cv2.calcHist([img1], [0], None, [256], [0, 256])
    hist2 = cv2.calcHist([img2], [0], None, [256], [0, 256])
    cv2.normalize(hist1, hist1, 0, 1, cv2.NORM_MINMAX)
    cv2.normalize(hist2, hist2, 0, 1, cv2.NORM_MINMAX)
    score = cv2.compareHist(hist1, hist2, cv2.HISTCMP_CORREL)
    return score > threshold
```

---

## 4. 🔗 Dependencies (Yêu cầu đầu vào/đầu ra)

- **Input cần:** Môi trường đã cài `ffmpeg` và `scenedetect`.
- **Output cung cấp cho Retrieval Engineer:** Folder `data/frames/`, `data/thumbnails/` và `data/metadata/*.json` đã được format chuẩn.

---
*(AI đang ở chế độ chờ: Wait For Approve)*
