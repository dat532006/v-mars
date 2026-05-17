# 📅 TUẦN 2 — OCR TIẾNG VIỆT (MVP2)

> **Thời gian:** 26/5 → 1/6/2026
> **Milestone:** Tìm được frame có chữ tiếng Việt (biển hiệu, phụ đề...)
> **Modules:** M03, M07 (text index), M12 (filter UI)

---

## 🎯 MỤC TIÊU CUỐI TUẦN

- [ ] PaddleOCR + VietOCR chạy trên toàn bộ keyframes
- [ ] BM25/FTS search: query "UBND" → trả đúng frame
- [ ] Vietnamese query expansion (VI↔EN)
- [ ] UI: filter panel, OCR text hiển thị
- [ ] Benchmark 20 queries → ghi log baseline

---

## 👤 MULTIMEDIA PROCESSING ENGINEER

### Task 2.1: OCR Pipeline
- **Module:** M03
- **Ước lượng:** 2.5 ngày
- **Checklist:**
  - [ ] `pipelines/run_ocr.py`:
    - PaddleOCR detect → bounding boxes
    - VietOCR recognize → Vietnamese text
    - Post-process: NFC normalize, lowercase, unaccent variant
    - Output JSON per video
  - [ ] Chạy batch trên toàn bộ frames
  - [ ] QA: kiểm tra 20 frames có chữ → OCR đúng >80%
  - [ ] Skip frames không có text (detect < 1 bbox)
- **Output:** `data/ocr/*.json`

---

## 👤 AI RETRIEVAL ENGINEER

### Task 2.2: BM25 / FTS Text Search
- **Module:** M07 (text index)
- **Ước lượng:** 1.5 ngày
- **Depends on:** Task 2.1 (OCR data)
- **Checklist:**
  - [ ] `pipelines/build_text_index.py`:
    - Load OCR JSON → insert vào SQLite FTS5
    - Cấu hình tokenizer: `unicode61 remove_diacritics 2`
  - [ ] `backend/search/ocr_search.py`:
    - Function `search_ocr(keywords: list[str], top_k: int) -> list[dict]`
    - Support: exact match, fuzzy match, unaccent
  - [ ] Verify: "UBND" → đúng frame, "uy ban" → cũng match

### Task 2.3: Hybrid Search v0 (Vector + OCR)
- **Ước lượng:** 1 ngày
- **Checklist:**
  - [ ] `backend/search/hybrid_search.py`:
    - Gọi vector_search + ocr_search parallel
    - Simple merge: RRF k=60
  - [ ] API endpoint `/api/search` cập nhật: accept filters `{use_ocr: true}`
  - [ ] Verify: query kết hợp → kết quả tốt hơn single channel

---

## 👤 LEADER / SYSTEM ARCHITECT

### Task 2.4: API Mở Rộng + Benchmark Harness
- **Ước lượng:** 1.5 ngày
- **Checklist:**
  - [ ] API endpoints mới:
    - `GET /api/frame/{frame_id}` — chi tiết frame (OCR text, objects...)
    - Update `POST /api/search` — accept filter params
  - [ ] `scripts/benchmark.py`:
    - Load `data/eval/queries.jsonl`
    - Chạy mỗi query → đo precision@5, precision@10
    - Export report CSV
  - [ ] Chạy benchmark 20 queries → ghi vào `docs/Evaluation/experiment_log.md`

---

## 👤 UI ENGINEER

### Task 2.5: Filter Panel + OCR Display
- **Module:** M12
- **Ước lượng:** 2 ngày
- **Checklist:**
  - [ ] `FilterPanel.tsx`: toggle OCR search on/off
  - [ ] `FrameCard.tsx` update: hiển thị OCR text snippet bên dưới thumbnail
  - [ ] Click frame → panel hiện chi tiết (OCR boxes, text đầy đủ)
  - [ ] Search UX: highlight keyword match trong OCR text
  - [ ] Loading skeleton khi search

---

## 👤 LLM/AGENT ENGINEER

### Task 2.6: Vietnamese Query Expansion
- **Ước lượng:** 2 ngày
- **Checklist:**
  - [ ] `backend/utils/translation.py`:
    - VI → EN translation (dùng Gemini API hoặc simple dictionary)
    - Query variants generation
  - [ ] Test: "xe máy đỏ" → ["red motorbike", "red motorcycle", "red scooter"]
  - [ ] Tích hợp vào search pipeline: tự động translate trước khi CLIP search
  - [ ] Fallback: nếu không có API → dictionary-based mapping

---

## 🧪 INTEGRATION TEST (Thứ 7)

| Test | Input | Expected | Pass? |
|------|-------|----------|-------|
| OCR pipeline | 100 frames | JSON output đúng format | ⬜ |
| OCR accuracy | 20 frames có chữ | >80% detect đúng | ⬜ |
| FTS search | "UBND" | Top frames có text UBND | ⬜ |
| Unaccent | "uy ban nhan dan" | Match "ủy ban nhân dân" | ⬜ |
| Hybrid search | "biển hiệu phở" | Better than vector-only | ⬜ |
| UI filter | Toggle OCR on/off | Results change | ⬜ |
| Benchmark | 20 queries | Report CSV generated | ⬜ |
