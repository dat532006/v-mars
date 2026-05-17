# 🤖 M13 — Agent Mode (Auto-Search / Trợ lý ảo tự động)

> **Layer:** Online / Interface
> **Owner:** LLM/Agent Engineer
> **Priority:** P2 (Phase 1 W4 prototype → Phase 2 W5-W8 production)
> **Dependencies:** M08 (Query Understanding), M09 (Hybrid Retrieval), M10 (Score Fusion), M11 (VLM Reranking)
> **Tham chiếu cuộc thi:** Mục 4 — *"Hình thức tự động: thử nghiệm hình thức thi tự động giữa các trợ lý ảo thông minh"*

---

## 1. VÌ SAO CẦN MODULE NÀY?

BTC AI Challenge 2026 định hướng **2 hình thức thi:**

| Hình thức | Mô tả | V-MARS module |
|-----------|-------|---------------|
| Truyền thống | Người dùng thao tác trên UI | M12 Search UI |
| **Tự động** | **Trợ lý ảo tự tìm kiếm, không cần người** | **M13 Agent Mode** |

Nếu chỉ có UI mà không có Agent → team **mất 50% khả năng thi đấu**.

---

## 2. KIẾN TRÚC AGENT

```
Vietnamese Query (text)
    ↓
┌─────────────────────────────────────────┐
│  AGENT PLANNER (LLM)                    │
│  "Phân tích query → chọn strategy"       │
│                                          │
│  Input: query string                     │
│  Output: execution plan (list of tools)  │
└────────────────┬────────────────────────┘
                 ↓
┌─────────────────────────────────────────┐
│  TOOL EXECUTOR                          │
│  Chạy từng tool theo plan               │
│                                          │
│  Tools available:                        │
│  ├── semantic_search(query_en, top_k)   │
│  ├── ocr_search(keywords, fuzzy)        │
│  ├── asr_search(keywords)               │
│  ├── object_filter(labels, counts)      │
│  ├── color_filter(colors)               │
│  ├── temporal_expand(frame_id, ±sec)    │
│  ├── search_similar(frame_id, top_k)    │
│  ├── vlm_rerank(candidates, query)      │
│  └── refine_search(query_variant)       │
└────────────────┬────────────────────────┘
                 ↓
┌─────────────────────────────────────────┐
│  RESULT EVALUATOR (VLM)                 │
│  "Top kết quả có match query không?"     │
│                                          │
│  - Score 0-10 cho mỗi candidate         │
│  - Nếu score < threshold → retry        │
│  - Nếu score OK → submit                │
└────────────────┬────────────────────────┘
                 ↓
┌─────────────────────────────────────────┐
│  SUBMISSION / OUTPUT                    │
│  - Top-K results + confidence scores    │
│  - Explanation (vì sao chọn)            │
│  - Auto-submit nếu confident            │
└─────────────────────────────────────────┘
```

---

## 3. AGENT PLANNER — Chi tiết

### 3.1. Input
```json
{
  "query": "người phụ nữ đứng trước tấm biển có chữ UBND",
  "mode": "auto",
  "max_iterations": 3,
  "time_budget_ms": 5000,
  "auto_submit": false,
  "filters": {
    "scope_id": "all",
    "video_ids": []
  }
}
```

### 3.2. LLM Planning Prompt

```
Bạn là trợ lý AI tìm kiếm video. Phân tích truy vấn và tạo kế hoạch tìm kiếm.

Query: "{query}"

Available tools:
1. semantic_search(query_en, top_k) - Tìm theo ngữ nghĩa hình ảnh
2. ocr_search(keywords, fuzzy=true) - Tìm chữ trong ảnh
3. asr_search(keywords) - Tìm trong lời nói
4. object_filter(labels, min_count) - Lọc theo vật thể
5. vlm_rerank(candidates, query) - Chấm lại top kết quả
6. search_similar(frame_id) - Tìm ảnh giống
7. temporal_expand(frame_id, seconds) - Xem frame lân cận

Tạo execution plan (JSON):
{
  "analysis": "Mô tả ngắn về query",
  "primary_signal": "semantic|ocr|asr|object",
  "steps": [
    {"tool": "...", "params": {...}, "reason": "..."},
    ...
  ],
  "fusion_strategy": "rrf|weighted",
  "confidence_threshold": 0.7,
  "answer_mode": "frame",
  "scope_id": "all"
}
```

### 3.3. Output Plan ví dụ

```json
{
  "analysis": "Tìm người phụ nữ đứng trước biển UBND. Cần kết hợp visual (người phụ nữ) + OCR (chữ UBND)",
  "primary_signal": "ocr",
  "steps": [
    {
      "tool": "ocr_search",
      "params": {"keywords": ["UBND"], "fuzzy": true},
      "reason": "Lọc frame có chữ UBND trước (tín hiệu mạnh nhất)"
    },
    {
      "tool": "semantic_search",
      "params": {"query_en": "a woman standing in front of a government sign", "top_k": 100},
      "reason": "Tìm thêm bằng visual"
    },
    {
      "tool": "object_filter",
      "params": {"labels": ["person"], "min_count": 1},
      "reason": "Đảm bảo có người trong frame"
    },
    {
      "tool": "vlm_rerank",
      "params": {"query": "người phụ nữ đứng trước tấm biển có chữ UBND", "top_k": 30},
      "reason": "Chấm lại top kết quả bằng VLM"
    }
  ],
  "fusion_strategy": "weighted",
  "confidence_threshold": 0.7,
  "answer_mode": "frame",
  "scope_id": "all"
}
```

---

## 4. TOOL REGISTRY

| Tool | Backend Function | Latency | Khi nào dùng |
|------|-----------------|---------|--------------|
| `semantic_search` | `hybrid_search.vector_search()` | ~100ms | Mọi query |
| `ocr_search` | `hybrid_search.ocr_bm25()` | ~50ms | Có chữ cụ thể |
| `asr_search` | `hybrid_search.asr_bm25()` | ~50ms | Có lời nói |
| `object_filter` | `hybrid_search.object_filter()` | ~30ms | Có object rõ ràng |
| `color_filter` | `hybrid_search.color_filter()` | ~20ms | Có màu cụ thể |
| `vlm_rerank` | `rerank.vlm_rerank()` | ~2000ms | Sau khi có top candidates |
| `search_similar` | `hybrid_search.image_search()` | ~100ms | Khi có anchor frame |
| `temporal_expand` | `hybrid_search.temporal()` | ~20ms | Khi cần context |
| `refine_search` | Gọi lại pipeline với query variant | ~200ms | Khi kết quả ban đầu kém |

Mọi tool phải nhận `scope_id` hoặc `video_ids` từ request/query batch. Agent không được đề xuất hoặc auto-submit kết quả ngoài scope hiện tại.

---

## 5. RESULT EVALUATOR

### 5.1. Self-evaluation Prompt (VLM)

```
Đánh giá xem hình ảnh này có match truy vấn không.

Truy vấn: "{query}"
Hãy cho điểm 0-10:
- 10: Chính xác hoàn toàn
- 7-9: Rất phù hợp
- 4-6: Phù hợp một phần
- 1-3: Ít liên quan
- 0: Không liên quan

Trả về JSON: {"score": X, "reason": "..."}
```

### 5.2. Retry Logic

```python
MAX_ITERATIONS = 3
CONFIDENCE_THRESHOLD = 0.7

for iteration in range(MAX_ITERATIONS):
    results = execute_plan(plan)
    top_score = evaluate(results[0], query)
    
    if top_score >= CONFIDENCE_THRESHOLD:
        return submit(results[:5])
    
    # Retry: expand query hoặc thay strategy
    plan = replan(query, results, feedback=f"Top score chỉ {top_score}")
```

---

## 6. API ENDPOINTS

### 6.1. Agent Search (Auto)

```
POST /api/agent/search
{
  "query": "người phụ nữ đứng trước biển UBND",
  "mode": "auto",
  "max_iterations": 3,
  "time_budget_ms": 5000,
  "auto_submit": false,
  "filters": {"scope_id": "all", "video_ids": []}
}

Response:
{
  "success": true,
  "data": {
    "results": [...],
    "plan": { "steps": [...], "iterations_used": 2 },
    "explanation": "Tìm được 3 frame phù hợp. Frame f1234 có score cao nhất (0.85) vì có cả chữ UBND và người phụ nữ.",
    "confidence": 0.85,
    "auto_submitted": false
  },
  "meta": {
    "total_time_ms": 3200,
    "tools_used": ["ocr_search", "semantic_search", "vlm_rerank"]
  }
}
```

### 6.2. Agent Explain

```
POST /api/agent/explain
{
  "query": "...",
  "frame_id": "video_001_f0042"
}

Response:
{
  "explanation": "Frame này match vì: (1) OCR phát hiện chữ 'UBND' confidence 0.92, (2) Semantic similarity 0.78 với 'woman standing in front of sign', (3) YOLOv8 detect 1 person",
  "evidence": {
    "ocr_match": {"text": "UBND PHƯỜNG 5", "confidence": 0.92},
    "semantic_score": 0.78,
    "objects": [{"label": "person", "count": 1}]
  }
}
```

---

## 7. CODE STRUCTURE

```
backend/
  agent/
    __init__.py
    planner.py          # LLM planning logic
    executor.py         # Tool executor, chạy plan theo sequence
    evaluator.py        # VLM self-evaluation + retry
    tools.py            # Tool registry, wrapper cho search functions
    prompts/
      planner_prompt.txt
      evaluator_prompt.txt
  api/
    agent_routes.py     # FastAPI endpoints cho agent
```

---

## 8. PHÂN BIỆT MANUAL vs AGENT

| Aspect | Manual (M12) | Agent (M13) |
|--------|:------------:|:-----------:|
| Người dùng | Gõ query, xem kết quả, chọn submit | Gõ query, agent tự tìm |
| Search strategy | User chọn filter | LLM chọn tool |
| Rerank | Optional | Tự động |
| Submit | User click | Agent đề xuất (hoặc auto) |
| Explain | Không | Có giải thích |
| Time | Phụ thuộc user speed | <5 giây/query |
| Use case | Thi thủ công | Thi tự động |

---

## 9. ROADMAP TRIỂN KHAI

| Giai đoạn | Tuần | Output |
|-----------|------|--------|
| Prototype | W4 | Planner + 3 tools (semantic, ocr, vlm_rerank) |
| Basic | W5-W6 | Full tool registry + retry logic |
| Advanced | W7-W8 | Self-evaluation + explain + auto-submit |
| Competition | W9+ | Tune prompts, optimize latency <3s |

---

## 10. RỦI RO

| Rủi ro | Mức | Xử lý |
|--------|-----|-------|
| LLM planning chậm >2s | Cao | Cache plan cho query patterns tương tự |
| Plan sai tool | TB | Fallback: chạy tất cả tools + RRF fusion |
| VLM evaluate sai | TB | Dùng top-3 thay vì top-1, let human verify |
| Không được dùng API ngoài | Cao | Qwen2.5 7B local cho planning, MiniCPM-V cho evaluate |
| BTC không thi hình thức tự động | TB | Module vẫn hữu ích: dùng làm "suggest" mode trong UI |
| Agent chọn kết quả ngoài batch | Cao | Bắt buộc truyền scope xuống từng tool, validate trước submit |
| Public score chỉ là partial ground truth | TB | Agent tuning phải dựa thêm internal validation, không overfit leaderboard tạm |

---

## 11. BENCHMARK TARGETS

| Metric | Target W4 | Target W8 | Target Final |
|--------|:---------:|:---------:|:------------:|
| Auto search p@5 | 0.3 | 0.5 | 0.6+ |
| Avg query time | <10s | <5s | <3s |
| Plan accuracy | 50% | 70% | 80%+ |
| Retry rate | 60% | 40% | 25% |
