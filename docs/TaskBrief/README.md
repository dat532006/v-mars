# 📋 TASK BRIEF — HƯỚNG DẪN SỬ DỤNG

> **⛔ NGUYÊN TẮC THÉP: NO BRIEF - NO CODE.**
> Không có Task Brief được duyệt → không được gõ code. Code không brief → Revert.

---

## 🧭 Cấu trúc thư mục

```
TaskBrief/
├── Leader/                     ← System Architect / Team Lead
│   ├── phase1/                 ← Tuần 1-4: Foundation
│   │   ├── w1.md
│   │   ├── w2.md
│   │   ├── w3.md
│   │   └── w4.md
│   ├── phase2/                 ← Tuần 5-8: Enhance & Adapt
│   └── phase3/                 ← Tuần 9-18: Competition
│
├── RetrievalEngineer/          ← AI Retrieval Engineer
│   ├── phase1/
│   ├── phase2/
│   └── phase3/
│
├── MultimediaEngineer/         ← Multimedia Processing Engineer
│   ├── phase1/
│   ├── phase2/
│   └── phase3/
│
├── UIEngineer/                 ← Full-stack / UI Engineer
│   ├── phase1/
│   ├── phase2/
│   └── phase3/
│
└── LLMEngineer/                ← LLM/Agent Engineer (nếu team 5 người)
    ├── phase1/
    ├── phase2/
    └── phase3/
```

---

## 📝 Cách tạo Task Brief mỗi tuần

Mỗi đầu tuần, Leader tạo file `w<số>.md` trong thư mục tương ứng cho từng người.

### Template Task Brief:

```markdown
# 📋 TASK BRIEF — [Tên Role] — Tuần [X]

> **Phase:** [1/2/3]
> **Tuần:** W[X] ([ngày bắt đầu] → [ngày kết thúc])
> **Người thực hiện:** [Tên]
> **Review Buddy:** [Tên người review]

---

## 🎯 MỤC TIÊU TUẦN NÀY
- [ ] Mục tiêu 1
- [ ] Mục tiêu 2

## 📦 TASK CHI TIẾT

### Task 1: [Tên task]
- **Module:** M0X — [Tên module]
- **Context:** [Mô tả bối cảnh]
- **Logic Key:**
  1. Bước 1
  2. Bước 2
- **Input:** [Dữ liệu đầu vào]
- **Output:** [Kết quả mong đợi]
- **Dependencies:** [Cần gì từ ai?]
- **Ước lượng:** [X ngày]

### Task 2: [Tên task]
...

## 🚧 DEPENDENCIES (CHỜ TỪ AI?)
- [ ] [Tên người] hoàn thành [task gì] → mình mới làm được [task gì]

## ⚠️ RỦI RO
- Rủi ro 1: [mô tả] → Cách xử lý: [...]

## ✅ DEFINITION OF DONE
- [ ] Code đã push lên nhánh đúng
- [ ] Pipeline/API chạy được trên data mẫu
- [ ] Benchmark được ghi log
- [ ] Review buddy đã approve
```

---

## 🔄 Quy trình hàng tuần

| Thời điểm | Hành động |
|-----------|----------|
| **Thứ 2 sáng** | Leader tạo Task Brief cho mọi người |
| **Hàng ngày 17:30** | Mỗi người báo cáo tiến độ + blocker |
| **Thứ 6 chiều** | Review kết quả tuần, chuẩn bị tuần sau |
| **Cuối tuần** | Merge PR vào develop, mock test (từ W4+) |

---

## 🗺️ Mapping Role ↔ Module

| Role | Modules chính | Ghi chú |
|------|--------------|---------|
| Leader | M07 (Indexing), Integration | Setup, review, tích hợp |
| RetrievalEngineer | M02, M09, M10, M11 | Embedding, search, fusion, rerank |
| MultimediaEngineer | M01, M03, M04, M05, M06 | Frame, OCR, ASR, Object, Caption |
| UIEngineer | M12 + query batch UI | Search UI, preview, scope, submit/export |
| LLMEngineer | M08, M11, M13 | Query parse, Q&A/temporal types, VLM rerank, agent |

Support contracts không có mã module riêng nhưng phải được nhắc trong task brief khi liên quan:

- `docs/Architecture/api_contract.md`
- `docs/Data/data_pipeline.md`
- `docs/Data/query_batch_workflow.md`
- `docs/Competition/submission_strategy.md`
- `docs/Evaluation/evaluation_protocol.md`
