# Sẵn sàng cho vòng sơ tuyển 21/8 — báo cáo cuối

> Viết 2026-08-12, sau khi thực hiện plan *"Rà soát Problem.md + PlanCompetition.md
> → việc còn phải làm trước 21/8"* (Track A/B/C/D). Mọi số trong tài liệu này là **đo
> thật trên máy này hôm nay**; chỗ nào không đo được thì ghi `BLOCKED_EXTERNAL`,
> `PENDING_MANUAL` hoặc `UNVERIFIED`, không suy đoán.
>
> **Còn 9 ngày** tới 19g30 ngày 21/8.

---

## 1. Base / HEAD / môi trường

| | |
|---|---|
| Nhánh | `Cuong/aic-prelim-r1` (upstream `origin/Cuong/aic-prelim-r1`) |
| HEAD lúc bắt đầu | `427020f` — *chore(aic): put the BTC-real run under the evidence checksum gate* |
| Rebase lên | `74a1de8` (merge PR #62 — đồng đội sắp xếp lại `docs/Reports`, archive 21 file) trước khi push |
| Commit | 8 commit, rebase lên `74a1de8`, đã push lên `origin/Cuong/aic-prelim-r1` (PR #61). **Không merge.** |
| Python | 3.14.2 (`.venv`) · numpy 2.4.5 · **cv2 4.13.0** |
| ruff | **0.15.13 cục bộ** ⚠️ CI ghim **0.16.1** — xem §10 |
| Node / npm | v24.14.1 / 11.11.0 |
| OS | Windows 11 (10.0.26200) |

**Máy đo được (A1, `Get-CimInstance`, không phải thông số nhớ):**

| | |
|---|---|
| RAM | **31,6 GB** (33.945.935.872 B) → **qua cổng ≥16 GB**, chạy được fusion 3 nhánh |
| CPU | Intel Core Ultra 5 125H — 14 nhân / 18 luồng |
| GPU | Intel Arc (tích hợp), 2 GB — **không phải GPU rời**; prep nặng vẫn cần máy thuê |
| Đĩa vật lý | **một** ổ NVMe 953,9 GB (UMIS RPJYJ1T24MLR1HWY) |
| Phân vùng | `C:` 299,8 GB (**còn 3,7 GB** 🔴) · `D:` 652,1 GB (còn 469,3 GB) |

🔴 **Ba đính chính với plan** — plan viết "`C:` còn 0,2 GB, `E:` còn 42,2 GB, máy này
không có ổ `D:`". Trên máy đang chạy hôm nay: **có ổ `D:` với 469,3 GB trống**, và
**không có ổ `E:`**. Nhưng `D:` là **phân vùng của chính ổ NVMe trong máy**, chứa tài
liệu cá nhân — **không phải cái SSD 512 GB**. `Get-PhysicalDisk` thấy **đúng 1 ổ**.
Chỗ trống 469 GB trên `D:` *đủ* để chứa video batch 1 (77,3 GB) nếu team quyết dùng
tạm. Và `C:` chỉ còn **3,7 GB** trong khi `runs/` (nơi ghi ZIP bài nộp) nằm trên `C:`
— **phải dọn trước 21/8**.

⚠️ **Hai đính chính ngược lại, sau khi rebase lên `74a1de8`** (đồng đội push
`TRANG_THAI_DOI.md` cùng ngày):

1. **SSD 512 GB đã về tay** (đồng đội xác nhận 12/8). Bản nháp trước của mục này
   viết "chưa mua/chưa lắp" — sai. Sự thật đo được hẹp hơn: **chưa gắn vào máy này**
   tại thời điểm chạy `Get-PhysicalDisk`.
2. **Máy này CHÍNH LÀ máy thi.** `TRANG_THAI_DOI.md` §2 ghi "Máy 32 GB (đồng đội) —
   máy chủ lực đêm thi, ✅ xác nhận 12/8/2026", và cấu hình khớp từng dòng với những
   gì đo được ở đây. Mục `PENDING_MANUAL` "chưa biết máy này có phải máy thi không"
   đã **bỏ** — nó đã được trả lời ở file khác.

---

## 2. Track A — frame-exact stack

### 2.1 SSD / video — `BLOCKED_EXTERNAL`

| Thứ | Trạng thái | Bằng chứng |
|---|---|---|
| SSD 512 GB rời | **đã về tay, chưa gắn vào máy này** | `Get-PhysicalDisk` → 1 ổ duy nhất; "đã về tay" theo [TRANG_THAI_DOI.md](TRANG_THAI_DOI.md) §2 |
| Video batch 1 (77,3 GB) | **không có** | `find` toàn `D:` với `L2?_V*.mp4` → 0 kết quả; `data/raw/` chỉ có 30 video mẫu |
| `data/keyframes` (~200 GB) | **không có** | thư mục không tồn tại |
| `map-keyframes` | ✅ **873/873** | `ls data/map-keyframes-aic25-b1/map-keyframes/*.csv \| wc -l` → 873 |
| `media-info` | ✅ **873/873** | 873 file JSON |

fps trong batch 1 (đo lại): **25.0 × 781 video · 30.0 × 61 · 29.97 × 30 · 26.44 × 1**
(`L24_V044`). Ba mức fps mà cổng A3 cần đúng là có thật trong dữ liệu.

### 2.2 A3 — `scripts/aic_frame_probe.py` + `backend/aic/frames.py`: **PARTIAL**

Đã có, chạy được, có test. Hai lệnh con:

* `probe` — giải mã một dải frame quanh một tâm, xuất JPEG + `{frame_idx, pts_time,
  nominal_time}`. `frame_idx` là **chỉ số nộp được**.
* `verify` — **cổng nghiệm thu**: giải mã tại `frame_idx` của một keyframe BTC rồi so
  với chính ảnh BTC phát.

Bốn quyết định thiết kế, tất cả để tránh một lớp lỗi cụ thể:

1. **fps lấy từ `map-keyframes`, không bao giờ từ container.** `cv2.CAP_PROP_FPS` trả
   về những gì muxer ghi; với NTSC là 29,969999… — đủ để lệch một frame sau vài phút,
   tức đúng bằng cả cửa sổ đáp án. Có test: CSV ghi 29.97 trong khi container ghi 25 →
   `probe` báo 29.97.
2. **Seek được *kiểm chứng*, không được tin.** `CAP_PROP_POS_FRAMES` là một *yêu cầu*;
   code seek xong hỏi lại đã đáp ở đâu, lệch thì tua về 0 đọc tuần tự, và **báo cho
   caller biết** đã chạy đường nào (`seek_exact`).
3. **`pts_time` đọc *sau* `read()`.** Đo trên file 25 fps: đọc trước `read()` cho
   240 ms cho frame 7 (= frame 6), đọc sau cho **280 ms = 7/25** — đúng. Bên cạnh nó
   luôn có `nominal_time = frame_idx/fps` và **ghi rõ là suy ra**, để hai số lệch nhau
   thì thấy được chứ không bị trung bình hoá.
4. **Cổng parity là *tương đối*.** Không đặt ngưỡng khoảng cách tuyệt đối (nó phụ
   thuộc chất lượng JPEG và cách BTC resize — hai thứ mình không biết). Câu hỏi là:
   *trong `[idx-5, idx+5]`, frame nào gần ảnh BTC nhất?* Phải là **offset 0**. Lệch
   một chỉ số thì kẻ thắng sẽ là ±1.

**Cổng parity với BTC: `UNVERIFIED` (không phải FAIL).**

```
$ .venv/Scripts/python.exe scripts/aic_frame_probe.py verify L21_V001 L25_V004 L24_V044 --keyframes 1,50,100
[frame_probe] BLOCKED: no source video for L21_V001, L25_V004, L24_V044 under data\videos —
set $AIC_VIDEO_DIR to the drive holding the BTC videos. Parity is UNVERIFIED, not passed.
exit=2
```

Exit **2** được tách khỏi exit 1 có chủ ý: 2 = *không đo được*, 1 = *đo rồi, sai*.

**Cái ĐÃ chứng minh được tại chỗ** — nửa còn lại của quy ước: *giải mã tại chỉ số N trả
về đúng frame thứ N*. Test dựng một video mp4v thật (frame `i` là xám đặc `10+8i`) rồi
đòi frame 13 và kiểm giá trị xám. Kèm **negative control**: đặt ảnh tham chiếu là frame
16 → cổng phải báo `best_offset == 3`, `matched == False`. Một cổng không thể fail thì
không chứng minh gì.

Chạy CLI đầy đủ trên fixture tự dựng (cả hai lệnh con, exit 0):

```
[frame_probe] 1/1 keyframes matched at offset 0 across fps [25.0]
  "best_offset": 0, "distance_at_0": 0.0,
  "distances": {"-2": 8.0, "-1": 4.0, "0": 0.0, "1": 4.0, "2": 8.0, ...}
  frame 13 → pts_time 0.52 = nominal_time 0.52   (khớp pts_time trong map CSV)
```

`tests/test_aic_frame_probe.py`: **33 test**, pass.

### 2.3 A4 — filmstrip trong operator UI: **PASS (ở mức code + test)**

| Thành phần | File |
|---|---|
| `GET /api/aic/filmstrip/{video_id}` | [backend/api/aic_routes.py](../../backend/api/aic_routes.py) |
| `GET /api/aic/videoframe/{video_id}/{frame_idx}` | ↑ (trả JPEG giải mã, có cache LRU 400 ảnh) |
| Dải chọn frame | [FrameReviewPanel.tsx](../../frontend/src/aic/components/FrameReviewPanel.tsx) §"Frame-exact (decoded)" |
| Logic ghi frame vào ô | [framePick.ts](../../frontend/src/aic/framePick.ts) — `pickFrame` + `slotsToAnswers` |
| Lưu trạng thái | `useOperatorRanking.setSlotFrame` → `localStorage`, như mọi thao tác khác |

Luồng: bấm `load ±2s` → server mở video gốc, giải mã dải quanh `frame_id` của ô đang
chọn → bấm một thumbnail → `frame_idx` **thật** ghi thẳng vào ô sẽ nộp; header hiện
`… · N frame-exact`, ô hiện nhãn "decoded frame". TRAKE chọn `E1…En` trước để nói đang
thay khoảnh khắc nào; **số frame trong bộ không đổi** (sai số frame = 0 điểm cả query).

Không tự chạy: giải mã 25 frame là mở file trên ổ ngoài và seek, tính bằng giây, trong
khi `j`/`k` được bấm liên tục.

**Parity UI → export** (`framePick.test.ts`, 12 test): chọn frame → `slotsToAnswers` →
payload `/export`. KIS `frame_id: 3017`; TRAKE `[105, 200, 311]` giữ đúng thứ tự và
đúng độ rộng; `eventIndex` ngoài phạm vi / `frame_id` âm / không nguyên → **trả nguyên
mảng cũ**, không sửa gì. Metadata keyframe cũ (`n`, `pts_time`, `keyframe_url`) bị xoá
khỏi ô — giữ lại là mô tả một frame khác với frame sẽ nộp.

**Route (`test_aic_filmstrip.py`, 16 test):** id không hợp lệ → 422/404 · thiếu video →
`available:false` + `reason` **nêu tên biến cần đặt** (không phải lỗi đỏ) ·
`radius` quá lớn → 422 · nhãn `frame_idx` của mỗi thumbnail phải khớp **pixel** mà
`image_url` của nó trả về (đây là ca hỏng duy nhất khiến màn hình trông đúng mà bài nộp
sai) · cache LRU: đuổi cũ trước, giữ mục vừa đọc, không lẫn giữa hai video cùng chỉ số.

### 2.4 🔴 Phát hiện khi cắm A4: cổng `--prequal` của chính mình chặn frame-exact

`--prequal` bật `mapped-only`, tức **từ chối mọi `frame_id` không phải keyframe BTC**.
Luật đó viết từ thời cách duy nhất tạo ra một id lạ là `--density` **bịa** ra. Một frame
người vừa giải mã và nhìn tận mắt là vật khác hẳn — nhưng cổng không phân biệt được, nên
toàn bộ A4 sẽ bị chính cổng của mình chặn ở bước cuối.

Sửa: thêm `--allow-decoded-frames`, **mặc định tắt**, chỉ chấp nhận id **nằm trong
khoảng frame của chính video đó**, và ghi mỗi dòng như vậy thành một WARNING **có tên**.

Chạy thật trên corpus 873 video (`data/aic_corpus`), frame 1326 nằm giữa hai keyframe
thật 1281 và 1371 của `L21_V001`:

```
# không cờ
[validate] INVALID -- 1 errors
  Row 2: [frame_id] L21_V001:1326 is not a mapped keyframe frame_id
exit: 1

# có cờ
[validate] OK VALID -- 2 rows
  WARN: q101: L21_V001:1326 is a decoded (non-keyframe) frame_id inside [0,37716] at row 2
exit: 0
```

Ngoài khoảng video (5000) thì **vẫn bị từ chối** kể cả khi bật cờ — có test.

### 2.5 A5 — **không làm**, đúng plan

Điều kiện kích hoạt (A4 xong trước 17/8 **và** Track B chỉ ra retrieval là chỗ mất
điểm chính) chưa đạt: Track B chưa có một GT thật nào để chỉ ra bất cứ điều gì.

---

## 3. Track B — bộ đo thật từ 88 câu BTC

Track B đã thực hiện ở lượt trước (commit `f80d259`…`427020f`); lượt này **chạy lại để
xác minh** và ghi số thật.

### 3.1 B1 — import: **88/88**

```
B1 queries_btc_real_2025.jsonl: 88 rows
   by type: {'kis': 71, 'trake': 7, 'qa': 10}
   by round: {'R1': 23, 'R2': 30, 'R3': 35}
```

Khớp **chính xác** dự kiến của plan (~71 KIS / 10 Q&A / 7 TRAKE). Per-round:

| | Đợt 1 | Đợt 2 | Đợt 3 | Tổng |
|---|---:|---:|---:|---:|
| KIS | 17 | 25 | 29 | **71** |
| Q&A | 3 | 3 | 4 | **10** |
| TRAKE | 3 | 2 | 2 | **7** |
| Tổng | 23 | 30 | 35 | **88** |

Đợt 1 đánh số tới 25 nhưng **thiếu #3 và #21** — đã xác minh:
`R1 nums: [1,2,4,…,20,22,23,24,25]`. Giữ nguyên văn BTC kể cả lỗi đánh nhãn.

### 3.2 B2 — dịch máy: **88/88**, không có tiếng Anh viết tay

118 chuỗi (88 query + context/event của TRAKE) qua đúng
`scripts/aic_translate_queries.py` (vinai-translate-vi2en-v2). 7/7 TRAKE có `events_en`
dịch **từng event riêng**. Mỗi dòng mang `provenance` ghi
`{query_source: btc_real_2025, language_of_record: vi, english_*: …}`.

### 3.3 B3 — triage: **found 7 / 88**

```
B3 triage: 88 rows; status: {'unsure': 81, 'found': 7}
   R1 only: {'unsure': 17, 'found': 6}  (n=23)
```

| id | video | loại bằng chứng |
|---|---|---|
| r1q04 | L26_V194 | `title_only` |
| r1q05 | L27_V014 | `title+engine` |
| r1q09 | L27_V013 | `title+engine` |
| r1q10 | L30_V017 | `title+engine` |
| r1q18 | L26_V012 | `title_only` |
| r1q20 | L26_V004 | `title+engine` |
| r2q18 | L30_V040 | `title+engine` |

🔴 **Ba điều phải đọc kỹ, không được đọc lướt:**

1. **`found` dựa trên tiêu đề `media-info`, KHÔNG dựa trên ảnh.** Không có
   `data/keyframes` thì không ai *nhìn* thấy gì. Mọi dòng đều mang
   `visual_verified: false`.
2. **`not_in_batch1 = 0` là một lời thú nhận, không phải kết quả.** Không có ảnh thì
   "câu này không nằm trong batch 1" là mệnh đề **không quyết được** — nên 81 câu còn
   lại đều là `unsure`, kể cả những câu gần như chắc chắn không có.
3. **6/23 câu Đợt 1** truy được — thấp hơn nhiều kỳ vọng "23 câu gần như chắc chắn dò
   được" của plan. Kỳ vọng đó suy từ luật 2025 ("đợt 1 chỉ dùng Batch 1"), không phải
   từ đo đạc, và nó **chưa được kiểm chứng**.

### 3.4 B4 — GT thật: **0/88** → `BLOCKED`

```
B4 gt_timestamps_btc_real.jsonl: 7 rows; with real t: 0
```

7 dòng là **phiếu điền sẵn** cho 7 câu `found`: có `video_id`, `youtube_duration`,
`_watch`, `_evidence` — và **`t: null`, `t_source: ""`**. File cố tình **không build
được** cho tới khi người mở video điền vào.

| | Q&A | TRAKE | KIS |
|---|---:|---:|---:|
| GT thật | **0 / 10** | **0 / 7** | **0** |

→ **Không có điểm BTC-real nào trong báo cáo này.** Trạng thái đánh giá:
**UNVERIFIED**. Điều này đúng theo plan: *"chỉ đánh giá BTC-real score khi GT thật tồn
tại"*.

Với A3 đã có, đường điền GT giờ **ngắn hơn hẳn**: mở video → `aic_frame_probe.py probe
<vid> --center-time <giây>` → đọc `frame_idx` thật thay vì ước lượng ±2 s.

### 3.5 B5 — hai cổng integrity: **PASS**, bắt được bộ cũ

Chạy thật lên file synthetic đã cách ly:

```
$ .venv/Scripts/python.exe scripts/aic_make_gt.py data/eval/synthetic_gt_timestamps_qa_trake.jsonl -o <tmp>
[aic_make_gt]   WARNING: q362: all 5 timestamps are exact multiples of 5s (40, 140, 250, 350, 450) …
… (14 query bị cảnh báo)
[aic_make_gt]   WARNING: corpus: 137/148 moments (93%) sit on the 5s grid -- expected ~20% …
[aic_make_gt]   PROBLEM: timestamp vector 20, 70, 130, 190, 250 shared by q363 (L26_V036), q374 (L26_V097)
[aic_make_gt]   PROBLEM: timestamp vector 40, 140, 250, 350, 450 shared by q361 (L27_V014), q362 (L27_V016)
[aic_make_gt]   PROBLEM: timestamp vector 100, 300, 500, 700, 900 shared by q369 (L25_V013), q371 (L21_V001)
[aic_make_gt]   PROBLEM: timestamp vector 150, 350, 550, 750, 950 shared by q367 (L21_V019), q368 (L22_V030), q370 (L22_V009)
[aic_make_gt] FAIL: 4 bad row(s); no output written
exit=1
```

`ls` file output → **không tồn tại**. Đây là điều kiện nghiệm thu cứng của plan.
Chiều ngược lại (không báo động giả trên GT hợp lệ) có test.
`tests/test_aic_make_gt.py` + `tests/test_aic_gt_variants.py`: **58 pass, 6 subtest**.

### 3.6 B6 — cách ly bộ 50 câu: **PASS**

7 file mang tiền tố `synthetic_`, không xoá file nào:
`synthetic_{aic_ground_truth_qa, aic_ground_truth_qa_trake, aic_ground_truth_trake,
gt_timestamps_qa_trake, queries_qa, queries_trake, query_manifest_qa_trake}.jsonl`,
kèm [SYNTHETIC_QUARANTINE.md](../../data/eval/SYNTHETIC_QUARANTINE.md).

---

## 4. Track C — vận hành

### 4.1 C1 — Codabench 2026: `BLOCKED_EXTERNAL`

Không có link/tài khoản/credential cho comp 2026. **Không tạo tài khoản** (luật 2025:
mỗi đội chỉ 1 tài khoản được nộp — tạo nhầm cái thứ hai là rắc rối thật), **không nộp
gì**. Cái duy nhất làm được là ghi lại nhịp 2025 từ comp **10187** vào
[rules digest §5](../Competition/aic2026_official_rules_digest.md) **và dán nhãn rõ là
lịch sử 2025**.

Đây vẫn là **việc rẻ nhất/lợi nhất còn lại**: chưa ai upload lên portal thật lần nào,
trong khi `Force_Last` + "nộp sai vẫn tiêu 1 lượt" khiến lần đầu tiên rất đắt.

### 4.2 C2 — pack chia sẻ giữa 2–3 operator: **PASS (code + test)**

[packFile.ts](../../frontend/src/aic/packFile.ts) + nút `↓ share pack` / `↑ import
pack` + ô `operator` trong UI. Ba tính chất, mỗi cái có test:

1. **Byte tất định** — cùng khối lượng công việc, khác thứ tự duyệt → **file giống hệt
   nhau** (sort theo `queryId`, key cố định thứ tự, timestamp là tham số chứ không phải
   `new Date()` bên trong). Hai gói so được bằng `diff`. Thứ tự **trong** một query là
   thứ hạng nộp → **không bao giờ sort**.
2. **Fail-closed** — một dòng hỏng thì **không nhập gì cả**. 14 ca hỏng: không phải
   JSON · mảng · JSON của người khác · sai `version` · rỗng · `queryType` lạ ·
   `frame_id` là chuỗi / âm / thập phân / `null` · tuple TRAKE lẫn chuỗi · thiếu
   `snapshotId` · `answers` rỗng · trùng `query_id`.
3. **Không ghi đè im lặng** — query cả hai cùng duyệt → vào `conflicts`, **giữ bản của
   máy nhận**, và hiện tên ra màn hình. Muốn lấy bản kia phải bấm thêm một nút riêng.

Quy tắc vận hành **giữ nguyên**: chỉ một người giữ quyền nộp.
⚠️ **Chưa diễn tập với người thật** → `PENDING_MANUAL` (xếp vào 18–19/8).

### 4.3 C3 — cổng môi trường: **PASS**

[`scripts/aic_env_check.py`](../../scripts/aic_env_check.py) — một lệnh, 6 nhóm kiểm,
**đọc tất cả từ env và từ chính file**, không hard-code máy nào. Chạy thật hôm nay:

```
[OK  ] official ruler          …\data\eval\query_manifest_btc.jsonl holds 100 queries, AIC_EXPECTED_QUERIES=100
[WARN] official ruler source   AIC_OFFICIAL_MANIFEST is unset — the built-in default is in use
[WARN] manifest content pin    AIC_OFFICIAL_MANIFEST_SHA256 unset — path + line count only
[OK  ] HF_HOME                 D:\hf-cache · 4 model repo(s) · 16.10 GB
[WARN] offline proof           not proven here — this script does not load the towers
[WARN] offline flags           set: none
[OK  ] corpus: data/aic_corpus_so400m_reshot   meta.json present
[OK  ] corpus: data/aic_corpus                 meta.json present
[WARN] videos (frame-exact)    0/25 sampled video ids resolve under data\videos
[WARN] disk: exports (runs/)   …\runs · 3.7 GB free
[WARN] disk: videos            data\videos · 3.7 GB free
[OK  ] disk: model cache       D:\hf-cache · 469.8 GB free

5 ok · 7 warn · 0 fail        exit=0
```

Hai cái bẫy trong plan đều được đóng bằng **hành vi**, không bằng đoạn văn:

* `AIC_EXPECTED_QUERIES` — script **đếm số dòng của chính manifest** và FAIL nếu lệch,
  kèm dòng sửa mang sẵn con số đúng (`set $env:AIC_EXPECTED_QUERIES="25"`). Test dựng
  đúng cấu hình chết người: manifest 25 câu + biến 100 → FAIL.
* `HF_HOME=D:\hf-cache` — **không còn là hằng số trong runbook**. Script đọc env, FAIL
  nếu chưa đặt hoặc trỏ vào thư mục không tồn tại; runbook §1.0b nói rõ `D:\hf-cache`
  là "giá trị của *máy đó*, không phải hằng số".

Script **không** giả vờ đã chứng minh khởi động offline — nó ghi WARN "not proven here"
và chỉ sang `aic_warm_cache.py --check` (cái thực sự nạp tower với `HF_HUB_OFFLINE=1`).
Có test cho chính điều đó. `tests/test_aic_env_check.py`: **17 test**, pass.

---

## 5. Track D — tài liệu đã sửa

| File | Sửa gì |
|---|---|
| [Problem.md](Problem.md) | Mục "đợt 6" mới: hoà giải `--density` (bị bác **đúng**, giữ default 1) với **frame-exact** (trần 30,8% vẫn còn nguyên, chỉ giải mã video mới phá được); **chốt một con số keyframe spacing = 2,16 s** kèm command tái lập; xoá claim `objects 7/873` (đúng là **873/873** từ 7/8 — file tự mâu thuẫn 5 ngày); P0-03 hạ phần *spec* xuống 🟢 nhưng **giữ burn-in portal là chặn**; Q-09 🟢 kèm nhãn "lịch 2025"; **Q-01 vẫn 🔴 hở** với bằng chứng KIS `[500,510]` vs Q&A `[800,900]` |
| [KeHoach_SoTuyen.md](KeHoach_SoTuyen.md) | ⚠️ Bản nháp đầu sửa `PlanCompetition.md`; file đó bị **archive** trong PR #62 cùng ngày, và luật `_archive/` là **không sửa nội dung bên trong**. Đã hoàn tác khỏi bản archive và chuyển nội dung về đúng chủ sở hữu mới: **§3.1 mới** (điều kiện của điểm tuyệt đối, bảng R@1 theo từng loại) + **5 dòng backlog** A2 / A3 / C1 / diễn tập pack / dọn ổ `C:` |
| [TRANG_THAI_DOI.md](TRANG_THAI_DOI.md) | Số đo máy 32 GB đo lại hôm nay (`C:` còn **3,7 GB** 🔴, `D:` 652,1/469,3 GB, `Get-PhysicalDisk` = **1 ổ** → SSD rời chưa gắn), và **512 GB đủ cho sơ tuyển** + bảng layout ổ (107 GB batch 1, ~180 GB cả hai batch) |
| [aic2026_official_rules_digest.md](../Competition/aic2026_official_rules_digest.md) | ⚠️ Bản nháp đầu thêm một §5 "Đối chiếu lịch sử 2025"; PR #62 đã có một §5 **tốt hơn** (gắn nhãn nguồn từng dòng, và cảnh báo đúng cái tôi suy sai — giờ thi 2026 là buổi tối, khác khung sáng 2025, nên **không được suy** độ dài cửa sổ). Đã **xoá hẳn §5 của tôi**; chỉ giữ lại dữ kiện họ chưa có, gộp vào **§5.2 của họ**: phân bố theo loại của 88 câu (71 KIS / 10 Q&A / 7 TRAKE, per-round) + cảnh báo 7/88 để không ai đọc kỳ vọng thành kết quả |
| [AIC_Operator_Runbook.md](AIC_Operator_Runbook.md) | §1.0 cổng môi trường một lệnh · §1.0b HF_HOME hết hard-code · §2.0 dùng `aic_env_check.py` để đối chiếu manifest · **§3.4 frame-exact** (kèm cảnh báo `--prequal` + `--allow-decoded-frames`) · **§4.0 hai–ba người duyệt, một người nộp** · §9 thêm 2 dòng checklist |

Mọi số 2025 chưa được BTC xác nhận cho 2026 đều mang nhãn **"lịch sử 2025"**.

---

## 6. Kết quả cổng kiểm (chạy thật hôm nay)

| Cổng | Lệnh | Kết quả |
|---|---|---|
| Backend test | `.venv/Scripts/python.exe -m pytest -q` | **783 passed · 1 skipped · 18 subtests · 178,38 s** — exit 0 |
| Lint | `ruff check backend/ scripts/ pipelines/ tests/` | `All checks passed!` — exit 0 |
| Format | `ruff format --check backend/ scripts/ pipelines/ tests/` | `178 files already formatted` — exit 0 |
| Compile | `python -m compileall backend scripts` | exit 0 |
| Frontend lint | `npm run lint` | exit 0 |
| Frontend test | `npm test` | **77 pass · 0 fail · 14 suite** |
| Frontend build | `npm run build` (`tsc -b && vite build`) | exit 0 |

Test **mới** của lượt này (đếm từng file, chạy riêng): `test_aic_frame_probe.py` **33**
· `test_aic_filmstrip.py` **16** · `test_aic_env_check.py` **17** ·
`test_aic_validate_prequal.py` **+5** (10 → 15) · `framePick.test.ts` **12** ·
`packFile.test.ts` **23**. Frontend 42 → **77**.

⚠️ **`test_aic_frame_probe.py` và `test_aic_filmstrip.py` sẽ SKIP trên CI**: job pytest
cài `pytest numpy fastapi pydantic pydantic-settings python-dotenv httpx` — **không có
opencv**, và cả hai file mở đầu bằng `pytest.importorskip("cv2")`. Chúng chạy đầy đủ
trên máy có venv. Muốn CI thật sự gác đường frame-exact thì phải thêm
`opencv-python-headless` vào job đó — **quyết định của Leader**, chưa làm.

---

## 7. `BLOCKED_EXTERNAL`

| # | Việc | Chặn bởi | Gỡ được khi |
|---|---|---|---|
| 1 | Video batch 1 (77,3 GB) | không có SSD/đĩa đã tải | team lắp SSD + tải từ sheet BTC |
| 2 | `data/keyframes` (~200 GB) | như trên | như trên |
| 3 | **Cổng parity A3** | (1) + (2) | có video + vài keyframe BTC → chạy `aic_frame_probe.py verify`, exit 0 |
| 4 | GT thật cho 7 câu `found` | (1) hoặc truy cập YouTube | người mở video điền `t` + `t_source` |
| 5 | Xác nhận 81 câu `unsure` | không có ảnh keyframe | (2) |
| 6 | Codabench 2026 | không có link/tài khoản | team lấy link, mở **một** tài khoản |
| 7 | Nộp thử phase thử nghiệm | (6) + authorization | phase mở (dự kiến ~14/8, **suy đoán**) |
| 8 | Trả lời BTC cho Q-01 | BTC | gửi thư (đã soạn, **chưa gửi**) |

## 8. `PENDING_MANUAL`

| # | Việc | Ai |
|---|---|---|
| 2 | **Dọn ổ `C:`** — còn 3,7 GB, `runs/` nằm trên đó | ai giữ máy |
| 3 | Điền `t`/`t_source` cho 7 dòng GT (giờ dùng được A3) | người annotate |
| 4 | Diễn tập chia sẻ pack 2–3 máy (runbook §4.0) | 2–3 operator, 18–19/8 |
| 5 | Chốt ai giữ quyền nộp | team |
| 6 | Gửi thư BTC (Q-01) | Leader |
| 7 | Quyết có thêm opencv vào CI để gác frame-exact | Leader |
| 8 | Quyết vị trí trùng của 3 phiếu đề (`docs/Competition/…` vs `data/eval/Đợt*.txt`) | Leader |

## 9. Q-01 và các dữ kiện 2026 chưa xác nhận

| Mã | Câu hỏi | Trạng thái |
|---|---|---|
| **Q-01** | `[s,e]` rộng bao nhiêu cho KIS và Q&A | 🔴 **VẪN HỞ**. PDF BTC cho **KIS `[500,510]` = 11 frame** nhưng **Q&A `[800,900]` = 101 frame**; chỉ TRAKE có phát biểu chung ("thường dưới 10 frame"). Nếu KIS thật cũng hẹp → **KIS cũng dính trần ~31%** và Track A thành bắt buộc cho 81% số câu |
| Q-06 | thuật toán khớp answer Q&A | 🔴 hở — luật 2025 tự mâu thuẫn (chuỗi chính xác vs ngữ nghĩa) |
| Q-07 | batch 2 | 🔴 chưa có thông tin 2026 |
| — | độ dài mỗi đợt / số lượt / lượt cuối hay tốt nhất | 🔴 **chưa xác nhận cho 2026**; chỉ có lịch 2025 (3–4 giờ, 3 lượt, `Force_Last`) |
| — | nền tảng + định dạng file nộp 2026 | 🔴 PDF 6 trang **không nói một chữ nào**; adapter hiện dựng theo spec 2025 |
| — | phase thử nghiệm 2026 mở ngày nào | 🟡 **suy đoán ~14/8** từ khoảng cách 7 ngày của 2025 |

**Đã xác nhận cho 2026** (không được lẫn vào bảng trên): công thức `Final Score`; Q&A
khớp *ngữ nghĩa*; TRAKE `[sⱼ,eⱼ]` "thường dưới 10 frame"; không có AVS; data đợt 1 là
batch 1 của AIC 2025; **ngày giờ 19g30 các ngày 21/8 · 28/8 · 4/9**.

## 10. Rủi ro P0/P1 còn lại

| # | Mức | Rủi ro | Giảm thiểu |
|---|---|---|---|
| 1 | **P0** | **Không có video → không có frame-exact → không có GT thật → không đo được gì trên đề thật.** Cả ba tầng cùng chặn bởi một thứ | Tải video là long pole; code đã chờ sẵn, chỉ cần `AIC_VIDEO_DIR` |
| 2 | **P0** | Quy ước `frame_id` **chưa từng được đối chiếu với ảnh BTC**. Nếu lệch 1, mọi bài nộp từ trước tới nay trỏ sai frame | Cổng `verify` đã viết xong; chạy trong 10 phút đầu tiên sau khi có video |
| 3 | **P0** | Chưa ai upload lên portal thật; `Force_Last` + nộp sai vẫn tiêu 1 lượt | C1 + nộp thử ngay ngày phase mở |
| 4 | **P0** | Q&A đang **0,0000** vì `answer_text=""` — cần người đọc frame rồi gõ | A4 mở được đường đó, nhưng vẫn cần video |
| 5 | **P1** | Ổ `C:` còn **3,7 GB**, `runs/` ghi ZIP lên đó | dọn trước 21/8 (`PENDING_MANUAL` #2) |
| 6 | **P1** | `AIC_EXPECTED_QUERIES=100` gặp gói 25–35 câu → cổng từ chối bài thật | `aic_env_check.py` FAIL ngay, kèm số đúng |
| 7 | **P1** | Pack chia sẻ **chưa diễn tập người thật** | buổi 18–19/8 |
| 8 | **P1** | CI **không** chạy test frame-exact (thiếu opencv) → hồi quy đường này lọt qua PR | thêm `opencv-python-headless`, hoặc chấp nhận và ghi rõ |
| 9 | **P1** | ruff cục bộ **0.15.13** vs CI **0.16.1** — format có thể khác | chạy lại `ruff format --check` bằng đúng bản CI trước khi push |
| 10 | P1 | Điểm **sẽ tụt** khi đo lại trên GT thật (0,5240 đo trên GT tự làm) | đó là điểm thật lộ ra, **không** nới cửa sổ GT để chữa |

---

## 11. Kết luận sẵn sàng cho 21/8

# `PARTIAL`

**Vì sao không phải `READY_WITH_RISKS`:** ba đường tới hạn đều **chưa có bằng chứng
chạy thật**, không phải "có rủi ro đã biết".

* **frame-exact** — code xong, test xong, nhưng cổng quyết định (ảnh giải mã ≡ keyframe
  BTC) là `UNVERIFIED` vì không có video. Chưa ai chứng minh quy ước `frame_id` của đội
  đúng.
* **operator** — đường frame-exact và pack chia sẻ **chưa từng có người thật chạy qua**.
* **submission** — **chưa ai upload lên portal thật một lần nào**, và luật `Force_Last`
  làm lần đầu tiên trở nên rất đắt.

**Vì sao không phải `BLOCKED`:** đường nộp bài cũ vẫn nguyên vẹn và có cổng —
`/api/aic/export` + packer + hai validator + cổng danh tính manifest, 781 test xanh,
lint/format sạch. Nếu 21/8 tới mà video vẫn chưa về, đội **vẫn nộp được** bằng lưới
keyframe BTC; cái mất là trần TRAKE (~30,8%/event), Q&A vẫn 0,0000, và không có bộ đo
thật nào để biết mình đang ở đâu.

**Ba việc đổi được verdict, theo đúng thứ tự:**

1. **Lắp SSD + bắt đầu tải video hôm nay.** Đây là long pole duy nhất; mọi thứ khác đã
   chờ sẵn.
2. **Chạy `aic_frame_probe.py verify` trong 10 phút đầu sau khi có video.** Nếu nó
   FAIL, mọi bài nộp từ trước tới nay lệch chỉ số — cần biết ngay, không phải tối 21/8.
3. **Lấy link Codabench + nộp thử ngay ngày phase mở.** Rẻ nhất, đóng được rủi ro đắt
   nhất.

---

*Không upload bài nộp. Không gửi thư BTC. Đã push lên nhánh làm việc theo yêu cầu
riêng; **không merge** — đó là quyết định của Leader.*
