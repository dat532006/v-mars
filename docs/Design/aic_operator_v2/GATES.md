# GATES — post-cleanup, vòng review 2

Nguyên tắc: **mọi thứ chặn được bài nộp là một đèn có tên; nút hành động tắt khi còn đèn đỏ; mỗi đèn
nói ra con số của nó.** Và: **frontend không phán quyết cuối** — `/api/aic/export` là authority; gate
trên UI để không mất thời gian, không để thay thế server.

Thêm nguyên tắc của vòng này: **không có fallback nào được tạo đèn xanh.** Khi không biết, chặn.

## Gate cấp query — thứ tự đúng bằng `exportBlockedReason`

| # | Đèn | Đạt khi | Chữ khi chặn (nguồn) |
|---|---|---|---|
| 1 | Có slot để nộp | `exportableCount > 0` | "nothing to export — run Search first" |
| 2 | Có search identity | `owner !== null` | "this list has no search identity — run Search again" |
| 3 | Owner khớp query đang mở | `ownerMatches(owner, queryId, queryType)` | "the reviewed list belongs to …; the form says …" |
| 4 | Không search drift | `SearchIdentity` == tham số đã dùng | "the query changed after this search — run Search again" |
| 5 | Collision | `collisionBlockedReason === ""` | "N slot(s) answer with a frame another rank already answers with (M unresolved group(s))…" / "…resolved by excluding a row…" |
| 6 | Q&A | xem bảng dưới | "Q&A needs a non-empty answer — an empty answer scores 0" |
| 7 | Manifest | `manifestBlockedReason === ""` | "coverage must be measured against … — this is …" |

Giữ thứ tự này: slot phí là thuộc tính **của danh sách**, phải báo trước mọi thứ về đáp án/manifest
(thuộc tính **của bài nộp quanh nó**).

## Gate mới cấp query

| Đèn | Đạt khi | Chặn gì |
|---|---|---|
| **Không degraded** | `degraded === false` | LOCK bình thường (không phải export) — fail-closed, U1 **đã chốt**: degraded không vào official flow |
| **mapped-only** | `config.round_policy.mapped_only` bật ⇒ không slot nào có `approvalSource === "decoded_manual"` | vào pack. Hiện **ngay** trên dòng và trong gate strip, không đợi provenance. Cờ đến từ **backend config**, không hard-code ở frontend (U2 đã chốt) |
| **Profile chuẩn** | ranking không mang badge `NON-STANDARD` | vào pack official |
| **HUMAN_REVIEW_CONFIRMED** | người duyệt đã bấm "Đánh dấu REVIEWED" | chuyển `REVIEWED` → chặn vào pack. **Không** đòi `HUMAN_TOUCHED`: một KIS đúng sẵn không phải tạo mutation giả để được duyệt |

## Gate theo loại câu

| Loại | Đèn | Đạt khi | Ghi chú |
|---|---|---|---|
| Q&A | answer không rỗng, ≤100 ký tự | `answers[owner.queryId]` | dùng **owner's query id** |
| Q&A | **confirmed cho identity của rank 1** | `c.videoId === rank1.video_id && c.frameId === exportFrameId(rank1) && c.answer === answer` | identity là **cặp** `(video_id, frame_id)`; chỉ so `frame_id` là lỗi — hai video khác nhau vẫn có frame 3010 |
| Q&A | snapshot khớp | `c.snapshotId === owner.snapshotId` | Discard lock ⇒ confirmation mất hiệu lực |
| TRAKE | tuple đủ `n_events` | mọi slot: `frame_ids.length === n_events` | **error** của validator, không phải warning |
| TRAKE | thứ tự thời gian | `pts_time` tăng theo E1→En | |
| TRAKE | (không áp dụng) collision | — | vì `query.type === "trake"`, **không** vì `frame_ids.length`. Đúng cả khi `n_events = 1` |

## Gate cấp Round (màn Submission)

| Đèn | Đạt khi | Nguồn |
|---|---|---|
| **Manifest authority** | `GET /api/aic/config` trả về được | config. **Fail ⇒ `MANIFEST AUTHORITY UNKNOWN` ⇒ Freeze/Pack BLOCKED.** Giá trị compiled-in (`OFFICIAL_MANIFEST`) chỉ hiện dưới dạng diagnostic, không bao giờ làm đèn official xanh. Cùng lúc: `round_policy` không đọc được ⇒ decoded action disabled |
| **Round policy** | `config.round_policy.mapped_only` đọc được | config. Không xác định ⇒ fail closed cả hai phía: chặn decoded **và** chặn official pack |
| **Reviewed sha** | `freeze` đã chạy và `pack` nhận đúng `reviewed_sha256` của nó | server. Sha do **server** tính (U3), browser không tính sha |
| Manifest official | `normalisePath(manifestPath) === normalisePath(config.official_manifest)` | xác nhận lại bằng `manifest_is_official` |
| Coverage | pack phủ đủ `config.expected_queries` | kiểm trước khi gọi server; `coverage_ok` xác nhận |
| Debug export | `debugExport === false` | tắt mặc định, **không nhớ** giữa các lần |
| Không NON-STANDARD | không query nào trong pack mang badge đó | workspace |
| Validator | `validator_valid` | server |
| Profile nội bộ | `ranked_valid` | server |
| Upload readiness | `upload_ready` | **field duy nhất được phép hành động** |

## Trình bày

- Bộ đếm `n / m` chỉ đếm đèn **áp dụng** cho câu này (chip không-áp-dụng không tính).
- Hàng 2 của gate strip ghép **mọi** lý do đang chặn thành một câu + nút sửa được ngay.
- Nút bị chặn: `disabled` + `opacity: 0.45` + `cursor: not-allowed` + `title` = số đèn chưa đạt.
  Không bao giờ để nút sáng rồi mới báo lỗi.
- Chip đạt: surface + `--color-neutral-300`. Chip chặn: accent 16% + viền accent + `--color-accent-200`.
  Chip không-áp-dụng: surface + `--color-neutral-400` + icon info.
- `UNKNOWN` **không** được vẽ như `đạt`: dùng chip chặn kèm chữ "authority unknown".
