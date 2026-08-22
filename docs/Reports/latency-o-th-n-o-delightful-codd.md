# Plan thực thi 5 việc trên máy 32GB

## Context

Năm việc này mở khoá theo thứ tự phụ thuộc, không theo độ khó: (1) có **số eval thật đầu tiên**, (2) **dựng lại điểm tốt nhất đã đo** + mở rộng tập eval thật, (3) nhặt **điểm TRAKE rẻ** đang bỏ, (4) **khử rủi ro định dạng nộp bài**, (5) **đo latency thật** để chốt precompute-vs-live. Tất cả chạy trên corpus/model đã có sẵn trên máy 32GB — không cần GPU, không train lại.

**Quy ước chung (áp dụng mọi bước):**
- Shell PowerShell, đặt `$env:PYTHONUTF8="1"` một lần mỗi phiên (text tiếng Việt làm `print` cuối script crash `UnicodeEncodeError`).
- Gọi script qua venv: `.\.venv\Scripts\python.exe scripts\<name>.py ...`
- Có **hai tập GT khác nhau, đừng lẫn**:
  - `data\eval\aic_ground_truth_btc.jsonl` — tập `q101+` (100 câu), là nơi con số **0.5040/0.5240** được đo. Dùng cho Việc 2a & 4 & 5.
  - `data\eval\gt_timestamps_btc_real.jsonl` → GT thật `r1qNN` (7 câu found), là tập ta đang annotate. Dùng cho Việc 1 & 2b & 3.

---

## Việc 1 — Annotate `t` cho 7 câu found → chạy `aic_eval`

**Mục tiêu:** biến 7 câu `found` (đã có `video_id` + URL, nhưng `t: null`) thành GT có `[s,e]` rồi ra số R@k/Final đầu tiên.

7 câu trong `data\eval\gt_timestamps_btc_real.jsonl`:
- **KIS (5):** `r1q05` `L27_V014`, `r1q09` `L27_V013`, `r1q10` `L30_V017`, `r1q20` `L26_V004`, `r2q18` `L30_V040`
- **TRAKE (2):** `r1q04` `L26_V194` (4 events), `r1q18` `L26_V012` (4 events)

**Bước annotate (browse panel trong Claude Code):**
1. Với mỗi câu, mở field `_watch` (URL YouTube) trong browse panel. Đọc `_evidence`/`_event_vi` để biết cảnh cần tìm.
2. Tua tới cảnh, đọc mốc giây trên thanh thời gian → điền:
   - KIS: `"t": <giây>`, giữ `"w": 2.0`.
   - TRAKE: điền `t` cho **từng** phần tử `events[]` (4 mốc, đúng thứ tự thời gian), giữ `"w_frames": 4`.
3. Điền `"t_source"` mỗi dòng (vd `"youtube_seek, đọc trên thanh thời gian"`) — cần cho gate provenance. `youtube_duration` đã có sẵn để đối chiếu tính hợp lý (t phải < duration).

**Chuyển sang GT frame-range** (`aic_make_gt.py` đọc `fps` thật từ `map-keyframes`, đổi `t→frame`, chặn `t=null`):
```powershell
.\.venv\Scripts\python.exe scripts\aic_make_gt.py data\eval\gt_timestamps_btc_real.jsonl `
  -o data\eval\aic_ground_truth_btc_real.jsonl --require-provenance
```

**Chấm điểm.** `aic_eval` mặc định `--require-full-coverage`: submission phải phủ **mọi** câu trong GT, và **một** file submission chỉ nên chứa cùng loại. Vì GT 7 câu trộn KIS+TRAKE, tách GT theo type rồi chấm với đúng run:
```powershell
# GT KIS-only ← chấm với run KIS/QA có sẵn
.\.venv\Scripts\python.exe scripts\aic_make_gt.py data\eval\gt_timestamps_btc_real.jsonl `
  -o data\eval\gt_btc_real_kis.jsonl --only-type kis --require-provenance
.\.venv\Scripts\python.exe scripts\aic_eval.py runs\btc_real\fused.csv --gt data\eval\gt_btc_real_kis.jsonl

# GT TRAKE-only ← chấm với run TRAKE có sẵn
.\.venv\Scripts\python.exe scripts\aic_make_gt.py data\eval\gt_timestamps_btc_real.jsonl `
  -o data\eval\gt_btc_real_trake.jsonl --only-type trake --require-provenance
.\.venv\Scripts\python.exe scripts\aic_eval.py runs\btc_real\trake.csv --gt data\eval\gt_btc_real_trake.jsonl
```

**Kết quả kỳ vọng / liên kết:** 5 câu KIS engine đã rank-1 → nên có điểm ngay. 2 câu TRAKE (`r1q04`,`r1q18`) engine **trượt hoàn toàn video đúng** → sẽ ra **0**, đây chính là baseline mà **Việc 3** phải kéo lên.

**File chạm:** `data\eval\gt_timestamps_btc_real.jsonl` (điền `t`), sinh `aic_ground_truth_btc_real.jsonl`, `gt_btc_real_kis.jsonl`, `gt_btc_real_trake.jsonl`.

---

## Việc 2 — Dựng lại 0.5040 + mở rộng annotate sang ~20–30 câu unsure

### 2a. Dựng lại điểm trên tập `btc` (100 câu q101+)

Công thức = **3 arm RRF k=3** (đã ghi ở báo cáo, đây là config production):
```powershell
# arm1: VinAI-EN → CLIP + objects (corpus CLIP 512)
.\.venv\Scripts\python.exe scripts\aic_search.py --queries-file data\eval\queries_btc_vi2en_vinai.jsonl `
  --corpus-dir data\aic_corpus --encoder clip --use-objects --density-plan 1,1,1,1,1 --top 100 -o runs\repro\arm1.csv
# arm2: VinAI-EN → SigLIP2-so400m (corpus reshot)
.\.venv\Scripts\python.exe scripts\aic_search.py --queries-file data\eval\queries_btc_vi2en_vinai.jsonl `
  --corpus-dir data\aic_corpus_so400m_reshot --encoder auto --top 100 -o runs\repro\arm2.csv
# arm3: raw-VI → so400m, chunking mean
.\.venv\Scripts\python.exe scripts\aic_search.py --queries-file data\eval\queries_btc_vi.jsonl `
  --corpus-dir data\aic_corpus_so400m_reshot --encoder auto --query-chunking mean --top 100 -o runs\repro\arm3.csv
# fuse + score
.\.venv\Scripts\python.exe scripts\aic_fuse.py runs\repro\arm1.csv runs\repro\arm2.csv runs\repro\arm3.csv --k 3 --top 100 -o runs\repro\fused.csv
.\.venv\Scripts\python.exe scripts\aic_eval.py runs\repro\fused.csv --gt data\eval\aic_ground_truth_btc.jsonl
```
**Chuẩn nhận:** arm3 có `--query-chunking mean` → Mean Final ≈ **0.5240** (config production). Bỏ chunking ở arm3 → **0.5040** (mốc regression cũ). Đạt một trong hai = dựng lại thành công. Nếu lệch: kiểm `data\aic_corpus_so400m_reshot` đúng ngưỡng shot 0.883 (`backend\aic\corpus.py` `SHOT_COS_BY_EMBED_SPACE`), và arm1 chạy trên `data\aic_corpus`.

### 2b. Mở rộng annotate sang ~20–30 câu unsure

Nguồn: `data\eval\btc_real_triage.jsonl` (88 dòng, 81 `unsure`), mỗi dòng có `engine_candidates` (3 video đầu + rank/slot/title) và `evidence`.
1. Ưu tiên các câu `unsure` mà một `engine_candidates` có **title gọi tên chủ thể hiếm** hoặc engine **rank-1 nhiều slot** (dễ xác nhận nhanh nhất).
2. Mở URL/title trong browse panel, xác nhận video đúng → thêm dòng mới vào `data\eval\gt_timestamps_btc_real.jsonl` với `video_id`, `t`, `t_source` (giống Việc 1). Câu không xác nhận được thì để nguyên `unsure`, đừng đoán.
3. Chạy lại khối `aic_make_gt` + `aic_eval` (Việc 1) trên tập đã mở rộng → eval set thật đủ lớn để so cấu hình.

**File chạm:** `runs\repro\*`, `data\eval\gt_timestamps_btc_real.jsonl` (thêm dòng).

---

## Việc 3 — Bật densify TRAKE + điều tra `r1q04`/`r1q18`

Đây là **hai việc tách biệt** — chẩn đoán cho thấy `r1q04`/`r1q18` là **lỗi chọn sai video ở Stage-1**, densify **không** cứu được (densify chỉ thêm frame *trong* video đã chọn).

### 3a. Sửa Stage-1 (nguyên nhân thật của 2 câu miss)
`aic_trake.py` mặc định `--encoder clip` (tower tiếng Anh) trên corpus CLIP → không chạm được không gian so400m; event text lại là tiếng Việt. Docstring của chính script chỉ đúng cách sửa: ghép `--encoder auto` với corpus so400m.
```powershell
.\.venv\Scripts\python.exe scripts\aic_trake.py runs\btc_real\queries_trake.jsonl `
  --corpus-dir data\aic_corpus_so400m_reshot --encoder auto -o runs\trake_so400m.csv
```
**Kiểm tra mở khoá:** grep `runs\trake_so400m.csv` xem video đúng đã vào 100 slot chưa — `r1q04`→`L26_V194`, `r1q18`→`L26_V012`. Nếu chưa, tăng `--stage1-videos` (mặc định 50) và giữ `--hedge-second-video`. Rồi chấm lại với GT TRAKE từ Việc 1:
```powershell
.\.venv\Scripts\python.exe scripts\aic_eval.py runs\trake_so400m.csv --gt data\eval\gt_btc_real_trake.jsonl
```

### 3b. Bật density>1 (cho các câu TRAKE đã chọn ĐÚNG video)
Sau khi video đúng đã nằm trong slot, `--density>1` nội suy thêm frame_id giữa các keyframe để trúng cửa sổ `[s,e]` hẹp nơi keyframe thưa (`INTERPOLATING_DENSITY_PLAN = (1,1,1,2,3)`):
```powershell
.\.venv\Scripts\python.exe scripts\aic_trake.py runs\btc_real\queries_trake.jsonl `
  --corpus-dir data\aic_corpus_so400m_reshot --encoder auto --density 3 -o runs\trake_dense.csv
.\.venv\Scripts\python.exe scripts\aic_eval.py runs\trake_dense.csv --gt data\eval\gt_btc_real_trake.jsonl
```
So Final của `trake_so400m.csv` (density 1) vs `trake_dense.csv` (density 3) — chỉ giữ density>1 nếu **thắng ở cửa sổ hẹp**.

**Checkpoint quan trọng:** density>1 sinh frame_id **không có keyframe shipped**. Script tự cảnh báo (Q-05). Nghiên cứu luật của đội đã kết luận nội suy hợp lệ (`id ∈ [s,e]`), nhưng phải xác nhận validator không loại: chạy `validate_submission ... --format official_zip` (Việc 4) trên bản density và đọc kỹ warning mapped-only trước khi tin.

**File chạm:** `runs\trake_so400m.csv`, `runs\trake_dense.csv`.

---

## Việc 4 — Dry-run nộp bài đầu-cuối

Chuỗi `pack → zip → validate` trên `runs\repro\fused.csv` (Việc 2a) + manifest `data\eval\query_manifest_btc.jsonl`.
```powershell
# 1) Dry-run: in tên file + số dòng, không ghi gì
.\.venv\Scripts\python.exe scripts\aic_pack_submission.py runs\repro\fused.csv `
  --manifest data\eval\query_manifest_btc.jsonl --out-dir runs\pack_dryrun --dry-run
# 2) Pack thật + zip (thêm --debug-pack nếu manifest chưa phải bản official → ép upload_ready=false, kèm DO_NOT_UPLOAD.txt)
.\.venv\Scripts\python.exe scripts\aic_pack_submission.py runs\repro\fused.csv `
  --manifest data\eval\query_manifest_btc.jsonl --out-dir runs\pack_dryrun `
  --zip runs\pack_dryrun\submission.zip --debug-pack
# 3) Validate official_zip (gate cuối; packer cũng chạy nội bộ nhưng chạy tay để đọc lỗi)
.\.venv\Scripts\python.exe scripts\validate_submission.py runs\pack_dryrun\submission.zip `
  --format official_zip --query-manifest data\eval\query_manifest_btc.jsonl
```
**Chuẩn nhận:** validator trả `valid: true`, `missing_queries` rỗng, đúng 100 file `query-<N>-<kis|qa|trake>.csv` trong thư mục `submission/`, ≤100 dòng/file, không header, UTF-8. Đọc `pack_verdict.json` để xác nhận mapping tên `q101 → query-101-kis.csv`. **Đây là lượt tiêu tốn nếu sai định dạng thật (`Force_Last`: lượt cuối được tính)** nên phải sạch lỗi ở đây trước.

**File chạm:** `runs\pack_dryrun\*` (mới).

---

## Việc 5 — Đo latency full 100 câu

**Chốt trước:** NMT là stage đắt & cố định (đề chỉ có tiếng Việt) → **precompute dịch + embedding một lần** rồi retrieval chạy trên vector, không dịch xen kẽ.
```powershell
# precompute dịch (đo s/query) — đã có, chỉ chạy nếu cần regen
.\.venv\Scripts\python.exe scripts\aic_precompute_queries.py --emit translations `
  --queries-file data\eval\queries_btc_kis.jsonl -o runs\precompute\queries_vi2en_vinai.jsonl
```

**Đo theo stage (mỗi script tự in wall-clock, trừ `aic_fuse`):**
- NMT: `aic_translate_queries` in `wrote ... in Xs (Y s/query)`.
- Search từng arm: `aic_search` in `-> {n} slots in {t:.2f}s` mỗi câu; TRAKE tương tự.
- `aic_fuse`: **không** in thời gian → bọc `Measure-Command { ... }` ngoài.
- pack/validate: đọc thời gian từng bước như Việc 4.

**Đo một phát hot-model (translate + 3 arm + fuse trong một tiến trình, load tower một lần):**
```powershell
.\.venv\Scripts\python.exe scripts\aic_service_bench.py   # in total_wall_s, p50/p95, arms{name:ms}
```
**Ngân sách mục tiêu:** tổng full-pipeline 100 câu phải gọn thoải mái trong cửa sổ nộp (2025 là ~3h) để còn thời gian kiểm mắt top-k và nộp lại. Ghi lại số theo stage để chốt **precompute NMT vs dịch live**.

**File chạm:** `runs\precompute\*` (nếu regen); còn lại chỉ đọc số.

---

## Verification (end-to-end)

1. **Việc 1:** `aic_eval` trên `gt_btc_real_kis.jsonl` in Final > 0 cho ≥ vài câu KIS; TRAKE ra 0 (đúng như dự đoán, mở khoá Việc 3).
2. **Việc 2a:** `aic_eval` trên `aic_ground_truth_btc.jsonl` ra ≈ 0.5240 (chunking mean) hoặc 0.5040 (không chunking).
3. **Việc 3:** grep `runs\trake_so400m.csv` thấy `L26_V194`/`L26_V012` trong slot; Final TRAKE tăng so với baseline 0 ở Việc 1.
4. **Việc 4:** `validate_submission --format official_zip` trả `valid: true`, 0 `missing_queries`.
5. **Việc 5:** `aic_service_bench` in `total_wall_s`; tổng theo stage < cửa sổ nộp.
6. **Regression:** `.\.venv\Scripts\python.exe -m pytest tests\test_aic_make_gt.py tests\test_aic_scoring.py -q` xanh sau khi đụng GT/eval.
