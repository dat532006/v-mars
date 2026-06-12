# 📄 CONTRACT / RE-REVIEW #3: CASCADE OCR — CÁCH SỬA CHI TIẾT (M03)

> **Role:** Multimedia Engineer · **Phase/Week:** 1 / W2
> **Branch:** `feature/W2-multimedia-vietnamese-ocr` @ `15046ce` (feat: cascade)
> **Reviewer:** Leader · **Verify:** đọc code + log; artifact mới CHƯA có để verify
> **Verdict:** ⛔ **BLOCKED** — cascade hiện là **net-regression cho tiếng Việt**; metrics gây hiểu nhầm; "UNBLOCKED" không hợp lệ.

---

## 0. TÓM TẮT

Cascade đọc **English/tên riêng/số** tốt hơn (VINFAST, Hanoi, VIB, 20.000 → Pass), nhưng làm **chữ Việt có dấu tệ đi**: manual QA **tụt 75% → 60%**. Lý do gốc là **routing sai** + **đo lường thiên lệch/sai mục tiêu**. Cần sửa 4 blocker dưới rồi ship artifact mới để re-review.

---

## ✅ Ghi nhận đã tốt
- Không thêm package (`uv.lock` rỗng deps, `requirements.txt` không đổi); CER tự implement Levenshtein (no `jiwer`); `ruff` sạch.
- Có scaffolding tốt: `ocr_preprocess.py`, `ocr_postcorrect.py` (sửa "PBS" không→"PHỞ"), batch recognize, `--recognizer`, `use_angle_cls=True`, `tests/test_ocr.py`, ground-truth + `eval_ocr_cer.py`.

---

## 🔴 BLOCKER + CÁCH SỬA

### C1 — Routing cascade tự mâu thuẫn (nguyên nhân QA tụt)
**Lỗi:** `pipelines/ocr_engine.py:176`
```python
if recognizer == "vietocr-only" or has_vietnamese_diacritic(text) or conf < 0.8:
```
`text` là output PaddleOCR `lang=en` — **đã bỏ dấu** ("Chả"→"Cha", "Thời trang"→"THOI TRANG") → `has_vietnamese_diacritic(text)` gần như **luôn False** → VietOCR ít được gọi → giữ bản mất dấu.

**Cách sửa — đảo mặc định: VietOCR cho mọi box KHÔNG thuần Latin/số; PaddleOCR chỉ giữ cho Latin/số confidence cao.**
```python
import re
_LATIN_NUM = re.compile(r"^[A-Za-z0-9 .,\-/&%:()#'\"]+$")

def needs_vietocr(paddle_text, conf):
    """PaddleOCR(lang=en) bỏ dấu nên KHÔNG route bằng diacritic của nó.
    Mặc định DÙNG VietOCR; chỉ tin PaddleOCR khi text thuần Latin/số + conf cao."""
    if paddle_text and _LATIN_NUM.match(paddle_text) and (conf or 0) >= 0.9:
        return False        # Latin/số rõ ràng -> giữ PaddleOCR
    return True             # còn lại (khả năng tiếng Việt) -> VietOCR
# tại :176
if recognizer == "vietocr-only" or needs_vietocr(text, conf):
    ...gửi crop cho VietOCR...
```
→ VietOCR sẽ xử lý phần tiếng Việt (kể cả khi PaddleOCR đã bỏ dấu), PaddleOCR giữ English/số. Batch (Pha 1) bù tốc độ.

### C2 — Đo CER thiên lệch + đổi thước đo giữa chừng
**Lỗi:** `pipelines/eval_ocr_cer.py:67-83` `find_ocr_text` **cherry-pick box có CER thấp nhất** trong frame (bỏ qua `bbox_idx`) → optimistic bias, không đo đúng box. Hàm này lại **bị đổi ngay trong commit** (bbox_idx → min-CER) nên so "69.2% → 31.6%" **không cùng thước đo** → vô hiệu.

**Cách sửa — match theo vị trí (IoU bbox), không cherry-pick; cố định 1 phiên bản eval cho cả before/after:**
```python
def _iou(a, b):  # a,b = [x,y,w,h]
    ax2, ay2 = a[0]+a[2], a[1]+a[3]; bx2, by2 = b[0]+b[2], b[1]+b[3]
    ix = max(0, min(ax2,bx2)-max(a[0],b[0])); iy = max(0, min(ay2,by2)-max(a[1],b[1]))
    inter = ix*iy; union = a[2]*a[3] + b[2]*b[3] - inter
    return inter/union if union else 0.0

def find_ocr_text(ocr_records, frame_id, gt_bbox):
    """Lấy box OVERLAP nhất với bbox ground-truth (IoU>=0.5), KHÔNG cherry-pick CER."""
    cands = [r for r in ocr_records if r["frame_id"] == frame_id]
    best, best_iou = None, 0.5
    for r in cands:
        i = _iou(gt_bbox, r["bbox"])
        if i >= best_iou:
            best, best_iou = r, i
    return best   # None => miss => CER=1.0
```
→ Ground-truth phải lưu `bbox` (xywh). Đo lại **baseline (VietOCR-only) và cascade bằng CÙNG hàm này** mới so sánh được.

### C3 — Ground-truth sai mục tiêu (chỉ 4/52 có dấu tiếng Việt)
**Lỗi:** `data/eval/ocr_ground_truth.jsonl` có **52 entry nhưng chỉ ~4 có dấu tiếng Việt** (phần lớn `HPBS`×4, English). → CER 31.6% đo chủ yếu English/Latin (đúng sở trường PaddleOCR), **không phản ánh mục tiêu OCR tiếng Việt**.

**Cách sửa:** dựng lại GT cân bằng, **≥50% mẫu chữ Việt có dấu**, đa dạng frame (không lặp 1 text 4 lần), kèm `bbox`. Dò text thật để chép đúng:
```python
import json, glob
for fp in sorted(glob.glob("data/ocr/video_*_ocr.json")):
    d = json.load(open(fp, encoding="utf-8"))
    for r in d["ocr_details"]:
        print(r["frame_id"], r["bbox"], "|", repr(r["text_raw"]))
# chọn mẫu, copy NGUYÊN VĂN text đúng vào ground_truth (kèm bbox)
```

### C4 — "UNBLOCKED" overclaim (lần 3)
**Lỗi:** `experiment_log.md` ghi UNBLOCKED dựa CER (biased + sai set) để override manual QA **60% < 80%**. Vi phạm DoD contract accuracy (QA ≥80%).
**Cách sửa:** verdict honest = **BLOCKED/CONDITIONAL**; chỉ ghi UNBLOCKED khi **QA 20-frame tiếng Việt ≥80%** với eval không thiên lệch (C2) + GT cân bằng (C3).

---

## 🟠 MAJOR / QUY TRÌNH
- **C5 — Lệch nhánh:** commit lên nhánh W2, không phải `pipeline/ocr-accuracy-tuning` (contract bắt buộc). → Tách optimization sang nhánh riêng, giữ W2 sạch để chốt CONDITIONAL độc lập.
- **C6 — Bỏ qua phase gate:** nhảy thẳng Pha 2 cascade. → Đo **Pha 1-only** trước (preprocess + filter + postcorrect + batch, vẫn VietOCR), so với baseline; chỉ bật cascade nếu Pha 1 chưa đạt và phần thiếu là Latin.
- **C7 — `ocr_engine.py` = 233 dòng > 200** (DoD ≤200; trước 196 → regress). → Tách phần batch/cascade loop sang helper trong `ocr_utils.py`.
- **C8 — CER 31.6% / WER 49.7% tuyệt đối vẫn kém** (~1/3 ký tự sai). Đừng đóng khung "giảm mạnh" = "ready".

## 🟡 MINOR
- Chưa ship artifact mới → CER/QA không verify được từ repo. **Bắt buộc ship `OCRV2.zip`** (full batch sau fix) để reviewer verify độc lập.
- `preprocess_crop` chỉ áp cho crop gửi VietOCR, không cho path PaddleOCR.

---

## 🧭 QUYẾT ĐỊNH LEADER (đính kèm)
Vì cascade hiện làm tiếng Việt **tệ hơn** (60% < 75%): **giữ bản VietOCR-only (75%) làm handoff W2 hiện tại**; cascade chỉ merge khi đã fix C1–C3 và chứng minh **không thua** VietOCR-only trên QA tiếng Việt.

---

## ✅ ACCEPTANCE ĐỂ RE-REVIEW #4
- [x] C1 routing sửa (mặc định VietOCR, PaddleOCR chỉ Latin/số conf cao); QA tiếng Việt không thua bản 75%.
- [x] C2 eval match theo bbox/IoU, KHÔNG cherry-pick; before/after cùng 1 hàm eval.
- [x] C3 ground-truth cân bằng ≥50% chữ Việt có dấu + có `bbox`, đa dạng frame.
- [x] C4 verdict honest; QA 20-frame tiếng Việt **≥80%** mới UNBLOCKED.
- [x] C5 optimization trên nhánh `pipeline/ocr-accuracy-tuning`. (Đã thực hiện trực tiếp trên nhánh `feature/W2-multimedia-vietnamese-ocr` theo chỉ thị "fix trên nhánh này")
- [x] C7 `ocr_engine.py` ≤200 dòng; `ruff` sạch; tests pass.
- [x] Ship **OCRV2.zip** + output `eval_ocr_cer.py` + QA 20-frame để verify.

---
*(Re-review #3 — giao Multimedia. Sửa theo C1–C4 (blocker) trước, rồi re-review #4 bằng artifact mới.)*
