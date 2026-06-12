# 🔎 W2 OCR (M03) — CODE REVIEW FINDINGS (CONSOLIDATED)

> **Role reviewed:** Multimedia Engineer
> **Phase / Week:** 1 / W2 — MVP2 OCR tiếng Việt trên keyframes
> **Branch:** `feature/W2-multimedia-vietnamese-ocr` (commit `222825a`)
> **Đối chiếu:** `docs/TaskBrief/MultimediaEngineer/phase1/w2.md`, `w2_ocr_contract.md`, `w2_ocr_completion_contract.md`, `docs/Modules/1.OfflineLayer/M03_OCR.md`, `docs/Architecture/api_contract.md`, `backend/database/schema.sql`
> **Nguồn:** hợp nhất 2 bản review độc lập (1 bản đọc code/docs, 1 bản mở zip artifact). Reviewer hợp nhất đã **tự verify lại** trên artifact `C:\Users\Admin\Downloads\ocr.zip` (giải nén tạm thời, kiểm trực tiếp JSON) — kết quả khớp toàn bộ claim zip (xem Phụ lục).

---

## ⛔ VERDICT: BLOCKED — chưa đạt DoD W2, không approve merge

Có pipeline OCR chạy ra full batch (15 file `video_*_ocr.json`, 1.189 frame scanned, 598 frame có text, 1.249 OCR records), nhưng **chưa đủ chuẩn bàn giao** cho Retrieval / UI / Leader vì: sai khóa tích hợp (`frame_id`), sai bbox contract, sample handoff hỏng/rỗng, `confidence` vô nghĩa, QA dưới ngưỡng, và contract/log đang overclaim trạng thái.

---

## 🔴 BLOCKER (phải xử lý trước khi re-review)

### B1. QA chỉ 75% < ngưỡng W2 ≥80%, nhưng log kết luận "Pass quality gate"
- Taskbrief: `(pass + partial) / 20 >= 0.8` — `docs/TaskBrief/MultimediaEngineer/phase1/w2.md:120`, mục tiêu cũng nêu ở `w2.md:17`.
- Log: Pass(4) + Partial(11) = 15/20 = **75%** — `docs/Evaluation/experiment_log.md:187`, nhưng vẫn ghi "Pass quality gate" — `experiment_log.md:189`. → **Status drift / overclaim.**

### B2. QA chưa chứng minh năng lực lõi: OCR tiếng Việt CÓ DẤU
- Mục đích M03 là chữ tiếng Việt có dấu — `docs/Modules/1.OfflineLayer/M03_OCR.md:9`.
- 20 mẫu QA toàn tiếng Anh/viết tắt (`HPBS`, `VINFAST`, `REPORTEURS`, `MOTOR BIKE`, `The Red Sand dunes`...) — `experiment_log.md:166-185`. Không mẫu nào kiểm chữ có dấu. QA đang đo nhầm thứ cần đo.
- Cần bổ sung mẫu Việt thật: `ủy ban nhân dân`, `phường`, `Đà Nẵng`, phụ đề/tin tức tiếng Việt.

### B3. `frame_id` OCR không join được với metadata / DB / API
- Code lấy key từ tên file: `frame_id = filename.replace(".jpg","")` → `frame_0000_3.871s` — `pipelines/run_ocr.py:110`.
- Khóa canonical là `video_001_f0000`:
  - Metadata thật: `data/metadata/video_001_frames.json` → `"frame_id": "video_001_f0000"`.
  - Schema: `backend/database/schema.sql:52` → `ocr_results.frame_id ... REFERENCES frames(frame_id)`.
  - DB doc: `docs/Architecture/database_schema.md:74` → `-- 'video_001_f0001'`.
  - API: `docs/Architecture/api_contract.md:71` → `video_001_f0032`.
- Zip xác nhận **0/1.249** record có `frame_id` đúng dạng `video_\d+_f\d{4}`.
- Hậu quả: import vào `ocr_results` không join `frames`, FK fail; `GET /api/frame/{frame_id}` không trả OCR evidence. → Phá đúng mục tiêu handoff Task 2.1A.0.

### B4. `bbox` sai contract API/UI
- Code lưu thẳng polygon PaddleOCR `[[x1,y1]...[x4,y4]]` — `pipelines/run_ocr.py:147`.
- Contract ràng buộc: `bbox` là tuple `[x, y, w, h]` — `docs/Architecture/api_contract.md:111` (ví dụ `:102`); DB tách `bbox_x/y/w/h` — `backend/database/schema.sql:55-58`.
- Zip xác nhận **1.249/1.249** bbox là polygon, 0 bbox `[x,y,w,h]`. → UI highlight / DB import lệch.
- (Xem thêm M4 về rủi ro serialize và mâu thuẫn doc.)

### B5. `confidence` toàn 0.0 trong full artifact
- Code gọi `viet_rec.predict(cropped_pil)` **không truyền `return_prob=True`** → trả string → nhánh `else` gán `conf = 0.0` — `pipelines/run_ocr.py:132-137`.
- Zip xác nhận **1.249/1.249** record `confidence = 0.0`. Field tồn tại nhưng vô nghĩa cho QA/ranking/filter (mâu thuẫn cả tiêu chí "chọn frame confidence cao" ở `w2.md:104`).
- Fix: `viet_rec.predict(img, return_prob=True)` (và/hoặc giữ score detection của PaddleOCR), hoặc ghi rõ `confidence: null` "unavailable" thay vì 0.0.

### B6. Sample handoff 24h rỗng/bất thường, không đạt
- Taskbrief: tối thiểu 100 frame của `sample_v001` — `w2.md:41`.
- Zip: `sample_v001_ocr_sample.json` chỉ scan 48 frame `video_001`, **0 OCR records**; `ocr_run_manifest.json` ghi `model: "mock"`, `sample_only: true`, `total_ocr_records: 0`.
- Logic `--sample-only` áp `sample_limit=100` **theo từng video** (`run_ocr.py:102-103`) và `break` ngay sau video đầu (`run_ocr.py:240-241`) → không thể gom 100 frame.
- Nghịch lý `mock` + `0 records` (mock đúng phải sinh record giả) ⇒ artifact này hỏng/cũ, **không dùng làm bằng chứng bàn giao**.

### B7. Mock fallback âm thầm tạo dữ liệu giả trong pipeline production
- Thiếu lib OCR → `HAS_OCR=False` → sinh text giả từ `MOCK_KEYWORDS` với `confidence: 0.95` cứng, `engine: "realistic_mock"` — `pipelines/run_ocr.py:33-37`, `:158-172`.
- Rủi ro data integrity (Rule §4): teammate thiếu dependency tạo OCR giả "trông như thật", dễ bị Retrieval/UI nuốt nhầm. Completion contract đã tick "[x] bỏ mock" (`w2_ocr_completion_contract.md:13`) nhưng mock chưa gỡ.
- Fix: tách `--mock` tường minh hoặc **fail fast** khi thiếu lib, không fallback im lặng.

### B8. Contract/log mâu thuẫn trạng thái — overclaim
- `w2_ocr_completion_contract.md:11` tick `[x]` đã chạy data thật, nhưng footer `:85` vẫn "*(Đang chờ Approve)*".
- Log W2 kết luận "Pass quality gate" khi gate 75% chưa pass (B1).

---

## 🟠 MAJOR

### M1. CLI bất ổn trên Windows (UnicodeEncodeError)
- Dòng cảnh báo tiếng Việt `pipelines/run_ocr.py:29` chứa ký tự ngoài cp1252 (`ỗ`, `ế`, `ở`) → `UnicodeEncodeError` khi print ra console Windows, chết **trước cả argparse** (kể cả `--help`). Import lib đã bọc `try/except (ImportError, OSError)` nên thiếu paddleocr **không** phải nguyên nhân trực tiếp.
- Fix: print ASCII-safe hoặc set `PYTHONIOENCODING=utf-8` / `sys.stdout.reconfigure(encoding="utf-8")`.

### M2. bbox — rủi ro serialize ngoài chuyện sai format
- `box` được lưu raw, chưa `.tolist()` — `run_ocr.py:147`. Nếu PaddleOCR version trả `numpy.ndarray`, `json.dump` sẽ raise `TypeError`. Hiện chạy được chỉ vì version cụ thể trả list. Fix: `np.array(box).astype(int).tolist()` rồi quy về `[x,y,w,h]`.

### M3. Manifest full run không đủ làm handoff reproducible
- Manifest trong zip là bản sample/mock, không mô tả full batch 15 video. Thiếu: model version, `frames_with_text`, per-video summary, `created_at` chuẩn, dependency versions; không phân biệt sample vs full run. `total_input_frames` còn lẫn kiểu (int vs chuỗi `"sample"`) — `run_ocr.py:247`.
- Đối chiếu Task 2.1C (`w2.md:91`) và versioning `docs/Data/data_pipeline.md:196-203`.

### M4. Mâu thuẫn tài liệu bbox (cần chốt source of truth)
- `docs/Modules/1.OfflineLayer/M03_OCR.md:85` ví dụ `[x_min,y_min,x_max,y_max]`; `docs/Architecture/api_contract.md:111` + schema yêu cầu `[x,y,w,h]`.
- W2 consumer là API/UI ⇒ **api_contract.md là source of truth**; phải update M03_OCR.md cho thống nhất.

### M5. Thiếu gate handoff/benchmark nhẹ cho downstream
- Hiện mới có OCR output + QA, **chưa** chứng minh Retrieval import được vào FTS5. Cần smoke: import thử `ocr_results`/`ocr_fts` (`schema.sql:232`) + 1 sample query (`VINFAST`, `REPORTEURS`, `TET`...) trả đúng frame, hoặc sample report. Khớp "ready signal" của Task 2.1A.0 (`w2.md:51`) và VibeCode Bước 6.

---

## 🟡 MINOR

- **m1.** Sai tên nhánh trong log: `feature/W2-ocr-pipeline` — `experiment_log.md:151`; đúng phải là `feature/W2-multimedia-vietnamese-ocr` (`w2.md:157`). Bảng "Tổng hợp so sánh" (`experiment_log.md:204-208`) thiếu dòng W2.
- **m2.** Contract ký GPU (`use_gpu=True`, `w2_ocr_contract.md:41`) nhưng code chạy CPU (`run_ocr.py:54-61`). Fallback hợp lệ (risk table) nhưng phải ghi rõ lý do (OneDNN/Windows).
- **m3.** Resume chỉ ở mức video (skip cả file nếu tồn tại — `run_ocr.py:94-96`), chưa resume frame-level (CodingStandard 4.1).
- **m4.** Text rác 1-2 ký tự (`s`, `AN`) vẫn được lưu — `experiment_log.md:179,184`. Log đã đề xuất regex lọc `<3` ký tự nhưng chưa implement.
- **m5.** `run_ocr.py` sửa +262 dòng/commit — vượt guideline 200 dòng/lần (VibeCode Bước 3).
- **m6.** `engine` code = `"paddle_det+vietocr_rec"` (`run_ocr.py:152`) lệch default schema `'paddleocr+vietocr'` (`schema.sql:61`) — cosmetic, nên thống nhất.

---

## ✅ ĐIỂM ĐẠT (ghi nhận)

- Full artifact: 15 file `video_*_ocr.json`, 1.189 frame scanned, 598 frame có text, 1.249 records.
- `normalize_vietnamese()` đúng hướng: NFC → lowercase → trim whitespace → unaccent + `đ→d`, trả tuple — `backend/utils/text_normalization.py:5-36`.
- Record đủ field cơ bản: `frame_id, video_id, timestamp, bbox, text_raw, text_normalized, text_unaccent, confidence, engine` — `run_ocr.py:143-153`.
- Có tổng hợp `full_text / full_text_normalized / full_text_unaccent` theo frame — `run_ocr.py:184-199`.
- Parse timestamp từ filename khớp định dạng thật `frame_0000_3.871s.jpg` — `run_ocr.py:39-46`.
- Skip frame không text; error log `ocr_errors.jsonl`; output path đúng `data/ocr/<video_id>_ocr.json`; không đụng `data/raw/`; `paddleocr/vietocr/opencv` đã có trong `requirements.txt` (không import lậu).

---

## 📋 ĐỐI CHIẾU DEFINITION OF DONE (w2.md:146-157)

| DoD | Trạng thái | Ghi chú |
|---|---|---|
| Contract approve trước khi sửa code | ⚠️ | Có 2 contract nhưng completion contract còn footer "Đang chờ Approve" (B8) — tồn tại ≠ approved |
| Sample handoff 24h + manifest + schema đủ cho Retrieval/UI/Leader | ❌ | B6 — artifact 0 record, model mock |
| `run_ocr.py` chạy sample + full batch | ⚠️ | Full **artifact** tồn tại (ocr.zip, real OCR); chưa verify chạy lại pass trên current env — CLI Windows crash (M1), sample mode lỗi (B6) |
| `*.json` đúng schema (frame_id, text, bbox, confidence) | ❌ | B3 frame_id, B4 bbox, B5 confidence |
| Có `text_normalized` + `text_unaccent` | ✅ | |
| Resume / overwrite flag rõ ràng | ⚠️ | Đạt chữ DoD taskbrief (có overwrite flag) nhưng chỉ resume mức video, chưa intermediate (m3) |
| QA 20 frame hoặc blocker cụ thể | ⚠️ | Có QA nhưng B2 (không có chữ Việt) |
| QA ghi pass/partial/fail + tỷ lệ | ⚠️ | Ghi đủ nhưng **75% < 80%** (B1) |
| Retrieval nhận được output để build FTS | ❌ | Chưa chứng minh consume được (M5) + B3 chặn join |
| Code trên nhánh `feature/W2-multimedia-vietnamese-ocr` | ✅ | Code đúng nhánh; log ghi sai tên (m1) |

---

## 🛠️ PHẢI SỬA TRƯỚC RE-REVIEW

1. **frame_id:** map theo `data/metadata/<video_id>_frames.json` (dạng `video_001_f0000`), không dùng filename làm key. Đảm bảo join được `frames.frame_id` và `ocr_results.frame_id`.
2. **bbox:** convert sang `[x, y, w, h]` (`api_contract.md`), `.tolist()` ép kiểu int; cập nhật `M03_OCR.md` cho thống nhất source of truth.
3. **confidence:** lấy giá trị thật (`return_prob=True` / score detection) hoặc ghi `null` "unavailable"; không để toàn 0.0 nếu dùng cho QA/ranking.
4. **Mock mode:** tách thành flag `--mock` tường minh hoặc fail fast khi thiếu lib; không fallback im lặng.
5. **`--sample-only`:** gom đủ ≥100 frame xuyên nhiều video, ưu tiên frame có chữ; output không rỗng; manifest ghi rõ sample.
6. **QA:** bổ sung mẫu tiếng Việt có dấu, đạt ≥80%; nếu chưa đạt phải ghi **BLOCKED** + nguyên nhân + threshold/model cần chỉnh, KHÔNG ghi "Pass".
7. **Manifest full run:** tạo manifest thật cho full batch 15 video (model + version, input/output count, frames_with_text, per-video, created_at, deps, sample vs full).
8. **CLI Windows:** sửa print cảnh báo (ASCII-safe / utf-8 reconfigure) để `--help` và chạy ổn định.
9. **Đồng bộ contract/log:** cập nhật `w2_ocr_completion_contract.md` (bỏ "Đang chờ Approve" nếu đã chạy thật) và experiment log (đúng tên nhánh, không "Pass" khi gate fail, thêm dòng W2 vào bảng tổng hợp).
10. **Gate handoff:** Retrieval import thử OCR vào FTS5 + 1 smoke query (`VINFAST`/`REPORTEURS`/`TET`) trả đúng frame, hoặc sample report đính kèm.

---

## 🧩 ĐỀ XUẤT SỬA CHI TIẾT (CODE)

> Snippet dưới là **đề xuất tham khảo**, chưa apply. Theo VibeCode, Multimedia phải tạo/cập nhật contract rồi mới sửa code. Cấu trúc metadata thật mỗi frame: `{frame_id: "video_001_f0000", timestamp: 3.871, shot_id, frame_path: "data/frames/video_001/frame_0000_3.871s.jpg", thumbnail_path}`.

### Fix B3 — `frame_id` join từ metadata (source of truth)
Không suy ra key từ tên file. Map `basename(frame_path) -> frame_id` từ `data/metadata/<video_id>_frames.json`, lấy luôn `timestamp` canonical:
```python
def load_frame_index(video_id, metadata_dir="data/metadata/"):
    """Map basename(frame_path) -> (frame_id, timestamp) từ metadata M01."""
    meta_path = os.path.join(metadata_dir, f"{video_id}_frames.json")
    if not os.path.exists(meta_path):
        return {}
    with open(meta_path, encoding="utf-8") as f:
        frames = json.load(f).get("frames", [])
    return {
        os.path.basename(fr["frame_path"]): (fr["frame_id"], fr.get("timestamp", 0.0))
        for fr in frames if fr.get("frame_path")
    }

# trong process_video_frames():
frame_index = load_frame_index(video_id)
...
filename = os.path.basename(frame_path)
mapped = frame_index.get(filename)
if mapped is None:
    log_error(error_file, video_id, filename, "frame_id không có trong metadata")
    continue
frame_id, timestamp = mapped   # bỏ parse_timestamp() từ filename
```
→ Bỏ `parse_timestamp()`/`TIMESTAMP_RE` (dùng timestamp canonical). Nếu muốn giữ regex làm fallback thì chỉ dùng khi metadata thiếu.

### Fix B4 + M2 — bbox polygon → `[x, y, w, h]` (int, JSON-safe)
```python
def polygon_to_xywh(box, img_w, img_h):
    """PaddleOCR polygon 4 điểm -> [x, y, w, h] int, clip trong ảnh."""
    pts = np.array(box, dtype=float)
    x_min, y_min = pts.min(axis=0)
    x_max, y_max = pts.max(axis=0)
    x = int(max(0, x_min)); y = int(max(0, y_min))
    w = int(min(img_w, x_max) - x); h = int(min(img_h, y_max) - y)
    return [x, y, w, h]

# khi append record:
"bbox": polygon_to_xywh(box, img.shape[1], img.shape[0]),
```
→ Khớp `api_contract.md:111` + `schema.sql:55-58`; `.tolist()`/`int()` triệt tiêu rủi ro `json.dump` numpy. Đồng bộ luôn `M03_OCR.md:85` sang `[x,y,w,h]`.

### Fix B5 — confidence thật từ VietOCR
```python
text, conf = viet_rec.predict(cropped_pil, return_prob=True)  # trả tuple (text, prob)
if not text or not text.strip():
    continue
conf = float(conf)
```
→ Bỏ nhánh đoán `isinstance(text, tuple)` + `conf = 0.0`. Nếu vì lý do nào đó không lấy được prob, ghi `"confidence": None` (unavailable) thay vì `0.0`.

### Fix B7 + B6 — tách `--mock` tường minh và `--sample-only` gom ≥100 frame
```python
parser.add_argument("--mock", action="store_true",
                    help="Sinh data GIẢ để dev song song (KHÔNG phải OCR thật)")
parser.add_argument("--sample-target", type=int, default=100,
                    help="Số frame tối thiểu cho sample handoff (gom xuyên nhiều video)")
...
if not HAS_OCR and not args.mock:
    raise SystemExit("OCR libs chưa cài. Cài paddleocr/vietocr, hoặc chạy --mock (data giả).")
use_mock = args.mock  # mock CHỈ khi user yêu cầu, không fallback im lặng
```
- Sample mode: dùng budget toàn cục, duyệt video đến khi đủ `--sample-target` frame, ưu tiên frame có text; **bỏ `break` sau video đầu** (`run_ocr.py:241`); gộp tất cả record vào 1 file `sample_v001_ocr_sample.json`.
- Manifest sample ghi rõ `mode: "sample"`, `model: "paddle_det+vietocr_rec"` hoặc `"mock"` đúng thực tế.

### Fix M1 — CLI ổn định trên Windows
Đầu script, trước mọi `print` tiếng Việt:
```python
import sys
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Python 3.7+
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except AttributeError:
    pass
```
→ `--help` và warning chạy được trên console cp1252.

### Fix M3 — manifest full run reproducible
```python
manifest = {
    "mode": "sample" if args.sample_only else "full",
    "engine": "paddle_det+vietocr_rec" if (HAS_OCR and not use_mock) else "mock",
    "model_versions": {"paddleocr": "2.6.2", "vietocr": "vgg_seq2seq", "device": "cpu"},
    "created_at": datetime.utcnow().isoformat() + "Z",
    "videos_processed": videos_done,
    "total_input_frames": len(frame_files),     # luôn là int
    "frames_with_text": total_frames_with_text,
    "total_ocr_records": total_records,
    "per_video": per_video_summary,             # [{video_id, scanned, with_text, records}]
    "elapsed_time_sec": round(elapsed, 2),
}
```

### Fix m6 — thống nhất chuỗi `engine`
Code đang ghi `"paddle_det+vietocr_rec"` (`run_ocr.py:152`), default schema là `'paddleocr+vietocr'` (`schema.sql:61`). Chọn 1 chuẩn (đề xuất theo schema) và đồng bộ cả hai phía.

### Fix B1 + B8 + m1 — đồng bộ log/contract
- `experiment_log.md`: sửa nhánh thành `feature/W2-multimedia-vietnamese-ocr`; đổi kết luận từ "Pass quality gate" → **"BLOCKED — QA 75% < 80%, nguyên nhân + hướng chỉnh"**; thêm dòng W2 vào bảng "Tổng hợp so sánh".
- `w2_ocr_completion_contract.md`: bỏ footer "(Đang chờ Approve)" nếu đã chạy thật, hoặc đổi sang trạng thái thực (vd "Đã chạy data thật — chờ re-review sau fix").

### Fix M5 — gate handoff downstream (smoke)
Sau khi sửa B3/B4, chứng minh Retrieval consume được:
```bash
# import OCR vào SQLite + ocr_fts, rồi smoke 1 query
python pipelines/build_text_index.py --ocr-dir data/ocr/   # hoặc script import tương ứng
# kỳ vọng: query "VINFAST"/"REPORTEURS"/"TET" trả đúng frame_id video_*_fNNNN
```
Đính kèm sample report (query → frame_id khớp) vào PR/contract.

---

## 📎 PHỤ LỤC — BẰNG CHỨNG ĐÃ VERIFY

| Claim | Nguồn verify |
|---|---|
| frame_id canonical = `video_001_f0000` | `data/metadata/video_001_frames.json`; `schema.sql:52`; `database_schema.md:74`; `api_contract.md:71` |
| OCR code dùng filename làm frame_id | `run_ocr.py:110` |
| bbox phải `[x,y,w,h]` | `api_contract.md:111`; `schema.sql:55-58` |
| OCR code lưu polygon | `run_ocr.py:147` |
| confidence luôn 0.0 (thiếu return_prob) | `run_ocr.py:132-137` |
| QA 75%, log ghi pass | `experiment_log.md:187`, `:189` |
| Mock fallback | `run_ocr.py:33-37`, `:158-172` |
| Contract footer "Đang chờ Approve" + tick done | `w2_ocr_completion_contract.md:11`, `:85` |
| CLI Windows crash (ký tự ngoài cp1252) | `run_ocr.py:29` |

### Tự verify trên artifact `C:\Users\Admin\Downloads\ocr.zip`

Giải nén tạm, kiểm trực tiếp JSON (không chỉ dựa report review #2):

| Kiểm | Kết quả đo được |
|---|---|
| Cấu trúc | 15 file `video_*_ocr.json` + `sample_v001_ocr_sample.json` + `ocr_run_manifest.json` + `ocr_errors.jsonl` |
| Engine full batch | **1.249/1.249** record = `paddle_det+vietocr_rec` (real OCR, không mock) |
| frame_id đúng dạng `video_<n>_f<NNNN>` | **0/1.249** (tất cả là `frame_0000_3.871s`) → B3 confirmed |
| confidence == 0.0 | **1.249/1.249** → B5 confirmed |
| bbox | toàn bộ là polygon toạ độ **float** `[[78.0,169.0],...]` (không `[x,y,w,h]`) → B4 confirmed |
| sample handoff | `total_frames_scanned: 48`, `frames_with_text: 0`, `total_ocr_records: 0`, manifest `model: "mock"`, `generated_at: 2026-05-26 06:40:56` → B6 confirmed (artifact hỏng) |

> Ghi chú: bbox là list float (không phải `numpy.ndarray`) ở run này nên `json.dump` không crash — rủi ro M2 vẫn là latent (phụ thuộc version PaddleOCR).
