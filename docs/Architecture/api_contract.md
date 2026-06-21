# V-MARS API Contract

> **Mục đích:** Chuẩn hóa request/response giữa backend, UI và agent. Khi implementation lệch contract này phải cập nhật tài liệu trước.

---

## 0. Trạng thái implementation hiện tại

> Snapshot W2 sau Leader OCR API bugfix. Bảng này phân biệt phần đã có trong code hiện tại với phần còn phụ thuộc Retrieval/Multimedia/LLM/UI.

| Endpoint / capability | Trạng thái hiện tại | Ghi chú |
|---|---|---|
| `GET /api/health` | Implemented | Trả `search_mode`, `fallback_reason` khi đang mock mode. |
| `POST /api/search` | Implemented W3 multi-channel dispatch + W4 autoparse | Nhận full filter set (`use_ocr`/`use_asr`/`use_objects`, `objects`, `colors`, `time_range`, `scope_id`, `video_ids`) + optional `query_vi`/`query_en`/`query_variants_en`/`ocr_keywords`. Hybrid dispatch khi bật bất kỳ kênh text/metadata; fallback vector-only nếu hybrid chưa sẵn. **W4:** thiếu `query_en`/`query_variants_en` → backend tự gọi `query_parser` (LD-P1-1) sinh `query_en`/`ocr_keywords` trước khi encode; raw VI không còn vào OpenCLIP im lặng. |
| `POST /api/search/similar` | Implemented skeleton | Chạy qua search engine; real vector behavior phụ thuộc FAISS/OpenCLIP artifacts. |
| `GET /api/frame/{frame_id}` | Implemented W3 OCR+ASR+object+neighbors detail | Trả metadata frame + OCR (`ocr_results`), ASR (`asr_segments` phủ timestamp), objects (`objects`, per-instance), và `neighbors` (≤5 frame trước/sau cùng video để temporal browse). Mỗi kênh thiếu data trả `[]` + warning tương ứng; `neighbors` best-effort. |
| `POST /api/submit` | Implemented W1 internal log | Ghi `submission_log`; format thi đấu thật chờ BTC công bố. |
| `POST /api/query-batch/import` | Implemented for CSV/JSON/JSONL | XLSX chưa hỗ trợ trong W1; request `source_type=xlsx` phải bị reject rõ. |
| `GET /api/query-batch/{batch_id}` | Implemented | Trả trạng thái batch từ DB. |
| `PATCH /api/query/{query_id}/selection` | Implemented | Lưu selected answer vào `query_items`. |
| `POST /api/submission/export` | Implemented for `generic_csv` | Adapter khác `generic_csv` phải bị reject rõ. |
| `POST /api/submission/validate` | Implemented for `generic_csv` | Adapter khác `generic_csv` phải bị reject rõ. |
| `GET /api/video/{video_id}/preview` | Implemented W4 (LD-P2-1) | Trả `{video_url, start, end}` từ static mount `/videos` (ưu tiên file clipped `<release>_clipped/` khớp scope index). File không có trên disk → `success=false` + warning `video_file_not_available`; UI fallback static template, không crash. |
| `POST /api/agent/search` | Planned W3+ | Chưa implement trong W1; phụ thuộc LLM query understanding/agent workflow. |

---

## 1. Response envelope

Mọi API trả cùng format:

```json
{
  "success": true,
  "data": {},
  "message": "",
  "meta": {
    "query_time_ms": 0,
    "request_id": "req_001",
    "models_used": [],
    "warnings": []
  }
}
```

Khi lỗi:

```json
{
  "success": false,
  "data": null,
  "message": "Index not loaded",
  "meta": {
    "error_code": "INDEX_NOT_READY",
    "request_id": "req_001",
    "warnings": ["INDEX_NOT_READY"]
  }
}
```

---

## 2. Common types

### SearchResult

`evidence.ocr_matches` dùng `OcrMatch[]` khi Retrieval hybrid/OCR search trả evidence. Với vector-only fallback, field này có thể rỗng hoặc không có.

```json
{
  "frame_id": "video_001_f0032",
  "video_id": "video_001",
  "timestamp": 32.5,
  "rank": 1,
  "score": 0.87,
  "thumbnail_url": "/thumbnails/video_001/thumb_0032.jpg",
  "frame_url": "/frames/video_001/frame_0032_32.5s.jpg",
  "channel_scores": {
    "openclip": 0.83,
    "siglip": 0.78,
    "ocr": 0.0,
    "asr": 0.0,
    "object": 1.0,
    "caption": 0.0,
    "vlm": null
  },
  "evidence": {
    "ocr_matches": [],
    "asr_matches": [],
    "objects": [{"label": "person", "count": 2}],
    "caption": null
  }
}
```

Notes (QĐ-3, Leader W3 2026-06-11):

- `channel_scores` là **sparse**: chỉ chứa key của kênh có đóng góp điểm cho frame đó.
  Key vắng mặt được hiểu là `0.0`. UI/agent KHÔNG được assume đủ 6 key như ví dụ trên
  (ví dụ minh họa trường hợp đầy đủ). Riêng mock mode, vector channel trả key `mock`
  thay cho `openclip`.

Notes (QĐ-W5-F4, Leader W5 2026-06-21 — object fusion-input vs display):

- `channel_scores.object` là **fusion-input**: giá trị **score thật** (tổng
  `matched_count` qua các tiêu chí object, được chuẩn hoá nội kênh ở bước fusion) để
  fusion phân biệt giữa các object hit. Số `1.0` trong ví dụ trên chỉ là **minh hoạ**,
  KHÔNG phải hằng số — không assume `channel_scores.object` luôn bằng `1.0`.
- Chi tiết instance để **hiển thị** nằm ở `evidence.objects` (danh sách object đã
  detect kèm `label`/`bbox`/`color`...), tách bạch với điểm fusion.
  Xem `backend/search/object_filter.py` và contract
  `leader_w5_system_review_fix_contract.md` §3.2 (Option A).

### OcrMatch

```json
{
  "text": "UBND PHƯỜNG 5",
  "normalized": "ubnd phuong 5",
  "bbox": [10, 20, 100, 40],
  "confidence": 0.92,
  "language": "vi",
  "matched_terms": ["UBND"]
}
```

Notes:

- `bbox` là tuple `[x, y, w, h]`; không dùng object `{x,y,w,h}` trong API/UI contract.
- Mỗi phần tử trong `bbox` có thể là `null` nếu OCR engine không trả đủ bounding box. Khi `bbox` thiếu hoặc incomplete, UI không nên vẽ highlight box.
- `matched_terms` có thể vắng mặt ở `/api/frame/{frame_id}` vì endpoint này không nhận query terms.

### SearchFilters

```json
{
  "use_openclip": true,
  "use_siglip": false,
  "use_ocr": true,
  "use_asr": true,
  "use_objects": true,
  "use_caption": false,
  "use_rerank": false,
  "fusion_method": "auto",
  "rerank_mode": "frame",
  "scope_id": null,
  "video_ids": [],
  "time_range": {"start": null, "end": null},
  "objects": [{"label": "person", "min_count": 1}],
  "colors": ["red"],
  "top_k": 50
}
```

- `rerank_mode` (Tier 0 – T0.1, áp dụng W4): `"frame"` (mặc định, chấm 1 ảnh — cho KIS, latency thấp) hoặc `"clip"` (chấm cụm 3–5 frame quanh candidate — cho câu động/sự kiện). Chỉ có hiệu lực khi `use_rerank=true`. Bỏ field này → backend coi như `"frame"`. Event/sequence reasoning đầy đủ là Tier 1 (`POST /api/search/event`, từ W5+), không thuộc contract `/api/search` hiện tại.
  - **W4 (LD): field đã có trong `backend/api/models.py:SearchFilters`** (`Literal["frame","clip"]="frame"`, sửa drift doc↔model trước W4). `routes.py` pass nguyên qua `filters.model_dump()` xuống hybrid kwargs; `rerank.py` (LLM, M11) consume. Giá trị ngoài enum bị pydantic reject (422) — caller phải gửi đúng `frame`/`clip` hoặc bỏ field.
- `fusion_method` (W4 Retrieval): `"auto"` (mặc định), `"rrf"`, hoặc `"weighted"`. `"auto"` dùng weighted fusion khi Retrieval nhận được `query_type/search_strategy` hợp lệ; nếu thiếu config/preset thì fallback RRF. Giá trị ngoài enum bị pydantic reject (422).

---

## 3. POST `/api/search`

Manual search cho UI.

Request:

```json
{
  "query": "người phụ nữ đứng trước biển UBND",
  "query_vi": "người phụ nữ đứng trước biển UBND",
  "query_en": "a woman standing in front of a UBND sign",
  "query_variants_en": [
    "a woman standing in front of a UBND sign",
    "female person near a Vietnamese government sign"
  ],
  "ocr_keywords": ["UBND"],
  "asr_keywords": [],
  "query_type": "ocr",
  "top_k": 50,
  "filters": {
    "scope_id": "all",
    "video_ids": [],
    "use_ocr": true,
    "use_asr": true,
    "use_objects": true,
    "use_rerank": false
  },
  "mode": "manual"
}
```

Request fields:

- `query` là field bắt buộc, dùng làm fallback raw query.
- `query_vi` là query gốc tiếng Việt để log/UI/OCR channel; nếu không gửi thì backend dùng `query`.
- `query_en` hoặc `query_variants_en[0]` là query ưu tiên cho vector/OpenCLIP channel.
- `ocr_keywords` là keyword giữ nguyên tiếng Việt/tên riêng/text trên biển hiệu cho OCR channel.
- `asr_keywords` là keyword cho ASR channel; nếu không gửi, backend dùng parser output hoặc Retrieval fallback token đã lọc.
- `query_type` là override additive cho Retrieval fusion; nếu không gửi, backend dùng `query_plan.query_type` từ parser.
- **W4 autoparse (LD-P1-1):** nếu thiếu `query_en` và `query_variants_en`, backend tự gọi `backend.search.query_parser.build_search_payload` (import-guarded, offline regex mặc định) để sinh `query_en`/`query_variants_en`/`ocr_keywords`. Parser fail hoặc trả `query_en` rỗng → fallback raw `query` + warning `translation_not_available` (áp dụng **mọi đường**, kể cả vector-only — siết so với W3 chỉ warn khi `use_ocr=true`). Warning của parser (vd `translation_degraded`) pass-through vào `meta.warnings`.
- `query_plan` response có thêm field additive khi autoparse chạy: `parse_method`, `parsed_query_type`, `search_strategy`, `temporal_hint`.
- **W4 objects wiring (sau LLM-P1-1/PR #41):** `query_plan.objects` = nhãn filter hiệu lực. Ưu tiên `filters.objects` từ caller; nếu không có, dùng nhãn parser (đảm bảo ⊆ nhãn detector nhờ guard test lexicon) — chuyển thành criteria `{label, min_count?}` truyền vào object_filter (`object_counts` của parser map sang `min_count` khi >1). Kênh object được coi là "enabled" khi có criteria từ MỘT trong hai nguồn.
- `search_strategy` được truyền vào hybrid dispatch kwargs; Retrieval consume khi `hybrid_search` thêm tham số này (RT-P1-1) — không đổi signature là không kích hoạt, an toàn backward.

Response:

```json
{
  "success": true,
  "data": {
    "query_plan": {
      "query_vi": "người phụ nữ đứng trước biển UBND",
      "query_en": "a woman standing in front of a UBND sign",
      "query_variants_en": [
        "a woman standing in front of a UBND sign",
        "female person near a Vietnamese government sign"
      ],
      "vector_query": "a woman standing in front of a UBND sign",
      "query_type": "hybrid",
      "ocr_keywords": ["UBND"],
      "objects": [],
      "scope_id": "all"
    },
    "results": [],
    "total": 50
  },
  "message": "Tìm kiếm thành công",
  "meta": {
    "query_time_ms": 420,
    "models_used": ["openclip", "ocr_bm25"],
    "warnings": []
  }
}
```

Dispatch trigger (W3):

- Backend gọi hybrid khi `filters.use_ocr` **HOẶC** `use_asr` **HOẶC** `use_objects` = true (bất kỳ kênh text/metadata). Filters đầy đủ (`objects`, `colors`, `time_range`, `video_ids`) truyền nguyên vào hybrid; Retrieval đọc cờ từ `filters`.
- Nếu không bật kênh nào → vector-only thuần.

Warning semantics:

- `translation_not_available`: không có English query khả dụng (caller không gửi VÀ autoparse fail/rỗng); vector channel dùng raw `query` fallback. **W4: bắn trên mọi đường dispatch**, không chỉ khi `use_ocr=true`.
- `ocr_engine_not_available`: `backend.search.hybrid_search` chưa tồn tại; backend trả vector-only fallback.
- `ocr_engine_failed`: hybrid module tồn tại nhưng import/call lỗi; backend log exception và trả vector-only fallback.
- `ocr_data_not_available`: hybrid chạy được nhưng OCR rows/index chưa sẵn sàng; vector-only results, không phải lỗi engine.
- `asr_data_not_available` / `object_data_not_available`: kênh ASR/object chưa có index data; không phải lỗi engine (Retrieval emit từ hybrid). *(W3)* **W4 (RT-P2-1):** `object_data_not_available` chỉ bắn khi request CÓ object criteria (`filters.objects`/`filters.colors`) mà kênh không đóng góp; query không có criteria → kênh object im lặng hợp lệ (không phải fallback, không tính vào benchmark honesty gate).

Channel labels trong `meta.models_used` (W3):

- `ocr_bm25`: OCR channel chạy (use_ocr=true, không có `ocr_data_not_available`) — giữ nghĩa W2.
- `asr_bm25` / `object_filter`: chỉ xuất hiện khi kênh **đóng góp score thật** vào kết quả (positive evidence trong `channel_scores`), tránh overclaim khi kênh chưa được Retrieval wire.

Important:

- `query_plan.query_type = "hybrid"` nghĩa là request bật route hybrid, không tự chứng minh kênh đã chạy.
- Một kênh chỉ được xem là đã chạy khi `meta.models_used` có label kênh đó và không có warning fallback tương ứng.

Acceptance:

- Không rerank: target <1000ms với dataset mẫu.
- Nếu channel lỗi, response vẫn trả kết quả từ channel còn lại và `meta.warnings`.
- Ví dụ W2 dùng `scope_id="all"` để tránh hard-code batch 2025. Scope như `batch_1_l21_l30` chỉ là ví dụ lịch sử/prequal; không dùng làm default trong code/test nếu chưa được dataset adapter tạo rõ.

---

## 4. POST `/api/search/similar`

Search bằng frame anchor.

Request:

```json
{
  "frame_id": "video_001_f0032",
  "top_k": 50,
  "model": "openclip",
  "scope_id": "all",
  "video_ids": []
}
```

Response data:

```json
{
  "anchor_frame_id": "video_001_f0032",
  "results": []
}
```

---

## 5. GET `/api/frame/{frame_id}`

Trả chi tiết frame.

Response data:

```json
{
  "frame_id": "video_001_f0032",
  "video_id": "video_001",
  "timestamp": 32.5,
  "frame_url": "/frames/video_001/frame_0032_32.5s.jpg",
  "thumbnail_url": "/thumbnails/video_001/thumb_0032.jpg",
  "ocr": [
    {
      "text": "UBND PHUONG 5",
      "normalized": "ubnd phuong 5",
      "bbox": [10, 20, 100, 40],
      "confidence": 0.92,
      "language": "vi"
    }
  ],
  "asr": [
    {
      "transcript": "Xin chào quý vị",
      "normalized": "xin chào quý vị",
      "start_time": 30.0,
      "end_time": 34.5,
      "confidence": 0.88,
      "language": "vi"
    }
  ],
  "objects": [
    {
      "label": "person",
      "bbox": [12, 40, 80, 200],
      "confidence": 0.91,
      "color_primary": "red",
      "area_ratio": 0.18,
      "position": "center"
    }
  ],
  "caption": null,
  "neighbors": {
    "before": [
      {
        "frame_id": "video_001_f0031",
        "video_id": "video_001",
        "timestamp": 31.0,
        "thumbnail_url": "/thumbnails/video_001/thumb_0031.jpg",
        "shot_id": "shot_004"
      }
    ],
    "current": {
      "frame_id": "video_001_f0032",
      "video_id": "video_001",
      "timestamp": 32.5,
      "thumbnail_url": "/thumbnails/video_001/thumb_0032.jpg",
      "shot_id": "shot_005",
      "is_shot_boundary_before": true
    },
    "after": [
      {
        "frame_id": "video_001_f0033",
        "video_id": "video_001",
        "timestamp": 33.0,
        "thumbnail_url": "/thumbnails/video_001/thumb_0033.jpg",
        "shot_id": "shot_005"
      }
    ]
  }
}
```

ASR/object shape (W3):

- `asr[]`: các segment trong `asr_segments` của cùng `video_id` **phủ timestamp frame** (`start_time <= t <= end_time`), sắp theo `start_time`. Frame không có lời thoại → `asr: []` (không warning nếu video vẫn có ASR data).
- `objects[]`: **per-instance** từ bảng `objects` theo `frame_id`; count theo label suy ra phía client/Retrieval bằng đếm. `bbox` là `[x,y,w,h]`.

Temporal neighbor context (W3):

- `neighbors`: context để UI temporal browse (Tier 0 T0.2). `null` khi query lỗi hoặc frame không tồn tại; UI hiển thị empty state, không crash.
- `neighbors.before` / `neighbors.after`: **tối đa 5** frame cùng `video_id`, lấy theo `idx_frames_timestamp (video_id, timestamp)` — `before` là `timestamp <` anchor (sắp **tăng dần**, phần tử cuối gần anchor nhất), `after` là `timestamp >` anchor (tăng dần). Đầu/cuối video được phép có **ít hơn 5** (không fabricate frame, không warning).
- `neighbors.current`: chính anchor frame; `current.frame_id === frame_id`. Tất cả item cùng `video_id`.
- Mỗi `NeighborFrame`: `{ frame_id, video_id, timestamp, thumbnail_url, shot_id? }`.
- `is_shot_boundary_before = true` khi `shot_id` của item khác item liền trước trong strip (cả hai đều known). UI vẽ divider trước item đó; nếu `shot_id` thiếu thì không đánh boundary.

Warnings:

- OCR: `ocr_data_not_available` (frame chưa có OCR rows) / `ocr_table_query_failed` (query lỗi).
- ASR: `asr_data_not_available` chỉ khi **video không có row ASR nào**; `asr_table_query_failed` khi query lỗi.
- Object: `object_data_not_available` (frame chưa có object rows) / `objects_table_query_failed` (query lỗi).
- Neighbors: `neighbors_query_failed` chỉ khi query lỗi; strip rỗng ở đầu/cuối video **không** phải warning.
- Mọi trường hợp response vẫn `success=true` với mảng rỗng tương ứng.

---

## 6. GET `/api/video/{video_id}/preview`

**Trạng thái:** Implemented W4 (LD-P2-1, quyết định Option A — static URL).

Query params:

- `t`: timestamp giây (điểm seek mong muốn).
- `range`: số giây cửa sổ phát từ `t`, mặc định 10.

Response (`data`):

```json
{
  "video_url": "/videos/sample_v001_clipped/video_001.mp4",
  "start": 30.0,
  "end": 40.0
}
```

Semantics:

- `video_url` là static URL từ mount `/videos` (root = `settings.video_dir`, mặc định `data/raw`). Backend **ưu tiên file clipped** `data/raw/<dataset_release>_clipped/<filename>` để playback khớp scope frame đã index; fallback `videos.filepath` nếu không có bản clipped.
- `start = max(0, t)`, `end = min(t + range, duration)` — clamp theo `videos.duration`.
- Video không tồn tại trong DB → `success=false`, message "not found". File không có trên disk → `success=false` + warning `video_file_not_available`. UI khi `success=false` dùng fallback `VITE_VIDEO_URL_TEMPLATE` (hành vi sẵn có, không crash).
- UI chỉ phụ thuộc vào `video_url`, `start`, `end` (giữ nguyên cam kết W1).

---

## 7. POST `/api/submit`

Ghi submission nội bộ. Format chính thức phụ thuộc BTC công bố 25/6/2026.

Request:

```json
{
  "batch_id": "prequal_round_1",
  "query_id": "q001",
  "query_type": "kis",
  "query_text": "người đi xe máy",
  "dataset_scope": "all",
  "frame_id": "video_001_f0032",
  "video_id": "video_001",
  "timestamp": 32.5,
  "answer_text": null,
  "method": "manual",
  "confidence": 0.87,
  "adapter": "generic_csv",
  "config_version": "fusion_rrf_v003",
  "index_version": "openclip_b1_v002"
}
```

Response data:

```json
{
  "submission_id": 123,
  "export_status": "pending",
  "submitted_frame": "video_001_f0032"
}
```

---

## 8. POST `/api/agent/search`

**Trạng thái W1:** Planned W3+, chưa implement. W1 chỉ chuẩn hóa contract để tránh UI/agent thiết kế lệch.

Agent mode MVP.

Request:

```json
{
  "query": "người phụ nữ đứng trước biển UBND",
  "max_iterations": 1,
  "time_budget_ms": 5000,
  "auto_submit": false,
  "filters": {
    "scope_id": "all",
    "video_ids": []
  }
}
```

Response data:

```json
{
  "plan": {
    "strategy": "all_tools_rrf",
    "tools": ["semantic_search", "ocr_search", "object_filter"]
  },
  "results": [],
  "confidence": 0.74,
  "explanation": "Kết quả top 1 có OCR UBND và detect person.",
  "auto_submitted": false
}
```

MVP rule:

- Nếu LLM planner fail, chạy all available tools + RRF.
- Không auto-submit nếu `confidence < 0.85`.
- Agent phải truyền `scope_id`/`video_ids` xuống mọi tool search; không được đề xuất kết quả ngoài scope hiện tại.

---

## 9. GET `/api/health`

Response data:

```json
{
  "status": "ok",
  "dataset_release": "sample_v001",
  "index_version": "openclip_v001",
  "vector_backend": "faiss",
  "text_backend": "sqlite",
  "models_loaded": ["openclip"]
}
```

---

## 10. POST `/api/query-batch/import`

Import query list từ CSV/JSON/JSONL hoặc file tải từ nền tảng thi.

**Trạng thái W1:** code hiện tại chỉ hỗ trợ `csv`, `json`, `jsonl`. `xlsx` là planned format, chưa implement; API phải reject rõ `source_type=xlsx`.

Request:

```json
{
  "source_type": "csv",
  "source_path": "data/eval/prequal_round_1_queries.csv",
  "batch_id": "prequal_round_1",
  "default_scope_id": "all"
}
```

Response data:

```json
{
  "batch_id": "prequal_round_1",
  "total_queries": 25,
  "queries": [
    {
      "query_id": "q001",
      "query_text": "người phụ nữ đứng trước biển UBND",
      "query_type": "kis",
      "status": "todo",
      "scope_id": "all"
    }
  ],
  "warnings": []
}
```

---

## 11. GET `/api/query-batch/{batch_id}`

Trả trạng thái toàn bộ query trong batch.

Response data:

```json
{
  "batch_id": "prequal_round_1",
  "scope_id": "all",
  "total": 25,
  "status_counts": {"todo": 10, "searching": 2, "selected": 13},
  "queries": []
}
```

---

## 12. PATCH `/api/query/{query_id}/selection`

Lưu answer đã chọn cho một query.

Request KIS:

```json
{
  "batch_id": "prequal_round_1",
  "selected_answer": {
    "type": "kis",
    "video_id": "video_001",
    "frame_id": "video_001_f0032",
    "timestamp": 32.5
  },
  "confidence": 0.87,
  "notes": "OCR UBND + visual match"
}
```

Request Q&A:

```json
{
  "batch_id": "prequal_round_1",
  "selected_answer": {
    "type": "qa",
    "answer_text": "Ủy ban nhân dân phường 5",
    "evidence_frame_id": "video_001_f0032"
  },
  "confidence": 0.78,
  "notes": "Answer from OCR evidence"
}
```

---

## 13. POST `/api/submission/export`

Export submission từ query batch state.

Request:

```json
{
  "batch_id": "prequal_round_1",
  "adapter": "generic_csv",
  "output_path": "submissions/sub_001.csv",
  "include_confidence": true
}
```

Response data:

```json
{
  "submission_id": "sub_001",
  "file": "submissions/sub_001.csv",
  "adapter": "generic_csv",
  "query_count": 25,
  "status": "exported"
}
```

---

## 14. POST `/api/submission/validate`

Validate file trước khi upload.

Request:

```json
{
  "adapter": "generic_csv",
  "file": "submissions/sub_001.csv",
  "batch_id": "prequal_round_1"
}
```

Response data:

```json
{
  "valid": false,
  "errors": [
    {"row": 3, "field": "video_id", "message": "Unknown video id"}
  ],
  "warnings": []
}
```

---

## 15. Contract change rule

Khi sửa API:

- Update file này trước hoặc cùng PR.
- Update UI type definitions.
- Update benchmark/smoke test nếu response đổi.
- Ghi breaking change trong contract/task brief.
