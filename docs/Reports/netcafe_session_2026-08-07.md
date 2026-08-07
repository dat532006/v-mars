# Vietnamese-query fix + re-embed session — 2026-08-07

> Session run on a rented GPU machine (RTX 3060 12GB). Goal: kill Rủi ro #1 — a
> Vietnamese contest query scored **0.0000** because the CLIP text tower is
> English-only. Branch: `Cuong/vi-query-reembed-netcafe` (pushed).

## TL;DR

- The 0.0000 was real and reproduced. Root cause: `query_lang` encoded raw
  Vietnamese straight into the English-only OpenAI CLIP text tower.
- Evaluated on **33 verified BTC-style Vietnamese queries** (`queries_btc.jsonl`,
  58–92 tokens, with human `query_en` + verified single-keyframe GT).
- **Best Vietnamese result: fusion RRF(Track B NLLB→CLIP, Track C SigLIP2) =
  0.2727** — 82% of the EN ceiling, from a starting point of 0.0000. Track B
  alone = 0.2182 (no re-embed); Track C alone = 0.1394.
- English ceiling on this corpus = **0.3333** (human `query_en` → OpenAI CLIP).

## Results (33 BTC queries, Mean Final Score)

| Approach | Corpus | Query | Mean Final | Re-embed | Query-time GPU |
|---|---|---|---|---|---|
| Current (broken) | CLIP shipped | VI raw | **0.0000** | — | no |
| Track A: multilingual text swap | CLIP shipped | VI | 0.0303 | no | no |
| Track C: SigLIP2-base re-embed | SigLIP2-base | VI | 0.1394 | yes | no |
| Track B: NLLB→CLIP | CLIP shipped | VI→EN | 0.2182 | no | no¹ |
| **Fusion: RRF(Track B, Track C)** | both | VI | **0.2727** | yes² | no¹ |
| — SigLIP2-base sanity | SigLIP2-base | EN | 0.2788 | yes | no |
| Ceiling: human EN | CLIP shipped | EN | 0.3333 | — | no |
| Track C': SigLIP2-so400m | so400m | VI | _pending_ | yes | no |

² Fusion needs the SigLIP2 corpus (Track C) built; Track B needs no re-embed.
Late-fusion RRF over the two 100-slot submissions, k=10 (k=30→0.2667,
k=60→0.2424). **This is the best Vietnamese result: 82% of the EN ceiling.**
Candidate-pool fusion (before slot-fill) should do better still.

¹ NLLB is ~2s/query on CPU; trivially GPU-accelerated if needed.

## Why each result

- **Track A failed (0.0303)** despite a G1 alignment cosine of 0.92 (EN-EN) /
  0.86 (VI→EN). The corpus cosine distribution is extremely flat — the top
  candidates for any query sit within 0.33–0.35 — so an 0.08 query-vector
  perturbation reshuffles the entire top-100. Coarse alignment is not enough.
- **SigLIP2-base underperforms CLIP even on English** (0.2788 < 0.3333) on this
  corpus/query set, and its Vietnamese lags its English (0.1394 < 0.2788). The
  bottleneck is the multilingual *text tower*, not the image embeddings.
- **Track B wins so far** because it reuses the strongest tower we have (OpenAI
  CLIP, 0.3333 on EN) and only needs a good VI→EN translation. NLLB-600M makes
  cultural-term errors (e.g. "múa lân" → "seagull dance") that cost the gap to
  0.3333; a stronger NMT should close it.

## What shipped in code (all guarded, fail-loud)

- `encoder.py`: `MultilingualClipTextEncoder` (Track A), `SiglipTextEncoder`
  (Track C), `make_text_encoder(embed_space)`. Each exposes `embed_space` +
  `handles_vietnamese`.
- `corpus.py` / `build_aic_corpus.py`: `meta.json` now records `model_name` +
  `embed_space`; a legacy artifact defaults to the OpenAI CLIP space.
- `aic_search.py`: rejects an encoder/corpus space mismatch; **fails loudly**
  when a raw-VI query meets an English-only tower (the guard that should have
  stopped the 0.0000 run); `--encoder {auto,clip,multilingual,siglip}`;
  `--translate` (Track B); a >77-token truncation warning.
- `query_lang.py`: optional `vi_resolver` (Track B), `"vi2en"` provenance.
- `translation_rules.py`: `AIC_OFFLINE=1` hard-blocks the external Gemini branch
  (self-host rule; avoids a 10s/query timeout on the contest network).
- `embed_aic_keyframes.py`: GPU re-embed, one flat pass, per-video incremental +
  resumable writes in `build_corpus`'s exact layout (~60–280 img/s on the 3060).

## Reproduce

```bash
# Track B (current best, no re-embed):
py <local NMT VI->EN> data/eval/queries_btc_vi.jsonl -> data/eval/queries_btc_vi2en_nllb.jsonl
py scripts/aic_search.py --queries-file data/eval/queries_btc_vi2en_nllb.jsonl --encoder clip -o sub.csv
py scripts/aic_eval.py sub.csv --gt data/eval/aic_ground_truth_btc.jsonl

# Track C (SigLIP2 re-embed):
py pipelines/embed_aic_keyframes.py --out <feat_dir>
py pipelines/build_aic_corpus.py --features-dir <feat_dir> --out <corpus_dir> \
    --embed-space siglip2-base-patch16-224 --model-name google/siglip2-base-patch16-224
py scripts/aic_search.py --queries-file data/eval/queries_btc_vi.jsonl \
    --corpus-dir <corpus_dir> --encoder auto -o sub.csv
```

## Open follow-ups (ranked by expected upside)

1. **Fuse Track B + Track C** (RRF over the two encoders' candidate pools, before
   slot-fill). They live in different spaces and err differently → likely beats
   either alone. Needs a small change in `aic_search` to run two encoders and
   merge candidate lists.
2. **Better NMT for Track B**: vinai-translate-vi2en (BARTpho, VI-specialized) or
   NLLB-1.3B. The 0.2182→0.3333 gap is translation quality.
3. **so400m** if its VI beats 0.2182 (pending this session).
4. **Bigger GT set**: 33 queries is a first signal, not a leaderboard. Expand.

## Environment note (transformers 5.14.1)

Installed `transformers` resolved to **5.14.1** (very new). Two gotchas handled:
`SiglipModel.get_image_features` returns a `ModelOutput` (use `.pooler_output`);
the T5 slow tokenizer (envit5) fails to load (`Unigram(vocab dict)`), so Track B
used NLLB (fast tokenizer). Consider pinning transformers for the contest image.
