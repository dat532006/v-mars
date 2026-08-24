# `runs/ocr/` — OCR cấp keyframe, gói bàn giao cho làn A

Sinh bởi [`scripts/aic_ocr_handoff.py`](../../scripts/aic_ocr_handoff.py).
Contract: [`21-8-24GB_OCR_Rerank_Density.md` §3.3–3.6](../../docs/Reports/21-8-24GB_OCR_Rerank_Density.md).
Máy chạy: RTX 4060 Laptop 8 GB (làn B). **Không file nào ở đây được ghi vào `backend/`.**

## Trạng thái: XONG — 873/873, 23/8/2026 09:44

```
videos      873 / 873          errors        0
keyframes   177 321 (expected == got, từng video một)
có chữ      164 625 (92,8%)    rỗng          12 696 (7,2%)
GPU time    35 557 s (9,9 h)   tốc độ cuối   4,98 kf/s
sha256      ocr_keyframes.jsonl  afee009ca0b5c8014a1942025eda52101ab5e5bb88d1850285cbc836f92e0b24
            ocr_manifest.jsonl   1a17c56a52d2a9ddb0def717aeb4eff7dbaaec2685f1d77d03b2978e751f93e8
```

Toàn vẹn đã kiểm riêng: 177 321 dòng, 873 video, mỗi video một khối liên tục
(không có append trùng), số dòng khớp `got` của manifest từng video, không thiếu
video nào. Kết quả nghiệm thu đầy đủ: [`HANDOFF_SUMMARY.txt`](HANDOFF_SUMMARY.txt).

## File

| File | Nội dung |
|---|---|
| `ocr_keyframes.jsonl` | một dòng một keyframe: `{video_id, n, frame_idx, text, conf, n_boxes}` |
| `ocr_manifest.jsonl` | cổng đếm theo từng video + `bytes_after` (nhật ký giao dịch, xem "Resume") |
| `ocr_meta.json` | engine, tham số, `argv`, `git_commit`, versions, `sha256` của hai file trên |
| `ocr_errors.jsonl` | lỗi từng frame. **Rỗng/vắng mặt là trạng thái đúng** |
| `run_*.log` | log chạy |

`n` là số thứ tự keyframe của BTC (khoá join với corpus), `frame_idx` là số frame
trong video gốc (dùng để nộp/truy nguyên). Keyframe không có chữ vẫn ghi một dòng
với `text: ""` — **vắng dòng nghĩa là chưa chạy**, khác hẳn chạy rồi mà không có chữ.

## Engine và ngưỡng

`paddleocr 2.10.0` (det PP-OCRv3 + rec PP-OCRv4, bộ **en**) → cascade → `vietocr`.
Luật định tuyến ở [`pipelines/ocr_cascade.py:12`](../../pipelines/ocr_cascade.py:12):
chữ Latin thuần **và** `conf ≥ 0.95` thì tin Paddle; còn lại đẩy sang VietOCR.
Tham số: `min_confidence=0.3`, `upscale=2.0`, `batch_size=16`, `recognizer=cascade`.

`conf` (trung bình các box giữ lại) và `n_boxes` được giữ nguyên để làn A **đặt
ngưỡng lọc rác mà không phải OCR lại**.

## Ba điều làn A cần biết trước khi index

1. **Khoá ở cấp keyframe**: `(video_id, n)`. Khuôn đúng để bắt chước là
   `backend/aic/objects.py`, không phải `media_info.py` (index theo video sẽ làm
   kênh OCR sụp về đúng tín hiệu media-info đã có).
2. **Hai phần ba văn bản không có dấu.** Đo trên toàn bộ artifact: trong 164 625
   dòng có chữ, **111 015 dòng (67,4%) là ASCII thuần**. Đây là hệ quả trực tiếp
   của ngưỡng 0.95 ở trên — Paddle đọc chắc chắn bằng bộ nhận dạng **tiếng Anh**
   thì không bao giờ đi qua VietOCR, mà chữ Latin không dấu luôn "chắc chắn".
   Cùng một banner: `L21_V001` n=17 ra `CẢNH BÁO SẠT LỞ NGUY HIỂM`, n=18 ra
   `CANH BAO ... SATLO NGUYIN HIEM`.

   > **Phải fold dấu ở cả hai phía** (query và OCR) khi chấm BM25. Khớp nguyên
   > văn một query tiếng Việt có dấu sẽ trượt 2/3 văn bản trong index này.
   > Nên chuẩn bị cho cả sai một ký tự: `L22_V029` n=51 ra `mozut`, n=52 ra
   > `mazut` — cùng một dòng chữ, hai frame liên tiếp.

3. **7,2% keyframe rỗng thật** (12 696 dòng), phần còn lại thường dính đồng hồ +
   logo đài — trên L21/L22/L26 gần như mọi frame đều có ticker (token `06` xuất
   hiện ở 93,4% số dòng của 20 video đầu), nhưng L25 rỗng tới 30%. Nghĩa là cổng
   "câu không có chữ thì kênh im lặng" **có** cơ sở dữ liệu để hoạt động, nhưng
   trên các batch tin tức thì vẫn phải lọc bằng `conf`/`n_boxes` hoặc dựa IDF.

## Resume và các cổng

Chạy lại đúng lệnh cũ là tiếp tục — video đã xong nằm trong `ocr_manifest.jsonl`.

- Mỗi dòng manifest ghi `bytes_after` = kích thước `ocr_keyframes.jsonl` sau khi
  video đó đã nằm chắc trên đĩa. Chết giữa chừng → lần chạy sau **cắt phần đuôi mồ
  côi** rồi làm lại video đó, nên không bao giờ nhân đôi dòng.
- Video nào `got != expected` **hoặc** `errors > 0` thì lần chạy sau **từ chối khởi
  động** (nó đã nằm trong danh sách "đã xong" nên nếu không chặn sẽ bị bỏ qua âm thầm).
  Xử: xoá dòng manifest + các dòng keyframe của video đó rồi chạy lại.
  Nới tạm bằng `--max-video-errors N` chỉ khi đã biết lỗi là gì.
- Ghi lại meta + sha256 mà không chạy OCR: `--finalize-only`.

## GPU

`VMARS_OCR_GPU=1`. `paddlepaddle-gpu 2.6.2` cần **cuDNN 8 + CUDA 11**, không dùng
được cuDNN 9 của torch. Runner tự nạp 5 thư mục DLL (`.deps/cudnn-8.6.0.163-cuda11/…/bin`,
`nvidia/{cublas,cuda_nvrtc,cuda_runtime}/bin`, `torch/lib` cho `zlibwapi.dll`) và
**dừng ngay nếu thiếu**. Ghi đè bằng `VMARS_OCR_DLL_DIRS`.

> Đêm 22/8 job đầu chạy 144 video trong 5 phút với `errors=100%`, `text` rỗng sạch,
> mà mọi cổng đếm vẫn xanh vì `expected == got`. Nguyên nhân: PATH thiếu cuDNN.
> Đó là lý do có preflight DLL và cổng `errors > 0` ở trên.

## Hai bản vá mà gói này phụ thuộc — đừng revert

Checkpoint 20 video đầu được sinh bằng hai bản vá đã **biến mất khỏi repo** (chỉ còn
lại hai file `.bak` trong `pipelines/`). Đã khôi phục và có test:

1. [`pipelines/ocr_utils.py`](../../pipelines/ocr_utils.py) · `load_frame_index` đọc
   được BTC `map-keyframes/<video>.csv`. Thiếu nó → mọi frame bị bỏ qua, `text` rỗng toàn bộ.
2. [`pipelines/ocr_cascade.py`](../../pipelines/ocr_cascade.py) · `vt_indices` đánh số
   theo box **được giữ lại**, không theo box thô. Thiếu nó → frame có box nhỏ bị bỏ
   sẽ crash, hoặc tệ hơn, ghi chữ của box này đè lên box khác.

Test: `pytest -q tests/test_ocr.py` (7 ca).
Kiểm chứng đã chạy: L21_V001 sinh lại bằng code đã vá cho **307/307 dòng trùng khít**
checkpoint cũ.

## Nghiệm thu — đã chạy, GATE GREEN

```bash
python scripts/aic_ocr_probe.py --out-dir runs/ocr --video L22_V029 --range 51-55
```

Gate q12 ([PlanSauDot1 §7.4](../../docs/Reports/PlanSauDot1.md)) đạt, đúng cửa sổ
keyframe đã dự đoán:

```
n=51  ... dầu hỏa còn 19.065 đông/lit ... dầu mozut còn 15.562 đông/kg
n=52  ... 84 đồng/lít), dầu mazut còn 15.562 đồng/kg (giảm 194 đồng/kg)
n=54  ... Cac mat hang dau co gia moi 15.560  19.060 đồng/lít
```

Chuỗi end-to-end của contract cũng bắt được: `L22_V022 n=149 · CHÙ CỪA HÀNG CAPE SHARK`.

**Chuỗi thứ hai của contract, `Chương trình: Trao kinh phí hỗ trợ`, không có trong
batch 1** — đã tìm trên đủ 177 321 dòng. Đây là chuyện của bộ dữ liệu, không phải
lỗi nhận dạng: bản thân `kinh phí` đọc đúng 7 lần (`L21_V012` n=206, `L22_V011`
n=99…), chỉ là luôn thuộc một bản tin khác. Contract dẫn hai chuỗi này theo id
`p1-23`/`p1-17` — id của gói mẫu, không phải id video batch 1 (`L##_V###`); chuỗi
CAPE SHARK tình cờ cũng phát trong batch 1 nên tìm thấy, chuỗi kia thì không.
Đã bỏ nó khỏi danh sách mặc định của probe để gate không đỏ vĩnh viễn vì một lý do
không liên quan tới OCR.
