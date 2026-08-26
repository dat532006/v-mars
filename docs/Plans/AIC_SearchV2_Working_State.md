# AIC Search V2 — Working State

> Canonical handoff/checkpoint index.
> This document summarizes current state but does not override exact code,
> pinned Git SHAs, frozen fixture hashes, approved authority, or test evidence.

Last updated: `2026-08-26` — Phase 2B source identity semantic self-replay remediated; primary V2 equality gate remains open; performance gates not run

## Authority hierarchy

1. Exact code at pinned Git SHA.
2. Independently verified evidence where available.
3. Human-approved pinned authority.
4. This Working State.
5. Older reports/plans.
6. Inference.

## Executive state

```text
SEARCH_V2_STATUS=IN_PROGRESS

LAST_COMPLETED_PHASE=PHASE_2A
LAST_SELF_VALIDATED_PHASE=PHASE_2B
LAST_INDEPENDENTLY_VERIFIED_PHASE=PHASE_2A

CURRENT_ACTIVE_PHASE=PHASE_2B_PROMOTION_FINDINGS_REMEDIATION
NEXT_PLANNED_PHASE=PHASE_2B_PROMOTION_FINDINGS_REMEDIATION
NEXT_ACTION=RECONCILE_PRIMARY_V2_DISCREPANCY_THEN_INDEPENDENT_REVIEW_PHASE_2B_SOURCE_IDENTITY_REMEDIATION

PHASE_1A_STATUS=VERIFIED
PHASE_1B_STATUS=VERIFIED

PHASE_1B_IMPLEMENTATION_COMPLETE=true
PHASE_1B_SELF_VALIDATION_PASS=true
PHASE_1B_INDEPENDENTLY_VERIFIED=true

READY_FOR_PHASE_1C=false
READY_FOR_PHASE_1C_INDEPENDENT_REVIEW=false

PHASE_1C_STATUS=VERIFIED
PHASE_1C_AUTHORITY_CANDIDATE_SHA=a88459671832744fb9ce4804aae0d44865a96919
PHASE_1C_AUTHORITY_DRAFT_SHA=a988eff9b242e6e012629eba121b2c84a1cbb783
PHASE_1C_AUTHORITY_CANDIDATE_PARENT_SHA=a988eff9b242e6e012629eba121b2c84a1cbb783
PHASE_1C_HUMAN_REVIEWED_INTENT_JSONL_SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
PHASE_1C_LOCKED_AUTHORITY_CONTENT_SHA=a88459671832744fb9ce4804aae0d44865a96919
PHASE_1C_LOCKED_INTENT_JSONL_GIT_BLOB=3cdb9f9585ca328d94c7828eb77856252daa89f4
PHASE_1C_LOCKED_INTENT_JSONL_SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
PHASE_1C_AUTHORITY_LOCK_RECORD=docs/Plans/AIC_SearchV2_Phase1C_Authority_Lock_2026-08-25.md
HUMAN_APPROVAL_COMPLETE=true
PHASE_1C_HUMAN_REVIEW_COMPLETE=true
PHASE_1C_AUTHORITY_LOCKED=true
PHASE_1C_AUTHORITY_LOCKED_BY_HUMAN=true
PHASE_1C_AUTHORITY_INDEPENDENTLY_VERIFIED=false
PHASE_1C_EXECUTABLE=true
PHASE_1C_IMPLEMENTATION_STARTED=true
PHASE_1C_IMPLEMENTATION_COMPLETE=true
PHASE_1C_SELF_VALIDATION_PASS=true
PHASE_1C_INDEPENDENTLY_VERIFIED=true
READY_FOR_PHASE_1C_AUTHORITY_FREEZE=false
READY_FOR_PHASE_1C_IMPLEMENTATION=false
READY_FOR_PHASE_2A=false

PHASE_2A_STATUS=VERIFIED
PHASE_2A_AUTHORITY_PACKET=docs/Plans/AIC_SearchV2_Phase2A_Authority_Packet_DRAFT_2026-08-25.md
PHASE_2A_DECISION_SHEET=docs/Plans/AIC_SearchV2_Phase2A_Human_Decision_Sheet_DRAFT_2026-08-25.md
PHASE_2A_CANDIDATE_FIXTURES=docs/Plans/AIC_SearchV2_Phase2A_Budget_Fixtures_CANDIDATE_2026-08-25.jsonl
PHASE_2A_HUMAN_REVIEWED_FIXTURES_SHA256=33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26
PHASE_2A_CANDIDATE_PROFILE_ID=P2A-PROFILE-SAFE-CANDIDATE-V1
PHASE_2A_CANDIDATE_PROFILE_DIGEST=035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756
PHASE_2A_LOCKED_AUTHORITY_CONTENT_SHA=ae1af4def81c6d5170308312ec4c9eeefd5b8ab9
PHASE_2A_SOURCE_PIN_COMMIT_SHA=0e4a006eac3b9228d25905525bebd1bdf9b3b5a3
PHASE_2A_LOCKED_PROFILE_ID=P2A-PROFILE-SAFE-CANDIDATE-V1
PHASE_2A_LOCKED_PROFILE_DIGEST=035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756
PHASE_2A_LOCKED_BUDGET_JSONL_SHA256=33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26
PHASE_2A_AUTHORITY_LOCK_RECORD=docs/Plans/AIC_SearchV2_Phase2A_Authority_Lock_2026-08-25.md
PHASE_2A_HUMAN_REVIEW_COMPLETE=true
PHASE_2A_AUTHORITY_LOCKED=true
PHASE_2A_AUTHORITY_LOCKED_BY_HUMAN=true
PHASE_2A_AUTHORITY_INDEPENDENTLY_VERIFIED=false
PHASE_2A_EXECUTABLE=true
PHASE_2A_IMPLEMENTATION_STARTED=true
PHASE_2A_IMPLEMENTATION_COMPLETE=true
PHASE_2A_SELF_VALIDATION_PASS=true
PHASE_2A_INDEPENDENTLY_VERIFIED=true
READY_FOR_PHASE_2A_AUTHORITY_FREEZE=false
READY_FOR_PHASE_2A_IMPLEMENTATION=false

PHASE2A_BLOCKER_COUNT=0
PHASE2A_P0_COUNT=0
PHASE2A_P1_COUNT=0
PHASE2A_P2_COUNT=1
PHASE2A_P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL

PHASE0B_MEASUREMENT_BASE_SHA=ec4bdb940190ce4379674520b6b6106c381c6c65
PHASE0B_MEASUREMENT_CANDIDATE_SHA=056acdcb837ff353d1adb87435462e38f9d6a212
PHASE0B_HUMAN_REVIEW_SHA=d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60
PHASE0B_LOCKED_AUTHORITY_CONTENT_SHA=d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60
PHASE0B_MEASUREMENT_MANIFEST=docs/Plans/AIC_SearchV2_Phase0B_Measurement_Manifest_CANDIDATE_2026-08-25.json
PHASE0B_ORIGINAL_MEASUREMENT_MANIFEST_SHA256=8755bb810eaa030af16735ab0cdc1877922ab78b106cb41f1a1ef10bc3b0c622
PHASE0B_ORIGINAL_MEASUREMENT_MANIFEST_CANONICAL_DIGEST=aa17a81c5d7af98908fb9428aa10aed2b59d308e3dafd34c5bd2b9686132bdde
PHASE0B_MEASUREMENT_MANIFEST_SHA256=27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0
PHASE0B_MEASUREMENT_MANIFEST_CANONICAL_DIGEST=be6c9e098ac321d492659c718571ddb72376db591577c35e0bcf00d59607fd6b
PHASE0B_REVIEWED_MANIFEST_SHA256=27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0
PHASE0B_REVIEWED_MANIFEST_CANONICAL_DIGEST=be6c9e098ac321d492659c718571ddb72376db591577c35e0bcf00d59607fd6b
PHASE0B_AUTHORITY_PACKET=docs/Plans/AIC_SearchV2_Phase0B_Measurement_Authority_Packet_DRAFT_2026-08-25.md
PHASE0B_BASELINE_REPORT=docs/Reports/AIC_SearchV2_Phase0B_Exact_Current_Baseline_2026-08-25.md
PHASE0B_HUMAN_DECISION_SHEET=docs/Plans/AIC_SearchV2_Phase0B_Human_Decision_Sheet_DRAFT_2026-08-25.md
PHASE0B_AUTHORITY_LOCK_RECORD=docs/Plans/AIC_SearchV2_Phase0B_Authority_Lock_2026-08-25.md
PHASE0B_RUN_DIRECTORY=runs/search_v2_phase0b/20260825T1007_ec4bdb9
PHASE0B_RUN_ARTIFACT_COUNT=15
PHASE0B_QUERY_COUNT=25
PHASE0B_QUERY_UNIQUE_COUNT=24
PHASE0B_SEMANTIC_REPLAY_COUNT=3
PHASE0B_WARM_SAMPLE_COUNT=75
PHASE0B_MEASURED_ARM_CALLS=225
PHASE0B_SUCCESSFUL_ARM_CALLS=225
PHASE0B_DEGRADED_QUERY_COUNT=0
PHASE0B_FAILURE_COUNT=0
PHASE0B_PRODUCTION_P50_MS=1356.393
PHASE0B_PRODUCTION_P95_MS=2556.1643
PHASE0B_PRODUCTION_MAX_MS=3685.9931
PHASE0B_PEAK_RSS_BYTES=4661489664
PHASE0B_PEAK_RSS_MIB=4445.543
PHASE0B_RSS_INTERVAL_MS=50
PHASE0B_PERCENTILE_METHOD=NEAREST_RANK
PHASE0B_BLOCKER_COUNT=0
PHASE0B_P0_COUNT=0
PHASE0B_P1_COUNT=0
PHASE0B_P2_COUNT=1
PHASE0B_P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
PHASE0B_OCR_INCREMENTAL_RUNTIME_COST=NOT_MEASURED
PHASE0B_GPU_MEMORY_AUTHORITATIVE=false
PHASE0B_PRODUCTION_CODE_CHANGED=false
PHASE0B_TEST_CODE_CHANGED=false
PHASE0B_PHASE2B_CODE_CHANGED=false
PHASE0B_RUNTIME_SEARCH_V2_WIRING_CHANGED=false
PHASE0B_PRODUCTION_DEFAULTS_CHANGED=false
PHASE0B_RANKING_CHANGED=false
PHASE0B_FRONTEND_CHANGED=false
PHASE0B_GITATTRIBUTES_CHANGED=false

PHASE0B_MEASUREMENT_RUN_COMPLETE=true
PHASE0B_MEASUREMENT_REPRODUCIBLE=true
PHASE0B_MEASUREMENT_AUTHORITY_STATUS=HUMAN_LOCKED
PHASE0B_MEASUREMENT_AUTHORITY_PRESENT=true
PHASE0B_AUTHORITY_LOCKED=true
PHASE0B_AUTHORITY_LOCKED_BY_HUMAN=true
PHASE0B_HUMAN_DECISION_COUNT=25
PHASE0B_HUMAN_REVIEW_COMPLETE=true
PHASE0B_HUMAN_APPROVAL_COMPLETE=true
P95_LATENCY_CEILING_MS=2812
LATENCY_HEADROOM_MS=255.8357
LATENCY_HEADROOM_PERCENT=10.01
PEAK_RSS_CEILING_MIB=4891
PEAK_RSS_CEILING_BYTES=5128585216
PEAK_RSS_CEILING_UNIT=MiB
RSS_HEADROOM_MIB=445.457
RSS_HEADROOM_PERCENT=10.02
READY_FOR_PHASE0B_HUMAN_REVIEW=false
READY_FOR_PHASE0B_AUTHORITY_FREEZE=false
COLD_POLICY=REFERENCE_ONLY_NO_GATE
OCR_MEASUREMENT_POLICY=BEFORE_OCR_ENABLED_GO
PHASE2B_IMPLEMENTATION_POLICY=YES_AFTER_EXPLICIT_LOCK
PHASE2B_RUNTIME_GATE_POLICY=FULL_GATE_SET
IDENTITY_INVALIDATION_POLICY=STRICT_IDENTITY_INVALIDATION
CORPUS_INVALIDATION_POLICY=ANY_CONSUMED_FILE_DRIFT_INVALIDATES
MACHINE_PORTABILITY_POLICY=SEMANTIC_REPLAY_PLUS_PERFORMANCE_REMEASURE
PHASE2B_RUNTIME_GO_BLOCKED_BY_MEASUREMENT_AUTHORITY=false
PHASE2B_RUNTIME_GO_BLOCKED_BY_RESOURCE_CEILINGS=false
PHASE2B_IMPLEMENTATION_AUTHORITY_BLOCKER_COUNT=0
PHASE2B_RUNTIME_PROMOTION_STATUS=FAILED_PENDING_REMEDIATION_REVIEW_AND_RERUN
PHASE_2B_IMPLEMENTATION_STARTED=true
PHASE_2B_IMPLEMENTATION_STATUS=PROMOTION_SOURCE_IDENTITY_REMEDIATED_PENDING_INDEPENDENT_REVIEW
PHASE_2B_STATUS=PROMOTION_SOURCE_IDENTITY_REMEDIATED_WITH_PRIMARY_SAFETY_GATE_OPEN
PHASE_2B_IMPLEMENTATION_CODE_HEAD=3c78e0fde9f3efbc847464c60213a8cc3b48022e
PHASE_2B_IMPLEMENTATION_REPORT=docs/Reports/AIC_SearchV2_Phase2B_Runtime_Implementation_2026-08-25.md
PHASE_2B_REMEDIATION_REPORT=docs/Reports/AIC_SearchV2_Phase2B_Runtime_Remediation_2026-08-25.md
PHASE_2B_FINAL_P1_REMEDIATION_BASE_SHA=a9e9359255e873df4f23ed026341f589faab7c85
PHASE_2B_FINAL_P1_CODE_HEAD=3a39d88ab0e728f78a7a6ff822ecca6a018ca8ec
PHASE_2B_FINAL_P1_REMEDIATION_REPORT=docs/Reports/AIC_SearchV2_Phase2B_Final_P1_Remediation_2026-08-25.md
PHASE_2B_FINAL_P1_SELF_TEST_STATUS=PASS
PHASE_2B_FINAL_P1_INDEPENDENTLY_REVIEWED=false
PHASE_2B_FINAL_P1_INDEPENDENT_REVIEW_REPORT=docs/Reports/AIC_SearchV2_Phase2B_Final_P1_Independent_Review_2026-08-25.md
PHASE_2B_FINAL_P1_REVIEW_BLOCKER_COUNT=0
PHASE_2B_FINAL_P1_REVIEW_P0_COUNT=0
PHASE_2B_FINAL_P1_REVIEW_P1_COUNT=1
PHASE_2B_FINAL_P1_REVIEW_P2_COUNT=1
PHASE_2B_FINAL_P1_REVIEW_OPEN_P1=RELEASE_LEASE_SETUP_FAILURE_CAPACITY_LEAK
PHASE_2B_LEASE_SETUP_REMEDIATION_BASE_SHA=7077e5561dac7ae25886ec61b26de7952e37aa06
PHASE_2B_LEASE_SETUP_CODE_HEAD=3c78e0fde9f3efbc847464c60213a8cc3b48022e
PHASE_2B_LEASE_SETUP_REMEDIATION_REPORT=docs/Reports/AIC_SearchV2_Phase2B_Lease_Setup_Gap_Remediation_2026-08-25.md
PHASE_2B_LEASE_SETUP_SELF_TEST_STATUS=PASS
PHASE_2B_LEASE_SETUP_INDEPENDENTLY_REVIEWED=true
PHASE_2B_LEASE_SETUP_INDEPENDENT_REVIEW_BASE_SHA=caefa38c2f2e140a235aa90011d8a6fedec2f90c
PHASE_2B_LEASE_SETUP_INDEPENDENT_REVIEW_REPORT=docs/Reports/AIC_SearchV2_Phase2B_Lease_Setup_Gap_Independent_Review_2026-08-25.md
PHASE_2B_LEASE_SETUP_INDEPENDENT_REVIEW_STATUS=PASS
PHASE_2B_IMPLEMENTATION_INDEPENDENTLY_REVIEWED=true
PHASE_2B_INDEPENDENT_REVIEW_REPORT=docs/Reports/AIC_SearchV2_Phase2B_Runtime_Independent_Review_2026-08-25.md
PHASE_2B_REMEDIATION_INDEPENDENT_REVIEW_REPORT=docs/Reports/AIC_SearchV2_Phase2B_Runtime_Remediation_Independent_Review_2026-08-25.md
PHASE_2B_INDEPENDENT_REVIEW_BLOCKER_COUNT=0
PHASE_2B_INDEPENDENT_REVIEW_P0_COUNT=0
PHASE_2B_INDEPENDENT_REVIEW_P1_COUNT=3
PHASE_2B_INDEPENDENT_REVIEW_P2_COUNT=1
PHASE_2B_INDEPENDENT_REVIEW_P1_1=UNBOUNDED_POST_TIMEOUT_WORKER_ACCUMULATION
PHASE_2B_INDEPENDENT_REVIEW_P1_2=UNSERIALIZED_PINNED_TRANSLATOR_FALLBACK
PHASE_2B_INDEPENDENT_REVIEW_P1_3=AUTHORIZED_OCR_WORK_SILENTLY_VETOED_BY_SECOND_GATE
PHASE_2B_OPEN_REVIEW_P1_COUNT=0
PHASE_2B_REMEDIATION_SELF_TEST_STATUS=PASS
PHASE_2B_REMEDIATION_INDEPENDENTLY_REVIEWED=true
PHASE_2B_REMEDIATION_REVIEW_BLOCKER_COUNT=0
PHASE_2B_REMEDIATION_REVIEW_P0_COUNT=0
PHASE_2B_REMEDIATION_REVIEW_P1_COUNT=1
PHASE_2B_REMEDIATION_REVIEW_P2_COUNT=1
PHASE_2B_REMEDIATION_REVIEW_OPEN_P1=NATIVE_CAPACITY_LEAK_ON_EXECUTOR_CONSTRUCTION_FAILURE
SEARCH_V2_DEFAULT_ENABLED=false
PRODUCTION_DEFAULTS_CHANGED=false
LEGACY_RANKING_CHANGED=false
PRIMARY_WORKTREE_FINGERPRINT_FORENSIC_STATUS=RECONCILED
PRIMARY_WORKTREE_FINGERPRINT_ROOT_CAUSE=FINGERPRINT_METHOD_DEFECT
PRIMARY_HISTORICAL_CONTENT_UNCHANGED_PROVEN=true
Q16_LOCK_SAFETY_HOLD=false
Q16_LOCK_SAFE_TO_USE_AS_NEXT_BASE=true
PRIMARY_WORKTREE_FINGERPRINT_FORENSIC_REPORT=docs/Reports/AIC_SearchV2_Primary_Worktree_Fingerprint_Forensic_2026-08-25.md
PRIMARY_WORKTREE_FINGERPRINT_V2=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
BTC_Q16_TRAKE_AUTHORITY_STATUS=HUMAN_LOCKED
BTC_Q16_TRAKE_N_EVENTS=3
BTC_Q16_TRAKE_SUBMISSION_FRAME_ID_COUNT=3
BTC_Q16_TRAKE_REQUIRED_FRAME_ID_COUNT=3
BTC_Q16_TRAKE_HISTORICAL_ASSUMPTION=4
BTC_Q16_TRAKE_HISTORICAL_ASSUMPTION_STATUS=SUPERSEDED
BTC_Q16_TRAKE_AUTHORITY_AMENDMENT_STATUS=HUMAN_LOCKED
BTC_Q16_TRAKE_AUTHORITY_LOCK_RECORD=docs/Plans/AIC_SearchV2_BTC_Q16_TRAKE_Authority_Lock_2026-08-25.md
BTC_Q16_TRAKE_AUTHORITY_CONTENT_SHA=1d0e1b0385434000d7bce3b481479bd3059a5dd6
Q16_PHASE1B_SEMANTIC_CLUE_COUNT=3
Q16_PHASE1B_SEMANTICS_CHANGED=false
Q16_TRANSLATION_BINDING_CHANGED=false
PHASE_2B_PER_CLUE_ENGLISH_AUTHORITY_STATUS=HUMAN_LOCKED
PER_CLUE_ENGLISH_QUERY_BINDING_UNRESOLVED=false
CURRENT_YEAR_CANDIDATE_TRANSLATION_SET_COMPLETE=true
CURRENT_YEAR_CANDIDATE_TRANSLATION_SET_INCOMPLETE=false
CURRENT_YEAR_BINDING_ROW_COUNT=41
CURRENT_YEAR_BINDING_RESOLVED_COUNT=41
CURRENT_YEAR_BINDING_FAILED_COUNT=0
CURRENT_YEAR_UNRESOLVED_COUNT=0
CURRENT_YEAR_HUMAN_REVIEW_ROW_COUNT=41
CURRENT_YEAR_HUMAN_APPROVE_COUNT=19
CURRENT_YEAR_HUMAN_MODIFY_COUNT=22
CURRENT_YEAR_HUMAN_REJECT_COUNT=0
REJECTED_REQUIRED_BINDING_COUNT=0
TRANSLATOR_DETERMINISM_STATUS=PASS_REUSED_100_OF_100
TRANSLATION_AUTHORITY_REVIEW_STATUS=HUMAN_REVIEW_COMPLETE
CURRENT_YEAR_EFFECTIVE_BINDINGS=HUMAN_ACCEPTED_41_OF_41
MODEL_CANDIDATE_QUALITY_GATE=SUPERSEDED_BY_HUMAN_REVIEW
TRANSLATION_QUALITY_STATUS=NOT_ASSERTED_AS_MODEL_QUALITY
PHASE_2B_PER_CLUE_ENGLISH_BLOCKER_COUNT=0
PHASE_2B_PER_CLUE_ENGLISH_BLOCKERS=NONE
PHASE_2B_IMPLEMENTATION_BLOCKER_COUNT=0
PER_CLUE_ENGLISH_AUTHORITY_BLOCKER_COUNT=0
REMAINING_BLOCKER_COUNT=0
REMAINING_BLOCKER=NONE
PHASE_2B_PER_CLUE_ENGLISH_AUTHORITY_PACKET=docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Authority_Packet_HUMAN_REVIEWED_CANDIDATE_2026-08-25.md
PHASE_2B_PER_CLUE_ENGLISH_AUTHORITY_PACKET_GIT_BLOB=718f036453c5b053067fddf43a8bc2374a34fe39
PHASE_2B_PER_CLUE_ENGLISH_AUTHORITY_PACKET_SHA256=68e6071f602ef9dff8d3ab38c4bd3ae84842ded1c8a58de7077462faeda2c55d
PHASE_2B_PER_CLUE_ENGLISH_DECISION_SHEET=docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Human_Decision_Sheet_APPROVED_2026-08-25.md
PHASE_2B_PER_CLUE_ENGLISH_DECISION_SHEET_GIT_BLOB=e3a38321253942727793b3c190264c63fa048812
PHASE_2B_PER_CLUE_ENGLISH_DECISION_SHEET_SHA256=9bb1ded3d6ecfce960df5a489d913d2d1b1295db8455a4ddb40818f5927ea790
PHASE_2B_PER_CLUE_ENGLISH_FIXTURE=docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Fixtures_HUMAN_REVIEWED_CANDIDATE_2026-08-25.jsonl
PHASE_2B_PER_CLUE_ENGLISH_FIXTURE_GIT_BLOB=be13ae1f8005c32dfa70c49a6b73dbe346e1c8d2
PHASE_2B_PER_CLUE_ENGLISH_FIXTURE_SHA256=a97708c0545295a0677fb9fde30f709d995e28c48c1dfc551e4508d97fa0c3b2
PHASE_2B_PER_CLUE_ENGLISH_MANIFEST=docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Manifest_HUMAN_REVIEWED_CANDIDATE_2026-08-25.json
PHASE_2B_PER_CLUE_ENGLISH_MANIFEST_GIT_BLOB=1772d2d504d6f038b83cec984e685f3ec76cc502
PHASE_2B_PER_CLUE_ENGLISH_MANIFEST_SHA256=b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908
PHASE_2B_PER_CLUE_ENGLISH_MANIFEST_CANONICAL_DIGEST=7e96a4369e6b506c3faff4eec242eb303fcbcc2535d0616ad169ce23a777711a
PER_CLUE_ENGLISH_HUMAN_REVIEW_SHA=36ce46648e19506116f9a4fc3cb2ccd826969de4
PER_CLUE_ENGLISH_FREEZE_RECORD=docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_ExactByte_Freeze_2026-08-25.json
PER_CLUE_ENGLISH_FREEZE_SHA=8b0c6392862f3f4368bc70e201b93791bd94f3f3
PER_CLUE_ENGLISH_AUTHORITY_LOCK_RECORD=docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Authority_Lock_2026-08-25.md
PHASE_2B_PER_CLUE_ENGLISH_TRANSLATOR_IDENTITY_DIGEST=c7c8a7ee08eee6725197d306247f31181dcb8e65d20ef755020eacdc7fce9946
PHASE_2B_PER_CLUE_ENGLISH_TRANSLATOR_CONFIG_DIGEST=8dd4ec4527e94a2e170f50868bcfa65133157f62e582187b0155f5cf09912e48
PHASE_2B_PER_CLUE_ENGLISH_CURRENT_YEAR_BINDING_ROWS=41/41
PHASE_2B_PER_CLUE_ENGLISH_CURRENT_YEAR_BINDINGS_RESOLVED=41/41
PHASE_2B_PER_CLUE_ENGLISH_CURRENT_YEAR_BINDINGS_FAILED=0/41
PHASE_2B_PER_CLUE_ENGLISH_SYNTHETIC_CASES=24
PHASE_2B_PER_CLUE_ENGLISH_SYNTHETIC_CASES_CHANGED=false
PHASE_2B_PER_CLUE_ENGLISH_HUMAN_DECISIONS_APPROVED=20/20
PHASE_2B_PER_CLUE_ENGLISH_HUMAN_DECISIONS_PENDING=0
HUMAN_OVERRIDE_COUNT=22
P2B_EN_POLICY_APPROVED_COUNT=20
PER_CLUE_ENGLISH_HUMAN_APPROVAL_COMPLETE=true
PHASE_2B_PER_CLUE_ENGLISH_HUMAN_APPROVAL_COMPLETE=true
PER_CLUE_ENGLISH_AUTHORITY_LOCKED=true
PHASE_2B_PER_CLUE_ENGLISH_AUTHORITY_LOCKED=true
PHASE_2B_PER_CLUE_ENGLISH_AUTHORITY_LOCKED_BY_HUMAN=true
PHASE_2B_PER_CLUE_ENGLISH_TRANSLATION_QUALITY=NOT_ASSERTED_AS_MODEL_QUALITY
PHASE_2B_PER_CLUE_ENGLISH_TRANSLATION_QUALITY_GATE=SUPERSEDED_BY_HUMAN_REVIEW
READY_FOR_PHASE2B_ENGLISH_AUTHORITY_HUMAN_REVIEW=false
READY_FOR_PER_CLUE_ENGLISH_AUTHORITY_FREEZE=false
FREEZE_COMPLETED=true
READY_FOR_PHASE_2B=true
READY_FOR_PHASE_2B_IMPLEMENTATION=true
READY_FOR_PHASE_2B_RUNTIME_GO=false
PHASE_2B_IMPLEMENTATION_STATUS=PROMOTION_SOURCE_IDENTITY_REMEDIATED_PENDING_INDEPENDENT_REVIEW
PHASE_2B_RUNTIME_PROMOTION_STATUS=FAILED_PENDING_REMEDIATION_REVIEW_AND_RERUN
RUNTIME_PROMOTION_STATUS=FAILED_PENDING_REMEDIATION_REVIEW_AND_RERUN
PHASE_2B_PROMOTION_GATES_PASSED=false
SEMANTIC_REMEDIATION_SELF_REPLAY=PASS
SEMANTIC_REPLAY_PROMOTION_GATE=FAILED_PENDING_INDEPENDENT_REVIEW_AND_RERUN
OFF_CONTROL_REPLAY=PASS
LATENCY_PROMOTION_GATE=NOT_EVALUATED
RSS_PROMOTION_GATE=NOT_EVALUATED
PROMOTION_ENVIRONMENT_COMPARABLE=true
CURRENT_YEAR_QUERY_REPLAY_FAILURE_COUNT=0
CURRENT_YEAR_RUNTIME_EMITTED_CLUE_COUNT=41
CURRENT_YEAR_FROZEN_CLUE_COUNT=41
CURRENT_YEAR_TRANSLATOR_CALL_COUNT=0
Q16_PROMOTION_REPLAY_STATUS=complete
Q16_PROMOTION_REPLAY_CLUE_COUNT=3
PRIMARY_V2_BEFORE=15cea7cd25dbd72d3e6ccf08ee0bc62a3de05a151b7dc79976fb283b1f8fd930
PRIMARY_V2_AFTER=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
PRIMARY_V2_BEFORE_EQUALS_AFTER=false
PRIMARY_SCAN_RACY_FILE_COUNT_BEFORE=0
PRIMARY_SCAN_RACY_FILE_COUNT_AFTER=0
PROMOTION_P1_COUNT=1
PROMOTION_P1=PRIMARY_V2_BEFORE_AFTER_MISMATCH_WITH_PREEXISTING_HISTORICAL_PATH_REAPPEARANCE
SOURCE_IDENTITY_OPEN_REVIEW_P1_COUNT=0
SOURCE_IDENTITY_REMEDIATION_CODE_HEAD=26ac2b56d3b0956ced8f683eebd845a9480e14bc
SOURCE_IDENTITY_REMEDIATION_REPORT=docs/Reports/AIC_SearchV2_Phase2B_Source_Identity_Remediation_2026-08-25.md
PHASE_2B_PROMOTION_REPORT=docs/Reports/AIC_SearchV2_Phase2B_Semantic_Replay_Performance_Promotion_2026-08-25.md
RUNTIME_GO_STATE_AUTHORITY=NO_AUTOMATIC_GO_RULE;SEMANTIC_FAILURE_REQUIRES_FALSE

FINAL_INDEPENDENT_AUTHORITY_REVIEW_SKIPPED_BY_HUMAN=true
```

Phase 1B implementation has passed an exact-SHA independent implementation review and is now `VERIFIED`. This does not change the historical fact that final independent authority re-review after Round 4 was explicitly skipped by human.

## Pinned authority and implementation

```text
PHASE1A_BASE_SHA=90455e5facc88c12bfc78d303391a628c57270c8
PHASE1B_AUTHORITY_SHA=71d720601a2fda92433b31c7dafbe17feb2b426c
PHASE1B_AUTHORITY_FIXTURE_SHA256=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
PHASE1B_IMPLEMENTATION_SHA=4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f
PHASE1B_PROMOTED_FIXTURE_SHA256=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
PHASE1B_INDEPENDENT_REVIEW_REPORT=docs/Reports/AIC_SearchV2_Phase1B_Independent_Review_2026-08-24.md

PHASE1C_LOCKED_AUTHORITY_CONTENT_SHA=a88459671832744fb9ce4804aae0d44865a96919
PHASE1C_AUTHORITY_LOCK_RECORD_SHA=4224118ca7143d0cf97fa8080c090eade4f452d2
PHASE1C_LOCKED_REVIEW_JSONL_SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
PHASE1C_IMPLEMENTATION_SHA=4b14e9fdfe2ec62b23d8455b716b08beccad81d5
PHASE1C_PROMOTED_FIXTURE_SHA256=737bf2aa9964d4f1e7a905d10bcac341b03c41a648270fbb7cfe53ba92dcf996
PHASE1C_INDEPENDENT_REVIEW_REPORT=docs/Reports/AIC_SearchV2_Phase1C_Independent_Review_2026-08-25.md

PHASE2A_LOCKED_AUTHORITY_CONTENT_SHA=ae1af4def81c6d5170308312ec4c9eeefd5b8ab9
PHASE2A_AUTHORITY_LOCK_RECORD_SHA=0847e57c29594faf1b85184a41b334bedd77ab38
PHASE2A_SOURCE_PIN_SHA=0e4a006eac3b9228d25905525bebd1bdf9b3b5a3
PHASE2A_LOCKED_REVIEW_JSONL_SHA256=33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26
PHASE2A_LOCKED_PROFILE_DIGEST=035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756
PHASE2A_IMPLEMENTATION_SHA=613cf9c140973985d03c9801a12a0fd3922f737e
PHASE2A_PROMOTED_FIXTURE_SHA256=1d055110711713af58e9c2d86c6dff6362979a77dca1f5ebb4c30dd974c3e3df
PHASE2A_INDEPENDENT_REVIEW_REPORT=docs/Reports/AIC_SearchV2_Phase2A_Independent_Review_2026-08-25.md
```

The Phase 1B implementation commit has parent `71d720601a2fda92433b31c7dafbe17feb2b426c`. Its authority fixture and promoted fixture have the same Git blob and the same approved SHA-256. The Phase 1C implementation commit has exact parent `4224118ca7143d0cf97fa8080c090eade4f452d2`; its promoted fixture is a deterministic fixed-record expansion and therefore has a new hash.

## Phase matrix

| Phase | Purpose | Implementation | Review | Human gate | State |
|---|---|---|---|---|---|
| 1A | Raw Query Plan Envelope | DONE | Independent PASS | GO | VERIFIED |
| 1B Authority | Lossless semantic authority | DONE | Final independent authority review skipped by human | HUMAN LOCK | HUMAN_LOCKED |
| 1B | Lossless Semantic Structurer | DONE | Independent implementation review PASS | GO | VERIFIED |
| 1C Authority | Capability-intent contract and candidate labels | DONE | Human locked | HUMAN LOCK | HUMAN_LOCKED |
| 1C Implementation | Capability Intents | DONE | Independent implementation review PASS | GO | VERIFIED |
| 2A Authority | Execution Budget contract/profile | HUMAN LOCKED | 30/30 decisions + 55/55 rows reviewed | HUMAN LOCK | HUMAN_LOCKED |
| 2A Implementation | Pure pre-execution planner | DONE | Independent implementation review PASS | REVIEW PASS | VERIFIED |
| 0B Measurement | Exact-current raw-core + production-order latency/RSS baseline | DONE | Human review PASS; exact-byte audit PASS | HUMAN LOCK | HUMAN_LOCKED |
| 2B | Per-Clue Retrieval | CAPACITY OWNERSHIP INDEPENDENTLY VERIFIED | Independent lease/setup, exactly-once, K+3, multi-wave and full-backend review PASS | PER-CLUE ENGLISH AUTHORITY HUMAN-LOCKED; RUNTIME PROMOTION NOT EVALUATED | VERIFIED_PENDING_SEMANTIC_REPLAY_AND_PROMOTION_GATES |
| 3 | Candidate/Evidence Bundle | NOT STARTED | — | — | BLOCKED_BY_SEQUENCE |
| 4 | Video Aggregation/Coarse Temporal | NOT STARTED | — | — | BLOCKED_BY_SEQUENCE |
| 5 | Within-Video/Rematch | NOT STARTED | — | — | BLOCKED_BY_SEQUENCE |

## Phase 2A human-locked authority — 2026-08-25

The exact human-reviewed content at
`ae1af4def81c6d5170308312ec4c9eeefd5b8ab9` is frozen and human-locked by
`docs/Plans/AIC_SearchV2_Phase2A_Authority_Lock_2026-08-25.md`. It approves
`execution-budget-schema-v1`, `execution-plan-schema-v1` and
`execution-planner-v1`; keeps raw baseline outside the supplemental per-clue
budget; preserves all required clues; binds the exact Phase 1B/1C digests;
authorizes the exact current visual arm order; treats OCR-B as one optional
logical channel; and preserves ASR as requested-unavailable with zero
executable calls.

Exact replay over R1_NEW accounted for 25 raw query identities, 24 unique
semantic queries and 41 required semantic clues. The single locked profile
fits all current-year required visual/OCR work; 24 simulations are `complete`
and q22 is `partial` solely because ASR execution authority is absent. The
human-reviewed JSONL contains one manifest, 25 current-year simulation rows and
30 synthetic contract edges. All current-year rows were approved unchanged;
five synthetic rows (E003 and E018–E021) were modified/approved to distinguish
optional omission from required-work refusal across the clue and global caps.
The fixture is frozen Phase 2A planning authority, not quality GT, latency GT,
or Phase 2B runtime authority.

The exact-current Phase 0B measurement authority is now frozen and human-locked
at authority-content SHA `d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60` by
`docs/Plans/AIC_SearchV2_Phase0B_Authority_Lock_2026-08-25.md`. All 25 decisions
and exact ceilings `2812 ms` P95 / `4891 MiB` peak RSS are locked. Phase 2B
implementation is authorized under flags, while runtime promotion remains
`NOT_EVALUATED` and runtime GO remains false. Three requested master/
architecture/gap source documents were pinned byte-for-byte in exact commit
`0e4a006eac3b9228d25905525bebd1bdf9b3b5a3`; their old base/runtime claims remain
historical snapshots and do not override current exact code or verified
authority.

## Phase 0B exact-current measurement authority — 2026-08-25

Measurement ran in an isolated worktree at exact Phase 2A independent-review
checkpoint `ec4bdb940190ce4379674520b6b6106c381c6c65`. The current-year authority
is `data/eval/benchmark_r1.jsonl`, Git blob
`38c3f34aaaf9c29ca5a53dee8e21ed2b84df3e75`, SHA-256
`615331ba50d3172ab6a029141441a15bb4c5ba33b7733390b67a285cdb425563`,
25 records / 24 unique query texts; q8 and q14 were both executed and were not
deduplicated.

One complete 25-query warm-up pass was followed by three measured passes in
the same process. All three arm1, arm2, arm3, raw RRF and production-order
semantic hashes matched across all measured passes and the warm-up. Coverage
was 75/75 measured queries, 225/225 arm calls, zero failures and zero degraded
queries. Independent canonical-hash recomputation passed; independent current
`diversify_by_shot` recomputation matched the production response 25/25.

```text
ARM1_SEMANTIC_SHA256=3ea3b6210f2bec55716667162840e5fea25a850328ebb082952d464a8239f8c5
ARM2_SEMANTIC_SHA256=ee5bc3cf9bbd1de17417ce0f61d57ce47d23110656ed7684317bf08512756f9b
ARM3_SEMANTIC_SHA256=b4bcd7beb02e82bf918f3a8a42406165a2c7a0e9b9dbb2edd04eabccdb863f7b
RAW_RRF_SEMANTIC_SHA256=5f976eb8fd6a2ef43eb22f9d60625d80b7e6eeb943dc5fb5a29bb9bbff7777a4
PRODUCTION_ORDER_SEMANTIC_SHA256=f61a3a6cc04908d1fbef32e613144e639abcacbe0fefe9f6b128e05cc675b711

PRODUCTION_ORDER_CHANGED_QUERY_COUNT=23
PRODUCTION_ORDER_CHANGED_POSITION_COUNT=1607

ARM1_CANDIDATE_COUNT_MIN=100
ARM1_CANDIDATE_COUNT_MEDIAN=100
ARM1_CANDIDATE_COUNT_MAX=100
ARM2_CANDIDATE_COUNT_MIN=100
ARM2_CANDIDATE_COUNT_MEDIAN=100
ARM2_CANDIDATE_COUNT_MAX=100
ARM3_CANDIDATE_COUNT_MIN=100
ARM3_CANDIDATE_COUNT_MEDIAN=100
ARM3_CANDIDATE_COUNT_MAX=100
RAW_RRF_COUNT_MIN=100
RAW_RRF_COUNT_MEDIAN=100
RAW_RRF_COUNT_MAX=100
PRODUCTION_COUNT_MIN=100
PRODUCTION_COUNT_MEDIAN=100
PRODUCTION_COUNT_MAX=100

SLOWEST_1=query-p1-17-qa/measured_pass_3/3685.9931_ms/OK
SLOWEST_2=query-p1-22-kis/measured_pass_3/2734.4024_ms/OK
SLOWEST_3=query-p1-20-kis/measured_pass_2/2651.7421_ms/OK
SLOWEST_4=query-p1-18-kis/measured_pass_3/2556.1643_ms/OK
SLOWEST_5=query-p1-18-kis/measured_pass_1/2509.6249_ms/OK
```

Three fresh-process cold q1 trials took `98477.5023`, `30122.1542` and
`30663.5836 ms`; cold semantics matched. The 75-sample exact production warm
distribution uses nearest-rank P50/P95: P50 `1356.393 ms`, P95 `2556.1643 ms`,
max `3685.9931 ms`. RSS was sampled on the exact route process with
`psutil.Process(pid).memory_info().rss` every 50 ms; measured warm peak was
`4661489664 bytes` (`4445.543 MiB`). OCR and ASR remained off; OCR incremental
runtime cost was not measured; GPU memory is not authoritative for the CPU-only
runtime.

The original pre-review manifest SHA-256/digest were
`8755bb810eaa030af16735ab0cdc1877922ab78b106cb41f1a1ef10bc3b0c622` /
`aa17a81c5d7af98908fb9428aa10aed2b59d308e3dafd34c5bd2b9686132bdde`.
The human-reviewed manifest SHA-256 is
`27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0` and its
canonical authority-core digest is
`be6c9e098ac321d492659c718571ddb72376db591577c35e0bcf00d59607fd6b`.
The unique run directory contains 15 pinned artifacts; independent review
reverified 15/15 plus exact query, corpus, media, model, runtime-code, semantic,
latency and RSS evidence. All 25 human decisions are approved. BLOCKER/P0/P1
are zero. The known P2 checkout EOL hygiene finding remains and Git-blob bytes
are used for tracked JSONL authority.

```text
State=HUMAN_LOCKED
Measurement complete=true
Measurement reproducible=true
Authority content=d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60
Authority lock record=docs/Plans/AIC_SearchV2_Phase0B_Authority_Lock_2026-08-25.md
Authority present=true
Authority locked=true
Authority locked by human=true
Human decisions=P0B-D001..D025 APPROVED
P95 ceiling=2812 ms
Peak RSS ceiling=4891 MiB = 5128585216 bytes
Latency headroom=255.8357 ms / approximately 10.01 percent
RSS headroom=445.457 MiB / approximately 10.02 percent
Cold policy=REFERENCE_ONLY_NO_GATE
OCR measurement policy=BEFORE_OCR_ENABLED_GO
Phase 2B implementation policy=YES_AFTER_EXPLICIT_LOCK
Ready for Phase 0B human review=false
Ready for Phase 0B authority freeze=false
Ready for Phase 2B=true
Ready for Phase 2B implementation=true
Phase 2B implementation started=false
Phase 2B implementation authority blockers=0
Phase 2B runtime promotion status=NOT_EVALUATED
Ready for Phase 2B runtime GO=false
Next=Implement Phase 2B per-clue retrieval under flags in a new session
```

## Phase 2A implementation checkpoint — 2026-08-25

The pure/offline planner is implemented at exact SHA
`613cf9c140973985d03c9801a12a0fd3922f737e`, whose direct parent is the Phase
2A lock-record SHA `0847e57c29594faf1b85184a41b334bedd77ab38`.
Implementation changed only the locked four-path allowlist. It adds the closed
budget/profile and execution-plan schemas, deterministic allocation and
validation, exact status/reason registries, mathematical upper bounds,
canonical digests, and immutable raw-baseline record. It does not execute or
wire retrieval, OCR, ASR, ranking, production defaults, or Phase 2B behavior.

The promoted fixture is a deterministic, non-oracle transformation of the
locked Git-blob JSONL: replace only the manifest with provenance and promotion
metadata, preserve the 25 current-year and 30 synthetic authority records in
their original order and semantics, then serialize each record as compact
sorted-key UTF-8 JSON with LF and a final LF. Its exact Git-object bytes are
68,776 bytes, 56 LF, zero CRLF, and SHA-256
`1d055110711713af58e9c2d86c6dff6362979a77dca1f5ebb4c30dd974c3e3df`.

```text
PHASE1A_TESTS=PASS — 37 passed in 0.68s
PHASE1B_TESTS=PASS — 60 passed in 0.33s
PHASE1C_TESTS=PASS — 86 passed in 1.26s
PHASE2A_TARGETED_TESTS=PASS — 110 passed in 17.27s
PHASE2A_CURRENT_YEAR_REPLAY=PASS — 25/25 queries; 41/41 required clues
PHASE2A_SYNTHETIC_FIXTURES=PASS — 30/30 contract edges
PHASE2A_PROPERTY_TESTS=PASS — six source plans x 48 generated profiles; all four global cap classes, required-clue preservation, visual atomicity and monotonicity
PHASE2A_CANONICAL_DETERMINISM=PASS — closed schemas, canonical serialization/digests and ordering
PHASE2A_PURITY_REPEAT=PASS — 800 repeat executions plus 10,000-plan volume probe; no I/O/retrieval/runtime wiring
FULL_BACKEND_TESTS=PASS — 1687 passed, 7 skipped, 407 subtests passed, 1 warning in 143.82s
LINT=PASS — ruff check backend scripts pipelines tests
FORMAT_CHECK=PASS — ruff format --check backend scripts pipelines tests; 262 files already formatted
DIFF_CHECK=PASS — implementation staged diff and LF validation diff

CURRENT_YEAR_COMPLETE=24
CURRENT_YEAR_PARTIAL=1
CURRENT_YEAR_RAW_ONLY=0
CURRENT_YEAR_REFUSED=0
PARTIAL_QUERY=query-p1-22-kis
MAX_CURRENT_YEAR_PLANNED_CALLS=9
P50_CURRENT_YEAR_PLANNED_CALLS=6
P95_CURRENT_YEAR_PLANNED_CALLS=9
MAX_CURRENT_YEAR_ROWS=1200
MAX_CURRENT_YEAR_EVIDENCE_RECORDS=1200
```

The one full-suite warning is the existing optional `faster-whisper is not
installed` environment warning from `pipelines/run_asr.py`; the suite had zero
failures. q12 remains upstream-limited, creates no fake clue or plan-level OCR,
and authorizes zero OCR calls. q22 is the sole `partial` plan because its ASR
work item is `requested_unavailable` with zero calls; ASR execution is not
authorized. At this implementation checkpoint, Phase 2A was self-validated
only; the separate independent review below is the later authoritative review
evidence.

## Phase 2A independent implementation review — 2026-08-25

This evidence is independent from the implementation self-validation above.
The review started from exact checkpoint
`7b7269b0e430a3d78e5169672a7d22b16fe3b3d9` in the clean LF worktree
`codex/search-v2-phase2a-review`. It verified the direct four-commit lineage,
the three frozen authority Git objects, the exact implementation allowlist,
and the promoted fixture without modifying code, tests, fixtures, authority,
Phase 1B/1C, or `.gitattributes`.

```text
INDEPENDENT_IMPLEMENTATION_REVIEW=PASS
REVIEW_START_SHA=7b7269b0e430a3d78e5169672a7d22b16fe3b3d9
REVIEWED_IMPLEMENTATION_SHA=613cf9c140973985d03c9801a12a0fd3922f737e
PHASE2A_INDEPENDENT_REVIEW_REPORT=docs/Reports/AIC_SearchV2_Phase2A_Independent_Review_2026-08-25.md

FROZEN_AUTHORITY_BLOB_AUDIT=PASS — packet 37219bffbe1a1aacff44db0033f6ddfd3bdb1659; decision 3aa4872129cc8ce29a22da576cba0040528ff915; JSONL c655c8bba771fe66d0b85ba201af9486353b15b6
PROMOTION_AUDIT=PASS — independently reconstructed 56/56 records; semantic and byte match; SHA-256 1d055110711713af58e9c2d86c6dff6362979a77dca1f5ebb4c30dd974c3e3df
CURRENT_YEAR_REPLAY=PASS — 25/25 queries; 41/41 required clues; 24 complete; 1 partial; 0 raw_only; 0 refused
SYNTHETIC_CONTRACT_AUDIT=PASS — 30/30 locked edges
ADVERSARIAL_PROBES=PASS — 17 additional cases; five optional OCR cap classes; six required visual overflow classes
PROPERTY_PROBES=PASS — 768 generated profiles; 162 monotonic cap pairs
CANONICAL_DETERMINISM=PASS — independent profile/plan bytes and digests; 800 representative repeats; 10,000-call volume probe

PHASE1A_TESTS=PASS — 37 passed in 0.36s
PHASE1B_TESTS=PASS — 60 passed in 0.20s
PHASE1C_TESTS=PASS — 86 passed in 0.65s
PHASE2A_TARGETED_TESTS=PASS — 110 passed in 11.02s
FULL_BACKEND_TESTS=PASS — 1687 passed, 7 skipped, 407 subtests passed, 1 warning in 136.94s
LINT=PASS — ruff check backend scripts pipelines tests
FORMAT_CHECK=PASS — 262 files already formatted
DIFF_CHECK=PASS

BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=1
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL

PHASE_2A_STATUS=VERIFIED
PHASE_2A_INDEPENDENTLY_VERIFIED=true
PHASE_2A_AUTHORITY_INDEPENDENTLY_VERIFIED=false
READY_FOR_PHASE_2B=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
```

The open P2 remains checkout portability only: the exact Git blobs and LF
review checkout match the frozen hashes, while both Phase 2A JSONL paths have
unspecified `text`/`eol` attributes and can be materialized with CRLF under the
default Windows configuration. Production planning does not read either JSONL
at runtime. The review did not change `.gitattributes`.

At the Phase 2A review checkpoint, Phase 2B was blocked by both missing
exact-current Phase 0B authority and missing human-approved P95/RSS ceilings.
The later Phase 0B human review recorded below resolved the ceiling blocker but
did not create the separate authority lock.

## Phase 1B implementation summary

- Preserves the exact validated Phase 1A `base_plan`, including complete-plan `raw-1` and the intake-lineage `source_sha256`.
- Implements the exact finite sentence grammar and deterministic left-to-right block structuring without NLP/model dependencies.
- Applies H001 before B001/B002/B003, including the first lexical unit, and never resumes after the hard stop.
- Runs W002/W004 whole-source warning pre-scan independently of later hard-stop control flow.
- Uses the closed warning registry, logical-set deduplication, frozen total order, and plan-only warning placement.
- Extracts only the frozen literal temporal/quantity constraints, resolves overlap deterministically, and assigns IDs after collision selection.
- Derives `complete`, `partial`, `raw_only`, and valid-failed `failed` states from the locked rules.
- Distinguishes malformed/tampered V1 input (typed `INVALID_BASE_PLAN`, no V2) from a valid failed V1 (canonical failed V2).
- Validates exact Unicode-code-point spans, exact UTF-8 excerpt hashes, non-overlapping serialized constraints, V2 schema, canonical serialization, and digest.
- Promotes the exact approved 35-record fixture bytes without modifying expectations.

## Test evidence — 2026-08-24 implementation session

```text
PHASE1A_TESTS=PASS — 37 passed in 0.27s
PHASE1B_TARGETED_TESTS=PASS — 60 passed in 0.20s
AUTHORITY_FIXTURE_TESTS=PASS — 35/35 records covered (11 current-year core, 18 synthetic, 6 historical reference)
CANONICAL_DETERMINISM_TESTS=PASS — 3 passed, 57 deselected in 0.12s
FULL_BACKEND_TESTS=PASS — 1491 passed, 7 skipped, 407 subtests passed, 1 warning in 113.83s
LINT=PASS — ruff check backend scripts pipelines tests
FORMAT_CHECK=PASS — ruff format --check backend scripts pipelines tests; 258 files already formatted
DIFF_CHECK=PASS — git diff --cached --check

PRODUCTION_DEFAULTS_CHANGED=false
RUNTIME_SEARCH_WIRING_CHANGED=false
FRONTEND_CHANGED=false
```

The one full-suite warning is the existing optional `faster-whisper is not installed` environment warning from `pipelines/run_asr.py`; the suite had zero failures.

## Test evidence — 2026-08-24 independent implementation review

This evidence is independent from the implementation self-validation above.

```text
INDEPENDENT_IMPLEMENTATION_REVIEW=PASS
REVIEW_START_SHA=ef3b87dfd395c53a3998cd93a7ce4fdbc3197a4c
REVIEWED_IMPLEMENTATION_SHA=4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f

PHASE1A_TESTS=PASS — 37 passed in 0.36s
PHASE1B_TARGETED_TESTS=PASS — 60 passed in 0.20s
AUTHORITY_FIXTURE_AUDIT=PASS — 35/35 records
SOURCE_SPAN_HASH_AUDIT=PASS — 40/40 clue spans and hashes; 22/22 constraint spans and hashes
ADVERSARIAL_PROBES=PASS — 49/49 contract cases
CANONICAL_DETERMINISM_TESTS=PASS — 400/400 repeat executions
FULL_BACKEND_TESTS=PASS — 1491 passed, 7 skipped, 407 subtests passed, 1 warning in 116.90s
LINT=PASS — ruff check backend scripts pipelines tests
FORMAT_CHECK=PASS — 258 files already formatted
DIFF_CHECK=PASS

BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=1

PHASE_1B_INDEPENDENTLY_VERIFIED=true
READY_FOR_PHASE_1C=true
FINAL_INDEPENDENT_AUTHORITY_REVIEW_SKIPPED_BY_HUMAN=true
```

The non-blocking P2 is fixture EOL portability: exact Git blobs and the LF review checkout match the locked SHA, but a Windows checkout with `core.autocrlf=true` can rewrite the two JSONL working files because `.gitattributes` has no narrow rule for them. No implementation, test or fixture byte was changed in this review.

## Phase 1C human-review evidence — 2026-08-25

```text
BASE_DRAFT_SHA=a988eff9b242e6e012629eba121b2c84a1cbb783
BASE_CHECKPOINT_SHA=0e481346a74da8f87756ffeae98b72e187fd9758
PHASE1B_VERIFIED_STATE_CONFIRMED=true
PHASE_1C_STATUS=HUMAN_LOCKED
DETECTOR_VERSION=capability-intents-v1
INTENT_SCHEMA_VERSION=capability-intent-schema-v1

CURRENT_YEAR_RAW_QUERY_COUNT=25
CURRENT_YEAR_UNIQUE_QUERY_COUNT=24
CURRENT_YEAR_PHASE1B_VALID_PLAN_COUNT=25
CURRENT_YEAR_PHASE1B_COMPLETE_COUNT=19
CURRENT_YEAR_PHASE1B_PARTIAL_COUNT=6
CURRENT_YEAR_SEMANTIC_CLUE_COUNT=41
CURRENT_YEAR_HUMAN_REVIEWED_LABEL_ROW_COUNT=42
CURRENT_YEAR_UNRESOLVED_LABEL_COUNT=1
SYNTHETIC_FIXTURE_COUNT=18
HISTORICAL_REFERENCE_FIXTURE_COUNT=4

VISUAL_HUMAN_POSITIVE=41
MULTI_SHOT_HUMAN_POSITIVE=34
TEMPORAL_HUMAN_POSITIVE=32
OCR_HUMAN_POSITIVE=8
ASR_HUMAN_POSITIVE=1
COUNT_HUMAN_POSITIVE=13
RELATION_HUMAN_POSITIVE=22
COMPARISON_HUMAN_POSITIVE=2
NEGATION_HUMAN_POSITIVE=1
QA_HUMAN_POSITIVE=8
TRAKE_HUMAN_POSITIVE=3
SYMBOLIC_HUMAN_POSITIVE=0

PHASE_1C_HUMAN_REVIEWED_INTENT_JSONL_SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
PHASE_1C_HUMAN_REVIEWED_INTENT_JSONL_GIT_BLOB=3cdb9f9585ca328d94c7828eb77856252daa89f4
PHASE_1C_LOCKED_AUTHORITY_CONTENT_SHA=a88459671832744fb9ce4804aae0d44865a96919
PHASE_1C_LOCKED_INTENT_JSONL_GIT_BLOB=3cdb9f9585ca328d94c7828eb77856252daa89f4
PHASE_1C_LOCKED_INTENT_JSONL_SHA256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
PHASE_1C_AUTHORITY_LOCK_RECORD=docs/Plans/AIC_SearchV2_Phase1C_Authority_Lock_2026-08-25.md
Q12_OCR_AUTHORITY=HUMAN_POSITIVE_UNRESOLVED_COVERAGE_OPTION_A
Q12_REMAINS_IN_FN_DENOMINATOR=true
Q12_RUNTIME_CLUE_BINDING=NONE
Q12_FAKE_CLUE_CREATED=false
CANDIDATE_IS_FROZEN_AUTHORITY=true
HUMAN_APPROVAL_COMPLETE=true
PHASE_1C_HUMAN_REVIEW_COMPLETE=true
PHASE_1C_AUTHORITY_LOCKED=true
PHASE_1C_AUTHORITY_LOCKED_BY_HUMAN=true
PHASE_1C_AUTHORITY_INDEPENDENTLY_VERIFIED=false
PHASE_1C_EXECUTABLE=true
PHASE_1C_IMPLEMENTATION_STARTED=false
READY_FOR_PHASE_1C_AUTHORITY_FREEZE=false
READY_FOR_PHASE_1C_IMPLEMENTATION=true

P0_REMAINING=0
P1_REMAINING=0
P2_REMAINING=1
P2_DETAIL=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
```

The exact human-reviewed content at `a88459671832744fb9ce4804aae0d44865a96919` is frozen and human-locked by the separate authority manifest. It covers every current-year Phase 1B semantic clue and separately retains q12's OCR-positive unresolved suffix. Human review approved 30 clue rows unchanged, modified/approved 11 rows, and kept q12 as one explicit unresolved FN. No intent may prune, suppress, replace, or otherwise disable the raw baseline. This paragraph records the pre-implementation authority gate; the implementation checkpoint below is the current state.

## Phase 1C implementation checkpoint — 2026-08-25

The pure/offline `capability-intents-v1` implementation consumes only an exact validated Phase 1B plan. It emits the fixed four plan records and eight clue records in locked order, validates the closed C3/reason/warning registries, binds the source-plan digest and exact clue IDs, and produces compact canonical UTF-8 bytes plus a self-excluding SHA-256 digest. It does not inspect an unresolved raw suffix, mutate the Phase 1B plan, perform retrieval, or wire into production search.

The promoted fixture was mechanically derived from the exact locked 64-row review blob. The procedure collapses repeated plan-positive labels by query identity, binds clue positives only to exact reviewed clue IDs, expands every successful state with canonical disabled records, retains q12 `P1C-U001` only as evaluation metadata, and preserves synthetic/historical rows only as non-runtime metadata. It contains 48 JSONL records: one provenance manifest and 47 promoted cases (25 current-year plans, 18 synthetic contract cases, 4 historical metadata cases).

```text
PHASE1A_TESTS=PASS — 37 passed in 0.38s
PHASE1B_TESTS=PASS — 60 passed in 0.39s using an exact-Git-blob LF test clone
PHASE1C_TARGETED_TESTS=PASS — 86 passed in 0.96s
PHASE1C_CURRENT_YEAR_GATE=PASS — 25 plans, 41 emitted clues, 42 reviewed label rows
PHASE1C_SYNTHETIC_FIXTURES=PASS — 18/18 contract rows covered
PHASE1C_CANONICAL_DETERMINISM=PASS — 700 representative successful/status repeats + 100 detector-failed repeats; one canonical result per exact input
PHASE1C_PURITY_REPEAT=PASS — 10000/10000 repeated classifications, one digest, no worktree writes
FULL_BACKEND_TESTS=PASS — 1577 passed, 7 skipped, 407 subtests passed, 1 warning in 129.35s
LINT=PASS — ruff check backend scripts pipelines tests
FORMAT_CHECK=PASS — ruff format --check backend scripts pipelines tests; 260 files already formatted
DIFF_CHECK=PASS — git diff --cached --check

OCR_FN=1/8
OCR_ALLOWED_FN=P1C-U001
FALSE_POSITIVE_GATE=UNRESOLVED_NO_AUTHORIZED_NEGATIVE_DENOMINATOR
SYMBOLIC_ZERO_DENOMINATOR=UNRESOLVED_NOT_ZERO_ERROR

PHASE1C_PURE_EXECUTION=true
RUNTIME_SEARCH_WIRING_CHANGED=false
PRODUCTION_DEFAULTS_CHANGED=false
RANKING_CHANGED=false
FRONTEND_CHANGED=false
OCR_EXECUTION_CHANGED=false
ASR_EXECUTION_CHANGED=false
PHASE2A_IMPLEMENTED=false
```

| Intent | Human positive | Detected | FN | Gate |
|---|---:|---:|---:|---|
| visual | 41 | 41 | 0 | PASS |
| multi_shot | 34 review rows / 18 plans | 34 / 18 | 0 | PASS |
| temporal | 32 | 32 | 0 | PASS |
| ocr | 8 | 7 | 1 (`P1C-U001` q12) | PASS — exact allowed FN only |
| asr | 1 | 1 | 0 | PASS |
| count | 13 | 13 | 0 | PASS |
| relation | 22 | 22 | 0 | PASS |
| comparison | 2 | 2 | 0 | PASS |
| negation | 1 | 1 | 0 | PASS |
| qa | 8 review rows / 4 plans | 8 / 4 | 0 | PASS |
| trake | 3 review rows / 1 plan | 3 / 1 | 0 | PASS |
| symbolic | 0 | 0 | N/A | `UNRESOLVED_NOT_ZERO_ERROR` |

The default Windows checkout rewrote the already-frozen Phase 1B fixture to CRLF, causing its byte-hash assertion to report `1 failed, 59 passed` before the exact-blob replay. No out-of-allowlist fixture was modified. The exact-LF test clone reproduced the locked Phase 1B SHA-256 and passed `60/60`; the same clone was used for the full backend result above. This is the known open `CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL` P2, not a Phase 1B semantic regression.

## Phase 1C independent implementation review — 2026-08-25

This evidence is independent from the implementation self-validation above. The
review started from exact checkpoint `4ddac4c65958333210677d3b25fd2e084c7eeaae`
in `codex/search-v2-phase1c-review` and replayed the locked Git blobs, detector,
promotion, FN gate, canonicalization and regressions without modifying code,
tests, fixtures, authority or Phase 1B.

```text
INDEPENDENT_IMPLEMENTATION_REVIEW=PASS
REVIEW_START_SHA=4ddac4c65958333210677d3b25fd2e084c7eeaae
REVIEWED_IMPLEMENTATION_SHA=4b14e9fdfe2ec62b23d8455b716b08beccad81d5
PHASE1C_INDEPENDENT_REVIEW_REPORT=docs/Reports/AIC_SearchV2_Phase1C_Independent_Review_2026-08-25.md

FROZEN_AUTHORITY_BLOB_AUDIT=PASS — blob 3cdb9f9585ca328d94c7828eb77856252daa89f4; SHA-256 e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
PROMOTION_AUDIT=PASS — independently reconstructed 48/48 records; semantic and byte match
PHASE1C_FN_GATE=PASS — only OCR FN P1C-U001; no non-OCR FN; no denominator shrink
SYNTHETIC_CONTRACT_TESTS=PASS — 18/18
ADVERSARIAL_PROBES=PASS — 15 malformed-envelope rejects; 7 matching negatives; iteration-order stable
CANONICAL_DETERMINISM_TESTS=PASS — 900 repeat classifications; one canonical result per exact input
PHASE1C_PURITY_REPEAT=PASS — 10000/10000 repeated classifications; one digest

PHASE1A_TESTS=PASS — 37 passed in 0.52s
PHASE1B_TESTS=PASS — 60 passed in 0.41s using an exact-LF checkout
PHASE1C_TARGETED_TESTS=PASS — 86 passed in 1.00s
FULL_BACKEND_TESTS=PASS — 1577 passed, 7 skipped, 407 subtests passed, 1 warning in 118.01s
LINT=PASS — ruff check backend scripts pipelines tests
FORMAT_CHECK=PASS — 260 files already formatted
DIFF_CHECK=PASS

BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=1

PHASE_1C_INDEPENDENTLY_VERIFIED=true
READY_FOR_PHASE_2A=true
PHASE_1C_AUTHORITY_INDEPENDENTLY_VERIFIED=false
```

The one P2 remains `CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL`: exact Git blobs and
the LF-only replay are correct, while a default Windows checkout can materialize
the hashed JSONL files with CRLF because no narrow `.gitattributes` rules cover
them. The review did not change `.gitattributes`.

## Known limitations and open review findings

- Phase 2A is pure/offline and does not execute retrieval.
- Phase 2B runtime remains behind `experimental_search_v2=false`. The historical final P1 review at base `da82966d64e7c35a796f137d9904b747c8e59b68` failed because `_invoke_channel` acquired native capacity before constructing the release-once lock. Code `3c78e0fde9f3efbc847464c60213a8cc3b48022e` now constructs the complete release owner first and is independently verified at review base `caefa38c2f2e140a235aa90011d8a6fedec2f90c`. Runtime GO remains false and promotion remains `NOT_EVALUATED` pending semantic replay and performance gates.
- Exact-current Phase 0B measurement authority is human-locked at `d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60`; its separate lock record is `docs/Plans/AIC_SearchV2_Phase0B_Authority_Lock_2026-08-25.md`.
- The human-approved reference-environment P95 ceiling is exactly `2812 ms`; it is not a universal SLO and may not be automatically loosened.
- The human-approved reference-environment peak RSS ceiling is exactly `4891 MiB` = `5128585216 bytes`; it is not decimal MB and may not be automatically loosened.
- The 4 MiB, 5 videos, 10 s and 120 s values are human policy caps, not measurements.
- Independently verified capacity ownership: `_invoke_channel` builds the release-once owner before admission; 12 forced lease-setup failures make zero admission/native calls; constructor, submit, native completion, native exception, cleanup failure and timeout paths release exactly once; K+3 and multi-wave remain hard-bounded at four in-flight with zero waiting native tasks.
- Closed by this independent review: pinned translator cold-load/inference is serialized by one worker with one bounded waiter; 41/41 frozen bindings submit zero fallback work.
- Closed by this independent review: q17 authorized OCR-B executes once at top-K 300 with exact usage, while unavailable/timeout/error/pre-start and q12 paths report exact zero/one-call semantics without false `complete`.
- The 9,480 ceiling depends on the current corpus maximum of 632 mapped rows per video.
- q12 remains upstream-limited because Phase 1B intentionally emits no clue for source span `[147,269)`; Phase 2A creates no fake clue or plan-level OCR and authorizes zero OCR calls.
- ASR remains `requested_unavailable`, unexecutable, and authorized for zero calls.
- Checkout EOL hygiene for hashed JSONL remains an open P2; exact provenance and regression use Git-blob LF bytes.
- Phase 2A implementation is independently verified at exact SHA `613cf9c140973985d03c9801a12a0fd3922f737e`; this does not independently verify the human-locked authority itself.
- Symbolic has a zero current-year positive denominator and remains `UNRESOLVED_NOT_ZERO_ERROR`.
- Phase 1C remains pure/offline and has no production runtime wiring.
- Phase 1C implementation has been independently verified at exact SHA `4b14e9fdfe2ec62b23d8455b716b08beccad81d5`; this does not change the separate authority-review flag.
- C007/unlabelled TRAKE prologue remains intentionally unresolved/partial according to locked authority.
- R2_NEW/R3_NEW current-year authority is not available.
- OLD datasets remain historical reference only.
- Phase 1B implementation has been independently verified at exact SHA `4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f`.
- Phase 1B final independent authority review was explicitly skipped by human. Phase 1C authority was human-locked without an independent authority review in this action.

The prior independent review retains one historical P1 in its own immutable
record. The current independent review closes that P1 at exact remediation base
`caefa38c2f2e140a235aa90011d8a6fedec2f90c`; current BLOCKER/P0/P1 are zero.
The remaining bullets are closed findings, intentional contract boundaries or
the separately bounded checkout-EOL P2.

## Locked invariants

- Preserve exact `raw-1` for every valid complete V1 base.
- Keep `span_unit=unicode_codepoint_v1`.
- Keep `source_sha256` as intake byte-lineage identity; do not recompute it from decoded UTF-8.
- Do not normalize before source-span indexing.
- Keep the parser finite and conservative; do not add NLP/model inference.
- Apply H001 before B001/B002/B003 and never resume after H001.
- Keep warning canonicalization deterministic and plan-level only.
- Keep constraint collision selection and post-selection IDs deterministic.
- Keep OLD data distinct from current-year authority.
- Do not change production defaults without a separate promotion gate.
- Do not reset, clean, stash, rebase, or merge the dirty primary worktree.
- Do not add AI/model attribution to new commits.
- Keep capability intents advisory-only; uncertain, low-confidence, missing, or failed intent output cannot disable raw-baseline retrieval.
- Treat only exact Phase 1C authority content SHA `a88459671832744fb9ce4804aae0d44865a96919` and intent Git blob `3cdb9f9585ca328d94c7828eb77856252daa89f4` as frozen authority; the docs-only lock-record commit does not replace either identity.
- Keep the Phase 2A raw baseline unchanged and outside the supplemental per-clue call budget.
- Never drop required clues; required visual work uses the full frozen arm set atomically, with no dynamic top-k or arm subsetting.
- Treat OCR as optional clue-bound work and ASR as requested-unavailable until separate execution authority exists.
- Treat only exact Phase 0B authority-content SHA `d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60` and the Git-object identities certified by its lock record as measurement authority; the docs-only lock-record commit does not replace that identity.
- The BTC q16 amendment is human-locked at content SHA `1d0e1b0385434000d7bce3b481479bd3059a5dd6`; exact current q16 cardinality is 3 and historical 4 remains preserved but superseded.
- Start Phase 2B implementation only from the latest exact Per-Clue English Human Lock checkpoint; do not promote defaults or claim runtime GO before post-implementation and runtime-promotion gates pass.

# Next Agent Handoff

Immediate next action in a new session:

`RECONCILE_PRIMARY_V2_DISCREPANCY_THEN_INDEPENDENT_REVIEW_PHASE_2B_SOURCE_IDENTITY_REMEDIATION`

First reconcile the primary V2 before/after discrepancy recorded by the source
identity remediation report without modifying primary content. The semantic fix
is at code/test commit `26ac2b56d3b0956ced8f683eebd845a9480e14bc` and self-replays
25 queries / 41 clues with q16=3, exact English hits 41/41 and translator fallback
0. Independent review must preserve all frozen authorities, K=4, zero waiting
native tasks, raw baseline, production defaults and Phase0B ceilings. Do not run
official 75-sample performance from this handoff. Runtime GO remains false;
Phase3 is not authorized.

## Change log

### 2026-08-26 — Phase 2B source identity semantic remediation self-PASS; primary safety gate open

```text
Exact base=c33868fc9934dfdf9ca8bbde3b4ca8f4a878f2e2
Direct parent=2937b91e32ca538c1d24ef7c435c16c7b7db67d4
Code commit=d22113b fix(aic): preserve semantic source identity
Test commit=26ac2b5 test(aic): cover source identity replay
Report=docs/Reports/AIC_SearchV2_Phase2B_Source_Identity_Remediation_2026-08-25.md
Root cause=scripts/aic_make_benchmark.py::normalize/read_package collapses whitespace including CRLF
Design=query-bound exact decoded-text semantic_source separated from legacy query_vi display/retrieval text
Manual special cases=false
Fuzzy matching=false
Source-hash normalization weakened=false
Source round-trip=25/25 PASS
Phase1B/1C/2A mismatch=0/0/0
Runtime emitted clues=41
q16=complete;3 clues;n_events 3
English bindings=41/41 exact;19 model-approved;22 exact override;fallback 0
Visual contract=PASS
q17 OCR=1 native/1 usage;q12 OCR=0;ASR calls=0
Production OFF/ON order and identity=equivalent
Semantic-only route replay=PASS;measured passes 0
Official 75-sample performance=NOT RUN
Latency/RSS gates=NOT_EVALUATED;ceilings 2812 ms/4891 MiB unchanged
Phase2B exact-LF matrix=503 passed;2 skipped
Full backend exact-LF=1760 passed;7 skipped;407 subtests passed;1 warning
Lint/format/diff=PASS
Frozen authority Git-object audit=PASS
Primary V2 before=15cea7cd25dbd72d3e6ccf08ee0bc62a3de05a151b7dc79976fb283b1f8fd930;1464 records;racy 0
Primary V2 after=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea;9216 records;racy 0
Primary equality=false;common 1464 unchanged;7752 old 2026-08-22 run records appeared only after
Primary content write performed by session=false
Source identity open review P1=0
Delivery P1=PRIMARY_V2_BEFORE_AFTER_MISMATCH_WITH_PREEXISTING_HISTORICAL_PATH_REAPPEARANCE
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Implementation=PROMOTION_SOURCE_IDENTITY_REMEDIATED_PENDING_INDEPENDENT_REVIEW
Runtime promotion=FAILED_PENDING_REMEDIATION_REVIEW_AND_RERUN
Ready for Phase 2B runtime GO=false
Current active phase=PHASE_2B_PROMOTION_FINDINGS_REMEDIATION
Next=RECONCILE_PRIMARY_V2_DISCREPANCY_THEN_INDEPENDENT_REVIEW_PHASE_2B_SOURCE_IDENTITY_REMEDIATION
```

### 2026-08-25 — Phase 2B semantic/performance promotion failed closed

```text
Promotion base=2937b91e32ca538c1d24ef7c435c16c7b7db67d4
Report=docs/Reports/AIC_SearchV2_Phase2B_Semantic_Replay_Performance_Promotion_2026-08-25.md
Environment comparable=true
Phase0B method reconstructed=true
Query authority=25 records;24 unique;benchmark Git blob 38c3f34aaaf9c29ca5a53dee8e21ed2b84df3e75
OFF control replay=PASS
ON semantic replay=FAIL
Frozen/current clue authority=41
Runtime emitted clues=38
Source-plan mismatch queries=6
Mismatch IDs=q6,q7,q8,q14,q16,q23
q16 status=raw_only;0 clues;expected 3
Current-year translator calls=8;expected 0
Production result/order equivalence=PASS;25/25
Visual authoritative-input contract=FAIL;8 fallback-bound clues
q17 OCR=1 native/1 usage;top_k 300
q12 OCR=0
Candidate/evidence/accounting invariants=PASS
Status counts=23 complete;1 partial;1 raw_only
False complete=0
Semantic promotion gate=FAIL
Official OFF/ON performance=NOT RUN by gate order
Latency/RSS gates=NOT_EVALUATED
Native resource stability=PASS;11 focused stress tests;K=4;final in-flight 0
Full backend exact-LF UTF-8=1751 passed;7 skipped;407 subtests passed
Lint/format/diff check=PASS
Frozen authority Git-object audit=PASS
Primary V2 before/after=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea;equal true;racy 0/0
Promotion BLOCKER/P0/P1/P2=0/0/1/1
P1=PHASE0B_BENCHMARK_SOURCE_IDENTITY_INCOMPATIBLE_WITH_FROZEN_PHASE1B_1C_2A
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Phase 2B promotion gates passed=false
Runtime promotion=FAILED
Ready for Phase 2B runtime GO=false
Current active phase=PHASE_2B_PROMOTION_FINDINGS_REMEDIATION
Next=REMEDIATE_PHASE_2B_PROMOTION_FINDINGS
Production/test code changed=false
Production defaults changed=false
Phase3 implemented=false
```

### 2026-08-25 — Phase 2B capacity ownership independent review PASS

```text
Review base=caefa38c2f2e140a235aa90011d8a6fedec2f90c
Code/test commit=3c78e0fde9f3efbc847464c60213a8cc3b48022e
Report=docs/Reports/AIC_SearchV2_Phase2B_Lease_Setup_Gap_Independent_Review_2026-08-25.md
Lineage=PASS
Static owner-before-admission invariant=PASS
Fallible operations between successful acquire and owner=0
Lease setup independent probe=PASS; 12 failures; acquire/release/native 0/0/0; max in-flight 0; fresh call PASS
Executor constructor independent probe=PASS; acquire/release 1/1; fresh call PASS
Executor submit independent probe=PASS; acquire/release 1/1; cleanup and fresh call PASS
Exactly-once lifecycle matrix=PASS
Caller-timeout early release=false; eventual release after native completion=true
K+3 independent stress=PASS; max in-flight 4; 3 refused; excess submission/queue 0; recovery PASS
Multi-wave independent stress=PASS; exactly two newly admitted; third refused; recovery PASS
P1-002/P1-003 focused exact-LF=11 passed
Targeted lease/capacity exact-LF=9 passed
Phase2B targeted exact-LF=494 passed, 2 skipped
Full backend exact-LF=1751 passed, 7 skipped, 407 subtests passed, 1 warning
Lint/format/diff check=PASS
Frozen authority Git-blob audit=PASS
Independent review BLOCKER/P0/P1/P2=0/0/0/1
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Implementation state=INDEPENDENTLY_VERIFIED_PENDING_SEMANTIC_REPLAY_AND_PROMOTION_GATES
Runtime promotion=NOT_EVALUATED
Ready for Phase 2B runtime GO=false
Current active phase=PHASE_2B_SEMANTIC_REPLAY_AND_PROMOTION_PREP
Next=RUN_PHASE_2B_SEMANTIC_REPLAY_AND_PERFORMANCE_PROMOTION_GATES
```

### 2026-08-25 — Phase 2B lease-setup gap self-remediation

```text
Base=7077e5561dac7ae25886ec61b26de7952e37aa06
Code/test commit=3c78e0fde9f3efbc847464c60213a8cc3b48022e
Report=docs/Reports/AIC_SearchV2_Phase2B_Lease_Setup_Gap_Remediation_2026-08-25.md
Pre-fix reproduction=cap 1; release-lock setup raises; in-flight 0->1; fresh call refused
Ownership fix=release lock/state/closure/native wrapper fully initialized before admission
Post-acquire/pre-owner operations=NONE; owner exists before acquire
Setup-failure order=LEASE_SETUP_BEGIN,LEASE_SETUP_FAILURE; admission absent
Setup-failure stress=PASS; 12 consecutive; acquire/release/native 0/0/0; max in-flight 0; fresh call PASS
Success order=LEASE_SETUP_BEGIN,LEASE_SETUP_COMPLETE,ADMISSION_ACQUIRE,EXECUTOR_CONSTRUCT,SUBMIT
Constructor failure=PASS; 12 consecutive; exact release; fresh call PASS
Submit failure=PASS; cleanup and exact release; fresh call PASS
Exactly-once lifecycle matrix=PASS
Mixed pre/post-acquire stress=PASS; six acquires/six releases; final in-flight 0
K+3 timeout stress=PASS; max active 4; 3 refused; recovery PASS
Multi-wave timeout stress=PASS; two released slots admit exactly two new jobs; recovery PASS
Caller timeout releases early=false; release only after native completion=true
P1-002 translator regression=PASS; init 1; max inference 1; frozen calls 0
P1-003 q17/q12 regression=PASS; q17 native/usage 1/1; q12 OCR 0
Targeted lease gap exact-LF=9 passed
P1-002/P1-003 focused exact-LF=11 passed
Phase2B targeted exact-LF=494 passed, 2 skipped
Full backend exact-LF=1751 passed, 7 skipped, 407 subtests passed, 1 warning
Lint/format/diff check=PASS
Frozen authority=PASS
Primary fingerprint V2 before/after=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
Self-remediation BLOCKER/P0/P1/P2=0/0/0/1
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Independent lease-setup review=NOT RUN
Runtime promotion=NOT_EVALUATED
Ready for Phase 2B runtime GO=false
Current active phase=PHASE_2B_LEASE_SETUP_GAP_INDEPENDENT_REVIEW
Next=INDEPENDENT_REVIEW_PHASE_2B_LEASE_SETUP_CAPACITY_FIX
```

### 2026-08-25 — Phase 2B final P1 independent review failed

```text
Review base=da82966d64e7c35a796f137d9904b747c8e59b68
Code/test commit=3a39d88ab0e728f78a7a6ff822ecca6a018ca8ec
Report=docs/Reports/AIC_SearchV2_Phase2B_Final_P1_Independent_Review_2026-08-25.md
Lineage=PASS
Diff scope=PASS
Executor constructor failure=PASS; 12 consecutive failures; fresh call PASS
Executor submit failure=PASS; exactly one release; fresh call PASS
Cleanup failure=PASS
Exactly-once listed lifecycles=PASS after lease setup succeeds
New P1=release-once lock is constructed after acquire and before protected try
New P1 reproduction=cap 1; lock constructor raise; in-flight remains 1; fresh call refused
K+3=PASS; max active 4; excess queued 0; recovery PASS
Multi-wave=PASS; two released slots admit exactly two new jobs; recovery PASS
Mixed stress=PASS; in-flight invariant 0..4; acquires/releases 11/11
P1-002 translator regression=PASS; init 1; max inference 1; frozen calls 0
P1-003 q17/q12 regression=PASS; q17 native/usage 1/1; q12 OCR 0
Targeted final P1 exact-LF=9 passed
Runtime/translator/OCR exact-LF=159 passed
Phase2B targeted exact-LF=491 passed, 2 skipped
Full backend exact-LF=1748 passed, 7 skipped, 407 subtests passed, 1 warning
Lint/format/diff check=PASS
Frozen authority=PASS
Independent final P1 review=FAIL
BLOCKER/P0/P1/P2=0/0/1/1
P1=RELEASE_LEASE_SETUP_FAILURE_CAPACITY_LEAK
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Runtime promotion=NOT_EVALUATED
Ready for Phase 2B runtime GO=false
Current active phase=PHASE_2B_IMPLEMENTATION_REMEDIATION
Next=REMEDIATE_PHASE_2B_REMAINING_INDEPENDENT_FINDINGS
```

### 2026-08-25 — Phase 2B final P1 capacity-leak remediation

```text
Base=a9e9359255e873df4f23ed026341f589faab7c85
Direct parent=10a7494dcef511f44c1eb961b3d0a85e62ff4684
Code/test commit=3a39d88ab0e728f78a7a6ff822ecca6a018ca8ec
Report=docs/Reports/AIC_SearchV2_Phase2B_Final_P1_Remediation_2026-08-25.md
Pre-fix constructor failure=capacity 1->0 available; in-flight 0->1; fresh call refused
Ownership fix=locked release-once owner; caller before submit; native task finalizer after submit
Constructor failure recovery=PASS; 12 consecutive failures; zero in-flight after each
Submit failure recovery=PASS; executor cleanup; exactly one release; fresh call PASS
Cleanup failure release=PASS
Exactly-once release=PASS across success, native exception, constructor, submit, cleanup, timeout and refusal
K+3 timeout stress=PASS; K=4; max active=4; 3 refused; recovery PASS
Multi-wave timeout stress=PASS; newly available capacity only; recovery PASS
P1-002 translator regression=PASS; init 1; max inference 1; frozen calls 0
P1-003 q17/q12 regression=PASS; q17 native/usage 1/1; q12 OCR 0
Targeted final P1=9 passed
Runtime/translator/OCR=159 passed
Phase2B targeted exact-LF=491 passed, 2 skipped
Full backend exact-LF=1748 passed, 7 skipped, 407 subtests passed, 1 warning
Lint/format/diff check=PASS
Frozen authority=PASS
Primary fingerprint V2 before/after=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
Self-remediation P1 count=0
Independent final P1 review=NOT RUN
Runtime promotion=NOT_EVALUATED
Ready for Phase 2B runtime GO=false
Current active phase=PHASE_2B_FINAL_P1_INDEPENDENT_REVIEW
Next=INDEPENDENT_REVIEW_PHASE_2B_FINAL_P1_CAPACITY_FIX
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
```

### 2026-08-25 — Phase 2B remediation independent review failed

```text
Review base=10a7494dcef511f44c1eb961b3d0a85e62ff4684
Report=docs/Reports/AIC_SearchV2_Phase2B_Runtime_Remediation_Independent_Review_2026-08-25.md
Lineage=PASS
Remediation diff scope=PASS
Frozen authority=PASS
P1-001 normal K+3/multi-wave/recovery=PASS
P1-001 executor-construction failure=no-release leak reproduced; OPEN P1
P1-002 translator first-load/inference/queue/deadline=PASS; CLOSED
P1-003 q17 success/unavailable/timeout/error/pre-start and q12=PASS; CLOSED
OFF path/raw baseline/visual atomicity/Phase2A/OCR lineage/ASR/defaults=PASS
Targeted remediation exact-LF=42 passed
Full Phase2B exact-LF=486 passed, 2 skipped
Full backend exact-LF=1743 passed, 7 skipped, 407 subtests passed, 1 warning
Lint/format/diff check=PASS
Independent remediation review=FAIL
BLOCKER/P0/P1/P2=0/0/1/1
P1=NATIVE_CAPACITY_LEAK_ON_EXECUTOR_CONSTRUCTION_FAILURE
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Runtime promotion=NOT_EVALUATED
Ready for Phase 2B runtime GO=false
Current active phase=PHASE_2B_IMPLEMENTATION_REMEDIATION
Next=REMEDIATE_PHASE_2B_REMAINING_INDEPENDENT_FINDINGS
```

### 2026-08-25 — Phase 2B runtime remediation self-validation

```text
Remediation base=b3feaa745c4ecf11f4ec6b6dd241aabd550e6d1d
Bounded native execution commit=d43bda224cedd32b8dc90ab89a8ea5c2ab55195a
Serialized translator fallback commit=fe43aa12a9982883e1235ee5effad5bde608f089
OCR authority/accounting commit=b219e4575502d217420c7c993123d4128dbac236
Report=docs/Reports/AIC_SearchV2_Phase2B_Runtime_Remediation_2026-08-25.md
State=REMEDIATED_PENDING_INDEPENDENT_REVIEW
K=4
Maximum observed native in-flight=4
Maximum waiting native tasks=0
K+3 timeout stress=PASS
Post-stress recovery=PASS
Translator max inference concurrency=1
Translator max model initialization=1
Translator maximum waiting tasks=1
q17 OCR-B plan/native/usage=authorized top_k 300 / 1 / 1
q17 status=complete
OCR unavailable native/usage/status=0 / 0 / raw_only
q12 unauthorized OCR calls=0
Targeted exact-LF=486 passed, 2 skipped
Full backend exact-LF=1743 passed, 7 skipped, 407 subtests passed, 1 warning
Lint/format/diff check=PASS
Frozen authority=PASS
Independent remediation review=NOT RUN
BLOCKER/P0/P1/P2=0/0/0/1
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Runtime promotion=NOT_EVALUATED
Ready for Phase 2B runtime GO=false
Current active phase=PHASE_2B_REMEDIATION_INDEPENDENT_REVIEW
Next=INDEPENDENT_REVIEW_PHASE_2B_RUNTIME_REMEDIATION
```

### 2026-08-25 — Phase 2B independent implementation review failed

```text
Review base=f5a5f061fd8cbf0f633646ba87dcd6bbaff011de
Report=docs/Reports/AIC_SearchV2_Phase2B_Runtime_Independent_Review_2026-08-25.md
Lineage=PASS
Frozen authority=PASS
OFF path/raw baseline once/41 bindings/visual evidence atomicity/Phase2A caps=PASS
OCR one-to-many/q12/ASR/candidate-evidence/q16/production defaults=PASS
Targeted exact-LF=362 passed, 2 skipped
Full backend exact-LF=1731 passed, 7 skipped, 407 subtests passed, 1 warning
Lint/format/diff check=PASS
Independent implementation review=FAIL
BLOCKER/P0/P1/P2=0/0/3/1
P1_1=UNBOUNDED_POST_TIMEOUT_WORKER_ACCUMULATION
P1_2=UNSERIALIZED_PINNED_TRANSLATOR_FALLBACK
P1_3=AUTHORIZED_OCR_WORK_SILENTLY_VETOED_BY_SECOND_GATE
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Runtime promotion=NOT_EVALUATED
Ready for Phase 2B runtime GO=false
Current active phase=PHASE_2B_IMPLEMENTATION_REMEDIATION
Next=REMEDIATE_PHASE_2B_INDEPENDENT_REVIEW_FINDINGS
```

### 2026-08-25 — Phase 2B runtime implementation checkpoint

```text
Start/base=096f7fa45db919e9c4953ae30c1758c5c7bb0339
Authority/resolver commit=912fe41fcbb15559b45ac8e29e5fe8178e47e125
Runtime/API commit=6cc3b74c1251c4c90dc0d3b771ac7bc6b92c4846
Report=docs/Reports/AIC_SearchV2_Phase2B_Runtime_Implementation_2026-08-25.md
State=IMPLEMENTED_PENDING_INDEPENDENT_REVIEW_AND_PROMOTION_GATES
Feature flag=experimental_search_v2
Feature flag default=false
Current-year frozen binding resolution=41/41 PASS
Current-year translator runtime calls=0
Targeted tests=327 passed
Full backend tests=1731 passed, 7 skipped, 407 subtests passed, 1 warning
Lint=PASS — ruff check backend scripts pipelines tests
Format=PASS — 266 files already formatted
Primary fingerprint V2 before/after=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
Independent implementation review=NOT RUN
Runtime promotion=NOT_EVALUATED
Ready for Phase 2B runtime GO=false
Next=INDEPENDENT_REVIEW_PHASE_2B_RUNTIME_IMPLEMENTATION
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL; IN_FLIGHT_SYNC_ADAPTER_CANCELLATION_LIMITATION
```

### 2026-08-25 — Phase 2B per-clue English exact-byte freeze and Human Authority Lock

```text
Human-reviewed authority content=36ce46648e19506116f9a4fc3cb2ccd826969de4
Human-reviewed authority parent=397e89a40721c70bc9f0d31cc74b543579028afb
Freeze commit=8b0c6392862f3f4368bc70e201b93791bd94f3f3
Freeze record=docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_ExactByte_Freeze_2026-08-25.json
Freeze record Git blob=e83671d25453f68c0b6f882fc15cf777a72bf731
Freeze record SHA-256=43db27da19e7b928fcdf266bc8beaba1c947288565c033c44761804a152ba963
Freeze record bytes=4824
Freeze record canonical digest=1d479b2581422c69eccbdcd2a712e96e3829c20264bdd50167b43c746e395823
Authority lock record=docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Authority_Lock_2026-08-25.md
Freeze byte source=GIT_OBJECT_BYTES
Human authorization=Approve toàn bộ đề xuất của review.
Current-year human review rows=41
APPROVE=19
MODIFY=22
REJECT=0
Rejected required bindings=0
Exact source-bound overrides=22/22 PASS
Original model binding preservation=41/41 PASS
Effective query_en hash validation=41/41 PASS
Human-reviewed binding digest validation=41/41 PASS
Policy decisions approved=20/20
Synthetic exact-line preservation=24/24 PASS
State=HUMAN_LOCKED
Per-Clue English query binding unresolved=false
Ready for Phase 2B implementation=true
Phase 2B implementation started=false
Runtime promotion status=NOT_EVALUATED
Ready for Phase 2B runtime GO=false
Implementation blockers=0
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Next=RESTART_PHASE_2B_IMPLEMENTATION_FROM_LATEST_HUMAN_LOCK_CHECKPOINT
```

### 2026-08-25 — Phase 2B per-clue English human-reviewed authority candidate

```text
Human review base=397e89a40721c70bc9f0d31cc74b543579028afb
Human authorization=Approve toàn bộ đề xuất của review.
Human authorization received=true
Current-year human review rows=41
APPROVE=19
MODIFY=22
REJECT=0
Rejected required bindings=0
Exact source-bound overrides=22
Effective query_en hash validation=41/41 PASS
Human-reviewed binding digest validation=41/41 PASS
Policy decisions approved=20/20
Policy decisions pending=0
Synthetic contract cases=24 / unchanged
Original model output and binding provenance preserved=true
Authority Packet SHA-256=68e6071f602ef9dff8d3ab38c4bd3ae84842ded1c8a58de7077462faeda2c55d
Decision Sheet SHA-256=9bb1ded3d6ecfce960df5a489d913d2d1b1295db8455a4ddb40818f5927ea790
Fixture SHA-256=a97708c0545295a0677fb9fde30f709d995e28c48c1dfc551e4508d97fa0c3b2
Fixture records=66
Manifest SHA-256=b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908
Manifest canonical digest=7e96a4369e6b506c3faff4eec242eb303fcbcc2535d0616ad169ce23a777711a
Translation inference executed=false
Determinism probe rerun=false
Authority locked=false
Ready for exact-byte authority freeze=true
Ready for Phase 2B=false
Ready for Phase 2B implementation=false
Ready for Phase 2B runtime GO=false
Current active phase=PHASE_2B_PER_CLUE_ENGLISH_AUTHORITY_FREEZE
Remaining blocker=PER_CLUE_ENGLISH_AUTHORITY_NOT_EXACT_BYTE_FROZEN_AND_HUMAN_LOCKED
Next=FREEZE_AND_HUMAN_LOCK_PHASE2B_PER_CLUE_ENGLISH_AUTHORITY
```

### 2026-08-25 — Phase 2B per-clue English candidate remediation

```text
Base=b5d9250a89caf31b3a0de3ae92efb60f500baf1d
Historical incomplete draft=8798cb9b02cfd1cc66aed0f83c5414e7bf0104f8
Forensic classification=CASE_A / clearance exact
q16 authority lock=66cb623dc85e76a60fb738b79e80880d4b294544
q16 n_events=3 / Phase1B semantic clues=3 / semantics unchanged
Translator=vinai/vinai-translate-vi2en-v2@ae7baa85da07dbe8e23ac26a9f5ef560c17e2138
Determinism=PASS_REUSED_100_OF_100 / probe rerun=false
Translation logical calls=41
Current-year bindings=41/41 resolved / human status 41/41 PENDING
Synthetic contract cases=24 / unchanged
Fixture SHA-256=2b0232be2806bfb83cf7ee646d65da7777c3e88df6e1fcb37408562ae1109d50
Manifest SHA-256=92b5c056e507d094d4b95aacb9f02c4dd7487341c877c9ab89dc5d06e00363f6
Manifest canonical digest=e8dffe8d7cd355ad6f2d93b891e29ac6c530c9290b0b96c16372262eea055170
Translation quality=NOT_EVALUATED / HUMAN_REVIEW_REQUIRED
Human decisions=P2B-EN-D001..D020 PENDING
Authority locked=false
Phase 2B implementation started=false
Ready for Human Review=true
Ready for Phase 2B=false
Ready for Phase 2B implementation=false
Ready for Phase 2B runtime GO=false
Remaining blocker=PER_CLUE_ENGLISH_AUTHORITY_NOT_HUMAN_REVIEWED_AND_LOCKED
Next=HUMAN_REVIEW_PHASE2B_PER_CLUE_ENGLISH_BINDINGS_41_ROWS_AND_D001_D020
```

### 2026-08-25 — primary worktree fingerprint forensic reconciliation

```text
Forensic base=66cb623dc85e76a60fb738b79e80880d4b294544
Historical BEFORE fingerprint=2bad3c44f347f0e5d6e7815319502c44ca6e10b145a16302c9c0ffe1e8e6094d
Historical AFTER fingerprint=c0116cb0239162e98d013ae037057c4fde1380e21062c9dba4f6665d169a3de9
Root cause=NON_LEAF_SENTINEL_SCHEMA_DRIFT_<MISSING>_TO_MISSING
Affected non-leaf records=1589
Semantic path/status/file-content changes=0
Historical evidence level=A / exact digest-bound payload reconstruction
Original-method repeats=5/5 stable per serializer
Canonical V2 repeats=3/3 identical
Canonical V2 digest=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
Current scan racy paths=0
Classification=CASE_A
Primary historical content unchanged proven=true
q16 safety hold=false
q16 lock safe as next base=true
Remaining blocker count=1
Remaining blocker=CURRENT_YEAR_CANDIDATE_TRANSLATION_SET_INCOMPLETE
Current active phase=PHASE_2B_PER_CLUE_ENGLISH_AUTHORITY_REMEDIATION
Next=REMEDIATE_PHASE2B_PER_CLUE_ENGLISH_CANDIDATE_TRANSLATIONS_41_41
```

### 2026-08-25 — BTC q16 TRAKE authority amendment human lock

```text
Base=8798cb9b02cfd1cc66aed0f83c5414e7bf0104f8
Implementation/content=1d0e1b0385434000d7bce3b481479bd3059a5dd6
Authority artifact=data/eval/aic_btc_trake_authority_amendments_v1.json
Authority artifact Git blob=f2b3dd1d17e991dd7b971ad4535692b8c01def4f
Authority artifact SHA-256=eb3b328e39bab4fa84a301e20dd4a99721044c06aafa4f9c0f221da65faa386a
Authority artifact canonical digest=8f16bd451d49fe8020809d50c376711498cf8bb757415c6d56b9063780ac16fe
Authority lock record=docs/Plans/AIC_SearchV2_BTC_Q16_TRAKE_Authority_Lock_2026-08-25.md
State=HUMAN_LOCKED
Authority source=OFFICIAL_BTC_CLARIFICATION
q16 source events=3
q16 authoritative n_events=3
q16 required frame IDs=3
Historical contest assumption=4 / SUPERSEDED / bytes preserved
Phase1B semantic clues=3 / unchanged
Phase1C changed=false
Phase2A changed=false
Per-Clue English draft changed=false
Targeted q16=14 passed
Freeze/pack/final-validator=102 passed, 10 subtests passed
Full backend=1701 passed, 7 skipped, 407 subtests passed, 1 existing warning
Phase 2B implementation started=false
Ready for Phase 2B=false
Ready for Phase 2B implementation=false
Ready for Phase 2B runtime GO=false
Remaining blocker count=1
Remaining blocker=CURRENT_YEAR_CANDIDATE_TRANSLATION_SET_INCOMPLETE
BLOCKER/P0/P1/P2=0/0/0/1
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Next=REMEDIATE_PHASE2B_PER_CLUE_ENGLISH_CANDIDATE_TRANSLATIONS_41_41
```

### 2026-08-25 — Phase 2B per-clue English authority draft

```text
Base=c7a8838f1b8ec118326b0326df1ce7de4ff1cfcb
State=AUTHORITY_DRAFT_NEEDS_REMEDIATION
Original blocker=PER_CLUE_ENGLISH_QUERY_BINDING_UNRESOLVED
Translator strategy=REUSE_EXISTING_PINNED_TRANSLATOR
Model=vinai/vinai-translate-vi2en-v2@ae7baa85da07dbe8e23ac26a9f5ef560c17e2138
Translator identity digest=c7c8a7ee08eee6725197d306247f31181dcb8e65d20ef755020eacdc7fce9946
Translator config digest=8dd4ec4527e94a2e170f50868bcfa65133157f62e582187b0155f5cf09912e48
Current-year binding rows=41/41; resolved=0; failed/unresolved=41; human review PENDING
Synthetic contract cases=24
Repeat determinism=PASS — 100 executions / six representative groups
Fixture SHA-256=bb2a6d41188be8e2ba947aa73056b03d202eccd19c9a4aefa8acb6c35c60094a
Manifest SHA-256=35f99f1c730ed71ec31564fc78818ba9e20e7f2b8eed1c0e0603dc9e6ef09656
Manifest canonical digest=fcd96669e6d1c07a0aa9e05cf85d4172d198659a120ebc383ee0a94937b097a3
Human decisions=P2B-EN-D001..D020 PENDING
Authority locked=false
Translation quality=NOT_EVALUATED / HUMAN_REVIEW_REQUIRED
BTC q16 authority=exactly 3 events and exactly 3 frame IDs; amendment REQUIRED_NOT_IMPLEMENTED
q16 translation binding changed=false
Phase 2B implementation started=false
Ready for Phase 2B=false
Ready for Phase 2B implementation=false
Ready for Phase 2B runtime GO=false
BLOCKER/P0/P1/P2=2/0/0/1
BLOCKER_1=BTC_Q16_TRAKE_N_EVENTS_3_AUTHORITY_AMENDMENT_NOT_LOCKED
BLOCKER_2=CURRENT_YEAR_CANDIDATE_TRANSLATION_SET_INCOMPLETE
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Next=APPLY_AND_LOCK_BTC_Q16_TRAKE_N_EVENTS_3_AUTHORITY_AMENDMENT
```

### 2026-08-25 — Phase 0B exact-byte authority freeze and human lock

```text
Measurement base=ec4bdb940190ce4379674520b6b6106c381c6c65
Measurement candidate=056acdcb837ff353d1adb87435462e38f9d6a212
Human-reviewed authority content=d5d6859df8a44e1a58fd9d3f4fbcc700a3425d60
Authority lock record=docs/Plans/AIC_SearchV2_Phase0B_Authority_Lock_2026-08-25.md
Reviewed manifest SHA-256=27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0
Reviewed authority-core digest=be6c9e098ac321d492659c718571ddb72376db591577c35e0bcf00d59607fd6b
Run artifacts verified=15/15
Query/corpus/media/model/effective config=PASS
D001..D025=APPROVED
P95 ceiling=2812 ms
Peak RSS ceiling=4891 MiB = 5128585216 bytes
Cold policy=REFERENCE_ONLY_NO_GATE
OCR measurement policy=BEFORE_OCR_ENABLED_GO
Phase 2B implementation policy=YES_AFTER_EXPLICIT_LOCK
State=HUMAN_LOCKED
Authority present=true
Ready for Phase 0B authority freeze=false
Ready for Phase 2B=true
Ready for Phase 2B implementation=true
Phase 2B implementation started=false
Phase 2B implementation authority blockers=0
Phase 2B runtime promotion status=NOT_EVALUATED
Ready for Phase 2B runtime GO=false
BLOCKER/P0/P1/P2=0/0/0/1
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Next=Implement Phase 2B per-clue retrieval under flags in a new session
```

### 2026-08-25 — Phase 0B human performance-gate review complete

```text
Measurement base=ec4bdb940190ce4379674520b6b6106c381c6c65
Measurement candidate=056acdcb837ff353d1adb87435462e38f9d6a212
Original manifest SHA-256=8755bb810eaa030af16735ab0cdc1877922ab78b106cb41f1a1ef10bc3b0c622
Original authority-core digest=aa17a81c5d7af98908fb9428aa10aed2b59d308e3dafd34c5bd2b9686132bdde
Human-reviewed manifest SHA-256=27042736862507dbf93f8f72ba26728d49355964ce746d5ec6335336d464c8f0
Human-reviewed authority-core digest=be6c9e098ac321d492659c718571ddb72376db591577c35e0bcf00d59607fd6b
Run artifacts verified=15/15
Query/corpus/media/model/runtime-code identity=PASS
Semantic replay=PASS
Coverage=75/75 queries; 225/225 arm calls; 0 degraded; 0 failure
D001..D025=APPROVED
P95 ceiling=2812 ms
Peak RSS ceiling=4891 MiB = 5128585216 bytes
Cold policy=REFERENCE_ONLY_NO_GATE
OCR measurement policy=BEFORE_OCR_ENABLED_GO
Phase 2B implementation policy=YES_AFTER_EXPLICIT_LOCK
State=HUMAN_REVIEWED_AUTHORITY_CANDIDATE
Authority present=false
Ready for Phase 0B authority freeze=true
Ready for Phase 2B=false
Ready for Phase 2B runtime GO=false
Phase 2B runtime blockers=1
Blocker=PHASE0B_HUMAN_REVIEWED_CANDIDATE_NOT_YET_LOCKED
BLOCKER/P0/P1/P2=0/0/0/1
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Next=Separate exact-byte Phase 0B authority freeze/human lock
```

### 2026-08-25 — Phase 2A independent implementation review

```text
Review start=7b7269b0e430a3d78e5169672a7d22b16fe3b3d9
Reviewed authority content=ae1af4def81c6d5170308312ec4c9eeefd5b8ab9
Reviewed authority lock=0847e57c29594faf1b85184a41b334bedd77ab38
Reviewed implementation=613cf9c140973985d03c9801a12a0fd3922f737e
Independent implementation review=PASS
Report=docs/Reports/AIC_SearchV2_Phase2A_Independent_Review_2026-08-25.md
Fixture reconstruction=56/56 semantic and byte match
Current-year replay=25/25 queries; 41/41 required clues
Synthetic audit=30/30
Adversarial/property probes=17 additional cases; 768 profiles; 162 monotonic pairs
Determinism=800 representative repeats; 10,000-call volume probe
Full backend=1687 passed; 7 skipped; 407 subtests passed; 1 warning
Phase 2A BLOCKER/P0/P1/P2=0/0/0/1
State=VERIFIED
Authority independently verified=false
Ready for Phase 2B=false
Ready for Phase 2B runtime GO=false
Phase 2B runtime blockers=2
Next=Resolve exact-current Phase0B authority and human-approved P95/RSS ceilings
```

### 2026-08-25 — Phase 2A implementation checkpoint

```text
Authority content=ae1af4def81c6d5170308312ec4c9eeefd5b8ab9
Authority lock=0847e57c29594faf1b85184a41b334bedd77ab38
Implementation=613cf9c140973985d03c9801a12a0fd3922f737e
Promoted fixture SHA-256=1d055110711713af58e9c2d86c6dff6362979a77dca1f5ebb4c30dd974c3e3df
State=IMPLEMENTED_SELF_VALIDATED
Self-validation=PASS
Independent implementation review=NOT RUN
Phase 2A BLOCKER/P0/P1/P2=0/0/0/1
Phase 2B runtime blockers=2
WORKING_STATE_COMMIT_CREATED=true
READY_FOR_PHASE_2B=false
READY_FOR_PHASE_2B_RUNTIME_GO=false
PRIMARY_DIRTY_WORKTREE_UNCHANGED=true
NO_UNRESOLVED_PHASE2A_BLOCKER_P0_P1_IMPLEMENTATION_DEFECT=true
Next=Independent review Phase 2A implementation
```

### 2026-08-25 — Phase 2A exact-byte authority freeze and human lock

```text
Locked authority content=ae1af4def81c6d5170308312ec4c9eeefd5b8ab9
Source pin=0e4a006eac3b9228d25905525bebd1bdf9b3b5a3
Authority packet Git blob=37219bffbe1a1aacff44db0033f6ddfd3bdb1659
Decision sheet Git blob=3aa4872129cc8ce29a22da576cba0040528ff915
Budget JSONL Git blob=c655c8bba771fe66d0b85ba201af9486353b15b6
Budget JSONL SHA-256=33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26
Profile=P2A-PROFILE-SAFE-CANDIDATE-V1
Profile digest=035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756
State=HUMAN_LOCKED
Human review complete=true
Authority locked by human=true
Authority independently verified=false
Executable=true
Implementation started=false
Ready for Phase 2A implementation=true
Ready for Phase 2B runtime GO=false
Phase 2A P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
Phase 2B runtime blockers=2
Next=Implement Phase 2A pure/offline in a new session
```

### 2026-08-25 — Phase 2A human budget review complete

```text
Base draft=f43c8d1b07c43850061125f08ca414c5ea4892cc
Source pin=0e4a006eac3b9228d25905525bebd1bdf9b3b5a3
State=HUMAN_REVIEWED_AUTHORITY_CANDIDATE
D001..D030=APPROVE
Profile=P2A-PROFILE-SAFE-CANDIDATE-V1
Profile canonical fields changed=false
Profile digest recomputed=035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756
Human-reviewed JSONL SHA-256=33ed9c35e490f232e6b4ad7121ec413e538d8b23b196aee97e4b95c0627f8a26
Current-year rows=25 reviewed, 0 modified, 0 rejected, 0 unresolved
Synthetic rows=30 reviewed, 5 modified/approved, 0 rejected, 0 unresolved
Phase 2A blocker/P0/P1/P2=0/0/0/1
Phase 2B runtime blockers=2
Human review complete=true
Authority locked=false
Implementation started=false
Ready for Phase 2A authority freeze=true
Ready for Phase 2A implementation=false
Ready for Phase 2B runtime GO=false
Next=Freeze exact bytes and create separate human lock
```

### 2026-08-25 — Phase 2A execution-budget authority draft

```text
Base checkpoint=fec8c517513ac9b81f0ea40ffa885fa414486e4e
State=AUTHORITY_DRAFT
Budget schema=execution-budget-schema-v1
Plan schema=execution-plan-schema-v1
Planner=execution-planner-v1
Candidate profile=P2A-PROFILE-SAFE-CANDIDATE-V1
Candidate profile digest=035b691e0b4e65f0b9db53217c1fb7d85d92572426ec928996de612ba8167756
Candidate JSONL SHA-256=029b005690152b9c0580255cd1b9ab171feb1335b2d27006ea2a5ca413612346
Current-year=25 queries, 41 required clues, 24 complete, 1 partial, 0 raw_only, 0 refused
Human review complete=false
Authority locked=false
Implementation started=false
Ready for Phase 2A implementation=false
Phase0B measurement authority present=false
Ready for Phase 2B runtime GO=false
Next=Human review Phase 2A budget authority
```

### 2026-08-25 — Phase 1C independent implementation review

```text
Review start=4ddac4c65958333210677d3b25fd2e084c7eeaae
Reviewed implementation=4b14e9fdfe2ec62b23d8455b716b08beccad81d5
Independent implementation review=PASS
Report=docs/Reports/AIC_SearchV2_Phase1C_Independent_Review_2026-08-25.md
State=VERIFIED
Authority independently verified=false
Ready for Phase 2A=true
Next=Phase 2A authority or implementation gate
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
```

### 2026-08-25 — Phase 1C implementation checkpoint

```text
Authority content=a88459671832744fb9ce4804aae0d44865a96919
Authority lock=4224118ca7143d0cf97fa8080c090eade4f452d2
Implementation=4b14e9fdfe2ec62b23d8455b716b08beccad81d5
Promoted fixture SHA-256=737bf2aa9964d4f1e7a905d10bcac341b03c41a648270fbb7cfe53ba92dcf996
State=IMPLEMENTED_SELF_VALIDATED
Independent implementation review=NOT RUN
Ready for Phase 2A=false
Next=Independent Phase 1C implementation review
```

### 2026-08-25 — Phase 1C exact-byte authority freeze and human lock

```text
Locked authority content=a88459671832744fb9ce4804aae0d44865a96919
Locked intent Git blob=3cdb9f9585ca328d94c7828eb77856252daa89f4
Locked intent SHA-256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
State=HUMAN_LOCKED
Human approval complete=true
Authority locked by human=true
Independent Phase 1C authority verification=false
Executable=true
Implementation started=false
Next=Implement Phase 1C pure/offline in a new session
P2=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
```

### 2026-08-25 — Phase 1C human intent review complete

```text
Draft parent=a988eff9b242e6e012629eba121b2c84a1cbb783
State=HUMAN_REVIEWED_AUTHORITY_CANDIDATE
D001..D020=REVIEWED
Current-year rows=42 reviewed; 30 approved; 11 modified/approved; 1 unresolved
Q12=HUMAN_POSITIVE_UNRESOLVED_COVERAGE_OPTION_A
Human-reviewed JSONL SHA-256=e6d5a492e3cff80b7237247626b218c45c90f3004189d986c82f45e270ac9df4
Human review complete=true
Authority locked=false
Executable=false
Implementation started=false
Next=Freeze exact bytes and obtain separate human lock
```

### 2026-08-25 — Phase 1C authority and intent-label freeze preparation

```text
Base checkpoint=0e481346a74da8f87756ffeae98b72e187fd9758
State=AUTHORITY_DRAFT
Candidate commit=SELF — the Git commit containing this Working State
Candidate JSONL SHA-256=b8f4784333a3de90e74fa658e2ce9bdf2c5bd401d61b7be344b522ee09bb55b8
Human approval=PENDING
Authority locked=false
Executable=false
Implementation started=false
Next=Human review Phase 1C authority / intent labels
```

### 2026-08-24 — Phase 1B Independent Implementation Review

```text
Reviewed implementation=4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f
Verdict=PASS
State transition=IMPLEMENTED_SELF_VALIDATED -> VERIFIED
Independent review report=docs/Reports/AIC_SearchV2_Phase1B_Independent_Review_2026-08-24.md
Next=Phase 1C gate
FINAL_INDEPENDENT_AUTHORITY_REVIEW_SKIPPED_BY_HUMAN=true
```

### 2026-08-24 — Phase 1B implementation checkpoint

```text
Authority=71d720601a2fda92433b31c7dafbe17feb2b426c
Fixture authority=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
Implementation=4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f
State=IMPLEMENTED_SELF_VALIDATED
Independent implementation review=NOT RUN
Next=Phase 1C
```
