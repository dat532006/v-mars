# SCREENS — 3a…3h, từng mục và công dụng

Mỗi mục ghi: **là gì → để làm gì → có chặn hay không**. Khung 1440×900.
Shell chung (rail 56 · header 56 · gate strip 2×44 · meta 36 · nội dung · footer 40) mô tả ở
`README.md §4` và giữ đúng như 1c.

---

## 3a — Round Workspace

**Mục đích:** đưa đề bài BTC vào workspace và chọn query để làm.

- **Chip authority** (header) — "workspace: server authority · cache cục bộ". Nói ra rằng sự thật
  nằm ở workspace, không ở trình duyệt.
- **Thẻ "Dán đề bài BTC" (primary)** — Query ID · segmented KIS/Q&A/TRAKE · **BTC source** (textarea
  paste) · **Search VI** · **Search EN** (tuỳ chọn) · nút Search.
  - `BTC source` = nguyên văn, **immutable sau khi lưu**, và là thứ luôn hiển thị trong Review.
  - `Search VI/EN` = text dùng cho retrieval, **sửa được tới trước Machine LOCK**.
  *Công dụng:* workflow thật của đêm thi là copy đề rồi paste. Không ai phải tạo file để dùng UI.
- **Import `.txt` (P0 từ 21/8/2026)** — nhận nhiều file; tên file quyết định
  `query-p1-2-kis.txt` → `query_id = p1-2`, `type = kis`. Không hard-code `p1`. Nội dung:
  - **KIS**: mô tả tiếng Việt, giữ nguyên văn.
  - **Q&A**: câu hỏi tiếng Việt, giữ nguyên văn.
  - **TRAKE**: các dòng `E1: …` … `En: …`; **`n_events` = số dòng E**, không giả định 4.

  *Đổi so với bản design gốc:* mục này từng được xếp là "tiện ích tuỳ chọn". Product decision
  của phiên implementation nâng nó lên **P0** — đêm thi BTC phát đề dưới dạng file, và bắt
  operator copy tay 24 câu là tự tạo lỗi. Vẫn giữ nguyên tinh thần của finding gốc: import
  **không** phải dependency để Search, và Copy/Paste vẫn chạy được một mình.

  **Preview trước khi commit** — bảng `File · Query · Type · Events · Status`. File hỏng hiện
  lỗi có tên (`INVALID_FILENAME` · `UNKNOWN_QUERY_TYPE` · `EMPTY_QUERY` · `MALFORMED_TRAKE` ·
  `ENCODING_ERROR` · `DUPLICATE_QUERY`), **không** bỏ im lặng. Nhập một phần là hành động
  explicit: "Import 7 file hợp lệ, để lại 1 lỗi".
- **Thanh trạng thái round** — các con số của `STATES.md` + `coverage pack n/total`, trong đó
  **"locked, chưa ai xem"** là một chip riêng có viền accent.
  *Công dụng:* trả lời "query nào đã có machine result mà chưa ai review".
- **Danh sách query** (420px) — Query · Loại · State + badge (kèm chi tiết ngắn: "LOCKED chưa ai
  xem", "3 nhóm trùng", "Q&A_STALE", "0/3 arm"). Query trong manifest nhưng **chưa dán đề bài** hiển
  thị mờ. *Công dụng:* nói ra khoảng trống giữa manifest và cái đang có trong workspace.
- **Retrieval profile** — thẻ read-only: `arm1 ✓ arm2 ✓ arm3 ✓ · RRF k 3 · top 100 · live NMT off`,
  badge `Round 1 Baseline · khoá`, và nút `Advanced / Debug…`.
  *Công dụng:* official mode không được để ai vô tình đổi baseline retrieval. Ranking chạy bằng
  profile khác mang badge `NON-STANDARD` ở mọi màn và trong ledger, và không vào được pack official.
  Ô English vẫn giữ luật `englishToSend`: English máy dịch cho một tiếng Việt **đã khác** thì bị bỏ
  khi gửi — UI nói rõ khi xảy ra.
- **Nút Search** — chỉ bật khi query chưa LOCK.
- **Dải lifecycle** ở đáy cột phải — 8 state + hàng badge (`LOCKED`, `HUMAN_TOUCHED`,
  `NON-STANDARD`) với câu "LOCK không đưa query ra khỏi hàng cần người duyệt".

---

## 3b — MACHINE_RESULT / _DEGRADED → Machine LOCK

**Mục đích:** xem retrieval nói gì, rồi **đóng băng** nó thành `machine` trước khi con người chạm vào.
Và: chặn việc đóng băng một ranking degraded.

- **Arm status strip** — mỗi arm: chấm trạng thái, tên, số slot, `elapsed_ms`, vector lang. Arm lỗi
  hiện chip chặn kèm `error` thật. Chip **DEGRADED** khi `degraded === true`, ghi rõ "fused từ 2/3 arm".
  *Công dụng:* một ranking degraded nhìn giống ranking đủ; đây là chỗ duy nhất nói khác.
- **Thẻ trạng thái** —
  - `MACHINE_RESULT` (đủ arm): nút chính **Machine LOCK · N slot**.
  - `MACHINE_RESULT_DEGRADED`: chip **LOCK BỊ CHẶN**, câu giải thích fail-closed, nút chính là
    **Search lại**, cộng **Debug LOCK…** làm escape hatch có nhãn (ranking sẽ mang badge
    `NON-STANDARD` + `DEGRADED`).
  *Công dụng:* một ranking thiếu arm mà được LOCK sẽ đi tiếp cả đêm mà không ai biết. Đây là chỗ
  duy nhất chặn được nó. Policy nằm ở round, không rải trong UI (xem `UNRESOLVED.md` U1).
- **Bảng machine-only** — Rank · Ảnh · Video/frame · Giờ · Score · Tiêu đề · **Arms** (`arm_ranks`
  dạng `arm1#0 arm2#3`). **Không có** cột M/S/A, không nút approve, không group id.
  *Công dụng:* tách rõ "đọc kết quả máy" khỏi "ra quyết định". Trước LOCK không có gì để ghi ledger.
- Dòng cuối bảng: "ảnh keyframe 97/100 — 3 slot chỉ có `keyframe_path` trong kho BTC".

---

## 3c — Review KIS sau LOCK (state `NEEDS_REVIEW`, badge `LOCKED`)

**Mục đích:** màn chính. Sửa thứ tự, chọn frame nộp, thấy vì sao chưa vào pack được.

- **Badge `LOCKED` + chip state `NEEDS_REVIEW` + chip `mapped-only` + Discard lock** (header).
  `LOCKED` là **property**, không phải state: query vẫn nằm trong hàng "cần người duyệt" cho tới khi
  có người thực sự xem (`HUMAN_TOUCHED`) và bấm "Đánh dấu REVIEWED". Ô truy vấn không còn là input:
  header hiển thị BTC source (một dòng, ellipsis).
- **Gate strip** — thứ tự **đúng bằng** `exportBlockedReason`: (1) có slot để nộp → (2) có owner →
  (3) owner khớp form → (4) không search drift → (5) collision → (6) Q&A → (7) manifest.
  Xem `GATES.md`.
- **Meta strip** — 100 slot · số người sắp lại · `approvalCounts`: **approved 21 (original 12 ·
  centring 6 · group 2 · decoded 1)** và **suggested 16 · mismatched 0**.
  *Công dụng:* `mismatched` là số suggestion bị **bỏ qua vì không khớp machine frame** — nó phải
  hiển thị, vì nó nói "report này thuộc một ranking khác".
- **Cột M / S / A** — ba token, không phải ba dãy số: `M 2986` (`--color-neutral-500`),
  `S 3010` (`--color-accent-300`), `A 3010` (`--color-accent-100`); `—` khi trống, kèm nhãn
  `decoded` nếu `approvalSource === "decoded_manual"`. Mỗi token có `title` giải thích vai.
  *Công dụng:* nhìn một dòng biết engine nói gì, centring đề nghị gì, người chọn gì.
- **Cột Nhóm** — `G001` + nhãn vai `STAYER` (tooltip: "identity đang nộp vẫn bằng machine identity
  của chính nó — không phụ thuộc vị trí rank") hoặc `MOVER`. Không có Auto Fix.
- **Ô rank là input** ở dòng đang chọn: gõ số + Enter = chuyển tới rank bất kỳ; tay cầm kéo cho chuột.
- **Drawer** (mở dưới dòng): ảnh lớn 320×180 + nhãn `A 3010 · shot 38 · n=62`; dải frame ứng viên
  đánh dấu `M` / `A` / `decoded`; và **bốn hành động approval khớp 1-1 với code**:
  - "Engine đúng (M …)" → `approveOriginal` → `original`
  - "Nhận centring (S …)" → `approveSuggested` → `center_suggestion`
  - "Lấy identity của rank N" → `approveGroupFrame` → `group_reassignment`
  - chọn frame trong filmstrip → `setSlotFrame`/`pickFrame` → `decoded_manual`
  - "Rút approval" → `unapprove` (machine frame quay lại **cùng metadata của nó**)
  - ô **Lý do** → ghi ledger.
- **mapped-only** — khi `round.mappedOnly`: nút "Giải mã ±2s" **disabled** kèm lý do; ô
  `decoded` trong dải frame hiện mờ + nhãn "chặn"; slot đang giữ `decoded_manual` có nhãn
  `decoded · chặn` trên dòng **và** một chip chặn trong gate strip.
  *Công dụng:* người duyệt biết ngay hành động đó bị policy cấm, thay vì phát hiện ở provenance gate
  cuối buổi.
- **F8 — ảnh:** thumbnail đúng 16:9 (`aspect-ratio`, `object-fit: cover`), ba mức qua slider
  (64×36 / 92×52 / 128×72) và **không đổi số cột**; drawer là chỗ xem ảnh lớn. Không bắt operator
  zoom trình duyệt; không crop mất giữa khung.

---

## 3d — Q&A

**Mục đích:** đáp án là một phần của bài nộp, và nó gắn với **identity `(video_id, frame_id)` của
rank 1**, không phải với một con số `frame_id` trơ.

- **Câu hỏi nguyên văn** + thẻ **Frame rank 1 hiện tại** (ảnh 96×54 + `identity L30_V017 / 3010`)
  đặt cạnh nhau. *Công dụng:* người gõ đáp án nhìn thấy đúng identity mà đáp án sẽ đi kèm.
- **Ô đáp án** `maxlength=100` + bộ đếm + nút **"Xác nhận cho L30_V017 / 3010"**.
  Lưu `{ answer, video_id, frame_id, snapshot_id, confirmed_at }` trong workspace, khoá theo `query_id`.
- **Băng `Q&A_STALE`** — ví dụ trong prototype là ca khó: confirmation cho `L21_V004 / 3010`,
  rank 1 hiện là `L30_V017 / 3010` — **cùng frame_id, khác video** ⇒ vẫn STALE. Băng nói đủ hai
  identity, hai mốc giờ và lý do. Đây là **gate**, không phải toast.
  STALE cũng xảy ra khi answer đổi hoặc snapshot đổi (Discard lock).
- **Cột "Đáp án nộp kèm"** — dòng rank 1 hiện đáp án thật, các dòng sau ghi "cùng đáp án".
  *Công dụng:* nói ra sự thật là mọi slot mang cùng một đáp án, mà không lặp 100 lần.

---

## 3e — TRAKE

**Mục đích:** tuple là first-class; CLI **không** phải fallback.

- **Chip `n_events = 5`** ở header + danh sách E1…En đọc từ file. Prototype dùng 5 để chứng minh
  không hard-code 4.
- **Bảng riêng**: Rank · Video · **Tuple** · Trạng thái. Ô tuple là n chip
  `E{i} + frame id (+ giờ ở dòng đang chọn)`; chip thiếu hiện viền accent + "chọn frame".
- **Khối kiểm tuple**: đủ n/n · thiếu (liệt kê rank + event) · thứ tự `pts_time` tăng dần, kèm câu
  "số frame ≠ `n_events` là **error**, không phải warning".
- **Drawer**: n ô ảnh 150×84 theo thứ tự event; bấm ô nào sửa event đó
  (`setSlotFrame(index, frameId, eventIndex)`); các event khác không đổi; ô lý do ghi ledger.
- **Gate**: chip "gate trùng frame **KHÔNG áp dụng**: `type === "trake"` — identity là cả tuple, kể
  cả khi `n_events = 1`" (chip không-áp-dụng, không tính vào bộ đếm). Rail Collisions mờ với `title`.
  *Công dụng:* phân loại phải theo **domain** (`query.type`), không theo shortcut
  `frame_ids.length > 1` mà code đang dùng — nếu không, một TRAKE 1 event sẽ rơi vào domain của KIS.

---

## 3f — Collision

**Mục đích:** giải nhóm rank trùng identity. Giữ toàn bộ tinh thần 1c.

- **Header đếm**: `4 slot phí` · `3 nhóm` (hai số **tách biệt**) + "Nhóm chưa giải tiếp theo (n)".
- **Danh sách nhóm** (290px): lọc Chưa giải / Đã giải; mỗi dòng `Gxxx`, "3 rank · 1 / 2 / 12",
  số slot phí. Nhóm đã giải mờ + dấu ✓ (`resolved` tính lại từ identity hiện tại, không phải
  "đã bấm nút").
- **Panel nhóm**: ba thẻ member cạnh nhau — ảnh 16:9, `M / S / A`, và hành động của **chính** member
  đó. Thẻ **STAYER** có viền `--color-accent-700` + chip STAYER + câu giải thích derive theo
  identity: identity đang nộp vẫn bằng **machine identity của chính member đó**; reorder rank không
  đổi nhãn. Member còn lại mang badge **MOVER**. Nhóm có 0 hoặc >1 STAYER thì hiện đúng như vậy.
- **Hành động**: "Giữ identity ở đây" · "Về M …" · "Lấy 2986" (`approveGroupFrame` — lấy frame mà
  member khác đã rời) · "Rút approval → M …" · "Chọn frame khác…".
- **Băng cảnh báo**: loại member **không** phải cách giải — `collisionBlockedReason` chặn riêng
  trường hợp đó. **Không có Auto Fix All** (đo thực tế: rule tự động chỉ hạ 44 → 24).
- **Ghi quyết định & sang nhóm sau** — một hành động, cả nhóm, có lý do.

---

## 3g — Round Overview

**Mục đích:** trả lời "tối nay còn phải làm gì" cho cả round, số query **động**.

- **Chip `expected_queries 30`** — từ `GET /api/aic/config`. Không hard-code 81 ở bất kỳ đâu.
- **12 thẻ chỉ số**: Total · Not searched · Searching · Search failed · **Locked · chưa ai xem** ·
  Needs review · Reviewed · Ready · **Unresolved collisions** · **Q&A missing/stale** ·
  **TRAKE invalid** · **Coverage n/total**. Các thẻ là việc phải làm có viền accent.
  *Công dụng:* "Locked · chưa ai xem" là câu trả lời cho "query nào đã có machine result nhưng con
  người chưa review" — nó **không** được trộn vào Reviewed.
- **Bản đồ query** — grid theo `expected_queries` (prototype: 15 cột × 2 hàng cho 30 câu; công thức:
  chọn số cột sao cho ô ≥ 36px). Bấm ô = mở query.
- **Bảng câu còn việc** — Query · Loại · State · Collision · Q&A/TRAKE · Trong pack · Người · nút Mở.
  Ô Collision ghi "không áp dụng" cho TRAKE. Query `SEARCH_FAILED` có nút **Search lại** ngay tại dòng.

---

## 3h — Submission, Pack & Decision Ledger

**Mục đích:** UI **trình bày** và **kích hoạt** phán quyết của backend. Không nhân bản logic
official / provenance / validator ở frontend.

- **Pack** — bảng Query · Loại · Slot · Duyệt lúc (+ ai, "(nhập vào)" cho query của người khác) ·
  nút Bỏ; thanh coverage; băng **xung đột** khi hai người cùng duyệt một câu (không ghi đè im lặng);
  hai nút Chia sẻ / Nhập pack.
- **Manifest & đóng gói** — ô manifest + dòng "authority từ `/api/aic/config` · official · N query ·
  `sha …`", cộng một thẻ diagnostic nói rõ: **config fail ⇒ `MANIFEST AUTHORITY UNKNOWN` ⇒
  Freeze/Pack bị chặn**, giá trị compiled-in chỉ để chẩn đoán và không bao giờ làm đèn official xanh;
  checkbox `require complete coverage`; checkbox `debug export` (không bao giờ nhớ giữa các lần);
  nút **Freeze + Pack + Validate** disabled kèm **danh sách lý do đầy đủ**.
- **Sáu thẻ kết quả** — đọc thẳng từ `AicExportResponse`:
  1. **Manifest identity**: đường dẫn · `manifest_sha256` · `manifest_is_official` · `expected_queries` · số câu trong pack.
  2. **Coverage**: `coverage_ok` · `missing_queries` (số + vài id đầu).
  3. **Artifact**: `files` · `total_rows` · `zip_sha256` · `debug_export`.
  4. **Validator BTC**: `validator_valid` · số `validator_errors` / `validator_warnings` + ví dụ.
  5. **Profile nội bộ**: `ranked_valid` · `ranked_errors` (kèm `row` + `field`, và đường dẫn tới màn sửa).
  6. **Provenance**: sha bản đã duyệt · số query có `snapshot_id` khớp · số slot có `picked_frame_ids`.
  Chip **NOT UPLOAD-READY / UPLOAD-READY** lấy đúng `upload_ready` — **field duy nhất được phép hành động**.
- **Decision Ledger** — Giờ · Query · Rank · Thay đổi · Nguồn · Lý do. Ghi: `MACHINE_LOCKED`,
  approval (4 nguồn), collision resolution, đổi rank, exclude, Q&A confirm/stale, đổi event TRAKE,
  freeze, pack add. Xuất `.csv`.
  *Công dụng:* đường CLI có ledger; nếu UI không có thì hậu kiểm mù.
