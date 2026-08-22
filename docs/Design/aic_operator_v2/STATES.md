# STATES — lifecycle của một query

State là **suy ra**, không lưu rời rạc, và được suy ra **trong workspace phía server** (authority).
localStorage chỉ cache lại để UI vẽ nhanh và để cứu hộ sau khi refresh.

Một hàm `queryState(query, ranking, approvals, collision, answers, pack, round)` → `{ state, badges }`.
Mọi màn đọc lại kết quả đó; không màn nào tự đếm.

## State (8)

| State | Điều kiện | UI |
|---|---|---|
| `NOT_SEARCHED` | có query (đã paste/imported), chưa có ranking | rail Review mờ; Search bật |
| `SEARCHING` | request `/search` của **query này** đang bay | spinner trên dòng query; Search disabled cho query đó; app không khoá |
| `SEARCH_FAILED` | request lỗi, **hoặc** không arm nào `ok`, **hoặc** `results.length === 0` | chip chặn + lý do arm; nút "Search lại" |
| `MACHINE_RESULT` | có results, `degraded === false`, chưa LOCK | bảng machine-only; CTA `Machine LOCK` |
| `MACHINE_RESULT_DEGRADED` | có results, `degraded === true` (≥1 arm fail nhưng vẫn fused) | arm fail hiện rõ; **LOCK bị chặn**; nút chính là "Search lại"; `Debug LOCK` là escape hatch |
| `NEEDS_REVIEW` | đã LOCK và (chưa `HUMAN_REVIEW_CONFIRMED` **hoặc** còn việc: nhóm va chạm chưa giải, Q&A thiếu/stale, TRAKE invalid, slot decoded trong round mapped-only) | review layer bật; gate strip có chip chặn; "+ Thêm vào pack" disabled |
| `REVIEWED` | đã LOCK, hết việc, **và** `HUMAN_REVIEW_CONFIRMED` | vào pack được |
| `READY` | `REVIEWED` và query có mặt trong pack | chấm `--color-accent-400` |

**Một KIS sạch vừa LOCK vẫn là `NEEDS_REVIEW`** cho tới khi có người thực sự xem. Đây là lý do
`MACHINE_LOCKED` **không** còn là state.

## Property (badge — trực giao với state)

| Badge | Nghĩa | Dùng ở đâu |
|---|---|---|
| `LOCKED` | `slots.every(s => s.machine != null)` — machine frames đã đóng băng, Search bị khoá | header, dòng query, Overview |
| `HUMAN_TOUCHED` | đã có ít nhất một **mutation** người trên query này (approval / reorder / exclude / answer / TRAKE event) | phân biệt "locked chưa ai xem" với "đang duyệt" |
| `HUMAN_REVIEW_CONFIRMED` | người duyệt **bấm "Đánh dấu REVIEWED"** | điều kiện của `REVIEWED` |
| `NON-STANDARD` | ranking sinh từ retrieval profile khác baseline, **hoặc** LOCK qua `Debug LOCK` trên ranking degraded | mọi màn + ledger; chặn vào pack official |
| `DEGRADED` | ranking gốc là degraded (giữ cả sau khi LOCK bằng Debug) | header, provenance, ledger |

## Chuyển trạng thái

```
NOT_SEARCHED ──Search──▶ SEARCHING ─┬─ ok, đủ arm ──▶ MACHINE_RESULT ──LOCK──▶ NEEDS_REVIEW
                                    ├─ ok, thiếu arm ▶ MACHINE_RESULT_DEGRADED ──Search lại──▶ SEARCHING
                                    │                                 └─Debug LOCK─▶ NEEDS_REVIEW +NON-STANDARD
                                    └─ lỗi / 0 kết quả ▶ SEARCH_FAILED ──Search lại──▶ SEARCHING

NEEDS_REVIEW ──hết việc + đánh dấu──▶ REVIEWED ──+pack──▶ READY
NEEDS_REVIEW ◀──phát sinh việc mới (approval tạo va chạm, rank 1 đổi ⇒ Q&A_STALE)── REVIEWED / READY
bất kỳ trạng thái đã LOCK ──Discard lock──▶ NOT_SEARCHED
```

## Luật

1. **Không rerun âm thầm.** Từ lúc `LOCKED`, Search disabled với `title`: "query đã LOCK —
   Discard lock để search lại". Không tự re-search khi đổi bất kỳ tham số nào.
2. **Discard lock là phá huỷ, phải xác nhận:** bỏ `machine`, mọi `approvedFrameId`,
   `centerSuggestedFrameId`, group id, Q&A confirmation của query. Ghi ledger `kind: "lock"`,
   `to: "discarded"`.
3. **Degraded fail-closed.** `MACHINE_RESULT_DEGRADED` không LOCK được ở normal mode. Nếu team
   quyết định khác (xem `UNRESOLVED.md` U1) thì đổi ở một chỗ: policy của round.
4. **Regression về NEEDS_REVIEW là hợp lệ.** `REVIEWED`/`READY` không phải trạng thái vĩnh viễn:
   một approval mới tạo va chạm, hoặc rank 1 đổi identity làm Q&A stale, đưa query trở lại.
5. **Response đến muộn** không ghi lên query đang mở (giữ `searchSeq`).
6. `SEARCHING` là state của **một query**, không phải của app.
7. **Search text vs BTC source.** BTC source immutable sau khi lưu. Search text sửa được **tới
   trước LOCK**; sửa sau LOCK là không cho phép (phải Discard lock).
8. **`HUMAN_TOUCHED` ≠ `HUMAN_REVIEW_CONFIRMED`** (chốt 21/8/2026). Một KIS mà máy trả đúng
   hoàn toàn **không cần** mutation giả để chứng minh đã được duyệt: người duyệt chỉ cần bấm
   "Đánh dấu REVIEWED". `HUMAN_TOUCHED` là *có ai đó đã sửa gì đó*; `HUMAN_REVIEW_CONFIRMED` là
   *có ai đó đã nói "tôi đã xem và đồng ý"*. Điều kiện của `REVIEWED` là cái thứ hai.
   Ép người duyệt phải approve một dòng chỉ để mở khoá `REVIEWED` là dạy họ bấm bừa.
9. **Mutation sau khi confirm làm mất hiệu lực confirm** nếu nó làm đỏ một gate:
   `REVIEWED`/`READY` → `NEEDS_REVIEW`, và `HUMAN_REVIEW_CONFIRMED` bị xoá — phải xác nhận lại.
