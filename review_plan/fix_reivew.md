# Contract: Fix Review Gaps From `review.md`

> **Tên contract:** `fix_reivew.md`  
> **Ngày:** 2026-05-17  
> **Nguồn yêu cầu:** `review_plan/review.md`  
> **Phạm vi:** Sửa toàn bộ gap Critical/High/Medium chính được nêu trong review bằng tài liệu vận hành thật trong `docs/`.

---

## 1. Mục tiêu

Biến báo cáo review từ danh sách nhận xét thành các tài liệu có thể dùng ngay để triển khai V-MARS:

- Có kiến trúc chuẩn và boundary rõ.
- Có setup/deployment để chạy lại trên máy mới.
- Có evaluation protocol để benchmark thay vì đo cảm tính.
- Có data pipeline để nhận data BTC đúng cách.
- Có API contract để backend/UI/agent không lệch nhau.
- Có chiến thuật thi và submission adapter placeholder.
- Có protocol fusion/rerank.
- Có task brief khung cho Phase 2-3.
- Chuẩn hóa docs hiện có từ 12 module sang 13 module, tách M12 manual UI và M13 Agent mode.

---

## 2. File đã thêm mới

| File mới | Gap trong review được xử lý | Nội dung chính | Mức cải thiện |
|---|---|---|---|
| `docs/architecture_overview.md` | Thiếu kiến trúc chuẩn | Architecture diagram, module boundary, BTC data flow, API boundary, environment modes | Từ mô tả rải rác thành single source of truth |
| `docs/setup.md` | Thiếu setup guide | Yêu cầu máy, `.env`, chạy local, Docker, data mẫu, smoke test | Thành viên mới có thể dựng môi trường theo checklist |
| `docs/deployment_guide.md` | Thiếu deployment/runbook | Target deploy, Docker compose production, index versioning, offline mode, rollback | Giảm rủi ro không chạy được khi thi |
| `docs/evaluation_protocol.md` | Thiếu benchmark protocol | 50 query ground truth, metrics, target, benchmark command, mock protocol | Chuyển từ cảm tính sang đo p@5/p@10/MRR/time |
| `docs/data_pipeline.md` | Data policy chưa rõ | Raw read-only, manifest, import BTC dataset, QA, backup/versioning | Trả lời rõ: không ném raw data thẳng vào DB |
| `docs/api_contract.md` | API docs còn rải rác | Response envelope, SearchResult, filters, `/search`, `/frame`, `/submit`, `/agent/search` | Backend/UI/agent có contract tích hợp rõ |
| `docs/competition_strategy.md` | Thiếu chiến thuật thi live riêng | Phân vai, workflow 5 phút/query, query strategy, keyboard, incident playbook | Team có quy trình luyện và vận hành live |
| `docs/submission_strategy.md` | Thiếu submit strategy | Internal submission record, CSV/JSON/API export, update sau 25/6 | Không đoán format BTC nhưng chuẩn bị adapter |
| `docs/ranking_fusion.md` | Fusion/rerank cần tuning protocol | RRF default, weighted policy, VLM topK policy, ablation/logging | Fusion có quy tắc tune và đo lường |
| `docs/phase2_phase3_taskbriefs.md` | Phase 2-3 chưa có task brief | W5-W18 theo role, output, acceptance criteria | Roadmap sau W4 có hướng thực thi cụ thể |

---

## 3. File đã sửa

| File sửa | Trước khi sửa | Sau khi sửa | Tốt hơn ra sao |
|---|---|---|---|
| `docs/Guideline.md` | Ghi “12 Modules”, chưa trỏ tới docs mới | Ghi “13 Modules”, thêm các docs vận hành sau review vào tree và reading order | Onboarding biết đọc đúng tài liệu mới, không miss setup/evaluation/API |
| `docs/VibeCode.md` | Core reading list chưa có docs mới; M12 còn gợi ý agent | Thêm architecture/API/evaluation/setup/deployment/data/competition/submission docs; tách M12 manual và M13 agent | AI agent và dev có context đầy đủ trước khi code |
| `docs/Modules/3.InterfaceLayer/M12_SearchUI.md` | Tiêu đề lẫn “Search UI + Agent Mode” | Đổi thành “Interactive Search UI (Manual Mode)”; Agent chỉ là hook gọi M13 | Giảm nhầm trách nhiệm UI và agent planner |
| `docs/Conventions/Rule.md` | Ghi “12 module kỹ thuật” | Sửa thành “13 module kỹ thuật” | Nhất quán với ModuleOverview |
| `docs/RoadMap/MasterRoadMap.md` | Ghi 12 modules và `architecture.md` cũ | Sửa thành 13 modules, trỏ `architecture_overview.md` | Roadmap khớp docs hiện tại |
| `docs/Plan/PLAN-ai-challenge-research-p3.md` | Documentation deliverables thiếu các file review yêu cầu, có tên cũ | Cập nhật checklist các file đã tạo, bỏ trùng `setup.md/submission_strategy.md`, trỏ `architecture_overview.md` | Plan phản ánh trạng thái docs mới |

---

## 4. So sánh cũ và mới theo gap analysis

| Gap từ `review.md` | Trạng thái cũ | Trạng thái mới | Đánh giá |
|---|---|---|---|
| Evaluation protocol + ground truth benchmark | Chỉ có `experiment_log.md` template | Có `docs/evaluation_protocol.md` với query mix, metrics, command, mock protocol | Critical gap đã xử lý ở mức tài liệu triển khai |
| Setup/deployment guide | Docker/setup rải rác trong W1/Role/TechStack | Có `setup.md` và `deployment_guide.md` riêng | Critical gap đã xử lý |
| Phase 2-3 task brief | Roadmap tổng quát, task chi tiết mới có W1-W4 | Có `phase2_phase3_taskbriefs.md` W5-W18 theo role | High gap đã xử lý khung |
| Competition/submission strategy | Có phân vai trong `Role.md`, chưa có doc riêng | Có `competition_strategy.md` và `submission_strategy.md` | High gap đã xử lý |
| Agent mode MVP nhỏ | M13 khá tham vọng | `api_contract.md` và `phase2_phase3_taskbriefs.md` chốt MVP all-tools + RRF, no auto-submit mặc định | Giảm rủi ro quá tải |
| VLM rerank quá chậm | Có mô tả top30/top50 nhưng chưa có policy | `ranking_fusion.md` định nghĩa off/fast/balanced/deep và benchmark top10/top30 | Có kiểm soát latency |
| Data policy/sample dataset | Rải rác trong M01/W1 | `data_pipeline.md` chuẩn hóa manifest, raw read-only, import BTC, QA/versioning | Rõ workflow khi nhận data BTC |
| Mâu thuẫn 12/13 module | Guideline/Rule/Roadmap còn ghi 12; ModuleOverview ghi 13 | Đã sửa các chỗ còn lại thành 13, M12/M13 tách trách nhiệm | Consistency gap đã xử lý |

---

## 5. Vì sao bản mới tốt hơn

### 5.1. Từ “plan tốt” sang “có thể triển khai”

Trước đây docs mô tả đúng thuật toán nhưng còn thiếu những tài liệu vận hành bắt buộc. Sau sửa, team có thể:

- Dựng môi trường theo `setup.md`.
- Chạy ổn định/rollback theo `deployment_guide.md`.
- Nhận data BTC theo `data_pipeline.md`.
- Tích hợp API theo `api_contract.md`.
- Benchmark theo `evaluation_protocol.md`.

### 5.2. Giảm rủi ro thi đấu

Các rủi ro Critical/High trong review được chuyển thành runbook:

- Không biết data BTC format gì -> dùng adapter + manifest.
- Không chắc submit format -> dùng internal submission log + adapter.
- UI/agent/backend lệch schema -> có API contract.
- VLM/agent quá chậm -> có policy topK, toggle, fallback.
- Không chạy lại được trên máy khác -> có setup/deployment smoke test.

### 5.3. Nhất quán trách nhiệm module

Trước đây M12 và M13 bị lẫn: UI vừa là manual search vừa nhắc agent. Sau sửa:

- **M12**: Manual Search UI, preview, filters, shortcuts, submit.
- **M13**: Agent planner, tool executor, evaluator, auto-search.

Điều này giúp UI Engineer và LLM/Agent Engineer không giẫm lên phạm vi nhau.

### 5.4. Có nền để cập nhật sau 25/6

Các tài liệu mới cố tình không bịa thể lệ BTC chưa công bố. Thay vào đó chuẩn bị placeholder và checklist để cập nhật trong 24 giờ sau khi có yêu cầu sơ tuyển:

- `submission_strategy.md`
- `data_pipeline.md`
- `api_contract.md`
- `phase2_phase3_taskbriefs.md`

---

## 6. Checklist đã hoàn thành

- [x] Tạo architecture overview.
- [x] Tạo setup guide.
- [x] Tạo deployment guide.
- [x] Tạo evaluation protocol.
- [x] Tạo data pipeline.
- [x] Tạo API contract.
- [x] Tạo competition strategy.
- [x] Tạo submission strategy.
- [x] Tạo ranking fusion guide.
- [x] Tạo phase 2-3 task brief khung.
- [x] Sửa Guideline để đọc đúng docs mới.
- [x] Sửa VibeCode để AI/dev đọc đúng docs mới.
- [x] Sửa M12 để tách khỏi M13.
- [x] Sửa các chỗ còn ghi 12 modules.
- [x] Cập nhật documentation deliverables trong plan P3.

---

## 7. Việc còn lại sau contract

Các việc sau cần làm khi bắt đầu code hoặc khi có data/rule BTC thật:

- Tạo source code/skeleton thực tế theo `setup.md`.
- Viết `scripts/import_btc_dataset.py`.
- Viết `scripts/benchmark.py`.
- Tạo `data/eval/queries.jsonl` với 50 query và ground truth thật.
- Tạo `model_comparison.md` sau khi có benchmark OpenCLIP/SigLIP/VLM.
- Tạo `user_manual.md` và `demo_script.md` sau khi UI/MVP chạy ổn.

---

## 8. Lưu ý

- Workspace hiện tại không phải Git repo tại thời điểm kiểm tra, nên không có `git diff/status` để đính kèm.
- Các thay đổi ở đây là tài liệu Markdown, không chạm raw data, không chạy formatter, không rebuild index.
- Tên file contract giữ đúng theo yêu cầu người dùng: `fix_reivew.md`.

