# AIC Search V2 Phase 1C Human Decision Sheet — REVIEW COMPLETE — 2026-08-24

> Human-review evidence cho authority candidate. Tài liệu này chưa human-lock authority và chưa authorize implementation/runtime.

## Fast status

```text
BASE_DRAFT_SHA=a988eff9b242e6e012629eba121b2c84a1cbb783
BASE_CHECKPOINT_SHA=0e481346a74da8f87756ffeae98b72e187fd9758
DETECTOR_VERSION=capability-intents-v1
INTENT_SCHEMA_VERSION=capability-intent-schema-v1
HUMAN_DECISION_COUNT=20
D001_D020_REVIEW_COMPLETE=true
HUMAN_REVIEW_COMPLETE=true
PHASE_1C_AUTHORITY_LOCKED=false
PHASE_1C_EXECUTABLE=false
PHASE_1C_IMPLEMENTATION_STARTED=false
READY_FOR_PHASE_1C_IMPLEMENTATION=false

CURRENT_YEAR_RAW_QUERY_COUNT=25
CURRENT_YEAR_UNIQUE_QUERY_COUNT=24
CURRENT_YEAR_SEMANTIC_CLUE_COUNT=41
CURRENT_YEAR_HUMAN_REVIEWED_LABEL_ROW_COUNT=42
CURRENT_YEAR_UNRESOLVED_LABEL_COUNT=1
HUMAN_REVIEWED_INTENT_JSONL_SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
```

## P1C-D001 — C3 sidecar/envelope shape

```text
FINAL_DECISION=MODIFY
APPROVED_RULE=SEPARATE_CAPABILITY_INTENT_ENVELOPE_V1_WITH_EXACT_TYPES_AND_FAILURE_ARRAY_RULES
```

Giữ wrapper riêng; không mutate Phase 1B. Khóa đúng 10 top-level fields, exact object types, required/unknown-field rejection, fixed 4/8 records cho successful classification và empty intent arrays cho `source_failed|detector_failed`. Digest rules ở D017.

## P1C-D002 — Plan vs clue representation

```text
FINAL_DECISION=APPROVE
APPROVED_RULE=NON_OVERLAPPING_PLAN_ONLY_AND_CLUE_ONLY_SCOPES
```

Plan-only: `multi_shot,qa,trake,symbolic`. Clue-only: `visual,temporal,ocr,asr,count,relation,comparison,negation`. Runtime không duplicate aggregate. Plan-positive lặp trong JSONL chỉ là review projection và phải identical cho mọi clue row cùng plan.

## P1C-D003 — Confidence enum

```text
FINAL_DECISION=APPROVE
APPROVED_RULE=exact|conservative|unknown
```

Không float. `exact` là exact rule match, `conservative` là authorized safety-positive, `unknown` là no approved signal/untrusted classification; không value nào là probability hoặc proof of absence.

## P1C-D004 — Reason registry/order

```text
FINAL_DECISION=MODIFY
APPROVED_RULE=CLOSED_27_REASON_TOTAL_ORDER_WITH_RUNTIME_REVIEW_SYNTHETIC_HISTORICAL_MODES
```

Giữ 27 codes nhưng merge `SYMBOLIC_RESERVED_NO_CURRENT_AUTHORITY` vào `NO_AUTHORIZED_SIGNAL` và thêm `LEXICAL_TEMPORAL_SEQUENCE`. Mọi reason có exact intent binding, mode, trigger, confidence và total order trong Authority Packet. Free text không canonical.

## P1C-D005 — Visual default

```text
FINAL_DECISION=APPROVE
APPROVED_RULE=EVERY_VALID_NONEMPTY_EMITTED_CLUE_GETS_VISUAL_TRUE_CONSERVATIVE
```

Meaning là visual retrieval may be useful, không phải unlimited execution. 41/41 current-year clues positive; Phase 2A mới cấp budget.

## P1C-D006 — Multi-shot

```text
FINAL_DECISION=APPROVE
APPROVED_RULE=PLAN_TRUE_FOR_CLUE_COUNT_GTE_2_OR_EXACT_SEQUENCE_LITERAL
```

Signals: at least two Phase 1B clues hoặc exact `Tiếp theo|Cảnh quay tiếp theo|Sau vài giây` trong emitted clue. Meaning là cross-shot-capable processing may be useful; không khẳng định real shot boundary. 18 positive plans/34 clue-review rows.

## P1C-D007 — Temporal

```text
FINAL_DECISION=MODIFY
APPROVED_RULE=PHASE1B_EVENT_OR_TEMPORAL_CONSTRAINT_OR_TRAKE_EVENT_OR_CLOSED_TEMPORAL_SEQUENCE_LITERAL
```

Thêm exact literals cho q9, q10, q11, q17 để đóng bốn candidate FNs; không dùng generic NLP. 32 human-positive clue rows. Temporal intent không solve order/first/last.

## P1C-D008 — OCR registry và q12

```text
FINAL_DECISION=APPROVE
APPROVED_RULE=SIX_CLUE_BOUND_OCR_FAMILIES_PLUS_Q12_OPTION_A_POSITIVE_UNRESOLVED_COVERAGE
Q12_OCR_AUTHORITY=HUMAN_POSITIVE_UNRESOLVED_COVERAGE_OPTION_A
```

Giữ sáu exact clue-bound families, không `any number=>OCR`. q12 raw span `[147,269)` positive nhưng không có clue; giữ FN và không tạo plan-level OCR/detached parser.

## P1C-D009 — ASR desired capability

```text
FINAL_DECISION=APPROVE
APPROVED_RULE=EXACT_giảng_giải_về_SIGNAL_WITH_CHANNEL_EXECUTION_UNAUTHORIZED
```

q22 positive. `asr=true` chỉ là desired capability; artifact/channel authority vẫn absent và later execution phải explicit unavailable/skipped.

## P1C-D010 — Count

```text
FINAL_DECISION=MODIFY
APPROVED_RULE=PHASE1B_QUANTITY_OR_CLOSED_OBJECT_QUANTITY_OR_EXACT_OBJECT_COUNT_QUESTION
```

Không generic number rule. Thêm human positives q16, q19, q20, q25 vì exact cardinal object requirements. 13 positive rows; OCR/count overlap vẫn hợp lệ.

## P1C-D011 — Relation vs comparison

```text
FINAL_DECISION=MODIFY
APPROVED_RULE=RELATION_IS_CLOSED_SPATIAL_LAYOUT_DIRECTIONAL_CONTAINMENT;COMPARISON_IS_THRESHOLD_OR_RANK_ORDER
```

Relation không fire chỉ vì nhiều objects hoặc generic predicate. Thêm exact signals q4, q6, q7, q19; 22 relation positives. Comparison giữ q1 threshold và q11 rank order; một clue được phép có cả hai.

## P1C-D012 — Negation

```text
FINAL_DECISION=APPROVE
APPROVED_RULE=PHASE1B_UNSUPPORTED_NEGATION_WARNING_AND_CLUE_PREFIX_Không_tính
```

Chỉ q15 `sem-002` positive. Intent yêu cầu later absence/exclusion verification; không prove absence và không generic NLP parser.

## P1C-D013 — QA

```text
FINAL_DECISION=APPROVE
APPROVED_RULE=EXACT_TYPED_query_type_qa_ONLY
```

4 positive plans/8 clue-review rows. Question mark hoặc question word không tự promote QA.

## P1C-D014 — TRAKE

```text
FINAL_DECISION=APPROVE
APPROVED_RULE=EXACT_TYPED_query_type_trake_ONLY
```

1 positive plan/3 clue-review rows. Không OLD syntax promotion và không solve TRAKE.

## P1C-D015 — Symbolic

```text
FINAL_DECISION=MODIFY
APPROVED_RULE=ONTOLOGY_RESERVED_NO_CURRENT_YEAR_POSITIVE_RULE_DISABLED_VIA_NO_AUTHORIZED_SIGNAL
```

Symbolic giữ trong C3 nhưng current-year denominator bằng 0. Disabled runtime record dùng cùng canonical `NO_AUTHORIZED_SIGNAL`, không reason riêng trùng nghĩa. Zero policy là `UNRESOLVED_NOT_ZERO_ERROR`.

## P1C-D016 — Phase 1B status mapping

```text
FINAL_DECISION=MODIFY
APPROVED_RULE=VALIDATE_FIRST;FAILED_PRECEDENCE;CLASSIFY_EMITTED_CLUES_ONLY;RAW_ONLY_RETAINS_TYPED_PLAN_SIGNALS
```

`complete|partial|raw_only|failed` map thành `complete|partial|raw_only|source_failed`; detector exception thành `detector_failed`. Invalid/tampered bị reject. Partial warning đổi thành generic exact `SOURCE_PLAN_PARTIAL`; raw-only typed QA/TRAKE plan signal được giữ; failure arrays empty.

## P1C-D017 — Canonical serialization/digest

```text
FINAL_DECISION=MODIFY
APPROVED_RULE=PHASE1A_1B_COMPATIBLE_CANONICAL_JSON_PLUS_SEPARATE_LF_JSONL_POLICY
```

Runtime: sorted keys, compact separators, UTF-8, no BOM/newline, exact array orders, digest loại chỉ own field. Review JSONL: compact sorted object mỗi line, LF-only, final LF. Candidate SHA-256 `e6d5a492...`; final lock phải hash exact Git blob bytes do checkout EOL P2.

## P1C-D018 — False-negative gate

```text
FINAL_DECISION=MODIFY
APPROVED_RULE=PER_INTENT_HUMAN_POSITIVE_DENOMINATOR;ZERO_UNRESOLVED;OCR_ALLOWS_ONLY_PINNED_Q12_FN
```

Mọi positive intent khác required FN=0. OCR denominator giữ 8 và cho đúng một known unresolved q12 FN; không thêm FN khác. Symbolic denominator 0 không thành 0%. FP chưa có authorized negative denominator nên report unresolved, không tự coi absence là negative.

## P1C-D019 — Fallback/rollback

```text
FINAL_DECISION=APPROVE
APPROVED_RULE=RAW_BASELINE_UNCHANGED_AND_IGNORE_INTENTS_ROLLBACK
```

Missing/disabled/unknown/FN/detector failure không prune raw baseline và không làm search fail. Phase 1C chỉ add advisory metadata.

## P1C-D020 — Future allowlist/promotion

```text
FINAL_DECISION=APPROVE
APPROVED_RULE=FOUR_PATH_PURE_OFFLINE_MAXIMUM_AFTER_SEPARATE_FREEZE_AND_HUMAN_LOCK
```

Future allowlist tối đa: new module, package export, one test file, promoted fixture. `query_plan.py`, runtime/service/retrieval/ranking/frontend excluded mặc định. Candidate không auto-promote; EOL/hash verification và human lock là action riêng.

## Current-year row disposition

### Human approved unchanged — 30 rows

`P1C-C001..C005`, `C007..C009`, `C012..C014`, `C016`, `C019..C024`, `C026..C027`, `C029..C030`, `C033..C040`.

### Human modified/approved — 11 rows

| Fixture | Exact modification |
|---|---|
| `P1C-C006` | add relation: q4 `phía trước` |
| `P1C-C010` | add relation: q6 `Bên phải\|đứng cạnh` |
| `P1C-C011` | add relation: q7 `trong nồi\|trong rổ lưới` |
| `P1C-C015` | add temporal: q9 ordered vehicle context |
| `P1C-C017` | add temporal: q10 `trước khi` |
| `P1C-C018` | add temporal: q11 finish/rank sequence |
| `P1C-C025` | add count: q16 `hai con rồng` |
| `P1C-C028` | add temporal: q17 `cảnh quay cuối` |
| `P1C-C031` | add count + relation: q19 explicit pairs/layout |
| `P1C-C032` | add count: q20 people/umbrellas |
| `P1C-C041` | add count: q25 two students |

### Human unresolved — 1 row

```text
FIXTURE=P1C-U001
QUERY=query-p1-12-kis
INTENT=ocr
HUMAN_LABEL=POSITIVE_UNRESOLVED_COVERAGE
DETECTOR_OUTCOME=UNRESOLVED_NO_SEMANTIC_CLUE
IN_FN_DENOMINATOR=true
FAKE_CLUE=false
CURRENT_YEAR_GT=false
```

Không current-year row nào rejected. Tất cả 42 rows đã được explicit review; no generic pending state còn lại.

## Tier B/C disposition

- 18/18 synthetic contract edges reviewed. `E010` modified to canonical disabled reason; `E011` modified to retain typed TRAKE plan signal under raw-only.
- 4/4 historical references reviewed and kept historical-only. Scope moved đúng plan/clue; all stress records disabled/unknown; không runtime/current-year authority.

## Human-reviewed distribution và FN simulation

| Intent | Human positive | Simulated detected | FN | Rate |
|---|---:|---:|---:|---:|
| visual | 41 | 41 | 0 | 0.0% |
| multi_shot | 34 | 34 | 0 | 0.0% |
| temporal | 32 | 32 | 0 | 0.0% |
| ocr | 8 | 7 | 1 | 12.5% |
| asr | 1 | 1 | 0 | 0.0% |
| count | 13 | 13 | 0 | 0.0% |
| relation | 22 | 22 | 0 | 0.0% |
| comparison | 2 | 2 | 0 | 0.0% |
| negation | 1 | 1 | 0 | 0.0% |
| qa | 8 | 8 | 0 | 0.0% |
| trake | 3 | 3 | 0 | 0.0% |
| symbolic | 0 | 0 | 0 | N/A — `UNRESOLVED_NOT_ZERO_ERROR` |

OCR FN duy nhất là exact q12 unresolved row. No denominator shrink.

## Final human sign-off

- [x] P1C-D001..D020 có explicit final decision và exact approved rule.
- [x] 41 clue rows + q12 unresolved row đã review.
- [x] 18 synthetic và 4 historical rows đã review/tier-separated.
- [x] Confidence, reason, scope, absence/unknown, warning, status và canonical order đã khóa cho candidate.
- [x] FN denominator/threshold/zero policy đã quyết định.
- [x] Stable JSONL LF policy và candidate SHA đã ghi.
- [ ] Final byte freeze + human authority lock — action riêng, chưa authorize.
- [ ] Implementation authorization — action riêng, chưa authorize.

```text
PHASE_1C_HUMAN_REVIEW_COMPLETE=true
PHASE_1C_AUTHORITY_LOCKED=false
PHASE_1C_EXECUTABLE=false
PHASE_1C_IMPLEMENTATION_STARTED=false
READY_FOR_PHASE_1C_AUTHORITY_FREEZE=true
READY_FOR_PHASE_1C_IMPLEMENTATION=false
P0_REMAINING=0
P1_REMAINING=0
P2_REMAINING=1
P2_REMAINING_DETAIL=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
```
