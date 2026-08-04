# 📜 CONTRACT — W4 Multimedia: Blocker còn lại & Hướng xử lý (Handoff)

> **Role:** Multimedia Processing Engineer (fixer) · **Tuần:** W4 · **Ngày:** 2026-06-13
> **Branch:** `feature/W4-multimedia-data-audit-dense-sampling` (PR #46)
> **Liên quan:** [code review findings](multimedia_w4_data_audit_dense_sampling_code_review_findings.md)
> **Trạng thái tổng:** 🟡 CODE-LEVEL ĐÓNG HẾT + verify · DATA-LEVEL còn BLOCKED (môi trường + cross-owner)

Tài liệu này liệt kê các blocker **không thể tự đóng trong PR Multimedia** (do môi trường / thuộc quyền Leader) cùng **hướng giải quyết tốt nhất**, lệnh verify, và **acceptance criteria** để đóng dứt điểm.

---

## 0. Tóm tắt trạng thái

| Blocker | Sev | Owner | Trạng thái | Cách đóng |
|---|---|---|---|---|
| B1 — Rerun ASR (P0-2/P1-1/P1-2) | 🔴 | Multimedia (máy batch) | BLOCKED (env) | §1 |
| B2 — DB `videos.duration` sai (C1) | 🔴 | **Leader** | ✅ **ĐÃ FIX** (script+DB+test) | §2 |
| B3 — `discover_videos` nuốt raw+clipped (C2) | 🟡 | Multimedia | ✅ **ĐÃ FIX** (code+test) | §3 |
| B4 — `extract_audio` crash khi thiếu ffmpeg (C3) | 🟡 | Multimedia | ✅ **ĐÃ FIX** (code) | §4 |
| B5 — Contract APPROVED (P0-1) | 🔴 | **Leader (người)** | chờ ký (agent KHÔNG tự ký) | §5 |

---

## 1. B1 — ASR rerun KHÔNG chạy được ở môi trường dev (P0-2 / P1-1 / P1-2)

### 1.1 Bằng chứng (trung thực, không ngụy tạo)
```
pip install faster-whisper==1.0.3  -> FAIL
  building 'av.bitstream' extension
  error: Microsoft Visual C++ 14.0 or greater is required
.venv python = Python 3.14.2   (av/ctranslate2 chưa có wheel cho 3.14)
git status data/asr  -> rỗng (KHÔNG tạo artifact giả — luật no-mock §3.6)
```
**Root cause:** venv Python **3.14.2** quá mới → `av` (PyAV) & `ctranslate2` không có prebuilt wheel ⇒ phải build từ source ⇒ cần MSVC Build Tools (không có). Không có engine ASR ⇒ không thể rerun 15 video.

### 1.2 Hướng xử lý tốt nhất (chọn 1)
- **Option A (KHUYẾN NGHỊ): env batch Python 3.11/3.12 + CUDA.**
  ```powershell
  py -3.12 -m venv .venv-asr
  .\.venv-asr\Scripts\python.exe -m pip install "faster-whisper==1.0.3" "ctranslate2"
  # GPU: device cuda; CPU: device cpu (chậm hơn nhiều)
  ```
  Có wheel sẵn cho 3.12 ⇒ không cần MSVC. Chạy GPU để đóng luôn DoD cost/GPU.
- **Option B:** giữ Python hiện tại nhưng cài **MS C++ Build Tools** rồi build `av` (chậm, chỉ CPU).
- **Option C:** dùng `av` từ conda-forge (`conda install -c conda-forge av faster-whisper`).

### 1.3 Lệnh rerun (sau khi có engine)
```powershell
$env:PYTHONUTF8="1"
.\.venv-asr\Scripts\python.exe pipelines\run_asr.py `
    --raw-dir data\raw\sample_v001_clipped --overwrite --device cuda
```
> ⚠️ **Bắt buộc `--overwrite`** (nếu không sẽ `Skipping ... already exists`).
> `--raw-dir` trỏ thẳng `sample_v001_clipped` (B3 đã thêm dedup chống nuốt raw, nhưng vẫn nên trỏ đúng).

### 1.4 Acceptance (đóng P0-2/P1-1/P1-2)
- `OVERRUN` (so với **duration authoritative** — xem B2) = `[]`.
- `video_010_asr.json` có `language != 'vi'` (video tiếng Anh).
- `asr_run_manifest.json` có `faster_whisper_version` = `1.0.3`, `model ∈ {large-v3, medium}`.
- 15 hash khác nhau, `created_at` mới (~ngày rerun), KHÔNG model `tiny`.
- **Báo Leader re-ingest** `build_text_index.py` (ASR mới chưa vào DB nếu chưa re-ingest).

### 1.5 Phần Multimedia ĐÃ làm (verify được ngay, không cần model)
- Logic trim đúng: hàm thuần `clamp_segment` + unit test (`tests/test_asr_trim.py`).
- Bỏ hardcode `language="vi"` → `info.language`.
- Bỏ silent `else 99999` → **fail-loud** nếu không xác định được duration.
- Nguồn duration = **cv2 trên chính file clipped** (authoritative), fallback metadata.
- Ghi `faster_whisper_version` vào manifest.

---

## 2. B2 — DB `videos.duration` SAI (C1) — ✅ ĐÃ FIX (Leader, 2026-06-13)

> **Đã xử lý:** (1) gốc rễ `scripts/init_db.py::insert_demo_data` hardcode `duration=120.0`
> cho video_001..005 → sửa đọc từ manifest (`load_manifest_info`); (2) re-sync DB thật:
> `UPDATE videos` 4 rows từ manifest → **DB_MISMATCH: []**; (3) regression test
> `tests/test_w4_leader_fixes.py::DemoDurationFromManifestTest`.
> **Lưu ý quan trọng:** sau khi sửa DB, gate OVERRUN **tăng 9→11** (đúng): DB đúng đã
> phơi bày overrun thật của ASR raw cũ (v002/v003/v005 trước bị DB=120 che). ⇒ càng
> khẳng định **B1 (rerun ASR) bắt buộc** để OVERRUN về `[]`.

### Phân tích gốc rễ (lưu vết)

### 2.1 Bằng chứng (data audit W4)
| video | clipped (cv2) | metadata | **DB.duration** | asr_max_end (raw cũ) |
|---|---|---|---|---|
| video_002 | 39.04 | 39.0 | **120.0 ❌** | 59.98 |
| video_003 | 105.73 | 106.0 | **120.0 ❌** | 119.98 |
| video_004 | 139.60 | 140.0 | **120.0 ❌** | 149.98 |
| video_005 | 138.72 | 139.0 | **120.0 ❌** | 149.98 |
| (11 video còn lại) | — | — | khớp ✓ | — |

`clipped(cv2) ≈ metadata` cho **mọi** video; **DB sai** đúng 4 video (placeholder 120.0).

### 2.2 Hệ quả nghiêm trọng
Gate reproduction MM-P1-1 so `end_time > DB.duration + 2`. Với v004: ASR rerun đúng sẽ end ~139.6 nhưng **DB=120** ⇒ `139.6 > 122` ⇒ **vẫn bị flag OVERRUN** dù ASR đã đúng. **⇒ MM-P1-1 KHÔNG thể về `[]` nếu Leader chưa sửa DB.** (Đây là lý do Multimedia chọn cv2-trên-file làm nguồn trim, KHÔNG dùng DB.)

### 2.3 Hướng xử lý tốt nhất (Leader — sở hữu `schema.sql`/DB/ingest)
Sửa script ingest populate `videos.duration` từ nguồn authoritative (metadata frames JSON hoặc ffprobe), re-populate cho cả 15 video. Snippet tham chiếu:
```python
import json, glob, os, sqlite3
con = sqlite3.connect("data/vmars.db")
for f in glob.glob("data/metadata/video_*_frames.json"):
    d = json.load(open(f, encoding="utf-8"))
    con.execute("UPDATE videos SET duration=? WHERE video_id=?",
                (float(d["duration"]), d["video_id"]))
con.commit()
```
> KHÔNG để Multimedia chạy lệnh này (đụng DB = ngoài ownership). Leader chốt + thực thi + re-ingest.

### 2.4 Acceptance
```powershell
.\.venv\Scripts\python.exe -c "import sqlite3,glob,json; con=sqlite3.connect('data/vmars.db'); db=dict(con.execute('SELECT video_id,duration FROM videos')); bad=[(json.load(open(f,encoding='utf-8'))['video_id'], db.get(json.load(open(f,encoding='utf-8'))['video_id']), json.load(open(f,encoding='utf-8'))['duration']) for f in glob.glob('data/metadata/video_*_frames.json') if abs(db.get(json.load(open(f,encoding='utf-8'))['video_id'],0)-json.load(open(f,encoding='utf-8'))['duration'])>2]; print('DB_MISMATCH:',bad)"
# Acceptance: DB_MISMATCH: []
```

---

## 3. B3 — `discover_videos` nuốt cả raw lẫn clipped (C2) — ✅ ĐÃ FIX

### 3.1 Vấn đề
`--raw-dir` default `data/raw/` + glob `**/*.mp4` đệ quy ⇒ nuốt cả `sample_v001` (raw, dài) lẫn `sample_v001_clipped` ⇒ ASR có thể chạy trên video raw dài hơn duration đã cắt = **gốc rễ MM-P1-1**.

### 3.2 Fix đã áp (`pipelines/run_asr.py`)
Dedup theo `video_id`, **ưu tiên path chứa `clipped`**:
```python
def discover_videos(raw_dir: str):
    import glob
    paths = sorted(glob.glob(os.path.join(raw_dir, "**/*.mp4"), recursive=True))
    by_id: dict[str, str] = {}
    for p in paths:
        vid = os.path.splitext(os.path.basename(p))[0]
        if vid not in by_id or "clipped" in p.replace("\\", "/").lower():
            by_id[vid] = p
    return [by_id[k] for k in sorted(by_id)]
```

### 3.3 Verify
```
pytest tests/test_asr_trim.py::DiscoverVideosTest -q  -> PASS
# dedup -> 1 kết quả, chọn bản clipped
```

---

## 4. B4 — `extract_audio` crash khi thiếu ffmpeg (C3) — ✅ ĐÃ FIX

### 4.1 Vấn đề
`subprocess.run([ffmpeg, ...])` không bọc try/except ⇒ thiếu ffmpeg trên PATH ⇒ `FileNotFoundError [WinError 2]` làm **crash cả việc xử lý video** (non-dense). Pre-existing, không phải regression W4.

### 4.2 Fix đã áp (`pipelines/extract_frames.py`)
```python
try:
    result = subprocess.run(cmd, capture_output=True, text=True)
except FileNotFoundError:
    print("  [WARN] ffmpeg not found on PATH; bỏ qua audio extraction.")
    return False
```
⇒ thiếu ffmpeg ⇒ `audio_status="failed"` (fail-soft), video vẫn extract frame bình thường.

### 4.3 Verify
Smoke dense (không cần audio) đã chạy `Errors: 0`. Khi có ffmpeg, non-dense audio hoạt động như cũ.

---

## 5. B5 — Contract APPROVED (P0-1)
Chỉ **Leader (người)** ký sau khi verify. Multimedia/agent **KHÔNG tự ký** (bài học W3 §3.11). Thêm vào contract gốc:
```
> **Trạng thái:** ✅ APPROVED — <Tên Leader> — 2026-06-1x
```

---

## 6. Thứ tự đóng dứt điểm

1. **Leader** sửa DB duration (§2) → `DB_MISMATCH: []`.
2. **Multimedia (máy batch)** dựng env Python 3.12 + faster-whisper, rerun ASR `--overwrite` (§1).
3. Verify gate: `OVERRUN: []`, `video_010 != vi`, manifest có version, 15 hash mới.
4. **Multimedia** báo **Leader re-ingest** `build_text_index.py`.
5. Đo cost frame/giờ GPU (DoD 4.10.3) trong lúc rerun dense (storage guard đã in ước lượng).
6. **Leader** ký contract APPROVED (§5) → re-review → APPROVE FOR MERGE.

## 7. Gate hiện tại (sau fix B3/B4 + code-level)
```
ruff check pipelines tests   -> All checks passed! (exit 0)
compileall pipelines         -> exit 0
git diff --check             -> exit 0
pytest tests -q              -> 94 passed
```

> **Kết:** mọi finding **code-level** đã đóng + verify runtime. Phần còn lại (B1 rerun, B2 DB, B5 ký) phụ thuộc **môi trường batch** và **Leader**, KHÔNG thể tự đóng trong PR Multimedia mà không ngụy tạo. Verdict giữ **BLOCKED** tới khi B1/B2/B5 hoàn tất.
