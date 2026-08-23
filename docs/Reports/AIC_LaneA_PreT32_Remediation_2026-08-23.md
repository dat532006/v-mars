# AIC Làn A 32 GB — Báo cáo remediation pre-T3.2 ngày 2026-08-23

## 1. Verdict

**LANE A REMEDIATION COMPLETE — WAITING FOR LANE B GATES**

Toàn bộ gate P0 và P1 do Làn A sở hữu đã được sửa hoặc khóa bằng contract/test.
OCR chưa được nối vào production search, không có OCR arm/routing/fusion/default
mới. Trạng thái chưa phải sẵn sàng pre-T3.2 toàn cục vì handoff Làn B còn thiếu
corpus/baseline sạch, nhãn 7/18 độc lập, A2 và producer provenance. Human đã
resolve q16 TRAKE ngày 2026-08-23: bối cảnh mở đầu là event thứ nhất, nên
`n_events=4`. Translation artifact đã được align theo chỉ đạo follow-up: bốn
`events_vi/events_en`, context ở vị trí đầu; live preflight đã GREEN query EN.

## 2. Git state

- Source base được pin: `8816f006d6402cd5c8056793a0c67a0b58d1b973`.
- Merge reference chỉ dùng để audit Làn B: `85c2d208fe1fb720af6ea803131a72c647625e7b`.
- Remediation branch: `local/lane-a-pre-t32-remediation`.
- Worktree: `C:\Users\Admin\Code\AI Challenge-lane-a-pre-t32-remediation`.
- Final implementation HEAD trước commit report: `d535459`.
- Commit `b0260df` chứa bản report ban đầu. Follow-up q16 do human quyết định và
  bản report cập nhật nằm ở HEAD cuối; object ID chính xác được ghi trong final
  session response vì một Git commit không thể tự chứa object ID của chính nó.
- Dirty status trước bản report đầu tiên: sạch; `b0260df` chỉ thêm report.
  Commit `698f4ff` mã hóa policy q16 vào đúng 11 file manifest/intake/preflight,
  regression và report. Follow-up hiện tại align đúng q16 translation record và
  importer tái sinh; final object ID nằm trong session response.
- Original dirty worktree `C:\Users\Admin\Code\AI Challenge` không bị sửa;
  `runs/d1/manifest.jsonl` và `runs/d1/queries.jsonl` vẫn dirty như trước.

Local implementation commits, theo thứ tự:

1. `abf4dc6` — `fix(aic): make frame-context keyframe checks hermetic`
2. `a8d4084` — `test(aic): lock canonical mapped-frame identity`
3. `fe50b71` — `fix(aic): unify text-bearing query gate contract`
4. `3e8e619` — `feat(aic): add deterministic ranked lexical search`
5. `796b3f7` — `docs(aic): lock pre-T3.2 candidate pool semantics`
6. `f4cd838` — `feat(aic): bind future OCR provenance to machine snapshots`
7. `af8f4cb` — `test(aic): add T2.4 regression invariants`
8. `b367aff` — `fix(aic): preserve unresolved TRAKE manifest semantics`
9. `d535459` — `test(aic): harden official preflight upload-ready smoke`
10. `b0260df` — `docs(aic): record pre-T3.2 remediation verdict`
11. `698f4ff` — `fix(aic): resolve q16 context event cardinality`

Follow-up hiện tại chỉ align q16 translation với policy đã duyệt, khóa
reproducibility trong importer/tests và cập nhật report; final commit được ghi
ở session response.

Không push, không mở PR, không merge và không rewrite history trong phiên này.

## 3. Finding disposition

| Finding | Before | Change | Tests | After |
|---|---|---|---|---|
| LA-C01 | Candidate seam chỉ nhận visual survivors, không biểu diễn supplemental-only candidate. | Thêm channel-neutral union của các `CorpusRow` đã resolve; visual giữ thứ tự, supplemental-only append, bound tường minh. | `test_aic_candidate_pool.py` | PASS |
| LA-C02 | Chưa có contract chắc chắn cho OCR `(video_id,n)` → mapped `frame_idx`; duplicate frame dễ bị hiểu sai. | Thêm `AuthoritativeFrameResolver`; duplicate primary identity fail closed, hai `n` khác nhau cùng final frame là hợp lệ. | `test_aic_frame_identity.py` | PASS |
| LA-C03 | BM25 không có public ranked top-K deterministic contract. | Thêm normalization version, `LexicalHit`, `BM25Index.search(top_k=...)`, tie-break `(-score, doc_id)` và smoke 177.321 docs. | `test_aic_lexical_ranked.py`, `aic_lexical_smoke.py` | PASS |
| LA-C04 | Backend benchmark và frontend risk order dùng hai định nghĩa text-bearing khác nhau. | Một JSON contract canonical sinh consumer Python/TypeScript; exact IDs q3,q4,q9,q12,q15,q17,q23. | `test_aic_ocr_gate.py`, `riskOrder.test.ts`, generator `--check` | PASS |
| LA-C05 | Result/snapshot/review chưa bind OCR provenance và có thể bị client sửa. | Thêm versioned run/result provenance, optional snapshot payload, immutable machine fingerprint và lock rejection; non-OCR snapshot giữ nguyên bytes. | `test_aic_ocr_provenance.py`, `test_aic_workspace.py`, `reviewFrame.test.ts` | PASS |
| LA-C06 | Chưa khóa dedupe, score, bound và missing/corrupt fallback. | Chọn Option B và ghi contract: resolve → union/dedupe → visual score → benchmark-selected contribution → slot fill; không chọn weight ở pre-T3.2. | `test_aic_candidate_pool.py`, design contract | PASS |
| LA-P101 | Frame-context negative test phụ thuộc keyframe filesystem của máy. | Test ba trạng thái root absent, root present/target absent, target present bằng temp root. | Targeted service/API suite | PASS |
| LA-P102 | `keyframes_dir_present` dùng constant import-time, lệch dynamic URL root. | Dùng `keyframes_root().is_dir()` cùng authority với URL helper. | Targeted service/API suite | PASS |
| LA-P103 | Thiếu no-silent-truncation, manifest/pack correspondence và all-production-corpus shot granularity. | Thêm ba invariant; production corpus allow-list không chứa parity; canonical pack replay kiểm manifest members. | `test_aic_regression_invariants.py`, `test_aic_preflight.py` | PASS |
| LA-P104 | Preflight smoke chỉ tự ghi ZIP, chưa chứng minh final `upload_ready`. | Gọi canonical CLI packer trong temp dir; kiểm verdict, manifest SHA, provenance, reviewed SHA và ZIP members; thêm đủ RED fixtures. | `test_aic_preflight.py` | PASS |
| LA-P105 | Importer suy observed event count thành official `n_events`. | Importer không tự suy từ E labels. Sau quyết định human ngày 2026-08-23, generator ghi tường minh `context_is_event=true`, `n_events=4`; official intake chỉ áp dụng khi source SHA khớp. | Import/manifest/preflight suites | PASS |
| LA-P201 | Manual/within-video display metadata vẫn có phần do client mang lên. | Không mở rộng P2: server hiện vẫn revalidate official mapped identity và machine immutability; rehydrate toàn bộ display metadata cần một scope riêng. | Existing mapped rescue/within-video E2E | NOT_APPLICABLE — P2 deferred |
| LA-P202 | TRAKE/within-video mới có plumbing và fixture evidence. | Chạy lại fixture E2E, giữ claim đúng giới hạn; không suy thành real retrieval correctness. | TRAKE round trip và within-video E2E | BLOCKED_EXTERNAL — cần real gate |

## 4. Architecture/contracts changed

- **Identity:** OCR source/index key được khóa ở `(video_id,n)`. Resolver lấy
  `frame_idx` trực tiếp từ canonical corpus row; candidate/export identity cuối
  là `(video_id,frame_idx)`. Duplicate `(video_id,n)` là lỗi; duplicate final
  frame giữa nhiều `n` được dedupe ở union boundary.
- **Gating:** `backend/aic/contracts/ocr_text_gate_v1.json` là source duy nhất.
  Contract có 7 enabled và 18 disabled query; q13 là false. Các false-positive
  kiểu `ghi hình`, `nghiêm trọng`, `giáo viên` đã có regression.
- **Ranked lexical API:** OCR-oriented normalization lower/NFD/accent-fold có
  version; metadata tokenizer cũ không đổi. Ranked BM25 chỉ trả positive hits,
  bounded top-K, deterministic tie-break; empty/OOV trả rỗng.
- **Candidate semantics:** Option B được khóa nhưng chưa nối runtime: supplemental
  top-K keyed `(video,n)` → authoritative resolver → union/dedupe → compute visual
  score cho union rows → contribution do benchmark chọn → existing slot fill.
- **Score/dedupe/bound:** OCR score normalization dự kiến `[0,1]`; chưa chọn
  weight. Dedupe final `(video_id,frame_idx)`; visual order không đổi và
  supplemental-only append; `max_candidates` bắt buộc.
- **Provenance:** future run có thể mang `ocr_enabled`, gate/config, detector,
  artifact SHA/schema/completeness và score config. Mỗi result có thể mang OCR
  score/contribution/text/conf/box count. Gate-off không được claim artifact,
  scoring hay result evidence.
- **Snapshot/review:** provenance chỉ vào snapshot khi caller opt in; nếu absent,
  legacy snapshot payload và ID giữ nguyên. OCR evidence được copy vào immutable
  machine record và lock so với server-stored result; tamper trả 422. Snapshot
  thay đổi làm Q&A/review stale theo model hiện có.
- **Fallback:** gate off không cần artifact, không warning và giữ exact baseline.
  Future gate on + artifact missing/corrupt phải degraded với warning tường minh,
  không được silent fallback. Việc degraded OCR có chặn official preflight hay
  không vẫn là cross-lane release decision.
- **q16 TRAKE:** immutable BTC file vẫn giữ nguyên. Manifest tái sinh bằng
  `--resolve-n-events query-p1-16-trake=4 --context-is-event
  query-p1-16-trake`; official intake prepend context vào ba event có nhãn chỉ
  khi source SHA khớp. Preflight yêu cầu `events_en` có đúng bốn phần tử.

Không có module nào đọc `runs/ocr/ocr_keyframes.jsonl` trong production service,
không có OCR candidate generation, OCR arm, OCR fusion/routing hay default mới.

## 5. Files changed

- Identity/candidate primitives:
  `backend/aic/frame_identity.py`, `backend/aic/candidate_pool.py` cùng
  `tests/test_aic_frame_identity.py`, `tests/test_aic_candidate_pool.py` khóa
  resolution, duplicate và union semantics bằng fixture tổng hợp.
- Gate contract:
  `backend/aic/contracts/ocr_text_gate_v1.json`, `backend/aic/ocr_gate.py`,
  `scripts/aic_generate_ocr_gate_contract.py`,
  `frontend/src/aic/ocrGateContract.generated.ts`,
  `frontend/src/aic/ocrGate.ts`; benchmark và risk order chỉ chuyển sang dùng
  chung contract.
- Lexical primitive:
  `backend/aic/lexical.py`, `scripts/aic_lexical_smoke.py`,
  `tests/test_aic_lexical_ranked.py`; không có search route nào gọi OCR index.
- Provenance/snapshot/review schema:
  `backend/aic/ocr_provenance.py`, `backend/aic/snapshot.py`,
  `backend/api/aic_models.py`, `backend/api/aic_workspace_routes.py`,
  `frontend/src/aic/types.ts`, `frontend/src/aic/reviewFrame.ts` và test liên quan.
- Hermetic/default invariants:
  `backend/aic/service.py`, `backend/aic/corpus.py`,
  `tests/test_aic_service_api.py`, `tests/test_aic_regression_invariants.py`.
  Search logic/default values không đổi; service chỉ dùng dynamic keyframe root
  và khai báo allow-list corpus production cho validation.
- Manifest/preflight:
  `backend/aic/query_manifest.py`, `backend/aic/query_intake.py`,
  `data/eval/manifest_r1.jsonl`, `scripts/aic_make_manifest.py`,
  `scripts/aic_import_btc_package.py`, `scripts/aic_preflight.py`,
  `scripts/validate_submission.py` và các test suite tương ứng. Canonical
  packer được tái sử dụng, không có pack implementation thứ hai.
- q16 translation follow-up:
  `data/eval/queries_p1_vi2en_vinai.jsonl` chỉ đổi record q16; context được
  prepend vào `events_vi/events_en`, nhãn source E1–E3 giữ nguyên.
  `scripts/aic_import_btc_package.py` nhận cùng explicit flags để regeneration
  không làm mất quyết định.
- Contract documentation:
  `docs/Design/AIC_PRE_T32_CANDIDATE_CONTRACT.md` ghi decision chưa được phép
  biến thành production integration.

Không có corpus/index/OCR artifact Làn B trong delta. Gói BTC gốc không bị sửa;
query translation chỉ thay đúng record q16 theo chỉ đạo follow-up.

## 6. Test matrix

| Hạng mục | Lệnh/phạm vi | Kết quả thực tế |
|---|---|---|
| Backend full | `pytest -q -p no:cacheprovider --basetemp <external>` | 1.262 passed; 0 failed; 5 skipped; 404 subtests passed; 1 environment warning; 74,34 s |
| Frontend tests | `npm test` | 168 passed; 0 failed; 0 skipped |
| Python lint | `ruff check backend scripts tests pipelines` | Exit 0, all checks passed |
| Python format | `ruff format --check backend scripts tests pipelines` | Exit 0, 239 files formatted |
| Frontend lint | `npm run lint` | Exit 0 |
| Typecheck | `npx tsc -b --force` | Exit 0 |
| Production build | `npm run build` | Exit 0; Vite emitted existing CommonJS/chunk-size warnings |
| E2E trọng yếu | normal KIS, manual mapped rescue, within-video rescue, Q&A stale/reconfirm, resolved TRAKE fixture, duplicate review reuse, preflight green | 7 passed; 0 failed |
| Preflight fixture matrix | `tests/test_aic_preflight.py` | 14 passed; 0 failed |
| q16 follow-up targeted | manifest/intake/preflight/validator/workspace | 166 passed; 0 failed; 2 skipped do clean worktree không chứa local BTC directory |
| q16 translation targeted | importer + manifest + intake + preflight + validator | 83 passed; 0 failed; 2 skipped do clean worktree không chứa local BTC directory |
| Live Round 1 preflight | canonical manifest + immutable query package + aligned translation | Source/manifest/count/query EN/corpus GREEN; còn RED duy nhất ở invocation này vì configured keyframe root không tồn tại |
| Diff hygiene | `git diff --check 8816f006...HEAD` | Exit 0 |
| Gate generator | `aic_generate_ocr_gate_contract.py --check` | Exit 0, generated contract current |

Hai probe ngoài canonical gate được chạy và không dùng để sửa unrelated files:

- `ruff check .` báo 38 lỗi trong historical `runs/*`; canonical scope được
  task quy định (`backend scripts pipelines tests`) xanh hoàn toàn.
- Whole-frontend `npm run format:check` báo 74 file pre-existing chưa theo
  Prettier; ba frontend file đổi trong remediation đã được kiểm riêng và match.

## 7. Baseline preservation

- **OCR not integrated:** grep trên `service.py`, `retrieval.py`, `aic_routes.py`
  và `aic_search.py` không có OCR artifact/index/gate/evidence call path.
- **Production defaults unchanged:** base và HEAD cùng:
  `DEFAULT_SO400M_CORPUS_DIR = data/aic_corpus_so400m_reshot`; `DEFAULT_ARMS`
  vẫn là arm1 `off`, arm2 `off`, arm3 `mean`; mọi density plan `[1,1,1,1,1]`.
  Không đổi RRF, retrieval order, corpus default hay slot/video cap.
- **Baseline ranking unchanged:** cùng deterministic 60-row corpus, cùng stub
  encoder, cùng input VI/EN, `k=3`, `top=10`, cap `None`, OCR absent được chạy
  độc lập trên base `8816f006...` và remediation HEAD. Hai canonical ranking
  đều có SHA-256
  `bee17aa54775e49235529327dceb198de2b550c7304d69d4c8454850a915a423`
  và cùng thứ tự 10 frame.
- Legacy non-OCR snapshot fixture giữ exact ID
  `8c39377563bd-583549ac2871bbf0e67c`.
- Gate-off candidate fixture cho deterministic serialized bytes giống baseline.
- Hai corpus production đang có trên original workspace đều đạt contract:
  CLIP 177.321 rows/80.760 shots, ratio 0,455445; so400m reshot 177.321
  rows/80.776 shots, ratio 0,455535. Experimental parity không được dùng làm
  production truth.

## 8. External blockers

- OCR payload integrity tự thân đạt: 873/873 video, 177.321/177.321 rows,
  0 errors; source identity unique `(video_id,n)` và map mismatch 0. Hash sau
  remediation vẫn là
  `afee009ca0b5c8014a1942025eda52101ab5e5bb88d1850285cbc836f92e0b24`;
  OCR manifest hash vẫn là
  `1a17c56a52d2a9ddb0def717aeb4eff7dbaaec2685f1d77d03b2978e751f93e8`.
- Làn B chưa khóa canonical corpus bytes/version và clean reproducible baseline;
  historical arm sweep RUNs mang `git_dirty=true`, còn thiếu exact production
  route ordering/provenance lock.
- `data/aic_corpus_so400m_parity/meta.json` không có trong current handoff
  workspace. Không được suy production readiness từ report về một path vắng.
- Independent OCR-gate labels chưa đủ 7/7 text-bearing và 18/18 controls;
  q4 còn circular, q3 LOW chưa usable, q9/q15/q17/q23 chưa có expected moment.
- A2 chưa được resolve/formally amend: `CAPE SHARK` có hit, phrase
  `Trao kinh phí hỗ trợ` không có exact hit trong full artifact.
- Producer code/config/model/input provenance của OCR run chưa đủ để reproduce.
- q16 policy và translation cardinality đã resolve: context + E1–E3 = 4 events;
  live query EN gate GREEN. Invocation preflight hiện còn cần một keyframe root
  hợp lệ để chạy pack smoke.
- LA-P202 chỉ có fixture evidence; chưa có real TRAKE/within-video correctness
  gate đủ để mở rộng claim.

Các artifact Làn B read-only giữ nguyên SHA, bao gồm benchmark
`045b1ae255087dc78422199f367bd577e08c00fa5eeb27dc0e89807b0ff52c92`,
silver `9c757ed9c604c33b5e55967ad570cb11d5ee75e30f34ed413d7af64fa2659fc2`
và query translation
`20eee212d55df3d968030eb17fcffa724051093dedbd452fe687062d0170245f`
sau đúng q16 alignment được user chỉ đạo; 24 record còn lại giữ nguyên.

## 9. Exit gate

| Exit item | Verdict | Evidence |
|---|---|---|
| Frame-context tests hermetic trên root absent/present | PASS | Ba controlled filesystem states; dynamic root/URL cùng authority |
| Canonical OCR identity contract + duplicate-frame fixture | PASS | Resolver tests, duplicate primary fail closed, shared final frame allowed |
| Exact 7/18 gating contract | PASS | Canonical JSON, Python/TS consumers, generator check |
| Ranked BM25/candidate-limit contract | PASS | Deterministic tests và 177.321-doc performance smoke |
| Candidate union/rerank decision documented | PASS | Option B contract và synthetic supplemental-only candidate |
| Score/dedupe/fallback contract documented | PASS | Bound/dedupe/gate-off/degraded semantics có test/doc |
| OCR provenance bound vào result/snapshot/review contract | PASS | Snapshot variation, gate-off refusal, machine-lock tamper, stale Q&A tests |
| B handoff: corpus + clean baseline + independent labels + A2 resolved | BLOCKED_EXTERNAL | Corpus/baseline/labels/A2/provenance còn mở |
| Full regression matrix green | PASS | 1.262 backend + 404 subtests; 168 frontend; lint/typecheck/build; 7 E2E |
| Production defaults unchanged | PASS | Base/HEAD default dump và ranking SHA comparison giống nhau |

Không còn Làn A-owned P0/P1 fail. Exit gate toàn cục chưa thể đạt vì mục Làn B
đang `BLOCKED_EXTERNAL`; do đó verdict giữ đúng ở mức chờ Làn B gates.

## 10. Exact handoff

- Branch: `local/lane-a-pre-t32-remediation`.
- q16 policy HEAD: `698f4ff`. Follow-up hiện tại align translation/importer,
  regression và report; final session response ghi object ID cuối.
- Contract bắt buộc cho một phiên T3.2 riêng sau này:
  `(video_id,n)` là OCR key; resolve canonical `frame_idx`; union Option B;
  dedupe final identity; explicit bound; benchmark chọn score contribution;
  provenance đầy đủ vào snapshot/machine; gate off không claim evidence; gate on
  missing/corrupt phải degraded có warning.
- File dự kiến có thể chạm ở phiên riêng sau khi cross-lane gates được review:
  một OCR loader/index module mới, `backend/aic/service.py`, retrieval/fusion
  seam, API result wiring và tests. Không tiếp tục implementation trên branch này.
- File tuyệt đối không chạm/không regenerate thêm:
  `runs/ocr/*`, benchmark/silver/query translation sau q16 alignment,
  `runs/arm_sweep/*`, `runs/reshot_parity/*`, `runs/bench_r1_baseline/*`,
  map/keyframes/corpus bytes, original BTC query package, historical evidence,
  `runs/d1/manifest.jsonl`, `runs/d1/queries.jsonl`.
- Cross-lane review còn phải chạy: seal corpus/producers; clean baseline cả raw
  core và production ordering; independent 7/18 labels; A2 amendment/evidence;
  aggregation của 614 duplicate-frame groups; cung cấp keyframe root hợp lệ;
  sau đó review lại missing/corrupt degradation và official preflight policy.
- Không có quyền bắt đầu T3.2 từ riêng handoff Làn A này.
