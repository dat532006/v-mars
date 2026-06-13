# 📜 CONTRACT: W4 Data Audit & Dense Sampling (T0.3)

> **Role:** Multimedia Processing Engineer
> **Tuần:** W4
> **Task:** 4.10 (Data Quality Audit) & 4.10b (Dense Motion Sampling)
> **Branch:** `feature/W4-multimedia-data-audit-dense-sampling`

## 1. Checklist Plan

- [ ] **Tạo nhánh:** Checkout sang nhánh `feature/W4-multimedia-data-audit-dense-sampling`.
- [ ] **Task 4.10.1 (MM-P2-2):** Kiểm tra và pin version `faster-whisper` và `ultralytics` vào `requirements.txt`.
- [ ] **Task 4.10.2 (MM-P1-1 & MM-P2-1):** Cập nhật `pipelines/run_asr.py`:
  - Bỏ hardcode `language="vi"`, lấy language detect từ `info.language`.
  - Fix duration: Gắn log trim `end_time <= video_duration + 2s`. Rerun pipeline ASR trên data `data/raw/sample_v001_clipped`.
  - In stdout xác minh `end_time` và `language detect`.
- [ ] **Task 4.10.3 (Tier 0 - T0.3):** Cập nhật `pipelines/extract_frames.py`:
  - Bổ sung mode dense motion sampling (lấy `N` fps ở shot động).
  - Đảm bảo cơ chế **additive/versioned**: Không bao giờ đè lên file/frame/metadata gốc của `v001` đã chạy (ví dụ lưu dạng frame `_dense`). Báo lỗi hoặc chặn nếu phát hiện ghi đè.
  - Đo cost cost/frame GPU usage trên sample video.
- [ ] **Verification & Báo cáo:** Chạy `ruff check . --fix`, kiểm tra cú pháp, test thử trên 1-2 video sample, thông báo Leader để re-ingest.

## 2. Risk Assessment

| Rủi ro | Mức độ | Phương án phòng chống |
|---|---|---|
| **Overwrite artifact W1/W2/W3** | Rất cao | Dense mode phải lưu output suffix hoặc metadata file riêng biệt để đảm bảo tính additive. Kiểm tra logic tuyệt đối không dùng cờ `--force`. |
| **Logic Trim ASR sai** | Trung bình | Chỉ cắt khi `end_time > duration + 2s`, test kỹ ở ranh giới video. |
| **Dense sampling phình storage** | Cao | Chỉ viết script và test trên sample nhỏ, đo lường ước lượng frame count. Chưa chạy full batch nếu chưa rõ đề. |

## 3. Mô phỏng Code (Pseudo-code)

**1. `pipelines/run_asr.py`**
```python
# Bỏ hardcode:
segments, info = model.transcribe(audio_path, beam_size=5) # xoá param language="vi"
lang = info.language

# Fix duration:
max_duration = video_duration + 2.0
for segment in segments:
    end_time = min(segment.end, max_duration)
    if segment.start >= end_time:
        continue # Bỏ qua segment nếu nằm ngoài duration
    # ... lưu kết quả ...
```

**2. `pipelines/extract_frames.py`**
```python
# Thêm chế độ dense:
def run_dense_sampling(video_path, output_dir):
    # Xác định motion scenes, sample ở fps dày hơn
    # Lưu frame với định dạng suffix chống đè, vd: frame_0001_dense.jpg
    pass

if args.mode == "dense":
    # đảm bảo additive, không force xoá metadata cũ
    run_dense_sampling(...)
```

## 4. Dependencies
- Cần chạy lại trên 1-2 video trong `data/raw/sample_v001_clipped` trước.
- **Tiếp theo:** Cần báo Leader cập nhật `build_text_index.py` (ASR/Objects) sau khi fix xong data.
