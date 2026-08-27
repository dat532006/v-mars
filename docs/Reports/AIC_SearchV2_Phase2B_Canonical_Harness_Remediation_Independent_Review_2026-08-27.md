# AIC Search V2 — Phase 2B Canonical Harness Remediation Independent Review

Date: `2026-08-27`

Status: **APPROVE — SEMANTIC-ONLY REPLAY AUTHORIZED (performance still blocked)**

Mode: independent static review only. No Search route call, no semantic OFF replay,
no semantic ON replay, no single-query production probe, no corpus access, no model
inference, no 75-sample performance pass, no RSS promotion gate. The harness was not
modified. No production, test, fixture or authority file was modified.

Every number below was recomputed in this session. The implementation report was read
but was **not** used as evidence for any assertion.

---

## 1. Lineage

Each ancestry relationship was verified with `git log -1 --format='%H %P'`, not taken
from the prompt or the implementation report.

```text
956e447 -> 1d6810903d0fde4b21c7956742b01e3556289ad7  docs(aic): record corpus-free semantic invariant recomputation
1d68109 -> 22cc4309d1e120e95f160959fde6e35f5d5f0377  docs(aic): independently review bounded performance remediation
22cc430 -> 9b651aaac51d7ac09a19f55de5a8f88402a30ba5  docs(aic): decide Phase 2B latency architecture
9b651aa -> 110d76c1a4484b386a4ce987fa1c5a55f33eb4c3  docs(aic): record Phase 2B remeasurement semantic failure
110d76c -> 0d7247eb5047ae41fc6d4fe00db28cef46b8e852  docs(aic): diagnose Phase 2B semantic replay failure
0d7247e -> d840b9f05e585f91b7abb2047f6f12ed073d5770  docs(aic): record canonical harness remediation
```

```text
ANCESTOR_1D68109_OF_22CC430=true
ANCESTOR_22CC430_OF_9B651AA=true
ANCESTOR_9B651AA_OF_110D76C=true
ANCESTOR_110D76C_OF_0D7247E=true
ANCESTOR_0D7247E_OF_D840B9F=true
LINEAGE_VALID=true

IMPLEMENTATION_REPORT_SHA=d840b9f05e585f91b7abb2047f6f12ed073d5770
IMPLEMENTATION_BASE_SHA=0d7247eb5047ae41fc6d4fe00db28cef46b8e852
IMPLEMENTATION_REPORT_PARENT_VALID=true
```

Implementation commit content:

```text
git diff --name-status 0d7247e d840b9f
  A docs/Reports/AIC_SearchV2_Phase2B_Canonical_Harness_Remediation_Implementation_2026-08-27.md
  1 file changed, 344 insertions(+)

git log --oneline 0d7247e..d840b9f      -> exactly one commit
IMPLEMENTATION_REPO_DIFF_DOCS_ONLY=true
PRODUCTION_FILES_COMMITTED=0
TEST_FILES_COMMITTED=0
FIXTURE_FILES_COMMITTED=0
AUTHORITY_FILES_COMMITTED=0
```

The implementation worktree
`C:/Users/Admin/Code/AI Challenge-search-v2-canonical-harness-remediation` reports
`git status --porcelain=v2 --untracked-files=all` = **0 lines**, so the implementation
session also left no uncommitted production/test/fixture/authority edit behind.

Independent corroboration that the primary checkout was never used for the edit: the
primary V2 fingerprint recomputed at the start of this review is byte-identical to the
digest recorded at `12:27`/`12:30` on 2026-08-27, i.e. *before* the implementation
session ran at `15:20` (see §18).

## 2. Parent / amended harness identity

Both files were hashed in this session with `hashlib.sha256` over exact file bytes.

```text
PARENT_HARNESS_PATH=
  C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_canonical_harness_remediation_20260827/
    canonical_promotion_measure.parent_32c250e54f4d72b7a143244127b9c4a9cf9a9e10c34581578eb5ea7ff7f55bf9.py
PARENT_HARNESS_SHA256=32c250e54f4d72b7a143244127b9c4a9cf9a9e10c34581578eb5ea7ff7f55bf9
PARENT_HARNESS_BYTES=45621
PARENT_HARNESS_LINES=1086
PARENT_HARNESS_CRLF_COUNT=0
PARENT_HARNESS_IDENTITY_MATCH=true

AMENDED_HARNESS_PATH=
  C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_governance_remeasure_20260827T121723/
    canonical_promotion_measure.py
AMENDED_HARNESS_SHA256=e4250ef9ac6fbeece7be1bf7cd2a186405c89bf8f9f923f934ae83b5489f7207
AMENDED_HARNESS_BYTES=47467
AMENDED_HARNESS_LINES=1127
AMENDED_HARNESS_CRLF_COUNT=0
AMENDED_HARNESS_ENDS_WITH_NEWLINE=true
AMENDED_HARNESS_IDENTITY_MATCH=true
AMENDED_HARNESS_SYNTAX_COMPILE_OK=true
```

A full-tree scan of `%LOCALAPPDATA%\Temp` for any `.py` of exactly 45621 or 47467 bytes
found exactly **one** copy of each digest, at the two paths above — no shadow copies.

**Parent provenance is independently corroborated, not self-attested.** The preserved
parent was diffed against the untouched surviving original harness
(`…/aic_search_v2_phase2b_promotion_2937b91/promotion_measure.py`,
SHA-256 `ffb04d12dbecf53b32539a3f71cb291106966ff7f883310bbec35f8ca7d4905e`, 45621 bytes).
They differ by exactly one hunk and one line:

```diff
--- original_ffb04d12
+++ parent_32c250
@@ -22,7 +22,7 @@
-EXPECTED_HEAD = "2937b91e32ca538c1d24ef7c435c16c7b7db67d4"
+EXPECTED_HEAD = "9b651aaac51d7ac09a19f55de5a8f88402a30ba5"
```

## 3. Independently reconstructed diff

Produced in this session with `diff -u` (GNU diffutils, default context = 3) from the two
files hashed in §2. The implementation report's diff was **not** consulted.

```text
REVIEW_DIFF_SHA256=cedaa0a695ba5fa6ada687191f03bad5cc6b00e0934a5177fa7de2e3045d807f
REVIEW_DIFF_BYTES=3912

REVIEW_CHANGED_HUNK_COUNT=6
REVIEW_CHANGED_LINE_COUNT=49
REVIEW_ADDED_LINE_COUNT=45
REVIEW_DELETED_LINE_COUNT=4
IMPLEMENTATION_DIFF_COUNTS_MATCH=true     (claimed 6 / 49 / 45 / 4)
NET_LINE_DELTA=+41                        (1127 - 1086 = 45 - 4)
```

```diff
--- parent_32c250
+++ amended_e4250
@@ -137,6 +137,14 @@
         raise RuntimeError("English companion does not align 25/25")
     if benchmark[7]["query_vi"] != benchmark[13]["query_vi"]:
         raise RuntimeError("q8/q14 duplicate authority changed")
+    for query in benchmark:
+        companion = english[query["query_id"]]
+        canonical_source_text = companion["raw"]
+        canonical_source_sha256 = sha256_bytes(canonical_source_text.encode("utf-8"))
+        if canonical_source_sha256 != companion["source_sha256"]:
+            raise RuntimeError(f"canonical source SHA mismatch: {query['query_id']}")
+        query["canonical_source_text"] = canonical_source_text
+        query["canonical_source_sha256"] = canonical_source_sha256
     if sha256_file(benchmark_path) != EXPECTED_QUERY_SHA256:
         raise RuntimeError("working benchmark bytes differ from locked authority")
     if sha256_file(english_path) != EXPECTED_ENGLISH_SHA256:
@@ -362,9 +370,12 @@
             }
         )
 
-    def capturing_visual(request: Any):
+    def capturing_visual(request: Any, *, embedding_cache: Any = None):
         try:
-            result = original_visual(request)
+            result = original_visual(
+                request,
+                embedding_cache=embedding_cache,
+            )
         except BaseException as exc:
             record_request(request, "visual", error=exc)
             raise
@@ -380,6 +391,31 @@
         record_request(request, "ocr", result=result)
         return result
 
+    import inspect
+
+    def callable_signature_without_annotations(fn: Any) -> inspect.Signature:
+        signature = inspect.signature(fn)
+        parameters = [
+            parameter.replace(annotation=inspect.Parameter.empty)
+            for parameter in signature.parameters.values()
+        ]
+        return signature.replace(
+            parameters=parameters,
+            return_annotation=inspect.Signature.empty,
+        )
+
+    for name, original, replacement in (
+        ("_search_v2_visual_channel", original_visual, capturing_visual),
+        ("_search_v2_ocr_channel", original_ocr, capturing_ocr),
+    ):
+        original_signature = callable_signature_without_annotations(original)
+        replacement_signature = callable_signature_without_annotations(replacement)
+        if replacement_signature != original_signature:
+            raise RuntimeError(
+                f"harness observer signature drifted from {name}: "
+                f"{replacement_signature} != {original_signature}"
+            )
+
     service.search = capturing_search  # type: ignore[method-assign]
     service.search_v2_sidecar = capturing_sidecar  # type: ignore[method-assign]
     service._search_v2_visual_channel = capturing_visual  # type: ignore[method-assign]
@@ -402,7 +438,7 @@
     return build_search_v2_pipeline(
         query_id=query["query_id"],
         query_type=query["type"],
-        source_text=query["query_vi"],
+        source_text=query["canonical_source_text"],
     )
 
 
@@ -414,6 +450,11 @@
         "query_en": english[query["query_id"]]["query_en"],
         "query_id": query["query_id"],
         "query_type": query["type"],
+        "semantic_source": {
+            "query_id": query["query_id"],
+            "text": query["canonical_source_text"],
+            "text_sha256": query["canonical_source_sha256"],
+        },
         "arms": list(EXPECTED_ARMS),
         "k": 3,
         "top": 100,
@@ -512,7 +553,7 @@
     )
     if p1b is not None:
         p1b_match = p1b_match and (
-            query["query_vi"] == p1b["exact_source_text"]
+            query["canonical_source_text"] == p1b["exact_source_text"]
             and query["type"] == p1b["input_query_type"]
             and source["base_plan"]["source_sha256"] == p1b["source_sha256"]
             and source["status"] == p1b["expected_plan_status"]
```

### 3.1 AST-level corroboration of "nothing else changed"

Independent of the textual diff, every top-level definition and every nested definition
was extracted by `ast` and hashed. Module-level statements (all constants) were extracted
and hashed as one blob.

```text
TOTAL_DEFS_PARENT=38
TOTAL_DEFS_AMENDED=39           (+1 = callable_signature_without_annotations)
BYTE_IDENTICAL_DEFS=32
CHANGED_DEFS=load_queries, install_route, install_route.capturing_visual,
             authoritative_pipeline, build_request, pipeline_authority_observation
ADDED_DEFS=install_route.callable_signature_without_annotations
REMOVED_DEFS=<none>
TOP_LEVEL_DEF_NAMES_EQUAL=true
MODULE_LEVEL_STATEMENTS_IDENTICAL=true
```

Byte-identical (unchanged) top-level definitions include every gate and every
measurement primitive: `validate_off`, `validate_on`, `run_query`, `timing_summary`,
`reduced_timing`, `nearest_rank`, `sidecar_summary`, `production_results`,
`production_identity`, `RssSampler`, `assert_pinned_worktree`, `machine_state`,
`command_run`, `parser`, `main`, `canonical_bytes`, `sha256_bytes`, `sha256_file`,
`write_json_new`, `write_jsonl_new`, `run_git`, `load_jsonl_from_git`.

## 4. Hunk classification

| HUNK_ID | LINES (amended) | CATEGORY | AUTHORIZED | RATIONALE |
|---|---|---|---|---|
| H1 | 140–147 (+8/−0) | `RC1_SOURCE_RESOLUTION` | true | Resolves the query-id-bound canonical semantic source from `english[query_id]["raw"]` and hard-verifies it against the frozen `source_sha256`. Matches Plan TASK-1 step 1 verbatim, including the mandated placement after the 25/25 alignment checks and before the `sha256_file()` authority checks. The SHA check is the RC1 recurrence guard the plan designates ("needs nothing further"), inseparable from the resolution itself. |
| H2 | 373–379 (+5/−2) | `RC2_VISUAL_WRAPPER_SIGNATURE` | true | Adds the production keyword-only `embedding_cache` to the observer and forwards it unchanged. Matches Plan TASK-2; the call is formatted over three lines instead of one, which is formatting only. |
| H3 | 394–418 (+25/−0) | `RC2_SIGNATURE_GUARD` | true | Annotation-normalized exact signature equality between both replacement observers and their bound production methods, raising before any wrapper assignment. Matches Plan TASK-3 under the Human Authorization Delta `EXACT_EQUALITY_AFTER_REMOVING_ANNOTATIONS_ONLY`. |
| H4 | 441 (+1/−1) | `RC1_SOURCE_RESOLUTION` | true | `authoritative_pipeline()` semantic input switched from the legacy display field to the canonical source. Plan TASK-1 step 2 verbatim. |
| H5 | 453–457 (+5/−0) | `RC1_REQUEST_ENVELOPE` | true | Adds the production `semantic_source` envelope to `build_request()` kwargs, unconditionally. Plan TASK-1 step 3 verbatim. |
| H6 | 556 (+1/−1) | `RC1_AUTHORITY_OBSERVATION` | true | P1B direct-review branch compares the canonical source against `p1b["exact_source_text"]`. Plan TASK-1 step 4 verbatim. |

```text
UNAUTHORIZED_HUNK_COUNT=0
```

No hunk falls outside the five authorized categories, and no hunk mixes categories.

## 5. RC1 review — source of truth

Amended `load_queries()` (harness lines 140–147):

```python
for query in benchmark:
    companion = english[query["query_id"]]
    canonical_source_text = companion["raw"]
    canonical_source_sha256 = sha256_bytes(canonical_source_text.encode("utf-8"))
    if canonical_source_sha256 != companion["source_sha256"]:
        raise RuntimeError(f"canonical source SHA mismatch: {query['query_id']}")
    query["canonical_source_text"] = canonical_source_text
    query["canonical_source_sha256"] = canonical_source_sha256
```

```text
CANONICAL_SOURCE_FROM_ENGLISH_RAW=true          # english[query["query_id"]]["raw"], no other source
CANONICAL_SOURCE_SHA_EXACT_CHECK=true           # sha256(text.encode("utf-8")) vs companion["source_sha256"], hard RuntimeError
CANONICAL_SOURCE_NORMALIZATION_PRESENT=false
CANONICAL_SOURCE_FALLBACK_TO_QUERY_VI_PRESENT=false
```

Absence of normalization was verified by reading the full hunk and by grep over the
whole amended file: no `.strip(`, `.replace(`, `.splitlines(`, `.split(`, `"\n".join`,
`unicodedata`, `NFC`, `NFD`, or `\r\n` handling exists on any canonical-source path, and
there is no `or query["query_vi"]`, `get("raw", …)` or `try/except KeyError` fallback.

### 5.1 Independent data verification (read-only, no Search)

Recomputed from the pinned authority blobs at `9b651aa`:

```text
CANONICAL_SHA_SELFCHECK_PASS_COUNT=25/25        # the new guard will not spuriously abort the replay
P1C_SOURCE_TEXT_EQUALS_CANONICAL_RAW=25/25      # english.raw == phase1c.source_text
RAW_EQUALS_QUERY_VI_COUNT=19
RAW_DIFFERS_FROM_QUERY_VI=
  query-p1-6-kis, query-p1-7-kis, query-p1-8-kis,
  query-p1-14-kis, query-p1-16-trake, query-p1-23-kis      (6 — exactly the failed run's authority_failure set)
```

The six divergent IDs recomputed here match, one-for-one, the
`AUTHORITY_FAILURE_QUERY_IDS` recorded in the failed run's
`semantic_on/semantic_gate.json` (`{"authority_failure": 6, "raw_only": 19}`,
`CANONICAL_SEMANTIC_SOURCE_IDENTITY_MISMATCH=6`). RC1 is confirmed independently of the
diagnosis document.

### 5.2 H6 strengthens rather than relaxes the P1B gate

Recomputed over the 11 `current_year_core_candidate` P1B rows:

```text
P1B_MATCH_WITH_QUERY_VI        = 9/11    (q8 and q16 fail — the observed failure)
P1B_MATCH_WITH_CANONICAL_RAW   = 11/11
```

`RC1_CORRECT=true`, `RC1_RECURRENCE_GUARD_CORRECT=true`.

## 6. `query_vi` preservation

`build_request()` kwargs keys, extracted by AST from both files:

```text
KWARGS_PARENT  = [query_vi, query_en, query_id, query_type, arms, k, top, chunking,
                  chunking_profile, allow_nmt, max_slots_per_video, experimental_ocr,
                  experimental_search_v2]
KWARGS_AMENDED = [query_vi, query_en, query_id, query_type, semantic_source, arms, k, top,
                  chunking, chunking_profile, allow_nmt, max_slots_per_video,
                  experimental_ocr, experimental_search_v2]
```

Exactly one key added; every other key, its order and its value expression are unchanged.
`"query_vi": query["query_vi"]` is still read straight from the benchmark authority, and
the only two other `query_vi` reads in the harness (`record_request` at line 358–359 and
the `run_query` row at line 657) are inside byte-identical functions.

```text
REQUEST_QUERY_VI_STILL_BENCHMARK_BYTES=true
QUERY_VI_REWRITTEN=false
QUERY_VI_PRESERVED=true
```

**Why this matters.** `query_vi` is the legacy display/retrieval field: it feeds the
legacy fused route (`service.search(query_vi=…)`), the response `snapshot_id`, and — for
q16 — the frozen legacy TRAKE baseline. The ON-arm gate `validate_on` proves Search V2
neutrality by comparing each ON row's `production_results_sha256` and
`production_identity_sha256` against the corresponding OFF row. If the harness had
rewritten `query_vi` to the canonical text, the legacy baseline itself would have moved
and that comparison would no longer test anything. Keeping `query_vi` on benchmark bytes
while routing the semantic plan through `semantic_source` is exactly the separation the
production model documents (`backend/api/aic_models.py`: the envelope "prevents benchmark
whitespace policy from silently changing semantic-plan identity"). It also keeps any
future sidecar source-identity drift observable instead of masked.

## 7. `semantic_source` envelope review

The envelope is set in the base `kwargs` literal, before and independent of the TRAKE
branch, which only performs `kwargs.update(events_vi=…, events_en=…, n_events=…)`.

```text
SEMANTIC_SOURCE_PRESENT_FOR_ALL_REQUESTS=true    # unconditional; no if/else, no per-query exception
SEMANTIC_SOURCE_QUERY_ID_BOUND=true              # "query_id": query["query_id"]
SEMANTIC_SOURCE_TEXT_EXACT=true                  # query["canonical_source_text"], verbatim
SEMANTIC_SOURCE_SHA_EXACT=true                   # query["canonical_source_sha256"], the digest verified at load
SEMANTIC_SOURCE_Q16_SPECIAL_BYPASS=false
SEMANTIC_SOURCE_CORRECT=true
```

The envelope matches the production contract exactly. At `9b651aa`:

```python
class AicSemanticSource(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query_id: str = Field(..., min_length=1, max_length=MAX_QUERY_ID_CHARS)   # 64
    text: str = Field(..., min_length=1, max_length=MAX_QUERY_CHARS)          # 4000
    text_sha256: str = Field(..., pattern=r"^[0-9a-f]{64}$")
    # model_validator: sha256(text.encode("utf-8")) must equal text_sha256
# AicSearchRequest model_validator: semantic_source.query_id must equal query_id
```

Three keys, no more, no fewer — `extra="forbid"` would reject any surplus key, and the
longest canonical source is 503 codepoints, far inside the 4000 ceiling. The digest is
therefore verified three times before it can influence a plan: harness load, pydantic
validator, and `require_current_year_source_identity`.

## 8. q16 / TRAKE review

The TRAKE `if query["type"] == "trake":` block inside `build_request` was extracted by AST
from both files and hashed:

```text
TRAKE_BLOCK_SHA256_PARENT =de45e1ab04d2a09d…
TRAKE_BLOCK_SHA256_AMENDED=de45e1ab04d2a09d…
TRAKE_BLOCK_LINES=40
TRAKE_BRANCH_CHANGED=false            # byte-identical
Q16_QUERY_TYPE_CHANGED=false          # still query["type"] == "trake"
Q16_EVENTS_SOURCE_CHANGED=false       # still frozen Phase1C source_text + PerClueEnglishResolver
Q16_QUERY_VI_REWRITTEN=false
Q16_SEMANTIC_SOURCE_COMMON_PATH=true  # inherits the base kwargs envelope; kwargs.update() adds only the three event keys
TRAKE_UNCHANGED=true
```

`n_events=len(events_vi)` is unchanged, and `events_vi` still derives from the frozen
Phase1C plan. Independently recomputed from the pinned fixture:

```text
Q16_P1C_QUERY_TYPE=trake
Q16_CLUE_INTENT_COUNT=3        clue ids: sem-001, sem-002, sem-003   -> n_events=3
TOTAL_CLUE_INTENTS_ACROSS_25=41                                      -> the gate's CLUE_COUNT=41
Q16_P1C_SOURCE_SHA256=637623310fdd62b7b927cfa2c71e84fecb31a383c7b6270584662a995bd3f075
```

And from the failed run's own artifact (`semantic_on/warmup_replay.jsonl`), q16 still
carries `query_type=trake`, `query_ordinal=16`,
`query_vi_sha256=710b61e475b326677880718b7d38a3761eee56feeb81603e1db2c85fef304dfe`
(the benchmark bytes) — the value the amended harness continues to send unchanged.

## 9. RC2 review — visual wrapper

Production contract at the pinned runtime, read from
`git show 9b651aa:backend/aic/service.py`:

```python
def _search_v2_visual_channel(self, request, *, embedding_cache=None):   # line 1162
def _search_v2_ocr_channel(self, request):                               # line 1201
...
    return self._search_v2_visual_channel(request, embedding_cache=embedding_cache)  # line 1375
```

Amended wrapper:

```python
def capturing_visual(request: Any, *, embedding_cache: Any = None):
    try:
        result = original_visual(
            request,
            embedding_cache=embedding_cache,
        )
    ...
```

```text
CAPTURING_VISUAL_ACCEPTS_EMBEDDING_CACHE=true
EMBEDDING_CACHE_KEYWORD_ONLY=true         # declared after `*`
EMBEDDING_CACHE_DEFAULT_NONE=true
EMBEDDING_CACHE_FORWARDED_UNCHANGED=true
HARNESS_CREATES_CACHE=false
HARNESS_REPLACES_CACHE=false
HARNESS_DISCARDS_CACHE=false
RC2_CORRECT=true
```

`grep -n embedding_cache amended.py` returns exactly **two** lines — the parameter
declaration and the forwarding keyword. There is no construction, copy, `dict(`,
`is None` branch, truthiness test, module-level or closure-level cache, and no
`inspect` call anywhere on the request path. `record_request` still fires on both the
success and the `BaseException` path, so `native_call_started` accounting stays
observable exactly as before.

## 10. OCR observer review

`install_route.capturing_ocr` was extracted by AST from both files and hashed:

```text
CAPTURING_OCR_SHA256_PARENT =d39269aa905d4007…
CAPTURING_OCR_SHA256_AMENDED=d39269aa905d4007…
CAPTURING_OCR_BYTE_IDENTICAL_TO_PARENT=true
OCR_WRAPPER_UNCHANGED=true
```

The other three observers are also byte-identical: `capturing_search`
(`058340bd3f1be2c9…`), `capturing_sidecar` (`9d67e85922e60866…`), `record_request`
(`80e7499313017b6b…`).

## 11. Signature normalization policy

```text
SIGNATURE_POLICY=EXACT_EQUALITY_AFTER_REMOVING_ANNOTATIONS_ONLY
```

The helper calls `inspect.signature(fn)`, rebuilds each `Parameter` with
`annotation=inspect.Parameter.empty`, and rebuilds the `Signature` with
`return_annotation=inspect.Signature.empty`. `Parameter.replace` touches nothing else,
and `Signature.__eq__` compares names, order, kinds and defaults exactly.

Verified by direct structural test on a deliberately complex signature
(`(a, b=2, /, c=3, *args, d, e=5, **kw)` versus the same signature fully annotated):

```text
SIGNATURE_HELPER_REMOVES_PARAMETER_ANNOTATIONS_ONLY=true
SIGNATURE_HELPER_REMOVES_RETURN_ANNOTATION_ONLY=true
PARAMETER_NAMES_PRESERVED=true
PARAMETER_ORDER_PRESERVED=true
PARAMETER_KINDS_PRESERVED=true       (2 POSITIONAL_ONLY, VAR_POSITIONAL, 2 KEYWORD_ONLY, VAR_KEYWORD all preserved)
PARAMETER_DEFAULTS_PRESERVED=true
VARARGS_STRUCTURE_PRESERVED=true
LOOSE_COMPATIBILITY_LOGIC_PRESENT=false
COMPLEX_NORMALIZE_IS_IDENTITY_ON_UNANNOTATED=true
```

There is no `try/except`, no subset test, no `len(parameters) >=`, no name-only
comparison, no `Signature.bind` probe — the only operation is exact `Signature` equality
after annotation erasure.

### 11.1 Observed signatures

Obtained by importing the pinned runtime snapshot (`git archive 9b651aa backend`,
`service.py` SHA-256 `1abadcfe0190cf4225af268ce8b91e976b2460242cb6e9e37aae5705282453c0`)
and taking genuinely **bound** methods via `AicSearchService.__new__` — `__init__` was
never called, so no model, corpus, index or DB was touched, and no Search ran. The
replacement observers were exec'd from the amended harness source in an isolated
namespace.

```text
PROD_VISUAL_IS_BOUND=true
PROD_OCR_IS_BOUND=true

DIRECT_VISUAL_SIGNATURE_PRODUCTION =(request, *, embedding_cache=None)
DIRECT_VISUAL_SIGNATURE_REPLACEMENT=(request: Any, *, embedding_cache: Any = None)
DIRECT_VISUAL_SIGNATURE_EQUAL=false

DIRECT_OCR_SIGNATURE_PRODUCTION =(request)
DIRECT_OCR_SIGNATURE_REPLACEMENT=(request: Any)
DIRECT_OCR_SIGNATURE_EQUAL=false

VISUAL_NORMALIZED_PRODUCTION_SIGNATURE =(request, *, embedding_cache=None)
VISUAL_NORMALIZED_REPLACEMENT_SIGNATURE=(request, *, embedding_cache=None)
VISUAL_NORMALIZED_SIGNATURE_EQUAL=true

OCR_NORMALIZED_PRODUCTION_SIGNATURE =(request)
OCR_NORMALIZED_REPLACEMENT_SIGNATURE=(request)
OCR_NORMALIZED_SIGNATURE_EQUAL=true

SIGNATURE_DIFFERENCE_CAUSE=ANNOTATIONS_ONLY
```

This also confirms the guard cannot block the authorized replay: the only residual
difference on both channels is annotations, which the authorized policy erases.

## 12. Adversarial signature tests

Scratch-only local functions, no Search, no production instantiation. The guard's own
helper (exec'd verbatim from the amended harness) was applied to a production-shaped
baseline `def prod_visual(request, *, embedding_cache=None)`.

| case | drift | result |
|---|---|---|
| F | annotation-only difference | `ANNOTATION_ONLY_DIFFERENCE_ACCEPTED=true` |
| A | `(request)` — missing `embedding_cache` | `MISSING_PARAMETER_REJECTED=true` |
| B | `(request, embedding_cache=None)` — keyword-only → positional-or-keyword | `PARAMETER_KIND_DRIFT_REJECTED=true` |
| C | `(request, *, embedding_cache=True)` — default drift | `DEFAULT_DRIFT_REJECTED=true` |
| D | `(request, *, cache=None)` — name drift | `PARAMETER_NAME_DRIFT_REJECTED=true` |
| E | `(request, *, embedding_cache=None, **kwargs)` | `EXTRA_KWARGS_REJECTED=true` |
| + | `(request, *args, embedding_cache=None)` | `EXTRA_VARARGS_REJECTED=true` |
| + | `(request_obj, *, embedding_cache=None)` | `FIRST_PARAM_NAME_DRIFT_REJECTED=true` |
| + | OCR baseline vs a visual-shaped replacement | `OCR_EXTRA_PARAM_VS_OCR_PROD_REJECTED=true` |
| + | OCR annotation-only | `OCR_ANNOTATION_ONLY_ACCEPTED=true` |
| + | **the parent harness's `capturing_visual(request: Any)`** | `PARENT_WRAPPER_REJECTED_BY_GUARD=true` |

```text
ALL_ADVERSARIAL_CASES_PASS=true
RC2_RECURRENCE_GUARD_CORRECT=true
RECURRENCE_GUARDS_CORRECT=true
```

The last row is the decisive regression proof: the exact defect that produced 19
`REQUIRED_VISUAL_RUNTIME_FAILURE` rows would now be a hard, immediate,
pre-measurement failure instead of a silent wrong measurement.

### 12.1 Fail-fast location

```text
install_route():
  line 890 (main)  route = install_route(worktree)
  line 901 (main)  first run_query(...)

  ...capturing_visual / capturing_ocr defined
  lines 394-405    callable_signature_without_annotations helper
  lines 407-417    signature guard loop -> raise RuntimeError
  line 419         service.search                   = capturing_search
  line 420         service.search_v2_sidecar        = capturing_sidecar
  line 421         service._search_v2_visual_channel = capturing_visual
  line 422         service._search_v2_ocr_channel   = capturing_ocr
  line 423         aic_routes.set_service(service)
```

```text
SIGNATURE_GUARD_BEFORE_MONKEYPATCH_ASSIGNMENT=true    # precedes ALL FOUR assignments and set_service
SIGNATURE_GUARD_BEFORE_QUERY_EXECUTION=true           # install_route at 890, first run_query at 901
PARTIAL_PATCH_POSSIBLE_ON_GUARD_FAILURE=false         # nothing is assigned before the guard; the service is unmutated when it raises
GUARD_MUTATES_SERVICE=false
```

## 13. Constant / protocol freeze

`MODULE_LEVEL_STATEMENTS_IDENTICAL=true` (§3.1) proves every module-level constant is
byte-identical. Recomputed values:

```text
EXPECTED_HEAD_UNCHANGED=true             9b651aaac51d7ac09a19f55de5a8f88402a30ba5
EXPECTED_QUERY_BLOB_UNCHANGED=true       38c3f34aaaf9c29ca5a53dee8e21ed2b84df3e75
EXPECTED_QUERY_SHA256_UNCHANGED=true     615331ba50d3172ab6a029141441a15bb4c5ba33b7733390b67a285cdb425563
EXPECTED_ENGLISH_BLOB_UNCHANGED=true     84f7ebc6cca59a86d46aa14fb270227a404c6f69
EXPECTED_ENGLISH_SHA256_UNCHANGED=true   20eee212d55df3d968030eb17fcffa724051093dedbd452fe687062d0170245f
EXPECTED_ARMS_UNCHANGED=true             ("arm1", "arm2", "arm3")
P95_CEILING_UNCHANGED=true               P95_CEILING_MS = 2812.0
RSS_CEILING_UNCHANGED=true               RSS_CEILING_MIB = 4891.0 ; RSS_CEILING_BYTES = 5_128_585_216
SCHEMA_UNCHANGED=true                    aic-search-v2-phase2b-promotion-measurement-v1
CONSTANTS_UNCHANGED=true
```

Methodology items, each inside a byte-identical definition:

```text
k=3 / top=100 / chunking=None / chunking_profile=None / allow_nmt=False /
max_slots_per_video=None / experimental_ocr=False / experimental_search_v2=<arm flag>
                                        -> build_request kwargs, values unchanged (§6)
clock                                   -> time.perf_counter_ns, run_query/RssSampler   IDENTICAL
warmup count = 1                        -> main ("warmup_passes": 1)                    IDENTICAL
measured passes                         -> parser default 3, choices range(0,101)       IDENTICAL
source ordering                         -> load_queries sort by int(row["n"]); ids list IDENTICAL
nearest-rank percentile                 -> nearest_rank / timing_summary                IDENTICAL
retry / exclusion behaviour             -> run_query, main (no retry, no exclusion)     IDENTICAL
route call                              -> run_query -> aic_routes.aic_search           IDENTICAL
RSS process scope                       -> psutil.Process(os.getpid())                  IDENTICAL
RSS sampling interval                   -> RssSampler(interval_ms=50)                   IDENTICAL
timeout policy                          -> request timeouts untouched; no harness timeout added
METHODOLOGY_UNCHANGED=true
```

## 14. Semantic gate preservation

`validate_off` and `validate_on` are byte-identical to the parent, so no gate could have
been removed or relaxed. Presence was re-confirmed by direct read:

```text
OFF gate  : sidecar absent (all 25), sidecar_invocation_count == 0, native_requests empty,
            legacy_route_invocation_count == 1, resolver not loaded
ON gate   : P1B/P1C/P2A authority checks              lines 526/540 + pipeline_authority_observation
            translator fallback == 0                  lines 793-796
            production order equality                 lines 740, 797-798
            production identity equality              lines 741-742, 799-800
            usage accounting                          lines 731, 801-802
            false-complete detection                  lines 737, 803-804
            evidence lineage                          lines 745, 754, 805-806
            candidate invariants                      lines 755-766, 807-808
            visual contract                           lines 767-784, 809-810
            q17 OCR == 1                              lines 811-812
            q12 OCR == 0                              lines 813-814
            production_order_replaced == false        lines 785-786
            early_modality_intersection_used == false lines 787-788
            phase3_fusion_applied == false            lines 789-790
            asr_runtime_call_count == 0               lines 791-792
```

AST-level control-flow census over the whole file:

```text
parent : RAISE=21  ASSERT=1  IF=64
amended: RAISE=23  ASSERT=1  IF=66
delta  : +2 RAISE (RC1 SHA guard, RC2 signature guard), +2 IF (the same two guards)

ASSERTION_REMOVED_COUNT=0
ASSERTION_RELAXED_COUNT=0
QUERY_SKIP_ADDED=false        # no continue/skip/exclusion added; all 25 still executed in source order
FAILURE_SUPPRESSION_ADDED=false   # no try/except added around any gate; no failure downgraded
```

The single comparand change in H6 is a **tightening**, proven numerically in §5.2
(9/11 → 11/11 under frozen authority).

`pipeline_authority_observation` was read in full: `source_sha256`, `status`, `raw_only`,
`warnings`, `input_query_type`, the source-plan digest contract, the entire P1C block and
the entire P2A block (clue work items, usage upper bounds, budget/capability digests) are
all preserved verbatim.

```text
P1B_SOURCE_CHECK_FIXED=true
P1B_OTHER_CHECK_REMOVED=false
P1B_OTHER_CHECK_RELAXED=false
AUTHORITATIVE_PIPELINE_USES_CANONICAL_SOURCE=true
AUTHORITATIVE_PIPELINE_OTHER_BEHAVIOR_CHANGED=false   # query_id and query_type untouched
```

## 15. Methodology preservation

Covered by §13. In addition, the added keys `canonical_source_text` /
`canonical_source_sha256` are harness-internal only: every read of the mutated `query`
dict was enumerated (`grep -n 'query\['`, 30 sites), and no site serializes the dict.
Artifacts are built from explicitly named fields (`query_id`, `query_ordinal`,
`query_type`, `query_vi_sha256`), all inside byte-identical functions, so no recorded
digest, JSONL row or summary changes shape.

## 16. Float-noise non-change

```text
grep -n "score" amended.py            -> 0 matches
grep -n "evidence_bytes" amended.py   -> lines 706, 727, 825 only
```

Lines 706/727/825 are the pre-existing aggregation and reporting of `evidence_bytes`
inside byte-identical functions; `evidence_bytes` is summed and written to the summary,
never compared. `evidence[].score` is not referenced anywhere in the harness.

```text
FLOAT_SCORE_EXACT_GATE_ADDED=false
EVIDENCE_BYTES_EXACT_GATE_ADDED=false
```

The diagnosis's explicit instruction ("Do NOT add an exact-equality assertion on score or
evidence_bytes in any future gate tightening") was honoured.

## 17. Production-behaviour neutrality

```text
MEASUREMENT_OBSERVER_CHANGES_PRODUCTION_BEHAVIOR=false
```

Evidence, item by item:

* **Input semantics.** The only new input is `semantic_source`, which is a first-class
  production field on `AicSearchRequest` (introduced by `d22113b`, independently reviewed
  at `9e5031d`). Supplying it is the documented caller contract, not a harness override.
  `query_vi`, `query_en`, `query_id`, `query_type`, `arms`, `k=3`, `top=100`, `chunking`,
  `allow_nmt`, `max_slots_per_video`, `experimental_ocr` and `experimental_search_v2` are
  bit-for-bit unchanged.
* **OFF arm is provably inert.** `backend/aic/service.py:1560-1571` reads
  `semantic_source_text` **only** inside `if enable_search_v2:`; `backend/api/aic_routes.py:310-319`
  reads `request.semantic_source` **only** inside `if request.experimental_search_v2:`.
  With the flag off the value is never touched, so the frozen legacy baseline and the
  OFF/ON production-order and production-identity comparisons remain valid.
* **Embedding cache.** Forwarded by reference, unchanged; the harness never constructs,
  replaces, copies, inspects or drops it (§9). Fix B's behaviour under measurement is
  production behaviour.
* **Untouched by construction** (byte-identical code paths): native scheduling and
  admission, worker slots, K, top-K, arms, timeouts, candidate ranking, evidence
  construction, OCR planning, ASR planning, fusion, and the legacy baseline route.
* **Guard is a pure precondition.** It only reads signatures and raises; it assigns
  nothing and runs before any query. It can turn a silent wrong measurement into a hard
  failure — it can never make a failing gate pass.

## 18. Primary / data safety

The canonical `PRIMARY_WORKTREE_FINGERPRINT_V2` (schema_version 2) was recomputed in this
session with a read-only tool, before and after all review work including the docs-only
commit.

```text
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_AFTER =c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_RECORD_COUNT=9216
PRIMARY_RACY_COUNT=0
PRIMARY_STABLE=true
PRIMARY_GIT_STDERR_BYTES=0
```

The AFTER value above was recomputed once all review work was complete. The docs-only
review commit lands in a separate worktree
(`C:/Users/Admin/Code/AI Challenge-search-v2-canonical-harness-review`) on branch
`codex/search-v2-phase2b-canonical-harness-independent-review`, so the primary working
tree is never written; a third recomputation after that commit returns the same digest
and is recorded in the session's final output block.

`PRIMARY_V2_BEFORE` equals the expected historical stable digest exactly, which also
proves the implementation session wrote nothing into the primary checkout.

Load-bearing artifacts — all verified present and unmodified, none edited, moved or
deleted by this review:

```text
PRESENT  parent harness            32c250e5…  (45621 B)
PRESENT  amended harness           e4250ef9…  (47467 B)
PRESENT  surviving original        ffb04d12dbecf53b32539a3f71cb291106966ff7f883310bbec35f8ca7d4905e (45621 B)
PRESENT  last-known-PASS replay    1c480f99d67049cb48ce982d36b88a60cd827e360c3097dffb24a65f6b4fed35 (46335 B)
PRESENT  failed semantic artifacts …/governance_remeasure_20260827T121723/artifacts/semantic_{off,on}
PRESENT  diagnosis artifacts       …/297dbecb-…/scratchpad
PRESENT  recovered runtime root / Phase0B artifacts / data/tmp_gap12
NO_CLEANUP_PERFORMED=true
USER_FILES_DELETED=false
```

All review scratch (parent/amended copies, diff, AST tools, runtime snapshot, adversarial
tests) lives in this session's scratchpad only. The runtime snapshot was produced with
`git archive` (read-only) and imported with `PYTHONDONTWRITEBYTECODE=1`.

```text
SEARCH_EXECUTED=false
SEMANTIC_REPLAY_EXECUTED=false
PERFORMANCE_MEASUREMENT_EXECUTED=false
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
FIXTURES_CHANGED=false
AUTHORITIES_CHANGED=false
CANONICAL_HARNESS_CHANGED_BY_REVIEW=false
```

## 19. Findings

```text
REVIEW_FINDING_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=0
```

No defect was found. Three non-blocking observations are recorded for the record; none
requires or authorizes a change.

**O-1 — the signature guard covers the two channel observers only.**
`capturing_search` and `capturing_sidecar` are not signature-checked. This is correct
scope: TASK-3 authorizes exactly the two channel observers, both of these wrappers take
`**kwargs`, and every call site at the pinned runtime passes keywords only —
`search_v2_sidecar` at `service.py:1566` and `aic_routes.py:312`, `search` at
`aic_routes.py:379` — so no equivalent recurrence exposure exists today. Extending the
guard would be unauthorized scope creep.

**O-2 — TASK-2's forwarding call is formatted over three lines instead of one.**
`original_visual(request, embedding_cache=embedding_cache,)` split across lines accounts
for +2 of the 45 added lines relative to the plan's literal text. No semantic difference.

**O-3 — TASK-3 implements the Human Authorization Delta, not the plan's literal code.**
The plan's literal `inspect.signature(replacement) != inspect.signature(original)` would
have raised on **every** run (annotations always differ — proven in §11.1,
`DIRECT_*_SIGNATURE_EQUAL=false` on both channels) and would have hard-blocked the
authorized replay. The implementation applies the human-authorized
`EXACT_EQUALITY_AFTER_REMOVING_ANNOTATIONS_ONLY` policy, which is both correct and
necessary, and which §12 proves rejects every real drift class.

## 20. Verdict

```text
PARENT_HARNESS_IDENTITY_MATCH=true
AMENDED_HARNESS_IDENTITY_MATCH=true
UNAUTHORIZED_HUNK_COUNT=0
RC1_CORRECT=true
RC2_CORRECT=true
RECURRENCE_GUARDS_CORRECT=true
QUERY_VI_PRESERVED=true
SEMANTIC_SOURCE_CORRECT=true
TRAKE_UNCHANGED=true
OCR_WRAPPER_UNCHANGED=true
CONSTANTS_UNCHANGED=true
METHODOLOGY_UNCHANGED=true
ASSERTION_REMOVED_COUNT=0
ASSERTION_RELAXED_COUNT=0
MEASUREMENT_OBSERVER_CHANGES_PRODUCTION_BEHAVIOR=false
PRIMARY_SAFETY_PASS=true

REVIEW_VERDICT=APPROVE
```

## 21. Exact next authorization

```text
SEMANTIC_ONLY_REPLAY_AUTHORIZED=true
```

Approval authorizes **one** next separate session to execute, and nothing else:

* semantic-only **OFF** replay, then semantic-only **ON** replay;
* against the exact recovered locked runtime inputs;
* against the current canonical runtime pinned at `EXPECTED_HEAD=9b651aa`;
* with the amended harness at SHA-256
  `e4250ef9ac6fbeece7be1bf7cd2a186405c89bf8f9f923f934ae83b5489f7207` — unmodified;
* on the same machine and environment;
* with `--measured-passes 0`.

Expected success gate (from the authorized plan, unchanged by this review):

```text
QUERY_COUNT=25, CLUE_COUNT=41, P1B=P1C=P2A=0, Q16_STATUS=complete, Q16_CLUE_COUNT=3,
Q16_N_EVENTS=3, ENGLISH_BINDINGS=41/41, TRANSLATOR_CALLS=0, Q17_OCR_CALLS=1,
Q12_OCR_CALLS=0, ASR_CALLS=0, ACCOUNTING_MISMATCH_COUNT=0, FALSE_COMPLETE_COUNT=0,
PRODUCTION_ORDER_MISMATCH_COUNT=0, PRODUCTION_IDENTITY_MISMATCH_COUNT=0,
CANDIDATE_INVARIANTS=PASS, EVIDENCE_INVARIANTS=PASS
```

It does **not** authorize:

```text
PERFORMANCE_MEASUREMENT_AUTHORIZED=false     # no 75-sample benchmark, no RSS promotion gate
LATENCY_GOVERNANCE_DECISION_AUTHORIZED=false # no Human Latency Decision Sheet
CEILING_CHANGE_AUTHORIZED=false              # 2812.0 ms and 4891.0 MiB stay frozen
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE3_AUTHORIZED=false
```

Performance measurement remains blocked until the semantic PASS itself is independently
reviewed in a further separate session.
