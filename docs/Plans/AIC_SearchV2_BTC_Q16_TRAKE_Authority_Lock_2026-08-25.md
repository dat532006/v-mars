# AIC Search V2 — BTC Q16 TRAKE Authority Lock

Ngày lock: 2026-08-25

```text
LOCK_TYPE=HUMAN_AUTHORITY_LOCK

PHASE2B_Q16_TRAKE_AUTHORITY_LOCKED=true
LOCKED_BY_HUMAN=true
AUTHORITY_SOURCE=OFFICIAL_BTC_CLARIFICATION
AUTHORITY_RECEIVED_DATE=2026-08-25

QUERY_ID=query-p1-16-trake
TASK_TYPE=TRAKE
N_EVENTS=3
REQUIRED_FRAME_ID_COUNT=3
SUBMISSION_CARDINALITY_RULE=len(frame_ids) == n_events == 3
```

## BTC clarification verbatim

```text
QUESTION_VERBATIM=BTC cho em hỏi trong query-p1-16-trake số lượng frame id cần trả về không khớp với số events được yêu cầu trong truy vấn ạ?
ANSWER_VERBATIM=Số lượng frame id phải khớp với số lượng event trong truy vấn là 3.
```

Human quyết định chính xác `APPROVE_3` cho cả `n_events` và số frame ID bắt
buộc. Human không phê duyệt `4`, `unresolved` hoặc dynamic inference.

## Exact lineage and frozen authority content

```text
PHASE0B_AUTHORITY_LOCK_SHA=c7a8838f1b8ec118326b0326df1ce7de4ff1cfcb
PER_CLUE_ENGLISH_DRAFT_SHA=8798cb9b02cfd1cc66aed0f83c5414e7bf0104f8
Q16_AMENDMENT_IMPLEMENTATION_SHA=1d0e1b0385434000d7bce3b481479bd3059a5dd6
Q16_AMENDMENT_IMPLEMENTATION_PARENT_SHA=8798cb9b02cfd1cc66aed0f83c5414e7bf0104f8

Q16_AUTHORITY_ARTIFACT_PATH=data/eval/aic_btc_trake_authority_amendments_v1.json
Q16_AUTHORITY_ARTIFACT_GIT_BLOB=f2b3dd1d17e991dd7b971ad4535692b8c01def4f
Q16_AUTHORITY_ARTIFACT_SHA256=eb3b328e39bab4fa84a301e20dd4a99721044c06aafa4f9c0f221da65faa386a
Q16_AUTHORITY_ARTIFACT_BYTES=1384
Q16_AUTHORITY_ARTIFACT_CANONICAL_DIGEST=8f16bd451d49fe8020809d50c376711498cf8bb757415c6d56b9063780ac16fe
Q16_AUTHORITY_ARTIFACT_FINAL_LF=false
Q16_AUTHORITY_ARTIFACT_BOM=false
```

Canonical digest loại trừ duy nhất field `canonical_digest`, rồi serialize
UTF-8 với sorted keys, compact separators, `ensure_ascii=false`,
`allow_nan=false` và không trailing newline. Git-object bytes, không phải bytes
đã normalize của checkout, là exact freeze identity.

## Exact q16 source identity

```text
SOURCE_FILENAME=query-p1-16-trake.txt
SOURCE_SHA256=637623310fdd62b7b927cfa2c71e84fecb31a383c7b6270584662a995bd3f075
SOURCE_NORMALIZED_SHA256=710b61e475b326677880718b7d38a3761eee56feeb81603e1db2c85fef304dfe
SOURCE_BYTES=485
SOURCE_CRLF_COUNT=3
SOURCE_BOM=false
OBSERVED_EVENT_LABELS=E1,E2,E3
Q16_SOURCE_EVENT_COUNT=3
Q16_EFFECTIVE_N_EVENTS=3
Q16_REQUIRED_FRAME_ID_COUNT=3
Q16_SOURCE_IDENTITY_VERIFIED=true
BTC_CLARIFICATION_RECORDED_VERBATIM=true
```

Current-year source có đúng ba event được gắn nhãn. Câu prologue không trở
thành frame submission thứ tư. Artifact bind exact filename, raw SHA-256,
normalized SHA-256, labels và observed count; source mismatch dừng fail-closed.

## Supersession and historical evidence

```text
SUPERSEDES=CURRENT_POLICY_UNRESOLVED,HISTORICAL_CONTEST_ASSUMPTION_4
HISTORICAL_CONTEST_ASSUMPTION=4
HISTORICAL_ASSUMPTION_4_STATUS=SUPERSEDED
CURRENT_Q16_N_EVENTS_STATUS=AUTHORITATIVE_3
CURRENT_AUTHORITY_USES_HISTORICAL_4=false
```

Trước amendment, canonical generator trả `n_events=null` /
`n_events_status=unresolved`, trong khi checked-in operational manifest dùng
`context_is_event=true` và `n_events=4`. Implementation tạo effective overlay
duy nhất cho exact current-year q16 source. Generator, preflight và
packer/final validator dùng cùng resolver; raw historical bytes không bị sửa.

```text
HISTORICAL_RUN_MANIFEST_PATH=runs/d1/manifest.jsonl
HISTORICAL_RUN_MANIFEST_GIT_BLOB=0e8d194632ff44c2468676b4895bb15d595386bc
HISTORICAL_RUN_MANIFEST_SHA256=b1b5f439f4c640983af0712565892822ba9e1dfc8680c34288caec5647158e6b
HISTORICAL_RUN_MANIFEST_BYTES=1171

HISTORICAL_BASE_MANIFEST_PATH=data/eval/manifest_r1.jsonl
HISTORICAL_BASE_MANIFEST_GIT_BLOB=0a2835d8b3789ffef068f436dd9ca1b6c448e8f6
HISTORICAL_BASE_MANIFEST_SHA256=5ea16026071764c7856b130d81a6d7f9be63618b0f467f6b454d84add22ee0eb
HISTORICAL_BASE_MANIFEST_BYTES=10892

HISTORICAL_Q16_N_EVENTS_4_PRESENT=true
HISTORICAL_ARTIFACT_MUTATED=false
```

Hai artifact trên vẫn giữ bằng chứng `4`. Git history không bị rewrite; current
effective authority mới là `3`.

## Effective mechanism and failure policy

`backend.aic.query_manifest.apply_btc_trake_authority_amendments` là resolver
duy nhất. Nó chỉ kích hoạt cho `query-p1-16-trake`, validate canonical artifact
và exact source identity, xóa effective `context_is_event`, rồi đặt
`n_events=required_frame_id_count=3`. Unrelated TRAKE rows giữ nguyên authority
của riêng chúng.

Missing artifact, invalid JSON/schema, unknown field, duplicate JSON key,
digest mismatch, wrong query ID, wrong task type, source mismatch, unequal
`authoritative_n_events`/`required_frame_id_count`, conflicting duplicate và
conflicting operator override đều dừng fail-closed; không fallback sang `4`
hoặc guessed `3`.

## Scope and immutability

```text
NON_SCOPE=PHASE1B_SEMANTICS,PHASE1C_INTENTS,PHASE2A_PLAN,ENGLISH_TRANSLATION_AUTHORITY,RETRIEVAL,OCR,ASR,FRONTEND,RANKING

Q16_PHASE1B_SEMANTIC_CLUE_COUNT=3
Q16_PHASE1B_SEMANTICS_CHANGED=false
PHASE1B_CHANGED=false
PHASE1C_CHANGED=false
PHASE2A_CHANGED=false
PER_CLUE_ENGLISH_DRAFT_CHANGED=false
TRANSLATION_INFERENCE_EXECUTED=false
RETRIEVAL_EXECUTED=false
OCR_EXECUTED=false
ASR_EXECUTED=false
PRODUCTION_DEFAULTS_CHANGED=false
RANKING_CHANGED=false
FRONTEND_CHANGED=false
GITATTRIBUTES_CHANGED=false
```

Phase1B vẫn có đúng ba clue `sem-001..sem-003`; Phase1C intents, Phase2A plans
và bốn Per-Clue English draft artifacts tại `8798cb9...` giữ nguyên Git-object
identity.

## Validation evidence

```text
Q16_N_EVENTS_TEST=PASS
Q16_3_FRAME_IDS_VALID=true
Q16_4_FRAME_IDS_REJECTED=true
Q16_2_FRAME_IDS_REJECTED=true
Q16_0_FRAME_IDS_REJECTED=true
Q16_UNRESOLVED_PREFLIGHT_ERROR_PRESENT=false
UNRELATED_TRAKE_NO_REGRESSION=true

TARGETED_Q16_TESTS=PASS — 14 passed
QUERY_MANIFEST_TESTS=PASS — 32 passed, 2 skipped
PREFLIGHT_TESTS=PASS — 15 passed
FREEZE_PACK_VALIDATOR_TESTS=PASS — 102 passed, 10 subtests passed
PHASE1B_REGRESSION=PASS — 97 passed
PHASE1C_REGRESSION=PASS — 86 passed
PHASE2A_REGRESSION=PASS — 110 passed
FULL_BACKEND_TESTS=PASS — 1701 passed, 7 skipped, 407 subtests passed, 1 warning
LINT=PASS
FORMAT_CHECK=PASS — 262 files already formatted
DIFF_CHECK=PASS
```

Full backend chạy trên exact-LF clone của `8798cb9...` cộng đúng implementation
diff. Default Windows checkout ban đầu chỉ phát hiện ba byte-hash failure CRLF
đã biết; exact-LF replay pass toàn bộ. Warning duy nhất là import warning hiện
hữu `faster-whisper is not installed`; ASR không được execute.

Exact operational preflight sau amendment:

```text
BTC_QUERY_SOURCE=GREEN
OFFICIAL_MANIFEST=GREEN — 25 rows; ids/types/package match
EXPECTED_COUNT=GREEN — 25/25
Q16_UNRESOLVED_PREFLIGHT_ERROR_PRESENT=false
QUERY_EN=RED — frozen Phase0B companion has q16 events_en width 4; effective authority requires 3
CORPUS=GREEN — n_rows=177321; n_shots=80776
KEYFRAMES=RED — configured keyframe root is missing
FULL_PREFLIGHT_STATUS=RED_EXPECTED_OUT_OF_SCOPE_INPUT_GATES
```

Preflight và final validator đều dùng authoritative `3`; chúng không disagree.
Preflight từ chối frozen English companion width `4` thay vì cho phép một pack
không đáng tin. Artifact companion bị khóa bởi Phase0B nên không được rewrite
trong amendment này.

## Phase0B baseline safety

```text
PHASE0B_LOCK_RECORD_MUTATED=false
PHASE0B_RUN_ARTIFACTS_MUTATED=false
PHASE0B_PERFORMANCE_REMEASUREMENT_EXECUTED=false
PHASE0B_LEGACY_RANKING_CHANGED=false
PRODUCTION_DEFAULTS_CHANGED=false

P95_LATENCY_CEILING_MS=2812
PEAK_RSS_CEILING_MIB=4891
```

Phase0B locked measurement vẫn là historical performance baseline và promotion
reference. New HEAD không được tuyên bố byte-identical với measured Phase0B
HEAD. Phase2B runtime GO vẫn false.

## English authority and next gate

```text
TRANSLATOR_PINNABLE=true
TRANSLATOR_DETERMINISTIC=true
TRANSLATOR_DETERMINISM_REUSED=true
REPEAT_DETERMINISM=100/100 PASS
TRANSLATION_DETERMINISM_RERUN=false

PHASE_2B_PER_CLUE_ENGLISH_AUTHORITY_STATUS=AUTHORITY_DRAFT_NEEDS_REMEDIATION
PER_CLUE_ENGLISH_QUERY_BINDING_UNRESOLVED=true
CURRENT_YEAR_CANDIDATE_TRANSLATION_SET_INCOMPLETE=true
CURRENT_YEAR_BINDING_RESOLVED_COUNT=0
CURRENT_YEAR_BINDING_FAILED_COUNT=41
CURRENT_YEAR_UNRESOLVED_COUNT=41

READY_FOR_PHASE_2B=false
READY_FOR_PHASE_2B_IMPLEMENTATION=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_IMPLEMENTATION_STARTED=false

REMAINING_BLOCKER_COUNT=1
REMAINING_BLOCKER_1=CURRENT_YEAR_CANDIDATE_TRANSLATION_SET_INCOMPLETE
CURRENT_ACTIVE_PHASE=PHASE_2B_PER_CLUE_ENGLISH_AUTHORITY_REMEDIATION
NEXT_ACTION=REMEDIATE_PHASE2B_PER_CLUE_ENGLISH_CANDIDATE_TRANSLATIONS_41_41
```

Lock này không authorize English remediation trong chính session này, không
authorize Phase2B implementation và không authorize runtime GO.

## Findings

```text
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=1
P2_DETAIL=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL

PUSHED=false
MERGED=false
```
