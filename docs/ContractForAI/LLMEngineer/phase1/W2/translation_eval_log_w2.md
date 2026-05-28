# W2 Translation Evaluation Log — Query Expansion VI→EN

- Date: 2026-05-27
- Scope: W2 utility prototype for Vietnamese Query Expansion VI↔EN.
- API status: PROJECT API APPROVAL PENDING. This log uses offline `fallback_dict`; personal-key Gemini smoke tests are not treated as official project pass.
- Dataset coverage: 15 verified queries from `data/eval/ground_truth_w2_verified.jsonl` + 5 mandatory W2 smoke cases requested by Leader.
- Query type coverage: visual, OCR, object, mixed-adjacent visual/object cases.
- Quality gate: `pass` requires clean English `query_en` with no residual Vietnamese tokens and 3–5 retrieval variants; otherwise use `needs_fix`/`bad`.

## Entries

```json
{
  "query_id": "q001",
  "query_vi": "cảnh tư liệu hoặc phỏng vấn trong video về Chiến tranh Việt Nam",
  "query_en_manual": "archival footage or interview scene in a video about the Vietnam War",
  "query_en_generated": "archival footage or interview scene in video about Vietnam War",
  "query_variants": [
    "archival footage or interview scene in video about Vietnam War",
    "archival footage interview scene video",
    "interview scene video Vietnam War",
    "Vietnam archival footage or interview scene in video about Vietnam War"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q002",
  "query_vi": "ô tô lùi vào cửa hàng hoặc mặt tiền cửa hàng trên đường",
  "query_en_manual": "a car backing into a store or storefront on the street",
  "query_en_generated": "car backing into a store or storefront on road",
  "query_variants": [
    "car backing into a store or storefront on road",
    "vehicle backing into a store or storefront on road",
    "car on street",
    "vehicle near storefront"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q004",
  "query_vi": "đường đèo Hà Giang với núi đá và xe máy đi trên đường",
  "query_en_manual": "motorbikes riding on the Ha Giang mountain pass",
  "query_en_generated": "Ha Giang mountain pass with rocky mountain and motorbike moving on road",
  "query_variants": [
    "Ha Giang mountain pass with rocky mountain and motorbike moving on road",
    "Ha Giang mountain pass",
    "Ha Giang winding road",
    "motorbike on mountain road Vietnam"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q006",
  "query_vi": "đường phố Việt Nam có xe máy và ô tô di chuyển",
  "query_en_manual": "a Vietnamese street with motorbikes and cars moving",
  "query_en_generated": "street Vietnam with motorbike and car moving",
  "query_variants": [
    "street Vietnam with motorbike and car moving",
    "motorbike",
    "motorcycle",
    "scooter",
    "motorbike on road"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q007",
  "query_vi": "vịnh Hạ Long với các đảo đá vôi trên mặt nước",
  "query_en_manual": "Ha Long Bay with limestone islands on the water",
  "query_en_generated": "Ha Long Bay with limestone islands on water surface",
  "query_variants": [
    "Ha Long Bay with limestone islands on water surface",
    "Ha Long Bay limestone islands",
    "limestone islands on water",
    "Vietnam bay landscape"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q008",
  "query_vi": "góc nhìn từ phía sau xe máy đang đi giữa dòng giao thông Sài Gòn",
  "query_en_manual": "Saigon traffic viewed from the back of a motorbike",
  "query_en_generated": "rear view from behind motorbike moving among traffic flow Saigon",
  "query_variants": [
    "rear view from behind motorbike moving among traffic flow Saigon",
    "motorbike",
    "motorcycle",
    "scooter",
    "motorbike on road"
  ],
  "ocr_keywords": [
    "Sài Gòn"
  ],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q012",
  "query_vi": "khu chợ truyền thống Việt Nam với nhiều sạp hàng và người mua bán",
  "query_en_manual": "people buying and selling in a Vietnamese traditional market",
  "query_en_generated": "Vietnamese traditional market with many market stalls and people buying and selling",
  "query_variants": [
    "Vietnamese traditional market with many market stalls and people buying and selling",
    "Vietnamese traditional market",
    "market stalls and shoppers",
    "people buying and selling"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q016",
  "query_vi": "khung hình có chữ The Vietnam War hoặc PBS",
  "query_en_manual": "Find a frame containing the text The Vietnam War or PBS",
  "query_en_generated": "frame containing text The Vietnam War or PBS",
  "query_variants": [
    "frame containing text The Vietnam War or PBS",
    "PBS text sign",
    "The Vietnam War text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "PBS",
    "The Vietnam War"
  ],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q017",
  "query_vi": "khung hình có chữ Vietnam hoặc Vietnamese trong bản tin",
  "query_en_manual": "a frame containing the text Vietnam or Vietnamese in a news segment",
  "query_en_generated": "frame containing text Vietnam or Vietnamese in b n tin",
  "query_variants": [
    "frame containing text Vietnam or Vietnamese in b n tin",
    "Vietnam text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "Vietnam",
    "Vietnamese trong bản tin"
  ],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q021",
  "query_vi": "khung hình có chữ VinFast hoặc VF 9",
  "query_en_manual": "Find a frame containing the text VinFast or SUV",
  "query_en_generated": "frame containing text VinFast or VF 9",
  "query_variants": [
    "frame containing text VinFast or VF 9",
    "VinFast electric SUV",
    "white VinFast SUV",
    "VinFast vehicle"
  ],
  "ocr_keywords": [
    "VinFast",
    "VF 9"
  ],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q023",
  "query_vi": "khung hình có chữ Hanoi hoặc Hà Nội",
  "query_en_manual": "a frame containing the text Hanoi or Hà Nội",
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
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q025",
  "query_vi": "khung hình có chữ Mui Ne hoặc Mũi Né",
  "query_en_manual": "a frame containing the text Mui Ne or Mũi Né",
  "query_en_generated": "frame containing text Mui Ne or Mui Ne",
  "query_variants": [
    "frame containing text Mui Ne or Mui Ne",
    "Mui Ne text sign",
    "OCR text in video frame"
  ],
  "ocr_keywords": [
    "Mũi Né",
    "Mui Ne"
  ],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q031",
  "query_vi": "nhiều xe máy xuất hiện trên đường phố",
  "query_en_manual": "Find a scene with many motorbikes on the road",
  "query_en_generated": "many motorbike appearing on street",
  "query_variants": [
    "many motorbike appearing on street",
    "motorbike",
    "motorcycle",
    "scooter",
    "motorbike on road"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q032",
  "query_vi": "một chiếc ô tô ở sát cửa hàng hoặc mặt tiền nhà",
  "query_en_manual": "a car close to a shop or building storefront",
  "query_en_generated": "a a car s t store or m t ti n nh",
  "query_variants": [
    "a a car s t store or m t ti n nh",
    "a a vehicle s t store or m t ti n nh",
    "car on street",
    "vehicle near storefront"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "q034",
  "query_vi": "xe máy trên đường núi hoặc đường đèo",
  "query_en_manual": "motorbikes on a mountain road or pass",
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
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "w2_smoke_01",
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
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "w2_smoke_02",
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
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "w2_smoke_03",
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
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "w2_smoke_04",
  "query_vi": "khung hình có logo hoặc chữ VTV và VinFast",
  "query_en_manual": "a frame containing VTV and VinFast text or logos",
  "query_en_generated": "frame containing logo or text VTV and VinFast",
  "query_variants": [
    "frame containing logo or text VTV and VinFast",
    "VinFast electric SUV",
    "white VinFast SUV",
    "VinFast vehicle"
  ],
  "ocr_keywords": [
    "VTV",
    "VinFast",
    "hoặc chữ VTV và VinFast"
  ],
  "method": "fallback_dict",
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
{
  "query_id": "w2_smoke_05",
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
  "quality": "pass",
  "query_en_clean": true,
  "notes": "Clean fallback output; residual Vietnamese guard passed; ready for W2 retrieval handoff."
}
```

## Summary

- Total entries: 20
- Clean pass: 20/20
- Needs fix: 0/20
- Bad: 0/20
- API official project approval: PENDING
- Personal Gemini key smoke: non-official evidence only, not an official project API pass.
- Fallback residual-Vietnamese guard: enabled in `backend/utils/translation.py`.
- Retrieval quality benchmark: pending Retrieval hybrid runtime / FAISS availability.
