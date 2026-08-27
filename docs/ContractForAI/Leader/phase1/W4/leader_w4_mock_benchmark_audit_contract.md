# 📜 CONTRACT — Leader W4: Mock Competition + Benchmark hit@10 + Performance Audit + Dispatch tích hợp

> **Role:** Leader / System Architect
> **Phase / Tuần:** Phase 1 — Foundation · W4 (9/6 → 15/6/2026, mock dời 16/6) · Milestone MVP4
> **Nhánh:** `feature/W4-leader-mock-benchmark`
> **Review Buddy:** cross-role (Retrieval/LLM/UI/Multimedia)
> **Nguồn taskbrief:** `docs/TaskBrief/Leader/phase1/w4.md` (Task 4.0/4.8/4.9), `docs/RoadMap/phase1_foundation/W4_RerankUI.md` (QĐ-W4-1/2/3), `docs/Evaluation/evaluation_protocol.md` (§2 QĐ-W4-1 + §6 mock)
> **Trạng thái:** ✅ **APPROVED (2026-06-13)** — người duyệt: dat532006 (Leader, qua phiên review). Phạm vi approve: phần Leader-owned codeable (hit@10 + KPI gate, `rerank_mode`, doc sync). Các mục cần data thật (50 GT, mock 16/6, perf audit GPU, benchmark real) vẫn OPEN tới khi có evidence — KHÔNG claim DONE.
> **Ref W3 (APPROVED):** `leader_w3_integration_benchmark_contract.md`, `w3_milestone_system_review_and_fix_contract.md`, `docs/Reports/Round1/phase1/W3_weekly_report.md`

---

## 1. 🎯 MỤC TIÊU (bám DoD `w4.md`)

1. **Xác nhận đăng ký thi trước 15/6** + lưu bằng chứng nội bộ (KHÔNG commit thông tin cá nhân).
2. **Thêm metric `hit@10` + KPI pass/fail** (QĐ-W4-1: `hit@10 ≥ 0.5` + `MRR ≥ 0.4`) vào `scripts/benchmark.py` — tiền đề đóng gate Retrieval RT-P1-1.
3. **Chuẩn bị 50 verified GT** (hiện 28) annotate theo **SHOT/RANGE** (phối hợp LLM) — gate quality benchmark + mock.
4. **Re-ingest** `data/vmars.db` sau khi Multimedia rerun ASR (MM-P1-1, PR #46) — chạy `build_text_index.py`, KHÔNG sửa code.
5. **Tổ chức mock competition 16/6** (protocol §6: correct submission rate ≥50%, time-to-submit <3', wrong ≤1, crash 0).
6. **Benchmark 4 mốc W1→W4 bằng REAL model** + viết `experiment_log.md`; chỉ claim MVP4 khi `kpi_claimable=true` (= `quality_claimable` run sạch **AND** `gt_sufficient` ≥50 GT).
7. **Performance audit** latency p50/p95 (máy thi/GPU; CPU reference) + text-encode riêng + grid 100 item + memory.
8. **Dispatch tích hợp:** wire `rerank_mode` (LLM 4.4) + verify `/api/search/similar` (Retrieval 4.3 + UI 4.7) — chỉ THÊM, không vỡ envelope.
9. **Review chéo 4 PR W4** với verdict rõ ràng; develop stable.

---

## 2. 📂 PHẠM VI LEADER SỞ HỮU (chính xác — không lấn role khác)

| File | Loại | Ghi chú |
|---|---|---|
| `scripts/benchmark.py` | [MODIFY] | Thêm `hit@10` + KPI pass/fail `hit@10≥0.5 & MRR≥0.4`; giữ honesty gate |
| `backend/api/models.py` | [MODIFY] | Thêm field `rerank_mode` vào `SearchFilters` (drift vs api_contract — §8 R1) |
| `backend/api/routes.py` | [MODIFY] | Verify dispatch `rerank_mode`/`similar` flow; chỉ THÊM, không vỡ envelope |
| `docs/Architecture/api_contract.md` | [MODIFY] | Đồng bộ `rerank_mode` doc ↔ models; delta dispatch nếu có |
| `backend/database/schema.sql` | [—] | **W4 Leader KHÔNG đổi schema** (§5) trừ khi mock/submission cần — hiện không cần |
| `docs/Evaluation/experiment_log.md` | [MODIFY] | Entry W4 4 mốc, real model, nhãn smoke/quality |
| `docs/Reports/Round1/phase1/*` | [NEW] | Mock report + performance report + (W4 weekly cuối tuần) |
| `data/eval/ground_truth_w2_verified.jsonl` (hoặc file 50 GT mới) | [MODIFY/NEW] | 28 → 50, annotate shot/range (phối hợp LLM) |
| mock protocol / query set mock | [NEW] | `data/eval/` query set + GT cho mock 16/6 |

**KHÔNG đụng (role khác sở hữu):**
- `backend/search/{run_siglip,vector_search,fusion,similar_search,rerank}.py` → **Retrieval/LLM**
- `pipelines/*` (`run_asr.py`, `run_objects.py`, `extract_frames.py`, `run_siglip.py`) → **Multimedia/Retrieval**
- `frontend/src/*` → **UI**
- `pipelines/build_text_index.py` → **Retrieval** (Leader chỉ **chạy** để re-ingest, KHÔNG sửa — R1=A W3)

---

## 3. 🔗 TÍCH HỢP ĐƯỢC APPROVE (điểm chạm file role khác — chỉ qua dispatch/import-guard)

| Điểm chạm | Cơ chế | Owner thật |
|---|---|---|
| `routes.py` truyền `rerank_mode` xuống hybrid | `filters.model_dump()` đã pass (routes.py:290,362) → chỉ cần **thêm field vào `SearchFilters`** để pydantic không drop; hybrid lọc kwargs bằng `inspect.signature` (an toàn backward) | LLM viết `rerank.py` consume `rerank_mode` |
| `/api/search/similar` | **ĐÃ implemented** (routes.py:459 `engine.search_by_frame`); real vector behavior phụ thuộc `similar_search.py` (4.3) | Retrieval viết `similar_search.py` |
| Re-ingest `build_text_index.py` | Leader **chạy lệnh** (`--channels asr --overwrite` versioned guard), KHÔNG sửa file | Retrieval-owned code |

> Leader chỉ thêm **field model + dispatch pass-through + chạy script**. Mọi logic rerank/similar/ingest nằm ở file role khác. Lặp pattern W3 (dispatch qua `model_dump()` + signature filter).

---

## 4. 🗄️ SCHEMA / API CANONICAL CHỐT

### 4.1 Schema DB
**W4 Leader KHÔNG đổi `schema.sql`/`database_schema.md`.** Mock + submission dùng bảng có sẵn (`submission_log`, `query_batches`, `query_items`, `data_scopes`). KHÔNG mở Tier 1 (`tracks`/`events`/`/api/search/event`) — GATED W5+ (§8 R7).

### 4.2 API delta (additive — envelope GIỮ NGUYÊN)
- **`SearchFilters.rerank_mode`** (THÊM field): `Literal["frame","clip"] = "frame"`. Hiện `models.py:15-32` **THIẾU** field này dù `api_contract.md` §2.2 (dòng 134-143) đã đặc tả → drift. Thêm để LLM 4.4 toggle `frame|clip` qua API (R1).
- KHÔNG đổi `success/data/message/meta`. KHÔNG thêm warning code mới ở W4 (trừ khi mock phát sinh — sẽ ghi delta nếu cần). **`rerank_mode`: BỎ field → default `"frame"`; giá trị NGOÀI enum (`frame`/`clip`) bị pydantic REJECT 422** (khớp `models.py` `Literal` + `api_contract.md` §2) — KHÔNG coi-như-frame im lặng.

---

## 5. 🌐 API MỞ RỘNG (đặc tả delta — CHƯA code)

| Endpoint | Delta W4 | Ghi chú |
|---|---|---|
| `POST /api/search` | `filters.rerank_mode` được pass nguyên vào hybrid kwargs (đã có `model_dump()`); chỉ thêm field model | Không đổi trigger dispatch; backward-safe |
| `POST /api/search/similar` | KHÔNG đổi — verify chạy thật khi Retrieval giao `similar_search.py` | Skeleton đã implemented W3 |
| `meta.warnings` | KHÔNG thêm code mới (mock dùng warning sẵn có) | Tránh che data-missing thành engine-failed (bài học W2 P1-3) |

---

## 6. 🌐 BENCHMARK METRIC DELTA (`scripts/benchmark.py`)

- **THÊM `hit@k`**: `hit@10 = 1 nếu top-10 có ≥1 relevant, else 0`; report `mean_hit@10`.
- **THÊM KPI block** trong report: `kpi_pass = (mean_hit@10 ≥ 0.5) AND (mean_mrr ≥ 0.4)` — chỉ tính khi `kpi_claimable=true` (`quality_claimable` run sạch **AND** `gt_sufficient` ≥50 GT); nếu không → `kpi_pass=null` (KHÔNG pass/fail trên số smoke hoặc GT mỏng).
- **p@5/p@10/recall@20** giữ nguyên (báo cáo so sánh config; KHÔNG dùng pass/fail vì trần GT ≈ 0.25, QĐ-W4-1).
- **GIỮ honesty gate hiện tại** (mock_detected / channel_fallback / quality_claimable) — không nới lỏng.
- Unit test cho `hit_at_k` (mirror `precision_at_k`/`mrr` test).

---

## 7. ✅ ACCEPTANCE CRITERIA (mỗi điểm có command verify)

| # | Tiêu chí | Verify |
|---|---|---|
| A1 | `hit@10` có trong benchmark.py + report | `grep -n "hit_at_k\|hit@10" scripts/benchmark.py`; report JSON có `mean_hit@10` |
| A2 | KPI pass/fail đúng (chỉ khi claimable) | report có `kpi_pass`; với run smoke/fallback → `kpi_pass=null` |
| A3 | Unit test hit@k pass | `.\.venv\Scripts\python.exe -m pytest tests/ -k hit` exit 0 |
| A4 | 50 verified GT | `(Get-Content data/eval/<gt_file>.jsonl \| Measure-Object -Line).Lines` = 50; mỗi dòng có `relevant_frames` ≥1 |
| A5 | `rerank_mode` trong SearchFilters + khớp api_contract | `grep -n rerank_mode backend/api/models.py docs/Architecture/api_contract.md` |
| A6 | Envelope không vỡ | response giữ `success/data/message/meta`; `tests/test_w3_integration.py` pass |
| A7 | Re-ingest chạy, không phá OCR/object cũ | sau `build_text_index.py --channels asr --overwrite`: `SELECT COUNT(*) FROM ocr_results/objects` giữ nguyên; asr count đổi đúng |
| A8 | Benchmark 4 mốc real (không mock) | report `models_used` có `openclip` (KHÔNG `mock`); `quality_claimable=true` (run sạch) VÀ `kpi_claimable=true` (cần `gt_sufficient` ≥50 GT) trước khi claim milestone |
| A9 | Mock report §6 đủ 4 metric | report có correct rate / time-to-submit / wrong / crash |
| A10 | Perf audit p50/p95 + text-encode + grid + memory | report latency có percentile + mục text-encode riêng |
| A11 | Lint + compile | `.\.venv\Scripts\ruff.exe check scripts backend/api` + `python -m compileall scripts backend/api` exit 0 |
| A12 | Mỗi file ≤200 dòng/lần | `git diff --stat` từng commit |

---

## 8. ⚠️ RISK ASSESSMENT

| # | Rủi ro | Mức | Phòng tránh |
|---|---|---|---|
| **R1** | **DRIFT `rerank_mode`**: `api_contract.md` §2.2 đặc tả field trong `SearchFilters` nhưng `models.py:15-32` THIẾU → pydantic drop, LLM 4.4 toggle `clip` mất hiệu lực im lặng | **Cao** | Leader THÊM field `rerank_mode` vào `models.py` (Leader-owned) + verify `model_dump()` carry xuống hybrid. Đây là **dispatch LLM đang chờ**, không chỉ "verify" |
| R2 | OOM real model (lặp W2 `real_openclip_oom`) | Cao | Kaggle/Colab GPU (bài học W2 §3.7); nếu fail → log smoke + blocker, KHÔNG claim MVP4 |
| R3 | Chưa đủ 50 GT trước benchmark/mock | Cao | Query `pending_annotation` KHÔNG tính p@k/hit@10 (protocol §1); phối hợp LLM annotate; báo blocker nếu trễ |
| R4 | Đăng ký lỡ 15/6 | Cao | Ưu tiên xác nhận đầu tuần; lưu bằng chứng nội bộ (không commit PII) |
| R5 | Re-ingest phá `ocr_fts`/`objects` W3 | Cao | `--channels asr` versioned, guard `--overwrite` additive; A7 rerun no-op cho OCR/object; chờ Multimedia BÁO xong rerun |
| R6 | Mock crash khi thi | TB | Test toggle ASR/object (UI-P2-1) + edge mock (UI-P2-2) TRƯỚC 16/6; smoke E2E |
| R7 | Kéo sớm Tier 1 (`tracks`/`events`/`/api/search/event`) | TB | W4 chỉ Tier 0 (T0.1 rerank-LLM, T0.3 sampling-MM); Leader KHÔNG tạo bảng events, KHÔNG mở endpoint event |
| R8 | Role khác sửa `routes.py`/`models.py`/`benchmark.py` lấn quyền | TB | Review chặn; nhận PR/đề xuất, Leader merge điểm chạm |
| R9 | ~~Mâu thuẫn TaskBrief target p@10 cũ vs QĐ-W4-1~~ → **RESOLVED (2026-06-13)** | — | TaskBrief Leader w4.md (header dòng 5 + DoD dòng 92) đã sửa: KPI = hit@10≥0.5 & MRR≥0.4 trên ≥50 GT; p@k chỉ so config. Giữ note chống overclaim target p@10 cũ trong experiment_log |
| R10 | Latency CPU local ~2.2s vượt <1000ms | Thấp | QĐ-W4-2: đo trên máy thi/GPU; CPU chỉ reference, KHÔNG fail gate; audit text-encode riêng |

---

## 9. 🚧 DEPENDENCIES

| Leader chờ | Từ ai | Blocking? |
|---|---|---|
| Multimedia rerun ASR clipped (MM-P1-1, PR #46) → BÁO Leader | Multimedia | Cho re-ingest + rerun benchmark (số ASR đổi) — KHÔNG block hit@10 metric |
| PR Retrieval 4.1/4.2/4.3 (SigLIP, fusion v2, similar) | Retrieval | Cho benchmark đủ kênh + similar chạy thật |
| PR LLM 4.4 `rerank.py` | LLM | Cho benchmark có rerank p@5; cần `rerank_mode` field từ Leader trước |
| PR UI 4.6/4.7 (submit/query-batch/similar) | UI | Cho mock workflow 16/6 |
| GPU/Kaggle | team | Real model benchmark + VLM rerank |

| Ai chờ Leader | Cần gì | Khi nào |
|---|---|---|
| **Retrieval** (RT-P1-1) | `hit@10` metric + 50 GT để đóng gate `kpi_claimable=true` (`gt_sufficient`) | TRƯỚC khi claim fusion v2 |
| **LLM** (4.4) | `rerank_mode` field dispatch (R1) | TRƯỚC khi toggle frame/clip |
| **UI** (4.6/4.7) | `/api/search/similar` (đã có), `/api/submit`+query-batch (đã có) | Cho mock; chủ yếu verify, không thêm code mới |
| **Cả team** | 50 GT + query set mock + protocol | Cho mock 16/6 |

---

## 10. 🧾 APPROVED EXCEPTION (luật 200 dòng)

- **Chưa xin exception.** Dự kiến mỗi file ≤200 dòng/lần:
  - `benchmark.py`: `hit_at_k` + KPI block ~30–40 dòng.
  - `models.py`: `rerank_mode` field ~2 dòng.
  - `routes.py`: chỉ verify (0 dòng) hoặc pass-through ~5 dòng.
  - `api_contract.md`/`experiment_log.md`/reports: tài liệu, tách commit theo mục.
- Nếu một file vượt 200 dòng/commit → tách commit, KHÔNG xin vượt.

---

## 11. 🧪 PLAN BENCHMARK / MOCK

### 11.1 Benchmark 4 mốc (real model)
| Mục | Chi tiết |
|---|---|
| **Môi trường** | Kaggle/Colab GPU (ViT-L-14 OOM CPU local — W2 `real_openclip_oom`); CPU local chỉ reference latency |
| **Dataset** | 50 verified GT (sau khi đủ); `sample_v001`; re-ingest DB sau MM rerun |
| **Configs** | W1 `vector_only` → W2 `ocr` → W3 `hybrid` (RRF/weighted) → W4 `+rerank` (`frame`/`clip`) |
| **Lệnh** | `py -m uvicorn backend.app:app --port 8000` → `py scripts/benchmark.py --queries data/eval/queries.jsonl --ground-truth data/eval/<gt50>.jsonl --top-k 50 --config <cfg> --label <cfg>` |
| **KPI gate** | `mean_hit@10 ≥ 0.5 AND mean_mrr ≥ 0.4` chỉ tính khi `kpi_claimable=true` (= `quality_claimable` run sạch **AND** `gt_sufficient` ≥50 GT); <50 GT → `kpi_pass=null` |
| **Report path** | `data/eval/reports/benchmark_report_<ts>.json` — chỉ commit report real (`models_used` có `openclip`, KHÔNG `mock`) |
| **Nếu OOM lại** | Log smoke + blocker trong `experiment_log.md`, KHÔNG claim MVP4 |

### 11.2 Mock competition 16/6 (protocol §6)
| Mục | Chi tiết |
|---|---|
| **Format** | 10 query KIS-style, 5'/query; mỗi người tự search → ghi submission qua query-batch workflow |
| **Metrics** | correct submission rate ≥50%, avg time-to-submit <3', wrong ≤1/query, crash 0; MRR tham khảo trên benchmark 50 GT |
| **Tiền đề** | UI toggle ASR/object (UI-P2-1) + edge mock fix (UI-P2-2) xong TRƯỚC 16/6; kiểm `scope_id` trước export |
| **Output** | Mock report + log từng query (query → bước search → frame submit → thời gian → đúng/sai) |

### 11.3 Performance audit (Task 4.9)
- Latency p50/p95: no-rerank (<1000ms target máy thi) + rerank (<30s); CPU reference.
- Đo **riêng text-encode** (ứng viên cache query embedding).
- UI grid 100 item mượt; memory không OOM search liên tục.
- Top-3 yếu điểm → backlog W5-6.

---

## 📊 EXECUTION LOG

| Thời điểm | Action | Kết quả |
|-----------|--------|--------|
| 2026-06-13 | Contract W4 tạo, ⏳ chờ approve | — |
| 2026-06-16 | Review Retrieval W4 (SigLIP/fusion/similar); P0-2 = nhánh Retrieval sửa 4 file Leader-owned (`models.py`, `routes.py`, `benchmark.py`, `api_contract.md`) | **Leader ADOPT diff (option A)** — nội dung additive/backward-safe, nhận làm điểm chạm Leader-merge. Merge→develop là **fast-forward sạch** (develop đứng yên ở base; nhánh `feature/W4-leader-mock-benchmark` đã merge hết; retrieval additive, `rerank_mode`/`hit@10` còn nguyên — 0 conflict). PR Leader sau nếu re-touch 4 file phải **giữ bản `search_similar` của retrieval**. Diff Retrieval-owned code: APPROVED. Quality gate RT-P1-1 vẫn OPEN (chờ 50 GT + benchmark, §11.1). |

---

## ⛔ NON-GOALS W4 (chống scope creep / Tier guard)

- ❌ KHÔNG mở Tier 1: bảng `tracks`/`events`, `/api/search/event`, action model (VideoMAE) — W5+ GATED.
- ❌ KHÔNG đổi `schema.sql` (W4 không cần schema mới).
- ❌ KHÔNG sửa file Retrieval/LLM/Multimedia/UI — chỉ nhận PR + merge điểm chạm Leader-owned.
- ❌ KHÔNG sửa tay JSON report (LD-P2-3) — rerun script.
- ❌ KHÔNG claim MVP4/KPI pass khi mock trong `models_used` hoặc <50 GT hoặc `quality_claimable=false`.
- ❌ KHÔNG nới honesty gate benchmark hiện có.
