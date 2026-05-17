# 👥 PHÂN CHIA VAI TRÒ DỰ ÁN V-MARS (ROLE DEFINITION)

Để dự án **V-MARS** chạy đúng lộ trình 18 tuần thi đấu, cấu trúc nhân sự được rã thành **4-5 vai trò chính**.

---

## 🏗️ 1. LEADER / SYSTEM ARCHITECT (1 người)
*Trưởng nhóm kỹ thuật, thiên về kiến trúc hệ thống và tích hợp.*

* **Nhiệm vụ chính:**
    * Thiết kế pipeline tổng thể, đảm bảo module kết nối nhau.
    * Setup repo GitHub, Docker, docker-compose, CI/CD.
    * FastAPI backend skeleton, database schema.
    * Dataset manifest, scope filter, query batch và submission adapter contract.
    * Quản lý tiến độ, phân task, review code.
    * Chiến thuật thi đấu: phân vai khi thi live, submit strategy.
* **Yêu cầu:** Docker, Git Flow, FastAPI, PostgreSQL, Qdrant, system design.
* **Tuần 1:** Repo + Docker + API skeleton + database schema + scope/query-batch/submission mock.

---

## 🔍 2. AI RETRIEVAL ENGINEER (1 người)
*Thợ xây xương sống search — embedding, vector search, fusion, reranking.*

* **Nhiệm vụ chính:**
    * OpenCLIP / SigLIP embedding extraction.
    * FAISS / Qdrant index building + search.
    * Score fusion (weighted + RRF).
    * VLM reranking integration.
    * Multi-model fusion pipeline.
    * Benchmark recall/precision.
* **Yêu cầu:** PyTorch, CLIP/OpenCLIP, FAISS, cosine similarity, ranking algorithms.
* **Tuần 1:** Text → top-K frame search hoạt động.

---

## 🎬 3. MULTIMEDIA PROCESSING ENGINEER (1 người)
*Thợ xử lý dữ liệu đa phương tiện — video, ảnh, audio, text.*

* **Nhiệm vụ chính:**
    * Keyframe extraction (ffmpeg + PySceneDetect).
    * OCR pipeline (PaddleOCR + VietOCR + Vietnamese normalization).
    * ASR pipeline (faster-whisper + timestamp alignment).
    * Object detection (YOLOv8 + attribute extraction).
    * Captioning pipeline (BLIP-2, optional).
    * Data quality assurance.
* **Yêu cầu:** ffmpeg, OpenCV, PaddleOCR, Whisper, YOLO, batch processing.
* **Tuần 1:** Frame extraction + manifest/sample data QA.

---

## 🖥️ 4. FULL-STACK / UI ENGINEER (1 người)
*Người xây UI thi đấu — tốc độ thao tác quyết định thắng thua.*

* **Nhiệm vụ chính:**
    * React search UI: search box, result grid, filters.
    * Video/frame preview với temporal navigation.
    * Keyboard shortcuts cho thao tác nhanh.
    * Submit workflow + format validation.
    * Query batch panel, scope selector và public/private score log.
    * API integration với backend.
    * Performance optimization (virtualized grid, lazy loading).
* **Yêu cầu:** React, Vite, Tailwind, Zustand, video players, keyboard events.
* **Tuần 1-2:** Basic search grid + frame viewer + scope/query batch placeholder.

---

## 🧠 5. LLM/AGENT ENGINEER (1 người — nếu team 5)
*Thợ thông minh hóa hệ thống — biến search thủ công thành trợ lý AI.*

* **Nhiệm vụ chính:**
    * LLM query decomposition (parse tiếng Việt → structured JSON).
    * Query expansion (Vietnamese ↔ English, synonyms).
    * VLM reranking prompt engineering.
    * Agent/auto search mode.
    * Q&A/temporal query type, public/private score caveat.
    * Prompt optimization + evaluation.
* **Yêu cầu:** Prompt engineering, Qwen2.5-VL, LangChain/LangGraph, evaluation.
* **Tuần 1:** `data/eval/queries.jsonl` + prompt research; **Tuần 3:** Query decomposition prototype.

---

## 🎯 PHÂN VAI KHI THI LIVE

### Team 5 người:

| Người | Vai trò thi |
|-------|------------|
| Người 1 (Leader) | Đọc đề, tách ý, quyết định chiến thuật, chốt submit |
| Người 2 (Retrieval) | Search semantic (text → frame) |
| Người 3 (Multimedia) | Search OCR / ASR / object / filter |
| Người 4 (UI) | Thao tác UI, verify kết quả, xem frame lân cận |
| Người 5 (LLM) | Chạy agent mode, gợi ý query variant, ghi log |

### Team 4 người:

| Người | Vai trò thi |
|-------|------------|
| Người 1 (Leader) | Captain + quyết định submit |
| Người 2 (Retrieval) | Search semantic |
| Người 3 (Multimedia) | Search OCR/object/audio |
| Người 4 (UI) | Verify + thao tác UI + submit |

---

## 💡 LỜI KHUYÊN

* **Leader** trĩu nặng tuần 1-2 (setup), nhưng sau đó chuyển sang review + optimize.
* **Retrieval + Multimedia** có thể pair-programming ở giai đoạn fusion (tuần 3-4).
* **UI Engineer** cần demo sớm từ tuần 2 để cả team test thực tế.
* **Luyện thi live** bắt đầu từ tuần 4, **mỗi tuần ít nhất 2 buổi** mock competition.
