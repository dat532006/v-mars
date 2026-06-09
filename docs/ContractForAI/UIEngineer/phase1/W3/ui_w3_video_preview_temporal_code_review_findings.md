# CODE REVIEW FINDINGS — UI W3: Video Preview + Temporal Navigation (BẢN HỢP NHẤT)

> **Role:** Independent Reviewer (cross-role) — UI Engineer W3
> **Phase:** 1 - Foundation | **Tuần:** W3 (2/6 -> 8/6/2026)
> **Nhánh review:** `feature/W3-ui-video-preview-temporal` | **Base:** `origin/develop`
> **Ngày:** 2026-06-08 (review gốc) · 2026-06-08 (re-review sau fix)
> **Verdict gốc:** BLOCKED · **Verdict re-review:** CONDITIONAL APPROVE (xem §9)
> **Quy ước nguồn:** `[AB]` cả hai bản đồng thuận · `[A]` chỉ Review A (root-cause thư viện + P2) · `[B]` chỉ Review B (bằng chứng runtime: bug mock frameId + screenshot live)

> ℹ️ Phần §1–§8 là review gốc trên commit `97b6523`. Kết quả re-review sau khi UI fix (HEAD `9c1688a`) ở **§9**.

---

## 1. Findings P0 / P1 / P2

### P0 — chặn merge

#### P0-1 — Không contract W3 nào APPROVED `[AB]`

- **Bằng chứng:** `Select-String -Path docs\ContractForAI\UIEngineer\phase1\W3\*.md -Pattern "Trạng thái:.*APPROVED"` = 0 hit. 5/5 header là `Trang thai: DRAFT - CHO REVIEW/APPROVE` và viết **không dấu** (`Trang thai`).
- **Doc vi phạm:** w3.md DoD L72; M5 §11 ("Header status updated truoc commit code dau tien" — đã bị chính tác giả vi phạm vì code commit khi DRAFT).
- **Hướng xử lý:**
  1. Review/approve contract theo đúng thứ tự phụ thuộc `M1 -> M2 -> M3 -> M4 -> M5` (M1 types là gốc).
  2. Owner đổi header sang **UTF-8 có dấu**: `> **Trạng thái:** APPROVED — 2026-06-08 — <người duyệt>`. Nếu giữ "Trang thai" không dấu thì gate `Select-String "Trạng thái:.*APPROVED"` vẫn miss.
  3. Verify: lệnh Select-String trên phải ra đủ 5 hit.

#### P0-2 — `git diff --check` FAIL (exit 2) `[AB]`

- **Bằng chứng:** trailing whitespace: `AsrPanel.tsx:43,46` · `ObjectPanel.tsx:55,64,80,85,86` · `VideoPreview.tsx:130-132` · `useFrameDetail.ts:24` · `useVideoPreview.ts:84,88`; blank-line-at-EOF: `ui_w3_m3_*.md:209`, `ui_w3_m4_*.md:195`.
- **Hướng xử lý:**
  1. Chạy `npx prettier --write "src/**/*.{ts,tsx}"` hoặc thêm ESLint rule `no-trailing-spaces` + `eol-last` để chặn về sau (lint hiện KHÔNG bắt lỗi này → đó là lý do lọt).
  2. Xoá blank line cuối file ở M3/M4.
  3. Verify: `git diff --check origin/develop...HEAD` exit 0.

#### P0-3 — Fallback khi API chưa sẵn: PASS (không crash/trắng trang) `[AB]`

- **Bằng chứng runtime (Review B):**
  - Env: `VITE_USE_MOCK=true`, `VITE_W3_MOCK_SCENARIO=frame-error`, dev server `http://localhost:5173` (`npm run dev`).
  - Thao tác: mở modal frame → scenario `frame-error` trả `success:false` (`w3MockData.ts:64-69`).
  - Kết quả: modal ổn định, hiện banner lỗi, frame image fallback "No preview", **console errors = []** (không uncaught).
  - Bằng chứng lưu trữ: **screenshot captured in review log** (chat transcript của phiên review — KHÔNG lưu thành repo artifact để tránh claim path không bền). DOM excerpt verify được từ code (`FrameDetailContent.tsx:111-115`):
    ```html
    <div
      class="p-3 text-xs bg-red-900/30 text-red-400 border border-red-800 rounded ..."
    >
      <span>⚠️</span> Không thể tải chi tiết: Internal Server Error: Mock
      simulated failure
    </div>
    ```
  - Nếu cần ảnh bền lâu: lưu vào `docs/Reports/...` rồi mới reference; **không** dùng path temp (`%LOCALAPPDATA%\Temp\...`) vì reviewer sau không mở lại được.
- **Bằng chứng code-path (Review A):** `useVideoPreview.ts:111-115` catch → `resolveFallback()`; `useFrameDetail.ts:69-72` catch → set `error` → `FrameDetailContent.tsx:111-115` banner + panel nhận `undefined` → default `[]` → empty state.
- **Trạng thái:** PASS. Không cần fix.

---

### P1 — major

#### P1-1 — Mock-mode bỏ qua `frameId` → detail panel hiện SAI dữ liệu + temporal nav kẹt `[B]`

- **Bằng chứng:** `useFrameDetail.ts:48-52` mock path `return getMockFrameDetail(mockScenario)` — **vứt tham số `id`**; base data hardcode `video_006_f0006` (`w3MockData.ts:11`). Truy ngược `effectiveVideoId = frameDetail?.video_id ?? anchor.video_id` (`FrameDetailContent.tsx:59`).
- **Repro:** mở rank1 `video_001_f0032` → "Mã Frame" = `video_001_f0032` (từ anchor) nhưng "Mã Video" = `video_006`, "Thời điểm" = `10.00s` (từ mock) → **dữ liệu lệch frame**. Bấm `]` ×2 vẫn kẹt `video_006_f0007`/`11.00s`, current disabled vẫn `video_006_f0006`.
- **Vì sao Review A bỏ sót:** đã đọc đoạn code nhưng không nối hệ quả runtime; thiếu bước mở app thật.
- **Doc vi phạm:** M2 §6 ("Chuyen A -> B: response A khong ghi de B"), M3 §6 ("Khong render current B voi neighbor context A"), M5 §8. Mock được M1 §5 đặc tả theo **env** (`VITE_W3_MOCK_SCENARIO`) chứ không theo `frameId` → mâu thuẫn nội tại với data-flow navigate frame-by-id.
- **Hướng xử lý:**
  1. Sửa mock resolver nhận id: `getMockFrameDetail(scenario, frameId)` — build `neighbors` quanh `frameId` và set `current.frame_id === frameId`, `video_id` suy từ frameId.
  2. Hoặc map deterministic `Record<frameId, FrameDetail>` để navigate đổi đúng frame.
  3. Nếu giữ mock theo scenario: minh định trong contract rằng **navigation acceptance chỉ verify ở API-mode (sau G1)**, mock chỉ chứng minh single-frame states.
  4. Thêm test (Vitest + RTL): mở frame X → assert metadata == X; bấm `]` → assert anchor đổi sang `after[0]`.

#### P1-2 — UI tự chế field backend `neighbors` ngoài api_contract.md `[AB]`

- **Bằng chứng:** `types/index.ts:131-157` định nghĩa `NeighborFrame` (`shot_id`, `is_shot_boundary_before`), `TemporalNeighborContext`, `FrameDetail.neighbors`; tiêu thụ từ `response.data.neighbors` (`useFrameDetail.ts:66` → `FrameDetailContent.tsx:127` → `TemporalNav.tsx:80`). api_contract §5 `/api/frame` chỉ có `ocr/asr/objects/caption` (grep `neighbor|shot` = 0 hit).
- **Giảm nhẹ:** M1 §3.3 đã đánh dấu là _proposal cần Leader ACK (G1)_ và gate đúng — đây là mock-first hợp quy trình, nhưng chưa được Leader đưa vào api_contract.
- **Doc vi phạm:** CLAUDE.md Ownership ("KHÔNG tự định nghĩa field backend ngoài api_contract.md"); w3.md:45.
- **Hướng xử lý:**
  1. **Leader** thêm `neighbors` vào `api_contract.md §5` (M1 §4 đã có response shape + SQL sketch sẵn để Leader dùng), hoặc tạo endpoint riêng `/api/frame/{id}/neighbors`.
  2. Trước khi Leader ACK: UI đọc `neighbors` defensively (đã làm) **và** khi field vắng mặt → TemporalNav hiện empty state ("Chưa có dữ liệu frame lân cận") thay vì coi như backend sẽ trả — hiện code đã có nhánh này (`TemporalNav.tsx:64`), giữ nguyên.
  3. Ghi 1 dòng "PENDING Leader ACK G1" vào api_contract changelog để truy vết.

#### P1-3 — react-player v3.4 API mismatch bị type-cast che giấu `[A]` root-cause + `[B]` triệu chứng

- **Bằng chứng (đã verify trong node_modules):**
  - Version: `frontend/package-lock.json:3439` → `react-player@3.4.0` (đúng `package.json:17`).
  - Default export ref type: `ReactPlayer.d.ts:4` & `index.d.ts:2` → `ForwardRefExoticComponent<Omit<ReactPlayerProps,'ref'> & RefAttributes<HTMLVideoElement>>`. Tức **ref là `HTMLVideoElement`**, KHÔNG có method `seekTo`.
  - Prop chuẩn: `types.d.ts:33` `PreviewProps.src?: string`. `ReactPlayerProps` (extends `VideoElementProps` → native `VideoHTMLAttributes`) **KHÔNG có prop `url`**, và không có `onDuration`/`onProgress` kiểu v2 (`{playedSeconds}`); native dùng `onTimeUpdate`/`onDurationChange`, runtime forward `src: props.src`.
  - Code hiện tại (v2-style): `VideoPreview.tsx:22` `const Player = ReactPlayer as unknown as React.ElementType;` (xoá toàn bộ type-check), `:98` `url={source.video_url}`, `:41/77/87` `playerRef.current?.seekTo(t,'seconds')`, `:103-105` `onReady/onDuration/onProgress`.
- **Hệ quả runtime nhiều khả năng (cần QA xác nhận):** prop `url=` bị v3 bỏ qua → player có thể không nhận source; `HTMLVideoElement` không có `seekTo` → optional-chaining nuốt lỗi, **seek/skip thành no-op**; `onProgress/onDuration` không bắn payload kỳ vọng → `playerTime`/`duration` kẹt 0 → scrub/skip clamp về `[0,0]`. Đây là vì sao DoD "click frame → đúng timestamp" = NOT PROVEN (Review B).
- **Hướng xử lý:**
  1. **Bỏ cast** `as unknown as React.ElementType`; import type chuẩn của lib để TS bắt lỗi thật.
  2. Đổi prop `url` → `src`.
  3. Ref dùng `HTMLVideoElement`: seek bằng `playerRef.current.currentTime = t` thay `seekTo`.
  4. Đổi callback: `onProgress` → `onTimeUpdate` (đọc `e.currentTarget.currentTime`), `onDuration` → `onDurationChange`.
  5. **Pin major version** trong package.json + contract M2 (tránh trôi API).
  6. QA runtime với `VITE_MOCK_VIDEO_URL` trỏ asset playable local: xác nhận seek tới timestamp, skip ±5/10s, scrub, current-timestamp cập nhật.

---

### P2 — minor

| ID   | Finding                                                                                      | Hướng xử lý                                                                                                                                                                             | Nguồn |
| ---- | -------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----- |
| P2-1 | react-player chỉ "duyệt" trong contract DRAFT, không có trong `TechStack.md` (grep 0 hit).   | Leader thêm `react-player@3.4.x` vào `TechStack.md §3.9` (registry chính thức); contract UI không tự đóng dấu lib.                                                                      | [AB]  |
| P2-2 | Bundle bloat: react-player kéo `hls.js` (508KB) + `dashjs` (819KB); vite warn chunk >500KB.  | `React.lazy` + dynamic import cho `VideoPreview`, hoặc cấu hình `build.rollupOptions.output.manualChunks`; chỉ load player khi mở modal.                                                | [A]   |
| P2-3 | `App.tsx:447` bỏ `warnings={warnings}` → OCR search-warning không truyền lúc initial render. | Đúng theo M5 §7.1 (search-warning ≠ frame-warning); chấp nhận. Không cần sửa, chỉ ghi nhận.                                                                                             | [A]   |
| P2-4 | `.env.example` / `.gitignore` (acceptance M2 §6) không thấy trong diff.                      | Tạo `frontend/.env.example` với `VITE_API_BASE_URL`, `VITE_VIDEO_URL_TEMPLATE`, `VITE_MOCK_VIDEO_URL`, `VITE_USE_MOCK`, `VITE_W3_MOCK_SCENARIO`; đảm bảo `.env` nằm trong `.gitignore`. | [A]   |

---

## 2. Carryover UI W2 -> W3

| Item                                                  | Kết quả                                                                                            |
| ----------------------------------------------------- | -------------------------------------------------------------------------------------------------- |
| Pattern tách component (như W2 tách OcrEvidencePanel) | PASS — AsrPanel 69 / ObjectPanel 113 / TemporalNav 119 / VideoPreview 148 / FrameDetailContent 176 |
| Giữ OcrEvidencePanel trong detail mở rộng             | PASS — `FrameDetailContent.tsx:170`                                                                |
| Luật ≤200 dòng/file/lần                               | PASS — `git diff --numstat` mọi file source <200                                                   |
| Gate cleanliness                                      | FAIL — `git diff --check` chặn (P0-2)                                                              |

---

## 3. DoD đối chiếu w3.md

| DoD                                      | Kết quả      | Ghi chú                                       |
| ---------------------------------------- | ------------ | --------------------------------------------- |
| Contract approve trước code (L72)        | FAIL         | P0-1                                          |
| Click frame → đúng timestamp, skip (L73) | NOT PROVEN   | P1-3 (react-player v3) + thiếu playable URL   |
| 5 neighbor + click + `[` `]` (L74)       | FAIL/PARTIAL | render 5+5 nhưng mock-nav kẹt (P1-1)          |
| OCR + ASR + object, empty state (L75)    | PASS         | mock full + frame-error                       |
| Không crash khi preview chưa sẵn (L76)   | PASS         | P0-3                                          |
| lint + build pass; ≤200 dòng (L77)       | PARTIAL      | lint/build PASS nhưng `git diff --check` FAIL |
| Đúng nhánh (L78)                         | PASS         |                                               |

---

## 4. Field-contract sync (UI ↔ api_contract.md)

| UI field                                                            | api_contract | Status      |
| ------------------------------------------------------------------- | ------------ | ----------- |
| `asr[].transcript/start_time/end_time/confidence/language`          | §5 (L286)    | PASS        |
| `objects[].label/bbox/confidence/color_primary/area_ratio/position` | §5 (L296)    | PASS        |
| `bbox = [x,y,w,h]`                                                  | §3 (L111)    | PASS        |
| `neighbors / shot_id / is_shot_boundary_before`                     | KHÔNG có     | FAIL (P1-2) |

---

## 5. Ownership audit

| Vùng                                     | Status                                                               |
| ---------------------------------------- | -------------------------------------------------------------------- |
| Chỉ sửa frontend, không chạm `backend/*` | PASS                                                                 |
| asr/object shape theo api_contract       | PASS                                                                 |
| `neighbors` backend field                | FAIL — UI tự chế / phụ thuộc field chưa approve                      |
| Tier 1 (event/automation)                | PASS — grep chỉ trúng keyboard handler, không có automation/timeline |

---

## 6. Tests Run

| Lệnh                                           | Kết quả                                                                                                                                                                                                                                    |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `git branch --show-current`                    | `feature/W3-ui-video-preview-temporal` PASS                                                                                                                                                                                                |
| `git diff --stat origin/develop...HEAD`        | 19 files, +3111/−77                                                                                                                                                                                                                        |
| `git diff --check origin/develop...HEAD`       | FAIL (exit 2)                                                                                                                                                                                                                              |
| `npm run lint`                                 | PASS                                                                                                                                                                                                                                       |
| `npm run build`                                | PASS — Review A: `npm install` rồi `npm run build` → exit 0, `✓ built in 725ms`. Review B: PASS outside sandbox; sandbox fail do Windows spawn EPERM. (react-player chưa có trong node_modules trước install; lockfile cập nhật trong PR.) |
| `Select-String "Trạng thái:.*APPROVED"`        | 0 hit                                                                                                                                                                                                                                      |
| grep `event\|track\|automation` (frontend/src) | chỉ keyboard handler — no automation                                                                                                                                                                                                       |
| Browser mock runtime                           | no-crash (frame-error) PASS · navigation proof FAIL (P1-1)                                                                                                                                                                                 |

---

## 7. Verdict: BLOCKED

**Chặn bởi:** P0-1 (không contract APPROVED) · P0-2 (`git diff --check` fail) · P1-2 (field `neighbors` tự chế).

### Danh sách "phải đóng trước khi nâng verdict" (union 2 bản, kèm hướng xử lý)

1. **Approve contract W3** (đặc biệt M1 types) + header UTF-8 `Trạng thái: APPROVED`. _(P0-1)_
2. **Leader thêm `neighbors` vào `api_contract.md §5`** (hoặc UI giữ mock-only + empty state + báo Leader). _(P1-2)_
3. **Sửa `useFrameDetail` mock-mode key theo `frameId`** + test lặp `[`/`]`. _(P1-1 — Review B)_
4. **Strip trailing whitespace** (prettier / eslint rule) → `git diff --check` pass. _(P0-2)_
5. **Fix react-player v3 API** (`url→src`, ref `HTMLVideoElement.currentTime`, `onProgress→onTimeUpdate`, `onDuration→onDurationChange`, bỏ cast, pin version) + QA runtime với `VITE_MOCK_VIDEO_URL`. _(P1-3 — Review A)_
6. **Thêm react-player vào `TechStack.md §3.9`** + cân nhắc lazy-load/code-split. _(P2-1, P2-2)_
7. **Bổ sung `.env.example`** + đảm bảo `.env` trong `.gitignore`. _(P2-4)_

> Lưu ý: Approve các contract UI **không** tự unblock real E2E. Field `neighbors` (api_contract §5) và react-player (TechStack §3.9) là thay đổi do **Leader** thực hiện; cho tới khi đó, M3 API-mode + M2 real playback vẫn BLOCKED đúng như contract tự gate (M5 §11/§12).

---

## 8. Ghi nhận điểm tích cực

Tách component đúng pattern W2; asr/objects shape khớp api_contract; empty/warning states đầy đủ (role=alert/status); fallback có cấu trúc + chứng minh live; không mở Tier 1; mọi file <200 dòng; lint + build pass. Contract bộ M1–M5 viết tốt (root-cause, honesty gates, ownership kỷ luật) — chỉ cần đóng các blocker ở trên.

---

## 9. RE-REVIEW sau fix (HEAD `9c1688a`, 2026-06-08)

UI báo đã fix. Pull nhánh về, đối chiếu commit review gốc `97b6523`. Commit fix: `621f342` (P0), `1187bc5`+`4b15c7c` (contracts), `9c1688a` (P1-1/P1-3).

### 9.1 Đối chiếu finding gốc → mới

| Finding | Cũ | Mới | Bằng chứng verify |
|---|---|---|---|
| P0-1 Contract chưa APPROVED | BLOCKED | FIXED | Gate `Trạng thái:.*APPROVED` = 5/5 hit (M1–M5 `APPROVED - 2026-06-08 - Leader`, UTF-8 có dấu) |
| P0-2 `git diff --check` fail | BLOCKED | FIXED | `git diff --check origin/develop...HEAD` exit 0 |
| P0-3 Fallback API down | PASS | PASS | không đổi |
| P1-1 Mock bỏ qua `frameId` | major | FIXED | `useFrameDetail.ts:52` `getMockFrameDetail(scenario, id)`; `w3MockData.ts:205-275` parse frameId → suy video_id/timestamp + dựng lại neighbors (5 before chặn `>0`, current=frameId, 5 after) |
| P1-3 react-player v3 cast che | major | FIXED | `VideoPreview.tsx:22` `useRef<HTMLVideoElement>` (bỏ cast); `:129` `src=`; `:135-136` `onDurationChange/onTimeUpdate`; `:41` seek bằng `currentTime` |
| P1-2 `neighbors` ngoài api_contract | major | PARTIAL | Contract neighbor đã Leader APPROVED (hết "tự chế") NHƯNG `api_contract.md` vẫn chưa có `neighbors`/`shot_id` (grep 0) → real API-mode temporal vẫn gated; mock OK |
| P2-1 react-player chưa trong TechStack | minor | OPEN | `TechStack.md` grep react-player = 0 hit |
| P2-4 thiếu `.env.example` | minor | FIXED | `frontend/.env.example` đã tạo + `.gitignore` cập nhật |

### 9.2 Gate chạy lại (HEAD `9c1688a`)

| Lệnh | Kết quả |
|---|---|
| `git diff --check origin/develop...HEAD` | exit 0 |
| `npm run lint` | PASS |
| `npm run build` | PASS (`✓ built in 1.04s`) |
| Gate APPROVED (5 contract) | 5/5 |
| Tier-1 grep (automation/tracklet/use_asr toggle) | 0 — không lấn Tier 1 |

### 9.3 Phát hiện mới ở re-review

- **N1 — Global prettier pass (~30 files, gồm W2: FilterPanel/SearchBox/QueryBatchPanel/useSearch).** Verify bằng diff `-w`: chỉ single→double quote + wrap JSX + `{" "}`, KHÔNG logic/scope creep, không Tier-1. Nhưng KHÔNG có `.prettierrc` được commit → format không tái lập. Khuyến nghị: commit config + tách commit `chore(format)`.
- **N2 — Mock `after` fabricate 5 frame không chặn end-of-video** (`w3MockData.ts:262-270` luôn push 5). Khi truyền frameId, scenario `edge-of-video` (few-after) bị ghi đè. Minor, mock-only.

### 9.4 Verdict re-review: CONDITIONAL APPROVE

Toàn bộ P0 đã đóng; P1-1 và P1-3 fix đúng; lint/build/diff-check/contract-gate đều xanh. Code UI mergeable cho phạm vi **mock-first** đúng như contract tự gate.

**Điều kiện còn lại (Leader-owned — không chặn merge UI mock-first nhưng chặn claim real E2E):**
1. P1-2 — Leader thêm `neighbors`/`shot_id`/`is_shot_boundary_before` vào `api_contract.md §5` (M1 §4 đã có shape + SQL) → gỡ gate real temporal API-mode.
2. P2-1 — Leader thêm `react-player@3.4.x` vào `TechStack.md §3.9`.

**Nên làm (UI, minor):** commit `.prettierrc` + tách `chore(format)` (N1); cap `after` theo mock max (N2); code-split player giảm bundle (P2-2 vẫn warning).

> Honesty gate M5 §11: report đúng nên ghi `UI component/mock QA: PASS · Real temporal/playback E2E: BLOCKED (chờ Leader sync api_contract + TechStack)`.
