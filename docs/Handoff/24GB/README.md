# Handoff — máy 24 GB

**Cập nhật:** 2026-08-28

```text
HANDOFF_STATUS=WAITING_FOR_PHASE3_PLUS_DETAILED_PLAN
HANDOFF_24GB_RELEASED=false
CURRENT_OWNER_MACHINE=32GB
SHARED_DEVELOPMENT_BRANCH=phase2-plus
STABLE_BRANCH=develop
PARALLEL_WRITERS_ALLOWED=false
CURRENT_PHASE=PHASE_3_PLUS_DETAILED_PLANNING
PHASE2B_RUNTIME_GO=true
INTERFACE_LOCK_STATUS=PASS
INTERFACE_VERSION=search-v2-interface-lock-v1
PHASE3_AUTHORIZED=false
```

**Chưa bàn giao.** Máy 32 GB đang giữ quyền ghi. Máy 24 GB đọc file này để biết
mình sẽ nhận gì và nhận thế nào, **chưa** bắt đầu code.

---

## 1. Một nhánh chung, một người ghi tại một thời điểm

Hai máy dùng **chung** nhánh `phase2-plus`. Không tách nhánh theo máy.

`PARALLEL_WRITERS_ALLOWED=false` nghĩa là: **chỉ một máy được ghi/push
`phase2-plus` tại một thời điểm.** Hai máy push song song sẽ tạo lịch sử phân
nhánh mà quy trình này không xử lý.

## 2. Quy trình bàn giao

**Máy đang giữ quyền — trước khi giao:**

1. làm xong đơn vị công việc hiện tại (không giao giữa chừng);
2. chạy đủ test bắt buộc (§4);
3. commit;
4. push `phase2-plus`;
5. ghi lại **exact HEAD SHA** vào `handoff_manifest.json`;
6. **ngừng ghi**.

**Máy nhận:**

```bash
git fetch origin
git switch phase2-plus
git pull --ff-only origin phase2-plus
git rev-parse HEAD    # phải bằng đúng HANDOFF_SHA
```

Chỉ khi `HEAD == HANDOFF_SHA` mới bắt đầu `NEXT_TASK`. Nếu lệch — **dừng lại và
hỏi**, đừng tự merge/rebase.

## 3. Việc tiếp theo

Xem [`NEXT_TASK.md`](NEXT_TASK.md).

Final Functional Review đã `PASS`, Phase 2B có Runtime GO, và Phase 2B.5
Interface Lock đã `PASS`. Hiện tại:

```text
NEXT_TASK=WAIT_FOR_EXPLICIT_24GB_TASK_ASSIGNMENT_FROM_PHASE3_PLUS_DETAILED_PLAN
```

Interface lock đã có thể **đọc** (xem `NEXT_TASK.md`), nhưng quyền triển khai
chưa chuyển giao.

## 4. Cổng bắt buộc trước mỗi lần push

```bash
ruff check backend/ scripts/ pipelines/ tests/
```

```bash
ruff format --check backend/ scripts/ pipelines/ tests/
```

```bash
PYTHONUTF8=1 pytest tests/test_aic_*.py tests/test_submission_path_guard.py -q
```

**`PYTHONUTF8=1` là bắt buộc trên Windows.** Thiếu nó, Python lấy locale
`cp1252` và `tests/test_aic_ocr_gate_labels.py` vỡ với `UnicodeDecodeError` khi
đọc query tiếng Việt — 2 test đỏ không phải vì code sai. Trong PowerShell:
`$env:PYTHONUTF8="1"`.

Baseline đã biết tại base của `phase2-plus`: **1660 passed, 3 skipped**. Nếu số
test đổi, phải giải thích được vì sao (thường là do thêm test mới).

`ruff` một mình **không đủ**: đã có tiền lệ ruff xanh trong khi authority test
gãy 44 case.

## 5. Ràng buộc luôn đúng

- **Không** `git add .` / `git add -A` — stage đường dẫn cụ thể.
- `runs/d1/manifest.jsonl` và `runs/d1/queries.jsonl` cố tình dirty — để yên.
- Không sửa/rename hàng loạt chạm vào file authority đã pin theo
  `sha256` + `byte_count` + Git blob trong `backend/aic/search_v2/english_authority.py`.
  Kiểm trước: `grep -rn "git_blob\|byte_count" backend/ tests/ --include=*.py`
- Không ghi attribution AI/model vào commit message hay tài liệu.
- Không merge `phase2-plus` vào `develop` nếu không được người yêu cầu.

## 6. Đọc gì trước khi bắt đầu

Đúng bốn file, không đọc hết report lịch sử:

1. [`docs/Plans/Current/00_START_HERE.md`](../../Plans/Current/00_START_HERE.md)
2. [`docs/Plans/Current/CURRENT_WORKING_STATE.md`](../../Plans/Current/CURRENT_WORKING_STATE.md)
3. [`docs/Plans/Current/AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md`](../../Plans/Current/AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md)
4. [`NEXT_TASK.md`](NEXT_TASK.md)
