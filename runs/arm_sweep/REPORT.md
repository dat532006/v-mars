# arm3 sweep — chunking × corpus, đo trên benchmark 24 câu

**Ngày:** 2026-08-23 · **Làn B** · `git_commit` khi chạy: `efcbf79`
**Sinh bởi:** `scripts/aic_arm_raw.py` (raw top-100 mỗi arm) + `scripts/aic_bench.py --no-gate`

```
for corpus in reshot parity; do for ch in mean off max; do
  py scripts/aic_arm_raw.py --arms arm3 --chunking $ch \
     [--corpus-so400m data/aic_corpus_so400m_parity] --out runs/arm_sweep/${corpus}_${ch}
  py scripts/aic_bench.py --ranked runs/arm_sweep/${corpus}_${ch}/ranked.csv --no-gate \
     --out runs/arm_sweep/${corpus}_${ch}
done; done
```

## Đọc con số này ở đúng phạm vi

**Chỉ arm3.** `arm1` (CLIP) và `arm2` (so400m) đều là `query_source="en"`, mà máy
này **không có bản dịch tiếng Anh** của gói đề p1 và **không có trọng số NMT**
trong cache HF. `aic_arm_raw.py` chặn cứng chứ không để service dịch ra chuỗi
rỗng rồi trả về một danh sách trông hợp lý dựng từ hư không:

```
ERROR: ['arm1'] read query_source='en', and 25/25 questions have no English text.
```

Dịch `query_en` cho gói p1 là **T6.1, làn A, lịch 23/8**. Có file đó thì hai lệnh
trong `RUN.json` chạy lại nguyên văn, thêm `--english`.

**n = 7 nhãn silver** (6 HIGH/MEDIUM). Một câu đổi hạng là 14% của mẫu. Bảng dưới
đọc theo **hướng và tính nhất quán**, không đọc theo độ lớn.

## Kết quả 1 — chunking: `mean` thắng rõ trên arm3

| k | Video@k `off` | `max` | **`mean`** | Moment@k `off` | `max` | **`mean`** |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1/7 | 2/7 | **2/7** | 0/7 | 0/7 | **1/7** |
| 5 | 2/7 | 2/7 | **3/7** | 1/7 | 1/7 | **2/7** |
| 20 | 4/7 | 3/7 | **4/7** | 1/7 | 1/7 | **3/7** |
| 50 | 6/7 | 5/7 | **5/7** | 2/7 | 1/7 | **4/7** |
| 100 | 6/7 | 7/7 | **6/7** | 2/7 | 3/7 | **5/7** |

Moment@k là cột đáng đọc: `mean` hơn `off` ở **cả 5 mốc**, và hơn `max` ở 4/5.
Từng câu (hạng video / hạng moment):

| câu | `off` | `max` | **`mean`** | |
|---|---:|---:|---:|---|
| q12 | 16 / — | 24 / — | **3 / 14** | mean kéo video 16→3 và đưa frame đáp án vào top-100 lần đầu |
| q24 | 2 / — | 1 / — | **1 / 1** | ô `OK` **duy nhất** trong cả 6 cấu hình |
| q19 | 35 / — | 49 / — | **25 / 43** | |
| q13 | 1 / 2 | 1 / 2 | 1 / 2 | không đổi |
| q3 | 7 / — | 7 / — | 7 / — | `NO_EXACT_MAPPED_FRAME`, không cấu hình nào chạm tới |
| q4 | — / — | 72 / 72 | 85 / 85 | **mean tệ hơn max** |
| q18 | 48 / 48 | 86 / 86 | **— / —** | **mean làm rớt hẳn khỏi top-100** |

Rủi ro kế hoạch nêu — *"chunking `mean` trên query 2 cảnh cho vector lơ lửng giữa
hai cảnh, nên phải đo cả `max`"* — **có thật, và q18 là ca đó**: 48 → ngoài
top-100. Nhưng `max` không phải là thuốc chữa, nó chỉ tệ đều hơn (q18 48→86,
q12 16→24, q19 35→49). Bốn câu được `mean` cứu đắt giá hơn một câu nó làm hỏng.

### Điều này **chưa** đủ để mở cổng T1.1

Cổng T1.1 hỏi về `arm1`+`arm2` trong cấu hình **fuse 3 arm**, và yêu cầu *"không
regression >1 câu ở bất kỳ metric nào"*. Ở đây arm3 chạy **một mình**, và `mean`
regress **2 câu** (q18 rớt khỏi top-100, q4 72→85). Kết luận đúng phạm vi:

> Trên arm3 đơn lẻ, `mean` là lựa chọn tốt hơn `off` và `max` — nó đã là mặc định
> của arm3, nên đây là bằng chứng **giữ nguyên**, không phải bằng chứng đổi gì.
> Bốn cấu hình `off/off/mean`, `mean/mean/mean`, `max/max/mean`, `mean/off/mean`
> vẫn **chưa đo được**: hai cái giữa cần `query_en`, hai cái ngoài còn cần cả
> ArmSpec biến thể của làn A (`chunking_override` của service áp **đồng loạt**
> mọi arm, không trộn được `mean/off/mean`).

## Kết quả 2 — corpus parity: **0 cải thiện / 21 phép so sánh**

So `data/aic_corpus_so400m_reshot` với `data/aic_corpus_so400m_parity` (T1.3,
51 642 → 80 776 shot), giữ nguyên chunking:

| câu | off → | max → | mean → |
|---|---|---|---|
| q3 | 7 → **8** | 7 → **8** | 7 → **8** |
| q4 | — → — | 72 → **85** | 85 → **94** |
| q12 | 16 → **19** | 24 → **26** | 3 → 3 · moment 14 → **19** |
| q13 | 1 → 1 | 1 → 1 | 1 → 1 |
| q18 | 48 → **51** | 86 → **95** | — → — |
| q19 | 35 → **48** | 49 → **67** | 25 → **29** · moment 43 → **56** |
| q24 | 2 → 2 | 1 → 1 | 1 → 1 · moment 1 → 1 |

**13 tệ hơn · 8 bằng · 0 tốt hơn.** Nếu đây là nhiễu trên n=7 thì phải thấy
khoảng một nửa số ô tốt lên. Không có ô nào. Ba chế độ chunking độc lập cùng chỉ
một hướng.

### Vì sao — cơ chế T1.3 dự đoán **đã xảy ra**, nhưng nó cắt cả hai đường

q12, đúng ca T1.3 lấy làm lý do:

```
reshot : top-100 chứa 2 slot của L22_V029 ở hạng [3, 14] · 58 video khác nhau
parity : top-100 chứa 3 slot của L22_V029 ở hạng [3, 19, 31] · 51 video khác nhau
```

Video đúng **được thêm một slot** — đúng như dự đoán, `pick_diverse`
(`slots.py:67-75`) cho một frame mỗi shot, shot vụn hơn thì lọt được nhiều hơn.
Nhưng luật đó áp cho **mọi** video: số video khác nhau trong top-100 rơi 58 → 51,
tức các video **sai** cũng dày slot lên, và frame đáp án 6261 bị đẩy 14 → 19.

Lợi ích cục bộ có thật. Nó nhỏ hơn cái giá toàn cục.

### Đề nghị cho làn A

**Chưa promote `DEFAULT_SO400M_CORPUS_DIR` sang parity.** Bằng chứng hiện có là
một arm trên 7 nhãn, chưa phải phán quyết — nhưng nó **ngược hướng** giả định của
kế hoạch, nên promote lúc này là promote theo niềm tin, không theo số đo.

Việc còn thiếu để chốt: chạy lại đúng hai lệnh trên với `--arms arm1,arm2,arm3
--english <T6.1>`. Corpus parity ăn thua nhiều nhất ở **arm2** (EN → so400m),
đúng arm máy này không chạy được. Nếu arm2 lật ngược dấu, kết luận đổi.

Cổng nghiệm thu §12.3 (`n_shots/n_rows ∈ [0.40, 0.50]`) vẫn nên giữ — corpus
parity **đạt** cổng đó (0,456). Bài học là cổng đó đo hình dạng corpus, không đo
chất lượng truy hồi, và hai thứ đó không thay cho nhau được.

## File

| file | nội dung |
|---|---|
| `<tag>/arm3_raw.jsonl` | raw top-100 của arm3, trước fuse — deliverable T2.3 |
| `<tag>/ranked.csv` | cùng danh sách, schema `aic_bench.py` đọc được |
| `<tag>/RUN.json` | corpus_dir, chunking, encoder, argv, thời gian |
| `<tag>/REPORT.md` | bản chấm của riêng cấu hình đó |
| `<tag>/per_query.jsonl` | hạng video/moment, temporal error, failure class từng câu |

`arm1_raw.jsonl` và `arm2_raw.jsonl` — hai file T2.3 còn thiếu — **chưa sinh
được**, lý do ở mục đầu. Không tạo file rỗng để bảng trông đủ.
