# Plan50Query.md — 50 query Q&A/TRAKE + U1 · U2 · U7

> **Bàn giao cho: máy 32 GB.** Viết 2026-08-10.
> Thay thế phần "Bước làm" của [Plan4GB.md §U1/§U2](Plan4GB.md) — file đó viết
> cho máy 4 GB và có 7 chỗ sai đã liệt kê ở §1 dưới đây.
>
> **Mốc cứng: đợt nộp 1 là 19g30 ngày 21/8.** Còn **11 ngày**. Toàn bộ lịch ở
> §7 tính ngược từ mốc này.

---

## 0. TL;DR

| | |
|---|---|
| **Mục tiêu** | 25 query Q&A + 25 query TRAKE, **có GT thật**, chạy được end-to-end và chấm được |
| **Trạng thái hiện tại** | **20 skeleton, 0 GT.** Mọi `t` đều `null`, mọi `answers` đều rỗng, query còn `<<...>>` |
| **Cách lấy GT** | Claude lái **browse panel** xem YouTube — quy trình đã **đo thật và chạy được**, xem §3 |
| **Chặn trước khi annotate** | 8 lỗi ở §1. Chưa sửa mà annotate là phải làm lại |
| **Phát hiện lớn nhất của phiên này** | Nhãn object detector **sai thật sự**, không chỉ "thiên vị" — q301 hỏi "hải sản gì" trong khi cảnh đó là **rùa biển trong phóng sự bảo tồn**. Xem §1.5 |
| **Con số cần dè chừng** | TRAKE với cửa sổ 9 frame + keyframe thưa 4,1 s → R-score kỳ vọng **≈ 7 %**. Đây là con số thật, không phải bug. Xem §5.3 |
| **Việc KHÔNG nên giao cho máy 32 GB** | **U7 như đã viết** — nó là thí nghiệm *của máy 4 GB*. Xem §6 |

---

## 1. Phải sửa trước khi annotate (8 việc, ~1 ngày)

Annotate trước rồi sửa sau = phải annotate lại. Làm hết mục này trước khi mở
video đầu tiên.

### 1.1 F1 — Cửa sổ GT TRAKE đang rộng gấp ~12 lần

`data/eval/gt_timestamps_btc_qa_trake.jsonl` gán `w: 2.0` cho **mọi** dòng, cả
Q&A lẫn TRAKE. `w` là nửa-độ-rộng tính bằng **giây**
([aic_make_gt.py:64](../../scripts/aic_make_gt.py:64)), nên khoảng ra là
`2·w·fps + 1` frame:

| `w` | fps 25 | fps 30 | BTC nói gì |
|---|---|---|---|
| **2.0 (hiện tại)** | **101 frame** | **121 frame** | — |
| BTC, TRAKE | | | *"thường dưới 10 frame"* ([btc_email:19](btc_email_questions_2026-08-09.md:19)) |
| BTC, ví dụ Q&A `[800,900]` | | | 101 frame |
| BTC, ví dụ KIS `[500,510]` | | | 11 frame |

→ **Q&A giữ `w = 2.0`** — nó khớp đúng ví dụ Q&A của BTC, đây là lựa chọn có
căn cứ chứ không phải tình cờ.
→ **TRAKE phải hẹp lại.** Nhưng `w` tính bằng giây thì cùng một `w` cho ra số
frame khác nhau trên fps khác nhau (batch 1 có 25.0 / 26.44 / 29.97 / 30.0), mà
luật BTC phát biểu bằng **frame**.

**Việc cần làm:** thêm khoá `w_frames` vào `aic_make_gt.py`, ưu tiên hơn `w`:

```python
# trong build_entry, trước khi gọi time_to_range
if "w_frames" in row:            # nửa-độ-rộng tính bằng FRAME, độc lập fps
    c = round(t * fps)
    ranges = [[max(0, c - wf), c + wf]]
```

`w_frames: 4` → đúng **9 frame** trên mọi fps. Đặt cho toàn bộ 25 dòng TRAKE.
Thêm `--width-frames` tương ứng cho
[aic_gt_variants.py](../../scripts/aic_gt_variants.py) (script này đã có
`--width-seconds` để quét độ nhạy — dùng lại, đừng viết mới).

**DoD:** `w_frames` có test trong `tests/test_aic_make_gt.py` cho cả 25.0 và
30.0 fps, ra đúng 9 frame ở cả hai.

### 1.2 F2 — Lệnh trong Plan4GB §U2 chạy không được

| Chỗ | Sai | Đúng |
|---|---|---|
| [Plan4GB:241](Plan4GB.md:241) | truyền JSONL như positional | `aic_search.py` bắt buộc `--queries-file` ([aic_search.py:113](../../scripts/aic_search.py:113)); chỉ `aic_trake.py` mới nhận positional |
| [Plan4GB:245](Plan4GB.md:245) | chấm riêng `trake.csv` bằng GT gộp | `aic_eval.py --require-full-coverage` mặc định **on** → **exit 2** ([aic_eval.py:141](../../scripts/aic_eval.py:141)) |
| [Plan4GB:222](Plan4GB.md:222) | `query_manifest_btc.jsonl` | `query_manifest_qa_trake.jsonl` |
| [Plan4GB:212](Plan4GB.md:212) | ví dụ Q&A thiếu `answers` | thiếu `answers` là `aic_make_gt` **fail** ([aic_make_gt.py:99](../../scripts/aic_make_gt.py:99)) |
| [Plan4GB:213](Plan4GB.md:213) | `q321` gán `type: trake` | q311–q325 là **khối Q&A** ([HuongDanViet30Query.md:11](HuongDanViet30Query.md:11)); TRAKE là q361–q375 |
| [Plan4GB:224](Plan4GB.md:224) | "≥20 Q&A + ≥20 TRAKE" | **25 + 25** |
| [HuongDanViet30Query.md:62,82](HuongDanViet30Query.md:62) | `PYTHONIOENCODING=utf-8 ...` | cú pháp Bash. PowerShell: `$env:PYTHONIOENCODING='utf-8'` rồi mới gọi |

Lệnh Q&A đúng:

```bash
.venv/Scripts/python.exe scripts/aic_search.py --queries-file data/eval/queries_qa.jsonl --type qa --review-out runs/qa_review.csv -o runs/qa.csv
```

**Lưu ý — hai script dùng hai cờ khác nhau, cả hai đều đúng, đừng "sửa" nhầm:**
`aic_apply_answers.py --require-complete` mặc định **on**
([aic_apply_answers.py:164](../../scripts/aic_apply_answers.py:164)); còn
packer/validator dùng `--allow-partial` (mặc định off, tức fail-closed) —
[aic_pack_submission.py:107](../../scripts/aic_pack_submission.py:107),
[validate_submission.py:937](../../scripts/validate_submission.py:937).

### 1.3 F3 — Chấm được từng loại riêng

`aic_eval.py` không có cờ lọc theo `type`, và giá trị trung bình luôn lấy trên
**toàn bộ** GT ([aic_eval.py:113](../../scripts/aic_eval.py:113)). Nên chấm
`trake.csv` bằng GT gộp 50 câu thì dù có `--no-require-full-coverage` cũng ra
điểm bị chia đôi — sai, không phải chỉ khó chịu.

**Việc cần làm:** thêm `--only-type {qa,trake,kis}` vào `aic_make_gt.py`, sinh
ra 3 file từ **một** file timestamp nguồn:

```bash
scripts/aic_make_gt.py data/eval/gt_timestamps_btc_qa_trake.jsonl --only-type qa    -o data/eval/aic_ground_truth_qa.jsonl
scripts/aic_make_gt.py data/eval/gt_timestamps_btc_qa_trake.jsonl --only-type trake -o data/eval/aic_ground_truth_trake.jsonl
scripts/aic_make_gt.py data/eval/gt_timestamps_btc_qa_trake.jsonl                   -o data/eval/aic_ground_truth_qa_trake.jsonl
```

Giữ một nguồn sự thật duy nhất, không copy-paste file timestamp.

### 1.4 F4 — `--translate` vẫn nạp NMT khi đã có vector sẵn

[aic_search.py:313](../../scripts/aic_search.py:313) kiểm `args.translate` độc
lập với `--query-embedding-file`, nên chạy precomputed mà lỡ để `--translate` là
vẫn nạp vinai — đúng cái mà chế độ này sinh ra để tránh. Tài liệu ghi
`--translate` bị "ignored"; code thì không.

```python
if args.query_embedding_file and args.translate:
    parser.error("--query-embedding-file already carries pooled vectors; --translate would load NMT for nothing")
```

### 1.5 F5 — Viết lại mẫu Q&A: sai loại, lộ đáp án, và **sai sự thật**

Ba vấn đề, nặng dần:

**(a) Sai loại.** 10/10 câu hiện tại hỏi *nhận dạng vật thể*. Spec ưu tiên chữ,
tên, số, đồng hồ, biển hiệu. → ít nhất **6/10** phải đổi sang OCR / tên riêng /
số đếm / giờ.

**(b) Lộ đáp án.** [q305](../../data/eval/queries_qa.jsonl:5) tả cảnh là *"kệ
sách/tủ sách phía sau"* rồi hỏi *"phía sau giáo viên là vật dụng gì"*.
[q307](../../data/eval/queries_qa.jsonl:7) nếu điền tên món vào `<<...>>` thì
câu hỏi "thuộc loại món gì" cũng lộ theo.
→ **Quy tắc mới, ghi vào guide:** phần mô tả cảnh **không được nêu hoặc ám chỉ**
đáp án. Viết xong tự kiểm: *che câu hỏi đi, đọc mô tả — có đoán ra đáp án không?*

**(c) Sai sự thật — cái này mới là nghiêm trọng.** Đã xem trực tiếp
`L21_V001` tại `t = 752.833` (đúng `n = 186`, chỗ mà `_hint` chỉ tới):

- object detector gán nhãn **`Fish` + `Marine mammal`**
- khung hình thật là **rùa biển**, trong phóng sự **bảo tồn** của Ý — dòng chữ
  cháy trên hình: *"ITALIA: SỬ DỤNG CHÓ ĐÁNH HƠI TỔ TRỨNG RÙA BIỂN — ĐỂ BẢO VỆ"*

q301 hỏi *"Loại **hải sản** chính xuất hiện… tên là gì?"* — cảnh đó **không có
hải sản nào**. Câu hỏi vô nghĩa, không phải chỉ lệch loại.

→ Đây không còn là "selection bias" mà là **nhãn sai**. Hệ quả bắt buộc:
**mọi query phải viết SAU khi đã xem khung hình thật**, không bao giờ viết từ
`_hint`/nhãn detector. `_hint` chỉ dùng để *chọn chỗ đáng tua tới*, và sau khi
xem thì phải sẵn sàng vứt nó đi.

### 1.6 F6 — Hai TRAKE có event trùng shot

Kiểm trên `data/aic_corpus/rows.jsonl` với chính các mốc trong `_hint`:

| Query | Event | t | shot_id |
|---|---|---|---|
| [q353](../../data/eval/queries_trake.jsonl:3) `L26_V001` | 2 | 12.0 s | **8** |
| | 3 | 19.1 s | **8** ← trùng |
| [q355](../../data/eval/queries_trake.jsonl:5) `L26_V100` | 2 | 16.8 s | **10** |
| | 3 | 20.5 s | **10** ← trùng |

8 query TRAKE còn lại: mỗi event một shot riêng, không sao.

Hai event cùng shot thì hệ thống gần như chắc chắn trả về cùng một frame cho cả
hai → mất 1 điểm event *do đề bài*, không phải do model. Xem live rồi thay ít
nhất một event bằng khoảnh khắc thuộc cảnh khác hẳn.

### 1.7 F7 — Sửa cách ghi trạng thái (3 chỗ)

| Chỗ | Đang ghi | Sự thật |
|---|---|---|
| Plan4GB §U1 | "20 GT đã xong" | **20 skeleton chờ annotate.** Chạy thật hôm nay: `FAIL: 20 bad row(s); no output written` |
| [Plan4GB:162](Plan4GB.md:162) | "GT sạch / không thiên vị" | **"không thiên vị theo lưới keyframe"**. Chọn cảnh theo nhãn detector vẫn là selection bias — và theo §1.5, còn tệ hơn thế |
| Plan4GB §U4 | mô tả trạng thái cũ | **U4 xong.** Packer + validator fail-closed; opt-out là `--allow-partial` |

### 1.8 F8 — Gỡ mâu thuẫn 19g30

Hai tài liệu nói ngược nhau, và **tài liệu ghi "chưa xác nhận" mới là tài liệu sai**:

- [btc_email:22](btc_email_questions_2026-08-09.md:22): group BTC **đã công bố**
  19g30 các ngày 21/8, 28/8, 4/9
- `PlanCompetition.md`: ghi chưa có xác nhận

→ **Ngày và giờ: coi như đã chốt**, lên lịch theo nó ngay.
→ **Chưa biết** (vẫn nằm ở câu 3 của mail): mỗi đợt kéo dài bao lâu, tối đa bao
nhiêu lượt, và tính **lượt cuối hay lượt tốt nhất**. Sửa `PlanCompetition.md`
cho đúng hai vế này — đừng gộp thành một dấu hỏi.

---

## 2. Chọn video: thoát khỏi 10 video của detector

20 skeleton chỉ dùng 10 video, chọn theo nhãn detector. 30 câu mới phải mở rộng
và chọn **độc lập với detector**.

**Chỉ tiêu phủ:** ≥ 20 video khác nhau trên tổng 50 query, ≥ 12 video **không**
nằm trong 10 video hiện có.

**Cách chọn không đụng detector** — bốc theo *thể loại* từ `media-info`, không
theo nhãn object:

```bash
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe -c "import json,glob,random,os
random.seed(21)
rows=[]
for f in glob.glob('data/media-info-aic25-b1/media-info/*.json'):
    m=json.load(open(f,encoding='utf-8'))
    rows.append((os.path.basename(f)[:-5], m['length'], m['title'][:70], m['watch_url']))
for r in random.sample(rows, 40): print(*r, sep=' | ')"
```

Bốc 40, xem lướt, giữ lại theo tiêu chí:

- **Ưu tiên** bản tin có **đồng hồ cháy trên hình** (60 Giây) và phóng sự có
  **biển hiệu / chú thích tên người** — đó là nguồn đáp án OCR mà spec ưu tiên
- **Tránh** video mà cảnh nào cũng như cảnh nào (họp báo một góc máy) — TRAKE
  cần các khoảnh khắc phân biệt được
- **Loại** video trượt cổng căn thời gian ở §3.1

---

## 3. Quy trình annotate GT bằng browse panel — **đã chạy thật, có số**

Toàn bộ mục này đã đo trên `L21_V001` ngày 2026-08-10, không phải đề xuất lý thuyết.

**Điều kiện bắt buộc:** khung Browser pane **phải đang hiển thị**. Pane ẩn thì
screenshot lỗi `the Browser pane is not displayed` — page text vẫn đọc được
nhưng **không thấy hình**, mà toàn bộ việc này là nhìn hình.

### 3.1 Bước 0 — cổng căn thời gian, bản mạnh hơn

Cổng cũ so `media-info.length` với `pts_time` cuối trong map-keyframes — chỉ là
proxy. Browser đọc thẳng được `video.duration` của **chính bản YouTube**:

```js
document.querySelector('video').duration
```

Đo thật trên `L21_V001`: `duration = 1261.761` vs `media-info.length = 1262` →
lệch **0,239 s**. Đây là bằng chứng trực tiếp hai bản là **một bản cắt**, mạnh
hơn hẳn cổng gián tiếp.

→ **Cổng: `|duration − length| < 1.0 s`.** Trượt thì loại video, đừng cố.
(Cổng `−1 ≤ length − last_pts < 15` ở Plan4GB §U1 vẫn giữ để lọc thô 873 video
trước; cổng `duration` chạy sau, cho từng video thật sự định dùng.)

### 3.2 Vòng lặp một khoảnh khắc

**(1) Mở video**

```
preview_start / navigate → https://www.youtube.com/watch?v=<ID>&t=<T>s
```

**(2) Ép 1080p, tắt phụ đề, dừng đúng mốc** — quan trọng nhất

Mặc định pane nhỏ nên YouTube phục vụ **144p** (`videoWidth = 256`) — ở 144p
**không đọc nổi đồng hồ hay biển hiệu**, và video vẫn chạy nên khung hình trôi
(đo được: xin `t=750`, chụp ra `12:41` = 761 s, trôi 11 s).

```js
(async () => {
  const p = document.querySelector('#movie_player'), v = document.querySelector('video');
  try { p.unloadModule('captions'); } catch(e) {}      // tắt phụ đề tự động, nó che chữ cháy trên hình
  p.setPlaybackQualityRange('hd1080','hd1080');
  v.currentTime = T; await new Promise(r => setTimeout(r, 3000));
  v.pause();  v.currentTime = T; await new Promise(r => setTimeout(r, 1500));
  return {w: v.videoWidth, h: v.videoHeight, t: v.currentTime, q: p.getPlaybackQuality()};
})()
```

**Bắt buộc kiểm giá trị trả về: `w = 1920, h = 1080, q = "hd1080"`, `t` đúng
bằng `T`.** Chưa đúng thì gọi lại, đừng chụp vội.

**(3) Phóng to vùng cần đọc** — screenshot bị giới hạn bởi kích thước pane
(~666 px ngang), nên đọc đồng hồ/biển hiệu phải vẽ crop lên canvas:

```js
(() => {
  const v = document.querySelector('video');
  document.getElementById('aic-probe')?.remove();
  const box = document.createElement('div'); box.id = 'aic-probe';
  box.style.cssText = 'position:fixed;top:0;left:0;z-index:2147483647;background:#000;padding:4px';
  const c = document.createElement('canvas'); c.width = 640; c.height = 320;
  const g = c.getContext('2d'); g.imageSmoothingEnabled = false;
  g.drawImage(v, SX, SY, SW, SH, 0, 0, 640, 320);   // toạ độ trong khung 1920x1080
  box.appendChild(c); document.body.appendChild(box);
})()
```

Vùng hay dùng: **góc trên phải `(1152, 0, 768, 384)`** — logo kênh + đồng hồ.
**Lower-third `(0, 700, 1920, 380)`** — dòng chữ tiêu đề phóng sự.
Xong nhớ `document.getElementById('aic-probe')?.remove()`.

**(4) Chụp và đọc.** Kết quả thật ở `t = 752.833`: đọc rõ **`HTV 9 HD`**,
đồng hồ **`06:44:26`**, con **rùa biển**, dòng chữ *"ITALIA: SỬ DỤNG CHÓ ĐÁNH
HƠI TỔ TRỨNG RÙA BIỂN"*. Cả bốn thứ đều là đáp án Q&A dùng được.

**(5) Tinh chỉnh `t` nếu cần cửa sổ hẹp.** TRAKE 9 frame = **0,3 s** ở 30 fps —
tua tay không đạt. Nhưng `v.currentTime = T` đặt được chính xác, nên **nhị phân
theo biên shot**: nhảy ±1 s, ±0,25 s, ±0,1 s cho tới khi khung hình đúng là
khoảnh khắc muốn, rồi ghi `t` đó. 3–4 lần lặp là đủ.

### 3.3 Chi phí thật

| | |
|---|---|
| Số lần gọi công cụ / khoảnh khắc | **4–6** (seek → kiểm → phóng to → chụp, cộng 1–2 lần tinh chỉnh) |
| Số khoảnh khắc cần | 25 Q&A × 1 + 25 TRAKE × ~4 = **~125** |
| Tổng lượt gọi | **~600** |

→ Không làm một mạch được. Chia **10 query/phiên**, mỗi phiên một video-block,
ghi timestamp vào file ngay cuối phiên (đừng giữ trong đầu qua phiên).

### 3.4 Ghi kết quả

Điền thẳng vào `data/eval/gt_timestamps_btc_qa_trake.jsonl`, giữ nguyên
`_watch`/`_hint` để lần sau truy vết được:

```json
{"query_id": "q301", "type": "qa", "video_id": "L21_V001", "t": 752.833, "w": 2.0, "answers": ["06:44:26"], "_watch": "...", "_hint": "..."}
{"query_id": "q351", "type": "trake", "video_id": "L23_V005", "events": [{"t": 5.52, "w_frames": 4}, {"t": 55.0, "w_frames": 4}], "_watch": "..."}
```

`t` là số **tự tua và đọc**, không copy `pts_time` của keyframe — đó là điều
làm GT này không lệch theo lưới keyframe.

---

## 4. Viết query (25 Q&A + 25 TRAKE)

### 4.1 Khối ID

| Loại | Đã có (skeleton) | Viết mới | Tổng |
|---|---|---|---|
| Q&A | q301–q310 (10, phải sửa lại) | **q311–q325** (15) | 25 |
| TRAKE | q351–q360 (10, phải sửa lại) | **q361–q375** (15) | 25 |

Không đụng q101–q200 (query BTC).

### 4.2 Cơ cấu loại câu hỏi Q&A — chỉ tiêu cứng

| Loại đáp án | Số câu | Ví dụ |
|---|---|---|
| **Giờ trên đồng hồ cháy hình** | 5 | *"Đồng hồ góc phải trên hiển thị mấy giờ?"* → `06:44:26` |
| **Chữ OCR** (biển hiệu, tiêu đề phóng sự, chú thích tên) | 7 | *"Dòng chữ trên biển hiệu là gì?"* |
| **Số / đếm** | 4 | *"Có bao nhiêu người mặc áo đỏ đứng trên bục?"* |
| **Tên riêng** (người, địa danh, chương trình hiện trên hình) | 4 | *"Tên người được chú thích dưới màn hình là gì?"* |
| Nhận dạng vật thể | ≤ 5 | loại đang chiếm 10/10 — kéo xuống tối đa 5 |

Đáp án **≤ 100 ký tự** (`backend/aic/submission.py: MAX_ANSWER_CHARS`) và phải
**đọc thẳng được từ khung hình**, không suy luận.

### 4.3 Quy tắc bắt buộc khi viết

1. **Xem trước, viết sau.** Không viết từ `_hint`, không viết từ tiêu đề video.
   Lý do ở §1.5.
2. **Không lộ đáp án** trong phần mô tả cảnh. Tự kiểm bằng cách che câu hỏi.
3. **Độ dày đúng văn phong BTC**: 3–5 câu, 60–80 từ, theo thứ tự bối cảnh →
   chủ thể (kèm vị trí trong khung) → nền → đồ vật màn hình. Đối chiếu
   `data/eval/queries_btc_kis.jsonl` q101–q103.
4. **Song ngữ**: `query_vi` giữ dấu; `query_en` dịch tự nhiên, **riêng chữ OCR
   trong ngoặc kép thì bản EN bỏ dấu** (`'DA HOA CUONG'` vs `'ĐÁ HOA CƯƠNG'`).
5. **TRAKE**: N = 3–5 khoảnh khắc, **cùng một video**, **đúng thứ tự thời
   gian**, và — mới — **mỗi event một `shot_id` khác nhau**. Kiểm bằng script ở
   §4.4 trước khi chốt.

### 4.4 Cổng kiểm shot cho TRAKE (chạy trước khi chốt mỗi query)

```bash
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe -c "import json,sys
v,ts='L26_V001',[6.6,12.0,19.1,32.4]
rs=sorted([json.loads(l) for l in open('data/aic_corpus/rows.jsonl',encoding='utf-8') if json.loads(l)['video_id']==v],key=lambda r:r['pts_time'])
seen={}
for t in ts:
    b=min(rs,key=lambda r:abs(r['pts_time']-t))
    dup=' <-- TRUNG SHOT' if b['shot_id'] in seen else ''
    seen[b['shot_id']]=t
    print(f'{t:8.2f} -> n={b[\"n\"]:4d} shot={b[\"shot_id\"]}{dup}')"
```

---

## 5. Pilot 10 câu — U2 end-to-end (làm **trước** khi viết 30 câu còn lại)

Đừng viết đủ 50 rồi mới chạy. Chạy 10 câu đầu (5 Q&A + 5 TRAKE) qua trọn pipeline
để lộ chỗ vỡ khi sửa còn rẻ.

### 5.1 Lệnh

```bash
# 1. Sinh GT, tách theo loại (cần F3 ở §1.3)
.venv/Scripts/python.exe scripts/aic_make_gt.py data/eval/gt_timestamps_btc_qa_trake.jsonl --map-dir data/map-keyframes-aic25-b1/map-keyframes --only-type qa -o data/eval/aic_ground_truth_qa.jsonl
.venv/Scripts/python.exe scripts/aic_make_gt.py data/eval/gt_timestamps_btc_qa_trake.jsonl --map-dir data/map-keyframes-aic25-b1/map-keyframes --only-type trake -o data/eval/aic_ground_truth_trake.jsonl

# 2. Chạy hai nhánh
.venv/Scripts/python.exe scripts/aic_trake.py data/eval/queries_trake.jsonl -o runs/trake.csv
.venv/Scripts/python.exe scripts/aic_search.py --queries-file data/eval/queries_qa.jsonl --type qa --review-out runs/qa_review.csv -o runs/qa.csv
.venv/Scripts/python.exe scripts/aic_apply_answers.py runs/qa.csv runs/qa_review.csv -o runs/qa_final.csv

# 3. Chấm — Q&A chấm cả hai matcher
.venv/Scripts/python.exe scripts/aic_eval.py runs/trake.csv    --gt data/eval/aic_ground_truth_trake.jsonl
.venv/Scripts/python.exe scripts/aic_eval.py runs/qa_final.csv --gt data/eval/aic_ground_truth_qa.jsonl --matcher exact
.venv/Scripts/python.exe scripts/aic_eval.py runs/qa_final.csv --gt data/eval/aic_ground_truth_qa.jsonl --matcher provisional
```

Chấm **cả `exact` lẫn `provisional`**: BTC nói khớp *"về mặt ngữ nghĩa"*
([btc_email:18](btc_email_questions_2026-08-09.md:18)) nhưng ta chỉ có matcher
exact là chính thức. Khoảng cách giữa hai con số **chính là** phần điểm đang phụ
thuộc vào câu trả lời Q-06 của BTC — đó là một output của pilot, không phải chi tiết vụn.

### 5.2 Quét độ nhạy cửa sổ

Một con số ở một độ rộng là vô nghĩa khi luật còn mơ hồ. Dùng
`aic_gt_variants.py` quét, như đã làm cho KIS:

```bash
# TRAKE: 9 / 21 / 101 frame  ·  Q&A: 0.4 / 2.0 / 4.0 s
.venv/Scripts/python.exe scripts/aic_gt_variants.py data/eval/gt_timestamps_btc_qa_trake.jsonl --center midpoint --width-frames 4 -o data/eval/variants/gt_trake_f4.jsonl
```

Báo cáo **bảng**, không phải một số.

### 5.3 Dự đoán trước — để không hoảng khi thấy số

**TRAKE sẽ ra gần 0, và đó là kết quả đúng.** `L21_V001` có 307 keyframe trên
1262 s → **một keyframe mỗi 4,1 s**. Cửa sổ 9 frame ở 30 fps = **0,3 s**. Xác
suất một keyframe rơi trúng ≈ `0.3 / 4.1` ≈ **7 %**. `rscore_trake` lại yêu cầu
**đúng video** trước đã ([scoring.py:246](../../backend/aic/scoring.py:246)), rồi
mới tính tỉ lệ event trúng.

→ Nếu cửa sổ TRAKE thật sự **dưới 10 frame** thì **nộp keyframe thưa của BTC là
vô vọng**, phải giải mã video full-rate hoặc densify mạnh. Đây đúng là điều mà
câu 1 trong mail hỏi BTC đang chờ trả lời
([btc_email:44](btc_email_questions_2026-08-09.md:44)).
**Pilot này biến câu hỏi đó từ "về nguyên tắc" thành một con số.** Nếu R@100
TRAKE ở cửa sổ 9 frame < 0,1 → **đẩy câu 1 lên ưu tiên cao nhất, hỏi lại BTC ngay.**

Dự đoán khác: phần lớn ra **sai video** (= 0 ngay lập tức), và `--require-complete`
sẽ chặn nếu còn đáp án rỗng — đúng ý đồ.

### 5.4 DoD của pilot

- [ ] Bảng điểm Q&A và TRAKE **đầu tiên của dự án**, kèm cột `exact` vs `provisional`
- [ ] Bảng độ nhạy theo độ rộng cửa sổ
- [ ] Danh sách lỗi thật, ghi thành báo cáo trong `docs/Reports/`
- [ ] Quyết định: có leo thang câu 1 với BTC không

---

## 6. U7 — cần đọc lại đề trước khi làm

**U7 như viết trong Plan4GB là thí nghiệm *của máy 4 GB***: *"thử lại so400m sau
khi giải phóng RAM"*, để xem máy 4 GB có tự chạy được arm2/arm3 không. Giao cho
máy 32 GB thì câu trả lời hiển nhiên là "được" — máy 32 GB đã chạy so400m và tái
lập 0.5240 rồi. **Chạy U7 trên máy 32 GB không sinh ra thông tin nào.**

Hai cách hiểu, chọn một:

| | Ai làm | Nội dung |
|---|---|---|
| **6a. U7 nguyên bản** | **máy 4 GB** (không giao được) | Đóng hết trình duyệt/IDE, đo `AvailPhys`, load **chỉ text tower** fp16 `low_cpu_mem_usage=True`. 1 giờ |
| **6b. Việc thật sự đang chặn** | **máy 32 GB** ✅ | Sinh **2 artifact precompute** và gửi về, để máy 4 GB đóng được U6 |

**Đề nghị: máy 32 GB làm 6b, và nó gấp hơn 6a.** U6 đã viết xong phía consumer
(`--query-embedding-file`, đã có test) nhưng `data/query_embeddings/` **hiện
không tồn tại**, nên DoD "máy 4 GB tái lập 0.5240 từ file precompute" chưa đóng
được — thiếu đúng hai file.

```bash
# trên máy 32 GB
.venv/Scripts/python.exe scripts/aic_precompute_queries.py data/eval/queries_btc_vi.jsonl --encoder so400m --query-chunking mean -o data/query_embeddings/btc_vi_so400m
.venv/Scripts/python.exe scripts/aic_verify_precompute.py data/query_embeddings/btc_vi_so400m
```

Gửi kèm **sha256** của cả thư mục. Máy 4 GB chạy arm2/arm3 từ cache, fuse với
arm1, xác nhận đúng **0.5240**.

6a vẫn nên làm — nhưng người có máy 4 GB làm, mất 1 giờ, và nó không chặn ai.

---

## 7. Lịch — đếm ngược tới 19g30 ngày 21/8

| Ngày | Việc | Ai |
|---|---|---|
| **11/8** | §1 — cả 8 fix (F1–F8) + chạy full pytest + ruff | 32 GB |
| **11/8** | §6b — sinh và gửi 2 artifact precompute | 32 GB |
| **12/8** | §2 chọn video + viết lại 10 Q&A skeleton theo cơ cấu §4.2 | 32 GB + Claude |
| **13–14/8** | §3 annotate **10 câu pilot** (5 Q&A + 5 TRAKE) qua browse panel | Claude |
| **15/8** | §5 pilot end-to-end + báo cáo. **Điểm quyết định** | 32 GB |
| **16–18/8** | Viết + annotate 20 câu tiếp (tổng 30) | Claude |
| **19–20/8** | Viết + annotate 20 câu cuối (tổng **50**) + chạy lại toàn bộ | Claude + 32 GB |
| **21/8 sáng** | Đóng gói, `validate_submission` exit 0, diễn tập nộp | cả nhóm |
| **21/8 19g30** | **Đợt 1** | cả nhóm |

**Cửa thoát hiểm:** nếu tới 18/8 chưa đủ 50, **nộp đợt 1 với những gì có**.
25 query có GT tốt hơn 50 query đoán mò, và còn hai đợt nữa (28/8, 4/9).
Không đánh đổi chất lượng GT lấy số lượng — GT sai làm mọi phép đo sau đó vô nghĩa.

---

## 8. DoD tổng

- [ ] 8 fix §1 xong, `pytest` xanh, `ruff` sạch
- [ ] 25 Q&A + 25 TRAKE, mỗi câu **đã xem hình thật** trước khi viết
- [ ] Q&A: ≥ 20/25 câu đáp án loại OCR / số / giờ / tên riêng
- [ ] Không câu nào lộ đáp án trong mô tả
- [ ] TRAKE: mỗi event một shot khác nhau, `w_frames = 4`
- [ ] Phủ ≥ 20 video, ≥ 12 video ngoài 10 video của detector
- [ ] Mọi video dùng đều qua cổng `|duration − length| < 1 s`
- [ ] `aic_make_gt.py` chạy sạch, không còn `t: null`
- [ ] Bảng điểm Q&A + TRAKE, cả `exact` lẫn `provisional`, kèm quét độ rộng cửa sổ
- [ ] U6 đóng: máy 4 GB tái lập **0.5240** từ artifact precompute

---

## 9. Tài liệu liên quan

- [Plan4GB.md](Plan4GB.md) — §U1/§U2 bị file này thay thế; §U3–§U9 vẫn còn giá trị
- [HuongDanViet30Query.md](HuongDanViet30Query.md) — quy tắc viết câu (cần vá theo §1.2, §4.2, §4.3)
- [btc_email_questions_2026-08-09.md](btc_email_questions_2026-08-09.md) — câu 1 là câu mà §5.3 đang đo
- [tongketfinaltest.md](tongketfinaltest.md) — nghiệm thu PR #57
