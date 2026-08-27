# AIC Search V2 — Phase 2B Durable Authority Preservation và Recovery Restore

Date: `2026-08-27`

Status: **DURABLE ARCHIVE VERIFIED — RECOVERY RESTORED TO EXACT 881/881**

Phiên này chỉ làm **bảo toàn dữ liệu và khôi phục chính xác**. Không chạy Search,
không benchmark, không đo latency/RSS, không sửa production code, test, model,
ceiling hay retrieval policy. Không bắt đầu Phase 2B.5 hay Phase 3.

Nguyên tắc xuyên suốt: **COPY, NEVER MOVE**. Không source nào bị di chuyển, đổi
tên, xóa hay sửa.

## 1. Trạng thái Git trước khi bắt đầu

```text
CANONICAL_BRANCH=develop
PRIMARY_HEAD_BEFORE=d69fa46ce924f714c59d80ac3fc78499f8270118
REMOTE_CANONICAL_HEAD_BEFORE=d69fa46ce924f714c59d80ac3fc78499f8270118
PRIMARY_HEAD_EQUALS_REMOTE_BEFORE=true
PRIMARY_TRACKED_STATUS_BEFORE= 2 file dirty có sẵn (runs/d1/manifest.jsonl, runs/d1/queries.jsonl)
PREEXISTING_UNTRACKED_REPORTS_BEFORE=12
```

## 2. Locked input authority

```text
LOCKED_MANIFEST_PATH=C:/Users/Admin/Code/AI Challenge-search-v2-phase0b-measurement/runs/search_v2_phase0b/20260825T1007_ec4bdb9/input_identity_manifest.json
LOCKED_MANIFEST_SIZE=341500
LOCKED_MANIFEST_SHA256=f603024b033aca77b905a55116b39b525c537b63d7500b5aa8cb01dc89481f46
LOCKED_MANIFEST_IDENTITY_PASS=true
```

Manifest được đọc read-only tại worktree đo Phase 0B còn giữ lại. Không tái dựng
từ báo cáo hay trí nhớ.

Phân rã file entry trong manifest (đếm bằng cách duyệt mọi node có cả `logical_path`
và `sha256`):

| Section | Số entry |
|---|---:|
| `media` | 873 |
| `corpus` | 8 |
| `models` | 21 |
| `runtime_code` | 14 |
| `query_files` | 3 |
| **Tổng** | **919** |

```text
LOCKED_RUNTIME_EXPECTED_COUNT=881   (= media 873 + corpus 8)
MODEL_EXPECTED_COUNT=21
```

## 3. Trạng thái recovery trước khi sửa (874/881)

Recovery root:

```text
C:/Users/Admin/AppData/Local/Temp/aic_p2b_latency_gov_20260827/recovery
```

Audit đối chiếu locked manifest, **trước** khi chạm vào bất cứ thứ gì:

```text
EXPECTED_RUNTIME_FILE_COUNT=881
CURRENT_EXACT_MATCH_COUNT=874
CURRENT_MISSING_COUNT=7
CURRENT_MISMATCH_COUNT=0
CURRENT_EXTRA_COUNT=0
RECOVERY_FILE_COUNT_ON_DISK=874
RECOVERY_TOTAL_BYTES=1953123
```

Khớp tuyệt đối con số trong snapshot của báo cáo push-safe cleanup
(`RECOVERY_ROOT`: 874 entries, 1,953,123 bytes) và con số trong forensic review
độc lập. Trạng thái thư mục: `recovery\data\aic_corpus\` chỉ còn `objects.meta.json`;
`recovery\data\aic_corpus_so400m_reshot\` **không tồn tại**;
`recovery\data\media-info-aic25-b1\` nguyên vẹn.

## 4. Bảy file thiếu — suy ra từ manifest, không từ trí nhớ

Missing set = locked manifest **trừ** nội dung exact hiện có của recovery.

| # | LOGICAL_PATH | BYTES | ROLE | EXPECTED_SHA256 |
|---:|---|---:|---|---|
| 1 | `data/aic_corpus/features.npy` | 363,153,536 | `arm1_clip_feature_matrix` | `b906a7ecf47c42ca3fb725bde5b4dfdc2f6d79140e90ba102c639c2fb17fb933` |
| 2 | `data/aic_corpus/rows.jsonl` | 21,213,345 | `arm1_clip_row_identity` | `debaed2ab0c2d30e2b59dee63bd9bc6a9d9373946ac1f17b711026dbf2170f4c` |
| 3 | `data/aic_corpus/meta.json` | 321 | `arm1_clip_integrity_metadata` | `7de7d256c48557648fc1597e7cf3ad55e16f77c10c650a41b8d4d0408b43ba3a` |
| 4 | `data/aic_corpus/objects.jsonl` | 15,417,436 | `arm1_object_lexical_index` | `67d17af839460bd75ff82e2ac879c3e11f05ab970ad84eea5d9940007feb28d5` |
| 5 | `data/aic_corpus_so400m_reshot/features.npy` | 817,095,296 | `arm2_arm3_siglip_feature_matrix` | `34c698e0ed4f9eb8374bd305a984e4661d6778134fe7e153d325c4cfcac9686f` |
| 6 | `data/aic_corpus_so400m_reshot/rows.jsonl` | 21,213,880 | `arm2_arm3_siglip_row_identity` | `0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532` |
| 7 | `data/aic_corpus_so400m_reshot/meta.json` | 424 | `arm2_arm3_siglip_integrity_metadata` | `3f6394dd5dc1a5965579b5781efee055764caa21555d42efc7605fb19533c12a` |

```text
MISSING_FILE_COUNT=7
TOTAL_MISSING_BYTES=1238094238
```

`EXPECTED_RECOVERY_PATH` của mỗi file = recovery root nối với `logical_path`, ví dụ
`…\aic_p2b_latency_gov_20260827\recovery\data\aic_corpus\features.npy`.

Hai nhóm cộng lại khớp đúng snapshot vùng bảo vệ của đợt cleanup trước:

```text
arm1  (4 file) = 363153536 + 21213345 + 321 + 15417436     = 399,784,638
so400m(3 file) = 817095296 + 21213880 + 424                = 838,309,600
```

## 5. Exact source — read-only, xác minh bằng SHA-256

```text
SOURCE_FOUND_COUNT=7
SOURCE_EXACT_HASH_MATCH_COUNT=7
SOURCE_HASH_MISMATCH_COUNT=0
```

| LOGICAL_PATH | SOURCE_ROOT | SOURCE_SHA256 == EXPECTED |
|---|---|---|
| `data/aic_corpus/features.npy` | Recycle Bin `$RRPV694/aic_corpus_clip_backup` | EXACT |
| `data/aic_corpus/rows.jsonl` | Recycle Bin `$RRPV694/aic_corpus_clip_backup` | EXACT |
| `data/aic_corpus/meta.json` | Recycle Bin `$RRPV694/aic_corpus_clip_backup` | EXACT |
| `data/aic_corpus/objects.jsonl` | Recycle Bin `$RRPV694/aic_corpus_clip_backup` | EXACT |
| `data/aic_corpus_so400m_reshot/features.npy` | `AI Challenge/data/tmp_gap12` | EXACT |
| `data/aic_corpus_so400m_reshot/rows.jsonl` | `AI Challenge/data/tmp_gap12` | EXACT |
| `data/aic_corpus_so400m_reshot/meta.json` | `AI Challenge/data/tmp_gap12` | EXACT |

Đường dẫn đầy đủ của source arm1:

```text
C:/$Recycle.Bin/S-1-5-21-3939218747-1503474855-2622002996-1000/$RRPV694/aic_corpus_clip_backup
```

Không chấp nhận near-match. Trùng tên hay trùng size đều không đủ; điều kiện nhận
source là `SOURCE_SHA256 == EXPECTED_SHA256` **và** size khớp.

## 6. Durable archive — chọn đích

Kiểm kê ổ đĩa:

| DRIVE | FS | TOTAL_GIB | FREE_GIB | FREE_% | Physical |
|---|---|---:|---:|---:|---|
| `C:` | NTFS | 299.77 | 18.414 | 6.14 | Disk#0 UMIS RPJYJ1T24MLR1HWY |
| `D:` | NTFS | 652.15 | 270.159 | 41.43 | Disk#0 UMIS RPJYJ1T24MLR1HWY |

`D:` được chọn theo ưu tiên **B** (thư mục durable, không phải Temp, trên ổ đủ chỗ).
Ưu tiên **A** không khả dụng: máy chỉ có **một** physical disk, `D:` là volume riêng
trên cùng Disk#0.

`D:\` không phải reparse point, không phải cloud placeholder, không nằm trong Temp,
Recycle Bin, Git worktree hay recovery root.

```text
DURABLE_ARCHIVE_ROOT=D:/AIC_Authority_Archive/SearchV2_Phase2B_LockedInputs_2026-08-27
DURABLE_ARCHIVE_DRIVE=D:
DURABLE_ARCHIVE_FREE_GIB_BEFORE=270.159
DURABLE_ARCHIVE_FREE_GIB_AFTER=269.005
ARCHIVE_PAYLOAD_GIB=1.153
```

### Giới hạn độ bền — ghi rõ, không tô hồng

`D:` và `C:` **cùng một physical disk**. Archive này chống được **xóa logic**
(Storage Sense, dọn Recycle Bin, dọn Temp, xóa worktree) nhưng **không** chống được
hỏng ổ vật lý. Muốn bền thật sự vẫn cần một bản off-disk hoặc off-machine.

## 7. Cấu trúc archive

```text
D:/AIC_Authority_Archive/SearchV2_Phase2B_LockedInputs_2026-08-27/
├── README.txt                                           1,794 B
├── manifest/
│   ├── original_input_identity_manifest.json          341,500 B
│   └── durable_authority_manifest.json                  9,015 B
└── files/
    └── data/
        ├── aic_corpus/
        │   ├── features.npy                        363,153,536 B
        │   ├── rows.jsonl                           21,213,345 B
        │   ├── meta.json                                   321 B
        │   └── objects.jsonl                        15,417,436 B
        └── aic_corpus_so400m_reshot/
            ├── features.npy                        817,095,296 B
            ├── rows.jsonl                           21,213,880 B
            └── meta.json                                   424 B
```

Relative identity được giữ nguyên; bảy file **không** bị làm phẳng thành tên mơ hồ.

Bản copy locked manifest trong archive hash đúng bản gốc:

```text
manifest/original_input_identity_manifest.json
  sha256 = f603024b033aca77b905a55116b39b525c537b63d7500b5aa8cb01dc89481f46   (== locked)
manifest/durable_authority_manifest.json
  sha256 = a3af013ddccb7c8b72e7c39254b31de1c2d1060fb6be8721b0b0f79632c0e454
```

`durable_authority_manifest.json` ghi cho từng file: `logical_path`,
`original_source_path`, `source_size`, `source_sha256`, `archive_relative_path`,
`archive_size`, `archive_sha256`, `locked_manifest_expected_sha256`,
`verification_status`; kèm SHA của locked manifest, thời điểm tạo, filesystem đích
và policy copy-only. Không chứa credential.

## 8. Verify archive như một bản độc lập

Sau khi copy xong **toàn bộ**, các file trong archive được **mở đọc lại từ đĩa** và
băm lại bằng `FileStream` + `SHA256` (không tái dùng hash lúc copy):

```text
ARCHIVE_FILE_COUNT=7
ARCHIVE_EXACT_MATCH_COUNT=7
ARCHIVE_MISMATCH_COUNT=0
DURABLE_ARCHIVE_VERIFIED=true
```

Chỉ sau mốc này việc restore mới được bắt đầu.

## 9. Junction / reparse safety trước khi ghi

Từng thành phần đường dẫn recovery được phân giải trước khi ghi:

| Path | EXISTS | REPARSE |
|---|---|---|
| `…\Local\Temp` | True | False |
| `…\Temp\aic_p2b_latency_gov_20260827` | True | False |
| `…\aic_p2b_latency_gov_20260827\recovery` | True | False |
| `…\recovery\data` | True | False |
| `…\recovery\data\aic_corpus` | True | False |
| `…\recovery\data\aic_corpus_so400m_reshot` | **False** (bị xóa cả thư mục) | — |

Không có junction, symlink hay reparse point nào trong chuỗi. `FINAL_RESOLVED_TARGET`
của mọi path đều nằm trong recovery root đúng như dự định — không path nào phân giải
sang Recycle Bin, `tmp_gap12`, primary repo hay evidence root. Thư mục
`aic_corpus_so400m_reshot` được tạo mới trước khi ghi, và được kiểm tra lại là
thư mục thường.

## 10. Restore từ durable archive

Restore lấy nguồn từ **durable archive**, không lấy trực tiếp từ Recycle Bin hay
`tmp_gap12` — để chính archive được chứng minh là dùng được.

Quy trình cho từng file:

1. yêu cầu đích **vắng mặt**; nếu đã tồn tại thì hash — exact ⇒ coi như đã restore,
   lệch ⇒ STOP, không ghi đè;
2. copy từ archive sang file tạm `*.partial-restore` **cùng thư mục đích**;
3. verify SHA-256 + size của file tạm;
4. `File.Move` đổi tên nguyên tử vào đường dẫn cuối.

Không file authority nào bị xóa hay ghi đè.

```text
RESTORED  data/aic_corpus/features.npy                    363153536
RESTORED  data/aic_corpus/rows.jsonl                       21213345
RESTORED  data/aic_corpus/meta.json                              321
RESTORED  data/aic_corpus/objects.jsonl                    15417436
CREATED_DIR  …\recovery\data\aic_corpus_so400m_reshot
RESTORED  data/aic_corpus_so400m_reshot/features.npy      817095296
RESTORED  data/aic_corpus_so400m_reshot/rows.jsonl         21213880
RESTORED  data/aic_corpus_so400m_reshot/meta.json                424

RECOVERY_RESTORED_FILE_COUNT=7
ALREADY_PRESENT_EXACT=0
C_FREE_GIB_BEFORE_RESTORE=18.413
C_FREE_GIB_AFTER_RESTORE=17.260
```

## 11. Audit lại toàn bộ 881/881

Băm lại **cả 881** entry runtime, không chỉ bảy file vừa restore:

```text
LOCKED_RUNTIME_EXPECTED_COUNT=881
LOCKED_RUNTIME_EXACT_MATCH_COUNT_AFTER=881
LOCKED_RUNTIME_MISSING_COUNT_AFTER=0
LOCKED_RUNTIME_MISMATCH_COUNT_AFTER=0
LOCKED_RUNTIME_EXTRA_AUTHORITY_CONFLICT_COUNT=0
RECOVERY_881_OF_881_PASS=true
```

## 12. Model identity

```text
MODEL_EXPECTED_COUNT=21
MODEL_EXACT_MATCH_COUNT=21
MODEL_MISSING_COUNT=0
MODEL_MISMATCH_COUNT=0
MODEL_IDENTITY_PASS=true
```

Không tải lại, không tái sinh, không sửa model cache. Chỉ đọc và băm tại
`resolved_path` ghi trong locked manifest.

## 13. Source được giữ nguyên

```text
ORIGINAL_SOURCE_COUNT_AFTER=7
ORIGINAL_SOURCE_EXACT_MATCH_COUNT_AFTER=7
SOURCE_FILES_MOVED=false
SOURCE_FILES_DELETED=false
RECYCLE_BIN_CONTENT_MODIFIED=false
TMP_GAP12_CONTENT_MODIFIED=false
```

Đếm lại hai vùng source sau khi xong, khớp đúng snapshot trước phiên:

```text
RECYCLE_BIN_ARM1   entries=4  bytes=399,784,638   (kỳ vọng 4 / 399,784,638)
TMP_GAP12          entries=3  bytes=838,309,600   (kỳ vọng 3 / 838,309,600)
```

Archive được băm lại **lần nữa sau khi restore**:

```text
ARCHIVE_POST_RESTORE_EXACT_MATCH_COUNT=7
DURABLE_ARCHIVE_UNCHANGED=true
```

Mỗi file trong bảy file hiện tồn tại **ba bản exact độc lập**: source gốc, durable
archive trên `D:`, và recovery root.

## 14. Storage Sense

Chỉ đọc registry, không đổi bất kỳ thiết lập nào:

```text
STORAGE_SENSE_ENABLED=true            (01=1)
TEMP_CLEANUP_ENABLED=true             (04=1)
RECYCLE_BIN_CLEANUP_ENABLED=true      (08=1)
RECYCLE_BIN_RETENTION_DAYS=30         (256=30)
LOW_SPACE_CADENCE=0                   (2048=0)
STORAGE_SENSE_RUN=false
RECYCLE_BIN_EMPTIED=false
WINDOWS_SETTINGS_CHANGED=false
```

```text
RECYCLE_BIN_SINGLE_COPY_P0_RISK_RESOLVED=true
```

Lý do: bốn file arm1 không còn phụ thuộc **duy nhất** vào Recycle Bin. Đã tồn tại
bản exact thứ hai trên `D:` — nằm ngoài Recycle Bin, ngoài Temp, ngoài Git worktree.
Dù Recycle Bin bị dọn sau 30 ngày, authority vẫn còn.

## 15. Rủi ro còn lại

1. **Recovery root vẫn nằm trong `%TEMP%` và `TEMP_CLEANUP_ENABLED=true`.** Trạng
   thái 881/881 vừa khôi phục **có thể bị Storage Sense xóa lại** đúng như lần
   trước. Bản 881/881 này **không** phải là bản durable; bản durable là archive
   trên `D:`. Muốn recovery root bền, phải chuyển nó ra khỏi Temp hoặc loại trừ
   khỏi Storage Sense — cả hai đều nằm ngoài phạm vi phiên này.
2. **`D:` cùng physical disk với `C:`.** Chống xóa logic, không chống hỏng ổ. Nên
   có thêm một bản off-disk/off-machine.
3. `tmp_gap12` nằm trong primary repo (`data/` bị gitignore). Nếu ai đó dọn `data/`
   thì mất một source — nhưng archive `D:` vẫn giữ bản exact.
4. Storage Sense vẫn bật. Phiên này **không** tắt nó theo yêu cầu.

## 16. Thao tác bị cấm — không dùng

```text
SOURCE_FILES_MOVED=false
SOURCE_FILES_DELETED=false
RECYCLE_BIN_EMPTIED=false
STORAGE_SENSE_RUN=false
TEMP_CLEANED=false
TMP_GAP12_DELETED=false
RECOVERY_ROOT_DELETED=false
MISMATCHED_AUTHORITY_OVERWRITTEN=false
NEAR_MATCH_CORPUS_USED=false
LOCKED_MANIFEST_MODIFIED=false
MODELS_MODIFIED=false
PRODUCTION_CODE_CHANGED=false
TEST_CODE_CHANGED=false
PERFORMANCE_EVIDENCE_CHANGED=false
SEMANTIC_EVIDENCE_CHANGED=false
BENCHMARK_RERUN=false
PHASE3_STARTED=false
WORKTREE_CLEANUP_RUN=false
PREEXISTING_UNTRACKED_REPORTS_TOUCHED=false
GIT_CLEAN_RUN=false
RESET_HARD_RUN=false
STASH_RUN=false
REBASE_RUN=false
MERGE_RUN=false
FORCE_PUSH_USED=false
NEW_REMOTE_BRANCH_COUNT=0
USER_FILES_DELETED=false
```

`RECOVERY_ROOT_TOUCHED=true` — đúng theo mục tiêu: bảy file được **thêm vào**, không
file nào bị xóa hay ghi đè.

## 17. Next action

Authority đã bền và recovery đã exact 881/881. Việc tiếp theo:

1. Review độc lập durable archive và kết quả 881/881 này.
2. Sau đó mới xử lý rủi ro §15.1 (recovery root nằm trong Temp).
3. Chưa quay lại performance/Phase 3 cho tới khi hai việc trên xong.

```text
NEXT_ACTION=INDEPENDENT_REVIEW_OF_DURABLE_AUTHORITY_AND_881_OF_881_RECOVERY
```
