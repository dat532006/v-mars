# W3 Auto-translate Wire Proposal for `/api/search`

> Owner proposal: LLM/Agent Engineer
> Merge owner: Leader
> Status: proposal only, `routes.py` not modified in this branch

## Goal

When the request has only `query`/`query_vi` and does not provide `query_en` or `query_variants_en`, the backend should call W3 `query_parser` before vector search. This prevents raw Vietnamese from being encoded by OpenCLIP when a fallback English query can be generated.

## Proposed behavior

1. Keep existing request contract fields unchanged:
   - `query`
   - `query_vi`
   - `query_en`
   - `query_variants_en`
   - `ocr_keywords`
   - `filters.scope_id`
2. If `query_en` or `query_variants_en` already exists, trust the caller payload.
3. If both are missing, call:

```python
from backend.search.query_parser import build_search_payload

payload = build_search_payload(
    request.query_vi or request.query,
    scope_id=request.filters.scope_id or settings.default_scope_id,
)
```

4. Use `payload["query_en"]` and `payload["query_variants_en"]` for vector search, `payload["ocr_keywords"]` for OCR search, and `payload["objects"]` for object-aware routing when Retrieval enables it.
5. Return `payload["query_plan"]` in response `data.query_plan` for transparent debugging.
6. Keep `translation_not_available` only when parser returns empty `query_en` or fails unexpectedly.

## Minimal patch snippet for Leader review

```python
# backend/api/routes.py
from backend.search.query_parser import build_search_payload


def _build_query_plan(request: SearchRequest) -> dict[str, Any]:
    translated_query = _get_translated_query(request)
    if translated_query:
        return {
            "query_vi": request.query_vi or request.query,
            "query_en": translated_query,
            "query_variants_en": request.query_variants_en,
            "vector_query": translated_query,
            "query_type": "hybrid" if request.filters.use_ocr else "visual",
            "ocr_keywords": request.ocr_keywords,
            "objects": [],
            "scope_id": request.filters.scope_id or settings.default_scope_id,
        }

    payload = build_search_payload(
        request.query_vi or request.query,
        scope_id=request.filters.scope_id or settings.default_scope_id,
    )
    plan = payload["query_plan"]
    plan["query_variants_en"] = payload["query_variants_en"]
    plan["vector_query"] = payload["query_en"] or request.query
    return plan
```

For dispatch into `hybrid_search`, Leader can either mutate local kwargs from `query_plan` or add a helper that resolves effective query fields before `_dispatch_hybrid()`.

## Risk / dependency

- This proposal touches Leader-owned `routes.py`; LLM branch should not merge it without approval.
- Retrieval should verify whether it wants canonical `query_variants` or API-facing `query_variants_en` in the final QueryPlan response.
- If parser import fails, route should fallback to current W2 behavior and append `translation_not_available`.
