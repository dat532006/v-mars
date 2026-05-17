# 🔍 M09 — HYBRID RETRIEVAL

> **Layer:** Online | **Priority:** P1 | **Tuần:** 3-4 | **Owner:** AI Retrieval Engineer

---

## 📌 MỤC ĐÍCH

Thực hiện tìm kiếm **song song** trên nhiều kênh (vector, OCR, ASR, object, caption) và trả về danh sách candidates cho mỗi kênh. Output được gửi đến M10 Score Fusion.

---

## 🔧 SEARCH CHANNELS

### 6 kênh search song song

| Channel | Index | Input | Output |
|---------|-------|-------|--------|
| **Visual (OpenCLIP)** | FAISS / Qdrant | `query_en` text embedding | top 200 frame_ids + scores |
| **Visual (SigLIP)** | FAISS / Qdrant | `query_en` text embedding | top 200 frame_ids + scores |
| **OCR BM25** | SQLite FTS5 / PG FTS | `ocr_keywords` | top 200 frame_ids + scores |
| **ASR BM25** | SQLite FTS5 / PG FTS | `asr_keywords` | top 200 frame_ids + scores |
| **Object Filter** | PostgreSQL / SQLite | `objects`, `object_counts`, `attributes.color` | filtered frame_ids |
| **Caption BM25** | SQLite FTS5 / PG FTS | `query_variants`, `caption_keywords` | top 200 frame_ids + scores |

### Flow

```
QueryPlan JSON (từ M08)
  ↓
[Parallel Execution]
├── Channel 1: OpenCLIP vector search (query_en → embed → top 200)
├── Channel 2: SigLIP vector search (query_en → embed → top 200)
├── Channel 3: OCR BM25 (ocr_keywords → FTS search → top 200)
├── Channel 4: ASR BM25 (asr_keywords → FTS search → top 200)
├── Channel 5: Object filter (SQL WHERE → filtered set)
└── Channel 6: Caption BM25 (caption text → FTS search → top 200)
  ↓
[Merge] 6 ranked lists → gửi đến M10 Score Fusion
```

### Code skeleton

```python
import asyncio

async def hybrid_search(query_plan: dict, scope: dict | None = None) -> dict[str, list]:
    video_ids = None if scope is None else scope.get("video_ids")
    results = await asyncio.gather(
        search_openclip(query_plan["query_en"], top_k=200, video_ids=video_ids),
        search_siglip(query_plan["query_en"], top_k=200, video_ids=video_ids),
        search_ocr_bm25(query_plan["ocr_keywords"], top_k=200, video_ids=video_ids),
        search_asr_bm25(query_plan["asr_keywords"], top_k=200, video_ids=video_ids),
        filter_objects(query_plan["objects"], query_plan["object_counts"], video_ids=video_ids),
        search_caption_bm25(query_plan.get("query_variants", []), top_k=200, video_ids=video_ids),
    )
    return {
        "openclip": results[0],
        "siglip": results[1],
        "ocr": results[2],
        "asr": results[3],
        "objects": results[4],
        "caption": results[5],
    }
```

---

## ⏱️ PERFORMANCE TARGET

| Metric | Target |
|--------|--------|
| Vector search (FAISS) | < 50ms / query |
| Vector search (Qdrant) | < 100ms / query |
| BM25 OCR/ASR | < 30ms / query |
| Object filter SQL | < 20ms / query |
| Caption BM25 | < 30ms / query |
| **Total hybrid (parallel)** | **< 200ms** |

---

## ✅ TIÊU CHÍ HOÀN THÀNH

- [ ] Code `backend/search/hybrid_search.py`
- [ ] 6 channels chạy parallel
- [ ] Mọi channel nhận và áp dụng `scope_id`/`video_ids`
- [ ] Total latency < 200ms
- [ ] Trả đúng format cho M10 fusion
