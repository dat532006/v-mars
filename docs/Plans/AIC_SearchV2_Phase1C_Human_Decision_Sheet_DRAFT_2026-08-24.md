# AIC Search V2 Phase 1C Human Decision Sheet — DRAFT — 2026-08-24

> `HUMAN_REVIEW_REQUIRED`. Không checkbox nào được pre-select. Tài liệu này không lock authority và không authorize implementation.

## Fast status

```text
BASE_CHECKPOINT_SHA=0e481346a74da8f87756ffeae98b72e187fd9758
DETECTOR_VERSION_PROPOSED=capability-intents-v1
INTENT_SCHEMA_VERSION_PROPOSED=capability-intent-schema-v1
HUMAN_DECISION_COUNT=20
HUMAN_APPROVAL_COMPLETE=false
PHASE_1C_AUTHORITY_LOCKED=false
PHASE_1C_EXECUTABLE=false
READY_FOR_PHASE_1C_IMPLEMENTATION=false

CURRENT_YEAR_RAW_QUERY_COUNT=25
CURRENT_YEAR_UNIQUE_QUERY_COUNT=24
CURRENT_YEAR_SEMANTIC_CLUE_COUNT=41
CURRENT_YEAR_LABEL_CANDIDATE_COUNT=42
CURRENT_YEAR_UNRESOLVED_SUFFIX_COUNT=1
CANDIDATE_INTENT_JSONL_SHA256=b8f4784333a3de90e74fa658e2ce9bdf2c5bd401d61b7be344b522ee09bb55b8
```

Human cần review contract, 41 clue rows, q12 unresolved suffix, registry, FN denominator, 18 synthetic edges và 4 historical-only rows. `machine_derived_candidate` không phải GT/human label/frozen label.

## P1C-D001 — C3 sidecar/envelope shape

- **Question:** Chọn wrapper riêng V1 hay mutate Phase 1B?
- **Options:** A: wrapper riêng như packet; B: mutate Phase 1B V2; C: defer.
- **Recommendation:** Option A.
- **Evidence:** Giữ Phase 1B bytes/digest bất biến.
- **Risk if wrong:** Mutate phá authority/digest Phase 1B.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D002 — Plan vs clue representation

- **Question:** Chọn scope representation nào?
- **Options:** A: mọi intent per clue + aggregate; B: plan_intents + clue_intents với scope registry không overlap; C: applies_to_clue_ids.
- **Recommendation:** Option B.
- **Evidence:** Future channel cần clue binding; query type/multi-shot là plan signal.
- **Risk if wrong:** Duplicated state có thể bất đồng hoặc mất clue routing.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D003 — Confidence enum

- **Question:** Phê duyệt `exact|conservative|unknown`?
- **Options:** A: exact/conservative/unknown; B: high/low/unknown; C: numeric float.
- **Recommendation:** Option A.
- **Evidence:** Không có calibration authority.
- **Risk if wrong:** Float tạo fake probability; enum mơ hồ đổi bytes.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D004 — Reason/order

- **Question:** Phê duyệt closed reason registry và total order?
- **Options:** A: registry/order trong packet; B: arbitrary prose; C: defer registry.
- **Recommendation:** Option A.
- **Evidence:** Canonical bytes cần machine-stable reasons.
- **Risk if wrong:** Free text/iteration order gây nondeterminism.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D005 — Visual default

- **Question:** Mọi semantic clue không rỗng có `visual=true` conservative?
- **Options:** A: bật conservative default; B: chỉ literal visual; C: disable visual intents.
- **Recommendation:** Option A.
- **Evidence:** Visual per-clue là backbone; false negative nguy hiểm hơn advisory positive.
- **Risk if wrong:** Tắt default có thể bỏ optional work; bật tăng later cost.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D006 — Multi-shot rule

- **Question:** Cho multi_shot plan signal từ multi-clue và exact sequence literals?
- **Options:** A: cả hai signals; B: chỉ clue_count>1; C: không detect v1.
- **Recommendation:** Option A.
- **Evidence:** q6/q13/q18/q19 có one-clue sequence evidence; n-clue chỉ là advisory.
- **Risk if wrong:** Overclaim real shots hoặc bỏ sequence one-clue.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D007 — Temporal rules

- **Question:** Dùng role event, temporal constraints và TRAKE event signals?
- **Options:** A: closed structural set; B: generic NLP temporal; C: disable.
- **Recommendation:** Option A.
- **Evidence:** Đều là exact Phase 1B fields/typed input.
- **Risk if wrong:** Generic NLP leak; disable tạo FN.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D008 — OCR registry

- **Question:** Phê duyệt sáu clue-bound OCR reason families và q12 unresolved suffix?
- **Options:** A: registry trong packet; B: generic number=>OCR; C: OCR disabled.
- **Recommendation:** Option A.
- **Evidence:** R1_NEW q3/q4/q9/q15/q17/q23; q12 suffix là explicit risk.
- **Risk if wrong:** Broad number rule conflates count; narrow rule có FN.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D009 — ASR policy

- **Question:** Cho ASR desired intent dù channel chưa authorized?
- **Options:** A: exact instructional-speech candidate; runtime unavailable; B: no ASR labels; C: any speech mention.
- **Recommendation:** Option A.
- **Evidence:** q22 cần spoken instructional content; artifact execution authority absent.
- **Risk if wrong:** Conflating useful với executable hoặc overtrigger people talking.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D010 — Count registry

- **Question:** Phê duyệt quantity constraints + closed object/question literals?
- **Options:** A: closed registry; B: every number/count word; C: only Phase1B quantities.
- **Recommendation:** Option A.
- **Evidence:** Covers exact R1_NEW object counts while excluding displayed-number QA.
- **Risk if wrong:** Count/OCR conflation or avoidable FN.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D011 — Relation vs comparison

- **Question:** Phê duyệt spatial relation vs threshold/ordinal comparison distinction?
- **Options:** A: separate registries; allow both; B: merge intents; C: infer freely.
- **Recommendation:** Option A.
- **Evidence:** C3 freezes two names; q1/q11 and synthetic co-existence edge.
- **Risk if wrong:** Overlap undefined or ontology violated.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D012 — Negation

- **Question:** Dùng bounded Phase1B warning + exact `Không tính` clue?
- **Options:** A: bounded signal; B: generic NLP negation; C: disable.
- **Recommendation:** Option A.
- **Evidence:** q15 exact Phase1B warning; intent không prove absence.
- **Risk if wrong:** Generic absence reasoning unsafe; disable loses candidate.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D013 — QA authority

- **Question:** Dùng exact `query_type=qa` plan signal?
- **Options:** A: typed input only; B: punctuation/question words; C: disable.
- **Recommendation:** Option A.
- **Evidence:** 4 current-year QA plans have typed source authority.
- **Risk if wrong:** Punctuation can misclassify task semantics.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D014 — TRAKE authority

- **Question:** Dùng exact `query_type=trake` plan signal?
- **Options:** A: typed input only; B: OLD E-label lexical broadening; C: disable.
- **Recommendation:** Option A.
- **Evidence:** q16 typed current-year source.
- **Risk if wrong:** OLD leakage or missed typed signal.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D015 — Symbolic v1

- **Question:** Giữ symbolic disabled/unknown khi current-year denominator 0?
- **Options:** A: reserved unknown, synthetic/historical only; B: import R3_OLD parser; C: add broad arrows rule.
- **Recommendation:** Option A.
- **Evidence:** R1_NEW không có strong symbolic authority.
- **Risk if wrong:** Historical overfit; false 0% FN claim.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D016 — Phase1B status mapping

- **Question:** Phê duyệt complete/partial/raw_only/source_failed/invalid behavior?
- **Options:** A: exact mapping trong packet; B: classify raw text on raw_only; C: repair invalid input.
- **Recommendation:** Option A.
- **Evidence:** Preserves Phase 1B trust boundary and raw suffix.
- **Risk if wrong:** Hallucinated clues or tamper repair.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D017 — Canonical digest

- **Question:** Phê duyệt canonical JSON/digest fields/order?
- **Options:** A: Phase1A/1B-compatible rules; B: insertion order/default JSON; C: include timestamp/rationale.
- **Recommendation:** Option A.
- **Evidence:** Snapshot/budget later cần stable fingerprint.
- **Risk if wrong:** Nondeterministic or machine-dependent digest.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D018 — FN gate

- **Question:** Phê duyệt approved-positive TP/FN denominators và zero policy?
- **Options:** A: per-intent report; zero unresolved; B: aggregate only; C: machine labels as GT.
- **Recommendation:** Option A.
- **Evidence:** Reviewed plan requires FN report and no denominator shrink.
- **Risk if wrong:** Circular eval, hidden gaps, false 0%.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D019 — Fallback/rollback

- **Question:** Phê duyệt raw baseline immunity và IGNORE INTENTS rollback?
- **Options:** A: raw unchanged once; ignore intents; B: disabled intent prunes; C: detector failure fails search.
- **Recommendation:** Option A.
- **Evidence:** Core master-plan invariant.
- **Risk if wrong:** Recall regression or new single point of failure.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER
## P1C-D020 — Allowlist/promotion

- **Question:** Phê duyệt pure/offline allowlist và freeze procedure?
- **Options:** A: narrow 4-file future allowlist; query_plan excluded; B: include runtime/service; C: auto-promote candidate.
- **Recommendation:** Option A.
- **Evidence:** Phase 1C implementation ticket must remain isolated.
- **Risk if wrong:** Scope creep, unfrozen fixture, EOL drift.
- **Human status:** `PENDING_HUMAN_DECISION`

- [ ] APPROVE RECOMMENDATION
- [ ] MODIFY
- [ ] REJECT / DEFER

## Final human sign-off — intentionally pending

- [ ] Mọi P1C-D001..D020 có quyết định explicit.
- [ ] Mọi current-year candidate được approve/modify/reject, gồm q12 unresolved OCR suffix.
- [ ] False-negative denominator và threshold được khóa.
- [ ] Stable EOL/hash policy được khóa trước freeze.
- [ ] Exact approved JSONL bytes/hash được freeze trong action riêng.
- [ ] Human authorizes implementation trong action riêng.

```text
HUMAN_APPROVAL_COMPLETE=false
PHASE_1C_AUTHORITY_LOCKED=false
PHASE_1C_EXECUTABLE=false
PHASE_1C_IMPLEMENTATION_STARTED=false
```
