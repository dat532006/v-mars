# LLM W2 Query Expansion Contract — VI↔EN Prototype

> Role: LLM/Agent Engineer
> Phase: 1 — Foundation
> Week: W2 (26/5 → 1/6/2026)
> Milestone: MVP2 — Vietnamese Query Expansion VI↔EN
> Branch target: `feature/W2-llm-query-expansion`
> Status: IMPLEMENTED — review v2 fixes applied; runtime wiring remains deferred to W3 with Leader/Retrieval.

---

## 1. Scope Boundary

This contract covers the W2 utility prototype for Vietnamese query translation, query expansion, OCR keyword preservation, and Retrieval handoff.

In scope:

- Translate Vietnamese query intent into concise English query text for OpenCLIP/SigLIP vector search.
- Preserve OCR/proper-noun keywords for OCR BM25/fuzzy search.
- Provide `backend/utils/translation.py` with three public functions:
  - `translate_vi_to_en(query: str) -> str`
  - `generate_query_variants(query_vi: str, query_en: str | None = None) -> list[str]`
  - `extract_ocr_keywords(query_vi: str) -> list[str]`
- Provide a 20-entry evaluation log using canonical `data/eval/queries.jsonl` rows.
- Provide Retrieval handoff payload examples.

Out of scope:

- Full production M08 QueryPlan parser.
- Production `backend/search/query_parser.py`.
- Runtime wiring into `/api/search`; this remains W3 / Retrieval-Leader integration.
- DB schema, FAISS index, OCR artifacts, or ground-truth changes.

---

## 2. Checklist Files

| File | Status | Purpose |
|---|---:|---|
| `docs/ContractForAI/LLMEngineer/phase1/W2/llm_w2_query_expansion_contract.md` | Updated | Contract and review-v2 state. |
| `backend/utils/translation.py` | Updated | W2 public translation/variant/OCR utility. |
| `backend/utils/translation_dict.py` | New | Offline fallback dictionaries split from utility code. |
| `backend/utils/translation_rules.py` | New | Internal fallback/API/cleaning implementation split so public `translation.py` stays compact. |
| `docs/ContractForAI/LLMEngineer/phase1/W2/translation_eval_log_w2.md` | Updated | Canonical 20-entry eval log. |
| `docs/ContractForAI/LLMEngineer/phase1/W2/retrieval_handoff_w2.md` | Updated | Payload examples and handoff rules for Retrieval. |
| `tests/test_translation.py` | Updated | Unit tests for W2 review-v2 blockers. |

---

## 3. API Status Decision

- Official Gemini/OpenAI project API approval remains **PENDING**.
- The committed utility defaults to offline `fallback_dict` unless `ENABLE_EXTERNAL_API=true`.
- Personal-key smoke tests are non-official evidence only and must not be reported as project API approval.
- Default model when the API path is explicitly enabled is `gemini-2.5-flash`, configurable via `GEMINI_MODEL`.

---

## 4. Translation Strategy

Field routing:

| Field | Destination | Rule |
|---|---|---|
| `query_vi` | UI/log/OCR fallback | Preserve original Vietnamese. |
| `query_en` | OpenCLIP/SigLIP vector search | Use instead of raw Vietnamese when available. |
| `query_variants_en` | Vector expansion | Use 3–5 concise English variants. |
| `ocr_keywords` | OCR BM25/fuzzy search | Preserve exact OCR/proper-name terms. |

Fallback behavior:

- Phrase replacement is applied before word replacement.
- Protected terms and romanized place names are preserved.
- `_clean_english()` uses token-level filtering to avoid decomposed Vietnamese fragments such as `ph ng`, `t a nh`, or `m t ti n nh`.
- A limited no-accent fallback is supported for the review-v2 stress cases: `xe do chay nhanh...`, `bien hieu...`, and `o to quan sat...`.
- If a query is outside dictionary coverage, output remains best-effort W2 utility output, not production natural translation.

---

## 5. Review-v2 Risk Log

| Risk | Mitigation | Status |
|---|---|---:|
| Eval log claim pass with non-canonical or copied evidence | Regenerated 20 entries from canonical `queries.jsonl`; notes are entry-specific. | Done/Mitigated |
| Decomposed Vietnamese fragments pass as ASCII tokens | Token-level cleaner + residual token guard; tests cover `ph ng`, `t a nh`, `m t ti n nh`. | Done/Mitigated |
| No-accent Vietnamese query leaks raw tokens | Added limited no-accent phrases/words for review-v2 stress cases. | Done/Mitigated |
| OCR cue over-extracts context | `CONTEXT_TAIL_RE` trims context tails such as `trong bản tin`; tests cover Vietnam/Vietnamese. | Done/Mitigated |
| Duplicate romanized entity forms | Generic `or X or X` dedupe with raw-string regex; tests cover Hanoi/Hoi An/Mui Ne/Saigon. | Done/Mitigated |
| Regex escape characters become literal control chars | Raw strings rewritten; byte-scan test asserts no control bytes. | Done/Mitigated |
| API status overclaim | Official project API remains pending; personal-key smoke is not official approval. | Active/Pending |
| Runtime search-path integration | Deferred to W3 / Retrieval-Leader owner. | Active/Pending |

---

## 6. Dependencies Status

| Dependency | Owner | Current status | Impact |
|---|---|---|---|
| Official API key approval | Leader | Pending | API path remains disabled by default. |
| Hybrid endpoint / `hybrid_search.py` | Retrieval | Pending | Retrieval-quality benchmark remains pending. |
| OCR text index | Multimedia/Retrieval | Pending | OCR keyword field can be generated but BM25 validation waits for index. |
| 28 verified ground truth queries | W1/Leader | Available | Can run quality benchmark after Retrieval path is wired. |

---

## 7. Validation Required Before Push

```bash
python -m py_compile backend/utils/translation.py backend/utils/translation_rules.py backend/utils/translation_dict.py tests/test_translation.py
python -c "import backend.utils.translation; print('Import OK')"
python -c "import pathlib; files=['backend/utils/translation.py','backend/utils/translation_rules.py']; print({f:[hex(c) for c in pathlib.Path(f).read_bytes() if c<9 or 9<c<10 or 10<c<13 or 13<c<32] for f in files})"
python manual_test_translation_v2.py
ruff check backend/utils/translation.py backend/utils/translation_rules.py backend/utils/translation_dict.py tests/test_translation.py
ruff format --check backend/utils/translation.py backend/utils/translation_rules.py backend/utils/translation_dict.py tests/test_translation.py
git diff --check
```

Expected key outputs:

- `Import OK`
- `[]` for control-byte scan
- `=== V2 REVIEW SMOKE PASS ===`
- `git diff --check` prints no errors
