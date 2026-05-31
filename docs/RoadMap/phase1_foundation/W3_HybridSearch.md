# 📅 TUẦN 3 — HYBRID SEARCH (MVP3)

> **Thời gian:** 2/6 → 8/6/2026
> **Milestone:** Hybrid search core hoạt động: visual + OCR + ASR + object + query parse; caption channel có contract placeholder cho W5
> **Modules:** M04, M05, M08, M09, M10, M12

---

## 🎯 MỤC TIÊU CUỐI TUẦN

- [ ] ASR transcript cho toàn bộ video mẫu
- [ ] Object detection cho toàn bộ keyframes
- [ ] LLM query decomposition → structured JSON
- [ ] Core hybrid retrieval + RRF fusion, có `caption` channel placeholder
- [ ] UI: video preview + temporal navigation
- [ ] Benchmark: hybrid > single-channel ít nhất 10%

---

## 👤 MULTIMEDIA PROCESSING ENGINEER

### Task 3.1: ASR Pipeline
- **Module:** M04
- **Ước lượng:** 1.5 ngày
- **Checklist:**
  - [ ] `pipelines/run_asr.py`:
    - Load faster-whisper large-v3 (hoặc medium)
    - Transcribe audio → segments + timestamps
    - Map timestamps → frame_ids
    - Unicode normalize transcript
  - [ ] Chạy batch toàn bộ audio files
  - [ ] Verify: transcript tiếng Việt đọc được
- **Output:** `data/asr/*.json`

### Task 3.2: Object Detection Pipeline
- **Module:** M05
- **Ước lượng:** 1.5 ngày
- **Checklist:**
  - [ ] `pipelines/run_objects.py`:
    - YOLOv8m detect → objects + bboxes + confidence
    - Extract dominant colors per object
    - Aggregate summary per frame
  - [ ] Chạy batch toàn bộ keyframes
  - [ ] Verify: detect person, car, motorcycle đúng
- **Output:** `data/objects/*.json`

---

## 👤 AI RETRIEVAL ENGINEER

### Task 3.3: Full Hybrid Search
- **Module:** M09
- **Ước lượng:** 2 ngày
- **Depends on:** Task 3.1 (ASR), 3.2 (objects), W2 (OCR)
- **Checklist:**
  - [ ] `backend/search/asr_search.py`: BM25 trên transcript
  - [ ] `backend/search/object_filter.py`: SQL filter theo object count/type
  - [ ] Update `backend/search/hybrid_search.py`:
    - Core channels parallel (asyncio.gather): OpenCLIP, SigLIP, OCR, ASR, object
    - Return ranked lists theo schema M09, có key `caption` rỗng nếu M06 chưa chạy
    - Apply `scope_id`/`video_ids` cho mọi channel
  - [ ] Verify: mỗi channel trả kết quả độc lập đúng

### Task 3.4: Score Fusion v1 (RRF)
- **Module:** M10
- **Ước lượng:** 1 ngày
- **Checklist:**
  - [ ] `backend/search/fusion.py`:
    - RRF function (k=60)
    - Merge ranked lists → 1 fused list bằng RRF
    - Return top 100 unique candidates
  - [ ] Verify: fused results > any single channel
  - [ ] Benchmark: so sánh RRF vs OpenCLIP-only → ghi log

---

## 👤 LLM/AGENT ENGINEER

### Task 3.5: LLM Query Decomposition
- **Module:** M08
- **Ước lượng:** 2.5 ngày
- **Checklist:**
  - [ ] `backend/search/query_parser.py`:
    - Prompt template → Gemini Flash API / Qwen2.5
    - Parse Vietnamese query → structured JSON
    - Detect query_type: kis/qa/temporal/visual/ocr/asr/object/mixed/unknown
    - Set `answer_mode`: frame/text/segment
    - Generate query_en (English translation cho CLIP)
    - Generate query_variants
  - [ ] Test: 20 query mẫu → JSON output đúng >80%
  - [ ] Fallback: regex-based parser nếu API fail
  - [ ] Tích hợp vào search pipeline: query → parse → hybrid search

---

## 👤 LEADER / SYSTEM ARCHITECT

### Task 3.6: Integration + Text Index Update
- **Ước lượng:** 1.5 ngày
- **Checklist:**
  - [ ] Update `pipelines/build_text_index.py`: thêm ASR transcript + object metadata
  - [ ] Update API: `/api/search` accept full filter set, gồm `scope_id`/`video_ids`
  - [ ] Update `GET /api/frame/{frame_id}`: trả OCR + ASR + objects
  - [ ] Integration test: full pipeline offline → online
  - [ ] Benchmark 30 queries → experiment_log.md

---

## 👤 UI ENGINEER

### Task 3.7: Video Preview + Temporal
- **Module:** M12
- **Ước lượng:** 2.5 ngày
- **Tier 0 – T0.2:** đây là nền để người vận hành **tự crack câu động** (chuỗi sự kiện/tình huống giao thông) bằng thao tác tay → ưu tiên làm browse mượt, không cần automation event (Tier 1).
- **Checklist:**
  - [ ] `VideoPreview.tsx`:
    - Click frame → load video at timestamp
    - ReactPlayer: play/pause, skip ±5s/10s
    - Show current timestamp
  - [ ] Temporal navigation:
    - Show 5 neighboring frames (before/after)
    - Click neighbor → navigate
    - [ ] (Tier 0) Phím `[` `]` nhảy nhanh neighbor + scrub timeline mượt để duyệt chuỗi sự kiện trong shot
  - [ ] Detail panel: hiện OCR text + ASR transcript + object list
  - [ ] API: `GET /api/video/{video_id}/preview?t=X`

---

## 🧪 INTEGRATION TEST (Thứ 7)

| Test | Input | Expected | Pass? |
|------|-------|----------|-------|
| ASR | 5 video | Transcript tiếng Việt | ⬜ |
| Object detect | 100 frames | person/car/motorcycle | ⬜ |
| Query parse | "3 người trước UBND" | JSON: objects, OCR keywords | ⬜ |
| Core hybrid search | "xe máy đỏ" | Results from enabled channels, caption key allowed empty | ⬜ |
| RRF fusion | Same query | Fused > single channel | ⬜ |
| Video preview | Click frame | Video plays at timestamp | ⬜ |
| Benchmark | 30 queries | Hybrid +10% vs W2 baseline | ⬜ |
