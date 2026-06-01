# 📖 W2 OCR — Kaggle/GPU Pivot Giải Thích Chi Tiết (Q1/Q3)

> **Mục đích:** Tài liệu bổ trợ cho [`w2_ocr_consolidated_review_and_speed_pivot_contract.md`](./w2_ocr_consolidated_review_and_speed_pivot_contract.md).
> Giải thích cụ thể từng hướng giảm thời gian trong §3 của contract — bằng ngôn ngữ thường ngày + ví dụ thật từ artifact OCRV4.
> **Audience:** Multimedia Engineer (thực thi), Leader (review), reviewer cross-role (hiểu bối cảnh).

---

## 0. Mental model — OCR pipeline đang chạy 3 tầng

Trước khi vào từng cái, cần hiểu pipeline như một dây chuyền nhà máy:

```
Frame ảnh (1280×720)
   │
   ▼
[Tầng 1] DETECTION — PaddleOCR DBNet
   "Tìm xem trong ảnh có những vùng nào chứa chữ?"
   Output: list bbox [x,y,w,h] cho mỗi vùng chữ
   Cost: ~180-300ms/frame ở HD CPU      ← TẦNG ĐẮT NHẤT
   │
   ▼
[Tầng 2] RECOGNITION — đọc chữ trong từng bbox
   Bước 2a: PaddleOCR built-in reader đọc trước (nhanh ~5-10ms/box)
   Bước 2b: Nếu chưa đủ tin cậy thì gọi VietOCR đọc lại (~30-50ms/box)
   │
   ▼
[Tầng 3] POST-PROCESS — normalize, unaccent, gazetteer correct
   Cost: nhỏ, ~1ms/record
```

Hiện tại 458s trên 1190 frames phân bổ xấp xỉ:

- **Tầng 1 detection:** ~60% wall time (≈275s)
- **Tầng 2 recognition:** ~30% (≈140s, trong đó VietOCR retry chiếm phần lớn)
- **Tầng 3 + I/O:** ~10% (≈45s)

Hiểu được "**detection là tầng đắt nhất**" → thấy ngay Q1 vẫn đáng giữ ngay cả khi chuyển sang Kaggle/GPU.

---

## Q1 — `det_limit_side_len=960`

> **Cập nhật Kaggle/GPU:** Q1 vẫn nên giữ trong W2. Trên GPU, detection không còn là bottleneck đau nhất như CPU, nhưng giới hạn `det_limit_side_len=960` vẫn giảm pixel, giảm VRAM, giảm noise box và phối hợp tốt với Q3.

### Code hiện tại

[`pipelines/ocr_engine.py:64-69`](../../../../../pipelines/ocr_engine.py) không truyền `det_limit_side_len` → dùng default PaddleOCR (~1536).

```python
paddle_det = PaddleOCR(
    lang="en",
    use_gpu=False,
    det_db_box_thresh=det_db_box_thresh,
    det_db_unclip_ratio=det_db_unclip_ratio,
    # ← thiếu: det_limit_side_len
)
```

### Sửa thành

```python
paddle_det = PaddleOCR(
    ...
    det_limit_side_len=960,   # ← thêm dòng này
)
```

### Giải thích bằng ví dụ thường ngày

DBNet là model deep learning. Trước khi đẩy ảnh vào model, PaddleOCR resize cạnh dài nhất xuống `det_limit_side_len`. Default 1536 → ảnh 1280×720 KHÔNG bị resize (vì 1280 < 1536) → DBNet xử lý nguyên 1280×720.

Nếu set 960:

- Cạnh dài 1280 → resize xuống 960
- Ảnh thành 960×540 (giữ aspect ratio)
- Số pixel: 1280×720 = **921,600 px** → 960×540 = **518,400 px**
- Giảm **44% pixel** → DBNet xử lý nhanh ~44%

**Analogy:** Giống như đọc một quyển sách photocopy thu nhỏ 75%. Chữ vẫn đọc được nếu nó đủ to ban đầu. Chỉ chữ siêu nhỏ (cỡ "nốt ruồi") mới bị thua.

### Cụ thể trên data của bạn

Lấy GT entry nhỏ nhất: `VIB` ở `video_006_f0007` có bbox `[476, 63, 32, 17]` → text cao **17px** ở 1280×720.

Sau khi resize xuống 960×540 (×0.75): text cao **~13px**. DBNet vẫn detect được text ≥10-12px. **An toàn.**

Nếu có text cao 8px (rất hiếm — watermark, fine print) → mất. Nhưng GT của bạn min 17px → 0 risk.

### Tiết kiệm thực tế

- Detection chiếm ~60% wall time (≈275s)
- Giảm 44% pixel ≈ giảm ~40% thời gian detection
- **Tiết kiệm: ~275s × 0.40 ≈ 110s**
- **458s → ~350s**

### Risk

- Text < 12px tuyệt đối không detect được. Trên data của bạn KHÔNG có. Trên BTC data thật có thể có (logo TV góc trên, code/số phụ). Cần monitor.

---

## Q3 — Drop bbox `w * h < 200`

> **Cập nhật Kaggle/GPU:** Q3 vẫn **cần** vì đây là chất lượng index/FTS, không chỉ speed. GPU có thể đọc box nhanh hơn, nhưng nếu để box noise đi vào OCR JSON và `ocr_fts`, retrieval sẽ bị nhiễu.

### Code hiện tại

[`pipelines/ocr_cascade.py:53-68`](../../../../../pipelines/ocr_cascade.py) `process_cascade_batch` — mọi box detect ra đều đi vào recognition pipeline:

```python
for i, item in enumerate(boxes_and_texts):
    box = item[0]
    text, conf = item[1]
    bbox_xywh = polygon_to_xywh(box, img.shape[1], img.shape[0])

    crop_meta.append(bbox_xywh)
    paddle_texts.append(text)
    paddle_confs.append(conf)
    # ← KHÔNG có size filter ở đây
```

### Sửa thành

```python
MIN_BOX_AREA = 200  # px² — chữ thật nhỏ nhất khoảng 20×12

for i, item in enumerate(boxes_and_texts):
    box = item[0]
    text, conf = item[1]
    bbox_xywh = polygon_to_xywh(box, img.shape[1], img.shape[0])

    # Q3: bỏ box quá nhỏ — gần như chắc là noise
    if bbox_xywh[2] * bbox_xywh[3] < MIN_BOX_AREA:
        continue

    crop_meta.append(bbox_xywh)
    ...
```

### Giải thích bằng ví dụ

DBNet rất "nhạy" — nó cũng đánh dấu các vệt nhỏ giống text như:

- Hoa văn áo
- Texture nền tường
- Phản chiếu trên kính
- Cạnh vật thể
- Logo nhỏ xíu ở góc

Các vùng này có dạng đường nét nhưng KHÔNG phải chữ thật. Box thường rất nhỏ (10×15, 8×20 px²).

Nếu để VietOCR đọc các box rác này:

- Tốn 30-50ms mỗi box
- Output text rác: "li", "—", "I", "s", "..."
- Vào FTS → noise records → query "li" match hàng ngàn frame vô nghĩa

**Analogy:** Bạn đang đọc một tờ báo, nhưng có người bắt bạn cũng phải đọc kỹ từng vết bút chì mờ, từng giọt cà phê trên giấy. Vô nghĩa và mất thời gian.

### Tại sao chọn ngưỡng 200 px²?

Phải verify trên GT của bạn:

| GT bbox | w | h | area | Pass? |
|---|---|---|---|---|
| `VIB` | 32 | 17 | **544** | ✅ |
| `Thời trang` | 186 | 47 | 8,742 | ✅ |
| `biển` | 224 | 77 | 17,248 | ✅ |
| `Cầu Gỗ` | 140 | 47 | 6,580 | ✅ |
| `20.000` | 266 | 86 | 22,876 | ✅ |

GT min = 544 px² (VIB logo) → ngưỡng 200 hoàn toàn an toàn. Có thể nâng lên 400 mà vẫn không mất GT entry nào.

### Tiết kiệm thực tế

- Manifest hiện 2242 records → ước tính 25-30% là noise nhỏ → drop ~600 box
- Mỗi box drop tiết kiệm: 5ms Paddle rec + 30ms VietOCR (nếu routing gọi) = ~20ms avg
- Tiết kiệm thuần: ~600 × 20ms = ~12s wall time + giảm noise vào FTS

Nhưng tác động lớn hơn ở chỗ: **giảm số crop preprocessing** (resize, sharpen, contrast ở [`ocr_preprocess.py`](../../../../../pipelines/ocr_preprocess.py)) và **giảm batch size cho VietOCR** → giảm memory pressure → CPU throughput tăng.

- **Tiết kiệm thực: ~30-45s**
- **315s → ~280s**

### Risk

- Trên BTC data thật, nếu có biển số xe hay code chữ nhỏ < 14px thì mất. Phải đo lại trên 50 frame mẫu của BTC khi data về.

---

## Tổng kết bằng bảng cụ thể

| Quyết định cũ | Với Kaggle/GPU | Còn cần không? |
|---|---|---|
| Q1 `det_limit_side_len=960` | GPU không còn bottleneck detection lớn như CPU, nhưng vẫn giảm pixel/VRAM/noise box | **Vẫn nên làm** |
| Q3 `MIN_BOX_AREA=200` | Vẫn giảm noise đi vào OCR JSON và FTS | **Cần**, vì là chất lượng index |

**Kết luận mới cho W2:** đường chính là Kaggle/GPU OCR artifact + local verify. CPU speed-pivot chỉ là fallback để không bị khóa nếu Kaggle/GPU unavailable.

**Kaggle/GPU pass** phải có `ocr_run_manifest.elapsed_time_sec`, notebook log, CER ≤ 30%, WER ≤ 42%, zip artifact verify local và build được OCR text index.

---

## Cách review từng PR khi Multimedia gửi lên

Mỗi PR Multimedia gửi, Leader check như sau:

1. **PR GPU + Q1:** họ phải show `VMARS_OCR_GPU=1` thật sự bật PaddleOCR/VietOCR GPU, Kaggle preflight pass và `ocr_run_manifest.json` ghi đúng device/elapsed.

2. **PR Q3:** code thêm 2-3 dòng. Họ phải show: số records giảm bao nhiêu (manifest), CER trên GT 20 entry KHÔNG đổi (vì GT min 544 px² > 200). Đây là gate chất lượng index.

3. **P0-C docstring truthfulness:** chỉ sửa docstring để ghi đúng threshold code hiện tại `0.95`; không đổi logic nếu chưa có benchmark riêng.

Stop bất kỳ bước nào nếu CER > 30%, WER > 42%, hoặc artifact Kaggle không verify lại được local — như đã ghi trong contract §3.2.

---

## Checklist đo lường mỗi PR (template)

Để chuẩn hóa report, mỗi PR phải kèm bảng đo:

```markdown
### OCR measurement report

| Metric | Before | After | Δ |
|---|---|---|---|
| path | CPU baseline | Kaggle/GPU hoặc CPU fallback | ___ |
| elapsed_time_sec (manifest) | 458s | ___ | ___ |
| total_ocr_records | 2242 | ___ | ___ |
| vietocr coverage | 46.3% | ___ | ___ |
| CER (raw) | 28.3% | ___ | ___ |
| CER (corrected) | 28.3% | ___ | ___ |
| WER (corrected) | 38.5% | ___ | ___ |
| Gazetteer gap | 0.0% | ___ | ___ |
| artifact local verify | n/a | PASS/FAIL | ___ |

Environment: `VMARS_OCR_GPU=1 python pipelines/run_ocr.py --overwrite --recognizer cascade` hoặc ghi rõ CPU fallback command.
GT eval: `python pipelines/eval_ocr_cer.py data/eval/ocr_ground_truth.jsonl data/ocr/`
Artifact verify: unzip `OCRV5.zip` → local `eval_ocr_cer.py` → `build_text_index.py`

Verdict: [ ] ACCEPT  [ ] REJECT  Notes: ___
```

---

## Phụ lục — Vì sao KHÔNG nên làm

### A. Quay lại 336×336

- Mất accuracy đã có (CER 28.3% → 36.1%).
- Sai bài học: vấn đề không phải HD, mà là **config bug**.

### B. RealESRGAN super-resolution

- Sai layer: bottleneck CER hiện tại là motion blur + ký tự dính, không phải resolution.
- Ngoài approved stack (`docs/Conventions/Rule.md` §2).
- +200-500ms per crop → đắt ngang VietOCR retry mà không cải thiện rõ.

### C. Multi-frame voting (IoU tracking) cho W2

- Hợp lý cho ACCURACY (W3) nhưng không giảm SPEED.
- Bottleneck W2 là time, không phải accuracy. Defer W3.

### D. VietOCR `vgg_transformer`

- Có thể cải thiện ~5-8% accuracy nhưng KHÔNG nhanh hơn.
- Đổi model cần benchmark riêng. W3 task.

### E. GPU enablement trong W2

- Đã được kéo vào W2 qua [`docs/Deployment/kaggle_ocr_runbook.md`](../../../../Deployment/kaggle_ocr_runbook.md).
- Không còn tách W3 nếu chỉ dùng Kaggle để tạo offline OCR artifact.
- Điều kiện bắt buộc: preflight CUDA, `VMARS_OCR_GPU`, manifest, CER/WER, zip verify local.
- Q1/Q3 là hai Q duy nhất còn trong W2 scope.
- Mọi OCR speed tweak khác muốn làm sau phải có contract/benchmark riêng.

---

## Liên kết

- Contract chính (BLOCKED verdict + scope decision): [`w2_ocr_consolidated_review_and_speed_pivot_contract.md`](./w2_ocr_consolidated_review_and_speed_pivot_contract.md)
- File code phải sửa:
  - [`pipelines/ocr_engine.py`](../../../../../pipelines/ocr_engine.py) — GPU flag, Q1
  - [`pipelines/ocr_cascade.py`](../../../../../pipelines/ocr_cascade.py) — Q3
  - P0-C docstring truthfulness cho `needs_vietocr` — sửa text khớp code, không đổi logic nếu chưa có benchmark riêng
- Eval reproducer: [`pipelines/eval_ocr_cer.py`](../../../../../pipelines/eval_ocr_cer.py)
- Kaggle runbook: [`docs/Deployment/kaggle_ocr_runbook.md`](../../../../Deployment/kaggle_ocr_runbook.md)
- Artifact gốc test trong review: `C:\Users\Admin\Downloads\OCRV4.zip` (CER 28.3% / WER 38.5%)

---

*(Tài liệu bổ trợ — không tự ra quyết định. Quyết định và acceptance ở contract chính.)*
