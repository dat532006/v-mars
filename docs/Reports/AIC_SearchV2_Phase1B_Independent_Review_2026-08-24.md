# AIC Search V2 Phase 1B — Independent Implementation Review

Ngày review: `2026-08-24`

## Exact review state

```text
REVIEW_WORKTREE=C:\Users\Admin\Code\AI Challenge-search-v2-phase1b-review
REVIEW_BRANCH=codex/search-v2-phase1b-review
HEAD_AT_REVIEW_START=ef3b87dfd395c53a3998cd93a7ce4fdbc3197a4c

Authority SHA=71d720601a2fda92433b31c7dafbe17feb2b426c
Fixture SHA=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
Implementation SHA=4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f
Pre-review Working State SHA=ef3b87dfd395c53a3998cd93a7ce4fdbc3197a4c

HEAD_EXACT=true
AUTHORITY_LINEAGE_VALID=true
IMPLEMENTATION_WORKING_STATE_LINEAGE_VALID=true
```

Authority `71d7206...` là tổ tiên của implementation `4e443e0...`; implementation là tổ tiên của checkpoint `ef3b87d...`. Diff `4e443e0...ef3b87d` chỉ thêm `docs/Plans/AIC_SearchV2_Working_State.md`.

Lịch sử authority được giữ nguyên:

```text
FINAL_INDEPENDENT_AUTHORITY_REVIEW_SKIPPED_BY_HUMAN=true
```

Review này xác minh implementation. Nó không hồi tố một authority re-review đã bị human bỏ qua và không ghi `INDEPENDENT_AUTHORITY_REVIEW_ROUND4_PASS=true`.

## Scope reviewed

- Exact implementation diff `71d7206...4e443e0`.
- Conformity với authority packet Round 4 và decision sheet.
- Hai fixture JSONL theo exact Git blob/byte/hash.
- Phase 1A compatibility và V1 input-domain fail-closed.
- Parser grammar, H001 precedence/no-resume, warning pre-scan, TRAKE q16, terminal QA, constraints, status, canonical serialization và digest.
- Determinism khi lặp execution và đảo matcher/detector order.
- Regression, scope, purity, security và file safety.

Implementation diff có đúng năm path allowlist:

```text
backend/aic/search_v2/__init__.py
backend/aic/search_v2/query_plan.py
backend/aic/search_v2/semantic_structurer.py
tests/fixtures/aic_search_v2_phase1b_structure_v1.jsonl
tests/test_aic_search_v2_semantic_structurer.py
```

Không có frontend, API/runtime wiring, ranking, OCR retrieval, production default hoặc Phase 1C logic trong diff.

## Test evidence

| Gate | Independent result |
|---|---|
| Phase 1A | `37 passed in 0.36s` |
| Phase 1B targeted | `60 passed in 0.20s` |
| Frozen authority audit | `35/35 PASS`: 25 runtime, 3 input-contract, 1 validator-only, 6 historical metadata |
| Source clue slices / hashes | `40/40 PASS` / `40/40 PASS` |
| Constraint slices / hashes | `22/22 PASS` / `22/22 PASS` |
| Adversarial contract cases | `49/49 PASS` |
| Canonical repeat executions | `400/400 PASS`: 100 mỗi trạng thái `complete`, `partial`, `raw_only`, `failed` |
| Total independent adversarial assertions | `449/449 PASS` |
| Full backend | `1491 passed, 7 skipped, 407 subtests passed, 1 warning in 116.90s` |
| Ruff | `All checks passed` |
| Ruff format | `258 files already formatted` |
| `git diff --check` | `PASS` |

Warning duy nhất của full suite là optional dependency đã biết tại `pipelines/run_asr.py:35`: `faster-whisper is not installed`. Không liên quan Phase 1B.

Hai authority fixture có cùng Git blob LF, cùng `72,930` byte và cùng SHA-256 khóa `bd85da0...`. Review worktree được checkout với command-local `core.autocrlf=false` để working bytes đúng Git blob; không sửa code/test/fixture.

## Critical contract verification

```text
IMPLEMENTATION_DIFF_SCOPE_VALID=true

AUTHORITY_FIXTURE_SHA=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
PROMOTED_FIXTURE_SHA=bd85da0ba27fc77e9e008b5535e686b23b2d8a0fb06f2a1be9a175eb6c296b11
FIXTURE_BYTES_IDENTICAL=true

PHASE1A_COMPATIBILITY=true
V1_INPUT_DOMAIN_EXACT=true
INVALID_V1_RETURNS_NO_V2=true
INVALID_V1_NO_DIGEST=true
RETURN_V1_UNCHANGED_PATH_EXISTS=false
VALID_FAILED_V1_PATH_CORRECT=true

EXACT_SOURCE_PRESERVATION=true
UNICODE_CODEPOINT_SPANS=true
FINITE_SENTENCE_GRAMMAR_CORRECT=true
LEADING_WHITESPACE_POLICY_CORRECT=true
PREFIX_BOUNDARY_RULE_CORRECT=true

H001_OVER_B001=true
H001_OVER_B002=true
H001_OVER_B003=true
E018_INDEPENDENT_TEST=PASS
HARD_STOP_NO_RESUME=true

WHOLE_SOURCE_WARNING_PRESCAN=true
HARD_STOP_LATER_W002_DETECTED=true
HARD_STOP_LATER_W004_DETECTED=true

WARNING_REGISTRY_CLOSED=true
WARNING_DEDUP=true
WARNING_TOTAL_ORDER=true
WARNING_PLAN_ONLY=true
WARNING_ORDER_INDEPENDENT=true

Q16_TEST=PASS
Q16_EVENT_CLUE_COUNT=3
Q16_PROLOGUE_EMITTED=false
OLD_TRAKE_COLON_NOT_PROMOTED=true
TERMINAL_QA_RULE_CORRECT=true

CONSTRAINT_MATCH_SELECTION_CORRECT=true
E011_INDEPENDENT_TEST=PASS
CONSTRAINT_ITERATION_INDEPENDENT=true
CONSTRAINT_IDS_AFTER_COLLISION=true
LOW_LEVEL_OVERLAP_VALIDATOR=true

STATUS_DERIVATION_CORRECT=true
RAW_ONLY_BOOL_CONSISTENT=true
V2_CANONICAL_SERIALIZATION_CORRECT=true
CANONICAL_DETERMINISM=PASS

ALL_AUTHORITY_FIXTURES=PASS
OLD_AUTHORITY_SEPARATION_PRESERVED=true
PHASE1C_LOGIC_LEAKED_INTO_PHASE1B=false
RUNTIME_SEARCH_WIRING_CHANGED=false
PRODUCTION_DEFAULTS_CHANGED=false
RANKING_CHANGED=false
FRONTEND_CHANGED=false
TEST_ORACLE_INDEPENDENT_ENOUGH=true
PHASE1B_PURE_EXECUTION=true
```

## Findings

```text
BLOCKER=0
P0=0
P1=0
P2=1
```

### P2 — Fixture EOL chưa được khóa trong `.gitattributes`

- File: `.gitattributes` — thiếu rule cho hai fixture Phase 1B; probe liên quan: `test_promoted_fixture_hash_counts_and_authority_tiers_are_exact`.
- Exact issue: với global `core.autocrlf=true`, checkout mặc định chuyển 35 LF thành CRLF. Working-file SHA thành `cc6cedb7...` dù exact Git blob vẫn là `bd85da0...`.
- Why it matters: byte-hash test có thể fail trên Windows vì checkout policy, không phải provenance/code drift.
- Required correction: trong một change riêng đã review, khóa LF hoặc raw-byte handling cho đúng hai fixture (ví dụ rule hẹp `eol=lf`), rồi xác minh clone Windows/Linux. Không sửa trong implementation-review commit này vì ngoài docs-only checkpoint scope.

P2 này không đổi canonical behavior, Git blob authority, runtime output hoặc Phase 1C consumer contract.

## Verdict

```text
PHASE_1B_SELF_VALIDATION_PASS=true
PHASE_1B_INDEPENDENTLY_VERIFIED=true
READY_FOR_PHASE_1C=true
```

Phase 1B implementation tại exact SHA `4e443e0a0d7c8f9deedaaaa8a6daff7646f6334f` faithfully implements authority được human khóa cho implementation tại `71d720601a2fda92433b31c7dafbe17feb2b426c`, không semantic broadening, hidden normalization, nondeterministic fallback hoặc runtime/ranking scope creep.

SEARCH V2 PHASE 1B IMPLEMENTATION INDEPENDENTLY VERIFIED — READY FOR PHASE 1C
