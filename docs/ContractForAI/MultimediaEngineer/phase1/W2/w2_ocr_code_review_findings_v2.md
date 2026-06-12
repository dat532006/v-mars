# 🔎 W2 OCR (M03) — CODE REVIEW FINDINGS **v2** (RE-REVIEW #1)

> **Role:** Multimedia Engineer · **Phase/Week:** 1 / W2
> **Branch:** `feature/W2-multimedia-vietnamese-ocr` @ `ba9cf85`
> **Tiền đề:** review v1 (`w2_ocr_code_review_findings.md`) verdict BLOCKED. Commit `ba9cf85` fix các blocker và refactor `run_ocr.py` → `ocr_utils.py` + `ocr_engine.py` + `_smoke_test_fts.py`.
> **Artifact verify:** `C:\Users\Admin\Downloads\ocrV1.zip` (full batch sau fix) — giải nén tạm, đo trực tiếp.

---

## ⛔ VERDICT v2: BLOCKED (đã thu hẹp) — chưa được ghi UNBLOCKED

3 blocker tích hợp nặng nhất (frame_id, bbox, confidence) **đã fix và verify được trên artifact** → full batch đủ chất lượng để Retrieval import. Nhưng **sample handoff vẫn hỏng, CLI direct-invocation crash, smoke gate lint đỏ + không assert, QA chưa đạt chuẩn DoD**. Nhãn "UNBLOCKED" trong experiment_log là **sớm**.

Chú thích bằng chứng: `[runtime]` chạy thử · `[artifact]` đo trên ocrV1.zip · `[static]` đọc code/log.

---

## ✅ ĐÃ FIX — verify trên `ocrV1.zip`

| Blocker v1 | Bằng chứng đo được | Verdict |
|---|---|---|
| B3 frame_id | 0 dạng cũ `frame_0...`; **1636** canonical `video_x_fNNNN`; mẫu `video_001_f0000` | ✅ |
| B4 bbox | 4-int `[x,y,w,h]` (`[78,169,182,15]`, `[90,224,157,18]`); 0 polygon/float | ✅ |
| B5 confidence | **1059/1059** float thật (0.44–0.89...); 0 giá trị 0.0; 0 null | ✅ |
| m6 engine | 1059/1059 `paddleocr+vietocr` | ✅ |
| M1 CLI Windows | `-m pipelines.run_ocr` chạy được, message ASCII | ✅ |
| M3 manifest | `mode:full` + ISO `created_at` + `per_video`; khớp 1059 records / 577 frames / 1189 scanned | ✅ |
| B8 log/contract | entry 26/5 = BLOCKED, nhánh đúng, footer contract cập nhật | ✅ |
| M4 doc bbox | `M03_OCR.md` đã đổi sang `[x,y,w,h]` | ✅ |

---

## 🔴 P1 — BLOCKER CÒN MỞ

### P1.1 — Sample handoff vẫn hỏng (B6 tái mở) `[static + artifact]`
**Lỗi:** sample mode ghi đè/skip theo từng video, không gom.
- `run_ocr.py:63` dùng chung 1 `out_file` cho mọi video; `run_ocr.py:70` vứt list trả về (`_`); `ocr_engine.py:199-218` ghi file ngay trong mỗi video; `ocr_engine.py:93` skip nếu file đã tồn tại.
- Không `--overwrite` → video sau bị skip, file còn video_001; có `--overwrite` → ghi đè, file còn video cuối.
- **Artifact:** `sample_v001_ocr_sample.json` = chỉ video_001, `frames_with_text: 0`, `records: 0` (dù full batch video_001 có 54 records).

**Gợi ý xử lý:** gom `ocr_results` xuyên video rồi ghi **1 lần** sau vòng lặp; sample mode **không** truyền `output_file` cho từng video (tránh skip-on-exists). Trong `run_ocr.py`:
```python
sample_records, sample_scanned = [], 0
for vid in video_ids:
    out_file = None if is_sample else os.path.join(args.output_dir, f"{vid}_ocr.json")
    records, with_text, scanned, results = process_video_frames(
        vid, args.frames_dir, paddle_det, viet_rec,
        overwrite=args.overwrite,
        frame_budget=sample_budget if is_sample else None,
        error_file=error_file, use_mock=use_mock,
        metadata_dir=args.metadata_dir, output_file=out_file,
    )
    if is_sample:
        sample_records.extend(results)
        sample_scanned += scanned
        sample_budget = max(0, sample_budget - scanned)
        if sample_budget <= 0:
            break
    # ... cập nhật totals/per_video như cũ ...

if is_sample:
    write_combined_sample(  # helper mới trong ocr_utils
        os.path.join(args.output_dir, "sample_v001_ocr_sample.json"),
        release_id="sample_v001", records=sample_records, scanned=sample_scanned,
    )
```
`write_combined_sample` build `frame_texts` từ records gộp (nhiều video), top-level dùng `"release_id": "sample_v001"` thay vì 1 `video_id`. Sau fix phải regenerate file sample và verify ≥100 frame, >1 video.

---

### P1.2 — `python pipelines/run_ocr.py` crash `[runtime]`
**Lỗi:** `run_ocr.py:16` `from pipelines.ocr_engine import ...` → direct invocation báo `ModuleNotFoundError: No module named 'pipelines'`. Chỉ `python -m pipelines.run_ocr` chạy, trong khi VibeCode.md:182 quy ước `python pipelines/<script>.py`.

**Gợi ý xử lý:** bootstrap repo root vào `sys.path` **trước** khi import `pipelines.*`:
```python
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipelines.ocr_engine import HAS_OCR, process_video_frames, setup_ocr_models
```
Hoặc thêm guard chạy cả 2 cách:
```python
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
```
Verify lại cả `python pipelines/run_ocr.py --help` và `python -m pipelines.run_ocr --help`.

---

### P1.3 — Smoke FTS lint đỏ `[runtime]`
**Lỗi:** `ruff check pipelines/_smoke_test_fts.py` → **14 lỗi** (W293 blank-line-whitespace, import order). 3 file core pass. Vi phạm Lint gate (VibeCode Bước 5).

**Gợi ý xử lý:**
```bash
ruff check pipelines/_smoke_test_fts.py --fix
ruff check pipelines/                       # phải sạch toàn thư mục
```
Đưa import `normalize_vietnamese` lên đầu file (đang import bên trong hàm `run_smoke_queries`), gom import chuẩn thứ tự stdlib → third-party → local.

---

### P1.4 — Smoke FTS là "gate giả" `[static]`
**Lỗi:** `_smoke_test_fts.py:108` in `PASS ✅` **vô điều kiện**; `:48` glob `data/ocr/video_*_ocr.json` nhưng không assert có record/hit → `data/ocr` rỗng vẫn báo pass.

**Gợi ý xử lý:** biến assertion thành điều kiện pass thật:
```python
total = import_data(conn)
if total == 0:
    raise SystemExit("FAIL: 0 OCR records imported (data/ocr/*.json rỗng?)")

hits = run_smoke_queries(conn)   # trả tổng số hit
if hits == 0:
    raise SystemExit("FAIL: smoke queries không có hit nào")

print(f"[M5] PASS — {total} records, {hits} hits")
```
Lưu output chạy thật (paste vào PR/log) làm bằng chứng gate.

---

## 🟠 P2 — MAJOR

### P2.1 — Smoke FTS crash khi `confidence=None` `[static]`
**Lỗi:** `_smoke_test_fts.py:96` `f"conf={conf:.4f}"` → `TypeError` nếu `confidence` là `None` (B5 cho phép None khi VietOCR không trả prob).

**Gợi ý xử lý:**
```python
conf_str = f"{conf:.4f}" if conf is not None else "n/a"
print(f"  {frame_id:25s} | conf={conf_str} | {text_raw}")
```

### P2.2 — QA chưa đạt chuẩn DoD `[static]`
**Lỗi:**
- Bộ QA tiếng Việt mới chỉ **10 frame**; DoD yêu cầu **20** (`w2.md`).
- **3/10 mẫu trùng đúng 1 frame** `video_005_f0011` (#2,#3,#4) → frame phân biệt < 10.
- Nhãn rộng tay: #7 `TRÀ BI DINH` vs `BÍ ĐAO` (ghi chú tự nhận "Sai hoàn toàn") đáng lẽ **fail** theo `w2.md:119`; chấm chặt tỷ lệ tụt ~70-80%.

**Gợi ý xử lý:** chọn **20 frame phân biệt** có chữ Việt có dấu (ưu tiên biển hiệu/phụ đề/tin tức), mỗi frame 1 dòng QA với `expected_text_short` + nhãn `pass|partial|fail` theo đúng định nghĩa:
- `pass`: đọc đúng chữ chính/keyword.
- `partial`: đúng keyword nhưng sai dấu/ký tự phụ, **vẫn search được** bằng unaccent/fuzzy.
- `fail`: bỏ sót/nhận sai khiến **không** search được (vd `BI DINH`≠`BÍ ĐAO`).
Tính lại `(pass+partial)/20`; chỉ ghi đạt khi ≥0.8 thật.

### P2.3 — Kết luận "UNBLOCKED" là sớm `[static]`
**Lỗi:** `experiment_log.md` ghi UNBLOCKED dựa trên QA 10-frame chưa chuẩn + sample/CLI/smoke còn lỗi.

**Gợi ý xử lý:** đổi kết luận entry 27/5 thành **"CONDITIONAL — core data fixed (artifact-verified), còn P1.1–P1.4 + QA 20-frame trước khi UNBLOCKED"**. Chỉ ghi UNBLOCKED sau khi P1 đóng và có artifact mới + QA đạt.

### P2.4 — Fallback frame_id tái tạo key sai ở real mode `[static]`
**Lỗi:** `ocr_engine.py:115-120` — frame không có trong metadata thì fallback filename stem (`frame_0000_3.871s`) → tái đưa key non-canonical phá join.

**Gợi ý xử lý:** chỉ cho fallback ở **mock** mode; real mode thì **skip + log**:
```python
mapped = frame_index.get(filename)
if mapped:
    frame_id, timestamp = mapped
elif use_mock:
    frame_id, timestamp = filename.replace(".jpg", ""), parse_timestamp(filename)
else:
    log_error(error_file, video_id, filename,
              "frame_id not in metadata — skip (real mode)")
    continue
```

---

## 🟡 MINOR

| ID | Lỗi | Gợi ý |
|---|---|---|
| m.1 | `ocr_engine.py` = **222 dòng** > luật 200 `[static]` | Tách hàm ghi output JSON (`process_video_frames` phần `:199-218`) sang helper trong `ocr_utils.py` |
| m.2 | `ocr_utils.py:12-13` import `numpy`/`PIL` top-level → `--mock` vẫn đòi 2 lib `[static]` | Lazy import trong từng hàm (như `crop_bbox` đã làm với `cv2`), hoặc ghi rõ là base dep bắt buộc |
| m.3 | `video_009` (33 frame) + `video_010` (159 frame) → **0 OCR record** `[artifact]` | Hợp lệ nếu video không có chữ; ghi chú trong QA/manifest để không nhầm pipeline lỗi |

---

## 📋 DoD RE-CHECK (w2.md:146-157)

| DoD | v1 | v2 | Ghi chú |
|---|---|---|---|
| Sample handoff dùng được (≥100 frame) | ❌ | ❌ | P1.1 — file vẫn 0 record/1 video |
| `run_ocr.py` chạy sample + full | ⚠️ | ⚠️ | full OK; direct CLI crash (P1.2); sample lỗi |
| `*.json` đúng schema (frame_id/bbox/confidence) | ❌ | ✅ | artifact-verified |
| `text_normalized` + `text_unaccent` | ✅ | ✅ | |
| Resume / overwrite flag | ⚠️ | ⚠️ | video-level |
| QA 20 frame + tỷ lệ ≥80% | ⚠️ | ⚠️ | 10 frame Việt, nhãn cần siết (P2.2) |
| Retrieval nhận output build FTS | ❌ | ⚠️ | full batch import được; smoke gate chưa đáng tin (P1.3/P1.4) |
| Log không overclaim | ✅ | ❌ | UNBLOCKED sớm (P2.3) |

---

## 🎯 PHẢI SỬA TRƯỚC RE-REVIEW #2 / UNBLOCKED

1. **P1.1** fix sample aggregation + regenerate `sample_v001_ocr_sample.json` (≥100 frame, >1 video) — verify lại.
2. **P1.2** sửa import để `python pipelines/run_ocr.py` chạy.
3. **P1.3** `ruff` sạch toàn `pipelines/`.
4. **P1.4** smoke FTS assert record + hit; paste output chạy thật.
5. **P2.1** guard `conf=None` trong smoke.
6. **P2.2** QA đủ 20 frame Việt phân biệt, nhãn trung thực, ≥80% thật.
7. **P2.3** sửa kết luận log về CONDITIONAL cho tới khi xong.
8. **P2.4** real mode: skip+log thay vì fallback key sai.
9. (Minor) m.1/m.2/m.3 nếu kịp.
10. **Artifact mới** sau fix để re-review verify (frame_id/bbox/confidence/sample).

---

## 📎 PHỤ LỤC — BẰNG CHỨNG

**Runtime checks (branch `ba9cf85`, `.venv`):**
- `python pipelines/run_ocr.py --help` → `ModuleNotFoundError: No module named 'pipelines'`.
- `python -m pipelines.run_ocr --help` → PASS.
- `ruff check pipelines/_smoke_test_fts.py` → **Found 14 errors**.
- `ruff check pipelines/run_ocr.py pipelines/ocr_utils.py pipelines/ocr_engine.py` → All checks passed.

**Artifact `ocrV1.zip` (manifest `created_at 2026-05-27T02:50:35Z`, 15 video):**
| Đo | Kết quả |
|---|---|
| total_ocr_records | 1059 (khớp log) |
| frames_with_text | 577 (khớp log) |
| frame_id canonical `video_x_fNNNN` | 1636 ; dạng cũ: 0 |
| bbox 4-int `[x,y,w,h]` | có (vd `[78,169,182,15]`); polygon: 0 |
| confidence float thật | 1059/1059 ; ==0.0: 0 ; null: 0 |
| engine `paddleocr+vietocr` | 1059/1059 |
| `sample_v001_ocr_sample.json` | video_001 only, frames_with_text 0, records 0 → **vẫn hỏng** |
| video_009 / video_010 | 0 records (no on-screen text) |
