# 🔀 M10 — SCORE FUSION / RRF

> **Layer:** Online | **Priority:** P1 | **Tuần:** 3-4 | **Owner:** AI Retrieval Engineer

---

## 📌 MỤC ĐÍCH

Kết hợp ranked lists từ 6 search channels (M09) thành **1 ranked list duy nhất**, với trọng số phù hợp theo loại query.

---

## 🔧 THUẬT TOÁN

### 1. RRF — Reciprocal Rank Fusion (Default)

Không cần normalize score, chỉ dùng thứ hạng:

```python
from collections import defaultdict

def rrf(ranked_lists: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    scores = defaultdict(float)
    for ranked_list in ranked_lists:
        for rank, doc_id in enumerate(ranked_list, start=1):
            scores[doc_id] += 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda x: x[1], reverse=True)
```

### 2. Dynamic Weighted Fusion

Dùng khi muốn tune chính xác hơn RRF:

```
final_score(frame) =
    w_openclip  × score_openclip(frame)
  + w_siglip    × score_siglip(frame)
  + w_ocr       × score_ocr(frame)
  + w_asr       × score_asr(frame)
  + w_object    × score_object(frame)
  + w_caption   × score_caption(frame)
```

### Dynamic Weight by Query Type

| Query type | OpenCLIP | SigLIP | OCR | ASR | Object | Caption |
|-----------|---------|--------|-----|-----|--------|---------|
| `visual` | 0.40 | 0.20 | 0.05 | 0.05 | 0.15 | 0.15 |
| `ocr` | 0.15 | 0.10 | 0.50 | 0.05 | 0.10 | 0.10 |
| `asr` | 0.15 | 0.10 | 0.05 | 0.50 | 0.10 | 0.10 |
| `object` | 0.25 | 0.15 | 0.05 | 0.05 | 0.40 | 0.10 |
| `mixed` | 0.25 | 0.15 | 0.20 | 0.10 | 0.15 | 0.15 |
| `kis` | 0.35 | 0.20 | 0.10 | 0.05 | 0.15 | 0.15 |
| `qa` | 0.10 | 0.05 | 0.35 | 0.35 | 0.05 | 0.10 |
| `temporal` | 0.25 | 0.10 | 0.15 | 0.25 | 0.10 | 0.15 |
| `unknown` | RRF default | RRF default | RRF default | RRF default | RRF default | RRF default |

> Trọng số này **cần tune** dựa trên benchmark → ghi vào `docs/Evaluation/experiment_log.md`.

### 3. Kết hợp RRF + Weighted

**Khuyến nghị:** Dùng RRF làm default. Khi có đủ benchmark data → chuyển sang weighted fusion với trọng số đã tune.

---

## 🔧 FLOW

```
6 ranked lists (từ M09)
  ↓
[1] Score normalization (min-max per channel)
  ↓
[2] Apply weights theo query_type (từ M08)
  ↓
[3] Weighted sum → combined score per frame
  ↓
[4] Sort descending → top 100 unique candidates
  ↓
[5] (Optional) Object filter: loại frame không match object count
  ↓
Output: top 50-100 candidates → gửi đến M11 VLM Reranking
```

---

## 📁 OUTPUT

```json
{
  "fused_results": [
    {
      "frame_id": "video_001_f0015",
      "final_score": 0.847,
      "channel_scores": {
        "openclip": 0.92,
        "siglip": 0.85,
        "ocr": 0.95,
        "asr": 0.0,
        "object": 1.0,
        "caption": 0.4
      },
      "rank": 1
    }
  ],
  "fusion_method": "weighted",
  "weights_used": {"openclip": 0.25, "siglip": 0.15, "ocr": 0.20, ...},
  "total_candidates": 87
}
```

---

## 🔌 DEPENDENCIES

| Package | Ghi chú |
|---------|---------|
| `ranx` | (optional) `pip install ranx` — thư viện fusion chuyên dụng |
| Không cần package đặc biệt | RRF tự implement ~10 dòng |

---

## ✅ TIÊU CHÍ HOÀN THÀNH

- [ ] Code `backend/search/fusion.py`
- [ ] RRF baseline hoạt động
- [ ] Dynamic weighted fusion theo query type
- [ ] Có RRF fallback cho `unknown` hoặc query thiếu channel score
- [ ] Fusion chỉ nhận candidates đã qua scope filter từ M09
- [ ] Benchmark: fusion tốt hơn single-channel ít nhất 10% precision@10
- [ ] Weights config có thể tune qua config file
