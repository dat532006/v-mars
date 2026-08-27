# AIC Search V2 — Phase 2B Final Functional Review (Accuracy-First)

**Ngày review:** 2026-08-28

**Loại:** independent functional + architectural promotion review

**Verdict:** **PASS — PHASE2B RUNTIME GO**

```text
REVIEW_BRANCH=phase2-plus
REVIEW_BASE_SHA=5090a74eddf46f80b7de601f13e314da4a6c22dd
STABLE_DEVELOP_SHA=303ef056a5aa8b1b74074a9ec059a238b8b4327a
LOCAL_REMOTE_EQUAL_BEFORE_REVIEW=true
SEARCH_V2_PRIMARY_PRIORITY=ACCURACY_FIRST
PHASE2B_FINAL_FUNCTIONAL_REVIEW=PASS
PHASE2B_RUNTIME_GO=true
PHASE2B_RUNTIME_GO_SHA=5090a74eddf46f80b7de601f13e314da4a6c22dd
PHASE2B_5_AUTHORIZED=false
PHASE3_AUTHORIZED=false
HANDOFF_24GB_RELEASED=false
NEXT_ACTION=PHASE_2B_5_INTERFACE_LOCK
```

## 1. Phạm vi, policy và an toàn worktree

Review chạy trực tiếp trên `phase2-plus`; local HEAD và
`origin/phase2-plus` cùng bằng exact review base `5090a74...`. Không pull,
merge, rebase, reset, stash, clean, tạo branch/worktree hay chạy lại benchmark
hiệu năng lịch sử.

Policy authoritative là Accuracy-First. Hai trần `P95 <= 2812 ms` và
`RSS <= 4891 MiB` đã retired; review không dùng chúng làm blocker và không dựng
trần thay thế. Correctness, authority, identity, provenance, finite bounds và
operational safety vẫn là hard gate.

Hai file tracked dirty và ba duplicate untracked được hash trước review:

| Path | SHA-256 trước review |
|---|---|
| `runs/d1/manifest.jsonl` | `886445018c24638e346a945e01f841d4761c601d859d8547223432eb0f8addd3` |
| `runs/d1/queries.jsonl` | `445c507af5c5224432b99e3f58e4abfa0e35793bdcbb86e69937579998217f4b` |
| `docs/Reports/R1_OLD.txt` | `aa8fe36f1ced87a293b6f757a962838ba32f70e2975a2ed8a101d3deb6c308ff` |
| `docs/Reports/R2_OLD.txt` | `0687d9a611664ca5115da704965a661f9de3b74d73e08e1dd8e2639eed8fa06f` |
| `docs/Reports/R3_OLD.txt` | `f569b64335e0d997491f00c1574af433de4a818f7b87f7d061dbd433cfac2c11` |

Không production code hoặc test code nào được sửa trong phiên review.

## 2. Code path hiện hành

Đường ON được dựng lại từ code, không suy ra từ report:

```text
raw query và exact UTF-8 source SHA
  -> QueryPlanEnvelopeV1/V2 lossless structuring
  -> advisory CapabilityIntentEnvelopeV1
  -> Phase2A locked execution plan
  -> frozen EN cho arm1/arm2, exact VI cho arm3, OCR-B nếu authority cho phép
  -> bounded native runtime
  -> union candidate theo (video_id, frame_idx), giữ mọi evidence_id
  -> sidecar quan sát; legacy production result/order giữ nguyên
```

Điểm neo trong code:

- `backend/aic/search_v2/query_plan.py:L326-L371` tạo base plan pure,
  `span_unit=unicode_codepoint_v1`, source SHA và raw-only fallback;
  `L769-L772`, `L835-L869` fail closed nếu clue SHA/status/raw-only sai.
- `backend/aic/search_v2/execution_budget.py:L46-L49`, `L476-L489` pin profile
  và các finite bounds; `L102-L108`, `L1512-L1530` giữ raw baseline ngoài
  Phase2A.
- `backend/aic/search_v2/runtime.py:L581-L628` thực thi ownership/admission;
  `L841-L1208` revalidate plan, pre-resolve authority, gọi channel theo plan,
  cap candidates/evidence và trả raw-only khi required work thất bại.
- `backend/aic/service.py:L1296-L1390` dựng sidecar; `L1392-L1589` chạy legacy
  route trước rồi mới chạy sidecar. Sidecar không thay production result.
- `backend/api/aic_models.py:L47-L65`, `L110-L177` bind semantic source bằng
  exact hash + query ID, default Search V2/OCR là `false`, và cấm bật đồng thời
  OCR legacy với OCR do Search V2 sở hữu.

## 3. Semantic contract và bốn query authority trọng yếu

`source_sha256` là byte-lineage authority. `excerpt_sha256` phải bằng SHA-256
của exact UTF-8 clue text. Zero clue, invalid structure hoặc detector/source
failure không thể giả `complete`; chúng đi `raw_only`/`failed`. Capability
intents chỉ tư vấn routing, không tạo evidence.

Replay ON được parse lại trực tiếp từ raw JSONL:

| Query | Kết quả độc lập |
|---|---|
| q16 | `complete`, đúng 3 source clues, 9 visual calls, OCR=0; không có clue thứ tư/prologue giả |
| q17 | `complete`, 2 clues, 6 visual calls, đúng 1 OCR-B call, `top_k=300`, trả 86 rows |
| q12 | `complete`, đúng 1 clue, 3 visual calls, OCR=0 theo accepted human false-negative policy |
| q22 | `partial`, 1 clue, 3 visual calls, ASR call=0; stop reasons `ASR_EXECUTION_UNAVAILABLE` và `ASR_REQUESTED_UNAVAILABLE`, không fake complete |

## 4. OFF/ON compatibility và raw fallback

Raw evidence hiện hữu và được hash lại:

| Artifact | SHA-256 |
|---|---|
| OFF `warmup_replay.jsonl` | `f8c99039a708b97d29e5332f1fd02a67b775045bce41a1b73f5ff906a0a7783b` |
| OFF `summary.json` | `a161aba430213b607b2627434284e232cbc5bf9f40d04473f5de770e92e15752` |
| OFF `semantic_gate.json` | `7f8962a1af971848880b8994839a1eb32ec8607e6690f817759c6274c3ba63cd` |
| ON `warmup_replay.jsonl` | `baa0aac519f039acfa77b5f7133c35b8232e94dd99281103a8db187bf2139cd9` |
| ON `summary.json` | `4baabdf4ae285d7f55cb79854075fd6ee518294a9c74b944246b6399f603a52d` |
| ON `semantic_gate.json` | `23f6a18ea8d1b7beb6ecf958f24b5f6bee1cd6d508e4ef1631afaa43f5c69dff` |

Independent recomputation từ hai warmup files:

```text
OFF_QUERY_COUNT=25
OFF_SIDECAR_INVOCATIONS=0
OFF_NATIVE_REQUESTS=0
OFF_RAW_BASELINE_INVOCATIONS=25
ON_QUERY_COUNT=25
ON_STATUS_COMPLETE=24
ON_STATUS_PARTIAL=1
ON_TOTAL_CLUE_COUNT=41
ON_NATIVE_STARTED=130
ON_ARM1_CALLS=41
ON_ARM2_CALLS=41
ON_ARM3_CALLS=41
ON_OCR_CALLS=7
ON_RAW_BASELINE_INVOCATIONS=25
ON_CANDIDATES=10978
ON_EVIDENCE_RECORDS=13080
PRODUCTION_ORDER_MISMATCH_COUNT=0
PRODUCTION_IDENTITY_MISMATCH_COUNT=0
CANDIDATE_KEY_DUPLICATE_COUNT=0
CANDIDATE_EVIDENCE_LINK_FAILURES=0
ORPHAN_EVIDENCE_COUNT=0
TRANSLATOR_FALLBACK_NATIVE_REQUESTS=0
```

Raw baseline contract trong `execution_budget.py:L102-L108` vẫn exact:

```json
{
  "execution_count_in_phase2a": 0,
  "future_runtime_invocation_count": 1,
  "owner": "legacy_raw_baseline_runtime",
  "per_clue_call_budget_included": false,
  "unchanged": true
}
```

OFF vì vậy vẫn là legacy-only. ON gọi cùng legacy baseline đúng một lần/query;
Search V2 là supplemental sidecar và invalid/unsupported structured work vẫn
fail closed về raw-only.

## 5. Execution bounds và native ownership

Locked profile `P2A-PROFILE-SAFE-CANDIDATE-V1` có digest
`035b691e...` và finite bounds:

| Bound | Giá trị |
|---|---:|
| clues | 3 |
| visual arms/clue | 3 |
| optional channels/clue | 1 |
| top-k arm1/2/3 | 100 |
| top-k OCR-B | 300 |
| total retrieval calls | 12 |
| returned rows / unique candidates / evidence records | 1800 / 1800 / 1800 |
| evidence bytes | 4,194,304 |
| videos refinement / clues per video / rows scored | 5 / 3 / 9,480 |
| per-channel timeout / total deadline | 10,000 / 120,000 ms |

Planner và runtime cùng revalidate; runtime không nhận plan chỉ vì object đã
được tạo trước đó. Required clue vượt cap, row/evidence/call vượt cap hoặc
authority không resolve đều fail closed.

Native model hiện hành là persistent bounded pool:

- `PHASE2B_NATIVE_MAX_IN_FLIGHT=4`, waiting queue=0
  (`runtime.py:L62-L63`);
- một singleton pool bốn slots (`L341-L463`), không tạo
  `ThreadPoolExecutor` mới cho mỗi SigLIP/PyTorch call;
- release-once owner được dựng trước acquisition; sau successful submit,
  native finalizer sở hữu check-in/release; caller timeout không release sớm
  (`L581-L628`);
- abandoned native call có thể hoàn tất trễ nhưng không late-commit và toàn
  process vẫn bị K=4 giới hạn;
- request-local embedding cache không vượt lifetime request;
- translator fallback là local-only, serialized và bounded, nhưng frozen
  current-year path đã resolve toàn bộ trước execution nên observed translator
  calls bằng 0.

Independent worker probe trước đó trên đúng implementation semantics cho thấy
41 rồi 82 calls vẫn tái dùng cùng slots/threads; RSS slope ở 41 calls thứ hai
là `0.001144 MiB/call`, trong khi positive control tái tạo executor-per-call
là `1.896674 MiB/call`. Focused tests hiện tại tái xác nhận acquisition,
timeout, abandonment, finalizer và multi-wave reuse.

## 6. Memory/stability theo Accuracy-First

```text
MEMORY_BEHAVIOR_CLASSIFICATION=BOUNDED_WITH_SMALL_SUSTAINED_DRIFT_TO_MONITOR
CRASH_RISK_FOUND=false
OOM_RISK_FOUND=false
HANG_DEADLOCK_RISK_FOUND=false
UNBOUNDED_WORK_FOUND=false
UNBOUNDED_MEMORY_GROWTH_FOUND=false
```

Existing official-route evidence ghi nhận ON RSS floor tăng
`4843.81 -> 4860.43 -> 4882.98 MiB` qua ba pass (~39 MiB), peak
`4905.738 MiB`. Đây là sustained drift cần theo dõi; ba pass chưa chứng minh
plateau. Tuy nhiên, con số vượt 4891 MiB không còn là gate, không có OOM/crash,
và current code đóng đường linear worker/executor growth bằng persistent K=4,
finite per-query work, finite artifacts và request-local cache. Evidence hiện
tại không chứng minh một growth path unbounded hoặc credible contest-time OOM
risk. Vì thế gate PASS với monitoring debt, không overclaim
`BOUNDED_AND_STABLE`.

Không chạy lại benchmark hiệu năng trong review này.

## 7. Official-frame identity, OCR và evidence preservation

`backend/aic/frame_identity.py:L54-L73` resolve exact `(video_id,n)` sang corpus
row/frame identity; không nội suy FPS/PTS, không đoán timestamp. OCR index dùng
`top_k=300` (`backend/aic/ocr_index.py:L119-L130`) và giữ mọi
`source_occurrences`; adapter ở `backend/aic/ocr_channel.py:L50-L144` map từng
occurrence qua canonical resolver rồi phát canonical one-to-many evidence.
`backend/aic/ocr_provenance.py:L181-L292` validate occurrence schema và winning
identity, không cho collapse mơ hồ.

Runtime union candidates bằng exact `(video_id,frame_idx)`, nhưng giữ toàn bộ
`evidence_ids`. Mỗi evidence giữ `query_id`, `clue_id`, channel/capability,
rank/score, clue/source-plan/execution-plan digests, official `n`, source
occurrence và translation provenance. `early_modality_intersection_used=false`
và `phase3_fusion_applied=false` trên toàn replay. OCR-B chỉ bổ sung; không thay
visual retrieval.

## 8. Translation và locked authority

Arm1/arm2 dùng exact frozen human-reviewed EN clue; arm3 dùng exact VI clue.
Binding key gồm `(source_plan_digest, clue_id, clue_excerpt_sha256)` và source
authority còn bind theo query ID/source SHA. Current-year evidence có 82/82
arm1/arm2 calls từ frozen authority, translator fallback=0.

Bốn `ARTIFACT_SPECS` được đọc từ HEAD Git blobs và so đồng thời Git blob,
SHA-256, byte count:

| Artifact | Git blob | SHA-256 | Bytes | Kết quả |
|---|---|---|---:|---|
| Authority Lock | `73a4ce6ec2fe3bb10e98b6b6b94f23b598898d8e` | `f7ab35be3758465d7eec2561d3c9f92f234f2cd7ebdc607dbf5db08038a8eefa` | 8,278 | PASS |
| ExactByte Freeze | `e83671d25453f68c0b6f882fc15cf777a72bf731` | `43db27da19e7b928fcdf266bc8beaba1c947288565c033c44761804a152ba963` | 4,824 | PASS |
| Human-reviewed Fixtures | `be13ae1f8005c32dfa70c49a6b73dbe346e1c8d2` | `a97708c0545295a0677fb9fde30f709d995e28c48c1dfc551e4508d97fa0c3b2` | 289,674 | PASS |
| Human-reviewed Manifest | `1772d2d504d6f038b83cec984e685f3ec76cc502` | `b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908` | 24,843 | PASS |

```text
ARTIFACT_SPEC_COUNT=4
ARTIFACT_SPEC_PASS_COUNT=4
LOCKED_AUTHORITY_INTEGRITY=PASS
```

## 9. Recovery/model sanity và validation executable

Minimal read-only sanity, không restore/review lại recovery:

```text
RECOVERY_CURRENT_COUNT=881
DURABLE_AUTHORITY_ARCHIVE_EXISTS=true
DURABLE_AUTHORITY_MANIFEST_EXISTS=true
MODEL_IDENTITY_COUNT=21/21
NEAR_MATCH_SUBSTITUTION_USED=false
```

Validation hiện tại:

```text
FOCUSED_BOUNDARY_TESTS=522 passed in 21.74s
SUPPLEMENTAL_OCR_PREFLIGHT_TESTS=92 passed in 13.46s
FULL_AIC_TEST_RESULT=1660 passed, 3 skipped, 407 subtests passed in 128.42s
FULL_AIC_TEST_EXIT_CODE=0
RUFF_CHECK=PASS
RUFF_FORMAT_CHECK=PASS (270 files already formatted)
GIT_DIFF_CHECK=PASS
```

Một supplemental command ban đầu nêu nhầm filename duplicate-gate không tồn
tại nên pytest dừng ở command selection trước collection. Nó được sửa bằng
actual repository filenames và rerun PASS 92/92; full suite độc lập vẫn PASS
exact baseline.

## 10. Verdict matrix

| Gate | Evidence | Result | Blocking? | Ghi chú |
|---|---|---|---|---|
| G01 repository/base identity | local/remote exact `5090a74...` | PASS | Có | branch và SHA đúng |
| G02 full AIC suite | 1660 passed, 3 skipped, 407 subtests | PASS | Có | exit 0, UTF-8 documented env |
| G03 query plan semantics | exact source/clue hashes, fail-closed statuses | PASS | Có | pure/deterministic contract |
| G04 q16 authority | 3 clues, 9 visual, OCR 0 | PASS | Có | không resurrect clue 4 |
| G05 q17 OCR authority | OCR-B 1 call, top-k 300, 86 rows | PASS | Có | authority-conformant |
| G06 q12 no-OCR authority | 1 clue, 3 visual, OCR 0 | PASS | Có | accepted FN giữ nguyên |
| G07 q22 partial/ASR | explicit unavailable, không fake complete | PASS | Có | non-blocking partial |
| G08 OFF/ON semantic compatibility | 25/25; 41 clues; frozen calls exact | PASS | Có | no regression |
| G09 raw fallback | Phase2A count 0, legacy owner/count 1 | PASS | Có | OFF legacy-only |
| G10 execution bounds | 12 calls, finite rows/evidence/bytes/deadline | PASS | Có | runtime revalidation |
| G11 native ownership | persistent K=4, release-once/finalizer tests | PASS | Có | không executor-per-call |
| G12 memory/stability | bounded + small sustained drift | PASS | Có | monitoring debt, no unbounded proof |
| G13 official frame identity | exact `(video_id,n)` resolver | PASS | Có | no synthesized FPS/PTS |
| G14 OCR one-to-many | occurrences preserved và validated | PASS | Có | no ambiguous collapse |
| G15 translation authority | frozen EN/VI exact, translator calls 0 | PASS | Có | query/source/clue bound |
| G16 candidate/evidence | 10,978 / 13,080; zero link/orphan failures | PASS | Có | no early intersection |
| G17 production order/identity | OFF/ON mismatches 0/0 | PASS | Có | sidecar không replace |
| G18 locked artifacts | Git blob + SHA + bytes 4/4 | PASS | Có | exact HEAD blobs |
| G19 recovery/model sanity | 881; durable archive; 21/21 | PASS | Có | no restore performed |
| G20 provenance/authority | zero candidate/evidence lineage failures | PASS | Có | digests/IDs retained |

## 11. Findings và debt

```text
BLOCKING_FINDING_COUNT=0
NON_BLOCKING_TECHNICAL_DEBT_COUNT=5
```

Non-blocking technical debt:

1. RSS floor drift nhỏ nhưng sustained trong three-pass route evidence; cần
   monitor ở workload dài hơn, không dùng retired ceiling làm pass/fail.
2. ON latency và variance còn cao; đây là diagnostic/optimization debt theo
   Accuracy-First, không phải correctness blocker.
3. q22 còn `partial` vì chưa có ASR authority/runtime được cấp phép.
4. Full Windows suite cần `PYTHONUTF8=1`; product behavior không phụ thuộc locale
   nhưng test ergonomics còn debt.
5. Working recovery root vẫn ở `%TEMP%`; durable archive ngoài Temp đã tồn tại,
   nhưng cần tiếp tục guard Storage Sense.

## 12. Final decision và phase gate

Mọi hard correctness, authority, identity, provenance, integration và finite
execution gate đều PASS. Không tìm thấy crash/OOM/hang/deadlock, unbounded query
work hoặc current evidence chứng minh unbounded memory growth. Raw fallback,
OFF compatibility, production order/identity và locked authority đều nguyên.

```text
PHASE2B_FINAL_FUNCTIONAL_REVIEW=PASS
PHASE2B_RUNTIME_GO=true
PHASE2B_RUNTIME_GO_SHA=5090a74eddf46f80b7de601f13e314da4a6c22dd
CURRENT_PHASE=PHASE_2B_5_INTERFACE_LOCK
PHASE2B_5=NOT_STARTED
PHASE2B_5_AUTHORIZED=false
PHASE3=NOT_STARTED
PHASE3_AUTHORIZED=false
HANDOFF_24GB_RELEASED=false
NEXT_ACTION=PHASE_2B_5_INTERFACE_LOCK
```

Runtime GO chỉ đóng Phase 2B. Nó không cấp phép triển khai Interface Lock trong
phiên này, không mở Phase 3 và không release làn máy 24 GB.

AIC SEARCH V2 PHASE 2B RUNTIME GO — ACCURACY-FIRST FUNCTIONAL PROMOTION APPROVED
