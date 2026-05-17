# AI Challenge HCMC 2026 — Research & Implementation Plan (Part 3/3)

> **Phần 3: Roadmap + Learning path + Deliverables + Rủi ro + Kết luận**

---

# Phần 8. Roadmap triển khai (Team 4-5 người)

## 8.1. Phân vai

### Team 4 người

| Vai trò | Nhiệm vụ chính |
|---------|----------------|
| **Leader / System Architect** | Thiết kế pipeline, quản lý tiến độ, tích hợp hệ thống, Docker, CI/CD |
| **AI Retrieval Engineer** | OpenCLIP/SigLIP, FAISS/Qdrant, vector search, score fusion, reranking |
| **Multimedia Processing Engineer** | Keyframe extraction, OCR, ASR, object detection, data pipeline |
| **Full-stack / UI Engineer** | React UI, result grid, video preview, filter, submit, keyboard shortcuts |

### Team 5 người — thêm:

| Vai trò | Nhiệm vụ |
|---------|----------|
| **LLM/Agent Engineer** | Query decomposition, query expansion, VLM reranking, agent mode, prompt engineering |

## 8.2. Roadmap theo tuần

### Tuần 1 (19-25/5): MVP Core Retrieval

| Task | Người | Output | Tiêu chí |
|------|-------|--------|----------|
| Registration checklist + owner | Leader | `docs/Competition/registration_checklist.md` | Có owner, backup, danh sách thành viên dự kiến, deadline nội bộ trước 10/6 |
| Setup repo + Docker + CI | Leader | GitHub repo, docker-compose | `docker-compose up` chạy được |
| Keyframe extraction script | Multimedia | Script tách frame 1-2s + scene detect | Xử lý 10 video mẫu |
| OpenCLIP embedding + FAISS | Retrieval | Vector index, search endpoint | Text query → top 20 frames |
| FastAPI search API | Leader | `/search` endpoint | JSON response < 500ms |
| Basic React UI grid | UI Engineer | Grid hiển thị kết quả | Click frame → xem ảnh lớn |
| Dataset/query/submission scaffold | Leader + UI + LLM | `scope_id`, query batch mock, submission validate/export mock, `data/eval/queries.jsonl` 50 seed queries | Có trong Swagger/UI placeholder, không hard-code batch 2025 |

**Milestone MVP1:** Nhập text → hiển thị top frame liên quan; API và docs đã có scaffold để thích ứng khi BTC công bố data/format thật; checklist đăng ký đã có owner rõ ràng.

### Tuần 2 (26/5-1/6): OCR + Tiếng Việt

| Task | Người | Output | Tiêu chí |
|------|-------|--------|----------|
| PaddleOCR + VietOCR pipeline | Multimedia | OCR text cho mỗi frame | Detect chữ VN trong 80%+ frame có chữ |
| BM25/FTS search cho OCR | Retrieval | OCR search endpoint | Query "UBND" → tìm đúng frame |
| Vietnamese query expansion | LLM/Leader | Translation VI↔EN | "xe máy" → "motorbike, scooter" |
| UI: filter panel + OCR highlight | UI Engineer | Filter checkboxes, OCR text display | Toggle OCR on/off |
| Benchmark 20 query mẫu | Leader | Accuracy report | Track precision@10 |

**Milestone MVP2:** Tìm được frame có chữ tiếng Việt.

### Tuần 3 (2-8/6): ASR + Object + Fusion

| Task | Người | Output | Tiêu chí |
|------|-------|--------|----------|
| faster-whisper ASR pipeline | Multimedia | Transcript + timestamps | Transcript cho video mẫu |
| YOLOv8 object detection | Multimedia | Object metadata cho frames | Detect người, xe, đồ vật |
| ASR search + object filter | Retrieval | Search endpoints | Query "người nói về AI" → đúng |
| Score fusion v1 (RRF) | Retrieval | Fused ranking | Kết quả tốt hơn CLIP đơn |
| LLM query decomposition | LLM Engineer | Parse query → JSON | Tách đúng object/scene/OCR/ASR |
| UI: video preview + temporal | UI Engineer | Click → play video ±10s | Smooth preview |

**Milestone MVP3:** Hybrid search hoạt động: visual + OCR + ASR + object.

### Tuần 4 (9-15/6): Reranking + UI thi đấu

| Task | Người | Output | Tiêu chí |
|------|-------|--------|----------|
| SigLIP embedding (model 2) | Retrieval | Dual-model fusion | Recall tăng 5-10% |
| VLM reranking (Qwen2.5-VL 7B) | LLM Engineer | Rerank top 50 | Precision@5 tăng |
| Dynamic weight theo query type | Retrieval | Auto-adjust weights | OCR query → boost OCR |
| UI: keyboard shortcuts + submit | UI Engineer | Full keyboard workflow | Search→navigate→submit < 10s |
| Search similar frame | Retrieval + UI | Image-to-image search | Click frame → similar results |
| Mock test 50 queries | Toàn team | Performance report | p@10 > 0.5 |

**Milestone MVP4:** Hệ thống đủ để mock test kiểu VBS.

### Tuần 5-6 (16-29/6): Polish + Registration Confirmation + Adjust theo đề

| Task | Người | Output |
|------|-------|--------|
| Kiểm tra lại trạng thái đăng ký | Leader | Bằng chứng xác nhận đăng ký, không bắt đầu hồ sơ sau 15/6 |
| Đọc yêu cầu sơ tuyển (25/6) | Toàn team | Adjust pipeline |
| Captioning (BLIP-2) | LLM Engineer | Caption cho keyframe |
| Agent/auto search mode | LLM Engineer | LLM planner + auto pipeline |
| Temporal expansion nâng cao | Retrieval | Shot-level retrieval |
| UI polish + performance | UI Engineer | < 200ms response |
| Tài liệu kiến trúc | Leader | `docs/Architecture/architecture_overview.md` |

### Tuần 7-8 (30/6-13/7): Adapt theo format chính thức

| Task | Output |
|------|--------|
| Điều chỉnh pipeline theo dữ liệu thật | Pipeline chạy với data thật |
| Benchmark với query mẫu chính thức | Accuracy report |
| Optimize cho cấu hình thi | Chạy stable trên máy thi |
| Freeze features, focus stability | Version tag |

### Tuần 9-12 (14/7-10/8): Sơ tuyển prep

| Task | Output |
|------|--------|
| Luyện thi live 3x/tuần | Practice logs |
| Fine-tune weights | Optimal fusion params |
| Fix bugs dưới stress | Stable system |
| Chuẩn bị file nộp | Submission package |

### Tuần 13-16 (11/8-7/9): Sơ tuyển → Chung kết prep

| Task | Output |
|------|--------|
| Thi sơ tuyển (tháng 8) | Submission |
| Phân tích kết quả sơ tuyển | Improvement list |
| Upgrade yếu điểm | Enhanced system |
| Luyện thi chung kết daily | Competition readiness |

### Tuần 17-18 (8-26/9): Chung kết

| Task | Output |
|------|--------|
| Final freeze | Production version |
| Luyện phân vai thi live | Team coordination |
| Chung kết 12-26/9 | Competition! |

## 8.3. Milestones

| Milestone | Deadline | Output | Tiêu chí đạt |
|-----------|----------|--------|---------------|
| MVP 1 | 25/5 | Text → frame retrieval | Demo chạy được |
| MVP 2 | 1/6 | + OCR tiếng Việt | Tìm được chữ VN |
| MVP 3 | 8/6 | + ASR + object + fusion | Hybrid search hoạt động |
| MVP 4 | 15/6 | + Rerank + UI thi đấu | Mock test p@10 > 0.5 |
| MVP 5 | 29/6 | + Agent + adapt theo đề | Chạy với data format chính thức |
| Pre-qual | 10/8 | Submission ready | File nộp đúng format |
| Final | 12/9 | Thi live ổn định | Stable + fast + accurate |

---

# Phần 9. Learning Path

## Leader / System Architect (1 tuần đầu)

- **Học:** FastAPI, Docker, PostgreSQL, Qdrant, system design
- **Đọc:** VISIONE paper, VBS proceedings, NaiveNotNice AIC24 repo
- **Thực hành:** Setup repo, docker-compose, CI pipeline
- **Output 1 tuần:** Repo + docker + API skeleton
- **Output 1 tháng:** Full system integration + benchmark suite

## AI Retrieval Engineer (1 tuần đầu)

- **Học:** CLIP/OpenCLIP/SigLIP, FAISS/Qdrant, cosine similarity, ANN search, RRF
- **Đọc:** clip-retrieval repo, OpenCLIP docs, ranx library, VISIONE paper
- **Thực hành:** Extract embeddings, build FAISS index, search API
- **Output 1 tuần:** Text → top-K frame search hoạt động
- **Output 1 tháng:** Multi-model fusion + RRF + dynamic weighting

## Multimedia Processing Engineer (1 tuần đầu)

- **Học:** ffmpeg, PySceneDetect, PaddleOCR, VietOCR, faster-whisper, YOLOv8
- **Đọc:** PySceneDetect docs, bmd1905/vietnamese-ocr, faster-whisper docs
- **Thực hành:** Tách frame, chạy OCR, chạy ASR, detect objects
- **Output 1 tuần:** Frame extraction + OCR pipeline
- **Output 1 tháng:** Full preprocessing: frame + OCR + ASR + object

## Full-stack / UI Engineer (1 tuần đầu)

- **Học:** React + Vite, Tailwind, ReactPlayer, CSS Grid, keyboard events
- **Đọc:** VISIONE UI (video demo), Searchkit, react-window
- **Thực hành:** Grid layout, video player, search box, API integration
- **Output 1 tuần:** Basic search grid + frame viewer
- **Output 1 tháng:** Full competition UI với shortcuts + submit

## LLM/VLM Engineer (1 tuần đầu)

- **Học:** Prompt engineering, Qwen2.5-VL, query decomposition, agent patterns
- **Đọc:** RAG-Anything, LangChain/LangGraph docs, Qwen2.5-VL docs
- **Thực hành:** Parse query → JSON, VLM scoring, agent planning
- **Output 1 tuần:** Query decomposition prototype
- **Output 1 tháng:** LLM query + VLM rerank + agent mode

---

# Phần 10. Deliverables

## Code Deliverables

- [ ] `pipelines/extract_frames.py` — Keyframe extraction
- [ ] `pipelines/run_openclip.py` — Embedding extraction
- [ ] `pipelines/run_ocr.py` — OCR pipeline
- [ ] `pipelines/run_asr.py` — ASR pipeline
- [ ] `pipelines/run_objects.py` — Object detection
- [ ] `pipelines/build_index.py` — Vector + text index builder
- [ ] `backend/search/` — Search API (vector, OCR, ASR, hybrid)
- [ ] `backend/search/fusion.py` — Score fusion / RRF
- [ ] `backend/search/rerank.py` — VLM reranking
- [ ] `frontend/` — React search UI
- [ ] `backend/agent/` — Agent search planner

## Documentation Deliverables

- [x] `docs/Architecture/architecture_overview.md` — Kiến trúc chuẩn, module boundary, data flow
- [x] `docs/Architecture/api_contract.md` — Request/response contract backend/UI/agent
- [x] `docs/Architecture/database_schema.md` — Database schema, scope/query batch/submission tables
- [x] `docs/Deployment/setup.md` — Hướng dẫn dựng môi trường local/Docker
- [x] `docs/Deployment/deployment_guide.md` — Runbook chạy ổn định/offline fallback
- [x] `docs/Evaluation/evaluation_protocol.md` — Query set, ground truth, metrics, mock competition
- [x] `docs/Evaluation/ranking_fusion.md` — RRF/weighted/VLM rerank tuning protocol
- [x] `docs/Evaluation/experiment_log.md` — Log thí nghiệm template
- [x] `docs/Data/data_pipeline.md` — Import BTC data, manifest, QA, versioning
- [x] `docs/Data/query_batch_workflow.md` — Import query batch, tracking status, scoped search, export
- [x] `docs/Competition/competition_strategy.md` — Phân vai live, workflow search, incident playbook
- [x] `docs/Competition/submission_strategy.md` — Submission adapter, export CSV/JSON/API placeholder
- [x] `docs/Competition/codabench_submission_guide.md` — Adapter Codabench tham khảo 2025, validator, score logs
- [x] `docs/TaskBrief/phase2_phase3_taskbriefs.md` — Khung task brief W5-W18
- [ ] `docs/model_comparison.md` — So sánh model sau khi có benchmark thật
- [ ] `docs/user_manual.md` — Hướng dẫn sử dụng UI sau khi implementation ổn định
- [ ] `docs/demo_script.md` — Script demo sau khi MVP chạy được

## Competition Deliverables

- [ ] Sản phẩm chạy được trên máy thi
- [ ] File nộp đúng format BTC
- [ ] Thuyết minh giải pháp
- [ ] Video demo (nếu cần)
- [ ] Search logs

---

# Phần 11. Rủi ro và phương án dự phòng

| Rủi ro | Mức | Ảnh hưởng | Cách giảm thiểu |
|--------|-----|-----------|-----------------|
| Không đủ GPU | Cao | Không chạy được model lớn | Dùng model nhỏ (ViT-B/32, YOLOv8n, whisper-medium). Colab/Kaggle cho offline processing |
| Data quá lớn | Cao | Index chậm, storage đầy | FAISS IVFPQ, giảm frame rate, chỉ index keyframe |
| CLIP hiểu tiếng Việt kém | Cao | Recall thấp với query VN | LLM translate VI→EN, query expansion, hybrid search bù |
| OCR tiếng Việt sai | TB | Bỏ sót text match | VietOCR fine-tune, fuzzy matching, multiple OCR passes |
| ASR chậm | TB | Bottleneck offline | faster-whisper + batch processing, medium model |
| UI lag | Cao | Thi live chậm | Virtualized grid, pagination, preload thumbnails |
| Không rõ format nộp | Cao | Nộp sai bị loại | Theo dõi BTC sát, chuẩn bị multi-format export |
| Không đăng ký đúng hạn | Cao | Không được tham gia thi | Checklist đăng ký W1, owner rõ, nộp/xác nhận trước 10/6 |
| Scope/batch sai | Cao | Search/export nhầm ngoài dữ liệu được phép | Scope manifest, UI hiển thị scope, validator chặn video ngoài batch |
| Public score chỉ là partial | TB | Tune sai, private/final giảm | Ghi public/private riêng, so với internal validation trước khi đổi config |
| API ngoài không được | Cao | Mất LLM/VLM mạnh | Local models: Qwen2.5 7B, MiniCPM-V. Precompute offline |
| Thành viên yếu kỹ thuật | TB | Chậm tiến độ | Pair programming, learning path rõ ràng, weekly review |
| Tích hợp trễ | Cao | System không chạy | Docker từ ngày 1, CI/CD, integration test weekly |

### Fallback cụ thể

- **Không có GPU mạnh:** Chạy embedding + OCR + ASR offline trên Colab Pro. Runtime dùng CPU search (FAISS đủ nhanh với < 1M vectors trên CPU).
- **Không được dùng API ngoài:** Qwen2.5 7B (query) + MiniCPM-V 2B (rerank) chạy local. Precompute translations offline.
- **OCR quá chậm:** Chỉ OCR keyframe (1 frame/shot thay vì mọi frame). Cache kết quả.
- **VLM rerank quá nặng:** MiniCPM-V 2B thay Qwen2.5-VL 7B. Hoặc skip rerank, dùng RRF fusion thay thế.
- **Vector DB lỗi:** Fallback về FAISS file-based (không cần server).
- **BTC giới hạn batch/range:** Chỉ cập nhật `data_scopes`/scope manifest, không rebuild vector nếu index đã có đủ video.
- **Leaderboard live không đầy đủ:** Không đổi weights/model chỉ dựa vào public score; bắt buộc đối chiếu benchmark nội bộ.
- **UI chưa hoàn chỉnh:** Streamlit/Gradio làm backup UI trong 2 giờ.

---

# Phần 12. Kết luận

## 12.1. Ý tưởng tối ưu nhất

> Tôi đề xuất team xây hệ thống **V-MARS (Vietnamese Multimedia AI Retrieval System)** — một hybrid multimodal retrieval system kết hợp multi-model visual search, OCR tiếng Việt, ASR, object detection, LLM query understanding và VLM reranking. Hệ thống tối ưu cho bài toán search multimedia tiếng Việt với cả hình thức thi thủ công (human-in-the-loop UI) lẫn tự động (agent mode).

## 12.2. Kiến trúc tối ưu nhất

1. **Offline:** Video → Keyframe → Multi-model embedding (OpenCLIP + SigLIP) + OCR + ASR + Object → Qdrant + PostgreSQL FTS
2. **Online:** Vietnamese query → LLM decompose → Parallel hybrid retrieval → RRF/Dynamic fusion → VLM rerank top 50 → Temporal expansion
3. **UI:** React grid + video preview + keyboard shortcuts + one-click submit
4. **Agent:** LLM planner → auto search strategy → explain results

## 12.3. Stack tối ưu nhất

| Component | Choice |
|-----------|--------|
| Backend | Python + FastAPI + PostgreSQL |
| Frontend | React + Vite + Tailwind |
| Vector DB | Qdrant (production) / FAISS (MVP) |
| Visual model | OpenCLIP ViT-L/14 + SigLIP base |
| OCR | PaddleOCR + VietOCR |
| ASR | faster-whisper large-v3 |
| Object | YOLOv8m |
| LLM | Qwen2.5 7B / Gemini Flash API |
| VLM | Qwen2.5-VL 7B / MiniCPM-V 2B |
| Deployment | Docker + docker-compose |

## 12.4. Việc cần làm ngay trong 7 ngày tới

- **Ngày 1:** Chốt team + vai trò. Tạo checklist đăng ký + owner. Tạo GitHub repo. Setup Docker.
- **Ngày 2:** Cài Python, PyTorch, ffmpeg, OpenCV. Download OpenCLIP model.
- **Ngày 3:** Viết script tách frame (ffmpeg + PySceneDetect). Chạy trên 10 video mẫu.
- **Ngày 4:** Chạy OpenCLIP embedding cho tất cả frame. Build FAISS index.
- **Ngày 5:** FastAPI search endpoint. Test text→frame search.
- **Ngày 6:** React UI grid cơ bản. Kết nối API. Hiển thị kết quả.
- **Ngày 7:** Chạy demo text → frame, benchmark các query đã có ground truth, ghi log. Nếu query seed chưa annotate đủ, Leader + LLM annotate tối thiểu 20 query đầu tiên.

## 12.5. Repo nên bắt đầu từ đâu

### 1. NaiveNotNice AIC24 (Fork làm baseline)

- **Link:** https://github.com/chisngooo/Multimodal-Video-Retrieval-Engine-with-Vision-and-Text
- **Lý do:** Cùng cuộc thi AIC, đã có OCR+ASR+CLIP+Object+Color, context Việt Nam
- **Học gì:** Full pipeline, cách xử lý dữ liệu VN, cách tích hợp module
- **Cần sửa:** Thêm SigLIP, LLM query, VLM rerank, UI tốt hơn, Qdrant thay FAISS, agent mode

### 2. VISIONE (Học kiến trúc VBS champion)

- **Link:** https://github.com/aimh-lab/visione
- **Lý do:** Vô địch VBS 2024, kiến trúc proven, Docker-ready
- **Học gì:** Text encoding strategy, UI thi đấu, search modes, query logging
- **Cần sửa:** Thêm OCR tiếng Việt, ASR, LLM query, adapt cho AIC format

### 3. clip-retrieval (Toolkit nền tảng)

- **Link:** https://github.com/rom1504/clip-retrieval
- **Lý do:** 2.8k stars, MIT license, production-grade, dễ bắt đầu
- **Học gì:** Scale embedding, KNN indexing, API serving, OpenCLIP integration
- **Cần sửa:** Thêm tất cả module khác (OCR, ASR, object, fusion, UI, agent)

---

> **Tài liệu này là plan hoàn chỉnh cho AI Challenge HCMC 2026. Team có thể bắt tay làm ngay từ ngày 1 theo roadmap ở Phần 8.**
