# Plan50Query — Báo cáo tổng kết

> Thực hiện [Plan50Query.md](Plan50Query.md) theo đúng thứ tự §7, ngày 2026-08-10.
> **Chưa push.** Mọi con số dưới đây là output thật đã chạy, không lấy từ mô tả.

---

## 0. Kết quả một dòng

50 query (25 Q&A + 25 TRAKE) có GT annotate từ khung hình thật, trên 25 video,
không còn `t: null`. **Điểm đo được rất thấp — và phần lớn không phải lỗi GT.**
Pilot đã tách được hai nguyên nhân khác hẳn nhau, một cái đúng như plan dự đoán,
một cái là phát hiện mới đáng lên P1 cho Retrieval.

---

## 1. F1–F8

| Fix | Trạng thái | Bằng chứng |
|---|---|---|
| **F1** `w_frames` (TRAKE 9 frame mọi fps) | ✅ | `aic_make_gt` ra `[296,304]`, `[596,604]` = 9 frame; test cho 25.0/26.44/29.97/30.0 fps |
| **F2** 7 lệnh sai trong Plan4GB/HuongDanViet | ✅ | đã sửa `--queries-file`, GT tách loại, tên manifest, `answers` bắt buộc, khối ID, 25+25, cú pháp PowerShell |
| **F3** `--only-type {kis,qa,trake}` | ✅ | 1 file nguồn → 3 file GT (`qa=25`, `trake=25`, gộp 50) |
| **F4** chặn `--translate` + `--query-embedding-file` | ✅ | exit 2, không nạp NMT |
| **F5** viết lại mẫu Q&A (sai loại/lộ đáp án/sai sự thật) | ✅ | 20 skeleton bị **thay hoàn toàn**; thêm §2b cơ cấu loại câu, §2c cấm lộ đáp án, §4b nhãn detector sai |
| **F6** TRAKE trùng shot | ✅ | cổng shot chạy cho **25/25** query; bắt được 1 ca thật (L23_V008 t=60 và t=100 cùng shot 2) → đã thay mốc |
| **F7** 3 chỗ ghi sai trạng thái | ✅ | U1 = 20 skeleton (chạy thật: `FAIL: 20 bad row(s)`); "GT sạch" → "không thiên vị theo lưới keyframe"; U4 đã xong, opt-out `--allow-partial` (kiểm tại `aic_pack_submission.py:107,135`, `validate_submission.py:937,970`) |
| **F8** mâu thuẫn 19g30 | ✅ | chốt 19g30 các ngày 21/8, 28/8, 4/9; tách riêng phần **vẫn chưa biết** (độ dài đợt, số lượt, lượt cuối hay tốt nhất) |

**F1–F8: PASS.** Gate sau F1–F8: `pytest 651 passed, 1 skipped, 18 subtests` ·
`ruff check 0` · `ruff format --check 164 files 0`.

---

## 2. Pilot 10 query — cái mà pilot dùng để làm

Chạy trước khi viết 40 câu còn lại, đúng §7 bước 3–5.

| Nhánh | Mean Final Score |
|---|---|
| TRAKE (5 câu) | **0,0960** |
| Q&A exact (5 câu) | **0,0000** |
| Q&A provisional (5 câu) | **0,0000** |

Chẩn đoán (đếm trên 100 slot của mỗi query):

- **TRAKE:** 4/5 query trả **đúng video ngay rank 1**, 44–72 trên 100 slot đúng
  video — nhưng chỉ 1–2 trên 5 event lọt cửa sổ 9 frame.
- **Q&A:** **0/100 slot đúng video ở cả 5 câu.**

Hai kiểu hỏng khác hẳn nhau. Bằng chứng quyết định: `q351` (TRAKE, `L21_V005`)
trúng video ở rank 1, trong khi `q302` (Q&A, **cùng video đó**) không có nổi một
slot đúng video. Khác biệt duy nhất là cách viết query.

### 2.1 Thử nghiệm tách nguyên nhân (chạy thật, cùng corpus, cùng GT)

| Biến thể | Độ dài `query_en` | Kết quả |
|---|---|---|
| A — nguyên trạng | 57–83 từ | **0/5** câu có slot đúng video |
| B — `--query-chunking mean` | — | **không chạy được**: `MultilingualClipTextEncoder does not support --query-chunking` |
| C — bỏ hẳn câu hỏi ở cuối | 57–71 từ | **0/5** — giả thuyết "câu hỏi gây nhiễu" **sai** |
| D — rút còn 1 câu mô tả | 13–22 từ | **3/5** có slot đúng video, **2/5** trúng hẳn GT range (rank 24, 37) |

⇒ Nguyên nhân là **độ dài**, không phải câu hỏi.

### 2.2 Vì sao không "viết query ngắn lại cho đẹp điểm"

Đo trên chính bộ query BTC thật (`queries_btc_kis.jsonl`, 100 câu):

```
do dai query_en (tu): min 46  p50 65  max 95
so query > 55 tu: 77 / 100
```

**77/100 câu đề thi thật vượt ngưỡng CLIP cắt.** Viết ngắn lại sẽ làm GT của
mình không còn giống đề thi, tức là tự tạo một phép đo lạc quan giả. Nên bộ 50
câu giữ đúng văn phong BTC như §4.3 yêu cầu, và con số thấp được ghi nhận là
**hạn chế thật của hệ thống**, không phải hạn chế của GT.

> **P1 cho Retrieval (ngoài phạm vi plan này, không tự sửa):**
> `MultilingualClipTextEncoder` — encoder mặc định của corpus hiện tại — thiếu
> `max_content_tokens`/`count_tokens` nên `--query-chunking` từ chối chạy, trong
> khi `ClipTextEncoder`/`SiglipTextEncoder` đều có. Hệ quả: phần lớn query BTC bị
> cắt đuôi âm thầm. Sửa encoder sẽ đổi điểm của **cả KIS lẫn Q&A**, nên là quyết
> định của Leader chứ không phải việc của người annotate GT.

### 2.3 Checkpoint §7 bước 5

- TRAKE vỡ **đúng như §5.3 dự đoán** (keyframe thưa ~4,1 s vs cửa sổ 0,3 s) →
  **không phải bug, không sửa**, tiếp tục.
- Q&A vỡ **ngoài dự đoán**, nhưng nguyên nhân nằm ở encoder chứ không ở cách
  annotate → viết tiếp 40 câu theo đúng văn phong BTC là lựa chọn đúng; sửa cách
  viết mới là nhân lỗi.

---

## 3. Kết quả trên đủ 50 query

| Nhánh | Matcher | Mean Final Score |
|---|---|---|
| TRAKE (25) | — | **0,0448** |
| Q&A (25) | `exact` | **0,0000** |
| Q&A (25) | `provisional` | **0,0000** |

Coverage: 25/25 ở cả hai nhánh.

**Q&A exact vs provisional bằng nhau và bằng 0** — khoảng cách giữa hai matcher
(phần điểm phụ thuộc câu trả lời Q-06 của BTC) **chưa đo được**, vì hệ thống
không đưa được frame đúng vào phiếu review nên không có đáp án nào để so. Đây là
một output của pilot, không phải chi tiết bỏ qua được.

### 3.1 Chẩn đoán retrieval trên 50 câu

| | TRAKE (25) | Q&A (25) |
|---|---|---|
| Đúng video ở rank 1 | **20/25** | 0/25 |
| Không có slot nào đúng video | 3/25 | **25/25** |
| Query trúng ≥ 1 event | 6/25 | — |
| Tổng event trúng | 7 | — |

TRAKE tìm **đúng video** rất tốt (20/25 ở rank 1) và mất điểm gần như hoàn toàn ở
khâu **chọn đúng frame trong cửa sổ 9 frame**.

### 3.2 Bảng độ nhạy cửa sổ (TRAKE, 25 câu)

| `w_frames` | Số frame | Mean Final Score |
|---|---|---|
| 4 | 9 | **0,0448** |
| 15 | 31 | 0,1372 |
| 30 | 61 | 0,2236 |
| 60 | 121 | 0,3424 |
| 150 | 301 | 0,4320 |

Điểm tăng đơn điệu theo độ rộng — xác nhận điểm TRAKE bị chi phối bởi **độ rộng
cửa sổ**, không phải bởi chất lượng tìm video.

Q&A quét `w = 0,5 s` và `w = 2,0 s`: **0,0000 ở cả hai** — đúng như dự kiến, vì
không có slot nào đúng video thì nới cửa sổ không cứu được.

### 3.3 Quyết định câu 1 gửi BTC

R@100 TRAKE ở cửa sổ 9 frame = **0,0448 < 0,1** → theo tiêu chí §5.3,
**đẩy câu 1 lên ưu tiên cao nhất, hỏi lại BTC ngay.** Nếu cửa sổ TRAKE thật sự
dưới 10 frame thì nộp keyframe thưa của BTC là vô vọng; con số 0,0448 vs 0,4320
(301 frame) cho thấy toàn bộ điểm TRAKE nằm ở câu trả lời đó.

---

## 4. Độ phủ dữ liệu

| Chỉ tiêu | Yêu cầu | Đạt |
|---|---|---|
| Q&A | 25 | **25** |
| TRAKE | 25 | **25** |
| Video khác nhau | ≥ 20 | **25** |
| Video ngoài 10 video của detector | ≥ 12 | **24** (chỉ `L21_V001` trùng) |
| Còn `t: null` | 0 | **0** |
| TRAKE `w_frames = 4` | mọi dòng | **25/25** |
| TRAKE mỗi event khác `shot_id` | mọi query | **25/25** |
| Cổng `\|duration − length\| < 1 s` | mọi video | **25/25 PASS** |

**Cơ cấu loại câu hỏi Q&A** (chỉ tiêu §4.2 vs thực đạt):

| Loại | Chỉ tiêu | Đạt |
|---|---|---|
| Giờ trên đồng hồ cháy hình | 5 | **5** |
| Chữ OCR | 7 | **8** (7 `ocr` + 1 biển số `ocr-so`) |
| Số / đếm | 4 | **4** |
| Tên riêng | 4 | **4** |
| Nhận dạng vật thể | ≤ 5 | **4** |

Đáp án loại OCR/số/giờ/tên riêng: **21/25** (DoD yêu cầu ≥ 20).

### 4.1 Cổng duration đã loại video thật

`L26_V213`: bản YouTube `106.861 s` vs `media-info length 312 s` — **lệch 205 s**.
Hai bản cắt khác nhau → loại, không cố. Cổng này không phải hình thức.

---

## 5. Quy trình annotate — hai bẫy đã suýt dính

**(a) Browser pane tắt giữa chừng.** Đang annotate thì screenshot chết với
`the Browser pane is not displayed`. Chuyển sang `yt-dlp` + `ffmpeg` trích đúng
khung hình đó ở 1080p rồi xem bằng Read tool. **Đã đối chứng trước khi tin:**
`L21_V001 @ 752.833` qua ffmpeg cho ra đúng `HTV 9 HD` + `06:44:26` như ảnh chụp
qua browser lúc pane còn sống. Đường mới còn rõ hơn (1080p đầy đủ thay vì khung
pane ~666 px).

**(b) Quảng cáo YouTube chiếm thẻ `<video>`.** Trong lúc quảng cáo chạy,
`document.querySelector('video')` trỏ vào clip quảng cáo (`duration 6.281`) chứ
không phải bản tin. Bốn khung hình seek đầu tiên là **quảng cáo**. Nếu tin chúng
thì đã ghi GT bịa. Bắt buộc kiểm `adShowing` + `duration` khớp `media-info`
**trước** khi đọc bất kỳ khung hình nào.

**(c) URL `_watch` gõ tay.** Bản nháp đầu tiên có `_watch` tự gõ cho 10 video mới
— tức là URL bịa. Một script đối chiếu với `media-info` đã tố cáo và thay
**20 dòng sai**. `_watch` không ảnh hưởng điểm, nhưng nó tồn tại để người review
tua lại đúng khung hình mà đáp án được đọc ra; sai là hỏng đúng công dụng đó.

Mỗi dòng GT lưu thêm `_seen`: mô tả những gì **thật sự nhìn thấy** tại mốc đó, để
lần review sau truy được nguồn của từng đáp án.

---

## 6. Test + ruff

```
pytest: 651 passed, 1 skipped, 1 warning, 18 subtests passed
ruff check backend scripts tests pipelines  -> exit 0
ruff format --check ...                     -> 164 files already formatted, exit 0
```

---

## 7. DoD §6 — soát từng mục

| # | Mục | Kết quả |
|---|---|---|
| 1 | 8 fix §1 xong, pytest xanh, ruff sạch | ✅ PASS |
| 2 | 25 Q&A + 25 TRAKE, mỗi câu đã xem hình thật | ✅ PASS |
| 3 | Q&A ≥ 20/25 đáp án OCR/số/giờ/tên riêng | ✅ PASS (21/25) |
| 4 | Không câu nào lộ đáp án trong mô tả | ✅ PASS (tự kiểm che câu hỏi từng câu) |
| 5 | TRAKE mỗi event một shot, `w_frames = 4` | ✅ PASS (25/25) |
| 6 | Phủ ≥ 20 video, ≥ 12 video ngoài nhóm detector | ✅ PASS (25 và 24) |
| 7 | Mọi video qua cổng `\|duration − length\| < 1 s` | ✅ PASS (25/25) |
| 8 | `aic_make_gt` chạy sạch, không còn `t: null` | ✅ PASS |
| 9 | Bảng điểm Q&A + TRAKE, cả exact lẫn provisional, kèm quét cửa sổ | ✅ PASS (§3) |

**DoD: 9/9 PASS.**

---

## 8. Blocker / rủi ro còn lại

1. **P1 Retrieval — query dài bị cắt âm thầm.** `MultilingualClipTextEncoder`
   không hỗ trợ chunking; 77/100 query BTC thật vượt ngưỡng. Đây là lý do Q&A ra
   0,0000. **Chưa sửa** (đổi encoder là quyết định của Leader, ảnh hưởng cả KIS).
2. **Câu 1 gửi BTC chưa có trả lời.** Toàn bộ điểm TRAKE phụ thuộc độ rộng cửa
   sổ: 0,0448 (9 frame) → 0,4320 (301 frame).
3. **Q&A exact vs provisional chưa đo được** vì retrieval không đưa được frame
   đúng vào phiếu review. Sẽ đo lại được ngay khi (1) được xử lý.
4. **Đáp án là giờ trên đồng hồ chạy** (5 câu) chỉ đúng tại đúng giây đó; cửa sổ
   `w = 2.0 s` chứa nhiều giá trị khác nhau. Đã ghi nhiều biến thể vào `answers`
   nơi đọc được, nhưng đây là rủi ro có thật khi BTC chấm ngữ nghĩa.
5. **`L28_V020` tải hỏng 2 lần** (NAL unit lỗi) → đã bỏ, thay bằng video khác.
   Không ảnh hưởng chỉ tiêu phủ.
6. Phiếu review được điền theo cách **mô phỏng người vận hành thật**: chỉ điền đáp
   án cho query mà phiếu thực sự chứa frame đúng. Điền đáp án cho cả những query
   hệ thống trượt sẽ thổi phồng điểm Q&A — nó đo một người vận hành biết trước đáp
   án, thứ không tồn tại trong phòng thi.

---

## 9. Verdict

**Bộ dữ liệu: ĐẠT.** 50 query, GT thật từ hình thật, mọi cổng PASS, DoD 9/9.

**Điểm số: KHÔNG dùng để kết luận hệ thống tốt hay tệ.** Q&A 0,0000 phản ánh một
lỗ hổng đã định vị được ở khâu encode query dài, không phản ánh chất lượng GT;
TRAKE 0,0448 phản ánh độ rộng cửa sổ mà BTC chưa trả lời. Cả hai đều là **số đo
đầu tiên của dự án cho hai loại task này** — trước hôm nay cả nhóm mù về chúng.

**Việc tiếp theo, theo thứ tự:** (1) hỏi lại BTC câu 1, (2) Leader quyết hướng xử
lý query dài cho `MultilingualClipTextEncoder`, (3) đo lại cả hai nhánh sau khi
(2) xong — bộ 50 query này đã sẵn sàng để đo lại bất cứ lúc nào.
