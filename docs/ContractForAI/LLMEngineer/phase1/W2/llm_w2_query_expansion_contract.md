# LLM W2 Query Expansion Contract — VI↔EN Prototype

> Role: LLM/Agent Engineer  
> Phase: 1 — Foundation  
> Week: W2 (26/5 → 1/6/2026)  
> Milestone: MVP2 — Vietnamese Query Expansion VI↔EN  
> Branch target: `feature/W2-llm-query-expansion`  
> Status: IMPLEMENTED — code/eval/handoff committed on `feature/W2-llm-query-expansion`; pending re-review after blocker fixes. Runtime wiring deferred to W3 with Leader/Retrieval.

---

## 1. Scope Boundary

This contract covers only the W2 prototype for Vietnamese query translation/expansion and Retrieval handoff.

In scope:

- Define VI→EN translation strategy for OpenCLIP vector search.
- Preserve OCR keywords / proper nouns for OCR BM25.
- Plan `backend/utils/translation.py` with three public functions.
- Plan 20-query translation evaluation log.
- Plan Retrieval handoff payload.

Out of scope:

- Do not implement full `QueryPlan` parser.
- Do not implement production M08 `backend/search/query_parser.py`.
- Do not change DB schema, FAISS index, OCR artifacts, or benchmark ground truth.
- Do not encode raw Vietnamese into OpenCLIP when `query_en` is available.

---

## 2. Checklist Files

| File | Status | Purpose |
|---|---:|---|
| `docs/ContractForAI/LLMEngineer/phase1/W2/llm_w2_query_expansion_contract.md` | [NEW] | This contract and approval gate. |
| `backend/utils/translation.py` | [NEW] | W2 translation/variant/OCR keyword utility after approval. |
| `docs/ContractForAI/LLMEngineer/phase1/W2/translation_eval_log_w2.md` | [NEW] | 20-query evaluation log after implementation. |
| `docs/ContractForAI/LLMEngineer/phase1/W2/retrieval_handoff_w2.md` | [NEW] | Payload examples and handoff rules for Retrieval. |

---

## 3. API Status Decision

Current runtime check:

- `GEMINI_API_KEY`: not detected in project runtime.
- `GOOGLE_API_KEY`: not detected in project runtime.
- `ENABLE_EXTERNAL_API`: not assumed enabled.

Decision for W2 implementation:

- Gemini Flash API status: **NO / BLOCKED in current project runtime**.
- Do not claim official project API translation pass until Leader provides and approves an API key.
- Personal-key smoke tests may be recorded only as non-official local validation.
- Default method must be `fallback_dict` with offline-only behavior.
- API path may exist only behind this explicit guard:

```python
os.getenv("ENABLE_EXTERNAL_API", "false").lower() == "true"
```

If API is requested but unavailable, the evaluation log must record `method: "blocked"` with reason, then use fallback output for generated fields.

---

## 4. Micro-task Breakdown and Risk Assessment

### Task 2.6A — Translation Strategy VI→EN

Input:

- `query_vi` from `data/eval/queries.jsonl` or UI/query batch.
- W1 manual translations from `docs/ContractForAI/LLMEngineer/phase1/W1/translation_score_caveat_notes.md`.
- API contract fields from `docs/Architecture/api_contract.md`.

Output:

- Strategy note inside this contract and later `retrieval_handoff_w2.md`.
- Field split: `query_en` / `query_variants_en` for vector, `ocr_keywords` for OCR BM25, `query_vi` for original log/UI.

Handoff owner:

- Retrieval Engineer and Leader.

Specific risks:

- API key may be missing; mitigation: default offline fallback dictionary.
- Translation may remove OCR evidence such as `UBND`, `VTV`, `VinFast`; mitigation: protected list + `extract_ocr_keywords()`.
- Raw Vietnamese may accidentally enter OpenCLIP; mitigation: residual-Vietnamese guard, explicit handoff rule, and tests.

### Task 2.6B — `backend/utils/translation.py` [NEW]

Input:

- Vietnamese query string.
- Fallback dictionary for common colors, objects, vehicles, places, actions, OCR/proper nouns.
- Optional approved API runtime only when enabled by environment.

Output:

- `translate_vi_to_en(query: str) -> str`
- `generate_query_variants(query_vi: str, query_en: str | None = None) -> list[str]`
- `extract_ocr_keywords(query_vi: str) -> list[str]`

Handoff owner:

- Retrieval Engineer uses outputs for `hybrid_search.py`.
- Leader uses outputs for API payload and benchmark log.

Specific risks:

- File exceeds 200 lines; mitigation: keep utility compact or split dictionary later if needed.
- Hidden network call in fallback; mitigation: fallback dictionary must never call network.
- External package drift; mitigation: no new `pip install`, use standard library only.
- API status overclaim; mitigation: only log official API pass after approved project key/runtime works.

### Task 2.6C — 20-query Evaluation Log

Input:

- `data/eval/queries.jsonl` with 50 seed queries plus QA/temporal seeds.
- `data/eval/ground_truth_w2_verified.jsonl` with 28 verified query/frame entries.
- W1 manual translation notes; do not remake the 20 manual translations.

Output:

- `docs/ContractForAI/LLMEngineer/phase1/W2/translation_eval_log_w2.md` with one JSON-like entry per query:

```json
{
  "query_id": "q006",
  "query_vi": "...",
  "query_en_manual": "...",
  "query_en_generated": "...",
  "query_variants": ["..."],
  "ocr_keywords": [],
  "method": "gemini_api|fallback_dict|manual|blocked",
  "quality": "pass|needs_fix|bad|blocked",
  "query_en_clean": true,
  "notes": "..."
}
```

Required coverage:

- Verified queries from ground truth.
- Four types: `visual`, `ocr`, `object`, `mixed`.
- Required cases:
  - `xe máy đỏ` → `red motorbike`, `red motorcycle`, `red scooter` variants.
  - `đường đèo Hà Giang` → preserve `Ha Giang`.
  - `biển UBND` → `ocr_keywords: ["UBND"]`, not translated away.
  - `VTV` / `VinFast` → preserved.
  - `3 người mặc áo xanh` → `three people wearing blue shirts`.

Handoff owner:

- Leader for W2 evidence log.
- Retrieval Engineer for sample payload behavior.

Specific risks:

- Some required ad-hoc tests may not exist as exact rows in `queries.jsonl`; mitigation: include exact required cases as manual test rows or notes in the eval log while prioritizing 20 benchmark queries from verified data.
- Quality benchmark may be blocked if hybrid endpoint is not ready; mitigation: log translation quality now and mark retrieval-quality benchmark pending.

### Task 2.6D — Retrieval Handoff

Input:

- Translation utility outputs.
- API contract `/api/search` optional fields: `query_vi`, `query_en`, `query_variants_en`, `ocr_keywords`.
- Dependency map rule: LLM sends vector/OCR field split to Retrieval.

Output:

- `docs/ContractForAI/LLMEngineer/phase1/W2/retrieval_handoff_w2.md` with payload examples:

```json
{
  "query_vi": "...",
  "query_en": "...",
  "query_variants_en": ["...", "..."],
  "ocr_keywords": ["UBND", "VTV"]
}
```

Handoff owner:

- Retrieval Engineer, especially for `hybrid_search.py` and OCR BM25 boosting.

Specific risks:

- OCR-type query may be treated as translation-only; mitigation: handoff rule says OCR query must boost `ocr_keywords` and not only use vector translation.
- Scope may drift into W3 production parser; mitigation: document this as W2 utility prototype, not production M08 QueryPlan.

---

## 5. Translation Strategy

Primary path after approval:

- Gemini Flash API can be used only if Leader approves runtime and API key is present.
- It must follow M08 prompt intent: produce English query for CLIP/OpenCLIP, variants, and preserved OCR keywords.
- Any API failure/rate limit must fall back to dictionary output and be logged clearly.

Default W2 path now:

- Offline fallback dictionary/rule-based phrase replacement.
- Preserve protected terms before translation.
- Produce short English query strings optimized for OpenCLIP visual retrieval.
- Generate 3–5 variants from specific to broader query forms.
- Apply residual-Vietnamese guard so `query_en` does not contain raw Vietnamese tokens before vector handoff.

Field routing:

| Field | Destination | Rule |
|---|---|---|
| `query_vi` | UI/log/OCR fallback | Original Vietnamese is preserved. |
| `query_en` | OpenCLIP vector search | Use this instead of raw Vietnamese when available. |
| `query_variants_en` | OpenCLIP vector search expansion | Use top 3–5 variants only. |
| `ocr_keywords` | OCR BM25 / FTS | Preserve exact Vietnamese/proper noun/screen text terms. |

---

## 6. Fallback Dictionary Scope

Fallback dictionary must cover at least these categories.

Colors:

- `đỏ` → `red`
- `xanh` → `blue` / context-specific `green` when necessary later
- `vàng` → `yellow`
- `trắng` → `white`
- `đen` → `black`
- `cam` → `orange`
- `tím` → `purple`

Vehicles:

- `xe máy` → `motorbike`
- `ô tô` / `xe hơi` → `car`
- `xe đạp` → `bicycle`
- `thuyền` → `boat`
- `tàu` → `ship` / `train` depending later context
- `xe buýt` → `bus`

Places/scenes:

- `đường phố` → `street`
- `chợ` → `market`
- `biển` → `sea` or `sign` depending OCR context; OCR contexts must preserve keyword separately
- `núi` → `mountain`
- `đèo` → `mountain pass`
- `làng` → `village`
- `phố cổ` → `old town`

Actions:

- `đi` → `walking` / `going`
- `chạy` → `running` / `riding` depending object context
- `đứng` → `standing`
- `ngồi` → `sitting`
- `mua bán` → `buying and selling`

Protected list — never translate away:

- `UBND`
- `VTV`
- `VTV4`
- `VNA`
- `VinFast`
- `Hà Nội`
- `Hội An`
- `Mũi Né`
- `Ha Giang`
- `Saigon`
- `PBS`
- `Agent Orange`

Implementation note:

- Protected terms should be detected first and returned by `extract_ocr_keywords()` when they appear in the query.
- Some protected terms may also appear inside `query_en` unchanged for vector/context compatibility.
- Cue-based OCR extraction should preserve text after cues such as `chữ`, `text`, `logo`, `biển`, and `dòng chữ`, including Title-case tokens like `Vietnam`, `Vietnamese`, and `Hanoi`.

---

## 7. Planned Code Skeleton

```python
"""Vietnamese query translation helpers for V-MARS W2 prototype."""

from __future__ import annotations

import os
import re

_PROTECTED_TERMS: tuple[str, ...] = (...)
_FALLBACK_DICT: dict[str, str] = {...}


def extract_ocr_keywords(query_vi: str) -> list[str]:
    """Extract OCR/proper-name keywords that should stay unchanged."""
    # 1. Match protected terms.
    # 2. Match all-uppercase tokens like UBND, VTV, PBS.
    # 3. Match brand/location aliases like VinFast, VF8, VF9, Hà Nội.
    # 4. Extract cue-based visible text after chữ/text/logo/biển/dòng chữ.
    # 5. Deduplicate while preserving order.


def translate_vi_to_en(query: str) -> str:
    """Translate a Vietnamese query into an English visual-search query."""
    # 1. If ENABLE_EXTERNAL_API is true, call approved API path only.
    # 2. If API is unavailable/fails, continue to fallback dictionary.
    # 3. Preserve protected terms and build a compact English phrase.
    # 4. Apply residual-Vietnamese guard before returning query_en.


def generate_query_variants(query_vi: str, query_en: str | None = None) -> list[str]:
    """Generate 3-5 English query variants for vector retrieval."""
    # 1. Use special-case patterns for required tests.
    # 2. Include query_en first when valid.
    # 3. Add concrete synonyms before broad scene variants.
    # 4. Limit to five variants and remove duplicates.
```

---

## 8. Risk Log

| Risk | Mitigation | Status |
|---|---|---:|
| Dịch mất OCR keyword | `extract_ocr_keywords()` + protected list plus cue-based OCR text extraction. | Done/Mitigated |
| Variants quá rộng | Limit 3–5 variants, concrete before broad, dedupe and cap output. | Done/Mitigated |
| API blocked | Use fallback dictionary by default; official project API approval remains pending; personal-key smoke is non-official only. | Active/Pending |
| Lẫn scope W2 với M08 W3 | Do not implement full QueryPlan parser; runtime integration deferred to W3 per handoff note. | Active/Pending |
| OCR/hybrid not ready | Translation eval can run; retrieval-quality benchmark marked pending. | Active/Pending |
| Raw Vietnamese encoded into OpenCLIP | Fallback adds residual-Vietnamese guard; eval gate marks outputs clean before pass. | Done/Mitigated |
| New package needed | No package additions; standard library only. | Done/Mitigated |
| File >200 lines | `translation.py` kept below 200 lines after rework. | Done/Mitigated |
| Mock benchmark artifact misread as LLM evidence | Mock benchmark removed/relabelled; LLM evidence is translation eval + manual smoke. | Done/Mitigated |

---

## 9. Dependencies Status

| Dependency | Owner | Current status | Impact |
|---|---|---|---|
| API key approval for Gemini/OpenAI | Leader | Waiting / not detected in current project runtime | API path blocked by default; fallback is default. |
| Hybrid endpoint / `hybrid_search.py` | Retrieval | Waiting | Quality benchmark may be pending. |
| OCR keywords/sample OCR data | Multimedia | Parallel handoff expected | OCR examples can be generated, but BM25 validation waits for OCR data. |
| 28 verified ground truth queries | W1/Leader | Available in `ground_truth_w2_verified.jsonl` | Can run real benchmark after utility + retrieval path are ready. |

---

## 10. Post-approval Execution Order

Approved and implemented for W2 utility scope:

1. Implement `extract_ocr_keywords()` first because Retrieval needs OCR BM25 fields.
2. Implement fallback dictionary and `translate_vi_to_en()` with API disabled by default.
3. Implement `generate_query_variants()` with required case handling and 3–5 limit.
4. Run manual unit checks from the task brief.
5. Create `translation_eval_log_w2.md` using 20 queries and required edge cases.
6. Create `retrieval_handoff_w2.md` with 5–10 payload examples.
7. Run lint/format/import checks where available.
8. Run benchmark only if retrieval/hybrid path is ready; otherwise log benchmark pending.
9. Commit on `feature/W2-llm-query-expansion` and request re-review.

---

## 11. Approval Gate

The initial contract gate was approved before implementation.

Current next action:

- Re-review blocker fixes.
- Do not wire runtime search integration in W2 unless Leader/Retrieval explicitly takes ownership.
