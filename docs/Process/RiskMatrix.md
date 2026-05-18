# ⚠️ RISK MATRIX — V-MARS

> **Source:** Plan P3 §11 + Module-level risks + Competition-specific risks
> **Cập nhật:** Mỗi tuần review và update status

---

## 1. MA TRẬN RỦI RO TỔNG HỢP

### 🔴 Rủi ro CAO (Impact lớn, cần plan ngay)

| # | Rủi ro | Xác suất | Ảnh hưởng | Module | Phương án dự phòng |
|---|--------|:--------:|:---------:|--------|-------------------|
| R1 | **Không đủ GPU** (cần 12GB+ VRAM) | 60% | Rất cao | M02, M04, M06, M11 | Model nhỏ: ViT-B/32 (1.5GB), whisper-medium (2GB), MiniCPM-V 2B (3GB). Colab Pro cho offline batch |
| R2 | **CLIP hiểu tiếng Việt kém** | 80% | Cao | M02, M09 | LLM translate VI→EN trước khi search. Query expansion. Hybrid search bù (OCR + ASR) |
| R3 | **UI lag khi thi live** (>100 results) | 50% | Cao | M12 | react-window virtualization, preload thumbnails, pagination, lazy loading |
| R4 | **Không rõ format nộp bài** (chờ 25/6) | 100% | Cao | M12, M13 | Chuẩn bị multi-format export (CSV, JSON, API). Theo dõi BTC sát |
| R5 | **Tích hợp trễ** giữa các module | 40% | Rất cao | Toàn hệ thống | Docker từ ngày 1, CI/CD, integration test weekly, mock data sẵn |
| R6 | **Không được dùng API ngoài** khi thi | 70% | Cao | M08, M11 | Local models: Qwen2.5 7B (query), MiniCPM-V 2B (rerank). Precompute translations offline |
| R7 | **Data thật quá lớn** (>100k frames) | 50% | Cao | M07, M09 | FAISS IVFPQ, giảm frame rate sampling, chỉ index keyframe. SSD storage |
| R17 | **Scope/batch thi bị cấu hình sai** | 40% | Rất cao | M07, M09, M12 | Bắt buộc scope manifest, UI hiển thị scope hiện tại, validator chặn result ngoài scope |
| R18 | **Overfit public score/leaderboard tạm** | 50% | Cao | M10, M11, M13 | Luôn so với internal validation + manual evidence, log public/private riêng |

### 🟡 Rủi ro TRUNG BÌNH

| # | Rủi ro | Xác suất | Ảnh hưởng | Module | Phương án dự phòng |
|---|--------|:--------:|:---------:|--------|-------------------|
| R8 | OCR tiếng Việt sai nhiều | 40% | TB | M03 | VietOCR fine-tune, fuzzy matching, multiple OCR passes, confidence threshold |
| R9 | ASR chậm (real-time) | 30% | TB | M04 | faster-whisper + batch processing, medium model fallback |
| R10 | Thành viên yếu kỹ thuật | 30% | TB | Toàn team | Pair programming, learning path rõ ràng, weekly review, mentor |
| R11 | VLM rerank quá nặng (>3s) | 50% | TB | M11 | MiniCPM-V 2B thay Qwen2.5-VL 7B. Hoặc skip rerank, dùng RRF fusion |
| R12 | Agent Mode plan sai | 40% | TB | M13 | Fallback: chạy tất cả tools + RRF fusion thay vì LLM planning |
| R13 | Docker build chậm/lỗi trên Windows | 30% | TB | Infra | WSL2 + Docker Desktop. Hoặc dev trực tiếp trên WSL |

### 🟢 Rủi ro THẤP

| # | Rủi ro | Xác suất | Ảnh hưởng | Module | Phương án dự phòng |
|---|--------|:--------:|:---------:|--------|-------------------|
| R14 | FAISS index corrupt | 10% | Cao | M07 | Backup index mỗi lần build. Version naming: `index_v001.faiss` |
| R15 | Git conflict nhiều | 20% | Thấp | Process | Branch per feature, small PRs, daily sync |
| R16 | React build size quá lớn | 10% | Thấp | M12 | Code splitting, lazy import, tree shaking |

---

## 2. FALLBACK MATRIX

### Kịch bản worst-case và cách sống sót

| Kịch bản | Nguy cơ | Cách sống sót | Kết quả dự kiến |
|----------|---------|---------------|-----------------|
| **Không có GPU** | Không chạy được model lớn | CPU FAISS + small models + Colab offline | Vẫn search được, chậm hơn, accuracy giảm ~20% |
| **Không được dùng API** | Mất Gemini Flash/API cloud cho query parse | Qwen2.5 7B local + rule-based fallback | Query parse chậm hơn nhưng vẫn hoạt động |
| **Data >500k frames** | Index chậm, storage đầy | IVFPQ index, chỉ giữ scene-change frames | Giảm recall nhẹ nhưng search vẫn <500ms |
| **BTC giới hạn batch/range** | Search/export nhầm ngoài scope | Dùng `scope_id`, validate video_ids trước submit/export | Không mất điểm vì nộp nhầm batch |
| **Live score chỉ partial** | Tune sai theo public score | Giữ internal benchmark, versioned submissions | Tránh giảm private/final score |
| **UI chưa hoàn chỉnh** | Thi live mà UI lỗi | Streamlit/Gradio backup UI (build trong 2h) | Ugly nhưng functional |
| **VLM fail** | Rerank không hoạt động | Skip rerank, dùng RRF fusion | Precision giảm ~10% nhưng system stable |
| **Team member bỏ cuộc** | Thiếu người | Mỗi module có docs + code skeleton, người khác tiếp quản | Chậm tiến độ nhưng không chết hẳn |

---

## 3. MONITORING CHECKLIST (WEEKLY)

Mỗi tuần Leader review:

| Check | Câu hỏi | Nếu đỏ |
|-------|---------|--------|
| 🟢🔴 GPU | Team có đủ GPU chạy được pipeline không? | → Chuyển sang Colab Pro / nhờ GPU từ lab |
| 🟢🔴 Data | Video mẫu đủ chưa? Data thật khi nào có? | → Thu thập thêm / liên hệ BTC |
| 🟢🔴 Integration | Tất cả modules giao tiếp được chưa? | → Docker integration test ngay |
| 🟢🔴 Benchmark | p@10 có cải thiện so với tuần trước? | → Xem experiment_log, xác định bottleneck |
| 🟢🔴 Timeline | Milestone tuần này đạt chưa? | → Cắt scope, focus P0 tasks |
| 🟢🔴 BTC | Có thông tin mới từ BTC không? | → Đọc website, điều chỉnh pipeline |

---

## 4. RISK TIMELINE

```
         R4 (Format nộp)
          ↓ 25/6 công bố
W1────W2────W3────W4────W5────W6────W7────W8──→ Sơ tuyển
 R1 (GPU)  →  giải quyết trước W3
 R2 (CLIP VN) → hybrid search bù từ W2
 R5 (Tích hợp) → Docker W1, integration test W2+
 R6 (API ngoài) → local models ready W4
 R3 (UI lag) → virtualization W3-W4
 R7 (Data lớn) → xử lý khi nhận data thật W5-W6
```

---

## 5. STATUS LOG

| Ngày | Risk # | Status | Ghi chú |
|------|--------|--------|---------|
| *(cập nhật mỗi tuần)* | | | |
