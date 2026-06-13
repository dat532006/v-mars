# CONTRACT — UI W4: Keyboard Shortcuts + Search Similar (Nhóm B)

> **Role:** UI Engineer
> **Phase:** 1 - Foundation | **Tuần:** W4
> **Nguồn:** TaskBrief `w4.md` — Task 4.5, Task 4.7; `W4_RerankUI.md` §UI; `M12_SearchUI.md` §56-70; `CodingStandard.md` §3.2
> **Nhánh:** `feature/W4-ui-shortcuts-submit`
> **Base:** `develop` (commit `5294013`)
> **Trạng thái:** APPROVED
> **Deadline:** 15/06/2026

---

## 1. Mục tiêu và phạm vi

Implement 2 core features cho mock competition 16/6:

1. **Task 4.5 — Keyboard Shortcuts:** Cài đặt Mousetrap.js và tạo keyboard layer cho live operation. Tất cả shortcuts hoạt động, không xung đột input field.
2. **Task 4.7 — Search Similar UI:** Right-click frame → "Search Similar" hoặc phím `S`; gọi `POST /api/search/similar {frame_id, top_k}`; hiển thị kết quả trên grid.

**Không làm trong contract này:**
- Không sửa backend, routes, API contract, pipelines, scripts.
- Không thêm thư viện ngoài `mousetrap` + `@types/mousetrap`.
- Không refactor kiến trúc (Zustand store, routing).
- Không đụng file ngoài ownership (`backend/`, `pipelines/`, `scripts/`).
- Không làm submit workflow (thuộc contract riêng — Nhóm C).

---

## 2. Dependencies — Thư viện mới

### 2.1 Mousetrap.js

- **Package:** `mousetrap` (JS) + `@types/mousetrap` (TS types).
- **Lý do:** TaskBrief w4.md chỉ định rõ "Install Mousetrap.js". M12_SearchUI.md §24 liệt kê Mousetrap.js trong approved tech stack. CodingStandard.md §3.2 yêu cầu keyboard shortcuts hoạt động.
- **Verify approve:** Kiểm tra `package.json` SAU khi install, không thêm package khác.
- **Cài đặt:**
  ```bash
  cd frontend && npm install mousetrap && npm install -D @types/mousetrap
  ```
- **⚠️ CẦN LEADER APPROVE** trước khi install — `TechStack.md` §270-292 (Frontend Approved Packages) hiện CHƯA liệt kê `mousetrap`. M12 §24 ghi trong module tech stack nhưng chưa được đưa vào danh sách approved chính thức. Leader cần cập nhật `TechStack.md` khi approve.
- **Quy định:** VibeCode.md §4.1 "Cấm Import Lậu" + Rule.md §2 "DO NOT introduce new frameworks without explicit approval".

---

## 3. Files và ước lượng

| File | Action | Ước lượng | Trách nhiệm |
|---|---|---|---|
| `frontend/src/hooks/useKeyboardShortcuts.ts` | **NEW** | ~120 dòng | Hook quản lý tất cả shortcuts + guard logic |
| `frontend/src/hooks/useSearchSimilar.ts` | **NEW** | ~60 dòng | Hook gọi `POST /api/search/similar` |
| `frontend/src/components/FrameCard.tsx` | MODIFY | ~15 dòng | Thêm context menu + `onSearchSimilar` callback |
| `frontend/src/components/ResultGrid.tsx` | MODIFY | ~10 dòng | Truyền `onSearchSimilar` xuống FrameCard |
| `frontend/src/App.tsx` | MODIFY | ~30 dòng | Mount hook shortcuts + search similar state + handler |
| `frontend/src/types/index.ts` | MODIFY | ~5 dòng | Thêm `SimilarSearchResponse` type (nếu cần) |

Tổng: **~240 dòng code mới/sửa**, phân bổ qua 6 file → mỗi file ≤200 dòng thay đổi.

---

## 4. Task 4.5 — Keyboard Shortcuts: Chi tiết kỹ thuật

### 4.1 Hook `useKeyboardShortcuts`

```typescript
// frontend/src/hooks/useKeyboardShortcuts.ts
import Mousetrap from "mousetrap";
import { useEffect, useCallback } from "react";

interface KeyboardActions {
  onFocusSearch: () => void;         // Ctrl+Enter, /
  onSubmitSearch: () => void;        // Enter (khi search focused)
  onSubmitAnswer: () => void;        // Enter (khi frame selected — M12 §64)
  onNavigateGrid: (dir: "up" | "down" | "left" | "right") => void;
  onSelectFrame: () => void;         // Space
  onSearchSimilar: () => void;       // S
  onTogglePreview: () => void;       // P
  onTemporalPrev: () => void;        // [
  onTemporalNext: () => void;        // ]
  onClearSelection: () => void;      // Esc (M12 §68)
  onUndoSubmit: () => void;          // Ctrl+Z (M12 §70)
  onQuickSelect: (n: number) => void; // 1-9
}

export default function useKeyboardShortcuts(
  actions: KeyboardActions,
  enabled: boolean = true,
): void {
  // ...bind/unbind Mousetrap trong useEffect
  // ...guard: không trigger khi focus trên input/textarea/contenteditable
}
```

### 4.2 Danh sách Shortcuts (theo M12_SearchUI.md §56-70)

| Shortcut | Action | Guard |
|----------|--------|-------|
| `ctrl+enter`, `/` | Focus search box | Không trigger khi đang gõ input |
| `enter` | Submit search (khi search box focused) HOẶC Submit answer (khi frame selected — M12 §64) | Context-dependent |
| `up`, `down`, `left`, `right` | Navigate grid items | Không trigger khi input focused |
| `space` | Select/deselect current frame | Không trigger khi input focused |
| `s` | Search similar cho frame đang chọn | Không trigger khi input focused |
| `p` | Toggle preview modal | Không trigger khi input focused |
| `[` | Temporal previous (đồng bộ W3 T0.2) | Không trigger khi input focused |
| `]` | Temporal next (đồng bộ W3 T0.2) | Không trigger khi input focused |
| `esc` | Clear selection / đóng modal (M12 §68) | Hoạt động mọi nơi |
| `ctrl+z` | Undo last submit (M12 §70) | Chỉ khi không focus input/textarea/contenteditable để không hijack native undo |
| `1`-`9` | Quick select frame theo rank | Không trigger khi input focused |

### 4.3 Guard focus — chống xung đột input

```typescript
// Mousetrap có class extension stopCallback.
// Override global stopCallback để cho phép Ctrl+Enter / Escape trong input,
// nhưng chặn single-key shortcuts và Ctrl+Z khi user đang gõ.
Mousetrap.prototype.stopCallback = function (
  _e: KeyboardEvent,
  element: HTMLElement,
  combo: string,
): boolean {
  const isTypingTarget =
    element.tagName === "INPUT" ||
    element.tagName === "TEXTAREA" ||
    element.tagName === "SELECT" ||
    element.isContentEditable;

  // Cho phép focus/close shortcut trong input. Không cho Ctrl+Z vì phải giữ native text undo.
  if (combo === "ctrl+enter" || combo === "mod+enter" || combo === "esc" || combo === "escape") {
    return false;
  }
  if (isTypingTarget) {
    return true; // chặn shortcut
  }
  return false; // cho phép
};
```

### 4.4 Grid navigation state

- Dùng `focusedIndex` state trong App (hoặc custom hook) để track frame đang focus.
- Arrow keys thay đổi `focusedIndex`; `FrameCard` tại index đó nhận visual highlight.
- `Space` trên `focusedIndex` → gọi `onSelect(results[focusedIndex])`.
- `Enter` khi frame selected (modal mở) → trigger submit answer (delegate đến Nhóm C `SubmitPanel`).
- `Enter` khi search focused → submit search (hành vi hiện tại).
- `Esc` → đóng modal nếu mở; nếu modal đóng → clear `focusedIndex` / selection.
- `Ctrl+Z` → trigger undo last submit (delegate đến Nhóm C `useSubmit.undoLast`) chỉ khi không focus input/textarea/contenteditable.
- `1-9` → `onSelect(results[n-1])` nếu index hợp lệ.

### 4.5 Tích hợp với W3 temporal `[` `]`

- `[` và `]` khi modal FramePreview đang mở → delegate xuống `TemporalNav` (đã có handler W3).
- Khi modal đóng → `[` `]` không hoạt động (không navigate gì khi không có context).
- Không tạo handler mới cho temporal — tái sử dụng lifecycle W3.

### 4.6 Lifecycle cleanup

```typescript
useEffect(() => {
  if (!enabled) return;
  const bindings: Array<[string | string[], () => void]> = [
    [["ctrl+enter", "mod+enter"], actions.onFocusSearch],
    ["/", actions.onFocusSearch],
    // ... bind tất cả combo còn lại
  ];
  bindings.forEach(([combo, handler]) => Mousetrap.bind(combo, handler));
  return () => {
    bindings.forEach(([combo]) => Mousetrap.unbind(combo)); // cleanup đúng các combo của hook
  };
}, [enabled, actions]);
```

---

## 5. Task 4.7 — Search Similar UI: Chi tiết kỹ thuật

### 5.1 Hook `useSearchSimilar`

```typescript
// frontend/src/hooks/useSearchSimilar.ts
import { useState, useCallback } from "react";
import { apiClient } from "../utils/api";
import type { SearchResult } from "../types";

interface UseSearchSimilarReturn {
  similarResults: SearchResult[];
  similarLoading: boolean;
  similarError: string | null;
  searchSimilar: (frameId: string, topK?: number) => Promise<void>;
  clearSimilar: () => void;
}
```

### 5.2 API call

Theo `api_contract.md` §4:

```typescript
const searchSimilar = useCallback(async (frameId: string, topK = 50) => {
  setSimilarLoading(true);
  setSimilarError(null);
  try {
    const response = await apiClient.post("/api/search/similar", {
      frame_id: frameId,
      top_k: topK,
      model: "openclip",
    });
    if (response.data.success) {
      setSimilarResults(response.data.data?.results ?? []);
    } else {
      setSimilarError(response.data.message || "Search similar failed");
    }
  } catch (err) {
    setSimilarError(err instanceof Error ? err.message : "Network error");
  } finally {
    setSimilarLoading(false);
  }
}, []);
```

### 5.3 Context menu trên FrameCard

```typescript
// FrameCard.tsx — thêm props
interface FrameCardProps {
  result: SearchResult;
  onClick: (result: SearchResult) => void;
  onSearchSimilar?: (result: SearchResult) => void;  // NEW
  isFocused?: boolean;  // NEW — cho keyboard nav highlight
}

// Thêm handler right-click
const handleContextMenu = (e: React.MouseEvent) => {
  e.preventDefault();
  onSearchSimilar?.(result);
};
```

- Right-click → gọi `onSearchSimilar` trực tiếp (không hiện custom context menu UI — giữ đơn giản cho mock).
- Phím `S` (từ hook shortcuts) → gọi `searchSimilar` cho frame đang `focusedIndex` hoặc `selected`.

### 5.4 Hiển thị kết quả similar

- Khi `similarResults.length > 0`: hiển thị trên cùng `MainStatePanel` grid (thay thế search results tạm) với header "SIMILAR RESULTS" + nút "← Quay lại kết quả search".
- Khi user click "Quay lại" hoặc search mới → `clearSimilar()` → khôi phục search results gốc.
- Similar results dùng chung `ResultGrid` component (không tạo grid mới).

### 5.5 State management trong App

```typescript
// App.tsx — thêm state
const { similarResults, similarLoading, similarError, searchSimilar, clearSimilar }
  = useSearchSimilar();

// Quyết định hiển thị results nào
const displayResults = similarResults.length > 0 ? similarResults : results;
const isSimilarMode = similarResults.length > 0;
```

---

## 6. Dependency cross-task

```
Task 4.5 (Shortcuts)
    ├── Guard focus: không xung đột SearchBox input
    ├── Grid nav: focusedIndex state
    ├── `S` key → triggers Task 4.7 search similar
    ├── `[` `]` → delegates to W3 TemporalNav
    └── `P` → toggles FramePreview modal

Task 4.7 (Search Similar)
    ├── Right-click FrameCard → onSearchSimilar
    ├── `S` key (from 4.5) → onSearchSimilar
    └── Display on shared ResultGrid

Thứ tự: 4.5 trước → 4.7 sau (4.7 dùng `S` key từ 4.5)
```

---

## 7. API Dependencies

| Endpoint | Trạng thái | Ghi chú |
|---|---|---|
| `POST /api/search/similar` | ✅ Implemented skeleton | Real vector behavior phụ thuộc FAISS artifacts. Mock-first nếu chưa chạy thật. |

Không bị chặn bởi backend.

---

## 8. Acceptance Criteria

### Task 4.5 — Keyboard Shortcuts

- [ ] `mousetrap` + `@types/mousetrap` đã install trong `package.json` (Leader approved + TechStack.md cập nhật).
- [ ] `Ctrl+Enter` hoặc `/` → focus vào search box.
- [ ] Arrow keys navigate grid; visual highlight trên frame đang focus.
- [ ] `Space` → select frame đang focus (mở FramePreview modal).
- [ ] `Enter` khi frame selected → trigger submit answer (delegate Nhóm C — M12 §64).
- [ ] `S` → trigger search similar cho frame đang focus/selected.
- [ ] `P` → toggle FramePreview modal (mở/đóng).
- [ ] `[` `]` → temporal navigation (khi modal đang mở, delegate W3 handler).
- [ ] `Esc` → đóng modal / clear selection (M12 §68).
- [ ] `Ctrl+Z` → undo last submit khi focus ngoài input/textarea/contenteditable (delegate Nhóm C — M12 §70).
- [ ] `1`-`9` → quick select frame theo rank.
- [ ] **Guard:** Gõ text trong SearchBox KHÔNG trigger single-key shortcuts (`S`, `P`, `1-9`, Space, arrows).
- [ ] **Guard:** `Ctrl+Enter` và `Esc` VẪN hoạt động khi focus trong SearchBox.
- [ ] **Guard:** `Ctrl+Z` KHÔNG bị hook bắt khi focus trong SearchBox/textarea/contenteditable; native text undo vẫn hoạt động.
- [ ] Không crash khi không có results (empty grid).

### Task 4.7 — Search Similar UI

- [ ] Right-click frame trong grid → trigger search similar.
- [ ] Phím `S` khi có frame focused → trigger search similar.
- [ ] API `POST /api/search/similar` được gọi đúng format (`frame_id`, `top_k`, `model`).
- [ ] Kết quả similar hiển thị trên grid (shared `ResultGrid`).
- [ ] Header panel đổi thành "SIMILAR RESULTS" khi ở similar mode.
- [ ] Có nút "← Quay lại" để khôi phục search results gốc.
- [ ] Search mới tự động clear similar results.
- [ ] Loading state hiển thị khi đang fetch similar.
- [ ] Error state hiển thị khi API fail.
- [ ] API skeleton trả empty → hiển thị "Không tìm thấy kết quả tương tự".

### Hygiene gate chung

- [ ] `npm run lint` PASS.
- [ ] `npm run build` PASS.
- [ ] `git diff --check` PASS (không trailing whitespace).
- [ ] Mỗi file code ≤200 dòng thay đổi.
- [ ] Không thêm dependency ngoài `mousetrap` + `@types/mousetrap`.
- [ ] Không sửa file ngoài ownership (`backend/`, `pipelines/`, `scripts/`).
- [ ] Code trên nhánh `feature/W4-ui-shortcuts-submit`.

---

## 9. Verify commands

```bash
# 1. Verify dep approved
cat frontend/package.json | grep mousetrap
# phải có "mousetrap" trong dependencies

# 2. Lint + build
cd frontend && npm run lint && npm run build

# 3. Git cleanliness
git diff --check

# 4. Runtime verify (manual)
# - Mở UI, gõ query "xe máy", Enter → results
# - Nhấn Arrow keys → highlight di chuyển trên grid
# - Nhấn Space → mở modal frame đang highlight
# - Nhấn Esc → đóng modal
# - Nhấn Ctrl+Z khi focus ngoài input → undo last submit
# - Gõ trong SearchBox rồi nhấn Ctrl+Z → undo text trong input, KHÔNG undo submit
# - Nhấn S → search similar cho frame highlighted
# - Gõ text trong SearchBox → S, P, 1-9 KHÔNG trigger shortcuts
# - Ctrl+Enter trong SearchBox → submit search
# - Right-click frame → search similar trigger
# - Nhấn "← Quay lại" → khôi phục search results
```

---

## 10. Risk Assessment

| Risk | Mức | Xử lý |
|---|---|---|
| Mousetrap dep chưa approve | P0 | Verify package.json + Leader approve trước khi install |
| Shortcut xung đột input field | P1 | Override `stopCallback` — guard focus (§4.3) |
| Grid navigation lag 100 items | P1 | `focusedIndex` chỉ thay đổi state, không re-render toàn grid |
| Similar API skeleton trả empty | P2 | Hiển thị empty state, không crash |
| `S` key trigger khi chưa có frame selected | P2 | Guard: chỉ trigger khi `focusedIndex >= 0` hoặc có `selected` |
| Mousetrap cleanup không đầy đủ | P2 | `Mousetrap.unbind()` đúng danh sách combo hook đã bind |

---

## 11. Thứ tự thực hiện

```text
1. Leader approve dep mousetrap
   → npm install mousetrap @types/mousetrap
2. Tạo useKeyboardShortcuts.ts (hook + guard)
3. Tạo useSearchSimilar.ts (hook API call)
4. MODIFY FrameCard.tsx (context menu + isFocused)
5. MODIFY ResultGrid.tsx (pass onSearchSimilar)
6. MODIFY App.tsx (mount hooks + similar state + handlers)
7. Full QA matrix
```

Mỗi micro-task:
1. Code ≤200 dòng/file/lần.
2. Lint/build sau mỗi nhóm logic.
3. Commit convention:
   - `feat(ui): add keyboard shortcuts layer with Mousetrap`
   - `feat(ui): add search similar hook and context menu`
   - `feat(ui): integrate shortcuts and similar into App`

---

## 12. Phê duyệt

| Vai trò | Tên | Quyết định | Ngày | Chữ ký/evidence |
|---|---|---|---|---|
| UI Engineer | Codex | APPROVED | 13/06/2026 | Implemented |
| Leader | | APPROVED | 13/06/2026 | User requested approval |
