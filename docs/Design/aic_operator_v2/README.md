# Handoff v2 — AIC Operator UI, post-cleanup (style 1c)

## 0. Trạng thái tài liệu

> **Vòng review 2 (2026-08-21)** đã sửa 10 finding P0/P1. Đọc `AUDIT.md` (bảng finding) và
> `UNRESOLVED.md` (những chỗ chưa đủ evidence, đã chọn fail-closed) trước khi implement.
>
> **Patch phiên implementation (2026-08-21, cùng ngày).** Bốn product decision đã được chốt
> và ghi ngược vào bộ tài liệu này trước khi viết một dòng production code:
>
> 1. **Degraded không vào official flow** — `UNRESOLVED.md` U1 khép, `GATES.md`, `STATES.md`.
> 2. **`mapped_only` do backend config quyết định** — U2 khép, `GATES.md`, `DATA-MAPPING.md`,
>    `CHECKLIST.md` 14.
> 3. **`HUMAN_REVIEW_CONFIRMED` tách khỏi `HUMAN_TOUCHED`** — `STATES.md` (luật 8–9),
>    `GATES.md`, `DATA-MAPPING.md`, `CHECKLIST.md` 14b.
> 4. **Import `.txt` nâng lên P0** (bản gốc xếp là tiện ích) — `SCREENS.md` 3a,
>    `CHECKLIST.md` P0-1b.
>
> Kèm theo: U3 (reviewed sha) và U5 (cơ chế persist = JSON on-disk atomic) đã có
> implementation cụ thể, ghi trong `UNRESOLVED.md`.
>
> Verdict hiện tại: **DESIGN READY FOR IMPLEMENTATION**.

Bản này **thay thế** `design_handoff_aic_operator/` (v1). Mọi thứ trong v1 nói về
`ranked CSV → /review/pin → pinned UI`, PinnedBar, pinnedStorage v3, global Search block,
hay nút upload `center_report.json` là **STALE** cho UI architecture hiện tại.

Nguồn của bản này, theo đúng thứ tự ưu tiên:

1. **Current code sau cleanup** (đọc trực tiếp): `frontend/src/aic/types.ts`, `api.ts`,
   `reviewFrame.ts`, `exportGate.ts`, `collision.ts`, `useOperatorRanking.ts`,
   `rankingStorage.ts`, `framePick.ts`, `reviewedStore.ts`, `packFile.ts`, `AicOperatorApp.tsx`.
2. `AIC_Cleanup_PrePinnedUI_2026-08-21.md` — đã đọc ở vòng review 2. Những điểm nó xác nhận và
   bản này dựa vào: §3 (retrieval/centering/collision/official giữ nguyên), §4 (`commit()` giờ
   **luôn** `assignCollisionGroups`), §9.1 (`loadMachineSlots` là seam của Machine LOCK; review
   layer đang ngủ), §9.2 (`AicExportQuery.source`/`source_sha256` là ô lineage chừa cho workspace),
   §11 (Round Workspace = **persistent, server authority**). Khi mâu thuẫn: current code thắng.
3. Format query BTC thật (`query-p1-2-kis.txt`, `query-p1-4-trake.txt`, `query-p1-19-qa.txt`).
4. Design 1c — nguồn duy nhất cho visual/style.

**Đây là design session.** Không có production code nào được sửa.

## 1. Những gì cleanup đã xác nhận trong code

Đã kiểm bằng grep + đọc file, không suy đoán:

- Không còn `pinned.py`, `/review/pin`, `PinnedBar`, `pinnedStorage`, `pinnedSource`, `runPin`.
  Chuỗi "pinned" còn lại chỉ là **comment lịch sử** và tên biến trong test.
- `aicSearch` (`POST /api/aic/search`) là con đường duy nhất tạo ranking. Không có global block nào.
- `useOperatorRanking.load(results, owner)` tạo slot **không có** `machine` ⇒ review layer inert.
- `loadMachineSlots(results)` (`reviewFrame.ts`) là **hàm duy nhất ghi `machine`**, hiện **không có
  production caller** — đây chính là seam của **Machine LOCK**.
- `commit()` gọi `assignCollisionGroups` **vô điều kiện** sau mọi mutation (không còn phụ thuộc
  pinned mode).
- Mô hình ba giá trị còn nguyên: `machine` / `centerSuggestedFrameId` / `approvedFrameId`,
  `export frame = approved ?? machine`.
- `collision.ts` giữ nguyên: `duplicateSlotCount` (slot phí) ≠ `unresolvedCollisionCount` (nhóm),
  chặn riêng trường hợp "giải bằng cách loại member", bỏ qua slot TRAKE (`frame_ids.length > 1`),
  **không** có Auto Fix, **không** có khái niệm STAYER (phải derive — xem DATA-MAPPING).
- `exportGate.ts` giữ thứ tự phán quyết và `OFFICIAL_MANIFEST` chỉ là fallback của
  `GET /api/aic/config`.
- `AicExportResponse` mang toàn bộ phán quyết submission (manifest identity/sha/official,
  coverage, missing, validator + ranked profile, zip_sha256, debug_export, upload_ready).

## 2. Luồng UI mục tiêu

```
BTC query (copy từ đề)
→ paste vào Round Workspace (import .txt: tuỳ chọn)
→ Search một query
→ backend retrieval hiện có
→ MACHINE_RESULT
→ MACHINE LOCK          ← nối vào loadMachineSlots
→ human review (machine / suggested / approved)
→ collision · Q&A · TRAKE
→ lưu trạng thái Round
→ query tiếp theo
→ Overview
→ Freeze / Pack / Validate
```

Search là first-class, **theo từng query**. Một query đã LOCK không được search lại âm thầm: phải
**Discard lock** (hành động rõ ràng, ghi ledger).

**Workflow chính là Copy/Paste.** Operator copy đề BTC, paste vào UI, chọn KIS/Q&A/TRAKE, Search.
Import `.txt` là **tiện ích tuỳ chọn**, không phải điều kiện để dùng UI.

**Authority.** Round Workspace phía server/on-disk là **nguồn sự thật**: queries, machine locks,
approvals, Q&A, TRAKE, collision state, review state, decision ledger, freeze/submission metadata.
Browser `localStorage` chỉ là **cache · preferences · UX convenience · recovery aid** — không bao
giờ là authority. (Phiên này **không** chọn cơ chế persist: JSON/SQLite/DB là việc của phiên sau.)

**Retrieval profile.** Trong normal mode, arms / RRF k / top / NMT là **read-only** theo profile của
round. Có `Advanced / Debug` explicit; ranking sinh từ profile khác mang badge `NON-STANDARD`,
hiện ở mọi màn + ledger, và không vào được pack official.

**Degraded.** `SEARCH_FAILED` ≠ `MACHINE_RESULT_DEGRADED`. Degraded **không** LOCK được trong
official mode (fail-closed — xem `UNRESOLVED.md` U1).

**mapped-only.** Round-driven (`round.mappedOnly`). Khi bật: action decoded bị disable kèm lý do,
và một slot đang giữ frame decoded hiện **blocking** ngay, không đợi provenance gate cuối.

## 3. Prototype

`design/AIC Operator v2 (post-cleanup).dc.html` — 8 khung 1440×900:

| id | Khung | Nội dung chính |
| --- | --- | --- |
| 3a | Round Workspace | **paste** đề bài, danh sách query + state, retrieval profile khoá, import .txt (tuỳ chọn) |
| 3b | MACHINE_RESULT → LOCK | arm status, **degraded ⇒ LOCK bị chặn**, bảng machine-only |
| 3c | Review KIS sau LOCK | badge LOCKED + state NEEDS_REVIEW, cột M/S/A, mapped-only chặn decoded |
| 3d | Q&A | đáp án theo query id, xác nhận-cho-rank-1, `Q&A_STALE` |
| 3e | TRAKE | editor E1…En (ví dụ n_events=5), kiểm tuple, gate không áp dụng |
| 3f | Collision | danh sách nhóm, panel cả nhóm, STAYER, không Auto Fix All |
| 3g | Overview | 12 chỉ số động, bản đồ query, bảng câu còn việc |
| 3h | Submission + Ledger | pack, manifest **authority** (config fail ⇒ BLOCKED), validator, zip sha, ledger |

Các file cũ (`AIC Operator 1c.dc.html`, `AIC Operator redesign.dc.html`,
`AIC Operator (baseline).dc.html`) được kèm trong `design/legacy-pinned/` **chỉ để tham chiếu
visual**; flow trong đó là pinned và đã stale.

## 4. Style — giữ 1c, không đổi

Giữ nguyên toàn bộ: dark operator console, left rail 56px, header 56px, gate/status strip 2×44px,
dense table với dòng `padding: 5px 16px`, drawer mở dưới dòng, collision panel ba thẻ cạnh nhau,
Overview dạng bản đồ + bảng, ledger dạng bảng, typography Inter weight 500 cho tiêu đề, mono cho
mọi id/sha/frame, accent chỉ dùng làm đường/chấm/viền.

Token: **chỉ** biến của Nocturne (`_ds/nocturne-…/styles.css`). Prototype không có hex rời nào.

```
--color-bg #161826   --color-surface #232532   --color-text #e9e9ed   --color-accent #9184d9
neutral/accent ramp 100→900 · --space-1..8 (density 0.70×) · --radius-sm/md/lg 4/8/14
--shadow-sm/md/lg · font-heading/body: Inter, tiêu đề weight 500
```

Quy ước màu trạng thái (giữ từ 1c):
- chip **đạt**: `background: var(--color-surface)`, chữ `--color-neutral-300`, check mờ.
- chip **chặn**: `color-mix(in srgb, var(--color-accent) 16%, transparent)` + `inset 0 0 0 1px var(--color-accent)`, chữ `--color-accent-200`.
- chip **không áp dụng**: surface + chữ `--color-neutral-400` + icon info; **không tính vào bộ đếm gate**.
- READY `--color-accent-400` · REVIEWED/LOCKED `--color-accent-700` · NEEDS_REVIEW viền accent ·
  NOT_SEARCHED `--color-neutral-800`.

Icon: Phosphor, inline SVG `fill: currentColor`, 20px rail / 14px dòng / 11px chip.

## 5. Assets

`assets/vmars-logo-mark-transparent.png` (28×28 đầu rail). Ảnh keyframe trong prototype là ô
gradient placeholder; app thật dùng `aicAssetUrl(slot.keyframe_url)`, và khi `keyframe_url === ""`
thì hiện ô "no image" + đường dẫn `keyframe_path` trong kho BTC.

## 6. Đọc tiếp

- `AUDIT.md` — bảng finding của vòng review 2.
- `UNRESOLVED.md` — chỗ chưa đủ evidence + lựa chọn fail-closed.
- `STATES.md` — state + property của query, chuyển trạng thái, cái gì bật/tắt.
- `SCREENS.md` — từng khung 3a–3h: layout, từng thành phần, **công dụng**, ràng buộc.
- `GATES.md` — mô hình gate mới (chung + theo loại câu), thứ tự, chữ hiện ra, nguồn dữ liệu.
- `DATA-MAPPING.md` — UI ↔ code hiện có; cái gì dùng lại, cái gì phải viết mới.
- `CHECKLIST.md` — P0 → P2, tiêu chí xong kiểm được bằng tay.
