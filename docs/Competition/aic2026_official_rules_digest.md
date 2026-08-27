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

## 5. Vận hành — lịch, số lượt, định dạng nộp

> Nguồn hỗn hợp, mỗi dòng gắn nhãn: `[PDF 2026]` = tài liệu chính thức BTC 6
> trang; `[Codabench 2025 comp 10187]` = API public `codabench.org/api/
> competitions/10187/` (đọc trực tiếp 2026-08-12, không cần đăng nhập; comp
> `10188` = Bảng B, trang luật giống hệt); `[thông báo group BTC 2026]` = group
> chat BTC, không phải văn bản chính thức; `[chưa biết]` = chưa có nguồn nào
> xác nhận cho 2026.

### 5.1 Lịch

| | 2025 (đã diễn ra) | 2026 |
|---|---|---|
| Lượt nộp thử nghiệm | 24–30/8, **10 lượt/ngày** `[Codabench 2025]` | `[chưa biết]` — chưa có competition 2026 nào public trên Codabench tính đến 2026-08-12 |
| Lượt 1 | 31/8, **09:00–13:00 GMT+7 (4 giờ)** `[Codabench 2025]` | **21/8, 19g30** `[thông báo group BTC 2026]` |
| Lượt 2 | 7/9, **09:00–12:00 GMT+7 (3 giờ)** `[Codabench 2025]` | **28/8, 19g30** `[thông báo group BTC 2026]` |
| Lượt 3 | 14/9, **09:00–12:00 GMT+7 (3 giờ)** `[Codabench 2025]` | **4/9, 19g30** `[thông báo group BTC 2026]` |

Cửa sổ nộp 2025 **co lại** qua các đợt (4h → 3h → 3h) trong khi giới hạn chấm
điểm mỗi container (`execution_time_limit`) lại **tăng** (600 → 1.200 → 1.600 s)
— hai con số đi ngược chiều nhau, nên `execution_time_limit` không thể là ngân
sách của đội; nó là ngân sách của **container chấm điểm BTC** (xem
`docs/Reports/Round1/AIC_Operator_Runbook.md` §7).

⚠️ Giờ 2026 (tối) khác hẳn khung giờ 2025 (sáng) — **đừng suy ra** độ dài cửa sổ
hay số lượt/ngày 2026 từ Codabench 2025 chỉ vì ngày tháng khớp mẫu 3 đợt. Độ
dài mỗi cửa sổ 2026 và có "lượt nộp thử nghiệm" hay không **đều chưa biết**.

### 5.2 Số câu mỗi đợt (Bảng A)

`[Codabench 2025]`, đếm trực tiếp trên `docs/Competition/btc_queries_2025/`:
**R1 tối đa 25 câu** (23 thu được, thiếu số 3 và 21) · **R2 = 30/30** ·
**R3 = 35/35**. Không phải 25 câu cố định cho cả 3 đợt — **tăng dần 25→30→35**.
2026 `[chưa biết]` — **không hard-code** con số nào làm mặc định; đọc trực tiếp
số dòng của gói BTC phát mỗi đợt (`docs/Reports/Round1/AIC_Operator_Runbook.md` §2.0).

Phân bố **theo loại** của 88 câu đó, đo lại 2026-08-12 bằng
`py scripts/aic_import_btc_real.py` → `data/eval/queries_btc_real_2025.jsonl`:

| | Đợt 1 | Đợt 2 | Đợt 3 | Tổng |
|---|---:|---:|---:|---:|
| KIS | 17 | 25 | 29 | **71 (81%)** |
| Q&A | 3 | 3 | 4 | **10 (11%)** |
| TRAKE | 3 | 2 | 2 | **7 (8%)** |

→ **KIS là 81% số câu** — đó là nơi có điểm. TRAKE **đã có trong sơ tuyển 2025**
(Codabench liệt kê đủ 3 định dạng nộp), nên "2026 thêm TRAKE" nên hiểu là *được
đặc tả rõ hơn*, không phải loại bài mới.

⚠️ Thông báo BTC 2025 ghi *"đợt 1 chỉ dùng dữ liệu Batch 1 (L21–L30)"*. Đó là
**kỳ vọng lịch sử, không phải kết quả đo**: truy 88 câu đó trên corpus hiện tại
mới ra **7 câu** tới được một `video_id` (81 `unsure`, 0 `not_in_batch1`, **0
ground truth thật**) — chủ sở hữu con số này là
[`docs/Reports/Round1/BTC_Real_88_Eval_Final_Report.md`](../Reports/Round1/BTC_Real_88_Eval_Final_Report.md).

### 5.3 Số lượt nộp, Force_Last, leaderboard

`[Codabench 2025]`:
- Tối đa **3 lượt nộp** mỗi gói truy vấn; **lượt nộp cuối cùng** được dùng để
  xếp hạng (`Force_Last`) — kể cả khi nó tệ hơn lượt trước.
- **Nộp sai định dạng vẫn tính là 1 lượt.**
- Public leaderboard chỉ chấm **50%** đáp án; kết quả cuối/xếp hạng thật dùng
  **100%** đáp án (Private Leaderboard).
- Đúng **1 tài khoản Codabench** mỗi đội; đội tối đa **5 thành viên**.

2026 `[chưa biết]` liệu các luật trên có giữ nguyên — đây là nội dung chính của
thư hỏi BTC (`docs/Reports/Round1/btc_email_questions_2026-08-09.md`).

### 5.4 Định dạng nộp bài

`[Codabench 2025]`, khớp với `backend/aic/submission.py`:

- Mỗi truy vấn nộp **một file `.csv`**, tối đa **100 dòng**, **không có header
  row**, mã hoá **UTF-8**, phân cách bằng dấu phẩy, dòng kết thúc CRLF hoặc LF
  đều được. **Khoảng trắng đầu/cuối được giữ nguyên, không tự trim.**
- **Tên file video KHÔNG có đuôi `.mp4`**; `frame_id` so sánh dạng số nguyên;
  answer Q&A tối đa **100 ký tự**, VN hoặc EN, so khớp về mặt ngữ nghĩa.
- Đóng gói: tạo thư mục tên **`submission`**, đặt mọi CSV vào trong, **nén thư
  mục đó** thành `.zip`. Zip phải chứa thư mục `submission/` bên trong, **không**
  nén trực tiếp các file CSV. **Tên file zip tự do** (khuyến nghị chỉ chữ/số),
  ví dụ `team_ABC_round1.zip`.

🔴 **Mapping tên file `query_id → N` KHÔNG phải suy đoán** — BTC **phát** đề
theo tên `query-<N>-<kis|qa|trake>.txt`, đội **trả lời** bằng
`query-<N>-<type>.csv` cùng số N đó. `backend/aic/submission.py:23-29` và
`scripts/aic_pack_submission.py:18-21` hiện ghi mapping này là "a guess" — cần
sửa (theo dõi ở `docs/Reports/Round1/Problem.md`).

### 5.5 Ba dạng truy vấn — không có AVS

Xem §1. Xác nhận thêm `[Codabench 2025]`: file BTC phát có hậu tố tên file
theo loại — `kis` / `qa` / `trake`.

---

*Cập nhật tài liệu này khi BTC công bố thêm thông tin (định dạng nộp chính thức,
batch 2, câu hỏi ở §4.3 của file chiến lược). Không hand-edit
`corpus_batch1_report.md` — chạy lại `scripts/aic_corpus_report.py`.*
