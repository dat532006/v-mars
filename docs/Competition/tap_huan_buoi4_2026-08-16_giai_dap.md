# Buổi tập huấn 4 (giải đáp) — 16/8/2026 · trích xuất câu trả lời BTC

> **Nguồn:** bản ghi âm buổi 4, phần Q&A từ mốc `38:08` đến `2:16:30`.
> Bản ghi là **transcript tự động (ASR)**, có lỗi nhận dạng nặng ở thuật ngữ:
> *"Codab"* = Codabench, *"rus/rút/rout/root/routrot"* = **ground truth**,
> *"51"* = **FiftyOne**, *"kiss/kid"* = **KIS**, *"worry/query"* = **query**,
> *"trade/track"* = **TRAKE**, *"dấu 50%"* = **giấu 50%**.
> Trích dẫn dưới đây đã chuẩn hoá **chỉ** những chữ đó; phần còn lại giữ nguyên
> văn. Mốc thời gian giữ nguyên để tra ngược.
>
> **Cấp độ nguồn:** `TRAINER-VERBAL`. Yếu hơn PDF thể lệ. Theo quy tắc ưu tiên ở
> `tap_huan_buoi1-3_tong_hop_va_chien_luoc.md` §0, khi văn bản BTC phát ra mâu
> thuẫn với tài liệu này thì **văn bản thắng**. BTC hứa gửi file thể lệ + định
> dạng nộp bài chính thức "trong ngày mai" (`1:03:11`) — phải đối chiếu lại.

---

## 1. Sáu điều đổi việc phải làm

1. **B4 đóng được.** BTC chấm ±1 frame vẫn tính đúng, và **cả hai quy ước
   `frame_idx` đều được cho là đúng** (`1:04:07`, `1:18:50`). 22.922 dòng lệch
   không mất điểm. Giữ `frame_index_mode="btc"`, **không bật `decoded`**.
2. **Cửa sổ đáp án KIS/Q&A rộng hơn ta tưởng rất nhiều** — ngắn nhất ~4 giây,
   điển hình ~1 phút, chặn trên **5 phút** (`1:29:30`, `1:31:14`). Nỗi lo lệch 1
   frame ở KIS/Q&A là **vô nghĩa**. Rủi ro frame chỉ còn ở TRAKE.
3. **Tool trả phí và API ngoài được phép dùng** (`55:44`). Ràng buộc "cấm LLM/API
   ngoài" mà đội tự đặt **không phải luật BTC**. Xem §5.1 — cần quyết lại.
4. **Human-in-the-loop được phép, và giải pháp tự động hoàn toàn *không* phải
   đích nhắm** (`1:11:18`, `1:15:15`). Sửa tay câu truy vấn, tự xem video rồi
   xếp lại thứ tự — đều hợp lệ.
5. **Ground truth KHÔNG bị giới hạn trong lưới keyframe BTC phát** (`1:33:35`).
   Đáp án có thể nằm giữa hai keyframe; có dạng câu (đếm số lượng, camera lia)
   mà một keyframe **không thể** trả lời được. Đây là tin xấu cho recall.
6. **Điểm ba đợt cộng dồn**, không loại dần (`1:17:01`, `1:19:49`). Đợt 1 nhẹ
   nhất (~20–25 câu, chủ yếu KIS) và mang tính làm quen.

---

## 2. Bảng đối chiếu — 12 câu hỏi của đội

| # | Câu | Trạng thái | Trả lời ngắn |
|---|---|---|---|
| P0-1 | Nền tảng nộp | ✅ **Đã trả lời** | **Không phải Codabench.** Hệ thống riêng của BTC. Tài khoản gửi email nhóm trưởng, chậm nhất **thứ ba 18/8** |
| P0-2 | Lượt cuối / tốt nhất | ❌ **Chưa** | Không ai hỏi. Vẫn phải mặc định `Force_Last` |
| P0-3 | Nộp sai mất gì | ⚠️ **Một phần** | Không nói về hạn mức. Nhưng BTC **chấm lại tay** cho lỗi cú pháp (`2:12:32`) |
| P0-4 | Có lượt thử không | ✅ **Đã trả lời** | Có. Mở cùng lúc với tài khoản, chậm nhất **18/8**. Có **validator** BTC phát |
| P1-1 | Frame hay thời gian | ✅ **Đã trả lời** | Frame (sơ tuyển **chỉ** frame). Đếm từ **1**, theo **PTS**. **±1 vẫn đúng** |
| P1-2 | Công thức `frame_idx` | ✅ **Đã trả lời** | `int(pts_time × fps)` — BTC xác nhận "đúng" (`1:17:31`). Cả hai quy ước đều nhận |
| P1-3 | Dung sai `[s,e]` | ✅ **Đã trả lời** | Tính bằng **cả frame và giây**. KIS/Q&A: 4 s → 5 phút. TRAKE <10 frame là *điển hình*, **không phải trần** |
| P1-4 | Ví dụ GT thật | ❌ **Chưa** | Không cho trong buổi. GT chỉ phát **sau sơ tuyển**, qua GVHD + ký cam kết (`1:31:38`) |
| P2-1 | Số câu mỗi đợt | ✅ **Đã trả lời** | 25 → 30 → 35 giữ nguyên nếu không đổi (`2:07:28`). **Đợt 1: 20–25 câu**, ~15 KIS / 4 Q&A / 1 TRAKE |
| P2-2 | Định dạng file | ⚠️ **Một phần** | Zip chứa `submission/`, CSV, **không** `.mp4`, UTF-8. Tên file **phải khớp tên file đề**. Chưa xác nhận ≤100 dòng / không header |
| P2-3 | Batch 2 | ✅ **Đã trả lời** | **Không kịp đợt 1.** Đợt 1 chạy **B1**. Batch 2 dùng cho đợt 2–3: **giao thông + thể thao** |
| P2-4 | Q&A chấm ngữ nghĩa | ✅ **Đã trả lời** | **LLM chấm trước, người đọc lại sau.** Đáp án thường là **tên riêng hoặc con số** |

---

## 3. Chi tiết từng câu đã có trả lời

### P0-1 — Nền tảng nộp bài

> `38:08` — "hệ thống [Codabench] … sẽ thi trên một cái hệ thống của ban giám
> khảo để mà trong cái quá trình các bạn nộp bài nó không có bị ảnh hưởng bởi
> bên thứ ba"
>
> `41:06` — "năm rồi thì chúng ta thi trên cái hệ thống là [Codabench] nên là nó
> có một vài cái trường hợp mà ban tổ chức không thể nào kịp kiểm soát được về
> cái performance của hệ thống"
>
> `38:34` — "hệ thống thi và tài khoản này gửi cho các bạn thử thì sẽ gửi cho
> các bạn muộn nhất vào thứ ba. Chắc là ngày mai"
>
> `1:28:03` — "tài khoản thi thử sẽ được gửi qua email của cái bạn nhóm trưởng"

**Chốt:** 2026 **rời khỏi Codabench**, chạy trên hệ thống riêng của BTC.

**Hành động:**
- Adapter `codabench_2025_reference` trong `submission_strategy.md` §4 **không
  còn là đường chính** — hạ xuống mức tham khảo định dạng, không phải nền tảng.
- Ghi chú cho memory `aic-official-rules-sources`: mẹo đọc `codabench.org/api/`
  vẫn dùng được cho **thể lệ 2025**, nhưng **sẽ không có** competition 2026 ở đó.
- Cắt một người canh email nhóm trưởng 17–18/8. Rủi ro P0-1 ở §8 `KeHoach_14_16_8`
  hạ từ **Cao** xuống **Trung bình** — nhưng chỉ đóng hẳn khi tài khoản về tay.

### P0-4 — Lượt nộp thử + validator

> `44:00` — "tuần sau sẽ bắt đầu mở cho các bạn nộp thử nghiệm"
>
> `1:20:00` — "có vòng chấm thử trước vòng sơ tuyển đầu tiên không? À có vòng
> chấm thử."
>
> `1:35:23` — "sẽ gửi cho các bạn một cái input validator hoặc là cái submission
> validator cho các bạn là kiểm tra xem là cái file của bạn nộp đúng hay không"
>
> `2:11:09` — "trễ nhất vào ngày thứ ba … là lúc đó mở luôn cái thi thử luôn và
> cung cấp tài khoản"

**Hành động:** giữ nguyên kế hoạch T4 (diễn tập nộp bài). Khi có validator BTC:
chạy **cả hai** — validator BTC và `scripts/validate_submission.py` — trên cùng
một gói. Chỗ nào hai bên bất đồng là chỗ ta hiểu sai định dạng, sửa
`validate_submission.py` theo BTC.

**Vẫn phải làm dù BTC dễ tính:** cố tình nộp thử một file TRAKE sai số `frame_id`
để tự trả lời P0-3 bằng thực nghiệm (kế hoạch cũ, không đổi).

### P1-1 + P1-2 — Quy ước frame ★ câu quan trọng nhất, đã được trả lời

Bốn mảnh ghép, xếp theo thứ tự chúng xuất hiện:

> `47:51` — "các bạn kiểm tra cái frame hiện tại bằng cách là bấm Ctrl+G … thì
> đây nó sẽ cho các bạn thông tin là cái frame hiện tại là frame bao nhiêu"
> (BTC demo bằng **Media Player Classic**, `47:31`)
>
> `50:03` — "frame đầu tiên là tính từ frame 0 hay frame 1 thì **chúng ta sẽ
> tính từ frame 1**"
>
> `51:11` — "nếu frame thì đánh số theo cùng hệ thống hay chỉ số frame thật của
> decoder thì frame chúng ta sẽ tính bằng cái **presentation time** … cái thứ tự
> mà frame của decoder nó trả ra thì nó khác với cái thứ tự khi mà nó hiện lên"
>
> `1:17:31` — (đội nào đó hỏi đúng công thức `int(pts_time × fps)`) — "cái phần
> map keyframe với lại cái tính bằng hàm int rồi PTS time nhân FPS á thì **đúng**"

Và mảnh quyết định — BTC **tự nêu** chuyện lệch 1 mà không cần ai hỏi:

> `1:04:07` — "năm rồi thì cái dữ liệu đó có tiền xử lý lại một lần để cho nó
> đồng bộ với cái [ground truth] … năm rồi giải quyết bằng cách là sửa lại cái
> script chấm thôi. **Nếu các bạn sai lệch khoảng 1 á thì vẫn cho các bạn đúng**"
>
> `1:18:50` — "cái đoạn đó tính bằng cái hàm này hoặc là có thể là **cộng thêm
> một** do cái frame index … cái thông tin này không có được đưa từ đầu á nên là
> **các bạn nộp cả hai đều sẽ được cho là đúng**"

**Chốt — trả lời trực tiếp bảng quyết định ở `btc_questions_2026-08-16.md` §P1-1:**
rơi vào ô *"Theo cột `frame_idx`"* **cộng thêm** một dung sai ±1 mà bảng đó chưa
lường tới. **Không đổi gì. B4 đóng.**

**Hành động:**
- `frame_index_mode` giữ mặc định `"btc"`. Cờ `decoded` **không bật**, giữ lại
  như đường thoát nếu văn bản chính thức nói khác.
- Cập nhật `Plan32GB_5Tasks_Working_State.md` §4b: B4 `FAIL` → `CLOSED`.
- Bằng chứng Phụ lục A vẫn đúng và vẫn có giá trị — nó chứng minh dữ liệu BTC
  tự mâu thuẫn. Chỉ có **hệ quả điểm số** là bị vô hiệu hoá bởi dung sai ±1.

⚠️ **Điểm còn hở:** dung sai ±1 là **lời nói**, mô tả *"năm rồi"*. Phải hỏi lại
để có văn bản 2026 — xem §5.2.

### P1-3 — Độ rộng cửa sổ đáp án

> `50:22` — "khoảng đáp án đúng được tính bằng frame hay bằng giây thì nó sẽ
> được tính **bằng frame và bằng giây luôn**. Tuy nhiên là nếu các bạn xem bằng
> frame thì nó sẽ đúng hơn"
>
> `1:06:38` — "vòng chung kết … cho phép các bạn nộp bằng frame và là
> millisecond luôn … nhưng mà để cái **vòng sơ tuyển** dễ á thì **chỉ giới hạn
> bằng frame thôi**, không có cho các bạn nộp bằng millisecond"

**TRAKE** (`52:19`):
> "thường điển hình là dưới 10 frame thì đó là **giá trị điển hình** … chứ nó
> **không phải là cam kết trần**" — lấy từ nội dung truy vấn năm rồi. Ví dụ:
> khoảnh khắc chân vận động viên rời mặt đất ≈ **3 frame**.

**KIS / Q&A** (`53:06`, `1:29:30`, `1:30:59`, `1:31:14`):
> "ngắn nhất thì khoảng 5 giây và dài nhất thì có những video nó khoảng 2 phút
> 3 phút … khoảng vài trăm frame đến vài ngàn frame"
>
> "để một con số an toàn cho ban tổ chức thì chắc là **5 phút** … nếu các bạn
> cần chặn trên cho cái hệ thống của các bạn thì các bạn có thể để là 5 phút"
>
> "thực tế thì cái mô tả sẽ nằm đâu đó khoảng 1 phút … ngắn nhất thì khoảng 10
> giây hoặc là **4 giây** tuỳ trường hợp"

Lý do có cửa sổ 5 phút (`1:30:27`): mô tả có thể trải trên hai đoạn đầu–cuối của
một bản tin, **đoạn giữa không liên quan vẫn nằm trong khoảng đúng**.

**Hành động:**
- Bỏ giả định cửa sổ KIS hẹp cỡ `[500, 510]`. Khoảng cách trung vị 2,16 giây
  giữa hai keyframe BTC phát **không còn là vấn đề cho KIS/Q&A** — lập luận
  "buộc phải giải mã ở tốc độ khung hình gốc" trong §P1-3 tài liệu câu hỏi
  **không còn đúng cho KIS/Q&A**. Nó vẫn đúng cho TRAKE và cho §4.3 dưới đây.
- Chặn trên 5 phút là số dùng được cho mọi logic gom cụm theo thời gian.

### P2-1 — Số câu và cơ cấu

> `2:07:28` — "năm rồi … câu hỏi của từng vòng á là **25, 30 và 35**. Năm nay
> thì nếu không có thay đổi gì thì vẫn sẽ như vậy"
>
> `58:03` — "đợt đầu chúng ta có khoảng 20 câu … có thể là 20 hoặc 25 câu …
> chưa tới bữa đó, tuỳ theo thời gian thì ban tổ chức sẽ cân đối lại"
>
> `58:31` — "đa số là sẽ theo KIS, ví dụ là **15 câu KIS, 4 câu Q&A và 1 câu
> TRAKE**"
>
> `57:24` — "mình sẽ thi luôn cả ba loại query trong từng vòng luôn"
>
> `58:42` — "qua những cái đợt sau á thì tỉ lệ của những câu hỏi Q&A và TRAKE nó
> nhiều hơn"

**Cách tính điểm chọn vào chung kết** (`1:17:01`, `1:19:49`):
> "kết quả để chọn các bạn vào vòng chung kết á thì dựa trên kết quả của **cả ba
> đợt và tính tổng**" · "thi hết ba đợt rồi mình tổng lại kết quả chứ không phải
> là thi lại loại dần"

**Hành động:** ngân sách thời gian đêm 21/8 tính trên **25 câu** (biên an toàn),
không phải 20. Cơ cấu ~15/4/1 nghĩa là **TRAKE gần như không ảnh hưởng đợt 1** —
1/20 câu. Ưu tiên KIS đúng như hiện tại.

### P2-2 — Định dạng nộp bài (phần đã xác nhận)

> `43:22` — "các bạn chỉ nộp một cái file zip … chứa đáp án … tạo một cái file
> submission … cấu trúc thư mục bên trong … tất cả trong là những file CSV"
>
> `2:08:10` — "tên của video chỉ cần nộp là video abc thôi hay phải chấm mp4 á
> thì là **không cần**"
>
> `42:39` — "các bạn sẽ nộp một cái đáp án trên một dòng … video là tên là gì,
> frame thứ bao nhiêu"
>
> `2:11:31` — "ban tổ chức cung cấp một cái file query, file query đó nằm trong
> file `.txt` … thì các bạn phải nộp cái đáp án trong là `query-1-kis.csv` … nó
> là một cái **pair tương ứng**"
>
> `2:12:06` — "ba đợt 1-2-3 thì nó sẽ có cái **tiền tố** … năm rồi là `pack1`
> … nên là các bạn chủ yếu là sẽ **so cái tên của cái file CSV này với cái tên
> của cái file truy vấn**"

**Lỗi encoding — cảnh báo lặp lại hai lần** (`44:09`, `2:13:18`):
> "có những bạn bị lỗi về encoding tức là UTF-8 with BOM … khi các bạn lưu bằng
> cái file Excel xong rồi bạn export ra cái CSV nó sẽ có cái encoding khác chứ
> không phải là UTF-8"

**Độ khoan dung** (`2:12:32`):
> "các bạn sai cú pháp á … ban tổ chức vẫn có chấm trước, chấm lại cho các bạn
> luôn … mình sẽ không chấp mấy cái việc kỹ thuật nhỏ như vậy"

**Hành động:**
- Thêm vào `scripts/validate_submission.py` một cổng **so tên file**: mỗi
  `.csv` sinh ra phải khớp 1-1 với tên file `.txt` đề BTC phát, **kể cả tiền tố
  đợt**. Đây là lỗi năm rồi có đội mắc, và ta chưa kiểm.
- Khẳng định lại UTF-8 **không BOM** trong test đóng gói.
- **Không** dựa vào việc BTC dễ tính. Nó là lưới an toàn, không phải hợp đồng.

### P2-3 — Batch 2

> `1:14:23` — "từ giờ đến chung kết chúng ta sẽ có một cái **batch 2** với lại
> một cái batch cho **chung kết** nữa. Batch 2 cho vòng sơ tuyển **đợt hai và
> đợt ba**"
>
> `41:51` — "batch 2 … **đa số là dữ liệu về giao thông và dữ liệu về thể
> thao**, và sẽ **giới hạn cho các bạn một tập nội dung câu hỏi** mà có thể sẽ
> ra để cho các bạn tập trung vào cái phần đó hơn"
>
> `38:51`, `59:09`, `1:21:37` — đợt 1 và cho tới thứ sáu 21/8 **chỉ dùng B1**

**Hành động:** rủi ro "batch 2 về sát ngày" ở §8 `KeHoach_14_16_8` **đóng cho đợt
1**. Chuyển thành việc chuẩn bị cho 28/8: pipeline phải ingest batch mới trong
vài giờ, và **tập nội dung câu hỏi bị giới hạn** là món quà — giao thông + thể
thao gợi ý rất mạnh về loại đặc trưng cần chuẩn bị (đếm phương tiện, biển số,
theo vết đối tượng, khoảnh khắc thể thao → TRAKE).

### P2-4 — Q&A chấm ngữ nghĩa

> `1:07:10` — "việc mà so khớp về mặt ngữ nghĩa của Q&A thì sẽ do một cái **mô
> hình LLM** đảm nhận … nhưng mà thường thì cái đáp án của cái phần Q&A sẽ là
> một cái **tên riêng** hoặc là một cái **thông tin về số lượng** nên là có thể
> chấm được mấy cái phần đó khá là tốt"
>
> `1:07:44` — "LLM chỉ là cái phần ban đầu thôi. Và sau đó thì ban tổ chức vẫn
> **đọc lại cái danh sách đáp án**"

**Hành động:** chuỗi `answer` sinh ra phải **ngắn** — đúng một tên riêng hoặc
một con số. Không viết câu giải thích. Câu dài không tăng cơ hội khớp mà tăng
cơ hội LLM chấm thấy mâu thuẫn.

---

## 4. Thông tin mới — không nằm trong bộ câu hỏi, nhưng đổi việc phải làm

### 4.1 Tool trả phí và tri thức ngoài đều hợp lệ ★

> `55:44` — "có được dùng các tool trả phí trong pipeline được không? Thì câu
> trả lời ở đây là **có, các bạn được phép dùng** … cũng không giới hạn việc là
> các bạn sử dụng tool có trả phí trong cái giải pháp của các bạn … mình đã
> không có đồng bộ về cấu hình máy mà các bạn sử dụng … nên là cái phần đó cũng
> không giới hạn và **ban tổ chức cũng không có kiểm soát được**"
>
> `54:29` — (câu hỏi có thể cần tri thức ngoài video, ví dụ *"tổng thống Mỹ"* →
> *Donald Trump*) — "các bạn có thể là dùng một cái công cụ search bên ngoài để
> search qua bên thứ ba là search Google ra được cái thông tin đó. Sau đó bạn
> lấy thông tin đó bạn đưa vào trong hệ thống của bạn, bạn query ra cái đáp án
> thì cái đó **vẫn hợp lệ**"
>
> `1:08:23` — "cuộc thi chúng ta **không có giới hạn gì về mặt kỹ thuật**. Các
> bạn dùng bất kỳ cái gì để mà khai thác được cái thông tin từ dữ liệu"

Kèm một điều kiện, và một cảnh báo về động cơ:

> `55:08` — "các bạn phải chỉ ra được đúng là cái đoạn video đó là đoạn video
> nào … phải tìm ngược lại cái minh chứng cho câu trả lời đó trong kho dữ liệu"
>
> `56:26` — "cuộc thi nhằm mục đích là cho các bạn có cơ hội để trải nghiệm về
> cách mà mình phát triển một giải pháp về AI … nếu các bạn muốn đóng góp một
> giải pháp mới thì nó sẽ ra được một bài báo trong kỷ yếu"

**Đây là mâu thuẫn với ràng buộc nội bộ của đội** ("vòng chung kết cấm LLM/API
ngoài"). Ràng buộc đó **không có trong lời BTC**. Xem §5.1 — cần quyết.

### 4.2 Human-in-the-loop là thiết kế được kỳ vọng, không phải lách luật ★

> `1:11:24` — "cuộc thi có cho human-in-the-loop không? À **có**" … "kết quả các
> bạn nộp lên là một cái kết quả có sự can thiệp của chính các bạn vào trong đó
> chứ **không nhất thiết phải là từ cái mô hình AI**"
>
> `1:15:24` — "có những đội là lấy cái file input ban tổ chức đưa vào hệ thống
> ra luôn cái đáp án thì cái đó là giải pháp tự động hoàn toàn. Tuy nhiên là
> **cuộc thi không có hướng đến một cái giải pháp tự động hoàn toàn**. Các bạn
> hoàn toàn có thể nhận cái input sau đó paraphrase lại bằng một cái mô hình
> hoặc … bằng cách tư duy của các bạn, các bạn viết lại cái câu truy vấn đó"
>
> `1:10:02` — "hệ thống của cuộc thi hướng đến là một cái hệ thống tương tác
> người và máy"
>
> `1:12:07` — nhưng: "các bạn sẽ **không có đủ thời gian** để xem hết tất cả và
> sắp xếp thủ công lại"

**Hành động:** `auto_submit=false` mặc định trong `submission_strategy.md` §5 là
đúng hướng. Việc đáng đầu tư nhất không phải là tự động hoá nốt chặng cuối, mà
là **rút ngắn thời gian một người duyệt 100 ứng viên**. Đó cũng chính là chỗ
18/25 câu blind r1 chết — người chấm đã xem 321/321 điểm ứng viên và không có
đáp án nào trong đó.

### 4.3 Ground truth không nằm trong lưới keyframe BTC phát ★

> `1:33:35` — (hỏi thẳng: GT lấy từ lưới keyframe BTC hay từ frame thực tế trích
> từ video?) — "**keyframe chỉ là cung cấp một cái dạng giải pháp mẫu thôi. Cái
> đáp án có thể là nằm giữa hai frame**"
>
> `1:34:07` — "những bài toán về đếm số lượng … cái cảnh đó là một cái camera nó
> quay ngang qua nên … một cái frame thì không thể nào đếm được hết"
>
> `1:34:22` — ví dụ thật: *"một em bé được bế bởi bốn người liên tiếp trong một
> đoạn bản tin"* — "nếu bạn dựa trên keyframe thì có thể là trên keyframe chỉ có
> ba người bế em bé đó thôi nên **sẽ không đảm bảo hoàn toàn**"
>
> `49:44` — "có những nhóm sẽ cảm thấy là cái keyframe ban tổ chức đưa cho các
> bạn không có đủ á thì các bạn **extract thêm**"
>
> `48:54` — "cái keyframe mà ban tổ chức gửi cho các bạn á là nó chỉ có khoảng
> **một hoặc hai keyframe** nằm trong đoạn đó thôi"

**Hành động:** đây là giả thuyết đáng giá cho **nút thắt recall 6/25**. Lưới
177.321 keyframe có thể đơn giản là **không chứa** cảnh cần tìm ở một số câu.
Kiểm rẻ nhất: lấy 3–5 câu `negative_verified` trong 18 câu chết, giải mã video
tương ứng dày hơn (ví dụ 2 fps) quanh vùng ứng viên tốt nhất, xem đáp án có
xuất hiện ở frame **không** thuộc lưới keyframe không. Việc này chạy được trên
máy 32GB (có `D:/AIC_Videos`, 873 video).

### 4.4 Mọi frame nộp lên đều được người xem lại bằng mắt ★

> `1:04:48` — "khi các bạn nộp bài lên á … ban tổ chức sẽ **extract cái frame đó
> ra và xem xét xem là cái đoạn video đó có đúng với cái mô tả hay không**"
>
> `1:05:03` — "sẽ có những trường hợp cái frame bạn extract ra là cái frame nó
> bị **mờ** đi … tức là nó là **chuyển cảnh** giữa hai [cảnh] thì sẽ có trường
> hợp là xem xét xem cái đoạn đó có được chấp nhận hay không"
>
> `1:05:20` — "các bạn có một cái đoạn khoảng 500 frame đi, bạn hoàn toàn có thể
> chọn một cái frame nằm ở **chính giữa** … mà các bạn không chọn, hoặc các bạn
> chọn ngay **ngoài rìa** … thì có thể là cái frame nó sẽ **không được tính**"

**Hành động — quy tắc mới cho `aic_pack_submission.py`:** khi đã chọn được shot,
**nộp frame ở giữa shot, không nộp frame ở biên shot**. Frame mờ / frame chuyển
cảnh là rủi ro bị loại **dù tìm đúng đoạn**. Đây là điểm mất miễn phí, sửa bằng
vài dòng.

### 4.5 Q&A có thể phụ thuộc âm thanh

> `1:08:44` — "câu hỏi của mình là Q&A thôi chứ không phải là VQA nên là cái Q&A
> này có thể là nó **phụ thuộc vào audio** chứ không hẳn là cái visual"
>
> `54:05` — "cái mô tả của query là mô tả đoạn video đó. Có thể mô tả **âm
> thanh**, có thể là mô tả những **yếu tố bên ngoài** luôn"
>
> `45:01` — "có thể là hỏi những bài toán về **nhận dạng chữ**, đồ vật, hoặc là
> sự kiện, một chuỗi sự kiện liên tiếp. Có thể là bài toán về **tracking**"

**Hành động:** kênh ASR hiện chỉ phủ ~15 video mẫu. Với cơ cấu đợt 1 (4 câu
Q&A / 20), đây là **~20% số câu** có thể cần audio. Cần đánh giá lại độ ưu tiên
của việc chạy ASR toàn kho — nhưng **sau** khi kiểm §4.3, vì §4.3 chạm nhiều câu
hơn.

### 4.6 Vận hành, xếp hạng, và những thứ vặt

| Mốc | Nội dung |
|---|---|
| `1:20:05` | **Giấu 50% điểm giữ nguyên như năm ngoái.** Bảng điểm live chỉ là một nửa → §6 `submission_strategy.md` vẫn đúng, không đổi fusion weight theo public score |
| `1:02:48` | Query sơ tuyển **tiếng Việt**; chung kết **song ngữ Anh + Việt** |
| `1:14:41`, `1:27:45` | Input = **một file `.txt` cho một truy vấn**, BTC gửi một danh sách file |
| `59:15`–`1:00:45` | **UI/UX không bắt buộc và không nằm trong xét giải chính.** CLI/API thuần vẫn hợp lệ. Ý tưởng swap đội chấm UX năm rồi đã bỏ vì quá đông |
| `1:00:49`–`1:02:26` | Danh sách vào chung kết **phụ thuộc sức chứa nơi tổ chức**. Năm rồi ~60 đội cả hai bảng; **top 30 bảng A chắc chắn vào**. Có đội được **mời** thêm, có đội bị loại do vi phạm quy chế |
| `1:13:21`–`1:14:08` | Điểm sơ tuyển **chỉ để lọc đầu vào**. Chung kết ép **thời gian mỗi truy vấn** chặt hơn nhiều — đội xếp thấp ở sơ tuyển vẫn có thể cao ở chung kết |
| `1:19:19` | **FPS là duy nhất cho mỗi video**, nằm trong encoding. Không có video biến thiên fps → giả định `fps` hằng số trong `KeyframeMap` là đúng |
| `1:25:29`–`1:27:00` | **Đề có thể sai** (~1–2 câu/đợt): mô tả màu, hoặc câu đếm mơ hồ (thủ môn có tính là cầu thủ?). **Cả hai đáp án đều được cho đúng** |
| `1:05:52` | ~1/30 câu có đáp án **không duy nhất** — tìm ra đoạn khác cũng khớp mô tả vẫn được tính điểm |
| `1:31:38` | GT phát **sau sơ tuyển**, chỉ qua **giáo viên hướng dẫn** + ký cam kết chỉ dùng viết paper |
| `1:47:52`–`1:59:16` | Baseline BTC = **FiftyOne** notebook + video hướng dẫn, phát qua **Google Drive** trong ngày. Cần **Python ≤ 3.13** (3.14 chưa được hỗ trợ) và **Docker** cho phần vector DB. Colab: `https://colab.research.google.com/drive/1kwhlNPBSVL5gVqt2YV5iazGgfHD-dqJz` — link Drive gốc **vẫn đang được cập nhật**, kiểm lại bản mới trước khi đọc |
| `2:03:13`–`2:06:34` | BTC gợi ý tham khảo **Weaviate**, và các hệ thống **VBS / Lifelog Search Challenge** các năm trước |
| `1:34:56` | "nếu các bạn dựa vào **video** thì có thể nó sẽ đúng nhất" |

---

## 5. Còn treo — phải hỏi tiếp

### 5.1 Câu hỏi cho chính đội, không phải cho BTC ★

Ràng buộc nội bộ **"vòng chung kết cấm LLM/API ngoài, mọi thứ phải self-host"**
là quyết định của đội ngày 5/8, **không phải luật BTC**. BTC nói ngược lại
(`55:44`, `1:08:23`). Cần quyết lại có mở không, vì nó đổi hẳn thiết kế khối
hiểu truy vấn.

**Nhưng đừng vội bỏ ràng buộc:** cái BTC trả lời là *luật cho phép*. Cái chưa ai
trả lời là **mạng ở địa điểm thi chung kết** — chung kết thi tại chỗ, ép thời
gian mỗi câu (`1:14:00`). Một pipeline phụ thuộc API ngoài mà hội trường không
có mạng ổn định là **hỏng toàn tập**, dù hợp lệ về luật.

→ Đưa "địa điểm chung kết có mạng cho thí sinh không?" thành câu hỏi mới.

### 5.2 Câu hỏi gửi BTC bằng văn bản

| # | Câu | Vì sao còn cần |
|---|---|---|
| **P0-2** | Lượt cuối hay lượt tốt nhất? Tối đa mấy lượt/đợt? Cửa sổ nộp mở bao lâu? | **Không ai hỏi trong buổi.** Vẫn là rủi ro `Cao` — nộp thêm một bản có thể xoá bài tốt |
| **P0-3** | Lượt nộp bị hệ thống từ chối có trừ vào hạn mức không? | Chưa trả lời. Việc BTC chấm lại tay không thay được câu này |
| **P1-1b** | Dung sai ±1 frame có được ghi trong **văn bản 2026** không? | `1:04:07` mô tả *"năm rồi"*. Ta đang đóng B4 dựa trên một câu nói về mùa trước |
| **P2-2b** | ≤100 dòng/file, không header, phân cách dấu phẩy — 2026 còn đúng? | Không được nhắc trong buổi. Chờ file chính thức "ngày mai" |
| **P2-2c** | Tên file zip và tiền tố đợt chính xác là gì? | `2:12:06` mô tả bằng miệng, ASR không rõ (`pack1` hay `query1`) |
| **MỚI-1** | Địa điểm chung kết có mạng internet cho thí sinh không? | §5.1 |
| **MỚI-2** | Batch 2 công bố ngày nào, dung lượng bao nhiêu? | Chỉ biết "dùng cho đợt 2–3", không có ngày |
| ~~P1-4~~ | ~~Xin một dòng GT thật~~ | **Rút.** BTC đã nói GT chỉ phát sau sơ tuyển qua GVHD + cam kết (`1:31:38`). Hỏi lại là mất thiện chí. Và P1-1 đã được trả lời nên P1-4 hết giá trị |

---

## 6. Việc phải làm, theo thứ tự

| # | Việc | Máy | Giờ | Trạng thái |
|---|---|---|---:|---|
| 1 | Canh email nhóm trưởng 17–18/8, đăng ký tài khoản ngay khi có | người | — | ⏳ chặn mọi thứ khác |
| 2 | Đóng B4 trong working-state, giữ `frame_index_mode="btc"` | 4GB | 0,2 | ✅ **xong** 17/8 |
| 3 | Cổng so tên file CSV ↔ tên file đề | 4GB | 0,5 | ✅ **xong** — `--query-files`, xem §7.1 |
| 4 | Đẩy frame ra khỏi biên shot khi đóng gói | 4GB | 0,5 | ✅ **xong** — `aic_center_in_shot.py`, xem §7.2 |
| 5 | Kiểm giả thuyết §4.3 trên 3–5 câu `negative_verified` | **32GB** | 2–3 | ⏳ giao máy 32GB — `Brief_May32GB_17_21_8_2026.md` §A2 |
| 6 | Chạy validator BTC + validator ta trên cùng gói, đối chiếu | 4GB | 0,5 | ⏳ chờ BTC phát |
| 7 | Gửi văn bản 7 câu ở §5.2 | người | 0,5 | ⏳ P0-2 vẫn là rủi ro `Cao` |
| 8 | Lấy notebook FiftyOne trên Drive, đọc phần vector DB | bất kỳ | 1 | ⏳ giao máy 32GB — §A5, link Colab ở §4.6 |

Brief giao việc cho máy 32GB từ 17/8 tới đợt 1: **`docs/Reports/Round1/Brief_May32GB_17_21_8_2026.md`**.
Nó thay phần phân công máy 32GB trong `KeHoach_14_16_8_2026.md` §4, và giải thích
vì sao §4.3 (việc 5) được xếp **trên** việc dựng arm thứ tư.

**Không làm:** bật `frame_index_mode=decoded`; viết lại quy ước `frame_id`; đổi
sang FiftyOne làm hệ thống chính; tối ưu cho TRAKE trước đợt 1 (1/20 câu).

**Quyết định đã chốt (17/8, Leader):** mở dùng tool trả phí / API ngoài **cho
vòng sơ tuyển**, **giữ cấm ở vòng chung kết**. Lý do giữ cấm: sơ tuyển nộp file
offline nên API ngoài an toàn tuyệt đối về hạ tầng, còn chung kết thi tại chỗ và
**chưa ai biết hội trường có mạng cho thí sinh không** (§5.1, câu MỚI-1). Hệ quả
kỹ thuật: khối hiểu truy vấn phải chạy được **cả hai chế độ**, và đường self-host
vẫn là đường mặc định — không được để nó mục.

---

## 7. Đã làm — 17/8/2026

### 7.1 `validate_submission.py --query-files` — cổng so tên file

Lỗ hổng thật, không phải phòng xa: `OFFICIAL_NAME_RE` neo đầu chuỗi
(`^query-<N>-<type>\.csv$`), mà BTC nói tên file **có tiền tố đợt** (`2:12:06`).
Một gói đặt tên **đúng** theo BTC như `pack1_query-1-kis.csv` sẽ bị validator của
ta báo INVALID — tức là công cụ bảo operator đi đổi cái tên do chính BTC đặt.

Cách sửa: khi truyền `--query-files <thư mục .txt BTC phát>`, **tên BTC là chuẩn**.
Gói phải chứa đúng tập `{stem}.csv`; thiếu một file → lỗi, thừa một file → lỗi;
kiểu câu đọc từ đuôi tên. Không truyền cờ thì hành vi **không đổi một byte**.

```bash
py scripts/validate_submission.py runs/pack_01/submission.zip --format official_zip --query-files data/btc_queries_round1/
```

7 test mới trong `tests/test_aic_official_submission.py`.

### 7.2 `scripts/aic_center_in_shot.py` — đẩy frame ra khỏi biên shot

Một bước **riêng, chạy trước** `aic_pack_submission.py` (packer khoá verdict theo
sha256 của file ranked nó nhận, nên không được sửa frame bên trong packer).

**Thiết kế đầu tiên sai, và số đo bắt được trước khi nó chạm vào gói nào.** Ý
tưởng ban đầu là dịch về **giữa shot**. Đo trên `runs/btc_real/fused.csv`:

| | dịch về giữa shot | đẩy 1 keyframe vào trong, chặn 2 s |
|---|---:|---:|
| số dòng dịch | 3.666 / 8.100 | **635 / 8.100** |
| trung vị | 3,68 s | **0,72 s** |
| p90 | 16,28 s | 1,76 s |
| **xa nhất** | **664 s** (11 phút) | **2,00 s** |
| vượt cửa sổ 4 s ngắn nhất | **48,2%** | **0%** |

Nguyên nhân: `shot_id` của ta suy ra từ cosine kề nhau, nên một cảnh tĩnh — người
dẫn bản tin, một tấm tít — gộp thành một "shot" dài hàng phút, và giữa của nó
cách rất xa frame mà retrieval thật sự khớp. **Sai từ thiết kế, không phải chưa
tinh chỉnh.**

Bản đang có: chỉ dịch keyframe **đầu và cuối** của shot, sang keyframe **kề bên
trong**, và chỉ khi tốn ≤ `--max-shift` giây (mặc định 2,0 s so với cửa sổ ngắn
nhất ~4 s). TRAKE **không bao giờ** bị đụng. Frame không phải keyframe BTC (người
tự giải mã chọn ở A4) **không bao giờ** bị đụng.

```bash
py scripts/aic_center_in_shot.py runs/fused.csv --manifest data/eval/query_manifest_btc.jsonl --out runs/fused_centered.csv --report runs/center_report.json
```

16 test trong `tests/test_aic_center_in_shot.py`. Cổng: `pytest -q` **895 passed,
1 skipped, 384 subtests**; `ruff check` + `ruff format --check` sạch.

**Chưa chứng minh được, và phải nói rõ:** không có bằng chứng nào nói 635 dòng
này *thật sự* đang bị BTC loại. Đây là hành động phòng ngừa dựa trên một câu BTC
nói, chi phí ~0,7 s dịch trong cửa sổ rộng ≥4 s. Nếu muốn biết chắc, cách duy
nhất là xem ảnh 635 frame đó — việc cần máy có kho keyframe.
