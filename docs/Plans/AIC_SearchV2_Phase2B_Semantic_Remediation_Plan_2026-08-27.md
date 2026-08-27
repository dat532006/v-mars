# AIC Search V2 — Phase 2B Semantic Remediation Plan

Date: `2026-08-27`

Status: **PLAN ONLY — NOT IMPLEMENTED, NOT AUTHORIZED**

Companion to
`docs/Reports/Phase2/Fix/AIC_SearchV2_Phase2B_Semantic_Replay_Failure_Diagnosis_2026-08-27.md`.

Root-cause confidence: **HIGH** for both causes. Both are `CATEGORY=HARNESS`.
No production code, test, fixture, authority, model, corpus, ceiling or default
is in scope.

```text
RUNTIME_REMEDIATION_REQUIRED=false
AUTHORITY_HUMAN_DECISION_REQUIRED=false
DATA_OR_MOUNT_REMEDIATION_REQUIRED=false
ROLLBACK_A_PLUS_B=NOT_REQUIRED_AND_NOT_RECOMMENDED
```

Target file, and the only file any task may touch:

```text
C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_governance_remeasure_20260827T121723/
    canonical_promotion_measure.py
CURRENT_SHA256=32c250e54f4d72b7a143244127b9c4a9cf9a9e10c34581578eb5ea7ff7f55bf9
CURRENT_BYTES=45621
CURRENT_LINES=1086
```

The surviving original (`ffb04d12…`), the last-known-PASS harness
(`1c480f99…`), the failed-run evidence root, the recovered runtime root, the
Recycle Bin arm1 corpus, `data/tmp_gap12` and all Phase0B/historical promotion
artifacts stay untouched by every task below.

---

## TASK-1 — restore the canonical semantic-source contract in the harness

```text
TASK_ID=TASK-1
ROOT_CAUSE_ID=RC1
GOAL=Make the harness supply, and validate against, the query-id-bound canonical
     semantic source instead of the legacy benchmark display field.
CHANGE_TYPE=HARNESS_ONLY
FILES=canonical_promotion_measure.py
SYMBOLS=load_queries, authoritative_pipeline, build_request, pipeline_authority_observation
```

```text
EXPECTED_DIFF (port of semantic_replay.py @ 26ac2b5, SHA 1c480f99…)

1) load_queries(): after the existing 25/25 alignment checks and BEFORE the
   sha256_file() authority checks, resolve and hard-verify the canonical source:

     for query in benchmark:
         companion = english[query["query_id"]]
         canonical_source_text = companion["raw"]
         canonical_source_sha256 = sha256_bytes(canonical_source_text.encode("utf-8"))
         if canonical_source_sha256 != companion["source_sha256"]:
             raise RuntimeError(f"canonical source SHA mismatch: {query['query_id']}")
         query["canonical_source_text"] = canonical_source_text
         query["canonical_source_sha256"] = canonical_source_sha256

2) authoritative_pipeline():
     -        source_text=query["query_vi"],
     +        source_text=query["canonical_source_text"],

3) build_request(): add to kwargs
     +   "semantic_source": {
     +       "query_id": query["query_id"],
     +       "text": query["canonical_source_text"],
     +       "text_sha256": query["canonical_source_sha256"],
     +   },
   The TRAKE branch is UNCHANGED: it still derives events_vi / events_en /
   n_events=3 from the frozen Phase1C source, and query_vi still carries the
   exact Phase0B benchmark bytes.

4) pipeline_authority_observation(), P1B direct-review branch:
     -            query["query_vi"] == p1b["exact_source_text"]
     +            query["canonical_source_text"] == p1b["exact_source_text"]

NO OTHER LINE CHANGES. EXPECTED_HEAD / EXPECTED_QUERY_BLOB / EXPECTED_QUERY_SHA256 /
EXPECTED_ENGLISH_BLOB / EXPECTED_ENGLISH_SHA256 / EXPECTED_ARMS / RSS_CEILING_MIB /
RSS_CEILING_BYTES / P95 ceiling / SCHEMA remain byte-identical.
```

```text
INVARIANTS
  * AicSearchRequest.query_vi keeps the exact Phase0B benchmark bytes for all 25.
  * The canonical text is read ONLY from data/eval/queries_p1_vi2en_vinai.jsonl:raw,
    which is git-blob and sha256 pinned by the harness's existing EXPECTED_* checks.
  * text_sha256 is verified three times: harness load, AicSemanticSource validator,
    require_current_year_source_identity.
  * benchmark_r1.jsonl, the P1B/P1C/P2A fixtures, the per-clue English authority,
    the q16 amendment and the OCR-B authority are NOT edited.
  * q16 keeps n_events=3 and TRAKE type; no query type changes.
  * No digest expectation is relaxed; no query is skipped.
```

```text
TESTS
  * Semantic-only OFF replay -> PASS, sidecar absent on all 25.
  * Semantic-only ON replay -> P1B/P1C/P2A mismatch = 0, authority_failure = 0,
    CLUE_COUNT = 41, TRANSLATOR_CALLS = 0, Q16_STATUS = complete with 3 clues.
  * Offline pure-planner cross-check: build_search_v2_pipeline from the canonical
    source must reproduce phase1c.source_plan_digest for all 25 (already verified
    0/25 mismatch during diagnosis).
ROLLBACK=restore the file from its recorded SHA-256 32c250e5… (byte-for-byte copy
  of the untouched surviving original + the one EXPECTED_HEAD substitution).
INDEPENDENT_REVIEW_GATE=REQUIRED before any run.
```

## TASK-2 — restore channel-boundary instrumentation compatibility

```text
TASK_ID=TASK-2
ROOT_CAUSE_ID=RC2
GOAL=Let the harness's observation wrapper be callable by the current production
     visual_runner, without altering the behaviour it observes.
CHANGE_TYPE=HARNESS_ONLY
FILES=canonical_promotion_measure.py
SYMBOLS=install_route.capturing_visual
```

```text
EXPECTED_DIFF

  -    def capturing_visual(request: Any):
  +    def capturing_visual(request: Any, *, embedding_cache: Any = None):
           try:
  -            result = original_visual(request)
  +            result = original_visual(request, embedding_cache=embedding_cache)
           except BaseException as exc:
               record_request(request, "visual", error=exc)
               raise
           record_request(request, "visual", result=result)
           return result

capturing_ocr is NOT changed: _search_v2_ocr_channel(self, request) still takes
exactly one positional argument at 9b651aa.
```

```text
INVARIANTS
  * The kwarg is forwarded unchanged; the harness neither creates, replaces,
    disables nor inspects the cache. Fix B behaviour under measurement is exactly
    production behaviour.
  * record_request still fires on both the success and the exception path, so
    native_call_started accounting stays observable.
  * No change to admission, worker slots, timeouts, top-K, arms or K.
TESTS
  * Semantic-only ON replay -> ACCOUNTING_MISMATCH_COUNT = 0,
    channel_calls arm1/arm2/arm3 = 41/41/41, ocr_b = 7,
    visual_calls_by_query populated for all 25, Q17_OCR_CALLS = 1, Q12_OCR_CALLS = 0.
  * Single-query production probes already confirm the expected shape at 110d76c:
    q1 3 calls / 300 rows / 245 candidates; q12 3 calls / ocr_b 0;
    q17 6 visual + 1 OCR / 686 rows; q16 9 calls / 900 rows / 3 clues.
ROLLBACK=same as TASK-1.
INDEPENDENT_REVIEW_GATE=REQUIRED before any run.
```

## TASK-3 — recurrence guards (non-gating, additive)

```text
TASK_ID=TASK-3
ROOT_CAUSE_ID=RC1 + RC2
GOAL=Fail fast and loudly if either obsolete assumption is ever reintroduced,
     instead of silently producing a semantic FAIL that looks like a runtime bug.
CHANGE_TYPE=HARNESS_ONLY
FILES=canonical_promotion_measure.py
SYMBOLS=install_route (new local assertions), load_queries (already covered by TASK-1)
```

```text
EXPECTED_DIFF
  In install_route(), immediately before the four assignments:

  +    import inspect
  +    for name, original, replacement in (
  +        ("_search_v2_visual_channel", original_visual, capturing_visual),
  +        ("_search_v2_ocr_channel", original_ocr, capturing_ocr),
  +    ):
  +        if inspect.signature(replacement) != inspect.signature(original):
  +            raise RuntimeError(
  +                f"harness observer signature drifted from {name}: "
  +                f"{inspect.signature(replacement)} != {inspect.signature(original)}"
  +            )

  TASK-1's `canonical_source_sha256 != companion["source_sha256"]` check is the
  matching guard for RC1 and needs nothing further.
```

```text
INVARIANTS
  * Pure precondition checks. They can only turn a silent wrong measurement into
    a hard, immediate failure; they can never make a failing gate pass.
  * They run before any query executes, so they cost nothing measurable.
NOTE (non-gating, for the reviewer's awareness, no change proposed):
  usage.evidence_bytes and evidence[].score carry 1-2 ULP float noise that varies
  run to run at a fixed checkpoint (77/686 records differ for q17 between two runs
  at 110d76c and against the 26ac2b5 PASS). Candidate order, ranks, identity
  tuples, counts and every digest are stable. Do NOT add an exact-equality
  assertion on score or evidence_bytes in any future gate tightening.
TESTS=covered by TASK-1 and TASK-2 runs; no separate run required.
ROLLBACK=same as TASK-1.
INDEPENDENT_REVIEW_GATE=REQUIRED before any run.
```

## Explicitly out of scope

```text
NOT_IN_SCOPE (and forbidden by the diagnosis brief):
  * editing benchmark_r1.jsonl, or "fixing" the six CRLF-collapsed query_vi values
  * editing Phase1B / Phase1C / Phase2A fixtures or any source-plan digest expectation
  * editing the per-clue English authority, the q16 amendment or the OCR-B authority
  * weakening the semantic gate, skipping the six queries, disabling the accounting
    assertion, forcing a q17 OCR call, or turning authority_failure into raw_only
  * altering the q16 source, query types, K=4, top-K, arms, models or corpora
  * reverting or altering Fix A (27c6484) or Fix B (475bf8a) — both are production-
    correct and independently reviewed; the defect is in the harness's test double
  * implementing precompute, changing 2812 ms or 4891 MiB
  * copying, moving or deleting any corpus, model, Temp artifact, Recycle Bin item,
    data/tmp_gap12, or worktree
```

## Execution order and gates

```text
1. HUMAN AUTHORIZATION of this plan.
2. Separate implementation session: TASK-1, TASK-2, TASK-3 in one harness edit.
   Record before/after SHA-256 and the exact unified diff of the single file.
3. Separate independent-review session against that diff (see diagnosis §20).
4. Only after review APPROVE: semantic-only OFF + ON replay on the same machine,
   same recovered locked inputs, same models, no performance passes.
5. The run must meet the full success gate:
     QUERY_COUNT=25, CLUE_COUNT=41, P1B=P1C=P2A=0, Q16_STATUS=complete,
     Q16_CLUE_COUNT=3, Q16_N_EVENTS=3, ENGLISH_BINDINGS=41/41, TRANSLATOR_CALLS=0,
     Q17_OCR_CALLS=1, Q12_OCR_CALLS=0, ASR_CALLS=0, ACCOUNTING_MISMATCH_COUNT=0,
     FALSE_COMPLETE_COUNT=0, PRODUCTION_ORDER_MISMATCH_COUNT=0,
     PRODUCTION_IDENTITY_MISMATCH_COUNT=0, CANDIDATE_INVARIANTS=PASS,
     EVIDENCE_INVARIANTS=PASS.
6. Separate independent review of that PASS.
7. ONLY THEN may performance measurement be re-authorized.

PERFORMANCE_MEASUREMENT_AUTHORIZED=false
```
