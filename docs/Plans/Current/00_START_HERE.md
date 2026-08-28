# 00 — START HERE

Bạn là một agent/người vừa vào dự án AIC Search V2. Đọc file này trước.

```text
ACTIVE_BRANCH=phase2-plus
STABLE_BRANCH=develop
CURRENT_PHASE=PHASE_3_PROMOTED_H1_RELEASED
CURRENT_OWNER_MACHINE=24GB
CURRENT_BATCH=H1
CURRENT_TASK=TVF.1
T3_1_TO_T3_10_TECHNICAL_STATUS=COMPLETE
X6_STATUS=VALID
PHASE3_IMPLEMENTATION_STATUS=COMPLETE
PHASE2B_RUNTIME_GO=true
PHASE2B_5_INTERFACE_LOCK=PASS
PHASE2B_5_INTERFACE_VERSION=search-v2-interface-lock-v1
PHASE3_PLUS_DETAILED_PLAN=COMPLETE
PHASE3_AUTHORIZED=true
PHASE3_IMPLEMENTATION_STARTED=true
HANDOFF_24GB_RELEASED=true
PHASE3_PROMOTION_DECISION=APPROVED
PHASE3_STATUS=GO
HUMAN_DECISION_REQUIRED=true
HUMAN_DECISION_PRESENT=true
PHASE3_SELECTED_MAX_VIDEOS=50
PHASE3_SELECTED_FUSION=S2_normalized_soft_coverage
T3_10_STATUS=PASS
H1_READY=true
PHASE4_IMPLEMENTATION_STARTED=false
TVF_1_IMPLEMENTED=false
T4_1_IMPLEMENTED=false
PARALLEL_WRITERS_ALLOWED=false
DO_NOT_CREATE_PHASE_BRANCHES=true
DO_NOT_READ_ALL_HISTORICAL_REPORTS_FIRST=true
NEXT_ACTION=24GB_RECEIVE_H1_AND_IMPLEMENT_TVF1
```

## Đọc theo đúng thứ tự này

1. [`CURRENT_WORKING_STATE.md`](CURRENT_WORKING_STATE.md)
   — đang ở đâu, xong gì, làm gì tiếp, máy nào đang giữ quyền ghi.
2. [`AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md`](AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md)
   — contract cross-phase đã đóng băng. Nó quyết định dữ liệu đi qua mỗi ranh
   giới **nghĩa là gì**.
3. [`AIC_SearchV2_Phase3Plus_Detailed_Implementation_Plan_2026-08-28.md`](AIC_SearchV2_Phase3Plus_Detailed_Implementation_Plan_2026-08-28.md)
   — **implementation authority của Phase 3+**: 54 task, dependency, chia làn
   32 GB / 24 GB, thứ tự thực thi, 6 checkpoint bàn giao.
4. [Draft PR #66](https://github.com/dat532006/v-mars/pull/66)
   — bảng task/handoff sống của Phase 3+. Các file `docs/Handoff/` hiện có chỉ
   là reference cho checkpoint, không thay thế `CURRENT_TASK` trong PR.
5. **Khi cần**, không phải mặc định:
   [`AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md`](AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md)
   — độ chính xác ưu tiên hơn latency; trần 2812 ms và 4891 MiB đã **RETIRED**.
   Mở khi phải quyết định promotion.

Bốn file đầu là đủ để bắt đầu code task được giao. **Không** cần đọc report
Phase 0/1/2 lịch sử trước khi bắt đầu.

Contract máy đọc được nằm ở `backend/aic/search_v2/interfaces.py`; test ép nằm ở
`tests/test_aic_search_v2_interfaces.py`. Phase 3+ phải đọc `RetrievalBundleV1`
chứ không thò tay vào internal state của Phase 2B.

## Việc tiếp theo, một dòng

```text
24GB_RECEIVE_H1_AND_IMPLEMENT_TVF1   (24GB giữ quyền ghi, 32GB đã dừng)
```

Phase 3 đã `GO`. Người quyết định chọn `max_videos=50` + `S2
normalized_soft_coverage` ngày 2026-08-28; cấu hình **đã được áp dụng** vào
`backend/aic/search_v2/aggregation.py` và X6 đã phát lại. Máy 24 GB nhận branch
tại checkpoint H1 và làm `TVF.1` trước. **Phase 4 chưa bắt đầu** — `T4.1` chỉ mở
sau H2, tức sau khi `TVF.1…TVF.6 + T7.0` xanh. Quy trình nhận branch:
[`docs/Handoff/24GB/NEXT_TASK.md`](../../Handoff/24GB/NEXT_TASK.md).

## Đừng làm những việc sau

- **Đừng đọc hết** `docs/Reports/` trước khi bắt đầu. Đó là kho lịch sử ~120
  file. Chỉ mở khi cần truy một sự thật cụ thể — vào bằng
  [`docs/Reports/README.md`](../../Reports/README.md), nó là bảng tra "câu hỏi X
  → mở file Y".
- **Đừng tạo nhánh mới.** Không nhánh per-phase, không nhánh per-fix, không
  nhánh per-máy. Mọi việc Phase 2 trở đi nằm trên `phase2-plus`.
- **Đừng ghi khi không phải chủ nhánh.** `PARALLEL_WRITERS_ALLOWED=false` —
  kiểm `CURRENT_OWNER_MACHINE` trước khi commit.
- **Đừng merge `phase2-plus` vào `develop`** nếu không được người yêu cầu.
- **Đừng trích số đo** từ một report bất kỳ mà không kiểm lại ở chủ sở hữu của
  con số đó (README của `docs/Reports` chỉ rõ ai sở hữu cái gì).

## Ba cái bẫy đã cắn dự án này

1. **Overclaim.** Verdict mặc định khi review là `BLOCKED` cho tới khi có output
   runtime thật dán vào. Không tin commit message, không tin mô tả report.
2. **Bulk path rewrite.** Vài file trong `docs/Plans/` bị pin theo
   `sha256` + `byte_count` + **Git blob**. Sửa một ký tự là gãy hàng loạt test.
   Kiểm trước mọi lần sửa/rename hàng loạt:
   `grep -rn "git_blob\|byte_count" backend/ tests/ --include=*.py`
3. **`ruff` xanh nhưng test gãy.** Trước push phải chạy cả `ruff check`,
   `ruff format --check` **và** bộ test AIC đầy đủ:
   `PYTHONUTF8=1 pytest tests/test_aic_*.py tests/test_submission_path_guard.py -q`
   Thiếu `PYTHONUTF8=1` trên Windows sẽ có 2 test đỏ giả vì locale `cp1252`
   không đọc được query tiếng Việt — đó là môi trường, không phải code.

## Ghi nhớ khi commit

- Chỉ stage đường dẫn cụ thể. **Không** `git add .`, **không** `git add -A`.
- `runs/d1/manifest.jsonl` và `runs/d1/queries.jsonl` cố tình dirty — để yên.
- Không ghi attribution AI/model vào commit message, PR body hay tài liệu.
