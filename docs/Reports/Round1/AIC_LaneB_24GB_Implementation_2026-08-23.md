# AIC Làn B 24GB+RTX5060 — Báo cáo triển khai 2026-08-22 → 23

## 1. Final verdict

**LANE B DELIVERABLES COMPLETE cho phạm vi đo được trên 7 nhãn silver hiện có.**
T3.1 (OCR), T1.3 (re-shot parity), T0.4 (exporter cap), T2.1 (benchmark +
duplicate), T2.2 (silver labels), T2.3 (metric harness + raw per-arm), và T1.1
(sweep 4 cấu hình chunking, fused 3-arm) đều có artifact + cổng + kết luận rõ.
Hai cổng đo ra **không thắng**: T1.1 chưa qua cổng thắng-cả-Video-và-Moment ở
k=1/5/20; T1.3 corpus parity vẫn ròng âm kể cả sau khi thêm arm2. Đây là kết
luận hợp lệ của Làn B — nhiệm vụ là **đo**, không phải **thắng**; §1 nguyên tắc
của kế hoạch nói thẳng "ghi số xấu, không im lặng".

Không đổi bất kỳ default nào (`DEFAULT_ARMS`, `DEFAULT_SO400M_CORPUS_DIR`).
Không sửa `backend/`, `frontend/`, `scripts/validate_*`, `scripts/aic_pack_*`.
Mọi artifact mới nằm ở thư mục mới hoặc file mới.

## 2. Nhánh / HEAD

- Bắt đầu phiên OCR trên `Cuong/aic-prelim-r2` tại `e9fb3d9` (cùng merge-base
  với `Cuong/aic-prelim-r1`, điểm PR #63 merge vào `develop`).
- 2026-08-23: kéo `origin/Cuong/aic-prelim-r1` (8 commit Làn A, 22/8) vào nhánh
  bằng `git merge --no-ff` → `85c2d20`. Kiểm trước khi merge:
  `comm -12` trên hai danh sách file thay đổi của hai làn ra **rỗng tuyệt đối**
  — không file nào bị cả hai làn cùng sửa. Merge không có conflict.
- HEAD hiện tại sau toàn bộ việc trong báo cáo này: xem `git log -1`.

## 3. Local commits (Làn B, trước merge)

1. `156e938` — `fix(aic): hai bản vá OCR đã mất, và ba cổng đáng lẽ bắt được chúng`
2. `aa45bc2` — `feat(aic): bộ 24 câu và nhãn silver, dựng từ gói đề gốc chứ không từ bản xuất`
3. `0c11639` — `data(aic): gói bàn giao OCR 873/873, kèm hồ sơ của lần chạy hỏng`
4. `efcbf79` — `feat(aic): benchmark harness + re-shot parity + bỏ cap forensic (T2.3, T1.3, T0.4)`
5. `86e4c32` — `feat(aic): raw top-N từng arm + sweep chunking × corpus (T2.3, đo cho T1.1/T1.3)`
6. `85c2d20` — merge Làn A vào Làn B

Cộng các commit sau báo cáo này cho phần "fused 3-arm" (§9-§10 dưới).

## 4. T3.1 — OCR 873/873

- Engine: `paddleocr+vietocr` cascade, `cuda:0`. `runs/ocr/ocr_meta.json`:
  `videos_completed=873`, `total_expected=total_got=177321`, `total_errors=0`,
  `complete=true`. `total_nonempty=164625` (93% keyframe có chữ đọc được).
- Tốc độ thật: 177 321 keyframe / 35 557s ≈ **4,99 kf/s** — khớp số đo sơ bộ
  trong `runs/ocr_checkpoint20` (~4,94 kf/s) mà kế hoạch dựa vào để tính ~9,7h.
  Chạy thật hết ~9,9h, đúng đường găng đã cảnh báo.
- Schema: `{video_id, n, frame_idx, text, conf, n_boxes}` — khớp interface Làn
  A cần cho kênh BM25 (§7.2 kế hoạch: "khoá ở cấp keyframe (video_id, n)").
- Hai bản vá phát hiện trong lúc chạy, cả hai đã có test hồi quy
  (`tests/test_ocr.py`):
  - [pipelines/ocr_cascade.py](../../pipelines/ocr_cascade.py) — `vt_indices`
    trỏ nhầm vào index gốc `enumerate(boxes_and_texts)` thay vì index vào danh
    sách đã lọc; box nhỏ bị bỏ làm lệch offset, ghi đè text VietOCR sai chỗ
    hoặc crash `list assignment index out of range`.
  - [pipelines/ocr_utils.py](../../pipelines/ocr_utils.py)
    `load_frame_index()` — chỉ đọc layout M01 (`{video_id}_frames.json`); layout
    BTC map-keyframes (`{video_id}.csv`, cột `n/frame_idx/pts_time`) trả `{}`
    một cách im lặng, khiến toàn bộ batch OCR ra `text` rỗng mà cổng đếm theo
    video vẫn xanh (frame vẫn được "scan", chỉ là skip). Vá bằng cách đọc cả
    hai layout, khoá theo cả hai kiểu đệm số 0 (`001.jpg` và `1.jpg`).
- Bàn giao: [runs/ocr/HANDOFF_SUMMARY.txt](../../runs/ocr/HANDOFF_SUMMARY.txt)
  — probe soát q12 (`mazut`, `15.560`, `15.562` đọc được ở `L22_V029` kf51–55,
  đúng ba tín hiệu q12 cần cho T3.2).
- **Trạng thái T3.2 (kênh truy vấn OCR) sau artifact này**: vẫn là việc của Làn
  A (`backend/`) — không tự làm, đúng ranh giới sở hữu.

## 5. T1.3 — Re-shot corpus so400m về parity CLIP

- `python scripts/aic_reshot_corpus.py --in-dir data/aic_corpus_so400m_reshot
  --out-dir data/aic_corpus_so400m_parity --cos-threshold 0.883` → thư mục
  **mới**, không ghi đè. `DEFAULT_SO400M_CORPUS_DIR` không đổi.
- Cổng 1 (số shot): 51 642 → **80 776** shot (dự đoán kế hoạch: 80 776; CLIP đối
  chiếu: 80 760). `n_shots/n_rows = 0,456` ∈ [0.40, 0.50] — **xanh**.
- Cổng 2 (ba ca đã đo): q24 2→**7** (cần ≥6, xanh), q18 6→**10** (cần ≥10,
  xanh), q12 1→**2** (cần 3, đỏ theo chữ — nhưng `kf53`/`kf54` đã tách khỏi
  nhau, đúng điều luật `pick_diverse` cần; `kf54`/`kf55` giữ chung shot vì
  cosine 0,9492, đẩy ngưỡng qua đó phá parity với CLIP — chi tiết
  [runs/reshot_parity/REPORT.md](../../runs/reshot_parity/REPORT.md)).
- Cổng đo (Video@k/Moment@k trên benchmark): **âm ròng**, cả trên arm3 đơn lẻ
  (Phần 1, 13 tệ hơn/8 bằng/0 tốt hơn trên 21 phép so sánh) lẫn trên fused
  3-arm sau khi có `query_en` (Phần 2, §10 dưới). **Đề nghị: chưa promote.**

## 6. T0.4 — Bỏ cap forensic exporter

- [runs/forensics/round1_query_forensics_full.csv](../../runs/forensics/round1_query_forensics_full.csv)
  thêm cột `vi_chars_total`, `vi_tokens`, `tower_budget`, `truncated_by_tower`,
  `en_chars_export`.
- Cổng: q1 `vi_chars_total=173`, `truncated_by_tower=False` — đúng dự đoán.
  q23 `vi_tokens=146`, `truncated_by_tower=True` — đúng dự đoán. Tổng
  **17/25** câu bị tower cắt — khớp con số L2 trong kế hoạch.

## 7. T2.1 — Benchmark + phát hiện trùng

- [data/eval/benchmark_r1.jsonl](../../data/eval/benchmark_r1.jsonl): 25 dòng,
  24 `duplicate_group`, đúng một nhóm trùng `g08 = {query-p1-8-kis,
  query-p1-14-kis}` (SHA-256 khớp sau normalize whitespace).
- Per-query `sha256` khớp `source_normalized_sha256` của manifest Làn A
  **25/25** (đối chiếu chéo — hai làn tính hash độc lập, cùng ra một số).

## 8. T2.2 — Silver labels

[data/eval/silver_r1.jsonl](../../data/eval/silver_r1.jsonl): 9 dòng — 4 `HIGH`
(q12, q18, q19, q24), 2 `MEDIUM` (q4, q13), 1 `LOW` (q3), 2 `NEEDS_MANUAL_LABEL`
(q1, q2). ≥6 HIGH/MEDIUM đạt cổng. Không lấy `human_final` đợt 1 làm oracle —
đúng luật kế hoạch §T2.2 ("21/25 câu là `SUBMITTED_BUT_UNVERIFIED`").

## 9. T2.3 — Metric harness + replay gate

- [scripts/aic_bench.py](../../scripts/aic_bench.py): `Video@{1,5,20,50,100}`,
  `Moment@{1,5,20,50,100}`, temporal error top-1, failure class 8 loại.
- **Cổng replay — GATE GREEN**:
  [runs/bench_r1_baseline/REPORT.md](../../runs/bench_r1_baseline/REPORT.md)
  tái lập trên chính `reviewed_ranked.csv` đợt 1: q12 frame đáp án hạng **97**,
  q19 video hạng **15/42/50/89/100** — khớp số đợt 1 đã biết độc lập.
- Raw top-N từng arm: ban đầu chỉ có `arm3_raw.jsonl` (arm1/arm2 chặn cứng vì
  thiếu `query_en`, xem §11). Sau §10, cả `arm1_raw.jsonl`/`arm2_raw.jsonl`
  đều có, cho cả 5 cấu hình đo ở §10.

## 10. T1.1 — Sweep chunking, hai đợt

### Đợt 1 (22/8, trước khi có `query_en`) — arm3 đơn lẻ

6 cấu hình (`{reshot,parity} × {off,max,mean}`) trên arm3 một mình.
`mean` thắng `off`/`max` trên arm3 đơn lẻ, nhưng **không đủ phạm vi cho cổng
T1.1** — cổng hỏi về fuse 3 arm. Đầy đủ ở
[runs/arm_sweep/REPORT.md](../../runs/arm_sweep/REPORT.md) "Kết quả 1".

### Đợt 2 (23/8, sau khi có `query_en` thật) — fused 3-arm, đúng phạm vi cổng

Script `scripts/aic_arm_raw.py` được thêm `--chunking-profile` (đọc
`QUERY_CHUNKING_PROFILES`/`arms_for_chunking_profile` mà Làn A viết ở
`service.py:82-186`) để chạy đúng 4 cấu hình kế hoạch định nghĩa, gồm hai cấu
hình **trộn** (`max_max_mean`, `mean_off_mean`) mà cờ `--chunking` cũ không làm
được (áp đồng loạt một mode cho mọi arm đã chọn).

Kết quả đầy đủ (bảng, per-query, verdict) ở
[runs/arm_sweep/REPORT.md § Phần 2](../../runs/arm_sweep/REPORT.md). Tóm tắt:

- **Chỉ 2/7 câu di chuyển** giữa 4 cấu hình: q12 (được lợi), q19 (bị hại).
- **`mean_off_mean` trùng khớp `baseline` từng chữ số** — chunking arm1 một
  mình không tạo tín hiệu gì trên 7 nhãn hiện có. Toàn bộ hiệu ứng đến từ arm2.
- `all_mean`/`max_max_mean` thắng ở k=1 (Video 2/7→3/7; `max_max_mean` còn đưa
  Moment@1 0/7→1/7 — ô `OK` duy nhất) nhưng **thua** ở Video@5/20/50 (5/7→4/7),
  cùng do một câu (q19) rớt hạng 3→76-77.
- **Kết luận: chưa qua cổng T1.1** ("thắng trên Video@1/5/20 VÀ Moment@1/5/20"
  — thua ở k=5/20). Không đề nghị đổi `DEFAULT_ARMS`.
- **T1.3 chốt lại**: fused `reshot` vs `parity` (baseline profile, cả 3 arm)
  — parity vẫn regress ở đúng k=5 (Video 5/7→4/7, Moment 3/7→2/7), 0 câu tốt
  lên. Câu hỏi để ngỏ ở Phần 1 ("nếu arm2 lật ngược dấu") **đã có câu trả lời:
  không lật**. Giữ nguyên đề nghị chưa promote.

`aic_arm_raw.py` cũng được thêm `_git_state()` — `RUN.json` giờ tự ghi
`git_commit`/`git_dirty` thay vì phải gõ tay vào đầu `REPORT.md` như Phần 1 (kế
hoạch §14: *"số đo không có SHA là số vứt"*).

## 11. Nguồn `query_en` — trọng số NMT thật, không phải fake translator

Báo cáo Làn A §12 tự ghi chỉ test `--translate` bằng fake/deterministic
translator, không chạy model thật ("không có model artifact/runtime đã được
phê duyệt"). Máy này có GPU + gói đề p1 thật + không bị chặn mạng, nên chạy
thật:

- Model: `vinai/vinai-translate-vi2en-v2` — public trên HF Hub, không gate,
  tự tải (~2,3GB vào cache HF). Chọn vinai vì kế hoạch đã đo nó thắng NLLB qua
  cùng CLIP tower (0,386 vs 0,270, xem `backend/aic/translate.py` docstring).
- Bẫy đã gặp và vá: máy có `sentencepiece` nhưng thiếu `protobuf` — thiếu nó
  thì tokenizer mBART âm thầm rơi về TikToken rồi chết với lỗi khó hiểu
  (comment sẵn trong `translate.py`). Đã `pip install protobuf`.
- Lệnh dùng chính đường `--translate` Làn A viết trong
  `aic_import_btc_package.py`, chạy trên gói `SOTUYEN1-bo-de-thi` thật (25
  file) → [data/eval/queries_p1_vi2en_vinai.jsonl](../../data/eval/queries_p1_vi2en_vinai.jsonl),
  **25/25 dòng `query_en` không rỗng**, TRAKE q16 có `events_en` cho 3 event.
- Đây là artifact **của Làn B** (sinh dữ liệu bằng GPU + model, đúng vai trò
  "chạy job nặng, sinh nhãn" ở §2 kế hoạch) dùng plumbing **của Làn A**
  (code `--translate`). Không nhầm thành T6.1 đã đóng — T6.1 là việc nối cờ
  vào import script, đã xong bên Làn A; việc ở đây là **chạy** cờ đó với model
  thật lần đầu tiên trên gói p1.
- Chất lượng dịch: đúng như kế hoạch đã lường trước, vinai dịch không mượt
  theo nghĩa đen ở một số câu (vd "xe ôm công nghệ" → "drivers hugging
  technology") — chấp nhận được vì model được chọn theo điểm retrieval qua
  CLIP tower, không theo độ mượt câu chữ.

## 12. Automated tests / gates chạy trên cây đã merge

- `ruff check backend scripts tests pipelines` → **PASS** trên toàn bộ file đã
  track. 7 lỗi còn lại đều ở `scripts/q16_*.py`/`extract_gateB_candidates.py`
  — file scratch chưa `git add`, không vào CI.
- `pytest -q tests` → **1221 passed, 3 skipped, 409 subtests passed**, **1
  failed**: `test_aic_service_api.py::test_frame_context_returns_ordered_temporal_neighbours`.

  **Finding cho Làn A, không tự sửa vì là test/invariant của Làn A:** test
  chốt cứng `context["target"]["keyframe_available"] is False` với comment
  *"data/keyframes is absent in this checkout"*. Đúng trên máy 32GB (không có
  thư mục đó). Máy này **có đủ 873 thư mục** `data/keyframes/` (chính là input
  của OCR §4) → cờ lật `True` → fail. Máy thi thật cũng sẽ có `data/keyframes`
  đầy đủ — test này sẽ đỏ ở đó nữa nếu không sửa thành so sánh với trạng thái
  thật của checkout thay vì hằng số `False`.

## 13. Bàn giao cho Làn A

| Việc | Trạng thái | Làn A cần làm gì tiếp |
|---|---|---|
| T3.2 kênh truy vấn OCR | artifact sẵn (§4) | nối `runs/ocr/ocr_keyframes.jsonl` vào BM25/`retrieve_candidates`, việc `backend/` |
| T0.3 `n_events` q16 | vẫn `unresolved`, preflight vẫn RED | chờ BTC trả lời — ngoài tầm cả hai làn |
| T1.1 / T1.3 promote | **cả hai chưa qua cổng** (§10) | không promote `DEFAULT_ARMS` hay `DEFAULT_SO400M_CORPUS_DIR` dựa trên số này |
| `test_frame_context_...keyframe_available` | fail trên máy có `data/keyframes` (§12) | sửa test hoặc invariant, việc `tests/`/`backend/` của Làn A |
| `data/eval/queries_p1_vi2en_vinai.jsonl` | 25/25 có `query_en` thật | dùng làm `--english` cho mọi benchmark p1 tiếp theo; không cần dịch lại |

## 14. File chính

| file | nội dung |
|---|---|
| `runs/ocr/` | OCR 873/873, meta + handoff + log |
| `data/aic_corpus_so400m_parity/` | corpus re-shot, thư mục mới |
| `runs/reshot_parity/REPORT.md` | cổng T1.3 |
| `data/eval/benchmark_r1.jsonl`, `silver_r1.jsonl` | T2.1, T2.2 |
| `runs/bench_r1_baseline/` | cổng replay T2.3 |
| `runs/arm_sweep/` | cả hai đợt sweep, arm3-đơn-lẻ và fused 3-arm |
| `data/eval/queries_p1_vi2en_vinai.jsonl` | `query_en` thật, 25/25 |
| `runs/forensics/round1_query_forensics_full.csv` | T0.4, cột mới |
