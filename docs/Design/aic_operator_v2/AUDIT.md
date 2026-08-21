# AUDIT — review vòng 2 (2026-08-21)

Verdict **trước** khi sửa: `DESIGN NOT READY` — 10 finding, trong đó 6 P0 có thể dẫn tới một bài
nộp trông hợp lệ nhưng sai.

Nguồn đã đọc trong vòng này: current code (`frontend/src/aic/**`),
`AIC_Cleanup_PrePinnedUI_2026-08-21.md` (lần này đọc được, xem §Nguồn dưới), toàn bộ 6 file
handoff v2 + prototype.

## Bảng finding

| # | Finding | File/section | Confirmed? | Severity | Fix |
|---|---|---|---|---|---|
| 1 | Round/query state coi `localStorage` là authority | v2 DATA-MAPPING "Round / query store", STATES, prototype 3a | **Có** — report §11 ghi rõ "Round Workspace (persistent, **server authority**)"; §10 nói repo chỉ còn 2 state model: client `vmars.aic.ranking.*` v2 + authority phía server | P0 | Workspace phía server/on-disk là authority; localStorage = cache/preferences/recovery. Danh sách thứ phải persist được ghi thành design requirement |
| 2 | STAYER derive bằng `rank === originalRank` | v2 DATA-MAPPING, SCREENS 3c/3f, prototype | **Có** (do chính v2 đặt ra; `collision.ts` không có STAYER) | P0 | STAYER = member có identity đang nộp **bằng machine identity của chính nó**; identity = `(video_id, frame_id)`. Reorder không đổi nhãn. Thêm MOVER |
| 3 | Q&A bind bằng `frameId` | v2 GATES, DATA-MAPPING, SCREENS 3d, prototype | **Có** | P0 | Bind `(video_id, frame_id)` + `snapshot_id`; STALE khi video **hoặc** frame **hoặc** answer đổi |
| 4 | Import `.txt` là đường chính | v2 README §2, SCREENS 3a, CHECKLIST P0-1 | **Có** — product decision trong prompt vòng này | P0 | Copy/Paste là primary; import `.txt` là tiện ích, không phải P0. Tách BTC source (immutable sau khi lưu) khỏi search text (sửa được tới trước LOCK) |
| 5 | Degraded policy tự mâu thuẫn | v2 STATES (SEARCH_FAILED "mọi arm ok=false") vs SCREENS 3b (LOCK trên ranking degraded) | **Có** | P0 | Ba state phân biệt: `SEARCH_FAILED` / `MACHINE_RESULT` / `MACHINE_RESULT_DEGRADED`. Fail-closed: degraded **không** LOCK được trong official mode; chỉ Debug LOCK và ranking bị đánh dấu `NON-STANDARD` |
| 6 | `/api/aic/config` fail → fallback compiled-in vẫn cho gate xanh | v2 GATES §Trình bày, prototype 3h | **Có** — code hiện fallback `OFFICIAL_MANIFEST` + banner | P0 | `MANIFEST AUTHORITY UNKNOWN` ⇒ Freeze/Pack **BLOCKED**; giá trị compiled-in chỉ là diagnostic |
| 7 | Retrieval controls tự do (arms/k/NMT) trong official mode | v2 SCREENS 3a, prototype | **Có** — code hiện là checkbox + input tự do | P1 | Retrieval Profile read-only trong normal mode; `Advanced / Debug` explicit; ranking từ profile khác bị đánh dấu `NON-STANDARD` và không vào pack official |
| 8 | "TRAKE không collision" định nghĩa bằng `frame_ids.length > 1` | v2 GATES, DATA-MAPPING, SCREENS 3e | **Có** — đúng là shortcut của `collision.ts` | P1 | Domain theo `query.type === "trake"`; đúng cả khi `n_events = 1`. Ghi là điểm cần đổi trong code |
| 9 | mapped-only chỉ là nhãn, decoded vẫn là action bình thường | v2 SCREENS 3c (drawer bật "Giải mã ±2s"), CHECKLIST P0-14 | **Có** — trong code `mapped-only` là chuỗi hard-code trong header; `approveDecodedFrame`/`aicFilmstrip` bật hoàn toàn | P0 | `round.mappedOnly` driven: disable action + lý do; state decoded cũ hiện **blocking**, không đợi provenance gate cuối |
| 10 | `MACHINE_LOCKED` là state ⇒ query "sạch nhưng chưa ai xem" biến khỏi hàng chờ | v2 STATES, SCREENS 3g, prototype | **Có** | P0 | `LOCKED` thành **badge/property**; state đi thẳng `MACHINE_RESULT → LOCK → NEEDS_REVIEW`; Overview đếm riêng "locked, chưa ai xem" |

## Finding phát sinh trong vòng này

| # | Finding | Severity | Fix |
|---|---|---|---|
| 11 | v2 CHECKLIST P1-22 nói "đổi `expected_queries` ở server" nhưng README/prototype dùng số 30 như thể cố định | P2 | Ghi rõ 30 chỉ là **ví dụ trong prototype**; mọi con số query trong prototype là minh hoạ, không phải official package |
| 12 | v2 DATA-MAPPING liệt kê `answers` (localStorage) như nơi lưu đáp án | P1 | Đáp án + confirmation nằm trong workspace; localStorage chỉ cache |
| 13 | Không có nơi nào định nghĩa "HUMAN_TOUCHED" trong khi `NEEDS_REVIEW → REVIEWED` cần biết người đã xem gì | P1 | Thêm property `HUMAN_TOUCHED`; `REVIEWED` yêu cầu hành động người rõ ràng |
| 14 | `AicExportQuery.source` / `source_sha256` (report §9.2) không được dùng trong design | P2 | Ghi là ô lineage cho workspace: BTC source text + hash của nó |

## Nguồn

- Current code: `types.ts`, `api.ts`, `reviewFrame.ts`, `exportGate.ts`, `collision.ts`,
  `useOperatorRanking.ts`, `rankingStorage.ts`, `AicOperatorApp.tsx` (dòng 623 in nhãn
  `three-arm · RRF k · mapped-only`; dòng 879–881 render banner `DEGRADED` từ
  `response.degraded` + `arms.filter(!ok)`).
- Report: §3 (giữ retrieval/centering/collision/official), §4 (bảng đã gỡ + `commit()` luôn
  `assignCollisionGroups`), §9.1 (`loadMachineSlots` là seam; review layer đang ngủ),
  §9.2 (`source`/`source_sha256` là ô lineage), §11 (ranh giới phiên sau).

## Verdict sau khi sửa

`DESIGN READY WITH KNOWN LIMITATIONS` — xem `UNRESOLVED.md`.
