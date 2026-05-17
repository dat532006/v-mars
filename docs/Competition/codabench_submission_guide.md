# V-MARS Codabench Submission Guide

> **Mục đích:** Chuẩn bị adapter nộp bài kiểu Codabench dựa trên kinh nghiệm 2025. Đây là tài liệu tham khảo; không khẳng định AI Challenge 2026 chắc chắn dùng Codabench.

---

## 1. Phạm vi

Thông báo 2025 do user cung cấp cho biết:

- Query có thể được cập nhật trên tab Files của Codabench khi bắt đầu thi.
- Codabench có scoring logs tại `LOGS -> Scoring Logs -> stdout/stderr`.
- Scoring logs hiển thị file nộp đúng hoặc không đúng format.
- Điểm live có thể chỉ dựa trên một phần ground truth.

V-MARS cần một adapter `codabench_2025_reference`, nhưng core submission log vẫn độc lập với Codabench.

---

## 2. Workflow Codabench tham khảo

```text
Internal selected answers
    -> Export by Codabench adapter
    -> Local format validator
    -> Upload to Codabench
    -> Read stdout/stderr scoring logs
    -> Record public score + errors
    -> Decide keep/tune/re-export
```

---

## 3. Local validation trước upload

Validator phải kiểm tra tối thiểu:

| Check | Lỗi cần bắt |
|---|---|
| File encoding | Không đọc được UTF-8/CSV |
| Header/columns | Sai tên hoặc thiếu cột |
| Query coverage | Thiếu query hoặc trùng query id |
| ID format | Sai `query_id`, `video_id`, `frame_id` |
| Timestamp | Không phải số hoặc ngoài duration |
| Empty answer | Query bắt buộc nhưng chưa có đáp án |
| Q&A mode | Thiếu answer text nếu query type là `qa` |

Output validator:

```json
{
  "valid": false,
  "errors": [
    {"row": 3, "field": "video_id", "message": "Unknown video id L99"}
  ],
  "warnings": [
    {"row": 8, "field": "confidence", "message": "Low confidence answer"}
  ]
}
```

---

## 4. Lỗi format thường gặp

- Sai tên cột.
- Sai hoặc thiếu query id.
- Sai video id/frame id/timestamp.
- Dùng dấu phẩy trong answer text mà không escape CSV.
- Encoding CSV lỗi.
- Thiếu dòng query.
- Nộp nhầm file của scope/batch khác.
- Export bằng config/index version cũ.

---

## 5. Submission version log

Mỗi lần export/upload tạo record:

```json
{
  "submission_id": "sub_001",
  "platform": "codabench_2025_reference",
  "file": "submissions/sub_001.csv",
  "query_batch_id": "prequal_round_1",
  "dataset_scope": "batch_1_l21_l30",
  "index_version": "openclip_b1_v002",
  "fusion_config": "rrf_v003",
  "validator_status": "passed",
  "public_score": null,
  "private_score": null,
  "scoring_log_path": null,
  "notes": ""
}
```

Sau khi đọc Codabench logs, cập nhật:

- `public_score`
- `scoring_log_path`
- lỗi stdout/stderr nếu có
- quyết định: keep hoặc export version mới

---

## 6. Public/private score rule

Nếu live score chỉ dựa trên một phần ground truth:

- Không đổi toàn bộ config chỉ vì public score tăng/giảm nhẹ.
- Không overfit vào leaderboard tạm.
- Luôn so với internal validation và manual evidence.
- Lưu public score riêng; private/final score chỉ điền khi BTC công bố.

---

## 7. Adapter design

Code structure đề xuất:

```text
backend/
  submission/
    adapters/
      base.py
      generic_csv.py
      generic_jsonl.py
      codabench_2025_reference.py
    validator.py
    exporter.py
```

`codabench_2025_reference.py` chỉ chịu trách nhiệm map internal submission record sang schema platform. Nếu 2026 không dùng Codabench, tạo adapter mới mà không sửa core retrieval.

---

## 8. Acceptance criteria

- [ ] Có sample valid file.
- [ ] Có sample invalid file.
- [ ] Local validator báo lỗi rõ theo dòng/cột.
- [ ] Exporter lưu submission version log.
- [ ] Codabench adapter là tùy chọn, không hard-code vào core submit.

