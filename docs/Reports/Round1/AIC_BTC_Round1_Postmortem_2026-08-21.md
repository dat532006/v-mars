# AIC BTC Round 1 — Postmortem & Nghiệm thu sau thi

**Ngày thi (giờ địa phương):** 2026-08-21, 19:37:06 → 22:23:00 (+07)
**Ngày viết báo cáo:** 2026-08-22
**Loại phiên:** forensic audit — **không sửa production code**
**Workspace:** `ws-20260821-123706-0db71d`
**Commit lúc thi:** `374488ab0a237c6228284ad4d856c540a204e7ab`

---

## 1. Executive Summary

Vòng sơ tuyển 1 chạy hoàn toàn trên **UI-only operator console** (Round Workspace),
25 truy vấn BTC, một máy, một operator + một agent hỗ trợ.

**Hệ thống kỹ thuật không hỏng một lần nào.** 25/25 query search thành công, 3/3 arm
`ok`, 0 degraded, 0 lỗi runtime, latency trung vị 961 ms. Freeze/Pack/Validate chạy
sạch cả hai lượt, hash khớp ledger.

**Điểm không cải thiện giữa hai lượt nộp.** Nguyên nhân cơ học đã chứng minh được
bằng artifact: lượt 2 **về bản chất gần như y hệt lượt 1** — 20/25 file CSV giống
nhau từng byte, 4 file chỉ **hoán vị** đúng tập 100 dòng cũ, và chỉ **1 file
(TRAKE)** thực sự đổi nội dung.

**Vấn đề lớn nhất không nằm ở hạ tầng mà ở chất lượng ranking.** Trong 15 câu được
người soi kỹ, operator phải **kéo ứng viên từ hạng 91, 87, 80, 47, 36** lên đầu.
Machine top-1 bị thay ở **13/25 câu**. Đó là tín hiệu recall-có-nhưng-rank-tệ, không
phải retrieval-miss hoàn toàn.

**Verdict:** `ROUND 1 POSTMORTEM COMPLETE — ROOT CAUSES PARTIALLY IDENTIFIED`
(không thể lên mức "READY FOR SEARCH IMPROVEMENT" vì **thiếu ground truth per-query
của BTC** — xem §29).

---

## 2. Scope & Evidence

### 2.1 Artifact đã đọc (đường dẫn thật)

| Artifact | Đường dẫn | Ghi chú |
|---|---|---|
| Round Workspace | `runs/d1/workspaces/ws-20260821-123706-0db71d/workspace.json` | 25 query, slots đầy đủ, có `arms`/`arm_ranks`/`center_suggested_*` per slot |
| Decision Ledger | `runs/d1/workspaces/ws-20260821-123706-0db71d/ledger.jsonl` | 223 event |
| Freeze | `runs/d1/workspaces/ws-20260821-123706-0db71d/freeze/freeze.json` + `reviewed_ranked.csv` | bản cuối = lượt 2 |
| Submission 1 | `runs/ui_export_20260821-143226_ws_6-0db71d/` | `submission.zip` sha `23a4b03cab7fccaf389154d96914435c05db51ac3644a44867449aad070fca3d` |
| Submission 2 | `runs/ui_export_20260821-152259_ws_6-0db71d/` | `submission.zip` sha `7e9a7b8ea530e536635e08a3f906d33992764bad31234d0fd7b18279d06c90cc` |
| Đề gốc BTC | `C:/Users/Admin/Downloads/SOTUYEN1-bo-de-thi/` (25 `.txt`) | bản sao làm việc: `runs/d1/btc_src/` |
| Manifest | `runs/d1/manifest.jsonl` | đã sửa `n_events: 4` cho TRAKE giữa hai lượt |
| Công thức chấm | `docs/Competition/aic2026_official_rules_digest.md` §2 | code: `backend/aic/scoring.py` |
| map-keyframes | `data/map-keyframes-aic25-b1/map-keyframes/*.csv` | 873 video |

### 2.2 Artifact KHÔNG tìm thấy (ảnh hưởng trực tiếp tới kết luận)

| Thiếu | Hệ quả |
|---|---|
| **Điểm số của BTC** (scoreboard / scorer output / file điểm) | Không xác minh được 7.4. Con số chỉ đến từ lời operator. |
| **Ground truth per-query** | Không thể gán `CONFIRMED_CORRECT` / `CONFIRMED_WRONG` cho 21/25 câu. |
| **Log định dạng của BTC** (câu TRAKE bị loại) | Chỉ tồn tại trong hội thoại, không lưu thành file. |
| **Thời điểm upload thật lên hệ thống BTC** | Chỉ suy được khoảng từ mốc pack/validate. |
| `runs/d1/notes.md` | Tồn tại nhưng **rỗng**. |
| Screenshot / UI state | Không có. |

### 2.3 ⚠ Mâu thuẫn số điểm — phải giải quyết trước khi dùng báo cáo này

- Trong phiên làm việc trước, operator nói: **"Nộp đợt 2 điểm vẫn 7.6"**.
- Brief của phiên này ghi: **"Submission lần 1: 7.4 / Submission lần 2: 7.4"**.

Không có artifact nào phân xử. Báo cáo dùng **7.4 / 7.4** theo brief và **đánh dấu
mâu thuẫn**. Kết luận định lượng nào phụ thuộc con số tuyệt đối đều mang cờ
`SCORE_UNVERIFIED`. Điều **không** phụ thuộc con số: **hai lượt bằng nhau** — cả hai
lời khai đều thống nhất ở điểm này, và artifact giải thích được vì sao.

---

## 3. Contest-time Code State

```
branch : Cuong/aic-prelim-r1
HEAD   : 374488ab0a237c6228284ad4d856c540a204e7ab
         "style(aic): ruff format two test files CI reads but local gate missed"
         2026-08-21 19:12:46 +0700
```

**Bằng chứng HEAD này chính là code lúc thi:**

- Workspace được tạo lúc **19:37:06 +07**, tức **24 phút sau** commit `374488a`.
- Phiên kết thúc 22:23:00 +07. **Không có commit nào** trong khoảng 19:12 → nay.
- `git status --porcelain | grep -v '^??' | grep -v runs/` → **rỗng**: không có file
  source nào bị sửa. Hai file tracked bị `M` đều là dữ liệu (`runs/d1/manifest.jsonl`,
  `runs/d1/queries.jsonl`), không phải code.

**Kết luận:** code **không đổi** giữa submission 1 và submission 2. Thay đổi duy nhất
ở tầng dữ liệu là `manifest.jsonl` (`n_events` của TRAKE 3 → 4).

Commit chức năng cuối trước thi: `9575399` + `917b462` (16:59) — "shot diversity and
centring on the operator path", "a safety pack needs no review".

---

## 4. Timeline

Giờ địa phương (+07). Nguồn: `ledger.jsonl`, tên thư mục export (UTC), mtime file.

| Thời gian | Sự kiện | Phạm vi | Kết quả | Evidence |
|---|---|---|---|---|
| 19:37:06 | Workspace created | — | "Sơ tuyển 1 — 21/8" | ledger `workspace_created` |
| 19:37:06 | Import `.txt` BTC | 25 query | 25/25 import OK | ledger `query_imported` ×25 |
| 19:37:23 | Điền EN + Search câu đầu | p1-1 | 100 slot, 3/3 arm | ledger |
| 19:38:38–19:39:17 | **Điền EN + Search + Machine LOCK toàn bộ** | 25 query | 25/25 OK, 0 degraded | ledger `query_updated`/`search`/`lock` |
| 19:44:26 | Approval đầu tiên | p1-1 | f6328 (rank 12) | ledger `approval` |
| 19:44:38 | REVIEWED đầu tiên | p1-1 | — | ledger |
| 19:56–21:06 | **Người soi mắt 15 câu** | p1,3,4,5,6,7,8,9,10,11,14,15,17,20,21 | 24 lần kéo hạng, 6 approval, 10 answer event | ledger |
| 21:29:42 | Đổi đáp án p1-9 | p1-9 | `"2.15"` → `"2,15"` | ledger `answer`, reason ghi rõ |
| 21:29:43 | Kéo hạng (agent) | p1-25 (3→1), p1-22 (6→1) | — | ledger `rank` src=`claude-agent` |
| 21:32:16–21:32:25 | Pack 25 câu (10 câu dùng waiver `allow_unreviewed`) | 25 query | in_pack 25/25 | ledger `pack` ×25 |
| 21:32:25 | **Freeze lượt 1** | — | `allow_incomplete`, 15/25 reviewed | ledger `freeze` |
| 21:32:26 | Validate + ZIP lượt 1 | — | `zip 23a4b03cab7f…, 2500 rows` | ledger `validation` |
| ~21:33–21:37 | **Upload submission 1** | — | `UNKNOWN` (không có artifact) | — |
| ~21:33–21:37 | **BTC trả log định dạng** | p1-16 | "24/25 câu đúng định dạng… `query-p1-16-trake.csv`: Row 1–100: Expected 4 frame IDs, got 3" | chat, **không lưu file** |
| ~21:35 | Sửa `manifest.jsonl` `n_events` 3 → 4, restart backend | — | pin sha mới `886445…` | file mtime |
| 21:38:09 | Discard lock TRAKE | p1-16 | "every decision about this ranking was dropped with it" | ledger `lock` |
| 21:38:09 | Sửa 4 event VI + EN | p1-16 | — | ledger `query_updated` |
| 21:38:13 | Search lại TRAKE | p1-16 | 100 slot, **1/1 arm** (arm2) | ledger `search` |
| 21:38:36 | Re-LOCK TRAKE | p1-16 | 4 frame/dòng | ledger `lock` |
| 22:16:21–22:22:10 | **Kéo hạng (agent) sau khi soi lại p1-1…p1-10** | p1-4 (3→1), p1-5 (96→1), p1-7 (4→1), p1-8 (3→1) | — | ledger `rank` src=`claude-agent`, có reason |
| 22:22:50–22:22:58 | Pack lượt 2 | 25 query | in_pack 25/25, vẫn 10 câu chưa soi | ledger `pack` ×25 |
| 22:22:58 | **Freeze lượt 2** | — | sha `df686d37…` | `freeze.json` |
| 22:23:00 | Validate + ZIP lượt 2 | — | `zip 7e9a7b8e…, 2500 rows` | ledger `validation` |
| sau 22:23 | **Upload submission 2 + nhận điểm** | — | `UNKNOWN` (không artifact) | — |

### Đọc timeline

- **Máy làm xong việc của máy trong 2 phút 11 giây** (19:37:06 → 19:39:17): import,
  dịch, search, lock cả 25 câu.
- **Người mất 1 giờ 22 phút cho 15 câu** (19:44 → 21:06) — trung vị 281 s/câu, câu lâu
  nhất 829 s. **10 câu còn lại không kịp soi.**
- Toàn bộ giá trị gia tăng của phiên nằm ở khâu người soi; đó cũng là khâu nghẽn.

---

## 5. Query Inventory

25 query: **20 KIS**, **4 Q&A** (p1-3, p1-9, p1-15, p1-17), **1 TRAKE** (p1-16).

Chi tiết đầy đủ: [`AIC_BTC_Round1_Query_Forensics_2026-08-21.csv`](AIC_BTC_Round1_Query_Forensics_2026-08-21.csv)

Ghi chú dữ liệu: **p1-8 và p1-14 là hai file đề giống hệt nhau từng byte** (cùng
`btc_source_sha256`), nhưng đã được nộp bằng **hai frame khác nhau** — xem §6.

---

## 6. Per-query Forensics

Cột `arm_ranks` là hạng 0-index mà từng arm gán cho frame top-1 sau fusion.
`rescue` = hạng gốc sâu nhất mà **người** phải kéo lên.

| Query | Type | Arms → top1 | arm_ranks (a1/a2/a3) | rescue | REVIEWED | Sub 1 | Sub 2 | Classification |
|---|---|---|---|---|---|---|---|---|
| p1-1 | KIS | a1,a2,a3 | 6/0/0 | — | ✅ | `L30_V046,1773` | = | `SUSPECTED_WRONG` |
| p1-2 | KIS | a1,a2 | 4/2/– | — | ❌ | `L21_V003,1739` | = | `SUSPECTED_WRONG` |
| p1-3 | Q&A | a2 | –/3/– | 12 | ✅ | `L21_V023,25995,5` | = | `SUSPECTED_WRONG` |
| p1-4 | KIS | a1,a2,a3 | 12/1/4 | — | ✅ | `L22_V021,10871` | `L22_V021,19836` | `SUBMITTED_BUT_UNVERIFIED` |
| p1-5 | KIS | a3 | –/–/3 | 14 | ✅ | `L26_V035,5174` | `L26_V035,5023` | `SUBMITTED_BUT_UNVERIFIED` |
| p1-6 | KIS | a2,a3 | –/3/77 | 11 | ✅ | `L22_V023,18180` | = | `SUBMITTED_BUT_UNVERIFIED` |
| p1-7 | KIS | a2,a3 | –/0/40 | **91** | ✅ | `L26_V041,4590` | `L26_V041,3645` | `SUBMITTED_BUT_UNVERIFIED` |
| p1-8 | KIS | a3 | –/–/14 | **47** | ✅ | `L26_V171,6784` | `L26_V171,5760` | `SUBMITTED_BUT_UNVERIFIED` |
| p1-9 | Q&A | a1,a2,a3 | 12/0/0 | — | ✅ | `L21_V003,26220,"2,15"` | = | `SUBMITTED_BUT_UNVERIFIED` |
| p1-10 | KIS | a1,a2,a3 | 1/4/4 | 6 | ✅ | `L29_V013,11276` | = | `SUBMITTED_BUT_UNVERIFIED` |
| p1-11 | KIS | a1,a2 | 0/7/– | 2 | ✅ | `L23_V021,6463` | = | `SUBMITTED_BUT_UNVERIFIED` |
| p1-12 | KIS | a1,a2,a3 | 1/1/39 | — | ❌ | `L22_V022,4173` | = | `UNKNOWN` (chưa soi) |
| p1-13 | KIS | a1,a2,a3 | 0/55/20 | — | ❌ | `L28_V013,27539` | = | `UNKNOWN` (chưa soi) |
| p1-14 | KIS | a3 | –/–/8 | **36** | ✅ | `L26_V171,5888` | = | `SUBMITTED_BUT_UNVERIFIED` |
| p1-15 | Q&A | a1,a2,a3 | 7/1/2 | — | ✅ | `L21_V006,561,13` | = | `SUBMITTED_BUT_UNVERIFIED` |
| p1-16 | TRAKE | a2 | –/0/– | — | ❌ | `L24_V043,6820,8867,15500` | `L24_V043,6695,6820,8867,15500` | **`CONFIRMED_WRONG`** |
| p1-17 | Q&A | a2,a3 | –/0/0 | **87** | ✅ | `L22_V008,6090,TÀ PỨA` | = | `SUBMITTED_BUT_UNVERIFIED` |
| p1-18 | KIS | a1 | 0/–/– | — | ❌ | `L26_V269,6625` | = | `UNKNOWN` (chưa soi) |
| p1-19 | KIS | a1 | 0/–/– | — | ❌ | `L24_V026,3844` | = | `UNKNOWN` (chưa soi) |
| p1-20 | KIS | a1,a2,a3 | 6/0/11 | 2 | ✅ | `L21_V026,7434` | = | `SUBMITTED_BUT_UNVERIFIED` |
| p1-21 | KIS | a2 | –/26/– | **80** | ✅ | `L26_V212,6528` | = | `SUBMITTED_BUT_UNVERIFIED` |
| p1-22 | KIS | a2,a3 | –/3/6 | — | ❌ | `L25_V041,15869` | = | `UNKNOWN` (agent sửa, người chưa ký) |
| p1-23 | KIS | a2,a3 | –/13/0 | — | ❌ | `L25_V016,33722` | = | `UNKNOWN` (chưa soi) |
| p1-24 | KIS | a2,a3 | –/0/1 | — | ❌ | `L29_V001,22339` | = | `UNKNOWN` (chưa soi) |
| p1-25 | KIS | a1,a2,a3 | 34/0/29 | — | ❌ | `L30_V003,6550` | = | `UNKNOWN` (agent sửa, người chưa ký) |

### 6.1 Forensic note các câu có vấn đề

#### p1-16-trake — `CONFIRMED_WRONG` (độ tin cậy: cao)

**Lượt 1 — lỗi định dạng, chứng minh được từ chính artifact.**
Đọc trực tiếp `submission/query-p1-16-trake.csv` trong ZIP lượt 1: mỗi dòng có
**3 frame ID** (`L24_V043,6820,8867,15500`), trong khi đề có **1 dòng bối cảnh + E1,
E2, E3** → BTC đếm **4** frame. `manifest.jsonl` lúc đó ghi `n_events: 3`.
Kết quả: BTC loại toàn bộ 100 dòng → câu này **chắc chắn 0 điểm ở lượt 1**.

**Nguyên nhân gốc:** khi import, `n_events` được suy từ **số dòng có nhãn `E…`**;
dòng đầu ("Đoạn video bắt đầu bằng ảnh cận đầu một con lân trắng…") mô tả một
**khoảnh khắc** nhưng không có nhãn nên bị coi là bối cảnh. Có sẵn một bất đồng đã
biết giữa hai đường code: `scripts/aic_import_btc_package.py:185` đếm `len(events_vi)`,
còn `backend/aic/query_intake.py:175-190` bắt buộc `E1…En` xuất hiện đúng một lần.

**Lượt 2 — đúng định dạng, nhưng nhiều khả năng vẫn sai nội dung.**
Bằng chứng phản đối `L24_V043`:
- Giải mã t=0…12 s: video **mở đầu bằng toàn cảnh** một con lân trắng trên sàn, **không
  phải cận cảnh đầu lân cạnh cờ trắng viền đỏ**.
- Không tìm thấy khoảnh khắc **hai con rồng vàng đang xoay vòng** (E1/E2) ở bất kỳ
  keyframe nào của video (đã dựng contact sheet toàn bộ 227 keyframe).
- Cảnh **gõ kẻng/chũm choẹ** trong `L24_V043` nằm ở **n3–n5 (t≈10 s)**, tức **đầu
  video**, mâu thuẫn với thứ tự đề (kẻng là mốc cuối).
- Top-100 chỉ trải trên **đúng 2 video** (`L24_V043` 54, `L24_V024` 46) → nếu cả hai
  đều sai thì mất trắng.
- Probe độc lập "two golden dragons spinning" đưa `L24_V002` lên 48/100 — một video
  **múa rồng**, không có lân trên trụ.

**Phân loại lỗi:** `submission-format` (lượt 1) + `trake-localization` (lượt 2).

#### p1-1-kis — `SUSPECTED_WRONG` (độ tin cậy: trung bình)

Đề: *"nhóm hơn 5 người xếp thành hàng tập thể dục, cùng thực hiện động tác **hai tay
chạm mũi chân**. Trong nhóm chỉ có **một người đeo kính** và **ba người đội nón màu
đỏ**."*

Đã giải mã toàn bộ `L30_V046` (97 keyframe + giải mã frame thật ở 5 vùng):
- Hàng có **kính + nón đỏ** xuất hiện ở t=194.6–198.4 s (giơ tay qua đầu) và
  t=202.4–205.0 s (đá chân) — **không có động tác chạm mũi chân**.
- Hàng **cúi gập, tay chạm chân** chỉ có ở t=205.4–207.4 s — góc nghiêng, **đội nón
  xanh**, không thấy kính.
- Frame đã nộp `f1773` (n=26) là hàng người **đứng vung tay**, không cúi.

Không tìm được khung nào thoả **đồng thời** cả ba điều kiện ⇒ nghi ngờ **sai video**
chứ không chỉ sai frame.

**Ghi chú kỹ thuật quan trọng:** giải mã trực tiếp `frame_idx=1773` cho ra **cảnh
phỏng vấn HLV**, trong khi ảnh keyframe `026.jpg` của BTC là **hàng người**. Điểm cắt
cảnh nằm ở t≈71.0 s và `f1773` (t=70.92) rơi **trước** nó 1–5 frame. Xem §20.

#### p1-2-kis — `SUSPECTED_WRONG` (độ tin cậy: trung bình)

Đề: *"bắt đầu bằng một **bản đồ**, trên đó một loại công trình thuỷ lợi **lần lượt
xuất hiện bốn lần**"*.
Frame đã nộp `f1739` (n=21 của `L21_V003`) là **bảng chữ overlay** nền xanh
"ĐẾN 18h NGÀY 2/8 — HỒ THUỶ ĐIỆN HOÀ BÌNH / SƠN LA / TUYÊN QUANG", **không phải bản
đồ**. Đã dựng contact sheet 31 keyframe đầu của `L21_V003`: không có bản đồ nào.
Hai probe độc lập tìm "map graphic with dam markers" không đưa ra ứng viên thuyết phục.
Câu này **chưa từng được người soi** (`human_review_confirmed = false`).

#### p1-3-qa — `SUSPECTED_WRONG` (độ tin cậy: thấp — phụ thuộc lời operator)

Đáp án đã nộp: **`5`**, frame `L21_V023,25995` (n=204).
Operator báo: *"Đáp án là 5 → frame rank 1 chắc chắn phải là cân có số 5 nhưng trong
search chỉ có số 3."*

Bằng chứng từ artifact:
- Cảnh cân kéo dài **t ≈ 866.9 → 868.6 s**.
- Trong khoảng đó, `map-keyframes/L21_V023.csv` chỉ có **đúng MỘT** mapped keyframe:
  `n=204, t=866.533, frame_idx=25995`. Keyframe kế tiếp `n=205` ở t=869.667 đã sang
  cảnh cận con cá.
- Chính sách vòng này là `mapped_only = true`: gọi `/api/aic/frame/L21_V023/26055`
  bị **ép về** `frame_id 26090` (n=205).

⇒ Nếu con số `5` hiện ra ở một thời điểm khác trong cảnh cân, **frame đó không tồn tại
trong map-keyframes** và dưới `mapped_only` là **không nộp được**. Đây là
`mapped-keyframe-sparsity`, không phải lỗi retrieval.

Tôi đã thử đọc mặt cân bằng giải mã + phóng to + autocontrast ở 9 mốc trong cảnh:
**không đọc được** chữ số (độ phân giải quá thấp, màn hình nghiêng và ngược 180°).
Không xác nhận được là 3 hay 5.

#### p1-8 / p1-14 — hai đề giống hệt, hai đáp án khác nhau

Cùng `btc_source_sha256`, nhưng nộp `L26_V171,5760` (p1-8, sau lượt 2) và
`L26_V171,5888` (p1-14). Đây là **mâu thuẫn nội tại**: nếu một cái đúng thì cái kia
gần như chắc chắn cũng đúng theo cùng tiêu chí, hoặc cả hai cùng sai.
Không có evidence nào biện minh cho việc để chúng khác nhau.

---

## 7. Confirmed Correct Queries

**Không có.** Không có ground truth per-query từ BTC ⇒ không câu nào đạt
`CONFIRMED_CORRECT`.

Câu có bằng chứng thị giác mạnh nhất (nhưng vẫn **chưa xác nhận**):

- **p1-4** — keyframe n=110/n=183 hiển thị rõ bảng `LONDON ZOO / Annual Weigh-In 2024`
  với `Mali 18 kg, Syanii 17 kg, Shanti 15 kg`, đúng mô tả đề.
- **p1-6** — n=180 có đủ: người đàn ông vest xanh đậm ngồi ghế lớn, hai tay nâng khối
  đá quý thô lên gần mặt, phụ nữ khăn trùm **hồng tím** đứng bên phải, phông nền quốc
  huy Botswana.
- **p1-9** — giải mã và phóng to biển dưới cầu: biển **trái** ghi `2.15`, biển **phải**
  ghi `6`. Đề hỏi "biển bên trái" ⇒ đáp án `2,15` khớp bằng chứng thị giác.
- **p1-10** — n=236 có kéo đen cắt chùm nho **và** dây buộc màu xanh dương ở cuống.

---

## 8. Confirmed Wrong Queries

Chỉ **một** câu đạt chuẩn `CONFIRMED_WRONG`:

| Query | Sai ở đâu | Bằng chứng | Lượt 1 | Lượt 2 |
|---|---|---|---|---|
| `query-p1-16-trake` | **Định dạng** (lượt 1) | Mỗi dòng CSV chỉ có 3 frame ID trong khi đề có 4 mốc → BTC loại 100/100 dòng | `L24_V043,6820,8867,15500` | `L24_V043,6695,6820,8867,15500` |

Lượt 2 đúng định dạng nhưng **nội dung chưa được xác minh**; nếu con số 7.4 → 7.4 là
chính xác thì câu này vẫn 0 điểm (xem §14).

**Không ép số câu sai cho khớp 7.4.** Với 25 câu và thang bậc 5 mốc, có vô số tổ hợp
cho ra cùng một tổng; suy ngược từ tổng điểm là không hợp lệ.

---

## 9. Queries Not Found

**Không có câu nào thuộc `NOT_FOUND` theo nghĩa kỹ thuật.** Cả 25 câu đều trả về
đủ 100 slot, không timeout, không degraded.

Phân nhóm lại theo bản chất thực tế:

### 9.1 Operator không kịp xác định (10 câu)

`p1-2, p1-12, p1-13, p1-16, p1-18, p1-19, p1-22, p1-23, p1-24, p1-25`
— `human_review_confirmed = false`. Nộp bằng waiver `allow_unreviewed`.
Nguyên nhân: **hết thời gian**, không phải search hỏng.
(p1-22 và p1-25 đã được agent sửa hạng theo chỉ đạo miệng nhưng người **chưa ký REVIEWED**.)

### 9.2 Nghi retrieval thật sự trượt (2 câu)

`p1-1` (không có khung nào thoả 3 điều kiện trong video đã nộp) và
`p1-2` (không tìm ra bản đồ 4 công trình ở bất kỳ đâu).

### 9.3 Không thể nộp do dữ liệu (1 câu)

`p1-3` — frame mang con số cần thiết có thể **không tồn tại** trong map-keyframes
(§6.1).

### 9.4 Search failed technically

**0 câu.**

---

## 10. Suspected Wrong / Unknown

| Nhóm | Số câu | Query |
|---|---|---|
| `CONFIRMED_WRONG` | 1 | p1-16 |
| `SUSPECTED_WRONG` | 3 | p1-1, p1-2, p1-3 |
| `SUBMITTED_BUT_UNVERIFIED` | 13 | p1-4…p1-11, p1-14, p1-15, p1-17, p1-20, p1-21 |
| `UNKNOWN` (chưa soi / chưa ký) | 8 | p1-12, p1-13, p1-18, p1-19, p1-22, p1-23, p1-24, p1-25 |
| `CONFIRMED_CORRECT` | 0 | — |
| `NOT_SUBMITTED` | 0 | — |

---

## 11. Submission 1 — 7.4 `SCORE_UNVERIFIED`

```
zip     : runs/ui_export_20260821-143226_ws_6-0db71d/submission.zip
sha256  : 23a4b03cab7fccaf389154d96914435c05db51ac3644a44867449aad070fca3d
freeze  : 21:32:25 +07, allow_incomplete = true
validate: 21:32:26 +07 — "zip 23a4b03cab7f…, 2500 rows"
noi dung: 25 file CSV × đúng 100 dòng = 2500 dòng
```

`SUBMISSION_1_STATE`:

- **Coverage:** 25/25 câu, không câu nào bị bỏ.
- **REVIEWED:** 15/25. **10 câu nộp bằng waiver** với lý do ghi thẳng vào ledger:
  `"luot 1 - ban an toan 21/8: dong goi ket qua may, NGUOI CHUA SOI cau nay"`.
- **`upload_ready = false`, `coverage_ok = false`** — đúng thiết kế: hệ thống **từ chối
  gắn nhãn sẵn sàng** khi còn câu chưa được người ký. Đây là hành vi trung thực, không
  phải lỗi.
- **Bất thường đã có mặt ngay lúc nộp mà không ai chặn:** `query-p1-16-trake.csv` có
  **3** frame ID/dòng. Validator nội bộ **không bắt được** (xem §22).
- Đáp án Q&A: p1-3 = `5`, p1-9 = `2,15`, p1-15 = `13`, p1-17 = `TÀ PỨA` — cả 4 đều
  `answer_confirmation` đã ký.

---

## 12. Changes Between Submission 1 and 2

Toàn bộ thay đổi, lấy từ ledger + diff ZIP:

| Query | Submission 1 | Submission 2 | Lý do (ledger) | Tác động kỳ vọng |
|---|---|---|---|---|
| p1-16-trake | `L24_V043,6820,8867,15500` (3 ID) | `L24_V043,6695,6820,8867,15500` (4 ID) | BTC báo sai định dạng; sửa `n_events` 3→4, discard lock, sửa 4 event, search lại, re-lock | Từ **bị loại** → **được chấm** |
| p1-4-kis | `L22_V021,10871` (n=110) | `L22_V021,19836` (n=183) | *"rank3 n=183 nằm trong phóng sự chính (n=182-193)… rank1 cũ n=110 chỉ là đoạn teaser TIẾP THEO"* | hoán vị trong cùng tập |
| p1-5-kis | `L26_V035,5174` (n=99) | `L26_V035,5023` (n=96) | *"đúng khoảnh khắc đề mô tả: đậu Hà Lan ĐANG ĐƯỢC BỎ VÀO, đĩa còn đủ hành tây lẫn ớt"* | hoán vị trong cùng tập |
| p1-7-kis | `L26_V041,4590` (n=92) | `L26_V041,3645` (n=73) | *"cà rốt hình ngôi sao ĐANG ĐƯỢC LUỘC trong rổ lưới, đảo bằng đũa gỗ"* | hoán vị trong cùng tập |
| p1-8-kis | `L26_V171,6784` (n=166) | `L26_V171,5760` (n=146) | *"đĩa ĐANG HẤP TRONG NỒI… nguyên liệu mềm đặt VÀO GIỮA đĩa"* | hoán vị trong cùng tập |
| **20 câu còn lại** | — | **không đổi một byte** | — | 0 |

Thay đổi ngoài query:
- `runs/d1/manifest.jsonl`: `n_events` của TRAKE 3 → 4; pin sha đổi `609011de…` → `886445…`.
- Backend restart để nạp manifest mới.
- **Không có thay đổi code.**

---

## 13. Submission 2 — 7.4 `SCORE_UNVERIFIED`

```
zip     : runs/ui_export_20260821-152259_ws_6-0db71d/submission.zip
sha256  : 7e9a7b8ea530e536635e08a3f906d33992764bad31234d0fd7b18279d06c90cc
freeze  : 22:22:58 +07, reviewed_final_sha256 = df686d3773abc7b6…
validate: 22:23:00 +07 — "zip 7e9a7b8e…, 2500 rows"
```

Diff trực tiếp hai ZIP (đọc từng file, so tập hợp dòng):

```
file chi co o dot1: set()   | chi o dot2: set()
  query-p1-16-trake.csv   DOI NOI DUNG: them 100, bo 100
  query-p1-4-kis.csv      CHI DOI THU TU (tap hop y het)
  query-p1-5-kis.csv      CHI DOI THU TU (tap hop y het)
  query-p1-7-kis.csv      CHI DOI THU TU (tap hop y het)
  query-p1-8-kis.csv      CHI DOI THU TU (tap hop y het)
giong het: 20 file | khac: 5 file
```

Trạng thái khác: vẫn 25/25 in_pack, vẫn **10 câu chưa REVIEWED**, vẫn
`upload_ready = false`.

---

## 14. Why Both Scores Were 7.4

### 14.1 Công thức chấm (nguồn: `docs/Competition/aic2026_official_rules_digest.md` §2, code `backend/aic/scoring.py`)

```
R@k         = max{ R-Score(r_1), …, R-Score(r_k) }     k ∈ {1, 5, 20, 50, 100}
Final Score = (1/5) · Σ R@k
```

| Hạng đáp án đúng đầu tiên | 1 | 2–5 | 6–20 | 21–50 | 51–100 | >100 |
|---|---|---|---|---|---|---|
| Điểm câu | 1.00 | 0.80 | 0.60 | 0.40 | 0.20 | 0.00 |

Đây là **hàm bậc thang chỉ có 5 mốc**.

### 14.2 Kết luận có evidence

**(1) Bốn thay đổi KIS là hoán vị thuần — không đổi tập.** `R@100` chỉ đọc **tập**
100 dòng, không đọc thứ tự. Đã chứng minh bằng diff ZIP: cả 4 file có **tập hợp dòng
y hệt** lượt 1.

Việc kéo một frame từ hạng *r* lên 1 chỉ đẩy các frame ở hạng 1…*r*−1 xuống đúng 1 bậc.
Điểm **chỉ đổi** khi:
- frame được kéo lên **chính là đáp án đúng** (khi đó +0.20 cho câu đó), hoặc
- đáp án đúng đang nằm **chính xác ở mốc 1, 5, 20 hoặc 50** và bị đẩy qua ranh giới.

Điểm đứng yên tuyệt đối ⇒ **không xảy ra trường hợp nào** trong hai trường hợp trên.

**(2) TRAKE vẫn 0 điểm.** Lượt 1 bị loại vì định dạng (0 chắc chắn). Lượt 2 hợp lệ
mà tổng không nhúc nhích ⇒ bộ 4 frame vẫn sai. Khớp với phản chứng ở §6.1.

**(3) Độ phân giải hiển thị có thể nuốt mất cải thiện nhỏ.**
Nếu điểm hiển thị = trung bình × 10, một bậc tier của **một** câu =
`0.20 × 10/25 = 0.08` điểm — **nhỏ hơn bước hiển thị 0.1**.
Vậy "không đổi" **không chứng minh** "không cải thiện gì"; nó chỉ **chặn trên** mức
cải thiện ở khoảng dưới ~0.1.
⚠ Giả định "thang 10 = trung bình × 10" **chưa được xác minh**.

**(4) Có thể điểm live chỉ tính trên một phần ground truth.**
`docs/Competition/submission_strategy.md:127` ghi sơ tuyển 2025 từng công bố **50%
ground truth**. Nếu năm nay tương tự, thay đổi rơi vào nửa private sẽ không hiện.
**Chưa xác minh cho 2026.**

### 14.3 Phần `UNRESOLVED`

Không thể phân biệt dứt khoát giữa:
- (a) 4 thay đổi KIS không chạm vào câu sai nào; và
- (b) một câu tăng, một câu giảm, triệt tiêu nhau; và
- (c) cải thiện có thật nhưng bị làm tròn.

⇒ **`UNRESOLVED`** cho tới khi có breakdown per-query của BTC.

Điều **chắc chắn**: lượt 2 đã tiêu tốn ~50 phút để tạo ra một bài nộp mà **80% số file
giống hệt lượt 1** và 16% còn lại **không thể đổi điểm về mặt toán học**. Đây là lỗi
**chiến lược**, không phải lỗi kỹ thuật.

---

## 15. KIS Analysis (20 câu)

**Điểm mạnh:** hệ thống luôn trả đủ 100 ứng viên, latency 486–1549 ms, không lần nào
degraded. Video đúng thường **có mặt**.

**Điểm yếu — ranking, không phải recall.** Trong 11 câu người kéo hạng:

```
Độ sâu ứng viên người phải cứu: 91, 87, 80, 47, 36, 14, 12, 11, 6, 2, 2
Ngoài top-5 của máy : 9/11 câu
Ngoài top-20 của máy: 5/11 câu
```

**Machine top-1 bị thay ở 13/25 câu (52%).**

Theo dạng truy vấn (quan sát định tính, chưa có ground truth):

| Dạng | Biểu hiện | Ví dụ |
|---|---|---|
| **Cảnh tĩnh, vật thể đặc trưng** | tốt, top-1 giữ nguyên | p1-4 (bảng London Zoo), p1-6 (khối đá quý + khăn hồng tím) |
| **Hành động / thời điểm** (`đang được bỏ vào`, `đang luộc`, `hoàn tất cú xoay`) | **kém** — máy trả đúng video nhưng sai *khoảnh khắc* | p1-5 (n=99 vs n=96), p1-7 (n=92 vs n=73), p1-8 (n=166 vs n=146) |
| **Đếm / thuộc tính số lượng** (`ba người đội nón đỏ`, `xuất hiện bốn lần`) | **kém nhất** | p1-1, p1-2 |
| **Chữ trong ảnh** | trung bình | p1-2 nhặt được overlay chữ nhưng nhầm với bản đồ |

Đây là mô hình rất nhất quán: **embedding hiểu "cái gì có trong ảnh" nhưng không hiểu
"đang ở giai đoạn nào của hành động" và không đếm được.**

---

## 16. Q&A Analysis (4 câu)

| Query | Frame | Đáp án | Đánh giá |
|---|---|---|---|
| p1-3 | `L21_V023,25995` | `5` | Video/cảnh **đúng**; con số **không đọc được** ở frame nộp; frame chứa số có thể không tồn tại trong map-keyframes |
| p1-9 | `L21_V003,26220` | `2,15` | Video/cảnh/biển báo **đúng** — xác minh thị giác: biển trái `2.15`, biển phải `6` |
| p1-15 | `L21_V006,561` | `13` | Chưa xác minh được |
| p1-17 | `L22_V008,6090` | `TÀ PỨA` | Người kéo từ hạng **87** lên rank 2 → retrieval đặt đáp án rất sâu |

**Nút thắt Q&A không nằm ở retrieval mà ở đọc chi tiết nhỏ trong khung hình.**
Cả p1-3 (số trên mặt cân) và p1-9 (số trên biển báo) đều đòi đọc chữ/số vài chục pixel.
p1-9 đọc được nhờ **giải mã frame gốc + phóng to**; p1-3 thì không.
Hệ thống **không có công cụ OCR/zoom tích hợp trong luồng review** — operator phải
dựng contact sheet thủ công ngoài UI.

---

## 17. TRAKE Analysis (1 câu)

- Chạy **1 arm duy nhất** (`arm2`, `DEFAULT_TRAKE_ARM`), không fusion. `1/1 arm ok`.
- Latency 3447 ms — **gấp ~3.6× trung vị KIS**.
- Top-100 trải trên **đúng 2 video** → đa dạng gần bằng 0.
- **Phân rã sự kiện sai từ đầu:** dòng bối cảnh không nhãn `E…` bị bỏ khỏi
  `n_events` ⇒ nộp thiếu 1 frame ⇒ BTC loại.
- Sau khi sửa thành 4 event: E1 (f6695) và E3 (f8867) khớp hợp lý; **E2 (f6820) và E4
  (f15500) vẫn là khung con lân**, không phải "hai rồng vàng xoay" và "dùi chạm kẻng đồng".
- Việc chọn frame cho từng event **không có UI riêng** — operator không có cách soi
  từng event độc lập.

**TRAKE là hệ thống con yếu nhất: sai ở cả phân rã sự kiện, đa dạng ứng viên, lẫn công
cụ review.**

---

## 18. Retrieval Arm Analysis

Cấu hình lúc thi: `arms=[arm1,arm2,arm3], k=3, top=100, allow_nmt=false, diversify=true, center_max_rank=5`

| Arm | Nhãn | Có mặt ở top-1 fused |
|---|---|---|
| arm1 | VinAI EN → CLIP + objects | **13/25** |
| arm2 | VinAI EN → SigLIP2-so400m | **20/25** |
| arm3 | (arm thứ ba) | **18/25** |

**arm2 là arm mạnh nhất** và là arm duy nhất chạy cho TRAKE.

Số câu mà top-1 chỉ do **một arm** đóng góp: p1-3 (a2), p1-5 (a3), p1-8 (a3),
p1-14 (a3), p1-16 (a2), p1-18 (a1), p1-19 (a1), p1-21 (a2) = **8/25**.
Trong đó p1-18 và p1-19 **chỉ có arm1** — hai câu này cũng nằm trong nhóm chưa soi.

**Hạn chế evidence:** workspace lưu `arms` + `arm_ranks` cho **các slot lọt vào top-100
sau fusion**, nhưng **không lưu danh sách ứng viên gốc của từng arm**. Vì vậy **không
thể trả lời** câu hỏi "arm nào tìm được đáp án đúng rồi bị fusion đánh rơi khỏi 100".
Đây là khoảng trống instrumentation quan trọng nhất — xem §25 P1.

---

## 19. Fusion / Ranking Analysis

Bằng chứng có được:

- `arm_ranks` cho thấy **bất đồng lớn giữa các arm ngay tại top-1 fused**. Ví dụ:
  - p1-6: `a2 = 3` nhưng `a3 = 77`
  - p1-13: `a1 = 0` nhưng `a2 = 55`, `a3 = 20`
  - p1-25: `a1 = 34`, `a2 = 0`, `a3 = 29`
- Số slot chỉ do **một arm** đóng góp rất cao ở phần lớn câu (p1-6: 90/100,
  p1-19: 85/100, p1-8: 84/100, p1-23: 84/100). Tức các arm **gần như không đồng thuận**;
  fusion đang trộn ba danh sách gần rời nhau.
- Ngược lại p1-25 chỉ có 17/100 slot đơn-arm và 58/100 slot **cả ba arm** → đồng thuận cao.

**Giả thuyết (chưa kiểm chứng):** với các câu bất đồng cao, RRF san phẳng và đẩy ứng
viên đúng của arm mạnh xuống sâu — khớp với việc người phải cứu từ hạng 80–91.
**Không đổi `k` trong phiên này**; đây chỉ là evidence.

---

## 20. Centering / Frame Analysis

**Phát hiện có tác động trực tiếp tới điểm số:**

Ảnh keyframe của BTC và `frame_idx` trong `map-keyframes` **không trỏ tới cùng một
hình** ở lân cận điểm cắt cảnh.

Bằng chứng: `L30_V046`, `n=26 → frame_idx=1773, pts_time=70.96`.
- Ảnh `Keyframes/L30_V046/026.jpg` = **hàng người tập thể dục**.
- Giải mã video ở `frame_idx=1773` (t=70.92) = **cảnh phỏng vấn HLV**.
- Điểm cắt cảnh nằm giữa t=70.92 và t=71.16.

Cùng hiện tượng ở `L21_V023`: `n=204 → f25995, t=866.533`; giải mã f25995 ra **bể
nước**, còn ảnh `204.jpg` là **con cá trên cân**.

⇒ **Quy tắc bắt buộc từ nay:** khi chấm frame bằng mắt, phải nhìn **ảnh keyframe trong
kho của BTC**, **không** nhìn frame giải mã từ video. Chấm bằng frame giải mã dẫn tới
kết luận sai (tôi đã mắc lỗi này trong phiên và tự sửa lại).

**Mapped-keyframe sparsity:** `mapped_only = true` ép mọi frame nộp về keyframe gần
nhất. Với `L21_V023`, cả cảnh cân dài ~1.7 s **chỉ có 1 keyframe**. Với những câu Q&A
đòi đúng khoảnh khắc, độ thưa này là **trần cứng** không thể vượt bằng cải tiến search.

**Centering suggestion:** có hoạt động (10 câu có ≥1 slot với
`center_suggested_frame_id` khác frame máy), nhưng **chỉ 3 slot trong cả vòng** thực sự
được người ký `approvedFrameId` — và cả 3 đều là `X → X` (xác nhận frame máy, không
đổi). Tính năng centering **gần như không được dùng**.

---

## 21. Human Review / UI Analysis

**Con số:**

- 15/25 câu được ký REVIEWED trong 1 h 22 min → trung vị **281 s/câu**, câu lâu nhất **829 s**.
- 10 câu **hết giờ**, nộp bằng waiver.
- 24 thao tác kéo hạng thủ công.
- 3 slot dùng approvedFrameId (đều là xác nhận, không đổi frame).

**Vấn đề đã thấy:**

1. **Người phải cứu ứng viên từ hạng 80–91.** Nghĩa là operator đang **cuộn qua gần
   toàn bộ 100 ứng viên** cho một số câu → không thể xong 25 câu trong thời gian thi.
2. **Không có công cụ đọc chi tiết nhỏ trong UI.** Việc đọc số trên mặt cân/biển báo
   phải làm ngoài UI bằng script dựng contact sheet.
3. **Không có UI riêng cho từng event TRAKE.**
4. **Kéo hạng làm mất dấu REVIEWED.** p1-22 và p1-25 bị sửa hạng lúc 21:29 và kết thúc
   phiên ở trạng thái `human_review_confirmed = false` dù người đã nhìn.
5. **Hai đề trùng nhau (p1-8/p1-14) không được UI cảnh báo** → nộp hai đáp án khác nhau.

---

## 22. Submission Pipeline Analysis

**Chạy đúng, nhưng thiếu một chốt chặn.**

Đúng:
- Freeze → pin `reviewed_ranked.csv` + sha; ledger cố tình **không** hash vì còn append.
- Hash trong ledger khớp hash tính lại từ file: `23a4b03cab7f…` và `7e9a7b8e…` ✅
- 25 file × đúng 100 dòng, cả hai lượt.
- Waiver `allow_unreviewed`/`allow_incomplete` **ghi lý do vào ledger**, và pack bị ép
  `upload_ready = false` — hệ thống **không nói dối** về mức độ sẵn sàng.

Thiếu:
- **Validator không kiểm số cột của TRAKE theo `n_events`.** Bài nộp lượt 1 có 3 ID/dòng
  trong khi đề 4 mốc, vẫn qua validate và vẫn ra ZIP. Lỗi này **BTC bắt được, ta thì
  không**. Đây là P0.

---

## 23. Quantitative Metrics

| Chỉ số | Giá trị |
|---|---|
| Tổng query | 25 (20 KIS / 4 Q&A / 1 TRAKE) |
| Search thành công | **25/25** |
| Lỗi kỹ thuật / degraded | **0 / 0** |
| Search retry | 2 (p1-1 làm lại lúc nhập, p1-16 sau khi sửa 4 event) |
| Latency search min/trung vị/max | **486 / 961 / 3447 ms** |
| Toàn bộ 25 câu: import→lock | **2 min 11 s** |
| Machine top-1 giữ nguyên | 12/25 |
| Machine top-1 **bị thay** | **13/25** |
| Human review confirmed | **15/25** |
| `human_touched` | 17/25 |
| Số câu người kéo hạng | 11 |
| Độ sâu ứng viên người cứu | 91, 87, 80, 47, 36, 14, 12, 11, 6, 2, 2 |
| Ứng viên người chọn nằm **ngoài top-5** máy | **9/11** |
| … ngoài top-20 | **5/11** |
| Slot có `approvedFrameId` | 3 (đều `X→X`) |
| Trung vị thời gian giữa 2 lần REVIEWED | 281 s |
| Collision | 0 |
| `trake_problems` / blockers khi freeze | 0 |
| Đa dạng video top-100 (min → max) | **2** (p1-16) → **92** (p1-25) |
| Số câu top-5 chỉ có **1 video** | 4 (p1-16, p1-24, p1-10, p1-4) |
| Arm có mặt ở top-1: a1 / a2 / a3 | 13 / 20 / 18 |
| Recall@k theo ground truth | **INSUFFICIENT DATA** |
| Số câu đúng/sai | **INSUFFICIENT DATA** |

---

## 24. Root Cause Matrix

| Query | Retrieval | Ranking | Fusion | Frame local. | Human review | Query form. | UI/workflow | Q&A | TRAKE | Submission | Data |
|---|---|---|---|---|---|---|---|---|---|---|---|
| p1-1 | ? | | | ✔ | | ✔ | | | | | |
| p1-2 | ✔ | | | | ✔ (chưa soi) | ✔ | | | | | |
| p1-3 | | | | ✔ | | | ✔ | ✔ | | | ✔ |
| p1-5 | | ✔ | | ✔ | | ✔ | | | | | |
| p1-7 | | ✔ | | ✔ | | ✔ | | | | | |
| p1-8 | | ✔ | | ✔ | | ✔ | | | | | |
| p1-14 | | ✔ | | ✔ | | | ✔ (trùng p1-8) | | | | |
| p1-17 | | ✔ | | | | | | ✔ | | | |
| p1-21 | | ✔ | | | | | | | | | |
| p1-16 | ✔ | | | ✔ | ✔ (chưa soi) | ✔ | ✔ | | ✔ | ✔ | |
| p1-12,13,18,19,22,23,24,25 | | | | | ✔ (hết giờ) | | ✔ | | | | |

Tổng hợp theo tầng (số câu bị chạm):

1. **Human review không kịp** — 10 câu (lớn nhất)
2. **Ranking đặt ứng viên đúng quá sâu** — 11 câu có bằng chứng trực tiếp
3. **Frame localization / sai khoảnh khắc trong đúng video** — 6 câu
4. **Query formulation cho truy vấn hành động & đếm** — ≥6 câu
5. **TRAKE** — 1 câu nhưng hỏng toàn diện
6. **Submission validator** — 1 lỗi P0
7. **Mapped-keyframe sparsity** — ≥1 câu (p1-3), trần cứng

---

## 25. P0 / P1 / P2 Problems

### P0-1 — Validator không kiểm số frame ID của TRAKE theo `n_events`

- **Triệu chứng:** ZIP lượt 1 có 3 ID/dòng trong khi đề 4 mốc; validate vẫn PASS; BTC loại 100/100 dòng.
- **Affected:** `query-p1-16-trake` (mất trắng lượt 1).
- **Evidence:** `runs/ui_export_20260821-143226_ws_6-0db71d/submission/query-p1-16-trake.csv` dòng 1 = `L24_V043,6820,8867,15500`; ledger `validation` vẫn ghi PASS.
- **Root cause nghi ngờ:** validator kiểm số dòng và định dạng chung, không đối chiếu độ rộng dòng với `n_events` của manifest.
- **Module:** `backend/api/aic_workspace_routes.py` (đường validate/pack), `backend/aic/query_intake.py`.
- **Success criterion:** pack **fail** khi bất kỳ dòng TRAKE nào có số ID ≠ `n_events`.

### P0-2 — Phân rã sự kiện TRAKE bỏ sót dòng bối cảnh không nhãn

- **Triệu chứng:** dòng "Đoạn video bắt đầu bằng…" mô tả một khoảnh khắc nhưng không có nhãn `E…` nên không được tính vào `n_events`.
- **Evidence:** đề gốc `SOTUYEN1-bo-de-thi/query-p1-16-trake.txt` có 1 dòng bối cảnh + `E1 E2 E3`; BTC yêu cầu **4** frame.
- **Bất đồng đã biết:** `scripts/aic_import_btc_package.py:185` đếm `len(events_vi)` vs `backend/aic/query_intake.py:175-190` bắt buộc `E1…En`.
- **Success criterion:** import suy ra `n_events` đúng cho đề có dòng bối cảnh, hoặc **bắt buộc người xác nhận** `n_events` trước khi khoá.

### P0-3 — Chiến lược nộp lại sai: hoán vị không đổi điểm

- **Triệu chứng:** 50 phút của lượt 2 tạo ra 4 file hoán vị + 1 file sửa.
- **Evidence:** diff ZIP (§13) + công thức bậc thang (§14.1).
- **Fix hướng:** trước khi nộp lại, **kiểm tra tập 100 có đổi không**; nếu chỉ hoán vị thì **cảnh báo là vô ích**, trừ khi vượt mốc 1/5/20/50/100.
- **Success criterion:** UI/pack báo rõ "N câu chỉ đổi thứ tự — không ảnh hưởng R@k".

### P1-1 — Không lưu ứng viên gốc của từng arm

- **Triệu chứng:** không thể trả lời "arm nào tìm ra đáp án rồi bị fusion đánh rơi".
- **Evidence:** `search_meta.arms` chỉ có `{name,label,ok,slots,elapsed_ms,vector_lang,chunking}`; không có danh sách candidate.
- **Fix:** ghi top-N thô của mỗi arm vào artifact (có thể chỉ khi bật cờ debug).
- **Success criterion:** với 9 case regression, tính được recall từng arm.

### P1-2 — Ranking đặt ứng viên đúng quá sâu ở truy vấn hành động

- **Affected:** p1-7 (91), p1-17 (87), p1-21 (80), p1-8 (47), p1-14 (36), p1-3 (12).
- **Evidence:** ledger `rank` events, §15.
- **Experiment đề xuất:** chạy lại 25 query offline với biến thể query EN nhấn giai đoạn hành động; đo hạng của frame người đã chọn.
- **Success criterion:** frame người chọn vào **top-5** ở ≥7/11 câu.

### P1-3 — Đa dạng video quá thấp ở một số câu

- **Affected:** p1-16 (2 video), p1-24 (10 video, 63/100 cùng một video), p1-10 (53/100), p1-4 (top-5 chỉ 1 video).
- **Rủi ro:** sai video ⇒ mất trắng cả 100 slot ⇒ 0.00 điểm.
- **Success criterion:** mỗi tier (top-5 / top-20) có ≥3 video khác nhau.

### P1-4 — Không có công cụ đọc chi tiết nhỏ trong UI

- **Affected:** p1-3, p1-9, p1-15, p1-17.
- **Fix:** nút zoom/OCR ngay trên slot đang xem.

### P2-1 — Kéo hạng làm mất dấu REVIEWED (p1-22, p1-25).
### P2-2 — Không cảnh báo đề trùng nhau (p1-8 vs p1-14 nộp hai frame khác nhau).
### P2-3 — Không lưu điểm/feedback BTC thành artifact ⇒ postmortem này thiếu ground truth.

---

## 26. Round 1 Regression Set

File: [`AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json`](AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json) — **9 case**.

| Query | Failure class | Rescue rank |
|---|---|---|
| query-p1-16-trake | trake-localization | — |
| query-p1-1-kis | suspected-retrieval-or-query-formulation | — |
| query-p1-2-kis | suspected-retrieval-miss | — |
| query-p1-3-qa | qa-answer + mapped-keyframe-sparsity | 12 |
| query-p1-7-kis | ranking-quality | 91 |
| query-p1-17-qa | ranking-quality | 87 |
| query-p1-21-kis | ranking-quality | 80 |
| query-p1-8-kis | ranking-quality | 47 |
| query-p1-14-kis | ranking-quality | 36 |

⚠ **Mọi `expected_ground_truth` đều là `NEEDS_GROUND_TRUTH`.** File này **không phải
oracle**. Chỉ dùng làm danh sách case để quan sát thay đổi hạng, cho tới khi có đáp án
thật của BTC.

---

## 27. Recommended Search Experiments

Tất cả chạy **offline** trên corpus + 25 query của Round 1. Không sửa production.

1. **E1 — Đo lại hạng của frame người đã chọn.** Với 11 câu có `rank` event, chạy lại
   search y hệt và tính hạng frame cuối cùng người chọn. Cho baseline định lượng cho
   "ranking đặt quá sâu".
2. **E2 — Biến thể query cho truy vấn hành động.** Với p1-5, p1-7, p1-8, p1-14: viết
   lại EN nhấn *giai đoạn* ("being poured in", "still boiling", "already arranged").
   Đo dịch chuyển hạng.
3. **E3 — Recall từng arm.** Bật lưu candidate thô từng arm; đo xem arm nào tìm được
   frame người chọn và fusion có đánh rơi không.
4. **E4 — Ép đa dạng video.** Áp trần "≤N frame/video trong top-20"; đo ảnh hưởng lên
   hạng frame người chọn của 11 câu.
5. **E5 — TRAKE: dò lại video.** Với đề p1-16, chạy TRAKE trên nhiều biến thể event EN
   và xem tập video ứng viên có thoát khỏi `{L24_V043, L24_V024}` không.
6. **E6 — Mapped-keyframe coverage.** Thống kê khoảng cách giữa 2 keyframe liên tiếp
   toàn corpus; định lượng bao nhiêu % "khoảnh khắc" là không nộp được dưới `mapped_only`.
7. **E7 — Đọc chi tiết nhỏ.** Thử OCR trên vùng cắt của p1-3/p1-9/p1-15/p1-17 để xem có
   tự động hoá được khâu đọc số không.

---

## 28. What Worked and Should Not Be Broken

Những thứ đã chứng minh là tốt — **đừng phá**:

| Hạng mục | Bằng chứng |
|---|---|
| **Round Workspace là nguồn sự thật** | Toàn bộ postmortem này tái dựng được từ `workspace.json` + `ledger.jsonl`. Không có nó thì không audit được gì. |
| **Decision Ledger ghi lý do** | 223 event, mỗi thay đổi có `from`/`to`/`source`/`reason`. Phân biệt được `human` vs `claude-agent`. |
| **Freeze pin hash, ledger cố ý không hash** | `freeze.json` ghi rõ *"deliberately not hashed: this file is still being appended to"*. Trung thực. |
| **Waiver bắt buộc ghi lý do** | 10 câu chưa soi vẫn nộp được nhưng lý do nằm trong ledger. |
| **`upload_ready=false` khi chưa đủ REVIEWED** | Hệ thống không tự gắn nhãn sẵn sàng. |
| **Per-slot `arms` + `arm_ranks`** | Cho phép phân tích arm sau trận mà không cần chạy lại. |
| **Machine LOCK + server tự xác minh slot** | Không có vụ ranking bị sửa lén nào. |
| **Ổn định runtime** | 25/25 search OK, 0 degraded, 0 collision, latency ổn định. |

---

## 29. Unresolved / Missing Evidence

| # | Thiếu gì | Chặn kết luận nào |
|---|---|---|
| 1 | **Ground truth per-query của BTC** | Không gán được `CONFIRMED_CORRECT`/`CONFIRMED_WRONG` cho 24/25 câu. Không tính được recall@k, không đo được arm nào tốt. |
| 2 | **Artifact điểm số** | 7.4 chỉ là lời khai, lại mâu thuẫn với "7.6" ở phiên trước. Mọi kết luận gắn con số tuyệt đối đều `SCORE_UNVERIFIED`. |
| 3 | **Log định dạng BTC** | Bằng chứng câu TRAKE bị loại chỉ nằm trong hội thoại. |
| 4 | **Thang điểm hiển thị** | Chưa xác minh "thang 10 = trung bình × 10" ⇒ chưa chốt được "0.08 < bước hiển thị 0.1". |
| 5 | **Public/private split 2026** | Chưa biết điểm live có tính trên toàn bộ ground truth không. |
| 6 | **Candidate thô từng arm** | Không trả lời được "fusion có đánh rơi đáp án không". |
| 7 | **Thời điểm upload thật** | Chỉ suy được khoảng. |
| 8 | **Đáp án đúng của p1-3** | Không đọc được mặt cân dù đã giải mã + phóng to + autocontrast ở 9 mốc. |

**Hành động ưu tiên số 1 cho phiên sau:** xin/lưu lại **breakdown per-query của BTC**.
Không có nó, mọi tối ưu search đều là bắn trong bóng tối.

---

## 30. NEXT AGENT START HERE

### A. Kiến trúc lúc thi (rất ngắn)

UI-only operator console. Import 25 `.txt` của BTC vào **Round Workspace** →
mỗi câu điền `search_text_en` → `POST /api/aic/search` chạy **3 arm song song**
(`arm1` VinAI EN→CLIP+objects, `arm2` VinAI EN→SigLIP2-so400m, `arm3`) →
fusion → 100 slot → **Machine LOCK** (client tính slot, server xác minh lại) →
người soi/kéo hạng/ký REVIEWED → **Freeze** (pin sha) → **Pack** → ZIP 25×100 dòng.
TRAKE đi đường riêng: **chỉ arm2**, mỗi slot mang `frame_ids` gồm `n_events` frame.

### B. Kết quả thi

- Submission 1 = **7.4** `SCORE_UNVERIFIED`
- Submission 2 = **7.4** `SCORE_UNVERIFIED`
- ⚠ Phiên trước operator từng nói **7.6/7.6**. Cần xác minh.

### C. Vấn đề đã xác nhận

1. TRAKE lượt 1 sai định dạng (3 ID thay vì 4) → mất trắng. Validator không bắt.
2. Lượt 2 gần như trùng lượt 1: 20/25 file giống hệt, 4 file hoán vị thuần.
3. Ranking đặt ứng viên đúng rất sâu: người phải cứu từ hạng 91/87/80/47/36.
4. 10/25 câu không kịp soi.
5. Ảnh keyframe BTC ≠ frame giải mã ở gần điểm cắt cảnh.
6. `mapped_only` + keyframe thưa ⇒ có khoảnh khắc **không thể nộp**.

### D. Vấn đề chưa giải quyết

Xem §29. Quan trọng nhất: **không có ground truth per-query**.

### E. Query nên debug trước

Theo thứ tự: `p1-16-trake` → `p1-7` → `p1-17` → `p1-21` → `p1-1` → `p1-2` → `p1-3`.

### F. Artifact cần mở (đường dẫn thật)

```
runs/d1/workspaces/ws-20260821-123706-0db71d/workspace.json
runs/d1/workspaces/ws-20260821-123706-0db71d/ledger.jsonl
runs/d1/workspaces/ws-20260821-123706-0db71d/freeze/freeze.json
runs/ui_export_20260821-143226_ws_6-0db71d/submission.zip      # lượt 1
runs/ui_export_20260821-152259_ws_6-0db71d/submission.zip      # lượt 2
runs/d1/manifest.jsonl
runs/d1/btc_src/                                               # bản sao đề
C:/Users/Admin/Downloads/SOTUYEN1-bo-de-thi/                   # đề gốc BTC
data/map-keyframes-aic25-b1/map-keyframes/*.csv
docs/Reports/AIC_BTC_Round1_Query_Forensics_2026-08-21.csv
docs/Reports/AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json
```

### G. Module cần đọc

```
backend/api/aic_routes.py                 # /api/aic/search, EXPORT_ROOT (dòng 63)
backend/api/aic_workspace_routes.py       # review/lock/freeze/pack (pack ép upload_ready ~dòng 1329)
backend/aic/query_intake.py:175-190       # ràng buộc E1..En
backend/aic/scoring.py                    # r_at_k, final_score, score_query
backend/aic/keyframes.py:39-51            # pattern tên file keyframe
backend/aic/workspace.py:99-103           # workspace_root
scripts/aic_import_btc_package.py:185     # n_events = len(events_vi)  <-- bất đồng
frontend/src/aic/reviewFrame.ts:103-135   # loadMachineSlots
frontend/src/aic/useWorkspace.ts:272-292  # move / promoteToTop
scripts/aic_contact_sheet.py              # dùng --center-frame/--radius, KHÔNG dùng --start/--end
```

### H. 7 experiment đầu tiên

Xem §27 (E1…E7). Bắt đầu bằng **E1** (đo lại hạng frame người đã chọn) — rẻ nhất và
cho baseline định lượng ngay.

### I. Không được phá

Xem §28. Tóm tắt: Round Workspace là nguồn sự thật, Ledger ghi lý do,
Freeze pin hash, waiver bắt buộc có lý do, `upload_ready=false` khi chưa đủ REVIEWED,
per-slot `arms`/`arm_ranks`, và Machine LOCK có server xác minh.

---

## 31. Nghiệm thu từng subsystem

| Subsystem | Verdict | Bằng chứng |
|---|---|---|
| BTC intake (nhận đề) | **PASS** | 25/25 file import lúc 19:37:06 |
| Round Workspace | **PASS** | tái dựng được toàn bộ phiên từ `workspace.json` |
| Import `.txt` | **PASS WITH ISSUES** | OK 25/25 nhưng suy `n_events` sai cho TRAKE (P0-2) |
| Per-query Search | **PASS** | 25/25, 0 degraded, latency 486–3447 ms |
| Retrieval arm1 | **PASS WITH ISSUES** | có mặt ở top-1 chỉ 13/25 |
| Retrieval arm2 | **PASS** | mạnh nhất, 20/25 |
| Retrieval arm3 | **PASS** | 18/25 |
| Fusion | **PASS WITH ISSUES** | bất đồng arm rất cao; ứng viên đúng bị đẩy sâu (P1-2) |
| Machine LOCK | **PASS** | 27 lock, server xác minh, không sự cố |
| UI review | **PASS WITH ISSUES** | 15/25 câu trong 82 phút; thiếu công cụ zoom/OCR (P1-4) |
| Centering | **PASS WITH ISSUES** | có chạy nhưng chỉ 3 slot được duyệt, đều `X→X` |
| Collision | **PASS** | 0 collision, 0 blocker |
| Q&A | **PASS WITH ISSUES** | 4/4 có đáp án đã ký; p1-3 không đọc được số |
| TRAKE | **FAIL** | sai định dạng lượt 1; E2/E4 sai; đa dạng 2 video |
| Overview / Ledger | **PASS** | 223 event có `from`/`to`/`source`/`reason` |
| Freeze | **PASS** | pin sha, ghi rõ file nào cố ý không hash |
| Pack | **PASS** | 25×100 dòng cả hai lượt |
| Validate | **FAIL** | không bắt lỗi độ rộng dòng TRAKE (P0-1) |
| Recovery | **PASS** | discard lock → sửa event → search lại → re-lock chạy sạch lúc 21:38 |
| Operational workflow | **PASS WITH ISSUES** | máy 2 phút, người 82 phút/15 câu → nghẽn ở người |
| Score capture | **FAIL** | không lưu điểm/feedback BTC thành artifact (P2-3) |

---

## 32. Final verdict

```
ROUND 1 POSTMORTEM COMPLETE — ROOT CAUSES PARTIALLY IDENTIFIED
```

Đã đủ để agent sau bắt đầu debug Search mà không cần hỏi "hôm qua xảy ra chuyện gì":
có timeline, có code state chính xác, có artifact path, có 9 case regression, có
P0/P1/P2 và 7 experiment.

**Chưa** lên mức `READY FOR SEARCH IMPROVEMENT` vì thiếu **ground truth per-query**:
không có nó thì không đo được cải thiện, và mọi kết luận "câu này sai" vẫn là
`SUSPECTED_WRONG` chứ không phải sự thật.
