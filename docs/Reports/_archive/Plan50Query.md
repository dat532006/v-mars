# Plan50Query.md — Viết đủ 50 query Q&A/TRAKE có GT thật (U1 + U2)

> 🔴 **Tiêu đề này không còn đúng — 2026-08-12.** Bộ 50 câu **không có GT thật**:
> 137/148 khoảnh khắc (93%) rơi đúng bội số 5 giây và 4 vector timestamp bị dùng
> lại trên các `video_id` khác nhau, tức phần lớn được **sinh** chứ không
> annotate. Toàn bộ file dữ liệu đã đổi sang tiền tố `synthetic_`
> ([SYNTHETIC_QUARANTINE.md](../../../data/eval/SYNTHETIC_QUARANTINE.md)), và
> `scripts/aic_make_gt.py` nay **fail cứng** trên chúng. Ba quy tắc viết ở §4.3
> cũng đã bị bác bỏ bởi đề BTC thật — xem khối sửa tại §4.3 và
> [BTC_Real_88_Eval_Final_Report.md](../BTC_Real_88_Eval_Final_Report.md).
> File giữ nguyên làm hồ sơ.

> **Bàn giao cho: teammate máy 32 GB (chạy Claude Opus 5).** Viết 2026-08-10.
> Đây là plan để **quăng thẳng cho Claude tự chạy trong một phiên** — mỗi bước
> có lệnh cụ thể, cổng kiểm, và định nghĩa "xong". Thay thế phần "Bước làm" của
> [Plan4GB.md §U1/§U2](Plan4GB.md) (file đó viết cho máy 4 GB, có 8 chỗ sai —
> xem §1).
>
> Bối cảnh gấp: đợt nộp 1 là **19g30 ngày 21/8**. Máy khỏe + Opus 5 → làm gọn
> trong một đêm là được, nhưng **phải theo đúng thứ tự §7** (đặc biệt: chạy pilot
> 10 câu *trước*, đừng viết đủ 50 rồi mới chạy).

---

## 0. TL;DR cho Claude

| | |
|---|---|
| **Mục tiêu** | 25 query Q&A + 25 query TRAKE, **có GT thật**, chạy end-to-end và chấm được |
| **Trạng thái hiện tại** | **20 skeleton, 0 GT.** Mọi `t` = `null`, `answers` rỗng, query còn `<<...>>` |
| **Lấy GT bằng cách nào** | Tự lái **browse panel** xem YouTube — quy trình đã đo thật, có số, ở §3 |
| **Việc bắt buộc làm trước** | 8 fix code/tài liệu ở §1. Annotate trước khi sửa = phải annotate lại |
| **Bẫy sự thật** | Nhãn object detector **sai**, không chỉ thiên vị — q301 hỏi "hải sản gì" nhưng cảnh là **rùa biển trong phóng sự bảo tồn** (§1.5). ⇒ **luôn xem hình rồi mới viết**, không viết từ `_hint` |
| **Con số đừng hoảng** | TRAKE cửa sổ 9 frame + keyframe thưa 4,1 s → R-score kỳ vọng **≈ 7 %**. Đúng, không phải bug (§5.3) |
| **Checkpoint bắt buộc** | Chạy **pilot 10 câu** (§5) trước khi viết 30 câu còn lại |

**Thứ tự chạy: §1 → §2 → §3+§4 (10 câu pilot) → §5 (chạy + chấm) → nếu ổn thì
§3+§4 cho 40 câu còn lại → §5 lại → §6 DoD.** Chi tiết ở §7.

---

## 1. Phải sửa trước khi annotate (8 fix)

Annotate trước rồi sửa sau = phải annotate lại. Làm hết mục này, chạy `pytest`
xanh + `ruff` sạch, rồi mới mở video đầu tiên.

### 1.1 F1 — Cửa sổ GT TRAKE đang rộng gấp ~12 lần

`data/eval/gt_timestamps_btc_qa_trake.jsonl` gán `w: 2.0` cho **mọi** dòng, cả
Q&A lẫn TRAKE. `w` là nửa-độ-rộng tính bằng **giây**
([aic_make_gt.py:64](../../../scripts/aic_make_gt.py:64)), nên khoảng ra là
`2·w·fps + 1` frame:

| `w` | fps 25 | fps 30 | BTC nói gì |
|---|---|---|---|
| **2.0 (hiện tại)** | **101 frame** | **121 frame** | — |
| BTC, TRAKE | | | *"thường dưới 10 frame"* ([btc_email:19](../btc_email_questions_2026-08-09.md:19)) |
| BTC, ví dụ Q&A `[800,900]` | | | 101 frame |
| BTC, ví dụ KIS `[500,510]` | | | 11 frame |

→ **Q&A giữ `w = 2.0`** — khớp đúng ví dụ Q&A của BTC, có căn cứ.
→ **TRAKE phải hẹp lại**, nhưng `w` tính bằng giây thì cùng `w` cho ra số frame
khác nhau trên fps khác nhau (batch 1 có 25.0 / 26.44 / 29.97 / 30.0), mà luật
BTC phát biểu bằng **frame**.

**Việc:** thêm khoá `w_frames` vào `aic_make_gt.py`, ưu tiên hơn `w`:

```python
# trong build_entry, trước khi gọi time_to_range
if "w_frames" in row:            # nửa-độ-rộng tính bằng FRAME, độc lập fps
    c = round(t * fps)
    ranges = [[max(0, c - wf), c + wf]]
```

`w_frames: 4` → đúng **9 frame** trên mọi fps. Đặt cho toàn bộ 25 dòng TRAKE.
Thêm `--width-frames` tương ứng cho
[aic_gt_variants.py](../../../scripts/aic_gt_variants.py) (đã có `--width-seconds`,
dùng lại kiểu đó, đừng viết mới).

**DoD:** `w_frames` có test trong `tests/test_aic_make_gt.py` cho cả 25.0 và
30.0 fps, ra đúng 9 frame ở cả hai.

### 1.2 F2 — Lệnh trong Plan4GB §U2 chạy không được

| Chỗ | Sai | Đúng |
|---|---|---|
| [Plan4GB:241](Plan4GB.md:241) | truyền JSONL như positional | `aic_search.py` bắt buộc `--queries-file` ([aic_search.py:113](../../../scripts/aic_search.py:113)); chỉ `aic_trake.py` nhận positional |
| [Plan4GB:245](Plan4GB.md:245) | chấm riêng `trake.csv` bằng GT gộp | `aic_eval.py --require-full-coverage` mặc định **on** → **exit 2** ([aic_eval.py:141](../../../scripts/aic_eval.py:141)) |
| [Plan4GB:222](Plan4GB.md:222) | `query_manifest_btc.jsonl` | `query_manifest_qa_trake.jsonl` |
| [Plan4GB:212](Plan4GB.md:212) | ví dụ Q&A thiếu `answers` | thiếu `answers` là `aic_make_gt` **fail** ([aic_make_gt.py:99](../../../scripts/aic_make_gt.py:99)) |
| [Plan4GB:213](Plan4GB.md:213) | `q321` gán `type: trake` | q311–q325 là **khối Q&A** ([HuongDanViet30Query.md:11](../HuongDanViet30Query.md:11)); TRAKE là q361–q375 |
| [Plan4GB:224](Plan4GB.md:224) | "≥20 Q&A + ≥20 TRAKE" | **25 + 25** |
| [HuongDanViet30Query.md:62,82](../HuongDanViet30Query.md:62) | `PYTHONIOENCODING=utf-8 ...` | cú pháp Bash. PowerShell: `$env:PYTHONIOENCODING='utf-8'` rồi mới gọi |

Lệnh Q&A đúng:

```bash
.venv/Scripts/python.exe scripts/aic_search.py --queries-file data/eval/queries_qa.jsonl --type qa --review-out runs/qa_review.csv -o runs/qa.csv
```

**Lưu ý — hai script dùng hai cờ khác nhau, cả hai đều đúng, đừng "sửa" nhầm:**
`aic_apply_answers.py --require-complete` mặc định **on**
([aic_apply_answers.py:164](../../../scripts/aic_apply_answers.py:164)); packer/
validator dùng `--allow-partial` (mặc định off = fail-closed) —
[aic_pack_submission.py:107](../../../scripts/aic_pack_submission.py:107),
[validate_submission.py:937](../../../scripts/validate_submission.py:937).

### 1.3 F3 — Chấm được từng loại riêng

`aic_eval.py` không có cờ lọc theo `type`, và trung bình luôn lấy trên **toàn
bộ** GT ([aic_eval.py:113](../../../scripts/aic_eval.py:113)). Chấm `trake.csv` bằng
GT gộp 50 câu thì dù `--no-require-full-coverage` cũng ra điểm bị chia sai.

**Việc:** thêm `--only-type {qa,trake,kis}` vào `aic_make_gt.py`, sinh 3 file từ
**một** file timestamp nguồn:

```bash
scripts/aic_make_gt.py data/eval/gt_timestamps_btc_qa_trake.jsonl --only-type qa    -o data/eval/aic_ground_truth_qa.jsonl
scripts/aic_make_gt.py data/eval/gt_timestamps_btc_qa_trake.jsonl --only-type trake -o data/eval/aic_ground_truth_trake.jsonl
scripts/aic_make_gt.py data/eval/gt_timestamps_btc_qa_trake.jsonl                   -o data/eval/aic_ground_truth_qa_trake.jsonl
```

Một nguồn sự thật duy nhất, không copy-paste file timestamp.

### 1.4 F4 — `--translate` vẫn nạp NMT khi đã có vector sẵn

[aic_search.py:313](../../../scripts/aic_search.py:313) kiểm `args.translate` độc
lập với `--query-embedding-file`, nên chạy precomputed mà lỡ để `--translate` vẫn
nạp vinai — đúng cái chế độ này sinh ra để tránh. Tài liệu ghi "ignored"; code
thì không.

```python
if args.query_embedding_file and args.translate:
    parser.error("--query-embedding-file already carries pooled vectors; --translate would load NMT for nothing")
```

### 1.5 F5 — Viết lại mẫu Q&A: sai loại, lộ đáp án, và **sai sự thật**

Ba vấn đề, nặng dần:

**(a) Sai loại.** 10/10 câu hiện tại hỏi *nhận dạng vật thể*. Spec ưu tiên chữ,
tên, số, đồng hồ, biển hiệu. → ít nhất **6/10** phải đổi sang OCR / tên riêng /
số đếm / giờ.

**(b) Lộ đáp án.** [q305](../../../data/eval/queries_qa.jsonl:5) tả cảnh *"kệ
sách/tủ sách phía sau"* rồi hỏi *"phía sau giáo viên là vật dụng gì"*.
[q307](../../../data/eval/queries_qa.jsonl:7) nếu điền tên món vào `<<...>>` thì câu
hỏi "thuộc loại món gì" cũng lộ.
→ **Quy tắc mới, ghi vào guide:** mô tả cảnh **không được nêu/ám chỉ** đáp án.
Tự kiểm: *che câu hỏi, đọc mô tả — có đoán ra đáp án không?*

**(c) Sai sự thật — nghiêm trọng nhất.** Đã xem trực tiếp `L21_V001` tại
`t = 752.833` (đúng `n = 186`, chỗ `_hint` chỉ tới):

- object detector gán **`Fish` + `Marine mammal`**
- khung hình thật là **rùa biển**, trong phóng sự **bảo tồn** của Ý — chữ cháy
  trên hình: *"ITALIA: SỬ DỤNG CHÓ ĐÁNH HƠI TỔ TRỨNG RÙA BIỂN — ĐỂ BẢO VỆ"*

q301 hỏi *"Loại **hải sản** chính… tên là gì?"* — cảnh đó **không có hải sản**.
Câu hỏi vô nghĩa, không chỉ lệch loại.

→ Không còn là "selection bias" mà là **nhãn sai**. Hệ quả cứng: **mọi query viết
SAU khi xem khung hình thật**, không bao giờ viết từ `_hint`/nhãn detector.
`_hint` chỉ để *chọn chỗ đáng tua tới*, xem xong sẵn sàng vứt.

### 1.6 F6 — Hai TRAKE có event trùng shot

Kiểm trên `data/aic_corpus/rows.jsonl` với chính các mốc trong `_hint`:

| Query | Event | t | shot_id |
|---|---|---|---|
| [q353](../../../data/eval/queries_trake.jsonl:3) `L26_V001` | 2 | 12.0 s | **8** |
| | 3 | 19.1 s | **8** ← trùng |
| [q355](../../../data/eval/queries_trake.jsonl:5) `L26_V100` | 2 | 16.8 s | **10** |
| | 3 | 20.5 s | **10** ← trùng |

8 TRAKE còn lại: mỗi event một shot riêng, không sao. Hai event cùng shot thì hệ
thống gần như chắc trả cùng một frame → mất 1 điểm event *do đề bài*. Xem live
rồi thay ít nhất một event bằng khoảnh khắc thuộc cảnh khác hẳn.

### 1.7 F7 — Sửa cách ghi trạng thái (3 chỗ)

| Chỗ | Đang ghi | Sự thật |
|---|---|---|
| Plan4GB §U1 | "20 GT đã xong" | **20 skeleton chờ annotate.** Chạy thật hôm nay: `FAIL: 20 bad row(s); no output written` |
| [Plan4GB:162](Plan4GB.md:162) | "GT sạch / không thiên vị" | **"không thiên vị theo lưới keyframe"**. Chọn cảnh theo nhãn detector vẫn là selection bias — và theo §1.5 còn tệ hơn |
| Plan4GB §U4 | mô tả trạng thái cũ | **U4 xong.** Packer + validator fail-closed; opt-out là `--allow-partial` |

### 1.8 F8 — Gỡ mâu thuẫn 19g30

- [btc_email:22](../btc_email_questions_2026-08-09.md:22): group BTC **đã công bố**
  19g30 các ngày 21/8, 28/8, 4/9 → **ngày/giờ coi như chốt**.
- `PlanCompetition.md` ghi "chưa xác nhận" → **sai vế này**, sửa lại.
- **Vẫn chưa biết** (câu 3 của mail): mỗi đợt kéo dài bao lâu, tối đa bao nhiêu
  lượt, tính **lượt cuối hay lượt tốt nhất**. Đừng gộp hai vế thành một dấu hỏi.

---

## 2. Chọn video: thoát khỏi 10 video của detector

20 skeleton chỉ dùng 10 video, chọn theo nhãn detector. 30 câu mới phải mở rộng
và chọn **độc lập với detector**.

**Chỉ tiêu phủ:** ≥ 20 video khác nhau / 50 query, ≥ 12 video **không** nằm trong
10 video hiện có.

**Chọn không đụng detector** — bốc theo *thể loại* từ `media-info`:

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

Bốc 40, xem lướt, giữ theo tiêu chí:

- **Ưu tiên** bản tin có **đồng hồ cháy hình** (60 Giây) và phóng sự có **biển
  hiệu / chú thích tên** — nguồn đáp án OCR mà spec ưu tiên
- **Tránh** video cảnh nào cũng như cảnh nào (họp báo một góc máy) — TRAKE cần
  các khoảnh khắc phân biệt được
- **Loại** video trượt cổng căn thời gian ở §3.1

---

## 3. Quy trình annotate GT bằng browse panel — **đã đo thật, có số**

Toàn bộ mục này đã đo trên `L21_V001` ngày 2026-08-10, không phải lý thuyết.

**Điều kiện bắt buộc:** khung Browser pane **phải đang hiển thị**. Pane ẩn thì
screenshot lỗi `the Browser pane is not displayed` — page text vẫn đọc được nhưng
**không thấy hình**, mà toàn bộ việc này là nhìn hình.

### 3.1 Bước 0 — cổng căn thời gian, bản mạnh hơn

Browser đọc thẳng `video.duration` của **chính bản YouTube**:

```js
document.querySelector('video').duration
```

Đo thật: `L21_V001` → `duration = 1261.761` vs `media-info.length = 1262`, lệch
**0,239 s** → bằng chứng trực tiếp hai bản là **một bản cắt**, mạnh hơn cổng gián
tiếp length-vs-last_pts.

→ **Cổng: `|duration − length| < 1.0 s`.** Trượt thì loại video, đừng cố.

### 3.2 Vòng lặp một khoảnh khắc

**(1) Mở video**

```
preview_start / navigate → https://www.youtube.com/watch?v=<ID>&t=<T>s
```

**(2) Ép 1080p, tắt phụ đề, dừng đúng mốc** — quan trọng nhất

Mặc định pane nhỏ nên YouTube phục vụ **144p** (`videoWidth = 256`) — ở 144p
**không đọc nổi đồng hồ/biển hiệu**, và video vẫn chạy nên khung hình trôi (đo
được: xin `t=750`, chụp ra `12:41` = 761 s, trôi 11 s).

```js
(async () => {
  const p = document.querySelector('#movie_player'), v = document.querySelector('video');
  try { p.unloadModule('captions'); } catch(e) {}      // tắt phụ đề, nó che chữ cháy trên hình
  p.setPlaybackQualityRange('hd1080','hd1080');
  v.currentTime = T; await new Promise(r => setTimeout(r, 3000));
  v.pause();  v.currentTime = T; await new Promise(r => setTimeout(r, 1500));
  return {w: v.videoWidth, h: v.videoHeight, t: v.currentTime, q: p.getPlaybackQuality()};
})()
```

**Bắt buộc kiểm giá trị trả về: `w = 1920, h = 1080, q = "hd1080"`, `t` = `T`.**
Chưa đúng thì gọi lại, đừng chụp vội.

**(3) Phóng to vùng cần đọc** — screenshot bị giới hạn kích thước pane (~666 px
ngang), nên đọc đồng hồ/biển hiệu phải vẽ crop lên canvas:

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

Vùng hay dùng: **góc trên phải `(1152, 0, 768, 384)`** (logo + đồng hồ);
**lower-third `(0, 700, 1920, 380)`** (dòng chữ tiêu đề phóng sự). Xong nhớ
`document.getElementById('aic-probe')?.remove()`.

**(4) Chụp và đọc.** Kết quả thật ở `t = 752.833`: đọc rõ **`HTV 9 HD`**, đồng
hồ **`06:44:26`**, con **rùa biển**, chữ *"ITALIA: SỬ DỤNG CHÓ ĐÁNH HƠI TỔ TRỨNG
RÙA BIỂN"*. Cả bốn đều là đáp án Q&A dùng được.

**(5) Tinh chỉnh `t` nếu cần cửa sổ hẹp.** TRAKE 9 frame = **0,3 s** ở 30 fps —
tua tay không đạt. `v.currentTime = T` đặt chính xác, nên **nhị phân theo biên
shot**: nhảy ±1 s, ±0,25 s, ±0,1 s tới khi khung hình đúng khoảnh khắc muốn, rồi
ghi `t` đó. 3–4 lần lặp là đủ.

### 3.3 Chi phí thật — vì sao phải chia phiên

| | |
|---|---|
| Số lần gọi công cụ / khoảnh khắc | **4–6** (seek → kiểm → phóng to → chụp, + 1–2 lần tinh chỉnh) |
| Số khoảnh khắc | 25 Q&A × 1 + 25 TRAKE × ~4 = **~125** |
| Tổng lượt gọi | **~600** |

→ Chia **10 query/block**, ghi timestamp vào file ngay cuối mỗi block (đừng giữ
trong đầu qua block). Sau mỗi block: `git add` + commit để không mất việc.

### 3.4 Ghi kết quả

Điền thẳng vào `data/eval/gt_timestamps_btc_qa_trake.jsonl`, giữ nguyên
`_watch`/`_hint` để truy vết:

```json
{"query_id": "q301", "type": "qa", "video_id": "L21_V001", "t": 752.833, "w": 2.0, "answers": ["06:44:26"], "_watch": "...", "_hint": "..."}
{"query_id": "q351", "type": "trake", "video_id": "L23_V005", "events": [{"t": 5.52, "w_frames": 4}, {"t": 55.0, "w_frames": 4}], "_watch": "..."}
```

`t` là số **tự tua và đọc**, không copy `pts_time` của keyframe — đó là điều làm
GT này không lệch theo lưới keyframe.

---

## 4. Viết query (25 Q&A + 25 TRAKE)

### 4.1 Khối ID

| Loại | Đã có (skeleton, phải sửa lại) | Viết mới | Tổng |
|---|---|---|---|
| Q&A | q301–q310 (10) | **q311–q325** (15) | 25 |
| TRAKE | q351–q360 (10) | **q361–q375** (15) | 25 |

Không đụng q101–q200 (query BTC).

### 4.2 Cơ cấu loại câu hỏi Q&A — chỉ tiêu cứng

| Loại đáp án | Số câu | Ví dụ |
|---|---|---|
| **Giờ trên đồng hồ cháy hình** | 5 | *"Đồng hồ góc phải trên hiển thị mấy giờ?"* → `06:44:26` |
| **Chữ OCR** (biển hiệu, tiêu đề phóng sự, chú thích tên) | 7 | *"Dòng chữ trên biển hiệu là gì?"* |
| **Số / đếm** | 4 | *"Có bao nhiêu người mặc áo đỏ trên bục?"* |
| **Tên riêng** (người, địa danh, chương trình hiện trên hình) | 4 | *"Tên người được chú thích dưới màn hình là gì?"* |
| Nhận dạng vật thể | ≤ 5 | loại đang chiếm 10/10 — kéo xuống tối đa 5 |

Đáp án **≤ 100 ký tự** (`backend/aic/submission.py: MAX_ANSWER_CHARS`), **đọc
thẳng từ khung hình**, không suy luận.

### 4.3 Quy tắc bắt buộc khi viết

1. **Xem trước, viết sau.** Không viết từ `_hint`, không từ tiêu đề video (§1.5).
2. **Không lộ đáp án** trong mô tả cảnh. Tự kiểm bằng cách che câu hỏi.
3. **Độ dày văn phong BTC**: 3–5 câu, 60–80 từ, thứ tự bối cảnh → chủ thể (kèm vị
   trí trong khung) → nền → đồ vật màn hình. Đối chiếu `queries_btc_kis.jsonl`
   q101–q103.
4. **Song ngữ**: `query_vi` giữ dấu; `query_en` dịch tự nhiên, **riêng chữ OCR
   trong ngoặc kép thì bản EN bỏ dấu** (`'DA HOA CUONG'` vs `'ĐÁ HOA CƯƠNG'`).
5. **TRAKE**: N = 3–5 khoảnh khắc, **cùng video**, **đúng thứ tự thời gian**, và
   — mới — **mỗi event một `shot_id` khác nhau**. Kiểm bằng script §4.4 trước khi
   chốt.

> 🔴 **Quy tắc 3, 4, 5 đã bị bác bỏ — 2026-08-12.** Cả ba dựng trên
> `queries_btc_kis.jsonl`, bộ **đội tự sinh** ("derived BTC-style", commit
> `38f6414`), không phải đề BTC. Đo trên 88 câu đề 2025 thật
> (`data/eval/queries_btc_real_2025.jsonl`):
>
> - **(3)** độ dài trải rộng min 16 / trung vị **51** / max 132 từ, không phải
>   60–80 đều; và **0/88** câu nhắc logo nhà đài hay đồng hồ cháy hình — "đồ vật
>   màn hình" phải **bỏ** khỏi công thức bắt buộc;
> - **(4)** đề BTC **chỉ có tiếng Việt**; `query_en` phải do NMT sinh, viết tay
>   là thiên vị lạc quan;
> - **(5)** TRAKE thật là **N = 2–4 thời điểm trong cùng một cảnh liên tục**, có
>   câu dẫn ngữ cảnh — không phải 3–5 cảnh rời rạc; và vì event thật cách nhau
>   vài giây trong khi keyframe cách nhau 4,0 s, "mỗi event một `shot_id`" là
>   **ràng buộc của đề**, không phải lỗi người ra đề.
>
> Quy tắc còn hiệu lực: [HuongDanViet30Query.md](../HuongDanViet30Query.md).
> Bằng chứng: [BTC_Real_88_Eval_Final_Report.md](../BTC_Real_88_Eval_Final_Report.md).

### 4.4 Cổng kiểm shot cho TRAKE (chạy trước khi chốt mỗi query)

```bash
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe -c "import json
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

## 5. Pilot 10 câu — U2 end-to-end (làm **trước** khi viết 40 câu còn lại)

Đừng viết đủ 50 rồi mới chạy. Chạy 10 câu đầu (5 Q&A + 5 TRAKE) qua trọn pipeline
để lộ chỗ vỡ khi sửa còn rẻ.

### 5.1 Lệnh

```bash
# 1. Sinh GT, tách theo loại (cần F3 §1.3)
.venv/Scripts/python.exe scripts/aic_make_gt.py data/eval/gt_timestamps_btc_qa_trake.jsonl --map-dir data/map-keyframes-aic25-b1/map-keyframes --only-type qa    -o data/eval/aic_ground_truth_qa.jsonl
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
([btc_email:18](../btc_email_questions_2026-08-09.md:18)) nhưng ta chỉ có matcher
exact là chính thức. Khoảng cách giữa hai con số **chính là** phần điểm đang phụ
thuộc câu trả lời Q-06 của BTC — một output của pilot, không phải chi tiết vụn.

### 5.2 Quét độ nhạy cửa sổ

Một con số ở một độ rộng là vô nghĩa khi luật còn mơ hồ. Dùng `aic_gt_variants.py`
quét, như đã làm cho KIS:

```bash
.venv/Scripts/python.exe scripts/aic_gt_variants.py data/eval/gt_timestamps_btc_qa_trake.jsonl --center midpoint --width-frames 4 -o data/eval/variants/gt_trake_f4.jsonl
```

Báo cáo **bảng**, không phải một số.

### 5.3 Dự đoán trước — để không hoảng khi thấy số

**TRAKE sẽ ra gần 0, và đó là kết quả đúng.** `L21_V001` có 307 keyframe / 1262 s
→ **một keyframe mỗi 4,1 s**. Cửa sổ 9 frame ở 30 fps = **0,3 s**. Xác suất một
keyframe rơi trúng ≈ `0.3 / 4.1` ≈ **7 %**. `rscore_trake` lại yêu cầu **đúng
video** trước ([scoring.py:246](../../../backend/aic/scoring.py:246)), rồi mới tính
tỉ lệ event trúng.

→ Nếu cửa sổ TRAKE thật sự **dưới 10 frame** thì **nộp keyframe thưa của BTC là
vô vọng**, phải giải mã video full-rate hoặc densify mạnh. Đây đúng là điều câu 1
mail hỏi BTC đang chờ trả lời
([btc_email:44](../btc_email_questions_2026-08-09.md:44)). **Pilot biến câu hỏi đó
từ "nguyên tắc" thành một con số.** Nếu R@100 TRAKE ở cửa sổ 9 frame < 0,1 →
**đẩy câu 1 lên ưu tiên cao nhất, hỏi lại BTC ngay.**

Dự đoán khác: phần lớn ra **sai video** (= 0 ngay), và `--require-complete` chặn
nếu còn đáp án rỗng — đúng ý đồ.

### 5.4 DoD của pilot

- [ ] Bảng điểm Q&A và TRAKE **đầu tiên của dự án**, kèm cột `exact` vs `provisional`
- [ ] Bảng độ nhạy theo độ rộng cửa sổ
- [ ] Danh sách lỗi thật, ghi thành báo cáo trong `docs/Reports/`
- [ ] Quyết định: có leo thang câu 1 với BTC không

---

## 6. DoD tổng

- [ ] 8 fix §1 xong, `pytest` xanh, `ruff` sạch
- [ ] 25 Q&A + 25 TRAKE, mỗi câu **đã xem hình thật** trước khi viết
- [ ] Q&A: ≥ 20/25 câu đáp án loại OCR / số / giờ / tên riêng
- [ ] Không câu nào lộ đáp án trong mô tả
- [ ] TRAKE: mỗi event một shot khác nhau, `w_frames = 4`
- [ ] Phủ ≥ 20 video, ≥ 12 video ngoài 10 video của detector
- [ ] Mọi video dùng đều qua cổng `|duration − length| < 1 s`
- [ ] `aic_make_gt.py` chạy sạch, không còn `t: null`
- [ ] Bảng điểm Q&A + TRAKE, cả `exact` lẫn `provisional`, kèm quét độ rộng cửa sổ

---

## 7. Thứ tự chạy (một phiên)

| # | Bước | Cổng "xong" trước khi sang bước sau |
|---|---|---|
| 1 | §1 — 8 fix F1–F8 | `pytest` xanh + `ruff` sạch, commit |
| 2 | §2 — chọn video (≥ 12 video mới) | có danh sách video đã qua cổng `duration` |
| 3 | §3+§4 — annotate + viết **10 câu pilot** (5 Q&A + 5 TRAKE) | 10 dòng có `t` thật, `aic_make_gt` chạy sạch, commit |
| 4 | §5 — chạy + chấm pilot | có bảng điểm + báo cáo lỗi; quyết định câu 1 BTC |
| 5 | **Checkpoint**: pilot ổn? | nếu TRAKE/Q&A vỡ theo cách ngoài dự đoán §5.3 → sửa trước, đừng nhân bản lỗi ra 40 câu |
| 6 | §3+§4 — 40 câu còn lại, mỗi 10 câu commit một lần | đủ 50 dòng có `t` thật |
| 7 | §5 lại — chạy + chấm trên đủ 50 | bảng điểm 50 câu, cả exact + provisional + quét cửa sổ |
| 8 | §6 — soát DoD tổng, push | mọi ô DoD tick |

**Cửa thoát hiểm:** nếu đến hạn chưa đủ 50, **nộp đợt 1 với những gì có**. 25
query GT tốt hơn 50 query đoán mò, và còn hai đợt nữa (28/8, 4/9). **Không đánh
đổi chất lượng GT lấy số lượng** — GT sai làm mọi phép đo sau đó vô nghĩa.

---

## 8. Tài liệu liên quan

- [Plan4GB.md](Plan4GB.md) — §U1/§U2 bị file này thay thế; §U3–§U9 vẫn còn giá trị
- [HuongDanViet30Query.md](../HuongDanViet30Query.md) — quy tắc viết câu (cần vá theo §1.2, §4.2, §4.3)
- [btc_email_questions_2026-08-09.md](../btc_email_questions_2026-08-09.md) — câu 1 là câu mà §5.3 đang đo
- [tongketfinaltest.md](tongketfinaltest.md) — nghiệm thu PR #57
