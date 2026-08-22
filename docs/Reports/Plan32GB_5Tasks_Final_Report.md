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

## 3. Việc 1 — GT thật cho các câu `found`

**PARTIAL, và ranh giới rất rõ.** Phân loại đúng (sửa ở R7 theo Codex F-REP-003 — cách viết
"7 câu found" cũ trộn hai nhóm khác nhau vào một con số):

| Nhóm | Số câu | Trạng thái |
|---|---:|---|
| KIS `found` trong triage (`btc_real_triage.jsonl`, có bằng chứng title độc lập) | 5 | ✅ có timestamp thật |
| KIS thêm ở Việc 2b (bắt đầu từ ứng viên engine, xác minh bằng mắt) | 4 | ✅ có timestamp thật |
| KIS thêm ở R7 (r1q02, r1q08, r1q14 — decode + xác minh bằng mắt) | 3 | ✅ có timestamp thật |
| TRAKE `found` trong triage | 2 | 🔴 BLOCKED, `t=null`, có lý do viết ra |

Tức **12 dòng KIS** có timestamp, **2 dòng TRAKE** không annotate được và được ghi lại là
không annotate được, chứ không đoán bừa. `7/7 câu found` ở bản trước là 5 KIS + 2 TRAKE —
và 2 TRAKE trong đó chưa bao giờ có timestamp.

### 3.1 Công cụ làm được việc này

`scripts/aic_contact_sheet.py` (mới): trải đều frame decode thật của cả video thành **một
ảnh lưới**, mỗi ô in sẵn `f{frame_idx} t={pts_time:.2f}`. fps luôn lấy từ `map-keyframes`
(không dùng `cv2.CAP_PROP_FPS`), `pts_time` đọc **sau** `cap.read()`. Nhờ vậy việc "giây thứ
mấy?" trở thành: đọc một tấm sheet → chọn ô → chạy lại trên khoảng hẹp → lặp tới bước nhảy
1 frame. Không có tấm sheet này thì không có §3.2.

### 3.2 12 dòng KIS đã annotate (5 `found` + 4 ở Việc 2b + 3 ở R7)

| query | video | frame | t (s) | nguồn bằng chứng |
|---|---|---:|---:|---|
| r1q02 † | L21_V029 | 10926 | 364,20 | caption HTV "ĐỒNG NAI: 2 HỔ MẸ BENGAL QUÝ HIẾM SINH 5 CON…" trên frame decode |
| r1q08 † | L22_V030 | 18364 | 734,56 | frame decode: bé gái đeo con mực đỏ, cầm túi giấy, quầy IKAYAKI |
| r1q14 † | L21_V027 | 26907 | 896,90 | frame decode: tượng cát 1 patin + 2 ván, vòm khắc "Арена" + caption St. Petersburg |
| r1q05 | L27_V014 | 7340 | 293,60 | contact sheet + `runs/probe/goats` |
| r1q06 | L26_V056 | 6372 | 254,88 | `L26_V056_all/_plate/_first.jpg` |
| r1q09 | L27_V013 | 5084 | 203,36 | `runs/probe/khom` |
| r1q10 | L30_V017 | 3039 | 121,56 | `runs/probe/trio` |
| r1q11 | L30_V057 | 3061 | 122,44 | `L30_V057_all/_shadow.jpg` |
| r1q12 | L26_V200 | 4483 | 179,32 | `L26_V200_all/_deco/_cut.jpg` |
| r1q13 | L30_V095 | 2860 | 114,40 | `L30_V095_all/_lens/_swab.jpg` |
| r1q20 | L26_V004 | 6107 | 244,28 | `runs/probe/panna` |
| r2q18 | L30_V040 | 1027 | 41,08 | `runs/probe/nani` |

† ba dòng thêm ở R7. Ưu tiên bằng chứng video local thật, không dựa YouTube. Mọi `t_source`
đều trỏ tới file có thật (đã quét regex đối chiếu: "referenced-but-missing: none").

**GT sinh lại được, không phải chép tay:**

```
python scripts/aic_make_gt.py data/eval/gt_timestamps_btc_real.jsonl --only-type kis --require-provenance -o data/eval/gt_btc_real_kis.jsonl
[aic_make_gt] 873 videos in map
[aic_make_gt] wrote data/eval/gt_btc_real_kis.jsonl (12 queries: kis=12)
```

**GT kiểm lại được bằng máy, không chỉ bằng câu văn (R7, Codex F-GT-002).** Mỗi dòng KIS
nay mang khối `t_repro` gồm `source` + `source_bytes` + `source_sha256` + `frame_idx` +
`fps` + `command`, và `scripts/aic_gt_verify.py` giải mã lại đúng frame đó rồi so:

```
python scripts/aic_gt_verify.py --video-root D:/AIC_Videos/videos/video --decode --hash --out runs/gt_verify/report.json
  [OK ] r1q02  L21_V029  t=364.2   VERIFIED_BY_DECODE
  … (12 dòng)
KIS rows            : 12
verified by decode  : 12      ← t == frame_idx/fps, sha256 video khớp, pts decoder khớp t
metadata-only       : 0
failed              : 0
TRAKE rows (t=null) : 2 — no timestamp to verify, see blocker B1/B2
PASS: every KIS row re-derives from its own metadata
```

Không có video thì công cụ chỉ báo `CONSISTENT_METADATA_ONLY` — **không** báo VERIFIED.

### 3.3 Điểm trên GT thật

```
python scripts/aic_eval.py runs/btc_real/fused_gt.csv --gt data/eval/gt_btc_real_kis.jsonl
r1q02 Final=0.800   r1q09 Final=1.000   r1q12 Final=1.000   r1q20 Final=1.000
r1q05 Final=0.800   r1q10 Final=0.800   r1q13 Final=1.000   r2q18 Final=0.200
r1q06 Final=1.000   r1q11 Final=0.800   r1q14 Final=0.000
r1q08 Final=1.000
------------------------------------------------------------
Coverage: 12/12 GT queries have a submission
Mean Final Score: 0.7833
```

5 dòng GT đầu cho 0,7600; thêm 4 dòng thành 0,8444; thêm 3 dòng R7 **xuống 0,7833** — vì
r1q14 rơi về 0,000 (engine đúng video nhưng frame lệch 0,53 s ngoài cửa sổ ±2 s).

> 🔴 **Thiên lệch phải nói ra — bản sửa R7 (Codex F-GT-001).** Bản trước viết "4 dòng thêm
> bắt đầu từ top-1 của engine". Kiểm lại `runs/btc_real/fused.csv`: **12/12** video GT đều
> là video engine xếp **rank 1** — 5 dòng `found` gốc cũng vậy, chỉ khác là chúng có thêm
> bằng chứng title độc lập. Nghĩa là tập GT này **là tập engine đã tìm ra**, không phải mẫu
> ngẫu nhiên của 88 câu BTC.
>
> Vì vậy **0,7833 là số chẩn đoán có điều kiện** trên một tập con thuận lợi — đọc là "khi
> engine tìm đúng video thì nó đúng frame ở hạng mấy". Nó **không** là năng lực hệ thống,
> **không** so sánh được với 0,5240 của tập 100 câu synthetic, và **không** được trích ra
> ngoài mà thiếu câu này. 76/88 câu BTC vẫn chưa có GT nào (blocker B6).
>
> Phương pháp có từ chối thật: 5 ứng viên đã bị loại sau khi decode và nhìn tận mắt
> (r1q01, r1q23, r1q24, r2q01, r3q12) — xem `data/eval/gt_annotation_queue.jsonl`.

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

Chạy lại đủ 3 arm + fuse RRF k=3 vào `runs/repro/`, chấm trên
`data/eval/aic_ground_truth_btc.jsonl` (bộ 100 câu q101+ — **không phải** bộ BTC-real
`r1qNN`).

> **Sửa ở R7 (Codex F-REP-004):** bản trước ghi công cho `scratchpad/repro.sh`. File đó
> **không tồn tại** — không có trên đĩa, không có trong `git log --all`. Các lệnh thật đã
> chạy nằm trong log của chính thư mục artifact (`runs/repro/arm1.log`, `arm2.log`,
> `arm3_mean.log`, `arm3_plain.log`, `fuse_mean.log`, `fuse_plain.log`), và bước chấm điểm
> tái lập lại được **trong 1 giây** bằng đúng hai lệnh dưới đây (đã chạy lại ở R7):
>
> ```
> python scripts/aic_eval.py runs/repro/fused_mean.csv  --gt data/eval/aic_ground_truth_btc.jsonl   → 0.5240
> python scripts/aic_eval.py runs/repro/fused_plain.csv --gt data/eval/aic_ground_truth_btc.jsonl   → 0.5040
> ```
>
> Hai lệnh này giờ là check F1/F2 trong `scripts/review_plan32gb_5tasks.ps1`, chạy thật chứ
> không grep `scores.txt` nữa.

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

5 → 9 → **12** dòng KIS thật (chi tiết ở §3.2; 3 dòng cuối thêm ở R7). Chỉ nhận dòng nào
xác nhận được bằng frame decode thật; không bịa cho đủ quota 20–30. Số lượng thật thấp hơn
khoảng plan mong đợi và báo cáo đúng như vậy.

**Thiếu bao nhiêu và vì sao — có sổ, không chỉ có câu văn (R7, Codex F-GT-003).**
`data/eval/gt_annotation_queue.jsonl` ghi cả 88 câu BTC, mỗi câu một dòng:

| Kết cục | Số câu | Nghĩa |
|---|---:|---|
| `accepted` | 12 | đã có timestamp trong GT |
| `blocked` | 2 | đúng video, nhưng bản cắt đã ship thiếu event → không viết được `t` |
| `rejected` | 5 | đã decode ứng viên và nhìn tận mắt, **không phải** câu đó (lý do ghi cụ thể) |
| `open` | 69 | chưa review được bằng mắt |

Vì sao 69 câu còn `open`: batch 1 phần lớn là bản tin "60 Giây", nên **metadata không giúp
được nữa** — quét toàn bộ 873 file `media-info` cho các danh từ đặc trưng của query
(`hổ con`, `cực quang`, `phi hành gia`, `SpaceX`) trả về **0 kết quả**, vì đoạn cần tìm nằm
*bên trong* một bản tin có tiêu đề chung chung. Đường còn lại là decode ứng viên engine rồi
nhìn từng cửa sổ — đúng cách R7 làm ra 3 dòng mới và loại 4 ứng viên. Nó chạy được nhưng
tốn người, và nó **kéo theo thiên lệch của engine** (§3.3). Trạng thái giữ **PARTIAL**,
blocker B6 vẫn mở.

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

Không có regression ở cổng `--mapped-only`, không phải STOP.

> 🔴 **Sửa ở R7 (Codex F-PROV-002).** Bản trước viết "frame do `--density` nội suy **không
> thể** giả dạng frame operator decode thật". Câu đó **sai**. Cả hai đều là số nguyên nằm
> giữa hai keyframe của cùng một video: không phép tính nào phân biệt được. Cái phân biệt
> được là **bằng chứng đã giải mã**, mà lúc đó bằng chứng ấy là một boolean do **client**
> gửi, phủ cả dòng — bấm chọn 1 moment của tuple TRAKE 4 event thì cả 4 frame được ghi vào
> log provenance, và một request viết tay hoặc một lần sửa file JSON không chữ ký cũng làm
> được y hệt. Xem §11.C để biết cổng nay dựa vào cái gì.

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
định dạng đúng — `upload_ready: true` không phải quyết định nộp bài.

> **Cập nhật R7:** câu "và nó cũng không kiểm provenance frame" ở bản trước đã **hết đúng**
> — vì đó chính là lỗ Codex F-PROV-001. Cổng provenance nay là một số hạng AND của
> `upload_ready` ở **cả** `/api/aic/export` **lẫn** `aic_pack_submission.py`. Dry-run 100
> câu đã chạy lại bằng code mới (§11.D):
> `provenance: valid=True (0 row(s) rest on a server-attested decode, corpus data/aic_corpus_so400m_reshot)`,
> `ranked_sha256: 27e5de72…`, `zip_sha256: 8db2da45…` (byte y hệt bản cũ — gói này vốn toàn
> keyframe BTC nên cổng mới không đổi kết quả của nó, chỉ đổi việc kết quả đó **được kiểm**).

---

## 7. Việc 5 — latency thật

### 7.0 Số cũ trong plan không dùng được — và vì sao

`runs/repro/timing.txt` ghi `0.00 s` cho **cả 6 stage** — đọc file là thấy. Nguyên nhân:
script tạo ra nó tính hiệu thời gian bằng `bc`, mà **máy này không có `bc`**. (Script đó
không được commit và **không còn tồn tại** trong repo — sửa ở R7 theo Codex F-REP-004, bản
trước gọi nó là `scratchpad/repro.sh` như thể đây là một artifact kiểm lại được.) Toàn bộ
`timing.txt` là rác — ai đọc mà tin sẽ tin rằng cả pipeline chạy tức thời. Thay bằng
`time.perf_counter`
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
816 passed, 1 skipped, 1 warning, 18 subtests passed in 136.46s (0:02:16)      ← R7
792 passed, 1 skipped, 1 warning, 18 subtests passed in 125.24s (0:02:05)      ← bản trước R7
```
`rc=0`. Cảnh báo duy nhất là `UserWarning: faster-whisper is not installed`
(`pipelines/run_asr.py:25`) — pipeline ASR không nằm trong phạm vi phiên này và tự
xuống thang đúng cách. Câu skip là câu skip có điều kiện sẵn có, không phải test mới bị tắt.

### 8.2 Lint + format — xanh

```
.\.venv\Scripts\ruff.exe check backend/ scripts/ pipelines/ tests/    -> All checks passed!   (rc=0)
.\.venv\Scripts\ruff.exe format --check backend/ scripts/ tests/      -> 157 files already formatted (rc=0)
```
`format --check` được chạy riêng chứ không chỉ `check`: đây đúng là cổng đã làm hỏng CI
trong quá khứ, và lần này nó bắt thật — `scripts/aic_contact_sheet.py` và
`scripts/aic_download_videos.py` (hai file mới của phiên này) lệch format, đã chạy
`ruff format` trước khi báo xanh. Ở R7 nó bắt thêm 4 file nữa (`aic_gt_verify.py`,
`aic_provenance_probe.py`, `test_aic_frame_provenance.py`, `test_aic_pack_submission.py`),
cũng format lại trước khi báo xanh.

### 8.3 Test mới thêm trong phiên này

`tests/test_aic_trake_pipeline.py` (17 passed sau R7) khoá đúng những điều §5 khẳng định:

| Test | Khoá điều gì |
|---|---|
| `test_hedge_video_defaults_are_the_old_primary_plus_hedge` | mặc định `2 / 0` cho ra đúng output cũ → mọi số TRAKE đã đo trước đây không bị đổi ngầm |
| `test_reserve_reaches_videos_the_greedy_split_starves` | không có reserve thì video hạng 3+ **không có slot nào**; có reserve thì đủ 4 video, mỗi video ≥ sàn |
| `test_density_no_longer_silently_deletes_the_hedge` | `--density 3` gộp về 1 video; thêm reserve thì hedge quay lại |
| `test_slot_budget_never_oversubscribes` | ngân sách không bao giờ âm (âm sẽ bị `build_trake_answers` đọc là "không giới hạn") |
| `test_density_without_a_reserve_warns_that_it_is_deleting_the_hedge` † | R7: hai cờ tự huỷ nhau thì **phải nói ra** |
| `test_density_with_a_reserve_does_not_warn` † | cảnh báo đúng lúc xung đột, không phải mỗi lần dùng `--density` |

† thêm ở R7. Danh sách test mới của R7 cho phần provenance nằm ở §11.H.

### 8.4 Gate frontend

**Trước R7:** phiên này không đụng `frontend/`, nên lint/test frontend không được chạy và
không được ghi là PASS.

**Từ R7 thì có đụng**, vì F-PROV-002 buộc UI phải khai provenance **theo từng frame** chứ
không phải một boolean cho cả dòng (`frontend/src/aic/{types.ts,api.ts,framePick.ts}` và
test của nó). Nên gate frontend **đã chạy thật** — số ở §11.H.

---

## 9. Blocker & việc chưa xong — nói thẳng

| # | Việc | Trạng thái | Vì sao / cần gì |
|---|---|---|---|
| B1 | GT TRAKE cho r1q04 + r1q18 | **PENDING_MANUAL, có thể là không bao giờ** | 2/4 event BTC mô tả **không có trong bản cắt đã ship** (§3.4). Không phải làm chưa xong — nhiều khả năng là không annotate được. Cần BTC làm rõ, hoặc bỏ 2 câu này khỏi tập TRAKE nội bộ. |
| B2 | Chấm điểm TRAKE | **BLOCKED bởi B1** | Không có GT TRAKE → không có Final Score TRAKE nào trong báo cáo này. "L26_V194 vào slot 71" là sự thật về slot, không phải điểm. |
| B3 | `r1q18 → L26_V012` vào slot | **PARTIAL — nguyên nhân đã đo xong, hai chiến lược đã đo, vẫn KHÔNG phục vụ được** | R9 chạy được trên máy 32GB (§12). Additive prior: 129 → **14** ở weight 2.0, mà weight đó làm r1q04 gãy 3 → 6. RRF: r1q04 → **1**, r1q18 tốt nhất → **6**. Không cấu hình nào đưa `L26_V012` vào 2 video được phục vụ. Hai giả thuyết chuẩn hoá của R8 **bị bác bỏ bằng số**. Phát hiện mới: `context_vi` được hai importer ghi và **không nơi nào đọc** — một mình nó xếp target 4/873. |
| B4 | Cổng parity keyframe (`aic_frame_probe verify`) | **FAIL — đo được rồi, và nó đỏ** (§13) | Kho keyframe **có sẵn trên máy** (13+1 zip, 28,66 GB) — báo cáo cũ ghi BLOCKED_EXTERNAL là **sai**, xem §13.1. Giải nén xong: 873/873 video, **177 321 ảnh = đúng số dòng corpus**. Chạy thật trên 25 video / 4 mức fps: **72/122 khớp offset 0, 50 lệch**. Lệch tập trung ở fps ≠ 25: 29,97 chỉ **20,0%** khớp, 30,0 được 62,5%, còn 25,0 được 92,5%. Nguyên nhân nằm trong `map-keyframes` **BTC ship**: `frame_idx = floor(pts_time × fps)` (§13.2). |
| B5 | Chênh lệch latency 1,9× so với runbook | **CLOSED (2026-08-13); tooling đã verify runtime ở R9 (§12.4)** | `docs/Reports/B5_latency_1p9x_diagnosis.md`. Không phải hệ thống chậm đi — **trung vị bị nhiễm**: 18/100 câu chạy sạch đạt **0,64×** số cũ (nhanh hơn), 82 câu dính đợt tranh CPU đạt 1,96×; tốc độ nền hai lần đo bằng nhau (**0,98×**). Lập luận "1,9× vs 1,25× nên không cùng nguyên nhân" **sai tiền đề**: nó giả định nhiễu chạy liên tục; với nhiễu theo đợt, lần chạy dài gấp 4,9 lần pha loãng thành tỉ lệ nhỏ hơn — hai tỉ lệ khác nhau là *dự đoán* của giả thuyết. Còn mở: tiến trình nào. Đã vá lỗ hổng đo (`started_at` per-query + `aic_cpu_sentinel.ps1` + `b5_join.py`). |
| B9 | Chi phí **dịch live** | **CLOSED ở R10 (§14.7)** | Controlled miss trên service cô lập 8011 trả `translation_source=nmt`, n=1 cold end-to-end **3883 ms**; cache chỉ tồn tại trong RAM process probe và biến mất khi dừng. Đây không phải steady-state p50. |
| B6 | GT BTC-real chỉ **12** dòng KIS (9 trước R7) | **PARTIAL, cố ý** | Plan mong 20–30 dòng. R7 thêm 3 dòng bằng decode + nhìn tận mắt, loại 4 ứng viên. Metadata đã cạn (quét 873 file media-info cho danh từ đặc trưng → 0 kết quả), đường còn lại tốn người và kéo theo thiên lệch engine. Sổ đầy đủ 88 câu: `data/eval/gt_annotation_queue.jsonl` (12 accepted / 2 blocked / 5 rejected / 69 open). |
| B7 | Thiên lệch chọn mẫu của điểm trên GT thật | **CLOSED ở R10 (§14)** | Vòng r1 giữ seed `20260813`, xem đủ 321/321 point và chốt 25/25 verdict trước reveal. Fused blind = **0,1760** trên denominator 25, clean sensitivity = **0,1636** trên 22 query sau khi loại công khai 3 contamination. `0,7833` cũ chỉ còn là chẩn đoán có điều kiện. |
| B8 | Công việc của phiên trước chưa commit | **RESOLVED** | Đã commit và mở PR #63 (6 commit, HEAD `0310ba3` trước R7). Mục này đóng; công việc của R7 nằm trong commit mới của cùng PR. |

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
Long pole đã đóng. Cổng parity keyframe đã đo và **FAIL**: 72/122 khớp offset 0, 50 lệch;
chi tiết và rủi ro contract nằm ở §13.

### PHASE 2 — **PARTIAL**, chi tiết từng việc:

| Việc | Verdict | Một câu |
|---|---|---|
| 1 — GT các câu `found` | **PARTIAL** | 5 KIS `found` + 4 (Việc 2b) + 3 (R7) = **12 dòng KIS** có timestamp, verify bằng frame decode thật; 2 câu TRAKE **không annotate được** (B1) và được ghi đúng như vậy. |
| 2a — tái lập baseline | **PASS** | 0,5240 và 0,5040 tái lập **chính xác**, không chỉnh gì; R7 chấm lại live bằng chính scorer. |
| 2b — mở rộng GT | **PARTIAL** | 12 dòng thật thay vì 20–30, kèm sổ audit 88 câu. Thiếu số lượng, không thiếu tính trung thực. |
| 3 — Stage-1 rồi density | **PARTIAL** | `r1q04` vào slot được nhờ cờ mới; `r1q18` **không** (lỗi retrieval thật). Không chấm được điểm TRAKE (B2). Density bị bác bỏ **và** phát hiện nó xoá hedge — R7 thêm cảnh báo runtime cho đúng tổ hợp cờ đó. |
| 4 — dry-run nộp bài | **PASS sau khi sửa P1 ở R7** | `valid: true`, 0 `missing_queries`, 100 file đúng tên/đúng số dòng/không header/UTF-8, mọi cổng an toàn thử cả chiều hỏng. Trước R7 `upload_ready` **không** kiểm frame provenance (F-PROV-001) — nay có, và có 6 gói thật chứng minh (§11.D). |
| 5 — latency | **PASS, kèm một cảnh báo** | Có số thật cho CLI nguội, service nóng và precompute NMT; chốt **precompute** có số đỡ lưng (NMT 13,43 s/câu vs retrieval 2,74 s/câu — đắt gấp ~4,9 lần). Cảnh báo cũ "chậm 1,9× chưa giải thích được" (B5) **đã đóng ở R9**: là trung vị bị nhiễm, không phải hồi quy — nền hai lần đo bằng nhau (0,98×). Còn lại một cảnh báo: chi phí dịch **live** vẫn chưa đo được (B9). |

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
- 0,7833 (và 0,8444 ở bản trước) **không phải** năng lực hệ thống — chẩn đoán có điều kiện
  trên tập engine đã tìm ra, xem B7.
- Mọi số latency ở §7 đo trên **máy 32 GB ở nhà**, không phải máy thi. Dùng để so tương đối
  giữa các stage và để chốt precompute-vs-live; **không** dùng làm ngân sách thời gian cam kết
  cho đêm thi.
- ZIP tạo được **không** đồng nghĩa upload-ready về nội dung. **Không upload bài thật.**

---

## 11. Post-Codex Review — Verification & Fix Pass

**Ngày:** 2026-08-13 · **Nguồn:** `docs/Reports/Plan32GB_5Tasks_Codex_Review.md` (Codex 5.6, review
độc lập trên PR #63 @ `0310ba3`) · **Nhánh:** `Cuong/aic-prelim-r1`, không force-push, không
rewrite history, không merge.

Vòng này gọi tắt là **R7**. Nguyên tắc: **verify trước, sửa sau**. Một finding chỉ được
sửa sau khi tự tái lập được; finding nào tái lập ra kết quả khác thì ghi đúng kết quả khác
đó, kể cả khi nó làm điểm của chính báo cáo này **xấu đi**.

`CODE_DRIFT_AFTER_CODEX_REVIEW`: **không có**. HEAD tại thời điểm bắt đầu R7 vẫn là
`0310ba3` — đúng commit Codex đã review.

### 11.A Từng finding — verification và trạng thái fix

| ID | Codex | Verification | Severity cuối | Fix |
|---|---|---|---|---|
| **F-PROV-001** | P1 `SAFETY_GAP` | **CONFIRMED** — tái lập đầu-cuối: gói 2 dòng, 1 frame nội suy, `validator_valid=true`, `coverage_ok=true`, `manifest_is_official=true` mà **cũ** vẫn `upload_ready=true`. Xem `runs/provenance/probe.json` case `synthetic` | **P1** | **FIXED** — `provenance_valid` là số hạng AND của `upload_ready` ở **cả** CLI packer **và** `/api/aic/export`; fail-closed |
| **F-PROV-002** | P1 `SAFETY_GAP` | **CONFIRMED_WITH_CORRECTION** — đúng là không per-frame, và **nặng hơn** Codex mô tả: sidecar cũ **không ký**, ai cũng ghi được; một `picked_frame=true` cho cả tuple TRAKE bless 3 event chưa ai mở. Báo cáo cũ (§5.4) từng viết "không thể giả dạng" — **câu đó sai**, đã đính chính tại chỗ | **P1** | **FIXED** — sidecar HMAC-SHA256 v2 + sổ attestation server (`DECODE_LEDGER`) ghi tại chỗ decode; grant = giao của claim client ∩ sổ server; `picked_frame_ids` bắt buộc khi dòng có > 1 frame |
| **F-GT-001** | P2 `REPORT_MISMATCH` | **CONFIRMED** — 9/9 (nay 12/12) video GT đều là video engine đã xếp **hạng 1**. Điểm không phải năng lực hệ thống | **P2** | **FIXED (báo cáo)** — §3.3 viết lại: **0,7833** trên 12 dòng, gọi thẳng là **chẩn đoán có điều kiện**; thiên lệch giữ nguyên ở B7, **chưa khắc phục** |
| **F-GT-002** | P2 `EVIDENCE_GAP` | **CONFIRMED** — `t_source` là văn xuôi tự khai, máy không kiểm được | **P2** | **FIXED** — mỗi dòng KIS có `t_repro` (source + bytes + sha256 + frame_idx + fps + command); `scripts/aic_gt_verify.py` kiểm 3 tầng → **12/12 `VERIFIED_BY_DECODE`, 0 fail** |
| **F-GT-003** | P2 `EVIDENCE_GAP` | **CONFIRMED** — 9 dòng so với 20–30 mà plan mong đợi | **P2** | **PARTIAL, cố ý** — thêm 3 dòng thật (12), loại 4 ứng viên, mở sổ audit 88 câu. **Không bịa dòng nào**. Vẫn `PARTIAL` (B6) |
| **F-TRK-001** | P2 `SAFETY_GAP` | **CONFIRMED** — `--density` + hedge triệt tiêu nhau **im lặng** | **P2** | **FIXED** — cảnh báo runtime khi `--density>1` mà không có reserve; hai test khoá cả hai chiều |
| **F-HAR-001** | P2 `TEST_GAP` | **CONFIRMED** — harness bị mô tả như "tự tính lại" trong khi phần lớn chỉ đọc artifact; E4/E8/I3 là negative check nhưng hiện màu xanh như feature PASS | **P2** | **FIXED** — mỗi check có `-Class` RUNTIME/SOURCE/ARTIFACT/CONSIST/NEGATIVE; NEGATIVE in `CONFIRMED-BROKEN` (vàng), không phải PASS; thêm F1/F2 chạy lại `aic_eval` **thật**, C3/C4 chạy test thật, H2 chạy probe thật |
| **F-REP-001** | P3 `REPORT_MISMATCH` | **CONFIRMED** — "5 commit" nhưng liệt kê 6; SHA pre-rewrite; CI ghi `ea72a3c` trong khi HEAD là `0310ba3`; B8 ghi "chưa commit" | **P3** | **FIXED** — §9 B8 = **RESOLVED**; §11.H ghi đúng số commit/SHA/CI theo HEAD mới. **Không** rewrite commit message cũ; đính chính ghi trong báo cáo |
| **F-REP-002** | P3 `REPORT_MISMATCH` | **CONFIRMED_WITH_CORRECTION** — con số đúng khác cả hai bên: HEAD `0310ba3` có **24** `Add-Result` (23 chỉ khi `-SkipTests`); sau R7 là **31** | **P3** | **FIXED** — harness in `mode` + `total/executed/skipped` + `final result` |
| **F-REP-003** | P3 `REPORT_MISMATCH` | **CONFIRMED** — "7/7 KIS found" là sai taxonomy: gốc là 5 KIS + 2 TRAKE | **P3** | **FIXED (chữ, không đụng data)** — §3 nay ghi 5 KIS gốc + 4 (Việc 2b) + 3 (R7) = 12 KIS; 2 TRAKE **blocked** |
| **F-REP-004** | P3 `REPORT_MISMATCH` | **CONFIRMED** — `scratchpad/repro.sh` không có trong tree lẫn history | **P3** | **FIXED** — §4.1 và §7.0 trỏ về producer thật (`runs/latency/latency_cli.py`, log thật) + hai lệnh `aic_eval` chạy lại được |

Không finding nào bị xếp `REJECTED_FALSE_POSITIVE`, `ALREADY_FIXED_AFTER_REVIEW` hay
`UNVERIFIED`. 11/11 tái lập được.

### 11.B Triệu chứng → nguyên nhân gốc (hai P1)

**F-PROV-001.** Triệu chứng: một gói có frame không ai từng nhìn thấy vẫn được gắn nhãn
"sẵn sàng nộp". Nguyên nhân gốc: `upload_ready` được lắp từ những cổng kiểm **hình dạng**
(ZIP đúng layout, rank liên tục, coverage đủ, manifest đúng danh tính) và **không có cổng
nào kiểm nội dung frame**. `--mapped-only` — thứ duy nhất biết phân biệt — là một lệnh
*rời*, chạy tay, không nối vào quyết định. Cổng chặt nhất mà nằm ngoài đường ra quyết định
thì bằng không.

**F-PROV-002.** Triệu chứng: một frame nội suy có thể được "hợp thức hoá" bằng cách khai
là đã decode. Nguyên nhân gốc gồm hai lớp:

1. **Bằng chứng do bên bị kiểm tự phát hành.** Sidecar `<ranked>.decoded_frames.json` là
   JSON thường, không chữ ký; client khai gì server tin nấy. Không tồn tại phép kiểm nào
   phân biệt được sidecar do `/export` ghi với sidecar gõ tay — vì chúng **là cùng một thứ**.
2. **Đơn vị khai sai.** `picked_frame` là **một** boolean cho **một dòng**, mà dòng TRAKE có
   n frame. Nhìn một event rồi tick, cả tuple được bless.

Và lớp nền cho cả hai: **số học không phân biệt được decoded với synthetic**. Frame 150 nằm
giữa keyframe 100 và 200 có đúng một hình dạng, dù nó đến từ A4 decode thật hay từ
`--density` nội suy. Nên bằng chứng **phải** là attestation, không thể là suy luận.

### 11.C Thiết kế, bất biến, file

**Bất biến 1 — grant là giao, không phải hợp.** Server chỉ cấp provenance `decoded` cho cặp
`(video_id, frame_id)` mà **client khai** *và* **sổ server có**. Sổ (`DECODE_LEDGER`) được
ghi **tại chỗ decode** (`backend/aic/frames.py`), không phải tại chỗ nhận request. Cặp client
khai mà sổ không có → vào `decoded_frames_refused`, không được cấp.

**Bất biến 2 — sidecar là bằng chứng có chữ ký, không phải lời khai.** v2 = payload + HMAC-SHA256,
khoá từ `AIC_PROVENANCE_KEY` hoặc `runs/.aic_provenance_key`. v1 không chữ ký bị **từ chối**,
không phải "đọc tạm". Chữ ký hỏng cũng **từ chối** — không tụt xuống "coi như không decode gì".

**Bất biến 3 — provenance tính theo frame.** `picked_frame_ids` bắt buộc khi dòng có > 1
frame; frame được nêu mà không nằm trong dòng → 422.

**Bất biến 4 — fail-closed.** Không đọc được corpus, không mở được sidecar, không parse được
→ `provenance_valid=false` → `upload_ready=false`.

| File | Vai trò |
|---|---|
| `backend/aic/provenance.py` *(mới)* | phân loại mapped/decoded/synthetic, sổ attestation, ký/kiểm sidecar v2 |
| `backend/aic/frames.py` | ghi sổ **tại chỗ** decode |
| `backend/api/aic_models.py` | `picked_frame_ids`, validator per-frame, trường provenance trong response |
| `backend/api/aic_routes.py` | giao claim ∩ sổ; provenance vào AND của `upload_ready`; ghi sidecar đã ký |
| `scripts/aic_pack_submission.py` | cổng provenance trên **đúng byte sắp gói**; `--allow-decoded-frames` bắt buộc đi kèm `--decoded-frames-log` |
| `scripts/aic_trake.py` | cảnh báo density-xoá-hedge (F-TRK-001) |
| `scripts/aic_gt_verify.py` *(mới)* | kiểm GT 3 tầng: số học / danh tính file / decode lại |
| `scripts/aic_provenance_probe.py` *(mới)* | 6 gói thật chứng minh cổng quyết định `upload_ready` |
| `scripts/review_plan32gb_5tasks.ps1` | phân lớp check + thêm check chạy thật (F-HAR-001) |
| `frontend/src/aic/{types,api,framePick}.ts` | khai provenance theo frame ở UI |

### 11.D Bằng chứng regression **âm** — 6 gói thật

`scripts/aic_provenance_probe.py` chạy **chính** `scripts/aic_pack_submission.py` trong
subprocess, corpus thật trên đĩa, ZIP thật, `pack_verdict.json` thật. Không mock.

```
.\.venv\Scripts\python.exe scripts\aic_provenance_probe.py --out runs/provenance/probe.json
```

| # | Case | `upload_ready` | mong đợi | `validator_valid` | `coverage_ok` | Vì sao |
|---|---|---|---|---|---|---|
| 1 | `mapped` | **true** | true | true | true | mọi frame là keyframe BTC |
| 2 | `synthetic` | **false** | false | **true** | **true** | `V1:150 is not a mapped keyframe frame_id` |
| 3 | `forged` | **false** | false | **true** | **true** | sidecar `version None, expected 2` — không ký thì không đọc |
| 4 | `edited` | **false** | false | **true** | **true** | `signature does not verify` |
| 5 | `attested` | **true** | true | true | true | frame này server **đã** decode thật |
| 6 | `mixed_trake` | **false** | false | **true** | **true** | `V1:175 … is not in the decoded-frames log` — một event được nhìn **không** bless tuple |

**Điểm cần đọc kỹ:** cột `validator_valid` và `coverage_ok` **xanh ở cả 4 case bị từ chối**.
Đó chính là F-PROV-001 dựng thành thí nghiệm: mọi thứ cổng cũ nhìn thấy đều hợp lệ, và cổng
cũ đã nói `upload_ready=true`. Case 1 và 5 quan trọng ngang case 2–4 — một cổng từ chối tất
cả thì không phải cổng.

`6/6 passed`, exit 0. Kết quả lưu ở `runs/provenance/probe.json`.

**Bài nộp 100 query thật vẫn qua cổng mới:** `runs/pack_dryrun/pack_verdict.json` —
`provenance_checked=true`, `provenance_valid=true`, `decoded_frame_rows=0`,
`upload_ready=true`, `zip_sha256=8db2da45…` **không đổi** so với trước R7. Cổng mới không
làm hỏng đường đúng.

### 11.E Test TRAKE targeted — kết quả thật

Codex ghi mục này `UNVERIFIED` với lý do "chạy >15 phút trên máy review". Chạy lại tại đây:

```
.\.venv\Scripts\python.exe -m pytest -q tests\test_aic_trake_pipeline.py
17 passed in 1.30s      ← lần 1
17 passed in 1.19s      ← chạy lại, rc=0
```

**Khoảng 1,2–1,3 giây**, không phải >15 phút. Không đặt timeout, không cắt ngang. Suite này không đụng
model, không đụng mạng, không đụng corpus thật — nó dựng ranking trong bộ nhớ. Nghi vấn
"chậm" của Codex không tái lập được ở đây; ghi lại đúng như đo được, không suy đoán vì sao
máy kia chậm.

### 11.F Việc 1–5 sau R7

| Việc | Trước R7 | Sau R7 | Đổi gì |
|---|---|---|---|
| 1 — GT `found` | PARTIAL (9 KIS) | **PARTIAL (12 KIS)** | +3 dòng verify bằng decode; taxonomy sửa (F-REP-003); mọi dòng có `t_repro` |
| 2a — tái lập baseline | PASS | **PASS** | thêm 2 lệnh `aic_eval` chạy lại được thay cho `repro.sh` không tồn tại |
| 2b — mở rộng GT | PARTIAL | **PARTIAL** | 12/20–30; sổ audit 88 câu công khai lý do 69 câu còn `open` |
| 3 — Stage-1 vs density | PARTIAL | **PARTIAL** | thêm cảnh báo runtime density-xoá-hedge; `r1q18` vẫn hỏng (B3) |
| 4 — dry-run nộp bài | PASS | **PASS sau khi sửa P1** | `upload_ready` nay gồm provenance; 6 gói âm chứng minh |
| 5 — latency | PASS + 2 cảnh báo | **PASS + 1 cảnh báo (R9)** | B5 đóng ở R9 (nhiễu, không phải hồi quy); B9 vẫn mở |

### 11.G Blocker B1–B9

| # | Trạng thái sau R7 | Ghi chú |
|---|---|---|
| B1 | **PENDING_MANUAL** | 2/4 event không có trong bản cắt đã ship. R7 không mở được. |
| B2 | **BLOCKED bởi B1** | Vẫn không có Final Score TRAKE nào. |
| B3 | **CHƯA XONG** | `r1q18 → L26_V012` hạng 150/873 ở prefilter. Lỗi retrieval thật. |
| B4 | **FAIL** (đính chính ở §13) | Kho keyframe **có sẵn trên máy**, chỉ là chưa giải nén. Giải nén rồi chạy thật: 72/122 khớp, **50 lệch**, dồn ở fps ≠ 25. |
| B5 | **ĐÃ GIẢI THÍCH; thủ phạm chưa chỉ đích danh** | R9 (13/8) phân rã lại từ artifact có sẵn: 1,9× là trung vị bị nhiễm, không phải hồi quy. Nền 0,98×, nhóm sạch 0,64×. Chi tiết + giới hạn: `B5_latency_1p9x_diagnosis.md`. |
| B6 | **PARTIAL, cố ý** | 12 dòng KIS + sổ audit 88 câu. |
| B7 | **VẪN MỞ — R8 đo xong, chưa chấm mù** | 12/12 rank-1. Đổi mẫu số 12→81: **0,7833 → 0,1160**. Giao thức + vòng r1 đã pre-register: `B7_Blind_GT_Protocol.md`. |
| B8 | **RESOLVED** | Đã commit + PR #63. |
| B9 | **CHƯA ĐO ĐƯỢC** | `by_translation_source: cache` 20/20. |

**7/9 blocker vẫn mở.** R7 đóng đúng một cái (B8) và làm B6/B7 bớt sai chứ không hết.

### 11.H Test, lint, CI

| Cổng | Lệnh | Kết quả |
|---|---|---|
| pytest toàn bộ | `pytest -q` | **816 passed**, 1 skipped, 18 subtests, 75,12 s, rc=0 — đỏ 2 câu ở lần chạy trước vì **ổ đĩa đầy**, xem ngay dưới |
| pytest targeted (provenance + submission + prequal + trake + service) | `pytest -q tests/test_aic_frame_provenance.py tests/test_aic_pack_submission.py tests/test_aic_validate_prequal.py tests/test_aic_trake_pipeline.py tests/test_aic_service_api.py` | **146 passed** in 12,39 s, rc=0 |
| ruff check | `ruff check backend/ scripts/ pipelines/ tests/` | All checks passed, rc=0 |
| ruff format | `ruff format --check backend/ scripts/ tests/` | 157 files already formatted, rc=0 |
| frontend lint | `npm run lint` | rc=0 |
| frontend test | `npm run test` | **80 passed / 0 fail**, 14 suites, rc=0 |
| frontend build | `npx tsc -b --force` | rc=0 |
| probe provenance | `python scripts/aic_provenance_probe.py` | **6/6**, rc=0 |
| GT re-derive | `python scripts/aic_gt_verify.py --decode --hash` | **12/12 VERIFIED_BY_DECODE**, rc=0 |

**Ghi lại nguyên trình tự, vì suite này đã đỏ một lần và lý do đáng ghi.**

Lần chạy đầu trên HEAD mới:

```
FAILED tests/test_aic_env_check.py::test_warnings_alone_exit_zero_but_strict_makes_them_fatal
FAILED tests/test_aic_env_check.py::test_json_output_is_machine_readable
2 failed, 814 passed, 1 skipped, 1 warning, 18 subtests passed in 85.46s
```

Cả hai gọi `aic_env_check.main()` **thật** và nhận:

```
[FAIL] disk: exports (runs/)   C:\Users\Admin\Code\AI Challenge\runs · 0.0 GB free
```

`Get-PSDrive` xác nhận: **ổ C: còn 0 GB / 300 GB**. Không phải regression của R7 — bỏ đúng
2 câu đó ra thì `814 passed, 2 deselected, rc=0`. Hai test này tồn tại đúng để bắt tình
trạng "không còn chỗ ghi ZIP bài nộp", nên chúng **đang đúng**: máy này lúc đó thật sự
không nộp được bài. Ngay sau đó `git commit` cũng chết
(`fatal: unable to write loose object file: No space left on device`).

Sau khi chủ máy đồng ý dọn — xoá 3 thư mục giải nén còn sót của bộ cài Visual Studio/.NET
ngày 10/8 trong `%LOCALAPPDATA%\Temp` (`ozjynodd`, `u1tmirrq`, `v3hozeem`, 6,21 GB), không
đụng dữ liệu dự án:

```
816 passed, 1 skipped, 1 warning, 18 subtests passed in 75.12s   rc=0
```

Không "sửa" test nào để làm xanh con số: điều kiện môi trường được sửa, test giữ nguyên.

**Harness `C4` thì đỏ vì lỗi thật của chính tôi:** nó gọi `npm run typecheck`, một script
**không tồn tại** trong `frontend/package.json` (`npm error Missing script: "typecheck"`) —
nghĩa là cái gate frontend mà §8.4 nói "đã chạy thật" thực ra **chưa từng chạy typecheck**.
Đã sửa thành `npx tsc -b --force`. Đây đúng là loại lỗi harness sinh ra để bắt, và lần này
nó bắt chính nó.

**Test mới của R7** (ngoài 2 test density ở §8.3):

| File | Số | Khoá điều gì |
|---|---|---|
| `tests/test_aic_frame_provenance.py` *(mới)* | 16 | phân loại mapped/decoded/synthetic; sidecar ký/sửa/không ký/khoá khác/xoá chữ ký; sổ attestation và eviction; decode ghi sổ; 6 case packer end-to-end; corpus không đọc được → fail-closed |
| `tests/test_aic_service_api.py` | +7 | `/export` chỉ ghi provenance cho dòng server đã attest; từ chối frame server chưa decode; **một event TRAKE không bless tuple**; dòng nhiều frame không được khai chung; frame không thuộc dòng → từ chối; `upload_ready=false` khi có frame synthetic |
| `tests/test_aic_pack_submission.py` / `test_aic_validate_prequal.py` | fixture | corpus fixture nay **chứa thật** frame 10/20 → cổng provenance được **thoả mãn**, không phải **tắt đi** |

**`prettier --check` của frontend: FAIL, và không phải do R7.** 55 file lệch format, gồm
nhiều file R7 không đụng (`src/hooks/*`, `src/mocks/*`, `src/utils/*`). Kiểm chứng: bản
`origin/develop` của `framePick.ts`, `types.ts`, `framePick.test.ts` đã lệch **từ trước**.
Một file **có** lệch vì R7 (`src/aic/api.ts`) đã chạy `prettier --write` (10 dòng). CI chỉ
chạy `npm run lint` + `npm run test` cho frontend, không chạy prettier — nên đây là **nợ có
sẵn của repo**, ghi ra chứ không giấu, và không sửa 55 file trong PR này.

**Chính tả metadata (F-REP-001/002):** PR #63 có **6** commit trên `develop` (không phải 5),
HEAD trước R7 là `0310ba3`, CI xanh trên **chính** `0310ba3` (run 31616055994). CI của
`0310ba3` **không** được dùng làm bằng chứng cho code R7 — số CI của HEAD mới ghi ở comment
PR sau khi push. Commit message của `320a07f`/`fd60d52` nói `debug/upload_ready=false` trong
khi artifact là `debug=false/upload_ready=true`; **không rewrite history**, đính chính nằm ở
đây và ở handoff.

**Harness sau R7 — chạy đầy đủ, KHÔNG `-SkipTests`:**

```
mode              : full
total checks      : 31
executed          : 31
skipped           : 0
passed            : 27
confirmed-broken  : 4 (E4,E5,E8,I3) - defects/trade-offs the PR admits, NOT features
failed            : 0
live RUNTIME evid.: 10 of 31 checks
duration          : 2.6 min
final result: PASS - every executed check matches the repo.
```

Đường đi tới con số đó, ghi đủ vì nó là bằng chứng harness có tác dụng: lần chạy **đầu**
đỏ 2 check (C2, C4). C4 là lỗi script của chính harness, đã sửa. C2 là ổ đĩa đầy thật, đã
dọn. Không check nào được nới lỏng để chuyển màu.

Bốn check `CONFIRMED-BROKEN` in **màu vàng, không phải PASS** — chúng xác nhận một đường
**hỏng đúng như mong đợi** (E4 `r1q18` vẫn miss, E5 density xoá hedge, E8 winner bị cắt,
I3 bench "live NMT" đo trúng cache). Trước R7 chúng hiện xanh lẫn với feature PASS, và đó
chính là F-HAR-001. `D2` (sha256 của **blob git**, bắt chuẩn hoá CRLF) nay **495 ok, 0 lệch,
0 thiếu** — trước khi commit nó đỏ, đúng như mong đợi, vì file mới chưa có trong HEAD.

### 11.I Verdict cuối R7

**`PARTIAL`.**

Không phải `PASS`, và không phải `REQUIRES_FURTHER_FIX`:

- **Hai P1 đã đóng, có bằng chứng âm chạy được.** Không phải "đã sửa theo mô tả" — 6 gói
  thật, mỗi gói một `pack_verdict.json`, 4 trong 6 bị từ chối **trong khi mọi cổng cũ vẫn
  xanh**. Đó là bằng chứng cổng mới đang thực sự quyết định.
- **P2/P3 đóng về mặt kỹ thuật và câu chữ, nhưng hai P2 vẫn để lại nợ thật:** GT còn 12/20–30
  dòng (F-GT-003 → B6) và điểm 0,7833 vẫn là **chẩn đoán có điều kiện** trên tập engine tự
  tìm ra (F-GT-001 → B7). Cả hai được ghi thẳng, không được trình bày như đã xong.
- Snapshot R8 cũ ghi **7/9 blocker mở** và gọi B4/B9 là `BLOCKED_EXTERNAL`. Cách gọi B4
  đã bị phép đo ở §13 bác bỏ: B4 là **FAIL**, không phải external block. B9 vẫn OPEN.
  Dòng đếm `6/9` ở bản R9 trung gian cũng stale; bảng §12.6 chốt đúng **7/9** trước R10.
  B5 đóng được **không phải** bằng phép đo
  mới mà bằng cách đọc lại artifact đã có: cả hai lần đo đều ghi per-query per-arm, đủ để
  tách "máy bị quấy" khỏi "hệ thống chậm đi" mà không cần chạm vào máy 32 GB. Bài học ghi
  lại vì nó lặp được: **trước khi xin phép đo mới, kiểm xem dữ liệu đã có trả lời được chưa.**
- **Máy đo từng hết sạch dung lượng giữa chừng** (0 GB / 300 GB), làm 2 test env-check đỏ và
  làm `git commit` chết. Đã dọn 6,21 GB rác bộ cài và chạy lại: `816 passed, rc=0`. Ghi ra
  vì nó là một sự thật về **máy đang dùng để đo mọi số trong báo cáo này**, không phải một
  chi tiết vận hành bỏ qua được.

Nên: **an toàn nộp bài đã tốt lên rõ rệt và kiểm được**; **năng lực đo lường thì chưa**.
Không câu nào trong báo cáo này nên được đọc là "đã sửa hết".

**Vẫn giữ nguyên:** không upload bài thật, không gửi gì cho BTC, không merge PR.

---

## 12. R9 — phiên trên máy 32GB: B3 đo được, B7 bắt đầu chấm, B4 chạy lại

Ba blocker trước nay bị chặn vì **thiếu máy**, không phải thiếu ý tưởng. Phiên này chạy
trên đúng cái máy đó, nên phần "chưa đo được" của R8 nay có số.

**Máy:** RAM 31,61 GB · `D:/AIC_Videos` **đủ 873 video / 77,28 GB** · SigLIP2 so400m **có**
tại `D:\hf-cache\hub\models--google--siglip2-so400m-patch14-384` (checkpoint 4,33 GB) ·
C: chỉ còn **1,4 GB** trống nên mọi artifact nặng ghi sang D:.

**Git:** local đang ở `b9390fe`, **thiếu 3 commit** (`3a23cb5`, `a9d3671`, `4cae981`) đẩy
từ máy khác. `git merge --ff-only` sạch — local là ancestor thật sự, không rewrite, không
mất commit. Đáng ghi vì nếu cứ sửa tiếp trên `b9390fe` thì đã tạo ra một nhánh song song.

### 12.1 B3 — additive không đủ, RRF cũng không đủ, cái đáng giá nằm chỗ khác

Ba lần chạy thật, đều exit 0:

| lệnh | wall | log |
|---|---|---|
| `python runs/stage1_diag_b3.py --with-vision` | 152,5 s | `runs/b3_with_vision.txt` |
| `python runs/stage1_rrf_b3.py` | 72,2 s | `runs/b3_rrf.txt` + `.json` |
| `python runs/stage1_fusion_b3.py` | 35,1 s | `runs/b3_fusion.txt` + `.json` |

**Additive prior — câu trả lời là KHÔNG, và script tự nói ra:**

| weight | r1q18 → L26_V012 | r1q04 → L26_V194 |
|---:|---:|---:|
| 0.0 (hôm nay) | 129 | 3 |
| 0.25 | 49 | 3 |
| 0.5 | 26 | **2 SERVED** |
| 1.0 | 16 | **2 SERVED** |
| 2.0 | **14** | **6 ← hồi quy** |

```
-> NO swept weight puts L26_V012 inside the 2 served videos. The additive prior
   is not sufficient on its own; try rank fusion.
```

Đúng dự đoán R8 §6.1 (prior ~0,03 quá yếu so với khoảng cách hạng 1↔150), và đúng cảnh báo
R8 §6.2: r1q04 **gãy** khi weight lên cao — nên bắt buộc là hợp nhất, không phải thay thế.

**RRF — tốt hơn thật, vẫn không đủ:**

| | r1q04 | r1q18 |
|---|---:|---:|
| prefilter / DP | 3 / 3 | 150 / 129 |
| metadata (`query_vi`) | 29 | 15 |
| **`context_vi`** | *không có trường này* | **4** |
| RRF(vision, meta) k=20 | **1** | 25 |
| RRF(vision, meta, ctx) k=20 | — | **6** |

36 biến thể trong `runs/b3_fusion.json`. **Hạng tốt nhất bất kỳ chiến lược nào đạt được cho
`r1q18` là 6.** Hedge mặc định phục vụ 2 video. 6 ≠ 2.

**Hai giả thuyết chuẩn hoá của R8 §6.3 — đo xong, cả hai BÁC BỎ:**

- **Độ dài video:** spearman(số keyframe, điểm prefilter) = **−0,0095** (r1q04) và
  **−0,0100** (r1q18) — bằng 0 trong sai số. `L26_V012` có 151 keyframe, phân vị 28,5.
- **Một event chi phối thang đo:** 4 event của r1q18 có mean 0,116–0,142, std 0,023–0,038 —
  không event nào áp đảo. z-per-event kéo 150 → 136, borda → 127. Không đáng kể.

R8 ghi hai giả thuyết này là việc **chưa đo được**; nay đã đo và **không phải nguyên nhân**.

**Cái thật sự tìm được: `context_vi` bị vứt đi.** Câu mô tả cấp video của BTC, được
`aic_import_btc_real.py` ghi và `aic_translate_btc_real.py` dịch, **không nơi nào đọc**.
Một mình nó xếp `L26_V012` hạng **4/873** — mạnh hơn `query_vi` (15) — và kéo RRF từ 25
xuống 6. Đây là lỗi có thật, độc lập với r1q18.

**Blast radius — con số chống overfit, vì n=2 thì overfit là mặc định:**

| biến thể | r1q18 | churn/5 |
|---|---:|---:|
| baseline | 129 | 0 |
| rrf_qc_k20 (vision weight 1.0) | **6** | **5/5** |
| rrf_qc_k10_v3.0 | 22 | **0/5** |
| rrf_qc_k20_v3.0 | 28 | 1/5 |

`churn/5` = số câu TRAKE **không có target** bị đổi top-2. Đường đánh đổi hiện rõ: cứu
r1q18 càng nhiều thì càng xáo mọi thứ khác. Không có GT TRAKE (B1/B2) thì **không ai phân
xử được** cái đánh đổi đó.

Một chỗ phải tự đính chính: `stage1_fusion_b3.py` in dòng
`best by hedge depth … add_context_w4.0 (hedge 6)`. Dòng đó tính từ **một** target duy
nhất, vì r1q04 **không có** `context_vi` — mọi biến thể dùng context chỉ đo được trên
**n=1**. Không được đọc nó là "phục vụ được cả hai".

**Đã implement — opt-in, mặc định TẮT:** `_rrf_fuse()`,
`rank_candidate_videos(fusion=…, rrf_channels=…, rrf_k=…, rrf_vision_weight=…)`,
`run_trake_query(context_text=…)`, CLI `--stage1-fusion {additive,rrf}` (mặc định
`additive`), `--stage1-rrf-k` (20), `--stage1-rrf-vision-weight` (**3.0** — đầu bảo thủ,
churn 0/5; chọn 1.0 sẽ là tune trên n=2). Guard `parser.error` cho đường `--event` thiếu
`--lexical-text`, cùng loại bẫy no-op im lặng đã có với `--stage1-metadata-weight`.
Hai test khẳng định mặc định **byte-identical** kể cả khi truyền đủ tham số RRF.

**Trạng thái B3: `PARTIAL`.** Nguyên nhân đóng, hai chiến lược đã đo, một lỗi mới tìm ra,
nhưng tiêu chí nghiệm thu — `L26_V012` vào slot phục vụ — **không đạt**. Không nới hedge và
không đổi default để ép nó đạt.

### 12.2 Một lỗi tooling B7: 273/321 lệnh chưa bao giờ chạy được

`runs/blind_r1/probe_commands.txt` (commit `3a23cb5`) sinh lệnh gọi
`--center-frame`/`--radius`. `scripts/aic_contact_sheet.py` **chưa bao giờ có hai cờ đó**:

```
aic_contact_sheet.py: error: unrecognized arguments: --center-frame 13900 --radius 15
```

273/321 lệnh chết ở argparse (48 lệnh còn lại là cấp video, không dùng cờ này). Nghĩa là câu
"chi phí annotate: 321 contact sheet… việc một buổi" ở `B7_Blind_GT_Protocol.md` §4 được
viết ra mà **chưa render nổi một tấm nào**.

**Cùng một loại lỗi** với `npm run typecheck` ở §11.H: một lệnh do máy sinh ra, gọi sang
giao diện không tồn tại, và không test nào canh cái mối nối đó.

Sửa ở **phía script**, không phải phía file đã niêm phong: thêm `--center-frame`/`--radius`
(quy đổi frame → giây bằng đúng fps của `map-keyframes`, không bao giờ `CAP_PROP_FPS`), tách
`build_parser()` + `centre_window()`. `probe_commands.txt` **giữ nguyên từng byte** — không
regenerate, không đụng seal. `tests/test_aic_contact_sheet.py` mới nạp **cả 321 dòng** vào
chính parser đó (**321 subtests**), cộng kiểm biên (kẹp về 0 ở đầu video, từ chối fps=0).

### 12.3 B7 — 321/321 sheet đã render, 4/25 câu đã chấm, KHÔNG có điểm mù

Niêm phong **không đổi**: seed `20260813`, 25 câu, 321 điểm vào, `key_sha256`
`86d1a8f5cdb28deb…`. `key.jsonl` / `worksheet.jsonl` / `manifest.json` không bị ghi lại lần
nào. **`key.jsonl` chưa từng được mở.** Sheet ghi sang `D:\aic_sheets\` (C: chật) — đổi
đường ra không đụng seal, vì seal nằm ở key + manifest.

| câu | verdict | video | ranges | điểm vào đã xem |
|---|---|---|---|---|
| r1q05 | resolved (**nhiễm**) | L27_V014 | [[7296, 7383]] | 5/6 |
| r1q06 | resolved | L26_V056 | [[6296, 6620]] | 7/12 |
| r1q09 | resolved | L27_V013 | [[6152,6188],[6220,6278]] | 4/7 |
| r1q20 | resolved | L26_V004 | [[5393, 5520]] | 1/6 |
| r1q23 | xem dở | — | — | 3/16 |
| r2q25 | xem dở | — | — | 3/9 |
| 19 câu còn lại | **chưa động** | — | — | 0 |

**Tổng: 4/25 câu resolved · 23/321 điểm vào đã xem.** Từng phán quyết kèm lý do và cả các
ứng viên bị loại nằm ở `runs/blind_r1/judgements.jsonl`.

Giao thức được giữ đúng ở chỗ tốn kém nhất — **loại ứng viên gần đúng**: `r1q06` từ chối
`L26_V032` (đĩa trang trí pansy tím-vàng **y hệt**, nhưng món là **burger**) và `L26_V385`
(đúng gỏi cuốn chay, nhưng bánh tráng trong suốt, không pansy); `r2q25` từ chối `L21_V002`
(robot 4 bánh trên đồng — nhưng **không con bò nào** và phỏng vấn nằm ở **đầu** chứ không
phải cuối). Nhận cái gần đúng chính là thứ giao thức sinh ra để chặn.

**Hai điều phải nói thẳng:**

1. **`r1q05` bị nhiễm.** Đầu phiên tôi chạy `head -2` lên file GT cũ và nhìn thấy dòng
   `r1q05 -> L27_V014 [7290,7390]`. Khảo sát độc lập rơi đúng shot đó (biên tôi đo được là
   f7296–f7383), nhưng câu này **không được tính là mù**, và đã đánh dấu `contaminated`
   trong `judgements.jsonl`.

2. **Phiên này KHÔNG xuất ra Final Score mù nào, và đó là quyết định có chủ ý.** Luật "câu
   không giải được ăn 0 mà vẫn nằm trong mẫu số" là luật đúng — nhưng nó giả định người chấm
   **đã cố và thất bại**. 19 câu chưa ai nhìn mà cho 0 thì đó là tính **lỗi của người chấm**
   thành **lỗi của engine**, và con số in ra sẽ bị trích như thể nó đo được gì đó. Vì vậy
   `aic_gt_blind.py score` **chưa được chạy**. B7 giữ **OPEN**.

Việc còn lại nguyên vẹn và rẻ hơn trước: 321 sheet đã nằm sẵn trên đĩa, chỉ còn phần nhìn.

### 12.4 B5 — giữ CLOSED, chỉ verify tooling

Không đo lại gì, không mở lại kết luận: 18 câu sạch **0,64×**, 82 câu nhiễm **1,96×**, nền
**0,98×**. Phiên này chỉ kiểm ba mảnh tooling của `4cae981`:

- `scripts/aic_cpu_sentinel.ps1` — chạy 12 s, ghi 5 dòng JSONL thật, header có
  `logical_cores: 18`, `Intel(R) Core(TM) Ultra 5 125H`, `started_at` UTC. **PASS.**
- `scripts/aic_service_bench.py` — `started_at` per-query (dòng 146) và
  `started_at`/`finished_at` cho cả lần chạy (178/181). **PASS.**
- `runs/latency/b5_join.py` — cho ăn một file latency **cũ**, nó **từ chối**:
  `file latency nay khong co started_at … khong the ghep bang suy dien vi tri cau`, exit 2.
  **PASS, và đây là hành vi đúng** — công cụ thà không trả lời còn hơn đoán.

Chưa có bench thật nào chạy trong phiên này nên không có cặp bẩn/sạch mới; không dựng
benchmark giả để lấp chỗ đó.

### 12.5 Cổng

| cổng | kết quả |
|---|---|
| `pytest -q` toàn bộ | **850 passed, 1 skipped, 339 subtests**, 89,90 s, exit 0 |
| targeted TRAKE + blind GT + contact sheet | **33 passed + 321 subtests**, 2,8 s, exit 0 |
| `ruff check backend/ scripts/ pipelines/ tests/` | **All checks passed**, exit 0 |
| `ruff format --check backend/ scripts/ pipelines/ tests/` | **187 files already formatted**, exit 0 |
| `aic_frame_probe verify` (B4) | **exit 2**, `parity UNVERIFIED` — **kết luận này bị lật ở §13**, kho keyframe có sẵn trên máy |
| frontend | **không đụng `frontend/` phiên này** → không chạy, không ghi PASS |

### 12.6 Blocker sau R9 — **7/9 mở**

| # | trước R9 | sau R9 |
|---|---|---|
| B1 | OPEN | OPEN (không có GT TRAKE) |
| B2 | BLOCKED bởi B1 | BLOCKED bởi B1 |
| B3 | OPEN | **PARTIAL** — nguyên nhân đóng, 2 chiến lược đã đo, hạng tốt nhất 6 ≠ 2 |
| B4 | BLOCKED_EXTERNAL | **FAIL** — xem §13, kết luận BLOCKED_EXTERNAL ở §12 là sai |
| B5 | CLOSED | **CLOSED** (tooling verify PASS) |
| B6 | PARTIAL | PARTIAL |
| B7 | OPEN | **OPEN** — 321/321 sheet, 4/25 câu, chưa có điểm mù |
| B8 | RESOLVED | RESOLVED |
| B9 | OPEN | OPEN |

**Verdict tổng: vẫn `PARTIAL`.** B5 đóng, B3 nhích từ OPEN sang PARTIAL, B7 lần đầu có phán
quyết thật trên đĩa — nhưng chưa cái nào cho phép nói engine mạnh hay yếu. Không upload bài,
không gửi BTC, không merge.

---

## 13. B4 — đính chính §12: kho keyframe **có sẵn**, và cổng parity **đỏ thật**

### 13.1 Đính chính: `BLOCKED_EXTERNAL` ở §12 là sai

§12 ghi B4 = `BLOCKED_EXTERNAL` với lý do "kho ảnh keyframe ~200 GB chưa có trong
checkout". **Sai.** Kho ảnh nằm ngay trên máy đang chạy cổng đó:
`D:\aic_videos\Key_Frame`, 14 file zip, 28,01 GB.

Không phải một lỗi đọc nhầm — nó là hai lỗi chồng lên nhau, và cả hai đều thật:

1. **Kho chưa giải nén.** 13 zip (sau đó là 14, xem dưới) nằm nguyên dạng nén.
2. **Kể cả giải nén rồi, công cụ vẫn không thể trỏ tới.** `KEYFRAMES_ROOT` là
   `Path("data/keyframes")` **hardcode**, không env var, không cờ CLI — trong khi
   `AIC_VIDEO_DIR` đã tồn tại cho video từ lâu. Nghĩa là trên **bất kỳ** máy thật nào
   (kho 200 GB không bao giờ nằm trong git checkout) cổng này **chỉ có thể** trả về
   BLOCKED. Nó không đo parity; nó đo một hằng số.

Và thông báo lỗi tự khoá chặt chuyện đó lại: *"the ~200 GB keyframe archive is not in this
checkout"* — đúng, nhưng vô dụng, vì nó nêu đúng **một** chỗ mà kho chắc chắn KHÔNG nằm ở
đó, rồi dừng. Tôi đọc câu ấy và chép thẳng vào báo cáo thành `BLOCKED_EXTERNAL` mà không
hỏi "thế nó nằm ở đâu". Đây là lỗi của tôi: tin thông báo của công cụ thay vì kiểm cái ổ đĩa.

**Đã sửa cả ba:** thêm `AIC_KEYFRAME_DIR` + `keyframes_root()` (giải theo từng lần gọi:
tham số > env > mặc định, đúng khuôn `video_root()` đã có), thêm cờ `--keyframes-root` cho
`aic_frame_probe verify`, và viết lại thông báo lỗi để nó **nói ra chỗ vừa tìm** và cách
trỏ đi chỗ khác. 8 test mới trong `tests/test_aic_keyframes_root.py`, gồm test giữ lại
chốt chặn path-traversal (root nay đổi được nên chốt đó càng phải chắc).

### 13.2 Giải nén: 873/873 video, 177 321 ảnh — khớp corpus tuyệt đối

`Keyframes_L26_d.zip` ban đầu **thiếu** (chỉ có `a/b/c/e`, cộng một
`Unconfirmed 16955.crdownload` 1,62 GB — bản tải dở). Sau khi tải lại, đủ 14 zip.

`zipfile.testzip()` sạch trên **cả 14**. Giải nén 210,5 s + 23,5 s:

| | |
|---|---|
| video dir | **873** |
| ảnh jpg | **177 321** |
| dung lượng | 28,66 GB |
| video có video nhưng **không** có keyframe dir | **0** |

177 321 đúng bằng số dòng corpus (`corpus rows: 177321` ở §12.1). Ánh xạ 1:1, không thừa
không thiếu — bản thân nó đã là một phép kiểm.

### 13.3 Cổng chạy thật, và nó ĐỎ

```
python scripts/aic_frame_probe.py verify <25 video> --keyframes 1,25,50,100,150
AIC_KEYFRAME_DIR=D:\aic_keyframes\keyframes   AIC_VIDEO_DIR=D:\AIC_Videos
```

```
[frame_probe] 72/122 keyframes matched at offset 0 across fps [25.0, 26.44, 29.97, 30.0]
[frame_probe] FAIL: 50 keyframe(s) matched a neighbouring frame
exit 1
```

| fps | đã kiểm | khớp offset 0 | lệch | % khớp |
|---:|---:|---:|---:|---:|
| 25,0 | 40 | 37 | 3 | 92,5 % |
| 26,44 | 2 | 2 | 0 | 100 % |
| **29,97** | 40 | **8** | **32** | **20,0 %** |
| 30,0 | 40 | 25 | 15 | 62,5 % |

Phân bố offset: `0×72, +1×47, +2×2, +3×1`. **Mọi sai lệch đều dương** — frame decode ra
luôn *sớm hơn* ảnh BTC, không bao giờ muộn hơn. Đó không phải nhiễu; nhiễu thì đối xứng.

### 13.4 Nguyên nhân: `frame_idx` trong `map-keyframes` của **BTC** là `floor(pts_time × fps)`

Đọc thẳng CSV BTC ship:

| video | n | `pts_time` | fps | `frame_idx` BTC ship | `pts_time × fps` | round |
|---|---:|---:|---:|---:|---:|---:|
| L25_V004 | 50 | 80,0800 | 29,97 | **2399** | 2399,9976 | 2400 |
| L25_V004 | 100 | 320,3200 | 29,97 | **9599** | 9599,9904 | 9600 |
| L21_V001 | 50 | 192,0330 | 30,00 | **5760** | 5760,9900 | 5761 |
| L27_V014 | 50 | 43,2000 | 25,00 | 1080 | 1080,0000 | 1080 ✓ |

Ở 25 fps tích số ra **đúng số nguyên**, nên lỗi không bao giờ lộ. Ở 29,97 nó rơi xuống
`x,99…` và `floor` cắt mất 1 frame. Quét toàn bộ 177 321 dòng:

| fps | dòng | `frame_idx ≠ pts_time × fps` | % |
|---:|---:|---:|---:|
| 25,0 | 149 599 | 7 277 | 4,9 % |
| 26,44 | 42 | 41 | 97,6 % |
| **29,97** | 13 852 | **13 820** | **99,8 %** |
| 30,0 | 13 828 | 8 707 | 63,0 % |
| **tổng** | **177 321** | **29 845** | **16,8 %** |

Tỉ lệ lệch theo fps ở §13.3 bám sát tỉ lệ này (29,97: 80 % lệch ↔ 99,8 % dòng không khớp;
25,0: 7,5 % ↔ 4,9 %). Cùng một nguyên nhân.

### 13.5 Cái này có làm mất điểm không — **CHƯA BIẾT, và tôi không đoán**

Công cụ in ra *"every submission built so far points at the wrong frame"*. Câu đó **nói
quá**, và tôi không chép lại nó làm kết luận. Sự thật đo được hẹp hơn:

- Bài nộp của ta dùng **chính cột `frame_idx` BTC ship**.
- Ảnh JPEG BTC ship cho cùng `n` ứng với frame **muộn hơn ~1**.
- Tức đây là **BTC tự mâu thuẫn với chính mình**, không phải pipeline của ta tính sai.

Có mất điểm hay không phụ thuộc **BTC chấm theo quy ước nào**: nếu ground truth của BTC
cũng viết bằng cột `frame_idx` đó thì nộp `frame_idx` là **đúng** và chênh lệch ảnh chỉ là
chuyện hiển thị. Nếu GT được người ta ghi bằng **thời gian** rồi quy ra frame bằng `round`,
thì ta lệch 1 frame trên ~17 % số dòng — vô hại với KIS (có cửa sổ ±) nhưng có thể chí tử
với TRAKE (khớp frame chính xác).

**Không đổi quy ước `frame_id` trong phiên này.** Đổi nó sẽ viết lại mọi bài nộp dựa trên
một phỏng đoán về luật chấm của BTC. Đây là quyết định cấp Leader và cần hỏi BTC, không
phải việc một phiên sửa code tự quyết. Ghi vào đây để nó không biến mất.

### 13.6 Trạng thái

| | |
|---|---|
| B4 | `BLOCKED_EXTERNAL` → **FAIL** (đo được, và đỏ thật) |
| việc cần Leader/BTC | hỏi rõ BTC chấm theo `frame_idx` hay theo thời gian |
| đã đổi quy ước frame_id? | **KHÔNG** |

Blocker vẫn **7/9 mở** — B4 đổi *lý do* chứ không đổi *số*: từ "không đo được" sang "đo
được và đỏ". Verdict tổng vẫn **`PARTIAL`**.

---

## 14. R10 — Hoàn tất blind evaluation B7

**Ngày:** 2026-08-14 · **Nhánh:** `Cuong/aic-prelim-r1` · **HEAD trước commit R10:**
`5b4f79df3bed5fec676ea2b7be66e08e9157028d`.

### 14.1 B7 protocol integrity

Không restart vòng r1. Audit filesystem không tìm thấy điều kiện integrity nào buộc phải
restart: sample/manifest/worksheet/key/probe seal không bị regenerate; seed vẫn
`20260813`; denominator vẫn 25; worksheet vẫn 321 item và đúng thứ tự manifest; 321/321
contact sheet có thật, không zero-byte, 321/321 decode được bằng OpenCV trong venv. Ba
sheet r1q25 từng lỗi đã render lại và decode thành công.

Trước reveal, hard gate được kiểm bằng máy trên **LAST row per query**:

| kiểm | kết quả |
|---|---|
| unique query có verdict | **25/25** |
| candidate point reviewed | **321/321** |
| `resolved` | 6 |
| `negative_verified` | 18 |
| `unresolved_after_review` | 1 (`r1q25`, 15/15 exhausted) |
| `unseen` / `in_progress` / thiếu status | **0 / 0 / 0** |
| contaminated | **3**: `r1q05`, `r2q25`, `r3q35` |
| worksheet order so với manifest | **khớp** |
| seal diff so với commit `3a23cb5` | **0** |

`key.jsonl` **không được mở trước hard gate**. Nó chỉ được băm để kiểm seal. SHA256 ghi
trước reveal:

| artifact | SHA256 |
|---|---|
| sealed key | `86d1a8f5cdb28debc077c4bfedaf63ea3560ea81adfeef6862c4fd4dff100a36` |
| manifest | `f079d9a959b9141b36f75c0fa7969dca7fe81a000c9ce98e8d657604bc241e61` |
| worksheet | `5f3a651494fe1817eb2a63011ddd375254d2c06ee8c4d9293de0ba41a07c7878` |
| probe commands | `364f7fef8ad9fb39f5b4187aef54d1074f54153a4f5701acc2c70a16a23657a3` |
| blind GT | `75ce30987e0c1260380cf500f24c4183826edfd76e8e3c14b276f90c004dabcd` |

Arm1/arm2/arm3/fused và query-file cũng khớp exact SHA đã ghim trong manifest. Không có
query nào được âm thầm loại khỏi primary denominator vì contamination hay vì khó.

### 14.2 Annotation progress và các case quan trọng

Phán quyết cuối: **25/25**; tất cả 321 pooled point đã xem. Sáu positive tạo sáu dòng GT
mù: `r1q05`, `r1q06`, `r1q09`, `r1q19`, `r1q20`, `r3q05`. Mười tám query đã exhaust pool
nhưng không có target được ghi rõ `negative_verified`; chúng khác hoàn toàn với chưa xem.
`r1q25` là query duy nhất `unresolved_after_review` vì có near-match mạnh nhưng thiếu action
sequence bắt buộc.

- **r1q05 — resolved nhưng contaminated.** Match `L27_V014`, canonical
  `f7296–f7383`; sweep đủ 6/6 không tìm thấy competing video. Cờ contamination giữ nguyên
  vì old same-query GT đã bị nhìn thấy trước annotation; không cố gọi nó blind lại.
- **r1q17 — negative_verified, 11/11.** Tất cả candidate và full expansion
  `L30_V092` đều thiếu tổ hợp hai người đàn ông, bốn trẻ, bảng hỗ trợ, túi logo y tế và
  backdrop mùa xuân. Đây là negative có evidence, không phải unseen.
- **r1q19 — resolved Q&A ngoài segment pool.** Xem đủ 17/17; đúng video `L27_V010`
  xuất hiện trong pool ở cổng đền, nhưng target ở `f5474–f5596`, ngoài candidate segment.
  Full-resolution `f5570/f5595` đọc trực tiếp câu đối vàng:
  “Hỏa hồng Nhật Tảo oanh thiên địa / Kiếm bạt Kiên Giang khấp quỷ thần”. Không suy từ
  kiến thức ngoài.
- **r1q23 — negative_verified, 16/16.** Không candidate nào có shark; expansion cảnh biển
  `L21_V001` chỉ có grouper/octopus và tin chó bảo vệ ổ rùa. Verdict đã chuyển rõ từ
  incomplete 3/16 sang negative có evidence.
- **r1q25 — unresolved_after_review, 15/15.** Full decode `L23_V018` cho thấy navy/white
  đã dẫn ở đầu các shot; cyan chỉ vượt royal-blue lên thứ hai và không vượt leader.
  Replay/finish chỉ chứng minh aftermath, không chứng minh cùng rider vượt đúng ba người
  để lên dẫn đầu. Không nhận từ title, bốn tay đua chung frame hay leader sau cut.
- **r2q25 và r3q35 — contaminated nhưng vẫn review đủ.** Cả hai là
  `negative_verified`; contamination được giữ trong primary denominator và được loại chỉ
  ở sensitivity công khai.

Trong sweep cuối, bốn positive cũ cũng được mở đủ pool thay vì dừng ở first hit:
`r1q05 6/6`, `r1q06 12/12`, `r1q09 7/7`, `r1q20 6/6`. Audit này sửa canonical r1q09 sang
shot `L27_V013 f5050–f5135`, nơi bà cụ, cô gái áo hồng/khăn rằn, đống dứa, người đội nón
cầm dứa và ghe xanh cùng hiện trong một shot có biên cut thật.

### 14.3 Scorer correctness trước reveal

Một lỗi được bắt ở hard gate: `load_arm()` đọc CSV nhưng bỏ `answer_text`, rồi đường score
Q&A dựng row chỉ có video/frame, khiến mọi Q&A bị chấm như đáp án rỗng. Sửa giữ
`answer_text` xuyên suốt CSV → `ArmRow` → `_rscore`; công thức `rscore_qa`, exact matcher,
denominator, pool và seal không đổi. Thêm regression end-to-end Unicode.

Với bốn run cụ thể đang chấm, cả 100 row của `r1q19` ở từng system đều có answer rỗng, nên
fix contract này **không đổi số hiện tại**: r1q19 vẫn hợp lệ ở 0. Ruff targeted PASS. Lần
targeted pytest đầu có 15 test không dùng temp PASS, còn bốn test `tmp_path` không chạy
được do ACL của thư mục pytest trên Windows; đây được giữ là environment failure và sẽ
được kiểm lại trong full-suite gate, không ghi thành PASS giả.

### 14.4 Blind scoring — metric chính

Chỉ sau hard gate mới chạy:

```powershell
.\.venv\Scripts\python.exe scripts\aic_gt_blind.py score `
  --manifest runs\blind_r1\manifest.json `
  --gt runs\blind_r1\blind_gt.jsonl `
  --run-dir runs\btc_real `
  --reveal
```

Scorer giữ registered denominator 25: 6 resolved có GT; **19 query còn lại ăn 0**.

| system | Final registered | 95% bootstrap CI | Final resolved-only |
|---|---:|---:|---:|
| arm1 | 0,1120 | [0,016; 0,232] | 0,4667 |
| arm2 | 0,1680 | [0,040; 0,312] | 0,7000 |
| arm3 | 0,1360 | [0,024; 0,272] | 0,5667 |
| **fused** | **0,1760** | **[0,040; 0,328]** | **0,7333** |

Contributor reveal trên sáu resolved: arm1 26 item/18 unique; arm2 15/5; arm3 19/11;
fused 21/**0 unique**; metadata 9/9. Đây là bằng chứng pool vẫn phụ thuộc các contributor
khác nhau; nó không chứng minh pool bias đã biến mất.

Metric protocol chính là **fused 0,1760, n=25**. Cột resolved-only 0,7333 không được dùng
như năng lực hệ thống vì nó bỏ 19 câu khó ra khỏi mẫu số — đúng lỗi B7 sinh ra để chặn.

### 14.5 Clean-blind sensitivity

Sensitivity dẫn xuất loại công khai cả ba contaminated query; manifest seal gốc không bị
sửa và vẫn là primary. Không reveal lần hai:

```powershell
.\.venv\Scripts\python.exe scripts\aic_gt_blind.py score `
  --manifest runs\blind_r1\clean_sensitivity_manifest.json `
  --gt runs\blind_r1\blind_gt.jsonl `
  --run-dir runs\btc_real
```

Denominator clean = 22; resolved = 5; 17 ăn 0.

| system | Final clean registered | 95% bootstrap CI | resolved-only |
|---|---:|---:|---:|
| arm1 | 0,1091 | [0,000; 0,236] | 0,4800 |
| arm2 | 0,1545 | [0,027; 0,309] | 0,6800 |
| arm3 | 0,1545 | [0,027; 0,309] | 0,6800 |
| **fused** | **0,1636** | **[0,036; 0,327]** | **0,7200** |

Sensitivity thấp hơn primary một chút vì contaminated `r1q05` là positive; hai query
contaminated còn lại đã là negative. Nó không thay metric protocol chính.

### 14.6 Interpretation và impact

`0,7833` cũ giữ đúng nhãn **chẩn đoán có điều kiện** trên 12 query mà engine đã tìm đúng
video rank 1. Nó không còn được dùng làm estimate năng lực. Kết quả đáng dùng hơn là blind
fused **0,1760** trên n=25; clean sensitivity **0,1636** trên n=22.

Không overclaim: n=25 nhỏ, các CI chồng lấn rộng, nên vòng này không chứng minh fused hơn
arm2 hay bất kỳ ordering chắc chắn nào. Nó chỉ bác bỏ cách đọc lạc quan của 0,7833 và cho
thấy phần lớn mẫu ngẫu nhiên không tạo được positive GT sau exhaustive pooled review.

- **B7: CLOSED.** Hai dòng cuối của protocol — annotation và score/CI — đã hoàn tất.
- **B6: vẫn PARTIAL.** Blind round tạo 6 positive GT độc lập và 19 phán quyết không-positive
  trong sample, nhưng không biến chúng thành timestamp GT giả và không phủ toàn bộ 81 câu.
- **B3: vẫn PARTIAL.** Không retune riêng r1q18; B7 không cung cấp TRAKE GT để phân xử
  churn/hedge.
- **B4: vẫn FAIL.** Không đổi `frame_id`; unresolved contract vẫn là BTC chấm cột
  `frame_idx` ship hay quy từ timestamp.
- **B9: CLOSED.** Controlled miss trên process cô lập đo được source `nmt`; không xóa hay
  chạm production translation cache. Kết quả n=1 cold không được overclaim thành p50.

### 14.7 B9 — controlled live-NMT cache miss

Không xóa production cache. Service production 8010 không chạy; một process cô lập được
khởi động ở 8011 với HF offline cache, `AIC_WARMUP=0`, rồi warm riêng arm1. Trước query:
`translations_cached=0`, `nmt_loaded=false`.

```powershell
.\.venv\Scripts\python.exe scripts\aic_service_bench.py `
  --base http://127.0.0.1:8011 `
  --queries .review\b9_live_probe_queries.jsonl `
  --out-dir runs\latency\b9_live_probe `
  --arms arm1 --k 3 --top 1 --limit 1 --allow-nmt --tag live_nmt
```

Query probe là câu mới về một người làm diều cá voi trên bãi biển lúc hoàng hôn. Artifact
chứng minh trực tiếp:

| trường | giá trị |
|---|---:|
| `translation_source` | **`nmt`** |
| `by_translation_source.nmt.n` | **1** |
| client / server | **3883 / 3863 ms** |
| degraded / slots | false / 1 |
| trạng thái sau query | translations_cached=1, nmt_loaded=true |

Sau khi ghi artifact, process 8011 được dừng sạch; kiểm listener cho cả 8010/8011 trả none.
Cache probe chỉ nằm trong RAM process cô lập và không còn tồn tại. SHA256:

- `latency_live_nmt.json`:
  `699fb35d1e20887ce2b73c2a194c0d27630ad7e616b337d2bfeb8e0f866e69c0`
- `service_live_nmt.csv`:
  `8775908d4e7efd83f285c3f4cc40c030ffe0800cc25ea3ac9b4ee00e585dd0c8`

Giới hạn bắt buộc: đây là **n=1 cold end-to-end**, gồm lần nạp model NMT đầu tiên, dịch
và retrieval arm1 sau khi arm đã warm. Không gọi nó là steady-state p50 và không dùng nó
thay phép đo precompute n=100. Tiêu chí B9 là chứng minh một live miss thật thay vì cache;
tiêu chí đó đã đạt → **B9 CLOSED**.

### 14.8 B1–B9 sau R10

| # | trạng thái | evidence / việc còn lại |
|---|---|---|
| B1 | **OPEN / PENDING_MANUAL** | Hai TRAKE thiếu event trong bản cắt ship; cần rule/nguồn ngoài nội bộ. |
| B2 | **BLOCKED bởi B1** | Chưa có GT TRAKE nên chưa có Final Score TRAKE. |
| B3 | **PARTIAL** | Additive không đủ; RRF tốt nhất r1q18=6, hedge serve depth=2; không retune sau B7. |
| B4 | **FAIL** | 72/122 parity offset-0, 50 mismatch; BTC scoring convention chưa được xác nhận. |
| B5 | **CLOSED** | Chênh 1,9× đã phân rã là median bị nhiễm; tooling đo đã verify. |
| B6 | **PARTIAL** | Coverage GT BTC-real vẫn chưa đủ; blind result không hợp thức hoá negative thành GT giả. |
| B7 | **CLOSED** | 321/321, 25/25; fused 0,1760 n=25; 3 contaminated; clean 0,1636 n=22. |
| B8 | **RESOLVED** | Công việc đã commit/PR; R10 sẽ nối vào cùng PR #63. |
| B9 | **CLOSED** | Controlled miss source=`nmt`, n=1 cold 3883 ms; process/cache probe đã dừng. |

**Còn mở: 5/9. Overall verdict: `PARTIAL`.** Không merge, không upload, không liên hệ BTC.

### 14.9 Acceptance gate local của R10

| cổng | kết quả |
|---|---|
| `ruff check backend scripts pipelines tests` | **PASS** — All checks passed |
| `ruff format --check backend scripts pipelines tests` | **PASS** — 188 files formatted |
| targeted B7 (`pytest -q tests/test_aic_gt_blind.py`) | **PASS** — 19 passed, 0,52 s, rc=0 |
| full `pytest -q` | **PASS** — 859 passed, 1 skipped, 339 subtests, 144,91 s, rc=0 |
| frontend | không đổi → không chạy, không ghi PASS |

**Đính chính so với lần ghi đầu của §14.9.** Bảng này ban đầu ghi targeted B7 là "15 PASS + 4
setup error do ACL `tmp_path`" và full `pytest -q` là `BLOCKED_LOCAL`. Ở phiên delivery, cả
hai lệnh được chạy lại **trên đúng máy đó, cùng interpreter `.venv`**, và không tái hiện:
targeted ra 19/19 pass trong 0,52 s, full suite chạy trọn 144,91 s và thoát 0. Nghĩa là
WinError 5 trên thư mục temp của pytest là **sự cố nhất thời của môi trường**, không phải
thuộc tính của repo — nên giữ nhãn `BLOCKED_LOCAL` lúc này sẽ là báo cáo sai theo hướng bi
quan, đúng như ghi PASS khi chưa chạy là báo cáo sai theo hướng lạc quan. Nhãn cũ được nêu
lại ở đây thay vì xoá đi, để lịch sử đo không bị viết lại.

Kiểm tra tính nhất quán của con số: mốc đo liền trước là **858 passed** trên `ac1c346`
(§13.6), và diff R10 thêm đúng **một** test — `tests/test_aic_gt_blind.py` đi từ 18 lên 19
case (`test_qa_score_uses_answer_text_from_ranked_csv`), không file test nào khác bị đụng.
858 + 1 = **859**, khớp. (Con số 850 ở §12.5 là mốc cũ hơn, không phải mốc liền trước.)
CI của HEAD mới sau push vẫn là gate độc lập trên môi trường sạch; kết quả ghi ở PR comment,
không ghi trước.
