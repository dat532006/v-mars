# AIC Search V2 — Current Working State (2026-09-02)

## 1. Audited state

| Key | Value |
|---|---|
| Branch | `phase2-plus` |
| Audited runtime/benchmark engine HEAD | `26133b479413319cdf33631a1dc5e6b340bb5064` |
| Fetched `origin/phase2-plus` | `5a9d982e5f4d70db032185af5f3a0dd78d14adb1` |
| Closeout engine relation | local ahead of fetched remote by 12 commits, behind by 0 |
| Master plan | `AIC_SearchV2_Phase3Plus_Detailed_Implementation_Plan_2026-08-28.md` |
| Plan version | `phase3plus-detailed-v1` |
| Registry | 54 entries; 53 PLANNED completion tasks plus T7.5 DEFERRED |
| Formal completion | **false** |

This is a reconciliation snapshot, not authority to implement the next task. The pre-existing `docs/Plans/Current/CURRENT_WORKING_STATE.md` stops at an earlier Phase3/H1 handoff and is superseded for current-state interpretation by this dated audit.

## 2. Where the system actually is

Phase 3 (T3.1–T3.10) and Phase 4 (T4.1–T4.9) exist, are integrated, tested and formally promoted. X6 also met its planned golden-fixture gate. Phase 5 has contest implementations for T5.1–T5.6 and T5.8 on the current KIS/QA Search V2 runtime path, but T5.7 calibration and T5.9 promotion were bypassed; Phase 5 is therefore not DONE as planned.

TVF.1–TVF.6, DetectionStore, Count and Relation exist and pass unit/contract tests, but no production orchestrator calls them. X1 is only a partial compatibility seam: current literal authority makes Count/Relation abstain. X2 runs with empty verifier results and neutral weights. X3 produces/falls back to 100 official frame slots, X4 exposes them, and the operator consumes them when structurally valid. These contest components were not formally promoted.

Negation, Comparison, T8A, T8B and X5 are absent/bypassed. T7.5 remains formally DEFERRED, but Round2 q27 invalidates the old empirical justification `symbolic=0/25`; it now needs re-planning. Consequently `PHASE3_PLUS_FORMALLY_COMPLETE=false` even though the contest cut ran end-to-end.

## 3. Status model and counts

`IMPLEMENTED` means the planned artifact/code exists. `INTEGRATED` means it is connected to its planned downstream/production chain (a pure fixture/test/promotion task may be integrated without being a runtime function). `RUNTIME_REACHABLE` means a normal current request can execute it. `RUNTIME_EFFECTIVE` means it can change current ranking/answer, not merely emit neutral metadata. `PROMOTED` requires the plan's formal human gate, not just green tests.

| Measure | Registry denominator | Planned-only denominator (excludes T7.5) |
|---|---:|---:|
| Implemented | 40/54 = 74.07% | 40/53 = 75.47% |
| Integrated | 30/54 = 55.56% | 30/53 = 56.60% |
| Promoted | 20/54 = 37.04% | 20/53 = 37.74% |
| Formally complete | 0/1 = 0% | 0/1 = 0% |

Status distribution: `DONE_AS_PLANNED=20`, `CONTEST_ONLY=10`, `IMPLEMENTED_NOT_INTEGRATED=9`, `PARTIAL=1`, `BYPASSED=12`, `DEFERRED=1`, `NOT_STARTED=1`.

## 4. Complete 54-task reconciliation matrix

Legend: I=implemented, G=integrated, R=runtime reachable, T=tested, P=promoted, E=runtime effective. All are explicit Y/N. `Agg`, `Tmp`, `Loc`, `VF`, `Det`, `Cnt`, `Rel`, `WS`, `TRK` abbreviate `aggregation.py`, `temporal.py`, `localization.py`, `verifiers/framework.py`, `detections.py`, Count, Relation, workspace tests, and TRAKE tests. Evidence SHAs are short prefixes of commits present at audited HEAD.

| Task | Plan title | Owner | Depends on | Current status | I | G | R | T | P | E | Contest amendment | Evidence files | Evidence tests | Evidence commits | Gap | Next required action |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---|---|---|---|---|---|
| T3.1 | Nối real RetrievalBundle seam | 32GB | — | DONE_AS_PLANNED | Y | Y | Y | Y | Y | Y | none | `service.py`, `interfaces.py` | runtime/interfaces | `cd9bbd9` | none current | preserve contract |
| T3.2 | Aggregation input/status gate | 32GB | T3.1 | DONE_AS_PLANNED | Y | Y | Y | Y | Y | Y | none | Agg | aggregation | `7207ff7` | none current | preserve gate |
| T3.3 | Lossless video/clue grouping | 32GB | T3.2 | DONE_AS_PLANNED | Y | Y | Y | Y | Y | Y | none | Agg | aggregation | `82717f1` | none current | preserve lineage |
| T3.4 | Rank-normalized scoring | 32GB | T3.3 | DONE_AS_PLANNED | Y | Y | Y | Y | Y | Y | none | Agg | aggregation | `217a76a` | ranking quality now needs R2 evaluation | evaluate, do not silently tune |
| T3.5 | ClueContributionV1 | 32GB | T3.4 | DONE_AS_PLANNED | Y | Y | Y | Y | Y | Y | none | Agg | aggregation | `26d05d4` | none structural | retain provenance |
| T3.6 | Versioned video fusion | 32GB | T3.5 | DONE_AS_PLANNED | Y | Y | Y | Y | Y | Y | none | Agg | aggregation | `5a3bbec` | top-50/video score may bury R2 evidence | new accuracy calibration gate |
| T3.7 | Bounded AggregationBundle | 32GB | T3.6 | DONE_AS_PLANNED | Y | Y | Y | Y | Y | Y | none | Agg | aggregation | `ce3fee1` | none structural | preserve bound |
| T3.8 | Phase3 max-video/fusion calibration | 32GB | T3.7 | DONE_AS_PLANNED | Y | Y | N | Y | Y | N | none | Phase3 report | aggregation/calibration | `b5156db`,`c676e21` | pre-R2 calibration objective | reopen only under amended accuracy plan |
| T3.9 | Phase3 25-query integration test | 32GB | T3.7 | DONE_AS_PLANNED | Y | Y | N | Y | Y | N | none | tests/fixtures | aggregation | `11801d5` | old 25-query scope lacks R2_NEW | add new benchmark later |
| T3.10 | Phase3 promotion gate | 32GB | T3.8,T3.9 | DONE_AS_PLANNED | Y | Y | N | Y | Y | N | none | Phase3 report | full suite | `bd6ede3`,`3f5d317` | promotion is historical, not R2 quality proof | keep promoted; amend separately |
| X6 | Golden fixture for 24GB lane | 32GB | T3.7 | DONE_AS_PLANNED | Y | Y | N | Y | Y | N | none | phase3plus fixture | aggregation/VF | `13ce44d` | fixture predates R2_NEW | add versioned new fixture, do not mutate old |
| TVF.1 | Build VerifierRequestV1 | 24GB | X6 | IMPLEMENTED_NOT_INTEGRATED | Y | N | N | Y | N | N | contest path omits VF | VF | verifier contracts | `2135686` | no production caller | integrate only after typed evidence gate |
| TVF.2 | Registry/intent dispatch | 24GB | TVF.1 | IMPLEMENTED_NOT_INTEGRATED | Y | N | N | Y | N | N | contest path omits VF | VF | verifier contracts | `eda1e50` | registry used only in tests | production orchestration design |
| TVF.3 | Bounded verifier context | 24GB | TVF.2 | IMPLEMENTED_NOT_INTEGRATED | Y | N | N | Y | N | N | contest path omits VF | VF | verifier contracts | `8d2a0bb` | no runtime context construction | wire detection/evidence inputs explicitly |
| TVF.4 | Verdict/failure/fallback table | 24GB | TVF.3 | IMPLEMENTED_NOT_INTEGRATED | Y | N | N | Y | N | N | contest path omits VF | VF | verifier contracts | `82ac925` | no production verdict | retain fail-closed semantics |
| TVF.5 | Shared verifier harness | 24GB | TVF.4 | IMPLEMENTED_NOT_INTEGRATED | Y | N | N | Y | N | N | contest path omits VF | VF | verifier contracts | `3f3efb0` | synthetic contract, no real GT | add real labeled promotion data |
| TVF.6 | Deterministic result collector | 24GB | TVF.5 | IMPLEMENTED_NOT_INTEGRATED | Y | N | N | Y | N | N | X2 receives empty tuple | VF | verifier contracts | `d415bcd` | collector never called in service | integration task/gate |
| T7.0 | Instance+box detection index | 24GB | TVF.3 | IMPLEMENTED_NOT_INTEGRATED | Y | N | N | Y | N | N | excluded from contest path | Det | detections | `28430c8` | no production artifact/load; current expected JSONL absent | data/provenance plan before integration |
| T4.1 | Temporal order primitive | 32GB | T3.7 | DONE_AS_PLANNED | Y | Y | Y | Y | Y | Y | none | Tmp | temporal | `7bb08af` | none structural | preserve identity order |
| T4.2 | Ordered clue model | 32GB | T4.1 | DONE_AS_PLANNED | Y | Y | Y | Y | Y | Y | none | Tmp | temporal | `2d872bb`,`7bb08af` | depends on structurer correctness | R2 diagnostic replay |
| T4.3 | Bounded beam hypotheses | 32GB | T4.2 | DONE_AS_PLANNED | Y | Y | Y | Y | Y | Y | none | Tmp | temporal | `7bb08af` | beam=2 can prune useful path | benchmark before change |
| T4.4 | Soft score + missing/partial | 32GB | T4.3 | DONE_AS_PLANNED | Y | Y | Y | Y | Y | Y | none | Tmp | temporal | `7bb08af` | selected neutral weight makes order-quality multiplier inert | amended accuracy calibration |
| T4.5 | Repeated event + multi-shot | 32GB | T4.4 | DONE_AS_PLANNED | Y | Y | Y | Y | Y | Y | none | Tmp | temporal | `7bb08af` | R2 temporal cases not labeled | new test set |
| T4.6 | TemporalBundleV1 | 32GB | T4.5 | DONE_AS_PLANNED | Y | Y | Y | Y | Y | Y | none | Tmp | temporal | `7bb08af` | none structural | preserve contract |
| T4.7 | Beam/frame/order calibration | 32GB | T4.6 | DONE_AS_PLANNED | Y | Y | N | Y | Y | N | none | Phase4 report | temporal | `991dddb`,`bbe9143` | calibration predates R2_NEW | new objective, separate gate |
| T4.8 | Phase4 integration test | 32GB | T4.6 | DONE_AS_PLANNED | Y | Y | N | Y | Y | N | none | tests/fixture | temporal | `d0e41c9` | synthetic/frozen 25-query scope | extend via new fixture |
| T4.9 | Phase4 promotion gate | 32GB | T4.7,T4.8 | DONE_AS_PLANNED | Y | Y | N | Y | Y | N | none | Phase4 report | full suite | `0e55b2d`,`16728ce` | historical gate, not R2 accuracy proof | retain; amend rather than overwrite |
| T5.1 | Bounded video/clue targets | 32GB | T4.6 | CONTEST_ONLY | Y | Y | Y | Y | N | Y | max 5 videos/3 clues | Loc | localization | `baa4a1b` | not formally calibrated | execute T5.7-equivalent accuracy gate |
| T5.2 | Adapter over search_within_video | 32GB | T5.1 | CONTEST_ONLY | Y | Y | Y | Y | N | Y | arm2/full mapped rows | Loc,service | localization | `baa4a1b` | only selected videos/clues reached | benchmark target recall |
| T5.3 | Refinement RetrievalBundleV1 | 32GB | T5.2 | CONTEST_ONLY | Y | Y | Y | Y | N | Y | contest bundle | Loc | localization | `baa4a1b` | no formal promotion evidence | validate on R2 cases |
| T5.4 | Within-video frame cut/rank | 32GB | T5.3 | CONTEST_ONLY | Y | Y | Y | Y | N | Y | retain 1 frame/clue | Loc | localization | `baa4a1b` | severe alternative loss | P0 localization calibration |
| T5.5 | Temporal rematch | 32GB | T5.4 | CONTEST_ONLY | Y | Y | Y | Y | N | Y | rematch contest path | Loc,Tmp | localization | `baa4a1b` | input has at most one frame/clue | measure diversity and rematch value |
| T5.6 | LocalizationBundleV1 | 32GB | T5.5 | CONTEST_ONLY | Y | Y | Y | Y | N | Y | ≤15 localizations | Loc | localization | `baa4a1b` | formal boundary not promoted | produce T5.9 evidence after calibration |
| T5.7 | max_frames_per_clue calibration | 32GB | T5.6 | BYPASSED | N | N | N | N | N | N | skipped for deadline | only fixed constants | none | `baa4a1b` context | no measurement report | run new labeled calibration |
| T5.8 | Phase5 integration test | 32GB | T5.6 | CONTEST_ONLY | Y | Y | N | Y | N | N | compact controlled E2E | localization test | localization | `baa4a1b` | controlled/fake service, not real corpus | add real replay evidence |
| T5.9 | Phase5 promotion gate | 32GB | T5.7,T5.8 | BYPASSED | N | N | N | N | N | N | skipped for contest | Phase5 report absent | none | none | mandatory predecessor T5.7 missing | independent promotion after evidence |
| X1 | Localization fan-out to requests | 24GB | T5.6,TVF.6 | PARTIAL | Y | N | N | Y | N | N | only Count/Relation compatibility | VF | verifier bonus lane | `a4d6eb1`,`5c1824d` | literal Count and empty Relation payload; no service caller | typed authority + real integration |
| T7.1 | Count verifier | 24GB | X1 | IMPLEMENTED_NOT_INTEGRATED | Y | N | N | Y | N | N | pre-real path abstains | Cnt,Det | count/bonus lane | `5ff206e` | no typed concept/number or production detection store | labeled data and production adapter |
| T7.2 | Relation verifier | 24GB | X1 | IMPLEMENTED_NOT_INTEGRATED | Y | N | N | Y | N | N | pre-real path abstains | Rel,Det | relation/bonus lane | `780bd51` | no typed subject/object/relation; no caller | typed relation authority and data |
| T7.3 | Negation verifier | 24GB | X1 | BYPASSED | N | N | N | N | N | N | intentionally skipped in contest cut | file absent | none | none | implementation and coverage semantics absent | re-plan independently if ROI supports |
| T7.4 | Comparison verifier | 24GB | X1 | BYPASSED | N | N | N | N | N | N | intentionally skipped in contest cut | file absent | none | none | implementation absent | re-plan independently if ROI supports |
| T7.5 | Symbolic sequence verifier | 24GB | — | DEFERRED | N | N | N | N | N | N | plan-original defer, not contest invention | file absent | old fixture symbolic=0 | plan only | R2 q27 invalidates old prevalence premise | amend plan; do not auto-implement |
| X2 | Verifier adjustment | 24GB | T7.1–T7.4 | CONTEST_ONLY | Y | Y | Y | Y | N | N | empty results + weights 1.0 | Loc | localization | `baa4a1b` | code reachable but effect identity | integrate verified results after gates |
| X3 | Final 100 slots | 32GB | X2 | CONTEST_ONLY | Y | Y | Y | Y | N | Y | RRF localization+legacy, fallback | Loc,WS | localization/workspace/frontend | `baa4a1b`,`4503c82` | useful exact frames still buried | P0 ranking/X3 measurement |
| X4 | Phase3+ API exposure | 32GB | X3 | CONTEST_ONLY | Y | Y | Y | Y | N | Y | separate experimental record | API models/routes | service API/WS | `baa4a1b`,`4503c82` | no formal integration gate | stabilize only after upstream promotion |
| T8A.1 | TRAKE localization adapter | 24GB | TVF.6,T5.6 | BYPASSED | N | N | N | N | N | N | TRAKE stayed separate legacy | file absent | TRK only legacy | none | no adapter | design from R2 q8/q21 evidence |
| T8A.2 | TRAKE verifier/solver | 24GB | T8A.1 | BYPASSED | N | N | N | N | N | N | contest skip | `verifiers/trake.py` absent | TRK legacy | none | no reranker | bounded sequence policy plan |
| T8A.3 | TRAKE missing/abstain | 24GB | T8A.2 | BYPASSED | N | N | N | N | N | N | contest skip | absent | none | none | no task solver status | include in T8A design |
| T8A.4 | TRAKE task tests | 24GB | T8A.3 | BYPASSED | N | N | N | N | N | N | contest skip | absent | legacy tests only | none | no Phase5/T8A real GT tests | build R2-derived test set |
| T8B.1 | QA localization adapter | 24GB | TVF.6,T5.6 | BYPASSED | N | N | N | N | N | N | QA stayed human | file absent | WS QA-state only | none | no answer-bearing adapter | specify answer evidence contract |
| T8B.2 | QA answer extractor | 24GB | T8B.1 | BYPASSED | N | N | N | N | N | N | contest skip | `verifiers/qa.py` absent | none | none | no extraction/canonicalization | P0 low-cost canonicalization first |
| T8B.3 | QA state/abstain integration | 24GB | T8B.2 | BYPASSED | N | N | N | N | N | N | human confirmation remains | WS human state | WS tests | legacy only | no solver output binding | design fail-closed human override |
| T8B.4 | QA task tests | 24GB | T8B.3 | BYPASSED | N | N | N | N | N | N | contest skip | absent | export/state tests only | none | no answer correctness cases | add q19/q23/q30 fixtures |
| X5 | 25-query E2E replay | 32GB | X4,T8A.4,T8B.4 | NOT_STARTED | N | N | N | N | N | N | skipped for deadline | replay script absent | none | none | final integration proof absent | new scoped replay after replan |

## 5. Git lineage sufficient to prove state

| Component | First implementation SHA | Promotion SHA | Integration SHA | Present at audited HEAD |
|---|---|---|---|---:|
| Phase3 T3.1–T3.7 | `cd9bbd9` → `ce3fee1` | `bd6ede3`, human config/handoff `3f5d317` | same branch | yes |
| Phase3 calibration/tests/X6 | `11801d5`,`13ce44d`,`b5156db` | `3f5d317` | same branch | yes |
| Phase4 | `2d872bb`,`7bb08af` | `0e55b2d` | `16728ce` | yes |
| TVF.1–TVF.6 | `2135686` → `d415bcd` | none | no production integration | yes |
| Detection/Count/Relation/X1 | `28430c8`,`a4d6eb1`,`5ff206e`,`780bd51` | none | compatibility test `5c1824d`, not service | yes |
| Phase5/X2/X3/X4 contest cut | `baa4a1b` | none | workspace X3 `4503c82` | yes |
| Contest data overrides | `9cc71d9` | none | contest runtime | yes |
| OCR prewarm | `ba055bc` | none | standard startup | yes |
| Operator formatting/runbook | `a8be98a`,`66c7168` | none | frontend/workspace | yes |
| Post-contest remote report | `5a9d982` | n/a | report lineage | yes |

## 6. Contest deviation matrix (15 verified items)

Human authorization is marked `UNKNOWN` unless a current artifact proves it; Git presence or a commit message is not itself a human gate.

| ID | Plan expectation | Contest change | Why/evidence | Human authorized | Current code state | Formal debt | Action required |
|---|---|---|---|---|---|---|---|
| D01 | T5 bounds selected by calibration | fixed 5 videos/3 clues/1 frame/9,480 rows | contest constants in Loc | UNKNOWN | active ON | T5.7 missing | labeled calibration |
| D02 | T5.7 measurement report | skipped | report absent | UNKNOWN | no task artifact | G-5.7 open | measure target/frame recall |
| D03 | T5.9 Phase5 promotion | skipped | no Phase5 report/gate | UNKNOWN | Phase5 active but experimental | G-PHASE5 open | independent promotion review |
| D04 | TVF/X1 feed specialized verifiers | production call omitted | no caller; compatibility only | UNKNOWN | modules idle | G-VF/X1 open | typed authority + integration |
| D05 | T7.3 optional Negation | skipped | file absent | UNKNOWN | absent | G-7.3/open plan decision | re-evaluate ROI |
| D06 | T7.4 optional Comparison | skipped | file absent | UNKNOWN | absent | G-7.4/open plan decision | re-evaluate ROI |
| D07 | X2 applies verifier results | empty tuple, all weights 1.0 | Loc line 881 / X4 record | UNKNOWN | active neutral | no verifier effect/gate | do not tune before real verifier proof |
| D08 | T8A adapts Phase5 to TRAKE | skipped; TRAKE separate legacy | UI excludes V2, files absent | UNKNOWN | legacy Cartesian path | G-PHASE8A open | R2-derived T8A plan |
| D09 | T8B answer-bearing QA layer | skipped; human answer retained | files absent, `set_answer` | UNKNOWN | human-only | G-PHASE8B open | low-cost QA contract/canonicalizer |
| D10 | X3 after promoted dependencies | contest RRF localization+legacy | `baa4a1b` | UNKNOWN | active ON with legacy fallback | no formal X3 gate | rank-depth evaluation |
| D11 | X4 after promoted dependencies | exposed contest record early | `baa4a1b`,`4503c82` | UNKNOWN | operator consumes valid 100 slots | G-INTEGRATION open | gate after upstream closure |
| D12 | X5 full 25-query replay | skipped | script absent | UNKNOWN | absent | final E2E proof missing | rebuild scope after R2 replan |
| D13 | all gates close Phase3+ | contest-ready substituted for formal completion | missing gates/tasks | UNKNOWN | E2E exists, formal false | 53-task criterion fails | do not declare complete |
| D14 | experimental remains rollbackable until default decision | default kept OFF | frontend/API default false | consistent with safety, no contrary proof | active only by flag | default-on decision absent | keep OFF during rework |
| D15 | planned integration lane | emergency operator X3 wiring + OCR prewarm | `4503c82`,`ba055bc` | UNKNOWN | both present and tested | no dedicated promotion artifact | retain, include in next integration gate |

T7.5 is not counted as a contest deviation because the master plan already marked it DEFERRED. Its old justification is now obsolete after q27 and is recorded as planning debt.

## 7. Formal completion audit

| Criterion | Required | Current | Pass | Evidence | Blocker |
|---|---|---|---:|---|---|
| 53 PLANNED tasks DONE | 53 | 20 DONE_AS_PLANNED; 10 CONTEST_ONLY; remainder partial/bypassed/not started | no | task matrix | 33 not DONE_AS_PLANNED |
| G-PHASE3 | human PASS | promoted | yes | Phase3 report, `3f5d317` | — |
| G-PHASE4 | human PASS | promoted | yes | Phase4 report, `0e55b2d`,`16728ce` | — |
| G-PHASE5 | human PASS | absent | no | no Phase5 report | T5.7/T5.9 |
| G-VF | human PASS | absent | no | framework tests only | no production integration/real evidence |
| G-PHASE7 | human PASS | absent | no | Count/Relation unit tests only | T7.3/7.4 and real runtime |
| G-PHASE8A | human PASS | absent | no | T8A files absent | all T8A tasks |
| G-PHASE8B | human PASS | absent | no | T8B files absent | all T8B tasks |
| G-INTEGRATION | human PASS | absent | no | contest cut only | upstream gates and X5 |
| X5 25-query replay | pass | script/test absent | no | `scripts/aic_searchv2_replay.py` absent | X5 |
| Full current AIC suite | green | 2097 pass, 3 skip across 96 resolved AIC test files | yes | 2026-09-02 closeout command | not a substitute for X5 |
| Legacy OFF byte-identical | proven | current OFF regression tests pass | yes for current tested scope | workspace/runtime tests | no new full X5 replay |
| Bounded | all layers finite | code/tests enforce 50,100,5/3/1,9480,100 | yes for implemented path | aggregation/temporal/localization/TRAKE tests | quality not implied |
| No interface contradiction | formal integration proof | unit/contract suite green, final independent gate absent | no | interfaces/tests | G-INTEGRATION/X5 |
| Authority unchanged | exact authority proof | source-identity tests green; full external archive comparison not performed | no | test evidence only | completion-level provenance missing |
| No crash/OOM/hang/leak | full real replay | current tests pass; no live real-corpus X5/smoke | no | suite timing | X5/native runtime evidence |
| Current Working State updated | current dated state | this document | yes | this file | old undated pointer remains historical |

`PHASE3_PLUS_FORMALLY_COMPLETE=false`.

## 8. Test audit by subsystem

| Task/group | Test file(s) | Unit | Contract | Integration | Real runtime | Missing/limitation |
|---|---|---:|---:|---:|---:|---|
| Phase3/X6 | `test_aic_search_v2_aggregation.py` | yes | yes | 25 frozen queries | no current corpus | fixture/proxy only |
| Phase4 | `test_aic_search_v2_temporal.py` | yes | yes | 25 frozen queries | no current corpus | neutral-order quality unmeasured on R2 |
| Phase5/X2/X3 | `test_aic_search_v2_localization.py` | yes | yes | controlled service chain | no | synthetic/controlled; T5.7 absent |
| Phase2B/X4 API | runtime/interfaces/source/service API tests | yes | yes | API with fakes | partial | no X5 full corpus |
| Operator X3 | `test_aic_workspace.py`, frontend search/request/result tests | yes | yes | API/workspace | simulated | real operator session not replayed |
| TVF/X1 | `test_aic_search_v2_verifiers.py`, bonus lane | yes | yes | compatibility | no | SYNTHETIC_ONLY; current authority abstains |
| Detection/Count/Relation | detection/count/relation tests | yes | yes | injected stores | no | SYNTHETIC_ONLY except raw detection parser fixture; no production load |
| OCR warmup | app/service API/persistent worker tests | yes | partial | startup behavior | no live model | asset readiness not smoke-tested |
| QA | workspace/submission/official pack tests | state/export | yes | human workflow | no answer solver | no q19/q23/q30 correctness/canonicalization |
| TRAKE | `test_aic_trake*.py` | yes | yes | generator/pipeline | synthetic | no T8A, no official R2 GT quality |
| X5 | none | no | no | no | no | script absent |

Current validation: full AIC scope `2097 passed, 3 skipped` across 96 resolved `test_aic*.py` files; Ruff check/format PASS; `git diff --check` PASS. Frontend was not touched in the Phase5 closeout; the earlier audited frontend result remains historical rather than rerun evidence. The system `python` invocation lacked pytest and stopped before collection; the authoritative run used the repository `.venv` with `PYTHONUTF8=1`.

## 9. Current runtime mode and defaults

| Item | State |
|---|---|
| Search V2 default | OFF in API model and frontend payload |
| KIS/QA ON path | Phase2B → promoted Phase3/4 → contest Phase5 → empty-neutral X2 → X3 → X4 |
| Operator X3 | yes, only for valid dense 100-slot record; otherwise legacy fallback |
| TRAKE Search V2 | UI disables it; API sidecar cannot change tuple output |
| QA Search V2 | affects frame ranking only; answer remains human typed |
| OCR warmup | present in standard startup |
| Count/Relation | implemented, no production caller/effect |
| Negation/Comparison | absent |

## 10. DO NOT CONTINUE FROM MASTER PLAN TASK NUMBER BLINDLY

The next action is not simply “start T5.7” or “continue T7.3.” Contest work crossed several original dependencies without promotion, while R2 proxy evidence changed the value ordering. Continuing by task number would risk calibrating the wrong ranking objective, promoting a one-frame-per-clue cut before diagnosing buried-frame loss, or building low-prevalence verifiers before fixing QA/TRAKE submission losses.

Replanning must separate:

- **PLAN_DEBT:** close evidence/gates for Phase5, X2/X3/X4 and rebuild X5 scope;
- **R2_ACCURACY_WORK:** measure X3/fusion ordering and Phase5 localization using query-level proxy/GT labels;
- **LOW_COST_SUBMISSION_FIX:** QA concise/canonical answer guardrails and TRAKE tuple diversity/reserve policy;
- **OPTIONAL_RESEARCH:** symbolic solver, ASR, Negation/Comparison, Count/Relation tuning after data/typed authority exists.

## 11. Recommended next implementation frontier

| Priority | Area | R2 cases affected | Current component state | Why now | Dependencies | Expected scope | Risk | Plan tasks reused | New amendment? | Do not do |
|---|---|---|---|---|---|---|---|---|---:|---|
| P0 | Ranking/X3 depth diagnostics and objective | q1,q2,q4,q10,q11,q16,q18,q30 | X3 contest-only; exact proxy frames at 39/92/100 | largest observed class; videos often already found | frozen R2 proxy mappings, no GT overclaim | replay/metrics/ablation plan first | proxy overfit | T3.4-8,X3 | yes | tune weights without sealed evidence |
| P0 | Phase5 localization breadth | q3,q9,q12,q13,q17,q19,q20,q24,q26,q28,q29 plus buried cases | contest 5/3/1; T5.7 absent | one frame/clue and top-5 video cut directly limit rescue | ranking diagnostics, row budget contract | calibrated alternatives/target recall | latency and leakage | T5.1-7 | yes | promote current cut as-is |
| P0 | QA answer canonicalization/human guardrail | q19,q23,q30 | T8B absent, exact human text exported | low-cost direct submission loss | official format rules, human override | concise answer candidates/validation, abstain | destructive normalization | T8B.1-4 | yes | silently rewrite operator text |
| P1 | TRAKE sequence ranking/diversity | q8,q21 | legacy Cartesian/Hamming, T8A absent | top tuple useful but lower 99 proxy-noisy; hedge can starve | R2 tuple fixtures and real labels | bounded reranker/reserve policy | reduce useful recall if overpruned | T8A.1-4 | yes | assume all 99 are junk without GT |
| P1 | Video-miss rescue/fallback cardinality | q15,q22,q27 | Phase3 top50/Phase5 top5 + manual rescue | only 3/30 proxy video misses, but catastrophic | diagnostic separation from localization | query-specific wider rescue with budget | latency | T3.8,T5.1-2,X3 | yes | globally raise caps first |

Secondary P2: replan symbolic T7.5 from q27; integrate Count/Relation only after typed authority/detection provenance; assess ASR only against video-miss evidence. P3 research: Negation/Comparison/VLM/agentic feedback only with independent labeled need and finite budgets.

## 12. Blockers and uncertainties

- The fetched remote remains behind the local closeout lineage; the exact benchmark authority is the V3 manifest and engine HEAD recorded below, not branch-name freshness alone.
- The 14.8/15 submission is a proxy reference, not official ground truth or accuracy.
- 27/30 same-video and rank 39/92/100 are manual proxy observations; they support prioritization, not confirmed root cause.
- No real-corpus runtime smoke or X5 replay was run in this audit; large asset/cache loading was avoided. Test evidence cannot promote Phase5+.
- Formal human authorization for individual deadline deviations was not found in current code/artifacts and is marked UNKNOWN, not denied.
- Current TRAKE code caps fill enumeration at 400 for 100 output rows; the remote report's 1,080 historical product cannot be asserted as current behavior.
- External `D:/AIC_Authority_Archive` was not mutated and was not fully byte-compared for the master completion criterion.

## 13. Working-state verdict

The safe frontier is an amended, evidence-first R2 diagnostic/calibration phase—not the next numeric task in the old plan. Keep Search V2 default OFF, preserve existing promoted Phase3/4 contracts, first quantify where useful frame/video identities are lost, then gate Phase5/X3 changes and the low-cost QA/TRAKE submission fixes. Rebuild X5 and formal integration gates only after those decisions; do not use contest E2E success as Phase3+ completion.

## 14. R2 retrospective paired Phase5 closeout 28/28

The 2026-09-02 closeout supersedes the separate incomplete 27/28 report for current Phase5 policy interpretation. It closes the benchmark but does not formally promote Phase5 or change the production default.

```text
R2_EVALUATION_MODE=RETROSPECTIVE_SILVER_REFERENCE_PAIRED_BENCHMARK
R2_TOTAL_QUERY_COUNT=30
PHASE5_APPLICABLE_QUERY_COUNT=28
TRAKE_CONTROL_QUERY_IDS=q8,q21
NEUTRAL_CHECKPOINT_QUERY_COUNT=28
MISSING_APPLICABLE_QUERY_IDS=
Q30_ROOT_CAUSE_CLASS=A. STRUCTURER_OVER_SPLIT
Q30_RESOLUTION=GENERAL_QA_REPEATED_TRANSITION_RUN_COALESCING
GLOBAL_MAX_CLUES_CHANGED=false
CHECKPOINT_REUSE_SAFE=false
CHECKPOINT_REGENERATION_SCOPE=ALL_28
MAIN_PAIRED_BENCHMARK_VALID=true
WORKING_STATE=PHASE5_5X1_RETAINED_PENDING_HUMAN_REVIEW
PHASE5_RECOMMENDATION=KEEP_5X1
PRODUCTION_CONFIG_CHANGED=false
```

q30's three consecutive answer-bearing QA sentences beginning with the same `Sau đó` transition had been over-split into three independent required clues. Together with context and terminal question, that produced 5 required clues against the locked cap of 3. A narrow QA grammar rule now coalesces repeated identical transition runs while preserving raw SHA, full contiguous source span and every individual temporal-marker span. The locked cap remains 3; mixed-transition genuinely-over-cap input still fails closed; no q30/query-id/text/hash special case exists.

Because shared structurer code changed, all 28 KIS/QA neutral checkpoints were regenerated under one exact V3 manifest rather than mixing the prior 27 with q30. Both policies replayed byte-identically twice, with `max_refinement_videos=5` versus `10` as the only policy difference and no retrieval/model calls during replay.

Full result: candidate wins 2, baseline wins 17, ties 9, unresolved 0; reference-video hit 27/28 for both; Top1 1→2, Top5 4→4, Top20 5→4, Top50 7→7, Top100 13→13, same-shot 19→18, median delta 13→13 and P90 delta 422→560. 10x1 doubles within-video calls (200→400) and increases rows 49,774→97,528 without rescuing any previously missed reference video. The five references found in target positions 6–10 were already present in 5x1 outputs through legacy evidence.

Current validation passed: focused q30/shared-contract tests `260 passed`; paired replay tests `9 passed`; full AIC suite `2097 passed, 3 skipped`; Ruff check/format and `git diff --check` passed. Frontend was not touched. The authoritative closeout is `docs/Reports/Round2/AIC_SearchV2_Phase5_5x1_vs_10x1_R2_Closeout_28of28_2026-09-02.md`.

Next priority is a separately authorized Boundary/X3 diagnostic task because the correct video is already present for 27/28 queries while exact-frame/rank depth remains weak. Do not continue into X3, QA answer logic, TRAKE, symbolic handling, OCR/ASR authority, video rescue, Phase3 fusion or Phase4 settings from this closeout.

## 15. R2 Boundary / X3 causal diagnostic closeout

The separately authorized diagnostic has now completed over all 28 KIS/QA queries. It did not modify production ranking, Phase5 configuration, X3, Phase3/4, q30 structuring, QA/TRAKE logic, or the immutable V3 checkpoints.

```text
BOUNDARY_X3_DIAGNOSTIC_COMPLETE=true
BOUNDARY_DIAGNOSTIC_QUERY_COUNT=28
TRAKE_EXCLUDED_QUERY_IDS=q8,q21
CURRENT_PHASE5_POLICY=5x1
GLOBAL_10X1_REOPENED=false
CHECKPOINT_REUSE_STATUS=B0_MINIMAL_RAW_ARM_REPLAY;B1_B11_FULL_V3_REUSE;B12_CONTRACT_ALIAS
X3_STRONG_CAUSAL_COUNT=2
X3_PARTIAL_CAUSAL_COUNT=3
X3_NEUTRAL_COUNT=13
X3_IMPROVES_COUNT=1
X3_NOT_REACHED_COUNT=9
PHASE5_RETAIN1_LOSS_COUNT=13
WITHIN_VIDEO_EXACT_AT_DEPTH_1=1/14
WITHIN_VIDEO_EXACT_AT_DEPTH_3=4/14
WITHIN_VIDEO_EXACT_AT_DEPTH_5=4/14
WITHIN_VIDEO_SAME_SHOT_AT_DEPTH_1=3/14
WITHIN_VIDEO_SAME_SHOT_AT_DEPTH_3=5/14
WITHIN_VIDEO_SAME_SHOT_AT_DEPTH_5=6/14
PRODUCTION_RANKING_CHANGED=false
NEXT_ACCURACY_TASK=PHASE5_FRAME_DEPTH_CALIBRATION
```

The causal picture is mixed. First-major frequency is legacy fusion 9, retain-1 8, Phase5 target selection 6, Phase3 video aggregation 2, raw miss 1, X3 merge 1, and no-major-loss 1. X3 has two strong exact-frame regressions (`q4` 2→100, `q26` 8→96) plus three partial cases (`q1,q6,q20`), so X3 remains a real secondary frontier rather than the sole primary cause.

Among the 14 queries whose reference video reaches the current top-5 targets, retain-1 loses exact or authoritative same-shot evidence in 13. A depth-3 counterfactual preserves three additional exact references (`q4,q11,q28`) and two additional same-shot references (`q11,q28`); depth 5 adds same-shot preservation for `q2`. Therefore the one next engineering task is a separately gated `PHASE5_FRAME_DEPTH_CALIBRATION`, likely a controlled `5x1 vs 5x3` experiment. This diagnostic does not authorize running it, does not claim downstream improvement, and does not reopen 10x1.

Special cases: `q15` is a raw-arm video miss and does not reach X3; `q30` is correctly structured under the current fix but its reference video ranks 13 at Phase3 and 22 at Phase4, remains outside top-5 Phase5 targets, and is `X3_NOT_REACHED`. The authoritative report is `docs/Reports/Round2/AIC_SearchV2_R2_Boundary_X3_Diagnostics_2026-09-02.md`; the versioned ledger is `runs/r2-boundary-x3-diagnostics-official-v4/boundary_ledger.jsonl`.

## 16. R2 Phase5 frame-depth calibration 5x1 vs 5x3

The separately authorized downstream calibration is complete over all 28 KIS/QA queries. It reused the immutable V3 full ordered within-video evidence; both policy replays were byte-identical twice and made no retrieval/model calls. Production/default remains 5x1.

```text
PHASE5_FRAME_DEPTH_RESULT=KEEP_5X1
BASELINE_POLICY=5x1
CANDIDATE_POLICY=5x3
ONLY_POLICY_DIFFERENCE_MAX_FRAMES_PER_CLUE=true
CHECKPOINT_REUSE_SAFE=true
SAME_UPSTREAM_EVIDENCE=true
SAME_PHASE5_TARGET_VIDEOS=true
SAME_WITHIN_VIDEO_ORDER=true
BASELINE_REPLAY_BYTE_IDENTICAL=true
CANDIDATE_REPLAY_BYTE_IDENTICAL=true
CANDIDATE_WIN_COUNT=5
BASELINE_WIN_COUNT=18
TIE_COUNT=5
UNRESOLVED_COUNT=0
SEVERE_CANDIDATE_REGRESSIONS=1
PRODUCTION_CONFIG_CHANGED=false
PRODUCTION_MAX_FRAMES_PER_CLUE=1
NEXT_TASK=X3_AMENDMENT
NEXT_TASK_SUPPORTING_QUERY_IDS=q2,q4,q11,q28
```

K3 retained new exact evidence for `q4,q11,q28`, and all three exact identities survived rematch into final slots with localization contribution. The final effect was mixed: `q11` improved exact rank `25→8`, `q28` improved `3→1`, but `q4` moved only `100→95` despite entering X3 at localization rank 4 beside legacy rank 2. Aggregate Top5/20/50/100 stayed unchanged, same-shot fell `19→18`, P90 delta worsened `422→560`, and `q24` lost its prior same-shot result. Therefore K3 is not recommended for production or promotion review.

The one next task is an `X3_AMENDMENT` study that explains and corrects the q4 burial while preserving q11/q28 gains and preventing q24-class regressions. This Working State does not authorize that amendment, formal Phase5 promotion, or a production 5x3 config change. The authoritative report is `docs/Reports/Round2/AIC_SearchV2_Phase5_5x1_vs_5x3_FrameDepth_Calibration_2026-09-02.md`.

## 17. R2 X3 causal amendment + paired ablation

The separately authorized X3 study is complete over the exact current 5x1 inputs for all 28 KIS/QA queries. Phase A decomposed current X3 into raw source occurrences, identity dedup, RRF pre-diversity top100, authoritative shot diversity and final validation. It found that shot diversity—not RRF—is the dominant burial stage for all five prior strong/partial anchors: q4 `dedup 6 → RRF 4 → diversity 100`, q26 `13 → 13 → 96`, q1 `24 → 24 → 92`, q6 `51 → 51 → 95`, q20 `85 → 85 → 97`.

```text
X3_AMENDMENT_STUDY_COMPLETE=true
CURRENT_PHASE5_POLICY=5x1
PHASE5_REOPENED=false
X3_INPUT_REUSE_SAFE=true
SAME_UPSTREAM_EVIDENCE=true
SAME_X3_INPUT_OCCURRENCES=true
ADDITIONAL_RUNTIME_REQUIRED=NONE
A0_REPLAY_BYTE_IDENTICAL=true
A1_REPLAY_BYTE_IDENTICAL=true
A2_REPLAY_BYTE_IDENTICAL=true
A3_POLICY=NOT_JUSTIFIED_BY_PHASE_A
X3_RECOMMENDATION=RECOMMEND_X3_A2
PRODUCTION_X3_CHANGED=false
CURRENT_X3_DEFAULT_UNCHANGED=true
```

A1 protects unique candidates whose best source rank is ≤5; A2 uses ≤10. Both preserve protected-prefix membership/order and run current shot diversity over the unprotected tail, seeded with protected shots. They do not change final top100 membership, distinct-shot count, source evidence, fallback or production code path.

A2 rescues q4 exact `100→3` and q26 `96→13`. Across all 433 input occurrences with best-source rank ≤10, outside-Top20 count falls `18→0`, demotion ≥10 falls `22→2`, mean demotion falls `6.56→3.42`. Exact Top5/20/50 improves `4/5/7→5/6/9`; Top1/Top100 stays `1/13`; same-shot hit remains 19/28; median/P90 nearest delta remains 13/422; severe regressions are zero. q24 and q2 are unchanged, q28 improves `3→2`, while q11 moves slightly `25→26`. The same-shot median shifts `17→19`, so the recommendation is for human review only, not automatic promotion.

ONE next task is `INDEPENDENT_X3_AMENDMENT_PROMOTION_REVIEW` over the frozen policy/evidence. Do not enable A2, change defaults, reopen Phase5, or continue into Legacy Fusion, QA, TRAKE or video rescue from this study. The authoritative report is `docs/Reports/Round2/AIC_SearchV2_R2_X3_Causal_Amendment_Ablation_2026-09-02.md`.

## 18. X3 A2 independent promotion review (2026-09-03)

The separately authorized independent process promotion review has completed on frozen A2 and exact R2 Silver evidence. It used an isolated worktree pinned to `284f719`, preserved the dirty primary checkout, and made no production/default change.

```text
X3_A2_PROMOTION_REVIEW=PASS_RECOMMEND_PROMOTION
REVIEW_TYPE=INDEPENDENT_PROCESS_PROMOTION_REVIEW
EXTERNAL_INDEPENDENT_R2_SET_AVAILABLE=false
FROZEN_A2_INTEGRITY=true
A0_REVIEW_REPLAY_MATCHES_FROZEN_A0=true
A2_REVIEW_REPLAY_BYTE_IDENTICAL=true
A2_REVIEW_REPLAY_MATCHES_ORIGINAL_STUDY=true
Q4_REPRODUCED=100_TO_3
Q26_REPRODUCED=96_TO_13
A2_SEVERE_REGRESSIONS=0
FINAL_MEMBERSHIP_CHANGED=0
FINAL_DISTINCT_SHOTS_BASELINE=2566
FINAL_DISTINCT_SHOTS_A2=2566
FULL_AIC_TEST_RESULT=PASS_2120_PASSED_9_SKIPPED_415_SUBTESTS
PRODUCTION_X3_CHANGED=false
CURRENT_X3_DEFAULT_UNCHANGED=true
SEARCH_V2_DEFAULT_UNCHANGED=true
NEXT_TASK=EXPLICIT_HUMAN_APPROVED_A2_PRODUCTION_PROMOTION
```

A2 remains experimental/default-off. The review does not formally promote or wire it. The only authorized next frontier is a separate human-approved production-promotion task with a narrow allowlist and its own validation gate. Do not infer authority to change Phase5, Legacy Fusion, QA, TRAKE, video rescue, or Search V2 default. The authoritative review is `docs/Reports/Round2/AIC_SearchV2_X3_A2_Independent_Promotion_Review_2026-09-03.md`.

## 19. X3 A2 production promotion (2026-09-03)

The explicitly authorized narrow production promotion is complete on isolated branch `codex/x3-a2-production-promotion-20260903`, based on the exact reviewed final HEAD `263ad061`. Search V2 ON for KIS/QA now selects the frozen A2 policy at the existing X3 seam; Search V2 OFF/defaults, Phase5, Legacy Fusion, QA, TRAKE and rescue behavior remain unchanged.

```text
X3_A2_PRODUCTION_PROMOTED=true
X3_PRODUCTION_POLICY=BEST_SOURCE_PREFIX_PROTECTION_K10
X3_PRODUCTION_POLICY_ID=search-v2-x3-best-source-prefix-k10-v1
CURRENT_PHASE5_POLICY=5x1
SEARCH_V2_DEFAULT=false
A0_ROLLBACK_AVAILABLE=true
PRODUCTION_A2_REPLAY_MATCHES_REVIEWED_A2=true
Q4_REPRODUCED=100_TO_3
Q26_REPRODUCED=96_TO_13
A2_SEVERE_REGRESSIONS=0
FINAL_MEMBERSHIP_CHANGED=0
FULL_AIC_TEST_RESULT=PASS_2131_PASSED_9_SKIPPED_415_SUBTESTS
PUSHED=false
MERGED=false
```

Production replay matches reviewed A2 for all 28 canonical ranked outputs and recomputes the reviewed aggregate exactly: Top1/5/20/50/100 `1/5/6/9/13`, same-shot hit 19, median same-shot rank 19, median/P90 nearest delta `13/422`, zero severe regression, zero membership change and 2,566 distinct final shots. The real service/API code-path integration exposes the A2 policy ID and preserves the 100-slot operator contract; controlled invalid states still fall back to the exact legacy prefix.

Historical A0 remains explicit as `search-v2-x3-current-a0-v1`; rollback is a narrow production-policy constant change and is not exposed as an operator tuning control. The pre-existing primary `service.py` TRAKE-only edit was not included. Protected `runs/d1` files remain outside staging and unchanged.

This closes only the X3 A2 production-promotion frontier. It does not mark Search V2 or Phase3+ formally complete and grants no authority to enable the default or continue into Legacy Fusion, QA, TRAKE, video rescue, Phase5, X5 or another ranking policy. The authoritative promotion report is `docs/Reports/Round2/AIC_SearchV2_X3_A2_Production_Promotion_2026-09-03.md`.
