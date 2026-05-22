# CODE REVIEW FINDINGS - UI Engineer W1 Search Grid

> Vai trò review: Full-stack / UI Engineer
> Phase: 1 - Foundation | Week: W1
> Branch: `feature/W1-ui-search-grid`
> Ngày review: 2026-05-20
> Reviewer: Senior AI Engineer + Tech Lead + Code Reviewer
> Scope: Đối chiếu code UI W1 với `docs/TaskBrief/UIEngineer/phase1/w1.md`, contract UI W1, API contract, backend `/api/search`, và static file mount.

---

## 1. Executive Summary

UI W1 đã đạt phần lớn MVP search grid:

- React + Vite + TypeScript + Tailwind project đã có.
- Search box gọi `POST /api/search`.
- Request gửi `filters.scope_id = "all"` và `filters.video_ids = []`.
- Result grid, frame card, score/rank badge, preview modal, query time, warning display và query batch placeholder đã có.
- TypeScript types bám response envelope trong `docs/Architecture/api_contract.md`.
- Frontend lint pass.
- Frontend production build pass sau khi chạy ngoài sandbox vì native Tailwind/Vite trên Windows bị `EPERM` trong sandbox.
- Backend smoke API pass; `/api/search` trả response đúng contract trong mock mode.

Kết luận hiện tại: **PARTIAL PASS cho W1 UI MVP**. Code đủ gần để tiếp tục, nhưng chưa nên đánh dấu DONE vì còn 5 lỗi/gap cần xử lý trước PR:

1. Loading state có race condition khi search liên tiếp.
2. Demo grid có nguy cơ hiện ảnh vỡ vì static path đúng nhưng file ảnh chưa tồn tại và UI chưa có fallback.
3. Query Batch click chưa đồng bộ text vào ô search.
4. Contract UI vẫn ghi `CHỜ APPROVE` dù source code đã được sinh.
5. UI hiện còn thiên về demo search page, chưa tối ưu đủ cho workflow thi đấu/operator.

---

## 2. Review Basis

### 2.1. Tài liệu đã đối chiếu

| File | Mục đích |
|---|---|
| `docs/VibeCode.md` | Quy trình contract-first, review/approve, 200 dòng, benchmark/log |
| `docs/TaskBrief/UIEngineer/phase1/w1.md` | Nguồn yêu cầu chính cho UI W1 |
| `docs/ContractForAI/UIEngineer/phase1/W1/ui_w1_search_grid_contract.md` | Contract triển khai UI search grid |
| `docs/Architecture/api_contract.md` | Contract request/response `/api/search`, `thumbnail_url`, `frame_url`, `meta.warnings` |
| `docs/Data/query_batch_workflow.md` | Yêu cầu query batch gắn `scope_id`/`video_ids` |
| `docs/Modules/3.InterfaceLayer/M12_SearchUI.md` | M12 Search UI, result grid, preview, batch panel |
| `docs/Competition/competition_strategy.md` | UI manual workflow và fallback khi không thấy thumbnail |

### 2.2. Code đã review

| File | Vai trò |
|---|---|
| `frontend/src/utils/api.ts` | Axios base URL và helper `getImageUrl()` |
| `frontend/src/hooks/useSearch.ts` | Hook gọi `/api/search`, loading/error/warnings state |
| `frontend/src/types/index.ts` | TypeScript API response/result types |
| `frontend/src/App.tsx` | App assembly, stats, warnings, grid + query batch layout |
| `frontend/src/components/SearchBox.tsx` | Search input, submit, loading button |
| `frontend/src/components/ResultGrid.tsx` | Empty/no-result state và CSS grid |
| `frontend/src/components/FrameCard.tsx` | Thumbnail card, rank/score badge |
| `frontend/src/components/FramePreview.tsx` | Modal preview và Esc close |
| `frontend/src/components/QueryBatchPanel.tsx` | Mock query batch placeholder |
| `frontend/vite.config.ts` | Vite + React + Tailwind plugin |
| `frontend/package.json` | Scripts/dependencies |
| `backend/app.py` | CORS và static mount `/thumbnails`, `/frames` |
| `backend/api/routes.py` | `/api/search`, response meta, query plan |
| `backend/search/engine.py` | Mock/real search result URL generation |

---

## 3. TaskBrief Compliance Matrix

| Requirement từ TaskBrief UI W1 | Evidence hiện tại | Status |
|---|---|---|
| React + Vite + Tailwind project init | `frontend/package.json`, `frontend/vite.config.ts`, `frontend/src/index.css` | PASS |
| Search box gọi API | `SearchBox.tsx` + `useSearch.ts` gọi `api.post('/api/search')` | PASS |
| Grid thumbnails | `ResultGrid.tsx` + `FrameCard.tsx` render `<img>` thumbnail | PARTIAL |
| Click thumbnail xem ảnh lớn hơn | `FramePreview.tsx` dùng `frame_url ?? thumbnail_url` | PASS |
| Responsive grid 4-6 columns | CSS grid `repeat(auto-fill, minmax(150px, 1fr))` | PASS |
| Types bám API contract | `SearchResult`, `SearchResponse` có `channel_scores`, `evidence`, `meta.warnings` | PASS |
| Request hỗ trợ `filters.scope_id` / `filters.video_ids` | `useSearch.ts` gửi `{ scope_id: 'all', video_ids: [] }` | PASS |
| Query batch placeholder | `QueryBatchPanel.tsx` có mock list và click callback | PARTIAL |
| Query time display | `App.tsx` hiển thị `queryTime` | PASS |
| `meta.warnings` display | `App.tsx` hiển thị `warnings.join('; ')` | PASS |
| Backend static mount cho thumbnail/frame | `backend/app.py` mount `/thumbnails`, `/frames` | PASS về mount, PARTIAL về file ảnh |

---

## 4. Findings

### P1 - Loading state race condition khi search liên tiếp

**Severity:** P1
**File:** `frontend/src/hooks/useSearch.ts`
**Lines liên quan:** `18-65`

#### Evidence

`useSearch()` abort request cũ trước khi tạo request mới:

```ts
abortRef.current?.abort();
const controller = new AbortController();
abortRef.current = controller;
```

Nhưng `finally` của request cũ vẫn có thể chạy sau đó và gọi:

```ts
setLoading(false);
```

#### Vì sao lỗi

Khi user search nhanh nhiều lần:

1. Search A bắt đầu, `loading = true`.
2. Search B bắt đầu, abort Search A, `loading = true`.
3. Catch/finally của Search A chạy sau Search B đã bắt đầu.
4. Search A gọi `setLoading(false)`.
5. UI báo hết loading trong khi Search B vẫn đang pending.

Đây là race condition state management. Nó ảnh hưởng trực tiếp trải nghiệm W1 vì search box/loading state là một phần Definition of Done.

#### Impact

- User tưởng search đã xong dù request mới vẫn đang chạy.
- Có thể click/search tiếp trong trạng thái không chính xác.
- Stats/error state có thể bị hiểu sai nếu backend chậm.

#### Fix đề xuất

Chỉ clear loading nếu request hiện tại vẫn là controller mới nhất:

```ts
finally {
  if (abortRef.current === controller) {
    setLoading(false);
  }
}
```

Tương tự, các state update trong `catch` cũng nên guard theo controller nếu muốn tuyệt đối tránh stale update.

#### Acceptance Criteria

- Search liên tiếp 2-3 lần nhanh không làm loading tắt sớm.
- Request cũ bị abort không ghi đè state của request mới.
- `npm run lint` pass.
- `npm run build` pass.

---

### P1 - Thumbnail URL nối đúng backend base URL, nhưng demo grid vẫn có thể hiện ảnh vỡ

**Severity:** P1
**Files:** `frontend/src/utils/api.ts`, `frontend/src/components/FrameCard.tsx`, `frontend/src/components/FramePreview.tsx`, `backend/app.py`, `backend/search/engine.py`

#### Evidence frontend

`frontend/src/utils/api.ts`:

```ts
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export function getImageUrl(path: string): string {
  return `${API_BASE_URL}${path}`;
}
```

`frontend/src/components/FrameCard.tsx`:

```tsx
<img
  src={getImageUrl(result.thumbnail_url)}
  alt={`Frame ${result.frame_id}`}
  className="w-full h-[150px] object-cover"
  loading="lazy"
/>
```

#### Evidence backend

`backend/app.py` mount static đúng thiết kế:

```py
_static_dirs = {
    "thumbnails": settings.thumbnail_dir,
    "frames": settings.frame_dir,
}
for mount_name, dir_path in _static_dirs.items():
    path = Path(dir_path)
    path.mkdir(parents=True, exist_ok=True)
    app.mount(f"/{mount_name}", StaticFiles(directory=str(path)), name=mount_name)
```

`backend/search/engine.py` trả URL dạng:

```py
"thumbnail_url": _static_url(row["thumbnail_path"], "thumbnails"),
"frame_url": _static_url(row["frame_path"], "frames"),
```

Smoke check local cho thấy `/api/search` trả:

```text
/thumbnails/video_001/thumb_0000.jpg
```

Nhưng GET static file hiện trả:

```text
GET /thumbnails/video_001/thumb_0000.jpg -> 404
```

Lý do: folder `data/thumbnails` và `data/frames` tồn tại, nhưng không có file ảnh demo tương ứng.

#### Kết luận theo lưu ý reviewer

- `VITE_API_BASE_URL` được dùng đúng cho API và image URL.
- Backend mount `/thumbnails` và `/frames` đúng cổng/base URL khi backend chạy port 8000.
- Vấn đề không nằm ở cách nối URL hay static mount, mà nằm ở việc static file thật chưa có và UI chưa có fallback khi ảnh 404.

#### Impact

- DoD "Gõ query -> grid thumbnails hiện ra" chưa đảm bảo trong demo local hiện tại.
- Nếu M01 chưa cung cấp ảnh, UI W1 sẽ hiển thị broken image thay vì placeholder.
- Preview modal cũng có thể hiển thị ảnh vỡ nếu `frame_url` 404.

#### Fix đề xuất

Có 2 hướng, nên làm cả hai:

1. Frontend fallback:

```tsx
<img
  src={getImageUrl(result.thumbnail_url)}
  onError={(event) => {
    event.currentTarget.src = '/icons.svg';
  }}
  ...
/>
```

Tốt hơn là tạo placeholder rõ ràng hơn, ví dụ `frontend/public/placeholder-frame.svg`.

2. Backend/demo data:

- Hoặc tạo sample thumbnail/frame files cho 50 demo frames.
- Hoặc `scripts/init_db.py --demo` chỉ insert path tới file placeholder có tồn tại.
- Hoặc backend trả warning trong `meta.warnings` khi demo image files missing.

#### Acceptance Criteria

- Với DB demo hiện tại, grid không hiện broken image.
- Nếu image thật tồn tại, UI vẫn dùng image thật.
- Nếu image 404, card vẫn giữ layout 150px và có placeholder rõ.
- Static check một URL demo trả 200 hoặc UI fallback hoạt động rõ ràng.

---

### P2 - Query Batch click chưa đồng bộ text vào SearchBox input

**Severity:** P2
**Files:** `frontend/src/App.tsx`, `frontend/src/components/SearchBox.tsx`, `frontend/src/components/QueryBatchPanel.tsx`

#### Evidence

`QueryBatchPanel.tsx` click callback:

```tsx
onClick={() => onSelectQuery(q.query_text)}
```

`App.tsx` nhận callback và set `searchQuery`:

```ts
const handleQuerySelect = useCallback(
  (queryText: string) => {
    setSearchQuery(queryText);
    search(queryText);
  },
  [search]
);
```

Nhưng `SearchBox.tsx` tự giữ internal state:

```ts
const [query, setQuery] = useState('');
```

`SearchBox` không nhận `value` từ `App`, nên `setSearchQuery(queryText)` chỉ ảnh hưởng stats bar, không làm text xuất hiện trong input.

#### Vì sao lỗi

TaskBrief yêu cầu:

> Click query -> đưa text vào search box

Hiện tại click query có gọi search, nhưng không đưa text vào ô input. Đây là mismatch giữa behavior thật và wording trong brief.

#### Impact

- Operator không thấy query batch nào vừa được chọn trong search box.
- Nếu muốn sửa nhẹ query batch text trước khi search lại, user phải gõ lại.
- Query batch workflow sau W1 dễ bị lệch khi thêm scope/batch thật.

#### Fix đề xuất

Đổi `SearchBox` thành controlled component:

```ts
interface SearchBoxProps {
  value: string;
  onChange: (query: string) => void;
  onSearch: (query: string) => void;
  loading: boolean;
}
```

Trong `App.tsx`:

```tsx
<SearchBox
  value={searchQuery}
  onChange={setSearchQuery}
  onSearch={handleSearch}
  loading={loading}
/>
```

Trong `SearchBox.tsx`, bỏ state nội bộ và dùng `value/onChange` từ props.

#### Acceptance Criteria

- Click query trong `QueryBatchPanel` làm text hiện trong search input.
- User có thể sửa text trong input sau khi chọn query batch.
- Search bằng Enter vẫn hoạt động.
- Auto-focus vẫn giữ nguyên.

---

### P2 - Contract UI chưa cập nhật trạng thái sau khi code đã được sinh

**Severity:** P2
**File:** `docs/ContractForAI/UIEngineer/phase1/W1/ui_w1_search_grid_contract.md`

#### Evidence

Header contract đang ghi:

```md
> **Trạng thái:** ⏳ CHỜ APPROVE (v2)
```

Trong khi repo đã có đầy đủ source files frontend:

- `frontend/src/App.tsx`
- `frontend/src/hooks/useSearch.ts`
- `frontend/src/components/SearchBox.tsx`
- `frontend/src/components/ResultGrid.tsx`
- `frontend/src/components/FrameCard.tsx`
- `frontend/src/components/FramePreview.tsx`
- `frontend/src/components/QueryBatchPanel.tsx`
- `frontend/src/utils/api.ts`
- `frontend/src/types/index.ts`

#### Vì sao lỗi

Theo VibeCode, contract là audit artifact. Khi code đã sinh, contract không nên tiếp tục ghi trạng thái "chờ approve" nếu thực tế đã bước qua giai đoạn code.

#### Impact

- Reviewer đọc contract sẽ hiểu sai trạng thái.
- PR dễ bị đánh giá là vi phạm flow contract-first.
- Không có fix log/verification log gắn với contract gốc.

#### Fix đề xuất

Cập nhật contract theo dạng additive, không rewrite toàn bộ:

```md
> **Trạng thái:** CODE GENERATED - REVIEWED, CHỜ FIX P1/P2
```

Thêm section cuối:

```md
## Review log - 2026-05-20

- Code đã được sinh trên branch `feature/W1-ui-search-grid`.
- Verification:
  - `npm run lint`: pass
  - `npm run build`: pass sau khi chạy ngoài sandbox
  - `.venv\Scripts\python.exe scripts\smoke_api.py`: pass
- Findings còn mở:
  - P1 loading race
  - P1 thumbnail fallback/static demo
  - P2 query batch input sync
  - P2 competition/operator UI layout
  - P2 contract status/fix log sync
```

#### Acceptance Criteria

- Contract không còn ghi trạng thái gây hiểu nhầm.
- Review findings được link hoặc tóm tắt rõ.
- Không xóa history/version v2 hiện có.

---

### P2 - UI hiện còn thiên về demo page, chưa phù hợp đủ với thao tác thi đấu

**Severity:** P2
**Files:** `frontend/src/App.tsx`, `frontend/src/components/ResultGrid.tsx`, `frontend/src/components/FrameCard.tsx`, `frontend/src/components/QueryBatchPanel.tsx`

#### Evidence

`App.tsx` đang dùng layout kiểu demo/landing nhẹ:

```tsx
<header className="py-8 text-center">
  <h1 className="text-4xl font-bold bg-gradient-to-r ...">
    🔍 V-MARS Search
  </h1>
  <p className="text-slate-500 text-sm mt-2">
    Vietnamese Multimedia AI Retrieval System
  </p>
</header>
```

Query batch panel đang là sidebar mock và bị ẩn dưới breakpoint `lg`:

```tsx
<div className="w-72 shrink-0 hidden lg:block">
  <QueryBatchPanel onSelectQuery={handleQuerySelect} />
</div>
```

`FrameCard.tsx` hiện ưu tiên thumbnail + hover info, nhưng chưa có trạng thái chọn, quick action, scope warning, hoặc affordance rõ cho thao tác nhanh trong lúc thi.

#### Vì sao lỗi

TaskBrief W1 chỉ yêu cầu MVP grid, nhưng ngữ cảnh M12 và competition strategy xác định UI là công cụ vận hành khi thi live. UI thi đấu cần ưu tiên:

- tốc độ thao tác;
- mật độ thông tin cao nhưng không rối;
- trạng thái query/scope/result rõ;
- ít yếu tố trang trí chiếm chiều cao màn hình;
- operator nhìn được query batch, kết quả, preview/selection gần như cùng lúc;
- các hành động lặp lại phải dễ bấm và dễ kiểm soát bằng keyboard.

Layout hiện tại chạy được cho demo, nhưng chưa tạo cảm giác "competition console". Header lớn, text mô tả, gradient hero-style và sidebar ẩn trên màn hình nhỏ làm giảm diện tích cho kết quả và batch workflow. Điều này chưa phải blocker của W1 code skeleton, nhưng nên được ghi là gap sản phẩm trước khi UI phát triển sâu sang W2-W4.

#### Impact

- Operator mất nhiều không gian viewport cho header thay vì results/query batch.
- Query batch không phải vùng thao tác chính trên tablet/mobile.
- Khó mở rộng sang workflow thi đấu: selected result, evidence, scope, query status, submit/skip, search similar.
- UI có thể đẹp ở demo nhưng chậm khi dùng trong mock competition 5 phút/query.

#### Fix đề xuất

Chuyển layout từ "demo page" sang "competition operator console":

1. Header compact, sticky top bar:
   - logo/tên ngắn `V-MARS`;
   - input search chính;
   - scope hiện tại;
   - trạng thái API/search mode;
   - query time/result count.
2. Main layout 3 vùng:
   - left/side panel: query batch + status;
   - center: dense result grid;
   - right/bottom panel: selected frame preview + metadata/evidence.
3. Result cards:
   - selected state rõ;
   - rank/score/video/timestamp luôn thấy, không chỉ hover;
   - placeholder/fallback ảnh ổn định;
   - quick action slots chuẩn bị cho `Search similar`, `Select`, `Submit` ở W3-W4.
4. Query batch:
   - không chỉ mock sidebar ẩn;
   - có status/filter nhỏ: `todo/searching/selected/exported`;
   - click query vừa sync input vừa hiển thị query đang active.
5. Mobile/tablet:
   - dùng tabs hoặc collapsible panels thay vì ẩn hẳn query batch;
   - bảo toàn khả năng chọn query và xem results.

#### Acceptance Criteria

- First viewport ưu tiên search/results/query status, không bị header lớn chiếm nhiều không gian.
- Query batch vẫn truy cập được ở desktop và mobile/tablet.
- Selected result có trạng thái rõ trong grid.
- Operator nhìn được scope hiện tại và số kết quả/query time mà không cuộn.
- UI vẫn pass `npm run lint` và `npm run build`.

---

## 5. Notes Không Tính Là Lỗi W1

### 5.1. Chưa có grid virtualization

`M12_SearchUI.md` nói virtualized grid là yêu cầu performance cho 100+ items, nhưng TaskBrief W1 ghi rõ:

> Grid render chậm >100 items: Tạm OK cho W1, react-window sẽ thêm W3-W4.

Vì vậy W1 không chấm lỗi thiếu `react-window`.

### 5.2. Chưa có full keyboard navigation grid

M12 yêu cầu keyboard workflow đầy đủ cho thi live, nhưng TaskBrief W1 chỉ yêu cầu Esc đóng modal và search submit. Full keyboard navigation thuộc W3-W4, không tính lỗi W1.

### 5.3. Chưa có submit workflow

Submit workflow là M12/W4 scope. W1 chỉ cần MVP grid và preview. Không tính lỗi UI W1.

---

## 6. Verification Evidence

| Check | Command | Result |
|---|---|---|
| Branch status | `git status --short --branch` | `feature/W1-ui-search-grid...origin/feature/W1-ui-search-grid`, clean trước khi tạo file review |
| Pull branch | `git pull --ff-only` | Already up to date |
| Frontend dependencies | `npm install` | Pass sau khi chạy ngoài sandbox |
| Frontend lint | `npm run lint` | Pass |
| Frontend build | `npm run build` | Pass sau khi chạy ngoài sandbox; sandbox bị Windows `EPERM` khi load native Tailwind/Vite dependency |
| Backend smoke | `.venv\Scripts\python.exe scripts\smoke_api.py` | Pass |
| Static URL shape | `/api/search` mock result | `thumbnail_url = /thumbnails/video_001/thumb_0000.jpg` |
| Static file availability | `GET /thumbnails/video_001/thumb_0000.jpg` | 404 vì demo image file chưa tồn tại |

---

## 7. Fix Priority Đề Xuất

### Group UI-Fix-P1

1. Guard `setLoading(false)` theo active `AbortController`.
2. Thêm image fallback cho `FrameCard` và `FramePreview`.
3. Tạo hoặc dùng placeholder image asset ổn định trong `frontend/public`.

### Group UI-Fix-P2

1. Chuyển `SearchBox` thành controlled component.
2. Sync query batch text vào input khi click query.
3. Chuyển layout sang competition operator console: compact top bar, query batch luôn truy cập được, result grid dense hơn, selected result rõ hơn.
4. Cập nhật `ui_w1_search_grid_contract.md` bằng review/fix log additive.

---

## 8. Review Verdict

**Verdict:** PARTIAL PASS - cần fix P1 trước khi PR.

UI W1 đã đúng hướng và bám TaskBrief ở phần kiến trúc/component/API contract. Các lỗi còn lại không phá toàn bộ hướng triển khai, nhưng ảnh hưởng trực tiếp đến Definition of Done và hướng phát triển sản phẩm: loading state chính xác, thumbnail grid không vỡ, query batch placeholder thao tác đúng, UI phù hợp workflow thi đấu hơn, và contract artifact phản ánh đúng trạng thái thật.
