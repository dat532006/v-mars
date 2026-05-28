# 📄 CONTRACT / RE-REVIEW #6: OCRV3 ARTIFACT VERIFIED — UNBLOCK PENDING

> **Role:** Multimedia Engineer · **Phase/Week:** 1 / W2
> **Branch:** `feature/W2-multimedia-vietnamese-ocr` @ `d964404`
> **Reviewer:** Leader · **Verify:** mở `C:\Users\Admin\Downloads\OCRV3.zip`, chạy `eval_ocr_cer.py` trên artifact với GT bundled
> **Verdict:** 🟢 **CONDITIONAL → READY FOR UNBLOCKED** — sau khi dọn 1 mục GT-coord (xem §3.1).

---

## 0. TÓM TẮT

Lần này **thực chất**. Test-leakage gazetteer đã được gỡ đúng (verify độc lập: **0% overlap** với GT), sample handoff đã chạy được, CER **honest 25.7%** reproducible bằng artifact. Pipeline sạch (ruff, ≤200 dòng, có backup, dead code đã gỡ). Chỉ còn **1 việc dọn** (repo GT lệch hệ toạ độ với artifact đang chạy) + 2 minor → là UNBLOCKED chính thức.

---

## 1. ✅ VERIFY ĐỘC LẬP TRÊN OCRV3.ZIP

Tôi giải nén `OCRV3.zip` (28/5 06:11), chạy `eval_ocr_cer.py` với GT **bundled trong zip** (cùng hệ toạ độ artifact 336x336) — kết quả khớp y log:

| Mục | Số đo độc lập | Khớp claim Multimedia |
|---|---|---|
| Average **CER raw** | **25.7%** | ✅ |
| Average **CER corrected** | **25.7%** | ✅ |
| Average **WER corrected** | **46.4%** | ✅ |
| Gap raw↔corrected | **0.0%** | ✅ → gazetteer KHÔNG gánh metric (chứng minh hết leakage L1) |
| Sample handoff (L3) | `release_id=sample_v001`, 107 records / 66 frames_w_text / 100 scanned / **3 video** | ✅ Đa video, đủ ≥100 frame |
| Engine routing (L4) | 680 paddleocr_rec / 220 vietocr (24.4% VietOCR) | ✅ |
| Backup `_backup_v0` | có | ✅ data safety |
| GT-artifact self-consistent | zip bundle cả GT + artifact cùng hệ 336-coord | ✅ reviewer reproducible |
| Hygiene | `ruff` All checks passed; mọi file ≤200 dòng (ocr_cascade 90, ocr_utils 174, ocr_engine 198, ocr_postcorrect 146, eval_ocr_cer 196) | ✅ |

**Credit:** việc bundle GT + artifact trong cùng zip là practice tốt — reviewer reproduce được ngay mà không cần đoán hệ toạ độ.

---

## 2. ✅ CÁC FIX TRƯỚC ĐÓ ĐỀU ĐÓNG ĐÚNG

| Findings cũ | Trạng thái OCRV3 |
|---|---|
| **L1** Gazetteer = answer key | ✅ Sạch: script kiểm overlap = 0, gap CER raw/corrected = 0% |
| **L2** Postcorrect làm hỏng | ✅ Guard `first-char + ratio ≤ 0.30` (`ocr_postcorrect.py`) — `HOATET→HOTEL` đã bị chặn |
| **L3** Sample handoff rỗng | ✅ 107 records / 100 frames / 3 video / release_id đúng (verify trên zip) |
| **L4** Routing Latin | ✅ Refined: Latin conf≥0.95→Paddle, <0.95→VietOCR retry; non-Latin→VietOCR |
| **L5** UNBLOCKED overclaim | ✅ Log entry dùng "CONDITIONAL → gần UNBLOCKED" honest |
| **M1** Dead code merge_boxes | ✅ Đã xoá (`ocr_cascade.py` còn 90 dòng) |

---

## 3. 🟡 CÒN LẠI (1 cleanup + 2 minor)

### 3.1 — Repo GT lệch hệ toạ độ với artifact đang chạy *(việc duy nhất chặn UNBLOCKED)*
**Ở đâu:** `data/eval/ocr_ground_truth.jsonl` (repo) vs `OCRV3.zip:ocr_ground_truth.jsonl` (artifact).

**Bằng chứng:**
```
REPO GT:  {"frame_id": "video_003_f0005", "bbox": [1089, 128, 186, 47], ...}   # HD coords
ZIP GT:   {"frame_id": "video_003_f0005", "bbox": [286, 60, 49, 22],   ...}   # 336 coords
artifact: bbox=[99, 68, 92, 28]   # 336 coords (frame 336x336)
```
Repo GT đã pre-emptively rescale sang full HD (commit `d964404`) **trước** khi M01 HD chạy thật → frames trên đĩa vẫn 336x336 + OCRV3 cũng 336-coord. **Hệ quả:** ai chạy `eval_ocr_cer.py` từ repo state hiện tại (không dùng GT của zip) → IoU=0 toàn bộ → **CER 100% giả**, hiểu nhầm pipeline hỏng.

**Vì sao phải sửa:** review/CI reproduce phải dùng repo GT làm source of truth. Nếu repo GT không khớp artifact đang chạy → mọi đánh giá tự động sai.

**Cách sửa (đề xuất phương án A — nhanh, không phá downstream):**
```bash
# Revert repo GT về 336-coord (đồng bộ với artifact đang chạy)
unzip -p C:/Users/Admin/Downloads/OCRV3.zip ocr_ground_truth.jsonl > data/eval/ocr_ground_truth.jsonl
git diff data/eval/ocr_ground_truth.jsonl   # verify đã về 336-coord
```
Sau đó: `python pipelines/eval_ocr_cer.py` từ repo phải cho CER 25.7% (khớp log).

> Phương án **B** (re-run M01 HD → re-gen frames → re-run M02 embeddings + M03 OCR → ship HD) là **scope lớn**, ảnh hưởng Retrieval (FAISS index cần rebuild). Đẩy sang task W3 riêng, **không reopen W2**.

### 3.2 — Docstring `needs_vietocr` lệch code (minor doc bug)
**Ở đâu:** `pipelines/ocr_cascade.py` (function `needs_vietocr`).
**Lỗi:** docstring viết `>= 0.8` nhưng code thực `>= 0.95`. Người đọc hiểu sai hành vi routing.
**Cách sửa:**
```python
def needs_vietocr(paddle_text, conf):
    """
    Re-review #5 L4 refined: Latin routing with confidence gate.
    - Latin text + high confidence (>=0.95) -> PaddleOCR (genuinely Latin)
    - Latin text + low confidence (<0.95) -> VietOCR retry (likely Vietnamese
      that PaddleOCR stripped diacritics from, e.g. "HONGTUTES" for "HÙNG THỊ THU")
    - Non-Latin text -> always VietOCR
    """
    ...
```

### 3.3 — Trade-off: gazetteer mất brand-correction *(note, không bắt fix ngay)*
**Hiện trạng:** để đạt 0% GT-overlap nghiêm ngặt, đã xoá `VINFAST` và `HÀN QUỐC` khỏi gazetteer. Hệ quả: artifact ghi `VIHFAST` không được correct về `VINFAST` → user search "vinfast" sẽ trượt frame VinFast logo. Tương tự `HÀN QUỐC`.

**Vì sao đáng ghi:** retrieval thực tế **cần** brand-correction; "0% overlap" là yêu cầu của EVAL không phải của RETRIEVAL.

**Cách giải sau (đề xuất, không chặn W2):** tách 2 tầng:
- **Tier A — eval-clean gazetteer:** generic NE đời thực không trùng GT (dùng trong `correct_text_tokens` + đo CER).
- **Tier B — retrieval brand list:** `VINFAST`, `HÀN QUỐC`, `UBND`, `VTV`... áp ở tầng **indexing/retrieval** (BM25/FTS expansion / synonyms), KHÔNG ở OCR post-correct. Eval OCR vẫn sạch; retrieval vẫn được brand-correct.

Để follow-up phase W3 (Retrieval expansion). W2 nhận trade-off hiện tại.

---

## 4. 📊 ĐO LƯỜNG CHẤT LƯỢNG CUỐI W2 (HONEST)

| Metric | Giá trị | Đánh giá |
|---|---|---|
| CER raw | 25.7% | Trung bình ~1/4 ký tự sai — hợp lý cho VN OCR trên frame 336x336 |
| CER corrected | 25.7% | = raw → gazetteer trung thực |
| WER corrected | 46.4% | Cao do nhiều token bị tách/ghép sai |
| Pass+Partial QA 20-frame | 80% | Honest (không gaming) |
| Sample handoff usability | OK | Retrieval import được |
| 4 Fail chính | Cầu Gỗ / CHỢ HOA TẾT / biển / TRÀ BÍ ĐAO | **Giới hạn model + chất lượng frame** (box nhỏ, text mờ, frame transition) — không phải bug pipeline |

→ Chất lượng đủ tốt cho handoff. Phần còn lại là **bài toán cải thiện model/keyframe** (multi-frame voting, full HD M01, VietOCR vgg_transformer + GPU) → task W3 riêng.

---

## 5. ✅ ACCEPTANCE ĐỂ UNBLOCKED CHÍNH THỨC
- [ ] **3.1** Repo GT đồng bộ artifact 336-coord (`eval_ocr_cer.py` từ repo cho CER 25.7%).
- [ ] **3.2** Sửa docstring `needs_vietocr` về `>=0.95`.
- [ ] (Note) **3.3** ghi vào task W3 follow-up (không bắt buộc trong W2).
- [ ] Cập nhật log: đổi verdict cuối từ "CONDITIONAL → gần UNBLOCKED" sang **"UNBLOCKED — CER 25.7% (honest), QA 80%, sample 100/3-video handoff verified"**.

---

## 6. 🧭 GHI CHÚ
- Đây là round đầu tiên metric được reviewer **verify độc lập đúng số liệu** (CER raw/corrected/WER/sample/engine) — credit cho việc bundle GT cùng artifact.
- Sau khi đóng W2, mở **task W3 OCR accuracy** với scope: multi-frame voting, M01 full HD coordinate-stable, VietOCR vgg_transformer + GPU, 2-tier gazetteer (Tier B brand correction ở tầng retrieval).

---
*(Re-review #6 — giao Multimedia 2 việc dọn nhỏ (3.1 + 3.2). Sau đó W2 OCR = UNBLOCKED chính thức.)*
