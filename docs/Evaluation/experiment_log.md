# 🧪 EXPERIMENT LOG — V-MARS

> **Mục đích:** Ghi lại mọi thay đổi ảnh hưởng đến chất lượng retrieval. Đây là **sổ nhật ký thí nghiệm** bắt buộc theo VibeCode Bước 6.
> **Quy tắc:** Không merge code nếu metric giảm mà không có lý do chính đáng.

---

## 2026-05-27 - LLM W2 Query Expansion Review-v2 Fix

- Owner: LLM/Agent Engineer
- Change: Resolved review-v2 blockers in W2 VI<->EN query expansion utility.
- Files:
  - `backend/utils/translation.py`
  - `backend/utils/translation_dict.py`
  - `backend/utils/translation_rules.py`
  - `tests/test_translation.py`
  - `docs/ContractForAI/LLMEngineer/phase1/W2/translation_eval_log_w2.md`
  - `docs/ContractForAI/LLMEngineer/phase1/W2/retrieval_handoff_w2.md`
- Method:
  - Offline fallback dictionary remains default with `ENABLE_EXTERNAL_API=false`.
  - Official project API approval remains pending.
  - Personal-key smoke tests are not used as official project API evidence.
- Review-v2 fixes:
  - Replaced loose substring test with token/regex-based fragment checks.
  - Regenerated eval log from canonical `data/eval/queries.jsonl` rows.
  - Fixed token-level cleaning to avoid decomposed Vietnamese fragments.
  - Added limited no-accent handling for review-v2 stress cases.
  - Rewrote raw-string regexes and added control-byte scan test.
  - Cleaned contract claims and trailing whitespace.
- Validation:
  - Manual review-v2 smoke: PASS.
  - Control-byte scan: PASS (`[]`).
  - Import / py_compile: PASS.
  - Retrieval-quality benchmark: PENDING Retrieval hybrid runtime.

---

## Cách ghi log

Mỗi entry theo format:

```
### [YYYY-MM-DD] <Mô tả thay đổi>
- **Người:** <tên>
- **Nhánh:** feature/WX-...
- **Module:** M0X
- **Thay đổi:** <mô tả chi tiết>
- **Config:** <model, params, threshold...>
- **Dataset:** <số video, số frame, số queries>
- **Kết quả:**
  | Metric | Trước | Sau | Delta |
  |--------|-------|-----|-------|
  | p@5    |       |     |       |
  | p@10   |       |     |       |
  | recall@20 |    |     |       |
  | MRR    |       |     |       |
  | Avg query time (ms) | | | |
- **Kết luận:** <giữ/revert/cần thêm test>
- **Notes:** <ghi chú thêm>
```

---

## Baseline (trước khi bắt đầu)

> Chưa có baseline. Sẽ thiết lập sau khi MVP1 (W1) hoàn thành với `data/eval/queries.jsonl`.
> Tối thiểu W1 có thể dùng subjective baseline; trước 25/6/2026 phải có 50 query có ground truth theo `docs/Evaluation/evaluation_protocol.md`.

---

## Week 1

### [2026-05-18] W1 mock-mode API benchmark baseline
- **Người:** Leader / System Architect
- **Nhánh:** `feature/W1-leader-infra-setup`
- **Module:** M07/M09/M12 baseline integration
- **Thay đổi:** Chạy benchmark qua FastAPI local server ở mock search mode sau P0/P1/P2. Docker `up --build` đã thử nhưng bị chặn do Docker Desktop service stopped và không start được từ phiên hiện tại.
- **Config:** `DB_PATH=data/vmars_benchmark_mock.db`, `api_url=http://127.0.0.1:8010`, `top_k=20`, search mode `mock`.
- **Dataset:** 5 demo videos, 50 demo frames, 10 sample queries từ `data/eval/sample_queries.jsonl`.
- **Report:** `data/eval/reports/benchmark_report_20260518_194524.json`
- **Kết quả:**
  | Metric | Trước | Sau | Delta |
  |--------|-------|-----|-------|
  | p@5 | - | N/A | N/A |
  | p@10 | - | N/A | N/A |
  | recall@20 | - | N/A | N/A |
  | MRR | - | N/A | N/A |
  | Avg query time (ms) | - | 23 | N/A |
- **Kết luận:** Giữ làm W1 mock baseline cho API/runtime. Không dùng để kết luận chất lượng retrieval vì chưa có ground truth và chưa có real FAISS/OpenCLIP artifact.
- **Notes:** Benchmark trả 20 results/query cho 10/10 sample queries. Docker runtime vẫn cần verify lại sau khi Docker Desktop engine chạy được.

### [2026-05-20] W1 MVP1 Keyframe Extraction Validation
- **Người:** Multimedia Engineer
- **Nhánh:** `feature/W1-multimedia-keyframe-extraction`
- **Module:** M01 (Keyframe Extraction)
- **Thay đổi:** Chạy thành công toàn bộ pipeline M01. Đã tự động thu thập data từ YouTube bằng yt-dlp, khử trùng frame bằng OpenCV SSIM/GaussianBlur (thay vì skimage), và xuất chuẩn Schema JSON.
- **Config:** PySceneDetect (threshold=27.0, min_scene_len=15). Audio trích xuất 16000Hz, mono.
- **Dataset:** 15 video THẬT đa thể loại (Tin tức, Giao thông, Sự kiện, Phong cảnh). Nguồn: YouTube CC và YouTube Standard.
- **Kết quả:**
  | Metric | Trước | Sau | Delta |
  |--------|-------|-----|-------|
  | p@5 | - | N/A | N/A |
  | p@10 | - | N/A | N/A |
  | recall@20 | - | N/A | N/A |
  | MRR | - | N/A | N/A |
  | Avg query time (ms) | - | 9-27s/video | N/A |
- **Kết luận:** Giữ làm baseline. Dữ liệu `sample_v001` (15 video cùng metadata/frames) chốt đóng gói để chuyển sang M02 (Visual Embedding), M03 (OCR), M04 (ASR). Lưu ý: dataset ĐÃ đạt tổng duration ~35.3 phút theo contract.
- **Notes:** Pipeline hoàn tất 15 video.

### [2026-05-21] W1 OpenCLIP + FAISS real retrieval baseline
- **Người:** Cường / Retrieval Engineer
- **Nhánh:** `feature/W1-retrieval-openclip-faiss`
- **Module:** M02/M07/M09 retrieval baseline integration
- **Thay đổi:** Merge `origin/develop`, sync CodeGraph, rebuild OpenCLIP embeddings và FAISS index từ keyframes thật, verify FastAPI `/api/health` và `/api/search` ở real mode.
- **Config:** OpenCLIP `ViT-L-14`, pretrained `laion2b_s32b_b82k`, CPU encode, batch size 8, FAISS `IndexFlatIP`, vectors L2-normalized.
- **Dataset:** `sample_v001`, 14/15 raw videos available locally, 1,027 extracted frames, 1,027 embedding vectors, 50 queries từ `origin/feature/W1-llm-query-research:data/eval/queries.jsonl`.
- **Report:** Local temp report `C:\tmp\vmars_benchmark_reports\benchmark_report_20260521_211118.json` (không commit artifact benchmark).
- **Kết quả:**
  | Metric | Trước | Sau | Delta |
  |--------|-------|-----|-------|
  | p@5 | N/A | N/A | N/A |
  | p@10 | N/A | N/A | N/A |
  | recall@20 | N/A | N/A | N/A |
  | MRR | N/A | N/A | N/A |
  | Avg query time (ms) | 23 mock | 2369 real CPU | +2346ms |
- **Validation:**
  - `all_embeddings.npy.shape == (1027, 768)`.
  - `len(frame_metadata.json) == 1027`.
  - FAISS `ntotal == 1027`, `dim == 768`.
  - Embedding norm min/avg/max: `1.0 / 1.0 / 1.0`.
  - `/api/health`: `search_mode=openclip_faiss`, `fallback_reason=null`.
  - `scripts/smoke_api.py`: PASS, `search_fallback_reason=none`.
- **Subjective top-5 spot-check:** Dựa trên expected video hints trong query notes, chưa thay thế human annotation.
  - PASS: q001 Vietnam War archival/interview -> top-5 `video_001`.
  - PASS: q002 car backing into storefront -> top-5 `video_002`.
  - PASS: q004 Ha Giang mountain pass -> top-5 `video_004`.
  - PASS: q008 Saigon rear-scooter traffic -> top-5 `video_008`.
  - PASS: q011 VinFast electric SUV -> top-5 `video_011`.
  - PASS: q015 Mui Ne fishing village / sand dunes -> top-5 `video_015`.
  - PARTIAL: q007 Ha Long Bay -> top-5 includes `video_007` but rank is behind `video_012`.
  - PARTIAL: q012 traditional market -> top-5 includes `video_012` but other travel/market-like videos rank higher.
  - FAIL/MISSING DATA: q009 expected `video_009` not in top-5; q010 expected `video_010` but `video_010` is absent from local artifact.
- **Kết luận:** Giữ làm W1 real retrieval baseline end-to-end. Chưa có p@k/MRR chính thức vì ground truth còn `pending_annotation`. OpenCLIP-only phù hợp visual scene/object coarse retrieval, nhưng OCR/ASR/object-count/mixed queries chưa phải thế mạnh và cần M03/M04/M05 hoặc fusion.
- **Notes:** `video_010` cần Cường/team cung cấp clipped raw video hoặc cho phép tải bản cắt nhỏ; lần tải trực tiếp nguồn hiện kéo stream rất lớn nên đã dừng để tránh artifact quá nặng. CPU query latency real mode khoảng 2.37s/query; GPU hoặc model nhỏ hơn sẽ cần nếu yêu cầu latency thấp.

### [2026-05-22] W1 OpenCLIP + FAISS full sample_v001 rebuild
- **Người:** Codex review / Retrieval verification
- **Nhánh:** `feature/W1-retrieval-openclip-faiss`
- **Module:** M01/M02/M07/M09 retrieval baseline integration
- **Thay đổi:** Rebuild lại từ đầu sau approve contract review: tải đủ 15 raw videos, tạo bản `data/raw/sample_v001_clipped` theo `duration` trong manifest để tránh extract ngoài scope sample, chạy M01 extract, chạy OpenCLIP embeddings, build FAISS index và benchmark `/api/search` real mode.
- **Config:** ffmpeg `8.1.1`, PySceneDetect `threshold=27.0`, `min_scene_len=15`, OpenCLIP `ViT-L-14`, pretrained `laion2b_s32b_b82k`, CPU encode, batch size 4, FAISS `IndexFlatIP`, vectors L2-normalized, `top_k=20`.
- **Dataset:** `sample_v001`, 15/15 raw videos available locally, 15/15 clipped videos theo manifest duration, 1,185 extracted frames, 1,185 embedding vectors, 50 queries từ `data/eval/queries.jsonl`.
- **Report:** `data/eval/reports/benchmark_report_20260522_161557.json`
- **Kết quả:**
  | Metric | Trước | Sau | Delta |
  |--------|-------|-----|-------|
  | p@5 | N/A | N/A | N/A |
  | p@10 | N/A | N/A | N/A |
  | recall@20 | N/A | N/A | N/A |
  | MRR | N/A | N/A | N/A |
  | Avg query time (ms) | 2369 real CPU previous run | 74 local CPU warmed API | -2295ms |
- **Validation:**
  - `all_embeddings.npy.shape == (1185, 768)`.
  - `len(frame_metadata.json) == 1185`.
  - FAISS `ntotal == 1185`, `dim == 768`.
  - 15 unique videos present in metadata/index.
  - Embedding norm min/avg/max: `1.0 / 1.0 / 1.0`.
  - `video_010`: 159 extracted frames from manifest-duration clipped raw.
  - `scripts/smoke_api.py`: PASS, `search_fallback_reason=none`.
  - Benchmark: 50/50 queries returned 20 results, 0 errors, latency range 68-112ms/request after model load.
  - Human review packet generated: `data/eval/reports/human_review_top10_20260522.csv` with 50 queries x top10 rows.
- **Kết luận:** Giữ làm current W1 real retrieval artifact evidence. PR note cũ cần sửa từ 1,180 vectors/frames sang 1,185 nếu dùng pipeline và raw clipped hiện tại. Chưa có p@5/p@10/recall@20/MRR chính thức vì ground truth vẫn `pending_annotation`.
- **Notes:** Lần tải trực tiếp bằng `yt-dlp` trả về một số full-length videos dài hơn manifest (`video_010`, `video_011`, `video_013`, `video_014`), nên rebuild này dùng bản clipped không phá raw gốc. Benchmark đã rerun full 50 queries trên local CPU, nhưng chưa phải gate "stronger machine" GPU/large-RAM. Human review top-2/top-10 CSV packet đã tạo, nhưng vẫn cần reviewer thật đánh dấu trước quality sign-off.

---

## Week 2

### [2026-05-28] W2 Retrieval OCR BM25 + Hybrid V0 smoke
- **Nguoi:** Cuong / Retrieval Engineer
- **Nhanh:** `feature/W2-retrieval-ocr-bm25-hybrid`
- **Module:** M03/M07/M09 OCR text retrieval and hybrid fusion
- **Thay doi:** Implement SQLite OCR FTS5 index builder, OCR search channel, and OpenCLIP + OCR reciprocal-rank-fusion hybrid search. API `/api/search` now passes the loaded vector engine into hybrid dispatch and reports `ocr_bm25` when the OCR channel runs successfully.
- **Config:** SQLite FTS5 `unicode61 remove_diacritics 2`, OCR min confidence default `0.3`, RRF `k=60`, vector query fallback order `vector_query -> query_en -> query_variants_en[0] -> query`.
- **Dataset:** Repo branch currently has `data/metadata/*_frames.json`, `data/eval/queries.jsonl`, and `data/eval/ground_truth_w2_verified.jsonl`, but no local `data/ocr/*.json` to import.
- **Report:** No quality benchmark report generated yet because OCR JSON is unavailable.
- **Ket qua:**
  | Metric | Truoc | Sau | Delta |
  |--------|-------|-----|-------|
  | p@5 | N/A | N/A | N/A |
  | p@10 | N/A | N/A | N/A |
  | recall@20 | N/A | N/A | N/A |
  | MRR | N/A | N/A | N/A |
  | Avg query time (ms) | N/A | N/A | N/A |
- **Validation:**
  - `ruff check --no-cache backend/search/ocr_search.py backend/search/hybrid_search.py backend/utils/text_normalization.py pipelines/build_text_index.py tests/test_ocr_retrieval.py backend/api/routes.py`: PASS.
  - `python -m unittest tests.test_ocr_retrieval`: PASS with fixture terms `UBND`, `ubnd`, `uy ban`, `pho`, `phở`, `da nang`, `Đà Nẵng`, `VinFast`, and `video_ids` filtering.
  - `pipelines/build_text_index.py --ocr-dir data/ocr --metadata-dir data/metadata --db-path data/vmars.db --overwrite`: exits clearly with `No OCR JSON found in data\ocr`.
  - `scripts/smoke_api.py`: PASS in real OpenCLIP + FAISS mode; with empty OCR table, hybrid dispatch falls back vector-only and records `ocr_engine_failed` warning without breaking `/api/search`.
- **Ket luan:** Code path is ready for Multimedia OCR handoff. Do not claim W2 quality pass yet.
- **Blocker:** `ocr_data_not_available`. Once `data/ocr/*_ocr.json` or `data/ocr/sample_v001_ocr_sample.json` exists, rebuild `data/vmars.db`, run vector-only and hybrid benchmarks on `ground_truth_w2_verified.jsonl`, then compare hybrid `p@10 >= vector_only p@10`.

### [2026-05-30] W2 OCR handoff import + hybrid smoke benchmark
- **Nguoi:** Cuong / Retrieval Engineer
- **Nhanh:** `feature/W2-retrieval-ocr-bm25-hybrid`
- **Module:** M03/M07/M09 OCR text retrieval and hybrid fusion
- **Thay doi:** Imported Nghia's OCR handoff from `E:/Downloads/ocr.zip`, rebuilt SQLite OCR FTS, verified OCR evidence through `/api/search` and `/api/frame`, and ran vector-only vs OCR-hybrid benchmark smoke reports.
- **Config:** OCR source `ocr.zip`, SQLite FTS5 `unicode61 remove_diacritics 2`, min confidence `0.3`, RRF `k=60`, `top_k=20`.
- **Dataset:** `sample_v001`, 16 OCR JSON files discovered, 896 OCR records imported, 533 frames with OCR, 13/15 videos with OCR rows. `video_009` and `video_010` have 0 OCR records in this handoff. The source zip includes `ocr_errors.jsonl` with 617 error lines.
- **Reports:**
  - Vector-only smoke: `data/eval/reports/benchmark_report_20260530_210653.json`
  - OCR-hybrid smoke: `data/eval/reports/benchmark_report_20260530_210916.json`
- **Ket qua:**
  | Metric | Vector-only smoke | OCR-hybrid smoke | Delta |
  |--------|-------------------|------------------|-------|
  | p@5 | 0.0214 | 0.0143 | -0.0071 |
  | p@10 | 0.0107 | 0.0107 | 0.0000 |
  | recall@20 | N/A | N/A | N/A |
  | MRR | 0.1071 | 0.0774 | -0.0297 |
  | Avg query time (ms) | 2057 | 2083 | +26 |
- **Validation:**
  - `pipelines/build_text_index.py --ocr-dir data/ocr --metadata-dir data/metadata --db-path data/vmars.db --overwrite`: PASS, 896 rows / 533 frames.
  - Direct OCR search spot-check: `PBS`, `Hanoi`, `VinFast`, `Kenneth Bokor`, `Vietnam War` returned OCR matches.
  - API smoke: `filters.use_ocr=false` returned vector/mock-only; `filters.use_ocr=true` returned `models_used=["mock","ocr_bm25"]` and OCR evidence for `VinFast` / `Kenneth Bokor`.
  - `/api/frame/video_011_f0076`: returned OCR rows; `/api/frame/video_010_f0000`: returned `ocr: []` with `ocr_data_not_available`.
  - `ruff check --no-cache ...`: PASS.
  - `python -m unittest tests.test_ocr_retrieval`: PASS.
  - `scripts/smoke_api.py` forced mock mode: PASS.
- **Ket luan:** OCR import and hybrid code path are unblocked, but this is not a real W2 quality pass because the local server fell back to mock vector search.
- **Blocker:** `real_openclip_oom`. Loading OpenCLIP `ViT-L-14` failed on this machine with `DefaultCPUAllocator: not enough memory`, so the benchmark reports above are smoke-only. Re-run the same benchmark on a stronger machine/GPU or with enough RAM before claiming `hybrid p@10 >= vector_only p@10`.

---

## Week 3

### [2026-06-04] W3 Leader integration + vector_only real baseline (gate W2 carryover)
- **Người:** Leader / System Architect
- **Nhánh:** `feature/W3-leader-integration-benchmark`
- **Module:** M07/M09/M12 integration (schema gate + API multi-channel + benchmark harness)
- **Thay đổi:**
  - Schema canonical: `asr_segments.transcript_unaccent`, `asr_fts`/`ocr_fts` tokenizer `unicode61 remove_diacritics 2` + cột unaccent (schema.sql ≡ database_schema.md, xoá drift W2); hợp đồng `objects` = 1 row/instance.
  - API: `/api/search` dispatch hybrid khi `use_ocr|use_asr|use_objects`; `/api/frame` trả `asr[]`/`objects[]`; warning codes `asr/object_data_not_available`, `asr/objects_table_query_failed`; channel `asr_bm25`/`object_filter` chỉ báo khi có channel_score thật (no overclaim).
  - Benchmark harness: `--label` + `--config vector_only|ocr_only|hybrid`, explicit filters (no accidental ASR/object defaults), honesty gate `mock_detected`/`quality_claimable`, fix UTF-8 stdout + classifier `fallback_data_missing`.
- **Config:** OpenCLIP `ViT-L-14` (`laion2b_s32b_b82k`), FAISS `IndexFlatIP`, CPU, `top_k=20`, `search_mode=openclip_faiss` (KHÔNG mock).
- **Dataset:** `sample_v001`; 60 query (`queries.jsonl`), chấm trên 28 `ground_truth_w2_verified.jsonl`. **OCR/ASR/object rows = 0** (chưa có handoff Multimedia/Retrieval W3).
- **Reports:**
  - vector_only legacy run: `data/eval/reports/benchmark_report_20260604_051934.json` (`quality_claimable=false`, `channel_fallback=true`) — `--use-ocr false` lúc chạy vẫn để ASR/object default bật, nên artifact chỉ giữ làm real smoke/baseline tham khảo; cần rerun bằng `--config vector_only` để có clean vector-only report.
  - hybrid (fallback): `data/eval/reports/benchmark_report_20260604_052146.json` (`quality_claimable=false`, `channel_fallback=true`, `ocr_data_missing=60`, `asr/object_data_missing=60`)
- **Kết quả (REAL OpenCLIP — không mock):**
  | Metric | vector_only | hybrid (fallback) | Delta |
  |--------|-------------|-------------------|-------|
  | p@5    | 0.0929      | 0.0929            | 0.0000 |
  | p@10   | 0.0714      | 0.0714            | 0.0000 |
  | MRR    | 0.2526      | 0.2526            | 0.0000 |
  | Avg query time (ms) | 2122 | 2141 | +19 |
- **Gate W2 `hybrid p@10 ≥ vector_only p@10`:** ⚠️ **CHƯA đóng gate thật** — hybrid == vector-only do `ocr/asr/object_data_not_available` (chưa có data), hybrid fallback vector-only. Benchmark honesty gate đánh dấu các report fallback `quality_claimable=false` (channel_fallback) — KHÔNG claim hybrid quality pass. Cần OCR/ASR/object index (Multimedia handoff + Retrieval build) và rerun clean `vector_only`/`ocr_only`/`hybrid`.
- **Bằng chứng chạy thật:** server `openclip_faiss` mode (real, không OOM lần này); hybrid run: `models_used=["openclip_faiss"]` (KHÔNG báo nhầm `ocr_bm25`), warning `ocr_data_not_available`, `ocr_status=fallback_data_missing` → dispatch + no-overclaim path verified end-to-end.
- **Kết luận:** Establish **real OpenCLIP smoke baseline tham khảo** (p@10=0.0714 trên 28 verified) nhưng chưa phải clean quality gate vì legacy vector run vẫn bật ASR/object defaults. Đóng gate đầy đủ chờ OCR/ASR/object data + rerun clean `vector_only`/`ocr_only`/`hybrid` bằng `--config` (ưu tiên Kaggle/GPU nếu local OOM trở lại).
- **Notes:** Local lần này load được ViT-L-14 (khác blocker W2 `real_openclip_oom`); nếu máy khác OOM thì theo plan Kaggle trong contract §11.

---

### [2026-06-09] W3 Retrieval ASR/Object text-index smoke on low-RAM local machine
- **Nguoi:** Cuong / Retrieval Engineer
- **Nhanh:** `feature/W3-retrieval-hybrid-fusion`
- **Module:** M09/M10 hybrid retrieval, RRF fusion, ASR BM25, object filter
- **Thay doi:** Synced W3 Retrieval branch with latest `origin/develop`, rebuilt CodeGraph, imported local OCR/ASR/object handoff into a SQLite smoke DB, and verified lightweight retrieval-channel tests. Full benchmark is deferred to Lead/GPU machine because this local machine is RAM constrained.
- **Config:** `pipelines/build_text_index.py --channels ocr,asr,objects`, SQLite FTS5 `unicode61 remove_diacritics 2`, local smoke DB `DB_PATH=.tmp_tests/w3_smoke4/vmars.db`, `SQLITE_JOURNAL_MODE=TRUNCATE`.
- **Dataset:** `sample_v001`, 15 videos. ASR/object data came from latest `origin/develop` Multimedia handoff. The local `data/vmars.db` artifact was not committed.
- **Index summary:**
  | Channel | Count | Notes |
  |---------|-------|-------|
  | OCR | 1003 rows | 533 frames with OCR text |
  | ASR | 120 segments | 15 videos, `Vietnam` FTS query returned matches |
  | Objects | 6023 instances | 904 frames, 28 skipped records with unmatched metadata |
  | Object labels | 4180 `person` rows | Main labels include `person`, `motorcycle`, `car` |
- **Validation:**
  - `npx @colbymchenry/codegraph sync`: PASS after merge from `origin/develop`.
  - `ruff check --no-cache backend/database/connection.py tests/test_text_index_w3.py tests/test_asr_object_retrieval.py`: PASS.
  - `python -m unittest tests.test_text_index_w3 tests.test_asr_object_retrieval tests.test_fusion`: PASS, 11 tests.
  - Direct SQLite checks: `ocr_results=1003`, `asr_segments=120`, `objects=6023`, `asr_fts MATCH Vietnam=4`, `objects label=person=4180`.
- **API smoke:** Not completed in this Codex session because starting the background `uvicorn` process was blocked by the local Codex reviewer after the previous app crash. Run the API smoke manually or on Lead machine with:
  ```powershell
  $env:DB_PATH = ".tmp_tests\w3_smoke4\vmars.db"
  $env:SQLITE_JOURNAL_MODE = "TRUNCATE"
  .venv\Scripts\python.exe -m uvicorn backend.app:app --port 8000
  ```
- **Benchmark status:** Deferred to Lead/GPU machine. Do not claim W3 quality pass until a non-mock report has `quality_claimable=true` and `hybrid mean_p@10 >= vector_only mean_p@10`.
- **Lead benchmark commands:**
  ```powershell
  .venv\Scripts\python.exe scripts\benchmark.py --config vector_only --label w3_vector_only `
    --queries data/eval/queries.jsonl --ground-truth data/eval/ground_truth_w2_verified.jsonl --top-k 20

  .venv\Scripts\python.exe scripts\benchmark.py --config hybrid --label w3_hybrid `
    --queries data/eval/queries.jsonl --ground-truth data/eval/ground_truth_w2_verified.jsonl --top-k 20
  ```
- **Ket luan:** W3 Retrieval text-channel ingest is smoke-ready locally. Quality gate remains pending Lead/GPU benchmark and manual API smoke confirmation.

---

## Week 4

### [2026-06-11] W4 Leader fixes: autoparse wiring + ingest chính thức + benchmark DB populated

- **Người:** Leader / System Architect
- **Nhánh:** `feature/W4-leader-w3-review-fixes`
- **Module:** M08 wiring / M07 ingest / M09 dispatch / benchmark harness
- **Nguồn việc:** `docs/ContractForAI/Leader/phase1/W3/w3_milestone_system_review_and_fix_contract.md` (LD-P1-1, LD-P1-2, LD-P2-1, LD-P2-2, RT-P2-1 phần Leader-owned)
- **Thay đổi:**
  - **LD-P1-1:** `/api/search` tự gọi `query_parser.build_search_payload` khi request thiếu `query_en`/`query_variants_en` (import-guarded). Raw VI không còn vào OpenCLIP im lặng; `translation_not_available` bắn trên MỌI đường dispatch; `parse_warnings` (vd `translation_degraded`) pass-through. `search_strategy` truyền vào hybrid kwargs (chờ Retrieval consume — RT-P1-1). `query_plan.objects` giữ `[]` tới khi LLM-P1-1 fix lexicon `motorbike`→`motorcycle`.
  - **LD-P2-2:** Ingest chính thức `data/vmars.db`: `ocr_records=1003`, `asr_segments=120`, `object_instances=6015` (manifest-verified); thêm §7.1 "Build text/metadata DB" vào `docs/Deployment/setup.md`.
  - **LD-P2-1:** Implement `GET /api/video/{video_id}/preview` (Option A — static URL từ mount `/videos`, ưu tiên file clipped khớp scope index).
  - **RT-P2-1 (Leader-owned):** `object_data_not_available` chỉ bắn khi request có object criteria; classifier benchmark phân biệt thiếu-data-hệ-thống (count == completed) vs per-query no-match.
- **Config:** OpenCLIP `ViT-L-14` (`laion2b_s32b_b82k`), FAISS `IndexFlatIP`, CPU, `top_k=20`, `search_mode=openclip_faiss` (KHÔNG mock), DB `data/vmars.db` ĐÃ ingest 3 kênh.
- **Dataset:** `sample_v001`; 60 query (`queries.jsonl`), chấm trên 28 `ground_truth_w2_verified.jsonl`.
- **Reports:**
  - vector_only postfix: `benchmark_report_20260611_091224.json` (`quality_claimable=true`)
  - hybrid postfix: `benchmark_report_20260611_092039.json` (`quality_claimable=true`, `channel_fallback=false`, `hybrid_used=60`, `failed=0`)
  - Tham chiếu review độc lập 2026-06-11 (trước fix): `benchmark_report_20260611_{051645,050915}.json`
- **Kết quả (REAL OpenCLIP, DB populated — lần đầu đo hybrid với data đầy đủ):**
  | Metric | vector_only | hybrid (RRF đều trọng số) | Delta |
  |--------|-------------|---------------------------|-------|
  | p@5    | 0.0929      | 0.0214                    | −0.0715 |
  | p@10   | 0.0714      | 0.0286                    | −0.0428 |
  | MRR    | 0.2713      | 0.0898                    | −0.1815 |
  | Avg query time (ms) | 2249 | 2344 | +95 |
- **Gate `hybrid p@10 ≥ vector_only p@10`:** ❌ **FAIL — hybrid hiện LÀM GIẢM chất lượng** trên 28 verified GT. Nguyên nhân: OCR/ASR keyword fallback tokenize query dài → BM25 match nhiễu → RRF đều trọng số pha loãng kênh visual. Số đo này là baseline "trước fix fusion" cho RT-P1-1 (weighted fusion, Retrieval W4). **CẤM claim hybrid quality pass.**
- **Sanity autoparse:** vector_only postfix P@5/P@10 **khớp chính xác** baseline trước wiring (0.0929/0.0714) → autoparse không phá vector path với query EN; MRR nhỉnh hơn (0.2526→0.2713) do vài query được parser chuẩn hoá. Smoke VI: `{"query":"xe máy màu đỏ trên đường"}` → `vector_query="red motorbike on road"`, không warning.
- **Ghi chú trung thực:** `asr_data_missing_count=1` trong run hybrid = 1 query không match BM25 ASR (data tồn tại, no-match hợp lệ) — không phải fallback; classifier mới không tính vào `channel_fallback`. Thiếu-data-hệ-thống (count == 60/60) vẫn bị chặn như cũ.
- **Kết luận:** Giữ. Wiring + ingest + preview đóng theo contract; KPI hybrid chuyển giao Retrieval (RT-P1-1) với baseline sạch để so sánh.

---

### [2026-06-15] W4 Retrieval SigLIP + Fusion V2 + Similar smoke

- **Người:** Cường / Retrieval Engineer
- **Nhánh:** `feature/W4-retrieval-siglip-fusion-similar`
- **Module:** M02/M09/M10 image-to-image similar, optional SigLIP channel, weighted fusion v2.
- **Thay đổi:** Added config-backed dynamic weighted fusion, filtered fallback OCR/ASR keywords to reduce BM25 noise, wired parser `query_type/search_strategy/asr_keywords` into hybrid search, added optional SigLIP channel and versioned SigLIP embedding CLI, and moved similar-frame behavior into Retrieval service with scope filtering.
- **Config:** `configs/fusion_weights.w4.json` (`auto|rrf|weighted`), SigLIP default `ViT-B-16-SigLIP-256` + `webli`, SigLIP artifacts expected at `data/embeddings/siglip/*_v001` and `data/indexes/siglip_sample_v001_v001.faiss`.
- **Validation:**
  - `ruff check --no-cache backend pipelines scripts tests`: PASS.
  - `python -m unittest tests.test_fusion tests.test_w3_integration tests.test_query_parser tests.test_asr_object_retrieval tests.test_text_index_w3 tests.test_w4_retrieval_fusion tests.test_similar_search tests.test_siglip_pipeline`: PASS, 48 tests.
  - `python -m compileall backend pipelines scripts tests`: PASS.
  - FastAPI TestClient smoke in mock vector mode: `/api/health`, `/api/search` with `fusion_method=rrf`, `/api/search` with `use_siglip=true` returned `siglip_data_not_available`, `/api/search/similar` returned scoped results.
- **Benchmark status:** PENDING Lead/GPU. No local claim for RT-P1-1 quality gate until real reports compare `vector_only`, `hybrid_rrf`, `hybrid_weighted`, and `visual_siglip` with `quality_claimable=true`.
- **Kết luận:** Code path is smoke-ready. Quality/KPI remains unclaimed until Lead/GPU benchmark proves `hybrid_weighted` and/or SigLIP improves the 2026-06-11 real baseline.

---

## Tổng hợp so sánh

| Ngày | Thay đổi | p@5 | p@10 | recall@20 | MRR | Query time |
|------|---------|-----|------|-----------|-----|------------|
| 2026-05-18 | W1 mock-mode API benchmark baseline | N/A | N/A | N/A | N/A | 23ms |
| 2026-05-21 | W1 OpenCLIP + FAISS real retrieval baseline | N/A | N/A | N/A | N/A | 2369ms |
| 2026-05-22 | W1 OpenCLIP + FAISS full sample_v001 rebuild | N/A | N/A | N/A | N/A | 74ms |
| 2026-05-28 | W2 OCR BM25 + hybrid smoke, blocked by missing OCR JSON | N/A | N/A | N/A | N/A | N/A |
| 2026-05-30 | W2 OCR handoff import + hybrid smoke benchmark, mock vector due OOM | 0.0143 | 0.0107 | N/A | 0.0774 | 2083ms |
| 2026-06-04 | W3 vector_only REAL OpenCLIP baseline (28 verified GT) | 0.0929 | 0.0714 | N/A | 0.2526 | 2122ms |
| 2026-06-04 | W3 hybrid REAL (fallback vector-only, no OCR data) | 0.0929 | 0.0714 | N/A | 0.2526 | 2141ms |
| 2026-06-11 | W4 vector_only REAL + autoparse (DB populated) | 0.0929 | 0.0714 | N/A | 0.2713 | 2249ms |
| 2026-06-11 | W4 hybrid REAL DB populated (RRF đều — FAIL gate, chờ RT-P1-1) | 0.0214 | 0.0286 | N/A | 0.0898 | 2344ms |
| 2026-06-15 | W4 Retrieval Fusion V2/SigLIP/similar smoke | N/A | N/A | N/A | N/A | mock API smoke |

### [2026-06-12] W4 LLM VLM rerank structural implementation

- **Người:** LLM / Agent Engineer
- **Nhánh:** `feature/W4-llm-vlm-rerank`
- **Module:** M11 VLM Reranking + Tier 0 clip-level rerank
- **Thay đổi:** Approved contract W4; thêm `backend/search/rerank.py`, `rerank_model.py`, `rerank_clip.py`; thêm unit test GPU-free; thêm benchmark structural, wire proposal và script chạy real VLM sau trên Kaggle/GPU.
- **Config:** `ENABLE_VLM_RERANK=false` / unset; không cài `transformers`, `accelerate`, `qwen-vl-utils` trong sandbox.
- **Structural result:** skip-path giữ nguyên kết quả khi VLM unavailable; p@10 skip-path = baseline vector path `0.0714` vì identity transform.
- **Validation:**
  - Import sanity: PASS (`vlm_available() is False` khi env chưa set).
  - `python -m pytest tests/test_rerank.py -q`: PASS, 8/8 tests.
  - `python -m pytest tests/ -q`: PASS, 91/91 regression tests.
  - `python -m py_compile backend/search/rerank.py backend/search/rerank_model.py backend/search/rerank_clip.py scripts/run_rerank_benchmark.py`: PASS.
  - Custom trailing-whitespace check trên touched files: PASS.
  - `ruff check ...`: NOT RUN trong container này vì command `ruff` không có sẵn.
  - Smoke với `MockSearchEngine`: BLOCKED do sandbox không có populated `data/vmars.db` (`no such table: frames`); unit skip-path đã cover identity behavior.
- **Real benchmark:** PENDING GPU RUN — cần Kaggle/GPU + `ENABLE_VLM_RERANK=true` + optional VLM deps.
- **Wire proposal:** Đã tạo `docs/ContractForAI/LLMEngineer/phase1/W4/rerank_wire_proposal_w4.md`; Leader quyết định điểm gọi trong request flow.
- **Ghi chú trung thực:** `_generate()` trong `rerank_model.py` để `NotImplementedError` có chủ đích cho phần processor/model API thật; sandbox tests mock `score_frame`/`score_clip`.

> **Cập nhật 2026-06-14 (review W4, post-#47 rebase):** một số dòng trên đã cũ — đính chính:
> - `_generate()` **đã implement** (Qwen2.5-VL qua transformers, commit `c484449`) — **vẫn UNVERIFIED on GPU**, chưa thay đổi kết luận "Real benchmark PENDING GPU RUN".
> - `ruff check` + `ruff format --check backend/ scripts/` **đã chạy, PASS** (CI Lint & Type Check xanh trên PR #49).
> - Sau rebase lên develop (đã có #47): `pytest tests/ -q` = **110 passed** (không còn 91); `run_rerank_benchmark.py` nay report thêm **hit@10 + MRR** dùng chung KPI gate QĐ-W4-1.
> - Bảng benchmark rerank vẫn rỗng/PENDING — **không claim số** tới khi smoke GPU pass + chạy ≥50 GT.

---

### [2026-06-16] W4 wrap — trạng thái gate (KHÔNG có run real mới)

- **Người:** Leader (weekly-wrap).
- **Bằng chứng:** develop `53afd2f` (sau PR #52). Toàn bộ code MVP4 (rerank/SigLIP/fusion v2/submit) đã merge; gate kỹ thuật xanh.
- **KPI QĐ-W4-1 (`hit@10≥0.5 & MRR≥0.4`):** **KHÔNG đo được** — GT = 28 < 50 ⇒ `kpi_claimable=false`. **KHÔNG claim MVP4 đạt.**
- **RT-P1-1:** code weighted fusion + SigLIP đã merge (#52) nhưng **chưa có run thật post-fix** — số real cuối cùng vẫn là hybrid RRF 06-11 (p@10 0.0286 < vector_only 0.0714). Gate vẫn OPEN.
- **Carryover W5:** 50 GT, ASR rerun (env 3.12+CUDA), SigLIP/rerank GPU encode + benchmark, mock 16/6. Chi tiết: `docs/Reports/phase1/W4_weekly_report.md`.

---

## Week 5

### [2026-06-21] W5 System-Review Fix (Nhóm A code-fix) — reconcile + gate kỹ thuật

- **Người:** Leader / System Architect (reconcile doc-theo-code sau review độc lập PR #54).
- **Nhánh:** `feature/W5-fix-system-review` (base `develop`).
- **Module:** M08 query routing / M09 dispatch / M10 fusion / OCR cascade / ASR VAD-clamp / UI mock-gating.
- **Nguồn việc:** `docs/ContractForAI/Leader/phase1/W5/leader_w5_system_review_fix_contract.md` (APPROVED 2026-06-16, Option A §3.1–3.4) — Nhóm A.
- **Thay đổi (đã merge trên nhánh fix, reconcile vào doc hôm nay):**
  - **F-1 (P0-2):** `_normalize_channel_scores` bỏ min-max → **max-norm per channel** (chia cho max, clamp ≤0 → 0). `backend/search/fusion.py`.
  - **F-4 (P1-1):** `object_filter` đặt `channel_scores.object` = **score thật** (tổng `matched_count`, chuẩn hoá nội kênh ở fusion), KHÔNG hard-code `1.0`; instance hiển thị ở `evidence.objects`. `backend/search/object_filter.py`.
  - **F-6 (P1-3):** thêm preset `default` (= visual, openclip-dominant) vào `configs/fusion_weights.w4.json`; `resolve_fusion_weights` fallback `default` trước khi trả `{}`; `detect_query_type` không emit `unknown` cho query non-empty (map → `visual`). `backend/search/fusion.py`, `query_parser_rules.py`.
  - **F-2/F-3/F-5/F-7/F-8..F-15:** OCR cascade index fix, translation low-coverage guard, OCR-cue trước khi lật type=ocr, ASR span-clamp theo duration, UI mock-gating/badge-from-models_used/forward filter (commit theo role — không reconcile số ở đây).
- **Gate kỹ thuật (Leader TỰ chạy lại trong phiên reconcile — KHÔNG tin report):**
  - `ruff check backend pipelines scripts tests`: **PASS** (exit 0).
  - `ruff format --check backend scripts`: **PASS** (41 files already formatted).
  - `pytest tests -q` (PYTHONUTF8=1): **139 passed**, 1 warning (`faster-whisper not installed` — expected, env không có VAD deps).
  - Frontend `npx tsc --noEmit`: **PASS** (exit 0); `npm run lint`: **PASS**; `npm run build`: **PASS** (`✓ built in 803ms`, `dist/index.html` present; chỉ warning `COMMONJS_VARIABLE_IN_ESM` từ `dashjs`, không phải error).
- **RT-P1-1 (KPI/quality — KHÔNG claim đóng):**
  - **Số do NHÁNH FIX báo** (chưa Leader re-verify): vector_only p@10 **0.0714**; hybrid_weighted **sau fix** p@10 **0.0714** (= TIE với vector_only); hybrid_weighted **trước fix** p@10 **0.0607**. Tức fix kéo weighted từ thua (0.0607) lên hoà (0.0714) trên GT hiện có.
  - **Provenance:** số trên đo trên **GT = 28** (`ground_truth_w2_verified.jsonl`), **CHƯA Leader re-verify** trong phiên này (KHÔNG start uvicorn + benchmark live ở đây). `quality_claimable=false`, `kpi_claimable=false`, `gt_sufficient=false`.
  - **KHÔNG claim RT-P1-1 / P0-1 đóng.** Theo contract §1, P0-1 chỉ đóng khi re-benchmark đạt `weighted p@10 ≥ vector_only p@10` trên **≥50 GT**. TIE trên 28 GT chưa đủ điều kiện đóng gate.
- **UNVERIFIED trong phiên này:** benchmark 3-config (vector/weighted/rrf) trên GT — KHÔNG tự chạy live; dùng số nhánh fix báo + provenance ở trên. KHÔNG bịa số mới.
- **Deferred (carryover W5, giữ nguyên):**
  - **C-1 (P0-3):** rerun ASR thật env Py3.12 + faster-whisper + `vad_filter=True` → re-ingest; manifest `model` phản ánh model thật.
  - **C-2 (P1-7):** reconcile ingest count (OCR manifest 1910 / file 900 / DB 1003; objects 6051→6015) + regenerate/re-ingest cùng một run.
  - SigLIP/VLM GPU verify (encode + benchmark thật trên GPU).
  - Nâng GT từ 28 → **≥50** (điều kiện bắt buộc để đo/đóng KPI QĐ-W4-1 và gate RT-P1-1).
- **Kết luận:** Gate kỹ thuật xanh (tự chạy lại). Code-fix Nhóm A reconcile vào 3 doc Leader-owned (`M10_ScoreFusion.md`, `api_contract.md`, doc này). **CHƯA claim chất lượng/KPI** — chờ re-benchmark ≥50 GT (Leader-người chạy live). Không ký APPROVED trong reconcile này.
