# AIC Search V2 Phase 1C Authority Packet — HUMAN-REVIEWED CANDIDATE — 2026-08-24

> **Trạng thái:** `HUMAN_REVIEWED_AUTHORITY_CANDIDATE / READY_FOR_FREEZE_AND_HUMAN_LOCK`
>
> Đây chưa phải authority lock, frozen GT, executable contract hoặc quyền implementation/runtime.

## 1. Exact checkpoint và phạm vi

```text
BASE_DRAFT_SHA=a988eff9b242e6e012629eba121b2c84a1cbb783
BASE_CHECKPOINT_SHA=0e481346a74da8f87756ffeae98b72e187fd9758
PHASE1B_AUTHORITY_SHA=71d720601a2fda92433b31c7dafbe17feb2b426c
PHASE1B_IMPLEMENTATION_SHA=4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f
PHASE1B_INDEPENDENT_REVIEW_SHA=0e481346a74da8f87756ffeae98b72e187fd9758
PHASE1B_FROZEN_FIXTURE_SHA256=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11

PHASE_1B_STATUS=VERIFIED
PHASE_1C_STATUS=HUMAN_REVIEWED_AUTHORITY_CANDIDATE
PHASE_1C_HUMAN_REVIEW_COMPLETE=true
PHASE_1C_AUTHORITY_LOCKED=false
PHASE_1C_EXECUTABLE=false
PHASE_1C_IMPLEMENTATION_STARTED=false
READY_FOR_PHASE_1C_IMPLEMENTATION=false
```

Phiên human review chỉ sửa bốn docs/label artifacts đã cho phép. Không sửa code, test, `.gitattributes`, Phase 1B, runtime, retrieval, ranking, OCR/ASR execution hoặc frontend.

Source hierarchy giữ nguyên: exact code/pinned Git → independent evidence → human-reviewed candidate → Working State → reviewed plan → historical-only material → inference. R1_NEW vẫn có 25 raw query, 24 unique query; q8/q14 là duplicate group nhưng giữ hai source/query identity.

## 2. Non-negotiable invariant

- Phase 1C là sidecar metadata advisory; không mutate Phase 1B plan hoặc digest.
- Raw full-query baseline vẫn khả dụng và không bị prune bởi intent, confidence, warning hoặc detector failure.
- `enabled=false` chỉ có nghĩa không có positive signal được v1 authorize; không chứng minh capability không cần.
- `unknown` không phải xác suất, negative label hoặc bằng chứng vắng mặt.
- `ocr=true`/`asr=true` không cấp quyền load artifact hoặc chạy channel.
- Rollback exact là `IGNORE INTENTS`; Phase 1B plan/evidence giữ nguyên.

```text
RAW_BASELINE_UNCHANGED_INVARIANT=true
NO_RECALL_PRUNING=true
INTENTS_ADVISORY_ONLY=true
```

## 3. C3 ontology, scope và canonical order

Exact ontology/order:

```json
["visual","multi_shot","temporal","ocr","asr","count","relation","comparison","negation","qa","trake","symbolic"]
```

Closed non-overlapping scope:

| Scope | Canonical intent order |
|---|---|
| plan-only | `multi_shot`, `qa`, `trake`, `symbolic` |
| clue-only | `visual`, `temporal`, `ocr`, `asr`, `count`, `relation`, `comparison`, `negation` |

Không serialize cùng một intent ở hai scope. Plan aggregate của clue intents chỉ là derived noncanonical view. Candidate-label JSONL lặp plan-positive trên các clue rows của cùng plan để review distribution; mọi bản sao phải semantic-equivalent. Đây không phải runtime duplication và runtime envelope chỉ lưu `plan_intents` một lần.

Không thêm intent thứ 13 trong v1. `object`, `metadata`, `attribute`, `boundary`, `audio`, `vlm`, `rerank`, `world_knowledge` và `within_video` là ngoài C3 v1.

## 4. Exact runtime sidecar schema

`CapabilityIntentEnvelopeV1` có đúng mười top-level fields; mọi field required và unknown field bị reject:

| Field | Exact type/value |
|---|---|
| `schema_version` | integer, exact `1`; boolean không hợp lệ |
| `source_plan_digest` | string, lowercase 64-hex, bằng validated Phase 1B `canonical_digest` |
| `source_plan_status` | string enum `complete\|partial\|raw_only\|failed` |
| `intent_schema_version` | string constant `capability-intent-schema-v1` |
| `detector_version` | string constant `capability-intents-v1` |
| `status` | string enum `complete\|partial\|raw_only\|source_failed\|detector_failed` |
| `plan_intents` | array of `IntentRecordV1` |
| `clue_intents` | array of exact `ClueIntentSetV1` |
| `warnings` | array of closed warning strings |
| `canonical_digest` | string, lowercase 64-hex |

`ClueIntentSetV1` có đúng hai required fields: `clue_id: string` và `intents: array[IntentRecordV1]`. `clue_id` phải bằng exact Phase 1B clue ID; các clue set theo Phase 1B source order.

`IntentRecordV1` có đúng năm required fields:

```json
{"intent":"visual","enabled":true,"reason_codes":["CONSERVATIVE_VISUAL_DEFAULT"],"confidence":"conservative","detector_version":"capability-intents-v1"}
```

Exact types: `intent`, `confidence`, `detector_version` là string; `enabled` là boolean; `reason_codes` là non-empty array của unique strings theo reason order. Unknown field bị reject; record detector version phải bằng envelope detector version.

### Fixed representation

- Successful `complete|partial`: `plan_intents` luôn có đủ bốn plan records; mỗi emitted clue luôn có đủ tám clue records.
- Successful `raw_only`: đủ bốn plan records; `clue_intents=[]`. Typed `qa|trake` plan signal vẫn được phép nếu exact query type match.
- `source_failed|detector_failed`: `plan_intents=[]`, `clue_intents=[]`; status/warning phân biệt failure. Không có record giả.
- Positive: `enabled=true`; confidence là `exact` hoặc riêng visual default là `conservative`; positive reasons là exact matched reasons.
- Không positive signal: `enabled=false`, `reason_codes=["NO_AUTHORIZED_SIGNAL"]`, `confidence="unknown"` cho mọi intent, gồm `symbolic`.
- Runtime không cho phép `enabled=true` với `confidence=unknown`, intent omitted trong successful classification, empty reason list hoặc disabled record dùng một reason khác.

## 5. Confidence enum

| Value | Exact semantics |
|---|---|
| `exact` | Một typed/structural/literal rule đóng đã match exact; không khẳng định semantic truth hoặc accuracy. |
| `conservative` | Safety-positive over-approximation đã authorize; không phải probability hoặc lệnh chạy unlimited work. |
| `unknown` | Không có positive v1 signal hoặc classification không đáng tin; không phải negative/absence. |

No floats. Confidence không prune raw baseline.

## 6. Closed reason registry và total order

Matcher case-sensitive, không normalize/accent-fold/fuzzy/model/NLP. Literal match trên exact emitted `clue_text`, dùng Unicode-code-point boundary convention của Phase 1B. Phase 1C không scan raw suffix hoặc tạo semantic segmentation thứ hai. Multiple matches được dedupe rồi sort theo bảng này.

| # | Reason code | Intent | Mode | Confidence / exact trigger |
|---:|---|---|---|---|
| 1 | `CONSERVATIVE_VISUAL_DEFAULT` | visual | runtime | `conservative`; mọi valid non-empty emitted clue |
| 2 | `PHASE1B_MULTI_CLUE` | multi_shot | runtime | `exact`; plan có ít nhất hai emitted clues |
| 3 | `LEXICAL_MULTI_SHOT_SEQUENCE` | multi_shot | runtime | `exact`; any exact multi-shot literal trong emitted clue |
| 4 | `PHASE1B_TEMPORAL_ROLE_EVENT` | temporal | runtime | `exact`; `temporal_role=event` |
| 5 | `PHASE1B_TEMPORAL_CONSTRAINT` | temporal | runtime | `exact`; clue có `kind=temporal_marker` |
| 6 | `QUERY_TYPE_TRAKE_EVENT` | temporal | runtime | `exact`; `query_type=trake` và clue role event |
| 7 | `LEXICAL_TEMPORAL_SEQUENCE` | temporal | runtime | `exact`; any exact temporal-sequence literal dưới đây |
| 8 | `LEXICAL_OCR_INFORMATION_BOARD` | ocr | runtime | `exact`; OCR literal family |
| 9 | `LEXICAL_OCR_DISPLAYED_NUMBER` | ocr | runtime | `exact`; OCR literal family |
| 10 | `LEXICAL_OCR_SIGN_NUMBER` | ocr | runtime | `exact`; OCR literal family |
| 11 | `LEXICAL_OCR_LEGEND` | ocr | runtime | `exact`; OCR literal family |
| 12 | `LEXICAL_OCR_ROAD_MARKER` | ocr | runtime | `exact`; OCR literal family |
| 13 | `LEXICAL_OCR_SLIDE_STRUCTURE` | ocr | runtime | `exact`; OCR literal family |
| 14 | `LEXICAL_OCR_PRICE_TEXT_UNSTRUCTURED` | ocr | review-only | q12 unresolved raw-region positive; forbidden in runtime output |
| 15 | `LEXICAL_ASR_INSTRUCTIONAL_SPEECH` | asr | runtime | `exact`; exact ASR literal |
| 16 | `PHASE1B_QUANTITY_CONSTRAINT` | count | runtime | `exact`; clue có `kind=quantity_marker` |
| 17 | `LEXICAL_COUNT_OBJECT_QUANTITY` | count | runtime | `exact`; any closed count literal dưới đây |
| 18 | `LEXICAL_COUNT_OBJECT_QUESTION` | count | runtime | `exact`; exact count-question literal |
| 19 | `LEXICAL_RELATION_SPATIAL` | relation | runtime | `exact`; any closed spatial/layout literal dưới đây |
| 20 | `LEXICAL_COMPARISON_THRESHOLD` | comparison | runtime | `exact`; threshold literal |
| 21 | `LEXICAL_COMPARISON_RANK_ORDER` | comparison | runtime | `exact`; rank-order literal |
| 22 | `PHASE1B_NEGATION_WARNING` | negation | runtime | `exact`; plan warning + clue prefix rule |
| 23 | `QUERY_TYPE_QA` | qa | runtime | `exact`; exact typed `query_type=qa` |
| 24 | `QUERY_TYPE_TRAKE` | trake | runtime | `exact`; exact typed `query_type=trake` |
| 25 | `NO_AUTHORIZED_SIGNAL` | any disabled | runtime | `unknown`; exact disabled representation |
| 26 | `SYNTHETIC_CONTRACT_EXPECTATION` | fixture metadata | synthetic-only | forbidden in runtime output |
| 27 | `HISTORICAL_ARCHITECTURE_STRESS` | fixture metadata | historical-only | forbidden in runtime output |

`SYMBOLIC_RESERVED_NO_CURRENT_AUTHORITY` bị loại vì trùng semantics disabled/unknown với `NO_AUTHORIZED_SIGNAL`. `LEXICAL_TEMPORAL_SEQUENCE` thay vị trí đó để đóng bốn current-year temporal false negatives. Reason count vẫn là 27.

## 7. Exact literal registries

Mỗi string dưới đây match case-sensitive với left/right boundary hợp lệ theo Phase 1B; không match như substring trong token dài hơn.

### Multi-shot

`LEXICAL_MULTI_SHOT_SEQUENCE` fires on one of: `Tiếp theo`, `Cảnh quay tiếp theo`, `Sau vài giây`. Meaning chỉ là multi-clue/cross-shot-capable processing có thể hữu ích; không khẳng định ground-truth shot boundary.

### Temporal

`LEXICAL_TEMPORAL_SEQUENCE` fires on one of:

- `lần lượt chuẩn bị đi qua cầu` — q9 context;
- `trước khi` — q10;
- `khoảnh khắc về đích theo thứ tự` — q11;
- `cảnh quay cuối` — q17 context.

Temporal intent không solve order/first/last. Generic multi-object hoặc punctuation không tạo temporal signal.

### OCR

| Reason | Exact literal set | Current-year binding |
|---|---|---|
| information board | `bảng thông tin` | q4 `sem-001` |
| displayed number | `Con số hiển thị` | q3 `sem-002` |
| sign number | `Con số được ghi trên biển báo` | q9 `sem-002` |
| legend | `bảng chú giải` | q15 `sem-001`, `sem-002` |
| road marker | `cột mốc đường bộ` | q17 `sem-001` |
| slide structure | any of `Slide bài giảng`, `thanh tiêu đề`, `sơ đồ 3 tầng` | q23 `sem-001` |
| price text unresolved | `giá dầu mazut` only in q12 exact raw span `[147,269)` | review-only, no clue |

Không có rule `any number => OCR`. OCR và count có thể coexist.

### ASR

`LEXICAL_ASR_INSTRUCTIONAL_SPEECH` fires only on `giảng giải về`, q22. Nó biểu diễn desired capability; channel execution vẫn unavailable cho tới khi có artifact authority riêng.

### Count

Ngoài exact Phase 1B quantity constraint, `LEXICAL_COUNT_OBJECT_QUANTITY` fires on one of:

`hai nhân viên`, `hai con rồng`, `1 chén nước chấm`, `2 miếng ớt`, `hai người`, `hai chiếc cột`, `Ba người`, `2 người`, `3 ổ bánh mì`, `sơ đồ 3 tầng`, `2 khối hộp`, `1 khối hộp`, `Hai bạn học sinh`.

`LEXICAL_COUNT_OBJECT_QUESTION` fires only on `bao nhiêu vị trí`. Không dùng generic digit/number/count-word rule. Visible printed number không tự động là object count.

### Relation và comparison

Relation v1 được cố ý giới hạn ở exact spatial/layout/directional/containment signal, không phải mọi multi-object query hoặc generic predicate. `LEXICAL_RELATION_SPATIAL` fires on one of:

`xếp thành hàng`, `phía trước`, `Bên phải`, `đứng cạnh`, `trong nồi`, `trong rổ lưới`, `bên cạnh`, `ở giữa`, `bên phải`, `xung quanh`, `vào giữa`, `bên trái`, `từ trái sang phải`, `phía bên trái`, `trên cùng`, `đi sau`, `sau lưng`, `về hướng`, `phía sau`, `trên đỉnh cột`, `kế bên`, `phía trên`, `Bên dưới`, `trỏ xuống`, `được bao bởi`, `chính giữa`.

Comparison giữ riêng:

- `LEXICAL_COMPARISON_THRESHOLD`: `hơn 5 người`;
- `LEXICAL_COMPARISON_RANK_ORDER`: `thứ tự nhất, nhì, ba`.

Một clue có thể có cả relation và comparison nếu cả hai exact rules match.

### Negation, QA, TRAKE, symbolic

- Negation fires chỉ khi Phase 1B plan có `UNSUPPORTED_NEGATION_SCOPE` **và** exact clue bắt đầu bằng token-boundary `Không tính`.
- QA fires chỉ từ exact typed `query_type=qa`; question mark không đủ.
- TRAKE fires chỉ từ exact typed `query_type=trake`; OLD `E:` syntax không cấp authority.
- Symbolic thuộc ontology nhưng không có current-year positive runtime rule. Disabled record dùng `NO_AUTHORIZED_SIGNAL`; denominator 0 là unresolved, không phải 0% FN.

## 8. Phase 1B input/status mapping

Input trước tiên phải pass exact Phase 1B validation và canonical-digest recomputation. Invalid/tampered input bị reject, không sidecar bytes/digest và không repair.

Status precedence: invalid/tampered → reject; valid `failed` → `source_failed`; detector exception trên valid nonfailed source → `detector_failed`; còn lại map theo source status.

| Phase 1B input | Runtime behavior | Sidecar status | Exact warning array |
|---|---|---|---|
| valid `complete` | classify typed plan + mọi emitted clue | `complete` | `[]` |
| valid `partial` | classify typed plan + emitted clues only; không parse unresolved region | `partial` | `["SOURCE_PLAN_PARTIAL"]` |
| valid `raw_only` | classify typed plan signals; no clue set | `raw_only` | `["NO_SEMANTIC_CLUES"]` |
| valid `failed` | no intent records | `source_failed` | `["SOURCE_PLAN_FAILED"]` |
| detector internal failure | no trusted intent records | `detector_failed` | `["DETECTOR_FAILURE_INTENTS_IGNORED"]` |

Closed warning order chính là thứ tự bốn codes trong bảng. `SOURCE_PLAN_PARTIAL` không giả định mọi partial plan có unstructured suffix; nó chỉ nói coverage bị giới hạn ở exact emitted clues.

## 9. Canonical serialization và digest

Runtime envelope dùng canonical JSON: UTF-8, no BOM, `sort_keys=True`, separators `(',',':')`, `ensure_ascii=False`, `allow_nan=False`, không trailing whitespace/newline. Arrays dùng exact intent/reason/clue/warning order đã khóa. `canonical_digest` là lowercase SHA-256 của canonical top-level object sau khi loại **chỉ** field `canonical_digest`; mọi semantic field còn lại được bind. Timestamp, path, host, rationale và fixture metadata không tồn tại trong runtime payload.

Human-reviewed JSONL candidate dùng policy riêng: một compact sorted-key JSON object mỗi line, UTF-8/no BOM, LF-only, không blank/comment, và có một final LF. Row order là `P1C-C001..C041`, `P1C-U001`, `P1C-E001..E018`, `P1C-H001..H004`. Candidate labels là positive/unresolved review projection; implementation fixture sau freeze phải expand successful sidecar states sang fixed 4/8 representation.

```text
HUMAN_REVIEWED_INTENT_JSONL_SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
HUMAN_REVIEWED_INTENT_JSONL_GIT_BLOB=3cdb9f9585ca328d94c7828eb77856252daa89f4
JSONL_BYTE_LENGTH=102528
JSONL_LF_COUNT=64
JSONL_CRLF_COUNT=0
JSONL_FINAL_LF=true
CANDIDATE_NOT_FROZEN=true
```

Do `core.autocrlf=true` và chưa có narrow `.gitattributes`, freeze action phải hash exact Git blob bytes (`git cat-file blob`/equivalent), không tin một default checkout đã rewrite EOL. Đây là P2 hygiene; phiên này không sửa `.gitattributes`.

## 10. Current-year human label audit

```text
CURRENT_YEAR_RAW_QUERY_COUNT=25
CURRENT_YEAR_UNIQUE_QUERY_COUNT=24
CURRENT_YEAR_PHASE1B_VALID_PLAN_COUNT=25
CURRENT_YEAR_PHASE1B_COMPLETE_COUNT=19
CURRENT_YEAR_PHASE1B_PARTIAL_COUNT=6
CURRENT_YEAR_PHASE1B_RAW_ONLY_COUNT=0
CURRENT_YEAR_PHASE1B_FAILED_COUNT=0
CURRENT_YEAR_SEMANTIC_CLUE_COUNT=41
CURRENT_YEAR_HUMAN_REVIEWED_LABEL_ROW_COUNT=42
CURRENT_YEAR_UNRESOLVED_LABEL_COUNT=1
```

30 clue rows được approve unchanged, 11 clue rows được modify/approve, và q12 unresolved row được human-confirmed positive/unresolved. Không row nào bị drop khỏi denominator.

| Intent | Human-positive rows | Positive plans where plan-scoped |
|---|---:|---:|
| visual | 41 | N/A |
| multi_shot | 34 | 18 |
| temporal | 32 | N/A |
| ocr | 8 | N/A; gồm 1 unresolved non-clue q12 |
| asr | 1 | N/A |
| count | 13 | N/A |
| relation | 22 | N/A |
| comparison | 2 | N/A |
| negation | 1 | N/A |
| qa | 8 | 4 |
| trake | 3 | 1 |
| symbolic | 0 | 0 |

Modified/approved rows:

- relation added: `P1C-C006` q4, `P1C-C010` q6, `P1C-C011` q7, `P1C-C031` q19;
- temporal added: `P1C-C015` q9, `P1C-C017` q10, `P1C-C018` q11, `P1C-C028` q17;
- count added: `P1C-C025` q16, `P1C-C031` q19, `P1C-C032` q20, `P1C-C041` q25.

Không current-year row nào bị reject. 30 remaining clue rows là `HUMAN_APPROVED`; 11 rows trên là `HUMAN_MODIFIED_APPROVED`; q12 là `HUMAN_UNRESOLVED`. Tất cả vẫn `current_year_gt=false` vì action freeze/human lock chưa diễn ra.

## 11. Exact q12 OCR decision

```text
Q12_OCR_AUTHORITY=HUMAN_POSITIVE_UNRESOLVED_COVERAGE_OPTION_A
Q12_SOURCE_SPAN=[147,269)
Q12_RUNTIME_CLUE_BINDING=NONE
Q12_FAKE_CLUE_CREATED=false
Q12_REMAINS_IN_FN_DENOMINATOR=true
```

Human xác nhận exact suffix có `giá dầu mazut` và OCR may be useful. Phase 1B dừng đúng tại H001, nên Phase 1C không được tạo fake clue, plan-level OCR signal hoặc detached raw-region parser. Review row giữ `candidate_positive=true`, `human_unresolved`, detector outcome `UNRESOLVED_NO_SEMANTIC_CLUE`. Raw baseline giảm recall risk nhưng không xóa FN.

## 12. False-negative gate và simulation

Gate dùng only human-reviewed current-year positives. Mỗi positive phải là TP hoặc FN; missing/unresolved không được drop. Human absences không được coi là negative vì `enabled=false` không prove absence; do đó FP gate hiện là `UNRESOLVED_NO_AUTHORIZED_NEGATIVE_DENOMINATOR` và mọi later optional-cost delta vẫn phải report.

Exact v1 gate:

1. `visual`, `multi_shot`, `temporal`, `asr`, `count`, `relation`, `comparison`, `negation`, `qa`, `trake`: required `FN=0` trên reviewed current-year positives.
2. `ocr`: cho phép đúng một known unresolved FN là `P1C-U001` q12; required `FN<=1`, no other OCR FN, denominator cố định 8.
3. `symbolic`: denominator 0 → `UNRESOLVED_NOT_ZERO_ERROR`; không tính rate 0%.
4. Bất kỳ denominator shrink, new FN hoặc raw-baseline pruning nào đều fail gate.

| Intent | Human positive | Simulated detected | FN | FN rate | Known unresolved |
|---|---:|---:|---:|---:|---|
| visual | 41 | 41 | 0 | 0.0% | 0 |
| multi_shot | 34 | 34 | 0 | 0.0% | 0 |
| temporal | 32 | 32 | 0 | 0.0% | 0 |
| ocr | 8 | 7 | 1 | 12.5% | q12 `P1C-U001` |
| asr | 1 | 1 | 0 | 0.0% | 0 |
| count | 13 | 13 | 0 | 0.0% | 0 |
| relation | 22 | 22 | 0 | 0.0% | 0 |
| comparison | 2 | 2 | 0 | 0.0% | 0 |
| negation | 1 | 1 | 0 | 0.0% | 0 |
| qa | 8 | 8 | 0 | 0.0% | 0 |
| trake | 3 | 3 | 0 | 0.0% | 0 |
| symbolic | 0 | 0 | 0 | N/A | `UNRESOLVED_NOT_ZERO_ERROR` |

## 13. Synthetic/historical separation

```text
SYNTHETIC_FIXTURE_COUNT=18
HISTORICAL_REFERENCE_FIXTURE_COUNT=4
OLD_AUTHORITY_SEPARATION_PRESERVED=true
CURRENT_YEAR_R2_R3_AUTHORITY_CLAIMED=false
```

18 synthetic rows giữ `synthetic_contract` authority. `P1C-E010` dùng canonical disabled symbolic reason `NO_AUTHORIZED_SIGNAL`; `P1C-E011` raw-only typed TRAKE giữ plan signal. Bốn historical rows chỉ là `historical_reference_only`: clue/plan scope đã được tách đúng, mọi architecture-stress record `enabled=false`, `confidence=unknown`, không cấp lexical/runtime/current-year authority và không vào denominator.

## 14. Future implementation allowlist và freeze procedure

Sau một action riêng pin exact authority commit/hash và human lock, future Phase 1C implementation chỉ được phép tối đa bốn path:

1. `backend/aic/search_v2/capability_intents.py`
2. `backend/aic/search_v2/__init__.py`
3. `tests/test_aic_search_v2_capability_intents.py`
4. `tests/fixtures/aic_search_v2_phase1c_intents_v1.jsonl`

`backend/aic/search_v2/query_plan.py` không nằm allowlist mặc định. Không service/API/workspace/frontend/OCR loader/ASR/retrieval/ranking/runtime wiring. Candidate docs JSONL không được runtime/test consume trực tiếp.

Freeze sequence: pin human-review commit → verify exact Git-blob SHA-256 and LF policy → independent authority check nếu human yêu cầu → set human lock in a separate authorized action → promote exact frozen bytes → implement pure/offline. Registry change sau lock cần new schema/detector version và new label gate.

## 15. Human-review verdict

Tất cả D001–D020 đã có explicit `APPROVE` hoặc `MODIFY`; không decision material nào deferred. Exact schema, scope, fixed disabled representation, confidence, reasons, warnings, source status, ordering, canonical bytes/digest và q12/FN policy đã deterministic cho authority-covered input.

```text
D001_D020_REVIEW_COMPLETE=true
C3_ONTOLOGY_LOCK_CANDIDATE=true
SIDECAR_SCHEMA_DETERMINISTIC=true
PLAN_CLUE_SCOPE_DETERMINISTIC=true
CONFIDENCE_ENUM_DETERMINISTIC=true
REASON_REGISTRY_DETERMINISTIC=true
ENABLED_ABSENCE_UNKNOWN_SEMANTICS_DETERMINISTIC=true
CANONICAL_SERIALIZATION_DETERMINISTIC=true
CANONICAL_DIGEST_DETERMINISTIC=true
FALSE_NEGATIVE_GATE_DECIDED=true
ALL_CURRENT_YEAR_LABELS_REVIEWED=true
READY_FOR_PHASE_1C_AUTHORITY_FREEZE=true
READY_FOR_PHASE_1C_IMPLEMENTATION=false
```

Remaining P2 only: checkout EOL hygiene for hashed JSONL. No P0/P1 authority ambiguity remains.
