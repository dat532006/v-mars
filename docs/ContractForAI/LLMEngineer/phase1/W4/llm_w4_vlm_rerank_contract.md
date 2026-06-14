# 📜 CONTRACT — LLM W4: VLM Reranking (M11) + Tier 0 Clip-level Rerank

> **Role:** LLM / Agent Engineer
> **Phase:** 1 — Foundation
> **Tuần:** W4 (09/06 → 15/06/2026)
> **Milestone:** MVP4 — VLM Reranking (M11) + Tier 0 clip-level rerank
> **Nhánh dự kiến:** `feature/W4-llm-vlm-rerank`
> **Review Buddy:** Leader
> **Trạng thái:** APPROVED

---

## 0. Ngữ cảnh đã nạp

Contract này được lập sau khi đọc đúng nhóm tài liệu bắt buộc cho W4:

1. `docs/VibeCode.md`
2. `docs/Conventions/Rule.md`
3. `docs/Conventions/CodingStandard.md`
4. `docs/TaskBrief/LLMEngineer/phase1/w4.md`
5. `docs/RoadMap/phase1_foundation/W4_RerankUI.md`
6. `docs/Modules/2.OnlineLayer/M11_VLMReranking.md`
7. `docs/Evaluation/ranking_fusion.md` §4
8. `docs/Architecture/api_contract.md`
9. `docs/ContractForAI/Leader/phase2/event_temporal_retrieval_upgrade_contract.md`
10. `backend/search/fusion.py`
11. `backend/search/engine.py`
12. `backend/search/query_parser.py`
13. `backend/utils/translation_rules.py`
14. `backend/database/connection.py`
15. `requirements.txt`
16. `data/eval/ground_truth_w2_verified.jsonl`

### Điều kiện nền

> **⚠️ Erratum 2026-06-14 (honesty fix, review W4):** Premise gốc "`rerank_mode` đã tồn tại trong `SearchFilters`" là **SAI so với `develop`** khi viết contract — field chỉ có trong `api_contract.md` (doc) và nhánh Leader chưa merge. Thực tế: `rerank_mode` về `develop` qua **Leader PR #47** (`feature/W4-leader-mock-benchmark`, pending merge); nhánh này phải **rebase sau khi #47 merge** thì câu "Leader đã có `rerank_mode`" mới đúng. Xem dòng đã sửa bên dưới và mục Dependency §4.4A.

- `rerank_mode` đến `develop` qua Leader PR #47 (pending merge tại thời điểm contract — **chưa có trên `develop` khi viết**); rebase nhánh sau #47. LLM không thêm field mới vào API/schema.
- `SearchResult.channel_scores` đã có placeholder `"vlm": null`.
- Sandbox không có GPU và không truy cập Hugging Face; mọi test phải pass ở skip-path hoặc mock-path.
- W4 chỉ làm Tier 0 clip-level rerank trong M11; không vượt sang Tier 1 M14-M16.

---

## 1. Mục tiêu

Implement VLM reranking có gate an toàn cho top-K fused candidates:

- `frame` mode: chấm 1 frame/candidate.
- `clip` mode: chấm cụm 3–5 frame quanh candidate, graceful downgrade về `frame` nếu thiếu frame.
- Combine score: `final_score = 0.7 * fusion_normalized + 0.3 * vlm_normalized`.
- Default khi `ENABLE_VLM_RERANK` chưa bật: skip rerank, giữ nguyên kết quả.
- Không claim benchmark VLM thật nếu chưa chạy GPU.

---

## 2. Phân rã micro-task

### 4.4A — Design decisions

| Mục | Nội dung |
|---|---|
| Input | W4 task brief, M11 docs, ranking fusion policy, current SearchResult dict |
| Output | Quyết định normalize, gating env var, clip-frame fetch strategy, query_text dùng cho VLM prompt |
| Dependency | Leader cung cấp `rerank_mode` qua PR #47 (pending merge — xem Erratum §0); Retrieval đã có fused results; Multimedia cung cấp frame metadata |
| Risk | Normalize sai làm lệch rank; gate thiếu làm import VLM fail trong sandbox; clip mode thiếu dense frames |

**Quyết định dự kiến:**

- Normalize min-max trên batch candidates đang rerank.
- Gate bằng `ENABLE_VLM_RERANK`, default `"false"`, pattern tương tự `_external_api_enabled()`.
- `query_text` ưu tiên `query_plan.query_vi` khi Leader wire vào request flow.
- Clip frames lấy từ bảng `frames`, cùng `video_id`, gần timestamp nhất, sort lại ascending theo timestamp.

### 4.4B — `backend/search/rerank_model.py` [NEW]

| Mục | Nội dung |
|---|---|
| Input | `image_path`, `image_paths`, `query_text`, env `ENABLE_VLM_RERANK` |
| Output | `vlm_available()`, `model_name()`, `score_frame()`, `score_clip()` |
| Dependency | `transformers`, `torch`, `qwen-vl-utils` chỉ dùng khi chạy GPU thật; import-guard bắt buộc |
| Risk | Sandbox thiếu deps; OOM khi load Qwen2.5-VL; MiniCPM fallback cũng có thể fail |

**Yêu cầu:** lazy load, cache model status, không raise khi deps/model fail, parse số 0–10 bằng regex và clamp.

### 4.4C — `backend/search/rerank_clip.py` [NEW]

| Mục | Nội dung |
|---|---|
| Input | `video_id`, `timestamp`, `n=5` |
| Output | list frame dict hoặc list `frame_path` |
| Dependency | `backend/database/connection.py::get_connection()`, bảng `frames` |
| Risk | Schema frame path/timestamp có thể khác kỳ vọng; dữ liệu dense sampling T0.3 chưa sẵn |

**Yêu cầu:** không raise nếu video không tồn tại; trả list rỗng khi thiếu data.

### 4.4D — `backend/search/rerank.py` [NEW]

| Mục | Nội dung |
|---|---|
| Input | `results`, `query_text`, `rerank_mode`, `top_k`, `enabled` |
| Output | `{"results": [...], "meta": {...}}` |
| Dependency | `rerank_model`, `rerank_clip`, SearchResult dict từ `engine.py`/fusion |
| Risk | Mutate result gốc không kiểm soát; rank pass-through sai; warning/meta không đủ cho UI/debug |

**Yêu cầu:** public entry point duy nhất `rerank_results()`, skip/fallback đúng, combine score đúng, sort lại top reranked.

### 4.4E — `tests/test_rerank.py` [NEW]

| Mục | Nội dung |
|---|---|
| Input | Mock results, mock `vlm_available`, mock `score_frame`, mock `score_clip`, mock `clip_frame_paths` |
| Output | Unit tests pass không cần GPU |
| Dependency | `pytest`, `unittest.mock`, import được modules khi thiếu VLM deps |
| Risk | Test vô tình phụ thuộc DB thật/GPU thật; skip-path không preserve identity |

**Yêu cầu:** tối thiểu 8 test cases theo prompt W4.

### 4.4F — Benchmark structural + wire proposal cho Leader

| Mục | Nội dung |
|---|---|
| Input | `data/eval/ground_truth_w2_verified.jsonl`, unit test formula, skip-path output |
| Output | `rerank_benchmark_w4.md`, `rerank_wire_proposal_w4.md`, `scripts/run_rerank_benchmark.py` |
| Dependency | Baseline W3, Leader wiring, Kaggle/GPU cho real VLM |
| Risk | Claim số real VLM giả; benchmark structural bị hiểu nhầm là benchmark accuracy VLM |

**Yêu cầu:** structural có số thật từ sandbox; real VLM để `PENDING GPU RUN`.

---

## 3. Checklist files

| File | Trạng thái | Ghi chú |
|---|---|---|
| `backend/search/rerank.py` | [NEW] | Entry point public `rerank_results()` |
| `backend/search/rerank_model.py` | [NEW] | Import-guarded VLM client |
| `backend/search/rerank_clip.py` | [NEW] | Fetch neighbor frames cho clip mode |
| `tests/test_rerank.py` | [NEW] | Unit tests GPU-free |
| `requirements.txt` | [MODIFY] | Thêm block comment gated deps cuối file |
| `docs/ContractForAI/LLMEngineer/phase1/W4/rerank_benchmark_w4.md` | [NEW] | Structural + pending real VLM |
| `docs/ContractForAI/LLMEngineer/phase1/W4/rerank_wire_proposal_w4.md` | [NEW] | Đề xuất Leader wire vào request flow |
| `docs/Evaluation/experiment_log.md` | [MODIFY] | Log W4 structural result |
| `scripts/run_rerank_benchmark.py` | [NEW] | Script chạy sau trên Kaggle/GPU, không chạy sandbox |

---

## 4. Output schema — `RerankOutput`

Output của `rerank_results()`:

```json
{
  "results": [
    {
      "frame_id": "video_001_f0015",
      "video_id": "video_001",
      "timestamp": 32.5,
      "rank": 1,
      "score": 0.863,
      "thumbnail_url": "/thumbnails/video_001/thumb_0015.jpg",
      "frame_url": "/frames/video_001/frame_0015.jpg",
      "channel_scores": {
        "openclip": 0.83,
        "siglip": 0.78,
        "ocr": null,
        "asr": null,
        "object": null,
        "caption": null,
        "vlm": 0.9
      },
      "rerank": {
        "fusion_score": 0.847,
        "fusion_normalized": 0.804,
        "vlm_score": 9.0,
        "vlm_normalized": 1.0,
        "final_score": 0.863,
        "mode": "frame"
      }
    }
  ],
  "meta": {
    "model_used": "qwen2.5-vl-7b",
    "candidates_reranked": 30,
    "rerank_time_ms": 28500,
    "rerank_mode": "frame",
    "rerank_skipped": false,
    "warnings": []
  }
}
```

### Schema rule

- `results[i]` giữ nguyên mọi field SearchResult cũ.
- Khi reranked, thêm/cập nhật:
  - `channel_scores.vlm`: float normalized 0–1.
  - `rerank`: `{fusion_score, fusion_normalized, vlm_score, vlm_normalized, final_score, mode}`.
  - `score`: đổi thành `final_score`.
- Khi skip, trả results y nguyên, không sửa `score`, `rank`, `channel_scores`.

---

## 5. Normalize formula

Normalize min-max trong batch candidates đang rerank:

```text
normalized_i = (x_i - min_x) / (max_x - min_x)
```

Edge cases:

- 1 candidate → `[1.0]`.
- Tất cả score bằng nhau → tất cả `0.5`.
- Input `[0, 0.5, 1]` → `[0, 0.5, 1]`.

Final score:

```text
final_score = 0.7 * fusion_normalized + 0.3 * vlm_normalized
```

---

## 6. Gating & fallback rules

| Điều kiện | Hành vi | Warning |
|---|---|---|
| `enabled=False` từ `filters.use_rerank` | Skip ngay, trả results y nguyên | `rerank_disabled` |
| `ENABLE_VLM_RERANK` unset hoặc khác `true` | `vlm_available()=False`, skip | `vlm_unavailable` |
| Deps/model load fail | `vlm_available()=False`, skip | `vlm_unavailable` |
| `rerank_mode` invalid | Default về `frame`, vẫn tiếp tục nếu VLM available | `invalid_rerank_mode_defaulted_to_frame` |
| `rerank_mode="clip"` nhưng candidate có < 3 frame | Downgrade candidate đó về `frame` | `clip_mode_downgraded` |
| Unexpected exception khi Leader wire | Leader catch/log, dùng fused results gốc | `rerank_failed` |

### Env var

```text
ENABLE_VLM_RERANK=false
```

Pattern triển khai phải tương tự `_external_api_enabled()` trong `translation_rules.py`:

- So sánh string lowercase với `"true"`.
- Default an toàn là off.
- Không import model nặng ở module import time.

---

## 7. `requirements.txt` plan

Không cài package mới trong sandbox. Chỉ thêm block comment cuối file:

```text
# Optional VLM rerank dependencies (gated; do not install in sandbox).
# Uncomment only on Kaggle/GPU runtime with ENABLE_VLM_RERANK=true.
# transformers
# accelerate
# qwen-vl-utils
```

Ghi chú:

- `torch` có thể đã do runtime/GPU image cung cấp; không ép cài trong contract này.
- Không thêm action/video model vì Tier 1 ngoài scope W4.

---

## 8. Benchmark plan

### [A] Structural benchmark — sandbox

Mục tiêu: chứng minh skip-path và formula đúng trong môi trường không GPU.

- Chạy 28 query verified trong `data/eval/ground_truth_w2_verified.jsonl` qua `rerank_results(enabled=True)` với `ENABLE_VLM_RERANK` chưa set.
- Kỳ vọng tất cả query có `meta.rerank_skipped=true`.
- Ghi rõ: `p@10 skip-path = X (== baseline W3, vì là identity)`.
- Ghi bảng input/output từ `test_final_score_combination_frame_mode` để chứng minh công thức `0.7/0.3`.

### [B] Real VLM benchmark — Kaggle/GPU

Trạng thái: `PENDING GPU RUN`.

Điều kiện chạy:

- Kaggle/GPU runtime.
- `ENABLE_VLM_RERANK=true`.
- Optional deps đã uncomment/install: `transformers`, `accelerate`, `qwen-vl-utils`.
- Có frame paths hợp lệ trên disk.

Bảng cần điền sau khi chạy thật:

| Mode | p@5 | p@10 | latency avg | latency p95 | model | trạng thái |
|---|---:|---:|---:|---:|---|---|
| frame | PENDING | PENDING | PENDING | PENDING | Qwen2.5-VL 7B / MiniCPM-V 2B | PENDING GPU RUN |
| clip | PENDING | PENDING | PENDING | PENDING | Qwen2.5-VL 7B / MiniCPM-V 2B | PENDING GPU RUN |

Không điền số giả.

---

## 9. Test plan

### Lint

```bash
ruff check backend/search/rerank.py backend/search/rerank_model.py \
            backend/search/rerank_clip.py tests/test_rerank.py
```

### Import sanity

```bash
python -c "
import backend.search.rerank as rerank
import backend.search.rerank_model as rm
assert rm.vlm_available() is False
print('✓ Import OK, default skip')
"
```

### Unit tests

```bash
python -m pytest tests/test_rerank.py -v
```

### Full regression

```bash
python -m pytest tests/ -v
```

### Smoke skip-path với dữ liệu thật

```bash
python -c "
from backend.search.rerank import rerank_results
from backend.search.engine import MockSearchEngine
results = MockSearchEngine().search_by_text('xe máy', top_k=10)
out = rerank_results(results, 'xe máy đỏ', enabled=True)
assert out['meta']['rerank_skipped'] is True
assert out['results'] == results
print('✓ Skip-path preserves results')
"
```

### Trailing whitespace

```bash
git diff --check
```

---

## 10. Required unit test cases

1. `test_skip_when_disabled`
2. `test_skip_when_vlm_unavailable`
3. `test_invalid_mode_defaults_to_frame`
4. `test_normalize_edge_cases`
5. `test_final_score_combination_frame_mode`
6. `test_clip_mode_downgrades_when_not_enough_frames`
7. `test_top_k_pass_through_unchanged`
8. `test_clip_frame_paths_returns_list`

Tất cả test phải pass không cần GPU bằng mock `rerank_model.score_frame`, `rerank_model.score_clip`, `rerank_model.vlm_available`, `rerank_clip.clip_frame_paths`.

---

## 11. Wire proposal scope cho Leader

File `rerank_wire_proposal_w4.md` sẽ mô tả, không tự sửa `routes.py`/`engine.py`:

1. Gọi `rerank_results()` sau fusion, trước khi build response.
2. Mapping:
   - `filters.use_rerank` → `enabled`
   - `filters.rerank_mode` → `rerank_mode`
   - `query_plan.query_vi` → `query_text`
3. Merge `rerank_out.meta.warnings` vào response `meta.warnings`.
4. Catch unexpected rerank exception, log, dùng fused results gốc + warning `rerank_failed`.
5. `ENABLE_VLM_RERANK` và `use_rerank` là 2 điều kiện độc lập; cả hai phải true mới chạy VLM thật.

---

## 12. Risk log & dependency status

| Risk / Dependency | Status | Mitigation |
|---|---|---|
| `transformers` chưa có trong `requirements.txt` | Known | Thêm optional gated comment, không install sandbox |
| Sandbox không GPU / không Hugging Face | Known | Skip-path + mock tests; real benchmark pending Kaggle |
| Qwen2.5-VL 7B OOM | Possible | Fallback MiniCPM-V 2B; nếu fail thì skip |
| Clip mode phụ thuộc Multimedia T0.3 dense sampling | Waiting / partial | `fetch_clip_frames()` best-effort; thiếu frame downgrade |
| Leader chưa wire vào request flow | Waiting | Chỉ tạo wire proposal, không sửa routes/engine |
| Benchmark VLM thật chưa chạy | Pending | Ghi `PENDING GPU RUN`, không claim số giả |
| Mutating results khi skip | High impact | Skip phải return object/list y nguyên; test identity/equality |
| Tier creep sang M14-M16 | Blocked | W4 chỉ M11 frame/clip rerank |

---

## 13. Commit plan sau khi được approve

1. `docs(llm): Tạo contract W4 VLM rerank`
2. `feat(llm): Thêm VLM rerank model và clip frame helpers`
3. `feat(llm): Thêm entrypoint rerank kết hợp fusion và VLM score`
4. `chore(llm): Ghi chú dependencies VLM gated trong requirements`
5. `test(llm): Thêm unit test cho rerank skip path và scoring`
6. `docs(llm): Thêm benchmark structural và script chạy rerank GPU`
7. `docs(llm): Thêm wire proposal rerank cho Leader`
8. `exp(llm): Ghi log structural benchmark W4`

---

## 14. Approval gate

Contract này đang ở trạng thái:

```text
APPROVED
```

Không implement các file sau trước khi user gõ `Approve` hoặc `Bắt đầu sinh code`:

- `backend/search/rerank.py`
- `backend/search/rerank_model.py`
- `backend/search/rerank_clip.py`
- `tests/test_rerank.py`
- `scripts/run_rerank_benchmark.py`
- `requirements.txt`
- `docs/Evaluation/experiment_log.md`


## 15. Approval signature

- **Approved by:** User
- **Date:** 2026-06-12
- **Scope:** Approve contract W4 để chuyển sang implement Bước 3–8.
