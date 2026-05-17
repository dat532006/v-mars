# AI Challenge HCMC 2026 — Research & Implementation Plan (Part 1/3)

> **Phần 1: Hiểu cuộc thi + Đánh giá thuật toán + Nghiên cứu repo GitHub**

---

# Phần 1. Hiểu biết về cuộc thi

## 1.1. AI Challenge TP.HCM 2026 là gì?

Cuộc thi do Sở KH&CN TP.HCM tổ chức, yêu cầu xây **trợ lý ảo thông minh** truy xuất thông tin chuyên sâu trong **dữ liệu lớn multimedia** (ảnh, âm thanh, văn bản). Thể thức tương tự **VBS** và **LSC** quốc tế.

## 1.2. Team Bảng A cần xây gì?

Một **hệ thống search engine multimedia** hoàn chỉnh:
- Pipeline xử lý video/ảnh/audio/text
- Vector search + keyword search + metadata filter
- UI thi đấu nhanh, hỗ trợ human-in-the-loop
- Agent mode cho hình thức thi tự động

## 1.3. Dữ liệu cần xử lý

| Loại | Chi tiết |
|------|---------|
| Video | MP4, cần tách keyframe/shot |
| Hình ảnh | JPG/PNG từ keyframe |
| Âm thanh | Audio track từ video → ASR |
| Văn bản | OCR trong ảnh, transcript, metadata |

## 1.4. Giống VBS/LSC ở điểm nào?

- **Known-Item Search (KIS)**: Tìm đúng 1 đoạn video/frame theo mô tả
- **Textual KIS**: Query bằng text tự nhiên
- **Thi live, tính điểm theo thời gian**: Nhanh + đúng = điểm cao
- **Human-in-the-loop**: Người dùng thao tác trên UI

## 1.5. Module kỹ thuật bắt buộc

1. Keyframe extraction
2. CLIP/OpenCLIP embedding + vector search
3. OCR tiếng Việt
4. ASR (Whisper)
5. Object detection
6. LLM query understanding
7. Hybrid search + score fusion
8. UI thi đấu

## 1.6. Chưa có thông tin chính thức

- Format dữ liệu 2026 cụ thể
- Metric chấm điểm, format nộp bài
- Có/không được dùng API ngoài khi thi
- Quy định hình thức thi tự động
- Cấu hình máy/chạy local hay server

> **Mốc quan trọng:** 25/6/2026 công bố yêu cầu sơ tuyển → đây là deadline điều chỉnh hệ thống.

## 1.7. Rủi ro lớn nhất

| Rủi ro | Mức |
|--------|-----|
| Không đủ GPU | Cao |
| CLIP hiểu tiếng Việt kém | Cao |
| UI lag khi thi live | Cao |
| Không rõ format nộp | Cao |
| Tích hợp trễ | Cao |
| Data quá lớn | Cao |

---

# Phần 1.2. Đánh giá thuật toán/plan đã có

## Tổng quan đánh giá

Plan đầu vào ban đầu trong `ai_challenge_2026_thuat_toan_plan.md` **rất tốt về mặt tổng thể** — đã bao phủ đúng pipeline hybrid multimodal retrieval. Bản plan mới nhất đã bổ sung thêm data manifest, scope filter, query batch, submission adapter và public/private score handling. Các điều chỉnh chính:

### Must-have (làm trước, tuần 1-2)

| Module | Lý do |
|--------|-------|
| Keyframe extraction (ffmpeg + PySceneDetect) | Nền tảng, không có thì không search được |
| OpenCLIP ViT-L/14 + FAISS | Xương sống semantic search |
| OCR tiếng Việt (PaddleOCR + VietOCR) | Dữ liệu VN rất nhiều chữ |
| FastAPI backend + basic UI | Cần demo sớm |

### Should-have (tuần 3-4)

| Module | Lý do |
|--------|-------|
| faster-whisper ASR | Đề có âm thanh |
| YOLOv8 object detection | Filter người/xe/đồ vật |
| LLM query decomposition | Truy vấn tiếng Việt phức tạp |
| Score fusion / RRF | Kết hợp nhiều tín hiệu |
| UI result grid + video preview | Thi live cần nhanh |

### Nice-to-have (tuần 5+)

| Module | Lý do |
|--------|-------|
| VLM reranking (Qwen2.5-VL) | Đưa kết quả đúng lên top |
| Captioning (BLIP-2) | Bổ sung text search |
| Visual similarity search | Cứu case KIS |
| Agent/auto mode | Chuẩn bị thi tự động |
| Knowledge graph | Mạnh nhưng tốn công |

### Lợi thế cạnh tranh lớn nhất

1. **LLM query decomposition tốt** → hiểu query tiếng Việt phức tạp
2. **VLM reranking** → đưa đáp án đúng từ top 100 lên top 5
3. **UI nhanh + keyboard shortcuts** → thao tác nhanh hơn đối thủ
4. **Hybrid fusion thông minh** → dynamic weight theo loại query

### Điều chỉnh so với plan cũ

- **Thêm SigLIP** bên cạnh OpenCLIP để multi-model fusion
- **Ưu tiên Qdrant hơn FAISS** cho production (metadata filter tốt hơn)
- **Dùng Qwen2.5-VL 7B** thay vì LLaVA cho reranking (mạnh hơn, hỗ trợ tiếng Việt tốt hơn)
- **Thêm BM25 search** song song vector search ngay từ đầu

---

# Phần 2. Repo GitHub / Dự án nghiên cứu

## Repo 1: VISIONE (VBS Champion 2024)

- **Link:** https://github.com/aimh-lab/visione
- **Chủ sở hữu:** AIMH Lab, ISTI-CNR (Ý)
- **Ngôn ngữ:** Python, Docker
- **Có demo:** Có (web UI)
- **Paper:** Nhiều paper tại MMM, VBS proceedings

**Dự án làm gì?** Hệ thống video retrieval tương tác đầy đủ, hỗ trợ text search, visual similarity, spatial query, sketch query. Encode visual features thành text index (Apache Lucene). **Vô địch VBS 2024**, top ở VBS 2023.

**Kiến trúc:** Keyframe → CLIP/ALADIN embedding → text encoding → Lucene index → web UI. Có OCR, object detection, color search.

| Tiêu chí | Điểm |
|----------|------:|
| Phù hợp AI Challenge 2026 | 9/10 |
| Dễ chạy lại | 7/10 |
| Dễ tích hợp | 6/10 |
| Giá trị học ý tưởng | 10/10 |
| Có thể dùng làm baseline | 7/10 |
| Giúp cạnh tranh giải | 9/10 |

**Kết luận:** Nên **fork/modify** hoặc **học ý tưởng kiến trúc**. Đặc biệt học cách encode features thành text index và UI thi đấu.

---

## Repo 2: clip-retrieval

- **Link:** https://github.com/rom1504/clip-retrieval
- **Stars:** ~2.8k
- **Ngôn ngữ:** Python
- **License:** MIT

**Dự án làm gì?** Toolkit end-to-end: compute CLIP embeddings → KNN indexing → REST API → simple UI. Hỗ trợ OpenCLIP, scale tới hàng tỷ data points.

| Tiêu chí | Điểm |
|----------|------:|
| Phù hợp AI Challenge 2026 | 7/10 |
| Dễ chạy lại | 9/10 |
| Dễ tích hợp | 9/10 |
| Giá trị học ý tưởng | 8/10 |
| Có thể dùng làm baseline | 8/10 |
| Giúp cạnh tranh giải | 6/10 |

**Kết luận:** **Dùng trực tiếp** làm baseline embedding + indexing. Rất dễ bắt đầu.

---

## Repo 3: NaiveNotNice / Multimodal-Video-Retrieval (AIC 2024)

- **Link:** https://github.com/chisngooo/Multimodal-Video-Retrieval-Engine-with-Vision-and-Text
- **Chủ sở hữu:** Team NaiveNotNice (Việt Nam)
- **Ngôn ngữ:** Python

**Dự án làm gì?** Pipeline AIC 2024 đầy đủ: OCR + ASR + CLIP + Captioning + Object/Color detection. **Đây là repo gần nhất với yêu cầu AI Challenge 2026.**

| Tiêu chí | Điểm |
|----------|------:|
| Phù hợp AI Challenge 2026 | 10/10 |
| Dễ chạy lại | 7/10 |
| Dễ tích hợp | 8/10 |
| Giá trị học ý tưởng | 9/10 |
| Có thể dùng làm baseline | 9/10 |
| Giúp cạnh tranh giải | 8/10 |

**Kết luận:** **Fork/modify** — đây là baseline tốt nhất vì cùng cuộc thi, cùng context Việt Nam.

---

## Repo 4: vitrivr Stack

- **Link:** https://github.com/vitrivr
- **Chủ sở hữu:** University of Basel (Thụy Sĩ)
- **Components:** vitrivr-engine, Cottontail DB, vitrivr-ng (UI)

**Dự án làm gì?** Hệ thống multimedia retrieval open-source đầy đủ nhất. Hỗ trợ video, ảnh, audio, 3D. Query-by-sketch, query-by-example, keyword, semantic. Tham gia VBS nhiều năm. Dùng OpenCLIP + DinoV2 (2024).

| Tiêu chí | Điểm |
|----------|------:|
| Phù hợp AI Challenge 2026 | 8/10 |
| Dễ chạy lại | 5/10 |
| Dễ tích hợp | 4/10 |
| Giá trị học ý tưởng | 9/10 |
| Có thể dùng làm baseline | 5/10 |
| Giúp cạnh tranh giải | 7/10 |

**Kết luận:** **Học ý tưởng** về kiến trúc modular, query modes, Cottontail DB. Không nên fork trực tiếp (Kotlin/Java, phức tạp).

---

## Repo 5: trnKhanh/AIC24 (Team 51 HCMUS)

- **Link:** https://github.com/trnKhanh/AIC24
- **Chủ sở hữu:** Team 51 HCMUS (Việt Nam)

**Dự án làm gì?** CLI tool + pipeline xử lý, index và search video cho AIC 2024. Context Việt Nam, dữ liệu tiếng Việt.

| Tiêu chí | Điểm |
|----------|------:|
| Phù hợp AI Challenge 2026 | 9/10 |
| Dễ chạy lại | 6/10 |
| Dễ tích hợp | 7/10 |
| Giá trị học ý tưởng | 8/10 |
| Có thể dùng làm baseline | 7/10 |
| Giúp cạnh tranh giải | 7/10 |

**Kết luận:** **Học ý tưởng** + tham khảo cách xử lý dữ liệu Việt Nam.

---

## Repo 6: Multimodal-Video-Search (pouryahoseini)

- **Link:** https://github.com/pouryahoseini/Multimodal-Video-Search
- **Ngôn ngữ:** Python

**Dự án làm gì?** Zero-shot semantic video retrieval dùng **SigLIP + FAISS + Qwen2-VL**. Pipeline hiện đại nhất trong các repo tìm được.

| Tiêu chí | Điểm |
|----------|------:|
| Phù hợp AI Challenge 2026 | 8/10 |
| Dễ chạy lại | 8/10 |
| Dễ tích hợp | 8/10 |
| Giá trị học ý tưởng | 9/10 |
| Có thể dùng làm baseline | 7/10 |
| Giúp cạnh tranh giải | 7/10 |

**Kết luận:** **Học ý tưởng** SigLIP + Qwen2-VL pipeline. Có thể tích hợp module.

---

## Repo 7: RAG-Anything (HKUDS)

- **Link:** https://github.com/HKUDS/RAG-Anything

**Dự án làm gì?** Framework multimodal RAG hỗ trợ text, image, table, equation. VLM-enhanced query modes.

| Tiêu chí | Điểm |
|----------|------:|
| Phù hợp AI Challenge 2026 | 6/10 |
| Dễ chạy lại | 7/10 |
| Giá trị học ý tưởng | 8/10 |
| Có thể dùng làm baseline | 4/10 |

**Kết luận:** **Học ý tưởng** về multimodal RAG pipeline, VLM query modes.

---

## Repo 8: Grounded-SAM-2 (IDEA-Research)

- **Link:** https://github.com/IDEA-Research/Grounded-SAM-2

**Dự án làm gì?** Grounding DINO + SAM2: detect + segment + track objects trong video bằng text prompt.

| Tiêu chí | Điểm |
|----------|------:|
| Phù hợp AI Challenge 2026 | 7/10 |
| Dễ chạy lại | 7/10 |
| Giá trị học ý tưởng | 8/10 |
| Có thể dùng làm baseline | 3/10 |

**Kết luận:** **Học ý tưởng** open-vocabulary detection. Dùng Grounding DINO cho offline indexing.

---

## Công cụ hỗ trợ quan trọng

| Tool | Link | Vai trò |
|------|------|---------|
| PySceneDetect | github.com/Breakthrough/PySceneDetect | Keyframe extraction |
| faster-whisper | github.com/SYSTRAN/faster-whisper | ASR nhanh |
| WhisperX | github.com/m-bain/whisperx | ASR + word timestamps |
| PaddleOCR | github.com/PaddlePaddle/PaddleOCR | Text detection |
| VietOCR | github.com/pbcquoc/vietocr | Vietnamese text recognition |
| bmd1905/vietnamese-ocr | github.com/bmd1905/vietnamese-ocr | PaddleOCR + VietOCR combo |
| ranx | github.com/AmenRa/ranx | Score fusion / RRF |
| open_clip | github.com/mlfoundations/open_clip | OpenCLIP models |

---

# Phần 3-4. So sánh tổng hợp

## Bảng so sánh

| Dự án | Loại | Model chính | Video | OCR | ASR | Object | LLM/VLM | UI | Vector DB | Phù hợp |
|-------|------|------------|-------|-----|-----|--------|---------|----|-----------|---------:|
| VISIONE | VBS system | CLIP/ALADIN | ✅ | ✅ | ❌ | ✅ | ❌ | ✅ | Lucene | 9/10 |
| clip-retrieval | Toolkit | CLIP/OpenCLIP | ✅ | ❌ | ❌ | ❌ | ❌ | ✅ | FAISS | 7/10 |
| NaiveNotNice AIC24 | AIC system | CLIP | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | — | 10/10 |
| vitrivr | VBS system | OpenCLIP/DinoV2 | ✅ | ❌ | ❌ | ✅ | ❌ | ✅ | Cottontail | 8/10 |
| AIC24 HCMUS | AIC system | CLIP | ✅ | ✅ | ✅ | ✅ | ❌ | CLI | — | 9/10 |
| Multimodal-Video-Search | Pipeline | SigLIP/Qwen2-VL | ✅ | ❌ | ❌ | ❌ | ✅ | ❌ | FAISS | 8/10 |
| RAG-Anything | RAG framework | VLM | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | — | 6/10 |

## Top 5 repo đáng học nhất

1. **VISIONE** — Học kiến trúc VBS champion, UI thi đấu, text encoding strategy
2. **NaiveNotNice AIC24** — Học pipeline đầy đủ OCR+ASR+CLIP cho context Việt Nam
3. **Multimodal-Video-Search** — Học pipeline SigLIP + VLM hiện đại nhất
4. **clip-retrieval** — Học cách scale embedding + indexing production-grade
5. **vitrivr** — Học kiến trúc modular, multiple query modes

## Top 3 baseline tốt nhất

1. **NaiveNotNice AIC24** — Fork trực tiếp, cùng cuộc thi, cần thêm LLM query + VLM rerank + UI tốt hơn
2. **clip-retrieval** — Chạy nhanh, cần thêm OCR/ASR/object/UI
3. **VISIONE** — Docker-ready, cần customize cho tiếng Việt

## Top 3 ý tưởng kỹ thuật nên lấy

1. **Hybrid retrieval + dynamic weight theo loại query** (từ plan + VISIONE)
2. **VLM reranking top candidates** (từ Multimodal-Video-Search + Qwen2.5-VL)
3. **LLM query decomposition tiếng Việt** (từ RAG-Anything + AIC teams dùng Gemini)
