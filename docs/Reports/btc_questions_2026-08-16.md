# Câu hỏi BTC — buổi tập huấn 16/8/2026

> Soạn 14/8/2026. Thay thế và **gộp** bản nháp email chưa gửi
> `btc_email_questions_2026-08-09.md` (v4) — bản đó viết cho kênh email, bản này
> viết cho **buổi tập huấn nói trực tiếp**, nên đổi cách trình bày: mỗi câu kèm
> sẵn **ta làm gì với từng câu trả lời có thể**, để quyết được ngay tại chỗ chứ
> không phải về họp lại.
>
> Bằng chứng fps ở §Phụ lục A là **mới**, đo 14/8 trên toàn bộ 177.321 dòng.
> Nó mạnh hơn hẳn bằng chứng dùng trong bản 9/8, và **đính chính một câu sai**
> trong `Plan32GB_5Tasks_Working_State.md`.

---

## Cách dùng tài liệu này

Buổi tập huấn thường ngắn và đông đội hỏi. Đừng cố hỏi hết 12 câu bằng miệng.

| Nếu chỉ có… | Hỏi miệng | Phần còn lại |
|---|---|---|
| **3 phút** | P0-1, P0-2, P1-1 | gửi văn bản |
| **10 phút** | toàn bộ P0 + P1 | gửi P2 bằng văn bản |
| **hỏi được nhiều** | P0 → P1 → P2 | — |

**In tài liệu này ra, hoặc mở sẵn trên máy.** Khi BTC trả lời, ghi thẳng vào cột
"Trả lời BTC" của bảng ở §Ghi chép tại chỗ (cuối file) — kể cả khi câu trả lời
mơ hồ, ghi nguyên văn chữ họ dùng, đừng diễn giải lại.

**Nguyên tắc khi hỏi:** hỏi câu đóng, có thể trả lời bằng một từ. Câu mở
("BTC có lưu ý gì về…") sẽ nhận lại một câu chung chung không dùng được.

---

## P0 — Nộp bài. Không trả lời được thì mọi thứ khác vô nghĩa

Đây là nhóm quan trọng nhất và **chưa từng được hỏi**. Đội có thể có engine tốt
mà vẫn 0 điểm nếu sai ở đây.

### P0-1. Nộp bài ở đâu, đăng ký khi nào?

> **Hỏi:** "Vòng sơ tuyển 2026 nộp bài trên nền tảng nào? Nếu là Codabench thì
> link/ID cuộc thi là gì, và khi nào mở đăng ký?"

**Vì sao:** Tính đến 12/8, **chưa có competition AIC 2026 nào public trên
Codabench**. Đợt nộp đầu là 19g30 ngày 21/8 — còn 7 ngày. Không có tài khoản
trên nền tảng đúng thì không nộp được, bất kể engine mạnh cỡ nào.

**Làm gì với câu trả lời:**
- Có link → đăng ký **ngay trong buổi**, không đợi về.
- "Sẽ thông báo sau" → hỏi tiếp: *"thông báo qua kênh nào, và chậm nhất ngày nào?"*
  Ghi lại kênh đó, cắt cử một người theo dõi kênh đó hằng ngày tới 21/8.

### P0-2. Lượt cuối hay lượt tốt nhất được tính?

> **Hỏi:** "Trong một đợt nộp, nếu đội nộp nhiều lần thì BTC tính lượt **cuối
> cùng** hay lượt **điểm cao nhất**? Mỗi đợt được nộp tối đa mấy lần, và cửa sổ
> nộp mở trong bao lâu?"

**Vì sao:** 2025 dùng `Force_Last` — **lượt cuối được tính**, không phải lượt tốt
nhất. Nếu 2026 giữ luật này mà đội không biết, thì việc "nộp thêm một bản thử cho
chắc" sau khi đã có bài tốt sẽ **xoá mất bài tốt**. Đây là kiểu mất điểm không
liên quan gì tới chất lượng hệ thống.

**Làm gì với câu trả lời:**
- `Force_Last` → viết vào runbook vận hành đêm thi bằng chữ đỏ: **nộp bản tốt
  nhất SAU CÙNG**, và cấm nộp thêm sau đó.
- "Lượt tốt nhất" → được phép nộp thăm dò sớm, chiến thuật đổi hẳn.
- Không rõ → **mặc định hành xử như `Force_Last`** (giả định an toàn hơn).

### P0-3. Nộp sai định dạng thì mất gì?

> **Hỏi:** "Nếu một lượt nộp sai định dạng và bị hệ thống từ chối, lượt đó có bị
> trừ vào số lượt giới hạn của đợt không? Và nếu trong gói có **một** file TRAKE
> sai số lượng `frame_id`, thì hỏng **cả lượt** hay chỉ riêng câu đó nhận 0?"

**Vì sao:** 2025 **có** tính lượt nộp hỏng vào hạn mức. Vế thứ hai quyết định
mức độ thận trọng khi sinh file: nếu một file sai làm hỏng cả lượt thì phải
validate cực gắt trước khi nộp; nếu chỉ hỏng một câu thì chấp nhận rủi ro cục bộ
để nộp nhanh hơn.

### P0-4. Có lượt nộp thử không?

> **Hỏi:** "Trước đợt 1 có lượt nộp thử nghiệm miễn phí để đội kiểm định dạng
> không? Nếu có thì mở từ ngày nào?"

**Vì sao:** 2025 có (~10 lượt/ngày, khoảng 1 tuần trước đợt 1). Đây là chỗ duy
nhất để phát hiện lỗi định dạng mà không mất gì.

**Làm gì:** Có → dùng ngay, và **cố tình nộp một file TRAKE sai số `frame_id`**
để tự trả lời P0-3 bằng thực nghiệm thay vì bằng lời hứa.

---

## P1 — Quy ước frame. Câu hỏi đắt nhất về mặt kỹ thuật

Bốn câu này là bộ câu hỏi gốc của đội, sắp lại thứ tự và bổ sung bằng chứng mới.
**Hỏi theo đúng thứ tự dưới đây** — P1-1 mà được trả lời rõ thì P1-2 và P1-3 nhẹ
đi rất nhiều.

### P1-1. Chấm bằng số frame hay bằng thời gian? ★ câu quan trọng nhất nhóm này

> **Hỏi:** "Khi chấm, BTC so khớp bài nộp bằng **cột `frame_idx` tuyệt đối** (số
> nguyên đội ghi trong CSV), hay bằng **thời điểm thời gian** rồi hệ thống tự quy
> đổi ra frame?"

**Vì sao:** Toàn bộ quy ước nộp bài hiện tại của đội đúng hay sai phụ thuộc câu
này. Đội đang nộp **chính cột `frame_idx` mà BTC ship** trong `map-keyframes`.
Nhưng đo lại thì ảnh keyframe BTC phát cho cùng một `n` lại ứng với frame **muộn
hơn 1** so với con số trong cột đó (§Phụ lục A). Tức **dữ liệu BTC đang tự mâu
thuẫn với chính nó**, và chỉ BTC mới nói được bên nào là bên dùng để chấm.

**Làm gì với câu trả lời:**

| BTC trả lời | Đội làm gì |
|---|---|
| "Theo cột `frame_idx`" | **Không đổi gì.** Quy ước hiện tại đúng. B4 đóng. |
| "Theo thời gian" | Đổi sang nộp `round(pts_time × fps)`; sửa 22.922 dòng. Lệch 1 frame khi đó vô hại vì cửa sổ tính bằng giây. |
| "GT lấy từ decoder / PTS gốc" | Đổi sang `round(pts_time × fps)`. **Đây là trường hợp xấu nhất cho TRAKE** — cửa sổ hẹp, lệch 1 frame có thể trượt hẳn. |
| Không trả lời được | Giữ nguyên quy ước (đang nộp đúng cột BTC ship). Ghi nhận rủi ro tập trung ở TRAKE, không ở KIS. |

> **Chú ý khi nghe câu trả lời:** nếu BTC nói "theo frame" thì phải hỏi vặn thêm
> một câu — *"frame theo cột trong `map-keyframes`, hay frame thứ mấy khi giải
> mã video?"* Hai thứ đó đang **khác nhau 1 đơn vị** trên 12,93% số dòng. Nghe
> "theo frame" rồi gật là hiểu nhầm.

### P1-2. Cột `frame_idx` được sinh bằng công thức nào?

> **Hỏi:** "Cột `frame_idx` trong bộ `map-keyframes` BTC phát có phải được tính
> bằng `int(pts_time × fps)` không? Và bộ ground-truth dùng để chấm có được sinh
> bằng **cùng một hàm** đó không?"

**Vì sao:** Hai vế này có thể khác nhau — và **chính chỗ khác nhau đó là chỗ mất
điểm**. Đội đo được rằng cột BTC ship khớp `floor()` chứ không khớp `round()`,
và sai lệch **chỉ đi một chiều** (§Phụ lục A). Nếu GT được sinh bằng đường khác
(ví dụ đọc PTS gốc từ decoder) thì hai bên lệch nhau một cách hệ thống.

**Bằng chứng đưa ra khi hỏi** — dùng **cả hai** ví dụ, đừng chỉ đưa ví dụ 29,97:

| video | keyframe thứ | `pts_time` | `fps` | BTC ship | `pts × fps` |
|---|---:|---:|---:|---:|---:|
| `L25_V004` | 50 | 80,0800 | 29,97 | **2399** | 2399,9976 |
| `L21_V003` | 8 | 19,56 | **25,0** | **488** | **489,0** ← số nguyên đúng |

Ví dụ thứ hai quan trọng: nó chặn cách phản bác dễ nhất ("chỉ là chuyện fps NTSC
lẻ 29,97"). Ở **25 fps chẵn**, tích ra đúng số nguyên `489` mà BTC vẫn ship `488`.
Đây là lỗi biểu diễn số thực trong `int(19.56 * 25)` → `488.99999999999994` →
`488`, không liên quan gì tới NTSC.

### P1-3. Dung sai `[s, e]` tính bằng gì, và đánh số theo hệ nào?

> **Hỏi:** "Khoảng đáp án đúng `[s, e]` được tính bằng **frame** hay bằng
> **giây**? Và nếu bằng frame thì đánh số theo cùng hệ với cột `frame_idx` BTC
> phát, hay theo chỉ số frame thật của decoder?"
>
> **Hỏi tiếp (gộp từ bản nháp 9/8, chưa từng gửi):** "Tài liệu ghi TRAKE
> `[sⱼ, eⱼ]` *thường dưới 10 frame* — đó là **giá trị điển hình** hay **cam kết
> trần**? Còn **KIS và Q&A** thì độ rộng thực tế khoảng bao nhiêu? Tài liệu cho
> ví dụ KIS `[500, 510]` (11 frame) nhưng Q&A `[800, 900]` (101 frame) — chênh
> gần 10 lần, không rõ ví dụ nào tiêu biểu."

**Vì sao:** Nối tiếp P1-1. Nếu dung sai tính bằng **giây**, lệch 1 frame vô hại
hoàn toàn. Nếu tính bằng **frame tuyệt đối** — nhất là với TRAKE cửa sổ hẹp —
1 frame có thể là trượt hẳn. Vế KIS/Q&A quyết định chuyện khác và cũng quan
trọng: nếu cửa sổ hẹp như ví dụ KIS thì đội **buộc phải giải mã video ở tốc độ
khung hình gốc** thay vì dùng bộ keyframe thưa BTC phát — khoảng cách trung vị
giữa hai keyframe BTC phát là **2,16 giây**, tức ~54 frame ở 25 fps, rộng hơn cửa
sổ 11 frame rất nhiều. Đó là khác biệt về hạ tầng, cần biết **trước** đợt 1.

### P1-4. Xin một ví dụ ground-truth thật ★ câu đáng giá nhất nếu được cho

> **Hỏi:** "BTC cho đội xin **một** dòng ground-truth thật của một câu bất kỳ đã
> công bố, gồm đúng ba thứ: **tên video**, **con số `frame_idx` trong GT**, và
> **mốc thời gian tương ứng**. Một dòng là đủ."

**Vì sao:** Một ví dụ thật đóng luôn P1-1, P1-2 và P1-3 cùng lúc, không cần BTC
giải thích công thức. Tự suy luận từ dữ liệu công khai luôn có rủi ro đoán sai.

**Mẹo khi hỏi:** nhấn mạnh "**một dòng là đủ**" và "**câu đã công bố rồi**" — hạ
thấp chi phí trả lời và gỡ lo ngại lộ đề. Xin "ví dụ GT" chung chung dễ bị từ
chối; xin đúng ba trường của một câu cũ thì dễ được cho hơn nhiều.

---

## P2 — Vận hành đợt thi. Gửi bằng văn bản nếu hết giờ

### P2-1. Số câu mỗi đợt
> "Mỗi đợt có bao nhiêu câu? 2025 Bảng A là **25 → 30 → 35 tăng dần** qua 3 đợt.
> 2026 có theo mẫu tăng dần này không?"

Ảnh hưởng tới ngân sách thời gian đêm thi (số câu × latency mỗi câu).

### P2-2. Định dạng file — xác nhận 2025 còn đúng
> "Các quy tắc 2025 sau có giữ nguyên cho 2026 không: CSV không header, ≤100
> dòng, UTF-8, phân cách dấu phẩy; bắt buộc có thư mục `submission/` trong zip;
> tên video **không** có đuôi `.mp4`; tên file `query-<N>-<kis|qa|trake>.csv` với
> `N` lấy từ tên file đề BTC phát?"

Hỏi dạng "xác nhận có giữ nguyên không" **dễ được trả lời hơn nhiều** so với hỏi
trắng "định dạng là gì" — BTC chỉ cần gật hoặc nêu chỗ khác.

### P2-3. Dữ liệu batch 2
> "Tài liệu ghi batch 2 *dự kiến thông báo trong thời gian tới*. Có kịp công bố
> **trước** đợt 1 ngày 21/8 không? Nếu có, dung lượng và hình thức phát hành?"

Nếu batch 2 về sát ngày, toàn bộ pipeline embed phải chạy lại — cần biết sớm để
chuẩn bị máy, không phải để tối ưu.

### P2-4. Q&A chấm "ngữ nghĩa" thì ai quyết?
> "Tài liệu ghi đáp án Q&A khớp *về mặt ngữ nghĩa* chứ không phải khớp chuỗi
> chính xác. Việc đối chiếu đó do người chấm hay máy làm? Có danh sách đáp án
> chấp nhận được cho mỗi câu không?"

Quyết định độ dài và độ thận trọng của chuỗi answer đội sinh ra.

---

## Phụ lục A — Bằng chứng fps (đo 14/8/2026)

Đo trên toàn bộ **177.321 dòng / 873 video** của `data/map-keyframes-aic25-b1`,
dùng số học `Decimal` để không dính lỗi biểu diễn số thực.

### A.1 Sai lệch chỉ đi một chiều

| fps | dòng | `frame_idx − round(pts×fps)` | video có ≥1 dòng sai |
|---:|---:|---|---:|
| 25,0 | 149.599 | `−1`: **7.277** · `0`: 142.322 | **770** |
| 29,97 | 13.852 | `−1`: **11.808** · `0`: 2.044 | 30 |
| 30,0 | 13.828 | `−1`: **3.837** · `0`: 9.991 | 61 |
| 26,44 | 42 | `0`: 42 | 0 |
| **tổng** | **177.321** | **`−1`: 22.922 (12,93%)** | **861/873 (98,6%)** |

Delta chỉ nhận đúng hai giá trị: `0` và `−1`. **Không có `+1`, không có `−2`.**
Nhiễu đo thì phân bố đối xứng; cái này không phải nhiễu, là một lỗi lệch một chiều.

### A.2 Phần dư không bao giờ ở gần 0,5 — nên `round()` không phải phỏng đoán

Phân bố `frac(pts_time × fps)`:

| khoảng | số dòng | tỉ lệ |
|---|---:|---:|
| `[0,0 ; 0,1)` | 160.505 | **90,517%** |
| `[0,1 ; 0,2)` | 1.277 | 0,720% |
| `[0,2 ; 0,7)` | **0** | **0,000%** |
| `[0,7 ; 0,8)` | 20 | 0,011% |
| `[0,8 ; 0,9)` | 1.043 | 0,588% |
| `[0,9 ; 1,0)` | 14.476 | **8,164%** |

Lưỡng cực tuyệt đối, **không một dòng nào** rơi vào `[0,2 ; 0,7)`. Nghĩa là chỉ
số frame đúng khôi phục được **xác định**, không có dòng nào phải chọn may rủi.

### A.3 Kết luận đội tự rút ra được, không cần BTC

Cộng với kết quả kiểm parity trước đó (giải mã video thật, so với ảnh keyframe
BTC phát: offset `0×72, +1×47, +2×2, +3×1` — **toàn dương**):

> **Ảnh keyframe BTC phát nằm ở `round(pts_time × fps)`. Cột `frame_idx` BTC
> phát trỏ thấp hơn đúng 1 trên 22.922 dòng.**

Cái **chưa** biết, và **chỉ BTC trả lời được**: bộ GT dùng để chấm viết bằng cột
nào. Đó là toàn bộ nội dung câu P1-1.

### A.4 Đính chính một câu sai trong tài liệu nội bộ

`Plan32GB_5Tasks_Working_State.md:300` ghi: *"Ở 25 fps tích ra số nguyên nên
không lộ"*. **Sai.** Ở 25 fps lỗi **có** lộ — 7.277 dòng trên **770 video**, tức
nhóm fps bị ảnh hưởng **rộng nhất** về số video. Nguyên nhân là biểu diễn nhị
phân của số thực (`19.56 * 25` → `488.99999999999994`), không phải NTSC. Cùng một
lỗi `int()`, hai nguyên nhân khác nhau.

*Cách tái lập:* ba script `fps_probe*.py` trong scratchpad phiên 14/8, chạy bằng
`.venv/Scripts/python.exe`. Chỉ đọc `data/map-keyframes-aic25-b1`, không ghi gì.

---

## Ghi chép tại chỗ — ĐÃ ĐIỀN, từ bản ghi âm buổi 16/8

> Điền 17/8/2026 từ transcript buổi tập huấn 4 (phần Q&A, mốc `38:08`–`2:16:30`).
> **Trích dẫn đầy đủ, kèm mốc thời gian, ở
> `docs/Competition/tap_huan_buoi4_2026-08-16_giai_dap.md`.** Bảng này chỉ là
> mục lục. Nguồn là ASR tự động → cấp độ `TRAINER-VERBAL`, yếu hơn văn bản BTC.

| # | Câu | Trả lời BTC | Hành động chốt |
|---|---|---|---|
| P0-1 | Nền tảng nộp | **Không phải Codabench** — hệ thống riêng của BTC ("thi trên một cái hệ thống của ban giám khảo", `38:08`). Tài khoản qua email nhóm trưởng, chậm nhất **thứ ba 18/8** | Canh email 17–18/8. `codabench_2025_reference` hạ xuống mức tham khảo định dạng |
| P0-2 | Lượt cuối / tốt nhất | **KHÔNG ĐƯỢC HỎI** | Vẫn mặc định hành xử như `Force_Last`. Gửi văn bản |
| P0-3 | Sai định dạng mất gì | Không nói về hạn mức. Nhưng "các bạn sai cú pháp… ban tổ chức vẫn chấm lại cho các bạn luôn" (`2:12:32`) | Vẫn validate gắt. Gửi văn bản phần hạn mức |
| P0-4 | Có lượt thử không | **Có.** Mở cùng lúc với tài khoản, chậm nhất 18/8 (`2:11:09`). BTC phát **submission validator** (`1:35:23`) | Chạy validator BTC song song với `validate_submission.py`, đối chiếu |
| P1-1 | Frame hay thời gian | **Frame** (sơ tuyển chỉ frame, không millisecond — `1:06:45`). Đếm **từ 1** (`50:03`), theo **presentation time** (`51:11`). Và: "**sai lệch khoảng 1 vẫn cho các bạn đúng**" (`1:04:07`), "**nộp cả hai đều được cho là đúng**" (`1:18:50`) | **B4 ĐÓNG.** Giữ `frame_index_mode="btc"`, không bật `decoded` |
| P1-2 | Công thức `frame_idx` | Hỏi thẳng `int(pts_time × fps)` → "**đúng**" (`1:17:31`) | Khớp Phụ lục A. Không đổi gì |
| P1-3 | Dung sai `[s,e]` | "tính **bằng frame và bằng giây luôn**" (`50:22`). TRAKE <10 frame = **điển hình, không phải trần** (`52:19`). KIS/Q&A: ngắn nhất ~4 s, điển hình ~1 phút, **chặn trên 5 phút** (`1:29:30`) | Bỏ giả định cửa sổ KIS hẹp. Lo lệch 1 frame ở KIS/Q&A **hết ý nghĩa** |
| P1-4 | Ví dụ GT thật | Không cho. GT chỉ phát **sau sơ tuyển**, qua GVHD + ký cam kết viết paper (`1:31:38`) | **Rút câu này.** P1-1 đã trả lời nên nó hết giá trị |
| P2-1 | Số câu mỗi đợt | 25 → 30 → 35 giữ nguyên "nếu không có thay đổi gì" (`2:07:28`). **Đợt 1: 20–25 câu**, cơ cấu ~**15 KIS / 4 Q&A / 1 TRAKE** (`58:31`). Ba đợt **cộng tổng**, không loại dần (`1:17:01`) | Ngân sách đêm 21/8 tính trên 25 câu. TRAKE ~1/20 câu → không tối ưu trước đợt 1 |
| P2-2 | Định dạng file | Zip chứa thư mục `submission/`, bên trong là CSV (`43:22`). Video **không** `.mp4` (`2:08:10`). Tên CSV **phải khớp tên file đề `.txt`**, kể cả tiền tố đợt (`2:11:31`, `2:12:06`). Cảnh báo UTF-8/BOM khi export từ Excel (`44:09`) | Thêm cổng **so tên file** vào `validate_submission.py`. ≤100 dòng / không header **chưa được xác nhận** → chờ file chính thức |
| P2-3 | Batch 2 | **Không kịp đợt 1.** Đợt 1 chạy **B1** (`59:09`). Batch 2 dùng cho **đợt 2–3**, nội dung **giao thông + thể thao**, kèm **tập nội dung câu hỏi bị giới hạn** (`41:51`, `1:14:23`) | Rủi ro "batch 2 về sát ngày" đóng cho đợt 1. Chuẩn bị ingest cho 28/8 |
| P2-4 | Q&A chấm ngữ nghĩa | "**mô hình LLM đảm nhận**", sau đó BTC **đọc lại** danh sách đáp án (`1:07:10`). Đáp án thường là **tên riêng hoặc con số** | Sinh chuỗi `answer` **ngắn** — một tên riêng hoặc một con số, không viết câu giải thích |

### Bốn điều BTC nói mà bộ câu hỏi này không hỏi tới

Chi tiết ở tài liệu buổi 4 §4. Tóm tắt vì chúng đổi việc phải làm nhiều hơn cả
phần trên:

1. **Tool trả phí + search ngoài đều hợp lệ** (`55:44`, `54:29`) — ràng buộc nội
   bộ "cấm LLM/API ngoài" không phải luật BTC.
2. **Human-in-the-loop được phép; giải pháp tự động hoàn toàn không phải đích
   nhắm** (`1:11:24`, `1:15:24`).
3. **GT không nằm trong lưới keyframe BTC phát** — "đáp án có thể nằm giữa hai
   frame" (`1:33:35`). Giả thuyết mới cho nút thắt recall.
4. **Mọi frame nộp lên đều được xem lại bằng mắt**; frame mờ / frame chuyển cảnh
   có thể bị loại dù đúng đoạn → **nộp frame giữa shot, không nộp frame biên**
   (`1:04:48`, `1:05:20`).
