# 🧭 W2 DEPENDENCY MAP — Phase 1 / MVP2 OCR

> **Tuần:** W2 (26/5 → 1/6/2026)
> **Milestone:** Tìm được frame có chữ tiếng Việt và hiển thị evidence OCR trên UI.
> **Mục đích:** tránh hiểu nhầm ai chờ ai, artifact nào là input/output, và phần nào được phép làm song song.

---

## 1. Luồng phụ thuộc chính

```mermaid
flowchart LR
    W1["W1 outputs: frames, metadata, OpenCLIP index, search API/UI skeleton, query seed"]

    MM["Multimedia W2\nrun_ocr.py\ndata/ocr/*.json\nQA 20 text frames"]
    LLM["LLM W2\nquery_en\nquery_variants_en\nocr_keywords\n20-query translation eval"]
    RT["Retrieval W2\nbuild_text_index.py\nocr_search.py\nhybrid_search.py"]
    LD["Leader W2\n/api/search filters\n/api/frame OCR detail\nbenchmark + experiment log"]
    UI["UI W2\nFilterPanel\nOCR snippet\nFrame detail OCR panel"]

    W1 --> MM
    W1 --> RT
    W1 --> LD
    W1 --> UI
    W1 --> LLM

    MM -->|"data/ocr/*.json + sample keywords"| RT
    MM -->|"OCR QA + sample frames"| LD
    MM -->|"sample thumbnails/OCR text"| UI

    LLM -->|"query_en / variants / ocr_keywords"| RT
    LLM -->|"payload contract + limitation"| LD

    RT -->|"OCR FTS + OCR/hybrid results + evidence"| LD
    RT -->|"response shape feedback"| UI

    LD -->|"API contract, /api/search, /api/frame"| UI
    LD -->|"schema/init/API constraints"| RT

    UI -->|"field needs + integration issues"| LD
    RT -->|"benchmark numbers / blockers"| LD
    LLM -->|"translation eval notes"| LD
```

---

## 2. Critical path tuần 2

1. **W1 artifact check**
   Cần xác nhận đã có keyframes/metadata, OpenCLIP index hoặc vector search baseline, `/api/search` skeleton, UI grid/search flow, và query seed.

2. **Leader chốt contract tối thiểu**
   Chốt `filters.use_ocr`, `scope_id`, `video_ids`, OCR evidence shape, `/api/frame/{frame_id}` fallback `ocr: []`.

3. **Multimedia tạo OCR sample trước full batch**
   Trong 24h đầu, bàn giao `data/ocr/sample_v001_ocr_sample.json` hoặc sample tương đương tối thiểu 100 frame để Retrieval, Leader và UI không phải chờ full run. Nếu sample hiện có ít hơn 100 frame thì chạy toàn bộ frame hiện có.

4. **Retrieval build text index + OCR search**
   Dùng OCR sample để hoàn thiện `build_text_index.py`, `ocr_search.py`, rồi ghép hybrid v0.

5. **LLM bàn giao query split**
   `query_en`/`query_variants_en` đi vào vector; `query_vi`/`ocr_keywords` đi vào OCR BM25.

6. **Leader nối API + benchmark harness**
   API trả result/evidence đúng contract; benchmark smoke 20 query để log runtime/schema. Quality benchmark p@5/p@10/MRR chỉ được claim khi có ít nhất 20 query `ground_truth_status="verified"`.

7. **UI tích hợp filter/snippet/detail**
   UI dựng mock-first với `OcrMatch` trước khi API/OCR thật sẵn; khi API thật có thì swap data source. Nếu API/OCR chưa sẵn thì empty state/warning phải ổn định.

8. **Integration test cuối tuần**
   Luồng tối thiểu: OCR JSON → SQLite FTS → `/api/search?use_ocr=true` → UI result card/detail → experiment log.

---

## 3. Map theo thành viên

| Role | Input phải có | Output phải giao | Unblock cho ai |
|---|---|---|---|
| **Multimedia Engineer** | `data/frames/`, `data/metadata/*_frames.json`, frame naming/manifest từ W1, schema OCR đã chốt | `pipelines/run_ocr.py`, `data/ocr/sample_v001_ocr_sample.json` trong 24h đầu, `data/ocr/*.json`, `ocr_run_manifest.json`, OCR QA 20 frame, sample keywords | Retrieval build FTS/OCR search; Leader verify `/api/frame`; UI có OCR sample để render |
| **Retrieval Engineer** | OCR JSON sample từ Multimedia, W1 OpenCLIP/vector baseline, frame metadata, query split từ LLM, schema/API constraints từ Leader | `pipelines/build_text_index.py`, `backend/search/ocr_search.py`, hybrid vector+OCR, `channel_scores`, `evidence.ocr_matches`, ablation vector-only vs hybrid | Leader API/benchmark; UI OCR evidence; LLM biết query expansion có hữu ích không |
| **Leader / System Architect** | W1 API skeleton/status, OCR sample, Retrieval OCR/hybrid behavior, LLM query fields, UI field feedback, query seed | API contract/update, `/api/search` filters, `/api/frame/{frame_id}` OCR detail, 20+ verified query hoặc blocker, benchmark report/log, integration notes | UI tích hợp API thật; Retrieval không lệch schema; cả team có benchmark và merge gate |
| **UI Engineer** | W1 search grid/search flow, `/api/search` filter contract, `/api/frame` contract, OCR evidence shape, sample thumbnails/OCR text | Mock-first `FilterPanel`, OCR snippet in `FrameCard`, frame detail OCR panel, loading/error/empty state, UI integration notes | Leader integration test; team demo được MVP2; Retrieval thấy evidence có đủ dùng không |
| **LLM/Agent Engineer** | W1 `queries.jsonl`/query seed, query batch workflow, sample OCR keywords, API/runtime approval nếu dùng Gemini/OpenAI | `backend/utils/translation.py` hoặc research artifact, `query_en`, `query_variants_en`, `ocr_keywords`, 20-query eval, handoff notes | Retrieval hybrid dùng đúng query field; Leader API không encode nhầm raw Vietnamese vào OpenCLIP |

---

## 4. Handoff bắt buộc

| Handoff | Từ | Đến | Ready signal |
|---|---|---|---|
| OCR JSON sample | Multimedia | Retrieval, Leader, UI | Trong 24h đầu có tối thiểu 100 frame hoặc toàn bộ sample hiện có; mỗi record có `frame_id`, `video_id`, `timestamp`, `text_raw`, `text_normalized`, `text_unaccent`, `bbox`, `confidence`, `engine` |
| OCR schema final | Leader + Retrieval | Multimedia, UI | Field OCR thống nhất giữa JSON, SQLite, API response và UI type |
| Text index/search | Retrieval | Leader | `"UBND"` và `"uy ban"` chạy được trên sample nếu data có chữ tương ứng |
| Hybrid query contract | LLM + Retrieval | Leader, UI | Rõ `query_en` cho vector, `query_vi`/`ocr_keywords` cho OCR, warning nếu fallback |
| API response contract | Leader | UI | `/api/search` có `filters.use_ocr`; `/api/frame` trả OCR hoặc `ocr: []` + warning |
| UI evidence feedback | UI | Leader, Retrieval | UI xác nhận field nào thiếu để render snippet/detail mà không parse lại phức tạp |
| Ground truth verified | Leader + LLM | Retrieval, Leader | Có ít nhất 20 query verified trước quality benchmark; nếu chưa đủ thì chỉ claim smoke benchmark |
| Benchmark/QA notes | Multimedia, Retrieval, LLM | Leader | Có số liệu hoặc blocker để ghi `docs/Evaluation/experiment_log.md`; tách smoke vs quality |

---

## 5. Việc có thể làm song song

- **Multimedia:** viết `run_ocr.py`, normalization, resume/versioning, QA template.
- **LLM:** viết fallback dictionary, 20-query translation eval, payload handoff.
- **Leader:** cập nhật contract/API skeleton, benchmark harness, schema check.
- **UI:** dựng `FilterPanel`, optional OCR snippet/detail UI với mocked optional fields trước khi API thật sẵn.
- **Retrieval:** chuẩn bị loader/index builder theo schema draft, nhưng verification thật phải chờ OCR sample.

---

## 6. Merge gate cuối W2

- [ ] Không có role nào claim DONE nếu artifact phụ thuộc vẫn chưa tồn tại.
- [ ] `data/ocr/sample_v001_ocr_sample.json` hoặc sample tương đương được bàn giao trong 24h đầu và có thể import vào SQLite FTS.
- [ ] OCR search trả result có evidence, không chỉ frame id trống.
- [ ] Hybrid v0 không encode raw Vietnamese vào OpenCLIP khi `query_en` đã có.
- [ ] `scope_id`/`video_ids` được áp dụng ở OCR/hybrid path.
- [ ] UI không crash khi OCR missing; detail hiển thị `ocr: []` như empty state.
- [ ] Quality benchmark chỉ được claim khi có ít nhất 20 query verified; nếu chưa đủ thì chỉ ghi smoke benchmark/blocker vào `docs/Evaluation/experiment_log.md`.
- [ ] Contract/PR ghi rõ phần nào là implemented, phần nào là pending data/annotation.
