# Chiến lược V-MARS — Vòng sơ tuyển AIC 2026 (T-17)

> **Revision 2 — 2026-08-03. Viết lại toàn bộ sau khi có thể lệ chính thức vòng sơ tuyển.**
>
> Nguồn `OFFICIAL`: *Thông tin vòng Sơ tuyển AIC2026* (PDF BTC, 6 trang) + sheet dữ liệu batch 1.
> Nguồn `TRAINER`: 3 buổi tập huấn (thầy Nguyễn Hải Đăng, thầy Thức, anh Minh Quân) — nay chuyển thành **phụ lục tham khảo**, xem §11.
>
> **Quy tắc ưu tiên:** khi PDF BTC mâu thuẫn với transcript tập huấn, **PDF thắng**. Revision 1 của file này được viết khi chưa có PDF; nhiều kết luận trong đó đã bị lật, xem §0.2.

---

## 0. TL;DR

### 0.1. Ràng buộc thực tế đã chốt

| Yếu tố | Giá trị | Hệ quả |
|---|---|---|
| **Hạn sơ tuyển** | **20/08/2026 — còn 17 ngày** | Không còn thời gian cho roadmap 5 phase của Rev 1. Cắt xuống 3 phase. |
| **Cách nộp** | Codabench-style, nộp file (giả định của team, `TEAM ASSUMPTION`) | **UI tương tác KHÔNG nằm trên critical path sơ tuyển.** Đây là vòng batch, không phải vòng interactive. |
| **GPU** | Chưa có | Baseline phải chạy được **100% trên CPU**. Việc cần GPU dồn vào VM thuê. |
| **Máy local** | Yếu | Không ingest 107 GB ở nhà. Xem §3. |
| **Dữ liệu** | 106.7 GB tổng, nhưng **Tier 0 = 163 MB** | Xem §7 — không cần ra quán net để bắt đầu. |

### 0.2. Sáu điều PDF BTC đã lật ngược so với Revision 1

1. **Task mix chốt: Textual KIS + Q&A + TRAKE. KHÔNG có AVS.** Gap G3 của Rev 1 đóng lại. AVS = 0% effort, vĩnh viễn.
2. **TRAKE là dạng bài hoàn toàn mới và V-MARS chưa có một dòng code nào.** `grep -i trake` trên toàn repo: 0 kết quả. Đây là ~1/3 số điểm.
3. **Vòng sơ tuyển KHÔNG có penalty nộp sai.** Mỗi truy vấn được nộp **tối đa 100 đáp án**. Toàn bộ lập luận "nộp sai bị trừ điểm, phải verify trước khi bấm nộp" từ buổi 1 chỉ áp dụng cho **vòng chung kết interactive**. Ở sơ tuyển, chiến thuật đảo ngược hoàn toàn: **luôn nộp đủ 100**.
4. **Hàm mục tiêu là hàm bậc thang 5 nấc, không phải MRR.** `scripts/benchmark.py` đang gate trên `hit@10 ≥ 0.5 AND MRR ≥ 0.4` — sai hàm mục tiêu. Xem §2.
5. **Đáp án là dải `[s, e]`** — điều buổi 1 nói ở mức `TRAINER` nay là `OFFICIAL`. Ground truth hiện tại (danh sách frame rời rạc) sai format.
6. **Dữ liệu batch 1 chính là dữ liệu AIC 2025 batch 1** (tên file `aic25-b1`, video L21–L30). Tài nguyên public của AIC 2025 là vật liệu kiểm chứng hợp lệ. Batch 2 sẽ có thêm — pipeline phải ingest được batch mới trong vài giờ.

### 0.3. Con số quan trọng nhất trong tài liệu này

Một hệ thống có `Recall@1 = 0.30` mà **chỉ nộp 1 đáp án** được **0.30 điểm**.

Đúng hệ thống đó, **nộp đủ 100 slot**, được khoảng **0.60 điểm**.

**Gấp đôi điểm, không cải thiện một chút nào về chất lượng truy hồi.** Chỉ là đường ống. Đây là việc phải làm trước mọi việc khác.

---

## 1. Thể lệ chính thức — nguồn sự thật mới

### 1.1. Ba dạng truy vấn

| Dạng | Đầu vào | Định dạng đáp án `rᵢ` | Điều kiện R-Score = 1 |
|---|---|---|---|
| **Textual KIS** | Mô tả ngôn ngữ tự nhiên, cung cấp trọn vẹn | `<video_id>, <frame_id>` | video đúng **và** `frame_id ∈ [s, e]` |
| **Q&A** | Mô tả sự kiện + một câu hỏi | `<video_id>, <frame_id>, <answer>` | video đúng **và** `frame_id ∈ [s, e]` **và** answer khớp ngữ nghĩa |
| **TRAKE** | Mô tả chuỗi sự kiện có cấu trúc, N khoảnh khắc | `<video_id>, <frame_id₁>, …, <frame_idₙ>` | Sai video → **0 ngay lập tức**. Đúng video → điểm = tỉ lệ `j` khớp `[sⱼ, eⱼ]` |

- Q&A: câu trả lời chấp nhận tiếng Việt **hoặc** tiếng Anh.
- TRAKE: "semantic keyframe" ≠ "I-Frame kỹ thuật". Đoạn `[sⱼ, eⱼ]` **thường dưới 10 frame**.
- TRAKE là dạng duy nhất có **điểm từng phần** trong R-Score (3/4 khoảnh khắc → 0.75).

### 1.2. Công thức chấm

```text
R@k        = max { R-Score(r₁), …, R-Score(r_k) }     với k ∈ {1, 5, 20, 50, 100}
Final Score = (1/5) · Σ R@k
```

Kiểm chứng bằng chính ví dụ trong PDF (r₁=0.5, r₃=0.8, r₁₅=0.6):
`(0.5 + 0.8 + 0.8 + 0.8 + 0.8)/5 = 0.74` ✓ khớp.

### 1.3. Dữ liệu BTC cung cấp

- **Videos** — *"Dữ liệu thi chính thức là Video"*. Mọi thành phần còn lại chỉ là hỗ trợ → **được phép và nên tự trích lại nếu thấy kém**.
- **Keyframes** — thư mục theo tên video (`L01_V001/0000.jpg`), tên file tăng dần. **Frame index thật của mỗi keyframe nằm trong file metadata** (`map-keyframes`).
- **Objects** — JSON, Faster R-CNN pretrained trên OpenImages V4, một file JSON / một keyframe.
- **CLIP features** — `clip-ViT-B-32`, lưu trong file `.npy`, thứ tự vector khớp thứ tự chỉ số keyframe.
- **Metadata** — JSON từ YouTube, một file / một video. **Một số video có thể không có metadata** → code phải chịu được thiếu.

---

## 2. Phân tích hàm mục tiêu — phần quan trọng nhất về chiến thuật

### 2.1. Điểm là một hàm bậc thang 5 nấc

Với R-Score nhị phân (KIS, Q&A), nếu đáp án đúng **đầu tiên** nằm ở hạng `r`:

| Hạng `r` | 1 | 2–5 | 6–20 | 21–50 | 51–100 | > 100 |
|---|---|---|---|---|---|---|
| **Final Score** | **1.00** | **0.80** | **0.60** | **0.40** | **0.20** | **0.00** |

Trung bình trên toàn bộ query, điều này tương đương chính xác:

```text
Final Score = (1/5) · (Recall@1 + Recall@5 + Recall@20 + Recall@50 + Recall@100)
```

### 2.2. Năm hệ quả chiến thuật

**H1 — Luôn nộp đủ 100 slot. Không có ngoại lệ.**
Không có penalty. Nộp ít hơn 100 là chiến lược bị trội tuyệt đối (weakly dominated). Kể cả khi cả team tin là không tìm ra, cứ nộp đủ 100 — xác suất trúng ở tier 5 vẫn đáng 0.20.

**H2 — Thứ hạng chỉ có ý nghĩa tại đúng 5 điểm gãy.**
Đẩy một đáp án đúng từ hạng 47 lên hạng 22: **+0.00 điểm**.
Đẩy từ hạng 21 lên hạng 20: **+0.20 điểm** — bằng đúng giá trị của việc đẩy từ hạng 2 lên hạng 1.
→ Mọi ngân sách rerank phải nhắm vào việc **vượt qua các mốc 1 / 5 / 20 / 50 / 100**, không phải "cải thiện thứ hạng trung bình".

**H3 — Trong một tier, đa dạng quan trọng hơn thứ hạng.**
Vì `R@k` là hàm `max`, hai frame **cùng một shot** là *cùng một lá phiếu* — chúng trúng hoặc trượt cùng nhau. 100 slot phải là **100 cược khác nhau**, không phải 100 frame liền kề của một cảnh.
→ Bắt buộc **dedupe theo `(video_id, shot_id)`** trước khi lấp slot. Đây là thứ nhân đôi độ phủ hiệu dụng mà không tốn gì.

**H4 — Recall rẻ hơn precision, mà giá trị bằng nhau.**
Đưa một đáp án từ ngoài top-100 vào trong top-100 đáng **+0.20** — bằng đúng giá trị đẩy từ hạng 2 lên hạng 1. Nhưng việc thứ nhất dễ hơn việc thứ hai rất nhiều.
→ **Thứ tự đầu tư: recall@100 → recall@50 → recall@20 → recall@5 → precision@1.** Ngược hoàn toàn với trực giác thông thường.

**H5 — Benchmark hiện tại đang tối ưu sai hàm.**
`scripts/benchmark.py:199` gate trên `hit@10 ≥ 0.5 AND MRR ≥ 0.4`. MRR là đường cong trơn `1/r`; điểm thật là bậc thang. Hai hàm này **bất đồng về chỗ nên đổ công sức**. Phải thay bằng scorer chính thức. Xem D-04 ở §4.

### 2.3. Bảng minh hoạ tác động của việc lấp đủ 100 slot

| Kịch bản | R@1 | R@5 | R@20 | R@50 | R@100 | **Final** |
|---|---|---|---|---|---|---|
| Chỉ nộp top-1 (hệ thống hiện tại) | 0.30 | — | — | — | — | **0.30** |
| Cùng retrieval, lấp 100 slot | 0.30 | 0.50 | 0.65 | 0.75 | 0.80 | **0.60** |
| + dedupe theo shot (H3) | 0.30 | 0.55 | 0.72 | 0.82 | 0.88 | **0.65** |
| + encoder mạnh hơn ViT-B-32 | 0.42 | 0.65 | 0.80 | 0.88 | 0.92 | **0.73** |

*(Các con số recall là minh hoạ có cơ sở, chưa đo. Điều chắc chắn là **hình dạng** của bảng: dòng 1→2 là thắng lợi lớn nhất và rẻ nhất.)*

---

## 3. Ràng buộc vận hành — và một đề xuất đảo ngược kế hoạch

### 3.1. Vấn đề

- 17 ngày. Chưa có GPU. Máy local yếu. 106.7 GB dữ liệu.
- Kế hoạch hiện tại: ra quán net tải hết → mang về test → sau này thuê VM host.

### 3.2. Đề xuất: đảo thứ tự — thuê VM TRƯỚC, và tải thẳng vào VM

Kế hoạch quán net đang giải sai bài toán. **Dữ liệu không cần nằm trên máy của bạn.**

| | Quán net → ổ cứng ngoài → máy local | Tải thẳng vào VM thuê |
|---|---|---|
| Thời gian tải 107 GB | Vài giờ + phụ thuộc ổ cứng ngoài | Thường < 1 giờ (băng thông datacenter) |
| Cần ổ cứng ngoài ≥ 128 GB | Có | Không |
| Cần vận chuyển vật lý | Có | Không |
| Máy yếu có xử lý nổi không | **Không** | Không liên quan |
| Có GPU để re-encode không | Không | Có |
| Cả team truy cập được không | Không | Có |
| Lặp lại khi batch 2 về | Phải đi quán net lần nữa | `wget` một lệnh |

→ **Thuê VM trong tuần này, không phải "sau này".** Chi phí một GPU box class RTX 4090 / A10 theo giờ trên các nhà cung cấp spot là nhỏ so với 17 ngày công của 5 người. Không cần chạy 24/7 — bật theo đợt indexing, tắt khi không dùng; giữ một CPU box rẻ có disk lớn làm nơi ở của dữ liệu và index.

**Cấu hình tối thiểu cần cho VM:** ≥ 200 GB disk (107 GB zip + giải nén + index), ≥ 32 GB RAM, 1 GPU ≥ 16 GB VRAM cho các đợt re-encode. `TEAM ACTION` — Đạt chốt nhà cung cấp và ngân sách trong D0–D1.

### 3.3. Nhưng: KHÔNG chờ VM mới bắt đầu

Đây là điểm mấu chốt và là tin tốt nhất trong tài liệu này.

**BTC đã cung cấp sẵn CLIP features cho toàn bộ keyframe (160 MB).** Nghĩa là:

- Không cần encode ảnh → **không cần GPU**.
- Không cần tải Keyframes (28.7 GB) hay Videos (77.3 GB) để có baseline.
- Text encoder của `clip-ViT-B-32` rất nhỏ (~63M tham số) → mã hoá câu truy vấn **chạy thoải mái trên CPU**, tính bằng mili-giây.
- Tìm kiếm vector = một phép nhân ma trận `numpy`.

**Ước lượng quy mô** (`TEAM ESTIMATE`, phải xác minh khi giải nén): embedding ViT-B-32 là 512 chiều float32 = 2 KB/keyframe. File 160 MB → **khoảng 80–100 nghìn keyframe** cho batch 1. Nhân ma trận `100K × 512` trên CPU là tức thời; RAM chiếm ~200 MB.

> **Kết luận: toàn bộ đường ống KIS end-to-end — từ câu truy vấn đến file nộp 100 slot đúng format — xây và chạy được trên chính chiếc laptop yếu, với 163 MB dữ liệu, ngay hôm nay.**

Ra quán net vẫn cần, nhưng là để tải phần bulk **sau khi** đường ống đã chạy — hoặc tốt hơn, bỏ hẳn và tải thẳng vào VM.

---

## 4. Đối chiếu code hiện tại — 6 lỗi P0

| # | Lỗi | Vị trí | Tại sao chí mạng | Owner |
|---|---|---|---|---|
| **D-01** | **Ngữ nghĩa `frame_id`.** ID nội bộ là *thứ tự keyframe* (`video_001_f0047`); `frame_id` chính thức là **chỉ số frame trong video gốc** (`L01_V001, 505`). Cầu nối là `map-keyframes`. | Toàn bộ tầng ID | **Sai cái này thì mọi đáp án đều 0 điểm, bất kể truy hồi tốt đến đâu.** Không có lỗi nào tốn kém hơn. | Nghị |
| **D-02** | **Chỉ export 1 đáp án/query.** | [backend/services/submission_service.py:70](backend/services/submission_service.py:70) | Bỏ mất một nửa số điểm (§0.3). | Minh |
| **D-03** | **Ground truth sai format.** Lưu tập frame rời rạc, thể lệ cần dải `[s, e]`. | [data/eval/ground_truth_w2_verified.jsonl](data/eval/ground_truth_w2_verified.jsonl) | Không đo được điểm thật → mọi quyết định đều mù. | Cường |
| **D-04** | **Benchmark tối ưu sai hàm** (`hit@10`/MRR thay vì Final Score). | [scripts/benchmark.py:199](scripts/benchmark.py:199) | Dẫn team đi sai hướng đầu tư (§2.2 H5). | Cường |
| **D-05** | **Không có TRAKE.** 0 kết quả grep toàn repo. | — | ~1/3 số điểm bỏ trắng. | Phú + Nghị |
| **D-06** | **Q&A chưa có khả năng trả lời**, mới chỉ có truy hồi. | — | Q&A cần đủ **cả ba** (video + frame + answer). Thiếu answer → 0 điểm dù truy hồi hoàn hảo. | Phú |

**D-01 là việc phải làm đầu tiên, trước mọi thứ khác.** Nó chỉ cần file 1.5 MB.

---

## 5. Kiến trúc mới — "100-Slot Answer Builder"

Thành phần trung tâm mới của hệ thống. Thay thế logic "chọn 1 đáp án" hiện tại.

```text
query
  ↓
[1] Sinh ứng viên — ưu tiên RECALL, lấy rộng (2000–5000 keyframe)
      vector CLIP  ∪  text (OCR/ASR/metadata/objects)  ∪  lọc metadata
  ↓
[2] Chuẩn hoá về frame_id gốc   ← map-keyframes  (D-01)
  ↓
[3] Gộp theo shot — dedupe (video_id, shot_id)          (H3)
  ↓
[4] Lấp theo tier, đa dạng hoá trong tier               (H2, H3)
      tier 1: 1 slot   — ứng viên điểm cao nhất
      tier 2: 4 slot   — 4 cược đa dạng nhất khác slot 1
      tier 3: 15 slot  — MMR, đa dạng video/shot
      tier 4: 30 slot  — MMR, nới ngưỡng
      tier 5: 50 slot  — vét, cho phép lấy dày hơn trong shot
  ↓
[5] Export Codabench + validator cục bộ
```

**Quy tắc thiết kế cốt lõi:** *thứ hạng giữa hai điểm gãy là vô nghĩa; đa dạng trong tier là tất cả.* Thuật toán trong mỗi tier là MMR (maximal marginal relevance), không phải sắp xếp theo điểm.

**Lưu ý tier 5:** ở 50 slot cuối, slot rẻ đến mức nên nới quy tắc dedupe — lấy 2–3 frame cách nhau trong cùng shot để phòng trường hợp `[s, e]` hẹp (xem R-01 ở §10).

---

## 6. Chiến thuật riêng theo từng dạng bài

### 6.1. Textual KIS — nguồn điểm chắc chắn nhất

Đây là chỗ V-MARS đã có nền tảng. Với CLIP features có sẵn, baseline chạy được ngay trên CPU.

- Truy hồi lai: vector CLIP + BM25 trên OCR/ASR/metadata/objects.
- **Metadata là vũ khí thật** (buổi 1 nói đúng, và PDF xác nhận có metadata YouTube): kênh, tiêu đề, mô tả, keywords, ngày giờ, độ dài. Nhiều câu chỉ giải được nhờ metadata.
- **Metadata dùng làm soft boost, không dùng làm hard filter mặc định** — hard filter có thể loại mất đáp án đúng, mà ở đây recall là vua (H4).
- Upgrade lớn nhất khi có VM: **re-encode keyframe bằng encoder mạnh hơn ViT-B-32**. ViT-B-32 là model 2021 và là mắt xích yếu nhất của baseline. SigLIP / CLIP ViT-L là bước nhảy chất lượng lớn nhất trên mỗi giờ GPU bỏ ra.

### 6.2. Q&A — dùng người, đừng dùng agent

Q&A cần đủ ba: video đúng, frame trong dải, **và** answer đúng ngữ nghĩa.

**Đây là vòng batch, số query hữu hạn, và không có đồng hồ đếm ngược từng giây.** Vậy nên:

> **Con người trả lời, không phải model.** Truy hồi bằng máy → hiển thị top frame → người nhìn và gõ đáp án.

Không cần GPU, không cần VLM, không có hallucination, và chính xác hơn mọi thứ team có thể dựng trong 17 ngày. Cái team cần không phải là một agent — mà là **một trang xem ảnh gọn nhẹ để duyệt và gõ đáp án nhanh**. Đó là chỗ Minh nên đứng (xem §9).

**Hedge đáp án — `RULE_GATED`:** định dạng cho phép nộp *cùng một frame với nhiều đáp án khác nhau* qua các slot khác nhau. Với câu đếm mơ hồ ("có bao nhiêu người lên sân khấu"), nộp 4 / 5 / 6 ở ba slot là miễn phí theo đúng câu chữ thể lệ. **Cách đọc này hợp lệ về mặt văn bản nhưng đủ "lách" để cần hỏi BTC trước khi xây quanh nó.** Đưa vào Q-02 ở §8. Trong lúc chờ: cài đặt như một cờ bật/tắt được, mặc định TẮT.

### 6.3. TRAKE — dạng khó nhất, nhưng có lời giải sạch

**Giai đoạn 1 (truy hồi video)** dùng lại y hệt năng lực KIS. Sai video là 0 điểm tuyệt đối → dồn hết trọng số vào việc chắc chắn về video.

**Giai đoạn 2 (căn chỉnh N khoảnh khắc)** — đây là chỗ có lời giải đẹp.

Với N = 4 khoảnh khắc, **tích Descartes của top-3 ứng viên mỗi sự kiện là 3⁴ = 81 bộ — vừa lọt trong 100 slot.** Nếu frame đúng của mỗi sự kiện nằm trong top-3 của nó, thì tồn tại một bộ đạt R-Score = 1.0 nằm đâu đó trong bài nộp.

Chọn độ sâu theo N sao cho `Π dⱼ ≤ 100`:

| N | Độ sâu mỗi sự kiện | Tổng số bộ |
|---|---|---|
| 3 | 4, 5, 5 | 100 |
| 4 | 3, 3, 3, 3 | 81 |
| 5 | 3, 3, 2, 2, 2 | 72 |
| 6 | 3, 2, 2, 2, 2, 2 | 96 |

**Thứ tự sắp xếp — chỗ trực giác dễ sai:** TRAKE cho **điểm cộng dồn từng phần** qua các sự kiện, nên **không sắp theo xác suất tích**. Sắp theo **khoảng cách Hamming so với bộ "tốt nhất mọi sự kiện"**:

- Slot 1: ứng viên tốt nhất cho **mọi** sự kiện.
- Slot 2–9: đổi **một** sự kiện sang ứng viên #2/#3 (phủ toàn bộ tình huống hỏng đúng một sự kiện).
- Tiếp theo: đổi hai sự kiện, rồi ba, rồi bốn.

Cách này dồn kỳ vọng điểm cao nhất vào đúng tier R@1 và R@5 — nơi có các điểm gãy.

**Yêu cầu hạ tầng:** dải `[sⱼ, eⱼ]` dưới 10 frame, trong khi keyframe BTC thưa → frame đúng **gần như chắc chắn không nằm trong tập keyframe**. Ứng viên phải sinh từ **giải mã video ở full frame rate** quanh vùng nghi ngờ. Chỉ cần giải mã **một video mỗi query**, nhưng cần file video nằm sẵn trên đĩa → **Videos (77.3 GB) là bắt buộc cho TRAKE**, không phải tuỳ chọn.

**Thí nghiệm quyết định, giá 1.5 MB:** tải `map-keyframes` (D0) → tính phân bố khoảng cách giữa các keyframe liên tiếp. Nếu khoảng cách trung vị ≪ 10 frame thì keyframe đủ dùng và tiết kiệm được 77 GB. Nếu ≫ 10 frame thì bắt buộc phải có video. **Chạy phép đo này trong ngày đầu tiên** — nó quyết định kế hoạch dữ liệu.

---

## 7. Kế hoạch dữ liệu — kích thước đã đo thật

Đo bằng HTTP HEAD trên `aic-data.ledo.io.vn` ngày 2026-08-03.

| Tier | Nội dung | Kích thước | Mở khoá điều gì | Khi nào |
|---|---|---|---|---|
| **0** | `map-keyframes` (1.5 MB) + `media-info` (1.1 MB) + `clip-features-32` (160.4 MB) | **163 MB** | **Toàn bộ đường ống KIS end-to-end trên CPU.** Sửa D-01. Đo mật độ keyframe. | **Hôm nay, tại nhà** |
| **1** | `objects` | 610.5 MB | Lọc/boost theo vật thể | D0–D1, tại nhà |
| **2** | Keyframes L21–L30 | **28.7 GB** | Người verify, caption/OCR, re-encode | Khi có VM |
| **3** | Videos L21–L30 | **77.3 GB** | **TRAKE** (giải mã full-rate), ASR | Khi có VM |
| | **Tổng** | **106.7 GB** | | |

Chi tiết đáng chú ý: `Keyframes_L25` là 5.67 GB (lớn bất thường), `Videos_L25_a` là 11.97 GB. L26 bị chia 5 phần a–e ở cả hai loại.

**Thứ tự tải thực thi:**
1. **Ngay bây giờ, tại nhà:** 163 MB Tier 0. Vài phút trên bất kỳ đường truyền nào. Không có lý do gì để trì hoãn.
2. **Song song:** Đạt chốt VM. Tải Tier 2 + 3 thẳng vào VM bằng `wget`/`aria2c`.
3. **Quán net:** chỉ dùng nếu phương án VM chậm hơn dự kiến. Nếu đi, mang ổ ngoài ≥ 160 GB và tải theo thứ tự Tier 1 → 3 → 2 (video trước keyframe, vì video là thứ không tái tạo được — keyframe thì trích lại được từ video).

---

## 8. Câu hỏi phải gửi BTC — gửi trong hôm nay

| # | Câu hỏi | Tại sao gấp |
|---|---|---|
| **Q-01** | **Dải `[s, e]` của Textual KIS và Q&A rộng khoảng bao nhiêu frame?** PDF ghi TRAKE "thường dưới 10 frame" và nói KIS/Q&A dùng "cùng nguyên tắc", nhưng ví dụ KIS là `[500, 510]` — cũng chỉ 11 frame. | **Rủi ro số 1 của toàn bộ chiến lược.** Nếu dải KIS cũng ~10 frame thì keyframe thưa không đủ và toàn bộ cách sinh ứng viên phải đổi. Xem R-01. |
| **Q-02** | Có được nộp **cùng một `(video_id, frame_id)` với nhiều `answer` khác nhau** ở các slot khác nhau của một query Q&A không? | Quyết định §6.2 có phải chiến thuật lõi hay không. |
| **Q-03** | Hình thức nộp chính xác: Codabench? Định dạng file, tên cột, một file/query hay một file/toàn bộ? | Team đang giả định Codabench theo 2025. Sai giả định = 0 điểm vì lỗi format. |
| **Q-04** | **Batch 2 phát hành khi nào?** Có kịp trước 20/8 không? | Quyết định có phải chừa thời gian ingest lại hay không. |
| **Q-05** | Số lượng query mỗi dạng ở vòng sơ tuyển? Tỉ trọng điểm giữa KIS / Q&A / TRAKE? | Quyết định phân bổ 17 ngày. Hiện đang giả định chia đều. |
| **Q-06** | LLM/VLM qua **API thương mại** có được phép không? | Nếu được, giải quyết luôn bài toán không có GPU cho Q&A/caption. |

**Q-01 và Q-05 là hai câu đáng giá nhất.** Nếu chỉ hỏi được hai câu, hỏi hai câu đó.

---

## 9. Phân vai trong 17 ngày

Thay đổi lớn so với Rev 1: **vòng này nộp file, không có UI thi đấu → Minh chuyển từ "UI thi đấu" sang "công cụ verify + gõ đáp án Q&A"**, là thứ thực sự nằm trên critical path.

| Người | Critical path | Không làm ở vòng này |
|---|---|---|
| **Đạt** — Leader | Chốt & thuê VM (D0–D1); gửi Q-01…Q-06; sở hữu scorer chính thức + cổng chất lượng; điều phối mock | Roadmap 5 phase, tài liệu dài |
| **Cường** — Retrieval | **D-03 + D-04** (GT dạng dải + scorer chính thức) rồi tới **100-Slot Builder** (§5); tinh chỉnh recall@100 | Relevance feedback, concept suggestion |
| **Nghị** — Multimedia | **D-01 (map-keyframes) — việc số 1 của cả team**; đo mật độ keyframe; ingest lên VM; giải mã full-rate cho TRAKE | Reprocess toàn bộ, audit chất lượng |
| **Minh** — Tooling | **D-02** (export 100 slot + validator Codabench); trang duyệt frame để verify & gõ đáp án Q&A; công cụ dựng GT | UI thi đấu, keyboard shortcut, sketch input |
| **Phú** — LLM | **D-05 TRAKE** (sinh ứng viên + hedge Hamming); hỗ trợ Q&A; caption/OCR **chỉ khi** có VM | Agent ReAct, track automatic, VLM rerank |

**Bị hoãn hoàn toàn tới sau 20/8:** agent layer, track automatic, VLM rerank, relevance feedback, sketch retrieval, UI thi đấu, drill Video KIS. Tất cả đều thuộc về vòng chung kết interactive, không thuộc vòng này.

**Giới hạn WIP: mỗi người một việc tại một thời điểm.** 17 ngày không đủ cho việc song song.

---

## 10. Kế hoạch 17 ngày

### Phase A — Xương sống đúng đắn (D0–D3, 03–06/08)

*Mục tiêu: một bài nộp hợp lệ, đúng format, 100 slot — kể cả khi chất lượng còn kém. Toàn bộ chạy trên CPU, tại nhà.*

- [ ] **D0:** Tải Tier 0 (163 MB). Gửi Q-01…Q-06. Đạt chốt nhà cung cấp VM.
- [ ] **D0:** **Đo mật độ keyframe** từ `map-keyframes` → quyết định TRAKE có cần video không (§6.3).
- [ ] **D1:** **D-01** — tầng ánh xạ `keyframe ordinal ↔ frame_id gốc`, có test biên.
- [ ] **D1:** Nạp `clip-features` + `media-info`, dựng vector search CPU.
- [ ] **D2:** **D-04** — scorer chính thức (`R@k`, Final Score), thay thế cổng `hit@10`/MRR.
- [ ] **D2:** **D-03** — chuyển GT sang dạng dải; dựng bộ GT tự tạo trên chính batch 1.
- [ ] **D3:** **D-02** — 100-Slot Builder v1 + export + validator.

**Cổng thoát A:** sinh được file nộp hợp lệ, 100 slot/query, `frame_id` đúng hệ quy chiếu gốc, và **đo được Final Score chính thức** trên GT tự tạo. Không có gì trong đây cần GPU.

### Phase B — Chất lượng (D4–D11, 07–14/08)

*Mục tiêu: đẩy recall qua các điểm gãy. Chạy trên VM.*

- [ ] **D4–D5:** VM sẵn sàng, tải Tier 2 + 3 thẳng vào VM.
- [ ] **D5–D7:** Dedupe theo shot + MMR theo tier (H3). *Đây là cải thiện rẻ nhất trên mỗi giờ công.*
- [ ] **D6–D8:** Truy hồi lai: BM25 trên metadata/objects + fusion. Metadata là soft boost.
- [ ] **D7–D9:** **Re-encode keyframe bằng encoder mạnh hơn ViT-B-32** — bước nhảy chất lượng lớn nhất trên mỗi giờ GPU.
- [ ] **D8–D11:** **TRAKE** — sinh ứng viên full-rate + hedge Descartes theo Hamming (§6.3).
- [ ] **D9–D11:** Q&A — công cụ duyệt + gõ đáp án; chạy thử toàn bộ luồng người-trong-vòng-lặp.

**Cổng thoát B:** cả ba dạng bài sinh được bài nộp; Final Score đo được trên GT nội bộ tốt hơn baseline Phase A một cách rõ rệt.

### Phase C — Chạy thật & đóng băng (D12–D17, 15–20/08)

- [ ] **D12–D13:** Mock đầy đủ trên bộ query mù do người ngoài nhóm tìm kiếm soạn.
- [ ] **D14:** Diễn tập nộp **thật** — lên Codabench càng sớm càng tốt để bắt lỗi format. Đừng để lần nộp đầu tiên là lần nộp thật.
- [ ] **D15:** Retro + sửa P0/P1.
- [ ] **D16:** **Đóng băng tính năng.** Chỉ sửa lỗi có rollback.
- [ ] **D17 (20/08):** Nộp. Chừa buffer nửa ngày.

**Quy tắc xuyên suốt:** giữ một bài nộp hợp lệ trong tay **mọi lúc** kể từ cuối D3. Mỗi cải tiến chỉ được nhận nếu Final Score trên GT nội bộ không giảm.

---

## 11. Rủi ro

| # | Rủi ro | Mức | Biện pháp |
|---|---|---|---|
| **R-01** | **Dải `[s, e]` của KIS hẹp (~10 frame)** thay vì cả shot → keyframe thưa không đủ, phải sinh ứng viên dày hơn nhiều | **Cao / Rất cao** | Q-01 hỏi ngay. Đo mật độ keyframe D0. Thiết kế bộ sinh ứng viên có **tham số mật độ chỉnh được**, không hard-code. Tier 5 lấy dày hơn trong shot. |
| **R-02** | Sai ánh xạ `frame_id` → **toàn bộ bài nộp 0 điểm** | Trung bình / Thảm hoạ | D-01 làm trước tiên; test biên; đối chiếu tay 20 mẫu bằng mắt trên keyframe thật |
| **R-03** | VM chậm/không thuê được → kẹt ở baseline CPU | Trung bình / Cao | Phase A **không phụ thuộc VM**. Có bài nộp hợp lệ từ D3. Quán net là phương án dự phòng. |
| **R-04** | Sai định dạng nộp Codabench | Trung bình / Rất cao | Q-03. Nộp thử lên Codabench từ D14, không đợi D17. |
| **R-05** | Batch 2 về sát hạn | Trung bình / Trung bình | Q-04. Viết ingest theo manifest, thêm batch = thêm dòng, không sửa code. |
| **R-06** | 17 ngày, 5 người, tham lam phạm vi | **Cao / Cao** | Danh sách "không làm" ở §9 là ràng buộc cứng. WIP = 1/người. |
| **R-07** | TRAKE ngốn hết thời gian mà KIS chưa vững | Trung bình / Cao | TRAKE không được bắt đầu trước D8. KIS + Q&A là điểm chắc. |
| **R-08** | Không có GPU cho tới cuối | Trung bình / Trung bình | Phần lớn kế hoạch chạy CPU. GPU chỉ cần cho re-encode (D7–D9) — bỏ được, đổi lại mất chất lượng chứ không mất tính hợp lệ. |

---

## 12. Phụ lục — Chưng cất 3 buổi tập huấn (tham khảo)

> Giữ lại vì phần lớn vẫn đúng cho **vòng chung kết interactive**. Các mục bị PDF lật đã đánh dấu ~~gạch ngang~~.

### 12.1. Buổi 1 — thầy Nguyễn Hải Đăng (bối cảnh, dạng bài, dữ liệu)

- Hai loại dữ liệu được nhấn mạnh: **surveillance** (góc cố định, bối cảnh lặp) và **egocentric/lifelog** (camera đeo người, rung lắc, ngữ nghĩa cá nhân).
- Ví dụ độ khó KIS: "đánh rơi chìa khoá có móc gấu bông hồng khi đi qua quầy hoa quả" — vật thể nhỏ, hành động 1–2 giây. "Ăn kem bên bờ biển" — hai điều kiện phải đồng thời.
- ~~AVS có ràng buộc phủ định~~ — **không có AVS năm nay**.
- Objects do BTC cung cấp **được phép tự trích lại** nếu thấy kém. PDF xác nhận: chỉ video là dữ liệu thi chính thức.
- Lịch sử kỹ thuật: BoVW/SIFT → object detection → text-to-image retrieval → image-to-text chuẩn bị offline. Theo năm: 2022 objects/places → 2023 personalized concepts + sequence view → 2024 natural description → 2025 AI agent.
- Best practice thi đấu: **thu hẹp dần** (keyword → thời gian → địa điểm → đối tượng → cảnh vật); thử nhiều cách diễn đạt.
- ~~"Nộp sai bị trừ điểm, nộp sớm điểm cao"~~ — **chỉ đúng cho chung kết**; sơ tuyển không có penalty.

### 12.2. Buổi 2 — thầy Thức (kiến trúc & tương tác)

- Ba thành phần của video browser: mô hình truy vấn, **cơ chế hiển thị** (bị xem nhẹ nhất), phản hồi người dùng.
- Tam giác đánh đổi: sức mạnh × tốc độ × chi phí — chọn **nhanh + rẻ**, bù bằng con người.
- Một query khớp nhiều đoạn → search lặp, thêm/bớt thông tin để thu hẹp.
- Modality gần nhau dễ khớp hơn text: **sketch/layout**, **pose/skeleton**.
- Hiển thị: **nhóm kết quả theo video, giữ trật tự thời gian**; chọn ranking theo thời gian vs độ tương đồng.
- Feedback hai mục tiêu ngược nhau: **thoát local optimum** vs **thu hẹp**. Hệ thống nên gợi ý concept phân biệt.
- Rerank phân tầng: 10.000 → 1.000 → 100 → mắt người.
- Early fusion (chính xác, chậm) vs late fusion (nhanh, kém chính xác).
- **Không train lại model** — vẫn đúng tuyệt đối, nhất là với 17 ngày.
- **Context rot / lost-in-the-middle** với hội thoại LLM dài.

### 12.3. Buổi 3 — anh Minh Quân (Agentic AI)

- Agent = perceive + action; **internal action** = suy luận bằng sinh token.
- Reasoning: System 1 (nhanh, trực giác) vs System 2 (chậm, logic). IO → CoT → self-consistency → Tree of Thoughts.
- Memory: **episodic** / **semantic** / **procedural**; **HippoRAG**.
- **VideoTool** (video QA trên video dài): không nhét cả video vào MLLM; **visible frame dictionary** thưa + planner mở rộng dần; **ép luân phiên tool thời gian ↔ không gian**; tránh "tool-change shortcut".
- **MemoriEase** (Lifelog Search Challenge): caption offline → **lọc metadata trước** → vector search → cross-encoder rerank → relevance feedback → LLM tổng hợp. Gần như là bản thiết kế tham chiếu cho Q&A pipeline.
- Lời khuyên trực tiếp: agent **đáng giá nhất cho QA**; với tìm kiếm thuần, **người quen dữ liệu vẫn nhanh hơn agent**.
  → Ở vòng batch này, kết luận đó đẩy tới cùng: **dùng người, bỏ agent** (§6.2).
- ~~Track automatic — agent đấu agent~~ — chưa có spec, và **không liên quan tới sơ tuyển**.

---

*Revision 2 — 2026-08-03. Nguồn sự thật là PDF thể lệ của BTC; tài liệu này diễn giải nó cho V-MARS. Cập nhật ngay khi BTC trả lời §8, và ghi lại mọi thay đổi giả định. Không đánh dấu hoàn thành hạng mục nào nếu chưa có artifact chứng minh.*
