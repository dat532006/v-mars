# Plan4GB.md — Việc làm được trên máy 4 GB RAM

> Viết 2026-08-09, sau khi nghiệm thu PR #57 và đối chiếu leaderboard thật của
> AIC 2025 Bảng A (Codabench comp. 10187, 348 người dự, 3 pack).
>
> Máy: **4,09 GB RAM** (avail ~0,45 GB), CPU-only, không có ảnh keyframe, không
> có video gốc. Việc cho máy 32 GB nằm ở [Plan32GB.md](Plan32GB.md).

---

## 0. TL;DR

| | |
|---|---|
| **Câu hỏi lớn nhất** | *"Làm hết mọi việc trong backlog thì có chắc tiệm cận tuyệt đối không?"* → **Không.** Xem §1 — nhưng lý do thật khác hẳn cái mình vẫn nghĩ |
| **Việc số 1 của máy 4 GB** | **U1: annotate GT Q&A + TRAKE bằng YouTube.** Không cần ảnh keyframe — `media-info` có `watch_url` cho **cả 873 video** |
| **Phần thưởng kép của U1** | Vừa lấp lỗ hổng lớn nhất (0 GT cho 2/3 loại task), vừa sinh ra GT **không thiên vị theo lưới keyframe** — thứ mà GT hiện tại về mặt cấu tạo không thể có (nhưng vẫn phải tự gỡ thiên vị **chọn cảnh** — xem cảnh báo ở §U1) |
| **Trạng thái U1 (2026-08-11)** | **Đã annotate: 25 Q&A + 25 TRAKE, 0 `t: null`.** 20 skeleton cũ đã bị thay hoàn toàn, GT viết sau khi xem khung hình thật theo [Plan50Query.md](Plan50Query.md). Điểm đo được và hạn chế còn lại: [Plan50Query_Final_Report.md](Plan50Query_Final_Report.md). **Chưa nghiệm thu độc lập** phần "đã xem hình thật" và cổng duration — xem [Verification](Plan50Query_Codex_Review_Verification.md) §5 |
| **Việc rẻ nhất, lời nhất** | **U3: hỏi BTC Q-01.** Không tốn một watt nào, mà quyết định giữa điểm ~0,35 và ~0,04 |
| **Máy 4 GB có phải phế không** | Không. 5/9 việc dưới đây **không thể** làm trên máy khỏe hơn cho nhanh — chúng là việc người, việc luật, việc code |

---

## 1. 🔴 Trần thật sự — trả lời thẳng câu "làm hết có tuyệt đối không"

### 1.1 Điểm hiện tại đứng ở đâu

Leaderboard 2025 chấm **tổng** điểm các query trong pack, mình đo **trung bình**
trên 100 query. Quy đổi được nhờ chỗ đụng trần: pack 2 có **13 đội cùng đúng
15.0** (đội kế 14.8) → pack **15 query, 13 đội tuyệt đối**; pack 3 có **7 đội
cùng đúng 19.0** → pack **~19 query**.

Lấy pack 3 (127 đội nộp) làm thước:

| Hạng | TotalScore | ≈ Mean Final Score |
|---|---:|---:|
| 1–7 | 19.0 | **1.000** |
| 40 | 16.4 | 0.863 |
| 50 | 15.8 | 0.832 |
| 60 | 14.0 | 0.737 |
| 70 | 13.0 | 0.684 |
| 80 | 11.6 | 0.611 |
| 90 | 9.6 | 0.505 |
| 100 | 7.8 | 0.411 |

**0.5240 của nhóm ≈ 9,96 điểm → hạng ~87/127.**

⚠️ Ba lớp cảnh báo, tất cả đều kéo con số thật **xuống**:
1. GT nội bộ thiên vị (86/100 tâm GT rơi đúng keyframe BTC). Dùng biến thể
   `midpoint w2.0` thì còn **0.3560 ≈ 6,8 điểm → dưới hạng 100**.
2. Toàn bộ số là **KIS-only**. Pack thật trộn Q&A + TRAKE, mình đang 0 điểm ở đó.
3. 2025 chạy trên 1.478 video, mình đo trên 873 — so sánh chỉ là xấp xỉ.

⚠️ Cỡ pack (15/19) là **suy ra từ chỗ đụng trần**, không phải BTC công bố.

### 1.2 Vì sao 13 đội đạt tuyệt đối — và vì sao điều đó đổi toàn bộ chiến lược

Không đội nào ăn 15/15 bằng retrieval tự động. Nhìn kỹ luật vận hành 2025:

- Cửa sổ nộp: **09h–11h59 GMT+7 = 3 tiếng**
- Số query mỗi pack: **~15–19**
- Được nộp **3 lần**, lấy lần cuối

→ **~10–12 phút cho mỗi câu.** Đủ để một người ngồi duyệt top-100, sửa truy vấn,
duyệt lại, rồi chọn. Hệ thống chỉ cần đưa đáp án **vào đâu đó trong 100 ô**;
người làm nốt phần còn lại.

> 📌 **Đính chính kèm theo:** `FinalTest.md` §2 và `tongketfinaltest.md` §5.2 đều
> kết luận *"dịch 100 query vượt time limit 600 s"*. Sai. Đây là cuộc thi **nộp
> file kết quả**, `execution_time_limit` là ngân sách cho container chấm điểm của
> BTC, không phải cho đội thi. 19 phút dịch nằm gọn trong 3 tiếng.

### 1.3 Hệ quả: chỉ còn **một** chỉ số của model thật sự quan trọng

Khi có người trong vòng lặp:

```
Final Score  ≈  tỉ lệ câu người tìm ra trong ~10 phút
             =  f( R@100 sau khi được phép sửa truy vấn nhiều lần,
                   chất lượng UI,
                   kỹ năng người lái )
```

**R@1 gần như vô nghĩa.** R@100 là tất cả. Hiện R@100 = 67% (trên GT thiên vị).

### 1.4 Dự phóng trung thực

| Kịch bản | Mean Final | ≈ hạng pack 3 |
|---|---:|---:|
| Hôm nay, full-auto, GT thiên vị | 0.52 | ~87 |
| Hôm nay, full-auto, GT **không** thiên vị | ~0.35 | >100 |
| + UI người lái (T1), chưa luyện | 0.55–0.65 | ~70–80 |
| + luyện người lái + sửa truy vấn nhiều vòng | 0.70–0.80 | ~50–65 |
| + OCR + encoder mạnh (một buổi thuê GPU) | 0.80–0.88 | ~40–50 |
| Top-7 năm 2025 | 1.00 | 1–7 |

**Trả lời thẳng:**

- **Không**, làm hết cũng **không chắc** tuyệt đối. Ô cuối cùng mình với tới được
  là ~0.85, và nó đòi **cả ba** thứ cùng về đích: UI + người luyện + một buổi GPU.
- **Nhưng** vạch qua sơ tuyển (~0.83, khoảng hạng 40–50) **nằm trong tầm** — 2025
  có 80 đội vào chung kết cả hai bảng, riêng UIT đã 14 đội ở Bảng A.
- Các việc trong backlog **không cộng dồn tuyến tính**. Chúng chia làm hai loại
  rất khác nhau:

| Loại | Việc | Bản chất |
|---|---|---|
| **Điều kiện cần** — thiếu thì trần bị chặn cứng | UI người lái (T1) · GT + pipeline Q&A/TRAKE (U1, U2) · lỗ validator (U4) · định dạng nộp | Không phải "cải tiến". Là **ngừng mất điểm**. Không có Q&A/TRAKE thì dù KIS hoàn hảo, trần vẫn chỉ ~0,67 của pack |
| **Nâng trần** | OCR · encoder mạnh hơn · keyframe dày hơn · thêm nhánh fusion | Cái này mới thật sự đẩy R@100 lên |

→ **Ưu tiên hết nhóm "điều kiện cần" trước.** Đổ công vào nhóm "nâng trần" trong
khi Q&A/TRAKE vẫn 0 điểm là tối ưu sai chỗ.

### 1.5 Ba rủi ro có thể xoá sạch mọi nỗ lực

1. 🔴 **Q-01 — độ rộng `[s,e]`.** Bảng chống thiên vị cho thấy cùng một bài nộp
   ăn **0.3560** ở cửa sổ 2,0 s nhưng chỉ **0.0420** ở cửa sổ 0,4 s. Chưa hỏi
   được BTC thì mọi con số đều là đặt cược.
2. 🔴 **Lỗ validator + `Force_Last`.** Bài thiếu 10/100 query vẫn `valid: true`,
   exit 0. Một lượt chạy rớt query giữa chừng sẽ qua cổng rồi phá điểm — và luật
   lấy **lượt cuối**, không phải lượt tốt nhất.
3. 🟡 **Định dạng 2026 chưa xác nhận.** Adapter dựng theo luật 2025, mapping tên
   file `q101 → query-101-kis.csv` vẫn là **suy đoán**.

Cả ba đều **không cần một byte RAM nào để xử lý** — và cả ba đều nằm trong danh
sách dưới đây.

---

## 2. Máy 4 GB làm được gì

| Thành phần | Trạng thái |
|---|---|
| CLIP ViT-B/32 text tower (0,35 GB) | ✅ chạy tốt |
| Corpus CLIP + retrieval | ✅ p50 0,251 s/query |
| `aic_trake.py`, `aic_apply_answers.py`, `aic_eval.py`, `aic_make_gt.py`, `aic_gt_variants.py` | ✅ chạy được |
| Toàn bộ pytest (474 test) | ✅ |
| vinai NMT (1,7 GB) | ⚠️ qua swap, 22,5 s/query |
| SigLIP2-so400m | ❌ segfault — **nhưng xem U7, kết luận này có thể đã sai** |

---

## 3. Danh sách việc

### 🔴 U1 — Annotate GT Q&A + TRAKE bằng YouTube  *(việc lớn nhất, giá trị cao nhất)*

**Vì sao gấp:** `query_manifest_btc.jsonl` → `Counter({'kis': 100})`. Toàn bộ
100 GT đều là KIS. Vòng sơ tuyển chấm **cả ba loại**. `rscore_trake`,
`build_trake_answers`, matcher Q&A **chưa từng chạy trên một GT thật nào**.

**Cái mở khoá việc này:** `FinalTest.md` §7 ghi U1 bị chặn bởi "không có ảnh
keyframe". **Không đúng nữa** — `data/media-info-aic25-b1/media-info/*.json` có
trường `watch_url` cho **cả 873 video**:

```json
{ "watch_url": "https://youtube.com/watch?v=Rzpw5WR7nAY",
  "length": 1262, "title": "60 Giây Sáng - Ngày 01082024 ...", "publish_date": "01/08/2024" }
```

→ Xem thẳng trên YouTube, tua tới khoảnh khắc, ghi lại `t`. **Không cần một GB
đĩa nào.**

#### 🎁 Phần thưởng không ngờ: GT này **không thiên vị theo lưới keyframe**

GT hiện tại lệch vì quy trình là *mở ảnh keyframe ra xem rồi ghi `t`* → 86/100 mốc
rơi **chính xác** lên keyframe BTC phát. Annotate từ YouTube thì người tua tới một
khoảnh khắc **bất kỳ** — đúng cách BTC ra đề. GT sinh ra từ U1 gỡ được **đúng một**
thiên vị đó, và nó cũng dùng lại được cho KIS.

> ⚠️ **Đừng đọc thành "GT sạch".** Gỡ thiên vị lưới keyframe không gỡ thiên vị
> **chọn cảnh**. 20 skeleton đầu tiên chọn khoảnh khắc theo nhãn object detector,
> và nhãn đó **sai** chứ không chỉ lệch: tại `L21_V001` `t = 752.833` detector gán
> `Fish` + `Marine mammal`, khung hình thật là **rùa biển** trong phóng sự bảo tồn
> (xem [Plan50Query.md §1.5](Plan50Query.md)). Query viết từ nhãn đó hỏi "loại hải
> sản là gì" cho một cảnh **không có hải sản**. ⇒ Chọn cảnh phải độc lập với
> detector, và **mọi query viết sau khi đã xem khung hình thật**.

#### Bước làm

**Bước 0 — cổng kiểm căn thời gian (bắt buộc):**
bản YouTube phải cùng bản cắt với video BTC, nếu lệch thì mọi `t` đều sai.
So `length` trong media-info với `pts_time` cuối trong map-keyframes:

```bash
.venv/Scripts/python.exe -c "import json,glob,csv,os;[print(f'{\"OK \" if -1<=json.load(open(f,encoding=\"utf-8\"))[\"length\"]-float(list(csv.DictReader(open(f.replace(\"media-info-aic25-b1/media-info\",\"map-keyframes-aic25-b1/map-keyframes\").replace(\".json\",\".csv\"),encoding=\"utf-8\")))[-1][\"pts_time\"])<15 else \"CHECK\"} {os.path.basename(f)}') for f in sorted(glob.glob('data/media-info-aic25-b1/media-info/*.json'))]"
```

Đã chạy thử trên **12 video ngẫu nhiên: 12/12 pass**, lệch nằm trong khoảng
**2,5–7,4 s** và **luôn dương** (video dài hơn keyframe cuối một chút — đúng như
kỳ vọng, vì keyframe dừng trước lúc hết video):

```
OK  L22_V013  length=1267  last_pts=1263.00  diff=4.00  fps=30.0
OK  L29_V023  length=1082  last_pts=1074.60  diff=7.40  fps=25.0
OK  L30_V026  length= 182  last_pts= 177.08  diff=4.92  fps=25.0
```

> ⚠️ **Sửa ngưỡng (đo lại trên cả 873 video, không chỉ 12 mẫu).** Ngưỡng
> `0 ≤ diff < 15` ban đầu loại oan **33/873** video, tất cả đều có `diff` âm
> rất nhỏ (**−0,01 … −0,32 s**) — không phải lệch bản cắt, mà vì `length`
> trong `media-info` là **số nguyên bị cắt phần lẻ giây**, còn `pts_time` là
> số thực. Ngưỡng đúng: **`−1 ≤ length − last_pts < 15 s`** → **873/873 pass**,
> không video nào bị loại oan. Video nào vẫn ra `CHECK` với ngưỡng này mới thật
> sự là lệch bản cắt → loại khỏi danh sách annotate, đừng cố.

> ⚠️ **fps không đồng nhất** — mẫu trên có cả 25.0 và 30.0. Tuyệt đối không
> hard-code fps khi đổi `t` → frame. `aic_make_gt.py` đã đọc fps thật từ
> map-keyframes; cứ dùng nó, đừng tự tính tay.

**Bước 1 — soạn ~20 query Q&A + ~20 query TRAKE.**

> 🔴 **Sửa 2026-08-12.** Câu gốc ở đây là *"Bám đúng văn phong BTC ở
> `queries_btc_kis.jsonl` (mô tả cảnh dày, có logo/đồng hồ/biển hiệu, song ngữ
> VI+EN)"*. `queries_btc_kis.jsonl` là bộ **đội tự sinh** ("derived BTC-style",
> commit `38f6414`), không phải đề BTC — nên câu đó dựng chuẩn văn phong từ
> phỏng đoán của chính đội. Đo trên 88 câu đề thật: **0/88** câu nhắc logo nhà
> đài hay đồng hồ cháy hình, và đề **chỉ có tiếng Việt** (bản EN luôn do NMT
> sinh). Chuẩn văn phong đúng là `data/eval/queries_btc_real_2025.jsonl`; quy
> tắc viết ở [HuongDanViet30Query.md](../HuongDanViet30Query.md).

Bám văn phong đề thật ở `data/eval/queries_btc_real_2025.jsonl` (bối cảnh → chủ
thể kèm vị trí/màu sắc → nền; chữ **trong thế giới quay**, không phải đồ hoạ nhà
đài; viết tiếng Việt, bản EN sinh bằng `scripts/aic_translate_queries.py`).

- **Q&A**: câu hỏi có đáp án ngắn đọc được từ khung hình hoặc suy ra từ kiến
  thức ngoài (tên riêng, địa danh, số đếm, chữ trên biển/bìa). Đáp án ≤ 100 ký tự.
- **TRAKE**: chuỗi N khoảnh khắc **theo thứ tự thời gian** trong **cùng một video**.
  Nên lấy N = 3–5.

**Bước 2 — ghi timestamp** vào `data/eval/gt_timestamps_btc_qa_trake.jsonl`:

```json
{"query_id": "q301", "type": "qa",    "video_id": "L21_V018", "t": 568.8, "w": 2.0, "answers": ["06:44:26"]}
{"query_id": "q361", "type": "trake", "video_id": "L22_V012", "events": [{"t": 120.5, "w_frames": 4}, {"t": 143.0, "w_frames": 4}, {"t": 201.7, "w_frames": 4}]}
```

> ⚠️ Ba chỗ dễ sai trong hai dòng trên:
> - **`answers` là bắt buộc với `qa`** — thiếu thì `aic_make_gt.py` fail cả file
>   (`qa row needs a non-empty 'answers' list`), không phải cảnh báo.
> - **Khối ID**: q301–q325 là Q&A, **TRAKE là q361–q375** (q311–q325 vẫn là Q&A —
>   xem [HuongDanViet30Query.md](../HuongDanViet30Query.md)). Đừng gán `type: trake`
>   cho một id thuộc khối Q&A.
> - **TRAKE dùng `w_frames`, không dùng `w`.** `w` tính bằng giây nên cùng một `w`
>   ra số frame khác nhau trên 25.0 / 26.44 / 29.97 / 30.0 fps, trong khi luật BTC
>   phát biểu bằng **frame**. `w_frames: 4` = đúng 9 frame trên mọi fps.

**Bước 3 — sinh GT** (đọc fps thật từ map-keyframes, fail-closed):

```bash
# GT gộp, và GT tách theo loại (aic_eval lấy trung bình trên TOÀN BỘ file GT nó
# nhận, nên chấm một file qa-only bằng GT gộp là chia sai mẫu số)
.venv/Scripts/python.exe scripts/aic_make_gt.py data/eval/gt_timestamps_btc_qa_trake.jsonl --map-dir data/map-keyframes-aic25-b1/map-keyframes -o data/eval/aic_ground_truth_qa_trake.jsonl
.venv/Scripts/python.exe scripts/aic_make_gt.py data/eval/gt_timestamps_btc_qa_trake.jsonl --map-dir data/map-keyframes-aic25-b1/map-keyframes --only-type qa    -o data/eval/aic_ground_truth_qa.jsonl
.venv/Scripts/python.exe scripts/aic_make_gt.py data/eval/gt_timestamps_btc_qa_trake.jsonl --map-dir data/map-keyframes-aic25-b1/map-keyframes --only-type trake -o data/eval/aic_ground_truth_trake.jsonl
```

**Bước 4 — cập nhật manifest** `query_manifest_qa_trake.jsonl` với `type` đúng cho
từng query mới. (`query_manifest_btc.jsonl` là manifest **100 query KIS chính
thức** — không thêm q3xx vào đó.)

**DoD:** **25 Q&A + 25 TRAKE** có GT · cổng căn thời gian pass cho mọi video dùng ·
`aic_eval.py` chạy được trên GT mới không lỗi.

**Ước lượng: 3–5 ngày người.** Không cần máy khỏe. Đây là **công việc người**, và
là lý do máy 4 GB không hề vô dụng.

---

### 🔴 U2 — Chạy thật hai nhánh Q&A và TRAKE lần đầu tiên

Có GT rồi thì đo được. Cả hai nhánh chạy trên **corpus CLIP**, tức **vừa máy 4 GB**.

```bash
# TRAKE: query nhiều event -> 100 slot
.venv/Scripts/python.exe scripts/aic_trake.py data/eval/queries_trake.jsonl -o runs/trake.csv

# Q&A: search ra slot + phiếu review cho người điền đáp án
#   (aic_search BẮT BUỘC --queries-file; chỉ aic_trake.py nhận positional)
.venv/Scripts/python.exe scripts/aic_search.py --queries-file data/eval/queries_qa.jsonl --type qa --review-out runs/qa_review.csv -o runs/qa.csv
.venv/Scripts/python.exe scripts/aic_apply_answers.py runs/qa.csv runs/qa_review.csv -o runs/qa_final.csv

# Chấm — mỗi nhánh chấm bằng GT CỦA CHÍNH NÓ, không dùng GT gộp:
#   --require-full-coverage mặc định ON -> trake.csv vs GT gộp 50 câu = exit 2
.venv/Scripts/python.exe scripts/aic_eval.py runs/trake.csv    --gt data/eval/aic_ground_truth_trake.jsonl
.venv/Scripts/python.exe scripts/aic_eval.py runs/qa_final.csv --gt data/eval/aic_ground_truth_qa.jsonl --matcher exact
.venv/Scripts/python.exe scripts/aic_eval.py runs/qa_final.csv --gt data/eval/aic_ground_truth_qa.jsonl --matcher provisional
```

**Cái cần tìm không phải là điểm — mà là chỗ vỡ.** Dự đoán sẽ lộ ra:
- TRAKE: sai số frame vs `n_events`, sai thứ tự thời gian, hai event rơi cùng shot
- Q&A: `--require-complete` (mặc định **on**) sẽ exit khác 0 nếu còn đáp án rỗng —
  đúng ý đồ, vì hàng Q&A không đáp án là **0 điểm chắc chắn**
- Cả hai: phần lớn sẽ ra **video sai**, và video sai = 0 ngay lập tức

**DoD:** có bảng điểm Q&A và TRAKE đầu tiên của dự án + danh sách lỗi thật, ghi
thành báo cáo. **Đây là con số mà cả nhóm đang mù.**

**Ước lượng: 1–2 ngày.**

---

### 🔴 U3 — Hỏi BTC  *(0 watt, đòn bẩy lớn nhất trong cả file)*

Xếp theo mức gấp, giữ nguyên từ `FinalTest.md` §6:

1. **Tài liệu công bố 25/07/2026** (đã quá hạn) — chốt luôn Q-01/Q-03/Q-06
2. **Q-01: `[s,e]` rộng bao nhiêu?** — quyết định giữa ~0,35 và ~0,04
3. **Định dạng + nền tảng nộp 2026** — mapping tên file vẫn là suy đoán
4. **Q-06: khớp đáp án Q&A thế nào?** — luật 2025 tự mâu thuẫn
5. **Mỗi đợt nộp kéo dài bao lâu** — mốc 19g30 các ngày 21/8, 28/8, 4/9 đã được BTC công bố, **không còn là giả định**; vẫn chưa biết độ dài mỗi đợt, tối đa bao nhiêu lượt, và tính lượt cuối hay lượt tốt nhất (2025 là **buổi sáng** 09:00–13:00)
6. TRAKE sai số frame → reject cả bài hay chỉ query đó 0 điểm?
7. Chung kết có bắt mang toàn bộ ảnh keyframe không? → quyết 512 GB đủ hay thiếu

**Ước lượng: 1 buổi soạn + gửi. Giá trị: cao hơn mọi việc kỹ thuật trong file.**

---

### ✅ U4 — Vá lỗ validator  *(ĐÃ XONG — mục này giữ lại làm hồ sơ)*

> **Trạng thái thật (kiểm ngày 2026-08-10):** đã vá, fail-closed. Cả hai script
> đều mặc định từ chối gói thiếu query, opt-out là **`--allow-partial`** (không
> phải `--require-complete` như đề xuất ban đầu):
> `scripts/aic_pack_submission.py:107,135` (`ERROR: refusing to pack an incomplete
> submission; pass --allow-partial ...`) và `scripts/validate_submission.py:937,970`.
> Phần dưới là mô tả lỗ hổng **lúc phát hiện**, giữ nguyên để truy vết.

PR #57 §5 phát hiện: bỏ 10/100 query rồi pack + validate vẫn ra

```json
{ "valid": true, "errors": [], "warnings": ["10 manifest query id(s) have no file: q191, ..."] }   exit=0
```

Cộng với `Force_Last` → một lượt chạy rớt query giữa chừng sẽ **qua cổng rồi phá điểm**.

Đề xuất đã có sẵn: thêm cờ **`--require-complete`** cho `validate_submission.py`
và `aic_pack_submission.py` — **mặc định `on` cho profile `--prequal`**, đổi
warning thành error khi thiếu query so với manifest.

Tiền lệ đúng đã có: `aic_apply_answers.py` đã dùng đúng mẫu này
(`--require-complete/--no-require-complete`, mặc định on). Làm cho khớp.

**DoD:** test âm cho ca thiếu query · exit 1 khi thiếu · profile khác không đổi
hành vi · pytest vẫn 474 passed.

**Ước lượng: 0,5 ngày.** Code thuần, máy 4 GB thừa sức.

---

### 🟡 U5 — Sửa hai chỗ sai trong tài liệu bàn giao

Cả nhóm đang lập kế hoạch dựa trên hai kết luận sai:

| Chỗ | Đang ghi | Thật ra |
|---|---|---|
| `FinalTest.md` §2, `tongketfinaltest.md` §5.2 | "vượt time limit 600 s gần 2 lần" → phải precompute/GPU | `execution_time_limit` là của **container chấm điểm BTC**. Cửa sổ đội thi là **3 tiếng**. 19 phút dịch là thoải mái |
| `FinalTest.md` §4, §7 | GT Q&A/TRAKE chặn bởi "thiếu ảnh keyframe" | `media-info` có `watch_url` cho cả 873 video → annotate được ngay (U1) |

**Đã làm (F8):** `PlanCompetition.md` §2 chốt 19g30 cho 21/8, 28/8, 4/9 và tách
riêng phần **vẫn chưa biết** (độ dài mỗi đợt, số lượt tối đa, tính lượt cuối hay
lượt tốt nhất) — phần này vẫn nằm trong danh sách hỏi BTC ở §U3.

**Ước lượng: 1–2 giờ.**

---

### 🟡 U6 — Viết phía **loader** của precompute (FinalTest §3.4)

Máy 32 GB làm **producer** ([Plan32GB.md](Plan32GB.md) §T2). Máy 4 GB viết và test
**consumer** — và là người test tốt nhất, vì nếu nó chạy được ở đây thì chạy được ở đâu cũng được.

- [ ] `aic_search.py --query-embedding-file <.npy>` — dùng embedding có sẵn, **không nạp encoder**
- [ ] Fail-closed: kiểm sha256 + `embed_space` + số dòng trong `.meta.json`, sai thì exit khác 0.
      Theo đúng mẫu `load_corpus` và `objects.meta.json` đã làm
- [ ] Test với `.npy` giả sinh tại chỗ (không cần chờ file thật từ máy 32 GB)

**DoD:** máy 4 GB tái lập **0.5240** chỉ từ file precompute, không nạp so400m/vinai.

**Ước lượng: 1 ngày viết + test giả, rồi chờ file thật.**

---

### 🟡 U7 — Thử lại so400m sau khi giải phóng RAM  *(thí nghiệm rẻ, có thể lật kết luận)*

`FinalTest.md` §2 kết luận so400m segfault vì model 4,5 GB > RAM 4,09 GB. Nhưng
PR #57 đo peak thật là **2.288 MiB ≈ 2,3 GB** — 4,5 GB là **cỡ file trên đĩa**.

Máy 4 GB có 4,09 GB tổng nhưng chỉ **~0,45 GB khả dụng**. Vấn đề có thể là các
tiến trình khác, **không phải model**. Đáng thử:

- [ ] Đóng hết trình duyệt/IDE, đo `AvailPhys` trước khi chạy
- [ ] Load **chỉ text tower**, fp16, `low_cpu_mem_usage=True`
- [ ] Nếu chạy được → máy 4 GB tự chạy được arm2/arm3, **U6 hạ ưu tiên**

**Ước lượng: 1 giờ.** Xác suất thành công thấp nhưng chi phí gần bằng 0.

---

### 🟡 U8 — Runbook đêm thi + sổ tay người lái

Sau khi có UI (T1 của máy 32 GB), thứ quyết định điểm là **người lái nhanh cỡ nào**.
Máy 4 GB viết được toàn bộ phần này:

- [ ] Runbook theo mốc phút cho cửa sổ 3 tiếng: ai gõ query, ai duyệt, ai pack, ai bấm nộp
- [ ] Ngân sách thời gian: **~10 phút/câu**, chốt cứng, quá giờ thì bỏ qua câu đó và quay lại sau
- [ ] Quy tắc `Force_Last`: **bài cuối cùng là bài tính điểm** — dán chữ này lên màn hình
- [ ] Sổ tay sửa truy vấn: câu nào không ra thì thử theo thứ tự nào
      (bỏ chi tiết phụ → đổi từ khoá OCR → mô tả bố cục thay vì nội dung → đổi sang tiếng Anh tự gõ)
- [ ] Checklist tiền nộp: validate exit 0 · đủ số query · đúng số frame TRAKE · Q&A không rỗng

**Ước lượng: 1 ngày.**

---

### 🟢 U9 — Mở rộng lexicon cho query parser

`backend/search/query_parser_lexicon.py` đã có. Việc thuần văn bản, CPU gần bằng 0.
Bổ sung từ vựng tin tức Việt hay gặp trong corpus HTV (tên chương trình, chức danh,
địa danh TP.HCM, cụm thời tiết/giao thông). Đo lại trên 6/6 biến thể GT trước khi tin.

**Ước lượng: 0,5 ngày. Kỳ vọng nhỏ, nhưng không tốn gì.**

---

## 4. Thứ tự đề nghị cho máy 4 GB

| Tuần | Việc | Vì sao thứ tự này |
|---|---|---|
| 1 | **U3** (hỏi BTC) — gửi ngay ngày đầu | Câu trả lời mất thời gian chờ, gửi sớm nhất có thể |
| 1 | **U5** (sửa tài liệu) · **U4** (vá validator) | Rẻ, gỡ rủi ro ngay, không phụ thuộc ai |
| 1 | U7 (thử lại so400m) | 1 giờ, có thể lật cả một mảng kế hoạch |
| 1–2 | **U1** (annotate Q&A + TRAKE) | Việc dài nhất, khởi động sớm |
| 2 | **U2** (chạy thật 2 nhánh) | Ngay khi U1 có ~10 query đầu, đừng đợi đủ 40 |
| 2–3 | U6 (loader precompute) | Song song, chờ file từ máy 32 GB |
| 3 | U8 (runbook) · U9 (lexicon) | Sau khi UI của T1 hình thành |

---

## 5. Ranh giới với máy 32 GB — đừng giẫm chân

| | Máy 4 GB (file này) | Máy 32 GB ([Plan32GB.md](Plan32GB.md)) |
|---|---|---|
| GT Q&A/TRAKE | ✅ U1 annotate | — |
| Nhánh Q&A/TRAKE chạy thật | ✅ U2 (corpus CLIP) | chạy lại trên fusion 3 nhánh sau |
| Nối AIC ra API/UI | ❌ (không nạp nổi so400m để test full) | ✅ T1 |
| Precompute | ✅ U6 **loader** | ✅ T2 **producer** |
| Validator, tài liệu, luật, runbook | ✅ U3, U4, U5, U8 | — |
| OCR, re-embed, VLM | ❌ | T5/T6 (và phần lớn cần GPU thuê) |

---

## 6. Tài liệu liên quan

- [Plan32GB.md](Plan32GB.md) — việc song song trên máy khỏe
- [tongketfinaltest.md](tongketfinaltest.md) — nghiệm thu PR #57
- [FinalTest.md](FinalTest.md) — bản bàn giao gốc (⚠️ §2, §4, §7 có chỗ đã lỗi thời — xem U5)
- [aic2025_rules_research_2026-08-08.md](aic2025_rules_research_2026-08-08.md) — luật 2025, nguồn Codabench
- [Problem.md](../Problem.md) — backlog blocker + acceptance
