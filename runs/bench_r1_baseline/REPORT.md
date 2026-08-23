# Benchmark replay — baseline dot 1 (export 21/8 15:22)

ranked file : C:/Users/asus/Downloads/ui_export_20260821-152259_ws_6-0db71d-20260822T063239Z-1-001/ui_export_20260821-152259_ws_6-0db71d/reviewed_ranked.csv
labels      : 7 scored (6 HIGH/MEDIUM)

## Video@k / Moment@k

| k | Video@k | Moment@k |
|---:|---:|---:|
| 1 | 2/7 | 0/7 |
| 5 | 4/7 | 1/7 |
| 20 | 5/7 | 3/7 |
| 50 | 5/7 | 3/7 |
| 100 | 7/7 | 4/7 |

## Temporal error của top-1

- n = 2/7 (chỉ câu mà top-1 rơi đúng video)
- trung vị 260.9s
- P90 chưa in: n=2 quá nhỏ (cần ≥5), max quan sát 521.4s
- <=1s: 1/2
- <=2s: 1/2
- <=5s: 1/2
- <=10s: 1/2
- >10s: 1/2

## Failure class từng câu

| câu | nhãn | video | hạng video | hạng moment | top-1 | lớp lỗi |
|---|---|---|---:|---:|---|---|
| q3 | LOW | L21_V023 | 1 | — | L21_V023/25995 | `NO_EXACT_MAPPED_FRAME` |
| q4 | MEDIUM | L21_V014 | 66 | 66 | L22_V021/19836 | `VIDEO_RANKING_FAILURE+OCR_TEXT_FAILURE` |
| q12 | HIGH | L22_V029 | 4 | 9 | L22_V022/4173 | `VIDEO_RANKING_FAILURE+OCR_TEXT_FAILURE` |
| q13 | MEDIUM | L29_V021 | 2 | 8 | L28_V013/27539 | `VIDEO_RANKING_FAILURE` |
| q18 | HIGH | L26_V389 | 80 | — | L26_V269/6625 | `MOMENT_MISS_TOP100+COUNT_ATTRIBUTE_FAILURE` |
| q19 | HIGH | L24_V035 | 15 | — | L24_V026/3844 | `MOMENT_MISS_TOP100` |
| q24 | HIGH | L29_V001 | 1 | 2 | L29_V001/22339 | `MOMENT_RANKING_FAILURE` |

## Cổng replay

**GATE GREEN** — q12 frame đáp án ở hạng 97, q19 video ở 15/42/50/89/100.

Hạng 97 ở đây và `hạng moment 9` trong bảng trên **không mâu thuẫn**: 97 là hạng của đúng frame 6261, còn 9 là hạng của dòng *đầu tiên* rơi vào cửa sổ kf53–55 mà nhãn silver chấp nhận. Cổng replay cố tình soi frame đơn lẻ vì đó là con số đợt 1 đã đo được độc lập.
