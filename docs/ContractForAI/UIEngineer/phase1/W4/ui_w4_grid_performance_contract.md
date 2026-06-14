# CONTRACT — UI W4: Grid Performance + Quality Polish (Nhóm D)

> **Role:** UI Engineer
> **Phase:** 1 - Foundation | **Tuần:** W4
> **Nguồn:** TaskBrief `w4.md` rủi ro "Grid lag 100 item"; `M12_SearchUI.md` §23 + §84; `CodingStandard.md` §3.2 "virtualization khi >50 items"; `W4_RerankUI.md` Task 4.9 "grid smooth 100 items"
> **Nhánh:** `feature/W4-ui-shortcuts-submit`
> **Base:** `develop` (commit `5294013`)
> **Trạng thái:** APPROVED
> **Deadline:** 15/06/2026 (có thể trượt W5 nếu thời gian không đủ — QĐ-W4-3)

---

## 1. Mục tiêu và phạm vi

Quality/performance polish cho mock competition readiness:

1. **Grid Virtualization:** Đảm bảo grid hiển thị mượt 100 items bằng `react-window` (CodingStandard.md §3.2 yêu cầu "virtualization khi >50 items").
2. **Stats Bar nâng cấp:** Hiển thị trạng thái ASR/Object ON/OFF trong stats bar (hiện chỉ hiện OCR).
3. **Keyboard Hints UI:** Hiển thị shortcut hints ở footer hoặc panel phụ (UX improvement cho operator mới).

**Không làm trong contract này:**
- Không sửa backend, routes, API contract, pipelines, scripts.
- Không thêm thư viện ngoài `react-window` + `@types/react-window` (nếu chưa có).
- Không đụng file ngoài ownership.
- Score log UI thuộc Nhóm C contract (4.6e).

**Ưu tiên:** P2 — Nhóm D có thể trượt sang W5 nếu Nhóm B + C chưa xong.

---

## 2. Files và ước lượng

| File | Action | Ước lượng | Trách nhiệm |
|---|---|---|---|
| `frontend/src/components/ResultGrid.tsx` | **REWRITE** | ~80 dòng | Virtualized grid với `react-window` |
| `frontend/src/App.tsx` | MODIFY | ~15 dòng | Stats bar thêm ASR/Object indicator |
| `frontend/src/components/KeyboardHints.tsx` | **NEW** | ~50 dòng | Compact shortcut hints panel |

Tổng: **~145 dòng**, phân bổ 3 file → mỗi file ≤200 dòng thay đổi.

---

## 3. Grid Virtualization — Chi tiết kỹ thuật

### 3.1 Hiện trạng

- `ResultGrid.tsx` hiện 23 dòng, render tất cả items trong CSS grid bằng `results.map()`.
- Không virtual — với 100 items, tất cả DOM nodes được tạo cùng lúc.
- `CodingStandard.md` §3.2: "Grid phải dùng **virtualization** (react-window) khi >50 items."

### 3.2 Thư viện

- **Package:** `react-window` + `@types/react-window`.
- **Lý do:** `M12_SearchUI.md` §23 liệt kê `react-window` trong module tech stack. `CodingStandard.md` §3.2 yêu cầu rõ: "Grid phải dùng **virtualization** (react-window) khi >50 items".
- **⚠️ CẦN LEADER APPROVE** trước khi install — `TechStack.md` §270-292 (Frontend Approved Packages) hiện CHƯA liệt kê `react-window`. Tuy M12 §23 và CodingStandard §3.2 đều chỉ định react-window, danh sách approved chính thức chưa được cập nhật. Leader cần cập nhật `TechStack.md` khi approve.
- **Quy định:** VibeCode.md §4.1 + Rule.md §2 (cấm thêm dependency ngoài danh sách approved).
- Cài đặt:
  ```bash
  cd frontend && npm install react-window && npm install -D @types/react-window
  ```

### 3.3 Implementation

```typescript
// ResultGrid.tsx — rewrite với react-window

import { FixedSizeGrid as Grid } from "react-window";
import type { SearchResult } from "../types";
import FrameCard from "./FrameCard";

interface ResultGridProps {
  results: SearchResult[];
  onSelect: (result: SearchResult) => void;
  onSearchSimilar?: (result: SearchResult) => void;
  focusedIndex?: number;
}

// Tính số cột dựa trên container width
const COLUMN_WIDTH = 200; // minmax(180px, 1fr) → ~200px effective
const ROW_HEIGHT = 220;   // 150px image + 70px footer

export default function ResultGrid({
  results,
  onSelect,
  onSearchSimilar,
  focusedIndex,
}: ResultGridProps) {
  // Nếu ≤50 items → render trực tiếp (không virtual overhead)
  if (results.length <= 50) {
    return (
      <div
        className="grid gap-4"
        style={{
          gridTemplateColumns: "repeat(auto-fill, minmax(180px, 1fr))",
        }}
      >
        {results.map((result, index) => (
          <FrameCard
            key={result.frame_id}
            result={result}
            onClick={onSelect}
            onSearchSimilar={onSearchSimilar}
            isFocused={focusedIndex === index}
          />
        ))}
      </div>
    );
  }

  // >50 items → virtualized grid
  return (
    <AutoSizedVirtualGrid
      results={results}
      onSelect={onSelect}
      onSearchSimilar={onSearchSimilar}
      focusedIndex={focusedIndex}
    />
  );
}
```

### 3.4 AutoSizedVirtualGrid

- Dùng `useRef` + `ResizeObserver` để đo container width.
- Tính `columnCount = Math.floor(containerWidth / COLUMN_WIDTH)`.
- `rowCount = Math.ceil(results.length / columnCount)`.
- Mỗi cell render `FrameCard` tại index `rowIndex * columnCount + columnIndex`.

### 3.5 Lưu ý performance

- `FrameCard` phải được wrap trong `React.memo` (nếu chưa) để tránh re-render không cần thiết.
- Thumbnail images nên có `loading="lazy"` (đã có trong `ImageWithFallback`).
- Không preload thumbnails ngoài viewport.

---

## 4. Stats Bar nâng cấp

### 4.1 Hiện trạng

- `App.tsx` dòng 97-110: stats bar chỉ hiện `OCR ON/OFF`.
- Thiếu trạng thái ASR và Object (dù toggle đã hoạt động từ UI-P2-1).

### 4.2 Yêu cầu sửa

Thêm vào stats bar (sau OCR indicator):

```tsx
<span
  style={{
    fontWeight: 600,
    color: appliedFilters.use_asr ? "#16A34A" : "var(--text-muted)",
  }}
>
  ASR {appliedFilters.use_asr ? "ON" : "OFF"}
</span>
<span
  style={{
    fontWeight: 600,
    color: appliedFilters.use_objects ? "#16A34A" : "var(--text-muted)",
  }}
>
  Object {appliedFilters.use_objects ? "ON" : "OFF"}
</span>
```

---

## 5. Keyboard Hints Panel

### 5.1 Component `KeyboardHints`

- Compact panel hiện ở footer hoặc góc dưới phải.
- Collapse mặc định, expand khi click "⌨️ Phím tắt".
- Liệt kê shortcuts từ Task 4.5:

```
Ctrl+Enter / — Focus search
Enter        — Tìm kiếm / Submit answer
↑↓←→         — Di chuyển grid
Space        — Chọn frame
S            — Tìm tương tự
P            — Xem trước
[ ]          — Neighbor trước/sau
Esc          — Bỏ chọn / đóng modal
Ctrl+Z       — Undo submit
1-9          — Chọn nhanh
```

- Style: compact, `text-[10px]`, `font-label`, `var(--text-muted)`.
- Không block layout — `position: fixed` hoặc inline collapse.

---

## 6. Dependency

```
Nhóm D phụ thuộc Nhóm B (Task 4.5) cho:
  - ResultGrid nhận `focusedIndex` + `onSearchSimilar` props (từ contract Nhóm B)
  - KeyboardHints nội dung phụ thuộc shortcuts đã implement

Thứ tự: Nhóm B trước → Nhóm D sau.
```

---

## 7. Acceptance Criteria

### Grid Virtualization

- [ ] `react-window` + `@types/react-window` đã install trong `package.json` (**Leader approved + TechStack.md cập nhật**).
- [ ] Grid ≤50 items → render trực tiếp (CSS grid, không virtual).
- [ ] Grid >50 items → virtualized rendering (react-window `FixedSizeGrid`).
- [ ] Scroll mượt với 100 items (không lag visible).
- [ ] Resize window → grid responsive, tính lại số cột.
- [ ] `FrameCard` vẫn hoạt động đúng trong virtualized context (click, hover, keyboard focus).

### Stats Bar

- [ ] Stats bar hiện OCR, ASR, Object trạng thái ON/OFF.
- [ ] Màu xanh (#16A34A) khi ON, muted khi OFF.
- [ ] Chỉ hiện khi có search results.

### Keyboard Hints

- [ ] Panel hints hiển thị đúng shortcuts.
- [ ] Hints sync với Nhóm B: có `Enter` submit answer, `Esc`, `Ctrl+Z` ngoài các phím W4 chính.
- [ ] Collapse mặc định, expand khi click.
- [ ] Không block layout content.

### Hygiene gate chung

- [ ] `npm run lint` PASS.
- [ ] `npm run build` PASS.
- [ ] `git diff --check` PASS.
- [ ] Mỗi file code ≤200 dòng thay đổi.
- [ ] Không thêm dependency ngoài `react-window` + `@types/react-window` (**cần Leader approve + TechStack.md cập nhật**).
- [ ] Không sửa file ngoài ownership.
- [ ] Code trên nhánh `feature/W4-ui-shortcuts-submit`.

---

## 8. Verify commands

```bash
# 1. Verify dep (sau Leader approve + TechStack.md cập nhật)
cat frontend/package.json | grep react-window
# phải có "react-window" trong dependencies

# 2. Lint + build
cd frontend && npm run lint && npm run build

# 3. Git cleanliness
git diff --check

# 4. Runtime verify (manual)
# - Search query → 100 results (nếu có dữ liệu đủ)
# - Scroll grid → không lag, không frame drop
# - Resize window → grid responsive
# - Stats bar hiện OCR/ASR/Object ON/OFF đúng
# - Click "⌨️ Phím tắt" → expand hints panel
```

---

## 9. Risk Assessment

| Risk | Mức | Xử lý |
|---|---|---|
| `react-window` FixedSizeGrid không responsive | P1 | Dùng ResizeObserver + recalc columnCount |
| `react-window` chưa trong TechStack approved list | P1 | Cần Leader approve trước install; cập nhật TechStack.md |
| FrameCard re-render nhiều trong virtual | P2 | React.memo wrapper |
| Nhóm D bị trượt W5 | P2 | Acceptable theo QĐ-W4-3; grid hiện hoạt động (chỉ chưa tối ưu) |
| Thumbnail preload quá nhiều | P2 | `loading="lazy"` đã có; react-window chỉ render viewport |

---

## 10. Thứ tự thực hiện

```text
(Chờ Nhóm B hoàn thành)
1. npm install react-window @types/react-window
2. ResultGrid.tsx — rewrite virtualized
3. App.tsx — stats bar thêm ASR/Object
4. KeyboardHints.tsx — compact hints panel
5. QA matrix
```

Commit convention:
- `feat(ui): virtualize ResultGrid with react-window for 100+ items`
- `feat(ui): add ASR/Object indicators to stats bar`
- `feat(ui): add keyboard shortcuts hints panel`

---

## 11. Phê duyệt

| Vai trò | Tên | Quyết định | Ngày | Chữ ký/evidence |
|---|---|---|---|---|
| UI Engineer | Codex | APPROVED | 13/06/2026 | Implemented |
| Leader | | APPROVED | 13/06/2026 | User requested approval |
