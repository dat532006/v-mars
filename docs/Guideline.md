# 📖 HƯỚNG DẪN ĐỌC TÀI LIỆU DỰ ÁN V-MARS (GUIDELINE)

Chào mừng bạn đến với dự án **V-MARS (Vietnamese Multimedia AI Retrieval System)**! Đây là "bản đồ" giúp bạn định vị toàn bộ hệ thống tài liệu, quy trình và nhiệm vụ. Hãy dành 10 phút đọc theo đúng thứ tự dưới đây để nắm bắt 100% dự án.

---

## 🌟 TÌNH HÌNH DỰ ÁN (QUICK CHEATSHEET)

* **Sứ mệnh:** Xây hệ thống AI truy xuất multimedia tiếng Việt, thi đấu tại **AI Challenge TP.HCM 2026 — Bảng A**.
* **Core Value:** **Tìm kiếm chính xác** trong kho dữ liệu lớn multimedia (ảnh, video, audio, text) bằng truy vấn tiếng Việt tự nhiên.
* **Quy mô hệ thống (13 Modules — 3 Tầng Kiến Trúc):**
    1. **Offline Layer:** Keyframe extraction, Visual embedding, OCR, ASR, Object detection, Captioning, Indexing.
    2. **Online Layer:** LLM Query understanding, Hybrid retrieval, Score fusion, VLM reranking, Agent/auto mode.
    3. **Interface Layer:** Interactive search UI, preview, filters, shortcuts, submit workflow.
* **Tiến độ:** Lộ trình **18 tuần** (tháng 5 → tháng 9/2026). Deadline đăng ký **15/6**, sơ tuyển **tháng 8**, chung kết **12-26/9/2026**.

---

## 🧭 CẤU TRÚC THƯ MỤC CỐT LÕI (OVERVIEW)

```
docs/
├── Guideline.md              ← 📖 BẠN ĐANG Ở ĐÂY
├── VibeCode.md               ← 🤖 Kim Cô cho AI Agent
├── Architecture/             ← 🏗️ Kiến trúc, API contract, database schema
│   ├── architecture_overview.md
│   ├── api_contract.md
│   └── database_schema.md
├── Data/                     ← 📦 Data import, manifest, query batch
│   ├── data_pipeline.md
│   └── query_batch_workflow.md
├── Evaluation/               ← 📊 Benchmark, experiment log, fusion tuning
│   ├── evaluation_protocol.md
│   ├── experiment_log.md
│   └── ranking_fusion.md
├── Deployment/               ← 🚀 Setup/runbook/offline mode
│   ├── setup.md
│   └── deployment_guide.md
├── Competition/              ← 🏆 Thông tin thi, đăng ký, submission, Codabench tham khảo
│   ├── ai_challenge_2026_thong_tin_chi_tiet.md
│   ├── registration_checklist.md
│   ├── competition_strategy.md
│   ├── submission_strategy.md
│   └── codabench_submission_guide.md
│
├── Conventions/              ← 📏 "Luật chơi" — Quy chuẩn code, Git, AI rules
│   ├── Rule.md
│   ├── CodingStandard.md
│   └── WorkFlow.md
│
├── Modules/                  ← 🧠 "Linh hồn" — Chi tiết 13 module kỹ thuật
│   ├── ModuleOverview.md
│   ├── 1.OfflineLayer/
│   │   ├── M01_KeyframeExtraction.md
│   │   ├── M02_VisualEmbedding.md
│   │   ├── M03_OCR.md
│   │   ├── M04_ASR.md
│   │   ├── M05_ObjectDetection.md
│   │   ├── M06_Captioning.md
│   │   └── M07_Indexing.md
│   ├── 2.OnlineLayer/
│   │   ├── M08_QueryUnderstanding.md
│   │   ├── M09_HybridRetrieval.md
│   │   ├── M10_ScoreFusion.md
│   │   ├── M11_VLMReranking.md
│   │   └── M13_AgentMode.md
│   └── 3.InterfaceLayer/
│       └── M12_SearchUI.md
│
├── Process/                  ← 👥 Vai trò, learning path, risk matrix
│   ├── Role.md
│   ├── LearningPath.md
│   └── RiskMatrix.md
│
├── TaskBrief/                ← 📋 "Hành động" — Task cụ thể cho từng người mỗi tuần
│   ├── README.md
│   ├── phase2_phase3_taskbriefs.md
│   ├── Leader/
│   ├── RetrievalEngineer/
│   ├── MultimediaEngineer/
│   ├── UIEngineer/
│   └── LLMEngineer/
│
├── ContractForAI/            ← 📜 Contract đã/đang chờ approve trước khi code
│
├── RoadMap/                  ← 🗺️ "Lộ trình" — Kế hoạch tổng thể & chi tiết tuần
│   ├── MasterRoadMap.md
│   └── phase1_foundation/       ← Phase 2-3 hiện nằm trong TaskBrief/phase2_phase3_taskbriefs.md
│
└── Plan/
    ├── PLAN-ai-challenge-research-p1.md
    ├── PLAN-ai-challenge-research-p2.md
    └── PLAN-ai-challenge-research-p3.md  ← 📊 Nghiên cứu ban đầu
```

---

## 🚦 THỨ TỰ ĐỌC LOGIC (STEP-BY-STEP)

### 🛑 BƯỚC 1: XÁC ĐỊNH VỊ TRÍ & TẦM NHÌN
1. **[Role & Responsibility](./Process/Role.md):** XEM ĐẦU TIÊN. Bạn thuộc Role nào trong team 4-5 người?
2. **[Module Overview](./Modules/ModuleOverview.md):** Hiểu 13 module kỹ thuật cốt lõi của hệ thống V-MARS.

### ⚙️ BƯỚC 1.5: ĐỌC CÁC DOC VẬN HÀNH SAU REVIEW
Các file đã được gom theo nhóm thư mục, nhưng vẫn là tài liệu bắt buộc theo ngữ cảnh. Không bỏ qua chỉ vì không còn nằm ở root `docs/`.

1. **[Architecture Overview](./Architecture/architecture_overview.md)** + **[API Contract](./Architecture/api_contract.md)** + **[Database Schema](./Architecture/database_schema.md):** Kiến trúc, API và schema chuẩn.
2. **[Setup Guide](./Deployment/setup.md)** + **[Deployment Guide](./Deployment/deployment_guide.md):** Cách chạy local/Docker/offline.
3. **[Evaluation Protocol](./Evaluation/evaluation_protocol.md)** + **[Experiment Log](./Evaluation/experiment_log.md):** Query set, ground truth, metrics, mock competition.
4. **[Data Pipeline](./Data/data_pipeline.md)** + **[Query Batch Workflow](./Data/query_batch_workflow.md):** Import BTC data, scope batch, query file.
5. **[Competition Strategy](./Competition/competition_strategy.md)** + **[Submission Strategy](./Competition/submission_strategy.md):** Chiến thuật thi và adapter nộp bài.
6. **[Codabench Submission Guide](./Competition/codabench_submission_guide.md)** + **[Ranking Fusion](./Evaluation/ranking_fusion.md):** Tham khảo 2025, validator, RRF/weighted tuning.

### ⚙️ BƯỚC 2: KHÁM PHÁ MODULES (13 MODULES — 3 LAYERS)
1. 🔧 **[Offline Layer](./Modules/1.OfflineLayer/):** M01-M07. Keyframe, Embedding, OCR, ASR, Object, Caption, Index.
2. 🔍 **[Online Layer](./Modules/2.OnlineLayer/):** M08-M11 + M13. Query understanding, Hybrid search, Fusion, Reranking, Agent mode.
3. 🖥️ **[Interface Layer](./Modules/3.InterfaceLayer/):** M12. Manual Search UI, preview, filters, submit.

### 🛠️ BƯỚC 3: QUY CHUẨN LÀM VIỆC (CONVENTIONS)
1. **[WorkFlow](./Conventions/WorkFlow.md):** Quy trình nhận task, dùng Git, và quy tắc "No Brief - No Code".
2. **[Coding Standard](./Conventions/CodingStandard.md):** Chuẩn code Python, cấu trúc project, API format.
3. **[AI Agent Rules](./Conventions/Rule.md):** Luật chơi cho AI Agent khi gen code.

### 🤖 BƯỚC 3.5: VIBE CODING
📄 **[VibeCode Protocol](./VibeCode.md)** — Bộ 7 bước Kim Cô khi dùng AI (đánh số từ 0 đến 6):

| Bước | Tên | Ý nghĩa |
|:----:|:----|:--------|
| 0 | **Nạp Ngữ Cảnh** | AI đọc VibeCode → Guideline → Module Overview → Rules → Coding Standard |
| 1 | **Planning Mode** | Phân rã Micro-Task, đánh giá rủi ro |
| 2 | **Ký Hợp Đồng** | Tạo contract.md, chờ Approve |
| 3 | **Luật 200 Dòng** | Chống ảo giác, code incremental |
| 4 | **Strict Ecosystem** | Không import lậu, bảo toàn data, giữ schema |
| 5 | **Push Code Chuẩn** | Lint → đúng nhánh → commit convention → push |
| 6 | **Benchmark & Log** | Chạy benchmark và ghi experiment log khi ảnh hưởng retrieval |

### 🗺️ BƯỚC 4: LỘ TRÌNH & THỰC THI
1. **[Master RoadMap](./RoadMap/MasterRoadMap.md):** Kế hoạch 18 tuần thi đấu.
2. **[Tuần hiện tại](./RoadMap/):** Chi tiết mục tiêu tuần này.

---

## 💡 NGUYÊN TẮC THÉP (GOLDEN RULES)

1. **Single Source of Truth:** Mọi thay đổi logic → update file `.md` tương ứng.
2. **No Brief - No Code:** Phải có task brief được duyệt mới gõ code.
3. **Offline First:** Ưu tiên precompute offline, online chỉ search + rerank.
4. **Accuracy > Features:** Hệ thống ổn định + chính xác > nhiều tính năng nhưng crash.
5. **VibeCode or Die:** Dùng AI mà không theo VibeCode = Code rác bị Revert.
