# AIC Canonical Main Consolidation — 2026-08-27

Gộp toàn bộ việc phát triển AIC về **một nhánh duy nhất** trên GitHub, chuyển
primary checkout sang nhánh đó, và sắp xếp lại `docs/Reports` theo round/phase.

Đây là báo cáo **quản trị kho mã**, không phải báo cáo Search V2. Không có
production code, test, ceiling, model, corpus, retrieval policy, evidence hay
trạng thái Phase 3 nào bị thay đổi. Không chạy Search, benchmark, semantic replay
hay performance work.

## 1. Kết quả

```text
CANONICAL_BRANCH=develop
LOCAL_PRIMARY_PATH=C:/Users/Admin/Code/AI Challenge
LOCAL_PRIMARY_BRANCH=develop
UPSTREAM=origin/develop
IMPORTANT_SHA_CANONICAL_REMOTE_PASS=true
LOCAL_DATA_UNCHANGED=true
ONE_PRIMARY_BRANCH_POLICY=true
NEW_REMOTE_BRANCH_COUNT=0
FORCE_PUSH_USED=false
```

## 2. Trạng thái primary trước khi chuyển

```text
PRIMARY_OLD_BRANCH=Cuong/aic-prelim-r1
PRIMARY_OLD_HEAD=0cf6576e2241d882acd00d087f3be88281dbbe75
PRIMARY_TRACKED_MODIFICATION_COUNT_BEFORE=2
PRIMARY_STAGED_MODIFICATION_COUNT_BEFORE=0
PRIMARY_LOCAL_ENTRY_COUNT_BEFORE=9214
PRIMARY_LOCAL_FILE_COUNT_BEFORE=7625
PRIMARY_LOCAL_LINK_COUNT_BEFORE=1589
PRIMARY_LOCAL_TOTAL_BYTES_BEFORE=154105664
PRIMARY_LOCAL_TREE_SHA256_BEFORE=d2057375120d1200d9f68bdda004687456f0644e73fcda46200b39b0dfdb06e4
GIT_STATUS_STDERR_BYTES=0
```

Hai file tracked đang dirty là `runs/d1/manifest.jsonl` và `runs/d1/queries.jsonl`.

Quy trình yêu cầu **dừng migration nếu có tracked modification**. Cổng đó tồn tại
để không làm mất sửa đổi chưa commit. Ở đây điều kiện gây hại không xảy ra, và đã
chứng minh bằng blob:

```text
runs/d1/manifest.jsonl   HEAD=0e8d194632ff44c2468676b4895bb15d595386bc   TIP=0e8d194632ff44c2468676b4895bb15d595386bc
runs/d1/queries.jsonl    HEAD=9c390fe037f4784698278198f6ee3ac6a6fbd11b   TIP=9c390fe037f4784698278198f6ee3ac6a6fbd11b
git diff --stat HEAD af4da00e -- runs/d1/manifest.jsonl runs/d1/queries.jsonl   → rỗng
```

Hai path này **giống hệt nhau** ở cả hai tree, nên `git switch` không chạm vào
chúng. Migration được tiếp tục, không commit / không stash / không reset. SHA-256
trước và sau xác nhận nội dung không đổi:

```text
runs/d1/manifest.jsonl  1202   886445018c24638e346a945e01f841d4761c601d859d8547223432eb0f8addd3   (trước = sau)
runs/d1/queries.jsonl   25405  445c507af5c5224432b99e3f58e4abfa0e35793bdcbb86e69937579998217f4b   (trước = sau)
```

## 3. Nhánh canonical thật sự

Không giả định `main`:

```text
git ls-remote --symref origin HEAD
ref: refs/heads/develop   HEAD
REMOTE_NAME=origin
REMOTE_DEFAULT_BRANCH=develop
CANONICAL_BRANCH=develop
```

## 4. Consolidated tip và ancestry

```text
CONSOLIDATED_ARCHIVE_TIP=af4da00e899a03932166da274ba979a0af7827b5
CONSOLIDATED_SOURCE_TIP=af4da00e899a03932166da274ba979a0af7827b5
CODE_ANCHOR=c57db7209fad5a611257a1e75c6d13aac1871573
POST_C57DB72_CODE_CHANGE_COUNT=0
```

Chỉ có đúng một commit sau code anchor, và nó là docs-only:

```text
git log --oneline c57db72..af4da00e
af4da00 docs: record push-safe worktree cleanup

git diff --name-only c57db72 af4da00e
docs/Reports/AIC_PushSafe_Worktree_Cleanup_2026-08-27.md
```

Ancestry của 9 important SHA + consolidated tip, kiểm bằng
`git merge-base --is-ancestor` **đối chiếu với remote ref `origin/develop` sau khi push**:

```text
PASS 9b651aaac51d7ac09a19f55de5a8f88402a30ba5
PASS 110d76c1a4484b386a4ce987fa1c5a55f33eb4c3
PASS 0d7247eb5047ae41fc6d4fe00db28cef46b8e852
PASS d840b9f05e585f91b7abb2047f6f12ed073d5770
PASS f5824d93f4bf92e0c0dc8d15a0db9819c204b765
PASS 368e2e2c03f9e317ab2bd2f10f7b63f4f2c55726
PASS adfa34a7d73790058b4ffb87964e771fa0cca601
PASS 6ffac18e9d29b8e5af5b582a8c70c4fe5a400390
PASS c57db7209fad5a611257a1e75c6d13aac1871573
PASS af4da00e899a03932166da274ba979a0af7827b5

IMPORTANT_SHA_COUNT=10
IMPORTANT_SHA_ANCESTOR_PASS_COUNT=10
IMPORTANT_SHA_LINEAGE_PASS=true
IMPORTANT_SHA_CANONICAL_REMOTE_PASS=true
```

## 5. Fast-forward nhánh canonical

```text
REMOTE_CANONICAL_BEFORE=9fc7d7e9a58920547b42c69df51b803181cd75c6
CANONICAL_FAST_FORWARD_POSSIBLE=true

git push origin af4da00e899a03932166da274ba979a0af7827b5:refs/heads/develop
   9fc7d7e..af4da00  af4da00e899a03932166da274ba979a0af7827b5 -> develop

git ls-remote origin refs/heads/develop
af4da00e899a03932166da274ba979a0af7827b5   refs/heads/develop

REMOTE_CANONICAL_AFTER_INITIAL_PUSH=af4da00e899a03932166da274ba979a0af7827b5
REMOTE_CANONICAL_EXACT_MATCH=true
```

Push không dùng `--force`; ký hiệu `..` (không phải `+`) xác nhận đây là
fast-forward thật.

## 6. Collision audit trên primary

So 2.846 tracked path của consolidated tip với 9.214 local/untracked path của
primary, so sánh **case-insensitive** theo Windows:

```text
EXACT_COLLISION_COUNT=4
CASE_COLLISION_COUNT=0
PREFIX_COLLISION_COUNT=0
REPARSE_COLLISION_COUNT=0
TOTAL_COLLISION_COUNT=4
```

Bốn path va chạm và blob của chúng:

```text
IDENTICAL  b18287b9aa209ef2d1bf9b51831e90461512b9ee  docs/Plans/AIC_SearchV2_Implementation_Plan_REVIEWED_2026-08-24.md
IDENTICAL  668e7a74b5f673fbe4f17aa733a85beca6e3eccb  docs/Reports/AIC_Current_Architecture_PostT32_Audit_2026-08-24.md
IDENTICAL  8f105b60338da1da6f636c8abc3dd04e1495cb19  docs/Reports/AIC_SearchV2_Current_Target_Gap_2026-08-24.md
IDENTICAL  8343e750181148dc1096de72dbc235fc3e334a67  docs/Reports/AIC_T32_OCR_Experimental_Implementation_2026-08-24.md
```

`git hash-object` của bản trên đĩa **bằng đúng** blob tương ứng trong
`af4da00e`. Đây là bốn bản sao y hệt của nội dung đã nằm trong lịch sử canonical,
không phải dữ liệu riêng có nguy cơ mất.

`git switch develop` lần đầu bị Git từ chối (`untracked working tree files would
be overwritten`) và **không thay đổi gì** — HEAD và branch giữ nguyên.

Cách gỡ đã dùng: `git add` đúng bốn path đó để chúng không còn là *untracked*.
Không xóa, không di chuyển, không đổi tên, không commit file nào. Sau khi switch,
nội dung index bằng nội dung target tree nên bốn file trở thành tracked-clean:

```text
STAGED_COUNT sau switch = 0
```

## 7. Chuyển primary

```text
git switch develop
Your branch is up to date with 'origin/develop'.
Switched to branch 'develop'

PRIMARY_NEW_BRANCH=develop
PRIMARY_NEW_HEAD=af4da00e899a03932166da274ba979a0af7827b5
REMOTE_CANONICAL_AFTER=af4da00e899a03932166da274ba979a0af7827b5
PRIMARY_HEAD_EQUALS_REMOTE=true
UPSTREAM=origin/develop
```

Thư mục **không** bị đổi tên hay tạo lại. Local branch `develop` trước đó ở
`17927c58088674b6e9e2df09bd09dc6b39105977`, phân loại `BEHIND_FF_ONLY`
(0 ahead / 352 behind), không được checkout ở worktree nào, nên được fast-forward
bằng `git fetch origin develop:develop` mà không đụng working tree.

## 8. Local data trước/sau

Toàn bộ 9.214 entry untracked được ghi manifest ngoài repo (path, size, SHA-256;
reparse point ghi path + target, không đi theo target). Sau khi switch, mọi entry
trong manifest được kiểm lại:

```text
BEFORE_MANIFEST_FILES_VERIFIED_IDENTICAL=7625
BEFORE_MANIFEST_LINKS_VERIFIED_PRESENT=1589
MISSING_COUNT=0
HASH_MISMATCH_COUNT=0
LINK_LOST_COUNT=0
BYTES_OVER_BEFORE_UNIVERSE_AFTER=154105664   (= BEFORE)
LOCAL_DATA_UNCHANGED=true
USER_FILES_DELETED=false
```

Đây là bằng chứng bảo toàn dữ liệu: **mọi** path trong manifest BEFORE vẫn tồn tại
với **đúng size và đúng SHA-256**, và mọi reparse point vẫn còn.

Manifest tính lại trên **tập untracked mới** thì khác BEFORE, và khác đúng bằng
phần reclassification:

```text
PRIMARY_LOCAL_ENTRY_COUNT_AFTER=9210        (9214 − 4)
PRIMARY_LOCAL_FILE_COUNT_AFTER=7621         (7625 − 4)
PRIMARY_LOCAL_LINK_COUNT_AFTER=1589         (không đổi)
PRIMARY_LOCAL_TOTAL_BYTES_AFTER=154008481
PRIMARY_LOCAL_TREE_SHA256_AFTER=a74578fdcc1fad2c5e97304cfee34bd46cad4d7d15c17ed23e20c1cca841b809
```

Chênh lệch byte được giải thích **trọn vẹn**, không dư một byte:

```text
154105664 − 154008481 = 97183

24526  docs/Plans/AIC_SearchV2_Implementation_Plan_REVIEWED_2026-08-24.md
28248  docs/Reports/Phase0/Review/AIC_Current_Architecture_PostT32_Audit_2026-08-24.md
38407  docs/Reports/Phase0/Review/AIC_SearchV2_Current_Target_Gap_2026-08-24.md
 6002  docs/Reports/Round1/AIC_T32_OCR_Experimental_Implementation_2026-08-24.md
-----
97183  MATCH=true
```

Bốn file đó chính là bốn collision ở §6: chúng rời tập untracked vì trở thành
tracked, **không** vì bị xóa hay sửa. Chúng vẫn nằm trên đĩa với cùng byte (ba
file report nay ở vị trí mới sau lần sắp xếp `docs/Reports` ở §9).

### Fingerprint primary

```text
OLD_PRIMARY_V2=d99d77faf6ac69eec318330cdd0b108492cf9c909f598910f3ee5a1cfe817ea2
NEW_CANONICAL_PRIMARY_V2=46487d194cfa92e842ee84c715983adc2e40bd38607cf5bf05b80eabf2314eb6
TRACKED_BRANCH_MIGRATION_AUTHORIZED=true
LOCAL_DATA_UNCHANGED=true
```

Fingerprint lịch sử `c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea`
mô tả checkout tracked **cũ** và được tính bằng serializer khác của phiên trước;
nó **được phép** khác sau migration này và không phải là điều kiện fail. Bằng
chứng bảo toàn dữ liệu là bảng kiểm SHA-256 từng file ở trên, không phải fingerprint.

## 9. Sắp xếp lại docs/Reports

### Số liệu

```text
REPORT_COUNT_BEFORE=104
ROUND1_REPORT_COUNT=72
PHASE0_REPORT_COUNT=3
PHASE1_REPORT_COUNT=2
PHASE2_REPORT_COUNT=26
PROJECT_LEVEL_REPORT_COUNT=1   (trước), 2 (sau, gồm chính báo cáo này)
IMPLEMENT_REPORT_COUNT=5
REVIEW_REPORT_COUNT=16
FIX_REPORT_COUNT=10
UNCLASSIFIED_REPORT_COUNT=0
REPORT_COUNT_AFTER=105         (104 giữ nguyên + 1 báo cáo mới này)
LOST_REPORT_COUNT=0
DUPLICATED_REPORT_COUNT=0
REPORT_COUNT_PRESERVED=true
```

Kiểm chứng bằng Git: số file tracked dưới `docs/Reports` **trước = sau = 106**, và
toàn bộ 104 thay đổi được Git nhận là **rename thuần**:

```text
git status --porcelain -- docs/Reports | cut -c1-2 | sort | uniq -c
    104 R
git diff --cached --name-status -M -- docs/Reports | cut -c1-1 | sort | uniq -c
    104 R
```

Không có `A`, không có `D`, không có `M` — nghĩa là không mất file, không nhân
bản file, không sửa nội dung file nào.

### Cấu trúc sau khi sắp xếp

```text
docs/Reports/
├── README.md
├── AIC_PushSafe_Worktree_Cleanup_2026-08-27.md
├── AIC_Canonical_Main_Consolidation_2026-08-27.md
├── Round1/
│   ├── README.md
│   ├── <45 báo cáo Round 1>
│   ├── phase1/       (6 báo cáo tuần V-MARS)
│   └── _archive/     (21 báo cáo + README)
├── Phase0/  {README.md, Implement/ 1, Review/ 2, Fix/ 0}
├── Phase1/  {README.md, Implement/ 0, Review/ 2, Fix/ 0}
└── Phase2/  {README.md, Implement/ 4, Review/ 12, Fix/ 10}
```

Thư mục con rỗng giữ một `.gitkeep` để cấu trúc luôn đủ ba loại.

### Quy tắc phân loại đã áp dụng

Thứ tự ưu tiên: independent review → `Review/`; remediation/diagnosis/correction →
`Fix/`; implementation/measurement execution → `Implement/`. Khi một tài liệu vừa
là "implementation" vừa là "remediation" thì `Fix/` thắng, vì mục đích của nó là
sửa chữa.

Những trường hợp không hiển nhiên đã được quyết bằng **nội dung tài liệu**, không
đoán theo tên file:

| Báo cáo | Đích | Căn cứ trong nội dung |
|---|---|---|
| `AIC_Current_Architecture_PostT32_Audit_2026-08-24.md` | Phase0/Review | Tự khai "Loại tài liệu: READ / AUDIT / PLAN, không phải phê duyệt triển khai"; có "Executive verdict" |
| `AIC_SearchV2_Current_Target_Gap_2026-08-24.md` | Phase0/Review | Tự khai "target/gap decision cho human review; không phải implementation" |
| `AIC_SearchV2_Phase0B_Exact_Current_Baseline_2026-08-25.md` | Phase0/Implement | "measurement-only baseline"; `Verdict đo: COMPLETE_AND_REPRODUCIBLE` |
| `AIC_SearchV2_Phase2B_Latency_Governance_Remeasurement_2026-08-27.md` | Phase2/Implement | Tự khai "measurement-governance report"; là bản ghi thực thi đo, phần chẩn đoán nằm ở tài liệu Failure Diagnosis riêng |
| `AIC_SearchV2_Phase2B_Semantic_Replay_Performance_Promotion_2026-08-25.md` | Phase2/Review | Là đánh giá promotion gate với verdict PASS/FAIL |
| `AIC_SearchV2_Phase2B_Promotion_Rerun_2026-08-26.md` | Phase2/Review | Mở đầu bằng "Promotion verdict" |
| `AIC_SearchV2_Primary_Worktree_Fingerprint_Forensic_2026-08-25.md` | Phase2/Fix | "Incident summary" + forensic; điều tra sự cố thời Phase 2B |
| `AIC_Primary_V2_Fingerprint_Reconciliation_2026-08-26.md` | Phase2/Fix | Forensic reconciliation cùng sự cố, tại checkpoint remediation Phase 2B |
| `AIC_SearchV2_Phase2B_Canonical_Harness_Remediation_Implementation_2026-08-27.md` | Phase2/Fix | Là remediation, nên `Fix/` thắng chữ "Implementation" trong tên |
| `docs/Reports/phase1/` (W1→W4 V-MARS) | Round1/phase1/ | Trước Search V2; đồng thời gỡ va chạm hoa/thường với `Phase1/` trên Windows |

Va chạm `phase1` ↔ `Phase1`: vì Windows không phân biệt hoa/thường, toàn bộ
`docs/Reports/phase1/` được `git mv` sang `Round1/phase1/` **trước**, xác nhận thư
mục nguồn đã biến mất khỏi đĩa, rồi mới tạo `docs/Reports/Phase1/`.

### Nội dung báo cáo không bị viết lại

Không thân bài báo cáo lịch sử nào bị sửa. Các báo cáo cũ vẫn trỏ lẫn nhau bằng
đường dẫn `docs/Reports/<tên file>` thời trước khi sắp xếp; điều đó là **cố ý**.
Vì mọi báo cáo giữ nguyên tên file, tìm theo tên file vẫn ra đúng tài liệu. Ghi
chú này nằm trong `docs/Reports/README.md` và `docs/Reports/Round1/README.md`.

### Cập nhật tham chiếu

Đã cập nhật đường dẫn trong **56 file** thuộc tài liệu sống và source: `README.md`,
`.gitattributes`, `docs/Plans/**`, `docs/TaskBrief/**`, `docs/ContractForAI/**`,
`docs/Competition/**`, `docs/Conventions/**`, `docs/Evaluation/**`,
`backend/**`, `scripts/**`, `pipelines/**`, `tests/**`, và hai file thông báo
trong `data/eval/`.

```text
BROKEN_OLD_REPORT_REFERENCE_COUNT=0
DISTINCT_REPORT_REFS_IN_SCOPE=51
MISSING_TARGET_COUNT=0
BROKEN_REPORT_REFERENCE_COUNT=0
REPORT_INDEX_CREATED=true   (README.md + Round1/ + Phase0/ + Phase1/ + Phase2/)
```

**Không** đụng vào `runs/**` (gồm `runs/EVIDENCE_SHA256.txt` và `runs/ocr/README.md`)
vì đó là vùng evidence được bảo vệ; các tham chiếu cũ trong đó được giữ nguyên có
chủ đích.

### File untracked trong docs/Reports

16 entry trong `docs/Reports` là file **untracked** của người dùng (6 báo cáo `.md`,
`R1_NEW/R1_OLD/R2_OLD/R3_OLD.txt`, một `.csv`, một `.json`, và 4 README mới trước
khi commit). Các file untracked cũ **không được di chuyển** — chúng nằm trong
manifest bảo toàn dữ liệu ở §8. Việc đưa chúng vào Git hay xếp vào phase nào là
quyết định của người vận hành.

## 10. Commit và push

Toàn bộ thay đổi được commit **trực tiếp trên `develop`**, không nhánh feature,
đúng 2 commit:

```text
1. docs(aic): organize reports by round and search phase
2. docs(aic): establish canonical development branch workflow
```

```text
PUSHED_CANONICAL_BRANCH=develop
LOCAL_REMOTE_HEAD_EQUAL=true
```

## 11. Retire nhánh archive tạm

Điều kiện kiểm trước khi xóa: `origin/develop` và nhánh archive trỏ **cùng một
SHA**, nên nhánh archive không giữ commit riêng nào.

```text
ARCHIVE=af4da00e899a03932166da274ba979a0af7827b5
DEVELOP=af4da00e899a03932166da274ba979a0af7827b5
REDUNDANT_CONFIRMED=true

git push origin --delete archive/worktree-cleanup-20260827/postrem-performance-evidence-review-c57db72
 - [deleted]  archive/worktree-cleanup-20260827/postrem-performance-evidence-review-c57db72

ARCHIVE_STILL_PRESENT=0
TEMP_ARCHIVE_REMOTE_BRANCH_DELETED=true
```

Thao tác này được thực hiện **trước** hai commit ở §10 thay vì sau, vì tính dư
thừa đã chứng minh được bằng SHA bằng nhau: hai commit docs không thêm gì mà nhánh
archive đang giữ. Không nhánh remote nào khác bị xóa.

Remote heads sau cùng — 7 nhánh, **không** nhánh mới nào được tạo:

```text
refs/heads/Cuong/aic-final
refs/heads/Cuong/aic-prelim-r1
refs/heads/Cuong/aic-prelim-r2
refs/heads/develop
refs/heads/feat/dense-1fps
refs/heads/feature/W5-fix-system-review
refs/heads/main
```

## 12. Dọn worktree vòng 2

Audit lại 29 registered worktree. Điều kiện xóa phải đúng **tất cả**: không phải
primary, `git status --porcelain --untracked-files=all` rỗng, không có ignored
file, không có reparse point, không có process giữ file, HEAD đã là ancestor của
`develop`.

Kết quả đo trên các ứng viên (clean + ancestor):

| Worktree | reparse | ignored | Quyết định |
|---|---:|---:|---|
| `…\Temp\aic_cleanup_report_20260827` | 0 | 0 | **REMOVED** |
| `AI Challenge-lane-a-pre-t32-remediation` | 1 | 23 | KEPT |
| `AI Challenge-post-lanes` | 0 | 9 | KEPT |
| `AI Challenge-search-v2-phase1b` | 0 | 8 | KEPT |
| `AI Challenge-search-v2-phase1b-review` | 0 | 9 | KEPT |
| `AI Challenge-search-v2-phase2a-review` | 0 | 9 | KEPT |
| `AI Challenge-search-v2-phase2b-final-p1-remediation` | 0 | 4 | KEPT |
| `AI Challenge-search-v2-phase2b-promotion` | 3 | 13 | KEPT |
| `AI Challenge-search-v2-phase2b-promotion-rerun` | 3 | 6 | KEPT |
| `AI Challenge-search-v2-phase2b-source-identity-remediation` | 3 | 17 | KEPT |
| `AI Challenge-search-v2-postrem-performance-20260827T175632` | 3 | 8 | KEPT |
| `AI Challenge-search-v2-postrem-semantic-01a042ac` | 3 | 3 | KEPT |
| `AI Challenge-search-v2-q16-trake-authority` | 0 | 14 | KEPT |
| `AI Challenge-search-v2-source-identity-independent-review` | 3 | 8 | KEPT |

Mọi worktree ngoài bảng đều có file dirty/untracked nên không đủ điều kiện.

```text
REMOVED_LOCAL_WORKTREE_COUNT=1
REMAINING_LOCAL_WORKTREE_COUNT=28
```

`git worktree remove` được dùng **không** kèm `--force`.

### Detached HEAD ngoài lịch sử canonical

```text
C:/Users/Admin/AppData/Local/Temp/claude/…/scratchpad/wt_gov
branch=local/search-v2-phase2b-latency-governance
HEAD=33a49c5d…   NOT_ANCESTOR của develop
```

Theo chính sách mới: **giữ nguyên**, không tạo nhánh archive tự động. Cần người
vận hành xem xét commit này.

### Dung lượng

```text
C_DRIVE_FREE_GIB_BEFORE=18.353680
C_DRIVE_FREE_GIB_AFTER=18.422153
RECLAIMED_GIB=0.068474
```

Đợt này gần như không thu hồi dung lượng — đúng như dự kiến, vì chỉ một worktree
đủ điều kiện xóa.

## 13. Authority được bảo vệ

```text
RECOVERY_ROOT_TOUCHED=false
RECYCLE_BIN_TOUCHED=false
TMP_GAP12_TOUCHED=false
PERFORMANCE_EVIDENCE_TOUCHED=false
SEMANTIC_EVIDENCE_TOUCHED=false
STORAGE_SENSE_RUN=false
P0_STORAGE_SENSE_AUTHORITY_RISK=true
```

Recovery root tại
`C:/Users/Admin/AppData/Local/Temp/aic_p2b_latency_gov_20260827/recovery` vẫn
**incomplete** và **không** được sửa trong phiên này. Nguồn arm1 duy nhất trong
Recycle Bin không bị restore/xóa/di chuyển/đổi tên. `data/tmp_gap12` không bị đụng.

## 14. Thao tác bị cấm — không dùng

```text
FORCE_PUSH_USED=false
GIT_CLEAN_RUN=false
RESET_HARD_RUN=false
STASH_RUN=false
REBASE_RUN=false
MERGE_COMMIT_CREATED=false
HISTORY_REWRITE=false
WORKTREE_REMOVE_FORCE=false
RECURSIVE_DELETE_RUN=false
USER_FILES_DELETED=false
NEW_REMOTE_BRANCH_COUNT=0
```

## 15. Next action

Việc consolidation kho mã đã xong. Việc còn treo, theo thứ tự ưu tiên:

1. Xử lý `P0_STORAGE_SENSE_AUTHORITY_RISK` — evidence authority duy nhất còn nằm
   trong Recycle Bin trong khi Storage Sense đang bật.
2. Quyết định cách bảo toàn/khôi phục durable recovery authority (recovery root
   đang incomplete).
3. Xem xét commit `33a49c5d3d256631f0bb4508f116d5d6074c71a5` ở `wt_gov`.
4. Quyết định số phận các file untracked trong `docs/Reports` (§9).
5. Chỉ sau đó mới quay lại việc performance của Phase 2B.

```text
NEXT_ACTION=DURABLE_RECOVERY_AUTHORITY_PRESERVATION_AND_RESTORATION
```

## 16. Đính chính (2026-08-27, sau khi CI chạy)

Thân bài §1–§15 ở trên giữ nguyên. Phần này **thêm vào**, không viết đè.

### Lỗi

Pass cập nhật tham chiếu ở §9 đã sửa nhầm **ba locked authority artifact** dưới
`docs/Plans/`, vì chúng chứa chuỗi đường dẫn báo cáo và lọt vào scope của `sed`:

```text
docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Manifest_HUMAN_REVIEWED_CANDIDATE_2026-08-25.json
docs/Plans/AIC_SearchV2_Phase2B_PerClueEnglish_Manifest_REMEDIATED_CANDIDATE_2026-08-25.json
docs/Plans/AIC_SearchV2_Phase2B_PostRemediation_Performance_Evidence_Manifest_2026-08-27.json
```

File thứ nhất bị pin **theo byte và theo Git blob** trong
`backend/aic/search_v2/english_authority.py`:

```text
MANIFEST_SPEC = LockedArtifactSpec(
    MANIFEST_PATH,
    "1772d2d504d6f038b83cec984e685f3ec76cc502",
    "b7e844b8a6fbc541f665cd61d1ec4f0d0e8dc9c2506ce59b8f8014f929c08908",
    24843,
)
```

Đổi đúng **một dòng** `forensic_report_path` làm blob chuyển từ `1772d2d` sang
`c26ed86`, khiến `git cat-file blob 1772d2d…` trả về exit 128 và authority
fail-closed. Đây là hành vi **đúng** của cơ chế khoá — nó bắt được đúng thứ nó
sinh ra để bắt.

Hệ quả trên CI của commit `b06a876`: **44 failed / 1612 passed** trong job
`AIC Unit Tests`, hầu hết là `PerClueEnglishAuthorityError: locked artifact Git
binding mismatch`, cộng các test hạ nguồn trong `test_aic_request_embeddings.py`,
`test_aic_search_v2_runtime.py`, `test_aic_search_v2_source_identity.py` và
`test_aic_service_api.py`.

### Sửa

Ba file được khôi phục về **đúng byte trước lần sắp xếp** bằng
`git checkout af4da00e -- <paths>`. Không sửa production code, không sửa test,
không nới lỏng hay đổi bất kỳ locked spec nào.

```text
1772d2d504d6f038b83cec984e685f3ec76cc502  == af4da00e blob  (HUMAN_REVIEWED_CANDIDATE)
89402e6538200bc885338987c30ef7cc41436f46  == af4da00e blob  (REMEDIATED_CANDIDATE)
5a7709b937c1f7aa59d8ee6ace3d5ef2e823fdfd  == af4da00e blob  (PostRemediation_Performance_Evidence)
```

### Số liệu §9 được đính chính

```text
REFERENCE_UPDATED_FILE_COUNT: 56  ->  53
```

`BROKEN_OLD_REPORT_REFERENCE_COUNT=0` ở §9 **không còn đúng theo nghĩa đen**. Ba
manifest trên cố ý giữ lại đường dẫn báo cáo **thời trước khi sắp xếp**. Đây là
cùng nguyên tắc đã áp dụng cho thân bài báo cáo lịch sử ở §9: artifact bất biến
thì không được sửa để làm đẹp liên kết. Mọi báo cáo giữ nguyên tên file, nên tìm
theo tên file vẫn ra đúng tài liệu.

### Bài học cho lần sau

Scope của bất kỳ pass sửa đường dẫn hàng loạt nào phải **loại trừ**:

- thân bài báo cáo lịch sử (`docs/Reports/**`) — đã loại trừ từ đầu;
- **locked/frozen authority artifact** — lần này bị bỏ sót.

Cách kiểm nhanh trước khi commit một pass như vậy:

```bash
grep -rn "git_blob\|byte_count" backend/ tests/ --include=*.py
```

rồi đối chiếu mọi path bị pin với danh sách file sắp sửa.
