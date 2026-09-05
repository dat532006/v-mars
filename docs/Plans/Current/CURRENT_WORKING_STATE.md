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
CURRENT_OWNER_MACHINE=24GB
CURRENT_PHASE=PHASE_3_PROMOTED_H1_RELEASED
CURRENT_BATCH=H1
CURRENT_TASK=TVF.1
```

`develop` là nhánh ổn định, chỉ để đối chiếu. **Mọi công việc Phase 2 trở đi
commit lên `phase2-plus`.** Không tạo nhánh riêng cho từng phase, không tạo
nhánh riêng cho từng máy — ngoại lệ duy nhất đang có hiệu lực là
`parallel/t4-32gb` cho lane Phase 4 của máy 32 GB
(`PARALLEL_BRANCH_COUNT_ALLOWED=1`), xem amendment ở mục dưới.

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
Phase3=GO
DURABLE_AUTHORITY_ARCHIVE=DONE
RECOVERY=881/881
MODEL_IDENTITY=21/21
CI_AT_PHASE2_PLUS_BASE=GREEN
CI_JOBS=5/5
LOCAL_FULL_TEST=1790 passed, 3 skipped, 408 subtests passed
LOCAL_FULL_TEST_EXIT_CODE=0
LOCAL_FULL_TEST_NOTE=sau promotion Phase 3; 1719/407 là mốc cũ tại Interface Lock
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
CURRENT_OWNER_MACHINE=24GB
CURRENT_BATCH=H1
CURRENT_TASK=TVF.1
T3_1_TO_T3_10_TECHNICAL_STATUS=COMPLETE
X6_STATUS=VALID
PHASE3_IMPLEMENTATION_STATUS=COMPLETE
T3_10_STATUS=PASS
PHASE3_PROMOTION_DECISION=APPROVED
PHASE3_STATUS=GO
HUMAN_DECISION_REQUIRED=true
HUMAN_DECISION_PRESENT=true
PHASE3_SELECTED_MAX_VIDEOS=50
PHASE3_SELECTED_FUSION=S2_normalized_soft_coverage
HANDOFF_24GB_RELEASED=true
H1_READY=true
PHASE4_IMPLEMENTATION_STARTED=false
NEXT_ACTION=24GB_RECEIVE_H1_AND_IMPLEMENT_TVF1
```

Từ 2026-08-28, thực thi song song cách ly theo nhánh được cấp phép:

```text
CROSS_BRANCH_PARALLEL_EXECUTION_ALLOWED=true
SAME_BRANCH_PARALLEL_WRITERS_ALLOWED=false
PHASE2_PLUS_OWNER=24GB
PHASE2_PLUS_BATCH=H1
PARALLEL_T4_OWNER=32GB
PARALLEL_T4_BRANCH=parallel/t4-32gb
PARALLEL_T4_STATUS=AUTHORIZED_NOT_STARTED
PARALLEL_T4_INTEGRATION_CHECKPOINT=H2
T4_IN_PHASE2_PLUS=false
DEVELOP_WRITES_ALLOWED=false
```

Luật đầy đủ, kèm audit DAG và bảng phân chia file:
[`AIC_SearchV2_Parallel_Execution_Amendment_2026-08-28.md`](AIC_SearchV2_Parallel_Execution_Amendment_2026-08-28.md).
Điểm cần nhớ: 32 GB **không** sửa `CURRENT_WORKING_STATE.md`, `00_START_HERE.md`,
`docs/Handoff/**`, `backend/aic/search_v2/__init__.py` hay PR body trong suốt
H1 — đó là bốn bề mặt dùng chung mà audit tìm ra, và 24 GB giữ chúng.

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
NEXT_ACTION=24GB_RECEIVE_H1_AND_IMPLEMENT_TVF1
NEXT_TASK_TITLE=Dựng VerifierRequestV1 từ LocalizationBundleV1
NEXT_TASK_OWNER=24GB
NEXT_TASK_BATCH=H1
```

Implementation Phase 3 chỉ tiêu thụ `RetrievalBundleV1` đã validate, giữ
lineage, dùng RRF theo rank, phát bundle bounded và không thay production
ordering. X6 có 12 canonical record cho q12/q16/q17/q22.

Người quyết định đã chốt đề xuất T3.8 ngày 2026-08-28 và cấu hình **đã áp
dụng**:

```text
PHASE3_SELECTED_MAX_VIDEOS=50
PHASE3_SELECTED_FUSION=S2_normalized_soft_coverage
CONFIG_SEAM=backend/aic/search_v2/aggregation.py (DEFAULT_MAX_VIDEOS, DEFAULT_FUSION_STRATEGY)
X6_REGENERATED=true
X6_SHA256=f76da431374682776bad5459c1288f8c75de6249fc794ec0b9280f14116e72a4
```

`DEFAULT_MAX_VIDEOS` là hằng số **của riêng Phase 3**. Trước đây Phase 3 thừa
kế `bounds.max_videos` từ `max_videos_for_refinement` của Phase 2A — nhưng con
số đó là ngân sách chấm điểm trong-video của Phase 5, không phải độ rộng phễu
của Phase 3. Locked profile Phase 2A **không bị sửa**.

Hệ quả downstream đã biết: master plan dẫn xuất Phase 4
`max_hypotheses = max_videos × beam_width` và Phase 5 target
`≤ max_videos × max_clues_per_video`. Với bound 50 thì hai con số đó **phải
được T4.7 / T5.x hiệu chỉnh riêng**, không được thừa kế ngầm.

Đặc tả: §9 của master plan. Trạng thái vận hành chi tiết nằm trong
[Draft PR #66](https://github.com/dat532006/v-mars/pull/66).

---

## Ai đang giữ quyền làm việc

```text
CURRENT_OWNER_MACHINE=24GB
SAME_BRANCH_PARALLEL_WRITERS_ALLOWED=false
CROSS_BRANCH_PARALLEL_EXECUTION_ALLOWED=true
HANDOFF_STATUS=H1_RELEASED
HANDOFF_24GB_RELEASED=true
COMPLETED_HANDOFF_CHECKPOINT=H1
FIRST_24GB_TASK_ID=TVF.1
H1_RECEIVER_BATCH=TVF.1,TVF.2,TVF.3,TVF.4,TVF.5,TVF.6,T7.0
NEXT_HANDOFF=H2
NEXT_OWNER_MACHINE=32GB
```

Checkpoint **H1 đã mở**: máy 24 GB hiện là chủ `phase2-plus`, máy 32 GB **đã
dừng ghi**. `LAST_HANDOFF_SHA` chính xác nằm ở khối đầu
[Draft PR #66](https://github.com/dat532006/v-mars/pull/66) — máy 24 GB phải
`git rev-parse HEAD` và đối chiếu đúng SHA đó trước khi code.

24 GB giữ branch cho **cả batch H1** (`TVF.1…TVF.6 + T7.0`), không trả lại sau
TVF.1. Branch chỉ quay về 32 GB tại **H2**, và chỉ khi đó `T4.1` mới mở.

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
