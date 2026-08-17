# V-MARS Submission Strategy

> **Mục đích:** Chuẩn bị submit/export mà không đoán thể lệ 2026. Format chính thức sẽ được cập nhật sau mốc BTC công bố yêu cầu sơ tuyển **25/6/2026**.

---

## 1. Những gì chưa được kết luận

> **Cập nhật 17/8/2026 sau buổi tập huấn 4 (16/8).** Phần lớn danh sách này đã
> được trả lời — trích dẫn + mốc thời gian ở
> `tap_huan_buoi4_2026-08-16_giai_dap.md`. Cấp độ nguồn `TRAINER-VERBAL`; file
> thể lệ chính thức BTC hứa gửi sau buổi, khi có thì **văn bản thắng**.

| Câu | Trạng thái |
|---|---|
| Định dạng nộp bài | **Đã rõ khung.** Zip chứa thư mục `submission/`, bên trong là CSV, một đáp án một dòng. Chi tiết ≤100 dòng / không header **chưa xác nhận lại** |
| Submit qua API / web form / file | **File.** Upload zip lên **hệ thống riêng của BTC** — 2026 **không** dùng Codabench |
| Số lần submit tối đa | ❌ **Vẫn chưa biết.** Không ai hỏi trong buổi. Mặc định hành xử như `Force_Last` |
| Chấm theo gì | **Frame.** Sơ tuyển **chỉ** nhận frame (chung kết nhận cả millisecond). Đếm **từ 1**, theo **presentation time**. **±1 frame vẫn tính đúng** |
| Phạt submit sai | Sơ tuyển **không phạt** (PDF thể lệ, ≤100 đáp án/câu). Lỗi cú pháp được BTC **chấm lại tay**. Hạn mức lượt hỏng ❌ chưa biết |
| Quy tắc riêng cho hình thức tự động | **Không có — và tự động hoàn toàn không phải đích nhắm.** Human-in-the-loop hợp lệ; tool trả phí và search ngoài đều hợp lệ |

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

Checklist cần điền — **cập nhật 17/8/2026**, nguồn `TRAINER-VERBAL` (buổi 4):

| Item | Giá trị BTC công bố | Nguồn |
|---|---|---|
| Submission medium | Zip chứa thư mục `submission/` → upload lên hệ thống riêng của BTC (**không** Codabench) | `43:22`, `38:08` |
| Required fields | KIS: `video_id, frame_id` · Q&A: `+ answer` · TRAKE: `video_id, frame_id₁…ₙ`. Video **không** đuôi `.mp4` | `42:39`, `2:08:10` |
| Tên file CSV | **Phải khớp 1-1 tên file đề `.txt`** BTC phát, kể cả tiền tố đợt | `2:11:31`, `2:12:06` |
| Encoding | UTF-8 **không BOM**. Export CSV từ Excel là bẫy kinh điển | `44:09`, `2:13:18` |
| Frame/time tolerance | Frame, đếm **từ 1**, theo **presentation time**. **±1 frame vẫn đúng**. Cửa sổ KIS/Q&A: ~4 s → **5 phút**; TRAKE: ~3–10 frame (điển hình, không phải trần) | `50:03`, `51:11`, `1:04:07`, `1:29:30`, `52:19` |
| Max attempts | ❌ **CHƯA BIẾT** — không ai hỏi. Mặc định `Force_Last` cho tới khi có câu trả lời | — |
| Wrong submission penalty | Sơ tuyển không phạt điểm; lỗi cú pháp được chấm lại tay. Lượt hỏng có trừ hạn mức không: ❌ chưa biết | `2:12:32` |
| Auto mode rule | Không giới hạn kỹ thuật. **Human-in-the-loop hợp lệ**; tool trả phí + search ngoài hợp lệ; tự động hoàn toàn **không** phải đích nhắm | `1:11:24`, `55:44`, `1:15:24` |
| Deadline sơ tuyển | 3 đợt: **21/8, 28/8, 4/9** — 19g30. Đợt 1 dùng **B1**; batch 2 (giao thông + thể thao) cho đợt 2–3. Điểm **cộng tổng** cả 3 đợt | `59:09`, `1:14:23`, `1:17:01` |
| Platform adapter | Hệ thống riêng BTC — tài khoản + thi thử mở chậm nhất **18/8**. `codabench_2025_reference` chỉ còn giá trị tham khảo định dạng | `38:34`, `2:11:09` |
| Public/private score rule | **Giấu 50% điểm, giữ nguyên như 2025** → §6 dưới đây vẫn áp dụng nguyên | `1:20:05` |
| Số câu / cơ cấu | 25 → 30 → 35 nếu không đổi. **Đợt 1: 20–25 câu**, ~15 KIS / 4 Q&A / 1 TRAKE | `2:07:28`, `58:31` |
| Q&A answer | LLM chấm ngữ nghĩa, người đọc lại. Đáp án thường là **tên riêng hoặc con số** → sinh chuỗi **ngắn** | `1:07:10` |
| Chọn frame nào trong đoạn đúng | **Giữa shot.** Frame mờ / frame chuyển cảnh có thể bị loại dù đúng đoạn — mọi bài nộp đều được xem lại bằng mắt | `1:04:48`, `1:05:20` |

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
