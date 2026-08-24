# AIC Search V2 Phase 1B Authority Packet — DRAFT — 2026-08-24

> **Trạng thái:** `DRAFT / ROUND_2_DETERMINISM_REMEDIATED / PENDING_INDEPENDENT_REREVIEW`
> **Không phải authority đã khóa. Không phải implementation ticket.**

## 1. Executive status

```text
AUTHORITY_PACKET_DRAFTED=true
FIXTURE_CANDIDATES_CREATED=true
HUMAN_REVIEW_ROUND_1_APPLIED=true
HUMAN_REVIEW_ROUND_2_APPLIED=true
HUMAN_APPROVAL_COMPLETE=false
PHASE_1B_AUTHORITY_LOCKED=false
PHASE_1B_EXECUTABLE=false
RAW_CORE_REPLAY=NOT_APPLICABLE_AUTHORITY_ONLY
PRODUCTION_ORDER_REPLAY=NOT_APPLICABLE_AUTHORITY_ONLY
BENCHMARK=NOT_APPLICABLE_AUTHORITY_ONLY
```

Packet này là candidate đã áp dụng Human Review Round 1 và Round 2 determinism remediation. Đây chưa phải final approval hoặc authority lock: exact revised bytes vẫn phải qua independent re-review Round 2 và final human lock. Không có source code, test, API, frontend, runtime, ranking, OCR hoặc default nào được sửa.

## 2. Exact base SHA và state đã ghi nhận

```text
AUTHORITY_WORKTREE=C:\Users\Admin\Code\AI Challenge-search-v2-phase1b-authority
BRANCH=codex/search-v2-phase1b-authority
HEAD_BEFORE_ARTIFACTS=90455e5facc88c12bfc78d303391a628c57270c8
STATUS_BEFORE_ARTIFACTS=clean
PHASE1A_BASE_SHA=90455e5facc88c12bfc78d303391a628c57270c8
PREVIOUS_AUTHORITY_HEAD=9cb604bba08ec1cfcc10ab54f2e772f3051e74b6
ROUND1_AUTHORITY_HEAD=f1e77f90e272250699076308a73bfbdd52a92fd8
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

1. **Tier A — CURRENT-YEAR CORE CANDIDATES:** chỉ `R1_NEW`; vẫn `CANDIDATE / ROUND_2_DETERMINISM_REMEDIATED / PENDING_INDEPENDENT_REREVIEW`, không phải frozen GT.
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

**P1B-D001 — ROUND_1_APPROVE / FINAL_LOCK_PENDING:** tạo `QueryPlanEnvelopeV2` bọc exact Phase 1A record thay vì mutating schema v1.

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

## 8. Finite `lossless-semantic-v1` parsing algorithm — HUMAN ROUND 2

**P1B-D003 / D010 / D011 — ROUND_2_DETERMINISM_REMEDIATION_APPLIED / FINAL_LOCK_PENDING.** Phase 1B v1 không có dependency parser, coreference resolver, semantic boundary classifier, ambiguity classifier, NLP sentence model hoặc free-form boundary judgment. Mọi output được quyết định bởi finite lexical/block grammar sau, đúng thứ tự.

Global `WHITESPACE_V1` là exact closed set `{U+0009, U+000A, U+000B, U+000C, U+000D, U+0020}`. Mọi “whitespace” bên dưới chỉ set này; không dùng locale hoặc evolving Unicode whitespace category.

### STEP 0 — Validate base

Input phải là exact valid Phase 1A `complete` envelope. Nếu v1 schema/unit/version/digest/raw-1 không pass existing validator: V2 status=`failed`, zero semantic clues, plan warning `INVALID_BASE_PLAN`; không repair, normalize hoặc digest lại.

### STEP 1 — Special TRAKE line path

Chỉ chạy khi `base_plan.query_type == "trake"`; path này có precedence và không chạy generic KIS/QA grammar.

1. Xác định exact line spans bằng line terminators trong decoded source: `\r\n`, lone `\r`, hoặc lone `\n`. Line clue span loại trừ terminator; terminator vẫn còn trong raw-1.
2. Labelled event line phải full-match case-sensitive `^E[1-9][0-9]*[ \t]+[^\r\n]+$`.
3. Authorized form gồm optional contiguous unlabeled prologue trước labelled line đầu tiên, sau đó một hoặc nhiều labelled lines; mọi line từ labelled line đầu tiên đến end-of-source đều phải match. Nếu không thỏa hoặc không có match: zero semantic clues, `raw_only`, `NO_AUTHORIZED_SEGMENTATION`.
4. Emit mỗi matched line theo source order với `temporal_role=event`, `required=true`, `parser_confidence=rule_exact`, `constraints=[]`; không colon insertion/removal, renumber hoặc duplicate-label repair.
5. Có code point ngoài `WHITESPACE_V1` trong prologue trước labelled line đầu tiên: không emit prologue, status=`partial`, warning `EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED`. Không có: status=`complete`.

Q16 authoritative đi đúng path này và emit E1/E2/E3. `context_is_event=true` không được import. `E1:` không match. OLD colon-form vẫn `HISTORICAL_HYPOTHESIS`, historical-only; W007 của historical fixture không phải current runtime detector.

### STEP 2 — Build lexical sentence units for non-TRAKE input

Scan exact source left-to-right theo Python Unicode code points, không normalization:

1. Candidate terminator là `.`, `?`, hoặc `!`.
2. Terminator được accept chỉ khi ở end-of-source hoặc code point kế tiếp thuộc `WHITESPACE_V1`; không abbreviation/locale/NLP heuristic.
3. Unit span bắt đầu tại current cursor và kết thúc ngay sau accepted terminator.
4. Maximal `WHITESPACE_V1` run sau terminator là inter-unit separator. Nếu separator đi tới end-of-source, gắn exact trailing whitespace vào final unit; nếu còn unit kế tiếp, separator không thuộc single-sentence unit nào.
5. Leading source whitespace thuộc unit đầu tiên. Nếu không còn accepted terminator, exact remainder là một unit.

Newline đơn thuần không phải terminator; comma và generic clause không split. E007 khóa negative case này. Future abbreviation ambiguity cần authority version/fixture mới.

### STEP 3 — Closed block-start registry

Unit đầu tiên luôn mở block đầu qua B003. Mỗi later unit chỉ mở block mới khi một condition sau đúng:

| Rule | Exact observable condition |
|---|---|
| B001 | Unit starts case-sensitively, without normalization, with one of: `Đầu tiên`, `Sau đó`, `Ngay sau`, `Đoạn clip kết thúc`, `Đoạn phim kết thúc` |
| B002 | Unit là final lexical unit và final character sau khi right-trim chỉ `WHITESPACE_V1` là `?` |
| B003 | Beginning of source; chỉ áp dụng unit đầu |

Không lowercase, accent normalization, punctuation rewrite, arbitrary newline/comma/clause split. Prefix ngoài registry không tạo boundary trong v1.

### STEP 4 — Closed hard-stop registry

H001 là exact case-sensitive unit-start prefix `Trước đó`. Trước khi xét B001/B002 cho unit hiện tại, nếu H001 fires:

1. finalize block đang tích lũy trước boundary;
2. không emit unit H001;
3. không process hoặc resume bất kỳ later unit nào, kể cả later `Sau đó`;
4. phần từ separator trước H001 đến end-of-source chỉ còn trong raw-1;
5. add `AMBIGUOUS_TEMPORAL_LINK` và `UNSTRUCTURED_SUFFIX`; W004 có thể add `UNRESOLVED_COREFERENCE`;
6. status=`partial` nếu đã có clue, ngược lại `raw_only`.

Đây là lexical stop policy, không phải semantic reasoning. E008 khóa no-resume.

### STEP 5 — Build blocks left-to-right

Ngoài H001, process units theo source order. Nếu later unit match B001/B002, finalize current block và bắt đầu block mới tại unit start; inter-unit separator ở boundary không thuộc clue nào. Nếu không match, append unit vào current block **cùng exact original separator** `source[previous_unit_end:next_unit_start]`. Block span luôn là exact slice từ first-unit start đến last-unit end.

### STEP 6 — Whole-source case

Nếu H001 không fire và generic grammar tạo đúng một block, emit một clue exact `[0,len(source_text))`, gồm mọi leading/trailing/internal whitespace. Không emit `NO_AUTHORIZED_SEGMENTATION`; unknown complexity không tự trở thành raw-only. Nếu closed warnings rỗng thì status=`complete`, nếu có warning thì status=`partial`.

### STEP 7 — Emit clues, constraints, roles and status

Clues có IDs `sem-001...` theo source span, không overlap, không text dedupe. `clue_text=source_text[start:end]`; hash/unit contract theo mục 7. Plan-level warnings được canonicalize theo mục 9; clue `warnings=[]`.

Constraint extraction cũng finite:

- temporal exact-literal registry: `bắt đầu→start_marker`, `Đầu tiên→start_marker`, `kết thúc→end_marker`, `sau đó→after_marker`, `Sau đó→after_marker`, `tiếp đến→next_marker`, `Ngay sau→next_marker`, `cuối cùng→last_marker`;
- quantity constraints chỉ emit tại exact current-authorized occurrences keyed by `(query_id, source_sha256, span, value_text)`:

| Query ID | Source SHA-256 | Authorized occurrences |
|---|---|---|
| `query-p1-1-kis` | `1579455bb7f5b2138e7887f3f7bb401951ddc74e44f72adfa72843ff1ddd453d` | `[19,30) hơn 5 người`; `[124,133) một người`; `[146,154) ba người` |
| `query-p1-2-kis` | `d66b15c11d2f152ba64f2d89925fa300ce40846b0774d4a852fabaf37614add0` | `[91,98) bốn lần` |
| `query-p1-12-kis` | `6ec9be33b0ae5cb4c181e58f35de6729922b9e57e56b696e4a3c2580fb27d43b` | `[31,39) 4 tài xế`; `[82,89) 3 người`; `[103,110) 1 người` |
| `query-p1-24-kis` | `5dfe200499a91493c6fb27cf41d5fe360fe883dc0fc7c1021612ebb0d9530452` | `[194,204) 4 sản phẩm` |

Scan each clue for every temporal registry occurrence; add only quantity occurrences whose full authority tuple matches. Sort constraints by `(start,end,kind,operator,value_text)`, reject overlap, then assign `sem-NNN-kNNN`. Không suy quantity mới từ unseen text; thay đổi registry cần authority version mới.

`temporal_role` assignment total order:

1. TRAKE labelled line → `event`.
2. Final B002 terminal QA block → `none`.
3. C010 first block → `context` only when exact `(query_id, source_sha256, span)` matches approved C010 tuple `query-p1-24-kis`, `5dfe200499a91493c6fb27cf41d5fe360fe883dc0fc7c1021612ebb0d9530452`, `[0,116)`.
4. Generic KIS block → `none` nếu là sole whole-source block; otherwise `event` (multi-block hoặc pre-H001 prefix block).
5. Generic QA non-terminal block → `event` iff it contains an emitted temporal-marker constraint; otherwise `none`.

No generic context classifier exists. `parser_confidence=rule_exact` proves only finite rule/span/hash match, not semantic truth.

### Mechanical C006/C009/C011 distinction

- C006: U2 starts `Trước đó` → H001 → emit prefix block only → warnings `[AMBIGUOUS_TEMPORAL_LINK, UNRESOLVED_COREFERENCE, UNSTRUCTURED_SUFFIX]` → no resume.
- C009: U2 starts `Sau đó` → B001 → two blocks; exact `trong đó` adds only `UNRESOLVED_COREFERENCE`.
- C011: U2 has no block prefix → append with CRLF to block 1; U3 starts `Sau đó` → block 2; U4 has no prefix → append with CRLF; exact `Phần nguyên liệu này` adds warning only.

```text
C006_C009_C011_POLICY_CONSISTENT=true
```

## 9. Closed warning registry, canonicalization and fallback — HUMAN ROUND 2

### Canonical warning registry v1

Closed enum and total serialization order:

1. `INVALID_BASE_PLAN`
2. `EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED`
3. `AMBIGUOUS_TEMPORAL_LINK`
4. `UNSUPPORTED_NEGATION_SCOPE`
5. `UNRESOLVED_COREFERENCE`
6. `UNSUPPORTED_SYMBOLIC_STRUCTURE`
7. `HISTORICAL_PATTERN_NOT_AUTHORIZED`
8. `NO_AUTHORIZED_SEGMENTATION`
9. `UNSTRUCTURED_SUFFIX`

Unknown code invalidates the V2 plan. Collect as a logical set, deduplicate by exact code, then serialize once in total order above; detector encounter order never affects bytes. Human-readable reason text is not canonical data.

All v1 warnings are **PLAN-LEVEL ONLY**. Every semantic clue has `warnings=[]`; constraint record has no warnings field. Clue-local warnings require a new schema/version. V2 canonical digest binds the ordered plan warning array.

### Closed detector registry

| Detector | Exact trigger | Canonical code |
|---|---|---|
| W001 | Authorized TRAKE labelled lines emitted and non-whitespace unlabeled prologue exists before first line | `EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED` |
| W002 | Lexical unit exact-prefix `Không tính` | `UNSUPPORTED_NEGATION_SCOPE` |
| W003 | H001 exact-prefix `Trước đó` fires | `AMBIGUOUS_TEMPORAL_LINK` |
| W004 | Exact source contains `trong đó`, `của họ`, or `Phần nguyên liệu này` at least once | `UNRESOLVED_COREFERENCE` |
| W005 | H001 leaves suffix | `UNSTRUCTURED_SUFFIX` |
| W006 | Special TRAKE path has no authorized structure | `NO_AUTHORIZED_SEGMENTATION` |
| W007 | Historical fixture/reference only; never inferred by current-year generic parser | `HISTORICAL_PATTERN_NOT_AUTHORIZED` |
| W008 | Reserved fixture/reference-only code; no generic current runtime detector in v1 | `UNSUPPORTED_SYMBOLIC_STRUCTURE` |

`cảnh này` is deliberately absent from W004. Multiple occurrences of the same literal produce one code. `STRUCTURER_FAILURE` may exist only as caller diagnostic outside canonical V2 warnings; current fixture authority does not require another warning code.

| Observable case | Output | Status | Ordered plan warnings | raw-1 |
|---|---|---|---|---|
| Generic one-block, no detector | exact whole source | `complete` | `[]` | retained |
| W002 and/or W004 with emitted blocks | finite blocks | `partial` | registry order | retained |
| H001 after emitted prefix | prefix blocks only | `partial` | W003, optional W004, W005 in registry order | retained |
| H001 before any clue | no semantic clue | `raw_only` | W003, optional W004, W005 in registry order | retained |
| Authorized q16 TRAKE form with prologue | exact E-lines | `partial` | W001 | retained |
| Unsupported TRAKE form | no semantic clue | `raw_only` | W006 | retained |
| Invalid Phase 1A base | no semantic clue | `failed` | `INVALID_BASE_PLAN` | original raw-1 |
| Historical reference fixture | no semantic clue | `raw_only` | W007 | retained |

C006 warnings serialize exactly `["AMBIGUOUS_TEMPORAL_LINK","UNRESOLVED_COREFERENCE","UNSTRUCTURED_SUFFIX"]`. E010 proves dedupe and registry order when source encounter order differs. No Markdown cell contains an unescaped status pipe.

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

| Priority | Observable v1 condition | Role |
|---|---|---|
| 1 | Special TRAKE labelled line emitted by STEP 1 | `event` |
| 2 | Final terminal QA block created by B002 | `none` |
| 3 | Exact C010 identity tuple and first-block span listed in STEP 7 | `context` |
| 4 | Generic KIS sole whole-source block | `none` |
| 5 | Other emitted generic KIS block, including pre-H001 prefix | `event` |
| 6 | Generic QA non-terminal block with at least one emitted temporal-marker constraint | `event` |
| 7 | Remaining generic QA non-terminal block | `none` |

Apply first matching row. Không có generic context classifier hoặc semantic intuition. BEFORE/AFTER/FIRST/LAST không là role enum members; marker constraints cũng không chứng minh temporal order. **P1B-D004 — ROUND_1_APPROVE / FINAL_LOCK_PENDING.**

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

Kind/operator allowlist được Round 1 approve:

- `temporal_marker`: `start_marker`, `end_marker`, `after_marker`, `next_marker`, `last_marker`;
- `quantity_marker`: `literal` — không parse numeric value, range hoặc units;

Exact temporal literal registry, quantity occurrence registry, scan/order/overlap algorithm được khóa tại mục 8 STEP 7. Không có free-form marker inference. `before_marker` chưa vào allowlist; `sequence_label` và `approx_gap_marker` chỉ là historical hypotheses. Relation, comparison, attribute, named entity, negation, OCR, answer, verifier state và normalized value đều chờ phase/authority sau. **P1B-D005 — ROUND_1_APPROVE / FINAL_LOCK_PENDING.**

## 13. `parser_confidence` proposal

Giữ field mà reviewed plan yêu cầu, nhưng không giả probability:

```text
type=closed string enum
allowed_v1={rule_exact}
meaning=approved deterministic rule matched and clue/span invariants passed
not_meaning=semantic truth, retrieval relevance, calibrated probability
```

`rule_exact` xác nhận finite lexical/block rule, span và hash, không xác nhận semantic truth. Clue có closed warning detector hit vẫn có thể được emit trong plan `partial`. Field này không điều khiển fallback độc lập, không suppress raw-1 và được serialize như exact string. Mở thêm enum chỉ bằng schema/version + fixture authority mới; numeric 0..1 bị reject vì không có calibration authority. **P1B-D006 — ROUND_1_APPROVE / FINAL_LOCK_PENDING.**

## 14. `required` semantics

- Candidate v1 chỉ cho `required=true` đối với semantic clue đã emit.
- Nghĩa: clue là một phần source-semantic cần giữ trong accepted parse; không phải execution guarantee, arm budget hoặc mandatory retrieval channel.
- Optional clues không được đề xuất ở Phase 1B; ambiguity không được biến thành `required=false` để né fallback.
- Coordination chỉ được giữ nguyên trong một clue hoặc raw-only; không tự biến mỗi noun phrase thành required clue.
- raw-1 tiếp tục `required=true` theo Phase 1A nhưng nằm ngoài semantic list.

**P1B-D007 — ROUND_1_APPROVE / FINAL_LOCK_PENDING.**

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
3. `semantic_structure_version=lossless-semantic-v1` version toàn bộ finite grammar, registries, total orders, status/role semantics và serialization.
4. V2 `canonical_digest` là SHA-256 của compact UTF-8 canonical JSON, sorted object keys, `ensure_ascii=false`, loại duy nhất field V2 `canonical_digest`.
5. Digest V2 bind exact `base_plan`, schema/version, status, raw_only, ordered semantic clues, ordered constraints trong mỗi clue và canonical ordered plan-level warning codes. Detector encounter order không thể đổi digest vì warning set được dedupe và sort theo registry total order trước serialization.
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
SYNTHETIC_CONTRACT_FIXTURE_COUNT=10
SYNTHETIC_REPRESENTATION_EDGE_COUNT=5
SYNTHETIC_VALIDATOR_EDGE_COUNT=1
SYNTHETIC_RULE_EDGE_COUNT=4
HISTORICAL_REFERENCE_FIXTURE_COUNT=6
TOTAL_FIXTURE_RECORD_COUNT=27
UNRESOLVED_FIXTURE_COUNT=11
```

`UNRESOLVED_FIXTURE_COUNT=11` chỉ là union của 5 current-year candidate `partial` và 6 historical references `raw_only`; synthetic rule edges không nhập metric này. Current-year status vẫn `complete=6`, `partial=5`, `raw_only=0`. Synthetic records không nằm trong contest denominator. Không aggregate 17 real-query records thành current-year accuracy denominator.

Mỗi JSONL record tách fixture metadata khỏi runtime schema, gồm `input_query_type` để rule fixtures không suy type từ ID. Tất cả 27 rows mang `authority_state=CANDIDATE_ROUND_2_DETERMINISM_REMEDIATED_PENDING_INDEPENDENT_REREVIEW`; `human_review_status` ghi provenance outcome nhưng không có nghĩa frozen/final-approved.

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
| P1B-E007 | arbitrary newline without terminator/prefix | `synthetic_rule_contract_edge`; one whole-source clue |
| P1B-E008 | H001 followed later by B001 | `synthetic_rule_contract_edge`; prefix only, no resume, canonical combined warnings |
| P1B-E009 | terminal negation QA | `synthetic_rule_contract_edge`; two blocks, warning without solving negation |
| P1B-E010 | repeated W004 + W002 encounter order | `synthetic_rule_contract_edge`; warning dedupe and total-order serialization |

E001-E005 là representation edges, E006 là validator-only edge, E007-E010 là parser-contract rule edges. Cả 10 có `current_year_gt=false`; không synthetic row nào authorize contest GT hoặc enter current-year denominator. E006 không authorize newline split; E007 chứng minh newline đơn thuần không split.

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

## 21. Consolidated structural decision record

| ID | Round 1 outcome | Current deterministic candidate | Final lock |
|---|---|---|---|
| P1B-D001 | APPROVE | V2 wrapper contains exact V1; raw-1 distinct and retained | PENDING |
| P1B-D002 | APPROVE | complete/partial/raw_only/failed; bool derived | PENDING |
| P1B-D003 | MODIFY_APPLIED | Round 2 replaces free-form boundary safety with finite STEP 0-7 grammar | PENDING |
| P1B-D004 | APPROVE | closed roles with total observable priority table | PENDING |
| P1B-D005 | APPROVE | closed temporal literals + exact authorized quantity occurrences | PENDING |
| P1B-D006 | APPROVE | closed `parser_confidence={rule_exact}`; not semantic probability | PENDING |
| P1B-D007 | APPROVE | every emitted semantic clue `required=true`; no execution meaning | PENDING |
| P1B-D008 | APPROVE | source-order IDs; duplicate text at distinct spans preserved | PENDING |
| P1B-D009 | APPROVE | semantic overlap forbidden; boundary equality allowed | PENDING |
| P1B-D010 | MODIFY_APPLIED | closed H001 `Trước đó` hard stop; prefix-only and no resume | PENDING |
| P1B-D011 | MODIFY_APPLIED | current-year non-colon TRAKE lines use precedence path; prologue policy unresolved; OLD colon historical | PENDING |
| P1B-D012 | APPROVE | pure offline allowlist; separately promote only after re-review/lock | PENDING |

Mọi D001-D012 Round-1 outcome đã được ghi; Round 2 chỉ operationalize determinism. Tất cả vẫn `FINAL_LOCK_PENDING`.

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

## 23. Human Review Round-2 determinism remediation audit trail

```text
review_round=2
review_type=human_requested_determinism_remediation
previous_candidate_head=f1e77f90e272250699076308a73bfbdd52a92fd8
p1_boundary_determinism=REMEDIATED_BY_FINITE_GRAMMAR
p1_warning_determinism=REMEDIATED_BY_CLOSED_REGISTRY
p2_d007_stale_text=FIXED
p2_markdown_pipe=FIXED
synthetic_rule_edges_added=P1B-E007,P1B-E008,P1B-E009,P1B-E010
round_2_candidate_jsonl_sha256=fcae8d1708be336cb6fc66a527a75e0b484f6c4545420c4e6e5765569778d996
final_authority_signoff=PENDING
```

Round 2 human-directed decisions: (1) khóa finite lexical/block grammar; (2) khóa warning enum/order/dedupe/placement; (3) thêm bốn rule edges; (4) sửa stale D007; (5) sửa Markdown table pipe. Đây không phải independent re-review hoặc final lock.

## 24. Proposed future Phase 1B implementation allowlist

Chỉ sau human approval + independent authority re-review:

1. `backend/aic/search_v2/query_plan.py` — add V2 wrapper/schema while preserving all V1 behavior/tests.
2. `backend/aic/search_v2/semantic_structurer.py` — new pure deterministic rules; standard library only.
3. `backend/aic/search_v2/__init__.py` — export approved pure symbols only.
4. `tests/test_aic_search_v2_semantic_structurer.py` — dedicated Phase 1B tests.
5. `tests/fixtures/aic_search_v2_phase1b_structure_v1.jsonl` — exact human-approved/frozen copy with explicit provenance and hash.

Không sửa existing Phase 1A test file. Không API/service/routes/frontend/workspace/snapshot/default/runtime config. Draft JSONL trong `docs/Plans` không được runtime/test consume như frozen authority; human-approved bytes phải được promoted bằng một separate reviewed action.

## 25. Future acceptance/test matrix — ROUND 2 DETERMINISTIC CANDIDATE

| TEST_ID | Input/fixture | Exact expected result | Contract |
|---|---|---|---|
| P1B-A001 | any valid base | exact V1 `base_plan` including raw-1 unchanged | source retention |
| P1B-B001 | every clue/constraint | exact slice equality + UTF-8 hash | span/hash integrity |
| P1B-C001 | same input 100 runs | same blocks, IDs, constraints, warnings, canonical bytes/digest | end-to-end determinism |
| P1B-BND001 | E007 | arbitrary newline does not split; one whole-source clue | boundary negative |
| P1B-BND002 | comma-only coordination | comma never starts block | boundary negative |
| P1B-BND003 | C002 | second sentence lacks B001/B002; exact separator merged; one whole-source clue | closed block registry |
| P1B-BND004 | C003/C009 | unit-start `Sau đó` creates new block; internal `tiếp đến` does not | exact-prefix boundary |
| P1B-BND005 | C010 | `Đầu tiên` and `Ngay sau` create blocks 2/3 | exact-prefix boundary |
| P1B-BND006 | C005 | `Đoạn clip kết thúc` creates block 2 | exact end prefix |
| P1B-BND007 | C004/C008/E009 | final terminal `?` creates QA block; answer/negation unsolved | B002 |
| P1B-BND008 | E008 | H001 emits prefix only and never resumes at later `Sau đó` | hard-stop no-resume |
| P1B-BND009 | q16 as `trake` vs same text as `kis` | E-lines only on `trake` special path | query-type precedence |
| P1B-BND010 | OLD colon E-label | does not match current TRAKE regex or enter current parser authority | OLD separation |
| P1B-POL001 | C006 | U2 `Trước đó`; one prefix event clue; exact three-warning canonical array | finite C006 policy |
| P1B-POL002 | C009 | U2 `Sau đó`; two event clues; W004 only | finite C009 policy |
| P1B-POL003 | C011 | U1+CRLF+U2 and U3+CRLF+U4; W004 only | finite C011 policy |
| P1B-WRN001 | unknown warning code | validator rejects record | closed warning enum |
| P1B-WRN002 | E010 duplicate `trong đó` hits | one `UNRESOLVED_COREFERENCE` | warning dedupe |
| P1B-WRN003 | all fixtures | warnings plan-level only; every clue `warnings=[]`; constraints have no warning field | warning placement |
| P1B-WRN004 | E010 | negation warning serialized before coreference despite encounter order | warning total order |
| P1B-WRN005 | same logical warning set in different detector orders | identical ordered warning array and V2 digest | digest determinism |
| P1B-G001 | C003/C004/C005/C010 | only exact temporal literal registry hits become constraints | finite temporal constraints |
| P1B-G002 | current quantity fixtures + C004 | only exact authorized occurrence tuples emit; C004 `một người` does not | finite quantity constraints |
| P1B-H001 | role fixtures | STEP 7 role priority reproduces exact fixture roles; no generic context classifier | role determinism |
| P1B-I001 | E001-E005 | combining/non-BMP/CRLF/whitespace retained without normalization | representation integrity |
| P1B-I002 | E006 direct validator input | duplicate text/hash, distinct spans/IDs; no parser newline authority | validator-only edge |
| P1B-J001 | generated overlap/unknown field/operator | low-level validator rejects | schema fail-closed |
| P1B-K001 | invalid Phase 1A base | failed, zero clues, `INVALID_BASE_PLAN` | base gate |
| P1B-L001 | import/call audit | no model/LLM/network/service/API/OCR dependency | purity |
| P1B-M001 | Git diff/default audit | no runtime caller, frontend, snapshot, ranking or default impact | scope safety |

Historical H001-H006 chỉ test fail-closed/raw retention và class separation; không được tính parser accuracy hoặc current-year pass denominator.

## 26. Future Phase 1B done criteria — DRAFT

1. Human Review Round 1 outcomes và Round 2 determinism remediation remain faithfully applied; không item nào bị gọi final lock.
2. Independent re-review validates exact Round-2 fixture bytes/hash, finite grammar và Tier A/B/C separation.
3. Only approved allowlist files change.
4. Phase 1A code behavior/tests remain byte/behavior compatible.
5. Every approved clue/constraint exact-slice/hash test passes.
6. STEP 0-7, registries, IDs, constraint order, role priority, warning total order, serialization và digest deterministic.
7. raw-1 and intake `source_sha256` unchanged for every status.
8. H001/no-resume, TRAKE precedence, generic whole-source and closed detectors follow exact finite policy; no semantic boundary judgment exists.
9. No historical rule becomes current authority without a new human decision/current-year fixture.
10. No Phase 1C intents, retrieval, OCR, runtime/API/frontend/snapshot wiring.
11. No network/model calls/import side effects.
12. Full Phase 1A regression + dedicated Phase 1B tests/static hygiene pass.
13. Production defaults and outputs remain untouched; runtime benchmark remains not applicable.

## 27. Security và integrity invariants

- Validate exact V1 digest before deriving V2; never repair tampered input.
- Canonical digest includes base plan, semantic version, status, clues, constraints and warnings.
- Stable closed enums/codes; reject unknown fields/operators in low-level validator.
- Warning codes are a closed enum, logical-set deduped, serialized only in registry order at plan level; clue warnings stay empty.
- Bound output by source length/rule count; no recursion over arbitrary grammar, no external IO.
- Never normalize before indexing, never log/serialize a paraphrase as source authority.
- Fixture class/authority scope must be validated; historical/synthetic rows cannot enter current-year denominator.
- Draft/non-locked fixtures cannot be loaded as production or frozen test authority.
- Any schema/rule/fixture mutation changes version/hash and invalidates prior review.

## 28. Negative scope matrix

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

## 29. Human approval checklist

Structural decisions:

- [x] ROUND 1: P1B-D001..D012 outcomes recorded; 9 APPROVE and 3 MODIFY_APPLIED.
- [x] ROUND 1: V2/raw-1/status/digest semantics retained.
- [x] ROUND 1: boundary-first rule ordering replaces global ambiguity stop.
- [x] ROUND 1: temporal_role/constraints/confidence/required/ID/overlap semantics retained.
- [x] ROUND 1: current-year q16 non-colon E-lines separated from unresolved `context_is_event` policy and OLD colon form.
- [x] ROUND 1: future implementation allowlist/promotion procedure retained.
- [x] ROUND 2: finite lexical sentence/block grammar replaces dependency/boundary judgment.
- [x] ROUND 2: H001 hard stop and no-resume semantics locked.
- [x] ROUND 2: temporal-role and constraint assignment made observable and total.
- [x] ROUND 2: warning enum/order/dedupe/placement locked.
- [x] ROUND 2: stale D007 and Markdown pipe defects fixed.

Fixtures:

- [x] ROUND 1: C001..C011 outcome recorded; seven unchanged and four modifications applied.
- [x] ROUND 1: E001..E005 retained as contract edges; E006 changed to validator-only edge.
- [x] ROUND 1: H001..H006 kept stress-test-only and excluded from denominator.
- [x] ROUND 2: E007-E010 added as parser-contract-only rule edges.
- [ ] Independent re-review records the exact Round-2 fixture JSONL SHA.
- [ ] Independent authority re-review completed before setting locked/executable.

Checked boxes above record Human Review Round 1/2 directions only. They are not final authority sign-off.

## 30. Final readiness status

```text
TEMPORAL_ROLE_PROPOSAL_READY=true
CONSTRAINT_SCHEMA_PROPOSAL_READY=true
PARSER_CONFIDENCE_PROPOSAL_READY=true
SEGMENTATION_RULES_READY=true
AMBIGUITY_POLICY_READY=true
IMPLEMENTATION_ALLOWLIST_PROPOSED=true
ACCEPTANCE_MATRIX_READY=true
HUMAN_REVIEW_ROUND_1_APPLIED=true
HUMAN_REVIEW_ROUND_2_APPLIED=true
P1_BOUNDARY_DETERMINISM_CLOSED=true
P1_WARNING_DETERMINISM_CLOSED=true
P2_D007_STALE_TEXT_FIXED=true
P2_MARKDOWN_TABLE_FIXED=true
RULE_ORDERING_CONSISTENT=true
GLOBAL_AMBIGUITY_STOP_REMOVED=true
FINITE_BOUNDARY_GRAMMAR_LOCKED=true
GENERIC_DEPENDENCY_REASONING_REMOVED=true
HARD_STOP_NO_RESUME_LOCKED=true
WARNING_REGISTRY_CLOSED=true
WARNING_TOTAL_ORDER_LOCKED=true
WARNING_DEDUP_LOCKED=true
WARNING_PLACEMENT_PLAN_ONLY=true
C006_C009_C011_POLICY_CONSISTENT=true
OLD_AUTHORITY_SEPARATION_PRESERVED=true
E006_DOES_NOT_AUTHORIZE_NEWLINE_SPLIT=true
E007_ARBITRARY_NEWLINE_NO_SPLIT=true
E008_HARD_STOP_NO_RESUME=true
E009_NEGATION_STRUCTURE_ONLY=true
E010_WARNING_ORDER_DETERMINISTIC=true
IMPLEMENTABILITY_GATE=true

FINAL_FIXTURE_JSONL_SHA256=fcae8d1708be336cb6fc66a527a75e0b484f6c4545420c4e6e5765569778d996

HUMAN_DECISION_COUNT=12
HUMAN_APPROVAL_COMPLETE=false
PHASE_1B_AUTHORITY_LOCKED=false
PHASE_1B_EXECUTABLE=false
```

Packet này đã áp dụng Round 2 determinism remediation và sẵn sàng cho một independent re-review mới, nhưng chưa trao authority implementation. Workflow tiếp theo là independent re-review Round 2 → final human lock → retry Phase 1B.
