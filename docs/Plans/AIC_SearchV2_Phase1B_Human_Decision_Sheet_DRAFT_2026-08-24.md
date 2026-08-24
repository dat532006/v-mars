# AIC Search V2 Phase 1B Human Decision Sheet — DRAFT — 2026-08-24

> **DRAFT / ROUND_4_HARD_STOP_PRECEDENCE_CLOSED / PENDING_FINAL_INDEPENDENT_REREVIEW**
> Human Review Round 1/2/3/4 directions đã được ghi bên dưới. Mọi checkbox `[ ]` còn lại là **FINAL_AUTHORITY_SIGNOFF**, chưa được pre-select và không tự động khóa authority.

## Fast status

```text
BASE_SHA=90455e5facc88c12bfc78d303391a628c57270c8
ROUND1_AUTHORITY_HEAD=f1e77f90e272250699076308a73bfbdd52a92fd8
ROUND2_AUTHORITY_HEAD=8ccc53096f6b7a5d3100d593c6ed1aca26183581
ROUND3_AUTHORITY_HEAD=420326560e8efde6983b4ee8bac3010a1275891f
HUMAN_REVIEW_ROUND_1_APPLIED=true
HUMAN_REVIEW_ROUND_2_APPLIED=true
HUMAN_REVIEW_ROUND_3_APPLIED=true
HUMAN_REVIEW_ROUND_4_APPLIED=true
CURRENT_YEAR_CORE_FIXTURE_COUNT=11
SYNTHETIC_CONTRACT_FIXTURE_COUNT=18
SYNTHETIC_REPRESENTATION_EDGE_COUNT=5
SYNTHETIC_VALIDATOR_EDGE_COUNT=1
SYNTHETIC_RULE_EDGE_COUNT=9
SYNTHETIC_INPUT_CONTRACT_EDGE_COUNT=3
HISTORICAL_REFERENCE_FIXTURE_COUNT=6
UNRESOLVED_FIXTURE_COUNT=11
CURRENT_YEAR_COMPLETE_COUNT=6
CURRENT_YEAR_PARTIAL_COUNT=5
CURRENT_YEAR_RAW_ONLY_COUNT=0
FINAL_FIXTURE_JSONL_SHA256=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
P1_CONSTRAINT_COLLISION_CLOSED=true
P1_WARNING_SCOPE_CLOSED=true
P1_INVALID_BASE_CONTRACT_CLOSED=true
P1_ACCEPTANCE_MATRIX_CLOSED=true
P1_SOURCE_INITIAL_HARD_STOP_CLOSED=true
H001_PRECEDENCE_OVER_B001=true
H001_PRECEDENCE_OVER_B002=true
H001_PRECEDENCE_OVER_B003=true
SOURCE_INITIAL_H001_FIXTURE_ID=P1B-E018
SOURCE_INITIAL_H001_FIXTURE_VALID=true
STATUS_DERIVATION_OPERATIONAL=true
WARNING_REGISTRY_CLOSED=true
CONSTRAINT_ORDERING_DETERMINISTIC=true
V2_CANONICAL_SERIALIZATION_OPERATIONAL=true
V2_DIGEST_DETERMINISTIC=true
ACCEPTANCE_MATRIX_COMPLETE=true
IMPLEMENTABILITY_GATE=true
HUMAN_DECISION_COUNT=20
HUMAN_APPROVAL_COMPLETE=false
PHASE_1B_AUTHORITY_LOCKED=false
PHASE_1B_EXECUTABLE=false
```

- **Tier A:** R1_NEW current-year candidates; individually reviewable nhưng chưa là GT/frozen.
- **Tier B:** 5 representation edges + 1 validator-only edge + 9 parser-rule edges + 3 input-contract edges; tất cả `current_year_gt=false`.
- **Tier C:** R1_OLD/R2_OLD/R3_OLD; `architecture_stress_test_only`, `current_year_gt=false`.

## A. Structural decisions

| ID | Decision | Current deterministic candidate | HUMAN_REVIEW_HISTORY | FINAL_AUTHORITY_SIGNOFF |
|---|---|---|---|---|
| P1B-D001 | Envelope/version/raw-1 | validated complete V1 preserves raw-1; valid failed maps to failed V2; invalid has no V2 | **R1 APPROVE; R3 INPUT CONTRACT CLOSED** | [ ] PENDING |
| P1B-D002 | Status/`raw_only` | exact total derivation; invalid input has no V2 status; bool derived | **R1 APPROVE; R3 OPERATIONALIZED** | [ ] PENDING |
| P1B-D003 | Parser scope/order | finite STEP 0-7 lexical/block grammar; no semantic boundary classifier | **R1 MODIFY; R2 DETERMINISM REMEDIATED** | [ ] PENDING |
| P1B-D004 | `temporal_role` | closed roles + total observable priority table | **R1 APPROVE; R2 OPERATIONALIZED** | [ ] PENDING |
| P1B-D005 | Constraints | closed literals/quantity tuples; canonical overlap selection; IDs assigned after selection | **R1 APPROVE; R2 OPERATIONALIZED; R3 COLLISION CLOSED** | [ ] PENDING |
| P1B-D006 | `parser_confidence` | closed `{rule_exact}`; not semantic probability | **APPROVE** | [ ] PENDING |
| P1B-D007 | `required` | all emitted true; no optional/execution meaning | **APPROVE** | [ ] PENDING |
| P1B-D008 | IDs/order/duplicates | sem-NNN source order; preserve different spans | **APPROVE** | [ ] PENDING |
| P1B-D009 | Overlap | extraction greedily prevents constraint overlap; low-level serialized overlap rejected | **R1 APPROVE; R3 CANONICALIZED** | [ ] PENDING |
| P1B-D010 | Partial/failure | H001 is tested before B001/B002/B003, including unit 1; zero emitted clues gives `raw_only`, otherwise `partial`; no resume; whole-source W002/W004 unaffected; valid failed V1 only serialized failed path | **R1 MODIFY; R2 REMEDIATED; R3 SCOPE CLOSED; R4 PRECEDENCE CLOSED** | [ ] PENDING |
| P1B-D011 | TRAKE context/E-label | query-type-gated precedence path; non-colon lines only; prologue unresolved; OLD colon historical | **R1 MODIFY; R2 DETERMINISM REMEDIATED** | [ ] PENDING |
| P1B-D012 | Allowlist/promotion | pure modules/tests; promote only after re-review/lock | **APPROVE** | [ ] PENDING |

Canonical status wording audit: `P1B-D001..D012 = ROUND_1_APPROVE_OR_MODIFY_RECORDED / FINAL_LOCK_PENDING`; specifically `P1B-D007 — ROUND_1_APPROVE / FINAL_LOCK_PENDING`.

## B. CURRENT-YEAR CORE fixture decisions — R1_NEW only

### P1B-C001 — R1_NEW / query-p1-25-kis

- HUMAN_REVIEW_ROUND_1_OUTCOME: **APPROVE_UNCHANGED**
- Candidate status: `complete`; raw-only: `false`
- Source SHA authority: `authoritative`; source SHA: `aa9eec58dce5a8debeba82340342f8fce2334acfbf3776637b0532cd1316620f`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-25-kis.txt`

Exact source text (visible newline markers where needed):

```text
Hai bạn học sinh mặc đồng phục áo trắng, quần xanh, quàng khăn đỏ đang làm MC trên một sân khấu tại trường học, phía sau là một bộ trống cơ màu đỏ và một cây đàn piano.
```

Proposed semantic clues:

- `sem-001` span `[0,168)`, role `none`, required=`true`, confidence=`rule_exact`: `Hai bạn học sinh mặc đồng phục áo trắng, quần xanh, quàng khăn đỏ đang làm MC trên một sân khấu tại trường học, phía sau là một bộ trống cơ màu đỏ và một cây đàn piano.`
- Warnings: none
- Short rationale: Single-scene source stays one exact semantic clue.
- Ambiguity: None detected by the proposed bounded rules.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

### P1B-C002 — R1_NEW / query-p1-1-kis

- HUMAN_REVIEW_ROUND_1_OUTCOME: **APPROVE_UNCHANGED**
- Candidate status: `complete`; raw-only: `false`
- Source SHA authority: `authoritative`; source SHA: `1579455bb7f5b2138e7887f3f7bb401951ddc74e44f72adfa72843ff1ddd453d`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-1-kis.txt`

Exact source text (visible newline markers where needed):

```text
Cảnh quay một nhóm hơn 5 người xếp thành hàng tập thể dục, cùng thực hiện động tác hai tay chạm mũi chân. Trong nhóm chỉ có một người đeo kính và ba người đội nón có màu đỏ.
```

Proposed semantic clues:

- `sem-001` span `[0,173)`, role `none`, required=`true`, confidence=`rule_exact`: `Cảnh quay một nhóm hơn 5 người xếp thành hàng tập thể dục, cùng thực hiện động tác hai tay chạm mũi chân. Trong nhóm chỉ có một người đeo kính và ba người đội nón có màu đỏ.`
  - `sem-001-k001` `quantity_marker/literal` span `[19,30)`: `hơn 5 người`
  - `sem-001-k002` `quantity_marker/literal` span `[124,133)`: `một người`
  - `sem-001-k003` `quantity_marker/literal` span `[146,154)`: `ba người`
- Warnings: none
- Short rationale: Keeps simultaneous attributes together while preserving three literal quantities.
- Ambiguity: No noun-phrase splitting or attribute ontology is proposed.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

### P1B-C003 — R1_NEW / query-p1-2-kis

- HUMAN_REVIEW_ROUND_1_OUTCOME: **APPROVE_UNCHANGED**
- Candidate status: `complete`; raw-only: `false`
- Source SHA authority: `authoritative`; source SHA: `d66b15c11d2f152ba64f2d89925fa300ce40846b0774d4a852fabaf37614add0`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-2-kis.txt`

Exact source text (visible newline markers where needed):

```text
Đoạn phim bắt đầu bằng một bản đồ, trên đó một loại công trình thủy lợi lần lượt xuất hiện bốn lần. Sau đó chuyển sang cảnh một con đập được quay từ trên cao, tiếp đến là cảnh cận con đập dưới trời mưa.
```

Proposed semantic clues:

- `sem-001` span `[0,99)`, role `event`, required=`true`, confidence=`rule_exact`: `Đoạn phim bắt đầu bằng một bản đồ, trên đó một loại công trình thủy lợi lần lượt xuất hiện bốn lần.`
  - `sem-001-k001` `temporal_marker/start_marker` span `[10,17)`: `bắt đầu`
  - `sem-001-k002` `quantity_marker/literal` span `[91,98)`: `bốn lần`
- `sem-002` span `[100,202)`, role `event`, required=`true`, confidence=`rule_exact`: `Sau đó chuyển sang cảnh một con đập được quay từ trên cao, tiếp đến là cảnh cận con đập dưới trời mưa.`
  - `sem-002-k001` `temporal_marker/after_marker` span `[100,106)`: `Sau đó`
  - `sem-002-k002` `temporal_marker/next_marker` span `[159,167)`: `tiếp đến`
- Warnings: none
- Short rationale: Two explicit sentence-level event blocks with literal transition markers.
- Ambiguity: The comma-internal sequence is retained as one clue; it is not over-segmented.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

### P1B-C004 — R1_NEW / query-p1-3-qa

- HUMAN_REVIEW_ROUND_1_OUTCOME: **APPROVE_UNCHANGED**
- Candidate status: `complete`; raw-only: `false`
- Source SHA authority: `authoritative`; source SHA: `f237c85e350348852fd9c115657a84b355452b05524a2e4ce9f3e21e478c026a`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-3-qa.txt`

Exact source text (visible newline markers where needed):

```text
Hình ảnh một con cá được đặt lên cân, sau đó có cảnh một con cá khác cùng loại bị một người cầm đuôi. Con số hiển thị cuối cùng trên cân là bao nhiêu?
```

Proposed semantic clues:

- `sem-001` span `[0,101)`, role `event`, required=`true`, confidence=`rule_exact`: `Hình ảnh một con cá được đặt lên cân, sau đó có cảnh một con cá khác cùng loại bị một người cầm đuôi.`
  - `sem-001-k001` `temporal_marker/after_marker` span `[38,44)`: `sau đó`
- `sem-002` span `[102,150)`, role `none`, required=`true`, confidence=`rule_exact`: `Con số hiển thị cuối cùng trên cân là bao nhiêu?`
  - `sem-002-k001` `temporal_marker/last_marker` span `[118,127)`: `cuối cùng`
- Warnings: none
- Short rationale: Separates the exact visual context from the exact terminal QA sentence without solving it.
- Ambiguity: OCR routing and answer extraction remain Phase 1C/later concerns.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

### P1B-C005 — R1_NEW / query-p1-5-kis

- HUMAN_REVIEW_ROUND_1_OUTCOME: **APPROVE_UNCHANGED**
- Candidate status: `complete`; raw-only: `false`
- Source SHA authority: `authoritative`; source SHA: `fc49ba8d25ebcdd43d0e2389205ec8f4dab5f80ef25263fad0cd5ffb37ac2e4f`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-5-kis.txt`

Exact source text (visible newline markers where needed):

```text
Đoạn clip bắt đầu bằng việc đậu hà lan được bỏ vào với mực đang được xào trên chảo, bên cạnh là đĩa hành tây và ớt đỏ thái lát chuẩn bị cho vào món ăn. Đoạn clip kết thúc với khung quay chậm (slow motion) cảnh lắc chảo trên bếp lửa.
```

Proposed semantic clues:

- `sem-001` span `[0,151)`, role `event`, required=`true`, confidence=`rule_exact`: `Đoạn clip bắt đầu bằng việc đậu hà lan được bỏ vào với mực đang được xào trên chảo, bên cạnh là đĩa hành tây và ớt đỏ thái lát chuẩn bị cho vào món ăn.`
  - `sem-001-k001` `temporal_marker/start_marker` span `[10,17)`: `bắt đầu`
- `sem-002` span `[152,232)`, role `event`, required=`true`, confidence=`rule_exact`: `Đoạn clip kết thúc với khung quay chậm (slow motion) cảnh lắc chảo trên bếp lửa.`
  - `sem-002-k001` `temporal_marker/end_marker` span `[162,170)`: `kết thúc`
- Warnings: none
- Short rationale: Explicit start and end sentences form two source-bound event clues.
- Ambiguity: Parenthetical English is preserved verbatim and not normalized.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

### P1B-C006 — R1_NEW / query-p1-12-kis

- HUMAN_REVIEW_ROUND_1_OUTCOME: **APPROVE_UNCHANGED**
- Candidate status: `partial`; raw-only: `false`
- Source SHA authority: `authoritative`; source SHA: `6ec9be33b0ae5cb4c181e58f35de6729922b9e57e56b696e4a3c2580fb27d43b`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-12-kis.txt`

Exact source text (visible newline markers where needed):

```text
Có thể thấy trong cảnh quay có 4 tài xế xe ôm công nghệ trong trạm xăng, trong đó 3 người đứng đợi còn 1 người lái xe từ trái sang phải khung hình. Trước đó là cảnh một người đậy nắp bình xăng xe máy của họ. Có thông tin về giá dầu mazut được hiển thị trong khung hình.
```

Proposed semantic clues:

- `sem-001` span `[0,147)`, role `event`, required=`true`, confidence=`rule_exact`: `Có thể thấy trong cảnh quay có 4 tài xế xe ôm công nghệ trong trạm xăng, trong đó 3 người đứng đợi còn 1 người lái xe từ trái sang phải khung hình.`
  - `sem-001-k001` `quantity_marker/literal` span `[31,39)`: `4 tài xế`
  - `sem-001-k002` `quantity_marker/literal` span `[82,89)`: `3 người`
  - `sem-001-k003` `quantity_marker/literal` span `[103,110)`: `1 người`
- Warnings: `AMBIGUOUS_TEMPORAL_LINK`, `UNRESOLVED_COREFERENCE`, `UNSTRUCTURED_SUFFIX`
- Short rationale: Retains the independently bounded first sentence and leaves the before/OCR suffix under raw-1.
- Ambiguity: The phrase 'Trước đó' reverses source chronology and 'của họ' requires coreference.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

### P1B-C007 — R1_NEW / query-p1-16-trake

- HUMAN_REVIEW_ROUND_1_OUTCOME: **MODIFY_APPLIED**
- Candidate status: `partial`; raw-only: `false`
- Source SHA authority: `authoritative`; source SHA: `637623310fdd62b7b927cfa2c71e84fecb31a383c7b6270584662a995bd3f075`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-16-trake.txt`

Exact source text (visible newline markers where needed):

```text
Đoạn video bắt đầu bằng ảnh cận đầu một con lân trắng, mũi đỏ, bên cạnh lá cờ trắng viền đỏ.␍␊E1 Khoảnh khắc đầu tiên xuất hiện đầy đủ hai con rồng vàng đang xoay vòng.␍␊E2 Khoảnh khắc đầu tiên con lân hoàn tất cú xoay người trên các thanh trụ (thời điểm đâu tiên các chân của lân đặt trên trụ sau khi xoay).␍␊E3 Khoảnh khắc đầu tiên dùi chạm vào kẻng đồng múa lân.
```

Proposed semantic clues:

- `sem-001` span `[94,168)`, role `event`, required=`true`, confidence=`rule_exact`: `E1 Khoảnh khắc đầu tiên xuất hiện đầy đủ hai con rồng vàng đang xoay vòng.`
- `sem-002` span `[170,308)`, role `event`, required=`true`, confidence=`rule_exact`: `E2 Khoảnh khắc đầu tiên con lân hoàn tất cú xoay người trên các thanh trụ (thời điểm đâu tiên các chân của lân đặt trên trụ sau khi xoay).`
- `sem-003` span `[310,365)`, role `event`, required=`true`, confidence=`rule_exact`: `E3 Khoảnh khắc đầu tiên dùi chạm vào kẻng đồng múa lân.`
- Constraints: none; không tạo first-marker semantics.
- Warnings: `EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED`
- Short rationale: Current-year TRAKE non-colon E-lines are exact source-bound event blocks.
- Ambiguity: Unlabelled prologue không được emit; pure structurer không import manifest `context_is_event=true`. OLD colon form vẫn historical-only.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

### P1B-C008 — R1_NEW / query-p1-15-qa

- HUMAN_REVIEW_ROUND_1_OUTCOME: **MODIFY_APPLIED**
- Candidate status: `partial`; raw-only: `false`
- Source SHA authority: `authoritative`; source SHA: `f4678072b92a852f85dec7abb412192609f1eca137aedf5f70116f1a6808551e`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-15-qa.txt`

Exact source text (visible newline markers where needed):

```text
Bản đồ phân bố động đất tại một vùng trên thế giới, với một bảng chú giải phía bên trái gồm các kí hiệu nhiều màu sắc tương ứng với các vị trí tâm chấn có cấp độ động đất khác nhau. Không tính bảng chú giải, có bao nhiêu vị trí ghi nhận động đất cấp độ 4?
```

Proposed semantic clues:

- `sem-001` span `[0,181)`, role `none`, required=`true`, confidence=`rule_exact`: `Bản đồ phân bố động đất tại một vùng trên thế giới, với một bảng chú giải phía bên trái gồm các kí hiệu nhiều màu sắc tương ứng với các vị trí tâm chấn có cấp độ động đất khác nhau.`
- `sem-002` span `[182,255)`, role `none`, required=`true`, confidence=`rule_exact`: `Không tính bảng chú giải, có bao nhiêu vị trí ghi nhận động đất cấp độ 4?`
- Constraints: none; không tạo negation operator.
- Warnings: `UNSUPPORTED_NEGATION_SCOPE`
- Short rationale: Sentence segmentation is exact and safe; exclusion text is preserved verbatim.
- Ambiguity: Negation/exclusion semantics remain unresolved and keep plan `partial`.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

### P1B-C009 — R1_NEW / query-p1-20-kis

- HUMAN_REVIEW_ROUND_1_OUTCOME: **MODIFY_APPLIED**
- Candidate status: `partial`; raw-only: `false`
- Source SHA authority: `authoritative`; source SHA: `404a7fcfd32bc98a19730998b0dd75fd575635119e9abb6b4c6ed2a591d119cd`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-20-kis.txt`

Exact source text (visible newline markers where needed):

```text
Ba người đang đi bộ xuống một con dốc trong cơn mưa, có 2 người cầm dù, trong đó người cầm dù đi sau lại mặc một chiếc áo mưa có in hình con gấu ở sau lưng. Sau đó ta thấy nhiều người đang cùng nhau bước về hướng một căn nhà thông qua một con đường đất, bên cạnh là một cái ao.
```

Proposed semantic clues:

- `sem-001` span `[0,156)`, role `event`, required=`true`, confidence=`rule_exact`: `Ba người đang đi bộ xuống một con dốc trong cơn mưa, có 2 người cầm dù, trong đó người cầm dù đi sau lại mặc một chiếc áo mưa có in hình con gấu ở sau lưng.`
- `sem-002` span `[157,277)`, role `event`, required=`true`, confidence=`rule_exact`: `Sau đó ta thấy nhiều người đang cùng nhau bước về hướng một căn nhà thông qua một con đường đất, bên cạnh là một cái ao.`
  - `sem-002-k001` `temporal_marker/after_marker` span `[157,163)`: `Sau đó`
- Warnings: `UNRESOLVED_COREFERENCE`
- Short rationale: B001 exact-prefix `Sau đó` deterministically creates two blocks; W004 leaves referents unresolved.
- Ambiguity: `trong đó` and group references are retained verbatim; no referent is claimed resolved.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

### P1B-C010 — R1_NEW / query-p1-24-kis

- HUMAN_REVIEW_ROUND_1_OUTCOME: **APPROVE_UNCHANGED**
- Candidate status: `complete`; raw-only: `false`
- Source SHA authority: `authoritative`; source SHA: `5dfe200499a91493c6fb27cf41d5fe360fe883dc0fc7c1021612ebb0d9530452`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-24-kis.txt`

Exact source text (visible newline markers where needed):

```text
Đoạn clip được cắt từ một phóng sự về một nhóm các nghệ nhân làm nghề đan lát các sản phẩm thủ công từ cây lục bình. Đầu tiên là một cảnh lia cam duy nhất từ trái sang phải, theo thứ tự ta thấy 4 sản phẩm: túi xách, chậu hoa, bộ ấm tách trà và túi xách. Ngay sau cảnh này, người phụ nữ bên trái lấy một tách trà trong bộ ấm tách và nâng niu trong khi nghe người phụ nữ bên phải trò chuyện.
```

Proposed semantic clues:

- `sem-001` span `[0,116)`, role `context`, required=`true`, confidence=`rule_exact`: `Đoạn clip được cắt từ một phóng sự về một nhóm các nghệ nhân làm nghề đan lát các sản phẩm thủ công từ cây lục bình.`
- `sem-002` span `[117,253)`, role `event`, required=`true`, confidence=`rule_exact`: `Đầu tiên là một cảnh lia cam duy nhất từ trái sang phải, theo thứ tự ta thấy 4 sản phẩm: túi xách, chậu hoa, bộ ấm tách trà và túi xách.`
  - `sem-002-k001` `temporal_marker/start_marker` span `[117,125)`: `Đầu tiên`
  - `sem-002-k002` `quantity_marker/literal` span `[194,204)`: `4 sản phẩm`
- `sem-003` span `[254,389)`, role `event`, required=`true`, confidence=`rule_exact`: `Ngay sau cảnh này, người phụ nữ bên trái lấy một tách trà trong bộ ấm tách và nâng niu trong khi nghe người phụ nữ bên phải trò chuyện.`
  - `sem-003-k001` `temporal_marker/next_marker` span `[254,262)`: `Ngay sau`
- Warnings: none
- Short rationale: Context plus explicit first/next event sentences are source-bound.
- Ambiguity: Internal object ordering stays inside one clue; no symbolic expansion is attempted.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

### P1B-C011 — R1_NEW / query-p1-8-kis

- HUMAN_REVIEW_ROUND_1_OUTCOME: **MODIFY_APPLIED**
- Candidate status: `partial`; raw-only: `false`
- Source SHA authority: `authoritative`; source SHA: `17b72e59d780a085dd1056e891c8ec683245eba2e8a7ff3435445bbfea0708ff`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-8-kis.txt`

Exact source text (visible newline markers where needed):

```text
Người đầu bếp lần lượt đặt các miếng nguyên liệu dạng thanh và những lát cắt hình hoa vào một đĩa đang được hấp trong nồi.␍␊Các nguyên liệu được dùng đũa sắp xếp xen kẽ xung quanh phần thức ăn đã có sẵn trên đĩa.␍␊Sau đó, đầu bếp dùng muỗng lấy thêm một loại nguyên liệu mềm từ tô thủy tinh.␍␊Phần nguyên liệu này được đặt vào giữa đĩa, xung quanh là các miếng dạng thanh và hình hoa đã được sắp xếp trước đó.
```

Proposed semantic clues:

- `sem-001` span `[0,212)`, role `event`, required=`true`, confidence=`rule_exact`: `Người đầu bếp lần lượt đặt các miếng nguyên liệu dạng thanh và những lát cắt hình hoa vào một đĩa đang được hấp trong nồi.␍␊Các nguyên liệu được dùng đũa sắp xếp xen kẽ xung quanh phần thức ăn đã có sẵn trên đĩa.`
- `sem-002` span `[214,409)`, role `event`, required=`true`, confidence=`rule_exact`: `Sau đó, đầu bếp dùng muỗng lấy thêm một loại nguyên liệu mềm từ tô thủy tinh.␍␊Phần nguyên liệu này được đặt vào giữa đĩa, xung quanh là các miếng dạng thanh và hình hoa đã được sắp xếp trước đó.`
  - `sem-002-k001` `temporal_marker/after_marker` span `[214,220)`: `Sau đó`
- Warnings: `UNRESOLVED_COREFERENCE`
- Short rationale: Exactly two multiline blocks preserve immediate antecedents and original CRLF.
- Ambiguity: `trước đó` remains an unresolved cross-block reference; no four-clue split is authorized.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

## C. Synthetic contract-edge review

Synthetic rows không phải contest GT và không thuộc current-year parser accuracy denominator.

| Fixture | Contract edge | Candidate expectation | HUMAN_REVIEW_HISTORY | FINAL_AUTHORITY_SIGNOFF |
|---|---|---|---|---|
| P1B-E001 | precomposed Vietnamese | exact full-source clue/span/hash | **APPROVE_EDGE** | [ ] PENDING |
| P1B-E002 | combining marks | no normalization; differs from E001 | **APPROVE_EDGE** | [ ] PENDING |
| P1B-E003 | emoji/non-BMP | Python code-point span | **APPROVE_EDGE** | [ ] PENDING |
| P1B-E004 | CRLF | CRLF retained; exact approved transition blocks | **APPROVE_EDGE** | [ ] PENDING |
| P1B-E005 | edge whitespace | whitespace remains inside clue | **APPROVE_EDGE** | [ ] PENDING |
| P1B-E006 | duplicate substring | manually constructed duplicate clues at validator/schema level; arbitrary newline split not authorized | **MODIFY_APPLIED** | [ ] PENDING |
| P1B-E007 | arbitrary newline | one exact whole-source clue; newline alone does not split | **ROUND_2_ADDED_RULE_EDGE** | [ ] PENDING |
| P1B-E008 | H001 then later B001 | prefix clue only; no resume; canonical warnings | **ROUND_2_ADDED_RULE_EDGE** | [ ] PENDING |
| P1B-E009 | terminal negation QA | two exact blocks; plan-level negation warning only | **ROUND_2_ADDED_RULE_EDGE** | [ ] PENDING |
| P1B-E010 | duplicate/opposite-order warnings | dedupe logical set and serialize registry order | **ROUND_2_ADDED_RULE_EDGE** | [ ] PENDING |
| P1B-E011 | overlapping `Ngay sau` / `sau đó` | only `next_marker/Ngay sau`; rejected overlap consumes no ID | **ROUND_3_ADDED_RULE_EDGE** | [ ] PENDING |
| P1B-E012 | H001 then later `Không tính` | prefix only; W002 still emitted after hard stop | **ROUND_3_ADDED_RULE_EDGE** | [ ] PENDING |
| P1B-E013 | wrong V1 digest | invalid input; typed `INVALID_BASE_PLAN`; no V2 bytes/digest | **ROUND_3_ADDED_INPUT_CONTRACT_EDGE** | [ ] PENDING |
| P1B-E014 | complete V1 missing raw-1 | invalid input; typed `INVALID_BASE_PLAN`; no V2 bytes/digest | **ROUND_3_ADDED_INPUT_CONTRACT_EDGE** | [ ] PENDING |
| P1B-E015 | valid failed V1 | deterministic failed/raw-only V2 with pinned digest | **ROUND_3_ADDED_INPUT_CONTRACT_EDGE** | [ ] PENDING |
| P1B-E016 | `Sau đóX` + lowercase `sau đó` | no uppercase boundary/B001; one approved lowercase internal constraint | **ROUND_3_ADDED_RULE_EDGE** | [ ] PENDING |
| P1B-E017 | non-whitespace terminator adjacency | period/exclamation not terminators; one whole-source clue | **ROUND_3_ADDED_RULE_EDGE** | [ ] PENDING |
| P1B-E018 | source-initial exact `Trước đó` | H001 wins before B003; zero clues; `raw_only`; canonical W003/W005 warnings | **ROUND_4_ADDED_RULE_EDGE** | [ ] PENDING |

P1B-E006 machine-readable scope: `fixture_class=synthetic_contract_validator_edge`, `authority_scope=validator_contract_only`, `current_year_gt=false`.

P1B-E007-E012/E016-E018 machine-readable scope: `fixture_class=synthetic_rule_contract_edge`, `authority_scope=parser_contract_only`, `current_year_gt=false`.

P1B-E013-E015 machine-readable scope: `fixture_class=synthetic_input_contract_edge`, `authority_scope=input_contract_only`, `current_year_gt=false`. E013/E014 explicitly expect no V2; E015 embeds exact valid failed V1 and exact failed V2.

## D. Historical-reference review — not current-year authority

Every row below has:

```text
fixture_class=historical_reference
authority_scope=architecture_stress_test_only
current_year_gt=false
expected_plan_status=raw_only
```

| Fixture | OLD source/pattern | Why retained | HUMAN_REVIEW_ROUND_1_OUTCOME | FINAL_AUTHORITY_SIGNOFF |
|---|---|---|---|---|
| P1B-H001 | R3_OLD q24 E1..E4 | stress conservative fallback; colon rule historical hypothesis | **KEEP_HISTORICAL_ONLY** | [ ] PENDING |
| P1B-H002 | R3_OLD q30 symbolic arrows | unsupported-symbolic stress | **KEEP_HISTORICAL_ONLY** | [ ] PENDING |
| P1B-H003 | R2_OLD q22 duplicate E2 | malformed-label stress without renumbering | **KEEP_HISTORICAL_ONLY** | [ ] PENDING |
| P1B-H004 | R3_OLD q31 comparison/negation | complex-scope fallback stress | **KEEP_HISTORICAL_ONLY** | [ ] PENDING |
| P1B-H005 | R2_OLD q8 approximate gap | future hypothesis only; no current operator | **KEEP_HISTORICAL_ONLY** | [ ] PENDING |
| P1B-H006 | R3_OLD q15 last/count | robustness probe; no denominator use | **KEEP_HISTORICAL_ONLY** | [ ] PENDING |

- [x] ROUND 1: OLD rows remain excluded from current-year fixtures/GT/accuracy/promotion.
- [x] ROUND 1: No current-year R2/R3 distribution claim is inferred from OLD.
- [x] ROUND 1: Historical hypotheses require new current-year/human authority before promotion.

## E. Human Review Round-1 audit trail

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

## F. Human Review Round-2 audit trail

```text
review_round=2
review_type=human_requested_determinism_remediation
previous_candidate_head=f1e77f90e272250699076308a73bfbdd52a92fd8
finite_boundary_grammar=LOCKED_AS_CANDIDATE
warning_registry_order_dedupe_placement=LOCKED_AS_CANDIDATE
synthetic_rule_edges_added=P1B-E007,P1B-E008,P1B-E009,P1B-E010
p2_d007_stale_text=FIXED
p2_markdown_pipe=FIXED
round_2_candidate_jsonl_sha256=fcae8d1708be336cb6fc66a527a75e0b484f6c4545420c4e6e5765569778d996
final_authority_signoff=PENDING
```

Human-directed Round 2 decisions:

1. Replace free-form boundary logic with finite lexical/block rules.
2. Lock closed warning registry, total order, dedupe and plan-only placement.
3. Add E007-E010 as parser-contract-only rule edges.
4. Fix stale P1B-D007 wording to `ROUND_1_APPROVE / FINAL_LOCK_PENDING`.
5. Fix Markdown table status-pipe ambiguity.

## G. Human Review Round 3 — Canonical Determinism Closure

| ID | Human Round-3 decision | Candidate implementation contract | FINAL_AUTHORITY_SIGNOFF |
|---|---|---|---|
| R3-D01 | canonical constraint overlap resolution | sort leftmost/longest/kind/operator/end/registry-index; greedy accept; assign IDs after collision | [ ] PENDING |
| R3-D02 | whole-source warning pre-scan | W002/W004 inspect entire exact source, including suffix after future H001 hard stop | [ ] PENDING |
| R3-D03 | invalid/tampered V1 | typed `INVALID_BASE_PLAN`; no V2 record, bytes or digest; no repair/passthrough | [ ] PENDING |
| R3-D04 | valid failed V1 | exact failed base maps to deterministic failed/raw-only V2 with digest | [ ] PENDING |
| R3-D05 | prefix/token boundaries | exact case + closed whitespace/punctuation boundaries; source-leading whitespace is not trimmed | [ ] PENDING |
| R3-D06 | terminator edges | exact T1-T7 unit/separator/block outcomes locked | [ ] PENDING |
| R3-D07 | material acceptance coverage | constraints, warnings, invalid base, prefix, terminator and canonical permutations all direct rows | [ ] PENDING |

```text
review_round=3
previous_candidate_head=8ccc53096f6b7a5d3100d593c6ed1aca26183581
constraint_match_selection=LOCKED
whole_source_warning_scope=LOCKED
invalid_vs_valid_failed_v1_contract=LOCKED
status_derivation=OPERATIONAL
v2_canonical_serialization_and_digest=OPERATIONAL
acceptance_matrix=COMPLETE
synthetic_edges_added=P1B-E011,P1B-E012,P1B-E013,P1B-E014,P1B-E015,P1B-E016,P1B-E017
round_3_candidate_jsonl_sha256=ae64fc7caa8ed59ffe2f29af5d911b92a537c41bfd86bd886f1770d0598bd509
final_authority_signoff=PENDING
```

R3-D01..R3-D07 record human directions only. `HUMAN_APPROVAL_COMPLETE=false`; no final lock or implementation authority is implied.

## H. Human Review Round 4 — Single-P1 Hard-Stop Precedence Closure

| ID | Human Round-4 decision | Candidate implementation contract | FINAL_AUTHORITY_SIGNOFF |
|---|---|---|---|
| R4-D01 | H001 precedes B001, B002 and B003, including at lexical unit 1 | test the hard-stop registry before opening/emitting a block for the current unit; if H001 fires, do not apply B001/B002/B003 to that unit | [ ] PENDING |

Exact source-initial outcome for `Trước đó, cảnh cũ.`:

```text
H001_BEFORE_B003=true
semantic_clue_count=0
status=raw_only
raw_only=true
warnings=AMBIGUOUS_TEMPORAL_LINK,UNSTRUCTURED_SUFFIX
empty_block_emitted=false
whole_source_clue_emitted=false
resume_after_h001=false
```

Status remains deterministic by emitted clue count: H001 before any clue gives `raw_only`; H001 after one or more prior clues gives `partial`. The exact valid Phase 1A `base_plan`, including `raw-1`, remains unchanged.

```text
review_round=4
review_type=human_requested_single_p1_precedence_closure
previous_candidate_head=420326560e8efde6983b4ee8bac3010a1275891f
precedence=H001_BEFORE_B001_B002_B003_INCLUDING_FIRST_LEXICAL_UNIT
synthetic_edges_added=P1B-E018
source_initial_h001_status=raw_only
h001_after_prior_clue_status=partial
round_4_candidate_jsonl_sha256=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
final_authority_signoff=PENDING
```

R4-D01 records the single requested precedence closure only. It does not change prefix-token boundaries, warning canonicalization, V1 validation, V2 serialization/digest rules, or any other Round-3 contract.

## I. Final human sign-off

Round 1 completion record:

- [x] All 12 structural outcomes recorded.
- [x] Every P1B-C001..C011 Round 1 outcome recorded.
- [x] Tier B/Tier C separation retained and E006 validator-only scope recorded.
- [x] Requested modifications incorporated into candidate bytes.
- [x] Round 1 candidate JSONL SHA recorded: `1d28e8d75e7bbfab0c44d7e73f8ae2ce196d7d6fe13dd94dfe800ae800a419e5`.
- [x] Round 2 determinism directions and E007-E010 recorded.
- [x] Round 2 candidate JSONL SHA recorded: `fcae8d1708be336cb6fc66a527a75e0b484f6c4545420c4e6e5765569778d996`.
- [x] Round 3 canonical determinism directions and E011-E017 recorded.
- [x] Round 3 candidate JSONL SHA recorded: `ae64fc7caa8ed59ffe2f29af5d911b92a537c41bfd86bd886f1770d0598bd509`.
- [x] Round 4 H001-over-B003 direction and E018 recorded.
- [x] Round 4 candidate JSONL SHA recorded: `bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11`.

Final authority gates:

- [ ] Final independent reviewer confirms exact Round-4 authority commit/JSONL SHA and all P1 closures, including source-initial H001.
- [ ] Final independent authority re-review records P0=0/P1=0.
- [ ] Human explicitly authorizes lock in a later action.

Until all applicable steps complete:

```text
HUMAN_APPROVAL_COMPLETE=false
PHASE_1B_AUTHORITY_LOCKED=false
PHASE_1B_EXECUTABLE=false
```
