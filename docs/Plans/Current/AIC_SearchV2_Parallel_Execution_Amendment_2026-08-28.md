# AIC Search V2 — Parallel Execution Amendment

**Ngày:** 2026-08-28

**Loại:** sửa đổi **chính sách thực thi Git**. Không phải sửa kiến trúc, không
phải sửa task DAG.

Đây là văn bản **bổ sung**. Nó không viết lại lịch sử trong master plan; nó
override đúng hai luật, đúng một workflow, và nêu rõ những gì **không** bị
override.

```text
HUMAN_DECISION=AUTHORIZE_BRANCH_ISOLATED_PARALLEL_EXECUTION
HUMAN_DECISION_DATE=2026-08-28
SCOPE=H1_VERIFIER_LANE + PHASE4_ONLY
CROSS_BRANCH_PARALLEL_EXECUTION_ALLOWED=true
SAME_BRANCH_PARALLEL_WRITERS_ALLOWED=false
PHASE2_PLUS_OWNER=24GB
PHASE2_PLUS_BATCH=H1
PARALLEL_T4_OWNER=32GB
TEMP_BRANCH=parallel/t4-32gb
PARALLEL_T4_WORKTREE=C:/Users/Admin/Code/AI Challenge-t4-parallel-32gb
PARALLEL_BRANCH_COUNT_ALLOWED=1
PARALLEL_BRANCH_DELETE_ALLOWED=false
DEVELOP_WRITES_ALLOWED=false
INTEGRATION_CHECKPOINT=H2
INTEGRATION_METHOD=EXACT_ORDERED_CHERRY_PICK_AFTER_H2
PARALLEL_T4_INTEGRATION_ALLOWED_BEFORE_H2=false
```

---

## 1. Vì sao sửa đổi này hợp lệ

Master plan **đã tự khẳng định** hai lane này song song về mặt logic. §5,
`LOGICAL_PARALLELISM vs GIT_EXECUTION_ORDER`:

```text
{T4.*, T5.*}        ⟂  {TVF.*, T7.0}
```

Lý do duy nhất plan không khai thác điều đó là câu ngay sau:

> **Nhưng** `PARALLEL_WRITERS_ALLOWED=false`. Hai máy dùng chung một nhánh
> `phase2-plus`, một máy ghi tại một thời điểm.

Ràng buộc đó là về **một nhánh dùng chung**, không phải về sự phụ thuộc giữa
các task. Cho mỗi lane một nhánh riêng thì lý do biến mất, còn tính chất song
song logic thì không đổi.

Audit DAG thực hiện trên chính spec task, không lấy từ mô tả:

```text
T4.1  DEPENDS_ON=T3.7                 (T3.7 DONE, Phase 3 GO)
T4.2..T4.9  chỉ phụ thuộc T4.*
TVF.1 DEPENDS_ON=X6                   (X6 VALID tại 3f5d317)
TVF.2..TVF.6  chỉ phụ thuộc TVF.*
T7.0  DEPENDS_ON=TVF.3

CROSS_EDGE_TVF_TO_T4=none
CROSS_EDGE_T4_TO_TVF=none
```

`T3.10 BLOCKS=T4.1` được chính plan ghi chú là **"chỉ về mặt quy trình"**, và
T3.10 đã `PASS`. Cả hai lane cùng xuất phát từ tổ tiên chung `T3.7`/`X6`, đều
đã hoàn tất tại `3f5d317`.

Kết luận: đây là sửa đổi **chính sách thực thi Git**, không phải sửa DAG.

---

## 2. Chính sách mới

| Luật | Trước | Sau |
|---|---|---|
| Hai writer trên **cùng** một nhánh | cấm | **vẫn cấm** |
| Hai lane trên **hai nhánh khác nhau** | cấm | **cho phép, đúng 1 nhánh tạm** |
| Nhánh tạm | cấm | **cho phép đúng `parallel/t4-32gb`** |
| Ghi `develop` | cấm | **vẫn cấm** |
| Tích hợp T4 vào `phase2-plus` trong H1 | — | **cấm, chỉ tại H2** |

`PARALLEL_BRANCH_COUNT_ALLOWED=1`. Đây **không** là giấy phép mở nhánh tuỳ ý.
Mọi nhánh song song khác vẫn cấm.

---

## 3. Phân chia quyền ghi

```text
24GB → phase2-plus        (batch H1: TVF.1…TVF.6 + T7.0)
32GB → parallel/t4-32gb   (T4.1…T4.9, kỹ thuật)
```

- 32 GB **không** push `phase2-plus`.
- 24 GB **không** push `parallel/t4-32gb`.
- Không máy nào push `develop`.

---

## 4. Audit file overlap

Bộ file được suy ra từ `FILES_EXPECTED_TO_MODIFY` / `NEW_FILES_PROPOSED` của
từng task trong master plan, không phải phỏng đoán.

### 24GB / H1 sở hữu

```text
backend/aic/search_v2/verifiers/__init__.py      (TVF.1, mới)
backend/aic/search_v2/verifiers/framework.py     (TVF.1 mới; TVF.2,3,4,6 sửa)
tests/test_aic_search_v2_verifiers.py            (TVF.1 mới; TVF.5 sửa)
backend/aic/detections.py                        (T7.0, mới)
tests/test_aic_detections.py                     (T7.0, mới)
scripts/aic_build_detections.py                  (T7.0, mới)
backend/aic/search_v2/__init__.py                (TVF.1, export)
```

### 32GB / Phase 4 sở hữu

```text
backend/aic/search_v2/temporal.py                (T4.1 mới; T4.2…T4.6 sửa)
tests/test_aic_search_v2_temporal.py             (T4.1 mới; T4.8 sửa)
scripts/aic_searchv2_calibrate.py                (T4.7)
docs/Reports/Phase4/**                           (T4.7, T4.9)
backend/aic/search_v2/aggregation.py             (chỉ phần Phase4 thật sự cần)
```

### FILE_OVERLAP tìm được

Hai giao điểm thật, không phải ba:

**O1 — `backend/aic/search_v2/__init__.py`.** `TVF.1` khai báo tường minh
`FILES_EXPECTED_TO_MODIFY — backend/aic/search_v2/__init__.py (export)`. Trong
khi đó `T4.1` khai `FILES_EXPECTED_TO_MODIFY — không`. Theo spec thì Phase 4
**không cần** file này; rủi ro chỉ phát sinh nếu 32 GB tự ý thêm re-export cho
`temporal.py`.

> Mitigation: **24 GB sở hữu `__init__.py` trong suốt H1.** 32 GB import module
> Phase 4 trực tiếp (`from backend.aic.search_v2.temporal import …`) trong cả
> code lẫn test, và **hoãn** mọi thay đổi re-export cấp package tới H2. Đây
> cũng đúng với tiền lệ Phase 3: `aggregation.py` chưa bao giờ được export ở
> `__init__.py` để giữ import purity/offline contract của Phase 2B.

**O2 — bề mặt governance dùng chung.**

```text
docs/Plans/Current/CURRENT_WORKING_STATE.md
docs/Plans/Current/00_START_HERE.md
docs/Handoff/**
Draft PR #66 body
```

`T4.9` được plan mô tả là *"cấu trúc y hệt T3.10"*, và `T3.10` đã sửa
`CURRENT_WORKING_STATE.md`. Nếu không phân quyền, hai lane sẽ ghi đè trạng
thái của nhau.

> Mitigation: **24 GB sở hữu toàn bộ khối này trong suốt H1.** 32 GB **hoãn**
> mọi cập nhật trạng thái/handoff, ghi kết quả Phase 4 vào
> `docs/Reports/Phase4/**` (file của riêng nó) và báo tiến độ bằng **comment**
> trên PR #66.

### Không overlap

`scripts/aic_searchv2_calibrate.py` chỉ bị `T4.7` chạm trong cửa sổ này —
không task TVF/T7.0 nào dùng nó. (`T5.7` cũng sửa file này nhưng thuộc Phase 5,
sau H2.) `aggregation.py` không bị lane TVF chạm.

### Ràng buộc riêng cho `aggregation.py`

File này vừa được promotion Phase 3 sửa. Thay đổi Phase 4 trên nó **không được**
đụng cấu hình đã chốt:

```text
DEFAULT_MAX_VIDEOS=50               giữ nguyên
DEFAULT_FUSION_STRATEGY=normalized_soft_coverage   giữ nguyên
```

Đổi hai giá trị này cần một quyết định promotion mới của người, không phải một
task Phase 4.

---

## 5. Điều phối PR không tranh chấp

`Draft PR #66` vẫn là **bề mặt điều phối duy nhất**. Nhưng trong cửa sổ song
song:

```text
PR_BODY_OWNER_DURING_H1=24GB
T4_PR_PROGRESS_MODE=COMMENTS_ONLY
```

32 GB **không** viết lại PR body khi H1 còn chạy. Nó chỉ post comment có cấu
trúc:

```text
[PARALLEL-T4]
TASK=T4.3
STATUS=DONE
BRANCH=parallel/t4-32gb
COMMIT=<sha>
TESTS=<kết quả thật>
```

Lý do là kỹ thuật, không phải hình thức: hai bên cùng `gh pr edit --body` sẽ
gây **lost update** — bên ghi sau xoá mất nội dung bên ghi trước mà không có
xung đột nào báo cho ai biết.

Không ghi attribution AI/model vào comment.

---

## 6. Thiết kế tích hợp

**Không tích hợp Phase 4 vào `phase2-plus` trong H1.** Checkpoint tích hợp là
**H2**.

Luồng bắt buộc:

```text
24GB:  TVF.1…TVF.6 + T7.0
       → full gate xanh
       → push phase2-plus
       → ghi H2_SHA chính xác vào PR #66
       → chuyển quyền phase2-plus cho 32GB
       → DỪNG

32GB:  T4.1…T4.9 trên parallel/t4-32gb
       → test
       → chỉ push parallel/t4-32gb
       → DỪNG trước tích hợp
```

Tại/sau H2, 32 GB nhận `phase2-plus` tại đúng `H2_SHA`. Tích hợp là **một thao
tác riêng, có kiểm soát**:

```text
INTEGRATION_METHOD=EXACT_ORDERED_CHERRY_PICK
```

Cherry-pick đúng thứ tự các commit T4 đã review từ `parallel/t4-32gb` lên
`phase2-plus@H2_SHA`.

**Cấm:** merge nhánh, rebase, squash bằng cách viết lại lịch sử.

Nếu **bất kỳ** cherry-pick nào xung đột: **DỪNG.** Không tự giải quyết. Cần
người/integration review.

---

## 7. Giữ lại nhánh tạm

Sau khi tích hợp, **không** tự động xoá:

```text
parallel/t4-32gb
C:/Users/Admin/Code/AI Challenge-t4-parallel-32gb
```

Giữ để audit tới khi có lệnh dọn dẹp rõ ràng của người.
`PARALLEL_BRANCH_DELETE_ALLOWED=false`.

---

## 8. Cổng người của Phase 4 vẫn nguyên

Cho phép song song **không** gỡ governance của Phase 4.

- `T4.7` vẫn là **đo + đề xuất**, không phải tự chỉnh tham số.
- `T4.9` vẫn là **promotion gate** của Phase 4.
- 32 GB **không được** ngụy tạo phê duyệt của người.

Lane song song được phép đạt tối đa:

```text
PHASE4_IMPLEMENTATION_STATUS=TECHNICALLY_COMPLETE
PHASE4_STATUS=AWAITING_HUMAN_DECISION
```

và **không được** tự promote.

---

## 9. Văn bản này override cái gì — và không override cái gì

**Override (chỉ cho workflow này, chỉ cho một nhánh này):**

- luật cấm thực thi Git song song;
- luật cấm nhánh tạm.

**KHÔNG override:**

```text
task DAG
Interface Lock V1
quyền sở hữu nhánh
mọi testing gate (ruff check, ruff format --check, full AIC suite, git diff --check)
Accuracy-First Runtime Policy
mọi cổng promotion của người
cấu hình Phase 3 đã chốt (max_videos=50, S2)
Phase 2A locked budget profile
runtime Phase 2B
cấm ghi develop
cấm attribution AI/model
```

`SAME_BRANCH_PARALLEL_WRITERS_ALLOWED=false` **vẫn đúng** và là ràng buộc mạnh
nhất trong tài liệu này.

---

## 10. Trạng thái khi ký

```text
PARALLEL_BASE_SHA=<phase2-plus HEAD chứa chính commit governance này>
PARALLEL_T4_STATUS=AUTHORIZED_NOT_STARTED
PHASE4_IMPLEMENTED=false
T4_IN_PHASE2_PLUS=false
TVF_1_IMPLEMENTED=false
CURRENT_H1_TASK=TVF.1
```

`PARALLEL_BASE_SHA` chính xác được ghi ở khối đầu Draft PR #66. Đó là SHA mà
**cả hai** lane cùng lấy làm gốc logic: 24 GB tiếp tục H1 từ đó, 32 GB tạo
`parallel/t4-32gb` từ đó.
