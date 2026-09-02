# AIC Search V2 — X3 A2 Production Promotion (2026-09-03)

## 1. Kết luận điều hành và authorization

```text
HUMAN_APPROVAL_PRESENT=true
HUMAN_APPROVAL_SCOPE=PROMOTE_FROZEN_X3_A2_K10_TO_SEARCH_V2_PRODUCTION_X3_PATH_ONLY
AUTHORIZED_POLICY=BEST_SOURCE_PREFIX_PROTECTION_K10
AUTHORIZED_THRESHOLD=10
X3_PRODUCTION_PROMOTION_VERDICT=PASS
```

Frozen A2 `BEST_SOURCE_PREFIX_PROTECTION_K10` đã được nối vào đúng X3 seam của production Search V2. Search V2 ON cho KIS/QA nay chọn policy ID `search-v2-x3-best-source-prefix-k10-v1`; OFF path, default backend/frontend, Phase5 5x1, Legacy Fusion, QA, TRAKE, OCR/ASR và rescue không đổi. Không có quyền retune, tạo policy mới, bật default, đổi layer khác, push hoặc merge.

## 2. Git, worktree base và dirty-primary protection

```text
PRIMARY_BRANCH=phase2-plus
PRIMARY_HEAD=284f719cd18bc6c141a94df60821f84ddd9dbef7
ORIGIN_PHASE2_PLUS=5a9d982e5f4d70db032185af5f3a0dd78d14adb1
LOCAL_REMOTE_RELATION=LOCAL_AHEAD_BY_24_REMOTE_BEHIND_BY_0
REVIEW_BRANCH=codex/x3-a2-promotion-review-20260903
REVIEW_HEAD=263ad0617b2ad2ee7b5305b8205c006d32a2c5a5
PROMOTION_BRANCH=codex/x3-a2-production-promotion-20260903
PROMOTION_START_HEAD=263ad0617b2ad2ee7b5305b8205c006d32a2c5a5
PROMOTION_WORKTREE=C:\Users\Admin\Code\AI Challenge-x3-a2-production-promotion
```

Primary có 10.162 status rows trước task, gồm 6 tracked edits và 10.156 untracked entries. Mọi edit/validation/commit diễn ra ở isolated promotion worktree từ exact reviewed final HEAD; không reset, clean, stash, rebase, merge, prune hoặc sửa primary.

Protected primary hashes trước promotion:

```text
runs/d1/manifest.jsonl=886445018C24638E346A945E01F841D4761C601D859D8547223432EB0F8ADDD3
runs/d1/queries.jsonl=445C507AF5C5224432B99E3F58E4ABFA0E35793BDCBB86E69937579998217F4B
```

## 3. Frozen reviewed candidate

| Authority | SHA-256 / value | Result |
|---|---|---|
| A2 canonical policy | `a1df4c495c6ac7ce156e4c33f56e1624520d89181e3af55fb35ab1062931aae7` | PASS |
| threshold | `10` | PASS |
| experiment module | `76d900b676509053c412eec43c469964ddc48e1515f7f14a71864c8e13cc724a` | PASS |
| protocol | `09bf726689768119ca87563c55012c0dc911e3df5dad0362802473420221376b` | PASS |
| stage ledger | `f43b52d10ab595e6de81aefb12061902835e239fe29f68ad9729bfb4d46e540b` | PASS |
| replay summary | `1f945f179b5ec1c088970a5b2ad5aea9ab1e8295ac91154a4b278e14227899c0` | PASS |
| paired result | `1fb7ef9b2d17eb5ee3440be38aadfeae33ec9d22a602a94882a3fa06c0a062a3` | PASS |
| paired CSV | `07ea18aa9f7aee6044ef2fd4801a08b8e403129a4c6c5c854ce2df9fce27b912` | PASS |
| checkpoint index | `dd8ff2ecec2e416acee2ef78664711166bc345c0f30736464d5086ab4df5e885` | PASS |
| Silver fixture | `b8bfd97e9e90bd370fb71a1c8b207e131ccecbe1b017ae7f70b7366db12216cd` | PASS |

Review gate trước wiring pass `5 passed in 66.93s`. Frozen experiment module không bị sửa; production implementation được equivalence-gate với exact frozen output.

```text
FROZEN_A2_POLICY_VERIFIED=true
FROZEN_A2_THRESHOLD=10
A2_BEHAVIOR_CHANGED_BEFORE_WIRING=false
```

## 4. service.py TRAKE provenance

Primary `backend/aic/service.py` có đúng hai dòng TRAKE-only chưa commit so với reviewed clean HEAD: thêm tham số `diversify_tuples: bool = False` và forward `diversify_tuples=diversify_tuples`. Primary hash là `fdd0c673b65d680f9e18392f4bded2a58350f98a90761816d23327a9424498be`; reviewed/promotion base hash là `096b761e3bad4b2d28788fcbe2fc80915ed836c41d7ffe468a586ef678786597`.

X3 wiring không cần sửa `service.py`; file không có trong promotion diff/commits. Test còn assert clean service hash để ngăn TRAKE bytes lọt vào promotion.

```text
PREEXISTING_SERVICE_TRAKE_EDIT_IDENTIFIED=true
PREEXISTING_SERVICE_TRAKE_EDIT_INCLUDED_IN_PROMOTION=false
```

## 5. Real X3 call path và production wiring

`AicSearchService.search` → `run_phase3_plus_contest_cut` → Phase3 aggregation → Phase4 temporal → Phase5 `build_refinement_bundle` 5x1 → neutral X2 `apply_verifier_adjustments` → X3 `select_final_slots` → `phase3_plus_record` → `AicSearchResponse.search_v2_phase3` → workspace `_operator_machine_results` → operator slots.

Production seam nhỏ nhất nằm trong `run_phase3_plus_contest_cut`: gọi `select_final_slots(..., policy_id=X3_PRODUCTION_POLICY_ID)`. Policy ID được serialize thành `x3_policy_id` trong X4/API record.

A2 production thực hiện đúng frozen semantics: rank nguồn authoritative tốt nhất, protect unique identities có rank `<=10`, order theo `(best_source_rank, current_rrf_rank)`, seed frames/shots của prefix, chạy tiered shot diversity hiện có trên tail, giữ nguyên pre-diversity Top100 membership, rồi structural validation. Không có query/video/frame/text/hash/GT branch và không import experiment/Silver trong production module. Frozen experiment module phải byte-nguyên vẹn và production không được import experiment, nên equivalence test 28/28 là guard chống divergence.

## 6. Rollback A0

```text
A0=search-v2-x3-current-a0-v1
A2=search-v2-x3-best-source-prefix-k10-v1
X3_PRODUCTION_POLICY_ID=A2
A0_ROLLBACK_PATH_PRESENT=true
```

Direct callers mặc định vẫn là A0 để giữ historical/evaluation behavior. Rollback production là narrow deterministic change đổi `X3_PRODUCTION_POLICY_ID` từ A2 về A0; không cần rewrite history và không mở user-facing tuning control. Frozen A0 q4 output được test canonical-byte exact.

## 7. Default behavior và Phase5 unchanged

```text
BACKEND_SEARCH_V2_DEFAULT=false
WORKSPACE_SEARCH_V2_DEFAULT=false
FRONTEND_SEARCH_V2_DEFAULT=false
SEARCH_V2_DEFAULT_CHANGED=false
PRODUCTION_PHASE5_POLICY=5x1
MAX_REFINEMENT_VIDEOS=5
MAX_FRAMES_PER_CLUE=1
MAX_ROWS_SCORED=9480
PHASE5_CHANGED=false
```

Backend models vẫn `experimental_search_v2: bool = False`; frontend vẫn `useState(false)` và loại TRAKE bằng `searchV2 && query.query_type !== "trake"`. OFF service/workspace tests chứng minh legacy machine ranking giữ nguyên.

## 8. Frozen 28-query production equivalence replay

Production selector chạy trên exact 28 frozen X3 checkpoints. Mỗi query tái tạo output từ normal localization/legacy/shot-map inputs và canonical-serialize `ranked` record. Kết quả khớp reviewed A2 28/28; A0/A2 membership bằng nhau cho cả 28; mỗi valid output có đúng 100 unique official identities.

Metric được tái tính từ production outputs:

| Metric | Production A2 |
|---|---:|
| Top1 / Top5 / Top20 / Top50 / Top100 | `1 / 5 / 6 / 9 / 13` |
| same-shot hit | `19` |
| median same-shot rank | `19` |
| median nearest delta | `13` |
| P90 nearest delta | `422` |
| severe regressions | `0` |
| membership changes | `0` |
| distinct final shots | `2566` |

Focused production replay pass `11 passed in 39.51s`; timing chỉ là offline diagnostic, không phải production SLA.

## 9. Hard anchors và regression guards

```text
Q4=A0_EXACT_100;A2_EXACT_3;PASS
Q26=A0_EXACT_96;A2_EXACT_13;PASS
Q11=A2_EXACT_26;SAME_SHOT_26;DELTA_0;PASS_ACCEPTABLE_MINOR_ORDER_CHANGE
Q28=A2_EXACT_2;SAME_SHOT_2;DELTA_0;PASS_IMPROVEMENT
Q24=A2_EXACT_NONE;SAME_SHOT_83;DELTA_352;PASS_UNCHANGED
Q2=A2_EXACT_NONE;SAME_SHOT_28;DELTA_60;PASS_UNCHANGED
Q23=A2_EXACT_24;SAME_SHOT_24;DELTA_0;PASS_ACCEPTABLE_MINOR_ORDER_CHANGE
Q1=A2_EXACT_92;SAME_SHOT_19;DELTA_0;PASS_ACCEPTABLE_MINOR_SAME_SHOT_CHANGE
Q29=A2_EXACT_NONE;SAME_SHOT_37;DELTA_25;PASS_ACCEPTABLE_MINOR_SAME_SHOT_CHANGE
```

Các guard khớp independent review; severe regression count vẫn bằng 0.

## 10. Real production-path integration evidence

Existing API/service integration đi qua real request/service/orchestrator/X3/X4 serialization code và assert response `x3_policy_id=search-v2-x3-best-source-prefix-k10-v1`, operator-consumable phase3 record cùng 100-slot contract. Nhóm chọn lọc OFF/ON/API/workspace fallback/QA/TRAKE pass `9 passed in 3.75s`.

Đây là real production code path với existing controlled fixtures. Không chạy lại retrieval/model trên live corpus cho 28 query và không download asset mới, vì frozen upstream replay đã đủ kiểm tra implementation equivalence mà không lặp retrieval đắt đỏ.

## 11. Fallback, identity và boundedness

Controlled invalid cases gồm legacy density thiếu, shot map thiếu, malformed localization, non-official `top=99`, và duplicate tail output. Tất cả fail closed về exact `legacy_fused[:top]` cùng `SEARCH_V2_X3_FALLBACK_TO_LEGACY`.

Replay kiểm tra riêng `(video_id, official_n, frame_idx, shot_id)` trên 2.800 slots, không synthesize FPS/PTS hoặc collapse identity spaces. A2 chỉ reorder current RRF Top100; prefix/tail finite; không thêm candidate, retrieval, model call hay unbounded structure.

```text
PRODUCTION_A2_FALLBACK=PASS
IDENTITY_CONTRACT=PASS
A2_BOUNDEDNESS=PASS
NO_NEW_MODEL_CALLS=true
NO_RETRIEVAL_EXPANSION=true
```

## 12. Validation

| Gate | Result |
|---|---|
| frozen review focused gate | `5 passed in 66.93s` |
| production replay/unit gate | `11 passed in 39.51s` |
| surrounding X3 historical regression | `31 passed in 80.53s` |
| selected real-path/off/fallback/QA/TRAKE integration | `9 passed in 3.75s` |
| full AIC scope: 101 `test_aic*.py` + submission path guard | `2131 passed, 9 skipped, 415 subtests in 351.74s` |
| `ruff check backend/ scripts/ pipelines/ tests/` | PASS |
| `ruff format --check backend/ scripts/ pipelines/ tests/` | PASS, 312 files |
| `git diff --check` | PASS |
| frontend tests | NOT_RUN_NOT_TOUCHED; source default inspected false |

## 13. Diff classification và commits

| Path | Classification |
|---|---|
| `backend/aic/search_v2/x3_policy.py` | A2_PRODUCTION_WIRING |
| `backend/aic/search_v2/localization.py` | A2_PRODUCTION_WIRING |
| `backend/api/aic_models.py` | A2_PRODUCTION_WIRING |
| `tests/test_aic_x3_a2_production_promotion.py` | A2_TEST |
| `tests/test_aic_r2_x3_a2_promotion_review.py` | A2_TEST |
| `tests/test_aic_service_api.py` | A2_TEST |
| this report + Current Working State | A2_DOC |

Production commit: `f3632e9 feat(aic): promote reviewed X3 rank protection`. Test commit: `d6166db test(aic): gate promoted X3 A2 behavior`. Staging dùng exact paths; `runs/d1`, `service.py`, evidence junctions và test-generated output không được stage.

## 14. Known limitations

- R2 Silver Reference là retrospective engineering benchmark, không phải official GT hoặc unseen holdout.
- A2 chỉ reorder current pre-diversity Top100; identity ngoài membership đó không được rescue.
- Median same-shot rank là 19 so với A0 17; q11/q23/q1/q29 có minor reorder đã được independent review chấp nhận.
- Full live 28-query retrieval/model rerun không thực hiện; evidence là exact frozen upstream replay cộng real service code-path integration fixtures.
- Promotion worktree có untracked evidence junctions và hai test-generated `runs/ui_export_DEBUG_*` directories. Chúng không được stage/commit hoặc xóa trong task này.

## 15. Production promotion verdict

```text
PRODUCTION_A2_WIRING_COMPLETE=true
PRODUCTION_A2_REPLAY_MATCHES_REVIEWED_A2=true
SEARCH_V2_OFF_REGRESSION=PASS
X3_PRODUCTION_PROMOTION_VERDICT=COMPLETE
PUSHED=false
MERGED=false
```

AIC X3 A2 PRODUCTION PROMOTION COMPLETE — REVIEWED K10 RANK PROTECTION IS NOW THE SEARCH V2 X3 PRODUCTION POLICY, SEARCH V2 DEFAULT REMAINS OFF, PHASE5 REMAINS 5X1

## 16. One next accuracy frontier

Một frontier nên được cân nhắc riêng là `LEGACY_FUSION_RANKING_DIAGNOSTIC`, vì boundary ledger trước đó gán Legacy Fusion là first-major loss cho 9 query — lớp lớn nhất còn lại. Đây chỉ là đề xuất cho task mới có gate/approval riêng; session này không thay đổi Legacy Fusion.
