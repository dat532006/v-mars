# 📜 CONTRACT — W2 OCR CONSOLIDATED REVIEW + SPEED PIVOT

> **Role:** Leader (cross-role review) · **Phase / Week:** 1 / W2
> **Branch under review:** `feature/W2-multimedia-vietnamese-ocr` @ `d8a5244`
> **Artifact tested:** `OCRV4.zip` (created 2026-05-28 14:08) — eval reproducible: CER 28.3% / WER 38.5%
> **Target branch để fix:** `feature/W2-multimedia-vietnamese-ocr` (giữ — không tạo nhánh mới)
> **Reviewer / Decider:** Leader · **Owner thực thi:** Multimedia Engineer
> **Verdict tổng:** 🔴 **BLOCKED — KHÔNG MERGE.** 8 lỗi phải đóng + 1 quyết định kiến trúc dưới §3 phải thực hiện trước khi xin re-review.

---

## 0. TÓM TẮT QUYẾT ĐỊNH

1. Verdict review nhánh: **BLOCKED** — 3 P0 + 5 P1 (chi tiết §2).
2. Quyết định trade-off "150s → 458s đổi lấy CER 36.1% → 28.3%": **TỪ CHỐI ở implementation hiện tại.** Lý do: ~85% của 308s tăng thêm là **config bug + routing chưa tối ưu**, KHÔNG phải chi phí nội tại của HD. Cùng accuracy có thể đạt ở ~150s. Không scale được lên dataset BTC thật (5000 video → 42h CPU).
3. Hướng đi mới (pivot — §3): **Speed-Preserving HD** = giữ HD pipeline + 4 fix config ngắn → mục tiêu **≤180s** trên 1190 frames CPU mà GIỮ CER ≤ 30% / WER ≤ 42%. Nếu Q5 MKLDNN hoạt động an toàn thì target **≤150s**.
4. Phase 2 (W3) — bỏ RealESRGAN, mở contract GPU enablement riêng + Tier-B brand correction ở Retrieval layer (không quay lại OCR post-correct).
5. Optimization report (`docs/Reports/phase1/w2_ocr_optimization_report.md`) phải sửa hoặc rút lại — claim "Full HD 1920×1080" + "UNBLOCKED" hiện sai sự thật (artifact thực 1280×720, Re-review #6 verdict cuối là CONDITIONAL).

---

## 1. NGỮ CẢNH

Đã review nhánh đúng quy trình VibeCode Bước 0: đọc `VibeCode.md`, `Guideline.md`, `ModuleOverview.md`, `Rule.md`, `CodingStandard.md`, `WorkFlow.md`, `architecture_overview.md`, `api_contract.md`, `M03_OCR.md`, `W1_to_W2_handoff_report.md`, `TaskBrief/MultimediaEngineer/phase1/w2.md`, `w2_ocr_optimization_report.md`, các contract trong `docs/ContractForAI/MultimediaEngineer/phase1/W2/`, và experiment_log Week 2.

Đã chạy `pipelines/eval_ocr_cer.py` trên `OCRV4.zip` với GT bundled (xác minh GT zip ≡ GT repo). Kết quả tái lập đúng Experiment 7:

```
Average CER (raw):       28.3%
Average CER (corrected): 28.3%   ← gap 0% (no gazetteer leakage)
Average WER (corrected): 38.5%
Engines: paddleocr_rec 1203 / vietocr 1039 (46.3% VietOCR coverage)
Elapsed: 458.39s for 1190 frames / 15 videos
Frame effective resolution: 1280×720 (max bbox 1279×719) — KHÔNG phải Full HD 1920×1080
```

P0-2 của review lần trước ("GT-coord mismatch") **đã được resolve** trong OCRV4. Các finding còn lại vẫn nguyên.

---

## 2. CHECKLIST LỖI PHẢI ĐÓNG (BLOCKERS)

### 2.1 P0 — chặn merge

| ID | Vị trí | Mô tả | Acceptance |
|---|---|---|---|
| **P0-A** | [tests/test_ocr.py:12-15](../../../../../tests/test_ocr.py) | Import từ `pipelines.ocr_manifest` và `pipelines.ocr_process` — **cả 2 module không tồn tại**. Test fail collection ngay. Vi phạm Workflow §4.1 + DoD "lint pass + pipeline chạy được". | `pytest tests/test_ocr.py -q` pass; test mới gọi `pipelines.ocr_utils.parse_timestamp` + `pipelines.ocr_engine.process_video_frames` với signature mới |
| **P0-B** | [docs/Reports/phase1/w2_ocr_optimization_report.md](../../../../Reports/phase1/w2_ocr_optimization_report.md) | (i) Claim "Full HD 1920×1080" — artifact thực 1280×720; (ii) Claim "UNBLOCKED" — verdict cuối cùng Re-review #6 là CONDITIONAL. Vi phạm Guideline §Golden Rules "Single Source of Truth". | Sửa resolution thành "HD 720p (1280×720)"; verdict đổi thành "CONDITIONAL pending speed-pivot §3 contract này"; số liệu khớp experiment_log Exp 7 |
| **P0-C** | [docs/ContractForAI/MultimediaEngineer/phase1/W2/w2_ocr_rereview6_unblock_pending_contract.md](../../../MultimediaEngineer/phase1/W2/w2_ocr_rereview6_unblock_pending_contract.md) §3.2 | Docstring `needs_vietocr` viết `>=0.8`, code [pipelines/ocr_cascade.py:19](../../../../../pipelines/ocr_cascade.py) thực `>=0.95`. Người đọc hiểu sai routing → review sai. Re-review #6 đã chỉ ra — chưa actioned. | Docstring khớp code (0.95); commit kèm acceptance log Re-review #6 §3.2 đóng |

### 2.2 P1 — phải đóng cùng PR fix

| ID | Vị trí | Mô tả | Acceptance |
|---|---|---|---|
| **P1-A** | [pipelines/ocr_utils.py:23-46](../../../../../pipelines/ocr_utils.py) | Dead code: `_LATIN_NUM`, `_iou`, `has_vietnamese_diacritic` — không nơi nào import. `_LATIN_NUM` còn duplicate khác signature ở [ocr_cascade.py:8](../../../../../pipelines/ocr_cascade.py). `_iou` cũng được tự define lại ở [eval_ocr_cer.py:67](../../../../../pipelines/eval_ocr_cer.py). | Hoặc xoá khỏi `ocr_utils.py`, hoặc move `_iou` lên làm canonical → `ocr_cascade.py` và `eval_ocr_cer.py` import từ đó. `_LATIN_NUM` chỉ 1 chỗ duy nhất |
| **P1-B** | [pipelines/run_ocr.py:122-128](../../../../../pipelines/run_ocr.py) | Manifest hard-code `"paddleocr": "2.6.2"`, `"vietocr": "vgg_seq2seq"` bất kể `--recognizer` paddle-only/vietocr-only. Engine field cũng không phản ánh thực engine đã chạy → mất reproducibility (vi phạm `data_pipeline.md` §4.1). | Đọc version động (`paddleocr.__version__`); chỉ list model đã thực sự load; engine field theo recognizer thực |
| **P1-C** | [pipelines/ocr_engine.py:168-179](../../../../../pipelines/ocr_engine.py) | OCR record thiếu field `language` so với `OcrMatch` ở [api_contract.md:96-107](../../../../Architecture/api_contract.md). Đẩy nợ kỹ thuật sang Retrieval/Leader. | Thêm `"language": "vi" if has_vietnamese_diacritic(text) else "en"`. Tận dụng helper đang dead code (P1-A) → kill 2 birds |
| **P1-D** | `data/ocr/` không có trong tree (gitignored) + DoD bắt bàn giao `sample_v001_ocr_sample.json` | Reviewer/CI không thể smoke FTS từ checkout sạch — phải dựa OCRV4.zip out-of-band. | Commit `data/ocr/sample_v001_ocr_sample.json` và `data/ocr/ocr_run_manifest.json` (override gitignore cho 2 file này); per-video JSON vẫn giữ ignored vì lớn |
| **P1-E** | [docs/Reports/phase1/w2_ocr_accuracy_optimization_report.md](../../../../Reports/phase1/w2_ocr_accuracy_optimization_report.md) §4.3 | Claim "Cơ chế backup auto đẩy file cũ vào `data/ocr/_backup_v0/`" — `grep -r backup pipelines/` rỗng. Code không có. | Hoặc implement backup thật (rename `data/ocr/` → `data/ocr/_backup_v0/` trước khi ghi mới), hoặc xoá claim khỏi report |

### 2.3 P2 — nên đóng, không chặn merge nếu được note

P2 list (đầy đủ trong báo cáo review đã gửi user): bbox SSIM ở 336 không khớp comment, `shutil.rmtree` mặc định trên frames_dir khi resume corrupt, smoke test glob bỏ qua sample file, regex cascade thiếu `&%:()'`, manifest report 2242 vs 2280, conflicting QA verdicts trong experiment_log (75/60/80/65/80), Re-review #6 acceptance chưa tick. → Note trong PR description, fix lẻ sau hoặc cùng W3.

---

## 3. QUYẾT ĐỊNH TRADE-OFF + PIVOT HƯỚNG

### 3.1 Đánh giá trade-off hiện tại

**Tình huống:** Phiên bản 336×336 chạy ~150s đạt CER 36.1%. Phiên bản HD 720p chạy 458s đạt CER 28.3%. Multimedia argue: "đánh đổi xứng đáng vì offline".

**Quyết định Leader: TỪ CHỐI lập luận này ở implementation hiện tại.** Lý do:

| Nguồn 308s slowdown | % | Tránh được? |
|---|---|---|
| `enable_mkldnn=False` ở [ocr_engine.py:67](../../../../../pipelines/ocr_engine.py) | ~40-50% | Có — test lại MKLDNN trên paddle 2.6.2 + flag fallback |
| Paddle detection ở `det_limit_side_len` default (~1536) trên 1280×720 | ~25-30% | Có — hạ xuống 960 |
| `use_angle_cls=True` cho mọi crop | ~10% | Có — sample là news/banner ngang |
| VietOCR coverage nhảy 2.4% → 46.3% do threshold 0.95 quá nghiêm | ~10-15% | Phần lớn — tighten routing |
| Chi phí thực của HD detection | **~10-15%** | Không — đây mới là cost xứng đáng |

Tổng cộng ~85% slowdown là **technical debt + chưa tối ưu**, không phải HD intrinsic.

**Scale risk:** 458s trên 15 video → ~42h CPU cho 5000 video (kịch bản BTC dataset thật). Mỗi iteration tuning (threshold, gazetteer, routing) là +42h wall time → giết deadline.

### 3.2 Pivot hướng — "Speed-Preserving HD"

**Mục tiêu:** Giữ accuracy 28.3% CER / 38.5% WER NHƯNG kéo time về ≤180s trên 15 video (≤ baseline cũ × 1.2).

**Đường đi 4 bước, đo từng bước:**

| # | Change | File | Effort | Time target | Risk |
|---|---|---|---|---|---|
| Q1 | `PaddleOCR(..., det_limit_side_len=960)` | [pipelines/ocr_engine.py:64](../../../../../pipelines/ocr_engine.py) `setup_ocr_models` | 5 phút | 458 → ~320s | Mất text <12px (GT min ~17px, OK) |
| Q2 | `use_angle_cls=False` | [pipelines/ocr_engine.py:65](../../../../../pipelines/ocr_engine.py) | 5 phút | ~320 → ~285s | Reject text xoay >15° (rare) |
| Q3 | Drop bbox `w*h < 200` post-detection | [pipelines/ocr_cascade.py:62](../../../../../pipelines/ocr_cascade.py) `process_cascade_batch` | 30 phút | ~285 → ~240s | Có thể bỏ chữ nhỏ (cần kiểm tra trên GT) |
| Q4 | Routing tighten: `Paddle conf≥0.90 AND len≥6 AND Latin → no VietOCR retry` | [pipelines/ocr_cascade.py:10](../../../../../pipelines/ocr_cascade.py) `needs_vietocr` | 1h | ~240 → ~180s | CER có thể +0.5pp |
| Q5 (optional, test riêng) | Thử `enable_mkldnn=True` + `FLAGS_use_mkldnn` flag controlled | [pipelines/ocr_engine.py:21,67](../../../../../pipelines/ocr_engine.py) | 30 phút test | ~180 → ~110s | OneDNN bug có thể quay lại — phải có fallback env var |

**Stop criteria:** dừng ngay nếu CER vượt 30% hoặc WER vượt 42% sau bất kỳ bước nào.

### 3.3 Pseudo-code đại diện

```python
# pipelines/ocr_engine.py — sửa setup_ocr_models
def setup_ocr_models(
    det_db_box_thresh: float = 0.4,
    det_db_unclip_ratio: float = 1.8,
    det_limit_side_len: int = 960,           # Q1
    enable_mkldnn: bool | None = None,        # Q5 — None = read env
) -> tuple:
    if enable_mkldnn is None:
        enable_mkldnn = os.environ.get("VMARS_OCR_MKLDNN", "0") == "1"
    paddle_det = PaddleOCR(
        use_angle_cls=False,                  # Q2
        lang="en", use_gpu=False,
        enable_mkldnn=enable_mkldnn,
        det_db_box_thresh=det_db_box_thresh,
        det_db_unclip_ratio=det_db_unclip_ratio,
        det_limit_side_len=det_limit_side_len,
    )
    ...

# pipelines/ocr_cascade.py — sửa process_cascade_batch
MIN_BOX_AREA = 200  # Q3

def process_cascade_batch(img, boxes_and_texts, recognizer, viet_rec, batch_size, upscale, preprocess_crop_fn):
    ...
    for i, item in enumerate(boxes_and_texts):
        box = item[0]
        text, conf = item[1]
        bbox_xywh = polygon_to_xywh(box, img.shape[1], img.shape[0])
        if bbox_xywh[2] * bbox_xywh[3] < MIN_BOX_AREA:   # Q3
            continue
        ...

# pipelines/ocr_cascade.py — sửa needs_vietocr (Q4 + đóng P0-C)
def needs_vietocr(paddle_text: str | None, conf: float | None) -> bool:
    """Routing Latin/Vietnamese.
    - Latin + conf>=0.90 + len>=6 -> trust PaddleOCR (Q4)
    - Latin + conf<0.90 OR len<6  -> retry VietOCR
    - Non-Latin                   -> always VietOCR
    """
    if paddle_text and _LATIN_NUM.match(paddle_text):
        if (conf or 0) >= 0.90 and len(paddle_text) >= 6:
            return False
        return True
    return True
```

### 3.4 Tách W3 (không vào W2)

- **GPU enablement contract** — Multimedia + Leader. Free Colab/Kaggle T4 → 458s CPU → ~50s GPU. Đã trong approved stack `paddlepaddle-gpu`. Tạo contract riêng W3.
- **Tier-B brand correction ở Retrieval layer** — `VINFAST`, `HÀN QUỐC`, `UBND`, `VTV`... thành BM25 synonym/expand ở M07/M09, KHÔNG ở OCR post-correct. Eval OCR giữ sạch, retrieval vẫn brand-correct. Owner: Retrieval Engineer.
- **Blur rejection (Laplacian Variance)** — đặt ở M01 trước SSIM dedup. Vừa tăng accuracy vừa giảm OCR input.
- **Multi-frame voting (IoU tracking)** — dùng `_iou` đã consolidate ở P1-A.
- **BỎ RealESRGAN** khỏi roadmap — sai layer (bottleneck là motion blur + ký tự dính, không phải resolution), ngoài approved stack, +200-500ms/crop.

---

## 4. RISK ASSESSMENT

| Rủi ro | Mức | Phòng tránh |
|---|---|---|
| Q1 (`det_limit_side_len=960`) drop text rất nhỏ → CER tăng | Med | Đo CER ngay sau Q1; nếu vượt 30% revert thresh về 1280 |
| Q3 drop box nhỏ → mất evidence text quan trọng (logo nhỏ) | Med | Test trên 20 GT entries trước batch full; bbox của GT min ~32×17 = 544px² > 200, an toàn |
| Q4 tighten routing → tên riêng Việt mất dấu lọt sang Paddle | Med | Conf gate 0.90 + len 6 đủ chặn HONGTUTES (conf thường <0.85); chạy lại 20-frame QA |
| Q5 MKLDNN crash trên Windows | High (bug đã từng xảy ra) | Mặc định OFF, opt-in qua env `VMARS_OCR_MKLDNN=1`; test trên 50 frames trước batch full |
| Phá artifact precompute W1 (frames, OpenCLIP embeddings, FAISS) | High | Pivot này CHỈ đụng OCR script + config — không re-extract frames, không rebuild index. Bảo toàn `data/embeddings/`, `data/indexes/` |
| Báo cáo cũ tiếp tục bị trích dẫn sai | Med | Đóng P0-B (sửa report) cùng PR Q1-Q4 |
| Owner Multimedia overclaim "UNBLOCKED" trở lại | Med | Verdict cuối phải kèm CER số reproducible + bằng chứng `data/ocr/sample_v001_ocr_sample.json` commit vào tree |

---

## 5. DEPENDENCIES

| Cần từ | Cần gì | Khi nào |
|---|---|---|
| Multimedia | Đóng P0-A, P0-C, P1-A đến P1-E + thực hiện Q1-Q4 | Trước re-review |
| Multimedia | Quyết định Q5 (MKLDNN) — opt-in hay skip | Cùng PR Q1-Q4 |
| Multimedia | Cập nhật `w2_ocr_optimization_report.md` (P0-B) | Cùng PR |
| Leader | Approve contract này | Trước khi Multimedia code |
| Leader | Mở contract W3 GPU enablement | Sau khi merge W2 |
| Retrieval | Acknowledge plan Tier-B brand correction (W3) | Khi mở contract W3 |
| Tất cả | Không rebuild OpenCLIP/FAISS — W2 chỉ đụng OCR | Suốt scope contract này |

---

## 6. ACCEPTANCE (re-review checklist)

- [ ] **P0-A:** `pytest tests/test_ocr.py -q` PASS từ checkout sạch.
- [ ] **P0-B:** `docs/Reports/phase1/w2_ocr_optimization_report.md` — resolution "HD 720p (1280×720)"; verdict "CONDITIONAL"; số liệu khớp Exp 7.
- [ ] **P0-C:** Docstring `needs_vietocr` khớp threshold thực (sau Q4 là 0.90).
- [ ] **P1-A:** `_iou` consolidated; `_LATIN_NUM` single source; `has_vietnamese_diacritic` xoá hoặc dùng cho P1-C.
- [ ] **P1-B:** Manifest đọc version động + engine field phản ánh recognizer thực.
- [ ] **P1-C:** OCR record có `"language"` field.
- [ ] **P1-D:** `data/ocr/sample_v001_ocr_sample.json` + `ocr_run_manifest.json` push lên branch.
- [ ] **P1-E:** Backup mechanism — implement hoặc xoá claim.
- [ ] **Q1+Q2+Q3+Q4 applied** + log time đo từng bước trong `docs/Evaluation/experiment_log.md`.
- [ ] **Final time + accuracy** trên 15 video: time ≤ 180s (≤ 110s nếu Q5 enabled an toàn), CER ≤ 30%, WER ≤ 42%, gap raw↔corrected ≤ 1%.
- [ ] **Re-review #6 acceptance §3.1** — note rõ trong PR: GT-coord mismatch đã resolve trong OCRV4 (GT zip ≡ GT repo, frames 1280×720); không cần action thêm.
- [ ] **Lint:** `ruff check pipelines/ tests/` PASS.
- [ ] **Smoke FTS:** `python pipelines/_smoke_test_fts.py` PASS từ commit OCR sample handoff.
- [ ] **PR description** tóm tắt CER trước/sau pivot + time trước/sau + link contract này.

---

## 7. SCOPE GUARDRAILS

- KHÔNG re-extract frames (giữ artifact W1).
- KHÔNG đụng OpenCLIP embeddings hay FAISS index.
- KHÔNG thêm dependency mới (RealESRGAN, paddleocr v4, vietocr vgg_transformer — tất cả để W3).
- KHÔNG đổi API contract `OcrMatch` (chỉ thêm field `language` đã có trong contract sẵn).
- KHÔNG mở lại gazetteer cho từ trùng GT (giữ 0% overlap).
- KHÔNG quay lại 336×336 — pivot là giữ HD + giảm cost, không bỏ HD.
- Nếu Q1-Q4 không đạt time ≤ 180s + CER ≤ 30% → STOP, báo Leader trước khi tự ý mở scope sang Q5/GPU.

---

## 8. NEXT ACTIONS

1. Leader approve contract này (verdict + scope).
2. Multimedia mở task tracker theo §2 + §3 (12 acceptance items).
3. Multimedia commit thành các micro-PR ≤200 dòng/lần per VibeCode Bước 3:
   - PR1: P0-A test fix + P1-A dead code cleanup.
   - PR2: Q1+Q2 (5+5 phút) + đo time + log.
   - PR3: Q3+Q4 + đo time + log + P0-C docstring đóng cùng Q4.
   - PR4: P1-B (manifest), P1-C (language), P1-E (backup).
   - PR5: P0-B report rewrite + P1-D sample handoff commit.
4. Leader re-review sau PR5, mở W3 contract nếu Q5/GPU cần.

---

*(Contract tạo ngày 2026-05-29 sau khi test OCRV4.zip reproducible CER 28.3% / WER 38.5%. Quyết định: KHÔNG chấp nhận trade-off 3× thời gian ở implementation hiện tại — pivot sang Speed-Preserving HD theo §3. Chờ approve.)*
