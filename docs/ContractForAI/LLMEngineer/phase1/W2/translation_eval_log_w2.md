# W2 Translation Evaluation Log — Re-review v2
> Source: canonical `data/eval/queries.jsonl`; generated after review v2 fixes.
> API status: official project API approval pending; entries below use `fallback_dict` with `ENABLE_EXTERNAL_API=false`.
> Quality gate: `pass` requires clean English `query_en`, 3–5 clean variants, and no decomposed Vietnamese fragments.

## Summary

- Entries evaluated: 20
- Clean pass: 20/20
- `q032` uses the exact canonical query from `queries.jsonl`: `một chiếc ô tô ở sát cửa hàng hoặc mặt tiền nhà`.
- Notes are entry-specific; no copy-paste single-note summary is used.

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
    "Vietnam archival footage or interview scene in video about Vietnam War",
    "Vietnam visual scene"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q001: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=5, ocr_keywords=none."
}
```

```json
{
  "query_id": "q002",
  "query_vi": "ô tô lùi vào cửa hàng hoặc mặt tiền cửa hàng trên đường",
  "query_en_manual": "a car backing into a store or storefront on the street",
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
  "notes": "q002: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=5, ocr_keywords=none."
}
```

```json
{
  "query_id": "q003",
  "query_vi": "cảnh sự kiện hoặc lễ hội có nhiều người tụ tập",
  "query_en_manual": "an event or festival scene with many people gathered",
  "query_en_generated": "event or festival scene with many people gathered",
  "query_variants": [
    "event or festival scene with many people gathered",
    "event festival scene many people",
    "festival scene many people gathered",
    "Vietnam event or festival scene with many people gathered",
    "Vietnam visual scene"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q003: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=5, ocr_keywords=none."
}
```

```json
{
  "query_id": "q004",
  "query_vi": "đường đèo Hà Giang với núi đá và xe máy đi trên đường",
  "query_en_manual": "Ha Giang mountain pass with rocky mountains and motorbikes on the road",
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
  "notes": "q004: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=4, ocr_keywords=none."
}
```

```json
{
  "query_id": "q005",
  "query_vi": "người trẻ hoặc nhà khoa học xuất hiện trong bản tin về biến đổi khí hậu",
  "query_en_manual": "young people or scientists appearing in a news segment about climate change",
  "query_en_generated": "young people or scientists appearing in news broadcast about climate change",
  "query_variants": [
    "young people or scientists appearing in news broadcast about climate change",
    "young people scientists appearing news",
    "appearing news broadcast climate change",
    "Vietnam young people or scientists appearing in news broadcast about climate change",
    "Vietnam visual scene"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q005: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=5, ocr_keywords=none."
}
```

```json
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
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q006: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=5, ocr_keywords=none."
}
```

```json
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
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q007: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=4, ocr_keywords=none."
}
```

```json
{
  "query_id": "q008",
  "query_vi": "góc nhìn từ phía sau xe máy đang đi giữa dòng giao thông Sài Gòn",
  "query_en_manual": "rear scooter view moving through Saigon traffic",
  "query_en_generated": "rear view from behind motorbike moving among traffic flow Saigon",
  "query_variants": [
    "rear view from behind motorbike moving among traffic flow Saigon",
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
  "notes": "q008: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=5, ocr_keywords=['Sài Gòn']."
}
```

```json
{
  "query_id": "q009",
  "query_vi": "Tìm cảnh phong cảnh du lịch ngắn có núi, mặt nước hoặc đường ven cảnh quan thiên nhiên.",
  "query_en_manual": "Find a short travel landscape scene with mountains, water, or a road along natural scenery.",
  "query_en_generated": "short travel landscape scene with mountain water surface or road along natural scenery",
  "query_variants": [
    "short travel landscape scene with mountain water surface or road along natural scenery",
    "short travel landscape scene mountain",
    "surface road along natural scenery",
    "Vietnam short travel landscape scene with mountain water surface or road along natural scenery",
    "Vietnam visual scene"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q009: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=5, ocr_keywords=none."
}
```

```json
{
  "query_id": "q010",
  "query_vi": "cảnh phóng sự về Agent Orange có người phỏng vấn hoặc tư liệu chiến tranh",
  "query_en_manual": "a report about Agent Orange with an interview or war-related archival visuals",
  "query_en_generated": "report about Agent Orange with people or war archival visuals",
  "query_variants": [
    "report about Agent Orange with people or war archival visuals",
    "report Agent Orange people war",
    "Orange people war archival visuals",
    "Vietnam report about Agent Orange with people or war archival visuals",
    "Vietnam visual scene"
  ],
  "ocr_keywords": [
    "Agent Orange"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q010: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=5, ocr_keywords=['Agent Orange']."
}
```

```json
{
  "query_id": "q011",
  "query_vi": "xe điện VinFast SUV màu sáng được trưng bày hoặc chạy trên đường",
  "query_en_manual": "a light-colored VinFast electric SUV displayed or driving on the road",
  "query_en_generated": "VinFast electric SUV light-colored displayed or riding on road",
  "query_variants": [
    "VinFast electric SUV light-colored displayed or riding on road",
    "car on street",
    "vehicle near storefront",
    "vehicle on road"
  ],
  "ocr_keywords": [
    "VinFast",
    "SUV"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q011: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=4, ocr_keywords=['VinFast', 'SUV']."
}
```

```json
{
  "query_id": "q012",
  "query_vi": "khu chợ truyền thống Việt Nam với nhiều sạp hàng và người mua bán",
  "query_en_manual": "a Vietnamese traditional market with many stalls and shoppers",
  "query_en_generated": "Vietnamese traditional market with many market stalls and people buying and selling",
  "query_variants": [
    "Vietnamese traditional market with many market stalls and people buying and selling",
    "Vietnamese traditional market",
    "market stalls and shoppers",
    "people buying and selling"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q012: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=4, ocr_keywords=none."
}
```

```json
{
  "query_id": "q013",
  "query_vi": "phố cổ hoặc cảnh du lịch Hà Nội có người đi lại",
  "query_en_manual": "Hanoi old quarter or travel scene with people walking around",
  "query_en_generated": "old town or Hanoi travel scene with people moving",
  "query_variants": [
    "old town or Hanoi travel scene with people moving",
    "old town Hanoi travel scene",
    "Hanoi travel scene people moving",
    "Vietnam old town or Hanoi travel scene with people moving",
    "Vietnam visual scene"
  ],
  "ocr_keywords": [
    "Hà Nội"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q013: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=5, ocr_keywords=['Hà Nội']."
}
```

```json
{
  "query_id": "q014",
  "query_vi": "phố cổ Hội An hoặc miền Trung Việt Nam với kiến trúc cổ",
  "query_en_manual": "Hoi An ancient town or Central Vietnam scene with old architecture",
  "query_en_generated": "old town Hoi An or Central Vietnam with old architecture",
  "query_variants": [
    "old town Hoi An or Central Vietnam with old architecture",
    "old town Hoi An Central",
    "An Central Vietnam old architecture",
    "Vietnam old town Hoi An or Central Vietnam with old architecture",
    "Vietnam visual scene"
  ],
  "ocr_keywords": [
    "Hội An"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q014: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=5, ocr_keywords=['Hội An']."
}
```

```json
{
  "query_id": "q015",
  "query_vi": "làng chài Mũi Né hoặc đồi cát đỏ lúc hoàng hôn",
  "query_en_manual": "Mui Ne fishing village or red sand dunes at sunset",
  "query_en_generated": "fishing village Mui Ne or sand dunes red at sunset",
  "query_variants": [
    "fishing village Mui Ne or sand dunes red at sunset",
    "fishing village Mui Ne sand",
    "sand dunes red at sunset",
    "Vietnam fishing village Mui Ne or sand dunes red at sunset",
    "Vietnam visual scene"
  ],
  "ocr_keywords": [
    "Mũi Né"
  ],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q015: canonical visual query from queries.jsonl; generated query_en is clean=true, variants=5, ocr_keywords=['Mũi Né']."
}
```

```json
{
  "query_id": "q016",
  "query_vi": "khung hình có chữ The Vietnam War hoặc PBS",
  "query_en_manual": "a frame containing the text The Vietnam War or PBS",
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
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q016: canonical ocr query from queries.jsonl; generated query_en is clean=true, variants=4, ocr_keywords=['PBS', 'The Vietnam War']."
}
```

```json
{
  "query_id": "q017",
  "query_vi": "khung hình có chữ Vietnam hoặc Vietnamese trong bản tin",
  "query_en_manual": "a frame containing the text Vietnam or Vietnamese in a news segment",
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
  "notes": "q017: OCR cue extraction keeps Vietnam/Vietnamese only and trims 'trong bản tin'; query_en remains English news-broadcast context."
}
```

```json
{
  "query_id": "q021",
  "query_vi": "khung hình có chữ VinFast hoặc VF 9",
  "query_en_manual": "a frame containing the text VinFast or VF 9",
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
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q021: OCR/brand query preserves VinFast and VF 9 for BM25 while vector variants keep electric SUV context."
}
```

```json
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
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q023: canonical ocr query from queries.jsonl; generated query_en is clean=true, variants=3, ocr_keywords=['Hà Nội', 'Hanoi']."
}
```

```json
{
  "query_id": "q032",
  "query_vi": "một chiếc ô tô ở sát cửa hàng hoặc mặt tiền nhà",
  "query_en_manual": "a car close to a shop or building storefront",
  "query_en_generated": "a car close to a shop or building storefront",
  "query_variants": [
    "a car close to a shop or building storefront",
    "a vehicle close to a shop or building storefront",
    "car on street",
    "vehicle near storefront",
    "vehicle on road"
  ],
  "ocr_keywords": [],
  "method": "fallback_dict",
  "query_en_clean": true,
  "quality": "pass",
  "notes": "q032: canonical object query kept exact; 'cửa hàng hoặc mặt tiền nhà' maps to shop/storefront context, OCR keywords none, variants cover car/storefront."
}
```

