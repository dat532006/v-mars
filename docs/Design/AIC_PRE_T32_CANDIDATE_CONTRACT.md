# AIC pre-T3.2 candidate contract

Status: **contract locked; experimental opt-in implementation present;
production default still absent**.

This record originally resolved LA-C01 and the design portion of LA-C06 without
loading OCR. The follow-up implementation now loads
`runs/ocr/ocr_keyframes.jsonl` only when the request explicitly sets
`experimental_ocr=true`. It does not add an RRF arm or alter `DEFAULT_ARMS`,
corpus defaults, slot filling, or the gate-off result order.

## Decision: candidate-generating channel (Option B)

T3.2 is intended to rescue an on-screen-text hit even when that frame is
outside the visual top-N. Therefore an implementation restricted to reranking
the existing visual pool (Option A) cannot meet the intent.

The experimental order is:

```text
ranked supplemental top-K keyed by (video_id, n)
→ AuthoritativeFrameResolver → exact CorpusRow
→ union with visual candidates
→ dedupe by (video_id, shipped frame_idx)
→ compute every union row's visual score in that arm
→ apply a benchmark-selected supplemental contribution
→ existing slot filling
```

`backend/aic/candidate_pool.py` remains channel-neutral. The opt-in caller and
OCR-specific identity/evidence rules live in `backend/aic/ocr_channel.py` and
`backend/aic/ocr_index.py`; `backend/aic/service.py` keeps the old byte-exact
fast path when the flag is false.

## Score contract

- Supplemental BM25 is normalized to `[0, 1]` by `BM25Index`.
- A supplemental-only row must have its visual score computed from the same arm
  corpus/query vector; absence from visual top-N does not mean visual score zero.
- The supplemental contribution is applied after identity union/dedupe and
  before existing slot filling, inside each configured arm. It is not a fourth
  RRF arm.
- Weight, top-K and score calibration belong to a versioned T3.2 config. The
  experimental hypothesis is `top_k=300`, `weight=0.10`, `video=20`, `shot=2`,
  `target=arm2`; it is not a production weight and cannot be promoted without
  acceptance evidence.

## Bounds and duplicate identity

- Lexical search requires explicit `top_k`; candidate union requires explicit
  `max_candidates`.
- Production diversity remains authoritative. The experimental OCR lexical
  list has explicit resource/duplicate bounds (`20` per video and `2` per
  authoritative shot) before union; these do not filter the visual candidates,
  are recorded in `RUN.json`, and remain non-production hypotheses.
- Final candidate identity is `(video_id, frame_idx)`. Multiple ordinals `n`
  that resolve to one shipped frame collapse to one final candidate. Visual
  identity wins a cross-channel tie; otherwise the earlier supplemental rank
  wins.

## Gate-off invariant

When the supplemental channel is inactive or has no rows, its union call returns
the exact visual row objects in the exact order supplied. Tests compare a
deterministic byte serialization, including a deliberate duplicate, so this
preparation cannot silently clean up or reorder the existing baseline.

## Missing/corrupt artifact policy

The experimental T3.2 implementation follows the service's existing
first-class degraded semantics:

- gate off: do not open the artifact; emit no OCR warning; preserve baseline;
- gate on with missing/corrupt/incomplete artifact: continue visual retrieval
  only with `degraded=true` and an explicit warning naming the failed OCR gate,
  artifact and reason;
- never report an OCR contribution or successful OCR gate in that state;
- never silently fall back.

This policy follows current `AicSearchService` arm-failure behavior. The
versioned benchmark CLI rejects an OCR-enabled degraded run; whether the live
official contest preflight should additionally reject one remains a cross-lane
release decision and is not implemented here.
