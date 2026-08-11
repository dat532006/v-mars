# Hướng dẫn viết query Q&A + TRAKE — dựng lại từ 88 câu đề BTC thật

> **Trạng thái 2026-08-12 — bản viết lại.** Bản trước dựng công thức từ
> `data/eval/queries_btc_kis.jsonl` (`q101`–`q200`), file mà commit `38f6414`
> gọi đúng tên trong body của chính nó là *"derived BTC-style"* — tức **đội tự
> sinh**, không phải đề BTC. Bản này đo trên **88 câu đề thật** của 3 đợt sơ
> tuyển 2025 (`docs/Competition/btc_queries_2025/R{1,2,3}.txt` →
> `data/eval/queries_btc_real_2025.jsonl`), và **nhiều chỉ tiêu cũ bị bác bỏ**.
>
> Đây là **bằng chứng thực nghiệm từ đề 2025**, không phải luật 2026. BTC nói
> format 2026 giữ nguyên, chỉ thêm TRAKE và tăng độ khó/đa dạng — nên coi các
> con số dưới đây là *mô tả*, không phải *chỉ tiêu cứng*.

## 0. Điều quan trọng nhất: BTC phát đề **chỉ tiếng Việt**

Không một câu nào trong 88 câu có tiếng Anh. Mọi chuỗi tiếng Anh mà hệ thống
nhìn thấy lúc thi đấu đều là **đầu ra dịch máy**. Vì vậy:

- **Không viết tay `query_en`/`events_en`.** Sinh bằng đúng đường ống production
  (`scripts/aic_translate_queries.py`, model `vinai/vinai-translate-vi2en-v2`).
  Tự viết tiếng Anh là **thiên vị lạc quan**: tiếng Anh người viết tốt hơn hẳn
  đầu ra NMT, nên hai arm chạy trên vector EN sẽ đo cao hơn mức thi thật.
- Bộ 88 câu đã có bản dịch máy sẵn:
  `data/eval/queries_btc_real_2025_vi2en_vinai.jsonl` (TRAKE dịch **từng event
  riêng**, vì `aic_trake.py` mã hoá mỗi khoảnh khắc thành một vector).

## 1. Khối ID

| Khối | Nguồn | Dùng làm gì |
|---|---|---|
| `r1q01`–`r3q35` | **đề BTC 2025 thật** | chuẩn văn phong, và là bộ eval khi có GT |
| `q101`–`q200` | đội tự sinh ("derived BTC-style") | KIS dev set — **không** phải chuẩn văn phong |
| `q301`–`q375` | đội tự viết, đã cách ly `synthetic_*` | smoke-test đường ống |

Câu mới tự viết: dùng khối ID riêng, **đừng đụng `r1q`–`r3q`**.

> ⚠️ **Bài học giữ lại:** `q301`–`q360` từng là 20 skeleton viết từ nhãn object
> detector — mà nhãn đó **sai**, không chỉ thiên vị (§4b). Quy tắc không đổi:
> **xem hình trước, viết sau.**

## 2. Độ dài thật — trải rộng, không đều

Đo trên 88 câu (đếm từ tiếng Việt của `query_vi`):

| | từ |
|---|---|
| ngắn nhất | **16** |
| tứ phân vị 1 | 39 |
| **trung vị** | **51** |
| trung bình | 56,4 |
| tứ phân vị 3 | 70 |
| dài nhất | **132** |

- **36/88 (41%)** câu dài hơn 55 từ — không phải 77% như báo cáo cũ nói (con số
  77% đo trên file đội tự sinh).
- **24/88** câu dài **≤ 40 từ**. Câu ngắn là chuyện bình thường của đề thật:
  R2-1 chỉ 16 từ (*"Nhiều người mặt áo cờ đỏ sao vàng đứng trước biểu tượng một
  con cua khổng lồ…"*), R3-16 chỉ 17 từ.

⇒ **Kết luận cũ "không viết query ngắn lại" đã bị bác bỏ.** Viết theo phổ thật:
phần lớn 40–70 từ, có cả câu 16 từ lẫn câu 130 từ.

### 2a. Công thức 4 phần cũ — bỏ phần 4

Công thức cũ bắt buộc 4 phần, phần 4 là *"Đồ vật màn hình — logo kênh, đồng hồ
góc màn hình"*. Đo trên đề thật:

| Dấu hiệu | Số câu / 88 |
|---|---|
| Logo nhà đài / đồng hồ cháy hình góc màn hình | **0** |
| Chữ **trong thế giới quay** (biển hiệu, bảng, bìa đĩa, cột mốc, bảng tên) | 14 |
| Màu sắc trang phục/vật thể | 24 |
| Vị trí trong khung (trái/phải/giữa, cận cảnh, từ trên cao) | 24 |

Từ "logo" xuất hiện **đúng một lần** trong cả 88 câu, ở R1-17: *"túi quà lớn
mang **logo y tế**"* — logo trên vật thể được quay, không phải logo nhà đài. Từ
"đồng hồ" cũng xuất hiện đúng một lần, trong cụm *"chiều kim đồng hồ"*.

⇒ **Bỏ "đồ vật màn hình" khỏi công thức bắt buộc.** BTC hỏi chữ **trong cảnh
quay** (biển đá làng nghề, bìa đĩa CD, cột mốc QL60, bảng "Bánh Dân Gian Miền
Tây"), không hỏi đồ hoạ của nhà đài.

Ba phần còn lại vẫn đúng và nên giữ: **bối cảnh → chủ thể (vị trí + màu sắc) →
nền/chi tiết phân biệt**.

### 2b. Phân bố loại câu thật — thay chỉ tiêu cứng cũ

BTC **không dán nhãn loại** trên đề; phân loại dưới đây suy ra từ dấu hiệu văn
bản, và dấu hiệu đó được lưu vào trường `type_evidence` của từng dòng để kiểm
lại được:

| Loại | Số câu / 88 | Dấu hiệu |
|---|---|---|
| KIS | 71 | không có gì trong hai dòng dưới |
| Q&A | 10 | có câu hỏi (`… là gì?`, `… là số mấy?`), `Hảy/hãy cho biết`, hoặc `Đếm số lượng` |
| TRAKE | 7 | có nhãn `E1:`, `E2:`… |

**Không câu Q&A nào hỏi giờ trên đồng hồ cháy hình.** Chỉ tiêu cũ *"5/25 câu hỏi
giờ"* là hư cấu. Đáp án Q&A thật gồm: tên xã (R1-15), hai câu thơ (R1-19), tên
món ăn trên công thức (R1-22), địa danh trên bản đồ trưng bày (R2-3/R2-4), một
chữ số trong đề toán (R2-21), địa điểm sự kiện (R3-13), tên nghệ sĩ trên bìa đĩa
(R3-20), số lượng miếng trên vỉ nướng (R3-32), tên virus (R3-35).

### 2c. Hai loại câu đề thật dùng nhiều mà bộ tự viết có **0 câu**

BTC 2026 nói sẽ **tăng độ khó và độ đa dạng** — đây chính là chỗ tăng.

**(a) Suy luận gián tiếp qua kiến thức ngoài** — ít nhất 5/88:

- R1-23: *"loài động vật biển nguy hiểm… nổi tiếng trong 1 bộ phim của đạo diễn
  Steven Spielberg sản xuất năm 1975"* → phải biết *Jaws* → cá mập.
- R3-9: *"cờ hải tặc Luffy trong anime One Piece"*, *"người Na'vi trong phim
  Avatar"*.
- R1-7: *"loài chim thường thấy ở vùng Nam Bộ Việt Nam"*.
- R1-2 (*"giống hổ quý hiếm"*), R2-24 (*"loài cá trong tình trạng nguy cấp"*).

**(b) Đếm / thứ tự / suy luận không gian nhiều bước** — 7/88:

- R3-30: thứ tự lớp bánh `1 → 2 → 4 → 5 → 6 → 3 → 6 → ? → 2 → 1 → ?`, kèm quy
  ước đánh số chén/dĩa theo chiều kim đồng hồ.
- R3-32: *"Đếm số lượng các 'miếng' trên vỉ nướng."*
- R2-14: icon xếp hình chữ nhật **5 × 10 dư 2**.
- R2-21: số có 2 chữ số, chữ số hàng chục bằng hàng đơn vị.
- R3-4: kích thước các con vật **nhỏ – lớn – nhỏ – lớn**, vị trí thứ 2 có 2 con
  đi song song.

Chỉ tiêu cũ *"4 câu số/đếm"* thực chất được lấp bằng **OCR con số**, không phải
đếm. Viết câu đếm thật: bắt người trả lời **đếm vật thể trong khung**.

### 2d. Không lộ đáp án trong mô tả cảnh

(Giữ nguyên từ bản cũ — vẫn đúng.) Câu `q305` tả *"kệ sách phía sau"* rồi hỏi
*"phía sau giáo viên là vật dụng gì"* — mô tả đã trả lời hộ câu hỏi.

> **Tự kiểm bắt buộc:** che câu hỏi đi, đọc riêng phần mô tả. Nếu vẫn đoán ra
> đáp án thì mô tả đang lộ — viết lại.

## 3. TRAKE — viết lại hoàn toàn

Đây là chỗ bộ tự viết **sai bản chất bài toán**, không chỉ lệch format.

| | Đề BTC thật (7 câu) | Bộ tự viết (25 câu) |
|---|---|---|
| Số event | **2 – 4** (2:1 câu, 3:2 câu, 4:4 câu) | 4–5 (23/25 câu là 5) |
| Câu dẫn ngữ cảnh trước `E1:` | **6/7 câu có** | không có |
| Ngữ nghĩa mỗi event | **một thời điểm** — 18/24 event mở đầu bằng *"Khoảnh khắc…"* | một **cảnh** rời rạc |
| Phạm vi | các event nằm trong **cùng một chuỗi hành động liên tục** | rải khắp bản tin |
| Độ dài event | 6 – 43 từ, trung vị **14,5** | dài, mô tả cảnh |

Ví dụ đúng (R3-1, 2 event, có câu dẫn):

```
Đây là một cảnh nấu món cá.
E1: Người đầu bếp khuấy một hỗn hợp nước sốt. Lấy khoảnh khắc người đầu bếp
    lấy muỗng chạm vào nước sốt lần đầu tiên.
E2: Người đầu bếp rưới nước sốt vào nồi… Lấy khoảnh khắc nước sốt được cho
    hoàn toàn hết vào nồi.
```

Quy tắc viết TRAKE:

1. **N = 2–4**, không phải 5.
2. **Có câu dẫn ngữ cảnh** đặt trước `E1:` nói rõ đây là cảnh gì.
3. Mỗi event là **một thời điểm**, diễn đạt bằng *"Khoảnh khắc đầu tiên…"* /
   *"Lấy khoảnh khắc…"* — không phải một cảnh.
4. Các event **thuộc cùng một cảnh/chuỗi hành động**, theo đúng thứ tự thời gian.

### 3a. Hệ quả cứng: TRAKE không dùng được keyframe thưa

Khoảng cách giữa hai keyframe BTC phát, đo lại trên **toàn bộ 176 448 khoảng của
873 video** (`data/map-keyframes-aic25-b1`): **trung vị 2,16 s**, trung bình
2,65 s, tứ phân vị **1,04 / 2,16 / 4,40 s**.

> ⚠️ Con số **"4,0 s"** lưu hành trong `Plan32.md` và các tài liệu chép lại nó
> là **sai** — 4,4 s là **tứ phân vị 3**, không phải trung vị. Ghi chú
> `tongketfinaltest.md:478` ("56 frame ≈ 2,24 s") mới là con số khớp.

Event thật cách nhau **vài giây** (bốn khoảnh khắc rán măng tây; hai khoảnh khắc
rưới sốt). Với trung vị 2,16 s, hai event cách nhau 2–3 giây rất dễ **rơi vào
cùng một keyframe** → nộp cùng một `frame_id` cho hai khoảnh khắc → mất điểm
**do dữ liệu**, không do mô hình.

Bản cũ chỉ cảnh báo *"mỗi event phải khác `shot_id`"* và coi đó là lỗi **người
ra đề**. Với đề thật thì ngược lại: đó là **ràng buộc của đề**, và nó là lập
luận mạnh nhất cho việc **giải mã video full-rate** thay vì dựa vào keyframe BTC
phát. Đây cũng là lý do câu hỏi về độ rộng cửa sổ `[s_j, e_j]` trong thư gửi BTC
vẫn còn giá trị.

Cổng kiểm trùng shot (giữ nguyên, chạy trước khi chốt mỗi query TRAKE tự viết):

```powershell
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

## 4. Không bịa

Chỉ viết những gì **thực sự nhìn thấy khi xem video** — không suy đoán từ tiêu
đề, không từ nhãn detector, không từ `_hint`.

### 4b. 🔴 Nhãn object detector **SAI**, không chỉ thiên vị

Đây là sự việc đã kiểm chứng. Xem trực tiếp `L21_V001` tại `t = 752.833` (đúng
chỗ `_hint` chỉ tới, `n = 186`):

| | |
|---|---|
| Object detector gán | `Fish` + `Marine mammal` |
| Khung hình **thật** | một con **rùa biển**, trong phóng sự **bảo tồn** của Ý |
| Chữ cháy trên hình | *"ITALIA: SỬ DỤNG CHÓ ĐÁNH HƠI TỔ TRỨNG RÙA BIỂN — ĐỂ BẢO VỆ"* |

`q301` viết từ nhãn đó hỏi *"Loại **hải sản** chính… tên là gì?"* — cảnh đó
**không có hải sản nào**.

⇒ **`_hint` chỉ dùng để chọn chỗ đáng tua tới. Xem xong thì vứt.**

## 5. Chọn video và tìm chỗ đáng xem

Lệnh dưới liệt kê nhãn vật thể hiếm trong một video kèm thời điểm xuất hiện đầu
tiên, để biết đoạn nào đáng tua — **chỉ để định hướng**, xem §4b.

```powershell
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe -c "
import json,csv,collections
v='L26_V050'   # đổi thành video_id bạn chọn
km={int(r['n']):float(r['pts_time']) for r in csv.DictReader(open(f'data/map-keyframes-aic25-b1/map-keyframes/{v}.csv',encoding='utf-8'))}
obj=collections.defaultdict(set)
for line in open('data/aic_corpus/objects.jsonl',encoding='utf-8'):
    r=json.loads(line)
    if r['video_id']==v: obj[r['n']]=set(r['labels'])
first={}
for n in sorted(obj):
    for l in obj[n]: first.setdefault(l,n)
common={'Clothing','Person','Human face','Man','Woman','Tree','Plant','Building','Girl','Boy','Window'}
for n,l in sorted(((n,l) for l,n in first.items() if l not in common), key=lambda x:x[0])[:25]:
    print(f'n={n:4d} t={km[n]:7.2f}s  {l}')
"
```

Tra `watch_url` và độ dài của video đó:

```powershell
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe -c "
import json
d=json.load(open('data/media-info-aic25-b1/media-info/L26_V050.json',encoding='utf-8'))
print(d['watch_url'], d['length'], 's')
"
```

**Cổng căn thời gian trước khi chọn video** — video nào lệch bản cắt thì loại:

- **Cổng mạnh:** `|duration − media-info.length| < 1.0s`, với `duration` đọc
  thẳng từ `document.querySelector('video').duration` của chính bản YouTube.
  (Đã kiểm trên `L21_V001`: YouTube `1261.761` vs media-info `1262` → cùng bản
  cắt; `L26_V004`: `294.401` vs `294`.)
- **Fallback khi không mở được YouTube:** cổng gián tiếp `length − last_pts`,
  ngưỡng `−1 ≤ diff < 15`. Yếu hơn — chỉ dùng khi bí.

> Dù dùng cổng nào, **ghi con số đo được vào trường `youtube_duration` ngay
> trong dòng GT**. Đợt annotate 2026-08-10 không lưu nó, nên tới nay vẫn không
> ai nghiệm thu lại được. Từ 2026-08-12 `aic_make_gt.py --require-provenance`
> **fail** nếu dòng GT thiếu `youtube_duration` hoặc `t_source`.

## 6. Sau khi viết xong — điền GT

Bộ thật dùng `data/eval/gt_timestamps_btc_real.jsonl` (bộ 50 câu tự viết đã
chuyển sang `data/eval/synthetic_gt_timestamps_qa_trake.jsonl`, xem
[SYNTHETIC_QUARANTINE.md](../../data/eval/SYNTHETIC_QUARANTINE.md)).

```json
{"query_id": "r1q20", "type": "qa", "video_id": "L26_V004", "t": 123.4, "w": 2.0,
 "answers": ["..."], "t_source": "youtube seek, đọc trên thanh thời gian",
 "youtube_duration": 294}
{"query_id": "r3q01", "type": "trake", "video_id": "L26_V176",
 "youtube_duration": 323, "t_source": "youtube seek",
 "events": [{"t": 10.0, "w_frames": 4}, {"t": 25.0, "w_frames": 4}]}
```

> **Q&A dùng `w` (giây), TRAKE dùng `w_frames` (frame) — không đổi chỗ.**
> `w: 2.0` cho Q&A khớp đúng ví dụ `[800,900]` = 101 frame của BTC. Luật TRAKE
> phát biểu bằng **frame** (*"thường dưới 10 frame"*), mà batch 1 có 4 fps khác
> nhau (25.0 / 26.44 / 29.97 / 30.0) nên cùng một `w` giây ra số frame khác nhau
> tuỳ video. `w_frames: 4` = **đúng 9 frame trên mọi fps**.

`t` phải là **con số bạn tự tua và đọc trên YouTube** — không copy `pts_time`
của keyframe BTC. Copy `pts_time` là tự làm GT trùng đúng cái mà hệ thống trả
về, tức là tự chấm điểm cho mình.

### 6a. Ba cổng toàn vẹn sẽ chặn bạn nếu GT bị sinh máy

`scripts/aic_make_gt.py` chạy 3 cổng trên toàn file:

| Cổng | Mức | Bắt cái gì |
|---|---|---|
| Mọi `t` của một query nhiều khoảnh khắc đều là bội số 5 s | WARNING | vector timestamp sinh theo cấp số cộng |
| Tỉ lệ toàn bộ khoảnh khắc rơi trên lưới 5 s ≥ 50% | WARNING | cả file được sinh, không phải annotate |
| Hai query **khác `video_id`** dùng chung một vector `t` | **FAIL** | timestamp viết mà không mở video |
| `t` vượt quá `youtube_duration` | **FAIL** | số không thể đọc được từ video đó |

Bộ 50 câu cũ kích hoạt cả hai mức: 137/148 khoảnh khắc (93%) trên lưới 5 s, và
4 va chạm vector giữa các video khác nhau.

Sinh GT:

```powershell
.\.venv\Scripts\python.exe scripts\aic_make_gt.py data\eval\gt_timestamps_btc_real.jsonl --require-provenance -o data\eval\aic_ground_truth_btc_real.jsonl
.\.venv\Scripts\python.exe scripts\aic_make_gt.py data\eval\gt_timestamps_btc_real.jsonl --require-provenance --only-type qa    -o data\eval\aic_ground_truth_btc_real_qa.jsonl
.\.venv\Scripts\python.exe scripts\aic_make_gt.py data\eval\gt_timestamps_btc_real.jsonl --require-provenance --only-type trake -o data\eval\aic_ground_truth_btc_real_trake.jsonl
```

File tách loại là **bắt buộc khi chấm**: `aic_eval.py` lấy trung bình trên toàn
bộ GT nó nhận, nên chấm `trake.csv` bằng GT gộp sẽ chia sai mẫu số (và
`--require-full-coverage` mặc định **on** cho exit 2 trước khi kịp sai).

Dòng nào còn `"t": null` sẽ báo lỗi rõ ràng (`'t' is null -- still awaiting
annotation`) — đó là trạng thái hiện tại của cả 9 dòng trong
`gt_timestamps_btc_real.jsonl`.
