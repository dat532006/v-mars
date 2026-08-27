# B5 — vì sao đường service nóng chậm 1,9× so với runbook

**Ngày:** 2026-08-13 · **Nhánh:** `Cuong/aic-prelim-r1`
**Trạng thái B5:** `CHƯA GIẢI THÍCH ĐƯỢC` → **GIẢI THÍCH ĐƯỢC, chưa chỉ đích danh thủ phạm**

**Kết luận một câu:** 1,9× **không phải** hệ thống chậm đi. Nó là **trung vị bị nhiễm**:
82/100 câu của lần đo mới rơi vào các đợt tranh CPU ở mức hệ điều hành, còn 18 câu chạy
sạch thì **nhanh hơn** số cũ trong runbook. Máy vẫn đạt đúng tốc độ nền như cũ
(1 353 ms so với 1 382 ms — **0,98×**).

Không đo lại gì để đi đến kết luận này. Hai lần đo cũ/mới chạy **cùng 100 câu, cùng cấu
hình** và cả hai đều đã ghi `arms: {arm1, arm2, arm3}` cho từng câu — đủ để phân rã.

| Việc | Ở đâu |
|---|---|
| Phân rã theo arm + theo thời gian | `runs/latency/b5_decompose.py` |
| Tách nhiễu khỏi hồi quy (T1–T4) | `runs/latency/b5_isolate.py` |
| Lấy mẫu CPU lúc đo (chỉ đích danh) | `scripts/aic_cpu_sentinel.ps1` |
| Ghép câu chậm ↔ tiến trình | `runs/latency/b5_join.py` |

Hai file dữ liệu gốc: `runs/t1_service/latency_fused_typed_en.json` (CŨ, 12/8) và
`runs/latency/bench_precomputed/latency_precomputed_en.json` (MỚI, 13/8).

---

## 1. Vì sao lập luận cũ bế tắc

Báo cáo trước bác bỏ giả thuyết screensaver bằng lý lẽ này:

> service chậm **1,9×** còn NMT chỉ chậm **1,25×**. Một nguồn nhiễu CPU dùng chung lẽ ra
> phải kéo cả hai xuống gần bằng nhau.

Lập luận đó **chỉ đúng nếu nhiễu chạy liên tục**. Với nhiễu **theo đợt**, tỉ lệ phụ thuộc
phần thời gian bị phủ, nên một lần chạy dài hơn sẽ **pha loãng** cùng một đợt nhiễu thành
tỉ lệ nhỏ hơn. Hai tỉ lệ khác nhau vì thế là **dự đoán** của giả thuyết nhiễu-theo-đợt,
không phải bằng chứng chống lại nó (§5).

Đó là chỗ B5 mắc kẹt: một tiền đề ngầm ("nhiễu thì phải đều tay") bị dùng để loại bỏ đúng
giả thuyết đang đúng.

---

## 2. Phân rã: 1,9× nằm ở đâu

`python runs/latency/b5_decompose.py`

| arm | CŨ p50 | MỚI p50 | tỉ lệ | đóng góp vào 106,4 s chậm thêm |
|---|---:|---:|---:|---:|
| arm1 (clip + objects) | 105 ms | 126 ms | **1,20×** | 2,3 % |
| arm2 (so400m EN) | 434 ms | 843 ms | **1,94×** | 29,5 % |
| arm3 (so400m VI) | 952 ms | 1 847 ms | **1,94×** | 68,2 % |
| server (tổng) | 1 539 ms | 2 846 ms | 1,85× | |

Thoạt nhìn đây có vẻ là hồi quy đúng model: hai arm dùng chung SigLIP2 so400m chậm **đúng
cùng một hệ số 1,94×**, còn arm1 (model nhỏ) gần như không đổi.

**Nhưng cùng lúc đó, dữ liệu chống lại cách đọc ấy:**

- **17/100 câu lần MỚI *nhanh hơn* lần CŨ** (min 0,39×).
- Chia 10 câu một khối, có khối ở **0,75×**, **0,91×**, **0,94×** — nhanh hơn nền cũ.
- Hệ số biến thiên của tỉ lệ: **0,412** — rất cao.

Một hồi quy ở model/code thì **không khối nào nhanh hơn được**. Vậy phải tách nhiễu ra
trước khi đọc bảng trên.

---

## 3. Bốn phép kiểm tách nhiễu khỏi hồi quy

`python runs/latency/b5_isolate.py`

Mốc "sạch" lấy **từ chính lần chạy MỚI** (không nhìn lần CŨ, để tránh mớm đáp án): câu sạch
là câu chạy ở mức ≤ 1,25 × tốc độ nền tốt nhất mà máy đạt được trong chính lần đó.
→ 18 câu sạch / 82 câu nhiễm.

### T1 — trong nhóm sạch, cả ba arm đều **nhanh hơn** số cũ

| arm | CŨ p50 | **SẠCH** p50 | tỉ lệ | NHIỄM p50 | tỉ lệ |
|---|---:|---:|---:|---:|---:|
| arm1 | 105 | 75 | **0,71×** | 132 | 1,26× |
| arm2 | 434 | 309 | **0,71×** | 874 | 2,01× |
| arm3 | 952 | 598 | **0,63×** | 1 971 | 2,07× |
| server | 1 539 | 983 | **0,64×** | 3 015 | 1,96× |

**Đối chứng nền:** tốc độ nền lần CŨ **1 382 ms**, lần MỚI **1 353 ms** → **0,98×**.

Đây là phép kiểm quyết định. Nếu có hồi quy cấu trúc ở retrieval thì **không câu nào**
chạy nhanh hơn nền cũ được. Thực tế cả ba arm trong nhóm sạch đều ở 0,63–0,71×.
**Không có hồi quy nào. Con số 1,94× của arm2/arm3 ở §2 là ảnh của nhiễu, không phải của model.**

Quy trách 106,4 s chậm thêm: nhóm sạch **−8,1 s**, nhóm nhiễm **+114,5 s**.

### T2 — trong cùng một câu, cả ba arm chậm đồng thời

- **63/82** câu nhiễm có **cả ba** arm chậm >1,3× nền — kể cả arm1, arm hầu như không tính toán gì.
- Chỉ 19/82 có dạng "chỉ hai arm so400m chậm".

Một lỗi ở model so400m **không thể** làm arm1 chậm theo. Chậm đồng thời là dấu hiệu của
nguồn ngoài chiếm CPU.

### T3 — đường không-compute còn chậm hơn đường compute

| | p50 |
|---|---:|
| CŨ | 16,4 ms |
| MỚI, câu sạch | 107,0 ms (**6,52×**) |
| MỚI, câu nhiễm | 73,4 ms (**4,48×**) |

Khoảng cách `client_ms − server_ms` là HTTP + JSON trên localhost — gần như **không chạy
model**. Nó phồng lên **4,5–6,5×**, tức là **nhiều hơn** đường compute (1,9×). Hồi quy
retrieval không thể làm chậm một đường không chạy retrieval. Tranh CPU ở mức lập lịch thì
có, và đúng là làm hại nhiều nhất cho các đoạn ngắn.

> Lưu ý: T3 là phép kiểm **duy nhất** cho tín hiệu bất thường ở nhóm *sạch* (6,52×). Nghĩa
> là ngay cả các câu "sạch" cũng vẫn dính lập lịch giật, chỉ là chưa đủ để đội `server_ms`
> lên. Nền máy hôm 13/8 nhiễu hơn hôm 12/8 **suốt cả lần chạy**; các đợt nặng chỉ là phần nổi.

### T4 — 1,9× và 1,25× không hề mâu thuẫn

Mô hình: `tỉ_lệ = (1 − f) + f × c`, với `f` = phần công việc rơi vào đợt nhiễu,
`c` = hệ số chậm trong đợt (đo từ chính lần MỚI: **c = 2,98**).

| Lần chạy | cũ → mới | tỉ lệ | ⇒ f | ⇒ thời gian bị nhiễu |
|---|---|---:|---:|---:|
| service | 160,8 s → 273,9 s | 1,70× | 35,6 % | ~97 s |
| NMT precompute | 1 071,7 s → 1 342,9 s | 1,25× | 12,8 % | ~172 s |

Lượng nhiễu **tuyệt đối** hai lần chịu cùng bậc độ lớn (97 s vs 172 s, lệch 1,8×), nhưng
lần NMT dài gấp 4,9 lần nên pha loãng thành tỉ lệ nhỏ hơn. Chính xác là cái phải xảy ra.

**T4 là kiểm tra tính nhất quán, không phải bằng chứng về thủ phạm.**

---

## 4. Còn lại gì chưa chứng minh được

**Đã đóng:** "hệ thống retrieval chậm đi 1,9×" — **sai**, bác bỏ được bằng T1.
**Chưa đóng:** *tiến trình nào* gây ra các đợt nhiễu. Screensaver (`ssText3d.scr`, 491 s CPU)
và Zalo (1 067 s) vẫn chỉ là ứng viên. Ảnh chụp process trong báo cáo cũ chụp **sau khi**
bench xong, nên không ghép được với câu nào chậm.

Đó là một lỗ hổng **đo đạc**, không phải lỗ hổng suy luận — và đã vá:

- `scripts/aic_service_bench.py` nay ghi `started_at` tuyệt đối cho **từng câu**, và
  `started_at`/`finished_at` cho cả lần chạy. Trước đây chỉ có `perf_counter`, không có mốc
  giờ tuyệt đối nào → về nguyên tắc không thể ghép với bất kỳ bộ lấy mẫu nào.
- `scripts/aic_cpu_sentinel.ps1` lấy mẫu CPU từng tiến trình mỗi 2 s ra JSONL cùng hệ giờ
  UTC (không cần `psutil` — máy đo không có).
- `runs/latency/b5_join.py` ghép hai file: với mỗi câu chậm, chỉ ra tiến trình nào đang ăn
  CPU **tại đúng thời điểm đó**.

`b5_join.py` cho ba loại kết luận, cả ba đều dùng được:

| Kết quả | Đọc là |
|---|---|
| một tên lặp lại ở các câu chậm | thủ phạm — tắt nó |
| chính python/uvicorn chiếm CPU | không phải nhiễu ngoài; phải tìm ở code/model/thread |
| không tiến trình nào bận mà vẫn chậm | không phải tranh CPU → nghi throttling nhiệt/điện, I/O |

---

## 5. Việc phải làm trên máy 32 GB (chưa chạy được)

Toàn bộ §2–§4 làm trên **máy 4 GB / 2 nhân i3-10110U ở nhà**, chỉ đọc artifact. Máy này
**không nạp nổi** so400m nên **không** chạy lại được bench. Ba bước dưới đây **chưa chạy**:

```bash
powershell -File scripts/aic_cpu_sentinel.ps1 -OutFile runs/latency/sentinel_dirty.jsonl
```

```bash
python scripts/aic_service_bench.py --base http://127.0.0.1:8010 --queries data/eval/queries_btc_vi.jsonl --english data/eval/queries_btc_vi2en_vinai.jsonl --out-dir runs/latency/b5_dirty --tag dirty
```

```bash
python runs/latency/b5_join.py --latency runs/latency/b5_dirty/latency_dirty.json --sentinel runs/latency/sentinel_dirty.jsonl
```

Rồi **lặp lại y hệt** sau khi tắt screensaver + Zalo + Chrome, ghi ra `*_clean.*`. Cặp
bẩn/sạch này biến giả thuyết thành số đo: nếu nền sạch trở lại ~1 550 ms thì thủ phạm được
chỉ đích danh; nếu không thì hướng tranh-CPU sai và phải soi nhiệt/điện năng.

Đường ghép đã được kiểm thử đầu-cuối trên máy này bằng sentinel thật + file latency dựng
sẵn (nó **từ chối** đổ lỗi cho CPU khi độ chậm là ngẫu nhiên) — nên đêm thi không phải gỡ
lỗi công cụ.

---

## 6. Hệ quả cho đêm thi

1. **Số runbook cũ (p50 1 551 ms) vẫn dùng được.** Nền 0,98× chứng minh máy còn đạt được
   nó. Số 2 918 ms là số **của một máy đang bị quấy**, không phải trần năng lực.
2. **Đừng lập ngân sách theo p50.** Đuôi mới là thứ giết: max 6 231 ms, và đuôi do nhiễu
   chứ không do câu khó — nghĩa là nó **kiểm soát được** bằng cách dọn máy.
3. **Dọn máy là hành động có giá trị đo được**, không phải mê tín: ~106 s trên 100 câu,
   tức ~1 s/câu, tức thêm được ~1 lượt chạy lại trong cửa sổ nộp.
4. **Luôn bật sentinel khi chạy thật.** Rẻ (2 s/mẫu) và biến "đêm nay thấy chậm" thành một
   câu trả lời được thay vì một cảm giác.

---

## 7. Ranh giới của báo cáo này

- Nhóm sạch chỉ **18 câu**. Tỉ lệ nền 0,98× vững (hai trung vị của 30 % nhanh nhất), nhưng
  các tỉ lệ 0,63–0,71× theo arm dựa trên n=18.
- `c = 2,98` ở T4 đo từ trung vị nhiễm/sạch của **cùng** lần chạy, rồi đem áp cho lần NMT
  **không** có dữ liệu per-query (chỉ có `wall_s` tổng). f = 12,8 % của NMT là **suy ra**,
  không đo được. Nó chứng minh hai con số **có thể** cùng tồn tại, không chứng minh chúng
  **do cùng một** nguồn.
- Chưa có mẫu CPU nào trùng thời điểm với bench 13/8. Mọi tên tiến trình nêu ra vẫn là ứng
  viên. **Không tên nào bị buộc tội trong báo cáo này.**
- Không loại trừ được throttling nhiệt/điện năng: nó cũng gây chậm theo đợt, cũng đánh cả
  ba arm cùng lúc. T1–T3 phân biệt được "nhiễu vs hồi quy", **không** phân biệt được
  "tranh CPU vs throttling". `b5_join.py` mới làm được việc đó.
