# Benchmark replay — arm3 parity_max

ranked file : runs/arm_sweep/parity_max/ranked.csv
labels      : 7 scored (6 HIGH/MEDIUM)

## Video@k / Moment@k

| k | Video@k | Moment@k |
|---:|---:|---:|
| 1 | 2/7 | 0/7 |
| 5 | 2/7 | 1/7 |
| 20 | 3/7 | 1/7 |
| 50 | 4/7 | 1/7 |
| 100 | 7/7 | 3/7 |

## Temporal error của top-1

- n = 2/7 (chỉ câu mà top-1 rơi đúng video)
- trung vị 154.4s
- P90 chưa in: n=2 quá nhỏ (cần ≥5), max quan sát 308.8s
- <=1s: 1/2
- <=2s: 1/2
- <=5s: 1/2
- <=10s: 1/2
- >10s: 1/2

## Failure class từng câu

| câu | nhãn | video | hạng video | hạng moment | top-1 | lớp lỗi |
|---|---|---|---:|---:|---|---|
| q3 | LOW | L21_V023 | 8 | — | L28_V006/18786 | `NO_EXACT_MAPPED_FRAME` |
| q4 | MEDIUM | L21_V014 | 85 | 85 | L22_V021/20750 | `VIDEO_RANKING_FAILURE+OCR_TEXT_FAILURE` |
| q12 | HIGH | L22_V029 | 26 | — | L22_V008/7709 | `MOMENT_MISS_TOP100+OCR_TEXT_FAILURE` |
| q13 | MEDIUM | L29_V021 | 1 | 2 | L29_V021/2824 | `MOMENT_RANKING_FAILURE` |
| q18 | HIGH | L26_V389 | 95 | 95 | L27_V009/5940 | `VIDEO_RANKING_FAILURE+COUNT_ATTRIBUTE_FAILURE` |
| q19 | HIGH | L24_V035 | 67 | — | L24_V008/744 | `MOMENT_MISS_TOP100` |
| q24 | HIGH | L29_V001 | 1 | — | L29_V001/17023 | `MOMENT_MISS_TOP100` |

## Cổng replay

Bỏ qua (`--no-gate`) — đang chấm một lần chạy mới, không phải baseline đợt 1.
