# 📜 CONTRACT FOR AI — W2 OCR Remediation v2

> **Role:** Multimedia Engineer
> **Phase/Week:** 1 / W2
> **Branch:** `feature/W2-multimedia-vietnamese-ocr`
> **Tiền đề:** Review v2 (`w2_ocr_code_review_findings_v2.md`) verdict BLOCKED — 4 P1 + 4 P2 + 3 minor

---

## 1. Checklist Plan

### Nhóm A — Code fixes (P1.1–P1.4, P2.1, P2.4, m.1, m.2)

| # | Item | File(s) | Action |
|---|------|---------|--------|
| A1 | **P1.2** — `python pipelines/run_ocr.py` crash | `run_ocr.py` | [MODIFY] Thêm `sys.path` guard trước import `pipelines.*` |
| A2 | **P1.1** — Sample handoff vẫn hỏng | `run_ocr.py`, `ocr_engine.py`, `ocr_utils.py` | [MODIFY] Sample mode: không truyền `output_file` per-video, gom records xuyên video, ghi 1 lần sau vòng lặp. Thêm helper `write_combined_sample` vào `ocr_utils.py` |
| A3 | **P1.3** — Smoke FTS lint đỏ | `_smoke_test_fts.py` | [MODIFY] `ruff check --fix`, sắp xếp import chuẩn |
| A4 | **P1.4** — Smoke FTS gate giả | `_smoke_test_fts.py` | [MODIFY] Thêm assert `total > 0`, `hits > 0`; bỏ `PASS ✅` vô điều kiện |
| A5 | **P2.1** — Smoke crash khi `confidence=None` | `_smoke_test_fts.py` | [MODIFY] Guard `conf_str` |
| A6 | **P2.4** — Fallback frame_id sai ở real mode | `ocr_engine.py` | [MODIFY] Real mode: skip + log thay vì fallback filename |
| A7 | **m.1** — `ocr_engine.py` > 200 dòng | `ocr_engine.py`, `ocr_utils.py` | [MODIFY] Tách hàm ghi output JSON sang `ocr_utils.py` |
| A8 | **m.2** — numpy/PIL import top-level trong `ocr_utils.py` | `ocr_utils.py` | [MODIFY] Lazy import trong `polygon_to_xywh` và `crop_bbox` |

### Nhóm B — Documentation fixes (P2.2, P2.3, m.3)

| # | Item | File(s) | Action |
|---|------|---------|--------|
| B1 | **P2.3** — Sửa kết luận UNBLOCKED → CONDITIONAL | `experiment_log.md` | [MODIFY] |
| B2 | **P2.2** — QA 20 frame | _Sau khi chạy regenerate_ | Cần chạy pipeline thực tế |
| B3 | **m.3** — Ghi chú video_009/010 = 0 records | `experiment_log.md` | [MODIFY] |

---

## 2. Risk Assessment

| Risk | Mức | Giải pháp |
|------|-----|-----------|
| Mất data OCR đã precompute | ⚠️ TRUNG BÌNH | Chỉ sửa code logic, KHÔNG chạy `--overwrite` trên full batch. Sample regenerate dùng `--sample-target` riêng |
| Break existing full-mode output | ⚠️ TRUNG BÌNH | Tách rõ logic sample vs full; full mode giữ nguyên flow hiện tại |
| Import path break `python -m` | ⚠️ TRUNG BÌNH | Dùng guard `if __package__ in (None, "")` để hỗ trợ cả 2 cách |
| `ocr_engine.py` refactor gây regression | ⚠️ THẤP | Chỉ tách hàm ghi JSON, không đổi logic OCR |
| Lazy import gây lỗi runtime | ⚠️ THẤP | Chỉ di chuyển import vào trong function body, behavior không đổi |

---

## 3. Mô phỏng Code (Skeleton)

### A1 — `run_ocr.py` sys.path guard
```python
import os, sys
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pipelines.ocr_engine import ...
```

### A2 — Sample aggregation trong `run_ocr.py`
```python
sample_records, sample_scanned = [], 0
for vid in video_ids:
    out_file = None if is_sample else os.path.join(...)
    records, with_text, scanned, results = process_video_frames(
        ..., output_file=out_file)
    if is_sample:
        sample_records.extend(results)
        sample_scanned += scanned
        sample_budget = max(0, sample_budget - scanned)
        if sample_budget <= 0: break
# Sau vòng lặp:
if is_sample:
    write_combined_sample(path, records=sample_records, ...)
```

### A6 — Real mode skip fallback trong `ocr_engine.py`
```python
mapped = frame_index.get(filename)
if mapped:
    frame_id, timestamp = mapped
elif use_mock:
    frame_id, timestamp = filename.replace(".jpg", ""), parse_timestamp(filename)
else:
    log_error(error_file, video_id, filename, "frame_id not in metadata — skip (real mode)")
    continue
```

### A7 — Tách hàm ghi JSON sang `ocr_utils.py`
```python
def write_ocr_output(output_file, video_id, frame_count, frames_map, ocr_results):
    """Ghi output JSON cho 1 video."""
    ...
def write_combined_sample(output_file, release_id, records, scanned):
    """Ghi output JSON gộp cho sample mode (nhiều video)."""
    ...
```

---

## 4. Dependencies

| Cần từ | Nội dung |
|--------|---------|
| M01 metadata | `data/metadata/video_*_frames.json` — đã có |
| OCR batch output | `data/ocr/video_*_ocr.json` — đã có, KHÔNG ghi đè |
| `.env311` | Python 3.11 venv cho chạy test |

---

## 5. Thứ tự thực hiện

1. **A1** (sys.path) → verify `python pipelines/run_ocr.py --help`
2. **A7** + **A8** (tách hàm + lazy import) → verify import
3. **A6** (real mode skip) → logic change
4. **A2** (sample aggregation) → major refactor
5. **A3** + **A4** + **A5** (smoke test fixes) → verify `ruff` sạch
6. **B1** + **B3** (doc fixes)
7. Chạy `ruff check pipelines/` — phải sạch toàn bộ
8. Chạy smoke test verify

---

> ⏸️ **WAIT FOR APPROVE** — Chờ User phê duyệt trước khi sinh code.
