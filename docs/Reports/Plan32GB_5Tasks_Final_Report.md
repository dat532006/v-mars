# Plan32GB — 5 việc, báo cáo cuối

**Ngày:** 2026-08-12 · **Máy:** Windows 11, 32 GB RAM, CPU-only · **Nhánh:** `Cuong/aic-prelim-r1`
**Nguồn sự thật:** `docs/Reports/latency-o-th-n-o-delightful-codd.md` ("Plan thực thi 5 việc trên máy 32GB")

Mọi con số dưới đây là **output runtime thật**, đường dẫn artifact ghi kèm để kiểm lại.
Chỗ nào chưa đo được thì ghi thẳng là chưa đo — không có số ước lượng nào bị trình bày
như số đo.

---

## 1. Phase 1 — verify 3 fix cũ + merge PR #61 + CI

### 1.1 Ba fix trước đó — còn nguyên trên HEAD, không regression

| # | Fix | Commit | Trạng thái |
|---|---|---|---|
| 1 | Gate `allow_decoded_frames` theo **provenance log**, không chỉ theo frame span | `edfe0c3` | Còn, đã vào `develop` |
| 2 | Cài `opencv-python-headless` trong CI để cổng frame-exact chạy thật | `0c6cd88` | Còn, đã vào `develop` |
| 3 | Một chủ sở hữu duy nhất cho bộ đề BTC 2025 (bỏ bản trùng dưới `data/eval/`) | `120498a` | Còn, đã vào `develop` |

Không implement lại — chỉ verify. Bằng chứng runtime cho fix #1 nằm ở **§5.4** dưới đây:
frame_id nội suy vẫn **bị từ chối** (662 error) khi không có provenance log.

### 1.2 Merge PR #61 → `develop` + CI thật trên cây đã gộp

```
gh pr view 61 --json state,mergedAt,mergeCommit,baseRefName
{"baseRefName":"develop","headRefName":"Cuong/aic-prelim-r1",
 "mergeCommit":{"oid":"d500b7ee0a7583115a678773ddb54f22e082c093"},
 "mergedAt":"2026-08-12T10:24:48Z","number":61,"state":"MERGED"}
```

CI chạy **trên chính commit merge**, không phải trên nhánh nguồn:

```
gh run list --branch develop --limit 1
completed  success  Merge pull request #61 ...  V-MARS CI  develop  push  31587303677  39s  2026-08-12T10:24:51Z
```

**Nội dung #59 + #60 có thật sự vào `develop` không — kiểm bằng ancestry, không bằng niềm
tin.** Cả hai PR hiện ở trạng thái `CLOSED` với `mergeCommit: null` (chúng nhắm vào nhánh
`Cuong/vi-query-reembed-netcafe` chứ không nhắm `develop`), và nhánh nguồn đã bị xoá khỏi
origin — nhìn qua rất dễ tưởng là nội dung bị rơi. Kiểm thật:

```
PR #59 head=f802e3066a0773eeab2a02b9e06ba0033ba1c846  ANCESTOR of origin/develop
PR #60 head=315e7f2a087e56c5349f9c04a73d65ee09ff9d05  ANCESTOR of origin/develop
```

Cả hai commit đầu nhánh đều là **tổ tiên** của `origin/develop` → nội dung nằm trong cây đã
gộp. Không có commit/evidence/doc nào bị rơi; không resolve conflict bằng cách âm thầm bỏ
thay đổi của một nhánh.

**Không BLOCKED_EXTERNAL** — quyền GitHub có sẵn, merge và CI đều là kết quả thật.

---

## 2. Video Batch 1 — tải xong, đã verify

**HOÀN TẤT.** Đây là long pole và nó đã về đích.

```
done 15/15 parts, 82.41 GiB / 82.41 GiB      (D:/AIC_Videos/download.log)
```

| Hạng mục | Số thật |
|---|---:|
| Zip tải về | 15/15 |
| Tổng byte tải | 82,41 GiB |
| File `.mp4` trên đĩa | **873** |
| Dung lượng video | **77,3 GiB** |
| `D:` còn trống | 310,1 GiB |
| `C:` còn trống | 2,0 GiB (không đụng tới — toàn bộ nằm trên `D:`) |

Phân bố: L21 29 · L22 31 · L23 25 · L24 43 · L25 88 · L26 498 · L27 16 · L28 24 · L29 23 · L30 96.

**Verify (không phải "tải xong là xong"):** đối chiếu **từng entry trong từng zip** với file
trên đĩa, so khớp kích thước giải nén:

```
TOTAL zip mp4 entries=912  missing=0  size_mismatch=0     -> runs/download_verify.json
```

912 entry vs 873 file là do `Videos_L25_b.zip` (39 entry) trùng hoàn toàn với phần đã giải
nén từ `L25_a` — đã kiểm riêng: 39/39 có mặt, 0 lệch kích thước. Dòng log
`(0 new files)` là lành tính, không phải giải nén hỏng.

**Khớp corpus 1:1 cả hai chiều:**

```
data/aic_corpus:                873 video trong corpus, 0 thiếu file mp4
data/aic_corpus_so400m_reshot:  873 video trong corpus, 0 thiếu file mp4
mp4 local không có trong corpus: 0
```

Downloader dùng: `scripts/aic_download_videos.py` (curl có resume, chấp nhận theo
size-equality, ưu tiên nhóm L27/L30/L26 để mở khoá annotate sớm). Không đoán URL, không
đoán credential.

---

## 3. Việc 1 — GT thật cho 7 câu `found`

**PARTIAL, và ranh giới rất rõ:** 7/7 câu KIS `found` đã có timestamp thật, verify bằng mắt
trên frame decode thật. 2 câu TRAKE **không annotate được** và được ghi lại là không
annotate được, chứ không đoán bừa.

### 3.1 Công cụ làm được việc này

`scripts/aic_contact_sheet.py` (mới): trải đều frame decode thật của cả video thành **một
ảnh lưới**, mỗi ô in sẵn `f{frame_idx} t={pts_time:.2f}`. fps luôn lấy từ `map-keyframes`
(không dùng `cv2.CAP_PROP_FPS`), `pts_time` đọc **sau** `cap.read()`. Nhờ vậy việc "giây thứ
mấy?" trở thành: đọc một tấm sheet → chọn ô → chạy lại trên khoảng hẹp → lặp tới bước nhảy
1 frame. Không có tấm sheet này thì không có §3.2.

### 3.2 9 dòng KIS đã annotate (7 câu `found` + 2 câu thêm ở Việc 2b)

| query | video | frame | t (s) | nguồn bằng chứng |
|---|---|---:|---:|---|
| r1q05 | L27_V014 | 7340 | 293,60 | contact sheet + `runs/probe/goats` |
| r1q06 | L26_V056 | 6372 | 254,88 | `L26_V056_all/_plate/_first.jpg` |
| r1q09 | L27_V013 | 5084 | 203,36 | `runs/probe/khom` |
| r1q10 | L30_V017 | 3039 | 121,56 | `runs/probe/trio` |
| r1q11 | L30_V057 | 3061 | 122,44 | `L30_V057_all/_shadow.jpg` |
| r1q12 | L26_V200 | 4483 | 179,32 | `L26_V200_all/_deco/_cut.jpg` |
| r1q13 | L30_V095 | 2860 | 114,40 | `L30_V095_all/_lens/_swab.jpg` |
| r1q20 | L26_V004 | 6107 | 244,28 | `runs/probe/panna` |
| r2q18 | L30_V040 | 1027 | 41,08 | `runs/probe/nani` |

Ưu tiên bằng chứng video local thật, không dựa YouTube. Mọi `t_source` đều trỏ tới file có
thật (đã quét regex đối chiếu: "referenced-but-missing: none").

**GT sinh lại được, không phải chép tay:**

```
python scripts/aic_make_gt.py data/eval/gt_timestamps_btc_real.jsonl --only-type kis --require-provenance -o runs/_gt_check.jsonl
[aic_make_gt] 873 videos in map
[aic_make_gt] wrote runs/_gt_check.jsonl (9 queries: kis=9)
REGENERATED GT == committed GT (identical)
```

### 3.3 Điểm trên GT thật

```
python scripts/aic_eval.py runs/btc_real/fused_gt.csv --gt data/eval/gt_btc_real_kis.jsonl
r1q05 R@1=0.00 R@5=1.00 ... Final=0.800     r1q13 R@1=1.00 ... Final=1.000
r1q06 R@1=1.00 ... Final=1.000              r1q20 R@1=1.00 ... Final=1.000
r1q09 R@1=1.00 ... Final=1.000              r2q18 R@1=0.00 R@5=0.00 R@20=0.00 R@50=0.00 R@100=1.00  Final=0.200
r1q10 R@1=0.00 R@5=1.00 ... Final=0.800
r1q11 R@1=0.00 R@5=1.00 ... Final=0.800
r1q12 R@1=1.00 ... Final=1.000
------------------------------------------------------------
Coverage: 9/9 GT queries have a submission
Mean Final Score: 0.8444
```

5 dòng GT đầu cho 0,7600; thêm 4 dòng nữa thành 0,8444.

> **Thiên lệch phải nói ra:** 4 dòng thêm ở Việc 2b bắt đầu từ chính top-1 của engine, nên
> 0,8444 **không phải** ước lượng không thiên lệch của chất lượng hệ thống. Nó là "khi engine
> tìm đúng thì nó đúng ở hạng mấy". Con số dùng để so sánh cấu hình, không dùng để báo cáo
> năng lực.
>
> Đã **từ chối** một ứng viên (r3q12 / L24_V003: diễn viên mặc đồ đoàn màu đen-vàng, không
> phải đồ bóng đá) — phương pháp có từ chối thật, không phải đóng dấu cho đủ số.

### 3.4 Hai câu TRAKE: BLOCKED, có lý do cụ thể

Cả hai đều thiếu 2/4 sự kiện BTC mô tả **trong bản cắt đã ship**:

- **r1q04 / L26_V194** — event 1 = f4707 (t=188,28), event 4 = f5857 (t=234,28) đã xác minh.
  Event 2 bị giấu sau cú cut cứng f5281→f5282; event 3 không có vì cái đĩa ráo nước xuất
  hiện lúc f5820 thì **đã đầy sẵn**.
- **r1q18 / L26_V012** — event 1 = f2908 (t=116,32), event 2 = f2425 (t=97,00) đã xác minh.
  Event 3 (cắt đậu) không bao giờ lên hình; event 4 không có cảnh đặt chảo / bật lửa.

Giữ `t: null` + `_status` + `_verified_events` + `_blocker`. Cổng fail-closed hoạt động đúng:

```
python scripts/aic_make_gt.py data/eval/gt_timestamps_btc_real.jsonl --only-type trake --require-provenance
[aic_make_gt]   PROBLEM: line 1: r1q04: event 0 't' is null -- still awaiting annotation
[aic_make_gt]   PROBLEM: line 9: r1q18: event 0 't' is null -- still awaiting annotation
[aic_make_gt] FAIL: 2 bad row(s); no output written        (exit 1)
```

**Hệ quả: không có GT TRAKE nào tồn tại**, nên Việc 3 không thể chấm điểm TRAKE. Xem §5.

---

## 4. Việc 2 — tái lập baseline + mở rộng GT thật

### 4.1 Tái lập chính xác, không chỉnh số

`scratchpad/repro.sh` chạy lại đủ 3 arm + fuse RRF k=3 vào `runs/repro/`, chấm trên
`data/eval/aic_ground_truth_btc.jsonl` (bộ 100 câu q101+ — **không phải** bộ BTC-real
`r1qNN`):

| Cấu hình | Mean Final Score | Kỳ vọng của plan |
|---|---:|---:|
| fused, arm3 `--query-chunking mean` | **0,5240** | 0,5240 ✅ |
| fused, arm3 không chunking | **0,5040** | 0,5040 ✅ |
| arm1 (clip + objects) | 0,3920 | — |
| arm2 (so400m EN) | 0,4260 | — |
| arm3 mean (so400m VI) | 0,3420 | — |
| arm3 plain (so400m VI) | 0,2860 | — |

`Coverage: 100/100` ở tất cả các dòng. Artifact: `runs/repro/scores.txt`.
Không sửa query, không nới GT, không chỉnh report để khớp.

### 4.2 Mở rộng GT BTC-real

5 → **9** dòng KIS thật (chi tiết ở §3.2). Chỉ nhận dòng nào xác nhận được bằng frame
decode thật; không bịa cho đủ quota 20–30. Số lượng thật thấp hơn khoảng plan mong đợi và
báo cáo đúng như vậy.

**Trở ngại cần biết:** `aic_eval` mặc định `--require-full-coverage` và **báo lỗi** khi
submission có query_id không có GT:

```
ERROR: 76 submitted query_id(s) have no ground truth
```

Không có cờ nghịch đảo để lọc. Cách xử lý: cắt CSV theo đúng tập query_id có GT
(`runs/btc_real/fused_gt.csv`) rồi chấm bản cắt — **bản chạy gốc không bị đụng vào**.

---

## 5. Việc 3 — tách Stage-1 khỏi density

### 5.1 Kết luận ngắn: đề xuất của plan đã là hiện trạng, và nó không đủ

Plan bảo: nếu video đúng chưa vào slot thì tăng `--stage1-videos` (mặc định 50). Đã chạy.
Kết quả:

| Bản chạy | md5 | r1q04 → L26_V194 | r1q18 → L26_V012 |
|---|---|---|---|
| `runs/btc_real/trake.csv` (có sẵn) | `ad3f2708` | KHÔNG | KHÔNG |
| `runs/trake_so400m.csv` (lệnh của plan) | `ad3f2708` | KHÔNG | KHÔNG |
| `runs/trake_so400m_s200.csv` (`--stage1-videos 200`) | `ad3f2708` | KHÔNG | KHÔNG |
| `runs/trake_dense.csv` (`--density 3`) | `183e3293` | KHÔNG | KHÔNG |
| `runs/trake_clip.csv` (tower clip, corpus clip) | `6292ba7c` | KHÔNG | KHÔNG |

Ba bản đầu **giống nhau từng byte**. Nghĩa là lệnh plan đề xuất chính là baseline đang có,
và mở rộng stage-1 lên 200 không đổi một byte nào.

### 5.2 Vì sao — đo thật, không đoán

Chạy lại đúng hàm stage-1 của script (`rank_candidate_videos`) và in vị trí video đúng
(`runs/stage1_diag.py`):

```
=== r1q04 -> L26_V194 ===
  [events_en] prefilter rank of L26_V194: 3/873   DP(stage1=50) rank: 3   DP(stage1=873) rank: 3
  [events_vi] prefilter rank of L26_V194: 1/873   DP(stage1=50) rank: 4   DP(stage1=873) rank: 4
=== r1q18 -> L26_V012 ===
  [events_en] prefilter rank: 150/873   DP(stage1=50): None   DP(stage1=873): 129
  [events_vi] prefilter rank: 178/873   DP(stage1=50): None   DP(stage1=873): 146
```

**Hai kiểu hỏng khác hẳn nhau**, và `--stage1-videos` không chữa được kiểu nào:

- **r1q04: stage-1 KHÔNG hỏng.** Video đúng đứng hạng 3 (`events_en`, chính là ngôn ngữ bản
  chạy dùng — log: `CLIP event language: 7 en`). Nó rơi ở **khâu chia slot**: code chỉ lấy
  `ranked_videos[0]` + `ranked_videos[1]`, hạng 3 trở đi không bao giờ có một dòng nào.
  (Ghi chú: với `events_vi` prefilter xếp nó **hạng 1**, rồi DP re-rank đẩy xuống hạng 4.
  n=1, chưa đủ để kết luận gì — ghi lại để theo dõi.)
- **r1q18: stage-1 hỏng thật.** Hạng 150/873. Không chính sách chia slot nào cứu được.

### 5.3 Sửa đúng chỗ hỏng: `--hedge-videos` + `--min-slots-per-video`

`scripts/aic_trake.py` — tổng quát hoá "primary + hedge thứ 2" thành vòng lặp N video có
ngân sách slot (`slot_budget`). **Mặc định không đổi hành vi**, và điều đó được chứng minh
chứ không tuyên bố:

```
runs/trake_regress.csv   md5 = ad3f2708254260ac20cfcfa04be6f2f1
runs/trake_so400m.csv    md5 = ad3f2708254260ac20cfcfa04be6f2f1   (giống hệt)
```

Với `--hedge-videos 4 --min-slots-per-video 15`:

```
r1q04: L26_V208=54, L26_V082=16, L26_V194=15, L26_V311=15   <<< L26_V194 VÀO SLOT, slot đầu #71
r1q18: L26_V198=55, L26_V072=15, L26_V142=15, L26_V329=15   <<< L26_V012 vẫn VẮNG
```

**1/2 mục tiêu của plan đạt được.** r1q04 xong; r1q18 vẫn ngoài tầm vì hạng 150.

**Cái giá phải trả — đo thật, và tôi đã phải sửa nó hai lần:**

| query | video top | slot trước | slot sau (`4/15`) | slot 1–5 đổi? | hạng đầu tiên khác |
|---|---|---:|---:|---|---:|
| r1q04 | L26_V208 | 54 | 54 | không | #6 |
| r1q16 | L24_V038 | 81 | 55 | không | #6 |
| r1q18 | L26_V198 | 72 | 55 | không | #6 |
| r2q10 | L21_V031 | 95 | 55 | không | #8 |
| r2q22 | L22_V027 | 90 | 55 | không | #8 |
| r3q01 | L26_V176 | **100** | **55** | không | #14 |
| r3q24 | L25_V084 | 72 | 55 | không | #6 |

Giảm ngân sách làm `build_trake_answers` tính lại `depth_plan`, nên **cả số lượng lẫn thứ
tự** tuple của video top đều đổi. Slot 1–5 giữ nguyên ở cả 7 câu → k=1 và k=5 an toàn;
k=20/k=50 xê dịch cả hai chiều. Đây là **đánh đổi đuôi của video top lấy đầu của video
khác**, chỉ đáng khi thật sự nghi video top là sai.

> **Hai lần tôi viết sai và phải sửa** (ghi lại vì đúng loại lỗi mà convention của dự án
> này tồn tại để chặn):
> 1. Bản đầu viết "k≤50 không đụng tới" → sai, slot 1–50 có đổi từ #6.
> 2. Bản thứ hai viết "video top giữ nguyên 54 tuple" → đó là số của **riêng r1q04**; 6 câu
>    còn lại bị **cắt** xuống 55 (r3q01 mất 45 slot). Bảng trên là số đo cho cả 7 câu.
>
> Help text CLI và runbook đã sửa theo bảng này.

**Không chấm được điểm TRAKE.** Không có GT TRAKE (§3.4), nên "L26_V194 vào slot 71" là sự
thật về slot, **không** phải cải thiện Final Score đã đo. Không có con số TRAKE nào để khoe.

### 5.4 Density: không dùng để chữa Stage-1, và nó còn tự gây hại

Đo được ở `--density 3`, cả 7 câu:

```
runs/trake_dense.csv:   r1q04: L26_V208=100   (một video duy nhất, mọi câu)
runs/trake_so400m.csv:  r1q04: L26_V208=54, L26_V082=46
```

Density thổi phồng pool ứng viên của video top đủ để nó **nuốt trọn 100 slot**, **xoá sạch
hedge** — đúng cái cơ chế duy nhất phòng khi stage-1 chọn sai. Đây là hồi quy thật, đo trên
dữ liệu thật. Reserve chữa được:

```
runs/trake_dense_reserve.csv (--density 3 --min-slots-per-video 20):
  r1q04: L26_V208=80, L26_V082=20     (7/7 câu đều giữ lại hedge)
```

**Cổng provenance vẫn nguyên vẹn — đây là fix #1 của Phase 1, verify bằng runtime:**

| File | `--mapped-only` | errors |
|---|---|---:|
| `runs/trake_so400m.csv` (density 1) | PASS (exit 0) | 0 |
| `runs/trake_dense.csv` (density 3) | **FAIL (exit 1)** | 662 |
| `runs/trake_dense_reserve.csv` | **FAIL (exit 1)** | 663 |

```
ERR: {'row': 3, 'field': 'frame_id', 'message': 'L26_V208:4692 is not a mapped keyframe frame_id'}
```

Frame do `--density` nội suy **không thể** giả dạng frame operator decode thật. Không có
regression, không phải STOP.

> **⚠ Cảnh báo cho plan Việc 3:** plan viết "phải xác nhận validator không loại: chạy
> `validate_submission ... --format official_zip`". **Cổng đó không bắt được.** Đã thử thật:
> gói toàn frame_id nội suy density-3 vẫn cho `valid: true`, 0 error, 0 warning ở
> `--format official_zip`. `official_zip` là cổng **định dạng**, không phải cổng provenance.
> Cổng provenance là `--mapped-only` trên `aic_ranked_csv`. Làm theo plan y nguyên sẽ ra
> một tín hiệu xanh giả.

---

## 6. Việc 4 — dry-run nộp bài đầu-cuối

Chuỗi `ranked CSV → pack → ZIP → validate official_zip` trên `runs/repro/fused_mean.csv`
(bản 0,5240 của Việc 2a) với manifest chính thức.

### 6.1 Đường chính — sạch

```
# 1) dry-run
python scripts/aic_pack_submission.py runs/repro/fused_mean.csv --manifest data/eval/query_manifest_btc.jsonl --out-dir runs/pack_dryrun --dry-run
official ruler: .../query_manifest_btc.jsonl @ 100 queries (sha pin: off)
query-101-kis.csv  100 rows ... (exit 0)

# 2) pack thật + zip
wrote 100 file(s), 10000 row(s) -> runs\pack_dryrun\submission.zip
verdict: upload_ready=True -> runs\pack_dryrun\pack_verdict.json

# 3) validate
python scripts/validate_submission.py runs/pack_dryrun/submission.zip --format official_zip --query-manifest data/eval/query_manifest_btc.jsonl
[validate] OK VALID -- 10000 rows
{"valid": true, "errors": [], "warnings": [], "profile": "official",
 "files": 100, "total_rows": 10000, "missing_queries": []}
```

Audit định dạng đầy đủ (đọc thẳng trong zip, không tin log):

| Tiêu chí | Kết quả |
|---|---|
| Số entry | 100, tất cả dưới `submission/` |
| Tên file khớp `query-<N>-<kis\|qa\|trake>.csv` | 100/100, 0 vi phạm |
| Số dòng mỗi file | đúng 100 (max ≤ 100 ✅) |
| Có dòng header lọt vào không | không file nào |
| UTF-8 decode | 100/100 |
| Số cột | 2 ở toàn bộ 10 000 dòng |
| `pack_verdict.json` | `manifest_is_official: true`, `coverage_ok: true`, `upload_ready: true`, `zip_sha256: 8db2da45…` |

`q101 → query-101-kis.csv` — mapping tên xác nhận đúng.

### 6.2 Nhánh TRAKE cũng đã chạy thật

Manifest chính thức 100 câu **toàn KIS**, nên đường chính **không** đụng tới biến thể
`qa`/`trake`. Đã ép chạy riêng (debug pack, id đổi sang dạng official `q401…q407`):

```
submission/query-401-trake.csv   100 dòng, 5 cột
  L26_V208,3994,4561,4608,4690
[validate] OK VALID -- 700 rows   {"valid": true, "files": 7, "missing_queries": []}
```

### 6.3 Cổng an toàn — thử cả chiều hỏng

| Tình huống | Kết quả thật |
|---|---|
| Manifest không chính thức, **không** `--debug-pack` | **Từ chối trước khi ghi một byte**, exit 2, thư mục out không được tạo |
| Submission chứa query_id ngoài manifest | `ERROR: 80 query id(s) ... absent from the manifest`, exit 2 |
| query_id không đúng dạng số official (`r1q04`) | `ERROR: refusing to pack: query_id 'r1q04' has no official query number`, exit 2 |
| `--debug-pack` | zip **đổi tên** thành `submission_DEBUG_DO_NOT_UPLOAD.zip`, ghi `DO_NOT_UPLOAD.txt` liệt kê cổng trượt, `upload_ready: false` |

**KHÔNG upload portal thật. Không gửi email/tin nhắn BTC.** ZIP tạo ra ở đây chỉ chứng minh
định dạng đúng — `upload_ready: true` là phán quyết về **định dạng**, không phải quyết định
nộp bài. Và như §5.4 đã chỉ ra, nó cũng không kiểm provenance frame.

---

## 7. Việc 5 — latency thật

### 7.0 Số cũ trong plan không dùng được — và vì sao

`scratchpad/repro.sh` đo thời gian bằng `printf ... $(echo "$t1 - $t0" | bc)`. **Máy này không
có `bc`**, nên mọi stage đều ghi `0.00 s`. Toàn bộ `runs/repro/timing.txt` là rác — nếu ai đó
đọc file đó mà tin, họ sẽ tin rằng cả pipeline chạy tức thời. Thay bằng `time.perf_counter`
bọc quanh `subprocess.run` của **đúng các lệnh đó**: harness ở `runs/latency/latency_cli.py`
(đặt cạnh output để chạy lại được), kết quả ở `runs/latency/cli_latency.json`.

### 7.1 Đường CLI nguội — 100 câu, mỗi lệnh nạp lại model

| Stage | Wall (s) | ms/query |
|---|---:|---:|
| arm1 (clip + objects) | 30,40 | 304,0 |
| arm2 (so400m EN) | 129,84 | 1 298,4 |
| arm3 (so400m VI, chunking mean) | 217,78 | 2 177,8 |
| fuse RRF k=3 | 0,35 | 3,5 |
| eval | 0,24 | — |
| pack + zip | 0,82 | — |
| validate official_zip | 0,23 | — |
| **Tổng** | **379,66 s (6 phút 20)** | |

Tất cả `rc=0`. Đây là chi phí **nguội**: mỗi lệnh nạp lại tower của nó. Đó chính là cái
operator phải chờ khi chạy bằng script rời.

Hai điều đáng chú ý:

- **Hạ nguồn gần như miễn phí.** Fuse + eval + pack + validate cộng lại là **1,64 s** cho cả
  100 câu. 99,6 % của 379 s nằm ở ba arm retrieval.
- **arm3 đắt gấp 7 lần arm1** (217,78 s vs 30,40 s) trong khi đóng góp điểm đơn lẻ thấp nhất
  (0,3420 — §4.1). Nó vẫn đáng giữ vì fusion cần nó (0,5240 so với 0,5040 khi bỏ chunking),
  nhưng nếu có lúc phải cắt để kịp giờ thì đây là chỗ cắt.

### 7.2 Đường service nóng — model nạp một lần, 100 câu qua API thật

```
python scripts/aic_service_bench.py --base http://127.0.0.1:8010 \
  --queries data/eval/queries_btc_vi.jsonl --english data/eval/queries_btc_vi2en_vinai.jsonl
{"queries": 100, "arms": ["arm1","arm2","arm3"], "k": 3, "top": 100,
 "total_wall_s": 273.92, "mean_ms": 2739.2,
 "p50_ms": 2918.3, "p95_ms": 4385.4, "max_ms": 6231.2,
 "degraded_queries": []}
```

Server báo `all AIC arms hot` trước khi bench chạy; 0 câu degraded.

**So sánh thẳng — và kết quả không như trực giác:**

| | Tổng 100 câu |
|---|---:|
| CLI nguội, 3 arm (30,40 + 129,84 + 217,78) | 378,02 s |
| Service nóng, 3 arm + fusion, cùng 100 câu | **273,92 s** |
| Chênh lệch ≈ chi phí nạp model của 3 tiến trình | ~104 s |

Service nóng nhanh hơn **~28 %**, không phải nhanh hơn một bậc. Nạp model chỉ chiếm ~27 %
chi phí nguội; **~73 % là compute per-query thật** (encode + matmul trên 3 corpus) và cái đó
service nóng không xoá được. Nói "service nóng để khỏi chờ nạp model" là đúng một phần
nhưng che mất phần lớn hơn.

### 7.2b 🔴 Số này chậm hơn số đang ghi trong runbook ~1,9 lần

`AIC_Operator_Runbook.md` §3.2 ghi **p50 1.551 ms · p95 2.158 ms · max 2.555 ms** cho đúng
đường này. Đo lại hôm nay: **p50 2.918 · p95 4.385 · max 6.231 ms**.

Cùng cấu hình (3 arm, `k=3`, `top=100`), cùng nguồn dịch (`by_translation_source: typed`
100/100), server báo hot trước khi bench, không **job của dự án** nào chạy song song
(download đã xong, đo CLI đã xong, bench chạy một mình).

**Một ứng viên cụ thể cho nguyên nhân — chưa chứng minh được.** Kiểm process lúc viết báo
cáo này:

```
Name            Id        CPU(s)  WS_MB
python       25056      2587,75   2464     <- job NMT đang đo
Zalo         20288      1067,44    213
ssText3d.scr 22836       491,38    181     <- screensaver 3D
chrome       21992       388,81    719
```

**Screensaver `ssText3d.scr` đã ăn 491 giây CPU**, và Zalo 1067 giây. Các phép đo hôm nay
đều chạy không người trông. Không chứng minh được nó chạy đúng lúc bench, nên đây là **giả
thuyết, không phải kết luận** — nó chỉ khớp được **một nửa**: đúng là **hai** phép đo độc lập
hôm nay (bench service và precompute NMT ở §7.3) đều chậm hơn giá trị đã ghi trước đây, nên
nguyên nhân nhiều khả năng nằm ở **máy** chứ không ở code retrieval. Nhưng **độ lớn không
khớp**: service chậm **1,9×** còn NMT chỉ chậm **1,25×**. Một nguồn nhiễu CPU dùng chung lẽ ra
phải kéo cả hai xuống gần bằng nhau. Vậy giả thuyết screensaver **chưa** giải thích xong §7.2b.

**Hành động cho đêm thi:** tắt screensaver và các app nền (Zalo/Chrome) **trước** khi đo
hoặc khi chạy thật, rồi đo lại. Đây là việc phải làm dù giả thuyết đúng hay sai.

Xử lý con số: đã cập nhật runbook sang số mới **và giữ lại số cũ kèm cảnh báo**, thay vì
lặng lẽ ghi đè. Không ai được lập kế hoạch theo số cũ, và cũng không ai bị dẫn dắt tin rằng
chênh lệch này đã được giải thích xong.

### 7.3 Chốt precompute NMT vs dịch live

Plan mở Việc 5 bằng một quyết định đã chốt sẵn ("NMT là stage đắt & cố định → precompute").
Việc của bước này là **đo để xác nhận hoặc bác bỏ**, không phải để nhắc lại.

**Đo thật, hôm nay** — `scripts/aic_precompute_queries.py --emit translations --model vinai`
trên `data/eval/queries_btc_vi.jsonl`, bọc `time.perf_counter` quanh `subprocess.run`:

```json
{"stage": "precompute_translate_vinai", "rc": 0,
 "wall_s": 1342.87, "queries": 100, "s_per_query": 13.429}
```
→ `runs/latency/precompute_translate.json`

**Đặt cạnh chi phí retrieval của cùng 100 câu:**

| Stage | 100 câu | / câu | Trả ở đâu |
|---|---:|---:|---|
| NMT VinAI (precompute) | **1 342,87 s** (22 ph 23) | 13,43 s | **ngoài** cửa sổ nộp, một lần |
| Retrieval 3 arm + fusion (service nóng, §7.2) | 273,92 s (4 ph 34) | 2,74 s | trong cửa sổ, mỗi lượt chạy |

**NMT đắt gấp ~4,9 lần toàn bộ retrieval.** Đây là con số quyết định: dịch **không phải** một
stage phụ, nó là stage đắt nhất của cả pipeline. Chốt của plan đúng, và giờ có số đỡ lưng.

**Hệ quả cụ thể cho đêm thi.** Nếu dịch live, mỗi lượt chạy lại 100 câu tốn
13,43 + 2,74 ≈ **16,2 s/câu → ~27 phút**, và operator **ngồi chờ trong cửa sổ**. Với
precompute, lượt chạy lại chỉ còn **4 ph 34** — tức là chạy lại được ~6 lần trong cùng khoảng
thời gian mà bản live chỉ chạy được 1. Với cửa sổ ~3 h, khác biệt này là số lượt thử, không
phải sự tiện nghi.

**Ba điều phải nói rõ, kẻo báo cáo này bị đọc quá tay:**

1. **Bench "live NMT" hôm nay KHÔNG đo được live NMT.** Chạy
   `aic_service_bench --allow-nmt` trên 20 câu trả về `by_translation_source: {"cache":
   {"n": 20}}` — cả 20 câu trúng cache dịch có sẵn. Vậy nên
   `runs/latency/bench_livenmt/latency_live_nmt.json` (p50 3 409,8 ms) **là số của đường
   cache, không phải của đường NMT**, và không được trích dẫn như chi phí dịch live. Số live
   NMT duy nhất đang có vẫn là số cũ trong runbook §3.2: **p50 7 154 ms, n=6** — mẫu quá nhỏ
   để chốt gì, và tôi không chạy lại được nó trong phiên này vì cache đã ấm.
2. **13,43 s/câu đã bao gồm một lần nạp model VinAI (~1,7 GB).** Log có
   `Loading weights: 100%|██████████| 519/519`. Tôi **không tách** phần nạp ra khỏi phần dịch,
   nên 13,43 s/câu là **trần**, chi phí dịch thuần ở trạng thái ổn định thấp hơn. Không suy ra
   được thấp hơn bao nhiêu nếu không đo thêm.
3. **Số này chậm hơn số cũ, nhưng chậm ít hơn nhiều so với §7.2b.** Runbook ghi
   **1 071,7 s (10,72 s/query)** cho đúng lệnh này; hôm nay **1 342,87 s (13,43 s/query)** →
   **1,25×**, trong khi đường service chậm **1,9×**. Hai tỉ lệ **không khớp nhau**, nên giả
   thuyết "một nguyên nhân chung ở máy" (§7.2b) giải thích được *chiều* lệch nhưng **không
   giải thích được độ lớn**. Tôi để nguyên nó ở mức giả thuyết chưa chứng minh.

**Quyết định:** giữ nguyên **precompute**. Đường dịch live chỉ là phương án dự phòng khi có
câu sửa gấp giữa chừng, và khi dùng thì phải biết là đang trả ~13 s cho riêng câu đó.

---

## 8. Test + lint

### 8.1 Toàn bộ suite — xanh

```
$env:PYTHONUTF8="1"; .\.venv\Scripts\python.exe -m pytest -q
792 passed, 1 skipped, 1 warning, 18 subtests passed in 125.24s (0:02:05)
```
`rc=0`. Cảnh báo duy nhất là `UserWarning: faster-whisper is not installed`
(`pipelines/run_asr.py:25`) — pipeline ASR không nằm trong phạm vi phiên này và tự
xuống thang đúng cách. Câu skip là câu skip có điều kiện sẵn có, không phải test mới bị tắt.

### 8.2 Lint + format — xanh

```
.\.venv\Scripts\ruff.exe check backend/ scripts/ pipelines/ tests/    -> All checks passed!   (rc=0)
.\.venv\Scripts\ruff.exe format --check backend/ scripts/ tests/      -> 153 files already formatted (rc=0)
```
`format --check` được chạy riêng chứ không chỉ `check`: đây đúng là cổng đã làm hỏng CI
trong quá khứ, và lần này nó bắt thật — `scripts/aic_contact_sheet.py` và
`scripts/aic_download_videos.py` (hai file mới của phiên này) lệch format, đã chạy
`ruff format` trước khi báo xanh.

### 8.3 Test mới thêm trong phiên này

4 test trong `tests/test_aic_trake_pipeline.py` (file này: 15 passed), khoá đúng những
điều §5 khẳng định:

| Test | Khoá điều gì |
|---|---|
| `test_hedge_video_defaults_are_the_old_primary_plus_hedge` | mặc định `2 / 0` cho ra đúng output cũ → mọi số TRAKE đã đo trước đây không bị đổi ngầm |
| `test_reserve_reaches_videos_the_greedy_split_starves` | không có reserve thì video hạng 3+ **không có slot nào**; có reserve thì đủ 4 video, mỗi video ≥ sàn |
| `test_density_no_longer_silently_deletes_the_hedge` | `--density 3` gộp về 1 video; thêm reserve thì hedge quay lại |
| `test_slot_budget_never_oversubscribes` | ngân sách không bao giờ âm (âm sẽ bị `build_trake_answers` đọc là "không giới hạn") |

### 8.4 Không chạy gate frontend — và vì sao

Phiên này **không đụng** `frontend/`. File đã sửa (`git diff --stat`) đúng 4:
`data/eval/gt_timestamps_btc_real.jsonl`, `docs/Reports/AIC_Operator_Runbook.md`,
`scripts/aic_trake.py`, `tests/test_aic_trake_pipeline.py`. File **mới** (chưa track):
`scripts/aic_contact_sheet.py`, `scripts/aic_download_videos.py`,
`data/eval/gt_btc_real_kis.jsonl`, báo cáo này, và các artifact dưới `runs/` — cả hai
script mới đều nằm trong phạm vi `ruff check` + `format --check` ở §8.2. Không có gì thuộc
`frontend/`, nên lint/test frontend **không được chạy** — và không được ghi là PASS.

---

## 9. Blocker & việc chưa xong — nói thẳng

| # | Việc | Trạng thái | Vì sao / cần gì |
|---|---|---|---|
| B1 | GT TRAKE cho r1q04 + r1q18 | **PENDING_MANUAL, có thể là không bao giờ** | 2/4 event BTC mô tả **không có trong bản cắt đã ship** (§3.4). Không phải làm chưa xong — nhiều khả năng là không annotate được. Cần BTC làm rõ, hoặc bỏ 2 câu này khỏi tập TRAKE nội bộ. |
| B2 | Chấm điểm TRAKE | **BLOCKED bởi B1** | Không có GT TRAKE → không có Final Score TRAKE nào trong báo cáo này. "L26_V194 vào slot 71" là sự thật về slot, không phải điểm. |
| B3 | `r1q18 → L26_V012` vào slot | **CHƯA XONG** | Hạng 150/873 ở prefilter. Đây là lỗi retrieval thật, không phải lỗi chia slot. Cờ mới không cứu được và tôi không giả vờ là cứu được. |
| B4 | Cổng parity keyframe (`aic_frame_probe verify`) | **BLOCKED_EXTERNAL** | Video đã về (§2) nên lý do cũ hết hiệu lực, nhưng **kho ảnh keyframe ~200 GB chưa có trong checkout** → exit 2, `parity UNVERIFIED`. Đã sửa runbook cho đúng lý do mới. |
| B5 | Chênh lệch latency 1,9× so với runbook | **CHƯA GIẢI THÍCH ĐƯỢC** | §7.2b. Số mới đã vào runbook kèm cảnh báo; nguyên nhân chưa truy ra. Giả thuyết screensaver **không đủ**: cùng ngày, NMT chỉ chậm 1,25× (§7.3) — một nguồn nhiễu CPU dùng chung lẽ ra phải kéo cả hai xuống gần bằng nhau. |
| B9 | Chi phí **dịch live** | **CHƯA ĐO ĐƯỢC** | `aic_service_bench --allow-nmt` trả `by_translation_source: cache` cho cả 20/20 câu → đo trúng đường cache, không phải đường NMT (§7.3). Số live duy nhất vẫn là n=6 cũ trong runbook. Muốn đo thật phải xoá cache dịch trước. Không ảnh hưởng quyết định precompute (NMT precompute đã đo thật và đắt gấp ~4,9 lần retrieval). |
| B6 | GT BTC-real chỉ 9 dòng KIS | **PARTIAL, cố ý** | Plan mong 20–30 dòng. Chỉ nhận dòng nào xác nhận được bằng frame thật; đã từ chối ứng viên không đạt. Thiếu số lượng còn hơn bịa GT. |
| B7 | Thiên lệch chọn mẫu của 0,8444 | **ĐÃ GHI, chưa khắc phục** | 4 dòng GT thêm bắt đầu từ top-1 của engine (§3.3). Muốn hết thiên lệch thì phải annotate mù, tốn nhiều giờ hơn. |
| B8 | Công việc mới của phiên này chưa commit | **CỐ Ý** | Yêu cầu: "Không push/merge ngoài phần Phase 1 đã được giao nếu không có authorization rõ ràng." Phase 1 (#61) đã merge đúng phần được giao; mọi thứ khác nằm ở working tree, chờ lệnh. |

**Không** upload portal thật. **Không** gửi email/tin nhắn BTC. Không có bước nào trong báo
cáo này chạm tới hệ thống của BTC.

---

## 10. Verdict

### PHASE 1 — **APPROVE / DONE**

Ba fix cũ còn nguyên trên HEAD và fix #1 được verify bằng runtime chứ không bằng đọc code
(§5.4). PR #61 đã merge vào `develop` (`d500b7e`), **CI chạy thật trên commit merge và
success**. Không có `BLOCKED_EXTERNAL` nào ở phần này.

### VIDEO BATCH 1 — **DONE, VERIFIED**

873 mp4 / 77,3 GiB, 15/15 zip, **0 thiếu, 0 lệch kích thước**, khớp corpus 1:1 hai chiều.
Long pole đã đóng. Cổng parity keyframe vẫn UNVERIFIED nhưng vì lý do khác (B4).

### PHASE 2 — **PARTIAL**, chi tiết từng việc:

| Việc | Verdict | Một câu |
|---|---|---|
| 1 — GT 7 câu `found` | **PARTIAL** | 7/7 KIS xong, verify bằng frame decode thật; 2 câu TRAKE **không annotate được** (B1) và được ghi đúng như vậy. |
| 2a — tái lập baseline | **PASS** | 0,5240 và 0,5040 tái lập **chính xác**, không chỉnh gì. |
| 2b — mở rộng GT | **PARTIAL** | 9 dòng thật thay vì 20–30. Thiếu số lượng, không thiếu tính trung thực. |
| 3 — Stage-1 rồi density | **PARTIAL** | `r1q04` vào slot được nhờ cờ mới; `r1q18` **không** (lỗi retrieval thật). Không chấm được điểm TRAKE (B2). Density bị bác bỏ **và** phát hiện nó xoá hedge. |
| 4 — dry-run nộp bài | **PASS** | `valid: true`, 0 `missing_queries`, 100 file đúng tên/đúng số dòng/không header/UTF-8, mọi cổng an toàn thử cả chiều hỏng. |
| 5 — latency | **PASS, kèm hai cảnh báo** | Có số thật cho CLI nguội, service nóng và precompute NMT; chốt **precompute** có số đỡ lưng (NMT 13,43 s/câu vs retrieval 2,74 s/câu — đắt gấp ~4,9 lần). Cảnh báo: chậm hơn số cũ 1,9× **chưa giải thích được** (B5), và chi phí dịch **live** vẫn chưa đo được (B9). |

### Ba điều quan trọng nhất rút ra

1. **Đề xuất kỹ thuật của plan cho Việc 3 là sai chỗ.** `--stage1-videos` không phải nút cần
   vặn — video đúng của `r1q04` đã nằm hạng 3 từ trước, nó chết ở khâu **chia slot**. Đo mới
   ra được; grep output thì không.
2. **`--format official_zip` không phải cổng provenance.** Plan bảo dùng nó để xác nhận
   BTC không loại id nội suy. Nó cho `valid: true` trên đúng cái gói mà `--mapped-only` loại
   với 662 error. Ai làm theo plan y nguyên sẽ nhận một tín hiệu xanh giả.
3. **Density không chỉ "không giúp" — nó lấy mất hedge.** Ở `--density 3`, video top ăn trọn
   100 slot ở 7/7 câu, xoá sạch cơ chế phòng hờ duy nhất cho việc chọn sai video.

### Điều KHÔNG được suy ra từ báo cáo này

- Không có bằng chứng nào cho thấy điểm TRAKE tăng. Không có GT TRAKE.
- 0,8444 **không phải** năng lực hệ thống — có thiên lệch chọn mẫu, đã ghi ở B7.
- Mọi số latency ở §7 đo trên **máy 32 GB ở nhà**, không phải máy thi. Dùng để so tương đối
  giữa các stage và để chốt precompute-vs-live; **không** dùng làm ngân sách thời gian cam kết
  cho đêm thi.
- ZIP tạo được **không** đồng nghĩa upload-ready về nội dung. **Không upload bài thật.**
