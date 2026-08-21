# Dense-1fps Runtime Validation

## 1. Full-fusion latency

Benchmark được chạy qua live HTTP operator API với:

- 100 queries
- arm1 + arm2 + arm3
- top = 100
- k = 3
- precomputed VinAI English queries
- degraded_queries = []

### Baseline

- mean: 660.9 ms
- p50: 626.2 ms
- p95: 910.1 ms
- max: 1084.9 ms

### Dense

- mean: 723.3 ms
- p50: 680.0 ms
- p95: 1050.5 ms
- max: 1166.9 ms

Dense p50 tăng khoảng 8.6% so với baseline nhưng vẫn thấp hơn nhiều so với runtime gate 3000 ms.

**Latency gate: PASS**

## 2. Peak RSS

Dense full-fusion service được monitor trong quá trình chạy benchmark 100 query.

- Peak RSS: 6135.34 MB
- Peak RSS: 5.992 GB

Runtime memory gate:

- required: <= 20 GB
- measured: 5.992 GB

**Memory gate: PASS**

## 3. Verdict

Dense-1fps candidate đáp ứng đầy đủ runtime constraints:

- full-fusion p50 <= 3000 ms: PASS
- peak RSS <= 20 GB: PASS

Candidate có thể tiếp tục sang bước artifact packaging, hash verification và transfer sang máy 32GB.
