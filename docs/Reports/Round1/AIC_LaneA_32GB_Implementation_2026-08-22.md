# AIC Làn A 32 GB — Báo cáo triển khai ngày 2026-08-22

## 1. Final verdict

**LANE A IMPLEMENTED — WAITING FOR LANE B GATES**

Các hạng mục độc lập thuộc Làn A đã được triển khai, kiểm thử và self-review. Không còn finding mức BLOCKER/P0 trong diff Làn A. Chưa được tuyên bố `ROUND-2 REHEARSAL READY` vì thiếu artifact/benchmark Làn B và BTC/human chưa quyết định `n_events` chính thức cho q16 TRAKE.

## 2. Starting branch / HEAD

- Repository: `C:\Users\Admin\Code\AI Challenge`.
- Branch bắt đầu và hiện tại: `Cuong/aic-prelim-r1`.
- HEAD bắt đầu: `e9fb3d94c766691180479fe562c205ba6c641a34`.
- `origin/develop` tại thời điểm bắt đầu cũng trỏ tới `e9fb3d94c766691180479fe562c205ba6c641a34`.
- HEAD implementation trước commit báo cáo: `d7da85debad0d5100b8c55ff90563857925b56a3`.

## 3. Rollback point

Đã tạo local backup branch `backup/pre-lane-a-2026-08-22` tại đúng HEAD bắt đầu `e9fb3d94c766691180479fe562c205ba6c641a34`. Branch này không bị overwrite hoặc xóa.

## 4. Pre-existing dirty files

Hai tracked file đã dirty trước phiên và được giữ nguyên, không stage vào bất kỳ commit Làn A nào:

- `runs/d1/manifest.jsonl`
- `runs/d1/queries.jsonl`

Working tree cũng đã có nhiều artifact untracked thuộc `.claude/`, `.review/`, `docs/De_Thi/`, `docs/Reports/` và `runs/`. Chúng được coi là dữ liệu của user/historical evidence, không cleanup, không stage. Các output test mới nằm dưới `runs/lane_a_20260822/` và các thư mục `runs/ui_export*_20260822-*`; chúng cũng không được commit.

## 5. Local commits

Theo thứ tự thời gian:

1. `85d035c` — `feat(aic): generate manifest from btc query package`
2. `ea1e9c4` — `fix(aic): require matching resolved official manifest`
3. `c573297` — `feat(aic): translate english during btc package import`
4. `5092949` — `feat(aic): add fail-closed contest preflight`
5. `74cc08f` — `feat(aic): harden retrieval and mapped review backend`
6. `85a7c0b` — `feat(aic): add risk-first mapped review console`
7. `3747a54` — `test(aic): keep manifest containment gate hermetic`
8. `d7da85d` — `test(aic): prove mapped rescue submission e2e`

Tất cả là local commit; không push, không upload, không rewrite history.

## 6. Manifest generator

- Thêm `scripts/aic_make_manifest.py` và implementation dùng chung trong `backend/aic/query_manifest.py`.
- Sinh `data/eval/manifest_r1.jsonl` trực tiếp từ 25 file thật trong `docs/De_Thi/SOTUYEN1-bo-de-thi`; không dùng `runs/d1/*` làm authority.
- Xác minh 25 file, 24 nội dung unique; q8/q14 là một duplicate group.
- Query type lấy từ suffix filename, không đoán từ nội dung.
- Package identity deterministic SHA-256: `eb6c364e1292a988b4d77df13f052277abbaaffcbf10523bde51db5243c88069`.
- q16 TRAKE parse được 3 event có nhãn, nhưng manifest giữ `n_events: null`, trạng thái `unresolved`; không tự quyết ambiguity 3/4.
- Generator fail hard cho duplicate query ID, filename malformed, thư mục rỗng/không đọc được và input không hợp lệ. Source BTC được đọc-only; output đặt ở derived path.

## 7. Validator fail-closed

- Luồng official pack/validate bắt buộc phải có manifest được resolve và có package identity khớp.
- Query set phải bằng tuyệt đối; lỗi ghi rõ `missing`/`extra`.
- Query type phải khớp manifest.
- TRAKE thiếu/unresolved `n_events`, sai số frame, sai row width hoặc vi phạm temporal rule đều là ERROR.
- Manifest sai vòng như `runs/d1/manifest.jsonl` không thể tạo official green cho bộ đề Round 1 thật.
- Diagnostic legacy chỉ được phép khi caller chọn explicit non-official mode; frontend không trở thành authority và ZIP không bị sửa trực tiếp.

## 8. Manual frame injection

- Operator có thể nhập `video_id` cùng timestamp (seconds, `mm:ss`, `hh:mm:ss`), keyframe ordinal `n` hoặc `frame_idx`.
- Backend resolve và snap vào official mapped frame gần nhất, trả official image identity, timestamp, neighbor/filmstrip và snap delta.
- Với locator `frame_idx`, delta thời gian được nội suy/ngoại suy từ các cặp authoritative `(frame_idx, pts_time)` của corpus thay vì trả `null`.
- Bắt buộc preview rồi mới confirm; chỉ mapped identity hợp lệ được insert.
- Machine ranking giữ immutable; human selection có source/provenance riêng, append ledger, recompute collision, invalidate review và làm Q&A stale nếu rank 1 đổi.
- Frame được cứu tiếp tục đi qua Review → Freeze → reviewed SHA → Pack → Validator; không có đường bypass.

## 9. Token warning

- Warning dùng token count thật từ encoder và `max_content_tokens`, không dùng chiều dài ký tự.
- Regression trên 25 query Round 1 cho kết quả đúng finding đã xác minh: 17 query vượt budget và 8 query không vượt; q5 nằm trong nhóm được cảnh báo đúng.
- Mỗi arm trả metadata/warning về token budget và chiến lược chunking; long query không còn bị coi là an toàn chỉ vì API nhận đủ string.

## 10. Query chunking experiment support

- Thêm bốn profile: `baseline`, `all_mean`, `max_max_mean`, `mean_off_mean`.
- Profile có thể chọn qua API/benchmark CLI để Làn B đo cùng một implementation.
- `baseline` vẫn là cấu hình production cũ: arm1 `off`, arm2 `off`, arm3 `mean`.
- Không sửa `DEFAULT_ARMS`, không promote profile từ anecdote hoặc fake GT.

## 11. TRAKE language/metadata wiring

- Arm tiếng Anh dùng `events_en` hoặc translation path; không âm thầm gửi tiếng Việt vào EN tower.
- Arm tiếng Việt giữ lexical text tiếng Việt.
- Media/vector text, lexical text, prior và fusion metadata được truyền xuyên suốt kết quả/provenance.
- Prior/fusion mới chỉ là opt-in NON-STANDARD, không đổi production default.
- Nếu EN arm cần event English nhưng không có `events_en` và không bật NMT, request fail rõ thay vì silent arm failure.

## 12. Auto query_en

- `scripts/aic_import_btc_package.py` giữ nguyên UTF-8 tiếng Việt và hỗ trợ `--translate` qua translator hiện có.
- Import sinh `query_en`; TRAKE sinh cả `events_en` theo từng event.
- Translation failure làm import fail closed, không tạo EN rỗng rồi vẫn chạy arm tiếng Anh.
- E2E dùng fake translator deterministic để kiểm flow. Không chạy model VinAI/NLLB thật trên toàn bộ 25 query vì không có model artifact/runtime đã được phê duyệt và nhiệm vụ cấm workload nặng không cần thiết.

## 13. Duplicate handling

- Duplicate dựa trên SHA-256 của text sau normalize whitespace.
- Round 1 phát hiện đúng q8/q14.
- UI hiển thị badge và cho operator explicit copy/reuse từ query đã review.
- Target nhận snapshot độc lập và ledger event `duplicate_review_copy`; không có shared mutable state hoặc implicit linking.

## 14. Risk-based review

- Review console sắp xếp risk-first theo các tín hiệu TRAKE, tokenizer truncation, text/OCR intent, chưa review và các gate liên quan.
- UI hiển thị lý do risk và hỗ trợ budget thời gian review.
- Đây là ordering hỗ trợ operator; không tự approve, không thay đổi machine ranking và không bỏ qua gate.

## 15. Contest preflight

- Thêm `scripts/aic_preflight.py`, output chuẩn `CHECK | STATUS | DETAIL`, critical RED trả exit code khác 0.
- Isolated green fixture kiểm query source, manifest/package identity, query EN, corpus/config và pack smoke.
- Đã chủ động bẻ năm trường hợp: query path, manifest path, manifest package identity, `query_en`, corpus config; tất cả đều RED/non-zero.
- Preflight trên trạng thái Round 1 hiện tại trả đúng:

  ```text
  CHECK | STATUS | DETAIL
  BTC query source | GREEN | configured directory contains query-*.txt
  official manifest | RED | query-p1-16-trake: TRAKE n_events policy is unresolved
  EXIT_CODE=1
  ```

Đây là fail-closed đúng thiết kế, không phải test failure và không được đổi thành green trước khi BTC/human resolve q16.

## 16. OCR integration

**WAITING_FOR_LANE_B**

Không tìm thấy OCR official-keyframe artifact đúng interface. `data/eval/ocr_ground_truth.jsonl` hiện có là artifact khác và không được giả làm production OCR index. Không chạy full OCR 873 video, không thêm OCR route giả, không báo OCR-enabled green. Khi Làn B giao artifact, cần kiểm schema, official `(video_id, n/frame identity)`, confidence/boxes/metadata rồi mới nối vào BM25/evidence channel và benchmark.

## 17. Within-video localization

- Thêm endpoint `/api/aic/search-in-video`, bound vào workspace/query identity và từ chối search text không thuộc query đó.
- Candidate set là **toàn bộ official mapped keyframe của selected video**, không lọc từ global top-100.
- Kết quả gồm official image identity, `n`, `frame_idx`, timestamp, semantic/local score, local rank và provenance.
- UI `Open/Search this video` có timeline, sort score/time, neighbor context, raw-video context link và explicit choose.
- Human choice có source `within_video_search`, giữ Machine immutable, append ledger, invalidate review/collision và Q&A stale đúng invariant.
- E2E dùng corpus hơn 100 row, chứng minh target vắng global top-100 nhưng vẫn tìm được trong full-video timeline và tạo pack `upload_ready`.

## 18. Production defaults promoted

**NOT PROMOTED — WAITING_FOR_LANE_B**

| Hạng mục | Old | New production default | Benchmark artifact | Metrics / lý do |
|---|---|---|---|---|
| `DEFAULT_ARMS` chunking | arm1 `off`, arm2 `off`, arm3 `mean` | Không đổi | Thiếu `benchmark_r1.jsonl`, raw arms, `REPORT.md` | Chỉ expose profile thí nghiệm |
| Corpus so400m | `data/aic_corpus_so400m_reshot` cho arm2/arm3 | Không đổi | Thiếu parity corpus + metadata + benchmark | Không overwrite corpus gốc |
| Cap slot/video | Không áp cap | Không áp cap (`None`) | Thiếu benchmark video/moment recall | Chỉ là opt-in NON-STANDARD; official pack bị chặn |
| OCR evidence | Không có | Không có | Thiếu OCR artifact | Hiển thị unavailable/waiting, không fake green |

Không có benchmark Làn B nào được dùng để justify default change vì chưa có artifact hợp lệ.

## 19. Submission compatibility

Các path mới vẫn giữ mapped-only, official manifest, provenance, Machine/Suggested/Approved separation, collision, Q&A stale, TRAKE cardinality, Review, Freeze, reviewed SHA, pack và validator. Manual injection và within-video đều đã đi qua pack/validate thật trong fixture; output hợp lệ có `upload_ready: true`. Advanced cap/fusion bị ghi NON-STANDARD và không thể vào official pack. Không upload lên BTC.

## 20. Automated tests

Release gates đã chạy sau toàn bộ fix:

- `.venv\Scripts\python.exe -m ruff check backend scripts tests` → **PASS**.
- `.venv\Scripts\python.exe -m pytest -q tests --basetemp runs/lane_a_20260822/release_pytest_20260822_1320` → **1220 passed, 1 skipped, 395 subtests passed, 1 warning, 170.30s**. Warning duy nhất: optional `faster-whisper` chưa cài trong `pipelines/run_asr.py`.
- `.venv\Scripts\python.exe -m pytest -q tests/test_aic_tokenizer_round1.py tests/test_aic_preflight.py tests/test_aic_import_btc_package.py --basetemp runs/lane_a_20260822/targeted_pytest_20260822_1245` → **16 passed, 12.92s**.
- `.venv\Scripts\python.exe -m pytest -q tests/test_aic_workspace.py::test_normal_kis_import_translation_to_upload_ready_pack tests/test_aic_workspace.py::test_manual_mapped_rescue_reaches_valid_upload_ready_pack tests/test_aic_workspace.py::test_within_video_rescue_reaches_valid_upload_ready_pack tests/test_aic_workspace.py::test_qa_rank1_timeline_change_requires_reconfirm_before_pack --basetemp runs/lane_a_20260822/e2e_release_20260822_1315` → **4 passed, 11.58s**.
- Trong `frontend/`: `npm test` → **166/166 tests PASS, 35/35 suites PASS**.
- Trong `frontend/`: `npm run lint` → **PASS**.
- Trong `frontend/`: `npm run build` → **PASS**; chỉ có warning CommonJS từ `dashjs` và warning chunk lớn, không có build/type error.
- `git diff --check` trên diff Làn A → **PASS**.

Format check bổ sung `prettier --check src/aic` chưa green do 19 file pre-existing không đúng Prettier: `collision.test.ts`, `collisionRoles.test.ts`, `exportGate.test.ts`, `framePick.test.ts`, `packFile.test.ts`, `queryGates.test.ts`, `rankingStorage.test.ts`, `reviewedStore.test.ts`, `AicOperatorApp.tsx`, `ConsoleBits.tsx`, `console.css`, `exportGate.ts`, `packFile.ts`, `queryGates.ts`, `rankingStorage.ts`, `reviewedStore.ts`, `CollisionScreen.tsx`, `LedgerScreen.tsx`, `SubmissionScreen.tsx`. Không file nào do Làn A sửa trong danh sách này; không thực hiện bulk format ngoài scope.

## 21. E2E scenarios

| Scenario | Kết quả | Bằng chứng chính |
|---|---|---|
| 1. Normal KIS | PASS | Import + generated EN → Search → Lock → Review → Freeze → Pack → cả hai validator → `upload_ready: true` |
| 2. Manual frame rescue | PASS | Target nằm ngoài global top-100 → timestamp preview/snap → mapped insert → review/freeze/pack/validate |
| 3. Within-video rescue | PASS | Full official timeline của video tìm được target ngoài top-100 → choose → `upload_ready: true` |
| 4. Q&A stale | PASS | Đổi rank 1 qua timeline làm answer stale; pack trả 409 tới khi reconfirm answer và review |
| 5. TRAKE | PASS trên fixture resolved | `test_trake_round_trip_produces_a_trake_csv`, language route và exact cardinality pass; sai cardinality fail. q16 thật vẫn bị official gate chặn |
| 6. Duplicate | PASS | q8/q14 thật được audit duplicate; badge/copy test tạo snapshot độc lập và ledger `duplicate_review_copy` |
| 7. Preflight | PASS | Isolated green fixture pass; năm deliberate break và trạng thái q16 thật đều RED/non-zero |

## 22. Self-review findings

Release review độc lập đã kiểm manifest, query EN, tokenizer, manual injection, within-video, OCR absence, duplicate state, preflight và submission chain. Findings trong quá trình review:

- `frame_idx` preview ban đầu không có snap delta vì `CorpusRow` không lưu FPS.
- Test containment của manifest phụ thuộc vị trí temp directory của pytest.
- Fixture within-video ban đầu chỉ có 60 row nên target vẫn lọt global top-100, chưa chứng minh acceptance thật.
- Fixture normal KIS dùng corpus quá nhỏ, sinh frame nội suy nên pack không `upload_ready`.
- Experimental cap cần được chứng minh không trở thành default/official path.

Sau khi fix và chạy lại full release gates: **0 BLOCKER, 0 P0**. Các giới hạn Làn B/q16 được phân loại dependency gate, không phải false-green.

## 23. Fixes after self-review

- Nội suy/ngoại suy timestamp từ authoritative mapping để tính delta cho `frame_idx` locator.
- Monkeypatch hẹp `REPO_ROOT` trong containment test để test hermetic.
- Mở rộng within-video fixture lên hơn 100 row và assert target vắng global result trước khi rescue.
- Dùng mapped corpus đủ số official row cho normal KIS E2E, rồi assert cả validator và `upload_ready`.
- Giữ cap mặc định `None`, ghi NON-STANDARD vào provenance và chặn official pack.
- Sửa trailing whitespace trong implementation contract; `git diff --check` green.

## 24. Known issues

- q16 TRAKE chưa có quyết định chính thức 3 hay 4 event; đây là blocker đúng chủ đích cho official preflight/pack.
- Chưa chạy translation model thật cho toàn bộ 25 query; chỉ code path và deterministic test được xác minh. Cần runtime/model được phê duyệt trước contest rehearsal.
- 19 file frontend pre-existing chưa đạt `prettier --check`; lint, type/build và toàn bộ frontend test vẫn green.
- Optional `faster-whisper` không cài, tạo một warning trong full pytest; không thuộc Làn A và không ảnh hưởng test result.
- Build có warning `dashjs` CommonJS và chunk lớn; không có lỗi build.
- Chưa có số đo để đánh giá/promote chunk profile, parity corpus, cap/video hoặc OCR.

## 25. Waiting for Làn B

Các artifact bắt buộc hiện chưa tồn tại:

- `data/eval/benchmark_r1.jsonl`
- `data/eval/silver_r1.jsonl`
- `runs/bench_<ts>/arm1_raw.jsonl`
- `runs/bench_<ts>/arm2_raw.jsonl`
- `runs/bench_<ts>/arm3_raw.jsonl`
- `runs/bench_<ts>/REPORT.md`
- parity corpus mới cùng metadata/shot ratio/provenance
- OCR official-keyframe artifact đúng schema

Handoff phải kèm producer commit SHA, config, timestamp và completion state. Làn A sẽ verify package/query identity và code revision trước khi so metrics; không so silently giữa hai revision. Chỉ sau gate Video + Moment không regression mới xem xét promote chunking/corpus/cap/OCR.

## 26. Waiting for human/BTC

BTC/human cần quyết định q16 `n_events`: opening context sentence có được tính là event hay không. Parser quan sát được 3 nhãn event nhưng không được dùng con số đó làm official policy. Sau khi có quyết định, cập nhật derived manifest qua generator/input policy, chạy lại preflight, TRAKE E2E, full validator và pack rehearsal. Không sửa file đề gốc.

## 27. Rollback instructions

Rollback point an toàn là `backup/pre-lane-a-2026-08-22` (`e9fb3d94...`). Không dùng `reset --hard`, `clean`, stash hoặc history rewrite vì working tree có dữ liệu user.

Hai cách an toàn:

1. Tạo một worktree/branch mới từ backup point để đối chiếu hoặc vận hành bản cũ, giữ nguyên branch hiện tại.
2. Nếu cần bỏ Làn A trên branch hiện tại, trước hết record/backup dirty state rồi `git revert` từng commit Làn A theo thứ tự mới nhất → cũ nhất; inspect diff và test trước khi commit/push. Không revert các commit ngoài danh sách ở mục 5.

## 28. Full Access audit trail

- Files production/test **created**: `backend/aic/query_manifest.py`, `data/eval/manifest_r1.jsonl`, implementation contract, bốn frontend helper/test mới cho mapped rescue/risk, `scripts/aic_make_manifest.py`, `scripts/aic_preflight.py`, ba Python test module mới (`test_aic_make_manifest.py`, `test_aic_preflight.py`, `test_aic_tokenizer_round1.py`) và report này.
- Files production/test **modified**: 6 backend API/workspace/service file, 14 frontend AIC source/test file, 5 script validator/import/pack/bench file và 6 Python test file; tổng diff implementation trước report là 43 file, 4.827 insertion và 390 deletion.
- Local commits: 8 implementation/test commit ở mục 5, cộng commit báo cáo sau khi file này được kiểm tra.
- External paths read: attachment user cung cấp dưới `C:\Users\Admin\.codex\attachments\...\pasted-text.txt`; memory guidance dưới `C:\Users\Admin\.codex\memories\`; audit metadata của npm/pytest temp nêu dưới đây.
- External paths written: **không phải NONE**. Một lệnh `npm run build` chạy nhầm từ repo root lúc đầu đã tạo `C:\Users\Admin\AppData\Local\npm-cache\_logs\2026-08-22T10_24_30_067Z-debug-0.log`. Một số targeted pytest trước khi pin `--basetemp` đã tạo `C:\Users\Admin\AppData\Local\Temp\pytest-of-Admin\pytest-180`, `pytest-181`, `pytest-182` và link/junction `pytest-current` do pytest quản lý. Không xóa/che giấu các path này; các lượt sau đã pin TEMP/npm cache vào repo.
- Packages installed: **0**.
- Network resources used: **NONE**; không browse, không gọi third-party API, không upload local data.
- Destructive commands: **0**.
- Push/upload: **NONE**.
- System/global setting changes: **NONE**.
- Immutable paths changed: **NONE**. `docs/De_Thi/SOTUYEN1-bo-de-thi`, historical submissions/evidence, original keyframes/maps/corpora/indexes không bị sửa.
- Production defaults changed: **NONE**.
- Benchmark evidence dùng để đổi default: **NONE**.

## 29. Next step

1. BTC/human chốt q16 `n_events`, regenerate/verify manifest rồi chạy preflight tới GREEN.
2. Làn B giao benchmark, silver labels, ba raw arm, report, parity corpus và OCR artifact cùng provenance/producer SHA.
3. Làn A verify identity/revision, chạy promotion gates và chỉ đổi default có metric Video + Moment chứng minh không regression.
4. Chạy translation thật trong repo environment được phê duyệt, full regression, preflight, Round-2 rehearsal dry-run và independent ZIP inspection trước khi user tự upload.
