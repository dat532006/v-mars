# REVIEW HỢP NHẤT (ĐỘC LẬP) — MULTIMEDIA ENGINEER W3 (ASR · OBJECT · OCR CARRYOVER)

**Nhánh review:** `feature/W3-multimedia-asr-object` @ `1f93bf9`
**Base:** `origin/develop` @ `83caaf3`
**Vai trò:** Independent Reviewer (khắt khe, default BLOCKED khi thiếu runtime evidence)
**Mode:** READ-ONLY — mọi thao tác swap GT để test đã restore, `git status` sạch.
**Tiêu chí lần này:** RUNTIME EVIDENCE. Không hạ severity vì "chỉ docs whitespace" hay "chỉ thiếu artifact".
**Trạng thái:** 🔴 BLOCKED

> **Nguồn:** hợp nhất 2 bản review độc lập — bản A mạnh về root-cause runtime (input path, eval loader, deps cài đặt, DB count); bản B bổ sung artifact-integrity (OCR manifest revert) + causation test CER + severity theo gate. Hai bản không mâu thuẫn ở bất kỳ kết luận nào.
>
> ⚠️ File `multimedia_w3_asr_object_code_review_findings.md` (self-review, 2026-06-05) là **STALE** — mô tả trạng thái *trước* commit `1f93bf9`. Bản này review HEAD thật, không tin self-review lẫn commit message.

---

## 1. FINDINGS (đã dedupe, severity theo gate)

| ID | Severity | Nội dung |
|----|----------|----------|
| P0-1 | **P0** | Không có deliverable W3: `data/asr`, `data/objects` không tồn tại; DB `asr_segments`/`objects` = 0. |
| P0-2 | **P0** | Pipeline không reproduce bằng default: deps chưa cài + `run_asr.py` default glob sai `data/raw/*.mp4` = 0. |
| P0-3 | **P0** | `git diff --check` fail. Ghi chú cosmetic nhưng là hard-gate. |
| P1-1 | **P1** | CER carryover không reproduce: thiếu per-video OCR JSON nên eval = 100%, không phải 25.7%. |
| P1-2 | **P1** | ASR JSON schema lai: không khớp brief, không khớp DB ingest, `frame_id[]` không có cột đích. |
| P1-3 | **P1** | Object JSON khớp brief bbox array nhưng lệch DB ingest (`bbox_x/y/w/h`, `color_primary`) nếu chưa có mapper/Leader chốt. |
| P2-1 | **P2** | `data/ocr/ocr_run_manifest.json` bị sửa ngoài scope, artifact-integrity concern. |
| P2-2 | **P2** | Thiếu no-audio skip/log, Whisper threshold/QA sample, QA person/car/motorcycle. |

### 🔴 P0-1 — Không có deliverable W3
- **Evidence:** `Test-Path data/asr` → **False**; `Test-Path data/objects` → **False**. `git diff --stat origin/develop...HEAD` chỉ chứa code pipeline, **0 artifact**. `sqlite3 data/vmars.db`: `asr_segments` = **0**, `objects` = **0**. Không có `asr_run_manifest.json` / `objects_run_manifest.json`.
- **Violated:** w3.md:15 (*"Chạy batch toàn bộ video/keyframe mẫu — sample_v001, 15 video"*), w3.md:16 + DoD:93 (*"Bàn giao `data/asr/*.json` + `data/objects/*.json`"*), w3.md:84 (*"chỉ DONE khi có artifact verify + QA thật"*).
- **Fix:** Produce + hand off artifact với **reproducible location + manifest**; nếu repo policy yêu cầu track sample artifact → commit; nếu không → attach/runbook path + checksum. **Lưu ý:** prompt review này yêu cầu mở `data/asr/*.json` và `data/objects/*.json` ngay trong checkout — nên với nhánh hiện tại vẫn là **FAIL** dù chọn policy nào.
- **Verify:** `Get-ChildItem data/asr/*.json,data/objects/*.json` ra ≥15 file/loại + mandatory Python inspect in ra sample keys + count per-video.

### 🔴 P0-2 — Pipeline không reproduce bằng default (deps + input path)
- **Evidence (2 nguyên nhân vật lý):**
  1. Deps **chưa cài**: `.venv` → `importlib.util.find_spec` cho `faster_whisper=False`, `ultralytics=False` (dù `requirements.txt` đã thêm + TechStack §4/§5 đã duyệt).
  2. Sai input path: `run_asr.py:34` `discover_videos()` glob `data/raw/*.mp4`; default `--raw-dir data/raw/` (`run_asr.py:115`). Thực tế `data/raw/*.mp4` = **0 file**; 15 video nằm ở `data/raw/sample_v001/` (**15 file**). ⇒ chạy default → in `"No videos found"` → **no-op, 0 artifact**.
- **Phụ:** audio đã pre-extract ở `data/audio/*.wav` (có thật) nhưng `run_asr.py:59` transcribe thẳng `.mp4` qua faster-whisper → audio pre-extract **bị bỏ phí**; bug thuần là sai glob `.mp4`, không phải thiếu audio.
- **Violated:** w3.md:84 (DONE chỉ khi reproduce được), VibeCode runtime gate.
- **Fix:** (a) cài/lock env hoặc cung cấp Kaggle/GPU artifact evidence; (b) làm input **release/manifest-aware** (đệ quy `sample_v001/` hoặc đọc `data/metadata/*_frames.json`) **hoặc** documented command rõ ràng.
- **Verify:** `import faster_whisper, ultralytics` OK; chạy batch → `asr_run_manifest.json` `total_videos=15`.

### 🔴 P0-3 — `git diff --check` fail (hard-gate)
- **Evidence:** `git diff --check origin/develop...HEAD` → **exit 2**. Trailing whitespace: `multimedia_w3_asr_object_contract.md:3` (và 4–6), `multimedia_w3_asr_object_code_review_findings.md:22` (và 37, 106).
- **Note:** bản chất cosmetic (2-space line-break Markdown trong file docs), **nhưng** mandate ghi thẳng *"CẤM nếu git diff --check fail"* ⇒ giữ P0 theo gate, không hạ vì "chỉ docs".
- **Fix:** xoá trailing whitespace.
- **Verify:** `git diff --check origin/develop...HEAD` → exit 0.

### 🟠 P1-1 — CER carryover không reproduce (100%, không phải 25.7%)
- **Evidence:**
  - Command gốc `python pipelines/eval_ocr_cer.py` **fail** `UnicodeEncodeError: 'charmap' codec ... 'ờ'` (console cp1252 trên Windows).
  - Rerun với `PYTHONIOENCODING=utf-8 / PYTHONUTF8=1`: `Average CER (raw)=100.0%`, `corrected=100.0%`, `WER=100.0%` (20 samples). Cột "OCR Raw" **rỗng mọi dòng**.
  - **Root cause:** `eval_ocr_cer.py:62` `load_ocr_output()` join `data/ocr/{video_id}_ocr.json`, miss → `return []`. `data/ocr/` chỉ có `ocr_run_manifest.json` + `sample_v001_ocr_sample.json` → **không có per-video `<vid>_ocr.json`**.
  - **Causation test:** chạy eval với **cả GT develop (baseline) lẫn GT W3** → **đều 100%**. ⇒ đổi GT sang 336-coord **không gây** regression; lỗi là thiếu OCR artifact (W2 tồn sẵn). Phép quy đổi 336 đúng toán (`1089→286` ×0.2625 width 1280→336; `128→60` ×0.4667 height 720→336; anisotropic về 336×336).
- **Violated:** w3.md:59 (*"`eval_ocr_cer.py` từ repo cho CER 25.7%"*). Self-review ghi *"GT coords ✅ CLOSED"* là **overclaim** — coord convert có, nhưng mục tiêu kiểm chứng fail.
- **Fix:** commit/provide đúng per-video OCR artifact `data/ocr/<vid>_ocr.json` **hoặc** sửa evaluator có contract rõ ràng; eval cần set stdout UTF-8.
- **Verify:** exact CER command reproduce ~25.7% với cột OCR Raw có dữ liệu.

### 🟠 P1-2 — ASR JSON schema lai (không khớp brief, không khớp DB)
- **Evidence:** `run_asr.py:96-108` emit `segment_id`, `t_start`, `t_end`, `text_raw`, `transcript_normalized`, `transcript_unaccent`, `frame_id` (**mảng**), `confidence`, `asr_model`, `language`.
  - vs **brief** w3.md:39 yêu cầu `text_normalized`/`text_unaccent` → lệch 2 key.
  - vs **DB** `asr_segments` (database_schema.md:162-166) yêu cầu `start_time`/`end_time`/`transcript` → lệch 3 key; `transcript_normalized`/`transcript_unaccent` khớp ✅.
  - `segment_id` + `frame_id[]` **không có cột đích** trong `asr_segments` (DB dùng `id` autoincrement, không có cột `frame_id`).
- **Violated:** mandate P1-e (*"báo trước nếu cần field mới, không tự thêm"*) — đã tự thêm field chưa Leader ký.
- **Fix:** chốt với Leader: JSON handoff theo brief hay theo DB-ingest schema; quyết định chỗ chứa `frame_id[]` (cột mới? bảng map?).
- **Verify:** JSON sample thật + ingest test vào `asr_segments`.

### 🟠 P1-3 — Object JSON khớp brief nhưng lệch DB ingest
- **Evidence:** `run_objects.py:95` emit `bbox:[x,y,w,h]` (top-left + w/h) + `color` + thừa `video_id`. **Khớp brief** w3.md:48,50 (bbox `[x,y,w,h]`) ✅; **lệch DB** `objects` (database_schema.md:209-214: `bbox_x/bbox_y/bbox_w/bbox_h`, `color_primary`). Không emit `count?` (brief:50).
- **Fix:** cần mapper JSON→DB (`bbox[]`→4 cột, `color`→`color_primary`) **hoặc** Leader chốt JSON-contract intermediate.
- **Verify:** ingest test vào `objects` (1 row/instance) thành công.

### 🟡 P2-1 — OCR manifest bị sửa ngoài scope (artifact-integrity)
- **Evidence:** `data/ocr/ocr_run_manifest.json` đổi: `created_at` **lùi** `2026-05-29 → 2026-05-28`, `engine: cascade → paddleocr+vietocr`, `total_input_frames 1190 → 1189`. Giống **revert/overwrite nhầm** run cũ.
- **Violated:** contract §1.3 chỉ cho sửa `data/eval/ocr_ground_truth.jsonl` + report; **không** cho đụng manifest. (Không phải artifact W1 → không vi phạm gate "no overwrite W1".)
- **Fix:** revert thay đổi nhầm manifest về bản develop, hoặc giải trình + regenerate có chủ đích.
- **Verify:** `git diff origin/develop...HEAD -- data/ocr/ocr_run_manifest.json` → không có regression `created_at`.

### 🟡 P2-2 — Thiếu QA notes / no-audio / hallucination guard
- **Evidence:**
  - No-audio: `run_asr.py` chỉ skip-if-exists, **bỏ qua** `has_audio`/`audio_status` (có trong `data/metadata/*_frames.json`) — không skip/log video câm. Vi phạm w3.md:40 (Task 3.1.5).
  - Whisper hallucination: có lưu `confidence=exp(avg_logprob)` (`run_asr.py:85,105`) nhưng **không threshold filter** (`run_asr.py:147` cố ý "giữ tất cả"); không QA sample. Vi phạm w3.md:81.
  - Object QA: `run_objects.py` giữ **toàn bộ** COCO label, không verify riêng person/car/motorcycle. Vi phạm w3.md:51.
- **Fix:** thêm skip+log no-audio vào manifest; threshold/QA sample Whisper; QA detection nhóm chính.
- **Verify:** manifest có mục skipped + QA notes reproducible (data_pipeline.md:170).

---

## 2. CARRYOVER CLOSURE W2

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| P0-B report overclaim sửa? | ✅ **PASS** | `UNBLOCKED→CONDITIONAL`, thêm "HD 720p"; `Select-String "Full HD\|UNBLOCKED\|1920"` trên report target → **0 match** |
| GT 336-coord + CER reproduce? | 🔴 **FAIL/BLOCKED** | Coord convert đúng toán, nhưng CER rerun = **100.0%** (cả develop & W3); thiếu per-video OCR JSON; command gốc còn fail Unicode |
| Kaggle/GPU artifact hay CPU Q1/Q3 preflight? | ⚠️ **Không đủ bằng chứng** | Có code Q3 (`MIN_BOX_AREA=200`) nhưng không artifact/preflight runtime mới |

---

## 3. DOD ĐỐI CHIẾU W3

| DoD (w3.md:88-96) | Status | Lý do |
|---|---|---|
| W3 contract approve trước code | ✅ PASS | `..._contract.md:5` `Trạng thái: APPROVED` |
| `run_asr.py` batch, transcript đọc được, map frame_id | 🔴 BLOCKED | Có logic mapping (đọc `data/metadata/*_frames.json` thật), nhưng **0 artifact**, default no-op |
| `run_objects.py` detect person/car/moto, bbox `[x,y,w,h]` | 🔴 BLOCKED | bbox format đúng brief, nhưng **0 artifact/QA detection** |
| `data/asr` + `data/objects` import được DB | 🔴 FAIL | Không có JSON; `vmars.db` asr=0/objects=0; schema còn lệch DB |
| Nợ OCR W2 đóng | ⚠️ PARTIAL | Report ✅; CER không reproduce ❌ |
| QA notes + manifest reproducible; không overwrite W1 | ⚠️ PARTIAL | W1 safe ✅; QA/manifest ASR/Object absent; OCR manifest bị revert |
| Branch đúng | ✅ PASS | `feature/W3-multimedia-asr-object` |

---

## 4. SCHEMA SYNC

| Surface | schema.sql / database_schema.md (Leader chốt) | JSON output thật |
|---|---|---|
| `asr_segments` | `start_time`, `end_time`, `transcript`, `transcript_normalized`, `transcript_unaccent` (không cột `frame_id`) | **Absent** (chưa chạy). Code sẽ emit `t_start/t_end/text_raw/transcript_*` + `segment_id` + `frame_id[]` → lệch DB 3 key, thừa 2 field; chưa có ingest proof |
| `objects` | 1 row/instance, cột `bbox_x/y/w/h`, `color_primary` | **Absent**. Code sẽ emit `bbox:[x,y,w,h]` + `color` + thừa `video_id` → cần mapper; chưa có ingest proof |
| Runtime DB | — | `data/vmars.db` **stale/non-authoritative**: 0 rows, không dùng làm W3 evidence |

*(`backend/database/schema.sql` KHÔNG bị đụng trên nhánh này — đúng ownership.)*

---

## 5. OWNERSHIP AUDIT

| Area | Result |
|---|---|
| `pipelines/run_asr.py`, `run_objects.py`, `object_utils.py` (tạo mới) | ✅ OK — đúng sở hữu |
| `backend/database/schema.sql` | ✅ OK — không đụng |
| `data/raw/` | ✅ OK — không đụng |
| W1 `data/frames`, `data/embeddings`, `data/indexes` (FAISS v001) | ✅ OK — không diff, còn nguyên |
| `data/eval/ocr_ground_truth.jsonl` | ✅ OK — được phép (contract §1.3), convert 336-coord |
| `data/ocr/ocr_run_manifest.json` | ⚠️ **Ngoài scope** — bị sửa, `created_at` lùi (P2-1) |
| `requirements.txt` (+faster-whisper, +ultralytics) | ✅ OK — TechStack §4/§5 đã duyệt (chưa pin version; chưa cài vào venv) |

---

## 6. TESTS RUN

| Command | Result |
|---|---|
| `git branch --show-current` | `feature/W3-multimedia-asr-object` |
| `git diff --stat origin/develop...HEAD` | 9 files; không chạm W1 frames/embeddings/indexes |
| `git diff --check origin/develop...HEAD` | 🔴 FAIL (exit 2) trailing whitespace |
| `ruff check pipelines` | ✅ PASS (exit 0) |
| `compileall pipelines/{run_asr,run_objects,object_utils}.py` | ✅ PASS (exit 0) |
| `Select-String contract "Trạng thái:.*APPROVED"` | ✅ match (P0-a PASS) |
| `Select-String report "Full HD\|UNBLOCKED\|1920"` | ✅ 0 match (P0-B PASS) |
| `eval_ocr_cer.py` (default) | 🔴 FAIL cp1252 UnicodeEncodeError |
| `eval_ocr_cer.py` (UTF-8, GT W3) | 🔴 CER corrected = 100.0% |
| `eval_ocr_cer.py` (UTF-8, GT develop) | 🔴 CER corrected = 100.0% (đã restore GT, status clean) |
| `find_spec faster_whisper / ultralytics` (.venv) | 🔴 False / False |
| `data/raw/*.mp4` vs `data/raw/sample_v001/*.mp4` | 0 vs 15 |
| `data/ocr/*.json` | chỉ `ocr_run_manifest.json` + `sample_v001_ocr_sample.json` |
| inspect `data/asr/*.json`, `data/objects/*.json` | 🔴 0 file |
| `sqlite3 data/vmars.db` asr_segments / objects | 🔴 0 / 0 |
| Rule 200 dòng (`run_asr`=178, `run_objects`=178, `object_utils`=53) | ✅ PASS |

---

## 7. VERDICT

# 🔴 BLOCKED — KHÔNG ĐƯỢC MERGE

**Chuỗi nhân quả khép kín:**
1. Deps **chưa cài** (`faster_whisper/ultralytics=False`) → không import được model.
2. Default arg trỏ `data/raw/*.mp4` = **0 file** (video thật ở `data/raw/sample_v001/`) → `discover_videos()` no-op.
3. ⇒ `data/asr` & `data/objects` **không tồn tại**; `vmars.db` asr/objects = **0**.
4. Carryover CER: thiếu `data/ocr/<vid>_ocr.json` ⇒ eval = **100%**, không reproduce 25.7% (cả develop lẫn W3).
5. `git diff --check` đỏ.

Đây đúng **mẫu rủi ro overclaim W2**: code skeleton tiến bộ (schema fix, bbox đúng brief, ruff/compile/200-dòng pass, logic map frame đọc đúng metadata), nhưng **runtime evidence không đủ để gọi DONE**.

**Ghi nhận PASS (để re-review nhanh):** Contract APPROVED · P0-B report sửa sạch · ruff/compile/200-dòng · bbox đúng brief · 1 row/instance · không đụng artifact W1/`schema.sql` · deps đã duyệt TechStack.

**Để UNBLOCK:**
- (a) Cài/lock env (hoặc GPU artifact evidence) + sửa input path → chạy batch 15 video → produce + hand off `data/asr/*.json` + `data/objects/*.json` với reproducible location + manifest (commit nếu repo track sample artifact; nếu không, attach runbook path + checksum). Nhánh review hiện tại vẫn FAIL cho tới khi mở được JSON trong checkout.
- (b) Chốt Leader: JSON-contract ↔ cột DB cho ASR (`start_time`/`transcript`/`frame_id[]`) và objects (`bbox[]` vs `bbox_x/y/w/h`, `color`/`color_primary`).
- (c) Commit per-video `data/ocr/<vid>_ocr.json` (hoặc sửa evaluator + UTF-8 stdout) để CER ra số thật trước khi tuyên bố nợ CER đóng.
- (d) Revert thay đổi nhầm `data/ocr/ocr_run_manifest.json`.
- (e) Thêm skip/log no-audio + threshold/QA Whisper + QA person/car/motorcycle.
- (f) Fix trailing whitespace (`git diff --check` exit 0).

---
*Bản hợp nhất từ 2 review độc lập. Không có mâu thuẫn cần resolve giữa hai bản; ghép lại mạnh hơn từng bản: root-cause runtime (A) + artifact-integrity & severity gate (B).*
