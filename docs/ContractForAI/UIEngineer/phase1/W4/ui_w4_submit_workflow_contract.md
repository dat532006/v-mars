# CONTRACT — UI W4: Submit Workflow + Query Batch (Nhóm C)

> **Role:** UI Engineer
> **Phase:** 1 - Foundation | **Tuần:** W4
> **Nguồn:** TaskBrief `w4.md` — Task 4.6; `api_contract.md` §7,10-14; `query_batch_workflow.md`; `submission_strategy.md`
> **Nhánh:** `feature/W4-ui-shortcuts-submit`
> **Base:** `develop` (commit `5294013`)
> **Trạng thái:** APPROVED
> **Deadline:** 15/06/2026

---

## 1. Mục tiêu và phạm vi

Implement submit + query batch + export/validate workflow cho mock competition 16/6:

1. **Task 4.6a — SubmitPanel:** `SubmitPanel.tsx` — select frame → "Submit" + confirmation dialog (toggleable).
2. **Task 4.6b — Submission History + Undo:** submission log hiển thị lịch sử + undo last submit.
3. **Task 4.6c — Query Batch Panel nâng cấp:** gọi API import/list query (`/api/query-batch/*`), save selected answer (`PATCH /api/query/{id}/selection`), status management thật (thay vì mock hardcode hiện tại).
4. **Task 4.6d — Export + Validate:** export submission qua adapter `generic_csv` (pass-path W4); `generic_jsonl` hiển thị disabled vì backend chưa implement (`api_contract.md` §21-22: "Adapter khác `generic_csv` phải bị reject rõ"). Local validator qua `/api/submission/validate`.
5. **Task 4.6e — Score Log:** Public/private score log có chỗ nhập sau mock/platform upload.

**Không làm trong contract này:**
- Không sửa backend, routes, API contract, pipelines, scripts.
- Không thêm thư viện mới.
- Không refactor kiến trúc (Zustand store — dùng hook pattern hiện có).
- Không đụng file ngoài ownership (`backend/`, `pipelines/`, `scripts/`).
- Không implement keyboard shortcuts (thuộc Nhóm B).

**Kiểm `scope_id` trước export** (rule kiến trúc — TaskBrief 4.6 mục 6, CodingStandard.md §4.2).

---

## 2. Files và ước lượng

| File | Action | Ước lượng | Trách nhiệm |
|---|---|---|---|
| `frontend/src/hooks/useSubmit.ts` | **NEW** | ~100 dòng | Hook gọi `POST /api/submit`, lưu submission history, undo |
| `frontend/src/hooks/useQueryBatch.ts` | **NEW** | ~120 dòng | Hook gọi query-batch import/list/select APIs |
| `frontend/src/hooks/useSubmissionExport.ts` | **NEW** | ~80 dòng | Hook gọi export/validate APIs |
| `frontend/src/components/SubmitPanel.tsx` | **NEW** | ~180 dòng | Submit UI: button + confirmation + history + undo |
| `frontend/src/components/QueryBatchPanel.tsx` | **MODIFY** (rewrite) | ~180 dòng | Thay mock data bằng API calls, thêm status management |
| `frontend/src/components/ExportPanel.tsx` | **NEW** | ~100 dòng | Export/validate UI + scope check |
| `frontend/src/App.tsx` | MODIFY | ~20 dòng | Mount SubmitPanel vào FramePreview context |
| `frontend/src/types/index.ts` | MODIFY | ~30 dòng | Thêm Submission/QueryBatch types |

Tổng: **~810 dòng**, phân bổ 8 file → mỗi file ≤200 dòng thay đổi/lần.

---

## 3. Types bổ sung

Theo `api_contract.md` §7, §10-14 và `query_batch_workflow.md`:

```typescript
// types/index.ts — thêm

export interface SubmitRequest {
  batch_id: string;
  query_id: string;
  query_type: "kis" | "qa" | "temporal" | "unknown";
  query_text: string;
  dataset_scope: string;
  frame_id: string;
  video_id: string;
  timestamp: number;
  answer_text?: string | null;
  method: "manual" | "agent";
  confidence?: number | null;
  adapter?: string;
  config_version?: string;
  index_version?: string;
}

export interface SubmitResponse {
  submission_id: number;
  export_status: string;
  submitted_frame: string;
}

export interface QueryItem {
  query_id: string;
  query_text: string;
  query_type: "kis" | "qa" | "temporal" | "unknown";
  status: "todo" | "searching" | "selected" | "validated" | "exported" | "submitted";
  scope_id?: string;
  owner?: string | null;
  selected_answer?: SelectedAnswer | null;
  confidence?: number | null;
  notes?: string;
}

export interface SelectedAnswer {
  type: "kis" | "qa" | "temporal";
  video_id?: string;
  frame_id?: string;
  timestamp?: number;
  start_time?: number;
  end_time?: number;
  answer_text?: string;
  evidence_frame_id?: string;
}

export interface QueryBatch {
  batch_id: string;
  scope_id?: string;
  total: number;
  status_counts: Record<string, number>;
  queries: QueryItem[];
}

export interface ExportRequest {
  batch_id: string;
  adapter: "generic_csv";  // W4 pass-path DUY NHẤT; generic_jsonl hiển thị disabled
  output_path: string;
  include_confidence?: boolean;
}

export interface ValidateResponse {
  valid: boolean;
  errors: Array<{ row: number; field: string; message: string }>;
  warnings: string[];
}
```

---

## 4. Task 4.6a — SubmitPanel: Chi tiết kỹ thuật

### 4.1 Hook `useSubmit`

```typescript
// frontend/src/hooks/useSubmit.ts

interface SubmissionRecord {
  id: number;
  frame_id: string;
  video_id: string;
  timestamp: number;
  query_id: string;
  batch_id: string;
  created_at: string;
}

interface UseSubmitReturn {
  submit: (request: SubmitRequest) => Promise<void>;
  undoLast: () => void;
  history: SubmissionRecord[];
  submitting: boolean;
  submitError: string | null;
  lastSubmission: SubmissionRecord | null;
}
```

- `submit()` gọi `POST /api/submit` theo `api_contract.md` §7.
- Sau submit thành công, push vào `history` state (local, client-side).
- `undoLast()` chỉ xóa entry cuối khỏi local history (backend W1 chưa hỗ trợ delete submission — ghi rõ trong UI "Undo chỉ xóa local log").

### 4.2 Component `SubmitPanel`

- Đặt bên trong hoặc bên dưới FramePreview modal (khi có frame selected).
- Layout:
  1. **Submit button** — active khi có frame selected + batch context.
  2. **Confirmation dialog** — `confirm()` hoặc custom dialog; có toggle "Bỏ qua xác nhận" (lưu vào localStorage).
  3. **Submission history** — list 5 gần nhất, collapse/expand.
  4. **Undo last** — button, disabled khi history rỗng.

```typescript
interface SubmitPanelProps {
  selectedFrame: SearchResult | null;
  currentQueryId: string | null;
  currentBatchId: string | null;
  currentScope: string;
}
```

### 4.3 Ghi đủ fields theo api_contract.md §7

**Lấy `index_version` từ `/api/health`; `config_version` dùng field health nếu backend có trả, nếu không fallback `"unknown"`** (TaskBrief 4.6 yêu cầu ghi đủ adapter/config/index version nếu có):

```typescript
// Fetch 1 lần khi App mount, cache trong state
const healthData = await apiClient.get("/api/health");
const health = healthData.data?.data;
const configVersion = health?.config_version ?? "unknown";
const indexVersion = health?.index_version ?? "unknown";
```

```typescript
const submitRequest: SubmitRequest = {
  batch_id: currentBatchId ?? "default",
  query_id: currentQueryId ?? "manual",
  query_type: "kis",  // mặc định KIS cho manual search
  query_text: searchQuery,
  dataset_scope: currentScope ?? "all",
  frame_id: selectedFrame.frame_id,
  video_id: selectedFrame.video_id,
  timestamp: selectedFrame.timestamp,
  answer_text: null,
  method: "manual",
  confidence: selectedFrame.score,
  adapter: "generic_csv",
  config_version: configVersion,  // từ /api/health hoặc "unknown"
  index_version: indexVersion,    // từ /api/health hoặc "unknown"
};
```

> **Fallback:** Nếu `/api/health` không khả dụng hoặc backend chưa trả `config_version` → dùng giá trị `"unknown"`. Không block submit vì thiếu version.

---

## 5. Task 4.6b — Submission History + Undo

### 5.1 History display

- Hiển thị trong `SubmitPanel` dưới dạng compact list:
  ```
  #1  q001  video_001_f0032  32.5s  14:23
  #2  q003  video_006_f0011  15.0s  14:25
  ```
- Collapse mặc định, expand khi click "Lịch sử submit".
- Tối đa 10 entries gần nhất (client-side state).

### 5.2 Undo

- Click "Undo" → xóa entry cuối khỏi local `history`.
- Hiển thị toast/notice "Đã undo submit #N (local only)".
- **Không gọi API delete** — backend W1 chưa implement undo endpoint.
- Disable button undo khi history rỗng.

---

## 6. Task 4.6c — QueryBatchPanel nâng cấp

### 6.1 Hiện trạng

- `QueryBatchPanel.tsx` hiện dùng `MOCK_QUERIES` hardcode 5 item.
- Chỉ có `onSelectQuery` callback → đưa query text vào SearchBox.
- Không gọi API, không quản lý status, không save selected answer.

### 6.2 Hook `useQueryBatch`

```typescript
// frontend/src/hooks/useQueryBatch.ts

interface UseQueryBatchReturn {
  batch: QueryBatch | null;
  batchLoading: boolean;
  batchError: string | null;
  importBatch: (sourceType: string, sourcePath: string, batchId: string, scopeId?: string) => Promise<void>;
  loadBatch: (batchId: string) => Promise<void>;
  saveSelection: (queryId: string, batchId: string, answer: SelectedAnswer, confidence?: number, notes?: string) => Promise<void>;
}
```

APIs theo `api_contract.md`:
- `POST /api/query-batch/import` (§10) — import query list.
- `GET /api/query-batch/{batch_id}` (§11) — load batch state.
- `PATCH /api/query/{query_id}/selection` (§12) — save selected answer.

### 6.3 QueryBatchPanel cải tiến

```typescript
interface QueryBatchPanelProps {
  onSelectQuery: (queryText: string, queryId: string, scopeId?: string) => void;
  selectedFrame?: SearchResult | null;  // để save selection
  batchId?: string;                      // batch hiện tại
}
```

Thay đổi chính:
1. **Thay `MOCK_QUERIES`** → dùng data từ `useQueryBatch.loadBatch()`.
2. **Fallback:** Nếu chưa import batch → hiển thị form import (file path + batch_id + source_type dropdown).
3. **Status management:** mỗi query hiện status chip đúng (`todo` → `searching` → `selected` → ...).
4. **Click query:** gọi `onSelectQuery(q.query_text, q.query_id, q.scope_id)` → App tự gắn `scope_id` vào filters.
5. **Save selection:** Khi user đã search + chọn frame + ở query context → nút "Lưu đáp án" gọi `saveSelection()`.
6. **Kiểm scope_id:** query nào có `scope_id` → hiện chip scope; App gắn vào `searchFilters.scope_id`.

### 6.4 Import batch UI

- Form nhỏ collapse ở đầu panel:
  - Input `batch_id` (text).
  - Input `source_path` (text — path to CSV/JSON file trên server).
  - Dropdown `source_type`: `csv` | `json` | `jsonl`.
  - Button "Import".
- Sau import → auto load batch.
- Lưu `batchId` vào localStorage để persist giữa sessions.

---

## 7. Task 4.6d — Export + Validate

### 7.1 Hook `useSubmissionExport`

```typescript
// frontend/src/hooks/useSubmissionExport.ts

interface UseSubmissionExportReturn {
  exportSubmission: (request: ExportRequest) => Promise<void>;
  validateSubmission: (adapter: string, file: string, batchId: string) => Promise<ValidateResponse>;
  exporting: boolean;
  validating: boolean;
  exportError: string | null;
  validateResult: ValidateResponse | null;
}
```

APIs:
- `POST /api/submission/export` (§13) — export file.
- `POST /api/submission/validate` (§14) — validate file.

### 7.2 Component `ExportPanel`

- Đặt bên dưới QueryBatchPanel hoặc trong section riêng.
- Layout:
  1. **Scope check:** Kiểm `scope_id` trước export. Nếu batch có query thiếu scope → warning.
  2. **Adapter selector:** `generic_csv` (default, **pass-path W4**) | `generic_jsonl` (**disabled** — ghi nhãn "Chưa hỗ trợ", tooltip "Backend chưa implement adapter này").
  3. **Export button** → gọi API. Chỉ cho phép khi adapter = `generic_csv`.
  4. **Validate button** → gọi API, hiển thị kết quả (valid/errors/warnings). Chỉ cho phép khi adapter = `generic_csv`.
  5. **Completion checks** theo `query_batch_workflow.md` §6: query count, status, KIS answer.

> **Lưu ý `api_contract.md` §21-22:** `/api/submission/export` và `/api/submission/validate` hiện "Implemented for `generic_csv`" only. Backend SẼ reject adapter khác. UI phải chặn phía client trước để tránh UX xấu.

### 7.3 Pre-export checks (client-side)

Theo `query_batch_workflow.md` §6:

```typescript
function checkBeforeExport(batch: QueryBatch): string[] {
  const warnings: string[] = [];
  if (batch.status_counts.todo > 0) {
    warnings.push(`Còn ${batch.status_counts.todo} query chưa trả lời`);
  }
  // Kiểm scope_id (rule kiến trúc)
  const missingScopeQueries = batch.queries.filter(q => !q.scope_id);
  if (missingScopeQueries.length > 0) {
    warnings.push(`${missingScopeQueries.length} query thiếu scope_id`);
  }
  return warnings;
}
```

---

## 8. Task 4.6e — Score Log

### 8.1 Trong ExportPanel

- Sau khi export + upload lên nền tảng thi → có form nhập:
  - `public_score` (number).
  - `private_score_if_available` (number, optional).
  - `config_version` (text, auto-fill từ health API).
  - `index_version` (text, auto-fill từ health API).
  - `notes` (textarea).
- Lưu vào localStorage key `v-mars-score-log` (JSON array).
- Hiển thị dưới dạng bảng collapse "📊 Score Log".

> **Ghi chú:** Score log là local-only, không gọi API (chưa có backend endpoint cho score tracking). Adapter mapping sẽ cập nhật sau 25/6 khi BTC công bố format (`submission_strategy.md` §7).

---

## 9. API Dependencies

| Endpoint | Trạng thái | Ghi chú |
|---|---|---|
| `POST /api/submit` | ✅ Implemented W1 | Internal log; format thi đấu chờ BTC |
| `POST /api/query-batch/import` | ✅ Implemented | CSV/JSON/JSONL; XLSX rejected |
| `GET /api/query-batch/{batch_id}` | ✅ Implemented | Trả trạng thái batch |
| `PATCH /api/query/{query_id}/selection` | ✅ Implemented | Lưu selected answer |
| `POST /api/submission/export` | ✅ Implemented | `generic_csv` only |
| `POST /api/submission/validate` | ✅ Implemented | `generic_csv` only |

**Tất cả endpoints đã implement → Task 4.6 KHÔNG bị chặn bởi backend.**

---

## 10. Acceptance Criteria

### 4.6a — SubmitPanel

- [ ] Có `SubmitPanel` component, hiển thị khi có frame selected trong modal.
- [ ] Click "Submit" → confirmation dialog xuất hiện (trừ khi toggle "Bỏ qua xác nhận").
- [ ] Confirm → gọi `POST /api/submit` với đầy đủ fields theo api_contract §7.
- [ ] Request body chứa `batch_id`, `query_id`, `dataset_scope`, `frame_id`, `video_id`, `timestamp`, `method`, `config_version`, `index_version`.
- [ ] `index_version` lấy từ `/api/health`; `config_version` lấy từ `/api/health` nếu có, nếu không fallback `"unknown"`.
- [ ] `SelectedAnswer` hỗ trợ KIS (`video_id`/`frame_id`/`timestamp`), Q&A (`answer_text`/`evidence_frame_id`) và temporal (`video_id`/`start_time`/`end_time`).
- [ ] Submit thành công → hiển thị notice "Đã submit frame {frame_id}".
- [ ] Submit lỗi → hiển thị error message.

### 4.6b — History + Undo

- [ ] Submission history hiển thị tối đa 10 entries gần nhất.
- [ ] Click "Undo" → xóa entry cuối khỏi local history.
- [ ] Undo button disabled khi history rỗng.
- [ ] Undo hiển thị notice "Đã undo (local only)".

### 4.6c — QueryBatchPanel

- [ ] Panel gọi API `GET /api/query-batch/{batch_id}` khi có batchId.
- [ ] Có form import batch (`POST /api/query-batch/import`).
- [ ] Click query → gọi callback với `queryText`, `queryId`, `scopeId`.
- [ ] Nút "Lưu đáp án" gọi `PATCH /api/query/{id}/selection` khi có frame selected.
- [ ] Status chip cập nhật đúng sau save selection.
- [ ] Không crash khi API không khả dụng (hiển thị error + fallback mock data).

### 4.6d — Export + Validate

- [ ] Export button gọi `POST /api/submission/export` đúng format.
- [ ] Validate button gọi `POST /api/submission/validate` đúng format.
- [ ] **Kiểm `scope_id` trước export** — warning nếu query thiếu scope.
- [ ] Hiển thị validation result (valid/errors/warnings).
- [ ] Adapter: `generic_csv` là **pass-path duy nhất W4**. `generic_jsonl` hiển thị **disabled** với nhãn "Chưa hỗ trợ".
- [ ] Không cho phép export/validate với adapter khác `generic_csv` (client-side guard).

### 4.6e — Score Log

- [ ] Form nhập public/private score sau upload.
- [ ] Lưu score log vào localStorage.
- [ ] Hiển thị bảng score log (collapse).

### Hygiene gate chung

- [ ] `npm run lint` PASS.
- [ ] `npm run build` PASS.
- [ ] `git diff --check` PASS.
- [ ] Mỗi file code ≤200 dòng thay đổi.
- [ ] Không thêm dependency mới.
- [ ] Không sửa file ngoài ownership.
- [ ] Code trên nhánh `feature/W4-ui-shortcuts-submit`.

---

## 11. Verify commands

```bash
# 1. Lint + build
cd frontend && npm run lint && npm run build

# 2. Git cleanliness
git diff --check

# 3. Runtime verify (manual)
# -- SubmitPanel --
# Mở modal frame → thấy SubmitPanel ở dưới
# Click Submit → confirmation dialog → Confirm → API call visible trong DevTools
# Check request body chứa đủ fields
# Toggle "Bỏ qua xác nhận" → submit trực tiếp

# -- Query Batch --
# Import batch: nhập batch_id + path + source_type → API call
# List queries hiển thị đúng status
# Click query → search tự động với scope_id
# Chọn frame → Lưu đáp án → PATCH API call
# Status chip cập nhật

# -- Export --
# Click Export → API call /api/submission/export
# Click Validate → API call /api/submission/validate
# Warning hiện khi thiếu scope_id
```

---

## 12. Risk Assessment

| Risk | Mức | Xử lý |
|---|---|---|
| Submit sai scope/format | P1 | Validate trước export; kiểm `scope_id`; adapter generic |
| QueryBatch API không khả dụng | P1 | Fallback: giữ mock data + error notice |
| Backend `generic_jsonl` adapter chưa implement | P1 | **Disabled trong UI** (client-side guard) — không cho gọi API với adapter này; nhãn "Chưa hỗ trợ" + tooltip. Pass-path W4 chỉ là `generic_csv` |
| Undo chỉ local, không undo backend | P2 | Ghi rõ trong UI "local only"; backend chưa hỗ trợ |
| QueryBatchPanel rewrite > 200 dòng | P1 | Nếu vượt → tách `QueryBatchImportForm` thành component riêng |

---

## 13. Thứ tự thực hiện

```text
1. types/index.ts — thêm types mới
2. useSubmit.ts — hook submit + history
3. useQueryBatch.ts — hook query batch API
4. SubmitPanel.tsx — submit UI + confirmation + history + undo
5. QueryBatchPanel.tsx — nâng cấp từ mock → API
6. useSubmissionExport.ts — hook export/validate
7. ExportPanel.tsx — export/validate UI + scope check + score log
8. App.tsx — integration
9. Full QA matrix
```

Mỗi micro-task:
1. Code ≤200 dòng/file/lần.
2. Lint/build sau mỗi nhóm logic.
3. Commit convention:
   - `feat(ui): add submit hook and SubmitPanel with confirmation`
   - `feat(ui): upgrade QueryBatchPanel with API integration`
   - `feat(ui): add export/validate workflow and score log`
   - `feat(ui): integrate submit workflow into App`

---

## 14. Phê duyệt

| Vai trò | Tên | Quyết định | Ngày | Chữ ký/evidence |
|---|---|---|---|---|
| UI Engineer | Codex | APPROVED | 13/06/2026 | Implemented |
| Leader | | APPROVED | 13/06/2026 | User requested approval |
