# Contract — W4 Retrieval SigLIP + Fusion V2 + Search Similar

> **Role:** Retrieval Engineer / Cường\
> **Branch:** `feature/W4-retrieval-siglip-fusion-similar`\
> **Base:** `origin/develop` (`a310972`)\
> **Status:** ✅ APPROVED (2026-06-16) — người duyệt: dat532006 (Leader, qua phiên review)\
> **Scope:** Task 4.1, 4.2, 4.3 from `docs/TaskBrief/RetrievalEngineer/phase1/w4.md`

> **Quyết định Leader P0-2 (2026-06-16, option A — adopt):** 4 file Leader-owned mà nhánh đã sửa (`backend/api/models.py`, `backend/api/routes.py`, `scripts/benchmark.py`, `docs/Architecture/api_contract.md`) được Leader **adopt diff** làm điểm chạm Leader-merge (nội dung additive/backward-safe, đã review). Merge→develop hiện là **fast-forward sạch** (develop đứng yên ở base; nhánh `feature/W4-leader-mock-benchmark` đã merge hết; retrieval additive, `rerank_mode`/`hit@10` còn nguyên). PR Leader sau nếu re-touch 4 file phải **giữ bản `search_similar` của retrieval**.
>
> **Quality gate RT-P1-1 vẫn OPEN:** code-ready nhưng CHƯA chứng minh `hybrid_weighted p@10 ≥ vector_only` — chờ ≥50 GT + benchmark thật (Leader 4.8). **KHÔNG claim KPI/MVP4** tới khi `kpi_claimable=true`.

## Objectives

- Add optional SigLIP visual channel without overwriting OpenCLIP artifacts.
- Fix RT-P1-1 by adding dynamic weighted fusion and reducing noisy fallback OCR/ASR keywords.
- Move image-to-image similar search into Retrieval-owned service logic and respect scope filters.
- Keep benchmark quality claims gated by `quality_claimable`, `kpi_claimable`, `hit@10 >= 0.5`, `MRR >= 0.4`, and at least 50 verified GT.

## Interface Changes

- `SearchFilters.fusion_method`: `auto | rrf | weighted`, default `auto`.
- `SearchRequest.asr_keywords`: optional ASR keyword handoff from LLM/parser.
- `SearchRequest.query_type`: optional query type override for fusion.
- `SimilarSearchRequest.scope_id` and `video_ids`: scope-aware similar search.
- `meta.models_used` may include `siglip_faiss` only when results contain `channel_scores.siglip`.

## Implementation Rules

- Fusion weights live in `configs/fusion_weights.w4.json`; code must not hard-code presets.
- `fusion_method=rrf` preserves W3 RRF baseline.
- `fusion_method=weighted` uses normalized per-channel scores and falls back to RRF if config/preset is unavailable.
- `fusion_method=auto` uses weighted fusion only when a valid query-type preset resolves.
- Explicit `ocr_keywords` and `asr_keywords` must be preserved exactly after trimming empty values.
- Fallback OCR/ASR keywords must drop full raw phrase, stopwords, and cap at 6 tokens.
- SigLIP artifacts are additive/versioned under `data/embeddings/siglip` and `data/indexes/siglip_*`; generated artifacts are not committed.

## Non-goals

- No VLM rerank implementation; LLM owns `backend/search/rerank.py`.
- No dense sampling integration until Multimedia W4 branch merges; dense SigLIP must use a later version such as `v002`.
- No claim that W4 quality gate passes until Lead/GPU benchmark proves it.
- No schema changes.

## Verification

- Unit tests for weighted fusion, keyword filtering, similar search, and SigLIP CLI guards.
- Regression tests for W3 hybrid/parser/search contracts.
- API smoke for `/api/search` with RRF/weighted/SigLIP-missing and `/api/search/similar` with scope.
- Lead/GPU benchmark compares `vector_only`, `hybrid_rrf`, `hybrid_weighted`, and `visual_siglip`.
