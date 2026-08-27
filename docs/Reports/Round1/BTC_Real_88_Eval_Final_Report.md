# Bộ eval từ 88 câu đề BTC thật — báo cáo thực thi

> Nguồn nhiệm vụ: một file kế hoạch phiên làm việc ngoài repo
> ("Dựng bộ eval từ 88 câu đề BTC thật (R1/R2/R3)"), Bước 0 → Bước 8 — không
> commit vào repo, chỉ tồn tại trong phiên tạo ra báo cáo này.
> Báo cáo ghi **cái đã chạy**, kể cả chỗ kế hoạch đoán sai và chỗ không làm được.
>
> 🔴 **Đính chính 2026-08-12 — mẫu số đúng là 88/90, không phải 88/88.**
> Đánh số trong `docs/Competition/btc_queries_2025/`: R1 tối đa **25** (đội thu
> được 23, thiếu số 3 và 21), R2 = 30/30, R3 = 35/35 → tổng phát ra **90 câu**,
> đội có **88**. §2 dưới in "R1 = 23 ✅" — 23 đúng, nhưng là 23/**25**, không
> phải đủ 100%. Thống kê tính trên mẫu 88 (36/88 > 55 từ, 0/88 nhắc logo…) vẫn
> đúng như đã đo, chỉ cần đọc mẫu số là 88/90 phiếu thu được.
>
> **Kết quả một dòng:** 88 câu đề thật đã vào repo với provenance đầy đủ và đã
> dịch máy đúng đường ống production; **7/88** câu truy được về một video batch-1
> có bằng chứng metadata **độc lập với engine**; **0/88 câu có GT thật**, vì trong checkout này **không
> ai xem được một khung hình nào** — không có ảnh keyframe, và trình duyệt không
> render được video. Bộ eval BTC-real vì thế **chưa đo được điểm**. Đó là kết
> quả trung thực, không phải kết quả xấu che giấu.

---

## 1. Base / HEAD / branch

| | |
|---|---|
| Branch | `Cuong/aic-prelim-r1` |
| HEAD lúc bắt đầu và lúc kết thúc | `f50c450` |
| Trạng thái | **chưa commit** — toàn bộ thay đổi nằm trong working tree (CLAUDE.md: "Commit/push CHỈ khi được yêu cầu") |
| Python | 3.14.2 (`.venv`) |
| OS | Windows 11, PowerShell |

Nguồn đề: `R1.txt` / `R2.txt` / `R3.txt` copy nguyên bản vào
`docs/Competition/btc_queries_2025/`.

| File | SHA256 | Bytes |
|---|---|---|
| `R1.txt` | `AA8FE36F1CED87A293B6F757A962838BA32F70E2975A2ED8A101D3DEB6C308FF` | 9 096 |
| `R2.txt` | `0687D9A611664CA5115DA704965A661F9DE3B74D73E08E1DD8E2639EED8FA06F` | 11 187 |
| `R3.txt` | `F569B64335E0D997491F00C1574AF433DE4A818F7B87F7D061DBD433CFAC2C11` | 9 788 |

---

## 2. Bước 1 — Import 88 câu

```powershell
$env:PYTHONUTF8="1"; .\.venv\Scripts\python.exe scripts\aic_import_btc_real.py `
  -o data\eval\queries_btc_real_2025.jsonl        # exit 0
```

```
[import] wrote data\eval\queries_btc_real_2025.jsonl (88 questions)
[import] by type: kis=71, qa=10, trake=7
[import] length in Vietnamese words: min=16, median=51.0, max=132, >55 words: 36/88
[import] NOTE: the plan predicted kis=75, qa=6, trake=7 -- the sheets support the
         counts above instead. Not coerced; see the audit list.
```

| | Kế hoạch dự đoán | Đo được |
|---|---|---|
| Tổng | 88 | **88** ✅ |
| Theo đợt | — | R1 = 23, R2 = 30, R3 = 35 ✅ |
| TRAKE | 7 | **7** ✅ |
| Q&A | 6 | **10** ⚠️ lệch |
| KIS | 75 | **71** ⚠️ lệch |

### 2.1 Vì sao Q&A là 10 chứ không phải 6 — lệch có bằng chứng, không tự lách

Kế hoạch đưa quy tắc phân loại `có "Hỏi:" / "hãy cho biết" → qa`. Áp **đúng
nguyên văn** quy tắc đó lên 88 câu chỉ ra **1** câu (`Hỏi:` có dấu hai chấm
không xuất hiện lần nào; `hãy cho biết` khớp đúng `r3q20`), nên con số 6 trong
kế hoạch không tái lập được bằng chính quy tắc kế hoạch đưa ra.

Phân loại thực tế dùng dấu hiệu tường minh và **ghi lại đoạn văn bản đã quyết
định** vào trường `type_evidence` của từng dòng, để reviewer kiểm lại từng câu
mà không cần chạy lại gì:

| id | evidence |
|---|---|
| `r1q15` | `gì?` — *"Hỏi xã này có tên là gì?"* |
| `r1q19` | `gì?` — *"Hai câu thơ đó là gì?"* |
| `r1q22` | `gì?` — *"Hỏi tiêu đề của công thức nấu ăn (tên món ăn) này là gì?"* |
| `r2q03` | `hay_cho_biet` — *"Hảy cho biết đây là khu du lịch quốc gia tại địa điểm nào…"* |
| `r2q04` | `hay_cho_biet` — cùng văn bản với `r2q03` |
| `r2q21` | `mấy?` — *"Hỏi chữ số này là số mấy?"* |
| `r3q13` | `gì?` — *"Hỏi địa điểm tổ chức sự kiện này… là gì?"* |
| `r3q20` | `hay_cho_biet` — *"hãy cho biết tên của nghệ sĩ này?"* |
| `r3q32` | `dem_so_luong` — *"Đếm số lượng các 'miếng' trên vỉ nướng."* |
| `r3q35` | `gì?` — *"Tên của loại virus này là gì?"* |

Hai câu biên: `r2q03`/`r2q04` không có dấu `?` (câu hỏi kết thúc trong ngoặc
đơn) và `r3q32` ra lệnh đếm thay vì hỏi — cả ba vẫn đòi **một đáp án gõ vào**,
nên thuộc Q&A theo định nghĩa 3 loại của BTC. Không câu KIS nào bị nhận nhầm:
`r3q30` chứa dấu `?` nhưng là **ký hiệu chỗ trống** trong dãy lớp bánh, và bộ
lọc "từ để hỏi trong vòng 40 ký tự trước dấu `?`" loại nó ra đúng như thiết kế.

### 2.2 Toàn vẹn văn bản gốc

- **88/88** dòng có trường `raw` **xuất hiện nguyên văn** trong file nguồn
  (kiểm bằng phép so chuỗi con, 0 sai lệch).
- 22 143 / 22 665 ký tự của ba file (97,7%) nằm trong `raw`; phần còn lại là
  đầu câu hỏi (`1/`, `25 <Top 1 → Top 1> /`) và dòng trống.
- Lỗi đánh máy của BTC **giữ nguyên**, chỉ ghi chú: `r1q18` (`E1,E2,E2,E4`),
  `r2q22` (`E1,E2,E2`), `r2q03`/`r2q04` (BTC phát **cùng một đoạn văn hai lần**).
- Ghi chú `<found>` / `<Top 1 → Top 1>` trên phiếu được tách vào `sheet_marker`,
  không lẫn vào nội dung câu.

---

## 3. Bước 2 — Dịch máy VI→EN

```powershell
$env:PYTHONUTF8="1"; $env:HF_HOME="D:\hf-cache"; $env:HF_HUB_OFFLINE="1"
.\.venv\Scripts\python.exe scripts\aic_translate_btc_real.py `
  data\eval\queries_btc_real_2025.jsonl `
  -o data\eval\queries_btc_real_2025_vi2en_vinai.jsonl     # exit 0
```

```
[btc_real_nmt] 88 queries -> 118 strings to translate
[aic_translate] vinai on cpu, 118 queries ...
[aic_translate] wrote ...\output.jsonl in 406.3s (3.44s/query)
[btc_real_nmt] wrote data\eval\queries_btc_real_2025_vi2en_vinai.jsonl:
               88 queries, 7 TRAKE with 24 individually translated moments
```

**Trạng thái: PASS.**

- 88/88 dòng có `query_en` không rỗng; 0 dòng lệch số event.
- 118 chuỗi = 88 câu + 6 câu dẫn ngữ cảnh TRAKE + 24 event. **TRAKE dịch từng
  event riêng**, đúng cách `aic_trake.py` tiêu thụ (một vector mỗi khoảnh khắc).
- Provenance đồng nhất trên cả 88 dòng, một khối duy nhất:
  `{"query_source": "btc_real_2025", "language_of_record": "vi", "english":
  "machine translation, never hand-written", "model":
  "vinai/vinai-translate-vi2en-v2", "beams": 5, "script":
  "scripts/aic_translate_queries.py"}`.
- **Không viết tay một chữ tiếng Anh nào.** Dấu vết máy dịch còn nguyên trong
  output và đó là điều mong muốn: `r1q16` dịch *"múa lân"* thành *"The video
  dances a yellow black and white lion"*, và cùng câu đó dịch *"lân"* ở event 4
  thành *"unicorn"* trong khi event 1 dịch là *"lion"*. Đây chính là chất lượng
  đầu vào thật của hai arm chạy trên vector tiếng Anh.

---

## 4. Bước 3 — Triage 88 câu trên corpus batch 1

### 4.1 Cấu hình đo (đúng 3 arm production + RRF k=3)

```powershell
# 81 câu KIS+Q&A (aic_search từ chối type=trake, đúng thiết kế)
aic_search --queries-file runs\btc_real\queries_kisqa.jsonl --corpus-dir data\aic_corpus `
           --encoder clip --use-objects --density-plan 1,1,1,1,1 --top 100 -o arm1.csv   # exit 0
aic_search --corpus-dir data\aic_corpus_so400m_reshot --encoder auto ...  -o arm2.csv    # exit 0
aic_search --corpus-dir data\aic_corpus_so400m_reshot --encoder auto `
           --query-en-field query_vi --query-chunking mean ...            -o arm3.csv    # exit 0
aic_fuse arm1.csv arm2.csv arm3.csv --k 3 --top 100 -o fused.csv                         # exit 0
# 7 câu TRAKE
aic_trake runs\btc_real\queries_trake.jsonl --corpus-dir data\aic_corpus_so400m_reshot `
          --encoder auto -o trake.csv                                                    # exit 0
```

Coverage: 81/81 và 7/7, 0 problem. Artifact ở `runs/btc_real/`.

### 4.2 Kết quả

```powershell
.\.venv\Scripts\python.exe scripts\aic_btc_real_triage.py `
  -o data\eval\btc_real_triage.jsonl `
  --stage-gt data\eval\gt_timestamps_btc_real.jsonl    # exit 0
```

```
[triage] wrote data\eval\btc_real_triage.jsonl: 88 queries
[triage]   found            7/88  (kis=5, trake=2)
[triage]   not_in_batch1    0/88  (-)
[triage]   unsure          81/88  (kis=66, qa=10, trake=5)
[triage] visual_verified is False on every row — see the module docstring
```

| Status | KIS | Q&A | TRAKE | Tổng |
|---|---|---|---|---|
| `found` | 5 | **0** | 2 | **7 / 88** |
| `not_in_batch1` | 0 | 0 | 0 | **0 / 88** |
| `unsure` | 66 | 10 | 5 | **81 / 88** |

**Quy tắc `found`:** phải có một kênh bằng chứng **độc lập với engine** — title
`media-info` của chính BTC gọi tên một chủ thể **hiếm trong batch 1**. Title chỉ
"hợp lý" thì không đủ. Đây là quy tắc đã siết lại trong self-review và nó **hạ 2
dòng** từ `found` xuống `unsure` (§4.5).

### 4.3 Bảy câu `found` và bằng chứng của từng câu

| id | type | video | Bằng chứng (title BTC, số title khớp trong 873) | Hạng engine |
|---|---|---|---|---|
| `r1q04` | trake | `L26_V194` | **"MĂNG TÂY CHIÊN BIA XỐT CÁ NGỪ"** — 5 title có "măng tây", **chỉ 1 là món chiên**, và bốn khoảnh khắc mô tả đúng một lần tẩm bột chiên | **MISS** (ngoài top-100) |
| `r1q18` | trake | `L26_V012` | **"CỦ NĂNG OM NẤM CHAY"** — "củ năng" khớp **1/873** title | **MISS** (ngoài top-100) |
| `r1q05` | kis | `L27_V014` | "Một ngày làm nông dân **chăn dê**" — "chăn dê" khớp **1/873** | rank 1 (51 slot) |
| `r1q09` | kis | `L27_V013` | "Trăm Năm làng **Khóm**" (khóm = dứa) — khớp **1/873** | rank 1 (39 slot) |
| `r1q10` | kis | `L30_V017` | "Thanh âm diệu kỳ của trống **Hang-drum**" — khớp **1/873** | rank 1 (28 slot) |
| `r1q20` | kis | `L26_V004` | "**PANNA COTTA** KEM MUỐI" — khớp **1/873** | rank 1 (19 slot) |
| `r2q18` | kis | `L30_V040` | "Mái ấm của những chú **mèo** hoang" — "mèo" khớp **1/873** | rank 1 (14 slot) |

Mỗi dòng trong `btc_real_triage.jsonl` ghi `evidence_kind`
(`title+engine` / `title_only` / `inconclusive` / `none`), `evidence` (chuỗi lý
do), `engine_candidates` (3 video đầu kèm rank/slot/title), `youtube_url`,
`youtube_duration`, và **`visual_verified: false`**.

### 4.4 Hai phát hiện về hệ thống (không phải điểm số)

1. **Engine trượt hoàn toàn cả 2 câu TRAKE mà metadata chỉ đúng.** `r1q04` và
   `r1q18` — video đúng không nằm trong 100 slot nộp. Với TRAKE, sai video là
   **0 điểm tuyệt đối**, nên đây là lỗi nặng nhất có thể. Cả hai lần engine chọn
   một video **cùng nguyên liệu nhưng khác cách chế biến** (măng tây xào thay vì
   chiên; nấm kho mít non thay vì om củ năng).
2. **`not_in_batch1` không quyết định được.** Corpus batch 1 gồm 873 video:
   L21/L22 bản tin 60 Giây (60), L23 đua xe đạp (25), L24 lân sư rồng (43),
   L25 ôn thi (88), **L26 nấu ăn ViVU TV (498)**, L27 du lịch (16),
   L28/L29 Mê Kông (47), L30 Tuổi Trẻ (96). Không có ảnh để loại trừ, nên
   "không có trong batch 1" **không quan sát được** — kế hoạch kỳ vọng đo tỉ lệ
   này, và kỳ vọng đó **không thoả mãn được** với artifact hiện có.

### 4.5 Hai dòng bị hạ khỏi `found` trong self-review

Bản triage đầu có **9** dòng `found`. Self-review đếm lại số title khớp trong
873 video và hạ hai dòng:

| id | Từng gán | Vì sao hạ |
|---|---|---|
| `r1q12` | `L26_V200` "BÁNH RÁN TRÁI CÂY" | batch 1 có **12** title chứa "bánh rán", trong đó `L26_V131` và `L26_V279` là biến thể socola — cũng khớp chi tiết "rưới chocolate" của câu hỏi. Title **không** chỉ ra một video duy nhất. |
| `r3q01` | `L26_V176` "CÁ TRẮM KHO RIỀNG" | tín hiệu engine mạnh nhất cả bộ (DP dồn **100/100 slot** vào một video) nhưng "kho" khớp **41** title — không có kênh nào độc lập với engine. |

Cả hai vẫn giữ ứng viên và lý do trong `evidence` với
`evidence_kind: "inconclusive"`, nên thông tin không mất; chỉ trạng thái bị hạ.
Ghi lại ở đây vì đây đúng là kiểu số liệu dễ bị thổi lên nếu không đếm.

---

## 5. Bước 4 — GT thật

### 5.1 GT thật: **0 / 88 câu** — và vì sao

Kế hoạch (và `HuongDanViet30Query.md` §6) quy định `t` phải là **con số tự tua
và đọc trên YouTube**. Trong checkout này không có cách nào làm việc đó:

| Kênh | Trạng thái | Bằng chứng |
|---|---|---|
| Ảnh keyframe BTC (`data/keyframes`) | **không có** | `ls data/keyframes` → *No such file or directory*; `backend/aic/keyframes.py:13` đã ghi sẵn "a ~200 GB BTC download… not in this checkout" |
| Chụp màn hình trình duyệt | **BLOCKED** | `computer{screenshot}` → *"the Browser pane is not displayed, so the page is not compositing frames"* |
| Đọc khung hình qua canvas | **BLOCKED** | video element báo `readyState=4`, `currentTime` nhảy đúng, nhưng ảnh chụp tại **t=30 / 150 / 250 s giống hệt nhau từng byte** — decoder không sinh khung mới khi pane không hiển thị |
| Gửi khung hình sang collector cục bộ | **BLOCKED** | thao tác bị permission classifier từ chối; không tìm cách lách |
| ASR / OCR | **không phủ** | `data/asr`, `data/ocr` chỉ có 15 video mẫu W1, không phải 873 video AIC |

Điều **được xác nhận**: bản YouTube khớp bản cắt BTC —
`L21_V001` `video.duration = 1261.761` vs `media-info.length = 1262`;
`L26_V004` `294.401` vs `294`. Nghĩa là khi có người xem thật, timestamp đọc
trên YouTube **dùng được ngay**, không cần hiệu chỉnh.

⇒ **`GT thật: 0/88`. Trạng thái: `PENDING_MANUAL` (cần người xem video), không
phải "làm xong".** Không bịa một `t` nào.

### 5.2 Phiếu annotate đã dựng sẵn — 7 dòng, mọi `t` là `null`

`data/eval/gt_timestamps_btc_real.jsonl` (file **mới**, không trộn với GT cũ)
chứa 7 dòng `found`, điền sẵn đúng những gì máy được phép biết: `video_id`,
`youtube_duration` (từ media-info), `w: 2.0` cho KIS/Q&A, `w_frames: 4` cho
TRAKE, đúng số khoảnh khắc theo thứ tự BTC, `_watch` URL, `t_source` để trống.

Cổng chạy thật trên phiếu đó — **fail đúng như thiết kế**:

```
[aic_make_gt]   PROBLEM: line 1: r1q04: event 0 't' is null -- still awaiting annotation
... (7 dòng)
[aic_make_gt] FAIL: 7 bad row(s); no output written        exit 1
```

TRAKE GT thật **0/7**, Q&A GT thật **0/6** (theo cách đếm của kế hoạch; theo
phân loại thật là **0/10**).

### 5.3 Cổng toàn vẹn mới trong `aic_make_gt.py`

| Cổng | Mức | Bắt cái gì |
|---|---|---|
| Mọi `t` của một query nhiều khoảnh khắc đều là bội số 5 s | WARNING | vector timestamp sinh theo cấp số cộng |
| ≥ 50% toàn bộ khoảnh khắc rơi trên lưới 5 s (n ≥ 10) | WARNING | cả file được sinh chứ không annotate |
| Hai query **khác `video_id`** dùng chung một vector `t` (≥ 2 mốc) | **FAIL** | timestamp viết mà không mở video |
| `t` vượt quá `youtube_duration` | **FAIL** | số không thể đọc được từ video đó |
| Thiếu `t_source` / `youtube_duration` khi bật `--require-provenance` | **FAIL** | GT không nghiệm thu lại được |

Thiết kế có chủ đích để **không** báo động giả: một mốc lẻ trên lưới 5 s (5:40
là chỗ có thật trong video) không bị cảnh báo; hai query **cùng** video dùng
chung vector cũng không fail; hai câu KIS cùng `t = 900.0` trên hai video khác
nhau cũng không fail (chỉ vector ≥ 2 mốc mới tính).

### 5.4 HARD ACCEPTANCE — cổng bắt được đúng bộ GT cũ

```powershell
.\.venv\Scripts\python.exe scripts\aic_make_gt.py `
  data\eval\synthetic_gt_timestamps_qa_trake.jsonl -o out.jsonl      # exit 1
```

```
[aic_make_gt]   WARNING: q367: all 5 timestamps are exact multiples of 5s (150, 350, 550, 750, 950) ...
   ... (22 dòng WARNING per-query)
[aic_make_gt]   WARNING: corpus: 137/148 moments (93%) sit on the 5s grid -- expected ~20% ...
[aic_make_gt]   PROBLEM: timestamp vector 20, 70, 130, 190, 250 is shared by queries on different videos: q363 (L26_V036), q374 (L26_V097)
[aic_make_gt]   PROBLEM: timestamp vector 40, 140, 250, 350, 450 is shared by ...: q361 (L27_V014), q362 (L27_V016)
[aic_make_gt]   PROBLEM: timestamp vector 100, 300, 500, 700, 900 is shared by ...: q369 (L25_V013), q371 (L21_V001)
[aic_make_gt]   PROBLEM: timestamp vector 150, 350, 550, 750, 950 is shared by ...: q367 (L21_V019), q368 (L22_V030), q370 (L22_V009)
[aic_make_gt] FAIL: 4 bad row(s); no output written
```

**Bắt đúng cả 4 va chạm mà kế hoạch mô tả**, cộng tỉ lệ lưới 93%.

Kiểm ngược (không phá GT hợp lệ): cùng cổng đó chạy trên
`gt_timestamps_btc.jsonl` (100 câu) và `gt_timestamps.jsonl` (39 câu) → **exit 0,
không WARNING, không PROBLEM**.

Regression test: 19 test mới trong `tests/test_aic_make_gt.py`
(`MomentTimesTests`, `TimestampGridTests`, `TimestampCollisionTests`,
`ProvenanceTests`, `SyntheticGroundTruthIsCaughtTests`). Test cuối **đọc thẳng
file GT cũ đã cách ly** và khẳng định cả hai tín hiệu vẫn nổ — nên nếu ai đó gỡ
cổng, test đỏ ngay.

---

## 6. Bước 5 — Guide viết lại từ bằng chứng thật

`docs/Reports/HuongDanViet30Query.md` viết lại. Những gì đổi và số đo đứng sau:

| Quy tắc cũ | Đo trên 88 câu thật | Xử lý |
|---|---|---|
| "3–5 câu, **60–80 từ**, rất đều" | min 16 / Q1 39 / **trung vị 51** / Q3 70 / max 132; 24/88 câu ≤ 40 từ | thay bằng phổ thật |
| "77/100 câu > 55 từ ⇒ đừng viết ngắn" | **36/88 (41%)** | kết luận **bị bác bỏ** |
| Công thức 4 phần, phần 4 = "**đồ vật màn hình** (logo kênh, đồng hồ góc)" | **0/88** câu nhắc logo nhà đài hay đồng hồ cháy hình. Từ "logo" xuất hiện đúng 1 lần: *"túi quà lớn mang **logo y tế**"* (R1-17) — logo trong thế giới quay. Từ "đồng hồ" xuất hiện đúng 1 lần trong cụm *"chiều kim đồng hồ"* | **bỏ** phần 4 |
| Chỉ tiêu "5/25 câu Q&A hỏi giờ trên đồng hồ" | **0** câu | bỏ, thay bằng phân bố đáp án thật |
| Chỉ tiêu "4 câu số/đếm" (thực chất OCR số) | 7/88 câu đếm/thứ tự/không gian thật | thêm loại **đếm thật** |
| (không có) | ≥ 5/88 câu **suy luận gián tiếp qua kiến thức ngoài** | **thêm mục mới** |
| "TRAKE N = 3–5 cảnh rời rạc" | N = **2–4** (2:1 câu, 3:2, 4:4); **6/7** câu có câu dẫn ngữ cảnh; 18/24 event mở đầu "Khoảnh khắc…"; event dài 6–43 từ, trung vị 14,5 | viết lại toàn bộ mục TRAKE |
| "mỗi event khác `shot_id` — lỗi người ra đề" | event thật cách nhau vài giây | đổi thành **ràng buộc của đề** ⇒ lập luận cho việc giải mã full-rate |
| (không nêu) | BTC phát đề **chỉ tiếng Việt** | thêm §0: EN luôn do NMT sinh |

### 6.1 Khoảng cách keyframe — con số canonical (mọi file khác trích từ đây)

`Plan32.md:23` và các tài liệu chép lại nó ghi **"khoảng cách keyframe trung vị
4,0 s"** — **sai**. Đo lại trên **toàn bộ 176 448 khoảng của 873 video**
(mọi khoảng liên tiếp, kể cả khoảng 0 nếu hai keyframe trùng pts):

```
videos: 873 gaps: 176448
median gap (s): 2.16      mean gap (s): 2.648
quartiles: [1.04, 2.16, 4.4]
```

Ghi chú độc lập `tongketfinaltest.md:478` đo **175 834 khoảng dương** (loại
khoảng bằng 0) ra **56 frame ≈ 2,24 s** — đây là **quần thể khác** (dương-only
so với toàn bộ), không phải bản sao lỗi thời của số trên. Hai con số **2,16 s
(176.448, toàn bộ)** và **2,24 s (175.834, chỉ khoảng dương)** đều đúng, đo
khác quần thể; chỉ **4,0 s và 4,1 s là sai**, và **4,4 s là tứ phân vị 3,
không phải trung vị**. Đã sửa ở `Plan32.md`, `HuongDanViet30Query.md` và thư
gửi BTC; các báo cáo lịch sử khác để nguyên kèm ghi chú sửa tại `Plan32.md`.

Lưu ý: con số đúng **làm lập luận mạnh hơn**, không yếu đi — keyframe dày hơn ta
tưởng thì hai khoảnh khắc cách nhau 2–3 giây càng dễ rơi vào **cùng một
keyframe**.

---

## 7. Bước 6 — Sửa các claim sai

| File:dòng | Claim sai | Xử lý |
|---|---|---|
| `Plan50Query_Final_Report.md` §2.2 | *"chính bộ query BTC thật (`queries_btc_kis.jsonl`, 100 câu)"* | thêm khối 🔴 **ĐÃ BỊ BÁC BỎ**, ghi provenance đúng ("derived BTC-style", commit `38f6414`), đưa số đo thật, **giữ nguyên đoạn cũ làm hồ sơ** |
| `Plan50Query_Final_Report.md` §8.1 | *"77/100 query BTC thật vượt ngưỡng"* | ghi rõ đó là bộ tự sinh + bổ sung 36/88 trên đề thật |
| `Plan4GB.md` Bước 1 | *"Bám đúng văn phong BTC ở `queries_btc_kis.jsonl` (…có logo/đồng hồ/biển hiệu…)"* | thay bằng `queries_btc_real_2025.jsonl` + khối sửa nêu 0/88 logo và đề chỉ tiếng Việt |
| `Plan50Query.md` §4.3 quy tắc 3/4/5 | độ dày 60–80 từ, EN viết tay, TRAKE 3–5 | thêm khối 🔴 bác bỏ cả ba, trỏ sang guide mới |
| `Plan50Query_Verified_Fix_Queue.md` ×2 | "median 65 từ", "77/100 query BTC thật" | thêm ghi chú sửa, nêu lý do đúng còn lại |
| `Plan32.md` §bối cảnh | "keyframe trung vị 4,0 s" | thêm khối sửa với số đo lại |

Không dòng lịch sử nào bị xoá — mọi chỗ sai đều được **giữ nguyên kèm khối
correction**, đúng yêu cầu "không rewrite lịch sử âm thầm".

---

## 8. Bước 7 — Cách ly bộ 50 câu cũ

`git mv` (giữ lịch sử), 7 file:

| Tên mới | Tên cũ |
|---|---|
| `synthetic_queries_qa.jsonl` | `queries_qa.jsonl` |
| `synthetic_queries_trake.jsonl` | `queries_trake.jsonl` |
| `synthetic_gt_timestamps_qa_trake.jsonl` | `gt_timestamps_btc_qa_trake.jsonl` |
| `synthetic_aic_ground_truth_qa_trake.jsonl` | `aic_ground_truth_qa_trake.jsonl` |
| `synthetic_aic_ground_truth_qa.jsonl` | `aic_ground_truth_qa.jsonl` |
| `synthetic_aic_ground_truth_trake.jsonl` | `aic_ground_truth_trake.jsonl` |
| `synthetic_query_manifest_qa_trake.jsonl` | `query_manifest_qa_trake.jsonl` |

**Không xoá file nào.** Thêm `data/eval/SYNTHETIC_QUARANTINE.md` giải thích lý
do, liệt kê bằng chứng GT bị sinh máy, và trỏ sang bộ thật.

Tham chiếu đã cập nhật: `scripts/aic_make_gt.py` (2 chỗ),
`tests/test_aic_make_gt.py`, `frontend/src/aic/__tests__/exportGate.test.ts`
(3 chỗ), `docs/Reports/HuongDanViet30Query.md`.

Nhãn "đo trên GT tổng hợp": thêm khối cảnh báo đầu
`Plan50Query_Final_Report.md` (toàn bộ báo cáo) và `Plan32_Final_Report.md`
(riêng số Q&A/TRAKE; số KIS 0,5240 thuộc lineage khác nên nêu rõ **không** nằm
trong cảnh báo).

`data/eval/variants/*` **không đổi tên**: 6 file đó sinh từ
`gt_timestamps_btc.jsonl` (bộ KIS 100 câu), khác lineage với bộ 50 câu — đổi tên
sẽ làm sai `scripts/aic_eval_matrix.py:52-57` mà không sửa đúng vấn đề.

---

## 9. Bước 8 — Sửa thư gửi BTC

`docs/Reports/btc_email_questions_2026-08-09.md` → **v3**.

- **Bỏ** cặp **0,0656 / 0,4320** khỏi câu 1. Hai số đó đo trên bộ 25 câu TRAKE
  tự dựng với GT không truy được về video thật, nên không được phép gửi cho BTC
  như bằng chứng đo.
- **Giữ** câu hỏi độ rộng cửa sổ `[s_j, e_j]` — nó mạnh hơn trước.
- Lập luận thay thế dùng **hai dữ kiện truy được**: (a) cấu trúc khoảnh khắc
  trong đề TRAKE thật 2025 (các khoảnh khắc nằm trong cùng một cảnh, cách nhau
  vài giây — dẫn ví dụ rán măng tây và rưới sốt), (b) khoảng cách keyframe trung
  vị **2,16 s** đo trên `data/map-keyframes-aic25-b1`.
- Khối "Việc gì đã đổi" ghi rõ đã bỏ số nào và vì sao.
- **Chưa gửi thư.**

---

## 10. BTC-real evaluation — bảng phả hệ canonical

> **Mọi file trong repo trích một con số điểm (0.4880 / 0.5040 / 0.5240 / 0.3200
> / 0.0448 / 0.0656 / 0.4320…) phải trỏ về bảng này.** Không nơi nào khác được
> lặp lại giá trị mà không kèm phả hệ GT của nó.

**Không đo được — `UNVERIFIED`.** `aic_eval.py` cần GT; GT thật có 0 dòng đã
annotate. Cố tình **không** chạy `aic_eval` với GT tổng hợp rồi gắn nhãn
"BTC-real": đó đúng là lỗi mà cả nhiệm vụ này đi sửa.

Ba phả hệ GT tách bạch, không được trộn lẫn:

| | Bộ | Trạng thái |
|---|---|---|
| KIS 0,3860 → 0,4880 → 0,5040 → 0,5240 | `aic_ground_truth_btc.jsonl` (100 câu tự sinh, "derived BTC-style", commit `38f6414`) | `measured on derived GT` — **không phải đề BTC thật**, vẫn dùng làm dev set nội bộ |
| Q&A 0,3200 / TRAKE 0,0448 → 0,0656 / 0,4320 | bộ 50 câu tự viết (`data/eval/synthetic_*`) | `measured on synthetic GT` — **đã cách ly, GT phần lớn không đo từ video** (`data/eval/SYNTHETIC_QUARANTINE.md`) — **không so sánh được** với bất kỳ số nào khác trong bảng này |
| BTC-real | 88/90 câu đề thật (`queries_btc_real_2025.jsonl`) | **chưa có số** — 0/88 GT, xem §5.1 |

Số duy nhất đo được trên đề thật, và **nó không phải điểm AIC**: trong 7 câu có
metadata chỉ đúng video, engine xếp video đó ở **rank 1 cho 5 câu** và **trượt
hoàn toàn 2 câu** (`r1q04`, `r1q18` — cả hai đều là TRAKE).

---

## 11. Tests / lint

| Lệnh | Kết quả | Exit |
|---|---|---|
| `.\.venv\Scripts\python.exe -m pytest tests\test_aic_make_gt.py tests\test_aic_gt_variants.py -q` | **58 passed, 6 subtests** (0 skipped — test acceptance chạy thật sau khi đổi tên) | 0 |
| `.\.venv\Scripts\python.exe -m pytest -q` | **712 passed, 1 skipped, 18 subtests** trong 141,51 s | 0 |
| `.\.venv\Scripts\ruff.exe check backend scripts tests pipelines` | All checks passed! | 0 |
| `.\.venv\Scripts\ruff.exe format --check backend scripts tests` | 145 files already formatted | 0 |
| `npm test` (frontend) | tests 42, pass 42, fail 0 | 0 |
| `git diff --check` | sạch | 0 |

Python 3.14.2. Số test **không hard-code**: 693 → **712** (+19 test mới trong
`tests/test_aic_make_gt.py`); 1 skip còn lại không thuộc phần này.

---

## 12. Blocked / external / unverified

| Mục | Trạng thái | Lý do |
|---|---|---|
| Xem khung hình để xác nhận cảnh | **BLOCKED_EXTERNAL** | không có `data/keyframes`; browser pane không composite (screenshot timeout, canvas trả khung y hệt ở 3 mốc thời gian khác nhau) |
| Ghi `t` thật cho 7 câu `found` | **PENDING_MANUAL** | cần người mở YouTube, tua, đọc mốc; phiếu đã dựng sẵn |
| Duyệt 81 câu `unsure` | **PENDING_MANUAL** | cần ảnh keyframe hoặc người xem video |
| Đo tỉ lệ `not_in_batch1` | **UNVERIFIED** | không quan sát được sự vắng mặt bằng metadata |
| Gửi thư BTC | **chưa gửi** — chỉ sửa draft | theo yêu cầu |
| Commit / push / merge | **chưa làm** | chưa được yêu cầu |

---

## 13. Rủi ro còn lại

1. **Bộ eval BTC-real vẫn chưa đo được gì.** Đây là trạng thái tốt hơn trước
   (trước là *đo được số nhưng số vô nghĩa*), nhưng vẫn chưa có thước đo. Việc
   chặn là **xem video**, không phải viết mã.
2. **7 câu `found` chưa ai nhìn khung hình.** Bằng chứng là title của BTC +
   thứ hạng engine. Title đủ mạnh để chỉ đúng video, **không** đủ để chỉ đúng
   khoảnh khắc. Nếu người annotate mở video và thấy sai, hạ xuống `unsure` —
   đừng cố ép cho khớp.
3. **0/10 câu Q&A `found`.** Q&A là loại chưa từng có phép đo thật nào; sau đợt
   này vẫn vậy.
4. **Engine trượt video đúng ở 2/3 câu TRAKE có metadata chỉ đúng.** Nếu tỉ lệ
   này giữ nguyên trên đề 2026, TRAKE gần như không ăn điểm. Cần điều tra riêng
   (nghi ngờ: vector event ngắn 6–14 từ không đủ phân biệt giữa các video cùng
   nguyên liệu).
5. **Phân loại Q&A 10 vs 6 là suy luận từ văn bản, không phải nhãn BTC.** BTC
   không dán nhãn loại lên phiếu đề. `type_evidence` cho phép kiểm lại từng câu.
6. **Toàn bộ số đo trong báo cáo này là bằng chứng từ đề 2025**, không phải luật
   2026. BTC nói format giữ nguyên + thêm TRAKE + tăng độ khó; đừng biến bảng
   thống kê thành luật.

---

## 14. DoD / verdict

| Bước | Yêu cầu | Trạng thái |
|---|---|---|
| 0 | Đúng branch `Cuong/aic-prelim-r1` | ✅ |
| 1 | 88 câu, giữ raw, ID `r1q…`, phân loại | ✅ (75/6/7 → **71/10/7**, lệch có bằng chứng) |
| 2 | Dịch máy đúng production path, TRAKE từng event | ✅ |
| 3 | Triage đủ 88 id, mỗi `found` có video + evidence | ✅ (7 found / 0 not_in_batch1 / 81 unsure) |
| 4a | Cổng toàn vẹn + regression test + bắt được GT cũ | ✅ |
| 4b | GT thật cho các câu `found` | ❌ **PENDING_MANUAL** — 0/88 |
| 5 | Guide viết lại từ 88 câu thật | ✅ |
| 6 | Sửa claim `queries_btc_kis.jsonl` = "BTC thật" | ✅ (6 chỗ) |
| 7 | Cách ly `synthetic_*`, không xoá, cập nhật tham chiếu | ✅ |
| 8 | Bỏ 0,0656 / 0,4320 khỏi thư, giữ câu hỏi cửa sổ | ✅ |
| — | BTC-real evaluation | ❌ **UNVERIFIED** — thiếu GT |
| — | tests / lint | ✅ tất cả exit 0 |

**Verdict: PARTIAL — 7/8 bước hoàn tất; Bước 4 chỉ xong phần cổng, phần GT thật
bị chặn bởi việc không xem được khung hình trong môi trường này.**

Bộ eval đã đi từ *"50 câu có GT bịa, đo ra số vô nghĩa"* sang *"88 câu đề thật,
provenance đầy đủ, 7 câu đã truy được video, 0 câu có GT — và biết rõ mình chưa
đo được gì"*. Đó là tiến bộ đúng hướng, không phải thất bại: **bộ eval nhỏ nhưng
thật tốt hơn bộ lớn ngụy tạo.**

Việc kế tiếp, theo thứ tự: (1) một người mở 7 video và điền `t` +
`t_source` vào `gt_timestamps_btc_real.jsonl`; (2) chạy `aic_make_gt
--require-provenance` rồi `aic_eval --only-type trake` — **con số đó mới là con
số đầu tiên có nghĩa**; (3) điều tra vì sao engine trượt `r1q04`/`r1q18`.
