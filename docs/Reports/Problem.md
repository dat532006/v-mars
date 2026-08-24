# Problem.md — Những vấn đề chưa thể sửa bằng kỹ thuật hiện tại

Ngày: 2026-08-04. Nhánh: `Cuong/fix-review-findings` (tách từ `Cuong/EnhanceSystem`, HEAD gốc `6cf358d`).

Tài liệu này ghi lại các finding **không thể đóng bằng code ngay lúc này** — hoặc vì chờ Ban Tổ Chức (BTC) trả lời, hoặc vì cần dữ liệu/model/artifact thật, hoặc vì là quyết định kiến trúc cần con người quyết. Các finding sửa được được chia thành các batch độc lập trong `git log`; cập nhật đợt 3 nằm ở bảng cuối.

Nguồn: artifact re-review PR #56, `FIX_PLAN.md` do người dùng cung cấp, code/runtime evidence và data BTC trong workspace. Khi nguồn xung đột, runtime/artifact thật được ưu tiên hơn claim trong report.

Mỗi mục ghi: **Chặn bởi gì · Ai gỡ được · Acceptance khi gỡ xong**.

---

## Cập nhật 2026-08-04 (đợt 3)

### Đính chính evidence từ workspace có data BTC
- **Hiện trạng:** nhận định trước rằng raw data 873 video/keyframe và corpus thật không tồn tại là sai theo phạm vi máy người dùng. Reviewer đã chạy trên clone sạch nên các artifact git-ignored biến mất, rồi gán khoảng 12 finding thành `BLOCKED_EXTERNAL`.
- **Evidence hiện có:** workspace chứa `map-keyframes-aic25-b1`, `media-info-aic25-b1`, `clip-features-32-aic25-b1`, `objects-aic25-b1`; corpus đã build có 177.321 row, 873 video, 80.760 shot và dimension 512.
- **Chạy được ngay với batch 1:** P0-05 integrity corpus, P0-06 mapped-only, P1-04 mapping/submission, P2-01 keyframe map, P2-05 ingest/boost, P2-07 memory và P3-02/P3-05 evidence bundle. Các finding này không được dùng lý do “thiếu raw batch 1” để đóng hoặc block.
- **Chặn thật:** P0-02/P0-03/P0-06(phần legality)/P1-10 cần câu trả lời BTC; P1-01 cần lượt chạy video full-rate và GT event; P1-03/P1-05 cần GT người annotate; P1-07 cần batch 2; P1-11 cần ghép đủ model/video/GT/platform.
- **Đã làm:** P2-01 được nâng đúng mức sau khi data thật cho thấy luật `strictly-increasing` cũ loại 192/873 video (22%); loader nay chấp nhận non-decreasing và vẫn quan sát duplicate.
- **Số đo tái hiện:** core default cũ phát 48/100 slot unmapped; sha256 file feature 363 MB mất 1,59 giây so với 4,83 giây load; `verify_hash=True` từng là no-op trên artifact thật do `meta.json` thiếu hash/schema.
- **Acceptance evidence:** mọi báo cáo sau đợt này phải ghi exact command, environment và exit code; trạng thái competition không được suy ra chỉ từ unit/mock test.

---

## Cập nhật 2026-08-07 (đợt 4) — phiên máy có GPU + data đầy đủ

Đo trên máy quán net (RTX 3060 12GB, toàn bộ artifact batch 1 nằm trên H:).
Chi tiết số liệu và log: [netcafe_session_2026-08-07.md](_archive/netcafe_session_2026-08-07.md),
raw evidence ở `H:\Datasets\v-mars-out\eval_2026-08-07\` (`results.json` ghi
argv + exit code + thời gian cho từng lần chạy).

**Đã gỡ được blocker dữ liệu:**
- **`objects-aic25-b1` giờ đủ 873/873 video** (177.321 file JSON, tải lại
  2026-08-07); `data/aic_corpus/objects.jsonl` = 168.470 row. Con số "7/873 =
  0,67%" ở `### P0-05 residual` bên dưới **không còn đúng** — phần chặn bởi dữ
  liệu đã hết, chỉ còn phần đưa `objects.jsonl` vào vành đai hash (việc code).
- **`data/eval/queries_btc.jsonl` = 100 query `verified`** (39 visual · 26 ocr ·
  20 event · 15 counting), mỗi query có `query_vi` + `query_en` người viết và GT
  keyframe đã mở ảnh kiểm. Ngưỡng "≥50 GT định dạng AIC" của **P1-05** đạt về
  mặt dữ liệu; còn lại là KPI contract cần Leader duyệt.
- **`data/eval/query_manifest_btc.jsonl`** (100 dòng `{query_id, type}`) — bản
  manifest thật đầu tiên cho profile `--prequal`.

**Đã đo được, không còn là ước lượng:**
- **P2-05 object boost:** phủ đủ corpus rồi mới đo được thật. EN 0.3660 →
  0.3680; VI (vinai→CLIP) 0.3860 → 0.3920. Dương thật nhưng nhỏ (+0,005).
- **P2-07 peak RSS thật** (`PeakWorkingSetSize`, không phải kích thước file):
  corpus CLIP dim 512 = **1.219 MiB** sau 1 query (load_corpus một mình 720
  MiB); corpus so400m dim 1152 = **3.245 MiB** (load 1.585 MiB). Chạy fusion cả
  hai corpus → ~4,5 GB. Con số "Tier-0 163 MB" là dung lượng nén trên đĩa.
- **Rủi ro #1 (query tiếng Việt = 0.0000) đã đóng bằng số đo:** fusion RRF k=3
  đạt **0.4880** trên 100 query VI, cao hơn trần tiếng Anh của chính corpus BTC
  (0.3660). Đòn bẩy lớn nhất là chất lượng dịch (NLLB 0.2700 → vinai 0.3860),
  không phải encoder ảnh. **Cập nhật 2026-08-07 (phiên 2, cùng ngày):** sau khi
  hiệu chỉnh lại `shot_id` cho so400m (xem P2-05 bên dưới), fusion cùng công
  thức đạt **0.5040** (122% trần tiếng Anh so400m 0.4140) — ổn định qua
  k∈{1,2,3}, không phải overfit trên 100 query. Chi tiết:
  [h1_h2_results_2026-08-07.md](_archive/h1_h2_results_2026-08-07.md).
- **Diễn tập offline đạt:** 100 query full pipeline với `HF_HUB_OFFLINE=1`,
  `TRANSFORMERS_OFFLINE=1`, `AIC_OFFLINE=1` → exit 0, coverage 100/100.

**Lỗi mới phát hiện khi chạy cổng thật (đã vá):** `scripts/validate_submission.py`
không đưa repo root vào `sys.path`, nên `--prequal`/`--corpus-dir` **luôn** trả
INVALID với thông điệp `corpus load failed: No module named 'backend'` — cổng
fail-closed dựng để bảo vệ bài nộp 21/8 chưa từng chạy qua được lần nào. Unit
test không bắt được vì pytest tự đặt rootdir vào `sys.path`. Sau khi vá,
`--prequal` chạy qua trên bài nộp 100 query / 10.000 dòng, exit 0.

**Vẫn chặn (không đổi):** toàn bộ Nhóm A chờ BTC · P1-07 batch 2 · P1-01 và
P1-03 cần video gốc + GT event/TRAKE do người annotate (`data/raw` vẫn rỗng) ·
API auth và KPI contract là quyết định của người.

---

## Cập nhật 2026-08-08 (đợt 5) — tài liệu BTC 2026 chính thức

Nguồn: `docs/Competition/Thong tin vong So tuyen AIC2026.pdf` (6 trang, BTC phát).
Tài liệu này **xác nhận cho 2026** phần lớn những gì nghiên cứu luật 2025 đã
suy ra — nâng các mục đó từ 🟡 lên 🟢 — nhưng **không** có định dạng file nộp.

**Chốt được cho 2026:**
- **Công thức chấm điểm y hệt:** `R@k = max_{1≤i≤k} R-Score`, k ∈ {1,5,20,50,100},
  `Final Score = (1/5) Σ R@k`. `backend/aic/scoring.py` **đúng nguyên xi**.
- **Q-05 đóng 🟢:** `id ∈ [s,e]` — một **khoảng**. KIS còn nói rõ "chỉ ra một
  khung hình **bất kỳ** thuộc đoạn video đó". Frame nội suy **hợp lệ**.
- **Q-08 đóng 🟢:** TRAKE = `(1/N) Σ_j I(id_j ∈ [s_j,e_j])`, video sai → 0.
  Ví dụ trong tài liệu cho R-Score = 3/4 = 0.75. `rscore_trake` **đúng**.
- **Q-06 gỡ phần lớn 🟢:** answer khớp **"về mặt ngữ nghĩa"**, và ví dụ chính
  thức nhận **cả `"5"` lẫn `"Năm"`** → `provisional_answer_matches` (số↔chữ
  VI/EN) là **đúng hướng**, nên cân nhắc bật mặc định. Vẫn chưa có scorer để
  đạt parity tuyệt đối.
- **Q-07 🟡:** xác nhận data hiện tại **chính là batch 1 của AIC 2025**; batch 2
  "dự kiến thông báo trong thời gian tới".
- **Vòng sơ tuyển có ĐỦ CẢ 3 loại truy vấn** (KIS + Q&A + TRAKE), không phải
  chỉ Textual KIS như tin tức 2025 gợi ý → TRAKE có trọng số thật ngay đợt 1.
- **Dữ liệu thi chính thức là VIDEO**; keyframe/objects/CLIP features BTC phát
  chỉ là "hỗ trợ xây dựng giải pháp mẫu" → **được phép tự trích keyframe dày hơn**.

### 🔴 Phát hiện lớn nhất — mapped-only đặt trần cứng lên TRAKE

Tài liệu nói đoạn `[s_j, e_j]` của mỗi khoảnh khắc ngữ nghĩa TRAKE **"thường
rất ngắn, thông thường là dưới 10 frame"** (ví dụ trong tài liệu: `[95,105]`,
`[145,155]` — rộng 11 frame).

Đo mật độ keyframe BTC thật trên 873 video (`data/map-keyframes-aic25-b1`,
175.834 khoảng dương): **median 56 frame ≈ 2,24 s giữa hai keyframe** (mean
69,3; mode 150 frame xuất hiện 18.182 lần). Suy ra xác suất một keyframe
**mapped** rơi vào cửa sổ GT:

| Độ rộng cửa sổ | @25fps | P(có keyframe mapped bên trong) |
|---:|---:|---:|
| 5 frame | 0,20 s | **20,4%** |
| **10 frame (TRAKE)** | 0,40 s | **30,8%** |
| 25 frame | 1,00 s | 53,4% |
| 101 frame | 4,04 s | 92,4% |

→ **Với `mapped-only`, TRAKE bị chặn ở ~31% mỗi event kể cả khi retrieval và
định vị thời gian hoàn hảo.** Đây là trần do chính chính sách của mình đặt ra,
không phải do model. Mà Q-05 vừa xác nhận nội suy là hợp lệ → **bật nội suy cho
TRAKE là việc P0, không còn là tuỳ chọn.**

Với KIS/Q&A thì ngược lại: nếu `[s,e]` rộng cỡ ví dụ Q&A trong tài liệu
(`[800,900]` = 101 frame) thì mapped-only đã phủ 92% — không gấp.

**Việc phát sinh:** R6 — bật `density > 1` cho nhánh TRAKE và đo lại; R7 — cân
nhắc tự trích keyframe dày hơn từ video gốc (tài liệu cho phép tường minh).

---

## Cập nhật 2026-08-12 (đợt 6) — đồng bộ tài liệu, luật chuyển chủ sở hữu

Từ đợt này, **luật cuộc thi (lịch, số câu/đợt, định dạng nộp, Force_Last…)
không còn sống trong `Problem.md` hay `aic2025_rules_research_2026-08-08.md`**
(file thứ hai đã chuyển vào `_archive/`, nội dung nhập vào digest §5). Chủ sở
hữu duy nhất từ nay:
[`docs/Competition/aic2026_official_rules_digest.md`](../Competition/aic2026_official_rules_digest.md)
§5. `Problem.md` chỉ giữ các mục vẫn đang **chờ BTC trả lời** hoặc **chờ dữ
liệu/quyết định người**.

- **Q-03 (định dạng nộp / mapping tên file) không còn hoàn toàn hở.** Nguồn
  Codabench 2025 (comp `10187`) xác nhận: BTC **phát** đề theo tên file
  `query-<N>-<kis|qa|trake>.txt`, đội **trả lời** bằng `query-<N>-<type>.csv`
  cùng số N đó — mapping `query_id → N` **không phải suy đoán**, đến từ chính
  tên file BTC phát. `backend/aic/submission.py:23-29` và
  `scripts/aic_pack_submission.py:18-21` hiện còn ghi mapping này là "a guess"
  — cần sửa code (tracked ở đây, thực hiện khi có PR chạm tới hai file đó).
  Phần **còn hở thật sự cho 2026**: liệu 2026 có giữ đúng quy ước tên file này
  không — nằm trong thư hỏi BTC v4.
- **Q-09 làm mới:** lịch 2026 là **19g30 các ngày 21/8, 28/8, 4/9** (nguồn:
  thông báo group BTC, KHÔNG phải Codabench — Codabench 2025 chạy buổi sáng
  09:00–12h/13h GMT+7, khác hẳn khung giờ). Số câu mỗi đợt 2025 Bảng A đo được
  là **25/30/35 tăng dần** (không phải 25 cố định) — xem digest §5.2. Cả độ
  dài cửa sổ 2026 và số lượt tối đa vẫn **chưa xác nhận**.
- **Chú thích 2 file ngoài repo được trích ở đầu tài liệu này:** `FIX_PLAN.md`
  (dòng 7) và `FINAL_REPORT.md` (dòng 196) là tài liệu **người dùng cung cấp
  trong phiên làm việc**, không nằm trong repo — tên đọc như đường dẫn nhưng
  không phải link, không cần sửa.
- Trạng thái team/máy (RAM, SSD, GPU) chuyển sang
  [`TRANG_THAI_DOI.md`](TRANG_THAI_DOI.md) — không lặp lại ở đây nữa.

---

## Cập nhật 2026-08-12 (đợt 6b) — "densify" và "frame thật" là hai việc khác nhau

Hai kết luận trong chính tài liệu này trông như mâu thuẫn:

* §"🔴 Phát hiện lớn nhất" (2026-08-08) kết luận mapped-only **chặn cứng TRAKE ở
  ~30,8%/event** và gọi "bật nội suy cho TRAKE" là **P0**.
* [Plan32_Final_Report.md](_archive/Plan32_Final_Report.md) §145-151 đo xong và **bác bỏ**:
  TRAKE density 1 → 0,0656 · 3 → 0,0624 · 5 → 0,0480; KIS 0,5240 → 0,5200.

Chúng **không mâu thuẫn** — chúng nói về hai thứ bị đặt chung một cái tên:

| | `--density` (cái đã bị bác) | Frame-exact (cái §"Phát hiện lớn nhất" thật sự cần) |
|---|---|---|
| Làm gì | Bịa thêm `frame_id` **quanh** một keyframe đã có | **Giải mã frame thật** từ video gốc |
| Thông tin mới | **Không có** — không feature, không ảnh, không ai nhìn | Có: pixel thật, chỉ số thật, người xác nhận |
| Hệ quả | Rải 100 slot ra loãng → **mất điểm** (đã đo) | Đưa xác suất trúng cửa sổ 10-frame từ 31% lên gần 100% |
| Chi phí | 0 | Cần video trên đĩa (**77,3 GB**) |

**Chốt:** `--density` bị bác **đúng**, default giữ **1**. Nhưng **trần ~30,8% vẫn còn
nguyên** — nó là trần độ phân giải dữ liệu, không phải trần model — và đường duy nhất
phá được là giải mã video tại chỗ. BTC cho phép tường minh: *"Dữ liệu thi chính thức
là Video; các thành phần còn lại chỉ nhằm mục đích hỗ trợ"*.

**Đã cắm 2026-08-12 (code, chưa có video để nghiệm thu):** `backend/aic/frames.py` +
`scripts/aic_frame_probe.py` (probe + cổng parity) · `GET /api/aic/filmstrip/{video_id}`
+ `GET /api/aic/videoframe/{video_id}/{frame_idx}` · dải chọn frame trong
`FrameReviewPanel` ghi thẳng `frame_idx` vào ô sẽ nộp · `--allow-decoded-frames` cho
`--prequal` (mặc định tắt; mapped-only viết từ thời id lạ chỉ có thể do `--density` bịa
ra, nên nó từ chối luôn cả frame người vừa nhìn tận mắt).

🔴 **Chưa nghiệm thu được:** cổng quyết định là *ảnh giải mã tại `frame_idx` phải khớp
ảnh keyframe BTC phát*, trên ≥3 video khác fps. Máy này **không có** video (77,3 GB)
lẫn `data/keyframes` (~200 GB) → `aic_frame_probe.py verify` exit **2 = BLOCKED**.
Trạng thái đúng là **UNVERIFIED**, không phải PASS. Cái đã chứng minh được tại chỗ là
nửa còn lại của quy ước — *giải mã tại chỉ số N trả về đúng frame thứ N* — trên video
tự dựng, kèm một negative control (`tests/test_aic_frame_probe.py`).

### Khoảng cách keyframe — chốt **một** con số

Tài liệu này (§"Phát hiện lớn nhất") ghi "median 56 frame ≈ 2,24 s"; một bản kế hoạch
khác ghi "4,0 s". Đo lại 2026-08-12, lệnh tái lập được:

```powershell
$env:PYTHONUTF8="1"
.venv\Scripts\python.exe -c "import statistics,sys; sys.path.insert(0,'.'); from backend.aic.keyframe_map import KeyframeMap; km=KeyframeMap.load(); g=[(b.frame_idx-a.frame_idx)/v.fps for v in km.iter_videos() for a,b in zip(v.keyframes, v.keyframes[1:])]; q=statistics.quantiles(g,n=4); print(len(g), round(statistics.median(g),3), round(statistics.mean(g),3), round(q[0],3), round(q[2],3))"
```

Output thật (2026-08-12, PowerShell):

```
176448 2.16 2.648 1.04 4.4
```

Tức **873 video · 177.321 keyframe · 176.448 cặp liền kề** (gồm 614 cặp cách nhau
0 frame) → **trung vị 2,16 giây**, trung bình 2,65 s, tứ phân vị 1,04 / 2,16 / 4,40 s.
Tính theo frame: trung vị **56 frame**, trung bình 69,3.

→ Con số dùng từ nay là **2,16 giây**. "4,0 s" là **sai** (4,40 s là tứ phân vị 3, không
phải trung vị). "2,24 s" là 56 frame chia cho 25 fps — đúng cho video 25 fps, nhưng
batch 1 có 4 mức fps nên phải lấy trung vị của chính đại lượng giây.

---

## Nhóm A — Chờ BTC trả lời (không thể tự quyết)

> **Cập nhật 2026-08-08 — nghiên cứu luật AIC 2025 đã gỡ phần lớn nhóm này.**
> Luật gốc mùa 2025 đọc được công khai từ Codabench comp. 10187 (`vnaic`).
> BTC 2026 đã nói bản chất bài toán "không có nhiều thay đổi so với các năm
> trước", nên đây là nguồn tốt nhất đang có — nhưng **là luật 2025, chưa phải
> 2026**. Chi tiết + mức tin cậy từng mục:
> [aic2025_rules_research_2026-08-08.md](_archive/aic2025_rules_research_2026-08-08.md).
>
> **Việc chặn lớn nhất còn lại không phải kỹ thuật:** BTC cam kết công bố
> phương thức đánh giá và chỉ số chấm điểm **chậm nhất 25/07/2026** (bảng tổng
> hợp thắc mắc thí sinh, dòng 12) — mốc này **đã qua**. Phải đi lấy tài liệu đó
> và đối chiếu lại toàn bộ kết luận dưới đây.

### P0-03 — Schema file nộp chính thức + upload dry-run
- **Hiện trạng:** `backend/aic/submission.py` dùng adapter `aic_ranked_csv` tự định nghĩa (cột `query_id,rank,video_id,frame_id,answer_text`). Đã có sẵn seam `export_answers_*` để thay adapter mà không sửa caller.
- **Cập nhật 2026-08-08 — có spec 2025 🟢:** một `.csv` **cho mỗi query**, tên
  `query-<N>-{kis,qa,trake}.csv`, **không header**, UTF-8, ≤100 dòng, thứ hạng =
  thứ tự dòng. `KIS: <video>, <frame_idx>` · `QA: <video>, <frame_idx>, <answer>`
  (≤100 ký tự) · `TRAKE: <video>, <frame_1>, ..., <frame_N>`. Tất cả nằm trong
  thư mục **`submission`**, zip cả thư mục, chỉ nhận `.zip`. Video **không** có
  `.mp4`.
- **✅ Đã cắm 2026-08-08 (R1+R2):** `export_answers_aic_official` +
  `scripts/aic_pack_submission.py` (ranked csv → zip nộp được, có `--dry-run`)
  + `validate_submission.py --format official_zip` bắt đủ 9 ca hỏng gồm cả 5
  lỗi BTC liệt kê; zip byte-reproducible để hash làm evidence. 24 test mới
  (`tests/test_aic_official_submission.py`). **Đính chính 2026-08-08 (phiên nhà,
  phần 2):** full suite thật là **462 → 474 passed, 1 skipped, exit 0** khi chạy
  bằng `.venv/Scripts/python.exe -m pytest -q`. Con số "449 pass / 1 fail
  (`test_ocr.py` thiếu cv2)" ghi trước đó là do chạy nhầm **python hệ thống**
  (3.14, không có cv2); venv project có `cv2 4.13.0`, `test_ocr.py` pass.
- **Cập nhật 2026-08-12 — phần "spec" hạ xuống 🟢:** Codabench comp. **10187**
  (AIC 2025 Bảng A, API công khai) xác nhận nguyên văn spec 2025, và người dùng
  xác nhận format 2026 giống 2025 (tăng độ khó/đa dạng, không đổi định dạng).
  ⚠️ Đây là **sự thật lịch sử 2025 + xác nhận nội bộ**, *chưa* phải văn bản BTC
  2026 về định dạng nộp — PDF 6 trang không nói một chữ nào về định dạng file.
- **Chặn bởi:** không còn chặn về *spec*. Còn lại hai thứ: **burn-in thật trên
  portal** (chưa ai upload lần nào — xem C1 trong
  [Prequal_21Aug_Readiness_Final_Report.md](Prequal_21Aug_Readiness_Final_Report.md)),
  và **tên file**: mapping `query_id → <N>` (`q101` → `query-101-kis.csv`) là suy
  đoán, phải đối chiếu tên query BTC phát thật.
- **Acceptance:** byte/schema parity với sample BTC; upload dry-run thành công; thêm versioned official adapter.

### P0-02 (phần còn lại) — Q&A matcher parity với BTC
- **Đã làm:** đổi tên `default_answer_matches` → `exact_answer_matches` (bỏ nhãn "semantic" sai); thêm `provisional_answer_matches` (số↔chữ EN/VI, bỏ dấu) sau cờ `--matcher provisional`, luôn in nhãn `UNOFFICIAL`.
- **Chặn bởi:** thuật toán so khớp ngữ nghĩa chính thức của BTC chưa biết (Q-06).
- **Ai gỡ được:** BTC công bố scorer/golden set Q&A.
- **Acceptance:** provisional matcher đạt parity với official scorer trên số/synonym/EN-VI; hoặc thay bằng adapter official.

### P0-06 — Tính hợp lệ của frame ID nội suy (densify)
- **Đã làm:** mapped-only là mặc định ở domain layer `fill_slots_dense`, `run_query`, CLI search và validator profile `--prequal` — không chỉ ở CLI. Chỉ legacy plan tường minh mới phát frame nội suy và luôn có observability/cảnh báo.
- **Cập nhật 2026-08-08 — luật 2025 nói frame nội suy HỢP LỆ 🟢:** điều kiện
  đúng là `id ∈ [s, e]` (nguyên văn *"nằm trong khoảng đáp án đúng"*), tức một
  **khoảng**, không phải khớp đúng keyframe BTC phát. Mapped-only vì thế **an
  toàn nhưng bảo thủ quá mức**; bật `density > 1` là hợp lệ về luật.
- **Chặn bởi:** không còn chặn về tính hợp lệ. Chặn còn lại là **Q-01 — độ rộng
  `[s,e]`**, BTC chưa công bố. Range rộng → nội suy gần như miễn phí; range hẹp
  → dễ trượt. Chưa đủ cơ sở để đổi default.
- **Ai gỡ được:** BTC trả lời Q-05 hoặc cung cấp official validator/golden submission để kiểm.
- **Acceptance:** official validator chấp nhận sample nội suy → có thể bật lại density > 1 an toàn.

### P1-10 (phần còn lại) — BTC chấm TRAKE tuple sai cardinality thế nào
- **Đã làm:** validator (`--query-manifest`) hard-error khi số frame != `n_events`. **Không** đụng `rscore_trake` (giữ hành vi index-aligned) vì cách BTC xử lý chưa rõ.
- **Cập nhật 2026-08-08 — cả hai quyết định đều đúng 🟢:** luật 2025 chấm TRAKE
  **partial theo tỉ lệ** `(1/N) Σ_j 𝟙(id_j ∈ [s_j, e_j])`, video sai → 0. Tức
  `rscore_trake` index-aligned là đúng, **không cần strict mode**. Song song,
  format gate vẫn phải chặt: *"Số lượng Frame ID phải khớp với số events"* và
  "TRAKE sai số frame" nằm trong 5 lỗi thường gặp BTC liệt kê → hard-error của
  validator đúng chủ trương.
- **Chặn bởi:** 🟡 chỉ còn: file sai số frame bị reject **cả submission** hay chỉ query đó bị 0.
- **Acceptance:** scorer khớp hành vi official; nếu BTC = "0 khi sai N" thì thêm strict mode vào `rscore_trake`.

### Các câu hỏi BTC còn treo (từ FINAL_REPORT.md)

**Cập nhật 2026-08-08** sau khi đọc luật AIC 2025:

| Q | Nội dung | Trạng thái mới |
|---|---|---|
| Q-01 | Range width mỗi task | 🔴 **vẫn hở** (2026-08-12: không đổi) — xác nhận **có** range `[s,e]`, không rõ rộng bao nhiêu. Bằng chứng mới làm câu hỏi *cụ thể hơn* chứ không đóng nó: chính PDF BTC cho ví dụ **KIS `[500,510]` = 11 frame** nhưng **Q&A `[800,900]` = 101 frame** — lệch gần 10 lần, và chỉ TRAKE có phát biểu chung ("thường dưới 10 frame"). Nếu cửa sổ KIS thật cũng hẹp như ví dụ của nó thì **KIS cũng dính trần ~31%**, tức Track A không phải tuỳ chọn. Câu 1 trong [thư gửi BTC](btc_email_questions_2026-08-09.md) hỏi đúng chỗ này; **thư chưa gửi**. |
| Q-02 | Duplicate answer policy | 🟡 luật không nêu phạt; Final Score lấy `max` trên top-k nên trùng chỉ **phí slot**, không trừ điểm. |
| Q-04 | Duplicate frame policy | 🟡 như Q-02. |
| Q-06 | Thuật toán khớp answer Q&A | 🔴 **vẫn hở** — luật 2025 tự mâu thuẫn: một chỗ "so sánh dưới dạng chuỗi chính xác", chỗ khác "chính xác về mặt ngữ nghĩa". Giữ `exact` mặc định + `provisional` sau cờ là đúng. |
| Q-07 | Batch 2 schema/order/release | 🔴 không có thông tin 2026. 🟡 quy mô 2025 = **1.478 video / 324 giờ** → batch 2 ước ~600 video nữa (batch 1 = 873). |
| Q-09 | Runtime/memory/file/deadline | 🟢 **có số chính xác từ API Codabench 10187** — bảng nhịp nộp dưới, cộng bảng đối chiếu ở [aic2026_official_rules_digest.md §5](../Competition/aic2026_official_rules_digest.md). Vẫn là **lịch 2025**; ngày/giờ 2026 (19g30 21/8, 28/8, 4/9) đến từ group BTC, còn *độ dài mỗi đợt* và *số lượt* thì chưa. |

#### Q-09 — nhịp nộp bài và giới hạn (luật 2025) 🟡
Sơ tuyển 2025 có **3 gói query**, mỗi gói **3 lượt nộp**, cộng một phase
**nộp thử nghiệm** riêng (10 lượt/ngày, ~1 tuần) để burn-in định dạng miễn phí.
Time limit chấm: 600 s (lượt 1) → 1200 s (lượt 2) → 1600 s (lượt 3). Không nêu
giới hạn RAM.

Ba rủi ro vận hành, mức nghiêm trọng cao:
1. 🔴 **Lượt nộp CUỐI được tính, không phải lượt tốt nhất** (`Force_Last`).
   Nộp thử sau khi đã có bài tốt = **mất điểm**.
2. 🔴 **Nộp sai định dạng vẫn tiêu một lượt** trong 3 lượt.
3. 🟡 **Public leaderboard chỉ dùng 50% đáp án**, private dùng 100% → **không
   được tune theo điểm public**.

---

## Nhóm B — Chờ dữ liệu / model / artifact thật

Artifact BTC batch 1 (`map-keyframes`, `clip-features-32`, `media-info`) đã có trong workspace. `data/aic_corpus` đã được rebuild sau B2 (exact command `py pipelines/build_aic_corpus.py`, exit 0, `meta.json` mới có `schema_version=2` + `features_sha256`/`rows_sha256`, số liệu `n_rows=177321 / n_videos=873 / n_shots=80760 / dim=512`). ~~**Ngoại lệ `objects`:** bản `objects-aic25-b1` tải về chỉ có 7/873 video, nên kênh object boost hiện gần như trơ.~~ **Sai từ 2026-08-07, xoá 2026-08-12:** `objects-aic25-b1` đã tải lại **đủ 873/873 video** (177.321 file JSON, `objects.jsonl` = 168.470 row, coverage 100%, không còn WARNING) — chính file này đã ghi việc đó ở `### P0-05 residual` bên dưới trong khi đoạn mở đầu vẫn giữ con số cũ, tức tài liệu tự mâu thuẫn suốt 5 ngày. Ảnh hưởng thật của kênh object đo trên 100 query: **+0,002 (EN) / +0,006 (VI)**. Các mục dưới đây chỉ còn block bởi dependency cụ thể được nêu trong từng finding; không còn được quy chung thành "thiếu raw batch 1".

### P1-01 — TRAKE full-rate decode (Tier-3)
- **Chặn bởi:** video gốc BTC có nhưng chưa đưa vào lượt test này vì dung lượng; đồng thời chưa có GT event thật để đánh giá.
- **Ai gỡ được:** provision video cho lượt test sau và annotate GT event thật.
- **Acceptance:** so sánh recall event sparse vs full-rate trên GT thật.

### P1-05 — KPI contract + ≥50 GT định dạng AIC
- **Hiện trạng:** `benchmark.py` dùng proxy discrete + ngưỡng tự đặt 0.50; `groundtruth.py` thừa nhận là proxy.
- **Đã làm:** `scripts/aic_make_gt.py` đã sẵn sàng chuyển timestamp annotation thành GT range theo kiểu fail-closed; phần còn lại là công annotate của con người.
- **Cập nhật 2026-08-07:** phần dữ liệu đã xong — `data/eval/queries_btc.jsonl`
  có **100 query verified** → `aic_ground_truth_btc.jsonl` (100 GT range, fps
  thật từ map-keyframes). Còn thiếu: contract KPI được duyệt và report per-type.
- **Chặn bởi:** contract KPI chưa được duyệt (không còn chặn bởi số lượng GT).
- **Ai gỡ được:** Leader duyệt KPI contract.
- **Acceptance:** ~~≥50 GT AIC-format~~ (đạt: 100), contract được leader duyệt, report R@all cliffs + per-type.

### P1-11 — E2E dữ liệu thật cả ba task
- **Chặn bởi:** raw batch 1 đã có, nhưng lượt chạy này chưa ghép đủ live CLIP model (~354 MB), video, GT thật và platform upload cho cả ba task.
- **Acceptance:** clean-machine load→search→100 slots→validate→score với logs/hashes cho KIS/Q&A/TRAKE.

### P1-07 — E2E batch 2
- **Đã làm:** builder đọc đủ 5 cột manifest, `batch_id` vào `CorpusRow`, `aic_search --manifest` load media đa batch, collision → error.
- **Chặn bởi:** chưa có artifact batch 2 thật và Q-07 chưa xác nhận schema/order/release.
- **Ai gỡ được:** BTC phát hành batch 2 và schema chính thức.
- **Acceptance:** hai batch thật load→search→export→validate với per-batch counts nhất quán.

### P1-03 (validate) — thuật toán `expected_gain` chưa chứng minh trên GT thật
- **Đã làm:** implement greedy tối ưu expected Final Score, sau cờ `--ranking expected_gain`, **default OFF**. Oracle test cho thấy **net win** so Hamming (110 thắng / 17 thua / 73 hòa trên 200 phân phối synthetic, tổng +0.47) nhưng **KHÔNG** thắng từng-case (greedy là xấp xỉ, không tối ưu).
- **Chặn bởi:** không có GT TRAKE thật để xác nhận lợi ích thực tế.
- **Acceptance:** trên blinded TRAKE GT, `expected_gain` ≥ `hamming` về Final Score → có thể cân nhắc đặt default.

### P2-05 · P2-07 · P2-09
- **P2-05** trọng số shot/boost (cosine .80, time 8s, boost .05/.03) ~~chưa
  ablation trên GT thật~~ **chiều cosine-threshold đã ablation 2026-08-07**:
  `SHOT_COS_THRESHOLD=0.80` được tune trong không gian CLIP (dim 512, 0,456
  shot/frame) và bị kế thừa nguyên cho so400m (dim 1152), nơi cùng ngưỡng chỉ
  cho 0,291 shot/frame (51.642 shot, thay vì 80.760 nếu theo mật độ CLIP) —
  gộp shot quá thô, làm bước diversify-across-shot khắt khe bất thường với
  nhánh so400m. Sweep trên `features.npy` thật (không cần GPU/ảnh, xem
  `scripts/aic_reshot_corpus.py`) tìm ra 0,883 khớp mật độ CLIP (80.776 shot);
  đo lại trên 100 query GT: nhánh so400m đơn lẻ (Track C′) 0.2540 → 0.2860
  (+12,6%), nhánh `vinai→so400m` 0.3740 → 0.4260 (+13,9%), **fusion 3 nhánh
  0.4880 → 0.5040**. Code: `backend/aic/corpus.py`
  (`SHOT_COS_BY_EMBED_SPACE`/`shot_cos_threshold_for`), `build_corpus` nay tự
  hiệu chỉnh theo `embed_space` nên lỗi kế thừa mù không tái diễn cho model
  mới. **Còn lại chưa ablation:** boost weight .05/.03 (đo trung tính điểm khi
  bật lại kênh lexical VI, xem H1 dưới) và time-gap 8s.
- **P2-07** ~~chưa đo peak RSS thật~~ **đã đo 2026-08-07**: 1.219 MiB (corpus CLIP) và 3.245 MiB (corpus so400m) sau 1 query. "Tier-0 163 MB" là kích thước nén trên đĩa.
- **P2-09** TRAKE fixed top-50 prefilter + hedge chưa đo video-recall@K.
- **Chặn bởi:** artifact batch 1 đã có, nhưng cần live model/GT/video và thiết kế benchmark được duyệt để đo. **Acceptance:** report ablation/RSS/recall trên artifact thật — **chiều shot-threshold đạt acceptance**; boost-weight và time-gap vẫn mở.

### P3-02 · P3-05 — Evidence bundle
- Source batch 1 hiện đã có; blocker còn lại là clean rerun có exact command, hash, environment và log cho corpus/object report.
- **Acceptance:** clean rerun cho ra byte/metric parity, kèm manifest hash/env.

---

## Nhóm C — Quyết định kiến trúc (cần con người quyết, không phải bug)

### API không có authentication (phát hiện khi fix NEW-1/NEW-2)
- **Hiện trạng:** toàn bộ `backend/api/` không có một lớp auth nào (`grep Depends|HTTPBearer|Authorization` ra rỗng). Path traversal ở `/api/submission/*` đã được vá (Batch 1), nhưng endpoint vẫn mở.
- **Chặn bởi:** cần quyết định phạm vi triển khai (local-only demo? deploy public?) trước khi chọn cơ chế auth.
- **Ai gỡ được:** chủ dự án quyết mô hình triển khai.
- **Acceptance:** nếu deploy ngoài localhost → thêm auth (API key/session) cho các endpoint ghi (`/submit`, `/submission/export`, `/query/*/selection`).

### Quyền sở hữu query manifest cho profile `--prequal`
- **Hiện trạng:** cổng `--prequal` đã dựng và bắt buộc corpus + mapped-only + query manifest. **Cập nhật 2026-08-07:** `data/eval/query_manifest_btc.jsonl` (100 dòng, sinh từ `queries_btc.jsonl`) là manifest thật đầu tiên; `--prequal` chạy qua trên bài nộp 100 query, exit 0 — sau khi vá lỗi `sys.path` khiến cổng này chưa từng pass (xem đợt 4).
- **Chặn bởi:** chưa có quyết định ai sở hữu việc tạo, review và version manifest này; manifest hiện tại chỉ phủ query set nội bộ, chưa phải query ID của BTC.
- **Ai gỡ được:** Leader gán owner cho data/evaluation contract.
- **Acceptance:** manifest được review, có provenance/version, bao phủ toàn bộ query ID BTC và chạy `--prequal` thành công.

### P0-05 residual — `objects.jsonl` ngoài vành đai integrity + coverage 7/873
- **Hiện trạng:** `data/aic_corpus/objects.jsonl` do `pipelines/build_aic_objects.py` ghi riêng; `save_corpus` không hash và `load_corpus` không kiểm tra file này. Rebuild corpus không rebuild object artifact.
- **Coverage thật (đo 2026-08-05):** `objects.jsonl` chỉ có 1.188 row / 7 video (`L24_V028, L24_V045, L25_V042, L26_V321, L26_V361, L26_V362, L28_V016`) = 0,67% corpus. Nguồn raw `data/objects-aic25-b1/objects/` cũng chỉ có 7 thư mục — tức bản tải về **thiếu**, không phải lỗi build. `OBJECT_BOOST_WEIGHT` vì thế đang cộng điểm cho <1% corpus; mọi benchmark bật `--use-objects` không đo được gì có ý nghĩa.
- **Đã làm (code, đợt này):** `scripts/aic_search.py` nay in coverage object index đối chiếu corpus và cảnh báo `WARNING` khi < 90% — kênh trơ không còn im lặng. Vẫn **chưa** đưa `objects.jsonl` vào vành đai hash.
- **Rủi ro:** file stale có thể gán detection sang keyframe khác, cùng lớp lỗi vector/keyframe alignment với P0-05; vì vậy Batch 2 không đồng nghĩa toàn bộ corpus đã được bảo vệ integrity.
- **Cập nhật 2026-08-07:** (1) **đã xong** — `objects-aic25-b1` tải lại đủ 873/873 video (177.321 JSON), `objects.jsonl` = 168.470 row, `aic_search --use-objects` in coverage 100% không còn WARNING. Ảnh hưởng thật của kênh này: +0,002 (EN) / +0,006 (VI) trên 100 query.
- **✅ ĐÓNG 2026-08-08 (phiên nhà, phần 2):** chọn **manifest hash riêng** (không nhét vào `meta.json` corpus — object có build step + nhịp refresh riêng). `backend/aic/objects.py`: `ObjectIndex.load(verify_hash=True)` mặc định verify `objects.meta.json` cạnh file (sha256 + n_rows + n_videos), fail-closed; `write_objects_meta()` để backfill file tin cậy; `build_aic_objects.py` tự ghi manifest sau mỗi build; `aic_search --skip-objects-hash-check` khớp `--skip-corpus-hash-check`. Manifest cho bản 873-video hiện tại đã ghi (`sha256=67d17af8…`). +3 test (thiếu manifest → reject; sha lệch → reject; round-trip có manifest → OK).
- **Acceptance:** ~~object index phủ ≥ 90% corpus video~~ (đạt: 100%); ~~hash + row identity/provenance verify fail-closed~~ (đạt).

### PR56-NEW-008 — Báo cáo test phải phản ánh đúng process
- **Hiện trạng:** PR body từng gọi full-suite pass trong khi một command khác có failure OCR; đây là lỗi quy trình báo cáo, không phải lỗi code runtime mới.
- **Đã làm:** quy ước evidence từ đợt 3 là ghi exact command, environment, exit code, số pass/fail/skip và mọi test bị exclude.
- **Acceptance:** PR/report không dùng cụm “full suite pass” nếu command full suite trả exit code khác 0.

---

## Đã sửa trong đợt này (tham chiếu nhanh)

| Finding | Batch đợt trước | Batch đợt 3 | Ghi chú |
|---|---:|---:|---|
| NEW-1, NEW-2 | 1 | — | Path traversal ở submission API |
| P0-01, P0-02(phần), P2-02 | 2 | — | GT-denominator + matcher trung thực |
| P0-05, P2-01, NEW-5 | 3 | B0, B2 | Keyframe non-decreasing; corpus schema/hash fail-closed |
| P0-04, P0-06, P1-04, P1-09, P1-10(validator) | 4 | B0, B3, B5 | TRAKE fill; mapped-only domain default; prequal validator |
| P1-06, NEW-3 | 5 | B6 | Provenance và cảnh báo fallback ngôn ngữ CLIP |
| P1-02, P1-03 | 6 | — | TRAKE monotonic + ranking sau cờ |
| NEW-4, P2-03, P2-04 | 7 | — | Multi-batch provenance + collision |
| P1-08 | 8 | B4 | Coverage gate chạy trước atomic export |
| P2-06, P3-06, P2-08 | 9 | — | CI/deps/branch (hạ tầng) |
| P2-05 | — | B0 | BM25 metadata scoring và tokenizer tiếng Việt |
| P1-05 | — | B0 | Công cụ timestamp → GT fail-closed |
| PR56-NEW-005 | — | B1, B4 | Atomic text output và wire vào submission/review/apply-answer |
| PR56-NEW-002 | — | B2 | Hash/schema corpus verify mặc định |
| PR56-NEW-003 | — | B3 | Mapped-only ở domain layer |
| PR56-NEW-001 | — | B5 | Invariant validator + profile `--prequal` |
| PR56-NEW-007 | — | B6 | CLIP language provenance |
| P3-03, PR56-NEW-009 | — | B7 | Benchmark gate/comment thống nhất Final Score |
| PR56-NEW-006 | — | B8 | Redact absolute path tại biên API |
| P3-01, P3-04 | — | B9 | Cập nhật provenance, blocker và acceptance trong tài liệu |

**Ghi chú P3-01/P3-04:** provenance/runbook vẫn phụ thuộc câu trả lời BTC (Q-03/Q-04) để tránh overclaim. P3-03 đã được đóng ở B7 bằng việc thống nhất comment, docstring và regression test với gate Final Score đang chạy.

**NEW-6 (rác repo):** 11 file `probe_*.db` + `ffmpeg.exe` ở root — đã kiểm tra `.gitignore` (dòng `ffmpeg.exe`, `*.db`) và `git ls-files`: chúng **không** được track, nên không ảnh hưởng PR. Không cần hành động.

---

## Cập nhật 2026-08-23 (Làn B — chặn trước T3.2)

Nguồn: [`AIC_LaneB_PreT32_Review_Fixes_2026-08-23.md`](AIC_LaneB_PreT32_Review_Fixes_2026-08-23.md),
xác minh lại trên artifact thật. Số đo và hash nằm ở
[`AIC_LaneB_Provenance_Addenda_2026-08-23.md`](AIC_LaneB_Provenance_Addenda_2026-08-23.md)
và [`AIC_OCR_A2_Amendment_2026-08-23.md`](AIC_OCR_A2_Amendment_2026-08-23.md) — file này chỉ
ghi *vì sao chưa đóng được*, không lặp lại giá trị.

### LB-07r · Working-tree state của producer OCR
- **Chặn bởi gì:** không ai chụp trạng thái cây trong 9,88 giờ producer chạy. `ocr_meta.json`
  ghi `git_commit 156e938` + `git_dirty false`, nhưng đó là trạng thái của lần
  `--finalize-only` lúc 10:23:26, còn producer đã kết thúc 09:45:25 — 38 phút trước commit đó,
  và commit đó có tiêu đề *"hai bản vá OCR đã mất"*. Không có patch lưu lại.
- **Ai gỡ được:** không ai. Thông tin đã mất, không tái tạo được bằng suy luận.
- **Acceptance khi gỡ xong:** không áp dụng. Đóng bằng cách **ghi `UNKNOWN` có ghi nhận** và
  không để báo cáo nào tuyên bố producer là reproducible. Input (map + keyframes) đã hash nên
  phần *dữ liệu vào* thì truy được; phần *code sinh ra* thì không.

### LB-07w · Hash trọng số model OCR, và `versions.vietocr = null`
- **Chặn bởi gì:** `versions` chỉ ghi phiên bản thư viện, không ghi revision/hash trọng số.
  Riêng `vietocr` là `null` dù `engine` khai `paddleocr+vietocr` và `recognizer_strategy` là
  `cascade` — mâu thuẫn nội tại chưa giải được từ artifact.
- **Ai gỡ được:** người giữ máy đã chạy, nếu môi trường còn nguyên (`pip freeze`, cache model).
- **Acceptance khi gỡ xong:** ghi revision + sha256 trọng số vào addenda; **không** OCR lại chỉ
  để lấy metadata, và **không** ghi đè `runs/ocr/*`.

### LB-P201r · GPU/VRAM thật của máy Làn B
- **Chặn bởi gì:** `runs/ocr/README.md:5` ghi RTX 4060 Laptop 8 GB; tiêu đề hai báo cáo kia ghi
  24GB + RTX 5060. `ocr_meta.json` chỉ có `device: cuda:0`, không phân xử được.
- **Ai gỡ được:** người giữ máy.
- **Acceptance khi gỡ xong:** một dòng xác nhận trong addenda. **Không sửa hai file gốc** —
  đính chính là thêm vào. Không chặn payload; chỉ chặn việc ngoại suy thời gian chạy sang máy khác.

### LB-P202r · Revision model dịch và human review của `query_en`
- **Chặn bởi gì:** `queries_p1_vi2en_vinai.jsonl` có `source_sha256` + `provenance` cho phía
  tiếng Việt, nhưng không có key nào về model dịch, config, hay review. Tên model chỉ suy được
  từ **tên file**.
- **Ai gỡ được:** người đã chạy bản dịch.
- **Acceptance khi gỡ xong:** sidecar ghi revision + config + trạng thái review. Đây là P2 về
  mức độ nhưng **chặn tái lập hết đường**: `query_en` là input của arm1 và arm2 trong mọi
  baseline, nên baseline chỉ tái lập được tới ranh giới bản dịch.

### LB-04h · Nhãn độc lập cho 7 câu text-bearing
- **Chặn bởi gì:** cần người chấm. Máy đã dựng sẵn 7 sheet + protocol niêm phong
  (`data/eval/ocr_gate_protocol.json`, seed 20260823) và khung
  `data/eval/ocr_gate_adjudication.jsonl`; `check` đang đỏ đúng vì chưa ai chấm.
- **Ai gỡ được:** người — khoảng 7 × 10–20 phút. q4 phải ground lại **không mở `runs/ocr/`**;
  q3 phải adjudicate lại vì cửa sổ 866,9–868,6 s hiện không có mapped keyframe nào.
- **Acceptance khi gỡ xong:** `aic_ocr_gate_labels.py check` xanh, `build` xanh, 0 verdict rỗng,
  0 nhãn dẫn artifact OCR. Cho tới lúc đó, báo cáo bàn giao ghi
  `ACCEPTANCE GATE INCOMPLETE` cho riêng phần 7 câu.
