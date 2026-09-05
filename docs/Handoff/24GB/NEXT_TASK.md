# NEXT TASK — máy 24 GB

```text
HANDOFF_STATUS=H1_RELEASED
COMPLETED_HANDOFF_CHECKPOINT=H1
HANDOFF_24GB_RELEASED=true
CURRENT_OWNER_MACHINE=24GB
CURRENT_BATCH=H1
CURRENT_TASK=TVF.1
ACTIVE_BRANCH=phase2-plus
PARALLEL_WRITERS_ALLOWED=false
INTERFACE_LOCK_STATUS=PASS
INTERFACE_VERSION=search-v2-interface-lock-v1
PHASE3_PLUS_DETAILED_PLAN=COMPLETE
PHASE3_STATUS=GO
PHASE3_SELECTED_MAX_VIDEOS=50
PHASE3_SELECTED_FUSION=S2_normalized_soft_coverage
FIRST_24GB_TASK_ID=TVF.1
H1_RECEIVER_BATCH=TVF.1,TVF.2,TVF.3,TVF.4,TVF.5,TVF.6,T7.0
NEXT_HANDOFF=H2
NEXT_OWNER_MACHINE=32GB
FUTURE_OWNER_TASKS=TVF.1,TVF.2,TVF.3,TVF.4,TVF.5,TVF.6,T7.0,X1,T7.1,T7.2,T7.3,T7.4,T8A.1,T8A.2,T8A.3,T8A.4,T8B.1,T8B.2,T8B.3,T8B.4
DEFERRED_TASKS=T7.5
T4_1_IMPLEMENTED=false
TVF_1_IMPLEMENTED=false
```

## Hiện tại: tới lượt bạn

Batch **H0 đã xong** (`T3.1…T3.10 + X6`), Phase 3 đã `GO` sau quyết định của
người ngày 2026-08-28 (`max_videos=50`, fusion `S2 normalized_soft_coverage`).
Checkpoint **H1 đã mở**: máy 32 GB **đã dừng ghi**, máy 24 GB là chủ
`phase2-plus`.

`LAST_HANDOFF_SHA` chính xác nằm ở khối đầu
[Draft PR #66](https://github.com/dat532006/v-mars/pull/66). Đối chiếu SHA đó
trước khi viết dòng code đầu tiên.

Bạn giữ branch cho **cả batch H1**, không trả lại sau `TVF.1`. Branch chỉ quay
về 32 GB tại **H2**, sau khi `TVF.1…TVF.6 + T7.0` xanh. **Không implement
Phase 4** — `T4.1` là việc của 32 GB sau H2.

## Việc của bạn: 21 task

| Nhóm | Task | Batch |
|---|---|---|
| Verifier framework | `TVF.1` … `TVF.6` | H1 |
| Detection index (instance + box) | `T7.0` | H1 |
| Fan-out localization → VerifierRequest | `X1` | H3 |
| Verifier chuyên biệt | `T7.1` count · `T7.2` relation · `T7.3` negation · `T7.4` comparison | H3 |
| TRAKE | `T8A.1` … `T8A.4` | H5 |
| QA | `T8B.1` … `T8B.4` | H5 |

`T7.5` (symbolic_sequence) là **`DEFERRED`** — đo được `plan:symbolic = 0/25`
query current-year. Không implement.

Đặc tả đầy đủ: §13–§16 của master plan
[`docs/Plans/Current/AIC_SearchV2_Phase3Plus_Detailed_Implementation_Plan_2026-08-28.md`](../../Plans/Current/AIC_SearchV2_Phase3Plus_Detailed_Implementation_Plan_2026-08-28.md).
File này **không** chép lại đặc tả — master plan là authority duy nhất.

## Task đầu tiên khi được bàn giao

```text
FIRST_24GB_TASK_ID=TVF.1
TITLE=Dựng VerifierRequestV1 từ LocalizationBundleV1
REQUIRED_HANDOFF_CHECKPOINT=H1
```

**Bạn không phải chờ hết Phase 5.** `VerifierRequestV1`, `VerifierResultV1` và
`LocalizationBundleV1` đã đóng băng từ Phase 2B.5, nên làn 24 GB chỉ cần **hình
dạng**. Task `X6` của máy 32 GB phát fixture đó ở cuối batch H0:

`tests/fixtures/aic_search_v2_phase3plus_bundles_v1.jsonl`

Toàn bộ `TVF.1…TVF.6` và `T7.0` chạy được trên fixture này, không cần Phase 4/5
chạy thật.

## Hai điều nên biết trước

**1. Trigger verifier đã có sẵn, đừng xây lại.**
`backend/aic/search_v2/capability_intents.py` đã phát intent
`count`/`relation`/`negation`/`comparison`/`symbolic`/`qa`/`trake`. Ánh xạ sang
`VERIFIER_TYPES` gần như 1:1 (chỉ `symbolic → symbolic_sequence`). Không cần
tầng phát hiện mới.

**2. `ObjectIndex` không đủ để đếm hay đo quan hệ — nhưng dữ liệu gốc thì có.**
`backend/aic/objects.py` khử trùng lặp nhãn và bỏ hết score/box. Artifact gốc
`data/objects-aic25-b1/objects/<video>/<n:03d>.json` (873 video) có đủ 100
detection kèm `detection_scores` và `detection_boxes`. Đó là lý do `T7.0` tồn
tại — và lý do nó **tuyệt đối không được** ghi đè artifact của `ObjectIndex`.

## Trình tự phải đi qua trước

```text
1. Phase 2B Final Functional Review        <- PASS
2. Runtime GO tại 5090a74...               <- true
3. Phase 2B.5 Interface Lock               <- PASS
4. Phase 3+ detailed plan + chia làn       <- COMPLETE
5. Máy 32 GB hoàn tất batch H0             <- COMPLETE
6. Phase 3 promotion do người ký           <- APPROVED (50 / S2)
7. Checkpoint H1 → bàn giao                <- RELEASED
```

## Nhận branch: làm đúng các bước này

```bash
git fetch origin
```

```bash
git switch phase2-plus
```

```bash
git pull --ff-only origin phase2-plus
```

```bash
git rev-parse HEAD
```

So với `handoff_sha` trong [`handoff_manifest.json`](handoff_manifest.json).
**Chỉ khi khớp** mới bắt đầu. Lệch → **dừng và hỏi**. Không merge, không rebase,
không force.

Smoke check của H1:

```bash
PYTHONUTF8=1 pytest tests/test_aic_search_v2_interfaces.py -q
```

```bash
PYTHONUTF8=1 python -c "import json; [json.loads(l) for l in open('tests/fixtures/aic_search_v2_phase3plus_bundles_v1.jsonl', encoding='utf-8')]"
```

## Đọc gì khi tới lượt

1. [`docs/Plans/Current/CURRENT_WORKING_STATE.md`](../../Plans/Current/CURRENT_WORKING_STATE.md)
2. [`docs/Plans/Current/AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md`](../../Plans/Current/AIC_SearchV2_Phase2B5_Interface_Lock_V1_2026-08-28.md)
   — §13 (`VerifierRequestV1`), §14 (`VerifierResultV1`), §19 (biến đổi bị cấm)
3. Master plan §13–§16
4. File này

Nền kiến trúc cho verifier:
[`docs/Reports/Phase0/Review/AIC_R2_R3_Research_Architecture_Report_v1.1_2026-08-24.md`](../../Reports/Phase0/Review/AIC_R2_R3_Research_Architecture_Report_v1.1_2026-08-24.md)
— đọc §6 và §10 khi tới lượt, không cần đọc bây giờ.

## Cổng bắt buộc trước mỗi lần push

```bash
ruff check backend/ scripts/ pipelines/ tests/
```

```bash
ruff format --check backend/ scripts/ pipelines/ tests/
```

```bash
PYTHONUTF8=1 pytest tests/test_aic_*.py tests/test_submission_path_guard.py -q
```

Baseline tại `START_HEAD` của kế hoạch: **1719 passed, 3 skipped, 407 subtests
passed, exit 0**. Sau batch H0 con số sẽ cao hơn — lấy con số trong
`handoff_manifest.json` lúc bàn giao làm chuẩn.

## Ràng buộc luôn đúng

- **Không** `git add .` / `git add -A`.
- `runs/d1/manifest.jsonl` và `runs/d1/queries.jsonl` cố tình dirty — để yên.
- Không sửa/rename hàng loạt chạm file authority bị pin (`sha256` +
  `byte_count` + Git blob). Kiểm trước:
  `grep -rn "git_blob\|byte_count" backend/ tests/ --include=*.py`
- Không sửa module đóng băng (danh sách ở §25 master plan). Riêng làn này:
  **không** sửa `trake.py`, `objects.py`, `interfaces.py`.
- Không tạo nhánh mới; không merge vào `develop`; không force push.
- Không ghi attribution AI/model ở bất cứ đâu.

## Khi nào trả nhánh

Sau `TVF.6` và `T7.0` (hết batch H1): commit → push → ghi `handoff_sha` mới →
đổi `current_owner_machine` về `32GB` → **ngừng ghi**. Chi tiết H2: §22 master plan.
