# 📜 QUY TRÌNH VẬN HÀNH V-MARS AGILE-AI (WORKFLOW V1.0)

**🚀 STATUS:** Chúng ta đang trong chiến dịch **"18 Tuần Thi Đấu"** — từ setup hệ thống đến thi chung kết AI Challenge 2026. Mỗi tuần đều quan trọng.

**⛔ NGUYÊN TẮC THÉP: NO BRIEF - NO CODE.** Không có task brief → không code. Code không có brief → Revert.

---

## 🟢 GIAI ĐOẠN 1: SPRINT PLANNING (CHIẾN LƯỢC TUẦN)

* **Weekly Sync:** Đối soát `RoadMap/MasterRoadMap.md` để xác định module mục tiêu tuần.
* **Phân rã Task:** Chia module → micro-tasks (không quá 2 ngày/task).
* **Dependency Check:** Module nào cần data từ module khác? (VD: Hybrid search cần embeddings + OCR + ASR).

---

## 🟡 GIAI ĐOẠN 2: TASK BRIEF & DAILY SYNC

* Cập nhật công việc hàng ngày:
    * **Context:** Module nào đang làm?
    * **Logic Key:** Các bước xử lý chính.
    * **Dependencies:** Cần output gì từ ai?
* **Daily Report:** Báo cáo tiến độ + blocker vào group chat.

---

## 🔵 GIAI ĐOẠN 3: AI EXECUTION — VIBECODE 0-6

Phần này phải khớp với `docs/VibeCode.md`. `Review & Approve` là cổng kiểm duyệt giữa Bước 2 và Bước 3, không phải một protocol riêng.

### Bước 0: Nạp Ngữ Cảnh
AI đọc theo thứ tự:
1. `docs/VibeCode.md`
2. `docs/Guideline.md`
3. `docs/Modules/ModuleOverview.md`
4. `docs/Conventions/Rule.md`
5. `docs/Conventions/CodingStandard.md`

### Bước 1: Lập Plan Micro-Tasks
Phân rã task thành nhóm nhỏ, liệt kê file `[NEW]` / `[MODIFY]`, đánh giá rủi ro.

### Bước 2: Tạo Contract
Trước mỗi nhóm micro-task, tạo contract gồm: Checklist + Risk + Code sketch. **Chờ Approve.**

### Bước 2b: Review & Approve
Developer kiểm tra logic, naming, dependencies. Approve hoặc yêu cầu sửa.

### Bước 3: Sinh Code Theo Luật 200 Dòng
Tuân thủ Luật 200 dòng. Code khớp contract.

### Bước 4: Strict Ecosystem
Không import lậu, bảo toàn data precompute, giữ nguyên schema nếu chưa có contract được approve.

### Bước 5: Push GitHub
Lint → đúng nhánh → commit convention → push ngay.

### Bước 6: Benchmark & Log
Nếu thay đổi ảnh hưởng retrieval/search/rerank/submit, chạy benchmark và ghi `docs/Evaluation/experiment_log.md`.

Sau khi push và log xong, quay lại Bước 2 cho nhóm micro-task tiếp theo cho tới khi xong toàn bộ.

```
┌─────────────────────────────────────────────────┐
│  Bước 0: Nạp Ngữ Cảnh                          │
│  Bước 1: Lập Plan Micro-Tasks                   │
│  ┌────────────────────────────────────────────┐ │
│  │  Bước 2: Tạo Contract    ←──── Lặp lại    │ │
│  │  Bước 2b: Review & Approve                 │ │
│  │  Bước 3: Sinh Code                         │ │
│  │  Bước 4: Strict Ecosystem                  │ │
│  │  Bước 5: Push GitHub                       │ │
│  │  Bước 6: Benchmark & Log nếu cần           │ │
│  └────────────────────────────────────────────┘ │
│  Hoàn tất → Tạo PR vào develop                 │
└─────────────────────────────────────────────────┘
```

---

## 🔴 GIAI ĐOẠN 4: QUALITY GATE

1. **Test Pipeline:** Mỗi pipeline script phải chạy được trên ≥10 video mẫu.
2. **Benchmark:** Đo precision@10, recall@20 trên `data/eval/queries.jsonl`.
3. **Integration Test:** Toàn bộ pipeline offline → online → UI phải chạy end-to-end.
4. **Mock Competition:** Mô phỏng thi live mỗi tuần (từ tuần 4 trở đi), gồm query batch, scope filter, submission validate/export.

---

## 🎯 DEFINITION OF DONE

Một task chỉ "Done" khi thỏa mãn **TẤT CẢ**:
* [x] Code đã merge, không conflict.
* [x] Lint pass, không lỗi đỏ.
* [x] Pipeline script chạy được trên data mẫu.
* [x] API endpoint trả đúng format.
* [x] UI hiển thị đúng kết quả.
* [x] Benchmark được ghi vào experiment log.
* [x] Nếu task liên quan search/submit, đã kiểm tra `scope_id` và validator submission.
