# AIC Search V2 Phase 1C Authority Packet — DRAFT — 2026-08-24

> **Trạng thái:** `AUTHORITY_DRAFT / MACHINE_DERIVED_CANDIDATES / HUMAN_REVIEW_REQUIRED`
> Không phải human lock, không phải frozen GT và không cấp quyền implementation/runtime.

## 1. Exact checkpoint và phạm vi

```text
BASE_CHECKPOINT_SHA=0e481346a74da8f87756ffeae98b72e187fd9758
PHASE1B_AUTHORITY_SHA=71d720601a2fda92433b31c7dafbe17feb2b426c
PHASE1B_IMPLEMENTATION_SHA=4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f
PHASE1B_SELF_VALIDATION_SHA=ef3b87dfd395c53a3998cd93a7ce4fdbc3197a4c
PHASE1B_INDEPENDENT_REVIEW_SHA=0e481346a74da8f87756ffeae98b72e187fd9758
PHASE1B_FROZEN_FIXTURE_SHA256=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11

PHASE_1B_STATUS=VERIFIED
PHASE_1B_INDEPENDENTLY_VERIFIED=true
FINAL_INDEPENDENT_AUTHORITY_REVIEW_SKIPPED_BY_HUMAN=true

PHASE_1C_STATUS=AUTHORITY_DRAFT
PHASE_1C_HUMAN_APPROVAL_COMPLETE=false
PHASE_1C_AUTHORITY_LOCKED=false
PHASE_1C_EXECUTABLE=false
PHASE_1C_IMPLEMENTATION_STARTED=false
```

Hai fact Phase 1B được giữ tách: implementation đã independent PASS; final independent authority review đã bị human skip. Phiên này chỉ tạo docs/label authority. Không production code, test, `.gitattributes`, service, API, retrieval, ranking, OCR/ASR execution hoặc frontend nào được sửa.

## 2. Source hierarchy và source identity

Áp dụng đúng thứ tự: exact code tại checkpoint → independent review → Working State → reviewed plan → Phase 1B authority/fixture → R1_NEW current-year → audited architecture chỉ để thiết kế taxonomy → OLD historical-only → inference.

Nguồn bắt buộc đã đọc đầy đủ. Reviewed master plan và audited R2/R3 report không nằm trong Git tree của checkpoint nhưng được đọc read-only từ primary với content SHA lần lượt `599d81c7860dba868dbb76ccf3def1b9b081249d902ec215434c48bc52675dc7` và `4754b091fbeac8e19743aa2489eda048b30f2e435218f18649363b1cacbba81a`; chúng không được nâng thành exact-code authority.

R1_NEW được xác minh ba lớp: 25 file `docs/De_Thi/SOTUYEN1-bo-de-thi`, committed decoded source `data/eval/queries_p1_vi2en_vinai.jsonl` SHA `20eee212d55df3d968030eb17fcffa724051093dedbd452fe687062d0170245f`, và committed `data/eval/manifest_r1.jsonl` SHA `c71815c61b068fa8873c446f96c7fe080ca895ee9d9280d1b116ef74e0141367`. Cả 25/25 file SHA, manifest SHA, decoded UTF-8 SHA và `raw==query_vi` khớp. Duplicate group exact là q8/q14; giữ cả hai raw identity.

## 3. Phase 1C invariant

- Capability intents chỉ là metadata advisory cho later planning.
- Không intent nào xóa/sửa `raw-1`, clue text/span, Phase 1B plan/digest hoặc current production path.
- `enabled=false` nghĩa là không có approved detector evidence, **không** chứng minh capability vắng mặt.
- Low/unknown, classifier failure hoặc false negative không được tắt raw full-query baseline.
- `ocr=true`/`asr=true` chỉ nói capability có thể hữu ích; không thực thi channel.
- Rollback exact: `IGNORE INTENTS`; Phase 1B plan/evidence vẫn giữ nguyên.

```text
RAW_BASELINE_UNCHANGED_INVARIANT=true
INTENTS_ADVISORY_ONLY=true
NO_RECALL_PRUNING=true
```

## 4. C3 closed ontology và scope

Exact ontology/order:

```json
["visual", "multi_shot", "temporal", "ocr", "asr", "count", "relation", "comparison", "negation", "qa", "trake", "symbolic"]
```

Không thêm `object`, `metadata`, `world_knowledge`, `boundary`, `attribute`, `audio`, `caption`, `vlm`, `rerank` hoặc `within_video`. Nếu cần intent 13: `P1C_HUMAN_DECISION_REQUIRED`.

Khuyến nghị **Option B** với scope registry không overlap:

- plan-only: `multi_shot`, `qa`, `trake`, `symbolic`;
- clue-only: `visual`, `temporal`, `ocr`, `asr`, `count`, `relation`, `comparison`, `negation`.

Không intent nào được serialize ở cả hai scope. Plan aggregate của clue intents là derived view ngoài canonical payload; không lưu duplicate state.

## 5. Proposed `CapabilityIntentEnvelopeV1`

Mọi field dưới đây required; unknown field rejected:

```json
{
  "schema_version": 1,
  "source_plan_digest": "<lowercase sha256>",
  "source_plan_status": "complete|partial|raw_only|failed",
  "intent_schema_version": "capability-intent-schema-v1",
  "detector_version": "capability-intents-v1",
  "status": "complete|partial|raw_only|source_failed|detector_failed",
  "plan_intents": ["<IntentRecordV1 in plan-scope order>"],
  "clue_intents": [
    {"clue_id": "sem-001", "intents": ["<IntentRecordV1 in clue-scope order>"]}
  ],
  "warnings": [],
  "canonical_digest": "<sha256 canonical payload excluding this field>"
}
```

`IntentRecordV1` exact fields:

```json
{
  "intent": "visual",
  "enabled": true,
  "reason_codes": ["CONSERVATIVE_VISUAL_DEFAULT"],
  "confidence": "conservative",
  "detector_version": "capability-intents-v1"
}
```

Plan arrays contain all four plan-scope intents; each valid semantic clue contains all eight clue-scope intents. Disabled records use `enabled=false`, `reason_codes=["NO_AUTHORIZED_SIGNAL"]`, `confidence="unknown"`. Builder dedupes reason hits then sorts by closed reason order; serialized duplicates/non-canonical order are rejected. Record detector version must equal envelope detector version.

## 6. Confidence enum

| Value | Exact meaning | Forbidden interpretation |
|---|---|---|
| `exact` | closed typed/structural/literal rule matched exactly | semantic truth, probability, relevance, correctness guarantee |
| `conservative` | safety-positive default without capability-specific proof | calibrated likelihood |
| `unknown` | no approved signal or classification unavailable; v1 record disabled | proof of absence |

No floats. Confidence never disables raw baseline.

## 7. Closed reason-code registry

Matching is case-sensitive, no normalization/accent folding/fuzzy/model inference, and uses the Phase 1B Unicode/code-point boundary convention. Fixture-only/historical codes are rejected in runtime output.

| Order | Reason code | Exact meaning / current-year evidence |
|---:|---|---|
| 1 | `CONSERVATIVE_VISUAL_DEFAULT` | mọi semantic clue không rỗng; safety-positive, không nói visual là đủ |
| 2 | `PHASE1B_MULTI_CLUE` | plan có ít nhất 2 semantic clues; chỉ báo multi-clue processing có thể hữu ích |
| 3 | `LEXICAL_MULTI_SHOT_SEQUENCE` | exact current-year literals: `Tiếp theo`, `Cảnh quay tiếp theo`, `Sau vài giây` |
| 4 | `PHASE1B_TEMPORAL_ROLE_EVENT` | `temporal_role=event` |
| 5 | `PHASE1B_TEMPORAL_CONSTRAINT` | clue có constraint `kind=temporal_marker` |
| 6 | `QUERY_TYPE_TRAKE_EVENT` | `query_type=trake` và clue event |
| 7 | `LEXICAL_OCR_INFORMATION_BOARD` | literal `bảng thông tin`; R1_NEW q4 |
| 8 | `LEXICAL_OCR_DISPLAYED_NUMBER` | literal `Con số hiển thị`; R1_NEW q3 |
| 9 | `LEXICAL_OCR_SIGN_NUMBER` | literal `Con số được ghi trên biển báo`; R1_NEW q9 |
| 10 | `LEXICAL_OCR_LEGEND` | literal `bảng chú giải`; R1_NEW q15 |
| 11 | `LEXICAL_OCR_ROAD_MARKER` | literal `cột mốc đường bộ`; R1_NEW q17 |
| 12 | `LEXICAL_OCR_SLIDE_STRUCTURE` | literals `Slide bài giảng`, `thanh tiêu đề`, `sơ đồ 3 tầng`; R1_NEW q23 |
| 13 | `LEXICAL_OCR_PRICE_TEXT_UNSTRUCTURED` | literal `giá dầu mazut` trong q12 suffix không có semantic clue; review-only unresolved |
| 14 | `LEXICAL_ASR_INSTRUCTIONAL_SPEECH` | literal `giảng giải về`; R1_NEW q22; capability desired, channel vẫn unavailable |
| 15 | `PHASE1B_QUANTITY_CONSTRAINT` | clue có constraint `kind=quantity_marker` |
| 16 | `LEXICAL_COUNT_OBJECT_QUANTITY` | closed R1_NEW phrases: `hai nhân viên`, `3 ổ bánh mì`, `1 chén nước chấm`, `2 miếng ớt`, `2 khối hộp`, `sơ đồ 3 tầng` |
| 17 | `LEXICAL_COUNT_OBJECT_QUESTION` | literal `bao nhiêu vị trí`; R1_NEW q15; không dùng generic mọi `bao nhiêu` |
| 18 | `LEXICAL_RELATION_SPATIAL` | closed directional/layout literal registry from R1_NEW |
| 19 | `LEXICAL_COMPARISON_THRESHOLD` | literal `hơn 5 người`; threshold comparison, R1_NEW q1 |
| 20 | `LEXICAL_COMPARISON_RANK_ORDER` | literal `thứ tự nhất, nhì, ba`; ordinal comparison, R1_NEW q11 |
| 21 | `PHASE1B_NEGATION_WARNING` | plan warning `UNSUPPORTED_NEGATION_SCOPE` + clue exact-prefix `Không tính` |
| 22 | `QUERY_TYPE_QA` | exact typed input `query_type=qa` |
| 23 | `QUERY_TYPE_TRAKE` | exact typed input `query_type=trake` |
| 24 | `SYMBOLIC_RESERVED_NO_CURRENT_AUTHORITY` | reserved disabled/unknown; no current-year positive authority |
| 25 | `NO_AUTHORIZED_SIGNAL` | disabled does not prove absence; raw baseline unaffected |
| 26 | `SYNTHETIC_CONTRACT_EXPECTATION` | fixture-only reason; forbidden in runtime detector output |
| 27 | `HISTORICAL_ARCHITECTURE_STRESS` | historical-only ontology vocabulary check; forbidden in runtime output |

## 8. Phase 1B status interaction

| Phase 1B input | Sidecar behavior | Sidecar status | Raw safety |
|---|---|---|---|
| valid `complete` | classify every emitted semantic clue and typed plan signals | `complete` | unchanged |
| valid `partial` | classify emitted clues only; never create detached suffix clue | `partial`, warning `PARTIAL_SOURCE_UNSTRUCTURED_CONTENT` | raw baseline protects suffix |
| valid `raw_only` | no clue records; plan query-type signals may remain | `raw_only`, warning `NO_SEMANTIC_CLUES` | unchanged |
| valid `failed` | no fabricated intent success, no clue records | `source_failed`, warning `SOURCE_PLAN_FAILED` | later runtime ignores intents |
| invalid/tampered | fail validation; no sidecar bytes/digest | N/A | do not repair |
| detector internal failure | keep source plan, emit/record deterministic failure envelope with no trusted intents | `detector_failed`, warning `DETECTOR_FAILURE_INTENTS_IGNORED` | unchanged |

Closed sidecar warning order: `PARTIAL_SOURCE_UNSTRUCTURED_CONTENT`, `NO_SEMANTIC_CLUES`, `SOURCE_PLAN_FAILED`, `DETECTOR_FAILURE_INTENTS_IGNORED`.

## 9. Canonical serialization và digest

Use Phase 1A/1B-compatible canonical JSON: `sort_keys=True`, separators `(',', ':')`, `ensure_ascii=False`, `allow_nan=False`, UTF-8, no BOM/trailing newline. Arrays follow ontology/reason/clue source order. Digest binds exact source-plan digest/status, versions, sidecar status, all ordered intent records, enabled/confidence/reasons and warnings. It excludes only top-level `canonical_digest`; timestamps, paths, machine info, rationale, comments and fixture metadata are excluded.

Any semantic registry change requires a new detector/schema version and a new label/evaluation gate.

## 10. Current-year execution of exact Phase 1B

```text
CURRENT_YEAR_RAW_QUERY_COUNT=25
CURRENT_YEAR_UNIQUE_QUERY_COUNT=24
CURRENT_YEAR_PHASE1B_VALID_PLAN_COUNT=25
CURRENT_YEAR_PHASE1B_COMPLETE_COUNT=19
CURRENT_YEAR_PHASE1B_PARTIAL_COUNT=6
CURRENT_YEAR_PHASE1B_RAW_ONLY_COUNT=0
CURRENT_YEAR_PHASE1B_FAILED_COUNT=0
CURRENT_YEAR_SEMANTIC_CLUE_COUNT=41
CURRENT_YEAR_LABEL_CANDIDATE_COUNT=42
```

`42 = 41` exact clue-bound rows + 1 q12 unstructured-suffix risk row. Denominator không bị thu từ 25 xuống 11 core fixtures và không drop q8/q14.

### Candidate distribution

Counts dưới đây là clue-row applicability; plan positives cũng được báo riêng để tránh hiểu nhầm plan-level repetition trong review matrix. OCR có 7 clue-bound positives + 1 unresolved q12 suffix candidate.

| Intent | Positive candidate rows | Positive plans |
|---|---:|---:|
| `visual` | 41 | N/A |
| `multi_shot` | 34 | 18 |
| `temporal` | 28 | N/A |
| `ocr` | 8 | N/A |
| `asr` | 1 | N/A |
| `count` | 9 | N/A |
| `relation` | 18 | N/A |
| `comparison` | 2 | N/A |
| `negation` | 1 | N/A |
| `qa` | 8 | 4 |
| `trake` | 3 | 1 |
| `symbolic` | 0 | 0 |

### Coverage matrix

Legend: `P` plan-scoped, `C` clue-scoped, `U` unresolved non-clue source region, `—` no candidate signal. Đây là machine-derived review material, không phải official BTC taxonomy.

| Query | Clue | visual | multi_shot | temporal | ocr | asr | count | relation | comparison | negation | qa | trake | symbolic |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `query-p1-1-kis` | `sem-001` | C | — | — | — | — | C | C | C | — | — | — | — |
| `query-p1-2-kis` | `sem-001` | C | P | C | — | — | C | — | — | — | — | — | — |
| `query-p1-2-kis` | `sem-002` | C | P | C | — | — | — | — | — | — | — | — | — |
| `query-p1-3-qa` | `sem-001` | C | P | C | — | — | — | — | — | — | P | — | — |
| `query-p1-3-qa` | `sem-002` | C | P | C | C | — | — | — | — | — | P | — | — |
| `query-p1-4-kis` | `sem-001` | C | P | C | C | — | — | — | — | — | — | — | — |
| `query-p1-4-kis` | `sem-002` | C | P | C | — | — | C | — | — | — | — | — | — |
| `query-p1-5-kis` | `sem-001` | C | P | C | — | — | — | C | — | — | — | — | — |
| `query-p1-5-kis` | `sem-002` | C | P | C | — | — | — | — | — | — | — | — | — |
| `query-p1-6-kis` | `sem-001` | C | P | C | — | — | — | — | — | — | — | — | — |
| `query-p1-7-kis` | `sem-001` | C | P | C | — | — | — | — | — | — | — | — | — |
| `query-p1-7-kis` | `sem-002` | C | P | C | — | — | — | C | — | — | — | — | — |
| `query-p1-8-kis` | `sem-001` | C | P | C | — | — | — | C | — | — | — | — | — |
| `query-p1-8-kis` | `sem-002` | C | P | C | — | — | — | C | — | — | — | — | — |
| `query-p1-9-qa` | `sem-001` | C | P | — | — | — | — | — | — | — | P | — | — |
| `query-p1-9-qa` | `sem-002` | C | P | — | C | — | — | C | — | — | P | — | — |
| `query-p1-10-kis` | `sem-001` | C | — | — | — | — | — | — | — | — | — | — | — |
| `query-p1-11-kis` | `sem-001` | C | — | — | — | — | — | — | C | — | — | — | — |
| `query-p1-12-kis` | `sem-001` | C | — | C | — | — | C | C | — | — | — | — | — |
| `query-p1-13-kis` | `sem-001` | C | P | C | — | — | — | — | — | — | — | — | — |
| `query-p1-14-kis` | `sem-001` | C | P | C | — | — | — | C | — | — | — | — | — |
| `query-p1-14-kis` | `sem-002` | C | P | C | — | — | — | C | — | — | — | — | — |
| `query-p1-15-qa` | `sem-001` | C | P | — | C | — | — | C | — | — | P | — | — |
| `query-p1-15-qa` | `sem-002` | C | P | — | C | — | C | — | — | C | P | — | — |
| `query-p1-16-trake` | `sem-001` | C | P | C | — | — | — | — | — | — | — | P | — |
| `query-p1-16-trake` | `sem-002` | C | P | C | — | — | — | — | — | — | — | P | — |
| `query-p1-16-trake` | `sem-003` | C | P | C | — | — | — | — | — | — | — | P | — |
| `query-p1-17-qa` | `sem-001` | C | P | — | C | — | — | — | — | — | P | — | — |
| `query-p1-17-qa` | `sem-002` | C | P | — | — | — | — | — | — | — | P | — | — |
| `query-p1-18-kis` | `sem-001` | C | P | C | — | — | C | C | — | — | — | — | — |
| `query-p1-19-kis` | `sem-001` | C | P | C | — | — | — | — | — | — | — | — | — |
| `query-p1-20-kis` | `sem-001` | C | P | C | — | — | — | C | — | — | — | — | — |
| `query-p1-20-kis` | `sem-002` | C | P | C | — | — | — | C | — | — | — | — | — |
| `query-p1-21-kis` | `sem-001` | C | P | C | — | — | C | C | — | — | — | — | — |
| `query-p1-21-kis` | `sem-002` | C | P | C | — | — | — | — | — | — | — | — | — |
| `query-p1-22-kis` | `sem-001` | C | — | — | — | C | — | — | — | — | — | — | — |
| `query-p1-23-kis` | `sem-001` | C | — | — | C | — | C | C | — | — | — | — | — |
| `query-p1-24-kis` | `sem-001` | C | P | — | — | — | — | — | — | — | — | — | — |
| `query-p1-24-kis` | `sem-002` | C | P | C | — | — | C | C | — | — | — | — | — |
| `query-p1-24-kis` | `sem-003` | C | P | C | — | — | — | C | — | — | — | — | — |
| `query-p1-25-kis` | `sem-001` | C | — | — | — | — | — | C | — | — | — | — | — |
| `query-p1-12-kis` | `UNSTRUCTURED_SUFFIX` | — | — | — | U | — | — | — | — | — | — | — | — |

## 11. Multi-label overlap

- `visual + multi_shot`: 34 semantic-clue rows
- `visual + temporal`: 28 semantic-clue rows
- `multi_shot + temporal`: 27 semantic-clue rows
- `visual + relation`: 18 semantic-clue rows
- `multi_shot + relation`: 14 semantic-clue rows
- `temporal + relation`: 13 semantic-clue rows
- `visual + count`: 9 semantic-clue rows
- `visual + qa`: 8 semantic-clue rows
- `multi_shot + qa`: 8 semantic-clue rows
- `visual + ocr`: 7 semantic-clue rows
- `count + relation`: 6 semantic-clue rows
- `multi_shot + count`: 6 semantic-clue rows

Overlap dựa đúng 41 semantic-clue rows; q12 unresolved suffix không được biến thành clue. Không suy distribution R2_NEW/R3_NEW.

## 12. False-negative / false-positive gate

Chỉ human-reviewed positives mới là denominator authority cho implementation gate. Trước approval, bảng dưới là `CANDIDATE_SIMULATION`, không phải GT. Mỗi approved positive phải thành TP hoặc FN; false positives/unknown cũng phải báo. Missing labels không thành negative.

| Intent | Candidate positive | Detector positive | Candidate FN | Candidate FN rate | False positive | Gate |
|---|---:|---:|---:|---:|---|---|
| `visual` | 41 | 41 | 0 | 0.0% | `UNRESOLVED_PRE_REVIEW` | `CANDIDATE_SIMULATION_ONLY` |
| `multi_shot` | 34 | 34 | 0 | 0.0% | `UNRESOLVED_PRE_REVIEW` | `CANDIDATE_SIMULATION_ONLY` |
| `temporal` | 28 | 28 | 0 | 0.0% | `UNRESOLVED_PRE_REVIEW` | `CANDIDATE_SIMULATION_ONLY` |
| `ocr` | 8 | 7 | 1 | 12.5% | `UNRESOLVED_PRE_REVIEW` | `CANDIDATE_SIMULATION_NEEDS_HUMAN` |
| `asr` | 1 | 1 | 0 | 0.0% | `UNRESOLVED_PRE_REVIEW` | `CANDIDATE_SIMULATION_ONLY` |
| `count` | 9 | 9 | 0 | 0.0% | `UNRESOLVED_PRE_REVIEW` | `CANDIDATE_SIMULATION_ONLY` |
| `relation` | 18 | 18 | 0 | 0.0% | `UNRESOLVED_PRE_REVIEW` | `CANDIDATE_SIMULATION_ONLY` |
| `comparison` | 2 | 2 | 0 | 0.0% | `UNRESOLVED_PRE_REVIEW` | `CANDIDATE_SIMULATION_ONLY` |
| `negation` | 1 | 1 | 0 | 0.0% | `UNRESOLVED_PRE_REVIEW` | `CANDIDATE_SIMULATION_ONLY` |
| `qa` | 8 | 8 | 0 | 0.0% | `UNRESOLVED_PRE_REVIEW` | `CANDIDATE_SIMULATION_ONLY` |
| `trake` | 3 | 3 | 0 | 0.0% | `UNRESOLVED_PRE_REVIEW` | `CANDIDATE_SIMULATION_ONLY` |
| `symbolic` | 0 | 0 | 0 | N/A | `UNRESOLVED_PRE_REVIEW` | `UNRESOLVED_NOT_ZERO_ERROR` |

P1C-EOL/FN gate đề xuất:

1. Không capability có approved current-year positive được phép ẩn denominator.
2. `FN=0` required cho `visual`, `qa`, `trake` exact structural/default families.
3. `ocr`, `count`, `temporal`, `multi_shot`, `asr`, `relation`, `comparison`, `negation` cần human-set threshold sau label review; mọi FN liệt kê row-by-row.
4. Denominator 0 → `UNRESOLVED_NOT_ZERO_ERROR`, không báo 0% FN.
5. FP luôn báo vì tạo later cost; trước human negatives, FP là unresolved.
6. Bất kể metric nào, raw full-query baseline còn đúng một lần.

Current candidate FN risk: q12 span `[147,269)` chứa `giá dầu mazut` nhưng Phase 1B intentionally không emit semantic clue sau H001. Phase 1C không được tạo detached clue; vì vậy OCR candidate giữ `UNRESOLVED` và xuất hiện như 1 candidate FN nếu human xác nhận positive. Raw safety path là mitigation, không phải cách xóa FN.

## 13. Synthetic và historical separation

```text
SYNTHETIC_FIXTURE_COUNT=18
HISTORICAL_REFERENCE_FIXTURE_COUNT=4
OLD_AUTHORITY_SEPARATION_PRESERVED=true
CURRENT_YEAR_R2_R3_AUTHORITY_CLAIMED=false
```

Tier B bao phủ đủ 18 contract edges: single visual; visual+OCR; visual+count; OCR+count; visual+temporal; relation+comparison; negation; exact QA; exact TRAKE; symbolic disabled/unknown; raw_only; partial; valid failed; tampered digest; reason dedupe; intent order; unknown intent reject; detector-failure fallback.

Tier C chỉ kiểm ontology vocabulary trên R2_OLD/R3_OLD. Mọi row `architecture_stress_test_only`, `current_year=false`, `current_year_gt=false`, không vào current-year denominator hoặc lexical detector authority.

## 14. Future implementation allowlist — đề xuất, chưa authorize

1. `backend/aic/search_v2/capability_intents.py`
2. `backend/aic/search_v2/__init__.py`
3. `tests/test_aic_search_v2_capability_intents.py`
4. `tests/fixtures/aic_search_v2_phase1c_intents_v1.jsonl`

`backend/aic/search_v2/query_plan.py` mặc định **không** nằm allowlist; chỉ thêm qua human decision riêng nếu chứng minh shared validation bắt buộc. Không service/API/workspace/frontend/OCR loader/ASR/retrieval/ranking/runtime wiring.

Promotion procedure: human chỉnh/approve contract + labels → pin LF/hash policy → freeze exact JSONL bytes/hash → independent authority check nếu requested → human lock → copy exact frozen bytes vào tests fixture → implement pure/offline → independent implementation gate. Candidate docs JSONL không được test/runtime consume.

## 15. Future acceptance matrix

- Schema: source digest/status exact; unknown field/intent/reason/confidence reject.
- Phase 1B: complete, partial, raw_only, failed, invalid/tampered.
- Multi-label: one clue multi-intent; canonical order; reason dedupe before serialized validation.
- Visual/query type: conservative visual if approved; exact QA/TRAKE.
- Temporal/OCR/ASR/count/relation/comparison/negation/symbolic: closed rules only, no solving/execution.
- Canonical: repeat/permutation produce byte-identical output/digest.
- Failure: source plan and raw safety survive detector failure; ignore intents rollback.
- Purity: no network/model/LLM/retrieval/runtime imports.

## 16. EOL / byte authority

Phase 1B review đã chứng minh `core.autocrlf=true` có thể đổi working-file LF/CRLF dù Git blob đúng. Ticket này không sửa `.gitattributes`. Candidate JSONL SHA-256 hiện tại là:

```text
CANDIDATE_INTENT_JSONL_SHA256=b8f4784333a3de90e74fa658e2ce9bdf2c5bd401d61b7be344b522ee09bb55b8
CANDIDATE_NOT_FROZEN=true
```

Trước implementation lock, human phải phê duyệt stable LF/hash policy và xác minh Git blob/file bytes trên Windows/Linux. Hash trên không phải final authority.

## 17. Recommendation

Packet đủ deterministic để human review nhưng cố ý chưa self-authorize. Human phải quyết định toàn bộ P1C-D001..D020 trong decision sheet, đặc biệt scope, confidence, visual default, lexical registries, q12 unresolved OCR FN, zero-denominator symbolic và promotion/EOL policy.

```text
READY_FOR_PHASE_1C_HUMAN_REVIEW=true
READY_FOR_PHASE_1C_IMPLEMENTATION=false
```
