# V-MARS Query Batch Workflow

> **Mục đích:** Chuẩn hóa workflow khi vòng sơ tuyển cung cấp danh sách truy vấn theo file/spreadsheet/nền tảng thi. Tài liệu này tham khảo thông báo sơ tuyển 2025 nhưng không giả định 2026 chắc chắn giống 2025.

---

## 1. Vì sao cần Query Batch Manager

Từ thông báo sơ tuyển 2025 do user cung cấp:

- Bảng A có 25 truy vấn.
- Query được công bố khi bắt đầu thi qua spreadsheet hoặc tab Files trên Codabench.
- Dữ liệu được giới hạn trong một batch cụ thể.

Suy luận cho V-MARS 2026:

- Hệ thống không chỉ cần search từng query rời rạc, mà cần quản lý toàn bộ batch query, trạng thái từng query, câu trả lời đã chọn và file export.
- Nếu 2026 đổi nền tảng hoặc số query, Query Batch Manager vẫn dùng được vì input là adapter CSV/XLSX/JSON.

---

## 2. Query batch flow

```text
Query source (CSV/XLSX/JSON/Codabench Files)
    -> Import + normalize query schema
    -> Assign dataset scope
    -> Search each query in V-MARS
    -> Select frame/video/timestamp or Q&A answer
    -> Mark status
    -> Export submission
    -> Validate format
    -> Upload/submit through platform adapter
    -> Log public/private score
```

---

## 3. Query schema

```json
{
  "query_id": "q001",
  "query_text": "người phụ nữ đứng trước biển UBND",
  "query_type": "kis",
  "batch_id": "batch_1",
  "scope": {
    "scope_id": "batch_1_l21_l30",
    "video_ids": ["L21", "L22", "L23", "L24", "L25", "L26", "L27", "L28", "L29", "L30"]
  },
  "status": "todo",
  "owner": null,
  "selected_answer": null,
  "confidence": null,
  "notes": ""
}
```

Allowed `query_type`:

| Type | Ý nghĩa | Output chính |
|---|---|---|
| `kis` | Known-item/video-frame search | `video_id`, `frame_id`, `timestamp` |
| `qa` | Câu hỏi cần answer text | `answer_text`, evidence frame/segment |
| `temporal` | Cần đoạn/thời điểm | `video_id`, `start_time`, `end_time` |
| `unknown` | Chưa phân loại | Search manual/agent quyết định |

Allowed `status`:

```text
todo -> searching -> selected -> validated -> exported -> submitted
```

Nếu cần sửa answer sau khi export, status quay về `selected` và export version mới.

---

## 4. UI state đề xuất

UI nên có `QueryBatchPanel`:

| Cột | Nội dung |
|---|---|
| Query ID | `q001` |
| Type | `kis`, `qa`, `temporal`, `unknown` |
| Status | todo/searching/selected/exported/submitted |
| Owner | Người đang xử lý |
| Selected answer | Frame/video/time hoặc answer text |
| Confidence | 0-1 |
| Notes | Ghi chú evidence |

Tác vụ UI:

- Import query batch.
- Click query để đưa query vào search box.
- Gán scope vào search filters.
- Save selected result.
- Validate completeness trước export.

---

## 5. Workflow trong ngày thi sơ tuyển batch

1. Import query file ngay khi BTC mở file.
2. Confirm số query và query id.
3. Confirm dataset scope nếu BTC giới hạn batch.
4. Leader chia owner tạm cho từng query hoặc từng nhóm query.
5. Mỗi query xử lý theo V-MARS manual/agent flow.
6. UI lưu selected answer + confidence + evidence.
7. Khi đủ query, chạy local validator.
8. Export submission version `sub_001`.
9. Upload qua nền tảng thi nếu format đúng.
10. Ghi score/log và chỉ chỉnh version mới nếu có lý do.

---

## 6. Completion checks trước export

| Check | Pass khi |
|---|---|
| Query count | Bằng số BTC công bố |
| Query IDs | Không thiếu/không trùng |
| Scope | Đúng batch/video range hoặc `all` nếu không giới hạn |
| KIS answer | Có `video_id` + frame/timestamp |
| Q&A answer | Có `answer_text` và evidence |
| Status | Không còn query `todo` nếu bắt buộc trả lời hết |
| Format | Local validator pass |

---

## 7. Acceptance criteria

- [ ] Import được query từ CSV/XLSX/JSON.
- [ ] Load được ít nhất 25 query trong một batch.
- [ ] Mỗi query lưu được selected answer.
- [ ] Search request tự gắn `scope_id` hoặc `video_ids` nếu query có scope.
- [ ] Export được submission file từ query batch state.
- [ ] Query batch workflow không phụ thuộc Codabench; Codabench chỉ là một adapter.

