# 📅 TUẦN 4 — RERANK + UI THI ĐẤU (MVP4)

> **Thời gian:** 9/6 → 15/6/2026
> **Milestone:** Hệ thống đủ mock test kiểu VBS. KPI benchmark: **hit@10 ≥ 0.5 + MRR ≥ 0.4** (QĐ-W4-1).
> **Modules:** M02 (SigLIP), M10, M11, M12
> **Tier 0 overlay tuần này:** T0.1 clip-level rerank (Task 4.4), T0.3 dense motion sampling (Task 4.10). Định nghĩa Tier xem `docs/RoadMap/MasterRoadMap.md` §"Nâng cấp Event/Temporal". Tier 1 (M14–M16) bắt đầu W5, KHÔNG làm trong Phase 1.
> **⚠️ Deadline đăng ký thi: 15/6!** Checklist hiện ghi đã nộp 17/5; W4 cần xác nhận lại và lưu bằng chứng nội bộ.
>
> **📌 QĐ-W4 (Leader chốt 2026-06-12, sau review TaskBrief):**
> - **QĐ-W4-1 (KPI):** GT hiện tại 28/28 query ≤4 relevant frames (median 2.5) → trần toán học p@10 ≈ 0.25, target "p@10 > 0.5" cũ bất khả thi theo định nghĩa. Đổi: benchmark tự động đo **hit@10 ≥ 0.5 + MRR ≥ 0.4** làm pass/fail; p@5/p@10 vẫn báo cáo nhưng chỉ so sánh giữa config. Mock competition đo theo `evaluation_protocol.md` §6 (correct submission rate ≥50%, time-to-submit <3', crash 0) — KHÔNG đo p@k trong mock. GT 50 query mới annotate relevant theo SHOT/RANGE.
> - **QĐ-W4-2 (latency):** chốt theo protocol: <1000ms no-rerank, <30s rerank — đo trên **máy thi/GPU**; CPU local (hiện ~2.2s) chỉ ghi reference, không fail gate. Audit thêm mục đo riêng text-encode.
> - **QĐ-W4-3 (lịch):** đăng ký 15/6 CỨNG. **Mock competition dời sang 16/6** (đầu W5). Scope được phép trượt sang W5 không tính fail W4: Task 4.10b dense sampling (T0.3) + benchmark SigLIP full (4.1 smoke trước). Ưu tiên 3 ngày còn lại: RT-P1-1/4.2 → UI 4.6+4.R1 → 50 GT.

---

## 🎯 MỤC TIÊU CUỐI TUẦN

- [ ] SigLIP embedding bổ sung (multi-model fusion)
- [ ] VLM reranking top 30 candidates (Qwen2.5-VL)
- [ ] Dynamic weight by query type
- [ ] UI: full keyboard shortcuts + submit workflow
- [ ] Search similar frame (image-to-image)
- [ ] **Benchmark 50 queries → hit@10 ≥ 0.5 + MRR ≥ 0.4** (QĐ-W4-1; p@k báo cáo tham khảo)
- [ ] **Mock competition 16/6** (QĐ-W4-3) — đo correct submission rate ≥50%, time-to-submit <3'
- [ ] **Xác nhận đăng ký + lưu bằng chứng nội bộ trước 15/6**

---

## 👤 AI RETRIEVAL ENGINEER

### Task 4.1: SigLIP Multi-model
- **Module:** M02 (secondary)
- **Ước lượng:** 1.5 ngày
- **Checklist:**
  - [ ] `pipelines/run_siglip.py`: SigLIP base embedding
  - [ ] Build FAISS index cho SigLIP
  - [ ] `backend/search/vector_search.py` update: support multi-model
  - [ ] Benchmark: OpenCLIP+SigLIP fusion vs OpenCLIP-only

### Task 4.2: Dynamic Weighted Fusion
- **Module:** M10
- **Ước lượng:** 1 ngày
- **Checklist:**
  - [ ] `backend/search/fusion.py` update:
    - Nhận query_type từ M08
    - Apply weight preset theo type
    - Config weights qua YAML/JSON file (dễ tune)
  - [ ] Benchmark: dynamic > fixed weights

### Task 4.3: Search Similar (Image-to-Image)
- **Ước lượng:** 0.5 ngày
- **Checklist:**
  - [ ] `backend/search/similar_search.py`:
    - Input: frame_id → lấy embedding → query FAISS → top-K
  - [ ] API: `POST /api/search/similar {frame_id, top_k}`

---

## 👤 LLM/AGENT ENGINEER

### Task 4.4: VLM Reranking
- **Module:** M11
- **Ước lượng:** 2.5 ngày
- **Checklist:**
  - [ ] `backend/search/rerank.py`:
    - Load Qwen2.5-VL 7B (hoặc MiniCPM-V 2B fallback)
    - Input: top 30 candidates + query
    - Score each: "Rate 0-10 how well this image matches: {query}"
    - Combine: 0.7 × fusion_score + 0.3 × vlm_score
  - [ ] **(Tier 0 – T0.1) Chế độ clip-level rerank:** input cụm 3–5 frame quanh candidate thay vì 1 ảnh; prompt hỏi sự kiện/nhân quả; toggle qua API param `rerank_mode=frame|clip`; **mặc định `frame` cho KIS** để giữ latency.
  - [ ] Benchmark: rerank p@5 vs no-rerank p@5 (ghi riêng số liệu mode `frame` và `clip`)
  - [ ] Optimize: batch images, preload model
  - [ ] Tích hợp vào pipeline: toggle rerank on/off qua API param
  - **Lưu ý:** Tier 0 chỉ thêm *chế độ* trên M11 hiện có, không tạo module mới. Event/sequence reasoning đầy đủ là Tier 1 (M14–M16), bắt đầu W5 — KHÔNG làm trong W4.

---

## 👤 UI ENGINEER

### Task 4.5: Keyboard Shortcuts
- **Module:** M12
- **Ước lượng:** 1 ngày
- **Checklist:**
  - [ ] Install Mousetrap.js
  - [ ] Shortcuts:
    - `Ctrl+Enter` / `/` → focus search
    - `Enter` → submit search
    - Arrow keys → navigate grid
    - `Space` → select frame
    - `S` → search similar
    - `P` → toggle preview
    - `[` `]` → temporal neighbors
    - `1-9` → quick select

### Task 4.6: Submit Workflow
- **Ước lượng:** 1 ngày
- **Checklist:**
  - [ ] `SubmitPanel.tsx`:
    - Select frame → "Submit" button
    - Confirmation dialog (toggleable)
    - Submission log (history)
    - Undo last submit
  - [ ] API: `POST /api/submit` ghi đủ `batch_id`, `query_id`, `dataset_scope`, answer, adapter/config/index version nếu có
  - [ ] Query batch panel: import/list query, save selected answer
  - [ ] Export submissions bằng adapter `generic_csv`/`generic_jsonl` trước khi BTC công bố format thật
  - [ ] Local validator chạy qua `/api/submission/validate`
  - [ ] Public/private score log có chỗ nhập sau mock/platform upload

### Task 4.7: Search Similar UI
- **Ước lượng:** 0.5 ngày
- **Checklist:**
  - [ ] Right-click frame → "Search Similar"
  - [ ] Hoặc phím `S` khi chọn frame
  - [ ] Hiển thị kết quả similar trên grid mới

---

## 👤 LEADER / SYSTEM ARCHITECT

### Task 4.8: Mock Competition + Xác nhận đăng ký
- **Ước lượng:** 2 ngày
- **Checklist:**
  - [ ] **Xác nhận trạng thái đăng ký trên website/email trước 15/6**
  - [ ] Lưu screenshot/email xác nhận vào thư mục team quản lý riêng, không commit thông tin cá nhân
  - [ ] Tổ chức mock test:
    - Chuẩn bị 50 queries (từ Task 1.8 + bổ sung)
    - Ground truth (đáp án đúng)
    - Mỗi người tự search → ghi submission qua query batch workflow
    - Kiểm tra `scope_id` trước khi export
  - [ ] Chạy benchmark script → tính precision@5, p@10, MRR
  - [ ] Viết experiment_log.md:
    - Baseline (W1): OpenCLIP-only → p@10 = ?
    - W2: + OCR → p@10 = ?
    - W3: + Hybrid → p@10 = ?
    - W4: + Rerank → p@10 = ?
  - [ ] Identify top 3 yếu điểm → plan W5-6

### Task 4.9: Performance Audit
- **Ước lượng:** 0.5 ngày
- **Checklist:**
  - [ ] Search latency: target < 1000ms (không rerank), < 30s (có rerank) — đo trên máy thi/GPU; CPU local ghi reference, không fail gate (QĐ-W4-2)
  - [ ] Đo riêng text-encode latency (ứng viên tối ưu: cache query embedding)
  - [ ] UI: grid smooth 100 items
  - [ ] Memory: không OOM khi search liên tục

---

## 👤 MULTIMEDIA PROCESSING ENGINEER

### Task 4.10: Data Quality Audit
- **Ước lượng:** 2 ngày
- **Checklist:**
  - [ ] Review OCR output: fix pipeline bugs, adjust thresholds
  - [ ] Review ASR output: fix hallucination, adjust params
  - [ ] Review object detection: check accuracy
  - [ ] Re-run pipeline nếu cần fix
  - [ ] Verify: tất cả data consistent, metadata đúng
  - [ ] **(Tier 0 – T0.3) Dense motion sampling:** thêm chế độ sampling dày (uniform N fps) ở shot chuyển động cao trong `pipelines/extract_frames.py`. **Versioned/additive — KHÔNG `--force` overwrite frames/metadata/embeddings/index v001.** Đo thêm số frame/giờ GPU trước khi chạy full; nếu đề BTC chưa rõ thì chỉ chạy trên sample.

---

## 🧪 MOCK COMPETITION (16/6 — QĐ-W4-3)

### Format
- 10 queries KIS-style (tìm 1 frame chính xác)
- 5 phút/query
- Ghi lại: query → các bước search → kết quả → thời gian

### Đánh giá (theo `evaluation_protocol.md` §6 — QĐ-W4-1: mock KHÔNG đo p@k vì KIS 1-frame trần p@10 = 0.1)

| Metric | Target | Actual |
|--------|--------|--------|
| Correct submission rate | ≥ 50% | ⬜ |
| Avg time-to-submit | < 3 phút/query | ⬜ |
| Wrong submit/query | ≤ 1 | ⬜ |
| MRR (tham khảo, trên benchmark 50 GT) | ≥ 0.4 | ⬜ |
| System crashes | 0 | ⬜ |

---

## 🏁 PHASE 1 CHECKLIST TỔNG KẾT

- [ ] Pipeline offline: frame → embed → OCR → ASR → object → index
- [ ] Pipeline online: query → parse → hybrid search → fusion → rerank → UI
- [ ] UI: search → grid → preview → submit → shortcuts
- [ ] Benchmark: hit@10 ≥ 0.5 + MRR ≥ 0.4 trên 50 queries (QĐ-W4-1)
- [ ] Đã đăng ký thi AI Challenge 2026 và đã lưu bằng chứng nội bộ
- [ ] experiment_log.md có dữ liệu 4 tuần
- [ ] Toàn bộ code trên GitHub, nhánh `develop` stable
