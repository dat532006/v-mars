# 🎤 M04 — ASR (AUTOMATIC SPEECH RECOGNITION)

> **Layer:** Offline | **Priority:** P1 | **Tuần:** 3 | **Owner:** Multimedia Engineer

---

## 📌 MỤC ĐÍCH

Chuyển đổi âm thanh trong video thành text (transcript) kèm timestamps. Cho phép search theo nội dung **lời nói** trong video.

---

## 🔧 MODEL & PIPELINE

### Model chính: faster-whisper

| Model | VRAM | Tốc độ | Chất lượng | Khi nào dùng |
|-------|------|--------|-----------|-------------|
| `large-v3` | ~4GB | 1x | Tốt nhất | GPU 8GB+ |
| `medium` | ~2GB | 2x | Tốt | GPU 4-8GB |
| `small` | ~1GB | 4x | Khá | GPU yếu / CPU |

### Tại sao faster-whisper thay vì whisper gốc?
- Nhanh hơn **4x** nhờ CTranslate2 optimization
- Hỗ trợ int8 quantization → giảm VRAM
- API tương thích, dễ thay thế

### Flow xử lý

```
Audio track (từ M01: data/audio/*.wav)
  ↓
[1] Load faster-whisper model (large-v3)
  ↓
[2] Transcribe với language="vi" (auto-detect nếu đa ngôn ngữ)
  ↓
[3] Output: segments với start_time, end_time, text
  ↓
[4] Post-processing:
    - Unicode normalize (NFC)
    - Lowercase
    - Map segment timestamps → frame_ids (dùng metadata từ M01)
  ↓
[5] Lưu kết quả → JSON
  ↓
[6] Build BM25/FTS index cho transcript search
```

### Thông số

| Param | Giá trị | Ghi chú |
|-------|---------|---------|
| `model_size` | `large-v3` | Fallback: `medium` |
| `compute_type` | `float16` | Hoặc `int8` nếu GPU yếu |
| `language` | `vi` | Force Vietnamese, hoặc `None` cho auto-detect |
| `beam_size` | 5 | Default |
| `vad_filter` | True | Lọc khoảng im lặng, tăng tốc |

---

## 📁 INPUT / OUTPUT

### Input
```
data/audio/
├── video_001.wav
├── video_002.wav
```

### Output
```
data/asr/
├── video_001_transcript.json
├── video_002_transcript.json
```

### Transcript JSON format
```json
{
  "video_id": "video_001",
  "language": "vi",
  "segments": [
    {
      "start": 5.2,
      "end": 8.7,
      "text": "hôm nay chúng tôi đến thăm trường đại học bách khoa",
      "confidence": 0.91,
      "mapped_frames": ["video_001_f0005", "video_001_f0006", "video_001_f0007", "video_001_f0008"]
    },
    {
      "start": 10.1,
      "end": 14.5,
      "text": "đây là khu vực thí nghiệm của khoa công nghệ thông tin",
      "confidence": 0.88,
      "mapped_frames": ["video_001_f0010", "video_001_f0011", "video_001_f0012", "video_001_f0013", "video_001_f0014"]
    }
  ],
  "full_transcript": "hôm nay chúng tôi đến thăm trường đại học bách khoa. đây là khu vực thí nghiệm của khoa công nghệ thông tin."
}
```

---

## 🔌 DEPENDENCIES

| Package | Ghi chú |
|---------|---------|
| `faster-whisper` | `pip install faster-whisper` |
| `ctranslate2` | Auto-installed with faster-whisper |
| `ffmpeg` | Extract audio track (đã cài từ M01) |

---

## ⚠️ RỦI RO & FALLBACK

| Rủi ro | Cách xử lý |
|--------|-----------|
| Video không có audio | Skip, đánh dấu `has_audio: false` |
| Audio quá ồn | `vad_filter=True` + giảm beam_size |
| GPU OOM | Dùng `compute_type="int8"` hoặc model `medium` |
| Whisper hallucinate (lặp text) | Set `no_repeat_ngram_size=3`, `condition_on_previous_text=False` |
| ASR chậm (1 video 10 phút ~ 2-5 phút process) | Batch processing overnight, cache kết quả |

---

## ✅ TIÊU CHÍ HOÀN THÀNH

- [ ] Script `pipelines/run_asr.py` chạy trên 10 video
- [ ] Transcript tiếng Việt đọc được, đúng ~80%+
- [ ] Timestamps mapped đúng về frame_ids
- [ ] BM25 search: query "đại học bách khoa" → đúng video/frame
- [ ] Có resume + progress bar
