# CURRENT WORKING STATE — AIC Search V2

**Cập nhật:** 2026-08-28

Bản ngắn, đọc trong 2 phút. Chi tiết lịch sử từng phase nằm ở
[`docs/Plans/AIC_SearchV2_Working_State.md`](../AIC_SearchV2_Working_State.md)
và các README trong [`docs/Reports/`](../../Reports/README.md).

---

## Đang ở đâu

```text
PROJECT=AIC Search V2
STABLE_BRANCH=develop
ACTIVE_DEVELOPMENT_BRANCH=phase2-plus
NORMAL_WORKDIR=C:/Users/Admin/Code/AI Challenge
PHASE2_PLUS_BASE=303ef056a5aa8b1b74074a9ec059a238b8b4327a
CURRENT_OWNER_MACHINE=32GB
CURRENT_PHASE=PHASE_3_TECHNICAL_IMPLEMENTATION_COMPLETE
CURRENT_BATCH=H0
CURRENT_TASK=T3.10 / HUMAN_GATE
```

`develop` là nhánh ổn định, chỉ để đối chiếu. **Mọi công việc Phase 2 trở đi
commit lên `phase2-plus`.** Không tạo nhánh riêng cho từng phase, không tạo
nhánh riêng cho từng máy.

---

## Cái gì đã xong

```text
Phase0=DONE
Phase1=DONE
Phase2A=DONE
Phase2B_IMPLEMENTATION=DONE
PHASE2B_SEMANTIC_VALIDATION=PASS
PHASE2B_FINAL_FUNCTIONAL_REVIEW=PASS
PHASE2B_RUNTIME_GO=true
PHASE2B_RUNTIME_GO_SHA=5090a74eddf46f80b7de601f13e314da4a6c22dd
PHASE2B_5_INTERFACE_LOCK=PASS
PHASE2B_5_INTERFACE_VERSION=search-v2-interface-lock-v1
PHASE2B_5_INTERFACE_SCHEMA_VERSION=1
PHASE3_PLUS_DETAILED_PLAN=COMPLETE
DURABLE_AUTHORITY_ARCHIVE=DONE
RECOVERY=881/881
MODEL_IDENTITY=21/21
CI_AT_PHASE2_PLUS_BASE=GREEN
CI_JOBS=5/5
LOCAL_FULL_TEST=1719 passed, 3 skipped, 407 subtests passed
```

- Semantic replay của Phase 2B đã `PASS` và đã qua independent review.
- Dữ liệu authority đã khoá được sao lưu bền ra ngoài `%TEMP%`; recovery đủ
  **881/881** file, model đủ **21/21**.
- CI xanh 5/5 job tại đúng commit làm base của `phase2-plus`.
- Kế hoạch chi tiết Phase 3+ đã xong và đã chia làn 32 GB / 24 GB.

```text
PHASE3_PLUS_PLAN_PATH=docs/Plans/Current/AIC_SearchV2_Phase3Plus_Detailed_Implementation_Plan_2026-08-28.md
```

## Chính sách hiệu năng — đã đổi

```text
ACCURACY_FIRST_POLICY=ACTIVE
OLD_LATENCY_HARD_GATE=RETIRED      # P95 <= 2812 ms
OLD_RSS_HARD_GATE=RETIRED          # RSS <= 4891 MiB
HUMAN_LATENCY_GOVERNANCE_REQUIRED=false
PERFORMANCE_REMEASUREMENT_REQUIRED_FOR_RUNTIME_GO=false
```

Chi tiết và lý do:
[`AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md`](AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md).
Đừng dựng trần số học mới thay thế.

---

## Trạng thái triển khai hiện tại

```text
PHASE3_IMPLEMENTATION_STARTED=true
PHASE3_AUTHORIZED=true
CURRENT_OWNER_MACHINE=32GB
CURRENT_BATCH=H0
CURRENT_TASK=T3.10 / HUMAN_GATE
T3_1_TO_T3_10_TECHNICAL_STATUS=COMPLETE
X6_STATUS=VALID
PHASE3_IMPLEMENTATION_STATUS=TECHNICALLY_COMPLETE
T3_10_STATUS=TECHNICALLY_COMPLETE_AWAITING_HUMAN_DECISION
PHASE3_PROMOTION_DECISION=PENDING_HUMAN_DECISION
PHASE3_STATUS=AWAITING_HUMAN_DECISION
HUMAN_DECISION_REQUIRED=true
HUMAN_DECISION_PRESENT=false
HANDOFF_24GB_RELEASED=false
H1_READY=false
```

`Phase 2B.5 Interface Lock` đã `PASS`: contract cross-phase được đóng băng ở
`backend/aic/search_v2/interfaces.py`, có 59 test C01–C18 trong
`tests/test_aic_search_v2_interfaces.py`.

Kế hoạch Phase 3+ đã `COMPLETE`: **54 task**, 33 thuộc máy 32 GB và 21 thuộc máy
24 GB, 6 checkpoint bàn giao. Phase 3 đã được cấp phép ngày 2026-08-28; `T3.1`
đến `T3.10` cùng X6 đã hoàn tất về mặt kỹ thuật. Calibration đã đo 25 live
retrieval bundle × 12 tổ hợp = 300 aggregation run; không có ground truth
per-query và chưa có quyết định promotion của người. Máy 24 GB vẫn chưa được
bàn giao.

Ba quyết định kiến trúc đáng nhớ nhất của kế hoạch:

```text
PHASE6_DECISION=ABSORBED_INTO_PHASE5
ASR_STATUS=DEFERRED_UNTIL_AUTHORITY
SYMBOLIC_SEQUENCE_VERIFIER=DEFERRED     # plan:symbolic = 0/25 query
```

Chi tiết:
[`AIC_SearchV2_Phase3Plus_Detailed_Implementation_Plan_2026-08-28.md`](AIC_SearchV2_Phase3Plus_Detailed_Implementation_Plan_2026-08-28.md)
· báo cáo lập kế hoạch:
[`docs/Reports/Phase2/Implement/AIC_SearchV2_Phase3Plus_Detailed_Planning_and_Lane_Division_2026-08-28.md`](../../Reports/Phase2/Implement/AIC_SearchV2_Phase3Plus_Detailed_Planning_and_Lane_Division_2026-08-28.md)

---

## Bước tiếp theo

```text
NEXT_ACTION=HUMAN_REVIEW_PHASE3_CALIBRATION_AND_PROMOTION
NEXT_TASK_TITLE=Human review Phase 3 calibration and promotion
NEXT_TASK_OWNER=HUMAN_DECISION_MAKER
NEXT_TASK_BATCH=H0_GATE
```

Implementation Phase 3 chỉ tiêu thụ `RetrievalBundleV1` đã validate, giữ
lineage, dùng RRF theo rank, phát bundle bounded và không thay production
ordering. X6 có 12 canonical record cho q12/q16/q17/q22. T3.8 đề xuất kỹ thuật
`max_videos=50` và S2 nhưng chưa áp dụng; default vẫn `max_videos=5` + S1.

Đặc tả: §9 của master plan. Trạng thái vận hành chi tiết nằm trong
[Draft PR #66](https://github.com/dat532006/v-mars/pull/66).

---

## Ai đang giữ quyền làm việc

```text
CURRENT_OWNER_MACHINE=32GB
PARALLEL_WRITERS_ALLOWED=false
HANDOFF_STATUS=WAITING_FOR_ASSIGNED_CHECKPOINT
HANDOFF_24GB_RELEASED=false
FIRST_HANDOFF_CHECKPOINT=H1
FIRST_24GB_TASK_ID=TVF.1
```

Máy 32 GB vẫn giữ quyền ghi/push `phase2-plus` tại gate cuối batch **H0**.
Máy 24 GB **chưa** được bàn giao. H1 chỉ có thể được xem xét sau quyết định
promotion rõ ràng của người, bound/fusion được chốt, X6 được phát lại nếu cần,
và full gate xanh; việc đầu tiên khi đó mới là `TVF.1`.

Lịch bàn giao đầy đủ (H1–H6): §22 của master plan. Quy trình:
[`docs/Handoff/24GB/README.md`](../../Handoff/24GB/README.md).

---

## Ràng buộc luôn đúng

- Không `git add .` / `git add -A` — chỉ stage đường dẫn cụ thể.
- Trước push: `ruff check`, `ruff format --check`, **và** chạy đủ bộ test AIC.
  `ruff` một mình không đủ — đã có tiền lệ ruff xanh trong khi authority test gãy.
- Không sửa hàng loạt (sed/rename) chạm vào file authority đã pin theo
  `sha256` + `byte_count` + Git blob. Kiểm trước bằng:
  `grep -rn "git_blob\|byte_count" backend/ tests/ --include=*.py`
- Không sửa module đóng băng của Phase 1/2A/2B (danh sách ở §25 master plan).
- Hai file `runs/d1/manifest.jsonl` và `runs/d1/queries.jsonl` cố tình dirty —
  không reset, không commit, không normalize.
