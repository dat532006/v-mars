# 🗺️ MASTER ROADMAP: V-MARS (18 WEEKS)

## 📌 BỨC TRANH TỔNG THỂ

- **Mục tiêu:** Xây hệ thống AI truy xuất multimedia tiếng Việt, thi đấu **AI Challenge TP.HCM 2026 Bảng A**.
- **Core Value:** **Chính xác**, **Nhanh**, **Ổn định**, **Dễ thao tác khi thi live**.
- **Kiến trúc:** 3 Layers — 13 Modules (Offline → Online → Interface).
- **Stack:** Python + FastAPI + React + Qdrant + OpenCLIP + PaddleOCR + faster-whisper + YOLOv8 + Qwen2.5-VL.

---

## 🏗️ PHASE 1: FOUNDATION (NỀN TẢNG) — Tuần 1-4

> **Mục tiêu:** Có hệ thống MVP chạy được end-to-end: text query → top frame results.

### Tuần 1: Core Retrieval (MVP1)
- 📝 Chốt owner đăng ký, danh sách thành viên và checklist hồ sơ trước deadline 15/6.
- 🏗️ Setup repo, Docker, docker-compose, CI.
- 🎬 `extract_frames.py`: ffmpeg + PySceneDetect → keyframes.
- 🧠 `run_openclip.py`: OpenCLIP ViT-L/14 → embeddings.
- 📦 FAISS IndexFlatIP → vector search.
- 🌐 FastAPI `/search` endpoint.
- 🖥️ React UI grid cơ bản.
- 🧩 Compatibility scaffold: `scope_id`, query batch mock, submission export/validate mock.
- 📊 Evaluation scaffold: `data/eval/queries.jsonl` 50 seed queries + benchmark skeleton.
- **Output:** Nhập text → hiển thị top 20 frame; có bằng chứng demo text -> frame; có checklist đăng ký owner rõ ràng.

### Tuần 2: OCR + Tiếng Việt (MVP2)
- 🔤 `run_ocr.py`: PaddleOCR + VietOCR → OCR text.
- 📝 SQLite FTS5 / BM25 cho OCR search.
- 🌏 Vietnamese query expansion (VI↔EN translation).
- 🖥️ UI: filter panel, OCR text highlight.
- 📊 Benchmark 20 queries.
- **Output:** Tìm được frame có chữ tiếng Việt.

### Tuần 3: ASR + Object + Fusion (MVP3)
- 🎤 `run_asr.py`: faster-whisper → transcript + timestamps.
- 🎯 `run_objects.py`: YOLOv8 → object metadata.
- 🔀 Score fusion v1 (RRF).
- 🧠 LLM query decomposition prototype.
- 🖥️ UI: video preview + temporal navigation. **(Tier 0 – T0.2: làm mượt temporal browse để người vận hành tự xử câu động.)**
- **Output:** Hybrid search: visual + OCR + ASR + object.

### Tuần 4: Reranking + UI thi đấu (MVP4)
- 🧠 SigLIP embedding (multi-model).
- ⭐ VLM reranking (Qwen2.5-VL 7B) top 50. **(Tier 0 – T0.1: thêm chế độ clip-level — chấm trên cụm 3–5 frame, toggle; mặc định single-frame cho KIS.)**
- 🔀 Dynamic weight by query type.
- ⌨️ UI: keyboard shortcuts, submit workflow.
- 🔍 Search similar frame.
- 🎬 **(Tier 0 – T0.3: thêm chế độ dense motion sampling vào `extract_frames.py`, versioned/additive — KHÔNG overwrite artifact M01 cũ.)**
- 📊 Mock test 50 queries, measure p@10.
- **Output:** Hệ thống đủ mock test kiểu VBS.

---

## 🧩 NÂNG CẤP EVENT / TEMPORAL RETRIEVAL — TIER 0 / TIER 1 (SINGLE SOURCE OF TRUTH)

> Bối cảnh: lớp truy vấn **NL-based Traffic/Soccer Event** (chuỗi sự kiện theo thời gian + tình huống động) cần năng lực ngoài KIS frame-tĩnh. Quyết định chốt: chia 2 tier để không phá nền static (75% điểm) và không lãng phí trước khi biết đề BTC (25/6).
> Contract gốc: `docs/ContractForAI/Leader/phase2/event_temporal_retrieval_upgrade_contract.md`.

### ✅ Tier 0 — Overlay Phase 1 (kích hoạt NGAY, no-regret, dùng chung cả static & dynamic)

| Mã | Hạng mục | Module | Tuần | Ràng buộc |
|---|---|---|---|---|
| T0.1 | Clip-level VLM rerank (3–5 frame/clip, toggle) | M11 | W4 | Mặc định single-frame cho KIS để giữ latency |
| T0.2 | Temporal browse UI mượt (preview ±giây, neighbor, search-similar) | M12 | W3–W4 | Mở rộng cái đã plan, không rewrite |
| T0.3 | Dense motion sampling ở shot động | M01 | W4 | Versioned/additive, KHÔNG `--force` lên artifact cũ |

→ Tier 0 **không tạo module mới**, chỉ nâng cấp M01/M11/M12 đã có → **W1–W4 giữ nguyên khung roadmap**, chỉ W3/W4 đầy hơn chút. **Week 1 và Week 2 KHÔNG bị ảnh hưởng.**

### ⏸️ Tier 1 — Phase 2, bắt đầu **W5** (GATED theo đề BTC 25/6)

| Module | Tên | Vai trò |
|---|---|---|
| M14 (mới) | Object Tracking & Tracklets | Nối detection per-frame thành quỹ đạo (ByteTrack/IoU) |
| M15 (mới) | Event/Action Detection | Motion-primitive (hình học, no-train) + VLM clip verify |
| M16 (mới) | Temporal Event & Sequence Search | Decompose chuỗi sự kiện + verify thứ tự → segment |
| M08↑ / M10↑ / M13↑ | Nâng cấp | Event decomposition / sequence-aware fusion / agent sequence tools |

**Tiêu chí kích hoạt đầy đủ Tier 1 (quyết sau 25/6):** tỉ lệ câu động > 25%, **hoặc** đề bắt buộc thi tự động (agent), **hoặc** câu động không cho human-browse, **hoặc** có partial-credit đáng kể. Nếu không thỏa → giữ Tier 1 ở mức "suggest mode", ưu tiên static.

---

## 🔧 PHASE 2: ENHANCE & ADAPT (NÂNG CẤP & THÍCH ỨNG) — Tuần 5-8

> **Mục tiêu:** Tối ưu accuracy, hoàn tất xác nhận đăng ký nếu chưa có phản hồi, adapt theo đề chính thức.

### Tuần 5-6: Polish + Registration Confirmation
- 📝 Kiểm tra lại trạng thái đăng ký và lưu bằng chứng xác nhận; không để tới sau 15/6 mới bắt đầu hồ sơ.
- 🖼️ Captioning (BLIP-2) cho keyframe chọn lọc.
- 🤖 Agent/auto search mode prototype.
- 🔧 Temporal expansion nâng cao (shot-level).
- 🖥️ UI performance optimization (< 200ms).
- 🚦 **Tier 1 — W5 spike (đường base no-dep):** IoU-tracker + 3 motion-primitive (stop/turn/lane_change) trên 1 video traffic mẫu → quyết định go/no-go (M14/M15 prototype). Xem contract `event_temporal_retrieval_upgrade_contract.md`.
- 🚦 **Tier 1 — W6:** pipeline event offline + EVENT INDEX + `/api/search/event` (traffic). **Chỉ commit đầy đủ nếu đề BTC 25/6 thỏa tiêu chí kích hoạt.**
- 📄 Duy trì `docs/Architecture/architecture_overview.md` và các runbook sau review.

### Tuần 7-8: Adapt theo đề chính thức (25/6)
- 📋 **Đọc yêu cầu sơ tuyển** (công bố 25/6).
- 🔄 Điều chỉnh pipeline theo format dữ liệu thật.
- 🧾 Cập nhật dataset manifest, scope filter, query batch adapter và submission adapter theo rule thật.
- 🧪 Validate public/private score logging nếu nền tảng thi có leaderboard tạm.
- 📊 Benchmark với query mẫu chính thức.
- ⚡ Optimize cho cấu hình máy thi.
- 🏷️ Freeze features, version tag.

---

## 🏆 PHASE 3: COMPETITION (THI ĐẤU) — Tuần 9-18

> **Mục tiêu:** Sơ tuyển → Chung kết. Stability + Speed + Accuracy.

### Tuần 9-12: Sơ tuyển Prep
- 🏋️ Luyện thi live **3x/tuần**.
- ⚙️ Fine-tune fusion weights.
- 🐛 Fix bugs dưới stress.
- 📦 Chuẩn bị file nộp đúng format.
- 🧩 Luyện workflow query batch: import query file → search → save answer → validate/export → upload.
- 🏷️ Kiểm tra scope batch/range trước mọi lần search/export.
- 📊 Track metrics mỗi buổi luyện.

### Tuần 13-14: Sơ tuyển (tháng 8)
- 🎯 **THI SƠ TUYỂN**.
- 📊 Phân tích kết quả → improvement list.

### Tuần 15-16: Chung kết Prep
- 🔧 Upgrade yếu điểm phát hiện từ sơ tuyển.
- 🏋️ Luyện thi chung kết **daily**.
- 🧊 Final freeze → production version.

### Tuần 17-18: Chung kết (12-26/9)
- 🏆 **THI CHUNG KẾT**.
- 📋 Phân vai thi live chuẩn.
- 📊 Ghi log mọi query để phân tích sau.

---

## 📅 MỐC QUAN TRỌNG

| Mốc | Deadline | Trạng thái |
|-----|----------|-----------|
| MVP1: Text→Frame | 25/5 | ⬜ |
| MVP2: + OCR VN | 1/6 | ⬜ |
| MVP3: + ASR + Object | 8/6 | ⬜ |
| MVP4: + Rerank + UI | 15/6 | ⬜ |
| Đăng ký thi: checklist + owner | 25/5 | ✅ Owner + checklist đã cập nhật 17/5 |
| Đăng ký thi: nộp/xác nhận | Trước 15/6 | ✅ Đã nộp 17/5; ⬜ còn lưu bằng chứng nội bộ |
| Đề sơ tuyển công bố | 25/6 | ⬜ |
| Pipeline stable | 13/7 | ⬜ |
| Sơ tuyển | Tháng 8 | ⬜ |
| Kết quả sơ tuyển | 30/8 | ⬜ |
| Chung kết | 12-26/9 | ⬜ |
| Trao giải | Tháng 10 | ⬜ |
