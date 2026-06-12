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
- [ ] Benchmark smoke 20 queries; quality benchmark chỉ khi có >=20 query verified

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
  - [ ] Verify Unicode/unaccent edge cases bằng sample hoặc fixture: "Phở"/"pho"/"PHO", "Phưòng"/"phường", "Đà Nẵng"/"da nang", "VinFast"

### Task 2.3: Hybrid Search v0 (Vector + OCR)
- **Ước lượng:** 1 ngày
- **Checklist:**
  - [ ] `backend/search/hybrid_search.py`:
    - Gọi vector_search + ocr_search parallel
    - Simple merge: RRF k=60
  - [ ] API endpoint `/api/search` cập nhật: accept filters `{use_ocr: true}`
  - [ ] Ablation: so sánh `vector_only`, `ocr_only` nếu có, và `hybrid`
  - [ ] Quality gate khi có >=20 query verified: `hybrid p@10 >= vector_only p@10`; nếu chưa đủ verified query thì chỉ claim smoke/qualitative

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
    - Chạy mỗi query → đo precision@5, precision@10 khi query đã verified
    - Export report CSV
  - [ ] Chạy smoke benchmark 20 queries → ghi runtime/schema/warnings vào `docs/Evaluation/experiment_log.md`
  - [ ] Chỉ claim quality benchmark khi có ít nhất 20 query `ground_truth_status="verified"`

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
  - [x] (LLM/W2) Cung cấp utility translate + handoff payload cho search-path owner
  - [ ] (Leader/Retrieval/W3) Wire auto-translate vào /api/search trước CLIP — deferred sang W3 production query_parser.py (xem taskbrief LLM 2.6B/2.6D)
  - [ ] Fallback: nếu không có API → dictionary-based mapping

---

## 🧪 INTEGRATION TEST (Thứ 7)

| Test | Input | Expected | Pass? |
|------|-------|----------|-------|
| OCR pipeline | 100 frames | JSON output đúng format | ⬜ |
| OCR accuracy | 20 frames có chữ | >80% detect đúng | ⬜ |
| FTS search | "UBND" | Top frames có text UBND | ⬜ |
| Unaccent | "uy ban nhan dan" | Match "ủy ban nhân dân" | ⬜ |
| Hybrid search smoke | "biển hiệu phở" | Không crash, có evidence/warnings rõ | ⬜ |
| Hybrid ablation | >=20 verified queries | `hybrid p@10 >= vector_only p@10` hoặc ghi regression | ⬜ |
| UI filter | Toggle OCR on/off | Results change | ⬜ |
| Benchmark smoke | 20 queries | Report CSV generated with warnings/models_used | ⬜ |
| Benchmark quality | >=20 verified queries | p@5/p@10/recall@20/MRR logged | ⬜ |
