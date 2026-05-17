# 🔤 M03 — OCR TIẾNG VIỆT

> **Layer:** Offline | **Priority:** P0 | **Tuần:** 2 | **Owner:** Multimedia Engineer

---

## 📌 MỤC ĐÍCH

Phát hiện và nhận dạng **chữ trong ảnh/video** — đặc biệt tiếng Việt có dấu. Rất quan trọng vì dữ liệu cuộc thi thường chứa biển hiệu, tin tức, bảng quảng cáo, phụ đề...

---

## 🔧 MODEL & PIPELINE

### 2-Stage OCR Pipeline

| Stage | Model | Vai trò | Ngôn ngữ |
|-------|-------|---------|----------|
| **Detection** | PaddleOCR DBNet | Phát hiện vùng chứa text (bounding box) | Language-agnostic |
| **Recognition** | VietOCR (Transformer) | Nhận dạng ký tự tiếng Việt có dấu | Tiếng Việt |

### Tại sao không dùng Tesseract?
- Tesseract kém tiếng Việt có dấu
- PaddleOCR + VietOCR là combo tốt nhất cho tiếng Việt (proven bởi các team AIC 2024)

### Flow xử lý

```
Keyframe images (từ M01)
  ↓
[1] PaddleOCR detect → list bounding boxes
  ↓
[2] Crop từng bbox → mini images
  ↓
[3] VietOCR recognize → raw text per bbox
  ↓
[4] Post-processing:
    - Unicode normalize (NFC)
    - Lowercase
    - Remove extra whitespace
    - Sửa lỗi OCR phổ biến (l→1, O→0, rn→m)
  ↓
[5] Lưu kết quả → JSON + insert database
  ↓
[6] Build BM25/FTS index cho text search
```

### Post-processing Vietnamese

```python
import unicodedata

def normalize_vietnamese(text: str) -> str:
    text = unicodedata.normalize('NFC', text)
    text = text.lower().strip()
    text = re.sub(r'\s+', ' ', text)
    return text
```

---

## 📁 INPUT / OUTPUT

### Input
```
data/frames/<video_id>/*.jpg
```

### Output
```
data/ocr/
├── video_001_ocr.json
├── video_002_ocr.json
└── ...
```

### OCR JSON format
```json
{
  "frame_id": "video_001_f0015",
  "ocr_results": [
    {
      "text": "ủy ban nhân dân",
      "normalized": "uy ban nhan dan",
      "bbox": [120, 30, 450, 80],
      "confidence": 0.92
    },
    {
      "text": "phường bình thọ",
      "normalized": "phuong binh tho",
      "bbox": [130, 85, 440, 120],
      "confidence": 0.87
    }
  ],
  "full_text": "ủy ban nhân dân phường bình thọ",
  "full_text_normalized": "uy ban nhan dan phuong binh tho"
}
```

---

## 🔍 SEARCH STRATEGY

| Phương pháp | Khi nào dùng | Ví dụ query |
|-------------|-------------|------------|
| **Exact match** | Query có keyword rõ | "UBND", "VTV" |
| **BM25 / FTS5** | Query chứa từ trong text | "biển hiệu nhà hàng" |
| **Fuzzy match** | OCR sai chính tả | "uỷ ban" vs "ủy ban" |
| **Unaccent search** | User không gõ dấu | "uy ban nhan dan" → match "ủy ban nhân dân" |

---

## 🔌 DEPENDENCIES

| Package | Ghi chú |
|---------|---------|
| `paddleocr` | `pip install paddleocr` |
| `paddlepaddle` | GPU: `pip install paddlepaddle-gpu` |
| `vietocr` | `pip install vietocr` |
| `Pillow` | Crop bbox images |

---

## ⚠️ RỦI RO & FALLBACK

| Rủi ro | Cách xử lý |
|--------|-----------|
| PaddleOCR cài khó trên Windows | Dùng Docker hoặc WSL |
| VietOCR nhận sai dấu | Dùng unaccent search bù; lưu cả raw + normalized |
| OCR chậm (mỗi frame ~0.5s) | Chỉ OCR keyframe (1/shot), batch processing, cache kết quả |
| Frame không có chữ → waste time | Pre-filter: skip frame có text detect < 1 bbox |

---

## ✅ TIÊU CHÍ HOÀN THÀNH

- [ ] Script `pipelines/run_ocr.py` chạy trên 10 video
- [ ] Detect được chữ Việt có dấu chính xác >80%
- [ ] JSON output đúng format
- [ ] BM25 search: query "UBND" → trả đúng frame
- [ ] Có resume + progress bar
- [ ] Có unaccent fallback search
