# AIC Search V2 Phase 1B Authority Packet — DRAFT — 2026-08-24

> **Trạng thái:** `DRAFT / ROUND_1_REVISED / PENDING_INDEPENDENT_REREVIEW`
> **Không phải authority đã khóa. Không phải implementation ticket.**

## 1. Executive status

```text
AUTHORITY_PACKET_DRAFTED=true
FIXTURE_CANDIDATES_CREATED=true
HUMAN_REVIEW_ROUND_1_APPLIED=true
HUMAN_APPROVAL_COMPLETE=false
PHASE_1B_AUTHORITY_LOCKED=false
PHASE_1B_EXECUTABLE=false
RAW_CORE_REPLAY=NOT_APPLICABLE_AUTHORITY_ONLY
PRODUCTION_ORDER_REPLAY=NOT_APPLICABLE_AUTHORITY_ONLY
BENCHMARK=NOT_APPLICABLE_AUTHORITY_ONLY
```

Packet này là exact candidate đã áp dụng các outcome do human yêu cầu ở Review Round 1. Đây chưa phải final approval hoặc authority lock: exact revised bytes vẫn phải qua independent authority re-review và final human lock. Không có source code, test, API, frontend, runtime, ranking, OCR hoặc default nào được sửa trong phiên authority-design này.

## 2. Exact base SHA và state đã ghi nhận

```text
AUTHORITY_WORKTREE=C:\Users\Admin\Code\AI Challenge-search-v2-phase1b-authority
BRANCH=codex/search-v2-phase1b-authority
HEAD_BEFORE_ARTIFACTS=90455e5facc88c12bfc78d303391a628c57270c8
STATUS_BEFORE_ARTIFACTS=clean
PHASE1A_BASE_SHA=90455e5facc88c12bfc78d303391a628c57270c8
PREVIOUS_AUTHORITY_HEAD=9cb604bba08ec1cfcc10ab54f2e772f3051e74b6
ROUND_1_START_STATUS=clean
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

1. **Tier A — CURRENT-YEAR CORE CANDIDATES:** chỉ `R1_NEW`; vẫn `CANDIDATE / ROUND_1_REVISED / PENDING_INDEPENDENT_REREVIEW`, không phải frozen GT.
2. **Tier B — SYNTHETIC CONTRACT EDGES:** chỉ kiểm exact-text/Unicode/span/hash/determinism/fallback; `current_year_gt=false`.
3. **Tier C — HISTORICAL REFERENCE:** `R1_OLD/R2_OLD/R3_OLD` chỉ `architecture_stress_test_only`, `current_year_gt=false`; không tham gia current-year denominator, parser accuracy hoặc promotion authority.

Không suy current-year R2/R3 distribution từ OLD. Rule chỉ được OLD gợi ý phải mang nhãn `HISTORICAL_HYPOTHESIS` và không nằm trong minimal parser nếu chưa có human/current-year authority.

Các conflict không được tự hòa giải:

- Phase 1A validator khóa `schema_version=1`, `structurer_version=raw-envelope-v1`, một clue `raw-1`, exact field set và digest. Thêm semantic fields trực tiếp mà vẫn gọi schema v1 sẽ vi phạm code authority.
- `query-p1-16-trake.txt` authoritative tại `docs/De_Thi/...` có SHA `637623...`, khớp `manifest_r1.jsonl`, chứa ba CRLF và literal `E1 ` / `E2 ` / `E3 ` không có dấu `:`. Human Review Round 1 cho phép candidate rule rất hẹp cho exact current-year E-lines, nên C007 là `partial` với ba event blocks. Unlabelled prologue vẫn không được emit vì pure source structurer không import `context_is_event=true`. Bản `runs/d1/btc_src` có dấu `:` và SHA `87075f...` không phải authority cho rule này.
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

**P1B-D001 — ROUND_1_APPROVE:** tạo `QueryPlanEnvelopeV2` bọc exact Phase 1A record thay vì mutating schema v1.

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

## 8. Deterministic segmentation rule set — ROUND 1 REVISED CANDIDATE

**P1B-D003 / D010 / D011 — ROUND_1_MODIFY_APPLIED.** Active order là boundary-first và source-safe. `SEGMENTATION != SEMANTIC RESOLUTION`: một exact structural block có thể được giữ trong plan `partial` dù coreference, negation scope, temporal proof hoặc external policy vẫn chưa được giải. Không rule nào được paraphrase, normalize hoặc suy Phase 1C intent.

### P1B-R000 — Validate Phase 1A base

- **Description:** chỉ nhận exact valid Phase 1A complete envelope.
- **Precondition:** v1 schema/unit/version/digest/raw-1 đều pass existing validator.
- **Output:** tiếp tục; nếu không, `failed`, zero semantic clues, stable warning.
- **Safety:** fail closed; không repair, normalize hoặc digest lại.

### P1B-R001 — Discover only approved candidate boundaries

- **Description:** tìm boundary candidates bằng exact approved evidence; đây không phải generic unrestricted sentence parser.
- **Approved evidence:** explicit sentence transition marker; explicit start/end/after/next wording; terminal QA sentence boundary; hoặc current-year TRAKE E-line rule rất hẹp bên dưới.
- **Current-year TRAKE rule:** input type phải là TRAKE và full line phải match `^E[1-9][0-9]*[ \t]+.+$`. Exact line là candidate block; không gồm CRLF separator.
- **Prohibitions:** không split arbitrary newline, comma-internal coordination hoặc unapproved sentence form; không insert/remove colon; không renumber hoặc repair duplicate label.
- **Examples:** C003/C004/C005/C010; C007 exact E1/E2/E3 lines; C011 approved two-block grouping.

### P1B-R002 — Build exact candidate source blocks

- **Description:** tạo block từ exact source slices tại boundary candidates; không emit clue ở bước này.
- **Span:** Python Unicode code points, half-open; punctuation và CRLF nằm trong block khi fixture authority yêu cầu, như hai multiline blocks của C011.
- **Whole-source case:** source không có approved split nhưng có một useful source-safe scene block có thể giữ nguyên thành một candidate block, như C001/C002.
- **Safety:** raw-1 luôn giữ toàn bộ source; gaps giữa blocks không bị xóa hoặc tự gắn nghĩa.

### P1B-R003 — Dependency and ambiguity safety check

- **Description:** đánh giá từng candidate boundary có detach source-dependent text khỏi context cần thiết đến mức block trở nên misleading hay không.
- **Unsafe boundary:** merge adjacent blocks hoặc reject chính boundary đó; không fabricate meaning.
- **Safe boundary, unresolved semantics:** giữ exact block và thêm stable warning; plan được downgrade thành `partial`.
- **Locality:** ambiguity trong một block không tự động hủy các source-safe blocks khác, kể cả later block nếu later boundary được chứng minh độc lập.
- **Examples:** C008 giữ terminal negation sentence nhưng cảnh báo; C009 giữ hai sentence blocks với unresolved coreference; C011 group hai câu mỗi block để giữ immediate antecedent.
- **Counterexample:** C006 chỉ emit câu đầu; suffix chưa có approved source-safe structure nên ở raw-1 với ba warnings.

### P1B-R004 — Emit exact source-bound clues

- **Description:** sau R003, emit mọi block còn được chứng minh exact và source-safe thành `sem-NNN` theo source order.
- **Output:** exact `clue_text`, span/hash, `required=true`, approved `temporal_role`, `parser_confidence=rule_exact`.
- **Ordering/overlap:** không overlap; boundary equality được phép; duplicate text ở different spans không merge.
- **Partial continuation:** later block có thể được emit sau ambiguous block nếu boundary của chính nó an toàn; không resume blindly.

### P1B-R005 — Annotate approved literal marker constraints

- **Description:** gắn exact literal surface markers vào clue đã emit; không tạo clue mới và không giải semantics.
- **Precondition:** marker nằm hoàn toàn trong clue và thuộc operator allowlist ở mục 12.
- **Output:** canonical constraint record; source-ordered, non-overlap.
- **Unresolved marker:** không emit constraint nếu scope/target chưa đủ authority; giữ clue và downgrade `partial` khi phù hợp.
- **Examples current-year:** `bắt đầu`, `Sau đó`, `kết thúc`, `4 sản phẩm`.
- **Counterexamples:** C006 không thêm `before_marker`; C007 không thêm first-marker; negation, relation và comparison không thành operator.

### Status/warning finalization after R005

- `complete`: mọi approved useful structure đã emit và không còn warning unresolved.
- `partial`: có ít nhất một exact source-safe clue và còn stable unresolved warning hoặc unstructured source ở raw-1.
- `raw_only`: không có authorized useful structural block nào có thể emit an toàn, hoặc structure không thể biểu diễn mà không fabricate.
- `failed`: Phase 1A base invalid hoặc low-level V2 construction failure theo contract.

Current-year q16 E-lines không dùng OLD làm authority. OLD colon-form `E1:`...`En:` vẫn là `HISTORICAL_HYPOTHESIS`, `historical_reference`, `raw_only`; không được hợp nhất với regex current-year và không được promote. `sequence_label` và `approx_gap_marker` cũng không thuộc R005 minimal v1.

## 9. Ambiguity và fallback policy — ROUND 1 REVISED

| Trường hợp | Giữ lại | Status | Warning candidate | raw-1 |
|---|---|---|---|---|
| Không có authorized useful structural block | toàn bộ raw | `raw_only` | `NO_AUTHORIZED_SEGMENTATION` | luôn có |
| Có exact safe block, phần source khác chưa structure được | mọi safe block + raw | `partial` | `UNSTRUCTURED_SUFFIX` + nguyên nhân | luôn có |
| Local coreference nằm trong source-safe block | exact block, không resolve referent | `partial` | `UNRESOLVED_COREFERENCE` | luôn có |
| Negation/exclusion trong exact terminal QA block | exact QA block, giữ nguyên negation text | `partial` | `UNSUPPORTED_NEGATION_SCOPE` | luôn có |
| Temporal linkage chưa rõ nhưng boundary vẫn an toàn | exact safe blocks, không solve linkage | `partial` | `AMBIGUOUS_TEMPORAL_LINK` | luôn có |
| Boundary detach antecedent làm block misleading | merge/reject boundary; giữ các block khác nếu độc lập | `partial|raw_only` | nguyên nhân ổn định | luôn có |
| Symbolic arrows/placeholders không có supported block | raw | `raw_only` | `UNSUPPORTED_SYMBOLIC_STRUCTURE` | luôn có |
| Current-year TRAKE E-lines + unresolved prologue policy | exact E-lines; không emit prologue | `partial` | `EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED` | luôn có |
| Historical OLD colon E-label | raw historical reference | `raw_only` | `HISTORICAL_PATTERN_NOT_AUTHORIZED` | luôn có |
| Invalid Phase 1A base | original v1 record | `failed` nếu dựng được V2 | `INVALID_BASE_PLAN` | original raw-1 |
| Unexpected exception | original v1 record | caller-visible fallback | `STRUCTURER_FAILURE` trong diagnostics | original raw-1 |

Không có global ambiguity detector kiểu “phát hiện ở bất kỳ đâu thì cả query `raw_only`”. Empty/whitespace source đã là Phase 1A failed plan và không phải valid Phase 1B input. Partial không được silently gọi complete; warning không bao giờ suppress raw-1.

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
| `context` | Exact metadata/preamble sentence trước một event block đã có current-year fixture authority | fixture-specific explicit metadata sentence | structural | P1B-C010 clue 1 | Không generically infer từ prose; q16 external `context_is_event` không được import |
| `event` | Exact source block mô tả một event trong approved split | current-year E-line hoặc explicit start/after/end block | structural | P1B-C003/C005/C007 | Không có nghĩa matcher đã prove thứ tự |

Không đề xuất BEFORE/AFTER/FIRST/LAST làm `temporal_role`; đó là marker constraints ở Phase 1B và typed temporal relation/matcher ở phase sau. Không suy `context` từ prose style. Enum này là **P1B-D004, ROUND_1_APPROVE**.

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

`before_marker` được evidenced bởi current-year P1B-C006 nhưng **chưa** vào allowlist vì target/coreference chưa chắc; Human Round 1 giữ nguyên quyết định này theo P1B-D005. `sequence_label` và `approx_gap_marker` chỉ là historical hypotheses từ P1B-H001/H005. Relation, comparison, attribute, named entity, negation, OCR, answer, verifier state và normalized value đều chờ phase/authority sau.

## 13. `parser_confidence` proposal

Giữ field mà reviewed plan yêu cầu, nhưng không giả probability:

```text
type=closed string enum
allowed_v1={rule_exact}
meaning=approved deterministic rule matched and clue/span invariants passed
not_meaning=semantic truth, retrieval relevance, calibrated probability
```

`rule_exact` xác nhận rule/boundary/span/hash, không xác nhận semantic truth. Vì vậy exact source-safe clue có unresolved coreference/negation vẫn có thể được emit với `rule_exact` trong plan `partial` và stable warning. Field này không điều khiển fallback độc lập, không suppress raw-1 và được serialize như exact string. Mở thêm enum chỉ bằng schema/version + fixture authority mới; numeric 0..1 bị reject vì không có calibration authority. Đây là **P1B-D006, ROUND_1_APPROVE**.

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
- Hai clues có cùng text nhưng khác spans vẫn là hai records; P1B-E006 chỉ kiểm invariant này ở validator/schema level và không authorize newline segmentation.
- Semantic clues v1 không overlap; equality ở boundary được phép. Constraint phải nằm trong parent clue và không overlap constraint khác.
- Tie-break canonical: `(source_span_start, source_span_end, clue_id)`; constraint tương tự.
- Rule/version change có thể đổi IDs và bắt buộc đổi plan digest; không cố giữ ID xuyên version bằng heuristic.

Đây là P1B-D008 (ID/order/duplicate) và P1B-D009 (overlap), đều `ROUND_1_APPROVE`; final lock vẫn pending.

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

`UNRESOLVED_FIXTURE_COUNT=11` là union của: 5 current-year candidate `partial` và 6 historical references bị giữ `raw_only` vì không có current-year authority. Current-year status shape sau Round 1 được tính từ JSONL là `complete=6`, `partial=5`, `raw_only=0`. Synthetic edges không nằm trong contest denominator. Không aggregate 17 real-query records thành current-year accuracy denominator.

Mỗi JSONL record tách fixture metadata khỏi runtime schema, có exact text, source authority status, expected status/raw-only/clues/warnings, review state, rationale, ambiguity và source reference. Round 1 rows mang `authority_state=CANDIDATE_ROUND_1_REVISED_PENDING_INDEPENDENT_REREVIEW`; field `human_review_status` ghi outcome cụ thể nhưng không có nghĩa frozen/final-approved.

## 19. CURRENT-YEAR CORE candidate fixtures — R1_NEW only

| Fixture | Query | Coverage | Candidate result | Review risk |
|---|---|---|---|---|
| P1B-C001 | p1-25 KIS | simple single scene | complete, one exact clue | low |
| P1B-C002 | p1-1 KIS | simultaneous attributes + literal quantities | complete, one exact clue | quantity marker scope |
| P1B-C003 | p1-2 KIS | start/after/next multi-shot wording | complete, two exact clues | comma-internal event remains grouped |
| P1B-C004 | p1-3 QA | visual context + terminal OCR-style question | complete, two exact clues | no OCR routing/answer solving |
| P1B-C005 | p1-5 KIS | explicit start/end | complete, two exact clues | none beyond marker approval |
| P1B-C006 | p1-12 KIS | quantity + BEFORE wording + OCR suffix | partial, prefix only | reversed chronology + coreference |
| P1B-C007 | p1-16 TRAKE | current-year exact E-lines + unresolved prologue policy | partial, three exact event clues | manifest policy not imported; colon copy excluded |
| P1B-C008 | p1-15 QA | exact terminal exclusion/negation block | partial, two exact clues | negation scope unresolved |
| P1B-C009 | p1-20 KIS | sentence boundaries + pronoun/group linkage | partial, two exact event clues | coreference unresolved |
| P1B-C010 | p1-24 KIS | context + first/next sequence | complete, three exact clues | internal product order retained |
| P1B-C011 | p1-8 KIS | multiline dependent paragraphs | partial, two exact CRLF-preserving blocks | cross-block reference unresolved |

Các rows này là current-year **candidates**, chưa phải GT/frozen labels và chưa thể dùng báo parser accuracy trước human approval.

## 20. Synthetic và historical fixture summaries

### Tier B — synthetic contract edges

| Fixtures | Coverage | Authority |
|---|---|---|
| P1B-E001/E002 | precomposed vs combining Unicode | pure contract only; not contest GT |
| P1B-E003 | emoji/non-BMP code-point span | pure contract only; not contest GT |
| P1B-E004 | CRLF + deterministic transition split | pure contract only; not contest GT |
| P1B-E005 | leading/trailing whitespace | pure contract only; not contest GT |
| P1B-E006 | identical substrings at different spans | `synthetic_contract_validator_edge`; `validator_contract_only`; not parser segmentation authority |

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

## 21. Structural decision record — Human Review Round 1

| ID | Round 1 outcome | Revised candidate decision | Final lock status |
|---|---|---|---|
| P1B-D001 | APPROVE | V2 wrapper contains exact V1; raw-1 distinct and retained | PENDING |
| P1B-D002 | APPROVE | complete/partial/raw_only/failed; bool derived | PENDING |
| P1B-D003 | MODIFY_APPLIED | boundary discovery → exact blocks → dependency safety → emit → literal annotation | PENDING |
| P1B-D004 | APPROVE | `temporal_role={none,context,event}` only | PENDING |
| P1B-D005 | APPROVE | literal temporal/quantity markers only; no before/OLD operators | PENDING |
| P1B-D006 | APPROVE | closed `parser_confidence={rule_exact}`; not semantic probability | PENDING |
| P1B-D007 | APPROVE | every emitted semantic clue `required=true`; no execution meaning | PENDING |
| P1B-D008 | APPROVE | source-order IDs; duplicate text at distinct spans preserved | PENDING |
| P1B-D009 | APPROVE | semantic overlap forbidden; boundary equality allowed | PENDING |
| P1B-D010 | MODIFY_APPLIED | preserve every independently proven source-safe block; ambiguity is local, not a global stop | PENDING |
| P1B-D011 | MODIFY_APPLIED | current-year TRAKE non-colon E-lines narrowly supported; prologue policy unresolved; OLD colon form historical-only | PENDING |
| P1B-D012 | APPROVE | pure offline allowlist; separately promote only after re-review/lock | PENDING |

Round 1 outcome authorizes this candidate revision only. Không row nào ở bảng trên là final authority sign-off.

## 22. Human Review Round-1 audit trail

```text
review_round=1
review_type=human_requested_authority_revision
previous_candidate_head=9cb604bba08ec1cfcc10ab54f2e772f3051e74b6
structural_approve_unchanged=9
structural_modify_applied=3
current_year_approve_unchanged=7
current_year_modify_applied=4
synthetic_approve_edge=5
synthetic_modify_applied=1
historical_keep_only=6
round_1_candidate_jsonl_sha256=1d28e8d75e7bbfab0c44d7e73f8ae2ce196d7d6fe13dd94dfe800ae800a419e5
final_authority_signoff=PENDING
```

D003/D010/D011 được sửa; C007/C008/C009/C011 được sửa; E006 được thu hẹp thành validator-only edge. H001-H006 không đổi authority scope. `HUMAN_APPROVAL_COMPLETE=false`, nên exact revised JSONL vẫn phải được independent re-review trước final lock.

## 23. Proposed future Phase 1B implementation allowlist

Chỉ sau human approval + independent authority re-review:

1. `backend/aic/search_v2/query_plan.py` — add V2 wrapper/schema while preserving all V1 behavior/tests.
2. `backend/aic/search_v2/semantic_structurer.py` — new pure deterministic rules; standard library only.
3. `backend/aic/search_v2/__init__.py` — export approved pure symbols only.
4. `tests/test_aic_search_v2_semantic_structurer.py` — dedicated Phase 1B tests.
5. `tests/fixtures/aic_search_v2_phase1b_structure_v1.jsonl` — exact human-approved/frozen copy with explicit provenance and hash.

Không sửa existing Phase 1A test file. Không API/service/routes/frontend/workspace/snapshot/default/runtime config. Draft JSONL trong `docs/Plans` không được runtime/test consume như frozen authority; human-approved bytes phải được promoted bằng một separate reviewed action.

## 24. Future acceptance/test matrix — ROUND 1 REVISED CANDIDATE

| TEST_ID | Input/fixture | Expected | Why |
|---|---|---|---|
| P1B-A001 | any valid R1_NEW base | V1 `base_plan` bytes/source text unchanged | A exact source preservation |
| P1B-B001 | all approved clues | `source[start:end] == clue_text` | B span equality |
| P1B-C001 | all clues/constraints | UTF-8 excerpt hashes exact | C excerpt integrity |
| P1B-D001 | same plan repeated 100 times | identical record bytes | D deterministic segmentation |
| P1B-E001 | C003 + validator-level E006 | same `sem-NNN` IDs/order; duplicate text stays distinct | E deterministic IDs without newline parser authority |
| P1B-F001 | repeated V2 build/key reorder | identical canonical digest | F plan digest |
| P1B-G001 | every status | exact `raw-1` remains in base plan | G raw retention |
| P1B-H001 | C007/C008/C009/C011 | partial; exact clue counts 3/2/2/2; expected stable warning | H unresolved semantics preserve safe blocks |
| P1B-I001 | C006 | one exact prefix clue, partial, three exact warnings, suffix retained by raw-1 | I conservative partial behavior |
| P1B-J001 | invalid V1 + raw-only candidates | fail loudly at low level; total fallback at high level | J failed/raw-only |
| P1B-K001 | C006-C009/C011 | local ambiguity never solves semantics or erases independently safe blocks; stable warning ordering | K boundary-first fallback |
| P1B-L001 | E001-E004 | Python code-point spans including combining/non-BMP/CRLF | L Unicode spans |
| P1B-M001 | E006 direct validator input | same text/hash, spans `[0,3)` and `[4,7)`, distinct IDs; structurer not required to infer newline split | M validator-level duplicate preservation |
| P1B-N001 | C003/C004/C005/C010 | only approved sentence blocks; no comma split | N multiple clauses |
| P1B-O001 | generated spans | semantic/constraint overlap rejected | O overlap policy |
| P1B-P001 | C007 authoritative q16 | exact three non-colon E-lines; three CRLF; prologue not emitted; source SHA copied unchanged | P q16 byte/policy separation |
| P1B-Q001 | E001/E002/E004/E005 | no NFC/whitespace/newline normalization | Q no normalization |
| P1B-R001 | import/call audit | zero model/LLM/network calls | R no model/network |
| P1B-S001 | clean subprocess import | no service/API/OCR/NumPy/torch modules | S import purity |
| P1B-T001 | Git diff/import graph | no runtime/API caller/wiring | T no wiring |
| P1B-U001 | default/snapshot/ranking file diff | zero production-default impact | U production safety |
| P1B-V001 | H001-H006 | colon E-label/OLD patterns remain raw-only historical references | V no historical rule promotion |

Historical H001-H006 chỉ test fail-closed/raw retention và class separation; không được tính parser accuracy hoặc current-year pass denominator.

## 25. Future Phase 1B done criteria — DRAFT

1. Human Review Round 1 outcomes remain faithfully applied; no item is misrepresented as final lock.
2. Independent re-review validates exact revised fixture bytes/hash and confirms Tier A/B/C separation.
3. Only approved allowlist files change.
4. Phase 1A code behavior/tests remain byte/behavior compatible.
5. Every approved clue/constraint exact-slice/hash test passes.
6. Segmentation, IDs, warning order, serialization và digest deterministic.
7. raw-1 and intake `source_sha256` unchanged for every status.
8. Ambiguous/unsupported inputs follow boundary-first partial/raw-only/failed policy; safe blocks are not globally erased.
9. No historical rule becomes current authority without a new human decision/current-year fixture.
10. No Phase 1C intents, retrieval, OCR, runtime/API/frontend/snapshot wiring.
11. No network/model calls/import side effects.
12. Full Phase 1A regression + dedicated Phase 1B tests/static hygiene pass.
13. Production defaults and outputs remain untouched; runtime benchmark remains not applicable.

## 26. Security và integrity invariants

- Validate exact V1 digest before deriving V2; never repair tampered input.
- Canonical digest includes base plan, semantic version, status, clues, constraints and warnings.
- Stable closed enums/codes; reject unknown fields/operators in low-level validator.
- Bound output by source length/rule count; no recursion over arbitrary grammar, no external IO.
- Never normalize before indexing, never log/serialize a paraphrase as source authority.
- Fixture class/authority scope must be validated; historical/synthetic rows cannot enter current-year denominator.
- Draft/non-locked fixtures cannot be loaded as production or frozen test authority.
- Any schema/rule/fixture mutation changes version/hash and invalidates prior review.

## 27. Negative scope matrix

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

## 28. Human approval checklist

Structural decisions:

- [x] ROUND 1: P1B-D001..D012 outcomes recorded; 9 APPROVE and 3 MODIFY_APPLIED.
- [x] ROUND 1: V2/raw-1/status/digest semantics retained.
- [x] ROUND 1: boundary-first rule ordering replaces global ambiguity stop.
- [x] ROUND 1: temporal_role/constraints/confidence/required/ID/overlap semantics retained.
- [x] ROUND 1: current-year q16 non-colon E-lines separated from unresolved `context_is_event` policy and OLD colon form.
- [x] ROUND 1: future implementation allowlist/promotion procedure retained.

Fixtures:

- [x] ROUND 1: C001..C011 outcome recorded; seven unchanged and four modifications applied.
- [x] ROUND 1: E001..E005 retained as contract edges; E006 changed to validator-only edge.
- [x] ROUND 1: H001..H006 kept stress-test-only and excluded from denominator.
- [ ] Independent re-review records the exact revised fixture JSONL SHA.
- [ ] Independent authority re-review completed before setting locked/executable.

Checked boxes above record only Human Review Round 1. They are not final authority sign-off.

## 29. Final readiness status

```text
TEMPORAL_ROLE_PROPOSAL_READY=true
CONSTRAINT_SCHEMA_PROPOSAL_READY=true
PARSER_CONFIDENCE_PROPOSAL_READY=true
SEGMENTATION_RULES_READY=true
AMBIGUITY_POLICY_READY=true
IMPLEMENTATION_ALLOWLIST_PROPOSED=true
ACCEPTANCE_MATRIX_READY=true
HUMAN_REVIEW_ROUND_1_APPLIED=true
RULE_ORDERING_CONSISTENT=true
GLOBAL_AMBIGUITY_STOP_REMOVED=true
OLD_AUTHORITY_SEPARATION_PRESERVED=true
E006_DOES_NOT_AUTHORIZE_NEWLINE_SPLIT=true

HUMAN_DECISION_COUNT=12
HUMAN_APPROVAL_COMPLETE=false
PHASE_1B_AUTHORITY_LOCKED=false
PHASE_1B_EXECUTABLE=false
```

Packet này đã áp dụng Round 1 và đủ để independent authority re-review, nhưng chưa trao authority implementation. Workflow tiếp theo là independent authority re-review → final human lock → retry Phase 1B.
