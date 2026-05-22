# Prompt Engineering Log — LLM W1 Query Decomposition

> Source: user-provided Gemini API console run after retry.
> Model: `gemini-2.5-flash`
> Execution mode: Gemini API runtime script.
> Scope: q001–q020.
> Note: HTTP 503 lines were transient service errors and the script retried successfully where a final PASS was printed. They are not counted as prompt failures.

## Summary from current runtime run

- Completed final statuses observed: 20/20
- Passed: 16/20
- Failed under current automatic judge: 4/20
- Passing queries observed: q001–q015, q019
- Failed queries observed: q016, q017, q018, q020
- Acceptance threshold: `overall_pass >= 15/20`
- Acceptance status: PASS for W1 prototype threshold because 16/20 passed.

## Important interpretation

The 4 failed queries are OCR-focused queries. The earlier judge was strict for visual-object content and may mark OCR queries as failed when OCR keywords/text exist but visual objects are empty. The updated `scripts/run_prompt_test_20.py` treats OCR keyword extraction, `attributes.text`, or high `ocr_bm25` weight as valid content correctness for OCR queries.

## 20-query test table

| query_id | prompt_version | model | valid_json | type_correct | objects_correct | answer_mode_correct | pass | notes |
|---|---|---|---|---|---|---|---|---|
| q001 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console. |
| q002 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console. |
| q003 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console. |
| q004 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console. |
| q005 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console. |
| q006 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console. |
| q007 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console after retry. |
| q008 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console after transient HTTP 503 retry. |
| q009 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console after transient HTTP 503 retry. |
| q010 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console after transient HTTP 503 retry. |
| q011 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console. |
| q012 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console after transient HTTP 503 retry. |
| q013 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console after transient HTTP 503 retry. |
| q014 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console. |
| q015 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console. |
| q016 | v1 | gemini-2.5-flash | yes | needs_review | needs_review | yes | no | Observed FAIL under earlier automatic judge; OCR-focused query should be rerun/rejudged with OCR-aware judge. |
| q017 | v1 | gemini-2.5-flash | yes | needs_review | needs_review | yes | no | Observed FAIL under earlier automatic judge; OCR-focused query should be rerun/rejudged with OCR-aware judge. |
| q018 | v1 | gemini-2.5-flash | yes | needs_review | needs_review | yes | no | Observed FAIL under earlier automatic judge; OCR-focused query should be rerun/rejudged with OCR-aware judge. |
| q019 | v1 | gemini-2.5-flash | yes | yes | yes | yes | yes | Observed PASS in runtime console. |
| q020 | v1 | gemini-2.5-flash | yes | needs_review | needs_review | yes | no | Observed FAIL under earlier automatic judge; OCR-focused query should be rerun/rejudged with OCR-aware judge. |
