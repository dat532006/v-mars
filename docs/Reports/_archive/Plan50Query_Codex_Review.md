# Independent Acceptance Review — `Plan50Query.md`

> - Review date: 2026-08-11 (Asia/Bangkok)
> - Review mode: **REVIEW-ONLY** — không sửa source, data, tests hay docs hiện có.
> - Verdict: **REQUIRES_FIX**

## 1. Executive verdict

Implementation đã hoàn thành phần code/runtime chính và bộ data có cấu trúc đầy đủ:

- F1, F2, F3, F4, F6: `PASS`;
- F5, F7, F8: `PARTIAL`;
- 25/25 Q&A và 25/25 TRAKE hợp lệ về cấu trúc;
- GT sinh lại từ timestamp khớp byte-for-byte với ba file GT đã commit;
- TRAKE `0.0448` và bảng sensitivity theo **tâm GT giữ nguyên** được tái lập;
- full pytest và ruff đều xanh.

Tuy nhiên chưa đủ điều kiện acceptance:

1. claim quan trọng nhất — 50 query được annotate từ frame/video thật và 25/25 video qua duration gate — không có evidence bền vững trong PR để kiểm độc lập; Browser và `yt-dlp` hiện đều bị YouTube chặn xác minh;
2. `qa_review_filled.csv` có 0/750 answer, `qa_final.csv` có 0/2500 `answer_text`, và đường chạy mặc định của `aic_apply_answers.py` fail exit 1; vì vậy hai điểm Q&A bằng 0 không phải phép so sánh exact-vs-provisional hoàn chỉnh;
3. ít nhất q311, q314, q325 có mô tả đủ mạnh để suy ra đáp án khi che câu hỏi, trái DoD chống leakage;
4. docs F7/F8 còn trạng thái cũ/mâu thuẫn; pilot checkpoint và ablation D chưa có evidence input/history đủ để xác minh độc lập;
5. DoD độc lập chỉ có **4/9 PASS**.

Findings: **P0=0, P1=2, P2=5, P3=2**. Do còn P1 trong scope evidence/report và mandatory DoD chưa được chứng minh, verdict là **REQUIRES_FIX**.

## 2. Reviewed base / HEAD / environment

| Item | Actual |
|---|---|
| Current branch | `Cuong/plan50query-gt-50-query` |
| HEAD | `4aa1b7cc3667a04fcb77aa1d73b8e750663a6bc2` |
| Local ref `Cuong/vi-query-reembed-netcafe` | **drifted to HEAD** `4aa1b7c`; không dùng làm diff base |
| Remote base used | `origin/Cuong/vi-query-reembed-netcafe` = `143b810c9d6ae149ad151659261e9f6cc6e25b4b` |
| Merge-base | `143b810c9d6ae149ad151659261e9f6cc6e25b4b` |
| Implementation commits | `8b6e101` → `f093823` → `4aa1b7c`, cả ba là ancestor của HEAD |
| Diff scope | 16 files, +906/-95 |
| Python | 3.14.2 |
| pytest | 9.0.3 |
| ruff | 0.15.13 |
| PowerShell | 5.1.26100.8875 |

Worktree có nhiều artifact untracked có sẵn từ trước, gồm `.review/`, `runs/pilot/`, `runs/q50/` và nhiều `runs/*.csv`. Không file nào trong số đó bị sửa. Hai thư mục temp do review tạo đã được xóa sau khi chạy.

## 3. Commit / diff scope

| Commit | Nội dung thực tế | Review |
|---|---|---|
| `8b6e101` | 8 file: code F1/F3/F4, tests F1/variants, docs F2/F5/F7/F8 | Đúng scope fix trước annotate; thiếu CLI regression test trực tiếp cho F3/F4 |
| `f093823` | 7 file data/GT: đúng 5 Q&A + 5 TRAKE pilot | Chứng minh pilot data được commit trước 40 query; không commit score/report/artifact pilot |
| `4aa1b7c` | thêm 40 query/GT và Final Report | Đủ 50; report có các mismatch được nêu ở Findings |

Diff không kéo PR #58 vì base là `143b810`, không phải `develop`.

## 4. F1–F8 verification matrix

| Fix | Requirement | Actual evidence | Tests/runtime | Verdict |
|---|---|---|---|---|
| F1 | `w_frames` ưu tiên `w`; 9 frame trên nhiều fps | `moment_to_range()` ưu tiên `w_frames`; `frames_to_range()` dùng `round(t*fps) ± wf` (`scripts/aic_make_gt.py:86-120`) | Full tests xanh; test 25/26.44/29.97/30 fps và end-to-end 25/30 fps (`tests/test_aic_make_gt.py:41-154`); 25/25 TRAKE GT đều 9 frame | **PASS** |
| F2 | Sửa các lệnh/docs sai | `--queries-file`, GT tách loại, manifest, `answers`, ID block, 25+25 và PowerShell đã sửa trong Plan4GB/HuongDan | Các lệnh make-GT/eval liên quan chạy được | **PASS** |
| F3 | `--only-type {qa,trake,kis}` | Parser + filter trước validation (`scripts/aic_make_gt.py:173-200`) | Sinh lại `qa=25`, `trake=25`, combined `qa=25,trake=25`; SHA-256 khớp file commit | **PASS** |
| F4 | `--query-embedding-file` + `--translate` fail sớm, không load NMT | Guard nằm ngay sau parse, trước corpus/model/NMT (`scripts/aic_search.py:236-253`) | Reproduce exit 2 với đúng parser error; không có log load corpus/NMT | **PASS** |
| F5 | Viết query sau khi xem frame; không viết từ detector/hint; không leakage | 20 skeleton bị thay; current query không còn placeholder/hint và 24/25 video nằm ngoài tập skeleton cũ | Không có media artifact để chứng minh nguồn viết; q311/q314/q325 vi phạm self-check leakage | **PARTIAL** |
| F6 | Mọi TRAKE event khác shot | Nearest-row audit trên `data/aic_corpus/rows.jsonl`: 25/25 query có shot id riêng cho từng event | 123 event; không duplicate shot trong một query | **PASS** |
| F7 | Docs phản ánh trạng thái thật | F7 đã sửa claim cũ ở commit `8b6e101` | Sau khi hoàn tất, Plan4GB/HuongDan vẫn ghi “20 skeleton, 0 GT”, trái current data | **PARTIAL** |
| F8 | 19g30 được chốt; phần chưa biết tách riêng | PlanCompetition cập nhật đúng giờ và tách uncertainty (`docs/Reports/PlanCompetition.md:18-28`) | Plan4GB §U3 vẫn ghi 19g30 chỉ là giả định (`docs/Reports/Plan4GB.md:290-300`) | **PARTIAL** |

Ghi chú test gap: F3/F4 đã `PASS` bằng runtime trực tiếp, nhưng không có test tự động chứa `--only-type` hoặc cặp cờ `--query-embedding-file --translate` trong `tests/`.

## 5. Pilot verification

### Evidence có

- Git graph đúng thứ tự: `8b6e101` → `f093823` → `4aa1b7c`.
- `f093823` chứa đúng 5 Q&A q301–q305 và 5 TRAKE q351–q355, trước commit scale.
- Artifact local untracked `runs/pilot/` có creation time 22:50–23:02; `runs/q50/` là 23:45–23:46; commit scale là 23:51.
- A và C được tái lập trực tiếp từ query hiện tại, CSV mới trùng SHA-256 với `runs/pilot/qa.csv` và `runs/pilot/qa_C.csv`.

### Evidence thiếu

- `runs/pilot/` không được track;
- commit `f093823` không có pilot score, report lỗi hay quyết định checkpoint;
- filesystem time là mutable và không chứng minh 40 query chưa được viết trước checkpoint;
- diagnosis Q&A/root-cause chỉ xuất hiện trong commit scale `4aa1b7c`.

**Pilot verdict: UNVERIFIED.** Pilot dataset 5+5 trước scale được chứng minh; claim “đã đánh giá và dùng làm checkpoint trước khi viết 40 câu” chưa được Git history chứng minh đủ theo yêu cầu acceptance.

## 6. 50-query structural / data audit

Tất cả số dưới đây được tính lại từ data, không lấy từ Final Report.

| Check | Actual | Verdict |
|---|---:|---|
| Timestamp rows | 50 = 25 Q&A + 25 TRAKE | PASS |
| IDs | Q&A q301–q325; TRAKE q351–q375 | PASS |
| Duplicate ID | 0 | PASS |
| `t: null` / event `t: null` | 0 | PASS |
| Placeholder `<<...>>` | 0 | PASS |
| Q&A answer list non-empty, string, ≤100 chars | 25/25 | PASS |
| Q&A `w=2.0` | 25/25 | PASS |
| TRAKE 3–5 events | 25/25; 23 query có 5 event, 2 query có 4 | PASS |
| Event time strictly increasing | 25/25 | PASS |
| Một `video_id`/TRAKE query | 25/25 | PASS |
| `w_frames=4` mọi event | 25/25 | PASS |
| Mỗi event khác nearest `shot_id` | 25/25 | PASS |
| Query text event EN/VI khớp số timestamp event | 25/25 | PASS |
| Manifest type / `n_events` khớp | 50/50 | PASS |
| Generated GT IDs khớp timestamp source | 50/50 | PASS |

### Coverage

- 25 video khác nhau;
- current data chỉ giao với tập 12 video của toàn bộ 20 skeleton base tại `L21_V001`, nên 24 video ở ngoài;
- nếu hiểu “10 video detector ban đầu” là 10 Q&A skeleton đúng wording của Plan, kết quả vẫn là 24 video ngoài tập;
- yêu cầu ≥20 video và ≥12 video mới: **PASS**.

Lưu ý report gọi tập base là “10 video”, nhưng file timestamp base thực tế có 12 video khác nhau do TRAKE thêm `L26_V015` và `L26_V100`. Sai số tên tập không đổi kết quả coverage.

## 7. GT authenticity + duration audit

### Traceability có thể xác minh tĩnh

| Check | Actual |
|---|---:|
| `_watch` khớp `media-info.watch_url` | 50/50 |
| Video có media-info | 25/25 |
| Timestamp cuối không vượt `media-info.length` | 50/50 |
| Dòng có `_seen` | 25/50 — chỉ Q&A |
| Q&A `_seen` chứa ít nhất một accepted answer sau normalize | 20/25 |
| Q&A `_seen` không ghi đủ answer cụ thể | q311, q314, q315, q323, q324 |
| TRAKE có `_seen` cho từng event | 0/25 |

Final Report nói “mỗi dòng GT lưu thêm `_seen`” (`Plan50Query_Final_Report.md:201-202`), nhưng data chỉ có 25/50 dòng. Năm dòng TRAKE cuối còn dùng `_shots: "kiem bang shotcheck"` thay vì lưu shot list cụ thể (`gt_timestamps...jsonl:46-50`).

### Spot-check media

- Bắt buộc ưu tiên q305 (`L30_V035 @ 14.5s`) và q303 (`L22_V006 @ 340s`) đã được thử.
- In-app Browser mở đúng YouTube URL/title nhưng player trả “Sign in to confirm you’re not a bot”.
- Fallback `yt-dlp 2026.03.17` ngoài sandbox cũng bị cùng sign-in gate; không dùng cookie/profile người dùng.
- Không có frame/video artifact local trong PR để thay thế.

Vì vậy q305, q303 và sample độc lập **không được xác nhận đúng hay sai**.

### Adversarial timestamp signal

- Q&A: 23/25 timestamp là số nguyên; 3/25 trùng chính xác `pts_time` keyframe.
- TRAKE: 123/123 timestamp là số nguyên, 113/123 là bội số 10 giây; 10 event trùng chính xác keyframe.
- q353 có 5/5 event và q360 có 4/4 event trùng chính xác keyframe.

Đây là tín hiệu cần evidence bổ sung vì Plan yêu cầu không copy `pts_time`; nó **không đủ để kết luận GT giả** khi không xem được video.

### Duration gate

Không field/file nào lưu `youtube_duration` cho 25 video; chỉ có `media-info.length`. Do đó không thể tự tính `|youtube_duration - media-info.length| < 1.0s`.

Claim loại `L26_V213` (106.861s vs 312s) chỉ tồn tại trong Final Report (`:174-177`) và commit message, không có log/data/frame evidence tracked.

**GT authenticity verdict: UNVERIFIED.** `_watch` integrity là PASS, nhưng direct frame truth và duration gate là mandatory evidence chưa xác minh được.

## 8. Q&A quality audit

### Cơ cấu

| Category | Required | Actual | Verdict |
|---|---:|---:|---|
| Giờ | 5 | 5 | PASS |
| OCR | ≥7 | 8 (7 `ocr` + 1 `ocr-so`) | PASS |
| Số/đếm | ≥4 | 4 | PASS |
| Tên riêng | ≥4 | 4 | PASS |
| Object recognition | ≤5 | 4 | PASS |
| OCR/số/giờ/tên riêng | ≥20/25 | 21/25 | PASS |

Category được kiểm lại bằng nội dung câu hỏi và đồng nhất với `_kind`; không chỉ đếm nhãn tự khai.

### Leakage

Ít nhất ba query fail self-check “che câu hỏi vẫn đoán ra đáp án”:

- q311 mô tả vật trắng, tai dài, sừng ngắn đang bú bình trong dãy chuồng → đáp án “dê” bị ám chỉ mạnh (`queries_qa.jsonl:11`);
- q314 mô tả thú múa mắt lớn biểu diễn trên mai hoa thung → đáp án “lân” bị ám chỉ mạnh (`:14`);
- q325 mô tả thân xanh rỗng, chia đốt, chẻ nan để đan → đáp án “tre” gần như được định nghĩa (`:25`).

Do đó DoD “không câu nào lộ/ám chỉ đáp án” là **FAIL**, không phải 25/25 PASS.

### Độ dài

- `query_en`: min 58, max 85; q303=85, q305=83, q309=58 nằm ngoài guideline 60–80 từ;
- `query_vi`: q301=88, q303=83, q304=86, q306=86, q323=59 nằm ngoài 60–80 từ.

Đây là quality deviation nhỏ, không làm row sai schema.

## 9. TRAKE audit

### Data/scoring

- 25/25 query structurally valid;
- 123 event, đúng thứ tự, cùng video, `w_frames=4`, không duplicate nearest shot;
- generated GT có đúng 9 frame/event;
- scoring/call path `rscore_trake` yêu cầu đúng video rồi chấm event theo vị trí; điểm thấp tự thân không được coi là bug.

### Reproduced diagnostics

| Claim | Reproduced |
|---|---:|
| Mean Final Score @ `w_frames=4` | **0.0448** |
| Đúng video rank 1 | **20/25** |
| Không có slot đúng video | **3/25** |
| Query hit ≥1 event | **6/25** |
| Tổng best event hit | **7** |

### Sensitivity

Saved variants không hard-code: regenerate với `center=keyframe` (mode identity, giữ tâm timestamp) khớp SHA-256 và score:

| `w_frames` | Identity-center score | Plan `center=midpoint` score |
|---:|---:|---:|
| 4 | 0.0448 | 0.0000 |
| 15 | 0.1372 | 0.0208 |
| 30 | 0.2236 | 0.1104 |
| 60 | 0.3424 | 0.2816 |
| 150 | 0.4320 | 0.4272 |

Final Report chỉ nêu cột identity nhưng không ghi `center`; Plan lại đưa lệnh `--center midpoint` (`Plan50Query.md:407-416`). Bảng reported tái lập được, nhưng semantics/config không khớp Plan và cần ghi rõ.

## 10. Q&A retrieval / root-cause verification

### Đã xác nhận

- Full 25 Q&A: 0/2,500 slot đúng video; tức 25/25 query không có một slot đúng video.
- Pilot A: 0/5 query có video đúng; CSV reproduce trùng hash artifact.
- Pilot C bỏ câu hỏi: 0/5; CSV reproduce trùng hash artifact.
- q351 TRAKE tìm `L21_V005` ở rank 1; q302 Q&A cùng video không có slot đúng.
- `MultilingualClipTextEncoder` không có `max_content_tokens`/`count_tokens`; `--query-chunking mean` ném đúng `ValueError` trước model encode (`backend/aic/encoder.py:165-214`, `backend/aic/service.py:98-134`).
- `ClipTextEncoder` có budget 75 và `count_tokens`; `SiglipTextEncoder` có budget 63 và `count_tokens` (`backend/aic/encoder.py:81-138,232-280`).
- BTC query distribution tái lập đúng bằng `query_en.split()`: min 46, median 65, max 95, 77/100 >55 từ.
- Một sample ngắn độc lập 13–17 từ cải thiện lên 4/5 query có video đúng, 1/5 hit GT. Xu hướng query ngắn giúp retrieval được xác nhận.

### Chưa xác nhận đầy đủ

- `runs/pilot/qa_D.csv` đúng là có 3/5 query chứa video đúng và 2/5 hit GT, nhưng file input cho biến thể D không tồn tại; không thể chạy lại đúng query 13–22 từ đã dùng.
- `runs/pilot/qa_E.csv` còn cho 5/5 video đúng và 3/5 hit GT nhưng không được report giải thích; input E cũng không có.
- Final Report ghi độ dài A là 57–83 từ, trong khi chính 5 `query_en` hiện tại là 67, 78, 80, 83, 85 từ (min 67, max 85). C có range 57–71 đúng.
- So sánh q351/q302 không tự cô lập độ dài vì query type/nội dung khác; ablation A/C và sample ngắn mới là evidence causal tốt hơn.

**Root-cause claim: PARTIAL CONFIRMED.** Architecture limitation là thật và xu hướng độ dài được tái lập; con số D cụ thể và kết luận “nguyên nhân là độ dài” chưa có provenance đầy đủ để gọi là confirmed tuyệt đối. Không tạo finding CODE_BUG cho encoder vì việc sửa encoder đã intentionally deferred ngoài scope PR.

## 11. Evaluation reproduction

### GT generation

Ba lệnh `aic_make_gt.py` chạy exit 0:

- `25 queries: qa=25`;
- `25 queries: trake=25`;
- `50 queries: qa=25, trake=25`.

SHA-256 output temp khớp ba file committed:

- QA: `877463B16F809FB371E6961FDF3F9B20552AB40DF2FDCD21A372E5343AAAEF4D`;
- TRAKE: `40EEEB7DB126B77F3F83BC3825A381E89AA20C3DE40B6FCEFF4B9D5EB2C408E1`;
- combined: `1A3941F91D66251B0313C67A7CF679CA42657A918DB359EDF128C1C0BB3945A6`.

### Q&A semantics — classification chính: C, nền tảng là B

Data thực tế:

- `runs/q50/qa_review.csv`: 0/750 answer;
- `runs/q50/qa_review_filled.csv`: 0/750 answer;
- `runs/q50/qa_final.csv`: 0/2500 `answer_text`;
- default `aic_apply_answers.py` reproduce: cảnh báo 25 query incomplete và **exit 1** (`scripts/aic_apply_answers.py:162-184`);
- `aic_eval.py` vẫn chấm blank-answer CSV và trả exact=0.0000, provisional=0.0000, exit 0.

Do matcher chỉ được gọi sau khi video/frame đúng và mọi answer đều rỗng, hai số 0 là hệ quả chắc chắn; chúng không đo khác biệt giữa matcher.

- Semantics nền tảng là **B**: hai số chỉ là hệ quả retrieval/blank answer và không nên gọi là exact-vs-provisional comparison.
- Vì Final Report vừa ghi score/table/DoD PASS (`:99-110,216-230`) vừa nói “chưa đo được”, classification acceptance chính là **C — report/handoff không nhất quán**.

### Artifact status

`runs/pilot/` và `runs/q50/` đều untracked. Review hiện tại có thể chấm lại từ chúng, nhưng PR không mang theo raw run evidence để một checkout khác xác minh các score.

## 12. pytest + ruff

Full suite lần đầu trong sandbox lỗi `tmp_path` do `PermissionError [WinError 5]`; đây là runner restriction, không tính là product failure. Rerun đúng command ngoài sandbox với temp riêng:

| Command | Actual |
|---|---|
| `python -m pytest -q` | Python 3.14.2; **651 passed, 1 skipped, 1 warning, 18 subtests passed**; pytest report 101.21s, wrapper wall 105.361s; exit 0 |
| Warning | `faster-whisper is not installed` tại `pipelines/run_asr.py:25` |
| `ruff check backend scripts tests pipelines` | “All checks passed”; 0.108s; exit 0 |
| `ruff format --check backend scripts tests pipelines` | 164 files already formatted; 0.061s; exit 0 |

Test/lint claim trong handoff được xác nhận.

## 13. DoD §6 matrix

| DoD | Expected | Actual evidence | Verdict |
|---|---|---|---|
| 1 | F1–F8 xong, pytest xanh, ruff sạch | pytest/ruff PASS; F5/F7/F8 còn PARTIAL | **PARTIAL** |
| 2 | 25 Q&A + 25 TRAKE, mỗi câu đã xem hình thật | Cấu trúc 50/50; direct media blocked; 25 TRAKE không `_seen` | **UNVERIFIED** |
| 3 | ≥20/25 OCR/số/giờ/tên riêng | 21/25, kiểm lại bằng nội dung | **PASS** |
| 4 | Không query lộ/ám chỉ đáp án | q311, q314, q325 fail self-check | **FAIL** |
| 5 | TRAKE khác shot, `w_frames=4` | 25/25, 123 event, GT 9 frame | **PASS** |
| 6 | ≥20 video; ≥12 video mới | 25 video; 24 ngoài cả tập base | **PASS** |
| 7 | Mọi video qua `|youtube_duration-length|<1s` | Không có `youtube_duration`/log; online blocked | **UNVERIFIED** |
| 8 | `aic_make_gt` sạch, không `t:null` | 3 output regenerate exit 0, hash match; null=0 | **PASS** |
| 9 | Bảng Q&A + TRAKE, exact/provisional, sensitivity | TRAKE và sensitivity identity tái lập; Q&A matcher comparison chưa đo; Plan midpoint khác report | **PARTIAL** |

**Independent DoD: 4/9 PASS, 2 PARTIAL, 1 FAIL, 2 UNVERIFIED.** Claim `9/9 PASS` trong Final Report không được chấp nhận.

## 14. Findings P0/P1/P2/P3

### F-01 — P1 — `REPORT_MISMATCH`

- **Requirement/claim:** Q&A đi qua review/apply-answer và có comparison exact vs provisional; Final Report tick DoD PASS.
- **Evidence:** 0/750 review answer và 0/2500 final answer; default apply path exit 1; evaluator chỉ trả 0 vì blank answer. Report đồng thời thừa nhận “chưa đo được” (`Plan50Query_Final_Report.md:99-110,216-230`).
- **File/line/call path:** `runs/q50/qa_review_filled.csv:1`, `runs/q50/qa_final.csv:1`; `scripts/aic_apply_answers.py:162-184`; `backend/aic/scoring.py:226-235`.
- **Reproduction:** chạy default apply trên `qa.csv` + `qa_review_filled.csv` → 25 query incomplete, exit 1; chạy eval exact/provisional → cả hai 0.
- **Impact:** DoD 9 và claim end-to-end Q&A không đạt; không đo được matcher uncertainty Q-06.
- **Fix direction:** sửa report thành classification B/C và DoD PARTIAL; sau khi có correct-frame candidates, điền answer thật, yêu cầu apply exit 0 rồi mới so exact/provisional.

### F-02 — P1 — `EVIDENCE_GAP`

- **Requirement/claim:** 50 query annotate từ media thật; mọi video qua duration gate; L26_V213 bị loại có evidence.
- **Evidence:** không lưu `youtube_duration`, frame, screenshot, ffprobe/yt-dlp log hay hash; 0/25 TRAKE có `_seen`; 5 Q&A `_seen` không ghi answer cụ thể; claim L26 chỉ có trong report. Browser/yt-dlp hiện bị YouTube auth block. Timestamp distribution còn có 2 TRAKE query trùng keyframe toàn bộ.
- **File/line:** `data/eval/gt_timestamps_btc_qa_trake.jsonl:1-50`; `Plan50Query_Final_Report.md:149-202,216-230`.
- **Reproduction:** `_watch` 50/50 khớp media-info nhưng không thể tính duration delta; direct spot-check q305/q303 bị bot gate.
- **Impact:** authenticity — nền của toàn bộ score — vẫn `UNVERIFIED`; DoD 2 và 7 không thể acceptance.
- **Fix direction:** commit evidence manifest per video gồm media-info URL/length, measured YouTube duration, timestamp, frame/contact-sheet hash và per-event `_seen`; lưu evidence L26_V213; reviewer spot-check lại q305/q303 + sample độc lập.

### F-03 — P2 — `GT_QUALITY`

- **Requirement/claim:** không câu nào lộ hoặc ám chỉ đáp án; Final Report claim 25/25 PASS.
- **Evidence:** q311, q314, q325 mô tả các dấu hiệu gần như định nghĩa đáp án khi che câu hỏi.
- **File/line:** `data/eval/queries_qa.jsonl:11,14,25`; DoD `Plan50Query.md:450`; claim `Plan50Query_Final_Report.md:223`.
- **Impact:** 3/25 query Q&A không đạt quality contract, có thể làm benchmark dễ/thiên lệch.
- **Fix direction:** viết lại mô tả tránh thuộc tính định danh trực tiếp nhưng vẫn giữ context thị giác; chạy blind self-check độc lập.

### F-04 — P2 — `DOC_MISMATCH`

- **Requirement/claim:** F7/F8 docs phản ánh trạng thái thật.
- **Evidence:** Plan4GB vẫn ghi 20 skeleton/0 GT (`:18`), HuongDan vẫn gọi q301–q360 skeleton (`:9-19`), Plan4GB vẫn gọi 19g30 là giả định (`:298`), HuongDan gọi gate `length-last_pts` −1..15 là “ngưỡng đúng” (`:157-160`) thay vì strong gate YouTube duration <1s.
- **Impact:** runbook hiện tại có thể khiến người tiếp theo hiểu sai data state, lịch và duration safeguard.
- **Fix direction:** cập nhật status sau implementation, đồng bộ 19g30 và thay guidance duration bằng strong gate có evidence format.

### F-05 — P2 — `REPORT_MISMATCH`

- **Requirement/claim:** sensitivity sweep theo Plan và report có semantics rõ.
- **Evidence:** report table tái lập bằng `center=keyframe` identity; Plan command là `--center midpoint`. Hai cấu hình cho bảng khác đáng kể, nhất là f4 0.0448 vs 0.0000.
- **File/line:** `Plan50Query.md:407-416`; `Plan50Query_Final_Report.md:124-135`; `scripts/aic_gt_variants.py:146-218`.
- **Impact:** người đọc có thể hiểu nhầm anti-bias midpoint curve là actual-center curve; claim “window chi phối” thiếu config provenance.
- **Fix direction:** ghi rõ center mode/command; report cả identity và midpoint hoặc giải thích vì sao deviation được chấp nhận.

### F-06 — P2 — `EVIDENCE_GAP`

- **Requirement/claim:** pilot được đánh giá và dùng làm checkpoint trước khi viết 40 query.
- **Evidence:** commit pilot chứa data nhưng không score/report; artifacts pilot/q50 untracked và chỉ có mutable timestamps; diagnosis chỉ được commit cùng scale.
- **Impact:** không chứng minh được sequencing gate §7, dù artifact hiện tại phù hợp với câu chuyện handoff.
- **Fix direction:** commit pilot report/output checksum ngay tại checkpoint; ghi quyết định go/no-go trước commit scale.

### F-07 — P2 — `EVIDENCE_GAP`

- **Requirement/claim:** experiment D 13–22 từ chứng minh 3/5 correct video, 2/5 GT và “nguyên nhân là độ dài”.
- **Evidence:** `qa_D.csv` chứa đúng outcome nhưng không có input query/command; `qa_E.csv` có kết quả tốt hơn 5/5 và 3/5 nhưng không được giải thích; range A trong report sai (67–85 thực tế, không phải 57–83).
- **File/line:** `runs/pilot/qa_D.csv:1`, `runs/pilot/qa_E.csv:1`; `Plan50Query_Final_Report.md:55-85`.
- **Impact:** architecture limitation là thật nhưng causal claim/con số D không hoàn toàn reproducible.
- **Fix direction:** lưu A/C/D/E query JSONL, command, hashes, model/corpus metadata và giải thích E; hạ wording về mức evidence cho phép.

### F-08 — P3 — `TEST_GAP`

- **Requirement/claim:** F3/F4 có meaningful tests.
- **Evidence:** không test nào trong `tests/` chứa `--only-type` hoặc cặp cờ xung đột; runtime thủ công PASS.
- **File/line:** `scripts/aic_make_gt.py:173-200`; `scripts/aic_search.py:236-253`.
- **Impact:** CLI regression có thể quay lại mà full suite vẫn xanh.
- **Fix direction:** thêm subprocess/CLI tests kiểm count/filter/duplicate semantics và F4 exit 2 trước corpus/NMT load.

### F-09 — P3 — `GT_QUALITY`

- **Requirement/claim:** Q&A bám văn phong 60–80 từ.
- **Evidence:** EN có q303=85, q305=83, q309=58; VI có năm câu ngoài range.
- **File/line:** `data/eval/queries_qa.jsonl:1,3-6,9,23`; guideline `Plan50Query.md` §4.3.
- **Impact:** minor style drift; không làm hỏng schema/score.
- **Fix direction:** chỉnh độ dài khi sửa leakage, không rút toàn bộ benchmark thành query ngắn để “làm đẹp” điểm.

## 15. Unverified / external items

- Direct frame truth cho q305, q303 và các sample khác: **UNVERIFIED** do YouTube bot/sign-in gate.
- 25/25 strong duration gate và L26_V213 exclusion: **UNVERIFIED** do thiếu tracked evidence.
- Official BTC Q&A semantic matcher Q-06: external uncertainty; provisional matcher vẫn unofficial.
- Tolerance TRAKE thực tế của BTC: external uncertainty; score thấp không phải finding code/data tự thân.
- Browser ad trap và Browser-pane → yt-dlp/ffmpeg fallback: chỉ có narrative trong report/commit message, không có reproducible artifact; `_watch` cross-check thì được xác nhận 50/50.
- Encoder long-query limitation: code capability xác nhận; fix intentionally deferred, không tính là bug scope PR này.

## 16. Final acceptance verdict

**REQUIRES_FIX**

Không cần sửa thuật toán TRAKE chỉ vì score thấp. Fix pass tiếp theo nên tập trung vào:

1. sửa semantics/report Q&A exact-vs-provisional và hoàn tất apply-answer path;
2. bổ sung evidence frame/video + duration bền vững, ưu tiên q305/q303;
3. sửa leakage q311/q314/q325;
4. đồng bộ F7/F8 docs;
5. commit pilot/ablation inputs và giải thích sensitivity center/qa_E;
6. thêm CLI regression tests F3/F4.

Review này không sửa code/data/tests/docs hiện có, không push/merge; chỉ tạo file report này.
