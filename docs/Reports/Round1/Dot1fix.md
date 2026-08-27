# Đợt 1 — xác minh toàn bộ báo cáo lỗi

**Ngày:** 2026-08-22 · **Nhánh:** `Cuong/aic-prelim-r1` · **Trạng thái:** đã xác
minh xong 63 + 11 khẳng định từ hai nguồn độc lập.

**Nguồn A** — `lỗi đợt 1.txt` (Câu 12, 13, 16, 18, 19, 20/21/23) → §1–§8.
**Nguồn B** — `AIC_Round1_Search_Findings_and_SearchV2_Direction_2026-08-22.md`
(taxonomy failure, hướng Search v2) → §9–§12.

Mục đích: chạy lại **từng con số** của cả hai báo cáo trên chính code và artifact
của repo, không tin bất kỳ số nào chưa tự đo lại. Mỗi mục ghi rõ khẳng định gốc,
kết quả đo được, và lệnh tái lập.

---

## 0. Tổng kết

### 0.1 Nguồn A — `lỗi đợt 1.txt`

| Nhóm | Số khẳng định | ✅ Đúng chính xác | ⚠️ Đúng bản chất, lệch số | ❌ Sai |
|---|---:|---:|---:|---:|
| Trích dẫn code (file:line) | 12 | 12 | 0 | 0 |
| Số liệu corpus | 8 | 8 | 0 | 0 |
| Thứ hạng trong bài nộp | 11 | 9 | 2 | 0 |
| Ánh xạ keyframe → frame_idx/time | 14 | 14 | 0 | 0 |
| Số đo chạy lại (encoder/BM25/probe) | 13 | 6 | 6 | 1 |
| Artifact / quy trình | 5 | 4 | 1 | 0 |
| **Tổng** | **63** | **53** | **9** | **1** |

**Kết luận: báo cáo đáng tin.** Toàn bộ 12 trích dẫn code chính xác đến từng
dòng, toàn bộ 14 ánh xạ keyframe chính xác đến từng chữ số thập phân, và hai số
đo quan trọng nhất — audit cắt cụt (17/25, trung vị 36%) và thí nghiệm đổi ngôn
ngữ TRAKE (161/185 → 1/185, điểm 0.1708 trùng đến 4 chữ số) — tái lập **y hệt**.
Chín chỗ lệch đều là lệch biên độ chứ không đảo kết luận, và một khẳng định sai
(§5.5) thì thực tế còn **ủng hộ** luận điểm của báo cáo mạnh hơn.

### 0.2 Nguồn B — `AIC_Round1_Search_Findings_and_SearchV2_Direction`

| Khẳng định | Kết quả |
|---|---|
| p1-8 và p1-14 trùng nhau → chỉ 24 unique query | ✅ **Đúng tuyệt đối** (SHA256 khớp, cùng 406 ký tự) |
| Phần đuôi query chứa distinguishing context và bị mất | ✅ **Đúng** — đo được, ví dụ p1-7 của chính họ mất đúng đoạn đó |
| **P0 #1** — production Search có nhận full query không? | ✅ **ĐÃ TRẢ LỜI DỨT ĐIỂM** (§10.1): chuỗi **không** bị cắt, nhưng **tokenizer cắt** — cả hai "khả năng A/B" của họ đều không đúng, là cơ chế thứ ba |
| **P0 #2** — asset alignment embedding = official keyframe? | ✅ **ĐÃ TRẢ LỜI DỨT ĐIỂM** (§10.2): invariant **đúng**, 873/873 video khớp — không phải P0 bug |
| Forensic CSV cắt query ở 150/200 ký tự | ✅ **Đúng** — và chứng minh được là **chỉ ở exporter** (§10.3) |
| Operator phải kéo candidate từ rank 91, 87, 80, 47, 36 | ✅ **Đúng cả 5 số** (§10.4) |
| TRAKE validator không bắt được `n_events` mismatch | ⚠️ **B đúng về hậu quả, sai về nguyên nhân** — code *có* check, nhưng manifest chĩa nhầm đề thi (§12.1) |
| 3 artifact được trích dẫn làm source of truth | ✅ **Đã có** (tải về 22/8) — §9.1, §10.3–10.5 viết lại dựa trên chúng |

**Kết luận: hướng đi đúng. Hai việc P0 xếp trước mọi thứ thì cả hai đã đóng** —
nhưng bù lại xuất hiện **một lỗi P0 mới mà không báo cáo nào bắt được**: manifest
dùng để validate bài nộp là manifest của **bộ đề thử nghiệm**, không phải đề thi
(§12.1). Đây là thứ đã làm hỏng q16 ở đợt 1.

Phần cần đọc kỹ nhất của cả tài liệu: **§6** (bốn điều nguồn A bỏ sót, hai trong
đó làm thay đổi chẩn đoán Câu 12 và Câu 18) và **§10** (đóng cả hai P0 của
nguồn B).

---

# PHẦN A — xác minh `lỗi đợt 1.txt`

## 1. Nền bằng chứng — file nào là "bài nộp thật"

Đây là bẫy đầu tiên phải gỡ trước khi so bất cứ thứ hạng nào.

`C:\Users\asus\Downloads\submission\submission\` **đã bị sửa sau vòng 1**. Đối
chiếu mtime:

| Trạng thái | File | mtime |
|---|---|---|
| Nguyên gốc vòng 1 | q13, q16, q20, q1–q11, q14, q15, q17 | `21-8 21:37` |
| Đã sửa sau kiểm tra | q19 | `21-8 22:13` |
| Đã sửa | q18, q12 | `21-8 22:23` |
| Đã sửa (`apply_fixes.py`) | q21–q25 | `21-8 22:25` |

Nên bản gốc vòng 1 phải lấy từ ba nguồn khác nhau:

- **q18** → `runs/qa_inspect/q18_fixed/query-p1-18-kis.ROUND1-ORIGINAL.csv`
- **q19** → `runs/qa_inspect/backup_query-p1-19-kis.csv`
- **q12** → contact sheet `runs/qa_inspect/q12_r*.jpg` (tạo lúc 22:07–22:09, tức
  **trước** khi CSV bị sửa lúc 22:23 → nhãn trên sheet chính là thứ tự vòng 1)
- **q13, q16** → file hiện tại, vì chưa hề bị đụng vào

Thêm một điểm đáng ghi: `promote_rows.py` khẳng định `sorted(promoted) ==
sorted(lines)` trước khi ghi, nên các file đã sửa là **hoán vị thuần** của bản
gốc — không mất, không thêm dòng nào.

Cũng lưu ý bộ đề: `runs/thunghiem_p1/queries.jsonl` là **đề thử nghiệm khác**
(q18 ở đó là TRAKE món nấm). Đề thật của báo cáo là
`C:\Users\asus\Downloads\SOTUYEN1-bo-de-thi\` — nơi q18 đúng là KIS, q16 là
TRAKE, khớp với báo cáo.

---

## 2. Trích dẫn code — 12/12 chính xác đến từng dòng

| Khẳng định | Thực tế | |
|---|---|:-:|
| `service.py:80` `DEFAULT_QUERY_CHUNKING = "off"` | đúng dòng 80 | ✅ |
| `service.py:131-134` `pooled = vecs.mean(axis=0)` | dòng 131–134 đúng khối `mode == "mean"` | ✅ |
| `service.py:450-466` arm1+arm2 dùng mặc định, chỉ arm3 `"mean"` | `DEFAULT_ARMS` dòng 449–476; arm3 có `query_chunking="mean"`, arm1/arm2 không khai báo → nhận `ArmSpec.query_chunking = DEFAULT_QUERY_CHUNKING` (dòng 430) | ✅ |
| `service.py:364` arm2+arm3 trỏ vào `so400m_reshot` | đúng dòng 364 `DEFAULT_SO400M_CORPUS_DIR = "data/aic_corpus_so400m_reshot"` | ✅ |
| `service.py:1024` đường TRAKE | đúng dòng 1024 `def trake_search(` | ✅ |
| `slots.py:67-75` luật một-frame-mỗi-shot | đúng dòng 67–75, vòng lặp pass 1 với `c.shot_key in used_shots` | ✅ |
| `corpus.py:58-69` tự cảnh báo over-merge | khối `# WARNING: this cosine threshold is SPACE-SPECIFIC` dòng 57–70 | ✅ |
| `retrieval.py:150-156` chế độ `"max"` | đúng dòng 150–156, vòng merge lấy `score > merged[row_idx]` | ✅ |
| `run_trake_query` có `media`, `lexical_text`, `prior_weight`, `fusion` | `scripts/aic_trake.py:388-391`, mặc định `None / "" / 0.0 / "additive"` | ✅ |
| `trake_search` không truyền tham số nào trong số đó | đúng — lời gọi chỉ có `stage1_videos`, `hedge_second_video`, `ranking`, `spans` | ✅ |
| Docstring `metadata_prior` ghi r1q18 328/873 → 4/873 | `aic_trake.py:179-182` — đúng cả hai số | ✅ |
| `warn_long_query` chỉ cảnh báo, không xử lý | `service.py:160-164` — chỉ `print(message)`; chính message còn gợi ý `--query-chunking mean` mà không tự bật | ✅ |

**Một chỗ cần nói lại cho chính xác.** Báo cáo viết *"arm2 khai báo
`query_source="en"`, nhưng `service.py:1024` bỏ qua field đó hoàn toàn"*.
`trake_search` **có** đọc `arm.query_source`, ở dòng 1064:

```python
if arm.query_source == "vi":
    require_vietnamese_capable(encoder, [query_id])
```

Nhưng đó là một cái *guard* kiểm tra năng lực encoder, không phải định tuyến
ngôn ngữ. Và vì `DEFAULT_TRAKE_ARM = "arm2"` (dòng 494) có `query_source="en"`,
nhánh này **không bao giờ chạy** trên đường TRAKE mặc định. Kết luận của báo cáo
đúng nguyên vẹn: không có bất kỳ lời gọi `event_texts()` hay translator nào trên
đường TRAKE — `events` đi thẳng từ UI vào `run_trake_query`. Chỉ chữ "hoàn toàn"
là hơi quá.

---

## 3. Số liệu corpus — 8/8 chính xác

```
data/aic_corpus                  177 321 rows · 873 videos ·  80 760 shots (CLIP)
data/aic_corpus_so400m_reshot    177 321 rows · 873 videos ·  51 642 shots
data/aic_corpus_dense1s_reshot088 470 804 rows · 873 videos · 80 794 shots
```

- **51 642 shots** — đúng con số mà chính comment trong `corpus.py` gọi là
  over-merge. ✅ Và `service.py:364` vẫn trỏ arm2+arm3 vào đó. ✅
- **80 794 shots** cho `_reshot088`, và nó nằm trên lưới dense-1s
  (470 804 rows ≠ 177 321) → đúng là "artifact calibrate đúng nhưng không dùng
  cho đường official". ✅
- Tỉ lệ: CLIP 80 760/177 321 = **0.4555** shots/frame; so400m 51 642/177 321 =
  **0.2913**. Khớp "~0.456" và "~0.291" trong comment. ✅
- Thành phần corpus: **L26 = 498 video (57.0%), 79 590 row**; **L27 = 16 video
  (1.8%)**. Cả bốn số đều khớp tuyệt đối. ✅

---

## 4. Xác minh theo từng câu

### 4.1 Câu 12 — ✅ toàn bộ khẳng định đúng

**Bảng thứ hạng vòng 1 — xác nhận bằng mắt trên contact sheet:**

| Báo cáo | Nhãn đọc được trên sheet | |
|---|---|:-:|
| rank 4: 5841 (kf051) | `#4 L22_V029 f5841 (kf051 t=195s)` | ✅ |
| rank 9: 6441 (kf055) | `#9 L22_V029 f6441 (kf055 t=215s)` | ✅ |
| rank 45: 6167 (kf053) | `#45 L22_V029 f6167 (kf053 t=206s)` | ✅ |
| rank 97: 6261 (kf054) ← ĐÁP ÁN | `#97 L22_V029 f6261 (kf054 t=209s)` | ✅ |

Ảnh rank 97 cho thấy đúng 4 người áo xanh lá ở trạm xăng và overlay
*"Các mặt hàng dầu có giá mới 15.560 – 19.060 đồng/lít"* — khớp nguyên văn trích
dẫn trong báo cáo. Ảnh rank 45 đúng là cận cảnh vòi bơm ở bình xăng xe máy. Ảnh
rank 4 có ticker *"…dầu mazut còn 15.562 đồng/kg…"*.

**Gộp shot — chính xác đến cả số hiệu shot:**

```
so400m_reshot — L22_V029
  kf51  frame=5841  t=194.7s  shot=21
  kf53  frame=6167  t=205.6s  shot=22
  kf54  frame=6261  t=208.7s  shot=22   <-- ĐÁP ÁN
  kf55  frame=6441  t=214.7s  shot=22
```

Cả `n`, `t`, và `shot=22` đều khớp bảng trong báo cáo. ✅ "rank 4 là hàng xóm
cách đáp án 14 giây": 208.7 − 194.7 = **14.0s** ✅. "4/100 frame của L22_V029
nằm trong list" ✅.

Đề bài cũng xác nhận đủ 4 tín hiệu báo cáo nêu (4 tài xế / 3 đứng 1 chạy / đậy
nắp bình xăng / giá dầu mazut). ✅

> **Nhưng xem §6.2 và §6.3** — chẩn đoán nguyên nhân của Câu 12 chưa đầy đủ.

---

### 4.2 Câu 13 — ✅ đúng gần hết, một số cần chỉnh

**Phân bố slot (file chưa bị sửa, nên đây là bài nộp thật):**

```
L27: 43   L29: 38   L28: 15   L22: 3   L21: 1   L26: 0     (46 video riêng biệt)
```

| Khẳng định | Đo được | |
|---|---|:-:|
| L27: 16 video (1.8% corpus) nhưng chiếm 43 slot | 16 video, 1.8%, **43 slot** | ✅ |
| L26: 498 video (57%) được 0 slot | 498 video, 57.0%, **0 slot** | ✅ |
| L26 có đủ 79 590 row → không phải bug coverage | **79 590** row | ✅ |
| Intro xuất hiện ở 16 video | `L27 frame 161`: **16 video**; `L27 frame 62`: **16 video** | ✅ |
| L29_V021 chiếm 14 slot | **14 slot**, ranks `[2,8,11,13,27,31,49,53,56,68,78,92,94,97]` | ✅ |
| Query 39 token, không dính truncation (budget 63) | **39 token**, `ok` | ✅ |
| Query 3 nhịp "Tiếp theo… sau đó…" | đề: *"…**Tiếp theo là** cảnh người này kéo lưới cá lúc bình minh, **sau đó** được một nhóm người khác tiến đến dùng máy quay ghi hình."* | ✅ |

**⚠️ "Dedupe xuyên video trả lại 52 slot" — số này cần sửa.**

Chạy chính `scripts/dup_audit.py` mà báo cáo dẫn ra:

```
-> 46 / 100 slots consumed by intro-like frames
-> 34 / 50 in the top-50
```

Đo lại theo nhiều cách:

| Cách tính | Số slot |
|---|---:|
| Slot nằm trong nhóm trùng (cùng batch, ≥3 video) — *chính là output của dup_audit.py* | 46 |
| Slot nằm trong nhóm trùng (cùng batch, ≥2 video) | 50 |
| Slot nằm trong nhóm trùng (bất kỳ batch, ≥2 video) | **52** |
| **Slot thực sự được giải phóng** nếu giữ-1-bỏ-phần-còn-lại (khớp frame_idx) | **44** |
| Slot giải phóng nếu dedupe theo cosine ≥ 0.95 / 0.92 / 0.90 | 45 / 48 / 50 |

Con số **52 có tồn tại**, nhưng nó là *"số slot đang nằm trong nhóm trùng"*, không
phải *"số slot được trả lại"* — vì mỗi nhóm vẫn phải giữ lại 1 đại diện. Số đúng
để đưa vào kế hoạch là **44 slot** (khớp frame_idx) đến **50 slot** (cosine 0.90).

Điều này **không làm yếu** đề xuất: 44–50 slot trên 100 vẫn là gần nửa danh
sách, và vẫn là fix rẻ nhất trong toàn bộ danh mục.

**⚠️ "cửa sổ t=113s–280s".** Probe tái lập chính xác điểm số nhưng cửa sổ là
`t=113s..340s`:

```
$ python scripts/aic_sequence_probe.py --beats runs/qa_inspect/q13_beats.json \
    --corpus-dir data/aic_corpus_dense1s_reshot088 --window 240 --top 6

rank  video          sum  window
   1  L29_V021    0.4439  t=113s..340s      ← khớp tuyệt đối 0.4439
   2  L21_V019    0.4147  t=228s..413s      ← khớp tuyệt đối 0.4147
```

Bỏ nhịp 3 (`q13_beats2.json`, 2 nhịp):

```
   1  L29_V021    0.3441  t=113s..297s      (báo cáo: 0.3429 — lệch 0.0012)
   2  L28_V013    0.2890                    ← khớp tuyệt đối
```

Cả bốn điểm số đều tái lập, ba trong bốn khớp đến 4 chữ số. "113–280s" nhiều khả
năng là khoảng của **nhịp 1 + nhịp 2** (chính báo cáo mô tả 113–240s rồi
243–300s), còn chuỗi đầy đủ 3 nhịp kéo tới 340s — đúng chỗ báo cáo nói không
ground được nhịp 3. Nhất quán, chỉ là con số ghi nhầm.

Đáng chú ý: **bỏ nhịp 3 thì L29_V021 thắng cách biệt hơn** (0.3441 vs 0.2890 =
+19%) so với khi giữ đủ 3 nhịp (0.4439 vs 0.4147 = +7%). Củng cố nghi ngờ của
báo cáo rằng nhịp 3 không có thật trong video này.

**Artifact:** `runs/qa_inspect/q13/` có **đúng 10 sheet** phủ rank 001–100 ✅;
`runs/qa_inspect/L29_V021/` có timeline 5 sheet ✅. Ba tool mới
(`keyframe_sheet.py`, `dup_audit.py`, `aic_sequence_probe.py`) — `ruff check`
*All checks passed*, `ruff format --check` *3 files already formatted* ✅.

---

### 4.3 Câu 16 — nguyên nhân 1 tái lập **hoàn hảo**, các số phụ lệch

**Nguyên nhân 1 — đây là phần mạnh nhất của cả báo cáo.**

`L24_V037` có **đúng 185 keyframe** — khớp mẫu số "/185". Chạy lại trên
`so400m_reshot`:

| | Hạng kf140 | Score | kf139 | kf141 |
|---|---|---|---|---|
| **Báo cáo, tiếng Việt** | 161/185 | 0.1708 | 0.1951 | 0.1223 |
| **Đo lại, tiếng Việt** | **161/185** | **0.1708** | **0.1951** | **0.1223** |
| Báo cáo, tiếng Anh | 1/185 | 0.2242 | 0.1377 | 0.0541 |
| Đo lại, EN cách diễn đạt #1 | **1/185** | 0.2467 | 0.2113 | 0.0902 |
| Đo lại, EN cách diễn đạt #2 | **1/185** | 0.2084 | 0.1216 | 0.0248 |
| Đo lại, EN cách diễn đạt #3 | **1/185** | 0.2115 | 0.1252 | 0.0515 |

Phía tiếng Việt trùng **đến từng chữ số thập phân, cả 4 giá trị**. Phía tiếng Anh
báo cáo không ghi lại câu EN đã dùng, nên điểm tuyệt đối không tái lập được —
nhưng **cả ba cách diễn đạt đều cho hạng 1/185**. Khẳng định trung tâm *"cùng
model, cùng corpus, cùng frame, chỉ đổi ngôn ngữ: 161 → 1"* — ✅ **xác nhận, và
bền với cách dịch**.

**Nguyên nhân 2 — BM25 metadata:**

| Video | Báo cáo | Đo lại | |
|---|---:|---:|:-:|
| L24_V031 (ứng viên xác nhận bằng mắt) | 12 | **12** | ✅ |
| L24_V043 (bài nộp, top-1) | 565 | 585 | ⚠️ |
| L24_V033 (bài nộp, hedge) | 569 | 563 | ⚠️ |

Hạng 12 khớp tuyệt đối. Hai hạng kia lệch 6 và 20 bậc, và thứ tự giữa V043/V033
đảo nhau. Thử ba biến thể văn bản (toàn bài / chỉ câu context / chỉ E1–E3) đều
không ra đúng 565+569, nên có lẽ báo cáo dùng một cách chuẩn hoá text hơi khác.
**Kết luận không đổi**: kênh metadata tách ứng viên đúng (hạng 12) khỏi bài nộp
(hạng ~560–585) bằng khoảng cách ~550 bậc. ✅ Và `trake_search` đúng là không nối
dây kênh này (§2).

**Cấu trúc bài nộp q16:** 76 dòng `L24_V043` + 24 dòng `L24_V033` — đúng "top-1 +
hedge". ✅

**Nguyên nhân 3 — E2 vs E3.** `L24_V031` có **đúng 177 keyframe**, khớp mẫu số
"/177".

| | kf130 | kf131 | kf132 | kf133 (đúng) | kf135 | kf136 | Hạng kf133 |
|---|---|---|---|---|---|---|---|
| Báo cáo | .1853 | .1953 | .1899 | .1829 | .2002 | .2108 | 85/177 |
| Đo lại (VI) | .2165 | .2204 | .2141 | .2013 | .2131 | .2046 | **83**/177 |
| Đo lại (EN) | .1391 | .1455 | .1562 | .1364 | .1561 | .1670 | **97**/177 |

⚠️ Hạng 85 nằm giữa hai lần đo của tôi (83 và 97), và biên độ điểm của báo cáo
(.18–.21) gần với lần chạy **tiếng Việt** hơn là tiếng Anh. Nhưng **cấu trúc thì
tái lập trong cả hai ngôn ngữ**: frame đúng nằm giữa bảng và thấp điểm hơn 5/6
frame hàng xóm. Luận điểm *"embedding tĩnh không mã hoá được khoảnh khắc"* —
✅ xác nhận.

⚠️ Một điểm cần chính xác hoá: E3 đo trên `L24_V037` (185 kf) còn E2 đo trên
`L24_V031` (177 kf). Báo cáo viết *"so sánh 2 event của **cùng câu 16**"* — đúng
là cùng câu, nhưng **khác video**, nên đây không phải so sánh có kiểm soát hoàn
toàn. Kết luận vẫn đứng vững vì hiệu ứng rất lớn (1/185 vs 97/177).

**Khả năng phân biệt 43 video.** Batch L24 có **đúng 43 video** ✅.

| Cách tổng hợp | VI trong 5% của winner | EN |
|---|---:|---:|
| Báo cáo | 28/43 | 5/43 |
| Đo lại — tổng điểm 3 event | 30/43 | 12/43 |
| Đo lại — chỉ E3 | 31/43 | **5/43** |

Số EN = 5/43 khớp tuyệt đối ở cách "chỉ E3"; số VI đo được 30–31 so với 28. Biên
độ và chiều đều đúng: tiếng Việt để ~2/3 số video dính chùm, tiếng Anh tách ra
rõ. ✅ về bản chất.

**Stage-1 DP.** Chạy `rank_candidate_videos` trực tiếp:

```
VI top-8:  V043 .6272 · V033 .6255 · V019 .6253 · V009 .6247
           V026 .6213 · V023 .6212 · V007 .6155 · V013 .6142      spread 2.1%
EN top-8:  V030 .5861 · V032 .5839 · V024 .5827 · V037 .5815
           V025 .5814 · V018 .5764 · V028 .5679 · V039 .5676      spread 3.2%
```

| Khẳng định | Đo lại | |
|---|---|:-:|
| top-8 nằm trong 1.8% (0.6215 → 0.6105) | 2.1% (0.6272 → 0.6142) | ⚠️ |
| rank 1 vs rank 37 chênh 6.5% | 5.5% | ⚠️ |
| top-8 VI ∩ top-8 EN = 1 video (V018) | **0 video** — V018 chỉ có ở phía EN | ❌ |

❌ duy nhất trong cả báo cáo. Nhưng nó sai **theo hướng làm luận điểm mạnh hơn**:
báo cáo lập luận *"nếu điểm đang đo đúng thứ cần đo thì đổi ngôn ngữ không thể
đảo lộn kết quả như vậy"* — và thực tế hai top-8 **không chung một video nào**,
tức còn cực đoan hơn con số 1 mà báo cáo đưa ra.

**Một xác nhận độc lập rất mạnh nằm ở đây:** VI top-2 là **V043 rồi V033** —
đúng hai video và đúng thứ tự trong bài nộp (76 dòng V043 + 24 dòng V033). Điều
này chứng minh độc lập rằng bài nộp q16 đi ra từ đường tiếng Việt không dịch, tức
chính là bug mà Nguyên nhân 1 mô tả. Còn `L24_V037` — video chứa frame kẻng đồng
mà báo cáo xác nhận bằng mắt — nằm ở **hạng 4 phía tiếng Anh**, và không có mặt
trong top-8 tiếng Việt.

---

### 4.4 Câu 18 — thứ hạng đúng hết, chẩn đoán cần sửa

**Ánh xạ keyframe — 8/8 chính xác tuyệt đối** (`L26_V389`, 163 keyframe):

| kf | Báo cáo | Đo được |
|---|---|---|
| kf131 | 5732 / 229.3s | 5732 / 229.28s ✅ |
| kf132 | 5760 / 230.4s | 5760 / 230.40s ✅ |
| kf133 | 5822 / 232.9s | 5822 / 232.88s ✅ |
| kf136 | 6016 / 240.6s | 6016 / 240.64s ✅ |
| kf139 | 6144 / 245.8s | 6144 / 245.76s ✅ |
| kf140 | 6272 / 250.9s | 6272 / 250.88s ✅ |
| kf142 | 6331 / 253.2s | 6331 / 253.24s ✅ |
| kf143 | 6400 / 256.0s | 6400 / 256.00s ✅ |

| Khẳng định | Đo được | |
|---|---|:-:|
| Dòng 80 bài nộp = `L26_V389,1024` | dòng 80 của `ROUND1-ORIGINAL` = `L26_V389,1024` | ✅ |
| Frame 1024 = t=41s (title card) | kf031, **t=40.96s** | ✅ |
| 92/100 ứng viên từ batch L26 | **92** | ✅ |
| File sửa rank 1 = `L26_V389,6016` | đúng, và 6016 = kf136 = 240.6s | ✅ |
| "chỉ 3 dòng lạc hẳn (L21/L22/L29)" | **8 dòng** không thuộc L26: 1×L22, 1×L21, 1×L29, **5×L27** | ⚠️ |

⚠️ Ba dòng L21/L22/L29 mà báo cáo kể tên là có thật (rank 2, 27, 41), nhưng còn
5 dòng L27 nữa không được nhắc. 92 + 3 = 95, thiếu 5. Có lẽ L27 (cũng là kênh nấu
ăn) không bị coi là "lạc hẳn" — nhưng câu chữ nên nói rõ.

**❌ "cảnh trải trên 13 shot khác nhau" — sai, và đây là chỗ quan trọng.**

Đo trên cửa sổ kf131–kf145 (15 keyframe, frame 5732 → 6473, t 229.3 → 259.0s):

| Corpus | Khớp đúng 15 frame? | Số shot |
|---|---|---:|
| `aic_corpus` (CLIP, arm1) | 15/15 | **11** |
| `aic_corpus_so400m_reshot` (arm2+arm3) | 15/15 | **6** |
| `aic_corpus_dense1s` | 2/15 (lưới 1s) — phủ 31 row theo thời gian | 10 |
| `aic_corpus_dense1s_reshot` | 2/15 — phủ 31 row | 25 |
| `aic_corpus_dense1s_reshot088` | 2/15 — phủ 31 row | 10 |

Không corpus nào cho 13 shot. Quan trọng hơn: trên **corpus mà arm chủ lực thực
sự dùng** (so400m), 15 keyframe của cảnh đúng gộp lại còn **6 shot**. Nên câu
*"Không phải lỗi shot-diversity: diversify_by_shot không thể nuốt mất chúng"* là
**không đúng** — luật một-frame-mỗi-shot ở `slots.py:67-75` chỉ cho tối đa 6
frame của cảnh này qua pass 1, chứ không phải 13.

Nói cách khác: **Câu 18 cũng dính chính "Lỗi 3" (so400m over-merge)** mà báo cáo
đã phát hiện ở phần q20/21/23 — chỉ nhẹ hơn Câu 24. Xem §6.1.

Về *"15 keyframe có mặt trong tất cả 5 corpus"*: đúng theo nghĩa **cảnh có mặt ở
mọi corpus** (nên kết luận "không phải lỗi coverage" ✅ vững), nhưng ba corpus
dense-1s nằm trên lưới 1 giây nên chỉ trùng 2/15 `frame_idx`; chúng phủ cảnh
bằng 31 row khác. Diễn đạt hơi lỏng, kết luận không đổi.

**Quy trình review.** Kiểm kê `runs/qa_inspect/`:

| Câu | Rank-sheet kiểu `_rNNN-NNN.jpg` | Artifact khác |
|---|---:|---|
| q12, q13, q19, q20–q25 | 4–17 sheet mỗi câu | — |
| q16 | 0 | 81 ảnh audit/probe |
| **q18** | **0** | 7 artifact, **toàn bộ là đồ sửa lỗi** (`q18_fix.py`, `q18_fixed/`, `q18_sheets/`…) |
| **q14, q15, q17** | **0** | **không có gì** |

⚠️ Câu *"không có gì cho q18"* nay đã không còn đúng theo nghĩa đen — nhưng 7
artifact q18 đều do chính đợt sửa này tạo ra, **sau** khi phát hiện lỗi. Tại thời
điểm nộp thì q18 quả thật không có sheet review nào. Suy luận của báo cáo đúng;
chỉ cần nói rõ là "không có sheet **trước khi nộp**".

*(Lưu ý: không thể dùng mtime để chứng minh điều này — toàn bộ file bài nộp mang
mtime giống hệt nhau `21:37:26–27`, dấu hiệu của một lần giải nén/copy chứ không
phải thời điểm tạo. Kết luận dựa trên loại artifact, không dựa trên timestamp.)*

---

### 4.5 Câu 19 — ✅ chính xác 100%, không có một chỗ lệch nào

Nguồn: `runs/qa_inspect/backup_query-p1-19-kis.csv` (bản gốc vòng 1).

**Bảng "vì sao lần 1 trượt" — cả 5 dòng khớp tuyệt đối:**

| Rank | frame | kf | t | Lệch so 491.1s | |
|---|---|---|---|---|:-:|
| 15 | 4560 | kf44 | 152.0s | −339.1s | ✅ |
| 42 | 488 | kf5 | 16.3s | −474.8s | ✅ |
| 50 | 16263 | kf157 | 542.1s | **+51.0s** | ✅ |
| 89 | 8511 | kf79 | 283.7s | −207.4s | ✅ |
| 100 | 3951 | kf37 | 131.7s | −359.4s | ✅ |

**Bảng bằng chứng đáp án — cả 6 dòng khớp tuyệt đối:**

| kf | Báo cáo | Đo được |
|---|---|---|
| kf136 | 14288 / 476.3s | 14288 / 476.30s ✅ |
| kf137 | 14439 / 481.3s | 14439 / 481.33s ✅ |
| kf138 | 14592 / 486.4s | 14592 / 486.43s ✅ |
| kf139 | 14732 / 491.1s | 14732 / 491.10s ✅ |
| kf140 | 14744 / 491.5s | 14744 / 491.50s ✅ |
| kf141 | 14783 / 492.8s | 14783 / 492.80s ✅ |

**Chẩn đoán danh sách:** "L24_V035 xuất hiện 5 lần" ✅ · "trải trên 30 video khác
nhau" → **đúng 30** ✅ · "tập trung vào L24_V026 (9), L24_V032 (8), L24_V037 (8)"
→ V026=**9**, V037=**8**, V032=**8** ✅. Phân loại 38 + 61 + 1 = 100, nhất quán.

---

### 4.6 Câu 20/21/23 (+24) — ✅ audit cắt cụt tái lập y hệt

`python runs/qa_inspect/truncation_audit.py` → **`17/25 truy vấn bị cắt cụt;
trung vị mất 36% token`** — khớp từng chữ.

| Câu | Báo cáo | Đo lại | Đoạn bị mất (đo lại) | |
|---|---:|---:|---|:-:|
| q23 | 57% | **57%** | *…sơ đồ 3 tầng… Tầng 1: 2 khối hộp được bao bởi 1 khối hộp cam. Tầng 2: 1 khối hộp lớn màu xanh dương đậm…* | ✅ |
| q24 | 42% | **42%** | *…người phụ nữ bên trái lấy một tách trà… và nâng niu…* | ✅ |
| q21 | 19% | **19%** | *…Những con tôm được cắt làm đôi và được nướng trên bếp.* | ✅ |
| q20 | 12% | **12%** | *…đất, bên cạnh là một cái ao.* | ✅ |
| q22 | 0% | **0%** | — | ✅ |
| q25 | 0% | **0%** | — | ✅ |

"q23 mất 57% — nặng nhất trong cả 25 câu" ✅ (kế tiếp là q6 50%, q17 49%).
"Trong q20–q25, hai câu duy nhất không bị cắt là q22 và q25" ✅ (phần "hai câu
đó trúng rank 1" cần ground truth BTC, không kiểm được ở đây).

**Lỗi 3 — gộp shot so400m. Tái lập tuyệt đối bằng
`runs/qa_inspect/q24_shot_collapse.py`:**

```
=== clip — L29_V001 kf220..235 ===              === so400m_reshot ===
  kf225  t=348.0s  shot_id=86                     kf225  t=348.0s  shot_id=36
  kf226  t=354.0s  shot_id=86  <-- ĐÁP ÁN         kf226  t=354.0s  shot_id=36  <-- ĐÁP ÁN
  kf227  t=360.0s  shot_id=86  <-- ĐÁP ÁN         kf227  t=360.0s  shot_id=36  <-- ĐÁP ÁN
  kf232  t=372.1s  shot_id=88  <-- ĐÁP ÁN         kf232  t=372.1s  shot_id=36  <-- ĐÁP ÁN
  kf235  t=379.0s  shot_id=90                     kf235  t=379.0s  shot_id=36
  -> 8 shot(s)                                    -> 2 shot(s)
```

Từng dòng — `n`, `t`, `shot_id`, kể cả `shot_id=36` — khớp nguyên văn. ✅

| Khẳng định | Đo được | |
|---|---|:-:|
| L29_V001: 505 keyframe → 235 shot (CLIP) vs 74 shot (so400m) | **506** keyframe → **235** vs **74** shot | ⚠️ (lệch 1 keyframe) |
| "thô gấp 3.2x" | 235/74 = **3.18** | ✅ |
| 31 giây chứa cả 3 đáp án gộp thành 1 shot | shot 36 phủ kf225→kf235, t=348.0→379.0s = **31.0s** | ✅ |

---

## 5. Danh sách chỗ cần sửa trong báo cáo gốc

| # | Chỗ | Báo cáo ghi | Số/điều đúng |
|---|---|---|---|
| 5.1 | Câu 13, đề xuất dedupe | "trả lại **52 slot**" | **44 slot** (khớp frame_idx) — 50 (cosine 0.90). 52 là *slot nằm trong nhóm trùng*, không phải slot được giải phóng. `dup_audit.py` in ra 46. |
| 5.2 | Câu 13, cửa sổ probe | "t=113s–**280s**" | Chuỗi 3 nhịp là **113s–340s**; 113–280 là khoảng nhịp 1+2 |
| 5.3 | Câu 18, shot-diversity | "cảnh trải trên **13 shot**… diversify không nuốt được" | **11 shot** (CLIP) / **6 shot** (so400m). Trên corpus arm chủ lực, shot-diversity **có** siết — xem §6.1 |
| 5.4 | Câu 18, nhiễu | "chỉ **3 dòng** lạc hẳn" | **8 dòng** không thuộc L26 (3 dòng được kể + 5 dòng L27) |
| 5.5 | Câu 16, top-8 | "VI ∩ EN = **1 video (V018)**" | **0 video**. V018 chỉ có ở top-8 tiếng Anh. *(Sai theo hướng làm luận điểm mạnh hơn)* |
| 5.6 | Câu 16, BM25 | V043=**565**, V033=**569** | V043=**585**, V033=**563** (V031=12 khớp chính xác) |
| 5.7 | Câu 16, spread DP | "1.8% (0.6215→0.6105)", "rank1 vs 37 = 6.5%" | **2.1%** (0.6272→0.6142), **5.5%** |
| 5.8 | Câu 16, E2 vs E3 | "so sánh 2 event của **cùng câu 16**" | Cùng câu nhưng **khác video** (E3 trên V037/185kf, E2 trên V031/177kf) — không phải so sánh có kiểm soát |
| 5.9 | Câu 24 | "**505** keyframe" | **506** |
| 5.10 | TRAKE | "`service.py:1024` bỏ qua `query_source` **hoàn toàn**" | Có đọc ở dòng 1064 (`require_vietnamese_capable`), nhưng nhánh đó không chạy với arm2 → tác dụng bằng không. Kết luận không đổi. |
| 5.11 | Quy trình | "không có gì cho q18" | Nay có 7 artifact, **toàn bộ do đợt sửa này tạo**. Nên viết "không có sheet review **trước khi nộp**" |

**Không cần sửa:** khẳng định `warn_long_query` (tên hàm có thật ở
`service.py:160`, và đúng là chỉ `print`).

---

## 6. Bốn điều báo cáo bỏ sót

### 6.1 Câu 18 cũng là nạn nhân của "Lỗi 3", không chỉ của bẫy temporal grounding

Báo cáo loại bỏ shot-diversity khỏi chẩn đoán Câu 18 dựa trên con số 13 shot.
Con số đúng trên corpus arm2/arm3 là **6 shot cho 15 keyframe**. Nghĩa là cùng
đúng cơ chế đã giết Câu 24 — `pick_diverse` coi 1 shot = 1 lá phiếu, chọn đại
diện bằng cosine — cũng đang siết Câu 18, chỉ nhẹ hơn (6 lá phiếu thay vì 2).

Hệ quả cho kế hoạch: **re-shot corpus so400m về parity sẽ cải thiện cả Câu 18 lẫn
Câu 24**, chứ không riêng Câu 24. Lợi ích của fix "Lỗi 3" bị báo cáo đánh giá
thấp.

### 6.2 Câu 12 và Câu 18 đều mất đúng chi tiết quyết định vì truncation — báo cáo không nối hai phần này với nhau

Audit cắt cụt (viết cho q20–q25) áp dụng cho **cả 25 câu**, nhưng phần Câu 12 và
Câu 18 lại chẩn đoán như thể truncation không liên quan:

| Câu | Token | Mất | Đoạn không bao giờ tới encoder |
|---|---:|---:|---|
| **q12** | 75 | **16%** | *"…về giá dầu mazut được hiển thị trong khung hình."* |
| **q18** | 115 | **45%** | *"…thả một cọng ngò lên trên cùng… bên cạnh chén bún còn có 1 chén nước chấm nhỏ với 2 miếng ớt."* |
| q19 | 70 | 10% | *"…nhảy sang các cột tiếp theo."* |

Đây không phải chi tiết vụn:

- **Câu 12** mất đúng **tín hiệu thứ 4 trong 4 tín hiệu** mà chính báo cáo dùng để
  khẳng định "đây là điểm duy nhất trong toàn corpus hội đủ cả 4". Retriever chưa
  bao giờ được cho biết về giá dầu mazut.
- **Câu 18** mất đúng **cọng ngò và chén nước chấm 2 lát ớt** — chính hai chi tiết
  mà bảng bằng chứng của báo cáo dùng để chốt kf142/kf143. Báo cáo kết luận
  *"Model tìm đúng món, sai thời điểm"*; nhưng model chưa từng đọc 45% cuối của
  đề, tức phần mô tả toàn bộ chuỗi hành động. Chẩn đoán "bẫy temporal grounding"
  có thể đúng, nhưng chưa thể kết luận khi một nửa đề chưa tới được encoder.

**Đề nghị:** chạy lại Câu 12 và Câu 18 với `--query-chunking mean` trước khi chốt
chẩn đoán cho hai câu này.

### 6.3 Gộp shot của Câu 12 là cùng một bug so400m, không phải "lỗi shot detector" chung chung

Báo cáo viết *"Đây là lỗi hệ thống… Shot detector gộp 3 cú máy khác hẳn nhau vào
chung shot_id=22"*. Đúng — nhưng chỉ trên so400m. Trên corpus CLIP, đúng ba frame
đó tách thành ba shot khác nhau:

```
              kf53      kf54(ĐÁP ÁN)   kf55
CLIP          shot 38   shot 39        shot 39
so400m        shot 22   shot 22        shot 22
```

Nên Câu 12 là **ca thứ ba** của cùng một nguyên nhân gốc (sau Câu 18 và Câu 24) —
ngưỡng cosine 0.80 dùng lại cho không gian so400m. Ba trong sáu câu được điều tra
quy về **một** fix. Điều này nâng "Lỗi 3" lên ưu tiên cao hơn nhiều so với vị trí
của nó trong báo cáo.

### 6.4 `warn_long_query` đếm **từ**, còn truncation cắt theo **token** — cảnh báo bỏ lọt

`LONG_QUERY_WORD_WARN = 55` (`service.py:67`) là ngưỡng **số từ**, trong khi
budget thật là **63 token**. Đối chiếu trên 25 câu của đề:

```
truncated nhưng KHÔNG in cảnh báo:  q5  (52 từ, 64 token)
```

Nên cảnh báo không chỉ "chỉ cảnh báo mà không xử lý" như báo cáo nói — nó còn
**im lặng bỏ sót 1 trong 17 câu bị cắt**. Fix đúng là đếm token bằng chính
`encoder.count_tokens`, thứ mà `long_query_warning` vốn đã có sẵn `encoder` trong
tay để gọi.

---

## 7. Lệnh tái lập

```bash
python runs/qa_inspect/truncation_audit.py
```

```bash
python runs/qa_inspect/q24_shot_collapse.py
```

```bash
python scripts/dup_audit.py "C:/Users/asus/Downloads/submission/submission/query-p1-13-kis.csv"
```

```bash
python scripts/aic_sequence_probe.py --beats runs/qa_inspect/q13_beats.json --corpus-dir data/aic_corpus_dense1s_reshot088 --window 240 --top 6
```

```bash
python scripts/aic_sequence_probe.py --beats runs/qa_inspect/q13_beats2.json --corpus-dir data/aic_corpus_dense1s_reshot088 --window 240 --top 6
```

Ghi chú môi trường: dùng `.venv/Scripts/python.exe` (có numpy/torch); đặt
`PYTHONIOENCODING=utf-8` trên console Windows, nếu không `q24_shot_collapse.py`
sẽ chết vì `UnicodeEncodeError` ở chữ "ĐÁP ÁN". Model
`google/siglip2-so400m-patch14-384` đã có sẵn trong HF cache cục bộ, không cần
tải.

---

## 8. Thứ tự ưu tiên sau khi xác minh

Điều chỉnh so với đề xuất gốc, dựa trên những gì đo được:

1. **Re-shot corpus so400m về parity CLIP** — đây là fix bị đánh giá thấp nhất.
   Đo được là nguyên nhân gốc của Câu 24, Câu 12 và (một phần) Câu 18. `corpus.py`
   đã ghi sẵn +0.0320 Mean Final, `scripts/aic_reshot_corpus.py --target-shots`
   đã có, artifact `_reshot088` đã chứng minh cách làm — chỉ là chưa áp lên lưới
   keyframe official.
2. **Bật `query_chunking` cho arm1 + arm2** — 17/25 câu đang bị cắt, trung vị 36%.
   Kèm theo: sửa `warn_long_query` đếm token thay vì đếm từ (§6.4).
3. **Dedupe xuyên video** — trả lại **44–50 slot** (không phải 52), vẫn là fix rẻ
   nhất tính theo điểm-thu-được/công-bỏ-ra.
4. **Nối `query_source` + kênh BM25 metadata vào đường TRAKE** — machinery đã viết
   xong và đã test (`event_texts()`, `metadata_prior`), chỉ thiếu dây nối trong
   `trake_search`. Hiệu ứng đo được: 161/185 → 1/185.
5. **Cap slot per video** — L29_V021 chiếm 14 slot ở Câu 13 là lãng phí rõ rệt.
6. **Tách query nhiều nhịp** — `aic_sequence_probe.py` đã chứng minh giá trị trên
   Câu 13 (0.4439 vs 0.4147), nhưng đây là thay đổi lớn nhất về mặt kiến trúc nên
   xếp sau.

---

# PHẦN B — xác minh `AIC_Round1_Search_Findings_and_SearchV2_Direction_2026-08-22.md`

## 9. Bối cảnh và cảnh báo về nền bằng chứng

### 9.1 Ba artifact được trích dẫn — đã có (cập nhật 22/8)

Bản đầu của mục này ghi ba artifact là "không tồn tại trong checkout". Chúng đã
được tải về `C:\Users\asus\Downloads\` ngày 22/8 và **toàn bộ §10 dưới đây được
viết lại dựa trên chúng**:

| Artifact | Trạng thái |
|---|---|
| `AIC_BTC_Round1_Postmortem_2026-08-21.md` | ✅ có (53 KB) |
| `AIC_BTC_Round1_Query_Forensics_2026-08-21.csv` | ✅ có (25 dòng, 23 cột) |
| `ui_export_20260821-143226_ws_6-0db71d` (bài nộp **đợt 1**) | ✅ có |
| `ui_export_20260821-152259_ws_6-0db71d` (bài nộp **đợt 2**) | ✅ có |
| `AIC_BTC_Round1_Search_Regression_Set_2026-08-21.json` | ❌ vẫn thiếu — nên khẳng định "9 case" chưa kiểm được |

**Xác nhận quan trọng đầu tiên từ chúng:** kiểu của 25 query trong forensic CSV
khớp **25/25** với tên file trong `SOTUYEN1-bo-de-thi/`
(`3:qa, 9:qa, 15:qa, 16:trake, 17:qa`, còn lại `kis`). Vậy **SOTUYEN1 chính là đề
thi Round 1 thật**, và `runs/d1/` + `runs/thunghiem_p1/` là bộ đề **thử nghiệm**.
Phân biệt này là bản lề của §12.1.

### 9.2 Một chi tiết cần thống nhất trước: chuỗi query dài bao nhiêu

Đo trên 25 file đề thật:

```
dài nhất : q23 = 491 ký tự · q6 = 468 · q17 = 433 · q18 = 413 · q8 = 406
ngắn nhất: q3  = 150 ký tự · q13 = 156 · q25 = 168
>150 ký tự: 24/25 query      >200 ký tự: 18/25 query
```

Nếu một exporter cắt ở 150 hoặc 200 ký tự thì **24/25 hoặc 18/25 query sẽ trông
như bị cắt** — khớp đúng "pattern" mà tài liệu B mô tả. Nhưng đó là bằng chứng
về **exporter**, không phải về Search.

---

## 10. Đóng hai câu hỏi P0 của tài liệu B

Tài liệu B đặt hai việc lên trước mọi experiment (§16). Cả hai đều trả lời được
ngay, và kết quả làm co lại đáng kể khối lượng việc của ngày 22/8.

### 10.1 P0 #1 — "Production Search có nhận full query không?" → **CÓ, nhưng vẫn mất đuôi**

Tài liệu B đưa ra hai khả năng:

> **Khả năng A** — chỉ report CSV truncate → `REPORTING BUG ONLY`
> **Khả năng B** — production query cũng truncate → `P0 Search bug`

Đo lại toàn tuyến thì **cả hai đều không mô tả đúng chuyện đang xảy ra**. Có một
cơ chế thứ ba, và nó nguy hiểm hơn cả hai.

**Tầng 1 — API: không cắt, mà từ chối.**

```
backend/api/aic_models.py:31            MAX_QUERY_CHARS = 4000
backend/api/aic_models.py:43,47         query_vi / query_en = Field("", max_length=MAX_QUERY_CHARS)
backend/api/aic_workspace_models.py:26  MAX_TEXT_CHARS  = 8000
backend/api/aic_workspace_models.py:46-48  btc_source_text / search_text_vi / search_text_en
```

Pydantic `Field(max_length=…)` **reject bằng 422**, không cắt âm thầm. Và ngưỡng
là 4000/8000 ký tự trong khi query dài nhất là **491 ký tự** — cách ngưỡng 8 lần.
→ **Không có string truncation ở tầng API.**

**Tầng 2 — Translator: không cắt trên đường mặc định.**

`VinaiTranslator.translate_many` (`backend/aic/translate.py:76-100`) tách câu
bằng `_sentences()` **trước**, rồi mới tokenize từng câu với `max_length=512` và
`generate(max_length=512)`. Query dài nhất 491 ký tự chia thành nhiều câu → không
câu nào chạm 512 token.

> ⚠️ Có một `max_length=200` ở `translate.py:124,129` — nhưng đó là
> `translate_nllb`, backend **không mặc định** (`BACKENDS = {"vinai": …,
> "nllb": …}`, production dùng vinai). Nếu ai đó đổi sang NLLB thì đây **sẽ**
> thành bug cắt thật. Đáng đánh dấu chứ chưa phải lỗi hiện tại.

**Tầng 3 — Text tower: CẮT, âm thầm, và đây mới là chỗ mất chữ.**

`SiglipTextEncoder.max_content_tokens = 63` (`backend/aic/encoder.py:236`).
Đo bằng chính tokenizer thật (§4.6):

```
17/25 truy vấn bị cắt cụt; trung vị mất 36% token
```

Và `arm1` + `arm2` chạy `query_chunking="off"` (§2), nghĩa là **2/3 arm để tower
tự cắt đuôi**.

**Kết luận cho tài liệu B:**

> Câu hỏi *"production Search có nhận full query không?"* có hai vế.
> **Vế chuỗi: CÓ** — `/api/aic/search` nhận đủ 100% ký tự, không tầng nào cắt.
> **Vế thực chất: KHÔNG** — 17/25 query mất trung vị 36% token ngay tại text
> tower, trước khi thành vector.
>
> Nên đây **không phải** `REPORTING BUG ONLY` (Khả năng A), cũng **không phải**
> string truncation ở payload (Khả năng B). Nó là **truncation ở tầng
> tokenizer** — không để lại dấu vết trong bất kỳ CSV forensic nào, vì chuỗi
> trong CSV *vẫn đầy đủ*. Đây chính là lý do audit end-to-end kiểu
> "so char length / SHA từng tầng" mà §2.3 đề xuất sẽ **báo PASS ở mọi tầng** và
> bỏ lọt hoàn toàn lỗi thật.

**Trực giác của tài liệu B đúng, cơ chế thì sai.** Và ví dụ họ tự chọn để minh
hoạ lại là bằng chứng mạnh nhất cho kết luận này — xem §11.1.

**Việc còn phải làm:** không phải audit end-to-end (đã xong, ở đây), mà là bật
`query_chunking` cho arm1+arm2 và sửa `warn_long_query` đếm token thay vì đếm từ
(§6.4).

### 10.2 P0 #2 — "embedding image = official keyframe = UI = submitted identity?" → **ĐÚNG, không phải P0 bug**

Tài liệu B (§7.1, §22.6) yêu cầu chứng minh invariant, và cảnh báo:

> Nếu embedding lại tạo từ decoded raw frame khác official JPG: đó là **P0
> corpus/data alignment bug**.

Kiểm được cả ba nhánh:

**(a) arm1 / CLIP — không hề đọc ảnh.**
`pipelines/build_aic_corpus.py` đọc **feature `.npy` do BTC cung cấp sẵn**
(`data/clip-features-32-aic25-b1/clip-features-32/*.npy`) cộng với
`map-keyframes/*.csv`. Embedding là của chính BTC → aligned theo định nghĩa.

**(b) arm2 / arm3 — đọc đúng official JPG.**
`pipelines/embed_aic_keyframes.py:83-91` đọc
`{keyframes_dir}/{video_id}/{n:03d}.jpg` với `DEFAULT_KEYFRAMES_DIR =
Path("data/keyframes")`, xếp theo đúng ordinal `n` của map-keyframes. Docstring
ghi rõ: *"row `i` (0-based) == keyframe `n = i + 1`"*, và `build_corpus`
re-check `block.shape[0] == len(video)` từng video nên lệch số là **fail lớn
tiếng**, không âm thầm.

**(c) Kiểm đếm toàn corpus — 873/873 khớp.**

```
KIEM TRA ALIGNMENT: so JPG == so dong map-keyframes == so row trong corpus
  video khop hoan toan : 873/873
  video lech           : 0
  thieu map-keyframes  : 0
```

**(d) Và cái bẫy `frame_idx` thì đã có switch sẵn.**
`build_aic_corpus.py:110-113` có `--frame-index-mode` với hai lựa chọn:
`btc` (**mặc định** — dùng `frame_idx` nguyên văn từ map-keyframes) và `decoded`
(tính lại `round(pts_time * fps)`). Mặc định là nhánh an toàn.

**Kết luận cho tài liệu B:**

> Invariant `embedding image = official keyframe image = submitted identity`
> **đúng**, kiểm được ở cả ba tầng và khớp 873/873 video.
>
> Hiện tượng họ quan sát được — official JPG là scene A còn raw decode tại
> `frame_idx` là scene B gần cut — là **đúng chính cái mà họ tự gọi là trường hợp
> lành tính**: *"review visualization problem"*. Corpus **không** embed từ raw
> decode. Đây **không phải P0 data-alignment bug**, và có thể gạch khỏi việc
> 22/8.
>
> Việc còn lại rất nhỏ: đảm bảo **UI viewer** cũng hiển thị official JPG chứ
> không decode lại từ video ở `frame_idx` — đó mới là chỗ sinh ra hiểu nhầm.

---

### 10.3 Forensic CSV: pattern 150/200 là thật — và chứng minh được nó chỉ ở exporter

Có file rồi thì kiểm được trực tiếp. Đo độ dài từng cột trên cả 25 dòng:

```
len(source_text_summary): TẤT CẢ = 150        (không có giá trị nào khác)
len(search_text_vi)     : 24×150, 1×92 (q16)  (92 vì bản VI của q16 vốn ngắn hơn)
len(search_text_en)     : nhiều dòng = 200 chằn
```

Quan sát của tài liệu B **chính xác**: hai cột bị chặn cứng ở **150**, một cột ở
**200**. Và 24/25 query dài hơn 150 ký tự nên gần như dòng nào cũng trông như bị
cắt — đúng như họ mô tả.

**Nhưng đây là bằng chứng quyết định rằng việc cắt chỉ xảy ra ở exporter:**

Với mỗi query, so đoạn VI **nằm sau vết cắt 150 ký tự** với nội dung của
`search_text_en`:

| Query | Đoạn VI bị cắt mất | `search_text_en` có nội dung đó không? |
|---|---|---|
| q1 | *…người đội nón có màu đỏ* | ✅ *"...three wear **red hats**"* |
| q2 | *…cảnh cận con đập dưới trời mưa* | ✅ *"...a close shot of the same **dam in the rain**"* |
| q4 | *…hai nhân viên mặc áo xanh lá đang…* | ✅ *"...two **keepers in green shirts weighing an animal** and writing down the figures"* |
| q5 | *…khung quay chậm (slow motion) cảnh lắc chảo…* | ✅ *"...ending with a **slow motion shot of the pan being shaken over the fire**"* |
| q6 | *…Bên phải là một ph[ụ nữ]…* | ✅ *"...a **woman** in black office clothes and a pink purple headscarf"* |

Bản dịch tiếng Anh **chứa nội dung nằm ngoài vết cắt của tiếng Việt**. Điều đó
chỉ có thể xảy ra nếu bản dịch được tạo từ **văn bản VI đầy đủ**. Nếu production
đã cắt VI xuống 150 ký tự trước khi dịch thì "red hats", "dam in the rain",
"weighing an animal" không thể xuất hiện.

→ **Khả năng A của tài liệu B (`REPORTING BUG ONLY`) được xác nhận bằng bằng
chứng, không phải suy luận.** Kết luận §10.1 giữ nguyên: chuỗi đi qua production
đầy đủ; chỗ mất chữ là tokenizer.

> **Việc cần làm (nhỏ, nhưng làm ngay):** exporter phải ghi thêm cột
> `vi_chars_total` / `en_chars_total` / `vi_tokens` / `truncated_by_tower`, hoặc
> bỏ hẳn cap 150/200. Chính cái cap này đã làm cả một tài liệu phải dựng lên hai
> giả thuyết và xếp một P0 giả lên đầu lịch. Đó là chi phí thật của một cột báo
> cáo bị cắt.

### 10.4 `human_moves`: năm con số "rank rất sâu" đều đúng

Tài liệu B §0 viết: *"operator phải kéo candidate từ các rank rất sâu như 91, 87,
80, 47, 36"*. Cột `human_moves` xác nhận **cả năm**:

| Query | `human_moves` | Rank sâu nhất |
|---|---|---|
| q7 | `91->2; 3->1` | **91** |
| q17 | `40->2; 87->3` | **87** |
| q21 | `27->1; 80->1` | **80** |
| q8 | `28->1; 47->2; 37->3; 33…` | **47** |
| q14 | `5->2; 8->3; 36->4; 29->…` | **36** |

Thêm bối cảnh mà tài liệu B không nêu: **q8 và q14 chính là cặp query trùng nhau**
(§11.3). Operator đã review **cả hai** — `28->1;47->2;37->3;33…` và
`5->2;8->3;36->4;29->…` — tức là **làm lại toàn bộ công việc trên cùng một đề
bài**, và còn ra hai thứ tự khác nhau. Đây là chi phí cụ thể của việc không phát
hiện duplicate, và là lý do `DUPLICATE_QUERY_GROUP` đáng làm ngay ở ngày đầu.

### 10.5 Bức tranh thật của Round 1 theo forensic CSV

| Chỉ số | Giá trị |
|---|---|
| `reviewed = True` | **15/25** |
| `reviewed = False` | **10/25** |
| `not_found = True` | **0/25** |
| `correctness = SUBMITTED_BUT_UNVERIFIED` | **21/25** |
| `correctness = SUSPECTED_WRONG` | 3 (q1, q2, q3) |
| `correctness = CONFIRMED_WRONG` | 1 (**q16**) |
| `problem_class = none-identified` | **21/25** |

Điều này ủng hộ mạnh luận điểm trung tâm của tài liệu B (§1.1): **21/25 câu ở
trạng thái "đã nộp nhưng chưa ai xác minh"**, và `problem_class` của chúng là
`none-identified` — không phải vì không có lỗi, mà vì **chưa ai nhìn**.

Phần A của tài liệu này chính là việc "nhìn" đó cho 6 câu trong số 21 câu ấy, và
kết quả là **4 câu sai chắc chắn** (q12, q18, q19 sai frame; q13 sai video) cộng
hai câu có chẩn đoán phải sửa. Nếu tỉ lệ đó giữ nguyên trên 21 câu, con số thật
của Round 1 tệ hơn nhiều so với những gì bảng trên thể hiện.

**Ba câu `SUSPECTED_WRONG` — đối chiếu với Phần A:**

- **q1** — `human-review/query-formulation`, evidence: *"không có khung nào vừa
  'hai tay chạm mũi chân' vừa 3 nón đỏ"*. Phần A đo được q1 **45 token, không bị
  cắt** → toàn bộ ràng buộc tới được encoder. Vậy đây là giới hạn suy luận thật,
  đúng loại việc cần structured verifier (§11.2).
- **q2** — `retrieval-miss`, evidence: frame nộp là bảng chữ overlay, không phải
  bản đồ 4 công trình thuỷ lợi. q2 mất **0%** (53 token) → cũng không phải lỗi
  truncation.
- **q3** — `qa-answer/mapped-keyframe-sparsity`, evidence: *"cảnh cần
  t=866.9–868.6s chỉ có ĐÚNG 1 mapped keyframe (n=204)"*. Đây là ca
  `NO_EXACT_MAPPED_FRAME` có thật, đo được — xác nhận §22.7 của tài liệu B bằng
  một ví dụ cụ thể.

---

## 11. Những phát hiện của tài liệu B được số đo ở Phần A xác nhận

### 11.1 Ví dụ p1-7 của họ là bằng chứng chính xác nhất cho luận điểm của họ

Tài liệu B §2.1 chọn p1-7 làm ví dụ:

> Query p1-7 không chỉ nói về cà rốt. Query còn mô tả trạng thái bắt đầu là
> **cà rốt hình sao đang được luộc trong rổ lưới và đảo bằng đũa**, rồi kết thúc
> bằng một đĩa thành phẩm với nhiều thuộc tính cụ thể.

Đề thật:

> *"Đoạn clip **bắt đầu** bằng cảnh cà rốt cắt hình ngôi sao đang được luộc trong
> nồi nước sôi, đặt trong rổ lưới kim loại và được đảo bằng đôi đũa gỗ. Đoạn clip
> **kết thúc** bằng hình ảnh đĩa rau củ luộc và đồ chiên được trình bày đẹp mắt,
> gồm đậu bắp, súp lơ, cà rốt hình ngôi sao, bí xanh, chén nước chấm màu hồng ở
> giữa và đôi đũa màu hồng nhạt đặt bên phải"*

Audit tokenizer cho p1-7: **103 token, mất 39%**, và đoạn mất là:

> *"…gồm đậu bắp, súp lơ, cà rốt hình ngôi sao, bí xanh, chén nước chấm màu hồng
> ở giữa và đôi đũa màu hồng nhạt đặt bên phải"*

Tức là **toàn bộ danh sách thuộc tính phân biệt của cảnh kết thúc** không bao giờ
tới encoder. Cảnh mở đầu sống sót, cảnh kết thúc bị xoá sạch. Đây đúng là điều
tài liệu B dự đoán — chỉ khác là nó xảy ra ở tokenizer chứ không ở exporter.

### 11.2 Nhưng ví dụ p1-1 của họ thì ngược lại — và đó là tin tốt

Tài liệu B §10 dùng p1-1 làm ví dụ count/attribute:

> - hơn 5 người; thành hàng; hai tay chạm mũi chân; 1 người đeo kính; 3 người đội nón đỏ.

Đề thật khớp đủ 5 ràng buộc. Nhưng audit cho p1-1: **45 token, `ok`, mất 0%**.

→ **Toàn bộ ràng buộc của p1-1 đều tới được encoder.** Nghĩa là thất bại
count/attribute ở câu này **không** do truncation, mà là giới hạn suy luận thật
của model. Điều này **củng cố** §10 của họ (structured verifier là cần thiết
thật), đồng thời loại bỏ một giả thuyết cạnh tranh — một kết quả sạch.

Bài học chung: **phải tách hai lớp trước khi quy trách nhiệm cho model.** Với
q7/q12/q18 thì model chưa từng thấy dữ kiện; với q1 thì model thấy đủ mà vẫn sai.
Hai lỗi này cần hai fix khác hẳn nhau.

### 11.3 Trùng query — đúng tuyệt đối

```
DUPLICATE (sha cb50ee9f70444451): ['query-p1-8-kis', 'query-p1-14-kis']  len=406
tong file: 25   unique: 24
```

Hai file **giống hệt nhau từng byte** sau khi normalize khoảng trắng. Xác nhận
`24 unique query` ✅. Đề xuất `DUPLICATE_QUERY_GROUP` bằng SHA256 (§22.15) là
đúng và rẻ — chính lệnh trên là bản implement tối giản.

Ghi chú thêm: hai câu này còn xuất hiện trong audit cắt cụt với **cùng 98 token,
cùng 36%, cùng đoạn bị mất** — nên bảng truncation ở §4.6 vốn đã mang sẵn dấu vân
tay của cặp trùng này, chỉ là chưa ai đọc ra.

### 11.4 Luận điểm "video-first + within-video localization" khớp với số đo Phần A

Tài liệu B đặt đây là thay đổi kiến trúc ROI cao nhất (§23). Số đo ở Phần A ủng
hộ, và còn chỉ ra **vì sao** nó cần thiết:

| Bằng chứng từ Phần A | Ủng hộ luận điểm nào của B |
|---|---|
| Câu 12: đúng video ở rank 4, nhưng đúng frame ở rank 97 | `MOMENT_RANKING_FAILURE` là failure class có thật, tách khỏi video recall |
| Câu 19: đúng video xuất hiện 5 lần, frame gần nhất lệch **+51s** | `FRAME_LOCALIZATION_MISS_TOP100` — đúng video, moment không có trong top-100 |
| Câu 18: đúng video, nhưng rank 1 là title card cách đáp án ~190s | Cùng pattern |
| Câu 24: cửa sổ đáp án 31s gộp thành **1 shot** → chỉ 1 frame được vào list | **Cơ chế** gây ra pattern trên: `slots.py:67-75` × over-merge |

Điểm bổ sung quan trọng: tài liệu B mô tả `correct video / wrong moment` như một
vấn đề **ranking**. Số đo cho thấy ở ít nhất ba câu nó là vấn đề **cấu trúc** —
luật một-frame-mỗi-shot cộng với corpus gộp shot quá tay khiến các frame đúng
*không được phép* vào danh sách, bất kể điểm số. Một reranker mạnh hơn sẽ **không
sửa được** điều đó, vì frame đúng chưa từng lọt vào tập ứng viên để mà rerank.

→ Fix "re-shot so400m về parity" (§8, ưu tiên 1) là **điều kiện cần** cho Phase 2
của tài liệu B. Làm within-video localization trên corpus gộp shot 3.2x thô vẫn
sẽ bị nghẽn ở cùng chỗ.

---

## 12. Chỗ tài liệu B cần sửa, và lịch 22/8 co lại còn gì

### 12.1 TRAKE validator — ⚠️ ĐÃ SỬA LẠI sau khi có artifact đợt 2

> **Đính chính.** Bản đầu của mục này kết luận *"validator đã có sẵn, không cần
> fix; q16 có 3 event / 3 frame — không có mismatch"*. **Kết luận đó sai.** Sau
> khi có `AIC_BTC_Round1_Query_Forensics_2026-08-21.csv` và hai bản
> `ui_export_…ws_6-0db71d`, bằng chứng cho thấy q16 **đã hỏng thật ở đợt 1**, và
> tài liệu B đúng. Nguyên nhân gốc còn nghiêm trọng hơn cả điều tài liệu B nêu.

**Sự thật đo được:**

| | Nội dung dòng đầu | Số frame/row |
|---|---|---|
| Đợt 1 (`Downloads/submission/submission/`) | `L24_V043,6820,8867,15500` | **3** |
| Đợt 2 (`ui_export_20260821-152259_ws_6-0db71d`) | `L24_V043,6695,6820,8867,15500` | **4** |

Forensic CSV ghi q16 là `CONFIRMED_WRONG`, `confidence=high`,
`changed_between_subs=True`, `problem_class = "submission-format (dot 1) +
trake-localization (dot 2)"`, với evidence:

> *"Dot 1 moi dong chi co 3 frame ID trong khi manifest n_events=4 → BTC grader
> loai. Dot 2 du 4 ID nhung E2/E4 chua bao gio duoc xac minh trong L24_V043"*

**Nguyên nhân gốc — nặng hơn "validator thiếu check":**

Trong repo này **không có manifest nào của đề Round 1 thật**. Hai manifest duy
nhất tồn tại — `runs/d1/manifest.jsonl` và `runs/thunghiem_p1/manifest.jsonl` —
**giống hệt nhau** và mô tả **bộ đề thử nghiệm**, không phải đề thi:

| | Đề thật (SOTUYEN1) | `runs/d1` + `runs/thunghiem_p1` |
|---|---|---|
| Số query | 25 | **24** |
| q17 | `qa` | `kis` |
| q18 | `kis` | **`trake`** |
| q19 | `kis` | `qa` |
| q22 | `kis` | `qa` |
| q4 | `kis` | **`trake`** |
| q9 | `qa` | `kis` |
| q16 nội dung | lân **trắng** mũi đỏ · E1 hai rồng vàng · E2 lân xoay trên trụ · E3 dùi chạm kẻng đồng | lân **vàng đen trắng** · E1 quay trên cột số 4 · E2 4 chân chạm đất · E3 chào giám khảo · E4 chào rồng |
| q16 `n_events` | *(không có manifest)* | **4** |

Kiểu query khớp 25/25 giữa forensic CSV và `SOTUYEN1-bo-de-thi/` → **SOTUYEN1 là
đề thi thật**, `runs/d1` là đề thử nghiệm.

Nên `n_events=4` mà forensic CSV dẫn ra **đến từ q16 của đề THỬ NGHIỆM** — một
câu múa lân hoàn toàn khác, thật sự có 4 event. Đề thi thật chỉ có 3 nhãn
`E1/E2/E3` cộng một câu context mở đầu.

→ Lưới an toàn không chỉ "bị tắt vì thiếu manifest". Nó **đang chĩa vào nhầm đề
thi**.

**Đánh giá lại các khẳng định của tài liệu B:**

| Khẳng định của B | Thực tế |
|---|---|
| Validator không kiểm `n_events` | ⚠️ **Code có kiểm** (`validate_submission.py:611-619` và `:1133-1141`), kèm cả check thứ tự thời gian (dòng 1172+) mà B không nhắc |
| Round 1 có mismatch lọt lưới | ✅ **ĐÚNG** — q16 đợt 1 nộp 3 frame, bị đánh giá là hỏng format |
| Cần fix trước đợt 2 | ✅ **ĐÚNG**, và gấp hơn B nghĩ |

Tức là: **code đúng, dữ liệu vào sai.** Cả hai check đều gate sau
`if manifest is not None` / `if n_events is not None`, nên khi chạy không kèm
`--query-manifest` — hoặc kèm một manifest của đề khác — validator **im lặng cho
qua**. Đó chính xác là chuyện đã xảy ra.

**Một câu còn để ngỏ, phải hỏi BTC:** đề thật q16 có 3 nhãn `E`, nhưng đợt 2
nộp 4 frame (chèn `6695` = `fused_top1` làm frame mở đầu), ngụ ý câu context
*"Đoạn video bắt đầu bằng ảnh cận đầu một con lân trắng…"* được tính là một
event. Không đọc được grader của BTC nên **không xác minh được 3 hay 4 mới
đúng**. Đây là câu hỏi phải chốt trước đợt 2 — xem `PlanSauDot1.md` T1.3.

→ Việc cần làm: **sinh manifest từ chính bộ đề đang thi và bắt buộc
`--query-manifest` (fail-closed khi thiếu)**, cộng một gate chặn manifest lệch bộ
đề. Không phải "viết thêm check" — mà là "đừng để check chạy trên đề sai".

### 12.2 Bảng cập nhật cho lịch 22/8

Tài liệu B (§15 Phase 0, §16) xếp 6 việc trước mọi thứ khác. Sau xác minh:

| Việc 22/8 theo tài liệu B | Trạng thái sau xác minh |
|---|---|
| 1. Audit query truncation end-to-end | ✅ **XONG** (§10.1) — và audit theo cách B đề xuất (so char/SHA từng tầng) sẽ **báo PASS và bỏ lọt lỗi thật**. Kết quả: 17/25 mất trung vị 36% tại tokenizer |
| 2. Audit keyframe/index/UI/submission alignment | ✅ **XONG** (§10.2) — invariant đúng, 873/873. Còn lại: xác nhận UI viewer dùng official JPG |
| 3. Tạo benchmark 24 unique query | ⏳ Còn phải làm — nhưng phần "phát hiện duplicate" thì ✅ xong (§11.3), là 6 dòng Python |
| 4. Silver-label Round 1 | ⏳ Còn phải làm. **Phần A đã cung cấp sẵn 5 nhãn confidence cao**: q12→`L22_V029,6261`; q18→`L26_V389` t=229.3–256.0s; q19→`L24_V035,14732`; q24→`L29_V001` kf226/227/232; q13→`L29_V021` (nhịp 1–2 chắc, nhịp 3 chưa ground được) |
| 5. Replay exact Round 1 baseline | ⏳ Còn phải làm |
| 6. Lưu raw candidates từng arm | ⏳ Còn phải làm |
| *(B liệt kê là task 24/8)* Fix TRAKE validator | 🔴 **Nâng lên P0** (§12.1) — code đã đúng, nhưng manifest chĩa nhầm bộ đề và đã làm hỏng q16 đợt 1 |
| 🔴 **MỚI — không báo cáo nào bắt được** | Repo **không có manifest của đề thi thật**; hai manifest hiện có mô tả đề thử nghiệm (24 câu, q18/q4 = trake, q16 `n_events=4`) |

Hai trong sáu việc P0 đã đóng và một việc xong một phần — nhưng **xuất hiện một
P0 mới thay vào**, và nó nguy hiểm hơn cả hai cái cũ vì đã gây mất điểm thật ở
đợt 1. Ngày 22/8 nên dồn vào: sinh manifest đúng đề (§12.1), rồi benchmark +
silver labels + replay + raw arm candidates.

### 12.3 Một cảnh báo về phương pháp

Tài liệu B viết (§2.3, in đậm):

> **Không tune model/RRF trước khi việc này được xác minh.**

Nguyên tắc đúng và nên giữ. Nhưng cần thêm một vế, vì §10.1 vừa cho thấy nó có
thể phản tác dụng: **một audit đo sai tầng sẽ cấp chứng nhận PASS cho một lỗi
đang tồn tại.** Audit chuỗi ký tự theo đúng tuyến mà §2.3 vạch ra
(`.txt → workspace → /search → service → arm input`) sẽ khớp SHA ở **mọi** tầng
và kết luận "không có truncation" — trong khi 17/25 query vẫn đang mất trung vị
36% token.

Tầng phải đo là **cái mà encoder thật sự nhìn thấy**, không phải chuỗi đi qua
API. Cụ thể: `encoder.count_tokens(text)` so với `encoder.max_content_tokens`,
đúng như `runs/qa_inspect/truncation_audit.py` đang làm.

---

## 13. Lệnh tái lập cho Phần B

Phát hiện query trùng (SHA256 sau normalize khoảng trắng):

```bash
python -c "import hashlib,pathlib,collections; d=collections.defaultdict(list); [d[hashlib.sha256(' '.join(p.read_text(encoding='utf-8').split()).encode()).hexdigest()].append(p.stem) for p in pathlib.Path(r'C:\Users\asus\Downloads\SOTUYEN1-bo-de-thi').glob('query-p1-*.txt')]; print([v for v in d.values() if len(v)>1], len(d),'unique')"
```

Kiểm alignment JPG / map-keyframes / corpus trên cả 873 video:

```bash
python -c "import csv,pathlib,json,collections; KF=pathlib.Path('data/keyframes'); MAP=pathlib.Path('data/map-keyframes-aic25-b1/map-keyframes'); c=collections.Counter(json.loads(l)['video_id'] for l in open('data/aic_corpus/rows.jsonl',encoding='utf-8')); bad=[(d.name,sum(1 for _ in d.glob('*.jpg')),sum(1 for _ in csv.DictReader((MAP/(d.name+'.csv')).open(newline='',encoding='utf-8'))),c[d.name]) for d in KF.iterdir() if d.is_dir()]; print('lech:',[b for b in bad if b[1]!=b[2] or b[2]!=b[3]],'/',len(bad))"
```

Xác nhận giới hạn ký tự ở tầng API (không phải nơi mất chữ):

```bash
grep -n "MAX_QUERY_CHARS\|MAX_TEXT_CHARS" backend/api/aic_models.py backend/api/aic_workspace_models.py
```
