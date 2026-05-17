# V-MARS Competition Strategy

> **Mục đích:** Chuẩn hóa cách thi live, phân vai, thao tác UI, submit và xử lý sự cố. Đây là tài liệu chiến thuật, không phải thể lệ chính thức của BTC.

---

## 1. Nguyên tắc thi đấu

- Accuracy trước, tốc độ sau; không nộp nếu chưa có bằng chứng đủ mạnh.
- Mọi query đều phải để lại log: query gốc, query variant, tool/channel đã dùng, kết quả submit.
- UI manual là fallback bắt buộc kể cả khi agent hoạt động tốt.
- Không bật VLM rerank cho mọi query nếu latency làm chậm quyết định.
- Khi BTC công bố rule mới, cập nhật `docs/Competition/submission_strategy.md` và luyện mock lại.

---

## 2. Phân vai team 5 người

| Người | Vai trò live | Trách nhiệm |
|---|---|---|
| Leader | Captain | Đọc đề, chia intent, quyết định submit/skip |
| Retrieval | Semantic/Fusion | Query visual, similar search, kiểm tra ranking |
| Multimedia | OCR/ASR/Object | Tìm text, speech, object/color/time filter |
| UI | Operator | Điều khiển UI, preview, temporal, submit |
| LLM/Agent | Query/Agent | Query variants, agent mode, explain/log |

Team 4 người: Leader kiêm LLM/Agent.

---

## 3. Quy trình xử lý một query live

```text
0-15s: Leader đọc đề, xác định loại query
15-45s: Retrieval/UI chạy semantic + query variants
45-90s: Multimedia chạy OCR/ASR/object nếu có tín hiệu
90-150s: UI preview top candidates + temporal neighbors
150-210s: Nếu chưa chắc, bật rerank top10 hoặc search similar
210-270s: Leader quyết định submit/skip/second attempt
270-300s: Ghi log và reset cho query tiếp theo
```

Với query dễ có hit rõ, submit sớm hơn.

---

## 4. Query strategy theo loại

| Loại query | Tín hiệu ưu tiên | Chiến thuật |
|---|---|---|
| Visual scene/action | OpenCLIP/SigLIP | Query EN rõ, xem top20, temporal expand |
| OCR chữ cụ thể | OCR FTS + fuzzy | Search keyword raw/unaccent, sau đó visual verify |
| ASR lời nói | ASR FTS | Search phrase/keyword, map timestamp về frame |
| Object/count/color | Object filter + visual | Lọc person/vehicle/color, rồi visual ranking |
| Mixed | OCR/ASR/object trước nếu cụ thể | RRF + preview top candidates |
| Video KIS | Người xem mô tả lại | Tạo 3-5 query variants, search visual + similar |
| Temporal/event | ASR/time/neighbor | Tìm anchor rồi mở ±10s/shot |

---

## 5. Keyboard workflow bắt buộc

| Phím | Dùng khi |
|---|---|
| `/` hoặc `Ctrl+Enter` | Focus search |
| `Enter` | Submit search |
| Arrow keys | Duyệt grid |
| `Space` | Select frame |
| `P` | Toggle preview |
| `[` `]` | Neighbor frames |
| `S` | Search similar |
| `1-9` | Quick select top result |
| `Ctrl+Z` | Undo last submit nếu UI hỗ trợ |

Mỗi mock competition phải đo time-to-submit bằng keyboard workflow.

---

## 6. Khi nào dùng rerank/agent

### Bật VLM rerank khi

- Top 20 có nhiều ảnh gần giống nhau.
- Query có quan hệ phức tạp: người-vật-thao tác-không gian.
- Candidate đúng có khả năng nằm trong top50 nhưng rank thấp.

### Không bật rerank khi

- OCR/ASR exact match đã rõ.
- Còn dưới 60 giây và top candidate đủ chắc.
- GPU đang gần OOM hoặc hệ thống lag.

### Dùng agent khi

- Query mixed cần thử nhiều tool.
- Cần giải thích nhanh tại sao top result phù hợp.
- Manual search sau 2 phút chưa có hướng.

Agent không auto-submit trừ khi confidence rất cao và rule BTC cho phép.

---

## 7. Mock competition

Từ W4, mỗi tuần ít nhất 2 buổi:

- 10 query/buổi.
- 5 phút/query hoặc theo rule mới nhất.
- Ghi `time_to_first_candidate`, `time_to_submit`, `wrong_submit`, `tool_used`.
- Sau buổi mock, tạo top 3 lỗi: retrieval, OCR/ASR/object, UI, coordination, data/index.

Template log:

```text
Query ID:
Query text:
Type:
Submitted:
Correct:
Time to submit:
Tools used:
Failure reason:
Action item:
```

---

## 8. Batch sơ tuyển workflow

Nếu vòng sơ tuyển dùng query file/spreadsheet và file submission như format tham khảo 2025:

### 0-10 phút đầu

- Import query list vào Query Batch Manager.
- Confirm số query và query id.
- Confirm dataset scope, ví dụ batch/video range nếu BTC giới hạn.
- Chọn platform adapter: `generic_csv`, `generic_jsonl`, `manual_web_form` hoặc adapter nền tảng cụ thể.

### Trong thời gian làm bài

- Chia query theo owner tạm:
  - Retrieval: visual/KIS.
  - Multimedia: OCR/ASR/object.
  - LLM/Agent: Q&A/mixed/query variants.
  - UI: lưu selected answer và evidence.
- Mỗi query phải có status rõ: `todo`, `searching`, `selected`, `validated`, `exported`, `submitted`.
- Search request phải dùng đúng `scope_id` nếu BTC giới hạn batch.

### Trước khi nộp

- Chạy completeness check: không thiếu query bắt buộc.
- Chạy local format validator.
- Export submission version.
- Leader duyệt file trước upload.

### Sau khi có public score

- Ghi score vào submission log.
- Đọc stdout/stderr nếu có.
- Không đổi toàn bộ config chỉ vì public score biến động nhỏ.
- Nếu lỗi format, sửa adapter/validator trước rồi export version mới.
- Nếu score thấp nhưng manual evidence tốt, kiểm tra query Q&A hoặc partial ground truth.

---

## 9. Incident playbook

| Sự cố | Xử lý ngay |
|---|---|
| UI trắng/lỗi | Mở Swagger/backup UI, dùng `/api/search` |
| Search chậm | Tắt rerank, giảm top_k, dùng FAISS |
| Không thấy thumbnail | Vẫn dùng frame_id/video preview, kiểm tra static mount sau |
| Qdrant lỗi | Chuyển FAISS snapshot |
| API ngoài lỗi | Rule-based query + no external API |
| Không chắc submit | Preview temporal, hỏi Captain, tối đa 1 second attempt |
| Validator fail | Không upload, sửa file/adapter trước |
| Public score thấp | Kiểm scoring log, internal validation, Q&A visibility trước khi đổi config |
| Query ngoài scope | Kiểm tra `scope_id`, reset filter hoặc scope manifest |

---

## 10. Acceptance criteria

- [ ] Team thuộc phân vai live.
- [ ] UI Engineer thao tác full keyboard được.
- [ ] Mỗi tuần có mock log.
- [ ] Có submission/export test sau khi BTC công bố format.
- [ ] Có offline fallback cho search và submit.
- [ ] Có batch workflow nếu BTC dùng query file/submission file.
