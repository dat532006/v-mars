# 00 — START HERE

Bạn là một agent/người vừa vào dự án AIC Search V2. Đọc file này trước.

```text
ACTIVE_BRANCH=phase2-plus
STABLE_BRANCH=develop
CURRENT_PHASE=PHASE_3_PLUS_DETAILED_PLANNING
PHASE2B_RUNTIME_GO=true
PHASE2B_5_INTERFACE_LOCK=PASS
PHASE2B_5_INTERFACE_VERSION=search-v2-interface-lock-v1
PHASE3_AUTHORIZED=false
DO_NOT_CREATE_PHASE_BRANCHES=true
DO_NOT_READ_ALL_HISTORICAL_REPORTS_FIRST=true
```

## Đọc theo đúng thứ tự này

1. [`CURRENT_WORKING_STATE.md`](CURRENT_WORKING_STATE.md)
   — đang ở đâu, xong gì, làm gì tiếp, máy nào đang giữ quyền ghi.
2. [`AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md`](AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md)
   — contract cross-phase đã đóng băng. **Bắt buộc đọc trước khi lập kế hoạch
   Phase 3+**: nó quyết định dữ liệu đi qua mỗi ranh giới nghĩa là gì.
3. [`docs/Plans/AIC_SearchV2_Implementation_Plan_REVIEWED_2026-08-24.md`](../AIC_SearchV2_Implementation_Plan_REVIEWED_2026-08-24.md)
   — master plan Search V2 hiện hành.
4. [`AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md`](AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md)
   — độ chính xác ưu tiên hơn latency; trần 2812 ms và 4891 MiB đã **RETIRED**.
5. **Chỉ khi đang ở máy 24 GB:** [`docs/Handoff/24GB/`](../../Handoff/24GB/README.md).

Bốn file đầu là đủ để bắt đầu lập kế hoạch Phase 3+.

Contract máy đọc được nằm ở `backend/aic/search_v2/interfaces.py`; test ép nằm ở
`tests/test_aic_search_v2_interfaces.py`. Phase 3+ phải đọc `RetrievalBundleV1`
chứ không thò tay vào internal state của Phase 2B.

## Đừng làm những việc sau

- **Đừng đọc hết** `docs/Reports/` trước khi bắt đầu. Đó là kho lịch sử ~120
  file. Chỉ mở khi cần truy một sự thật cụ thể — vào bằng
  [`docs/Reports/README.md`](../../Reports/README.md), nó là bảng tra "câu hỏi X
  → mở file Y".
- **Đừng tạo nhánh mới.** Không nhánh per-phase, không nhánh per-fix, không
  nhánh per-máy. Mọi việc Phase 2 trở đi nằm trên `phase2-plus`.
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
