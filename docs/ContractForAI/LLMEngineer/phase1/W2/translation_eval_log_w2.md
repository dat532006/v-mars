# W2 Translation Evaluation Log — Query Expansion VI↔EN

> Scope: 20-entry W2 translation/expansion quality log regenerated after review v2.
> Method: `fallback_dict` only; official Gemini/OpenAI API approval remains pending.
> Quality gate: `pass` requires `query_en_clean=true`, no residual Vietnamese/decomposed fragments, 3–5 variants, and preserved OCR keywords for OCR/mixed text queries.

## Summary

- Entries evaluated: 20
- Clean pass: 20/20
- Needs fix: 0
- Bad/blocked: 0
- API status: official project API approval pending; no official API pass is claimed in this log.
- Review v2 stress cases covered: `chó mèo`, `phường`, `tòa nhà`, `bản tin`, `Mui Ne/Hoi An/Saigon` dedupe, no-accent `xe/nhanh`.

## Entries

```json
{
  "query_id": "q001",
  "type": "visual",
  "query_vi": "cảnh tư liệu hoặc phỏng vấn trong video về Chiến tranh Việt Nam",
  "query_en_manual": "archival footage or interview scene in video about Vietnam War",
  "query_en_generated": "archival footage or interview scene in video about Vietnam War",
  "query_variants": [
    "archival footage or interview scene in video about Vietnam War",
    "archival footage interview scene video",
    "interview scene video Vietnam War",
    "Vietnam archival footage or interview scene in video about Vietnam War",
    "Vietnam visual scene"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q002",
  "type": "visual",
  "query_vi": "ô tô lùi vào cửa hàng hoặc storefront trên đường",
  "query_en_manual": "car backing into a store or storefront on road",
  "query_en_generated": "car backing into a store or storefront on road",
  "query_variants": [
    "car backing into a store or storefront on road",
    "vehicle backing into a store or storefront on road",
    "car on street",
    "vehicle near storefront",
    "vehicle on road"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q004",
  "type": "mixed",
  "query_vi": "đường đèo Hà Giang với núi đá và xe máy đang đi trên đường",
  "query_en_manual": "Ha Giang mountain pass with rocky mountain and motorbike moving on road",
  "query_en_generated": "Ha Giang mountain pass with rocky mountain and motorbike moving on road",
  "query_variants": [
    "Ha Giang mountain pass with rocky mountain and motorbike moving on road",
    "Ha Giang mountain pass",
    "Ha Giang winding road",
    "motorbike on mountain road Vietnam"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q007",
  "type": "visual",
  "query_vi": "vịnh Hạ Long với các đảo đá vôi trên mặt nước",
  "query_en_manual": "Ha Long Bay with limestone islands on water surface",
  "query_en_generated": "Ha Long Bay with limestone islands on water surface",
  "query_variants": [
    "Ha Long Bay with limestone islands on water surface",
    "Ha Long Bay limestone islands",
    "limestone islands on water",
    "Vietnam bay landscape"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q008",
  "type": "object",
  "query_vi": "xe máy trên đường núi hoặc đường đèo",
  "query_en_manual": "motorbike on mountain road or mountain road pass",
  "query_en_generated": "motorbike on mountain road or mountain road pass",
  "query_variants": [
    "motorbike on mountain road or mountain road pass",
    "motorbike",
    "motorcycle",
    "scooter",
    "motorbike on road"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q012",
  "type": "visual",
  "query_vi": "khu chợ truyền thống Việt Nam có nhiều sạp hàng",
  "query_en_manual": "Vietnamese traditional market with many market stalls",
  "query_en_generated": "Vietnamese traditional market with many market stalls",
  "query_variants": [
    "Vietnamese traditional market with many market stalls",
    "Vietnamese traditional market",
    "market stalls and shoppers",
    "people buying and selling"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q017",
  "type": "ocr",
  "query_vi": "khung hình có chữ Vietnam hoặc Vietnamese trong bản tin",
  "query_en_manual": "frame containing text Vietnam or Vietnamese in news broadcast",
  "query_en_generated": "frame containing text Vietnam or Vietnamese in news broadcast",
  "query_variants": [
    "frame containing text Vietnam or Vietnamese in news broadcast",
    "Vietnam text sign",
    "Vietnamese text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "Vietnam",
    "Vietnamese"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q021",
  "type": "ocr",
  "query_vi": "khung hình có chữ Hanoi hoặc Hà Nội",
  "query_en_manual": "frame containing text Hanoi",
  "query_en_generated": "frame containing text Hanoi",
  "query_variants": [
    "frame containing text Hanoi",
    "Hanoi text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "Hà Nội",
    "Hanoi"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q023",
  "type": "ocr",
  "query_vi": "khung hình có chữ Saigon hoặc Sài Gòn",
  "query_en_manual": "frame containing text Saigon",
  "query_en_generated": "frame containing text Saigon",
  "query_variants": [
    "frame containing text Saigon",
    "Saigon text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "Sài Gòn",
    "Saigon"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q025",
  "type": "ocr",
  "query_vi": "khung hình có chữ Mũi Né hoặc Mui Ne",
  "query_en_manual": "frame containing text Mui Ne",
  "query_en_generated": "frame containing text Mui Ne",
  "query_variants": [
    "frame containing text Mui Ne",
    "Mui Ne text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "Mũi Né",
    "Mui Ne"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q026",
  "type": "ocr",
  "query_vi": "khung hình có chữ Hội An hoặc Hoi An",
  "query_en_manual": "frame containing text Hoi An",
  "query_en_generated": "frame containing text Hoi An",
  "query_variants": [
    "frame containing text Hoi An",
    "Hoi An text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "Hội An",
    "Hoi An"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q031",
  "type": "object",
  "query_vi": "các con chó mèo",
  "query_en_manual": "cats and dogs",
  "query_en_generated": "cats and dogs",
  "query_variants": [
    "cats and dogs",
    "cats dogs",
    "Vietnam cats and dogs",
    "Vietnam visual scene"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q032",
  "type": "mixed",
  "query_vi": "ô tô quan sát mặt tiền nhà",
  "query_en_manual": "car near house facade",
  "query_en_generated": "car near house facade",
  "query_variants": [
    "car near house facade",
    "vehicle near house facade",
    "car on street",
    "vehicle near storefront",
    "vehicle on road"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q033",
  "type": "ocr",
  "query_vi": "biển hiệu UBND phường 5 màu đỏ",
  "query_en_manual": "red UBND ward 5 sign",
  "query_en_generated": "red UBND ward 5 sign",
  "query_variants": [
    "red UBND ward 5 sign",
    "UBND text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "UBND"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "q034",
  "type": "mixed",
  "query_vi": "xe máy chạy nhanh giữa các tòa nhà cao tầng tại Sài Gòn",
  "query_en_manual": "motorbike riding fast among high-rise buildings in Saigon",
  "query_en_generated": "motorbike riding fast among high-rise buildings in Saigon",
  "query_variants": [
    "motorbike riding fast among high-rise buildings in Saigon",
    "motorcycle riding in Saigon street",
    "motorbike among high-rise buildings",
    "urban motorbike traffic in Saigon",
    "motorbike on city road"
  ],
  "ocr_keywords": [
    "Sài Gòn"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "w2_smoke_01",
  "type": "object",
  "query_vi": "xe máy đỏ",
  "query_en_manual": "red motorbike",
  "query_en_generated": "red motorbike",
  "query_variants": [
    "red motorbike",
    "red motorcycle",
    "red scooter",
    "motorbike on road"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "w2_smoke_02",
  "type": "visual",
  "query_vi": "đường đèo Hà Giang",
  "query_en_manual": "Ha Giang mountain pass",
  "query_en_generated": "Ha Giang mountain pass",
  "query_variants": [
    "Ha Giang mountain pass",
    "Ha Giang winding road",
    "motorbike on mountain road Vietnam"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "w2_smoke_03",
  "type": "ocr",
  "query_vi": "biển UBND",
  "query_en_manual": "UBND sign",
  "query_en_generated": "UBND sign",
  "query_variants": [
    "UBND sign",
    "UBND text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "UBND"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "w2_smoke_04",
  "type": "ocr",
  "query_vi": "khung hình có logo hoặc chữ VTV World",
  "query_en_manual": "frame containing logo or text VTV World",
  "query_en_generated": "frame containing logo or text VTV World",
  "query_variants": [
    "frame containing logo or text VTV World",
    "VTV text sign",
    "VTV World text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "VTV",
    "VTV World"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```

```json
{
  "query_id": "w2_smoke_05",
  "type": "object",
  "query_vi": "3 người mặc áo xanh",
  "query_en_manual": "three people wearing blue shirts",
  "query_en_generated": "three people wearing blue shirts",
  "query_variants": [
    "three people wearing blue shirts",
    "three people in blue shirts",
    "group of three people",
    "people wearing blue clothes"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "V2 regenerated entry: token-level guard removed decomposed Vietnamese fragments; variants capped 3-5; OCR keywords preserved when present."
}
```
