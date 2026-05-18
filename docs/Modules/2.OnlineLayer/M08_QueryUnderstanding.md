# 🧠 M08 — LLM QUERY UNDERSTANDING

> **Layer:** Online | **Priority:** P1 | **Tuần:** 3 | **Owner:** LLM/Agent Engineer

---

## 📌 MỤC ĐÍCH

Phân tích query tiếng Việt tự nhiên của user thành cấu trúc JSON — tách rõ: object, scene, hành động, OCR keywords, ASR keywords, spatial relations. Output này quyết định **trọng số fusion** và **chiến lược search**.

---

## 🔧 MODEL & PIPELINE

### Model

| Model | VRAM | Ưu điểm | Nhược |
|-------|------|---------|-------|
| **Gemini Flash API** | 0 (cloud) | Nhanh, giá rẻ, tiếng Việt tốt | Cần internet |
| **Qwen2.5 7B** (local) | ~8GB | Offline, tiếng Việt khá | Cần GPU mạnh |

> Theo `docs/Conventions/Rule.md`, approved stack mặc định cho M08 là Gemini Flash API hoặc Qwen2.5 7B local. Model/API khác chỉ dùng khi có approve riêng.

### Flow xử lý

```
User query (Vietnamese)
  ↓
[1] LLM parse → structured JSON
  ↓
[2] Translation: Vietnamese → English (cho CLIP search)
  ↓
[3] Query expansion: synonyms, variants
  ↓
[4] Output: QueryPlan JSON → gửi đến M09 Hybrid Retrieval
```

### Prompt Template

```
Bạn là query parser cho hệ thống tìm kiếm video/ảnh. Phân tích query sau thành JSON.

Query: "{user_query}"

Output JSON:
{
  "main_subject": "mô tả chính bằng tiếng Anh cho CLIP search",
  "objects": ["person", "car"],
  "object_counts": {"person": 3},
  "attributes": {"color": "red", "time": "night"},
  "scene": "outdoor street",
  "action": "walking",
  "spatial": "person on the left, car on the right",
  "ocr_keywords": ["UBND", "phường"],
  "asr_keywords": ["đại học", "bách khoa"],
  "query_en": "three people walking on a street at night with a red car",
  "query_variants": [
    "people walking street night",
    "pedestrians road evening red vehicle"
  ],
  "query_type": "visual",       // kis | qa | temporal | visual | ocr | asr | object | mixed | unknown
  "answer_mode": "frame",       // frame | text | segment
  "scope_id": "all",
  "search_strategy": {
    "boost_visual": 1.0,
    "boost_ocr": 0.0,
    "boost_asr": 0.0,
    "boost_object": 1.5,
    "use_vlm_rerank": true
  }
}
```

### Query Type Detection

| Query Type | Dấu hiệu | Chiến lược |
|-----------|----------|-----------|
| `visual` | Mô tả cảnh chung | Boost visual embedding |
| `ocr` | Có keyword chữ cụ thể | Boost OCR BM25 |
| `asr` | "nói về", "đề cập", âm thanh | Boost ASR BM25 |
| `object` | Đếm object, màu sắc cụ thể | Boost object filter |
| `mixed` | Kết hợp nhiều tín hiệu | Dynamic fusion |
| `kis` | Cần tìm một frame/video/timestamp cụ thể | Ưu tiên frame evidence + temporal preview |
| `qa` | Cần trả lời text từ OCR/ASR/visual evidence | Trả `answer_mode=text`, bắt buộc evidence |
| `temporal` | Cần đoạn/thời điểm hoặc chuỗi sự kiện | Trả `answer_mode=segment`, dùng temporal expansion |
| `unknown` | Chưa chắc loại query | Chạy all-tools + RRF fallback |

---

## 📁 OUTPUT

### QueryPlan JSON
```json
{
  "original_query": "có 3 người mặc áo xanh đứng trước biển hiệu UBND",
  "query_en": "three people wearing blue shirts standing in front of UBND sign",
  "query_variants": [
    "three people blue clothes government building sign",
    "group of people UBND signboard"
  ],
  "ocr_keywords": ["UBND"],
  "objects": ["person"],
  "object_counts": {"person": 3},
  "attributes": {"color": "blue"},
  "query_type": "mixed",
  "answer_mode": "frame",
  "scope_id": "all",
  "search_strategy": {
    "boost_visual": 1.0,
    "boost_ocr": 2.5,
    "boost_object": 2.0,
    "boost_asr": 0.0,
    "use_vlm_rerank": true
  }
}
```

---

## ⚠️ RỦI RO & FALLBACK

| Rủi ro | Cách xử lý |
|--------|-----------|
| API rate limit / offline | Fallback Qwen2.5 7B local |
| LLM parse sai JSON | Regex fallback: tách keyword thủ công |
| Latency cao (>2s) | Cache common queries, precompute variants |

---

## ✅ TIÊU CHÍ HOÀN THÀNH

- [ ] Code `backend/search/query_parser.py` hoạt động
- [ ] Parse 20 query mẫu → JSON đúng format
- [ ] Translation VI→EN chính xác
- [ ] Query type detection đúng >80%
- [ ] Hỗ trợ `kis|qa|temporal|unknown` và `answer_mode`
- [ ] Không bỏ qua `scope_id` nếu query batch truyền vào
- [ ] Latency < 1s (API) hoặc < 3s (local)
