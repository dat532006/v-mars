# CONTRACT — UI Light Operator Layout Refactor

> **Role:** UI Engineer
> **Phase:** 1 — Foundation | **Tuần:** W1 (break task)
> **Type:** Break Task (P2 — Layout thiên demo page, palette không phù hợp operator)
> **Nguồn:** Review finding P2 từ `ui_w1_search_grid_contract.md` §9 dòng 508
> **Nhánh:** `fix/W1-ui-light-operator-layout`
> **Ngày tạo contract:** 2026-05-21
> **Trạng thái:** ✅ APPROVED (v1 — 2026-05-21)

---

## 0. Tài liệu đã đọc & đối chiếu

| # | File | ✅ | Đối chiếu |
|---|------|----|-----------|
| 1 | `docs/VibeCode.md` | ✅ | Bước 2: Contract bắt buộc; Bước 3: Luật 200 dòng; Bước 4: Cấm import lậu |
| 2 | `docs/Conventions/CodingStandard.md` | ✅ | §3: React component structure, Tailwind CSS |
| 3 | `docs/Conventions/Rule.md` | ✅ | §2: Approved stack (React+Vite+Tailwind); §5: Error handling |
| 4 | `docs/Conventions/WorkFlow.md` | ✅ | Definition of Done: lint pass, UI hiển thị đúng |
| 5 | `docs/Architecture/api_contract.md` | ✅ | Không thay đổi API |
| 6 | `docs/Modules/3.InterfaceLayer/M12_SearchUI.md` | ✅ | Layout reference |
| 7 | `design.md` (Glassline) | ✅ | **Giữ nguyên toàn bộ Glassline tokens** |
| 8 | `docs/ContractForAI/UIEngineer/phase1/W1/ui_w1_search_grid_contract.md` | ✅ | Contract gốc W1 v3 |
| 9 | `docs/ContractForAI/UIEngineer/break_task/fix_w1_p1p2_review_findings_contract.md` | ✅ | Fix P1/P2 đã approved |

### Đối chiếu design.md Glassline — Token mapping

Contract này **giữ nguyên** `design.md`. Palette Glassline đã là light-ready:

| Token | Giá trị Glassline | Vai trò trong light layout |
|-------|-------------------|---------------------------|
| `primary` | `#0F1419` | Text chính (đen gần tuyệt đối → contrast cao trên nền trắng) |
| `secondary` | `#4A5568` | Text phụ, metadata, border |
| `tertiary` | `#2C5EF5` | Accent duy nhất — CTA, selected, focus |
| `neutral` | `#F1F3F5` | Page background (xám gần trắng) |
| `surface` | `#FFFFFF` | Card/panel background |
| `on-primary` | `#FFFFFF` | Text trên accent button |

> **Quan trọng:** UI hiện tại đang dùng palette `Neon Arcade` (`index.css` L9-14) với `--color-primary: #F6EEFF`, `--color-neutral: #140A1F` — **hoàn toàn sai** so với `design.md`. Contract này sửa lại đúng Glassline.

---

## 1. Tổng quan — Vấn đề & Mục tiêu

### Vấn đề hiện tại

`index.css` đang dùng palette **Neon Arcade** (tím đậm/hồng neon), không khớp `design.md` Glassline:

```
Hiện tại (SAI):                  design.md (ĐÚNG):
--color-primary: #F6EEFF         primary: #0F1419
--color-secondary: #8B7AA5       secondary: #4A5568
--color-tertiary: #FF3DCA        tertiary: #2C5EF5
--color-neutral: #140A1F         neutral: #F1F3F5
--color-surface: #1E1330         surface: #FFFFFF
```

### Mục tiêu

1. Sửa CSS tokens về đúng Glassline (`design.md`).
2. Chuyển font từ Google Fonts external sang system font stack chạy offline.
3. Chuyển layout header: search input cùng hàng logo, bỏ nav `Search`/`Docs`.
4. Grid desktop `7fr 3fr`, `align-items: stretch`.
5. Giữ nguyên toàn bộ logic, API, data, state rendering.

---

## 2. Checklist Plan chi tiết

### G1 — CSS tokens & font (index.css)

**File:** `frontend/src/index.css` — `[MODIFY]`
**Dòng thay đổi:** ~40 dòng (toàn file 77 dòng)

- [ ] Xóa `@import url('https://fonts.googleapis.com/...')` (Space Grotesk/Space Mono)
- [ ] Sửa tất cả CSS variable về đúng Glassline tokens
- [ ] Đổi `--font-display` sang system font stack local
- [ ] Đổi `--font-label` sang system mono font stack local
- [ ] Sửa `--rounded-*` về đúng `design.md` (sm:6px, md:10px, lg:16px)
- [ ] Thêm derived tokens cho light theme (border, muted, danger)
- [ ] Sửa animation skeleton từ màu tím sang màu gray neutral

**Code skeleton — index.css mới:**

```css
@import "tailwindcss";

:root {
  /* ═══ Glassline tokens (design.md) ═══ */
  --color-primary: #0F1419;
  --color-secondary: #4A5568;
  --color-tertiary: #2C5EF5;
  --color-neutral: #F1F3F5;
  --color-surface: #FFFFFF;
  --color-on-primary: #FFFFFF;

  /* Derived tokens */
  --text-muted: #718096;
  --border-subtle: #E2E8F0;
  --surface-elevated: #F7FAFC;

  /* Error tokens */
  --danger-bg: #FEF2F2;
  --danger-border: #FECACA;
  --danger-text: #DC2626;

  /* Border radius (design.md) */
  --rounded-sm: 6px;
  --rounded-md: 10px;
  --rounded-lg: 16px;

  /* Typography — system font stack (offline-first) */
  --font-display: system-ui, -apple-system, BlinkMacSystemFont,
    "Segoe UI", Roboto, sans-serif;
  --font-label: ui-monospace, SFMono-Regular, Menlo, Monaco,
    Consolas, "Liberation Mono", monospace;

  font-family: var(--font-display);
  color: var(--color-primary);
  background-color: var(--color-neutral);
}
```

---

### G2 — Header refactor (App.tsx — TopNav → AppHeader)

**File:** `frontend/src/App.tsx` — `[MODIFY]`
**Dòng thay đổi:** ~80 dòng (thay TopNav + layout grid)

- [ ] Xóa component `TopNav` (L290-337)
- [ ] Thay bằng inline header trong `App` return JSX
- [ ] Header: logo V-MARS + SearchBox cùng hàng
- [ ] Bỏ nav items `Search`, `Dataset`, `Docs`
- [ ] Di chuyển `<SearchBox>` từ main vào header
- [ ] Header nền `surface` (#FFFFFF), border-bottom `border-subtle`
- [ ] Grid chuyển từ `minmax(0, 1fr) 340px` sang `7fr 3fr`
- [ ] Thêm `align-items: stretch` cho grid
- [ ] Sửa responsive breakpoint từ `768px` sang `1023px`
- [ ] Sửa idle state icon background từ rgba tím sang `--color-neutral`

**Lưu ý luật 200 dòng:** File App.tsx hiện 456 dòng. Thay đổi tập trung vào 3 vùng: TopNav (xóa ~48 dòng), header JSX mới (~25 dòng), grid style (~5 dòng), idle state (~3 dòng). Tổng net change ~80 dòng, trong giới hạn.

**Code skeleton — Header mới:**

```tsx
{/* AppHeader */}
<header
  style={{
    height: '72px',
    background: 'var(--color-surface)',
    borderBottom: '1px solid var(--border-subtle)',
  }}
>
  <div
    className="flex items-center gap-4 h-full mx-auto"
    style={{ maxWidth: '1280px', padding: '0 32px' }}
  >
    <div className="flex items-center gap-3 shrink-0">
      <span
        className="w-7 h-7 flex items-center justify-center"
        style={{
          background: 'var(--color-tertiary)',
          borderRadius: 'var(--rounded-sm)',
        }}
      >
        <span className="text-xs font-bold"
          style={{ color: 'var(--color-on-primary)' }}>■</span>
      </span>
      <span className="text-sm font-bold"
        style={{ color: 'var(--color-primary)', letterSpacing: '-0.02em' }}>
        V-MARS
      </span>
    </div>

    <SearchBox
      value={searchQuery}
      onChange={setSearchQuery}
      onSearch={handleSearch}
      loading={loading}
    />
  </div>
</header>
```

**Code skeleton — Grid:**

```tsx
<div
  className="flex-1"
  style={{
    display: 'grid',
    gridTemplateColumns: '7fr 3fr',
    gap: '32px',
    alignItems: 'stretch',
    minHeight: 'calc(100vh - 72px - 64px)',
  }}
  id="retrieval-workbench"
>
```

---

### G3 — SearchBox style update

**File:** `frontend/src/components/SearchBox.tsx` — `[MODIFY]`
**Dòng thay đổi:** ~15 dòng

- [ ] Xóa `marginTop: '40px'` (search giờ nằm trong header)
- [ ] Xóa `max-w-[920px] mx-auto` (search chiếm flex-1 trong header)
- [ ] Sửa height từ `60px` sang `48px`
- [ ] Sửa button width/height từ `60px` sang `48px`
- [ ] Giữ nguyên `aria-label="Tìm kiếm"`, icon-only button, controlled props

---

### G4 — FrameCard light adaptation

**File:** `frontend/src/components/FrameCard.tsx` — `[MODIFY]`
**Dòng thay đổi:** ~10 dòng

- [ ] Sửa rank badge background từ `rgba(20, 10, 31, 0.7)` sang `rgba(0, 0, 0, 0.6)`
- [ ] Sửa score badge background từ `rgba(30, 19, 48, 0.8)` sang `rgba(0, 0, 0, 0.65)`
- [ ] Các token CSS variable (`--color-surface`, `--border-subtle`, `--color-tertiary`) tự động đúng sau G1

---

### G5 — FramePreview light adaptation

**File:** `frontend/src/components/FramePreview.tsx` — `[MODIFY]`
**Dòng thay đổi:** ~5 dòng

- [ ] Sửa overlay background từ `rgba(20, 10, 31, 0.85)` sang `rgba(0, 0, 0, 0.5)`
- [ ] Các CSS variable tự động đúng sau G1

---

### G6 — QueryBatchPanel light adaptation

**File:** `frontend/src/components/QueryBatchPanel.tsx` — `[MODIFY]`
**Dòng thay đổi:** ~20 dòng

- [ ] Sửa `TYPE_CHIP_STYLES` — từ rgba tím sang Glassline neutral tones
- [ ] Sửa `STATUS_CHIP_STYLES` — dùng semantic colors (green/amber/blue/gray)
- [ ] Các CSS variable tự động đúng sau G1

**Code skeleton — Chip styles:**

```ts
const TYPE_CHIP_STYLES: Record<string, React.CSSProperties> = {
  kis: {
    background: '#F1F3F5',
    color: '#4A5568',
    border: '1px solid #E2E8F0',
  },
  qa: {
    background: '#EBF5FF',
    color: '#2C5EF5',
    border: '1px solid #BFD4FE',
  },
};

const STATUS_CHIP_STYLES: Record<string, React.CSSProperties> = {
  todo: {
    background: '#F1F3F5',
    color: '#718096',
    border: '1px solid #E2E8F0',
  },
  searching: {
    background: '#EBF5FF',
    color: '#2C5EF5',
    border: '1px solid #BFD4FE',
  },
  selected: {
    background: '#F0FFF4',
    color: '#16A34A',
    border: '1px solid #BBF7D0',
  },
  exported: {
    background: '#F1F3F5',
    color: '#4A5568',
    border: '1px solid #E2E8F0',
  },
};
```

---

### Tổng hợp files

| File | Action | Dòng thay đổi |
|------|--------|----------------|
| `frontend/src/index.css` | `[MODIFY]` | ~40 |
| `frontend/src/App.tsx` | `[MODIFY]` | ~80 |
| `frontend/src/components/SearchBox.tsx` | `[MODIFY]` | ~15 |
| `frontend/src/components/FrameCard.tsx` | `[MODIFY]` | ~10 |
| `frontend/src/components/FramePreview.tsx` | `[MODIFY]` | ~5 |
| `frontend/src/components/QueryBatchPanel.tsx` | `[MODIFY]` | ~20 |

**Tổng:** ~170 dòng thay đổi phân bổ 6 files. Không file nào vượt 200 dòng.

**Không có file `[NEW]`.**

---

## 3. Risk Assessment

| Rủi ro | Xác suất | Ảnh hưởng | Xử lý |
|--------|----------|-----------|-------|
| Glassline neutral `#F1F3F5` làm card trắng trên nền gần trắng thiếu phân biệt | Thấp | Card bị "chìm" | Card dùng `surface: #FFFFFF` + `border: #E2E8F0` → tạo contrast đủ |
| System font stack render khác nhau giữa OS | Thấp | Khác biệt visual nhỏ | System font được thiết kế readable trên mỗi OS; không ảnh hưởng layout |
| App.tsx refactor vượt 200 dòng | Thấp | Vi phạm VibeCode §3 | Đã ước lượng ~80 dòng net change; TopNav xóa bớt 48 dòng |
| Tailwind utility classes conflict với CSS variable mới | Rất thấp | Style lệch | Components dùng inline style với CSS variables, không phụ thuộc Tailwind colors |
| Responsive breakpoint đổi từ 768→1023 gây layout shift | Thấp | Mobile/tablet xấu | Test trên 768-1024px range |

---

## 4. Dependencies

| Chờ | Từ ai | Khi nào | Ảnh hưởng |
|-----|-------|---------|-----------|
| Không | — | — | Tất cả thay đổi đều self-contained, chỉ sửa CSS/layout |

---

## 5. Phạm vi KHÔNG được thay đổi

Tuân thủ VibeCode §4 và Rule.md §4:

- ❌ API endpoint, data model, search logic
- ❌ `useSearch.ts` hook logic
- ❌ `ImageWithFallback.tsx` (vừa fix P1)
- ❌ `ResultGrid.tsx` logic
- ❌ Query sample data (`MOCK_QUERIES`)
- ❌ State rendering priority (error > loading > success > empty)
- ❌ `design.md` — giữ nguyên 100%
- ❌ Backend connection, payload, response parsing

---

## 6. Acceptance Criteria

### Visual

- [ ] Nền page là `#F1F3F5` (Glassline neutral)
- [ ] Card/panel nền `#FFFFFF` (Glassline surface)
- [ ] Border card là `#E2E8F0`
- [ ] Text chính `#0F1419` — contrast ratio ≥ 12:1 trên white
- [ ] Text phụ `#4A5568` — contrast ratio ≥ 5:1 trên white
- [ ] Accent duy nhất `#2C5EF5` — chỉ cho CTA/selected/focus
- [ ] Không còn nền tím đậm (`#140A1F`)
- [ ] Không còn accent hồng neon (`#FF3DCA`)
- [ ] Không còn Google Fonts external import

### Layout

- [ ] Header: logo V-MARS + search input cùng hàng desktop
- [ ] Header nền trắng, border-bottom xám
- [ ] Không còn nav items `Search`, `Docs`
- [ ] Desktop grid: `7fr 3fr`, panels bằng chiều cao
- [ ] Mobile (< 1024px): 1 cột, Results trên QueryPanel
- [ ] Không horizontal overflow trên mobile

### Logic (không đổi)

- [ ] Search hoạt động đúng
- [ ] Error/Loading/Empty/Result không render đồng thời
- [ ] Click query batch → sync text vào search input
- [ ] Click thumbnail → preview modal
- [ ] `aria-label="Tìm kiếm"` vẫn có trên search button

### Build

- [ ] `npm run dev` — chạy được, không error console
- [ ] `npm run build` — pass
- [ ] `npm run lint` — pass (nếu có script)

---

## 7. Thứ tự thực hiện

```
G1 (CSS tokens) → G2 (App.tsx header+grid) → G3 (SearchBox) → G4 (FrameCard) → G5 (FramePreview) → G6 (QueryBatchPanel) → Verify
```

---

## 8. Push Protocol

1. **Lint:** `npm run lint` — không lỗi đỏ
2. **Build:** `npm run build` — pass
3. **Branch:** `fix/W1-ui-light-operator-layout`
4. **Commit convention:**
   - `refactor(ui): Sửa CSS tokens về đúng Glassline design.md`
   - `refactor(ui): Chuyển header layout — search cùng hàng logo, bỏ nav`
   - `refactor(ui): Cập nhật components cho light operator theme`

---

## 9. Revision Log

| Version | Ngày | Thay đổi |
|---------|------|----------|
| v1 | 2026-05-21 | Contract ban đầu. Giữ nguyên design.md Glassline tokens. Font chuyển sang system stack offline. |
