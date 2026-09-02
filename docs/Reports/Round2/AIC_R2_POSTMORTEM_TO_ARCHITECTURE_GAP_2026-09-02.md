# AIC Round 2 — Postmortem to Architecture Gap (2026-09-02)

## 1. Scope and evidence disclaimer

Round 2 contained 30 queries. The team public score was 10.4/15 and the comparison submission scored 14.8/15 public. The comparison submission is **not official ground truth**:

```text
PROXY_REFERENCE=true
GROUND_TRUTH=false
```

The 27/30 same-video result, exact-frame ranks and failure classes below are manual proxy observations. They are useful for locating an engineering frontier, but they are not accuracy, proof of causal root cause, or a license to tune against the comparison submission. Current-code claims come from audited local HEAD `66c716814d0765b75a8aac7c7e5a22326119e407`; the detailed postmortem is fetched at remote commit `5a9d982e...`, one commit ahead of the audited local base.

## 2. Executive finding

The proxy evidence does not describe a predominantly “cannot find the video” failure. It describes a system that frequently reaches the right video but loses utility through final ordering, within-video localization, answer text, and sequence-tuple policy. Only q15/q22/q27 are classified as video misses. This matches current architecture: Phase3/4 are present, but Phase5 retains only one frame per clue across five target videos; X2 is neutral; X3 mixes at most 15 localizations with the legacy 100; QA has no answer solver; TRAKE bypasses Search V2/T8A.

Observed taxonomy (overlaps allowed):

- exact/deep buried: q1, q2, q4, q10, q11, q16, q18, q30;
- same-video/near-shot: q3, q9, q12, q13, q19, q24, q26, q29;
- same-video/far localization: q17, q20, q28;
- video miss: q15, q22, q27;
- QA text/entity: q19, q23, q30;
- TRAKE tuple policy: q8, q21;
- insufficiently classified in supplied observation: q5, q6, q7, q14, q25.

## 3. Query-by-query proxy mapping

`Observation` reports the manual proxy classification; `root-cause confidence` applies only to the architecture cause, not to the observation. “Partially” means the current component exists but its bounds/defaults or missing downstream layer prevent a demonstrated fix.

| Query | Proxy failure class / observation | Likely component | Component state at HEAD | Can current system address it? | Root-cause confidence | Why / next fix |
|---|---|---|---|---|---|---|
| q1 | exact proxy frame at ~rank 92 | X3/fusion ordering | contest-only, active | partially | LIKELY | identity survives but is buried; add sealed rank-depth/X3 diagnostics before tuning |
| q2 | deep buried | Phase3/4 score + X3 | promoted upstream, contest X3 | partially | LIKELY | symptom does not identify exact stage; trace rank at every boundary |
| q3 | same video, near shot | Phase5 frame localization | contest 5/3/1, unpromoted | partially | LIKELY | full row scorer exists but only top one frame/clue survives; calibrate alternatives |
| q4 | exact proxy frame at ~rank 100 | X3/fusion ordering | contest-only, active | partially | LIKELY | retrieval found exact identity; final order gives negligible rank utility |
| q5 | not classified | unknown | unknown | unknown | UNKNOWN | require artifact-level comparison before assigning component |
| q6 | not classified | unknown | unknown | unknown | UNKNOWN | require artifact-level comparison |
| q7 | not classified | unknown | unknown | unknown | UNKNOWN | require artifact-level comparison |
| q8 | TRAKE; useful/near top, lower tuples noisy | tuple generator/ranker/hedge allocation | legacy Cartesian/Hamming; T8A absent | no for Search V2 | LIKELY | build R2-labeled tuple diversity/rank test; do not assume all lower tuples are junk |
| q9 | same video, near shot | Phase5 localization | contest cut | partially | LIKELY | test multiple frame candidates and shot-aware selection |
| q10 | deep buried | Phase3/4/X3 ordering | mixed promoted/contest | partially | LIKELY | capture boundary ranks to locate first harmful reorder |
| q11 | deep buried | Phase3/4/X3 ordering | mixed promoted/contest | partially | LIKELY | same diagnostic; symptom alone is not causal proof |
| q12 | same video, near shot | Phase5 localization | contest cut | partially | LIKELY | retained-frame breadth and rematch need calibration |
| q13 | same video, near shot | Phase5 localization | contest cut | partially | LIKELY | same |
| q14 | not classified | unknown | unknown | unknown | UNKNOWN | require artifact-level comparison |
| q15 | video miss | Phase2B retrieval / Phase3 top-50 / Phase5 top-5 | active with finite caps | partially | LIKELY | distinguish arm miss from cap pruning; add bounded rescue only after trace |
| q16 | exact proxy frame at ~rank 39 | final ordering | X3 active, X2 neutral | partially | LIKELY | strong evidence of ranking loss after retrieval; sealed reranking study |
| q17 | same video, far localization | Phase5 target clue/frame search | contest 5/3/1 | partially | LIKELY | right video but far frame; inspect clue authority and within-video rank depth |
| q18 | deep buried | Phase3/4/X3 ordering | mixed promoted/contest | partially | LIKELY | boundary rank trace |
| q19 | same video near shot + overlong full-address answer | Phase5 + missing T8B canonicalization | localization partial; QA solver absent | no for answer | LIKELY | preserve raw OCR but propose concise answer with human confirmation; never silently rewrite |
| q20 | same video, far localization | Phase5 | contest cut | partially | LIKELY | evaluate target clue selection and retained depth |
| q21 | TRAKE; useful/near top, lower tuples noisy | tuple rank/diversity | legacy Cartesian/Hamming; T8A absent | no for Search V2 | LIKELY | bounded T8A/rank policy with real labels |
| q22 | video miss | retrieval/video aggregation | active with caps | partially | LIKELY | identify whether all arms miss or video falls outside top 50/5 |
| q23 | range answer instead of single numeric answer | missing QA canonicalization/answer contract | T8B absent, exact human text exported | no | LIKELY | unit/range policy with abstain and operator confirmation |
| q24 | same video, near shot | Phase5 localization | contest cut | partially | LIKELY | context clue survives Phase3/4 tests; frame breadth remains bottleneck |
| q25 | not classified | unknown | unknown | unknown | UNKNOWN | require artifact-level comparison |
| q26 | same video, near shot | Phase5 localization | contest cut | partially | LIKELY | calibration with shot-distance metric |
| q27 | video miss + missing-number symbolic query | retrieval plus absent T7.5 | Search V2 bounded; symbolic deferred | no for symbolic | LIKELY | amend T7.5 premise; first verify video retrieval, then deterministic set-difference solver |
| q28 | same video, far localization | Phase5 | contest cut | partially | LIKELY | inspect per-clue authority and full-row rank |
| q29 | same video, near shot | Phase5 localization | contest cut | partially | LIKELY | shot-aware frame alternatives |
| q30 | deep rank + wrong answer entity | X3/Phase5 plus missing T8B entity selection | ranking partial; answer solver absent | no for answer | LIKELY, mixed | split retrieval/localization and entity-answer failures; avoid one aggregate label |

No architecture root cause in this table is marked CONFIRMED solely from a final submission symptom. Confirming cause requires boundary-level rank/evidence traces under frozen inputs.

## 4. Ranking findings

Ranking is the highest-value diagnostic target because q1/q4/q16 show the proxy exact frame already present at ranks ~92/~100/~39. Current chain contains several independent reorder/prune points:

1. legacy arms rank frames, then legacy RRF and route shot diversity produce a 100-slot baseline;
2. Search V2 ranks per-clue visual/OCR evidence under a bounded plan;
3. Phase3 rank-normalizes evidence and ranks videos with promoted `normalized_soft_coverage`, retaining 50;
4. Phase4 beam search retains two hypotheses/video, but selected neutral order weight gives no preference based on order quality;
5. Phase5 selects five videos/three clues and keeps one frame per clue;
6. X2 is identity because no verifier results exist;
7. X3 RRF-fuses localization identities and the legacy list with `k=3`, applies shot diversity, and truncates to 100;
8. operator order can finally be changed by explicit human review.

The current system can mechanically move identities, but no R2 evidence proves that current X3 ordering improves rank utility. The correct next step is a read-only rank ledger per query—identity and score/rank at every boundary—then a sealed comparison of alternative objectives. Raising weights or caps before that would confound video retrieval, localization and fusion.

`R2_RANKING_GAP_STATUS=CONFIRMED_PROXY_SYMPTOM__ROOT_CAUSE_NEEDS_BOUNDARY_TRACE`.

## 5. Localization findings

The Phase5 full-row primitive is real: selected `(video, clue)` pairs use existing `search_within_video` over official mapped rows. The weakness is the contest envelope around it:

- target videos: at most 5 distinct temporal videos;
- target clues: at most 3/video;
- frames retained: 1/clue;
- global rows scored: at most 9,480;
- final localizations: at most 15;
- no T5.7 calibration and no T5.9 promotion.

Near-shot and far-localization groups jointly cover 11 queries in the proxy taxonomy, with additional overlap in buried cases. One frame/clue gives rematch almost no alternative temporal geometry and makes a near-correct within-video rank 2 indistinguishable from total absence downstream. The next evidence should measure: target-video recall at 1/5/10/50, target-clue coverage, exact/shot-distance rank of the reference frame in full-row results, and X3 survival at each retained depth.

`R2_LOCALIZATION_GAP_STATUS=HIGH_PRIORITY__CURRENT_CONTEST_BOUNDS_UNCALIBRATED`.

## 6. QA findings

QA frame retrieval shares KIS and can receive X3 slots when Search V2 is ON, but answer production is entirely human:

- there is no T8B module or runtime call;
- OCR can rank/retrieve evidence but does not produce an answer;
- `set_answer` only limits length, requires nonblank text and binds confirmation to rank-1 identity/snapshot;
- no unit stripping, address shortening, range resolution, entity selection or official answer matcher runs;
- export repeats the exact same operator answer on every exportable QA frame row;
- there is no multi-answer candidate fallback.

This explains why current architecture cannot automatically prevent q19's full-address over-answer, q23's range instead of a single number, or q30's wrong entity. A high-ROI first amendment is not a generative oracle: define answer-bearing evidence, concise typed candidates, task-specific normalization that preserves raw text, explicit ambiguity/abstain, and final human confirmation. Tests must include q19/q23/q30-shaped cases and prove that normalization never silently changes operator-approved bytes.

`R2_QA_GAP_STATUS=CONFIRMED_ARCHITECTURE_ABSENCE__T8B_NOT_IMPLEMENTED`.

## 7. TRAKE findings

TRAKE branches before the KIS/QA service. Current policy:

- stage 1 ranks videos from event scores and temporal DP, normally up to 50 candidates and two chosen videos;
- per-event windows feed `depth_plan`;
- `generate_index_tuples` uses a Cartesian product and Hamming-distance ordering by default;
- strict frame-time monotonicity and tuple dedup are enforced;
- `fill_to_max` grows candidate depths, with current enumeration product cap `4 × max_total`;
- output is capped at 100;
- default `min_slots_per_video=0` can let the first video use all remaining rows and starve the hedge;
- optional expected-gain ranking exists but is not the default;
- T8A does not exist; UI disables Search V2 for TRAKE, and direct API Search V2 only emits a sidecar without changing answers.

The q8/q21 proxy pattern is consistent with a coherent top DP path followed by combinatorial nearby index changes that are diverse syntactically but not necessarily useful semantically. It does not prove all 99 lower rows are junk. The remote postmortem's 1,080-combination historical observation also must not be described as current runtime: current code stops fill growth beyond a 400-product bound for 100 output rows.

`R2_TRAKE_GAP_STATUS=CONFIRMED_ARCHITECTURE_GAP__T8A_ABSENT_CARTESIAN_DEFAULT_ACTIVE`.

## 8. Video-miss findings

Only q15/q22/q27 are proxy video misses, so global retrieval expansion is lower ROI than ordering/localization fixes. A video can be lost at a raw arm, per-clue budget, Phase3 top 50, Phase4 beam or Phase5 top 5. The final symptom does not identify which. For each miss, record the reference video rank in every raw arm, each clue list, Phase3 aggregate, Phase4 hypotheses and Phase5 selection. Only then choose between query routing, wider target rescue, another modality (for example ASR) or an operator fallback.

`R2_VIDEO_MISS_STATUS=3_PROXY_CASES__LOSS_STAGE_UNKNOWN`.

## 9. Symbolic q27 review

The original master plan deferred T7.5 because `plan:symbolic=0/25` in the then-current-year fixture. Round2_NEW q27 asks which number from 1–8 did not appear in the first 16 seconds. That is a direct symbolic sequence/set-difference task, even if video retrieval also failed.

```text
DOES_Q27_REMOVE_OLD_DEFER_JUSTIFICATION=true
T7_5_STATUS=DEFERRED
T7_5_DEFER_VERDICT=DEFER_REASON_OBSOLETE_NEEDS_REPLAN
```

This does not authorize implementation. It means prevalence must be recomputed and a deterministic, evidence-bounded solver considered in an amended plan.

`R2_SYMBOLIC_GAP_STATUS=OBSERVED_NEW_CASE__OLD_DEFER_PREMISE_OBSOLETE`.

## 10. Current capability versus R2 gaps

| Gap | Existing capability | Missing/effective limitation | Verdict |
|---|---|---|---|
| Exact frame buried | legacy + Phase3/4 + Phase5 + X3 | no R2-calibrated final ordering; X2 neutral | system reaches identity but does not rank it usefully |
| Same-video localization | full mapped-row scorer | only 5 videos, 3 clues, 1 frame/clue; no T5.7 | partial capability, unpromoted |
| QA text/entity | human text and confirmation | no answer extraction/canonicalization/matcher | absent automated capability |
| TRAKE lower tuples | DP, monotonic filter, bounded Cartesian generator | no T8A semantic sequence reranker/diversity objective | legacy only |
| Video miss | multi-arm/per-clue retrieval, 50-video aggregation | loss stage unknown; target narrows to five | diagnose before expansion |
| Symbolic | intent can name symbolic | no T7.5 solver; old prevalence stale | re-plan |
| Count/Relation | deterministic modules/tests | no typed authority, detection runtime or service call | not effective for R2 |

## 11. Priority recommendations

### P0 — boundary-level ranking/X3 evidence

```text
AREA=Ranking/X3/fusion ordering
R2_CASES_AFFECTED=q1,q2,q4,q10,q11,q16,q18,q30
CURRENT_COMPONENT_STATE=Phase3/4 promoted; X3 contest-only; X2 neutral
WHY_NOW=exact proxy frames survive to ranks 39/92/100
DEPENDENCIES=frozen query/source/proxy mapping and per-boundary provenance
EXPECTED_SCOPE=read-only replay ledger, rank-depth metrics, sealed ablations
RISK=proxy-reference overfit
PLAN_TASKS_REUSED=T3.4,T3.6,T3.8,X3
NEW_PLAN_AMENDMENT_REQUIRED=true
DO_NOT_DO=tune live weights against 14.8 submission
```

### P0 — Phase5 localization calibration

```text
AREA=within-video targets and retained frame depth
R2_CASES_AFFECTED=q3,q9,q12,q13,q17,q19,q20,q24,q26,q28,q29
CURRENT_COMPONENT_STATE=contest 5/3/1/9480; T5.7/T5.9 absent
WHY_NOW=11 proxy same-video localization cases plus buried overlap
DEPENDENCIES=rank ledger and shot-distance labels
EXPECTED_SCOPE=target recall, frame-depth/shot-distance sweep under hard budget
RISK=latency and leakage
PLAN_TASKS_REUSED=T5.1-T5.9
NEW_PLAN_AMENDMENT_REQUIRED=true
DO_NOT_DO=declare current Phase5 promoted
```

### P0 — low-cost QA contract/canonicalization

```text
AREA=QA answer layer
R2_CASES_AFFECTED=q19,q23,q30
CURRENT_COMPONENT_STATE=T8B absent; human text copied exactly
WHY_NOW=direct submission loss with smaller scope than new retrieval models
DEPENDENCIES=official answer format and raw OCR preservation
EXPECTED_SCOPE=typed candidates, concise normalization, ambiguity/abstain, human confirm
RISK=incorrect destructive normalization
PLAN_TASKS_REUSED=T8B.1-T8B.4
NEW_PLAN_AMENDMENT_REQUIRED=true
DO_NOT_DO=silently overwrite operator answer
```

### P1 — TRAKE sequence policy

```text
AREA=TRAKE T8A and tuple diversity/ranking
R2_CASES_AFFECTED=q8,q21
CURRENT_COMPONENT_STATE=legacy Cartesian/Hamming; zero-reserve can starve hedge
WHY_NOW=proxy top tuple near useful while remaining rank budget was weak
DEPENDENCIES=real labeled tuple utility and video hedge evidence
EXPECTED_SCOPE=bounded reranker/reserve/diversity experiment
RISK=pruning useful recall
PLAN_TASKS_REUSED=T8A.1-T8A.4
NEW_PLAN_AMENDMENT_REQUIRED=true
DO_NOT_DO=assume 99 lower tuples are all invalid
```

### P1 — bounded video-miss rescue

```text
AREA=raw/per-clue/Phase3/Phase5 miss localization
R2_CASES_AFFECTED=q15,q22,q27
CURRENT_COMPONENT_STATE=multi-arm exists; loss boundary unknown
WHY_NOW=catastrophic but only 3/30 proxy cases
DEPENDENCIES=reference-video rank at every stage
EXPECTED_SCOPE=query-specific rescue budget; evaluate ASR only if evidence points there
RISK=global latency explosion
PLAN_TASKS_REUSED=T3.8,T5.1,T5.2,X3
NEW_PLAN_AMENDMENT_REQUIRED=true
DO_NOT_DO=globally raise all caps
```

P2 is the correct place to re-plan symbolic q27 and Count/Relation data/authority integration. Negation, Comparison, ASR and VLM/agentic feedback remain optional research until a labeled failure class justifies them.

## 12. Final postmortem verdict

Round2 proxy evidence shifts the next frontier away from broad new retrieval features. The first two evidence programs should locate rank loss and calibrate Phase5 breadth; the first low-cost product fix should address QA answer form; TRAKE needs an explicit sequence-utility policy; video misses need boundary diagnosis rather than global cap increases. Search V2 should remain default OFF and Phase5/X2/X3/X4 should remain unpromoted until those gates are rebuilt.
