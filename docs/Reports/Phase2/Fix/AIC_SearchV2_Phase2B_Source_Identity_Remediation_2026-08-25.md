# AIC Search V2 Phase 2B — Source Identity Remediation

Ngày thực hiện: `2026-08-25`–`2026-08-26`

Phạm vi: chỉ remediation finding source identity / CRLF của Phase 2B

Kết luận semantic: **PASS**

Kết luận delivery safety: **BLOCKED** vì primary fingerprint đầu/cuối không bằng nhau; không có record cũ nào đổi nội dung nhưng `7,752` record lịch sử xuất hiện lại trong status cuối.

## 1. Base, worktree và lineage

```text
REMEDIATION_BASE_SHA=c33868fc9934dfdf9ca8bbde3b4ca8f4a878f2e2
REMEDIATION_BASE_DIRECT_PARENT=2937b91e32ca538c1d24ef7c435c16c7b7db67d4
WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase2b-source-identity-remediation
BRANCH=codex/search-v2-phase2b-source-identity-remediation
HEAD_AT_START=c33868fc9934dfdf9ca8bbde3b4ca8f4a878f2e2
HEAD_AT_START_EXACT=true
STATUS_AT_START=CLEAN
LINEAGE_VALID=true
```

Primary `C:/Users/Admin/Code/AI Challenge` không được dùng làm nơi sửa code,
test hay tài liệu. Mọi thay đổi tracked nằm trong isolated worktree nêu trên.

## 2. Promotion finding và root cause

Finding ban đầu không phải validator corruption. Runtime tạo envelope hợp lệ cho
đúng chuỗi mà nó nhận, nhưng promotion adapter dùng `benchmark_r1.jsonl.query_vi`
đã bị làm phẳng làm semantic source. Frozen Phase1B/1C/2A và Per-Clue English
Human Lock lại bind exact current-year source có CRLF.

Root cause nằm tại:

```text
ROOT_CAUSE_PATH=scripts/aic_make_benchmark.py
ROOT_CAUSE_SYMBOL=normalize;read_package
ROOT_CAUSE_TRANSFORMATION=unicodedata.normalize("NFC", text) rồi re.sub(r"\s+", " ", ...).strip()
LOSSY_BENCHMARK_FIELD=data/eval/benchmark_r1.jsonl::query_vi
MISMATCH_QUERY_COUNT=6
MISMATCH_QUERY_IDS=query-p1-6-kis,query-p1-7-kis,query-p1-8-kis,query-p1-14-kis,query-p1-16-trake,query-p1-23-kis
```

`read_package()` gọi `normalize()` trước khi ghi benchmark. Mọi run whitespace,
bao gồm CRLF và blank line, bị collapse thành một ASCII space; khi đã chỉ còn
benchmark field thì vị trí newline cũ không thể phục hồi losslessly. Cùng generator
này có thể làm mất line structure của R2/R3 nếu semantic runtime tiếp tục lấy
benchmark display field làm authority.

## 3. Exact six-query mismatch audit

Offset dưới đây là zero-based offset trong UTF-8 bytes. Exact byte inspection xác
nhận canonical source chỉ có CRLF, benchmark không có CR/LF, và
`normalize(canonical) == benchmark.query_vi` cho cả sáu case.

| Query ID | Canonical source SHA-256 | Benchmark source SHA-256 | Canonical line-break form | Benchmark form | First divergent offset | Exact transformation | Root-cause symbol/path |
|---|---|---|---|---|---:|---|---|
| `query-p1-6-kis` | `c9bad3a24e3c5d41f30718e300d98a70178cdd1c714798297a06ea619277bdcf` | `33a53c2765030cacf0fd1b7cd4e68b5c9240b621b8f9eedeaccc1381050ccb7e` | 1 CRLF; 631 bytes | single line; 630 bytes | 272 | CRLF → one space | `scripts/aic_make_benchmark.py::normalize`, called by `read_package` |
| `query-p1-7-kis` | `5d94233c80691671fcf9a8543daec450f9b22e878b09ad815358e2f254cbfc36` | `7e109aff997367cd6277bdabf2a3d695073846210d544a72fa3d09e614c03008` | 1 CRLF; 486 bytes | single line; 484 bytes | 202 | preceding-space + CRLF run → one space | same |
| `query-p1-8-kis` | `17b72e59d780a085dd1056e891c8ec683245eba2e8a7ff3435445bbfea0708ff` | `cb50ee9f704444519042b1e5dd85851cff08f354b2a2b15cc1a1200e92b5ca90` | 3 CRLF; 552 bytes | single line; 549 bytes | 167 | each CRLF run → one space | same |
| `query-p1-14-kis` | `17b72e59d780a085dd1056e891c8ec683245eba2e8a7ff3435445bbfea0708ff` | `cb50ee9f704444519042b1e5dd85851cff08f354b2a2b15cc1a1200e92b5ca90` | 3 CRLF; 552 bytes | single line; 549 bytes | 167 | each CRLF run → one space | same |
| `query-p1-16-trake` | `637623310fdd62b7b927cfa2c71e84fecb31a383c7b6270584662a995bd3f075` | `710b61e475b326677880718b7d38a3761eee56feeb81603e1db2c85fef304dfe` | 3 CRLF; 485 bytes | single line; 482 bytes | 131 | three E-line separators → spaces | same |
| `query-p1-23-kis` | `a0afed85689c81a41641ddf3568d6b99c84e76db37ef34ed33a287e8531c0011` | `1df1b973722ffd543539ab20c0b4fe2b538bcfc30b61b672c5858163a1e110ce` | 8 CRLF; 661 bytes | single line; 649 bytes | 148 | CRLF/blank-line whitespace runs → one space each | same |

q8 và q14 giữ nguyên duplicate text nhưng là hai query identity riêng. Không có
dedup theo text.

## 4. Raw input ownership contract

```text
RAW_REQUEST_TEXT=ParsedQuery.btc_source_text: strict UTF-8 decoded BTC input, existing leading-BOM policy applied, line breaks retained; original raw-byte SHA remains btc_source_sha256
CANONICAL_SEMANTIC_SOURCE=AicSemanticSource.text plus SHA256(exact UTF-8 decoded text), bound to the same query_id
DISPLAY/BENCHMARK_TEXT=AicSearchRequest.query_vi / benchmark_r1.jsonl.query_vi; legacy display and production retrieval representation, allowed to be whitespace-collapsed
```

Public API là text-based, vì vậy remediation chỉ claim exact decoded-text identity,
không claim original byte-encoding identity. Original BTC byte lineage vẫn được
giữ riêng bởi `btc_source_sha256`.

## 5. Selected remediation

Thay đổi hẹp gồm:

- `backend/api/aic_models.py`: thêm `AicSemanticSource` với exact UTF-8 text hash,
  `extra="forbid"`, và same-query-id validation.
- `backend/api/aic_routes.py`: truyền semantic source riêng cho KIS/QA và TRAKE;
  legacy `query_vi` không đổi.
- `backend/api/aic_workspace_routes.py`: lấy canonical semantic source từ
  immutable `RoundQuery.btc_source_text`, là output lossless của actual BTC import.
- `backend/aic/service.py`: chỉ dùng semantic source ở Search V2 ON; OFF path không
  load resolver và không gọi sidecar. Known current-year mismatch dừng trước
  translator/native work với `CANONICAL_SEMANTIC_SOURCE_IDENTITY_MISMATCH`.
- `backend/aic/search_v2/english_authority.py`: derive exact
  `query_id -> (source_plan_digest, source_sha256)` từ chính 41 binding rows của
  frozen Human Lock; không tạo override table mới.
- `backend/aic/search_v2/runtime.py`: chỉ thêm stop reason quan sát được; semantic
  structurer, Phase1B, Phase1C và Phase2A logic không đổi.

Không có heuristic newline insertion, fuzzy lookup, normalized-source hashing,
manual special case cho sáu query, full-query English per clue hay weakened hash.

```text
SOURCE_IDENTITY_REMEDIATION_DESIGN=carry exact imported decoded text in a separately hashed/query-bound semantic_source envelope; validate known current-year plan/source identity from existing exact Human-Locked bindings
MANUAL_QUERY_SPECIAL_CASES_ADDED=false
FUZZY_SOURCE_MATCHING_ADDED=false
SOURCE_HASH_NORMALIZATION_WEAKENED=false
PRODUCTION_DEFAULTS_CHANGED=false
LEGACY_RANKING_CHANGED=false
SEARCH_V2_DEFAULT_ENABLED=false
```

## 6. Known current-year và unseen future query

Known current-year query phải khớp cả source SHA và query-specific source-plan
digest đã có trong exact Human Lock. Sai một ký tự, LF thay CRLF, trailing space,
hoặc cross-query plan đều fail closed trước fallback/native retrieval.

Unseen R2/R3 query dùng actual imported `btc_source_text`, structure bình thường,
không được giả làm frozen current-year identity; pinned VinAI fallback vẫn có thể
được dùng khi thực sự thiếu exact binding.

```text
WILL_REAL_FUTURE_BTC_QUERY_REQUIRE_PREEXISTING_CANONICAL_MAPPING=false
HISTORICAL_TO_CURRENT_AUTHORITY_ALIASING=false
UNSEEN_QUERY_PATH_REGRESSION=PASS
```

## 7. Targeted source tests

`tests/test_aic_search_v2_source_identity.py` và focused API/service tests prove:

- cả 25 canonical `raw` sources round-trip qua Pydantic JSON đúng exact text/hash;
- sáu mismatch được tái hiện bằng exact generator normalization;
- 25 Phase1B plan identities, 25 exact Phase1C envelopes và 25 Phase2A frozen
  plans khớp;
- 41 clues resolve không fallback;
- q16 có ba clues;
- q8/q14 same text nhưng distinct query-specific plan digest;
- LF-only, trailing newline, trailing space, wrong source, cross-query ID và
  q8/q14 swap đều bị reject đúng policy;
- `R2_OLD/q8` không alias current-year authority;
- unseen query vẫn structure được;
- OFF path không gọi sidecar.

```text
SOURCE_BYTE_OR_TEXT_ROUNDTRIP=25/25 PASS
QUERY_IDENTITY_PRESERVED=true
Q8_Q14_DUPLICATE_TEXT_PRESERVED=true
Q8_Q14_QUERY_IDS_DISTINCT=true
KNOWN_ID_WRONG_SOURCE_FAILS_CLOSED=PASS
CROSS_QUERY_IDENTITY_SWAP_REJECTED=PASS
HISTORICAL_TO_CURRENT_AUTHORITY_ALIASING=false
UNSEEN_QUERY_PATH_REGRESSION=PASS
```

## 8. Semantic-only real route replay

External promotion harness được dùng ở `--measured-passes 0`; không có official
75-sample OFF/ON performance run. Harness giữ benchmark text làm production
display/retrieval input nhưng truyền exact companion `raw` qua `semantic_source`.

Artifacts:

```text
OFF=C:/Users/Admin/AppData/Local/Temp/aic_phase2b_source_identity_semantic_26ac2b5/off2
ON=C:/Users/Admin/AppData/Local/Temp/aic_phase2b_source_identity_semantic_26ac2b5/on
MODE=semantic_replay_only
OFF_CONTROL_REPLAY=PASS
SEMANTIC_SELF_REPLAY=PASS
CURRENT_YEAR_QUERY_COUNT=25
CURRENT_YEAR_QUERY_REPLAY_FAILURE_COUNT=0
```

Exact ON observations:

```text
CURRENT_YEAR_RUNTIME_EMITTED_CLUE_COUNT=41
PHASE1B_REAL_REPLAY=PASS
PHASE1B_MISMATCH_COUNT=0
PHASE1C_REAL_REPLAY=PASS
PHASE1C_MISMATCH_COUNT=0
PHASE2A_REAL_REPLAY=PASS
PHASE2A_FROZEN_PLAN_MISMATCH_COUNT=0
PHASE2A_PLAN_VALIDATION_FAILURE_COUNT=0
CURRENT_YEAR_ENGLISH_BINDINGS=41/41 PASS
RUNTIME_FROZEN_EXACT_HITS=41
MODEL_APPROVED_BINDINGS=19
EXACT_OVERRIDE_BINDINGS=22
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
RUNTIME_FALLBACK_COUNT=0
NOT_EMITTED_FROZEN_CLUES=0
VISUAL_INPUT_CONTRACT=PASS
VISUAL_USAGE_ACCOUNTING_MISMATCH_COUNT=0
FALSE_COMPLETE_COUNT=0
NATIVE_USAGE_ACCOUNTING_MISMATCH_COUNT=0
ON_OFF_PRODUCTION_ORDER_EQUIVALENT=true
ON_OFF_PRODUCTION_RESULT_IDENTITY_EQUIVALENT=true
PRODUCTION_ORDER_REPLACED_BY_SEARCHV2=false
```

Status là `24 complete`, `1 partial`; partial duy nhất giữ exact ASR-unavailable
policy, không false-complete.

## 9. q16, visual, OCR, ASR và candidate invariants

```text
Q16_CLUE_COUNT=3
Q16_N_EVENTS=3
Q16_STATUS=complete
Q16_SOURCE_PLAN_DIGEST=dc2caf486cd3fe561a98d05762386e27accc665c29e528784b6bd53997026e79
Q16_EXECUTION_PLAN_DIGEST=0e187d0be7ee8ca5e66c351f40c1a443c6d35a183ba68d2434c6cb761d8c3c17
Q16_VISUAL_CALLS=9
Q17_PHASE2A_OCR_AUTHORIZED=true
Q17_OCR_TOP_K=300
Q17_NATIVE_OCR_CALL_COUNT=1
Q17_ACTUAL_OCR_USAGE_CALL_COUNT=1
Q12_UNAUTHORIZED_OCR_CALL_COUNT=0
ASR_RUNTIME_IMPLEMENTED=false
ASR_RUNTIME_CALL_COUNT=0
CANONICAL_CANDIDATE_INVARIANTS=PASS
ONE_TO_MANY_EVIDENCE_PRESERVED=true
EARLY_MODALITY_INTERSECTION_USED=false
PHASE3_FUSION_IMPLEMENTED=false
```

Visual calls là `arm1=41`, `arm2=41`, `arm3=41`; arm1/arm2 dùng exact
authoritative English và arm3 dùng exact VI clue. OCR-B có bảy authorized native
calls trên toàn tập, trong đó q17 đúng một và q12 bằng không.

## 10. Resource P1 closures và regression

Exact-LF Phase2B matrix trên code/test commit `26ac2b56d3b0956ced8f683eebd845a9480e14bc`:

```text
P1_001_STATUS=CLOSED
P1_002_STATUS=CLOSED
P1_003_STATUS=CLOSED
PHASE2B_NATIVE_MAX_IN_FLIGHT=4
PHASE2B_TARGETED_MATRIX=PASS
TARGETED_TEST_COUNT=503 passed;2 skipped
FULL_BACKEND_TESTS=PASS
BACKEND_TEST_COUNT=1760 passed;7 skipped;407 subtests passed;1 warning
BACKEND_WARNING=pipelines/run_asr.py: faster-whisper is not installed
LINT=PASS
FORMAT_CHECK=PASS;267 files already formatted
DIFF_CHECK=PASS
```

Không có test weakening. Known checkout-EOL P2 được xử lý bằng detached exact-LF
worktree, không đổi `.gitattributes`.

## 11. Frozen authority integrity

SHA-256 được recompute từ `git cat-file blob HEAD:<path>` bytes trên code/test
HEAD. Tất cả exact objects vẫn được HEAD tham chiếu.

| Authority | Git blob | Bytes | SHA-256 | Result |
|---|---|---:|---|---|
| Phase1B | `9f5ad66aba4af30fcbdee8604ba99d9a877fbd39` | 72930 | `bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11` | MATCH |
| Phase1C | `3cdb9f9585ca328d94c7828eb77856252daa89f4` | 102528 | `e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4` | MATCH |
| Phase2A | `c655c8bba771fe66d0b85ba201af9486353b15b6` | 68491 | `33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26` | MATCH |
| Phase0B | `b733127b8658f16cc9ab9b4014d5cb537ddab45c` | 27282 | `27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0` | MATCH |
| q16 amendment | `f2b3dd1d17e991dd7b971ad4535692b8c01def4f` | 1384 | `eb3b328e39bab4fa84a301e20dd4a99721044c06aafa4f9c0f221da65faa386a` | MATCH |
| Per-Clue lock | `73a4ce6ec2fe3bb10e98b6b6b94f23b598898d8e` | 8278 | `f7ab35be3758465d7eec2561d3c9f92f234f2cd7ebdc607dbf5db08038a8eefa` | MATCH |
| Per-Clue freeze | `e83671d25453f68c0b6f882fc15cf777a72bf731` | 4824 | `43db27da19e7b928fcdf266bc8beaba1c947288565c033c44761804a152ba963` | MATCH |
| reviewed fixture | `be13ae1f8005c32dfa70c49a6b73dbe346e1c8d2` | 289674 | `a97708c0545295a0677fb9fde30f709d995e28c48c1dfc551e4508d97fa0c3b2` | MATCH |
| reviewed manifest | `1772d2d504d6f038b83cec984e685f3ec76cc502` | 24843 | `b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908` | MATCH |

```text
ALL_FROZEN_AUTHORITIES_UNCHANGED=true
```

## 12. Performance hard stop

```text
OFFICIAL_75_SAMPLE_OFF_RUN=NOT_RUN
OFFICIAL_75_SAMPLE_ON_RUN=NOT_RUN
LATENCY_PROMOTION_GATE=NOT_EVALUATED
RSS_PROMOTION_GATE=NOT_EVALUATED
P95_LATENCY_CEILING_MS=2812
PEAK_RSS_CEILING_MIB=4891
READY_FOR_PHASE_2B_RUNTIME_GO=false
```

Không có P95/RSS claim và không có Phase3/ASR/default/ranking change.

## 13. Primary-worktree safety finding

Initial V2 scan và final pre-doc V2 scan đều stable, racy count bằng không, nhưng
digest không bằng nhau:

```text
PRIMARY_FINGERPRINT_SCHEMA=PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2
PRIMARY_V2_BEFORE=15cea7cd25dbd72d3e6ccf08ee0bc62a3de05a151b7dc79976fb283b1f8fd930
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_BEFORE_EQUALS_AFTER=false
PRIMARY_SCAN_RACY_FILE_COUNT_BEFORE=0
PRIMARY_SCAN_RACY_FILE_COUNT_AFTER=0
PRIMARY_RECORD_COUNT_BEFORE=1464
PRIMARY_RECORD_COUNT_AFTER=9216
PRIMARY_WORKTREE_CONTENT_WRITE_PERFORMED_BY_SESSION=false
```

Forensic diff của hai canonical snapshots cho thấy:

- `1,464/1,464` record ban đầu vẫn hiện diện và byte/status record giống hệt;
- không có record ban đầu bị xóa và không có common record đổi;
- `7,752` record chỉ xuất hiện ở scan cuối, đều là file/symlink lịch sử dưới
  `runs/lane_a_20260822/**` và `runs/lane_a_20260823/**`;
- newest mtime/ctime của tập chỉ-xuất-hiện-cuối là `2026-08-22`, trước session;
- primary HEAD/branch không đổi: `0cf6576e2241d882acd00d087f3be88281dbbe75`
  trên `Cuong/aic-prelim-r1`;
- cả hai scan stable và racy `0`.

Điều này không phải evidence session ghi primary content, nhưng strict requested
equality gate vẫn **FAIL** và không được báo thành true. Vì vậy delivery không thể
đạt toàn bộ success conditions dù semantic remediation đã PASS.

## 14. Commits và final state

```text
CODE_COMMIT=d22113b fix(aic): preserve semantic source identity
TEST_COMMIT=26ac2b5 test(aic): cover source identity replay
DOCS_COMMIT=77d73b0 docs(aic): record source identity remediation
DOCS_FINALIZATION_COMMIT=SELF docs(aic): finalize source identity remediation record
REMEDIATION_DIFF_SCOPE_VALID=true
PUSHED=false
MERGED=false
USER_FILES_DELETED=false
USER_FILES_OVERWRITTEN=false
```

Source-remediation review P1 bằng không, nhưng primary safety discrepancy là một
delivery P1 riêng và ngăn phase transition:

```text
PHASE_2B_IMPLEMENTATION_STATUS=PROMOTION_SOURCE_IDENTITY_REMEDIATED_PENDING_INDEPENDENT_REVIEW
PHASE_2B_RUNTIME_PROMOTION_STATUS=FAILED_PENDING_REMEDIATION_REVIEW_AND_RERUN
PHASE_2B_OPEN_REVIEW_P1_COUNT=0
BLOCKER_COUNT=1
P0_COUNT=0
P1_COUNT=1
P2_COUNT=1
P1=PRIMARY_V2_BEFORE_AFTER_MISMATCH_WITH_PREEXISTING_HISTORICAL_PATH_REAPPEARANCE
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
CURRENT_ACTIVE_PHASE=PHASE_2B_PROMOTION_FINDINGS_REMEDIATION
NEXT_ACTION=RECONCILE_PRIMARY_V2_DISCREPANCY_THEN_INDEPENDENT_REVIEW_PHASE_2B_SOURCE_IDENTITY_REMEDIATION
```

Sau khi primary safety discrepancy được independently reconciled, bước tiếp theo
là independent semantic review trên exact remediation commits. Review PASS cũng
không tự động cho phép official 75-sample performance promotion; gate đó cần một
phase/action riêng.

SEARCH V2 PHASE 2B SOURCE IDENTITY REMEDIATION INCOMPLETE — PROMOTION REMAINS BLOCKED
