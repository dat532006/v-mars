# CODE REVIEW FINDINGS — UI W2 OCR Filter Panel + OCR Display

> **Reviewer role:** Cross-role reviewer (Leader buddy theo TaskBrief)
> **Branch:** `feature/W2-ui-ocr-filter-panel`
> **Commit:** `56e5d9b feat(ui): Thêm bộ lọc OCR Filter Panel và hiển thị bằng chứng OCR W2`
> **Base:** `develop`
> **Ngày review:** 2026-05-29
> **Nguồn đối chiếu:**
> - `docs/TaskBrief/UIEngineer/phase1/w2.md`
> - `docs/ContractForAI/UIEngineer/phase1/W2/ui_w2_ocr_filter_panel_contract.md` (v8)
> - `docs/Architecture/api_contract.md` (§2 OcrMatch, §3 /api/search)
> - `docs/Modules/3.InterfaceLayer/M12_SearchUI.md`
> - `docs/Modules/1.OfflineLayer/M03_OCR.md`
> - `docs/Data/query_batch_workflow.md`
> - `docs/Reports/Round1/phase1/W1_to_W2_handoff_report.md`

---

## 0. Verdict

**🛑 BLOCKED — Có 1 P0 + 2 P1 + 2 P2 phải fix trước re-review.**

> **Revision 2026-05-29:** Sau khi cross-check với một bản review độc lập khác và verify lại bằng `git diff --check`, đọc lại header contract, và đọc lại `api_contract.md §3/§5` warning catalog, tôi đã miss 3 finding cứng. Verdict ban đầu (APPROVE) là sai — chuyển sang BLOCKED. Các phần UI technical chính đa số pass (FilterPanel/Snippet/Layout/Build/Lint), nhưng các gate P0/P1 bên dưới (Contract approve, modal viewport, OCR warning mapping) override verdict.

### Tóm tắt findings

| Cấp | Mã | Tiêu đề |
|-----|------|---------|
| 🔴 P0 | [P0-1](#p0-1--contract-w2-vẫn-chờ-approve-vi-phạm-vibecode-bước-2--taskbrief-dod-1) | Contract W2 vẫn ⏳ CHỜ APPROVE nhưng code đã ship — vi phạm VibeCode Bước 2 + TaskBrief DoD #1 |
| 🟠 P1 | [P1-1](#p1-1--frame-preview-modal-tràn-viewport-mất-header--nút-đóng) | Frame Preview modal tràn viewport (1280×720), mất header + nút đóng |
| 🟠 P1 | [P1-2](#p1-2--ocr-warning-mapping-chỉ-bắt-1-trong-4-warning-từ-api-contract) | OCR warning mapping chỉ bắt 1/4 warning từ API contract → operator nhận info sai |
| 🟡 P2 | [P2-1](#p2-1--git-diff---check-fail--trailing-whitespace) | `git diff --check` fail — trailing whitespace trong contract W1 |
| 🟡 P2 | [P2-2](#p2-2--200-line-gate-strict-reading-fail-trên-34-file-docs) | 200-line gate strict reading fail trên 3/4 file docs (540/405/643 dòng; 185 dưới ngưỡng) |
| 🔵 Minor | [MIN-1..5](#-minor) | 5 minor follow-up (giữ nguyên từ bản v1, không chặn) |

---

## 1. Bảng đối chiếu Definition of Done (TaskBrief §DoD)

| # | DoD item | Trạng thái | Bằng chứng |
|---|----------|------------|-----------|
| 1 | W2 contract được approve trước khi sửa code | 🛑 **FAIL (gate)** | Contract file tồn tại NHƯNG header [line 8](docs/ContractForAI/UIEngineer/phase1/W2/ui_w2_ocr_filter_panel_contract.md) literal `⏳ CHỜ APPROVE (v8 — 2026-05-28)`. Xem chi tiết [P0-1](#p0-1--contract-w2-vẫn-chờ-approve-vi-phạm-vibecode-bước-2--taskbrief-dod-1). |
| 2 | Mock-first OCR UI scaffold render được `evidence.ocr_matches` và `ocr: []` trước khi API thật sẵn | ✅ PASS | [ocrMockData.ts:92-114](frontend/src/mocks/ocrMockData.ts) cung cấp `MOCK_OCR_RESPONSE` + `MOCK_VECTOR_RESPONSE`; [useSearch.ts:61-71](frontend/src/hooks/useSearch.ts) dispatch theo `filters.use_ocr` |
| 3 | FilterPanel có toggle OCR và gửi `filters.use_ocr` | ✅ PASS | [FilterPanel.tsx:33-46](frontend/src/components/FilterPanel.tsx) (`type="button"`, `aria-pressed`) + [useSearch.ts:80](frontend/src/hooks/useSearch.ts) (`filters: cleanFilters`) |
| 4 | Search vẫn gửi `scope_id='all'` nếu chưa chọn scope khác | ✅ PASS | [App.tsx:307-312](frontend/src/App.tsx) init `scope_id: 'all'`; [useSearch.ts:33](frontend/src/hooks/useSearch.ts) bảo toàn trong `normalizeSearchFilters` |
| 5 | FrameCard hiển thị OCR snippet khi data có OCR | ✅ PASS | [FrameCard.tsx:102-105](frontend/src/components/FrameCard.tsx) + [OcrSnippet.tsx](frontend/src/components/OcrSnippet.tsx) |
| 6 | Frame detail hiển thị OCR text/bbox/confidence; `ocr: []` → empty state | ⚠️ **PARTIAL** | OCR text/bbox/confidence + branch empty render OK ([OcrEvidencePanel.tsx:48-121](frontend/src/components/OcrEvidencePanel.tsx)). **NHƯNG warning branch fail** — code chỉ match substring `ocr_not_available` (không tồn tại trong API contract), miss cả 4 warning thật `ocr_engine_not_available`/`ocr_engine_failed`/`ocr_data_not_available`/`ocr_table_query_failed`. Xem [P1-2](#p1-2--ocr-warning-mapping-chỉ-bắt-1-trong-4-warning-từ-api-contract). |
| 7 | Layout bám competition console wireframe; search/filter compact, result grid là vùng chính, query batch không mất workflow | ✅ PASS | [App.tsx:363-395](frontend/src/App.tsx) header 2 hàng, không `height: 72px` cứng; [App.tsx:406-441](frontend/src/App.tsx) grid `minmax(240px, 3fr) minmax(0, 7fr)` (QueryBatch trái, Result phải); mobile CSS `order` ở [App.tsx:454-470](frontend/src/App.tsx) |
| 8 | Loading skeleton và error/warning state ổn định | ✅ PASS | [App.tsx:191-232](frontend/src/App.tsx) skeleton grid 12 cell; [App.tsx:103-117](frontend/src/App.tsx) warning bar `role="status"` không phá grid; [App.tsx:152-188](frontend/src/App.tsx) error state có retry |
| 9 | `npm run lint` pass | ✅ PASS | Đã chạy `cd frontend && npm run lint` — 0 warning, 0 error |
| 10 | `npm run build` pass | ✅ PASS | Đã chạy `cd frontend && npm run build` — `✓ built in 423ms`, bundle 267KB |
| 11 | Code trên nhánh `feature/W2-ui-ocr-filter-panel` | ✅ PASS | `git branch --show-current` đúng |

---

## 2. Bảng đối chiếu Contract v8 Acceptance Criteria

### M1 — Mock

| # | Yêu cầu | Trạng thái | Ghi chú |
|---|---------|------------|---------|
| M1.1 | `MOCK_VECTOR_RESPONSE` và `MOCK_OCR_RESPONSE` khớp `SearchResponse` | ✅ PASS | [ocrMockData.ts:92-114](frontend/src/mocks/ocrMockData.ts) — wrapper đủ `success/data/message/meta` |
| M1.2 | `MOCK_VECTOR_RESPONSE` không có OCR evidence | ✅ PASS | [ocrMockData.ts:99-104](frontend/src/mocks/ocrMockData.ts) map `evidence: undefined` |
| M1.3 | OCR OFF mock mode không render OCR chip/snippet/detail | ✅ PASS | `OcrSnippet` return `null` khi `ocrMatches` undefined (snippet:5); `OcrEvidencePanel` hiển thị empty state (panel:117-121) |
| M1.4 | OCR ON mock mode render OCR chip/snippet/detail | ✅ PASS | `MOCK_OCR_RESULTS[0]` có `matched_terms: ['UBND']` để test highlight |
| M1.5 | Mock import & dùng qua env flag với `=== 'true'` | ✅ PASS | [useSearch.ts:7](frontend/src/hooks/useSearch.ts) `import.meta.env.VITE_USE_MOCK === 'true'` |
| M1.6 | `npm run build` pass | ✅ PASS | Đã verify |

### M2 — FilterPanel + Layout

| # | Yêu cầu | Trạng thái | Ghi chú |
|---|---------|------------|---------|
| M2.1 | OCR toggle `aria-pressed`, `type="button"` | ✅ PASS | [FilterPanel.tsx:34-36](frontend/src/components/FilterPanel.tsx) |
| M2.2 | ASR/Object disabled, `type="button"`, label "W3" | ✅ PASS | [FilterPanel.tsx:60-86](frontend/src/components/FilterPanel.tsx) |
| M2.3 | Desktop inline ≤48px, mobile không overflow | ✅ PASS | [FilterPanel.tsx:18-22](frontend/src/components/FilterPanel.tsx) `height: 40px` + `overflow-x-auto` |
| M2.4 | FilterPanel ngoài `<form>` SearchBox, ở header hàng 2 | ✅ PASS | [App.tsx:390-393](frontend/src/App.tsx) render ngoài `<SearchBox>` |
| M2.5 | Auto re-search khi đổi filter + có searchQuery; toggle nhanh không stale (AbortController) | ✅ PASS | [App.tsx:327-334](frontend/src/App.tsx) `handleFilterChange` + [useSearch.ts:53-55, 64](frontend/src/hooks/useSearch.ts) abort guard cả mock & API |
| M2.6 | Auto re-search reset FramePreview | ✅ PASS | [App.tsx:330](frontend/src/App.tsx) `setSelected(null)` |
| M2.7 | `appliedFilters` pattern (stats không misleading) | ✅ PASS | [App.tsx:94](frontend/src/App.tsx) stats dùng `appliedFilters.use_ocr` |
| M2.8 | Query batch select giữ filter hiện tại, không đổi scope | ✅ PASS | [App.tsx:336-346](frontend/src/App.tsx) `handleQuerySelect` snapshot `searchFilters` |

### Layout — Header + Workbench (§2.5)

| # | Yêu cầu | Trạng thái | Ghi chú |
|---|---------|------------|---------|
| L1 | Header `height: auto` (không 72px cứng), 2 hàng compact, 1 `border-bottom` | ✅ PASS | [App.tsx:364-394](frontend/src/App.tsx) không có style `height`, dùng padding 12/8 + 1 `border-bottom` ở `<header>` |
| L2 | Workbench desktop `minmax(240px, 3fr) minmax(0, 7fr)` — QueryBatch trái, Result phải | ✅ PASS | [App.tsx:410](frontend/src/App.tsx) |
| L3 | ResultGrid là vùng chính, không bị bóp | ✅ PASS | Cột phải 7fr, cột trái 3fr |
| L4 | Card/thumbnail/skeleton không bị phá layout | ✅ PASS | Thumbnail vẫn `aspectRatio: 1` + height 150px (FrameCard:44); skeleton min 180px |
| L5 | Mobile ≤1023px: 1 cột, QueryBatch dưới có label rõ, không mất | ✅ PASS | [App.tsx:419-421](frontend/src/App.tsx) `lg:hidden` heading "Danh sách truy vấn (Query Batch)" + [App.tsx:454-470](frontend/src/App.tsx) CSS `order` đảo cột |
| L6 | Modal/Esc/OCR Evidence vẫn ổn | ⚠️ **PARTIAL** | Esc/autofocus OK ([FramePreview.tsx:18-30](frontend/src/components/FramePreview.tsx)); OCR Evidence render OK ([FramePreview.tsx:147](frontend/src/components/FramePreview.tsx)). **NHƯNG dialog viewport FAIL** — không có `max-height`/`overflow-y`, tổng ~830px tràn 720px viewport, mất header + close button. Xem chi tiết [P1-1](#p1-1--frame-preview-modal-tràn-viewport-mất-header--nút-đóng). |
| L7 | Query batch click không reset OCR toggle, không đổi scope | ✅ PASS | `handleQuerySelect` không đụng `searchFilters` |

### M3 — OCR snippet

| # | Yêu cầu | Trạng thái | Ghi chú |
|---|---------|------------|---------|
| M3.1 | Card có OCR hiển thị snippet 1 dòng + chip "OCR" | ✅ PASS | [OcrSnippet.tsx:14-31](frontend/src/components/OcrSnippet.tsx) `truncate` + chip span |
| M3.2 | `matched_terms` highlight bold (case-insensitive, không regex phức tạp) | ✅ PASS | [OcrSnippet.tsx:35-55](frontend/src/components/OcrSnippet.tsx) dùng `toLowerCase().indexOf()` đơn giản |
| M3.3 | FrameCard reserve slot `min-h-[16px]`, card có/không OCR không lệch height | ✅ PASS | [FrameCard.tsx:103](frontend/src/components/FrameCard.tsx) |
| M3.4 | `OcrSnippet` tách thành component riêng | ✅ PASS | File mới [OcrSnippet.tsx](frontend/src/components/OcrSnippet.tsx) |

### M4 — OCR detail

| # | Yêu cầu | Trạng thái | Ghi chú |
|---|---------|------------|---------|
| M4.1 | `OcrEvidencePanel` tách riêng | ✅ PASS | File mới [OcrEvidencePanel.tsx](frontend/src/components/OcrEvidencePanel.tsx) |
| M4.2 | Hiển thị text, confidence (≥0.8 xanh, <0.8 vàng), bbox | ✅ PASS | [OcrEvidencePanel.tsx:20-29, 75-93](frontend/src/components/OcrEvidencePanel.tsx); boundary `val >= 80` → 0.8 vẫn xanh đúng spec S8 |
| M4.3 | Toàn bộ entries OCR xem được (`<details>` hoặc scroll), không giới hạn 5 cứng | ✅ PASS | [OcrEvidencePanel.tsx:49-98](frontend/src/components/OcrEvidencePanel.tsx) `<details>` + scroll `max-h-[180px]` cho danh sách dài |
| M4.4 | Warning `ocr_not_available` hiển thị rõ từ App qua props | ⚠️ **PARTIAL/FAIL** | Cơ chế truyền `warnings` từ App đúng ([App.tsx:447-450](frontend/src/App.tsx)), branch render UI đúng ([OcrEvidencePanel.tsx:102-114](frontend/src/components/OcrEvidencePanel.tsx)). **NHƯNG tên warning sai** — code match substring `ocr_not_available`, trong khi `api_contract.md §3, §5` chỉ định 4 warning thật là `ocr_engine_not_available`, `ocr_engine_failed`, `ocr_data_not_available`, `ocr_table_query_failed`. Khi backend trả 1 trong 4 warning đó, branch không trigger → operator nhận info sai. Xem chi tiết [P1-2](#p1-2--ocr-warning-mapping-chỉ-bắt-1-trong-4-warning-từ-api-contract). |
| M4.5 | Empty state khi không có OCR | ✅ PASS | [OcrEvidencePanel.tsx:117-121](frontend/src/components/OcrEvidencePanel.tsx) |
| M4.6 | FramePreview KHÔNG fetch `/api/frame/{frame_id}` trong W2 | ✅ PASS | [FramePreview.tsx](frontend/src/components/FramePreview.tsx) không có axios/fetch call |

### M5 — Stats bar polish & Loading

| # | Yêu cầu | Trạng thái | Ghi chú |
|---|---------|------------|---------|
| M5.1 | Stats bar hiển thị `appliedFilters.use_ocr`, không `searchFilters` | ✅ PASS | [App.tsx:94-96](frontend/src/App.tsx) |
| M5.2 | Loading skeleton xuất hiện cả Search thường và Auto re-search | ✅ PASS | `useSearch.search()` set `loading=true` ngay đầu (useSearch:57), App render skeleton ở priority 2 |

### 200-line rule

| File | +Added | -Removed | Vượt 200? |
|------|--------|----------|-----------|
| `frontend/src/App.tsx` | 97 | 44 | ❌ Không |
| `frontend/src/components/FilterPanel.tsx` | 90 | 0 | ❌ Không |
| `frontend/src/components/FrameCard.tsx` | 13 | 6 | ❌ Không |
| `frontend/src/components/FramePreview.tsx` | 10 | 5 | ❌ Không |
| `frontend/src/components/OcrEvidencePanel.tsx` | 124 | 0 | ❌ Không |
| `frontend/src/components/OcrSnippet.tsx` | 55 | 0 | ❌ Không |
| `frontend/src/hooks/useSearch.ts` | 43 | 12 | ❌ Không |
| `frontend/src/mocks/ocrMockData.ts` | 114 | 0 | ❌ Không |
| `frontend/src/types/index.ts` | 56 | 7 | ❌ Không |

Tất cả file đều dưới 200 dòng thay đổi/lần.

---

## 3. Findings

### 🔴 P0 (Blocker)

#### P0-1 — Contract W2 vẫn ⏳ CHỜ APPROVE; vi phạm VibeCode Bước 2 + TaskBrief DoD #1

- **Bằng chứng:** [`ui_w2_ocr_filter_panel_contract.md:8`](docs/ContractForAI/UIEngineer/phase1/W2/ui_w2_ocr_filter_panel_contract.md) literal: `**Trạng thái:** ⏳ CHỜ APPROVE (v8 — 2026-05-28)`. Nhưng commit `56e5d9b` đã sinh frontend code.
- **Đối chiếu:**
  - `docs/VibeCode.md:90` — *"Sau khi tạo Contract, AI BUỘC PHẢI NGỪNG SINH CODE VÀ IM LẶNG. Chỉ khi User phản hồi 'Approve'… AI mới được đụng vào Source Code."*
  - `docs/TaskBrief/UIEngineer/phase1/w2.md:164` — DoD #1: *"W2 contract được approve trước khi sửa code"*.
- **Hậu quả:** Gate Contract-first bị bypass. Đây là quality gate cứng của dự án, không thể bù bằng kết quả lint/build pass.
- **Fix yêu cầu:** User ký Approve v8 + cập nhật `Trạng thái: ✅ APPROVED (v8 — <ngày>)` rồi commit cập nhật header contract trước khi merge. Không cần rollback code nếu user accept post-hoc approval.

### 🟠 P1 (Major)

#### P1-1 — Frame Preview modal tràn viewport, mất header + nút đóng

- **File:** [frontend/src/components/FramePreview.tsx:34](frontend/src/components/FramePreview.tsx) (overlay center) + [FramePreview.tsx:45](frontend/src/components/FramePreview.tsx) (dialog div).
- **Vấn đề:** Overlay dùng `fixed inset-0 z-50 flex items-center justify-center p-4`. Dialog dùng `p-6 max-w-xl w-full` nhưng KHÔNG có `max-height` hoặc `overflow-y-auto`. Tổng chiều cao dialog ước tính ~830-900px:
  - Header ~50px
  - Image `max-h-[380px]` 380px
  - Metadata grid 2x2 ~140px
  - OcrEvidencePanel mt-4 + padding + `<details>` mở mặc định + scroll inner 180px ≈ 250px
  - Keyboard hint ~30px
  - `p-6` × 2 + margin ≈ 80px
- **Hậu quả:** Tại viewport 1280×720 (browser QA xác nhận `dialog.top=-59`, `close button top=-34`), operator KHÔNG thấy header + nút X. Click ngoài còn dùng được, nhưng UX hư.
- **Đối chiếu:** TaskBrief W2 DoD #6: *"Frame detail hiển thị OCR text/bbox/confidence; nếu API trả `ocr: []` thì hiện empty state/warning rõ"* — empty state hiển thị được, nhưng case có OCR đầy đủ thì modal vỡ.
- **Fix yêu cầu:** Thêm `max-h-[90vh] overflow-y-auto` (hoặc tương đương) cho dialog div ở [FramePreview.tsx:45-52](frontend/src/components/FramePreview.tsx). Giữ header/close button nằm trong vùng visible bằng cách tách header thành sticky nếu cần.

#### P1-2 — OCR warning mapping chỉ bắt 1/4 warning từ API contract → operator nhận info sai

- **File:** [frontend/src/components/OcrEvidencePanel.tsx:10](frontend/src/components/OcrEvidencePanel.tsx) — chỉ match substring `ocr_not_available`.
- **Đối chiếu `api_contract.md`:**
  - §3 `POST /api/search` line 206-208: backend trả `translation_not_available`, `ocr_engine_not_available`, `ocr_engine_failed`.
  - §5 `GET /api/frame/{frame_id}` line 279-280: backend trả `ocr_data_not_available`, `ocr_table_query_failed`.
  - **Không có warning nào tên `ocr_not_available` trong contract** — tên này là UI tự đặt, không match bất kỳ warning thật nào của backend.
- **Hậu quả:** Khi backend trả `ocr_engine_failed` hoặc `ocr_data_not_available` và `ocr_matches=[]`, modal rơi xuống case "Không phát hiện văn bản (OCR)" thay vì hiện cảnh báo "OCR không sẵn sàng/lỗi". Operator nhận thông tin sai — kết luận frame không có chữ trong khi thực tế OCR engine fail.
- **Fix yêu cầu:** Mở rộng `hasOcrNotAvailable` để match cả 4 warning thật từ contract:
  ```ts
  const OCR_UNAVAILABLE_WARNINGS = [
    'ocr_engine_not_available',
    'ocr_engine_failed',
    'ocr_data_not_available',
    'ocr_table_query_failed',
  ];
  const hasOcrNotAvailable = warnings?.some(w =>
    OCR_UNAVAILABLE_WARNINGS.some(target => w.toLowerCase().includes(target))
  );
  ```
  Đồng thời cập nhật mock `ocrMockData.ts` thêm ít nhất 1 fixture để test branch warning.

### 🟡 P2

#### P2-1 — `git diff --check` fail — trailing whitespace

- **File:** `docs/ContractForAI/UIEngineer/break_task/w1_add_official_vmars_logo_contract.md` lines 3-9 (verified bằng `git diff --check HEAD~1..HEAD`).
- **Vấn đề:** 7 dòng frontmatter có trailing whitespace (markdown line break `  ` hai space cuối dòng — có vẻ cố ý cho line break trong blockquote, nhưng vẫn fail standard PR gate).
- **Fix yêu cầu:** Hoặc strip whitespace, hoặc dùng `\` line break thay 2-space. Chạy `git diff --check` PASS trước khi push.

#### P2-2 — 200-line gate strict reading fail trên 3/4 file docs

- **Bằng chứng:** 4 doc mới trong commit `56e5d9b`, trong đó 3 vượt ngưỡng 200:
  - `fix_w1_p1p2_review_findings_contract.md` — 540 dòng (**vượt**)
  - `ui_light_operator_layout_contract.md` — 405 dòng (**vượt**)
  - `w1_add_official_vmars_logo_contract.md` — 185 dòng (dưới ngưỡng, không vi phạm)
  - `ui_w2_ocr_filter_panel_contract.md` — 643 dòng (**vượt**)
- **Đối chiếu:**
  - **Strict reading:** Contract §10 chính (Push Protocol) literal viết *"Không file nào vượt 200 dòng thay đổi/lần"* — không qualify code-only → FAIL trên 3/4 file.
  - **Spirit reading:** VibeCode §3 nguyên văn nói *"200 dòng **code**/lần"* — rule chống AI hallucinate trong code, docs không bound → PASS.
- **Đánh giá:** Đây là gap giữa contract và VibeCode source-of-truth. Reviewer/Leader cần quyết định:
  - Option A: Approve override cho doc files, log gap vào contract template.
  - Option B: Yêu cầu split doc files (impractical vì là contract artifact một-mảnh).
- **Fix đề xuất:** Update contract §10 W3 trở đi rõ ràng "200-line rule áp dụng code, không áp docs/contracts" để tránh ambiguity.

### 🟡 Minor

#### MIN-1 — `minHeight` còn hardcode header height cũ 72px

- **File:** [frontend/src/App.tsx:413](frontend/src/App.tsx)
- **Vấn đề:** Sau khi đổi header sang 2 hàng compact và bỏ `height: 72px` (per Contract §2.5.1), workbench grid vẫn dùng `minHeight: 'calc(100vh - 72px - 64px)'` — 72px tham chiếu chiều cao header cũ. Bây giờ header thật cao ~100px (12+SearchBox ~40 + padding-top mt-2 + FilterPanel 40 + pt-1 + 8) nên calc sai. Không phá layout vì chỉ là `minHeight`, nhưng là legacy leak.
- **Đối chiếu:** Contract §2.5.1 yêu cầu bỏ tham chiếu 72px cứng. Tinh thần đã thực hiện ở `<header>`, nhưng còn sót ở grid.
- **Đề xuất:** Thay bằng giá trị trung tính (vd: `minHeight: '60vh'`) hoặc đo lại header thật bằng CSS var.

#### MIN-2 — Push protocol không split commit như Contract §10

- **Bằng chứng:** `git log` cho thấy 1 commit duy nhất `56e5d9b feat(ui): Thêm bộ lọc OCR Filter Panel và hiển thị bằng chứng OCR W2`. Contract §10 yêu cầu 6 commit tách theo M1→M5.
- **Vấn đề:** Vi phạm Push Protocol contract, làm khó cherry-pick/revert lại từng micro-task khi có regression.
- **Đề xuất:** Lần W3 trở đi tách commit theo micro-task để bám VibeCode Bước 5. Không cần rewrite history W2 (không destructive).

#### MIN-3 — Commit W2 gom luôn 3 contract W1

- **File:** `docs/ContractForAI/UIEngineer/phase1/W1/fix_w1_p1p2_review_findings_contract.md`, `ui_light_operator_layout_contract.md`, `w1_add_official_vmars_logo_contract.md` được commit cùng `56e5d9b` (W2 commit).
- **Đối chiếu:** Phù hợp với báo cáo handoff W1 (W1 Handoff §1 ghi `.gitignore` đã bỏ rule W1, contract giờ là artifact push bình thường), nhưng nên đi 1 commit `docs(contract)` riêng cho W1 để không lẫn vào diff W2.
- **Đề xuất:** Lần sau tách `docs(contract): track W1 UI contracts` riêng khỏi `feat(ui): W2 OCR …`.

#### MIN-4 — `normalizeSearchFilters` strip `video_ids: []`

- **File:** [frontend/src/hooks/useSearch.ts:34](frontend/src/hooks/useSearch.ts)
- **Vấn đề:** Khi `video_ids.length === 0`, key `video_ids` không có trong request body. Per `api_contract.md §3` ví dụ request luôn gửi `"video_ids": []`. Backend hiện tại (mock + real) đều coi missing như empty nên không vỡ, nhưng UI đang lệch nhẹ so với ví dụ literal trong contract — khi BE log payload thi đấu sẽ thấy mismatch nhỏ.
- **Đề xuất:** Để mặc định gửi `video_ids: []` luôn (đổi điều kiện `if (filters.video_ids !== undefined)`), giữ shape đồng nhất với contract ví dụ.

#### MIN-5 — `OcrSnippet` chỉ check `text` của entry đầu tiên

- **File:** [frontend/src/components/OcrSnippet.tsx:6-7](frontend/src/components/OcrSnippet.tsx)
- **Vấn đề:** Nếu `ocrMatches[0].text === null` (type cho phép `text: string | null`) thì component return `null`, dù `ocrMatches[1..n].text` có thể vẫn có giá trị. Hiện mock không có case này, nhưng API thật có thể trả về OCR engine không recognize bbox đầu nhưng nhận diện bbox sau.
- **Đề xuất:** Tìm entry đầu tiên có `text` truthy (`const first = ocrMatches.find(m => m?.text)`) thay vì luôn `[0]`. Sửa 1-2 dòng, không phá test cases hiện có.

### 🔵 Nice-to-have (không nằm trong DoD)

- **N1:** Mock `MOCK_OCR_RESULTS` chỉ có nhiều nhất 1 entry trong mỗi `ocr_matches` — `<details>` mode + scroll `max-h-[180px]` không được mock dữ liệu kiểm chứng. Đề xuất thêm 1 mock có 4-6 entries để Manual QA M4 đầy đủ.
- **N2:** Class `scrollbar-none` ở [FilterPanel.tsx:18](frontend/src/components/FilterPanel.tsx) không phải utility chuẩn của Tailwind v4; nếu chưa cấu hình plugin thì sẽ bị bỏ qua silent. Không lỗi build, nhưng nên xác nhận có plugin hoặc thay bằng inline style.
- **N3:** Sample queries idle screen ([App.tsx:277](frontend/src/App.tsx)) hardcode 4 từ khoá tiếng Việt; có thể move thành const ngoài render hoặc lấy từ `queries.jsonl` sample sau W2 verify.

---

## 4. Cross-check với dependency map W2 (`phase1_w2_dependency_map.md`)

| Hand-off UI cần | Trạng thái | Ghi chú |
|-----------------|------------|---------|
| Mock-first OCR scaffold không chờ Multimedia/Retrieval | ✅ Đúng quy ước W2 | `VITE_USE_MOCK=true` flow hoạt động độc lập backend |
| Field name `OcrMatch` (`text`, `normalized`, `bbox=[x,y,w,h]`, `confidence`, `matched_terms`) | ✅ Đồng nhất với `api_contract.md §2.OcrMatch` | `BBoxXYWH = [number|null × 4]` đúng spec "tuple, không object" |
| `evidence.ocr_matches?: OcrMatch[]` optional, fallback empty | ✅ Đúng `api_contract.md §2.SearchResult` | Card layout ổn định nhờ `min-h-[16px]` reserve slot |
| Warning routing OCR (`ocr_engine_not_available` / `ocr_engine_failed` / `ocr_data_not_available` / `ocr_table_query_failed`) | 🛑 **FAIL → P1-2** | UI chỉ match substring `ocr_not_available` — tên này không tồn tại trong `api_contract.md`. Backend thật trả 4 warning trên (per §3 line 206-208 và §5 line 279-280); UI miss cả 4. Hậu quả: khi OCR engine fail/data missing, modal rơi xuống case "Không phát hiện văn bản" → operator nhận info sai. Đây là Major (P1), không phải minor follow-up. Xem chi tiết [P1-2](#p1-2--ocr-warning-mapping-chỉ-bắt-1-trong-4-warning-từ-api-contract). |
| Query batch click → giữ filter, không tự gán scope | ✅ Đúng | `handleQuerySelect` snapshot `searchFilters` |

---

## 5. Danh sách "phải sửa trước re-review"

1. **P0-1** — User Approve contract v8, cập nhật header `Trạng thái: ✅ APPROVED` rồi commit.
2. **P1-1** — Thêm `max-h-[90vh] overflow-y-auto` cho dialog ở [FramePreview.tsx:45-52](frontend/src/components/FramePreview.tsx). QA lại tại 1280×720 và 1024×600.
3. **P1-2** — Mở rộng `OCR_UNAVAILABLE_WARNINGS` ở [OcrEvidencePanel.tsx:10](frontend/src/components/OcrEvidencePanel.tsx) match 4 warning thật của contract; thêm mock fixture để test branch.
4. **P2-1** — Strip trailing whitespace `w1_add_official_vmars_logo_contract.md` lines 3-9. Verify `git diff --check` PASS.
5. **P2-2** — Quyết định Option A/B; nếu Option A thì update contract §10 W3+ làm rõ "200-line áp code, không áp docs".
6. **MIN-1..MIN-5** — batch fix chung pass với P0/P1.

---

## 6. Cross-role risk notes

- **W1 handoff §3.6 G1-G3** xác nhận `data/ocr/*.json`, OCR FTS, hybrid search chưa tồn tại khi UI W2 code. UI đã đi mock-first đúng dependency map, nên không claim hybrid/OCR real ở phía UI.
- **API contract §3 + §5 Warning semantics** liệt kê 4 warning OCR thật: `ocr_engine_not_available`, `ocr_engine_failed`, `ocr_data_not_available`, `ocr_table_query_failed` (cộng `translation_not_available` cho translate). UI chỉ match substring `ocr_not_available` (tên không tồn tại trong contract). Warnings vẫn hiện ở stats area ([App.tsx:103-117](frontend/src/App.tsx)), nhưng detail panel message sai (rơi xuống "Không phát hiện văn bản") → operator nhận info sai. Phải fix trước merge theo [P1-2](#p1-2--ocr-warning-mapping-chỉ-bắt-1-trong-4-warning-từ-api-contract).
- **`scope_id='all'` default** đúng `api_contract.md §3 Acceptance`, không hard-code `batch_1_l21_l30`. ✅
- **Schema không bị UI tự chế:** types W2 (`OcrMatch`, `SearchFilters`, `SearchQueryPlan`) match đúng `api_contract.md §2`. ✅
- **Không phá W1:** `SearchBox`, `ResultGrid`, `ImageWithFallback`, `QueryBatchPanel` không bị sửa (git diff confirm). ✅

---

## 7. Tổng kết

UI W2 đã thực thi đúng technical phần việc của Full-stack/UI Engineer cho MVP2 OCR Filter Panel + Display:

- Bám sát contract v8 (cả M1-M5 lẫn §2.5 layout) gần như từng dòng.
- Tôn trọng `api_contract.md §2` schema OCR.
- Mock-first đúng tinh thần dependency map khi backend OCR chưa sẵn.
- Lint + build pass sạch.
- 200-line rule áp code: pass hết. Áp docs (strict reading): fail 3/4 — cần Leader chốt.

**Tuy nhiên** có 1 P0 (Contract approve gate) + 2 P1 (modal overflow + OCR warning mismatch) làm fail merge gate cứng:

- P0 không bypass được bằng technical pass.
- P1-1 phá UX operator thi đấu (mất nút đóng/header).
- P1-2 cho operator info sai khi backend OCR fail.

**Verdict cuối cùng:** **🛑 BLOCKED** — fix 6 items ở §5 rồi re-review.
