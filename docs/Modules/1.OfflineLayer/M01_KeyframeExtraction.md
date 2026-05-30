# 🎬 M01 — KEYFRAME EXTRACTION

> **Layer:** Offline | **Priority:** P0 | **Tuần:** 1 | **Owner:** Multimedia Engineer

---

## 📌 MỤC ĐÍCH

Tách các frame đại diện (keyframe) từ video gốc. Đây là bước **đầu tiên tuyệt đối** trong pipeline — mọi module khác đều phụ thuộc vào output của M01.

---

## 🔧 THUẬT TOÁN & CÔNG NGHỆ

### Chiến lược tách frame (Hybrid)

| Phương pháp | Công cụ | Khi nào dùng |
|-------------|---------|-------------|
| **Fixed-interval sampling** | ffmpeg | Mặc định: 1 frame/giây hoặc 1 frame/2 giây |
| **Scene-change detection** | PySceneDetect `ContentDetector` | Phát hiện cắt cảnh, đổi shot |
| **Adaptive** | PySceneDetect `AdaptiveDetector` | Video có camera chuyển động nhanh |
| **Dense motion sampling (Tier 0 – T0.3)** | ffmpeg uniform N fps | Bắt khoảnh khắc nhanh (va chạm/rẽ/chuyển làn) trong shot động — bổ sung cho câu truy vấn sự kiện |

> **🧩 Tier 0 – T0.3 (overlay, kích hoạt W4):** thêm *chế độ* dense sampling, KHÔNG thay mặc định. Quy tắc bắt buộc: **versioned/additive**, không `--force` overwrite frames/metadata/embeddings/FAISS index v001 đã có; chỉ tăng mật độ ở shot có chuyển động cao; đo số frame/giờ GPU trên sample trước khi cân nhắc chạy rộng. Định nghĩa Tier: `docs/RoadMap/MasterRoadMap.md` §"Nâng cấp Event/Temporal". Tier 1 (tracking M14 đọc các frame dày này) bắt đầu W5.

### Flow xử lý

```
Video MP4
  ↓
[1] ffmpeg: extract audio track → data/audio/<video_id>.wav
  ↓
[2] ffmpeg: fixed sampling 1fps → raw frames
  ↓
[3] PySceneDetect: detect scene boundaries → scene_list
  ↓
[4] Chọn representative frame mỗi scene (middle frame)
  ↓
[5] Resize → 2 versions:
    - Full: 336×336 (cho embedding OpenCLIP/SigLIP)
    - Thumbnail: 150×150 (cho UI grid)
  ↓
[6] Lưu metadata JSON: frame_id ↔ video_id ↔ timestamp ↔ shot_id
```

### Thông số mặc định

| Param | Giá trị | Ghi chú |
|-------|---------|---------|
| `sample_rate` | 1 fps | Có thể giảm 0.5fps nếu data quá lớn |
| `min_scene_len` | 15 frames | Tránh tách quá nhiều scene ngắn |
| `threshold` | 27.0 | ContentDetector threshold, tune theo dataset |
| `output_size_full` | 336×336 | Input size cho OpenCLIP ViT-L/14 |
| `output_size_thumb` | 150×150 | Hiển thị trên UI grid |

---

## 📁 INPUT / OUTPUT

### Input
```
data/raw/<release_id>/
├── video_001.mp4
├── video_002.mp4
└── ...
data/manifests/<release_id>_manifest.json
```

### Output
```
data/frames/
├── video_001/
│   ├── frame_0001_00.50s.jpg      # timestamp trong tên
│   ├── frame_0002_01.50s.jpg
│   └── ...
data/thumbnails/
├── video_001/
│   ├── thumb_0001.jpg
│   └── ...
data/audio/
├── video_001.wav
data/metadata/
├── video_001_frames.json          # mapping frame ↔ video ↔ timestamp
└── scenes.json                    # scene boundaries
```

### Metadata JSON format
```json
{
  "video_id": "video_001",
  "release_id": "sample_v001",
  "filename": "video_001.mp4",
  "source_url": "https://...",
  "license": "CC-BY",
  "duration": 125.4,
  "fps": 30.0,
  "total_frames_extracted": 63,
  "frames": [
    {
      "frame_id": "video_001_f0001",
      "timestamp": 0.5,
      "shot_id": "shot_001",
      "frame_path": "data/frames/video_001/frame_0001_00.50s.jpg",
      "thumbnail_path": "data/thumbnails/video_001/thumb_0001.jpg"
    }
  ]
}
```

---

## 🔌 DEPENDENCIES

| Dependency | Loại | Ghi chú |
|-----------|------|---------|
| ffmpeg | System binary | `apt install ffmpeg` hoặc `choco install ffmpeg` |
| PySceneDetect | Python package | `pip install scenedetect[opencv]` |
| OpenCV | Python package | Đi kèm scenedetect |
| Pillow | Python package | Resize ảnh |

---

## ⚠️ RỦI RO & FALLBACK

| Rủi ro | Cách xử lý |
|--------|-----------|
| Video quá dài (>1h) → quá nhiều frame | Giảm sample rate xuống 0.5fps, chỉ lấy scene representative |
| Disk đầy | Chỉ lưu scene-change frames, xóa fixed-interval duplicates |
| ffmpeg không cài được | Dùng OpenCV `cv2.VideoCapture` thay thế |
| Scene detect quá chậm | Dùng `ThresholdDetector` (nhanh hơn nhưng kém chính xác hơn) |

---

## ✅ TIÊU CHÍ HOÀN THÀNH

- [ ] Script `pipelines/extract_frames.py` chạy được trên 10 video mẫu
- [ ] Output đúng cấu trúc thư mục trên
- [ ] Metadata JSON đầy đủ mapping
- [ ] Metadata giữ `release_id`, `source_url`, `license`, `has_audio`
- [ ] Có progress bar (tqdm)
- [ ] Có resume: skip video đã xử lý
- [ ] Thumbnail hiển thị đúng trên UI
