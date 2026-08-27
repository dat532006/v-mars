# AIC Search V2 Phase 2A Authority Packet — HUMAN-REVIEWED CANDIDATE — 2026-08-25

> Trạng thái: `HUMAN_REVIEWED_AUTHORITY_CANDIDATE / READY_FOR_PHASE_2A_AUTHORITY_FREEZE`.
>
> Đây không phải authority lock, implementation approval, runtime wiring hay
> production promotion. Profile đã được human review như một bounded experimental
> planning profile; exact-byte freeze và human lock vẫn phải diễn ra trong phiên
> riêng. P95/RSS promotion ceilings vẫn `UNRESOLVED` theo chủ đích.

## 1. Exact checkpoint, lineage và scope

```text
BASE_CHECKPOINT_SHA=fec8c517513ac9b81f0ea40ffa885fa414486e4e
BASE_DRAFT_SHA=f43c8d1b07c43850061125f08ca414c5ea4892cc
WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase2a-authority
BRANCH=codex/search-v2-phase2a-authority
HEAD_AT_HUMAN_REVIEW_START=f43c8d1b07c43850061125f08ca414c5ea4892cc
HEAD_EXACT=true
PHASE2A_SOURCE_PIN_COMMIT_SHA=0e4a006eac3b9228d25905525bebd1bdf9b3b5a3

PHASE1C_AUTHORITY_CONTENT_SHA=a88459671832744fb9ce4804aae0d44865a96919
PHASE1C_AUTHORITY_LOCK_SHA=4224118ca7143d0cf97fa8080c090eade4f452d2
PHASE1C_IMPLEMENTATION_SHA=4b14e9fdfe2ec62b23d8455b716b08beccad81d5
PHASE1C_SELF_VALIDATION_SHA=4ddac4c65958333210677d3b25fd2e084c7eeaae
PHASE1C_REVIEW_SHA=fec8c517513ac9b81f0ea40ffa885fa414486e4e
LINEAGE_VALID=true
PHASE1C_VERIFIED_STATE_CONFIRMED=true
PHASE_1C_AUTHORITY_INDEPENDENTLY_VERIFIED=false
```

Phase 1C authority vẫn là human-locked; chỉ implementation được independent
review. Lịch sử này không bị viết lại.

Ba nguồn master/architecture/gap không có trong Git tree tại base nhưng tồn tại
read-only dưới dạng untracked user files trong primary. Exact bytes đã được kiểm
tra, copy byte-for-byte và pin trong source-pin commit riêng:

| Source | Trạng thái sau human review | SHA-256 exact bytes |
|---|---|---|
| `docs/Plans/AIC_SearchV2_Implementation_Plan_REVIEWED_2026-08-24.md` | Git-pinned at `0e4a006e`; input evidence | `599d81c7860dba868dbb76ccf3def1b9b081249d902ec215434c48bc52675dc7` |
| `docs/Reports/Phase0/Review/AIC_Current_Architecture_PostT32_Audit_2026-08-24.md` | Git-pinned at `0e4a006e`; historical snapshot | `a7cf20fd7aafa62e412897a48ce7de53cd35f245dbc301cce7e54d798b7f5c28` |
| `docs/Reports/Phase0/Review/AIC_SearchV2_Current_Target_Gap_2026-08-24.md` | Git-pinned at `0e4a006e`; historical snapshot | `264e09a2e2cbc3ae3c36d80cd4e71f3ecdc2d85f8cb7303961979c2997e9a340` |

Pinning không biến mọi historical claim thành current truth. Master plan còn
ghi preferred base `b23483b`; architecture audit và gap report còn mô tả
`0cf6576` là local pre-T3.2, remote PR #65 ở `b23483b` và chưa merge. Các claim
này là snapshot đúng theo scope ngày 2026-08-24 nhưng đã stale đối với lineage
hiện tại: T3.2 remediation đã nằm trong ancestry, Phase 1A–1C đã được triển khai,
và Phase 1C implementation đã independent-verified tại exact checkpoint bên
trên. Exact code/verified authority ở checkpoint hiện tại luôn override ba
snapshot; source bytes không bị sửa để che drift.

Scope phiên này chỉ gồm contract, simulation và docs. Không retrieval, model,
OCR/ASR execution, production code, test, API, ranking, frontend hoặc default.

## 2. C4 reconciliation và invariants

Phase 2A là pure pre-execution authorization sidecar thứ ba:

```text
Phase 1B: clue nào tồn tại?
Phase 1C: capability nào có thể hữu ích?
Phase 2A: work nào được phép chạy trong exact profile?
Phase 2B: chỉ thực thi work đã được Phase 2A authorize.
```

Các invariant đề xuất khóa:

1. Raw full-query baseline thuộc legacy/runtime owner, chạy đúng một lần trong
   future experimental runtime, nằm ngoài mọi per-clue call/row budget.
2. Phase 2A không chạy raw search, visual, OCR, ASR, model/corpus loading,
   scoring, union, Evidence Bundle, temporal hoặc refinement.
3. Phase 2A không mutate Phase 1B/1C hoặc digest của chúng.
4. Không `complete|partial` plan nào được thiếu required clue không có reason.
5. Không dynamic top-K, không silent arm subsetting, không learned/LLM router.
6. ASR-positive được giữ là `requested_unavailable`, call count bằng 0.
7. OCR authorization chỉ là permission; Phase 2B vẫn áp dụng feature/artifact/
   T3.2 gates và runtime status riêng.
8. q12 không có fake clue, detached region hay plan-level OCR.

```text
C4_MASTER_CONTRACT_RECONCILED=true
RAW_BASELINE_OUTSIDE_PER_CLUE_CALL_BUDGET=true
RAW_BASELINE_UNCHANGED_INVARIANT=true
Q12_FAKE_CLUE_CREATED=false
Q12_PLAN_LEVEL_OCR_CREATED=false
```

## 3. Exact current execution identities

Code tại exact base định nghĩa ba visual arms theo order sau:

| Order | Channel ID | Exact current identity | Output top-K evidence |
|---:|---|---|---:|
| 1 | `arm1` | EN → OpenAI CLIP, corpus `data/aic_corpus`, lexical=`vector`, objects=true, chunking=`off` | 100 |
| 2 | `arm2` | EN → SigLIP2-so400m, corpus `data/aic_corpus_so400m_reshot`, lexical=`vector`, chunking=`off` | 100 |
| 3 | `arm3` | raw VI → SigLIP2-so400m, same corpus, lexical=`vi`, chunking=`mean` | 100 |

`DEFAULT_TOP=100`, RRF `k=3`. Internal visual retrieval pool is top 3000,
nhưng logical Phase 2B channel output bound is the ranked arm output `100`, not
the internal scoring pool.

Current raw route is three full-query arms exactly once → raw RRF → API
`diversify_by_shot`; Phase 2A does not change either stage. Read-only resource
inventory shows CLIP feature matrix `363,153,536` bytes, so400m matrix
`817,095,296` bytes and OCR JSONL `34,910,879` bytes. These file sizes explain
why fan-out must be bounded but are not peak-RSS measurements.

OCR-B is a separate logical optional retrieval invocation `ocr_b` for accounting:

```text
target_arm=arm2
top_k=300
max_per_video=20
max_per_shot=2
max_candidates=3300
aggregation=max_by_final_frame_v1
artifact_sha256=afee009ca0b5c8014a1942025eda52101ab5e5bb88d1850285cbc836f92e0b24
```

Mặc dù OCR evidence được merge qua arm2 seam và không phải RRF arm thứ tư,
`OcrIndex.search` là một logical retrieval invocation riêng. Vì vậy C4 tính
`1` OCR call và tối đa `300` returned source rows/evidence occurrences khi OCR
được authorize. Đây là accounting contract độc lập với chi tiết merge.

## 4. Exact `ExecutionBudgetProfileV1` human-approved contract

Version:

```text
BUDGET_SCHEMA_VERSION=execution-budget-schema-v1
PROFILE_SCHEMA_VERSION=1
```

Mọi field dưới đây required; unknown field bị reject:

| Field | Exact type / rule |
|---|---|
| `schema_version` | plain integer, exact `1`; bool invalid |
| `budget_schema_version` | exact string `execution-budget-schema-v1` |
| `profile_id` | non-empty immutable/versioned string |
| `budget_scope` | exact `SEARCH_V2_SUPPLEMENTAL_BUDGET_V1` |
| `visual_arm_order` | exact unique array `['arm1','arm2','arm3']` |
| `optional_channel_order` | exact unique array `['ocr_b']` |
| `max_clues` | positive plain integer |
| `max_visual_arms_per_clue` | positive plain integer |
| `max_optional_channels_per_clue` | nonnegative plain integer |
| `top_k_per_channel` | exact object keyed by all executable channel IDs; each positive plain integer |
| `max_total_retrieval_calls` | positive plain integer |
| `max_total_returned_rows` | positive plain integer |
| `max_unique_candidates` | positive plain integer |
| `max_evidence_records` | positive plain integer |
| `max_evidence_bytes` | positive plain integer, downstream hard cap only |
| `max_videos_for_refinement` | nonnegative plain integer |
| `max_clues_per_video` | nonnegative plain integer |
| `max_rows_scored` | nonnegative plain integer |
| `per_channel_timeout_ms` | positive plain integer per invocation |
| `total_deadline_ms` | positive plain integer orchestration deadline |
| `canonical_digest` | lowercase SHA-256 over canonical profile excluding only itself |

Ba policy fields ngoài minimum C4 (`budget_scope`, `visual_arm_order`,
`optional_channel_order`) là cần thiết để hai implementation không tự chọn
khác owner/scope/arm/priority. Hai mathematical bounds mới
`max_total_retrieval_calls` và `max_total_returned_rows` được adopt vì không có
chúng, property gate chỉ có thể phát hiện overrun sau fan-out.

Profile validation additionally requires exact channel-key equality between
`top_k_per_channel` and `visual_arm_order + optional_channel_order`, unique
ordered IDs, `total_deadline_ms >= per_channel_timeout_ms`, canonical digest
match, and no negative downstream cap. A restrictive but structurally valid
profile may still cause a deterministic refused/partial plan; profile
validation does not silently relax its caps.

Exact candidate bytes:

```json
{"budget_schema_version":"execution-budget-schema-v1","budget_scope":"SEARCH_V2_SUPPLEMENTAL_BUDGET_V1","canonical_digest":"035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756","max_clues":3,"max_clues_per_video":3,"max_evidence_bytes":4194304,"max_evidence_records":1800,"max_optional_channels_per_clue":1,"max_rows_scored":9480,"max_total_retrieval_calls":12,"max_total_returned_rows":1800,"max_unique_candidates":1800,"max_videos_for_refinement":5,"max_visual_arms_per_clue":3,"optional_channel_order":["ocr_b"],"per_channel_timeout_ms":10000,"profile_id":"P2A-PROFILE-SAFE-CANDIDATE-V1","schema_version":1,"top_k_per_channel":{"arm1":100,"arm2":100,"arm3":100,"ocr_b":300},"total_deadline_ms":120000,"visual_arm_order":["arm1","arm2","arm3"]}
```

## 5. Exact `ExecutionPlanEnvelopeV1` human-approved contract

Version:

```text
EXECUTION_PLAN_SCHEMA_VERSION=execution-plan-schema-v1
PLANNER_VERSION=execution-planner-v1
CAPABILITY_MAPPING_VERSION=capability-execution-map-v1
```

Mọi field required; unknown field bị reject:

```text
ExecutionPlanEnvelopeV1 {
  schema_version: int == 1,
  execution_plan_schema_version: str == "execution-plan-schema-v1",
  source_plan_digest: lowercase-64hex,
  source_plan_status: complete|partial|raw_only|failed,
  capability_intent_digest: lowercase-64hex,
  capability_intent_status: complete|partial|raw_only|source_failed|detector_failed,
  budget_profile_id: str,
  budget_profile_digest: lowercase-64hex,
  planner_version: str == "execution-planner-v1",
  capability_mapping_version: str == "capability-execution-map-v1",
  budget_scope: str == "SEARCH_V2_SUPPLEMENTAL_BUDGET_V1",
  status: complete|partial|raw_only|refused,
  requested_plan_intents: array[str] in Phase 1C canonical enabled order,
  clue_plans: array[ClueExecutionPlanV1] in exact Phase 1B source order,
  downstream_caps: DownstreamCapsV1,
  usage_upper_bounds: UsageUpperBoundsV1,
  raw_baseline: RawBaselineInvariantV1,
  stop_reasons: array[closed registry] in frozen order,
  warnings: array[closed registry] in frozen order,
  canonical_digest: lowercase-64hex
}
```

`ClueExecutionPlanV1` exact fields:

```text
clue_id: exact Phase 1B clue ID
required: bool, exact upstream value
requested_intents: enabled clue intents in Phase 1C canonical order
status: authorized|partial|omitted_optional|refused
execution_work_items: array[ExecutionWorkItemV1] in arm/channel order
planned_call_count: nonnegative int
returned_row_upper_bound: nonnegative int
evidence_record_upper_bound: nonnegative int
stop_reasons: closed ordered array
```

`ExecutionWorkItemV1` exact fields:

```text
capability: visual|ocr|asr
channel_id: arm1|arm2|arm3|ocr_b|asr
required: bool
state: authorized|omitted_optional|requested_unavailable
call_count: 0|1
top_k: positive int when authorized, null otherwise
timeout_ms: positive int when authorized, null otherwise
returned_row_upper_bound: nonnegative int
evidence_record_upper_bound: nonnegative int
stop_reasons: closed ordered array
```

`DownstreamCapsV1` có đúng sáu field copied byte-semantically từ profile:
`max_unique_candidates`, `max_evidence_records`, `max_evidence_bytes`,
`max_videos_for_refinement`, `max_clues_per_video`, `max_rows_scored`.

`UsageUpperBoundsV1` có đúng bảy nonnegative integer fields:
`planned_clue_count`, `planned_visual_calls`, `planned_optional_calls`,
`planned_retrieval_calls`, `returned_row_upper_bound`,
`evidence_record_upper_bound`, `asr_requested_unavailable_count`.

`RawBaselineInvariantV1` exact object:

```json
{"execution_count_in_phase2a":0,"future_runtime_invocation_count":1,"owner":"legacy_raw_baseline_runtime","per_clue_call_budget_included":false,"unchanged":true}
```

Invalid/tampered Phase 1B, Phase 1C hoặc profile input không tạo canonical plan.
Không serialize exception text. Valid-but-over-budget input luôn tạo structured
`partial|raw_only|refused` data.

## 6. Planner status semantics

| Status | Exact semantics |
|---|---|
| `complete` | Tất cả requested executable work trên exact emitted clues được authorize; upstream `partial` có warning riêng nhưng không tự làm budget plan partial. |
| `partial` | Required visual coverage vẫn đầy đủ, nhưng ít nhất một requested optional/unavailable work item bị omit, gồm OCR budget omission hoặc ASR unavailable. |
| `raw_only` | Valid upstream state không có trusted clue execution (`raw_only`, `source_failed`, `detector_failed`); future raw baseline vẫn chạy ngoài plan. |
| `refused` | Không thể authorize đầy đủ required visual arm set cho mọi required clue dưới profile; structured work bằng 0, raw baseline vẫn tồn tại. |

Malformed/tampered input là validation failure, không phải planner status thứ năm.

## 7. Closed stop/warning registries

Stop-reason canonical order (`12` codes):

| Order | Code | Exact semantics |
|---:|---|---|
| 1 | `SOURCE_PLAN_RAW_ONLY` | Valid Phase 1C raw-only input produced zero clue work. |
| 2 | `SOURCE_PLAN_FAILED` | Valid Phase 1C `source_failed` input produced zero clue work. |
| 3 | `INTENT_DETECTOR_FAILED` | Valid Phase 1C `detector_failed` input is untrusted; intents ignored and clue work zero. |
| 4 | `REQUIRED_CLUES_EXCEED_CAP` | Required clue count is greater than `max_clues`; whole structured plan refused. |
| 5 | `OPTIONAL_CLUES_OMITTED` | Required clues fit but one or more optional clues were not selected by source-order cap policy. |
| 6 | `VISUAL_ARM_CAP_INSUFFICIENT` | Exact approved visual arm set cannot fit for every required clue; whole structured plan refused. |
| 7 | `OCR_OPTIONAL_OMITTED` | OCR was requested but omitted by optional/global budget after visual reservation. |
| 8 | `TOTAL_CALL_CAP_EXCEEDED` | Required reservation would exceed `max_total_retrieval_calls`; refuse, or optional OCR omission when only optional work causes overflow. |
| 9 | `RETURNED_ROW_CAP_EXCEEDED` | Required reservation would exceed `max_total_returned_rows`; same required-vs-optional disposition. |
| 10 | `UNIQUE_CANDIDATE_CAP_EXCEEDED` | No-dedupe row reservation exceeds unique-candidate cap; same required-vs-optional disposition. |
| 11 | `EVIDENCE_RECORD_CAP_EXCEEDED` | Source-occurrence reservation exceeds evidence-record cap; same required-vs-optional disposition. |
| 12 | `ASR_EXECUTION_UNAVAILABLE` | ASR intent is preserved, no ASR work is authorized, plan is partial if required visual work otherwise fits. |

Warning registry (`1` code):

1. `SOURCE_PLAN_PARTIAL_COVERAGE` — plan vẫn executable trên exact emitted
   clues; unresolved source region chỉ được bảo vệ bởi raw baseline.

Stop reason nói work bị omit/refuse; warning không làm work bị omit. Invalid
profile/digest/schema/unknown field/unknown enum là fatal validation và không
được đưa vào hai registry này.

## 8. Capability → Phase 2B mapping

| Phase 1C intent | Phase 2A disposition | Phase 2B call authority |
|---|---|---|
| `visual` | request exact arm set `arm1,arm2,arm3` | three visual calls per selected clue |
| `ocr` | optional `ocr_b` work item if budget fits | permission only; runtime gates remain independent |
| `asr` | `requested_unavailable`, zero call | none until separate artifact/provenance authority |
| `multi_shot` | preserved plan advisory metadata | no retrieval call |
| `temporal` | preserved clue advisory metadata | no Phase 2B call |
| `count` | preserved clue advisory metadata | no Phase 2B call |
| `relation` | preserved clue advisory metadata | no Phase 2B call |
| `comparison` | preserved clue advisory metadata | no Phase 2B call |
| `negation` | preserved clue advisory metadata | no Phase 2B call |
| `qa` | preserved plan advisory metadata | no Phase 2B call |
| `trake` | preserved plan advisory metadata | no Phase 2B call |
| `symbolic` | preserved plan advisory metadata | no Phase 2B call |

Không count/QA/temporal solver hoặc verifier nào được tạo trong Phase 2A.

## 9. Deterministic allocation and refusal policy

1. Validate exact source plan, intent envelope và profile/digests; no repair.
2. If upstream is raw-only/source-failed/detector-failed, emit `raw_only` with
   exact reason and zero clue work.
3. If `required_clues > max_clues`, refuse all structured work.
4. Retain every required clue. If optional clues exist, select optional clues
   in exact Phase 1B source order until `max_clues`; record omitted rows.
5. Reserve the complete visual arm set for all selected required clues. Any
   required visual cap/call/row/unique/evidence overflow refuses all structured
   work; no first-N arm choice.
6. Reserve visual work for selected optional clues in source order.
7. Reserve OCR for required clues, then optional clues, each in source order.
   Omit only OCR work when optional/global capacity runs out and return partial.
8. Preserve ASR as requested-unavailable; never spend a call.
9. Do not scale top-K and do not subset visual arms.

This order is monotone: increasing a cap cannot remove a previously feasible
required item; decreasing a cap cannot increase planned calls.

## 10. Mathematical bounds

For authorized work item `w`, `calls(w)=1`, `rows(w)=K(channel(w))` and
`evidence(w)=K(channel(w))`. Omitted/unavailable work has all three equal `0`.
OCR `K=300` bounds source occurrences before final-frame aggregation; visual
`K=100` bounds one arm's ranked occurrences.

```text
planned_retrieval_calls = Σw calls(w)
returned_row_upper_bound = Σw rows(w)
evidence_record_upper_bound = Σw evidence(w)
```

Required feasibility before execution:

```text
planned_clue_count <= max_clues
visual_calls_per_clue <= max_visual_arms_per_clue
optional_calls_per_clue <= max_optional_channels_per_clue
planned_retrieval_calls <= max_total_retrieval_calls
returned_row_upper_bound <= max_total_returned_rows
returned_row_upper_bound <= max_unique_candidates
evidence_record_upper_bound <= max_evidence_records
```

`max_evidence_bytes` is a fingerprinted downstream hard cap, not an asserted
exact Phase 2A byte prediction. Phase 3 must enforce actual canonical serialized
bytes before persistence/response. A Phase 3 schema that cannot fit must return
structured partial/refusal; no after-the-fact silent truncation.

Refinement fields are `DOWNSTREAM_RESERVED_CAPS`; Phase 2A performs zero
refinement calls. Candidate `max_rows_scored=9,480` is
`5 videos × 3 clues/video × 632 current-corpus max mapped rows/video`.

## 11. Timeout/deadline semantics

- `per_channel_timeout_ms` applies to each individual authorized logical call.
- `total_deadline_ms` is a hard supplemental orchestration deadline from the
  first Phase 2B supplemental call until cancellation/stop.
- It excludes the raw baseline under D001.
- It is not measured P95 and does not predict latency.
- Future concurrency policy is separate. Candidate deadline `120,000` equals
  `12 max calls × 10,000 ms`, so it remains consistent even under serial
  execution; human may lower it only with a new profile/digest.

## 12. Canonical serialization/digests

Both profile and plan use UTF-8, no BOM, `sort_keys=true`, compact separators
`(',',':')`, `ensure_ascii=false`, `allow_nan=false`, no trailing whitespace or
newline. Arrays use the orders frozen above. Digest is lowercase SHA-256 over
the canonical object excluding only its own `canonical_digest` field.

Plan digest binds schema/version, both upstream digests/statuses, exact profile
ID/digest, mapping/planner versions, status, clue/work plans, downstream caps,
usage bounds, raw-baseline invariant, stop reasons and warnings. It excludes
timestamps, host/path, human prose, fixture class and measured latency.

## 13. Current-year exact demand

Exact code at the checkpoint was replayed over Git-blob source package
`data/eval/queries_p1_vi2en_vinai.jsonl` (blob `84f7ebc...`, SHA-256
`20eee212d55df3d968030eb17fcffa724051093dedbd452fe687062d0170245f`).
All Phase 1B digests and Phase 1C envelopes matched promoted fixture blob
`a04deb2...`, SHA-256
`737bf2aa9964d4f1e7a905d10bcac341b03c41a648270fbb7cfe53ba92dcf996`.

```text
CURRENT_YEAR_QUERY_COUNT=25
CURRENT_YEAR_UNIQUE_QUERY_COUNT=24
CURRENT_YEAR_SEMANTIC_CLUE_COUNT=41
CURRENT_YEAR_REQUIRED_CLUE_COUNT=41
CURRENT_YEAR_OPTIONAL_CLUE_COUNT=0
MIN_CLUES_PER_QUERY=1
MAX_CLUES_PER_QUERY=3
P50_CLUES_PER_QUERY=2
P95_CLUES_PER_QUERY=3
MAX_REQUIRED_CLUES_PER_QUERY=3
CLUE_COUNT_DISTRIBUTION=1:11,2:12,3:2
CURRENT_YEAR_VISUAL_REQUESTED_CLUES=41
CURRENT_YEAR_OCR_REQUESTED_CLUES=7
CURRENT_YEAR_OCR_QUERY_COUNT=6
CURRENT_YEAR_ASR_DESIRED_CLUES=1
CURRENT_YEAR_ASR_EXECUTABLE_CLUES=0
PHASE1B_STATUS_DISTRIBUTION=complete:19,partial:6,raw_only:0,failed:0
```

Query counts with enabled intent: visual 25, multi_shot 18, temporal 20, OCR 6,
ASR 1, count 13, relation 17, comparison 2, negation 1, QA 4, TRAKE 1,
symbolic 0.

## 14. Human-reviewed profile and evidence for every number

Profile state: `HUMAN_APPROVED_EXPERIMENTAL_PLANNING_PROFILE`, not frozen,
not a production default and not Phase 2B runtime promotion. Human review
approved every value unchanged. Canonical profile fields therefore did not
change; the digest was independently recomputed and remains
`035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756`.

| Field | Candidate | Evidence / authority class | Why / lower / higher trade-off |
|---|---:|---|---|
| `max_clues` | 3 | current-year max; `CURRENT_YEAR_DEMAND_DERIVED` | Lower refuses q16/q24; higher permits unobserved fan-out. |
| `max_visual_arms_per_clue` | 3 | exact `DEFAULT_ARMS`; `EXISTING_PRODUCTION_DEFAULT` | Lower violates all-arm policy; higher has no approved arm identity. |
| `max_optional_channels_per_clue` | 1 | only OCR executable; `CURRENT_YEAR_DEMAND_DERIVED` | Zero omits OCR; higher has no authorized channel. |
| visual top-K | 100 each | `DEFAULT_TOP`; `EXISTING_PRODUCTION_DEFAULT` | Lower changes current ranked-arm depth; higher increases rows without current default evidence. |
| OCR top-K | 300 | exact `OcrSearchConfig`; `EXISTING_EXPERIMENTAL_DEFAULT` | Lower changes T3.2 candidate; higher increases lexical/merge work. |
| `max_total_retrieval_calls` | 12 | `3 clues × (3 visual + 1 OCR)`; `CURRENT_YEAR_POLICY_DERIVED` | Lower cannot fit profile worst shape; higher authorizes unknown work. |
| `max_total_returned_rows` | 1800 | `3 × (3×100+300)`; `CURRENT_YEAR_POLICY_DERIVED` | Lower cannot prove full worst-shape fit; higher increases union/evidence cost. |
| `max_unique_candidates` | 1800 | equal no-dedupe row bound; `HUMAN_POLICY_PROPOSAL` | Lower assumes dedupe/truncation; higher increases downstream storage/scoring. |
| `max_evidence_records` | 1800 | one occurrence per bounded source row; `CURRENT_CODE_CONTRACT_DERIVED` | Lower cannot preserve worst-case occurrences; higher permits more payload. |
| `max_evidence_bytes` | 4,194,304 | 4 MiB hard cap; `HUMAN_POLICY_PROPOSAL` | Lower may reject Phase 3 schema; higher increases payload. No exact usage claim. |
| `max_videos_for_refinement` | 5 | existing top-5 operator focus; `HUMAN_POLICY_PROPOSAL` | Lower narrows future video coverage; higher multiplies rows. |
| `max_clues_per_video` | 3 | current-year max clues; `CURRENT_YEAR_DEMAND_DERIVED` | Lower cannot refine q16/q24 fully; higher unobserved. |
| `max_rows_scored` | 9480 | exact current corpus max 632 rows/video ×5×3; `CURRENT_CORPUS_DERIVED` | Lower cannot guarantee full mapped timelines; higher raises Phase 5 cost. |
| `per_channel_timeout_ms` | 10000 | rounds above historical non-authoritative arm/route tails; `HUMAN_POLICY_PROPOSAL` | Lower may time out known heavy arm3; higher delays stop. Not P95 authority. |
| `total_deadline_ms` | 120000 | `12×10000`; `MATHEMATICAL_POLICY_DERIVED` | Lower requires concurrency/early-stop policy; higher increases worst wait. |

Every value above has final decision `APPROVE`. Values classified
`HUMAN_POLICY_PROPOSAL` are bounded policy choices, not measurements. In
particular 4 MiB, 5 refinement videos, 10 s per invocation and 120 s supplemental
deadline do not establish serialized byte use, P95, RSS, expected latency or a
production SLO. The exact current corpus identity used only
for the 9,480 derivation is 177,321 rows/873 videos/80,776 shots, rows SHA
`0604b3...`, features SHA `34c698...`; any corpus change requires re-review.

## 15. Current-year fit under human-reviewed profile

Nearest-rank percentile convention is used for discrete call counts.

| Query | Clues | OCR calls | ASR unavailable | Calls | Row/evidence upper bound | Status |
|---|---:|---:|---:|---:|---:|---|
| p1-1 | 1 | 0 | 0 | 3 | 300 | complete |
| p1-2 | 2 | 0 | 0 | 6 | 600 | complete |
| p1-3 | 2 | 1 | 0 | 7 | 900 | complete |
| p1-4 | 2 | 1 | 0 | 7 | 900 | complete |
| p1-5 | 2 | 0 | 0 | 6 | 600 | complete |
| p1-6 | 1 | 0 | 0 | 3 | 300 | complete |
| p1-7 | 2 | 0 | 0 | 6 | 600 | complete |
| p1-8 | 2 | 0 | 0 | 6 | 600 | complete + upstream warning |
| p1-9 | 2 | 1 | 0 | 7 | 900 | complete |
| p1-10 | 1 | 0 | 0 | 3 | 300 | complete |
| p1-11 | 1 | 0 | 0 | 3 | 300 | complete |
| p1-12 | 1 | 0 | 0 | 3 | 300 | complete + upstream warning |
| p1-13 | 1 | 0 | 0 | 3 | 300 | complete |
| p1-14 | 2 | 0 | 0 | 6 | 600 | complete + upstream warning |
| p1-15 | 2 | 2 | 0 | 8 | 1200 | complete + upstream warning |
| p1-16 | 3 | 0 | 0 | 9 | 900 | complete + upstream warning |
| p1-17 | 2 | 1 | 0 | 7 | 900 | complete |
| p1-18 | 1 | 0 | 0 | 3 | 300 | complete |
| p1-19 | 1 | 0 | 0 | 3 | 300 | complete |
| p1-20 | 2 | 0 | 0 | 6 | 600 | complete + upstream warning |
| p1-21 | 2 | 0 | 0 | 6 | 600 | complete |
| p1-22 | 1 | 0 | 1 | 3 | 300 | partial |
| p1-23 | 1 | 1 | 0 | 4 | 600 | complete |
| p1-24 | 3 | 0 | 0 | 9 | 900 | complete |
| p1-25 | 1 | 0 | 0 | 3 | 300 | complete |

```text
CURRENT_YEAR_COMPLETE=24
CURRENT_YEAR_PARTIAL=1
CURRENT_YEAR_RAW_ONLY=0
CURRENT_YEAR_REFUSED=0
MAX_PLANNED_CALLS=9
P50_PLANNED_CALLS=6
P95_PLANNED_CALLS=9
MAX_CANDIDATE_ROW_UPPER_BOUND=1200
MAX_EVIDENCE_RECORD_UPPER_BOUND=1200
```

## 16. Measurement/resource authority audit

No Phase 0B authority lock binds exact checkpoint `fec8c517...`, current query
package, both corpus/artifact identities, raw-core and production-order commands,
cold/warm policy, per-arm P50/P95 and peak RSS together.

| Evidence | What it provides | Why not runtime-cap authority here |
|---|---|---|
| `runs/t1_service/latency_fused_typed_en.json` | 100-query hot-service P50 1551.5 ms, P95 2158.2 ms, per-query arm times | no exact Git SHA/corpus hashes/config identity in artifact; historical 100-query package |
| `runs/a1_rehearsal/scale/scale_bench_baseline.json` | total P95 9408.5 ms; arm3 P95 6142.7 ms | historical scale run; not Search V2/per-clue and not exact current checkpoint |
| `runs/t8_acceptance_round6/runbook_search_half_part2.txt` | observed peak RSS 4.26–4.27 GB, one warm/cold search | prose snapshot, no exact code/query/config authority bundle |
| pre-T3.2 25-query RUN | exact 25-query/corpus hashes, elapsed 47.4 s | code SHA `4d3cb6...`; no P50/P95/RSS/cold-warm split |
| T3.2 OCR runs | exact artifacts/config, whole-run 76.2–146.7 s | code SHA `2bc044...`; no per-query/per-channel P95/RSS; elapsed ordering is not a cap |

```text
PHASE0B_MEASUREMENT_AUTHORITY_PRESENT=false
P95_LATENCY_CEILING_MS=UNRESOLVED
P95_LATENCY_CEILING_AUTHORITY=UNRESOLVED_HUMAN_INPUT
PEAK_RSS_CEILING_MB=UNRESOLVED
PEAK_RSS_CEILING_AUTHORITY=UNRESOLVED_HUMAN_INPUT
PHASE2B_RUNTIME_GO_BLOCKED_BY_MEASUREMENT_AUTHORITY=true
PHASE2B_RUNTIME_GO_BLOCKED_BY_RESOURCE_CEILINGS=true
```

Các blocker này không chặn human review/pure Phase 2A contract; chúng chặn
runtime GO/promotion.

## 17. Property-test contract for future implementation

Future pure/offline implementation must prove without retrieval:

- every numeric field is plain int, correct sign, no bool/float/NaN;
- unknown field/status/reason/channel/version/digest mismatch is rejected;
- all plan/cap bounds in section 10 hold;
- every successful/partial required clue has full visual arm set;
- valid over-budget input returns structured status/reasons, not exception text;
- cap monotonicity and raw-baseline invariance;
- identical Phase 1B digest + Phase 1C digest + profile bytes produce identical
  canonical plan bytes/digest, independent of time/host/environment/order;
- q12 has one exact emitted clue, no OCR request and no detached work;
- ASR requested-unavailable has zero call/row/evidence count;
- evidence bytes and refinement caps are copied/fingerprinted but not executed.

## 18. Candidate fixtures and validation contract

Human-reviewed candidate JSONL contains one manifest, 25 current-year
simulations and 30 synthetic cases; no historical case. It is not frozen GT or
latency/quality GT.

```text
PHASE2A_HUMAN_REVIEWED_JSONL_SHA256=33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26
PHASE2A_HUMAN_REVIEWED_JSONL_BYTES=68491
PHASE2A_CANDIDATE_JSONL_LINES=56
CANDIDATE_NOT_FROZEN=true
CURRENT_YEAR_ROWS_REVIEWED=25
CURRENT_YEAR_ROWS_MODIFIED=0
CURRENT_YEAR_ROWS_REJECTED=0
CURRENT_YEAR_ROWS_UNRESOLVED=0
SYNTHETIC_ROWS_REVIEWED=30
SYNTHETIC_ROWS_MODIFIED=5
SYNTHETIC_ROWS_REJECTED=0
SYNTHETIC_ROWS_UNRESOLVED=0
```

Required validation: UTF-8/no BOM/LF/final LF, compact sorted-key JSON per line,
unique IDs, canonical row order, exact 25 source/intent bindings, valid profile
digest, strict numeric types/no negative/no bool-as-int outside the intentional
rejection case, tier separation and cap consistency.

Năm synthetic rows được human-modified-approved để làm contract boundary đủ
chặt, không làm profile hoặc current-year result thay đổi:

| Row | Final reviewed edge |
|---|---|
| `P2A-E003` | `required_clues == max_clues` vẫn giữ đủ required work; một optional clue vượt clue cap tạo `partial / OPTIONAL_CLUES_OMITTED`. |
| `P2A-E018` | Required visual work fit chính xác đồng thời call/returned-row/unique/evidence caps. |
| `P2A-E019` | Required visual work vượt mỗi global cap đúng một đơn vị: refuse toàn bộ structured work với bốn cap reasons theo canonical order. |
| `P2A-E020` | Optional OCR fit chính xác sau required visual reservation. |
| `P2A-E021` | Chỉ optional OCR làm vượt bốn global caps: bỏ OCR, giữ required visual, status `partial`, không refuse. |

## 19. Human-review decision result

```text
D001_D030_REVIEW_COMPLETE=true
D001_D030_FINAL_DECISION=APPROVE
D025_NUMERIC_PROFILE_REVIEW_COMPLETE=true
PROFILE_CANONICAL_FIELDS_CHANGED=false
PROFILE_DIGEST_RECOMPUTED=true
D026_P95_EXPLICITLY_UNRESOLVED=true
D027_RSS_EXPLICITLY_UNRESOLVED=true
D028_PHASE0B_PREREQUISITE_APPROVED=true
ALL_25_CURRENT_YEAR_ROWS_REVIEWED=true
ALL_30_SYNTHETIC_ROWS_REVIEWED=true
CURRENT_YEAR_BINDINGS_EXACT=true
CURRENT_YEAR_PROFILE_FIT_RECOMPUTED=true
```

Mọi schema, enum, registry, allocation order, capability mapping, all-arm/OCR/
ASR policy, formulas, canonical serialization và raw-baseline invariant trong
packet này là Phase 2A lock-candidate contract. D026–D028 intentionally giữ P95,
RSS và Phase0B ở downstream blocker; đó không còn là Phase 2A authority P1.

## 20. Future implementation allowlist

Only after human review, exact-byte freeze and human lock:

1. `backend/aic/search_v2/execution_budget.py`
2. `backend/aic/search_v2/__init__.py`
3. `tests/test_aic_search_v2_execution_budget.py`
4. `tests/fixtures/aic_search_v2_phase2a_budget_v1.jsonl`

No `service.py`, API, retrieval/OCR loader, frontend, workspace, ranking,
Phase 1B/1C or runtime wiring. Any additional path requires authority expansion.

## 21. Findings and gate state

```text
PHASE2A_BLOCKER_COUNT=0
PHASE2A_P0_COUNT=0
PHASE2A_P1_COUNT=0
PHASE2A_P2_COUNT=1
P2_CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL=true

PHASE2B_RUNTIME_BLOCKER_COUNT=2
PHASE2B_RUNTIME_BLOCKER_1=NO_EXACT_PHASE0B_MEASUREMENT_AUTHORITY
PHASE2B_RUNTIME_BLOCKER_2=NO_HUMAN_APPROVED_P95_RSS_CEILINGS
```

Source-pin P1 đã được resolve bằng exact commit `0e4a006e`. Measurement/P95/RSS
được human approve là unresolved-by-design và reclassify thành hai Phase 2B
runtime blockers riêng; không được dùng chúng để tuyên bố Phase 2B ready. P2 EOL
cũ vẫn giữ nguyên và không block freeze; phiên này không sửa `.gitattributes`.

```text
EXECUTION_BUDGET_PROFILE_SCHEMA_DETERMINISTIC=true
EXECUTION_PLAN_SCHEMA_DETERMINISTIC=true
REQUIRED_CLUE_POLICY_DETERMINISTIC=true
OPTIONAL_WORK_PRIORITY_DETERMINISTIC=true
CAPABILITY_EXECUTION_MAPPING_DETERMINISTIC=true
VISUAL_ARM_POLICY_DETERMINISTIC=true
OCR_POLICY_DETERMINISTIC=true
ASR_POLICY_DETERMINISTIC=true
CALL_ROW_EVIDENCE_FORMULAS_DETERMINISTIC=true
EVIDENCE_BOUND_SEMANTICS_DETERMINISTIC=true
REFINEMENT_CAP_SEMANTICS_DETERMINISTIC=true
STATUS_REGISTRY_DETERMINISTIC=true
STOP_REASON_REGISTRY_DETERMINISTIC=true
CANONICAL_SERIALIZATION_DETERMINISTIC=true
PROPERTY_TEST_CONTRACT_DEFINED=true
CURRENT_YEAR_DEMAND_ANALYSIS_COMPLETE=true
CURRENT_YEAR_25_25_ACCOUNTED=true
NUMERIC_CAP_EVIDENCE_CLASSES_COMPLETE=true
PHASE_2A_HUMAN_REVIEW_COMPLETE=true
PHASE_2A_AUTHORITY_LOCKED=false
PHASE_2A_IMPLEMENTATION_STARTED=false
READY_FOR_PHASE_2A_AUTHORITY_FREEZE=true
READY_FOR_PHASE_2A_IMPLEMENTATION=false
PHASE_2B_IMPLEMENTATION_STARTED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
```

## 22. Recommended next action

`READY_FOR_PHASE_2A_AUTHORITY_FREEZE`.

Phiên mới phải verify exact human-review commit và exact Git-blob bytes, freeze
authority content, rồi tạo human lock riêng. Chỉ sau lock mới được đặt
`READY_FOR_PHASE_2A_IMPLEMENTATION=true`. Phase 2B vẫn blocked bởi Phase0B và
P95/RSS bất kể Phase 2A lock. Không implementation nào được bắt đầu từ candidate
chưa freeze này.
