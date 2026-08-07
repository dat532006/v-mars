# Work-From-Home backlog — no GPU needed

> Written 2026-08-07 at the net cafe, end of Giai đoạn 0. Everything below runs
> on a home CPU machine **provided the artifacts in §0 are on Drive first**.
> The RTX 3060 (net cafe) and the `H:\` datasets do **not** come home — there is
> no 1TB external SSD yet — so `H:\` is lost the moment you log out. GitHub
> already holds all repo/code (branch `Cuong/vi-query-reembed-netcafe`, pushed);
> Drive must hold the GPU-made binaries.

---

## §0 — BEFORE YOU LEAVE THE NET CAFE (Drive push)

Only ~1.2 GB is genuinely irreplaceable. The 14.9 GB HF model cache is
re-downloadable — push it only if home internet is bad. Push in this order so
that if you run out of time the most valuable, smallest things are already safe.

| # | Push to Drive | Size | Why it must survive | Rebuild cost if lost |
|---|---|---:|---|---|
| **1** | `H:\Datasets\v-mars-out\eval_2026-08-07\` + `eval_backup\` | **18 MB** | The **0.4880 → 0.5040 evidence** — every CSV, per-run log, exact argv, `results.json`/`results.md`, **plus the `h1_h2\` subfolder** (H1/H2/fusion CSVs from tonight). Tiny, precious. | Re-run whole eval matrix (hours) |
| **2** | `H:\Datasets\v-mars-out\aic_corpus_siglip2_so400m\` | **800 MB** | `features.npy` (dim 1152, 177 321 rows) — feeds **2 of the 3 retrievers** in the 0.4880 fusion, and the only input needed for the §H2 shot re-tune. | **~2.5 h GPU** re-embed |
| **3** | `H:\Datasets\v-mars-out\aic_corpus_clip_backup\` | **382 MB** | `features.npy` (dim 512) **+ `objects.jsonl`** — the CLIP retriever and the objects signal. | GPU re-embed |
| **—** | *core subtotal* | **~1.2 GB** | **mandatory tonight** | — |
| 4 | HF cache: `models--vinai--vinai-translate-vi2en-v2` (3.2 GB) + `models--google--siglip2-so400m-patch14-384` (4.4 GB) | 7.6 GB | Only if you want to **encode queries / re-embed at home without re-downloading**. Skip `nllb` (4.7 GB, proven worse) and `siglip2-base` (1.5 GB, proven worse). | Re-download from HF |
| 5 | `aic_corpus_siglip2b\` (540 MB), `siglip2_keyframes\` (264 MB), `siglip2_so400m_keyframes\` (394 MB) | 1.2 GB | Low value — siglip2-base is proven **worse** than both CLIP and so400m; keyframe crops are CPU-reproducible from raw video. Push only if space/time is free. | ffmpeg (CPU) / skip |

**Integrity check after upload** — the meta.json files carry sha256; verify the
copies match so a truncated upload is caught now, not at home:

```bash
sha256sum H:/Datasets/v-mars-out/aic_corpus_siglip2_so400m/features.npy
# must equal features_sha256 in that folder's meta.json:
# 34c698e0ed4f9eb8374bd305a984e4661d6778134fe7e153d325c4cfcac9686f
sha256sum H:/Datasets/v-mars-out/aic_corpus_clip_backup/features.npy
# b906a7ecf47c42ca3fb725bde5b4dfdc2f6d79140e90ba102c639c2fb17fb933
```

**Not needed on Drive** — code + eval GT are already on GitHub. Don't duplicate
the repo to Drive. `data/aic_corpus_so400m_reshot/` (800 MB, from H2) is also
skippable — it regenerates from the so400m `features.npy` (push #2) in seconds
via `scripts/aic_reshot_corpus.py`.

---

## §H — Home tasks (no GPU)

Ordered by expected upside. H3 (OCR) is the single largest untouched Giai đoạn 1
item; H1/H2 are fast and unblock cheaper home eval iteration.

### H1 — Feed precomputed VI→EN into the query path — ✅ DONE 2026-08-07 (net cafe)
Done while data was local. `query_lang.query_texts(en_field=...)` +
`aic_search.py --query-en-field`; merged file `queries_btc_vinai_lexvi.jsonl`.
Reproduces **0.3860 with no NMT loaded**; VI lexical channel restored (design
-correct) but **score-neutral** on this 100-set. Full write-up:
[h1_h2_results_2026-08-07.md](docs/Reports/h1_h2_results_2026-08-07.md).
Original task description kept below for reference.

<details><summary>original H1 spec</summary>
**State:** translation *works* but only at runtime — `aic_search.py --translate`
calls `backend.utils.translation.translate_vi_to_en`, loading the vinai NMT on
every run. The precomputed files already exist:
`data/eval/queries_btc_vi2en_vinai.jsonl`, `..._nllb.jsonl`, `queries_btc_en.jsonl`.
**Do:** let the search read a precomputed `query_en` field from the query file
(new `--query-en-field` / auto-detect) and skip the NMT entirely, in
`scripts/aic_search.py` (the `args.translate` / `vi_resolver` block ~L371) and
`backend/aic/query_lang.py`.
**Why home / no GPU:** encoding ~100 precomputed EN strings through the CLIP or
so400m text tower is CPU-fine; the whole point is to stop loading the 3.2 GB NMT.
**Done when:** running on `queries_btc_vi2en_vinai.jsonl` reproduces **0.3860**
(CLIP) / **0.3740** (so400m) with no NMT load in the logs.
</details>

### H2 — Re-derive so400m shot_ids with a per-space cos threshold — ✅ DONE 2026-08-07 (net cafe)
Done: `scripts/aic_reshot_corpus.py` + `corpus.SHOT_COS_BY_EMBED_SPACE` /
`shot_cos_threshold_for()`; `build_corpus` now auto-calibrates per space.
Re-shot so400m 0.80→**0.883** (51 642→**80 776** shots, CLIP parity); Track C′
(so400m, VI) **0.2540 → 0.2860 (+12.6%)**. Re-shotted corpus at
`data/aic_corpus_so400m_reshot/` — regenerable, **not** for Drive. Write-up:
[h1_h2_results_2026-08-07.md](docs/Reports/h1_h2_results_2026-08-07.md).
**Fusion re-run done (see session log below): 0.4880 → 0.5040.**

<details><summary>original H2 spec</summary>
**State:** `SHOT_COS_THRESHOLD = 0.80` (`backend/aic/corpus.py:59`) is applied to
**both** embedding spaces by `_assign_shots` (`corpus.py:76`). Same 177 321
frames, same 873 videos, but CLIP → **80 760** shots and so400m → **51 642**
shots (see each folder's `meta.json`). The threshold was tuned in CLIP geometry
and inherited silently into so400m, which over-merges → coarser shots → the
diversify-across-shot step is much harsher for the so400m retriever than for CLIP.
**Do:** parameterize the threshold per `embed_space`; sweep it for so400m against
a shot-count target (~80k, matching CLIP) *or* directly against the 100-query
eval; regenerate the `shot_id` column in the so400m `rows.jsonl` from
`features.npy`.
**Why home / no GPU:** needs `features.npy` only (Drive push #2) — no images, no
model, no GPU.
**Done when:** so400m shot count lands in the target band **and** the C′ (0.2540)
and fusion (0.4880) evals don't regress — ideally C′ climbs.
</details>

### H3 — Wire OCR into the AIC search path *(largest untouched item)*
**State:** OCR is at **0** on the BTC corpus. `data/ocr/` holds only the 15 dev
videos (`video_001..015`); **no `L2x_Vxxx` file exists**. `scripts/aic_search.py`
has **no OCR path at all** — OCR still lives on the old `backend/search/
hybrid_search.py` branch, never connected to the AIC path. Meanwhile **26 of 100**
BTC queries are `ocr` type, currently answered by pure CLIP.
**Do (two parts):**
- **H3a — generate:** run CPU OCR (easyocr / paddleocr / tesseract) over the 873
  BTC videos' keyframes → `data/ocr/L2x_Vxxx.json`. ~3–6 h, CPU-bound (GPU only
  speeds it up, not required).
- **H3b — integrate:** add an OCR text-match signal into the `aic_search.py`
  fusion, mirroring how `objects.jsonl` is already wired.
**Done when:** mean score on the 26 `ocr`-type queries rises vs the CLIP-only
baseline in `results.json`. Likely upside comparable to the 77-token wall — this
is the priority home task.

### H4 — Decide Branch A vs B *(overdue 5/8 — decision, not code)*
Blocked by **P0-03** (BTC submission schema unknown). Parallel logistics that
don't need the schema: ask the GPU team for an on-site 24 GB card; open
RunPod + Vast and load a little credit; order the 1TB external SSD. Closing A/B
early collapses the cloud budget toward **~$0** — the free net-cafe re-embed
already lets you delete the "$20–40 re-embed đợt 1" line in §4; the only real
cloud spend left is the batch-2 re-embed (P1-07) when BTC releases data, in
Giai đoạn 3 (23–25/8).

### H5 — Latency numbers *(quick, on the plan, still empty)*
Measure end-to-end query latency on the 100-set with the home CPU (corpus from
Drive push #2/#3 loaded); record p50/p95 into `eval_2026-08-07/` alongside the
scores. No GPU.

---

## Fastest home smoke test (proves the Drive push worked)
Point `aic_search.py` at the Drive-copied so400m corpus + `queries_btc_en.jsonl`
and confirm the English so400m ceiling reproduces **0.4140**. If that number
comes back, the whole retrieval stack is alive on CPU and H1/H2/H5 can proceed.

---

## Session log — everything done at the net cafe 2026-08-07 (evening)

All on the RTX 3060 net-cafe machine while `H:\` + models were still local. Every
result was verified end-to-end (search → `aic_eval.py`), not just coded. All
commits pushed to `origin/Cuong/vi-query-reembed-netcafe`.

### Headline
- **Best VI fusion 0.4880 → 0.5040** (+3.3%), from fixing one space-blind
  constant. That is **122% of the so400m English ceiling (0.4140)** and 138% of
  the CLIP English ceiling (0.3660), from a starting point of 0.0000.

### What was done, in order
1. **Committed + pushed the uncommitted annotation work** (`6880922`): +29 verified
   GT rows (`aic_ground_truth.jsonl`/`gt_timestamps.jsonl`), `queries.jsonl`
   re-serialized (content unchanged), `_smoke_map/` fixtures tracked. The working
   tree was dirty and unbacked-up; now safe on GitHub.
2. **Wrote this doc + the Drive-preservation gate** (`3e3ea01`) — §0 above.
3. **H1 — precomputed VI→EN as a first-class search path** (`d22ae6f`, auto-
   checkpointed under your git identity): `query_lang.query_texts(en_field=...)`
   + `aic_search.py --query-en-field`; merged file `queries_btc_vinai_lexvi.jsonl`
   (VI kept for lexical). Reproduced **0.3860 with no NMT loaded**; VI lexical
   channel restored (design-correct) but **score-neutral** on this 100-set
   (metadata boost weight only 0.05). +2 unit tests.
4. **H2 — per-space shot threshold** (`ad3a025`): new tool
   `scripts/aic_reshot_corpus.py` re-derives `shot_id` from `features.npy`
   (features untouched, same sha256) into a new corpus dir; `SHOT_COS_BY_EMBED_SPACE`
   + `shot_cos_threshold_for()`; `build_corpus` now auto-calibrates per space and
   warns on an unknown one. so400m 0.80 → 0.883 (51 642 → 80 776 shots, CLIP
   parity). Single-arm gains: C′ **0.2540 → 0.2860**, `vinai→so400m` **0.3740 →
   0.4260**. +2 unit tests. **Full suite: 33 passing.**
5. **Full fusion re-run** (`c9037bc`): reproduced baseline 0.4880 first, then
   re-fused with the two re-shotted so400m arms → **0.5040**, robust across
   k∈{1,2,3} (k=5 → 0.4980, k=8 → 0.4880). Evidence CSVs in
   `H:\Datasets\v-mars-out\eval_2026-08-07\h1_h2\`.
6. **Folded results into the canonical docs** (`e468737`):
   [Problem.md](Problem.md) P2-05 (shot-cosine ablation now has real GT numbers;
   boost-weight + time-gap still open) and Risk #1 (0.5040); [PlanCompetition.md](PlanCompetition.md)
   B6 marked done 3 days early at $0, and the 0.5040 top-k number recorded against
   the 13–15/8 milestone.

### New/changed code (all on GitHub)
- `backend/aic/corpus.py` — per-space shot threshold + auto-calibrating `build_corpus`.
- `backend/aic/query_lang.py`, `scripts/aic_search.py` — `en_field` / `--query-en-field`.
- `scripts/aic_reshot_corpus.py` — new reshot/sweep tool (no GPU).
- `tests/test_aic_query_language.py`, `tests/test_aic_corpus_integrity.py` — +4 tests.
- `data/eval/queries_btc_vinai_lexvi.jsonl` — H1 merged eval file.
- Docs: `h1_h2_results_2026-08-07.md` (full write-up), this file, Problem.md, PlanCompetition.md.

### What this unblocked
- **PlanCompetition B6** (precompute VI→EN → `query_lang`) — was 🟡 half, now ✅.
- **Problem.md P2-05** — the shot-cosine-threshold ablation on real GT is now done
  (0.80 was CLIP-only; 0.883 lifts fusion to 0.5040). Boost-weight (.05/.03) and
  time-gap (8 s) dimensions remain un-ablated.
- **Problem.md Risk #1** — already closed at 0.4880, now strengthened to 0.5040.

### Still open (unchanged tonight)
- **H3 OCR** — biggest untouched item; 26/100 `ocr` queries still CLIP-only.
- **H5 latency** — no numbers yet.
- **H4 Branch A/B** + all BTC-blocked items (Nhóm A, P1-07, P1-01/P1-03).
- Threshold sweep *against the eval* (not just shot-count parity) — 0.883 matches
  CLIP granularity; the eval-optimal so400m threshold may be higher still.
