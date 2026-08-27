# Bàn giao sau vòng thử nghiệm — việc cho máy 24 GB và máy 32 GB

> Soạn 21/8/2026 trên **máy 4 GB**. Mọi số trong tài liệu này **đo được hôm nay**
> trên chính repo, không có số nào ước lượng từ trí nhớ; chỗ nào là suy đoán thì
> ghi rõ là suy đoán.
>
> Nền: `AIC_CLI_E2E_Acceptance_2026-08-21.md` (bản #1 6,6 → bản #2 7,4),
> `18-8-24GB.md`, `18-8-32GB.md`, `Densify_1fps_Analysis_18_8_2026.md`.
>
> **Phần code làm được trên máy 4 GB đã xong và đã commit.** Tài liệu này chỉ
> chứa phần **cần máy khác**: máy 24 GB + RTX 5060 (job GPU) và máy 32 GB (máy
> thi, máy đo fusion).

---

## 0. Đọc trước khi làm bất cứ việc gì tối nay

### 0.1 🔴 Vòng thật chỉ có **3 lượt**, và **lượt cuối** tính điểm

Đọc trực tiếp trên `https://sotuyenaic.oj.io.vn/rules/`, mục *Đánh giá và xếp hạng*:

> *"Mỗi gói truy vấn, các đội được phép nộp kết quả tối đa **3 lần**. Kết quả
> được dùng để xếp hạng là kết quả đội nộp **lần cuối cùng**."*
> *"Khi nộp sai định dạng vẫn tính là 01 lần nộp."*

Đây chính là **P0-2** mà `18-8-32GB.md` §5 và `Problem.md` vẫn ghi là *chưa có
trả lời*. Nó có trả lời rồi. Ba hệ quả:

1. Vòng thử nghiệm cho 20 lượt — **vòng thật cho 3**. Đừng mang thói quen 20 lượt sang.
2. **`Force_Last` được xác nhận.** Không nộp bản "thử cho vui" sau khi đã có bản tốt.
3. **Sai định dạng vẫn mất lượt.** Nên `--query-files` + `validate_submission`
   không phải thủ tục — với 3 lượt, một gói hỏng ăn 1/3 vòng thi.

### 0.2 Hai câu phải hỏi BTC (tab *Hỏi đáp*), miễn phí và đổi được kế hoạch

| Hỏi gì | Vì sao |
|---|---|
| **Công thức chấm + public leaderboard tính trên bao nhiêu câu?** | `/rules/` chỉ nói "mô tả trong đề bài của từng vòng", mà trang đề bài không có mục nào. Mọi điểm trên bảng đều là **bội của 0,2** → khớp mô hình mỗi câu ∈ {0; 0,2; …; 1,0}. Nhưng "50% của 24 câu" = 12 câu thì trần là 12,0, trong khi **top 1 đang 12,2**. Nên hoặc public ≥13 câu, hoặc chấm cả 24. **7,4/13 = 57% khác rất xa 7,4/24 = 31%** — hai con số này dẫn tới hai chiến lược khác nhau. |
| **Q&A so khớp *ngữ nghĩa* hay *chuỗi chính xác*?** | Trang `/rules/` **tự mâu thuẫn**: một dòng ghi *"so sánh chính xác về mặt ngữ nghĩa"*, dòng khác ghi *"so sánh dưới dạng chuỗi chính xác"*. Nếu là chuỗi chính xác thì `"Xã Ninh Vân"` vs `"Ninh Vân"` là 0 điểm. Ảnh hưởng trực tiếp 3 câu Q&A. |

### 0.3 Luật giữ nguyên từ `18-8-32GB.md` §1, nhắc lại vì tối nay là đêm thi

- **Đường mặc định bất khả xâm phạm.** Toàn bộ code mới commit hôm nay là
  **opt-in, mặc định không đổi hành vi** — đã kiểm chứng bằng cách dựng lại
  `runs/r1_final_rehearsal/fused.csv` và `fused_centered.csv` với cờ mặc định:
  **sha256 trùng khít** artifact đã commit. Kéo về không làm lệch một byte nào.
- **Có phiên khác thao tác trên `E:\v-mars`** — không `git stash`.
- **Job 1fps chạy trên máy 24 GB, không đụng máy 32 GB.** Máy 32 GB tối nay chỉ
  làm một việc: thi.

---

## 1. Đã xong trên máy 4 GB — cách dùng

Bốn thứ, tất cả **opt-in**. Ba cái đầu dùng được ngay tối nay.

### 1.1 `aic_slot_diagnostics.py` — chạy trên `fused.csv` trước khi pack

Chỉ đọc, không ghi gì. Trả lời: *file này có đang phí slot không, và câu nào trước.*

```bash
py scripts/aic_slot_diagnostics.py runs/<dem-thi>/fused.csv --per-query
```

**Vì sao cần:** `slots.py` (H3) ép mỗi shot một slot cho hạng 1–50 **trong từng
arm**, nhưng `aic_fuse.py` gộp các arm theo `(video_id, frame_id)` rồi cắt
top-100 — bước cắt đó **không giữ lại bất biến nào**. Đo trên
`runs/r1_final_rehearsal` (81 câu):

| file | top-5 | top-20 | top-50 |
|---|---|---|---|
| `arm2.csv`, `arm3.csv` | 0 | 0 | 0 |
| **`fused.csv`** | **10 slot phí, 9/81 câu** | **72 slot phí, 41/81 câu** | **214 slot phí, 61/81 câu** |

Hơn **nửa số câu** đang tiêu ít nhất một slot top-20 vào một shot đã bầu rồi.
Dưới `R@k = max`, slot đó mua đúng con số 0.

> Lưu ý đọc bảng: dòng **top-100 luôn có số > 0 và đó không phải lỗi** — tier 5
> (hạng 51–100) được `fill_slots` cho phép dùng lại shot có chủ đích (H1: một
> slot trống không bao giờ tốt hơn một lần đoán lặp). Công cụ đã gắn nhãn sẵn.

### 1.2 `aic_fuse.py --diversify` — cách sửa

```bash
py scripts/aic_fuse.py arm1.csv arm2.csv arm3.csv -o fused.csv --k 3 \
   --diversify --corpus-dir data/aic_corpus_so400m_reshot
```

Đưa cả ba dải top-5/20/50 về **0**. Nó **hoán vị** thứ tự, không bỏ và không
thêm dòng nào — số slot không thể co lại. Dùng lại đúng `slots.pick_diverse` đã
có test, không viết lại logic H3.

**Quyết định của người, không phải mặc định:** bật lên là **đổi frame nào được
nộp**. Chạy `aic_slot_diagnostics.py` trước/sau để nhìn thấy nó đổi cái gì rồi
mới quyết.

### 1.3 `aic_center_in_shot.py --max-rank 5`

```bash
py scripts/aic_center_in_shot.py fused.csv --manifest manifest.jsonl \
   --out fused_centered.csv --max-rank 5 --report center_report.json
```

Centering mua **một** thứ: frame không nằm trên chỗ chuyển cảnh, thứ BTC nói có
thể bị loại (`1:05:20`). Thứ đó chỉ đáng mua ở chỗ slot có giá. Số của chính báo
cáo nghiệm thu: trong **163 dòng bị kéo, đúng 1 dòng ở rank 1**, 13 dòng trong
top-10, còn lại ở hạng 11–100. Nhưng 19 va chạm nó tạo ra thì phải giải quyết
bằng **một vòng review tay 37 dòng**.

Đo trên `runs/r1_final_rehearsal/fused.csv`: mặc định **586 dòng bị dịch**,
`--max-rank 5` còn **23**. Giữ gần hết giá trị, bỏ gần hết chi phí.

**Đây là khuyến nghị thay cho đề xuất D ("bỏ centering") của báo cáo nghiệm thu** —
bỏ hẳn là bỏ luôn thứ BTC nói rõ họ sẽ loại.

### 1.4 `aic_entity_probe.py` — chạy **trước** vòng soi mắt

```bash
py scripts/aic_entity_probe.py <thư mục gói đề BTC>
```

Cho biết câu nào **metadata của chính BTC đã trả lời được**, để người duyệt xử
trước trong vài giây thay vì nhìn ảnh.

Chạy trên gói đề thật 24 câu, kết quả: **đúng 1 câu** bắn cờ —
`query-p1-19-qa` → `L24_V011` (*"Đình Nguyễn Trung Trực – Kiên Giang"*).

---

## 2. Đính chính ba chỗ trong báo cáo nghiệm thu

Không phải bắt lỗi — ba chỗ này đổi việc phải làm, nên phải nói rõ.

### 2.1 Đề xuất B: **cờ đang bật sẵn, không phải "chưa bật"**

Báo cáo §8-B viết *"pipeline có sẵn cờ `--stage1-metadata-weight` để làm nhưng
lượt này không bật"*. Cờ đó là của **TRAKE stage-1**. Với KIS/Q&A — **21/24 câu** —
kênh BM25 media-info **luôn chạy, mọi arm**, hằng số
`METADATA_BOOST_WEIGHT = 0.05` (`backend/aic/retrieval.py:24`).

Đo thật:

| | giá trị |
|---|---|
| `p1-19`, video đúng `L24_V011` trên kênh BM25 | **hạng 1 / 873** |
| đóng góp vào điểm cuối | **+0,0152** |
| biên độ cosine để so | 0,2 – 0,4 |

**Kênh này đã biết đáp án, nhưng phiếu bầu nặng ~4% quyết định** — nên hệ thống
vẫn để video đúng ở hạng 15. Vấn đề là **một hằng số nhỏ hơn cần thiết khoảng 20
lần**, không phải thiếu tính năng.

Không nâng thẳng 0,05 → 0,5 được (phá các câu metadata vô nghĩa). Tín hiệu quyết
định lúc nào nên tin, **đo trên cả 24 câu**:

| | tỉ lệ bm25 top1/top2 |
|---|---|
| `p1-19` (câu duy nhất kênh này biết đáp án) | **1,87** |
| 23 câu còn lại | **1,01 – 1,38** |

Tách sạch. **Nhưng trần rất thấp: cứu đúng 1/24 câu.** `p1-23` có video đúng ở
hạng **320/873** trên kênh này; `p1-21` thì `lausanne` và `robot` **không xuất
hiện trong metadata của một video nào trong 873** (đã grep toàn bộ). B là món rẻ,
không phải món lớn. **Việc giữa hai đợt, không phải việc đêm thi.**

### 2.2 Đề xuất C: **gộp theo shot đã có sẵn và đang chạy đúng**

Xem §1.1. Gộp shot không thiếu — nó bị **fusion vứt bỏ**. Không cần viết tầng
mới; cần áp lại `fill_slots` sau fusion, đã làm ở §1.2.

Một chỗ báo cáo suy sai: *"với p1-17… gộp theo shot gần như chắc chắn đưa nó lên
rank 1"*. Ba slot phía trên **đã là ba shot khác nhau** (vì `slots.py` dedupe
rồi) — gộp theo shot không nhập chúng lại. Câu đó không có bằng chứng đỡ.

### 2.3 Đề xuất A: **"3/3 lần cứu được" là số ảo**

Ba lần viết lại truy vấn đó do **người đã thấy kết quả sai rồi mới sửa**, và
chính báo cáo ghi `p1-21` **thua sau 9 truy vấn**. Mẫu số thật là "3 thắng /
12+ lần thử", tất cả đều do người lái. Một vòng LLM tự động sẽ **không** ra 3/3.

A vẫn là đòn bẩy tốt nhất, nhưng đóng khung đúng: **multi-query expansion + RRF**
(sinh 3–5 mô tả cảnh, chạy như arm phụ, fuse), không phải "tìm một truy vấn tốt hơn".

### 2.4 Một đính chính dữ liệu

Ghi chú cũ trong đội nói `objects` chỉ có 7/873 video. **Sai rồi.** Đếm lại
21/8: `data/aic_corpus/objects.jsonl` có **168.470 dòng phủ 873/873 video**;
`data/media-info-aic25-b1/media-info/` có đủ **873** json.

→ **Bật `--use-objects` cho arm2/arm3 là miễn phí** (bảng cấu hình của báo cáo
cho thấy chỉ arm1 đang có). Nhưng object là *vật thể*, không phải *hành động*:
nhãn `person, sheep, bucket` không phân biệt "đứng nói chuyện" với "đang cho ăn",
nên đề xuất E đúng nghĩa vẫn là dự án nghiên cứu.

---

## 3. Việc máy 32 GB — tối nay 21/8

### 3.1 Quy trình, khác quy trình cũ đúng ba dòng

```bash
# 1-2. như cũ: make_query_files.py, rồi run_machine.sh -> arm1/2/3
# 3. FUSE — thêm --diversify
py scripts/aic_fuse.py arm1.csv arm2.csv arm3.csv -o fused.csv --k 3 \
   --diversify --corpus-dir data/aic_corpus_so400m_reshot

# 3b. MỚI — nhìn trước khi đi tiếp (chỉ đọc, ~2 giây)
py scripts/aic_slot_diagnostics.py fused.csv --per-query

# 4. CENTER — thêm --max-rank 5
py scripts/aic_center_in_shot.py fused.csv --manifest manifest.jsonl \
   --out fused_centered.csv --max-rank 5 --report center_report.json

# 5. MỚI — chạy trước vòng soi mắt
py scripts/aic_entity_probe.py <thư mục gói đề>

# 6 trở đi: y như runbook §4 hiện tại (collision -> apply -> answers -> freeze -> pack)
```

Nếu không kịp / không muốn rủi ro: **bỏ hết cờ mới, quy trình cũ chạy nguyên
không đổi một byte.** Đã kiểm chứng bằng sha256.

### 3.2 Việc ăn điểm thật: **soi mắt cả 24 câu, không phải 3 câu**

Đây là kết luận quan trọng nhất và nó không phải chuyện mô hình.

Bảng xếp hạng vòng thử nghiệm: top 1 = **12,2**, ta = **7,4** (hạng 59/151).
Dù mẫu số là 13 hay 24 (xem §0.2), top 1 **trúng rank 1 gần như mọi câu**. Không
hệ thống tự động nào trong cuộc thi này đạt được như thế — đó là chữ ký của
**người ngồi duyệt từng câu trên một UI nhanh**.

Số của chính đội: **soi tay 3/24 câu → +0,8 điểm**. Vẫn còn **21 câu chưa ai
nhìn**.

Thứ tự soi, theo dữ liệu đã có:
1. Chạy `aic_entity_probe.py` — xử ngay câu nào metadata đã chỉ đúng video.
2. Với mỗi câu: rank 1 **đúng video** chưa? Sai → viết lại truy vấn thành **mô tả
   vật thể nhìn thấy được** (§2.3).
3. Đúng video rồi thì rank 1 có **đúng khoảnh khắc** không? Đề tả *hành động*
   (đang cho ăn, đang trao quà) thì frame phải bắt được hành động, không phải
   chỉ đúng bối cảnh.
4. **Không kết luận trên thumbnail** — báo cáo suýt phá `p1-9` vì đọc thumbnail sai.
5. Q&A: frame phải **đọc được chữ**, và phải **cùng shot** với chỗ đọc được.

Và nhớ luật đổi rank của chính báo cáo §4: đổi thứ tự **trong top-5** là cược
**−0,2 / 0 / +0,2**, không phải cược một chiều. Chỉ kéo từ **ngoài top-5** vào
mới không có mặt trái.

### 3.3 Chiến thuật rẻ chưa dùng: người xác nhận **video**, máy rải **shot**

Tìm đúng *video* nhanh hơn tìm đúng *frame* rất nhiều, và **6/6 câu đo được đều
đã có video đúng trong top-100**. Khi người đã chốt được video, dồn một phần lớn
100 slot vào các shot của đúng video đó → gần như chắc R@100, xác suất cao R@20.

Đúng cơ chế đã cứu `p1-5` một cách tình cờ (51/100 slot rơi vào video đúng, frame
đúng ở hạng 4). Làm có chủ đích thì nhanh hơn soi frame nhiều lần, và với Q&A —
nơi `rscore_qa` đòi frame nằm trong khoảng GT — nó cho nhiều lần thử.

### 3.4 Ba lượt tiêu thế nào

| Lượt | Dùng để |
|---|---|
| 1 | Bản an toàn, nộp **sớm** — có bài hợp lệ trong tay trước khi hết giờ |
| 2 | Sau khi soi xong phần lớn 24 câu |
| 3 | Bản cuối cùng, **và phải là bản tốt nhất** — nó đè hai lượt trước |

---

## 4. Việc máy 24 GB + RTX 5060 — job GPU

### 4.1 🔴 Đọc trước: nút thắt đã dời so với lúc viết `18-8-24GB.md`

Tài liệu 18/8 quyết định trích 1fps vì **recall** — ở dải gap 1–5 giây, hai
keyframe kề nhau chỉ có cosine trung vị **0,76**, nội dung đã đổi mà corpus
không có mẫu ở giữa. Lý do đó **đúng vào ngày 18/8**.

Phép đo ngày 20–21/8 trên đề thật **dời nút thắt sang chỗ khác**:

| bằng chứng | nguồn |
|---|---|
| 6/6 câu có video đúng trong top-100; **chỉ 1/6** có frame đúng ở rank 1 | nghiệm thu §7 |
| `p1-5` frame đúng ở **rank 4**, `p1-17` ở **rank 6** → đã nằm sẵn trong corpus 177k | nghiệm thu §7 |
| khoảng cách keyframe trong chính các video đã xác nhận: `L24_V011` max **4,96 s**, `L30_V092` max **5,76 s**; toàn kho trung vị 2,20 s / max 8,44 s | đo 21/8 |
| lưới BTC phủ 86,1% cửa sổ 4 s, **100% từ 8 s trở lên**; 9/10 khoảng GT có keyframe | `Densify_1fps` §2.1, §4 |
| **48,0% ngân sách 1fps** rơi vào gap 5–7 s, nơi cosine kề nhau là **0,926 và 0,994** | `Densify_1fps` §3 |
| 1fps **không cứu TRAKE**: 13,9% → 47,8%, vẫn trượt quá nửa | `Densify_1fps` §2.2 |

Thêm hai rủi ro **hồi quy**, không chỉ là lãng phí:

- Shot đi từ **80.776 → ~213.000 (2,6×)**. Nhiều "phiếu bầu" khác nhau hơn tranh
  cùng 100 slot, trong khi chế độ hỏng đã đo là *đúng shot có mặt nhưng bị xếp
  dưới shot sai*. Densify làm bài toán **xếp hạng** khó hơn.
- **arm1 không densify được** (embedding CLIP là của BTC). RRF sẽ fuse hai danh
  sách sinh từ hai độ dày corpus khác nhau — chính `18-8-32GB.md` §3 cảnh báo
  điều này phá giả định "các arm ngang vai" mà `k=3` được hiệu chỉnh dưới đó.

**Kết luận: cứ chạy** — GPU đang rỗi, chi phí một lần, và còn đợt 28/8 + 4/9.
Nhưng **đừng đặt lên đường tới hạn**, và bắt qua đúng các cổng `18-8-32GB.md`
§4.4 đã viết, **đặc biệt là re-shot sweep trước khi đọc bất kỳ điểm nào** (chính
khuyết tật đó từng làm mất 12,6% tương đối). **Kỳ vọng thấp hơn tài liệu 18/8 đặt ra.**

Chỗ 1fps **thật sự có cửa** là 3 câu Q&A: cần đúng frame **đọc được chữ**, cửa sổ
hẹp hơn "đúng cảnh" nhiều. Nhưng ngay ở đó, §4.2 là đường thẳng hơn.

### 4.2 ⭐ Việc GPU đáng giá hơn 1fps: **kênh OCR**

**Nếu chỉ chọn được một job GPU cho 28/8, chọn cái này.**

Trạng thái hiện tại: `grep -rn "ocr" backend/aic/` trả về **rỗng**. `data/ocr`
chỉ có ~15 video theo tên `video_001` của pipeline v-mars cũ, **không phải** tên
`L*_V*` của AIC. **Đường AIC không có một kênh đọc chữ nào.**

Trong khi đó, đọc lại 24 câu đề:

| câu | chữ trong khung hình |
|---|---|
| `p1-19-qa` | 2 câu thơ khắc trên tường |
| `p1-22-qa` | tấm công thức in *"200g thịt nạc xay"* |
| `p1-15-qa` | tên xã (caption) |
| `p1-17-kis` | băng-rôn *"Chương trình: Trao kinh phí hỗ trợ…"* — **nguyên văn trong đề** |
| `p1-23-kis` | banner *"CHỦ CỬA HÀNG CAPE SHARK"* + poster JAWS |
| `p1-11`, `p1-14` | *"dòng chữ tiếng Anh"*, *"có khắc chữ"* |

**~7/24 câu bấu vào chữ hiện trên hình, và cả 3/3 câu Q&A đều thế.** CLIP/SigLIP
đọc chữ rất kém — đây đúng là chỗ nó mù, và đúng chế độ hỏng đã đo được.

Việc cần làm:
1. OCR 177k keyframe BTC (PaddleOCR / VietOCR, tiếng Việt). Ước ~2–5 h trên
   5060 — **ngang ngửa job encode 1fps**. `[ESTIMATE]`, đo lại ở mốc 20 video.
2. Ghi ra `{video_id, n, frame_idx, text}` JSONL, một dòng một keyframe.
3. Giao cho máy 32 GB; kênh này chạy trên CPU lúc truy vấn (BM25 trên text
   OCR, cùng khuôn `media_info.BM25Index` đã có).

**Chưa có code cho kênh này** — máy 4 GB không viết được vì không có ảnh để test
đầu ra thật. Nhưng khuôn đã có sẵn để bắt chước: `backend/aic/media_info.py` +
`backend/aic/objects.py` là đúng hai ví dụ về "một kênh phụ, boost mềm, không bao
giờ lọc cứng".

### 4.3 Việc thứ ba nếu còn GPU: **rerank top-20 bằng VLM**

Chế độ hỏng đã đo là *"đáp án nằm trong top-100 nhưng không ở rank 1"* (5/6 câu).
Đó đúng là bài toán rerank, và nó là cách trực tiếp nhất biến rank 6 thành rank 1
— mỗi bậc như thế đáng **0,4 điểm**.

24 câu × 20 frame = **480 lượt hỏi**. Nhỏ. Hỏi đúng một câu: *"frame này có đúng
mô tả X không?"*

BTC đã nói rõ ở buổi tập huấn 16/8 là **được dùng công cụ trả phí và tìm kiếm
ngoài**, nên đây không phải vùng xám về luật cho vòng sơ tuyển. (Vòng chung kết
tại chỗ thì chưa ai xác nhận có internet — đừng thiết kế cái gì phụ thuộc API
lúc truy vấn cho vòng đó.)

### 4.4 Việc rẻ nhất, không cần GPU: `INTERPOLATING_DENSITY_PLAN`

`backend/aic/densify.py:44` có sẵn `(1,1,1,2,3)`: chèn frame id nội suy **chỉ ở
hạng 21–100**, thiết kế để R@1/R@5/R@20 **không thể tụt**. Nó đang tắt vì
**Q-05** — *"BTC có nhận id không phải keyframe không"*.

**Q-05 đã có trả lời:** BTC nói *"đáp án có thể nằm giữa hai frame"*, keyframe chỉ
là *"dạng giải pháp mẫu"* (`1:33:35`, `48:54`), và B4 đã đóng với ±1.

**0 GPU, 0 đĩa, 0 frame mới** — mua đúng phần phủ cửa sổ mà job 1fps đang được
dựng để mua, và an toàn hơn vì không đụng được vào top-20.

Vướng: frame nội suy không phải keyframe BTC nên `classify_frame` trả
`synthetic`; phải bỏ `--mapped-only` và xử lý attest provenance (`18-8-32GB.md`
§4.2 đã mô tả đúng cơ chế). **Đo thử trước khi tiêu một ngày GPU.**

---

## 5. Thứ tự đề nghị

**Tối nay 21/8 — không đụng mô hình.**

| | việc | ở đâu |
|---|---|---|
| 1 | Soi mắt **cả 24 câu** (§3.2) | 32 GB |
| 2 | `aic_entity_probe.py` trước khi soi | 32 GB |
| 3 | `--diversify` + `aic_slot_diagnostics.py` trước khi pack | 32 GB |
| 4 | `--max-rank 5` cho centering | 32 GB |
| 5 | Bật `--use-objects` cho arm2/arm3 (miễn phí, §2.4) | 32 GB |
| 6 | 3 lượt: nộp sớm bản an toàn → cải thiện → **bản cuối là bản tốt nhất** | 32 GB |

**Trước 28/8 —** xếp theo (giá trị đo được ÷ chi phí):

| # | việc | vì sao | ở đâu |
|---|---|---|---|
| 1 | Vá tên file trên `/api/aic/export` (`aic_routes.py:1025` vẫn gọi `official_filename`) → **mở khoá UI duyệt** | UI đã có sẵn (`frontend/src/aic/`), đây là thứ chặn công cụ duy nhất đủ sức đóng khoảng cách | 4 GB / 32 GB |
| 2 | **Kênh OCR** (§4.2) | 7/24 câu, 3/3 Q&A; hiện không có kênh nào | **24 GB** |
| 3 | Rerank top-20 bằng VLM (§4.3) | đúng chế độ hỏng đã đo | 32 GB |
| 4 | Multi-query expansion (§2.3) | đòn bẩy tốt nhất, đóng khung lại | 32 GB |
| 5 | `INTERPOLATING_DENSITY_PLAN` (§4.4) | 0 chi phí, không đụng top-20 | 32 GB |
| 6 | Ngưỡng peakedness cho kênh entity (§2.1) | cứu đúng 1/24, ngưỡng đã đo sẵn 1,5 | 32 GB |
| 7 | 1fps như candidate **sau cổng** (§4.1) | nhắm sai nút thắt hiện tại, nhưng đã trả tiền rồi | **24 GB** |

---

## 6. Cách tái lập mọi số trong tài liệu này

```bash
# slot phí (bảng §1.1)
py scripts/aic_slot_diagnostics.py runs/r1_final_rehearsal/fused.csv --per-query
py scripts/aic_slot_diagnostics.py runs/r1_final_rehearsal/arm2.csv

# kênh entity, peak ratio (bảng §2.1)
py scripts/aic_entity_probe.py runs/thunghiem_p1/btc_pkg --top 1

# centering 586 -> 23 (§1.3)
py scripts/aic_center_in_shot.py runs/r1_final_rehearsal/fused.csv \
   --manifest <manifest 81 câu> --dry-run
py scripts/aic_center_in_shot.py runs/r1_final_rehearsal/fused.csv \
   --manifest <manifest 81 câu> --dry-run --max-rank 5

# objects/media-info phủ 873/873 (§2.4)
py -c "import json,pathlib; p=pathlib.Path('data/aic_corpus/objects.jsonl'); print(len({json.loads(l)['video_id'] for l in p.open(encoding='utf-8')}))"
ls data/media-info-aic25-b1/media-info | wc -l
```
