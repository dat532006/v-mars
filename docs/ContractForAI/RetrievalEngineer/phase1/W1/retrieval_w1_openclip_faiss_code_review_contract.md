# CONTRACT REVIEW - Retrieval Engineer W1 OpenCLIP + FAISS

> Vai trò được review: AI Retrieval Engineer
> Phase: 1 - Foundation | Tuần: W1
> Branch: `feature/W1-retrieval-openclip-faiss`
> Snapshot review: `8e4d517` sau `git fetch origin --prune`, `git switch --track origin/feature/W1-retrieval-openclip-faiss`, `git pull --ff-only`
> Reviewer: Senior AI Engineer + Tech Lead + Code Reviewer
> Phạm vi: đối chiếu branch với `docs/TaskBrief/RetrievalEngineer/phase1/w1.md`, VibeCode, contract liên quan, docs vận hành, code pipeline/backend search, và note PR user đưa.
> Trạng thái: REVIEW COMPLETE - CHỜ APPROVE TRƯỚC KHI SỬA CODE / REBUILD ARTIFACT

---

## 1. Executive Summary

Branch đã thêm được 2 script quan trọng cho W1 Retrieval:

- `pipelines/run_openclip.py`: encode keyframe bằng OpenCLIP, lưu per-video `.npy`, `all_embeddings.npy`, `frame_metadata.json`.
- `pipelines/build_index.py`: validate embedding/metadata count, L2-normalize và build FAISS `IndexFlatIP`.

Phần backend real search đã có sẵn trong branch nên API có thể auto-load FAISS + OpenCLIP khi artifact tồn tại, và fallback mock khi thiếu artifact.

Tuy nhiên, review hiện tại **chưa approve merge với nội dung PR note như đang viết** vì có 3 blocker/gap:

1. `build_index.py` và `run_openclip.py` có nguy cơ overwrite artifact/version hiện có mà không có backup/version gate.
2. Evidence trong branch không khớp PR note: `experiment_log.md` vẫn ghi 14/15 video, 1,027 frames, `video_010` absent; PR note lại claim 15/15 và 1,180 frames sau bổ sung `video_010`.
3. Local checkout không có `data/embeddings/openclip/frame_metadata.json` và `data/indexes/openclip_sample_v001_v001.faiss`, nên review chỉ verify mock fallback, chưa verify real mode với artifact.

Contract policy note: task contract gốc có thể chỉ nằm local ở máy người làm; review này không xem việc thiếu task contract trên branch là blocker. Contract review mới là artifact cần push.

Verdict tại review ban đầu: **PARTIAL PASS về hướng thiết kế/code skeleton, CHƯA PASS về evidence + data protection.**

Update sau approve/rebuild 2026-05-22: data-safety fixes đã thực hiện, artifact local đã rebuild full 15/15 với 1,185 frames/vectors, API real mode và benchmark 50/50 đã pass trên CPU. Chưa claim final quality sign-off vì human top-2/top-10 review và stronger-machine rerun vẫn là gate riêng.

---

## 2. File Đã Đọc / Đối Chiếu

### VibeCode và docs nó trỏ tới

| File | Trạng thái |
|---|---|
| `docs/VibeCode.md` | Đã đọc |
| `docs/Guideline.md` | Đã đọc |
| `docs/Modules/ModuleOverview.md` | Đã đọc |
| `docs/Modules/TechStack.md` | Đã đọc |
| `docs/Conventions/Rule.md` | Đã đọc |
| `docs/Conventions/CodingStandard.md` | Đã đọc |
| `docs/Conventions/WorkFlow.md` | Đã đọc |
| `docs/Architecture/architecture_overview.md` | Đã đọc |
| `docs/Architecture/api_contract.md` | Đã đọc |
| `docs/Data/data_pipeline.md` | Đã đọc |
| `docs/Evaluation/evaluation_protocol.md` | Đã đọc |
| `docs/Evaluation/ranking_fusion.md` | Đã đọc |
| `docs/Deployment/setup.md` | Đã đọc |
| `docs/Deployment/deployment_guide.md` | Đã đọc |
| `docs/Competition/competition_strategy.md` | Đã đọc |
| `docs/Competition/submission_strategy.md` | Đã đọc |
| `docs/Competition/codabench_submission_guide.md` | Đã đọc |
| `docs/Data/query_batch_workflow.md` | Đã đọc |

### Taskbrief, roadmap, contract và code

| File / thư mục | Trạng thái |
|---|---|
| `docs/TaskBrief/RetrievalEngineer/phase1/w1.md` | Đã đọc sau VibeCode |
| `docs/TaskBrief/{Leader,MultimediaEngineer,UIEngineer,LLMEngineer}/phase1/w1.md` | Đã đọc để hiểu dependency |
| `docs/RoadMap/phase1_foundation/W1_CoreRetrieval.md`, `docs/RoadMap/MasterRoadMap.md` | Đã đọc |
| `docs/ContractForAI/Leader/phase1/W1/*.md` | Đã đọc |
| `docs/ContractForAI/MultimediaEngineer/**` | Đã đọc |
| `docs/ContractForAI/UIEngineer/**` | Đã đọc |
| `docs/ContractForAI/RetrievalEngineer/phase1/W1/*` | Không có trước review này |
| `pipelines/run_openclip.py` | Đã đọc line-by-line |
| `pipelines/build_index.py` | Đã đọc line-by-line |
| `backend/search/engine.py`, `backend/search/provider.py` | Đã đọc line-by-line |
| `backend/api/routes.py`, `backend/api/models.py`, `backend/config.py` | Đã đọc |
| `scripts/smoke_api.py`, `scripts/benchmark.py` | Đã đọc |
| `.gitignore`, `requirements.txt`, `pyproject.toml` | Đã đọc |
| `data/manifests/sample_manifest.csv`, `data/eval/queries.jsonl` | Đã đọc |

---

## 3. Đối Chiếu TaskBrief Retrieval W1

| Yêu cầu | Evidence hiện tại | Kết luận |
|---|---|---|
| OpenCLIP ViT-L/14 extract embeddings cho keyframes | `run_openclip.py` load model/pretrained đúng, batch encode và normalize vectors | PASS về code path |
| Save per-video `.npy`, `all_embeddings.npy`, `frame_metadata.json` | Có `np.save(video_id.npy)`, `np.save(all_embeddings.npy)`, write JSON metadata | PASS có điều kiện; cần version/backup guard |
| Resume skip video đã có `.npy` | Có skip per-video nếu `.npy` tồn tại và count khớp | PASS có điều kiện |
| Skip ảnh hỏng, log lỗi | Skip unreadable image và log warning console | PARTIAL; chưa có persistent error report |
| FAISS `IndexFlatIP` | `build_index.py` dùng `faiss.IndexFlatIP` | PASS |
| `ntotal == len(frame_metadata)` | `build_index.py` validate len metadata == rows embeddings trước build | PASS trong build script |
| Index filename có dataset release + version, không overwrite index cũ | Default output `openclip_sample_v001_v001.faiss`, nhưng `faiss.write_index()` overwrite im lặng nếu file đã tồn tại | FAIL / HIGH |
| Backend search load FAISS + metadata + OpenCLIP text encoder | `VectorSearchEngine` đã implement | PASS về code path |
| API `/api/search` response đúng contract | Backend route trả envelope, `results`, `thumbnail_url`, `frame_url`, `meta.warnings` | PASS ở mock smoke; real artifact chưa verify |
| Scope filter `scope_id` / `video_ids` | `ScopeService` resolve scope, `VectorSearchEngine` filter `video_ids` sau FAISS search | PARTIAL; chưa verify real index |
| 10/50 query benchmark và experiment log | `experiment_log.md` có entry real retrieval nhưng stale với PR note; all queries vẫn pending ground truth | PARTIAL |

---

## 4. Findings

### P1 - Build index overwrite artifact versioned mà không backup/gate

**File:** `pipelines/build_index.py:95-118`

`build_index.py` tạo `output_path`, `manifest_path`, rồi gọi `faiss.write_index(index, str(output_path))`. Không có check nếu `data/indexes/openclip_sample_v001_v001.faiss` đã tồn tại, không auto bump version, không `--overwrite`, không backup.

Điều này lệch với:

- TaskBrief Retrieval W1: index filename có dataset release + version, không overwrite index cũ.
- `docs/Data/data_pipeline.md`: index/embedding là precompute artifact, không overwrite nếu chưa backup/version.
- `docs/Modules/1.OfflineLayer/M07_Indexing.md`: rebuild phải tạo version mới, ví dụ `v002`, rồi smoke test mới switch config.

**Impact:** Một lần chạy lại có thể phá mất baseline index đã validate, nhất là khi `v001` đang được API config trỏ tới.

**Fix đề xuất:** Nếu output tồn tại và không có `--overwrite`, fail fast với hướng dẫn dùng `--output ..._v002.faiss`; hoặc thêm `--version v002` để sinh tên output/manifest mới. Nếu có `--overwrite`, manifest phải record rõ artifact trước/sau.

---

### P1 - `run_openclip.py` overwrite combined embeddings/metadata mỗi lần chạy

**File:** `pipelines/run_openclip.py:319-324`

Per-video cache có resume, nhưng combined artifact `all_embeddings.npy` và `frame_metadata.json` luôn bị ghi đè ở cuối run. Nếu data/metadata đang bị thiếu video hoặc run bị trỏ nhầm input, baseline combined artifact có thể bị thay thế mà không có version/backup.

**Impact:** `frame_metadata.json` là mapping song song với index. Overwrite mapping nhưng giữ index cũ sẽ làm search trả sai frame/video.

**Fix đề xuất:** Thêm output version hoặc write-to-temp + atomic replace có manifest, và yêu cầu `--overwrite` khi combined output đã tồn tại. Nên sinh `run_manifest.json` gồm model, pretrained, release_id, video count, frame count, sha/count per-video.

---

### P1 - Evidence trong branch không khớp PR note user đưa

**File:** `docs/Evaluation/experiment_log.md:86-114`, `data/manifests/sample_manifest.csv:11`

PR note claim sau bổ sung `video_010`:

- 15/15 raw videos available locally.
- `video_010`: 153 frames.
- `all_embeddings.npy.shape == (1180, 768)`.
- `len(frame_metadata.json) == 1180`.
- FAISS `ntotal == 1180`.

Nhưng branch artifact docs hiện tại vẫn ghi:

- `sample_v001`, 14/15 raw videos available locally.
- 1,027 extracted frames / embeddings.
- `video_010` absent from local artifact.
- Notes nói `video_010` cần cung cấp clipped raw video hoặc allow tải bản cắt nhỏ.

Manifest đã có row `video_010`, nhưng local checkout không có raw/frames/embeddings/index để verify 1,180. Vì binary artifacts không commit là đúng, docs/experiment log phải phản ánh đúng snapshot mới nhất nếu PR note claim full index.

**Impact:** PR đang overclaim real retrieval state. Reviewer không thể approve "15/15, 1180 vectors" dựa trên branch hiện tại.

**Fix đề xuất:** Cập nhật `docs/Evaluation/experiment_log.md` bằng entry mới sau khi build lại 15/15 hoặc sửa PR note về 1,027/14-15 theo branch evidence. Nếu artifacts không commit, cần đưa command + report path/hash/count để reviewer reproduce.

---

### P1 - Real mode chưa được verify trong checkout này

**Evidence:** `scripts/smoke_api.py` output

Smoke API pass nhưng provider fallback:

```text
search_fallback_reason=Missing search artifacts: data\indexes\openclip_sample_v001_v001.faiss, data\embeddings\openclip\frame_metadata.json
```

`data/embeddings/openclip/` và `data/indexes/` không có artifact local trong review. Do đó các claim `/api/health search_mode=openclip_faiss`, `/api/search` real mode, và 50-query benchmark real CPU không được verify lại trong turn này.

**Impact:** Chỉ có thể nói code có đường real-mode; không thể nói branch hiện tại đã proof real retrieval end-to-end.

**Fix đề xuất:** Sau approve, rerun artifact pipeline và backend real smoke trên máy có đủ data/model. Ghi output count vào experiment log.

---

### P2 - `VectorSearchEngine` không validate metadata length với FAISS ntotal khi load

**File:** `backend/search/engine.py:124-130`

`build_index.py` có validate len metadata == rows embeddings, nhưng API runtime load index/metadata trực tiếp và không check `len(self.frame_metadata) == self.index.ntotal`. Nếu index và metadata bị lệch do overwrite/rebuild từng phần, health vẫn có thể load real mode, nhưng search sẽ skip index ngoài range hoặc map sai artifact.

**Impact:** Runtime truth yếu; mismatch artifact có thể biến thành kết quả sai thay vì fail fast.

**Fix đề xuất:**

```python
if len(self.frame_metadata) != self.index.ntotal:
    raise ValueError(...)
```

Provider sẽ fallback mock và expose `fallback_reason`, hoặc tốt hơn fail deployment nếu có strict real-search mode.

---

### P2 - Repo-level lint gate chưa pass do M01 dependency

**File:** `pipelines/extract_frames.py:108`, `pipelines/extract_frames.py:118`

`ruff check backend pipelines scripts` fail vì 2 blank lines có whitespace trong `extract_frames.py`. Đây không nằm trong diff branch retrieval (`git diff origin/develop...HEAD` chỉ có `.gitignore`, `experiment_log.md`, `run_openclip.py`, `build_index.py`), nhưng M01 là dependency của M02 nên repo-level gate vẫn đỏ.

**Impact:** Nếu CI chạy toàn repo, PR có thể fail dù retrieval scripts mới pass targeted lint.

**Fix đề xuất:** Sau approve riêng, fix whitespace M01 hoặc scope CI cho branch. Không sửa trong review này vì phạm vi hiện tại là review/contract.

---

### P2 - Fallback thumbnail path có thể sai nếu chạy `run_openclip.py` không có M01 metadata

**File:** `pipelines/run_openclip.py:149-158`, `backend/search/engine.py:178-184`

Khi metadata thiếu, `run_openclip.py` discover frame từ filesystem và set `thumbnail_path=None`. Backend fallback thành `data/thumbnails/{video_id}/{frame_id}.jpg`, trong khi M01 thumbnail convention là `thumb_0001.jpg`. Normal path có metadata thì đúng, nhưng fallback path có nguy cơ broken thumbnail.

**Impact:** API response có `thumbnail_url` nhưng UI có thể hiện ảnh hỏng khi user chạy only `--input data/frames`.

**Fix đề xuất:** Khi discover filesystem, suy ra thumbnail từ frame filename/index nếu `data/thumbnails/<video_id>/thumb_<idx>.jpg` tồn tại; hoặc warning rõ metadata missing -> thumbnail_url may be null.

---

## 5. Verification Đã Chạy

| Check | Command | Kết quả |
|---|---|---|
| Pull branch | `git fetch origin --prune`; `git switch --track origin/feature/W1-retrieval-openclip-faiss`; `git pull --ff-only` | Pass, branch latest |
| Branch diff | `git diff --stat origin/develop...HEAD` | 4 files, 510 insertions |
| Diff whitespace | `git diff --check origin/develop...HEAD` | Pass |
| Compile | `.venv\Scripts\python.exe -m compileall backend pipelines scripts` | Pass |
| Targeted lint retrieval/API | `.venv\Scripts\python.exe -m ruff check pipelines\run_openclip.py pipelines\build_index.py backend\search\engine.py backend\search\provider.py backend\api\routes.py scripts\smoke_api.py` | Pass |
| Full repo lint subset | `.venv\Scripts\python.exe -m ruff check backend pipelines scripts` | Fail: 2 whitespace issues in `pipelines/extract_frames.py` |
| API smoke | `.venv\Scripts\python.exe scripts\smoke_api.py` | Pass mock mode |
| Real artifacts | List `data/embeddings/openclip`, `data/indexes` | Missing in checkout |
| Query set | `data/eval/queries.jsonl` | 50 queries, all `pending_annotation` |

Không chạy:

- Heavy OpenCLIP embedding run: thiếu local frames/index artifacts và có thể cần model download/CPU time lớn.
- Real `/api/search` benchmark: provider fallback mock vì artifact thiếu.
- Human review top-2/top-10: cần artifact + UI/image outputs.

---

## 6. Test Plan Sau Khi Approve

Theo rule contract -> approve -> code/test, chỉ nên chạy các test/rebuild nặng sau khi approve contract review này.

### 6.1. Rebuild artifacts không overwrite baseline

Dùng output version mới thay vì ghi đè `v001`:

```powershell
.\.venv\Scripts\python.exe pipelines\run_openclip.py `
  --input data\frames `
  --metadata-dir data\metadata `
  --output data\embeddings\openclip `
  --batch-size 8 `
  --device cpu

.\.venv\Scripts\python.exe pipelines\build_index.py `
  --embeddings data\embeddings\openclip\all_embeddings.npy `
  --metadata data\embeddings\openclip\frame_metadata.json `
  --output data\indexes\openclip_sample_v001_v002.faiss `
  --manifest data\indexes\openclip_sample_v001_v002_manifest.json
```

Acceptance:

- `all_embeddings.npy.shape[0] == len(frame_metadata.json)`.
- FAISS `ntotal == len(frame_metadata.json)`.
- Vector norm min/avg/max xấp xỉ `1.0 / 1.0 / 1.0`.
- Metadata có 15 video nếu PR tiếp tục claim 15/15.

### 6.2. Real API smoke

Set backend trỏ vào version vừa build:

```powershell
$env:FAISS_INDEX_PATH="data\indexes\openclip_sample_v001_v002.faiss"
$env:DB_PATH="data\vmars_real_smoke.db"
.\.venv\Scripts\python.exe scripts\init_db.py --db-path $env:DB_PATH --metadata-dir data\metadata
.\.venv\Scripts\python.exe -m uvicorn backend.app:app --port 8000
```

Sau đó:

```powershell
Invoke-RestMethod http://localhost:8000/api/health
.\.venv\Scripts\python.exe scripts\benchmark.py `
  --queries data\eval\queries.jsonl `
  --api-url http://localhost:8000 `
  --top-k 20 `
  --output-dir data\eval\reports
```

Acceptance:

- `/api/health` có `search_mode=openclip_faiss`.
- `fallback_reason=null`.
- `/api/search` trả `results`, `thumbnail_url`, `frame_url`, `meta.query_time_ms`, `meta.warnings`.
- 50/50 query trả results nếu artifact full.

### 6.3. Quality sign-off

Vì ground truth còn `pending_annotation`, không tính p@5/p@10/MRR chính thức. Cần human review:

- Top-2 và top-10 cho ít nhất 10 visual queries.
- Ghi pass/partial/fail vào `docs/Evaluation/experiment_log.md`.
- Nếu PR claim 1,180 vectors, update log với 15/15 video và command evidence.

---

## 7. Approval Gate

Approved: 2026-05-22.

| Hạng mục | Trạng thái sau approve |
|---|---|
| Thêm overwrite/version guard cho `run_openclip.py` và `build_index.py` | DONE |
| Thêm runtime metadata length validation trong `VectorSearchEngine` | DONE |
| Fix repo-level whitespace trong `pipelines/extract_frames.py` | DONE |
| Cập nhật `docs/Evaluation/experiment_log.md` để khớp PR note hoặc sửa PR note | DONE - log mới ghi 1,185 frames/vectors; PR note cũ cần sửa nếu còn claim 1,180 |
| Rerun OpenCLIP/FAISS artifacts và benchmark real mode | DONE local CPU - chưa thay thế gate "stronger machine" |

---

## 8. Verdict Cuối

**Verdict tại thời điểm review ban đầu:** PARTIAL PASS - CODE SAFETY FIXED, CHƯA MERGE THEO PR NOTE HIỆN TẠI.

Code mới đã đi đúng hướng cho W1 baseline. Sau approve, các gate data-safety trong code đã được xử lý, nhưng evidence vẫn chưa khớp PR note và real-mode benchmark chưa được verify lại trong checkout này. Nếu muốn merge nhanh, tôi đề xuất tối thiểu:

1. Sửa docs/PR note để không claim 1,180/15-15 nếu branch chưa có experiment log tương ứng.
2. Rerun real artifact/test plan trên máy có data và update experiment log.
3. Human review top-2/top-10 trước quality sign-off.

**Update sau rebuild 2026-05-22:** code/artifact local PASS với 1,185 frames/vectors và benchmark real mode 50/50 trên CPU. Vẫn chưa được tính là final quality sign-off nếu chưa có human top-2/top-10 review và/hoặc rerun trên stronger machine theo gate PR.

---

## 9. Fix Log Sau Approve - 2026-05-22

### 9.1. Thay đổi đã thực hiện

| Hạng mục | File | Kết quả |
|---|---|---|
| Guard combined OpenCLIP artifacts | `pipelines/run_openclip.py` | Thêm `--version`, guard không ghi đè `all_embeddings*.npy`, `frame_metadata*.json`, `run_manifest*.json` nếu thiếu `--overwrite`. |
| Versioned OpenCLIP manifest | `pipelines/run_openclip.py` | Ghi `run_manifest*.json` gồm model, pretrained, input, output, video count, frame count, shape, elapsed time. |
| Guard FAISS index artifacts | `pipelines/build_index.py` | Thêm `--version`, `--overwrite`; default output theo `openclip_sample_v001_<version>.faiss`; fail-fast nếu index/manifest đã tồn tại. |
| Runtime index/metadata validation | `backend/search/engine.py` | `VectorSearchEngine` validate `len(frame_metadata) == index.ntotal` ngay sau khi load metadata, trước khi load OpenCLIP model. |
| Repo-level whitespace | `pipelines/extract_frames.py` | Xóa 2 blank-line whitespace làm `ruff` fail. |

### 9.2. Verification sau fix

| Check | Command | Kết quả |
|---|---|---|
| Compile | `.venv\Scripts\python.exe -m compileall backend pipelines scripts` | PASS |
| Ruff full subset | `.venv\Scripts\python.exe -m ruff check backend pipelines scripts` | PASS |
| API smoke | `.venv\Scripts\python.exe scripts\smoke_api.py` | PASS mock mode; real artifacts vẫn thiếu trong checkout |
| Diff whitespace | `git diff --check` | PASS; chỉ có warning CRLF của Git |
| Guard smoke | Inline Python subprocess với dummy embeddings/metadata | PASS: build lần 2 fail khi thiếu `--overwrite`; `run_openclip` guard raise `FileExistsError` |
| Metadata validation smoke | Inline Python tạo FAISS `ntotal=2` và metadata 1 record | PASS: `VectorSearchEngine` raise `ValueError` trước OpenCLIP load |

### 9.3. Remaining gates

1. `docs/Evaluation/experiment_log.md` đã được cập nhật ở mục 2026-05-22 với rebuild 15/15 mới. Số đúng của rebuild hiện tại là 1,185 frames/vectors, không phải 1,180.
2. Real OpenCLIP/FAISS benchmark đã rerun trên local CPU; nếu giữ gate "stronger machine" thì vẫn cần rerun thêm trên máy GPU/large-RAM.
3. Human review top-2/top-10 vẫn cần reviewer thật trước final quality sign-off.

---

## 10. Post-Approve Full Rebuild Evidence - 2026-05-22

### 10.1. Dependency/runtime setup

| Hạng mục | Kết quả |
|---|---|
| Python requirements | `.venv\Scripts\python.exe -m pip install -r requirements.txt yt-dlp` đã chạy; requirements hiện có `fastapi`, `uvicorn`, `numpy`, `pandas`, `opencv-python`, `faiss-cpu`, `open-clip-torch`, `scenedetect`, `ranx`, `ruff`, `httpx`. |
| Download tooling | `yt-dlp==2026.03.17` installed. |
| ffmpeg | Local `ffmpeg.exe` version `8.1.1-essentials_build-www.gyan.dev` installed in repo root and ignored by Git. |
| Model runtime | `torch 2.12.0+cpu`, CUDA unavailable; OpenCLIP `3.3.0`. |
| UI runtime | Node `v24.14.1`, npm `11.11.0`; branch retrieval hiện không có `frontend/package.json`, nên không có npm dependency để install trong nhánh này. |

### 10.2. Data rebuild

| Check | Kết quả |
|---|---|
| Raw video download | 15/15 files present under `data/raw/sample_v001`. |
| Raw duration guard | Direct YouTube download returned full-length files for some videos, notably `video_010`, `video_011`, `video_013`, `video_014`; using them directly would exceed manifest scope. |
| Non-destructive clipped source | Created `data/raw/sample_v001_clipped` with 15/15 files clipped to manifest `duration`; original raw files preserved. |
| Frame extraction | `.venv\Scripts\python.exe pipelines\extract_frames.py --input data\raw\sample_v001_clipped --manifest data\manifests\sample_manifest.csv --output-frames data\frames --output-thumbs data\thumbnails --output-audio data\audio --output-metadata data\metadata --force` |
| Extraction result | 15 processed, 0 errors. |
| Frame count | 1,185 metadata frames, 1,185 JPG frames, 1,185 thumbnails. |
| Audio | 15/15 audio outputs present; metadata `audio_status=ok`. |

Per-video frame counts after rebuild:

| Video | Frames |
|---|---:|
| `video_001` | 48 |
| `video_002` | 27 |
| `video_003` | 60 |
| `video_004` | 79 |
| `video_005` | 52 |
| `video_006` | 23 |
| `video_007` | 64 |
| `video_008` | 37 |
| `video_009` | 33 |
| `video_010` | 159 |
| `video_011` | 85 |
| `video_012` | 151 |
| `video_013` | 146 |
| `video_014` | 112 |
| `video_015` | 109 |

### 10.3. OpenCLIP/FAISS artifacts

| Check | Command / Evidence | Kết quả |
|---|---|---|
| OpenCLIP encode | `pipelines\run_openclip.py --input data\frames --metadata-dir data\metadata --output data\embeddings\openclip --batch-size 4 --device cpu` | PASS; elapsed 997.3s |
| Combined embeddings | `data\embeddings\openclip\all_embeddings.npy` | shape `(1185, 768)` |
| Combined metadata | `data\embeddings\openclip\frame_metadata.json` | 1,185 records |
| Run manifest | `data\embeddings\openclip\run_manifest.json` | present |
| FAISS build | `pipelines\build_index.py --embeddings data\embeddings\openclip\all_embeddings.npy --metadata data\embeddings\openclip\frame_metadata.json --version v001` | PASS |
| FAISS index | `data\indexes\openclip_sample_v001_v001.faiss` | `ntotal=1185`, `dim=768` |
| Vector norms | independent validation | min/avg/max `1.0 / 1.0 / 1.0` |
| Unique videos | independent validation | 15 videos |

### 10.4. API and benchmark

| Check | Kết quả |
|---|---|
| `scripts/smoke_api.py` | PASS, `search_fallback_reason=none`; real mode loaded FAISS 1,185 vectors and OpenCLIP on CPU. |
| Full benchmark | 50 queries from `data/eval/queries.jsonl`, `top_k=20`, HTTP API via temporary Uvicorn server. |
| Benchmark report | `data/eval/reports/benchmark_report_20260522_161557.json` |
| Query coverage | 50/50 queries returned 20 results; 0 errors. |
| Latency | avg 74ms/request after model load; range 68-112ms. |
| Human review packet | Generated `data/eval/reports/human_review_top10_20260522.csv` with 50 queries x top10 rows. This is ready for reviewer labeling, not a completed human sign-off. |

### 10.5. Updated verdict after rebuild

**Code/artifact verdict:** PASS for W1 local OpenCLIP + FAISS baseline on current machine.

**Evidence correction:** The current reproducible rebuild is **1,185 frames/vectors**, not 1,180. PR note must be updated if it still claims 1,180.

**Remaining gates before final quality sign-off:**

1. `rerun full text-search benchmark on stronger machine`: full 50-query benchmark was rerun on this local CPU machine, but not on a stronger GPU/large-RAM machine.
2. `human review top-2/top-10`: review packet has been generated, but the gate is still not complete because it requires a human reviewer to mark visual pass/partial/fail. AI-generated review cannot replace this gate.
