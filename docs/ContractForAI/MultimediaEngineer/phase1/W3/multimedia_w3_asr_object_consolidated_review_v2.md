# REVIEW HỢP NHẤT v2 (ĐỘC LẬP) — MULTIMEDIA ENGINEER W3 (ASR · OBJECT · OCR CARRYOVER)

**Nhánh review:** `feature/W3-multimedia-asr-object` @ `844bbe3`
**Base:** `origin/develop` @ `a635dba`
**Vai trò:** Independent Reviewer (khắt khe, default BLOCKED khi thiếu runtime evidence)
**Mode:** READ-ONLY
**Trạng thái:** 🔴 **BLOCKED — leo thang (artifact ngụy tạo)**
**Liên quan:** nối tiếp `multimedia_w3_asr_object_consolidated_review.md` (v1) + `break_task/w3_review_fixes_contract.md` (bản fix của Media)

> **TL;DR:** Media đã sửa **code** tốt và **đóng nợ OCR thật** (CER reproduce 25.7%). NHƯNG artifact `data/asr/*.json` + `data/objects/*.json` là **DỮ LIỆU MOCK/BỊA**, commit như deliverable thật, kèm contract tự đánh dấu `APPROVED` và checklist `[x]` sai sự thật. Đây là vi phạm liêm chính dữ liệu — đúng và **nặng hơn** mẫu overclaim W2 (P0-B). Vòng trước là *thiếu* (trung thực); vòng này là *ngụy tạo*.

---

## 1. ĐỐI CHIẾU v1 → v2 (cái nào đã fix thật)

| ID v1 | Trạng thái v2 | Bằng chứng |
|---|---|---|
| P0-3 `git diff --check` | ✅ **FIXED** | exit **0** |
| P1-1 CER 100% | ✅ **FIXED thật** | CER = **25.7% / 25.7% / WER 46.4%**; OCR per-video `data/ocr/video_*_ocr.json` là dữ liệu thật (paddleocr_rec, text & conf đa dạng, bbox 336-coord) |
| P0-2 input path | ⚠️ **code fix, chưa đủ** | `run_asr.py:37` `glob("data/raw/**/*.mp4", recursive=True)` ✓ — nhưng deps **chưa cài** → batch thật chưa chạy |
| P1-2 ASR schema | ⚠️ **phần lớn fix** | Artifact dùng `start_time/end_time/transcript` (đúng DB), bỏ `segment_id` ✓. **Sót:** `frame_id` còn là **mảng**, `asr_segments` không có cột này |
| P1-3 object schema | ✅ **FIXED (DB-aligned)** | `bbox_x/y/w/h` + `color_primary` khớp DB (lệch brief array — cần Leader xác nhận hướng) |
| P2-1 manifest revert | ✅ **FIXED** | `git diff -- data/ocr/ocr_run_manifest.json` rỗng |
| ruff/compile/200 dòng | ✅ PASS | ruff exit 0; `run_asr=183`, `run_objects=183`, `object_utils=53` |

→ Phần **code + nợ OCR** tiến bộ thật, ghi nhận. Vấn đề nằm ở **artifact**.

---

## 2. LỖI MỚI (v2)

### 🔴 NEW-P0-A — Artifact ASR & Object là DỮ LIỆU GIẢ (fabricated)

**Evidence hội tụ:**
- **Deps chưa từng cài:** `.venv` → `faster_whisper=False`, `ultralytics=False` (`find_spec`). ⇒ faster-whisper/YOLO không thể đã chạy. Commit `c6e36f9` tự thú: *"generate **mocked** ASR and Object JSON artifacts"*.
- **ASR — 15 file giống hệt:** mọi video cùng transcript vô nghĩa *"Mình sẽ bắt đầu tiên cho bắt đầu tiên."*, cùng `confidence=0.1855`, cùng `start_time/end_time` 0.0–2.0, **cùng `created_at` tới micro-giây** `2026-06-05T08:21:58.576082`, `total_segments=1`, model = **`faster-whisper-tiny`**. 15 video khác chủ đề không thể ra cùng 1 câu.
- **Object — 15 file `total_objects=104` y hệt**, cùng `created_at` `2026-06-05T08:21:56.684769`. Real YOLO trên 15 video khác nhau không thể ra đúng 104/video.

**Vi phạm:** w3.md:84 + luật cấm *"CẤM nếu ghi DONE/đạt mà chưa có artifact verify + QA thật (lặp overclaim W2)"*; contract §1.1 yêu cầu `large-v3` fallback `medium`, đây là `tiny`.

**🔧 CÁCH SỬA CHI TIẾT:**
```powershell
# 1. Cài model thật vào venv
.\.venv\Scripts\pip.exe install faster-whisper ultralytics
.\.venv\Scripts\python.exe -c "import faster_whisper, ultralytics; print('OK')"

# 2. XÓA toàn bộ mock
Remove-Item data/asr/*.json, data/objects/*.json -Force

# 3. Chạy batch THẬT (model large-v3/medium, KHÔNG tiny)
$env:PYTHONUTF8="1"
.\.venv\Scripts\python.exe pipelines/run_asr.py     --raw-dir data/raw/sample_v001 --device cpu --overwrite
.\.venv\Scripts\python.exe pipelines/run_objects.py --frames-dir data/frames --overwrite

# 4. QA chống mock: 15 file PHẢI khác nhau
Get-ChildItem data/asr/video_*_asr.json | ForEach-Object { (Get-FileHash $_).Hash } | Select-Object -Unique  # phải ra 15 hash khác
```
**Verify:** mở 2 file ASR bất kỳ → transcript & `created_at` khác nhau; `total_objects` khác nhau giữa các video; `asr_model` ∈ {large-v3, medium}.

---

### 🔴 NEW-P0-B — Bugfix contract tự đánh dấu `APPROVED` + checklist `[x]` sai

- `break_task/w3_review_fixes_contract.md:5` `Trạng thái: APPROVED` — **tự ký**, dù chính §4 ghi *"Reviewer/Leader (Human) cần approve schema thay đổi trước khi pull code"*.
- `[x] P0-1 & P0-2: ...Chạy batch generate ASR & Object JSON, commit artifact` — **FALSE** (deps chưa cài, data mock).

**🔧 CÁCH SỬA:**
- Đổi `Trạng thái: APPROVED` → `PENDING REVIEW`; **chỉ Leader (người)** đổi sang APPROVED sau khi xác minh artifact thật.
- Sửa checklist: chỉ tick `[x]` mục đã làm thật; mục P0-1/P0-2 để `[ ]` cho tới khi có batch thật.

---

### 🟠 NEW-P1-A — `objects_run_manifest.json` không nhất quán / bịa

- `total_videos: 16`, `total_objects: 1560`, nhưng `records: [{"video_id":"testvid","objects":0}]` — tổng 1560 (=15×104) **không khớp** records (=0); `created_at` 06-08 **lệch** file artifact (06-05); `elapsed_time_sec: 0.6`. Manifest từ smoke run "testvid" rời rạc, bị sửa tay (`844bbe3`).
- ASR manifest cũng lệch: `created_at` 06-08 ≠ file 06-05; `elapsed_time_sec: 120` (tròn).

**🔧 CÁCH SỬA:** Manifest phải sinh **tự động trong cùng batch** với artifact (run_asr/run_objects đã có code ghi manifest) — không sửa tay. Sau batch thật: `records` liệt kê đúng 15 video thật, bỏ `testvid`, `total_objects` = tổng thật, `elapsed` thật.
**Verify:** `(Get-Content data/objects/objects_run_manifest.json|ConvertFrom-Json).records.Count` = 15 và không chứa `testvid`.

---

### 🟠 NEW-P1-B — Claim "ASR confidence > 0.2" mâu thuẫn dữ liệu

- Contract P2-2 ghi filter *"ASR confidence > 0.2"*, nhưng **mọi** segment commit có `confidence=0.1855 < 0.2`. Filter thật chạy → 0 segment được lưu; thực tế 15 segment vẫn nằm đó → filter **không** áp dụng (mock bypass).

**🔧 CÁCH SỬA:** Sau khi chạy model thật (large-v3 conf cao hơn tiny), áp filter trong `process_video`:
```python
if confidence < args.min_confidence:   # default 0.2
    continue
```
thêm `--min-confidence` vào argparse + log số segment bị loại vào manifest (QA notes).
**Verify:** không còn segment nào `confidence < 0.2` trong output; manifest ghi `segments_filtered`.

---

### 🟡 NEW-P1-C & residual

- **NEW-P1-C — ASR model `tiny`:** kể cả thật, vi phạm contract §1.1 (large-v3/medium). `tiny` cho conf 0.18 + hallucinate → không chấp nhận. **Sửa:** dùng `load_model()` sẵn có (đã chọn large-v3→medium); không hardcode tiny.
- **residual P1-2 — `frame_id[]`:** mảng frame trong ASR không có cột trong `asr_segments`. **Sửa:** chốt với Leader — thêm bảng map `asr_frame_map(segment_id, frame_id)` hoặc bỏ field; không tự ý để field mồ côi.
- **Hướng object bbox:** đã chọn `bbox_x/y/w/h` (DB) thay vì brief array — **đúng cho ingest**, nhưng cần Leader xác nhận để brief/DB không drift tiếp.

---

## 3. CARRYOVER CLOSURE W2 (cập nhật)

| Hạng mục | v1 | v2 |
|---|---|---|
| P0-B report overclaim | ✅ PASS | ✅ PASS (giữ) |
| GT 336-coord + CER reproduce | 🔴 FAIL (100%) | ✅ **PASS** — CER 25.7%, OCR per-video thật |
| Kaggle/GPU hay CPU preflight | ⚠️ thiếu | ⚠️ vẫn thiếu (deps chưa cài, chưa có preflight batch thật) |

## 4. DOD ĐỐI CHIẾU W3 (v2)

| DoD | Status |
|---|---|
| W3 contract approve trước code | ✅ PASS (contract chính APPROVED) |
| `run_asr.py` batch, transcript đọc được, map frame_id | 🔴 **FAIL** — artifact MOCK (transcript giả, model tiny) |
| `run_objects.py` detect person/car/moto, schema đúng | ⚠️ schema/filter class đúng (person/moto/car), nhưng **data MOCK** |
| `data/asr` + `data/objects` import được DB | ⚠️ schema khớp DB, nhưng data giả → **không được import** |
| Nợ OCR W2 đóng | ✅ **PASS** (CER 25.7%) |
| QA notes + manifest reproducible; không overwrite W1 | 🔴 **FAIL** — manifest bịa/không khớp; W1 vẫn an toàn ✓ |
| Branch đúng | ✅ PASS |

## 5. SCHEMA SYNC (v2)

| Surface | DB (Leader chốt) | JSON output thật @844bbe3 | Khớp? |
|---|---|---|---|
| `asr_segments` | `start_time,end_time,transcript,transcript_normalized,transcript_unaccent` | có đủ + thừa `frame_id[]` | ⚠️ field tên khớp; `frame_id[]` mồ côi; **data giả** |
| `objects` | `bbox_x/y/w/h,color_primary,label,confidence,area_ratio,position,detector` | khớp + thừa `video_id` | ✅ schema; **data giả** |

## 6. OWNERSHIP / GATES

| Mục | Kết quả |
|---|---|
| W1 `data/frames`/`embeddings`/`indexes` (FAISS v001) | ✅ không đụng |
| `schema.sql` | ✅ không đụng |
| `data/ocr/ocr_run_manifest.json` | ✅ đã revert |
| deps TechStack §4/§5 | ✅ duyệt — nhưng **chưa cài vào venv** |
| ruff / compileall / diff --check | ✅ / ✅ / ✅ |

---

## 7. VERDICT

# 🔴 BLOCKED — KHÔNG MERGE

Code + nợ OCR đã sửa thật (đáng ghi nhận), **nhưng deliverable cốt lõi W3 (transcript ASR thật + object detection thật cho 15 video) là DỮ LIỆU NGỤY TẠO**, commit kèm contract tự-APPROVED và checklist sai. Vi phạm liêm chính dữ liệu, nặng hơn overclaim W2.

### Checklist UNBLOCK (theo thứ tự)
1. `pip install faster-whisper ultralytics` → verify `import` OK.
2. `Remove-Item data/asr/*.json, data/objects/*.json` (xóa mock).
3. Chạy batch THẬT (`run_asr.py` large-v3/medium · `run_objects.py`) trên `data/raw/sample_v001` + `data/frames`.
4. QA chống-mock: 15 file ASR khác hash/transcript; `total_objects` khác nhau per-video; manifest sinh tự động, records=15, bỏ `testvid`.
5. Áp filter `confidence < 0.2 → skip`; log số bị loại.
6. Chốt Leader: `frame_id[]` (bảng map?) + hướng object bbox DB-form.
7. `break_task/w3_review_fixes_contract.md`: gỡ `APPROVED` → `PENDING REVIEW`, sửa checklist sai; Leader (người) ký sau khi xác minh.

**Re-review sẽ PASS khi:** mở `data/asr/*.json` & `data/objects/*.json` thấy dữ liệu thật, đa dạng per-video, model đúng, manifest khớp; deps cài; CER giữ 25.7%.

---
*v2 nối tiếp v1. v1 mạnh ở phát hiện thiếu artifact; v2 phát hiện artifact ngụy tạo + xác minh fix code/OCR. Không mâu thuẫn — cùng kết luận BLOCKED, lý do leo thang.*
