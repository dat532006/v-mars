# 📜 CONTRACT C6 — Benchmark & Submission Validate Scripts

> **Role:** Leader / System Architect
> **Phase:** 1 — Foundation | **Tuần:** W1
> **Task Brief ref:** `docs/TaskBrief/Leader/phase1/w1.md` → Task 1.5e,f
> **Ngày tạo:** 17/5/2026
> **Trạng thái:** ✅ ĐÃ APPROVE (17/5/2026 16:39)

---

## 1. CHECKLIST PLAN

| # | Việc | File | Status |
|---|------|------|--------|
| 1 | Tạo `scripts/benchmark.py` — Load queries, gọi API search, tính P@5/P@10/MRR, export JSON report | `[NEW]` | ⬜ |
| 2 | Tạo `scripts/validate_submission.py` — Validate CSV submission file format | `[NEW]` | ⬜ |
| 3 | Tạo `data/eval/sample_queries.jsonl` — 10 sample queries cho benchmark test | `[NEW]` | ⬜ |
| 4 | Verify: benchmark chạy, report JSON xuất file | Test | ⬜ |
| 5 | Verify: validate script detect lỗi format | Test | ⬜ |

**Tổng: 3 files [NEW]**

---

## 2. RISK ASSESSMENT

| Rủi ro | Xác suất | Tác động | Giải pháp |
|--------|----------|----------|-----------|
| Ground truth chưa có | Cao (W1) | Thấp | Benchmark mode "no-ground-truth": chỉ log results, skip P@K |
| BTC format chưa công bố | Cao | Thấp | Validate dùng generic CSV, adapter pattern cho future format |
| API server chưa chạy khi benchmark | Trung bình | Thấp | Benchmark kiểm tra connection trước, exit sớm nếu fail |

---

## 3. MÔ PHỎNG CODE

### 3.1. `scripts/benchmark.py` (~130 dòng)

```
Usage:
  py scripts/benchmark.py --queries data/eval/sample_queries.jsonl
  py scripts/benchmark.py --queries data/eval/sample_queries.jsonl --ground-truth data/eval/ground_truth.jsonl
  py scripts/benchmark.py --api-url http://localhost:8000
```

Outputs: `submissions/benchmark_report_<timestamp>.json`

### 3.2. `scripts/validate_submission.py` (~80 dòng)

```
Usage:
  py scripts/validate_submission.py submissions/sub_001.csv
  py scripts/validate_submission.py submissions/sub_001.csv --format generic_csv
```

Checks: required columns, valid frame_ids, no duplicates, encoding.

### 3.3. `data/eval/sample_queries.jsonl` (10 queries)

```jsonl
{"query_id": "q001", "query": "a person riding a motorbike", "type": "kis"}
{"query_id": "q002", "query": "a car on the road", "type": "kis"}
...
```

---

## ⏸️ WAIT FOR APPROVE
