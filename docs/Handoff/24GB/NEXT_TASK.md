# NEXT TASK — máy 24 GB

```text
HANDOFF_STATUS=WAITING_FOR_PHASE3_PLUS_DETAILED_PLAN
INTERFACE_LOCK_STATUS=PASS
INTERFACE_VERSION=search-v2-interface-lock-v1
ACTIVE_BRANCH=phase2-plus
NEXT_TASK=WAIT_FOR_EXPLICIT_24GB_TASK_ASSIGNMENT_FROM_PHASE3_PLUS_DETAILED_PLAN
CURRENT_PHASE=PHASE_3_PLUS_DETAILED_PLANNING
PHASE2B_RUNTIME_GO=true
PHASE3_AUTHORIZED=false
HANDOFF_24GB_RELEASED=false
```

## Hiện tại: chờ (nhưng đã đọc được interface)

Máy 24 GB **chưa có việc được cấp phép**. Không bắt đầu Phase 7, Phase 8A hay
Phase 8B. Không bắt đầu verifier framework.

Khác với trước: `Phase 2B.5 Interface Lock` đã `PASS`, nên máy 24 GB **được phép
đọc** contract để hiểu mình sẽ nhận gì:

- [`docs/Plans/Current/AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md`](../../Plans/Current/AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md)
- `backend/aic/search_v2/interfaces.py` — `VerifierRequestV1` và
  `VerifierResultV1` là hai interface của làn 24 GB.

**Đọc được ≠ được triển khai.** Quyền sở hữu implementation chưa chuyển giao.

## Trình tự phải đi qua trước

```text
1. Phase 2B Final Functional Review (Accuracy-First)   <- PASS
2. Runtime GO                                          <- true tại 5090a74...
3. Phase 2B.5 Interface Lock                           <- PASS
4. Phase 3+ detailed plan + chia làn theo máy          <- chưa bắt đầu
```

Chỉ khi bước 4 xong, `NEXT_TASK` ở file này mới được đổi và `HANDOFF_STATUS` mới
chuyển sang `RELEASED`.

## Việc dự kiến của máy 24 GB — CHƯA ĐƯỢC CẤP PHÉP

Ghi ở đây để máy 24 GB biết hướng, **không phải** để bắt đầu:

| Hạng mục | Nội dung |
|---|---|
| Verifier framework | khung kiểm chứng kết quả trên bounded evidence |
| Phase 7 | count / relation / negation / comparison / symbolic reasoning |
| Phase 8A | TRAKE (chuỗi sự kiện E1..En trong một video) |
| Phase 8B | QA (trả lời câu hỏi từ nội dung video) |

Cơ sở kiến trúc cho các hạng mục này:
[`docs/Reports/Phase0/Review/AIC_R2_R3_Research_Architecture_Report_v1.1_2026-08-24.md`](../../Reports/Phase0/Review/AIC_R2_R3_Research_Architecture_Report_v1.1_2026-08-24.md)
— đọc khi tới lượt, không cần đọc bây giờ.

## Khi được bàn giao thì làm gì

1. `git fetch origin`
2. `git switch phase2-plus`
3. `git pull --ff-only origin phase2-plus`
4. `git rev-parse HEAD` — so với `handoff_sha` trong
   [`handoff_manifest.json`](handoff_manifest.json)
5. Chỉ khi khớp: đọc lại file này (nó sẽ đã được cập nhật), rồi bắt đầu.

Nếu HEAD không khớp: **dừng và hỏi**. Không merge, không rebase, không force.
