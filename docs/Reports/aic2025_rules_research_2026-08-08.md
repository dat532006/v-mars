# Nghiên cứu luật AIC 2025 để gỡ block Nhóm A — 2026-08-08

> **Mức tin cậy:** đây là luật **AIC 2025**, không phải AIC 2026. Dùng được vì
> BTC đã trả lời công khai (bảng tổng hợp thắc mắc thí sinh, dòng 13): *"Về bản
> chất bài toán và các loại truy vấn, Hội đồng Chuyên môn dự kiến không có nhiều
> thay đổi so với các năm trước."* Mỗi mục dưới đây gắn nhãn 🟢/🟡/🔴 theo độ
> chắc chắn. **Không mục nào được coi là chốt cho tới khi đối chiếu tài liệu
> AIC 2026.**

## Nguồn

| # | Nguồn | Giá trị |
|---|---|---|
| S1 | [Codabench comp. 10187 — "HCMC AI Challenge 2025 (Group A)"](https://www.codabench.org/competitions/10187/), owner `vnaic`, 348 team / 1955 lượt nộp. Đọc qua `GET /api/competitions/10187/` (public, không cần login) | **Luật gốc của BTC**: 3 trang nội dung — *Giới thiệu chung*, *Phương pháp đánh giá Vòng sơ tuyển*, *Hướng dẫn nộp bài sơ tuyển* + 7 điều khoản + cấu hình 4 phase |
| S2 | [MERVIN (arXiv 2605.16120)](https://arxiv.org/html/2605.16120) — team dự AIC 2025 | Xác nhận độc lập công thức Final Score + trần 100 kết quả/query |
| S3 | [U-CESE (arXiv 2605.23274)](https://arxiv.org/html/2605.23274v1) | Quy mô dữ liệu 2025: **1.478 video / 324 giờ / 9 chương trình TV**, artifact BTC phát (keyframe, metadata, object Faster-RCNN OpenImagesV4, CLIP ViT-B/32) |
| S4 | [Trang chủ AIC 2026](https://aichallenge.hochiminhcity.gov.vn/en/home) | Mốc thời gian 2026, thể thức "tương tự LSC và VBS", Bảng A/B |
| S5 | Bảng tổng hợp thắc mắc thí sinh AIC 2026 (screenshot người dùng) | Cam kết công bố phương thức đánh giá **chậm nhất 25/07/2026**; AI Agent chỉ là "định hướng", không bắt buộc |

Trang `/en/huong-dan` và `/en/huong-dan-nhom-1` trên site chính **là nội dung
cũ (mùa 2022 và 2020)**, chưa cập nhật — không dùng được.

---

## 1. Định dạng nộp bài — gỡ **Q-03** 🟢

Từ trang *Hướng dẫn nộp bài sơ tuyển* (S1):

- **Một file `.csv` cho mỗi query**, tên file mang hậu tố loại truy vấn:
  `query-<N>-kis.csv` · `query-<N>-qa.csv` · `query-<N>-trake.csv`
- **Không có dòng header.** UTF-8, phân tách bằng dấu phẩy. Tối đa **100 dòng**/file.
- Thứ hạng = **thứ tự dòng** (không có cột `rank`, không có cột `query_id`).

```
KIS    <video>, <frame_idx>                      → L01_V028, 25300
Q&A    <video>, <frame_idx>, <answer>            → answer ≤ 100 ký tự, VI hoặc EN
TRAKE  <video>, <frame_1>, <frame_2>, ..., <frame_N>   → N = đúng số event, theo thứ tự thời gian
```

- `video` **không có đuôi `.mp4`**. Frame ID so sánh dạng **số nguyên**.
- Đặt tất cả CSV vào thư mục tên **`submission`**, rồi **zip cả thư mục đó**
  (không zip các file CSV rời). Chỉ nhận `.zip`.
- Dấu nháy kép chỉ bắt buộc khi answer chứa dấu phẩy / nháy kép (escape bằng
  cách nhân đôi) / xuống dòng. **Không tự động trim** khoảng trắng đầu-cuối.
- 5 lỗi thường gặp BTC liệt kê: dùng Excel thay CSV · thiếu thư mục `submission`
  · sai encoding · quên nháy kép khi answer có dấu phẩy · TRAKE sai số frame.

### ⚠️ Khoảng cách với code hiện tại

`backend/aic/submission.py` xuất **một file duy nhất, có header**, cột
`query_id, rank, video_id, frame_id, answer_text`. Toàn bộ pipeline
(`aic_search` → `aic_fuse` → `aic_eval` → `validate_submission`) chạy trên
định dạng nội bộ này. Trong repo **không tồn tại** writer per-query, thư mục
`submission/`, hay bước zip (`grep zipfile` chỉ ra kết quả trong `.venv`).

Định dạng nội bộ **không sai** — nó là internal representation đúng như
docstring mô tả, và giữ được `rank` tường minh cho eval. Cái còn thiếu là
**adapter cuối** đổ nó ra layout Codabench. Seam `export_answers_*` đã được
thiết kế sẵn cho đúng việc này.

### ✅ Đã đóng 2026-08-08 (R1 + R2)

```bash
# ranked csv (nội bộ) -> zip nộp được
py scripts/aic_pack_submission.py runs/fused.csv \
    --manifest data/eval/query_manifest_btc.jsonl \
    --out-dir runs/pack_01 --zip runs/pack_01/submission.zip

# cổng kiểm trước khi upload (nhận cả .zip lẫn thư mục đã giải nén)
py scripts/validate_submission.py runs/pack_01/submission.zip \
    --format official_zip --query-manifest data/eval/query_manifest_btc.jsonl
```

- `backend/aic/submission.py::export_answers_aic_official` — CSV không header,
  rank = thứ tự dòng, quote tối thiểu (chỉ khi answer có `,` `"` hoặc xuống
  dòng), zip chứa đúng thư mục `submission/`, **byte-reproducible** (timestamp
  cố định) để hash làm evidence.
- `scripts/aic_pack_submission.py` — có `--dry-run` in ra toàn bộ tên file dự
  kiến để soi mapping `query_id → <N>` trước khi ghi.
- `validate_submission.py --format official_zip` — bắt đủ **9 ca hỏng**, gồm cả
  5 lỗi BTC liệt kê. Kiểm chứng bằng fixture âm: zip file rời (không có thư mục
  `submission/`) · có dòng header · 101 dòng · file Excel · sai encoding ·
  comma không quote · TRAKE sai số frame · frame id không phải số · video còn
  đuôi `.mp4`. Exit code 1 khi INVALID, 0 khi VALID.
- `tests/test_aic_official_submission.py` — **24 test**, gồm round-trip
  export→validate và một test cho mỗi ca hỏng.

**Vẫn chưa chắc:** mapping `query_id → <N>` trong tên file (`q101` →
`query-101-kis.csv`) là **suy đoán**. Dùng `--dry-run` đối chiếu với tên query
BTC phát thật trước lượt nộp đầu, hoặc truyền `filenames=` để ghi đè.

---

## 2. Công thức chấm điểm — xác nhận code đang **đúng** 🟢

Trang *Phương pháp đánh giá* (S1), khớp độc lập với S2:

```
Final Score = (1/5) × Σ_{k ∈ {1,5,20,50,100}}  max_{1≤i≤k} R-Score(r_i)
```

R-Score theo loại truy vấn:

| Loại | R-Score | Ghi chú |
|---|---|---|
| Textual-KIS | **nhị phân 0/1** — `𝟙(video khớp ∧ id ∈ [s,e])` | |
| Visual Q&A | **nhị phân 0/1** — video ∧ frame ∈ [s,e] ∧ answer khớp | |
| TRAKE | **phân số** — video sai → 0; đúng → `(1/N) Σ_j 𝟙(id_j ∈ [s_j, e_j])` | index-aligned |

**Đối chiếu code:** `backend/aic/scoring.py:34` `RANK_THRESHOLDS = (1,5,20,50,100)`;
`r_at_k` = max trên k đầu; `rscore_kis`/`rscore_qa` nhị phân; `rscore_trake`
phân số index-aligned. **Trùng khớp hoàn toàn.** `MAX_SLOTS_PER_QUERY = 100`
cũng đúng trần.

Vòng sơ tuyển có **3 gói query (pack)**; điểm mỗi pack = tổng điểm các query
trong pack. Xếp hạng theo tổng điểm, hoà thì đồng hạng.

---

## 3. Frame nội suy **được chấp nhận** — gỡ **Q-05** 🟢

Điều kiện đúng là `id ∈ [s, e]` — **một khoảng**, không phải khớp đúng một
keyframe BTC phát. Nguyên văn trang đánh giá: *"nằm trong khoảng đáp án đúng
(`id_i ∈ [s, e]`)"*.

→ Mặc định **mapped-only hiện tại là an toàn nhưng bảo thủ quá mức**. Frame
nguyên nằm giữa hai keyframe vẫn được tính đúng nếu rơi trong `[s,e]`.
Bật lại `density > 1` là **hợp lệ về luật** và có thể ăn thêm điểm ở các k nhỏ.

**Vẫn hở (Q-01):** BTC **không công bố độ rộng `[s,e]`**. Đây là biến quyết
định giá trị của densify: range rộng → nội suy gần như miễn phí; range hẹp →
nội suy dễ trượt. Cần đo/hỏi trước khi đổi default.

---

## 4. TRAKE sai cardinality — gỡ **Q-08** 🟢 (một phần)

- Chấm **partial theo tỉ lệ**, không phải 0 khi sai N → `rscore_trake`
  giữ nguyên hành vi index-aligned là **đúng**, không cần strict mode.
- Nhưng **format gate vẫn phải chặt**: *"Số lượng Frame ID phải khớp với số
  events được yêu cầu trong truy vấn"*, và "TRAKE sai số frame" nằm trong
  danh sách lỗi thường gặp. → validator hard-error khi `len != n_events`
  (đã làm ở P1-10) là **đúng chủ trương**.
- 🟡 Chưa rõ file sai số frame bị **reject toàn bộ submission** hay chỉ query
  đó bị 0.

---

## 5. Q&A matcher — **Q-06 vẫn hở** 🔴

S1 mâu thuẫn nội bộ: một chỗ ghi *"so sánh dưới dạng chuỗi chính xác"*, chỗ
khác nhắc *"so sánh chính xác về mặt ngữ nghĩa"*. Không nêu case-folding hay
chuẩn hoá dấu. Chỉ chắc: answer ≤ 100 ký tự, VI hoặc EN, không auto-trim.

→ Giữ `exact_answer_matches` làm mặc định và `provisional_answer_matches` sau
cờ (thiết kế hiện tại) **vẫn là lựa chọn đúng**. Đây là câu phải hỏi BTC.

---

## 6. Nhịp nộp bài & giới hạn — gỡ **Q-09** 🟡

Cấu hình 4 phase thật của 2025 (S1):

| Phase | Ngày (2025) | Max/ngày | Time limit |
|---|---|---:|---:|
| Lượt nộp thử nghiệm | 24–30/8 | 10 | 600 s |
| Lượt 1 | 31/8, cửa sổ 02:00–06:00 UTC (09:00–13:00 VN) | 3 | 600 s |
| Lượt 2 | 7/9, 02:00–05:00 UTC | 3 | 1200 s |
| Lượt 3 | 14/9, 02:00–05:00 UTC | 3 | 1600 s |

**Ba điểm vận hành quan trọng:**

1. 🔴 **Lượt nộp cuối cùng được tính, KHÔNG phải lượt tốt nhất** — leaderboard
   rule `Force_Last`, nguyên văn: *"Kết quả được dùng để xếp hạng là kết quả
   đội nộp lần cuối cùng"*. Nộp thử sau bài tốt = **mất điểm**.
2. 🔴 **Nộp sai định dạng vẫn bị tính là một lượt** trong 3 lượt.
3. 🟡 **Public leaderboard chỉ dùng 50% đáp án**; xếp hạng thật (private) dùng
   100% → điểm public **không** phải điểm cuối, đừng tune theo nó.

Có **phase nộp thử nghiệm** riêng (10 lượt/ngày, gần một tuần) trước lượt tính
điểm → chỗ để burn-in định dạng miễn phí.

⚠️ Cửa sổ nộp 2025 là **buổi sáng giờ VN (09:00–13:00)**, trong khi
PlanCompetition.md đang giả định **19g30 tối**. Mốc 19g30 lấy từ đâu cần
kiểm lại — nó quyết định toàn bộ lịch runbook §2.

---

## 7. Quy mô dữ liệu — ảnh hưởng **P1-07** và mua SSD 🟡

AIC 2025 (S3): **1.478 video · 324 giờ · 9 chương trình TV**. Batch 1 hiện có
**873 video** → nếu 2026 giữ quy mô tương tự, **batch 2 ≈ 600 video nữa
(~1,7× hiện tại)**.

Artifact BTC phát năm 2025 trùng đúng những gì đang có: keyframe, metadata,
object Faster-RCNN OpenImagesV4, CLIP ViT-B/32 — xác nhận `clip-features-32`
và `objects-aic25-b1` là bộ chuẩn, không phải bản rút gọn.

---

## 8. Câu chưa trả lời được

| Q | Nội dung | Trạng thái |
|---|---|---|
| Q-01 | Độ rộng `[s,e]` mỗi task | 🔴 xác nhận **có** range, không rõ **rộng bao nhiêu** |
| Q-02 | Duplicate answer policy | 🟡 luật không nêu phạt; vì Final Score lấy `max` nên trùng chỉ **phí slot** |
| Q-04 | Duplicate frame policy | 🟡 như trên |
| Q-06 | Thuật toán khớp answer | 🔴 luật tự mâu thuẫn "chuỗi chính xác" vs "ngữ nghĩa" |
| Q-07 | Batch 2 schema/order/release | 🔴 không có thông tin 2026 |

---

## 9. Việc phát sinh từ nghiên cứu này

| # | Việc | Ưu tiên | Cần GPU |
|---|---|---|---|
| R1 | ✅ **xong 2026-08-08** — `export_answers_aic_official` + CLI `scripts/aic_pack_submission.py` | **P0** | Không |
| R2 | ✅ **xong 2026-08-08** — `validate_submission.py --format official_zip` | **P0** | Không |
| R3 | Đối chiếu tài liệu AIC 2026 (đáng lẽ công bố 25/07/2026) với mọi kết luận ở trên | **P0** | Không |
| R4 | Đo lại lợi ích `density > 1` khi đã biết Q-05 hợp lệ; cần giả định độ rộng `[s,e]` | P1 | Không |
| R5 | Kiểm lại giờ nộp thật (sáng hay tối) → sửa runbook §2 PlanCompetition.md | P1 | Không |
