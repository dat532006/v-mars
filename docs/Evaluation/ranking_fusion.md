# V-MARS Ranking Fusion Guide

> **Mục đích:** Chuẩn hóa cách kết hợp kết quả từ visual, OCR, ASR, object, caption và VLM. Tài liệu này bổ sung cho M10 và evaluation protocol.

---

## 1. Default strategy

Mặc định dùng **RRF** vì score từ các channel khác thang đo:

- CLIP cosine similarity.
- BM25/FTS score.
- Object filter binary/count.
- Caption score.
- VLM score 0-10.

RRF không cần normalize nên ổn định cho MVP.

```python
def rrf(ranked_lists, k=60):
    scores = {}
    for ranked_list in ranked_lists:
        for rank, doc_id in enumerate(ranked_list, 1):
            scores[doc_id] = scores.get(doc_id, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda item: item[1], reverse=True)
```

---

## 2. Channel policy

| Channel | Khi chạy | Khi bỏ qua |
|---|---|---|
| OpenCLIP | Luôn chạy nếu index có sẵn | Index chưa build |
| SigLIP | Khi GPU/storage cho phép | MVP hoặc latency cao |
| OCR | Query có keyword/chữ hoặc filter bật | Không có OCR index |
| ASR | Query có speech/topic hoặc filter bật | Video không có audio |
| Object | Query có object/count/color hoặc filter bật | Metadata chưa build |
| Caption | Khi caption index có sẵn | P2 chưa chạy |
| VLM | TopK nhỏ, query khó | Latency/OOM/thi cần nhanh |

---

## 3. Weighted fusion khi có benchmark

Chỉ chuyển weighted fusion thành default khi:

- Có ít nhất 50 query ground truth.
- Weighted fusion thắng RRF trên p@10 hoặc MRR.
- Latency không tăng đáng kể.

Initial weights:

| Query type | OpenCLIP | SigLIP | OCR | ASR | Object | Caption |
|---|---:|---:|---:|---:|---:|---:|
| visual | 0.40 | 0.20 | 0.05 | 0.05 | 0.15 | 0.15 |
| ocr | 0.15 | 0.10 | 0.50 | 0.05 | 0.10 | 0.10 |
| asr | 0.15 | 0.10 | 0.05 | 0.50 | 0.10 | 0.10 |
| object | 0.25 | 0.15 | 0.05 | 0.05 | 0.40 | 0.10 |
| mixed | 0.25 | 0.15 | 0.20 | 0.10 | 0.15 | 0.15 |

Weights phải nằm trong config file, không hard-code.

---

## 4. VLM rerank policy

| Mode | TopK rerank | Khi dùng |
|---|---:|---|
| Off | 0 | Query rõ, live speed |
| Fast | 10 | Live query khó |
| Balanced | 30 | Mock/agent mode |
| Deep | 50 | Offline analysis, không dùng mặc định khi thi |

**Chiều input (Tier 0 – T0.1, từ W4):** ngoài TopK còn có `rerank_mode`:

| `rerank_mode` | Input cho VLM | Khi dùng |
|---|---|---|
| `frame` (mặc định) | 1 ảnh candidate | KIS / câu tĩnh, giữ latency thấp |
| `clip` | cụm 3–5 frame quanh candidate | Câu động/sự kiện (vượt/quay đầu/nhường…) |

> `clip` chậm hơn `frame` → chỉ bật cho top-K nhỏ. Event/sequence reasoning đầy đủ là Tier 1 (M14–M16, W5+), không thay thế bằng `rerank_mode=clip`.

Final score đề xuất:

```text
final_score = 0.7 * fusion_score_normalized + 0.3 * vlm_score_normalized
```

Benchmark cần so sánh:

- No rerank.
- Top10 rerank.
- Top30 rerank.
- VLM yes/no prompt vs 0-10 prompt.
- `rerank_mode=frame` vs `rerank_mode=clip` (p@5 và latency).

---

## 5. Ablation plan

Trước 25/6:

- OpenCLIP only baseline.
- OpenCLIP + OCR.
- OpenCLIP + OCR + ASR + Object.
- RRF vs weighted.
- RRF + VLM top10.

Sau 25/6:

- Benchmark theo format dữ liệu BTC.
- Tune weights theo query type thật.
- Freeze config ổn định trước sơ tuyển.

---

## 6. Logging requirement

Mỗi search result phải lưu:

- Rank cuối.
- Channel scores.
- Fusion method.
- Weights used.
- Rerank enabled/disabled.
- VLM model/prompt nếu có.

Điều này giúp replay thất bại sau mock/thi.

---

## 7. Acceptance criteria

- [ ] RRF hoạt động và có unit test.
- [ ] Fusion config tách khỏi code.
- [ ] Benchmark RRF vs weighted có log.
- [ ] VLM top10/top30 có latency report.
- [ ] UI hiển thị được evidence/channel scores cho top result.

