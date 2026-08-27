# AIC Search V2 — Phase 2B Canonical Harness Remediation Implementation

Date: `2026-08-27`

Status: **IMPLEMENTED — PENDING INDEPENDENT REVIEW**

Mode: harness-only implementation and static validation. The amended harness was
not executed for Search, semantic replay, or performance measurement.

## 1. Exact lineage

```text
BOUNDED_PERFORMANCE_IMPLEMENTATION=1d6810903d0fde4b21c7956742b01e3556289ad7
BOUNDED_PERFORMANCE_INDEPENDENT_REVIEW=22cc4309d1e120e95f160959fde6e35f5d5f0377
CANONICAL_PLANNING_CHECKPOINT=9b651aaac51d7ac09a19f55de5a8f88402a30ba5
FAILURE_REPORT=110d76c1a4484b386a4ce987fa1c5a55f33eb4c3
DIAGNOSIS_CHECKPOINT=0d7247eb5047ae41fc6d4fe00db28cef46b8e852
IMPLEMENTATION_BASE_SHA=0d7247eb5047ae41fc6d4fe00db28cef46b8e852
ANCESTOR_1D68109_OF_22CC430=true
ANCESTOR_22CC430_OF_9B651AA=true
ANCESTOR_9B651AA_OF_110D76C=true
ANCESTOR_110D76C_OF_0D7247E=true
```

The implementation used the new isolated worktree
`C:/Users/Admin/Code/AI Challenge-search-v2-canonical-harness-remediation`, based
exactly on the diagnosis checkpoint. The primary checkout was not used for edits.

## 2. Diagnosis authority

```text
DIAGNOSIS_REPORT_COMMIT_SHA=0d7247eb5047ae41fc6d4fe00db28cef46b8e852
DIAGNOSIS_REPORT_GIT_BLOB_SHA1=013558fb2853dba04bd863b35fd03be1b00f5205
REMEDIATION_PLAN_GIT_BLOB_SHA1=3d3cd303ed0d9516cc6ea6e3d8991f81f49da01f
REMEDIATION_PLAN_STATUS=AUTHORIZED
INDEPENDENT_ROOT_CAUSE_COUNT=2
RC1_CATEGORY=HARNESS
RC2_CATEGORY=HARNESS
RUNTIME_REMEDIATION_REQUIRED=false
AUTHORITY_HUMAN_DECISION_REQUIRED=false
DATA_OR_MOUNT_REMEDIATION_REQUIRED=false
ROLLBACK_A_PLUS_B=NOT_REQUIRED_AND_NOT_RECOMMENDED
```

The diagnosis and plan were read in full. The subsequent Human Authorization
Delta authorized only exact signature equality after removing type annotations.

## 3. Before harness identity

```text
TARGET_HARNESS_PATH=C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_governance_remeasure_20260827T121723/canonical_promotion_measure.py
BEFORE_HARNESS_SHA256=32c250e54f4d72b7a143244127b9c4a9cf9a9e10c34581578eb5ea7ff7f55bf9
BEFORE_HARNESS_BYTES=45621
BEFORE_HARNESS_LINES=1086
BEFORE_HARNESS_SHA256_MATCH=true
PARENT_HARNESS_SHA256=32c250e54f4d72b7a143244127b9c4a9cf9a9e10c34581578eb5ea7ff7f55bf9
```

The identity gate passed before the edit. No unidentified harness was edited.

## 4. RC1 implementation

`load_queries()` now resolves each query's canonical semantic source exclusively
from `english[query_id]["raw"]`, hashes the exact UTF-8 bytes, and raises a hard
`RuntimeError` naming the query ID if that hash differs from the frozen
`source_sha256`. It attaches the verified text and digest only as harness-internal
fields.

`authoritative_pipeline()` now uses `canonical_source_text` as its semantic input.
`build_request()` supplies the query-bound `semantic_source` envelope for every
request while retaining the exact benchmark bytes in `query_vi`.
`pipeline_authority_observation()` now compares the P1B exact source with
`canonical_source_text`.

No normalization, stripping, line-ending conversion, split/join, query exception,
or fallback to `query_vi` was added. The TRAKE branch is byte-identical to its
parent and continues deriving `events_vi`, `events_en`, and `n_events` from frozen
Phase1C authority.

## 5. RC2 implementation

`capturing_visual` now accepts the production keyword-only argument
`embedding_cache: Any = None` and forwards the received object unchanged to
`original_visual`. It does not create, inspect, copy, replace, disable, or alter
the cache or its lifecycle. `capturing_ocr` is byte-identical to the parent.

## 6. Recurrence guards and signature policy

The RC1 SHA check is the exact-byte source recurrence guard. The RC2 guard compares
both replacement observers to their bound production methods before installing
any wrapper. Its helper calls `inspect.signature`, preserves the complete parameter
list, and removes only parameter and return annotations before exact
`inspect.Signature` equality.

```text
DIRECT_VISUAL_SIGNATURE_PRODUCTION=(request, *, embedding_cache=None)
DIRECT_VISUAL_SIGNATURE_REPLACEMENT=(request: 'Any', *, embedding_cache: 'Any' = None)
DIRECT_VISUAL_SIGNATURE_EQUAL=false
DIRECT_OCR_SIGNATURE_PRODUCTION=(request)
DIRECT_OCR_SIGNATURE_REPLACEMENT=(request: 'Any')
DIRECT_OCR_SIGNATURE_EQUAL=false
SIGNATURE_DIFFERENCE_CAUSE=ANNOTATIONS_ONLY
SIGNATURE_POLICY=EXACT_EQUALITY_AFTER_REMOVING_ANNOTATIONS_ONLY
VISUAL_NORMALIZED_PRODUCTION_SIGNATURE=(request, *, embedding_cache=None)
VISUAL_NORMALIZED_REPLACEMENT_SIGNATURE=(request, *, embedding_cache=None)
VISUAL_NORMALIZED_SIGNATURE_EQUAL=true
OCR_NORMALIZED_PRODUCTION_SIGNATURE=(request)
OCR_NORMALIZED_REPLACEMENT_SIGNATURE=(request)
OCR_NORMALIZED_SIGNATURE_EQUAL=true
PARAMETER_NAMES_PRESERVED=true
PARAMETER_ORDER_PRESERVED=true
PARAMETER_KINDS_PRESERVED=true
PARAMETER_DEFAULTS_PRESERVED=true
VARARGS_STRUCTURE_PRESERVED=true
RETURN_ANNOTATION_IGNORED=true
PARAMETER_ANNOTATIONS_IGNORED=true
LOOSE_COMPATIBILITY_CHECKER_USED=false
```

Scratch-only functions statically proved that exact normalized equality rejects
all authorized negative controls; no Search function was called:

| drift | normalized replacement | result |
|---|---|---|
| missing parameter | `(request)` | rejected |
| keyword-only changed to positional-or-keyword | `(request, embedding_cache=None)` | rejected |
| default changed | `(request, *, embedding_cache=True)` | rejected |
| name changed | `(request, *, cache=None)` | rejected |
| extra `**kwargs` | `(request, *, embedding_cache=None, **kwargs)` | rejected |

```text
HYPOTHETICAL_MISSING_PARAMETER_REJECTED=true
HYPOTHETICAL_KIND_DRIFT_REJECTED=true
HYPOTHETICAL_DEFAULT_DRIFT_REJECTED=true
HYPOTHETICAL_NAME_DRIFT_REJECTED=true
HYPOTHETICAL_EXTRA_KWARGS_REJECTED=true
```

## 7. Exact unified diff

Exact zero-context unified diff from parent SHA-256
`32c250e54f4d72b7a143244127b9c4a9cf9a9e10c34581578eb5ea7ff7f55bf9` to
amended SHA-256 `e4250ef9ac6fbeece7be1bf7cd2a186405c89bf8f9f923f934ae83b5489f7207`:

```diff
diff --git "a/C:\\Users\\Admin\\AppData\\Local\\Temp\\aic_search_v2_phase2b_canonical_harness_remediation_20260827\\canonical_promotion_measure.parent_32c250e54f4d72b7a143244127b9c4a9cf9a9e10c34581578eb5ea7ff7f55bf9.py" "b/C:\\Users\\Admin\\AppData\\Local\\Temp\\aic_search_v2_phase2b_governance_remeasure_20260827T121723\\canonical_promotion_measure.py"
index ed8772c..a28d608 100644
--- "a/C:\\Users\\Admin\\AppData\\Local\\Temp\\aic_search_v2_phase2b_canonical_harness_remediation_20260827\\canonical_promotion_measure.parent_32c250e54f4d72b7a143244127b9c4a9cf9a9e10c34581578eb5ea7ff7f55bf9.py"
+++ "b/C:\\Users\\Admin\\AppData\\Local\\Temp\\aic_search_v2_phase2b_governance_remeasure_20260827T121723\\canonical_promotion_measure.py"
@@ -139,0 +140,8 @@ def load_queries(
+    for query in benchmark:
+        companion = english[query["query_id"]]
+        canonical_source_text = companion["raw"]
+        canonical_source_sha256 = sha256_bytes(canonical_source_text.encode("utf-8"))
+        if canonical_source_sha256 != companion["source_sha256"]:
+            raise RuntimeError(f"canonical source SHA mismatch: {query['query_id']}")
+        query["canonical_source_text"] = canonical_source_text
+        query["canonical_source_sha256"] = canonical_source_sha256
@@ -365 +373 @@ def install_route(worktree: Path):
-    def capturing_visual(request: Any):
+    def capturing_visual(request: Any, *, embedding_cache: Any = None):
@@ -367 +375,4 @@ def install_route(worktree: Path):
-            result = original_visual(request)
+            result = original_visual(
+                request,
+                embedding_cache=embedding_cache,
+            )
@@ -382,0 +394,25 @@ def install_route(worktree: Path):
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
@@ -405 +441 @@ def authoritative_pipeline(query: dict[str, Any]):
-        source_text=query["query_vi"],
+        source_text=query["canonical_source_text"],
@@ -416,0 +453,5 @@ def build_request(
+        "semantic_source": {
+            "query_id": query["query_id"],
+            "text": query["canonical_source_text"],
+            "text_sha256": query["canonical_source_sha256"],
+        },
@@ -515 +556 @@ def pipeline_authority_observation(worktree: Path, query: dict[str, Any]) -> dic
-            query["query_vi"] == p1b["exact_source_text"]
+            query["canonical_source_text"] == p1b["exact_source_text"]
```

## 8. Changed-hunk classification

`CHANGED_LINE_COUNT` is additions plus deletions from `git diff --no-index --numstat`.

| hunk | symbol | classification | authorized |
|---:|---|---|---|
| 1 | `load_queries` | `RC1_SOURCE_RESOLUTION` | yes |
| 2 | `install_route.capturing_visual` | `RC2_VISUAL_WRAPPER_SIGNATURE` | yes |
| 3 | `install_route` | `RC2_SIGNATURE_GUARD` | yes |
| 4 | `authoritative_pipeline` | `RC1_SOURCE_RESOLUTION` | yes |
| 5 | `build_request` | `RC1_REQUEST_ENVELOPE` | yes |
| 6 | `pipeline_authority_observation` | `RC1_AUTHORITY_OBSERVATION` | yes |

```text
CHANGED_HUNK_COUNT=6
ADDED_LINE_COUNT=45
DELETED_LINE_COUNT=4
CHANGED_LINE_COUNT=49
UNAUTHORIZED_HUNK_COUNT=0
DIFF_WHITESPACE_ERROR_OUTPUT=<EMPTY>
```

## 9. Constants and behavior verified unchanged

AST literal comparison against the parent and exact diff inspection established:

```text
EXPECTED_HEAD_UNCHANGED=true
EXPECTED_QUERY_BLOB_UNCHANGED=true
EXPECTED_QUERY_SHA256_UNCHANGED=true
EXPECTED_ENGLISH_BLOB_UNCHANGED=true
EXPECTED_ENGLISH_SHA256_UNCHANGED=true
EXPECTED_ARMS_UNCHANGED=true
P95_CEILING_MS_UNCHANGED=true
RSS_CEILING_MIB_UNCHANGED=true
RSS_CEILING_BYTES_UNCHANGED=true
SCHEMA_UNCHANGED=true
TRAKE_BRANCH_UNCHANGED=true
CAPTURING_OCR_UNCHANGED=true
```

The exact diff contains no changes to clock selection, warmup/measured pass counts,
nearest-rank percentile, source ordering, route call, RSS sampler or interval,
timeouts, retry/exclusion policy, `top`, `k`, chunking, OCR selection, Search V2
selection, candidate/evidence checks, usage accounting, false-complete detection,
production ordering/identity checks, or Phase 3 prohibitions.

## 10. Static checks

```text
SYNTAX_COMPILE=true
AST_PARSE=true
CANONICAL_SOURCE_RESOLUTION_PRESENT=true
CANONICAL_SOURCE_SHA_HARD_CHECK_PRESENT=true
CANONICAL_SOURCE_CHECK_PRECEDES_FILE_SHA_CHECKS=true
NO_NORMALIZATION_ADDED_TO_SOURCE_RESOLUTION=true
AUTHORITATIVE_PIPELINE_USES_CANONICAL_SOURCE=true
REQUEST_SEMANTIC_SOURCE_PRESENT=true
REQUEST_QUERY_VI_UNCHANGED=true
P1B_CHECK_USES_CANONICAL_SOURCE=true
CAPTURING_VISUAL_ACCEPTS_EMBEDDING_CACHE=true
CAPTURING_VISUAL_FORWARDS_EMBEDDING_CACHE=true
CAPTURING_OCR_UNCHANGED=true
SIGNATURE_RECURRENCE_GUARD_PRESENT=true
Q16_TYPE_STRUCTURE_UNCHANGED=true
Q16_TRAKE_EVENT_DERIVATION_UNCHANGED=true
```

The bound signature inspection instantiated the service and installed the observer
wrappers only to inspect callable signatures. It did not construct a request or
call a Search route, channel, model, or corpus.

## 11. After harness identity

```text
AFTER_HARNESS_SHA256=e4250ef9ac6fbeece7be1bf7cd2a186405c89bf8f9f923f934ae83b5489f7207
AFTER_HARNESS_BYTES=47467
AFTER_HARNESS_LINES=1127
LINE_ENDINGS=LF
```

## 12. Rollback

Rollback is an exact byte restoration from the preserved source below; no manual
reconstruction is permitted.

```text
ROLLBACK_SOURCE_PATH=C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_canonical_harness_remediation_20260827/canonical_promotion_measure.parent_32c250e54f4d72b7a143244127b9c4a9cf9a9e10c34581578eb5ea7ff7f55bf9.py
ROLLBACK_SOURCE_SHA256=32c250e54f4d72b7a143244127b9c4a9cf9a9e10c34581578eb5ea7ff7f55bf9
ROLLBACK_SOURCE_BYTES=45621
```

## 13. Primary and data safety

The canonical V2 fingerprint was recomputed before and after implementation:

```text
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_RECORD_COUNT=9216
PRIMARY_RACY_COUNT=0
PRIMARY_GIT_STDERR_BYTES=0
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
FIXTURES_CHANGED=false
AUTHORITIES_CHANGED=false
MODELS_CHANGED=false
CORPORA_CHANGED=false
USER_FILES_DELETED=false
RECYCLE_BIN_TOUCHED=false
TMP_GAP12_TOUCHED=false
```

No protected harness, evidence root, runtime root, corpus, model, historical
artifact, Recycle Bin item, `data/tmp_gap12`, or existing worktree was moved,
deleted, cleaned, or modified.

## 14. Execution boundary and next action

```text
RC1_IMPLEMENTED=true
RC2_IMPLEMENTED=true
RC1_RECURRENCE_GUARD_IMPLEMENTED=true
RC2_RECURRENCE_GUARD_IMPLEMENTED=true
PRECOMPUTE_IMPLEMENTED=false
SEMANTIC_REPLAY_RUN=false
PERFORMANCE_MEASUREMENT_RUN=false
PERFORMANCE_MEASUREMENT_AUTHORIZED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PUSHED=false
MERGED=false
NEXT_ACTION=INDEPENDENT_REVIEW_OF_CANONICAL_HARNESS_REMEDIATION
```

The implementation stops at this boundary. A separate session or agent must review
the exact harness diff and hashes before semantic-only replay can be considered.
