# Benchmark replay — arm3 parity_mean

ranked file : runs/arm_sweep/parity_mean/ranked.csv
labels      : 7 scored (6 HIGH/MEDIUM)

## Video@k / Moment@k

| k | Video@k | Moment@k |
|---:|---:|---:|
| 1 | 2/7 | 1/7 |
| 5 | 3/7 | 2/7 |
| 20 | 4/7 | 3/7 |
| 50 | 5/7 | 3/7 |
| 100 | 6/7 | 5/7 |

## Temporal error của top-1

- n = 2/7 (chỉ câu mà top-1 rơi đúng video)
- trung vị 0.0s
- P90 chưa in: n=2 quá nhỏ (cần ≥5), max quan sát 0.0s
- <=1s: 2/2
- <=2s: 2/2
- <=5s: 2/2
- <=10s: 2/2
- >10s: 0/2

## Failure class từng câu

| câu | nhãn | video | hạng video | hạng moment | top-1 | lớp lỗi |
|---|---|---|---:|---:|---|---|
| q3 | LOW | L21_V023 | 8 | — | L28_V006/18786 | `NO_EXACT_MAPPED_FRAME` |
| q4 | MEDIUM | L21_V014 | 94 | 94 | L22_V021/20750 | `VIDEO_RANKING_FAILURE+OCR_TEXT_FAILURE` |
| q12 | HIGH | L22_V029 | 3 | 19 | L22_V015/3945 | `VIDEO_RANKING_FAILURE+OCR_TEXT_FAILURE` |
| q13 | MEDIUM | L29_V021 | 1 | 2 | L29_V021/2824 | `MOMENT_RANKING_FAILURE` |
| q18 | HIGH | L26_V389 | — | — | L27_V006/1114 | `VIDEO_MISS_TOP100+COUNT_ATTRIBUTE_FAILURE` |
| q19 | HIGH | L24_V035 | 29 | 56 | L24_V036/3648 | `VIDEO_RANKING_FAILURE` |
| q24 | HIGH | L29_V001 | 1 | 1 | L29_V001/9303 | `OK` |

## Cổng replay

Bỏ qua (`--no-gate`) — đang chấm một lần chạy mới, không phải baseline đợt 1.
