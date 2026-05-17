# V-MARS Submission Strategy

> **Mục đích:** Chuẩn bị submit/export mà không đoán thể lệ 2026. Format chính thức sẽ được cập nhật sau mốc BTC công bố yêu cầu sơ tuyển **25/6/2026**.

---

## 1. Những gì chưa được kết luận

BTC 2026 chưa công bố chính thức:

- Định dạng nộp bài.
- Có submit qua API/web form/file hay không.
- Số lần submit tối đa.
- Chấm theo frame, video, timestamp, segment hay câu trả lời text.
- Có phạt submit sai như các mùa trước hay không.
- Có quy tắc riêng cho hình thức tự động hay không.

Vì vậy hệ thống phải có submission adapter linh hoạt.

---

## 2. Internal submission record

Mọi submit trong UI/agent ghi vào `submission_log` trước.

```json
{
  "batch_id": "prequal_round_1",
  "query_id": "q001",
  "query_text": "người đi xe máy",
  "query_type": "kis",
  "dataset_scope": "all",
  "submitted_frame": "video_001_f0032",
  "submitted_video": "video_001",
  "submitted_time": 32.5,
  "answer_text": null,
  "confidence": 0.87,
  "submission_rank": 1,
  "method": "manual",
  "created_at": "2026-05-17T10:00:00"
}
```

Không phụ thuộc trực tiếp vào format BTC.

---

## 3. Export formats chuẩn bị sẵn

### CSV

```csv
query_id,video_id,frame_id,timestamp,confidence,method
q001,video_001,video_001_f0032,32.5,0.87,manual
```

### JSONL

```json
{"query_id":"q001","video_id":"video_001","frame_id":"video_001_f0032","timestamp":32.5,"confidence":0.87,"method":"manual"}
```

### API payload

```json
{
  "qid": "q001",
  "answer": {
    "video": "video_001",
    "frame": "video_001_f0032",
    "time": 32.5
  }
}
```

Adapter cuối cùng sẽ map internal record sang format BTC.

---

## 4. Platform adapters

Không hard-code nền tảng thi vào core submission. Mỗi nền tảng hoặc format nộp là một adapter riêng.

| Adapter | Dùng khi | Ghi chú |
|---|---|---|
| `generic_csv` | BTC yêu cầu file CSV | Default dễ kiểm tra |
| `generic_jsonl` | BTC yêu cầu JSON/JSONL | Tốt cho answer text/Q&A |
| `manual_web_form` | BTC dùng form/web UI | Export bảng để operator nhập |
| `codabench_2025_reference` | Nếu 2026 dùng Codabench hoặc format tương tự 2025 | Adapter tham khảo, không giả định chắc chắn |

Adapter bắt buộc có:

- `export(records, output_path)`
- `validate(path)`
- `schema_version`
- `required_fields`
- `sample_valid_file`
- `sample_invalid_file`

---

## 5. Submit decision rule

Manual mode:

- Submit khi ít nhất 2 tín hiệu khớp hoặc 1 tín hiệu exact rất mạnh.
- Exact OCR/ASR có thể submit nhanh nếu preview đúng.
- Nếu chỉ visual similarity yếu, preview temporal trước.
- Nếu sai có thể bị phạt, Captain quyết định second attempt.

Agent mode:

- `auto_submit=false` mặc định.
- Chỉ đề xuất submit nếu confidence >= 0.85.
- Nếu confidence 0.65-0.85, UI yêu cầu human confirm.
- Nếu confidence <0.65, agent trả top5 và explanation, không submit.

---

## 6. Public/private score handling

Nếu hệ thống thi chỉ hiển thị một phần điểm live, như thông báo sơ tuyển 2025 từng nêu 50% ground truth:

- Public score chỉ là tín hiệu tham khảo, không phải chất lượng cuối.
- Không đổi toàn bộ fusion weights, index hoặc query parser chỉ vì public score tăng/giảm nhẹ.
- Mọi submission phải lưu `public_score`, `private_score_if_available`, `config_version`, `index_version`, `dataset_scope`.
- Khi public score thấp nhưng manual evidence tốt, kiểm tra khả năng query Q&A không hiện điểm live hoặc ground truth public không đầy đủ.
- Khi public score cao nhưng nhiều answer thiếu chắc chắn, không tự tin quá mức; vẫn cần internal validation.

Submission score record:

```json
{
  "submission_id": "sub_001",
  "file": "submissions/sub_001.csv",
  "platform": "codabench_2025_reference",
  "public_score": 0.42,
  "private_score_if_available": null,
  "config_version": "fusion_rrf_v003",
  "index_version": "openclip_b1_v002",
  "dataset_scope": "batch_1_l21_l30",
  "notes": "Public score may use partial ground truth"
}
```

---

## 7. Format update sau 25/6

Khi BTC công bố yêu cầu:

1. Leader đọc format submit.
2. Cập nhật file này trong 24 giờ.
3. Chọn hoặc tạo platform adapter phù hợp.
4. Tạo hoặc sửa `backend/submission/adapters/<platform>.py`.
5. Viết test case cho 5 submission mẫu.
6. Chạy local validator trước khi upload.
7. Chạy mock end-to-end submit/export.

Checklist cần điền:

| Item | Giá trị BTC công bố |
|---|---|
| Submission medium | TBD |
| Required fields | TBD |
| Frame/time tolerance | TBD |
| Max attempts | TBD |
| Wrong submission penalty | TBD |
| Auto mode rule | TBD |
| Deadline sơ tuyển | TBD |
| Platform adapter | TBD |
| Public/private score rule | TBD |

---

## 8. Acceptance criteria

- [ ] Internal submission log hoạt động.
- [ ] Export CSV và JSONL từ log.
- [ ] Có platform adapter config.
- [ ] Có local format validator.
- [ ] UI submit có confirmation toggle.
- [ ] Undo/cancel last submit trong mock nếu chưa gửi BTC.
- [ ] Public/private score log lưu được theo submission version.
- [ ] Sau 25/6 có adapter chính thức và test.
