# CONTRACT — UI Engineer W1: React Search Grid MVP

> **Role:** Full-stack / UI Engineer
> **Phase:** 1 — Foundation | **Tuần:** W1 (19/5 → 25/5/2026)
> **Nguồn Task Brief:** `docs/TaskBrief/UIEngineer/phase1/w1.md`
> **Nhánh:** `feature/W1-ui-search-grid`
> **Ngày tạo contract:** 2026-05-20
> **Revision:** v3 — 2026-05-21 (status update sau code review)
> **Trạng thái:** 🔧 CODE GENERATED - REVIEWED, CHỜ FIX P1/P2

---

## 0. Tài liệu đã đọc

| # | File | ✅ |
|---|------|----|
| 1 | `docs/VibeCode.md` | ✅ |
| 2 | `docs/Guideline.md` | ✅ |
| 3 | `docs/Conventions/CodingStandard.md` | ✅ |
| 4 | `docs/Conventions/Rule.md` | ✅ |
| 5 | `docs/Conventions/WorkFlow.md` | ✅ |
| 6 | `docs/Architecture/api_contract.md` | ✅ |
| 7 | `docs/Architecture/architecture_overview.md` | ✅ |
| 8 | `docs/Modules/3.InterfaceLayer/M12_SearchUI.md` | ✅ |
| 9 | `docs/Data/query_batch_workflow.md` | ✅ |
| 10 | `docs/RoadMap/MasterRoadMap.md` | ✅ |
| 11 | `docs/RoadMap/phase1_foundation/W1_CoreRetrieval.md` | ✅ |
| 12 | `docs/TaskBrief/UIEngineer/phase1/w1.md` | ✅ |
| 13 | `docs/ContractForAI/Leader/phase1/W1/leader_w1_code_review_contract.md` | ✅ |

---

## 1. Tổng quan micro-task groups

| Group | Tên | Ước lượng | Depends on | Files |
|-------|-----|-----------|------------|-------|
| G1 | Project Init (Vite + React + TS + Tailwind) | 0.5 ngày | Leader repo | `[NEW]` toàn bộ `frontend/` |
| G2 | SearchBox Component | 0.5 ngày | G1 | `[NEW]` `src/components/SearchBox.tsx` |
| G3 | ResultGrid + FrameCard | 1 ngày | G1 | `[NEW]` `src/components/ResultGrid.tsx`, `FrameCard.tsx`, `src/types/index.ts` |
| G4 | API Integration (useSearch hook) | 0.5 ngày | G1, Leader API | `[NEW]` `src/hooks/useSearch.ts`, `src/utils/api.ts` |
| G5 | Frame Preview Modal | 0.5 ngày | G3 | `[NEW]` `src/components/FramePreview.tsx` |
| G6 | App Assembly + Polish | 0.5 ngày | G2-G5 | `[MODIFY]` `src/App.tsx`, `src/index.css`, `index.html` |
| G7 | QueryBatch Placeholder | 0.5 ngày | G4 | `[NEW]` `src/components/QueryBatchPanel.tsx` |

---

## 2. Checklist Plan chi tiết

### G1 — Project Init

- [ ] Chạy `npm create vite@latest frontend -- --template react-ts` trong root `v-mars/`
- [ ] `cd frontend && npm install`
- [ ] `npm install -D tailwindcss @tailwindcss/vite`
- [ ] `npm install axios react-icons`
- [ ] Cấu hình `vite.config.ts` thêm plugin `tailwindcss()`
- [ ] `src/index.css`: thêm `@import "tailwindcss";`
- [ ] Tạo file `.env` với `VITE_API_BASE_URL=http://localhost:8000`
- [ ] Tạo `src/utils/api.ts` với axios instance dùng `import.meta.env.VITE_API_BASE_URL`
- [ ] Thêm helper `getImageUrl(path: string): string` trong `api.ts` để tập trung URL cho `<img>`
- [ ] Verify: `npm run dev` → trang trắng + Tailwind hoạt động

**Files:**

| File | Action | Dòng ước lượng |
|------|--------|----------------|
| `frontend/vite.config.ts` | `[MODIFY]` | ~15 |
| `frontend/src/index.css` | `[MODIFY]` | ~5 |
| `frontend/src/utils/api.ts` | `[NEW]` | ~20 |
| `frontend/.env` | `[NEW]` | ~3 |

**Code Skeleton — api.ts:**

```ts
// src/utils/api.ts
import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const api = axios.create({ baseURL: API_BASE_URL });

/** Tập trung tạo URL cho static assets (thumbnails, frames). */
export function getImageUrl(path: string): string {
  return `${API_BASE_URL}${path}`;
}

export default api;
```

---

### G2 — SearchBox Component

- [ ] `src/components/SearchBox.tsx`:
  - Text input full-width, placeholder "Nhập truy vấn tìm kiếm..."
  - Submit button hoặc Enter
  - Loading spinner khi đang search
  - Props: `onSearch(query: string) => void`, `loading: boolean`
- [ ] Auto-focus on page load
- [ ] Dark theme styling: bg `#0f172a` / slate-900, rounded input, focus ring, gradient button

**Files:**

| File | Action | Dòng ước lượng |
|------|--------|----------------|
| `frontend/src/components/SearchBox.tsx` | `[NEW]` | ~70 |

**Code Skeleton:**

```tsx
// src/components/SearchBox.tsx
import { useState, useRef, useEffect, FormEvent } from 'react';
import { FiSearch } from 'react-icons/fi';

interface SearchBoxProps {
  onSearch: (query: string) => void;
  loading: boolean;
}

export default function SearchBox({ onSearch, loading }: SearchBoxProps) {
  const [query, setQuery] = useState('');
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => { inputRef.current?.focus(); }, []);

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (query.trim()) onSearch(query.trim());
  };

  return (
    <form onSubmit={handleSubmit} className="flex gap-2 w-full max-w-3xl mx-auto">
      <input ref={inputRef} value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="Nhập truy vấn tìm kiếm..."
        className="flex-1 px-4 py-3 rounded-lg bg-slate-800 border border-slate-600
                   text-white placeholder-slate-400 focus:outline-none focus:ring-2
                   focus:ring-blue-500" />
      <button type="submit" disabled={loading || !query.trim()}
        className="px-6 py-3 rounded-lg bg-gradient-to-r from-blue-600 to-purple-600
                   text-white font-medium disabled:opacity-50 flex items-center gap-2">
        {loading ? '...' : <><FiSearch /> Tìm kiếm</>}
      </button>
    </form>
  );
}
```

---

### G3 — ResultGrid + FrameCard + Types

- [ ] `src/types/index.ts`: định nghĩa `SearchResult` bám `api_contract.md`
- [ ] `src/components/FrameCard.tsx`:
  - Thumbnail 150×150
  - Score badge góc trên phải
  - Rank number góc trên trái
  - Hover: scale-up nhẹ, border highlight
  - Click handler: `onClick(result)`
- [ ] `src/components/ResultGrid.tsx`:
  - CSS Grid: `grid-template-columns: repeat(auto-fill, minmax(150px, 1fr))`
  - Props: `results: SearchResult[]`, `onSelect(result) => void`
  - Empty state: "Nhập query để bắt đầu tìm kiếm"
  - No results state: "Không tìm thấy kết quả"

**Files:**

| File | Action | Dòng ước lượng |
|------|--------|----------------|
| `frontend/src/types/index.ts` | `[NEW]` | ~30 |
| `frontend/src/components/FrameCard.tsx` | `[NEW]` | ~60 |
| `frontend/src/components/ResultGrid.tsx` | `[NEW]` | ~50 |

**Code Skeleton — Types:**

```ts
// src/types/index.ts
export interface SearchResult {
  frame_id: string;
  video_id: string;
  timestamp: number;
  score: number;
  rank: number;
  thumbnail_url: string;
  frame_url?: string;
  channel_scores?: Record<string, number | null>;
  evidence?: {
    ocr_matches?: unknown[];
    asr_matches?: unknown[];
    objects?: unknown[];
    caption?: string | null;
  };
}

export interface SearchResponse {
  success: boolean;
  data: {
    query_plan?: { query_en?: string; query_type?: string; };
    results: SearchResult[];
    total: number;
  };
  message: string;
  meta: {
    query_time_ms: number;
    models_used?: string[];
    warnings?: string[];
  };
}
```

**Code Skeleton — FrameCard:**

```tsx
// src/components/FrameCard.tsx
import { SearchResult } from '../types';
import { getImageUrl } from '../utils/api';

interface FrameCardProps {
  result: SearchResult;
  onClick: (result: SearchResult) => void;
}

export default function FrameCard({ result, onClick }: FrameCardProps) {
  return (
    <div onClick={() => onClick(result)}
      className="relative group cursor-pointer rounded-lg overflow-hidden
                 border-2 border-transparent hover:border-blue-500
                 transition-all duration-200 hover:scale-105">
      <span className="absolute top-1 left-1 bg-black/70 text-white text-xs
                        px-1.5 py-0.5 rounded z-10">#{result.rank}</span>
      <span className="absolute top-1 right-1 bg-blue-600/80 text-white text-xs
                        px-1.5 py-0.5 rounded z-10">{result.score.toFixed(2)}</span>
      <img src={getImageUrl(result.thumbnail_url)}
           alt={`Frame ${result.frame_id}`}
           className="w-full h-[150px] object-cover bg-slate-800" loading="lazy" />
    </div>
  );
}
```

---

### G4 — API Integration (useSearch hook)

- [ ] `src/hooks/useSearch.ts`:
  - State: `results`, `loading`, `queryTime`, `error`, `warnings`
  - `search(query)` gọi `POST /api/search` với `top_k=50`, `filters.scope_id='all'`, `mode='manual'`
  - **Race condition guard:** Dùng `AbortController` để hủy request cũ khi user gõ query mới
  - **Error discrimination:** Phân biệt axios error (trích `response.data.message`) vs network error vs abort error
  - Nếu response có `meta.warnings`, lưu vào state

**Files:**

| File | Action | Dòng ước lượng |
|------|--------|----------------|
| `frontend/src/hooks/useSearch.ts` | `[NEW]` | ~50 |

**Code Skeleton:**

```ts
// src/hooks/useSearch.ts
import { useState, useRef } from 'react';
import axios from 'axios';
import api from '../utils/api';
import { SearchResult, SearchResponse } from '../types';

export default function useSearch() {
  const [results, setResults] = useState<SearchResult[]>([]);
  const [loading, setLoading] = useState(false);
  const [queryTime, setQueryTime] = useState(0);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [warnings, setWarnings] = useState<string[]>([]);

  // AbortController ref: hủy request cũ khi user gõ query mới
  const abortRef = useRef<AbortController | null>(null);

  const search = async (query: string) => {
    // Hủy request đang pending (nếu có) trước khi gửi request mới
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setLoading(true);
    setError(null);
    try {
      const res = await api.post<SearchResponse>('/api/search', {
        query, top_k: 50,
        filters: { scope_id: 'all', video_ids: [] },
        mode: 'manual'
      }, { signal: controller.signal });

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
      // Bỏ qua lỗi do abort (user gõ query mới) — không cập nhật state
      if (axios.isCancel(err)) return;

      // Trích xuất message từ backend error response (api_contract.md §1)
      if (axios.isAxiosError(err) && err.response?.data) {
        const serverMsg = err.response.data.message
          || `Lỗi server (${err.response.status})`;
        setError(serverMsg);
      } else {
        setError('Không thể kết nối server');
      }
      setResults([]);
    } finally {
      setLoading(false);
    }
  };

  return { results, loading, queryTime, total, error, warnings, search };
}
```

---

### G5 — Frame Preview Modal

- [ ] `src/components/FramePreview.tsx`:
  - Modal overlay khi click thumbnail
  - Full-size frame (336×336)
  - Thông tin: frame_id, video_id, timestamp, score
  - Close: click outside hoặc Esc

**Files:**

| File | Action | Dòng ước lượng |
|------|--------|----------------|
| `frontend/src/components/FramePreview.tsx` | `[NEW]` | ~80 |

**Code Skeleton:**

```tsx
// src/components/FramePreview.tsx
import { useEffect, useCallback } from 'react';
import { FiX } from 'react-icons/fi';
import { SearchResult } from '../types';
import { getImageUrl } from '../utils/api';

interface FramePreviewProps {
  result: SearchResult;
  onClose: () => void;
}

export default function FramePreview({ result, onClose }: FramePreviewProps) {
  const frameSrc = getImageUrl(result.frame_url ?? result.thumbnail_url);

  const handleKeyDown = useCallback((e: KeyboardEvent) => {
    if (e.key === 'Escape') onClose();
  }, [onClose]);

  useEffect(() => {
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown]);

  return (
    <div className="fixed inset-0 z-50 bg-black/80 flex items-center justify-center"
         onClick={onClose}>
      <div className="bg-slate-900 rounded-xl p-4 max-w-lg relative"
           onClick={(e) => e.stopPropagation()}>
        <button onClick={onClose}
          className="absolute top-2 right-2 text-slate-400 hover:text-white">
          <FiX size={24} />
        </button>
        <img src={frameSrc} alt={result.frame_id}
             className="w-[336px] h-[336px] object-contain rounded-lg" />
        <div className="mt-3 text-slate-300 text-sm space-y-1">
          <p><span className="text-slate-500">Frame:</span> {result.frame_id}</p>
          <p><span className="text-slate-500">Video:</span> {result.video_id}</p>
          <p><span className="text-slate-500">Timestamp:</span> {result.timestamp}s</p>
          <p><span className="text-slate-500">Score:</span> {result.score.toFixed(4)}</p>
        </div>
      </div>
    </div>
  );
}
```

---

### G6 — App Assembly + Polish

- [ ] `src/App.tsx`: combine SearchBox + ResultGrid + FramePreview
- [ ] Layout: Header → SearchBox → Stats bar → Grid
- [ ] Dark theme toàn bộ (bg `#0f172a`)
- [ ] Responsive: 2 cols mobile, 4 cols tablet, 6 cols desktop
- [ ] `index.html`: Favicon + title "V-MARS Search"
- [ ] Hiển thị query time + warnings

**Files:**

| File | Action | Dòng ước lượng |
|------|--------|----------------|
| `frontend/src/App.tsx` | `[MODIFY]` | ~80 |
| `frontend/src/index.css` | `[MODIFY]` | ~10 |
| `frontend/index.html` | `[MODIFY]` | ~5 |

---

### G7 — QueryBatch Placeholder

- [ ] `src/components/QueryBatchPanel.tsx`:
  - Danh sách query mock: `query_id`, `query_text`, `status`
  - Click query → callback đưa text vào search box
  - Scope selector mặc định `all`
  - Không hard-code Codabench

**Files:**

| File | Action | Dòng ước lượng |
|------|--------|----------------|
| `frontend/src/components/QueryBatchPanel.tsx` | `[NEW]` | ~80 |

---

## 3. Risk Assessment

| Rủi ro | Xác suất | Ảnh hưởng | Xử lý |
|--------|----------|-----------|-------|
| API CORS lỗi (`5173` → `8000`) | Trung bình | UI không gọi được API | Leader đã config CORS; verify trước G4 |
| Thumbnail path sai / static mount | Trung bình | Hình không hiển thị | Kiểm tra với Leader; fallback placeholder |
| Leader API chưa sẵn sàng 22/5 | Thấp | Chặn G4 | Mock 20 fake results trong `useSearch.ts` |
| Tailwind v4 breaking changes | Thấp | Config lỗi | Theo docs mới; fallback v3 nếu cần |
| Grid chậm >100 items | Thấp (W1 ~50) | Lag | OK cho W1; `react-window` W3-W4 |

---

## 4. Dependencies

| Chờ | Từ ai | Khi nào | Fallback |
|-----|-------|---------|----------|
| Repo access | Leader | 19/5 | Branch riêng |
| `POST /api/search` | Leader + Retrieval | 22/5 | Mock data |
| Thumbnails static | Leader | 22/5 | Placeholder image |
| CORS config | Leader | 20/5 | Verify `backend/app.py` |

---

## 5. Acceptance Criteria

- [ ] `npm run dev` → UI dark theme, không lỗi console
- [ ] Gõ query → grid thumbnails hiện ra
- [ ] Click thumbnail → preview modal
- [ ] Esc đóng modal
- [ ] Query time hiển thị
- [ ] Search request gửi `filters.scope_id='all'`
- [ ] `SearchResult` type có `channel_scores` + `evidence` optional
- [ ] Có `QueryBatchPanel.tsx` placeholder
- [ ] Responsive 2/4/6 cols
- [ ] Nhánh `feature/W1-ui-search-grid`
- [ ] Commit convention: `feat(ui): <mô tả tiếng Việt>`

---

## 6. Lịch trình

```
20/5: G1 Project Init → G2 SearchBox
21/5: G3 ResultGrid + FrameCard + Types
22/5: G4 API Integration
23/5: G5 FramePreview Modal
24/5: G6 App Assembly → G7 QueryBatch Placeholder
25/5: Integration test + push + PR
```

---

## 7. Push Protocol

1. **Lint:** Không lỗi đỏ `npm run dev`
2. **Branch:** `feature/W1-ui-search-grid`
3. **Commit:** `feat(ui): <mô tả tiếng Việt>`
4. **Push:** Kèm contract file

---

## 8. Revision Log

| Version | Ngày | Thay đổi |
|---------|------|----------|
| v1 | 2026-05-20 | Contract ban đầu |
| v2 | 2026-05-20 | Fix 3 lỗi critical từ Tech Lead review: (1) Thay hard-code `localhost:8000` bằng `VITE_API_BASE_URL` env var + helper `getImageUrl()` trong G1/G3/G5; (2) Thêm `AbortController` chống race condition trong G4 `useSearch`; (3) Phân biệt axios error / network error / abort error thay vì catch-all trong G4 |
| v3 | 2026-05-21 | Cập nhật trạng thái sau code review. Thêm Review Log section. |

---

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

> **Lưu ý:** Verification status sẽ được cập nhật thành `pass`/`fail` sau khi code fix thực tế được sinh và kiểm thử.
