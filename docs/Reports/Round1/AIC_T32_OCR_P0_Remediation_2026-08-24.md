# AIC T3.2 OCR P0 remediation — 2026-08-24

## Final verdict

**T3.2 P0 REMEDIATION COMPLETE — READY FOR INDEPENDENT PR RE-REVIEW**

Verdict này chỉ xác nhận hai thuộc tính: giữ đủ OCR source lineage và bất biến
machine evidence sau Machine LOCK. Nó không phải bằng chứng OCR cải thiện chất
lượng retrieval và không phải quyết định promote OCR thành production default.

## Exact base/head

- PR được kiểm tra: `#65`, base `develop`, head branch
  `Cuong/aic-prelim-r1`; PR head tại checkpoint là đúng
  `b23483bb8e545dc01e7e92c27f6013508465c308`; 5/5 check hiện hữu xanh.
- Remediation worktree:
  `C:\Users\Admin\Code\AI Challenge-pr65-r3`.
- Branch remediation: `codex/pr65-r3-remediation`; upstream: không có.
- Starting HEAD:
  `b23483bb8e545dc01e7e92c27f6013508465c308`; worktree sạch.
- `B23483B_ANCESTOR=true`; không có delta mới ở checkpoint trước khi sửa.
- Implementation HEAD:
  `cf6e5d9339cfd5699f3624b5463d500c098dfd27`.
- Commit implementation: `fix(aic): preserve OCR lineage and lock evidence`.
- Primary worktree:
  `C:\Users\Admin\Code\AI Challenge`, branch
  `Cuong/aic-prelim-r1`, HEAD
  `0cf6576e2241d882acd00d087f3be88281dbbe75`, upstream
  `origin/Cuong/aic-prelim-r1`.
- `git status --short` của primary không rỗng từ trước: hai file tracked
  `runs/d1/manifest.jsonl`, `runs/d1/queries.jsonl` đã modified và nhiều cây
  `.claude/`, `.review/`, `docs/`, `runs/` đang untracked. Không file nào bị
  reset, clean, stash, move, xóa hoặc sửa bởi remediation.
- Path overlap giữa 14 file implementation và dirty/untracked user files ở
  primary: không có. Report này chỉ được tạo trong remediation worktree.
- Không rebase, không rewrite history, không push và không merge.

## Files changed

Implementation boundary gồm đúng 14 file:

- `backend/aic/ocr_index.py`
- `backend/aic/ocr_channel.py`
- `backend/aic/ocr_provenance.py`
- `backend/aic/service.py`
- `backend/aic/workspace.py`
- `backend/api/aic_models.py`
- `backend/api/aic_workspace_routes.py`
- `frontend/src/aic/types.ts`
- `frontend/src/aic/__tests__/reviewFrame.test.ts`
- `tests/test_aic_ocr_index.py`
- `tests/test_aic_ocr_channel.py`
- `tests/test_aic_ocr_provenance.py`
- `tests/test_aic_ocr_service.py`
- `tests/test_aic_workspace.py`

File thứ 15 là report này, được tách khỏi commit implementation. Không có file
artifact, corpus, benchmark hoặc Search V2 nào bị sửa.

## P0-1 root cause

`OcrIndex.search()` trước đây max-aggregate các hit cùng final identity
`(video_id, frame_idx)` thành đúng một `OcrHit`. Source identity
`(video_id, n)` của các hit không thắng bị loại tại đây. Sau đó
`merge_ocr_candidates()` tạo một evidence object từ đúng hit còn sống. Vì vậy
candidate dedupe đúng, nhưng evidence occurrence bị dedupe sai theo candidate.

## P0-1 fix

- `OcrSourceOccurrence` giữ riêng authoritative OCR record, lexical score và
  lexical rank 1-based cho mỗi raw top-K hit.
- `OcrHit` vẫn đại diện một final candidate nhưng mang tuple tất cả source
  occurrences đã resolve về candidate đó.
- Max aggregation không đổi: occurrence có score cao nhất, rồi tie-break theo
  source identity, là occurrence duy nhất cộng OCR score vào candidate.
- Candidate union/dedupe vẫn dùng `(video_id, frame_idx)`; evidence dedupe chỉ
  coalesce cùng canonical source `(video_id, n)`. Hai bản cùng source nhưng khác
  nội dung fail closed.
- Supplemental-only candidate tiếp tục được chấm qua visual retrieval hiện hữu;
  evidence ghi đúng `base.score` thực tế trước khi cộng OCR.
- Service chỉ truyền run provenance vào arm đích hiện hữu (`arm2`) khi OCR thật
  sự active và có hit.

## Evidence schema before/after

Schema cũ là một object 5 field, chỉ giữ aggregate winner:

```text
ocr_score
ocr_score_contribution
ocr_text
ocr_conf
ocr_n_boxes
```

Schema mới là `schema_version=2`:

```text
candidate_video_id
candidate_frame_idx
visual_score
aggregate winner fields
ocr_provenance_digest
occurrences[]
```

Mỗi `occurrences[]` giữ:

```text
source_video_id
source_n
resolved_frame_idx
ocr_rank
ocr_score
ocr_score_contribution
ocr_text / ocr_conf / ocr_n_boxes
selected_for_candidate_score
```

`ocr_provenance_digest` là SHA-256 trên canonical run-level provenance, gồm
artifact SHA/schema/completeness, detector/gate và score config. Final result
rank/arm ranks vẫn nằm ở result envelope hiện hữu; evidence không tạo một nguồn
rank thứ hai. Legacy 5-field evidence vẫn đọc được cho workspace cũ, nhưng
writer/API OCR-active mới chỉ phát schema v2. Khi OCR không active, field evidence
và provenance vẫn bị omit như trước, nên gate-off API/snapshot bytes không đổi.

## Multi-source → one-frame semantics

Với hai source `(L22_V029,52)` và `(L22_V029,53)` cùng resolve qua corpus về
`(L22_V029,5997)`:

- output có đúng một final candidate `(L22_V029,5997)`;
- output có hai occurrence riêng, không mất `n`, rank hoặc score;
- chỉ occurrence thắng max aggregation có contribution khác 0; occurrence còn
  lại giữ raw OCR score và contribution 0 vì không ảnh hưởng candidate score;
- evidence được canonical-sort theo
  `(ocr_rank, source_video_id, source_n, resolved_frame_idx)`;
- input-order variation cho canonical evidence và fingerprint giống hệt nhau.

## P0-2 root cause

Lock route đã so machine frame/evidence với machine result server lưu tại thời
điểm LOCK. Nhưng `save_review()` sau LOCK chỉ fingerprint video/frame/frameIds.
Nếu client đổi OCR evidence mà giữ nguyên frame identity thì save vẫn được chấp
nhận. Đây là lý do probe cũ cho
`POST_LOCK_OCR_TAMPER_ACCEPTED=true`.

## P0-2 fix

- LOCK đối chiếu server-authoritative `rank`, candidate identity, frame tuple và
  canonical full OCR evidence với cả `machine.ocrEvidence` lẫn slot-level
  `ocr_evidence`.
- LOCK kiểm evidence digest trỏ đúng run-level OCR artifact/config provenance đã
  lưu cùng search result.
- Server tạo `machine_evidence_sha256` từ toàn bộ sorted machine ranks,
  identities, frame tuples, evidence fingerprints và run provenance digest.
- `save_review()` so full before/after machine fingerprint ở mọi save và kiểm
  lại digest server tạo tại LOCK. Source `n`, rank, score/contribution, visual
  score, remove/add occurrence, provenance hoặc frame/rank đổi đều bị reject.
- Approved/Suggested/human reason và các field review hiện hữu không nằm trong
  machine digest, nên human-only mutation hợp lệ vẫn pass.
- Lock cũ chưa có digest vẫn giữ backward-compatible before/after full
  fingerprint; lock mới luôn có server-authored digest.

## Locked fingerprint/server-authority semantics

Snapshot OCR-active hiện đã bind run-level OCR provenance; gate-off snapshot bỏ
field này để giữ parity. Remediation không đưa toàn bộ result evidence vào
snapshot và không redesign state machine. Result evidence được bind tại lớp phù
hợp hơn: search result server lưu → exact LOCK verification → immutable lock
digest → every-save verification. Client không trở thành authority của machine
evidence.

## Tamper test matrix

| Case | Kết quả |
| --- | --- |
| Lock đúng OCR-active result | PASS |
| Save cùng exact machine evidence | PASS |
| Human-only Approved change | PASS |
| Đổi `source_n` | REJECT |
| Đổi OCR rank | REJECT |
| Đổi OCR score | REJECT |
| Đổi OCR contribution | REJECT |
| Đổi visual score | REJECT |
| Bỏ một occurrence | REJECT |
| Thêm occurrence giả | REJECT |
| Đổi final machine frame | REJECT |
| Đổi server-authored original rank tại LOCK | REJECT |
| Chỉ sửa một trong hai bản evidence ở client payload | REJECT |

Executable probe cuối:

```text
9 passed in 1.06s
POST_LOCK_OCR_TAMPER_ACCEPTED=false
```

## Gate-off/default invariants

- `experimental_ocr: bool = False` không đổi.
- `DEFAULT_ARMS` vẫn đúng 3 arm; không có arm4.
- OCR supplemental vẫn chỉ attach `arm2`; `weight=0.10`, `target_arm="arm2"`.
- Production corpus defaults, RRF defaults, top defaults và chunking defaults
  không đổi.
- Gate OFF không load OCR artifact; missing/corrupt/incomplete artifact vẫn đi
  explicit degraded path.
- Official candidate identity vẫn `(video_id, frame_idx)`; `(video_id,n)` luôn
  resolve qua authoritative corpus, không suy từ FPS/PTS.
- Không tạo `backend/aic/search_v2` và không sửa Phase 1A.

## Targeted tests

Final targeted matrix gồm provenance, index, channel, service/API snapshot,
gate/gate labels, frame identity, candidate pool/union và workspace/review:

```text
314 passed in 26.29s
```

Frontend regression trực tiếp:

```text
36 tests, 36 pass, 0 fail
```

Trước final run, một invocation không đặt `PYTHONUTF8=1` có 2 test fixture tiếng
Việt lỗi decode CP1252 (`312 passed, 2 failed`). Rerun cùng exact matrix với
`PYTHONUTF8=1` cho kết quả 314/314 ở trên; không sửa test để che lỗi môi trường.

## Control parity

Replayed ba OCR weights `0.10`, `0.25`, `0.50`:

- raw-core: `18/18 controls byte-identical` ở cả ba weight;
- production-order: `18/18 controls byte-identical` ở cả ba weight;
- tổng: `6/6 GATE GREEN`.

Production-order pass ngay. Raw-core invocation đầu không có explicit
`--corpus-dir` và dừng trước comparison vì clean worktree không chứa ignored
default corpus. Rerun dùng authoritative absolute corpus
`data/aic_corpus_so400m_reshot` từ primary checkout và cả ba weight đều
`GATE GREEN`. Không có control mismatch bị bỏ qua.

## Artifact/hash verification

Không artifact nào được regenerate.

- OCR: 177.321 rows; 164.625 non-empty; 873 videos; SHA-256
  `afee009ca0b5c8014a1942025eda52101ab5e5bb88d1850285cbc836f92e0b24`.
- Production corpus: 177.321 rows; 80.776 shots; 873 videos; rows SHA-256
  `0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532`.
- Bốn versioned run `HASHES.txt`: 6/6 mỗi run, tổng `24/24 OK`.
- `runs/EVIDENCE_SHA256.txt`: current manifest có `633/633 OK`, exit 0, không
  missing/mismatch. Con số này là số entry thực tế ở exact checkpoint hiện tại;
  lớn hơn snapshot review cũ 563 entry.

Lần verifier đầu được gọi từ bên trong run directory trong khi manifest chứa
path tính từ repo root, nên báo 6 file không tìm thấy. Rerun từ repo root cho
24/24 và 633/633 như trên; lỗi invocation không được dùng làm evidence.

## Broader regression

Full suite sau mọi code change:

```text
1394 passed, 7 skipped, 1 warning, 407 subtests passed in 136.21s
```

Warning duy nhất: optional `faster-whisper` chưa cài. Không có unexpected
failure. Tám debug export directory do full suite tạo được giữ nguyên và chuyển
ra ngoài worktree tới
`C:\Users\Admin\Code\AI Challenge-pr65-r3-test-outputs-20260824-p0\final-full-suite`
(8 directories, 48 files); không file generated nào được commit.

## `git diff --check`

`git diff --check` và staged diff check: PASS. Ruff lint: PASS. Ruff format
check: PASS sau formatter. Prettier check trên hai file TypeScript: PASS. Scan
added lines không thấy local absolute path trong production/test code, secret,
debug print/breakpoint hoặc instrumentation. Các absolute path trong report này
chỉ ghi checkpoint/worktree theo yêu cầu audit.

## Search V2 OCR-B compatibility

Boundary T3.2 sau fix cho phép thin adapter tương lai lấy được:

```text
source_identity
final_candidate_identity
OCR rank/score/contribution
actual visual score
artifact/config provenance
```

Do đó quyết định `OCR-B — REUSE T3.2 WITH THIN ADAPTER` vẫn khả thi mà không cần
đoán lại source lineage. Không adapter hay Evidence Bundle/Search V2 code nào
được implement trong remediation này.

## Remaining P1/P2

- Không còn P0 nào trong đúng scope của task này.
- OCR vẫn experimental opt-in. Grounding/quality cũ vẫn chỉ 3/7 grounded và 4
  unresolved; remediation không resolve q12 GT, không retune weight và không
  chứng minh quality gain/promotion.
- Stale docstring trong các OCR file đã chạm được cập nhật tối thiểu. Trailing
  whitespace ở report cũ không được đưa vào commit code để tránh rộng scope.
- Independent reviewer vẫn phải re-review diff/commit trước khi user quyết định
  push hoặc merge PR #65.

## Final verdict

**T3.2 P0 REMEDIATION COMPLETE — READY FOR INDEPENDENT PR RE-REVIEW**
