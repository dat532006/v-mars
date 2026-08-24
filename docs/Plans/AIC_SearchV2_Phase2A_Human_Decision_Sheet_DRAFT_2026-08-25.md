# AIC Search V2 Phase 2A — Human Decision Sheet — REVIEWED CANDIDATE — 2026-08-25

> `30/30` quyết định có final decision `APPROVE` và approved rule cụ thể.
>
> Sheet này không phải authority lock hoặc quyền implementation/runtime. Profile
> được approve như experimental planning policy, không phải production/P95/RSS
> promotion.

## Review identity

```text
BASE_CHECKPOINT_SHA=fec8c517513ac9b81f0ea40ffa885fa414486e4e
BASE_DRAFT_SHA=f43c8d1b07c43850061125f08ca414c5ea4892cc
SOURCE_PIN_COMMIT_SHA=0e4a006eac3b9228d25905525bebd1bdf9b3b5a3
AUTHORITY_PACKET=docs/Plans/AIC_SearchV2_Phase2A_Authority_Packet_DRAFT_2026-08-25.md
CANDIDATE_FIXTURES=docs/Plans/AIC_SearchV2_Phase2A_Budget_Fixtures_CANDIDATE_2026-08-25.jsonl
BUDGET_PROFILE_ID=P2A-PROFILE-SAFE-CANDIDATE-V1
BUDGET_PROFILE_DIGEST=035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756
HUMAN_REVIEWED_JSONL_SHA256=33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26
HUMAN_APPROVAL_COMPLETE=true
PHASE_2A_AUTHORITY_LOCKED=false
```

## P2A-D001..D030

| ID | Question | Options | APPROVED_RULE | Evidence | Risk if wrong | FINAL_DECISION |
|---|---|---|---|---|---|---|
| P2A-D001 | Budget scope là supplemental hay whole query? | A supplemental; B whole query | A: `SEARCH_V2_SUPPLEMENTAL_BUDGET_V1` | Phase 2A không own raw baseline; raw runs once elsewhere | Whole-query scope double-counts/lets planner alter control path | APPROVE |
| P2A-D002 | Exact `ExecutionBudgetProfileV1` schema? | Adopt; modify; reject | Adopt 21-field closed schema in packet §4 | C4 minimum + exact arm/order/call/row fields needed for enforceability | Ambiguous caps or implementation-specific channel choice | APPROVE |
| P2A-D003 | Exact `ExecutionPlanEnvelopeV1` schema? | Adopt; modify; reject | Adopt third-sidecar schema in packet §5 | Binds Phase 1B/1C/profile/version/status/work/caps/digest | Upstream mutation or non-replayable work authorization | APPROVE |
| P2A-D004 | Planner status enum? | Four-state; add invalid; reuse degraded | `complete\|partial\|raw_only\|refused`; invalid input has no plan | Separates policy refusal from runtime failure/legacy degraded | Conflates search failure, fallback and validation | APPROVE |
| P2A-D005 | Stop reason/warning registry? | Closed registry; free text | Adopt 12 stop reasons + 1 warning in packet §7 | Deterministic canonical output; failure is data | Exception strings/order drift break digest/replay | APPROVE |
| P2A-D006 | Required clue overflow? | Refuse; source-order truncate | Refuse all structured work; raw baseline survives | 41/41 current clues required; no relevance authority | Silent required-clue recall loss | APPROVE |
| P2A-D007 | Optional clue selection? | Refuse all; required + source-order optional; learned priority | Keep all required then optional in exact source order | Current v1 has zero optional clues; structural deterministic fallback | Hidden semantic router or unstable ordering | APPROVE |
| P2A-D008 | Visual arm set/order? | All three; subset; profile-specific free-form | Exact `arm1,arm2,arm3` order | `DEFAULT_ARMS` exact code at checkpoint | Different implementations authorize different work | APPROVE |
| P2A-D009 | Visual-arm cap overflow? | First N; dynamic choose; refuse required work | No subsetting; refuse when required full set cannot fit | No independent arm-selection policy for per-clue use | Covert quality policy and benchmark attribution loss | APPROVE |
| P2A-D010 | Capability→execution mapping? | All 12 calls; visual/OCR/ASR only; custom | Visual→3 arms, OCR→optional `ocr_b`, ASR unavailable, remaining advisory | Phase 1C ontology + selected Phase 2B scope | Fan-out into nonexistent verifiers/solvers | APPROVE |
| P2A-D011 | OCR planning semantics? | Execute gate in planner; permission only; never plan | Permission only if intent+budget; runtime gates stay Phase 2B | T3.2 gate/artifact state is runtime data | Duplicated/drifting gate or false success | APPROVE |
| P2A-D012 | ASR semantics? | Schedule; drop; preserve unavailable | `requested_unavailable`, zero calls, partial + stable reason | One current-year desired clue; no ASR authority | Fabricated capability or silent intent loss | APPROVE |
| P2A-D013 | `top_k_per_channel` representation? | Scalar; logical map; exact channel map | Exact map `arm1/2/3=100`, `ocr_b=300` | Current visual/OCR defaults differ | Inconsistent row/evidence upper bounds | APPROVE |
| P2A-D014 | Add max total calls? | Yes; no | Yes, `max_total_retrieval_calls` | Fan-out count otherwise only implicit | Cannot prove pre-execution call cap | APPROVE |
| P2A-D015 | Add max returned rows? | Yes; no | Yes, `max_total_returned_rows` | Sum of per-call K can exceed unique cap before union | Evidence/candidate overrun before union | APPROVE |
| P2A-D016 | Candidate/evidence formulas? | Sum K; dedupe estimate; best effort | Calls=sum authorized invocations; rows/evidence=sum channel K | No safe pre-execution dedupe assumption; OCR occurrences retained | Under-reservation and after-the-fact truncation | APPROVE |
| P2A-D017 | Evidence-byte semantics? | Exact predicted usage; downstream hard cap | Fingerprinted downstream hard cap; Phase 3 enforces actual bytes | Evidence schema/serialization absent in Phase 2A | False mathematical claim or unbounded payload | APPROVE |
| P2A-D018 | Optional-work priority? | Learned; arbitrary; structural order | Required visual → optional-clue visual → required OCR → optional OCR; source order within tier | Safety hierarchy and no semantic priority authority | Optional work displaces required coverage | APPROVE |
| P2A-D019 | Dynamic top-K reduction? | Allow; forbid | Forbid in v1 | Stable attribution and exact K-bound formulas | Hidden quality policy changes per query | APPROVE |
| P2A-D020 | Dynamic visual-arm subsetting? | Allow; forbid | Forbid in v1 | Exact all-arm policy; no subset gate | Silent arm-choice drift | APPROVE |
| P2A-D021 | Timeout semantics? | Per invocation; aggregate by channel | Per individual logical invocation | Makes work-item contract exact | Aggregate interpretation differs by call count/concurrency | APPROVE |
| P2A-D022 | Total deadline semantics? | Supplemental; end-to-end; P95 | Supplemental hard orchestration deadline, not measured P95 | Raw baseline owner separate; concurrency not locked | False latency guarantee or raw double-count | APPROVE |
| P2A-D023 | Refinement caps? | Execute now; reserve downstream; omit | Fingerprint as `DOWNSTREAM_RESERVED_CAPS`, execute zero work | C4/Phase 5 dependency | Phase boundary collapse or unbound future fan-out | APPROVE |
| P2A-D024 | Canonical JSON/digests? | Existing compact sorted JSON; alternate | UTF-8/no BOM/sorted keys/compact/no NaN; digest excludes only itself | Matches Phase 1B/1C style | Non-deterministic bytes and hash drift | APPROVE |
| P2A-D025 | Candidate profile values? | Approve; modify; keep unresolved | Review `P2A-PROFILE-SAFE-CANDIDATE-V1` field by field; do not treat as frozen | 25/25 structural simulation + exact defaults/current corpus | Under-cap refusal or excessive cost | APPROVE |
| P2A-D026 | Runtime P95 ceiling? | Human supplies; leave unresolved; infer historical | Leave `UNRESOLVED` until exact Phase0B | Historical measurements lack exact current Search V2 identity | False runtime-ready claim | APPROVE |
| P2A-D027 | Runtime RSS ceiling? | Human supplies; leave unresolved; infer snapshot | Leave `UNRESOLVED` until exact Phase0B | 4.26–4.27 GB is non-authoritative historical observation | False memory safety/promotion claim | APPROVE |
| P2A-D028 | Phase0B prerequisite? | Required before Phase2B; waive; create now | Required before runtime GO; not created in this session | Master plan and missing exact current lock | Unreproducible latency/resource promotion | APPROVE |
| P2A-D029 | Future implementation allowlist? | Four paths; expand runtime paths | Four pure/offline paths only | No Phase2B consumer yet; minimize scope | Runtime effect before authority/independent review | APPROVE |
| P2A-D030 | Implementation/property gate? | Approve after lock; code now; skip properties | Freeze+human lock first; then pure implementation + bounds/determinism/adversarial properties + independent review | Phase sequence and 30 synthetic edges | Implementation from mutable draft or unproved caps | APPROVE |

## D025 numeric review table

| Field | Candidate value | Evidence source | Authority class | Why | What breaks if lower | What cost rises if higher | FINAL_DECISION |
|---|---:|---|---|---|---|---|---|
| `max_clues` | 3 | current-year max | CURRENT_YEAR_DEMAND_DERIVED | Fits 25/25 required clue counts | q16/q24 refused | unobserved fan-out | APPROVE |
| `max_visual_arms_per_clue` | 3 | exact `DEFAULT_ARMS` | EXISTING_PRODUCTION_DEFAULT | Full approved set | all required visual plans refused | no approved fourth arm | APPROVE |
| `max_optional_channels_per_clue` | 1 | only OCR executable | CURRENT_YEAR_DEMAND_DERIVED | Fits visual+OCR clue | OCR omitted | nonexistent channel budget | APPROVE |
| `top_k.arm1` | 100 | `DEFAULT_TOP` | EXISTING_PRODUCTION_DEFAULT | Preserve ranked arm depth | shallower visual evidence | candidate/evidence rows | APPROVE |
| `top_k.arm2` | 100 | `DEFAULT_TOP` | EXISTING_PRODUCTION_DEFAULT | Preserve ranked arm depth | shallower visual evidence | candidate/evidence rows | APPROVE |
| `top_k.arm3` | 100 | `DEFAULT_TOP` | EXISTING_PRODUCTION_DEFAULT | Preserve ranked arm depth | shallower visual evidence | candidate/evidence rows | APPROVE |
| `top_k.ocr_b` | 300 | `OcrSearchConfig` | EXISTING_EXPERIMENTAL_DEFAULT | Preserve T3.2 shape | fewer OCR hits | OCR/merge/evidence work | APPROVE |
| `max_total_retrieval_calls` | 12 | 3×(3+1) | CURRENT_YEAR_POLICY_DERIVED | Fits worst allowed profile shape | some all-OCR shapes partial/refused | calls/time | APPROVE |
| `max_total_returned_rows` | 1800 | 3×(300+300) | CURRENT_YEAR_POLICY_DERIVED | No pre-union overflow | worst shape cannot be authorized | union/evidence size | APPROVE |
| `max_unique_candidates` | 1800 | no-dedupe upper bound | HUMAN_POLICY_PROPOSAL | Avoid assuming dedupe | requires truncation/stronger proof | union/storage/scoring | APPROVE |
| `max_evidence_records` | 1800 | source occurrence bound | CURRENT_CODE_CONTRACT_DERIVED | Preserve one-to-many occurrences | silent evidence loss risk | payload/storage | APPROVE |
| `max_evidence_bytes` | 4,194,304 | 4 MiB hard cap | HUMAN_POLICY_PROPOSAL | Bound future payload | Phase 3 may reject schema | memory/network/storage | APPROVE |
| `max_videos_for_refinement` | 5 | current top-5 operator focus | HUMAN_POLICY_PROPOSAL | Conservative first experiment | less video coverage | rows/latency | APPROVE |
| `max_clues_per_video` | 3 | current-year max | CURRENT_YEAR_DEMAND_DERIVED | Full clue coverage | q16/q24 incomplete | refinement fan-out | APPROVE |
| `max_rows_scored` | 9,480 | 5×3×632 exact current corpus max | CURRENT_CORPUS_DERIVED | Full mapped timeline bound | cannot fit worst current videos | scoring/latency | APPROVE |
| `per_channel_timeout_ms` | 10,000 | historical tails, rounded | HUMAN_POLICY_PROPOSAL | Explicit stop cap, not P95 | possible arm3 timeout | delayed stop | APPROVE |
| `total_deadline_ms` | 120,000 | 12×10,000 | MATHEMATICAL_POLICY_DERIVED | Serial-consistent supplemental cap | needs concurrency/early-stop rule | worst wait | APPROVE |

## D026–D028 runtime authority table

| Field | Candidate value | Evidence source | Authority class | Why this value | What breaks if lower | What cost rises if higher | FINAL_DECISION |
|---|---|---|---|---|---|---|---|
| `P95_LATENCY_CEILING_MS` | `UNRESOLVED` | no exact-current Phase0B | UNRESOLVED | Historical P95 is not current Search V2 authority | arbitrary rejection | arbitrary latency acceptance | APPROVE |
| `PEAK_RSS_CEILING_MB` | `UNRESOLVED` | no exact-current Phase0B | UNRESOLVED | Historical 4.26–4.27 GB lacks exact authority bundle | arbitrary rejection | memory exhaustion risk | APPROVE |
| `PHASE0B_MEASUREMENT_AUTHORITY_PRESENT` | `false` | checkpoint audit | EXACT_CHECKPOINT_AUDIT | No lock binds code/query/corpus/artifact/config/cold-warm/P95/RSS together | runtime GO ungrounded | measurement effort only | APPROVE |

## Human-review outcome and remaining pre-lock actions

Completed in this review:

1. Approved D001..D030 with no deferred/rejected decision.
2. Pinned the three exact design-source byte identities in commit `0e4a006e`.
3. Approved all D025 values unchanged and independently recomputed the profile
   digest.
4. Explicitly approved P95/RSS as unresolved-by-design and retained the two
   Phase 2B runtime blockers.
5. Reviewed 25/25 current-year rows unchanged and 30/30 synthetic rows; modified
   and approved E003 and E018–E021 to encode optional-vs-required boundaries.

Remaining for a separate session: verify the human-review commit, freeze exact
Git-blob bytes, and create the human lock. Only then may pure/offline Phase 2A
implementation be authorized.

```text
HUMAN_DECISION_COUNT=30
HUMAN_REVIEWED_DECISION_COUNT=30
HUMAN_APPROVAL_COMPLETE=true
PROFILE_CANONICAL_FIELDS_CHANGED=false
PROFILE_DIGEST_RECOMPUTED=true
CURRENT_YEAR_ROWS_REVIEWED=25
CURRENT_YEAR_ROWS_MODIFIED=0
SYNTHETIC_ROWS_REVIEWED=30
SYNTHETIC_ROWS_MODIFIED=5
PHASE_2A_AUTHORITY_LOCKED=false
READY_FOR_PHASE_2A_AUTHORITY_FREEZE=true
READY_FOR_PHASE_2A_IMPLEMENTATION=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
```
