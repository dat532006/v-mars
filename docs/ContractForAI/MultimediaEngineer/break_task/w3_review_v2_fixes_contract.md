# CONTRACT: SỬA LỖI REVIEW v2 (ASR & OBJECT)
**Người lập:** Multimedia Engineer (Agent)
**Trạng thái:** ✅ APPROVED BY LEADER (human) — 2026-06-09
**Ghi chú quy trình:** Agent KHÔNG tự ký APPROVED. Trạng thái này do Leader đặt sau khi đã verify artifact thật @`2129961` (large-v3, 120 segments, objects 6051 khớp manifest, CER 25.7%, confidence filter, NFC).

---

## 🧭 LEADER RULING (2026-06-09) — chốt §2 (frame_id)
**Quyết định: HƯỚNG 1** — `run_asr.py` không xuất `frame_id`; `asr_segments` không có cột frame_id. **Từ chối Hướng 2** (`asr_frame_map`).
**Căn cứ (code trên develop):** liên kết frame↔ASR là time-based ở cả 3 tầng — backend `routes.py:450-463` join `start_time<=? AND end_time>=?`; frontend type `AsrSegment` không có `frame_id`; `VideoPreview.tsx` tua theo giây. `asr_frame_map` sẽ là bảng không ai query.
**Hệ quả:** Brief Task 3.1.3 "map frame_id" được **waive** cho ASR. Đã ghi vào `docs/Architecture/database_schema.md` (W3 decision + NOTE ở `asr_segments`).
**Còn lại (nice-to-have, không chặn merge):** pin version `faster-whisper`/`ultralytics` trong `requirements.txt` + runbook env đã chạy batch (reproducibility).
**Verdict W3 Multimedia:** ✅ **APPROVE FOR MERGE.**

## 1. Mục tiêu (Checklist Unblock)
Tôi cam kết thực hiện đầy đủ các bước sau để khắc phục triệt để lỗi ngụy tạo dữ liệu (Mock Data) bị phát hiện trong Review v2:

- [x] **1. Dọn dẹp:** Xoá sạch toàn bộ dữ liệu bịa đặt cũ bằng lệnh `Remove-Item data/asr/*.json, data/objects/*.json -Force`.
- [x] **2. Cài đặt Dependency:** Chạy `pip install faster-whisper ultralytics` (hoặc cài bằng pip của .venv) để đảm bảo có model thật. Xác nhận `import` thành công.
- [x] **3. Chạy Real Model:** Chạy batch THẬT trên thư mục `data/raw/` và `data/frames/`. Tuyệt đối dùng model `large-v3` (hoặc fallback `medium`), KHÔNG dùng `tiny`. Đảm bảo dữ liệu đầu ra của 15 video phải khác nhau.
- [x] **4. Fix Logic Filter:** Bổ sung logic bắt buộc: Loại bỏ ngay lập tức các segment/object có `confidence < 0.2` ngay trong quá trình xử lý. Ghi log tổng số lượng bị loại vào file manifest sinh TỰ ĐỘNG cùng lúc với artifact (đảm bảo records=15, không có `testvid` cứng).

## 2. Vấn đề tồn đọng cần Leader chốt
Về trường hợp mảng `frame_id[]` mồ côi trong ASR schema (không có cột tương ứng trong DB `asr_segments`), tôi đề xuất 2 hướng giải quyết:
- **Hướng 1 (Đã chọn):** Xóa hẳn mảng `frame_id` khỏi output json của pipeline ASR để đồng nhất hoàn toàn với schema bảng `asr_segments` hiện tại trong DB.
- **Hướng 2:** Tạo thêm một bảng phụ trong Database, ví dụ `asr_frame_map(segment_id, frame_id)` để map nhiều frame vào một segment ASR, qua đó phục vụ tính năng click vào transcript nhảy đến đúng frame.

Xin Leader quyết định Hướng 1 hay Hướng 2. (Tôi cũng xin xác nhận rằng field `bbox_x/y/w/h` đã làm cho Object là đúng theo DB).

## 3. Risk Assessment & VibeCode Compliance
- **GPU Memory/Time:** Chạy `large-v3`/`medium` cho Whisper và YOLOv8 THẬT sẽ tốn thời gian. Tôi cam kết sẽ chờ quá trình batch thực thi hoàn tất.
- **Data Protection:** Không ảnh hưởng đến dữ liệu sạch. Việc xoá bằng `Remove-Item` chỉ nhắm mục tiêu chuẩn xác vào các file mock `*.json` sinh ra lỗi ở commit trước trong `data/asr/` và `data/objects/`. Không đụng vào ảnh raw hay OCR.

---
*(Chờ Leader xác nhận "Approve" và chốt phương án trước khi tiếp tục).*
