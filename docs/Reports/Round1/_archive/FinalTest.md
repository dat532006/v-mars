# FinalTest.md — Bàn giao cho team test tiếp

> Viết 2026-08-08. Nhánh `Cuong/vi-query-reembed-netcafe` → PR vào `develop`.
> **Người viết chạy trên máy 4 GB RAM** nên có một nhóm việc *không thể tự làm*,
> không phải vì thiếu code mà vì thiếu phần cứng. Tài liệu này nói rõ: cái gì đã
> xong, cái gì chờ ai, và **cần tải gì về máy nào**.

---

## 0. TL;DR cho người bận

| | |
|---|---|
| **Điểm tốt nhất hiện tại** | **0.5040** (fusion RRF k=3, 100 query VI) = 122% trần tiếng Anh của chính corpus BTC |
| **Rủi ro lớn nhất** | Con số 0.5040 **hiện không máy nào chạy lại được** — máy dev 4 GB RAM segfault khi load SigLIP2-so400m (4,5 GB) |
| **Việc gấp nhất #1** | Ai đó có máy **≥8 GB RAM** chạy lại §3 để xác nhận 0.5040, rồi precompute embedding cho máy yếu dùng |
| **Việc gấp nhất #2** | Lấy tài liệu BTC công bố 25/07/2026 (đã quá hạn) — nó chốt Q-01, biến quyết định giữa điểm ~0.3 và ~0.02 |
| **Việc gấp nhất #3** | **Không có một GT Q&A hay TRAKE nào** — vòng sơ tuyển chấm cả 3 loại, mình mới đo được KIS |
| **Máy tối thiểu để làm tiếp** | ≥8 GB RAM (16 GB thì thoải mái). SSD 512GB team đang đặt là đủ cho Nhánh A |

---

## 1. Trạng thái hiện tại — cái gì đã xong

### 1.1 Điểm số đã đạt (100 query BTC verified, GT người annotate)

| Cấu hình | Score |
|---|---:|
| Trần tiếng Anh CLIP (corpus BTC gốc) | 0.3660 |
| Trần tiếng Anh so400m | 0.4140 |
| Nhánh CLIP đơn (vinai→CLIP) | 0.3860 |
| Nhánh so400m đơn sau re-shot | 0.4260 |
| **Fusion RRF k=3 (3 nhánh)** | **0.5040** |

Điểm khởi đầu của dự án là **0.0000** (query tiếng Việt đưa thẳng vào tower
tiếng Anh). Đòn bẩy lớn nhất hoá ra là **chất lượng dịch** (NLLB 0.2700 → vinai
0.3860), không phải encoder ảnh.

### 1.2 Hạ tầng thi đấu đã dựng xong

- **Xuất bài nộp đúng định dạng chính thức** — `export_answers_aic_official` +
  `scripts/aic_pack_submission.py` (mỗi query 1 CSV, không header, thư mục
  `submission/`, zip cả thư mục, byte-reproducible để hash làm evidence).
- **Cổng kiểm trước upload** — `validate_submission.py --format official_zip`,
  bắt đủ **9 ca hỏng** gồm cả 5 lỗi BTC liệt kê (zip sai tầng, có header, >100
  dòng, file Excel, sai encoding, comma không quote, TRAKE sai số frame, frame id
  không phải số, video còn `.mp4`). Exit 1 khi INVALID → dùng làm gate được.
- **Integrity fail-closed** cho corpus (sha256 + schema) **và** cho
  `objects.jsonl` (`objects.meta.json`) — file stale không còn âm thầm gán sai.
- **Console UTF-8** — trước đây `aic_search.py` traceback đỏ trên console cp1252
  *dù bài nộp đã ghi xong*; đêm thi rất dễ tưởng hỏng. Đã vá.
- **Test:** 474 passed, 1 skipped, exit 0 (`.venv/Scripts/python.exe -m pytest -q`).

### 1.3 Ba giả thuyết đã bị đo và BÁC BỎ (đừng làm lại)

Ghi lại để không ai tốn công lần nữa — cả ba đều "nghe rất hợp lý":

| Giả thuyết | Kỳ vọng | Đo thật |
|---|---|---|
| **R6 — nội suy frame (densify)** | Cửa sổ GT hẹp, keyframe thưa (median 56 frame) → nội suy sẽ cứu | ❌ **Tệ đi ở mọi cấu hình.** Nút thắt là *retrieval*, không phải độ mịn frame: hạng 21–100 phần lớn là video sai; nội suy quanh anchor sai đẩy văng anchor đúng ra khỏi 100 slot |
| **W2 — phá tường 77 token** | 80/100 query bị cắt cụt (median 20% token bị vứt, max 49%) → khôi phục đuôi sẽ tăng điểm | ❌ **Tệ đi ở cả 6 biến thể GT** (0.3860 → 0.3120 mean → 0.2640 max). Cắt query phá cách CLIP khớp cảnh tổng thể; vector cảnh chính dù cụt vẫn thắng |
| **Chỉ cần nhiều RAM ảo** | so400m 4,5 GB load qua pagefile | ❌ **Segfault (exit 139)**, cả `low_cpu_mem_usage` + fp16 + chỉ text tower |

> **Bài học chung:** ở dự án này, cơ chế hợp lý ≠ điểm cao. Mọi thay đổi phải đo
> trên GT trước khi tin. Cờ `--query-chunking` vẫn giữ (mặc định `off`) vì
> **SigLIP context chỉ 64 token và 97/100 query tràn** — đó là chỗ duy nhất
> chunking *có thể* thắng, nhưng máy 4 GB không đo được.

---

## 2. 🔴 Vì sao cần máy khác — tường RAM

Máy dev hiện tại: **TotalPhys 4,09 GB, AvailPhys ~0,45 GB.**

| Model | Cỡ | Kết quả |
|---|---:|---|
| CLIP ViT-B/32 text tower | 0,35 GB | ✅ chạy tốt |
| vinai vi2en NMT | 1,7 GB | ⚠️ chạy **qua swap**, dịch đúng nhưng **22,5 s/query** (query dài: **145 s/query**) |
| **SigLIP2-so400m** | **4,5 GB** | ❌ **segfault** |

**Hệ quả nghiêm trọng cho đêm thi:** nếu phải dịch live 100 query trên máy yếu
→ ≈37 phút chỉ riêng khâu dịch. Bắt buộc precompute dịch trước, hoặc chạy trên
máy nhiều RAM.

> ⚠️ **Đính chính (Plan4GB.md, 2026-08-09):** bản gốc của đoạn này viết
> "vượt time limit 600 s của lượt 1" — **sai**. `execution_time_limit` (600 s)
> là ngân sách cho **container chấm điểm của BTC**, không phải cửa sổ nộp của
> đội thi (cửa sổ đó kéo dài vài tiếng — xem `tongketfinaltest.md` §5.2 và
> `PlanCompetition.md`). ≈37 phút dịch nằm gọn trong cửa sổ đó; lý do thật để
> precompute là tránh phụ thuộc máy/NMT sống trong đêm thi, không phải để
> tránh vi phạm luật.

**Dữ liệu thì KHÔNG thiếu** — corpus so400m đã có đủ, sha256 khớp, corpus
re-shot đã sinh xong tại nhà (80.776 shot, features sha không đổi). Chỉ thiếu
RAM để nạp text tower.

---

## 3. 🎯 VIỆC #1 — Ai có máy ≥8 GB RAM làm ngay

Mục tiêu: xác nhận 0.5040 còn đúng, rồi **precompute** để máy yếu vẫn làm việc được.

### 3.1 Cần tải gì

Drive: <https://drive.google.com/drive/folders/1xnoZcZxJSHMIJJfqeBG0coAGsIbJagGs?usp=drive_link>

| # | Tải gì | Cỡ | Từ đâu | Bắt buộc? |
|---|---|---:|---|---|
| 1 | `aic_corpus_clip_ba…` (corpus CLIP) | 382 MB | Drive | ✅ |
| 2 | `aic_corpus_siglip2_…` (corpus so400m) | 800 MB | Drive | ✅ |
| 3 | `objects.jsonl` (trong corpus CLIP) | 15 MB | Drive | ✅ |
| 4 | `eval_2026-08-07` + `eval_backup` | 18 MB | Drive | ✅ evidence/đối chiếu |
| 5 | BTC artifacts: `map-keyframes-aic25-b1`, `media-info-aic25-b1` | 9 MB | Drive **hoặc** tải lại từ BTC | ✅ |
| 6 | `google/siglip2-so400m-patch14-384` | 4,5 GB | ⚠️ **Tải thẳng từ HuggingFace, KHÔNG lấy từ Drive** | ✅ |
| 7 | `vinai/vinai-translate-vi2en-v2` | 1,7 GB | ⚠️ **HuggingFace** | ✅ cho đêm thi |
| — | `aic_corpus_siglip2b` (siglip2-base) | 540 MB | — | ❌ **bỏ qua**, đã chứng minh kém hơn cả CLIP lẫn so400m |

> ⚠️ **Bản `hf-cache` trên Drive bị HỎNG — đừng dùng.** HF cache dùng symlink;
> zip/upload lên Drive biến file trong `snapshots/` thành **0 byte** và làm mất
> blob weights 3,5 GB. Đã kiểm chứng. **Luôn tải model thẳng từ HuggingFace.**

**Không cần tải:** query + toàn bộ ground truth **đã nằm trong git**
(`data/eval/`). Corpus re-shot cũng không cần tải — sinh lại trong vài giây (§3.3).

### 3.2 Dựng môi trường

```bash
git checkout Cuong/vi-query-reembed-netcafe
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
```

Đặt data đúng chỗ: `data/aic_corpus/` (kèm `objects.jsonl`),
`data/aic_corpus_siglip2_so400m/`, `data/map-keyframes-aic25-b1/`,
`data/media-info-aic25-b1/`.

> **Luôn chạy `.venv/Scripts/python.exe`, đừng chạy `python` hệ thống** — python
> hệ thống thiếu `cv2` và sẽ tạo ra một ca "test fail" giả (đã từng nhầm 1 lần).

### 3.3 Chạy — xác nhận 0.5040

```bash
.venv/Scripts/python.exe scripts/aic_reshot_corpus.py --in-dir data/aic_corpus_siglip2_so400m --out-dir data/aic_corpus_so400m_reshot --cos-threshold 0.883
```

Phải ra đúng **80.776 shot**, `features_sha256` **không đổi** (`34c698e0…`).
Rồi chạy 3 nhánh (arm1 CLIP + objects, arm2 vinai→so400m, arm3 VI→so400m) và
fuse `--k 3`. Kỳ vọng từng mốc: **arm1 0.3920 · arm2 0.4260 · arm3 0.2860 ·
fusion 0.5040**.

**Nếu lệch → dừng và báo**, đừng đi tiếp: nghĩa là có gì đó khác môi trường cũ.

### 3.4 ⭐ Việc quan trọng nhất: precompute cho máy yếu

Sau khi xác nhận xong, **xuất ra file để máy yếu dùng được mà không cần nạp model**:

1. **Query embedding so400m** cho 100 query (và mọi query mới) → `.npy`.
   Mirror đúng cách `features.npy` đã làm sẵn cho ảnh.
2. **Bản dịch VI→EN** cho mọi query mới → cột `query_en` trong JSONL
   (mirror `data/eval/queries_btc_vi2en_vinai.jsonl`, đã có sẵn cho 100 query cũ).

→ Đẩy 2 thứ này lên Drive. Sau đó **máy 4 GB vẫn chạy được fusion đầy đủ**, vì
`aic_search.py --query-en-field` đã hỗ trợ đọc cột dịch sẵn (không nạp NMT).
Đây là cách rẻ nhất để cả team làm việc được, kể cả người máy yếu.

### 3.5 Đo nốt cái máy yếu không đo được

- **`--query-chunking mean|max` trên nhánh so400m.** SigLIP context 64 token,
  **97/100 query tràn** (nặng hơn CLIP 80/100). Đây là chỗ duy nhất chunking còn
  cơ hội thắng. Đo bằng `scripts/aic_gt_variants.py` (§5.2) chứ đừng chỉ đo trên
  GT gốc — GT gốc bị thiên vị.
- **Latency thật của máy sẽ dùng đêm thi.** Máy nhà: p50 0,251 s/query, p95
  1,48 s (retrieval nhanh, không phải nút thắt) nhưng load mất 75 s và dịch
  22,5 s/query. Số này **không dùng lại được cho máy khác** — phải đo lại.

---

## 4. 🔴 VIỆC #2 — Khoảng trống đánh giá: chưa từng đo Q&A và TRAKE

Đây là rủi ro bị đánh giá thấp nhất hiện nay.

```
data/eval/query_manifest_btc.jsonl  →  Counter({'kis': 100})
```

Toàn bộ 100 GT đều là **KIS**. Trường `type` trong `queries_btc.jsonl`
(`visual` 39 · `ocr` 26 · `event` 20 · `counting` 15) là **nhãn nội dung**,
không phải loại task AIC — dễ nhìn nhầm là đã phủ đủ.

Nhưng **tài liệu sơ tuyển BTC nói vòng 1 chấm CẢ BA loại**. Nghĩa là:

- Mọi con số của mình (0.3860 / 0.5040) đều là **KIS-only**.
- `rscore_trake`, `build_trake_answers`, `scripts/aic_trake.py`, matcher Q&A —
  **chưa từng chạy trên một GT thật nào**, chỉ có unit test với dữ liệu giả.

**Cần team annotate:** ~20 query TRAKE + ~20 query Q&A theo định dạng
`data/eval/gt_timestamps_btc.jsonl` (`{query_id, type, video_id, t, w}`; TRAKE
dùng `events: [{t, w}, …]`). Có `scripts/aic_make_gt.py` chuyển timestamp →
GT range tự động (đọc fps thật từ map-keyframes, fail-closed).

Ai nhận việc này báo trước — mình sẽ dựng thêm harness/template để annotate rẻ nhất.

---

## 5. Hai cạm bẫy đã phát hiện — đọc trước khi tin bất kỳ con số nào

### 5.1 🔴 GT nội bộ bị thiên vị

**86/100 mốc GT rơi CHÍNH XÁC lên một keyframe BTC phát; 100/100 trong vòng 1 frame.**

Nguyên nhân: quy trình annotate là *mở ảnh keyframe ra xem rồi ghi lại `t`*.
GT thật của BTC đánh trên **khoảnh khắc bất kỳ trong video**, không có ràng buộc đó.

Hệ quả: eval nội bộ **về mặt cấu tạo không thể thấy** cái giá của `mapped-only`
— mình nộp keyframe, GT nằm trên keyframe, khớp nhau do cách làm chứ không do giỏi.

### 5.2 Công cụ chống thiên vị — dùng nó từ giờ

`scripts/aic_gt_variants.py` dịch tâm GT ra khỏi lưới keyframe và quét độ rộng cửa sổ:

```bash
.venv/Scripts/python.exe scripts/aic_gt_variants.py data/eval/gt_timestamps_btc.jsonl --center midpoint --width-seconds 0.4 -o data/eval/variants/gt_midpoint_w0.4.jsonl
```

Cùng một bài nộp (nhánh CLIP), chỉ đổi GT:

| Tâm GT | w=2,0 s (~100f) | w=0,4 s (~10f) |
|---|---:|---:|
| **keyframe** (GT hiện tại, thiên vị) | **0.3860** | 0.3180 |
| **midpoint** (xấu nhất) | 0.2960 | **0.0180** |
| random (thực tế hơn) | 0.2700 | 0.0600 |

→ **Từ nay báo kết quả theo BẢNG, không theo một con số.** Giá trị off-grid là
minh hoạ (nhạy với quy ước dịch tâm); điều bất biến là **điểm sụp thảm khi cửa
sổ hẹp**.

→ Và đó là lý do **Q-01 (độ rộng `[s,e]`) là câu hỏi cấp bách nhất cho BTC**:
nó định đoạt giữa điểm ~0,3 và ~0,02.

---

## 6. Câu hỏi phải hỏi BTC (xếp theo mức độ gấp)

| # | Câu hỏi | Vì sao gấp |
|---|---|---|
| 1 | **Tài liệu công bố 25/07/2026** (phương thức đánh giá + chỉ số chấm điểm) — mốc BTC tự cam kết, **đã quá hạn** | Chốt luôn Q-01/Q-03/Q-06 |
| 2 | **Q-01: `[s,e]` rộng bao nhiêu?** | Định đoạt ~0,3 vs ~0,02 (§5.2) |
| 3 | **Định dạng file nộp + nền tảng nộp** chính thức 2026 | Đã cắm adapter theo luật 2025 nhưng **chưa xác nhận**; mapping tên file `q101 → query-101-kis.csv` vẫn là suy đoán |
| 4 | **Q-06: khớp đáp án Q&A thế nào?** | Luật 2025 tự mâu thuẫn ("chuỗi chính xác" vs "chính xác về mặt ngữ nghĩa") |
| 5 | Giờ nộp thật (sáng hay 19g30 tối?) | 2025 là 09:00–13:00 giờ VN, khác hẳn mốc 19g30 trong plan |
| 6 | TRAKE sai số frame → reject cả submission hay chỉ query đó bị 0? | Quyết định validator nên hard-error hay cảnh báo |
| 7 | Chung kết có bắt mang toàn bộ ảnh keyframe không? | Quyết định 512GB đủ hay thiếu |

**Ba luật vận hành từ mùa 2025 — nếu 2026 giữ nguyên thì cực kỳ quan trọng:**
1. 🔴 **Lượt nộp CUỐI được tính, không phải lượt tốt nhất** (`Force_Last`) →
   nộp thêm sau khi đã có bài tốt = **mất điểm**.
2. 🔴 **Nộp sai định dạng vẫn tiêu 1 lượt** trong 3 lượt.
3. 🟡 **Public leaderboard chỉ chấm 50% đáp án** → **không được tune theo điểm public**.

---

## 7. Việc còn chặn vì thiếu phần cứng / dữ liệu

| Việc | Chặn bởi | Gỡ bằng |
|---|---|---|
| **H3 — OCR cho 873 video** (26/100 query là loại `ocr`, đang trả lời bằng CLIP thuần) | Không có **ảnh keyframe** | SSD + tải keyframe BTC. Tool đã sẵn (`pipelines/`), cần cài `paddleocr`. Đây là **hạng mục lớn nhất chưa động tới** |
| **R7 — trích keyframe dày hơn** (cách đúng để cứu cửa sổ hẹp, sau khi R6 bị bác) | Không có **video gốc** | SSD + tải video. BTC nói rõ được phép tự trích |
| Fusion / mọi việc so400m | RAM 4 GB | §3 |
| `eval_2026-08-07/h1_h2/` (evidence CSV của 0.5040) | **Không có trong bản Drive** | Còn trên Drive thì copy về; không thì §3.3 tạo lại |
| Batch 2 | BTC chưa phát hành | Chờ BTC |

---

## 8. Cần review kỹ (mời team soi)

1. **Adapter nộp bài** (`backend/aic/submission.py`, `scripts/aic_pack_submission.py`)
   — dựng theo **luật 2025**, chưa được BTC 2026 xác nhận. Chạy `--dry-run` đối
   chiếu tên query BTC phát thật trước lượt nộp đầu.
2. **`SHOT_COS_BY_EMBED_SPACE`** (`backend/aic/corpus.py`) — 0,883 cho so400m
   được tune để khớp *mật độ shot của CLIP*, **không phải** tune trực tiếp trên
   eval. Ngưỡng tối ưu thật có thể cao hơn; đáng sweep trên máy khoẻ.
3. **Trọng số chưa ablation:** boost weight `.05/.03` và time-gap `8 s`
   (P2-05 trong [Problem.md](../Problem.md)).
4. **`--query-chunking`** giữ lại dù đã bị bác trên CLIP — chỉ vì SigLIP còn cửa.
   Nếu §3.5 đo cũng thua thì **nên xoá hẳn** cho gọn.

---

## 9. Tài liệu liên quan

- [home_eval_2026-08-08.md](home_eval_2026-08-08.md) — phiên máy nhà: tường RAM, GT bias, W2 bị bác
- [h1_h2_results_2026-08-07.md](h1_h2_results_2026-08-07.md) — 0.4880 → 0.5040
- [aic2025_rules_research_2026-08-08.md](aic2025_rules_research_2026-08-08.md) — luật 2025 (Codabench)
- [Problem.md](../Problem.md) — toàn bộ blocker + acceptance
- [PlanCompetition.md](PlanCompetition.md) — lịch thi, ngân sách, thuê máy
- [WorkFromHome.md](WorkFromHome.md) — backlog không cần GPU
