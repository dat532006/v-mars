# CODE REVIEW FINDINGS — UI W4: Shortcuts + Submit + Search-Similar + Grid

> **Nhánh:** `feature/W4-ui-shortcuts-submit` · **Base:** `origin/develop`
> **Reviewer:** Independent UI reviewer (READ-ONLY) · **Ngày:** 2026-06-13
> **Author branch:** Minh `<minhnghsr@gmail.com>` (commit `7bc0aab`)
> **Scope:** Task 4.5 (shortcuts) · 4.6 (submit/query-batch/export) · 4.7 (search-similar) · 4.R1/4.9 (grid perf) · carryover UI-P2-1/P2-2
> **VERDICT cuối:** ✅ **APPROVE FOR MERGE** — 3 mục điều kiện (P1-2, P2-1, P2-3) đã fix + verify; P2-mới (`onSubmitSearch` dead prop) đã dọn nốt.
>
> **Re-review round 2 (2026-06-14, fix commit `b2b698f` + dead-prop cleanup):** xem §7.

---

## 0. Gate evidence (chạy thật)

```
git diff --check origin/develop...HEAD   → EXIT 0
npm install                              → added 6 packages, 0 vulnerabilities
npm run lint (eslint .)                  → clean, 0 lỗi
npx tsc --noEmit                         → EXIT 0
npm run build                            → ✓ built in 613ms · BUILD EXIT 0
grep VITE_USE_MOCK frontend/src          → mock env-gated, default false
```

---

## 1. Findings (severity SAU khi làm rõ workflow)

> Ghi chú quy trình: trong V-MARS, **người (user) là người approve contract**; Leader-agent chỉ review trước PR; verify runtime thuộc khâu review PR. Vì vậy 2 finding ban đầu về chữ ký được **hạ cấp** — xem lý do bên dưới.

| ID | Sev | File:line | Mô tả | Cách fix |
|----|-----|-----------|-------|----------|
| ~~P0-1~~ → **P2** | cosmetic | `ui_w4_*_contract.md` (4 file), bảng Phê duyệt | Cột "Tên" Leader **trống**, evidence `User requested approval`. Ban đầu nghi self-sign, nhưng `(người)` = user đã approve → đúng luật. Contract-approve ≠ merge-approve. | Điền 1 định danh (tên/handle user) vào ô "Tên" cho audit-trail. Không bắt buộc. |
| ~~P1-1~~ → **P2** | process | `docs/Modules/TechStack.md:281-302` | UI ghi `mousetrap`/`react-window` "(approved — Leader)" trong nhánh UI. Không phải overclaim: deps **pre-specified** trong TaskBrief w4.md ("Install Mousetrap.js") + M12 §23/§24; có thật trong `package.json`; build pass. | Lý tưởng Leader commit cập nhật approved-list; không chặn. |
| **P1-2** → **P2** | minor | `TechStack.md:283` | `react-virtualized-auto-sizer@^1.0` liệt kê "approved" nhưng **không có trong package.json** và **không file nào import** (ResultGrid dùng `FixedSizeGrid` size tĩnh). Doc↔code lệch. | Xóa dòng `react-virtualized-auto-sizer` khỏi TechStack. |
| **P2-1** | minor | `hooks/useKeyboardShortcuts.ts:58-64` | Nhánh `submitContextual()` khi `activeElement.id==="search-input"` là **code chết**: `stopCallback` chặn `enter` trong INPUT (chỉ whitelist `ctrl+enter`/`esc`). Submit-search thực chạy qua `<form onSubmit>` của `SearchBox.tsx:29` → chức năng vẫn đúng. | Bỏ nhánh thừa cho rõ ý đồ. |
| **P2-2** | minor | `App.tsx` (300 dòng), `MainStatePanelContent.tsx` (216 dòng) | Vượt ngưỡng ~200 dòng/file (CLAUDE.md "≤200 dòng thay đổi/lần"). Là split-refactor hợp lý nhưng vẫn quá ngưỡng. | Tách tiếp ở W5. |
| **P2-3** | minor | `hooks/useSubmit.ts:88-94` (`undoLast`) | Undo chỉ **local** (notice "(local only)"), không gọi API rollback. Đúng mô tả contract 4.6b mức UI, nhưng cần đảm bảo không lệch `submission_log` backend khi mock thi. | Xác nhận hành vi với Leader; ghi rõ undo = client-side. |

**Không có P0 chặn cứng. Không có lỗi kỹ thuật chặn merge.**

---

## 2. Carryover closure (W3 §5)

| Finding | Trạng thái | Bằng chứng |
|---------|-----------|------------|
| **UI-P2-1** (toggle ASR/Object + useSearch gửi `use_asr`/`use_objects`) | ✅ **ĐÓNG** | `FilterPanel.tsx` bỏ `disabled`/nhãn `(W3)`, có `toggleAsr`/`toggleObjects`. `useSearch.ts:33-35` thêm `use_asr`/`use_objects` vào payload. Default `App.tsx:54-56` = `use_asr:true, use_objects:true` (defined) → guard `!== undefined` cho qua → payload **chắc chắn** mang đủ filter. *(Verify qua code-path + default; chưa bắt network thật vì không có backend trong môi trường review — đề nghị Leader confirm 1 lần bằng DevTools khi mock 16/6.)* |
| **UI-P2-2** (mock edge-of-video giữ `after`<5) | ✅ **ĐÓNG** | `w3MockData.ts:266-272`: `effectiveMaxFrame = scenario==="edge-of-video" ? frameNumber+2 : MAX` → `after` cap +2. |

---

## 3. DoD vs TaskBrief

| Task | DoD | Trạng thái |
|------|-----|-----------|
| 4.5 Shortcuts | Mousetrap, guard input | ✅ `isTypingTarget` chặn INPUT/TEXTAREA/SELECT/contenteditable; mapping `ctrl+enter//`=focus, `enter`=contextual, `s`=similar, `[`/`]`=temporal, `esc`=clear, `ctrl+z`=undo, `1-9`=quick-select — khớp bảng contract §97-106. |
| 4.6 Submit | đủ batch_id/query_id/dataset_scope/answer/adapter/config/index; scope check trước export; validate | ✅ `SubmitPanel.tsx:53-65` build đủ field; `config/index_version` từ `/api/health` (`useSubmit.ts:30-40`). `ExportPanel` đếm `missingScope`→disable Export khi `warnings>0`. `validate` POST `{adapter,file,batch_id}`. `generic_jsonl` disabled. xlsx không có trong import options (`csv/json/jsonl`). Confirm dialog toggleable qua localStorage. |
| 4.7 Search Similar | right-click / `S` → POST /api/search/similar | ✅ `FrameCard.tsx:31` `onContextMenu`→`onSearchSimilar`; `useSearchSimilar.ts` POST `/api/search/similar {frame_id,top_k,model:"openclip"}` — **API thật, không mock-first**. |
| 4.R1/4.9 Grid perf | virtualize >50 items | ✅ `ResultGrid.tsx` `FixedSizeGrid` (react-window), `VIRTUALIZE_THRESHOLD=50` — khớp CodingStandard.md:147. |

---

## 4. Type ↔ api_contract.md

| Type (`types/index.ts`) | api_contract | Khớp |
|---|---|---|
| `SimilarSearchResponse {anchor_frame_id, results}` | §4 | ✅ |
| `SubmitRequest` (14 field) | §7 request | ✅ |
| `SubmitResponse {submission_id, export_status, submitted_frame}` | §7 response | ✅ |
| `ExportRequest {batch_id, adapter, output_path, include_confidence}` | §13 | ✅ |
| validate body `{adapter, file, batch_id}` | §14 request | ✅ |
| `ValidateResponse {valid, errors[{row,field,message}], warnings[]}` | §14 response | ✅ |
| `QueryBatch/QueryItem/SelectedAnswer` | §11/§12 | ✅ |

→ Không type nào lệch contract; không tự định nghĩa field ngoài Leader.

---

## 5. Note tích hợp cho Leader

- `/api/search/similar` = "Implemented skeleton" (api_contract.md:15). UI gọi **API thật trực tiếp** → không claim sai.
- submit/similar/export/validate **không có mock fallback** → mock 16/6 **cần backend chạy thật**, nếu không các nút lỗi network. Xác nhận backend sẵn sàng trước 16/6.

---

## 6. Verdict

🟡 **CONDITIONAL** — không có blocker kỹ thuật (build/lint/tsc xanh; carryover UI-P2-1/P2-2 đóng; type khớp contract; mock env-gated; DoD 4.5/4.6/4.7/4.R1 đạt), nhưng **yêu cầu UI sửa 3 mục dưới TRƯỚC khi merge**:

1. **P1-2** — Xóa `react-virtualized-auto-sizer` khỏi `TechStack.md:283` (dep ghi "approved" nhưng không cài/không dùng).
2. **P2-1** — Bỏ nhánh code chết `submitContextual` (`useKeyboardShortcuts.ts:58-64`).
3. **P2-3** — `useSubmit.undoLast`: gọi API rollback hoặc ghi rõ trong UI/contract rằng undo = client-side only (không lệch `submission_log`).

Các P2 còn lại (điền ô "Tên" approve, tách `App.tsx` ở W5) — tùy chọn, không chặn.

> Reviewer-agent chỉ khuyến nghị; chữ ký merge cuối thuộc người (user) theo workflow dự án.

---

## 7. Re-review round 2 — đóng điều kiện (2026-06-14)

UI báo đã fix (commit `b2b698f`). Reviewer verify lại bằng code thật + gate (KHÔNG tin commit message):

| Mục | Trạng thái | Bằng chứng verify |
|-----|-----------|-------------------|
| **P1-2** auto-sizer | ✅ FIXED | `TechStack.md` xóa cả 2 dòng dep + bỏ khỏi note (chỉ còn `react-window`). `grep -rn "auto-sizer" frontend/src docs` → 0 leftover. `package.json` nhất quán. |
| **P2-1** dead `submitContextual` | ✅ FIXED | Xóa hàm chết; `enter → onSubmitAnswer()`. Guard verify: `useAppKeyboard.ts` `onSubmitAnswer` có `if (selected)` → bấm enter khi chưa chọn frame = no-op an toàn. |
| **P2-3** undo local | ✅ ADDRESSED | `useSubmit.ts:77-78` thêm comment ghi rõ undo = client-side only + cảnh báo lệch `submission_log`; UI notice "(local only)" vẫn giữ. Chọn nhánh "ghi rõ" của điều kiện OR → hợp lệ. |

### P2-mới phát sinh từ fix P2-1 → đã dọn

Khi xóa `submitContextual`, prop `onSubmitSearch` thành **dead** (khai báo + wire nhưng không còn caller); kéo theo `handleSearch` unused trong `useAppKeyboard`. Đã dọn sạch qua `fix-implementer` (đúng policy: reviewer read-only, không tự sửa source):

- `useKeyboardShortcuts.ts`: gỡ `onSubmitSearch` khỏi interface `KeyboardActions`.
- `useAppKeyboard.ts`: gỡ wiring `onSubmitSearch` + prop `handleSearch` (interface/destructure/dep-array). `searchQuery` giữ nguyên (còn dùng ở `query_text`).
- `App.tsx`: gỡ property `handleSearch` khỏi call `useAppKeyboard(...)`. `handleSearch` vẫn định nghĩa (App.tsx:69) + truyền cho `SearchBox` (App.tsx:210) → submit-search qua `<form>` không đổi.

**Verify độc lập:** `grep -rn "onSubmitSearch" frontend/src` → rỗng; `grep "handleSearch\b" useAppKeyboard.ts` → rỗng.

### Gate round 2 (reviewer tự chạy)

```
npm run lint      → EXIT 0
npx tsc --noEmit  → EXIT 0
npm run build     → ✓ built in 590ms
git diff --check origin/develop...HEAD → EXIT 0
```

### Verdict round 2: ✅ APPROVE FOR MERGE

3 điều kiện đóng đủ + P2-mới đã dọn + gate xanh. P2 còn lại (điền ô "Tên" approve, tách `App.tsx` ở W5) = tùy chọn, không chặn. Chữ ký merge cuối thuộc người (user).
