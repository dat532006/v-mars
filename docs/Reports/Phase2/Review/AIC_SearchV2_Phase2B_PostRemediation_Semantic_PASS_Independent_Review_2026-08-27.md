# AIC Search V2 — Phase 2B Post-Remediation Semantic PASS Independent Review

Date: `2026-08-27`

Reviewer scope: **REVIEW ONLY**. No search was executed, no OFF or ON replay was re-run,
no performance measurement was taken, and no harness, runtime, test, fixture, or authority
file was modified. Every number below was recomputed by this review directly from raw
artifacts and frozen repository authorities; no value was copied from
`summary.json`, `semantic_gate.json`, the replay report, or the evidence manifest as
evidence of itself.

Verdict: **APPROVE**.

---

## 1. Lineage

Verified from Git, not from the prompt.

```text
RUNTIME_HEAD=9b651aaac51d7ac09a19f55de5a8f88402a30ba5
SEMANTIC_REPLAY_AUTHORIZATION_SHA=f5824d93f4bf92e0c0dc8d15a0db9819c204b765
SEMANTIC_REPLAY_DOCS_SHA=368e2e2c03f9e317ab2bd2f10f7b63f4f2c55726
SEMANTIC_REPLAY_DOCS_PARENT=f5824d93f4bf92e0c0dc8d15a0db9819c204b765
LINEAGE_VALID=true
```

Exact ancestry recovered with `git log --format='%h %p'`:

```text
368e2e2 f5824d9  docs(search-v2): record post-remediation semantic replay
f5824d9 d840b9f  docs(aic): review canonical harness remediation
d840b9f 0d7247e  docs(aic): record canonical harness remediation
0d7247e 110d76c  docs(aic): diagnose Phase 2B semantic replay failure
110d76c 9b651aa  docs(aic): record Phase 2B remeasurement semantic failure
9b651aa 22cc430  docs(aic): decide Phase 2B latency architecture
```

`git merge-base --is-ancestor` confirms all four expected authorities are on one chain:
`9b651aa → d840b9f → f5824d9 → 368e2e2`.

**Docs checkpoint contents.** `git diff --name-status f5824d9 368e2e2`:

```text
A	docs/Plans/AIC_SearchV2_Phase2B_PostRemediation_Semantic_Evidence_Manifest_2026-08-27.json
A	docs/Reports/AIC_SearchV2_Phase2B_PostRemediation_Semantic_Replay_2026-08-27.md
 2 files changed, 570 insertions(+)
```

Two added documents, zero deletions, zero modifications. No production, test, fixture, or
authority change.

**Runtime drift.** `git diff --name-only 9b651aa 368e2e2 -- . ':(exclude)docs/**'` returns
**empty**. Everything between the measurement HEAD and the docs checkpoint is docs-only, so
the runtime tree measured is byte-identical to the runtime tree at the docs checkpoint.

**Runtime worktree.** `C:/Users/Admin/Code/AI Challenge-search-v2-postrem-semantic-01a042ac`
is detached at `9b651aa` and `git status --porcelain=v2 --untracked-files=no` is empty
(tracked-clean) at review time. The harness independently pins this:
`EXPECTED_HEAD = "9b651aaac51d7ac09a19f55de5a8f88402a30ba5"` (harness line 25), and refuses
to run at any other HEAD or on a dirty tracked tree (`assert_pinned_worktree`, lines 81–93).

## 2. Authorization

Read in full: `docs/Reports/AIC_SearchV2_Phase2B_Canonical_Harness_Remediation_Independent_Review_2026-08-27.md`
(the document introduced by `f5824d9`).

```text
REVIEW_VERDICT=APPROVE
SEMANTIC_ONLY_REPLAY_AUTHORIZED=true
PERFORMANCE_MEASUREMENT_AUTHORIZED=false
LATENCY_GOVERNANCE_DECISION_AUTHORIZED=false
CEILING_CHANGE_AUTHORIZED=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE3_AUTHORIZED=false
REVIEW_FINDING_COUNT=0  P0_COUNT=0  P1_COUNT=0  P2_COUNT=0
```

The authorized scope was: semantic-only OFF then semantic-only ON, against the recovered
locked runtime inputs, at `EXPECTED_HEAD=9b651aa`, with the amended harness at
`e4250ef9…` unmodified, same machine/environment, `--measured-passes 0`.

Executed scope matches exactly. The harness requires `--off-warmup` for any ON run
(`if args.off_warmup is None: raise RuntimeError("ON run requires --off-warmup")`, line
908), so the ON replay provably consumed a supplied OFF warmup artifact, and
`measured_passes == 0` routes to `"kind": "semantic_replay_only"` (line 938–944). Both
summaries carry `kind = semantic_replay_only`.

## 3. Canonical harness identity

Recomputed independently at review time:

```text
PATH=C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_governance_remeasure_20260827T121723/canonical_promotion_measure.py
HARNESS_SHA256=e4250ef9ac6fbeece7be1bf7cd2a186405c89bf8f9f923f934ae83b5489f7207
BYTES=47467
LINES=1127
HARNESS_IDENTITY_MATCH=true
```

This equals the expected SHA-256, the `sha256_before` and `sha256_after_execution` recorded
in the evidence manifest, and the harness hash recorded inside the independent environment
artifact (`environment_and_locked_input_audit_before.json → harness.sha256`), which was
written at 17:07:56 **before** the OFF replay.

`HARNESS_UNCHANGED_DURING_EXECUTION=true`: the file's mtime is `2026-08-27 15:21:13 +0700`,
which precedes the OFF completion (17:10:33) and ON completion (17:13:51). The same digest
is observed before execution (env artifact), after execution (manifest), and now.

**Remediation delta audit.** The preserved parent harness
(`…canonical_promotion_measure.parent_32c250e5….py`, SHA-256 `32c250e5…`, 45621 bytes) was
diffed against the amended harness. The entire delta is 51 changed lines in four hunks:

1. `load_queries` binds `canonical_source_text` / `canonical_source_sha256` from the frozen
   English companion `raw` field and asserts `sha256(raw) == source_sha256` (RC1);
2. `authoritative_pipeline` uses `source_text=query["canonical_source_text"]` instead of
   `query["query_vi"]`, and `build_request` adds the explicit `semantic_source` triple (RC1);
3. `capturing_visual` accepts and forwards `embedding_cache`, plus a new
   `callable_signature_without_annotations` guard that raises if either observer's signature
   drifts from the production channel it wraps (RC2);
4. the P1B comparison uses `canonical_source_text` instead of `query_vi` (RC1).

No gate assertion was removed, relaxed, or reordered. This corroborates
`ASSERTION_REMOVED_COUNT=0` / `ASSERTION_RELAXED_COUNT=0` from the harness review.

## 4. Raw artifact identities

Evidence root
`C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_postrem_semantic_20260827_01a042ac`.
All required files exist. All hashes recomputed with `sha256sum` at review time.

| Artifact | Recomputed SHA-256 | Expected | Match |
|---|---|---|---|
| `semantic_off/summary.json` | `a161aba430213b607b2627434284e232cbc5bf9f40d04473f5de770e92e15752` | same | ✅ |
| `semantic_off/semantic_gate.json` | `7f8962a1af971848880b8994839a1eb32ec8607e6690f817759c6274c3ba63cd` | same | ✅ |
| `semantic_off/warmup_replay.jsonl` | `f8c99039a708b97d29e5332f1fd02a67b775045bce41a1b73f5ff906a0a7783b` | same | ✅ |
| `semantic_off/rss_samples.jsonl` | `8456cd34536fb3f1e313dfa61c6389d2e5085fe9079ab7867203c65a0f5777a4` | same | ✅ |
| `semantic_on/summary.json` | `4baabdf4ae285d7f55cb79854075fd6ee518294a9c74b944246b6399f603a52d` | same | ✅ |
| `semantic_on/semantic_gate.json` | `23f6a18ea8d1b7beb6ecf958f24b5f6bee1cd6d508e4ef1631afaa43f5c69dff` | same | ✅ |
| `semantic_on/warmup_replay.jsonl` | `baa0aac519f039acfa77b5f7133c35b8232e94dd99281103a8db187bf2139cd9` | same | ✅ |
| `semantic_on/rss_samples.jsonl` | `d86ff34f268eb0a11a68f37ab1529f133b2e75103bee4887348ee92c8d71c2f5` | same | ✅ |
| `environment_and_locked_input_audit_before.json` | `ea7de0e79a1432311e19b7f0e5e3bf841092366e3184e83261c78793decba2ad` | as reported | ✅ |

```text
RAW_ARTIFACT_HASH_MATCH_COUNT=8/8   (9/9 including the environment audit artifact)
RAW_ARTIFACT_HASH_MISMATCH_COUNT=0
```

Artifact mtimes (`semantic_off/summary.json` 17:10:33, `semantic_on/summary.json` 17:13:51)
are unchanged at review time; nothing was re-run.

## 5. Locked inputs

Canonical Phase 0B manifest re-hashed at review time:

```text
PATH=C:/Users/Admin/Code/AI Challenge-search-v2-phase0b-measurement/runs/search_v2_phase0b/20260825T1007_ec4bdb9/input_identity_manifest.json
SHA256=f603024b033aca77b905a55116b39b525c537b63d7500b5aa8cb01dc89481f46   (matches)
```

This review did **not** accept `all_exact: true`. Every per-file record inside the
environment audit artifact was re-evaluated, and every `expected_sha256` was traced back
into the Phase 0B manifest:

```text
ARTIFACT_FILE_RECORDS=881   (8 corpus + 873 media)
RECOMPUTED_IDENTITY_MATCH=881/881   (actual_sha256 == expected_sha256 AND bytes equal)
MODEL_FILE_RECORDS=21
RECOMPUTED_MODEL_MATCH=21/21
EXPECTED_HASHES_TRACED_TO_PHASE0B_MANIFEST=902/902
UNTRACED=0
```

```text
LOCKED_RUNTIME_FILE_MATCH_COUNT=881/881
MODEL_IDENTITY_MATCH_COUNT=21/21
ARM1_CORPUS_EXACT=true
SO400M_CORPUS_EXACT=true
OBJECT_INDEX_EXACT=true
MEDIA_INFO_EXACT=true
NEAR_MATCH_SUBSTITUTION_USED=false
```

Model snapshots: `arm1_openclip_model` 12/12 files, directory digest
`7b48330d9998011b967fe9cdb690e2e2d540946ad5ef21c06694543c16f37ec9`;
`arm2_arm3_siglip2_model` 9/9 files, directory digest
`591e37a1150eeecb86c04de073d65c89534b60b980fc7f6abd5805c228f8d00b`.

Query authority observed inside the environment artifact matches the frozen blobs at
`9b651aa` exactly:

```text
benchmark_r1.jsonl               blob=38c3f34aaaf9c29ca5a53dee8e21ed2b84df3e75  sha256=615331ba50d3172ab6a029141441a15bb4c5ba33b7733390b67a285cdb425563
queries_p1_vi2en_vinai.jsonl     blob=84f7ebc6cca59a86d46aa14fb270227a404c6f69  sha256=20eee212d55df3d968030eb17fcffa724051093dedbd452fe687062d0170245f
```

All three ignored junctions declared in the manifest exist and resolve to their exact
declared recovery targets. No primary data directory was repopulated.

## 6. OFF recomputation

Recomputed directly from `semantic_off/warmup_replay.jsonl` — `summary.status` was not used.

```text
OFF_ROW_COUNT=25
OFF_UNIQUE_QUERY_IDS=25
OFF_QUERY_ORDINALS=1..25 (contiguous, in order)
OFF_SIDECAR_PRESENT_COUNT=0
OFF_SIDECAR_SHA256_PRESENT_COUNT=0
OFF_SIDECAR_INVOCATION_COUNT=0
OFF_NATIVE_REQUEST_COUNT=0
OFF_LEGACY_BASELINE_INVOCATION_COUNT=25   (every row exactly 1)
OFF_DEGRADED_ROWS=0
OFF_SEMANTIC_REPLAY=PASS
```

Structural validity of production fields was checked per row, not assumed:
`production_results` and `production_identity` are non-empty lists; every identity entry
carries `video_id` / `frame_id` / `rank` / `n`; ranks are strictly `1..N` with no gap; and
`production_results_sha256` / `production_identity_sha256` were **recomputed** over canonical
sorted-key compact UTF-8 JSON and matched the declared values on all 25 rows (0 mismatches).

`SEARCH_V2_OFF_PATH_EXECUTION=false`: no sidecar object, no sidecar digest, and zero native
requests exist anywhere in the OFF artifact. The harness additionally asserts
`service._search_v2_resolver is None` on the OFF path (`validate_off`, line 690), which is a
runtime-object check this review cannot re-execute; the artifact-side evidence is complete
and consistent with it.

## 7. ON recomputation

Recomputed directly from `semantic_on/warmup_replay.jsonl`. No value below was read from
`summary.json` or `semantic_gate.json`.

```text
ON_ROW_COUNT=25
ON_UNIQUE_QUERY_IDS=25
ON_QUERY_ORDINALS=1..25
ON_SIDECAR_PRESENT_COUNT=25
ON_SIDECAR_INVOCATION_COUNT=1 per row (25 total)
ON_LEGACY_ROUTE_INVOCATION_COUNT=1 per row (25 total)
ON_CLUE_COUNT=41   (distinct (query_id, clue_id) pairs over native_requests)
ON_STATUS_DISTRIBUTION={complete: 24, partial: 1}
ON_STOP_REASONS={ASR_EXECUTION_UNAVAILABLE: 1, ASR_REQUESTED_UNAVAILABLE: 1}
ON_TIMEOUTS_TOTAL=0
ON_DEGRADED_ROWS=0
ON_SEMANTIC_REPLAY=PASS
```

Per-query clue counts recomputed from raw (sum = 41):

```text
q1:1  q2:2  q3:2  q4:2  q5:2  q6:1  q7:2  q8:2  q9:2  q10:1 q11:1 q12:1 q13:1
q14:2 q15:2 q16:3 q17:2 q18:1 q19:1 q20:2 q21:2 q22:1 q23:1 q24:3 q25:1
```

`sidecar_sha256` was recomputed over canonical bytes for all 25 sidecars: 0 mismatches.
Sidecar identity fields are uniform across all 25 rows:
`runtime_version=search-v2-phase2b-runtime-v1`, `schema_version=1`,
`authority_lock_sha=096f7fa45db919e9c4953ae30c1758c5c7bb0339`,
`authority_freeze_digest=1d479b2581422c69eccbdcd2a712e96e3829c20264bdd50167b43c746e395823`,
`budget_profile_id=P2A-PROFILE-SAFE-CANDIDATE-V1`.

The single `partial` row is `query-p1-22-kis`. Section 8 below shows the independently
reconstructed Phase 2A authority expects planner status `partial` for that query with
`ASR_EXECUTION_UNAVAILABLE`, so the outcome is authority-conformant. See Finding F2.

## 8. Authority replay (independent reconstruction)

This review did **not** read the harness's `authority_replay.observations`. It reconstructed
the source-plan authority itself, from frozen bytes read via `git cat-file blob` at
`9b651aa`, using the pure planning function `build_search_v2_pipeline` (hash → envelope →
structure → intents → budget profile → plan; no retrieval, no corpora, no models). The
comparison predicates were reimplemented at full strength — nothing was weakened.

Fixtures used, at `9b651aa`:

```text
tests/fixtures/aic_search_v2_phase1b_structure_v1.jsonl  blob=9f5ad66aba4af30fcbdee8604ba99d9a877fbd39
tests/fixtures/aic_search_v2_phase1c_intents_v1.jsonl    blob=a04deb2e84a8bba6a4c80ba0e37bd761956cfbda
tests/fixtures/aic_search_v2_phase2a_budget_v1.jsonl     blob=1c45018e26ec42fd587f86d308c7f11b8b12cbe6
```

Result over all 25 current-year queries:

```text
P1B_MISMATCH_COUNT=0
P1C_MISMATCH_COUNT=0
P2A_MISMATCH_COUNT=0
AUTHORITY_FAILURE_COUNT=0
CLUE_COUNT=41
BENCHMARK_UNIQUE_QUERY_VI=24
Q8_Q14_DUPLICATE_PRESERVED=true
```

P1C equality includes the full `expected_envelope` object comparison; P2A equality includes
per-clue `execution_work_items` over `call_count / capability / channel_id /
evidence_record_upper_bound / returned_row_upper_bound / state / top_k`, planner status,
stop reasons, warnings, planned totals, usage upper bounds, budget-profile digest and
capability-intent digest.

**Binding the authority to the raw evidence.** The independently reconstructed digests were
then compared against the raw ON artifact, per row and per native request:

```text
SIDECAR_SOURCE_PLAN_DIGEST_MISMATCH=0/25
SIDECAR_EXECUTION_PLAN_DIGEST_MISMATCH=0/25
SIDECAR_BUDGET_PROFILE_DIGEST_MISMATCH=0/25
NATIVE_REQUEST_SOURCE_PLAN_DIGEST_MISMATCH=0/130
NATIVE_REQUEST_EXECUTION_PLAN_DIGEST_MISMATCH=0/130
NATIVE_REQUEST_CLUE_ID_UNKNOWN=0/130
NATIVE_REQUEST_CLUE_EXCERPT_SHA_MISMATCH=0/130
```

Every native request's per-clue Vietnamese text is byte-exactly the reconstructed clue text,
and `query_vi_sha256 == clue_excerpt_sha256 == sha256(query_vi)` on all 130 records.

Planned-vs-actual per query (planned from the reconstructed plan, actual from raw native
records) agrees on every row; totals are in section 13.

## 9. RC1 closure

Six previously affected queries, each verified from raw data against independently
reconstructed authority. The `query_vi` SHA is `sha256` of the frozen benchmark
`query_vi` bytes; the semantic source SHA is `sha256` of the frozen English-companion `raw`
field; the source-plan digest is the digest this review reconstructed and then found in the
raw sidecar.

| Query | benchmark `query_vi` SHA-256 | canonical semantic source SHA-256 | reconstructed = actual sidecar `source_plan_digest` | P1B | P1C | P2A | runtime status |
|---|---|---|---|---|---|---|---|
| `query-p1-6-kis` | `33a53c2765030cacf0fd1b7cd4e68b5c9240b621b8f9eedeaccc1381050ccb7e` | `c9bad3a24e3c5d41f30718e300d98a70178cdd1c714798297a06ea619277bdcf` | `88df4945d70a97c7f3492f7783cdb0829850a50b641988677f6205a7d621f05d` | true | true | true | complete |
| `query-p1-7-kis` | `7e109aff997367cd6277bdabf2a3d695073846210d544a72fa3d09e614c03008` | `5d94233c80691671fcf9a8543daec450f9b22e878b09ad815358e2f254cbfc36` | `80f3cdefdb6e40d8be9ab70720c26f655a386b4275d645b1b55e339afb1f2eb9` | true | true | true | complete |
| `query-p1-8-kis` | `cb50ee9f704444519042b1e5dd85851cff08f354b2a2b15cc1a1200e92b5ca90` | `17b72e59d780a085dd1056e891c8ec683245eba2e8a7ff3435445bbfea0708ff` | `6a7f93102c817888342c2af871f9388bdd2f045e67c9ed92e1de3ff484b460a5` | true | true | true | complete |
| `query-p1-14-kis` | `cb50ee9f704444519042b1e5dd85851cff08f354b2a2b15cc1a1200e92b5ca90` | `17b72e59d780a085dd1056e891c8ec683245eba2e8a7ff3435445bbfea0708ff` | `a1b14771270e37cd7578a4c74fed93e3690568fe0eaa4cd608bcc30537375daa` | true | true | true | complete |
| `query-p1-16-trake` | `710b61e475b326677880718b7d38a3761eee56feeb81603e1db2c85fef304dfe` | `637623310fdd62b7b927cfa2c71e84fecb31a383c7b6270584662a995bd3f075` | `dc2caf486cd3fe561a98d05762386e27accc665c29e528784b6bd53997026e79` | true | true | true | complete |
| `query-p1-23-kis` | `1df1b973722ffd543539ab20c0b4fe2b538bcfc30b61b672c5858163a1e110ce` | `a0afed85689c81a41641ddf3568d6b99c84e76db37ef34ed33a287e8531c0011` | `1d0005eae52e36b6fd6074437fc60bcb4e8fb5bc62904ca43f03e395bcff060c` | true | true | true | complete |

`query-p1-8-kis` and `query-p1-14-kis` share the same benchmark `query_vi` bytes (the
preserved duplicate) yet produce **different** source-plan digests, which is the exact
signature of a correct per-query canonical binding rather than a `query_vi`-derived plan.

```text
RC1_PREVIOUSLY_AFFECTED_QUERY_PASS_COUNT=6/6
RC1_CLOSED_BY_EXECUTABLE_EVIDENCE=true
```

### `query_vi` / `semantic_source` separation

Across all 25 rows: the row-level `query_vi_sha256` equals `sha256` of the exact frozen
benchmark `query_vi` bytes, and the sidecar plan chain derives from the exact frozen
canonical current-year source. No normalization, no replacement, no repair.

```text
QUERY_VI_AUTHORITY_MATCH_COUNT=25/25
SEMANTIC_SOURCE_AUTHORITY_MATCH_COUNT=25/25
```

## 10. q16 (TRAKE)

Recomputed from raw ON evidence only.

```text
Q16_QUERY_TYPE=trake
Q16_STATUS=complete
Q16_CLUE_IDS=sem-001,sem-002,sem-003
Q16_CLUE_COUNT=3
Q16_N_EVENTS=3
Q16_NATIVE_VISUAL_CALLS=9
Q16_OCR_CALLS=0
Q16_QUERY_VI_SHA256=710b61e475b326677880718b7d38a3761eee56feeb81603e1db2c85fef304dfe
Q16_SEMANTIC_SOURCE_SHA256=637623310fdd62b7b927cfa2c71e84fecb31a383c7b6270584662a995bd3f075
Q16_SOURCE_PLAN_DIGEST=dc2caf486cd3fe561a98d05762386e27accc665c29e528784b6bd53997026e79
Q16_AUTHORITY_PASS=true
```

`N_EVENTS=3` was recomputed two independent ways: the reconstructed source plan contains
exactly three semantic clues (`sem-001`, `sem-002`, `sem-003`), and every one of the 100
rows of q16's raw `production_identity` carries exactly three `frame_ids`.

## 11. q17 (OCR)

Recomputed from raw `native_requests` only.

```text
Q17_STATUS=complete
Q17_ACTUAL_OCR_CALLS=1
Q17_OCR_NATIVE_STARTED=true
Q17_OCR_CHANNEL_ID=ocr_b
Q17_OCR_CAPABILITY=ocr
Q17_OCR_TOP_K=300
Q17_OCR_ERROR=None
Q17_OCR_CLUE_ID=sem-001
Q17_OCR_TIMEOUT_MS=10000
Q17_OCR_RETURNED_ROWS=86
Q17_OCR_AUTHORITY_PASS=true
```

The returned row count `86` was recomputed from the raw record's `returned_row_count`, not
taken from the execution report; it matches the reported value.

## 12. q12 (negative OCR control)

```text
Q12_STATUS=complete
Q12_ACTUAL_OCR_CALLS=0
Q12_NATIVE_CHANNELS={arm1:1, arm2:1, arm3:1}
Q12_NEGATIVE_OCR_CONTROL_PASS=true
```

## 13. RC2 closure

All visual native observations recounted from raw records:

```text
CHANNEL_CALLS_ARM1=41
CHANNEL_CALLS_ARM2=41
CHANNEL_CALLS_ARM3=41
VISUAL_WRAPPER_EXECUTION_COUNT=123
```

Every one of the 130 native request records carries `error = None` (recomputed value
distribution: `{None: 130}`), and every one of the 123 visual records carries
`returned_row_count = 100`. A raw-text signature scan across both replay artifacts for
`TypeError`, `embedding_cache`, `Traceback`, `unexpected keyword`, and `positional argument`
returned **zero** hits (the only substring incidentally present, `"takes "`, occurs twice
inside English clue prose — `"the woman on the left takes a teacup…"`).

```text
EMBEDDING_CACHE_SIGNATURE_FAILURE_COUNT=0
RC2_CLOSED_BY_EXECUTABLE_EVIDENCE=true
```

The amended harness additionally raises at wire-up time if either observer's signature
drifts from the production channel it replaces, so a silent recurrence of the RC2 wrapper
mismatch would abort the run rather than degrade it.

## 14. Accounting

Computed per row as `sum(native_request.native_call_started)` and compared against
`sidecar.usage.supplemental_retrieval_call_count`, then aggregated.
`semantic_gate.json` was not used for this calculation.

| Channel | Actual native-started (recomputed) |
|---|---:|
| arm1 | 41 |
| arm2 | 41 |
| arm3 | 41 |
| ocr_b | 7 |
| asr | 0 |
| **total** | **130** |

```text
ACTUAL_NATIVE_STARTED_COUNT=130
SUPPLEMENTAL_RETRIEVAL_CALL_COUNT=130
NATIVE_REQUEST_RECORDS=130          (every recorded request also started)
ACCOUNTING_MISMATCH_COUNT=0         (per-row equality held on all 25 rows)
```

Per-row equality (started == supplemental) for all 25 queries:

```text
3,6,7,7,6,3,6,6,7,3,3,3,3,6,8,9,7,3,3,6,6,3,4,9,3
```

OCR calls by query, recomputed from raw:
`q3:1, q4:1, q9:1, q15:2, q17:1, q23:1` → total 7.

## 15. Source and English authority

Per-clue English bindings were re-resolved independently from the frozen per-clue English
authority (`PerClueEnglishResolver`), keyed on the reconstructed
`(source_plan_digest, clue_id, clue_excerpt_sha256, clue_text_vi)`, then compared byte-wise
against the raw arm1/arm2 request payloads.

```text
CURRENT_YEAR_ENGLISH_BINDINGS=41/41
ARM1_ARM2_REQUESTS_WITH_AUTHORITY_EXACT_QUERY_EN=82/82
QUERY_EN_TEXT_MISMATCH=0
QUERY_EN_SHA256_MISMATCH=0
BINDING_PROVENANCE_MISMATCH_VS_AUTHORITY=0
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
```

Binding provenance distribution recomputed from raw:

```text
arm1: EXACT_HUMAN_OVERRIDE=22, HUMAN_APPROVED_MODEL_CANDIDATE=19   (ORIGINAL_VI=0)
arm2: EXACT_HUMAN_OVERRIDE=22, HUMAN_APPROVED_MODEL_CANDIDATE=19   (ORIGINAL_VI=0)
arm3: ORIGINAL_VI=41
ocr_b: ORIGINAL_VI_OCR=7
```

No fallback translation: every English string on the wire is byte-identical to the frozen
human-reviewed authority resolved offline by this review, and the request envelope carries
`allow_nmt=False`. The runtime-side counter (`resolver.fallback_call_count == 0`) is a live
object assertion this review cannot re-execute; the artifact-side evidence is complete and
independently corroborates it.

## 16. Production order and identity

Raw ON rows were paired with the raw fresh OFF warmup rows by `query_id` (25/25 paired).

```text
PRODUCTION_ORDER_MISMATCH_COUNT=0        (production_identity_sha256 and full struct)
PRODUCTION_IDENTITY_MISMATCH_COUNT=0     (production_results_sha256 and full struct)
PRODUCTION_ORDER_REPLACED_COUNT=0        (sidecar flag false on all 25)
```

The comparison was made stronger than a digest check: this review compared the full
`production_results` and `production_identity` structures element-by-element in addition to
the digests, and independently recomputed both digests over canonical bytes on both sides
(0 recompute mismatches). Search V2 remained strictly advisory.

## 17. False complete

Recomputed rule: for `status == complete`, `stop_reasons` must be empty, `timeouts` must be
zero, and no `unavailable_channels` entry may be non-zero.

```text
FALSE_COMPLETE_COUNT=0
TOTAL_TIMEOUTS=0
UNAVAILABLE_CHANNELS_NONZERO={("query-p1-22-kis","asr"): 1}   → that row's status is `partial`, not `complete`
```

## 18. Evidence lineage

Checked across all 25 sidecars, 13,080 evidence records.

```text
DUPLICATE_EVIDENCE_ID=0
EVIDENCE_ID_FORM_VIOLATION=0             (all match ^ev-\d{6}$)
EVIDENCE_QUERY_ID_MISMATCH=0
EVIDENCE_SOURCE_PLAN_DIGEST_MISMATCH=0
EVIDENCE_EXECUTION_PLAN_DIGEST_MISMATCH=0
EMPTY_CLUE_ID=0
CLUE_EXCERPT_SHA256_FORM_VIOLATION=0     (all exactly 64 lowercase hex)
EVIDENCE_LINEAGE_FAILURE_COUNT=0
```

This review's `clue_excerpt_sha256` check requires a 64-character **lowercase-hex** match
(`^[0-9a-f]{64}$`), which is stricter than the harness's length-only check.

## 19. Candidate invariants

10,978 candidates across 25 sidecars.

```text
CANDIDATE_ID_FORM_VIOLATION=0            (all match ^cand-\d{6}$)
CANDIDATE_ID_NON_SEQUENTIAL=0            (index i renders exactly cand-{i:06d}, 1-based)
DUPLICATE_CANDIDATE_ID=0
DUPLICATE_(video_id, frame_idx)=0        (unique per candidate list)
EMPTY_EVIDENCE_IDS=0
UNRESOLVED_EVIDENCE_ID=0                 (every evidence_id resolves within its own sidecar)
CANDIDATE_INVARIANT_FAILURE_COUNT=0
```

## 20. Visual input contract

```text
arm1/arm2 (82 records): query_en present, query_en_sha256 == sha256(query_en) recomputed,
                        provenance never ORIGINAL_VI  → 0 failures
arm3      (41 records): query_en empty, query_en_sha256 null, provenance ORIGINAL_VI
                        → 0 failures
ocr_b     ( 7 records): query_en empty, query_en_sha256 null, top_k == 300
                        → 0 failures
VISUAL_INPUT_CONTRACT_FAILURE_COUNT=0
```

## 21. Architecture non-activation

Recomputed across all 25 sidecars:

```text
EARLY_MODALITY_INTERSECTION_USED_COUNT=0
PHASE3_FUSION_APPLIED_COUNT=0
ASR_RUNTIME_CALL_COUNT=0
PRODUCTION_ORDER_REPLACED_COUNT=0
```

## 22. Evidence manifest consistency

Every claim in
`docs/Plans/AIC_SearchV2_Phase2B_PostRemediation_Semantic_Evidence_Manifest_2026-08-27.json`
was checked mechanically against raw evidence: execution authorization SHAs, runtime HEAD
(re-read live from the runtime worktree), mode order, `measured_passes`, timestamps
(cross-checked against the environment artifact and both `machine_state.captured_at`),
harness path/hash/bytes/lines (re-hashed), authority blobs and hashes, locked-input counts,
all eight corpus file hashes and byte sizes, media file count, both model directory digests,
environment fields (CPU, cores, RAM, package versions, HF settings, AC power, process count),
every OFF counter recomputed from raw rows, every ON counter recomputed from raw rows,
all eight artifact hashes re-hashed, the gate block, and the primary-safety block.

```text
EVIDENCE_MANIFEST_CLAIM_MISMATCH_COUNT=0
```

## 23. No-performance verification

```text
PERFORMANCE_MEASUREMENT_RUN=false
LATENCY_GATE_EVALUATED=false
OFFICIAL_RSS_GATE_EVALUATED=false
P95_CEILING_UNCHANGED=true    (P95_CEILING_MS = 2812.0, harness line 31)
RSS_CEILING_UNCHANGED=true    (RSS_CEILING_MIB = 4891.0, harness line 32)
```

Structural proof from the harness, not from a claim: the P95/RSS ceiling comparisons live
exclusively inside the `measured_passes >= 1` branch (lines 985–1079). With
`--measured-passes 0` the harness takes the `"kind": "semantic_replay_only"` path and
never reaches them. Both summaries carry `kind = semantic_replay_only`, and neither
contains a `passes`, `timing`, `p50`, `p95`, `percentile`, `latency`, or `ceiling` key.

This review performed no percentile computation, no 30-query extrapolation, no official RSS
evaluation, and produced no Human Latency Decision Sheet. Route durations and RSS samples in
the artifacts remain diagnostic-only and were not interpreted here.

**Float-noise policy.** Verified that the replay report did not promote float-noise fields
into a failure condition, and that the harness cannot: `evidence[].score` is never compared
anywhere in the harness, and `usage.evidence_bytes` appears only twice — once as an
accumulator (`evidence_bytes += usage["evidence_bytes"]`, line 727) and once as a reported
aggregate (line 825). Neither participates in any gate predicate. This review likewise did
not compare `score` or `evidence_bytes` against historical PASS artifacts.

## 24. Primary and data safety

The canonical `PRIMARY_WORKTREE_FINGERPRINT_V2` was **recomputed live** by this review
against `C:/Users/Admin/Code/AI Challenge` (read-only scan: `git status --porcelain=v2
--untracked-files=all --ignored=no -z`, plus exact file bytes, double-scanned for raciness),
before writing this report:

```text
V2_DIGEST=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
STABLE=true
RECORD_COUNT=9216
RACY_COUNT=0
GIT_STDERR_BYTES=0
```

This equals the expected historical digest and the recorded before/after values.
Additionally, the three recorded scans in the evidence root are **byte-identical**:
`primary_v2_before.json`, `primary_v2_after.json`, and `primary_v2_after_final.json` all
hash to `1311fec28846ffa454979697d23e7109f8fa169405a9c241becf19523a73033d`, and their stdout
files are identical.

```text
PRIMARY_V2_BEFORE=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_BEFORE_EQUALS_AFTER=true
PRIMARY_RECORD_COUNT=9216
PRIMARY_RACY_COUNT=0
PRIMARY_GIT_STDERR_BYTES=0
PRIMARY_SAFETY_PASS=true
```

No artifact was deleted, moved, cleaned, or restored. No worktree was pruned. This review's
own commit is made in a separate isolated worktree, not in the primary.

## 25. Findings

```text
REVIEW_FINDING_COUNT=3
P0_COUNT=0
P1_COUNT=0
P2_COUNT=3
```

**F1 — P2 — harness guard is inert for the arm1/arm2 provenance sub-check (pre-existing, not a defect in this PASS).**
`validate_on` tests `native["binding_provenance"] == "original_vi"` in lowercase, while the
runtime emits uppercase enum values (`ORIGINAL_VI`, `EXACT_HUMAN_OVERRIDE`,
`HUMAN_APPROVED_MODEL_CANDIDATE`). That specific sub-guard can therefore never fire.
Confirmed **pre-existing**: the identical lowercase literal is present in the preserved
parent harness `32c250e5…` at line 733 and was untouched by the remediation, so it does not
contradict `ASSERTION_RELAXED_COUNT=0`. The property it guards was independently verified
here with a case-correct comparison and holds on the evidence: arm1 41/41 and arm2 41/41
carry a human-authority provenance, with zero `ORIGINAL_VI` on either arm, and every
`query_en` byte-matches the frozen authority. No effect on the semantic PASS.
*Fix (future harness work, out of scope here):* compare against the exact uppercase enum, or
assert membership in the authorized provenance set.

**F2 — P2 — the replay report omits the ON status distribution.**
`docs/Reports/AIC_SearchV2_Phase2B_PostRemediation_Semantic_Replay_2026-08-27.md` §7 lists
`QUERY_COUNT=25` and `FALSE_COMPLETE_COUNT=0` but never states that the distribution is
`complete=24, partial=1`, nor names `query-p1-22-kis` and its
`ASR_EXECUTION_UNAVAILABLE` / `ASR_REQUESTED_UNAVAILABLE` stop reasons. This is an omission,
not an overclaim: the report never asserts 25/25 complete, and the independently
reconstructed Phase 2A authority expects planner status `partial` for that query with
`ASR_EXECUTION_UNAVAILABLE`, which is exactly what the runtime produced. Given this
project's overclaim history, the distribution should be stated explicitly.
*Fix:* add `STATUS_COUNTS={complete:24, partial:1}` and the q22 stop reasons to the next
report's ON block.

**F3 — P2 — q16 carries a legacy production warning on both arms (informational).**
`query-p1-16-trake` emits
`"TRAKE runs one tower, not a fusion: ran arm2 (the measured TRAKE arm) rather than the
3-arm profile arm1, arm2, arm3"`. The string is **byte-identical on the OFF baseline and the
ON row**, and q16's production order and identity are identical between OFF and ON. This is
pre-existing legacy production-route behaviour, unrelated to and unaltered by Search V2.
Recorded so it is not mistaken for a Search V2 regression in a later session.
*Fix:* none required for this gate.

None of the three findings contradicts any claim in the replay report or the evidence
manifest, and none alters any gated counter.

## 26. Verdict

Every APPROVE condition was independently established from raw artifacts and frozen
repository authorities:

```text
LINEAGE_VALID=true
HARNESS_IDENTITY_MATCH=true
RAW_ARTIFACT_HASH_MISMATCH_COUNT=0
LOCKED_RUNTIME_FILE_MATCH_COUNT=881/881
MODEL_IDENTITY_MATCH_COUNT=21/21
OFF_SEMANTIC_REPLAY=PASS
ON_SEMANTIC_REPLAY=PASS
QUERY_COUNT=25
CLUE_COUNT=41
P1B_MISMATCH_COUNT=0
P1C_MISMATCH_COUNT=0
P2A_MISMATCH_COUNT=0
AUTHORITY_FAILURE_COUNT=0
RC1_PREVIOUSLY_AFFECTED_QUERY_PASS_COUNT=6/6
QUERY_VI_AUTHORITY_MATCH_COUNT=25/25
SEMANTIC_SOURCE_AUTHORITY_MATCH_COUNT=25/25
Q16_AUTHORITY_PASS=true
Q17_OCR_AUTHORITY_PASS=true
Q12_NEGATIVE_OCR_CONTROL_PASS=true
RC2_CLOSED_BY_EXECUTABLE_EVIDENCE=true
ACCOUNTING_MISMATCH_COUNT=0
FALSE_COMPLETE_COUNT=0
PRODUCTION_ORDER_MISMATCH_COUNT=0
PRODUCTION_IDENTITY_MISMATCH_COUNT=0
EVIDENCE_LINEAGE_FAILURE_COUNT=0
CANDIDATE_INVARIANT_FAILURE_COUNT=0
VISUAL_INPUT_CONTRACT_FAILURE_COUNT=0
ASR_RUNTIME_CALL_COUNT=0
EARLY_MODALITY_INTERSECTION_USED_COUNT=0
PHASE3_FUSION_APPLIED_COUNT=0
EVIDENCE_MANIFEST_CLAIM_MISMATCH_COUNT=0
PRIMARY_SAFETY_PASS=true

REVIEW_VERDICT=APPROVE
SEMANTIC_PASS_INDEPENDENTLY_VERIFIED=true
```

## 27. Exact next authorization

```text
PERFORMANCE_MEASUREMENT_AUTHORIZED=true
```

Approval authorizes **one** next separate session to execute the official same-environment
promotion measurement, and nothing else:

* OFF + ON official same-environment promotion measurement;
* exact runtime HEAD `9b651aaac51d7ac09a19f55de5a8f88402a30ba5`;
* exact amended harness SHA-256
  `e4250ef9ac6fbeece7be1bf7cd2a186405c89bf8f9f923f934ae83b5489f7207`, unmodified;
* exact locked runtime inputs (881/881 files, 21/21 model files, no substitution);
* same machine and environment methodology;
* one 25-query warmup;
* three measured passes;
* 75 samples per mode;
* canonical nearest-rank P95;
* official RSS sampling.

It does **not** authorize:

```text
LATENCY_CEILING_CHANGE_AUTHORIZED=false      # 2812.0 ms and 4891.0 MiB stay frozen
HUMAN_LATENCY_POLICY_DECISION_READY=false    # no Decision Sheet before fresh measurement
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE3_IMPLEMENTATION_AUTHORIZED=false
```

The fresh performance run must occur, and be independently reviewed, before any
latency-policy decision.
