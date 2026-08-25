# Báo cáo kết quả Dense-1fps — Full 873 Videos

## 1. Tóm tắt trạng thái

Pipeline dense 1-fps đã hoàn thành thành công cho toàn bộ batch AIC.

- **Số video hoàn thành:** 873 / 873
- **Tổng số dense frame:** 470.804
- **Mô hình embedding:** `google/siglip2-so400m-patch14-384`
- **Embedding space:** `siglip2-so400m-patch14-384`
- **Số chiều embedding:** 1.152
- **Kiểu dữ liệu feature theo video:** `float16`
- **Quy tắc lấy frame:** `frame_idx = floor(t × BTC_fps)`
- **Tần suất lấy mẫu:** 1 frame/giây
- **Trạng thái tổng thể:** PASS

Pipeline giữ nguyên `frame_idx` theo quy ước BTC để phục vụ nộp bài và dedupe, đồng thời lưu riêng `decoded_frame_idx` và timestamp để truy nguyên frame decode thực tế.

## 2. Kiểm tra preflight

### GPU và mô hình

Pipeline được chạy trên NVIDIA GeForce RTX 4060 Laptop GPU với khoảng 8 GB VRAM.

- PyTorch CUDA: PASS
- Load SigLIP2-so400m trên GPU: PASS
- VRAM sau khi load model: khoảng 2,14 GB
- Encode trực tiếp frame decode trên GPU: PASS

### Kiểm tra decode

Đã smoke test trên các video có FPS khác nhau trước khi chạy full.

- 25 FPS: PASS
- 30 FPS: PASS
- 29,97 FPS: đã kiểm tra parity và tái lập đúng xu hướng đã biết của BTC

FPS trong production được lấy từ `map-keyframes` thông qua `video_fps()`, không lấy từ `cv2.CAP_PROP_FPS`.

### Kiểm tra JPEG-domain shift

100 BTC JPEG keyframes được so sánh với đúng frame tương ứng decode trực tiếp từ MP4 bằng cùng pipeline SigLIP2.

Kết quả:

- Số sample yêu cầu: 100
- Sample thành công: 100
- Sample lỗi: 0
- Median cosine similarity: **0,998451**
- Mean: 0,977402
- Min: 0,595273
- P05: 0,827569
- P95: 0,999400
- Max: 0,999700

Kết luận:

**RAW PIXEL PASS**

Do median cosine > 0,98, dense pipeline có thể encode trực tiếp pixel decode từ MP4 mà không cần JPEG re-encode trung gian.

## 3. Kiểm tra frame parity

### 25 FPS

- Số sample: 50
- Offset-0: 45
- Tỷ lệ offset-0: khoảng **90%**

Kết quả này gần với mức khoảng 92% đã được ghi nhận trước đó.

### 29,97 FPS

Đã kiểm tra trên 3 video:

- Video 1: 16% offset-0
- Video 2: 2% offset-0
- Video 3: 34% offset-0

Kết quả gộp:

- Offset-0: 26 / 150
- Tỷ lệ pooled offset-0: khoảng **17,3%**

Phần lớn các sample không ở offset-0 rơi vào offset `+1`, phù hợp với pattern đặc trưng của video 29,97 FPS và khá gần mức khoảng 20% được ghi nhận trước đó.

### 30 FPS

- Số sample: 50
- Offset-0: 44
- Tỷ lệ offset-0: khoảng **88%**

Nhìn chung parity theo FPS phù hợp với pattern kỳ vọng.

## 4. Các batch production

Do giới hạn dung lượng ổ đĩa, 873 video được xử lý theo nhiều batch và giữ lại artifact dense sau mỗi batch.

### Batch 1

- Video: 85
- Dense frame encode trong run: 74.884
- Throughput: 13,61 img/s
- Thời gian: 91,7 phút
- Trạng thái: PASS

### Batch 2

- Video encode trong run: 430
- Tổng video hoàn thành sau batch: 515
- Dense frame encode trong run: 248.526
- Throughput: 6,36 img/s
- Thời gian: 651,3 phút
- Trạng thái: PASS

### Batch 3

- Video encode trong run: 215
- Tổng video hoàn thành sau batch: 730
- Dense frame encode trong run: 71.413
- Throughput: 13,85 img/s
- Thời gian: 85,9 phút
- Trạng thái: PASS

### Batch 4

- Video encode trong run: 143
- Tổng video hoàn thành sau batch: **873**
- Dense frame encode trong run: 72.463
- Throughput: 13,90 img/s
- Thời gian: 86,9 phút
- Trạng thái: PASS

Pipeline có checkpoint/resume theo từng video. Các file `.npy` hoàn thành được giữ lại và validate trước khi xóa video nguồn để giải phóng dung lượng ổ đĩa.

## 5. Kiểm tra artifact dense cuối cùng

Kết quả cuối:

- **Video:** 873
- **Dense frame:** 470.804
- **Embedding dim:** 1.152
- **Per-video feature:** L2-normalized `float16`
- **Dense map:** đầy đủ theo từng video
- **Provenance:** đầy đủ theo từng video
- **Decode manifest:** đã sinh và validate

Count gate theo từng video kiểm tra:

`expected ≈ got ≈ npy_rows`

với tolerance tối đa ±1 frame ở cuối video.

Các batch production đã pass count gate và feature validation trước khi được đóng.

## 6. Build dense corpus

Dense corpus được build lại với metadata đúng:

- `model_name = google/siglip2-so400m-patch14-384`
- `embed_space = siglip2-so400m-patch14-384`

Thống kê corpus:

- **Rows:** 470.804
- **Videos:** 873
- **Dimension:** 1.152

Ở lần build đầu tiên, `model_name` và `embed_space` bị để trống, khiến downstream fallback sang legacy space `openai-clip-vit-b32`. Corpus sau đó đã được build lại với metadata SigLIP2 đúng trước khi chạy re-shot calibration.

## 7. Hiệu chỉnh re-shot threshold

Do dense 1-fps làm các frame kề nhau giống nhau hơn so với BTC keyframe spacing ban đầu, threshold shot cần được hiệu chỉnh lại.

Kết quả sweep:

| Cosine threshold | Số shot | Shot/frame |
|---:|---:|---:|
| 0,960 | 150.227 | 0,319 |
| 0,970 | 174.271 | 0,370 |
| 0,975 | 192.102 | 0,408 |
| **0,980** | **215.868** | **0,459** |
| 0,985 | 247.633 | 0,526 |
| 0,990 | 290.027 | 0,616 |
| 0,995 | 346.999 | 0,737 |

Mục tiêu theo working plan:

- khoảng **0,456 shot/frame**
- tương đương khoảng 213k–215k shots

Điểm gần mục tiêu nhất:

- **Cosine threshold chọn: 0,980**
- **Số shot: 215.868**
- **Shot/frame: 0,459**

Kết quả này cũng phù hợp với dự đoán rằng threshold dense phải cao hơn threshold baseline 0,883.

## 8. Working result hiện tại

Trạng thái hiện tại:

- Full dense encode: **873 / 873 video**
- Tổng dense frame: **470.804**
- Model: `google/siglip2-so400m-patch14-384`
- Embed space: `siglip2-so400m-patch14-384`
- JPEG-domain median cosine: **0,998451**
- Raw pixel path: **PASS**
- 25 FPS parity: khoảng **90% offset-0**
- 29,97 FPS pooled parity: khoảng **17,3% offset-0**
- 30 FPS parity: khoảng **88% offset-0**
- Re-shot threshold chọn: **0,980**
- Số shot: **215.868**
- Shot/frame: **0,459**
- Dense corpus build: **PASS**

## 9. Bước tiếp theo

Phần dựng dense corpus và hiệu chỉnh threshold đã hoàn thành. Các bước còn lại gồm:

1. Apply/finalize re-shot với threshold `0,980`.
2. Chạy A/B:
   - arm2-dense so với baseline
   - arm3-dense so với baseline
3. Đánh giá 100-query regression gate và hard-query pool.
4. Đo latency và peak RAM.
5. Chuẩn bị artifact cuối gồm dense corpus, decode manifest, re-shot result và bảng A/B để chuyển sang máy 32 GB.