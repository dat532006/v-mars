# 🖼️ M06 — CAPTIONING

> **Layer:** Offline | **Priority:** P2 | **Tuần:** 5 | **Owner:** LLM/Agent Engineer

---

## 📌 MỤC ĐÍCH

Tạo mô tả text (caption) cho keyframe chọn lọc. Caption bổ sung thêm tín hiệu text cho BM25 search, đặc biệt với các scene không có OCR/ASR nhưng có nội dung phong phú.

---

## 🔧 MODEL & PIPELINE

### Model

| Model | VRAM | Chất lượng | Tốc độ |
|-------|------|-----------|--------|
| **BLIP-2** (Salesforce) | ~8GB | Tốt nhất | Chậm |
| Qwen2.5-VL 7B | ~8GB | Rất tốt, hỗ trợ tiếng Việt | Chậm |
| MiniCPM-V 2B | ~3GB | Khá | Nhanh |

### Chiến lược: KHÔNG caption toàn bộ

Caption rất tốn GPU. Chỉ caption:
1. **1 frame đại diện mỗi shot/scene** (từ scene detection M01)
2. **Top candidates sau retrieval** (online, real-time describe)

### Flow xử lý

```
Selected keyframes (1 per shot)
  ↓
[1] Load BLIP-2 hoặc Qwen2.5-VL
  ↓
[2] Generate caption: "Describe this image in detail"
  ↓
[3] Lưu caption text → JSON
  ↓
[4] Build BM25 index trên caption text
```

---

## 📁 OUTPUT

```json
{
  "frame_id": "video_001_f0015",
  "caption_en": "A group of three people standing in front of a government building with a Vietnamese flag on top",
  "caption_vi": "Một nhóm ba người đứng trước tòa nhà chính quyền có cờ Việt Nam trên nóc"
}
```

---

## ✅ TIÊU CHÍ HOÀN THÀNH

- [ ] Script `pipelines/run_caption.py` chạy trên shot representatives
- [ ] Caption mô tả đúng nội dung ảnh
- [ ] BM25 search trên caption trả kết quả hợp lý
- [ ] Có batch processing + progress bar
