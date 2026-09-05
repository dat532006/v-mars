# NEXT TASK — máy 32 GB

```text
CURRENT_OWNER_MACHINE=32GB
ACTIVE_BRANCH=phase2-plus
STABLE_BRANCH=develop
PARALLEL_WRITERS_ALLOWED=false
NEXT_TASK_ID=T3.1
NEXT_TASK_TITLE=Nối build_retrieval_bundle_v1 vào seam sidecar
HANDOFF_BATCH=H0
REQUIRED_BASE_SHA=8f161025d9f126118262e992a058e2d2fca90e7d
PHASE3_IMPLEMENTATION_STARTED=false
```

`REQUIRED_BASE_SHA` là commit chứa master plan. Bắt đầu T3.1 tại commit đó hoặc
sau nó — không lùi về trước.

Máy 32 GB **đang giữ quyền ghi** `phase2-plus`. Bắt đầu được ngay.

---

## 1. Việc tiếp theo

**`T3.1`** — đặc tả đầy đủ nằm ở §9 của master plan:

[`docs/Plans/Current/AIC_SearchV2_Phase3Plus_Detailed_Implementation_Plan_2026-08-28.md`](../../Plans/Current/AIC_SearchV2_Phase3Plus_Detailed_Implementation_Plan_2026-08-28.md)

File này **cố ý không** chép lại đặc tả. Master plan là authority duy nhất; hai
bản mô tả sẽ trôi khỏi nhau.

Tóm tắt một câu để biết mình sắp làm gì: `search_v2_sidecar()` hiện trả
`.to_record()` và vứt object `SearchV2RuntimeResult` đi, nên **không tồn tại**
một `RetrievalBundleV1` thật ở đâu ngoài test. T3.1 tách "tạo record" khỏi "tạo
bundle" từ **cùng một lần chạy retrieval**, và giữ dict trả về không đổi một byte.

Sau T3.1, đi tiếp theo đúng bảng thứ tự thực thi (§23 của master plan):
`T3.2 → T3.3 → T3.4 → T3.5 → T3.6 → T3.7 → T3.9 → X6 → T3.8 → T3.10`, rồi bàn
giao tại **H1**.

## 2. Đọc gì trước khi gõ phím

Đúng bốn file, không đọc hết report lịch sử:

1. [`docs/Plans/Current/CURRENT_WORKING_STATE.md`](../../Plans/Current/CURRENT_WORKING_STATE.md)
2. [`docs/Plans/Current/AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md`](../../Plans/Current/AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md)
   — đặc biệt §6 (frame identity), §9 (`RetrievalBundleV1`), §19 (12 phép biến
   đổi bị cấm), §20 (10 yêu cầu cho Phase 3+)
3. Master plan §1–§9 (bối cảnh + đặc tả T3.1)
4. File này

Chỉ mở [`AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md`](../../Plans/Current/AIC_SearchV2_Accuracy_First_Runtime_Policy_2026-08-27.md)
khi cần quyết định promotion.

## 3. Điều kiện tiên quyết

```bash
git rev-parse --abbrev-ref HEAD
```

Phải là `phase2-plus`. Nếu không:

```bash
git switch phase2-plus
```

```bash
git pull --ff-only origin phase2-plus
```

Trạng thái phải đúng:

```text
PHASE2B_RUNTIME_GO=true
PHASE2B_5_INTERFACE_LOCK=PASS
INTERFACE_VERSION=search-v2-interface-lock-v1
CURRENT_OWNER_MACHINE=32GB      <- nếu là 24GB thì DỪNG, không được ghi
```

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

Baseline đã biết: **1719 passed, 3 skipped, 407 subtests passed, exit 0**. Số
test tăng phải giải thích được (thường do thêm test mới).

`PYTHONUTF8=1` là **bắt buộc** trên Windows — thiếu nó, locale `cp1252` làm
`tests/test_aic_ocr_gate_labels.py` đỏ giả. Trong PowerShell: `$env:PYTHONUTF8="1"`.

`ruff` một mình **không đủ**: đã có tiền lệ ruff xanh trong khi authority test
gãy 44 case.

Với riêng T3.1, chạy thêm trước khi coi là xong:

```bash
PYTHONUTF8=1 pytest tests/test_aic_service_api.py tests/test_aic_search_v2_interfaces.py tests/test_aic_search_v2_runtime.py -q
```

## 5. Ràng buộc luôn đúng

- **Không** `git add .` / `git add -A` — stage đường dẫn cụ thể.
- `runs/d1/manifest.jsonl` và `runs/d1/queries.jsonl` cố tình dirty — để yên.
- Không sửa/rename hàng loạt chạm file authority bị pin theo `sha256` +
  `byte_count` + Git blob. Kiểm trước:
  `grep -rn "git_blob\|byte_count" backend/ tests/ --include=*.py`
- Không sửa module đóng băng: `runtime.py`, `execution_budget.py`,
  `query_plan.py`, `english_authority.py`, `semantic_structurer.py`,
  `capability_intents.py`, `interfaces.py`, `frame_identity.py`, `trake.py`,
  `fusion.py`, `objects.py`, `submission.py`.
- Không tạo nhánh mới; không merge vào `develop`; không force push.
- Không ghi attribution AI/model vào commit, PR hay tài liệu.

## 6. Khi nào bàn giao

Sau khi **T3.10 và X6** xong và gate xanh, đó là checkpoint **H1**:

1. commit;
2. `git push origin phase2-plus`;
3. ghi exact HEAD SHA vào [`docs/Handoff/24GB/handoff_manifest.json`](../24GB/handoff_manifest.json)
   ở trường `handoff_sha`, đổi `handoff_status` thành `RELEASED_TO_24GB`,
   `current_owner_machine` thành `24GB`;
4. cập nhật [`docs/Handoff/24GB/NEXT_TASK.md`](../24GB/NEXT_TASK.md);
5. cập nhật `CURRENT_OWNER_MACHINE` trong file này và trong
   [`CURRENT_WORKING_STATE.md`](../../Plans/Current/CURRENT_WORKING_STATE.md);
6. **ngừng ghi** `phase2-plus`.

Chi tiết đầy đủ của H1 (và H2–H6): §22 của master plan.

**Không bàn giao giữa chừng một task.**
