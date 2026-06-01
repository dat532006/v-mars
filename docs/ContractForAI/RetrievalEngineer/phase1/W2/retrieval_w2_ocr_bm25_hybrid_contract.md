# Retrieval W2 OCR BM25 Hybrid Contract

> **Trạng thái:** ✅ APPROVED (2026-06-01)
> **Owner:** Cường / Retrieval Engineer
> **Reviewer:** Leader cross-role review
> **Branch:** `feature/W2-retrieval-ocr-bm25-hybrid`

## Mục Tiêu

Hoàn thiện kênh Retrieval OCR cho W2: build SQLite FTS từ OCR JSON,
search OCR tiếng Việt/unaccent, và fuse vector + OCR bằng RRF để backend
`/api/search` có thể chạy hybrid mode.

## Phạm Vi Retrieval Được Sở Hữu

- `pipelines/build_text_index.py`: import OCR JSON, migrate OCR runtime columns,
  rebuild OCR FTS khi có `--overwrite`.
- `backend/search/ocr_search.py`: OCR FTS/LIKE search, SearchResult-compatible
  OCR evidence.
- `backend/search/hybrid_search.py`: vector + OCR fusion, graceful OCR-data
  fallback.
- `backend/utils/text_normalization.py`: shared normalize/unaccent/tokenize helpers.
- `tests/test_ocr_retrieval.py`: retrieval fixture and regression tests.

## Tích Hợp Được Approve

- `backend/api/routes.py`: cho phép truyền `vector_engine` và `warnings` vào
  `hybrid_search` qua import-guard dispatch. Đây là integration hook để tránh
  double-load vector engine và để OCR data-missing trả warning đúng nghĩa.
- `docs/Architecture/api_contract.md`: cho phép bổ sung warning
  `ocr_data_not_available` cho `/api/search`.
- Không sửa canonical `backend/database/schema.sql`; OCR `text_unaccent` và FTS5
  tokenizer chỉ được đảm bảo runtime trong `build_text_index.py`.

## Acceptance

- Build index từ `data/ocr/*_ocr.json` hoặc `sample_v001_ocr_sample.json`.
- Chạy lại builder không `--overwrite` trên DB đã có OCR phải fail rõ ràng và
  không phá FTS index hiện có.
- OCR search support exact, unaccent, alias cơ bản (`UBND`/`uy ban`) và
  `video_ids` scope filter.
- OCR evidence trong `/api/search` có `text`, `normalized`, `bbox`,
  `confidence`, `language`, `matched_terms`.
- Nếu OCR table/index trống, hybrid trả vector-only result và warning
  `ocr_data_not_available`, không dùng `ocr_engine_failed`.
- Quality gate thật chỉ được claim sau benchmark real OpenCLIP, không dùng mock
  vector fallback làm quality evidence.

## Approved Exception

- Hai file source Retrieval ban đầu vượt 200 dòng trong commit feature vì gom
  pipeline/parser/SQL smoke vào một baseline W2 hẹp. Exception này chỉ áp dụng
  cho baseline hiện tại; các chỉnh sửa tiếp theo phải giữ diff nhỏ hoặc tách
  module trước khi thêm logic lớn.
