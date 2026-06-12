# 📊 BÁO CÁO TUẦN 3 (W3) — V-MARS Phase 1 Foundation

> **Tuần:** W3 (2/6 → 8/6/2026, merge rớt sang 10–11/6) · **Milestone:** MVP3 — Hybrid Search (ASR + Object + Query Parser + Video Preview)
> **Ngày báo cáo:** 2026-06-12 (giữa W4)
> **Người tổng hợp:** Leader (tổng hợp từ milestone system review 2026-06-11 + git/PR/contract thật)
> **Nhánh tích hợp:** `develop @ d6ad55f` (sau merge PR #42)
> **Phạm vi bằng chứng:** chỉ ghi DONE khi có commit/PR/artifact/số đo thật; nguồn chính: `docs/ContractForAI/Leader/phase1/W3/w3_milestone_system_review_and_fix_contract.md` (review tổng, mọi số đã reproduce độc lập).

---

## 1. Tóm tắt điều hành

W3 đặt mục tiêu MVP3: hybrid search 5 kênh (visual + OCR + ASR + object + caption placeholder) + query parser + video preview/temporal. **Cả 5 role đã merge code W3 vào develop** (PR #32–#39). Milestone review độc lập 11/6 ra verdict **BLOCKED** (contract Multimedia bị xoá rỗng + KPI hybrid fail thực đo) → Leader fix toàn bộ phần Leader-owned ngay trong ngày (PR #40), LLM fix lexicon (PR #41), Leader wire objects (PR #42) → trạng thái cuối: **CONDITIONAL, mọi P1 còn lại có owner + deadline trong TaskBrief W4**.

**Verdict tổng W3: 🟡 CONDITIONAL (MVP3 functional, KPI chất lượng hybrid chưa đạt — đã đo thật, không overclaim).**

- ✅ Chức năng: ASR/object pipeline (artifact THẬT, qua anti-fraud), hybrid 5 kênh + RRF, query parser, /api/frame neighbors, video preview UI — chạy thật E2E.
- ✅ Liêm chính: 1 vụ artifact ngụy tạo (Multimedia v2) bị review nội bộ bắt và làm lại bằng data thật; benchmark tái lập chính xác đến 4 chữ số.
- 🔴 Chất lượng: **hybrid RRF đều trọng số LÀM GIẢM p@10 (0.0286 vs vector 0.0714)** — gate `hybrid ≥ vector` chưa đóng, chuyển RT-P1-1 (W4).

---

## 2. ĐÃ DONE (kèm bằng chứng)

| Hạng mục | Bằng chứng |
|---|---|
| ASR pipeline 15/15 video (faster-whisper large-v3, 120 segments) | PR #35 @ `4927ae1`; manifest khớp per-file 15/15 (verify độc lập 11/6); CER OCR 25.7% reproduce |
| Object detection 6051 instances (person/car/motorcycle, 1 row/instance) | PR #35; sum per-file = manifest 6051; multi-instance thật (`video_001_f0001` person ×12) |
| Hybrid 5 kênh + RRF module + ASR BM25 + object filter + brand expansion | PR #37 @ `84fa853`, #38, #39; E2E: ocr=0.1759 / object=1.0 / asr=0.242 đóng góp vào fused results |
| Query parser M08 (regex fallback, API gated) | PR #33 @ `f82eb5b`; 20/20 smoke (tự đặt, gắn nhãn đúng) |
| /api/frame neighbors (≤5 trước/sau, shot boundary) | PR #36 @ `6bed8e0`; live test neighbors 5+5 |
| UI video preview + temporal nav + `[`/`]` + AsrPanel/ObjectPanel | PR #34 @ `a635dba`; build pass; mock env-gated |
| Schema gate: asr_segments time-based (không frame_id), objects 1 row/instance, unaccent FTS | PR #32 @ `83caaf3`; PRAGMA khớp `database_schema.md` v1.2 |
| Benchmark harness honesty gates + real OpenCLIP baseline | PR #32; vector_only 0.0929/0.0714/0.2526 — **tái lập CHÍNH XÁC 2 lần độc lập 11/6** |
| **Milestone system review + fix (đầu W4):** contract Multimedia khôi phục + Leader ký (5/5 role APPROVED), autoparse wiring (raw VI hết vào CLIP), preview endpoint, ingest chính thức (ocr=1003/asr=120/objects=6015), classifier systemic-missing | PR #40 @ `6dd344c` (5 commit); PR #41 @ `3b58ffa` (lexicon COCO); PR #42 @ `d6ad55f` (wire objects — E2E `plan.objects=motorcycle`, `object_filter` trong models_used) |

## 3. Đang dở

- **RT-P1-1 weighted fusion** (Retrieval): 0% code — baseline sạch + `search_strategy` đã wire sẵn chờ consume; gộp vào Task 4.2 W4.
- **50 verified GT** (Leader+LLM): 28/50, annotate theo shot/range (QĐ-W4-1); deadline 25/6.
- **MM-P1-1 ASR rescope**: chưa làm — 10/15 video transcript vượt duration manifest (rerun trên clipped).

## 4. Nợ chuyển W4 (đã nhúng ĐÍCH DANH vào TaskBrief w4 từng role, 2026-06-12)

| Nợ | Owner | Vị trí trong brief W4 |
|---|---|---|
| RT-P1-1: hybrid ≥ vector (gate `quality_claimable=true`) | Retrieval | Task 4.2 (kèm baseline âm + cách fix) |
| MM-P1-1 ASR scope + MM-P2-1 language + MM-P2-2 pin deps | Multimedia | Task 4.10 (kèm lệnh verify) |
| LLM-P2-1 asr_keywords + LLM-P2-2 dịch từ ghép + assertion count | LLM | Task 4.R1 |
| UI-P2-1 toggle ASR/Object + UI-P2-2 mock edge | UI | Task 4.R1 (cần trước mock 16/6) |
| Re-ingest + hit@10 metric vào benchmark.py + 50 GT | Leader | Task 4.0/4.8 |

## 5. Quyết định đã chốt trong tuần

- **ASR time-based** (không cột frame_id; join `start_time<=? AND end_time>=?`) — `database_schema.md` W3 decision 2026-06-09.
- **objects = 1 row/instance**, bbox 4 cột, color_primary — hợp đồng ingest W3.
- **QĐ-1/2/3 Retrieval sign-off** (ingest thuộc Retrieval; journal-mode ratified; channel_scores sparse=0.0) — contract Retrieval W3.
- **Quy ước mới (LD-P2-3):** cấm sửa tay JSON benchmark report — `evaluation_protocol.md` §5.
- **QĐ-W4-1/2/3 (12/6, đầu W4):** KPI hit@10≥0.5+MRR≥0.4 (trần GT p@10≈0.25); latency <1000ms máy thi/GPU; mock dời 16/6 — header `W4_RerankUI.md`.

## 6. Ai chờ ai (còn treo)

| Chờ | Từ ai | Cho việc |
|---|---|---|
| Retrieval thêm param `search_strategy` vào hybrid_search | Retrieval | Nhận boost từ parser (đã truyền sẵn trong kwargs) |
| Multimedia rerun ASR clipped → báo Leader | Multimedia → Leader | Re-ingest + rerun benchmark |
| 50 GT shot/range | Leader + LLM | Gate weighted fusion + mock |
| GPU/Kaggle | team | SigLIP encode + VLM rerank + latency target |

## 7. Metrics tuần (số THẬT, DB populated, real OpenCLIP, 28 verified GT)

| Config | P@5 | P@10 | MRR | Ghi chú |
|---|---|---|---|---|
| vector_only | 0.0929 | 0.0714 | 0.2713 | `quality_claimable=true`; tái lập chính xác baseline 06-04 |
| hybrid (RRF đều) | 0.0214 | 0.0286 | 0.0898 | `channel_fallback=false`, 60/60 — **gate hybrid≥vector FAIL, cấm claim** |
| OCR CER | 25.7% | — | WER 46.4% | không regression |

⚠️ Lưu ý đọc số: GT hiện tại median 2.5 relevant/query → trần p@10 ≈ 0.25 (QĐ-W4-1). Test suite: 88 passed; CI Lint+Smoke xanh trên develop.

## 8. Trạng thái per-role cuối W3 (theo milestone review + resolution)

| Role | Verdict | Ghi chú |
|---|---|---|
| Leader | ✅ Hoàn thành + fix review (PR #32,#36,#40,#42) | Để lọt contract rỗng qua PR #35 — đã khắc phục |
| Multimedia | 🟡 CONDITIONAL | Artifact thật (sau 3 vòng review); contract khôi phục + Leader ký 11/6; nợ MM-P1-1 |
| Retrieval | ✅ APPROVED (PR #37–39) | Code/test chuẩn, không claim quality; nợ RT-P1-1 ghi danh |
| LLM | ✅ APPROVED (PR #33, #41) | Parser + lexicon COCO; nợ P2 nhỏ |
| UI | ✅ APPROVED (PR #34) | Mock env-gated sạch; nợ UI-P2-1/2 |

## 9. Bài học quy trình tuần này

1. **Anti-fraud hoạt động:** vụ mock ASR/object bị bắt ở review v2 nhờ check created_at/hash/deps — giữ kỷ luật này.
2. **Contract có thể bị xoá rỗng khi merge** (f8b0860) — review PR phải check diff docs, không chỉ code.
3. **KPI phải kiểm tra trần toán học với GT trước khi cam kết** (p@10>0.5 vs GT 2.5 relevant/query).
4. **Gate local phải khớp CI**: thiếu `ruff format --check` làm PR #40 fail CI — đã thành thói quen gate.

---

*Báo cáo dựa trên develop @ d6ad55f, ngày 2026-06-12. Số liệu trích từ benchmark reports đã commit (`data/eval/reports/benchmark_report_20260611_*.json`) và review tổng có evidence reproduce độc lập.*
