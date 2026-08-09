# AIC 2026 vòng sơ tuyển — rules digest (tra cứu nhanh)

> Nguồn: *Thông tin vòng Sơ tuyển AIC2026* (PDF BTC, 6 trang) + sheet dữ liệu batch 1.
> Mục đích: bản tra cứu kỹ thuật, đối chiếu trực tiếp với code trong
> [backend/aic/](../../backend/aic/). Phần chiến lược/quyết định nằm ở
> [tap_huan_buoi1-3_tong_hop_va_chien_luoc.md](tap_huan_buoi1-3_tong_hop_va_chien_luoc.md);
> số đo corpus thật nằm ở [corpus_batch1_report.md](corpus_batch1_report.md)
> (tự sinh, không hand-edit).
>
> Mọi công thức dưới đây đã được kiểm chứng bằng test:
> [tests/test_aic_scoring.py](../../tests/test_aic_scoring.py) — 8 assertion lấy thẳng
> từ các ví dụ trong PDF.

---

## 1. Ba dạng truy vấn

| Dạng | Đầu vào | Định dạng đáp án | Điều kiện R-Score = 1 |
|---|---|---|---|
| **Textual KIS** | Mô tả ngôn ngữ tự nhiên, đầy đủ | `<video_id>, <frame_id>` | video đúng **và** `frame_id ∈ [s, e]` |
| **Q&A** | Mô tả sự kiện + câu hỏi | `<video_id>, <frame_id>, <answer>` | video đúng **và** `frame_id ∈ [s, e]` **và** answer khớp ngữ nghĩa |
| **TRAKE** | Chuỗi N sự kiện có cấu trúc | `<video_id>, <frame_id₁>, …, <frame_idₙ>` | sai video → 0 ngay; đúng video → tỉ lệ N sự kiện khớp |

Không có AVS năm nay (chỉ 3 dạng trên).

Ghi chú:
- Q&A: answer chấp nhận **tiếng Việt hoặc tiếng Anh**.
- TRAKE: "semantic keyframe" (khoảnh khắc ý nghĩa) ≠ "I-Frame" (khung hình nén kỹ thuật).
  Dải `[sⱼ, eⱼ]` mỗi sự kiện **thường dưới 10 frame**.
- Mọi dải `[s, e]` là **đóng cả hai đầu** (inclusive) — `500` và `510` đều hợp lệ trong `[500,510]`.

Code: `backend/aic/scoring.py` — `KISAnswer/QAAnswer/TrakeAnswer` +
`KISGroundTruth/QAGroundTruth/TrakeGroundTruth` + `rscore_kis/rscore_qa/rscore_trake`.

---

## 2. Công thức chấm điểm

```text
R@k         = max{ R-Score(r_1), …, R-Score(r_k) }     k ∈ {1, 5, 20, 50, 100}
Final Score = (1/5) · Σ R@k
```

Mỗi truy vấn được nộp **tối đa 100 câu trả lời** xếp hạng. **Không có penalty nộp
sai** ở vòng sơ tuyển (khác với chung kết interactive, nơi buổi tập huấn mô tả có
phạt nộp sai — không áp dụng ở đây).

### Bảng bậc thang (điểm theo hạng của đáp án đúng đầu tiên)

| Hạng đáp án đúng đầu tiên | 1 | 2–5 | 6–20 | 21–50 | 51–100 | >100 / không nộp |
|---|---|---|---|---|---|---|
| Final Score | 1.00 | 0.80 | 0.60 | 0.40 | 0.20 | 0.00 |

→ Hệ quả: luôn lấp đủ 100 slot (không nộp = mất điểm chắc chắn); rank chỉ có ý
nghĩa tại 5 mốc; đa dạng hoá trong mỗi tier quan trọng hơn thứ hạng nội tier.
Phân tích đầy đủ + hệ quả chiến thuật: chiến lược doc §2.

### Ví dụ đã kiểm chứng (PDF, mục 2.2)

100 câu trả lời; r₁=0.5 (hạng 1); r₃=0.8 (cao nhất, hạng 3); r₁₅=0.6 (hạng 15).

```
Top1=0.5, Top5=Top20=Top50=Top100=0.8
Final Score = (0.5+0.8+0.8+0.8+0.8)/5 = 0.74
```

Test: `tests/test_aic_scoring.py::FinalScoreAggregation::test_pdf_worked_example`.

Code: `backend/aic/scoring.py` — `r_at_k`, `final_score`, `score_query`, `mean_final_score`.

---

## 3. Dữ liệu vòng sơ tuyển — Batch 1

Dữ liệu batch 1 **chính là dữ liệu AIC 2025 batch 1** (tên file `aic25-b1`, video
`L21_V001`…`L30_Vxxx`). Batch 2 sẽ được công bố thêm.

> **Dữ liệu thi chính thức là Video.** Keyframes/Objects/CLIP features/Metadata
> chỉ là hỗ trợ — **được phép tự trích lại** nếu thấy chất lượng kém.

| Thành phần | Định dạng | Vai trò | Kích thước đo được |
|---|---|---|---|
| Videos | `.mp4`, FPS khác nhau theo video | Dữ liệu thi chính thức | 77.3 GB (Tier 3) |
| Keyframes | ảnh `.jpg`, tên tăng dần trong thư mục theo video | Trích sẵn để không phải decode video | 28.7 GB (Tier 2) |
| `map-keyframes/<video>.csv` | `n, pts_time, fps, frame_idx` | **Cầu nối bắt buộc**: `frame_idx` = `frame_id` chính thức | 3.6 MB (Tier 0) |
| Objects | JSON, Faster R-CNN pretrained OpenImages V4 | Hỗ trợ lọc/boost | 610 MB (Tier 1) |
| CLIP features | `.npy` per video, `clip-ViT-B-32`, 1 vector/keyframe, thứ tự khớp keyframe | Bỏ qua bước encode ảnh — chạy trên CPU | 173 MB (Tier 0) |
| Metadata (`media-info`) | JSON theo tên video, từ YouTube | Vũ khí ngữ nghĩa: title/description/keywords/date | 1.9 MB (Tier 0) |

Một số video **không có** file metadata tương ứng — code phải chịu được thiếu
(`backend/aic/media_info.py` trả `None` thay vì raise).

### 3.1. `map-keyframes` — cầu nối `frame_id` (D-01)

```
n, pts_time, fps, frame_idx
1, 0.0,      30.0, 0
2, 3.0,      30.0, 90
```

- `n`: **1-indexed** — thứ tự keyframe trong video.
- `frame_idx`: **chính là `frame_id` chính thức** cần nộp — chỉ số frame gốc trong video.
- Dòng CSV `n` khớp 1:1 với dòng `n-1` (0-indexed) của file `.npy` tương ứng.
- **Không bao giờ tính lại `frame_idx` từ `pts_time × fps`** — FPS không đồng nhất
  (25.0 / 29.97 / 30.0 / 26.44 trong batch 1); dùng giá trị CSV verbatim.

Code: `backend/aic/keyframe_map.py`. Test đối chiếu tay: `tests/test_aic_keyframe_map.py`
+ spot-check 100/100 mẫu ngẫu nhiên khớp CSV gốc (bao gồm video FPS lẻ).

### 3.2. CLIP features — bẫy trọng số

`clip-ViT-B-32` (tên sentence-transformers) = trọng số **OpenAI**, không phải LAION.
open_clip cần **đúng tên model** `"ViT-B-32-quickgelu"` + `pretrained="openai"` — tên
`"ViT-B-32"` trơn tải sai kiến trúc activation (QuickGELU mismatch), không crash,
chỉ cho ra không gian embedding sai. Chi tiết + cách bẫy lỗi: `backend/aic/encoder.py`
docstring.

---

## 4. Checklist đối chiếu code ↔ rules

| Rule | Code triển khai | Test |
|---|---|---|
| R-Score / R@k / Final Score | `backend/aic/scoring.py` | `tests/test_aic_scoring.py` (8 golden từ PDF) |
| `frame_id` = frame gốc, không phải ordinal | `backend/aic/keyframe_map.py` | `tests/test_aic_keyframe_map.py` |
| Corpus 873 video / 177,321 keyframe, npy↔csv khớp dòng | `backend/aic/corpus.py` | build tự raise nếu lệch dòng |
| Đúng trọng số CLIP (OpenAI, quickgelu) | `backend/aic/encoder.py` | `tests/test_aic_encoder.py` + sanity check thủ công (xem file) |
| Luôn lấp 100 slot, dedupe theo shot | `backend/aic/slots.py` | `tests/test_aic_slots.py` |
| TRAKE: Cartesian hedge + Hamming order | `backend/aic/trake.py` | `tests/test_aic_trake.py` (khớp bảng {4,5,5}/{3,3,3,3}/{2,2,2,3,3}/{2,2,2,2,2,3}) |
| GT dạng dải `[s,e]`, không phải frame rời rạc | `backend/aic/groundtruth.py` | `tests/test_aic_groundtruth.py` |
| Export/validate ≤100 slot, có `rank` | `backend/aic/submission.py` (`aic_ranked_csv`) + `scripts/validate_submission.py --format aic_ranked_csv` | `tests/test_aic_submission.py`, `tests/test_aic_validate_submission.py` |

---

*Cập nhật tài liệu này khi BTC công bố thêm thông tin (định dạng nộp chính thức,
batch 2, câu hỏi ở §4.3 của file chiến lược). Không hand-edit
`corpus_batch1_report.md` — chạy lại `scripts/aic_corpus_report.py`.*
