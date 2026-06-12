# CONTRACT — Fix W1 Review Findings (P1/P2)

> **Role:** UI Engineer
> **Phase:** 1 — Foundation | **Tuần:** W1
> **Type:** Break Task (Hotfix từ review findings)
> **Nguồn:** Review findings từ Leader code review 2026-05-21
> **Nhánh:** `fix/W1-ui-review-p1p2`
> **Ngày tạo contract:** 2026-05-21
> **Trạng thái:** ✅ APPROVED (v3 — 2026-05-21)
>
> **Lưu ý:** Trạng thái "CHỜ APPROVE" chỉ áp dụng cho riêng Contract Hotfix P1/P2 này.
> Contract gốc W1 (`ui_w1_search_grid_contract.md`) phải được cập nhật thành
> "🔧 CODE GENERATED - REVIEWED, CHỜ FIX P1/P2" theo mục F4 bên dưới.

---

## 0. Tài liệu đã đọc & đối chiếu

| # | File | ✅ | Đối chiếu finding |
|---|------|----|--------------------|
| 1 | `docs/VibeCode.md` | ✅ | Bước 2: Contract bắt buộc trước code; Bước 3: Luật 200 dòng |
| 2 | `docs/Conventions/CodingStandard.md` | ✅ | §3.2: Zustand, hooks, keyboard shortcuts |
| 3 | `docs/Conventions/Rule.md` | ✅ | §2: Approved stack (React+Vite+Tailwind); §5: Error handling |
| 4 | `docs/Conventions/WorkFlow.md` | ✅ | Definition of Done: lint pass, UI hiển thị đúng |
| 5 | `docs/Architecture/api_contract.md` | ✅ | §1: Response envelope; §2: SearchResult.thumbnail_url |
| 6 | `docs/Modules/3.InterfaceLayer/M12_SearchUI.md` | ✅ | §6.1: Click query → đưa vào search box |
| 7 | `docs/ContractForAI/UIEngineer/phase1/W1/ui_w1_search_grid_contract.md` | ✅ | Contract gốc W1 v2 |

### Đối chiếu quy định dự án với từng finding

| Finding | Quy định bị vi phạm | Nguồn |
|---------|---------------------|-------|
| P1 Loading race | Vi phạm **UI state consistency** và **WorkFlow.md §Definition of Done** ("UI hiển thị đúng kết quả"). Race condition khiến loading state hiển thị sai khi search liên tiếp — user thấy hết loading trong khi request mới vẫn đang pending. | `WorkFlow.md` L96, `CodingStandard.md` §3.2 |
| P1 Thumbnail fallback | **WorkFlow.md §Definition of Done:** "UI hiển thị đúng kết quả". Broken image ≠ hiển thị đúng. **M12 §2:** "Thumbnail 150×150, hover → show larger preview" — không thể preview broken image. | `WorkFlow.md` L96, `M12_SearchUI.md` L84-88 |
| P2 Query batch sync | **M12 §6.1:** "Click query để đưa nội dung vào search box". SearchBox internal state không reflect query batch selection. | `M12_SearchUI.md` L122 |
| P2 Contract status | **VibeCode.md Bước 2:** Contract là audit artifact. Status "CHỜ APPROVE" khi code đã sinh gây hiểu sai trạng thái. **WorkFlow.md §Bước 2b:** Review & Approve phải phản ánh đúng. | `VibeCode.md` L78-92 |

---

## 1. Tổng quan fix groups

| Group | Finding | Severity | Files | Dòng thay đổi ước lượng |
|-------|---------|----------|-------|------------------------|
| F1 | Loading state race condition | P1 | `[MODIFY]` `src/hooks/useSearch.ts` | ~15–25 dòng |
| F2 | Thumbnail fallback cho broken images | P1 | `[NEW]` `frontend/public/placeholder-frame.svg`, `[NEW]` `src/components/ImageWithFallback.tsx`, `[MODIFY]` `src/components/FrameCard.tsx`, `[MODIFY]` `src/components/FramePreview.tsx` | ~35 dòng |
| F3 | SearchBox controlled component | P2 | `[MODIFY]` `src/components/SearchBox.tsx`, `[MODIFY]` `src/App.tsx` | ~20 dòng |
| F4 | Contract status update | P2 | `[MODIFY]` `docs/ContractForAI/UIEngineer/phase1/W1/ui_w1_search_grid_contract.md` | ~25 dòng additive |

---

## 2. Checklist Plan chi tiết

### F1 — Loading state race condition (P1)

**File:** `frontend/src/hooks/useSearch.ts` — `[MODIFY]`
**Dòng thay đổi:** ~15–25 dòng (trong phạm vi 200 dòng)

**Root cause:** `finally { setLoading(false) }` chạy unconditionally. Khi request A bị abort, finally của A vẫn set `loading = false` dù request B đang pending. Ngoài ra, success path cũng chưa được guard — response cũ có thể ghi đè results mới.

**Fix:**

- [ ] Đảm bảo `abortRef` được khai báo dạng nullable: `const abortRef = useRef<AbortController | null>(null);`
- [ ] Giữ nguyên `useCallback` cho `search` nếu code gốc đang dùng, chỉ thay body logic bên trong
- [ ] Guard **success path** (`setResults`, `setTotal`, `setQueryTime`, `setWarnings`) bằng controller identity check — ngay sau `await`
- [ ] Guard `setError(...)` và `setResults([])` trong `catch` (non-abort path) bằng controller identity check
- [ ] Guard `setLoading(false)` trong `finally` bằng controller identity check
- [ ] Giữ nguyên `if (axios.isCancel(err)) return;` — đây là early return đúng cho abort case
- [ ] **Clear `abortRef.current = null`** trong `finally` sau khi guard pass — dọn dẹp stale reference
- [ ] **Thêm `useEffect` cleanup** khi component unmount: abort request active và clear ref

**Code skeleton — search function (success + catch + finally):**

```ts
// frontend/src/hooks/useSearch.ts — thay đổi toàn bộ search function body

  const search = async (query: string) => {
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError(null);
    setHasSearched(true);

    try {
      const res = await api.post<SearchResponse>(
        '/api/search',
        {
          query,
          top_k: 50,
          filters: { scope_id: 'all', video_ids: [] },
          mode: 'manual',
        },
        { signal: controller.signal }
      );

      // Guard success path: chỉ update state nếu đây vẫn là request mới nhất
      if (abortRef.current !== controller) return;

      if (res.data.success) {
        setResults(res.data.data.results);
        setTotal(res.data.data.total);
        setQueryTime(res.data.meta.query_time_ms);
        setWarnings(res.data.meta.warnings ?? []);
      } else {
        setError(res.data.message || 'Search failed');
        setResults([]);
      }
    } catch (err: unknown) {
      if (axios.isCancel(err)) return;

      // Guard catch path: không ghi đè state nếu request đã bị thay thế
      if (abortRef.current !== controller) return;

      if (axios.isAxiosError(err) && err.response?.data) {
        const serverMsg =
          err.response.data.message || `Lỗi server (${err.response.status})`;
        setError(serverMsg);
      } else {
        setError('Không thể kết nối server');
      }
      setResults([]);
    } finally {
      if (abortRef.current === controller) {
        setLoading(false);
        abortRef.current = null;
      }
    }
  };
```

**Code skeleton — unmount cleanup (thêm vào hook body):**

```ts
  // Cleanup: abort request active khi component unmount
  useEffect(() => {
    return () => {
      abortRef.current?.abort();
      abortRef.current = null;
    };
  }, []);
```

**Giải thích logic:**

```
Timeline race condition hiện tại:
  t0: Search A start → setLoading(true), abortRef = controllerA
  t1: Search B start → abort A, setLoading(true), abortRef = controllerB
  t2: Search A catch (isCancel) → return ✓ (đã đúng)
  t3: Search A finally → setLoading(false) ← BUG! B đang pending
  t4: Search A resolves late → setResults(A results) ← BUG! Stale data
  t5: Search B finally → setLoading(false) ✓

Sau fix (guard success + catch + finally):
  t2: Search A catch (isCancel) → return ✓
  t3: Search A finally → abortRef(=controllerB) !== controllerA → skip ✓
  t4: Search B resolves → guard pass → setResults(B results) ✓
  t5: Search B finally → guard pass → setLoading(false), abortRef = null ✓
  Unmount: useEffect cleanup → abort pending + clear ref ✓
```

> **Lưu ý 1:** Success path guard là critical — nếu request A response "trùng timing" trước abort signal đến, kết quả A vẫn có thể ghi đè UI trong khi B đang pending.
>
> **Lưu ý 2:** `abortRef.current = null` sau setLoading(false) là bắt buộc cho lifecycle hygiene — signal rõ ràng "không có request nào đang pending".
>
> **Lưu ý 3:** `useEffect` cleanup đảm bảo component unmount không để lại request orphan — ngăn setState-after-unmount warning.

---

### F2 — Thumbnail fallback cho broken images (P1)

**Files:**
- `frontend/public/placeholder-frame.svg` — `[NEW]` (~20 dòng SVG)
- `frontend/src/components/ImageWithFallback.tsx` — `[NEW]` (~25 dòng)
- `frontend/src/components/FrameCard.tsx` — `[MODIFY]` (~3 dòng: đổi `<img>` → `<ImageWithFallback>`)
- `frontend/src/components/FramePreview.tsx` — `[MODIFY]` (~3 dòng: đổi `<img>` → `<ImageWithFallback>`)

**Root cause:** Backend mount `/thumbnails` và `/frames` đúng, nhưng demo data chưa có file ảnh thật → GET 404 → UI hiện broken image icon.

> **Ranh giới scope:** Việc thiếu data file thật trên backend là upstream/demo-data issue, thuộc trách nhiệm M01 hoặc `scripts/init_db.py`. Contract hotfix này **chỉ xử lý UI Fallback** — đảm bảo frontend graceful khi ảnh 404, không tạo demo data.

**Fix:**

- [ ] Tạo `frontend/public/placeholder-frame.svg` — SVG placeholder 150×150 với icon camera/frame + text "No preview"
- [ ] Tạo `frontend/src/components/ImageWithFallback.tsx` — Declarative React component quản lý fallback bằng state, không thao tác DOM trực tiếp
- [ ] `FrameCard.tsx`: Thay `<img>` bằng `<ImageWithFallback>`
- [ ] `FramePreview.tsx`: Thay `<img>` bằng `<ImageWithFallback>`
- [ ] Placeholder phải giữ layout 150px height (`h-[150px]` trên card, `max-h-[336px]` trên preview)

**Tại sao dùng component State thay vì trực tiếp thay `src` trong event handler:**

Đề xuất ban đầu dùng `e.currentTarget.src = '/placeholder-frame.svg'` là cách xử lý imperative trong event handler. Cách này vẫn có thể chạy, nhưng kém declarative, khó tái sử dụng, và dễ lệch với React lifecycle khi component re-render (React reconciliation có thể reset `src` về giá trị trong JSX, gây load lại ảnh lỗi → trigger `onError` lại → tiềm ẩn flicker). Contract này dùng `ImageWithFallback` + state để quản lý fallback rõ ràng và an toàn hơn.

**Code skeleton — placeholder-frame.svg:**

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 150 150" fill="none">
  <rect width="150" height="150" rx="8" fill="#1e293b"/>
  <rect x="35" y="45" width="80" height="60" rx="4" stroke="#475569" stroke-width="2"/>
  <circle cx="55" cy="65" r="6" stroke="#475569" stroke-width="2"/>
  <path d="M35 95 L65 72 L85 88 L95 80 L115 95" stroke="#475569" stroke-width="2" fill="none"/>
  <text x="75" y="125" text-anchor="middle" fill="#64748b" font-size="11"
        font-family="system-ui, sans-serif">No preview</text>
</svg>
```

**Code skeleton — ImageWithFallback.tsx (`[NEW]`, ~25 dòng):**

```tsx
// src/components/ImageWithFallback.tsx
import { useEffect, useState } from 'react';

const PLACEHOLDER_SRC = `${import.meta.env.BASE_URL}placeholder-frame.svg`;

interface ImageWithFallbackProps {
  src: string;
  alt: string;
  className?: string;
  loading?: 'lazy' | 'eager';
}

export default function ImageWithFallback({
  src,
  alt,
  className,
  loading,
}: ImageWithFallbackProps) {
  const [hasError, setHasError] = useState(false);

  // Reset error state khi src prop thay đổi (search mới, ảnh khác)
  useEffect(() => {
    setHasError(false);
  }, [src]);

  return (
    <img
      src={hasError ? PLACEHOLDER_SRC : src}
      alt={alt}
      className={className}
      loading={loading}
      onError={() => {
        setHasError(true);
      }}
    />
  );
}
```

> **Lưu ý kỹ thuật:**
> - `hasError` state đảm bảo chỉ fallback 1 lần — không gây infinite loop.
> - `useEffect([src])` reset `hasError = false` khi parent truyền `src` mới → ảnh mới được thử load lại, không bị kẹt placeholder cũ.
> - Không gọi `setState` trong render phase — tránh render loop và React Strict Mode warning.
> - `import.meta.env.BASE_URL` đảm bảo placeholder path đúng kể cả khi deploy dưới sub-path.
> - Toàn bộ logic nằm trong React lifecycle, không thao tác DOM trực tiếp.

**Code skeleton — FrameCard.tsx (chỉ thay đổi `<img>` → `<ImageWithFallback>`):**

```tsx
import ImageWithFallback from './ImageWithFallback';
// ...

{/* Thumbnail */}
<ImageWithFallback
  src={getImageUrl(result.thumbnail_url)}
  alt={`Frame ${result.frame_id}`}
  className="w-full h-[150px] object-cover"
  loading="lazy"
/>
```

**Code skeleton — FramePreview.tsx (chỉ thay đổi `<img>` → `<ImageWithFallback>`):**

```tsx
import ImageWithFallback from './ImageWithFallback';
// ...

{/* Frame image */}
<ImageWithFallback
  src={frameSrc}
  alt={result.frame_id}
  className="w-full max-h-[336px] object-contain rounded-lg bg-slate-800"
/>
```

---

### F3 — SearchBox controlled component (P2)

**Files:**
- `frontend/src/components/SearchBox.tsx` — `[MODIFY]` (~15 dòng)
- `frontend/src/App.tsx` — `[MODIFY]` (~5 dòng)

**Root cause:** `SearchBox` giữ internal `useState('')` riêng. `App.tsx` gọi `setSearchQuery(queryText)` khi click query batch, nhưng giá trị này không flow xuống `SearchBox` input.

**Fix:**

- [ ] Đổi `SearchBox` props thành controlled: `value`, `onChange`, `onSearch`, `loading`
- [ ] Bỏ `useState` internal trong `SearchBox`
- [ ] `App.tsx`: pass `value={searchQuery}`, `onChange={setSearchQuery}`, `onSearch={handleSearch}`
- [ ] Giữ auto-focus behavior
- [ ] Giữ Enter submit behavior

**Code skeleton — SearchBox.tsx (toàn bộ, ~50 dòng):**

```tsx
// src/components/SearchBox.tsx
import { useRef, useEffect } from 'react';
import type { FormEvent } from 'react';
import { FiSearch, FiLoader } from 'react-icons/fi';

interface SearchBoxProps {
  value: string;
  onChange: (query: string) => void;
  onSearch: (query: string) => void;
  loading: boolean;
}

export default function SearchBox({ value, onChange, onSearch, loading }: SearchBoxProps) {
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (value.trim()) onSearch(value.trim());
  };

  return (
    <form onSubmit={handleSubmit} className="flex gap-3 w-full max-w-3xl mx-auto">
      <input
        ref={inputRef}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Nhập truy vấn tìm kiếm..."
        className="flex-1 px-4 py-3 rounded-lg bg-slate-800 border border-slate-600
                   text-white placeholder-slate-400 focus:outline-none focus:ring-2
                   focus:ring-blue-500 focus:border-transparent transition-all"
      />
      <button
        type="submit"
        disabled={loading || !value.trim()}
        className="px-6 py-3 rounded-lg bg-gradient-to-r from-blue-600 to-purple-600
                   text-white font-medium hover:from-blue-500 hover:to-purple-500
                   disabled:opacity-50 disabled:cursor-not-allowed
                   flex items-center gap-2 transition-all"
      >
        {loading ? (
          <FiLoader className="animate-spin" size={18} />
        ) : (
          <>
            <FiSearch size={18} />
            Tìm kiếm
          </>
        )}
      </button>
    </form>
  );
}
```

**Code skeleton — App.tsx (chỉ thay đổi SearchBox call site):**

```tsx
{/* Search Box — controlled by App state */}
<SearchBox
  value={searchQuery}
  onChange={setSearchQuery}
  onSearch={handleSearch}
  loading={loading}
/>
```

**Code skeleton — App.tsx handlers (trim + sync):**

```tsx
// handleSearch: trim query, sync state, rồi search
const handleSearch = useCallback(
  (query: string) => {
    const trimmed = query.trim();
    if (!trimmed) return;
    setSearchQuery(trimmed); // Sync state với query thực sự được submit
    search(trimmed);
  },
  [search]
);

// handleQuerySelect: trim query batch, sync state, rồi search
const handleQuerySelect = useCallback(
  (queryText: string) => {
    const trimmed = queryText.trim();
    if (!trimmed) return;
    setSearchQuery(trimmed);
    search(trimmed);
  },
  [search]
);
```

> **Lưu ý:** Cả hai handlers đều trim trước khi set state và search. Điều này đảm bảo `searchQuery` trong App luôn phản ánh query thực tế đang được search, stats bar không bị lệch bởi khoảng trắng.

---

### F4 — Contract status update (P2)

**File:** `docs/ContractForAI/UIEngineer/phase1/W1/ui_w1_search_grid_contract.md` — `[MODIFY]`

**Fix:**

- [ ] Thay `> **Trạng thái:** ⏳ CHỜ APPROVE (v2)` → `> **Trạng thái:** 🔧 CODE GENERATED - REVIEWED, CHỜ FIX P1/P2`
- [ ] Thêm Revision Log entry cho v3
- [ ] Thêm section "Review Log — 2026-05-21" cuối file (additive, không rewrite)

**Nội dung additive:**

```md
## 9. Review Log — 2026-05-21

- Code đã được sinh trên branch `feature/W1-ui-search-grid`.
- Verification:
  - `npm run lint`: TBD (chưa chạy — sẽ verify sau khi fix code)
  - `npm run build`: TBD
  - Smoke API: TBD
- Findings còn mở (fix contract: `docs/ContractForAI/UIEngineer/break_task/fix_w1_p1p2_review_findings_contract.md`):
  - **P1** Loading race condition (`useSearch.ts`) — `finally` set loading false sớm
  - **P1** Thumbnail fallback — broken image khi static files chưa có
  - **P2** Query batch click không sync text vào SearchBox input
  - **P2** Contract status chưa cập nhật sau khi code đã sinh
  - **P2** UI layout thiên demo page, chưa tối ưu cho thao tác thi đấu (ghi nhận gap, xử lý W2+)
```

> **Lưu ý:** Verification status sẽ được cập nhật thành `pass`/`fail` sau khi code fix thực tế được sinh và kiểm thử. Không đánh dấu `pass` trong tài liệu kế hoạch.

---

## 3. Risk Assessment

| Rủi ro | Xác suất | Ảnh hưởng | Xử lý |
|--------|----------|-----------|-------|
| F1 guard quá chặt, loading stuck true | Thấp | Loading spinner không bao giờ tắt | Test kịch bản: search 1 lần, search liên tiếp 2 lần, search khi offline |
| F2 placeholder SVG không render đúng trên Safari | Thấp | Vẫn broken image | Test cross-browser; SVG dùng basic elements chỉ |
| F3 controlled SearchBox gây lag khi gõ nhanh | Rất thấp | Input lag | React batching xử lý tốt; SearchBox chỉ có 1 input |
| F3 auto-focus bị mất khi re-render | Thấp | User phải click vào input | `useEffect([])` chỉ chạy 1 lần mount — không bị ảnh hưởng |
| F4 rewrite contract quá nhiều | Trung bình | Mất audit trail | Chỉ additive: thêm section, sửa 1 dòng status, thêm 1 revision entry |

---

## 4. Dependencies

| Chờ | Từ ai | Khi nào | Ảnh hưởng |
|-----|-------|---------|-----------|
| Không | — | — | Tất cả fix đều self-contained, không cần output từ module/người khác |

---

## 5. Acceptance Criteria

### F1 — Loading race

- [ ] Search liên tiếp 2-3 lần nhanh → loading indicator KHÔNG tắt sớm trước khi request cuối cùng hoàn thành
- [ ] Success response của request cũ KHÔNG ghi đè `results`, `queryTime`, hoặc `error` của request mới
- [ ] Request cũ bị abort KHÔNG ghi đè state (results/error) của request mới
- [ ] `AbortError` / `CancelError` KHÔNG làm thay đổi `error` state hay `results` state
- [ ] Tất cả state update trong success/catch/finally đều được guard bằng controller identity
- [ ] Search 1 lần bình thường → loading hiện đúng rồi tắt khi có kết quả
- [ ] Sau search hoàn thành, `abortRef.current === null` (ref đã được dọn)
- [ ] Khi component unmount, request active bị abort và `abortRef.current` được clear
- [ ] Không có state update sau unmount từ request cũ
- [ ] `npm run lint` pass
- [ ] `npm run build` pass

### F2 — Thumbnail fallback

- [ ] Với DB demo hiện tại (ảnh 404), grid hiện placeholder SVG thay vì broken image icon
- [ ] Placeholder giữ layout `h-[150px]` trên card, `max-h-[336px]` trên preview
- [ ] Nếu ảnh thật tồn tại, UI dùng ảnh thật (không bị override bởi placeholder)
- [ ] Fallback logic dùng React state (declarative), không thao tác DOM trực tiếp
- [ ] `ImageWithFallback` không gọi `setState` trong render phase
- [ ] Khi `src` prop thay đổi, component reset `hasError = false` và thử load ảnh mới
- [ ] Ảnh mới sau search mới được thử load lại — không giữ placeholder cũ
- [ ] Không có risk infinite error loop (state guard `hasError`)
- [ ] Placeholder URL dùng `import.meta.env.BASE_URL` thay vì hard-code root path

### F3 — SearchBox controlled

- [ ] Click query trong `QueryBatchPanel` → text hiện trong search input
- [ ] User có thể sửa text trong input sau khi chọn query batch
- [ ] Search bằng Enter vẫn hoạt động đúng
- [ ] Auto-focus vẫn hoạt động khi page load
- [ ] `handleSearch` trim query trước khi search
- [ ] `handleSearch` sync lại `searchQuery` với query thực sự được submit
- [ ] `handleQuerySelect` trim query batch trước khi set state/search
- [ ] `handleSearch` và `handleQuerySelect` callback vẫn trigger search đúng

### F4 — Contract status

- [ ] Contract gốc W1 hiển thị đúng trạng thái hiện tại
- [ ] Review log section có đầy đủ findings
- [ ] Revision log có entry v3

---

## 6. Thứ tự thực hiện

```
F1 (P1, ~15–25 dòng) → F2 (P1, ~35 dòng) → F3 (P2, ~25 dòng) → F4 (P2, docs)
```

Tổng code thay đổi: ~75–85 dòng + 1 SVG file + 1 component mới (~25 dòng) + 25 dòng docs. Tất cả nằm trong giới hạn 200 dòng/file.

---

## 7. Push Protocol

1. **Lint:** `npm run lint` — không lỗi đỏ
2. **Build:** `npm run build` — pass
3. **Branch:** `fix/W1-ui-review-p1p2`
4. **Commit convention:**
   - `fix(ui): Guard loading race condition trong useSearch`
   - `fix(ui): Thêm placeholder fallback cho thumbnail/frame 404`
   - `fix(ui): Chuyển SearchBox sang controlled component để sync query batch`
   - `docs(contract): Cập nhật trạng thái W1 contract sau review`

---

## 8. Ghi chú về P2 UI layout (không fix trong contract này)

Finding "UI thiên về demo page" được ghi nhận nhưng **không** nằm trong scope fix contract này vì:

1. TaskBrief W1 chỉ yêu cầu MVP grid — layout hiện tại đáp ứng đúng W1 scope.
2. Chuyển đổi sang "competition console" layout là redesign, không phải bugfix.
3. Nên lên contract riêng khi bắt đầu W2 với scope rõ ràng: compact header, query batch luôn visible, keyboard-first workflow, selected state trên FrameCard.

**Khuyến nghị:** Tạo contract `UIEngineer/phase1/W2/ui_w2_competition_layout_contract.md` khi planning W2.

---

> ✅ **APPROVED** — 2026-05-21. Bắt đầu sinh code theo thứ tự F1 → F2 → F3 → F4.
