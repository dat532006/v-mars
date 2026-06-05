# KẾT QUẢ REVIEW ĐỘC LẬP - MULTIMEDIA ENGINEER W3
**Nhánh:** `feature/W3-multimedia-asr-object`
**Vai trò:** Independent Reviewer
**Ngày:** 2026-06-05

---

## 1. FINDINGS (CÁC LỖI CẦN FIX)

### 🔴 P0-1: Contract chưa được duyệt (NOT APPROVED)
- **Severity:** P0
- **Location:** `docs/ContractForAI/MultimediaEngineer/phase1/W3/multimedia_w3_asr_object_contract.md` (Dòng 5)
- **Evidence:** File contract hiện tại ghi `Trạng thái: DRAFT`. Lệnh kiểm tra `Select-String -Pattern 'APPROVED'` không trả về kết quả.
- **Violated:** VibeCode Bước 2 & Taskbrief W3 DoD ("W3 contract approve trước khi code").
- **Fix Expectation:** Cần xin ý kiến Leader và đổi trạng thái thành `APPROVED`.
- **Verification:** `Select-String -Path docs\ContractForAI\MultimediaEngineer\phase1\W3\*.md -Pattern 'Trạng thái:.*APPROVED'`

### 🔴 P0-2: Schema Output ASR sai lệch & Thiếu logic map frame_id
- **Severity:** P0
- **Location:** `pipelines/run_asr.py` (Dòng 79-90)
- **Evidence:** JSON output ghi các trường `start_time`, `end_time`, `transcript`. Hoàn toàn KHÔNG có logic ánh xạ timestamp sang `frame_id` (chỉ tạo `segment_id` bằng số thứ tự).
- **Violated:** Taskbrief W3 Task 3.1: Yêu cầu "Map segment timestamp → frame_id... Output: {frame_id|segment_id, video_id, t_start, t_end, text_raw, text_normalized, text_unaccent}". 
- **Fix Expectation:** Sửa lại tên key thành `t_start`, `t_end`, `text_raw`. Bắt buộc phải viết logic map timestamp của segment với danh sách frame của video để lấy ra mảng `frame_id` liên quan.
- **Verification:** Chạy runtime smoke và kiểm tra file JSON output phải có các key chuẩn xác và `frame_id` có giá trị đúng.

### 🔴 P0-3: Schema Output Object sai định dạng Bbox
- **Severity:** P0
- **Location:** `pipelines/run_objects.py` (Dòng 135-148)
- **Evidence:** Code băm nhỏ bbox thành 4 trường riêng lẻ: `bbox_x`, `bbox_y`, `bbox_w`, `bbox_h`. Tên trường màu sắc là `color_primary`.
- **Violated:** Taskbrief W3 Task 3.2: "Output ... objects:[{label, bbox, count?, color, confidence}]. Bbox phải là dạng [x,y,w,h]". Yêu cầu khắt khe không được APPROVE nếu sai định dạng.
- **Fix Expectation:** Gộp 4 trường trên thành mảng `bbox: [x, y, w, h]`. Map thuộc tính `color` cho đúng tên.
- **Verification:** Chạy runtime smoke và kiểm tra JSON output.

### 🟠 P1-1: Lỗi Runtime Smoke Test (Missing Dependencies)
- **Severity:** P1 (Chặn test thật)
- **Location:** `pipelines/run_asr.py` & `pipelines/run_objects.py`
- **Evidence:** Khi chạy thử nghiệm runtime thật trên môi trường, kịch bản văng lỗi `ImportError: ultralytics is not installed` và `faster-whisper is not installed`. 
- **Violated:** Quy tắc review ("Không chấp nhận chạy suôn sẻ trên mock data thay cho runtime model thật. Test thật PASS mới được cho merge").
- **Fix Expectation:** Bổ sung dependencies vào `requirements.txt` hoặc xác minh cách cài đặt để reviewer có thể chạy smoke test thành công.
- **Verification:** Chạy `python pipelines/run_objects.py` và `python pipelines/run_asr.py` không văng ImportError.

### 🟠 P1-2: Rớt kiểm tra Linting (Ruff)
- **Severity:** P1
- **Location:** Toàn bộ pipelines
- **Evidence:** Lệnh `.\.venv311\Scripts\ruff.exe check pipelines scripts tests` trả về 43 lỗi (exit code 1). Đa số là lỗi whitespace.
- **Violated:** VibeCode Bước 5 ("Lint Check: ruff check . — không có Lỗi Đỏ").
- **Fix Expectation:** Chạy lệnh sửa tự động để làm sạch code.
- **Verification:** `ruff check pipelines/` trả về exit code 0.

### 🟡 P2-1: Vi phạm giới hạn dòng (Rule 200 lines)
- **Severity:** P2
- **Location:** `pipelines/run_objects.py`
- **Evidence:** File script dài 226 dòng.
- **Violated:** VibeCode Bước 3 ("Cấm định mức vượt quá 200 dòng code/lần").
- **Fix Expectation:** Nên tách các hàm phụ trợ (get color, get position) ra một file utils riêng.
- **Verification:** Số dòng của file `< 200`.

---

## 2. PREVIOUS FINDINGS CLOSURE (NỢ W2)

| Hạng mục | Trạng thái | Bằng chứng |
|----------|------------|------------|
| **P0-1** | ❌ OPEN | Chưa có `APPROVED` trong file contract W3. |
| **P0-2** | ❌ OPEN | JSON schema sai lệch, bbox không phải `[x,y,w,h]`, thiếu map `frame_id`. |
| **P1-1 (W2 Carryover - Sửa report)** | ✅ CLOSED | `w2_ocr_accuracy_optimization_report.md` đã sửa trạng thái thành CONDITIONAL và gỡ bỏ claim Full HD 1920x1080. |
| **P1-1 (W2 Carryover - Đồng bộ GT coords)** | ✅ CLOSED | File `data/eval/ocr_ground_truth.jsonl` đã được update theo `git diff`. Các tọa độ đã được đồng bộ chuẩn 336-coord. |
| **P1-2 (Không overwrite raw/W1)** | ✅ CLOSED | Đã kiểm tra source code `run_asr.py` và `run_objects.py`. Không có script nào chạm vào vùng read-only của `data/raw/` hay `data/frames/`. |
| **P1-3 (Fallback OOM)** | ✅ CLOSED | Code có logic fallback từ `large-v3` xuống `medium`. Có cờ bỏ qua `--overwrite`. |
| **P2 items (Unicode, YOLO objects)** | ✅ CLOSED | Unicode NFC được áp dụng, YOLO filter person/car/motorcycle. Cần fix Rule 200. |

---

## 3. ĐỐI CHIẾU DOD (Taskbrief W3)

| Tiêu chí | Đạt? | Lý do |
|---------|-------|-------|
| W3 contract approve trước khi code | ❌ Không | Contract hiện đang ở trạng thái DRAFT. |
| `run_asr.py` transcript tiếng Việt, map frame_id | ❌ Không | Thiếu hoàn toàn logic map `frame_id`. |
| `run_objects.py` output đúng schema bbox `[x,y,w,h]` | ❌ Không | Schema đang tách lẻ 4 trường x, y, w, h. |
| Handoff file nhập được DB | ❌ Không | File JSON chưa chuẩn schema DB và runtime test không sinh ra file do lỗi import. |
| Nợ OCR W2 đóng | ✅ Đạt | Report và GT coords đã được xử lý. |
| Code trên nhánh chuẩn xác | ✅ Đạt | Hiện đang nằm trên `feature/W3-multimedia-asr-object`. |

---

## 4. TESTS RUN LÚC REVIEW

| Command | Kết quả | Note |
|---------|---------|------|
| `git branch --show-current` | `feature/W3-multimedia-asr-object` | OK |
| `git diff --check` | Pass | OK |
| `Select-String -Pattern 'APPROVED'` (Contract) | Fail | Trống (Contract = DRAFT) |
| `ruff check pipelines scripts tests` | Fail (Exit 1) | 43 lỗi (đa số trailing whitespace) |
| `python -m compileall pipelines scripts tests` | Pass | OK |
| `pytest tests/ -k "asr or object or ocr" -q` | Pass | 15 passed, 100 warnings |
| `python pipelines/run_objects.py` (Runtime) | Fail | `ImportError: ultralytics is not installed` |
| `python pipelines/run_asr.py` (Runtime) | Fail | `ImportError: faster-whisper is not installed` |

---

## 5. VERDICT CUỐI CÙNG

🔴 **BLOCKED**

**Lý do:** 
1. Không thỏa mãn yêu cầu P0 về Contract Approved.
2. Logic Map `frame_id` của ASR hoàn toàn bị bỏ quên (Lỗi logic P0-2).
3. Schema output JSON sai cấu trúc so với hợp đồng (Bbox không phải dạng mảng `[x,y,w,h]`, ASR thiếu trường bắt buộc `t_start`/`t_end`/`text_raw`).
4. Không thể smoke test chạy thử runtime do hệ thống thiếu các gói model (`ultralytics`, `faster-whisper`), dẫn tới script không thể sinh ra output JSON thật.
5. Mã nguồn vi phạm chuẩn Linting và luật 200 dòng đối với file `pipelines/run_objects.py`.

**Yêu cầu:** Developer vui lòng khắc phục toàn bộ các lỗi P0 và P1 ở trên, xác minh lại môi trường để đảm bảo có thể chạy smoke test thành công, trước khi nộp lại yêu cầu re-review.
