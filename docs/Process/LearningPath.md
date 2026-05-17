# 📚 LEARNING PATH — V-MARS Team

> **Source:** Plan P3 §9 + bổ sung resources cập nhật
> **Mục đích:** Mỗi thành viên có lộ trình học tập rõ ràng trong tuần đầu tiên (và tiếp tục song song phát triển)

---

## 🏗️ Leader / System Architect

### Tuần 1 — Nền tảng hệ thống

| Chủ đề | Resources | Output |
|--------|-----------|--------|
| FastAPI | [docs](https://fastapi.tiangolo.com/tutorial/) — Tutorial 1-3h | API skeleton chạy được |
| Docker + docker-compose | [Docker Compose Tutorial](https://docs.docker.com/compose/gettingstarted/) | `docker-compose up` 1 lệnh |
| SQLite → PostgreSQL | [SQLite FTS5](https://www.sqlite.org/fts5.html), [PostgreSQL FTS](https://www.postgresql.org/docs/current/textsearch.html) | Schema migration plan |
| Qdrant / FAISS | [Qdrant Quickstart](https://qdrant.tech/documentation/quick-start/), [FAISS wiki](https://github.com/facebookresearch/faiss/wiki) | Biết dùng cái nào khi nào |

### Đọc repos

| Repo | Học gì | Thời gian |
|------|--------|-----------|
| [VISIONE](https://github.com/aimh-lab/visione) | Docker setup, kiến trúc VBS champion, search modes | 2h đọc README + Docker |
| [NaiveNotNice AIC24](https://github.com/chisngooo/Multimodal-Video-Retrieval-Engine-with-Vision-and-Text) | Full pipeline, cách tổ chức code, FastAPI + Elasticsearch | 2h đọc code |

### Output 1 tuần
- [ ] Repo + docker-compose chạy được
- [ ] API `/api/search` trả kết quả mock
- [ ] SQLite DB schema tạo xong
- [ ] Mock endpoints query batch + submission validate/export xuất hiện trong Swagger

### Output 1 tháng
- [ ] Full system integration
- [ ] Benchmark suite chạy tự động
- [ ] CI/CD pipeline

---

## 🧠 AI Retrieval Engineer

### Tuần 1 — CLIP + Vector Search

| Chủ đề | Resources | Output |
|--------|-----------|--------|
| CLIP/OpenCLIP | [OpenCLIP README](https://github.com/mlfoundations/open_clip), [CLIP paper](https://arxiv.org/abs/2103.00020) | Hiểu contrastive learning, text-image matching |
| SigLIP | [SigLIP paper](https://arxiv.org/abs/2303.15343) | Hiểu sigmoid loss vs softmax |
| FAISS | [FAISS tutorial](https://github.com/facebookresearch/faiss/wiki/Getting-started), [Index types](https://github.com/facebookresearch/faiss/wiki/Faiss-indexes) | IndexFlatIP → IVFPQ |
| Cosine similarity | Khan Academy linear algebra (nếu cần) | Hiểu normalize + dot product |
| RRF (Reciprocal Rank Fusion) | [ranx docs](https://amenra.github.io/ranx/), [RRF paper](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf) | Implement RRF trong 20 dòng |

### Đọc repos

| Repo | Học gì | Thời gian |
|------|--------|-----------|
| [clip-retrieval](https://github.com/rom1504/clip-retrieval) | Scale embedding, KNN indexing, API serving | 2h chạy thử |
| [Multimodal-Video-Search](https://github.com/pouryahoseini/Multimodal-Video-Search) | SigLIP + Qwen2-VL pipeline hiện đại | 1h đọc code |

### Output 1 tuần
- [ ] Extract OpenCLIP embeddings cho 10 video
- [ ] FAISS index + text query → top-K frames
- [ ] Search endpoint hoạt động
- [ ] Search hỗ trợ filter `scope_id`/`video_ids`

### Output 1 tháng
- [ ] Multi-model fusion (OpenCLIP + SigLIP)
- [ ] RRF + dynamic weighting
- [ ] Benchmark p@10 > 0.5 trên 50 queries

---

## 🎬 Multimedia Processing Engineer

### Tuần 1 — Keyframe + Audio

| Chủ đề | Resources | Output |
|--------|-----------|--------|
| ffmpeg | [ffmpeg tutorial](https://ffmpeg.org/ffmpeg.html), `ffmpeg -i input.mp4 -vf fps=1 frame_%04d.jpg` | Extract frames, audio |
| PySceneDetect | [PySceneDetect docs](https://scenedetect.com/projects/Manual/en/latest/), [ContentDetector](https://scenedetect.com/projects/Manual/en/latest/api/detectors.html) | Scene detection + threshold tuning |
| OpenCV | `cv2.imread`, `cv2.resize`, SSIM comparison | De-duplicate frames |
| PaddleOCR | [PaddleOCR docs](https://github.com/PaddlePaddle/PaddleOCR), [Quickstart](https://paddlepaddle.github.io/PaddleOCR/en/ppocr/quick_start.html) | Text detection cơ bản |
| VietOCR | [VietOCR GitHub](https://github.com/pbcquoc/vietocr) | Vietnamese text recognition |

### Đọc repos

| Repo | Học gì | Thời gian |
|------|--------|-----------|
| [bmd1905/vietnamese-ocr](https://github.com/bmd1905/vietnamese-ocr) | PaddleOCR + VietOCR combo | 1h |
| [NaiveNotNice AIC24](https://github.com/chisngooo/Multimodal-Video-Retrieval-Engine-with-Vision-and-Text) | OCR + ASR pipeline thực tế | 2h |

### Output 1 tuần
- [ ] Script extract keyframes cho 10-20 video
- [ ] Frames + thumbnails + audio + metadata JSON
- [ ] `data/manifests/sample_manifest.csv` có source/license/has_audio
- [ ] Data sẵn sàng cho Retrieval Engineer

### Output 1 tháng
- [ ] Full preprocessing: frame + OCR + ASR + object
- [ ] Batch processing pipeline ổn định
- [ ] Data cho ~100 video

---

## 🖥️ Full-stack / UI Engineer

### Tuần 1 — React + Grid layout

| Chủ đề | Resources | Output |
|--------|-----------|--------|
| React + Vite | [Vite docs](https://vite.dev/guide/), [React docs](https://react.dev/learn) | Project setup |
| Tailwind CSS | [Tailwind docs](https://tailwindcss.com/docs) | Dark theme styling |
| CSS Grid | [CSS Grid guide](https://css-tricks.com/snippets/css/complete-guide-grid/) | Responsive grid layout |
| axios | [axios docs](https://axios-http.com/docs/intro) | API integration |
| Keyboard events | [Mousetrap.js](https://craig.is/killing/mice) | Keyboard shortcuts |

### Đọc repos

| Repo | Học gì | Thời gian |
|------|--------|-----------|
| [VISIONE demo video](https://drive.google.com/...) | UI thi đấu VBS, layout, interaction patterns | 30min xem video |
| [react-window](https://github.com/bvaughn/react-window) | Virtualized list/grid cho performance | 1h docs |

### Output 1 tuần
- [ ] Search box + grid hiển thị kết quả
- [ ] Click thumbnail → preview modal
- [ ] Search request gửi `filters.scope_id='all'`
- [ ] Responsive dark theme

### Output 1 tháng
- [ ] Full competition UI: keyboard shortcuts + submit + filters
- [ ] Video preview player
- [ ] < 200ms render time

---

## 🤖 LLM/Agent Engineer

### Tuần 1 — Prompt Engineering + Query Analysis

| Chủ đề | Resources | Output |
|--------|-----------|--------|
| Prompt engineering | [OpenAI Prompt Guide](https://platform.openai.com/docs/guides/prompt-engineering), [Anthropic Guide](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/overview) | Viết prompt parse query → JSON |
| Qwen2.5-VL | [Qwen2.5-VL docs](https://huggingface.co/Qwen/Qwen2.5-VL-7B-Instruct) | Hiểu VLM scoring |
| VBS/LSC papers | [VBS proceedings](https://videobrowsershowdown.org/), [LSC papers](https://lsc.dcu.ie/) | Query patterns từ cuộc thi quốc tế |
| JSON structured output | [Instructor library](https://github.com/jxnl/instructor) | Reliable JSON parsing |

### Đọc repos

| Repo | Học gì | Thời gian |
|------|--------|-----------|
| [RAG-Anything](https://github.com/HKUDS/RAG-Anything) | Multimodal RAG, VLM query modes | 1.5h |
| [LangChain agents](https://python.langchain.com/docs/concepts/agents/) | Agent planning patterns, tool calling | 2h |

### Output 1 tuần
- [ ] 50+ queries mẫu tiếng Việt trong `data/eval/queries.jsonl`
- [ ] Prompt template parse query → JSON (accuracy >75%)
- [ ] Có `kis|qa|temporal|unknown` và public/private score caveat
- [ ] Research notes về query patterns

### Output 1 tháng
- [ ] LLM query decomposition service
- [ ] VLM reranking pipeline
- [ ] Agent mode prototype

---

## 📖 Shared Resources (Tất cả đọc)

| Tài liệu | Bắt buộc | Khi nào |
|-----------|:--------:|---------|
| [VBS 2024 proceedings](https://videobrowsershowdown.org/) | ✅ | Tuần 1 |
| [CLIP paper](https://arxiv.org/abs/2103.00020) | ✅ | Tuần 1 |
| [AIC 2024/2025 reports](https://aichallenge.hochiminhcity.gov.vn/) | ✅ | Tuần 1 |
| `docs/VibeCode.md` | ✅ | Ngày 1 |
| `docs/Modules/ModuleOverview.md` | ✅ | Ngày 1 |
| `docs/Modules/TechStack.md` | ✅ | Ngày 1 |
| `docs/Architecture/api_contract.md` | ✅ | Ngày 1 |
| `docs/Data/data_pipeline.md` | ✅ | Ngày 1 |
| `docs/Data/query_batch_workflow.md` | ✅ | Trước khi chuẩn bị sơ tuyển |
| `docs/Competition/submission_strategy.md` | ✅ | Trước khi mock submit |
