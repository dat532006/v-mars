# 🧠 V-MARS MODULE OVERVIEW (13 MODULES — 3 LAYERS)

> Tổng quan kiến trúc kỹ thuật hệ thống **V-MARS** — Vietnamese Multimedia AI Retrieval System.

---

## 📌 PIPELINE TỔNG THỂ

```
┌─────────────── OFFLINE LAYER ──────────────────┐
│  M01: Keyframe Extraction                       │
│  M02: Visual Embedding (OpenCLIP + SigLIP)      │
│  M03: OCR tiếng Việt (PaddleOCR + VietOCR)      │
│  M04: ASR (faster-whisper)                      │
│  M05: Object Detection (YOLOv8)                 │
│  M06: Captioning (BLIP-2)                       │
│  M07: Indexing (Qdrant + PostgreSQL FTS)         │
└────────────────────────────────────────────────┘
                      ↓
┌─────────────── ONLINE LAYER ───────────────────┐
│  M08: LLM Query Understanding                   │
│  M09: Hybrid Retrieval (Vector + BM25 + Filter) │
│  M10: Score Fusion / RRF                        │
│  M11: VLM Reranking (Qwen2.5-VL)               │
│  M13: Agent Mode (Auto-Search Planner)          │
└────────────────────────────────────────────────┘
                      ↓
┌─────────── INTERFACE LAYER ────────────────────┐
│  M12: Interactive Search UI (Manual Mode)        │
└────────────────────────────────────────────────┘
```

---

## 🔧 OFFLINE LAYER (Tiền xử lý & Đánh chỉ mục)

### M01 — Keyframe Extraction
| Item | Chi tiết |
|------|---------|
| **Input** | Video MP4 |
| **Output** | frames/, thumbnails/, frame metadata |
| **Công nghệ** | ffmpeg + PySceneDetect ContentDetector |
| **Script** | `pipelines/extract_frames.py` |
| **Ưu tiên** | P0 — Tuần 1 |

### M02 — Visual Embedding
| Item | Chi tiết |
|------|---------|
| **Input** | Keyframe images |
| **Output** | Vector embeddings (.npy) |
| **Model** | OpenCLIP ViT-L/14 (chính), SigLIP base (phụ) |
| **Script** | `pipelines/run_openclip.py` |
| **Ưu tiên** | P0 — Tuần 1 |

### M03 — OCR tiếng Việt
| Item | Chi tiết |
|------|---------|
| **Input** | Keyframe images |
| **Output** | OCR text + bbox + confidence |
| **Model** | PaddleOCR (detect) + VietOCR (recognize) |
| **Post-process** | Unicode normalize, lowercase, fuzzy match |
| **Script** | `pipelines/run_ocr.py` |
| **Ưu tiên** | P0 — Tuần 2 |

### M04 — ASR (Speech-to-Text)
| Item | Chi tiết |
|------|---------|
| **Input** | Video audio track |
| **Output** | Transcript segments + timestamps |
| **Model** | faster-whisper large-v3 |
| **Script** | `pipelines/run_asr.py` |
| **Ưu tiên** | P1 — Tuần 3 |

### M05 — Object Detection
| Item | Chi tiết |
|------|---------|
| **Input** | Keyframe images |
| **Output** | Object labels, bboxes, counts, colors |
| **Model** | YOLOv8m |
| **Script** | `pipelines/run_objects.py` |
| **Ưu tiên** | P1 — Tuần 3 |

### M06 — Captioning
| Item | Chi tiết |
|------|---------|
| **Input** | Selected keyframes (1/shot) |
| **Output** | English caption text |
| **Model** | BLIP-2 |
| **Script** | `pipelines/run_caption.py` |
| **Ưu tiên** | P2 — Tuần 5 |

### M07 — Indexing
| Item | Chi tiết |
|------|---------|
| **Input** | Embeddings + OCR + ASR + Objects + Captions |
| **Output** | Qdrant collection + PostgreSQL FTS index |
| **Script** | `pipelines/build_index.py`, `build_text_index.py` |
| **Ưu tiên** | P0 — Tuần 1-2 (iterative) |

---

## 🔍 ONLINE LAYER (Tìm kiếm & Xếp hạng)

### M08 — LLM Query Understanding
| Item | Chi tiết |
|------|---------|
| **Input** | Vietnamese natural language query |
| **Output** | Structured JSON: objects, scene, OCR/ASR keywords, query_variants[] |
| **Model** | Qwen2.5 7B / Gemini Flash API |
| **Code** | `backend/search/query_parser.py` |
| **Ưu tiên** | P1 — Tuần 3 |

### M09 — Hybrid Retrieval
| Item | Chi tiết |
|------|---------|
| **Channels** | Vector search + BM25 OCR + BM25 ASR + Object filter + Caption search |
| **Code** | `backend/search/hybrid_search.py` |
| **Ưu tiên** | P1 — Tuần 3-4 |

### M10 — Score Fusion / RRF
| Item | Chi tiết |
|------|---------|
| **Methods** | Weighted fusion + RRF + Dynamic weight by query type |
| **Code** | `backend/search/fusion.py` |
| **Ưu tiên** | P1 — Tuần 3-4 |

### M11 — VLM Reranking
| Item | Chi tiết |
|------|---------|
| **Input** | Top 30-50 candidates + query |
| **Output** | Reranked list with VLM scores |
| **Model** | Qwen2.5-VL 7B |
| **Code** | `backend/search/rerank.py` |
| **Ưu tiên** | P2 — Tuần 4-5 |

---

## 🖥️ INTERFACE LAYER

### M12 — Interactive Search UI (Manual Mode)
| Feature | Chi tiết |
|---------|---------|
| Search box | Text input + filter toggles |
| Result grid | Virtualized, 50-100 results |
| Video preview | Click → play ±10s |
| Filters | Object, color, time, OCR text |
| Search similar | Image-to-image search |
| Submit | One-click + format validation |
| Keyboard | Ctrl+Enter, arrows, Enter |
| **Code** | `frontend/` |
| **Ưu tiên** | P0-P1 — Tuần 2-4 (iterative) |

### M13 — Agent Mode (Auto-Search)
| Item | Chi tiết |
|------|---------|
| **Input** | Vietnamese query + mode config |
| **Output** | Auto-ranked results + explanation |
| **Components** | LLM Planner → Tool Executor → VLM Evaluator |
| **Tools** | semantic_search, ocr_search, asr_search, object_filter, vlm_rerank |
| **Code** | `backend/agent/` |
| **Doc** | `docs/Modules/2.OnlineLayer/M13_AgentMode.md` |
| **Ưu tiên** | P2 — Tuần 4 prototype, Tuần 5-8 production |

---

## 🧩 COMPETITION SUPPORT CONTRACTS

Các phần dưới đây không tách thành module Mxx riêng, nhưng là contract bắt buộc để hệ thống bám plan mới nhất:

| Contract | File chuẩn | Trách nhiệm |
|---|---|---|
| Dataset release + scope filter | `docs/Data/data_pipeline.md` | Manifest, `scope_id`, `video_ids`, batch/range filter |
| Query batch workflow | `docs/Data/query_batch_workflow.md` | Import query file, theo dõi status, selected answer |
| Submission adapter | `docs/Competition/submission_strategy.md` | Export/validate theo format BTC, không hard-code platform |
| Codabench tham khảo 2025 | `docs/Competition/codabench_submission_guide.md` | Adapter tùy chọn nếu 2026 dùng format tương tự |
| Evaluation/public-private score | `docs/Evaluation/evaluation_protocol.md` | Benchmark, score log, chống overfit public leaderboard |

Quy tắc: mọi module search/UI/agent phải nhận `scope_id` hoặc `video_ids`; nếu không có scope thì mặc định `all`.

---

## 🧩 NÂNG CẤP EVENT/TEMPORAL — TIER 0 (PHASE 1) & TIER 1 (PHASE 2)

> Để xử lý lớp truy vấn **NL-based Traffic/Soccer Event** (chuỗi sự kiện theo thời gian + tình huống động). Định nghĩa chuẩn (single source of truth): `docs/RoadMap/MasterRoadMap.md` §"Nâng cấp Event/Temporal". Contract: `docs/ContractForAI/Leader/phase2/event_temporal_retrieval_upgrade_contract.md`.

**Tier 0 — overlay Phase 1 (nâng cấp module có sẵn, KHÔNG tạo module mới):**

| Mã | Hạng mục | Module nâng cấp | Tuần |
|---|---|---|---|
| T0.1 | Clip-level VLM rerank (3–5 frame, toggle) | M11 | W4 |
| T0.2 | Temporal browse UI mượt (human-in-the-loop) | M12 | W3 |
| T0.3 | Dense motion sampling (versioned/additive) | M01 | W4 |

**Tier 1 — module MỚI, Phase 2 bắt đầu W5 (GATED theo đề BTC 25/6):**

| Module | Tên | Layer | Trạng thái |
|---|---|---|---|
| **M14** | Object Tracking & Tracklets | Offline | 🔵 Planned W5 (gated) |
| **M15** | Event/Action Detection (motion-primitive + VLM clip) | Offline | 🔵 Planned W5 (gated) |
| **M16** | Temporal Event & Sequence Search | Online | 🔵 Planned W6 (gated) |

> M14–M16 chỉ commit đầy đủ nếu đề 25/6 thỏa tiêu chí kích hoạt (câu động > 25%, hoặc thi auto, hoặc không cho human-browse). Trước đó: KIS frame-tĩnh + Tier 0 là nền chính.
