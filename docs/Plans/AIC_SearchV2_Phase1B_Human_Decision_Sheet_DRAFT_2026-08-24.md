# AIC Search V2 Phase 1B Human Decision Sheet — DRAFT — 2026-08-24

> **DRAFT / CANDIDATE / UNREVIEWED**
> Không checkbox nào được pre-select. Điền sheet chưa tự động khóa authority; vẫn cần independent re-review.

## Fast status

```text
BASE_SHA=90455e5facc88c12bfc78d303391a628c57270c8
CURRENT_YEAR_CORE_FIXTURE_COUNT=11
SYNTHETIC_CONTRACT_FIXTURE_COUNT=6
HISTORICAL_REFERENCE_FIXTURE_COUNT=6
UNRESOLVED_FIXTURE_COUNT=11
HUMAN_DECISION_COUNT=12
HUMAN_APPROVAL_COMPLETE=false
PHASE_1B_AUTHORITY_LOCKED=false
PHASE_1B_EXECUTABLE=false
```

- **Tier A:** R1_NEW current-year candidates; individually reviewable nhưng chưa là GT/frozen.
- **Tier B:** synthetic contract edges; pure representation tests, `current_year_gt=false`.
- **Tier C:** R1_OLD/R2_OLD/R3_OLD; `architecture_stress_test_only`, `current_year_gt=false`.

## A. Structural decisions

| ID | Decision | Recommended choice | Alternatives | Why | Risk if wrong | Human status |
|---|---|---|---|---|---|---|
| P1B-D001 | Envelope/version/raw-1 | V2 wrapper contains exact V1; raw-1 distinct | mutate v1; sidecar | V1 validator has exact fields | broken compatibility/lineage | [ ] APPROVE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-D002 | Status/`raw_only` | complete/partial/raw_only/failed; bool derived | V1 status only; free strings | explicit fallback needed | ambiguity appears complete | [ ] APPROVE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-D003 | Parser scope | R000-R003 + literal R005 | generic sentences; NLP | current R1_NEW evidence limited | over-segmentation/overfit | [ ] APPROVE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-D004 | `temporal_role` | none/context/event | large enum; omit | structural only | phase leakage | [ ] APPROVE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-D005 | Constraints | exact current-year temporal + quantity markers only | graph; none | smallest supported structure | invented ontology | [ ] APPROVE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-D006 | `parser_confidence` | closed `{rule_exact}` | numeric; omit | no calibration authority | fake probability | [ ] APPROVE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-D007 | `required` | all emitted true; no optional v1 | heuristic optional; execution duty | avoids hidden dropping | recall/budget coupling | [ ] APPROVE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-D008 | IDs/order/duplicates | sem-NNN source order; preserve different spans | text hash; merge | deterministic/source-bound | evidence collapse | [ ] APPROVE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-D009 | Overlap | forbid v1 | allow any; nested | no current need | double count | [ ] APPROVE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-D010 | Partial/failure | emit independent prefix then stop; raw survives | resume; fail whole | conservative | detached/dropped source | [ ] APPROVE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-D011 | TRAKE context/E-label | q16 raw-only; OLD colon rule historical | pass manifest; infer text | q16 bytes/policy conflict | wrong cardinality/OLD overfit | [ ] APPROVE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-D012 | Allowlist/promotion | pure modules/tests; separately promote approved bytes | runtime wiring; load draft | draft cannot self-authorize | unreviewed authority in code | [ ] APPROVE<br>[ ] MODIFY<br>[ ] REJECT |

## B. CURRENT-YEAR CORE fixture decisions — R1_NEW only

### P1B-C001 — R1_NEW / query-p1-25-kis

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

- Candidate status: `raw_only`; raw-only: `true`
- Source SHA authority: `authoritative`; source SHA: `637623310fdd62b7b927cfa2c71e84fecb31a383c7b6270584662a995bd3f075`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-16-trake.txt`

Exact source text (visible newline markers where needed):

```text
Đoạn video bắt đầu bằng ảnh cận đầu một con lân trắng, mũi đỏ, bên cạnh lá cờ trắng viền đỏ.␍␊E1 Khoảnh khắc đầu tiên xuất hiện đầy đủ hai con rồng vàng đang xoay vòng.␍␊E2 Khoảnh khắc đầu tiên con lân hoàn tất cú xoay người trên các thanh trụ (thời điểm đâu tiên các chân của lân đặt trên trụ sau khi xoay).␍␊E3 Khoảnh khắc đầu tiên dùi chạm vào kẻng đồng múa lân.
```

Proposed semantic clues:

- None; raw-1 remains the only usable clue.
- Warnings: `EXTERNAL_CONTEXT_EVENT_POLICY_REQUIRED`
- Short rationale: The pure source-bound structurer cannot decide whether the unlabelled prologue is context or event 1.
- Ambiguity: manifest_r1.jsonl sets context_is_event=true; another imported copy also differs by E-label colons and bytes.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

### P1B-C008 — R1_NEW / query-p1-15-qa

- Candidate status: `raw_only`; raw-only: `true`
- Source SHA authority: `authoritative`; source SHA: `f4678072b92a852f85dec7abb412192609f1eca137aedf5f70116f1a6808551e`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-15-qa.txt`

Exact source text (visible newline markers where needed):

```text
Bản đồ phân bố động đất tại một vùng trên thế giới, với một bảng chú giải phía bên trái gồm các kí hiệu nhiều màu sắc tương ứng với các vị trí tâm chấn có cấp độ động đất khác nhau. Không tính bảng chú giải, có bao nhiêu vị trí ghi nhận động đất cấp độ 4?
```

Proposed semantic clues:

- None; raw-1 remains the only usable clue.
- Warnings: `UNSUPPORTED_NEGATION_SCOPE`
- Short rationale: Conservative raw-only fallback avoids deciding the scope of 'Không tính bảng chú giải'.
- Ambiguity: Exclusion semantics need later verifier/solver authority.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

### P1B-C009 — R1_NEW / query-p1-20-kis

- Candidate status: `raw_only`; raw-only: `true`
- Source SHA authority: `authoritative`; source SHA: `404a7fcfd32bc98a19730998b0dd75fd575635119e9abb6b4c6ed2a591d119cd`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-20-kis.txt`

Exact source text (visible newline markers where needed):

```text
Ba người đang đi bộ xuống một con dốc trong cơn mưa, có 2 người cầm dù, trong đó người cầm dù đi sau lại mặc một chiếc áo mưa có in hình con gấu ở sau lưng. Sau đó ta thấy nhiều người đang cùng nhau bước về hướng một căn nhà thông qua một con đường đất, bên cạnh là một cái ao.
```

Proposed semantic clues:

- None; raw-1 remains the only usable clue.
- Warnings: `UNRESOLVED_COREFERENCE`
- Short rationale: The proposed rules do not bind 'trong đó' or the later group reference.
- Ambiguity: Splitting could detach clothing and destination facts from their antecedents.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

### P1B-C010 — R1_NEW / query-p1-24-kis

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

- Candidate status: `raw_only`; raw-only: `true`
- Source SHA authority: `authoritative`; source SHA: `17b72e59d780a085dd1056e891c8ec683245eba2e8a7ff3435445bbfea0708ff`
- Source reference: `docs/De_Thi/SOTUYEN1-bo-de-thi/query-p1-8-kis.txt`

Exact source text (visible newline markers where needed):

```text
Người đầu bếp lần lượt đặt các miếng nguyên liệu dạng thanh và những lát cắt hình hoa vào một đĩa đang được hấp trong nồi.␍␊Các nguyên liệu được dùng đũa sắp xếp xen kẽ xung quanh phần thức ăn đã có sẵn trên đĩa.␍␊Sau đó, đầu bếp dùng muỗng lấy thêm một loại nguyên liệu mềm từ tô thủy tinh.␍␊Phần nguyên liệu này được đặt vào giữa đĩa, xung quanh là các miếng dạng thanh và hình hoa đã được sắp xếp trước đó.
```

Proposed semantic clues:

- None; raw-1 remains the only usable clue.
- Warnings: `UNRESOLVED_COREFERENCE`
- Short rationale: Multiline paragraphs remain raw-only because each later block depends on prior referents.
- Ambiguity: 'Các nguyên liệu', 'Phần nguyên liệu này', and 'trước đó' require coreference/scope decisions.

- [ ] APPROVE
- [ ] MODIFY
- [ ] RAW_ONLY
- [ ] REJECT

## C. Synthetic contract-edge review

Synthetic rows không phải contest GT và không thuộc current-year parser accuracy denominator.

| Fixture | Contract edge | Candidate expectation | Human status |
|---|---|---|---|
| P1B-E001 | precomposed Vietnamese | exact full-source clue/span/hash | [ ] APPROVE EDGE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-E002 | combining marks | no normalization; differs from E001 | [ ] APPROVE EDGE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-E003 | emoji/non-BMP | Python code-point span | [ ] APPROVE EDGE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-E004 | CRLF | CRLF retained; exact block spans | [ ] APPROVE EDGE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-E005 | edge whitespace | whitespace remains inside clue | [ ] APPROVE EDGE<br>[ ] MODIFY<br>[ ] REJECT |
| P1B-E006 | duplicate substring | distinct IDs/spans; same hash allowed | [ ] APPROVE EDGE<br>[ ] MODIFY<br>[ ] REJECT |

## D. Historical-reference review — not current-year authority

Every row below has:

```text
fixture_class=historical_reference
authority_scope=architecture_stress_test_only
current_year_gt=false
expected_plan_status=raw_only
```

| Fixture | OLD source/pattern | Why retained | Human status |
|---|---|---|---|
| P1B-H001 | R3_OLD q24 E1..E4 | stress conservative fallback; R004 is historical hypothesis | [ ] KEEP HISTORICAL ONLY<br>[ ] MODIFY<br>[ ] REMOVE |
| P1B-H002 | R3_OLD q30 symbolic arrows | unsupported-symbolic stress | [ ] KEEP HISTORICAL ONLY<br>[ ] MODIFY<br>[ ] REMOVE |
| P1B-H003 | R2_OLD q22 duplicate E2 | malformed-label stress without renumbering | [ ] KEEP HISTORICAL ONLY<br>[ ] MODIFY<br>[ ] REMOVE |
| P1B-H004 | R3_OLD q31 comparison/negation | complex-scope fallback stress | [ ] KEEP HISTORICAL ONLY<br>[ ] MODIFY<br>[ ] REMOVE |
| P1B-H005 | R2_OLD q8 approximate gap | future hypothesis only; no current operator | [ ] KEEP HISTORICAL ONLY<br>[ ] MODIFY<br>[ ] REMOVE |
| P1B-H006 | R3_OLD q15 last/count | robustness probe; no denominator use | [ ] KEEP HISTORICAL ONLY<br>[ ] MODIFY<br>[ ] REMOVE |

- [ ] OLD rows are excluded from current-year fixtures/GT/accuracy/promotion.
- [ ] No current-year R2/R3 distribution claim is inferred from OLD.
- [ ] Promoting a historical hypothesis requires new human/current-year authority.

## E. Final human sign-off

- [ ] All 12 structural decisions have one recorded outcome.
- [ ] Every P1B-C001..C011 has one recorded outcome.
- [ ] Tier B/Tier C scope separation is accepted.
- [ ] Requested modifications are incorporated into new candidate bytes.
- [ ] Final candidate JSONL SHA is recorded after modification.
- [ ] Independent authority re-review is complete.
- [ ] Human explicitly authorizes lock in a later action.

Until all applicable steps complete:

```text
HUMAN_APPROVAL_COMPLETE=false
PHASE_1B_AUTHORITY_LOCKED=false
PHASE_1B_EXECUTABLE=false
```
