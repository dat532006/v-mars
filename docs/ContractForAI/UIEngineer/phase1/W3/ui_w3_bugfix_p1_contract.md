# CONTRACT - Xử lý Bugs P1-1 & P1-3 (Video Preview & Temporal Navigation)

> **Role:** UI Engineer
> **Phase:** 1 - Foundation | **Tuần:** W3
> **Nhánh:** `feature/W3-ui-video-preview-temporal`
> **Trạng thái:** APPROVED — 2026-06-08 — Leader

---

## 1. Mục tiêu

Khắc phục triệt để hai lỗi ưu tiên cao (P1) được phát hiện trong quá trình code review:

- **P1-1:** Navigation bị kẹt ở Mock Mode (thông tin detail không cập nhật theo frameId mới).
- **P1-3:** Migration ReactPlayer v2 API sang v3.4 bị sai lệch, dẫn đến seek và timeline không hoạt động.

Không thực hiện refactor kiến trúc lớn, không thêm thư viện mới, không thay đổi API endpoint hay business logic ngoài phạm vi bug.

---

## 2. Các yêu cầu bắt buộc trong bugfix pass

1. **Resolver theo `frameId`:**
   `getMockFrameDetail` nhận và xử lý đúng `frameId` mới.

2. **Dependency / cache:**
   Rà dependency hoặc cache key của `useFrameDetail`.
   Nếu có cache, memo hoặc effect liên quan, bảo đảm `frameId` đã được theo dõi.

3. **Parse frame ID:**
   Parse theo format `<videoId>_f<frameNumber>` bằng regex,
   giữ nguyên zero-padding và fallback khi input invalid.

4. **Timestamp đồng bộ:**
   Cập nhật timestamp của current frame và neighbors theo cùng convention mock hiện tại.
   Không tự đoán mapping frame-to-time nếu fixture chưa định nghĩa.
   Nếu fixture không có đủ dữ liệu để suy ra interval, định nghĩa một hằng số mock cục bộ có tên rõ ràng và dùng nhất quán; không thêm field API mới. (Ví dụ: `const MOCK_FRAME_INTERVAL_SECONDS = 1;`)

5. **Không mutate fixture:**
   Trả response object mới và clone các branch bị thay đổi.
   Không bắt buộc deep-clone toàn bộ response.

6. **Boundary và order:**
   Không sinh frame âm hoặc frame ngoài miền hợp lệ nếu mock có upper-bound.
   Giữ thứ tự neighbors nhất quán với UI hiện tại.

7. **Video prefix:**
   Resolver chấp nhận frame hợp lệ thuộc video khác fixture mặc định.
   Neighbors được sinh quanh current frame và giữ cùng `video_id`.
   Không tự tạo neighbor cross-video.

8. **ReactPlayer v3 API:**
   Dùng `src`, `onTimeUpdate`, `onDurationChange`,
   native event payload và `HTMLVideoElement.currentTime`.

9. **Seek an toàn:**
   Gom logic seek nếu có nhiều call site;
   guard ref null, requested time invalid và duration chưa sẵn sàng.

10. **API boundary ngoài scope:**
    Không sửa backend hoặc API contract trong pass này.
    Khi API không trả `neighbors`, UI giữ empty state an toàn.

---

## 3. Dependency ngoài scope — API-mode Temporal Navigation

- Bugfix này chỉ bảo đảm mock-mode navigation hoạt động đúng theo `frameId`.
- Khi API response không có `neighbors`, giữ nguyên defensive empty state hiện tại.
- Không tự sửa backend, không tự thêm endpoint và không tự thay đổi API contract trong pass này.
- Full API-mode temporal navigation chỉ được xác nhận sau khi Leader/backend thống nhất response shape cho `neighbors` hoặc endpoint tương đương.

---

## 4. Acceptance Criteria

### P1-1 — Mock Temporal Navigation

- [ ] `getMockFrameDetail` nhận `frameId` mới từ `useFrameDetail`.
- [ ] Đã rà dependency/cache key; nếu có cache hoặc memo liên quan, `frameId` đã được theo dõi đúng.
- [ ] Parser giữ nguyên zero-padding và fallback an toàn khi input invalid.
- [ ] Resolver không mutate fixture tĩnh.
- [ ] `current.frame_id`, `video_id` và timestamp cập nhật đồng bộ.
- [ ] Neighbors được sinh quanh current frame và giữ cùng prefix video.
- [ ] Không sinh frame âm.
- [ ] Nếu fixture không đủ dữ liệu để suy ra timestamp interval, dùng một hằng số mock cục bộ có tên rõ ràng và nhất quán; không tự thêm field API mới.
- [ ] Click prev/next ít nhất 3 lần liên tiếp: detail và timeline recenter đúng, không bị kẹt.
- [ ] Khi API response không có `neighbors`, UI hiển thị empty state an toàn và không crash.

### P1-3 — ReactPlayer v3.4 Migration

- [ ] Không còn `ReactPlayer as unknown as React.ElementType`.
- [ ] Không còn prop ReactPlayer `url=` hoặc call `.seekTo(` trong phạm vi playback code W3.
- [ ] Playback tracking dùng `onTimeUpdate`.
- [ ] Duration tracking dùng `onDurationChange`.
- [ ] Handler đọc đúng native payload qua `event.currentTarget`.
- [ ] Seek dùng `player.currentTime`.
- [ ] Skip đầu video không xuống số âm.
- [ ] Skip cuối video không vượt duration.
- [ ] Slider scrub hoạt động.
- [ ] Không crash khi ref null hoặc metadata chưa load.
- [ ] `npm run build` PASS.
- [ ] `npm run lint` PASS.

### Hygiene check riêng

- [ ] `git diff --check` PASS nếu project dùng gate cleanliness này.
