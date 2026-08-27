# NEXT TASK — máy 24 GB

```text
HANDOFF_STATUS=NOT_YET_RELEASED
NEXT_TASK=WAIT_FOR_PHASE2B_5_INTERFACE_LOCK
CURRENT_PHASE=PHASE_2B_5_INTERFACE_LOCK
PHASE2B_RUNTIME_GO=true
PHASE2B_5_AUTHORIZED=false
PHASE3_AUTHORIZED=false
```

## Hiện tại: chờ

Máy 24 GB **chưa có việc được cấp phép**. Không bắt đầu Phase 7, Phase 8A hay
Phase 8B. Không bắt đầu verifier framework.

Lý do: các việc đó phụ thuộc vào interface mà `Phase 2B.5 Interface Lock` sẽ
chốt. Bắt đầu trước khi interface được khoá là chắc chắn phải làm lại.

## Trình tự phải đi qua trước

```text
1. Phase 2B Final Functional Review (Accuracy-First)   <- PASS
2. Runtime GO                                          <- true tại 5090a74...
3. Phase 2B.5 Interface Lock                           <- chưa bắt đầu
4. Chia làn theo máy                                   <- mở khoá việc của 24 GB
```

Chỉ khi bước 3 xong, `NEXT_TASK` ở file này mới được đổi và
`HANDOFF_STATUS` mới chuyển sang `RELEASED`.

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
