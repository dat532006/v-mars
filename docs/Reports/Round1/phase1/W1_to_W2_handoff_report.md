# W1 → W2 Handoff Report — Phase 1 Foundation / Cross-role

## 1. Metadata

- Project: V-MARS
- Role/Module: Cross-role Phase 1 Foundation (Leader, Multimedia, Retrieval, UI, LLM)
- Phase: phase1
- Week summarized: Week 1
- Target reader: AI/Developer triển khai Week 2
- Generated date: 2026-05-26 (Asia/Bangkok, theo environment context)
- Current branch: `feature/W2-leader-ocr-api-benchmark`
- Latest commit: `9000a64 docs: sync W2 taskbrief gates and ground truth package`
- Related task brief:
  - `docs/TaskBrief/Leader/phase1/w1.md`
  - `docs/TaskBrief/MultimediaEngineer/phase1/w1.md`
  - `docs/TaskBrief/RetrievalEngineer/phase1/w1.md`
  - `docs/TaskBrief/UIEngineer/phase1/w1.md`
  - `docs/TaskBrief/LLMEngineer/phase1/w1.md`
  - `docs/TaskBrief/*/phase1/w2.md`
  - `docs/TaskBrief/phase1_w2_dependency_map.md`
- Related contracts:
  - `docs/ContractForAI/Leader/phase1/W1/*.md`
  - `docs/ContractForAI/MultimediaEngineer/phase1/W1/*.md`
  - `docs/ContractForAI/RetrievalEngineer/phase1/W1/retrieval_w1_openclip_faiss_code_review_contract.md`
  - `docs/ContractForAI/UIEngineer/phase1/W1/*.md`
  - `docs/ContractForAI/LLMEngineer/phase1/W1/*.md`
- Report update 2026-05-26:
  - Đã xóa `docs/ContractForAI/UIEngineer/phase1/W1/ui_w1_search_grid_code_review_findings.md`.
  - Đã xóa `docs/ContractForAI/MultimediaEngineer/break_task/w1_bugfix_contract.md`.
  - Đã xóa `docs/ContractForAI/LLMEngineer/phase1/W1/llm_w1_review_fix_contract.md`.
  - `.gitignore` đã bỏ rule ignore `docs/ContractForAI/**`; contract từ nay hiện trong `git status` và có thể push lên nhánh bình thường.
- Evidence commands run for this report:
  - `git branch --show-current`
  - `git log --oneline --decorate --graph --all --since="14 days ago"`
  - `git status --short`
  - `git diff --stat`
  - `git diff --name-only`
  - `git show --stat --oneline HEAD`
  - `Get-ChildItem docs/ContractForAI -Recurse -File ...`
  - `Get-ChildItem docs -Recurse -File ...`

Lưu ý scope: branch hiện tại đã có commit W2 (`72e4d76`, `7a535a9`, `4f001cf`, `9000a64`). Report này tách rõ bằng chứng W1 khỏi artifact W2/current-branch để không overclaim Week 1.

## 2. Mục tiêu gốc của Week 1

Week 1 Phase 1 có mục tiêu dựng nền MVP1: text query → top frames hiển thị. Theo task brief:

- Leader/System Architect: repo, Docker, FastAPI skeleton, SQLite schema, static thumbnails, `scope_id`/`video_ids`, query batch/submission mock, benchmark skeleton.
- Multimedia: thu thập 10-20 video mẫu, tách keyframes/thumbnails/audio/metadata bằng M01, manifest có source/license và metadata đủ cho Retrieval.
- Retrieval: OpenCLIP ViT-L/14 embeddings, FAISS `IndexFlatIP`, vector search backend, API search đúng contract, filter scope/video.
- UI: React/Vite/Tailwind search grid, search box gọi API, thumbnail grid, preview modal, query batch placeholder, TypeScript types bám API contract.
- LLM/Agent: 50+ seed queries, prompt decomposition prototype, translation strategy, query taxonomy gồm visual/OCR/ASR/object/mixed/Q&A/temporal.

Dependencies chính:

- Retrieval chờ `data/frames`, `data/metadata` từ Multimedia.
- UI chờ `/api/search`, static thumbnails và response contract từ Leader/Retrieval.
- Leader chờ M01/M02 artifacts để verify real retrieval thay vì mock.
- LLM chờ sample video/frame để annotate ground truth thật; W1 được phép để `pending_annotation`.
- W2 OCR phụ thuộc trực tiếp vào W1 frames/metadata/OpenCLIP baseline/API/UI/query seed.

## 3. Những việc Week 1 đã hoàn thành

### 3.1 Leader / System Architect

| # | Hạng mục | Trạng thái | File/Folder liên quan | Evidence | Ghi chú |
|---|----------|------------|----------------------|----------|--------|
| L1 | Repo/backend skeleton được tạo | DONE | `backend/app.py`, `backend/config.py`, `backend/api/models.py`, `backend/api/routes.py`, `backend/database/*`, `backend/search/*`, `scripts/init_db.py`, `scripts/benchmark.py`, `scripts/validate_submission.py` | Commit `d944b17 feat(W1): Leader infrastructure setup - FastAPI backend, SQLite schema, search engine, benchmark scripts`; contracts `fastapi_skeleton_contract.md`, `database_schema_contract.md`, `search_integration_contract.md`, `benchmark_validate_contract.md` | Đây là W1 scaffold ban đầu. |
| L2 | FastAPI app bootstrap + static mount | DONE | `backend/app.py` | Commit `d944b17`; contract `fastapi_skeleton_contract.md` | Có CORS, app init, include router, mount `/thumbnails` và `/frames`. |
| L3 | API models/response envelope W1 | DONE | `backend/api/models.py` | Commit `d944b17`, `c7cf32d`, `9fea03f`; `docs/Architecture/api_contract.md` | Response bám `success/data/message/meta`; current branch W2 đã thêm OCR/query fields. |
| L4 | API route skeleton W1 | DONE | `backend/api/routes.py` | Commit `d944b17`; smoke evidence trong `leader_w1_code_review_contract.md` | Có `/api/health`, `/api/search`, `/api/search/similar`, `/api/frame/{frame_id}`, query batch, selection, submission export/validate. |
| L5 | SQLite schema MVP v1.1 | DONE | `backend/database/schema.sql`, `backend/database/connection.py`, `backend/database/models.py` | Commit `d944b17`, `9fea03f`; contract `database_schema_contract.md`; `scripts/init_db.py --demo` evidence trong Leader review | Có videos, frames, OCR/ASR/object/caption tables, search logs, submission/query batch tables, FTS placeholders. |
| L6 | Metadata/demo DB import | DONE | `scripts/init_db.py` | Commit `d944b17`, `9fea03f`, `3eda56d`; Leader review evidence: demo DB 5 videos/50 frames, metadata import scope `all` fixed | W2 nên dùng script này để import metadata trước API smoke. |
| L7 | Search engine abstraction + mock fallback | DONE | `backend/search/engine.py`, `backend/search/provider.py` | Commit `d944b17`; contract `search_integration_contract.md`; smoke evidence `search_mode=mock` khi thiếu artifact | Không nhầm mock fallback với real retrieval. |
| L8 | Scope filtering ở API/search | DONE | `backend/services/scope_service.py`, `backend/api/routes.py`, `backend/search/engine.py` | Commit `9fea03f`; Leader review smoke: unknown `scope_id` bị reject | W2 OCR/hybrid phải dùng cùng rule, không bỏ qua `scope_id`/`video_ids`. |
| L9 | Query batch workflow MVP | DONE | `backend/services/query_batch_service.py`, `backend/api/routes.py` | Commit `9fea03f`; contract Leader W1; `api_contract.md` | Hỗ trợ `csv`, `json`, `jsonl`; `xlsx` phải reject rõ trong W1. |
| L10 | Submission export/validate MVP | DONE | `backend/services/submission_service.py`, `scripts/validate_submission.py`, `backend/api/routes.py` | Commit `d944b17`, `9fea03f`; smoke evidence adapter unsupported bị reject | Chỉ `generic_csv`, chưa có adapter thi đấu thật. |
| L11 | Search logging | DONE | `backend/services/search_log_service.py`, `backend/database/schema.sql` | Commit `9fea03f`, `3eda56d`; Leader review evidence: `/api/search` tạo 1 row `search_logs`, P2 best-effort logging pass | W2 không được bỏ audit trail khi thêm OCR. |
| L12 | Benchmark script skeleton/runtime | DONE | `scripts/benchmark.py`, `data/eval/sample_queries.jsonl`, `data/eval/reports/benchmark_report_20260518_194524.json` | Commit `d944b17`, `3eda56d`; experiment log 2026-05-18 | W1 mock baseline: 10 sample queries, avg 23ms, p@k N/A. |
| L13 | Docker config | PARTIAL | `Dockerfile`, `docker-compose.yml`, `.env.example` | Contract Leader W1 + review: `docker compose config` pass; `docker compose up --build -d` blocked do Docker daemon stopped | Không claim Docker runtime pass. |
| L14 | Contract ignore policy cleanup | DONE | `.gitignore`, `docs/ContractForAI/**` | Cleanup 2026-05-26: bỏ ignore `docs/ContractForAI/**`; `git check-ignore` trả `NOT_IGNORED` | Từ W2, contract là artifact push bình thường. |

### 3.2 Multimedia Engineer / M01 Keyframe Extraction

| # | Hạng mục | Trạng thái | File/Folder liên quan | Evidence | Ghi chú |
|---|----------|------------|----------------------|----------|--------|
| M1 | Manifest sample_v001 | DONE | `data/manifests/sample_manifest.csv` | Commit `82a1f9c`, `0e6ed9f`, `a3ba538`, `c6fcb57`, `3f9b940`; experiment log 2026-05-20 | Manifest đã được sửa nhiều lần; current local rebuild dùng 15 videos. |
| M2 | Script download sample video | PARTIAL | `scripts/download_sample_videos.py`, `scripts/download_samples.py` | Commit `82a1f9c`, `0e6ed9f`, `cc0bee3`, `c2a8c64` | Dùng cho sample/local; license/source vẫn cần audit nếu dùng ngoài dev. |
| M3 | Pipeline extract frames/thumbnails/audio/metadata | DONE | `pipelines/extract_frames.py` | Commit `82a1f9c`, `0e6ed9f`, `3f9b940`, `9589864`, `85e712d`, `1755b97`; experiment log 2026-05-20 | Đã có scene detection, fixed sampling scene dài, thumbnails, audio, metadata JSON. |
| M4 | Audio extraction safety | DONE | `pipelines/extract_frames.py`, `data/audio/` | Commit `3f9b940`, `85e712d`; local inventory: 15 audio files | Week 2/W3 ASR có thể dựa vào audio, nhưng cần validate lại trước ASR full run. |
| M5 | Timestamp precision | DONE | `pipelines/extract_frames.py`, `data/metadata/*.json` | Commit `3f9b940`; M01 review fix evidence in experiment log/commit | Timestamp đã chuyển từ int sang float precision; quan trọng cho preview/ASR alignment. |
| M6 | Deduplication bằng SSIM/OpenCV | DONE | `pipelines/extract_frames.py` | Commit `3f9b940`; experiment log 2026-05-20 ghi OpenCV SSIM/GaussianBlur | Không dùng histogram cũ làm source truth. |
| M7 | Resume/force/error log | DONE | `pipelines/extract_frames.py`, `data/metadata/extraction_errors.jsonl` nếu có runtime lỗi | Commit `3f9b940`, `9589864`, `85e712d` | Default không nên overwrite output; dùng `--force` có chủ ý. |
| M8 | Local processed sample artifacts | DONE | `data/raw/sample_v001/`, `data/raw/sample_v001_clipped/`, `data/frames/`, `data/thumbnails/`, `data/audio/`, `data/metadata/` | Current inventory for report: raw 15 files, clipped 15 files, frames 1,185, thumbnails 1,185, audio 15, metadata 15 | Các artifact này gitignored; không xóa/rebuild nếu chưa approve. |
| M9 | OCR setup/output W1 | NOT DONE | `data/ocr/`, `pipelines/run_ocr.py` | Current inventory: `data/ocr` NOT FOUND | OCR là Week 2 scope, không tính W1 done. |

### 3.3 Retrieval Engineer / M02-M07-M09 OpenCLIP + FAISS

| # | Hạng mục | Trạng thái | File/Folder liên quan | Evidence | Ghi chú |
|---|----------|------------|----------------------|----------|--------|
| R1 | OpenCLIP embedding pipeline | DONE | `pipelines/run_openclip.py` | Commit `484ef75 feat: add OpenCLIP FAISS pipeline`; fix commit `1755b97`; retrieval contract review | Encode per-video `.npy`, combined `all_embeddings.npy`, `frame_metadata.json`. |
| R2 | Artifact overwrite/version guard | DONE | `pipelines/run_openclip.py`, `pipelines/build_index.py` | Commit `1755b97`; retrieval contract section 9 | Không chạy ghi đè combined embeddings/index nếu thiếu `--overwrite`/version flow. |
| R3 | FAISS index builder | DONE | `pipelines/build_index.py` | Commit `484ef75`, `1755b97`; `data/indexes/openclip_sample_v001_v001_manifest.json` | FAISS `IndexFlatIP`, normalized vectors, manifest records `ntotal`/`dim`. |
| R4 | Vector search runtime validation | DONE | `backend/search/engine.py` | Commit `1755b97`; retrieval contract: metadata length validation smoke passed | API không nên load real mode nếu `len(metadata) != index.ntotal`. |
| R5 | Local OpenCLIP artifacts | DONE | `data/embeddings/openclip/all_embeddings.npy`, `data/embeddings/openclip/frame_metadata.json`, per-video `.npy` | `run_manifest.json`: model `ViT-L-14`, pretrained `laion2b_s32b_b82k`, CPU, 15 videos, 1,185 frames, shape `[1185,768]`, elapsed 997.3s | Artifact local, gitignored. |
| R6 | Local FAISS v001 artifact | DONE | `data/indexes/openclip_sample_v001_v001.faiss`, `data/indexes/openclip_sample_v001_v001_manifest.json` | Index manifest: `ntotal=1185`, `dim=768`, normalized true, elapsed 0.121s | Không overwrite v001; W2 benchmark can use as vector baseline. |
| R7 | Real-mode API smoke | DONE | `backend/search/engine.py`, `scripts/smoke_api.py` | Retrieval contract: `scripts/smoke_api.py` PASS, `search_fallback_reason=none` sau artifacts | Real mode proof phụ thuộc local artifacts tồn tại. |
| R8 | 50-query runtime benchmark | PARTIAL | `data/eval/reports/benchmark_report_20260522_161557.json`, `docs/Evaluation/experiment_log.md` | Report timestamp 2026-05-22, `total_queries=50`, avg latency 74ms, 50/50 queries returned 20 results, 0 errors | Runtime/search coverage only; p@5/p@10/MRR N/A. |
| R9 | Human review packet | PARTIAL | `data/eval/reports/human_review_top10_20260522.csv` | Commit `1755b97`; retrieval contract: 50 queries x top10 rows generated | Needs human labeling; not final quality sign-off. |
| R10 | OCR/BM25/hybrid retrieval | NOT DONE | `backend/search/ocr_search.py`, `backend/search/hybrid_search.py`, `pipelines/build_text_index.py` | NOT FOUND in W1 evidence; W2 briefs assign this to Retrieval | Do not claim hybrid OCR until W2 implements. |

### 3.4 UI Engineer / M12 Search Grid

| # | Hạng mục | Trạng thái | File/Folder liên quan | Evidence | Ghi chú |
|---|----------|------------|----------------------|----------|--------|
| U1 | React/Vite/Tailwind app init | DONE | `frontend/package.json`, `frontend/vite.config.ts`, `frontend/src/main.tsx`, `frontend/src/index.css` | Commit `ce3a872 feat(ui): Khởi tạo React Search Grid MVP...` | W1 UI project exists; W2 should not re-init. |
| U2 | API client + image URL helper | DONE | `frontend/src/utils/api.ts` | Commit `ce3a872`; UI contract `ui_w1_search_grid_contract.md` | Uses `VITE_API_BASE_URL`/default backend URL. |
| U3 | Search hook/API integration | DONE | `frontend/src/hooks/useSearch.ts` | Commit `ce3a872`; fix commit `40d2682` | Sends `/api/search` with `filters.scope_id='all'`, `video_ids=[]`; loading race was fixed in later commit. |
| U4 | SearchBox | DONE | `frontend/src/components/SearchBox.tsx` | Commit `ce3a872`, `40d2682`, `0d9d204` | Later refactor made query batch/search sync safer; current verification should be rerun. |
| U5 | ResultGrid + FrameCard | DONE | `frontend/src/components/ResultGrid.tsx`, `frontend/src/components/FrameCard.tsx` | Commit `ce3a872`, `8aa0d33`, `0d9d204` | Grid/card exist; W2 adds OCR snippet without breaking stable dimensions. |
| U6 | Frame preview modal | DONE | `frontend/src/components/FramePreview.tsx` | Commit `ce3a872`, `40d2682`, `0d9d204` | Preview modal exists; W2 extends detail OCR panel. |
| U7 | Query batch placeholder | DONE | `frontend/src/components/QueryBatchPanel.tsx` | Commit `ce3a872`, `0d9d204` | Placeholder exists; W2 must preserve workflow when adding filters. |
| U8 | Image fallback for missing thumbnails/frames | DONE | `frontend/public/placeholder-frame.svg`, `frontend/src/components/ImageWithFallback.tsx` | Commit `40d2682`; historical UI review file was deleted 2026-05-26 | Important because backend/demo/static files can be missing. |
| U9 | Branding/logo assets | DONE | `frontend/public/brand/*`, `frontend/src/components/brand/AppLogo.tsx` | Commit `8788791` | Keep assets; not part of OCR logic. |
| U10 | Light/operator layout refactor | PARTIAL | `frontend/src/components/*.tsx`, `frontend/src/index.css` | Commit `0d9d204 refactor(ui): áp dụng Glassline design.md...` | Improves UI direction, but final current-tree lint/build not rerun in this report. |
| U11 | Frontend lint/build | PARTIAL | `frontend/` | Historical evidence: UI review said `npm run lint` and `npm run build` passed; review artifact file was deleted 2026-05-26 | Week 2 must rerun before UI code changes. |
| U12 | OCR filter/snippet/detail UI | NOT DONE | `frontend/src/components/FilterPanel.tsx`, OCR detail panel | NOT FOUND in W1; W2 UI brief owns it | Do not count as W1. |

### 3.5 LLM / Agent Engineer / Query Research

| # | Hạng mục | Trạng thái | File/Folder liên quan | Evidence | Ghi chú |
|---|----------|------------|----------------------|----------|--------|
| Q1 | Initial query seed artifact | DONE | `data/eval/queries.jsonl` | Commit `3518356 feat(llm): hoàn thành seed queries và contract W1`, `c51eb50`, `275b50f`, `d7a5ad4` | Current file has 60 queries after fixes; W2 commit later changed ground truth status. |
| Q2 | Query taxonomy diversity | DONE | `data/eval/queries.jsonl` | Current report inventory: visual 15, OCR 10, ASR 5, object 10, mixed 10, QA 5, temporal 5 | QA/temporal were added after review fix; review fix contract file deleted 2026-05-26, but artifacts remain. |
| Q3 | Query ground truth status | PARTIAL | `data/eval/queries.jsonl`, `data/eval/ground_truth_w2_verified.jsonl` | Current branch: 28 verified / 32 pending; `ground_truth_w2_verified.jsonl` added by W2 commit `9000a64` | W1 original deliverable was seed/pending; verified package is W2/current-branch work. |
| Q4 | Prompt template v1 | DONE | `docs/ContractForAI/LLMEngineer/phase1/W1/query_decomposition_prompt_v1.md` | Commit `d7a5ad4`, taxonomy update `13020bf` | Prototype only; no production `query_parser.py`. |
| Q5 | Prompt evaluation q001-q020 | DONE | `docs/ContractForAI/LLMEngineer/phase1/W1/prompt_engineering_log.md` | Prompt log: model `gemini-2.5-flash`, 20/20 completed, 16/20 pass, threshold `>=15/20` | Four OCR-focused cases need review with OCR-aware judge. |
| Q6 | Translation strategy + score caveat | DONE | `docs/ContractForAI/LLMEngineer/phase1/W1/translation_score_caveat_notes.md` | Commit `d7a5ad4`; file lists 20 manual VI→EN examples and Q&A/public-private caveats | W2 should preserve `ocr_keywords` Vietnamese/tên riêng. |
| Q7 | Production M08/M13 implementation | NOT DONE | `backend/search/query_parser.py`, `backend/agent/` | Task brief says W1 research only; no production file expected | W2 can add scoped translation utility only after contract. |

### 3.6 Explicit gaps after W1

| # | Hạng mục | Trạng thái | File/Folder liên quan | Evidence | Ghi chú |
|---|----------|------------|----------------------|----------|--------|
| G1 | OCR output | NOT DONE | `data/ocr/` | Current inventory: `data/ocr` NOT FOUND | W2 Multimedia must create OCR sample/full output. |
| G2 | OCR text index / BM25 | NOT DONE | `pipelines/build_text_index.py`, `backend/search/ocr_search.py` | NOT FOUND in W1 evidence | W2 Retrieval scope. |
| G3 | Hybrid vector+OCR search | NOT DONE | `backend/search/hybrid_search.py` | NOT FOUND in W1 evidence | Current W2 API dispatch is not proof OCR channel exists. |
| G4 | ASR transcript | NOT DONE | `data/asr/`, `pipelines/run_asr.py` | UNKNOWN / NOT FOUND | W3+ scope. |
| G5 | Object detection metadata | NOT DONE | object metadata outputs, `pipelines/run_objects.py` | UNKNOWN / NOT FOUND | W3+ scope. |
| G6 | Caption metadata | NOT DONE | caption outputs, `pipelines/run_caption.py` | UNKNOWN / NOT FOUND | Later scope. |
| G7 | Docker runtime | BLOCKED | Docker Desktop/service | Leader W1 evidence: `docker compose up --build -d` blocked | Must rerun when Docker daemon is available. |
| G8 | Official quality sign-off | PARTIAL | benchmark reports, human review packet, verified queries | Runtime report exists; p@5/p@10/MRR N/A in W1 reports; human CSV unlabeled | Do not call retrieval quality DONE yet. |

Tổng trạng thái Week 1: **PARTIAL**. Nền code và artifact chính đã đủ để bắt đầu Week 2, nhưng còn gates chưa đóng: Docker runtime, official quality metrics, OCR data, human review, và một số contract/status drift.

## 4. Những file đã tạo/sửa trong Week 1

### 4.1 File mới

| File | Mục đích | Có nên giữ ở Week 2? | Lưu ý |
|------|----------|----------------------|-------|
| `backend/app.py`, `backend/config.py` | FastAPI app bootstrap, config/env | Có | W2 chỉ mở rộng theo contract, không rewrite. |
| `backend/api/models.py`, `backend/api/routes.py` | API request/response models và endpoints W1 | Có | Current branch W2 đã sửa tiếp OCR dispatch; đọc diff trước khi sửa. |
| `backend/database/schema.sql`, `backend/database/connection.py`, `backend/database/models.py` | SQLite MVP schema/init | Có | Không đổi schema nếu chưa có contract. |
| `backend/search/engine.py`, `backend/search/provider.py` | Search abstraction, mock/FAISS fallback | Có | W2 Retrieval dùng tiếp cho hybrid/OCR; metadata length validation đã có. |
| `backend/services/*.py` | Tách service layer cho scope/query/submission/search log | Có | Giữ route mỏng, không nhồi lại logic vào route. |
| `scripts/init_db.py` | Import metadata/demo DB | Có | Dùng để import metadata trước API smoke. |
| `scripts/benchmark.py` | Benchmark API/runtime/query set | Có | W2 branch đã thêm `--use-ocr`; không dùng metric quality nếu verified query thiếu. |
| `scripts/validate_submission.py` | Validate generic CSV submission | Có | Không mở adapter mới nếu chưa có contract. |
| `scripts/smoke_api.py` | Smoke API health/search/scope/adapter/logging | Có | Good gate trước khi W2 code tiếp. |
| `pipelines/extract_frames.py` | M01 keyframe/thumbnail/audio/metadata extraction | Có | Không chạy `--force` lên artifact cũ nếu chưa approve. |
| `pipelines/run_openclip.py` | M02 OpenCLIP embedding pipeline | Có | Guard overwrite/version phải giữ. |
| `pipelines/build_index.py` | M07 FAISS index build | Có | Không overwrite v001; tạo version mới khi rebuild. |
| `frontend/` | React UI search grid, preview, query batch, branding | Có | W2 UI mở rộng OCR filter/snippet trên nền này. |
| `data/eval/queries.jsonl` | Query seed/eval set | Có | Current branch có W2 verified updates; không làm mất q001-q060. |
| `data/eval/sample_queries.jsonl` | 10 query mock benchmark W1 | Có | Chỉ dùng smoke/mock baseline. |
| `data/eval/reports/*.json`, `*.csv` | Benchmark report/human review packet | Có | Không ghi đè; tạo report mới theo timestamp. |
| `data/manifests/sample_manifest.csv` | Manifest sample_v001 | Có | Manifest là source of truth cho raw/clipped/sample scope. |
| `docs/ContractForAI/**/W1/*.md` | Contract/review/fix logs W1 | Có | Sau cleanup 2026-05-26, `docs/ContractForAI/**` không còn bị ignore; contract mới/cũ có thể được add/push bình thường. Ba file review/fix đã xóa không còn là current artifact. |

### 4.2 File đã sửa

| File | Thay đổi chính | Lý do sửa | Rủi ro ảnh hưởng Week 2 |
|------|----------------|-----------|--------------------------|
| `backend/api/routes.py` | Mock → service/search integration; W2 branch thêm OCR dispatch | API contract và W2 OCR filter | Conflict nếu UI/Retrieval cùng sửa trực tiếp route. |
| `backend/api/models.py` | Search/request/response models; W2 thêm fields OCR/query plan | Đồng bộ API contract | UI types phải sync theo. |
| `backend/services/search_log_service.py` | Search log best-effort, W2 fallback logging | Search audit không làm fail response | Nếu logging bị bỏ qua hoàn toàn sẽ mất audit trail. |
| `backend/search/engine.py` | Vector search, scope overfetch, metadata/index validation | Real FAISS baseline an toàn hơn | Không bypass validation khi đổi index. |
| `pipelines/extract_frames.py` | Audio/timestamp/SSIM/resume/error/force fixes | Đóng lỗi M01 review | Chạy lại có thể tạo artifact mới; cần version/approve. |
| `pipelines/run_openclip.py` | Artifact guard/version/run manifest | Tránh overwrite embedding metadata | Không dùng `--overwrite` tùy tiện. |
| `pipelines/build_index.py` | Artifact guard/version/manifest | Tránh overwrite FAISS index | Không rebuild v001 nếu chưa backup. |
| `frontend/src/*` | Search grid, fallback image, controlled search, layout/branding | UI MVP + review fixes | W2 OCR UI không làm mất query batch/search baseline. |
| `data/eval/queries.jsonl` | Seed queries, q051-q060, current W2 verified updates | LLM W1 + W2 benchmark package | Không mix W1 seed status với W2 verified status. |
| `docs/Evaluation/experiment_log.md` | W1 mock, M01, real retrieval, rebuild evidence | Trace benchmark/artifact | Phải append, không rewrite history. |
| `docs/Architecture/api_contract.md` | W1 implemented/planned status; W2 OCR fields in current branch | API truthfulness | Week 2 phải cập nhật cùng code nếu response đổi. |

## 5. Contract Week 1 đã tạo và trạng thái

| Contract | Scope | Approved? | Code đã implement theo contract chưa? | Lệch contract không? |
|----------|-------|-----------|--------------------------------------|----------------------|
| `docs/ContractForAI/Leader/phase1/W1/repo_docker_infra_contract.md` | Repo/Docker/registration | Có, theo header contract | PARTIAL | Docker runtime `up --build` BLOCKED; contract file hiện không còn bị ignore sau cleanup 2026-05-26. |
| `docs/ContractForAI/Leader/phase1/W1/fastapi_skeleton_contract.md` | FastAPI skeleton | Có | DONE | Không phát hiện drift chính; route đã được mở rộng sau W1. |
| `docs/ContractForAI/Leader/phase1/W1/database_schema_contract.md` | SQLite MVP schema | Có | DONE | Không đổi schema W2 nếu chưa có contract. |
| `docs/ContractForAI/Leader/phase1/W1/search_integration_contract.md` | Mock/real search provider | Có | PARTIAL → DONE sau Retrieval artifact | Real mode chỉ verify sau M02 artifact 2026-05-22. |
| `docs/ContractForAI/Leader/phase1/W1/benchmark_validate_contract.md` | Benchmark/validate scripts | Có | PARTIAL | Benchmark mock/real runtime có; quality metric chính thức chưa có. |
| `docs/ContractForAI/Leader/phase1/W1/leader_w1_code_review_contract.md` | Leader W1 audit/fix log | Review artifact | DONE | Ghi rõ residual gates; canonical audit artifact. |
| `docs/ContractForAI/MultimediaEngineer/phase1/W1/multimedia_w1_code_review_findings.md` | M01 code review | Review artifact | Findings đã xử lý bằng commit/code/log, nhưng file break-task fix đã xóa | CONTRACT DRIFT ban đầu: taskbrief/log overclaim; current evidence nên dựa vào commits `3f9b940`, `9589864`, `85e712d` và experiment log. |
| `docs/ContractForAI/MultimediaEngineer/break_task/w1_bugfix_contract.md` | M01 bugfix | Đã xóa 2026-05-26 | NOT FOUND in current tree | Không dùng file này làm current evidence nữa. |
| `docs/ContractForAI/RetrievalEngineer/phase1/W1/retrieval_w1_openclip_faiss_code_review_contract.md` | M02/M07/M09 review + fix | Approved 2026-05-22 | DONE cho code/artifact local; PARTIAL cho quality sign-off | Human review top-k và stronger-machine rerun vẫn gate riêng. |
| `docs/ContractForAI/UIEngineer/phase1/W1/ui_w1_search_grid_contract.md` | UI MVP contract | Có theo flow, status hiện là reviewed/chờ fix | PARTIAL | CONTRACT DRIFT: code fixes/layout đã có commit sau review nhưng contract chưa có final verification update. |
| `docs/ContractForAI/UIEngineer/phase1/W1/ui_w1_search_grid_code_review_findings.md` | UI code review | Đã xóa 2026-05-26 | NOT FOUND in current tree | Không dùng file này làm current evidence nữa; nếu cần kiểm chứng UI W1, rerun `npm run lint` / `npm run build` hoặc đọc commit `40d2682`, `0d9d204`. |
| `docs/ContractForAI/LLMEngineer/phase1/W1/llm_w1_research_queries_contract.md` | Query research contract | Ban đầu waiting; đã update implemented with required fixes | DONE | Đã fix status drift. |
| `docs/ContractForAI/LLMEngineer/phase1/W1/llm_w1_review_fix_contract.md` | Review fix for QA/temporal/prompt/translation | Đã xóa 2026-05-26 | NOT FOUND in current tree | Fix evidence hiện nằm ở `queries.jsonl`, `query_decomposition_prompt_v1.md`, `prompt_engineering_log.md`, `translation_score_caveat_notes.md` và commits `d7a5ad4`, `13020bf`. |
| `docs/ContractForAI/LLMEngineer/phase1/W1/query_decomposition_prompt_v1.md` | Prompt template | N/A | DONE | Prototype only, không production parser. |
| `docs/ContractForAI/LLMEngineer/phase1/W1/prompt_engineering_log.md` | Prompt test log | N/A | DONE | 20/20 completed, 16/20 pass; 4 OCR cases need review. |
| `docs/ContractForAI/LLMEngineer/phase1/W1/translation_score_caveat_notes.md` | Translation and score caveat | N/A | DONE | Primary hosted Gemini/OpenAI-style API; fallback dictionary/manual. |

## 6. Kết quả test / lint / build / benchmark

Report này không chạy lại full lint/build/benchmark. Bảng dưới là bằng chứng đã có trong contracts/logs/report files, cộng với inventory Git/data đọc trong lần tạo report.

| Command | Result | Evidence | Ghi chú |
|---------|--------|----------|--------|
| `.venv\Scripts\python.exe -m compileall backend scripts` | PASS | `leader_w1_code_review_contract.md` | Leader W1 mock-mode. |
| `.venv\Scripts\python.exe -m ruff check backend scripts` | PASS | `leader_w1_code_review_contract.md` | Leader W1 mock-mode. |
| `.venv\Scripts\python.exe scripts\smoke_api.py` | PASS | `leader_w1_code_review_contract.md`; retrieval contract | Mock mode ban đầu; later real mode `fallback_reason=none`. |
| `docker compose config` | PASS | `leader_w1_code_review_contract.md` | Config only. |
| `docker compose up --build -d` | BLOCKED | `leader_w1_code_review_contract.md`, section Docker/benchmark | Docker Desktop service stopped; không claim runtime pass. |
| `.venv\Scripts\python.exe -m compileall backend pipelines scripts` | PASS | `retrieval_w1_openclip_faiss_code_review_contract.md` | Sau fix retrieval/M01. |
| `.venv\Scripts\python.exe -m ruff check backend pipelines scripts` | PASS | `retrieval_w1_openclip_faiss_code_review_contract.md` | Sau fix whitespace/M01. |
| `pipelines\extract_frames.py --input data\raw\sample_v001_clipped ... --force` | PASS | `retrieval_w1_openclip_faiss_code_review_contract.md`; experiment log 2026-05-22 | 15 videos, 1,185 frames, 15 audio. |
| `pipelines\run_openclip.py --input data\frames --metadata-dir data\metadata --output data\embeddings\openclip --batch-size 4 --device cpu` | PASS | `data/embeddings/openclip/run_manifest.json` | 15 videos, 1,185 frames, shape `[1185,768]`, elapsed 997.3s. |
| `pipelines\build_index.py --embeddings data\embeddings\openclip\all_embeddings.npy --metadata data\embeddings\openclip\frame_metadata.json --version v001` | PASS | `data/indexes/openclip_sample_v001_v001_manifest.json` | FAISS `ntotal=1185`, `dim=768`, normalized true. |
| `scripts\benchmark.py --queries data\eval\queries.jsonl --api-url http://127.0.0.1:8010 --top-k 20 --output-dir data\eval\reports` | PASS runtime | `data/eval/reports/benchmark_report_20260522_161557.json`; experiment log | 50/50 queries returned 20 results, avg 74ms; p@k/MRR N/A. |
| `npm run lint` | PASS historical / cần rerun nếu tiếp tục UI W2 | Historical UI review artifact đã bị xóa 2026-05-26; commits `40d2682`, `0d9d204` ghi fix UI | Week 2 nên rerun trong current tree trước khi code tiếp. |
| `npm run build` | PASS historical / cần rerun nếu tiếp tục UI W2 | Historical UI review artifact đã bị xóa 2026-05-26; current report không rerun build | Week 2 nên rerun; sandbox Windows từng có `EPERM` native dep issue. |
| Gemini API prompt run q001-q020 | PASS threshold | `prompt_engineering_log.md` | 20/20 completed, 16/20 pass, threshold ≥15/20. |

CHƯA CÓ BẰNG CHỨNG TEST mới trong lần tạo report này — Week 2 phải chạy lại smoke/lint/build phù hợp trước khi code tiếp, nhất là nếu đang sửa API/UI/OCR.

## 7. Data / model / index / artifact đã tạo hoặc bị ảnh hưởng

| Artifact | Đường dẫn | Được tạo mới hay dùng lại? | Có bị overwrite không? | Rủi ro |
|----------|-----------|----------------------------|------------------------|--------|
| Raw data sample | `data/raw/sample_v001/` | Dùng lại W1 local artifact | UNKNOWN / NOT FOUND từ Git vì ignored; inventory hiện có 15 files, 1,799.53 MB | `data/raw/` phải read-only; license/source cần audit nếu dùng ngoài sample. |
| Clipped sample raw | `data/raw/sample_v001_clipped/` | Tạo để rebuild theo manifest duration | Không đụng raw gốc theo contract | Cần giữ phân biệt với raw chính, không coi là BTC data. |
| Extracted frames | `data/frames/` | Tạo W1/M01, rebuild local | Có thể đã rebuild bằng `--force` trong evidence 2026-05-22 | 1,185 files; không xóa nếu Retrieval index đang trỏ vào metadata này. |
| Thumbnails | `data/thumbnails/` | Tạo W1/M01 | Có thể đã rebuild cùng frames | UI phụ thuộc path; không đổi naming tùy tiện. |
| Audio | `data/audio/` | Tạo W1/M01 | Có thể đã rebuild | 15 files; ASR W3 phụ thuộc audio tồn tại. |
| Frame metadata | `data/metadata/` | Tạo W1/M01 | Có thể đã rebuild | 15 JSON; source cho DB import, OCR, embedding. |
| OpenCLIP embeddings | `data/embeddings/openclip/` | Tạo W1/M02 | Current run wrote `all_embeddings.npy` and per-video `.npy`; guard now exists | Không overwrite combined metadata/index pair riêng lẻ. |
| FAISS index | `data/indexes/openclip_sample_v001_v001.faiss` | Tạo W1/M07 | v001 exists; do not overwrite | Nếu rebuild, tạo v002 hoặc approve `--overwrite`. |
| Benchmark reports | `data/eval/reports/benchmark_report_20260518_194524.json`, `benchmark_report_20260522_161557.json` | Tạo W1 evidence | Không nên overwrite | Append report mới theo timestamp. |
| Human review packet | `data/eval/reports/human_review_top10_20260522.csv` | Tạo W1/Retrieval verification | Không overwrite | Chưa có human labels; không dùng làm quality pass. |
| Query seed | `data/eval/queries.jsonl` | Tạo/sửa W1, tiếp tục sửa W2 | Current file có W2 verified updates | Không xóa q051-q060; không đổi `ground_truth_status` nếu không có evidence. |
| W2 ground truth package | `data/eval/ground_truth_w2_verified.jsonl`, `data/eval/annotation_notes_w2.md` | Tạo ở W2 commit `9000a64` | N/A | Không tính là W1 original evidence. |
| OCR output | `data/ocr/` | UNKNOWN / NOT FOUND | Không có | W2 Multimedia phải tạo; Retrieval/Leader/UI không claim OCR nếu thiếu. |
| ASR transcript | UNKNOWN / NOT FOUND | NOT DONE | Không có | W3+ scope. |
| Object metadata | UNKNOWN / NOT FOUND | NOT DONE | Không có | W3+ scope. |
| Caption metadata | UNKNOWN / NOT FOUND | NOT DONE | Không có | W5+ hoặc later scope. |
| Qdrant/Postgres index | UNKNOWN / NOT FOUND | NOT DONE | Không có | W1 uses SQLite + FAISS MVP. |

Week 1 không phát hiện thay đổi OCR/ASR/object/caption artifacts. Week 1 có thay đổi data/index/artifact lớn ở raw/clipped sample, frames, thumbnails, audio, metadata, OpenCLIP embeddings và FAISS index.

## 8. Các quyết định kỹ thuật đã chốt ở Week 1

| Quyết định | Lý do | File/Contract chứng minh | Week 2 cần tuân thủ thế nào |
|-----------|------|--------------------------|-----------------------------|
| Contract-first, không code trước approve | VibeCode yêu cầu kiểm soát scope/risk | `docs/VibeCode.md`, all W1 contracts | Tạo contract W2 trước khi code; report này không phải contract W2. |
| Raw data read-only | Bảo toàn data gốc/precompute | `docs/VibeCode.md`, `docs/Architecture/architecture_overview.md` | Không sửa/xóa `data/raw/`; dùng clipped/derived folder nếu cần. |
| SQLite + FAISS là MVP W1 | Chạy được local trước production stack | Leader/Retrieval contracts, `TechStack.md` | W2 OCR FTS có thể dùng SQLite FTS5; không tự chuyển Qdrant/Postgres nếu chưa có contract. |
| Search/submit phải tôn trọng `scope_id` / `video_ids` | Tránh trả ngoài scope thi | `api_contract.md`, Leader W1 contract | Mọi channel W2 OCR/hybrid đều phải filter scope/video. |
| API response dùng envelope `success/data/message/meta` | UI/Agent thống nhất contract | `docs/Architecture/api_contract.md`, `backend/api/models.py` | Không đổi response shape nếu chưa update docs/types. |
| W1 query batch chỉ hỗ trợ CSV/JSON/JSONL; XLSX planned | Tránh overclaim adapter | `api_contract.md`, Leader W1 fix log | W2 không tự claim XLSX nếu chưa implement/test. |
| W1 submission adapter chỉ `generic_csv` | Format BTC 2026 chưa chốt | `submission_service.py`, `api_contract.md` | Không hard-code Codabench/2025. |
| OpenCLIP model: `ViT-L-14`, pretrained `laion2b_s32b_b82k` | Approved stack and W1 baseline | `TechStack.md`, `run_manifest.json` | Nếu đổi model, tạo contract + benchmark ablation. |
| FAISS index versioning/overwrite guard | Tránh phá baseline index | Retrieval contract, `build_index.py` | Rebuild tạo version mới; không overwrite v001 tùy tiện. |
| Không tính p@k/MRR với query `pending_annotation` | Metric quality cần ground truth | `evaluation_protocol.md`, experiment log | W2 chỉ claim quality khi có đủ verified query. |
| UI phải graceful fallback khi ảnh/OCR missing | Demo và OCR W2 có thể thiếu artifact | UI review + W2 UI brief | Render `ocr: []`, missing thumbnail bằng empty/fallback state. |
| W2 query split: `query_en`/variants cho vector, `query_vi`/`ocr_keywords` cho OCR | Không encode raw Vietnamese vào OpenCLIP khi có dịch | W2 briefs/dependency map/current API contract | Retrieval/Leader/LLM phải giữ rule này trong hybrid. |

## 9. Các vấn đề còn tồn tại sau Week 1

### 9.1 Bug thật sự

| Bug | Mức độ | Evidence | Hướng xử lý đề xuất |
|-----|--------|----------|---------------------|
| Docker runtime chưa verify | High | Leader contract: `docker compose up --build -d` blocked do Docker service stopped | Week 2 chạy lại khi Docker Desktop/daemon hoạt động; không claim Docker pass trước đó. |
| Contract artifacts từng bị ignore | Resolved 2026-05-26 | `.gitignore` đã bỏ rule `docs/ContractForAI/**`; `git check-ignore` trả `NOT_IGNORED` cho Leader W1 contract | Từ Week 2, contract là artifact push bình thường; kiểm tra `git status --short` để add đúng file. |
| UI contract/status chưa đồng bộ với các commit fix sau review | Medium | `ui_w1_search_grid_contract.md` vẫn ghi chờ fix P1/P2; commits `40d2682`, `0d9d204` đã sửa code | Append final fix/verification log hoặc tạo W2 contract kế thừa rõ trạng thái. |
| Human top-k review chưa hoàn tất | Medium | `human_review_top10_20260522.csv` exists but contract says reviewer labels still required | Người thật label pass/partial/fail trước khi dùng làm quality sign-off. |

### 9.2 Việc chưa hoàn thành

| Việc còn thiếu | Vì sao thiếu | Có chặn Week 2 không? | Gợi ý xử lý |
|----------------|-------------|------------------------|-------------|
| `data/ocr/*.json` | OCR là W2/M03 scope | Có, chặn Retrieval OCR FTS và UI OCR evidence | Multimedia giao OCR sample trong 24h đầu W2. |
| OCR FTS/BM25 index | Cần OCR JSON sample trước | Có, chặn hybrid v0 | Retrieval tạo `pipelines/build_text_index.py` sau khi có sample. |
| `/api/frame/{frame_id}` OCR detail thật | Cần DB OCR rows | Có với Leader/UI W2 | Leader giữ fallback `ocr: []` + warning. |
| Official quality metrics p@5/p@10/MRR | W1 ground truth chưa đủ/human review chưa xong | Không chặn smoke W2, có chặn quality claim | Chỉ claim quality khi đủ verified query và report. |
| ASR/object/caption | W3+ scope | Không chặn OCR W2 | Không tự scope creep vào W2. |
| Production M08 parser/agent | W1 chỉ prompt prototype | Không chặn W2 if translation utility scoped | LLM W2 chỉ làm VI→EN/keywords handoff. |

### 9.3 Rủi ro kỹ thuật

| Rủi ro | Nguyên nhân | Ảnh hưởng nếu Week 2 bỏ qua | Cách phòng tránh |
|-------|-------------|-----------------------------|------------------|
| CONTRACT DRIFT giữa docs/code | Nhiều branch W1/W2 sửa xen kẽ; một số review/fix contract đã bị xóa theo cleanup | AI Week 2 code theo trạng thái cũ/sai | Đọc report + current diff + contract before code; update contract/status cùng PR. |
| Artifact drift index/metadata | Frames/metadata/embeddings/index là cặp phụ thuộc nhau | Search trả sai frame/video nếu lệch mapping | Không rebuild một phần; validate `len(metadata)==index.ntotal`. |
| Overclaim OCR/hybrid | API W2 có dispatch/fallback, nhưng `data/ocr` chưa tồn tại | UI/benchmark tưởng OCR chạy thật | Chỉ coi OCR chạy nếu `meta.models_used` có OCR channel và không warning fallback. |
| Schema drift | W2 có nhiều role cùng cần OCR fields | DB/API/UI mismatch | Leader chốt OCR schema trước; Retrieval/UI không tự chế field khác. |
| Benchmark sai nghĩa | Query verified status đang có W2 updates; W1 report dễ lẫn | Metric bị dùng để quyết định sai | Tách smoke/runtime, subjective, quality metric verified. |

## 10. Dependency giữa Week 1 và Week 2

| Dependency | Trạng thái hiện tại | Week 2 được phép làm gì? | Week 2 không được làm gì? |
|------------|--------------------|--------------------------|---------------------------|
| W1 frames/thumbnails/metadata | DONE local: 1,185 frames, 1,185 thumbs, 15 metadata | Dùng làm input OCR/sample UI | Không xóa/rebuild bằng `--force` nếu chưa approve. |
| W1 OpenCLIP embeddings/FAISS | DONE local: 1,185 vectors, FAISS v001 | Dùng vector baseline, compare hybrid | Không overwrite v001 hoặc `frame_metadata.json`. |
| W1 backend API skeleton | DONE, W2 branch đã sửa OCR dispatch | Mở rộng theo contract OCR | Không đổi envelope/schema tùy tiện. |
| W1 UI grid | PARTIAL nhưng usable | Thêm OCR toggle/snippet/detail giữ fallback | Không rewrite toàn UI hoặc xóa query batch. |
| W1 query seed/prompt | DONE research/prototype | Dùng query set và translation strategy cho W2 | Không gọi prompt prototype là production M08 parser. |
| W1 benchmark reports | DONE runtime evidence | Dùng baseline/log để so W2 smoke/hybrid | Không dùng p@k N/A làm quality pass/fail. |
| W2 ground truth current branch | PARTIAL current branch: 28 verified | Dùng cho quality benchmark nếu verified đủ và đúng scope | Không gán ngược là W1 completed. |
| OCR artifacts | NOT FOUND | Multimedia tạo sample/full OCR mới | Không giả lập OCR bằng empty result rồi claim DONE. |

Nhấn mạnh bắt buộc cho Week 2:

- Không sửa schema nếu chưa có contract.
- Không xóa data/index/artifact cũ.
- Không tự ý cài package/model mới.
- Không code vượt scope Week 2.
- Không viết lại phần Week 1 đã xong nếu không có bug thật sự.
- Không rebuild index khi chưa có approve/version.

## 11. Hướng dẫn cho AI/Developer bắt đầu Week 2

1. Đọc report này.
2. Đọc lại `docs/VibeCode.md` và các tài liệu nó trỏ tới.
3. Đọc Week 2 task brief đúng role.
4. Đối chiếu với các phần DONE/PARTIAL/BLOCKED của Week 1.
5. Chỉ tạo contract Week 2 sau khi hiểu dependency và tuân thủ VibeCode.
6. Không code ngay.
7. Nếu phát hiện mismatch giữa Week 1 report và codebase, dừng lại và báo user. Chỉ ra lỗi.

Checklist bắt đầu thực tế:

1. Chạy `git status --short` và xem untracked/ignored trước khi sửa.
2. Đọc `docs/TaskBrief/phase1_w2_dependency_map.md`.
3. Nếu làm OCR: kiểm tra `data/frames`, `data/metadata`, rồi tạo OCR sample không overwrite.
4. Nếu làm Retrieval: chờ OCR sample, sau đó build text index versioned.
5. Nếu làm Leader/API: giữ fallback warning rõ khi OCR/search channel chưa sẵn.
6. Nếu làm UI: mock-first OCR evidence nhưng giữ type khớp API contract.
7. Nếu làm benchmark: tách smoke/runtime report khỏi quality metrics.

## 12. Final Summary cho AI Week 2

Week 1 đã dựng được nền V-MARS Phase 1: backend FastAPI/SQLite/API scaffold, M01 keyframe/audio/metadata, OpenCLIP embeddings, FAISS v001, UI search grid, và query/prompt research.
Artifact local hiện có 15 video sample, 1,185 frames/thumbnails, 1,185 OpenCLIP vectors và FAISS index `openclip_sample_v001_v001.faiss`.
Phần còn thiếu lớn nhất là OCR output: `data/ocr/` chưa tồn tại, nên W2 chưa được claim OCR/hybrid thật nếu chưa tạo/import OCR data.
Week 2 nên bắt đầu bằng contract OCR schema/handoff, rồi Multimedia giao OCR sample, Retrieval build FTS/OCR search, Leader nối API/benchmark, UI render evidence.
Tuyệt đối không phá raw data, frame metadata, embeddings, FAISS index, API envelope, query seed và query batch workflow.
Rủi ro lớn nhất là overclaim: API có thể trả hybrid/query plan nhưng OCR channel chưa thật sự chạy nếu không có `models_used`/evidence và không có OCR artifact.
Docker runtime và human quality review vẫn chưa đóng, nên chỉ nói Week 1 **PARTIAL**, không nói toàn dự án W1 DONE tuyệt đối.
