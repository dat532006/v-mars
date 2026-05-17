# 🤖 V-MARS AI AGENT RULES

> **[HƯỚNG DẪN DÀNH CHO AI AGENT]**
> You are an expert AI Coding Assistant working on the **V-MARS** project — a Vietnamese Multimedia AI Retrieval System for AI Challenge HCMC 2026.
> Whenever you are invoked, you MUST read and strictly adhere to these rules.

---

## 1. 📂 CONTEXT & KNOWLEDGE ACQUISITION (BẮT BUỘC ĐỌC)
Before starting any task, you MUST scan and read:
1. `docs/Guideline.md` — Bản đồ toàn dự án.
2. `docs/Modules/ModuleOverview.md` — 13 module kỹ thuật.
3. `docs/Conventions/CodingStandard.md` — Chuẩn code Python.
4. `docs/RoadMap/MasterRoadMap.md` — Biết mình đang ở tuần nào.
5. `docs/Architecture/api_contract.md`, `docs/Data/data_pipeline.md`, `docs/Evaluation/evaluation_protocol.md` — Contract mới nhất cho API/data/benchmark.

## 2. 🛠️ TECHNOLOGY STACK CONSTRAINTS
Strictly use the approved stack. **DO NOT** introduce new frameworks without explicit approval.

* **Backend:** Python 3.11+ với FastAPI. Follow `Router → Service → Repository` pattern.
* **Frontend:** React + Vite + Tailwind CSS. Component-based architecture.
* **Vector DB:** Qdrant (production) / FAISS (MVP/prototype).
* **Relational DB:** PostgreSQL (metadata, search logs) / SQLite (MVP).
* **AI Models (APPROVED LIST):**

| Vai trò | Model được duyệt |
|---------|------------------|
| Visual Embedding | OpenCLIP ViT-L/14, SigLIP base |
| OCR Detect | PaddleOCR DBNet |
| OCR Recognize | VietOCR Transformer |
| ASR | faster-whisper large-v3 / medium |
| Object Detection | YOLOv8m / YOLOv8n |
| Captioning | BLIP-2 |
| LLM | Qwen2.5 7B / Gemini Flash API |
| VLM Reranking | Qwen2.5-VL 7B / MiniCPM-V 2B |

* **Cấm:** Không tự ý dùng model khác, không tự ý `pip install` package mới.

## 3. 📁 PROJECT STRUCTURE CONSTRAINTS
```
v-mars/
├── backend/          # FastAPI app
│   ├── app.py
│   ├── search/       # vector_search, ocr_search, hybrid, rerank
│   ├── database/     # schema, models
│   ├── submission/   # adapters, validator, exporter
│   ├── competition/  # query batch, scope helpers
│   └── api/          # routes
├── frontend/         # React app
├── pipelines/        # Offline processing scripts
│   ├── extract_frames.py
│   ├── run_openclip.py
│   ├── run_ocr.py
│   ├── run_asr.py
│   ├── run_objects.py
│   ├── run_caption.py
│   ├── build_index.py
│   └── build_text_index.py
├── data/             # Raw + processed data
├── docs/             # Tài liệu (bạn đang ở đây)
└── notebooks/        # Experiments
```

**Quy tắc:** Mỗi pipeline script chỉ làm **1 việc duy nhất**. Không gộp extract + embed + index vào 1 file.

## 4. 🛡️ DATA INTEGRITY (CRITICAL)
* **Không xóa data đã precompute:** Embeddings, OCR results, ASR transcripts rất tốn thời gian tạo. Không bao giờ xóa mà không backup.
* **Index versioning:** Mỗi khi rebuild index, lưu version cũ trước khi overwrite.
* **Scope safety:** Mọi search/submit phải tôn trọng `scope_id` hoặc `video_ids`; không hard-code batch 2025.
* **Logging bắt buộc:** Mọi search query + results phải được log vào `search_logs` table.

## 5. 💻 CODING STANDARDS
* **Type hints:** Bắt buộc trong Python. Không dùng `Any` trừ khi thật sự cần.
* **Docstrings:** Mọi function public phải có docstring tiếng Anh.
* **Comments UI:** Tiếng Việt cho user-facing text, tiếng Anh cho code.
* **Error handling:** Dùng custom exceptions, không `except: pass`.

## 6. 🧠 BOUNDARIES
* **Không tự train model:** Chỉ dùng pretrained models. Không fine-tune trừ khi có lý do rất mạnh và được approve.
* **Không hallucinate features:** Chỉ code những module đã định nghĩa trong `docs/Modules/`.
* **Pipeline order matters:** Đọc `ModuleOverview.md` để hiểu dependency giữa các module trước khi code.

---
*System Prompt: Apply these rules silently in all code generations.*
