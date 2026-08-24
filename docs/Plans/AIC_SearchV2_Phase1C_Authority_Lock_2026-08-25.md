# AIC Search V2 Phase 1C — Authority Lock

This manifest certifies the exact human-reviewed Phase 1C authority content. It does not copy, rename, or recompute the locked source artifacts.

```text
LOCK_TYPE=HUMAN_AUTHORITY_LOCK

LOCKED_AUTHORITY_CONTENT_SHA=a88459671832744fb9ce4804aae0d44865a96919
LOCKED_AUTHORITY_PACKET_PATH=docs/Plans/AIC_SearchV2_Phase1C_Authority_Packet_DRAFT_2026-08-24.md
LOCKED_DECISION_SHEET_PATH=docs/Plans/AIC_SearchV2_Phase1C_Human_Decision_Sheet_DRAFT_2026-08-24.md
LOCKED_INTENT_JSONL_PATH=docs/Plans/AIC_SearchV2_Phase1C_Intent_Fixtures_CANDIDATE_2026-08-24.jsonl
LOCKED_INTENT_JSONL_GIT_BLOB=3cdb9f9585ca328d94c7828eb77856252daa89f4
LOCKED_INTENT_JSONL_SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
LOCKED_INTENT_JSONL_BYTES=102528
LOCKED_INTENT_JSONL_LF_COUNT=64
LOCKED_INTENT_JSONL_CRLF_COUNT=0
LOCKED_INTENT_JSONL_FINAL_LF=true
LOCKED_INTENT_JSONL_BOM=false

D001_D020_REVIEW_COMPLETE=true
P0_REMAINING=0
P1_REMAINING=0
P2_REMAINING=1
P2_DETAIL=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL

DETECTOR_VERSION=capability-intents-v1
INTENT_SCHEMA_VERSION=capability-intent-schema-v1
CONFIDENCE_ENUM=exact|conservative|unknown
C3_INTENT_COUNT=12
REASON_CODE_COUNT=27

Q12_OCR_AUTHORITY=HUMAN_POSITIVE_UNRESOLVED_COVERAGE_OPTION_A
Q12_RUNTIME_CLUE_BINDING=NONE
Q12_FAKE_CLUE_CREATED=false
Q12_REMAINS_IN_FN_DENOMINATOR=true
OCR_HUMAN_POSITIVE=8
OCR_SIMULATED_DETECTED=7
OCR_ALLOWED_KNOWN_FN=1
OCR_KNOWN_FN=query-p1-12-kis
OCR_OTHER_FN_ALLOWED=false

SYMBOLIC_HUMAN_POSITIVE=0
ZERO_DENOMINATOR_POLICY=UNRESOLVED_NOT_ZERO_ERROR

OLD_AUTHORITY_SEPARATION_PRESERVED=true
CURRENT_YEAR_R2_R3_AUTHORITY_CLAIMED=false
RAW_BASELINE_UNCHANGED_INVARIANT=true
NO_RECALL_PRUNING=true
INTENTS_ADVISORY_ONLY=true

HUMAN_APPROVAL_COMPLETE=true
PHASE_1C_HUMAN_REVIEW_COMPLETE=true
PHASE_1C_AUTHORITY_LOCKED=true
PHASE_1C_AUTHORITY_LOCKED_BY_HUMAN=true
PHASE_1C_AUTHORITY_INDEPENDENTLY_VERIFIED=false
PHASE_1C_EXECUTABLE=true
PHASE_1C_IMPLEMENTATION_STARTED=false
READY_FOR_PHASE_1C_IMPLEMENTATION=true
GO_PHASE_1C_IMPLEMENTATION=true
```

## Locked C3 ontology

```json
["visual","multi_shot","temporal","ocr","asr","count","relation","comparison","negation","qa","trake","symbolic"]
```

## Future Phase 1C implementation allowlist

1. `backend/aic/search_v2/capability_intents.py`
2. `backend/aic/search_v2/__init__.py`
3. `tests/test_aic_search_v2_capability_intents.py`
4. `tests/fixtures/aic_search_v2_phase1c_intents_v1.jsonl`

There is no default permission to modify `query_plan.py`, `semantic_structurer.py`, `service.py`, API, frontend, retrieval, OCR loader, ASR runtime, ranking, or workspace paths. Any additional implementation path requires an authority expansion before modification.

## Lock semantics

- This lock pins the exact authority content at `a88459671832744fb9ce4804aae0d44865a96919`.
- The future lock-record commit certifies this previously reviewed content; it does not replace or recompute `LOCKED_AUTHORITY_CONTENT_SHA`.
- Any change to the locked authority packet, decision sheet, or intent JSONL requires a new reviewed authority version and a new lock.
- Runtime implementation must not consume mutable or unpinned candidate bytes.
- The review JSONL is a human-review projection. Future fixture promotion must read the exact locked candidate through Git object bytes and apply only the authorized deterministic mechanical expansion to fixed four plan records and eight clue records for successful sidecars, then pin and prove the promoted fixture hash. No promotion occurs in this lock action.
- Checkout EOL hygiene remains a non-blocking P2. Source-authority verification must use Git blob bytes; this lock does not change `.gitattributes`.
