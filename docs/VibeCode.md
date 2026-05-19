# 🤖 VIBE CODING PROTOCOL: NGHỆ THUẬT ĐIỀU KHIỂN AI GIỮ GÌN DỰ ÁN V-MARS

Chào mừng đến với kỷ nguyên xài AI (Agent/Cursor/Copilot). Để ngăn chặn hiện tượng Ảo giác (Hallucination) biến pipeline thành mớ bòng bong, đây là **Khung Kim Cô** bắt buộc mọi AI Agent phải tuân thủ nghiêm ngặt trong dự án **V-MARS (Vietnamese Multimedia AI Retrieval System)**.

---

## 🛑 BƯỚC 0: MỆNH LỆNH TIÊN QUYẾT (THE ABSOLUTE PRIMER)

Bất cứ khi nào Agent AI (hoặc thành viên Team mới) được khởi động vào một phiên làm việc mới, **hành động đầu tiên tuyệt đối** là phải tìm và đọc trọn vẹn file **`docs/VibeCode.md`** này.

### 📚 Bộ tài liệu xương sống — BẮT BUỘC ĐỌC THEO THỨ TỰ:

| # | File | Mục đích | Khi nào đọc |
|---|------|----------|-------------|
| 1 | **`docs/Guideline.md`** | Bản đồ toàn dự án, cấu trúc thư mục, cách đọc tài liệu | Luôn đọc đầu tiên |
| 2 | **`docs/Modules/ModuleOverview.md`** | 13 Module kỹ thuật (3 Layers), pipeline tổng thể | Luôn đọc |
| 3 | **`docs/Modules/TechStack.md`** | Repos, models, packages được duyệt + `requirements.txt` | Luôn đọc |
| 4 | **`docs/Conventions/Rule.md`** | Luật chơi dành riêng cho AI Agent | Luôn đọc |
| 5 | **`docs/Conventions/CodingStandard.md`** | Chuẩn code Python/React, đặt tên nhánh, commit convention, API format | Luôn đọc |
| 6 | **`docs/Conventions/WorkFlow.md`** | Quy trình Agile-AI 4 giai đoạn vận hành | Luôn đọc |
| 6.1 | **`docs/Architecture/architecture_overview.md`** | Kiến trúc chuẩn, boundary, data flow BTC → index → UI/agent | Luôn đọc |
| 6.2 | **`docs/Architecture/api_contract.md`** | Contract request/response backend, frontend, agent | Khi code API/UI/agent |
| 6.3 | **`docs/Evaluation/evaluation_protocol.md`** | Benchmark, query set, metrics, mock competition | Khi code retrieval/rerank/UI |
| 6.4 | **`docs/Deployment/setup.md` + `docs/Deployment/deployment_guide.md`** | Dựng môi trường, Docker/local/offline mode | Khi setup/chạy demo |
| 6.5 | **`docs/Data/data_pipeline.md`** | Import BTC data, manifest, QA, versioning | Khi xử lý data/index |
| 6.6 | **`docs/Competition/competition_strategy.md` + `docs/Competition/submission_strategy.md`** | Thi live, submit/export, fallback | Khi chuẩn bị mock/thi |
| 6.7 | **`docs/Data/query_batch_workflow.md` + `docs/Competition/codabench_submission_guide.md`** | Query batch, dataset scope, validator, Codabench adapter tham khảo 2025 | Khi chuẩn bị sơ tuyển/file submission |

> **Lưu ý:** Các file trong `Architecture/`, `Data/`, `Evaluation/`, `Deployment/`, `Competition/` không bị bỏ khỏi ngữ cảnh. Từ mục 6.1-6.7 là nhóm tài liệu vận hành bắt buộc: AI phải đọc tối thiểu phần mục lục/contract liên quan trước khi code, và đọc sâu đúng file theo loại task. Không được bỏ qua chỉ vì file không còn nằm ở root `docs/`.

### 📋 Tài liệu công việc — ĐỌC KHI NHẬN TASK:

| # | File | Mục đích |
|---|------|----------|
| 7 | **`docs/TaskBrief/<Role>/phase<X>/w<Y>.md`** | Task Brief tuần hiện tại của **người đang chat** — xác định phạm vi công việc |
| 8 | **`docs/TaskBrief/*/phase<X>/w<Y>.md`** (tất cả role) | Task Brief của **đồng đội** — phát hiện ai đang chờ gì từ bạn (Dependencies) |
| 9 | **`docs/RoadMap/MasterRoadMap.md`** | Lộ trình 18 tuần tổng thể — biết mình đang ở đâu trong dự án |

### 🗄️ Tài liệu kỹ thuật — ĐỌC KHI CẦN THIẾT:

| # | File | Khi nào đọc |
|---|------|-------------|
| 10.1 | **`docs/Modules/1.OfflineLayer/M01_KeyframeExtraction.md`** | Khi code keyframe extraction, audio extraction, timestamp mapping, frame/thumbnail metadata |
| 10.2 | **`docs/Modules/1.OfflineLayer/M02_VisualEmbedding.md`** | Khi code OpenCLIP/SigLIP embedding cho keyframe |
| 10.3 | **`docs/Modules/1.OfflineLayer/M03_OCR.md`** | Khi code OCR tiếng Việt, text detection/recognition, OCR metadata |
| 10.4 | **`docs/Modules/1.OfflineLayer/M04_ASR.md`** | Khi code ASR, transcript, audio timestamp alignment |
| 10.5 | **`docs/Modules/1.OfflineLayer/M05_ObjectDetection.md`** | Khi code object detection, bbox, count, color/object metadata |
| 10.6 | **`docs/Modules/1.OfflineLayer/M06_Captioning.md`** | Khi code captioning cho selected keyframes/shots |
| 10.7 | **`docs/Modules/1.OfflineLayer/M07_Indexing.md`** | Khi code indexing, vector/text index, metadata DB import |
| 11.1 | **`docs/Modules/2.OnlineLayer/M08_QueryUnderstanding.md`** | Khi code query parse, query decomposition, query expansion |
| 11.2 | **`docs/Modules/2.OnlineLayer/M09_HybridRetrieval.md`** | Khi code hybrid search, vector/BM25/object/filter retrieval |
| 11.3 | **`docs/Modules/2.OnlineLayer/M10_ScoreFusion.md`** | Khi code score fusion, weighted fusion, RRF, dynamic weights |
| 11.4 | **`docs/Modules/2.OnlineLayer/M11_VLMReranking.md`** | Khi code VLM reranking, top-K rerank, rerank scoring |
| 12 | **`docs/Modules/3.InterfaceLayer/M12_SearchUI.md`** | Khi code Search UI manual, preview, filters, submit workflow |
| 13 | **`docs/Modules/2.OnlineLayer/M13_AgentMode.md`** | Khi code Agent planner, tool executor, evaluator, auto-search |
| 14 | **`docs/Process/Role.md`** | Khi cần biết ai làm module nào, phân vai thi đấu |

> 💡 **Prompt gợi ý cho đầu phiên:**
> *"Đọc file `docs/VibeCode.md` và toàn bộ tài liệu nó trỏ tới. Đọc cả brief task của tôi (`<Role>`) và mọi người, rồi lên plan công việc cho tôi."*

---

## 🗺️ BƯỚC 1: PLANNING MODE — PHÂN RÃ MICRO-TASKS

Khi User giao một Task, AI **KHÔNG ĐƯỢC PHÉP** tuôn trào code ngay lập tức. Bắt buộc phải:
1. **Phân rã (Micro-Tasking):** Băm nhỏ Task Brief thành các nhóm Micro-task có phạm vi rõ ràng.
2. **Quét Rủi Ro (Risk Assessment):** Đánh giá nguy cơ tiềm ẩn:
   - Script này có phá vector index cũ không?
   - Có làm mất data đã precompute (embeddings, OCR results) không?
   - Có cần download model mới tốn thời gian/VRAM không?
   - Module nào là dependency phải chạy trước?
3. **Giao cho AI nhận xét Contract** trước khi code (chế độ chuyên gia — VD: *"Nhận xét file contract này như một chuyên gia AI Retrieval"*).

---

## 📜 BƯỚC 2: KÝ KẾT HỢP ĐỒNG CODE (CONTRACT FOR AI)

Trước **mỗi nhóm Micro-task**, AI bắt buộc phải khởi tạo một Contract bằng file vật lý:

* **Nơi lưu trữ:**
  * Contract task brief → `docs/ContractForAI/<Role>/phase<X>/W<Y>/<tên_mô_tả>_contract.md`
  * Contract phụ (bugfix/hotfix) → `docs/ContractForAI/<Role>/break_task/<tên>_contract.md`

* **Nội dung hợp đồng bắt buộc:**
  1. **Checklist Plan** — Danh sách việc sẽ làm, file nào `[NEW]` / `[MODIFY]`.
  2. **Risk Assessment** — Bản đánh giá rủi ro (GPU memory, data corruption, index rebuild, model compatibility).
  3. **Mô phỏng Code** — Phác thảo code sẽ viết (pseudo/skeleton).
  4. **Dependencies** — Cần output gì từ module/người khác.

* **Tạm dừng hệ thống (Wait For Approve):** Sau khi tạo Contract, AI **BUỘC PHẢI NGỪNG SINH CODE VÀ IM LẶNG**. Chỉ khi User phản hồi "Approve" hoặc "Bắt đầu sinh code", AI mới được đụng vào Source Code.

> ⚠️ *Nếu AI nhảy thẳng vào code mà chưa tạo Contract → Vi phạm nghiêm trọng → Yêu cầu AI dừng lại ngay.*

---

## 🧱 BƯỚC 3: LUẬT "200 DÒNG" GIỚI HẠN ẢO GIÁC (ANTI-HALLUCINATION)

* **Cấm định mức:** Nghiêm cấm AI nhồi thêm, sửa chữa, hoặc ghi đè một file duy nhất vượt quá **200 dòng code/lần**. Vượt ngưỡng này AI sẽ bị ảo giác, quên import hoặc ghi đè làm mất logic cũ.
* **Giải pháp:** Tách mã nguồn ra làm nhiều file con. Code xong từng nhánh 100 dòng → Test → mới mở dải code mới.
* **Đặc biệt với pipeline scripts:** Mỗi script CHỈ làm **1 việc duy nhất**:
  - `extract_frames.py` → CHỈ tách keyframe
  - `run_openclip.py` → CHỈ extract embedding
  - `run_ocr.py` → CHỈ chạy OCR
  - Không bao giờ gộp 2+ pipeline vào 1 file

---

## 🚧 BƯỚC 4: THANH TRỪNG CÁC SỰ TỰ Ý (STRICT ECOSYSTEM)

### 4.1. Cấm "Import Lậu"
Không cho phép AI tự ý `pip install` các thư viện lạ mà không xin cấp phép rõ ràng từ User. Danh sách model/package đã duyệt nằm trong `docs/Conventions/Rule.md`.

### 4.2. Bảo toàn Dữ liệu (DATA PROTECTION)
Đây là dự án AI — data precompute rất đắt đỏ (tốn GPU, tốn giờ):
* **Embeddings:** Không bao giờ xóa file `.npy` / `.pkl` đã tạo mà không backup trước.
* **Vector Index:** Không rebuild FAISS/Qdrant index khi không cần. Mỗi lần rebuild phải lưu version cũ.
* **OCR/ASR Results:** Kết quả OCR, ASR transcript đã chạy phải được giữ nguyên. Chỉ append, không overwrite.
* **Thư mục `data/raw/`:** Là vùng **READ-ONLY**. Tuyệt đối không sửa/xóa file gốc.

### 4.3. Giữ nguyên Schema
Tôn trọng database schema đã thiết kế trong `docs/Modules/ModuleOverview.md`. Không thay đổi schema mà không có contract được approve.

---

## 🚀 BƯỚC 5: PUSH CODE & LẶP LẠI (PUSH PROTOCOL & ITERATE)

Code xong mỗi nhóm task, lập tức commit & push. Phải vượt 4 trạm gác:

1. **Lint Check:** `ruff check .` hoặc `flake8` — không có Lỗi Đỏ.
2. **Branch Guard:** Cấm push thẳng vào `main` (trừ tài liệu dùng chung). Phải ở nhánh `feature/W<tuần>-<tên>-<mô-tả>`.
3. **Commit Convention:** `<type>(<scope>): <Mô tả tiếng Việt>` — Ví dụ:
   - `feat(embedding): Thêm SigLIP song song OpenCLIP`
   - `fix(search): Sửa normalize score trước RRF fusion`
   - `data(ocr): Chạy batch PaddleOCR cho 50k frames`
   - `exp(rerank): Benchmark Qwen2.5-VL vs MiniCPM-V`
4. **Push & Phản hồi:** Kèm theo file `_contract.md` trong commit. Báo cáo bằng tiếng Việt: *"Đã lên nòng nhánh X chuẩn Git Standard, qua kho nghiệm thu PR đi Sếp!"*.

Sau khi push xong → **Quay lại Bước 2** cho nhóm Micro-task tiếp theo. Lặp lại cho tới khi hoàn thành toàn bộ Task Brief tuần.

---

## 🧪 BƯỚC 6: BENCHMARK & LOG (ĐẶC THÙ AI PROJECT)

Sau mỗi thay đổi ảnh hưởng đến chất lượng retrieval:
1. **Chạy benchmark** trên bộ query test (tối thiểu 20 queries).
2. **Ghi log** vào `docs/Evaluation/experiment_log.md`:
   - Ngày, thay đổi gì, model nào, config nào.
   - Metric: precision@5, precision@10, recall@20, MRR.
   - So sánh với baseline trước đó.
3. **Không merge nếu metric giảm** mà không có lý do chính đáng.

---

## 🔄 TỔNG QUAN QUY TRÌNH

```
┌────────────────────────────────────────────────────────┐
│  Bước 0: Nạp Ngữ Cảnh (Đọc VibeCode + Tài liệu)     │
│  Bước 1: Phân rã Plan Micro-Tasks + Risk Assessment   │
│  ┌──────────────────────────────────────────────────┐  │
│  │  Bước 2: Tạo Contract       ←───── Lặp lại      │  │
│  │  Bước 2b: Review & Approve                       │  │
│  │  Bước 3: Sinh Code (≤200 dòng, 1 script = 1 job)│  │
│  │  Bước 4: Không import lậu, bảo toàn data         │  │
│  │  Bước 5: Push GitHub         ─────→ Nhóm tiếp   │  │
│  │  Bước 6: Benchmark & Log (nếu thay đổi search)   │  │
│  └──────────────────────────────────────────────────┘  │
│  Hoàn tất tất cả nhóm → Tạo PR vào develop            │
└────────────────────────────────────────────────────────┘
```

---

## ⚡ QUICK REFERENCE: CÁC LỆNH THƯỜNG DÙNG

| Hành động | Lệnh |
|-----------|-------|
| Lint Python | `ruff check . --fix` |
| Format Python | `ruff format .` |
| Chạy backend | `uvicorn backend.app:app --reload` |
| Chạy frontend | `cd frontend && npm run dev` |
| Chạy pipeline | `python pipelines/<script>.py --input data/raw/ --output data/<output>/` |
| Build FAISS index | `python pipelines/build_index.py` |
| Git: tạo nhánh | `git checkout -b feature/W<tuần>-<tên>-<mô-tả>` |
| Git: commit | `git commit -m "feat(search): Thêm hybrid retrieval RRF"` |
| Git: push | `git push origin <tên-nhánh>` |
| Benchmark | `python scripts/benchmark.py --queries data/eval/queries.jsonl` |
