# Phase 2-3 Task Briefs

> **Mục đích:** Bổ sung phần review chỉ ra còn thiếu: task brief sau W4. Đây là kế hoạch thực thi mức role cho W5-W18, sẽ được tách thành file riêng theo role khi bước vào từng tuần.

---

## Phase 2: Enhance & Adapt (W5-W8)

### W5-W6: Polish, xác nhận đăng ký, chuẩn bị 25/6

| Role | Việc chính | Output |
|---|---|---|
| Leader | Kiểm tra trạng thái đăng ký đã chuẩn bị từ W1, viết setup/deployment, kiểm tra one-command run | Registration confirmation, `setup.md`, deployment smoke test |
| Retrieval | Benchmark OpenCLIP/SigLIP, RRF/weighted, search similar | Fusion report, similar search API |
| Multimedia | Data QA, OCR/ASR/object audit, caption selected shots nếu kịp | QA report, caption sample |
| UI | Submit workflow, keyboard workflow, usability mock | Submit panel, shortcut test |
| LLM/Agent | Agent MVP all-tools + RRF, query parser test suite | `/api/agent/search`, parser accuracy report |
| Multimedia + Leader | **🚦 Tier 1 spike (W5, đường base no-dep):** IoU-tracker + 3 motion-primitive (stop/turn/lane_change) trên 1 video traffic → demo event JSON, quyết định go/no-go | `pipelines/run_tracking.py` prototype, `pipelines/run_events.py` prototype, go/no-go note |

> **🧩 Tier 1 (Event/Temporal — M14/M15/M16):** bắt đầu **W5 spike**; pipeline event offline + EVENT INDEX + `/api/search/event` ở **W6**. **Commit đầy đủ GATED theo đề BTC 25/6** (câu động > 25%, hoặc thi auto, hoặc không cho human-browse). Tier 0 (clip rerank/temporal browse/dense sampling) đã làm ở Phase 1. SSOT: `docs/RoadMap/MasterRoadMap.md` §"Nâng cấp Event/Temporal"; contract: `docs/ContractForAI/Leader/phase2/event_temporal_retrieval_upgrade_contract.md`.

Acceptance:

- [ ] Hệ thống chạy end-to-end trên 10-20 video mẫu.
- [ ] Có 50 query ground truth verified; nếu còn `pending_annotation` thì không được tính vào benchmark chính.
- [ ] Có mock competition đầu tiên.
- [ ] Có offline mode không phụ thuộc API ngoài.
- [ ] Query batch + submission validate/export chạy được với adapter generic.
- [ ] **(Tier 1 spike)** Có demo event JSON từ 1 video traffic + note go/no-go; KHÔNG overwrite artifact M01/M05 cũ.

### W7-W8: Adapt theo yêu cầu BTC sau 25/6

| Role | Việc chính | Output |
|---|---|---|
| Leader | Đọc rule/format BTC, cập nhật docs/schema/adapter | Rule delta note, updated submission adapter |
| Retrieval | Tune index/fusion theo data thật | Benchmark on BTC sample |
| Multimedia | Import BTC data, chọn rebuild/import assets, tạo scope manifest | BTC manifest, processing report |
| UI | Sửa submit/export đúng format BTC, hiển thị scope/query batch | End-to-end submit test |
| LLM/Agent | Tune prompt/query types theo query mẫu BTC, Q&A/temporal handling | Prompt v2, agent benchmark |

Acceptance:

- [ ] `scripts/import_btc_dataset.py` hoặc adapter tương đương chạy được.
- [ ] Submit/export đúng format BTC công bố.
- [ ] Scope filter đúng batch/range BTC nếu được công bố.
- [ ] Public/private score log có field riêng nếu nền tảng hỗ trợ.
- [ ] Benchmark trên data thật hoặc sample thật.
- [ ] Freeze feature scope cho sơ tuyển.

---

## Phase 3: Competition (W9-W18)

### W9-W12: Sơ tuyển prep

| Role | Việc chính | Output |
|---|---|---|
| Leader | Lịch mock 3 buổi/tuần, quản lý bug/stability | Mock reports, release candidate |
| Retrieval | Tune weights, fix retrieval failures | Fusion config frozen |
| Multimedia | Reprocess data lỗi, QA OCR/ASR/object | Data quality report |
| UI | Tối ưu thao tác live, giảm lag | UI performance report |
| LLM/Agent | Agent suggest mode, query variants panel | Agent final MVP |

Acceptance:

- [ ] Không crash trong 2 mock liên tiếp.
- [ ] Avg time-to-submit giảm qua từng tuần.
- [ ] Có release tag/snapshot trước sơ tuyển.

### W13-W14: Sơ tuyển

| Role | Việc chính | Output |
|---|---|---|
| Leader | Điều phối thi, kiểm submit, lưu logs | Submission package, run log |
| Retrieval | Theo dõi search quality, hotfix config nếu được phép | Config note |
| Multimedia | Theo dõi data/index lỗi | Incident notes |
| UI | Vận hành UI, backup workflow | Submission history |
| LLM/Agent | Query variants, explain, agent backup | Query log |

Acceptance:

- [ ] File/package nộp đúng format.
- [ ] Có post-mortem ngay sau sơ tuyển.

### W15-W16: Chung kết prep

| Role | Việc chính | Output |
|---|---|---|
| Leader | Chọn 3 điểm yếu lớn nhất sau sơ tuyển | Improvement backlog |
| Retrieval | Cải thiện failure patterns | Updated benchmark |
| Multimedia | Bổ sung preprocess cần thiết | Data/index vNext |
| UI | Drill daily, optimize live operations | Time-to-submit report |
| LLM/Agent | Prompt/agent final tuning | Agent readiness report |

Acceptance:

- [ ] Daily mock hoặc ít nhất 5 buổi/tuần.
- [ ] Final freeze trước ngày thi.

### W17-W18: Chung kết

| Role | Việc chính | Output |
|---|---|---|
| Leader | Captain, quyết định submit | Final run log |
| Retrieval | Semantic/similar search | Query evidence |
| Multimedia | OCR/ASR/object/time search | Query evidence |
| UI | Operate, preview, submit | Submission records |
| LLM/Agent | Agent/query variant/explain | Query variants log |

Acceptance:

- [ ] Không thay code lớn trong giai đoạn thi nếu không bắt buộc.
- [ ] Có backup index/database/UI.
- [ ] Ghi log đầy đủ để post-mortem.

---

## Split rule

Khi đến đầu mỗi tuần:

1. Leader tách phần tuần đó thành `docs/TaskBrief/<Role>/phase<X>/w<Y>.md`.
2. Mỗi brief có owner, review buddy, dependencies, definition of done.
3. Không code nếu chưa có brief/contract được approve theo VibeCode.
