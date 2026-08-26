# AIC Primary V2 Fingerprint Reconciliation

Ngày forensic: `2026-08-26`

Phạm vi: reconciliation chỉ-đọc cho primary
`C:/Users/Admin/Code/AI Challenge` tại checkpoint tài liệu/remediation
`d6b09286acaf65a69704309103917dfaa1ecdf7d`.

Kết luận: **CASE_A — incomplete Git/filesystem visibility; no primary content
drift**. Equality gate của remediation lịch sử vẫn **FAILED** và không được sửa
lại thành PASS.

## 1. Safety và authority

Primary chỉ được đọc. Không có reset/clean/checkout/restore/stash/rebase/merge,
không sửa/xóa/đổi tên `runs/**`, không chạy promotion, semantic review, official
P95/RSS benchmark hay Phase 3. Evidence mới được ghi dưới:

```text
C:/Users/Admin/AppData/Local/Temp/aic_primary_v2_forensic_20260826/
```

Canonical scanner được xác định bằng cả code hiện hữu và historical session
evidence đã ghi đúng hash này:

```text
FINGERPRINT_SCHEMA=PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2
FINGERPRINT_SCHEMA_EXACT=true
FINGERPRINT_IMPLEMENTATION_PATH=C:/Users/Admin/Code/AI Challenge-search-v2-primary-fingerprint-forensic/runs/forensics/primary_fingerprint_20260825_01a037bf/fingerprint_v2.py
FINGERPRINT_IMPLEMENTATION_SHA256=9f5d04d1995562429c0fb0638dc2812cc9b9fa5878aee270364939827315f163
FINGERPRINT_IMPLEMENTATION_BYTES=12168
```

Implementation dùng porcelain-v2 NUL-delimited, `--branch`,
`--untracked-files=all`; parse record `1/2/u/?`; strict UTF-8 path plus exact hex;
hash SHA-256 exact regular-file bytes hoặc exact link-target OS bytes; lưu Git
mode/blob/status fields; sort exact path bytes; serialize canonical UTF-8 JSON
với sorted keys và compact separators. Đây đúng scanner đã tạo các manifests
before/after đang reconciliation, không phải serializer giản lược.

## 2. Six sequential current scans

Sáu scan được chạy tuần tự, không sửa primary filesystem giữa các scan. `STATUS_RECORD_COUNT`
là số porcelain records được scanner parse; `RUNS_RECORD_COUNT` là canonical
records có path `runs/**`.

| Scan | Fingerprint | Records | Racy | Duration ms | Status records | Runs records | Output file SHA-256 |
|---:|---|---:|---:|---:|---:|---:|---|
| 1 | `c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea` | 9,216 | 0 | 14,668 | 9,216 | 9,160 | `89d3ad980e79b6c4d966b0013ac6817e9cf590435a970eec9b70cd64fb6104c2` |
| 2 | same | 9,216 | 0 | 14,360 | 9,216 | 9,160 | same |
| 3 | same | 9,216 | 0 | 13,120 | 9,216 | 9,160 | same |
| 4 | same | 9,216 | 0 | 10,728 | 9,216 | 9,160 | same |
| 5 | same | 9,216 | 0 | 11,151 | 9,216 | 9,160 | same |
| 6 | same | 9,216 | 0 | 9,695 | 9,216 | 9,160 | same |

Mỗi file output byte-identical; mỗi raw status có SHA-256
`c234b2681dcb6dc0d186f47cc26266ab0db57d2a36e118325579646a9946bdb0`.

```text
CURRENT_SCAN_COUNT=6
CURRENT_SCAN_STABLE=true
CURRENT_PRIMARY_V2=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
CURRENT_PRIMARY_RECORD_COUNT=9216
CURRENT_PRIMARY_RACY_COUNT=0
CURRENT_PRIMARY_MATCHES_HISTORICAL_CANONICAL=true
```

## 3. Exact before/after record reconciliation

Inputs:

| Snapshot | External path | File SHA-256 | Canonical digest | Records |
|---|---|---|---|---:|
| historical before | `C:/Users/Admin/AppData/Local/Temp/aic_phase2b_source_identity_primary_v2_before.json` | `8928ad16f75c2d8b29fe904681f54a120318737d7c2b4e849f4df207a339bdbb` | `15cea7cd25dbd72d3e6ccf08ee0bc62a3de05a151b7dc79976fb283b1f8fd930` | 1,464 |
| historical after | `C:/Users/Admin/AppData/Local/Temp/aic_phase2b_source_identity_primary_v2_after_final.json` | `89d3ad980e79b6c4d966b0013ac6817e9cf590435a970eec9b70cd64fb6104c2` | `c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea` | 9,216 |

`reconcile_snapshots.py` recompute canonical JSON digest trước khi so sánh. Record
key gồm exact `path_utf8_hex`, `entry_kind`, `status`; với record chung, toàn bộ
canonical dictionary được so sánh, gồm path, object type, content basis/hash,
size, link target hash, tracked/status, Git mode/blob/submodule/rename fields khi
có. Không so sánh chỉ bằng filename.

```text
BEFORE_RECORD_COUNT=1464
AFTER_RECORD_COUNT=9216
INTERSECTION_COUNT=1464
INTERSECTION_CHANGED_RECORD_COUNT=0
ADDED_VISIBLE_RECORD_COUNT=7752
DISAPPEARED_RECORD_COUNT=0
```

## 4. Classification của 7,752 records

Toàn bộ added set là untracked, unignored porcelain `??` dưới `runs/**`:

```text
ADDED_VISIBLE_RUNS_RECORD_COUNT=7752
ADDED_VISIBLE_NON_RUNS_RECORD_COUNT=0
ADDED_ENTRY_KIND=untracked:7752
ADDED_STATUS=??:7752
ADDED_OBJECT_TYPES=file:6163;symlink:1589
```

Counts theo subtree:

| Category | Records |
|---|---:|
| `runs/lane_a_20260822/**` | 6,556 |
| `runs/lane_a_20260823/**` | 1,196 |

Chi tiết theo component thứ ba:

| Path category | Records |
|---|---:|
| `runs/lane_a_20260822/baseline_temp/**` | 1,426 |
| `runs/lane_a_20260822/e2e_kis_20260822_1300/**` | 17 |
| `runs/lane_a_20260822/e2e_kis_20260822_1305/**` | 17 |
| `runs/lane_a_20260822/e2e_kis_20260822_1310/**` | 16 |
| `runs/lane_a_20260822/e2e_qa_20260822_1255/**` | 7 |
| `runs/lane_a_20260822/e2e_release_20260822_1315/**` | 53 |
| `runs/lane_a_20260822/e2e_rescue_20260822_1250/**` | 30 |
| `runs/lane_a_20260822/final_env_temp_20260822_1225/**` | 2 |
| `runs/lane_a_20260822/final_env_temp_20260822_1240/**` | 2 |
| `runs/lane_a_20260822/final_pytest_20260822_1225/**` | 1,550 |
| `runs/lane_a_20260822/final_pytest_20260822_1240/**` | 1,550 |
| `runs/lane_a_20260822/pytest_manual_backend/**` | 2 |
| `runs/lane_a_20260822/pytest_manual_backend_retry/**` | 27 |
| `runs/lane_a_20260822/pytest_manual_http/**` | 8 |
| `runs/lane_a_20260822/pytest_manual_http_retry/**` | 8 |
| `runs/lane_a_20260822/pytest_t0/**` | 81 |
| `runs/lane_a_20260822/pytest_t0_retry/**` | 81 |
| `runs/lane_a_20260822/pytest_t1/**` | 8 |
| `runs/lane_a_20260822/release_env_temp_20260822_1320/**` | 2 |
| `runs/lane_a_20260822/release_pytest_20260822_1320/**` | 1,588 |
| `runs/lane_a_20260822/retry_pytest_20260822_1232/**` | 6 |
| `runs/lane_a_20260822/targeted_pytest_20260822_1245/**` | 32 |
| `runs/lane_a_20260822/tmp/**` | 43 |
| `runs/lane_a_20260823/ci_format_fix_pytest/**` | 1,196 |

Representative paths gồm các pytest `*current` symlink và exact artifact files,
ví dụ:

```text
runs/lane_a_20260822/baseline_temp/pytest_aic/test_a_block_in_the_wrong_dtypcurrent
runs/lane_a_20260822/baseline_temp/pytest_aic/test_a_clean_file_passes_the_d0/submission.csv
runs/lane_a_20260823/ci_format_fix_pytest/test_within_video_search_score0/corpus/meta.json
```

Current lstat của cả 7,752 path thành công. Diagnostic-only metadata range là
`2026-08-22T10:06:41.336238Z` đến `2026-08-22T17:24:50.949393Z`; metadata này
không được dùng riêng để suy ra creation time.

## 5. Cryptographic pre-existence proof

Manifest canonical ngay trước remediation:

```text
PATH=C:/Users/Admin/AppData/Local/Temp/aic_search_v2_phase2b_promotion_2937b91/primary_v2_after.json
SESSION_EVENT_TIME_UTC=2026-08-25T16:29:50Z
FILE_SHA256=89d3ad980e79b6c4d966b0013ac6817e9cf590435a970eec9b70cd64fb6104c2
CANONICAL_DIGEST=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
RECORD_COUNT=9216
RACY_COUNT=0
```

Historical session JSONL records scanner completion with these exact values ten
minutes before incomplete scan. Full record map của manifest này byte-semantically
bằng historical after và current scan. Vì vậy mỗi một trong 7,752 added records
đã có exact path/status/type/content hash/size/link-target identity trước
remediation.

Ngoài manifest gần nhất, có 26 surviving canonical 9,216-record manifests trước
initial scan, từ `2026-08-25T08:05:07Z` đến `16:29:50Z`, cùng canonical digest.
Filesystem metadata và reports lịch sử là corroboration, không phải evidence
chính.

```text
PREEXISTENCE_PROVEN_COUNT=7752
PREEXISTENCE_UNPROVEN_COUNT=0
```

## 6. First loss stage và root cause

Record không mất ở parser, hash loop hay serializer. Historical before manifest
tự recompute exact digest `15cea7cd...`; nó đã nhận raw Git status chỉ có 1,464
records, SHA-256
`1fe87c8ae1de9f9fe1e63b5e0a694a0e13ef0f6c7743907c71fb40830c3bc695`.
First loss stage vì vậy là Git untracked/filesystem enumeration trước parser.

Quan trọng hơn, preserved command ngay trước initial scan (`2026-08-25T16:39:25Z`)
ghi 14 warnings nhưng exit code vẫn bằng 0:

```text
warning: could not open directory '.pytest_cache/': Permission denied
warning: could not open directory 'runs/lane_a_20260822/baseline_temp/pytest_aic/': Permission denied
warning: could not open directory 'runs/lane_a_20260822/baseline_temp/pytest_validator/': Permission denied
warning: could not open directory 'runs/lane_a_20260822/e2e_kis_20260822_1300/': Permission denied
warning: could not open directory 'runs/lane_a_20260822/e2e_kis_20260822_1305/': Permission denied
warning: could not open directory 'runs/lane_a_20260822/e2e_kis_20260822_1310/': Permission denied
warning: could not open directory 'runs/lane_a_20260822/e2e_qa_20260822_1255/': Permission denied
warning: could not open directory 'runs/lane_a_20260822/e2e_release_20260822_1315/': Permission denied
warning: could not open directory 'runs/lane_a_20260822/e2e_rescue_20260822_1250/': Permission denied
warning: could not open directory 'runs/lane_a_20260822/final_env_temp_20260822_1225/tmpxlqq16vz/': Permission denied
warning: could not open directory 'runs/lane_a_20260822/final_env_temp_20260822_1240/tmpio75fw63/': Permission denied
warning: could not open directory 'runs/lane_a_20260822/final_pytest_20260822_1225/': Permission denied
warning: could not open directory 'runs/lane_a_20260822/final_pytest_20260822_1240/': Permission denied
warning: could not open directory 'runs/lane_a_20260823/ci_format_fix_pytest/': Permission denied
```

Mười ba warning prefixes dưới `runs/**` trực tiếp bao phủ 5,866 added records.
Exact scanner stderr cho 1,886 records còn lại không được lưu, nên báo cáo không
suy diễn warning-by-path cho phần dư. Tuy nhiên raw canonical input chứng minh cả
7,752 đã bị loại trước parser; access-denied window chứng minh cơ chế incomplete
enumeration đang xảy ra ngay trước scan.

Defect trong scanner là `git_bytes()` gọi `subprocess.check_output(...,
stderr=subprocess.PIPE)` nhưng chỉ trả stdout; Git exit 0 dù có access warnings,
và scanner không kiểm tra non-empty stderr. Hai status pass nội bộ có thể cùng
nhìn một incomplete set nên `stable=true`; racy detector chỉ kiểm tra path đã
quan sát, không thể phát hiện subtree không được enumerate.

Current ACL/metadata checks đọc được tất cả warning paths. Git config không có
untracked cache hoặc fsmonitor (`UNTR=false`, `FSMN=false` trong index); chỉ có
system `core.fscache=true`. Vì vậy không có evidence cho serializer truncation,
command-output truncation, path filter, ignored enumeration, untracked cache hay
fsmonitor. Lower-level trigger làm access tạm thời bị deny không còn tái hiện và
không được gán một nguyên nhân ACL/process cụ thể.

```text
ROOT_CAUSE_IDENTIFIED=true
ROOT_CAUSE_CATEGORY=TRANSIENT_ACCESS_DENIED_DURING_GIT_UNTRACKED_ENUMERATION_PLUS_SCANNER_STDERR_RELIABILITY_DEFECT
FIRST_LOSS_STAGE=git status --porcelain=v2 -z --branch --untracked-files=all
```

## 7. Remediation write-path audit

Preserved session actions được audit theo command, cwd và target:

- before scan xảy ra trước `git worktree add`; các action trước scan chỉ đọc;
- tất cả source/test/docs patches và commits nằm trong isolated worktree;
- semantic replay chạy cwd isolated và ghi artifacts vào external `%TEMP%`;
- canonical scanner mở primary files `rb` và ghi output ngoài primary;
- không command/process có primary `runs/**` làm output, cwd write target hoặc
  junction target;
- `git worktree add` có ghi shared Git worktree metadata nhưng không ghi primary
  working-tree content/status records;
- không có delete/overwrite user file.

Service class có export/workspace write APIs, nhưng semantic harness chỉ gọi
`aic_search`/search path; `measured-passes=0`; artifact writers trong harness đều
nhận external output directories. Không có route export/workspace được gọi.

```text
PRIMARY_WRITE_CAPABLE_OPERATION_FOUND=false
PRIMARY_WORKTREE_CONTENT_WRITE_PERFORMED_BY_REMEDIATION_SESSION=false
```

## 8. Three isolated-worktree junctions

Ba junction bị giữ nguyên, không remove:

| Junction | Target |
|---|---|
| `...source-identity-remediation/data/aic_corpus` | `C:/Users/Admin/Code/AI Challenge/data/aic_corpus` |
| `...source-identity-remediation/data/aic_corpus_so400m_reshot` | `C:/Users/Admin/Code/AI Challenge/data/aic_corpus_so400m_reshot` |
| `...source-identity-remediation/data/media-info-aic25-b1` | `C:/Users/Admin/Code/AI Challenge/data/media-info-aic25-b1` |

Junction được tạo lúc `2026-08-26T00:00:45Z`, hơn bảy giờ sau incomplete scan.
Target đều là corpus/media; không target nào là `runs/**`. Creation chỉ tạo
directory entries trong isolated worktree, không đổi primary `runs` enumeration.

Read-only metadata audit bao phủ 882 target objects (`5 + 3 + 874`); không object
nào có creation/last-write metadata tại hoặc sau thời điểm junction creation.
Harness/code audit cho thấy target chỉ được đọc trong semantic search path; outputs
đi `%TEMP%`.

```text
JUNCTION_COUNT=3
JUNCTION_TARGETS_RUNS=false
JUNCTION_CAUSED_PRIMARY_RECORD_VISIBILITY_CHANGE=false
JUNCTION_WRITE_OBSERVED=false
```

## 9. Git status / ignored forensics

Current read-only enumeration:

```text
RUNS_TRACKED_INDEX_COUNT=1892
RUNS_UNTRACKED_UNIGNORED_COUNT=9158
RUNS_IGNORED_COUNT=1169
RUNS_DIRTY_STATUS_RECORD_COUNT=9160
RUNS_DIRTY_TRACKED_RECORD_COUNT=2
RUNS_DIRTY_UNTRACKED_RECORD_COUNT=9158
```

`runs/.aic_provenance_key` có ignore rule; canonical scanner không dùng
`--ignored` và không hash ignored records. Tất cả 7,752 added records là untracked
và unignored. Vì runs tree có cả tracked và untracked entries:

```text
RUNS_TRACKING_CLASSIFICATION=MIXED
FINGERPRINT_DEPENDS_ON_IGNORED_ENUMERATION=false
FINGERPRINT_DEPENDS_ON_UNTRACKED_ENUMERATION=true
```

## 10. Content conclusion versus capture robustness

Hai kết luận được giữ tách biệt:

1. Cryptographic pre-session manifest chứng minh exact added records đã tồn tại;
   common records không đổi; không record biến mất; remediation không có write
   path đến primary `runs/**`. Do đó primary content/status không drift.
2. Scanner V2 có reliability defect: non-empty Git stderr/access warnings không
   làm scan fail và hai incomplete traversals giống nhau vẫn được gọi stable.

Future work nên fail closed khi Git stderr không rỗng/có `could not open`, lưu
stderr hash/text có giới hạn, và cross-check/retry untracked enumeration. Không
fix scanner trong session này.

```text
PRIMARY_CONTENT_DRIFT=false
PRIMARY_SAFETY_INCIDENT=false
FINGERPRINT_CAPTURE_RELIABILITY_DEFECT=true
```

## 11. Classification và governance

Equality gate lịch sử đã xử lý đúng quan sát tại collection time:

```text
HISTORICAL_BEFORE_V2=15cea7cd25dbd72d3e6ccf08ee0bc62a3de05a151b7dc79976fb283b1f8fd930
HISTORICAL_AFTER_V2=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
HISTORICAL_FINGERPRINT_EQUALITY_GATE=FAILED
```

Không rewrite before fingerprint và không retroactively PASS gate. Reconciliation
mới độc lập kết luận:

```text
FORENSIC_CLASSIFICATION=CASE_A
FORENSIC_RECONCILIATION=CASE_A_NO_CONTENT_DRIFT
PROCEED_TO_SOURCE_IDENTITY_INDEPENDENT_REVIEW=true
CURRENT_ACTIVE_PHASE=PHASE_2B_SOURCE_IDENTITY_INDEPENDENT_REVIEW
NEXT_ACTION=INDEPENDENT_REVIEW_PHASE_2B_SOURCE_IDENTITY_REMEDIATION
```

Điều này chỉ gỡ primary-safety blocker. Semantic remediation vẫn chưa được
independently verified; promotion vẫn failed pending review/rerun; official
performance, runtime GO, default enablement và Phase 3 vẫn không được authorize.

## 12. Required output block

```text
FORENSIC_BASE_SHA=d6b09286acaf65a69704309103917dfaa1ecdf7d
FINGERPRINT_SCHEMA=PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2
FINGERPRINT_SCHEMA_EXACT=true
CURRENT_SCAN_COUNT=6
CURRENT_SCAN_STABLE=true
CURRENT_PRIMARY_V2=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
CURRENT_PRIMARY_RECORD_COUNT=9216
CURRENT_PRIMARY_RACY_COUNT=0
CURRENT_PRIMARY_MATCHES_HISTORICAL_CANONICAL=true
HISTORICAL_BEFORE_V2=15cea7cd25dbd72d3e6ccf08ee0bc62a3de05a151b7dc79976fb283b1f8fd930
HISTORICAL_AFTER_V2=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
HISTORICAL_BEFORE_RECORD_COUNT=1464
HISTORICAL_AFTER_RECORD_COUNT=9216
INTERSECTION_COUNT=1464
INTERSECTION_CHANGED_RECORD_COUNT=0
ADDED_VISIBLE_RECORD_COUNT=7752
ADDED_VISIBLE_RUNS_RECORD_COUNT=7752
ADDED_VISIBLE_NON_RUNS_RECORD_COUNT=0
DISAPPEARED_RECORD_COUNT=0
PREEXISTENCE_PROVEN_COUNT=7752
PREEXISTENCE_UNPROVEN_COUNT=0
ROOT_CAUSE_IDENTIFIED=true
ROOT_CAUSE_CATEGORY=TRANSIENT_ACCESS_DENIED_DURING_GIT_UNTRACKED_ENUMERATION_PLUS_SCANNER_STDERR_RELIABILITY_DEFECT
PRIMARY_WRITE_CAPABLE_OPERATION_FOUND=false
JUNCTION_COUNT=3
JUNCTION_TARGETS_RUNS=false
JUNCTION_CAUSED_PRIMARY_RECORD_VISIBILITY_CHANGE=false
RUNS_TRACKING_CLASSIFICATION=MIXED
FINGERPRINT_DEPENDS_ON_IGNORED_ENUMERATION=false
PRIMARY_CONTENT_DRIFT=false
PRIMARY_SAFETY_INCIDENT=false
FINGERPRINT_CAPTURE_RELIABILITY_DEFECT=true
FORENSIC_CLASSIFICATION=CASE_A
HISTORICAL_FINGERPRINT_EQUALITY_GATE=FAILED
FORENSIC_RECONCILIATION=CASE_A_NO_CONTENT_DRIFT
PROCEED_TO_SOURCE_IDENTITY_INDEPENDENT_REVIEW=true
CURRENT_ACTIVE_PHASE=PHASE_2B_SOURCE_IDENTITY_INDEPENDENT_REVIEW
NEXT_ACTION=INDEPENDENT_REVIEW_PHASE_2B_SOURCE_IDENTITY_REMEDIATION
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
PRIMARY_CONTENT_WRITE_OCCURRED=false
PUSHED=false
MERGED=false
USER_FILES_DELETED=false
USER_FILES_OVERWRITTEN=false
```
