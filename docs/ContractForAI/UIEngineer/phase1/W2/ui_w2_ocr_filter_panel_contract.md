# CONTRACT — UI W2 OCR Filter Panel + OCR Display

> **Role:** UI Engineer
> **Phase:** 1 — Foundation | **Tuần:** W2 (26/5 → 1/6/2026)
> **Nguồn:** `docs/TaskBrief/UIEngineer/phase1/w2.md`
> **Nhánh:** `feature/W2-ui-ocr-filter-panel`
> **Ngày tạo:** 2026-05-27
> **Trạng thái:** ✅ APPROVED (v8 — 2026-05-29, post-hoc)

---

## 0. Tài liệu đã đọc & đối chiếu

| # | File | ✅ |
|---|------|----|
| 1 | `docs/VibeCode.md` | ✅ |
| 2 | `docs/Conventions/CodingStandard.md` | ✅ |
| 3 | `docs/Conventions/Rule.md` | ✅ |
| 4 | `docs/Architecture/api_contract.md` | ✅ |
| 5 | `docs/Modules/3.InterfaceLayer/M12_SearchUI.md` | ✅ |
| 6 | `docs/TaskBrief/UIEngineer/phase1/w2.md` | ✅ |
| 7 | `design.md` (Glassline) | ✅ |
| 8 | `docs/RoadMap/phase1_foundation/W2_OCR.md` | ✅ |
| 9 | `docs/TaskBrief/UIEngineer/phase1/w1.md` | ✅ |
| 10 | `docs/Data/query_batch_workflow.md` | ✅ |
| 11 | `docs/Competition/competition_strategy.md` | ✅ |
| 12 | `docs/Modules/1.OfflineLayer/M03_OCR.md` | ✅ |

---

## 1. Quy tắc 200 dòng — Clarification

VibeCode §3 nguyên văn: *"Nghiêm cấm AI nhồi thêm, sửa chữa, hoặc ghi đè một file duy nhất vượt quá 200 dòng code/lần."*

→ Rule = **200 dòng thay đổi mỗi lần sửa/file**, không phải tổng dòng file.

Tuy nhiên, nếu file đã lớn thì nên tách component để giảm rủi ro ảo giác. Hiện tại:

| File | Dòng hiện tại | Thêm W2 | Tổng dự kiến | Cần tách? |
|------|--------------|---------|-------------|-----------|
| `App.tsx` | 420 | ~35 | ~455 | Không (thay đổi <200) |
| `FramePreview.tsx` | 163 | ~60 | ~223 | **Có** — tách `OcrEvidencePanel` |
| `FrameCard.tsx` | 111 | ~30 | ~141 | Không |
| `useSearch.ts` | 87 | ~20 | ~107 | Không |

**Bắt buộc:**
- Dùng `wc -l` để tham khảo tổng số dòng file trước/sau.
- Dùng `git diff --numstat` để kiểm tra số dòng thêm/xóa mỗi file.
- Nếu một file vượt 200 dòng thay đổi/lần theo `git diff --numstat` → phải tách nhỏ.

---

## 2. Micro-tasks tổng quan

| Group | Task | Files | Dòng |
|-------|------|-------|------|
| M1 | Mock OCR scaffold | `[NEW]` `src/mocks/ocrMockData.ts` | ~50 |
| M2 | FilterPanel + useSearch + App + Layout | `[NEW]` `src/components/FilterPanel.tsx`, `[MODIFY]` `useSearch.ts`, `App.tsx` | ~140 |
| M3 | FrameCard OCR snippet | `[NEW]` `src/components/OcrSnippet.tsx`, `[MODIFY]` `FrameCard.tsx` | ~35 |
| M4 | Frame detail OCR panel | `[NEW]` `src/components/OcrEvidencePanel.tsx`, `[MODIFY]` `FramePreview.tsx` | ~65 |
| M5 | Stats bar polish | `[MODIFY]` `App.tsx` | ~10 |

**Tổng:** ~300 dòng. 4 files mới + 4 files modify.

---

## 2.5 Layout W2 — Main Workbench + Header

> **Mục tiêu:** Bám sát TaskBrief W2 competition console wireframe.
>
> **Phạm vi §2.5:** Section này chỉ mô tả thay đổi **bố cục/CSS** (vị trí render, grid columns, header height, mobile order). Không tự sửa logic search trong phạm vi section này.
>
> Tuy nhiên, W2 vẫn phải implement đầy đủ filter/mock/useSearch logic theo M2b/M2c. Agent không được tự sửa logic search **ngoài phạm vi đã mô tả trong contract** (useSearch, mock OCR response, AbortController, searchFilters/appliedFilters, OcrSnippet logic, OcrEvidencePanel logic, FramePreview OCR logic).

### 2.5.1 Header — 2 hàng compact

Header hiện tại (`height: 72px`, chỉ Logo + SearchBox) **cần thay đổi** thành 2 hàng:

```text
Hàng 1: [ V-MARS Logo ] [ SearchBox + submit/search icon ]
Hàng 2: [ OCR toggle ] | [ Scope: Tất cả Video ] | [ ASR disabled ] | [ Object disabled ]
```

Yêu cầu:
- [ ] **Bỏ `height: 72px` cứng** → dùng `height: auto` với compact padding.
- [ ] **Không đặt `min-h-[120px]`** hoặc bất kỳ chiều cao cứng lớn — header phải nhỏ gọn.
- [ ] Header kết thúc bằng `border-bottom: 1px solid var(--border-subtle)` duy nhất.
- [ ] FilterPanel render ở hàng 2 **bên trong header** nhưng **ngoài `<form>` của SearchBox**.
- [ ] Tất cả button trong FilterPanel phải có `type="button"`.
- [ ] OCR toggle cần có `aria-pressed={filters.use_ocr}`.
- [ ] ASR và Object button phải `disabled`, label "W3".

### 2.5.2 Main Workbench — QueryBatch trái, ResultGrid phải

Theo TaskBrief wireframe:

```text
+----------------------+---------------------------------------------+
| QueryBatchPanel      | Main Result Panel                           |
| compact list         | Stats / status / warnings                   |
|                      | ResultGrid dense cards                      |
+----------------------+---------------------------------------------+
```

App.tsx hiện tại layout `7fr 3fr` (Result trái, QueryBatch phải) → **Cần đảo lại**:

- [ ] Desktop grid: `grid-template-columns: minmax(240px, 3fr) minmax(0, 7fr)`
- [ ] Cột 1 (trái): `QueryBatchPanel` — compact list, không chiếm quá nhiều chiều ngang.
- [ ] Cột 2 (phải): `MainStatePanel` (Stats + ResultGrid) — vùng chính, rộng hơn QueryBatch.
- [ ] QueryBatchPanel **KHÔNG được đẩy ResultGrid nhỏ** đến mức khó đọc thumbnail/card.

### 2.5.3 Status/warnings/stats trong Main Result Panel

Main Result Panel (cột phải) phải hiển thị:

```text
RESULTS [OK]
Số kết quả | Query time
Bộ lọc đang áp dụng: OCR ON/OFF
Warnings nếu có (ví dụ: ocr_not_available)
```

- [ ] Stats dùng `appliedFilters.use_ocr`, KHÔNG dùng draft filter.
- [ ] Warning/error không phá layout grid.

### 2.5.4 ResultGrid bảo toàn sau đổi layout

Sau khi đảo cột, kiểm tra bắt buộc:
- [ ] Card không bị co quá nhỏ.
- [ ] Thumbnail không méo.
- [ ] OCR snippet không làm card giãn bất thường.
- [ ] Grid vẫn dense và readable.
- [ ] Loading skeleton vẫn đúng vị trí.
- [ ] FrameCard có OCR và không OCR vẫn giữ chiều cao ổn định.

### 2.5.5 Mobile/tablet behavior

Trên màn hình ≤1023px, **KHÔNG ép 2 cột**. Layout mobile:

```text
Header / Search / FilterPanel
Main Result Panel + ResultGrid
QueryBatchPanel (bên dưới, scroll xuống)
```

- [ ] QueryBatchPanel **KHÔNG được mất hoàn toàn** trên mobile.
- [ ] Phải có title/label rõ ràng (vd: "Query Batch") để user nhận ra khi scroll xuống.
- [ ] Không cần tab/drawer trong W2.
- [ ] **Bắt buộc dùng CSS `order`** để ResultGrid hiển thị trước QueryBatchPanel trên mobile (vì desktop DOM order là QueryBatch → ResultGrid). Xem §8 cho CSS snippet.

### 2.5.6 Không phá logic hiện có

- [ ] Query batch click: query được đưa vào search đúng, OCR toggle không bị reset, scope giữ `all`.
- [ ] Modal/detail: click FrameCard mở modal, Close/Esc hoạt động, OCR Evidence Panel render đúng.
- [ ] Empty/warning state vẫn rõ ràng.
- [ ] `selectedResult` phải `null` khi search query mới (đóng modal cũ).

---

## 3. Checklist chi tiết

### M1 — Mock OCR scaffold

**File:** `frontend/src/mocks/ocrMockData.ts` — `[NEW]`

> **F5 fix:** Mock phải bao gồm cả `SearchResponse` wrapper, không chỉ `SearchResult[]`.
> **F6 fix:** Không tự thêm `evidence.objects` với shape tự đoán. `objects` trong type là `unknown[]` — chỉ mock nếu dùng `unknown[]` đúng. Trong W2, chỉ focus OCR nên bỏ objects mock.

- [ ] Bắt buộc tạo 2 mock response để test toggle: `MOCK_VECTOR_RESPONSE` (không có OCR evidence) và `MOCK_OCR_RESPONSE` (có OCR evidence).
- [ ] `MOCK_OCR_RESPONSE: SearchResponse` — wrapper đầy đủ `{ success, data: { results, total }, message, meta: { query_time_ms, warnings } }` (Lưu ý: Phải mở `src/types/index.ts` để kiểm tra type thật, không bám mù theo skeleton).
- [ ] Không mock `evidence.objects` — W2 chỉ cần OCR
- [ ] Mỗi `ocr_matches` entry chỉ dùng fields có trong `OcrMatch` type (`text`, `normalized`, `bbox`, `confidence`, `matched_terms`)
- [ ] Có ít nhất 1 item với `matched_terms: ['UBND']` để test highlight

**F1 fix — Mock phải nối vào UI flow:** Contract quy định rõ cách dùng mock:

```text
Option A (khuyến nghị): useSearch có env var.
  Parse env var đúng: const USE_MOCK = import.meta.env.VITE_USE_MOCK === 'true';
  Khi USE_MOCK=true:
  - Nếu filters.use_ocr === true -> dùng MOCK_OCR_RESPONSE
  - Nếu filters.use_ocr === false -> dùng MOCK_VECTOR_RESPONSE
```

Agent **phải** chọn Option A và implement. Không được tạo mock file rồi không import ở đâu.

- [ ] Parse env var an toàn với `=== 'true'`.
- [ ] Trả về `MOCK_OCR_RESPONSE` hoặc `MOCK_VECTOR_RESPONSE` tùy thuộc vào `filters.use_ocr`.
- [ ] Xử lý state cho mock response và API response phải đi qua cùng 1 helper chung (vd: `applySearchResponse(response)`).

**Skeleton:**

```ts
// frontend/src/mocks/ocrMockData.ts
import type { SearchResult, SearchResponse } from '../types';

export const MOCK_OCR_RESULTS: SearchResult[] = [
  {
    frame_id: 'video_001_f0032', video_id: 'video_001',
    timestamp: 32.5, score: 0.87, rank: 1,
    thumbnail_url: '/thumbnails/video_001/thumb_0032.jpg',
    evidence: {
      ocr_matches: [{
        text: 'UBND PHƯỜNG 5', normalized: 'ubnd phuong 5',
        bbox: [10, 20, 100, 40], confidence: 0.92,
        matched_terms: ['UBND'],
      }],
    },
  },
  {
    frame_id: 'video_002_f0015', video_id: 'video_002',
    timestamp: 15.0, score: 0.75, rank: 2,
    thumbnail_url: '/thumbnails/video_002/thumb_0015.jpg',
    evidence: { ocr_matches: [] },
  },
  // item 3: evidence undefined (no evidence field)
  // item 4-6: mix có/không OCR
];

export const MOCK_OCR_RESPONSE: SearchResponse = {
  success: true,
  data: { results: MOCK_OCR_RESULTS, total: MOCK_OCR_RESULTS.length },
  message: 'Mock OCR search',
  meta: { query_time_ms: 42, warnings: [] },
};

export const MOCK_VECTOR_RESULTS: SearchResult[] = MOCK_OCR_RESULTS.map(
  ({ evidence, ...result }) => ({
    ...result,
    evidence: undefined,
  })
);

export const MOCK_VECTOR_RESPONSE: SearchResponse = {
  success: true,
  data: {
    results: MOCK_VECTOR_RESULTS,
    total: MOCK_VECTOR_RESULTS.length,
  },
  message: 'Mock vector-only search',
  meta: { query_time_ms: 35, warnings: [] },
};
```

---

### M2 — FilterPanel + useSearch + App + Layout

#### M2a — FilterPanel

**File:** `frontend/src/components/FilterPanel.tsx` — `[NEW]` (~80 dòng)

> **S6 fix:** Responsive — desktop inline row, mobile horizontal scroll.
> **S7 fix:** Tất cả button phải có `type="button"`.
> **v7 layout fix:** FilterPanel render trong header hàng 2, ngoài `<form>` SearchBox.

- [ ] Props: `filters: SearchFilters`, `onChange: (f: SearchFilters) => void`
- [ ] OCR toggle: `type="button"`, `aria-pressed={filters.use_ocr}`, Glassline tertiary khi active
- [ ] Scope display: read-only `scope_id ?? 'all'`
- [ ] ASR/Object: `type="button"`, `disabled`, label "W3"
- [ ] Không gradient (design.md)
- [ ] Desktop: inline row ≤48px.
- [ ] Mobile: `overflow-x: auto` hoặc `flex-wrap` có kiểm soát (cho phép cao hơn 48px nhẹ trên mobile nếu wrap, không ép cứng chiều cao).
- [ ] Tất cả button trong panel phải có `type="button"`.
- [ ] **Vị trí render:** Hàng 2 trong `<header>`, ngoài `<form>` của SearchBox (xem §2.5.1).

#### M2b — useSearch nhận filters

**File:** `frontend/src/hooks/useSearch.ts` — `[MODIFY]`

> **F8 fix (Option A — Auto re-search):** Khi filter thay đổi và đã có searchQuery, tự chạy lại search. Thực hiện ở App level, không trong useSearch.

- [ ] `search(query, filters?)` — filters optional, backward compatible
- [ ] Thêm helper `normalizeSearchFilters()`: không gửi `scope_id`, `video_ids`, `use_ocr` nếu là `undefined` (để tránh đè mất defaults).
- [ ] Request body API khi merge filters KHÔNG được phá vỡ/xóa các payload cũ của W1 (như `query`, `top_k`, `mode`).
- [ ] Giữ nguyên AbortController guard + unmount cleanup
- [ ] `useSearch` phải expose state `warnings`. Nếu response không có warning thì phải clear bằng `setWarnings([])`. Đảm bảo kiểm tra type thật của `meta.warnings` trong `src/types/index.ts` và normalize về `string[]` nếu cần.
- [ ] Thêm `import type { SearchFilters } from '../types'`
- [ ] Mock mode: parse env bằng `=== 'true'`, return `MOCK_OCR_RESPONSE` hoặc `MOCK_VECTOR_RESPONSE` theo `filters.use_ocr`. API và Mock dùng chung hàm xử lý response.

#### M2c — App integration + Layout change

**File:** `frontend/src/App.tsx` — `[MODIFY]`

> **F8 fix:** Stats bar chỉ hiển thị `appliedFilters` (filter đã dùng cho lần search gần nhất), không hiển thị `draftFilters` (filter đang chỉnh mà chưa search).
> **v7 layout fix:** Header 2 hàng, workbench đảo cột QueryBatch trái / ResultGrid phải.

- [ ] State: `searchFilters` (draft) + `appliedFilters` (snapshot lúc search)
- [ ] `handleSearch`: set `appliedFilters = searchFilters` rồi `search(query, searchFilters)`. Khi `appliedFilters` được set trước lúc request thành công, phải clear old results hoặc có loading skeleton để UI không bị sai lệch.
- [ ] `handleFilterChange`: set `searchFilters`; nếu có `searchQuery` → auto re-search (Dựa vào AbortController trong `useSearch` để latest request wins).
- [ ] Bổ sung `handleQuerySelect` tương tự `handleSearch`: snapshot đúng filter, update current query, đóng modal cũ nếu đang mở, giữ nguyên toggle OCR.
- [ ] Stats bar dùng `appliedFilters.use_ocr` — không misleading
- [ ] App nhận `warnings` từ `useSearch` và hiển thị trực tiếp ở vùng status/warnings (bên ngoài grid/filter). Đồng thời truyền vào `FramePreview` khi có chi tiết.
- [ ] **Header layout (§2.5.1):** Bỏ `height: 72px` cứng → `height: auto`. Hàng 1: Logo + SearchBox. Hàng 2: `<FilterPanel>` (ngoài `<form>` SearchBox). Một `border-bottom` duy nhất.
- [ ] **Workbench layout (§2.5.2):** Đổi grid từ `7fr 3fr` (result-trái, query-phải) sang `minmax(240px, 3fr) minmax(0, 7fr)` (query-trái, result-phải). QueryBatchPanel render ở cột 1, MainStatePanel ở cột 2.
- [ ] **Mobile (§2.5.5):** Giữ `@media (max-width: 1023px)` chuyển sang 1 cột. QueryBatchPanel nằm dưới ResultGrid, có label rõ ràng.
- [ ] Import FilterPanel, SearchFilters

**Skeleton — filter state:**

```tsx
const [searchFilters, setSearchFilters] = useState<SearchFilters>({
  use_ocr: false, scope_id: 'all', video_ids: [],
});
const [appliedFilters, setAppliedFilters] = useState<SearchFilters>({
  use_ocr: false, scope_id: 'all', video_ids: [],
});

const handleSearch = useCallback((query: string) => {
  const trimmed = query.trim();
  if (!trimmed) return;
  setSearchQuery(trimmed);
  setSelectedResult(null); // Reset detail/modal cũ khi có search mới
  setAppliedFilters(searchFilters); // snapshot
  search(trimmed, searchFilters);
}, [search, searchFilters]);

// Auto re-search khi filter thay đổi
const handleFilterChange = useCallback((newFilters: SearchFilters) => {
  setSearchFilters(newFilters);
  if (searchQuery.trim()) {
    setSelectedResult(null); // Reset detail/modal cũ khi auto re-search
    setAppliedFilters(newFilters);
    search(searchQuery.trim(), newFilters);
  }
}, [search, searchQuery]);
```

> **S9 fix:** W2 chỉ dùng scope mặc định `all`. QueryBatchPanel chọn query → giữ filter hiện tại (bao gồm OCR toggle). Không tự thay đổi `scope_id` từ query batch.

---

### M3 — FrameCard OCR snippet

> **F3 fix:** Implement highlight `matched_terms` đơn giản.
> **S1 fix (partial):** Thêm chip "OCR" nhỏ khi card có OCR evidence.

**File:** `frontend/src/components/OcrSnippet.tsx` — `[NEW]` (~30 dòng)

Tách component riêng để FrameCard không phình.

- [ ] Props: `ocrMatches: OcrMatch[] | undefined`
- [ ] Nếu không có hoặc rỗng: return `null` (card layout ổn định)
- [ ] Hiển thị text đầu tiên, truncate 1 dòng
- [ ] Highlight `matched_terms`: bold text match (case-insensitive `String.includes` check, không regex phức tạp)
- [ ] Prefix chip "OCR" với Glassline tertiary
- [ ] `max-height` cố định, không giãn card

**Skeleton:**

```tsx
// frontend/src/components/OcrSnippet.tsx
import type { ReactNode } from 'react';
import type { OcrMatch } from '../types';

export default function OcrSnippet({ ocrMatches }: { ocrMatches?: OcrMatch[] }) {
  if (!ocrMatches || ocrMatches.length === 0) return null;
  const first = ocrMatches[0];
  if (!first?.text) return null;

  return (
    <p className="text-[10px] font-label mt-1 truncate"
       style={{ color: 'var(--text-muted)' }}
       title={ocrMatches.map(m => m.text).join(' | ')}>
      <span style={{
        color: 'var(--color-on-primary)',
        background: 'var(--color-tertiary)',
        padding: '1px 4px',
        borderRadius: 'var(--rounded-sm)',
        marginRight: '4px', fontSize: '9px',
      }}>OCR</span>
      {first.matched_terms?.length
        ? highlightTerms(first.text, first.matched_terms)
        : first.text}
    </p>
  );
}

function highlightTerms(text: string, terms: string[]): ReactNode {
  const validTerms = terms
    .map(t => t.trim())
    .filter(t => t.length > 0);

  for (const term of validTerms) {
    const idx = text.toLowerCase().indexOf(term.toLowerCase());
    if (idx >= 0) {
      return (
        <>
          {text.slice(0, idx)}
          <strong style={{ color: 'var(--color-primary)' }}>
            {text.slice(idx, idx + term.length)}
          </strong>
          {text.slice(idx + term.length)}
        </>
      );
    }
  }
  return text;
}
```

**File:** `frontend/src/components/FrameCard.tsx` — `[MODIFY]` (~5 dòng)

- [ ] Import `OcrSnippet`
- [ ] Thêm wrapper `<div className="mt-1 min-h-[16px]"> <OcrSnippet ocrMatches={result.evidence?.ocr_matches} /> </div>` trong footer div để đảm bảo card layout ổn định dù có hay không có OCR.

---

### M4 — Frame detail OCR panel

> **F1 fix (Scope decision W2):** W2 KHÔNG gọi `GET /api/frame/{frame_id}`. Điều kiện approve: `SearchResult.evidence.ocr_matches` trong mock/API của W2 phải chứa đủ dữ liệu để render detail panel. Nếu API thật chỉ trả snippet, task này chưa đủ và phải mở task riêng cho W3/detail-fetch.
> **F2/F10 fix:** Xử lý warning `ocr_not_available`.
> **S2 fix:** Confidence badge dùng semantic tokens.
> **S3/F5 fix:** Không giới hạn mất dữ liệu OCR; dùng scroll container hoặc `<details>` để xem toàn bộ entries.
> **S5 fix:** Không dùng line number cố định — mô tả semantic.
> **S8 fix:** Confidence `>= 0.8` = high (xanh), `< 0.8` = medium (vàng).

**File:** `frontend/src/components/OcrEvidencePanel.tsx` — `[NEW]` (~55 dòng)

Tách từ FramePreview để giữ FramePreview không vượt 200 dòng thay đổi.

- [ ] Props: `ocrMatches: OcrMatch[] | undefined`, `warnings?: string[]`
- [ ] Có OCR: hiển thị danh sách, mỗi entry gồm text, confidence, bbox
- [ ] Không có OCR + có warning `ocr_not_available`: hiển thị warning state
- [ ] Không có OCR + không warning: hiển thị empty state "Không có dữ liệu OCR"
- [ ] Cho phép hiển thị toàn bộ entries bằng cách bọc trong thẻ `<details>` hoặc scroll container. (KHÔNG dùng limit 5 cứng ngắc làm mất data của operator).
- [ ] Định dạng confidence bằng hàm `formatConfidence()` có khả năng nhận biết scale 0-1 (vd: 0.92) và 0-100 (vd: 92) để hiển thị đồng nhất.
- [ ] Confidence: `>= 0.8` (hoặc `>= 80`) → xanh `#16A34A`/`#F0FFF4`, `< 0.8` (hoặc `< 80`) → vàng `#D97706`/`#FFFBEB`

> **S2 ghi chú:** Các màu confidence badge là semantic colors ngoài Glassline palette (ngoại lệ có chủ đích).

**File:** `frontend/src/components/FramePreview.tsx` — `[MODIFY]` (~10 dòng)

- [ ] Import `OcrEvidencePanel`
- [ ] Nhận prop `warnings?: string[]` từ App truyền vào.
- [ ] Thêm `<OcrEvidencePanel ocrMatches={result.evidence?.ocr_matches} warnings={warnings} />` ngay sau metadata grid section.
- [ ] **W2 scope:** KHÔNG fetch `GET /api/frame/{frame_id}`. Dùng evidence từ `SearchResult` đã có.

---

### M5 — Stats bar polish & Loading Skeleton

**File:** `frontend/src/App.tsx` — `[MODIFY]` (~15 dòng)

- [ ] Stats bar hiển thị `appliedFilters.use_ocr` (không phải `searchFilters.use_ocr`)
- [ ] OCR ON: xanh `#16A34A`, OFF: `--text-muted`
- [ ] Không misleading khi toggle chưa search lại. Active/selected query text phải rõ ràng.
- [ ] Loading skeleton phải xuất hiện ở cả Search thông thường và Auto re-search (khi toggle Filter/OCR).

---

## 4. Tổng hợp files

| File | Action | Dòng |
|------|--------|------|
| `frontend/src/mocks/ocrMockData.ts` | `[NEW]` | ~50 |
| `frontend/src/components/FilterPanel.tsx` | `[NEW]` | ~80 |
| `frontend/src/components/OcrSnippet.tsx` | `[NEW]` | ~30 |
| `frontend/src/components/OcrEvidencePanel.tsx` | `[NEW]` | ~55 |
| `frontend/src/hooks/useSearch.ts` | `[MODIFY]` | ~20 |
| `frontend/src/App.tsx` | `[MODIFY]` | ~45 |
| `frontend/src/components/FrameCard.tsx` | `[MODIFY]` | ~5 |
| `frontend/src/components/FramePreview.tsx` | `[MODIFY]` | ~10 |

**Tổng:** ~295 dòng. 4 files mới + 4 files modify.

**Không thay đổi:** `ImageWithFallback.tsx`, `SearchBox.tsx`, `ResultGrid.tsx`, `design.md`, backend.

**`src/types/index.ts` — conditional modify:** Không thay đổi nếu các type W2 (`OcrMatch`, `SearchFilters`, `SearchResult.evidence.ocr_matches`) đã tồn tại đúng schema. Nếu thiếu, agent được phép cập nhật tối thiểu theo `api_contract.md` và TaskBrief. Không thêm field ngoài schema.

**Path convention (S4 fix):** Tất cả path trong contract dùng `frontend/src/...` (từ repo root). Code skeleton comment dùng `// frontend/src/...`. Agent chạy command từ `frontend/` thì dùng `src/...` cho import.

---

## 5. Risk Assessment

| Rủi ro | Xử lý |
|--------|-------|
| API chưa trả OCR evidence | Mock-first + env flag |
| FilterPanel overflow mobile | `overflow-x: auto` + flex-wrap |
| Toggle OCR misleading stats | `appliedFilters` pattern |
| OCR snippet giãn card | `truncate` + `OcrSnippet` return null khi rỗng |
| FramePreview quá dài | Tách `OcrEvidencePanel` + scroll container hoặc `<details>` để xem toàn bộ entries |
| Mock sai shape | Mock dùng `SearchResponse` wrapper |
| Stale frame detail | W2 dùng search result data, không fetch thêm |

---

## 6. Dependencies

| Chờ | Từ ai | Ảnh hưởng |
|-----|-------|-----------|
| API `use_ocr` behavior | Leader + Retrieval | Mock-first cho dev song song |
| OCR evidence fields | Retrieval + Leader | Mock data đúng type |

> **S9 rule:** W2 scope mặc định `all`. Query batch click giữ filter hiện tại. Không tự thay scope từ query batch.

---

## 7. Acceptance Criteria

### M1 — Mock
- [ ] Bắt buộc tạo cả `MOCK_VECTOR_RESPONSE` và `MOCK_OCR_RESPONSE` khớp `SearchResponse` type.
- [ ] `MOCK_VECTOR_RESPONSE` không có OCR evidence hoặc `ocr_matches: []`.
- [ ] OCR OFF mock mode dùng `MOCK_VECTOR_RESPONSE`, không render OCR chip/snippet/detail.
- [ ] OCR ON mock mode dùng `MOCK_OCR_RESPONSE`, render OCR chip/snippet/detail.
- [ ] Mock được import và sử dụng trong useSearch (env flag)
- [ ] `npm run build` pass với mock data

### M2 — FilterPanel + Layout
- [ ] OCR toggle hoạt động, `aria-pressed`, `type="button"`
- [ ] ASR/Object disabled, `type="button"`
- [ ] Desktop inline ≤48px, mobile không overflow
- [ ] FilterPanel không trong `<form>` search — render ở header hàng 2
- [ ] Auto re-search khi đổi filter + có searchQuery (toggle nhanh nhiều lần không render stale results nhờ AbortController). Có loading skeleton rõ ràng.
- [ ] Auto re-search khi đổi OCR/filter phải đóng FramePreview cũ (reset selected frame).
- [ ] `appliedFilters` pattern: stats bar không misleading
- [ ] Query batch select giữ filter hiện tại

### Layout — Header + Workbench (§2.5)
- [ ] Header: `height: auto` (không `72px` cứng), 2 hàng compact, 1 `border-bottom`
- [ ] Workbench desktop: `grid-template-columns: minmax(240px, 3fr) minmax(0, 7fr)` — QueryBatch trái, ResultGrid phải
- [ ] ResultGrid là vùng chính, không bị bóp nhỏ
- [ ] Card/thumbnail/skeleton không bị phá layout sau đổi cột
- [ ] Mobile ≤1023px: 1 cột, QueryBatch bên dưới có label rõ, không mất hẳn
- [ ] Modal/detail behavior không bị ảnh hưởng (open/close/Esc/OCR evidence)
- [ ] Query batch click không reset OCR toggle, không đổi scope

### M3 — OCR snippet
- [ ] Card có OCR hiển thị snippet 1 dòng + chip "OCR"
- [ ] `matched_terms` được highlight bold
- [ ] FrameCard reserve OCR snippet slot bằng `min-h-[16px]`. Card có OCR và không OCR không lệch height bất thường.
- [ ] `OcrSnippet` là component tách riêng

### M4 — OCR detail
- [ ] `OcrEvidencePanel` là component tách riêng
- [ ] Hiển thị text, confidence (>=0.8 xanh, <0.8 vàng), bbox
- [ ] Xem được toàn bộ entries OCR thông qua `<details>` hoặc scroll, không bị giới hạn.
- [ ] Warning `ocr_not_available` hiển thị rõ (được truyền đúng từ App qua props)
- [ ] Empty state khi không có OCR
- [ ] FramePreview không fetch API thêm trong W2

### M5 — Polish
- [ ] Stats bar hiển thị `appliedFilters.use_ocr`

### Build & QA
- [ ] `npm run lint` pass
- [ ] `npm run build` pass
- [ ] `wc -l` chỉ dùng để tham khảo tổng số dòng file.
- [ ] Dùng `git diff --numstat` để kiểm tra số dòng thêm/xóa mỗi file. Không file nào vượt 200 dòng thay đổi/lần.

### Manual QA checklist (S10 fix + v7 layout)
**Mock mode QA (VITE_USE_MOCK=true):**
- [ ] OCR OFF → dùng `MOCK_VECTOR_RESPONSE`, không hiện OCR chip/snippet/detail.
- [ ] OCR ON → dùng `MOCK_OCR_RESPONSE`, có OCR chip/snippet/detail.
- [ ] Open frame có OCR → detail panel hiển thị OCR.
- [ ] Open frame không OCR → empty state.

**API mode QA (VITE_USE_MOCK=false):**
- [ ] Search OCR OFF → verify request body gửi đi `use_ocr: false`.
- [ ] Search OCR ON → verify request body gửi đi `use_ocr: true`.
- [ ] Toggle OCR nhanh nhiều lần → verify không stale/crash.
- [ ] Toggle OCR khi chưa search → stats bar không hiện OCR ON.
- [ ] Query batch click → OCR toggle không bị reset.

**Layout QA (v7):**
1. Header không bị vỡ sau khi thêm FilterPanel hàng 2.
2. SearchBox vẫn submit bình thường.
3. OCR toggle không submit form ngoài ý muốn.
4. Desktop: QueryBatch trái, ResultGrid phải.
5. ResultGrid vẫn là vùng chính, không bị bóp quá nhỏ.
6. Mobile/tablet: QueryBatch vẫn truy cập được (scroll xuống).
7. Query batch click không reset OCR toggle.
8. Loading skeleton vẫn hiện đúng.
9. Warning/error không phá layout.
10. Modal detail vẫn mở/đóng đúng và hiển thị OCR evidence.

---

## 8. Query batch mobile/tablet (F4 fix + v7 layout)

W1 đã có responsive `@media (max-width: 1023px)` chuyển grid sang 1 cột.

Sau v7 layout change (QueryBatch trái → phải đảo vị trí), trên mobile QueryBatchPanel vẫn render xuống dưới ResultGrid (vì 1 cột). Thứ tự DOM trên mobile:

```text
Header (Logo + SearchBox + FilterPanel)
Main Result Panel + ResultGrid
QueryBatchPanel (scroll xuống)
```

W2 bổ sung:
- [ ] FilterPanel responsive: không ẩn hẳn trên mobile, `overflow-x: auto` nếu cần.
- [ ] QueryBatchPanel vẫn accessible trên mobile bằng cách scroll down.
- [ ] Thêm section title/label (vd: "Query Batch") rõ ràng trên mobile/tablet để user dễ nhận diện phần này.
- [ ] Không thêm tab/drawer trong W2 — chỉ đảm bảo không mất hẳn.
- [ ] **Bắt buộc:** Vì desktop DOM order là QueryBatch (cột 1) → ResultGrid (cột 2), trên mobile 1 cột QueryBatch sẽ xuất hiện TRÊN ResultGrid. **Phải dùng CSS `order`** để ResultGrid hiển thị trước QueryBatchPanel trên mobile:

```css
@media (max-width: 1023px) {
  #query-batch-column { order: 2; }
  #result-panel-column { order: 1; }
}
```

---

## 9. Thứ tự thực hiện

```
M1 (mock) → M2a (FilterPanel) → M2b (useSearch) → M2c (App) → M3 (OcrSnippet + FrameCard) → M4 (OcrEvidencePanel + FramePreview) → M5 (polish) → QA
```

---

## 10. Push Protocol

1. `npm run lint` — pass
2. `npm run build` — pass
3. Kiểm tra thay đổi dòng: `git diff --stat` và `git diff --numstat` (quy tắc 200 dòng thay đổi/lần chỉ áp dụng cho code, không áp dụng cho docs/contracts).
4. Branch: `feature/W2-ui-ocr-filter-panel`
5. Commits:
   - `feat(ui): Thêm mock OCR data scaffold với SearchResponse wrapper`
   - `feat(ui): Thêm FilterPanel với OCR toggle và auto re-search`
   - `feat(ui): useSearch hỗ trợ filters param và mock mode`
   - `feat(ui): Thêm OcrSnippet với matched_terms highlight`
   - `feat(ui): Thêm OcrEvidencePanel với confidence badge và full OCR entries`
   - `style(ui): Stats bar appliedFilters OCR indicator`

---

## 11. Revision Log

| Version | Ngày | Thay đổi |
|---------|------|----------|
| v1 | 2026-05-27 | Contract ban đầu |
| v2 | 2026-05-27 | Fix 10 Must Fix + 10 Should Fix từ review. Tách OcrSnippet, OcrEvidencePanel. Mock dùng SearchResponse. appliedFilters pattern. type="button". Confidence >=0.8. Max 5 entries. Auto re-search. Manual QA checklist. Path chuẩn hóa. Responsive FilterPanel. |
| v3 | 2026-05-27 | Fix F1-F5 và S1-S5 từ review v2. Làm rõ scope không fetch api frame detail. Định tuyến warnings props. Tách mock/API QA. Clarify expand OCR text behavior. |
| v4 | 2026-05-27 | Áp dụng 15 Must Fix cuối cùng từ W2 UI Contract Review (Mock OCR/Vector separation, Parse env, chung helper xử lý state, normalize filters, full detail view, v.v). |
| v5 | 2026-05-27 | Fix F1-F10: MOCK_VECTOR_RESPONSE skeleton/QA, xoá max entries trong M4/Risk/Commit, sửa duplicate ReactNode import, thêm reserve slot min-height cho FrameCard, sửa rule diff 200 dòng. |
| v6 | 2026-05-27 | Fix lỗi tham chiếu `wc -l` ở mục 1 và thêm logic `setSelectedResult(null)` khi auto re-search trong `handleFilterChange` để tránh leak UI state. |
| v7 | 2026-05-28 | **Layout W2 — Workbench + Header.** Thêm §2.5 layout spec sát TaskBrief wireframe: header 2 hàng compact (bỏ `72px` cứng, FilterPanel hàng 2), workbench đảo từ `7fr-3fr` (result-trái) sang `3fr-7fr` (QueryBatch-trái, ResultGrid-phải), mobile dùng CSS `order` để ResultGrid lên trên, bổ sung Layout Acceptance Criteria + Layout QA checklist 10 điểm. Chỉ thay đổi layout/CSS, không đụng logic search. |
| v8 | 2026-05-28 | **Pre-approve fix 4 điểm:** (1) Bổ sung 4 tài liệu bắt buộc thiếu từ TaskBrief (w1.md, query_batch_workflow, competition_strategy, M03_OCR). (2) Làm rõ "không đụng logic search" chỉ áp dụng cho §2.5 layout, W2 vẫn implement M2b/M2c. (3) Nới rule `src/types/index.ts` — cho phép cập nhật tối thiểu nếu type OCR chưa tồn tại. (4) Bắt buộc CSS `order` mobile để ResultGrid hiển thị trước QueryBatch. |
