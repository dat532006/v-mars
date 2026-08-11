# Hướng dẫn viết 30 query còn lại (Q&A + TRAKE)

> Đi kèm 20 query mẫu ở `data/eval/queries_qa.jsonl` (q301–q310) và
> `data/eval/queries_trake.jsonl` (q351–q360). File này chỉ nói cách **viết
> tiếp** — xem [Plan4GB.md](Plan4GB.md) §U1 cho bối cảnh đầy đủ.

## 1. Khối ID — đừng đụng q101–q200 (BTC) hay q301–q360 (đã có)

| Loại | Khối còn trống |
|---|---|
| Q&A | `q311`–`q325` (15 câu) |
| TRAKE | `q361`–`q375` (15 câu) |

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

Với TRAKE: N = **3–5 khoảnh khắc**, cùng một `video_id`, **đúng thứ tự thời
gian**. Mỗi khoảnh khắc là một mô tả ngắn (1–2 câu, ~20–40 từ) — không cần dày
như KIS, vì mỗi khoảnh khắc tự nó là một truy vấn tìm kiếm.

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

## 5. Cách tự sinh gợi ý vùng thời gian (`_hint`) cho video bạn chọn

Không bắt buộc dùng lại 10 video đã chọn trong 20 câu mẫu — bạn có thể chọn
video khác trong số 873 video của batch 1. Lệnh dưới tìm những nhãn vật thể
hiếm/đặc trưng trong một video, cùng thời điểm xuất hiện đầu tiên, để định
hướng đoạn nào đáng xem kỹ trước khi mở YouTube tua:

```bash
PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -c "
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

```bash
PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe -c "
import json
print(json.load(open('data/media-info-aic25-b1/media-info/L26_V050.json',encoding='utf-8'))['watch_url'])
"
```

**Trước khi chọn video:** chạy cổng căn thời gian (xem
[Plan4GB.md §U1 Bước 0](Plan4GB.md)) — video nào lệch bản cắt (`CHECK`) thì
loại khỏi danh sách. Ngưỡng đúng đã sửa trong bản này là `−1 ≤ diff < 15`
(xem mục U5 trong lịch sử sửa).

## 6. Sau khi viết xong — điền GT

Thêm dòng vào `data/eval/gt_timestamps_btc_qa_trake.jsonl` theo đúng shape:

```json
{"query_id": "q311", "type": "qa", "video_id": "...", "t": 123.4, "w": 2.0, "answers": ["..."]}
{"query_id": "q361", "type": "trake", "video_id": "...", "events": [{"t": 10.0, "w": 2.0}, {"t": 25.0, "w": 2.0}, {"t": 40.0, "w": 2.0}]}
```

Và thêm dòng manifest vào `data/eval/query_manifest_qa_trake.jsonl`:

```json
{"query_id": "q311", "type": "qa"}
{"query_id": "q361", "type": "trake", "n_events": 3}
```

`t` phải là **con số bạn tự tua và đọc trên YouTube** — không copy `pts_time`
của keyframe BTC. Đây là điều làm GT này sạch, không thiên vị (xem
[Plan4GB.md §U1](Plan4GB.md) phần "Phần thưởng không ngờ").

Chạy lại để sinh GT thật:

```bash
.venv/Scripts/python.exe scripts/aic_make_gt.py data/eval/gt_timestamps_btc_qa_trake.jsonl --map-dir data/map-keyframes-aic25-b1/map-keyframes -o data/eval/aic_ground_truth_qa_trake.jsonl
```

Dòng nào còn `"t": null` sẽ báo lỗi rõ ràng (`'t' is null -- still awaiting
annotation`) và **không** ghi file cho tới khi mọi dòng có `t` thật.
