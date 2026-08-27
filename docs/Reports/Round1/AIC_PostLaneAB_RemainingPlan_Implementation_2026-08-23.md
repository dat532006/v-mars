# AIC post-Lane A+B integration — gate report

Ngày kiểm tra: 2026-08-23

Phạm vi: PR #65, cross-lane pre-T3.2 gate, regression trước T3.2

Checkout tích hợp được audit: `bc2b81dd0708bfcfd2b39f2ce71b1c318e849db8`

## 1. Final verdict

```text
IMPLEMENTATION BLOCKED — DO NOT FREEZE
```

Quyết định cross-lane:

```text
NO-GO FOR T3.2 OCR INTEGRATION
```

PR #65 đã được fetch và hợp an toàn vào worktree riêng. Tuy nhiên claim “13 cổng xanh, chỉ còn 1 cổng đỏ do người chấm” không tái lập được trên merged checkout và dữ liệu hiện có. Ít nhất bốn nhóm blocker độc lập còn tồn tại:

1. corpus ở production-default path không phải corpus đã được lock;
2. clean baseline được tạo trước thay đổi q16 và không đại diện merged input hiện tại;
3. cả 7 nhãn độc lập vẫn trống, trong khi tool có thể GREEN ở 5/7 và bộ dò circularity q4 không hoạt động với query hiện tại;
4. provenance nguồn keyframe chưa được seal trong artifact bàn giao.

Theo stop conditions của brief, T3.2 và mọi phase sau T3.2 **không được bắt đầu**. Không có benchmark OCR before/after, E2E, restart/recovery, live preflight, pack dry-run hay rehearsal nào được claim trong phiên này.

## 2. Git provenance

| Mốc | SHA / trạng thái |
| --- | --- |
| Original worktree | `C:\Users\Admin\Code\AI Challenge` |
| Original branch | `Cuong/aic-prelim-r1` |
| Original HEAD | `0cf6576e2241d882acd00d087f3be88281dbbe75` |
| Lane A remediation HEAD | `0cf6576e2241d882acd00d087f3be88281dbbe75` |
| Lane B remote HEAD | `59d17f1105ff2d247594f45408f5530d65ad797b` |
| Lane A/B merge-base | `e2a402bac907880aa95d6d5a8345756f4a6db729` |
| PR #65 head / remote r1 | `bc2b81dd0708bfcfd2b39f2ce71b1c318e849db8` |
| PR #65 parents | `0cf6576e2241d882acd00d087f3be88281dbbe75`, `59d17f1105ff2d247594f45408f5530d65ad797b` |
| Integration worktree | `C:\Users\Admin\Code\AI Challenge-post-lanes` |
| Integration branch | `local/aic-post-lanes-integration` |
| Audited integration HEAD | `bc2b81dd0708bfcfd2b39f2ce71b1c318e849db8` |

## 3. Integration strategy

Integration branch/worktree đã được tạo riêng, ban đầu từ Lane B cũ `e2a402b`, rồi fast-forward theo ancestry tới Lane A `0cf6576`. Sau khi user báo PR #65, remote được fetch lại và branch tích hợp fast-forward tới merge commit `bc2b81d` đã chứa đúng hai parent Lane A và Lane B mới nhất.

- Không cherry-pick trùng 12 commit Lane B.
- Không có conflict Git phải giải bằng `ours`/`theirs`.
- Không merge, checkout, stash, restore hoặc commit trong original dirty worktree.
- Không push, mở PR hay merge vào shared branch trong phiên này.

## 4. Lane B remediation verification

| Gate | Claim bàn giao | Git / artifact evidence | Runtime evidence trên merged state | Verdict |
| --- | --- | --- | --- | --- |
| Evidence tree | Evidence đã seal | `runs/EVIDENCE_SHA256.txt`: 528/528 dòng checksum khớp; 25 dòng prose không phải checksum được bỏ qua | Verifier exit 0 | **PASS** |
| Canonical OCR artifact | 177.321 dòng, 873 video, complete | `runs/ocr/ocr_keyframes.jsonl` SHA-256 `afee009ca0b5c8014a1942025eda52101ab5e5bb88d1850285cbc836f92e0b24` | 177.321 row, 0 malformed | **PASS** |
| OCR source/map identity | 0 mismatch, 0 unmapped | Map digest khớp khi chỉ định external authoritative map | 177.321 unique `(video_id,n)`; 176.707 unique `(video_id,frame_idx)`; đúng 614 nhóm duplicate size 2; 0 mismatch; 0 unmapped | **PASS** |
| Canonical production corpus | Corpus SO400M đã lock | Lock: 51.642 shots, rows SHA `d2a7abed29866c77d23b95ab30516e89943f74e7626e34397909dfe0010859c6` | Default path hiện có 80.776 shots, rows SHA `0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532` | **FAIL** |
| Clean baseline | Baseline sạch, tái lập | `HASHES.txt` 5/5 khớp, `git_dirty=false`, nhưng pin commit `7ca53eb` và query-en SHA `a0f8a1ef…` | Merged query-en SHA là `efeb253e517ae50471f0039fd8d9c4a79a47818ae80f279a1e9150e18e767263`; corpus default cũng drift | **FAIL** |
| Raw control replay | 18/18 byte-equal | Raw lock tự nhất quán | 18/18 khi explicit corpus 51.642 đúng bytes khóa | **PASS, conditional** |
| Production-order replay | 18/18 byte-equal | Lock có digest production-order nhưng không persist `ranked_production.csv` | Default corpus 80.776: chỉ 4/18 control khớp, exit 1; explicit alternate corpus 51.642: 18/18, exit 0 | **FAIL ở default path** |
| Independent 7/7 labels | Chỉ còn người điền nhãn | 7 sheet JPG + 7 index đều khớp hash, mỗi sheet có 30 tile và 210/210 keyframe tồn tại; nhưng `data/eval/ocr_gate_adjudication.jsonl` vẫn có 7 verdict/expected/confidence null và `silver_ocr_gate_r1.jsonl` không tồn tại | `aic_ocr_gate_labels.py check`: 0 GROUNDED, 7 unadjudicated, exit 1 | **FAIL** |
| Label-gate enforcement | Schema/circularity bảo đảm gate độc lập | `MIN_SCORED=5`; build bỏ NOT_IN_CORPUS/UNRESOLVABLE khỏi silver và có thể GREEN ở 5/7. Circularity detector chỉ lấy text trong dấu quote, nhưng 7 query không có quote. Mọi `circularity_override` lại bị thêm thẳng vào RED | Exact 7/7 acceptance không được tool cưỡng chế; q4 detector trả `None`; `check` cũng không bắt duplicate row, sai `query_id↔n` hoặc thiếu evidence SHA | **FAIL** |
| A2 amendment | A2' thay probe không tồn tại | Amendment có provenance và không sửa OCR artifact | `mazut=11`, `15.560=3`, `15.562=5`, `CAPE SHARK=1`; probe exit 0 | **PASS cho A2'** |
| OCR producer provenance | UNKNOWN được ghi rõ; digest keyframe đang tính | Addenda vẫn ghi keyframes digest `ĐANG TÍNH`; producer working-tree/model-weight/VietOCR revision còn UNKNOWN | External root có 873 thư mục, 177.321 file, 30.778.097.423 byte; phép băm read-only chưa hoàn tất và chưa được bind vào committed provenance | **INSUFFICIENT EVIDENCE** |
| Scorer fail-closed | Missing coverage/rank/window phải fail | Code và test mới có acceptance mode | Targeted runtime tests pass | **PASS cho tested paths** |
| Exact 7/18 fixture | q3,q4,q9,q12,q15,q17,q23; q13 false | Fixture/source hashes khớp; 25 unique query | Contract tests pass | **PASS** |
| Retrieval defaults | Không thay default | `DEFAULT_ARMS` block giống ở `e2a402b`, `59d17f1`, `bc2b81d`; default path string không đổi | Path string ổn nhưng bytes phía sau path không ổn định | **PASS về code; FAIL về corpus identity** |

Do các FAIL ở corpus, current baseline, independent labels và gate enforcement, không thể nâng verdict bằng việc tất cả unit test đều xanh.

## 5. Cross-lane GO decision

Các điều kiện bắt buộc không đạt:

```text
[FAIL] Lane B remediation verified as claimed
[FAIL] canonical production corpus sealed at the production-default path
[FAIL] clean baseline reproducible for merged HEAD/current inputs
[FAIL] independent 7-query evaluation set usable
[FAIL] producer keyframe provenance fully sealed
[PASS] canonical OCR artifact structurally sealed
[PASS] OCR identity mapping has 0 unexplained mismatch
[PASS] duplicate-frame population measured and contract available
[PASS] q16 remains context + E1 + E2 + E3
[PASS] merged pre-T3.2 code tests have no unexplained P0 regression
[PARTIAL] production defaults are known, but default path resolves to different corpus bytes
```

Vì vậy quyết định duy nhất hợp lệ là:

```text
NO-GO FOR T3.2 OCR INTEGRATION
```

## 6. T3.2 implementation

Trạng thái: **NOT STARTED — BLOCKED AT CROSS-LANE GATE**.

Không có thay đổi ở loader/index, ranked OCR search, candidate union, score, provenance, snapshot hoặc service. `runs/ocr/*` không bị sửa. Không tạo arm thứ tư và không thay visual architecture.

## 7. OCR artifact

| Thuộc tính | Evidence |
| --- | --- |
| File | `runs/ocr/ocr_keyframes.jsonl` |
| SHA-256 | `afee009ca0b5c8014a1942025eda52101ab5e5bb88d1850285cbc836f92e0b24` |
| Rows | 177.321 |
| Videos | 873 |
| Malformed rows | 0 |
| Unique source identity `(video_id,n)` | 177.321 |
| Unique final identity `(video_id,frame_idx)` | 176.707 |
| Duplicate final-frame groups | 614, tất cả size 2 |
| Map mismatches / unmapped | 0 / 0 |

Artifact integrity pass không tự chứng minh OCR production channel hay acceptance benchmark pass.

## 8. OCR gating

Fixture contract đúng:

```text
enabled:  q3 q4 q9 q12 q15 q17 q23
disabled: 18 query còn lại
boundary: q13 = false
```

Nhưng evaluation chưa usable: 7/7 adjudication còn trống. Ngoài ra, tool hiện cho phép 5 GROUNDED row thành GREEN và circularity detector không trích được window nào từ 7 query hiện tại. Vì vậy không được chỉ “điền nhãn” trong file đang có rồi coi gate đã đóng; cần reviewer thật sự mới, bị cô lập khỏi OCR/history, và kiểm tra hậu nghiệm 7/7 bằng contract đã sửa hoặc thủ tục độc lập có bằng chứng.

## 9. OCR benchmark

Không chạy T3.2 benchmark vì chưa GO. Chỉ chạy replay pre-integration control:

| Corpus dùng để replay | Shots | Rows SHA | Raw 18 control | Production-order 18 control |
| --- | ---: | --- | --- | --- |
| Default path `data/aic_corpus_so400m_reshot` trên máy hiện tại | 80.776 | `0604b3bf…` | không dùng làm lock authority | 4/18, **RED** |
| Alternate bytes `data/aic_corpus_siglip2_so400m` | 51.642 | `d2a7abed…` | 18/18, GREEN | 18/18, GREEN |

Đây là path/content drift, không phải bằng chứng ranking code tự regress. Tuy nhiên production-default identity vẫn fail, nên replay bằng alternate path không đủ cấp GO.

Không có aggregate/per-query Video@k hoặc Moment@k before/after T3.2 để báo cáo.

## 10. Remaining plan task matrix

| Task | Initial evidence | Action trong phiên | Gate / final |
| --- | --- | --- | --- |
| T0 | Có historical implementation/report | Chỉ audit prerequisites | **NOT RE-CERTIFIED sau merge** |
| T1 | Có historical implementation/report | Chỉ audit prerequisites | **NOT RE-CERTIFIED sau merge** |
| T2 | Có historical implementation/report | Chỉ audit prerequisites | **NOT RE-CERTIFIED sau merge** |
| T3.1 | Có historical implementation/report | Verify defaults/control artifacts | **PARTIAL; current baseline drift** |
| T3.2 | Chưa được phép integrate | Dừng ở cross-lane gate | **BLOCKED** |
| T3.3 | Optional sau T3.2 | Không chạy | **DEFERRED_PER_PLAN** |
| T4 | Phase sau T3.2 | Không chạy | **BLOCKED BY T3.2 GATE** |
| T5a | Phase sau T3.2 | Không chạy | **BLOCKED BY T3.2 GATE** |
| T5b | Phase sau T3.2 | Không chạy | **BLOCKED BY T3.2 GATE** |
| T6.1 | Phase sau T3.2 | Không chạy | **BLOCKED BY T3.2 GATE** |
| T6.2 | Phase sau T3.2 | Không chạy | **BLOCKED BY T3.2 GATE** |
| T6.3 | Phase sau T3.2 | Không chạy | **BLOCKED BY T3.2 GATE** |
| T6.4 | Phase sau T3.2 | Không chạy | **BLOCKED BY T3.2 GATE** |
| OCR/final-frame dedupe | 614 duplicate groups đã đo | Verify identity artifact; không implement T3.2 aggregation | **CONTRACT READY, IMPLEMENTATION NOT ENTERED** |
| Slot-per-video cap | Chưa có current benchmark trong phase này | Không chạy | **NOT RE-AUDITED** |
| Regression | Cần pre-T3.2 regression | Chạy backend/frontend/quality | **PASS cho code tests; data gates vẫn RED** |
| Restart/recovery | Sau T3.2 | Không chạy | **BLOCKED** |
| Rehearsal | Sau preflight/pack | Không chạy | **BLOCKED** |
| Freeze readiness | Cần toàn bộ mandatory gates | Không freeze | **DO NOT FREEZE** |

## 11. Production defaults

Không có production-default code change từ Lane A/B integration:

```text
DEFAULT_ARMS:
  arm1 query_chunking = off
  arm2 query_chunking = off
  arm3 query_chunking = mean

DEFAULT_SO400M_CORPUS_DIR = data/aic_corpus_so400m_reshot
```

Block `DEFAULT_ARMS` có cùng SHA-256 `9451117c…` tại base, Lane B và merged HEAD. Tuy nhiên path mặc định hiện trỏ tới 80.776 shots, trong khi control lock được dựng trên 51.642 shots; “path string unchanged” không đồng nghĩa “production corpus bytes unchanged”. Không promote parity/chunking/OCR config nào.

## 12. Benchmark before/after

Không có T3.2 candidate nên không có before/after retrieval benchmark hợp lệ. Baseline lock lịch sử có `git_dirty=false` và checksum nội bộ đúng, nhưng không được dùng làm baseline chính cho merged HEAD vì:

- pin commit `7ca53eb5a1d77c4530f9fa5122b8fc5de07bf95b`;
- pin query-en SHA `a0f8a1ef76b85c5a326e180d0285486e8252ce7f5813d3c3b6fea736b802ead4`;
- merged query-en SHA `efeb253e517ae50471f0039fd8d9c4a79a47818ae80f279a1e9150e18e767263` sau q16 remediation;
- pin 51.642-shot corpus nhưng default machine path hiện có 80.776 shots;
- không persist `ranked_production.csv` cho production-order baseline.

## 13. Test matrix

| Suite | Kết quả thực tế |
| --- | --- |
| Targeted PR #65 modules | `55 passed, 1 skipped in 19.17s` |
| Full backend pytest | `1317 passed, 6 skipped, 407 subtests passed, 1 warning in 105.61s` |
| Backend warning | `faster-whisper` không cài; test tương ứng skip/warn, không được diễn giải là live ASR proof |
| Ruff check | PASS |
| Ruff format check | PASS, 247 files already formatted |
| Frontend Vitest | `168 passed, 0 failed` |
| Frontend TypeScript | 3 project configs PASS với `--noEmit --incremental false` |
| Frontend lint | exit 0 |
| Frontend Vite build | exit 0; warning bundle size/CommonJS `dashjs`, không có build failure |
| OCR label check | exit 1, 0/7 adjudicated |
| Production control replay at default corpus | exit 1, 4/18 |

Test code xanh không supersede corpus/baseline/human-evaluation failures.

## 14. E2E

**NOT RUN.** Cross-lane GO fail trước khi có OCR-enabled service path. Không claim normal KIS/Q&A/TRAKE/manual rescue/OCR rescue/snapshot/pack matrix là E2E chỉ dựa trên unit tests.

## 15. Restart/recovery

**NOT RUN.** Không có T3.2 implementation hợp lệ để load/restart/restore. Không claim persistence hoặc provenance-after-restart.

## 16. q16

Merged state giữ đúng quyết định người:

```text
data/eval/manifest_r1.jsonl:
  context_is_event = true
  n_events = 4
  n_events_status = resolved

data/eval/queries_p1_vi2en_vinai.jsonl:
  events_vi count = 4
  events_en count = 4
  order = context + E1 + E2 + E3
```

Đây là thay đổi đúng contract, nhưng nó làm SHA query-en khác baseline Lane B; baseline cần được dựng lại sau khi corpus authority được chốt.

## 17. Preflight

**NOT RUN live.** Backend regression có preflight-related unit coverage nhưng không thay thế canonical live preflight với current corpus/keyframe roots và human review state. Không claim exit 0/GREEN.

## 18. Pack dry-run

**NOT RUN.** Không có final OCR benchmark, review/freeze state hay preflight GREEN. Không claim `upload_ready`, validator validity, ZIP membership hoặc provenance pack.

## 19. Plan acceptance gates

| Acceptance gate | Current evidence | Verdict |
| --- | --- | --- |
| Manifest missing/mismatch fails | Unit regression xanh; không chạy live pack path | **TESTED_ONLY** |
| Truncation diagnostics | Không re-audit sau merge | **NOT VERIFIED** |
| Production corpus shot granularity | Default path 80.776 vs lock 51.642 | **FAIL** |
| Baseline replay | Lock nội bộ đúng nhưng không đại diện merged input/default corpus | **FAIL** |
| Promotion before/after evidence | Không có config được promote | **NOT APPLICABLE; DEFAULTS UNCHANGED** |
| TRAKE gate | q16 manifest + translation giữ 4 event | **PASS cho static/current contract** |
| OCR completeness | 177.321/177.321, 873 video, 0 mapping error | **PASS artifact-only** |
| Manual rescue → upload_ready | Không chạy | **NOT VERIFIED** |
| Preflight environment failure | Không chạy live | **NOT VERIFIED** |
| 25/25 query_en | 25 row, 25 unique identity; q16 tuple đã sửa | **PASS file-level** |
| Pack dry-run current manifest | Không chạy | **NOT VERIFIED** |

## 20. Rehearsal

25-query machine-side rehearsal và timed human rehearsal **không chạy**. Human-only phần nhãn OCR cũng chưa hoàn tất. Không collapse 25 query thành 24 và không giả quyết định người.

## 21. Data/code protection audit

Writable allow-list của phase kết thúc chỉ gồm report này. Các scratch session được tạo có kiểm soát:

- external pytest basetemp dưới `%LOCALAPPDATA%\Temp`;
- hai debug export directory do full test tạo dưới integration `runs/`, đã inspect rồi xóa explicit từng file;
- junction tạm `frontend/node_modules` trỏ read-only về dependency tree gốc, đã tháo sau test;
- `frontend/dist` gồm 26 file build tạm, đã inspect rồi xóa explicit.

Ba cache TypeScript trong original `frontend/node_modules/.tmp` giữ nguyên SHA-256 trước/sau. Integration worktree sạch trước khi tạo report. Không sửa hoặc overwrite:

```text
runs/ocr/*
production corpus bytes
data/keyframes/*
map-keyframes bytes
historical baselines/ranked artifacts
sealed evidence
original runs/d1/manifest.jsonl
original runs/d1/queries.jsonl
```

Không phát hiện secret trong changed path. Historical artifacts overwritten: 0. Unexpected tracked changed paths trước report: 0.

## 22. Local commits

Không có production implementation commit trong phiên này. Một commit documentation-only chứa report này được tạo sau khi nội dung report hoàn tất; exact SHA được ghi trong final handoff vì commit không thể tự chứa SHA của chính nó.

Không push.

## 23. Open blockers

1. **Corpus authority:** chọn và seal đúng production corpus bytes; đảm bảo default path resolve đúng 51.642-shot lock hoặc dựng baseline/lock mới từ corpus 80.776-shot được chính thức chọn.
2. **Merged clean baseline:** chạy lại raw và production-order baseline từ clean merged HEAD, current q16/query-en bytes, persist đủ artifacts và hashes.
3. **Independent evaluation:** sửa contract/tool để cưỡng chế exact 7/7 và circularity thật; sau đó một reviewer mới, không thấy OCR/history, adjudicate cả 7 query từ sealed query + rendered sheets/index.
4. **Producer provenance:** ghi digest thật của source keyframe bytes và giữ các UNKNOWN còn lại thành blocker explicit, không gọi là GREEN.
5. **Gate replay:** verify raw + production 18/18 trên canonical default corpus và chạy scorer acceptance fail-closed trên đủ 7/7.

## 24. Exact next human action

```text
Chỉ định corpus nào là production authority (51.642-shot hay 80.776-shot) và yêu cầu Làn B phát hành một remediation mới gồm: current merged baseline/lock, persisted production-order output, keyframe digest đã seal, và label-gate exact 7/7 đã sửa. Sau đó giao bộ sealed sheets/query-only cho một reviewer mới độc lập để chấm đủ 7/7.
```

Sau khi các artifact mới được push, chạy lại cross-lane audit từ đầu. Không tiếp tục T3.2 trên `bc2b81d`.
