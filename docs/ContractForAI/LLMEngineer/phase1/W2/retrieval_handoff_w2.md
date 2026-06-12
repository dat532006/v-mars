# W2 Retrieval Handoff — LLM Query Expansion Payload

> Scope: Utility prototype W2 for M08 → M09 handoff. This is not the full production QueryPlan parser planned for W3.
>
> Runtime integration note: automatic server-side translation before CLIP search is deferred to W3 / Retrieval-Leader integration. W2 delivers utility functions and payload examples for early hybrid testing.

## Contract rule

- `query_vi`: original Vietnamese query for logging/UI and OCR fallback context.
- `query_en`: primary English query for OpenCLIP/SigLIP vector search.
- `query_variants_en`: 3–5 concise English variants for vector expansion.
- `ocr_keywords`: preserved Vietnamese/proper-noun/OCR terms for OCR BM25/fuzzy search.
- OCR or mixed queries should boost `ocr_keywords`; Retrieval must not rely only on translated English text.
- Do not encode raw Vietnamese into OpenCLIP when `query_en` is available, except as a logged fallback experiment.

## Sample payloads

```json
{
  "query_vi": "xe máy đỏ",
  "query_en": "red motorbike",
  "query_variants_en": ["red motorbike", "red motorcycle", "red scooter", "motorbike on road"],
  "ocr_keywords": []
}
{
  "query_vi": "biển hiệu UBND phường 5 màu đỏ",
  "query_en": "red UBND ward 5 sign",
  "query_variants_en": ["red UBND ward 5 sign", "UBND text sign", "OCR text in video frame"],
  "ocr_keywords": ["UBND"]
}
{
  "query_vi": "khung hình có chữ Vietnam hoặc Vietnamese trong bản tin",
  "query_en": "frame containing text Vietnam or Vietnamese in news broadcast",
  "query_variants_en": [
    "frame containing text Vietnam or Vietnamese in news broadcast",
    "Vietnam text sign",
    "Vietnamese text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": ["Vietnam", "Vietnamese"]
}
{
  "query_vi": "khung hình có chữ Mũi Né hoặc Mui Ne",
  "query_en": "frame containing text Mui Ne",
  "query_variants_en": ["frame containing text Mui Ne", "Mui Ne text sign", "OCR text in video frame"],
  "ocr_keywords": ["Mũi Né", "Mui Ne"]
}
{
  "query_vi": "một chiếc ô tô ở sát cửa hàng hoặc mặt tiền nhà",
  "query_en": "a car close to a shop or building storefront",
  "query_variants_en": [
    "a car close to a shop or building storefront",
    "a vehicle close to a shop or building storefront",
    "car on street",
    "vehicle near storefront",
    "vehicle on road"
  ],
  "ocr_keywords": []
}
{
  "query_vi": "xe do chay nhanh giua cac toa nha cao tang tai Sai Gon",
  "query_en": "red vehicle riding fast among high-rise buildings in Saigon",
  "query_variants_en": [
    "red vehicle riding fast among high-rise buildings in Saigon",
    "car on street",
    "vehicle near storefront",
    "vehicle on road"
  ],
  "ocr_keywords": []
}
```

## Known limitations

- Official project API approval is pending; personal-key smoke tests are non-official evidence only.
- API path is disabled by default and should only run with `ENABLE_EXTERNAL_API=true` plus approved credentials.
- Fallback dictionary is a W2 best-effort utility, not a production Vietnamese parser.
- No-accent support is limited to review-v2 stress cases and should be expanded in W3 if needed.
- Retrieval-quality benchmark is pending `hybrid_search.py`, FAISS runtime, and OCR text index.
- Runtime integration into `/api/search` is deferred to W3 / Retrieval-Leader owner.
