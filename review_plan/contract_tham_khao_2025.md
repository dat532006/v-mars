# Contract Tham Khảo AI Challenge 2025 Cho V-MARS 2026

> **Ngày:** 2026-05-17  
> **Nguồn đầu vào:** Thông báo Vòng sơ tuyển đợt 1 AI Challenge 2025 do user cung cấp trong hội thoại.  
> **Mục đích:** Rút kinh nghiệm vận hành từ format sơ tuyển 2025, bổ sung vào plan 2026 theo hướng adapter/fallback, không hard-code vì thể lệ 2026 có thể khác.

---

## 1. Phân loại thông tin

### Thông tin từ thông báo 2025 do user cung cấp

- Vòng sơ tuyển đợt 1 diễn ra ngày **31/08/2025**.
- Bảng A có **25 câu truy vấn**.
- Bảng B có **15 câu truy vấn**.
- Phạm vi dữ liệu đợt 1 chỉ dùng **Batch 1**, từ video **L21 đến L30**.
- Nội dung truy vấn được cung cấp qua spreadsheet batch 1/batch 2 hoặc tab Files trên **Codabench** khi bắt đầu thi.
- Codabench có log kiểm tra đúng/sai format file nộp tại `LOGS -> Scoring Logs -> stdout/stderr`.
- Điểm hiển thị trong quá trình thi dựa trên **50% ground truth**.
- Điểm cuối cùng chấm trên **100% ground truth**.
- Query dạng **Q&A** không được chấm/hiển thị điểm trong thời gian thi.

### Suy luận áp dụng cho 2026

- 2026 có thể tiếp tục dùng batch-scoped data, Codabench, file submission, public/private scoring hoặc Q&A.
- 2026 cũng có thể thay đổi hoàn toàn: số query, nền tảng nộp, format file, batch range, cách chấm, hoặc auto mode.
- Vì vậy chỉ nên bổ sung các lớp **adapter**, **config**, **workflow**, không gắn cứng logic 2025 vào core retrieval.

---

## 2. Mục tiêu bổ sung

Thêm khả năng vận hành dạng sơ tuyển/batch competition:

```text
Query batch file
    -> Query Batch Manager
    -> Dataset Scope Filter
    -> V-MARS Core Retrieval
    -> Result selection / Q&A answer
    -> Submission Builder
    -> Local Format Validator
    -> Codabench or platform adapter
    -> Submission log + public/private score log
```

Core V-MARS không đổi:

```text
data -> feature extraction -> index -> hybrid search -> fusion/rerank -> UI/agent
```

---

## 3. Những phần nên thêm vào docs/plan

| Hạng mục | Lý do từ 2025 | Cách thêm an toàn cho 2026 | Ảnh hưởng nếu 2026 khác |
|---|---|---|---|
| Query Batch Manager | 2025 có 25 query Bảng A được công bố lúc thi | Load query từ CSV/XLSX/JSON/Codabench files, quản lý trạng thái từng query | Vẫn hữu ích nếu query đến từ nguồn khác |
| Dataset Scope Filter | 2025 chỉ dùng L21-L30 | Thêm filter `dataset_scope`, `video_id_range`, `batch_id` | Nếu 2026 dùng all data, set scope = all |
| Codabench Submission Adapter | 2025 nộp/validate trên Codabench | Tạo adapter tùy nền tảng, không gắn vào core submit log | Nếu không dùng Codabench, viết adapter mới |
| Local Format Validator | Codabench có log đúng/sai format | Validate trước khi upload, tránh mất lượt submit | Luôn hữu ích với mọi format nộp |
| Public/Private Score Handling | 2025 live score chỉ 50% GT | Log public score riêng, không tune mù theo leaderboard | Luôn hữu ích nếu có leaderboard tạm |
| Q&A Mode | 2025 Q&A không hiện điểm live | Hỗ trợ answer text dựa OCR/ASR/caption; đánh dấu score visibility | Nếu không có Q&A, mode này tắt |
| Submission Versioning | Codabench nhiều lần nộp/log | Lưu submission file, config, index version, score | Luôn hữu ích để post-mortem |

---

## 4. File đề xuất tạo/sửa

### 4.1. Tạo mới `docs/query_batch_workflow.md`

Nội dung cần có:

- Input query từ CSV/XLSX/JSON.
- Schema query:
  ```json
  {
    "query_id": "q001",
    "query_text": "...",
    "query_type": "kis|qa|temporal|unknown",
    "batch_id": "batch_1",
    "scope": {"video_ids": ["L21", "L22"]},
    "status": "todo|searching|selected|exported|submitted",
    "selected_answer": null,
    "notes": ""
  }
  ```
- UI state cho 25 query.
- Workflow: import query -> search -> select -> validate -> export.
- Acceptance criteria:
  - Load được 25 query.
  - Mỗi query lưu được selected answer.
  - Export được submission file từ state.

### 4.2. Tạo mới `docs/codabench_submission_guide.md`

Nội dung cần có:

- Codabench là **adapter tham khảo 2025**, không giả định chắc chắn cho 2026.
- Các bước:
  1. Export submission từ internal log.
  2. Run local validator.
  3. Upload lên Codabench nếu 2026 dùng nền tảng này.
  4. Đọc scoring logs stdout/stderr.
  5. Ghi public score vào score log.
- Các lỗi format thường gặp:
  - Sai tên cột.
  - Sai query id.
  - Sai video id/frame id/timestamp.
  - Encoding CSV lỗi.
  - Thiếu dòng query.
- Acceptance criteria:
  - Có validator.
  - Có sample valid/invalid file.
  - Có submission version log.

### 4.3. Sửa `docs/submission_strategy.md`

Thêm mục:

- Platform adapter:
  - `codabench_2025_reference`
  - `generic_csv`
  - `generic_jsonl`
  - `manual_web_form`
- Public/private score handling:
  - Public score chỉ là tín hiệu tham khảo.
  - Không đổi fusion weights chỉ dựa trên public score.
  - Mọi submission lưu `public_score`, `private_score_if_available`, `config_version`.

### 4.4. Sửa `docs/api_contract.md`

Thêm endpoint/contract:

- `POST /api/query-batch/import`
- `GET /api/query-batch/{batch_id}`
- `PATCH /api/query/{query_id}/selection`
- `POST /api/submission/export`
- `POST /api/submission/validate`

### 4.5. Sửa `docs/data_pipeline.md`

Thêm:

- Dataset scope:
  ```json
  {
    "scope_id": "batch_1_l21_l30",
    "video_ids": ["L21", "L22", "L23", "L24", "L25", "L26", "L27", "L28", "L29", "L30"]
  }
  ```
- Search API phải nhận `scope_id` hoặc `video_ids`.

### 4.6. Sửa `docs/evaluation_protocol.md`

Thêm:

- Public/private leaderboard handling.
- Không overfit public score.
- Submission score log:
  ```json
  {
    "submission_id": "sub_001",
    "file": "submissions/sub_001.csv",
    "public_score": 0.42,
    "private_score": null,
    "config_version": "fusion_rrf_v003",
    "index_version": "openclip_b1_v002",
    "notes": "Public score based on partial ground truth"
  }
  ```

### 4.7. Sửa `docs/competition_strategy.md`

Thêm workflow sơ tuyển batch:

- 0-10 phút đầu: import query list, confirm scope.
- Chia 25 query cho team.
- Mỗi query có owner tạm.
- Sau khi chọn đủ answers, chạy validator.
- Upload thử nếu nền tảng cho phép kiểm format.
- Không đổi toàn bộ config chỉ vì public score biến động nhỏ.

---

## 5. Thiết kế kỹ thuật đề xuất

### 5.1. Query batch manager

Code structure đề xuất:

```text
backend/
  query_batch/
    importer.py
    models.py
    repository.py
    service.py
    export_state.py
```

Frontend:

```text
frontend/src/components/
  QueryBatchPanel.tsx
  QueryStatusTable.tsx
  SubmissionExportPanel.tsx
```

### 5.2. Submission adapter

Code structure:

```text
backend/
  submission/
    adapters/
      base.py
      generic_csv.py
      generic_jsonl.py
      codabench_reference.py
    validator.py
    exporter.py
```

Interface:

```python
class SubmissionAdapter:
    def export(records: list[SubmissionRecord], output_path: str) -> None:
        ...

    def validate(path: str) -> ValidationResult:
        ...
```

### 5.3. Dataset scope filter

Search request bổ sung:

```json
{
  "query": "...",
  "filters": {
    "scope_id": "batch_1_l21_l30",
    "video_ids": ["L21", "L22", "L23", "L24", "L25", "L26", "L27", "L28", "L29", "L30"]
  }
}
```

Fusion/rerank chỉ nhận candidates nằm trong scope.

---

## 6. Rủi ro và cách kiểm soát

| Rủi ro | Nếu thêm theo kiểu hard-code | Cách kiểm soát |
|---|---|---|
| 2026 không dùng Codabench | Code submit bị sai hướng | Tách Codabench thành adapter tùy chọn |
| 2026 không chia batch L21-L30 | Scope filter gây thiếu kết quả | Scope mặc định là all |
| 2026 không có Q&A | Q&A mode tốn công | P2/toggle, không chặn KIS retrieval |
| Format file nộp khác | Validator sai | Validator đọc config/schema ngoài |
| Public score gây overfit | Tối ưu nhầm 50% GT | Bắt buộc internal benchmark + submission versioning |

---

## 7. Definition of Done

Sau khi implement contract này, docs/code cần đạt:

- [x] Có `docs/query_batch_workflow.md`.
- [x] Có `docs/codabench_submission_guide.md`.
- [x] `submission_strategy.md` có platform adapter và public/private handling.
- [x] `api_contract.md` có query batch/import/export/validate endpoints.
- [x] `data_pipeline.md` có dataset scope filter.
- [x] `evaluation_protocol.md` có public/private score log.
- [x] `competition_strategy.md` có batch sơ tuyển workflow.
- [x] Plan không khẳng định 2026 chắc chắn giống 2025.
- [x] Mọi logic 2025 reference đều bật/tắt bằng config/adapter.

---

## 7.1. Implementation log

Đã triển khai contract này bằng các thay đổi tài liệu sau:

- Tạo `docs/query_batch_workflow.md`.
- Tạo `docs/codabench_submission_guide.md`.
- Sửa `docs/submission_strategy.md`: thêm platform adapters, local validator, public/private score handling.
- Sửa `docs/api_contract.md`: thêm `scope_id` vào search filters và các endpoint query-batch/export/validate.
- Sửa `docs/data_pipeline.md`: thêm dataset scope manifest và rule scoped search.
- Sửa `docs/evaluation_protocol.md`: thêm public/private leaderboard handling và submission score log.
- Sửa `docs/competition_strategy.md`: thêm batch sơ tuyển workflow.
- Sửa `docs/Guideline.md`, `docs/VibeCode.md`, `docs/Plan/PLAN-ai-challenge-research-p3.md`: đưa các docs mới vào reading order/deliverables.

---

## 8. Kết luận

Nên thêm các phần tham khảo 2025 vì lợi ích cao và rủi ro thấp nếu thiết kế đúng dạng adapter. Điểm quan trọng là **không biến Codabench, Batch L21-L30, 25 query hay Q&A live-score rule thành giả định cứng cho 2026**. Chúng chỉ là compatibility layer giúp team sẵn sàng nếu 2026 giữ format tương tự.
