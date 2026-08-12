# Kế hoạch thi đấu & thuê máy — AIC 2026 (vòng sơ tuyển)

> Lập ngày: 2026-08-05 · Ràng buộc: **self-host, cấm API ngoài** · Mọi query understanding + VLM phải chạy local.

## 0. Lịch thi & đồng hồ đếm ngược

| Mốc | Ngày giờ | Còn cách hôm nay |
|---|---|---|
| **Đợt 1** | 19g30 **21/8** | ~16 ngày |
| **Đợt 2** | 19g30 **28/8** | ~23 ngày |
| **Đợt 3** | 19g30 **4/9** | ~30 ngày |

3 đợt sơ tuyển → thắng vào bán kết. Điểm cộng dồn/lấy tốt nhất tuỳ thể lệ → **phải xác minh** (xem §1).

> ### ⚠️ Cập nhật 2026-08-08 — nghiên cứu luật AIC 2025 ([chi tiết](aic2025_rules_research_2026-08-08.md))
>
> **1. ~~Giờ nộp có thể sai.~~ → ĐÃ CHỐT (cập nhật 2026-08-10).** Group BTC **đã
> công bố**: **19g30 các ngày 21/8, 28/8, 4/9**
> ([btc_email_questions_2026-08-09.md](../btc_email_questions_2026-08-09.md)). Mốc
> trong bảng trên **đúng**, giữ nguyên; nghi ngờ dựa trên cửa sổ 02:00–06:00 UTC
> của **2025** không còn áp dụng cho 2026. Runbook §2 tính theo 19g30.
>
> **1b. Cái vẫn CHƯA biết — đừng gộp vào mục 1.** Ngày/giờ đã chốt không có nghĩa
> là thể thức từng đợt đã rõ. Câu 3 trong mail gửi BTC vẫn đang chờ trả lời:
> **mỗi đợt kéo dài bao lâu**, **tối đa bao nhiêu lượt nộp**, và **tính lượt cuối
> hay lượt tốt nhất**. Vế cuối đặc biệt nặng vì `Force_Last` của 2025 (mục 2).
>
> **2. "Điểm cộng dồn hay lấy tốt nhất" — 2025 là _không cái nào_.** Leaderboard
> chạy rule `Force_Last`: **lượt nộp cuối cùng được tính**, kể cả khi nó tệ hơn
> lượt trước. Mỗi gói query có **3 lượt**, và **nộp sai định dạng vẫn tiêu một
> lượt**. → runbook tối thi phải có quy tắc "không nộp thêm sau bài tốt trừ khi
> chắc chắn hơn".
>
> **3. Điểm public không phải điểm thật.** Public leaderboard chỉ chấm **50%**
> đáp án; xếp hạng thật dùng 100%. Không tune theo public.
>
> **4. Có phase nộp thử nghiệm riêng** (2025: 10 lượt/ngày, ~1 tuần trước lượt
> tính điểm) → chỗ burn-in định dạng **miễn phí**, phải dùng.
>
> **5. Quy mô dữ liệu đầy đủ 2025 = 1.478 video / 324 giờ** (batch 1 hiện có 873)
> → ảnh hưởng cỡ SSD ở §4/§5.

---

## 1. Quyết định cốt lõi phải chốt TRƯỚC — quyết định toàn bộ chi phí

> **Vòng sơ tuyển có bắt buộc chạy VLM local lúc thi, hay chỉ retrieval + submit đáp án?**

- **Nhánh A — chỉ retrieval:** 3 tối thi chạy trên **laptop, không cần cloud GPU**. Bền nhất, không phụ thuộc mạng datacenter. GPU chỉ dùng cho prep offline.
- **Nhánh B — cần VLM lúc thi:** 3 tối thi cần **1× GPU 24GB on-demand** (Qwen2.5-VL-7B / InternVL2-8B), hoặc máy có sẵn của team.

**Việc #1, làm ngay hôm nay:** đọc thể lệ, xác định A hay B. Song song **hỏi team ai có GPU 24GB tại chỗ** (3090/4090) → nếu có, Nhánh B gần như miễn phí và an toàn nhất.

Nguyên tắc xuyên suốt: **tách bạch 2 chế độ thuê** — prep chịu gián đoạn (spot rẻ) vs live không được gián đoạn (on-demand). Không bao giờ thuê 1 máy chạy suốt 3 tuần.

---

## 2. Kế hoạch theo mốc thời gian

### Giai đoạn 0 — Chuẩn bị & khoá thể lệ (5–7/8)

| Ngày | Việc | Máy | Ghi chú |
|---|---|---|---|
| 5/8 | Chốt Nhánh A/B từ thể lệ; hỏi GPU team; mở tài khoản RunPod + Vast, nạp credit | — | 0 chi phí máy |
| 5/8 | Đặt mua **SSD rời 1TB** dùng chung team (~500–800k₫) | — | Storage keyframe + backup |
| 6–7/8 | Viết & test **script prep** (embed + OCR + build index) trên tập nhỏ (~5 video) trước khi thuê máy to | Laptop/Colab free | Debug trên máy rẻ, đừng debug trên máy tính tiền |

**Ra khỏi giai đoạn:** script prep chạy đúng end-to-end trên tập nhỏ; đã biết Nhánh A hay B.

### Giai đoạn 1 — Prep đợt 1 (8–12/8)

| Ngày | Việc | Máy | Chi phí |
|---|---|---|---|
| 8/8 | Tạo **network volume ~50GB trên RunPod** (weights VLM + dịch + code) | RunPod volume | ~$5–10/cả giải |
| 8/8 | Đóng **1 Docker image/template** cố định để boot lặp lại y hệt 3 lần | — | — |
| 9–10/8 | **Re-embed 350k keyframe** (~1h) + **OCR tiếng Việt** (~3–6h) trên máy thuê. Tải ảnh **thẳng vào máy thuê** (băng thông datacenter), không qua laptop | 1× **RTX 4090** spot, ≥8 vCPU, 32–64GB RAM, 1TB NVMe | ~$20–40 |
| 10/8 | Precompute **dịch VI→EN** toàn bộ query mẫu (envit5 / NLLB distilled) → cache JSONL. Cắm vào `query_lang.query_texts` khi `vector_lang=="vi"` (điểm B6) | Cùng máy | gộp |

> ✅ **Đã cắm 2026-08-07** (sớm 3 ngày, tại quán net, $0 — không cần máy thuê):
> `query_lang.query_texts(en_field=...)` + `aic_search.py --query-en-field` đọc
> thẳng cột dịch sẵn (vinai) vào kênh vector trong khi `query_vi` gốc vẫn giữ
> kênh lexical (đúng thiết kế B6, khác bản nháp cũ làm mất kênh VI). Tái lập
> đúng 0.3860, **không nạp NMT lúc search**. Chi tiết:
> [h1_h2_results_2026-08-07.md](h1_h2_results_2026-08-07.md).
| 11/8 | Tải về **chỉ** `features.npy` + `rows.jsonl` + index (vài trăm MB). Ảnh gốc để lại SSD rời / bỏ sau embed | — | — |
| 11/8 | **Tắt máy thuê** ngay khi xong | — | Dừng tính tiền |

> ⚠️ Nút thắt là **CPU decode JPEG**, không phải GPU → chọn máy ≥8 vCPU. Dùng **spot** vì bước này chịu được gián đoạn (checkpoint theo shard).

**Ra khỏi giai đoạn:** có `features.npy` + index + cache dịch chạy được offline; volume RunPod đã nạp weights; template sẵn sàng.

### Giai đoạn 2 — Test & dry-run (13–18/8)

| Ngày | Việc | Máy |
|---|---|---|
| 13–15/8 | Chạy full pipeline retrieval trên **laptop**; đo latency, kiểm chất lượng top-k; sửa query understanding | Laptop |

> ✅ **Chất lượng top-k đã đo sớm 2026-08-07** (chưa đo latency): fusion RRF k=3
> ba nhánh (vinai→CLIP+objects, vinai→so400m, VI→so400m) đạt **0.5040** trên
> 100 query VI verified — sau khi hiệu chỉnh lại ngưỡng shot cosine của so400m
> (0.80 → 0.883, tune riêng cho CLIP bị kế thừa nhầm sang so400m; xem P2-05 ở
> [Problem.md](../Problem.md)). Từ mốc 0.4880 hôm trước lên **0.5040 = 122% trần
> tiếng Anh so400m (0.4140)**, ổn định qua k∈{1,2,3}. Latency (H5) vẫn chưa đo.
| 16/8 | (Nếu Nhánh B) **Dry-run GPU on-demand**: spin up → mount volume → load VLM → 1 query full pipeline. Bấm giờ boot→sẵn sàng | RunPod on-demand (~1h, ~$0.5) |
| 17/8 | Viết **checklist runbook tối thi** (in ra giấy): model load OK, index OK, dịch OK, submit endpoint OK, provider dự phòng | — |
| 18/8 | Tập dượt thao tác nộp đáp án theo đúng format & giao diện thi | — |

**Ra khỏi giai đoạn:** biết chính xác thời gian boot; có checklist; đội thạo thao tác nộp.

### 🎯 20–21/8 — Đợt 1

| Thời điểm | Việc |
|---|---|
| 20/8 tối | Kiểm tra lần cuối: laptop (Nhánh A) / hoặc test spin-up (Nhánh B). Sạc pin, mạng dự phòng (4G) |
| **21/8 18:00** | (Nhánh B) Spin up on-demand, mount volume, load model, **chạy 1 query thử full pipeline**. KHÔNG boot lúc 19:29 |
| 18:30–19:30 | Máy warm, cache nóng, chạy checklist, đội ngồi sẵn |
| **19:30** | **Thi đợt 1** |
| ~22:00 | Hết trận. (Nhánh B) Snapshot nếu có cải tiến → **tắt máy** |

### Giai đoạn 3 — Cải tiến giữa 2 đợt (22–27/8)

| Ngày | Việc | Máy |
|---|---|---|
| 22/8 | Rút kinh nghiệm đợt 1: query nào miss, cần thêm OCR/model gì | Laptop |
| 23–25/8 | Nếu cần **re-run prep** (đổi model embed, thêm feature) — chỉ chạy lại phần thay đổi | 4090 spot, vài giờ (~$10–20) |
| 26–27/8 | Test lại end-to-end + dry-run nếu Nhánh B | Laptop / on-demand 1h |

### 🎯 28/8 — Đợt 2
Lặp lại runbook 21/8 (mount cùng volume + template → boot nhanh 5 phút).

### Giai đoạn 4 — Cải tiến (29/8–3/9)
Như Giai đoạn 3. Ưu tiên fix điểm yếu lộ ra ở đợt 2.

### 🎯 4/9 — Đợt 3
Lặp lại runbook. Sau đợt 3: nếu vào bán kết → chuyển sang kế hoạch chung kết (có thể bắt buộc VLM local tại chỗ, xem §5).

---

## 3. Chiến lược thuê máy theo chế độ

| | **Prep (offline)** | **Live (tối thi)** |
|---|---|---|
| Khi nào | 9–11/8, 23–25/8, 30/8–2/9 | 21/8, 28/8, 4/9 |
| Việc | Re-embed, OCR, build index | (Nhánh B) VLM rerank/QA |
| Chịu gián đoạn | **Có** → spot rẻ | **Không** → on-demand |
| Provider | **Vast.ai spot** (rẻ nhất) | **RunPod on-demand** / **máy team** |
| Ưu tiên | Rẻ nhất | Ổn định ≫ rẻ |

**Provider:**
- **Vast.ai** — rẻ nhất cho prep, độ tin cậy tuỳ host → chấp nhận được vì prep chịu gián đoạn.
- **RunPod** — UX tốt, có persistent volume, on-demand ổn định → dùng cho tối thi. Mở sẵn **provider dự phòng** phòng khi hết 4090 đúng 19g30.
- **Máy local của team (3090/4090 24GB)** — nếu có, **ưu tiên tuyệt đối** cho tối thi: $0, không rủi ro provider, latency mạng = 0.

---

## 4. Ngân sách ước tính cả 3 đợt

| Khoản | Nhánh A (retrieval) | Nhánh B (VLM live) |
|---|---|---|
| Prep spot (2–3 lần re-run) | ~$40–80 | ~$40–80 |
| Volume RunPod cả giải | ~$5–10 | ~$5–10 |
| GPU 3 tối thi | **$0** (laptop) | ~$6–15 (hoặc $0 nếu máy team) |
| Dry-run on-demand | ~$1–2 | ~$3–5 |
| **Tổng cloud** | **~$46–92** | **~$54–110** |
| SSD rời 1TB (một lần, phần cứng) | ~500–800k₫ | ~500–800k₫ |

**Tiết kiệm cốt lõi:**
1. Không giữ máy chạy 3 tuần (tránh phí ~$250).
2. Prep dùng spot; live dùng on-demand chỉ ~4h/tối.
3. Persistent volume để không tải lại ~15GB weights mỗi lần → boot 5 phút.
4. Chỉ tải `features.npy`/index về (vài trăm MB), không tải 200–300GB keyframe về laptop.

---

## 5. Ghi chú cho vòng chung kết (nếu vào bán kết)

- Chung kết interactive **có thể bắt buộc VLM local tại chỗ** → cần **1 GPU 24GB tại máy thi** (không CPU-only).
- Nếu chung kết yêu cầu **giữ ảnh keyframe để VLM đọc tại chỗ** → cần ổ đủ lớn (200–300GB) mang tới nơi thi → đây là lúc SSD rời 1TB phát huy.

> ⚠️ **2026-08-08 — team đang đặt SSD 512GB, không phải 1TB.** Cần tính lại:
> ước lượng "200–300GB keyframe" ở trên dựa trên **batch 1 (873 video)**. Quy mô
> đầy đủ AIC 2025 là **1.478 video / 324 giờ** (~1,7×) → keyframe đầy đủ có thể
> chạm **340–510GB**, tức **vượt 512GB** khi cộng thêm corpus + weights + OS.
> 512GB vẫn đủ nếu chỉ mang **keyframe đã lọc + `features.npy` + index**
> (~vài GB), là kịch bản Nhánh A. Chỉ thiếu nếu chung kết bắt giữ **toàn bộ**
> ảnh gốc. → xác nhận yêu cầu chung kết trước khi chốt dung lượng.
- Chuẩn bị trước: template + volume tái dùng được, không dựng lại từ đầu.

---

## 6. Checklist hành động ngay (tuần này)

- [ ] **Lấy tài liệu BTC công bố 25/07/2026** (phương thức đánh giá + chỉ số chấm
      điểm + mô tả đề bài) — mốc đã qua, đây là việc gỡ block lớn nhất. Đối chiếu
      với [nghiên cứu luật 2025](aic2025_rules_research_2026-08-08.md).
- [x] ~~**Xác minh giờ nộp thật** (sáng hay 19g30 tối)~~ → **xong 2026-08-10:
      19g30, group BTC đã công bố** (21/8, 28/8, 4/9). Runbook §2 giữ nguyên.
- [ ] **Hỏi tiếp thể thức từng đợt** (câu 3 của mail): độ dài mỗi đợt · số lượt
      tối đa · tính **lượt cuối hay lượt tốt nhất**. Chưa có trả lời.
- [ ] Đọc thể lệ → chốt **Nhánh A hay B**.
- [ ] Hỏi team ai có **GPU 24GB tại chỗ**.
- [ ] Mở tài khoản **RunPod + Vast**, nạp credit nhỏ.
- [x] ~~Đặt mua **SSD rời 1TB** dùng chung~~ → team đã đặt **512GB** (xem cảnh báo §5).
- [ ] Test **script prep** trên ~5 video (máy rẻ) trước khi thuê 4090.
- [ ] Ngày 8/8: tạo **volume RunPod** + đóng **Docker template**.
- [ ] **R1/R2 (mới, P0, không cần GPU):** viết adapter xuất định dạng nộp chính
      thức (per-query CSV, không header, thư mục `submission/`, zip) + validator
      profile `--official`. Hiện repo **chưa có** bước này.
