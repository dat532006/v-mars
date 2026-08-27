# LLM W3 Query Parser Contract

> Role: LLM/Agent Engineer
> Week: W3 (2026-06-02 → 2026-06-08)
> Milestone: MVP3 — M08 LLM Query Decomposition
> Trạng thái: APPROVED
> Approved by: User / LLM owner
> Approved date: 2026-06-08

## 0. Context loaded

Đã nạp context theo thứ tự task yêu cầu:

1. `docs/VibeCode.md`
2. `docs/Conventions/Rule.md`
3. `docs/Conventions/CodingStandard.md`
4. `docs/Architecture/api_contract.md`
5. `docs/Modules/2.OnlineLayer/M08_QueryUnderstanding.md`
6. `docs/RoadMap/phase1_foundation/W3_HybridSearch.md`
7. `docs/TaskBrief/LLMEngineer/phase1/w3.md`
8. `docs/TaskBrief/Leader/phase1/w3.md`
9. `docs/ContractForAI/LLMEngineer/phase1/W2/retrieval_handoff_w2.md`
10. `docs/Reports/Round1/phase1/W2_weekly_report.md`
11. `backend/utils/translation.py`
12. `backend/utils/translation_rules.py`
13. `backend/utils/translation_dict.py`
14. `backend/search/hybrid_search.py`
15. `tests/test_translation.py`

W2 đã có và sẽ tái dùng nguyên:

- `translate_vi_to_en()`
- `generate_query_variants()`
- `extract_ocr_keywords()`
- `hybrid_search.py` đang ưu tiên field `query_en`, `query_variants_en`, `ocr_keywords` cho vector/OCR routing.

## 1. Scope decomposition

### Task 3.5 — `backend/search/query_parser.py` [NEW]

Mục tiêu: nhận `query_vi` hoặc raw `query` và trả `QueryPlan` JSON đầy đủ cho M09 hybrid search.

Trong parser sẽ làm:

- Chuẩn hóa query gốc vào `original_query` và `query_vi`.
- Gọi utility W2 để sinh `query_en`, `query_variants`, `ocr_keywords`.
- Detect `query_type`: `kis|qa|temporal|visual|ocr|asr|object|mixed|unknown`.
- Detect `answer_mode`: `frame|text|segment`.
- Extract `objects`, `object_counts`, `attributes`, `scene`, `action` bằng regex/rule fallback.
- Build `search_strategy` theo `query_type`.
- Hỗ trợ Gemini API path nhưng tắt mặc định, chỉ bật khi `ENABLE_EXTERNAL_API=true` và có key.
- Fallback regex/rule-based parser khi API tắt hoặc fail.

### Task 3.R1 — Wire auto-translate vào `/api/search`

Ownership: LLM chỉ đề xuất, Leader merge.

Output của task này là proposal document + patch snippet, không tự sửa `routes.py` hoặc schema nếu chưa được Leader approve.

## 2. Checklist files

| File | Status | Note |
|---|---|---|
| `backend/search/query_parser.py` | `[NEW]` | Parser public API, giữ ≤200 dòng nếu có thể. |
| `backend/search/query_parser_rules.py` | `[NEW]` | Rule/regex helpers, giữ dưới 200 dòng. |
| `backend/search/query_parser_lexicon.py` | `[NEW]` | Lexicon tách riêng để giữ file rule dưới 200 dòng. |
| `tests/test_query_parser.py` | `[NEW]` | Test 20 query mẫu, target JSON đúng >80%. |
| `docs/ContractForAI/LLMEngineer/phase1/W3/query_parser_accuracy_report.md` | `[NEW]` | Báo cáo accuracy parser sau khi chạy test. |
| `docs/ContractForAI/LLMEngineer/phase1/W3/auto_translate_wire_proposal.md` | `[NEW]` | Proposal cho Leader review Task 3.R1. |
| `docs/Evaluation/experiment_log.md` | `[NO CHANGE]` | Parser-only work không claim retrieval metric; giữ develop chuẩn. |

## 3. QueryPlan schema chốt

Schema output của `query_parser` phải khớp M08 và dùng được để map sang W2/W3 hybrid fields:

```json
{
  "original_query": "str",
  "query_vi": "str",
  "query_en": "str",
  "query_variants": ["str"],
  "query_variants_en": ["str"],
  "ocr_keywords": ["str"],
  "objects": ["str"],
  "object_counts": {"str": 1},
  "attributes": {"str": "str"},
  "scene": "str",
  "action": "str",
  "temporal_hint": "str",
  "query_type": "kis|qa|temporal|visual|ocr|asr|object|mixed|unknown",
  "answer_mode": "frame|text|segment",
  "scope_id": "str",
  "search_strategy": {
    "boost_visual": 1.0,
    "boost_ocr": 1.0,
    "boost_asr": 1.0,
    "boost_object": 1.0,
    "use_vlm_rerank": false
  },
  "parse_method": "gemini_api|regex_fallback",
  "parse_warnings": ["str"]
}
```

Field compatibility note:

- M08 dùng `query_variants`.
- W2 `/api/search` và `hybrid_search.py` đang dùng `query_variants_en`.
- Parser sẽ trả schema chính là `query_variants`; integration proposal sẽ map `query_variants` → `query_variants_en` khi gọi hybrid/search API, không đổi contract public nếu Leader chưa approve.

## 4. Regex fallback query_type detection rules

Parser fallback phải detect bằng rule rõ ràng và deterministic.

| Query type | Detection rule |
|---|---|
| `ocr` | Có từ khóa: `chữ`, `biển`, `text`, `logo`, `dòng chữ`; hoặc có ALLCAPS/TitleCase token như `UBND`, `VTV`, `Vietnam`. |
| `asr` | Có từ khóa: `nói`, `đề cập`, `phát biểu`, `âm thanh`, `nghe`. |
| `object` | Có số đếm + danh từ như `3 người`, `hai xe`; hoặc màu sắc + object cụ thể như `xe đỏ`, `áo xanh`. |
| `temporal` | Có từ khóa: `khi`, `lúc`, `thời điểm`, `sau khi`, `trước khi`, `chuỗi`. |
| `qa` | Có câu hỏi: `là gì`, `bao nhiêu`, `ở đâu`, `khi nào`, `ai`. |
| `kis` | Có intent tìm kiếm cụ thể: `tìm`, `frame nào`, `video nào`, `timestamp`. |
| `visual` | Default nếu không match loại nào khác. |
| `mixed` | Match từ 2 loại trở lên. |

Priority rule:

- Nếu match 2+ nhóm tín hiệu, set `query_type="mixed"` để tránh routing quá hẹp.
- Nếu không có tín hiệu rõ ràng nhưng query không rỗng, set `visual`.
- Nếu query rỗng hoặc parse lỗi nặng, set `unknown` + warning.

## 5. Answer mode rules

| Query type | answer_mode |
|---|---|
| `qa` | `text` |
| `temporal` | `segment` |
| `kis`, `visual`, `ocr`, `asr`, `object`, `mixed` | `frame` |
| `unknown` | `frame` fallback |

## 6. Search strategy boost defaults

| Query type | Strategy |
|---|---|
| `visual` | `boost_visual=1.5`, `boost_ocr=0.0`, `boost_asr=0.0`, `boost_object=0.5`, `use_vlm_rerank=false` |
| `ocr` | `boost_visual=0.5`, `boost_ocr=2.5`, `boost_asr=0.0`, `boost_object=0.0`, `use_vlm_rerank=false` |
| `asr` | `boost_visual=0.5`, `boost_ocr=0.0`, `boost_asr=2.5`, `boost_object=0.0`, `use_vlm_rerank=false` |
| `object` | `boost_visual=1.0`, `boost_ocr=0.0`, `boost_asr=0.0`, `boost_object=2.0`, `use_vlm_rerank=false` |
| `mixed` | `boost_visual=1.0`, `boost_ocr=1.5`, `boost_asr=0.5`, `boost_object=1.0`, `use_vlm_rerank=false` |
| `temporal` | `boost_visual=1.0`, `boost_ocr=0.5`, `boost_asr=0.5`, `boost_object=0.5`, `use_vlm_rerank=false`, `answer_mode="segment"` |
| `qa` | `boost_visual=0.5`, `boost_ocr=1.0`, `boost_asr=1.0`, `boost_object=0.5`, `use_vlm_rerank=false`, `answer_mode="text"` |
| `unknown` | `boost_visual=1.0`, `boost_ocr=1.0`, `boost_asr=1.0`, `boost_object=1.0`, `use_vlm_rerank=false` |

Note: `use_vlm_rerank=false` mặc định vì W3 contract chưa yêu cầu bật rerank thật; có thể bật theo config/Leader approve sau.

## 7. API status

API status: không có key trong môi trường hiện tại, dùng `regex_fallback`.

- `GEMINI_API_KEY`: not found.
- `GOOGLE_API_KEY`: not found.
- API path chỉ được bật khi:
  - `ENABLE_EXTERNAL_API=true`
  - có `GEMINI_API_KEY`
  - `GEMINI_MODEL` có giá trị, default dự kiến: `gemini-2.5-flash`
- Không claim API pass nếu chưa chạy thật bằng key hợp lệ.

## 8. Proposed public API skeleton

Chỉ là skeleton cho approve, chưa implement trong bước contract.

```python
from __future__ import annotations

from typing import Any


def parse_query(
    query: str,
    *,
    query_vi: str | None = None,
    scope_id: str | None = None,
    enable_external_api: bool | None = None,
) -> dict[str, Any]:
    """Return M08 QueryPlan for downstream hybrid retrieval."""
    ...
```

Expected behavior:

- Không mutate input request.
- Không import package mới ngoài approved stack.
- Không làm hỏng `tests/test_translation.py`.
- Không sửa `backend/utils/translation*.py` nếu không cần.
- Nếu API fail, fallback và append `parse_warnings`, không crash API search path.

## 9. Test plan

### Unit tests

File: `tests/test_query_parser.py`

Cần cover tối thiểu:

1. Visual query: `xe máy đỏ` → `query_type=object|visual` tùy rule, có `query_en` và 3–5 variants.
2. OCR query: `khung hình có chữ Vietnam trong bản tin` → `query_type=ocr`, `ocr_keywords` chứa `Vietnam`.
3. Object count: `3 người mặc áo xanh` → `object_counts.person=3`, attribute color blue.
4. QA: `biển hiệu ghi gì` hoặc `người đó nói gì` → `answer_mode=text`.
5. Temporal: `sau khi xe buýt đi qua` → `answer_mode=segment`.
6. Mixed: `tìm frame có 3 người trước biển UBND` → `query_type=mixed`.
7. Scope pass-through: `scope_id="all"` giữ nguyên trong QueryPlan.
8. API-offline path: khi không có key, `parse_method="regex_fallback"`.

### Regression tests

- Chạy `pytest tests/test_translation.py` để đảm bảo W2 utility không bị phá.
- Chạy `pytest tests/test_query_parser.py` sau khi implement.

### Accuracy report

Sau khi implement, ghi `query_parser_accuracy_report.md` với:

- Query sample count.
- Expected vs actual `query_type`.
- Expected vs actual `answer_mode`.
- Field completeness: `query_en`, `query_variants`, `ocr_keywords`, `objects`.
- Target: JSON đúng >80% trên 20 query mẫu.

## 10. Auto-translate wiring proposal scope

File sau approve: `docs/ContractForAI/LLMEngineer/phase1/W3/auto_translate_wire_proposal.md`.

Nội dung dự kiến:

- Leader-owned file: `backend/api/routes.py`.
- Khi request có `query_vi` nhưng thiếu `query_en`, gọi `parse_query()` để sinh plan.
- Map:
  - `plan["query_en"]` → request `query_en`
  - `plan["query_variants"]` → request `query_variants_en`
  - `plan["ocr_keywords"]` → request `ocr_keywords`
  - `plan["scope_id"]` → filters/request scope pass-through
- Giữ warning `translation_not_available` chỉ khi parser không sinh được `query_en`.
- Không sửa schema/API contract nếu Leader chưa approve.

## 11. Risk log

| Risk | Impact | Mitigation |
|---|---|---|
| Gemini chưa có key hoặc API fail | Parser không được phụ thuộc external API | Mặc định `regex_fallback`; API path gated bằng env. |
| `query_parser` output lệch `hybrid_search._pick_*` | Vector/OCR routing sai field | Contract giữ `query_en`, `ocr_keywords`; proposal map `query_variants` sang `query_variants_en`. |
| Parser sai `query_type` | Search channel bị boost sai | Nếu match nhiều nhóm thì `mixed`; unknown dùng all-channel boost 1.0. |
| Raw Vietnamese lọt vào OpenCLIP | Retrieval kém | Luôn ưu tiên `query_en`; thêm warning nếu dịch fail. |
| File vượt 200 dòng | Tăng rủi ro hallucination/bug | Tách `query_parser_rules.py`. |
| Làm hỏng W2 translation tests | Regression W2 | Không rewrite translation logic; chạy lại `tests/test_translation.py`. |
| Tự sửa `routes.py` trái ownership | Vi phạm Leader-owned boundary | Chỉ viết proposal/patch snippet, chờ Leader merge. |

## 12. Dependencies from team

| Dependency | Owner | Status |
|---|---|---|
| Dispatch hook `/api/search` cho Task 3.R1 | Leader | Waiting. |
| `hybrid_search.py` consume QueryPlan/full channel routing | Retrieval | Verify field names before integration. |
| Gemini API key approval | Leader/User | Not available now; fallback only. |
| 20–50 verified query set for accuracy gate | Leader + Team | Use current sample first, expand when available. |

## 13. Stop condition

Dừng lại sau khi tạo contract này.

Chỉ bắt đầu implement khi user/leader phản hồi một trong các câu rõ ràng:

- `Approve`
- `Bắt đầu code`
- `Bắt đầu implement`
