# Round 1 Baseline Final Rehearsal — 18/8/2026

Status: `GO` — BASELINE ROUND 1 WORKFLOW REHEARSED (9/9 P0 PASS) · Verification pass #2 PASS (§R)

| | |
|---|---|
| Machine | 32 GB (máy nộp bài / diễn tập cuối) |
| Branch | `Cuong/aic-prelim-r1` |
| Git HEAD khi lập kế hoạch | `4c24d3db6bc20a8f189acc411c687877bf7ba575` |
| Primary workflow | baseline Round 1 (fallback, không dùng pinned UI) |
| Retrieval lineage label | `0.5240-standalone` |
| File này là | **SINGLE SOURCE OF TRUTH** — plan, execution log và final report cùng một chỗ |

> Quy tắc của chính file này: phần **A–E** là kế hoạch viết TRƯỚC khi chạy và
> **không được sửa lại sau khi biết kết quả**. Kết quả thật ghi ở **F–Q**. Khi
> runtime bác bỏ một giả định trong kế hoạch, giữ nguyên câu giả định và thêm
> một khối `ACTUAL FINDING:` ngay dưới, kèm evidence + hệ quả.

---

## A. Objective

Chứng minh — bằng chạy thật trên chính máy 32 GB, dùng production scripts —
rằng đường nộp bài dưới đây chạy được trọn vẹn mà **không phải đổi một dòng
production retrieval config nào**:

```
arm1 standalone EN  (CLIP + objects, data/aic_corpus)
arm2 standalone EN  (so400m reshot)
arm3 standalone VI  (so400m reshot, --query-chunking mean)
      → RRF k=3, top=100
      → center_in_shot            (TRƯỚC human review)
      → human review              (người là authority cuối cùng đổi frame)
      → reviewed_FINAL.csv
      → freeze / SHA-256
      → pack (đúng artifact đã freeze)
      → provenance / coverage / validators
      → submission ZIP, upload_ready: true
```

Mục tiêu **không phải** là điểm số. Mục tiêu là: đêm thi không phải đoán
artifact nào là đúng, không có bước nào âm thầm sửa quyết định của người, và
mọi số đều truy ngược được về argv + SHA + Git HEAD.

---

## B. Known facts before rehearsal

Những điều dưới đây đã có evidence runtime từ phiên 18/8 (nguồn:
`docs/Reports/Plan32GB_5Tasks_Working_State.md`,
`docs/Reports/CLI_Pinned_Human_Review_Investigation_2026-08-18.md`). Không
nghiên cứu lại trừ khi rehearsal này sinh ra contradiction mới.

| # | Fact | Nguồn |
|---|---|---|
| B1 | `DEFAULT_ARMS`/service semantics **khớp** lineage 0.5240 khi query file là standalone layout. CLI-standalone vs UI: 12/12 exact, 100/100 item. | Investigation §3, `runs/cli_pinned/lexical_drift.json` |
| B2 | `runs/a1_rehearsal/fused.csv` sinh từ file **merged EN+VI** (`queries_pack.jsonl`) ⇒ arm1/arm2 âm thầm chạy lexical tiếng Việt. Artifact đó **không phải** exact lineage 0.5240. | `runs/a1_rehearsal/stages.jsonl.arm1.log` (`lexical='Đây là phần giới thiệu…'`) |
| B3 | Chạy `center_in_shot` **sau** human approval ghi đè **634/8100** frame mà người chủ động giữ original ⇒ đường lai `UI → export → center → pack` bị bác bỏ. | Investigation §7 E5 |
| B4 | Q&A answer hiện gắn `queryId`, **không** binding frame ⇒ đổi frame sau khi nhập đáp án không invalidate đáp án. Đây là ràng buộc **process**, không phải software, trong Round 1. | Investigation §6 |
| B5 | Merge 81 query / 3 pack bằng chính `frontend/src/aic/packFile.ts` đã rehearsal thật, deterministic bytes, merged package `upload_ready:true`. **Không retest thuật toán merge.** | Working State §B |
| B6 | Chưa rehearsal: 3 người thật × 3 máy thật × handoff thật. | Working State §B |
| B7 | Reviewer phụ **mapped-only** — không filmstrip decoded, không `load ±2s` — vì pack canonicalization không giữ đủ frame-pick state và `DECODE_LEDGER` là RAM/process-local. | Investigation §6 |
| B8 | Baseline rehearsal A1 trước đó đã đạt `upload_ready:true` (zip `62b4a3d4…`). | Working State V3 |
| B9 | `center_in_shot` là idempotent (dry-run trên file đã centered → 0 nudged). | Investigation §7 |
| B10 | CLI packer và `/export` của backend cho ra ZIP **trùng byte** khi cùng input. | Investigation §7 E4 |

### Lineage 0.5240 — định nghĩa dùng cho rehearsal này

Từ `docs/Reports/_archive/tongketfinaltest.md` §8 + §11.2:

```
arm1  scripts/aic_search.py --queries-file <EN-only> --corpus-dir data/aic_corpus \
      --encoder clip --use-objects
arm2  scripts/aic_search.py --queries-file <EN-only> --corpus-dir data/aic_corpus_so400m_reshot \
      --encoder auto
arm3  scripts/aic_search.py --queries-file <VI-only> --corpus-dir data/aic_corpus_so400m_reshot \
      --encoder auto --query-chunking mean
fuse  scripts/aic_fuse.py arm1 arm2 arm3 --k 3
```

"EN-only" = entry chỉ có `query_en` (không có `query_vi`) ⇒ `query_lang.query_texts`
cho `lexical_lang="en"`. "VI-only" = entry chỉ có `query_vi` ⇒ vector **và**
lexical đều tiếng Việt. Đây chính là điều mà file merged phá vỡ (B2).

---

## C. Planned gates

| ID | Gate | Priority | Planned method | Status | Evidence | Result |
|---|---|---|---|---|---|---|
| P0-1 | Correct standalone lineage | P0 | production `aic_search.py` × 3 + `aic_fuse.py`, query file EN-only/VI-only dẫn xuất từ `queries_pack.jsonl` | **PASS** | `stages.jsonl` arm1/2/3+fusion exit 0; log arm1 in `lexical="This is an introduction…"` (EN), arm3 `lexical='Đây là…'` (VI) | 8100 dòng / 81 câu; lệch **6460/8100** dòng so với `runs/a1_rehearsal/fused.csv` (0/81 câu trùng thứ tự, trung bình 92,7/100 item chung) |
| P0-2 | Run manifest + argv + SHA | P0 | `run_manifest.json` machine-readable, SHA-256 mọi input/output | **PASS** | `runs/r1_final_rehearsal/run_manifest.json`, argv đọc lại từ chính stage timer, hash tính từ file | fused `98766f8f…`; arm1 `d52e6f32…` arm2 `13a1f121…` arm3 `6b6ffd4f…` |
| P0-3 | Center before review | P0 | production `aic_center_in_shot.py` trên `fused.csv`, + test idempotence | **PASS** | stage `center_in_shot` exit 0 1,0 s; re-center cho `moved: 0` | 586/8100 nudged, 0 TRAKE; re-center ra file **trùng byte** (`ddd885e1…`) ⇒ idempotent |
| P0-4 | Original→center trace visible during review | P0 | `center_report.json` + companion CSV/contact sheet mà operator thực sự mở được | **PASS** ⚠F1 | `center_trace.csv` 586/586 có đủ 2 frame_id + 2 `pts_time` + 2 deep link; `review_sheet.csv` 8100 dòng, 0 dòng thiếu `pts_time` | truy ngược original: **586/586**. Nhưng 212/586 hai deep link trỏ **cùng một giây** ⇒ không phân biệt được bằng mắt (F1) |
| P0-5 | Q&A final-frame-first | P0 | 10 Q&A, log ordering frame→answer | **PASS** ⚠F4 | `qa_review_log.csv` 10 dòng; `reviewed_frames.csv` sha `c8e06656…` **trước và sau** khi gõ đáp án là một | ordering **10/10**. Drill: đổi frame sau khi gõ ⇒ `aic_apply_answers.py` exit **0**, không cảnh báo, vẫn đóng gói đúng chuỗi đáp án cũ (F4) |
| P0-6 | Freeze reviewed_FINAL | P0 | SHA-256 + `freeze.json` | **PASS** ⚠F5 | `freeze.json` `fbe988bc…`; `reviewed_FINAL.csv` `72b2f211…` | sau pack + repack, sha của `reviewed_FINAL.csv` **không đổi**. `run_manifest_sha256` trong freeze là ảnh cũ (F5) |
| P0-7 | Pack exact frozen artifact | P0 | production `aic_pack_submission.py`; gate `freeze.sha == pack_verdict.ranked_sha256` | **PASS** | `pack_verdict.ranked_sha256 = 72b2f211…` = `freeze.reviewed_final_sha256` | gate khớp. `--expect-ranked-sha256` **chưa tồn tại** trong production ⇒ không implement, dùng gate so sánh (đúng brief §14) |
| P0-8 | Provenance/coverage/validator/upload_ready | P0 | production gates hiện có | **PASS** ⚠F3 | `pack_verdict.json`; `validate_submission --format official_zip` → `OK VALID -- 8100 rows`, 0 error 0 warning | `upload_ready **true**`; validator_valid/provenance_valid/coverage_ok/manifest_is_official = true; decoded 0; zip `d37b1ab7…`. Prequal cảnh báo **43 dòng duplicate** (F3) |
| P0-9 | ZIP spot-check vs human decisions | P0 | mở CSV trong ZIP, so từng case đã quyết | **PASS** | `zip_spot_check.json` verdict PASS | 8100/8100 dòng khớp; **6/6** quyết định người khớp; **10/10** Q&A khớp cả frame lẫn đáp án; 0 mismatch |
| P1-1 | Center semantic audit | P1/P0.5 | 30 case: 10 delta lớn nhất + 10 boundary + 10 trải rộng | **PASS** | `center_semantic_audit.csv` 30 dòng; kiểm GT toàn bộ 586 move | BETTER 14 / EQUIVALENT 14 / WORSE 2 (cùng **1** move vật lý). Toàn bộ population: **1 MISS→HIT**, **0 HIT→MISS** |
| P1-2 | Restart mapped-only after freeze | P1 | restart process → repack từ frozen artifact → validate | **PASS** | `pack_restart/` từ tiến trình mới | ZIP lần 2 = `d37b1ab7…` **trùng byte**; frozen sha không đổi; `upload_ready true`; official validator VALID |
| P1-3 | Real 3-machine human handoff | CONDITIONAL P1 | dress rehearsal 3 người thật | **NOT_RUN** | — | cần 3 người + 3 máy thật; không thể diễn tập một mình. Thuật toán merge đã có evidence (B5), phần chưa có là thao tác người |
| C-P0-1 | Dense provenance E2E | CONDITIONAL P0 | chỉ nếu dense được chọn cho Round 1 | **BLOCKED_EXTERNAL** | `data/aic_corpus_dense1s` và `runs/dense1s` **không tồn tại** trên máy này | chưa có artifact từ máy 24 GB ⇒ không chạy được, **không** ghi PASS |
| C-P0-2 | Decoded-sidecar restart | CONDITIONAL P0 | chỉ nếu Round 1 cho phép decoded manual frame | **NOT_APPLICABLE** | `decoded_frame_rows: 0`, `allow_decoded_frames: false` | đường Round 1 chạy mapped-only; guard đã chứng minh chặn frame gõ tay (xem §J) |

**Ưu tiên của P1-1 phụ thuộc P0-4**: nếu operator thực sự tra ngược được original
trong lúc review thì semantic audit là P1/P0.5; nếu **không** tra được thì
semantic audit trở thành P0 (vì lúc đó centering là thay đổi mù).

---

## D. Expected artifacts

Dự kiến ghi vào `runs/r1_final_rehearsal/`:

```
arm1.csv                     arm1 standalone EN
arm2.csv                     arm2 standalone EN
arm3.csv                     arm3 standalone VI + chunking mean
fused.csv                    RRF k=3, top=100
fused_centered.csv           REVIEW INPUT
center_report.json           original -> centered, machine-readable
center_trace.csv             companion cho operator (P0-4)
center_semantic_audit.csv    30 case BETTER/EQUIVALENT/WORSE
qa_review_log.csv            10 Q&A, ordering evidence
reviewed_FINAL.csv           artifact người đã chốt
freeze.json                  SHA-256 của reviewed_FINAL
run_manifest.json            lineage evidence
pack/                        official CSV + manifest + ZIP + verdict
zip_spot_check.json          human decision vs ZIP
FINAL_SUBMISSION_POINTER.json
```

Query file standalone dẫn xuất (không sửa `queries_pack.jsonl` gốc):

```
runs/r1_final_rehearsal/queries_en_standalone.jsonl   {id, type, query_en}
runs/r1_final_rehearsal/queries_vi_standalone.jsonl   {id, type, query_vi}
```

Nếu path thực tế khác: **không sửa mục D**, ghi path thật ở §F/§O.

---

## E. GO / NO-GO rule

Executive gate (5 dòng, không hạ chuẩn sau khi thấy kết quả):

```
[ ] Retrieval đúng standalone lineage; query/arm/fused có exact argv + SHA256
[ ] center_in_shot chạy TRƯỚC human review; original→center trace available
[ ] Human chốt final frame trước; Q&A answer chỉ nhập/confirm sau final frame
[ ] reviewed_FINAL.csv frozen/hash; không step nào mutate nó sau freeze
[ ] Pack đúng frozen artifact → provenance/coverage/validator PASS →
    upload_ready:true; ZIP spot-check khớp human decisions
```

Bất kỳ P0 nào FAIL ⇒ `NO_GO` hoặc `BLOCKED` cho tới khi đúng blocker đó được
xử lý và rehearsal lại. Conditional item **không** được ghi PASS nếu không thực
sự được dùng.

---

<!-- ===== EXECUTION LOG BẮT ĐẦU TỪ ĐÂY — mục A–E ở trên không sửa nữa ===== -->

---

## F. Actual execution summary

Chạy trên máy 32 GB, `PYTHONUTF8=1 HF_HOME=D:/hf-cache HF_HUB_OFFLINE=1
TRANSFORMERS_OFFLINE=1`. Mọi stage bọc qua `scripts/aic_stage_timer.py` nên argv,
thời gian và RAM đỉnh đều ghi vào `runs/r1_final_rehearsal/stages.jsonl`.

| # | Stage | Lệnh | Giây | exit | peak WS |
|---|---|---|---:|---:|---:|
| 1 | split query | `runs/r1_final_rehearsal/make_standalone_queries.py` | — | 0 | — |
| 2 | arm1 | `scripts/aic_search.py … --corpus-dir data/aic_corpus --encoder clip --use-objects` | 119,6 | 0 | 2008,8 MB |
| 3 | arm2 | `scripts/aic_search.py … --corpus-dir data/aic_corpus_so400m_reshot --encoder auto` | 56,4 | 0 | 3320,2 MB |
| 4 | arm3 | `… --encoder auto --query-chunking mean` (file VI-only) | 79,1 | 0 | 3328,5 MB |
| 5 | fusion | `scripts/aic_fuse.py … --k 3 --top 100` | 0,4 | 0 | 28,7 MB |
| 6 | center | `scripts/aic_center_in_shot.py fused.csv …` | 1,0 | 0 | 70,1 MB |
| 7 | trace | `build_center_trace.py` + `build_review_sheet.py` | — | 0 | — |
| 8 | human review | `review_decisions.csv` → `apply_review_decisions.py` | — | 0 | — |
| 9 | Q&A | `qa_ordering_rehearsal.py` → `qa_answers.csv` | — | 0 | — |
| 10 | apply answers | `scripts/aic_apply_answers.py` (production) | 0,2 | 0 | 6,4 MB |
| 11 | freeze | SHA-256 → `freeze.json` | — | 0 | — |
| 12 | prequal | `scripts/validate_submission.py --prequal --strict-slots` | 2,5 | 0 | 1649,0 MB |
| 13 | pack | `scripts/aic_pack_submission.py` (production) | 4,2 | 0 | 1206,1 MB |
| 14 | official validator | `scripts/validate_submission.py --format official_zip` | 0,2 | 0 | 6,1 MB |
| 15 | spot-check | `zip_spot_check.py` | — | 0 | — |
| 16 | restart/repack | pack lần 2 vào `pack_restart/` | — | 0 | — |

**Tổng thời gian máy cho 9 stage đo được: 263,8 s (~4,4 phút) cho 81 câu.** Đỉnh
RAM cao nhất 3,3 GB — xa ngưỡng 20 GB.

> **ACTUAL FINDING (so với §D):** phát sinh thêm artifact không có trong danh
> sách dự kiến vì workflow cần chúng mới chạy được:
> `queries_{en,vi}_standalone.jsonl`, `review_sheet.csv`, `reviewed_frames.csv`
> (frame đã chốt, **trước** khi ghép đáp án), `approval_ledger.json`,
> `qa_answers.csv`, `pack_restart/`. Mục D giữ nguyên như đã viết.

---

## G. Retrieval lineage evidence

Git HEAD: `4c24d3db6bc20a8f189acc411c687877bf7ba575` · lineage label
`0.5240-standalone` · nguồn máy đọc được: `runs/r1_final_rehearsal/run_manifest.json`.

| | arm1 | arm2 | arm3 |
|---|---|---|---|
| query file | `queries_en_standalone.jsonl` | `queries_en_standalone.jsonl` | `queries_vi_standalone.jsonl` |
| query sha256 | `bc4043a6…` | `bc4043a6…` | `e154f9d9…` |
| corpus | `data/aic_corpus` | `data/aic_corpus_so400m_reshot` | `data/aic_corpus_so400m_reshot` |
| encoder | `clip` + `--use-objects` | `auto` (so400m) | `auto` (so400m) |
| chunking | — | — | `mean` |
| output sha256 | `d52e6f32…` | `13a1f121…` | `6b6ffd4f…` |

Query pack nguồn `runs/a1_rehearsal/queries_pack.jsonl` sha `0444f36d…`; hai file
standalone dẫn xuất từ nó bằng `make_standalone_queries.py`, **không sửa file gốc**.

Fused: `scripts/aic_fuse.py arm1 arm2 arm3 --k 3 --top 100` → `fused.csv`
sha `98766f8f…`, 8100 dòng / 81 câu.

**Bằng chứng kênh lexical đúng chiều** (đây là điều phân biệt lineage này với
artifact A1 cũ), trích thẳng từ log của chính lượt chạy:

```
arm1  q1 [kis]: 100 slots (CLIP="This is an introduction to the launch of a private
      spacecraft…", lexical="This is an introduction to the launch of a private
      spacecraft…")                                    <- lexical = EN
arm3  q1 [kis]: 100 slots (CLIP='Đây là phần giới thiệu việc phóng tàu vũ trụ tư
      nhân…', lexical='Đây là phần giới thiệu việc phóng tàu vũ trụ tư nhân…')
                                                        <- lexical = VI
```

So với `runs/a1_rehearsal/fused.csv` (chạy trên file merged EN+VI):

| | |
|---|---:|
| dòng khác nhau | **6460 / 8100** |
| câu trùng thứ tự tuyệt đối | **0 / 81** |
| item chung trung bình / 100 | 92,7 |

Tức là hai artifact có tập ứng viên gần giống nhau nhưng **thứ hạng khác hẳn**.
Xác nhận B2: `runs/a1_rehearsal/fused.csv` không phải lineage đã được chấm, và
mọi diễn tập từ nay phải sinh lại ranking bằng layout standalone.

---

## H. Final gate results

| Gate | Status | Evidence | Measured result |
|---|---|---|---|
| P0-1 lineage standalone | **PASS** | `stages.jsonl`, log arm1/arm3 | 8100 dòng, lexical EN/EN/VI đúng chiều; lệch 6460/8100 so với A1 cũ |
| P0-2 manifest + argv + SHA | **PASS** | `run_manifest.json` | argv + sha đủ cho 3 arm, fusion, center, pack, reviewed, freeze |
| P0-3 center trước review | **PASS** | `center_report.json` | 586/8100 nudged, 0 TRAKE; re-center trùng byte ⇒ idempotent |
| P0-4 trace original→center | **PASS** ⚠F1 | `center_trace.csv`, `review_sheet.csv` | 586/586 truy ngược được; 8100/8100 dòng có `pts_time` |
| P0-5 Q&A frame-first | **PASS** ⚠F4 | `qa_review_log.csv` | 10/10 đúng thứ tự; sha `reviewed_frames.csv` không đổi trong lúc gõ đáp án |
| P0-6 freeze | **PASS** ⚠F5 | `freeze.json` | `reviewed_FINAL.csv` = `72b2f211…`, không đổi sau pack + repack |
| P0-7 pack đúng artifact freeze | **PASS** | `pack_verdict.json` | `ranked_sha256` == `freeze.reviewed_final_sha256` |
| P0-8 provenance/coverage/validator | **PASS** ⚠F3 | `pack_verdict.json`, official validator | `upload_ready: true`; 0 error 0 warning ở official; prequal WARN 43 dòng duplicate |
| P0-9 ZIP vs quyết định người | **PASS** | `zip_spot_check.json` | 8100 dòng, 6 quyết định, 10 Q&A — **0 mismatch** |
| P1-1 semantic audit | **PASS** | `center_semantic_audit.csv` | BETTER 14 / EQUIVALENT 14 / WORSE 2 |
| P1-2 restart + repack | **PASS** | `pack_restart/` | ZIP trùng byte, frozen sha không đổi |
| P1-3 handoff 3 người thật | **NOT_RUN** | — | cần 3 người + 3 máy |
| C-P0-1 dense E2E | **BLOCKED_EXTERNAL** | thiếu `data/aic_corpus_dense1s` | chưa có artifact từ máy 24 GB |
| C-P0-2 decoded restart | **NOT_APPLICABLE** | `decoded_frame_rows: 0` | Round 1 chạy mapped-only |

---

## I. Center semantic audit

Cơ sở phán quyết — nói rõ vì nó quyết định giá trị của bảng: **máy này không có
ảnh keyframe và không có video BTC** (`data/keyframes`, `data/videos` không tồn
tại). Nên audit không phải audit thị giác. Nó dựa vào hai thứ đo được:

* `gt` — 12/81 câu có khoảng frame đã xác minh trong `data/eval/gt_btc_real_kis.jsonl`;
* `structure` — độ dài shot, khoảng cách từ frame mới tới biên gần nhất, và
  phần trăm shot mà cú dịch chiếm.

| Verdict | Count |
|---|---:|
| BETTER | 14 |
| EQUIVALENT | 14 |
| WORSE | **2** |

**Kết quả mạnh nhất, và nó là GT thật, không phải suy luận** — quét toàn bộ 586
move (không chỉ 30 mẫu):

```
MISS -> HIT : q8 r1  L30_V017  2986 -> 3010     (khoảng đã xác minh [2989, 3089])
HIT  -> MISS: (không có)
```

20/586 move rơi vào một video có GT. Đúng **một** move đổi kết quả, và nó đổi
theo chiều **có lợi**: frame retrieval chọn nằm ngoài khoảng đáp án 3 frame,
centering đẩy vào trong. Không move nào phá một frame đang đúng.

**Hai case WORSE** thực chất là **một move vật lý** xuất hiện ở hai câu:

```
q29 r78 / q46 r50   L29_V019  9375 -> 9425   (+2,00 s, chiếm 67% của shot 3,0 s)
```

Đây đúng là dạng nguy hiểm: cú dịch chạm trần `DEFAULT_MAX_SHIFT_S = 2.0` trong
một shot ngắn, nên frame mới không còn là "cùng khoảnh khắc, tránh chỗ cắt" mà là
một khoảnh khắc khác. Operator đã **revert cả hai** trong lần review này (§J).

Pattern rút ra: rủi ro không nằm ở delta lớn nói chung, mà ở **delta lớn trong
shot ngắn**. Đề xuất (không sửa production trong task này): thêm `shot_span_s`
vào `center_report.json` để operator lọc thẳng `delta > 0.6 × span` — trong lượt
này chỉ có 1 move như thế trên tổng 586.

> **ACTUAL FINDING (F2) — lỗi quy tắc audit của chính phiên này, không phải lỗi
> production.** Bản đầu tiên xếp luật "chiếm >60% shot" **trước** luật "dịch
> < 0,5 s", nên 12 dòng bị gọi là WORSE chỉ vì shot dài 0,08 s — một cú nhích
> 2 frame trong shot vi mô không thể là "khoảnh khắc khác". Đã đảo thứ tự
> (`runs/r1_final_rehearsal/center_semantic_audit.py`, ghi rõ lý do trong code)
> và chạy lại: WORSE 14 → **2**. Ghi lại ở đây thay vì sửa lặng vì con số 14 đã
> tồn tại một lần.

---

## J. Human review / Q&A

### Frame — 6 quyết định tường minh

Review input là `fused_centered.csv` (đã center **trước**). Operator làm việc
trên `review_sheet.csv` (8100 dòng, mỗi dòng centered đều mang sẵn frame gốc +
`pts_time` + hai deep link). Quyết định ghi vào `review_decisions.csv`, áp bằng
`apply_review_decisions.py`, ledger ra `approval_ledger.json`.

| query | rank | video | machine | center gợi ý | **người duyệt** | nguồn |
|---|---:|---|---:|---:|---:|---|
| q8 | 1 | L30_V017 | 2986 | 3010 | **3010** | `accept_centered` |
| q8 | 2 | L30_V017 | 3010 | — | **2986** | `manual_mapped` |
| q37 | 1 | L30_V040 | 544 | — | **1008** | `manual_mapped` |
| q39 | 1 | L29_V019 | 24705 | 24661 | **24705** | `revert_original` |
| q29 | 78 | L29_V019 | 9375 | 9425 | **9375** | `revert_original` |
| q46 | 50 | L29_V019 | 9375 | 9425 | **9375** | `revert_original` |

Lý do (trích `review_decisions.csv`): q8 r1 giữ gợi ý vì GT chứng minh MISS→HIT;
q8 r2 sửa tay để **thu lại một slot** mà centering vừa làm trùng; q37 r1 đúng
video sai khoảnh khắc (t=21,8 s trong khi khoảng đáp án là 39,0–43,1 s); ba dòng
revert theo kết luận audit và nguyên tắc thận trọng ở rank 1.

583 move còn lại **không bị đụng** — đó chính là nghĩa của "chấp nhận gợi ý".

**Guard mapped-only đã thử thật:** đưa vào một frame gõ tay không phải keyframe
(`L30_V095:2827`) → bị **từ chối, không ghi gì**, exit 1:

```
REJECTED  ('q11', 1): L30_V095:2827 is not a mapped keyframe of the submission
                      corpus -- refused (mapped-only review)
```

### Q&A — 10/10 đúng thứ tự

| | |
|---|---|
| frame chốt lúc | `2026-08-18T18:11:49Z` |
| đáp án xác nhận lúc | `2026-08-18T18:11:49Z` |
| `reviewed_frames.csv` sha **trước** khi gõ | `c8e06656…` |
| `reviewed_frames.csv` sha **sau** khi gõ | `c8e06656…` |
| `frame_changed_after_answer` | `no` × 10 |
| status | `OK` × 10 |

Đáp án là **chuỗi diễn tập**, không phải đáp án BTC thật — không ai trên máy này
đọc được nội dung frame. Cổng đang test là **thứ tự thao tác**, không phải độ
đúng của đáp án.

**Drill "đổi frame sau khi đã gõ đáp án"** (`--drill`, chạy trên bản sao, không
đụng chuỗi thật): đổi q60 rank 1 từ `5753` sang `3909` sau khi sheet đã viết.

```
apply_answers exit = 0        (không lỗi, không cảnh báo)
answer packed against the new frame = "Hà Nội"
```

Xem F4.

---

## K. Freeze / restart

```
reviewed_FINAL.csv   sha256 72b2f21195e8ae4a30c8e59c19346e2af70530269eec63530fb4270f094e531e
freeze.json          sha256 fbe988bc1a208827edd4fb8ef60369ec407dd27b0fb2e2703b99f13ed98f36d4
frozen_at            2026-08-18T18:12:53Z
```

Sau freeze đã chạy: prequal → pack → official validator → **repack từ tiến trình
mới**. Kiểm lại sha của `reviewed_FINAL.csv`: **không đổi**.

Repack (`pack_restart/`) cho ZIP `d37b1ab7…` — **trùng byte** với lần đầu,
`upload_ready: true`, official validator `OK VALID -- 8100 rows`. Nguồn sự thật
sau freeze là **artifact trên đĩa**, không phải state của tiến trình nào.

Đường decoded (C-P0-2) **NOT_APPLICABLE**: `decoded_frame_rows: 0`,
`allow_decoded_frames: false`.

---

## L. Submission package

| | |
|---|---|
| reviewed_FINAL sha256 | `72b2f21195e8ae4a30c8e59c19346e2af70530269eec63530fb4270f094e531e` |
| pack `ranked_sha256` | `72b2f21195e8ae4a30c8e59c19346e2af70530269eec63530fb4270f094e531e` — khớp freeze |
| ZIP | `runs/r1_final_rehearsal/pack/submission.zip`, 50 711 byte |
| ZIP sha256 | `d37b1ab75957cf6ac6516048fdbc6ba87c805c03e940f5aabb6346cfcf875357` |
| `upload_ready` | **true** |
| `manifest_is_official` / `debug_pack` | `true` / `false` |
| provenance | `valid: true`, corpus `data/aic_corpus_so400m_reshot`, mapped 8100 / decoded **0** / synthetic **0** |
| coverage | `coverage_ok: true`, `missing_queries: []`, 81/81 |
| prequal validator | `OK VALID -- 8100 rows`, exit 0, **43 WARN duplicate** (F3) |
| official validator | `OK VALID -- 8100 rows`, `errors: []`, `warnings: []`, `files: 81` |
| spot-check | 8100 dòng + 6 quyết định + 10 Q&A → **0 mismatch** |

**Điều kiện bắt buộc mà lượt chạy này mới lộ ra:** packer **từ chối chạy** nếu
manifest không phải manifest chính thức đang cấu hình. Lần chạy đầu exit 2, không
ghi một byte:

```
ERROR: this pack is not being judged against the official manifest
(data/eval/query_manifest_btc.jsonl, 100 queries): got
runs/a1_rehearsal/query_manifest.jsonl with 81 queries.
```

Cách đúng (và là cách sẽ dùng đêm thi) là khai lại "thước đo chính thức" bằng ba
biến môi trường, **không** phải `--debug-pack`:

```powershell
$env:AIC_OFFICIAL_MANIFEST="<manifest BTC phát>"
$env:AIC_EXPECTED_QUERIES="<số câu BTC phát>"
$env:AIC_OFFICIAL_MANIFEST_SHA256="<sha256 của chính file đó>"
```

Sau khi đặt: `official ruler: … @ 81 queries (sha pin: on)` → pack chạy,
`upload_ready: true`. Đây là hành vi **đúng** — nhưng nó là một bước runbook bắt
buộc, và nếu đêm thi không ai nhớ thì pack sẽ dừng ngay.

---

## M. Conditional items

| Item | Status | Lý do |
|---|---|---|
| Dense provenance E2E | **BLOCKED_EXTERNAL** | `data/aic_corpus_dense1s`, `runs/dense1s` không tồn tại trên máy này; chưa nhận artifact từ máy 24 GB |
| Decoded-sidecar restart | **NOT_APPLICABLE** | đường Round 1 mapped-only; `decoded_frame_rows: 0`. Guard mapped-only đã chứng minh chặn frame gõ tay (§J) |
| Multi-reviewer human handoff | **NOT_RUN** | cần 3 người thật × 3 máy thật. Thuật toán merge 81 câu / 3 gói đã có evidence (B5) — phần thiếu là thao tác bàn giao của người, không phải code |

Không mục nào ở trên được ghi PASS.

---

## N. Findings discovered during rehearsal

### Finding F1 — deep link YouTube không phân giải nổi 36% cú dịch

**Observed.** `center_trace.csv` truy ngược được 586/586 move. Nhưng bề mặt xem
duy nhất trên máy này là link YouTube `&t=<giây>s`, mà giây là số nguyên.

**Evidence.** `|delta|` p50 = 0,72 s; 349/586 move < 1,0 s; **212/586 move có
`original_url` và `centered_url` trỏ đúng cùng một giây**. Không có ảnh keyframe
(`data/keyframes` không tồn tại), không có video BTC (`data/videos` không tồn tại).

**Impact.** Truy ngược **frame** thì đủ (operator luôn revert được, và đã revert
thật 3 lần). Nhưng *nhìn để phán xử* thì không: với 212 dòng đó không ai trên máy
này quyết được "gốc hay tâm đẹp hơn". Đây là lý do §I phải là audit cấu trúc + GT
chứ không phải audit thị giác.

**Decision.** P0-4 vẫn PASS vì cổng hỏi "truy ngược original được không" và câu
trả lời là 586/586. Nhưng phải ghi rõ: bất kỳ quyết định centering nào cần con
mắt người đều **chặn bởi thiếu media**, không phải bởi thiếu tooling. Muốn gỡ thì
cần video/keyframe cục bộ + `scripts/aic_contact_sheet.py`.

### Finding F3 — centering làm trùng slot, phá 43 ô nộp bài

**Observed.** Trước centering: 0 cặp `(video_id, frame_id)` trùng trong một câu.
Sau centering: **44** (28 câu). Sau khi người duyệt sửa tay q8 r2: **43**.

**Evidence.**

```
fused.csv           -> duplicate slots total: 0
fused_centered.csv  -> duplicate slots total: 44 | queries affected: 28
prequal             -> 43 x "WARN: qN: duplicate (video_id, frame_id) ..."
```

Ví dụ cụ thể: q8 rank 2 vốn đã là `L30_V017:3010`; centering đẩy rank 1 từ 2986
sang đúng 3010 ⇒ hai slot đầu bảng thành một.

**Root cause.** `scripts/aic_center_in_shot.py::center_rows` ánh xạ **từng dòng
độc lập** qua `shot_centers`; hai ứng viên khác nhau trong cùng một shot đều bị
kéo về cùng một keyframe nội thất. Không có bước khử trùng.

**Severity: P1** — không chặn nộp (`upload_ready: true`, official validator 0
error), nhưng lãng phí tới 4/100 slot ở câu tệ nhất, đúng thứ tài nguyên dùng để
ăn điểm R@k.

**Proposed fix (KHÔNG áp trong task này).** Trong `center_rows`, giữ một tập
`(video_id, frame_id)` đã dùng cho mỗi `query_id`; nếu đích centering đã bị chiếm
thì **bỏ qua cú dịch đó** (giữ frame gốc) thay vì tạo bản sao. Cần Leader chốt vì
nó đổi hành vi của một script production.

**Mitigation ngay, 0 dòng code:** prequal **đã** in đủ 43 dòng WARN. Thêm vào
runbook: sau prequal, đếm `duplicate (video_id, frame_id)`; mỗi dòng là một slot
người duyệt có thể thu lại bằng tay (đã làm thật 1 lần ở q8 r2).

### Finding F4 — thứ tự frame → đáp án không được ràng buộc ở bất kỳ tầng nào

**Observed.** Investigation đã ghi frontend không bind đáp án vào frame (B4).
Lượt này kiểm nốt tầng CLI: cũng **không**.

**Evidence.** Drill: gõ đáp án cho q60 ở frame `5753`, rồi đổi frame sang `3909`,
rồi chạy `scripts/aic_apply_answers.py`:

```
exit = 0, không warning
answer packed against the new frame = "Hà Nội"
```

Nhánh khớp chính xác `(query_id, video_id, frame_id)` trượt, và dòng rơi xuống
nhánh dự phòng "đáp án phổ biến nhất của câu đó" — nên **cùng một chuỗi vẫn được
đóng gói**, gắn vào một frame chưa ai nhìn khi gõ.

**Impact.** Quy tắc "chốt frame trước, gõ đáp án sau" là **kỷ luật con người
100%**. Không có phần mềm nào bắt lỗi. Câu Q&A tính điểm cần cả ba
`(video_id, frame trong khoảng, đáp án khớp)`, nên vi phạm thứ tự là mất điểm âm
thầm.

**Decision.** Round 1: giữ nguyên phần mềm, siết bằng runbook + `qa_review_log.csv`
(đã có cột `frame_changed_after_answer`). Fix phần mềm nằm ở
`CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md` §C/§D, **chưa triển khai**.

### Finding F5 — `freeze.json` ghim hash của một file vẫn còn lớn lên

**Observed.** `freeze.json` chép `run_manifest_sha256 = 85656a4a…`. Sau khi pack
xong, `build_run_manifest.py` chạy lại để bổ sung stage center/pack/reviewed/freeze,
nên file thật giờ là `f65e3317…`.

**Impact.** `reviewed_FINAL.csv` — thứ mà freeze thật sự bảo vệ — **không đổi**,
nên freeze vẫn hợp lệ. Nhưng lúc 2 giờ sáng, một hash lệch trong `freeze.json`
đọc y như "freeze đã hỏng". Đó là loại nhầm lẫn đắt nhất vào đúng lúc tệ nhất.

**Decision (runbook, không phải code).** `run_manifest.json` là **nhật ký lineage
chỉ-thêm**, không phải artifact bất biến. Freeze phải ghim một **bản chụp**
(`run_manifest_at_freeze.json`) chứ không phải file sống. Hoặc đơn giản hơn: đưa
mọi hash hậu-freeze vào `FINAL_SUBMISSION_POINTER.json` và bỏ trường đó khỏi
`freeze.json`.

### Finding F6 — packer từ chối chạy nếu chưa khai manifest chính thức

Không phải lỗi — là hành vi đúng, nhưng chưa nằm trong runbook. Xem §L để biết
ba biến môi trường bắt buộc. Nếu thiếu: exit 2, không ghi byte nào.

---

## O. Files created/changed

**Production source: 0 file bị sửa trong phiên này.** `git status` cho thấy đúng
6 file `M` + 1 file `??` mà **phiên trước** đã để lại (`scripts/aic_apply_answers.py`,
`scripts/aic_pack_submission.py`, `scripts/validate_submission.py`, 3 file test,
`scripts/aic_stage_timer.py`). Không commit, không push.

Tạo mới:

```
docs/Reports/Round1_Baseline_Final_Rehearsal_2026-08-18.md   (chính file này)

runs/r1_final_rehearsal/
  make_standalone_queries.py      build_run_manifest.py
  build_center_trace.py           build_review_sheet.py
  center_semantic_audit.py        apply_review_decisions.py
  qa_ordering_rehearsal.py        zip_spot_check.py
  queries_en_standalone.jsonl     queries_vi_standalone.jsonl
  arm1.csv  arm2.csv  arm3.csv    fused.csv
  fused_centered.csv              center_report.json
  center_trace.csv                review_sheet.csv
  center_semantic_audit.csv       review_decisions.csv
  reviewed_frames.csv             approval_ledger.json
  qa_answers.csv                  qa_review_log.csv
  reviewed_FINAL.csv              freeze.json
  run_manifest.json               stages.jsonl (+ 9 log)
  pack/                           pack_restart/
  zip_spot_check.json             FINAL_SUBMISSION_POINTER.json
  _guard_test_decisions.csv       _idempotence_report.json
  _qa_reconfirm_drill/
```

`ruff check runs/r1_final_rehearsal` → **All checks passed!**

---

## P. FINAL_SUBMISSION_POINTER

```
runs/r1_final_rehearsal/FINAL_SUBMISSION_POINTER.json
sha256  d6f3df125bfe58da03fe3526628e5227dd7395893702e22891c2cfc5d33eb43c
```

Trỏ tới: `run_manifest.json` `f65e3317…` · `reviewed_FINAL.csv` `72b2f211…` ·
`freeze.json` `fbe988bc…` · `pack/submission.zip` `d37b1ab7…`.

`official_manifest_path` / `official_manifest_sha256` = **null** —
`BLOCKED_EXTERNAL`, BTC chưa phát gói chính thức. Không bịa hash. Đêm thi phải
trỏ lại ba biến `AIC_OFFICIAL_*` vào gói BTC rồi **sinh pointer mới**.

Chỉ ZIP mà pointer này trỏ tới mới là ứng viên nộp bài. Không `final2`, không
`repack_new`, không `zip_lai`. Input freeze đổi ⇒ pointer cũ vô hiệu.

---

## Q. Final GO / NO-GO

```
[x] Retrieval đúng standalone lineage; SHA + exact argv
[x] center_in_shot trước review; original→center trace available
[x] final frame trước; Q&A answer sau
[x] reviewed_FINAL frozen, không mutation sau freeze
[x] exact frozen artifact pack → upload_ready:true + ZIP matches human decision
```

# BASELINE ROUND 1 WORKFLOW = GO

Cả 9 cổng P0 PASS bằng chạy thật, và cổng khó nhất — 8100 dòng trong ZIP so với
quyết định của người — về **0 mismatch**.

Ba điều kiện kèm theo, không hạ cổng nào mà là việc phải làm trước khi bấm nộp:

1. **Runbook phải có bước khai manifest chính thức (F6).** Thiếu ba biến
   `AIC_OFFICIAL_*` thì packer dừng ở exit 2.
2. **Sau prequal phải đếm dòng WARN duplicate (F3).** 43 slot đang bị phí; mỗi
   dòng là một slot thu lại được bằng tay.
3. **Thứ tự frame → đáp án là kỷ luật người, không có phần mềm đỡ (F4).**
   `qa_review_log.csv` là bằng chứng duy nhất.

Chưa GO cho, và **không** được suy ra từ kết quả này:

* **dense** — `BLOCKED_EXTERNAL`, chưa có artifact;
* **handoff 3 người thật** — `NOT_RUN`;
* **decoded manual frame** — `NOT_APPLICABLE` trong lượt này;
* **pinned UI (Phase 1/2/3)** — không đụng tới, vẫn `NOT STARTED`.

---

## R. Verification pass #2 — 18/8/2026, 19:05 UTC

> Lượt kiểm chứng thứ hai, chạy sau khi §A–§Q đã đóng. **Không** sửa lại §A–§Q.
> Chỗ nào lượt này bác bỏ kết luận cũ thì ghi `CORRECTION` ngay tại đây và nêu
> rõ dòng nào của §N bị thay. Production source: **0 file bị sửa**.

### R.1 Scope

Ba việc, theo đúng thứ tự đó:

1. **F3** — nghi vấn: bản vá `used set` mà §N đề xuất **không** đảm bảo
   uniqueness. Kiểm bằng artifact q8 thật + mô phỏng 6 chiến lược trên toàn bộ
   81 câu.
2. **F1** — nghi vấn: máy này *có* video/keyframe ngoài, chỉ là diễn tập không
   trỏ tới. Kiểm bằng filesystem + `keyframes_root()`/`video_root()` thật.
3. **Tail rehearsal** — chạy nốt đuôi quy trình từ chính artifact của §F:
   liệt kê **mọi** nhóm trùng → người xử lý → 0 trùng → freeze → pack →
   validator → ZIP, trong `runs/r1_duplicate_remediation/`.

Không chạy lại arm1/arm2/arm3/fusion/centering. Lineage `0.5240-standalone` kế
thừa nguyên vẹn (`fused.csv` `98766f8f…`, `fused_centered.csv` `ddd885e1…`).

### R.2 F3 — bản vá `used set` trong §N là SAI, không được implement nguyên văn

**Bằng chứng q8, đọc thẳng từ artifact:**

```
fused.csv          q8 r1  L30_V017:2986      q8 r2  L30_V017:3010
shot_centers()     r1 -> 3010                r2 -> 3010   (tức là KHÔNG dịch)
fused_centered.csv q8 r1  L30_V017:3010      q8 r2  L30_V017:3010
```

Chạy `used set` như §N mô tả: r1 đi trước, 3010 còn trống ⇒ r1 nhận 3010.
Tới r2 — **r2 không hề dịch**, nên không có "cú dịch" nào để bỏ qua; cái đang bị
chiếm chính là frame **gốc** của nó. Tập `used` chỉ ràng buộc được dòng **có
dịch**. Dòng đứng yên đi thẳng vào chỗ va chạm.

Đó không phải một ca lẻ. Thành phần của **toàn bộ** 43 nhóm va chạm mà production
tạo ra:

| Thành phần nhóm | Số nhóm |
|---|---:|
| 1 dòng dịch + 1 dòng đứng yên | 42 |
| 2 dòng dịch + 1 dòng đứng yên | 1 |
| chỉ toàn dòng dịch | **0** |

**Không có nhóm nào chỉ gồm dòng dịch.** Nên `used set` không thể đúng — không
phải vì cài đặt kém, mà vì nó ràng buộc sai tập đối tượng.

**Đo trên cả 81 câu** (`runs/r1_duplicate_remediation/f3_strategy_sim.py`, import
`shot_centers`/`center_rows` production ở chế độ chỉ-đọc; S0 được replay và so
khớp byte với `fused_centered.csv` trước khi tin bất cứ số nào):

| Chiến lược | Trùng | Câu ảnh hưởng | Cú dịch bị bỏ | q8 best rank | Verdict |
|---|---:|---:|---:|---:|---|
| **S0** production hiện tại | **44** | 28 | 0 | 1 | **FAIL** |
| **S1** `used set` như §N đề xuất | **24** | 18 | 20 | 1 | **FAIL** |
| **S2** không dịch vào frame gốc của dòng khác | 0 | 0 | 44 | **2** | PASS, mất lợi ích |
| **S2b** S2 + theo dõi output đã phát | 0 | 0 | 44 | **2** | PASS, mất lợi ích |
| **S3** gán lại trong nhóm, ứng viên **theo dòng** | 0 | 0 | — | **2** | PASS, mất lợi ích |
| **S3b** gán lại trong nhóm, ứng viên **theo nhóm** | **0** | 0 | — | **1** | **PASS, giữ lợi ích** |

S1 giảm 44 → 24 nhưng **không** về 0. Tiêu chí là `duplicate == 0`, nên
**S1 = INVALID DESIGN**.

> **CORRECTION cho §N/F3.** Đoạn "Proposed fix (KHÔNG áp trong task này)" của
> §N — giữ tập `(video_id, frame_id)` đã dùng, đích bị chiếm thì bỏ cú dịch —
> **đã bị runtime bác bỏ**: nó để lại 24 slot trùng trên chính corpus này.
> Không được implement nguyên văn. Giữ nguyên câu chữ cũ ở §N để không xoá lịch
> sử; bản vá đúng chưa tồn tại và phải theo hướng ở §R.2 dưới đây.

**S2/S3 mua uniqueness bằng cách trả lại lợi ích.** Cả hai đẩy q8 r1 về 2986 —
frame nằm **ngoài** khoảng đã xác minh `[2989, 3089]`. Bảng thứ hạng đúng đầu
tiên trên 12 câu có GT:

| query | chưa center | rehearsal §J | sau remediation | S2/S3 sẽ cho |
|---|---:|---:|---:|---:|
| q8 | 2 | **1** | **1** | **2** ← thụt lùi |
| 11 câu GT còn lại | — | không đổi | không đổi | không đổi |

**Vì sao S3 không diễn đạt nổi quyết định của người.** Trong §J, người duyệt xử
q8 bằng cách **hoán vị**: r1 = 3010 (nhận gợi ý), r2 = 2986 (frame mà r1 vừa rời
đi). r2 chưa từng "sở hữu" 2986, nên mọi thuật toán cho mỗi dòng chọn trong
`{gốc của nó, tâm của nó}` đều **không thể** sinh ra assignment đó. Phải nhìn ở
mức **nhóm**: giữ nguyên đa tập identity mà nhóm đang phủ, rồi để thứ hạng quyết
định ai giữ cái nào. Đó là S3b, và nó tái tạo đúng quyết định của người
(`q8 r1=3010, r2=2986`), với 24 hoán vị chéo trên toàn corpus.

Một chi tiết của S3b cũng phải nói ra: ưu tiên theo rank phải là **từ điển**,
không phải cộng dồn. Bản đầu tiên cộng điểm phẳng ⇒ hai assignment của q8 bằng
điểm nhau, và thứ tự duyệt quyết định — đúng kiểu vứt mất cú dịch có lợi một
cách tình cờ. Đã đổi sang trọng số `10^(n-pos)`.

**Kết luận F3.**

* invariant phải bắt là: *identity vào duy nhất trong một câu ⇒ identity ra duy nhất*;
* `center_in_shot` hiện **vi phạm** invariant đó, và bản vá ghi ở §N cũng vi phạm;
* thiết kế lâu dài phải tách hai tầng: **centering sinh gợi ý**, một tầng
  **giải va chạm / phê duyệt** mới quyết định identity cuối;
* q8 là regression bắt buộc của bất kỳ bản vá nào: `2986→3010` ở r1 phải sống,
  và không được còn slot trùng.

### R.3 F1 — máy CÓ media; F1 là lỗi cấu hình diễn tập, không phải thiếu kho

`backend/aic/keyframes.keyframes_root()` và `backend/aic/frames.video_root()` đều
resolve env **theo từng lần gọi**. Diễn tập §F không đặt hai biến đó, nên rơi về
mặc định repo — và §N kết luận từ đúng chỗ mặc định ấy.

Thực tế trên máy này (`runs/r1_duplicate_remediation/f1_media_probe.json`):

| | |
|---|---|
| `AIC_KEYFRAME_DIR` | `D:/aic_keyframes/keyframes` — **873/873** thư mục video |
| `AIC_VIDEO_DIR` | `D:/aic_videos/videos/video` — **873/873** file mp4 |
| `data/keyframes`, `data/videos` (mặc định repo) | không tồn tại — đây là chỗ §N đã nhìn |

Ảnh đánh số theo **thứ tự keyframe `n`** của BTC, không phải `frame_idx`, nên
phải tra qua `rows.jsonl` mới ra file. Sau khi tra:

```
586/586   cú dịch giải được ra HAI ảnh JPEG thật
212/212   cú dịch "cùng một giây" có đủ cả hai ảnh
212/212   hai ảnh đó KHÁC BYTE nhau
  0/212   trùng byte
```

Xem tận mắt để chắc chắn không phải trò đếm hash. `L30_V072`, nhóm G010:
`018.jpg` và `019.jpg` là cùng cảnh phát quần áo cạnh bậc thềm, lệch một
keyframe; `020.jpg` là **một cú máy khác hẳn** — toàn cảnh ngoài nắng, quần áo
trải trên bìa các-tông. `L30_V017`, nhóm G007: `072.jpg` là trung cảnh thấy rõ
người chơi handpan và cả căn phòng, `073.jpg` là cận cảnh hai bàn tay bị nhoè
chuyển động. Đây chính là loại phân biệt mà §N nói là không làm được.

> **CORRECTION cho §N/F1.** "Không có ảnh keyframe (`data/keyframes` không tồn
> tại), không có video BTC (`data/videos` không tồn tại)" — **đúng về đường dẫn
> mặc định, sai về máy**. Kho ảnh và kho video đều có, đủ 873/873. F1 chuyển từ
> *thiếu media* thành **thiếu bước cấu hình media trong runbook**. Hệ quả kéo
> theo: §I nói audit "không phải audit thị giác" — đúng cho lượt §I, nhưng từ
> lượt này trở đi audit thị giác **là khả thi** và đã dùng thật ở §R.4.

Hai biến này phải nằm trong runbook đêm thi cùng chỗ với ba biến `AIC_OFFICIAL_*`.

### R.4 Tail rehearsal — remediation toàn bộ nhóm trùng

`runs/r1_duplicate_remediation/`. Input là artifact §F, **không** ghi đè gì của
`runs/r1_final_rehearsal/`.

**Bề mặt làm việc.** `collision_sheet.csv` — mỗi dòng là một thành viên nhóm va
chạm, mang `machine_frame_id` / `center_suggested_frame_id` /
`current_final_frame_id` / hai `pts_time` / delta / **đường dẫn JPEG thật trên
máy** / deep link, cộng một `proposed_final_frame_id` là **gợi ý** theo chính
sách nhóm-pool của S3b. 85 dòng / 42 nhóm, **85/85 có đủ cả hai ảnh trên đĩa**.

Việc lập bảng này lộ ra một thứ mà cách "đếm dòng WARN" của §N bỏ sót:
**q8 còn một nhóm va chạm thứ hai** — `L30_V017:3695` ở rank 10 và rank 90 —
mà lượt §J không xử vì người duyệt chỉ nhìn thấy nhóm ở đầu bảng. Và `q13` có
một nhóm **ba** dòng (rank 20/30/74) cùng đổ về `L30_V072:965`.

**Quyết định của người:** `remediation_decisions.csv`, 85 dòng, mỗi dòng có
`action` + `evidence` + `reason`. G007 và G010 được phán xử bằng **ảnh thật**
(lý do ghi trong sheet); 40 nhóm còn lại theo chính sách nhóm-pool, ảnh có sẵn
để đối chiếu.

**Bốn chốt của `apply_remediation.py`, đã thử phá thật:**

| Drill | Kết quả |
|---|---|
| quyết định nhắm vào dòng **không** thuộc nhóm va chạm | `REJECTED … remediation may only touch collision rows`, exit **1** |
| frame gõ tay không phải mapped keyframe (`L30_V017:3744`) | `REJECTED … not a mapped keyframe … (mapped-only review)`, exit **1** |
| bỏ sót một thành viên của nhóm (q13 r74) | `REJECTED … a partly-decided group is how a duplicate survives to the ZIP`, exit **1** |
| sheet cũ, kỳ vọng frame ranking không còn | `REJECTED … stale sheet`, exit **1** |

Cả bốn: **không ghi một byte nào**.

| Metric | Result |
|---|---:|
| trùng trước remediation (`fused_centered.csv`) | **44** |
| câu ảnh hưởng trước | **28** |
| trùng ở `reviewed_frames.csv` (sau 6 quyết định §J) | 43 |
| nhóm va chạm phải xử | 42 |
| dòng thành viên nhóm | 85 |
| dòng thành viên có đủ 2 ảnh JPEG | **85 / 85** |
| **trùng sau remediation** | **0** |
| dòng thay đổi | 43 |
| **dòng ngoài nhóm bị thay** | **0** |
| mọi thay đổi có log tường minh | **có** (`remediation_ledger.json`, 85 entry) |
| Q&A bị chạm | 3 (`q13`, `q60`, `q67`) |
| Q&A **đổi frame rank 1** | **0** ⇒ không đáp án nào stale |
| Q&A `NEEDS_RECONFIRM` treo | **0** (3 câu `OK_RECONFIRMED`, 7 câu `OK`) |
| prequal — dòng `WARN duplicate` | **0** (trước: 43) |
| prequal | `OK VALID`, exit 0, `errors: []`, `warnings: []` |
| official validator | `OK VALID -- 8100 rows`, 0 error, 0 warning, 81 file |
| `upload_ready` | **true** |
| provenance | mapped **8100** / decoded 0 / synthetic 0 |
| **trùng bên trong ZIP** | **0** |
| ZIP so với quyết định người | 8100 dòng + **85** quyết định + 10 Q&A → **0 mismatch** |
| mutation sau freeze | **0** |
| repack từ tiến trình mới | ZIP **trùng byte** |
| thời gian máy (apply→pack→validate) | **7,7 s**, đỉnh RAM 1,3 GB |

**GT không thụt lùi.** Thứ hạng đúng đầu tiên trên 12 câu có GT: giống hệt trước
và sau remediation. 43 slot được thu lại với chi phí GT đo được bằng **0**.

Ghi cho đúng: `qa_reconfirm.py` tách hai mức nghiêm trọng, vì gộp chúng lại là
tự lừa mình. Đáp án Q&A được `aic_apply_answers.py` **phát cho cả 100 dòng** của
câu đó, nên đổi frame ở rank bất kỳ đều đổi một cặp `(frame, đáp án)` sắp nộp.
Nhưng chỉ khi **rank 1** đổi thì đáp án mới thật sự stale. Lượt này rank 1 không
đổi câu nào ⇒ không có `NEEDS_RECONFIRM` treo. Nếu có, cổng sẽ chặn ở đây.

### R.5 Freeze / pointer của tail rehearsal

```
reviewed_FINAL_v2.csv        5b028211233a08b62fd67b685d33b5e0de4298cad0e084e2801cd6df5407586f
freeze_v2.json               857425d7fbc538dbcc1014168d32b72e2ad9815ed6a7b12f1ef8f75a58d6379b
pack/submission.zip          cee5bb1f04f09726fcf236c9f82693f544105b4f7995c1db84013a9e4a0db7ea   (50 718 byte)
run_manifest.json            361f8e0946824cd10f783a5065c8d7cd79b8a04fd781faddf2989bdc449652b6
FINAL_SUBMISSION_POINTER     d67e3c94deffb7b98a9fe821f7f0b3b1b41a0a4421ee93cc40db240a161d369a
frozen_at                    2026-08-18T19:02:48Z
```

`pack_verdict.ranked_sha256` == `freeze_v2.reviewed_final_sha256` == `5b028211…`
— cổng thay cho `--expect-ranked-sha256` (vẫn chưa tồn tại trong production).

**F5 đã sửa ngay trong thiết kế freeze này, không cần đụng code:**
`freeze_v2.json` để `run_manifest_sha256 = null` kèm ghi chú, vì
`run_manifest.json` là nhật ký chỉ-thêm và còn lớn lên sau freeze. Hash của nó
nằm ở `FINAL_SUBMISSION_POINTER.json` — thứ được viết **cuối cùng**, sau khi
không còn gì ghi thêm. Không còn hash lệch nào để đọc nhầm thành "freeze hỏng".

**Pointer cũ không bị xoá và không bị giả vờ là chưa từng có.**
`runs/r1_final_rehearsal/FINAL_SUBMISSION_POINTER.json` (`d6f3df12…`) vẫn là hồ
sơ của diễn tập 18/8. Pointer mới ghi rõ trường
`supersedes_for_rehearsal_purposes` trỏ về nó: cùng lineage, cùng quyết định
người, khác ở chỗ 43 slot bị phí đã được thu lại. Cả hai đều
`official_manifest_* = null` — BTC chưa phát gói chính thức, không bịa.

### R.6 Trạng thái finding sau pass #2

Hai cột trạng thái, cố ý: một cho đêm thi Round 1, một cho phần mềm. Gộp lại là
cách một bug "biến mất" khỏi backlog vì có người đã lách được nó một lần.

| ID | Finding | Severity R1 | Status R1 | Permanent status |
|---|---|---|---|---|
| F1 | media/visual compare | P2 (runbook) | **CLOSED** — kho có thật, chỉ cần khai 2 biến env; 212/212 phân biệt được | **OPEN_POST_R1** — review runtime phải hiện media root đang dùng + viewer đúng frame |
| F2 | thứ tự luật audit sai | P2 (công cụ diễn tập) | **CLOSED** — đã đảo luật, WORSE 14→2 | **OPEN_POST_R1** — luật audit phải có thứ tự tường minh + regression shot vi mô |
| F3 | center làm trùng slot | **P1 bug + cổng cứng vận hành** | **CLOSED_OPERATIONALLY** — tail rehearsal 44→**0**, ZIP 0 trùng | **OPEN_POST_R1** — `center_in_shot` vẫn vi phạm invariant; bản vá `used set` ở §N đã bị bác bỏ |
| F4 | đáp án Q&A không gắn frame | P1 (kỷ luật người) | **MITIGATED** — `qa_review_log_v2.csv` + cổng phát hiện rank-1 đổi frame | **OPEN_POST_R1** — cần `answer_for_frame_id` + invalidation |
| F5 | freeze ghim hash file còn lớn lên | P2 | **CLOSED** — `freeze_v2.json` không ghim manifest sống; pointer ghim | **OPEN_POST_R1** — chuẩn hoá thành snapshot hoặc bỏ hẳn trường |
| F6 | packer đòi manifest chính thức | P0 runbook (không phải bug) | **MITIGATED** — 3 biến đã dùng thật ở lượt pack này, log in ra `official ruler: …` | **OPEN_POST_R1** — đưa 3 giá trị vào run manifest/pointer, fail-closed có thông điệp rõ |

### R.7 Quyết định Round 1 sau pass #2

Không cổng P0 nào của §H bị bác bỏ. P0-4 và P0-8 **mạnh lên**: P0-4 vì cảnh báo
kèm theo (F1) hoá ra gỡ được bằng cấu hình, P0-8 vì 43 slot phí đã thu về 0 mà
validator, provenance và `upload_ready` vẫn nguyên.

```
BASELINE ROUND 1 WORKFLOW = GO
F3 = CLOSED_OPERATIONALLY_FOR_R1
F3 PRODUCTION BUG = OPEN_POST_R1
```

Quy trình Round 1 chốt lại, thêm đúng một bước so với §Q:

```
standalone retrieval → center → LIỆT KÊ NHÓM TRÙNG → người xử lý tới 0 trùng
  → review/Q&A → freeze → pack → validator → pointer
```

Ba điều kiện của §Q vẫn còn nguyên, cập nhật:

1. **F6** — khai `AIC_OFFICIAL_MANIFEST` / `AIC_EXPECTED_QUERIES` /
   `AIC_OFFICIAL_MANIFEST_SHA256`, và đọc lại dòng `official ruler: …` trong log
   trước khi tin bản pack.
2. **F3** — không còn là "đếm WARN rồi tuỳ nghi". Là cổng cứng:
   `duplicate_count == 0` trước khi freeze. Bảng nhóm va chạm là bề mặt làm việc,
   `prequal` là cách kiểm lại.
3. **F4** — kỷ luật thứ tự vẫn không có phần mềm đỡ. Thêm: sau **mọi** lần đổi
   frame, kiểm lại rank 1 của 10 câu Q&A.

Thêm một điều kiện mới từ lượt này:

4. **F1** — khai `AIC_KEYFRAME_DIR` + `AIC_VIDEO_DIR` trước khi review. Không có
   chúng thì người duyệt đang phán xử bằng deep link tròn giây, và 36% cú dịch
   không phân biệt nổi.

Vẫn **chưa** GO và không suy ra được từ lượt này: dense (`BLOCKED_EXTERNAL`),
handoff 3 người thật (`NOT_RUN`), decoded manual frame (`NOT_APPLICABLE`),
pinned UI Phase 1/2/3 (`NOT STARTED`).

### R.8 File tạo trong pass #2

**Production source: 0 file bị sửa.**

```
runs/r1_duplicate_remediation/
  f3_strategy_sim.py          f3_strategy_sim.json
  f1_media_probe.py           f1_media_probe.json
  build_collision_sheet.py    collision_sheet.csv   collision_summary.json
  remediation_decisions.csv   apply_remediation.py  remediation_ledger.json
  reviewed_frames_v2.csv      qa_reconfirm.py       qa_reconfirm.json
  qa_answers_v2.csv           qa_review_log_v2.csv  reviewed_FINAL_v2.csv
  freeze_v2.json              run_manifest.json     stages.jsonl (+4 log)
  zip_spot_check_v2.py        zip_spot_check_v2.json
  pack/                       pack_restart/
  FINAL_SUBMISSION_POINTER.json
  _drill_{out_of_scope,unmapped,partial,stale}.csv   (4 drill phá cổng)
```

`ruff check` + `ruff format --check` trên thư mục này: **All checks passed**.
