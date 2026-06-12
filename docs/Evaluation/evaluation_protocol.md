# V-MARS Evaluation Protocol

> **Mục đích:** Khóa cách đo chất lượng retrieval, tránh tối ưu bằng cảm tính. Mọi thay đổi ảnh hưởng ranking/search phải benchmark và ghi vào `docs/Evaluation/experiment_log.md`.

---

## 1. Bộ query chuẩn nội bộ

Tối thiểu trước 25/6/2026 phải có **50 query** có ground truth.

Trong W1, team được phép tạo trước **50 seed queries** ở `data/eval/queries.jsonl` với `ground_truth_status="pending_annotation"`. Đây chưa phải ground truth hoàn chỉnh. Sau khi Multimedia có 10-20 video mẫu và M01/M02 chạy ra frame, Leader + LLM phải annotate `ground_truth` thật cho từng query.

| Loại query | Số lượng tối thiểu | Tín hiệu chính |
|---|---:|---|
| Visual scene/action | 15 | OpenCLIP/SigLIP |
| OCR text in frame | 10 | OCR FTS/BM25 |
| ASR speech content | 5 | ASR FTS/BM25 |
| Object/count/color | 10 | Object metadata/filter |
| Mixed | 10 | Hybrid + fusion + rerank |

Format đề xuất: `data/eval/queries.jsonl`.

```json
{"id":"q001","query_vi":"người đi xe máy trên đường phố","query_en":"a person riding a motorbike on a street","type":"visual","expected_signals":["openclip"],"difficulty":"easy","answer_mode":"frame","ground_truth":[{"frame_id":"video_001_f0032","video_id":"video_001","timestamp":32.0}],"ground_truth_status":"verified","notes":""}
```

Seed query chưa annotate dùng format:

```json
{"id":"q001","query_vi":"người đi xe máy trên đường phố đông xe","query_en":"a person riding a motorbike on a busy street","type":"visual","expected_signals":["openclip","siglip"],"difficulty":"easy","answer_mode":"frame","ground_truth":[],"ground_truth_status":"pending_annotation","notes":"Seed query; annotate after sample_v001 frames exist."}
```

Quy tắc annotation:

- Mỗi query có ít nhất 1 frame đúng.
- Cho phép nhiều frame đúng nếu cùng event/shot.
- Nếu query cần đoạn video, ground truth gồm `start_time`, `end_time`.
- Ground truth phải do ít nhất 2 thành viên review với query khó.
- Không tính query `pending_annotation` vào p@5/p@10/MRR. Benchmark script phải skip hoặc báo warning với query chưa có ground truth.
- W1 target: 50 seed queries. W2 target: ít nhất 20 query đã annotate ground truth. Trước 25/6 target: đủ 50 query verified.

---

## 2. Metrics bắt buộc

| Metric | Ý nghĩa | Dùng khi |
|---|---|---|
| Precision@5 | Top 5 có bao nhiêu kết quả đúng | UI/rerank |
| Precision@10 | Top 10 có bao nhiêu kết quả đúng | Milestone phase |
| Recall@20 | Có tìm thấy đáp án trong top 20 không | Retrieval backbone |
| MRR | Đáp án đúng đầu tiên ở rank mấy | Thi live |
| Avg query time | Latency trung bình | Performance |
| Time-to-submit | Thời gian từ nhận query đến submit | Mock competition |
| Crash count | Số lỗi hệ thống | Stability |

Mốc mục tiêu:

| Giai đoạn | p@5 | p@10 | Recall@20 | MRR | Latency không rerank |
|---|---:|---:|---:|---:|---:|
| W1 OpenCLIP baseline | 0.20 | 0.30 | 0.45 | 0.25 | <500ms |
| W2 + OCR | 0.25 | 0.35 | 0.50 | 0.30 | <700ms |
| W3 hybrid | 0.35 | 0.50 | 0.65 | 0.45 | <1000ms |
| W4 rerank/UI | 0.45 | 0.55 | 0.70 | 0.55 | <1000ms |
| Final prep | 0.55+ | 0.65+ | 0.80+ | 0.65+ | <1000ms |

Các số này là target nội bộ, không phải metric chính thức của BTC.

**⚠️ QĐ-W4-1 (Leader, 2026-06-12) — trần GT và KPI pass/fail:**

- GT verified hiện tại (`ground_truth_w2_verified.jsonl`): 28/28 query có ≤4 relevant frames (median 2.5) → **trần toán học p@10 trung bình ≈ 0.25**. Cột p@k trong bảng trên vì vậy CHỈ dùng so sánh tương đối giữa config, KHÔNG dùng làm pass/fail milestone khi relevant set còn mỏng.
- **KPI pass/fail W4:** `hit@10 ≥ 0.5` (tỉ lệ query có ≥1 relevant trong top 10) + `MRR ≥ 0.4`.
- GT 50 query mới: annotate relevant theo **shot/range** (mọi frame trong shot chứa đáp án tính đúng); bảng target p@k xét lại ở W5 khi GT đủ dày.
- **QĐ-W4-2 (latency):** target bảng trên áp dụng cho **máy thi/GPU**; CPU local ghi nhận reference (hiện ~2.2s/query, text-encode chiếm phần lớn), không fail gate.

---

## 3. Benchmark matrix

Mỗi benchmark phải so sánh ít nhất baseline gần nhất.

| Experiment | So sánh |
|---|---|
| OpenCLIP model | ViT-B/32 vs ViT-L/14 |
| Multi-model visual | OpenCLIP vs OpenCLIP+SigLIP |
| OCR | Without OCR vs OCR BM25 vs OCR+fuzzy |
| ASR | Without ASR vs ASR BM25 |
| Object | Without object vs object filter |
| Fusion | Single best channel vs RRF vs weighted |
| Rerank | No rerank vs VLM top10 vs VLM top30 |
| Rerank mode (Tier 0) | `rerank_mode=frame` vs `rerank_mode=clip` (p@5 + latency) |
| Agent | Manual search top5 vs agent top5 |
| UI | Mouse workflow vs keyboard workflow |

---

## 4. Benchmark command

Đề xuất script:

```powershell
python scripts/benchmark.py `
  --queries data/eval/queries.jsonl `
  --mode hybrid `
  --top-k 50 `
  --output data/eval/reports/benchmark_YYYYMMDD.json
```

Output report:

```json
{
  "run_id": "2026-05-17-hybrid-w3",
  "dataset_release": "sample_v001",
  "index_version": "openclip_v001",
  "config": {"fusion":"rrf","rerank":false},
  "metrics": {
    "p_at_5": 0.42,
    "p_at_10": 0.53,
    "recall_at_20": 0.70,
    "mrr": 0.58,
    "avg_query_time_ms": 420
  },
  "failures": [
    {"query_id":"q017","reason":"OCR missed sign text"}
  ]
}
```

---

## 5. Ghi log bắt buộc

Sau mỗi run, thêm entry vào `docs/Evaluation/experiment_log.md`:

- Ngày, branch, module.
- Dataset release và index version.
- Config model/fusion/rerank.
- Metrics trước/sau.
- Kết luận: keep/revert/tune.

**Quy ước artifact report (W4, LD-P2-3):** file report benchmark trong
`data/eval/reports/` CHỈ được sinh từ script (`scripts/benchmark.py`) — **cấm sửa tay
JSON đã commit**, kể cả để bổ sung nhãn honesty. Cần đổi nhãn/flag → rerun script
(sau khi sửa logic) hoặc ghi annotation vào `experiment_log.md` kèm tham chiếu report.
Lý do: dự án có tiền sử overclaim; artifact phải tái lập được từ lệnh chạy.

Không merge thay đổi retrieval nếu:

- p@10 giảm hơn 5% mà không có lý do.
- Latency tăng quá 2 lần.
- Search crash hoặc trả sai schema.

---

## 6. Mock competition protocol

Bắt đầu từ W4:

- 10 query/session.
- 5 phút/query hoặc theo format BTC mới nhất.
- Ghi lại query, chiến thuật search, frame submit, thời gian submit, đúng/sai.
- Mỗi vai trò thực hiện đúng phân vai trong `docs/Competition/competition_strategy.md`.

Metrics mock:

| Metric | Target W4 | Target Final |
|---|---:|---:|
| Correct submission rate | 50% | 70%+ |
| Avg time-to-submit | <3 phút | <90 giây |
| Wrong submit/query | <=1 | <=0.5 |
| Crash/session | 0 | 0 |

---

## 7. Public/private leaderboard handling

Nếu nền tảng thi chỉ hiển thị điểm trên một phần ground truth, như thông báo sơ tuyển 2025 từng nêu 50% ground truth:

- Public score là tín hiệu tham khảo, không phải final score.
- Không đổi toàn bộ model, fusion weights hoặc query parser chỉ vì public score tăng/giảm nhỏ.
- Mỗi submission phải lưu file, config, index, scope và public score.
- Quyết định chỉnh sửa phải dựa trên: public score + internal validation + manual evidence.
- Query Q&A có thể không hiển thị điểm live; không kết luận Q&A sai chỉ vì public score không đổi.

Submission score log:

```json
{
  "submission_id": "sub_001",
  "file": "submissions/sub_001.csv",
  "platform": "codabench_2025_reference",
  "public_score": 0.42,
  "private_score": null,
  "config_version": "fusion_rrf_v003",
  "index_version": "openclip_b1_v002",
  "dataset_scope": "all",
  "notes": "Public score based on partial ground truth"
}
```

Anti-overfit rule:

- Không thay config nếu chỉ cải thiện public score nhưng giảm internal p@10/MRR.
- Không submit version mới liên tục nếu lỗi format chưa được validator xác nhận pass.
- Không tăng trọng số một channel quá mạnh chỉ vì vài query public score tốt.

---

## 8. Acceptance criteria

- [ ] Có 50 query ground truth trước 25/6/2026.
- [ ] Benchmark chạy được bằng 1 command.
- [ ] Mỗi module P0/P1 có ít nhất 1 ablation report.
- [ ] W4 có mock competition report.
- [ ] Mọi thay đổi fusion/rerank/query parser có entry trong experiment log.
- [ ] Mọi submission version có public/private score log nếu nền tảng hỗ trợ.
