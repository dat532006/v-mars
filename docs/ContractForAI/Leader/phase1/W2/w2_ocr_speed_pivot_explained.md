# 📖 W2 OCR — Speed Pivot Giải Thích Chi Tiết (Q1-Q5)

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
   Bước 2b: Routing — nếu Latin conf cao thì tin Paddle;
            nếu không thì gọi VietOCR đọc lại (~30-50ms/box)
   │
   ▼
[Tầng 3] POST-PROCESS — normalize, unaccent, gazetteer correct
   Cost: nhỏ, ~1ms/record
```

Hiện tại 458s trên 1190 frames phân bổ xấp xỉ:

- **Tầng 1 detection:** ~60% wall time (≈275s)
- **Tầng 2 recognition:** ~30% (≈140s, trong đó VietOCR retry chiếm phần lớn)
- **Tầng 3 + I/O:** ~10% (≈45s)

Hiểu được "**detection là tầng đắt nhất**" → thấy ngay Q1 cho tiết kiệm lớn nhất.

---

## Q1 — `det_limit_side_len=960`

### Code hiện tại

[`pipelines/ocr_engine.py:64-69`](../../../../../pipelines/ocr_engine.py) không truyền `det_limit_side_len` → dùng default PaddleOCR (~1536).

```python
paddle_det = PaddleOCR(
    use_angle_cls=True, lang="en", use_gpu=False,
    enable_mkldnn=False,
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

## Q2 — `use_angle_cls=False`

### Code hiện tại

```python
paddle_det = PaddleOCR(
    use_angle_cls=True,   # ← bật angle classifier
    ...
)
```

### Sửa thành

```python
paddle_det = PaddleOCR(
    use_angle_cls=False,  # ← tắt
    ...
)
```

### Giải thích bằng ví dụ

PaddleOCR có **3 model tích hợp**:

1. **Detection** — tìm bbox
2. **Angle classifier** — quyết định bbox có bị xoay 180° không (chữ ngược)
3. **Recognition** — đọc chữ

Angle classifier là một CNN nhỏ chạy trên TỪNG box, quyết định "xuôi" hay "ngược". Mỗi box tốn ~1-2ms.

Với data của bạn — **video tin tức / vlog / quảng cáo** — 99% chữ là dòng ngang xuôi: subtitle, logo, banner, biển hiệu. Angle classifier gọi 2242 lần để trả lời "0°" 2242 lần. **Lãng phí.**

**Analogy:** Giống bật auto-rotate điện thoại trong khi đang đọc sách kê cố định trên bàn. Sensor quay liên tục dù bạn không hề xoay máy.

### Khi nào bật lại?

- Graffiti / chữ in chéo trên áo
- Biển hiệu nghiêng do góc quay camera (rare ở news)
- Logo xoay (rare)

Cho W2 sample data: tắt được. Nếu BTC ra dataset có nhiều text xoay → bật lại.

### Tiết kiệm thực tế

- ~2ms × 2242 box ≈ 4.5s lý thuyết
- Cộng với overhead per-frame angle batching → thực tế ~10% wall time
- **Tiết kiệm: ~30-40s**
- **350s → ~315s**

### Risk

- Text xoay >15° không đọc được đúng. Trên data hiện tại 0 case. Nếu sau xảy ra thì raw text sẽ ra ngược dạng "TSAFNIV" thay vì "VINFAST" → cười nhưng dễ phát hiện.

---

## Q3 — Drop bbox `w * h < 200`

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

## Q4 — Routing tighten

### Code hiện tại

[`pipelines/ocr_cascade.py:10-22`](../../../../../pipelines/ocr_cascade.py):

```python
def needs_vietocr(paddle_text, conf):
    if paddle_text and _LATIN_NUM.match(paddle_text):
        if (conf or 0) >= 0.95:
            return False   # Latin + conf ≥ 0.95 → tin Paddle
        return True        # Latin + conf < 0.95 → VietOCR retry
    return True            # Non-Latin → VietOCR
```

→ Bất kỳ Latin nào có conf < 0.95 đều bị retry. Threshold 0.95 quá nghiêm — chữ Latin rõ ràng cũng hiếm khi đạt 0.95.

### Sửa thành

```python
def needs_vietocr(paddle_text: str | None, conf: float | None) -> bool:
    """
    Routing Latin vs Vietnamese.
    - Latin + conf >= 0.90 + len >= 6  → tin Paddle (high signal)
    - Latin ngắn HOẶC conf thấp        → VietOCR retry
    - Non-Latin (có dấu hoặc ký tự lạ) → VietOCR
    """
    if paddle_text and _LATIN_NUM.match(paddle_text):
        if (conf or 0) >= 0.90 and len(paddle_text) >= 6:
            return False
        return True
    return True
```

### Giải thích bằng ví dụ

**Tại sao "len ≥ 6"?** Càng dài, càng khó sai. Paddle đọc nhầm 1 chữ trong "SUBSCRIBE" (9 chars) vẫn ra "SUBSCRBE" — gần đúng. Paddle đọc nhầm "VIB" (3 chars) thành "VIE" hoặc "VID" — sai hoàn toàn ở 1 chữ là sai 33%.

**Tại sao "conf ≥ 0.90"?** PaddleOCR confidence calibration:

- ≥ 0.95 thường là chữ in to, sạch — chắc chắn đúng
- 0.85-0.94 là vùng đa số case Latin rõ — đúng ~95% lần
- < 0.85 là vùng nhiễu — nên retry

### Concrete examples từ artifact OCRV4

| Box gốc | Paddle output | Conf | Old routing | New routing | Có cải thiện? |
|---|---|---|---|---|---|
| Logo "SUBSCRIBE FOR NEW VIDEOS" | "SUBSCRIBE FOR NEW VIDEOS" | 0.94 | retry VietOCR (mất 50ms) | **tin Paddle** (skip 50ms) | Tiết kiệm 50ms, vẫn đúng |
| Logo "TIMELINE COFFEE" | "TIMELINE COFFEE" | 0.92 | retry VietOCR | **tin Paddle** | Tiết kiệm 50ms |
| "Hanoi" | "Hanoi" | 0.91 | retry (len 5 < 6) | retry (len 5 < 6) | Không đổi (đúng) |
| Banner "HÙNG TRỌNG" | "HUNG TUYET" (paddle bóc dấu) | 0.87 | retry VietOCR | retry (conf < 0.90) | Không đổi (vẫn cố gắng) |
| "VIB" | "VIB" | 0.93 | retry | retry (len 3 < 6) | Không đổi (đúng vì 3 chars dễ sai) |
| Noise "li" | "li" | 0.82 | retry | retry | Không đổi (nhưng Q3 đã bỏ box này) |

→ **Q4 chỉ skip retry với Latin dài + conf cao = các case Paddle gần như chắc chắn đúng.** Không gây risk cho Vietnamese vì Vietnamese (có dấu) không match `_LATIN_NUM` → vẫn vào VietOCR.

**Analogy:** Bạn nhờ bạn A đọc thư trước. Nếu A nói "thư tiếng Anh dài, đọc rất rõ, chắc 92%" thì bạn không cần nhờ B đọc lại. Nếu A nói "chỉ 3 chữ, không chắc" thì mới nhờ B đối chiếu.

### Tiết kiệm thực tế

- Hiện tại 46.3% box vào VietOCR (1039/2242)
- Sau Q4, ước tính giảm xuống ~25-30% (mất Latin dài conf cao)
- Giảm ~360 lần VietOCR call × 40ms = ~14s
- Cộng giảm queue/batch overhead VietOCR ~20s
- **Tiết kiệm: ~30-40s**
- **280s → ~245s**

### Risk

- Có khả năng Vietnamese không dấu (PaddleOCR bóc) đạt Latin + conf cao → không retry → mất dấu vĩnh viễn. Ví dụ "HONG TUYET" (no dấu) có thể đạt conf 0.92 → skip VietOCR → bỏ qua khôi phục "HÙNG TUYẾT".
- **MITIGATION:** đây CHÍNH là vấn đề Re-review #6 §3.3 đã gọi tên — đẩy brand correction sang Retrieval Tier B (W3). OCR offline KHÔNG cần phải perfect cho Vietnamese unaccented; retrieval BM25 unaccent sẽ match được "hong tuyet" với query "hùng tuyết". Trade-off OK.

---

## Q5 — `enable_mkldnn=True` (OPT-IN qua env var)

### Code hiện tại

[`pipelines/ocr_engine.py:21,67`](../../../../../pipelines/ocr_engine.py):

```python
os.environ["FLAGS_use_mkldnn"] = "0"       # ← force tắt ở env
...
paddle_det = PaddleOCR(
    ...
    enable_mkldnn=False,                   # ← force tắt ở Python
    ...
)
```

### Sửa thành

```python
# Env: chỉ tắt nếu user không yêu cầu bật
_MKLDNN_ON = os.environ.get("VMARS_OCR_MKLDNN", "0") == "1"
os.environ["FLAGS_use_mkldnn"] = "1" if _MKLDNN_ON else "0"
...
paddle_det = PaddleOCR(
    ...
    enable_mkldnn=_MKLDNN_ON,
    ...
)
```

Chạy:

```bash
# Default — như cũ, tắt MKLDNN, an toàn
python pipelines/run_ocr.py

# Opt-in — bật MKLDNN để test
VMARS_OCR_MKLDNN=1 python pipelines/run_ocr.py
```

### Giải thích bằng ví dụ

**MKLDNN là gì?** = "Math Kernel Library for Deep Neural Networks" của Intel (giờ đổi tên oneDNN). Đây là **thư viện kernel CPU được tối ưu thủ công bằng assembly** cho các phép tính ma trận (conv, matmul, pool).

PaddleOCR có 2 chế độ chạy CPU:

1. **Default Eigen / OpenBLAS** — implementation generic, không tối ưu sâu cho CPU cụ thể
2. **MKLDNN** — dùng SIMD instructions (AVX2, AVX-512) của chip Intel/AMD modern

**MKLDNN nhanh hơn vì:** xử lý 8-16 phép cộng/nhân float trong 1 instruction CPU thay vì 1 phép. Conv layer (chiếm 80% compute của DBNet) nhanh 2-3× trên CPU Intel mới.

**Analogy:** Giống bật turbo trên xe. Có turbo thì nhanh gấp đôi. Nhưng turbo đời cũ (paddle versions cũ) từng bị overheat (OneDNN bug ở op `fused_conv2d`) → kỹ sư đã tắt nó.

### Tại sao "opt-in" thay vì bật mặc định?

Bug đã từng xảy ra ở paddle 2.5.x với `fused_conv2d`. Comment cũ [`ocr_engine.py:14`](../../../../../pipelines/ocr_engine.py) ghi "Tắt OneDNN trước khi import paddle". Multimedia engineer đã trải nghiệm crash thật.

Paddle 2.6.2 (đang dùng) **có thể** đã fix bug đó. Nhưng:

- Không có guarantee
- Mỗi máy CPU khác nhau (Intel gen 8 vs gen 12 vs AMD) reaction khác
- Cần test trước khi production

→ **Opt-in qua env var:** mặc định tắt (giữ behavior hiện tại an toàn), engineer có thể `VMARS_OCR_MKLDNN=1` để thử trên 50 frames. Nếu chạy mượt → bật ở batch job; nếu crash → tắt, không ai bị surprise.

### Tiết kiệm thực tế nếu work

- DBNet conv chiếm ~60% wall time
- MKLDNN tăng tốc conv 2-3× trên CPU modern
- Detection 275s × (1/2.5) ≈ 110s → tiết kiệm ~165s
- **Tiết kiệm: ~100-160s**
- **245s → ~85-145s**

### Risk

- Crash giữa batch → mất tiến độ. Mitigation: env var fallback + test nhỏ trước.
- Trên một số CPU cũ (Sandy Bridge trở về) không có AVX2 → MKLDNN slowdown thay vì speedup. Test trên CPU production trước.

---

## Tổng kết bằng bảng cụ thể

| Bước | Thay đổi | Loại | Hiệu quả thuần | Time sau bước | % giảm so 458s |
|---|---|---|---|---|---|
| Baseline | (hiện trạng) | — | — | **458s** | 0% |
| Q1 | `det_limit_side_len=960` | Detection speedup | -110s | **348s** | -24% |
| Q2 | `use_angle_cls=False` | Skip angle CNN | -35s | **313s** | -32% |
| Q3 | Drop box < 200 px² | Skip noise rec | -35s | **278s** | -39% |
| Q4 | Routing tighten 0.90 + len6 | Skip unneeded VietOCR | -35s | **243s** | -47% |
| Q5 (nếu pass test) | MKLDNN ON | Conv speedup | -130s | **~113s** | -75% |

**Sau Q1-Q4 (an toàn nhất):** 458s → **~245s**. Effort: ~2-3 giờ. CER kỳ vọng 28.5% (±0.5pp).

**Sau Q1-Q5 (kèm test MKLDNN):** 458s → **~110-150s** = về baseline cũ 336×336 nhưng GIỮ accuracy mới. Cùng số CER 28.3%.

---

## Cách review từng PR khi Multimedia gửi lên

Mỗi PR Multimedia gửi, Leader check như sau:

1. **PR Q1+Q2:** chỉ 2 dòng code. Họ phải show log time đo (`elapsed_time_sec` trong `ocr_run_manifest.json`) trước/sau. CER không được vượt 30%.

2. **PR Q3:** code thêm 2-3 dòng. Họ phải show: số records giảm bao nhiêu (manifest), CER trên GT 20 entry KHÔNG đổi (vì GT min 544 px² > 200).

3. **PR Q4:** sửa `needs_vietocr` (đồng thời đóng P0-C docstring drift). Họ phải show: `vietocr_coverage` giảm từ 46.3% xuống ~25-30%; CER tăng < 1pp; WER tăng < 2pp.

4. **PR Q5 (nếu chọn):** opt-in env var + test report trên 50 frames cho thấy không crash + benchmark time có/không MKLDNN. Có thể defer sang W3 nếu Multimedia ngại risk.

Stop bất kỳ bước nào nếu CER > 30% hoặc WER > 42% — như đã ghi trong contract §3.2.

---

## Checklist đo lường mỗi PR (template)

Để chuẩn hóa report, mỗi PR phải kèm bảng đo:

```markdown
### Q? — Measurement report

| Metric | Before | After | Δ |
|---|---|---|---|
| elapsed_time_sec (manifest) | 458s | ___ | ___ |
| total_ocr_records | 2242 | ___ | ___ |
| vietocr coverage | 46.3% | ___ | ___ |
| CER (raw) | 28.3% | ___ | ___ |
| CER (corrected) | 28.3% | ___ | ___ |
| WER (corrected) | 38.5% | ___ | ___ |
| Gazetteer gap | 0.0% | ___ | ___ |

Environment: `python pipelines/run_ocr.py --overwrite --recognizer cascade`
GT eval: `python pipelines/eval_ocr_cer.py data/eval/ocr_ground_truth.jsonl data/ocr/`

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

- Lý tưởng cho scale BTC, nhưng:
  - Cần contract riêng (Multimedia + Leader + Infra).
  - Cần test trên Colab/Kaggle.
  - Ảnh hưởng pipeline downstream (FAISS đã CPU).
- Tách W3.

---

## Liên kết

- Contract chính (BLOCKED verdict + scope decision): [`w2_ocr_consolidated_review_and_speed_pivot_contract.md`](./w2_ocr_consolidated_review_and_speed_pivot_contract.md)
- File code phải sửa:
  - [`pipelines/ocr_engine.py`](../../../../../pipelines/ocr_engine.py) — Q1, Q2, Q5
  - [`pipelines/ocr_cascade.py`](../../../../../pipelines/ocr_cascade.py) — Q3, Q4 (cùng đóng P0-C docstring)
- Eval reproducer: [`pipelines/eval_ocr_cer.py`](../../../../../pipelines/eval_ocr_cer.py)
- Artifact gốc test trong review: `C:\Users\Admin\Downloads\OCRV4.zip` (CER 28.3% / WER 38.5%)

---

*(Tài liệu bổ trợ — không tự ra quyết định. Quyết định và acceptance ở contract chính.)*
