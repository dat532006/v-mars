# 🏗️ PHASE 1: FOUNDATION — TỔNG QUAN (Tuần 1-4)

> **Mục tiêu:** Có hệ thống MVP chạy end-to-end: nhập text query → hiển thị top frame kết quả.
> **Thời gian:** 19/5 → 15/6/2026 (4 tuần)
> **Milestone cuối phase:** Mock test 50 queries, precision@10 > 0.5
>
> **🧩 Tier 0 (overlay Phase 1):** nâng cấp nhẹ trên module có sẵn để hỗ trợ câu động mà KHÔNG tạo module mới — T0.1 clip-level rerank (M11, W4), T0.2 temporal browse UI (M12, W3), T0.3 dense motion sampling (M01, W4). **W1 và W2 không bị ảnh hưởng.** Tier 1 (M14–M16 event/temporal) bắt đầu **W5**, gated theo đề BTC 25/6. Định nghĩa chuẩn: `docs/RoadMap/MasterRoadMap.md` §"Nâng cấp Event/Temporal".

---

## 📊 TIẾN ĐỘ PHASE 1

| Tuần | Milestone | Modules | Output chính | Status |
|------|-----------|---------|-------------|--------|
| W1 | **MVP1** — Core Retrieval + scaffold thi đấu + đăng ký | M01, M02, M07 | Text → top 20 frames, checklist đăng ký, 50 seed queries | ⬜ |
| W2 | **MVP2** — OCR tiếng Việt | M03, M07, M12 | Tìm frame có chữ VN | ⬜ |
| W3 | **MVP3** — Hybrid Search | M04, M05, M08, M09, M10 | Core hybrid search + scope-aware fusion | ⬜ |
| W4 | **MVP4** — Rerank + UI thi đấu | M02, M11, M12 | Mock test sẵn sàng | ⬜ |

---

## 🔗 DEPENDENCY MAP

```
W1: M01 ──→ M02 ──→ M07 (vector)
              │
W2: M01 ──→ M03 ──→ M07 (text) ──→ M12 (basic UI)
              │
W3: M01 ──→ M04 ──→ M07 (text)
     │                              ╲
     └──→ M05 ──→ M07 (metadata)    → M09 ──→ M10
                                    ╱
              M08 (query parse) ───╱
              
W4: M02 (SigLIP) ──→ M10 (fusion) ──→ M11 (rerank) ──→ M12 (full UI)
```

---

## 👥 PHÂN TASK THEO ROLE

### Tuần 1

| Role | Task chính | Depends on |
|------|-----------|-----------|
| Leader | Repo setup, Docker, FastAPI skeleton, DB schema, registration checklist/owner | — |
| Retrieval | OpenCLIP embedding + FAISS index | Leader (repo) + Multimedia (frames) |
| Multimedia | ffmpeg + PySceneDetect keyframe extraction | Leader (repo) |
| UI | React + Vite project init, basic grid, scope/query batch placeholder | Leader (API endpoint) |
| LLM | Nghiên cứu prompt strategy, `data/eval/queries.jsonl` | — |

W1 compatibility scaffold bắt buộc nhưng chỉ ở mức mock/skeleton:

- `/api/search` nhận `filters.scope_id` / `filters.video_ids`.
- Query batch import/status endpoint xuất hiện trong Swagger.
- Submission export/validate endpoint xuất hiện trong Swagger.
- `docs/Competition/registration_checklist.md` có owner và deadline nội bộ.
- `data/manifests/sample_manifest.csv` và `data/eval/queries.jsonl` có schema đúng; `queries.jsonl` có 50 seed queries ở trạng thái `pending_annotation`.
- Không hard-code batch 2025; ví dụ `batch_1_l21_l30` chỉ là scope tham khảo.

### Tuần 2

| Role | Task chính | Depends on |
|------|-----------|-----------|
| Leader | SQLite FTS5 setup, API endpoints mới | W1 done |
| Retrieval | BM25 OCR search integration | Multimedia (OCR data) |
| Multimedia | PaddleOCR + VietOCR pipeline | W1 frames |
| UI | Filter panel, OCR highlight, search UX | Leader (API) |
| LLM | Vietnamese query expansion prototype | — |

### Tuần 3

| Role | Task chính | Depends on |
|------|-----------|-----------|
| Leader | Integration test, benchmark harness | W2 done |
| Retrieval | Hybrid search + RRF fusion v1 | W2 indexes |
| Multimedia | ASR pipeline + Object detection | W1 frames/audio |
| UI | Video preview, temporal navigation | Leader (API) |
| LLM | LLM query decomposition prototype | — |

### Tuần 4

| Role | Task chính | Depends on |
|------|-----------|-----------|
| Leader | Mock test 50 queries, performance tuning | W3 done |
| Retrieval | SigLIP + dynamic weighted fusion | W3 hybrid |
| Multimedia | Data quality audit, fix pipeline bugs | W3 data |
| UI | Keyboard shortcuts, submit, search similar | W3 preview |
| LLM | VLM reranking (Qwen2.5-VL 7B) | W3 fusion |

---

## 📋 Chi tiết tuần → xem file riêng:

- [Tuần 1: Core Retrieval](./W1_CoreRetrieval.md)
- [Tuần 2: OCR tiếng Việt](./W2_OCR.md)
- [Tuần 3: Hybrid Search](./W3_HybridSearch.md)
- [Tuần 4: Rerank + UI](./W4_RerankUI.md)
