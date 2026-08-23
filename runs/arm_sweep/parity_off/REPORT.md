# Benchmark replay — arm3 parity_off

ranked file : runs/arm_sweep/parity_off/ranked.csv
labels      : 7 scored (6 HIGH/MEDIUM)

## Video@k / Moment@k

| k | Video@k | Moment@k |
|---:|---:|---:|
| 1 | 1/7 | 0/7 |
| 5 | 2/7 | 1/7 |
| 20 | 4/7 | 1/7 |
| 50 | 5/7 | 1/7 |
| 100 | 6/7 | 2/7 |

## Temporal error của top-1

- n = 1/7 (chỉ câu mà top-1 rơi đúng video)
- trung vị 0.0s
- P90 chưa in: n=1 quá nhỏ (cần ≥5), max quan sát 0.0s
- <=1s: 1/1
- <=2s: 1/1
- <=5s: 1/1
- <=10s: 1/1
- >10s: 0/1

## Failure class từng câu

| câu | nhãn | video | hạng video | hạng moment | top-1 | lớp lỗi |
|---|---|---|---:|---:|---|---|
| q3 | LOW | L21_V023 | 8 | — | L28_V006/18786 | `NO_EXACT_MAPPED_FRAME` |
| q4 | MEDIUM | L21_V014 | — | — | L22_V021/19836 | `VIDEO_MISS_TOP100+OCR_TEXT_FAILURE` |
| q12 | HIGH | L22_V029 | 19 | — | L23_V025/11500 | `MOMENT_MISS_TOP100+OCR_TEXT_FAILURE` |
| q13 | MEDIUM | L29_V021 | 1 | 2 | L29_V021/2824 | `MOMENT_RANKING_FAILURE` |
| q18 | HIGH | L26_V389 | 51 | 51 | L26_V193/5760 | `VIDEO_RANKING_FAILURE+COUNT_ATTRIBUTE_FAILURE` |
| q19 | HIGH | L24_V035 | 48 | — | L24_V013/4499 | `MOMENT_MISS_TOP100` |
| q24 | HIGH | L29_V001 | 2 | — | L28_V015/16140 | `MOMENT_MISS_TOP100` |

## Cổng replay

Bỏ qua (`--no-gate`) — đang chấm một lần chạy mới, không phải baseline đợt 1.
