# LLM W2 Query Expansion Contract — VI↔EN Prototype

> Role: LLM/Agent Engineer  
> Phase: 1 — Foundation  
> Week: W2 (26/5 → 1/6/2026)  
> Milestone: MVP2 — Vietnamese Query Expansion VI↔EN  
> Branch target: `feature/W2-llm-query-expansion`  
> Status: IMPLEMENTED — review v2 blockers fixed; runtime wiring deferred to W3 with Leader/Retrieval.

## Scope Boundary

This contract covers only the W2 prototype for Vietnamese query translation/expansion and Retrieval handoff. It does not implement the production M08 QueryPlan parser or runtime wiring into `/api/search`.

## Checklist Files

| File | Status | Purpose |
|---|---:|---|
| `docs/ContractForAI/LLMEngineer/phase1/W2/llm_w2_query_expansion_contract.md` | UPDATED | Contract and status sync. |
| `backend/utils/translation.py` | UPDATED | Public W2 utility functions. |
| `backend/utils/translation_dict.py` | NEW | Split fallback dictionary to keep `translation.py` under 200 lines. |
| `tests/test_translation.py` | UPDATED | Required + review-v2 regression tests. |
| `docs/ContractForAI/LLMEngineer/phase1/W2/translation_eval_log_w2.md` | UPDATED | Honest 20-entry translation eval log. |
| `docs/ContractForAI/LLMEngineer/phase1/W2/retrieval_handoff_w2.md` | UPDATED | Clean payload examples for Retrieval. |

## API Status Decision

- Official Gemini/OpenAI API approval is still pending.
- API path remains disabled by default and only runs when `ENABLE_EXTERNAL_API=true`.
- Default model name in code is `gemini-2.5-flash`, but personal-key smoke tests are non-official evidence only.
- No official API pass is claimed by W2 LLM.

## Public API

```python
translate_vi_to_en(query: str) -> str
generate_query_variants(query_vi: str, query_en: str | None = None) -> list[str]
extract_ocr_keywords(query_vi: str) -> list[str]
```

## Field Routing

| Field | Destination | Rule |
|---|---|---|
| `query_vi` | UI/log/OCR fallback | Preserve original Vietnamese. |
| `query_en` | OpenCLIP/SigLIP vector search | Use instead of raw Vietnamese when available. |
| `query_variants_en` | Vector expansion | 3–5 clean English variants. |
| `ocr_keywords` | OCR BM25/FTS | Preserve screen text, brands, acronyms, and proper nouns. |

## Review v2 Fixes

- `_clean_english()` now uses Unicode tokenization before filtering; it no longer decomposes Vietnamese words into fragments such as `ch m o`, `ph ng`, or `t a nh`.
- No-accent Vietnamese residual tokens such as `xe`, `nhanh`, `toa`, `nha`, and `ban tin` are mapped or guarded.
- OCR cue extraction stops before context tails, so `Vietnamese trong bản tin` becomes `Vietnamese`.
- Generic romanized duplicate dedupe handles `Mui Ne`, `Hoi An`, `Hanoi`, and `Saigon`, not only Hanoi.
- Eval log is regenerated from the fixed utility and uses `query_en_clean` as a quality gate.

## Risk Log

| Risk | Mitigation | Status |
|---|---|---:|
| Dịch mất OCR keyword | Protected list + cue-based OCR extraction. | Done/Mitigated |
| Raw Vietnamese or decomposed fragments encoded into vector search | Unicode token guard + no-accent residual guard + eval gate. | Done/Mitigated |
| Variants quá rộng hoặc quá ít | 3–5 variants, dedupe, concrete-to-broad. | Done/Mitigated |
| API blocked / overclaim | Official API pass remains pending; fallback is default. | Active/Pending |
| W2/W3 scope drift | Runtime integration deferred to W3. | Active/Pending |
| Retrieval quality benchmark blocked | Pending hybrid_search.py + real FAISS/OCR runtime. | Active/Pending |
| New package drift | No new runtime packages; standard library only. | Done/Mitigated |
| File >200 lines | Dictionary split into `translation_dict.py`; `translation.py` remains below 200 lines. | Done/Mitigated |
