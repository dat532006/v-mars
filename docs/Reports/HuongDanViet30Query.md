# Hướng dẫn viết 30 query còn lại (Q&A + TRAKE)

> **Trạng thái 2026-08-11: đã viết đủ 50 câu** — 25 Q&A (`q301`–`q325`) và
> 25 TRAKE (`q351`–`q375`), có GT thật ở
> `data/eval/gt_timestamps_btc_qa_trake.jsonl`. File này giữ lại làm **quy tắc
> viết** cho các đợt sau; xem [Plan4GB.md](Plan4GB.md) §U1 cho bối cảnh và
> [Plan50Query_Final_Report.md](Plan50Query_Final_Report.md) cho kết quả.

## 1. Khối ID — đừng đụng q101–q200 (BTC)

> ⚠️ **Bài học giữ lại:** q301–q360 từng là **20 skeleton** viết từ nhãn object
> detector — mà nhãn đó **sai**, không chỉ thiên vị (§4b). Cả 20 câu đã bị **viết
> lại sau khi xem khung hình thật**. Đợt sau vẫn theo quy tắc đó: **xem hình
> trước, viết sau**, không bao giờ viết từ `_hint`/nhãn detector.

| Loại | Khối | Trạng thái |
|---|---|---|
| Q&A | `q301`–`q310` (10 câu) | đã viết lại từ hình thật |
| Q&A | `q311`–`q325` (15 câu) | đã viết |
| TRAKE | `q351`–`q360` (10 câu) | đã viết lại từ hình thật |
| TRAKE | `q361`–`q375` (15 câu) | đã viết |

Tổng đích: **25 Q&A + 25 TRAKE**.

Mỗi query cần đúng 4 trường (Q&A) hoặc `id/type/events_en/events_vi` (TRAKE) — xem mẫu.

## 2. Công thức câu — bám văn phong BTC thật

Nhìn 3 ví dụ đầu của `data/eval/queries_btc_kis.jsonl` (q101–q103) để cảm nhận
đúng độ dày. Công thức: **3–5 câu, 60–80 từ**, theo thứ tự:

1. Bối cảnh/không gian cảnh quay
2. Chủ thể — vị trí trong khung ("bên trái/phải", "giữa khung hình"), trang phục/màu sắc
3. Nền phía sau
4. **Đồ vật màn hình** — logo kênh, đồng hồ góc màn hình, biển hiệu/chữ OCR trong ngoặc kép, tên chú thích

Với Q&A: thêm một câu hỏi rõ ràng ở cuối, đáp án phải **đọc được trực tiếp từ
khung hình** (số, tên, chữ trên biển hiệu, giờ trên đồng hồ) — không phải suy
luận. **Đáp án ≤ 100 ký tự** (`backend/aic/submission.py: MAX_ANSWER_CHARS`).

### 2b. Cơ cấu loại câu hỏi Q&A — chỉ tiêu cứng trên 25 câu

10 câu mẫu đầu tiên **10/10 đều hỏi nhận dạng vật thể**, trong khi spec ưu tiên
chữ, tên, số, giờ. Trên trọn bộ 25 câu phải đạt:

| Loại đáp án | Số câu | Ví dụ |
|---|---|---|
| **Giờ trên đồng hồ cháy hình** | 5 | *"Đồng hồ góc phải trên hiển thị mấy giờ?"* → `06:44:26` |
| **Chữ OCR** (biển hiệu, tiêu đề phóng sự, chú thích tên) | 7 | *"Dòng chữ trên biển hiệu là gì?"* |
| **Số / đếm** | 4 | *"Có bao nhiêu người mặc áo đỏ trên bục?"* |
| **Tên riêng** (người, địa danh, chương trình hiện trên hình) | 4 | *"Tên người được chú thích dưới màn hình là gì?"* |
| Nhận dạng vật thể | **≤ 5** | loại đang chiếm 10/10 — kéo xuống tối đa 5 |

### 2c. 🚫 Không lộ đáp án trong mô tả cảnh

Câu mẫu `q305` tả *"kệ sách/tủ sách phía sau"* rồi hỏi *"phía sau giáo viên là
vật dụng gì"* — mô tả đã trả lời hộ câu hỏi. Câu đó **không đo được gì**.

> **Tự kiểm bắt buộc:** che câu hỏi đi, đọc riêng phần mô tả. Nếu vẫn đoán ra
> đáp án thì mô tả đang lộ — viết lại.

Với TRAKE: N = **3–5 khoảnh khắc**, cùng một `video_id`, **đúng thứ tự thời
gian**. Mỗi khoảnh khắc là một mô tả ngắn (1–2 câu, ~20–40 từ) — không cần dày
như KIS, vì mỗi khoảnh khắc tự nó là một truy vấn tìm kiếm.

> ⚠️ **Mỗi event phải thuộc một `shot_id` khác nhau.** Hai event cùng shot thì
> hệ thống gần như chắc chắn trả về **cùng một frame** cho cả hai → mất 1 điểm
> event *do đề bài ra sai*, không phải do hệ thống yếu. `q353` và `q355` đang
> dính lỗi này. Cổng kiểm chạy trước khi chốt mỗi query:
>
> ```powershell
> $env:PYTHONIOENCODING='utf-8'
> .\.venv\Scripts\python.exe -c "import json
> v,ts='L26_V001',[6.6,12.0,19.1,32.4]
> rs=sorted([json.loads(l) for l in open('data/aic_corpus/rows.jsonl',encoding='utf-8') if json.loads(l)['video_id']==v],key=lambda r:r['pts_time'])
> seen={}
> for t in ts:
>     b=min(rs,key=lambda r:abs(r['pts_time']-t))
>     dup=' <-- TRUNG SHOT' if b['shot_id'] in seen else ''
>     seen[b['shot_id']]=t
>     print(f'{t:8.2f} -> n={b[\"n\"]:4d} shot={b[\"shot_id\"]}{dup}')"
> ```

## 3. Quy tắc song ngữ

- `query_vi` / `events_vi`: giữ nguyên dấu tiếng Việt.
- `query_en` / `events_en`: dịch tự nhiên. **Riêng chữ OCR trong ngoặc kép**
  (biển hiệu, chú thích) → bản EN **bỏ dấu**, bản VI **giữ dấu** — xem ví dụ
  q102 (`'DA HOA CUONG'` vs `'ĐÁ HOA CƯƠNG'`).
- Tên phim/chương trình/nhân vật không có OCR quote → giữ nguyên hoặc bỏ dấu
  tùy ngữ cảnh, không bắt buộc.

## 4. Không bịa — quy tắc `<<...>>`

Máy soạn 20 câu mẫu **không xem được YouTube** và **không có ảnh keyframe
AIC**, nên chỗ nào không kiểm chứng được từ dữ liệu thật (giờ trên đồng hồ,
chữ trên biển hiệu, màu áo cụ thể, hành động chi tiết) đều để `<<...>>`. Khi
bạn tự viết câu mới **có xem YouTube trực tiếp**, bạn **không cần** dùng
`<<...>>` — cứ mô tả thẳng những gì thấy, đúng độ dày BTC thật.

Nhưng vẫn giữ nguyên tắc gốc: **chỉ viết những gì bạn thực sự nhìn thấy khi
xem**, không suy đoán từ tiêu đề video.

### 4b. 🔴 Nhãn object detector **SAI**, không chỉ thiên vị — đừng viết từ `_hint`

Đây không phải lời khuyên thận trọng, đây là sự việc đã kiểm chứng. Xem trực
tiếp `L21_V001` tại `t = 752.833` (đúng chỗ `_hint` chỉ tới, `n = 186`):

| | |
|---|---|
| Object detector gán | `Fish` + `Marine mammal` |
| Khung hình **thật** | một con **rùa biển**, trong phóng sự **bảo tồn** của Ý |
| Chữ cháy trên hình | *"ITALIA: SỬ DỤNG CHÓ ĐÁNH HƠI TỔ TRỨNG RÙA BIỂN — ĐỂ BẢO VỆ"* |

`q301` viết từ nhãn đó hỏi *"Loại **hải sản** chính… tên là gì?"* — cảnh đó
**không có hải sản nào**. Câu hỏi vô nghĩa, không phải chỉ lệch loại.

⇒ **`_hint` chỉ dùng để chọn chỗ đáng tua tới. Xem xong thì vứt.** Mọi chi tiết
trong query phải đến từ khung hình bạn đã nhìn thấy — không từ nhãn detector,
không từ tiêu đề video, không từ `_label`.

## 5. Cách tự sinh gợi ý vùng thời gian (`_hint`) cho video bạn chọn

Không bắt buộc dùng lại 10 video đã chọn trong 20 câu mẫu — bạn có thể chọn
video khác trong số 873 video của batch 1. Lệnh dưới tìm những nhãn vật thể
hiếm/đặc trưng trong một video, cùng thời điểm xuất hiện đầu tiên, để định
hướng đoạn nào đáng xem kỹ trước khi mở YouTube tua:

```powershell
# PowerShell KHÔNG có cú pháp `VAR=x lệnh` của Bash — phải đặt biến trước rồi mới gọi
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

Tra `watch_url` của video đó:

```powershell
$env:PYTHONIOENCODING='utf-8'
.\.venv\Scripts\python.exe -c "
import json
print(json.load(open('data/media-info-aic25-b1/media-info/L26_V050.json',encoding='utf-8'))['watch_url'])
"
```

**Trước khi chọn video:** chạy cổng căn thời gian — video nào lệch bản cắt thì
loại khỏi danh sách, đừng cố.

- **Cổng mạnh (dùng khi mở được YouTube):** `|duration − media-info.length| < 1.0s`,
  với `duration` đọc thẳng từ `document.querySelector('video').duration` của chính
  bản YouTube ([Plan50Query.md §3.1](Plan50Query.md)). Đây là bằng chứng trực tiếp
  hai bản là cùng một bản cắt.
- **Fallback (khi YouTube chặn, đúng tình huống hiện tại):** cổng gián tiếp
  `length − last_pts` với ngưỡng `−1 ≤ diff < 15` (xem mục U5 trong lịch sử sửa).
  Yếu hơn — chỉ dùng khi không lấy được `duration` thật.

> Dù dùng cổng nào, **hãy ghi lại con số đo được ngay trong dòng GT**. Đợt annotate
> 2026-08-10 không lưu `youtube_duration`, nên cổng đó tới nay vẫn **không ai
> nghiệm thu lại được** ([Verification](Plan50Query_Codex_Review_Verification.md) §5.2).

## 6. Sau khi viết xong — điền GT

Thêm dòng vào `data/eval/gt_timestamps_btc_qa_trake.jsonl` theo đúng shape:

```json
{"query_id": "q311", "type": "qa", "video_id": "...", "t": 123.4, "w": 2.0, "answers": ["..."]}
{"query_id": "q361", "type": "trake", "video_id": "...", "events": [{"t": 10.0, "w_frames": 4}, {"t": 25.0, "w_frames": 4}, {"t": 40.0, "w_frames": 4}]}
```

> **Q&A dùng `w` (giây), TRAKE dùng `w_frames` (frame) — không đổi chỗ.**
> `w: 2.0` cho Q&A khớp đúng ví dụ `[800,900]` = 101 frame của BTC. Nhưng luật
> TRAKE phát biểu bằng **frame** (*"thường dưới 10 frame"*), mà batch 1 có 4 fps
> khác nhau (25.0 / 26.44 / 29.97 / 30.0) nên cùng một `w` giây ra số frame khác
> nhau tuỳ video. `w_frames: 4` = **đúng 9 frame trên mọi fps**. `w_frames` ưu
> tiên hơn `w` khi cả hai cùng có mặt.

Và thêm dòng manifest vào `data/eval/query_manifest_qa_trake.jsonl`:

```json
{"query_id": "q311", "type": "qa"}
{"query_id": "q361", "type": "trake", "n_events": 3}
```

`t` phải là **con số bạn tự tua và đọc trên YouTube** — không copy `pts_time`
của keyframe BTC. Đây là điều gỡ thiên vị **lưới keyframe** (xem
[Plan4GB.md §U1](Plan4GB.md)); thiên vị **chọn cảnh** thì phải tự gỡ bằng §4b.

Chạy lại để sinh GT thật — **ba file, một nguồn**:

```powershell
.\.venv\Scripts\python.exe scripts\aic_make_gt.py data\eval\gt_timestamps_btc_qa_trake.jsonl --map-dir data\map-keyframes-aic25-b1\map-keyframes -o data\eval\aic_ground_truth_qa_trake.jsonl
.\.venv\Scripts\python.exe scripts\aic_make_gt.py data\eval\gt_timestamps_btc_qa_trake.jsonl --map-dir data\map-keyframes-aic25-b1\map-keyframes --only-type qa    -o data\eval\aic_ground_truth_qa.jsonl
.\.venv\Scripts\python.exe scripts\aic_make_gt.py data\eval\gt_timestamps_btc_qa_trake.jsonl --map-dir data\map-keyframes-aic25-b1\map-keyframes --only-type trake -o data\eval\aic_ground_truth_trake.jsonl
```

File tách loại là **bắt buộc khi chấm**: `aic_eval.py` lấy trung bình trên toàn
bộ GT nó nhận, nên chấm `trake.csv` bằng GT gộp 50 câu sẽ chia sai mẫu số (và
`--require-full-coverage` mặc định **on** cho exit 2 trước khi kịp sai).

Dòng nào còn `"t": null` sẽ báo lỗi rõ ràng (`'t' is null -- still awaiting
annotation`) và **không** ghi file cho tới khi mọi dòng có `t` thật.
