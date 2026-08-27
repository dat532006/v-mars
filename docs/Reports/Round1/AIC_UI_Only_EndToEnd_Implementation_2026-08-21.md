# AIC UI-ONLY OPERATOR CONSOLE — Báo cáo nghiệm thu triển khai

**Ngày:** 2026-08-21 · **Nhánh:** `Cuong/aic-prelim-r1` · **Người thực hiện:** phiên triển khai cuối trước vòng thi
**Tag lùi:** `backup/pre-uionly-2026-08-21` → `e67c655`

---

## 1. Kết luận (đọc trước)

| Câu hỏi | Trả lời |
|---|---|
| **Verdict triển khai** | **UI-ONLY REHEARSAL READY** |
| **BTC-OFFICIAL READY** | **CHƯA** — xem §14 |
| Người vận hành đi hết vòng bằng UI, không cần CLI? | **Được**, đã đi thật trong trình duyệt: nhập đề → search → LOCK → duyệt → Q&A → TRAKE → freeze → pack → **ZIP `upload_ready: true`** |
| Có đường nào cho kết quả xanh giả không? | **Không tìm thấy.** Mọi cổng đều tính lại phía server; UI không tự khẳng định điều gì |
| Có mất dữ liệu khi reload / xoá localStorage / restart backend? | **Không.** 3 lần diễn tập, không mất gì (§11) |

**Điều quan trọng nhất trong báo cáo này:** phiên diễn tập tìm ra **8 lỗi thật** (§10), trong
đó **một lỗi làm hỏng điểm TRAKE** đã tồn tại từ trước phiên này (§10.1). Không lỗi nào lộ ra
từ việc đọc code hay chạy test — cả tám chỉ xuất hiện khi ngồi bấm thật trong trình duyệt.

---

## 2. Phạm vi đã làm

| Phase | Nội dung | Trạng thái |
|---|---|---|
| 0 | Preflight, tag lùi, gate nền | ✅ |
| 1 | Hợp đồng patch | ✅ |
| A | Round Workspace bền vững (server/đĩa là authority) | ✅ `cbe56fa` |
| B | Nhập đề bài (Copy/Paste **và** Import `.txt`) + Search + Machine LOCK | ✅ `296466a` |
| C | Màn Review 1c (bảng dày, M/S/A, drawer, cỡ ảnh) | ✅ `296466a` |
| D1 | Q&A ràng buộc vĩnh viễn theo identity | ✅ `296466a` |
| D2 | TRAKE editor (`n_events` động) | ✅ `296466a` |
| E | Overview + Decision Ledger | ✅ `296466a` |
| F0–F3 | Config contract, Freeze, Pack, Validate | ✅ `296466a` + `d6b07dc` |
| G | Restart / Recovery | ✅ đã diễn tập (§11) |
| H | E2E UI-only trong trình duyệt thật | ✅ đã chạy (§9) |

**Commit trong phiên** (không push, không merge, không rewrite history):

```
c639fbb  fix(aic): the freeze was born one revision stale
259b6de  docs(aic): báo cáo nghiệm thu UI-only end-to-end 21/8
d6b07dc  fix(aic): six gaps the first UI-only rehearsal walked into
296466a  feat(aic): UI-only operator console — intake, review, collision, pack
cbe56fa  feat(aic): persistent Round Workspace as the review authority
```

Tổng cộng so với `e67c655`: **49 file thay đổi, +14.027 / −2.449 dòng**.

---

## 3. Kiến trúc: ai là authority

```
Trình duyệt                         Server (runs/workspaces/<id>/)
──────────                          ─────────────────────────────
reviewFrame.ts   ─┐                 workspace.json   ← authority duy nhất
collision.ts      ├─ tính mutation  ledger.jsonl     ← append-only
framePick.ts     ─┘   (hàm thuần)   freeze/reviewed_ranked.csv
        │                                   ▲
        └── PUT /review ────────────────────┤ save_review() từ chối mọi
                                            │ thay đổi lên `machine`
localStorage: CHỈ 3 thứ                     │
  · workspace đang mở (preference)          └── query_blockers() / query_state()
  · tên người vận hành                          tính lại toàn bộ cổng
  · cache phòng mất mạng (ghi SAU khi server đã nhận)
```

**Luật:** trình duyệt là **trình soạn thảo**, server là **authority**. Mọi mutation được tính
trong trình duyệt bằng đúng các module thuần đã có, gửi lên server, và **cái server trả về ghi
đè toàn bộ state local**. Không có sự thật nào chỉ tồn tại trong tab.

Ba hệ quả đã kiểm chứng bằng test:

1. **`machine` là bất biến** — `save_review()` so từng slot với bản ghi máy đã lưu; một slot
   khai frame mà engine không hề trả về thì **cả lệnh lock bị từ chối**
   (`test_lock_is_refused_when_a_slot_claims_a_frame_the_engine_never_returned`).
2. **`loadMachineSlots` đã có call site thật** (`useWorkspace.lock`) — đường nối mà đợt cleanup
   cố ý để lại nay đã được đấu, **và** server vẫn xác minh lại, nên đấu nối không đồng nghĩa
   với tin lời trình duyệt.
3. **Optimistic concurrency**: mọi lệnh ghi mang `revision`; hai tab trên cùng một round thì
   tab ghi sau bị từ chối bằng 409 kèm số revision, không ghi đè im lặng.

---

## 4. Sáu chính sách đã chốt — bằng chứng runtime

### 4.1 Degraded — không có degradation im lặng

Chạy thật với `query-p1-2-kis` chỉ có tiếng Việt (profile tắt NMT):

```
arm1  no English text available (type query_en, or enable NMT)
arm2  no English text available (type query_en, or enable NMT)
arm3  100 slot · 1261 ms
DEGRADED — fused từ 1/3 arm
```

Màn hình chuyển sang: **`MACHINE_RESULT_DEGRADED`**, chip **`LOCK BỊ CHẶN`**, hành động chính
đổi thành **“Search lại”**, lối thoát là **“Debug LOCK…”** có tooltip nói rõ hậu quả
(*NON-STANDARD + DEGRADED vĩnh viễn, không bao giờ vào pack official*).

Sau khi gõ tiếng Anh và Search lại: `arm1 100 slot · 273 ms`, `arm2 100 slot · 1066 ms`,
`degraded: false`, nút **“Machine LOCK · 100 slot”** xuất hiện. Không có bước nào tự đổi
retrieval profile để “cứu” kết quả.

### 4.2 mapped-only — backend là authority

`GET /api/aic/config` (chụp thật trong phiên):

```json
{"official_manifest":"runs/e2e_uionly_21_8/manifest.jsonl","expected_queries":3,
 "official_manifest_sha256_pin":"2e84255aebabecf4d40136c9a814d4f9c75e5444e7cbefffe53394533ad6784e",
 "round_policy":{"mapped_only":true,"btc_query_files":"runs/e2e_uionly_21_8/btc_pkg"},
 "retrieval_profile":{"name":"Round 1 Baseline","arms":["arm1","arm2","arm3"],"k":3,"top":100,"allow_nmt":false}}
```

Trong drawer, nút **“Giải mã ±2s”** bị tắt kèm lý do đúng nguyên văn từ chính sách:
*“this round is mapped-only: only BTC keyframes may be submitted”*. Frontend **không** có
hằng số nào quyết định việc này. Khi không đọc được policy (`policy_readable: false`),
`mappedOnly` là `null` → hành động decoded bị tắt **và** Freeze/Pack official bị chặn — `null`
không được diễn giải thành “chắc là false”.

### 4.3 HUMAN_TOUCHED ≠ HUMAN_REVIEW_CONFIRMED

Đã kiểm chứng cả ba nhánh:

| Tình huống | Kết quả thật |
|---|---|
| KIS máy trả đúng, **không sửa gì** | Nút “Đánh dấu REVIEWED” **bật**, bấm được, state → `REVIEWED`, gate 7/7 |
| Sửa rank (đưa rank 3 lên 1) | Badge `HUMAN_TOUCHED` xuất hiện, meta strip “sắp lại 3” |
| Sau khi REVIEWED, mutation làm **đỏ một cổng** | `REVIEWED` → **`NEEDS_REVIEW`**, gate 8/8 → 6/8 |
| Sau khi REVIEWED, mutation **không** làm đỏ cổng nào | Giữ `REVIEWED` (đúng chính sách §4.3) + chip mới **“có thay đổi sau khi duyệt”** |

Chip cuối cùng là bổ sung của phiên này: chính sách nói chỉ cổng đỏ mới mở lại review, nhưng
“đã duyệt lúc X, sửa lúc Y > X” là sự thật mà người vận hành có quyền nhìn thấy.

### 4.4 STAYER/MOVER theo identity, không theo rank

`collisionRoles.ts` so `exportFrameId === machineFrameId` trên **cặp** `(video_id, frame_id)`,
không dùng `rank`/`originalRank`. 10 test trong `__tests__/collisionRoles.test.ts` khoá lại
điều này, gồm cả ca “đảo thứ tự không được đổi nhãn”. **Chưa có bằng chứng runtime** vì vòng
diễn tập không sinh ra va chạm nào (0 nhóm) — xem §14.

### 4.5 Q&A ràng buộc theo cặp identity

Kịch bản chạy thật, đúng ví dụ trong đề bài:

```
Xác nhận:  L30_V072 / 1745      → Q&A confirmed, gate 8/8, state REVIEWED
Đưa rank 4 lên rank 1
Hiện tại:  L21_V018 / 8220
→ Q&A_STALE — rank 1 is now video L21_V018 (confirmed for L30_V072);
              rank 1 is now frame 8220 (confirmed for 1745)
→ gate 8/8 → 6/8 · state REVIEWED → NEEDS_REVIEW
```

Thông báo nêu **cả hai nửa** của cặp. Ràng buộc lưu đủ `answer`, `video_id`, `frame_id`,
`snapshot_id`, `confirmed_at`; đổi bất kỳ cái nào cũng thành STALE.

### 4.6 TRAKE quyết theo `query.type`

* Cổng va chạm hiển thị **“duplicate-frame gate does not apply”** cho TRAKE, lý do ghi rõ là
  theo **type**, và test khoá ca `n_events = 1` (một shortcut `frame_ids.length > 1` sẽ đẩy ca
  này nhầm sang miền KIS).
* `n_events` động: import 24 file BTC thật đọc ra `n_events = 4`; parser hỗ trợ 1/4/5/7 và từ
  chối >12.
* Màn TRAKE hiển thị `n_events = 4` và **“100/100 dòng đủ tuple”**; sai cardinality là
  **error**, không phải warning.

---

## 5. Nhập đề bài: hai đường, cùng một query

### 5.1 Copy/Paste

Query ID · loại (KIS/QA/TRAKE) · **BTC source nguyên văn** (khoá sau khi lưu) · Search VI ·
Search EN · dòng sự kiện TRAKE với `n_events` cập nhật trực tiếp. Phân biệt rõ *đề bài BTC*
(bất biến) và *text đem đi search* (sửa được tới khi LOCK).

### 5.2 Import `.txt` — kết quả trên 24 file BTC thật

```
22 file  sẵn sàng
 1 file  MALFORMED_TRAKE — 'query-p1-18-trake.txt' — labels E1,E2,E2,E4 repeat E2.
         Expected E1…E4 exactly once each; nothing is renumbered automatically.
 1 file  DUPLICATE_QUERY — query-p1-2-kis already exists in this workspace
```

Nút xác nhận ghi đúng chữ: **“Import 22 file hợp lệ, để lại 2 lỗi”** và một nút riêng
**“Ghi đè 1 query đã có”**. Không có silent skip, không có ghi đè ngầm.

> **Lỗi trong gói BTC thật:** `query-p1-18-trake.txt` đánh nhãn `E1, E2, E2, E4`. Parser
> **từ chối theo tên**, không tự đánh số lại — đánh số lại là đoán ý BTC. Đường sửa của người
> vận hành là Copy/Paste, đã đi thật: dán lại với `E1..E4` → round đủ 24/24.

Mã lỗi fail-closed đã cài: `INVALID_EXTENSION`, `INVALID_FILENAME`, `UNKNOWN_QUERY_TYPE`,
`EMPTY_QUERY`, `MALFORMED_TRAKE`, `ENCODING_ERROR`, `TOO_MANY_EVENTS`, `DUPLICATE_QUERY`,
`DUPLICATE_IN_DROP`. 31 test trong `tests/test_aic_query_intake.py`.

---

## 6. Vòng đời và cổng

```
NOT_SEARCHED → MACHINE_RESULT ─┬─→ (LOCK) → NEEDS_REVIEW → REVIEWED → READY
                               └─ MACHINE_RESULT_DEGRADED → LOCK thường bị chặn
```

`LOCKED` là **badge**, không phải state — nó không đưa query ra khỏi hàng chờ người duyệt.

Gate strip 9 đèn, theo đúng thứ tự `exportGate` báo lỗi:
`slots · identity · profile · collision · qa · trake · mapped · manifest · reviewed`.
Đèn **không áp dụng** (`n/a`) bị **loại khỏi mẫu số** — một KIS không bao giờ kẹt ở “6/7” vì
một cổng Q&A nó không thể thoả. 13 test trong `__tests__/queryGates.test.ts`.

---

## 7. Freeze → Pack → Validate

```
Freeze  → runs/workspaces/<id>/freeze/reviewed_ranked.csv  + sha256
Pack    → gửi lại sha đó (đúng lời hứa --expect-ranked-sha256 của CLI)
        → POST /api/aic/export  ← authority cuối: manifest identity, coverage,
                                   2 validator, provenance, upload_ready
```

Server **tính lại toàn bộ cổng** ở cả hai bước. Không có đường nào từ UI bỏ qua `/export`.

---

## 8. Gate kỹ thuật (chạy thật, cuối phiên)

| Gate | Lệnh | Kết quả |
|---|---|---|
| Backend test | `python -m pytest -q` | **1148 passed, 1 skipped, 392 subtests**, exit 0, 160 s |
| Ruff lint | `ruff check backend tests scripts` | **All checks passed!** |
| Ruff format | `ruff format --check backend/ scripts/` | **113 files already formatted** |
| Frontend type | `npx tsc -b --force` | exit **0** |
| Frontend lint | `npx eslint src` | exit **0**, 0 error, 0 warning |
| Frontend test | `npm test` (`node --test`) | **160 pass**, 0 fail |
| Frontend build | `npm run build` | exit **0** |

**PRE-EXISTING (không sửa, khai báo):** `npx prettier --check "src/**/*.{ts,tsx}"` fail trên
**70 file**, gồm cả file đã commit từ lâu (`collision.ts`, `reviewFrame.ts`, `types.ts`,
`utils/time.ts`…). Nguyên nhân: `.prettierrc.json` đặt `printWidth: 80` còn toàn bộ codebase
viết ở ~100. Đây là drift có sẵn của repo; format lại 70 file ngay trước vòng thi là thay đổi
ngoài phạm vi và làm diff không đọc được. Gate CI được ghi trong tài liệu là
`ruff format --check backend/ scripts/`, và gate đó **pass**.

---

## 9. E2E UI-only trong trình duyệt thật

**Môi trường:** backend `uvicorn backend.aic_app:app --port 8010`, cả 3 arm nạp nóng
(“all AIC arms hot”), frontend `vite dev` :5173, đường `/#aic`.

### 9.1 Vòng 24 câu (gói BTC thật)

`ws-20260821-064758-4c338e` — nhập 24 câu (1 dán + 22 import + 1 dán sửa tay), search/LOCK/duyệt
3 câu, dùng để kiểm chứng §4.1–§4.6 và các cổng từ chối.

Freeze bị **từ chối đúng như thiết kế**:

```
freeze refused — 21 query(ies) in this workspace are not in the pack:
query-p1-1-kis, query-p1-10-kis, … | coverage is 3/24 — the official manifest
has 24 queries and every one of them needs an answer
```

### 9.2 Vòng diễn tập 3 câu — đi hết đến ZIP

Vì một pack đủ coverage cần **24 quyết định của con người**, và phiên này chỉ duyệt tay 3 câu,
vòng thứ hai dùng manifest riêng mô tả **đúng 3 câu đó** (`runs/e2e_uionly_21_8/manifest.jsonl`,
sha `2e84255a…`, `AIC_EXPECTED_QUERIES=3`). Đây là **vòng diễn tập**, không phải vòng BTC.

Toàn bộ thao tác làm trong trình duyệt: `ws-20260821-072858-5e8e26`

| Bước | Kết quả |
|---|---|
| Dán 3 đề bài (KIS + QA + TRAKE) | `3 / 3 theo manifest` |
| Gõ Search EN cho KIS và QA | `query_updated` vào ledger |
| Search × 3 | KIS/QA: 3/3 arm ok · TRAKE: **arm2**, 100 tuple |
| Machine LOCK × 3 | `NEEDS_REVIEW`, slot mang `machine` bất biến |
| Q&A: nhập “Suoi Cat”, xác nhận | bound to **L30_V072 / 1745** |
| Đánh dấu REVIEWED × 3 + thêm vào pack | 3 × `READY` |
| Freeze 3 query | `reviewed_sha256 d9aa68fc7b37ad3d…`, 300 dòng |
| Pack + Validate | **UPLOAD-READY** |

**Kết quả pack (đọc từ API, không phải từ màn hình):**

```
upload_ready             True
coverage_ok              True
manifest_is_official     True
manifest_sha256          2e84255aebabecf4d40136c9a814d4f9c75e5444e7cbefffe53394533ad6784e
files                    3          total_rows      300
validator_valid          True       ranked_valid    True
provenance_valid         True       provenance_counts {'mapped': 600, 'decoded': 0, 'synthetic': 0}
missing_queries          []         debug_export    False
zip_path                 runs\ui_export_20260821-073435_ws_8-5e8e26\submission.zip
zip_sha256               1a682eab2f3f5adea8d1d9e948bd205488060e3059bcde32b9a27e688c241a85
```

**Nội dung ZIP (mở lại từ đĩa):**

```
submission/query-p1-2-kis.csv     100 rows | L21_V029,10908
submission/query-p1-15-qa.csv     100 rows | L30_V072,1745,Suoi Cat
submission/query-p1-16-trake.csv  100 rows | L24_V011,1612,5456,14012,14632
sha256: 1a682eab2f3f5adea8d1d9e948bd205488060e3059bcde32b9a27e688c241a85
```

`mapped: 600` = 100 (KIS) + 100 (Q&A) + 400 (TRAKE, 4 frame mỗi dòng). `decoded: 0` đúng với
round mapped-only.

> Tuple TRAKE `L24_V011, 1612, 5456, 14012, 14632` **trùng khớp** với tuple xuất hiện trong
> báo cáo E2E CLI ngày 20/8 — đường UI và đường CLI cho cùng một câu trả lời.

### 9.3 Viewport

| Viewport | rail | header | gate | footer | scroll ngang |
|---|---|---|---|---|---|
| 1366×768 | 56 | 56 | 88 | 40 | **không** |
| 1440×900 | 56 | 56 | 110¹ | 40 | **không** |
| 1920×1080 | 56 | 56 | 88 | 40 | **không** |

¹ dải gate xuống dòng khi chip không đủ chỗ; đây là hành vi mong muốn — thà cao thêm 22px còn
hơn cuộn ngang một dải trạng thái. Bảng 100 dòng, thumbnail 92px (16:9), row 62px.

---

## 10. Lỗi phát hiện trong phiên và cách sửa

### 10.1 🔴 TRAKE chạy sai tower — **lỗi ảnh hưởng điểm, có sẵn từ trước**

**Triệu chứng:** ledger ghi `search query-p1-16-trake → 100 slot(s), 1/1 arm(s) ok` với arm là
**arm1**.

**Nguyên nhân:** `_trake_search` đọc `request.arms[0]`. Profile của vòng là fusion 3 arm
`["arm1","arm2","arm3"]`, nên `[0]` = **arm1** — đúng cái tower mà phép đo đã loại
(mean Final **0.0448** so với **0.0656** của arm2, Plan32 §1.3, không regression trên bất kỳ
biến thể GT hẹp nào). TRAKE **không fusion**: nó chạy đúng một tower, và tower nào là một
quyết định đã đo. Đọc phần tử đầu của một danh sách fusion không phải là chọn tower — đó là lấy
thứ tự chèn dict.

**Ảnh hưởng:** mọi câu TRAKE chạy qua profile của vòng đều đi qua tower thua, **và không có
một chữ nào trên màn hình nói vậy**. Lỗi này có trước phiên này (đường `/search` stateless cũng
vậy); phiên này biến nó thành đường vận hành chính nên phải sửa.

**Sửa:** danh sách chỉ là chỉ thị khi nó nêu **đúng một** arm; mọi trường hợp khác là profile
fusion không áp dụng, và mặc định đã đo được giữ nguyên — **kèm warning** nêu tên tower đã chạy.

**Bằng chứng sau khi sửa (chạy thật):**

```
arms reported: [('arm2', True, 100)]
warnings: ['TRAKE runs one tower, not a fusion: ran arm2 (the measured TRAKE arm)
            rather than the 3-arm profile arm1, arm2, arm3']
```

Test khoá: `test_a_fusion_arm_list_does_not_choose_the_trake_tower`.

### 10.2 🔴 Không có đường vào

Chưa mở workspace nào thì màn chính **trống trơn** và không có nút nào để tạo round — thứ đầu
tiên một người vận hành mới nhìn thấy, và lối ra duy nhất là CLI. Đã thêm màn chọn round
(tạo mới + danh sách round trên server, round hỏng vẫn được liệt kê kèm lỗi) và nút “Round
khác…” khi đã mở một round.

### 10.3 🔴 Không có chỗ gõ tiếng Anh

Hai trong ba arm tìm trên vector tiếng Anh, profile của vòng tắt NMT, mà file `.txt` của BTC
chỉ có tiếng Việt — nên **mọi câu import đều DEGRADED**, và **không có ô nào trong UI để sửa**.
Đã thêm thẻ “Text đem đi search” trước LOCK (VI / EN / dòng sự kiện TRAKE), kèm câu nói rõ arm
nào đã bỏ qua và vì sao. Chi phí đo được: gõ tay ~**1,5 ms** so với ~**11,5 s** cho NMT sống
(Runbook §3) — nên gõ tay là đường mặc định, NMT nằm sau cửa advanced và gắn NON-STANDARD.

### 10.4 🟠 Sửa text không để lại dấu vết

`PATCH /query` lưu nhưng **không ghi ledger**, nên câu hỏi “vì sao query này search text đó?”
không có câu trả lời. Đã thêm bản ghi `query_updated` (chỉ ghi khi giá trị thật sự đổi).

### 10.5 🟠 “Q&A hở: 2” là việc không ai làm được

Overview đếm một câu Q&A **chưa search** là thiếu đáp án, trong khi chính query đó có blocker
rỗng (chưa LOCK thì chưa có rank 1 để ràng buộc). Con số trên bảng và cổng thật mâu thuẫn nhau.
Đã sửa: chỉ đếm query đã LOCK. Sau sửa: `Q&A hở: 0`.

### 10.6 🟠 Đường diễn tập pack không tới được

Freeze từ chối theo coverage **vô điều kiện**, nên hai checkbox `require complete coverage` /
`debug export` ở màn sau **không bao giờ chạm tới được** — bước cuối của đêm thi chỉ được diễn
tập… lúc thi thật. Đã thêm `allow_incomplete` (mặc định tắt) **chỉ** miễn coverage, không miễn
bất kỳ cổng per-query nào; freeze ghi nhớ điều đó và pack dựng từ nó bị ép
`upload_ready = false`, `coverage_ok = false`.

Đi kèm: khi vòng có cấu hình `AIC_BTC_QUERY_FILES`, `/export` từ chối mọi file BTC chưa có đáp
án (đúng cho đêm nộp bài, và cũng khiến pack thiếu không dựng được). Màn nộp bài **nói trước**
điều đó thay vì để người vận hành ăn một lỗi 422.

### 10.7 🟠 Freeze sinh ra đã “cũ”

Bản ghi freeze lưu `workspace.revision` **trước** khi `_save` tăng revision, nên mọi freeze
lệch một số ngay khi vừa ghi. Màn nộp bài đọc “freeze.revision ≠ revision” là *vòng đã đổi sau
khi freeze* → **Pack không bao giờ bấm được**. Đã sửa và khoá bằng test
`test_the_freeze_records_the_revision_it_is_saved_at`.

### 10.8 🟡 Thông báo mất mạng

Axios trả “Network Error”. Nay: *“không gọi được backend tại http://localhost:8010 — thao tác
vừa rồi KHÔNG được lưu. Round Workspace trên đĩa vẫn nguyên vẹn; bật lại backend rồi thử lại.”*
và màn hình chuyển read-only.

---

## 11. Diễn tập phục hồi

| Kịch bản | Kết quả |
|---|---|
| **Reload trình duyệt giữa lúc review** | Mở lại đúng round, đúng revision, không mất gì |
| **Xoá `localStorage`** | Rơi về màn chọn round, round vẫn nằm trên server, mở lại bình thường |
| **Restart backend (4 lần)** | Sau khi arm nạp xong: round nguyên vẹn (24 query, rev 22), state/badge/ledger đầy đủ |
| **Backend chết giữa thao tác** | Bấm “Đánh dấu REVIEWED” khi backend down: **UI không đổi trạng thái**, dải gate vẫn “not reviewed yet”, hiện lỗi mạng. Không có state lạc quan |

Điểm mấu chốt: trình duyệt **chưa bao giờ** là authority, nên không có gì để mất khi nó bị xoá.

---

## 12. Ma trận fail-closed đã kiểm chứng

Cột **Nguồn**: `live` = quan sát trong trình duyệt phiên này · `test` = khoá bằng test tự động,
chưa dựng lại bằng tay trong phiên này. Không trộn hai loại bằng chứng vào nhau.

| # | Tình huống | Hành vi thật | Nguồn |
|---|---|---|---|
| 1 | Arm hỏng → ranking degraded | `MACHINE_RESULT_DEGRADED`, LOCK thường **chặn** | live |
| 2 | Debug LOCK trên ranking degraded | Cho phép, gắn `DEGRADED` + `NON-STANDARD` vĩnh viễn, **không vào pack official** | test |
| 3 | Search với profile khác baseline | Ranking mang `NON-STANDARD` ở mọi màn và trong ledger | test |
| 4 | Search lại sau khi LOCK | **409** — “searching again would replace a ranking somebody may already have reviewed” | test |
| 5 | Sửa text sau khi LOCK | **409** — phải Discard lock trước | test |
| 6 | Slot khai frame engine chưa từng trả | **Cả lệnh lock bị từ chối** | test |
| 7 | Đánh dấu REVIEWED khi còn blocker | Nút bị tắt, tooltip liệt kê mã blocker | live |
| 8 | Mutation làm đỏ cổng sau REVIEWED | Tự động về `NEEDS_REVIEW` | live |
| 9 | Q&A rỗng | “an empty answer scores 0 — there is nothing to confirm” | test |
| 10 | Q&A đổi identity | `Q&A_STALE`, nêu cả video lẫn frame | live |
| 11 | TRAKE sai cardinality | `trake_invalid` (error, không phải warning) | test |
| 12 | mapped-only + frame decoded | Nút giải mã tắt kèm lý do; pack bị chặn | live (nút tắt) |
| 13 | Policy không đọc được | `mappedOnly = null` → decoded tắt, Freeze/Pack official chặn | test |
| 14 | Pack rỗng | “the pack is empty — nothing to freeze” | test |
| 15 | Query trong pack chưa REVIEWED | Freeze từ chối, nêu tên query | test |
| 16 | Coverage thiếu | “coverage is 3/24 …” + danh sách query chưa vào pack | live |
| 17 | Pack sai sha reviewed | 409 “refusing to pack bytes nobody approved” | test |
| 18 | Round đổi sau freeze | Pack bị tắt: “the round moved after the freeze (revision 26 → 27)” | live |
| 19 | Import file không phải UTF-8 | `ENCODING_ERROR` ngay ở trình duyệt, cùng vốn từ với server | test |
| 20 | Import trùng query đã LOCK | Chặn thẳng, không cho ghi đè trực tiếp | test |
| 21 | Hai tab cùng ghi | 409 kèm số revision, không ghi đè im lặng | test |
| 22 | Backend chết giữa thao tác | UI không đổi state, báo “thao tác vừa rồi KHÔNG được lưu” | live |
| 23 | Pack thiếu coverage khi có `AIC_BTC_QUERY_FILES` | 422 nêu tên từng file BTC chưa có đáp án | live |

---

## 13. Decision Ledger

Append-only, `runs/workspaces/<id>/ledger.jsonl`. Không có API nào sửa hoặc xoá một dòng.
Vòng 24 câu ghi 41 dòng; vòng diễn tập 19 dòng. Các `kind`:

```
workspace_created · query_created · query_imported · query_replaced · query_updated ·
query_deleted · search · lock · rank · exclude · approval · group · trake_event ·
answer · review_confirmed · pack · freeze · validation
```

Dòng cuối của vòng diễn tập:

```
2026-08-21 07:34:02  freeze    → d9aa68fc7b37ad3d0743d3f125eca241…  server
2026-08-21 07:34:36  validate  → UPLOAD_READY  server  zip 1a682eab2f3f…, 300 rows
```

---

## 14. Những gì **chưa** được chứng minh

Phần này quan trọng ngang phần trên.

1. **Chưa có pack BTC official 24/24.** Một pack đủ coverage cần **24 quyết định REVIEWED của
   con người**. Phiên này duyệt tay **3 câu**. Tôi **không** ký REVIEWED thay người cho 21 câu
   còn lại — đó chính là loại overclaim mà dự án này đã dính một lần.
2. **Máy này không có kho keyframe của BTC.** Mọi dòng hiển thị *“no image on this machine”*
   kèm đường dẫn trong kho (`Keyframes/L21_V029/104.jpg`). Console báo trung thực từng dòng
   (`ảnh 0/100`), nhưng **việc duyệt bằng mắt không thể diễn ra trên máy này**. Muốn duyệt thật
   phải có `data/keyframes` của vòng.
3. **STAYER/MOVER và màn va chạm chưa có bằng chứng runtime** — vòng diễn tập không sinh ra va
   chạm nào (0 slot phí / 0 nhóm). Chỉ có bằng chứng từ 10 unit test và trạng thái rỗng đã hiển
   thị đúng.
4. **Chưa diễn tập trên vòng 100 câu.** Manifest mặc định của repo là 100; vòng đã chạy là
   24 và 3.
5. **`upload_ready = true` ở §9.2 là của vòng 3 câu**, đo theo manifest 3 câu do phiên này tạo.
   Nó chứng minh **đường đi** hoạt động, **không** chứng minh gói dự thi đã sẵn sàng.

**Vì vậy: BTC-OFFICIAL READY = CHƯA.** Không phải vì có lỗi chặn, mà vì công việc của con người
và dữ liệu keyframe chưa có mặt.

---

## 15. Rủi ro còn lại

| Rủi ro | Mức | Giảm thiểu |
|---|---|---|
| Không có keyframe → không duyệt được bằng mắt | **Cao** | Chép kho keyframe của vòng vào máy thi trước giờ G |
| Gõ tiếng Anh cho 24–100 câu tốn thời gian | Trung bình | Dùng `scripts/aic_precompute_queries.py --emit translations` nạp sẵn cache dịch; khi đó arm1/arm2 chạy được với `allow_nmt=false` |
| Arm nạp nóng mất ~2–3 phút mỗi lần restart | Trung bình | Đừng restart backend giữa vòng; `AIC_WARMUP=0` chỉ hoãn chi phí sang query đầu |
| Prettier drift 70 file | Thấp | Không nằm trong gate CI; xử lý sau vòng thi bằng một commit format riêng |
| `packFile.ts` / `reviewedStore.ts` không còn đường gọi | Thấp | Là module thuần còn test, không nằm trên đường vận hành; xoá sau vòng thi để tránh hiểu nhầm |

---

## 16. Điều cần biết trước giờ G

```powershell
# 1. Trỏ vào manifest của ĐÚNG vòng đang thi
$env:AIC_OFFICIAL_MANIFEST   = "runs/<vòng>/manifest.jsonl"
$env:AIC_EXPECTED_QUERIES    = "<số câu của vòng>"
$env:AIC_OFFICIAL_MANIFEST_SHA256 = "<sha của manifest đó>"
$env:AIC_BTC_QUERY_FILES     = "runs/<vòng>/btc_pkg"
$env:PYTHONUTF8              = "1"

# 2. Chạy backend (đợi dòng "all AIC arms hot")
.\.venv\Scripts\python.exe -m uvicorn backend.aic_app:app --host 127.0.0.1 --port 8010

# 3. Frontend
npm run dev --prefix frontend      # rồi mở http://localhost:5173/#aic
```

**Cảnh báo quan trọng:** `manifest_is_official` bật theo đúng manifest được cấu hình. Vòng thi
thật **phải** trỏ lại sang manifest của vòng đó — nếu không, cờ này bật cho nhầm gói, đúng cái
bẫy mà chính nó sinh ra để chặn.

Phím tắt: `1–6` chuyển màn · `j/k` chuyển dòng · `Shift+↑/↓` đẩy rank · `t` lên rank 1 ·
`x` loại/khôi phục · `a` duyệt frame máy · `s` nhận centring · `u` rút approval ·
`[ / ]` query trước/sau · `?` bảng phím.

---

## 17. Tự kiểm cuối phiên

| # | Mục | ✓ |
|---|---|---|
| 1 | UI là đường vận hành chính, không cần CLI trong luồng thường | ✅ |
| 2 | CLI vẫn còn nguyên trong repo cho chẩn đoán/khôi phục | ✅ không xoá gì |
| 3 | Round Workspace nằm trên đĩa phía server, không phải localStorage | ✅ |
| 4 | Ghi file atomic + schema version + fail-closed khi hỏng | ✅ |
| 5 | Không dùng dict Python toàn cục làm authority | ✅ |
| 6 | Copy/Paste **và** Import `.txt` đều là P0 và đều chạy | ✅ |
| 7 | Không hard-code `p1`; `n_events` động; hỗ trợ n=1 | ✅ |
| 8 | Import nhiều file có preview trước khi commit | ✅ |
| 9 | Không silent skip; partial import nói rõ số lỗi để lại | ✅ |
| 10 | Trùng query: không ghi đè ngầm; đã LOCK thì chặn | ✅ |
| 11 | Degraded: LOCK thường bị chặn, hành động chính là Search lại | ✅ |
| 12 | Debug LOCK phải chủ động, mang DEGRADED + NON-STANDARD | ✅ |
| 13 | Không tự đổi retrieval profile để cứu kết quả | ✅ |
| 14 | mapped-only do backend quyết, qua `/api/aic/config` | ✅ |
| 15 | Policy UNKNOWN ⇒ fail closed | ✅ |
| 16 | `HUMAN_TOUCHED` ≠ `HUMAN_REVIEW_CONFIRMED` | ✅ |
| 17 | Query đúng hoàn toàn không cần mutation giả để được REVIEWED | ✅ |
| 18 | Mutation làm đỏ cổng ⇒ REVIEWED → NEEDS_REVIEW | ✅ |
| 19 | STAYER theo identity `(video_id, frame_id)`, không theo rank | ✅ (unit test) |
| 20 | Q&A ràng buộc đủ 5 trường, STALE khi bất kỳ trường nào đổi | ✅ |
| 21 | Ví dụ Video A/3010 → Video B/3010 phải STALE | ✅ |
| 22 | TRAKE quyết theo `query.type`, không theo `frame_ids.length` | ✅ |
| 23 | Không có Auto Fix All cho va chạm | ✅ |
| 24 | Đếm **slot phí**, không đếm nhóm | ✅ |
| 25 | Loại một member không phải là “đã giải quyết” | ✅ nói rõ tại nút |
| 26 | Ledger append-only, không có API sửa/xoá | ✅ |
| 27 | Freeze ghi sha, Pack gửi lại sha, lệch thì từ chối | ✅ |
| 28 | `/api/aic/export` là authority cuối cùng | ✅ |
| 29 | Không có đường vòng bỏ qua `/export` từ UI | ✅ |
| 30 | Reload / xoá localStorage / restart backend không mất dữ liệu | ✅ 3 drill |
| 31 | Mất backend ⇒ read-only, không có state lạc quan | ✅ |
| 32 | Không commit khổng lồ; checkpoint theo phase | ✅ 3 commit |
| 33 | Không push, không merge, không rewrite history | ✅ |
| 34 | Không attribution AI trong commit/PR | ✅ |
| 35 | Không nguỵ tạo kết quả, không ký REVIEWED thay người | ✅ §14.1 |

---

## Phụ lục — đường dẫn artifact của phiên

```
runs/workspaces/ws-20260821-064758-4c338e/   vòng 24 câu (gói BTC thật)
runs/workspaces/ws-20260821-072858-5e8e26/   vòng diễn tập 3 câu
runs/e2e_uionly_21_8/manifest.jsonl          manifest diễn tập (sha 2e84255a…)
runs/e2e_uionly_21_8/btc_pkg/                3 file .txt tương ứng
runs/ui_export_20260821-073435_ws_8-5e8e26/  ZIP + reviewed_ranked.csv + export_manifest.json
```

**Verdict: UI-ONLY REHEARSAL READY · BTC-OFFICIAL READY = CHƯA**
