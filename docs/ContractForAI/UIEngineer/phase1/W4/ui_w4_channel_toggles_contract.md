# CONTRACT — UI W4: Channel Toggles + Mock Edge Fix

> **Role:** UI Engineer
> **Phase:** 1 - Foundation | **Tuần:** W4
> **Nguồn:** W3 System Review §5 — findings UI-P2-1, UI-P2-2
> **Nhánh:** `feature/W4-ui-channel-toggles`
> **Base:** `develop` (post PR #40 merge, commit `6dd344c`)
> **Trạng thái:** APPROVED
> **Deadline:** 19h 13/06/2026
> **Ghi chú nhánh:** Nhánh `feature/W4-ui-channel-toggles` tách riêng cho carryover W3 (scope nhỏ, merge trước). Nhánh chính W4 là `feature/W4-ui-shortcuts-submit` theo DoD TaskBrief.

---

## 1. Mục tiêu và phạm vi

Đóng 2 finding P2 từ review tổng W3 milestone (§5 `w3_milestone_system_review_and_fix_contract.md`):

1. **UI-P2-1:** Mở khóa 2 toggle ASR/Object trong `FilterPanel` (đang `disabled` ghi nhãn `(W3)` dù W3 đã xong) + sửa `useSearch` gửi đủ `use_asr`, `use_objects` lên `/api/search`.
2. **UI-P2-2:** Mock `edge-of-video` bị ghi đè khi truyền `frameId` — `getMockFrameDetail` rebuild mảng `after` luôn tạo 5 frame, scenario `edge-of-video` mất ý nghĩa.

**Không làm trong contract này:**
- Không sửa backend, routes, API contract.
- Không thêm thư viện mới.
- Không refactor kiến trúc.
- Không đụng file ngoài ownership (backend/pipelines/scripts).

---

## 2. Files và ước lượng

| File | Action | Ước lượng |
|---|---|---|
| `frontend/src/components/FilterPanel.tsx` | EDIT — bỏ disabled, thêm toggle handler | ~30 dòng thay đổi |
| `frontend/src/hooks/useSearch.ts` | EDIT — `normalizeSearchFilters` thêm 2 field | ~4 dòng thay đổi |
| `frontend/src/mocks/w3MockData.ts` | EDIT — guard scenario `edge-of-video` | ~10 dòng thay đổi |

Tổng: **<50 dòng code thay đổi**, luật ≤200 dòng/file/lần được đảm bảo.

---

## 3. UI-P2-1 — Chi tiết kỹ thuật

### 3.1 Hiện trạng

- `FilterPanel.tsx:66-78`: button ASR có `disabled` + nhãn `"ASR (W3)"`.
- `FilterPanel.tsx:80-92`: button Object có `disabled` + nhãn `"Object (W3)"`.
- `useSearch.ts:29-37`: `normalizeSearchFilters` chỉ gửi `use_ocr`, `scope_id`, `video_ids` — **thiếu** `use_asr` và `use_objects`.
- Hệ quả: backend default `use_asr=True, use_objects=True` → kênh chạy ngầm nhờ server default, operator không tắt/bật được từ UI.

### 3.2 Yêu cầu sửa

#### FilterPanel.tsx

1. **Bỏ `disabled`** cho cả 2 button ASR và Object (xóa thuộc tính `disabled` ở dòng 68, 82).
2. **Xóa nhãn `(W3)`** — đổi `"ASR (W3)"` → `"ASR: BẬT/TẮT"`, `"Object (W3)"` → `"Object: BẬT/TẮT"` (giống pattern OCR).
3. **Thêm handler:**
   ```typescript
   const toggleAsr = () => {
     onChange({ ...filters, use_asr: !filters.use_asr });
   };
   const toggleObjects = () => {
     onChange({ ...filters, use_objects: !filters.use_objects });
   };
   ```
4. **Default checked = `true`** cho cả ASR và Object (khớp backend default `use_asr=True, use_objects=True`).
5. **Style active/inactive** — copy chính xác pattern từ button OCR đang hoạt động (dòng 33-52): border, background, color dựa theo `filters.use_asr` / `filters.use_objects`.
6. **Bỏ class `opacity-50 cursor-not-allowed`** → thêm `cursor-pointer` (giống OCR button).
7. **Thêm `aria-pressed`** cho accessibility (giống OCR button dòng 35).

#### useSearch.ts — `normalizeSearchFilters`

1. **Thêm vào hàm `normalizeSearchFilters` (dòng 29-37):**
   ```typescript
   if (filters.use_asr !== undefined) clean.use_asr = filters.use_asr;
   if (filters.use_objects !== undefined) clean.use_objects = filters.use_objects;
   ```
2. **Vị trí:** sau dòng check `use_ocr` (dòng 32), trước `scope_id`.

#### Types

- `SearchFilters` interface **đã có sẵn** `use_asr?: boolean` và `use_objects?: boolean` tại `types/index.ts:32-33` → **không cần sửa**.

### 3.3 Lưu ý khởi tạo default filters

- Kiểm tra nơi khởi tạo `filters` state (component cha truyền vào `FilterPanel`). Đảm bảo default value có `use_asr: true`, `use_objects: true` để khớp backend.
- Nếu component cha khởi tạo `filters` thiếu 2 field này → bổ sung default.

---

## 4. UI-P2-2 — Chi tiết kỹ thuật

### 4.1 Hiện trạng

- `w3MockData.ts:208-281`: `getMockFrameDetail(scenario, frameId)`.
- Khi `frameId` parse thành công (dòng 218-226), code **luôn rebuild** `neighbors.after` với vòng lặp 5 frame (dòng 265-276), bất kể scenario gốc.
- Scenario `edge-of-video` (dòng 143-200) hardcode `after` có 5 frame → bị ghi đè bởi rebuilt after luôn cũng 5 frame → **mất ý nghĩa test edge-of-video** (trường hợp ít frame sau).
- Đây là finding N2 từ re-review W3.

### 4.2 Yêu cầu sửa

1. **Trong `getMockFrameDetail`**, khi `scenario === "edge-of-video"`:
   - Giới hạn tổng frame video cho scenario này: dùng `frameNumber + 2` thay vì `MOCK_VIDEO_FRAME_COUNT` → `after` chỉ có 1-2 frame.
   - Hoặc: override `MOCK_VIDEO_FRAME_COUNT` cục bộ cho scenario này.

2. **Cách implement đề xuất:**
   ```typescript
   const effectiveMaxFrame =
     scenario === "edge-of-video"
       ? frameNumber + 2  // chỉ cho 2 frame sau → test edge case
       : MOCK_VIDEO_FRAME_COUNT;

   response.data.neighbors.after = [];
   for (let i = 1; i <= 5; i++) {
     const neighborNum = frameNumber + i;
     if (neighborNum > effectiveMaxFrame) break;
     // ... push frame
   }
   ```

3. **Không mutate** scenario fixture gốc — chỉ ảnh hưởng branch rebuild khi có `frameId`.

### 4.3 Kiểm tra bổ sung

- Verify rằng scenario `edge-of-video` **không truyền `frameId`** cũng vẫn hoạt động đúng (giữ fixture gốc).
- Verify các scenario khác (`full`, `empty`, `frame-warning`, `frame-error`, `preview-unavailable`) không bị ảnh hưởng.

---

## 5. Dependency

```
UI-P2-1 và UI-P2-2: song song, KHÔNG CHẶN ai, KHÔNG BỊ ai CHẶN.
                    ↓
         Gộp chung 1 nhánh feature/W4-ui-channel-toggles
                    ↓
              Mở PR → chờ Leader review + verify
```

Không phụ thuộc LLM-P1-1, RT-P1-1, hay MM-P1-1.

---

## 6. Acceptance Criteria

### UI-P2-1 — Toggle ASR/Object

- [ ] Button ASR không còn `disabled`, nhãn `"ASR: BẬT/TẮT"` (không còn `(W3)`).
- [ ] Button Object không còn `disabled`, nhãn `"Object: BẬT/TẮT"` (không còn `(W3)`).
- [ ] Click toggle ASR bật/tắt, style active/inactive giống OCR toggle.
- [ ] Click toggle Object bật/tắt, style active/inactive giống OCR toggle.
- [ ] Cả 2 toggle có `aria-pressed` cho accessibility.
- [ ] Default: cả ASR và Object = `true` (checked) khi khởi tạo.
- [ ] `normalizeSearchFilters` gửi `use_asr` trong request body khi filter có giá trị.
- [ ] `normalizeSearchFilters` gửi `use_objects` trong request body khi filter có giá trị.
- [ ] DevTools Network: POST `/api/search` body chứa `use_asr`/`use_objects` đúng theo toggle state.
- [ ] Tắt ASR toggle → search response `models_used` không chứa `asr_bm25`.
- [ ] `npm run lint` PASS.
- [ ] `npm run build` PASS.

### UI-P2-2 — Mock edge-of-video

- [ ] Scenario `edge-of-video` + frameId hợp lệ → `neighbors.after` có **< 5** frame.
- [ ] Scenario `edge-of-video` + không truyền frameId → giữ fixture gốc đúng.
- [ ] Scenario `full` + frameId hợp lệ → `neighbors.after` vẫn có thể đạt 5 frame (không bị giới hạn sai).
- [ ] Các scenario khác (`empty`, `frame-warning`, `frame-error`, `preview-unavailable`) không bị ảnh hưởng.
- [ ] Không crash khi frameId parse fail.

### Hygiene gate chung

- [ ] `npm run lint` PASS.
- [ ] `npm run build` PASS.
- [ ] `git diff --check` PASS (không trailing whitespace).
- [ ] Không thêm dependency mới.
- [ ] Không sửa file ngoài ownership (`backend/`, `pipelines/`, `scripts/`).
- [ ] Mỗi file code ≤200 dòng thay đổi.

---

## 7. Verify commands

```bash
# 1. Lint + build
cd frontend && npm run lint && npm run build

# 2. Git cleanliness
git diff --check

# 3. Runtime verify UI-P2-1 (manual — DevTools Network tab)
# POST /api/search body phải chứa use_asr / use_objects
# Toggle off ASR → models_used không chứa "asr_bm25"

# 4. Runtime verify UI-P2-2 (manual — mock mode)
# VITE_USE_MOCK=true VITE_W3_MOCK_SCENARIO=edge-of-video
# Mở modal frame → after strip ngắn (< 5 frames)
```

---

## 8. Risk Assessment

| Risk | Mức | Xử lý |
|---|---|---|
| Default filter thiếu `use_asr`/`use_objects` ở component cha | P1 | Kiểm tra nơi khởi tạo filters state, bổ sung default |
| Toggle bật nhưng body request không gửi | P1 | Verify DevTools Network mỗi lần toggle |
| Edge-of-video fix ảnh hưởng scenario khác | P2 | Guard condition chỉ cho `edge-of-video` scenario |
| Style inconsistent giữa 3 toggle buttons | P2 | Copy exact pattern từ OCR button |

---

## 9. PR Requirements

1. **Title:** `feat(ui): W4 UI-P2-1 unlock ASR/Object toggles + UI-P2-2 fix mock edge-of-video`
2. **Body phải chứa:**
   - Output `npm run lint` (exit 0).
   - Output `npm run build` (exit 0).
   - Output `git diff --check` (exit 0).
   - Screenshot/log DevTools Network cho mỗi toggle state.
   - **Dán output thật** — không mô tả, không tick `[x]` khi chưa có bằng chứng chạy thật.
3. **Không tự merge. Không tự ký APPROVED.**

---

## 10. Phê duyệt

| Vai trò | Tên | Quyết định | Ngày | Chữ ký/evidence |
|---|---|---|---|---|
| UI Engineer | Codex | APPROVED | 13/06/2026 | Implemented |
| Leader | | APPROVED | 13/06/2026 | User requested approval |
