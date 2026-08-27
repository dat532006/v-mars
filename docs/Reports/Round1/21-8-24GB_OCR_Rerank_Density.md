# Việc máy 24 GB + RTX 5060 — §4.2 OCR · §4.3 rerank VLM · §4.4 density plan

> Soạn 21/8/2026. Triển khai chi tiết ba mục `BanGiao_SauThuNghiem_21_8_2026.md`
> §4.2 / §4.3 / §4.4. Mốc: **trước 28/8** (đợt 2).
> Đọc `§4.1` của bản bàn giao trước khi bắt đầu — nó giải thích vì sao ba việc này
> được xếp **trên** job 1fps.

---

## 0. Ba việc, và một chỗ phải chốt với Leader trước

| | việc | GPU? | công sức | giá trị đo được |
|---|---|---|---|---|
| **A** | §4.2 **Kênh OCR** | 2–5 h | 1–1,5 ngày | **7/24 câu** bấu vào chữ trên hình, **3/3 câu Q&A** |
| **B** | §4.3 **Rerank top-20 bằng VLM** | tuỳ chọn (API được) | 0,5 ngày | 5/6 câu hỏng là "trong top-100, không ở rank 1" |
| **C** | §4.4 **`INTERPOLATING_DENSITY_PLAN`** | **không** | **~1 giờ** | 0 chi phí, không đụng được top-20 |

**Làm C trước** — nó tốn một giờ, chạy CPU, và cho biết ngay có đáng làm tiếp không.
Rồi bật A chạy nền trên GPU, làm B trong lúc chờ.

### 🔴 Chỗ phải chốt trước khi bắt đầu C

`BanGiao...` §5 xếp **C (§4.4) và B (§4.3) cho máy 32 GB**, không phải máy này. Lý do
không phải năng lực máy — mà vì cả hai đụng vào **đường nộp bài**, và luật §1 của
`18-8-24GB.md` là *"máy này không ghi đè một byte nào của `backend/` hay đường nộp bài"*.

Đề nghị cách chia không phá luật đó:

- **Máy này ĐO và bàn giao số + patch.** Chạy `aic_search.py --density-plan ...` ra
  thư mục `runs/` mới, chấm điểm, viết bảng.
- **Máy này KHÔNG đổi default**, không sửa `service.py:178`/`:408`, không sửa
  `MAPPED_ONLY_DENSITY_PLAN`. Việc bật/không bật là quyết định của Leader + máy 32 GB.

Nếu Leader muốn khác thì nói trước, đừng tự suy.

### Việc còn dở từ hôm nay

Job re-shot dense-1fps ở [`21-8-Dense1s_ChayLai_24GB.md`](21-8-Dense1s_ChayLai_24GB.md)
là **CPU, ~10 phút**. Chạy nó **gối lên** lúc OCR đang chiếm GPU — đừng xếp nối tiếp.

---

## 1. Luật (giữ nguyên)

1. Không đụng `data/aic_corpus*`, `backend/`, `DEFAULT_ARMS`, đường nộp. Artifact mới → thư mục mới.
2. **Có phiên khác thao tác trên repo. Không `git stash`.** `git fetch` + `merge --ff-only` trước khi làm.
3. Không đụng seal `runs/blind_r1/{key,manifest,worksheet,probe_commands}`.
4. Ghi số, kể cả số xấu.
5. **Checkpoint theo video.** Bài học dense-1fps: job dài không resume được là job phải chạy lại.
6. Báo mốc theo giờ.

---

## 2. Việc C — `INTERPOLATING_DENSITY_PLAN` · **~1 giờ, không GPU**

### 2.1 Tin tốt: không cần viết code

Cờ đã có sẵn, `scripts/aic_search.py:130`:

```
--density-plan   mặc định "1,1,1,1,1" (mapped-only, an toàn)
                 truyền "1,1,1,2,3" để bật nội suy ở tier 4–5 (hạng 21–100)
```

Tier 1–3 (20 slot đầu) **giữ nguyên density 1** theo thiết kế
(`backend/aic/densify.py:44` + docstring), nên **R@1/R@5/R@20 không thể tụt**. Đây là
lý do việc này an toàn.

### 2.2 🔴 Đo trên GT nào — chỗ dễ kết luận sai nhất

**Đừng đo trên GT canonical.** 86/100 tâm GT nằm **đúng** keyframe BTC (kết quả B4), nên
nội suy mua thêm phủ ở giữa hai keyframe sẽ hiện ra **gần bằng 0** — rồi bạn kết luận
nhầm là "không ăn thua".

Lợi ích của nội suy **chỉ hiện ở các cột cửa sổ hẹp**: `kf w0.4`, `mid w0.4`, `rnd w0.4`
(chính là `NARROW_COLUMNS`, `scripts/aic_eval_matrix.py:61`). Sinh biến thể GT bằng
`scripts/aic_gt_variants.py` — script này tồn tại **đúng để đo cái này**
(docstring: *"stress-test mapped-only scoring"*).

### 2.3 Lệnh

```
.\.venv\Scripts\python.exe scripts\aic_search.py --queries-file <EN-only> --corpus-dir data\aic_corpus_so400m_reshot --encoder auto --density-plan 1,1,1,1,1 -o runs\density\arm2_mapped.csv

.\.venv\Scripts\python.exe scripts\aic_search.py --queries-file <EN-only> --corpus-dir data\aic_corpus_so400m_reshot --encoder auto --density-plan 1,1,1,2,3 -o runs\density\arm2_interp.csv

.\.venv\Scripts\python.exe scripts\aic_eval_matrix.py mapped=runs\density\arm2_mapped.csv interp=runs\density\arm2_interp.csv --baseline mapped --markdown --out runs\density\density_matrix.json
```

Rồi lặp lại ở **mức fusion** (đây mới là số quyết định — bài học hôm nay):

```
.\.venv\Scripts\python.exe scripts\aic_fuse.py arm1.csv arm2_interp.csv arm3_interp.csv --k 3 --top 100 -o runs\density\fused_interp.csv
.\.venv\Scripts\python.exe scripts\aic_eval.py runs\density\fused_interp.csv --gt data\eval\aic_ground_truth_btc.jsonl
```

### 2.4 Cổng và cái bẫy validate

| Cổng | Ngưỡng |
|---|---|
| R@1 / R@5 / R@20 canonical | **không tụt một chút nào**. Tụt = có bug, không phải trade-off — tier 1–3 density 1 |
| `kf w0.4` / `mid w0.4` / `rnd w0.4` | tăng. Đây là chỗ duy nhất nội suy mua được gì |
| Fusion Final | báo cả hai số, đừng suy từ arm riêng |

**Bẫy:** `scripts/validate_submission.py --mapped-only` sẽ **reject** file có id nội suy —
đúng như thiết kế. Có `allow_decoded_frames` (`validate_submission.py:276`) dành cho
trường hợp này. **Đừng vá validator để nó pass.** Chạy validate ở cả hai chế độ và báo
cả hai kết quả; đây là quyết định về luật, không phải bug cần sửa.

### 2.5 Ghi rõ vào báo cáo

Trên corpus thật, plan nội suy phát ra **48/100 frame id không phải keyframe BTC**
(densify.py docstring). Q-05 đã có trả lời (BTC: *"đáp án có thể nằm giữa hai frame"*,
`1:33:35`), và B4 đóng với ±1. Nhưng **số 48/100 phải nằm trong báo cáo** để Leader
quyết có chấp nhận rủi ro luật hay không.

---

## 3. Việc A — Kênh OCR · **job GPU chính**

### 3.1 Preflight · trần 30 phút

**Câu hỏi số một: máy này có 177k ảnh keyframe BTC không, hay chỉ có video?**

```
.\.venv\Scripts\python.exe -c "import os; from backend.aic.keyframes import keyframes_root, keyframe_file; print('root:', keyframes_root()); print('L21_V001 n=1:', keyframe_file('L21_V001', 1))"
```

(`AIC_KEYFRAME_DIR` là biến môi trường ghi đè, `keyframes.py:39`.)

| Kết quả | Làm gì |
|---|---|
| Có ảnh keyframe | OCR thẳng từ JPEG. Đường ngắn nhất |
| **Chỉ có video** | **Decode từ video tại `frame_idx` của `map-keyframes`** — bạn vừa làm đúng việc này ở job dense, `frames.decode_frames(path, indices, fps=...)` truyền cả danh sách một lần |

Đường thứ hai **cho chất lượng OCR tốt hơn**, không tệ hơn: keyframe BTC là JPEG đã nén
~162 KB/ảnh, artifact nén ăn đúng vào nét chữ nhỏ — thứ OCR cần nhất. Nếu có cả hai
nguồn, **ưu tiên decode thô**.

Smoke 3 video khác fps trước, mắt thường đọc lại ~20 dòng text đầu ra. OCR tiếng Việt sai
dấu là chuyện thường; sai đến mức không đọc được nghĩa thì dừng, đổi engine.

### 3.2 🔴 Thiết kế — chỗ dễ làm hỏng nhất

**Khoá index phải ở cấp keyframe, không phải cấp video.**

`backend/aic/media_info.py:111` xây BM25 theo **video**:
`BM25Index({vid: info.search_text for vid, info in ...})` — 873 document. Nếu bạn copy
đúng khuôn đó cho OCR thì kênh mới **sụp về đúng tín hiệu media-info đã có**, và mất sạch
thứ làm nó đáng giá: biết **frame nào** có chữ đó.

`backend/aic/lexical.py:67` — `BM25Index(documents: dict[str, str])` nhận **khoá tuỳ ý**.
Nên dùng khoá ghép:

```python
BM25Index({f"{video_id}#{n}": text for ...})   # ~177k document
```

Khuôn đúng để bắt chước là **`backend/aic/objects.py`**, không phải `media_info.py`:
`get(video_id, n)` tra theo từng keyframe, `load()` chịu được thiếu file, và
`write_objects_meta` là mẫu ghi hash/manifest. Đọc docstring dòng 22 —
*"**soft boost only** — never a hard filter"*. Kênh OCR phải theo đúng luật đó: một câu
không có chữ nào trên hình thì kênh này **im lặng**, không được đẩy tụt gì cả.

### 3.3 Schema đầu ra

Một dòng một keyframe, JSONL, ghi **theo từng video** để resume được:

```json
{"video_id":"L21_V001","n":42,"frame_idx":1230,"text":"CHỦ CỬA HÀNG CAPE SHARK","conf":0.87,"n_boxes":3}
```

- `n` + `frame_idx` **ghi cả hai** — `n` để join với corpus, `frame_idx` để nộp/truy nguyên.
- Giữ `conf` và `n_boxes`: máy 32 GB cần chúng để đặt ngưỡng lọc rác mà **không phải OCR lại**.
- Keyframe không có chữ → vẫn ghi một dòng, `text: ""`. Vắng dòng nghĩa là *chưa chạy*,
  khác hẳn *chạy rồi và không có chữ*. Cổng đếm ở §3.4 dựa vào phân biệt này.

### 3.4 Cổng đếm — fail-closed, theo từng video

Đúng bài học dense-1fps: **bẫy nguy hiểm nhất là xử lý thiếu mà không báo lỗi.** Lần
trước `decode_manifest.jsonl` thiếu trong gói bàn giao và tôi phải tự dựng lại cổng đếm.
Lần này ghi ngay từ đầu, `runs/ocr/ocr_manifest.jsonl`:

```json
{"video_id":"L21_V001","keyframes_expected":307,"got":307,"nonempty":88,"errors":0,"seconds":41.2}
```

**Cổng cuối:** mọi video có `expected == got`. Lệch → dừng và xử, **không cộng tổng rồi đi tiếp**.

### 3.5 Ngân sách và mốc báo

| Hạng mục | Ước lượng | Nhãn |
|---|---|---|
| OCR 177.321 keyframe | 2–5 h trên 5060 | `[ESTIMATE]` — thay bằng `[MEASURED]` ở mốc 20 video |
| Đĩa | < 200 MB JSONL | `[ESTIMATE]` |

Báo mốc ở video **20 / 200 / 600 / xong**. Ngoại suy ở mốc 20 cho > 8 giờ → **báo Leader**,
đừng tự cắt phạm vi.

### 3.6 Bàn giao

```
runs/ocr/ocr_keyframes.jsonl      # 177k dòng
runs/ocr/ocr_manifest.jsonl       # cổng đếm
runs/ocr/ocr_meta.json            # engine + version + sha256 + argv
runs/ocr/README.md                # 20 dòng: engine gì, ngưỡng conf nào, đọc sao
```

**Máy này KHÔNG viết kênh truy vấn vào `backend/aic/`.** Bàn giao dữ liệu + một
`README`. Máy 32 GB (hoặc máy 4 GB) ráp kênh BM25 vào, vì đó là đường nộp bài.

Kiểm nhanh trước khi gửi — 7 câu §4.2 nêu:

```
.\.venv\Scripts\python.exe -c "import json; rows=[json.loads(l) for l in open('runs/ocr/ocr_keyframes.jsonl',encoding='utf-8')]; hits=[r for r in rows if 'CAPE SHARK' in r['text'].upper()]; print(len(hits), hits[:3])"
```

Tìm thấy `p1-23` (*"CHỦ CỬA HÀNG CAPE SHARK"*) và `p1-17` (*"Chương trình: Trao kinh phí
hỗ trợ"*) là **bằng chứng end-to-end mạnh hơn mọi bảng thống kê**. Nếu OCR không bắt được
hai chuỗi này thì kênh chưa dùng được — báo trước khi bàn giao.

---

## 4. Việc B — Rerank top-20 bằng VLM

### 4.1 Phạm vi: cố ý nhỏ

**24 câu × 20 frame = 480 lượt hỏi.** Một câu hỏi duy nhất mỗi lượt:
*"Frame này có đúng mô tả sau không? <mô tả>"* → `{yes|no|unsure}` + độ tin.

BTC đã xác nhận ở buổi tập huấn 16/8 là **được dùng công cụ trả phí và tìm kiếm ngoài**,
nên vòng sơ tuyển không vướng luật. **Vòng chung kết tại chỗ chưa ai xác nhận có internet
— đừng thiết kế gì phụ thuộc API lúc truy vấn cho vòng đó.**

### 4.2 Ba luật

1. **Rerank, không loại.** Frame VLM nói "no" bị đẩy xuống, **không bị xoá**. Rank 20 tụt
   xuống 20 thì không mất gì; xoá nhầm rank 1 thì mất cả câu.
2. **Chỉ đụng top-20, giữ nguyên 21–100.** Cùng lý do tier 1–3 của việc C.
3. **Ghi lại mọi câu trả lời thô** vào `runs/rerank/vlm_raw.jsonl` (query_id, rank, video_id,
   frame_idx, verdict, conf, model, prompt_sha). Không có cái này thì không tái lập được,
   và một kết quả rerank không tái lập được thì không dùng được cho vòng thật.

### 4.3 Đo

Trên 6 câu resolved đã biết đáp án:

| số | ý nghĩa |
|---|---|
| first-correct-rank **trước / sau** | mỗi bậc leo lên đáng ~0,4 điểm |
| số câu frame đúng lên được **rank 1** | hiện tại 1/6 |
| số câu **tụt** | > 0 là dấu hiệu prompt đang hại, dừng lại chỉnh |

**n=6. Không tuyên bố thắng.** Báo cả ba số và để Leader đọc.

---

## 5. Cổng nghiệm thu

| # | Việc | Cổng |
|---|---|---|
| C1 | density | R@1/R@5/R@20 canonical **không tụt**; báo cả số fusion |
| C2 | density | validate chạy ở **cả hai** chế độ mapped-only và allow-decoded, báo cả hai |
| A1 | OCR | `expected == got` **mọi video** trong `ocr_manifest.jsonl` |
| A2 | OCR | bắt được `"CAPE SHARK"` và `"Trao kinh phí hỗ trợ"` đúng video |
| A3 | OCR | khoá index cấp **keyframe** (`video#n`), không phải cấp video |
| B1 | rerank | không câu nào tụt hạng so với trước rerank |
| B2 | rerank | `vlm_raw.jsonl` đủ để chạy lại y hệt |

---

## 6. Báo về gì

- [ ] **C:** bảng mapped vs interp, đủ 7 cột GT + fusion + số id không-phải-keyframe
- [ ] **A:** mốc 20/200/600/xong, throughput `[MEASURED]`, `ocr_manifest.jsonl`, kết quả 2 chuỗi thử
- [ ] **A:** engine + version đã dùng, ngưỡng `conf` đề nghị
- [ ] **B:** first-correct-rank trước/sau trên 6 câu, số câu tụt
- [ ] Job re-shot dense-1fps (bản kia) — ngưỡng tìm được + fusion score

---

## 7. Không làm

| Không làm | Vì sao |
|---|---|
| Ráp kênh OCR vào `backend/aic/` | Đường nộp bài là của máy 32 GB. Bàn giao dữ liệu |
| Đổi `MAPPED_ONLY_DENSITY_PLAN` thành default | Quyết định của Leader. Máy này chỉ đo |
| Vá `validate_submission.py` cho id nội suy pass | Nó đang **đúng**. Dùng `allow_decoded_frames` |
| Dùng OCR làm bộ lọc cứng | `objects.py:22` — soft boost, không bao giờ lọc cứng |
| Cho VLM xoá candidate | Rerank, không loại |
| Xây BM25 OCR theo video | Sụp về media-info, mất sạch tín hiệu frame |
| Encode/decode lại cho job 1fps | Extract đã sạch. Chỉ re-shot, xem bản kia |
| Tuyên bố thắng từ n=6 | Cách tạo số đẹp mà không tạo điểm |
