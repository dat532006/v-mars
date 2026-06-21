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
| `default` (W5 F-6) | 0.40 | 0.20 | 0.05 | 0.05 | 0.15 | 0.15 |
| `unknown` (query rỗng) | RRF fallback | RRF fallback | RRF fallback | RRF fallback | RRF fallback | RRF fallback |

> Trọng số này **cần tune** dựa trên benchmark → ghi vào `docs/Evaluation/experiment_log.md`.
>
> **W5 F-6 (preset `default`):** query non-empty KHÔNG còn rơi RRF. Parser
> `detect_query_type` không emit `unknown` cho query có nội dung (map → `visual`);
> `resolve_fusion_weights` fallback sang preset `default` (= `visual`,
> openclip-dominant) khi query_type không khớp preset nào. Chỉ query rỗng/whitespace
> mới giữ `unknown` (không có preset → mới dùng RRF fallback). Xem
> `configs/fusion_weights.w4.json` (preset `default`) và contract §3.3 (Option A).

### 3. Kết hợp RRF + Weighted

**Khuyến nghị (cập nhật W5):** `fuse_channel_results(method="auto")` dùng **weighted fusion** khi resolve được preset query-type (kể cả preset `default` cho query non-empty không khớp type cụ thể); **RRF chỉ là fallback** khi không resolve được preset (query rỗng → `unknown`) hoặc lỗi/không đọc được config. Khi có đủ benchmark data → tiếp tục tune trọng số. Xem contract §3.3 (Option A).

---

## 🔧 FLOW

```
6 ranked lists (từ M09)
  ↓
[1] Score normalization (max-norm per channel: chia cho max, clamp ≤0 → 0)
    # Trước W5 là min-max; min-max ép hit thấp nhất về 0 → xoá hit visual tốt
    # (cos≈0.40 bị về 0.0 khi nó là đáy kênh). Đổi theo contract §4 F-1.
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

> **W5 F-4 — `channel_scores.object`:** số `1.0` ở trên chỉ là **minh hoạ**, KHÔNG
> phải hằng số. Kênh object đặt `channel_scores.object` = **score thật**
> (tổng `matched_count` qua các tiêu chí, chuẩn hoá nội kênh trong fusion) để fusion
> phân biệt được các object hit; field hiển thị danh sách instance đã detect nằm ở
> `evidence.objects`. Xem `backend/search/object_filter.py` và contract §3.2 (Option A).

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

---

## 📝 CHANGELOG

- **W5 (2026-06-21):** reconcile doc theo code đã merge của contract `leader_w5_system_review_fix_contract.md` (Option A) — đổi normalization sang **max-norm per channel** (F-1, contract §4), thêm preset **`default`** cho query non-empty/unknown thay vì tụt RRF (F-6, §3.3), `channel_scores.object` ghi **score thật** (matched_count chuẩn hoá nội kênh) thay vì hằng `1.0` minh hoạ (F-4, §3.2). Đây là reconcile doc-theo-code, KHÔNG đổi code.
