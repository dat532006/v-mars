# CONTRACT - Xử lý Bugs P1-1 & P1-3 (Video Preview & Temporal Navigation)

> **Role:** UI Engineer
> **Phase:** 1 - Foundation | **Tuần:** W3
> **Nhánh:** `feature/W3-ui-video-preview-temporal`
> **Trạng thái:** DRAFT - CHỜ REVIEW/APPROVE

---

## 1. Mục tiêu

Khắc phục triệt để hai lỗi ưu tiên cao (P1) được phát hiện trong quá trình code review:

- **P1-1:** Navigation bị kẹt ở Mock Mode (thông tin detail không cập nhật theo frameId mới).
- **P1-3:** Migration ReactPlayer v2 API sang v3.4 bị sai lệch, dẫn đến seek và timeline không hoạt động.

Không thực hiện refactor kiến trúc lớn, không thêm thư viện mới, không thay đổi API endpoint hay business logic ngoài phạm vi bug.

---

## 2. Các lỗ hổng đã được bổ sung vào Contract

Dựa trên phản hồi review, các lỗ hổng sau đã được ghi nhận và bắt buộc phải xử lý trong lúc fix:

1. **Cache/Dependency:** Bắt buộc đưa `frameId` vào cache key / dependency array của hook `useFrameDetail`.
2. **Parse `frameId` an toàn:** Sử dụng Regex rõ ràng để parse `video_id` và số thứ tự frame, giữ nguyên zero-padding, không dùng `.split()`.
3. **Guard Invalid Input:** Fallback an toàn khi `frameId` không hợp lệ (null, undefined, sai format).
4. **Đồng bộ Timestamp:** Khi sinh frame lân cận, timestamp phải được nội suy chính xác (cùng khoảng cách thời gian), không lệch pha với frame.
5. **Không Mutate Fixture:** Mock resolver phải deep-clone response thay vì sửa trực tiếp trên object tĩnh.
6. **Boundary & Order:** Các frame âm không được sinh ra; đảm bảo danh sách `before` và `after` sắp xếp theo trật tự đúng với UI.
7. **Cross-video Navigation:** Không cho phép nhảy sang video khác trong mock nếu không có dữ liệu thật.
8. **ReactPlayer v3 Events & Seek:** Dùng native events (`onTimeUpdate`, `onDurationChange`), gom chung logic seek kèm guard an toàn (clamp, check `NaN`, `Infinity`, ref null).

---

## 3. Kế hoạch xử lý (Implementation Plan)

### Bước 0: Đọc tài liệu trước khi sửa

- Rà soát các tài liệu conventions (`Guideline.md`, `CodingStandard.md`, v.v.).
- Đọc kỹ structure của file `w3MockData.ts` và `useFrameDetail.ts`.

### Bước 1: Rà shape thật của mock response

- Xác định field name chính xác: `current`, `frame_id`, `video_id`, v.v. trong mock data.
- Xác nhận các giá trị mặc định (fps, total_frames nếu có).

### Bước 2: Fix generator mock theo `frameId` (`frontend/src/mocks/w3MockData.ts`)

- **Signature:** `export const getMockFrameDetail = (scenario: W3MockScenario, frameId?: string | null)`
- **Parse:**
  ```ts
  const FRAME_ID_PATTERN = /^(?<videoId>.+)_f(?<frameNumber>\d+)$/;
  const parsed = frameId ? FRAME_ID_PATTERN.exec(frameId) : null;
  ```
- **Fallback:** Nếu `!parsed` hoặc `frameId` rỗng, trả về default của scenario.
- **Clone object:** Trả về một object mới, không làm bẩn mock fixture tĩnh bằng cách gán thẳng.
- **Logic Neighbor:**
  - Tính toán số frame và timestamp dựa trên frameNumber mới.
  - Loại bỏ các frame lân cận có số thứ tự < 0 (boundary check).
  - Giữ đúng thứ tự mảng (`before`: cũ → mới; `after`: mới → cũ hơn nữa, hoặc theo đúng chuẩn UI đang render).

### Bước 3: Fix hook `useFrameDetail` (`frontend/src/hooks/useFrameDetail.ts`)

- Truyền `frameId` vào lời gọi `getMockFrameDetail(mockScenario, frameId)`.
- **Rà soát Dependency:**
  - Đảm bảo `frameId` nằm trong dependency array của `useEffect`, `useMemo`, hoặc `queryKey` (nếu dùng SWR/React Query).

### Bước 4: Migrate `VideoPreview.tsx`

- **Sửa type cast:** Xóa `ReactPlayer as unknown as React.ElementType`.
- **Đổi Ref:** Khai báo cụ thể `const playerRef = useRef<HTMLVideoElement>(null);` (Với chú thích giả định source đang là MP4 tĩnh).
- **Cập nhật Props:**
  - Đổi `url` thành `src`.
  - Đổi `onProgress` thành `onTimeUpdate`.
  - Đổi `onDuration` thành `onDurationChange`.
- **Event Handlers:**
  - `handleTimeUpdate`: Đọc thời gian từ `event.currentTarget.currentTime`.
  - `handleDurationChange`: Đọc thời gian từ `event.currentTarget.duration`, guard `NaN` và `Infinity`.
  - `onError`: Đọc `event.currentTarget.error`.
- **Logic Seek:** Tạo một helper `seekTo` duy nhất:
  ```ts
  const seekTo = (requestedTime: number) => {
    const player = playerRef.current;
    if (!player || !Number.isFinite(requestedTime)) return;
    const duration = player.duration;
    if (!Number.isFinite(duration) || duration <= 0) return;
    player.currentTime = Math.min(Math.max(requestedTime, 0), duration);
  };
  ```
- **Trạng thái:** Giữ nguyên controlled state (`playing={isPlaying}`).

### Bước 5: Kiểm chứng

- **Chạy lệnh:** `npm run build`, `npm run lint`, `git diff --check`.
- **Manual Tests Bắt buộc:**
  - **P1-1:** Bật mock mode, mở frame detail, bấm lùi/tiến (trái/phải) 3 lần liên tiếp, kiểm chứng ID/timestamp thay đổi và giao diện render đúng, không crash.
  - **P1-3:** Đảm bảo thanh tiến trình và tính năng seek (slider, nhảy 5s, jump) hoạt động với VideoPreview (mock trỏ đến file MP4 local hoặc static file có sẵn). Không lỗi khi ref là null.

---

## 4. Acceptance Criteria (DoD)

- [ ] (P1-1) Khi navigation (bấm next/prev), hook trả về `frameId` và mock thay đổi theo đúng ID yêu cầu.
- [ ] (P1-1) Dependency array của hook `useFrameDetail` có đầy đủ `frameId`.
- [ ] (P1-1) Parser `FRAME_ID_PATTERN` hoạt động an toàn, padding được giữ nguyên, không sinh frame âm.
- [ ] (P1-1) Mock object được deep-clone, không làm bẩn state giữa các test case.
- [ ] (P1-1) Timestamp cập nhật đồng bộ với frame (không giữ timestamp cũ khi frame thay đổi).
- [ ] (P1-3) File `VideoPreview.tsx` không còn `unknown as React.ElementType`.
- [ ] (P1-3) Ref trỏ đến `HTMLVideoElement` và gọi `.currentTime` để seek (đã kèm helper clamp thời gian an toàn).
- [ ] (P1-3) Đã migrate sang `src`, `onTimeUpdate`, `onDurationChange` và xử lý đúng target payload `event.currentTarget`.
- [ ] (P1-3) Seek an toàn khi ref là null hoặc metadata chưa load.
- [ ] 0 lỗi trailing whitespaces, code pass `npm run build` và `npm run lint`.
