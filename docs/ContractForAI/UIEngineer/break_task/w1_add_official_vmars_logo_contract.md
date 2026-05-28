# CONTRACT — V-MARS Official Logo Integration

> **Role:** UI Engineer  
> **Phase:** 1 — Foundation | **Tuần:** W1 / Brand polish  
> **Type:** Break Task / Brand Integration  
> **Nguồn:** Logo V-MARS đã được tách thành brand assets + cấu trúc mẫu contract `Pasted markdown(20).md`  
> **Nhánh:** `fix/W1-add-official-vmars-logo`  
> **Ngày tạo contract:** 2026-05-21  
> **Trạng thái:** ✅ APPROVED (v1 — 2026-05-21)  

---

## 0. Tài liệu & asset đã đọc / đối chiếu

| # | File / Asset | Trạng thái | Mục đích đối chiếu |
|---|-------------|------------|--------------------|
| 1 | `docs/VibeCode.md` | ✅ Đã đọc | Luật contract, luật 200 dòng, cấm import lậu |
| 2 | `docs/Conventions/CodingStandard.md` | ✅ Đã đọc | Quy chuẩn React component, Tailwind, cấu trúc file |
| 3 | `docs/Conventions/Rule.md` | ✅ Đã đọc | Approved stack, error handling, không đổi logic ngoài scope |
| 4 | `docs/Conventions/WorkFlow.md` | ✅ Đã đọc | Definition of Done, lint/build pass |
| 5 | `design.md` | ✅ Đã đọc | Giữ đúng Glassline tokens, không tự đổi palette |
| 6 | `frontend/src/App.tsx` | ✅ Đã đối chiếu | Header hiện tại đang dùng text/logo placeholder |
| 7 | `frontend/src/index.css` | ✅ Đã đối chiếu | Kiểm tra token, font, background để logo hiển thị đúng |
| 8 | `public/brand/vmars-logo-header-transparent.png` | ✅ Đã đối chiếu | Nguồn: `/brand/vmars-logo-header-transparent.png` |
| 9 | `public/brand/vmars-logo-mark-transparent.png` | ✅ Đã đối chiếu | Nguồn: `/brand/vmars-logo-mark-transparent.png` |
| 10 | `public/brand/vmars-logo-horizontal-transparent.png` | ✅ Đã đối chiếu | Nguồn: `/brand/vmars-logo-horizontal-transparent.png` |
| 11 | `public/brand/favicon.ico` | ✅ Đã đối chiếu | Nguồn: `/brand/favicon.ico` |

### Đối chiếu quy định dự án với contract

- **Luật 200 dòng code (VibeCode.md §Bước 3):** Toàn bộ thay đổi React logic cực kỳ nhỏ (~50 dòng cho component mới, ~20 dòng cho header). Tuyệt đối tuân thủ giới hạn 200 dòng/file.
- **Không import lậu (Rule.md §4.1):** Hoàn toàn sử dụng standard React/img elements, không cài thêm dependency nào ngoài project.
- **Asset path (VibeCode.md & Rule.md):** Sử dụng các relative path trong Vite public (`/brand/...`), không sử dụng `/mnt/data/` hay relative import từ public.
- **Tôn trọng layout Glassline (design.md):** Giữ nguyên header height, container, search input layout hiện tại. Không thêm glow/neon/shadow mạnh vào logo.

---

## 1. Tổng quan — Vấn đề & mục tiêu

### 1.1 Vấn đề hiện tại
UI V-MARS hiện chưa dùng logo chính thức. Header đang dùng text logo tự dựng và biểu tượng icon placeholder (hình vuông màu cobalt). Điều này làm UI thiếu tính nhận diện thương hiệu.

### 1.2 Mục tiêu
Tích hợp bộ logo V-MARS đã tách thành asset chính thức vào frontend theo hướng production-ready:
1. Thêm brand assets vào `frontend/public/brand/`.
2. Tạo component `AppLogo` dùng lại được.
3. Thay logo/header placeholder trong `App.tsx` bằng logo chính thức.
4. Cập nhật favicon trong `index.html`.
5. Tạo docs brand guideline trong `docs/branding/vmars-logo-guidelines.md`.
6. Tuyệt đối không thay đổi search logic, API, data flow, query panel.

---

## 2. Checklist Plan chi tiết

### G1 — Copy brand assets vào public folder
- [x] Tạo thư mục `frontend/public/brand` nếu chưa tồn tại.
- [x] Copy các asset chính thức từ `/home/minhng/AI_Challenge/v-mars/brand` sang `frontend/public/brand/`.
- [x] Đảm bảo file được copy thành công và Vite có thể truy cập được thông qua url `/brand/<filename>`.

### G2 — Tạo component AppLogo dùng lại
**File:** `frontend/src/components/brand/AppLogo.tsx` — `[NEW]` (~60 lines)
- Variant support: `'header' | 'mark' | 'horizontal'`.
- Compact mode support for mobile layout.
- `alt="V-MARS"`, `aria-label="V-MARS"` for accessibility.

**Code skeleton:**
```tsx
type AppLogoVariant = 'header' | 'mark' | 'horizontal';

type AppLogoProps = {
  variant?: AppLogoVariant;
  compact?: boolean;
  className?: string;
  imageClassName?: string;
};

const LOGO_SRC: Record<AppLogoVariant, string> = {
  header: '/brand/vmars-logo-header-transparent.png',
  mark: '/brand/vmars-logo-mark-transparent.png',
  horizontal: '/brand/vmars-logo-horizontal-transparent.png',
};

const LOGO_SIZE_CLASS: Record<AppLogoVariant, string> = {
  header: 'h-10 w-auto',
  mark: 'h-9 w-9',
  horizontal: 'h-14 w-auto',
};

export function AppLogo({
  variant = 'header',
  compact = false,
  className = '',
  imageClassName = '',
}: AppLogoProps) {
  const resolvedVariant: AppLogoVariant = compact ? 'mark' : variant;

  return (
    <div
      className={`flex items-center shrink-0 ${className}`}
      aria-label="V-MARS"
    >
      <img
        src={LOGO_SRC[resolvedVariant]}
        alt="V-MARS"
        className={`${LOGO_SIZE_CLASS[resolvedVariant]} object-contain ${imageClassName}`}
        draggable={false}
      />
    </div>
  );
}
```

### G3 — Thay header placeholder bằng logo chính thức
**File:** `frontend/src/App.tsx` — `[MODIFY]` (~15-20 lines)
- Import `AppLogo` từ `./components/brand/AppLogo`.
- Thay thế block placeholder:
```tsx
// Trước
<div className="flex items-center gap-3 shrink-0">
  <span className="w-7 h-7 flex items-center justify-center" ...>■</span>
  <span>V-MARS</span>
</div>

// Sau
<AppLogo variant="header" className="hidden sm:flex" />
<AppLogo variant="mark" className="flex sm:hidden" />
```
- Đảm bảo search box cùng dòng trên desktop.

### G4 — Responsive logo behavior
- Mobile layout: Thu hẹp hoặc chuyển đổi sang `variant="mark"` để tránh ép/bóp search input.
- Sử dụng Tailwind classes: `<AppLogo variant="header" className="hidden sm:flex" />` và `<AppLogo variant="mark" className="flex sm:hidden" />`.

### G5 — Cập nhật favicon trong index.html
**File:** `frontend/index.html` — `[MODIFY]` (~3-5 lines)
- Thay đổi dòng favicon:
```html
<link rel="icon" type="image/x-icon" href="/brand/favicon.ico" />
<link rel="apple-touch-icon" href="/brand/vmars-logo-mark-512.png" />
```

### G6 — Cập nhật manifest/PWA metadata nếu project có
- Skip vì project hiện tại không có manifest.json trong frontend/public.

### G7 — Thay placeholder logo ở empty/loading nếu có
- Giữ nguyên các icon loading/search state chuyên dụng hiện tại nhằm đảm bảo độ mượt mà của UX và tránh spam logo quá nhiều trong app workbench.

### G8 — Thêm brand usage note vào docs
**File:** `docs/branding/vmars-logo-guidelines.md` — `[NEW]` (~80 lines)
- Định nghĩa đầy đủ vai trò của từng asset logo.
- Ghi rõ quy định sử dụng: không stretch, không filter, không glow, chiều cao tối ưu 36px-44px.

---

## 3. Risk Assessment

| Rủi ro | Xác suất | Ảnh hưởng | Cách xử lý |
|--------|----------|-----------|------------|
| Logo quá lớn làm vỡ header | Thấp | Layout bị xô lệch | Chỉ giới hạn bằng height (`h-10`), `width: auto`, `object-contain` |
| Mobile search input bị bóp | Trung bình | UX mobile kém | Dùng responsive tailwind class chuyển sang `mark` (icon-only) trên mobile |
| 404 image khi build | Thấp | Không load được logo | Đảm bảo static assets nằm đúng thư mục `frontend/public/brand/` và sử dụng url path `/brand/...` |

---

## 4. Dependencies
Không có dependency nào bên ngoài. Task hoàn toàn độc lập và an toàn.

---

## 5. Acceptance Criteria
- [ ] static assets đã nằm trong `frontend/public/brand/`
- [ ] Component `AppLogo` hoạt động đúng 3 variants.
- [ ] Header dùng logo chính thức, tự động responsive chuyển sang mark-only trên mobile.
- [ ] Favicon trên trình duyệt đã chuyển sang favicon chính thức.
- [ ] `docs/branding/vmars-logo-guidelines.md` được tạo thành công.
- [ ] Không ảnh hưởng đến bất cứ search/query logic nào khác.
- [ ] Lint pass, Build pass.

---

## 6. Definition of Done
- Có đầy đủ brand guidelines docs.
- Lint and build pass hoàn toàn.
- Manual test responsive hoạt động mượt mà.
