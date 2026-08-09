# Plan32GB.md — Việc cho máy 32 GB RAM

> Viết 2026-08-09, sau khi nghiệm thu PR #57 (`tongketfinaltest.md`).
> **Người nhận:** thành viên có máy 31,61 GB RAM · Intel Core Ultra 5 125H ·
> Intel Arc tích hợp 2 GB (torch **không** dùng được) · C: 21 GB trống ·
> D: 492,6 GB trống · venv Python 3.14.2, `HF_HOME=D:\hf-cache`.
>
> Tài liệu này **chỉ liệt kê việc máy đó làm được**. Việc cần GPU nằm ở §6,
> việc chạy trên máy 4 GB nằm ở [Plan4GB.md](Plan4GB.md).

---

## 0. TL;DR

| | |
|---|---|
| **Vai trò của máy này** | **Máy chủ lực đêm thi** — không phải máy prep dữ liệu |
| **Việc số 1** | **T1: nối `backend/aic/*` ra API + UI.** Đây là thứ duy nhất trong toàn bộ backlog vừa không cần phần cứng mới, vừa ăn ngay ~0,13 điểm |
| **RAM còn là vấn đề không?** | **Không.** Phiên nghiệm thu đo peak so400m = 2,3 GB. Cả 3 model + 2 corpus ≈ 6 GB, dùng chưa tới 1/5 máy |
| **Cái gì mới là vấn đề?** | **Không có GPU** (chặn T7-nhóm) và **băng thông/đĩa** (chặn OCR + video) |
| **Đừng làm gì** | Đừng cố re-embed corpus hay chạy VLM trên CPU — xem §6, đó là 50–150 giờ cho việc 1 giờ trên GPU thuê |

---

## 1. Máy này làm được gì — đã đo, không phải phỏng đoán

Số liệu lấy trực tiếp từ `tongketfinaltest.md` §1 và §4:

| Hạng mục | Đo được trên chính máy này |
|---|---|
| Load so400m text tower | **2.288 MiB peak** (không phải 4,5 GB — đó là cỡ file trên đĩa) |
| arm1 CLIP, 100 query | 38,8 s (**0,39 s/query**) |
| arm2 vinai→so400m, 100 query | ~120 s (**1,2 s/query**) |
| arm3 VI→so400m, 100 query | 103,8 s (**1,04 s/query**) |
| Dịch vinai | **11,50 s/query** — nút thắt lớn nhất, và là **CPU thuần**, không phải swap |
| pytest toàn bộ | 474 passed, 1 skipped, exit 0 |

Ước lượng RAM khi chạy full stack (tính từ shape corpus, 177.321 frame):

```
CLIP corpus   177321 × 512  × 4B = 363 MB
so400m corpus 177321 × 1152 × 4B = 817 MB
reshot corpus  80776 × 1152 × 4B = 372 MB
CLIP text tower                  ≈ 350 MB
so400m text tower                ≈ 2,3 GB
vinai NMT                        ≈ 1,7 GB
------------------------------------------------
tổng                             ≈ 5,9 GB   (còn dư ~25 GB)
```

**Kết luận: RAM dư thoải mái cho mọi việc trong file này.**

---

## 2. 🔴 T1 — Nối `backend/aic/*` ra API + UI  *(ưu tiên tuyệt đối)*

### 2.1 Vấn đề

Repo đang có **hai stack rời nhau**:

| | Ở đâu | Ai gọi được |
|---|---|---|
| Pipeline **có điểm** (vinai→so400m, RRF k=3, chunking, reshot) | `backend/aic/*` + `scripts/aic_*.py` | **chỉ CLI** |
| Pipeline **có UI** (W1–W4) | `backend/search/*` ← `backend/api/routes.py` ← `frontend/` | UI |

Kiểm chứng: `grep -rn "aic" backend/api/ backend/app.py` → **rỗng**.

Hệ quả: cấu hình 0.5240 **không ai lái được bằng tay**. Mà theo phân tích
leaderboard 2025 (§5), lái tay chính là cách 13 đội đạt điểm tuyệt đối.

### 2.2 Vì sao đây là việc đáng giá nhất

Profile R@k của fusion tốt nhất (đo trên artifact `eval_2026-08-07`, cấu hình 0.4880 —
hình dạng giống 0.5240):

| | R@1 | R@5 | R@20 | R@50 | R@100 |
|---|---:|---:|---:|---:|---:|
| Tỉ lệ trúng | 22% | 37% | 55% | 63% | **67%** |

**45/100 query có đáp án nằm trong top-100 nhưng không ở hạng 1.** Người ngồi
duyệt 100 ô ảnh sẽ kéo phần lớn số đó về hạng 1. Không cần model mới, không cần
GPU, không cần dữ liệu mới — chỉ cần đường dây từ `backend/aic` ra UI.

### 2.3 Các bước

**Bước 1 — tách logic khỏi script.** Ba hàm cốt lõi đang nằm trong `scripts/`,
không import được từ API:

| Hàm | Đang ở | Nên chuyển tới |
|---|---|---|
| `run_query`, `build_encoder` | `scripts/aic_search.py:174,209` | `backend/aic/service.py` (mới) |
| `rrf`, `fuse` | `scripts/aic_fuse.py:36,49` | `backend/aic/fusion.py` (mới) |

Giữ nguyên `scripts/*.py` làm CLI mỏng gọi vào package — **không được đổi hành vi
mặc định**. Test hồi quy bắt buộc: chạy lại arm1 với cờ mặc định, file kết quả
phải **byte-identical** với lượt trước (`d990f342…`), đúng như PR #57 §7 đã làm.

**Bước 2 — tầng service giữ model nóng.** Một tiến trình duy nhất nạp sẵn:
CLIP tower + so400m tower + 3 corpus + `objects.jsonl`, rồi phục vụ nhiều query.
Load lạnh so400m mất ~29,7 s → **không được nạp lại mỗi request**.

**Bước 3 — endpoint mới.** Thêm vào `backend/api/routes.py`, **không sửa**
`/search` cũ (giữ đường W1–W4 để so sánh):

```
POST /aic/search    { query_vi, query_en?, arms[], k, chunking }  -> 100 slot có score từng nhánh
GET  /aic/frame/{video_id}/{frame_idx}                            -> ảnh + hàng xóm thời gian
POST /aic/export                                                  -> gọi thẳng export_answers_aic_official
```

**Bước 4 — UI.** `ResultGrid` + `FrameCard` + `TemporalNav` + `SubmitPanel` +
`KeyboardHints` đã có sẵn trong `frontend/src/components/`. Chỉ cần trỏ chúng
sang endpoint mới. Ba thứ **phải có** cho đêm thi:

- **Đổi thứ tự bằng phím** — kéo một ô lên hạng 1 phải là 1 phím, không phải chuột.
- **Hiện nhánh nào đóng góp** cho mỗi ô (arm1/arm2/arm3) — để người biết nên tin ô nào.
- **Xuất thẳng ra zip** qua `aic_pack_submission.py`, không copy tay.

### 2.4 ⚠️ Nút thắt tương tác phải xử lý cùng lúc

Dịch vinai **11,5 s/query**. Người thi sẽ gõ lại truy vấn 3–5 lần cho một câu
khó → mỗi lần chờ ~14 s. Không chấp nhận được.

**Cách gỡ, theo thứ tự rẻ dần:**

1. **Cho UI nhận thẳng tiếng Anh do người gõ** — bỏ qua NMT khi người tự dịch.
   `aic_search.py --query-en-field` đã hỗ trợ đọc cột dịch sẵn; chỉ cần mở ra
   ở tầng API. **Rẻ nhất, gỡ đúng nút thắt, làm ngay trong T1.**
2. Dịch nền: bắn arm3 (VI thuần, không cần NMT) trả kết quả trước trong ~1 s,
   arm1/arm2 chèn vào sau khi dịch xong.
3. Cache bản dịch theo hash truy vấn — người sửa 1 từ thì không dịch lại cả câu.

### 2.5 Tiêu chí xong (DoD)

- [ ] `pytest -q` vẫn 474 passed, exit 0
- [ ] arm1 mặc định qua **đường mới** cho file byte-identical với đường CLI
- [ ] Chạy lại eval qua service: fusion k=3 + chunking `mean` cho arm3 = **0.5240**
- [ ] Từ UI: gõ 1 truy vấn VI → thấy 100 ô → đổi thứ tự → xuất zip → `validate_submission.py --format official_zip` exit 0
- [ ] Đo latency end-to-end trong UI, ghi vào báo cáo (p50/p95, có và không có NMT)

**Ước lượng: 3–5 ngày làm việc.** Đây là hạng mục lớn nhất trong file này.

---

## 3. T2 — Precompute cho máy yếu  *(FinalTest §3.4, vẫn chưa có code)*

PR #57 xác nhận: *"Chưa có code — không producer/loader/CLI"*. Máy 32 GB là
**producer** duy nhất làm được việc này.

Cần xuất 2 thứ:

1. **Embedding truy vấn so400m** cho 100 query hiện có (và mọi query mới) → `.npy`,
   mirror đúng cách `features.npy` làm cho ảnh. Kèm `.meta.json` có sha256 +
   `embed_space` + số dòng, để `load_corpus`-style fail-closed bắt được file stale.
2. **Bản dịch VI→EN** → cột `query_en` trong JSONL, mirror
   `data/eval/queries_btc_vi2en_vinai.jsonl`.

Đẩy cả hai lên Drive. Sau đó **máy 4 GB chạy được fusion đầy đủ mà không nạp model nào**.

> ⚠️ Bẫy đã biết (`tongketfinaltest.md` §5.3): phải dùng file **standalone**
> `queries_btc_vi2en_vinai.jsonl`, **không** dùng bản merged
> `queries_btc_vinai_lexvi.jsonl` — bản merged cho 0.4240 thay vì 0.4260 trên so400m.

**DoD:** máy 4 GB tái lập được **0.5240** chỉ bằng file precompute, không nạp
so400m hay vinai. (Người viết Plan4GB nhận phần loader — xem [Plan4GB.md](Plan4GB.md) §U6.)

**Ước lượng: 0,5–1 ngày.**

---

## 4. T3 — Thêm nhánh fusion phía truy vấn  *(rẻ, chạy được ngay trên CPU)*

Fusion là đòn bẩy mạnh nhất đã đo được của dự án (0.4260 → 0.5040 chỉ nhờ gộp
nhánh). Thêm nhánh **phía truy vấn** thì **tái dùng corpus ảnh cũ** → không cần GPU.

Các nhánh đáng thử, mỗi cái là một lần chạy ~2 phút:

| Nhánh thử | Cách làm | Vì sao có cửa |
|---|---|---|
| Dịch bằng model thứ 2 | NLLB đã có (`queries_btc_vi2en_nllb.jsonl`) | NLLB đơn lẻ kém (0.2700) nhưng **lỗi khác kiểu** vinai → RRF ăn đúng chỗ này |
| Truy vấn rút gọn | Cắt còn 1 câu mô tả cảnh chính | SigLIP context 63 token, 97–100/100 query tràn |
| Chunking `max` cho arm2 | Đã có cờ, mới đo `mean` cho arm3 | `mean` thắng 6/6 ở arm3; arm2 chưa quét |
| Bỏ nhánh kém, tăng trọng số | Quét lại plateau k sau mỗi lần thêm nhánh | Đỉnh k hiện ở 3, có thể dịch chuyển |

> 🔴 **Bắt buộc:** mỗi thay đổi phải đo trên **cả 6 biến thể GT** trong
> `data/eval/variants/`, không chỉ GT gốc. Tiêu chí nhận đã chốt ở PR #57 §8:
> **thắng ở ô cửa sổ hẹp (`w0.4`) thì nhận vô điều kiện; chỉ thắng ở cửa sổ rộng
> thì là đặt cược vào Q-01, phải ghi rõ là có điều kiện.**

**Ước lượng: 1 ngày. Kỳ vọng: +0,02 đến +0,05, không hơn.**

---

## 5. T4 — Diễn tập nộp bài  *(rẻ nhất, rủi ro tránh được lớn nhất)*

### 5.1 Đính chính quan trọng về "time limit 600 s"

`FinalTest.md` §2 và `tongketfinaltest.md` §5.2 đều kết luận *"100 query vượt
time limit 600 s gần 2 lần"*. **Đọc sai.**

Đây là cuộc thi **nộp file kết quả**, không nộp code (`make_programs_available:
false`, đội nộp `.zip` chứa CSV). `execution_time_limit` là ngân sách cho
**container chấm điểm của BTC**, không phải cho đội thi. Cửa sổ thật của đội năm
2025 là **09h–11h59 GMT+7 = 3 tiếng**.

→ 19,2 phút dịch nằm gọn trong 3 tiếng. **Ràng buộc "bắt buộc precompute, phải
có GPU mới dịch live được" không còn là ràng buộc cứng.** T2 vẫn đáng làm (để
máy yếu dùng được), nhưng không còn là chuyện sinh tử.

→ **Vẫn phải xác nhận lại ở phase nộp thử nghiệm** — 10 lượt/ngày trong gần một
tuần, miễn phí, đây đúng là chỗ để kiểm.

### 5.2 Việc

- [ ] Ngay khi BTC mở phase thử nghiệm: nộp **1 bài rác đúng định dạng** để xác nhận
      mapping tên file `q101 → query-101-kis.csv` (hiện vẫn là **suy đoán**, PR #57 §10)
- [ ] Bấm giờ toàn bộ chu trình: nhận query → chạy 3 nhánh → người duyệt → pack → validate → upload
- [ ] Diễn tập luật **`Force_Last`**: nộp bài tốt rồi nộp bài xấu, xác nhận leaderboard lấy bài **cuối**
- [ ] Viết runbook đêm thi từ số liệu đo thật (không dùng số của máy khác)

> 🔴 Ba luật 2025 phải khắc cốt: **lượt cuối được tính** (không phải lượt tốt nhất) ·
> **nộp sai định dạng vẫn tiêu 1 trong 3 lượt** · **leaderboard public chỉ chấm 50% đáp án**
> → tuyệt đối không tune theo điểm public.

**Ước lượng: 0,5 ngày + chờ BTC.**

---

## 6. T5 — Chuẩn bị cho một buổi thuê GPU *(việc máy này làm là soạn, không phải chạy)*

Ba việc sau **không chạy được trên máy này** — không phải vì RAM mà vì không có
GPU dùng cho torch:

| Việc | Trên CPU máy này | Trên 1× RTX 4090 thuê |
|---|---|---|
| Re-embed 177k keyframe bằng encoder mạnh hơn | **50–150 giờ** | ~1 giờ |
| VLM rerank top-100 (Qwen2.5-VL-7B) | 20–100 **phút/query** | vài giây/query |
| OCR toàn corpus | 8–15 giờ (xem T6) | 3–6 giờ |

`PlanCompetition.md` đã tính sẵn: tải ảnh **thẳng vào máy thuê** bằng băng thông
datacenter, chạy gộp, rồi **chỉ tải `features.npy` + index (vài trăm MB) về**.
Tổng **~$20–40 cho cả giải**.

**Việc của máy 32 GB là làm cho buổi thuê đó không lãng phí một phút nào:**

- [ ] Viết sẵn script re-embed chạy theo **shard có checkpoint** (chịu được spot bị cắt)
- [ ] Test toàn bộ script trên **500 ảnh** ở máy này trước — bug phải lộ ở đây, không phải lúc đồng hồ tính tiền chạy
- [ ] Chốt trước encoder nào (EVA-CLIP / InternVideo2 / SigLIP2-giant) — **không quyết lúc đang thuê**
- [ ] Chuẩn bị network volume ~50 GB để không tải lại weights mỗi lần boot

**Ước lượng: 1–2 ngày soạn. Buổi thuê: 4–7 tiếng.**

---

## 7. T6 — OCR (H3), nếu tải được ảnh keyframe

**26/100 query là loại `ocr`** và đang được trả lời bằng CLIP thuần. Đây là
hạng mục lớn nhất chưa động tới.

Máy này **làm được**, nhưng là job qua đêm:

| Điều kiện | Trạng thái trên máy này |
|---|---|
| Đĩa cho 200–300 GB ảnh keyframe | ✅ D: còn 492,6 GB — vừa, nhưng **để trên D:, C: chỉ còn 21 GB** |
| Băng thông tải 200–300 GB | ⚠️ **nút thắt thật**, có thể mất nhiều ngày ở mạng nhà |
| `paddlepaddle` | ❌ không có wheel cho Python 3.14 → **phải dựng venv Python 3.11 riêng** |
| Thời gian chạy 177k ảnh trên CPU | ⚠️ **8–15 giờ** đa luồng |

- [ ] Dựng venv 3.11 riêng trên D:, cài `paddleocr`
- [ ] Chạy thử 1.000 ảnh, đo throughput thật rồi mới ngoại suy
- [ ] Chạy full qua đêm, ghi checkpoint theo video để fail giữa chừng không mất hết
- [ ] Nối kênh OCR vào fusion, đo lại **6/6 biến thể GT**

> ⚠️ `build_aic_objects.py` có tiền lệ xấu (PR #57 §6.3): truncate file đích về
> 0 byte rồi ghi dần trong 66 phút. **Dùng `backend/aic/atomic_io.py`** cho job OCR,
> đừng lặp lại.

**Nếu đằng nào cũng thuê GPU (T5) thì gộp OCR vào buổi đó rẻ hơn nhiều.**

---

## 8. Thứ tự đề nghị

| Tuần | Việc | Cần gì bên ngoài |
|---|---|---|
| 1 | **T1** (nối AIC ra API + UI) | không |
| 1 | T4 phần chuẩn bị (runbook, checklist) | không |
| 2 | **T2** (precompute) → đẩy Drive | không |
| 2 | T3 (nhánh fusion phía query) | không |
| 2–3 | T5 (soạn script cho buổi thuê GPU) | chốt ngân sách |
| 3 | Buổi thuê GPU: re-embed + OCR + VLM | ~$20–40 |
| khi BTC mở | T4 phần diễn tập | phase thử nghiệm |

**T1 chặn mọi thứ phía sau** — vì không có UI thì không luyện được người lái,
mà người lái mới là chỗ ăn điểm lớn nhất.

---

## 9. Kỳ vọng trung thực — làm hết có tới tuyệt đối không?

**Không tự động.** Chi tiết phân tích ở [Plan4GB.md](Plan4GB.md) §1, tóm tắt:

- Điểm **full-auto** 0.52 → 0.95 là **không thực tế**. Không đội nào làm được bằng model thuần.
- 13 đội đạt tuyệt đối ở pack 2 năm 2025 vì **3 tiếng cho ~15 query + người ngồi tìm**.
  Với người trong vòng lặp, **Final Score ≈ tỉ lệ câu người tìm ra**.
- Nghĩa là chỉ **một** chỉ số của model thật sự quan trọng: **R@100 sau khi được
  phép sửa truy vấn nhiều lần**. R@1 gần như không quan trọng.
- Hiện R@100 = 67% (trên GT thiên vị; GT không thiên vị sẽ thấp hơn).

→ **T1 không phải "một cải tiến trong danh sách" — nó là thứ quyết định luật chơi
của mình có giống luật chơi của top hay không.** Mọi việc còn lại chỉ nâng
R@100 để người lái có cái mà lái.

---

## 10. Tài liệu liên quan

- [Plan4GB.md](Plan4GB.md) — việc chạy song song trên máy 4 GB, và §1 phân tích trần thật sự
- [tongketfinaltest.md](tongketfinaltest.md) — nghiệm thu PR #57, mọi số đo của chính máy này
- [FinalTest.md](FinalTest.md) — bản bàn giao gốc (⚠️ §2 và §7 có chỗ đã lỗi thời, xem §5.1 ở trên)
- [PlanCompetition.md](PlanCompetition.md) — ngân sách, lịch thuê máy, sizing SSD
- [aic2025_rules_research_2026-08-08.md](aic2025_rules_research_2026-08-08.md) — luật 2025
