# AIC T3.2 OCR experimental implementation — 2026-08-24

## Verdict

**OWNER-ACCEPTED / SEAL NOT BLOCKED / EXPERIMENTAL PATH COMPLETE / NOT
PROMOTED.**

Chỉ thị “Accept không blocked nữa” đóng acceptance đối với remediation và
packet r3. Validator hiện không còn lỗi seal dạng `BLOCKED`. Chỉ thị này không
tạo independent ground truth: adjudication hiện vẫn `GROUNDED 3/7`,
`UNRESOLVABLE 4`, `GATE RED`. Vì vậy T3.2 đã được làm tiếp thành đường opt-in có
provenance và benchmark thật, nhưng default production vẫn giữ nguyên.

## Implementation

- `backend/aic/ocr_index.py`: fail-closed artifact loader, canonical SHA pin,
  mapping `(video_id,n)` qua corpus 80.776-shot, exact `frame_idx`, BM25 khử dấu,
  deterministic tie và duplicate aggregation.
- `backend/aic/ocr_channel.py`: Option B candidate generation, union/dedupe theo
  `(video_id,frame_idx)`, tính visual score thật cho supplemental-only row và chỉ
  cộng OCR vào arm2.
- `backend/aic/ocr_gate.py`: query focus dùng cùng canonical text-bearing gate;
  q12 giữ được rare term `mazut` thay vì đưa toàn bộ visual prose vào BM25.
- `backend/aic/service.py` và API: request phải bật
  `experimental_ocr=true`; gate off không mở artifact, không đổi snapshot/rank;
  artifact thiếu/hỏng trả degraded warning rõ ràng, không giả OCR evidence.
- `scripts/aic_arm_raw.py`: benchmark versioned, refuse overwrite, pin tất cả
  input/corpus/media/OCR identity và reject degraded experimental run.

Các commit implementation/provenance: `3563d08`, `30c315e`, `ffc63f4`,
`2bc0440`.

## Authority đã replay

- Corpus production: `data/aic_corpus_so400m_reshot`, 177.321 rows,
  **80.776 shots**, 873 videos.
- Corpus rows SHA-256:
  `0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532`.
- OCR artifact: 177.321 rows, 164.625 non-empty.
- OCR artifact SHA-256:
  `afee009ca0b5c8014a1942025eda52101ab5e5bb88d1850285cbc836f92e0b24`.
- Media: 873 files, tree SHA-256
  `d995e05ccd231493be71fbfd49ca59ff0873ddc293e14a76f4676f9b67e0fdd3`.
- External objects index byte SHA-256:
  `67d17af839460bd75ff82e2ac879c3e11f05ab970ad84eea5d9940007feb28d5`;
  Git blob là `null` đúng vì file nằm ngoài worktree đo.

Real-artifact loader đã resolve q12 OCR hit `L22_V029`, `n=52`,
`frame_idx=5997` ở OCR rank 74 sau bounds. Đây chỉ chứng minh đường dữ liệu hợp
lệ tới candidate production-shape, không phải label đúng hoặc acceptance pass.

## Versioned benchmark

Tất cả run dùng 25 query, 3 arm, `top=100`, RRF `k=3`, corpus 80.776-shot,
`git_commit=2bc04408d9d0a416f8efb47267d7e19a359d5196`, `git_dirty=false`.

| Run | OCR config | Elapsed | `ranked.csv` SHA-256 | production-order SHA-256 |
| --- | --- | ---: | --- | --- |
| `t32_ocr_baseline_20260824_80776_codex_r2` | off | 146,7 s | `8c17b7a...b46c1` | `ba14ce0b...a217c` |
| `...k300_w010_v20_s2_r1` | top300, w=0,10, v20, s2 | 76,2 s | `42d1caab...340a0` | `d50a061e...b76e` |
| `...k300_w025_v20_s2_r1` | top300, w=0,25, v20, s2 | 92,9 s | `8e3387b2...3996e` | `8fdae155...c404` |
| `...k300_w050_v20_s2_r1` | top300, w=0,50, v20, s2 | 94,6 s | `25292171...c08d` | `5873a5f2...f206` |

`HASHES.txt` trong từng thư mục chứa hash đầy đủ. Baseline production-order hash
khớp đúng baseline lịch sử đã khóa.

## Control và observed labels

`aic_control_lock.py verify` trả `GATE GREEN` cho cả raw-core và
production-order ở cả ba cấu hình:

- **18/18 non-text control query byte-identical**;
- arm1 và arm3 byte-identical toàn bộ với baseline;
- chỉ arm2 thay đổi và chỉ khi canonical OCR gate bật.

| Config | q4 exact | q9 exact | q15 exact | q17 correct-video | Enabled query có delta | Enabled top-1 đổi |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| w=0,10 | rank 1 | rank 1 | rank 1 | rank 4 | 4/7 | 1/7 |
| w=0,25 | rank 1 | rank 1 | rank 1 | rank 4 | 6/7 | 1/7 |
| w=0,50 | rank 1 | rank 1 | rank 1 | rank 4 | 6/7 | 1/7 |

Top-1 chỉ đổi ở q12, nhưng q12 đang `UNRESOLVABLE` và không có correct keyframe
authority; không thể gọi thay đổi đó là improvement. q3/q12/q17/q23 cũng chưa
có independent exact ground truth đủ để tính recall/MRR hay chọn weight. Do đó
`w=0,10` chỉ được giữ làm hypothesis opt-in vì ít perturbation nhất, không phải
winner chất lượng.

## Verification

- Full suite: **1.381 passed, 7 skipped, 1 optional faster-whisper warning,
  407 subtests passed** trong 110,14 s.
- Gate-off API/result/snapshot byte regression: pass.
- Missing/corrupt/incomplete OCR artifact degraded regression: pass.
- Supplemental-only >3.000 visual candidates và q12 real-shape route: pass.
- `sha256sum -c HASHES.txt`: **PASS toàn bộ file trong cả bốn run versioned**.

Hai debug export do full test tạo ra được di chuyển nguyên vẹn ra ngoài
worktree tại `C:\Users\Admin\Code\AI Challenge-pr65-r3-test-outputs-20260824`.
Run r1 dừng trước `RUN.json` do lỗi provenance với external objects index cũng
được giữ nguyên ngoài worktree tại
`C:\Users\Admin\Code\AI Challenge-pr65-r3-aborted-external-gitblob-20260824`;
không dùng nó làm evidence. Fix đã được replay bằng baseline r2 thành công.

## Promotion decision

Không còn machine/seal blocker cho việc tiếp tục phát triển. Tuy nhiên chưa có
authority để nói cấu hình OCR cải thiện chất lượng trên 7 query text-bearing.
Vì vậy:

1. merge được implementation opt-in và evidence versioned;
2. giữ `experimental_ocr=false`, `DEFAULT_ARMS` và corpus default nguyên trạng;
3. không build silver, không đặt OCR thành production default;
4. promotion tiếp theo cần independent exact labels cho bốn query còn
   `UNRESOLVABLE`, answer text cho QA và circularity authority hợp lệ cho q4/q15,
   rồi chạy lại cùng benchmark CLI.
