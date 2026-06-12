# CONTRACT - Leader W2 Remaining Ground Truth + Benchmark + Integration

> **Role owner:** Leader / System Architect
> **Tuần:** W2 - Phase 1
> **Nhánh:** `feature/W2-leader-ocr-api-benchmark`
> **Ngày tạo:** 2026-05-25
> **Trạng thái:** GROUP A COMPLETED - GROUP B/C CHƯA APPROVE/RUN
> **Nguồn task:** `docs/TaskBrief/Leader/phase1/w2.md`

---

## 1. Lý Do Tạo Contract

Sau khi cập nhật Leader W2 taskbrief, phần code-path API/benchmark harness đã có từ contract cũ, nhưng còn các task mới hoặc task chưa có runtime evidence:

| Task | Trạng thái hiện tại | Kết luận |
|---|---|---|
| Task 2.4A - API mở rộng OCR/detail | Code path đã có trong `backend/api/routes.py`; runtime OCR detail thật còn chờ OCR import | Không mở code contract mới, chỉ cần runtime verification khi có data |
| Task 2.4B - DB/FTS integration support | Schema/FTS smoke đã verify trong contract cũ; actual OCR index còn chờ Retrieval/Multi artifacts | Theo dõi trong integration evidence |
| Task 2.4B.5 - Ground truth verified cho benchmark W2 | **Đã làm Group A sau approve**; `data/eval/queries.jsonl` hiện 28 verified / 32 pending | Hoàn tất annotation package, còn chờ Group B benchmark |
| Task 2.4C - Benchmark 20 query + experiment log | `scripts/benchmark.py` đã có harness; chưa có W2 benchmark run/log; quality metric cần ground truth bridge | Cần contract này |
| Task 2.4D - Integration test và handoff | Chưa thể pass vì thiếu `data/ocr`, `ocr_search.py`, `hybrid_search.py`, UI thật | Cần contract này để ghi blocker/evidence đúng |

Điểm mới phát hiện: `scripts/benchmark.py` hiện tính metric qua `--ground-truth` file dạng `query_id -> relevant_frames`; trong khi `data/eval/queries.jsonl` dùng field `ground_truth`. Vì vậy sau khi annotate query, Leader phải tạo bridge file hoặc cập nhật benchmark adapter, nếu không quality benchmark vẫn không tính được p@k/MRR.

---

## 2. Phạm Vi

### In scope

- Annotate tối thiểu 20 query verified nếu có đủ visual/frame evidence. **Đã làm Group A: 28 query verified.**
- Tạo ground-truth bridge file cho benchmark nếu không sửa benchmark script. **Đã làm Group A: `data/eval/ground_truth_w2_verified.jsonl`.**
- Chạy smoke benchmark và quality benchmark khi đủ điều kiện.
- Ghi W2 benchmark/integration entry vào `docs/Evaluation/experiment_log.md`.
- Ghi blocker rõ nếu OCR/FTS/hybrid/UI artifact chưa sẵn.

### Out of scope

- Không viết `pipelines/run_ocr.py` (Multimedia).
- Không viết `pipelines/build_text_index.py`, `backend/search/ocr_search.py`, `backend/search/hybrid_search.py` (Retrieval).
- Không sửa UI implementation.
- Không sửa LLM provider/API discipline trong contract này; Group B vẫn pending approval riêng.
- Không tự tạo ground truth giả. Chỉ set `verified` khi đã có evidence frame/thumbnail/top-candidate đủ tin cậy.

---

## 3. Current Evidence Snapshot

- `data/eval/queries.jsonl`: trước Group A có 60 query, 0 `verified`, 60 `pending_annotation`; sau Group A có 28 `verified`, 32 `pending_annotation`.
- `data/eval/reports/`: chỉ thấy report W1/2026-05-22 và `human_review_top10_20260522.csv`; chưa thấy W2 OCR benchmark report.
- `docs/Evaluation/experiment_log.md`: chưa có entry W2 OCR API/benchmark ngày 2026-05-25.
- `backend/search/hybrid_search.py`: chưa tồn tại.
- `backend/search/ocr_search.py`: chưa tồn tại.
- `pipelines/build_text_index.py`: chưa tồn tại.
- `data/ocr/`: chưa tồn tại trong checkout hiện tại.
- `scripts/benchmark.py`: có `--use-ocr`, `warnings`, `models_used`, `query_plan`, `ocr_status`, completed/failed/skipped counts.

---

## 4. Micro-Tasks

### Group A - Ground Truth Annotation Package

**Files dự kiến**

- `[MODIFY] data/eval/queries.jsonl`
- `[NEW] data/eval/ground_truth_w2_verified.jsonl`
- `[OPTIONAL NEW] data/eval/annotation_notes_w2.md`

**Checklist plan**

- [x] Chọn 20-30 query ưu tiên:
  - 10 query visual/object dễ xác minh bằng frame/top candidates.
  - 10 query OCR/mixed để phục vụ W2 OCR/hybrid.
  - Giữ query ASR/temporal khó ở `pending_annotation` nếu chưa có transcript/timeline đủ chắc.
- [x] Với mỗi query được verify, ghi vào `data/eval/queries.jsonl`:
  - `ground_truth_status="verified"`.
  - `ground_truth` có ít nhất `video_id`, `frame_id`, `timestamp`.
  - Query Q&A nếu verify được phải có `answer_text` và `evidence_frame_id`.
  - Query segment chỉ verify khi có `start_time`, `end_time` hợp lý.
- [x] Tạo `data/eval/ground_truth_w2_verified.jsonl` bridge cho `scripts/benchmark.py`:
  - Mỗi dòng: `{"query_id":"q001","relevant_frames":["video_001_f0032"]}`.
  - Chỉ include query đã `verified`.
- [x] Nếu không đủ 20 query verify được, không sửa status bừa; ghi blocker rõ vào experiment log. Kết quả thực tế đủ ngưỡng: 28 query verified; chưa cần blocker `ground_truth_insufficient`.

**Execution log sau approve Group A - 2026-05-25**

- Đã cập nhật `data/eval/queries.jsonl`: 28 query `verified`, 32 query giữ `pending_annotation`.
- Đã tạo `data/eval/ground_truth_w2_verified.jsonl`: 28 dòng bridge, khớp số query verified.
- Đã tạo `data/eval/annotation_notes_w2.md`: ghi nguồn evidence, danh sách query verified, query cố ý giữ pending và lý do.
- Không dùng `data/eval/reports/human_review_top10_20260522.csv` vì query text trong CSV không khớp query list hiện tại.
- Không chạy benchmark trong Group A; Group B vẫn cần approve/run riêng.

**Risk assessment**

| Rủi ro | Mức | Xử lý |
|---|---|---|
| Annotate nhầm vì chỉ dựa vào notes `likely` | Cao | Phải dùng frame/thumbnail/top-candidate evidence; không dùng notes làm ground truth |
| OCR/mixed query chưa có OCR data | Cao | Chỉ verify phần visual rõ; OCR-specific query giữ pending nếu chưa thấy text evidence |
| `queries.jsonl` và bridge file lệch nhau | Medium | Sau khi tạo bridge, đếm số query verified và số dòng bridge phải khớp |
| File data bị coi là generated artifact | Medium | Đây là eval artifact nhỏ, phải ghi rõ trong PR/contract; không commit large media |

**Pseudo/skeleton**

```text
for query in selected_queries:
    open candidate frames/thumbnails from human_review_top10 or API top results
    if evidence clearly satisfies query:
        update query.ground_truth_status = "verified"
        update query.ground_truth = [{video_id, frame_id, timestamp}]
        add bridge line {query_id, relevant_frames}
    else:
        keep pending_annotation
        add annotation note/blocker
```

---

### Group B - Benchmark Smoke + Quality Run

**Files dự kiến**

- `[NEW] data/eval/reports/benchmark_report_<timestamp>.json` (generated by script)
- `[MODIFY] docs/Evaluation/experiment_log.md`
- `[OPTIONAL MODIFY] scripts/benchmark.py` only if bridge file approach is insufficient

**Checklist plan**

- [ ] Start API server locally.
- [ ] Run vector-only smoke benchmark:
  - `python scripts/benchmark.py --queries data/eval/queries.jsonl --use-ocr false --top-k 20`
- [ ] Run OCR-requested smoke benchmark:
  - `python scripts/benchmark.py --queries data/eval/queries.jsonl --use-ocr true --top-k 20`
- [ ] If `ground_truth_w2_verified.jsonl` has >=20 rows, run quality benchmark:
  - `python scripts/benchmark.py --queries data/eval/queries.jsonl --ground-truth data/eval/ground_truth_w2_verified.jsonl --use-ocr false --top-k 20`
  - `python scripts/benchmark.py --queries data/eval/queries.jsonl --ground-truth data/eval/ground_truth_w2_verified.jsonl --use-ocr true --top-k 20`
- [ ] Compare:
  - `completed_queries`, `failed_queries`, `skipped_queries`.
  - `ocr_status`, `warnings`, `models_used`.
  - `fallback_count`, `hybrid_used_count`.
  - p@5/p@10/MRR only if ground truth bridge has >=20 rows.
- [ ] Update `docs/Evaluation/experiment_log.md`:
  - If OCR/hybrid missing: mark smoke only, `fallback_vector_only`, no p@k claim.
  - If OCR/hybrid works and ground truth exists: log quality metrics and limitation.

**Risk assessment**

| Rủi ro | Mức | Xử lý |
|---|---|---|
| API server không start do env/artifact thiếu | Medium | Ghi blocker runtime, không claim benchmark pass |
| `--use-ocr true` fallback vector-only vì Retrieval chưa có hybrid | Cao | Đây là expected blocker; log `ocr_engine_not_available` |
| Quality metric bị tính trên ít hơn 20 query | Cao | Không gọi quality benchmark pass nếu bridge rows <20 |
| Benchmark script không đọc được bridge file | Medium | Sửa script trong contract bổ sung hoặc chuyển bridge schema về đúng `query_id/relevant_frames` |

**Pseudo/skeleton experiment log**

```markdown
### [2026-05-XX] W2 Leader OCR benchmark smoke/quality
- Branch: feature/W2-leader-ocr-api-benchmark
- Query set: data/eval/queries.jsonl
- Ground truth: data/eval/ground_truth_w2_verified.jsonl (<N> verified)
- Reports:
  - vector-only: ...
  - use_ocr=true: ...
- OCR status:
  - fallback_count: ...
  - hybrid_used_count: ...
  - warnings: ...
- Metrics:
  - p@5/p@10/MRR: N/A if verified <20 or OCR/hybrid missing
- Conclusion:
  - Smoke pass/fail
  - Quality benchmark pass/fail/blocker
```

---

### Group C - Integration Test + Handoff Evidence

**Files dự kiến**

- `[MODIFY] docs/Evaluation/experiment_log.md`
- `[MODIFY] docs/ContractForAI/Leader/phase1/W2/leader_w2_ocr_api_benchmark_contract.md`
- `[OPTIONAL NEW] data/eval/reports/w2_integration_notes_<date>.md`

**Checklist plan**

- [ ] Check prerequisites:
  - `data/ocr/*.json` or `data/ocr/sample_v001_ocr_sample.json` exists.
  - `pipelines/build_text_index.py` exists and has imported OCR into DB.
  - `backend/search/ocr_search.py` exists.
  - `backend/search/hybrid_search.py` exists or API reports fallback clearly.
  - UI has mock-first or real OCR evidence rendering evidence.
- [ ] Run API probes:
  - `/api/frame/{frame_id}` returns `ocr: []` + warning before import, or OCR rows after import.
  - `/api/search` with `filters.use_ocr=true` returns `models_used`/warnings truthful.
- [ ] Record status:
  - `PASS`: all artifacts exist and API/UI flow works.
  - `PARTIAL`: Leader API works but teammate artifact missing.
  - `BLOCKED`: no OCR sample/index, cannot integration-test.
- [ ] Update contract old acceptance:
  - Keep source-code items done.
  - Mark runtime benchmark/integration as pending/pass/blocker with evidence.

**Risk assessment**

| Rủi ro | Mức | Xử lý |
|---|---|---|
| Leader accidentally edits Retrieval/Multi scope | Cao | Only probe/review; do not implement teammate-owned modules in this contract |
| Integration test passes mock path only | Medium | Label `mock/smoke` vs `real OCR imported` explicitly |
| Contract status overclaims DONE | Cao | Separate source done, runtime smoke, quality benchmark, integration pass |

**Pseudo/skeleton probes**

```text
GET /api/frame/<known_frame>
expect:
  if OCR imported:
      success true, data.ocr length > 0, bbox array [x,y,w,h]
  else:
      success true, data.ocr == [], warnings include ocr_data_not_available

POST /api/search
body: {query, top_k: 20, filters: {use_ocr: true, scope_id: "all"}}
expect:
  meta.models_used and meta.warnings explain whether OCR/hybrid ran or fell back
```

---

## 5. Dependencies

| Dependency | Owner | Needed for | Current status |
|---|---|---|---|
| OCR sample JSON | Multimedia | Frame detail real OCR, OCR index, OCR/mixed annotation | Missing in checkout |
| Text index builder + OCR search | Retrieval | OCR channel and hybrid benchmark | Missing in checkout |
| Hybrid search module | Retrieval | `use_ocr=true` hybrid benchmark | Missing in checkout |
| Query split / translation fields | LLM | Better vector/OCR routing | Wording/provider still pending Group B |
| UI OCR rendering evidence | UI | 2.4D full integration | Not verified in this contract |
| 20+ verified query evidence | Leader + LLM | Quality p@k/MRR | Missing; contract main task |

---

## 6. Definition Of Done Cho Contract Này

- [ ] Có ít nhất 20 query verified trong `data/eval/queries.jsonl`, hoặc blocker rõ vì thiếu evidence.
- [ ] Có `data/eval/ground_truth_w2_verified.jsonl` khớp số query verified.
- [ ] Chạy được benchmark smoke vector-only và `use_ocr=true`, hoặc ghi rõ API runtime blocker.
- [ ] W2 benchmark report ghi `warnings`, `models_used`, `ocr_status`, fallback counts.
- [ ] `docs/Evaluation/experiment_log.md` có entry W2, tách smoke vs quality.
- [ ] Không claim p@k/MRR nếu verified query <20.
- [ ] Không claim hybrid improvement nếu `hybrid_used_count == 0` hoặc `ocr_engine_not_available`.
- [ ] Contract cũ `leader_w2_ocr_api_benchmark_contract.md` được cập nhật trạng thái runtime thật.
- [ ] 2.4D integration status được ghi `PASS/PARTIAL/BLOCKED`, không để mơ hồ.

---

## 7. Verification Commands Sau Approve

```powershell
# Count annotation status
(Select-String -Path data\eval\queries.jsonl -Pattern 'ground_truth_status":"verified').Count
(Select-String -Path data\eval\queries.jsonl -Pattern 'ground_truth_status":"pending_annotation').Count

# Start API server, terminal riêng
python -m uvicorn backend.app:app --port 8000

# Smoke benchmark
python scripts\benchmark.py --queries data\eval\queries.jsonl --use-ocr false --top-k 20
python scripts\benchmark.py --queries data\eval\queries.jsonl --use-ocr true --top-k 20

# Quality benchmark only if bridge has >=20 rows
python scripts\benchmark.py --queries data\eval\queries.jsonl --ground-truth data\eval\ground_truth_w2_verified.jsonl --use-ocr false --top-k 20
python scripts\benchmark.py --queries data\eval\queries.jsonl --ground-truth data\eval\ground_truth_w2_verified.jsonl --use-ocr true --top-k 20
```

---

## 8. Stop Condition

Dừng tại đây theo VibeCode. Sau khi user/Leader approve contract này mới được:

- sửa `data/eval/queries.jsonl`;
- tạo `data/eval/ground_truth_w2_verified.jsonl`;
- chạy benchmark và ghi `docs/Evaluation/experiment_log.md`;
- cập nhật contract runtime status.

Lệnh approve gợi ý:

```text
Approve contract Leader W2 remaining ground truth + benchmark + integration.
```
