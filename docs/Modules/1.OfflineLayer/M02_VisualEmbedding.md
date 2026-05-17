# 🧠 M02 — VISUAL EMBEDDING

> **Layer:** Offline | **Priority:** P0 | **Tuần:** 1 | **Owner:** AI Retrieval Engineer

---

## 📌 MỤC ĐÍCH

Chuyển đổi mỗi keyframe thành vector embedding trong không gian ngữ nghĩa chung (shared latent space) giữa text và image. Đây là **xương sống** của semantic search — text query được encode cùng không gian → cosine similarity → tìm frame gần nhất.

---

## 🔧 MODEL & CÔNG NGHỆ

### Multi-model Strategy

| Model | Vai trò | Dimension | VRAM | Fallback |
|-------|---------|-----------|------|----------|
| **OpenCLIP ViT-L/14** (LAION-2B) | Primary embedding | 768 | ~4GB | ViT-B/32 (512d, 1.5GB) |
| **SigLIP base-patch16-256** | Secondary embedding | 768 | ~3GB | Bỏ, dùng OpenCLIP đơn |

### Tại sao Multi-model?

- OpenCLIP mạnh về **scene understanding** tổng quát
- SigLIP mạnh hơn về **fine-grained visual details** và text matching
- Fusion 2 model tăng recall 5-10% (theo benchmark VBS teams)
- Nếu GPU yếu → chỉ dùng OpenCLIP, đủ tốt cho MVP

### Flow xử lý

```
Keyframe images (từ M01)
  ↓
[1] Load model OpenCLIP ViT-L/14
  ↓
[2] Batch encode: image → 768d vector (normalize L2)
  ↓
[3] Lưu embeddings → data/embeddings/openclip_<video_id>.npy
  ↓
[4] (Optional) Load SigLIP, repeat → siglip_<video_id>.npy
  ↓
[5] Build mapping: frame_id → embedding index
```

### Thông số

| Param | Giá trị | Ghi chú |
|-------|---------|---------|
| `model_name` | `ViT-L-14` | OpenCLIP model |
| `pretrained` | `laion2b_s32b_b82k` | Pretrained weights |
| `batch_size` | 32 | Giảm nếu OOM |
| `image_size` | 224×224 | Auto-resize bởi model |
| `normalize` | True | L2 normalize embeddings |
| `dtype` | float16 | Tiết kiệm RAM, đủ chính xác |

---

## 📁 INPUT / OUTPUT

### Input
```
data/frames/<video_id>/*.jpg       # Keyframes từ M01
data/metadata/*_frames.json        # Frame metadata từ M01
data/manifests/<release_id>_manifest.json
```

### Output
```
data/embeddings/
├── openclip/
│   ├── video_001.npy              # shape: (N_frames, 768)
│   ├── video_002.npy
│   └── frame_metadata.json        # mapping index → frame_id/video_id/timestamp/release_id
├── siglip/                        # (optional, nếu multi-model)
│   ├── video_001.npy
│   └── frame_metadata.json
└── combined/
    └── all_openclip.npy           # Merged all videos, cho FAISS
```

---

## 🔍 TEXT ENCODING (ONLINE)

Khi user nhập query text, cùng model được dùng để encode text:

```python
import open_clip

model, _, preprocess = open_clip.create_model_and_transforms('ViT-L-14', pretrained='laion2b_s32b_b82k')
tokenizer = open_clip.get_tokenizer('ViT-L-14')

text = tokenizer(["a person riding a motorbike"])
with torch.no_grad():
    text_features = model.encode_text(text)
    text_features /= text_features.norm(dim=-1, keepdim=True)

# Cosine similarity
similarities = text_features @ image_features.T
top_indices = similarities[0].topk(20).indices
```

---

## 🔌 DEPENDENCIES

| Package | Version | Ghi chú |
|---------|---------|---------|
| `open_clip_torch` | ≥2.24.0 | `pip install open-clip-torch` |
| `torch` | ≥2.0 | CUDA support |
| `numpy` | ≥1.24 | Embedding storage |
| `Pillow` | ≥10.0 | Image loading |

---

## ⚠️ RỦI RO & FALLBACK

| Rủi ro | Cách xử lý |
|--------|-----------|
| GPU OOM với ViT-L/14 | Giảm batch_size → 8 hoặc dùng ViT-B/32 |
| Không có GPU | Chạy trên CPU (chậm ~10x) hoặc dùng Google Colab |
| Embeddings file quá lớn | Dùng float16, hoặc PCA giảm chiều |
| Model download chậm | Cache model tại `~/.cache/huggingface/` |

---

## ✅ TIÊU CHÍ HOÀN THÀNH

- [ ] Script `pipelines/run_openclip.py` chạy được
- [ ] Embeddings lưu đúng format `.npy`
- [ ] `frame_metadata.json` có `frame_id`, `video_id`, `timestamp`, `release_id`
- [ ] Text query → cosine similarity → top-K frames đúng
- [ ] Có batch processing + progress bar
- [ ] Có resume: skip video đã embed
- [ ] Benchmark: text → image retrieval recall@20 trên 20 queries
