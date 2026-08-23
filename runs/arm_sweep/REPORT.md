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

## File — phần 1 (arm3 đơn lẻ)

| file | nội dung |
|---|---|
| `<tag>/arm3_raw.jsonl` | raw top-100 của arm3, trước fuse — deliverable T2.3 |
| `<tag>/ranked.csv` | cùng danh sách, schema `aic_bench.py` đọc được |
| `<tag>/RUN.json` | corpus_dir, chunking, encoder, argv, thời gian |
| `<tag>/REPORT.md` | bản chấm của riêng cấu hình đó |
| `<tag>/per_query.jsonl` | hạng video/moment, temporal error, failure class từng câu |

`arm1_raw.jsonl` và `arm2_raw.jsonl` lúc viết phần này còn thiếu vì máy không có
`query_en` và không có trọng số NMT cache sẵn. Phần 2 dưới đây đóng đúng lỗ đó.

---

## Phần 2 — fused 3-arm thật, sau khi có `query_en` (đóng T1.1 §5, chốt T1.3 §5)

**Ngày:** 2026-08-23 (tiếp) · **Sinh bởi:** `scripts/aic_arm_raw.py --arms
arm1,arm2,arm3 --chunking-profile <p> [--corpus-so400m ...] --english
data/eval/queries_p1_vi2en_vinai.jsonl` + `scripts/aic_bench.py --no-gate`

`query_en` giờ có thật cho 25/25 câu — dịch bằng `vinai/vinai-translate-vi2en-v2`
(model public trên HF Hub, tự tải, không cần token), sinh qua chính đường
`--translate` mà Làn A đã viết trong `aic_import_btc_package.py`. Không dùng
fake/deterministic translator như self-review Làn A đã làm. File:
`data/eval/queries_p1_vi2en_vinai.jsonl`, 25/25 dòng `query_en` không rỗng.

`aic_arm_raw.py` được thêm cờ `--chunking-profile` (đọc thẳng
`QUERY_CHUNKING_PROFILES` / `arms_for_chunking_profile` mà Làn A thêm ở
`service.py:82-186`) để chạy đúng bốn cấu hình hỗn hợp mà `--chunking` bản cũ
không trộn được (`mean_off_mean` cần arm1=mean, arm2=off, arm3=mean cùng lúc).

### T1.1 — bốn cấu hình, fused, corpus **reshot** (default đang chạy)

| k | V `baseline` | V `all_mean` | V `max_max_mean` | V `mean_off_mean` | M `baseline` | M `all_mean` | M `max_max_mean` | M `mean_off_mean` |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2/7 | **3/7** | **3/7** | 2/7 | 0/7 | 0/7 | **1/7** | 0/7 |
| 5 | 5/7 | 4/7 | 4/7 | 5/7 | 3/7 | 3/7 | 3/7 | 3/7 |
| 20 | 5/7 | 4/7 | 4/7 | 5/7 | 3/7 | 3/7 | 3/7 | 3/7 |
| 50 | 5/7 | 4/7 | 4/7 | 5/7 | 3/7 | 3/7 | 3/7 | 3/7 |
| 100 | 5/7 | 5/7 | 5/7 | 5/7 | 4/7 | 4/7 | 4/7 | 4/7 |

Chỉ hai câu di chuyển trong cả bốn cấu hình — mọi câu khác đứng yên tuyệt đối:

| câu | nhãn | hạng video: `base`→`all_mean`→`max_max_mean`→`mean_off_mean` | hạng moment (cùng thứ tự) |
|---|---|---|---|
| q12 | HIGH | 2 → **1** → **1** → 2 | 5 → 2 → **1 (OK)** → 5 |
| q19 | HIGH | 3 → **77** → **76** → 3 | 80 → 81 → 80 → 80 |

`mean_off_mean` **trùng khớp `baseline` từng chữ số** trên cả 5 mốc × 2 metric —
và trên q12/q19 cũng đứng y nguyên. Chỉ đổi `arm1` từ `off` sang `mean` không
đổi một hạng nào trong 7 câu có nhãn. Toàn bộ hiệu ứng đo được ở đây đến từ
**arm2** (`off`→`mean`/`max`) — chunking arm1 không tạo tín hiệu gì trên tập
nhãn này. Đây là phát hiện chính của bảng trên, không phải "cấu hình X thắng".

`all_mean`/`max_max_mean` cùng đổi arm2, cùng kéo q12 lên hạng 1 (video) —
`max_max_mean` còn đưa q12 tới hạng 1 **moment**, ô `OK` duy nhất trong toàn bộ
phần 2 — nhưng cùng lúc đẩy q19 từ hạng video 3 xuống 76–77, kéo `Video@5/20/50`
từ 5/7 xuống 4/7. Đúng **một câu** gây regression ở cả ba mốc đó, không phải ba
câu khác nhau.

**Chưa qua cổng T1.1 theo đúng chữ của kế hoạch.** Cổng đòi thắng
*"trên `Video@1/5/20` **và** `Moment@1/5/20`"* — `all_mean` và `max_max_mean`
thắng ở k=1, **thua** ở k=5 và k=20 (chính là quy định "không regression >1 câu"
đang chạm giới hạn: q19 là câu duy nhất, nhưng nó thua ở hai mốc k liền). Không
đề nghị đổi `DEFAULT_ARMS`.

`max_max_mean` là hướng đáng theo dõi tiếp — ô `OK` moment duy nhất — nhưng n=7
đổi 1 câu là 14%, không đủ để phân biệt tín hiệu với nhiễu khi đang đổi dấu ở
một câu khác cùng lúc. Cần bộ nhãn lớn hơn (>7) trước khi quyết, không phải
chạy thêm cấu hình.

### T1.3 — chốt corpus parity, giờ có arm2 (mảnh còn thiếu của Phần 1)

| k | V reshot | V parity | M reshot | M parity |
|---:|---:|---:|---:|---:|
| 1 | 2/7 | 2/7 | 0/7 | 0/7 |
| 5 | 5/7 | **4/7** | 3/7 | **2/7** |
| 20 | 5/7 | 5/7 | 3/7 | 3/7 |
| 50 | 5/7 | 5/7 | 3/7 | 3/7 |
| 100 | 5/7 | 5/7 | 4/7 | 4/7 |

Cả hai chỗ regress đều xảy ra ở đúng k=5, đúng như Phần 1 đã thấy trên arm3
đơn lẻ, giờ lặp lại trên fused 3-arm:

- **q3**: hạng video 5 → **8** (rớt khỏi `Video@5`). q3 vốn đã `LOW`/
  `NO_EXACT_MAPPED_FRAME` — nhưng `Video@k` chỉ hỏi đúng video, không hỏi đúng
  frame, nên cú tụt này vẫn tính.
- **q13**: hạng moment 4 → **6** (rớt khỏi `Moment@5`).
- q12, q19, q24: không đổi giữa hai corpus khi đã fused cả 3 arm.

**Câu hỏi Phần 1 để ngỏ — "nếu arm2 lật ngược dấu, kết luận đổi" — đã có câu
trả lời: không lật.** Cả ba chế độ đo (arm3 đơn lẻ ở Phần 1, và giờ fused 3-arm)
đều cùng một hướng: 0 câu tốt lên, ≥2 câu tệ đi. Giữ nguyên đề nghị của Phần 1:
**chưa promote `DEFAULT_SO400M_CORPUS_DIR` sang parity**, giờ dựa trên bằng
chứng đủ cả ba arm chứ không chỉ arm3.

## File — phần 2 (fused 3-arm)

| thư mục | corpus | chunking profile |
|---|---|---|
| `fused_reshot_baseline/` | reshot (default) | baseline |
| `fused_reshot_all_mean/` | reshot | all_mean |
| `fused_reshot_max_max_mean/` | reshot | max_max_mean |
| `fused_reshot_mean_off_mean/` | reshot | mean_off_mean |
| `fused_parity_baseline/` | parity (T1.3) | baseline |

Mỗi thư mục có đủ `arm1_raw.jsonl` + `arm2_raw.jsonl` + `arm3_raw.jsonl` +
`ranked.csv` (fused) + `RUN.json` (kèm `chunking_profile`, `git_commit`) +
`REPORT.md` + `per_query.jsonl` — **T2.3 hết thiếu**, cả ba arm đều có raw top-N.
