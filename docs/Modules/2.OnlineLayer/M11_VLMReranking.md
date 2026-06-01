# ⭐ M11 — VLM RERANKING

> **Layer:** Online | **Priority:** P2 | **Tuần:** 4-5 | **Owner:** LLM/Agent Engineer

---

## 📌 MỤC ĐÍCH

Dùng Vision-Language Model (VLM) để **xếp hạng lại** top candidates từ M10. VLM nhìn trực tiếp vào ảnh + đọc query → cho điểm chính xác hơn embedding similarity. Đây là **vũ khí bí mật** giúp đưa kết quả đúng từ top-50 lên top-5.

> **🧩 Tier 0 – T0.1 (overlay, W4):** M11 hỗ trợ 2 chế độ qua param `rerank_mode`:
> - `frame` (mặc định, cho KIS): chấm trên **1 ảnh** candidate — giữ latency thấp.
> - `clip`: chấm trên **cụm 3–5 frame** quanh candidate, prompt hỏi *sự kiện/nhân quả* — giúp câu động (vượt/quay đầu/nhường…).
>
> Đây chỉ là *chế độ thêm* trên M11, KHÔNG phải module mới. Event/sequence reasoning đầy đủ (decompose chuỗi + verify thứ tự) thuộc **Tier 1: M14–M16**, bắt đầu W5, gated theo đề BTC 25/6. Xem `docs/RoadMap/MasterRoadMap.md` §"Nâng cấp Event/Temporal".

---

## 🔧 MODEL & PIPELINE

### Model

| Model | VRAM | Tiếng Việt | Tốc độ | Khuyến nghị |
|-------|------|-----------|--------|------------|
| **Qwen2.5-VL 7B** | ~8GB | Tốt | ~1s/image | Primary |
| MiniCPM-V 2B | ~3GB | Khá | ~0.5s/image | Fallback GPU yếu |
| Gemini Flash API | 0 | Rất tốt | ~0.5s/image | Nếu có internet |

### Flow xử lý

```
Top 30-50 candidates (từ M10) + original query
  ↓
[1] Load candidate images
  ↓
[2] Với mỗi candidate:
    - Prompt VLM: "Does this image match the query: {query}?"
    - VLM output: relevance score 0-10
  ↓
[3] Sort by VLM score descending
  ↓
[4] Combine: 0.7 × fusion_score + 0.3 × vlm_score (normalized)
  ↓
Output: Reranked top 20 → gửi đến M12 UI
```

### Prompt Strategy

```
Prompt (scoring):
"Given the query: '{query}'
Look at this image and rate how well it matches the query.
Score from 0 (no match) to 10 (perfect match).
Only output the number."

Prompt (yes/no faster):
"Does this image show: '{query}'? Answer only 'yes' or 'no'."
```

### Batch vs Sequential

| Chiến lược | Khi nào | Latency |
|-----------|--------|---------|
| **Top 30 sequential** | Thi live, cần nhanh | ~30s |
| **Top 50 batch** | Thi tự động, có thời gian | ~50s |
| **Top 10 only** | GPU yếu, cần cực nhanh | ~10s |

> ⚠️ **Trade-off:** Rerank nhiều hơn = chính xác hơn nhưng chậm hơn. Tune số candidates dựa trên benchmark.

---

## 📁 OUTPUT

```json
{
  "reranked_results": [
    {
      "frame_id": "video_001_f0015",
      "fusion_score": 0.847,
      "vlm_score": 9,
      "vlm_normalized": 0.9,
      "final_score": 0.863,
      "rank": 1
    }
  ],
  "model_used": "qwen2.5-vl-7b",
  "candidates_reranked": 30,
  "rerank_time_ms": 28500
}
```

---

## ⚠️ RỦI RO & FALLBACK

| Rủi ro | Cách xử lý |
|--------|-----------|
| GPU OOM | MiniCPM-V 2B (3GB) hoặc chỉ rerank top 10 |
| VLM quá chậm | Skip rerank, dùng fusion score trực tiếp |
| VLM hallucinate score | Dùng yes/no prompt thay vì 0-10, đếm yes probability |
| Không được dùng API | Qwen2.5-VL local, preload model khi khởi động |

---

## ✅ TIÊU CHÍ HOÀN THÀNH

- [ ] Code `backend/search/rerank.py`
- [ ] Rerank top 30 candidates trong < 30s
- [ ] Precision@5 tăng ≥15% so với không rerank
- [ ] Fallback: skip rerank nếu GPU không đủ
- [ ] Benchmark được ghi log
- [ ] **(Tier 0 – T0.1)** Param `rerank_mode=frame|clip`; mặc định `frame`; mode `clip` nhận 3–5 frame/candidate; benchmark riêng `frame` vs `clip` về p@5 và latency
