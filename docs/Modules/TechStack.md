# 🔧 TECHNICAL STACK & REPOS THAM KHẢO

> Tài liệu giải thích **dùng gì, vì sao, và lấy từ đâu** cho từng module của V-MARS.

---

## 📌 NGUYÊN TẮC CHỌN CÔNG NGHỆ

1. **Không train model** — chỉ dùng pretrained, tối đa fine-tune nhẹ
2. **Proven in competition** — ưu tiên công cụ đã thắng tại VBS/AIC
3. **Tiếng Việt first** — ưu tiên tool hỗ trợ Vietnamese tốt nhất
4. **Chạy được trên 1 GPU 8-16GB** — team sinh viên, không có cluster
5. **Open-source + miễn phí** — không phụ thuộc license trả phí

---

## 🏆 REPOS SỬ DỤNG TRỰC TIẾP

### 1. `mlfoundations/open_clip` — Visual Embedding (M02)

| Item | Chi tiết |
|------|---------|
| **Link** | https://github.com/mlfoundations/open_clip |
| **Stars** | 10k+ |
| **Dùng làm gì** | Encode keyframe → vector 768d, encode text query → cùng không gian |
| **Model cụ thể** | `ViT-L-14` pretrained `laion2b_s32b_b82k` |
| **Cài đặt** | `pip install open-clip-torch` |

**Vì sao chọn OpenCLIP thay vì CLIP gốc (OpenAI)?**
- OpenCLIP train trên **LAION-2B** (2 tỷ ảnh) — lớn gấp 5x dataset CLIP gốc (400M)
- ViT-L/14 cho **recall cao hơn** CLIP gốc trên mọi benchmark (ImageNet, COCO, Flickr30k)
- Open-source hoàn toàn (MIT license), CLIP gốc của OpenAI hạn chế hơn
- Đây là model mà **VISIONE (VBS 2024 champion)**, **diveXplore**, **vitrivr** đều dùng
- Có sẵn text tokenizer → encode query tiếng Anh ngay

**Vì sao thêm SigLIP?**
- SigLIP dùng **sigmoid loss** thay contrastive loss → hiểu fine-grained details tốt hơn
- Fusion 2 model (OpenCLIP + SigLIP) tăng recall 5-10% theo benchmark các team VBS
- Nếu GPU yếu → bỏ SigLIP, chỉ dùng OpenCLIP là đủ cho MVP

---

### 2. `Breakthrough/PySceneDetect` — Keyframe Extraction (M01)

| Item | Chi tiết |
|------|---------|
| **Link** | https://github.com/Breakthrough/PySceneDetect |
| **Stars** | 5k+ |
| **Dùng làm gì** | Phát hiện scene change → tách keyframe thông minh thay vì fixed interval |
| **Cài đặt** | `pip install scenedetect[opencv]` |

**Vì sao không chỉ dùng ffmpeg 1fps?**
- ffmpeg 1fps tạo **quá nhiều frame trùng** (cùng 1 cảnh lặp lại 10-30 lần)
- PySceneDetect phát hiện **cắt cảnh thật** → mỗi scene chỉ cần 1 frame đại diện
- Giảm 50-70% số frame cần embed → tiết kiệm GPU + storage
- `ContentDetector` hoạt động tốt out-of-box, không cần tune nhiều

**Chiến lược hybrid:** ffmpeg 1fps (baseline) + PySceneDetect (scene boundaries) → merge unique frames

---

### 3. `PaddlePaddle/PaddleOCR` + `pbcquoc/vietocr` — OCR tiếng Việt (M03)

| Item | Chi tiết |
|------|---------|
| **Link PaddleOCR** | https://github.com/PaddlePaddle/PaddleOCR |
| **Link VietOCR** | https://github.com/pbcquoc/vietocr |
| **Stars** | PaddleOCR 45k+, VietOCR 500+ |
| **Dùng làm gì** | PaddleOCR detect vùng chữ → VietOCR nhận dạng tiếng Việt có dấu |
| **Cài đặt** | `pip install paddleocr paddlepaddle vietocr` |

**Vì sao combo 2 tool thay vì Tesseract?**
- Tesseract **rất kém** với tiếng Việt có dấu (ủy → uỳ, ướt → uot)
- PaddleOCR **DBNet** là text detector #1 thế giới (ICDAR benchmark)
- VietOCR dùng **Transformer** train riêng cho tiếng Việt → accuracy ~95% trên Vietnamese text
- Đây là combo mà **cả 3 team AIC 2024 top đầu** đều sử dụng
- Repo `bmd1905/vietnamese-ocr` đã wrapper sẵn combo này

---

### 4. `SYSTRAN/faster-whisper` — ASR (M04)

| Item | Chi tiết |
|------|---------|
| **Link** | https://github.com/SYSTRAN/faster-whisper |
| **Stars** | 13k+ |
| **Dùng làm gì** | Chuyển audio → text transcript tiếng Việt + timestamps |
| **Model** | `large-v3` (best) hoặc `medium` (fallback) |
| **Cài đặt** | `pip install faster-whisper` |

**Vì sao faster-whisper thay vì OpenAI Whisper gốc?**
- Nhanh hơn **4x** nhờ CTranslate2 (C++ inference engine)
- Hỗ trợ **int8 quantization** → giảm VRAM từ 10GB xuống 4GB
- API tương thích 100% → swap dễ dàng
- Có **VAD filter** tích hợp → skip khoảng im lặng, tăng tốc thêm 2x
- Whisper large-v3 hiểu tiếng Việt **tốt nhất** trong các ASR open-source

---

### 5. `ultralytics/ultralytics` — Object Detection (M05)

| Item | Chi tiết |
|------|---------|
| **Link** | https://github.com/ultralytics/ultralytics |
| **Stars** | 35k+ |
| **Dùng làm gì** | Detect người, xe, đồ vật → metadata filter |
| **Model** | YOLOv8m (balance) hoặc YOLOv8n (speed) |
| **Cài đặt** | `pip install ultralytics` |

**Vì sao YOLOv8 thay vì Grounding DINO?**
- YOLOv8 **nhanh hơn 100x** (ms vs seconds per image) → chạy offline batch cả trăm nghìn frame
- 80 COCO classes đủ cho competition (person, car, bike, dog, chair, tv...)
- Grounding DINO dùng **on-demand** cho specific queries (khi cần detect "biển hiệu UBND")
- YOLOv8 chạy được trên **CPU** nếu cần → không bắt buộc GPU

---

### 6. `AmenRa/ranx` — Score Fusion (M10)

| Item | Chi tiết |
|------|---------|
| **Link** | https://github.com/AmenRa/ranx |
| **Stars** | 1k+ |
| **Dùng làm gì** | Thư viện fusion chuyên dụng: RRF, CombSUM, CombMNZ... |
| **Cài đặt** | `pip install ranx` |

**Vì sao dùng ranx thay vì tự implement?**
- RRF tự implement chỉ ~10 dòng, **nhưng** ranx có thêm:
  - CombSUM, CombMNZ, ISR (nhiều chiến lược fusion khác)
  - Evaluation metrics tích hợp (precision, recall, MRR, MAP)
  - Export report
- Khi tune fusion weights, ranx giúp **benchmark nhanh** các chiến lược

---

## 📚 REPOS HỌC Ý TƯỞNG (KHÔNG FORK TRỰC TIẾP)

### 7. `aimh-lab/visione` — Học kiến trúc VBS Champion

| Item | Chi tiết |
|------|---------|
| **Link** | https://github.com/aimh-lab/visione |
| **Lý do không fork** | Java/Python mix, Docker phức tạp, UI riêng biệt |

**Học gì từ VISIONE?**
- ✅ **Text encoding strategy:** Encode visual features thành text → index bằng Lucene (nhanh + scale)
- ✅ **UI thi đấu:** Layout grid + query box + spatial sketch → tham khảo UX
- ✅ **Query logging:** Ghi log mọi search → phân tích sau thi
- ✅ **Multi-modal query:** Text + sketch + color + spatial → chúng ta học cách kết hợp
- ❌ Không dùng code trực tiếp vì kiến trúc khác stack

---

### 8. `chisngooo/Multimodal-Video-Retrieval-Engine` — Học pipeline AIC 2024

| Item | Chi tiết |
|------|---------|
| **Link** | https://github.com/chisngooo/Multimodal-Video-Retrieval-Engine-with-Vision-and-Text |
| **Lý do không fork** | Code structure không modular, thiếu VLM rerank + LLM query |

**Học gì từ NaiveNotNice AIC24?**
- ✅ **Full pipeline VN context:** OCR + ASR + CLIP + Captioning + Color detection — đúng context cuộc thi VN
- ✅ **Data processing flow:** Cách xử lý dữ liệu đài truyền hình/báo chí VN
- ✅ **Evaluation methodology:** Cách benchmark với query tiếng Việt
- ❌ Thiếu: LLM query understanding, VLM reranking, hybrid fusion, agent mode → chúng ta bổ sung

---

### 9. `trnKhanh/AIC24` — Tham khảo Team HCMUS

| Item | Chi tiết |
|------|---------|
| **Link** | https://github.com/trnKhanh/AIC24 |

**Học gì?**
- ✅ Cách tổ chức CLI tool cho pipeline
- ✅ Indexing strategy cho dữ liệu lớn
- ✅ Context xử lý dữ liệu tiếng Việt

---

### 10. `rom1504/clip-retrieval` — Học scaling embedding

| Item | Chi tiết |
|------|---------|
| **Link** | https://github.com/rom1504/clip-retrieval |

**Học gì?**
- ✅ Cách scale embedding computation lên **hàng triệu ảnh** (batch, SLURM)
- ✅ KNN service architecture (REST API serving FAISS)
- ✅ Frontend đơn giản cho search demo
- ❌ Thiếu: OCR, ASR, object, reranking → chỉ là toolkit embedding

---

## 🧠 MODELS — BẢNG TỔNG HỢP

| Module | Model | Source | VRAM | Fallback |
|--------|-------|--------|------|----------|
| M02 Visual | OpenCLIP ViT-L/14 | `open_clip_torch` | 4GB | ViT-B/32 (1.5GB) |
| M02 Visual 2 | SigLIP base | `google/siglip-base-patch16-256` | 3GB | Bỏ |
| M03 OCR Detect | PaddleOCR DBNet | `paddleocr` | 1GB/CPU | CPU mode |
| M03 OCR Recognize | VietOCR Transformer | `vietocr` | 1GB/CPU | CPU mode |
| M04 ASR | faster-whisper large-v3 | `faster-whisper` | 4GB | medium (2GB) |
| M05 Object | YOLOv8m | `ultralytics` | 2GB | YOLOv8n (0.5GB) |
| M06 Caption | BLIP-2 | `Salesforce/blip2` | 8GB | MiniCPM-V 2B |
| M08 LLM | Qwen2.5 7B / Gemini Flash | HuggingFace / API | 8GB/0 | Regex fallback |
| M11 VLM Rerank | Qwen2.5-VL 7B | HuggingFace | 8GB | MiniCPM-V 2B (3GB) |

**Tổng VRAM inference lần lượt (không song song):** 8-12GB
**Khuyến nghị GPU:** RTX 3060 12GB (tối thiểu) / RTX 4060 Ti 16GB (khuyến nghị)

---

## 📦 REQUIREMENTS.TXT (Approved Packages)

```
# Core
torch>=2.0
torchvision
numpy>=1.24
Pillow>=10.0
tqdm

# Visual Embedding
open-clip-torch>=2.24.0

# Keyframe Extraction
scenedetect[opencv]

# OCR
paddleocr
paddlepaddle-gpu  # hoặc paddlepaddle (CPU)
vietocr

# ASR
faster-whisper

# Object Detection
ultralytics

# Vector Search
faiss-cpu  # hoặc faiss-gpu
qdrant-client  # production

# Text Search & Fusion
ranx

# Backend
fastapi
uvicorn[standard]
python-multipart
pydantic
python-dotenv

# Query batch / submission adapters
pandas
openpyxl

# LLM/VLM (optional, install khi cần)
# transformers
# accelerate
# google-generativeai
```

> ⚠️ **Cấm `pip install` package ngoài danh sách này mà không được approve.** Xem `docs/Conventions/Rule.md`.

---

## 📦 FRONTEND (Approved Packages — `frontend/package.json`)

Registry chính thức cho dependency frontend (M12 SearchUI). UI Engineer không tự thêm lib ngoài danh sách này mà chưa được Leader approve (§ Rule.md).

```
# Runtime
react@^19
react-dom@^19
axios@^1            # API client
react-icons@^5      # icon set
react-player@^3.4   # W3 video preview (M2) — player play/pause/seek/scrub; named trong TaskBrief UI Task 3.7
mousetrap@^1.6      # W4 keyboard shortcuts (M12)
@types/mousetrap@^1.6 # W4 keyboard shortcuts types
react-window@^1.8   # W4 result grid virtualization (M12)
@types/react-window@^1.8
react-virtualized-auto-sizer@^1.0 # W4 auto sizer cho grid
@types/react-virtualized-auto-sizer@^1.0

# Build / Dev
vite@^8
@vitejs/plugin-react
typescript@~6
tailwindcss@^4 + @tailwindcss/vite
eslint + typescript-eslint + eslint-plugin-react-hooks + eslint-plugin-react-refresh
```

> **react-player@^3.4 (approved W3, 2026-06-08 — Leader).** Lib duy nhất được duyệt cho video playback; API v3 dùng native `<video>` (ref `HTMLVideoElement`, prop `src`, event `onTimeUpdate`/`onDurationChange`). Kéo theo `hls.js`/`dashjs` → cân nhắc code-split khi build cảnh báo chunk >500KB.
>
> **mousetrap@^1.6 (approved W4, 2026-06-13 — Leader).** Thư viện hỗ trợ keyboard shortcuts cho M12 SearchUI.
>
> **react-window@^1.8, react-virtualized-auto-sizer@^1.0 (approved W4, 2026-06-13 — Leader).** Thư viện virtualization cho ResultGrid 100+ items.
>
> ⚠️ **Cấm thêm dependency frontend ngoài danh sách này mà không được approve.**
