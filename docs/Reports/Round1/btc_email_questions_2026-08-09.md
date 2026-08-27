# Email hỏi BTC AIC 2026 — bản nháp (v4)

> Soạn 2026-08-09, viết lại sau khi đọc trực tiếp
> `docs/Competition/Thong tin vong So tuyen AIC2026.pdf` (tài liệu chính thức
> BTC, 6 trang) — bản v1 dựa trên luật 2025 và đã lỗi thời. Đội tự điền chỗ
> `[...]` và gửi.
>
> **Sửa 2026-08-12 (v3).** Câu 1 từng trích cặp số **0,0656 / 0,4320** làm bằng
> chứng độ nhạy cửa sổ TRAKE. Hai số đó đo trên bộ 25 truy vấn TRAKE **tự dựng**,
> và GT của bộ đó phần lớn không phải đo từ video (93% khoảnh khắc rơi đúng bội
> số 5 giây; 4 vector timestamp bị dùng lại trên các video khác nhau — xem
> [SYNTHETIC_QUARANTINE.md](../../data/eval/SYNTHETIC_QUARANTINE.md)). Đã **bỏ
> khỏi thư**. Lập luận thay thế dùng hai dữ kiện truy được: cấu trúc khoảnh khắc
> trong đề TRAKE thật 2025 (`docs/Competition/btc_queries_2025/`) và khoảng cách
> trung vị **2,16 giây** giữa hai keyframe BTC phát, đo lại trên toàn bộ 176.448
> khoảng của 873 video trong `data/map-keyframes-aic25-b1` (con số "4,0 giây"
> lưu hành trước đó là **sai** — 4,40 giây là tứ phân vị 3, không phải trung vị).
>
> **Sửa 2026-08-12 (v4).** Đọc thêm nguồn Codabench 2025 (comp `10187`, public
> API, không cần đăng nhập) — trang "Hướng dẫn nộp bài" trả lời gần hết Câu 2
> cũ (định dạng CSV, thư mục `submission/`, cách đóng zip). Câu 2 **đổi khung**
> từ "hỏi trắng" thành "xác nhận 2026 có giữ nguyên các quy tắc 2025 sau không"
> — câu hỏi hẹp hơn, dễ trả lời hơn, và giữ lại đúng phần PDF 2026 chưa nói tới
> (nền tảng nộp, mapping `query_id → N`, số lượt/độ dài cửa sổ). Câu 3 **thêm
> hai ý**: số câu mỗi đợt 2025 Bảng A đo được là **25/30/35 tăng dần**, không
> phải 25 cố định (đếm trực tiếp `docs/Competition/btc_queries_2025/`) — hỏi
> 2026 có theo mẫu tăng dần này không; và tính đến 2026-08-12 **chưa có
> competition AIC 2026 nào public trên Codabench** — hỏi thẳng thời điểm mở
> đăng ký + có "lượt nộp thử nghiệm" miễn phí như 2025 không. **Chưa gửi thư.**

---

## Việc gì đã đổi so với bản v1

Tài liệu chính thức PDF đã tự trả lời phần lớn câu hỏi cũ. Đừng hỏi lại BTC
những mục này:

| Câu hỏi cũ | PDF đã trả lời |
|---|---|
| Công thức Final Score | ✅ Xác nhận `Final Score = (1/5)·Σ R@k`, `k∈{1,5,20,50,100}`, kèm ví dụ số `(0.5+0.8+0.8+0.8+0.8)/5=0.74` — khớp `tests/test_aic_scoring.py` |
| Q&A khớp đáp án kiểu gì | ✅ Xác nhận **"khớp về mặt ngữ nghĩa"** (không phải chuỗi chính xác) — mâu thuẫn của luật 2025 đã hết |
| TRAKE độ rộng `[sⱼ,eⱼ]` | ✅ Xác nhận **"thường dưới 10 frame"** — có phát biểu chung, không chỉ ví dụ |
| Có AVS không | ✅ Xác nhận **không** — chỉ 3 dạng KIS/Q&A/TRAKE |
| Data batch 1 là gì | ✅ Xác nhận **chính là batch 1 AIC 2025** |
| Giờ nộp bài | ✅ **Group đã công bố**: 19g30 các ngày **21/8, 28/8, 4/9** — 3 đợt, khớp đúng mẫu 3 lượt của 2025 |

Và nó **để lộ một mâu thuẫn mới** đáng hỏi: ví dụ minh hoạ trong chính PDF cho
KIS là `[500,510]` (**11 frame**) nhưng ví dụ Q&A là `[800,900]` (**101 frame**)
— chênh nhau gần 10 lần. TRAKE thì có câu khẳng định chung ("thường dưới 10
frame"), còn KIS/Q&A chỉ có **một ví dụ minh hoạ**, không có câu khẳng định
tương đương. Không rõ ví dụ nào tiêu biểu cho quy tắc thật.

PDF 6 trang **chỉ nói về nội dung truy vấn + cách chấm điểm**. Nó **không nói
một chữ nào** về định dạng file nộp, nền tảng nộp, hay chi tiết vận hành từng
đợt — nên nhóm câu hỏi 2 và 3 vẫn giữ nguyên giá trị **là câu hỏi**, nhưng
(v4) nay có thể đóng khung hẹp hơn vì tìm được nguồn 2025:

| Câu hỏi cũ | Codabench 2025 (comp `10187`) trả lời | Còn hở cho 2026 |
|---|---|---|
| Định dạng CSV | ✅ ≤100 dòng, không header, UTF-8, phân cách `,`, CRLF/LF đều được | Có giữ nguyên? |
| Thư mục `submission/` + zip | ✅ bắt buộc có thư mục `submission/`, tên zip tự do | Có giữ nguyên? |
| Tên video có đuôi `.mp4` không | ✅ **không** có đuôi | Có giữ nguyên? |
| Số lượt nộp mỗi gói | ✅ 2025 = tối đa 3 lượt, lượt cuối tính (`Force_Last`) | 2026 có giữ 3 lượt/`Force_Last` không? |
| Mapping `query_id → N` | ✅ đến từ tên file BTC phát (`query-<N>-<type>.txt`) | 2026 có giữ đúng quy ước đặt tên này không? |
| Số câu mỗi đợt | ✅ 2025 Bảng A **tăng dần 25→30→35** (không phải 25 cố định) | 2026 có theo mẫu tăng dần này không? |
| Nền tảng nộp | ❌ chưa biết có competition AIC 2026 nào trên Codabench | Đăng ký ở đâu, khi nào mở? |

---

**Tiêu đề:** [AIC 2026 - Bảng A] Xác nhận độ rộng khoảng đáp án và định dạng nộp bài vòng sơ tuyển

Kính gửi Ban tổ chức AI Challenge TP.HCM 2026,

Đội chúng tôi — **[tên đội]**, đăng ký thi đấu Bảng A — đã đọc kỹ tài liệu
*"Thông tin vòng Sơ tuyển AIC2026"* và đang hoàn thiện hệ thống trước đợt nộp
đầu tiên ngày 21/8. Chúng tôi còn ba điểm chưa rõ, rất mong BTC giải đáp giúp:

**1. Độ rộng khoảng đáp án đúng `[s, e]` cho Textual KIS và Q&A**

Tài liệu nêu công thức `R-Score` và cho ví dụ minh hoạ, nhưng hai ví dụ có độ
rộng khác nhau rất nhiều: KIS `[500, 510]` (11 khung hình) trong khi Q&A
`[800, 900]` (101 khung hình). Với TRAKE, tài liệu ghi rõ khoảng này *"thường
dưới 10 frame"*, nhưng với KIS và Q&A thì không có phát biểu tương tự.

Xin BTC xác nhận giúp: độ rộng `[s, e]` thực tế của **KIS** và **Q&A** trong
đề thi dao động trong khoảng bao nhiêu khung hình (hoặc bao nhiêu giây)? Đây
là thông tin quyết định trực tiếp cách đội sinh và chọn lọc khung hình ứng
viên để nộp.

Với **TRAKE**, tài liệu ghi khoảng `[s_j, e_j]` *"thường dưới 10 frame"*. Xin
BTC cho biết thêm: đó là **giá trị điển hình** hay **cam kết trần**, và mỗi
khoảnh khắc `j` có dùng chung một độ rộng không?

Chúng tôi hỏi kỹ vì hai con số sau đặt cạnh nhau tạo ra một mâu thuẫn khó xử
lý. Trong đề TRAKE các mùa trước, các khoảnh khắc của một truy vấn nằm trong
**cùng một cảnh liên tục** và cách nhau chỉ **vài giây** — ví dụ bốn khoảnh
khắc của một lần rán (bột vào tô, miếng đầu tiên chạm dầu, miếng đầu tiên rời
chảo, miếng cuối cùng nằm trên đĩa), hay hai khoảnh khắc của một lần rưới sốt.
Trong khi đó, khoảng cách **trung vị giữa hai khung hình liền nhau trong bộ
keyframe BTC phát** là **2,16 giây** (đo trên toàn bộ 176.448 khoảng của 873
video batch 1; trung bình 2,65 giây, tứ phân vị 1,04 / 2,16 / 4,40 giây).

Nghĩa là hai khoảnh khắc liên tiếp của cùng một truy vấn rất dễ rơi vào **cùng
một khung hình** trong bộ keyframe được phát. Nếu cửa sổ `[s_j, e_j]` thật sự
dưới 10 khung hình, đội buộc phải giải mã video ở tốc độ khung hình gốc thay vì
dùng bộ keyframe BTC phát — đó là khác biệt về hạ tầng, cần biết **trước** đợt 1
chứ không phải sau.

**2. Định dạng và nền tảng nộp bài**

Tài liệu PDF chưa đề cập nội dung này. Đội tìm được trang hướng dẫn nộp bài
của Codabench mùa 2025 (comp "HCMC AI Challenge 2025") và đang giả định 2026
giữ nguyên các quy tắc đó — xin BTC xác nhận giúp:

- Nền tảng nộp bài 2026 có tiếp tục là **Codabench** không? Nếu có, competition
  ID/link đăng ký là gì và khi nào mở?
- Định dạng CSV (không header, ≤100 dòng, UTF-8, phân cách dấu phẩy), thư mục
  `submission/` bắt buộc trong file zip, và **tên video không có đuôi `.mp4`**
  — có giữ nguyên như 2025 không?
- Quy ước đặt tên file nộp `query-<N>-<kis|qa|trake>.csv`, với `N` lấy từ tên
  file BTC phát (`query-<N>-<type>.txt`) — có giữ nguyên như 2025 không?
- Nếu một file TRAKE nộp sai số lượng `frame_id` so với số khoảnh khắc yêu
  cầu, lỗi đó khiến **toàn bộ lượt nộp bị từ chối**, hay chỉ riêng truy vấn đó
  nhận 0 điểm?
- Nộp sai định dạng có bị tính là đã dùng một trong số lượt nộp giới hạn của
  đợt đó không? (2025: có tính.)

**3. Chi tiết vận hành ba đợt nộp và dữ liệu batch 2**

- Mỗi đợt (21/8, 28/8, 4/9, 19g30) kéo dài bao lâu, và mỗi đợt được nộp tối đa
  bao nhiêu lần? (2025: tối đa 3 lượt/gói, cửa sổ co dần 4h→3h→3h.)
- Kết quả tính điểm là **lượt nộp cuối cùng** trong mỗi đợt, hay lượt nộp
  **tốt nhất**? (2025: `Force_Last` — lượt cuối được tính.)
- Số câu mỗi đợt 2025 Bảng A đo được là **25 → 30 → 35, tăng dần** qua 3 đợt
  (không phải 25 cố định). 2026 có theo đúng mẫu tăng dần này không, hay một
  con số khác?
- Có **lượt nộp thử nghiệm** riêng (2025: 10 lượt/ngày, ~1 tuần trước đợt 1,
  miễn phí burn-in định dạng) không?
- Dữ liệu batch 2 (tài liệu ghi "dự kiến thông báo trong thời gian tới") có
  kịp công bố trước đợt 1 ngày 21/8 không?

Rất mong nhận được phản hồi từ BTC trong thời gian sớm nhất để đội kịp điều
chỉnh hệ thống trước đợt nộp đầu tiên. Xin chân thành cảm ơn.

Trân trọng,
**[Tên đội / Tên người đại diện]**
**[Email liên hệ]** · **[Số điện thoại nếu cần]**

---

## Ghi chú khi gửi (không thuộc nội dung mail)

- Điền `[tên đội]`, `[Tên đội / Tên người đại diện]`, `[Email liên hệ]` trước khi gửi.
- **Câu 1 vẫn là câu quan trọng nhất.** PDF không đóng được Q-01 như kỳ vọng —
  nó chỉ làm câu hỏi *cụ thể hơn* (không còn hỏi "có range không", mà hỏi
  "range rộng bao nhiêu, KIS/Q&A có giống TRAKE không"). Nếu BTC chỉ trả lời
  được một phần, ưu tiên xin câu này trước — nó vẫn quyết định giữa việc dùng
  keyframe thưa BTC phát (đủ nếu range rộng như ví dụ Q&A) hay bắt buộc giải
  mã video full-rate (nếu range hẹp như ví dụ KIS/TRAKE).
- Câu 3 mục "lượt cuối hay lượt tốt nhất" quan trọng vì luật `Force_Last` của
  2025 (lượt cuối được tính) nếu vẫn áp dụng thì đội tuyệt đối không được nộp
  thử sau khi đã có bài tốt trong cùng một đợt.
- Đã bỏ câu hỏi về chính sách trùng lặp đáp án/frame (không phạt ở 2025, tác
  động thấp) và câu về API thương mại (không liên quan tới phương thức đánh
  giá vòng sơ tuyển, hỏi riêng nếu cần) — giữ mail đúng 3 câu để BTC dễ trả lời.
