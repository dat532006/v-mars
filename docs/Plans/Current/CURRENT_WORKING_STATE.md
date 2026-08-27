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
CURRENT_PHASE=PHASE_3_PLUS_DETAILED_PLANNING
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
DURABLE_AUTHORITY_ARCHIVE=DONE
RECOVERY=881/881
MODEL_IDENTITY=21/21
CI_AT_PHASE2_PLUS_BASE=GREEN
CI_JOBS=5/5
LOCAL_FULL_TEST_BASE=1660 passed, 3 skipped
```

- Semantic replay của Phase 2B đã `PASS` và đã qua independent review.
- Dữ liệu authority đã khoá được sao lưu bền ra ngoài `%TEMP%`; recovery đủ
  **881/881** file, model đủ **21/21**.
- CI xanh 5/5 job tại đúng commit làm base của `phase2-plus`.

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

## Cái gì chưa xong

```text
PHASE3=NOT_STARTED
PHASE3_AUTHORIZED=false
HANDOFF_24GB_RELEASED=false
```

Final Functional Review tại exact runtime/code SHA `5090a74...` đã independently
`PASS`; Phase 2B có Runtime GO theo policy Accuracy-First.

`Phase 2B.5 Interface Lock` đã `PASS`: contract cross-phase được đóng băng ở
`backend/aic/search_v2/interfaces.py`, có 59 test C01–C18 trong
`tests/test_aic_search_v2_interfaces.py`. Thay đổi là additive và
behavior-neutral — không file production nào của Phase 2A/2B bị sửa. Kết quả này
**không** tự cấp phép bắt đầu Phase 3.

Chi tiết:
[`AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md`](AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md).

---

## Bước tiếp theo

```text
NEXT_ACTION=FULL_PHASE3_PLUS_DETAILED_IMPLEMENTATION_PLAN_AND_32GB_24GB_TASK_DIVISION
```

Interface đã khoá, nên bước kế tiếp là **kế hoạch chi tiết Phase 3+ kèm chia làn
32 GB / 24 GB**: quyết tasks, dependency, máy sở hữu, thứ tự thực thi và các
checkpoint bàn giao. Không bắt đầu implement Phase 3 trước khi có kế hoạch đó.

---

## Ai đang giữ quyền làm việc

```text
CURRENT_OWNER_MACHINE=32GB
PARALLEL_WRITERS_ALLOWED=false
HANDOFF_STATUS=WAITING_FOR_PHASE3_PLUS_DETAILED_PLAN
HANDOFF_24GB_RELEASED=false
```

Máy 32 GB đang giữ quyền ghi/push `phase2-plus`. Máy 24 GB **chưa** được bàn
giao. Quy trình bàn giao và việc tương lai của máy 24 GB:
[`docs/Handoff/24GB/README.md`](../../Handoff/24GB/README.md).

---

## Ràng buộc luôn đúng

- Không `git add .` / `git add -A` — chỉ stage đường dẫn cụ thể.
- Trước push: `ruff check`, `ruff format --check`, **và** chạy đủ bộ test AIC.
  `ruff` một mình không đủ — đã có tiền lệ ruff xanh trong khi authority test gãy.
- Không sửa hàng loạt (sed/rename) chạm vào file authority đã pin theo
  `sha256` + `byte_count` + Git blob. Kiểm trước bằng:
  `grep -rn "git_blob\|byte_count" backend/ tests/ --include=*.py`
- Hai file `runs/d1/manifest.jsonl` và `runs/d1/queries.jsonl` cố tình dirty —
  không reset, không commit, không normalize.
