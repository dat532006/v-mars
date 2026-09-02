# AIC Search V2 — Current System Architecture (2026-09-02)

## 1. Snapshot và phạm vi authority

| Thuộc tính | Giá trị |
|---|---|
| Audit date | 2026-09-02, Asia/Bangkok |
| Branch | `phase2-plus` |
| Audited code HEAD | `66c716814d0765b75a8aac7c7e5a22326119e407` |
| `origin/phase2-plus` sau fetch | `5a9d982e5f4d70db032185af5f3a0dd78d14adb1` |
| Quan hệ tại lúc bắt đầu | local behind remote 1 commit (`0 1` theo `HEAD...origin/phase2-plus`) |
| Worktrees | 29; không worktree nào bị sửa/xóa/prune bởi audit |
| Protected tracked modifications | `runs/d1/manifest.jsonl`, `runs/d1/queries.jsonl`; giữ nguyên |
| Protected SHA-256 | manifest `886445018C24638E346A945E01F841D4761C601D859D8547223432EB0F8ADDD3`; queries `445C507AF5C5224432B99E3F58E4ABFA0E35793BDCBB86E69937579998217F4B` |

Tài liệu này dựng lại từ code/config/test tại audited HEAD. `CURRENT_SYSTEM_ARCHITECTURE.md` chỉ là historical snapshot và không phải authority hiện hành. Thứ tự nguồn dùng trong audit là code/config → test behavior → Git history → runtime artifact → frozen contracts → master plan → contest/handoff report → historical architecture.

## 2. Kết luận kiến trúc ở mức cao

Search V2 hiện là một nhánh **flag-gated, default OFF** chạy song song sau khi legacy retrieval đã tạo baseline. Khi bật cho KIS/QA, runtime thực hiện Phase 2B per-clue retrieval, Phase 3 aggregation, Phase 4 temporal, contest Phase 5 localization, X2 trung tính, rồi X3 trộn localization với legacy baseline thành đúng 100 slot và X4 phơi kết quả qua `search_v2_phase3`. Operator workspace tiêu thụ 100 slot X3 nếu record hợp lệ; nếu record thiếu/sai thì quay về `response.results` legacy.

Verifier framework, DetectionStore, Count và Relation có code và test nhưng **không được gọi bởi production orchestration**. Contest path gọi `apply_verifier_adjustments(localization, ())`, vì vậy không verifier nào có runtime effect. TRAKE đi qua nhánh legacy riêng và UI chủ động tắt Search V2 cho TRAKE. QA dùng cùng frame retrieval với KIS nhưng answer vẫn do người vận hành gõ/xác nhận; không có T8B answer extractor/canonicalizer.

```text
Operator ReviewScreen
  ├─ KIS/QA, Search V2 OFF
  │    [LEGACY] arms → RRF → cap → shot diversity → response.results
  │       → workspace machine slots → lock → human review/reorder/exclude
  │       → QA human answer/confirm → freeze → export/validate/ZIP
  │
  ├─ KIS/QA, Search V2 ON
  │    [LEGACY] same baseline, always runs first
  │    [IMPLEMENTED] Phase 2B plan/structure/intents/budget/per-clue retrieval
  │       → RetrievalBundleV1
  │    [IMPLEMENTED/PROMOTED] Phase 3 aggregation (50 videos, S2)
  │    [IMPLEMENTED/PROMOTED] Phase 4 temporal (beam 2, frames 2, neutral)
  │    [CONTEST AMENDMENT] Phase 5 (5 videos, 3 clues/video, 1 frame/clue)
  │    [NOT ACTIVE] verifier framework / Count / Relation / Negation / Comparison
  │    [CONTEST AMENDMENT] X2 receives empty verifier results, neutral weights
  │    [CONTEST AMENDMENT] X3 RRF(localization, legacy) → diversity → 100 slots
  │    [EXPERIMENTAL] X4 search_v2_phase3 API record
  │       → operator consumes final_slots if structurally valid
  │    [FALLBACK] any missing/malformed Phase3+ record → legacy response.results
  │
  └─ TRAKE
       [LEGACY] dedicated stage-1 video rank + temporal DP + Cartesian tuples
       [NOT ACTIVE] Search V2/T8A in UI and final tuple ordering
```

## 3. Exact KIS request edges

| Caller | Callee | File / function | Flag condition | Failure fallback | Reached ON | Reached OFF |
|---|---|---|---|---|---:|---:|
| `ReviewScreen` | workspace controller `search` | `frontend/src/aic/screens/ReviewScreen.tsx:470,524` | `useSearchV2 = searchV2 && query_type !== "trake"` | UI reports request failure | yes | yes |
| controller/API helper | workspace search endpoint | `frontend/src/aic/searchRequest.ts:15-23`; workspace API | payload `experimental_search_v2`, default `false` | HTTP error; no lock | yes | yes |
| workspace endpoint | `/api/aic/search` | `backend/api/aic_workspace_routes.py:877-1056`, `search_query` | copies request flag and exact semantic source | records failed/degraded state; no silent fabricated slot | yes | yes |
| `aic_search` | `AicSearchService.search` | `backend/api/aic_routes.py:372-408` | non-TRAKE | 422 for invalid request | yes | yes |
| service | legacy arms | `backend/aic/service.py:1522-1690`, `search` / `run_arm` | unconditional | failed arms recorded; surviving arms may fuse | yes | yes |
| service | legacy RRF baseline | `backend/aic/fusion.py:74`, `rrf_detailed` | after arm execution | degraded if insufficient arms | yes | yes |
| service | Phase 2B sidecar | `backend/aic/service.py:1387-1519`, `_search_v2_sidecar_outcome` | `enable_search_v2=true` | raw-authoritative/no bundle; warning | yes | no |
| sidecar | plan + execution | `query_plan.py`, `semantic_structurer.py`, `capability_intents.py`, `execution_budget.py`, `runtime.py` | exact semantic-source SHA and per-clue English authority available | fail closed; no guessed authority | yes | no |
| sidecar | `RetrievalBundleV1` | `backend/aic/service.py:1497`; `interfaces.py` | runtime result buildable | bundle absent, Phase3+ skipped | yes | no |
| service | contest Phase3+ | `backend/aic/service.py:1691-1725`; `localization.py:844-899` | bundle and resolver present | exception becomes warning; `search_v2_phase3=None` | yes | no |
| contest orchestrator | Phase 3 | `aggregate_retrieval_bundle` | unconditional inside contest cut | whole Phase3+ aborts | yes | no |
| contest orchestrator | Phase 4 | `build_temporal_bundle` | valid aggregation | empty/bounded status propagated | yes | no |
| contest orchestrator | Phase 5 | target selection → `search_within_video` → refinement → rematch → localization | valid source/temporal | named stop reasons or whole cut fallback | yes | no |
| contest orchestrator | X2 | `localization.py:699-774,881`, `apply_verifier_adjustments` | always, with `()` | identity/neutral output | yes, neutral | no |
| contest orchestrator | X3 | `localization.py:777-841`, `select_final_slots` | always after localization | exact legacy order if validation/100-slot invariant fails | yes | no |
| service/API | X4 record | `phase3_plus_record`; `AicSearchV2Phase3` response | successful contest cut | field absent | yes | no |
| API route | route-level shot diversity | `backend/api/aic_routes.py:422-443` | `AIC_DIVERSIFY` default enabled | raw RRF with warning | legacy `results` only | legacy `results` |
| workspace | machine slot selection | `backend/api/aic_workspace_routes.py:99-165`, `_operator_machine_results` | ON and valid 100 dense X3 slots | exact legacy `response.results` | X3 | legacy |
| workspace | lock/review | `lock_query`, `save_review`, `confirm_review` | successful search and explicit operator actions | fail closed on identity/provenance/revision | yes | yes |
| workspace | freeze/pack | `_answers_for`, `freeze_workspace`, `pack_workspace` | reviewed/confirmed/coverage gates | no ZIP/upload-ready on failed gate | yes | yes |

## 4. KIS OFF call graph

`experimental_search_v2=false` is the API and frontend payload default. `AicSearchService.search` executes configured legacy arms via `run_arm`, fuses `(video_id, frame_id)` identities with RRF, caps results, and `aic_routes.aic_search` optionally reapplies one-frame-per-shot diversity. `response.results` is then copied by `_operator_machine_results`. No QueryPlan, per-clue Search V2, Phase 3, Phase 4, Phase 5, verifier, X2, X3, or X4 record runs.

Current regression evidence includes `test_workspace_search_v2_off_keeps_the_exact_legacy_machine_ranking` and the current full AIC suite. Rollback is therefore the same flag set to false; no alternate deployment is required.

## 5. KIS Search V2 ON call graph

ON does not replace legacy retrieval; it first obtains the same legacy baseline. The sidecar then validates the exact semantic source, builds `QueryPlanEnvelope`, semantic structure, capability intents and execution budget, resolves frozen per-clue English, executes visual/OCR retrieval, and constructs `RetrievalBundleV1`.

The service invokes `run_phase3_plus_contest_cut`:

1. Phase 3 groups evidence by video/clue, normalizes by rank/RRF rather than raw score, produces clue contributions, fuses video score with promoted `normalized_soft_coverage`, sorts `(-score, video_id)`, and retains at most 50 videos.
2. Phase 4 projects event clues into ordered steps, uses `frame_idx` then `official_n` for time order, searches a beam of 2 with at most 2 frame candidates per step, and emits at most 100 hypotheses. Selected `order_weight=neutral` makes the order multiplier 1; order is represented and enforced in hypothesis construction, but order quality itself does not reweight ranking.
3. Phase 5 selects at most 5 distinct temporal videos and 3 clues/video. Each target calls the existing full-row `search_within_video` scorer, subject to a global 9,480-row budget, then retains one frame/clue. It rebuilds a refinement bundle, rematches Phase 3/4, and emits at most 15 localizations.
4. X2 is called with no verifier result and neutral weights. It cannot change order or score.
5. X3 RRF-fuses unique localization identities and the legacy baseline with `k=3`, applies shot diversity when the shot map is available, and requires exactly 100 unique slots with at least one legacy contribution. Any exception returns the first 100 legacy slots in exact order.
6. X4 serializes aggregation, temporal, refinement, rematch, adjusted localization, empty `verifier_results`, neutral weights, final slots, usage and stop reasons into `search_v2_phase3`.

Workspace acceptance additionally requires status complete/partial, exactly 100 dense ranks and unique valid identities. A malformed/missing record falls back to legacy, so the operator never receives a half-valid X3 list.

## 6. Ranking chain audit

| Stage | Input/output order and score | Tie break | Truncation / max | Can drop reference video? | Can bury reference frame? |
|---|---|---|---|---:|---:|
| Raw legacy arm | model similarity rows → ranked frame identities | scorer/corpus deterministic order | per-arm K/top and per-shot selection | yes | yes |
| Legacy RRF | arm ranks → sum `1/(k+rank)` | first encounter / deterministic identity order | response top, normally 100 | yes | yes |
| Route shot diversity | fused frames → first frame per shot, then fill | incoming order | 100 | no new video score, but fills can shift | yes |
| Per-clue Phase 2B | plan-routed visual/OCR results | locked interface order | execution budget | yes | yes |
| Phase 3 normalization | raw evidence → rank-normalized clue/channel score | stable source identity | evidence-bound | yes | yes |
| Phase 3 video aggregation | clue contributions → `normalized_soft_coverage` video rank | `video_id` | 50 videos | **yes**, outside top 50 | **yes**, only video-level ordering |
| Phase 4 temporal | per-video evidence → hypotheses | score then deterministic identities | beam 2/video, ≤100 total | yes through upstream cap | yes; neutral order weight adds no order preference |
| Phase 5 target selection | temporal rank → first hypothesis for ≤5 distinct videos | temporal order | 5 videos, 3 clues/video | **yes**, outside top 5 | **yes** |
| Within-video scoring | all official mapped rows for target/clue → arm2 rank | scorer row order | global 9,480 rows; retain 1 frame/clue | no, already scoped | **yes**, only top 1 survives |
| Rematch/localization | refinement evidence → new temporal/localization score | score/video/frame/id | ≤15 | no new video | yes |
| X2 | localization score × verifier factors | prior index | no deletion | no | no current effect because empty results |
| X3 | RRF(localization, legacy), `k=3` → diversity | RRF deterministic order | exactly 100 | yes | **yes**, proxy R2 exact frames appeared at ranks 39/92/100 |
| Operator | X3 or legacy → human reorder/exclude/inject | explicit human order | locked list, normally 100 | human can rescue/drop | human can promote/deprioritize |

## 7. Implemented phases and contracts

### Phase 2B

The locked sidecar remains separate from Phase3+: `search_v2` carries the Phase2B record and keeps `phase3_fusion_applied=false`; `search_v2_phase3` is a distinct response field. Exact source identity, per-clue English authority, bounded execution, OCR occurrence lineage and raw-authoritative fallbacks are enforced by interfaces/runtime tests.

### Phase 3

Promoted configuration at HEAD: `DEFAULT_MAX_VIDEOS=50`, `DEFAULT_FUSION_STRATEGY="normalized_soft_coverage"`. Phase 3 and its 25-query/X6 fixtures were formally promoted in Git lineage ending at `3f5d3175...`.

### Phase 4

Promoted configuration: `beam_width=2`, `max_frames_per_step=2`, `order_weight="neutral"`. Code and report lineage culminates in `0e55b2d6...` and merge `16728ce4...`. The neutral order choice is safe against hard filtering but is a post-R2 ranking weakness: the temporal layer is reachable while its order-quality multiplier is neutral.

### Phase 5

The implementation at `backend/aic/search_v2/localization.py` is a bounded contest cut, not formally promoted Phase 5. Constants are 5 refinement videos, 3 clues/video, 1 frame/clue and 9,480 rows scored. T5.7 calibration and T5.9 formal promotion artifacts are absent.

## 8. Verifier framework and X1/X2

`verifiers/framework.py` implements requests, intent selection, a bounded immutable context, verdict vocabulary, shared contract harness and deterministic collection. `detections.py` preserves instance score and normalized box. `count.py` and `relation.py` contain deterministic verifiers.

They are not production-integrated:

- no production caller invokes `prepare_bonus_verifier_requests` or `run_verifiers_with_usage`;
- no current compiled detection artifact is present at `data/aic_corpus/detections.jsonl`;
- current X1 count payload preserves literal operator/value text but does not invent typed number/concept semantics, so the compatibility test abstains;
- current X1 relation payload is empty because source authority lacks typed subject/object/relation, so it abstains;
- `negation.py` and `comparison.py` do not exist;
- contest X2 receives `()` and exposes `verifier_results=[]` plus weights 1.0.

Therefore Count/Relation are implemented but not integrated or runtime-effective. Negation/Comparison are absent and not runtime-effective.

## 9. Operator, snapshot, review and submission

The operator toggle is available for KIS/QA but `useSearchV2` explicitly excludes TRAKE. Workspace search stores immutable machine identities plus OCR provenance and search metadata. Lock verifies the complete server-produced rank list and provenance; review permits human reorder, exclusion, mapped manual injection and within-video rescue without mutating the machine record. Any relevant mutation invalidates review/QA confirmation.

`_answers_for` emits:

- KIS: `(video_id, frame_id)` for each exportable slot;
- QA: `(video_id, frame_id, query.answer)` for each exportable slot;
- TRAKE: `(video_id, tuple(frame_ids))`.

Freeze writes reviewed ranked CSV bytes, hashes them server-side and records a freeze. Pack rechecks the hash, current gates, manifest/coverage and official validators before an upload-ready ZIP. This path is fail-closed and human-review-aware.

## 10. QA actual path

QA uses the non-TRAKE search route, so its frame ranking can use Search V2/X3 when the flag is ON. OCR may contribute retrieval evidence inside Phase2B, but no answer extraction consumes it. `set_answer` accepts operator text (maximum length only), requires nonblank text, and binds confirmation to rank-1 video/frame/snapshot. Export preserves that exact answer for all exported QA frame candidates.

| Question | Current value |
|---|---|
| `T8B_EXISTS` | false |
| `T8B_IN_RUNTIME_PATH` | false |
| `ANSWER_AUTOMATIC` | false |
| `ANSWER_HUMAN_TYPED` | true |
| `OCR_USED` | true for retrieval when authorized; false as automatic answer source |
| `ANSWER_CANONICALIZATION_EXISTS` | false on runtime/export path |
| `MULTI_CANDIDATE_QA_FALLBACK_EXISTS` | frame rows can be multiple, but no multiple answer hypotheses/canonical answers |

There is no unit stripping, address shortening, range-to-single-value canonicalization, entity disambiguation or official answer matcher on the production path. This maps directly to proxy q19/q23/q30 answer loss, while q30 may also contain retrieval/localization error.

## 11. TRAKE actual path

`aic_search` branches to `_trake_search` before `AicSearchService.search`. The service delegates to `scripts/aic_trake.run_trake_query`: encode all events, score corpus rows, rank up to 50 candidate videos, run strict temporal DP, select normally two videos, create per-event windows and call `build_trake_answers`.

`depth_plan` starts from bounded products (N=3: 100; N=4: 81; N=5: 72; N=6: 96). `generate_index_tuples` enumerates the Cartesian product ordered by Hamming distance by default (or optional expected gain). `build_trake_answers` keeps strictly increasing frame-time tuples, deduplicates frame tuples and fills toward 100 by growing candidate depths, but stops growth above product cap `4 × max_total`. The output is truncated to 100. Default `min_slots_per_video=0` allows the first chosen video to consume every remaining slot; tests explicitly document hedge starvation under dense candidates.

The current UI sets Search V2 false for TRAKE. Even if an API client sets it true, `_trake_search` only attaches a Phase2B sidecar record and does not run Phase3/4/5/X2/X3 or alter tuple answers. T8A files do not exist.

| Question | Current value |
|---|---|
| `T8A_EXISTS` | false |
| `T8A_IN_RUNTIME_PATH` | false |
| `TRAKE_USES_PHASE5_LOCALIZATIONS` | false |
| `TRAKE_TUPLE_GENERATION_POLICY` | Cartesian candidate-index product; strict monotonic filter; dedup; Hamming default; bounded fill |
| `TRAKE_MAX_OUTPUT_ROWS` | 100 |
| `CARTESIAN_PRODUCT_USED` | true |
| `TOP_K_SEQUENCE_POLICY` | rank tuple changes by Hamming distance, then deterministic index ordering; optional expected gain not default |

The proxy observation that q8/q21 top tuples were near useful but the remaining 99 were noisy is consistent with this generator and zero-reserve policy. It is not enough to prove every lower tuple is junk; that needs official GT. The remote postmortem's historical 1,080-combination observation must not be treated as current code behavior because current code caps fill enumeration at 400 for a 100-row budget.

## 12. OCR and warmup

Search V2 Phase2B can route OCR evidence with exact occurrence lineage and per-request cache. Commit `ba055bc5...` added standard-startup OCR prewarm; the current app invokes warmup for the standard AIC startup path. This improves first-query readiness but does not create a QA answer solver. OCR failure/degraded status is surfaced rather than converted into invented evidence.

## 13. Runtime data dependencies and flags

Major dependencies are official mapped corpus rows/features, encoder/model assets for configured arms, BTC query source, exact semantic-source SHA, frozen per-clue English authority, optional OCR index/workers, media/shot map, and workspace/freeze artifacts. Detection source/index is only used by tests/manual verifier construction, not the current production path.

| Flag/config | Default/effect | Rollback/fallback |
|---|---|---|
| `experimental_search_v2` | false | OFF is legacy behavior |
| UI `searchV2` | operator-controlled, suppressed for TRAKE | uncheck toggle |
| `AIC_DIVERSIFY` | enabled unless explicitly disabled | raw fused RRF with warning if map unavailable |
| Phase 3 | fixed promoted 50/S2 | whole Phase3+ can fall back to legacy |
| Phase 4 | fixed promoted 2/2/neutral | bounded empty/partial or whole fallback |
| Phase 5 | contest 5/3/1/9480 | stop reasons; X3 baseline fallback |
| verifier weights | neutral 1.0 with empty results | identity |

## 14. Implemented vs integrated vs promoted summary

| Subsystem | Implemented | In runtime | Contest used | Formally promoted | Default ON | Flag gated | Rollback |
|---|---:|---:|---:|---:|---:|---:|---:|
| Legacy retrieval/RRF | yes | yes | yes | historical production | yes | no | n/a |
| Phase2B Search V2 runtime | yes | yes for KIS/QA ON | yes | previously promoted/locked | no | yes | flag OFF |
| Phase3 aggregation | yes | yes ON | yes | yes | no | yes | legacy fallback |
| Phase4 temporal | yes | yes ON | yes | yes | no | yes | legacy fallback |
| Phase5 localization | yes | yes ON | yes | no | no | yes | legacy fallback |
| TVF/X1 | yes/partial | no | no | no | no | implicit absent call | unchanged localization |
| Count/Relation | yes | no | compatibility test only | no | no | no production call | neutral |
| Negation/Comparison | no | no | no | no | no | n/a | neutral |
| X2 | yes | yes ON | yes, empty/neutral | no | no | Search V2 | identity |
| X3 | yes | yes ON | yes | no | no | Search V2 | exact legacy order |
| X4 | yes | yes ON | yes | no | no | Search V2 | field absent |
| Operator X3 consumption | yes | yes | yes | no separate formal gate | no | Search V2 | legacy results |
| OCR Search V2 | yes | conditional | yes | Phase2B authority | no | routed/budgeted | degraded/fail closed |
| TRAKE | legacy yes; T8A no | legacy only | yes legacy | T8A no | yes legacy | UI excludes V2 | legacy |
| QA | human path yes; T8B no | human only | yes human | T8B no | yes human | frame V2 optional | human path |
| X5 replay | no | no | no | no | no | n/a | n/a |

## 15. Current failure/fallback behavior

Search V2 failures are contained: invalid source identity or absent per-clue authority produces raw-authoritative/no Phase3+; exceptions in contest Phase3+ omit X4 and leave legacy results; X3 validation failure returns the exact legacy baseline; operator ingest rejects malformed X3 and uses legacy; lock/freeze/pack fail closed. These fallbacks preserve operability but can make Search V2 silently ineffective from a score perspective unless the warning/metadata is inspected.

Known post-R2 weaknesses are: exact useful frames can remain deep after X3; Phase3 top-50 and Phase5 top-5 caps can drop useful videos; one retained frame/clue provides almost no within-video alternative diversity; neutral temporal order and neutral verifier adjustment leave ranking signals unused; Count/Relation have no production data/typed payload; QA has no answer solver/canonicalizer; TRAKE still expands Cartesian tuples with no T8A reranker; symbolic sequence has no solver; video-miss rescue remains manual.

## 16. Test and runtime evidence (current audit)

Commands/results on audited code:

- Resolved Windows invocation of `.venv/Scripts/python.exe -m pytest <all tests/test_aic_*.py> tests/test_submission_path_guard.py -q`: **2073 passed, 3 skipped, 409 subtests passed**, exit 0, 285.31 s. The literal wildcard form in the brief first returned `file or directory not found` because Python/pytest did not receive an expanded Windows glob; no tests ran in that first invocation.
- `python -m ruff check backend/ scripts/ pipelines/ tests/`: PASS.
- `python -m ruff format --check backend/ scripts/ pipelines/ tests/`: PASS, 291 files already formatted.
- frontend `npm test`: PASS, 172/172.
- frontend `npm run lint`: PASS.
- frontend `npm run build`: PASS; non-fatal CommonJS and large-chunk warnings.
- `git diff --check`: PASS.

Coverage is strong for deterministic contracts and simulated integration. It is not equivalent to current real-corpus end-to-end promotion evidence: no optional live runtime smoke was run because it would load large mutable caches/assets, and X5 does not exist. Phase5 tests use controlled/fake service data; verifier tests are synthetic or compatibility-only; QA tests assert human state/export, not answer correctness; TRAKE tests assert generator properties, not official R2 GT quality.

## 17. Architecture verdict

The actual system is neither “at Phase 5” nor “Phase3+ complete.” It is a legacy production retrieval system with a default-OFF Search V2 branch: Phase 2B plus formally promoted Phase 3/4, followed by an unpromoted contest Phase5/X2/X3/X4 cut. Operator consumption, OCR prewarm and safe submission controls are present. Specialized verifiers and task solvers remain outside production, and the all-phase X5/gate closure is absent.
