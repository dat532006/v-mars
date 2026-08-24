# AIC Search V2 Phase 1B Authority Packet — DRAFT — 2026-08-24

> **Trạng thái:** `DRAFT / CANDIDATE / UNREVIEWED`
> **Không phải authority đã khóa. Không phải implementation ticket.**

## 1. Executive status

```text
AUTHORITY_PACKET_DRAFTED=true
FIXTURE_CANDIDATES_CREATED=true
HUMAN_APPROVAL_COMPLETE=false
PHASE_1B_AUTHORITY_LOCKED=false
PHASE_1B_EXECUTABLE=false
RAW_CORE_REPLAY=NOT_APPLICABLE_AUTHORITY_ONLY
PRODUCTION_ORDER_REPLAY=NOT_APPLICABLE_AUTHORITY_ONLY
BENCHMARK=NOT_APPLICABLE_AUTHORITY_ONLY
```

Packet này đề xuất contract nhỏ nhất để human review. Mọi enum, rule, fixture và allowlist mới bên dưới đều là **RECOMMENDED**, chưa phải **APPROVED**. Không có source code, test, API, frontend, runtime, ranking, OCR hoặc default nào được sửa trong phiên authority-design này.

## 2. Exact base SHA và state đã ghi nhận

```text
AUTHORITY_WORKTREE=C:\Users\Admin\Code\AI Challenge-search-v2-phase1b-authority
BRANCH=codex/search-v2-phase1b-authority
HEAD_BEFORE_ARTIFACTS=90455e5facc88c12bfc78d303391a628c57270c8
STATUS_BEFORE_ARTIFACTS=clean
PHASE1A_BASE_SHA=90455e5facc88c12bfc78d303391a628c57270c8
MERGE_BASE_IS_ANCESTOR=true
EXACT_BASE_AT_START=true
PHASE_1B_AUTHORITY_BASE_DRIFT=false
```

Primary worktree `C:/Users/Admin/Code/AI Challenge` ở nhánh `Cuong/aic-prelim-r1`, HEAD `0cf6576e2241d882acd00d087f3be88281dbbe75`, behind upstream 43 và có sẵn 2 tracked modifications cùng nhiều untracked user artifacts. Trước khi tạo worktree authority, porcelain snapshot có 9.216 entries, SHA-256 `5b16211432820348680308d18ce2c6aff9aa4c9bba82d727ba1d8bae3da87869`. Primary worktree chỉ được đọc; không checkout/reset/clean/stash/rebase/merge hoặc ghi file tại đó.

## 3. Evidence và source hierarchy

Thứ tự áp dụng khi có mâu thuẫn:

1. code và test tại exact base `90455e5f...`;
2. executable Phase 1A contracts đã independently verified;
3. reviewed Search V2 plan ngày 2026-08-24;
4. independent plan review;
5. query files/manifest hiện có;
6. architecture/gap/historical reports;
7. inference, luôn ghi nhãn.

Nguồn đã đọc đầy đủ gồm năm tài liệu bắt buộc, `backend/aic/search_v2/query_plan.py`, `tests/test_aic_search_v2_query_plan.py`, bốn bộ `R1_OLD/R2_OLD/R3_OLD/R1_NEW`, `backend/aic/query_intake.py`, 25 file BTC R1_NEW và `data/eval/manifest_r1.jsonl`.

Dataset authority cho packet này được correction như sau:

1. **Tier A — CURRENT-YEAR CORE CANDIDATES:** chỉ `R1_NEW`; vẫn `CANDIDATE / UNREVIEWED`, không phải frozen GT.
2. **Tier B — SYNTHETIC CONTRACT EDGES:** chỉ kiểm exact-text/Unicode/span/hash/determinism/fallback; `current_year_gt=false`.
3. **Tier C — HISTORICAL REFERENCE:** `R1_OLD/R2_OLD/R3_OLD` chỉ `architecture_stress_test_only`, `current_year_gt=false`; không tham gia current-year denominator, parser accuracy hoặc promotion authority.

Không suy current-year R2/R3 distribution từ OLD. Rule chỉ được OLD gợi ý phải mang nhãn `HISTORICAL_HYPOTHESIS` và không nằm trong minimal parser nếu chưa có human/current-year authority.

Các conflict không được tự hòa giải:

- Phase 1A validator khóa `schema_version=1`, `structurer_version=raw-envelope-v1`, một clue `raw-1`, exact field set và digest. Thêm semantic fields trực tiếp mà vẫn gọi schema v1 sẽ vi phạm code authority.
- `query-p1-16-trake.txt` tại `docs/De_Thi/...` có SHA `637623...`, khớp `manifest_r1.jsonl`, nhưng bản `runs/d1/btc_src` có dấu `:` sau E-label và SHA `87075f...`. Manifest còn có `context_is_event=true`. Candidate fixture vì vậy chủ động `raw_only` cho tới khi human quyết định policy/input authority.
- R1/R2/R3 cũ chỉ có consolidated report, không có intake byte-lineage SHA cho từng query. Các fixture đó để `source_sha256=null`, `source_sha_authority_status=unresolved`; `text_utf8_sha256` chỉ bảo vệ excerpt trong fixture.
- R2 q3=q4 và R1_NEW q8=q14 là duplicate text; candidate set không dùng bản duplicate để tăng coverage. R1_OLD thiếu q3/q21 và không được synthesize.

## 4. Mục đích Phase 1B

Phase 1B là **lossless semantic structurer** thuần, deterministic và offline-testable. Nó nhận một Phase 1A envelope hợp lệ, giữ nguyên raw source lineage và đề xuất zero hoặc nhiều semantic clues là exact source slices. Nó chỉ biểu diễn surface structure đủ chắc chắn; không giải query và không quyết định retrieval modality.

Target candidate:

```text
validated Phase 1A raw envelope
  -> retain exact raw-1 and Phase 1A digest
  -> bounded deterministic surface rules
  -> zero or more exact semantic clues
  -> ambiguity/unsupported input => partial/raw_only/failed with stable warnings
```

## 5. Phase 1B non-goals

Không thuộc Phase 1B:

- capability intents/router hoặc arm/channel selection;
- retrieval, OCR/ASR adapter, fusion, ranking, RRF, video aggregation;
- temporal matcher/solver, count/relation/comparison verifier;
- QA/TRAKE solver, Evidence Bundle, VLM/LLM/model/network call;
- API/frontend/workspace/snapshot/Machine LOCK wiring;
- normalization, translation, paraphrase, synonym expansion;
- benchmark quality/promotion/default change.

## 6. Quan hệ với Phase 1A và raw-1

**P1B-D001 — RECOMMENDED, HUMAN DECISION REQUIRED:** tạo `QueryPlanEnvelopeV2` bọc exact Phase 1A record thay vì mutating schema v1.

```json
{
  "schema_version": 2,
  "base_plan": "<exact validated Phase 1A record including raw-1 and digest>",
  "semantic_structure_version": "lossless-semantic-v1",
  "status": "complete|partial|raw_only|failed",
  "raw_only": false,
  "semantic_clues": [],
  "warnings": [],
  "canonical_digest": "sha256(canonical payload excluding this field)"
}
```

Candidate answers to the mandatory relationship questions:

1. `raw-1` always remains available inside `base_plan.clues`.
2. Semantic clues never replace or delete `raw-1`.
3. `raw-1` is distinct from `semantic_clues`; it is not copied into that list.
4. Semantic clue IDs are deterministic `sem-001`, `sem-002`, ... by source order.
5. A valid plan may contain zero semantic clues.
6. Expected failures remain raw-only; an unexpected exception boundary may return the original validated Phase 1A envelope unchanged.
7. Partial success emits `status=partial`, at least one semantic clue, stable warnings, and retains raw-1.
8. Semantic clues are ordered by `(source_span_start, source_span_end, clue_id)`.
9. Semantic clues may not overlap in candidate v1.
10. Identical clue text at different source spans remains two clues with different source-order IDs.

`raw_only` is derived: `true` exactly for `status in {raw_only, failed}`; `false` for `complete|partial`. It never means the raw baseline is absent.

## 7. Source-span contract

Inherited without change:

```text
span_unit=unicode_codepoint_v1
indexing=Python Unicode code points
base=0
interval=half-open [start,end)
normalization_before_indexing=none
source_text[start:end] == clue_text
excerpt_sha256=SHA256(UTF8(clue_text))
```

Không dùng UTF-8 bytes, JS UTF-16 units hoặc grapheme clusters. CRLF, whitespace, combining marks, non-BMP code points và punctuation được giữ nguyên. Semantic clue không chứng minh được exact slice thì không được emit.

## 8. Deterministic segmentation rule set — CANDIDATE

Rules chạy đúng thứ tự; rule trước có quyền fail/stop rule sau.

### P1B-R000 — Base validation gate

- **Description:** chỉ nhận exact valid Phase 1A complete envelope.
- **Precondition:** v1 schema/unit/version/digest/raw-1 đều pass existing validator.
- **Output:** tiếp tục; nếu không, `failed`, zero semantic clues, stable warning.
- **Span:** không tạo span.
- **Ambiguity:** fail closed, không repair/digest lại.
- **Example:** valid R1_NEW source envelope.
- **Counterexample:** source hash shape sai hoặc raw clue không full-source.

### P1B-R001 — Hard ambiguity stop

- **Description:** phát hiện surface patterns nằm ngoài grammar nhỏ: negation/exclusion, unresolved pronoun/coreference, symbolic arrows/placeholders, complex comparison, nested ambiguous scope.
- **Precondition:** exact literal detector trong versioned allowlist; không model/NLP inference.
- **Output:** `raw_only`, hoặc `partial` chỉ khi một prefix độc lập đã được R002/R003 chứng minh trước ambiguity; stable warnings.
- **Span:** semantic clues đã emit trước điểm stop vẫn phải exact; suffix ở raw-1.
- **Ambiguity:** không resume segmentation sau vùng ambiguous trong v1.
- **Examples:** P1B-C006 partial; P1B-C008/C009/C011 raw-only.
- **Counterexample:** từ `không` nằm trong một proper name chưa có fixture authority — HUMAN DECISION REQUIRED trước khi mở detector rộng.

### P1B-R002 — Whole-source single clue

- **Description:** một scene/static description không có approved hard boundary hoặc risk trigger trở thành một semantic clue nguyên nguồn.
- **Precondition:** non-empty KIS/QA source; không TRAKE label; không ambiguity trigger; không approved sentence transition split.
- **Output:** `sem-001=exact_source_text`, `temporal_role=none` hoặc `event` nếu literal event rule xác định.
- **Span:** `[0,len(source_text))`.
- **Ambiguity:** nếu có nhiều cách tách, không dùng rule này để che ambiguity; chuyển R001/raw-only.
- **Example:** P1B-C001, P1B-C002.
- **Counterexample:** P1B-C011 có các referent phụ thuộc qua nhiều dòng.

### P1B-R003 — Explicit sentence transition blocks

- **Description:** tách tại sentence boundary chỉ khi block kế tiếp có approved literal transition marker, hoặc block cuối là terminal QA sentence.
- **Precondition:** exact punctuation/newline boundary; marker thuộc versioned list; không abbreviation/nested-scope conflict.
- **Output:** exact sentence blocks; dấu câu nằm trong clue, separator whitespace/newline không nằm trong clue.
- **Span:** source order, non-overlap.
- **Ambiguity:** không tách comma/coordination nội bộ; ambiguous linkage => partial/raw-only.
- **Examples:** P1B-C003, C004, C005, C010.
- **Counterexample:** P1B-C006 `Trước đó` + `của họ` không được force-link.

### P1B-R004 — Explicit TRAKE labelled lines — HISTORICAL_HYPOTHESIS

- **Description:** pattern `E1:`...`En:` xuất hiện trong OLD; giữ lại chỉ để stress-test kiến trúc.
- **Precondition:** chưa có current-year authority đủ để activate. R1_NEW q16 dùng E-label không dấu `:` ở source authority và còn có external `context_is_event` policy.
- **Output hiện tại:** minimal parser trả `raw_only` + `HISTORICAL_PATTERN_NOT_AUTHORIZED` cho OLD reference; R1_NEW q16 trả `raw_only` + `EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED`.
- **Span giả thuyết:** full exact line, không gồm separator, chỉ nếu human duyệt một version sau.
- **Ambiguity:** không renumber, không tự quyết context là event.
- **Historical example:** P1B-H001/H003.
- **Current-year counterexample:** P1B-C007.

R004 không phải rule được đề xuất lock trong Phase 1B minimal v1. Nó là **P1B-D011, HUMAN DECISION REQUIRED**.

### P1B-R005 — Literal marker constraints

- **Description:** gắn exact literal surface markers vào clue đã được emit; không tạo clue mới và không giải semantics.
- **Precondition:** marker nằm hoàn toàn trong clue và thuộc frozen operator allowlist.
- **Output:** canonical constraint record theo mục 12.
- **Span:** exact marker span; constraints source-ordered, non-overlap.
- **Ambiguity:** marker có scope/target không chắc => không emit constraint; plan partial/raw-only.
- **Examples current-year:** `bắt đầu`, `Sau đó`, `kết thúc`, `4 sản phẩm`.
- **Counterexamples:** negation exclusion, relation/comparison, free-form named entity.

`sequence_label` và `approx_gap_marker` chỉ xuất hiện trong OLD examples hiện có, nên vẫn là `HISTORICAL_HYPOTHESIS`, không được R005 emit trong minimal v1.

## 9. Ambiguity và fallback policy

| Trường hợp | Giữ lại | Status | Warning candidate | raw-1 |
|---|---|---|---|---|
| Không có rule hữu ích nhưng input hợp lệ | toàn bộ raw | `raw_only` | `NO_AUTHORIZED_SEGMENTATION` | luôn có |
| Prefix chắc chắn, suffix ambiguous | prefix clues + raw | `partial` | `UNSTRUCTURED_SUFFIX` + nguyên nhân | luôn có |
| Coordinated phrase có nhiều scope | raw | `raw_only` | `AMBIGUOUS_COORDINATION` | luôn có |
| Pronoun/coreference | raw hoặc prefix-only | `raw_only|partial` | `UNRESOLVED_COREFERENCE` | luôn có |
| Negation/exclusion | raw | `raw_only` | `UNSUPPORTED_NEGATION_SCOPE` | luôn có |
| Temporal linkage đảo/không rõ | raw hoặc prefix-only | `raw_only|partial` | `AMBIGUOUS_TEMPORAL_LINK` | luôn có |
| Nested clause/multiple boundaries | raw | `raw_only` | `AMBIGUOUS_CLAUSE_BOUNDARY` | luôn có |
| Symbolic arrows/placeholders | raw | `raw_only` | `UNSUPPORTED_SYMBOLIC_STRUCTURE` | luôn có |
| E-label/policy chưa có current-year authority | raw | `raw_only` | `EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED` hoặc `HISTORICAL_PATTERN_NOT_AUTHORIZED` | luôn có |
| Invalid Phase 1A base | original v1 record | `failed` if a v2 record can be built | `INVALID_BASE_PLAN` | original raw-1 |
| Unexpected exception | original v1 record | caller-visible fallback | `STRUCTURER_FAILURE` in diagnostics | original raw-1 |

Empty/whitespace source đã là Phase 1A failed plan và không phải valid Phase 1B input. Partial không được silently gọi complete. Không có warning nào được dùng để suppress raw-1.

## 10. Semantic clue schema — CANDIDATE

```json
{
  "clue_id": "sem-001",
  "clue_text": "<exact substring>",
  "source_span": [0, 42],
  "excerpt_sha256": "<sha256 utf8 clue_text>",
  "required": true,
  "temporal_role": "none|context|event",
  "constraints": [],
  "parser_confidence": "rule_exact",
  "warnings": []
}
```

Runtime schema ở trên khác fixture metadata. JSONL candidate dùng flattened `source_span_start/end` để reviewer/validator dễ kiểm; `fixture_id`, dataset, rationale, source-reference và human-review status **không** phải runtime Query Plan fields.

## 11. `temporal_role` proposal

| Member | Semantics | Source pattern | Structural hay retrieval | Example | Ambiguity rule |
|---|---|---|---|---|---|
| `none` | Không gán vai trò temporal | static scene hoặc terminal QA text | structural | P1B-C001/C004 clue 2 | Không suy intent từ noun/action |
| `context` | Exact metadata/preamble sentence trước một event block đã có current-year evidence | explicit metadata sentence | structural | P1B-C010 clue 1 | `context_is_event` bên ngoài source => raw-only |
| `event` | Exact source block mô tả một event trong approved split | E-line hoặc explicit start/after/end block | structural | P1B-C003/C005 | Không có nghĩa matcher đã prove thứ tự |

Không đề xuất BEFORE/AFTER/FIRST/LAST làm `temporal_role`; đó là marker constraints ở Phase 1B và typed temporal relation/matcher ở phase sau. Enum này là **P1B-D004, HUMAN DECISION REQUIRED**.

## 12. Canonical `constraints` proposal

`constraints` là ordered list các typed literal records, không phải knowledge graph:

```json
{
  "constraint_id": "sem-001-k001",
  "kind": "temporal_marker|quantity_marker",
  "operator": "<kind-specific enum>",
  "value_text": "<exact source substring>",
  "source_span": [10, 17],
  "excerpt_sha256": "<sha256 utf8 value_text>"
}
```

Tất cả fields bắt buộc. Record nested trong parent clue; span phải nằm trong clue, exact-slice/hash phải pass. Sort theo source span rồi ID. Duplicate literal ở hai spans giữ thành hai records. Candidate v1 không cho constraint overlap.

Kind/operator allowlist được đề xuất:

- `temporal_marker`: `start_marker`, `end_marker`, `after_marker`, `next_marker`, `last_marker`;
- `quantity_marker`: `literal` — không parse numeric value, range hoặc units;

`before_marker` được evidenced bởi current-year P1B-C006 nhưng **chưa** vào allowlist vì target/coreference chưa chắc; đây là P1B-D005. `sequence_label` và `approx_gap_marker` chỉ là historical hypotheses từ P1B-H001/H005. Relation, comparison, attribute, named entity, negation, OCR, answer, verifier state và normalized value đều chờ phase/authority sau.

## 13. `parser_confidence` proposal

Giữ field mà reviewed plan yêu cầu, nhưng không giả probability:

```text
type=closed string enum
allowed_v1={rule_exact}
meaning=approved deterministic rule matched and clue/span invariants passed
not_meaning=semantic truth, retrieval relevance, calibrated probability
```

Ambiguous clue không nhận confidence thấp; nó không được emit. `parser_confidence` không điều khiển fallback độc lập, không suppress raw-1 và được serialize như exact string. Mở thêm enum chỉ bằng schema/version + fixture authority mới. Alternative là bỏ field hoàn toàn; numeric 0..1 bị reject trong recommendation vì không có calibration authority. Đây là **P1B-D006, HUMAN DECISION REQUIRED**.

## 14. `required` semantics

- Candidate v1 chỉ cho `required=true` đối với semantic clue đã emit.
- Nghĩa: clue là một phần source-semantic cần giữ trong accepted parse; không phải execution guarantee, arm budget hoặc mandatory retrieval channel.
- Optional clues không được đề xuất ở Phase 1B; ambiguity không được biến thành `required=false` để né fallback.
- Coordination chỉ được giữ nguyên trong một clue hoặc raw-only; không tự biến mỗi noun phrase thành required clue.
- raw-1 tiếp tục `required=true` theo Phase 1A nhưng nằm ngoài semantic list.

Đây là **P1B-D007, HUMAN DECISION REQUIRED**.

## 15. Clue ID, order, duplicate và overlap policy

Candidate policy:

- `raw-1` giữ nguyên trong `base_plan`; semantic IDs là `sem-001`, `sem-002`, ... theo source order.
- Không UUID, random, timestamp hoặc contest numbering được suy đoán.
- Cùng exact source + `semantic_structure_version` phải tạo cùng IDs/order/digest.
- Hai clues có cùng text nhưng khác spans vẫn là hai records; P1B-E006 kiểm contract này.
- Semantic clues v1 không overlap; equality ở boundary được phép. Constraint phải nằm trong parent clue và không overlap constraint khác.
- Tie-break canonical: `(source_span_start, source_span_end, clue_id)`; constraint tương tự.
- Rule/version change có thể đổi IDs và bắt buộc đổi plan digest; không cố giữ ID xuyên version bằng heuristic.

Đây là P1B-D008 (ID/order/duplicate) và P1B-D009 (overlap), đều `HUMAN_DECISION_REQUIRED`.

## 16. Plan versioning và digest semantics

Recommendation:

1. Không mở rộng in-place Phase 1A `schema_version=1` vì exact validator hiện reject extra fields.
2. Phase 1B tạo wrapper `schema_version=2`; `base_plan` là exact validated Phase 1A serialized record, bao gồm `structurer_version=raw-envelope-v1` và `canonical_digest` gốc.
3. `semantic_structure_version=lossless-semantic-v1` version toàn bộ rule order, marker allowlist, warnings, status semantics và serialization.
4. V2 `canonical_digest` là SHA-256 của compact UTF-8 canonical JSON, sorted object keys, `ensure_ascii=false`, loại duy nhất field V2 `canonical_digest`.
5. Digest V2 bind toàn bộ `base_plan`, semantic version/status/raw_only/clues/warnings. Bất kỳ thay đổi semantic hoặc source lineage đều đổi digest.
6. V2 không mutate V1 object; cùng V1 record và version phải cho bytes/digest giống nhau.

Alternative mở rộng schema v1 hoặc flatten/copy source fields có migration/drift risk cao hơn và chỉ được dùng nếu human sửa decision P1B-D001.

## 17. `source_sha256` và `excerpt_sha256`

- `base_plan.source_sha256` được preserve byte-for-byte; Phase 1B không recompute hoặc replace nó từ decoded text.
- Nó là intake/byte-lineage authority, không phải assertion rằng `SHA256(UTF8(source_text))` luôn bằng nó.
- Semantic clue `excerpt_sha256` luôn là `SHA256(UTF8(exact clue_text))`.
- Constraint `excerpt_sha256` tương tự trên exact `value_text`.
- Fixture `text_utf8_sha256` là machine-derived integrity cho decoded fixture text, không thay thế runtime `source_sha256`.
- R1_NEW source SHA được bind từ actual current-year query file/manifest. OLD references có `source_sha256=null`; synthetic source SHA mang status `derived_for_fixture_only` và không phải contest lineage.

## 18. Fixture selection methodology và authority tiers

Candidate set chọn theo structural coverage, không theo số lượng hoặc frequency prediction. Current-year coverage chỉ đến từ `R1_NEW`; duplicate q14 của q8 không được dùng tăng mẫu số.

```text
CURRENT_YEAR_CORE_FIXTURE_COUNT=11
SYNTHETIC_CONTRACT_FIXTURE_COUNT=6
HISTORICAL_REFERENCE_FIXTURE_COUNT=6
TOTAL_FIXTURE_RECORD_COUNT=23
UNRESOLVED_FIXTURE_COUNT=11
```

`UNRESOLVED_FIXTURE_COUNT=11` là union của: 5 current-year candidate `partial|raw_only` và 6 historical references bị giữ `raw_only` vì không có current-year authority. Synthetic edges không nằm trong contest denominator. Không aggregate 17 real-query records thành current-year accuracy denominator.

Mỗi JSONL record tách fixture metadata khỏi runtime schema, có exact text, source authority status, expected status/raw-only/clues/warnings, review state, rationale, ambiguity và source reference. Tất cả bắt đầu `CANDIDATE_UNREVIEWED` / `UNREVIEWED`.

## 19. CURRENT-YEAR CORE candidate fixtures — R1_NEW only

| Fixture | Query | Coverage | Candidate result | Review risk |
|---|---|---|---|---|
| P1B-C001 | p1-25 KIS | simple single scene | complete, one exact clue | low |
| P1B-C002 | p1-1 KIS | simultaneous attributes + literal quantities | complete, one exact clue | quantity marker scope |
| P1B-C003 | p1-2 KIS | start/after/next multi-shot wording | complete, two exact clues | comma-internal event remains grouped |
| P1B-C004 | p1-3 QA | visual context + terminal OCR-style question | complete, two exact clues | no OCR routing/answer solving |
| P1B-C005 | p1-5 KIS | explicit start/end | complete, two exact clues | none beyond marker approval |
| P1B-C006 | p1-12 KIS | quantity + BEFORE wording + OCR suffix | partial, prefix only | reversed chronology + coreference |
| P1B-C007 | p1-16 TRAKE | current-year E-label/context policy conflict | raw-only | manifest policy/input byte drift |
| P1B-C008 | p1-15 QA | exclusion/negation | raw-only | negation scope |
| P1B-C009 | p1-20 KIS | pronoun/group linkage | raw-only | coreference |
| P1B-C010 | p1-24 KIS | context + first/next sequence | complete, three exact clues | internal product order retained |
| P1B-C011 | p1-8 KIS | multiline dependent paragraphs | raw-only | multiple referents/scope |

Các rows này là current-year **candidates**, chưa phải GT/frozen labels và chưa thể dùng báo parser accuracy trước human approval.

## 20. Synthetic và historical fixture summaries

### Tier B — synthetic contract edges

| Fixtures | Coverage | Authority |
|---|---|---|
| P1B-E001/E002 | precomposed vs combining Unicode | pure contract only; not contest GT |
| P1B-E003 | emoji/non-BMP code-point span | pure contract only; not contest GT |
| P1B-E004 | CRLF + deterministic transition split | pure contract only; not contest GT |
| P1B-E005 | leading/trailing whitespace | pure contract only; not contest GT |
| P1B-E006 | identical substrings at different spans | pure contract only; not contest GT |

### Tier C — historical reference, architecture stress only

| Fixture | OLD source | Historical pattern | Current candidate behavior |
|---|---|---|---|
| P1B-H001 | R3_OLD q24 | explicit E1..E4 lines | raw-only; `HISTORICAL_HYPOTHESIS` |
| P1B-H002 | R3_OLD q30 | symbolic arrow sequence | raw-only |
| P1B-H003 | R2_OLD q22 | duplicate E2 labels | raw-only; no current parser rule inferred |
| P1B-H004 | R3_OLD q31 | three-panel comparison/negation | raw-only |
| P1B-H005 | R2_OLD q8 | approximate gap | raw-only; operator not authorized |
| P1B-H006 | R3_OLD q15 | last/count wording | raw-only as historical reference |

Mọi historical record machine-readably có `fixture_class=historical_reference`, `authority_scope=architecture_stress_test_only`, `current_year_gt=false`. Chúng không dự đoán R2/R3 năm nay và không authorize segmentation/operator.

## 21. Unresolved human decisions

| ID | Question | Options | Recommendation | Evidence | Consequence | Status |
|---|---|---|---|---|---|---|
| P1B-D001 | Phase 1B envelope/version/raw-1 shape? | A: V2 wrapper; B: mutate v1; C: separate sidecar | **A** | Phase 1A exact validator rejects extra v1 fields | Wrong choice breaks compatibility/digest | HUMAN_DECISION_REQUIRED |
| P1B-D002 | Status/raw_only enum? | A: complete/partial/raw_only/failed + derived bool; B: v1 complete/failed only; C: free strings | **A** | reviewed plan names partial/fallback | Ambiguity can be falsely complete | HUMAN_DECISION_REQUIRED |
| P1B-D003 | Minimal segmentation scope? | A: R000-R003+R005 only; B: sentence parser; C: unrestricted NLP | **A** | R1_NEW supports bounded markers; no parser GT | Over-segmentation/source detachment | HUMAN_DECISION_REQUIRED |
| P1B-D004 | `temporal_role` enum? | A: none/context/event; B: large typed temporal enum; C: omit | **A** | gap document proposed event/context/none | Phase 1C/temporal leakage | HUMAN_DECISION_REQUIRED |
| P1B-D005 | Constraint schema/operators? | A: literal temporal+quantity only; B: relation graph; C: no constraints | **A**, no before/sequence/approx-gap yet | current R1 evidence + q12 ambiguity | Ontology overfit or too little structure | HUMAN_DECISION_REQUIRED |
| P1B-D006 | parser_confidence? | A: enum `rule_exact`; B: numeric 0..1; C: omit | **A** | deterministic parser has no calibration data | Misread as probability/relevance | HUMAN_DECISION_REQUIRED |
| P1B-D007 | `required` semantics? | A: all emitted clues required; no optional v1; B: heuristic optional; C: retrieval obligation | **A** | no Phase 2 budget authority | Hidden dropping/execution coupling | HUMAN_DECISION_REQUIRED |
| P1B-D008 | Clue IDs/order/duplicates? | A: source-order IDs; preserve duplicate spans; B: text hash; C: merge duplicates | **A** | Phase 1A deterministic contract + E006 | Source evidence can be collapsed | HUMAN_DECISION_REQUIRED |
| P1B-D009 | Semantic overlap? | A: forbid v1; B: allow any; C: allow nested only | **A** | no current fixture requires overlap | Double counting/ambiguous coverage | HUMAN_DECISION_REQUIRED |
| P1B-D010 | Partial/failure behavior? | A: prefix-only stop + raw survives; B: resume after ambiguity; C: fail entire query | **A** | C006/C008/C009/C011 | Detached suffix or dropped query | HUMAN_DECISION_REQUIRED |
| P1B-D011 | TRAKE context/E-label authority? | A: current q16 raw-only; historical E-rule excluded; B: pass manifest policy into parser; C: infer from text | **A** now | q16 SHA/text/policy conflict; OLD-only colon pattern | Wrong event cardinality/old-data overfit | HUMAN_DECISION_REQUIRED |
| P1B-D012 | Future implementation allowlist/frozen fixture promotion? | A: pure modules/tests only after approved fixture bytes pinned; B: API/runtime wiring now; C: load draft docs directly | **A** | Phase 1B non-goals | Draft could become executable authority | HUMAN_DECISION_REQUIRED |

## 22. Proposed future Phase 1B implementation allowlist

Chỉ sau human approval + independent authority re-review:

1. `backend/aic/search_v2/query_plan.py` — add V2 wrapper/schema while preserving all V1 behavior/tests.
2. `backend/aic/search_v2/semantic_structurer.py` — new pure deterministic rules; standard library only.
3. `backend/aic/search_v2/__init__.py` — export approved pure symbols only.
4. `tests/test_aic_search_v2_semantic_structurer.py` — dedicated Phase 1B tests.
5. `tests/fixtures/aic_search_v2_phase1b_structure_v1.jsonl` — exact human-approved/frozen copy with explicit provenance and hash.

Không sửa existing Phase 1A test file. Không API/service/routes/frontend/workspace/snapshot/default/runtime config. Draft JSONL trong `docs/Plans` không được runtime/test consume như frozen authority; human-approved bytes phải được promoted bằng một separate reviewed action.

## 23. Future acceptance/test matrix — CANDIDATE

| TEST_ID | Input/fixture | Expected | Why |
|---|---|---|---|
| P1B-A001 | any valid R1_NEW base | V1 `base_plan` bytes/source text unchanged | A exact source preservation |
| P1B-B001 | all approved clues | `source[start:end] == clue_text` | B span equality |
| P1B-C001 | all clues/constraints | UTF-8 excerpt hashes exact | C excerpt integrity |
| P1B-D001 | same plan repeated 100 times | identical record bytes | D deterministic segmentation |
| P1B-E001 | C003/E006 | same `sem-NNN` IDs/order; duplicate text stays distinct | E deterministic IDs |
| P1B-F001 | repeated V2 build/key reorder | identical canonical digest | F plan digest |
| P1B-G001 | every status | exact `raw-1` remains in base plan | G raw retention |
| P1B-H001 | C007/C008/C009/C011 | zero semantic clues + raw-only warnings | H zero-clue behavior |
| P1B-I001 | C006 | one prefix clue, partial, exact suffix warning | I partial behavior |
| P1B-J001 | invalid V1 + raw-only candidates | fail loudly at low level; total fallback at high level | J failed/raw-only |
| P1B-K001 | C006-C009/C011 | no forced parse, stable warning ordering | K ambiguity fallback |
| P1B-L001 | E001-E004 | Python code-point spans including combining/non-BMP/CRLF | L Unicode spans |
| P1B-M001 | E006 | same text, spans `[0,3)` and `[4,7)` | M duplicate substring |
| P1B-N001 | C003/C004/C005/C010 | only approved sentence blocks; no comma split | N multiple clauses |
| P1B-O001 | generated spans | semantic/constraint overlap rejected | O overlap policy |
| P1B-P001 | C007 and byte-lineage mismatch synthetic | source SHA copied unchanged, never recomputed | P source SHA preservation |
| P1B-Q001 | E001/E002/E004/E005 | no NFC/whitespace/newline normalization | Q no normalization |
| P1B-R001 | import/call audit | zero model/LLM/network calls | R no model/network |
| P1B-S001 | clean subprocess import | no service/API/OCR/NumPy/torch modules | S import purity |
| P1B-T001 | Git diff/import graph | no runtime/API caller/wiring | T no wiring |
| P1B-U001 | default/snapshot/ranking file diff | zero production-default impact | U production safety |

Historical H001-H006 chỉ test fail-closed/raw retention và class separation; không được tính parser accuracy hoặc current-year pass denominator.

## 24. Future Phase 1B done criteria — DRAFT

1. Human approves all P1B-D001..D012 and each current-year CORE fixture, or returns modifications.
2. Independent re-review pins exact approved fixture bytes/hash and confirms Tier A/B/C separation.
3. Only approved allowlist files change.
4. Phase 1A code behavior/tests remain byte/behavior compatible.
5. Every approved clue/constraint exact-slice/hash test passes.
6. Segmentation, IDs, warning order, serialization và digest deterministic.
7. raw-1 and intake `source_sha256` unchanged for every status.
8. Ambiguous/unsupported inputs follow approved partial/raw-only/failed policy.
9. No historical rule becomes current authority without a new human decision/current-year fixture.
10. No Phase 1C intents, retrieval, OCR, runtime/API/frontend/snapshot wiring.
11. No network/model calls/import side effects.
12. Full Phase 1A regression + dedicated Phase 1B tests/static hygiene pass.
13. Production defaults and outputs remain untouched; runtime benchmark remains not applicable.

## 25. Security và integrity invariants

- Validate exact V1 digest before deriving V2; never repair tampered input.
- Canonical digest includes base plan, semantic version, status, clues, constraints and warnings.
- Stable closed enums/codes; reject unknown fields/operators in low-level validator.
- Bound output by source length/rule count; no recursion over arbitrary grammar, no external IO.
- Never normalize before indexing, never log/serialize a paraphrase as source authority.
- Fixture class/authority scope must be validated; historical/synthetic rows cannot enter current-year denominator.
- Draft/unreviewed fixtures cannot be loaded as production or frozen test authority.
- Any schema/rule/fixture mutation changes version/hash and invalidates prior review.

## 26. Negative scope matrix

| Phase 1B concept | Must not mean |
|---|---|
| semantic clue | retrieval arm/channel selection |
| `temporal_role` | temporal relation solver or proof |
| temporal marker constraint | typed matcher PASS/FAIL |
| quantity marker | parsed count or verifier result |
| `parser_confidence` | probability, retrieval score, relevance |
| `required` | automatic execution/budget guarantee |
| exact clue | translation, LLM paraphrase, synonym expansion |
| raw-1 | removable optimization artifact |
| `partial` | permission to drop unresolved source |
| historical fixture | current-year GT/distribution/promotion authority |
| synthetic fixture | contest query or benchmark denominator |

## 27. Human approval checklist

Structural decisions:

- [ ] P1B-D001..D012 each APPROVE/MODIFY/REJECT recorded.
- [ ] V2/raw-1/status/digest semantics accepted.
- [ ] Minimal rule set accepted; R004 remains historical or is explicitly promoted with new authority.
- [ ] temporal_role/constraints/confidence/required/ID/overlap semantics accepted.
- [ ] q16 `context_is_event`/source representation decision recorded.
- [ ] future implementation allowlist and fixture promotion procedure accepted.

Fixtures:

- [ ] Each P1B-C001..C011 reviewed individually.
- [ ] Synthetic E001..E006 approved only as contract edges.
- [ ] Historical H001..H006 confirmed stress-test-only and excluded from denominator.
- [ ] Exact fixture JSONL SHA recorded only after modifications are complete.
- [ ] Independent authority re-review completed before setting locked/executable.

No checkbox is pre-selected in this draft.

## 28. Final readiness status

```text
TEMPORAL_ROLE_PROPOSAL_READY=true
CONSTRAINT_SCHEMA_PROPOSAL_READY=true
PARSER_CONFIDENCE_PROPOSAL_READY=true
SEGMENTATION_RULES_READY=true
AMBIGUITY_POLICY_READY=true
IMPLEMENTATION_ALLOWLIST_PROPOSED=true
ACCEPTANCE_MATRIX_READY=true

HUMAN_DECISION_COUNT=12
HUMAN_APPROVAL_COMPLETE=false
PHASE_1B_AUTHORITY_LOCKED=false
PHASE_1B_EXECUTABLE=false
```

Packet này đủ nội bộ để human inspect, nhưng chưa trao authority implementation. Workflow tiếp theo vẫn là human review → modify/approve → independent authority re-review → lock authority → retry Phase 1B.
