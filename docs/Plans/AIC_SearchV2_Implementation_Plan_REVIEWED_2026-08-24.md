# AIC Search V2 Master Implementation Plan — REVIEWED — 2026-08-24

**Revision status:** material reviewed revision; original plan remains historical evidence  
**Selected target:** `v1.1+`, with bounded execution and two-pass temporal refinement  
**Current audited checkout:** `0cf6576e2241d882acd00d087f3be88281dbbe75`  
**Preferred implementation base:** post-merge SHA containing `b23483bb8e545dc01e7e92c27f6013508465c308`  
**Session rule:** this document is a plan; it does not authorize implementation

## 1. Mandatory pre-code gate

```text
DO NOT CODE UNTIL:
IMPLEMENTATION_BASE_SHA=<human-pinned exact SHA>
```

Preferred policy:

```text
PREFERRED_BASE_POLICY=POST_MERGE_SHA_CONTAINING_B23483B
```

Fallback allowed only by explicit human decision:

```text
IMPLEMENTATION_BASE_SHA=b23483bb8e545dc01e7e92c27f6013508465c308
```

`0cf6576` is not recommended because it lacks the T3.2 loader/channel/runtime and would create a 41-commit reconciliation and duplicate-OCR risk.

Every implementation session must first record:

- repository root, branch, HEAD, status and upstream/divergence;
- exact selected base and proof it contains `b23483b` when OCR reuse is in scope;
- path overlap with dirty/untracked user work;
- allowed files for that ticket;
- no reset/clean/stash/rebase/force-push policy.

If base differs from the reviewed SHA, perform a read-only delta audit before editing. Do not infer that a merge commit is equivalent; prove ancestry and call-path parity.

## 2. Material corrections from the original plan

1. Split original Phase 1 into three independently gated tasks: contract envelope, semantic structurer, capability intents.
2. Define source-span unit instead of leaving `[start,end)` ambiguous.
3. Allow pure contract Phase 1A after base pin; full manifest/quality baseline remains mandatory before any runtime/ranking wiring.
4. Add an execution-budget planner before per-clue fan-out.
5. Lock exact raw/per-clue/video/final fusion order.
6. Choose `OCR-B — REUSE T3.2 WITH THIN ADAPTER`.
7. Preserve multiple evidence occurrences when candidates dedupe to one final frame.
8. Change temporal flow to coarse match → within-video refinement → rematch.
9. Make hierarchy optional after full-timeline baseline, not mandatory core.
10. Split verifier and solver families; hard-tail work leaves the critical path.
11. Separate Search V2 status from the legacy `degraded` field.
12. Bind canonical evidence/config digests into snapshot/Machine LOCK without trusting client-authored evidence.

## 3. Selected target architecture

```text
Immutable Raw Query + bytes SHA + exact stored decoded text
        |
        +-----------------------> CURRENT Raw Baseline Search exactly once
        |                          -> raw RRF
        |                          -> exact production-order control output
        |
        v
Query Plan Envelope v1
        |
        v
Lossless Structurer --failed/partial--> raw-only fallback
        |
        +--> advisory multi-label Capability Intents
        |
        v
Versioned Execution Budget / Per-Clue Plan
        |
        v
Per-Clue Retrieval Adapter
  visual -> existing arms/towers/corpora
  OCR    -> existing T3.2 arm2 seam through thin adapter
  ASR    -> absent until artifact/provenance authority exists
        |
        v
Canonical Candidate Union + one-to-many Evidence Bundle
        |
        v
Group by (video_id, clue_id)
        |
        v
Video-Level Evidence Aggregation
        |
        v
Coarse Typed Temporal Feasibility
        |
        v
Bounded Automatic Mapped Within-Video Refinement
        |
        v
Temporal Rematch on denser evidence
        |
        v
Independently gated Verifiers / Task Solvers
        |
        v
Final official-frame candidate or tuple proposal
        |
        v
CURRENT production order
 -> snapshot + evidence digest
 -> Machine LOCK
 -> human review
 -> freeze
 -> pack
 -> validators
```

Optional later branches:

```text
shot-window optimization
separately attested raw-frame localization
ASR discovery
bounded missing-evidence iteration
late bounded VLM verifier
scene-index experiment
negation/absence experiment
symbolic solver
```

Full Evidence Graph, learned router, universal VLM and unbounded agent loop are not in the selected target.

## 4. Non-negotiable invariants

1. `experimental_search_v2=false` retains exact legacy response shape, ranking, snapshot and artifact-loading behavior.
2. Raw full-query search remains callable and runs exactly once for an experimental query.
3. Structured output never overwrites immutable source bytes/text/hash or current editable raw search text.
4. Final official candidate identity remains `(video_id,frame_idx)` from authoritative corpus mapping.
5. External modality source keys remain evidence identities; they never replace final identity.
6. Candidate dedupe must not erase evidence occurrences or source lineage.
7. `DEFAULT_ARMS`, default corpus, RRF `k=3`, top=100, arm3 mean chunking, mapped-only density and production shot diversity do not change during experimental phases.
8. Cross-space raw scores are not directly summed unless a separately versioned calibrated strategy passes an independent gate.
9. Every fan-out, candidate set, evidence payload, refinement and retry is bounded before execution.
10. Missing evidence returns `MISSING|UNCERTAIN`, not fabricated success.
11. Ranking/evidence/config/status changes produce a new snapshot and stale prior review.
12. Client cannot author machine ranking or machine evidence.
13. Experimental, non-standard, degraded, incomplete or unverified state cannot become official `upload_ready=true`.
14. Raw-core and exact production-order replay are distinct gates.
15. Module output cannot serve as independent GT for that module.
16. Missing labels do not shrink the denominator.
17. Rollback is a flag/config change preserving history and evidence, never Git history rewrite.
18. Each phase ends with independent `GO`, `MODIFY` or `DROP`; no automatic continuation.

## 5. Core contracts

### C1. Query Plan Envelope v1

Source binding:

```text
span_unit = unicode_codepoint_v1
source_span = [start,end) on exact stored decoded source_text
source_text[start:end] == clue_text
excerpt_sha256 = SHA256(UTF8(clue_text))
```

Offsets are not UTF-8 byte offsets and not JavaScript UTF-16 units. No NFC/NFKC, whitespace collapse, accent folding or case folding occurs before span calculation.

Minimum plan fields:

```text
schema_version, query_id, query_type, source_sha256,
span_unit, structurer_version, status, raw_only,
clues[], warnings[], canonical_digest
```

Phase 1A permits exactly one raw-source clue for non-empty source and an explicit failed/raw-only plan for invalid input. Semantic clue decomposition, confidence, modality intent and temporal parsing belong to later contracts.

### C2. Structured Clue v1

Added only in Phase 1B after acceptance fixtures exist:

```text
clue_id, exact clue_text, source_span, excerpt_sha256,
required, temporal_role, constraints, parser_confidence, warnings
```

Duplicate semantic clues are not auto-merged. Exact duplicate benchmark queries are dataset metadata, not source rewriting.

### C3. Capability Intent v1

Multi-label, advisory-only:

```text
visual, multi_shot, temporal, ocr, asr, count,
relation, comparison, negation, qa, trake, symbolic
```

Each intent binds enabled/reason/confidence/detector_version. Unknown or low confidence cannot disable raw baseline. Intents select experimental work only within execution budget.

### C4. Execution Budget v1

Canonical plan must specify and fingerprint:

```text
max_clues
max_visual_arms_per_clue
max_optional_channels_per_clue
top_k_per_channel
max_unique_candidates
max_evidence_records / max_evidence_bytes
max_videos_for_refinement
max_clues_per_video
max_rows_scored
per_channel_timeout_ms
total_deadline_ms
```

If required work exceeds bounds, return a deterministic refusal/partial status and stop reason. Never silently drop a required clue.

### C5. Per-Clue Retrieval v1

Input binds source/plan/clue/language/modality/config identities. Visual calls reuse existing service arms and caches. Raw baseline calls are not included in clue call counts. Each channel returns:

```text
ok | skipped_disabled | skipped_not_applicable | degraded | failed
```

plus ranks, raw score provenance, duration, candidate count and error/stop reason.

### C6. OCR-B adapter

Search V2 OCR activation requires:

```text
experimental_search_v2
AND experimental_ocr
AND clue/intents request OCR
AND existing T3.2 text-bearing gate
```

The adapter calls existing T3.2 loader/index/channel. It does not build another BM25, arm, resolver, candidate scorer or provenance schema. T3.2 continues to attach OCR physically to arm2.

### C7. Candidate and Evidence Bundle v1

Candidate identity:

```text
(video_id,frame_idx)
```

Evidence occurrence identity:

```text
(plan_digest, clue_id, modality, channel, source_identity, occurrence_index)
```

One final candidate can own multiple evidence records, including multiple `n` values mapping to one frame. Canonical sort and digest include all records. Candidate union preserves visual order on gate-off/no supplemental path.

Evidence fields are bounded and channel-neutral, with channel-specific values kept separate:

```text
candidate identity, source identity, row/n/frame_idx/pts_time/shot_id,
clue/modality/channel, rank, raw_score, normalized_score optional,
arm ranks, relation/constraint state, status, provenance
```

### C8. Video Aggregation v1

Input is grouped `(video_id,clue_id)` evidence, not flat channel scores. Required ablations:

1. rank-based clue RRF;
2. normalized soft coverage;
3. weighted coverage with missing-required-clue penalty.

Learned fusion is deferred. Output includes video rank, per-clue coverage/best evidence, missing/uncertain clues, strategy/config and deterministic tie-break.

### C9. Typed Temporal v1

Public relations:

```text
BEFORE, AFTER, START_OF_VIDEO, END_OF_VIDEO,
FIRST, LAST, NEAR, APPROX_GAP, WITHIN_WINDOW, SAME_SHOT
```

Each binds clue IDs, source span, hard/soft mode, tolerance/unit, missing behavior and weight. Matcher returns `PASS|FAIL|UNCERTAIN|MISSING`, chosen evidence and contribution. TRAKE strict-order code is an engine for BEFORE sequences, not public semantics.

Sparse official keyframes cannot prove exact raw-frame FIRST/LAST/contact, absence/negation or an exact boundary. Those states remain uncertain unless a separately authorized refinement/verifier closes them.

### C10. Automatic Within-Video v1

Input is a bounded list of selected `(video_id,clue_id)` pairs from video aggregation/coarse temporal state. Call `AicSearchService.search_within_video` directly; do not self-call HTTP. Search official mapped rows only in the first implementation. Merge new evidence and rerun temporal matching before producing final moments.

### C11. Status / snapshot / lock v1

Keep legacy `degraded` semantics unchanged. Add a separate experimental status:

```text
search_v2_status = off | complete | partial | degraded | failed
```

Snapshot/Machine LOCK bind canonical digests for source/plan/intents/budget/retrieval channels/OCR/evidence/aggregation/temporal/refinement/verifiers/solvers and all statuses. Full evidence stays server-authored; client receives a bounded summary/reference and digest.

## 6. Exact fusion and production order

1. Run current three-arm raw baseline once and retain per-arm lists, raw RRF and exact production-order control output.
2. For each approved clue, run only the visual arms/modalities selected by a versioned execution plan within total bounds.
3. Treat T3.2 OCR as arm2 supplemental evidence, never a fourth RRF arm.
4. Preserve per-clue per-arm ranks. If a phase tests per-clue arm RRF, it is named/versioned and evaluated separately.
5. Union final candidates while preserving evidence occurrences.
6. Group by `(video_id,clue_id)`.
7. Aggregate across clues at video level; do not flat-RRF raw baseline, all clue arms and OCR together.
8. Run coarse temporal feasibility, bounded within-video, then temporal rematch.
9. Task-specific solver emits final official-frame candidate/tuple proposal.
10. Only then apply existing production shot diversity/decorators to the final candidate list and bind snapshot/lock.

The raw baseline branch is safety/control evidence. Combining it into experimental final ranking is a separate aggregation hypothesis, not an implicit default.

## 7. Feature-flag truth table

| Search V2 | OCR | Behavior |
|---:|---:|---|
| OFF | OFF | Exact legacy path; no Search V2/OCR artifact load or response fields. |
| OFF | ON | Existing standalone T3.2 opt-in behavior for eligible KIS/Q&A; no Search V2. |
| ON | OFF | Search V2 visual-only; OCR `skipped_disabled`; raw baseline remains. |
| ON | ON, clue not OCR/gate false | No OCR load/search for that clue; Search V2 continues. |
| ON | ON, eligible | OCR-B thin adapter uses existing T3.2 arm2 seam. |
| ON | ON, artifact invalid | Raw/visual survive; OCR modality degraded; Search V2 partial/degraded; official pack blocked. |

## 8. Reviewed phase plan

### H0 — Human base and ticket authority

- **Goal:** pin exact SHA, allowed paths and dirty-tree overlap.
- **Exit:** base recorded; preferred ancestry contains `b23483b`; no overlapping user file.
- **Failure:** entire implementation BLOCKED.

### Phase 0A — Delta / architecture lock

- **Goal:** verify selected base against this review: defaults, identity, T3.2, raw/production route, workspace safety.
- **Scope:** read-only evidence and a versioned delta note; no ranking change.
- **Exit:** no unreviewed drift affecting the active ticket.
- **Decision:** GO or BLOCKED; DROP not applicable.

### Phase 1A — Pure Query Plan Envelope

- **Goal:** implement only C1, canonical serialization/digest and raw-only fallback.
- **Dependencies:** H0, P0A; not dependent on full quality GT.
- **Files:** new pure backend namespace/tests only as defined by the Phase 1 ticket.
- **Gate OFF:** no production call path exists, so API/ranking/snapshot bytes cannot change.
- **Tests:** Vietnamese/multiline/combining/non-BMP span roundtrip; mismatch/range/empty; stable digest; no service/API imports.
- **Exit:** 100% exact span/source binding; deterministic plan or explicit failed/raw-only result.
- **Rollback:** remove/disable future caller; no data migration because no wiring.
- **GO/MODIFY/DROP:** GO contract; MODIFY schema by new version; DROP any semantic parser/router added to this ticket.

### Phase 0B — Measurement authority lock

- **Goal:** pin manifest/query/corpus/media/optional artifact identities and reproduce raw-core + exact production-order baseline.
- **Dependencies:** human selects official/eval authority.
- **Required before:** any runtime/ranking phase beginning P1B/P2.
- **Metrics:** coverage/hash, arm status, cold/warm latency, P50/P95, RSS.
- **Exit:** reproducible hashes and frozen label-role manifest.
- **Rollback:** append superseding lock; never overwrite runs.

### Phase 1B — Lossless semantic structurer

- **Goal:** extend C1 with C2 using frozen human-reviewed structure fixtures.
- **Non-goals:** no router, retrieval, model/LLM or API UI.
- **Gate:** every clue span exact; unsupported/ambiguous input raw-only; no invented fact.
- **Decision:** GO/MODIFY/DROP deterministic rule families independently.

### Phase 1C — Advisory capability intents

- **Goal:** implement C3 from a separately frozen multi-label set.
- **Non-goals:** no recall pruning or claimed latency win.
- **Gate:** false-negative report and conservative fallback; raw baseline unchanged.
- **Rollback:** intents ignored; plans/evidence retained.

### Phase 2A — Execution-budget planner

- **Goal:** implement C4 as a pure pre-execution plan and refusal/status contract.
- **Gate:** property tests prove total calls/candidates/rows/evidence never exceed declared caps.
- **Human inputs:** caps, total deadline, P95/RSS ceilings before runtime GO.
- **Rollback:** planner disabled with all Search V2 runtime flags OFF.

### Phase 2B — Per-clue visual retrieval + OCR-B thin adapter

- **Goal:** C5/C6; reuse existing service/towers/corpora and T3.2.
- **Gate OFF:** exact legacy bytes; raw baseline once.
- **Metrics:** clue candidate recall where GT exists, correct-video rank, unique candidates, cache hits, calls, latency/RSS.
- **No-regression:** no invalid identity; optional failure explicit; controls unchanged.
- **GO/MODIFY/DROP:** decide per channel; OCR quality remains independent of implementation completeness.

### Phase 3 — Candidate/Evidence Bundle

- **Goal:** implement C7, bounded canonical storage/digest/reference and Machine LOCK tamper tests.
- **Gate:** multiple source identities survive final-frame dedupe; payload bound; digest deterministic; client tamper rejected.
- **Non-goal:** no full graph or video ranking formula.
- **Rollback:** keep raw/per-clue run outputs; disable bundle consumer.

### Phase 4 — Video aggregation + coarse temporal feasibility

- **Goal:** C8 and coarse C9 on sparse evidence.
- **Strategies:** rank RRF, soft coverage, weighted missing; at most one GO.
- **Metrics:** Video@K, clue coverage/missing, temporal feasibility, latency/evidence size.
- **Gate:** frozen independent video/temporal denominator; no direct score mixing; unsupported relation returns uncertain.
- **Rollback:** raw-only/previous selected strategy.

### Phase 5 — Automatic mapped within-video + temporal rematch

- **Goal:** C10; fix correct-video/wrong-moment under hard total budgets.
- **Flow:** selected `(video,clue)` → full mapped rows → evidence merge → C9 rerun → final moment.
- **Metrics:** Moment@K, temporal error, rows scored, P50/P95/RSS, timeout/partial rate.
- **Gate:** quality + cost joint gate; no post-lock mutation.
- **Rollback:** automation OFF; current human within-video remains.

### Phase 6 — Optional hierarchy / raw-frame localization

- **Goal:** compare shot-window optimization against Phase 5 full-timeline baseline; raw frame is a separate experiment.
- **Gate:** match/improve quality and reduce declared cost; any boundary recall loss → MODIFY/DROP.
- **Identity:** shot is grouping metadata only; decoded output requires server attestation and official mapping policy.
- **Critical path:** No. Scene index remains deferred.

### Phase 7 — Independently gated verifier families

Run separate tickets/gates for:

- count;
- attribute;
- relation/comparison;
- temporal boundary/state transition;
- OCR/ASR answer-bearing evidence;
- negation/absence as hard-tail experiment, not ordinary verifier default.

Each returns `PASS|FAIL|UNCERTAIN|MISSING`, bounded observations and model/config/input hashes. It does not author final submission answer. GO/MODIFY/DROP per family.

### Phase 8A — TRAKE typed adapter

- Reuse current event cardinality and tuple engine.
- Dependency: typed constraints + TRAKE real-GT/parity, not every Phase 7 verifier.
- Gate: exact event width/order, current controls no regression, existing human/review/pack semantics preserved.

### Phase 8B — QA solver

- Dependency: independently verified answer-bearing evidence and official matcher/answer authority.
- Output: proposal or abstain with evidence references; never auto-confirm.
- Existing human answer path stays active.

Symbolic solver is not Phase 8 mandatory work.

### Side experiments — out of critical path

ASR, bounded missing-evidence loop, late VLM, scene index, negation/absence and symbolic solver each require one approved hypothesis, independent labels, model/artifact provenance, hard cost cap and isolated GO/MODIFY/DROP. Default expectation is DROP without attributable benefit.

### Production promotion — per component

Promotion is not a monolithic final Search V2 switch. A component may become default only if it independently passes provenance, tests, gate-off parity, frozen capability metric, critical controls, both replays, identity/snapshot/lock/review/submission safety, cost bounds, failure drill, rollback drill and human approval.

## 9. Benchmark and GT strategy

Dataset roles:

- 113 raw entries test ingestion/structure coverage;
- 111 normalized-unique entries test taxonomy once per semantic duplicate;
- R1_NEW has 25 raw / 24 unique;
- R2 q3=q4 and R1_NEW q8=q14 remain explicit duplicate groups;
- R1_OLD q3/q21 remain absent.

Every label record must state:

```text
independent_ground_truth | silver | owner_observation |
machine_derived | non_independent | unresolved
```

Only frozen independent GT can support an ordinary quality promotion unless human explicitly approves a different named gate. Coverage/taxonomy metrics never masquerade as moment/video/answer correctness.

Each ranking experiment records:

- Git SHA + dirty declaration;
- argv/env/runtime versions;
- query/manifest/corpus/media/artifact hashes;
- every plan/budget/channel/aggregation/temporal/refinement/verifier/solver version;
- per-arm/per-clue/channel outputs;
- raw RRF and exact production outputs/hashes;
- GT authority, denominator and unresolved rows;
- latency/calls/candidates/evidence bytes/RSS/degraded/failure;
- per-query delta and GO/MODIFY/DROP decision.

OCR policy:

- 18/18 controls must remain byte-identical on raw and production order;
- the 7 text-bearing set needs independent quality authority;
- q12 top-1 delta and `w=0.10` do not prove a winner;
- T3.2 implementation completeness does not promote OCR default.

## 10. Failure and rollback matrix

| Condition | Result | Rollback |
|---|---|---|
| Search V2 OFF | Exact legacy path | Keep OFF |
| Plan invalid | raw-only + warning | Disable structurer rule/version |
| Intent uncertain | conservative/advisory | Ignore intents |
| Budget cannot fit required work | deterministic partial/refusal | Reduce scope by approved new config or keep OFF |
| Optional channel fails | raw/other evidence survive; status explicit | Disable channel |
| Required evidence missing | Search V2 partial/degraded; no false complete | Disable component, human path remains |
| OCR artifact invalid | T3.2 explicit degraded; no fake evidence | OCR OFF |
| Temporal sparse | uncertain/missing | within-video if budgeted, else human review |
| Refinement timeout | coarse result + partial status | automation OFF |
| Evidence tamper/digest mismatch | lock rejected | rerun search/review |
| Verifier/solver failure | isolate/abstain | disable individual flag |
| Promotion regression | no default change | pinned pre-promotion config |

Rollback never deletes run/artifact/report or rewrites history. Snapshot under old config remains historical but cannot be treated as current without rerun/review.

## 11. Human decisions by deadline

### Before Phase 1A

1. exact implementation base;
2. allowed files/path overlap;
3. `unicode_codepoint_v1` span contract;
4. approval that Phase 1A is single raw clue/raw-only and has no runtime wiring.

### Before P1B/P1C/P2 runtime

- official vs eval manifest/query package and corpus authority;
- structure and intent label manifests;
- execution caps, latency/RSS ceilings and status policy;
- whether raw baseline participates in any experimental final aggregation.

### Before later phases

- video/moment/temporal GT and thresholds;
- OCR independent labels and promotion rule;
- evidence storage/payload ceiling;
- decoded-frame attestation/output policy;
- per-verifier model/data authority;
- QA matcher/answer and TRAKE GT authority;
- optional ASR/VLM/scene/feedback/symbolic hypotheses.

## 12. Unresolved risks

- post-merge SHA does not yet exist;
- current primary worktree is dirty and behind PR head;
- official next-round manifest/matcher authority is not pinned;
- independent GT is incomplete across most hard-tail capability subsets;
- resource budgets are not human-approved;
- shot segmentation is not semantic scene GT;
- ASR AIC-shape artifact/provenance is unverified;
- content-addressed evidence storage/migration is not implemented;
- optional decoded-frame policy remains unresolved.

Any unresolved item only blocks the phase that consumes it, except the base pin and Phase 1A span/scope contract, which block the first implementation ticket.

## 13. Recommended first implementation task

Use only:

`docs/Plans/AIC_SearchV2_Phase1_Implementation_Ticket_2026-08-24.md`

Do not substitute the broader original Phase 1 table. Do not start Phase 1B, Phase 1C or Phase 2 in the same session.
