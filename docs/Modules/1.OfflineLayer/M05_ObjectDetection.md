# 🎯 M05 — OBJECT DETECTION

> **Layer:** Offline | **Priority:** P1 | **Tuần:** 3 | **Owner:** Multimedia Engineer

---

## 📌 MỤC ĐÍCH

Phát hiện và phân loại **đối tượng** trong mỗi keyframe: người, xe, động vật, đồ vật... Cho phép filter kết quả search theo object cụ thể (VD: "frame có 3 người và xe máy").

---

## 🔧 MODEL & PIPELINE

### Model

| Model | VRAM | Tốc độ | Classes | Khi nào |
|-------|------|--------|---------|--------|
| **YOLOv8m** | ~2GB | Nhanh | 80 COCO classes | Mặc định |
| YOLOv8n | ~0.5GB | Rất nhanh | 80 classes | GPU yếu |
| Grounding DINO | ~4GB | Chậm | Open-vocabulary | On-demand, query cụ thể |

### Flow xử lý

```
Keyframe images (từ M01)
  ↓
[1] Load YOLOv8m
  ↓
[2] Inference mỗi frame → detections
  ↓
[3] Trích xuất:
    - Object labels + counts
    - Bounding boxes
    - Confidence scores
    - Dominant colors (từ bbox crop)
  ↓
[4] Aggregate metadata per frame
  ↓
[5] Lưu → JSON + insert DB
```

### Dominant Color Extraction

```python
from collections import Counter
from PIL import Image
import numpy as np

def get_dominant_color(image_crop: Image, bins: int = 4) -> str:
    arr = np.array(image_crop.resize((50, 50)))
    # Quantize to color bins
    quantized = (arr // (256 // bins)) * (256 // bins)
    colors = quantized.reshape(-1, 3)
    # Map to color names
    counter = Counter([tuple(c) for c in colors])
    dominant = counter.most_common(1)[0][0]
    return rgb_to_name(dominant)  # "red", "blue", "white"...
```

---

## 📁 INPUT / OUTPUT

### Output JSON format
```json
{
  "frame_id": "video_001_f0015",
  "objects": [
    {"label": "person", "confidence": 0.95, "bbox": [100, 50, 300, 400], "color": "blue"},
    {"label": "person", "confidence": 0.91, "bbox": [350, 60, 500, 410], "color": "red"},
    {"label": "car", "confidence": 0.87, "bbox": [50, 200, 250, 350], "color": "white"}
  ],
  "summary": {
    "person": 2,
    "car": 1,
    "total_objects": 3,
    "dominant_colors": ["blue", "red", "white"]
  }
}
```

---

## 🔍 SEARCH STRATEGY

| Query | Filter logic |
|-------|-------------|
| "3 người" | `summary.person >= 3` |
| "xe máy đỏ" | `objects.label == "motorcycle" AND objects.color == "red"` |
| "không có người" | `summary.person == 0` |
| "đông người" | `summary.person >= 5` |

---

## 🔌 DEPENDENCIES

| Package | Ghi chú |
|---------|---------|
| `ultralytics` | `pip install ultralytics` (YOLOv8) |
| `Pillow` | Color extraction |

---

## ✅ TIÊU CHÍ HOÀN THÀNH

- [ ] Script `pipelines/run_objects.py` chạy trên 10 video
- [ ] Detect đúng person, car, motorcycle với confidence >0.5
- [ ] Filter: "2 người" → trả đúng frames
- [ ] Có resume + progress bar
