# B7 — Điều tra thiên lệch của GT, và giao thức annotate mù

**Trạng thái blocker B7: VẪN MỞ.** Bản này làm ba việc: đo cho ra thiên lệch đó
lớn tới đâu và nằm ở chỗ nào, dựng giao thức + công cụ để vòng annotate sau
không dính lại, và pre-register vòng đầu tiên. Nó **không** tạo ra một con điểm
sạch nào — chưa có phán quyết mù nào được ghi, vì việc đó cần máy có video
(`D:/AIC_Videos`, tức máy 32GB), không phải máy đang gõ bản này.

Mọi con số dưới đây tái lập được từ artifact đã commit; lệnh nằm ở §6.

---

## 1. Thiên lệch nằm ở đâu — tách làm hai, vì hai cái này sửa bằng hai cách khác nhau

Bản báo cáo trước ghi B7 là "12/12 video GT đều là video engine rank 1". Đúng,
nhưng nói vậy gộp hai thứ khác hẳn nhau vào một dòng.

### 1.1 Thiên lệch chọn mẫu (selection) — toàn phần, đây mới là cái đắt

`data/eval/gt_annotation_queue.jsonl` ghi 88 câu: 12 accepted, 5 rejected, 2
blocked, 69 open. Đối chiếu 12 dòng accepted với `runs/btc_real/fused.csv`:

| | |
|---|---|
| dòng GT KIS | 12 |
| video GT trùng video fused xếp **hạng 1** | **12/12** |
| câu KIS/QA trong bộ BTC-real | 81 |

Một câu engine tìm sai không bao giờ thành dòng GT — nó thành `rejected` (5 câu,
đều là "đã mở đúng frame rank-1, không phải cảnh query mô tả") hoặc nằm `open`.
Nên 0,7833 trả lời đúng một câu hỏi:

> *Với điều kiện engine đã đặt đúng video lên hạng 1, frame rơi vào cửa sổ ±2 s
> bao nhiêu lần?*

Thừa số "engine có tìm ra video hay không" bị **ghim cứng bằng 1,0 do cách chọn
dòng**, không phải do đo. Thêm dòng theo đúng cách cũ chỉ làm con số chặt hơn,
không làm nó thật hơn.

Đo thẳng cái ghim đó: giữ nguyên run, giữ nguyên 12 dòng GT, chỉ đổi mẫu số từ
12 câu đã annotate sang 81 câu thật sự có trong đề:

| mẫu số | Final Score của `fused` |
|---|---|
| 12 câu đã annotate | **0,7833** |
| 81 câu KIS/QA của đề | **0,1160** |

Không con nào trong hai con này là năng lực thật. 0,7833 là cận trên (giả định
69 câu chưa annotate đều dễ như 12 câu kia); 0,1160 là cận dưới (giả định cả 69
câu đều trượt). Khoảng `[0,116 – 0,968]` rộng đến mức vô dụng — và đó chính là
điều phải nói ra: **hiện không biết engine mạnh hay yếu**, chứ không phải "engine
đạt 0,78".

### 1.2 Thiên lệch neo (anchoring) — đo rồi, và nó KHÔNG phải vấn đề chính

Giả thuyết hiển nhiên tiếp theo: người annotate mở frame engine đề xuất rồi ghi
`t` ngay tại đó, nên cửa sổ ±2 s ôm sẵn câu trả lời của engine. Nếu đúng vậy thì
cả 12 câu phải `Final = 1,000`. Thực tế:

| query | frame rank-1 của fused | lệch so với tâm cửa sổ GT | hạng trúng đầu tiên | Final |
|---|---|---|---|---|
| r1q02 | 11345 | +419 | 3 | 0,800 |
| r1q05 | 7940 | +600 | 5 | 0,800 |
| r1q06 | 6400 | +28 | 1 | 1,000 |
| r1q08 | 18327 | −37 | 1 | 1,000 |
| r1q09 | 5050 | −34 | 1 | 1,000 |
| r1q10 | 2986 | −53 | 2 | 0,800 |
| r1q11 | 2914 | −147 | 4 | 0,800 |
| r1q12 | 4480 | −3 | 1 | 1,000 |
| r1q13 | 2820 | −40 | 1 | 1,000 |
| r1q14 | 26831 | −76 | **không có trong top-100** | **0,000** |
| r1q20 | 6075 | −32 | 1 | 1,000 |
| r2q18 | 544 | −483 | 93 | 0,200 |

6/12 câu frame rank-1 nằm **ngoài** cửa sổ GT; ba câu (r1q02, r1q05, r2q18) GT
cách frame engine 419–600 frame; r1q14 không có item nào trong 100 hạng trúng
cửa sổ. Neo không thể loại trừ tuyệt đối, nhưng nếu có thì nó **không quyết
định** — phần thời gian của điểm là do đọc frame thật mà ra. Đây là chỗ duy nhất
trong B7 mà bản trước nói nặng hơn thực tế.

Hệ quả cho việc sửa: khử neo là phần rẻ (xáo thứ tự, giấu arm/rank). Khử chọn
mẫu là phần đắt, và là phần bắt buộc.

### 1.3 Thiên lệch pool — đã hiện ra ngay trên số hiện có

GT lấy từ ứng viên của `fused` cũng bẻ luôn phép so sánh giữa các arm. Chấm cả
bốn run trên đúng 12 dòng GT đó:

| run | Final trên 12 dòng | video đúng ở hạng 1 |
|---|---|---|
| arm1 (clip + objects) | 0,3000 | 6/12 |
| arm2 (so400m EN) | 0,7333 | 12/12 |
| arm3 (so400m VI) | 0,5167 | 9/12 |
| fused | **0,7833** | 12/12 |

Đọc bảng này như "arm1 kém hơn fused 2,6 lần" là sai: 12 dòng GT được sinh ra từ
ứng viên của fused, nên video nào arm1 tìm ra mà fused bỏ sót thì **không có
trong GT để mà tính điểm**. Đây là pool bias kinh điển, và nó phạt đúng cái arm
không góp vào pool.

Một chi tiết cho thấy chuyện này không lý thuyết: ở r1q02, frame hạng 1 của arm2
là `L21_V029 f10908`, **nằm trong** cửa sổ GT `[10866, 10986]`; frame hạng 1 của
fused là `f11345`, nằm ngoài. Trên câu đó phép fusion làm hỏng thứ arm2 đã đúng.

---

## 2. Giao thức annotate mù — năm quy tắc

Cài trong `scripts/aic_gt_blind.py`, không phải quy ước miệng.

1. **Rút mẫu trước, chốt bằng seed.** Mẫu câu được rút từ seed *trước khi* nhìn
   bất kỳ ứng viên nào, và `manifest.json` (commit trước khi chấm) ghi lại seed +
   danh sách câu. Mẫu số từ đó là bất biến.
2. **Câu không giải được vẫn nằm trong mẫu số, và ăn 0.** Đây là quy tắc đắt
   nhất và cũng là quy tắc chính: nó chặn đúng con đường đã đẻ ra 0,7833.
3. **Pool nhiều arm, giấu danh tính.** Ứng viên là hợp của top-k mọi arm cộng một
   arm metadata. Worksheet chỉ có `item_id`/`video_id`/`frame_id` — không tên
   arm, không hạng, thứ tự đã xáo bằng seed riêng cho từng câu. `item_id` băm từ
   nội dung nên sắp theo nó cũng không dựng lại được thứ hạng.
4. **Chặn số điểm vào trên mỗi video** (mặc định 2). Không phải để tiết kiệm: nếu
   ba arm cùng đẩy một video lên thì video đó chiếm nhiều dòng trong worksheet
   hơn hẳn, và sự đồng thuận của engine lẻn về đúng chỗ vừa đuổi đi, dưới dạng số
   lượng dòng.
5. **`t` phải tìm bằng biên, không nhận frame được gợi ý.** Frame trong pool chỉ
   là điểm vào để mở contact sheet; `t` là frame đầu/cuối thoả mô tả, và vẫn phải
   qua `t_repro` + `scripts/aic_gt_verify.py --decode` như R7 đã bắt.

### Arm metadata — contributor duy nhất không nhìn embedding

Ba arm neural đều là mô hình thị giác; gộp chúng lại vẫn không ai cãi được ai về
một video mà cả ba cùng bỏ sót. Arm metadata xếp hạng bằng term hiếm dùng chung
giữa query và `title`/`description` trong `media-info` của BTC — chính cái luật
tay mà `aic_btc_real_triage.py` đã dùng ("panna cotta" 1 title thì quyết được,
"kho" 41 title thì không, ngưỡng `--metadata-max-df 10`).

Nó yếu, và phải nói rõ nó yếu: đo trên 12 dòng GT sẵn có, nó đưa được video đúng
vào top-2 cho **4/12** câu, top-5 cho **4/12**. Nhưng 4 câu đó là 4 câu pool có
được mà không cần hỏi embedding nào. `keywords` bị loại khỏi index vì trên corpus
này nó là boilerplate cấp kênh, lặp nguyên văn giữa mọi video cùng kênh — đo ra
thay đổi 0 dòng.

---

## 3. Cái giao thức này KHÔNG sửa được

- **Pool bias vẫn còn.** Khoảnh khắc không arm nào lôi ra thì không ai chấm, nên
  pool vẫn có thể nịnh cả bốn arm cùng lúc. Arm metadata thu hẹp chứ không đóng.
  Đóng hẳn thì phải duyệt vét cạn 873 video/câu — không ai ở đây trả nổi.
- **25 câu không phân biệt được hai hệ gần nhau.** `score` in kèm khoảng tin cậy
  95% bootstrap trên câu, và hai hệ có khoảng chồng nhau thì mẫu này **chưa** tách
  được chúng, mean có cách nhau bao nhiêu cũng vậy.
- **TRAKE ngoài phạm vi vòng này.** 7 câu TRAKE còn kẹt ở B1/B2 (sự kiện BTC mô
  tả không có trong bản video đã ship); pool cho chúng cần lược đồ nhiều sự kiện,
  chưa làm.
- **Niêm phong là quy trình, không phải mật mã.** Không gì ngăn người annotate mở
  `key.jsonl`. Cái công cụ bảo đảm được: worksheet không mang hạng dưới bất kỳ
  dạng nào, và `manifest.json` ghim sha256 của key trước — nên một cái key bị sửa
  sau khi chấm là chuyện *nhìn thấy được*.

---

## 4. Vòng r1 đã pre-register

`runs/blind_r1/` (đã commit, đã ghi vào `runs/EVIDENCE_SHA256.txt`):

| | |
|---|---|
| seed | `20260813` |
| mẫu | 25/81 câu KIS/QA |
| depth | top-5 mỗi arm (arm1, arm2, arm3, fused) + metadata depth 2 |
| pool | 321 điểm vào, trung bình 12,84/câu |
| trong đó điểm vào cấp video (từ arm metadata) | 48 |
| `key.jsonl` sha256 | `86d1a8f5cdb28deb…` |

Chi phí annotate: 321 contact sheet. Đây là con số đáng để nói ra, vì báo cáo
trước xếp đường này vào loại "tốn người" rồi dừng — 321 lần decode một frame là
việc một buổi, không phải một tuần.

**Chưa có phán quyết nào trong này.** `worksheet.jsonl` còn nguyên `verdict:
null`.

---

## 5. Bảng kế toán mà `score` in ra

Chạy thử ngay bây giờ, với **GT cũ (đã thiên lệch)** cắm vào — không phải kết quả
mù, chỉ để thấy hình dạng của phép kế toán:

```
Registered denominator: 25 queries (seed 20260813)
  resolved by annotation: 4
  unresolved -> score 0 : 21

system  Final (registered)            95% CI  Final (resolved only)
-------------------------------------------------------------------
arm1               0.0480    [0.000, 0.128]                 0.3000
arm2               0.1520    [0.032, 0.304]                 0.9500
arm3               0.0960    [0.000, 0.208]                 0.6000
fused              0.1520    [0.032, 0.304]                 0.9500
```

Cùng một run, cùng một GT, hai cột chênh nhau **6,25 lần**. Cột phải là dạng số
mà B7 nói tới: nó lặng lẽ bỏ 21 câu không giải được ra khỏi mẫu số, nên nó chỉ có
thể đẹp lên. Cột trái giữ đủ 25 câu.

---

## 6. Chạy lại

```bash
python -m pytest tests/test_aic_gt_blind.py -q
```

Dựng lại đúng pool đã pre-register (phải ra y hệt sha256 ở §4):

```bash
python scripts/aic_gt_blind.py pool --run-dir runs/btc_real --queries runs/btc_real/queries_kisqa.jsonl --sample 25 --seed 20260813 --depth 5 -o runs/blind_r1
```

Trên máy có video, sinh contact sheet cho từng điểm vào rồi chấm tay:

```bash
bash runs/blind_r1/probe_commands.txt
```

Chấm theo mẫu số đã đăng ký (thay `--gt` bằng GT mù khi có):

```bash
python scripts/aic_gt_blind.py score --manifest runs/blind_r1/manifest.json --gt data/eval/gt_btc_real_kis.jsonl --run-dir runs/btc_real --reveal
```

`--reveal` chỉ mở key sau khi phán quyết đã đóng băng; nó in mỗi arm góp bao
nhiêu item và bao nhiêu trong đó không arm nào khác đề xuất — thước đo gần nhất
cho phần pool bias còn lại.

---

## 7. Việc còn lại của B7

| việc | ai làm được | trạng thái |
|---|---|---|
| Chẩn đoán, tách selection/anchoring/pool, có số | máy nào cũng chạy | **xong** |
| Giao thức + công cụ + test | máy nào cũng chạy | **xong** (18 test) |
| Pre-register vòng r1 (seed, mẫu, pool, niêm phong) | máy nào cũng chạy | **xong** |
| Chấm 321 điểm vào ra phán quyết mù | **cần máy có `D:/AIC_Videos`** | **chưa** |
| Ra Final Score không thiên lệch kèm CI | sau bước trên | **chưa** |

B7 đóng được khi và chỉ khi có hai dòng cuối. Tới lúc đó, **0,7833 vẫn phải đọc
là chẩn đoán có điều kiện**, và bất cứ chỗ nào trích nó mà không kèm mẫu số 12/81
là trích sai.
