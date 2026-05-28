# W2 Retrieval Handoff — LLM Query Expansion Payload

> Scope: Utility prototype W2 for M08 → M09 handoff. This is not the full production QueryPlan parser planned for W3.
>
> Runtime integration note: automatic server-side translation before CLIP search is deferred to W3 / Retrieval integration. W2 only delivers the utility and payload contract for early hybrid testing.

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
    "red scooter",
    "motorbike on road"
  ],
  "ocr_keywords": []
}
```

```json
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
```

```json
{
  "query_vi": "biển UBND",
  "query_en": "UBND sign",
  "query_variants_en": [
    "UBND sign",
    "UBND text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "UBND"
  ]
}
```

```json
{
  "query_vi": "khung hình có chữ VinFast hoặc VF 9",
  "query_en": "frame containing text VinFast or VF 9",
  "query_variants_en": [
    "frame containing text VinFast or VF 9",
    "VinFast electric SUV",
    "white VinFast SUV",
    "VinFast vehicle"
  ],
  "ocr_keywords": [
    "VinFast",
    "VF 9"
  ]
}
```

```json
{
  "query_vi": "khung hình có logo hoặc chữ VTV World",
  "query_en": "frame containing logo or text VTV World",
  "query_variants_en": [
    "frame containing logo or text VTV World",
    "VTV text sign",
    "VTV World text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "VTV",
    "VTV World"
  ]
}
```

```json
{
  "query_vi": "3 người mặc áo xanh",
  "query_en": "three people wearing blue shirts",
  "query_variants_en": [
    "three people wearing blue shirts",
    "three people in blue shirts",
    "group of three people",
    "people wearing blue clothes"
  ],
  "ocr_keywords": []
}
```

```json
{
  "query_vi": "khung hình có chữ Hanoi hoặc Hà Nội",
  "query_en": "frame containing text Hanoi",
  "query_variants_en": [
    "frame containing text Hanoi",
    "Hanoi text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "Hà Nội",
    "Hanoi"
  ]
}
```

```json
{
  "query_vi": "cảnh đường đèo Hà Giang có xe máy và phong cảnh núi đá",
  "query_en": "Ha Giang mountain pass with motorbike and rocky mountain scenery",
  "query_variants_en": [
    "Ha Giang mountain pass with motorbike and rocky mountain scenery",
    "Ha Giang mountain pass",
    "Ha Giang winding road",
    "motorbike on mountain road Vietnam"
  ],
  "ocr_keywords": []
}
```

## Known limitations

- Official project API approval is pending; personal-key smoke tests are non-official evidence only.
- API path is disabled by default and should only run with `ENABLE_EXTERNAL_API=true` plus approved Gemini/OpenAI credentials.
- Fallback dictionary is a W2 best-effort utility, not a production Vietnamese parser.
- OCR/retrieval quality benchmark is pending `hybrid_search.py`, real FAISS runtime, and OCR text index from Retrieval/Multimedia.
- This handoff only defines payload shape and field routing for early hybrid testing.
- Runtime integration (tự động sinh `query_en` trước CLIP) KHÔNG thuộc W2: utility chỉ được gọi khi search-path owner (Leader/Retrieval) wire vào `/api/search`. Theo taskbrief 2.6D đây là W3 production `query_parser.py`; W2 chỉ bàn giao utility + payload contract.
