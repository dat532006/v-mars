# AIC Search V2 — Phase 2B Semantic Replay Failure Diagnosis

Date: `2026-08-27`

Status: **ROOT CAUSE ESTABLISHED — HARNESS-ONLY DEFECT (2 independent causes); PRODUCTION RUNTIME PROVEN CORRECT**

Mode: forensic diagnosis only. No production code, test code, fixture, authority,
model, corpus, ceiling, default, or canonical measurement harness was modified.
No performance measurement was run.

---

## 1. Exact lineage

All SHAs were verified against the repository, not taken from the prompt.

```text
BOUNDED_PERFORMANCE_IMPLEMENTATION=1d6810903d0fde4b21c7956742b01e3556289ad7
BOUNDED_PERFORMANCE_INDEPENDENT_REVIEW=22cc4309d1e120e95f160959fde6e35f5d5f0377
CANONICAL_PLANNING_CHECKPOINT=9b651aaac51d7ac09a19f55de5a8f88402a30ba5
FAILURE_REPORT=110d76c1a4484b386a4ce987fa1c5a55f33eb4c3
FAILURE_REPORT_PARENT=9b651aaac51d7ac09a19f55de5a8f88402a30ba5
FAILURE_REPORT_PARENT_VALID=true
ANCESTOR_1D68109_OF_22CC430=true
ANCESTOR_22CC430_OF_9B651AA=true
ANCESTOR_9B651AA_OF_110D76C=true
ANCESTOR_9E5031D_OF_1D68109=true
```

Full (unrestricted) diffs:

```text
git diff --name-status 1d68109..22cc430
  M docs/Plans/AIC_SearchV2_Working_State.md
  A docs/Reports/AIC_SearchV2_Phase2B_Bounded_Performance_Independent_Review_2026-08-27.md

git diff --name-status 22cc430..9b651aa
  A docs/Plans/AIC_SearchV2_Phase2B_Latency_Architecture_Decision_2026-08-27.md
  M docs/Plans/AIC_SearchV2_Working_State.md

git diff --name-status 9b651aa..110d76c
  A docs/Reports/AIC_SearchV2_Phase2B_Latency_Governance_Remeasurement_2026-08-27.md
```

```text
FULL_NON_DOC_DIFF_1D68109_TO_9B651AA=<EMPTY>
FULL_NON_DOC_DIFF_9B651AA_TO_110D76C=<EMPTY>
RUNTIME_IDENTITY_CONFIRMED=true
DIAGNOSIS_BASE_SHA=110d76c1a4484b386a4ce987fa1c5a55f33eb4c3
```

The A+B change set (`9e5031d..1d68109`) touched exactly:

```text
A backend/aic/request_embeddings.py
M backend/aic/search_v2/runtime.py
M backend/aic/service.py
A tests/test_aic_request_embeddings.py
A tests/test_aic_search_v2_persistent_workers.py
M tests/test_aic_search_v2_runtime.py
M tests/test_aic_service_api.py
(+ docs)

27c6484 fix(aic): reuse bounded native worker slots          <- Fix A
475bf8a perf(aic): reuse exact request-local embeddings      <- Fix B
```

Extra lineage recovered during diagnosis (not supplied in the brief):

```text
2937b91e32ca538c1d24ef7c435c16c7b7db67d4  lease-gap independent review (ORIGINAL harness pin)
c33868f                                    Phase 2B promotion evaluation
d22113b9c6a6111c38a4a8d331a040a6275a1eae  fix(aic): preserve semantic source identity  <- semantic_source contract
26ac2b56d3b0956ced8f683eebd845a9480e14bc  test(aic): cover source identity replay      <- LAST KNOWN SEMANTIC PASS
9e5031d                                    source identity independent review
```

## 2. Failure reproduction

The failure is **fully deterministic and reproduced offline**, with **no corpus,
no models and no recovered data**.

Probe `repro_channel_failure.py` instantiates `AicSearchService`, applies the
canonical harness's monkeypatch verbatim, observes raised exceptions through
`sys.monitoring` (pure observer, no behavioural change), and calls
`service.search_v2_sidecar(...)` for all 25 source-order queries.

Result: for **every one of the 25 queries**, the returned sidecar record is
**byte-identical** to the corresponding `sidecar` object in the failed run's
`semantic_on/warmup_replay.jsonl`.

```text
FAILURE_REPRODUCED=true
REPRODUCTION_REQUIRES_CORPUS=false
REPRODUCTION_REQUIRES_MODELS=false
REPRODUCTION_REQUIRES_RECOVERED_DATA=false
RECORD_EQUALS_FAILED_RUN_EVIDENCE=25/25
```

Reproduced distribution (identical to the failed run):

```text
authority_failure=6   stop=CANONICAL_SEMANTIC_SOURCE_IDENTITY_MISMATCH
raw_only=19           stop=CHANNEL_FAILURE + REQUIRED_VISUAL_RUNTIME_FAILURE
ASR_EXECUTION_UNAVAILABLE=1 (query-p1-22-kis)
per-query usage.supplemental_retrieval_call_count = 1 (19 rows) / 0 (6 rows)
harness-observed native_requests = 0 (all 25 rows)
```

Evidence integrity was hashed before and after the investigation and is unchanged
(see §21).

## 3. The six authority-mismatch query IDs

```text
AUTHORITY_FAILURE_QUERY_IDS=
  query-p1-6-kis    (n=6,  kis)
  query-p1-7-kis    (n=7,  kis)
  query-p1-8-kis    (n=8,  kis)
  query-p1-14-kis   (n=14, kis)
  query-p1-16-trake (n=16, trake)
  query-p1-23-kis   (n=23, kis)
AUTHORITY_FAILURE_COUNT=6
```

These are exactly the six queries for which
`data/eval/benchmark_r1.jsonl:query_vi` differs from the frozen
`tests/fixtures/aic_search_v2_phase1c_intents_v1.jsonl:source_text`.
q8 and q14 are the preserved duplicate pair (identical `query_vi`, identical
canonical source), so the six rows carry five distinct source texts.

## 4. Byte / codepoint source comparison

Per-query forensic records. `BENCH` = `benchmark_r1.jsonl:query_vi`.
`CANON` = canonical semantic source = `queries_p1_vi2en_vinai.jsonl:raw`
= `phase1c:source_text` (verified equal for **25/25** queries, and
`sha256(raw) == english.source_sha256 == p1c.source_sha256` for **25/25**).

| query_id | BENCH sha256 | CANON sha256 | first diff byte | first diff codepoint | BENCH cp len | CANON cp len |
|---|---|---|---|---|---|---|
| query-p1-6-kis | `33a53c2765…` | `c9bad3a24e…` | 272 | 201 | 468 | 469 |
| query-p1-7-kis | `7e109aff99…` | `5d94233c80…` | 202 | 144 | 349 | 351 |
| query-p1-8-kis | `cb50ee9f70…` | `17b72e59d7…` | 167 | 122 | 406 | 409 |
| query-p1-14-kis | `cb50ee9f70…` | `17b72e59d7…` | 167 | 122 | 406 | 409 |
| query-p1-16-trake | `710b61e475…` | `637623310f…` | 131 | 92 | 362 | 365 |
| query-p1-23-kis | `1df1b97372…` | `a0afed8568…` | 148 | 113 | 491 | 503 |

Diff context (identical in kind for all six):

```text
query-p1-16-trake
  BENCH : '...la co trang vien do. E1 Khoanh khac dau tien ...'
  CANON : '...la co trang vien do.\r\nE1 Khoanh khac dau tien...'

query-p1-23-kis
  BENCH : '...dam co hoa van mo. Slide bai giang Nen trang...'
  CANON : '...dam co hoa van mo.\r\n\r\nSlide bai giang Nen tra...'
```

(Diacritics stripped in this excerpt only; the exact bytes are the ones hashed
above and are unmodified in every artifact.)

Classification, all six identical:

```text
CRLF_LF_DIFFERENCE=true          # CANON keeps \r\n (and \r\n\r\n); BENCH collapsed each to one space
UNICODE_NORMALIZATION_DIFFERENCE=false   # NFC and NFD both still differ, and only by the CR/LF codepoints
WHITESPACE_DIFFERENCE=true       # the ONLY difference
SEMANTIC_TEXT_DIFFERENCE=false   # " ".join(a.split()) == " ".join(b.split()) for all six
```

Identity-contract attribution of each value:

| value | contract it belongs to |
|---|---|
| `benchmark_r1.jsonl:query_vi` | legacy **display/retrieval** field. Benchmark whitespace policy. Never the semantic input. |
| `queries_p1_vi2en_vinai.jsonl:raw` + `source_sha256` | **canonical semantic source of record** (query-id bound) |
| `phase1b:exact_source_text` / `source_sha256` | frozen Phase1B structural authority — agrees with CANON |
| `phase1c:source_text` / `source_sha256` / `source_plan_digest` | frozen Phase1C plan authority — agrees with CANON |
| `phase2a:*_digest` / `planned_work` | frozen Phase2A budget authority — derived from the Phase1C plan |
| per-clue English authority `current_year_sources[query_id]` | runtime-enforced `(source_plan_digest, source_sha256)` — agrees with CANON |

For q8 and q16, where a direct Phase1B row exists, `p1b.exact_source_text`
equals **CANON**, not BENCH. **No two frozen authorities contradict each other.**
`AUTHORITY_HUMAN_DECISION_REQUIRED=false`.

## 5. The `semantic_source` contract

Introduced by `d22113b` ("fix(aic): preserve semantic source identity"),
independently reviewed at `9e5031d`.

```text
WHAT_IS_RAW_QUERY_VI=
  AicSearchRequest.query_vi — legacy display/retrieval field, unchanged; feeds the
  legacy fused route and the response snapshot.

WHAT_IS_SEMANTIC_SOURCE=
  AicSearchRequest.semantic_source: AicSemanticSource|None
    { query_id, text, text_sha256 }
  backend/api/aic_models.py: "This separate envelope prevents benchmark whitespace
  policy from silently changing semantic-plan identity while binding the canonical
  text to the request's query id."
  Validators: text_sha256 must equal sha256(text.encode('utf-8'));
              semantic_source.query_id must equal request.query_id.

HOW_SEMANTIC_SOURCE_IS_RESOLVED=
  backend/api/aic_routes.py:393-398   -> service.search(semantic_source_text=..., semantic_source_sha256=...)
  backend/api/aic_routes.py:311-319   -> TRAKE branch calls service.search_v2_sidecar directly
  backend/aic/service.py:1562-1565    -> search_v2_source_text = semantic_source_text
                                          if semantic_source_text is not None else legacy_source_text
  backend/aic/service.py:1336-1342    -> build_search_v2_pipeline(source_text=<resolved>)
  FALLBACK when the caller omits it: raw query_vi.

WHAT_BINDS_QUERY_ID_TO_SEMANTIC_SOURCE=
  backend/aic/search_v2/english_authority.py:467 require_current_year_source_identity(
      authority, query_id, source_plan_digest, source_sha256)
  compared against PerClueEnglishAuthority.current_year_sources[query_id]
  (CurrentYearSourceIdentity), loaded from the four-artifact Human Lock
  (lock/freeze/fixture/manifest, exact-byte pinned, 25 current-year sources).
  On mismatch it raises PerClueEnglishSourceIdentityMismatch, and
  backend/aic/service.py:1367-1371 fails closed with
  status=authority_failure, reason=CANONICAL_SEMANTIC_SOURCE_IDENTITY_MISMATCH.

WHICH_PHASE1B_SOURCE_IS_CANONICAL=
  phase1b.exact_source_text (== phase1c.source_text == english.raw). NOT benchmark query_vi.

WHETHER_Q16_HAS_A_SPECIAL_AUTHORITY_PATH=
  No special SOURCE path. q16 uses the same canonical semantic source. Its only
  specialisation is the TRAKE amendment (3 semantic clues -> n_events=3) and the
  route-level trake_search legacy baseline.

WHETHER_THE_CURRENT_HARNESS_REPLAYS_THIS_CONTRACT_CORRECTLY=
  NO.
```

## 6. Harness source-selection audit

Canonical repinned harness
(`…/aic_search_v2_phase2b_governance_remeasure_20260827T121723/canonical_promotion_measure.py`,
SHA-256 `32c250e5…`) — verified to differ from the surviving original
(`…/aic_search_v2_phase2b_promotion_2937b91/promotion_measure.py`,
SHA-256 `ffb04d12…`) by exactly one line (`EXPECTED_HEAD`), byte stream otherwise
identical.

```python
# canonical_promotion_measure.py:399
def authoritative_pipeline(query):
    return build_search_v2_pipeline(
        query_id=query["query_id"],
        query_type=query["type"],
        source_text=query["query_vi"],          # <-- raw benchmark field
    )

# canonical_promotion_measure.py:409 build_request(): kwargs has NO "semantic_source" key
```

```text
HARNESS_AUTHORITY_REPLAY_USES_RAW_QUERY_VI=true
PRODUCTION_SIDECAR_USES_RAW_QUERY_VI=only as the documented fallback when the
  caller supplies no semantic_source
PRODUCTION_SIDECAR_USES_CANONICAL_SEMANTIC_SOURCE=true (when supplied)
HARNESS_AND_PRODUCTION_SOURCE_SELECTION_EQUIVALENT=false
HARNESS_SOURCE_SELECTION_CORRECT=false
DIVERGENCE_INTRODUCED_AT=d22113b9c6a6111c38a4a8d331a040a6275a1eae
```

**Why earlier promotion semantic replay "passed":** it did not. The `2937b91`
promotion run recorded with this exact harness also **FAILED**
(`…/aic_search_v2_phase2b_promotion_2937b91/semantic_on/semantic_gate.json`):

```json
{"status":"FAIL","failures":["translator_fallback_calls=8",
 "frozen_pipeline_authority_mismatch={\"p1b\": 6, \"p1c\": 6, \"p2a\": 6}"],
 "actual_usage_accounting_mismatch_count":0}
```

The same six-query mismatch and eight forced translator fallbacks are what
*motivated* remediation `d22113b`. The harness that actually produced a semantic
**PASS** is a different, later file — see §15.

## 7. q16 forensic analysis

The paradox `Q16_STATUS=authority_failure` + `Q16_CLUE_COUNT=0` + `Q16_N_EVENTS=3`
is produced by **two different source authorities inside one harness request**.

| layer | source authority used | observed value |
|---|---|---|
| `build_request()` TRAKE branch (harness:435-467) | frozen Phase1C `source_text` (CANON) | 3 clues → `events_vi`/`events_en`/`n_events=3` |
| `AicSearchRequest.query_vi` | `benchmark_r1.jsonl` BENCH bytes | sha `710b61e475…` |
| `AicSearchRequest.semantic_source` | **absent** | `None` |
| route TRAKE branch (`aic_routes.py:311-319`) | falls back to `request.query_vi` | BENCH |
| `search_v2_sidecar` pipeline | BENCH | `source_plan_digest=a60ed1ba…`, `clue_count=0`, plan `raw_only` |
| `require_current_year_source_identity` | authority expects `637623310f…` / P1C digest | raises → `authority_failure` |
| harness `authoritative_pipeline()` | BENCH | `clue_count=0`, `plan_status=raw_only`, p1b/p1c/p2a all `false` |

Recorded in the failed run's OFF summary `authority_replay.observations`:

```json
{"query_id":"query-p1-16-trake","clue_count":0,"plan_status":"raw_only",
 "planned_retrieval_calls":0,"source_sha256":"710b61e475…",
 "source_plan_digest":"a60ed1ba…","p1b_match":false,"p1c_match":false,"p2a_match":false}
```

Mechanism: q16's three TRAKE events are separated by `\r\n` in the canonical
source. Collapsing those separators to spaces removes the line structure the
semantic structurer needs, so the collapsed text yields **zero** semantic clues.

Executable disproof of any runtime defect (probe `probe_q16.py`, real corpora and
models, runtime at `110d76c`):

```text
[canonical_english_authority_raw] status=complete stops=[]  clue_count=3 native=9 supp=9
    arm1 sem-001 rows=100 prov=EXACT_HUMAN_OVERRIDE
    arm2 sem-001 rows=100 prov=EXACT_HUMAN_OVERRIDE
    arm3 sem-001 rows=100 prov=ORIGINAL_VI
    … sem-002, sem-003 identically …
[raw_benchmark_query_vi]         status=authority_failure
                                 stops=['CANONICAL_SEMANTIC_SOURCE_IDENTITY_MISMATCH']
                                 clue_count=0 native=0 supp=0
```

```text
Q16_ROOT_CAUSE=HARNESS supplies raw benchmark query_vi as the semantic source while
  simultaneously deriving n_events=3 from the frozen Phase1C source. Runtime correct.
```

## 8. Nineteen runtime failures — exception taxonomy

The failed artifacts store only `type + message` for *recorded* requests, and
recorded **zero** requests. The original exception was recovered with an external
`sys.monitoring` RAISE observer (no runtime code modified, no monkeypatch that
changes the behaviour under test).

**Root exception (single, for all 19 rows):**

```text
TypeError: capturing_visual() got an unexpected keyword argument 'embedding_cache'
```

Propagation path (observed frame order):

```text
backend/aic/service.py:1375  visual_runner            <- FIRST_STACK_FRAME_IN_REPO
backend/aic/search_v2/runtime.py  run_admitted
backend/aic/search_v2/runtime.py  _NativeTaskHandle.execute   (persistent worker thread)
backend/aic/search_v2/runtime.py  _NativeTaskHandle.result    (caller thread re-raise)
backend/aic/search_v2/runtime.py  _invoke_channel
backend/aic/search_v2/runtime.py  invoke_accounted
backend/aic/search_v2/runtime.py  execute_search_v2_runtime   <- LAST_STACK_FRAME_IN_REPO
                                    except Exception: unavailable_channels[arm1]+=1
                                                      stop_reasons.append(CHANNEL_FAILURE)
```

Cause: `backend/aic/service.py:1374-1375` (introduced by **`475bf8a`**) calls

```python
def visual_runner(request):
    return self._search_v2_visual_channel(request, embedding_cache=embedding_cache)
```

while the harness replaced `service._search_v2_visual_channel` with
`def capturing_visual(request):` — a one-positional-parameter function that
predates the keyword. The call fails **before** `capturing_visual`'s body runs,
so `record_request` never executes and `native_requests` stays empty.

| ROOT_EXCEPTION | QUERY_COUNT | REQUEST_COUNT | CHANNELS | FIRST_QUERY | FIRST_CLUE | NATIVE_STARTED? | DETERMINISTIC? |
|---|---|---|---|---|---|---|---|
| `TypeError: capturing_visual() got an unexpected keyword argument 'embedding_cache'` | 19 (25 once the canonical source is supplied) | 19 | `arm1` only | `query-p1-1-kis` | `sem-001` | **yes** (`request.native_call_started == True`) | yes — 25/25 byte-identical replay |

```text
RUNTIME_FAILURE_QUERY_COUNT=19
RUNTIME_ROOT_EXCEPTION_COUNT=1
CHANNELS_REACHED=arm1 only  (arm2/arm3 never attempted: the visual loop breaks on first failure)
```

This is why the gate shows `channel_calls={arm1:19, arm2:0, arm3:0}` while
`visual_calls_by_query={}`: `channel_calls` is summed from runtime-reported
`usage.per_channel_calls`, `visual_calls_by_query` from harness-observed
`native_requests`.

## 9. First failing request — timeline

Query `query-p1-1-kis` (earliest source-order runtime failure), clue `sem-001`,
channel `arm1`.

| # | thread | function | state | native admission | slot | native_call_started | usage.supplemental before → after | error |
|---|---|---|---|---|---|---|---|---|
| 1 | main | `aic_search` → `service.search` | legacy baseline complete | — | — | — | 0 → 0 | — |
| 2 | main | `service.search` (`service.py:1562`) | `semantic_source_text is None` → uses `legacy_source_text` | — | — | — | 0 → 0 | — |
| 3 | main | `search_v2_sidecar` | pipeline built, identity gate **passes** (q1 BENCH == CANON) | — | — | — | 0 → 0 | — |
| 4 | main | `execute_search_v2_runtime` | clue `sem-001` required; work items `(arm1,arm2,arm3)` | — | — | — | 0 → 0 | — |
| 5 | main | `_invoke_channel` | `pool.ensure_started()` | — | — | False | 0 → 0 | — |
| 6 | main | `_invoke_channel` | `admission.try_acquire()` | **acquired** (cap 4) | — | False | 0 → 0 | — |
| 7 | main | `_invoke_channel` | `pool.checkout()` | acquired | slot obtained | False | 0 → 0 | — |
| 8 | main | `worker.hand_off(task)` | task queued | acquired | busy | False | 0 → 0 | — |
| 9 | worker | `run_admitted` | `mark_native_call_started()` → **True** | acquired | busy | **True** | 0 → 0 | — |
| 10 | worker | `run_admitted` → `runner(request)` → `visual_runner` | **FIRST INCORRECT STATE TRANSITION** | acquired | busy | True | 0 → 0 | **TypeError** |
| 11 | worker | `_NativeTaskHandle.execute` | checkin slot, release capacity, publish error (never raises) | released | idle | True | 0 → 0 | captured |
| 12 | main | `task.result(...)` | re-raises the captured TypeError | released | idle | True | 0 → 0 | TypeError |
| 13 | main | `invoke_accounted` `finally` | `native_call_started` True → `account_attempt("arm1")` | — | — | True | **0 → 1** | in flight |
| 14 | main | `execute_search_v2_runtime` `except Exception` | `unavailable_channels[arm1]+=1`; `CHANNEL_FAILURE`; `break` | — | — | — | 1 | handled |
| 15 | main | clue loop | `clue_plan.required` → `REQUIRED_VISUAL_RUNTIME_FAILURE` | — | — | — | 1 | — |
| 16 | main | `execute_search_v2_runtime` | `return _empty_result(status=STATUS_RAW_ONLY, …)` — **ASR/OCR sections never reached** | — | — | — | 1 | — |

**First incorrect state transition = event 10**, at `backend/aic/service.py:1375`.
Every state before it is correct. The A+B resource invariants hold *even in this
failure*: the slot is checked in and the capacity permit released before the error
is published, which is why all 19 rows fail identically and no
`NATIVE_CAPACITY_EXHAUSTED` appears anywhere in the run.

## 10. Accounting audit

Validator (`canonical_promotion_measure.py:688-690`):

```python
actual_native_started = sum(bool(n["native_call_started"]) for n in row["native_requests"])
if usage["supplemental_retrieval_call_count"] != actual_native_started:
    accounting_mismatch += 1
```

Intended runtime contract (`runtime.py:934-943`):

```python
def invoke_accounted(runner, request):
    try:
        return _invoke_channel(runner, request, remaining_deadline_ms=remaining_deadline_ms())
    finally:
        if request.native_call_started:
            account_attempt(request.channel_id)   # supplemental += 1; per_channel_calls += 1
```

Increment point ordering:

```text
request constructed          -> no increment
admission attempted          -> no increment
admission acquired           -> no increment
worker slot checked out      -> no increment
native_call_started = True   -> DECIDES the increment
native body entered          -> (would have been here)
native call failed           -> increment still happens (finally)
native call completed        -> increment happens
```

Per failed query:

```text
EXPECTED_ACCOUNTING (harness view) = 0   # it observed zero native requests
ACTUAL_ACCOUNTING   (runtime view) = 1   # native_call_started was legitimately True
FIRST_DIVERGENCE_EVENT = timeline event 10 — the TypeError is raised between
  mark_native_call_started() and the harness's record_request(), so the two
  observers disagree by construction.
```

Both counters are internally correct. The runtime is right that a native call was
claimed; the harness is right that its own wrapper never ran. In the corrected
production probes (§15) the two agree exactly (`supplemental=3` vs 3 observed for
q1/q12, `7` vs 7 for q17, `9` vs 9 for q16).

```text
ACCOUNTING_MISMATCH_COUNT=19
ACCOUNTING_IS_ROOT_CAUSE=false
ACCOUNTING_ROOT_CAUSE=DERIVED_FAILURE of ROOT_CAUSE_2
```

Not one counter was edited.

## 11. Persistent worker / A+B differential

Same probe, same machine, same Python, run against four checkouts. The
discriminator is whether the harness-shaped wrapper is entered at all
(`native_observed`), which is independent of corpora.

| checkpoint | `_search_v2_visual_channel` signature | wrapper entered (`native_observed`) | `TypeError(embedding_cache)` |
|---|---|---|---|
| `9e5031d` (pre-A+B) | `(self, request)` | **1** | no |
| `27c6484` (Fix A only — persistent workers) | `(self, request)` | **1** | no |
| `475bf8a` (Fix B) | `(self, request, *, embedding_cache=None)` | — | — |
| `1d68109` (A+B) | `(self, request, *, embedding_cache=None)` | **0** | **yes** |
| `110d76c` (= `9b651aa` runtime) | `(self, request, *, embedding_cache=None)` | **0** | **yes** |

```text
FIRST_BAD_SHA=475bf8a  (perf(aic): reuse exact request-local embeddings — Fix B)
LAST_GOOD_SHA=27c6484  (fix(aic): reuse bounded native worker slots — Fix A)
FIX_A_IMPLICATED=false
```

Fix A (persistent native workers, slot checkout, permit lifecycle, thread-local
state, exception transport) is **not** implicated: at `27c6484` the persistent
worker pool is already present and the boundary is crossed normally.

Audited surfaces, all cleared: worker initialization, slot checkout, thread-local
state, cwd, model/corpus path resolution, encoder reuse, encoder lock,
request-local embedding cache, exception transport, timeout/lifecycle state,
permit release.

Pure-planner A/B/C comparison at `110d76c` (no corpora, no models), all 25
queries:

```text
A  pipeline built the way the harness builds it (source_text = benchmark query_vi)
     -> 6/25 authority mismatches, 38 semantic clues total
B  pipeline built from the production canonical semantic source
     -> 0/25 authority mismatches, 41 semantic clues total
C  frozen Phase1B / Phase1C / Phase2A authority
     -> 41 expected clues

HARNESS_RAW_SOURCE != AUTHORITY  : true
PRODUCTION_SEMANTIC_SOURCE == AUTHORITY : true
=> HARNESS REPLAY BUG, not a runtime regression.
```

## 12. Recovered-data / path audit

First (and every) native visual request in the corrected production probe at
`110d76c`, with the measurement worktree's junction layout replicated read-only:

```text
cwd                       = …/scratchpad/wt_diag
arm1 corpus_dir (raw)     = data\aic_corpus
arm1 corpus_dir resolved  = C:\…\aic_p2b_latency_gov_20260827\recovery\data\aic_corpus
arm1 features.npy         = 363,153,536 bytes (exists)
arm2/arm3 corpus resolved = C:\…\recovery\data\aic_corpus_so400m_reshot
Corpus row count          = 177,321
embedding_cache received  = True (all 3 arms)
returned rows             = 100 per arm, error = None
```

Both the legacy fused route (`service.py:1511`) and the Search V2 visual channel
(`service.py:1174`) call the **same** `self.run_arm(arm, …)` with the **same**
`ArmSpec` from `self.arms`, hence the same `self._corpora` / `self._encoders`
caches.

```text
LEGACY_AND_SIDECAR_CORPUS_PATH_EQUIVALENT=true
LEGACY_AND_SIDECAR_MODEL_IDENTITY_EQUIVALENT=true
JUNCTION_OR_PATH_VISIBILITY_FAILURE=false
DATA_IDENTITY_CORRECT=true
RUNTIME_MOUNT_OR_PATH_CONTRACT_BROKEN=false
```

No data was copied, moved, replaced or deleted. The failure reproduces with the
data absent entirely, which rules the data class out independently.

## 13. Request-local embedding reuse audit (Fix B)

For the first runtime failure:

```text
CACHE_LOOKUP_OCCURRED=false
CACHE_HIT_OR_MISS=n/a
CACHE_KEY=n/a
ENCODER_INSTANCE_ID=n/a
TOWER_ID=n/a
CHUNKING_MODE=n/a
EXACT_TEXT_SHA=1579455bb7f5b2138e7887f3f7bb401951ddc74e44f72adfa72843ff1ddd453d (q1 clue sem-001)
RETURNED_VECTOR_SHAPE=n/a
RETURNED_VECTOR_WRITABLE=n/a
FAILURE_BEFORE_OR_AFTER_CACHE=BEFORE
```

The TypeError is raised at the `visual_runner` → `_search_v2_visual_channel` call
boundary, i.e. before `run_arm`, before any cache lookup. Disabling the cache
without a source change is not possible, so the `9e5031d`/`27c6484` differential
was used instead (§11), and the corrected probe shows the cache is delivered and
used normally (`embedding_cache received = True`, `id` stable within the request).

## 14. q17 OCR analysis

`execute_search_v2_runtime` returns `STATUS_RAW_ONLY` immediately after
`required_runtime_failure` is set; the ASR and OCR-B sections are *below* that
return. q17's `sem-001` visual arm1 fails first, so OCR admission is never
reached.

Production probe at `110d76c`, canonical semantic source, real corpora and models:

```text
QUERY=query-p1-17-qa status=complete stops=[]
usage: per_channel_calls={"arm1":2,"arm2":2,"arm3":2,"ocr_b":1,"asr":0}
       supplemental_retrieval_call_count=7  returned_rows=686  unique_candidates=598
  OCR   clue=sem-001 started=True rows=86 top_k=300 err=None
```

```text
Q17_OCR_PLANNED_CALLS=1
Q17_OCR_RUNTIME_EXPECTED_CALLS=1
Q17_FIRST_FAILED_WORK_ITEM=clue sem-001 / channel arm1 (visual)
Q17_REACHED_OCR_WORK_ITEM=false (in the failed run) / true (production probe)
Q17_OCR_ADMISSION_ATTEMPTED=false (failed run) / true (probe)
Q17_OCR_NATIVE_STARTED=false (failed run) / true (probe, 86 rows)
Q17_OCR_ZERO_CALL_ROOT_CAUSE=execution short-circuit after the harness-induced
  required-visual failure
Q17_OCR_ZERO_CALL_CLASSIFICATION=DOWNSTREAM_OF_PRIOR_RUNTIME_FAILURE
```

**q12 negative control** (probe, same runtime): `status=complete`,
`per_channel_calls.ocr_b = 0`, `ocr_observations = 0`. Preserved. No proposal in
§18 can cause q12 OCR execution.

## 15. Comparison against the last known semantic PASS

The `2937b91` promotion run is **not** the last semantic PASS (it failed, §6).
The last known PASS was located by artifact search, not by report prose:

```text
LAST_KNOWN_PASS_CHECKPOINT=26ac2b56d3b0956ced8f683eebd845a9480e14bc
LAST_KNOWN_PASS_ARTIFACT_ROOT=C:/Users/Admin/AppData/Local/Temp/aic_phase2b_source_identity_semantic_26ac2b5
LAST_KNOWN_PASS_ARTIFACTS_AVAILABLE=true
  on/semantic_gate.json    fb818d3d9077102c541242a8bfa03ec4381e000cb00b66d0ac894f6fda553970
  on/summary.json          ed2d97733801cee9482267c352919cec80c260a5d0022fab0c5b673ef03230f8
  on/warmup_replay.jsonl   bf7d1870851c58347f03082892b821767a37cd4838c63d1d17163ebe0129a5a1
  off2/semantic_gate.json  7f8962a1af971848880b8994839a1eb32ec8607e6690f817759c6274c3ba63cd
  semantic_replay.py       1c480f99d67049cb48ce982d36b88a60cd827e360c3097dffb24a65f6b4fed35
LAST_KNOWN_PASS_QUERY_COUNT=25
LAST_KNOWN_PASS_CLUE_COUNT=41
LAST_KNOWN_PASS_P1B_MISMATCH=0
LAST_KNOWN_PASS_P1C_MISMATCH=0
LAST_KNOWN_PASS_P2A_MISMATCH=0
LAST_KNOWN_PASS_Q17_OCR_CALLS=1
LAST_KNOWN_PASS_ACCOUNTING_MISMATCH=0
LAST_KNOWN_PASS_STATUS_COUNTS={"complete":24,"partial":1}
LAST_KNOWN_PASS_TRANSLATOR_FALLBACK=0
```

That PASS was produced by a **different harness file** — `semantic_replay.py`,
`EXPECTED_HEAD=26ac2b5` — which:

```python
# semantic_replay.py:138-145  (load_queries)
companion = english[query["query_id"]]
canonical_source_text = companion["raw"]
canonical_source_sha256 = sha256_bytes(canonical_source_text.encode("utf-8"))
if canonical_source_sha256 != companion["source_sha256"]:
    raise RuntimeError(f"canonical source SHA mismatch: {query['query_id']}")
query["canonical_source_text"] = canonical_source_text

# semantic_replay.py:407-413  (authoritative_pipeline)
source_text=query["canonical_source_text"]

# semantic_replay.py:434-438  (build_request)
"semantic_source": {"query_id": ..., "text": query["canonical_source_text"],
                    "text_sha256": query["canonical_source_sha256"]},
```

The canonical repinned harness is a repin of the **pre-remediation** file and
therefore replays an obsolete contract. Note that `semantic_replay.py` still
carries the one-positional `capturing_visual`, so it too would hit RC2 at any
post-`475bf8a` checkpoint.

**First divergence between the failed replay and the known PASS:**

```text
FIRST_SEMANTIC_DIVERGENCE_LAYER=harness request construction / harness authority replay
FIRST_SEMANTIC_DIVERGENCE_FIELD=AicSearchRequest.semantic_source (absent) and
                                authoritative_pipeline(source_text=query_vi)
FIRST_SEMANTIC_DIVERGENCE_QUERY=query-p1-6-kis (first source-order authority row);
  query-p1-1-kis is the first row for the second, later-introduced divergence
  (harness capturing_visual arity)
```

**Runtime parity check.** Four single-query production probes at `110d76c`
against the same rows in the PASS artifacts:

| query | status | source_plan_digest | execution_plan_digest | supplemental | returned_rows | unique_candidates | evidence_records | per_channel_calls |
|---|---|---|---|---|---|---|---|---|
| query-p1-1-kis | complete = PASS | MATCH | MATCH | 3 = 3 | 300 = 300 | 245 = 245 | 300 = 300 | MATCH |
| query-p1-12-kis | complete = PASS | MATCH | MATCH | 3 = 3 | 300 = 300 | 227 = 227 | 300 = 300 | MATCH |
| query-p1-17-qa | complete = PASS | MATCH | MATCH | 7 = 7 | 686 = 686 | 598 = 598 | 686 = 686 | MATCH (ocr_b 1) |
| query-p1-16-trake | complete = PASS | MATCH | MATCH | 9 = 9 | 900 = 900 | 734 = 734 | 900 = 900 | MATCH |

Only one field differs anywhere: `usage.evidence_bytes` for q17
(`546461` / `546474` across two probe runs vs `546465` in the PASS). A full
686-record diff shows the **only** differing field is `score`, in 77 of 686
records, at 1–2 ULP (`0.05306601079881384` vs `0.053066010798813824`). Evidence
identity tuples, ranks, candidate order and every digest are identical. This is
ordinary float reduction-order noise, it varies run to run at the same checkpoint,
and no gate assertion reads `score` or `evidence_bytes`. **Non-gating; not a
regression.** See the plan's TASK-3.

## 16. Historical checkpoint replay matrix

Authority compatibility for diagnostic harness copies was verified first — all
checkpoints share the same locked query/English blobs and the same P1B/P1C/P2A
fixture blobs, so a copy differing only in `EXPECTED_HEAD` is valid at each:

| checkpoint | QUERY_BLOB | QUERY_SHA | ENGLISH_BLOB | ENGLISH_SHA | P1B blob | P1C blob | P2A blob |
|---|---|---|---|---|---|---|---|
| 2937b91 | ok | ok | ok | ok | 9f5ad66 | a04deb2 | 1c45018 |
| 26ac2b5 | ok | ok | ok | ok | 9f5ad66 | a04deb2 | 1c45018 |
| 9e5031d | ok | ok | ok | ok | 9f5ad66 | a04deb2 | 1c45018 |
| 1d68109 | ok | ok | ok | ok | 9f5ad66 | a04deb2 | 1c45018 |
| 22cc430 | ok | ok | ok | ok | 9f5ad66 | a04deb2 | 1c45018 |
| 9b651aa | ok | ok | ok | ok | 9f5ad66 | a04deb2 | 1c45018 |

```text
QUERY_AUTHORITY_COMPATIBLE=true (all)
ENGLISH_AUTHORITY_COMPATIBLE=true (all)
NO_OTHER_CONSTANT_WAS_REPINNED=true
```

Differential replay result (semantic-only, same machine, no performance passes;
`ON_SEMANTIC` is the outcome **under the canonical repinned harness**):

| CHECKPOINT | OFF_SEMANTIC | ON_SEMANTIC | P1B | P1C | P2A | AUTH_FAIL | RAW_ONLY | ACCT_MISMATCH | VISUAL_CH_FAIL | Q17_OCR | Q16_STATUS | PROD_ORDER | PROD_IDENTITY |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 9e5031d | PASS | **FAIL** | 6 | 6 | 6 | 6 | 19 | 0 | 0 | reached | authority_failure | 0 | 0 |
| 27c6484 | PASS | **FAIL** | 6 | 6 | 6 | 6 | 19 | 0 | 0 | reached | authority_failure | 0 | 0 |
| 1d68109 | PASS | **FAIL** | 6 | 6 | 6 | 6 | 19 | 19 | 19 | 0 | authority_failure | 0 | 0 |
| 22cc430 | PASS | **FAIL** | 6 | 6 | 6 | 6 | 19 | 19 | 19 | 0 | authority_failure | 0 | 0 |
| 9b651aa | PASS | **FAIL** | 6 | 6 | 6 | 6 | 19 | 19 | 19 | 0 | authority_failure | 0 | 0 |
| **26ac2b5 (own harness)** | **PASS** | **PASS** | **0** | **0** | **0** | **0** | **0** | **0** | **0** | **1** | **complete** | 0 | 0 |

Transition classification: **not a single case.** Two independent transitions, at
two different SHAs:

* `d22113b` — the `semantic_source` contract is introduced. From here on, the
  pre-remediation harness's raw-`query_vi` replay is obsolete: 6 authority
  failures at every later checkpoint including `9e5031d`, `27c6484`, `1d68109`,
  `22cc430`, `9b651aa`. This is the brief's **CASE 2** for the authority class.
* `475bf8a` — `_search_v2_visual_channel` gains `*, embedding_cache`. From here
  on the pre-remediation harness's `capturing_visual(request)` wrapper cannot be
  called, adding 19 channel failures + 19 accounting mismatches + q17 OCR = 0.
  This has the brief's **CASE 1 shape**, **but the defect is in the harness's
  test double, not in production** — proven by §12/§14/§15.

The `9e5031d`/`27c6484` rows are the executable outcome of the probe under the
canonical harness's monkeypatch and source selection; `ACCT_MISMATCH=0` and
`VISUAL_CH_FAIL=0` there mean the instrumentation boundary is crossed normally
(`native_observed=1`), which is the discriminator this differential was designed
to isolate.

## 17. Independent root causes

```text
SYMPTOM_COUNT=8
  6 P1B mismatches, 6 P1C mismatches, 6 P2A mismatches, 19 accounting mismatches,
  19 raw_only, 19 required visual failures, q17 OCR=0, q16 clue_count=0
INDEPENDENT_ROOT_CAUSE_COUNT=2
```

### ROOT_CAUSE_1 — harness replays an obsolete semantic-source contract

```text
ROOT_CAUSE_ID=RC1
CATEGORY=HARNESS
SEVERITY=P0 (blocks the semantic gate)
AFFECTED_QUERIES=query-p1-6-kis, query-p1-7-kis, query-p1-8-kis, query-p1-14-kis,
                 query-p1-16-trake, query-p1-23-kis
AFFECTED_CHANNELS=none (fail-fast before any channel)
INTRODUCED_AT=d22113b9c6a6111c38a4a8d331a040a6275a1eae (contract); harness never updated
FIRST_BAD_SHA=d22113b9c6a6111c38a4a8d331a040a6275a1eae
LAST_GOOD_SHA=c33868f (last commit before the contract existed)
EVIDENCE=§4 §5 §6 §7 §11 §15
CONFIDENCE=HIGH
```

Symptoms explained: P1B×6, P1C×6, P2A×6, q16 `clue_count=0`, q16
`authority_failure`.

### ROOT_CAUSE_2 — harness channel monkeypatch has an obsolete signature

```text
ROOT_CAUSE_ID=RC2
CATEGORY=HARNESS
SEVERITY=P0 (blocks the semantic gate)
AFFECTED_QUERIES=the 19 that reach execution (and the other 6 once RC1 is fixed —
                 i.e. all 25)
AFFECTED_CHANNELS=arm1 observed; arm2/arm3/ocr_b unreached by control flow
INTRODUCED_AT=475bf8a (perf(aic): reuse exact request-local embeddings, Fix B)
FIRST_BAD_SHA=475bf8a
LAST_GOOD_SHA=27c6484
EVIDENCE=§8 §9 §11 §12 §14
CONFIDENCE=HIGH
```

Symptoms explained: 19 `CHANNEL_FAILURE`, 19 `REQUIRED_VISUAL_RUNTIME_FAILURE`,
19 `raw_only`, 19 accounting mismatches, `Q17_OCR_NATIVE_CALL_COUNT=0`.

```text
ADDITIONAL_ROOT_CAUSES=none
ARE_FAILURE_CLASSES_MUTUALLY_EXCLUSIVE_BY_CONTROL_FLOW=true
  (the identity gate returns before any channel executes: the six rows show
   supplemental_retrieval_call_count=0 and per_channel_calls all zero)
WOULD_SIX_AUTHORITY_FAILURE_QUERIES_ALSO_HIT_RUNTIME_FAILURE=true
  (offline replay with the canonical source: all six become raw_only /
   CHANNEL_FAILURE + REQUIRED_VISUAL_RUNTIME_FAILURE under the same harness)
```

## 18. Classification and minimal remediation candidates

```text
HARNESS_REMEDIATION_REQUIRED=true
RUNTIME_REMEDIATION_REQUIRED=false
AUTHORITY_HUMAN_DECISION_REQUIRED=false
DATA_OR_MOUNT_REMEDIATION_REQUIRED=false
MINIMAL_REMEDIATION_SCOPE=CANONICAL MEASUREMENT HARNESS ONLY (two edits), plus two
  non-gating harness self-checks
```

Per §29 of the brief, the harness is **not** repaired in this session.

```text
EXACT_WRONG_HARNESS_SYMBOLS=
  canonical_promotion_measure.py :: load_queries      (no canonical source resolution)
  canonical_promotion_measure.py :: authoritative_pipeline  (source_text=query["query_vi"])
  canonical_promotion_measure.py :: build_request     (no "semantic_source" key)
  canonical_promotion_measure.py :: pipeline_authority_observation
                                    (p1b check compares query["query_vi"] to exact_source_text)
  canonical_promotion_measure.py :: install_route.capturing_visual  (arity)

OBSOLETE_ASSUMPTIONS=
  1. "the Search V2 semantic input is AicSearchRequest.query_vi"
     — false since d22113b.
  2. "_search_v2_visual_channel takes exactly one positional argument"
     — false since 475bf8a.

CURRENT_CANONICAL_CONTRACT=
  1. semantic input = AicSemanticSource{query_id, text, text_sha256} where
     text = queries_p1_vi2en_vinai.jsonl:raw and text_sha256 = its source_sha256;
     query_vi stays the exact Phase0B benchmark bytes.
  2. service._search_v2_visual_channel(request, *, embedding_cache=None).

WHY_HISTORICAL_HARNESS_DIFFERED=
  The repinned file descends from the 2937b91 promotion harness, which predates
  both changes. The remediation-era harness (semantic_replay.py at 26ac2b5,
  SHA 1c480f99…) already implements assumption 1 correctly and is the file that
  produced the only recorded semantic PASS. Nothing carried its source-selection
  fix forward, and nothing carried the A+B signature forward into either file.

MINIMAL_HARNESS_REMEDIATION=
  Port semantic_replay.py's canonical-source resolution into the canonical harness
  (load_queries / authoritative_pipeline / build_request / pipeline_authority_observation),
  and widen capturing_visual to (request, *, embedding_cache=None), forwarding the
  kwarg unchanged to original_visual. Nothing else.

WHY_THIS_DOES_NOT_WEAKEN_THE_GATE=
  * No assertion is removed, relaxed or skipped.
  * The gate becomes STRICTER: the semantic source is verified against
    english.source_sha256 at load time, again by AicSemanticSource's own validator,
    and again by require_current_year_source_identity at runtime.
  * The 6 previously-masked queries start executing real channels and become
    subject to every candidate/evidence/accounting invariant.
  * q12 OCR=0 and q17 OCR=1 remain asserted unchanged; K=4, top-K, arms, models,
    corpora, 2812 ms and 4891 MiB are untouched.
  * query_vi keeps the exact Phase0B benchmark bytes, so the frozen production
    ordering/identity comparison against the OFF pass is unchanged.

REQUIRED_INDEPENDENT_REVIEW=yes — separate session, separate agent, before any
  measurement is run against the amended harness.
```

Candidate task list is in the companion plan:
`docs/Plans/AIC_SearchV2_Phase2B_Semantic_Remediation_Plan_2026-08-27.md`.

## 19. Tests required after remediation

1. Semantic-only OFF replay: `PASS` (unchanged expectation).
2. Semantic-only ON replay against the required success gate:
   `QUERY_COUNT=25`, `CLUE_COUNT=41`, `P1B/P1C/P2A_MISMATCH=0`,
   `Q16_STATUS=complete`, `Q16_CLUE_COUNT=3`, `Q16_N_EVENTS=3`,
   `ENGLISH_BINDINGS=41/41`, `TRANSLATOR_CALLS=0`, `Q17_OCR_CALLS=1`,
   `Q12_OCR_CALLS=0`, `ASR_CALLS=0`, `ACCOUNTING_MISMATCH_COUNT=0`,
   `FALSE_COMPLETE_COUNT=0`, `PRODUCTION_ORDER_MISMATCH_COUNT=0`,
   `PRODUCTION_IDENTITY_MISMATCH_COUNT=0`, `CANDIDATE_INVARIANTS=PASS`,
   `EVIDENCE_INVARIANTS=PASS`.
3. Existing targeted unit tests, unchanged:
   `tests/test_aic_search_v2_runtime.py`, `tests/test_aic_search_v2_persistent_workers.py`,
   `tests/test_aic_request_embeddings.py`, `tests/test_aic_service_api.py`.
4. A harness self-check asserting `inspect.signature` compatibility between each
   monkeypatched wrapper and the method it replaces (prevents recurrence of RC2).
5. A harness self-check asserting `semantic_source.text_sha256` equals the frozen
   `english.source_sha256` for all 25 (prevents recurrence of RC1).

Not run, not authorized: 75-sample OFF, 75-sample ON, latency P95 gate, official
RSS gate, Human Latency Decision Sheet.

## 20. Independent-review requirements

* The harness amendment must be reviewed by a separate agent in a separate
  session, against the exact one-file diff, before any run.
* The reviewer must confirm: no assertion removed; `query_vi` still the exact
  Phase0B bytes; `semantic_source` derived only from the frozen English authority
  and SHA-verified; the wrapper forwards `embedding_cache` unchanged; `EXPECTED_*`
  constants, ceilings, arms, K/top-K, warmup/measured pass counts, percentile
  code, RSS sampling and route call untouched.
* Only after an independently reviewed semantic `PASS` may performance
  measurement resume.

## 21. Primary and data safety

```text
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
RECORD_COUNT=9216
RACY=0
GIT_STDERR_BYTES=0
```

The fingerprint tool was re-derived read-only from the recorded artifact schema
(`PRIMARY_WORKTREE_FINGERPRINT_V2`, schema_version 2) and validated by
reproducing the recorded digest exactly.

Evidence hashed before and after; unchanged:

```text
artifacts/environment_and_locked_input_audit_before.json 731f63cc090c971ffe5ca6515d284b2afab8bf46575d1a465fc083685df1c347
artifacts/semantic_off/summary.json                      634c570379f0fdaeca9c843ac3c9975b5ec0b1f68480b54e82141d8dd3eaf2f5
artifacts/semantic_off/warmup_replay.jsonl               22f9fc404f6b186883e728cce6d1929e61eba6505849e53198124d464dda5182
artifacts/semantic_on/semantic_gate.json                 64db178e28a31e1ba8843a5073967e0422f3d1ad698d9c17f93d2c1f1421408e
artifacts/semantic_on/warmup_replay.jsonl                20844867f11366f32dcbebcc624cf92bac7c553f99b0acc2bb138305526f1db8
canonical_promotion_measure.py                           32c250e54f4d72b7a143244127b9c4a9cf9a9e10c34581578eb5ea7ff7f55bf9
promotion_measure.py (surviving original)                ffb04d12dbecf53b32539a3f71cb291106966ff7f883310bbec35f8ca7d4905e
semantic_replay.py (last known PASS harness)             1c480f99d67049cb48ce982d36b88a60cd827e360c3097dffb24a65f6b4fed35
```

```text
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
FIXTURES_CHANGED=false
AUTHORITIES_CHANGED=false
CANONICAL_HARNESS_CHANGED=false
MODELS_CHANGED=false
CORPORA_CHANGED=false
USER_FILES_DELETED=false
RECYCLE_BIN_TOUCHED=false
TMP_GAP12_TOUCHED=false
PUSHED=false
MERGED=false
```

Diagnosis artifacts live outside the repository, in this session's scratchpad
(`…/297dbecb-…/scratchpad/diag/`), together with three temporary read-only
worktrees (`wt_9e5031d`, `wt_27c6484`, `wt_1d68109`) and the diagnosis worktree
(`wt_diag` @ `110d76c`). Junctions into the recovered exact runtime root were
created **inside `wt_diag` only**; the recovered root itself was never modified.
No cleanup was performed.

## 22. Exact next action

```text
NEXT_ACTION=HUMAN_AUTHORIZE_CANONICAL_HARNESS_REMEDIATION_RC1_RC2_THEN_INDEPENDENT_REVIEW
PERFORMANCE_MEASUREMENT_AUTHORIZED=false
P95_CEILING_UNCHANGED=true
RSS_CEILING_UNCHANGED=true
PRECOMPUTE_STATUS=DEFERRED_PERFORMANCE_OPTIMIZATION
READY_FOR_PHASE_2B_RUNTIME_GO=false
```

Stop here. Do not amend the canonical harness, and do not run any performance
measurement, until the remediation plan is separately authorized and the amended
harness is independently reviewed.
