# Evaluation Experiment Log

## 2026-05-27 — LLM W2 Query Expansion Review-v2 Fix

- Owner: LLM/Agent Engineer
- Change: Resolved review-v2 blockers in W2 VI↔EN query expansion utility.
- Files:
  - `backend/utils/translation.py`
  - `backend/utils/translation_dict.py`
  - `backend/utils/translation_rules.py`
  - `tests/test_translation.py`
  - `docs/ContractForAI/LLMEngineer/phase1/W2/translation_eval_log_w2.md`
  - `docs/ContractForAI/LLMEngineer/phase1/W2/retrieval_handoff_w2.md`
- Method:
  - Offline fallback dictionary remains default with `ENABLE_EXTERNAL_API=false`.
  - Official project API approval remains pending.
  - Personal-key smoke tests are not used as official project API evidence.
- Review-v2 fixes:
  - Replaced loose substring test with token/regex-based fragment checks.
  - Regenerated eval log from canonical `data/eval/queries.jsonl` rows.
  - Fixed token-level cleaning to avoid decomposed Vietnamese fragments.
  - Added limited no-accent handling for review-v2 stress cases.
  - Rewrote raw-string regexes and added control-byte scan test.
  - Cleaned contract claims and trailing whitespace.
- Validation:
  - Manual review-v2 smoke: PASS.
  - Control-byte scan: PASS (`[]`).
  - Import / py_compile: PASS.
  - Retrieval-quality benchmark: PENDING Retrieval hybrid runtime.
