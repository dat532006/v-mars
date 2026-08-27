# Có nên trích lại frame ở 1 fps không — phân tích sâu

> Soạn 18/8/2026 trên máy 4 GB. Trả lời câu hỏi Leader đặt: giữ nguyên lưới
> keyframe BTC, hay dựng thêm một lưới 1 fps và hợp nhất (`BTC ∪ 1s`)?
>
> Mọi số trong §2–§4 **đo hôm nay**, tái lập được bằng cách ghi ở §9. Không có
> số nào ở đây là ước lượng từ trí nhớ.
>
> Đi kèm: `Brief_May32GB_17_21_8_2026.md` (hàng đợi A0–A7),
> `docs/Competition/tap_huan_buoi4_2026-08-16_giai_dap.md` (trích dẫn BTC).

---

## 0. Kết luận trước, lý lẽ sau

**Ý tưởng đúng. Thời điểm sai. Và lý do bạn đưa ra không phải lý do thật.**

Ba câu, theo thứ tự quan trọng:

1. **Lý do bạn nêu — "gap 2,16 s quá lớn, dễ out GT" — đã bị BTC đóng cho 19/20
   câu đợt 1.** Cửa sổ đáp án KIS/Q&A là **4 giây → 5 phút** (`53:06`,
   `1:29:30`). Với cửa sổ 4 s (chặn dưới BTC nói), lưới BTC hiện tại đã chứa ít
   nhất một keyframe với xác suất **86,1 %**; ở 5 s là **95,3 %**; từ **8 s trở
   lên là 100 %** — vì gap lớn nhất toàn kho **đúng bằng 8,00 s**, tức BTC ép
   một keyframe ít nhất mỗi 8 giây. Không có chuyện "out GT vl".

2. **Lý do thật thì mạnh hơn lý do bạn nêu, và bạn đã viết đúng nó ở câu áp
   chót:** *1 s tạo thêm pixel thật và embedding thật*. Đây là chuyện
   **recall**, không phải chuyện hợp lệ của frame nộp. Số đo hôm nay ủng hộ nó:
   ở dải gap **1–5 giây**, hai keyframe kề nhau có cosine trung vị chỉ **0,76** —
   nội dung **đã đổi hẳn** qua khoảng đó, và corpus không có mẫu nào của trạng
   thái ở giữa. Dải này chiếm **55,8 % số cặp** và **52,3 % tổng thời lượng kho**.

3. **Nhưng 1 fps *trải đều* tiêu gần một nửa ngân sách vào chỗ vô ích.** 48,0 %
   số frame mà lưới 1 s chèn thêm rơi vào các gap 5–7 giây, nơi hai keyframe kề
   nhau có cosine trung vị **0,926 và 0,994** — gần như trùng ảnh. Đó là trường
   quay tĩnh, người dẫn ngồi yên. Thêm 6 ảnh vào đó không tạo ra pixel mới, chỉ
   tạo ra distractor.

**Khuyến nghị:** làm, nhưng **sau 21/8**, và làm bản **có cổng cosine** chứ
không phải 1 fps trải đều. Trước 21/8 chỉ chạy **4 pilot rẻ** ở §7 — chúng trả
lời dứt điểm câu "có đáng không" với chi phí dưới 3 giờ và **không đụng một byte
nào của đường chạy mặc định**.

Lý do hoãn không phải vì kỹ thuật khó. Là vì **A1 (diễn tập trọn đường nộp bài
trên máy 32 GB) vẫn chưa chạy lần nào**, đợt 1 còn 3 ngày, và điểm được cộng
**tổng cả ba đợt** (`1:17:01`). Đổi một đợt nộp chưa được kiểm lấy một corpus
chưa được đo là đổi lỗ.

---

## 1. Ba sự thật từ BTC định lại khung câu hỏi

| Nguồn | Nói gì | Hệ quả cho đề xuất này |
|---|---|---|
| `53:06`, `1:29:30`, `1:31:14` | Cửa sổ KIS/Q&A: **4 s → 5 phút**, điển hình ~1 phút | Gap 2,16 s **không còn là vấn đề** cho ~19/20 câu đợt 1 |
| `52:19` | TRAKE: **dưới 10 frame** là điển hình (≈0,4 s @25fps), *không phải trần* | 1 fps **cũng không cứu được TRAKE** — xem §2.2 |
| `1:33:35`, `48:54` | *"đáp án có thể nằm giữa hai frame"*; keyframe chỉ là "dạng giải pháp mẫu" | Đây **là** lý do chính đáng để densify — nhưng qua đường recall, không qua đường hợp lệ |
| `1:04:48`, `1:05:20` | Frame nộp bị **người xem bằng mắt**; chọn rìa đoạn có thể bị loại | Frame dense phải đi qua `aic_center_in_shot.py` như frame BTC |

Điểm cần tách bạch, vì cả tài liệu cũ lẫn danh sách rủi ro của bạn đang trộn hai
thứ này:

- **Phủ cửa sổ (hợp lệ):** "có tồn tại một frame nộp được nằm trong `[s,e]` không?"
  → BTC đã trả lời gần như xong. 1 fps đóng góp rất ít.
- **Phủ nội dung (recall):** "corpus có chứa pixel của khoảnh khắc đó để encoder
  bắt được không?" → **chưa ai đo**. Đây mới là chỗ 1 fps có cửa.

Brief 17/8 §0 đã ghi đúng: **nút thắt là recall**. Nên chỉ luận điểm thứ hai mới
đáng tiêu GPU.

---

## 2. Đo: lưới BTC phủ cửa sổ đáp án tới đâu

873 video · 177.321 keyframe · **129,8 giờ** · fps hỗn hợp (781 video @25,0 ·
61 @30,0 · 30 @29,97 · 1 @26,44).

Phân bố khoảng cách giữa hai keyframe kề nhau:

| | giá trị |
|---|---:|
| trung vị | **2,160 s** |
| trung bình | 2,648 s |
| p10 / p25 | 0,240 / 1,040 s |
| p75 / p90 / p95 | 4,400 / 5,567 / 6,000 s |
| p99 / **max** | 6,760 / **8,00 s** |

`max = 8,00 s` chằn chặn là dấu vết của bộ trích BTC: **cắt cảnh, hoặc ép một
keyframe mỗi 8 giây** — tuỳ cái nào tới trước.

### 2.1 Xác suất một cửa sổ rộng W chứa ít nhất một frame nộp được

200.000 mẫu ngẫu nhiên theo thời lượng, trên toàn kho:

| Cửa sổ W | Lưới BTC | BTC ∪ 1 s | chỉ 1 s |
|---:|---:|---:|---:|
| **0,4 s** (TRAKE ~10 frame) | **0,139** | 0,478 | 0,400 |
| 1 s | 0,325 | 1,000 | 1,000 |
| 2 s | 0,570 | 1,000 | 1,000 |
| 3 s | 0,740 | 1,000 | 1,000 |
| **4 s** (chặn dưới KIS/Q&A) | **0,861** | 1,000 | 1,000 |
| 5 s | 0,953 | 1,000 | 1,000 |
| **≥ 8 s** | **1,000** | 1,000 | 1,000 |

Đọc bảng này:

- **KIS/Q&A** — chỗ tệ nhất BTC cho phép là 4 s, và lưới hiện tại đã phủ 86 %.
  BTC nói thực tế mô tả rơi vào "khoảng 1 phút, ngắn nhất 10 giây hoặc 4 giây
  tuỳ trường hợp" → phần lớn câu nằm ở vùng **100 %**. Lợi ích của 1 fps ở đây
  là **0–14 %**, và thực tế gần cận dưới.
- **TRAKE** — 1 fps kéo 13,9 % lên 47,8 %. **Vẫn trượt quá nửa.** Muốn TRAKE
  chắc thì phải giải mã **ở fps gốc quanh ứng viên**, không phải 1 fps trải đều.
  Việc đó `backend/aic/frames.py` **đã làm được rồi** (filmstrip +
  `window_indices` + `DECODE_LEDGER`). 1 fps là công cụ sai cho bài toán này.

### 2.2 Vì sao 1 fps không phải câu trả lời cho TRAKE

Cửa sổ 0,4 s tại 25 fps = 10 frame. Lưới 1 s có bước 25 frame. Bước lấy mẫu
**thô hơn cửa sổ 2,5 lần** — không ngưỡng nào cứu được. Cần ≥2,5 fps mới bắt đầu
đáng tin, tức ~1,17 triệu frame cho batch 1. Đường đúng cho TRAKE vẫn là:
retrieval thô → mở filmstrip fps gốc quanh ứng viên → chọn tay. Đường đó đã có.

---

## 3. Đo: 1 fps thực sự thêm được **pixel mới** ở đâu

Đây là phần trả lời cho luận điểm thật của bạn. Đo cosine giữa **hai keyframe kề
nhau** trong không gian CLIP (176.448 cặp, corpus `data/aic_corpus`), phân theo
độ dài gap:

| gap (s) | % cặp | % **thời lượng** | cosine trung vị | 1 fps chèn thêm | % ngân sách |
|---:|---:|---:|---:|---:|---:|
| 0–1 | 23,3 % | 3,6 % | 0,878 | 0 | 0,0 % |
| **1–2** | 22,8 % | 12,7 % | **0,761** | 40.201 | 10,0 % |
| **2–3** | 15,8 % | 14,5 % | **0,761** | 55.680 | 13,9 % |
| **3–4** | 10,3 % | 13,3 % | **0,761** | 54.600 | 13,6 % |
| **4–5** | 6,9 % | 11,8 % | **0,785** | 48.900 | 12,2 % |
| 5–6 | 11,9 % | 23,4 % | **0,926** | 105.255 | **26,3 %** |
| 6–7 | 8,2 % | 18,8 % | **0,994** | 86.790 | **21,7 %** |
| 7–8 | 0,7 % | 1,9 % | 0,883 | 8.900 | 2,2 % |

Hình dạng này **ngược trực giác** và là phát hiện quan trọng nhất của cả tài liệu:

- **Gap dài nhất = nội dung *giống nhau nhất*.** Gap 6–7 s có cosine trung vị
  **0,994**. Đó là lúc bộ trích BTC không thấy cảnh nào đổi và phải ép keyframe
  theo đồng hồ — trường quay tĩnh, người dẫn ngồi yên.
- **Gap trung bình (1–5 s) mới là chỗ nội dung đổi thật.** Cosine trung vị 0,76;
  **57–60 % số cặp trong dải này rơi dưới 0,80**, tức dưới đúng ngưỡng mà
  `corpus.py` dùng để tuyên bố "đây là shot khác".
- Hệ quả kinh tế: **48,0 % ngân sách của 1 fps trải đều rơi vào dải 5–7 s** —
  chỗ trùng lặp nhất. Gần một nửa GPU, một nửa RAM, một nửa độ trễ, đổi lấy ảnh
  gần như y hệt cái đã có.

### 3.1 Cổng cosine rẻ hơn nhiều mà giữ gần hết phần có ích

| cổng | % gap qua cổng | frame chèn | so với 1 fps đều | % thời lượng phủ |
|---|---:|---:|---:|---:|
| không cổng | 100 % | 400.326 | 100 % | 100 % |
| cos < 0,95 | 78,5 % | 279.068 | 69,7 % | 72,3 % |
| **cos < 0,90** | 64,7 % | **229.280** | **57,3 %** | 59,7 % |
| cos < 0,85 | 54,6 % | 192.331 | 48,0 % | 50,2 % |
| cos < 0,80 | 45,3 % | 159.195 | 39,8 % | 41,7 % |

Cổng `cos < 0,90` **cắt 43 % chi phí** mà vẫn giữ toàn bộ dải 1–5 s. Corpus hợp
nhất còn ~2,4–2,5× thay vì 3,52×.

**Cảnh báo trung thực về cổng này:** `cos(A,B)` cao **không chứng minh** giữa A
và B không có gì. Một đồ hoạ nhấp nháy 1 giây giữa hai cảnh trường quay tĩnh cho
`cos(A,B)=0,99` mà vẫn nuốt mất một khoảnh khắc. Cổng cosine là **cách chia ngân
sách**, không phải bảo đảm đúng. 1 fps trải đều nghiêm ngặt an toàn hơn. Vì §5
cho thấy GPU rẻ, cổng chỉ đáng dùng khi **RAM/độ trễ** mới là ràng buộc — tức
sau khi P2 nói nó là ràng buộc.

### 3.2 Thí nghiệm còn thiếu — và nó là cổng go/no-go

Cosine thấp giữa A và B có **hai** cách giải thích, và số hiện có **không phân
biệt được**:

- **(a) Cắt cảnh cứng.** A là frame cuối shot 1, B là frame đầu shot 2. Giữa
  chúng **không có gì để mất** — 1 fps chỉ chèn thêm bản sao của shot 1 hoặc shot 2.
- **(b) Nội dung biến thiên liên tục.** Camera lia, người đi ngang, hành động
  diễn ra. Giữa chúng **có một trạng thái thị giác chưa từng vào corpus**.

Phân biệt (a) với (b) **bắt buộc phải giải mã frame ở giữa**. Đó là pilot **P0**
ở §7, và nó là điều kiện đủ để quyết. Không có P0 thì toàn bộ đề xuất này vẫn
đứng trên một suy luận, không đứng trên một số đo.

---

## 4. Bằng chứng phản biện: GT đã biết nằm ở đâu so với lưới BTC

10 khoảng GT do người chấm dựng trong `runs/blind_r1/judgements.jsonl` (6 câu đã
giải, một số câu có nhiều khoảng):

| câu | video | khoảng | rộng (frame) | giây | **#keyframe BTC bên trong** | #1 fps |
|---|---|---|---:|---:|---:|---:|
| r1q05 | L27_V014 | 7296–7383 | 88 | 3,5 | 1 | 4 |
| r1q09 | L27_V013 | 6152–6188 | 37 | 1,5 | 2 | 1 |
| r1q09 | L27_V013 | 6220–6278 | 59 | 2,4 | 2 | 3 |
| r1q06 | L26_V056 | 6296–6620 | 325 | 13,0 | 4 | 13 |
| r1q20 | L26_V004 | 5393–5520 | 128 | 5,1 | 2 | 5 |
| r1q19 | L27_V010 | 5474–5596 | 123 | 4,9 | 2 | 5 |
| **r3q05** | **L30_V044** | **480–526** | **47** | **1,9** | **0** | **2** |
| r3q05 | L30_V044 | 527–607 | 81 | 3,2 | 2 | 3 |
| r1q06 | L26_V056 | 6300–6629 | 330 | 13,2 | 4 | 14 |
| r1q09 | L27_V013 | 5050–5135 | 86 | 3,4 | 2 | 4 |

**9/10 khoảng có ít nhất một keyframe BTC. 1/10 không có** (r3q05, khoảng 1,9 s).

Hai cách đọc, phải nêu cả hai:

- Ủng hộ "giữ nguyên": tỉ lệ hụt ~10 %, khớp dự đoán lý thuyết ở §2.1 cho cửa sổ
  2–4 s.
- **Thiên lệch chọn mẫu, và nó nghiêm trọng:** 10 khoảng này đến từ đúng những
  câu **engine đã giải được**. Câu engine giải được là câu có keyframe bắt được
  cảnh — nên mẫu này **được chọn theo chính biến đang đo**. 19 câu chết không có
  GT nên không vào bảng. Con số 9/10 vì thế **không phải** ước lượng không thiên
  lệch của tỉ lệ phủ; nó là **chặn trên**.

Việc A2 trong brief tồn tại đúng để phá thiên lệch này, và nó **vẫn chưa chạy**.

---

## 5. Chi phí thật, theo số đã đo trong repo

Kích thước hợp nhất, tính chính xác trên `map-keyframes` thật:

| | frame |
|---|---:|
| `frame_idx` duy nhất của BTC | 176.707 *(177.321 dòng − 614 trùng trong cùng video)* |
| lưới 1 s | 467.727 |
| trùng `frame_idx` chính xác | 21.618 (4,62 % lưới 1 s) |
| **hợp nhất `BTC ∪ 1s`** | **622.816 = 3,52×** |
| hợp nhất có cổng `cos<0,90` (ước) | ~432.000 ≈ 2,4× |

| Hạng mục | Số | Nguồn |
|---|---|---|
| **GPU encode** | **~1–2 giờ** cho 467 k ảnh | 60–280 img/s so400m đo trên RTX 3060 (`netcafe_session_2026-08-07.md:72`); 5060 nhanh hơn |
| **Giải mã video** | 129,8 h video, phải đọc **mọi** frame (~11,7 M frame) | `decode_frames` đọc tuần tự; ước 2–4 h với 8 worker CPU, ~1 h nếu dùng NVDEC |
| **Đĩa (JPEG đầy đủ)** | ~76 GB | keyframe BTC 28,7 GB / 177 k ảnh → ~162 KB/ảnh |
| **Đĩa (JPEG 384², đủ cho encoder)** | ~16–21 GB | ~35–45 KB/ảnh |
| **RAM khi search** | load ~5,6 GB · peak ~11,4 GB (một corpus so400m); fusion 3 nhánh ~13 GB | ngoại suy tuyến tính từ `Problem.md` P2-07: 177 k dòng → load 1.585 MiB, peak 3.245 MiB |
| **Độ trễ** | arm2 434 ms → ~1,5 s; arm3 952 ms → ~3,3 s **nếu tuyến tính** | `B5_latency_1p9x_diagnosis.md` p50 nền sạch |

Hai chỗ con số trên **có thể sai lệch nhiều**, và cả hai đều đo được rẻ:

- **Độ trễ có thể tuyến tính ít hơn nhiều.** 177.321 × 1152 × 4 B = 817 MB phải
  quét mỗi arm mỗi câu — bài toán **nghẽn băng thông RAM**, không nghẽn FLOP.
  Phần 952 ms của arm3 có bao nhiêu là dịch `vinai` (không đổi theo N) và bao
  nhiêu là matmul (đổi theo N)? Chưa ai tách. Pilot **P2** tách được trong 15 phút.
- **RAM có thể tệ hơn tuyến tính.** 622 k `CorpusRow` dataclass là vài trăm MB
  object Python thuần, chưa tính `features`. P2 đo luôn.

**GPU không phải nút thắt. Giải mã, đĩa và di chuyển dữ liệu mới là.**

---

## 6. Bảy cái bẫy repo-cụ thể mà danh sách rủi ro chưa có

Danh sách rủi ro của bạn đúng và khá đủ ở tầng khái niệm. Bảy điều dưới đây chỉ
lộ ra khi đọc code, và **hai điều đầu là chặn kiến trúc**, không phải việc tinh
chỉnh.

### 6.1 ★ `arm1` (CLIP) **không mở rộng được** — embedding là của BTC

`data/aic_corpus/meta.json` **không có** `model_name`, không có `embed_space`.
Nó được dựng từ `data/clip-features-32-aic25-b1/` — **BTC encode, không phải ta
encode**. Muốn thêm frame vào không gian đó thì phải tái lập **chính xác**
checkpoint CLIP + tiền xử lý BTC đã dùng, mà ta không có văn bản nào nói đó là gì.

Hệ quả: corpus dense chỉ tồn tại được ở **arm2/arm3 (so400m)**. Nghĩa là RRF sẽ
fuse hai danh sách sinh từ **hai độ dày corpus khác nhau** — arm1 nhìn 177 k
frame, arm2/arm3 nhìn 622 k. Đây không phải lỗi chặn, nhưng nó **phá giả định
"các arm ngang vai" mà RRF k=3 đang đứng trên**, và số fusion 0,5040 được hiệu
chỉnh ở chế độ ngang vai. **Phải đo lại fusion, không được suy ra.**

### 6.2 ★ `concat_corpora` sẽ **từ chối** corpus dense qua đường `--manifest`

`backend/aic/corpus.py:376` raise khi một `video_id` xuất hiện ở hơn một batch —
đúng thiết kế, vì batch 2 của BTC phải có dải id rời. Corpus dense dùng **đúng
873 video_id cũ** → đường `--manifest` **đóng**.

Đường đúng: **gộp ở tầng map, không ở tầng batch.** Sinh
`map-keyframes-dense/{video}.csv` là **hợp** của lưới BTC và lưới 1 s, sắp theo
`frame_idx`, đánh lại `n` từ 1, kèm thư mục ảnh
`Key_Frame_dense/{video}/{n:03d}.jpg`. Làm vậy thì `embed_aic_keyframes.py` và
`build_aic_corpus.py` **chạy nguyên, không sửa một dòng** — chúng đọc
`KeyframeMap` chứ không đọc `os.listdir`. Đây là điểm tích hợp rẻ nhất và tận
dụng được toàn bộ code đã có test.

### 6.3 ★ Cổng parity **đã đỏ sẵn** — dedupe theo `(video_id, frame_idx)` sẽ hụt

`Plan32GB_5Tasks_Final_Report.md` §13: chạy thật trên 25 video → **72/122 khớp
offset 0, 50 lệch**. Lệch tập trung ở fps ≠ 25 (29,97 chỉ **20 %** khớp). Nguyên
nhân: `map-keyframes` BTC dùng `frame_idx = floor(pts_time × fps)`, và ở 29,97
tích rơi vào `x,99…` nên floor cắt mất một frame. Toàn kho: **29.845/177.321
dòng (16,8 %)**.

Hệ quả trực tiếp cho đề xuất: nếu frame dense ghi **chỉ số decoder thật** còn
frame BTC ghi **chỉ số floor**, thì với 16,8 % số dòng hai lưới **lệch nhau 1**,
và `dedupe theo (video_id, frame_idx)` **không nhận ra chúng là cùng một frame**
→ corpus có cặp trùng cách nhau 1 frame, và `slots.py` tiêu hai slot cho cùng
một ảnh.

Cách xử đúng — repo đã có sẵn khuôn: **ghi cả hai**. `frame_idx` theo **đúng quy
ước BTC** (`floor(pts×fps)`) để nộp và để dedupe; `pts_time` + chỉ số decoder
thật ghi **bên cạnh** để truy nguyên. `DecodedFrame` (`frames.py:151`) đã có
đúng ba trường này (`frame_idx`, `pts_time`, `nominal_time`) và
`keyframe_map.FrameIndexMode` đã có đúng hai chế độ. Đừng phát minh lại; đừng
đảo mặc định (B4 đã đóng — BTC tha ±1).

### 6.4 `DECODE_LEDGER` là **trong tiến trình**, sức chứa 50.000

`provenance.py:138` — `OrderedDict` trong RAM, LRU, không ghi đĩa. Frame dense
được decode trong một job batch hôm trước **không có** trong ledger của tiến
trình server đêm thi → `classify_frame` trả **`synthetic`**, và validator mặc
định (`decoded=None`) từ chối.

Cách xử của bạn ghi trong đề xuất là **đúng**: trước khi gói, decode lại chính
frame đó từ video thật trong tiến trình đang chạy, để `frames.py` gọi
`DECODE_LEDGER.attest`. Thêm hai điều bạn chưa nêu:

- Sức chứa 50.000 với LRU: nếu bước re-attest decode hàng loạt thì frame sớm bị
  **đẩy ra âm thầm**. Re-attest theo lô nhỏ, hoặc nâng capacity có chủ đích.
- **Tuyệt đối không** đăng ký `map-keyframes-dense` làm nguồn của tập `mapped`
  trong `validate_submission.py`. Làm vậy là tự cấp cho frame dense nhãn
  `mapped` — một lời khai sai với BTC, và nó vô hiệu hoá đúng cái cổng đang bảo
  vệ ta.

### 6.5 Lệch miền JPEG: keyframe BTC **đã nén**, frame ta decode thì **chưa**

Keyframe BTC là JPEG do BTC encode ở chất lượng nào đó (~162 KB/ảnh). Frame ta
decode ra là pixel thô. Trộn hai loại vào **một** ma trận cosine tạo ra một biến
gây nhiễu: nếu artifact JPEG dịch embedding dù chỉ chút, thì **frame dense và
frame BTC không còn ở cùng thang điểm**, và top-k sẽ thiên vị một loại một cách
hệ thống — hỏng đúng thứ RRF đang giả định. Đo được rẻ và dứt điểm: pilot **P1**.

### 6.6 `shot_id` phải hiệu chỉnh lại — nếu không `slots.py` dedupe sai

`SHOT_COS_BY_EMBED_SPACE` (`corpus.py:76`) hiệu chỉnh ngưỡng theo **không gian
nhúng**, nhưng ngưỡng đó cũng phụ thuộc **độ dày lấy mẫu**: frame kề nhau cách
1 s giống nhau hơn hẳn frame kề nhau cách 2,16 s, nên cùng ngưỡng 0,883 sẽ gom
ra số shot khác hẳn. Đây **đúng khuyết tật** đã làm so400m mất 0,2540 so với
0,2860 (−12,6 %). `slots.py` dedupe **theo shot**, nên gom sai shot làm hỏng đa
dạng hoá của cả 100 slot.

Bắt buộc: chạy `scripts/aic_reshot_corpus.py --sweep` trên corpus dense và ghi
ngưỡng mới, **trước** khi đo bất kỳ số điểm nào. Không có GPU cũng chạy được.

### 6.7 Phần cứng: máy 32 GB **không chạy được torch trên GPU**

`TRANG_THAI_DOI.md:28` — Core Ultra 5 125H + **Intel Arc, torch không chạy trên
GPU này**. Nên máy 32 GB **không encode được**: so400m trên CPU ước ~1 ảnh/s,
tức ~130 ngày cho 467 k ảnh. Không phải phương án.

Và video 77,3 GB đang ở máy 32 GB (`AIC_VIDEO_DIR=D:\AIC_Videos`), còn GPU thì ở
máy 5060. **Máy 5060 chưa có trong `TRANG_THAI_DOI.md`** — tài liệu đó tự nhận
là chủ sở hữu duy nhất của sự thật về đội, nên nó đang **cũ**. Ba điều cần biết
trước khi lên lịch bất cứ thứ gì:

1. **VRAM của 5060** — 8 GB hay 16 GB (bản Ti)? so400m@384 fp16 batch 32 vừa
   8 GB, nhưng phải chốt bằng số chứ không đoán.
2. **Máy 5060 có video chưa?** Nếu chưa: chép 77,3 GB (SSD 512 GB đã về tay
   nhưng lần đo 12/8 **chưa gắn**), hay tải lại từ Drive BTC?
3. **Đĩa trống trên máy 5060** — cần ≥100 GB nếu ghi JPEG đầy đủ, ~25 GB nếu ghi 384².

> Mẹo cắt chi phí di chuyển: nếu decode ở máy có video rồi **resize sẵn về 384²**,
> thì thứ phải chuyển sang máy GPU chỉ còn ~16–21 GB thay vì 77,3 GB. Đổi lại
> phải khoá thuật toán resize cho khớp processor của model — pilot **P1** đo luôn
> phần này.

---

## 7. Bốn pilot chạy được **trước 21/8** mà không đụng đường mặc định

Tổng chi phí < 3 giờ. Mỗi pilot có **quy tắc quyết định viết trước**, để không ai
nhìn số rồi mới nghĩ ra ngưỡng.

### P0 — Thăm dò "pixel mới" ★ **cổng go/no-go của cả đề xuất**

*Máy: 5060 (cần video + GPU). ~45 phút.*

Lấy mẫu **2.000 gap** phân tầng theo dải ở §3 (đều tay giữa 1–2, 2–3, 3–4, 4–5,
5–6, 6–7 s). Với mỗi gap: decode **frame giữa**, encode bằng so400m, tính
`cos(mid, A)` và `cos(mid, B)`.

Định nghĩa: **novelty = 1 − max(cos(mid,A), cos(mid,B))**.

| Kết quả | Nghĩa | Hành động |
|---|---|---|
| ≥ 25 % số gap có `max cos < 0,80` | Có **trạng thái thị giác chưa từng vào corpus** ở quy mô lớn | **Làm**, ưu tiên cao sau 21/8 |
| 10–25 % | Có thật nhưng mỏng | Làm **bản có cổng cosine**, chỉ dải 1–5 s |
| < 10 % | Gap chủ yếu là **cắt cảnh cứng**; 1 fps chỉ nhân bản | **Không làm.** Đổ giờ vào A2/A3/ASR |

Đây là thí nghiệm phân biệt (a) với (b) ở §3.2. Không có nó, mọi con số khác
trong tài liệu này đều chỉ là gợi ý.

### P1 — Parity + lệch miền JPEG (một mũi tên ba đích)

*Máy: 5060 hoặc 32 GB (cần video + ảnh keyframe BTC). ~30 phút, GPU nhẹ.*

Lấy 500 keyframe BTC trải đều 4 mức fps. Decode **đúng `frame_idx` của chúng** từ
video, rồi so:

1. **Pixel:** `frames.keyframe_parity` — đã có sẵn, đã dùng ở B4. Kỳ vọng tái lập
   72/122 và mẫu lệch ở 29,97.
2. **Embedding:** encode ảnh JPEG BTC và ảnh vừa decode, đo cosine.
   - `cos > 0,98` → **không có lệch miền**, trộn hai nguồn an toàn.
   - `cos < 0,95` → lệch miền thật; **phải re-encode cả corpus từ frame decode**
     (đắt gấp bội), hoặc **nén JPEG frame dense cùng chất lượng BTC** trước khi encode.
3. **Tiền xử lý:** so embedding của đường "decode → resize 384 → encode" với
   đường "decode → encode (processor tự resize)". Nếu lệch, chốt một đường và ghi
   vào `meta.json`.

P1 rẻ, và nó đóng luôn rủi ro #5 trong danh sách của bạn ("embedding và frame ID
không khớp").

### P2 — Thử tải tổng hợp: RAM + độ trễ ở 3,5× — **không cần GPU, không cần video**

*Máy: 32 GB. ~15 phút.*

`np.tile` `features.npy` lên 3,5×, sinh `rows.jsonl` giả tương ứng, nạp qua
**chính `load_corpus`**, chạy 30 query, đo `PeakWorkingSetSize` và p50.

Quyết định trước: **p50 fusion ≤ 3.000 ms và peak ≤ 20 GB** thì corpus dày dùng
được nguyên. Vượt → chuyển sang **coarse BTC → dense rerank** (chỉ nạp phần dense
của top-50 video).

Đây là pilot đáng làm **trước tiên**: rẻ nhất, không cần gì, và nó đóng hai trong
sáu rủi ro bạn liệt kê mà không tiêu một giây GPU nào.

### P3 — Pilot 20 video: thông lượng giải mã + dung lượng thật

*Máy: máy nào có video. ~30 phút.*

20 video trải đủ 4 mức fps. Đo: giây tường / giờ video, KB/ảnh ở JPEG đầy đủ và
ở 384², và **đếm frame theo từng video** so với `floor(duration)` kỳ vọng.

Đây là chỗ bắt lỗi "decode thiếu mà không báo" trong danh sách của bạn: **cổng
đếm theo từng video, fail-closed**, không phải một tổng cuối chạy.

---

## 8. Phân việc — nếu quyết làm sau 21/8

**Trước 21/8 (không thay đổi hàng đợi brief):**

| Máy | Việc |
|---|---|
| 32 GB | **A1 diễn tập trọn đường nộp bài** giữ nguyên ưu tiên số 1. Xen P2 (15 phút) lúc chờ |
| 5060 | P0 + P1 (~1,5 h). Đây là đóng góp có giá trị nhất của máy này trước đợt 1 |
| 4 GB | P3 nếu có video; nếu không thì viết sẵn script gộp map + cổng đếm |

**Sau 21/8, chỉ nếu P0 xanh:**

| Bước | Máy | Giờ |
|---|---|---:|
| 1. Sinh `map-keyframes-dense` (hợp, `frame_idx` **quy ước BTC**, `n` đánh lại) | bất kỳ | 1 |
| 2. Decode + resize 384² theo cổng cosine, checkpoint theo video | 5060 (có video) | 3–5 |
| 3. Encode so400m (`--shard` để resume) | 5060 | 1–2 |
| 4. `build_aic_corpus` + **`aic_reshot_corpus --sweep`** hiệu chỉnh ngưỡng shot | 32 GB | 1 |
| 5. Đo: 100 query dev GT (**cổng chống hồi quy**) + 19 câu chết (**đếm video mới** — tín hiệu thật) | 32 GB | 2 |
| 6. Quyết `DEFAULT_ARMS` — **chỉ khi** có số, **không** trong tuần có đợt nộp | Leader | — |

Ràng buộc mang thẳng từ brief §5, vẫn còn hiệu lực: **không** tuyên bố thắng dựa
trên 6 câu blind GT (n=6); **không** tune ngưỡng trên n=1; **không** đổi
`DEFAULT_ARMS` trong tuần nộp bài.

---

## 9. Tái lập các số ở tài liệu này

Ba phép đo chạy 18/8 trên máy 4 GB, chỉ đọc `map-keyframes` và `data/aic_corpus`
(CLIP 512d, memmap — corpus so400m 1152d **không nạp nổi** trên 4 GB):

| § | Đo gì | Script | Cách |
|---|---|---|---|
| 2 | phân bố gap, thời lượng, fps | `runs/densify_probe/d1_grid_stats.py` | duyệt 873 CSV `map-keyframes` |
| 2.1 | phủ cửa sổ | `runs/densify_probe/d2_window_coverage.py` | 200 k mẫu ngẫu nhiên theo thời lượng, `bisect` trên `pts_time`, seed 1234 |
| 3, 3.1 | cosine kề nhau × gap, ngân sách | `runs/densify_probe/d3_adjacent_cos_budget.py` | `features.npy` memmap, chuẩn hoá lại theo lô 20 k |
| 5 | kích thước hợp nhất | inline trong §9 dưới | tập `frame_idx` ∩ tập `round(k×fps)` cho mọi giây |

```bash
.venv/Scripts/python.exe runs/densify_probe/d1_grid_stats.py
.venv/Scripts/python.exe runs/densify_probe/d2_window_coverage.py
.venv/Scripts/python.exe runs/densify_probe/d3_adjacent_cos_budget.py
```

Cả ba **chỉ đọc**, không ghi gì, chạy được trên máy 4 GB (d3 nạp corpus CLIP
512d bằng memmap; corpus so400m 1152d thì **không** nạp nổi ở 4 GB).

Số ở §4 đọc từ `runs/blind_r1/judgements.jsonl` (**chỉ đọc — file niêm phong,
không sửa một byte**). Số ở §5 và §6.3 trích từ `Problem.md` P2-07,
`B5_latency_1p9x_diagnosis.md`, `Plan32GB_5Tasks_Final_Report.md` §13,
`netcafe_session_2026-08-07.md:72`.

---

## 10. Trả lời trực tiếp từng rủi ro bạn liệt kê

| Rủi ro bạn nêu | Trạng thái sau khi đọc code |
|---|---|
| Lệch `frame_idx` do tự tính `t×fps` | ✅ Đúng lo. Nhưng **ngược lại**: phải ghi `frame_idx` theo **quy ước floor của BTC** để dedupe/nộp, và ghi chỉ số decoder + PTS **bên cạnh**. `DecodedFrame` đã có đúng ba trường. Xem §6.3 |
| 1 s vẫn bỏ lỡ moment ngắn | ✅ Đúng, và **nặng hơn bạn nghĩ với TRAKE**: cửa sổ 0,4 s thì 1 fps chỉ đạt 47,8 %. Giữ frame BTC là đúng; TRAKE phải đi đường filmstrip fps gốc |
| Frame mờ / mép shot | ✅ Đã có `aic_center_in_shot.py`. Nhưng nó **chỉ nằm trên đường CLI**, đường UI `/api/aic/export` không đi qua nó (brief A1) — frame dense làm chỗ hở này đắt hơn |
| Corpus phình → chậm, RAM | ⚠️ Đo được **trước** khi tốn GPU: pilot **P2**, 15 phút, không cần gì |
| Embedding ↔ frame ID lệch | ⚠️ Có thêm một dạng bạn chưa nêu: **lệch miền JPEG** (§6.5). Pilot **P1** |
| Provenance từ chối frame tự trích | ✅ Cách xử của bạn đúng. Thêm: ledger **capacity 50.000 LRU** (§6.4), và **đừng** đăng ký map dense làm tập `mapped` |
| Decode thiếu mà không báo | ✅ → **cổng đếm theo từng video, fail-closed**, đo trong P3 |
| Job dài crash | ✅ `embed_aic_keyframes.py` **đã resumable + `--shard`**. Bước decode cần checkpoint tương đương |
| Đĩa đầy | ✅ P3. Và cân nhắc **384² (~16–21 GB)** thay vì full-res (~76 GB) |
| GPU OOM | ⚠️ Chưa biết VRAM máy 5060 (§6.7) |
| I/O nghẽn, GPU idle | ✅ Đúng — §5 cho thấy **giải mã mới là nút thắt, không phải GPU** |
| Duplicate BTC ↔ 1 s | ⚠️ Trùng chính xác chỉ **4,62 %**; phần nguy hiểm là **lệch-1** ở 16,8 % dòng (§6.3) |
| Sai model/preprocessing | ✅ `meta.json` đã khoá `model_name` + `embed_space` + hash. **Nhưng arm1 CLIP không có** — và đó là lý do arm1 không densify được (§6.1) |

**Hai thứ thiếu hẳn trong danh sách:** arm1 không mở rộng được (§6.1), và
`concat_corpora` chặn đường `--manifest` (§6.2). Cả hai là chặn kiến trúc, không
phải chi phí.
