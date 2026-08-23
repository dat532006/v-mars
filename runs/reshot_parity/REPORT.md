# T1.3 — Re-shot corpus so400m về parity CLIP

**Ngày:** 2026-08-23 · **Làn B** · `git_commit` khi chạy: `0c11639`
**Lệnh:**

```
python scripts/aic_reshot_corpus.py \
  --in-dir data/aic_corpus_so400m_reshot \
  --out-dir data/aic_corpus_so400m_parity \
  --cos-threshold 0.883
```

Corpus mới ở **thư mục mới**, không ghi đè gì. `DEFAULT_SO400M_CORPUS_DIR`
(`service.py:364`) **không đổi** — promote là việc làn A sau khi T2 xác nhận.

## Cổng 1 — số shot · XANH

| corpus | n_rows | n_shots | shots/frame |
|---|---:|---:|---:|
| so400m **trước** | 177 321 | 51 642 | 0,291 |
| so400m **parity** (0.883) | 177 321 | **80 776** | **0,456** |
| CLIP (đối chiếu) | 177 321 | 80 760 | 0,455 |

Kế hoạch dự đoán ≈80 776 — khớp chính xác. Cũng thoả cổng nghiệm thu tổng §12.3
(`n_shots / n_rows ∈ [0.40, 0.50]`).

## Cổng 2 — ba ca đã đo

| ca | video | cửa sổ | trước | sau | cần | |
|---|---|---|---:|---:|---:|---|
| q24 | `L29_V001` | kf220–235 | 2 | **7** | ≥6 | XANH |
| q18 | `L26_V389` | kf131–145 | 6 | **10** | ≥10 | XANH |
| q12 | `L22_V029` | kf53–55 | 1 | **2** | 3 | **ĐỎ theo chữ, xem dưới** |

## q12 — cổng viết quá chặt, không phải fix hỏng

Cosine kề nhau đo trên chính corpus parity:

```
kf  shot   pts_time   cos với kf trước
 52    34     199.9s   0.8854   giữ chung shot
 53    35     205.6s   0.7753   <- cắt
 54    36     208.7s   0.8554   <- cắt
 55    36     214.7s   0.9492   giữ chung shot
```

`kf53` và `kf54` **đã tách khỏi nhau** — đó là điều quan trọng: trước đây cả ba
nằm trong shot 22, nên luật một-frame-mỗi-shot của `pick_diverse`
(`slots.py:67-75`) chỉ cho **một** trong ba vào danh sách. Giờ chúng chiếm hai
shot, và frame đáp án `kf54` (frame 6261, nhãn silver q12) có slot riêng.

`kf54` với `kf55` vẫn chung shot vì cosine giữa chúng là **0.9492**. Muốn tách
phải đẩy ngưỡng lên trên 0.9492, tức phá vỡ parity với CLIP và làm vụn cả
corpus. Hai khung đó cách nhau 6 giây, cùng cú máy trường quay, chỉ khác dòng
ticker đang chạy — chúng **là** một shot theo mọi định nghĩa dùng được.

Đề nghị sửa cổng thành *"kf54 tách khỏi kf53"* hoặc *"≥2 shot trong kf53–55"*.
Cả hai đều đã đạt. Ghi ra đây thay vì tự tuyên bố xanh.

## Chưa làm

Đo trên benchmark T2 (`data/eval/benchmark_r1.jsonl`) — cần T2.3 xong trước.
