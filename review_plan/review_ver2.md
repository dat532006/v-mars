# Review Contract Ver2 — AI Challenge 2026 Plan/Docs Fix

> Ngày tạo: 17/5/2026  
> Vai trò review: AI Challenge Technical Auditor / Solution Architect / Competition Coach  
> Phạm vi: cập nhật các gap Must fix sau review plan/docs, đồng bộ vào tài liệu triển khai liên quan.

---

## 1. Bối cảnh và nguồn dùng để quyết định

### Thông tin chính thức từ AI Challenge

- AI Challenge TP.HCM 2026 yêu cầu xây trợ lý ảo truy xuất và phân tích dữ liệu lớn multimedia gồm hình ảnh, âm thanh và văn bản.
- Cuộc thi định hướng 2 hình thức: truyền thống và tự động.
- Deadline đăng ký dự kiến: 15/6/2026.
- Nội dung/yêu cầu sơ tuyển dự kiến công bố: 25/6/2026.

Nguồn nội bộ đã đọc: `ai_challenge_2026_thong_tin_chi_tiet.md`.

### Suy luận từ các năm trước

- Bài thi có khả năng gần Known-Item Search, Video KIS, Q&A, temporal/event retrieval.
- Có khả năng cần query batch, scope/range video, submission adapter và log public/private score.

### Nhận định kỹ thuật

- Plan V-MARS đúng hướng nhưng trước khi triển khai cần chốt 3 việc P0: đăng ký trong W1, MVP end-to-end tối giản, và bộ query seed/ground-truth workflow để benchmark.
- Không nên để đăng ký nằm ở W5-W6 vì deadline 15/6 trùng cuối W4; mọi hồ sơ/owner phải sẵn sàng từ W1.
- `queries.jsonl` phải được hiểu theo 2 giai đoạn: seed query trước, ground truth thật sau khi có video/frame mẫu.

---

## 2. Fix scope đã duyệt

| Việc | Lý do | Người phù hợp | Output | Trạng thái |
|---|---|---|---|---|
| Đưa đăng ký vào W1 | Deadline 15/6 chính thức, không thể để cuối W5-W6 | Leader | Checklist + owner | Fixed in docs |
| MVP end-to-end tối giản | Chứng minh hệ thống chạy thật trước khi mở rộng OCR/ASR/VLM | Leader + Retrieval + UI | Demo text -> frame | Fixed in docs |
| Tạo 50 query mẫu | Có benchmark thay vì cảm tính | LLM + Leader | `data/eval/queries.jsonl` | Seed file created, annotation pending |

---

## 3. File đã tạo/cập nhật

| File | Nội dung thay đổi |
|---|---|
| `review_plan/review_ver2.md` | Contract review ver2 và log fix |
| `docs/Competition/registration_checklist.md` | Checklist đăng ký W1, owner, hồ sơ, acceptance criteria |
| `data/eval/queries.jsonl` | 50 query seed chia theo visual/OCR/ASR/object/mixed |
| `docs/Evaluation/evaluation_protocol.md` | Làm rõ seed query vs ground truth, annotation workflow |
| `docs/RoadMap/MasterRoadMap.md` | Đưa đăng ký vào W1, đổi Phase 2 thành polish/adapt |
| `docs/RoadMap/phase1_foundation/README.md` | Cập nhật W1 gồm registration + MVP evidence + query seed |
| `docs/RoadMap/phase1_foundation/W1_CoreRetrieval.md` | Thêm task đăng ký, demo acceptance, query seed/annotation |
| `docs/TaskBrief/Leader/phase1/w1.md` | Leader nhận owner đăng ký và MVP demo evidence |
| `docs/TaskBrief/LLMEngineer/phase1/w1.md` | Query seed 50 câu + trạng thái pending annotation |
| `docs/TaskBrief/phase2_phase3_taskbriefs.md` | Đổi W5-W6 thành xác nhận đăng ký, không bắt đầu hồ sơ sau deadline |
| `docs/TaskBrief/README.md` | Đồng bộ tên phase 2 thành Enhance & Adapt |
| `docs/Plan/PLAN-ai-challenge-research-p3.md` | Đồng bộ roadmap W1/W5-W6 và việc cần làm 7 ngày |

---

## 4. Acceptance criteria sau fix

- [x] Có contract review ver2 trong `review_plan/`.
- [x] Có checklist đăng ký riêng, owner rõ ràng.
- [x] Roadmap W1 có đăng ký, MVP text -> frame và query seed.
- [x] Có `data/eval/queries.jsonl` với 50 query seed.
- [x] Evaluation protocol phân biệt query seed và ground truth thật.
- [ ] Sau khi có 10-20 video mẫu, Leader + LLM phải annotate `ground_truth` cho tối thiểu 20 query W1/W2.
- [ ] Trước 25/6/2026, tối thiểu 50 query phải có ground truth thật để chạy benchmark.

---

## 5. Should Fix 2-3 tuần — giải thích chi tiết

| Việc | Bối cảnh | Lý do cần sửa | So với điểm cũ | Mức quan trọng |
|---|---|---|---|---|
| OCR tiếng Việt + BM25 | Chủ đề 2026 có văn bản; dữ liệu Việt Nam thường có biển hiệu, bảng tên, subtitle, slide, logo chữ | CLIP/OpenCLIP không đọc chữ đáng tin cậy; nếu query có từ khóa cụ thể như UBND, trường học, tên địa điểm thì OCR là đường thắng nhanh | Plan cũ có OCR nhưng nếu làm sau UI/rerank thì mất lợi thế query text; cần giữ W2 P0/P1 | High |
| ASR transcript + search | Chủ đề 2026 có âm thanh; các năm gần đây có dạng Q&A hoặc truy vấn nội dung nói | Nếu video có lời thoại/phóng sự, đáp án có thể nằm trong transcript chứ không nằm rõ trong frame | Plan cũ có faster-whisper W3 là đúng, nhưng cần thêm đo tốc độ, timestamp alignment và fallback model nhỏ | High |
| RRF fusion + ablation | Hệ thống có nhiều kênh: visual, OCR, ASR, object, caption | Không fusion thì mỗi query phải chọn thủ công kênh; score raw khác scale nên weighted fusion dễ sai, RRF là baseline ổn định | Plan cũ đã có M10 tốt; điểm cần sửa là bắt buộc ablation/report để chứng minh tăng chất lượng | High |
| Mock competition W4 | AI Challenge có yếu tố tốc độ, submit, UI thao tác và phối hợp nhóm | System search tốt nhưng UI chậm hoặc team không phối hợp vẫn thua trong thi live | Plan cũ có mock test nhưng cần log time-to-submit, wrong submit, crash/session rõ hơn | High |
| Offline no-API mode | 2026 chưa công bố có được dùng API ngoài khi thi hay không | Nếu phụ thuộc Gemini/GPT/VLM API mà bị chặn, query parser/rerank/agent có thể tê liệt | Plan cũ có fallback local nhưng cần coi offline là mode mặc định để thiết kế, API là optional | High |

---

## 6. Phần chưa đủ dữ liệu để kết luận

- Chưa có format dữ liệu chính thức 2026.
- Chưa có metric/format nộp bài chính thức.
- Chưa biết có được dùng API ngoài trong lúc thi hay không.
- Chưa có dataset mẫu thực tế của team, nên `data/eval/queries.jsonl` hiện là seed query, chưa phải benchmark-ready ground truth.
