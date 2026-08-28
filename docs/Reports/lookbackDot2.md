# Nhìn lại đợt 2 — soi 30 câu của ta cạnh đội 14,8/15

> Soạn 29/8/2026. So `submission.zip` (đội ta, **10,4/15**) với `submission (1).zip`
> (đội bạn, **14,8/15**). Cả hai đều đủ 30 câu, cùng format `query-p2-N-{kis,qa,trake}.csv`.
>
> **Mốc đối chiếu:** tôi lấy đáp án đội 14,8 làm chuẩn. Họ mất 0,2 điểm nên 1–2 câu
> của họ cũng có thể chưa chuẩn — đừng coi bảng này là ground truth tuyệt đối.
>
> Quy đổi frame sang giây: video bộ này chạy 25 / 29,97 / 30 fps, nên **30 frame ≈ 1 giây**.

---

## 0. Đọc cái này trước

**Ta không thua vì tìm kém. Ta thua vì không chốt.**

27/30 câu ta có mặt đúng video của đội 14,8. Riêng 3 câu (q1, q4, q16) ta nộp
**chính xác cái frame họ nộp** — nhưng để nó nằm ở hạng 92, 100, 39.

Khoảng cách 4,4 điểm nằm ở khâu xếp hạng và chốt đáp án, không nằm ở khâu truy hồi.

---

## 1. Số liệu thô

| | Đội ta (10,4) | Đội bạn (14,8) |
|---|---:|---:|
| Tổng dòng nộp | **2.505** | **396** |
| Trung vị dòng/câu | 100 (kịch trần) | ~6 |
| Số câu nộp kịch trần 100 dòng | 25/30 | 2/30 |
| Số câu nộp đúng 1 dòng | 5/30 | 0/30 |
| Khớp chính xác cả dòng với ta | — | **1/30** (q14) |
| Có mặt đúng video của đối phương | **27/30** | — |

Ta nộp gấp **6,3 lần** số dòng của họ để lấy ít hơn 4,4 điểm.

---

## 2. Bảng đối chiếu 30 câu

Δ frame = khoảng cách từ frame gần nhất của ta tới đáp án #1 của họ, **trong cùng video đó**.
Cột "rank" = frame gần nhất ấy nằm ở dòng thứ mấy trong danh sách 100 dòng của ta.

| Câu | Loại | Ta | Họ | Đáp án #1 của họ | Dòng #1 của ta | Δ frame | rank | Chẩn đoán |
|---|---|---:|---:|---|---|---:|---:|---|
| q1 | KIS | 100 | 7 | `L24_V035,656` | `L24_V035,759` | **0** | **92** | Chôn sâu |
| q2 | KIS | 100 | 7 | `L21_V013,22618` | `L21_V013,22944` | 47 | 28 | Chôn sâu |
| q3 | KIS | 100 | 24 | `L24_V044,216` | `L24_V044,640` | 48 | 2 | Lệch shot |
| q4 | KIS | 100 | 2 | `L30_V072,700` | `L30_V072,676` | **0** | **100** | Chôn sâu |
| q5 | KIS | 100 | 4 | `L21_V022,26077` | `L21_V022,26076` | 1 | 1 | Trúng |
| q6 | KIS | 100 | 2 | `L22_V024,20781` | `L21_V018,15933` | 21 | 2 | Trúng (nhưng #1 sai video) |
| q7 | QA | 100 | 6 | `L21_V009,21090,1204` | `L21_V009,21172,1204` | **0** | 2 | Trúng |
| q8 | TRAKE | 100 | 2 | `L27_V011,3797,3878,4053,4110` | `L27_V011,3827,3901,4011,4096` | 30 | 1 | Trúng |
| q9 | QA | 100 | 4 | `L26_V161,2594,cá sòng` | `L26_V161,2712,cá sòng` | 118 | 1 | Lệch shot |
| q10 | KIS | 100 | 12 | `L26_V120,4352` | `L26_V120,6480` | 128 | 34 | Chôn sâu |
| q11 | KIS | 100 | 6 | `L26_V392,3677` | `L26_V392,4096` | 19 | **25** | Chôn sâu |
| q12 | QA | 100 | 6 | `L26_V192,5425,7` | `L26_V192,5376,7` | 49 | 1 | Lệch shot |
| q13 | KIS | 100 | 4 | `L26_V422,4460` | `L26_V422,4555` | 33 | 4 | Lệch shot |
| q14 | KIS | 100 | 4 | `L23_V010,625` | `L23_V010,625` | **0** | **1** | Trúng (khớp tuyệt đối) |
| q15 | KIS | 100 | 10 | `L26_V074,712` | `L26_V358,1408` | — | — | Trượt video |
| q16 | KIS | 100 | 100 | `L29_V014,20250` | `L29_V014,17550` | **0** | **39** | Chôn sâu |
| q17 | KIS | 100 | 15 | `L30_V026,4439` | `L30_V026,2392` | **2047** | 1 | Lạc đoạn, rank 1 |
| q18 | KIS | 100 | 99 | `L23_V017,2573` | `L30_V038,876` | 2248 | 30 | Chôn sâu |
| q19 | QA | 100 | 12 | `L30_V043,3706,Lý Thường Kiệt` | `L30_V043,3674,Đường Lý Thường Kiệt (552…)` | 32 | 1 | Lệch shot + **chữ thừa** |
| q20 | KIS | **1** | 14 | `L25_V060,34350` | `L25_V060,33450` | **900** | 1 | Lạc đoạn, không dự phòng |
| q21 | TRAKE | 100 | 1 | `L30_V031,2086,2137,2181,2236` | `L30_V031,2074,2128,2166,2214` | 12 | 1 | Trúng |
| q22 | KIS | **1** | 8 | `L26_V470,3215` | `L26_V177,2176` | — | — | Trượt video, không dự phòng |
| q23 | QA | **1** | 9 | `L25_V012,18728,20` | `L25_V012,18742,15‰ - 20‰ (độ mặn)` | 14 | 1 | Frame trúng, **mất vì chữ** |
| q24 | KIS | 100 | 4 | `L23_V013,7970` | `L23_V013,8750` | 61 | 2 | Lệch shot |
| q25 | KIS | 100 | 10 | `L25_V045,16525` | `L25_V045,16500` | 25 | 1 | Trúng |
| q26 | KIS | 100 | 6 | `L25_V062,13925` | `L25_V062,13800` | 125 | 1 | Lệch shot |
| q27 | QA | **1** | 10 | `L24_V026,400,2` | `L24_V030,456,2` | — | — | Trượt video, không dự phòng |
| q28 | QA | **1** | 4 | `L26_V450,6069,Cá hồi` | `L26_V450,6602,cá hồi` | **533** | 1 | Lạc đoạn, không dự phòng |
| q29 | QA | 100 | 1 | `L26_V439,1432,300g` | `L26_V439,1536,300g` | 104 | 1 | Lệch shot |
| q30 | QA | 100 | 3 | `L26_V254,532,nghêu` | `L26_V361,800,Sấu` | 236 | 38 | Chôn sâu + **sai đáp án** |

---

## 3. Năm nhóm lỗi

| Nhóm | Số câu | Câu nào | Bản chất |
|---|---:|---|---|
| Trúng | 8 | 5, 6, 7, 8, 14, 21, 23, 25 | Δ ≤ 30 frame và nằm ở rank 1–2 |
| Lệch shot | 8 | 3, 9, 12, 13, 19, 24, 26, 29 | Đúng video, đúng vùng, sai shot (Δ 32–128 ≈ 1–5 s) |
| **Chôn sâu** | **8** | **1, 2, 4, 10, 11, 16, 18, 30** | **Đáp án nằm trong danh sách nhưng ở rank 25–100** |
| Lạc đoạn, rank 1 | 3 | 17, 20, 28 | Đúng video, lệch 18–82 giây, mà vẫn tự tin xếp #1 |
| Trượt video | 3 | 15, 22, 27 | 100 dòng không chạm nổi video của họ |

Ba nhóm dưới cần ba cách sửa **khác hẳn nhau** — đừng gom chung thành "cải thiện độ chính xác".

### 3.1 Nhóm chôn sâu — đau nhất, và dễ sửa nhất

| Câu | Δ frame | Rank của ta |
|---|---:|---:|
| q4 | **0** | **100** |
| q1 | **0** | **92** |
| q16 | **0** | **39** |
| q11 | 19 | 25 |
| q2 | 47 | 28 |
| q10 | 128 | 34 |
| q18 | — | 30 |
| q30 | 236 | 38 |

q1, q4, q16 là **frame y hệt** đội 14,8 nộp. Retrieval đã làm xong việc; fusion vứt nó xuống đáy.
Khớp với ghi nhận cũ: nút thắt là **ranking, không phải coverage**.

### 3.2 Nhóm lạc đoạn — nguy hiểm hơn vì hệ thống "tự tin sai"

| Câu | Δ frame | ≈ giây | Rank |
|---|---:|---:|---:|
| q17 | 2047 | ~68–82 s | **1** |
| q20 | 900 | ~30–36 s | **1** |
| q28 | 533 | ~18–21 s | **1** |

Đây không phải lỗi rerank mà là lỗi **định vị thời gian trong video**: hệ thống nhận đúng
video rồi trỏ vào một cảnh cách đáp án hơn một phút, và vẫn chấm điểm cao nhất cho nó.

### 3.3 Năm câu nộp 1 dòng — tự bắn vào chân

q20, q22, q23, q27, q28 ta chỉ nộp **đúng 1 dòng**. Kết quả: **4/5 hỏng**
(q22, q27 trượt video; q20, q28 lạc đoạn; riêng q23 trúng frame nhưng mất vì chữ).

Nộp 1 dòng nghĩa là bỏ trắng 99 slot dự phòng miễn phí. Không có lý do kỹ thuật nào
biện minh cho việc này.

---

## 4. QA — kênh mất điểm riêng, sửa trong vài phút

9 câu QA, so trường đáp án thứ 3:

| Câu | Họ | Ta | Kết |
|---|---|---|---|
| q7 | `1204` | `1204` | khớp |
| q9 | `cá sòng` | `cá sòng` | khớp |
| q12 | `7` | `7` | khớp |
| q27 | `2` | `2` | khớp (nhưng trượt video) |
| q29 | `300g` | `300g` | khớp |
| q28 | `Cá hồi` | `cá hồi` | chỉ khác hoa/thường |
| **q19** | `Lý Thường Kiệt` | `Đường Lý Thường Kiệt (552 Lý Thường Kiệt, P.7, Q.Tân Bình, TP.HCM)` | **thừa** |
| **q23** | `20` | `15‰ - 20‰ (độ mặn)` | **thừa** |
| **q30** | `nghêu` | `Sấu` | **sai hẳn** |

q23 đắng nhất: frame lệch đúng 14, đứng rank 1 — **tìm đúng chỗ rồi mà mất điểm vì viết dài.**

Quy tắc rút ra: **đáp án QA phải là cụm ngắn nhất trả lời đúng câu hỏi.** Không địa chỉ đầy đủ,
không đơn vị kèm ngoặc, không khoảng giá trị khi người ta hỏi một số.

---

## 5. Hai câu TRAKE — 99/100 slot vứt đi

Dòng #1 của ta ở cả hai câu đều **rất sát**:

| Câu | Δ từng mốc (dòng #1 của ta vs của họ) |
|---|---|
| q8 | +30, +23, −42, −14 frame (~1 s mỗi mốc) |
| q21 | −12, −9, −15, −22 frame (dưới 1 s) |

Nhưng 99 dòng còn lại là **tích Descartes 6×6×5×6 = 1080 tổ hợp** cắt lấy 100, trộn cả frame rác
(`11531`, `13088` trong khi đáp án quanh `4100`). Không thêm một chút thông tin nào — chỉ pha loãng.

Đội bạn nộp **2 dòng** cho q8 và **1 dòng** cho q21.

---

## 6. Vì sao ra 10,4

Chỉ **6/30 câu** có dòng #1 nằm trong ±30 frame của đáp án (q5, q14, q21, q25, q8, q23).
Cộng ~4 câu lệch 1–2 giây đứng rank 2–4 (q3, q6, q13, q24) thì được ~10 câu "ăn chắc".

10,4/15 tương đương **~20,8/30 câu**. Phần dôi ra so với 10 câu ăn chắc chỉ có thể đến từ
điểm lẻ ở các rank sâu.

> **Lưu ý: BTC chưa công bố công thức chấm.** Đây là suy luận từ số liệu, không phải sự thật đã xác nhận.

Nếu suy luận này đúng thì việc rải 100 dòng gần như vô ích: q4 có đáp án đúng ở **hạng 100**
gần như bằng 0 điểm, trong khi đội bạn nộp **2 dòng** và ăn trọn.

---

## 7. Việc cần làm, xếp theo lãi trên công

| # | Việc | Câu được cứu | Công |
|---|---|---|---|
| 1 | **Siết chữ đáp án QA** — cụm ngắn nhất, bỏ ngoặc/đơn vị/địa chỉ thừa | q19, q23 | vài phút |
| 2 | **Bỏ tích Descartes TRAKE** — nộp 1–3 tổ hợp tốt nhất thay vì 100 | q8, q21 | vài giờ |
| 3 | **Sửa rerank** — kéo đáp án từ rank 25–100 lên top 5 | q1, q2, q4, q10, q11, q16, q18, q30 | phần chính |
| 4 | **Định vị thời gian trong video** — chống lạc đoạn ở câu đã đúng video | q17, q20, q28 | phần chính |
| 5 | **Bỏ hẳn thói quen nộp 1 dòng** — luôn có dự phòng | q20, q22, q23, q27, q28 | quy trình |

Việc 1 và 2 gần như miễn phí. Việc 3 tác động rộng nhất — 8 câu.

---

## 8. Cách tái lập số liệu

Giải nén hai zip rồi so từng cặp `query-p2-N-*.csv`. Ba phép đo dùng trong báo cáo này:

1. **Trùng video** — giao tập `video_id` giữa hai file.
2. **Δ frame** — với video ở dòng #1 của đội bạn, tìm dòng nào của ta có `frame` gần nhất.
3. **Rank** — vị trí (1-based) của dòng ấy trong file của ta.

Với TRAKE so từng cột mốc; với QA so thêm trường thứ 3 sau khi `strip()` và bỏ dấu nháy
(file của đội bạn có bọc `"…"`, của ta thì không — khác biệt này **không** ảnh hưởng điểm).
