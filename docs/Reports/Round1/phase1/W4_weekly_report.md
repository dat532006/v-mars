# 📑 W4 Weekly Report — Milestone MVP4 (Rerank + SigLIP + Fusion v2 + Submit/Mock)

> **Tuần:** W4 (9/6 → 15/6/2026, mock dời 16/6) · **Phase 1 — Foundation**
> **Ngày wrap:** 2026-06-16 · **develop tip:** `53afd2f` (sau merge PR #52)
> **Verdict tuần:** 🟡 **CONDITIONAL** — code MVP4 (rerank/SigLIP/fusion v2/submit/shortcuts) đã merge & xanh gate; **NHƯNG quality/KPI (hit@10≥0.5 & MRR≥0.4) CHƯA chứng minh** (GT 28<50, chưa benchmark GPU thật). Không claim MVP4 đạt.
> **Nguồn:** git log `origin/develop`, `gh pr list`, contract W4 5 role, `experiment_log.md`.

---

## 1. ✅ Đã DONE (có bằng chứng merge)

| # PR | Role | Nội dung | Bằng chứng |
|---|---|---|---|
| #40 | Leader | Đóng findings review tổng W3: autoparse wiring (LD-P1-1), video preview endpoint (LD-P2-1), classifier systemic-missing (RT-P2-1) | merged develop |
| #41 | LLM | Restrict object labels về lớp detector hỗ trợ (COCO align) | merged |
| #42 | Leader | Wire `query_plan.objects` → `object_filter` (sau LLM-P1-1) | merged |
| #43/#44 | Leader | W3 wrap + chốt QĐ-W4 + carryover vào 5 TaskBrief | merged |
| #46 | Multimedia | Dense sampling **T0.3** + fix data audit (discover_videos C2, extract_audio C3) | merged; **code-level đóng + test** |
| #47 | Leader | `hit@10` metric + KPI honesty gate (≥50 GT, QĐ-W4-1) + field `rerank_mode` | merged; `benchmark.py:196 hit_at_k`, `kpi_claimable` |
| #48 | UI | Keyboard shortcuts + submit/query-batch/export + virtualized grid | merged; review **APPROVE FOR MERGE** (round 2) |
| #49 | LLM | VLM rerank M11 + Tier 0 clip-mode | merged **CONDITIONAL — PENDING GPU** |
| #50 | LLM | Carryover 4.R1: `asr_keywords` emit + compound VI translation | merged |
| #51 | Leader | Wire `_dispatch_rerank` hook trong routes.py | merged |
| #52 | Retrieval | SigLIP channel (versioned) + weighted fusion v2 + scoped similar + fix review round 1 (L-1/L-2) | merged `53afd2f`; gate xanh, 130 test |

**Gate kỹ thuật develop:** `ruff check`/`format` 0 · `compileall` 0 · `pytest` 130 passed · `git diff --check` 0 (tại thời điểm merge #52).

---

## 2. 🚧 Đang dở / chưa chứng minh

| Hạng mục | % | Còn lại / Blocker |
|---|---|---|
| **RT-P1-1 (hybrid quality)** | code 100% / quality 0% | Code weighted fusion + consume strategy + lọc keyword đã merge, NHƯNG chưa benchmark thật chứng minh `hybrid_weighted p@10 ≥ vector_only`. Chờ ≥50 GT + GPU. |
| **SigLIP** | code 100% / runtime 0% | CLI + engine + index riêng đã có; **chưa encode GPU**, chưa build index thật, chưa benchmark vs OpenCLIP-only. |
| **LLM VLM rerank** | code ~100% / verify 0% | `_generate` Qwen2.5-VL đã implement (`c484449`) nhưng **UNVERIFIED on GPU**; benchmark rerank PENDING GPU RUN. |
| **Multimedia ASR rerun (B1)** | 0% | venv Python 3.14 không có wheel `av`/`ctranslate2` → cần env 3.11/3.12 + CUDA (máy batch). `data/asr` rỗng (no-mock). |
| **Mock competition 16/6** | chưa | Tiền đề: 50 GT + query set + UI verify. |
| **Perf audit (4.9)** | chưa | p50/p95 + text-encode + grid 100 + memory. |

---

## 3. 🧾 Nợ chuyển W5 (carryover kỹ thuật — `/leader-taskbrief W5` đọc mục này)

1. **RT-P1-1 (CARRY tiếp, từ W3):** benchmark thật 4 config (`vector_only`/`hybrid_rrf`/`hybrid_weighted`/`visual_siglip`) trên ≥50 GT + DB populated; gate đóng khi `quality_claimable=true` & `hybrid_weighted p@10 ≥ vector_only`. Code đã sẵn (#52).
2. **50 verified GT** (hiện 28) annotate SHOT/RANGE — Leader + LLM. Tiền đề cho RT-P1-1, mock, KPI.
3. **Multimedia B1:** ASR rerun trên env Python 3.11/3.12 + CUDA → rồi Leader re-ingest (`build_text_index.py --channels asr`) + rerun benchmark.
4. **Multimedia B5:** Leader (người) ký contract Multimedia W4 (code đã merge #46 nhưng contract gốc CHƯA APPROVED).
5. **SigLIP GPU encode** + build index `siglip_sample_v001_v001.faiss` + benchmark additive.
6. **LLM:** GPU-verify VLM rerank + benchmark rerank thật (`run_rerank_benchmark.py` đã emit hit@10/MRR).
7. **Leader OPEN:** mock competition (đã dời 16/6), perf audit, benchmark 4 mốc real.
8. **L-3 (retrieval, P2):** renormalize fusion weight cho kênh vắng (caption/siglip) — cần benchmark, không đổi mù.

---

## 4. 🔒 Quyết định đã chốt W4

- **QĐ-W4-1:** KPI pass/fail = `hit@10 ≥ 0.5 AND MRR ≥ 0.4` trên **≥50 GT**; p@5/p@10/recall@20 chỉ so config (trần GT ≈ 0.25). `kpi_claimable = quality_claimable AND gt_sufficient`.
- **`rerank_mode`** (`frame`/`clip`) thêm vào `SearchFilters`; giá trị ngoài enum → 422 (không coi-như-frame im lặng).
- **Fusion weights** nằm trong `configs/fusion_weights.w4.json` (không hard-code); **RRF là fallback**.
- **P0-2 (Retrieval sửa 4 file Leader-owned models/routes/benchmark/api_contract):** Leader **adopt diff (option A)** — ghi ở `leader_w4_mock_benchmark_audit_contract.md` EXECUTION LOG; merge #52 fast-forward sạch, giữ bản `search_similar` của retrieval.
- **KHÔNG đổi schema** W4; Tier 1 (`tracks`/`events`/`/api/search/event`) **GATED W5+**.

---

## 5. 🔗 Ai chờ ai (dependency còn treo)

| Bên chờ | Cần gì | Từ ai |
|---|---|---|
| Retrieval (RT-P1-1) | 50 GT + benchmark GPU | Leader + LLM + GPU |
| LLM (rerank real) | GPU/Kaggle + VLM deps | team |
| Multimedia (re-ingest) | ASR rerun xong (B1) | Multimedia (env batch) → Leader chạy ingest |
| Mock 16/6 | 50 GT + query set + UI verify | cả team |
| SigLIP benchmark | GPU encode + build index | Retrieval + GPU |

---

## 6. 📊 Metrics thật tuần này (no-mock) vs gate

| Mốc (DB populated) | p@5 | p@10 | MRR | Gate |
|---|---|---|---|---|
| W4 vector_only REAL + autoparse (06-11) | 0.0929 | 0.0714 | 0.2713 | baseline |
| W4 hybrid REAL (RRF đều, 06-11) | 0.0214 | **0.0286** | 0.0898 | ❌ **< vector_only** (RT-P1-1 chưa fix lúc đo) |
| W4 Retrieval Fusion v2/SigLIP/similar (06-15) | N/A | N/A | N/A | **mock API smoke** — code-ready, chưa chứng minh |
| LLM VLM rerank | — | — | — | **PENDING GPU**, không số |

- **GT:** 28 < 50 ⇒ `kpi_claimable=false` ⇒ **KPI hit@10/MRR KHÔNG đo được** ⇒ **CẤM claim MVP4 đạt**.
- Hybrid 06-11 là baseline "trước fix"; fix fusion v2 (#52) merge SAU, **chưa có run thật post-fix**.

---

## 7. 🧑‍🤝‍🧑 Trạng thái per-role

| Role | Trạng thái | Chi tiết |
|---|---|---|
| **Multimedia** | 🟡 code merged, DATA BLOCKED | #46 dense sampling T0.3 + audit fix (B2/B3/B4 đóng); **B1 ASR rerun blocked (env)**, **B5 contract chưa ký** |
| **Retrieval** | 🟢 merged, APPROVED | #52; contract APPROVED (2026-06-16); RT-P1-1 code-ready, **quality OPEN** |
| **LLM** | 🟡 merged, APPROVED | #49/#50; contract APPROVED; rerank `_generate` implement nhưng **UNVERIFIED GPU** |
| **UI** | 🟢 merged, APPROVED | #48; 4 contract APPROVED; review APPROVE FOR MERGE |
| **Leader** | 🟡 codeable DONE, data OPEN | #40/#42/#47/#51 merged; contract APPROVED (codeable); OPEN: 50 GT, mock 16/6, perf audit, benchmark real |

---

> **Tóm lại:** W4 đóng được toàn bộ **code MVP4** (5/5 role merge vào develop, gate xanh, các quyết định KPI/ownership chốt rõ). Nhưng **chứng minh chất lượng (KPI) và data thật là nợ lớn chuyển W5**: RT-P1-1 vẫn OPEN, GT chưa đủ 50, ASR rerun + GPU benchmark + mock chưa chạy. **KHÔNG overclaim MVP4 pass.**
