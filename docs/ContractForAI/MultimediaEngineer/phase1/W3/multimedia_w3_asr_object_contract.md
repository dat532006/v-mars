# HỢP ĐỒNG TRIỂN KHAI W3 - MULTIMEDIA ENGINEER (ASR, OBJECT DETECTION & OCR CARRYOVER)

**Người thực hiện:** Multimedia Engineer
**Role:** AI Agent
**Trạng thái:** APPROVED — Leader (dat532006) — 2026-06-11
**Thời gian:** Phase 1 - W3

> **Ghi chú khôi phục (2026-06-11, Leader fix MM-P0-1):** File này bị xoá rỗng tại commit
> `f8b0860` (PR #35) — vi phạm gate contract; nội dung khôi phục từ `1f93bf9`. Trạng thái
> `APPROVED` cũ là agent tự ký (không tên người/ngày) nên hạ về PENDING REVIEW theo
> `w3_milestone_system_review_and_fix_contract.md` MM-P0-1. Cơ sở để Leader ký: artifact
> ASR/object đã được Leader (người) verify thật ngày 2026-06-09 tại
> `break_task/w3_review_v2_fixes_contract.md` (large-v3, 120 segments, 6051 objects khớp
> manifest, CER 25.7%) + reviewer hệ thống xác minh độc lập 2026-06-11.
> **Evidence chữ ký:** Leader (người, dat532006) ra lệnh approve trực tiếp trong phiên
> làm việc 2026-06-11 sau khi đọc EXECUTION LOG của
> `w3_milestone_system_review_and_fix_contract.md` — agent chỉ thực hiện thao tác edit
> theo lệnh, không tự ký.

---

## 1. CHECKLIST CÔNG VIỆC & TÊN FILE THAY ĐỔI

### 1.1. Pipeline ASR (Task 3.1)
- [ ] TẠO MỚI `pipelines/run_asr.py` (< 200 dòng).
- [ ] Chức năng: Extract audio, load `faster-whisper` (thử `large-v3`, fallback sang `medium` nếu OOM).
- [ ] Normalize text, tạo `transcript_unaccent` (khớp DB schema mới cập nhật).
- [ ] Map timestamps thành `frame_id`.
- [ ] Output: `data/asr/<video_id>_asr.json` tuân thủ đúng schema bảng `asr_segments`.

### 1.2. Pipeline Object Detection (Task 3.2)
- [ ] TẠO MỚI `pipelines/run_objects.py` (< 200 dòng).
- [ ] Chức năng: Load `YOLOv8m`, detect objects (đặc biệt: person, car, motorcycle).
- [ ] Tính toán bounding box, area_ratio, position (left/right/center), color_primary.
- [ ] Hợp đồng Ingest: Sinh ra 1 record cho mỗi instance (KHÔNG pre-aggregate count).
- [ ] Output: `data/objects/<video_id>_objects.json` tuân thủ đúng schema bảng `objects`.

### 1.3. Carryover W2: Đóng nợ OCR (Task 3.R1)
- [ ] SỬA `docs/Reports/Round1/phase1/w2_ocr_accuracy_optimization_report.md`: Sửa các claim chưa chuẩn (ví dụ "Full HD 1920x1080" / "UNBLOCKED" thành "HD 720p" / "CONDITIONAL").
- [ ] SỬA `data/eval/ocr_ground_truth.jsonl`: Quy đổi toạ độ bbox về hệ toạ độ 336 (hệ toạ độ artifact chuẩn).

---

## 2. ĐÁNH GIÁ RỦI RO (RISK ASSESSMENT)

| Rủi ro | Mức độ | Biện pháp phòng tránh |
|--------|--------|----------------------|
| **OOM (Out of Memory) khi chạy Whisper/YOLO** | Cao | Bắt Exception OOM cho Whisper để tự động downgrade từ `large-v3` xuống `medium`. Tối ưu batch size cho YOLO. |
| **Ghi đè Dữ liệu W1** | Nghiêm trọng | Tuyệt đối KHÔNG động vào thư mục `data/raw/` hay `data/embeddings/`. Các file output `.json` sẽ được ghi đè an toàn (overwrite flag) nếu chạy lại, nhưng không ảnh hưởng data gốc. |
| **Lệch Schema Database** | Trung bình | Đã kiểm tra file `docs/Architecture/database_schema.md`. Dữ liệu sẽ map 1:1 sang columns của `asr_segments` và `objects` (bao gồm `transcript_unaccent`, `area_ratio`, v.v.). Output 1 row/instance cho objects. |
| **Tiếng Việt hallucination (Whisper)** | Trung bình | Lưu lại `confidence`, skip/log các segments có điểm quá thấp. |

---

## 3. SKELETON / PSEUDO-CODE LOGIC

### 3.1. `run_asr.py`
```python
import ...
# Khởi tạo model Whisper (Large-v3 fallback Medium)
def load_whisper_model():
    try:
        return faster_whisper.WhisperModel("large-v3", device="cuda" if has_gpu else "cpu")
    except OutOfMemoryError:
        return faster_whisper.WhisperModel("medium", device="cpu")

# Vòng lặp xử lý video
def process_video(video_path):
    # 1. Trích xuất audio tạm
    # 2. Transcribe
    segments, info = model.transcribe(audio_tmp, language="vi")
    results = []
    for seg in segments:
        text_norm = normalize(seg.text)
        results.append({
            "video_id": vid,
            "start_time": seg.start,
            "end_time": seg.end,
            "transcript": seg.text,
            "transcript_normalized": text_norm,
            "transcript_unaccent": remove_accents(text_norm),
            "confidence": seg.avg_logprob,
            "asr_model": model_name
        })
    # 3. Save JSON
```

### 3.2. `run_objects.py`
```python
import ...
# Khởi tạo YOLO
model = YOLO("yolov8m.pt")

# Vòng lặp keyframes
def process_frame(frame_path):
    results = model(frame_path)
    objects = []
    for r in results:
        for box in r.boxes:
            # 1 row per instance
            objects.append({
                "frame_id": frame_id,
                "label": model.names[int(box.cls)],
                "bbox_x": float(box.xywh[0][0]),
                "bbox_y": float(box.xywh[0][1]),
                "bbox_w": float(box.xywh[0][2]),
                "bbox_h": float(box.xywh[0][3]),
                "confidence": float(box.conf),
                "area_ratio": calculate_area(box) / img_area,
                "position": get_position(box, img_width),
                "detector": "yolov8m"
            })
    # Lấy color, lưu JSON.
```

---

## 4. DEPENDENCIES

- Yêu cầu `data/raw/` và file manifest video/keyframe phải có sẵn từ W1 (Đã có).
- Hợp đồng Schema từ Leader (Đã đọc file `database_schema.md` v1.2, cập nhật đầy đủ format 1 row/instance cho object và text_unaccent cho ASR).
- Môi trường chạy cần có `faster-whisper`, `ultralytics` (YOLO), `opencv-python`.

---
*Vui lòng xác nhận "Approve" để AI Agent bắt đầu viết code và chỉnh sửa file!*
