# 📊 BÁO CÁO TUẦN 2 (W2) — V-MARS Phase 1 Foundation

> **Tuần:** W2 (26/5 → 1/6/2026) · **Milestone:** MVP2 — OCR tiếng Việt + BM25/FTS + Hybrid v0
> **Ngày báo cáo:** 2026-06-03 (đầu W3)
> **Người tổng hợp:** Cross-role reviewer (Retrieval review buddy)
> **Nhánh tích hợp:** `develop` @ `9320fff`
> **Phạm vi bằng chứng:** Báo cáo này chỉ ghi những điều đã **verify trực tiếp** (git history, test chạy thật, runtime reproduction, đọc docs/contract). Các claim chưa tự kiểm được đánh dấu rõ là *theo log/role khác*.

---

## 1. Tóm tắt điều hành (Executive Summary)

W2 đặt mục tiêu MVP2: tìm được frame có chữ tiếng Việt qua OCR + BM25/FTS, và hybrid v0 (vector + OCR) bằng RRF. **Toàn bộ 5 vai đã merge code W2 vào `develop`** và pipeline OCR → SQLite FTS → `/api/search?use_ocr=true` → UI evidence chạy được đầu-cuối trên dữ liệu mẫu.

**Verdict tổng W2: ✅ ĐẠT (MVP2 functional) — với 1 hạng mục chất lượng deferred sang W3.**

- ✅ Chức năng/correctness: OCR pipeline, text index, OCR search, hybrid v0, API dispatch, UI filter/evidence — đều có và chạy thật.
- ✅ Tính toàn vẹn quy trình: mọi nhánh có contract approved; các overclaim đã bị review bắt và sửa.
- 🟡 Chất lượng chưa nghiệm thu được bằng số: **quality benchmark p@10 trên real OpenCLIP chưa chạy** (mock do OOM phần cứng), OCR mới ở mức HD 720p / CER 25.7%. Đây là hạng mục deferred, **đã log trung thực, không bị claim sai**.

---

## 2. Milestone vs Mục tiêu (`docs/RoadMap/phase1_foundation/W2_OCR.md`)

| Mục tiêu cuối tuần | Trạng thái | Ghi chú |
|---|---|---|
| PaddleOCR + VietOCR chạy trên keyframes | ✅ | Artifact thật, CER 25.7% (honest, 336×336) — *theo review chain Multimedia* |
| BM25/FTS: query "UBND" → đúng frame | ✅ | Verify bằng `tests/test_ocr_retrieval.py` + runtime smoke |
| Vietnamese query expansion (VI↔EN) | ✅ (utility) | `backend/utils/translation.py`; wiring runtime vào `/api/search` **deferred W3** |
| UI: filter panel + OCR hiển thị | ✅ | `FilterPanel`, `OcrSnippet`, `OcrEvidencePanel` trên develop |
| Benchmark smoke 20 query | ✅ | Đã chạy smoke; **quality benchmark chỉ claim khi có ≥20 verified** — chưa đạt (xem §6) |

---

## 3. Thành quả theo vai (đối chiếu merge thật vào `develop`)

### 3.1 Leader / System Architect — ✅ (PR #21–#26, #29)
- API W2: `POST /api/search` dispatch hybrid qua import-guard; `GET /api/frame/{frame_id}` trả OCR detail / `ocr: []` + warning.
- Benchmark harness `scripts/benchmark.py`, schema `ocr_results`/`ocr_fts`, warning codes contract.
- Quản trị contract + cross-role review (bao gồm speed-pivot OCR, các re-review).
- **Bằng chứng:** `backend/api/routes.py` (`_dispatch_hybrid`), `api_contract.md`, `leader_w2_*` contracts.

### 3.2 Multimedia Engineer — ✅ (PR #24)
- `pipelines/run_ocr.py` + `ocr_engine.py`/`ocr_cascade.py`/`ocr_utils.py`/`ocr_postcorrect.py`; cascade PaddleOCR→VietOCR.
- Artifact: `data/ocr/sample_v001_ocr_sample.json` + `ocr_run_manifest.json` (committed), per-video JSON.
- **Metrics (theo re-review #6 verified độc lập):** CER raw/corrected 25.7% (gap 0% — không gazetteer leakage), WER 46.4%, QA 20-frame 80% (honest).
- **Lưu ý quan trọng:** frames hiện là **HD 720p (1280×720)**, KHÔNG phải Full HD; một báo cáo cũ (`w2_ocr_accuracy_optimization_report.md`) còn ghi "UNBLOCKED/Full HD" — đã bị Leader speed-pivot đánh dấu **P0-B overclaim**, cần sửa/rút.
- **Pivot W2→W3:** đường chính tạo OCR artifact chuyển sang **Kaggle/GPU** + CPU fallback (Q1 `det_limit_side_len=960`, Q3 drop bbox `<200px²`).

### 3.3 AI Retrieval Engineer — ✅ (PR #30, merge 2026-06-03)
- `pipelines/build_text_index.py`: OCR JSON → SQLite FTS5 (`unicode61 remove_diacritics 2`), migrate cột runtime, guard `--overwrite` an toàn.
- `backend/search/ocr_search.py`: FTS + LIKE fallback, scope `video_ids`, evidence `OcrMatch`.
- `backend/search/hybrid_search.py`: vector + OCR fusion RRF k=60, graceful OCR-data fallback.
- `tests/test_ocr_retrieval.py`: fixture + regression.
- **Bằng chứng test thật (chạy lại trên code merge):** ruff pass, compileall pass, **8 test OCR/hybrid PASS**, reproduction P0-2 (FTS giữ nguyên sau rerun) và P1-3 (empty index → vector-only + `ocr_data_not_available`).

### 3.4 LLM / Agent Engineer — ✅ (PR #27)
- `backend/utils/translation.py` (+ `translation_dict.py`, `translation_rules.py`): `translate_vi_to_en`, `generate_query_variants`, `extract_ocr_keywords`.
- Handoff contract field routing: `query_vi`/`query_en`/`query_variants_en`/`ocr_keywords` — **khớp với `hybrid_search._pick_*`**.
- 20-entry eval log; API ngoài (Gemini) mặc định tắt, chờ approve chính thức.

### 3.5 UI Engineer — ✅ (PR #28)
- `FilterPanel.tsx` (OCR toggle, ASR/Object disabled "W3"), `OcrSnippet.tsx` (highlight matched_terms), `OcrEvidencePanel.tsx` (confidence badge, full entries), layout workbench mới.
- Mock-first + env flag; empty/warning state ổn định khi OCR missing.

---

## 4. Trạng thái tích hợp trên `develop`

Artifact của cả 5 vai đã hiện diện trên `develop` (verified `git cat-file`):

| Artifact | Trạng thái |
|---|---|
| `pipelines/run_ocr.py`, `build_text_index.py` | ✅ present |
| `backend/search/ocr_search.py`, `hybrid_search.py` | ✅ present |
| `backend/utils/translation.py` | ✅ present |
| `frontend/src/components/FilterPanel.tsx` (+OcrSnippet/EvidencePanel) | ✅ present |
| `data/ocr/sample_v001_ocr_sample.json` | ✅ present |
| `data/eval/ground_truth_w2_verified.jsonl` (28 query verified) | ✅ present |

**Luồng đầu-cuối:** OCR JSON → `build_text_index` → SQLite `ocr_fts` → `/api/search?use_ocr=true` (hybrid RRF) → `evidence.ocr_matches` → UI snippet/detail. Đã verify chạy được trên fixture + DB mẫu.

---

## 5. Quy trình Review → Fix → Merge của Retrieval W2 (PR #30)

Mục này ghi lại trung thực vì có giá trị bài học quy trình:

1. **Review trước:** verdict BLOCKED (2 P0 + 5 P1: thiếu contract approved, FTS bị DROP trước guard `--overwrite`, sửa schema/routes lấn quyền Leader, schema drift, `ocr_engine_failed` sai nghĩa, OcrMatch thiếu `language`).
2. **Re-review (phiên này):** verify lại bằng runtime — ban đầu thao tác trên **branch local cũ** (`ccdec55`), suýt sửa trùng.
3. **Phát hiện:** tác giả thật (CuongVo24) đã **fix toàn bộ P0/P1 trên remote** và merge `develop` vào nhánh (`bd5fdd5`); có contract `retrieval_w2_ocr_bm25_hybrid_contract.md` **✅ APPROVED (2026-06-01)**. Code local thừa đã bị loại bỏ; **không push gì sai lên remote**.
4. **Verify code thật của PR** (`bd5fdd5`): tất cả P0/P1 đã đóng, test/runtime pass, không drift contract.
5. **Merge PR #30** vào develop (`9320fff`, 2026-06-03); post-merge 8 test pass.

> **Bài học:** luôn `git fetch` + kiểm tra PR/remote trước khi sửa, tránh thao tác trên base cũ.

---

## 6. Chất lượng & Benchmark (TRUNG THỰC)

**Target nội bộ W2 (`evaluation_protocol.md`):** p@5 ≥ 0.25, p@10 ≥ 0.35, recall@20 ≥ 0.50, MRR ≥ 0.30, latency < 700ms.

**Thực tế W2:**
- Có **28 query `ground_truth_status="verified"`** trên develop (đủ ngưỡng ≥20 để chạy quality benchmark).
- Benchmark đã chạy mới nhất (`experiment_log.md` 2026-05-30) là **smoke mock-vector**: p@5 0.0143, p@10 0.0107, MRR 0.0774 — **vô hiệu cho kết luận chất lượng** vì vector chạy mock (blocker `real_openclip_oom`: ViT-L-14 OOM trên máy local).
- OCR quality: CER 25.7% / WER 46.4% (honest, frame 336×336/720p).

➡️ **Quality gate `hybrid p@10 ≥ vector_only p@10` CHƯA được chứng minh trên real OpenCLIP.** Log ghi đúng là smoke + blocker, **không claim sai**. Đây là hạng mục deferred (xem §8).

---

## 7. Dependencies cross-role đã giải quyết

| Handoff | Từ → Đến | Trạng thái |
|---|---|---|
| OCR JSON schema (frame_id canonical, bbox `[x,y,w,h]`, confidence float, language) | Multimedia → Retrieval | ✅ khớp `build_text_index` ingest |
| Query field split (query_en/ocr_keywords) | LLM → Retrieval | ✅ khớp `hybrid_search` |
| API dispatch + warning `ocr_data_not_available` | Retrieval ↔ Leader | ✅ contract + code khớp `api_contract.md:213` |
| OCR evidence shape | Retrieval → UI | ✅ `OcrMatch` đầy đủ field |
| 28 verified ground truth | Leader/LLM → Retrieval | ✅ có file; chờ chạy real benchmark |

---

## 8. Hạng mục tồn đọng / chuyển W3

| # | Hạng mục | Mức | Owner | Ghi chú |
|---|---|---|---|---|
| 1 | **Quality benchmark real OpenCLIP** (3 cấu hình vector_only/ocr_only/hybrid trên 28 verified GT) | Cao | Retrieval + Leader | Cần máy đủ RAM/GPU; hiện chỉ smoke mock |
| 2 | **Tier-B brand correction** (VINFAST/HÀN QUỐC/UBND/VTV → BM25 synonym/expansion ở M07/M09) | Trung bình | Retrieval | Gazetteer đã gỡ khỏi OCR để eval sạch → search brand có thể trượt; fix ở tầng retrieval (W3) |
| 3 | **Full hybrid** (thêm kênh ASR + object + `fusion.py`) | Cao (W3 core) | Retrieval | Task 3.3/3.4 tuần này |
| 4 | **OCR artifact via Kaggle/GPU** + sửa report overclaim (P0-B) + repo GT coordinate | Trung bình | Multimedia | Speed-pivot contract |
| 5 | **Runtime wiring auto-translate** vào `/api/search` trước CLIP | Trung bình | LLM + Retrieval/Leader | Deferred từ W2 |
| 6 | Gỡ benchmark JSON mock khỏi tracking (hygiene) | Thấp | Retrieval | — |

---

## 9. Rủi ro & Ghi chú toàn vẹn (Integrity)

- **Overclaim được bắt nhiều lần trong W2** (đặc thù dự án AI): "Pass quality gate" khi QA 75% < 80%; "UNBLOCKED/Full HD 1920×1080" khi thực 720p; mock vector bị suýt hiểu là quality pass. Tất cả đã bị review bắt và sửa/đánh dấu. → Quy trình review chéo đang hoạt động đúng, nhưng cần giữ kỷ luật "không claim nếu chưa có evidence runtime".
- **Phần cứng là nút thắt thật:** OpenCLIP ViT-L-14 OOM trên máy local chặn quality benchmark — cần Kaggle/GPU. Đây là rủi ro lặp lại cho W3 (ASR/object cũng nặng).
- **Dữ liệu BTC thật chưa công bố (25/6):** mọi metric hiện tại là nội bộ trên `sample_v001` (15 video).

---

## 10. Khuyến nghị cho W3

1. Ưu tiên giải nút phần cứng (Kaggle/GPU) để chạy **real benchmark W2 hồi tố** + W3, tránh nợ chất lượng dồn.
2. Retrieval làm **full hybrid (ASR/object/fusion.py)** đồng thời cài **Tier-B brand list** để không mất frame brand.
3. Leader chốt **wiring auto-translate** vào `/api/search` (đang deferred) để hybrid dùng `query_en` tự động.
4. Multimedia đóng P0-B (sửa/rút report overclaim) + đồng bộ repo GT coordinate trước khi mở task W3 OCR accuracy.
5. Giữ luật: chỉ ghi "DONE/quality pass" khi có report real (không mock) + ≥20 verified GT.

---

## Phụ lục A — Gate đã chạy thật (phiên review/merge)

```
git branch / merge history          → 5 nhánh W2 merged vào develop (PR #21-30)
ruff check backend pipelines tests  → All checks passed
python -m compileall ...            → exit 0
pytest -k "ocr or hybrid"           → 8 passed (develop sau merge)
P0-2 reproduction (build x2)        → FTS preserved sau rerun không --overwrite
P1-3 reproduction (empty index)     → vector preserved + warning ocr_data_not_available
contract APPROVED grep              → retrieval_w2_..._contract.md: Trạng thái ✅ APPROVED (2026-06-01)
git cat-file develop:<artifacts>    → 5 role artifacts PRESENT
```

## Phụ lục B — Mốc commit chính

```
9320fff  Merge PR #30  Retrieval W2 OCR/BM25/hybrid        (2026-06-03)
d688062  Merge PR #27  LLM W2 query expansion
a2e645a  Merge PR #24  Multimedia W2 Vietnamese OCR
9d34bc3  Merge PR #28  UI W2 OCR filter panel
ceec45f  Merge PR #26  Leader W2 OCR API + benchmark
```

---

*Báo cáo dựa trên trạng thái `develop @ 9320fff` ngày 2026-06-03. Các số liệu CER/QA OCR trích từ chuỗi re-review Multimedia đã verify độc lập; số liệu benchmark retrieval là smoke mock (chưa phải quality pass).*
