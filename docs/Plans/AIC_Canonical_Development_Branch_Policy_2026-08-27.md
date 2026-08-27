# AIC — Chính sách nhánh phát triển chuẩn (2026-08-27)

Tài liệu này chốt cách làm việc với Git cho dự án AIC kể từ 2026-08-27. Nó thay
thế lối làm cũ: mỗi phase một nhánh, mỗi fix một nhánh, mỗi review một nhánh, và
hàng chục worktree sống lâu.

## 1. Trạng thái chuẩn

```text
CANONICAL_DEVELOPMENT_BRANCH=develop
CANONICAL_LOCAL_WORKDIR=C:/Users/Admin/Code/AI Challenge
CANONICAL_REMOTE=origin
CANONICAL_REMOTE_URL=https://github.com/dat532006/v-mars.git
```

`develop` là **default branch** của repository trên GitHub (`git ls-remote --symref origin HEAD`
trả về `ref: refs/heads/develop`). Không dùng `main` làm nhánh phát triển — `main`
được giữ nguyên như hiện trạng và không nằm trong quy trình hằng ngày.

## 2. Các cờ chính sách

```text
ONE_PRIMARY_BRANCH_POLICY=true
LONG_LIVED_PHASE_BRANCHES=false
ONE_BRANCH_PER_TASK=false
TEMP_WORKTREE_ONLY_FOR_ISOLATION=true
TEMP_WORKTREE_MUST_START_FROM_CANONICAL_HEAD=true
TEMP_WORKTREE_CLEANUP_REQUIRED=true
```

## 3. Quy trình hằng ngày

Toàn bộ việc phát triển diễn ra trên `develop`, ngay tại `C:/Users/Admin/Code/AI Challenge`:

```bash
git switch develop
git pull --ff-only origin develop
```

sửa code → chạy test → commit → push:

```bash
git push origin develop
```

Không tạo nhánh cho từng phase, từng fix hay từng review nữa.

## 4. Khi nào được tạo worktree tạm

Chỉ ba trường hợp:

1. **Independent review** — cần một checkout sạch để review không bị nhiễu bởi
   working tree đang sửa dở.
2. **Forensic reproduction** — cần tái hiện chính xác một commit cũ.
3. **Destructive experiment isolation** — thí nghiệm có thể phá hỏng working tree.

Ràng buộc:

- Worktree tạm **phải** tạo từ canonical HEAD (`develop`) tại thời điểm tạo.
- Worktree tạm **phải** bị xóa sau khi xong, bằng `git worktree remove "<path>"`
  (không dùng `--force`).
- Không tạo nhánh remote cho worktree tạm. Kết quả cần giữ thì commit thẳng lên
  `develop`.

## 5. Điều cấm

- Không tạo nhánh remote mới cho công việc thường ngày.
- Không `push --force` lên `develop`.
- Không rewrite history (`rebase`, `filter-branch`, amend commit đã push).
- Không `git clean`, `git reset --hard`, `git stash` trên primary — primary chứa
  lượng lớn dữ liệu untracked của người dùng (đo được **9.210** entry sau lần
  migration 2026-08-27).
- Không tạo nhánh `archive/*` để bảo toàn worktree cũ. Nếu một detached HEAD cũ
  không nằm trong lịch sử canonical thì **giữ nguyên** và báo cho người vận hành
  quyết định.

## 6. Xử lý worktree cũ còn tồn

Sau đợt dọn 2026-08-27 còn **28** registered worktree. Chúng không bị xóa tự động
vì mỗi cái vướng ít nhất một trong các điều kiện: là primary, còn file dirty hoặc
untracked, chứa ignored file có thể là evidence, có junction/reparse point, hoặc
HEAD chưa nằm trong lịch sử canonical.

Điều kiện để một worktree được xóa (phải đúng **tất cả**):

- là registered Git worktree, không phải primary;
- `git status --porcelain --untracked-files=all` rỗng;
- không có ignored file (không chứa evidence ngoài Git);
- không có reparse point / junction;
- không có process đang giữ file;
- HEAD đã là ancestor của `develop`.

Xem chi tiết trong [`docs/Reports/AIC_Canonical_Main_Consolidation_2026-08-27.md`](../Reports/AIC_Canonical_Main_Consolidation_2026-08-27.md).

## 7. Vùng dữ liệu được bảo vệ

Các đường dẫn sau **không** được restore, xóa, di chuyển hay đổi tên trong bất kỳ
thao tác Git/dọn dẹp nào:

```text
C:/Users/Admin/AppData/Local/Temp/aic_p2b_latency_gov_20260827/recovery
C:/$Recycle.Bin/S-1-5-21-3939218747-1503474855-2622002996-1000/$RRPV694/aic_corpus_clip_backup
C:/Users/Admin/Code/AI Challenge/data/tmp_gap12
```

Ngoài ra giữ nguyên canonical harness, Phase 0B evidence, semantic evidence và
performance evidence.

`P0_STORAGE_SENSE_AUTHORITY_RISK=true` — Storage Sense đang bật trong khi một
nguồn evidence duy nhất vẫn nằm trong Recycle Bin. Không chạy Storage Sense,
không dọn Recycle Bin cho tới khi rủi ro này được xử lý.
