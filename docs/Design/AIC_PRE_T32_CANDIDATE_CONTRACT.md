# AIC pre-T3.2 candidate contract

Status: **contract locked; OCR production integration absent**.

This record resolves LA-C01 and the design portion of LA-C06. It does not load
`runs/ocr/ocr_keyframes.jsonl`, call lexical search from production, add an arm,
or alter `DEFAULT_ARMS`, RRF, corpus defaults, slot filling, or result ordering.

## Decision: candidate-generating channel (Option B)

T3.2 is intended to rescue an on-screen-text hit even when that frame is
outside the visual top-N. Therefore an implementation restricted to reranking
the existing visual pool (Option A) cannot meet the intent.

The future order is:

```text
ranked supplemental top-K keyed by (video_id, n)
→ AuthoritativeFrameResolver → exact CorpusRow
→ union with visual candidates
→ dedupe by (video_id, shipped frame_idx)
→ compute every union row's visual score in that arm
→ apply a benchmark-selected supplemental contribution
→ existing slot filling
```

`backend/aic/candidate_pool.py` implements only the channel-neutral union step.
It has no OCR dependency or production caller.

## Score contract

- Supplemental BM25 is normalized to `[0, 1]` by `BM25Index`.
- A supplemental-only row must have its visual score computed from the same arm
  corpus/query vector; absence from visual top-N does not mean visual score zero.
- The supplemental contribution is applied after identity union/dedupe and
  before existing slot filling, inside each configured arm. It is not a fourth
  RRF arm.
- Weight, top-K and any score calibration belong to a versioned T3.2 config and
  require Lane B benchmark evidence. This branch defines no production weight.

## Bounds and duplicate identity

- Lexical search requires explicit `top_k`; candidate union requires explicit
  `max_candidates`.
- No new per-video or per-shot cap is introduced before slot filling: current
  production diversity remains authoritative until benchmark evidence supports
  another cap.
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

The future T3.2 implementation must follow the service's existing first-class
degraded semantics:

- gate off: do not open the artifact; emit no OCR warning; preserve baseline;
- gate on with missing/corrupt/incomplete artifact: continue visual retrieval
  only with `degraded=true` and an explicit warning naming the failed OCR gate,
  artifact and reason;
- never report an OCR contribution or successful OCR gate in that state;
- never silently fall back.

This policy follows current `AicSearchService` arm-failure behavior. Whether an
official contest preflight should additionally reject a degraded OCR-enabled
review remains a cross-lane release decision and is not implemented here.
