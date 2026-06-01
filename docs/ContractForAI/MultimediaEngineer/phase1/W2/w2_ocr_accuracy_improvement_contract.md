# 📄 CONTRACT FOR AI: CẢI THIỆN OCR ACCURACY (M03 — Optimization)

> **Role:** Multimedia Engineer
> **Phase:** 1 | **Week:** 2 (follow-up sau re-review #3 — verdict CONDITIONAL, QA trung thực 75% < 80%)
> **Branch đề xuất:** `feature/W2-multimedia-vietnamese-ocr` (tiếp) hoặc `pipeline/ocr-accuracy-tuning`
> **Trạng thái:** ✅ **APPROVED** (Leader · 2026-05-27)
> **Quyết định:** Làm **Pha 1 ngay** (trong approved stack, không cần thêm approve). **Đo CER/QA**, chỉ kích hoạt **Pha 2 / Task A** nếu vẫn <80% & phần thiếu là token Latin/tên riêng. Task A bắt buộc kiểu **cascade + batch** (không chạy 2 recognizer trên mọi crop).

> **📌 GHI CHÚ THỰC THI (bắt buộc):**
> - Multimedia thực hiện trên **nhánh riêng** (vd `pipeline/ocr-accuracy-tuning`), **tách khỏi việc chốt W2** — KHÔNG reopen blocker W2. W2 chốt **CONDITIONAL độc lập**, handoff data hiện tại vẫn cho Retrieval/UI chạy tiếp.
> - **Tự test trước khi xin re-review** — contract đã ép sẵn: Task D **bắt buộc** lập ground-truth + đo **CER/WER**; DoD yêu cầu **QA trung thực ≥80%** + **ship artifact OCR mới** để reviewer verify (không chỉ dựa vào log).
> - Đo trên **bộ ground-truth riêng** (50–100 crop), KHÔNG phải 20 frame QA, để tránh over-tune.

---

## 0. 🎯 LÝ DO CẦN ĐỔI / TỐI ƯU

QA trung thực hiện đạt **75% < target 80%** (`docs/Evaluation/experiment_log.md`). Đối soát artifact `ocrV1.zip` cho thấy 4 nhóm lỗi gốc rõ ràng — **không phải bug code, mà do cấu hình + thiếu định tuyến ngôn ngữ**:

| Nhóm lỗi | Bằng chứng (frame thật) | Nguyên nhân |
|---|---|---|
| **Text Anh/tên riêng nhét vào VietOCR** | `SUBSCRIBEFORNEWVIDEDS`, `REPOXIEURS.COM`, `MCDON`, `BREED` | VietOCR train cho tiếng Việt; pipeline đẩy mọi crop vào VietOCR |
| **Chữ Việt có dấu / nhỏ / nhiễu** | `Cầu Gó`→Gỗ, `HÁN QUỐC`→HÀN, `AN`→MŨI NÉ, `DIỄM BAN HOA TET`→CHỢ HOA TẾT | CPU + `vgg_seq2seq`, crop nhỏ không tiền xử lý, không sửa dấu |
| **Rác lọt index** | `Ins`, `morting`, `aminess`, `PAW` | Không lọc theo confidence (confidence giờ đã có thật) |
| **Sót box / text xoay** | một số frame có chữ nhưng 0 record | `use_angle_cls=False`, dùng det threshold mặc định |

**Mục tiêu tối ưu (đo được):**
- Nâng QA trung thực **≥80%** trên bộ 20 frame Việt; và đo **CER/WER** trên bộ ground-truth nhỏ.
- Tăng **retrieval recall** (mục tiêu cuối) — ưu tiên đọc đúng tên riêng/keyword search được, giảm rác trong FTS.
- Không phá format/handoff đã đạt (frame_id canonical, bbox `[x,y,w,h]`, confidence thật).

---

## 1. 📋 CHECKLIST PLAN — 2 PHA

> **Cách làm chốt:** Pha 1 trước (approved stack) → **đo CER/QA** → chỉ làm Pha 2 nếu cần. Mỗi file ≤200 dòng, 1 script = 1 job.

### 🟢 PHA 1 — Tối ưu trong approved stack (APPROVED, làm ngay)

**Task 1 — Batch recognition (đòn perf lớn nhất, nền cho mọi thứ)**
- **[MODIFY] `pipelines/ocr_engine.py`**: gom crop theo lô (16–32) gọi `VietOCR.predict` batch thay vì từng box. Giảm overhead **2–5x** → bù dư chi phí mọi tối ưu sau, và là tiền đề để cascade Pha 2 không bị chậm.

**Task B — Tiền xử lý ảnh crop**
- **[NEW] `pipelines/ocr_preprocess.py`**: `upscale 2–3x` (INTER_CUBIC) crop nhỏ, CLAHE tăng tương phản, denoise nhẹ, deskew. Gọi trước recognize → cứu nhóm "chữ Việt nhỏ/mờ".

**Task C — Lọc confidence + tune detection**
- **[MODIFY] `pipelines/run_ocr.py`**: thêm CLI `--min-confidence` (~0.3), `--upscale`, `--batch-size`.
- **[MODIFY] `pipelines/ocr_engine.py`**: bỏ record dưới ngưỡng (loại rác); bật `use_angle_cls=True`; expose `det_db_box_thresh`, `det_db_unclip_ratio`.

**Task E — Hậu xử lý sửa dấu tiếng Việt**
- **[NEW] `pipelines/ocr_postcorrect.py`**: fuzzy-correct theo gazetteer địa danh/named-entity (`HÀ GIANG`, `MŨI NÉ`, `ĐÀ NẴNG`, `UBND`, `VTV`, `VinFast`). Lưu thêm `text_corrected`, **giữ nguyên** `text_raw`.

**Task D — Đo lường (bắt buộc, VibeCode Bước 6)**
- **[NEW] `data/eval/ocr_ground_truth.jsonl`**: ≥50 crop nhãn đúng (`frame_id`, `bbox_idx`, `expected_text`). (`data/eval/` được track.)
- **[NEW] `pipelines/eval_ocr_cer.py`**: tính **CER/WER** (Levenshtein tự implement, KHÔNG pip `jiwer`); xuất before/after.
- **[MODIFY] `docs/Evaluation/experiment_log.md`**: log config + CER/WER + QA% before→after.

> **🚦 GATE QUYẾT ĐỊNH:** sau Pha 1 đo QA trung thực trên 20 frame. **Nếu ≥80% → ĐÓNG, KHÔNG cần Pha 2.**

### 🟡 PHA 2 — Định tuyến ngôn ngữ (Task A — CÓ ĐIỀU KIỆN, đã pre-approve)

Chỉ làm nếu sau Pha 1 **vẫn <80%** và phần thiếu là token **Latin/tên riêng** cần cho search. Leader đã **pre-approve có điều kiện** để khỏi chờ thêm vòng.
- **[MODIFY] `pipelines/ocr_engine.py`**: dùng thêm **PaddleOCR PP-OCR rec** (đã cài, KHÔNG pip mới) theo **CASCADE + BATCH** (không chạy 2 recognizer trên mọi crop):
  - PaddleOCR det+rec **batch 1 lượt** (rẻ) cho tất cả box → text + conf.
  - **Chỉ re-run VietOCR (batch) trên SUBSET** trông là tiếng Việt (có ký tự dấu) HOẶC PaddleOCR conf thấp.
  - → VietOCR chạy ~30–50% crop, chi phí thêm ~**1.2–1.4x**, KHÔNG phải 2x.
- Field `engine` ghi đúng nguồn (`vietocr` | `paddleocr_rec`).

> Tier 2 (GPU + `vgg_transformer`, merge box cùng dòng) / Tier 3 (fine-tune) → phase sau, ngoài scope.

---

## 2. ⚠️ RISK ASSESSMENT

| Rủi ro | Mức | Xử lý |
|---|---|---|
| **PaddleOCR rec ngoài "approved list"** (`Rule.md` recognize = VietOCR) | High | ✅ **Conditionally APPROVED** (Pha 2). Không pip mới (paddleocr đã cài). Chỉ bật khi Pha 1 chưa đạt 80% |
| **Data corruption / overwrite OCR đã QA** | High | Output ra `data/ocr/` nhưng **backup/version** trước (vd `data/ocr/_backup_v0/`); chỉ rerun với `--overwrite` có chủ đích; KHÔNG đụng `data/raw/`, `data/frames/` |
| **Dual recognizer làm chậm 2x** | Medium | **Giảm bằng cascade + batch**: VietOCR chỉ chạy subset (~30–50%) + batch 16–32 crop → ~1.2–1.4x, KHÔNG 2x. Riêng batch (Pha 1) còn làm pipeline NHANH hơn hiện tại |
| **Đổi output → Retrieval phải re-import FTS** | Medium | Giữ nguyên schema field; báo Retrieval; chỉ thêm `text_corrected` (không xoá field cũ) |
| **Lọc confidence quá tay → mất chữ đúng** | Medium | Tune ngưỡng trên ground-truth; mặc định thấp (0.3); cho cấu hình |
| **CER lib mới (`jiwer`)** | Low | Tự implement Levenshtein, KHÔNG pip ngoài approved stack |
| **Over-tune trên 20 frame QA** | Low | Đo trên bộ ground-truth riêng (50–100 crop), không trùng tập tune |

---

## 3. 💻 CODE MÔ PHỎNG (Skeleton)

**Task B — `ocr_preprocess.py`:**
```python
def preprocess_crop(pil_img, upscale=2.0):
    """Upscale + tăng tương phản + denoise cho crop nhỏ trước recognize."""
    import cv2, numpy as np
    img = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)
    h, w = img.shape[:2]
    if max(h, w) < 64:              # chỉ phóng to crop nhỏ
        img = cv2.resize(img, None, fx=upscale, fy=upscale, interpolation=cv2.INTER_CUBIC)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.createCLAHE(clipLimit=2.0).apply(gray)   # tăng tương phản
    return Image.fromarray(gray)
```

**Pha 2 Task A — `ocr_engine.py` (CASCADE + BATCH, không 2x):**
```python
# 1) PaddleOCR det+rec BATCH 1 lượt cho cả frame (rẻ) -> [(box, pd_text, pd_conf), ...]
pd_results = paddle.ocr(frame_path, det=True, rec=True)

# 2) Chọn crop CẦN VietOCR: có dấu tiếng Việt HOẶC PaddleOCR conf thấp
need_vt = [r for r in pd_results
           if has_vietnamese_diacritic(r.text) or r.conf < VT_TRIGGER]

# 3) VietOCR chạy BATCH chỉ trên subset (~30–50%)
vt_out = viet_rec.predict_batch([crop_bbox(img, r.box) for r in need_vt],
                                return_prob=True)

# 4) Hợp nhất: VietOCR cho subset, PaddleOCR cho phần còn lại; lọc < min_confidence
```
**Pha 1 — preprocess + filter (trong vòng lặp/batch):**
```python
crop = preprocess_crop(crop_bbox(img, box), upscale=args.upscale)
# ... recognize (batch) ...
if conf is None or conf < args.min_confidence:   # Task C — lọc rác
    continue
```

**Task D — `eval_ocr_cer.py`:**
```python
def cer(ref: str, hyp: str) -> float:
    """Character Error Rate = Levenshtein(ref, hyp) / len(ref)."""
    # ... DP Levenshtein ~12 dòng ...
# đọc data/eval/ocr_ground_truth.jsonl, so với output data/ocr, in CER/WER trung bình
```

---

## 4. 🔗 DEPENDENCIES

- **Cần Leader approve:** dùng PaddleOCR PP-OCR recognizer song song VietOCR (Task A) — ngoài approved list hiện tại dù không pip mới.
- **Retrieval:** xác nhận có cần re-import FTS sau khi thêm `text_corrected` / đổi engine; thống nhất không phá field cũ.
- **Input:** `data/frames/` + `data/metadata/` (đã có); ground-truth nhãn tay (Task D) — có thể nhờ reviewer/Leader hỗ trợ chấm.
- **Output cung cấp:** OCR `data/ocr/*.json` chất lượng cao hơn (đã backup bản cũ) + báo cáo CER/WER + QA% before→after trong experiment_log.

---

## 5. ✅ DEFINITION OF DONE

- [ ] Contract approve trước khi sửa code.
- [ ] Mỗi file ≤200 dòng, 1 script = 1 job; `ruff check pipelines/` sạch.
- [ ] Có `--min-confidence`, `--recognizer`, `--upscale`; angle_cls bật.
- [ ] Backup OCR cũ trước khi rerun; không đụng `data/raw/`, `data/frames/`.
- [ ] Bộ `data/eval/ocr_ground_truth.jsonl` ≥50 crop + `eval_ocr_cer.py` chạy được.
- [ ] `experiment_log.md` ghi config + **CER/WER before→after** + QA 20-frame trung thực mới.
- [ ] QA trung thực **≥80%** (hoặc nêu rõ còn thiếu gì + kế hoạch) — kèm artifact OCR mới để re-review verify.
- [ ] Smoke FTS vẫn PASS; format handoff (frame_id/bbox/confidence) không đổi.

---
*(✅ APPROVED bởi Leader 2026-05-27 — Multimedia bắt đầu **Pha 1** trên nhánh `pipeline/ocr-accuracy-tuning`. **Pha 2 / Task A** đã pre-approve có điều kiện, chỉ kích hoạt nếu Pha 1 chưa đạt ≥80%.)*
