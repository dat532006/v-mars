# AIC Search V2 — Phase 2B Recovery-File Disappearance — Filesystem Safety Forensics

Date: `2026-08-27`
Companion to: `AIC_SearchV2_Phase2B_PostRemediation_Performance_Evidence_Independent_Review_2026-08-27.md`
Scope: forensics only. **Nothing was restored, copied, moved, deleted, quarantined or cleaned.**
No junction was altered, no Recycle Bin emptied, no worktree pruned, no `data/tmp_gap12`
touched. Every action below was a read, a hash, or a metadata query.

---

## 1. What happened, in one paragraph

Between **18:15:40** and **18:15:41** on 2026-08-27, seven load-bearing files — the entire
arm1 CLIP corpus, the object index, and the entire so400m-reshot corpus — were permanently
deleted from the Phase 2B recovery root inside `%LOCALAPPDATA%\Temp`. They were **not** deleted
by the runtime, the harness, an agent, or a person. **Windows Storage Sense triggered at
18:15:37** — three seconds earlier — on a `C:` volume that stands at **4.88 % free**, and
removed the largest content in `%TEMP%` (about 1 238 MiB). The deletion bypassed the Recycle
Bin entirely. It occurred **56.6 seconds after the ON measurement process exited** and
**11 minutes 6 seconds after OFF exited**, so it could not and did not affect any measured
number. All seven files remain byte-recoverable from verified sources. However, four of them
now survive in exactly one place — inside the Recycle Bin — which the same Storage Sense policy
is configured to purge on a 30-day schedule.

---

## 2. The seven files

Recovery root: `C:\Users\Admin\AppData\Local\Temp\aic_p2b_latency_gov_20260827\recovery`

| # | Logical locked path | Bytes | SHA-256 | Role |
|---|---|---:|---|---|
| 1 | `data/aic_corpus/features.npy` | 363 153 536 | `b906a7ecf47c42ca3fb725bde5b4dfdc2f6d79140e90ba102c639c2fb17fb933` | CORPUS (arm1) |
| 2 | `data/aic_corpus/rows.jsonl` | 21 213 345 | `debaed2ab0c2d30e2b59dee63bd9bc6a9d9373946ac1f17b711026dbf2170f4c` | CORPUS (arm1) |
| 3 | `data/aic_corpus/meta.json` | 321 | `7de7d256c48557648fc1597e7cf3ad55e16f77c10c650a41b8d4d0408b43ba3a` | CORPUS (arm1) |
| 4 | `data/aic_corpus/objects.jsonl` | 15 417 436 | `67d17af839460bd75ff82e2ac879c3e11f05ab970ad84eea5d9940007feb28d5` | OBJECT_INDEX |
| 5 | `data/aic_corpus_so400m_reshot/features.npy` | 817 095 296 | `34c698e0ed4f9eb8374bd305a984e4661d6778134fe7e153d325c4cfcac9686f` | CORPUS (so400m) |
| 6 | `data/aic_corpus_so400m_reshot/rows.jsonl` | 21 213 880 | `0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532` | CORPUS (so400m) |
| 7 | `data/aic_corpus_so400m_reshot/meta.json` | 424 | `3f6394dd5dc1a5965579b5781efee055764caa21555d42efc7605fb19533c12a` | CORPUS (so400m) |

Total deleted: **1 238 093 238 bytes ≈ 1 180.7 MiB** of file content.

**What survived, and why it matters forensically:**

* `data/aic_corpus/objects.meta.json` (133 B) — the sole survivor in that directory.
* `data/aic_corpus_so400m_reshot/` — **removed as a whole directory**, not emptied.
* `data/media-info-aic25-b1/media-info/` — all 873 JSON files intact, directory
  `LastWriteTime` still 11:28:25, i.e. never modified.
* All 21 model files under `D:\hf-cache` — on a different volume, unaffected.

Independent recount of the full locked-input set from `environment_before_on.json`:

```text
REQUIRED=881    RECORDED_MATCH_BEFORE_ON=881
NOW_PRESENT_AND_EXACT=874
NOW_ABSENT=7
NOW_PRESENT_BUT_HASH_MISMATCH=0
```

The 874 survivors were re-hashed and every one still matches its locked digest. Nothing was
corrupted; seven things are simply gone.

---

## 3. Timeline, bounded to four seconds

NTFS updates a directory's `LastWriteTime` when an entry is added or removed, which dates the
deletion directly rather than by inference.

```text
2026-08-27 11:28:25   recovery\ and recovery\data\ created
2026-08-27 11:28:48   recovery\data\aic_corpus\ created
2026-08-27 11:29:20   objects.meta.json written (the DETERMINISTIC_RECONSTRUCTION asset)
2026-08-27 11:51-11:58 recovery_ledger.json written; recovery verified

2026-08-27 17:56:32   measurement worktree created
2026-08-27 17:56:34   three junctions established (aic_corpus, aic_corpus_so400m_reshot, media-info)
2026-08-27 17:58:58   pre-OFF locked-input audit: 881/881 exact  <- all seven hashed here
2026-08-27 17:59:07   OFF process starts
2026-08-27 18:04:34   OFF process exits, code 0
2026-08-27 18:05:44   pre-ON locked-input audit: 881/881 exact   <- all seven hashed again
2026-08-27 18:05:54   ON process starts
2026-08-27 18:14:40   ON artifacts fully written
2026-08-27 18:14:43   ON process exits, code 0
2026-08-27 18:15:03   after-ON primary V2 scan starts
2026-08-27 18:15:15   after-ON primary V2 scan completes, digest unchanged

2026-08-27 18:15:37   *** StoragePoliciesLastTrigger — Windows Storage Sense fires ***
2026-08-27 18:15:40   *** recovery\data\aic_corpus       LastWriteTime — 4 files removed ***
2026-08-27 18:15:41   *** recovery\data                  LastWriteTime — so400m dir removed ***

2026-08-27 ~18:19     post-ON junction audit observes 874/881
2026-08-27 18:19:48   objects.meta.json LastAccessTime — that audit reading the survivor
2026-08-27 18:23:42   SilentCleanup scheduled task LastRunTime (result 2147946720, unsuccessful)
```

```text
LAST_CONFIRMED_PRESENT_TIMESTAMP=2026-08-27T18:05:44+0700
FIRST_CONFIRMED_MISSING_TIMESTAMP=2026-08-27T18:15:40+0700
MISSING_WINDOW_START=2026-08-27T18:15:37+0700
MISSING_WINDOW_END=2026-08-27T18:15:41+0700
DISAPPEARANCE_OCCURED_AFTER_PRE_ON_AUDIT=true
DISAPPEARANCE_OCCURED_AFTER_ON_PROCESS_EXIT=true   (+56.6 s)
DISAPPEARANCE_OCCURED_AFTER_AFTER_ON_PRIMARY_SCAN=true (+25 s)
```

---

## 4. Cause: ruling candidates in and out

### 4.1 The harness — ruled out

`canonical_promotion_measure.py` (1 127 lines, SHA-256 `e4250ef9…`, byte-identical before and
after the run) was searched for every deletion primitive: `unlink`, `remove`, `rmtree`,
`delete`, `cleanup`, `TemporaryDirectory`, `NamedTemporaryFile`, `shutil`, `os.replace`,
`Path.replace`, `rmdir`.

```text
matches in canonical_promotion_measure.py            : 0
matches in audit_locked_inputs_and_environment.py    : 0
HARNESS_DELETE_PATH_FOUND=false
```

Neither file imports `shutil` or `tempfile` at all. There is no code path by which the harness
could delete anything.

### 4.2 The runtime — ruled out

The backend contains exactly three deletion sites:

```text
backend/aic/atomic_io.py:40           os.replace(temp_path, path)
backend/aic/atomic_io.py:47           temp_path.unlink()
backend/aic/query_embeddings.py:254   staged_features.unlink(missing_ok=True)
backend/aic/query_embeddings.py:255   staged_meta.unlink(missing_ok=True)
```

`atomic_io` operates only on a `tempfile.mkstemp` sibling it created in the destination
directory, and unlinks it only on a failed write. The `query_embeddings` pair belongs to a
*writer* (`scripts/aic_precompute_queries.py`), not to the search route, and targets
dot-prefixed staged files (`.{FEATURES_NAME}.tmp.npy`, `.{META_NAME}.tmp`) inside a
query-embedding output directory. None can name a corpus file.

Corroborating evidence that no such code ran: the measurement worktree's
`data/query_embeddings/` still carries its original 17:56:32 timestamps.

```text
RUNTIME_DELETE_PATH_FOUND=false
```

### 4.3 Did anything write to the measurement worktree at all?

Every file in `C:\Users\Admin\Code\AI Challenge-search-v2-postrem-performance-20260827T175632`
with `LastWriteTime > 17:57` was enumerated. **All 44 results are `__pycache__/*.pyc`**, written
17:59:08–18:00:41 during module import — ending with `trake.cpython-314.pyc` at 18:00:41,
exactly when q16 TRAKE first ran in the OFF warmup.

No source file, no data file, no junction, no `.git` object was modified. The worktree was
read-only in every sense that matters.

### 4.4 Junction-follow deletion — ruled out as the vector

All three junctions survive, unmodified, with `LastWriteTime` 17:56:34.98x, still resolving to
the recovery root:

```text
data\aic_corpus                -> …\aic_p2b_latency_gov_20260827\recovery\data\aic_corpus
data\aic_corpus_so400m_reshot  -> …\aic_p2b_latency_gov_20260827\recovery\data\aic_corpus_so400m_reshot
data\media-info-aic25-b1       -> …\aic_p2b_latency_gov_20260827\recovery\data\media-info-aic25-b1
```

```text
JUNCTION_FOLLOW_DELETE_RISK=not the vector in this incident
```

The decisive point: **the recovery root is itself inside `%LOCALAPPDATA%\Temp`**. Anything
cleaning `%TEMP%` reaches those files directly, with no junction traversal required. The
junctions explain how the *runtime* saw the files; they do not explain the deletion. Note also
that `media-info-aic25-b1` — reachable through an identical junction — was untouched, which is
inconsistent with any junction-following recursive delete.

The generic risk nevertheless remains real for future work and is recorded here: a junction
inside a git worktree makes `git clean -xdf`, `git worktree remove`, or any recursive delete in
that worktree capable of destroying the external target. That did not happen this time.

### 4.5 Antivirus / quarantine — ruled out

`Microsoft-Windows-Windows Defender/Operational`, 18:10–18:25:

```text
1006/1007 (malware found)      : none
1116/1117 (detection / action) : none
quarantine events              : none
1000 @ 18:19:09  scan started   (Quick Scan, trigger "Scheduled maintenance")
1002 @ 18:19:09  scan STOPPED   ("skipped because the last successful scan was within 7 days")
2000 @ 18:20:11  security intelligence update 1.457.350.0 -> 1.457.362.0
5007 @ 18:20:12  configuration change notices
```

Every entry postdates the deletion, and the only scan attempted was immediately skipped.

```text
ANTIVIRUS_QUARANTINE_EVIDENCE=none
```

### 4.6 A person or an agent — ruled out

No file was created anywhere under `%LOCALAPPDATA%\Temp` between **18:15:15.55** and
**18:17:50.84**, so no script was staged and executed in the window. No transcript under
`C:\Users\Admin\.claude\projects` was written between 18:12 and 18:20, and no `.codex` or
roaming-profile agent file either. The measurement report's statement that no delete, move,
clean, restore, overwrite, reset, stash, cache purge or Recycle Bin operation was issued is
consistent with every artefact examined here.

### 4.7 Windows Storage Sense — the cause

```text
HKCU:\Software\Microsoft\Windows\CurrentVersion\StorageSense\Parameters\StoragePolicy
  01   = 1     Storage Sense ENABLED
  04   = 1     temporary-file cleanup ENABLED
  08   = 1     Recycle Bin cleanup ENABLED
  128  = 30    Downloads retention (days)
  256  = 30    Recycle Bin retention (days)
  StoragePoliciesLastTrigger = 2026-08-27 18:15:37   (FILETIME 134323029374504083)
  StoragePoliciesLastFailure = 2026-08-27 10:26:06
```

```text
Volume C:   299.77 GB total   14.62 GB free   4.88 % free
Volume D:   652.15 GB total  270.17 GB free  41.43 % free
```

The evidence chain:

1. **Timing.** Storage Sense triggered at 18:15:37. The two directory modifications are at
   18:15:40 and 18:15:41 — a three- and four-second gap. Nothing else on this machine is
   recorded as active in that interval.
2. **Trigger condition.** `C:` at 4.88 % free is the low-disk state in which Windows runs
   Storage Sense *automatically*, rather than waiting for its 30-day schedule. This also
   explains why cleanup fired at an arbitrary time of day.
3. **Target selection.** The deleted set is the largest content in `%LOCALAPPDATA%\Temp`,
   dominated by two `features.npy` files of 817 MB and 363 MB; the operation freed about
   1 181 MiB. Small survivors (133 B, and 873 files of about 2.6 KB) are consistent with a
   space-driven pass.
4. **Deletion semantics.** Storage Sense deletes permanently and does not route through the
   Recycle Bin. A length-based search of the entire Recycle Bin found **no entry created after
   18:00 on 2026-08-27** — consistent, and inconsistent with a user or Explorer deletion.
5. **`SilentCleanup` is not the actor.** That task's `LastRunTime` is 18:23:42 with
   `LastTaskResult = 2147946720` (unsuccessful) — eight minutes after the fact. The 18:15:37
   policy trigger is the operative event.

```text
OS_EXTERNAL_DELETION_EVIDENCE=strong
CAUSE_CLASSIFICATION=OS_EXTERNAL
CAUSE_DETAIL=Windows Storage Sense low-disk-space automatic cleanup of %LOCALAPPDATA%\Temp
CAUSE_CONFIDENCE=HIGH
```

### 4.8 One detail this forensics does not claim to explain

`objects.meta.json` (133 B) survived in `aic_corpus` while `meta.json` (321 B) in the same
directory, of the same age, did not. The two differ in provenance — the recovery ledger records
`objects.meta.json` as the only `DETERMINISTIC_RECONSTRUCTION` asset, every other file being a
copy from an external source — and the surviving/deleted split happens to fall exactly along
that line. **No artefact establishes that Storage Sense used provenance as a criterion**, and
this report will not assert a mechanism the evidence does not show. The observation is recorded
because it is a striking coincidence, not because it is explained. It does not weaken the
conclusion: six of the seven deletions have no competing explanation and the timing correlation
is decisive.

---

## 5. Impact on the completed measurement: none, and this is provable

```text
MISSING_FILES_COULD_HAVE_AFFECTED_OFF=false
MISSING_FILES_COULD_HAVE_AFFECTED_ON=false
MEASUREMENT_NUMERIC_VALIDITY_IMPACT=NONE
```

**Ordering.** Both pre-mode audits hashed all seven files exact — at 17:58:58 and again at
18:05:44. OFF ran 17:59:07 -> 18:04:34; ON ran 18:05:54 -> 18:14:43. The deletion is at
18:15:40. Every artifact in the evidence root had been written by 18:14:40.446.

**Windows file semantics — an independent proof.** On Windows a file that is open or
memory-mapped without `FILE_SHARE_DELETE` **cannot** be unlinked; the call fails with a sharing
violation. `features.npy` is loaded through NumPy and held for the life of the process. That
the deletion *succeeded* is therefore itself evidence that both processes had already released
every handle — the files outlived all runtime use of them by construction. Deletion after
mapping could not have silently degraded a live process here, because it could not have
happened while a process held them.

**Behavioural evidence.** Had any file gone missing mid-run, at least one of these would have
moved:

```text
degraded rows                          0 of 150 (75 OFF + 75 ON)
OFF warmup gate / ON warmup gate       PASS / PASS, failure_count 0
ON measured pass 1 / 2 / 3 validation  PASS / PASS / PASS
arm1 channel calls                     41   <- the channel backed by the deleted data/aic_corpus
arm2 / arm3 channel calls              41 / 41
ocr_b calls                            7
evidence_records / returned_rows       13080 / 13080   (full, not degraded)
unique_candidates                      10978
timeouts                               0
production_results  digest             identical across all 6 passes, both modes
production_identity digest             identical across all 6 passes, both modes
```

No file-not-found, no IO error, no truncated candidate set, no semantic failure anywhere.

---

## 6. Impact on future reproducibility: proven, and worse than the incident itself

```text
FUTURE_REPRODUCIBILITY_IMPACT=PROVEN
```

The recovered runtime root now audits **874/881**. Any rerun would be refused by the harness's
own locked-input check before route import — correct behaviour, but it means **no further
Search V2 OFF/ON measurement can execute until the seven files are restored.**

### The escalation

Both source locations were located and independently hashed. All seven match exactly:

| # | Logical path | Surviving source | Verified SHA-256 | Volume | Storage-Sense exposed? |
|---|---|---|---|---|---|
| 1 | `data/aic_corpus/features.npy` | `C:\$Recycle.Bin\S-1-5-21-3939218747-1503474855-2622002996-1000\$RRPV694\aic_corpus_clip_backup\features.npy` | `b906a7ec…` | C: | **YES — Recycle Bin, 30-day policy** |
| 2 | `data/aic_corpus/rows.jsonl` | same directory | `debaed2a…` | C: | **YES** |
| 3 | `data/aic_corpus/meta.json` | same directory | `7de7d256…` | C: | **YES** |
| 4 | `data/aic_corpus/objects.jsonl` | same directory | `67d17af8…` | C: | **YES** |
| 5 | `data/aic_corpus_so400m_reshot/features.npy` | `C:\Users\Admin\Code\AI Challenge\data\tmp_gap12\features.npy` | `34c698e0…` | C: | no |
| 6 | `data/aic_corpus_so400m_reshot/rows.jsonl` | `…\data\tmp_gap12\rows.jsonl` | `0604b3bf…` | C: | no |
| 7 | `data/aic_corpus_so400m_reshot/meta.json` | `…\data\tmp_gap12\meta.json` | `3f6394dd…` | C: | no |

```text
MISSING_FILES_FOUND_ELSEWHERE_COUNT=7 / 7
FOUND_SHA256_MATCH=7 / 7
NEAR_MATCH_USED=false
```

**The arm1 corpus and the object index — files 1 to 4 — now exist in exactly one place on this
machine, and that place is the Recycle Bin.** The same Storage Sense policy that destroyed the
recovery copies has Recycle Bin cleanup enabled (`08 = 1`) with a 30-day retention
(`256 = 30`). Those files are dated **2026-08-09**, so they reach the threshold around
**2026-09-08** — and with the volume at 4.88 % free, automatic runs are likely well before
then.

If that happens, the arm1 locked corpus, a Phase 0B measurement authority, is **irrecoverably
lost**, and no Search V2 measurement can ever be reproduced or re-baselined.

The so400m sources in `data\tmp_gap12\` sit in the ordinary user profile, outside `%TEMP%` and
outside the Recycle Bin, and are not Storage-Sense-eligible. They are comparatively safe. Note
that `data/tmp_gap12` is inside the primary checkout and is one of the paths the review brief
forbids deleting — that prohibition is correct and should be treated as permanent.

---

## 7. Restoration plan — REQUIRES SEPARATE HUMAN AUTHORIZATION

```text
RESTORATION_PERFORMED=false
RESTORATION_PLAN_REQUIRED=true
```

**Nothing below was executed.** It is written so a human can authorize and verify it, in this
order. Step A is the urgent one and does not depend on any Search V2 decision.

### Step A — preserve the sole surviving arm1 copy (do this first)

Copy — do not move — these four files out of the Recycle Bin to a durable location on `D:`
(270 GiB free, not Storage-Sense-managed):

```text
source: C:\$Recycle.Bin\S-1-5-21-3939218747-1503474855-2622002996-1000\$RRPV694\aic_corpus_clip_backup\
  features.npy    363153536  b906a7ecf47c42ca3fb725bde5b4dfdc2f6d79140e90ba102c639c2fb17fb933
  rows.jsonl       21213345  debaed2ab0c2d30e2b59dee63bd9bc6a9d9373946ac1f17b711026dbf2170f4c
  meta.json             321  7de7d256c48557648fc1597e7cf3ad55e16f77c10c650a41b8d4d0408b43ba3a
  objects.jsonl    15417436  67d17af839460bd75ff82e2ac879c3e11f05ab970ad84eea5d9940007feb28d5

destination: a durable archive directory on D: chosen by the human (NOT under any %TEMP%,
             NOT under any $Recycle.Bin, NOT inside a git worktree)
```

Verify: re-hash each file at the destination and require an exact match to the digest above.
Then record the archive location in `recovery_ledger.json` (or a successor ledger) so the
source of truth is no longer a Recycle Bin path.

### Step B — free disk space on C: before anything else runs

`C:` at 4.88 % free is what caused this incident and will cause the next one. Storage Sense
will keep firing until the volume is comfortably above its low-disk threshold. Freeing space
is a precondition for any further measurement, not an optional tidy-up. This review deliberately
does **not** specify what to delete; that is a human decision, and several of the obvious
candidates (`%TEMP%` evidence roots, review worktrees, the Recycle Bin) are exactly the things
that must be preserved.

### Step C — restore the seven files into the recovery root

Only after A and B, and only under explicit human authorization:

```text
copy  C:\$Recycle.Bin\…\$RRPV694\aic_corpus_clip_backup\features.npy
  ->  …\aic_p2b_latency_gov_20260827\recovery\data\aic_corpus\features.npy
copy  …\$RRPV694\aic_corpus_clip_backup\rows.jsonl
  ->  …\recovery\data\aic_corpus\rows.jsonl
copy  …\$RRPV694\aic_corpus_clip_backup\meta.json
  ->  …\recovery\data\aic_corpus\meta.json
copy  …\$RRPV694\aic_corpus_clip_backup\objects.jsonl
  ->  …\recovery\data\aic_corpus\objects.jsonl

recreate directory …\recovery\data\aic_corpus_so400m_reshot\
copy  C:\Users\Admin\Code\AI Challenge\data\tmp_gap12\features.npy
  ->  …\recovery\data\aic_corpus_so400m_reshot\features.npy
copy  …\data\tmp_gap12\rows.jsonl
  ->  …\recovery\data\aic_corpus_so400m_reshot\rows.jsonl
copy  …\data\tmp_gap12\meta.json
  ->  …\recovery\data\aic_corpus_so400m_reshot\meta.json
```

Constraints: **copy only, never move** — the sources must survive the operation.
`objects.meta.json` must be left exactly as it is (it is present and exact). Nothing in
`media-info-aic25-b1` may be touched. No junction may be recreated or repointed.

### Step D — independent verification

Re-run the existing `audit_locked_inputs_and_environment.py` against the recovery root and
require:

```text
LOCKED_RUNTIME_FILE_MATCH_COUNT=881/881
ARM1_CORPUS_EXACT=true
SO400M_CORPUS_EXACT=true
OBJECT_INDEX_EXACT=true
MEDIA_INFO_EXACT=true
NEAR_MATCH_SUBSTITUTION_USED=false
```

Independently re-hash the seven restored paths against the digests in §2. A single mismatch
must abort. `NEAR_MATCH_SUBSTITUTION_USED` must remain `false` — no approximate substitute is
acceptable for a locked measurement authority.

### Step E — do not place the recovery root in `%TEMP%` again

The structural defect this incident exposes is that **load-bearing locked inputs were staged in
a directory Windows is configured to delete without warning.** Any future recovery root should
live on a durable, non-Storage-Sense-managed path. Restoring into the existing `%TEMP%` root
(Step C) is acceptable only as a short-term measure to unblock a specific measurement, with the
Step A archive as the real source of truth.

---

## 8. Forensic conclusions

```text
MISSING_FILE_COUNT=7
CAUSE_CLASSIFICATION=OS_EXTERNAL
CAUSE_DETAIL=Windows Storage Sense low-disk-space automatic cleanup of %LOCALAPPDATA%\Temp
CAUSE_CONFIDENCE=HIGH
RUNTIME_DELETE_PATH_FOUND=false
HARNESS_DELETE_PATH_FOUND=false
JUNCTION_FOLLOW_DELETE_RISK=not the vector (generic risk recorded for future work)
OS_EXTERNAL_DELETION_EVIDENCE=strong
ANTIVIRUS_QUARANTINE_EVIDENCE=none
USER_ACTION_EVIDENCE=none

MISSING_FILES_FOUND_ELSEWHERE_COUNT=7
FOUND_SHA256_MATCH=7
RECYCLE_BIN_MATCH=none for the deleted copies (deletion was permanent, not recycled)

MISSING_FILES_COULD_HAVE_AFFECTED_OFF=false
MISSING_FILES_COULD_HAVE_AFFECTED_ON=false
MEASUREMENT_NUMERIC_VALIDITY_IMPACT=NONE
FUTURE_REPRODUCIBILITY_IMPACT=PROVEN

RESTORATION_PERFORMED=false
RESTORATION_PLAN_REQUIRED=true
FILES_MOVED_BY_FORENSICS=0
FILES_DELETED_BY_FORENSICS=0
JUNCTIONS_ALTERED=0
RECYCLE_BIN_EMPTIED=false
```

The measurement was not harmed. The measurement *environment* was destroyed, by the operating
system, for reasons that had nothing to do with Search V2 — and the single copy that remains of
its most important component is sitting in the one folder Windows is most likely to empty next.
That is the finding that needs a human today.
