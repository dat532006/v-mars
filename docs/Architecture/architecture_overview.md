# V-MARS Architecture Overview

> **Mục đích:** Tài liệu single source of truth cho kiến trúc hệ thống sau review. Dùng để onboarding, chia module, tích hợp backend/frontend/pipeline và thích ứng khi BTC công bố dữ liệu thật.

---

## 1. Phạm vi và nguồn sự thật

### Thông tin chính thức đã biết

- AI Challenge TP.HCM 2026 yêu cầu giải pháp trợ lý ảo truy xuất dữ liệu lớn multimedia gồm hình ảnh, âm thanh và văn bản.
- Có hai hình thức định hướng: truyền thống và tự động.
- Thể thức được mô tả tương tự LSC/VBS.
- Nội dung/yêu cầu sơ tuyển dự kiến công bố ngày **25/6/2026**.

### Suy luận dùng để thiết kế

- Dữ liệu có khả năng gồm video, ảnh/keyframe, âm thanh, metadata, OCR/text hoặc transcript.
- Task có thể giống Known-Item Search, Video KIS, Q&A hoặc temporal/event search từ các mùa trước.
- Vì format 2026 chưa công bố, kiến trúc phải có adapter nhập dữ liệu thay vì hard-code theo một layout.

### Quy tắc kiến trúc

- Raw data từ BTC luôn nằm trong `data/raw/` và được coi là read-only.
- Database lưu metadata, text, object, log và mapping; file nặng nằm trên filesystem hoặc vector store.
- Pipeline offline tạo feature/index trước; online chỉ parse query, search, fusion, rerank và phục vụ UI/agent.
- Mỗi module có fallback để chạy trên máy sinh viên 1 GPU 8-16GB hoặc CPU chậm hơn.

---

## 2. Kiến trúc tổng thể

```text
BTC Dataset
    |
    v
Dataset Adapter + Manifest Validation
    |
    v
data/raw/  ------------------------------+
    |                                     |
    v                                     |
Offline Layer                            |
M01 Keyframe/Audio Extraction            |
M02 Visual Embedding                      |
M03 OCR Vietnamese                        |
M04 ASR Transcript                        |
M05 Object/Color Metadata                 |
M06 Captioning Selected Frames            |
M07 Indexing                              |
    |                                     |
    +--> Filesystem: frames, thumbs, audio, embeddings, index snapshots
    +--> Metadata DB: videos, frames, OCR, ASR, objects, captions, logs
    +--> Vector Store: FAISS MVP / Qdrant production
    +--> Text Index: SQLite FTS5 MVP / PostgreSQL FTS production
                                              |
                                              v
Online Layer
M08 Query Understanding -> M09 Hybrid Retrieval -> M10 Fusion -> M11 VLM Rerank
                                              |
                                              v
Interface Layer
M12 Manual Search UI <------------------> M13 Agent Auto-Search
                                              |
                                              v
Submission Adapter + Logs
```

---

## 3. Module boundary

| Module | Trách nhiệm | Không làm |
|---|---|---|
| M01 Keyframe Extraction | Tách frame, thumbnail, audio, metadata timestamp | Không embed/search |
| M02 Visual Embedding | Encode image/text bằng OpenCLIP/SigLIP, lưu vector | Không quyết định ranking cuối |
| M03 OCR | Detect/recognize text, normalize tiếng Việt | Không tự fusion score |
| M04 ASR | Transcribe audio, map segment về timestamp/frame | Không chạy real-time nếu chưa cần |
| M05 Object Detection | Object, count, color, position metadata | Không thay thế VLM reasoning |
| M06 Captioning | Caption shot representative hoặc top candidates | Không caption toàn bộ nếu quá tốn GPU |
| M07 Indexing | Build vector/text/metadata indexes | Không sửa raw data |
| M08 Query Understanding | Parse query thành QueryPlan JSON | Không tự truy cập DB trực tiếp |
| M09 Hybrid Retrieval | Chạy các search channel độc lập | Không hard-code trọng số cuối |
| M10 Score Fusion | RRF/weighted fusion, output top candidates | Không gọi VLM trực tiếp nếu M11 disabled |
| M11 VLM Reranking | Rerank top-K bằng VLM/API/local model | Không rerank toàn bộ corpus |
| M12 Manual UI | Human-in-the-loop search, preview, filter, submit | Không tự quyết định auto-submit |
| M13 Agent Mode | Planner, tool executor, evaluator, explain | Không thay thế UI manual fallback |

### Nâng cấp Event/Temporal (Tier 0 Phase 1 / Tier 1 Phase 2)

> Single source of truth: `docs/RoadMap/MasterRoadMap.md` §"Nâng cấp Event/Temporal". Contract: `docs/ContractForAI/Leader/phase2/event_temporal_retrieval_upgrade_contract.md`.

- **Tier 0 (overlay Phase 1, không tạo module mới):** clip-level VLM rerank (M11), temporal browse UI (M12), dense motion sampling (M01). Không đổi boundary/data flow hiện có — chỉ thêm *chế độ*.
- **Tier 1 (Phase 2, từ W5, GATED 25/6):** module mới M14 Object Tracking, M15 Event/Action Detection, M16 Temporal Event & Sequence Search; nâng cấp M08 (event decomposition), M10 (sequence-aware fusion), M13 (sequence tools). Thêm artifact `data/tracks/`, `data/events/` + EVENT INDEX (versioned, scope-aware) và endpoint `POST /api/search/event`. KHÔNG phá luồng KIS; event là nhánh song song có fallback KIS.

---

## 4. Data flow khi nhận dữ liệu BTC

Không đưa trực tiếp raw data vào database. Flow chuẩn:

```text
BTC files
    -> data/raw/<release_id>/
    -> scripts/import_btc_dataset.py validates manifest
    -> normalized metadata JSON
    -> offline feature extraction
    -> database records + vector/text indexes
    -> smoke test
    -> benchmark
```

Nếu BTC cung cấp sẵn keyframe/vector/OCR/metadata:

- Adapter phải import và đánh dấu nguồn là `btc_provided`.
- Không chạy lại module đắt đỏ nếu dữ liệu sẵn dùng và schema tương thích.
- Chạy QA sample để so sánh với pipeline nội bộ trước khi quyết định dùng dữ liệu BTC hay rebuild.

Nếu BTC chỉ cung cấp video/audio/text raw:

- Chạy full M01-M07.
- Ghi lại thời gian xử lý, số frame, số lỗi và index version.

---

## 5. API boundary

Các endpoint chính được chuẩn hóa trong `docs/Architecture/api_contract.md`.

| Nhóm API | Owner | Mục đích |
|---|---|---|
| `/api/search` | Backend/Retrieval | Search manual theo query/filter |
| `/api/search/similar` | Backend/Retrieval | Search bằng frame anchor |
| `/api/frame/{frame_id}` | Backend/Metadata | Trả chi tiết OCR/ASR/object/caption |
| `/api/video/{video_id}/preview` | Backend/UI | Phát video quanh timestamp |
| `/api/submit` | Backend/UI | Ghi và export submission |
| `/api/agent/search` | Backend/Agent | Auto-search, top-K, explanation |
| `/api/health` | Backend/Infra | Health check cho demo/thi |
| `/api/query-batch/import` | Backend/Competition | Import query file/spreadsheet/nền tảng thi |
| `/api/query-batch/{batch_id}` | Backend/Competition | Theo dõi trạng thái toàn bộ query trong batch |
| `/api/query/{query_id}/selection` | Backend/Competition | Lưu frame/time/answer text đã chọn |
| `/api/submission/export` | Backend/Competition | Export submission bằng adapter |
| `/api/submission/validate` | Backend/Competition | Validate file trước khi upload |

---

## 6. Environment modes

| Mode | Dùng khi | Stack |
|---|---|---|
| MVP local | Tuần 1-2, ít video | SQLite + FAISS + filesystem |
| Production local | Trước sơ tuyển | PostgreSQL + Qdrant + filesystem |
| API-enabled | Khi được phép internet/API | Gemini Flash API hoặc API/model khác đã được approve riêng |
| Offline competition | Khi không chắc API được phép | Qwen local hoặc regex fallback, MiniCPM-V/top-K small, no network |
| CPU fallback | Không có GPU | Precompute bằng Colab/Kaggle, runtime FAISS/FTS CPU |

---

## 7. Acceptance criteria kiến trúc

- [ ] `docker-compose up` hoặc hướng dẫn local trong `docs/Deployment/setup.md` chạy backend được.
- [ ] Một video mẫu đi qua M01 -> M02 -> M07 -> `/api/search` -> M12 UI.
- [ ] `data/raw/` không bị sửa/xóa bởi pipeline.
- [ ] Mọi index có version và có thể rebuild từ manifest.
- [ ] Search log và submission log ghi được.
- [ ] Benchmark trong `docs/Evaluation/evaluation_protocol.md` chạy được trên tối thiểu 50 query trước ngày 25/6/2026.
