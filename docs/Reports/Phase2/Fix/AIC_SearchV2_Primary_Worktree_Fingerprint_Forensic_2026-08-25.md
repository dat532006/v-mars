# AIC Search V2 — Primary Worktree Fingerprint Forensic

Ngày forensic: 2026-08-25

## 1. Incident summary

BTC q16 TRAKE amendment và Human Authority Lock đã được tạo, test và freeze,
nhưng safety verdict bị giữ vì hai fingerprint của primary checkout khác nhau dù
HEAD và các count không đổi.

Forensic này xác định mismatch không phải content drift. Hai scan đã dùng cùng
nhãn method nhưng **không dùng cùng serializer**:

- BEFORE ghi mọi path không phải `Leaf` thành `"<MISSING>"`;
- AFTER ghi cùng lớp path thành `"MISSING"`.

Primary hiện có 1.589 untracked directory reparse/symlink path. Chỉ thay hai ký
tự `<` và `>` trên 1.589 record làm payload BEFORE dài hơn payload AFTER đúng
3.178 byte. Trên cùng một status/path/file-hash snapshot, hai serializer tạo
chính xác hai historical digest:

```text
BEFORE=<MISSING> -> 2bad3c44f347f0e5d6e7815319502c44ca6e10b145a16302c9c0ffe1e8e6094d
AFTER=MISSING   -> c0116cb0239162e98d013ae037057c4fde1380e21062c9dba4f6665d169a3de9
```

Đây không phải kết luận dựa riêng vào fingerprint mới hoặc các aggregate count.
Hai full serialized preimage đã được reconstruct độc lập và SHA-256 của chúng
khớp exact historical targets. Theo identity semantics SHA-256 mà project đang
dùng, recorded path/status/leaf-file-hash payload của BEFORE và AFTER giống
nhau; khác biệt duy nhất là sentinel serialization của non-leaf records.

```text
FORENSIC_CLASSIFICATION=CASE_A
PRIMARY_HISTORICAL_CONTENT_UNCHANGED_PROVEN=true
Q16_LOCK_SAFETY_HOLD=false
Q16_LOCK_SAFE_TO_USE_AS_NEXT_BASE=true
```

## 2. Exact q16 commit lineage and content integrity

```text
c7a8838f1b8ec118326b0326df1ce7de4ff1cfcb
-> 8798cb9b02cfd1cc66aed0f83c5414e7bf0104f8
-> 1d0e1b0385434000d7bce3b481479bd3059a5dd6
-> 66cb623dc85e76a60fb738b79e80880d4b294544
```

| Commit | Direct parent | Subject |
|---|---|---|
| `c7a8838f...` | `d5d6859f...` | `docs(aic): lock Search V2 Phase 0B authority` |
| `8798cb9b...` | `c7a8838f...` | `docs(aic): draft Phase 2B per-clue English authority` |
| `1d0e1b03...` | `8798cb9b...` | `fix(aic): apply BTC q16 TRAKE event count authority` |
| `66cb623d...` | `1d0e1b03...` | `docs(aic): lock BTC q16 TRAKE authority amendment` |

Git-object verification:

| Artifact | Bytes | SHA-256 | Result |
|---|---:|---|---|
| `data/eval/aic_btc_trake_authority_amendments_v1.json` at `1d0e1b03...` | 1.384 | `eb3b328e39bab4fa84a301e20dd4a99721044c06aafa4f9c0f221da65faa386a` | MATCH |
| `docs/Plans/AIC_SearchV2_BTC_Q16_TRAKE_Authority_Lock_2026-08-25.md` at `66cb623d...` | 9.078 | `519dbd4b461af55e59a8f1797a438dca34570510ac9a0e07f69175937877b1c3` | MATCH |

Authority artifact canonical digest, recomputed after removing only
`canonical_digest`, is
`8f16bd451d49fe8020809d50c376711498cf8bb757415c6d56b9063780ac16fe`.
The four Per-Clue English draft artifacts have no diff from `8798cb9b...` to
`66cb623d...`.

The q16 lock record and the q16 session evidence preserve the successful test
matrix (`14 passed` targeted q16, `102 passed, 10 subtests passed` freeze/pack/
final-validator, and `1701 passed, 7 skipped, 407 subtests passed` full backend).
Tests were not rerun in this docs-only forensic session.

```text
Q16_CONTENT_INTEGRITY_VALID=true
Q16_GIT_LINEAGE_VALID=true
Q16_AUTHORITY_CONTENT_VALID=true
Q16_TEST_EVIDENCE_VALID=true
Q16_HUMAN_LOCK_CONTENT_VALID=true
```

## 3. Original BEFORE/AFTER facts

```text
HISTORICAL_PRIMARY_BRANCH=Cuong/aic-prelim-r1
HISTORICAL_PRIMARY_HEAD_BEFORE=0cf6576e2241d882acd00d087f3be88281dbbe75
HISTORICAL_PRIMARY_HEAD_AFTER=0cf6576e2241d882acd00d087f3be88281dbbe75
HISTORICAL_TRACKED_DIRTY_COUNT_BEFORE=2
HISTORICAL_TRACKED_DIRTY_COUNT_AFTER=2
HISTORICAL_UNTRACKED_COUNT_BEFORE=9214
HISTORICAL_UNTRACKED_COUNT_AFTER=9214
HISTORICAL_FINGERPRINT_BEFORE=2bad3c44f347f0e5d6e7815319502c44ca6e10b145a16302c9c0ffe1e8e6094d
HISTORICAL_FINGERPRINT_AFTER=c0116cb0239162e98d013ae037057c4fde1380e21062c9dba4f6665d169a3de9
```

The original q16 task explicitly required “Fingerprint before and after using
the exact same method.” The implementation violated that requirement at the
non-leaf sentinel.

## 4. Exact original fingerprint procedure

The implementation was an inline PowerShell command preserved in the q16 Codex
session JSONL, not a repository script.

Common steps in both scans:

```powershell
$status = @(git status --porcelain=v2 --branch --untracked-files=all)
$tracked = @(git diff --name-only)
$cached = @(git diff --cached --name-only)
$untracked = @(git ls-files --others --exclude-standard)
$paths = @($tracked + $cached + $untracked | Sort-Object -Unique)
```

For each path, `Test-Path -PathType Leaf` selected SHA-256 hashing through
`Get-FileHash`. BEFORE used:

```powershell
$rows.Add("$path`t<MISSING>")
```

AFTER used:

```powershell
$rows.Add("$path`tMISSING")
```

Both then constructed:

```text
join(LF, raw textual porcelain-v2 status lines)
+ LF + --FILES-- + LF
+ join(LF, path TAB sha256-or-sentinel rows)
```

and SHA-256 hashed the UTF-8 bytes of that string.

Exact schema fields:

```text
ORIGINAL_FINGERPRINT_IMPLEMENTATION=INLINE_POWERSHELL_IN_Q16_SESSION_JSONL
ORIGINAL_FINGERPRINT_COMMAND=SESSION_LINES_64_65_BEFORE_AND_608_612_AFTER
ORIGINAL_FINGERPRINT_SCHEMA=HISTORICAL_NONCANONICAL
ORIGINAL_ENUMERATION_SOURCE=git_status_porcelain_v2_text_plus_git_diff_name_only_plus_git_diff_cached_name_only_plus_git_ls_files_others
ORIGINAL_PATH_ORDERING=POWERSHELL_SORT_OBJECT_UNIQUE; HISTORICAL_COMPARER_CULTURE_NOT_RECORDED
ORIGINAL_PATH_ENCODING=GIT_NATIVE_OUTPUT_TO_DOTNET_STRING_THEN_UTF8_AGGREGATE; HISTORICAL_NATIVE_DECODER_NOT_RECORDED
ORIGINAL_RECORD_SEPARATOR=LF
ORIGINAL_STATUS_SERIALIZATION=RAW_NON_Z_GIT_STATUS_TEXT_IN_GIT_OUTPUT_ORDER
ORIGINAL_FILE_HASH_ALGORITHM=SHA256_EXACT_WORKING_COPY_BYTES_FOR_LEAF_PATHS
ORIGINAL_DIRECTORY_HANDLING=NON_LEAF_SENTINEL; BEFORE_<MISSING>; AFTER_MISSING
ORIGINAL_SYMLINK_HANDLING=LEAF_SYMLINK_FOLLOWS_GET_FILE_HASH; DIRECTORY_REPARSE_PATH_USES_NON_LEAF_SENTINEL
ORIGINAL_MISSING_FILE_HANDLING=SAME_SENTINEL_AS_NON_LEAF_DIRECTORY
ORIGINAL_RACE_DETECTION=NONE
ORIGINAL_INCLUDED_METADATA=BRANCH_OID_HEAD_UPSTREAM_AB_AND_PORCELAIN_STATUS_FIELDS
ORIGINAL_EXCLUDED_METADATA=FILE_SIZE_MTIME_OBJECT_TYPE_TIMESTAMP_ABSOLUTE_ROOT_AND_STDERR_WARNING_TEXT
```

The current replay runtime is PowerShell 7.6.4, culture `en-US`, and UTF-8 native
output. Those runtime values are current diagnostics, not retroactively asserted
as separately recorded historical metadata.

## 5. Historical evidence inventory

### Surviving original evidence

| Path | Role | SHA-256 | Bytes | Records | Context | Trust |
|---|---|---|---:|---:|---|---|
| `C:/Users/Admin/.codex/sessions/2026/08/25/rollout-2026-08-25T13-00-54-01a03781-e319-7870-82b5-99277545f270.jsonl` | BEFORE + AFTER | `3cdeda57aef395a43f44bbd62bd23841dd8d2e1e8c5d0bb68b78c3a759c2b1fb` | 5.993.625 | 723 JSONL | Exact commands, outputs, timestamps, q16 write-path evidence | HIGH |
| `C:/Users/Admin/.codex/attachments/5cca52f7-a434-4dba-bedb-d7fb175b93a8/pasted-text.txt` | Policy context | `8a91cb81664f84404de44eaf61e257b1b10ad77819b65e5e45e27bd12753de7c` | 41.826 | 1.897 lines | Original q16 task requiring same method before/after | HIGH |

No original standalone BEFORE or AFTER per-path manifest survived. The session
does preserve both exact serializers and both historical digests.

### Independently reconstructed digest-bound inputs

All paths below are under
`runs/forensics/primary_fingerprint_20260825_01a037bf/` in the isolated forensic
worktree.

| Artifact | Role | SHA-256 | Bytes | Records |
|---|---|---|---:|---:|
| `original_before_reconstructed_payload.utf8` | BEFORE exact preimage | `2bad3c44f347f0e5d6e7815319502c44ca6e10b145a16302c9c0ffe1e8e6094d` | 2.320.116 | 18.437 lines |
| `original_after_reconstructed_payload.utf8` | AFTER exact preimage | `c0116cb0239162e98d013ae037057c4fde1380e21062c9dba4f6665d169a3de9` | 2.316.938 | 18.437 lines |
| `original_identity_rows.tsv` | Shared semantic path/file identity rows | `cc9e830bdc5dca0e24c7d805adcdee54ce9c73acb0ccb712af3fc8d7f4d505da` | 1.443.018 | 9.216 |
| `original_nonleaf_paths.txt` | Full affected non-leaf path list | `9e80861e5829ceaffa18f31fe66c2f4e141c6e6e54cad49f8ba31548502baf74` | 134.721 | 1.589 |

These are current-generated reconstruction artifacts, not falsely labeled as
original saved manifests. Their evidentiary force is the exact SHA-256 preimage
match to both historical targets, combined with the preserved exact serializers.

## 6. Historical evidence level

```text
HISTORICAL_EVIDENCE_LEVEL=A
HISTORICAL_BEFORE_PER_PATH_MANIFEST_AVAILABLE=false
HISTORICAL_AFTER_PER_PATH_MANIFEST_AVAILABLE=false
```

Level A is assigned because exact full serialized inputs sufficient for
independent reconstruction have been recovered and reproduce both historical
SHA-256 values exactly. This is stronger than a fresh stable digest or unchanged
counts. The two original standalone manifests remain unavailable, and that fact
is preserved explicitly.

This conclusion uses the same SHA-256 identity assumption used throughout the
project. It does not claim the original sequential scan was atomic.

## 7. Historical per-path reconciliation

The same reconstructed semantic identity rows feed both serializers:

```text
BEFORE_PATH_COUNT=9216
AFTER_PATH_COUNT=9216
ADDED_PATH_COUNT=0
REMOVED_PATH_COUNT=0
CONTENT_CHANGED_PATH_COUNT=0
STATUS_CHANGED_PATH_COUNT=0
TYPE_CHANGED_PATH_COUNT=0
UNCHANGED_PATH_COUNT=9216
HISTORICAL_PER_PATH_CONTENT_IDENTICAL=true
CHANGED_PATHS=NONE
SERIALIZATION_ONLY_PATH_COUNT=1589
```

Breakdown: 7.627 leaf files have exact SHA-256 identities; 1.589 non-leaf
directory reparse/symlink entries have identical path, status, and non-leaf
classification. The old method did not hash link-target bytes. The complete
1.589-path list is preserved in `original_nonleaf_paths.txt`; there is no hidden
or truncated semantic changed-path list because semantic changed paths are zero.

## 8. Original-method reproducibility

Five read-only repeats produced identical results:

```text
ORIGINAL_METHOD_REPEAT_COUNT=5
BEFORE_TOKEN_DIGEST_1_5=2bad3c44f347f0e5d6e7815319502c44ca6e10b145a16302c9c0ffe1e8e6094d
AFTER_TOKEN_DIGEST_1_5=c0116cb0239162e98d013ae037057c4fde1380e21062c9dba4f6665d169a3de9
STATUS_DIGEST_1_5=792c2c7aa830d5a9f5b1489254a77ca5ae14ce28a8f782f0b61e19b73695c9d3
PATH_SET_DIGEST_1_5=c84377710d44fa885ebe55276716f0471f636c818dde70893c6ad590d62497bc
IDENTITY_ROWS_DIGEST_1_5=cc9e830bdc5dca0e24c7d805adcdee54ce9c73acb0ccb712af3fc8d7f4d505da
ORIGINAL_METHOD_NONDETERMINISTIC=false
```

The defect is not unstable traversal in these repeats. The exact root cause is
schema/serializer drift between BEFORE and AFTER under one unchanged method
label. `Sort-Object -Unique` made the hash rows stable in the observed runs; raw
status order also remained stable.

Minimal deterministic demonstration:

```text
same status digest          = 792c2c7a...
same path-set digest        = c8437771...
same identity-rows digest   = cc9e830b...
same affected path count    = 1589
only sentinel changes       = <MISSING> -> MISSING
aggregate SHA changes       = 2bad3c44... -> c0116cb0...
payload byte delta          = 1589 * 2 = 3178
```

```text
FINGERPRINT_METHOD_DEFECT_PROVEN=true
ORIGINAL_FINGERPRINT_DEFECT=NON_LEAF_SENTINEL_SCHEMA_DRIFT
RECOMMENDED_FUTURE_FINGERPRINT_SCHEMA=PRIMARY_WORKTREE_FINGERPRINT_V2
```

## 9. Racy-file and session-window analysis

Canonical V2 performs `lstat before -> hash/read identity -> lstat after`, then
recaptures porcelain-v2 status/path records. Across all three accepted scans:

```text
CURRENT_SCAN_RACY_FILE_COUNT=0
CURRENT_SCAN_RACY_PATHS=NONE
CURRENT_PATH_SET_STABLE=true
```

The q16 session window is known from outer JSONL timestamps:

```text
Q16_SESSION_START_UTC=2026-08-25T06:00:56.075Z
Q16_SESSION_END_UTC=2026-08-25T06:43:51.370Z
Q16_SESSION_TIME_WINDOW_KNOWN=true
FILES_WITH_METADATA_CHANGE_IN_WINDOW=NONE_AMONG_9216_FINGERPRINT_SCOPED_PATHS
```

Metadata timing is supporting evidence only. It is not used as content proof.

## 10. Canonical Fingerprint V2

`PRIMARY_WORKTREE_FINGERPRINT_V2` is forensic evidence, not a production policy
change. Its semantic object contains schema/version, exact HEAD, branch, and one
record per dirty tracked or untracked porcelain-v2 entry.

Rules implemented in this forensic:

1. Capture `git status --porcelain=v2 -z --branch --untracked-files=all` as bytes.
2. Parse record types `1`, `2`, `u`, and `?` structurally.
3. Decode repository-relative Git path bytes as strict UTF-8; also preserve their
   exact UTF-8 hex.
4. Hash exact regular-file bytes with SHA-256. For symlink/reparse entries, hash
   the exact `os.readlink` target bytes and label the content basis. Non-file
   directories receive explicit type and null byte-stream fields.
5. Record status, object type, byte size, content SHA-256, relevant Git modes and
   blob identities.
6. Sort by exact path bytes, then stable entry/status fields.
7. Serialize UTF-8 canonical JSON with `ensure_ascii=false`, `sort_keys=true`,
   compact separators, `allow_nan=false`, and no trailing newline.
8. Exclude timestamp, mtime, absolute worktree root, traversal order, upstream
   divergence, and logging text from the semantic aggregate.
9. Reject a snapshot if HEAD, branch, raw status, path/status set, type, size,
   mtime_ns, or existence changes during the scan.

```text
PRIMARY_WORKTREE_FINGERPRINT_V2_SCHEMA=PRIMARY_WORKTREE_FINGERPRINT_V2_VERSION_2
PRIMARY_WORKTREE_FINGERPRINT_V2=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
```

## 11. V2 repeat evidence

```text
V2_REPEAT_COUNT=3
V2_DIGEST_1=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
V2_DIGEST_2=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
V2_DIGEST_3=c4b2b760c64665421ee810f3e7f4b62b267d923c962f2b0ffcb617edf2813bea
V2_ALL_EQUAL=true
V2_RECORD_COUNT=9216
V2_FILE_COUNT=7627
V2_SYMLINK_REPARSE_COUNT=1589
```

`v2_snapshot_1.json`, `v2_snapshot_2.json`, and `v2_snapshot_3.json` are each
5.786.917 bytes and byte-identical with SHA-256
`89d3ad980e79b6c4d966b0013ac6817e9cf590435a970eec9b70cd64fb6104c2`.
The raw `-z` status bytes were stable with SHA-256
`c234b2681dcb6dc0d186f47cc26266ab0db57d2a36e118325579646a9946bdb0`.

This proves the new method is stable now. Historical equality is established
separately through the exact old-payload preimage reconciliation above.

## 12. q16-session primary-write audit

The session created and used the isolated worktree
`C:/Users/Admin/Code/AI Challenge-search-v2-q16-trake-authority`. All patches,
formatting, tests, generated q16 artifacts, removals of two debug run directories,
and commits targeted that isolated worktree or external temp directories.

Primary absolute paths were used read-only for:

- the original/final fingerprint and later diagnostics;
- the q16 source under `docs/De_Thi/...`;
- the existing `.venv` Python executable;
- existence/config checks and preflight inputs.

No command copied a generated file into primary, used primary as an output root,
or patched/deleted/restored a primary working-tree path.

There were shared Git metadata writes:

- `git worktree add -b codex/search-v2-q16-trake-authority ... 8798cb9...` was
  launched with `workdir=primary`;
- commits in the linked worktree necessarily wrote objects/refs in the shared
  common Git directory.

These are classified as FOUND because the audit question explicitly includes
Git writes. They are not primary working-tree content writes and `.git` is not
enumerated by either original fingerprint input. They therefore cannot explain
the 1.589-row sentinel delta.

```text
Q16_SESSION_PRIMARY_WRITE_EVIDENCE=FOUND
Q16_SESSION_PRIMARY_WRITE_DETAILS=SHARED_GIT_METADATA_ONLY; NO_PRIMARY_WORKTREE_CONTENT_WRITE_FOUND
```

## 13. Root-cause classification

```text
FORENSIC_CLASSIFICATION=CASE_A
FORENSIC_CLASSIFICATION_DETAIL=EXACT_HISTORICAL_CONTENT_IDENTICAL_FINGERPRINT_METHOD_DEFECT
```

CASE_A applies because:

- both exact historical serializer commands and target digests survive;
- full serialized preimages were independently reconstructed;
- both preimages reproduce their historical digest exactly;
- the semantic path/status/leaf-file-hash identities are identical;
- the aggregate mismatch is explained entirely and deterministically by
  `"<MISSING>"` versus `"MISSING"` on 1.589 non-leaf records.

No real primary content drift path was identified.

## 14. What is proven

- Exact q16 lineage and frozen authority/lock Git-object identities are valid.
- The historical fingerprint commands were not the same serializer.
- The reconstructed BEFORE and AFTER payloads match both historical SHA-256
  targets exactly.
- The recorded 9.216 path/status identities and 7.627 leaf-file hashes are the
  same; semantic added/removed/content/status/type changed counts are zero.
- The historical aggregate mismatch is caused by the non-leaf sentinel change.
- Five repeats of each old serializer are stable on the current state.
- Three V2 snapshots are byte-identical, path-stable, and race-free now.
- No q16 command wrote a primary working-tree content path.

## 15. What is not proven

- The old scan was not atomic; it had no historical stat-before/stat-after or
  end-of-scan status recapture.
- The old schema did not hash link-target bytes for its 1.589 non-leaf reparse
  entries. It proves their path/status/non-leaf classification, not historical
  link-target byte identity.
- Current V2 stability is not presented as the sole proof of historical equality.
- No claim is made that every external process was absent during the q16 window.
- The known JSONL checkout EOL issue is not used to explain this mismatch.

These limitations do not alter the exact aggregate root cause or reveal any
content-drift path.

## 16. q16 content-validity conclusion

```text
Q16_AUTHORITY_CONTENT_VALID=true
Q16_TEST_EVIDENCE_VALID=true
Q16_HUMAN_LOCK_CONTENT_VALID=true
Q16_GIT_LINEAGE_VALID=true
```

The fingerprint incident concerns the safety measurement procedure, not q16
semantics. Official authority remains `n_events=3`; exactly 3 frame IDs pass and
2/4 frame IDs fail. Historical `4` remains preserved, not rewritten.

## 17. Safety-base and Working State conclusion

```text
PRIMARY_WORKTREE_FINGERPRINT_FORENSIC_STATUS=RECONCILED
PRIMARY_WORKTREE_FINGERPRINT_ROOT_CAUSE=FINGERPRINT_METHOD_DEFECT
PRIMARY_HISTORICAL_CONTENT_UNCHANGED_PROVEN=true
Q16_LOCK_SAFETY_HOLD=false
Q16_LOCK_SAFE_TO_USE_AS_NEXT_BASE=true
REMAINING_BLOCKER_COUNT=1
REMAINING_BLOCKER=CURRENT_YEAR_CANDIDATE_TRANSLATION_SET_INCOMPLETE
CURRENT_ACTIVE_PHASE=PHASE_2B_PER_CLUE_ENGLISH_AUTHORITY_REMEDIATION
NEXT_ACTION=REMEDIATE_PHASE2B_PER_CLUE_ENGLISH_CANDIDATE_TRANSLATIONS_41_41
```

All Phase 2B readiness and runtime gates remain false. This report does not run
translation inference, begin English Human Review, or start Phase 2B.

## 18. Recommended next action

Create the single docs-only checkpoint for this report and Working State. In the
next separately authorized session, base exactly on that checkpoint, verify the
q16 lock and this reconciliation, then remediate exactly 41/41 Per-Clue English
candidate translations while reusing the existing `100/100 PASS` determinism
evidence. Stop for Human Review.

```text
RECOMMENDATION=READY_FOR_PER_CLUE_ENGLISH_REMEDIATION
BLOCKER_COUNT=0
P0_COUNT=0
P1_COUNT=0
P2_COUNT=1
P2_DETAIL=CHECKOUT_EOL_HYGIENE_FOR_HASHED_JSONL
TRANSLATION_INFERENCE_EXECUTED=false
RETRIEVAL_EXECUTED=false
OCR_EXECUTED=false
ASR_EXECUTED=false
PUSHED=false
MERGED=false
```
