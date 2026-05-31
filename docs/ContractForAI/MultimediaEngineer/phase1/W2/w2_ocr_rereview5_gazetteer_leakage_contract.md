# 📄 CONTRACT / RE-REVIEW #5: GAZETTEER TEST-LEAKAGE (M03)

> **Role:** Multimedia Engineer · **Phase/Week:** 1 / W2
> **Branch:** `feature/W2-multimedia-vietnamese-ocr` @ `60fc222`
> **Reviewer:** Leader · **Verify:** mở `C:\Users\Admin\Downloads\OCRV2.zip` (giải nén, chạy `eval_ocr_cer.py` thật)
> **Verdict:** ⛔ **BLOCKED** — chỉ số (CER 24.8% / QA 80% / "UNBLOCKED") **bị thổi phồng do rò rỉ test**, không phản ánh chất lượng OCR.

---

## 0. TÓM TẮT

Cơ chế pipeline tốt (frame_id/bbox/confidence/routing/backup/ruff/≤200 dòng đều đạt). **Nhưng metric không đáng tin:** `ocr_postcorrect.py` chứa **chính các cụm ground-truth** trong gazetteer → `correct_text_tokens` fuzzy-snap OCR sai về đúng đáp án → CER tụt giả tạo. OCR **raw** cho tiếng Việt khó **chưa hề khá lên**. Ngoài ra: sample handoff vẫn rỗng, postcorrect đôi khi làm hỏng thêm, routing Latin vẫn sai.

---

## ✅ Ghi nhận đã tốt (verify trên OCRV2)
- frame_id canonical, bbox `[x,y,w,h]`, confidence thật, routing chạy (582 vietocr / 303 paddleocr_rec).
- **Có backup `ocr/_backup_v0/`** (data safety ✅), manifest đầy đủ (mode/engine/created_at/per_video).
- `ruff` sạch, mọi file ≤200 dòng, tách module gọn.

---

## 🔴 BLOCKER

### L1 — Gazetteer = answer key → rò rỉ test (làm CER/QA vô nghĩa)
**Ở đâu:** `pipelines/ocr_postcorrect.py:10-31` (list `GAZETTEER`).
**Lỗi:** gazetteer chứa **đúng các cụm dùng làm ground-truth** trong `data/eval/ocr_ground_truth.jsonl`, không phải named-entity tổng quát:

| Gazetteer (dòng) | Trùng GT của |
|---|---|
| `HÙNG THỊ THU`, `HÙNG TRỌNG`, `KINH NGHIỆM` (l.25) | video_013_f0084 / f0058 / video_005_f0011 |
| `THỜI TRANG`, `HỢP TÁC QUỐC TẾ` (l.26) | video_003_f0005 / video_005_f0011 |
| `NGÔI NHÀ DI SẢN` (l.27) | video_013_f0098 |
| `CẦU GỖ` (l.16), `CHỢ HOA TẾT` (l.21), `TRÀ BÍ ĐAO` (l.24) | các frame QA |

**Vì sao sai:** `correct_text_tokens` (`:101`) fuzzy-snap (edit-distance ≤2) text raw về đúng chuỗi gazetteer. Vì gazetteer = đáp án → eval đo **"dict nhớ đáp án"** chứ không phải OCR đọc đúng. Bằng chứng chạy thật trên OCRV2:
- `HÙNG THỊ TH`→`HÙNG THỊ THU` (CER **0.0%**), `HÁN QUỐC`→`HÀN QUỐC` (0.0%), `VIMFAST`→`VINFAST` (0.0%), `NGÔI NHÀ DISÂN`→`NGÔI NHÀ DI SẢN` (0.0%).
- Ô gazetteer KHÔNG bắt được thì raw vẫn sai: `Cầu Gỗ`→`Tunưông` (CER 116.7%), `biển`→`Apbs` (100%).
Các cụm này (`HÙNG THỊ THU`, `NGÔI NHÀ DI SẢN`…) là riêng của video mẫu, **sẽ không xuất hiện ở data thi** → metric không generalize.

**Cách sửa:**
1. Dọn gazetteer — chỉ giữ NE **tổng quát, đời thực** (generalize sang data thi); **bỏ** cụm riêng dataset:
```python
GAZETTEER = [
    # Brands / cơ quan (đời thực)
    "UBND", "VTV", "VTC", "VINFAST", "VINGROUP", "FPT", "VIETTEL", "MOBIFONE", "VINAPHONE",
    # Địa danh / quốc gia phổ biến
    "HÀ NỘI", "ĐÀ NẴNG", "ĐÀ LẠT", "HẠ LONG", "SÀI GÒN", "HỘI AN", "HUẾ", "NHA TRANG",
    "PHÚ QUỐC", "CẦN THƠ", "VŨNG TÀU", "SAPA", "HÀN QUỐC", "NHẬT BẢN", "TRUNG QUỐC",
    # Món ăn / signage phổ biến
    "PHỞ", "BÚN CHẢ", "BÁNH MÌ", "CÀ PHÊ", "BÚN BÒ HUẾ", "TẾT NGUYÊN ĐÁN", "TRUNG THU",
]
# ❌ BỎ (leakage): HÙNG THỊ THU, HÙNG TRỌNG, KINH NGHIỆM, THỜI TRANG,
#    HỢP TÁC QUỐC TẾ, NGÔI NHÀ DI SẢN, CẦU GỖ, CHỢ HOA TẾT, TRÀ BÍ ĐAO
```
2. **Eval hold-out:** ground-truth đo CER **không được trùng** gazetteer. Lý tưởng: gazetteer build từ nguồn ngoài (danh sách tỉnh/thành, brand), GT là tập độc lập.
3. **Báo cáo CER raw VÀ corrected** để lộ phần gazetteer gánh — sửa `eval_ocr_cer.py:135-138`:
```python
avg_cer_raw = sum(r["cer_raw"] for r in results)/matched
avg_cer_corr = total_cer/matched
return results, avg_cer_corr, avg_wer, avg_cer_raw   # in cả 2
```
Nếu `corrected ≪ raw` và GT trùng gazetteer → cờ đỏ leakage.

### L2 — Postcorrect làm HỎNG thêm (fuzzy snap sai)
**Ở đâu:** `pipelines/ocr_postcorrect.py:56-98` `correct_text`.
**Lỗi:** snap về từ gazetteer gần nhất bất kể ngữ nghĩa. Bằng chứng OCRV2: `DIEM BAN HOATET` → **`DIEM BAN HOTEL`** ("HOATET" fuzzy match "HOTEL") — sai hơn raw.
**Cách sửa — guard chặt:** chỉ chấp nhận khi cùng chữ cái đầu + tỷ lệ lỗi thấp:
```python
if best_match and best_dist <= current_max:
    ratio = best_dist / max(len(upper), 1)
    if upper[:1] == best_match.upper()[:1] and ratio <= 0.34:
        return best_match
return text
```

### L3 — Sample handoff VẪN RỖNG trong artifact
**Ở đâu:** `OCRV2.zip → ocr/sample_v001_ocr_sample.json`.
**Lỗi:** `release_id=None, total_ocr_records=0, distinct_videos=0` — bản fix P1.1 (gom đa video, `write_combined_sample`) **không vào artifact**; file shipped là bản cũ/rỗng.
**Cách sửa:** chạy `python pipelines/run_ocr.py --sample-target 100 --overwrite` → verify file có **≥100 frame, >1 video, release_id="sample_v001"** → ship lại.

### L4 — Routing Latin vẫn sai (chỉ được leakage cứu)
**Ở đâu:** `pipelines/ocr_cascade.py:15`.
**Lỗi:** `... and (conf or 0) >= 0.95` → `VINFAST` (Latin, conf 0.7394) rơi sang VietOCR → raw `VIMFAST`; chỉ đúng nhờ gazetteer (mà gazetteer thì đang leak). Đề xuất A chưa làm.
**Cách sửa:**
```python
def needs_vietocr(paddle_text, conf):
    if paddle_text and _LATIN_NUM.match(paddle_text):
        return False   # Latin/số -> luôn PaddleOCR (bỏ điều kiện conf)
    return True
```

### L5 — "UNBLOCKED" overclaim trên metric rò rỉ
**Ở đâu:** `docs/Evaluation/experiment_log.md` (entry 28/5).
**Lỗi:** kết luận UNBLOCKED dựa CER 24.8%/QA 80% — đều bị leakage. OCR raw tiếng Việt khó vẫn sai (`Tunưông`, `DIEM BAN`, `Apbs`, `VIMFAST`...).
**Cách sửa:** verdict honest = **BLOCKED/CONDITIONAL**; chỉ UNBLOCKED khi đo lại với gazetteer sạch + GT hold-out đạt ngưỡng thật.

---

## 🟠 MAJOR / MINOR
- **M1 — Dead code:** `merge_boxes_on_same_line` (`ocr_cascade.py:19-117`, 99 dòng) bị comment tắt (`:150`). → xoá, hoặc bật kèm eval match được box gộp.
- **M2 — QA chấm `text_raw` nhưng CER đo `text_corrected`** → 2 thước đo lệch nhau trong cùng báo cáo. Thống nhất: báo cáo cả raw & corrected, nêu rõ gazetteer đóng góp bao nhiêu.

---

## ✅ ACCEPTANCE ĐỂ RE-REVIEW #6
- [ ] L1: gazetteer chỉ còn NE tổng quát; **không entry nào trùng** ground-truth; eval báo cáo CER **raw + corrected**.
- [ ] GT hold-out, không overlap gazetteer; đo lại CER/QA **trung thực** (chấp nhận con số thật dù cao hơn).
- [ ] L2: guard postcorrect (first-char + ratio) — hết case `HOATET→HOTEL`.
- [ ] L3: `sample_v001_ocr_sample.json` ≥100 frame, >1 video; ship trong artifact.
- [ ] L4: routing Latin → PaddleOCR (bỏ điều kiện 0.95).
- [ ] L5: log verdict honest (không UNBLOCKED trên metric leak).
- [ ] M1: xử lý dead code merge.
- [ ] Ship `OCRV3.zip` + output `eval_ocr_cer.py` (có cả CER raw) để verify.

---

## 🧭 GHI CHÚ
Gazetteer cho **brand/địa danh đời thực** (VinFast, UBND, VTV, Hà Nội…) là kỹ thuật post-correction **hợp lệ và hữu ích** cho retrieval. Vấn đề **chỉ** là: (1) nhồi cụm riêng của test vào dict, (2) đo CER trên chính tập đó → gaming metric. Tách bạch dict generic vs GT hold-out là xong.

---
*(Re-review #5 — giao Multimedia. Ưu tiên L1 + L3 + L5. Đây là vấn đề liêm chính số liệu, không phải lỗi cơ chế.)*
