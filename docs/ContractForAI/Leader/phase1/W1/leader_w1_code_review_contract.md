# CONTRACT REVIEW - Leader / System Architect W1

> Vai trò được review: Leader / System Architect  
> Phase: 1 - Foundation | Tuần: W1  
> Ngày review: 2026-05-18 +07:00  
> Góc nhìn review: Senior AI Engineer + Tech Lead + Code Reviewer  
> Quy tắc scope: chỉ review code do Leader sở hữu, tương ứng với `docs/TaskBrief/Leader/phase1/w1.md`. Không chấm lỗi triển khai source code của Multimedia/Retrieval/UI/LLM như lỗi của Leader.  
> Trạng thái nguồn đọc: local working tree trên branch `feature/W1-leader-infra-setup`; không giả định các thay đổi này đã được push.

---

## 1. Executive Summary

Code Leader W1 hiện tại đã tạo được nền backend khả dụng cho AI Challenge TP.HCM 2026, đặc biệt ở phần FastAPI skeleton, schema SQLite MVP, mock search, query batch và submission workflow cơ bản.

Kết luận hiện tại sau P0/P1: **PASS ở mức W1 mock-mode foundation - có thể đi tiếp sang W2, nhưng chưa claim production-ready hoặc real retrieval-ready.**

Các phần đã có:

- FastAPI app bootstrap, CORS, static mount và các route API W1.
- SQLite schema đã bám `docs/Architecture/database_schema.md` **v1.1**.
- Có các bảng hỗ trợ competition workflow: `dataset_releases`, `data_scopes`, `query_batches`, `query_items`, `submission_log`.
- Có abstraction search với mock fallback và skeleton FAISS/OpenCLIP.
- `/api/search` đã xử lý `filters.scope_id` và `filters.video_ids`.
- `/api/search` đã persist `search_logs` qua `SearchLogService`.
- Query batch import, query selection, submission export và submission validate không còn là placeholder thuần túy.
- Query batch/export/validate đã reject rõ format/adapter chưa hỗ trợ trong W1.
- Logic nặng đã được tách sang service layer: `scope_service`, `query_batch_service`, `submission_service`, `search_log_service`.
- `scripts/init_db.py --demo` tạo được review DB gồm 5 videos, 50 frames, 1 dataset release và 1 data scope.
- `compileall`, `ruff check backend scripts`, dependency import smoke và FastAPI TestClient smoke đều pass trong môi trường local hiện tại.

Các gate chính còn lại trước khi được gọi là W1 DONE:

- Real retrieval vẫn chưa verify vì thiếu FAISS index và `frame_metadata.json`.
- `docker compose config` đã pass, nhưng chưa chạy `docker compose up --build`.
- `backend/api/routes.py` đã mỏng hơn, nhưng vẫn 265 dòng; theo quyết định ngày 2026-05-18, tạm defer split route đến sau khi W2 hoàn thiện.
- Contract artifacts vẫn bị `.gitignore` ignore qua `docs/ContractForAI/`; cần chốt policy commit/push.
- Benchmark mock evidence và `experiment_log.md` vẫn cần cập nhật trước khi chốt W1 DONE.

Nhãn trạng thái đề xuất: **Leader W1 mock-mode foundation verified; real retrieval and Docker runtime still gated.**

---

## 2. File Đã Review

| File / Thư mục | Vai trò | Trạng thái đọc |
|---|---|---|
| `docs/VibeCode.md` | Quy tắc dự án và workflow kỳ vọng | Đã đọc |
| `docs/TaskBrief/Leader/phase1/w1.md` | Nguồn sự thật cho scope Leader W1 | Đã đọc |
| `docs/TaskBrief/*/phase1/w1.md` | Taskbrief các role khác để hiểu dependency, không chấm source code của họ | Đã đọc |
| `docs/ContractForAI/Leader/phase1/W1/*.md` | Contract Leader W1 C1/C2/C3/C5/C6 và review artifact | Đã đọc |
| `docs/Architecture/database_schema.md` | Nguồn schema v1.1 | Đã đọc |
| `docs/Architecture/api_contract.md` | API contract | Đã đọc |
| `docs/Data/query_batch_workflow.md` | Ngữ cảnh query batch/submission workflow | Đã đọc |
| `docs/Evaluation/evaluation_protocol.md` | Ngữ cảnh benchmark/validation | Đã đọc |
| `docs/Competition/*.md` | Ngữ cảnh registration/submission strategy | Đã đọc |
| `backend/app.py` | FastAPI app bootstrap | Đã đọc |
| `backend/config.py` | Runtime settings | Đã đọc |
| `backend/api/models.py` | Pydantic API models | Đã đọc |
| `backend/api/routes.py` | API route implementation thuộc scope Leader | Đã đọc |
| `backend/database/schema.sql` | SQLite DDL, schema v1.1 | Đã đọc |
| `backend/database/connection.py` | DB connection/init helper | Đã đọc |
| `backend/database/models.py` | DB record models | Đã đọc |
| `backend/search/engine.py` | Mock/vector search engines | Đã đọc |
| `backend/search/provider.py` | Search provider và fallback mode | Đã đọc |
| `scripts/init_db.py` | DB init/demo/metadata import | Đã đọc |
| `scripts/benchmark.py` | Benchmark skeleton | Đã đọc |
| `scripts/validate_submission.py` | Submission validator | Đã đọc |
| `.env.example`, `requirements.txt`, `Dockerfile`, `docker-compose.yml`, `.gitignore` | Infra/config | Đã đọc |
| `data/eval/queries.jsonl`, `data/eval/sample_queries.jsonl` | Seed/query sample cho evaluation | Đã đọc |

File chưa đọc trong scope product-code Leader W1: **không phát hiện**.

Không review sâu:

- `.agent/**`: tooling/template agent local, không phải product code Leader W1.
- `.github/workflows/ci.yml`: đã phát hiện nhưng chưa review sâu vì không phải đường code chính của Leader W1 trong contract này.
- External URL/repo được nhắc trong docs: không browse trong review local này.

---

## 3. Review Bám TaskBrief W1

| Task | Deliverable kỳ vọng | Trạng thái local hiện tại | Kết luận | Điểm |
|---|---|---|---|---:|
| 1.1 Repo & Infrastructure | Repo structure, env, requirements, Docker, gitignore | Cấu trúc và file chính đã có; dependency runtime đã sync; Docker config pass; policy `docs/ContractForAI/` vẫn cần chốt | Partial | 8/10 |
| 1.1A Registration Owner + Checklist | Checklist đăng ký có owner, backup, deadline | Docs có, nhưng review này không xác minh trạng thái đăng ký bên ngoài repo | Partial | 7/10 |
| 1.2 Docker Environment | `docker-compose up --build` chạy được, Swagger truy cập được | `docker compose config` pass với optional `.env`; chưa chạy `up --build` | Partial verification | 7/10 |
| 1.3 FastAPI Backend Skeleton | Health/search/frame/query-batch/submission endpoints | Có 10 route `/api`; response envelope có; scope filter, service layer, search log và smoke test pass | Pass | 9/10 |
| 1.4 Database Schema | SQLite MVP + metadata insert | Schema v1.1 đã có; demo init chạy; metadata import tạo default `all` scope đúng danh sách video | Pass | 9/10 |
| 1.5 Integration & Support | Search API, thumbnails, benchmark, validator, sample manifest support | Mock search + TestClient smoke pass; benchmark/validate có; sample manifest và real retrieval artifact vẫn chưa có | Partial | 7/10 |

Điểm taskbrief Leader W1 sau P0/P1: **47/60**.

---

## 4. Review ContractForAI

| Contract | Module | Yêu cầu chính | Trạng thái local hiện tại | Kết luận | Điểm |
|---|---|---|---|---|---:|
| C1 Repo/Docker/Infra | Infra | Repo layout, env, requirements, Docker | File chính đã có; dependency local sync đủ cho smoke; Docker config pass; `up --build` chưa chạy | Partial | 8/10 |
| C2 FastAPI Skeleton | API | App, CORS, static mount, route skeleton, response envelope | API routes đăng ký đúng; service layer đã tách phần nặng; route vẫn 265 dòng | Pass có residual cleanup | 9/10 |
| C3 Database Schema | DB | Schema v1.1, hỗ trợ 13 module, init script | `schema.sql` trỏ v1.1; demo DB chạy; API ghi `search_logs`; metadata import tạo scope `all` đúng video IDs | Pass | 9/10 |
| C5 Search Integration | Search | Mock fallback, vector skeleton, API gọi engine | Mock fallback chạy; scope filter có; FAISS/OpenCLIP real mode chưa verify | Partial | 6/10 |
| C6 Benchmark/Validate | Eval/submission | Benchmark report, validator, sample query support | Script có; ruff/compile/TestClient smoke pass; adapter unsupported bị reject rõ; experiment log chưa cập nhật | Partial | 7/10 |
| API contract | Online/API layer | Search/query/submission/video/agent contracts | W1 subset đã có; video preview và agent endpoint là planned/future, chưa implement | Partial | 6/10 |

Điểm contract tổng sau P0/P1: **45/60**.

---

## 5. Verification Evidence

| Check | Command / bằng chứng | Kết quả |
|---|---|---|
| Python syntax compile | `.venv\Scripts\python.exe -m compileall backend scripts` | Pass |
| Lint | `.venv\Scripts\python.exe -m ruff check backend scripts` | Pass |
| Import dependency core | `import fastapi, httpx, numpy, PIL, faiss` | Pass |
| Import dependency retrieval | `IR_DATASETS_HOME=data\ir_datasets_smoke; import open_clip, scenedetect, ranx` | Pass |
| Demo DB init | `scripts\init_db.py --db-path data\vmars_contract_review.db --demo` | Pass: 5 videos, 50 frames, 1 release, 1 scope |
| API route registration | import `backend.app:app` và liệt kê route | Pass: 10 route `/api` |
| FastAPI TestClient smoke | `.venv\Scripts\python.exe scripts\smoke_api.py` | Pass: `/api/health`, `/api/search`, unknown `scope_id` |
| Search provider mode | `init_search_engine()` | Pass ở mock mode |
| Artifact real retrieval | fallback reason từ provider | Thiếu `data\indexes\openclip_sample_v001_v001.faiss` và `data\embeddings\openclip\frame_metadata.json` |
| Docker | Không chạy trong review này | Chưa verify |
| FastAPI TestClient | Chạy qua `scripts/smoke_api.py` | Pass |

---

## 6. Findings Và Đề Xuất Sửa

### Critical

#### CR-01 - Môi trường local cho API smoke đã reproducible, real retrieval còn gated

| Trường | Chi tiết |
|---|---|
| File | `requirements.txt`, `.venv` hiện tại |
| Bằng chứng | Trước fix, `.venv` fail khi import `httpx` và `faiss`. Sau approve P0, đã cài và verify `httpx`, `faiss-cpu`, `open-clip-torch`, `scenedetect`, `ranx`. |
| Ảnh hưởng | Gate FastAPI TestClient đã mở. Real vector retrieval vẫn chưa chứng minh được vì thiếu FAISS index và frame metadata artifacts. |
| Trạng thái | **Fixed for W1 mock-mode** |
| Verification | Import smoke pass; TestClient smoke pass; real retrieval artifact thiếu được ghi rõ. |
| Còn lại | Chờ FAISS index và `frame_metadata.json` để verify real retrieval. |
| Approval | Đã approve Group Leader-Fix-P0; dependency sync và smoke script đã thực hiện. |

#### CR-02 - `/api/search` đã persist `search_logs`

| Trường | Chi tiết |
|---|---|
| File | `backend/api/routes.py`, `backend/database/schema.sql`, `docs/Architecture/database_schema.md` |
| Bằng chứng | Sau P1, `/api/search` gọi `SearchLogService.log_search(...)`; smoke test xác nhận search thành công tạo 1 row trong `search_logs`. |
| Ảnh hưởng | Audit trail W1 đã có cho search mock-mode. |
| Trạng thái | **Fixed / Verified** |
| Còn lại | P2 đã sửa logging thành best-effort; nếu DB logging lỗi, search response vẫn tiếp tục. |
| Approval | Đã approve Group Leader-Fix-P1 và đã thực hiện. |

---

### High

#### H-01 - `backend/api/routes.py` vi phạm separation-of-concerns

| Trường | Chi tiết |
|---|---|
| File | `backend/api/routes.py` |
| Bằng chứng | Sau P1, đã có `backend/services/scope_service.py`, `query_batch_service.py`, `submission_service.py`, `search_log_service.py`; route handler gọi service thay vì tự ôm workflow lớn. |
| Ảnh hưởng | Merge risk và coupling đã giảm đáng kể. |
| Trạng thái | **Fixed for W1 / Residual cleanup** |
| Còn lại | `routes.py` vẫn 265 dòng; nếu áp rule line-count nghiêm thì xử lý tiếp ở P2. |
| Approval | Đã approve Group Leader-Fix-P1 và đã thực hiện. |

#### H-02 - Query batch/export/validate hỗ trợ adapter hẹp hơn docs đang mô tả

| Trường | Chi tiết |
|---|---|
| File | `backend/api/routes.py`, `scripts/validate_submission.py`, `docs/Data/query_batch_workflow.md`, `docs/Architecture/api_contract.md` |
| Bằng chứng | Sau P1, query batch reject `source_type=xlsx`; submission export/validate reject adapter khác `generic_csv`; smoke test xác nhận các nhánh reject. |
| Ảnh hưởng | W1 không còn tạo ảo giác rằng XLSX/adapter ngoài `generic_csv` đã sẵn sàng. |
| Trạng thái | **Fixed for W1** |
| Còn lại | Nếu W2 cần XLSX hoặc adapter thi đấu thật, mở contract riêng thay vì overclaim W1. |
| Approval | Đã approve Group Leader-Fix-P1 và đã thực hiện. |

#### H-03 - Metadata import/default scope vẫn có thể lỗi ngoài demo mode

| Trường | Chi tiết |
|---|---|
| File | `scripts/init_db.py`, `backend/api/routes.py`, `backend/database/schema.sql` |
| Bằng chứng | Sau P1, metadata import đọc JSON bằng `utf-8-sig`, gom `loaded_video_ids`, và upsert `data_scopes.scope_id='all'` với danh sách video đã import. Smoke xác nhận `all -> ["vid_meta_001"]`. |
| Ảnh hưởng | Default scope không còn là `[]` khi import metadata thật. |
| Trạng thái | **Fixed / Verified** |
| Còn lại | Nếu metadata nhiều release, cần chính sách scope theo release ở W2. |
| Approval | Đã approve Group Leader-Fix-P1 và đã thực hiện. |

#### H-04 - Scoped vector search có thể bỏ sót kết quả hợp lệ

| Trường | Chi tiết |
|---|---|
| File | `backend/search/engine.py` |
| Bằng chứng | Sau P1, `VectorSearchEngine.search_by_text()` dùng `search_k = min(self.index.ntotal, top_k * 50)` khi có `video_ids`. |
| Ảnh hưởng | Giảm rủi ro miss kết quả scoped trong FAISS MVP. |
| Trạng thái | **Fixed at W1 mitigation level** |
| Còn lại | Chưa verify bằng index thật; W2 nên cân nhắc payload filtering/per-scope index nếu corpus lớn. |
| Approval | Đã approve Group Leader-Fix-P1 và đã thực hiện. |

#### H-05 - Docker clean setup đã pass config, chưa pass runtime up-build

| Trường | Chi tiết |
|---|---|
| File | `docker-compose.yml`, `.env.example`, `docs/Deployment/setup.md` |
| Bằng chứng | Sau P1, `docker-compose.yml` dùng `env_file` với `.env required: false` và `.env.example required: false`; `docker compose config` pass. |
| Ảnh hưởng | Fresh-clone config không còn hard-fail chỉ vì thiếu `.env`. |
| Trạng thái | **Partially fixed / Config verified** |
| Còn lại | Chưa chạy `docker compose up --build`, nên chưa chứng minh container start và Swagger reachable. |
| Approval | Compose config đã được sửa trong P1; runtime up-build cần verify riêng. |

---

### Medium

#### M-01 - Contract artifact có thể đang bị ignore bởi git policy

| Trường | Chi tiết |
|---|---|
| File | `.gitignore`, `docs/ContractForAI/**` |
| Bằng chứng | Workflow dự án đang xem contract là deliverable, nhưng `.gitignore` có thể loại `docs/ContractForAI/`. |
| Ảnh hưởng | Review artifact có thể chỉ nằm local, không xuất hiện trong PR nếu không force-add hoặc đổi policy. |
| Đề xuất sửa | Chốt policy: nếu contract là deliverable, bỏ ignore cho `docs/ContractForAI/`; nếu internal-only, chuyển sang path internal ignored và không nhắc như PR artifact. |
| Acceptance criteria | `git status --ignored docs/ContractForAI` khớp với policy dự án. |
| Approval | Cần approve vì thay đổi repo hygiene policy. |

#### M-02 - Python version config lệch runtime dự án

| Trường | Chi tiết |
|---|---|
| File | `pyproject.toml`, `pyrightconfig.json`, docs setup |
| Bằng chứng | Tool config dùng Python 3.14 trong khi runtime/Docker đang là Python 3.11. |
| Ảnh hưởng | Type/lint assumption có thể lệch so với runtime thật. |
| Đề xuất sửa | Đồng bộ pyright/pyrefly config về Python 3.11, trừ khi team chủ động target 3.14. |
| Acceptance criteria | Tooling config và Docker/runtime docs cùng một Python target. |
| Approval | Cần approve. |

#### M-03 - API contract có endpoint tương lai chưa implement trong W1

| Trường | Chi tiết |
|---|---|
| File | `docs/Architecture/api_contract.md`, `backend/api/routes.py` |
| Bằng chứng | API contract có video preview và agent mode nằm ngoài route list W1 hiện tại. |
| Ảnh hưởng | Stakeholder có thể nhầm giữa planned contract và current implementation. |
| Đề xuất sửa | Gắn nhãn rõ endpoint future là W2/W3 hoặc thêm stub `501 Not Implemented` với status rõ. |
| Acceptance criteria | Docs phân biệt rõ endpoint đã implement W1 và endpoint planned. |
| Approval | Docs-only có thể approve riêng. |

#### M-04 - Benchmark evidence chưa được ghi như một W1 experiment

| Trường | Chi tiết |
|---|---|
| File | `scripts/benchmark.py`, `docs/Evaluation/experiment_log.md`, `data/eval/reports/` |
| Bằng chứng | Benchmark script có, nhưng chưa có experiment entry rõ ràng gắn với trạng thái code hiện tại. |
| Ảnh hưởng | Khó reproduce tiến độ và khó so sánh khi W2 có retrieval thật. |
| Đề xuất sửa | Chạy benchmark mock mode, ghi JSON report, thêm dòng experiment log với nhãn `mock/no ground truth`. |
| Acceptance criteria | Experiment log có command, ghi chú local status, report path và limitation. |
| Approval | Có thể làm sau gate environment. |

---

### Low

#### L-01 - `table_count()` dùng dynamic SQL table name

| Trường | Chi tiết |
|---|---|
| File | `backend/database/connection.py` |
| Ảnh hưởng | Rủi ro thấp vì là helper nội bộ, nhưng chưa sạch bằng whitelist. |
| Đề xuất sửa | Thêm whitelist tên bảng được phép. |

#### L-02 - Submission validation warnings chưa hoàn toàn có cấu trúc

| Trường | Chi tiết |
|---|---|
| File | `scripts/validate_submission.py`, `backend/api/routes.py` |
| Ảnh hưởng | UI/agent client có thể phải parse string tự do. |
| Đề xuất sửa | Chuẩn hóa warnings/errors thành object `{code, message, row, query_id}`. |

---

## 7. Nhóm Sửa Đề Xuất

### Group Leader-Fix-P0 - Verification và runtime truth

Status: **Done / Verified**

Scope đã thực hiện:

1. Sync dependency hoặc tách requirements.
2. Thêm FastAPI TestClient smoke sau khi có `httpx`.
3. Ghi rõ search mode hiện tại trong health và docs review.

File / môi trường đã tác động:

- `.venv`
- `scripts/smoke_api.py`

Acceptance đã đạt:

- `ruff check backend scripts` pass.
- `compileall backend scripts` pass.
- TestClient gọi được `/api/health` và `/api/search`.
- Real retrieval vẫn được ghi rõ là blocked nếu chưa có FAISS/OpenCLIP artifacts.

### Group Leader-Fix-P1 - Contract data flow

Status: **Done / Verified for W1 mock-mode**

Scope đã thực hiện:

1. Thêm persistence cho `search_logs`.
2. Harden default `data_scopes` ngoài demo mode.
3. Siết query batch/export/validate adapters.

File đã tác động / review:

- `backend/api/routes.py`
- `backend/services/*.py`
- `scripts/init_db.py`
- `scripts/smoke_api.py`

Acceptance đã đạt:

- Một search tạo một row `search_logs`.
- Fresh DB có default scope hợp lệ.
- Adapter/source type chưa hỗ trợ được reject rõ.
- CSV/JSON/JSONL supported path giữ nguyên; unsupported `xlsx` được reject rõ trong smoke.

### Group Leader-Fix-P2 - Architecture cleanup

Status: **Partially done / route split deferred to W2**

Scope đã thực hiện:

1. Làm `SearchLogService.log_search()` best-effort để lỗi logging không làm fail search response.
2. Kiểm tra Python version config: `pyproject.toml` và `pyrightconfig.json` đã là Python 3.11, không cần sửa.
3. Làm rõ endpoint implemented/planned trong `docs/Architecture/api_contract.md`.
4. Làm rõ query batch W1 chỉ hỗ trợ `csv`, `json`, `jsonl`; `xlsx` là planned và phải reject rõ.
5. Giữ nguyên `backend/api/routes.py` line-count theo chỉ đạo: để W2 hoàn thiện rồi tách sau.

File đã tác động / review:

- `docs/Architecture/api_contract.md`
- `backend/services/search_log_service.py`
- `pyproject.toml`
- `pyrightconfig.json`

Acceptance:

- Search response không bị chặn nếu logging DB lỗi.
- Runtime và tool Python version thống nhất ở 3.11.
- Docs phân biệt rõ endpoint W1 implemented và endpoint planned.
- Route split được defer có chủ ý sang sau W2, không còn là blocker P2 hiện tại.

### Group Later-Retrieval-Dependent

Scope:

1. Cải thiện scoped FAISS search sau khi có real index.
2. Verify OpenCLIP/FAISS metadata path.
3. Thêm benchmark real retrieval.

Dependency owner:

- Retrieval Engineer cần cung cấp index và metadata artifacts.

Acceptance:

- Real search mode chạy không fallback.
- Scoped search có behavior deterministic.
- Benchmark report có real retrieval metrics hoặc ghi rõ limitation do chưa có ground truth.

---

## 8. Approval Gate

P0 và P1 đã được approve và đã thực hiện. Các phần sau vẫn cần approve riêng nếu muốn sửa tiếp:

1. Đổi `.gitignore` policy cho `docs/ContractForAI/`.
2. Chạy/sửa Docker runtime beyond `docker compose config`, ví dụ `docker compose up --build` nếu cần thay đổi thêm.
3. Implement adapter/XLSX behavior ngoài path CSV/JSON/JSONL hiện tại.
4. Refactor tiếp `backend/api/routes.py` để giảm line-count hoặc tách router nhỏ hơn sau khi W2 hoàn thiện.
5. Thay đổi Python version target trong `pyproject.toml` / `pyrightconfig.json` nếu team đổi runtime khỏi Python 3.11.

Docs-only action có thể làm sau khi approve:

- Cập nhật review artifact này.
- Cập nhật API docs để phân biệt endpoint W1 đã implement và endpoint planned.
- Cập nhật experiment log với limitation của mock-mode verification.

---

## 9. Verdict Cuối

Code Leader W1 **có bám đúng hướng taskbrief** và hiện đã phản ánh **schema v1.1**. Sau P0/P1, nền tảng local đã đủ tốt cho W1 mock-mode foundation và điều phối W2.

Verdict: **PASS FOR W1 MOCK-MODE FOUNDATION / CONTINUE WITH P2 AND EVIDENCE GATES**.

5 việc quan trọng nhất:

1. Verify `docker compose up --build` và Swagger trong container.
2. Cập nhật benchmark mock report và `docs/Evaluation/experiment_log.md`.
3. Chốt policy commit cho `docs/ContractForAI/`.
4. Sau W2, tách tiếp `backend/api/routes.py` nếu line-count/routing boundary bắt đầu cản trở merge.
5. Chờ Retrieval artifact để verify real FAISS/OpenCLIP mode.

---

## 10. Fix Log Sau Approve - Group Leader-Fix-P0

> Approved: 2026-05-18  
> Scope: Verification và runtime truth  
> Source state: local working tree, chưa giả định đã push.

### 10.1. Thay Đổi Đã Thực Hiện

| Hạng mục | File / môi trường | Trạng thái | Ghi chú |
|---|---|---|---|
| Sync dependency còn thiếu | `.venv` | Done | Đã cài `httpx`, `faiss-cpu`, `open-clip-torch`, `scenedetect`, `ranx` và dependency kéo theo. |
| API smoke script | `scripts/smoke_api.py` | Done | Thêm script dùng FastAPI TestClient, tự tạo demo DB tạm, kiểm tra `/api/health`, `/api/search`, và unknown `scope_id`. |
| Runtime truth cho search mode | `scripts/smoke_api.py`, verification output | Done | Smoke output ghi rõ search fallback reason khi thiếu FAISS index/metadata. |
| Heavy retrieval import check | `.venv` | Done | Import `faiss`, `open_clip`, `scenedetect`, `ranx` pass khi đặt `IR_DATASETS_HOME` vào workspace. |

### 10.2. Verification Sau Fix

| Check | Kết quả |
|---|---|
| `.venv\Scripts\python.exe scripts\smoke_api.py` | Pass |
| `import fastapi, httpx, numpy, PIL, faiss, open_clip, scenedetect, ranx` với `IR_DATASETS_HOME=data\ir_datasets_smoke` | Pass |
| `.venv\Scripts\python.exe -m compileall backend scripts` | Pass |
| `.venv\Scripts\python.exe -m ruff check backend scripts` | Pass |

Smoke API xác nhận:

- `/api/health` trả `success=true`, `status=ok`, có `search_mode`.
- `/api/search` với `scope_id=all` trả 3 results từ demo DB.
- `/api/search` với `scope_id=missing_scope` trả `success=false` và message `Unknown scope_id`.
- Search provider vẫn chạy mock mode vì thiếu `data\indexes\openclip_sample_v001_v001.faiss` và `data\embeddings\openclip\frame_metadata.json`.

### 10.3. Trạng Thái Sau P0

P0 đã đóng phần **dependency/TestClient smoke**. Real retrieval vẫn chưa thể gọi là ready vì còn phụ thuộc artifact từ Retrieval Engineer:

- FAISS index.
- `frame_metadata.json`.
- Benchmark real retrieval.

Verdict sau P0: **Leader W1 runtime verification tốt hơn, mock-mode verified bằng TestClient, real retrieval vẫn blocked bởi artifact.**

---

## 11. Fix Log Sau Approve - Group Leader-Fix-P1

> Approved: 2026-05-18  
> Scope: Contract data flow  
> Source state: local working tree, chưa giả định đã push.

### 11.1. Thay Đổi Đã Review Và Bổ Sung

| Hạng mục | File | Trạng thái | Ghi chú |
|---|---|---|---|
| Tách service layer | `backend/services/*`, `backend/api/routes.py` | Done | Đã có `scope_service.py`, `query_batch_service.py`, `submission_service.py`, `search_log_service.py`. `routes.py` hiện là orchestration layer mỏng hơn trước. |
| Persist `search_logs` | `backend/services/search_log_service.py`, `backend/api/routes.py` | Done | `/api/search` ghi 1 row vào `search_logs` trong smoke test. |
| Adapter validation | `backend/services/query_batch_service.py`, `backend/services/submission_service.py` | Done | Query batch reject `xlsx`; submission export/validate reject adapter khác `generic_csv`. |
| Default scope khi import metadata | `scripts/init_db.py` | Fixed during review | Trước đó scope `all` được tạo với `video_ids_json=[]`; đã sửa để scope `all` chứa danh sách video đã import. |
| UTF-8 metadata robustness | `scripts/init_db.py` | Done | Đọc metadata JSON bằng `utf-8-sig` để chịu được file có BOM. |
| Scoped vector overfetch | `backend/search/engine.py` | Done | Khi có `video_ids`, `search_k = min(self.index.ntotal, top_k * 50)` để giảm rủi ro thiếu scoped results. |
| Docker compose config | `docker-compose.yml` | Verified config | `docker compose config` pass với optional `.env` và fallback `.env.example`. |
| Smoke coverage | `scripts/smoke_api.py` | Extended | Smoke test kiểm tra health/search/search_logs/unknown scope/adapter reject. |

### 11.2. Verification Sau P1

| Check | Kết quả |
|---|---|
| `.venv\Scripts\python.exe scripts\smoke_api.py` | Pass |
| `.venv\Scripts\python.exe -m compileall backend scripts` | Pass |
| `.venv\Scripts\python.exe -m ruff check backend scripts` | Pass |
| `docker compose config` | Pass |
| Metadata import smoke với JSON UTF-8 BOM | Pass |
| `data_scopes` sau metadata import | Pass: `all -> ["vid_meta_001"]` |

Smoke API xác nhận:

- `/api/search` với `scope_id=all` trả kết quả và ghi 1 row `search_logs`.
- `/api/search` với `scope_id=missing_scope` trả `success=false`.
- `POST /api/query-batch/import` với `source_type=xlsx` bị reject rõ.
- `POST /api/submission/export` với adapter không hỗ trợ bị reject rõ.
- `POST /api/submission/validate` với adapter không hỗ trợ bị reject rõ.

### 11.3. Residual Risk Sau P1

P1 đã đóng các lỗi data-flow chính, nhưng còn các điểm không nên overclaim:

1. `backend/api/routes.py` vẫn còn 265 dòng. Logic nặng đã được tách ra service; route split được defer đến sau khi W2 hoàn thiện.
2. Real retrieval vẫn chưa verify vì thiếu FAISS index và `frame_metadata.json`.
3. `docker compose config` pass, nhưng chưa chạy `docker compose up --build` trong review này.
4. `SearchLogService.log_search()` đã được sửa ở P2 để logging failure không làm fail search response.

Verdict sau P1: **Contract data flow PASS ở mức W1 mock-mode. Chưa claim production-ready hoặc real retrieval-ready.**

---

## 12. Fix Log Sau Approve - Group Leader-Fix-P2

> Approved: 2026-05-18  
> Scope: Architecture cleanup, ngoại trừ `backend/api/routes.py` được defer tách tiếp đến sau khi W2 hoàn thiện.  
> Source state: local working tree, chưa giả định đã push.

### 12.1. Thay Đổi Đã Thực Hiện

| Hạng mục | File | Trạng thái | Ghi chú |
|---|---|---|---|
| Search log best-effort | `backend/services/search_log_service.py` | Done | `SearchLogService.log_search()` bắt lỗi logging, ghi warning, và không làm fail search response. |
| API implemented/planned status | `docs/Architecture/api_contract.md` | Done | Thêm bảng trạng thái W1 cho từng endpoint/capability. |
| Planned endpoint labeling | `docs/Architecture/api_contract.md` | Done | `GET /api/video/{video_id}/preview` đánh dấu planned W2/W3; `POST /api/agent/search` đánh dấu planned W3+. |
| Query batch format truth | `docs/Architecture/api_contract.md` | Done | Ghi rõ W1 chỉ hỗ trợ `csv`, `json`, `jsonl`; `xlsx` là planned và phải bị reject rõ. |
| Python target check | `pyproject.toml`, `pyrightconfig.json` | Already aligned | Cả hai đã target Python 3.11, không cần sửa. |
| Route line-count | `backend/api/routes.py` | Deferred by decision | Giữ nguyên để W2 hoàn thiện rồi tách sau. |

### 12.2. Verification Sau P2

| Check | Kết quả |
|---|---|
| `.venv\Scripts\python.exe -m compileall backend scripts` | Pass |
| `.venv\Scripts\python.exe -m ruff check backend scripts` | Pass |
| `.venv\Scripts\python.exe scripts\smoke_api.py` | Pass |
| Search log failure tolerance smoke | Pass: monkeypatch DB failure, `log_search()` không raise |
| `git diff --check` cho P2 files | Pass |

### 12.3. Residual Risk Sau P2

1. `backend/api/routes.py` vẫn 265 dòng, nhưng đã được defer có chủ ý đến sau khi W2 hoàn thiện.
2. Docker runtime mới pass config, chưa chạy `docker compose up --build`.
3. Real retrieval vẫn chưa verify vì thiếu FAISS index và `frame_metadata.json`.
4. Contract artifact vẫn bị ignore bởi `.gitignore` qua `docs/ContractForAI/`.
5. Benchmark mock report và `docs/Evaluation/experiment_log.md` đã được cập nhật sau P2; Docker runtime vẫn blocked bởi Docker daemon.

Verdict sau P2: **Architecture cleanup phần W1 cần làm ngay đã pass; route split deferred sang sau W2 theo quyết định hiện tại.**

---

## 13. Evidence Gate - Docker Và Benchmark Mock

> Run date: 2026-05-18  
> Scope: Docker runtime check và W1 mock benchmark evidence.

### 13.1. Docker `up --build`

| Check | Kết quả |
|---|---|
| `docker compose up --build -d` | Blocked |
| Retry với escalation | Blocked |
| `docker version` | Docker client có, Docker Desktop Linux engine không reachable |
| `Get-Service *docker*` | `com.docker.service` đang `Stopped` |
| `Start-Service com.docker.service` | Fail: cannot open/start service from current session |

Kết luận Docker: **chưa verify được `docker compose up --build` vì Docker daemon/Desktop service không chạy trong môi trường hiện tại**. Không được claim Docker runtime pass. `docker compose config` vẫn pass từ P1.

### 13.2. Benchmark Mock

Do Docker runtime bị blocked, benchmark mock được chạy qua local FastAPI server với cùng code hiện tại:

| Check | Kết quả |
|---|---|
| Demo DB | `data/vmars_benchmark_mock.db`, 5 videos, 50 frames |
| Local API server | `http://127.0.0.1:8010` |
| Query file | `data/eval/sample_queries.jsonl` |
| Total queries | 10 |
| Top K | 20 |
| Search mode | mock |
| Avg latency | 23ms |
| Report | `data/eval/reports/benchmark_report_20260518_194524.json` |
| Experiment log | `docs/Evaluation/experiment_log.md` đã cập nhật |

Kết luận benchmark: **mock baseline pass cho API/runtime**, nhưng không dùng để đánh giá chất lượng retrieval vì chưa có ground truth và chưa có real FAISS/OpenCLIP artifacts.
