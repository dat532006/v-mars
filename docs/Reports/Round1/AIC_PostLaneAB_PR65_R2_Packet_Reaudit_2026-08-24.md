# AIC post-Lane A/B — PR #65 packet r2 re-audit (2026-08-24)

## 1. Verdict

```text
NO-GO FOR T3.2 OCR INTEGRATION
```

Commit audited:

```text
1171baa1a00f14eead4d56d17f121c28c644e22d
```

Remediation r2 closes the previously reported EOL, versioning, hash-binding and
control-replay defects. It does **not** make the human packet executable to a
7/7 GREEN result:

1. the real q3 always reaches `no_query_signal`, while the sealed protocol has
   no authorised override authority;
2. the reviewer-facing protocol itself contains q3/q4 history that the new
   reviewer is explicitly forbidden to see;
3. the adjudication is still honestly 0/7.

Therefore T3.2 and every later phase remain blocked.

## 2. Git and review environment

- Integration worktree fast-forwarded from `5ba681f` to `1171baa`.
- Remote PR head was `1171baa`; PR open, mergeable and clean.
- PR CI: 5/5 jobs SUCCESS.
- Independent reproducibility audit ran from a fresh detached checkout at:
  `C:\Users\Admin\Code\AI Challenge-pr65-r2-audit`.
- Fresh checkout had LF working bytes for all three baseline inputs and was
  clean before validation.
- Protected original worktree remained at `0cf6576e`, staged count 0, with its
  protected blob hashes and raw status fingerprint unchanged.

## 3. r1 immutability and evidence manifest

Diff `5ba681f..1171baa` contains no change to:

- `data/eval/control_lock_r1.json`;
- `data/eval/ocr_gate_protocol.json`;
- `data/eval/ocr_gate_adjudication.jsonl`;
- `runs/pre_t32_baseline_lock_20260823/**`;
- `runs/pre_t32_baseline_lock_20260824_80776/**`;
- `runs/ocr_gate/**`.

`runs/EVIDENCE_SHA256.txt` is append-only in this delta: 52 lines were added
and no previous hash line was removed. Independent recomputation found:

```text
checksum entries  563
missing           0
mismatch          0
```

Result: **PASS**.

## 4. Fresh-checkout baseline provenance

The fresh checkout materialised these exact input hashes:

| Input | SHA256 | Matches `RUN.json` and pinned commit |
|---|---|---|
| `data/eval/benchmark_r1.jsonl` | `615331ba50d3172ab6a029141441a15bb4c5ba33b7733390b67a285cdb425563` | yes |
| `data/eval/queries_p1_vi2en_vinai.jsonl` | `20eee212d55df3d968030eb17fcffa724051093dedbd452fe687062d0170245f` | yes |
| `scripts/aic_arm_raw.py` | `7617730a55d1bd26d72473fefe6705d54cfa0ec58d4eb1ad073215ee3c4bf3c7` | yes |

`RUN.json` records `git_commit=4d3cb6a`, `git_dirty=false`, empty
`arm_failures`, and all `inputs_match_commit=true`. None of the three inputs
changed between the pinned commit and PR head.

All five internal `HASHES.txt` entries verified. The five main outputs are
byte-identical to the already audited `20260824_80776` run:

- all three raw arms;
- `ranked.csv`;
- `ranked_production.csv`.

Result: the previous EOL reproducibility blocker is **closed**.

## 5. Corpus and control replay

Current external production corpus bytes independently match the authority:

```text
rows.jsonl   0604b3bf5d414860688dbee7a6396eef850b9182e2048fc6090a45aa3fc74532
features.npy 34c698e0ed4f9eb8374bd305a984e4661d6778134fe7e153d325c4cfcac9686f
shots        80776
videos       873
```

Runtime replay against `control_lock_r2.json`:

```text
raw_core          18/18 byte-identical  GATE GREEN
production_order  18/18 byte-identical  GATE GREEN
```

Result: **PASS**.

## 6. Sealed packet integrity

The protocol explicitly pins production ordering and the 80,776-shot corpus.
Independent checks confirmed:

- seven sealed query IDs;
- seven JPG sheets and seven JSON indexes;
- 210 indexed top-30 rows;
- 0 ranked/index mismatches for rank, video and frame identity;
- ranked, benchmark, every JPG/index, and excluded OCR artifact hashes match;
- protocol/template hashes match the appended evidence block;
- adjudication template has exactly seven rows and seven null verdicts.

The validator correctly returns exit 1 / `GATE RED`, not `BLOCKED`, on the
empty template. This proves the packet bytes are present and hash-valid.

## 7. P0 blocker — q3 has no path to GREEN

Runtime on the real benchmark record gives:

```text
q3_tokens = ['loai']
q3_naive  = (None, 'no_query_signal')
```

The validator explicitly turns `no_query_signal` into RED unless an authorised
`circularity_override` is present. At the same time the sealed r2 protocol has:

```json
"override_authorities": {}
```

Consequently an honest reviewer can fill every required q3 field and cite the
exact sealed sheet, but q3 must still remain RED. Adding an authority after
adjudication is also correctly rejected by the validator. The current packet
is therefore structurally incapable of reaching 7/7.

The test suite does not catch this end-to-end contradiction:

- `test_a_query_with_too_few_content_tokens_is_red` correctly pins the q3
  shape as RED;
- `test_a_fully_adjudicated_file_is_green` uses a synthetic query with a usable
  signal, not the real q3 shape and the real empty-authority protocol.

This is a machine-side blocker, not pending human work.

## 8. P0 procedural blocker — reviewer packet contains history

`ocr_gate_protocol_r2.json` carries these reviewer-visible notes:

- q4 mentions the old OCR-derived `LONDON ZOO / ZSL` grounding;
- q3 discloses the old failed `866.9–868.6s` window and LOW label history.

The agreed handoff requires a new reviewer who has not seen OCR/silver/history
or expected answers. Embedding the old history inside the sealed packet defeats
that procedure. The operator-only audit may retain these warnings, but the
reviewer-facing protocol must not contain them.

## 9. Human gate

Independent runtime result:

```text
sealed queries  7
GROUNDED        0/7
GATE RED
exit            1
```

No label was inferred, copied or self-adjudicated in this audit. Even after the
machine packet is corrected, a new independent human must still review all
seven rows. Honest `NOT_IN_CORPUS` or `UNRESOLVABLE` remains RED and must never
be coerced to `GROUNDED`.

## 10. Restored object-index provenance

The current restored production data independently hashes to:

```text
data/aic_corpus/rows.jsonl      debaed2ab0c2d30e2b59dee63bd9bc6a9d9373946ac1f17b711026dbf2170f4c
data/aic_corpus/features.npy    b906a7ecf47c42ca3fb725bde5b4dfdc2f6d79140e90ba102c639c2fb17fb933
data/aic_corpus/objects.jsonl   67d17af839460bd75ff82e2ac879c3e11f05ab970ad84eea5d9940007feb28d5
objects rows/videos             168470 / 873
```

The `objects.jsonl` hash is independently documented in existing repository
reports as both the pre-rebuild backup hash and deterministic rebuild hash.
Thus the object index itself was restored to the known authority and the
byte-identical arm1 ranking corroborates it.

The old raw byte hash of `objects.meta.json` was never recorded. Its current
semantic fields correctly bind the known object hash/counts, but exact
pre-incident metadata bytes remain `UNKNOWN`. Keep that disclosure; it is not a
new ranking blocker.

## 11. Tests

Fresh-checkout results:

```text
targeted relevant tests  88 passed, 2 skipped
full tests               1339 passed, 7 skipped, 407 subtests
Ruff check               PASS on all four changed Python files
Ruff format --check      4 files already formatted
git diff --check         PASS
PR CI                    5/5 SUCCESS
```

The local full-suite count differs from Lane B's 1342/4 because this checkout
lacks several ignored local Round-1/map artifacts and intentionally skips the
354 MB slow encoder download. These were explicit skip reasons, not failures.

The full suite generated two untracked `runs/ui_export_DEBUG_*` scratch
directories in the disposable audit worktree. They are not part of the branch
or evidence tree. The integration worktree remained clean before this report.

## 12. Required remediation r3

1. Retain r2 unchanged and create new versioned r3 protocol/template paths.
2. Remove q3/q4 historical notes from every reviewer-facing artifact; retain
   them only in an operator-only audit document.
3. Before adjudication, resolve the real q3 `no_query_signal` path. The strict
   option is a narrowly scoped, independently approved policy artifact sealed
   into `override_authorities` for q3 before the reviewer starts. It must name
   owner, scope, rationale and exact hash; a free-form row reason remains
   insufficient.
4. Add a real-shape regression proving the sealed packet can reach GREEN for
   q3 only through that pre-authorised non-OCR/manual route.
5. Verify the r3 packet from a fresh checkout and deliver only clean benchmark,
   sheets/index and template materials to a new independent reviewer.
6. After honest 7/7, build a versioned silver output, run acceptance fail-closed,
   and request a new cross-lane re-audit.

## 13. Remaining plan status

```text
machine remediation r2  PARTIAL PASS — two packet blockers remain
human adjudication      NOT STARTED — 0/7
cross-lane gate         NO-GO
T3.2                    NOT STARTED — BLOCKED
OCR benchmark           NOT RUN
E2E                     NOT RUN
restart/recovery        NOT RUN
live preflight          NOT RUN
pack dry-run            NOT RUN
25-query rehearsal      NOT RUN
freeze                  DO NOT FREEZE
```

No T3.2/default/data implementation is authorised until the corrected packet,
independent human gate and cross-lane re-audit all pass.
