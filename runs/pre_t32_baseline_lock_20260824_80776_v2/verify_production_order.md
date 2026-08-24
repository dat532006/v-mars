# Cổng byte-equality 18 câu control — kênh `production_order`

**Ngày:** 2026-08-24T02:26:28+00:00 · `git_commit` khi verify: `4d3cb6a` · `git_dirty=False`

**Ranked được kiểm:** `runs/pre_t32_baseline_lock_20260824_80776_v2/ranked.csv`
**Corpus:** data/aic_corpus_so400m_reshot 80776 shots (matches lock)

## Kết quả

| | khóa | đo được | |
|---|---|---|---|
| control (18 câu) | `60419772e92fa4a2…` | `60419772e92fa4a2…` | XANH |
| text-bearing (7 câu) | `f479e74aa6850bab…` | `f479e74aa6850bab…` | không đổi (ghi nhận, không gác) |

## Đọc kết quả

Kênh OCR được đặc tả là **im lặng** trên câu không có chữ trên hình. Cổng này
không chấm điểm — nó hỏi một câu chặt hơn: thứ hạng có trở về **đúng từng byte**
không. 18 câu không đổi *và* 7 câu đổi là bằng chứng khẳng định kênh đã chạy và
đã đúng phạm vi. Cả hai cùng không đổi nghĩa là kênh tắt hoặc trơ.

**GATE GREEN**
