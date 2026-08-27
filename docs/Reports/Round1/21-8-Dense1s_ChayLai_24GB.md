# Dense-1fps — việc chạy lại · máy 24 GB + RTX 5060

> Soạn 21/8/2026, sau khi soi gói bàn giao `dense1s_final` (corpus + evidence + 3 report).
> Bản này **không phủ nhận** công việc extract — phần đắt tiền đã xong và sạch.
> Nó sửa **một bước hậu kỳ chạy bằng CPU trong vài phút**, và bổ sung **một phép đo bị thiếu**.

---

## 0. Đọc cái này trước: extract của bạn đạt

Tôi đã kiểm độc lập, không dựa vào report trong gói:

| Kiểm | Kết quả |
|---|---|
| `sha256` của `features.npy` / `rows.jsonl` vs `meta.json` | **khớp chính xác** |
| Phủ video | **873/873**, 470.804 dòng, không video nào thiếu, không video nào ngắn hơn span keyframe BTC |
| Embedding | L2-norm = 1.000000 toàn bộ mẫu, **0 NaN**, **0 dòng rỗng** |
| `frame_idx` trùng lặp trong cùng video | **0** |

`decode_manifest.jsonl` (cổng fail-closed §3.3 của `18-8-24GB.md`) **không có trong gói**,
nên tôi tự dựng lại cổng đếm từ `rows.jsonl` đối chiếu `map-keyframes-aic25-b1` — **và nó pass**.
Vẫn xin file gốc để vào evidence, nhưng đây không phải blocker.

Hai sai lệch nhỏ so với spec, **không cần chạy lại decode vì chúng**:

- **`dtype` = `float32`, spec yêu cầu `float16`** → 2,1 GB thay vì ~1,1 GB. Gấp đôi chi phí
  chuyển máy và RAM thường trú. Sửa được bằng một lần cast, không cần encode lại.
- **30 video (toàn fps 29,97)** ghi `frame_idx` là chỉ số decoder thật, lệch **+1** so với
  `floor(t × fps)`. Nằm trong dung sai ±1 mà BTC chấp nhận (kết quả B4) → **bỏ qua được**.

---

## 1. Vì sao phải chạy lại: đo trên fusion thì dense **thua**

Gói bàn giao **chưa từng đo Final Score của fusion** — `21-8-dense1fps-runtime.md` chỉ đo
latency và RSS. Nhưng gói có kèm hai file kết quả fusion, nên chấm được ngay:

```
.\.venv\Scripts\python.exe scripts\aic_eval.py evidence\service_dense_valid.csv --gt data\eval\aic_ground_truth_btc.jsonl
```

| Fusion — đường **thật sự đi nộp** | Mean Final | R@1 | R@5 | R@20 | R@50 | R@100 |
|---|---:|---:|---:|---:|---:|---:|
| baseline | **0,4980** | 0,250 | 0,390 | 0,550 | 0,630 | 0,670 |
| dense-1fps | **0,4720** | 0,190 | 0,360 | 0,520 | 0,610 | 0,680 |
| delta | **−0,0260** | −0,060 | −0,030 | −0,030 | −0,020 | +0,010 |

Câu chuyện "recall sâu tăng" ở Gate A **không sống sót qua fusion**. Fusion 3 nhánh vốn đã
tự lấy lại recall sâu từ arm1+arm3; dense không thêm được gì ở đó mà mất precision ở mọi
tầng nông. Đây là con số quyết định, không phải bảng arm-level.

---

## 2. Nguyên nhân — và **lỗi nằm ở tài liệu, không phải ở bạn**

Re-shot dense dùng ngưỡng **0,980 → 215.868 shot**. Baseline có **80.776 shot trên đúng
873 video đó**. Shot là **thuộc tính vật lý của video**: lấy mẫu dày hơn không thể sinh ra
gấp 2,7 lần số shot. Ở 0,980 thì một "shot" ≈ 2,2 giây — đó là cái *bucket*, không phải shot.

Hệ quả đo trực tiếp trên top-20 của fusion:

| | video khác nhau / top-20 | cặp frame cách nhau < 5 s trong cùng video |
|---|---:|---:|
| baseline | 13,81 | 0,85 |
| dense | **11,33** | **4,25** |

Dense đốt **~4/20 slot** vào frame gần trùng nhau. Cơ chế: mỗi "shot" chỉ còn ~2 frame, nên
các frame gần-giống-hệt rơi vào **các shot khác nhau** và bước diversify-across-shot cho qua hết.

**Gốc rễ:** [`18-8-24GB.md`](18-8-24GB.md) §4.2 bảo nhắm **tỉ lệ** 0,456 shot/frame
(~213.000 shot) và dự đoán "ngưỡng đúng sẽ **cao hơn** 0,883". **Cả hai đều sai.** Bạn làm
đúng y lời — hit 215.868. Tỉ lệ shot/frame không phải bất biến khi đổi mật độ lấy mẫu;
**số shot tuyệt đối** mới là.

Sweep lại trên chính `features.npy` của bạn (bản dựng lại của tôi tái lập **chính xác**
215.868 ở ngưỡng 0,98, nên số dưới đây tin được):

| ngưỡng | shot | shot/frame |
|---:|---:|---:|
| 0,85 | 69.218 | 0,147 |
| **0,88** | **83.115** | **0,177** |
| 0,90 | 94.149 | 0,200 |
| 0,92 | 107.156 | 0,228 |
| 0,96 | 150.227 | 0,319 |
| 0,98 | 215.868 | 0,459 |

**0,88 → 83.115 shot ≈ 80.776 của baseline.** Tức là **0,883 vốn đã đúng** và chuyển thẳng
sang lưới 1 s được.

---

## 3. Việc phải làm

### Bước 0 — 🔴 Tái lập baseline trước, đừng so gì cả · ~30 phút

Đây là việc **đầu tiên** và nó chặn mọi thứ phía sau.

Bảng Gate A của gói ghi `arm2-baseline = 0.3740` và `arm3-baseline = 0.3000`. Nhưng số đã
ghi sổ của team, trên **đúng corpus `data/aic_corpus_so400m_reshot` đó** và **đúng bộ GT đó**
(`Plan32GB_5Tasks_Final_Report.md:253`):

| arm | số đã ghi sổ | gói của bạn | lệch |
|---|---:|---:|---:|
| arm2 (so400m EN) | **0,4260** | 0,3740 | −0,052 |
| arm3 mean (so400m VI) | **0,3420** | 0,3000 | −0,042 |
| arm3 plain | 0,2860 | — | — |
| fused, arm3 mean | **0,5240** | — | — |
| fused, arm3 plain | **0,5040** | 0,4980 (service) | −0,006 |

**Cả hai nhánh baseline đều thấp hơn.** Không phải một arm lệch — cả harness lệch. Chừng nào
chưa tái lập được `0,4260`, mọi delta trong gói chỉ so được nội bộ, và câu "dense ≥ baseline
hiện tại" là chưa có căn cứ.

Hai đầu mối cụ thể, kiểm theo thứ tự:

1. **Query file bị trộn EN+VI.** Đây là khuyết tật B2 đã ghi ở
   `Round1_Baseline_Final_Rehearsal_2026-08-18.md:57`: nếu arm1/arm2 nhận
   `queries_pack.jsonl` (merged EN+VI) thay vì file **EN-only**, chúng **âm thầm chạy lexical
   tiếng Việt** và điểm tụt mà không báo lỗi. `0.3740` tình cờ **đúng bằng** số arm2
   *trước* khi re-shot (`Problem.md:371`) — đáng nghi, kiểm cái này trước.
   Lệnh đúng ở `Round1_...:74`: `--queries-file <EN-only>`.
2. **arm3 chunking.** Report của bạn ghi arm3 dùng `query_chunking=mean` (⇒ phải ra 0,3420),
   nhưng fusion baseline của bạn 0,4980 lại gần `0,5040` = **arm3 plain**. Hai chỗ này mâu
   thuẫn nhau — chốt lại một cấu hình rồi ghi vào report.

**Cổng bước 0:** chạy được `arm2 = 0,4260` và `fused = 0,5040` (hoặc 0,5240) trên máy bạn.
Đạt thì đi tiếp. **Không đạt thì dừng và báo** — chạy lại Gate A trên harness lệch chỉ tốn
thêm một ngày.

### Bước 1 — Re-shot lại ở đúng granularity · ~10 phút, **CPU, không đụng GPU**

Không phải encode lại. Script này chỉ đọc `features.npy` và ghi lại cột `shot_id`.

```
.\.venv\Scripts\python.exe scripts\aic_reshot_corpus.py --in-dir data\aic_corpus_dense1s --sweep 0.85,0.87,0.88,0.89,0.90 --time-gap 8.0
```

Ghi output vào `runs/dense1s/reshot_sweep.json` (file này cũng thiếu trong gói). Rồi:

```
.\.venv\Scripts\python.exe scripts\aic_reshot_corpus.py --in-dir data\aic_corpus_dense1s --target-shots 80776 --time-gap 8.0 --out-dir data\aic_corpus_dense1s_reshot088
```

- Dùng `--target-shots`, để nó binary-search. **Kỳ vọng ngưỡng tìm được ≈ 0,877–0,883.**
  Ra ngoài khoảng đó thì dừng, báo trước khi đi tiếp.
- **Giữ nguyên** `data\aic_corpus_dense1s_reshot` (bản 0,980). Ghi ra thư mục **mới** để còn
  so ba chiều: baseline / dense@0,98 / dense@0,88.
- **Đừng** truyền `--skip-hash-check`. Mặc định là kiểm hash — cứ để nó kiểm.

### Bước 2 — Gate A lại, và lần này **có cột fusion**

Cùng query, cùng encoder, cùng scorer, cùng số slot. Chỉ đổi corpus.

```
.\.venv\Scripts\python.exe scripts\aic_eval_matrix.py arm2-baseline=runs\dense1s\ab\arm2_baseline.csv arm2-dense088=runs\dense1s\ab\arm2_dense088.csv arm3-baseline=runs\dense1s\ab\arm3_baseline.csv arm3-dense088=runs\dense1s\ab\arm3_dense088.csv --baseline arm2-baseline --markdown --out runs\dense1s\gateA_matrix_088.json
```

Rồi **phép đo bị thiếu** — cái này mới là kết luận:

```
.\.venv\Scripts\python.exe scripts\aic_fuse.py arm1.csv arm2_dense088.csv arm3_dense088.csv --k 3 --top 100 -o fused_dense088.csv
.\.venv\Scripts\python.exe scripts\aic_eval.py fused_dense088.csv --gt data\eval\aic_ground_truth_btc.jsonl
```

Làm y hệt cho baseline để có cặp so cùng harness.

**Một lưu ý khi đọc verdict của `aic_eval_matrix.py`:** cột quyết định REJECT là
`NARROW_COLUMNS = ("kf w0.4", "mid w0.4", "rnd w0.4")` (`aic_eval_matrix.py:61`). Lần trước
dense **chỉ thua đúng `kf w0.4`** (−0,0760) trong khi `mid w0.4` +0,1640 và `rnd w0.4` +0,1300.
`kf w0.4` chính là cột thiên vị lưới keyframe BTC nhất. Nên nếu lần này vẫn REJECT **chỉ vì
`kf w0.4`** mà fusion lại thắng, thì **fusion thắng** — ghi rõ chuyện đó ra thay vì đọc
verdict một chiều.

### Bước 3 — Cast `float16` trước khi chuyển máy

Spec §5 tính `features.npy` ~1,1 GB. Bản của bạn 2,1 GB vì `float32`. Cast rồi tính lại
`sha256` và cập nhật `meta.json` (`dtype`, `features_sha256`) — sai bước này thì
`load_corpus(..., verify_hash=True)` fail ở máy 32 GB.

---

## 4. Cổng nghiệm thu

| # | Cổng | Ngưỡng |
|---|---|---|
| 0 | Tái lập baseline | `arm2 = 0,4260` **và** `fused = 0,5040` (hoặc 0,5240) trên máy bạn |
| 1 | Granularity | dense reshot ra **80.000–85.000 shot**, ngưỡng ≈ 0,877–0,883 |
| 2 | **Fusion Final Score** | `fused_dense088` **> 0,5040** (hoặc > baseline bạn tự đo, cùng harness) |
| 3 | Latency | p50 fusion ≤ 3.000 ms — lần trước 680 ms, thừa sức |
| 4 | Hash | `verify_hash=True` pass ở **cả hai máy** |

**Cổng 2 là cổng thật.** Ba cổng kia chỉ nói bạn đã đo đúng thứ.

---

## 5. Báo về gì

- [ ] Bước 0: `arm2` / `arm3` / `fused` tái lập được bao nhiêu; nếu lệch thì **nguyên nhân là
      query file hay chunking**
- [ ] `runs/dense1s/reshot_sweep.json` + **ngưỡng `--target-shots` tìm được** và số shot
- [ ] Bảng Gate A mới (baseline / dense@0,98 / dense@0,88), dán nhãn arm theo `ArmSpec` thật
- [ ] **Fusion Final Score của cả ba** — đây là dòng tôi sẽ đọc trước tiên
- [ ] `decode_manifest.jsonl` (file gốc, cho evidence)
- [ ] Hash sau khi cast `float16`

---

## 6. Không làm

| Không làm | Vì sao |
|---|---|
| Decode/encode lại video | Extract đã sạch, đã kiểm. Đừng đốt thêm một ngày GPU |
| Xoá `data\aic_corpus_dense1s_reshot` (bản 0,980) | Cần nó làm chiều so sánh thứ ba |
| Suy fusion từ điểm arm riêng | `18-8-24GB.md` §6 — và lần này chính chỗ đó làm lệch kết luận |
| Sửa `18-8-24GB.md` §4.2 rồi chạy tiếp | Cứ chạy trước. Tôi sẽ sửa tài liệu sau khi có số |
| Đổi đường nộp sang dense trước hạn 21/8 | **Baseline vẫn là đường nộp.** Dense là candidate |

---

## 7. Một câu hỏi về Gate B

`21-8-dense1fps-gateB.md` §5 ghi **cả `L21_V013` lẫn `L23_V004` đều "exact"** cho cùng một
câu `r1q25`. Hai video khác nhau cùng exact cho một câu KIS thì có gì đó không ổn trong quy
trình review — mà đây lại đúng là **bằng chứng dương duy nhất** của cả Gate B (`r3q29` thì
cả hai candidate đều sai). Ai review câu đó xem lại giúp, và ghi rõ tiêu chí "exact" đang
dùng là gì.

Ngoài ra `gateB_hard_pool.json` cho arm2: `resolved_improved: 1`, `resolved_worse: 1` trên
6 câu resolved — **net bằng 0**. Không đủ để chống lại −0,0260 ở fusion.
