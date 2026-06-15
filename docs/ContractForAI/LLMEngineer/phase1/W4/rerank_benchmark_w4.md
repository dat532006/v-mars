# W4 Rerank Benchmark — Structural + Real VLM Pending

> Module: LLM W4 — VLM Reranking (M11) + Tier 0 clip-level rerank
> Date: 2026-06-12
> Config sandbox: `ENABLE_VLM_RERANK=false` / unset

---

## A. Structural benchmark trong sandbox

### Scope

Structural benchmark kiểm tra behavior an toàn của rerank trong môi trường không GPU:

- `rerank_results(enabled=True)` với `ENABLE_VLM_RERANK` chưa set phải skip.
- Skip-path giữ nguyên `results` gốc, không đổi rank/score/channel_scores.
- Unit test mock-path chứng minh normalize và công thức `final_score` đúng.

### Kết quả chạy thật trong sandbox

| Check | Command | Result |
|---|---|---|
| Import sanity | `python -c "import backend.search.rerank as rerank; import backend.search.rerank_model as rm; assert rm.vlm_available() is False"` | PASS |
| Unit tests | `python -m pytest tests/test_rerank.py -q` | PASS — 8/8 |
| Full regression | `python -m pytest tests/ -q` | PASS — 91/91 |
| Py compile | `python -m py_compile ...` | PASS |
| Trailing whitespace | custom check on touched files | PASS |
| Ruff | `ruff check ...` | NOT RUN — `ruff` command not available in current container |

### p@10 skip-path

Vì `ENABLE_VLM_RERANK=false`, rerank là identity transform:

```text
p@10 skip-path = baseline W3/W4 vector path
```

Baseline gần nhất trong `docs/Evaluation/experiment_log.md`:

| Baseline | p@5 | p@10 | MRR | Notes |
|---|---:|---:|---:|---|
| W4 vector_only REAL + autoparse, DB populated | 0.0929 | 0.0714 | 0.2713 | `quality_claimable=true` |

Do đó structural skip-path expected:

```text
p@10 skip-path = 0.0714
```

Không claim improvement vì chưa chạy VLM thật.

### Formula proof từ unit test

Input giả lập trong `test_final_score_combination_frame_mode`:

| Candidate | fusion_score | fusion_norm | vlm_score | vlm_norm | final_score |
|---|---:|---:|---:|---:|---:|
| `high_fusion` | 1.0 | 1.0 | 0.0 | 0.0 | 0.7 |
| `high_vlm` | 0.0 | 0.0 | 10.0 | 1.0 | 0.3 |

Công thức:

```text
final_score = 0.7 * fusion_norm + 0.3 * vlm_norm
```

Kết quả sort đúng: `high_fusion` đứng trước `high_vlm`.

---

## B. Real VLM benchmark

```text
PENDING GPU RUN
```

Điều kiện cần trước khi điền số thật:

- Kaggle/GPU runtime.
- `ENABLE_VLM_RERANK=true`.
- Cài optional deps: `transformers`, `torch`, `accelerate`, `qwen-vl-utils`.
- Hoàn thiện processor API trong `_generate()` nếu cần theo runtime thật.
- Chạy `scripts/run_rerank_benchmark.py` với 28 query verified.

| Mode | p@5 | p@10 | MRR | Avg latency ms | Status |
|---|---:|---:|---:|---:|---|
| frame |  |  |  |  | PENDING GPU RUN |
| clip |  |  |  |  | PENDING GPU RUN |

Không điền số giả cho real VLM.
