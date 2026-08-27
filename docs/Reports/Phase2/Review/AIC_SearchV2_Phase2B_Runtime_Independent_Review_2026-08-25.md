# AIC Search V2 — Phase 2B Runtime Independent Review

Ngày review: `2026-08-25`

## Kết luận

Independent implementation review **FAIL** tại exact implementation HEAD
`f5a5f061fd8cbf0f633646ba87dcd6bbaff011de`.

Code/test/frozen-authority lineage hợp lệ; OFF path, raw baseline một lần,
41/41 English bindings, visual evidence atomicity, Phase 2A caps, q16, ASR
zero-call, candidate/evidence union, API sidecar và full backend regression đều
được xác minh. Tuy nhiên ba P1 còn mở:

1. timeout trả control nhưng worker native tiếp tục và có thể tích lũy không giới hạn;
2. shared pinned VinAI fallback không dùng lock dù `VinaiTranslator` khai báo không thread-safe;
3. q17 có `ocr_b` được Phase 2A authorize nhưng bị legacy regex gate veto im lặng,
   không gọi `OcrIndex.search`, vẫn account một OCR call và trả `complete`.

Vì `P1_COUNT=3`, không được chạy semantic replay/performance promotion, không
được bật Search V2 mặc định và không được triển khai Phase 3. Trạng thái đúng là
`INDEPENDENT_REVIEW_FAILED_REMEDIATION_REQUIRED`.

```text
REVIEW_BASE_SHA=f5a5f061fd8cbf0f633646ba87dcd6bbaff011de
IMPLEMENTATION_INDEPENDENTLY_VERIFIED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=3
P2_COUNT=1
```

## 1. Exact review base, worktree và lineage

```text
REVIEW_WORKTREE=C:/Users/Admin/Code/AI Challenge-search-v2-phase2b-independent-review
REVIEW_BRANCH=codex/search-v2-phase2b-independent-review
HEAD_AT_START=f5a5f061fd8cbf0f633646ba87dcd6bbaff011de
STATUS_AT_START=CLEAN
UPSTREAM=NONE
HEAD_AT_START_EXACT=true
```

Direct-parent verification:

```text
096f7fa45db919e9c4953ae30c1758c5c7bb0339
-> 912fe41fcbb15559b45ac8e29e5fe8178e47e125
-> 6cc3b74c1251c4c90dc0d3b771ac7bc6b92c4846
-> f5a5f061fd8cbf0f633646ba87dcd6bbaff011de

IMPLEMENTATION_LINEAGE_VALID=true
```

Không reset, rebase, merge, stash, clean, amend, push hoặc ghi vào primary.

## 2. Complete implementation diff inventory

Exact diff: `096f7fa45db919e9c4953ae30c1758c5c7bb0339..f5a5f061fd8cbf0f633646ba87dcd6bbaff011de`.

| Path | Commit introduced | Type | Role | Review risk |
|---|---|---|---|---|
| `backend/aic/search_v2/__init__.py` | `6cc3b74c` | MODIFIED | Đổi package description sang explicit opt-in runtime | LOW |
| `backend/aic/search_v2/english_authority.py` | `912fe41f` | NEW | Exact-byte authority loader, resolver, pinned fallback | HIGH |
| `backend/aic/search_v2/runtime.py` | `6cc3b74c` | NEW | Phase 2B executor, caps, deadline, candidates/evidence | HIGH |
| `backend/aic/service.py` | `6cc3b74c` | MODIFIED | Legacy seam, visual/OCR adapters, shared resolver, sidecar | HIGH |
| `backend/aic/translate.py` | `912fe41f` | MODIFIED | Cho phép exact local model source | HIGH |
| `backend/api/aic_models.py` | `6cc3b74c` | MODIFIED | Opt-in request flag và optional response sidecar | MEDIUM |
| `backend/api/aic_routes.py` | `6cc3b74c` | MODIFIED | Route flag sang service và serialize sidecar | MEDIUM |
| `docs/Plans/AIC_SearchV2_Working_State.md` | `f5a5f061` | MODIFIED | Self-validation handoff | LOW |
| `docs/Reports/AIC_SearchV2_Phase2B_Runtime_Implementation_2026-08-25.md` | `f5a5f061` | NEW | Implementation self-report | LOW |
| `tests/test_aic_search_v2_english_authority.py` | `912fe41f` | NEW | Authority/resolver tests | MEDIUM |
| `tests/test_aic_search_v2_runtime.py` | `6cc3b74c` | NEW | Runtime/caps/atomicity tests | MEDIUM |
| `tests/test_aic_service_api.py` | `6cc3b74c` | MODIFIED | OFF/ON/API/OCR adapter tests | MEDIUM |

Không có thay đổi trong frozen authority, corpus/index artifacts, `data/`,
`runs/`, frontend, `.gitattributes`, Machine LOCK, submission pack/freeze code,
production arm definitions hoặc legacy RRF/ranking.

## 3. Frozen authority integrity proof

Mọi authority commit dưới đây là ancestor của review HEAD. Không path frozen nào
nằm trong exact implementation diff.

| Authority | Exact evidence | Independent result |
|---|---|---|
| Per-Clue English Human Lock | lock `096f7fa...`; freeze digest `1d479b...`; fixture `a97708...`; manifest `b7e844...` | 4 exact artifacts, Git blob/bytes/SHA/canonical validation PASS |
| Current-year English | 41 bindings | 19 approved model bindings, 22 exact overrides, 0 reject/missing/duplicate |
| q16 | lock `66cb623d...`; artifact SHA-256 `eb3b328e...`; canonical digest `8f16bd...` | `n_events=3`, required frame IDs `3`, 3 semantic clues |
| Phase 2A | lock `0847e57c...`; profile `P2A-PROFILE-SAFE-CANDIDATE-V1`; digest `035b691e...` | exact profile/caps PASS |
| Phase 0B | lock `c7a8838f...`; reviewed manifest SHA-256 `27042736...` | exact Git-object bytes PASS; not rerun as promotion authority |

Phase 2A exact caps independently loaded from code/authority:

```text
max_clues=3
visual top_k=100/100/100
ocr_b top_k=300
max_total_retrieval_calls=12
max_total_returned_rows=1800
max_unique_candidates=1800
max_evidence_records=1800
max_evidence_bytes=4194304
max_videos_for_refinement=5
max_clues_per_video=3
max_rows_scored=9480
per_channel_timeout_ms=10000
total_deadline_ms=120000
```

```text
PER_CLUE_ENGLISH_LOCK_EXACT=true
Q16_AUTHORITY_EXACT=true
PHASE2A_AUTHORITY_EXACT=true
ALL_FROZEN_AUTHORITIES_UNCHANGED=true
MACHINE_LOCK_CHANGED=false
```

## 4. Reconstructed runtime control flow

KIS/Q&A exact flow:

```text
backend.api.aic_routes.aic_search
-> backend.aic.service.AicSearchService.search
-> legacy translation/OCR opt-in resolution
-> AicSearchService.run_arm for configured legacy arms
-> rrf_detailed -> cap_fused_per_video
-> if enable_search_v2=false: return legacy SearchOutcome
-> if enable_search_v2=true: AicSearchService.search_v2_sidecar
-> build_search_v2_pipeline
   -> build_query_plan_envelope_v1 (Phase 1A)
   -> structure_query_plan_v1 (Phase 1B)
   -> detect_capability_intents_v1 (Phase 1C)
   -> locked_execution_budget_profile_v1 + plan_execution_v1 (Phase 2A)
-> load/cache exact English authority and resolver
-> execute_search_v2_runtime
   -> validate_execution_plan_envelope_v1 before fanout
   -> resolve every required visual binding before first call
   -> arm1(authoritative EN), arm2(authoritative EN), arm3(exact VI)
   -> clue-atomic evidence commit
   -> authorized OCR-B adapter; ASR remains requested_unavailable
   -> union canonical candidates and one-to-many evidence
-> optional `search_v2` response sidecar
```

TRAKE route calls `trake_search` once, then an opt-in sidecar. Phase 2B does not
replace or submit sidecar candidates.

## 5. Search V2 flag, OFF path and API compatibility

`AicSearchRequest.experimental_search_v2` defaults to `false`; missing and
explicit false both bypass `search_v2_sidecar`. The exact legacy arm inputs,
translation behavior, RRF/fused order and result rows are unchanged. The API
adds the backward-compatible nullable `search_v2` field; OFF responses serialize
it as `null` but execute no Search V2 code.

```text
SEARCH_V2_FLAG_DEFAULT=false
SEARCH_V2_OFF_PATH_EXECUTION=false
OFF_PATH_BEHAVIOR_EQUIVALENT=true
RESPONSE_SIDECAR_COMPATIBILITY=PASS
PRODUCTION_ORDER_REPLACED_BY_SEARCHV2=false
PRODUCTION_DEFAULTS_CHANGED=false
LEGACY_RANKING_CHANGED=false
```

## 6. Raw baseline exactly once

Static tracing found one legacy search/fusion path per KIS/Q&A request and one
`trake_search` path per TRAKE request. `runtime.py` never calls `search`,
`run_arm` as a baseline, retries, recurses or starts a rescue baseline. The
sidecar executes only after the legacy result exists. Authority failure,
binding failure, OCR, ASR unavailable and timeout preserve that result.

The sidecar's count is asserted to equal one, but it is a supplied invariant,
not an independent runtime counter. Static call-graph inspection and ON/OFF API
tests provide the independent proof.

```text
RAW_BASELINE_STATIC_INVOCATION_PATH_COUNT=1
RAW_BASELINE_INVOCATION_COUNT_REVIEW=PASS
```

## 7. English authority resolver

The loader validates exact byte count/SHA-256 for lock, freeze, fixture and
manifest. If Windows materializes CRLF, it accepts only the pinned `HEAD:path`
Git blob identity and exact blob bytes; it never normalizes arbitrary bytes.
Duplicate JSON keys, duplicate binding keys, bad schema/digest/source identity,
tampered `query_en`, tampered override and wrong Git binding fail closed.

Frozen lookup occurs before fallback; no legacy full-query English cache, fuzzy
lookup, text similarity or query-id-only lookup exists. All 41 current-year
bindings resolved with zero fallback calls.

The fallback model/revision/snapshot/package/config is exact and local-only, but
the runtime wrapper is not concurrency-safe; see `P2B-IR-P1-002`.

```text
CURRENT_YEAR_BINDING_REVIEW=41/41 PASS
CURRENT_YEAR_MODEL_APPROVED_COUNT=19
CURRENT_YEAR_EXACT_OVERRIDE_COUNT=22
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
FULL_QUERY_ENGLISH_REUSED_PER_CLUE=false
FUTURE_PINNED_TRANSLATOR_FALLBACK_VALID=false
```

## 8. Visual arm contract and atomicity

Static and dynamic probes confirmed:

```text
arm1=authoritative_en
arm2=authoritative_en
arm3=exact_vi
1 clue=3 calls
2 clues=6 calls
3 clues=9 calls
```

All required bindings resolve before the first supplemental call. Required
binding failure therefore causes exactly zero supplemental visual calls;
optional binding failure omits all three arms for that clue.

Runtime failures are physically sequential: failure at arm1/arm2/arm3 produced
physical call sequences `1/2/3`. In every case, candidates/evidence for the clue
were `0`, and a required failure returned `raw_only`. The locked contract
requires full planned arm sets and atomic evidence, plus zero envelope calls for
required **binding** failure; it does not promise rollback of a native call that
already completed before a later runtime failure. Therefore visual atomicity
passes with this explicit physical-call limitation.

```text
VISUAL_ARM_INPUT_REVIEW=PASS
VISUAL_ATOMICITY_STATIC_REVIEW=PASS
VISUAL_ATOMICITY_DYNAMIC_REVIEW=PASS
REQUIRED_BINDING_FAILURE_REVIEW=PASS
OPTIONAL_BINDING_FAILURE_REVIEW=PASS
```

## 9. Phase 2A cap and usage enforcement

The exact plan is revalidated before fanout. Work loops are driven only by
validated work items; visual order and top-K are exact, OCR top-K reaches
`OcrSearchConfig(top_k=300)`, and no dynamic top-K/arm subset exists. Result
validation rejects a channel returning more than its planned top-K. Total rows,
unique candidates, evidence records and canonical evidence bytes are checked
before sidecar return. Phase 2A property/adversarial tests passed in the
exact-LF run.

Evidence-byte/refinement caps were downstream-only in Phase 2A planning; Phase
2B additionally enforces the 4 MiB serialized candidate/evidence cap. No Phase 3
refinement is executed.

```text
PHASE2A_CAP_STATIC_REVIEW=PASS
PHASE2A_CAP_PROPERTY_REVIEW=PASS
TOP_K_PLAN_BINDING_REVIEW=PASS
CANONICAL_CANDIDATE_MODEL_REVIEW=PASS
ONE_TO_MANY_EVIDENCE_PRESERVED=true
EARLY_MODALITY_INTERSECTION_USED=false
```

## 10. OCR-B review

The adapter reuses the sealed T3.2 `is_text_bearing_query`, `ocr_query_text`,
`OcrIndex.search` and `OcrSourceOccurrence` model. It does not globally enable
OCR or call `merge_ocr_candidates`, because the sidecar is representation-only
and must not modify ranking. Source identities `(video_id,n)` remain separate
evidence records after final candidate union by `(video_id,frame_idx)`.

`top_k=300` reaches `OcrIndex.search`; raw BM25 source occurrences are bounded
before final-frame aggregation. q12 has no authorized OCR item and executes zero
OCR calls.

Current-year q17 exposes a contract defect:

```text
QUERY=query-p1-17-qa
CLUE=sem-001
PHASE2A_OCR_B_STATE=authorized
PHASE2A_OCR_B_TOP_K=300
LEGACY_TEXT_BEARING_GATE=false
NATIVE_OCR_INDEX_CALLS=0
SIDECAR_ACCOUNTED_OCR_CALLS=1
SIDECAR_OCR_UNAVAILABLE=0
SIDECAR_STATUS=complete
SIDECAR_STOP_REASONS=[]
```

This is `P2B-IR-P1-003`.

```text
OCR_B_REUSES_T3_2=true
OCR_ONE_TO_MANY_PRESERVED=true
OCR_PLAN_TOP_K_REVIEW=PASS
Q12_UNAUTHORIZED_OCR_CALL_COUNT=0
```

## 11. ASR, non-retrieval intents and Phase 3 boundary

No ASR runtime/model/index/service call was added. `requested_unavailable`
retains zero calls/rows/evidence and an explicit stop reason. `multi_shot`,
`temporal`, `count`, `relation`, `comparison`, `negation`, `qa`, `trake` and
`symbolic` do not create channels. Candidate representation is a union only;
there is no video fusion, temporal scoring, within-video localization, TRAKE
solver change or specialized verifier ranking.

```text
ASR_RUNTIME_IMPLEMENTED=false
ASR_RUNTIME_CALL_COUNT=0
NON_RETRIEVAL_INTENTS_CREATE_RUNTIME_CHANNELS=false
PHASE3_FUSION_IMPLEMENTED=false
```

## 12. Timeout, cancellation and concurrency

`_invoke_channel` creates a new `ThreadPoolExecutor(max_workers=1)` for every
adapter invocation. On timeout it calls `future.cancel()` and
`shutdown(wait=False)`. Cancellation cannot stop an already-running native
function. The caller-visible per-channel timeout and remaining total deadline
are bounded; late results are not read and cannot mutate the already-returned
response.

Independent stress probe used a slow synchronous runner and the same shared-lock
shape as encoder access:

```text
timed_out_calls=8
workers_after_timeouts=8
subsequent_request_timed_out=true
workers_after_subsequent_request=9
completed_before_release=0
completed_after_release=9
workers_after_release=0
mock_rss_delta_after_8_workers=315392 bytes
```

Thus repeated timeouts accumulate live workers and deferred work outside the
Phase 2A call/deadline resource envelope. Actual adapters can also mutate the
service's lazy corpus/model/cache state after timeout. This does not directly
mutate a returned response, but can exhaust threads, retain native memory and
delay later requests. The self-reported P2 is upgraded to P1.

Separately, `AicSearchService` caches one shared `PerClueEnglishResolver` and
`PinnedLocalVinaiFallback`. The fallback lazily constructs and invokes
`VinaiTranslator` without `_nmt_lock` or another lock. `VinaiTranslator` itself
states it is not thread-safe, and the legacy translation path correctly uses
`_nmt_lock`. Concurrent unseen clues can therefore race model initialization or
generation and can duplicate a large model load. This is a second P1 root cause.

```text
TOTAL_DEADLINE_CONTROL_FLOW_BOUNDED=true
CAN_NATIVE_RETRIEVAL_CONTINUE_AFTER_CALLER_TIMEOUT=true
CAN_LATE_RESULT_MUTATE_RESPONSE=false
CAN_LATE_RESULT_MUTATE_SHARED_STATE=true
CAN_REPEATED_TIMEOUTS_ACCUMULATE_WORKERS=true
CAN_REPEATED_TIMEOUTS_EXCEED_PLANNED_RESOURCE_USE=true
THREAD_POOL_EXHAUSTION_RISK=HIGH
RSS_GROWTH_RISK=HIGH
CANCELLATION_LIMITATION_REVIEW_SEVERITY=P1
```

## 13. q16, Machine LOCK và production safety

Independent Git-object/runtime replay confirmed q16 authority SHA-256
`eb3b328e...`, canonical digest `8f16bd...`, `n_events=3`, three Phase 1B semantic
clues, three per-clue English bindings, nine planned visual calls, zero OCR and
three required submission frame IDs. Historical `4` remains superseded.

No Machine LOCK, freeze/pack/final-validator, submission candidate identity,
TRAKE width, production config/default, frontend or legacy ranking path changed.
Sidecar candidates are not submitted.

```text
Q16_REGRESSION=PASS
MACHINE_LOCK_CHANGED=false
PRODUCTION_DEFAULTS_CHANGED=false
LEGACY_RANKING_CHANGED=false
FRONTEND_CHANGED=false
FRONTEND_TESTS=NOT_REQUIRED
```

## 14. Independent tests and checks

All runs used a fresh process with pytest cache disabled. A normal Windows
review worktree produced exactly the known three CRLF hash failures:

```text
359 passed, 3 failed, 2 skipped
FAILURES=Phase1B fixture hash; Phase1C fixture hash; Phase2A fixture LF bytes
```

A detached checkout of the same HEAD created with `core.autocrlf=false` matched
all three frozen fixture SHA-256 values and passed the same targeted matrix:

```powershell
python -m pytest -p no:cacheprovider -q `
  tests/test_aic_search_v2_query_plan.py `
  tests/test_aic_search_v2_semantic_structurer.py `
  tests/test_aic_search_v2_capability_intents.py `
  tests/test_aic_search_v2_execution_budget.py `
  tests/test_aic_search_v2_english_authority.py `
  tests/test_aic_search_v2_runtime.py `
  tests/test_aic_service_api.py::test_search_v2_absent_and_false_are_the_exact_legacy_off_path `
  tests/test_aic_service_api.py::test_search_v2_flag_on_keeps_legacy_results_and_adds_bounded_sidecar `
  tests/test_aic_service_api.py::test_search_v2_ocr_adapter_reuses_t3_2_and_preserves_source_occurrences `
  tests/test_aic_service_api.py::test_search_v2_authority_load_failure_keeps_raw_baseline_and_makes_zero_calls `
  tests/test_aic_make_manifest.py tests/test_aic_validate_manifest.py

362 passed, 2 skipped in 21.40s
```

Full backend exact-LF result:

```powershell
python -m pytest -p no:cacheprovider -q

1731 passed, 7 skipped, 407 subtests passed, 1 warning in 154.57s
warning=pipelines/run_asr.py: faster-whisper is not installed
```

Static checks:

```powershell
python -m ruff check backend scripts pipelines tests
# All checks passed!

python -m ruff format --check backend scripts pipelines tests
# 266 files already formatted

git diff --check 096f7fa45db919e9c4953ae30c1758c5c7bb0339 f5a5f061fd8cbf0f633646ba87dcd6bbaff011de
# PASS
```

```text
TARGETED_REVIEW_TESTS=PASS
TARGETED_REVIEW_TEST_COUNT=362 passed;2 skipped
FULL_BACKEND_TESTS=PASS
BACKEND_TEST_COUNT=1731 passed;7 skipped;407 subtests passed
LINT=PASS
FORMAT_CHECK=PASS
DIFF_CHECK=PASS
```

Passing tests do not override the three independently reproduced/static P1s.

## 15. Primary-worktree safety

Canonical `PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2` scan at review start:

```text
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_SCAN_RACY_FILE_COUNT_BEFORE=0
PRIMARY_RECORD_COUNT_BEFORE=9216
PRIMARY_WORKTREE_CONTENT_WRITE_PERFORMED_BY_REVIEW=false
```

End scan after all report/Working State writes:

```text
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_SCAN_RACY_FILE_COUNT_AFTER=0
PRIMARY_RECORD_COUNT_AFTER=9216
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_WORKTREE_CONTENT_WRITE_PERFORMED_BY_REVIEW=false
```

The review never used the primary checkout as a test/review worktree.

## 16. Findings

| ID | Severity | Path / symbol | Contract violated | Exact evidence | Impact | Required remediation |
|---|---|---|---|---|---|---|
| `P2B-IR-P1-001` | P1 | `backend/aic/search_v2/runtime.py::_invoke_channel`; `backend/aic/service.py::_search_v2_visual_channel` | Bounded worker/deadline/resource envelope | 8 timeouts left 8 workers; ninth request also timed out; 9 late completions | Unbounded thread/deferred-native-work accumulation, later-request starvation, RSS risk | Use a bounded shared executor/admission control and a cancellation/abandonment design that prevents post-timeout backlog from exceeding the plan; add repeated-timeout stress tests |
| `P2B-IR-P1-002` | P1 | `backend/aic/search_v2/english_authority.py::PinnedLocalVinaiFallback.__call__`; `backend/aic/service.py::search_v2_sidecar`; `backend/aic/translate.py::VinaiTranslator` | Deterministic, reliable pinned fallback under concurrent requests | Shared fallback has no lock; legacy path uses `_nmt_lock`; class explicitly says not thread-safe | Concurrent model initialization/generation race, duplicate large model load, failure/nondeterminism risk | Serialize initialization/inference with a dedicated lock or a proven-safe bounded worker; add concurrent fallback tests |
| `P2B-IR-P1-003` | P1 | `backend/aic/service.py::_search_v2_ocr_channel`; `backend/aic/search_v2/runtime.py::execute_search_v2_runtime` | Runtime must consume validated Phase 2A plan and report actual usage | q17 sem-001 has authorized OCR-B/top-K 300; legacy gate false; native calls 0; usage says 1; status complete; no reason | Silent loss of authorized OCR recall and false usage/status provenance | Make plan authority and runtime gate semantics explicit; do not silently veto authorized work; account native calls/status/reason exactly; add q17 current-year regression |
| `CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL` | P2 | hashed Phase1B/1C/2A JSONL checkout bytes | Exact-byte test reproducibility on Windows | Default checkout: 3 CRLF failures; exact-LF Git-object checkout: all pass | No runtime authority bypass, but default Windows tests are noisy/failing | Separate scoped remediation for narrow EOL materialization; do not normalize frozen source evidence |

```text
FINDING_COUNT=4
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=3
P2_COUNT=1
```

## 17. Final verdict and next action

```text
PHASE_2B_IMPLEMENTATION_STATUS=INDEPENDENT_REVIEW_FAILED_REMEDIATION_REQUIRED
PHASE_2B_IMPLEMENTATION_INDEPENDENTLY_REVIEWED=true
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_RUNTIME_PROMOTION_STATUS=NOT_EVALUATED
CURRENT_ACTIVE_PHASE=PHASE_2B_IMPLEMENTATION_REMEDIATION
NEXT_ACTION=REMEDIATE_PHASE_2B_INDEPENDENT_REVIEW_FINDINGS
RECOMMENDATION=PHASE2B_IMPLEMENTATION_REMEDIATION_REQUIRED
```

Không chạy promotion, không bật `experimental_search_v2` mặc định, không Phase
3, không ASR, không thay ceiling `2812 ms` / `4891 MiB`, không push và không
merge.

SEARCH V2 PHASE 2B INDEPENDENT REVIEW FAILED — REMEDIATION REQUIRED
