# CONTRACT - Retrieval W3 Hybrid Fusion

> **Role:** AI Retrieval Engineer
> **Phase / Week:** Phase 1 - Foundation / W3 (2026-06-02 -> 2026-06-08)
> **Branch:** `feature/W3-retrieval-hybrid-fusion`
> **Review Buddy:** Leader
> **Status:** PENDING LEADER APPROVAL
> **Source brief:** `docs/TaskBrief/RetrievalEngineer/phase1/w3.md`

## Goal

Implement the W3 retrieval-owned search layer for hybrid candidates:

- Extract RRF into `backend/search/fusion.py`.
- Add ASR BM25/FTS search in `backend/search/asr_search.py`.
- Add object metadata filtering in `backend/search/object_filter.py`.
- Refactor `backend/search/hybrid_search.py` to combine OpenCLIP, OCR, ASR, object, and an empty caption placeholder.

## Ownership Boundary

Retrieval owns:

- `backend/search/fusion.py`
- `backend/search/hybrid_search.py`
- `backend/search/asr_search.py`
- `backend/search/object_filter.py`
- Retrieval-focused tests under `tests/`

Retrieval does not own in this task:

- `backend/database/schema.sql`
- `backend/api/routes.py`
- `GET /api/frame/{frame_id}` expansion
- ASR/object offline pipelines
- LLM query parser output
- UI preview/temporal components

## Interface Contract

### Fusion

```python
def rrf(ranked_lists: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    ...

def rrf_fuse(
    channel_results: dict[str, list[dict]],
    top_k: int = 100,
    k: int = 60,
) -> list[dict]:
    ...
```

RRF uses `1 / (k + rank)`, keeps unique `frame_id`, preserves `channel_scores` and `evidence`, and must not mutate input results.

### ASR

```python
class AsrIndexUnavailable(RuntimeError):
    ...

def search_asr(
    keywords: list[str],
    top_k: int = 200,
    video_ids: list[str] | None = None,
) -> list[dict]:
    ...
```

ASR searches `asr_fts` first, falls back to `LIKE`, joins segments to frames by `video_id` and timestamp coverage, and returns `evidence.asr_matches`.

### Object

```python
class ObjectIndexUnavailable(RuntimeError):
    ...

def filter_by_objects(
    objects: list[dict],
    top_k: int = 200,
    video_ids: list[str] | None = None,
) -> list[dict]:
    ...
```

Object filtering follows the Leader schema: one detected instance per row; `min_count` is computed with `COUNT(*)`, not a stored `count` column.

## Failure Semantics

- Missing ASR data/table/index -> `asr_data_not_available`.
- Missing object data/table/index -> `object_data_not_available`.
- Missing OCR index keeps W2 behavior -> `ocr_data_not_available`.
- A missing channel must not discard results from available channels.
- `models_used` must only claim ASR/object when those channels contribute scores.

## Non-Goals

- No weighted fusion default in W3 day 1.
- No real SigLIP implementation in W3 day 1.
- No caption search implementation; return an empty caption channel.
- No VLM rerank or event/temporal endpoint.
- No real OpenCLIP quality claim unless run on non-mock artifacts with sufficient GPU/RAM.

## Acceptance Criteria

- RRF has deterministic unit tests.
- ASR/object services have fixture tests for match, video scope, and data-missing behavior.
- W2 OCR hybrid tests continue to pass.
- W3 Leader integration tests continue to pass.
- Ruff, compileall, and CodeGraph sync pass before PR.
