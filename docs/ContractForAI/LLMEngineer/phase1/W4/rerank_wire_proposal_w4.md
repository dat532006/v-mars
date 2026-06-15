# W4 Rerank Wire Proposal cho Leader

> Module: LLM W4 — VLM Reranking (M11)
> Status: Proposal only — Leader quyết định vị trí code cụ thể
> Date: 2026-06-12

---

## 1. Vị trí gọi đề xuất

Gọi `rerank_results()` sau bước fusion/ranking chính, trước khi build response cuối cùng cho `/api/search`.

Luồng đề xuất:

```text
parse query -> dispatch channels -> fusion -> rerank_results() -> build SearchResponse
```

Không sửa trực tiếp `routes.py`/`engine.py` trong scope LLM W4 này.

---

## 2. Mapping field

| Source | Target trong `rerank_results()` | Notes |
|---|---|---|
| `filters.use_rerank` | `enabled` | Request-level gate |
| `filters.rerank_mode` | `rerank_mode` | `frame` hoặc `clip`; invalid tự default frame |
| `query_plan.query_vi` | `query_text` | Ưu tiên query tiếng Việt gốc/đã chuẩn hóa cho VLM prompt |
| `top_k` hoặc rerank config | `top_k` | Default trong module là 30 |

Ví dụ pseudocode:

```python
try:
    rerank_out = rerank_results(
        fused_results,
        query_text=query_plan.get("query_vi") or request.query,
        rerank_mode=filters.rerank_mode,
        top_k=min(request.top_k, 30),
        enabled=filters.use_rerank,
    )
    final_results = rerank_out["results"]
    response_meta["rerank"] = rerank_out["meta"]
    response_meta.setdefault("warnings", []).extend(rerank_out["meta"].get("warnings", []))
except Exception:
    logger.exception("rerank failed")
    final_results = fused_results
    response_meta.setdefault("warnings", []).append("rerank_failed")
```

---

## 3. Warning/meta merge

`rerank_out["meta"]["warnings"]` nên được gộp vào response-level `meta.warnings` để UI/debug nhìn thấy các trạng thái:

- `rerank_disabled`
- `vlm_unavailable`
- `invalid_rerank_mode_defaulted_to_frame`
- `clip_mode_downgraded`
- `rerank_failed` nếu catch ngoài dự kiến ở tầng API

---

## 4. Guard runtime

Nếu `rerank_results()` raise ngoài dự kiến:

1. Catch exception ở tầng request.
2. Log exception.
3. Trả `fused_results` gốc.
4. Thêm warning `rerank_failed`.

Không để lỗi VLM làm fail search API.

---

## 5. Hai gate độc lập

VLM thật chỉ chạy khi cả hai điều kiện đều true:

```text
filters.use_rerank == true
ENABLE_VLM_RERANK == true
```

Nếu request bật rerank nhưng env chưa bật, output phải skip với warning `vlm_unavailable` và giữ nguyên results.
