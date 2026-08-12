# Vietnamese-query fix + re-embed session — 2026-08-07

> Session run on a net-cafe machine (RTX 3060 12GB). Goal: kill Rủi ro #1 — a
> Vietnamese contest query scored **0.0000** because the CLIP text tower is
> English-only. Branch: `Cuong/vi-query-reembed-netcafe` (pushed).

## TL;DR

- The 0.0000 was real and reproduced. Root cause: `query_lang` encoded raw
  Vietnamese straight into the English-only OpenAI CLIP text tower.
- Evaluated on **100 verified BTC-style Vietnamese queries**
  (`data/eval/queries_btc.jsonl`, 58–92 tokens, human `query_en` + verified
  single-keyframe GT; 39 visual / 26 ocr / 20 event / 15 counting).
- **Best Vietnamese result: 0.4880** — RRF fusion of three retrievers over a
  VI-specialised NMT. That is **+33% above the human-English CLIP ceiling
  (0.3660)** and above the so400m English ceiling (0.4140), from 0.0000.
- Two things moved the needle, both discovered late: **vinai-translate-vi2en-v2
  instead of NLLB-600M**, and **SigLIP2-so400m instead of SigLIP2-base**.

## Results — 100 BTC queries, Mean Final Score

| Approach | Corpus | Query | Mean Final |
|---|---|---|---:|
| Current (broken) | CLIP shipped | VI raw | **0.0000** |
| Track A: multilingual text swap | CLIP shipped | VI | 0.0420 |
| Track C: SigLIP2-base | siglip2-base | VI | 0.1420 |
| Track C': SigLIP2-so400m | so400m | VI | 0.2540 |
| Track B: NLLB→CLIP | CLIP shipped | VI→EN | 0.2700 |
| Track B: NLLB→so400m | so400m | VI→EN | 0.3080 |
| **Track B': vinai→so400m** | so400m | VI→EN | 0.3740 |
| **Track B': vinai→CLIP** | CLIP shipped | VI→EN | 0.3860 |
| Track B': vinai→CLIP + objects | CLIP shipped | VI→EN | 0.3920 |
| **Fusion RRF k=3 (B'-CLIP+obj, B'-so400m, C')** | both | VI | **0.4880** |
| — reference: human EN | CLIP shipped | EN | 0.3660 |
| — reference: human EN | so400m | EN | 0.4140 |
| — reference: human EN + objects | CLIP shipped | EN | 0.3680 |

RRF k ∈ {1,2,3,5} all land in 0.480–0.488 (k=8 → 0.466), so the fusion is not a
tuned-on-100-queries artefact. Full matrix, per-run logs, exact argv and exit
codes: `H:\Datasets\v-mars-out\eval_2026-08-07\` (`results.json`/`results.md`).

## Why each result

- **Track A failed (0.0420)** despite a G1 alignment cosine of 0.92 (EN-EN) /
  0.86 (VI→EN). The corpus cosine distribution is extremely flat — top
  candidates sit within 0.33–0.35 — so an 0.08 query-vector perturbation
  reshuffles the whole top-100. Coarse alignment is not enough.
- **SigLIP2-base is worse than CLIP even on English (0.2900 < 0.3660), but
  so400m is better (0.4140).** The 33-query run concluded "SigLIP2 is weaker";
  that was true of `base` only. Model scale, not the architecture, was the gap.
- **Translation quality dominated everything else.** Same corpus, same tower,
  only the NMT changed: NLLB-600M 0.2700 → vinai-translate-vi2en-v2 **0.3860**.
  NLLB's cultural-term errors were the bottleneck ("múa lân" → "seagull dance";
  vinai gives "lion dance").
- **Fusion works because the three retrievers err differently** — two embedding
  spaces (CLIP, so400m) and two query languages (translated EN, raw VI).

## What shipped in code (all guarded, fail-loud)

- `encoder.py`: `MultilingualClipTextEncoder` (Track A), `SiglipTextEncoder`
  (Track C), `make_text_encoder(embed_space)`. Each exposes `embed_space` +
  `handles_vietnamese`.
- `corpus.py` / `build_aic_corpus.py`: `meta.json` records `model_name` +
  `embed_space`; a legacy artifact defaults to the OpenAI CLIP space.
- `aic_search.py`: rejects an encoder/corpus space mismatch; **fails loudly**
  when a raw-VI query meets an English-only tower (the guard that should have
  stopped the 0.0000 run); `--encoder {auto,clip,multilingual,siglip}`;
  `--translate` (Track B); a >77-token truncation warning.
- `query_lang.py`: optional `vi_resolver` (Track B), `"vi2en"` provenance.
- `translation_rules.py`: `AIC_OFFLINE=1` hard-blocks the external Gemini branch.
- `embed_aic_keyframes.py`: GPU re-embed, one flat pass, per-video incremental +
  resumable writes in `build_corpus`'s exact layout (~60–280 img/s on the 3060).
- `validate_submission.py`: **repo root on `sys.path`** — see the bug below.

## Bug found by running the gate for real

`--prequal` / `--corpus-dir` had **never** been able to pass. Run as
`py scripts/validate_submission.py`, the repo root is not on `sys.path`, so the
lazy `from backend.aic.corpus import load_corpus` raised `ModuleNotFoundError`,
which a broad `except Exception` reported as `corpus load failed` — a permanent
INVALID on the one gate meant to protect the 21/8 submission. The unit tests
missed it because pytest puts rootdir on `sys.path` itself, so the tests never
exercised the CLI's import environment.

After the fix, on a real 100-query fused submission:

```bash
py scripts/validate_submission.py <sub>.csv --format aic_ranked_csv --prequal --query-manifest data/eval/query_manifest_btc.jsonl --corpus-dir data/aic_corpus
```

→ `VALID -- 10000 rows`, 100 queries, exit 0.

## Measurements the plan asked for

**P2-07 — peak working set (Windows `PeakWorkingSetSize`), not compressed size:**

| Corpus | after `load_corpus` | after 1 query (torch resident) |
|---|---:|---:|
| CLIP, dim 512 | 720 MiB | **1219 MiB** |
| so400m, dim 1152 | 1585 MiB | **3245 MiB** |

The "Tier-0 163 MB" figure in `Problem.md` was file size on disk. Serving the
fusion means holding both corpora: ~4.5 GB.

**P2-05 — object boost, first honest measurement.** `objects-aic25-b1` is now
complete (873/873 videos, 177 321 JSON files) and `objects.jsonl` has 168 470
rows, so `--use-objects` finally covers the corpus instead of 0.67% of it.
Effect: EN 0.3660 → 0.3680, vinai-VI 0.3860 → 0.3920. Real but small (+0.005
avg); it is not the lever translation quality is.

**Offline rehearsal — passed.** Full 100-query run with `HF_HUB_OFFLINE=1`,
`TRANSFORMERS_OFFLINE=1`, `AIC_OFFLINE=1`: exit 0, 100/100 coverage. Every
weight needed on 21/8 is in `H:\Datasets\hf-cache` (12.9 GB).

**Tests:** `pytest tests/test_aic_encoder.py tests/test_aic_query_language.py
tests/test_aic_scoring.py` → 34 passed, 1 skipped, exit 0.
`tests/test_aic_validate_{manifest,prequal,submission}.py` → 32 passed, exit 0.

## Reproduce

```bash
# 1. VI -> EN with the VI-specialised NMT (GPU, ~1.1 s/query)
py scripts/aic_translate_queries.py data/eval/queries_btc_kis.jsonl -o data/eval/queries_btc_vi2en_vinai.jsonl

# 2. three retrievers
py scripts/aic_search.py --queries-file data/eval/queries_btc_vi2en_vinai.jsonl --encoder clip --use-objects -o a.csv
py scripts/aic_search.py --queries-file data/eval/queries_btc_vi2en_vinai.jsonl --corpus-dir <so400m> --encoder auto -o b.csv
py scripts/aic_search.py --queries-file data/eval/queries_btc_vi.jsonl        --corpus-dir <so400m> --encoder auto -o c.csv

# 3. RRF fuse (k=3) and score
py scripts/aic_fuse.py a.csv b.csv c.csv -o fused.csv --k 3
py scripts/aic_eval.py fused.csv --gt data/eval/aic_ground_truth_btc.jsonl
```

## Open follow-ups (ranked by expected upside)

1. **The 77-token wall.** Translated BTC queries run 63–89 words; CLIP silently
   truncates at 77 tokens and SigLIP at 64. The warning fires on most queries —
   we are currently dropping the tail of the description, which for BTC-style
   prompts is often the discriminating detail. Split into sentences → multiple
   vectors → max-pool. Highest remaining upside, and it needs no GPU.
2. **Promote fusion into `aic_search`.** It is still a post-hoc RRF over three
   submission CSVs (`scripts/aic_fuse.py`). Candidate-pool fusion before
   slot-fill should beat late fusion.
3. **Re-embed with a bigger/better tower** now that so400m proved scale is the
   lever (so400m at 384px was ~2.5 h on the 3060).
4. **Bigger GT set.** 100 verified queries is a usable signal but still not a
   leaderboard; per-type slices (15 counting queries) are thin.

## Environment notes

`transformers` resolved to **5.14.1** (very new). Gotchas hit, in order:
`SiglipModel.get_image_features` returns a `ModelOutput` (use `.pooler_output`);
the T5 slow tokenizer (envit5) fails to load (`Unigram(vocab dict)`); loading
vinai's mBART tokenizer needs **both** `sentencepiece` and `protobuf` installed
or transformers silently falls back to a TikToken extractor and dies. Pin
`transformers` for the contest image and add those two to requirements.
