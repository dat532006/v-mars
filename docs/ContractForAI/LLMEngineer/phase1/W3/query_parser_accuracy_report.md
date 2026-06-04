# W3 Query Parser Accuracy Report

> Owner: LLM/Agent Engineer  
> Module: M08 Query Understanding  
> Scope: Offline regex fallback parser, API disabled by default

## Summary

- Implemented `backend/search/query_parser.py` and `backend/search/query_parser_rules.py`.
- Reused W2 public APIs only:
  - `translate_vi_to_en()`
  - `generate_query_variants()`
  - `extract_ocr_keywords()`
- External Gemini parser remains disabled unless `ENABLE_EXTERNAL_API=true` and `GEMINI_API_KEY`/`GOOGLE_API_KEY` is present.
- Current environment has no key, so validation evidence is for `parse_method="regex_fallback"` only.

## QueryPlan schema covered

The parser returns these fields:

```json
{
  "original_query": "str",
  "query_vi": "str",
  "query_en": "str",
  "query_variants": ["str"],
  "ocr_keywords": ["str"],
  "objects": ["str"],
  "object_counts": {"object": 1},
  "attributes": {"color": "red"},
  "scene": "str",
  "action": "str",
  "query_type": "kis|qa|temporal|visual|ocr|asr|object|mixed|unknown",
  "answer_mode": "frame|text|segment",
  "scope_id": "str",
  "search_strategy": {
    "boost_visual": 1.0,
    "boost_ocr": 1.0,
    "boost_asr": 1.0,
    "boost_object": 1.0,
    "use_vlm_rerank": true
  },
  "parse_method": "regex_fallback",
  "parse_warnings": []
}
```

## 20-query validation set

| # | Query | Expected type | Expected answer_mode | Result |
|---|---|---|---|---|
| 1 | xe máy đỏ | object | frame | PASS |
| 2 | biển hiệu UBND phường 5 màu đỏ | mixed | frame | PASS |
| 3 | khung hình có chữ Vietnam hoặc Vietnamese trong bản tin | mixed | frame | PASS |
| 4 | người nói về biến đổi khí hậu | asr | frame | PASS |
| 5 | ai đang phát biểu trong video | mixed | text | PASS |
| 6 | khi xe đỏ chạy qua tòa nhà cao tầng | mixed | segment | PASS |
| 7 | tìm frame có 3 người mặc áo xanh | mixed | frame | PASS |
| 8 | video nào có cảnh chợ truyền thống Việt Nam | kis | frame | PASS |
| 9 | ở đâu có vịnh Hạ Long | qa | text | PASS |
| 10 | chuỗi cảnh xe di chuyển trên đường núi | temporal | segment | PASS |
| 11 | logo VTV xuất hiện trên bản tin | ocr | frame | PASS |
| 12 | một chiếc ô tô ở sát cửa hàng hoặc mặt tiền nhà | object | frame | PASS |
| 13 | đường đèo Hà Giang | visual | frame | PASS |
| 14 | ba người mặc áo xanh đứng trước biển UBND | mixed | frame | PASS |
| 15 | nghe thấy âm thanh lễ hội | asr | frame | PASS |
| 16 | khung hình nào có text PBS | mixed | frame | PASS |
| 17 | bao nhiêu người xuất hiện trong cảnh | qa | text | PASS |
| 18 | sau khi thuyền đi qua mặt nước | temporal | segment | PASS |
| 19 | VinFast VF9 màu trắng được trưng bày | mixed | frame | PASS |
| 20 | cảnh phong cảnh du lịch ngắn | visual | frame | PASS |

Accuracy on test gate: **20/20 = 100%** for expected query_type and answer_mode.

## Validation commands

```bash
python -m pytest tests/test_translation.py tests/test_query_parser.py -q
# 10 passed in 0.17s

python -m py_compile backend/search/query_parser.py backend/search/query_parser_rules.py tests/test_query_parser.py
# PASS
```

`ruff` was not available in the local runtime:

```bash
python -m ruff check backend/search/query_parser.py backend/search/query_parser_rules.py tests/test_query_parser.py
# No module named ruff
```

## Known limitations

- Regex fallback is deterministic but still heuristic; it does not perform deep event reasoning.
- ASR support only classifies ASR-intent and sets channel boosts. There is no ASR index integration evidence yet.
- `query_type="mixed"` is intentionally conservative when multiple signals match, to avoid routing the query into only one channel.
- API path is implemented defensively but not counted as evidence without approved credentials and runtime smoke test.
