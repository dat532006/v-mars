# Benchmark replay — ranked.csv

ranked file : runs/arm_sweep/fused_reshot_max_max_mean/ranked.csv
labels      : 7 scored (6 HIGH/MEDIUM)

## Video@k / Moment@k

| k | Video@k | Moment@k |
|---:|---:|---:|
| 1 | 3/7 | 1/7 |
| 5 | 4/7 | 3/7 |
| 20 | 4/7 | 3/7 |
| 50 | 4/7 | 3/7 |
| 100 | 5/7 | 4/7 |

## Temporal error của top-1

- n = 3/7 (chỉ câu mà top-1 rơi đúng video)
- trung vị 0.0s
- P90 chưa in: n=3 quá nhỏ (cần ≥5), max quan sát 521.4s
- <=1s: 2/3
- <=2s: 2/3
- <=5s: 2/3
- <=10s: 2/3
- >10s: 1/3

## Failure class từng câu

| câu | nhãn | video | hạng video | hạng moment | top-1 | lớp lỗi |
|---|---|---|---:|---:|---|---|
| q3 | LOW | L21_V023 | 5 | — | L29_V022/10530 | `NO_EXACT_MAPPED_FRAME` |
| q4 | MEDIUM | L21_V014 | — | — | L22_V021/10871 | `VIDEO_MISS_TOP100+OCR_TEXT_FAILURE` |
| q12 | HIGH | L22_V029 | 1 | 1 | L22_V029/6441 | `OK` |
| q13 | MEDIUM | L29_V021 | 1 | 4 | L29_V021/2824 | `MOMENT_RANKING_FAILURE` |
| q18 | HIGH | L26_V389 | — | — | L26_V486/5992 | `VIDEO_MISS_TOP100+COUNT_ATTRIBUTE_FAILURE` |
| q19 | HIGH | L24_V035 | 76 | 80 | L24_V026/3844 | `VIDEO_RANKING_FAILURE` |
| q24 | HIGH | L29_V001 | 1 | 4 | L29_V001/22339 | `MOMENT_RANKING_FAILURE` |

## Cổng replay

Bỏ qua (`--no-gate`) — đang chấm một lần chạy mới, không phải baseline đợt 1.
