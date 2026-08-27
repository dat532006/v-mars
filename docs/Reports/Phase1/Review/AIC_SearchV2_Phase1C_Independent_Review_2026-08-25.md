# AIC Search V2 Phase 1C — Independent Implementation Review

## Exact reviewed state

```text
REVIEW_WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase1c-review
REVIEW_BRANCH=codex/search-v2-phase1c-review
HEAD_AT_REVIEW_START=4ddac4c65958333210677d3b25fd2e084c7eeaae
UPSTREAM=NONE

Authority content SHA=a88459671832744fb9ce4804aae0d44865a96919
Authority lock SHA=4224118ca7143d0cf97fa8080c090eade4f452d2
Implementation SHA=4b14e9fdfe2ec62b23d8455b716b08beccad81d5
Pre-review Working State SHA=4ddac4c65958333210677d3b25fd2e084c7eeaae

Frozen review JSONL Git blob=3cdb9f9585ca328d94c7828eb77856252daa89f4
Frozen review JSONL SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
Promoted fixture SHA256=737bf2aa9964d4f1e7a905d10bcac341b03c41a648270fbb7cfe53ba92dcf996

HEAD_EXACT=true
LINEAGE_VALID=true
FROZEN_AUTHORITY_BLOB_EXACT=true
IMPLEMENTATION_DIFF_SCOPE_VALID=true
```

Chuỗi lineage là chuỗi parent trực tiếp
`a8845967 -> 4224118c -> 4b14e9fd -> 4ddac4c6`. Commit implementation
chỉ thay đổi bốn path trong allowlist. Commit Working State sau implementation
chỉ thay đổi `docs/Plans/AIC_SearchV2_Working_State.md`.

Blob authority có đúng `102528` byte, `64` LF, `0` CRLF, final LF, không BOM.
Promoted fixture có `48` record, gồm một manifest và `47` case.

## Scope

Review độc lập bao phủ schema, detector rules, fixture promotion, q12, FN gate,
canonicalization, digest, iteration-order determinism, repeat determinism,
Phase 1A/1B compatibility, full regression, purity và production-scope safety.
Review không đánh giá lại authority human-locked và không triển khai Phase 2A.

## Contract audit

```text
C3_ONTOLOGY_EXACT=true
ENVELOPE_SCHEMA_EXACT=true
INTENT_RECORD_SCHEMA_EXACT=true
CLUE_INTENT_SET_SCHEMA_EXACT=true
PLAN_CLUE_SCOPE_EXACT=true
FIXED_PLAN_RECORDS_EXACT=true
FIXED_CLUE_RECORDS_EXACT=true
DISABLED_REPRESENTATION_EXACT=true
POSITIVE_CONFIDENCE_SEMANTICS_EXACT=true
REASON_REGISTRY_EXACT=true
MATCHING_SEMANTICS_EXACT=true
SOURCE_PLAN_VALIDATION_EXACT=true
STATUS_MAPPING_ALL_PASS=true
STATUS_PRECEDENCE_EXACT=true
WARNING_REGISTRY_EXACT=true
CANONICAL_SERIALIZATION_EXACT=true
CANONICAL_DIGEST_EXACT=true
```

Validator reject unknown fields, unknown intent thứ 13, wrong scope, sparse hoặc
duplicate fixed records, `schema_version=true`, integer thay boolean,
noncanonical disabled state, positive `unknown`, conservative confidence ngoài
visual, non-runtime reasons, warning/status mismatch, clue-ID mismatch, source
digest mismatch và canonical-digest mismatch. Ba reason review/synthetic/historical
không xuất hiện trong runtime output.

Matcher dùng exact case-sensitive boundary rules; không có lowercase, casefold,
Unicode normalization, accent folding, fuzzy/NLP/model/embedding path. Các probe
case, decomposed accent, token embedding, generic number, generic multi-entity,
generic comparison và raw price text đều không tự promote intent.

## Current-year FN table

| Intent | Human positive | Detected | FN | Gate |
|---|---:|---:|---:|---|
| visual | 41 | 41 | 0 | PASS |
| multi_shot | 34 review rows / 18 plans | 34 / 18 | 0 / 0 | PASS |
| temporal | 32 | 32 | 0 | PASS |
| ocr | 8 | 7 | 1 (`P1C-U001`) | PASS — exact allowed FN only |
| asr | 1 | 1 | 0 | PASS |
| count | 13 | 13 | 0 | PASS |
| relation | 22 | 22 | 0 | PASS |
| comparison | 2 | 2 | 0 | PASS |
| negation | 1 | 1 | 0 | PASS |
| qa | 8 review rows / 4 plans | 8 / 4 | 0 / 0 | PASS |
| trake | 3 review rows / 1 plan | 3 / 1 | 0 / 0 | PASS |
| symbolic | 0 | 0 | N/A | `UNRESOLVED_NOT_ZERO_ERROR` |

Bảy OCR-positive clue rows được runtime phát hiện độc lập:
`P1C-C005`, `P1C-C006`, `P1C-C016`, `P1C-C023`, `P1C-C024`,
`P1C-C028`, `P1C-C037`.

`P1C-U001` là FN duy nhất. q12 giữ đúng source span chưa resolve `[147,269)`,
sidecar chỉ bind `sem-001` `[0,147)`, không tạo fake clue, plan-level OCR hay
detached source-region intent; runtime OCR của `sem-001` là false. Denominator
giữ đủ `25` raw query, `41` semantic clue và `42` review row.

```text
PHASE1C_FN_GATE=PASS
FALSE_POSITIVE_GATE=UNRESOLVED_NO_AUTHORIZED_NEGATIVE_DENOMINATOR
CURRENT_YEAR_COVERAGE_EXACT=true
```

## Fixture promotion audit

Promotion được tái dựng bằng helper review-only ngoài tracked files, không dùng
production detector để sinh expected output. Helper đọc exact 64-row authority
Git blob và exact current-year source text tại cùng authority SHA từ
`data/eval/queries_p1_vi2en_vinai.jsonl`; sau đó group theo query identity, bind
positive theo exact clue ID, collapse identical plan-positive copies, expand
fixed 4/8 records, giữ q12 dưới evaluation metadata, và wrap synthetic/historical
rows dưới non-runtime metadata.

Kết quả tái dựng có `48` dòng, semantic-equal và byte-identical với committed
fixture; SHA-256 độc lập là
`737bf2aa9964d4f1e7a905d10bcac341b03c41a648270fbb7cfe53ba92dcf996`.

```text
PROMOTION_RECONSTRUCTED_INDEPENDENTLY=true
PROMOTION_SEMANTIC_MATCH=true
PROMOTION_BYTE_MATCH=true
SYNTHETIC_CONTRACT_TESTS=18/18 PASS
OLD_AUTHORITY_SEPARATION_PRESERVED=true
TEST_ORACLE_INDEPENDENT_ENOUGH=true
```

## Canonical determinism and purity

- 15 independent malformed-envelope mutations: 15/15 rejected.
- 9 representative complete/partial/raw_only/source_failed/detector_failed/QA/
  TRAKE/multi-label/q12 digest and byte checks: PASS against an independent
  `json.dumps` + SHA-256 implementation.
- Registry reversal, reason-collection permutation và mapping insertion-order
  probes: byte-identical and digest-identical.
- 900 repeat classifications across required status/query shapes: one canonical
  result per exact input.
- 10,000 additional pure classifications: one digest, no source-plan mutation.
- 18/18 synthetic contract semantics: PASS.

Classifier chỉ import Python standard library và Phase 1B contract helpers; không
network, file I/O, randomness, model/OCR/ASR loading, environment-dependent output
hay mutable semantic state.

## Regression and quality evidence

Các test chạy từ detached LF-only checkout của exact pre-review SHA để không biến
known Windows checkout EOL P2 thành provenance failure giả.

```text
PHASE1A_TESTS=PASS — 37 passed in 0.52s
PHASE1B_TESTS=PASS — 60 passed in 0.41s
PHASE1C_TARGETED_TESTS=PASS — 86 passed in 1.00s
FULL_BACKEND_TESTS=PASS — 1577 passed, 7 skipped, 407 subtests passed, 1 warning in 118.01s
LINT=PASS — ruff check backend scripts pipelines tests
FORMAT_CHECK=PASS — 260 files already formatted
DIFF_CHECK=PASS
```

Warning duy nhất là optional `faster-whisper is not installed` tại
`pipelines/run_asr.py:35`, không thay đổi so với baseline.

## Scope and production safety

```text
SOURCE_PLAN_MUTATED=false
RAW_BASELINE_PRUNING_PRESENT=false
PHASE1C_PURE_EXECUTION=true
PHASE2A_LOGIC_LEAKED=false
RUNTIME_SEARCH_WIRING_CHANGED=false
PRODUCTION_DEFAULTS_CHANGED=false
RANKING_CHANGED=false
FRONTEND_CHANGED=false
OCR_EXECUTION_CHANGED=false
ASR_EXECUTION_CHANGED=false
GITATTRIBUTES_CHANGED=false
```

## Findings

```text
BLOCKER=0
P0=0
P1=0
P2=1
```

P2 duy nhất: `CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL`. Exact Git blobs và LF-only
checkout khớp hash và pass regression, nhưng default Windows checkout với
`core.autocrlf=true` materialize các Phase 1B/1C JSONL bằng CRLF vì
`.gitattributes` chưa có narrow rules cho các path này. Production detector không
đọc các fixture bytes, nên đây vẫn là portability/test-provenance hygiene P2,
không phải semantic regression. Review này không sửa `.gitattributes`.

## Verdict

```text
PHASE_1C_AUTHORITY_LOCKED_BY_HUMAN=true
PHASE_1C_AUTHORITY_INDEPENDENTLY_VERIFIED=false
PHASE_1C_SELF_VALIDATION_PASS=true
PHASE_1C_INDEPENDENTLY_VERIFIED=true
READY_FOR_PHASE_2A=true
```

PASS. Kết luận này chỉ xác minh implementation Phase 1C tại exact SHA; nó không
viết lại lịch sử authority human lock và không cấp bằng chứng independent authority
review.
