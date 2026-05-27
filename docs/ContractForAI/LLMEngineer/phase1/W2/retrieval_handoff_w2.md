# W2 Retrieval Handoff — LLM Query Expansion Payload

> Scope: Utility prototype W2 for M08 → M09 handoff. This is not the full production QueryPlan parser planned for W3.

## Contract rule

- `query_vi`: original Vietnamese query for logging/UI and OCR fallback context.
- `query_en`: primary English query for OpenCLIP/SigLIP vector search.
- `query_variants_en`: 3–5 concise English variants for vector search expansion.
- `ocr_keywords`: preserved Vietnamese/proper-noun/OCR terms for OCR BM25/fuzzy search.
- When query type is OCR or mixed with visible text, Retrieval should boost `ocr_keywords` and must not rely only on translated English text.
- Do not encode raw Vietnamese into OpenCLIP when `query_en` is available, except as a logged fallback experiment.

## Sample payloads

```json
{
  "query_vi": "xe máy đỏ",
  "query_en": "red motorbike",
  "query_variants_en": [
    "red motorbike",
    "red motorcycle",
    "red scooter"
  ],
  "ocr_keywords": []
}
{
  "query_vi": "đường đèo Hà Giang",
  "query_en": "Ha Giang mountain pass",
  "query_variants_en": [
    "Ha Giang mountain pass",
    "Ha Giang winding road",
    "motorbike on mountain road Vietnam"
  ],
  "ocr_keywords": []
}
{
  "query_vi": "biển UBND",
  "query_en": "UBND sign",
  "query_variants_en": [
    "UBND sign",
    "Vietnamese government sign",
    "person near UBND sign"
  ],
  "ocr_keywords": [
    "UBND"
  ]
}
{
  "query_vi": "khung hình có chữ VinFast hoặc VF 9",
  "query_en": "frame containing text VinFast hoặc VF 9",
  "query_variants_en": [
    "VinFast electric SUV",
    "VinFast vehicle",
    "white VinFast SUV",
    "frame containing text VinFast hoặc VF 9"
  ],
  "ocr_keywords": [
    "VinFast",
    "VF 9"
  ]
}
{
  "query_vi": "khung hình có logo hoặc chữ VTV World",
  "query_en": "frame containing logo or text VTV World",
  "query_variants_en": [
    "VTV news frame",
    "VTV logo text",
    "Vietnam television news",
    "frame containing logo or text VTV World"
  ],
  "ocr_keywords": [
    "VTV"
  ]
}
{
  "query_vi": "3 người mặc áo xanh",
  "query_en": "three people wearing blue shirts",
  "query_variants_en": [
    "three people wearing blue shirts",
    "three people in blue clothes"
  ],
  "ocr_keywords": []
}
{
  "query_vi": "khung hình có chữ Hanoi hoặc Hà Nội",
  "query_en": "frame containing text Hanoi hoặc Hanoi",
  "query_variants_en": [
    "frame containing text Hanoi hoặc Hanoi"
  ],
  "ocr_keywords": [
    "Hà Nội"
  ]
}
{
  "query_vi": "cảnh đường đèo Hà Giang có xe máy và phong cảnh núi đá",
  "query_en": "cảnh Ha Giang mountain pass có motorbike và phong cảnh mountain đá",
  "query_variants_en": [
    "Ha Giang mountain pass",
    "Ha Giang winding road",
    "motorbike on mountain road Vietnam",
    "cảnh Ha Giang mountain pass có motorbike và phong cảnh mountain đá"
  ],
  "ocr_keywords": []
}
```

## Known limitations

- API path is disabled by default and should only run with `ENABLE_EXTERNAL_API=true` plus approved Gemini/OpenAI credentials.
- Fallback dictionary is intentionally small; it covers W2 smoke/eval queries but is not a production Vietnamese parser.
- OCR quality benchmark is pending `hybrid_search.py` and OCR text index from Retrieval/Multimedia.
- This handoff only defines payload shape and field routing for early hybrid testing.
- Runtime integration (tự động sinh `query_en` trước CLIP) KHÔNG thuộc W2: utility chỉ được gọi khi search-path owner (Leader/Retrieval) wire vào `/api/search`. Theo taskbrief 2.6D đây là W3 production `query_parser.py`. Không wire `translation.py` hiện tại vào live trước khi fix lỗi residual-Vietnamese (xem findings BLOCKER-1).
