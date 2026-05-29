# 🧪 EXPERIMENT LOG — V-MARS

> **Mục đích:** Ghi lại mọi thay đổi ảnh hưởng đến chất lượng retrieval. Đây là **sổ nhật ký thí nghiệm** bắt buộc theo VibeCode Bước 6.
> **Quy tắc:** Không merge code nếu metric giảm mà không có lý do chính đáng.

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

---

## Week 3

---

## Week 4

---

## Tổng hợp so sánh

| Ngày | Thay đổi | p@5 | p@10 | recall@20 | MRR | Query time |
|------|---------|-----|------|-----------|-----|------------|
| 2026-05-18 | W1 mock-mode API benchmark baseline | N/A | N/A | N/A | N/A | 23ms |
| 2026-05-21 | W1 OpenCLIP + FAISS real retrieval baseline | N/A | N/A | N/A | N/A | 2369ms |
| 2026-05-22 | W1 OpenCLIP + FAISS full sample_v001 rebuild | N/A | N/A | N/A | N/A | 74ms |

## 2026-05-26 — W2 LLM Query Expansion Utility Smoke Benchmark

- Thay đổi: thêm `backend/utils/translation.py` với fallback dictionary VI→EN, query variants, và OCR keyword preservation cho payload `query_vi/query_en/query_variants_en/ocr_keywords`.
- Method: `fallback_dict`; Gemini/OpenAI API path chưa được claim pass vì runtime hiện tại không có API key, chỉ fallback khi `ENABLE_EXTERNAL_API=true` nhưng thiếu key.
- Queries tested: 20 query expansion/eval entries trong `docs/ContractForAI/LLMEngineer/phase1/W2/translation_eval_log_w2.md`; benchmark API thử với 60 query seed và 28 verified ground truth.
- Benchmark command: `python scripts/benchmark.py --queries data/eval/queries.jsonl --ground-truth data/eval/ground_truth_w2_verified.jsonl --output-dir data/eval/reports --use-ocr true`.
- Benchmark artifact note: previous mock-mode benchmark artifact was removed from LLM evidence because it did not exercise `translation.py`.
- Result note: API smoke connected, but backend reported mock mode / FAISS index not found, so all queries returned 0 results and quality metrics were `P@5=0.0`, `P@10=0.0`, `MRR=0.0`. This is not a valid retrieval quality sign-off; quality benchmark remains pending Retrieval hybrid v0 + real index/OCR BM25. It must not be used as LLM query-expansion quality evidence.


### [2026-05-29] W2 LLM Query Expansion review-v2 fix
- **Người:** LLM/Agent Engineer
- **Nhánh:** `feature/W2-llm-query-expansion`
- **Module:** M08 Query Understanding utility prototype
- **Thay đổi:** Fixed review-v2 blockers in fallback translation: Unicode token-level guard, no-accent residual guard, OCR cue context trimming, generic romanized duplicate dedupe, and regenerated 20-entry eval log.
- **Config:** `ENABLE_EXTERNAL_API=false`, fallback dictionary/rule-based mode; official Gemini/OpenAI API approval pending.
- **Dataset:** 20 translation eval entries plus review-v2 stress cases.
- **Kết quả:** Manual V2 review smoke PASS; `query_en` outputs contain no decomposed Vietnamese fragments; variants remain 3–5; OCR keywords preserve Vietnam/Vietnamese, Hanoi/Hà Nội, Mui Ne/Mũi Né, Hoi An/Hội An.
- **Kết luận:** Keep for re-review. Retrieval-quality benchmark remains pending W3/runtime integration.
- **Notes:** Fallback output is optimized as concise CLIP/search phrases, not natural sentence translation.
