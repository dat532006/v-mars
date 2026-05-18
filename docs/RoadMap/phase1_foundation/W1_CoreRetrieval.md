# 📅 TUẦN 1 — CORE RETRIEVAL (MVP1)

> **Thời gian:** 19/5 → 25/5/2026
> **Milestone:** Nhập text query → hiển thị top 20 frame liên quan
> **Modules:** M01, M02, M07 (vector), backend skeleton, UI skeleton

---

## 🎯 MỤC TIÊU CUỐI TUẦN

- [ ] Repo GitHub + Docker chạy được `docker-compose up`
- [ ] Registration checklist có owner, danh sách thành viên dự kiến và deadline nội bộ trước 15/6
- [ ] Pipeline tách keyframe chạy trên ≥10 video mẫu
- [ ] OpenCLIP embeddings + FAISS index đã build
- [ ] FastAPI `/api/search` trả top-K frames
- [ ] React UI hiển thị grid kết quả
- [ ] Compatibility scaffold: `/api/search` nhận `filters.scope_id` / `filters.video_ids`
- [ ] Compatibility scaffold: query batch + submission export/validate mock endpoints xuất hiện trong Swagger
- [ ] Evaluation scaffold: `data/eval/queries.jsonl` có 50 seed queries + benchmark skeleton
- [ ] **Demo:** gõ "a person on a motorbike" → top 20 thumbnails hiện ra

---

## 👤 LEADER / SYSTEM ARCHITECT

### Task 1.1: Repository & Infrastructure Setup
- **Ước lượng:** 1 ngày
- **Checklist:**
  - [ ] Tạo GitHub repo, branch `main` + `develop`
  - [ ] Cấu trúc thư mục chuẩn:
    ```
    v-mars/
    ├── backend/
    ├── frontend/
    ├── pipelines/
    ├── data/
    │   ├── manifests/
    │   └── eval/
    ├── docs/
    ├── docker-compose.yml
    ├── requirements.txt
    ├── .gitignore
    └── README.md
    ```
  - [ ] `docker-compose.yml`: Python backend + Qdrant (optional W1) + PostgreSQL (optional W1)
  - [ ] `.gitignore`: data/, *.npy, *.faiss, __pycache__, .env, models/
  - [ ] `requirements.txt` với approved packages

### Task 1.1A: Registration Checklist + Owner
- **Ước lượng:** 0.25 ngày
- **Checklist:**
  - [ ] Cập nhật `docs/Competition/registration_checklist.md`
  - [ ] Chốt Leader là owner chính, có backup
  - [ ] Chốt danh sách thành viên dự kiến, không quá 5 người
  - [ ] Chuẩn bị mô tả giải pháp V-MARS 5-7 dòng
  - [ ] Đặt deadline nội bộ nộp/xác nhận trước 10/6/2026
- **Output:** Checklist đăng ký có owner, thông tin cần thu thập và acceptance criteria

### Task 1.2: FastAPI Backend Skeleton
- **Ước lượng:** 1 ngày
- **Checklist:**
  - [ ] `backend/app.py`: FastAPI init, CORS config
  - [ ] `backend/config.py`: Settings (paths, model names, top_k)
  - [ ] `backend/api/routes.py`: Endpoint `/api/search` (POST)
  - [ ] API response format chuẩn:
    ```json
    {"success": true, "data": {"results": [...], "total": N}, "meta": {"query_time_ms": X}}
    ```
  - [ ] `/api/search` nhận `{query, top_k, filters: {scope_id, video_ids}, mode}` theo `docs/Architecture/api_contract.md`
  - [ ] Mock endpoints chỉ giữ contract, chưa cần full workflow trong W1:
    - `POST /api/query-batch/import`
    - `GET /api/query-batch/{batch_id}`
    - `PATCH /api/query/{query_id}/selection`
    - `POST /api/submission/export`
    - `POST /api/submission/validate`
  - [ ] `uvicorn backend.app:app --reload` chạy được

### Task 1.3: Database Schema (MVP — SQLite)
- **Ước lượng:** 0.5 ngày
- **Checklist:**
  - [ ] `backend/database/schema.sql`: tables videos, frames, dataset_releases, data_scopes, query_batches, query_items, submission_log
  - [ ] `backend/database/models.py`: Python models
  - [ ] Script init DB + insert metadata từ M01 output

---

## 👤 MULTIMEDIA PROCESSING ENGINEER

### Task 1.4: Keyframe Extraction Pipeline
- **Module:** M01
- **Ước lượng:** 2 ngày
- **Checklist:**
  - [ ] Thu thập 10-20 video mẫu (YouTube, open source) → `data/raw/sample_v001/`
  - [ ] Tạo `data/manifests/sample_manifest.csv` có `release_id`, `source_url`, `license`, `has_audio`
  - [ ] `pipelines/extract_frames.py`:
    - ffmpeg extract audio → `data/audio/`
    - PySceneDetect scene detection
    - Extract 1fps + scene-change frames
    - Resize: 336×336 (full) + 150×150 (thumbnail)
    - Output metadata JSON
  - [ ] Chạy trên toàn bộ video mẫu
  - [ ] Verify: mỗi video có frames + thumbnails + metadata
- **Output:** `data/frames/`, `data/thumbnails/`, `data/audio/`, `data/metadata/`

---

## 👤 AI RETRIEVAL ENGINEER

### Task 1.5: OpenCLIP Embedding Extraction
- **Module:** M02
- **Ước lượng:** 1.5 ngày
- **Depends on:** Task 1.4 (frames)
- **Checklist:**
  - [ ] `pipelines/run_openclip.py`:
    - Load OpenCLIP ViT-L/14 (laion2b_s32b_b82k)
    - Batch encode all frames → 768d vectors
    - L2 normalize
    - Save per-video `.npy` + combined `all_openclip.npy`
    - Save `frame_metadata.json` mapping gồm `frame_id`, `video_id`, `timestamp`, `release_id`
  - [ ] Verify: shape đúng, vectors normalized
- **Output:** `data/embeddings/openclip/`

### Task 1.6: FAISS Index Build + Search
- **Module:** M07 (vector)
- **Ước lượng:** 1 ngày
- **Depends on:** Task 1.5 (embeddings)
- **Checklist:**
  - [ ] `pipelines/build_index.py`:
    - Load all embeddings
    - Build FAISS `IndexFlatIP`
    - Save index file
  - [ ] `backend/search/vector_search.py`:
    - Load FAISS index + frame_metadata mapping
    - Function `search_by_text(query: str, top_k: int, video_ids: list[str] | None = None) -> list[dict]`
    - Encode text with OpenCLIP → cosine similarity → top-K
    - Filter theo `scope_id`/`video_ids` sau khi lấy candidates hoặc qua vector payload nếu có
  - [ ] Verify: "a person riding a motorbike" → results make sense
- **Output:** `data/indexes/openclip_sample_v001_v001.faiss`, `backend/search/vector_search.py`

---

## 👤 UI ENGINEER

### Task 1.7: React Project Init + Basic Grid
- **Module:** M12 (MVP)
- **Ước lượng:** 2 ngày
- **Depends on:** Task 1.2 (API endpoint)
- **Checklist:**
  - [ ] `npx create-vite frontend --template react-ts`
  - [ ] Install: tailwindcss, axios
  - [ ] Components:
    - `SearchBox.tsx`: text input + submit button
    - `ResultGrid.tsx`: CSS grid hiển thị thumbnails
    - `FrameCard.tsx`: thumbnail + score badge
  - [ ] API integration: POST `/api/search` → display results
  - [ ] Responsive grid: 4-6 columns
  - [ ] Static file serving: thumbnails qua FastAPI
- **Output:** `frontend/` chạy được, search → grid hiển thị

---

## 👤 LLM/AGENT ENGINEER

### Task 1.8: Research & Query Collection
- **Ước lượng:** 2 ngày (nghiên cứu, không code)
- **Checklist:**
  - [ ] Thu thập 50+ query mẫu tiếng Việt (dự đoán đề thi) và lưu vào `data/eval/queries.jsonl`:
    - 15 queries visual: "người đi xe máy trên cầu"
    - 10 queries OCR: "biển hiệu có chữ UBND"
    - 10 queries ASR: "nói về trường đại học"
    - 10 queries object: "3 người mặc áo trắng"
    - 5 queries phức tạp: "người đứng trước biển UBND nói về giáo dục"
  - [ ] Mỗi query có `type`: `kis|qa|temporal|visual|ocr|asr|object|mixed|unknown`
  - [ ] Mỗi query có `ground_truth_status="pending_annotation"` nếu chưa có frame/timestamp thật
  - [ ] Sau khi có video/frame mẫu, Leader + LLM annotate tối thiểu 20 query đầu tiên thành `ground_truth_status="verified"`
  - [ ] Viết prompt template cho query decomposition, có `answer_mode`: `frame|text|segment`
  - [ ] Test 10 queries trên Gemini Flash API hoặc Qwen local; model/API khác chỉ dùng nếu có approve riêng → đánh giá chất lượng parse
  - [ ] Nghiên cứu VBS/AIC query patterns
- **Output:** `data/eval/queries.jsonl`, prompt templates

---

## 🧪 INTEGRATION TEST (Thứ 7)

| Test | Input | Expected Output | Pass? |
|------|-------|----------------|-------|
| Extract frames | 1 video (2 phút) | 60+ frames + thumbnails | ⬜ |
| OpenCLIP embed | 60 frames | 60 vectors (768d) | ⬜ |
| FAISS search | "a car on the road" | Top 20 frame_ids | ⬜ |
| API search | POST /api/search | JSON response < 500ms | ⬜ |
| UI display | Search submit | Grid shows thumbnails | ⬜ |
| End-to-end | Gõ text → xem kết quả | Hợp lý | ⬜ |
| Scope filter | `scope_id=all` | Không crash, response đúng schema | ⬜ |
| Submission mock | Validate/export | Response đúng API contract | ⬜ |
| Registration | Checklist + owner | Không còn để đăng ký tới W5-W6 mới bắt đầu | ⬜ |
| Query seed | 50 query JSONL | Có đủ nhóm visual/OCR/ASR/object/mixed | ⬜ |

---

## ⚠️ RỦI RO TUẦN 1

| Rủi ro | Xác suất | Xử lý |
|--------|---------|-------|
| Không cài được ffmpeg/PySceneDetect | Thấp | Docker image có sẵn |
| GPU không đủ cho OpenCLIP ViT-L | Trung bình | Dùng ViT-B/32 hoặc Colab |
| Video mẫu khó tìm | Thấp | YouTube Creative Commons |
| FAISS index chậm build | Thấp | <10k vectors: vài giây |
| W1 bị quá tải với submission/query batch | Trung bình | Chỉ làm mock endpoint + schema, full workflow để W4+ |
