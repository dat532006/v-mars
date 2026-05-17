# 🧪 EXPERIMENT LOG — V-MARS

> **Mục đích:** Ghi lại mọi thay đổi ảnh hưởng đến chất lượng retrieval. Đây là **sổ nhật ký thí nghiệm** bắt buộc theo VibeCode Bước 6.
> **Quy tắc:** Không merge code nếu metric giảm mà không có lý do chính đáng.

---

## Cách ghi log

Mỗi entry theo format:

```
### [YYYY-MM-DD] <Mô tả thay đổi>
- **Người:** <tên>
- **Nhánh:** feature/WX-...
- **Module:** M0X
- **Thay đổi:** <mô tả chi tiết>
- **Config:** <model, params, threshold...>
- **Dataset:** <số video, số frame, số queries>
- **Kết quả:**
  | Metric | Trước | Sau | Delta |
  |--------|-------|-----|-------|
  | p@5    |       |     |       |
  | p@10   |       |     |       |
  | recall@20 |    |     |       |
  | MRR    |       |     |       |
  | Avg query time (ms) | | | |
- **Kết luận:** <giữ/revert/cần thêm test>
- **Notes:** <ghi chú thêm>
```

---

## Baseline (trước khi bắt đầu)

> Chưa có baseline. Sẽ thiết lập sau khi MVP1 (W1) hoàn thành với `data/eval/queries.jsonl`.
> Tối thiểu W1 có thể dùng subjective baseline; trước 25/6/2026 phải có 50 query có ground truth theo `docs/Evaluation/evaluation_protocol.md`.

---

## Week 1

*(Ghi log experiment đầu tiên ở đây khi có kết quả benchmark)*

---

## Week 2

---

## Week 3

---

## Week 4

---

## Tổng hợp so sánh

| Ngày | Thay đổi | p@5 | p@10 | recall@20 | MRR | Query time |
|------|---------|-----|------|-----------|-----|------------|
| (chưa có) | Baseline MVP1 | - | - | - | - | - |
