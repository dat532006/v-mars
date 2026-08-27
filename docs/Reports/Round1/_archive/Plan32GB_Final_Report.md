# Plan32GB — Báo cáo bàn giao cuối

> Phiên 2026-08-09 · nhánh `Cuong/vi-query-reembed-netcafe` · commit gốc `5d16efe`
> ("docs: add hardware plan reports") · cây làm việc **chưa commit** (không có yêu cầu
> push và không push gì).
>
> **Updated after Review Round 2 fix pass — 2026-08-10, HEAD `5d16efe`, cây làm việc vẫn
> chưa commit.** §5.3, §15 và §17 đã sửa theo trạng thái sau fix; toàn bộ diễn biến vòng
> sửa nằm ở **§18**. Mọi số đo cũ giữ nguyên — không có số nào bị viết lại.
>
> Mọi con số dưới đây đo trên chính máy này trong phiên này. Điểm số luôn là
> **Mean Final Score nội bộ trên 100 query KIS đã annotate**, không bao giờ là điểm
> leaderboard AIC 2026. Chỗ nào không chứng minh được thì ghi rõ là không chứng minh được.

---

# 1. Tóm tắt điều hành

| Task | Trạng thái |
|---|---|
| **T1** — nối engine AIC ra API + UI vận hành | **PASS** |
| **T2** — producer precompute query | **PASS** (local) · nghiệm thu cross-machine **WAITING_EXTERNAL** (Plan4GB U6) |
| **T3** — thí nghiệm fusion phía truy vấn | **PASS** (đã chạy) — cả bốn ứng viên **REJECTED_EXPERIMENT** |
| **T4** — diễn tập nộp bài | **PASS** phần local · các bước trên portal BTC **WAITING_EXTERNAL** |
| **T5** — chuẩn bị buổi thuê GPU | **PARTIAL** — workflow + sharding xong; chọn encoder **NEEDS APPROVAL** |
| **T6** — OCR | **BLOCKED** ×3 (ảnh keyframe, Python/Paddle, và không có nơi tiêu thụ OCR trong `backend/aic`) |

**Kết quả chính của T1 không phải là điểm — mà là điểm số giờ đã lái được bằng tay.**
Trước phiên này, `grep -rn "aic" backend/api/` trả về rỗng: cấu hình cho 0.5240 chỉ
chạm tới được từ CLI. Bây giờ nó chạy sau `POST /api/aic/search` và một bảng điều khiển
vận hành lái bằng bàn phím, và file CSV fusion mà service trả về **giống từng byte** với
file CLI sinh ra (`27e5de72…`).

**Cấu hình tốt nhất vẫn là 0.5240** — arm1 + arm2 + arm3(`mean`), RRF k=3. T3 thử bốn
cách để vượt qua nó và cả bốn đều thua.

Số đo mới đáng để ra quyết định nhất, từ bảng phân rã theo loại nội dung (§9):

| loại nội dung | n | Final | R@100 |
|---|---:|---:|---:|
| visual | 39 | 0.6462 | 0,90 |
| counting | 15 | 0.6533 | 0,80 |
| event | 20 | 0.4000 | 0,55 |
| **ocr** | **26** | **0.3615** | **0,50** |

Một nửa số query gắn nhãn OCR **không có đáp án đúng ở bất kỳ đâu trong 100 ô**. Người
lái không cứu được nhóm đó — đáp án không nằm trong danh sách. Điều này định khung lại
backlog: chỗ thủng R@100 tập trung ở query OCR và event, và một người lái hoàn hảo trên
danh sách hôm nay chỉ đáng **+0.0360**, trong khi giải thật sự được nhóm đó đáng tới
**+0.1660**.

**Chặn còn lại:** ảnh keyframe BTC (chặn OCR, re-embed, duyệt bằng mắt), máy không có
Python 3.11 (chặn mọi việc dính Paddle), phase nộp thử nghiệm của BTC chưa mở (chặn việc
xác nhận mapping tên file và diễn tập `Force_Last`), và không có GPU.

**Kết luận cuối: COMPLETE_WITH_EXTERNAL_PENDING.**

---

# 2. Môi trường

| | |
|---|---|
| Máy | Intel Core Ultra 5 125H · 14 nhân / 18 luồng · **31,61 GB RAM** |
| GPU | Intel Arc tích hợp — **torch không dùng được**; mọi việc model đều chạy CPU |
| Đĩa | C: còn 11,5 GB · D: còn 485 GB |
| OS | Windows 11 Home 10.0.26200, PowerShell |
| Python | `.venv` **3.14.2** (hệ thống chỉ có 3.14 — không có 3.11) |
| Cache model | `HF_HOME=D:\hf-cache` — so400m 4,3 GB, timm CLIP 1,7 GB, VinAI 1,6 GB |
| Offline | mọi lượt chạy model đều bật `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 AIC_OFFLINE=1` |
| Thư viện chính | torch 2.12.0 · transformers 5.14.1 · numpy 2.4.5 · sentence-transformers 5.7.0 · fastapi 0.136.1 · uvicorn 0.47.0 · pydantic 2.13.4 · pytest 9.0.3 · ruff 0.15.13 |
| Frontend | Vite 8 · React 19 · TypeScript 6 · Tailwind 4 |

---

# 3. Bảng trạng thái task

| Task | Trạng thái | Cài đặt | Bằng chứng runtime | Còn thiếu |
|---|---|---|---|---|
| T1.1 tách service/fusion | PASS | `backend/aic/service.py`, `fusion.py`, `translate.py`; CLI thành lớp mỏng | 4 artifact giống từng byte | — |
| T1.2 hồi quy CLI | PASS | — | arm1 `d990f342…`, arm2 `9e6a687a…`, arm3 `fde95e32…`, fusion `27e5de72…` | — |
| T1.3 model nóng | PASS | `AicSearchService` + lock | 100 query / tổng 160,8 s; mỗi không gian nạp tower đúng 1 lần | — |
| T1.4 API | PASS | `backend/aic_app.py`, `api/aic_routes.py` | server chạy thật, 100 query qua HTTP | — |
| T1.5 UI vận hành | PASS | `frontend/src/aic/*` | trình duyệt: tìm → đổi thứ tự → xuất → validate | không có ảnh keyframe để hiện |
| T1.6 bỏ qua NMT + latency | PASS | gõ EN / cache / NMT tuỳ chọn | p50 1.551 / 1.525 / 7.154 ms | — |
| T2 producer | PASS | `query_embeddings.py`, `aic_precompute_queries.py`, `aic_verify_precompute.py` | fusion từ vector cache giống từng byte với 0.5240 | CLI phía tiêu thụ cho máy 4 GB = Plan4GB U6 |
| T3 thí nghiệm | REJECTED_EXPERIMENT ×4 | `aic_eval_matrix.py`, `aic_shorten_queries.py` | ma trận GT đủ 7 cột cho từng lượt | — |
| T4 diễn tập local | PASS | packer/validator sẵn có | prequal→pack→validate exit 0, 5,89 s, ZIP byte-reproducible | — |
| T4 portal BTC | WAITING_EXTERNAL | — | — | phase thử nghiệm chưa mở |
| T5 chuẩn bị GPU | PARTIAL | `--shard`, `--plan-only`, manifest đầu ra, sửa docstring | phân mảnh đã kiểm trên map 873 video thật; 15 test; throughput CPU **0,246 ảnh/s → 199,9 giờ** | encoder NEEDS APPROVAL; không có GPU để smoke |
| T6 OCR | BLOCKED | — | ba chặn độc lập đã chứng minh | keyframe + Python 3.11 + một nơi tiêu thụ OCR |

---

# 4. T1 — Nối AIC ra API / UI

## 4.1 Kiến trúc trước → sau

Trước: hai stack không có đường gọi nhau (`CURRENT_SYSTEM_ARCHITECTURE.md` §5). Pipeline
tính điểm nằm bên trong `scripts/aic_search.py`; `backend/api/` không có một dòng nào
nhắc tới `aic`.

Sau:

```
frontend/src/aic  ──HTTP──▶  backend/aic_app.py  ──▶  backend/api/aic_routes.py
                                                          │
scripts/aic_search.py ─────────────────────────────▶  backend/aic/service.py
scripts/aic_fuse.py   ─────────────────────────────▶  backend/aic/fusion.py
scripts/aic_translate_queries.py ──────────────────▶  backend/aic/translate.py
```

Cả hai lối vào gọi **một** cài đặt duy nhất. `scripts/aic_search.py` bớt 315 dòng và
thêm một khối re-export để những nơi đang import (`tests/test_aic_qa_flow.py`,
`tests/test_aic_search_defaults.py`) chạy y nguyên, không phải sửa.

`backend/aic_app.py` là một **app ASGI riêng**, tách khỏi `backend/app.py`. Lifespan của
app generic gọi `init_database()` và `init_search_engine()`, kéo theo SQLite, index FAISS
W1 và OpenCLIP ViT-L/14 — không thứ nào nằm trên đường thi. Tách ra nghĩa là (a) máy thi
không bao giờ nạp chúng, và (b) `backend/app.py` cùng `backend/api/routes.py`
**không bị sửa một dòng nào**, nên `/api/search` generic không thể hồi quy.

## 4.2 Đối chiếu CLI — bằng chứng hồi quy cốt lõi

Chạy lại qua code đã refactor với cờ mặc định, so với artifact của PR #57:

| Lượt chạy | SHA-256 | Trùng | Điểm |
|---|---|:--:|---:|
| arm1 vinai→CLIP+objects | `d990f342f78f02655d4c6d91eb0bb9decd3b96b6bbf90cc68cf06e16435647f3` | ✅ | 0.3920 |
| arm2 vinai→so400m | `9e6a687a09e852183851d4eb418d07b5ecf154c77d9845283d478faa9f421d3c` | ✅ | 0.4260 |
| arm3 VI thuần→so400m `mean` | `fde95e323f9ec78fa506be4442a8fff22f7bb7f743bfddbbfb75f07a6d9012ff` | ✅ | 0.3420 |
| **fusion RRF k=3** | `27e5de7258e0e3eab8147347c9993ae2181269de08ef6f7ec4406ee6e9c7333b` | ✅ | **0.5240** |

## 4.3 Đường service == đường CLI

Đẩy **API HTTP đang chạy thật** qua cả 100 query (`scripts/aic_service_bench.py`):

* kết quả fusion: **giống từng byte** với fusion của CLI, `27e5de72…`, **0.5240**,
  coverage 100/100 với `--require-full-coverage`;
* riêng arm1 qua service: **cả 10.000 dòng trùng khớp** với `runs/arm1.csv`, đúng thứ tự,
  0.3920.

Mốc nghiệm thu 0.5240 trong Plan32GB §2.5 đã được **kiểm chứng trước khi dùng**, không
mặc định tin: `runs/_f_mean.csv` = arm1 + arm2_standalone + arm3_mean tại k=3, fuse lại
từ đúng ba đầu vào đó và khớp hash.

## 4.4 Một lỗi đối chiếu bị bắt trước khi thành con số sai

CLI nạp arm1/arm2 từ file **standalone** `queries_btc_vi2en_vinai.jsonl`, file này không
có `query_vi`, nên `query_lang.query_texts` rơi về tiếng Anh cho cả kênh *lexical*. Một
service tự nhiên đẩy tiếng Việt vào BM25 sẽ cho 0.4240 thay vì 0.4260 trên arm2.
`ArmSpec.lexical_source` nay khai báo tường minh chuyện này; mặc định `"vector"` tái lập
đúng các lượt đã đo. Phát hiện liên quan ở §12.3.

## 4.5 Model nóng

`AicSearchService` nạp mỗi corpus và mỗi tower đúng một lần. Các lượt nạp được tuần tự
hoá sau một `RLock`; mỗi tower có lock riêng bọc `encode` vì việc vật chất hoá torch theo
kiểu lazy không re-entrant. Tìm kiếm trên corpus là phép nhân ma trận NumPy chỉ đọc,
không cần lock.

Bằng chứng: 100 query fusion trong **160,8 s wall**. Một service nạp lại tower so400m
mỗi request sẽ tốn ~29,7 s mỗi lần — khoảng 50 phút. Warmup lúc khởi động mất ~90 s và
`/api/aic/status` báo `encoder_loaded: true` cho cả ba arm.

## 4.6 API

| Endpoint | Công dụng |
|---|---|
| `POST /api/aic/search` | top-N đã fuse kèm nguồn gốc từng nhánh và thời gian từng nhánh |
| `GET /api/aic/frame/{video_id}/{frame_idx}` | frame đích, ±N hàng xóm thời gian, media-info, link YouTube đúng giây |
| `POST /api/aic/export` | thứ tự đã duyệt → ZIP chính thức → validator → cổng coverage |
| `GET /api/aic/status`, `POST /api/aic/warmup`, `GET /api/aic/health` | vận hành |

*Lệch so với kế hoạch:* Plan32GB §2.3 ghi `POST /aic/search`; thực tế gắn ở
`/api/aic/*` cho khớp quy ước `/api` của app hiện có.

Export không bao giờ dựng byte bài nộp trong UI. Nó gọi `export_answers_aic_official`
sẵn có và `validate_official_submission` sẵn có, rồi thêm cổng coverage mà validator
thiếu, và trả về đúng một boolean `upload_ready` chỉ đúng khi cả hai cùng qua.

## 4.7 UI vận hành

`frontend/src/aic/` — một nhánh cây mới. `main.tsx` rẽ theo đường dẫn (`/aic` hoặc
`#aic`); `App.tsx` không bị đụng, nên bản demo generic không đổi (đã kiểm trên trình duyệt).

Thao tác bàn phím: `j`/`k` di chuyển, **`t` đẩy lên hạng 1**, `Shift+↑/↓` nhích,
`x` loại/phục hồi, `o` mở khoảnh khắc trên YouTube, `e` xuất, `r` reset, `?` trợ giúp.
Thứ tự được lưu vào `localStorage` theo từng query id.

Lượt chạy thật trên trình duyệt với query **q104**:

| Hạng mục | Kết quả |
|---|---|
| trả về 100 ô | ✅ `engine 1525 ms · round-trip 1544 ms · translation: typed` |
| hiện nhánh đóng góp | ✅ chip `arm1 #1`, `arm2 #1`, `arm3 #1`, kèm huy hiệu đồng thuận `3/3` |
| đổi thứ tự bằng phím | ✅ 5×`j` rồi `t` đưa `L23_V014/7334` từ hạng 6 → 1, header hiện "6 reordered by hand" |
| loại bỏ | ✅ `x` → "99 slots to submit (1 excluded)" |
| xuất bài | ✅ ghi ZIP, các dòng đầu của CSV đúng thứ tự đã duyệt, ô bị loại vắng mặt |
| cổng coverage | ✅ **NOT UPLOAD-READY · missing 99** (1 query so với manifest 100 query) |

Bài nộp luôn là toàn bộ danh sách có thứ tự; ô bị loại vẫn hiển thị để quyết định có thể
đảo ngược. UI không có chỗ nào cho phép "chọn một đáp án".

## 4.8 Độ trễ

| Đường | n | p50 | p95 | max |
|---|---:|---:|---:|---:|
| gõ tiếng Anh (bỏ qua NMT) | 100 | **1.551 ms** | 2.158 ms | 2.555 ms |
| trúng cache bản dịch | 6 | **1.525 ms** | 1.792 ms | — |
| NMT VinAI chạy sống | 6 | **7.154 ms** | 10.008 ms | 10.008 ms |
| chỉ arm1 (đường lùi CLIP) | 100 | **134 ms** | 189 ms | — |

Thời gian server theo nhánh trên một query điển hình: arm1 ~100 ms, arm2 ~470 ms,
arm3 ~900 ms. Mẫu NMT là 6 query đầu và p95 của nó đã gồm lần nạp model 1,7 GB một lần
duy nhất; đây **không** phải mẫu ngẫu nhiên và không mâu thuẫn với con số trung bình
11,5 s/query đã công bố trước đó trên cả 100 query.

## 4.9 Về tuyên bố "+0,13 điểm"

Plan32GB §2.2 nói UI vận hành "ăn ngay ~0,13 điểm". **Chưa đo, và báo cáo này không
tuyên bố như vậy.** Cái đo được là dư địa:

| | R@1 | R@5 | R@20 | R@50 | R@100 |
|---|---:|---:|---:|---:|---:|
| fusion, GT gốc | 0,250 | 0,400 | 0,590 | 0,670 | **0,710** |

71% query có đáp án đâu đó trong danh sách, 25% ở hạng 1. **R@100 cho thấy dư địa cho
việc người xếp lại hạng.** Chuyển hoá được bao nhiêu là tuỳ người lái, và chưa có thí
nghiệm human-in-the-loop nào được chạy.

---

# 5. T2 — Producer precompute

## 5.1 Lược đồ artifact

`backend/aic/query_embeddings.py`, cố ý soi gương hợp đồng của corpus, vì nó mang đúng
mối nguy đó — ma trận query sai không gian vẫn nhân ra kết quả sạch sẽ.

```
<dir>/query_embeddings.npy        float32 (N, dim), chuẩn hoá L2, dòng i ↔ query_ids[i]
<dir>/query_embeddings.meta.json  schema_version, n_rows, dim, dtype, embed_space,
                                  model_name, text_field, query_chunking, source_file,
                                  source_sha256, created_utc, query_ids[], features_sha256
```

Fail-closed khi: sai schema version, sai `features_sha256`, lệch số dòng/số chiều, thiếu
`embed_space`, thiếu meta, `query_id` không có trong artifact, lệch không gian embedding,
và khi file query nguồn đã đổi hash kể từ lúc sinh vector. 13 test, mỗi kiểu hỏng một test.

## 5.2 Artifact đã sinh

| Artifact | Dòng × chiều | SHA-256 (`.npy`) | Thời gian encode |
|---|---|---|---:|
| `data/query_embeddings/so400m_vi_mean` (VI thuần, `mean`) | 100 × 1152 | `8d81f341d58633d596c520d020bc1b5dc9f7affd9cfc684fe37eef2a0b3c87eb` | 106,8 s (1,068 s/query) |
| `data/query_embeddings/so400m_en_off` (VinAI EN, `off`) | 100 × 1152 | `0a88a531c36215d0e6dd9e19315279e6cd919cde48bae00bdcee01eb608e096c` | 63,0 s (0,630 s/query) |

Mỗi artifact được đọc lại ngay qua chính loader thật sau khi ghi — thứ không qua nổi cổng
của chính nó thì không rời khỏi máy này.

## 5.3 Tương đương: vector precompute == vector online

`scripts/aic_verify_precompute.py`, cả hai artifact:

```
max |online - cached|        : 0.000e+00   (dung sai 1e-05)
min cosine(online, cached)   : 0.99999982
danh sách 100 slot trùng khớp: 100/100
VERDICT: PASS
```

Mạnh hơn nữa — tìm kiếm **chỉ bằng vector cache**:

| Lượt chạy từ cache | SHA-256 | so với CLI | Điểm |
|---|---|:--:|---:|
| arm3 | `fde95e32…` | giống từng byte | 0.3420 |
| arm2 | `9e6a687a…` | giống từng byte | 0.4260 |
| **arm1 + hai nhánh từ cache, fuse k=3** | `27e5de72…` | **giống từng byte với mốc 0.5240** | **0.5240** |

Nghĩa là hai artifact 456 KB này **chứa đủ** thứ mà fusion cần từ so400m: bài chạy trên
máy này dùng chúng thay cho tower và ra đúng 0.5240. Suy ra rằng một máy chỉ có tower
CLIP 0,35 GB sẽ tái lập được là **suy luận năng lực**, không phải phép đo cross-machine
— chưa máy 4 GB nào chạy, và đường tiêu thụ CLI là Plan4GB U6 (§5.6:
`T2 CROSS-MACHINE ACCEPTANCE: WAITING_EXTERNAL`). Điều đã đóng được là khoảng trống dữ
liệu mà `CURRENT_SYSTEM_ARCHITECTURE.md` §26 ghi là `INCORRECT/NOT IMPLEMENTED`.

## 5.4 Xuất xứ bản dịch

Sinh lại toàn bộ 100 bản dịch qua `backend/aic/translate.py` đã refactor:
**100/100 giống hệt từng ký tự** file `data/eval/queries_btc_vi2en_vinai.jsonl` đang
trong git (1.071,7 s, 10,72 s/query).

Hash file ở lượt đầu vẫn khác: producer của tôi ghi LF trong khi bản gốc ghi CRLF trên
Windows. Đó là **hồi quy do tôi gây ra** và đã sửa (`newline=None`); phát lại bước
serialize với bản sửa cho ra file **giống từng byte** với bản trong git
(`600f630cf63e4c67e59ac9ab90b5bc8a71865a8de09e81f38ac434382ab70007`).

## 5.5 Standalone vs merged — xác nhận, nhưng cơ chế thì phải sửa

Plan32GB §3 cảnh báo phải dùng file standalone vì bản merged cho 0.4240 thay vì 0.4260.
**Xác nhận đúng ở mức arm.** Nhưng cơ chế được nêu thì không phải cái đang xảy ra:

| biến thể arm2 | Final |
|---|---:|
| standalone (lexical rơi về EN) | 0.4260 |
| merged (lexical = VI), boost 0,05 | 0.4240 |
| merged (lexical = VI), **boost 0,00** | 0.4240 |

Tắt hẳn metadata boost **không đổi gì cả** trên file merged — trong khi nó xáo trộn danh
sách rất mạnh (chỉ 1/100 query giữ nguyên thứ tự). Vậy 0.0020 đó là đúng một ô R@k trên
một query, nằm gọn trong ~0.004 tổng ảnh hưởng mà ablation P2-05 đã quy cho cả kênh boost.
Ở mức **fusion**, cả hai biến thể đều cho 0.5240.

Hướng dẫn thực hành vẫn giữ nguyên (dùng file standalone để tái lập chính xác); còn cách
đọc "tại kênh lexical tiếng Việt" thì không đứng vững.

## 5.6 Trạng thái cross-machine

`T2 LOCAL PRODUCER: PASS` · `T2 CROSS-MACHINE ACCEPTANCE: WAITING_EXTERNAL (Plan4GB U6)`

Plan4GB §5 giao cờ tiêu thụ `aic_search.py --query-embedding-file` cho máy 4 GB, nên ở
đây **cố ý không** cài đặt. Phiên này bàn giao lược đồ dùng chung, hàm ghi, loader
fail-closed và công cụ kiểm chứng mà U6 sẽ dùng.

Không upload gì lên Drive — không có uỷ quyền nào cho việc đó. Artifact và hash liệt kê
ở §14 chính là manifest để upload.

---

# 6. T3 — Thí nghiệm fusion

Mọi lượt chạy đều chấm trên GT gốc **và** cả sáu biến thể chống thiên vị. Tiêu chí nhận
(PR #57 §8, Plan32GB §4): thắng ở cửa sổ hẹp (`w0.4`) → nhận vô điều kiện; chỉ thắng ở
cửa sổ rộng → CÓ ĐIỀU KIỆN, tức đặt cược vào Q-01; thua ở cửa sổ hẹp → loại.

## 6.1 Các nhánh ứng viên

| nhánh | GT gốc | kf w2.0 | kf w0.4 | mid w2.0 | mid w0.4 | rnd w2.0 | rnd w0.4 |
|---|---:|---:|---:|---:|---:|---:|---:|
| arm1 vinai→CLIP+obj | 0.3920 | 0.3920 | 0.3160 | 0.2940 | 0.0180 | 0.2700 | 0.0600 |
| arm2 vinai→so400m | 0.4260 | 0.4260 | 0.3420 | 0.2760 | 0.0180 | 0.2660 | 0.0580 |
| arm3 VI→so400m `mean` | 0.3420 | 0.3420 | 0.3000 | 0.2340 | 0.0280 | 0.2140 | 0.0460 |
| E1a NLLB→so400m | 0.3580 | 0.3580 | 0.2760 | 0.2560 | 0.0200 | 0.2440 | 0.0740 |
| E1b NLLB→CLIP+obj | 0.2800 | 0.2800 | 0.2120 | 0.1820 | 0.0080 | 0.1860 | 0.0440 |
| E2 truy vấn rút gọn (1 câu) | 0.2840 | 0.2840 | 0.1960 | 0.1820 | 0.0000 | 0.1840 | 0.0140 |
| E3 arm2 `mean` | 0.4160 | 0.4160 | 0.3500 | 0.2780 | 0.0200 | 0.2780 | 0.0560 |

## 6.2 Các tổ hợp fusion

| tổ hợp | GT gốc | kf w0.4 | mid w0.4 | rnd w0.4 | phán quyết |
|---|---:|---:|---:|---:|---|
| **F0 baseline 3 nhánh** | **0.5240** | 0.4760 | 0.0420 | 0.0920 | mốc tham chiếu |
| F1 + NLLB→so400m | 0.5060 | 0.4620 | 0.0400 | 0.0900 | **LOẠI** |
| F2 + NLLB→CLIP | 0.5060 | 0.4580 | 0.0400 | 0.0880 | **LOẠI** |
| F3 + truy vấn rút gọn | 0.4940 | 0.4440 | 0.0360 | 0.0880 | **LOẠI** |
| F4 arm2 chunking `mean` | 0.5180 | 0.4640 | 0.0440 | 0.0860 | **LOẠI** |
| F5 năm nhánh | 0.4980 | 0.4520 | 0.0380 | 0.0940 | **LOẠI** |
| F6 bỏ arm1 | 0.4440 | 0.3960 | 0.0300 | 0.0660 | **LOẠI** |
| F7 bỏ arm3 | 0.4880 | 0.4260 | 0.0280 | 0.0840 | **LOẠI** |
| F8 bỏ arm2 | 0.4680 | 0.4040 | 0.0360 | 0.0780 | **LOẠI** |

## 6.3 Quét k — đỉnh không dịch chuyển

| k | 1 | 2 | **3** | 5 | 8 | 12 |
|---|---:|---:|---:|---:|---:|---:|
| 3 nhánh, GT gốc | 0.5200 | 0.5220 | **0.5240** | 0.5200 | 0.5100 | 0.5020 |
| 4 nhánh, GT gốc | 0.5060 | — | 0.5060 | 0.5000 | 0.4980 | 0.4900 |

k=3 là đỉnh trên **mọi** biến thể GT, và cấu hình 4 nhánh thua ở mọi k.

## 6.4 Cách đọc

**Cả bốn thí nghiệm T3 của Plan32GB đều bị loại. Kỳ vọng +0,02…+0,05; đo được −0,006 đến −0,030.**

* *Thêm nhánh phía truy vấn không giúp ở đây.* RRF với k=3 đánh trọng số rất nặng vào
  các hạng đầu của từng nhánh, nên một nhánh yếu bơm thẳng hạng-1 của nó vào top fusion.
  NLLB vừa kém hơn arm2 (0.3580 so với 0.4260) **vừa** tương quan với arm2 — cùng lộ trình
  VI→EN→so400m — nên nó góp nhiễu chứ không góp đa dạng. Lập luận của Plan32GB ("NLLB lỗi
  khác kiểu vinai → RRF ăn đúng chỗ này") không được số đo ủng hộ.
* *Rút gọn là lần bác bỏ thứ ba của nhóm giả thuyết "cắt/khôi phục token"*, sau W2
  (chunking CLIP) và R6 (densify). Giữ 29,7% số từ làm mất 0.058 trên nhánh đó.
* *Cả ba nhánh hiện tại đều đang gánh việc.* Bỏ bất kỳ nhánh nào cũng mất nhiều hơn cái
  mà thêm bất kỳ nhánh mới nào đem lại. Bỏ arm1 mất nhiều nhất (−0.0800) dù arm1 đứng một
  mình yếu hơn arm2 — vì nó là nhánh duy nhất ở một không gian embedding khác, đúng thứ
  mà late fusion cần.
* Cấu hình 3 nhánh k=3 là một **cực trị địa phương** trên GT này.

---

# 7. T4 — Diễn tập nộp bài

## 7.1 Chuỗi local có bấm giờ (100 query, gói đầy đủ)

| Chặng | Exit | Thời gian |
|---|---:|---:|
| prequal nội bộ (`--prequal --expect-slots 100 --strict-slots`) | 0 | 2,51 s |
| dry-run pack | 0 | 0,36 s |
| pack thật (100 file, 10.000 dòng) | 0 | 2,66 s |
| validator chính thức (`--format official_zip`) | 0 | 0,36 s |
| **tổng pack → validate** | | **5,89 s** |
| tìm kiếm, 3 nhánh, tiếng Anh gõ sẵn | 0 | 160,8 s |
| **nhận query → ZIP đã validate** | | **≈ 2,8 phút** |

ZIP `8db2da4526f5734b33d09af26b42ddfddc1466208397cebdda26a017b6a33ae3`, 60.986 byte.
Pack lại từ cùng đầu vào cho ra đúng hash đó — **byte-reproducible**, nên hash dùng làm
bằng chứng được.

Cổng coverage trên gói tốt: `manifest=100 zip=100 → PASS`, và cả 100 ánh xạ
`query_id → filename` đều khớp.

## 7.2 🔴 Lỗ coverage, tái hiện ở mức CLI

Bỏ 10 query (q191–q200) rồi chạy đúng chuỗi tiền-upload:

```
packer            : WARNING: 10 manifest query id(s) have no answers …   exit 0
official validator: [validate] OK VALID -- 9000 rows                     exit 0
                    WARN: 10 manifest query id(s) have no file: q191 …
đếm độc lập       : manifest=100 zip=90 → FAIL
```

Bài nộp 90% vượt qua mọi cổng tự động mà CLI đang có. Cộng với `Force_Last` — lượt cuối
mới là lượt được chấm — một lượt chạy rớt query giữa chừng sẽ qua cổng rồi phá cả vòng.

Đã đóng ở **đường UI** (`require_complete`, mặc định bật, chi phối `upload_ready`).
**Chưa** đóng ở đường CLI: vá `validate_submission.py --require-complete` là Plan4GB U4,
làm ở đây sẽ giẫm lên phân công đó.

## 7.3 "Giới hạn 600 s" — phán quyết

Plan32GB §5.1 đính chính `FinalTest.md` §2 / `tongketfinaltest.md` §5.2, hai chỗ coi
`execution_time_limit` 600 s của Codabench là ngân sách của chính đội thi.
**Đính chính đó đúng; nhưng hai chi tiết chống lưng cho nó thì không.**

| Tuyên bố | Phán quyết |
|---|---|
| 600 s là ngân sách của container chấm điểm, không phải của đội | **ĐỨNG VỮNG** — bằng chứng AIC 2025 + suy luận, xem dưới |
| `make_programs_available: false` | **KHÔNG CÓ NGUỒN** — chuỗi này không xuất hiện ở đâu trong repo ngoài chính Plan32GB.md; tài liệu được trích `aic2025_rules_research` không chứa nó |
| "cửa sổ 09h–11h59 GMT+7 = 3 tiếng" | **MÂU THUẪN VỚI CHÍNH NGUỒN CỦA NÓ** — `aic2025_rules_research` §6 ghi lượt 1 là 02:00–06:00 UTC = 09:00–13:00 VN = **4 tiếng**; lượt 2/3 mới là 3 tiếng |

Lập luận chống lưng rút ra được từ chính bảng đã trích: giới hạn theo phase **tăng**
(600 → 1.200 → 1.600 s) trong khi cửa sổ nộp **co lại** (4 h → 3 h → 3 h). Ngân sách cho
phần tìm kiếm của đội không biến thiên như thế; ngân sách chấm điểm theo từng bài nộp,
tăng theo cỡ gói, thì có.

Phân loại: **bằng chứng AIC 2025 + suy luận nội bộ. CHƯA xác nhận cho AIC 2026.**
Hệ quả thực dụng: chuỗi local đo được là ~2,8 phút (gõ sẵn tiếng Anh) hoặc ~20 phút (dịch
sống toàn bộ). Cả hai đều vừa 3 hay 4 tiếng.

## 7.4 Sản phẩm bàn giao

[`AIC_Operator_Runbook.md`](../AIC_Operator_Runbook.md) — quy trình máy kèm số đo, trình tự
cổng kiểm, các chế độ suy giảm và checklist trước upload. Sổ tay người (vai trò, ngân
sách phút, thang sửa truy vấn) vẫn thuộc Plan4GB U8.

## 7.5 WAITING_BTC_PHASE

- nộp một gói rác để xác nhận `q101 → query-101-kis.csv` (hiện vẫn là suy đoán)
- hành vi `Force_Last` trên portal thật
- thời gian upload thật
- xác nhận định dạng/nền tảng 2026 nói chung

Không thực hiện bất kỳ lượt nộp ra ngoài nào; không có uỷ quyền cho việc đó.

---

# 8. T5 — Chuẩn bị buổi thuê GPU

## 8.1 Những gì đã thêm vào `pipelines/embed_aic_keyframes.py`

| Khả năng | Chi tiết |
|---|---|
| `--shard i/N` | chia xoay vòng theo video, không cắt khối liên tiếp: video batch 1 dài từ ~60 đến ~630 keyframe, cắt khối sẽ để một máy thuê ngồi không trong khi máy khác còn chạy |
| `--plan-only` | in kế hoạch (video/frame/RAM staging/ETA) **mà không nạp model** — dùng để định cỡ buổi thuê trước khi trả tiền |
| `--manifest-out` | ghi `embed_manifest_shard<i>of<N>.json` kèm SHA-256 cho từng `.npy`, để kiểm được bản tải về từ máy thuê |
| resume | vốn đã có: bỏ qua `.npy` đã tồn tại, ghi temp rồi replace theo từng video |

Kiểm tra phân mảnh trên map 873 video thật, N=4:

```
per-shard videos : [219, 218, 218, 218]
per-shard frames : [44687, 44717, 43774, 44143]
disjoint         : True
covers everything: True
```

`--plan-only` trên toàn corpus: 177.321 ảnh, ma trận staging ≈ 390 MiB (so400m),
ETA 19,7 phút ở 150 ảnh/s hoặc 7,4 phút ở 400 ảnh/s.

## 8.2 Sửa docstring sai

Module tuyên bố "Memory is bounded to a single video at a time". Chưa bao giờ đúng — ma
trận staging trải trên toàn bộ tập pending (cố ý, để worker pool của DataLoader spawn một
lần thay vì mỗi video một lần). Đã sửa lại thành con số thật.

## 8.3 Smoke 500 ảnh trên máy

Không có ảnh keyframe BTC, nên workflow được smoke trên **569 ảnh JPEG thật** (1.185
frame mẫu generic W1) dựng đúng quy ước thư mục/đặt tên cho hai video đầu của map
keyframe BTC thật. Việc này chứng minh sharding, resume, ghi atomic và manifest; nó
**không** chứng minh chất lượng embedding trên nội dung BTC, và ảnh mẫu là 336×336 trong
khi keyframe BTC lớn hơn.

**Smoke không chạy xong, và chính điều đó là kết quả.** Sau **55 phút** lượt chạy vẫn
chưa xong video đầu tiên (307 frame) — pipeline chỉ in tiến độ khi xong một video, xem
§12.10, mà chính lượt chạy này minh hoạ. Đã dừng ở 5.486 s CPU time và thay bằng một
phép đo chính xác dùng đúng model, dtype và tiền xử lý:

```
probe: 16 ảnh, google/siglip2-so400m-patch14-384, device=cpu
load                     : 2,2 s
preprocess 16 ảnh        : 0,08 s  (196,79 ảnh/s)   <- không phải nút thắt
forward    16 ảnh        : 64,87 s (  0,25 ảnh/s)   <- nút thắt
end-to-end (trừ load)    : 64,95 s -> 0,246 ảnh/s
output (16, 1152) float16, chuẩn ≈ 1.0000
```

| | |
|---|---|
| Throughput CPU đo được | **0,246 ảnh/s** |
| Ngoại suy toàn corpus (177.321 ảnh) | **199,9 giờ** |
| Ở 150 ảnh/s (GPU dè dặt) | 19,7 phút |
| Ở 400 ảnh/s (cỡ RTX 4090) | 7,4 phút |

Tiền xử lý chạy 197 ảnh/s, nên thêm worker cho DataLoader cũng vô ích — forward pass áp
đảo khoảng 800 lần. Plan32GB §6 ước lượng 50–150 giờ cho re-embed trên CPU; số đo là
**199,9 giờ**, tệ hơn cả đầu trên của khoảng đó. Chỉ thị "đừng re-embed trên CPU" là đúng,
mà nếu có gì thì là nói còn nhẹ.

Những phần workflow mà smoke lẽ ra kiểm được thì nay được phủ tất định bằng 15 test trong
`tests/test_aic_embed_sharding.py`: parse shard, phân mảnh rời nhau và phủ hết, cân bằng
xoay vòng trên phân bố độ dài video thực tế, resume bỏ qua file đã ghi, resume kết hợp
sharding, và manifest hashing kể cả ca bị giết giữa chừng. Bản thân forward pass là code
sẵn có không đổi và đã được phép đo trên xác nhận chạy đúng (đúng shape, đúng dtype,
chuẩn đơn vị).

## 8.4 Chọn encoder — NEEDS APPROVAL

Không chốt ở đây, và cố ý không chốt theo tên hay theo cỡ. Ma trận quyết định:

| Encoder | Chiều | Tower text tiếng Việt | Chi phí tích hợp | Cỡ artifact (177k) | Rủi ro |
|---|---:|---|---|---:|---|
| **SigLIP2-so400m** (đang dùng) | 1152 | đa ngữ bản địa, đo được 0.3420 với VI thuần | bằng 0 — corpus, ngưỡng 0,883 và hiệu chỉnh shot theo không gian đều đã có | 817 MB | không; đã biết rõ |
| SigLIP2-giant | 1536 | cùng họ, bản địa | thấp — cùng loader; cần hiệu chỉnh lại `SHOT_COS_BY_EMBED_SPACE` | ~1,1 GB | tốn VRAM hơn, mức lợi chưa đo |
| EVA-CLIP | 1024–1792 | thiên tiếng Anh | trung bình — thêm đường loader mới; sẽ phải dịch như arm1/arm2 | ~0,7–1,3 GB | mất tính độc lập của nhánh VI thuần, đúng thứ đang làm fusion ăn tiền |
| InternVideo2 | video-native | tuỳ | **cao** — mức clip chứ không phải keyframe; toàn bộ mô hình corpus/slot/shot đang giả định một vector cho một keyframe | lớn | đổi kiến trúc, không phải đổi encoder |

Khuyến nghị, chờ duyệt: **dùng buổi thuê đầu tiên để re-embed bằng chính so400m ở mật độ
keyframe dày hơn (R7) thay vì đổi encoder.** T3 vừa cho thấy thêm đa dạng phía truy vấn
không giúp, và §9 cho thấy chỗ thủng R@100 tập trung ở query OCR/event — không cái nào
được sửa bằng một encoder ảnh khác. Đổi sang không gian embedding mới còn làm mất hiệu
lực ngưỡng shot, corpus re-shot, và mọi con số trong báo cáo này.

## 8.5 Checklist buổi GPU

1. Chuẩn bị network volume ≥50 GB; kéo sẵn weights vào đó để reboot không phải tải lại.
2. Chạy `--plan-only` trước; xác nhận số frame và RAM staging.
3. Smoke `--limit-videos 2` trên chính GPU đó; đối chiếu `img/s` với kế hoạch.
4. Chạy full theo `--shard i/N` cho từng worker, tất cả ghi vào cùng một output volume.
5. Kiểm: `n_files` == số video của shard; số dòng từng `.npy` == số keyframe trong map.
6. **Chỉ** tải về tập `.npy` + manifest (~800 MB), không tải ảnh.
7. Kiểm lại từng SHA-256 tại máy nhà theo manifest trước khi build corpus.
8. `build_aic_corpus.py --embed-space … --model-name …` — **bắt buộc** truyền tường minh;
   đường manifest làm rơi hai tham số này (`CURRENT_SYSTEM_ARCHITECTURE.md` §8).
9. `aic_reshot_corpus.py --sweep` để hiệu chỉnh ngưỡng shot cho không gian mới; đừng kế
   thừa 0,883.
10. Chạy lại toàn bộ ma trận GT trước khi tin bất kỳ cải thiện nào.

**Không thuê GPU, không tạo tài nguyên cloud, không tiêu một đồng nào.**

---

# 9. T6 — OCR

**BLOCKED**, vì ba lý do độc lập. Chỉ lý do thứ nhất có trong Plan32GB §7.

| # | Chặn bởi | Bằng chứng |
|---|---|---|
| 1 | **BLOCKED_BY_KEYFRAMES** | `data/keyframes` không tồn tại; cần tải 200–300 GB |
| 2 | **BLOCKED_BY_ENVIRONMENT** | `py -0p` chỉ liệt kê **duy nhất** Python 3.14. Plan32GB §7 bảo "dựng venv Python 3.11 riêng" — máy chưa cài 3.11, nên bước đó còn phải cài trình thông dịch trước. `paddle`/`paddleocr`/`vietocr` đều vắng trong `.venv`; `requirements.txt` pin cả ba |
| 3 | **BLOCKED_BY_ARCHITECTURE** | `grep -rln "ocr" backend/aic/` → **không có kết quả nào**. Không có nơi nào tiêu thụ OCR trên đường retrieval AIC. Kể cả có ảnh và Paddle chạy được, một job OCR 8–15 giờ sẽ thay đổi điểm số đúng bằng 0 cho tới khi có người viết kênh OCR vào `retrieve_candidates` |

Chặn số 3 mới là cái làm đổi kế hoạch: ô checkbox cuối của Plan32GB §7 ("Nối kênh OCR vào
fusion") không phải bước hoàn thiện, nó **chính là tính năng**.

## 9.1 Định cỡ cơ hội OCR trước khi tiêu 8–15 giờ

Phân rã lượt chạy 0.5240 hiện tại theo loại nội dung (nhãn lấy từ `queries_btc.jsonl`;
cả 100 query đều thuộc loại task KIS):

| loại | n | Final | R@1 | R@100 |
|---|---:|---:|---:|---:|
| visual | 39 | 0.6462 | 0,31 | 0,90 |
| counting | 15 | 0.6533 | 0,40 | 0,80 |
| event | 20 | 0.4000 | 0,20 | 0,55 |
| **ocr** | **26** | **0.3615** | **0,12** | **0,50** |

| | |
|---|---|
| Final tổng thể | 0.5240 |
| mức tăng tối đa nếu query OCR đạt hoàn hảo | **+0.1660** |
| mức tăng nếu chỉ *xếp lại hạng* hoàn hảo những gì query OCR đã lấy được | **+0.0360** |

Hai hệ quả:

1. **OCR là đòn bẩy đơn lẻ lớn nhất đã đo được trong dự án** — lớn hơn chunking (+0.020),
   time-gap (+0.028, có điều kiện) và cosine (+0.014, có điều kiện) cộng lại.
2. **UI vận hành không lấy lại được phần đó.** R@100 = 0,50 nghĩa là một nửa query OCR
   không có đáp án đúng trong danh sách. T1 nâng cái mà người có thể chuyển hoá; nó không
   biến ra được một ứng viên không tồn tại. Query event (R@100 = 0,55) cũng vậy.

Điều này bổ nghĩa cho câu ở Plan32GB §9 "mọi việc còn lại chỉ nâng R@100 để người lái có
cái mà lái": đúng, và số đo giờ chỉ ra **ở đâu** — query OCR và event, chứ không phải
visual/counting vốn đã 0,90/0,80.

Không nguỵ tạo dữ liệu OCR nào. Không chạy gì cả.

---

# 10. Kết quả test

```
.venv/Scripts/python.exe -m pytest -q
529 passed, 1 skipped, 1 warning, 2 subtests passed in 70.21s      exit 0
```

Mốc trước phiên này là 474 passed / 1 skipped. **+55 test mới**, không sửa test cũ nào
ngoài việc trỏ lại hai test export sang ràng buộc thư mục gốc manifest mới.

| File test mới | Số test | Phủ cái gì |
|---|---:|---|
| `tests/test_aic_service_api.py` | 27 | số học RRF + phá hoà + nguồn gốc, mỗi tower nạp một lần, bỏ qua/cache/suy giảm bản dịch, kiểm tra arm, frame context + hàng xóm, hợp đồng API, export round-trip, cổng coverage, giữ nguyên thứ tự đã duyệt, allow-list corpus-dir, ràng buộc đường dẫn manifest |
| `tests/test_aic_query_embeddings.py` | 13 | round-trip, ma trận bị sửa, lệch dòng/chiều/schema, thiếu meta, lệch không gian embedding, query id không phủ, file nguồn bị sửa, kiểm tra đầu vào của hàm ghi |
| `tests/test_aic_embed_sharding.py` | 15 | parse/loại shard, phân mảnh rời nhau + phủ hết, cân bằng xoay vòng, resume, resume×shard, manifest hashing kể cả ca bị giết giữa chừng |

Lint/format toàn bộ bề mặt:

```
.venv/Scripts/ruff.exe check backend/ scripts/ tests/ pipelines/     All checks passed!
.venv/Scripts/ruff.exe format --check …                              159 files unchanged
frontend: npx tsc -b                                                  exit 0
frontend: npm run lint                                                sạch
```

`tsc`/eslint bắt được một lỗi thật (gọi `setState` đồng bộ trong effect gây render dây
chuyền); đã sửa bằng cách khoá cache theo key thay vì clear trong effect.

---

# 11. Kết quả hồi quy

| Bề mặt | Cách kiểm | Kết quả |
|---|---|---|
| CLI arm1/arm2/arm3/fusion | SHA-256 so với artifact PR #57 | **4/4 giống từng byte** |
| Điểm fusion | `aic_eval.py --require-full-coverage` | **0.5240**, coverage 100/100 |
| Service vs CLI (arm1) | so từng dòng | **10.000/10.000 trùng khớp, đúng thứ tự** |
| Service vs CLI (fusion) | SHA-256 | **giống từng byte** |
| `/api/search` generic | `backend/app.py` và `backend/api/routes.py` không đổi (`git diff` rỗng) | không đụng đường code nào |
| UI generic ở `/` | render thật trên trình duyệt | không đổi; ô tìm kiếm, filter, panel export đều còn |
| Packer/validator nộp bài | diễn tập đủ + ca âm | exit 0 / exit 0, tái hiện được lỗ hổng |
| Toàn vẹn corpus + object | mặc định `load_corpus` / `ObjectIndex.load` | giữ `verify_hash=True`; không dùng `--skip-*` ở bất kỳ đâu |
| Bộ test cũ | pytest | 474 → 529, không có test nào fail |

---

# 12. Phát hiện từ lượt rà soát

Các phát hiện từ một lượt review sau khi cài đặt xong. Chỉ liệt kê thứ có ảnh hưởng thật.

**12.1 — `frame_context` với tới corpus ngoài phạm vi service (ĐÃ SỬA).**
Nó mặc định về `DEFAULT_CORPUS_DIR` toàn cục trong khi route lại allow-list `corpus_dir`
theo các arm đã cấu hình, nên giá trị mặc định lặng lẽ đi vòng qua allow-list. Nay mặc
định là `default_corpus_dir()`, hàm này chỉ trả về corpus của một arm đã cấu hình. Bị bắt
bởi một test kỳ vọng corpus tổng hợp nhưng nhận về corpus thật 177k dòng.

**12.2 — `manifest_path` là một lệnh đọc file tuỳ ý do client điều khiển (ĐÃ SỬA).**
`POST /api/aic/export` nhận mọi đường dẫn. Nay bị ràng buộc phải là `.jsonl` nằm trong
thư mục gốc repo, kèm hai test âm.

**12.3 — định tuyến kênh lexical làm đổi điểm (ĐÃ SỬA bằng cách khai báo tường minh).**
Xem §4.4. Nếu để ngầm, một mặc định trông rất hợp lý của service sẽ lặng lẽ sinh ra các
nhánh mang hương vị 0.4240 trong khi báo cáo tuyên bố 0.4260.

**12.4 — producer của tôi đổi ký tự xuống dòng (ĐÃ SỬA).** Xem §5.4.

**12.5 — `aic_fuse` ghi file không atomic (ĐÃ SỬA).** Nó mở thẳng file đích, nên crash
giữa chừng để lại một CSV cụt vẫn parse được và vẫn validate được như một bài nộp thiếu —
đúng lỗ coverage, chỉ thêm vài bước. Nay dùng `atomic_write_text`; byte đầu ra không đổi
(chứng minh bằng fusion giống từng byte).

**12.6 — cảnh báo truy vấn dài gọi sai tên tower (ĐÃ SỬA).** Nó in "CLIP truncates at 77
tokens" ngay cả trên lượt chạy so400m, nơi ngưỡng thật là 64 (`tongketfinaltest.md` §6.2).
Nay lấy ngưỡng từ chính encoder đang dùng.

**12.7 — UI vận hành tải thumbnail từ `i.ytimg.com` (CÒN MỞ, P2).**
Đây là một phụ thuộc Internet đi ra ngoài, nằm trong khung duyệt. Nó suy giảm êm — ảnh
đơn giản là không tải được và mọi thành phần khác vẫn chạy, `referrerPolicy` đặt
`no-referrer` — nhưng trên máy thi cách ly mạng thì khung sẽ không có ảnh. Đề xuất thêm
một cờ cấu hình trước đêm thi. Các link YouTube cũng vô dụng khi offline; không có ảnh
keyframe thì **không tồn tại đường duyệt offline nào cả**, và đó là lý do mạnh hơn mọi
con số điểm để phải lấy cho được bộ keyframe.

**12.8 — `save_query_embeddings` ghi `.npy` không atomic (CÒN MỞ, P2).**
`np.save` ghi tại chỗ. Crash giữa chừng để lại ma trận cụt — nhưng meta được ghi sau kèm
hash, nên loader fail-closed trong cả hai trường hợp. Ưu tiên thấp, ghi lại cho đủ.

**12.9 — cache bản dịch phình không giới hạn (CÒN MỞ, P3).** `_translations` không bao giờ
dọn. Ở quy mô đêm thi (vài trăm mục) chuyện này không đáng kể; ghi lại để không ai phát
hiện nó trong một triển khai chạy dài.

**12.10 — không có tiến độ nào cho tới khi xong video đầu tiên (CÒN MỞ, P3).** Trong
`embed_aic_keyframes.py` việc flush là theo từng video, nên một video 307 frame không in
gì suốt cả quãng đó. Trên GPU tính tiền theo giờ, đó là ấn tượng đầu tiên rất giống một
job treo.

---

# 13. Sai lệch tài liệu đã phát hiện

| # | Nguồn | Tuyên bố | Thực tế |
|---|---|---|---|
| D1 | Plan32GB §5.1 | `make_programs_available: false` | Chuỗi này **chỉ tồn tại trong Plan32GB.md**. Không có trong tài liệu luật được trích, không có ở đâu khác trong repo. Không có nguồn. |
| D2 | Plan32GB §5.1, Plan4GB §1.2 | cửa sổ nộp "09h–11h59 = 3 tiếng" | Chính nguồn họ trích ghi lượt 1 là 02:00–06:00 UTC = 09:00–13:00 VN = **4 tiếng**. Lượt 2/3 mới 3 tiếng. |
| D3 | Plan32GB §4 | "Chunking `max` cho arm2 — arm2 chưa quét" | Đã đo rồi: `tongketfinaltest.md` §11.2 có arm2 `off`/`mean`/`max` trên cả sáu biến thể GT, và `max` thua 0/12. Cái thật sự chưa đo là arm2 `mean` **trong fusion**, phiên này đã chạy (F4, bị loại). |
| D4 | Plan32GB §4 | kỳ vọng +0,02…+0,05 từ nhánh phía truy vấn | Đo được −0,006 đến −0,030 qua bốn thí nghiệm. |
| D5 | Plan32GB §2.2 | UI vận hành "ăn ngay ~0,13 điểm" | Không phải mức tăng điểm đã đo. R@100 = 0,710 so với R@1 = 0,250 chỉ là dư địa. |
| D6 | Plan32GB §7 | OCR chặn bởi keyframe + Python/Paddle | Còn chặn bởi việc **không có nơi tiêu thụ OCR** nào trong `backend/aic`. |
| D7 | `tongketfinaltest.md` §5.3 | kênh lexical tiếng Việt của file merged gây ra 0.4240 | Boost ở đây trơ hoàn toàn — boost 0,00 và 0,05 đều cho 0.4240. Chênh 0.0020 là một ô R@k. Xem §5.5. |
| D8 | docstring `embed_aic_keyframes.py` | "Memory is bounded to a single video at a time" | Chưa bao giờ đúng; ma trận staging trải cả tập pending. Đã sửa. |
| D9 | Plan32GB §2.3 | endpoint ở `/aic/*` | Cài đặt ở `/api/aic/*` cho khớp mount hiện có. |
| D10 | Plan32GB §2.2 | R@100 = 67% (từ artifact 0.4880) | Cấu hình hiện tại đo được **0,710**. |
| D11 | Plan32GB §6 | re-embed CPU "50–150 giờ" | Đo được **0,246 ảnh/s** → **199,9 giờ**, tệ hơn đầu trên của khoảng. |
| D12 | `CURRENT_SYSTEM_ARCHITECTURE.md` §22, §27, `CURRENT_SYSTEM_RUNBOOK.md` §23 | corpus so400m và `objects.meta.json` "missing"; 0.5040 không tái lập được từ checkout này | Viết theo trạng thái workspace cũ hơn. Nay tất cả đều có và 0.5240 đã tái lập hai lần trong phiên này. Hai file đó là snapshot local riêng của người dùng nên không sửa. |

---

# 14. Artifact đã sinh

| Artifact | Mục đích | Đường dẫn | SHA-256 / cỡ | Tái tạo được |
|---|---|---|---|---|
| arm1 chạy lại | bằng chứng hồi quy CLI | `runs/t1_regression/arm1.csv` | `d990f342f78f02655d4c6d91eb0bb9decd3b96b6bbf90cc68cf06e16435647f3` | có (~98 s) |
| arm2 chạy lại | như trên | `runs/t1_regression/arm2.csv` | `9e6a687a09e852183851d4eb418d07b5ecf154c77d9845283d478faa9f421d3c` | có (~63 s) |
| arm3 `mean` chạy lại | như trên | `runs/t1_regression/arm3_mean.csv` | `fde95e323f9ec78fa506be4442a8fff22f7bb7f743bfddbbfb75f07a6d9012ff` | có (~123 s) |
| fusion chạy lại | 0.5240 | `runs/t1_regression/fused_k3_mean.csv` | `27e5de7258e0e3eab8147347c9993ae2181269de08ef6f7ec4406ee6e9c7333b` | có |
| fusion qua service | đối chiếu API + latency | `runs/t1_service/service_fused_typed_en.csv` | cùng `27e5de72…` | có (~161 s) |
| bản ghi latency | p50/p95 từng đường | `runs/t1_service/latency_*.json` | thư mục 597 KB | có |
| **query embeddings (VI, mean)** | cho máy 4 GB, arm3 | `data/query_embeddings/so400m_vi_mean/` | `8d81f341d58633d596c520d020bc1b5dc9f7affd9cfc684fe37eef2a0b3c87eb` · 456 KB | có (107 s) |
| **query embeddings (EN, off)** | cho máy 4 GB, arm2 | `data/query_embeddings/so400m_en_off/` | `0a88a531c36215d0e6dd9e19315279e6cd919cde48bae00bdcee01eb608e096c` · 456 KB | có (63 s) |
| fusion từ vector cache | bằng chứng T2 | `runs/t2_verify/fused_from_cache.csv` | `27e5de72…` | có |
| bản dịch sinh lại | xuất xứ | `runs/t2_verify/queries_vi2en_vinai_regen.jsonl` | 100/100 giống bản trong git | có (1.072 s) |
| ma trận T3 | bằng chứng thí nghiệm | `runs/t3/matrix_{arms,fusion,ksweep,lexical}.json` | thư mục 6,2 MB | có |
| ZIP diễn tập | bằng chứng nộp bài | `runs/t4_rehearsal/submission.zip` | `8db2da4526f5734b33d09af26b42ddfddc1466208397cebdda26a017b6a33ae3` · 60.986 B | có, byte-reproducible |
| ZIP gói thiếu | ca âm | `runs/t4_rehearsal/submission90.zip` | 90 file | có |
| export từ UI | bằng chứng UI→ZIP | `runs/ui_export_20260809-132014_q104/` | `1ba6c8ed185a…` | có |

**Manifest để upload** (cho người đẩy lên Drive — phiên này không làm, không có uỷ quyền):
hai thư mục `data/query_embeddings/*`, tổng 912 KB, kèm file `.meta.json` của chúng.
Người nhận phải kiểm `features_sha256` trước khi dùng; loader tự làm việc đó.

---

# 15. Còn lại P0 / P1 / P2

> **Cập nhật 2026-08-10:** danh sách này là ảnh chụp *trước* fix pass Review Round 2.
> Trạng thái sau vòng sửa ở **§18.7**; P0-1 đã đóng, P2-2 đã đóng.

## P0

| # | Hạng mục | Chủ sở hữu |
|---|---|---|
| ~~P0-1~~ | ~~**Đường CLI nộp bài không có cổng coverage cứng.**~~ **CLOSED 2026-08-10** (§18.3 FIX-2): packer trả exit 2, validator chính thức trả exit 1, cả hai fail-closed mặc định. | — |
| P0-2 | **Không tồn tại ground truth Q&A hay TRAKE nào.** Mọi con số trong báo cáo này là KIS-only. Vòng sơ tuyển chấm cả ba loại task. | Plan4GB **U1/U2** |
| P0-3 | **Q-01 (độ rộng `[s,e]`) chưa có câu trả lời.** Các cột cửa sổ hẹp cho thấy cùng một bài nộp ăn 0.4760 hoặc 0.0420. | Plan4GB **U3** (hỏi BTC) |
| P0-4 | **Định dạng nộp 2026 chưa xác nhận.** `q101 → query-101-kis.csv` vẫn là suy đoán. | T4 WAITING_BTC_PHASE |

## P1

| # | Hạng mục |
|---|---|
| P1-1 | **Query OCR: R@100 = 0,50, Final 0.3615, đáng tới +0.1660.** Cần cả keyframe **lẫn** một kênh retrieval OCR chưa tồn tại. Đòn bẩy lớn nhất đã đo trong dự án. |
| P1-2 | **Query event: R@100 = 0,55.** Chỗ thủng lớn thứ hai; đường AIC không có retrieval theo thời gian/sự kiện. |
| P1-3 | Thiếu ảnh keyframe BTC — chặn OCR, re-embed, và mọi hình thức duyệt bằng mắt khi offline. |
| P1-4 | Máy chưa có Python 3.11; mọi việc dính Paddle phải cài trình thông dịch trước. |
| P1-5 | Chọn encoder cho buổi thuê GPU — **NEEDS APPROVAL** (§8.4); khuyến nghị là **không** đổi. |

## P2

| # | Hạng mục |
|---|---|
| P2-1 | UI tải thumbnail từ `i.ytimg.com` — phụ thuộc Internet; thêm cờ cấu hình (§12.7). |
| ~~P2-2~~ | ~~`save_query_embeddings` ghi `.npy` không atomic (§12.8).~~ **CLOSED 2026-08-10** (§18.3 FIX-13). |
| P2-3 | Cache bản dịch không bao giờ dọn (§12.9). |
| P2-4 | Không có tiến độ theo batch trước khi xong video đầu tiên trong pipeline embed (§12.10). |
| P2-5 | `runs/` vẫn chưa nằm trong `.gitignore` — mọi artifact ở trên đều hiện untracked. |
| P2-6 | `data/tmp_*` (7,81 GB, 10 bản sao y hệt cùng một `features.npy`) vẫn chưa dọn; C: chỉ còn 11,5 GB. |

---

# 16. Lệnh tái lập chính xác

```powershell
Set-Location "C:\Users\Admin\Code\AI Challenge"
$env:HF_HOME="D:\hf-cache"; $env:HF_HUB_OFFLINE="1"; $env:TRANSFORMERS_OFFLINE="1"
$env:AIC_OFFLINE="1"; $env:PYTHONUTF8="1"
$py = ".venv\Scripts\python.exe"
```

**T1.2 — hồi quy CLI (giống từng byte với PR #57)**
```powershell
& $py scripts/aic_search.py --queries-file data/eval/queries_btc_vi2en_vinai.jsonl --encoder clip --use-objects -o runs/t1_regression/arm1.csv
& $py scripts/aic_search.py --queries-file data/eval/queries_btc_vi2en_vinai.jsonl --corpus-dir data/aic_corpus_so400m_reshot --encoder auto -o runs/t1_regression/arm2.csv
& $py scripts/aic_search.py --queries-file data/eval/queries_btc_vi.jsonl --corpus-dir data/aic_corpus_so400m_reshot --encoder auto --query-chunking mean -o runs/t1_regression/arm3_mean.csv
& $py scripts/aic_fuse.py runs/t1_regression/arm1.csv runs/t1_regression/arm2.csv runs/t1_regression/arm3_mean.csv -o runs/t1_regression/fused_k3_mean.csv --k 3
& $py scripts/aic_eval.py runs/t1_regression/fused_k3_mean.csv --gt data/eval/aic_ground_truth_btc.jsonl --require-full-coverage   # 0.5240
```

**T1 — bộ đôi API + UI**
```powershell
& $py -m uvicorn backend.aic_app:app --host 127.0.0.1 --port 8010     # ~90 s để nóng máy
cd frontend; npm run dev; cd ..                                        # http://localhost:5173/aic
& $py scripts/aic_service_bench.py --tag fused_typed_en --out-dir runs/t1_service
& $py scripts/aic_service_bench.py --arms arm1 --tag arm1_only --out-dir runs/t1_service
& $py scripts/aic_service_bench.py --english "" --allow-nmt --limit 6 --tag nmt_live --out-dir runs/t1_service
```

**T2 — producer + kiểm chứng**
```powershell
& $py scripts/aic_precompute_queries.py --emit embeddings --queries-file data/eval/queries_btc_vi.jsonl `
    --corpus-dir data/aic_corpus_so400m_reshot --text-field query_vi --query-chunking mean `
    --out-dir data/query_embeddings/so400m_vi_mean
& $py scripts/aic_verify_precompute.py --artifact data/query_embeddings/so400m_vi_mean `
    --corpus-dir data/aic_corpus_so400m_reshot --queries-file data/eval/queries_btc_vi.jsonl `
    --lexical-field query_vi -o runs/t2_verify/arm3_from_cache.csv
& $py scripts/aic_precompute_queries.py --emit translations --queries-file data/eval/queries_btc_kis.jsonl -o runs/t2_verify/queries_vi2en_vinai_regen.jsonl
```

**T3 — thí nghiệm**
```powershell
& $py scripts/aic_shorten_queries.py data/eval/queries_btc_vi.jsonl -o runs/t3/queries_btc_vi_short1.jsonl --field query_vi --sentences 1
& $py scripts/aic_search.py --queries-file data/eval/queries_btc_vi2en_nllb.jsonl --corpus-dir data/aic_corpus_so400m_reshot --encoder auto -o runs/t3/nllb_so400m.csv
& $py scripts/aic_eval_matrix.py --out runs/t3/matrix_fusion.json "F0 baseline 3-arm=runs/t3/F0_base.csv" "F1 +nllb-so400m=runs/t3/F1_plus_nllbSO.csv"
```

**T4 — diễn tập**
```powershell
& $py scripts/validate_submission.py runs/t1_service/service_fused_typed_en.csv --format aic_ranked_csv --query-manifest data/eval/query_manifest_btc.jsonl --corpus-dir data/aic_corpus --prequal --expect-slots 100 --strict-slots
& $py scripts/aic_pack_submission.py runs/t1_service/service_fused_typed_en.csv --manifest data/eval/query_manifest_btc.jsonl --out-dir runs/t4_rehearsal/pack --zip runs/t4_rehearsal/submission.zip
& $py scripts/validate_submission.py runs/t4_rehearsal/submission.zip --format official_zip --query-manifest data/eval/query_manifest_btc.jsonl
$expected = (Get-Content data/eval/query_manifest_btc.jsonl | Where-Object { $_.Trim() }).Count
$entries  = @(& tar -tf runs/t4_rehearsal/submission.zip | Where-Object { $_ -match '^submission/query-.+\.csv$' })
if ($entries.Count -ne $expected) { throw "STOP: coverage $($entries.Count)/$expected" }
```

**T5 — lập kế hoạch / smoke**
```powershell
& $py pipelines/embed_aic_keyframes.py --plan-only
& $py pipelines/embed_aic_keyframes.py --shard 0/4 --plan-only
```

**Test**
```powershell
& $py -m pytest -q                                                  # 529 passed, 1 skipped
& .venv\Scripts\ruff.exe check backend/ scripts/ tests/ pipelines/
& .venv\Scripts\ruff.exe format --check backend/ scripts/ tests/ pipelines/
cd frontend; npx tsc -b; npm run lint; cd ..
```

---

# 17. Kết luận cuối

**COMPLETE_WITH_EXTERNAL_PENDING**

Mọi thứ Plan32GB giao cho máy này mà có thể thực thi được khi không có GPU, không có ảnh
keyframe BTC, không có trình thông dịch Python 3.11 và không có phase nộp bài đang mở —
đều đã được cài đặt, đo đạc và kiểm chứng.

Cái đã chứng minh được: engine thi đấu nay lái được bằng tay qua API và một UI ưu tiên
bàn phím, đối chiếu giống từng byte với CLI ở mọi tầng; **vector cache đủ để tái lập
0.5240 mà không cần nạp tower so400m — đã chứng minh trên chính máy này**, từ hai
artifact 456 KB cộng tower CLIP nhỏ; chuỗi nộp bài chạy dưới sáu giây và cho ra ZIP
byte-reproducible; và bốn thí nghiệm fusion phía truy vấn mà kế hoạch kỳ vọng
+0,02…+0,05 đều thua.

⚠️ Câu trên **không** nói một máy 4 GB đã tái lập 0.5240. Chưa máy 4 GB nào chạy: đường
tiêu thụ (`aic_search.py --query-embedding-file`) cố ý chưa cài — đó là Plan4GB U6 — nên
nghiệm thu cross-machine vẫn là `WAITING_EXTERNAL` (§1 dòng T2, §5.6). Cái đã đo là
**điều kiện đủ về dữ liệu**: các artifact chứa đúng những vector mà fusion cần. Suy ra
năng lực của một máy 4 GB thật là **suy luận**, không phải phép đo — cũng là cách hiểu
đúng cho câu ở §5.3 (dòng 277–278).

Cái **không** chứng minh được, và không tuyên bố: bất kỳ điểm số nào cao hơn 0.5240; bất
kỳ mức lợi nào từ người trong vòng lặp; bất cứ điều gì về Q&A hay TRAKE; và bất kỳ tính
chất nào của luật AIC 2026.

Thứ hữu ích nhất phiên này tạo ra có lẽ không phải cái UI, mà là bảng phân rã ở §9:
**chỗ thủng R@100 tập trung ở 26 query OCR và 20 query event**, và không lượng kỹ năng
người lái hay fusion phía truy vấn nào với tới được. Nỗ lực tiếp theo nên đổ vào đó.

---

# 18. Post-Review Fixes — Review Round 2

## 18.1 Bối cảnh

Bản cài đặt Plan32GB (T1–T6, §1–§17 ở trên) đã qua một vòng review độc lập của Codex
(`Plan32GB_Review_Report.md`, 14 finding), rồi qua một vòng **kiểm chứng độc lập** để
phân xử từng finding bằng runtime evidence
(`Plan32GB_Codex_Findings_Verification.md`). Chỉ những finding đã được xác nhận mới đi
vào fix pass này; danh sách và acceptance criteria nằm ở
`Plan32GB_Verified_Fix_Queue.md`.

Chi tiết root cause và evidence **không lặp lại ở đây** — hai file trên là nguồn.

## 18.2 Trạng thái trước fix

Verdict kiểm chứng: **`CODEX_REVIEW_MOSTLY_VALID`** — 14/14 finding trỏ đúng chỗ có lỗi,
5 `CONFIRMED`, 5 `CONFIRMED_WITH_CORRECTION`, 4 `PARTIALLY_CONFIRMED`, 0 false positive ở
mức finding (8 sub-claim bị bác), cộng 2 finding mới (`NEW-01`, `NEW-02`).

Cần sửa: **3 hạng mục P0 (gộp 2 batch) · 5 P1 · 5 P2 · 2 P3.**

## 18.3 Fix batches

| Batch/Finding | Sev | Trạng thái | Kết quả chính |
|---|:--:|---|---|
| `R01` | **P0** | **FIXED** | `/search` cấp `snapshot_id` gắn `(query_id, type)`; state duyệt thuộc về đúng query ở cả 3 tầng; `/export` trả 422 khi lệch và **không ghi gì** |
| `R04` + `NEW-01` + `NEW-02` | **P0** | **FIXED** | Ánh xạ query↔file chính xác qua số query; thiếu query → error; Q&A rỗng → error; packer exit 2 |
| `R02` (FIX-3) | P1 | **FIXED** | Store "pack" trong UI + nút **Assemble all** → một lời gọi `/export` cho toàn bộ query đã duyệt. Backend **không đổi** (đã hỗ trợ batch từ trước) |
| `R07` (FIX-4) | P1 | **FIXED** | Một regex chuẩn tắc duy nhất cho `query_id`; `official_filename` raise thay vì fallback; containment check; `OFFICIAL_NAME_RE` siết còn `\d{1,4}` |
| `R03` (FIX-5) | P1 | **FIXED** | TRAKE nối vào `/search` + `/export` + UI; cardinality kiểm theo `n_events`. Logic TRAKE **không viết lại** |
| `R08` (FIX-6) | P1 | **FIXED** | Resume kiểm header `.npy` (shape/dtype/dim) thay vì `exists()`; manifest phủ cả shard, và vẫn ghi khi không còn gì để làm |
| `R09` (FIX-7) | P1 | **FIXED** | `AIC_Operator_Runbook.md` viết lại §0/§3/§4/§5/§6/§8/§9 theo code sau fix; §8 **bổ sung** 7 chế độ suy giảm, không viết lại 5 chế độ cũ |
| `R05` (FIX-8) | P2 | **FIXED** | `bundle_sha256` phủ toàn bộ metadata; `dtype` được đọc lại; id trùng/rỗng bị chặn. Hai pack thật nâng schema tại chỗ, ma trận không đụng |
| `R06` (FIX-9) | P2 | **FIXED** | §17 và §5.3 phân biệt rõ "đủ dữ liệu, đã đo trên máy này" với "máy 4 GB đã tái lập" (vẫn `WAITING_EXTERNAL`) |
| `R10` (FIX-10) | P2 | **FIXED** | Mỗi lần xuất một thư mục riêng (`exist_ok=False` + hậu tố duy nhất khi trùng) |
| `R11` (FIX-11) | P2 | **FIXED** | Bound cho `query_vi/en`, `query_id`, `k∈[1,60]`, `arms` (dedupe + cap), số answer/query, số query/pack. **Không** normalize thông báo lỗi (sub-claim đã bị bác) |
| `R12` (FIX-12) | P2 | **PARTIAL** | Runbook §8 có mục "mất mạng" + cách stage keyframe local. Bản thân **dữ liệu keyframe vẫn thiếu** — external, xem §18.8 |
| `R13` (FIX-13) | P3 | **FIXED** | Publish qua staging + `os.replace`; meta cụt giờ ném `QueryEmbeddingError` đúng contract |
| `R14` (FIX-14) | P3 | **FIXED** | `mkdir` chuyển xuống sau nhánh `--plan-only`; `ensure_utf8_console()` + bỏ ký tự non-ASCII trong output |

## 18.4 Các thay đổi hệ thống quan trọng

* **Danh tính của một lần duyệt.** Mỗi kết quả search mang một `snapshot_id` =
  `<identity>-<context>`; nửa identity băm `(query_id, query_type)` nên server tự kiểm
  lại được mà không cần state. Danh sách đã duyệt lưu kèm chủ sở hữu, nên đổi ô query id
  không còn đổi chủ dữ liệu; `localStorage` khoá theo chủ sở hữu, không theo ô đang gõ.
  Thêm guard cho response đến muộn (search cũ không ghi đè search mới).
* **Một hợp đồng nộp bài duy nhất.** `upload_ready = validator chính thức ∧ validator
  ranked nội bộ ∧ cổng coverage`. Không còn khả năng validator nội bộ FAIL mà API vẫn
  báo sẵn sàng. Cùng ba luật đó áp cho CLI: packer và validator đều fail-closed, và
  `--allow-partial` là cách duy nhất để pack tập con (không dùng cho bài thật).
* **Ánh xạ query ↔ file là hàm chính xác.** `query_id → query-<N>-<type>.csv` qua một
  regex chuẩn tắc; chiều ngược lại dùng đúng ánh xạ đó. `q1`/`q11`/`q91`/`q109` độc lập.
  File không thuộc manifest được báo riêng, không đem so type với entry ngẫu nhiên.
* **Q&A.** Đáp án rỗng bị chặn ở 4 tầng: Pydantic (`/export`), `_validate_official`
  (đường CLI), `validate_official_submission` (gói đến từ bất kỳ đâu),
  `validate_aic_ranked_csv` (đã có sẵn).
* **TRAKE.** Loại task thứ ba giờ đi hết đường UI → API → ZIP; `AicResultItem` mang
  `frame_ids`, và route không còn ép `int` mù.
* **Artifact.** Query-embedding lên schema v2 (`bundle_sha256`), publish atomic; embed
  pipeline resume theo nội dung file chứ không theo sự tồn tại của file.

## 18.5 Verification sau fix

### Targeted tests (chạy sau từng batch)

```powershell
.venv\Scripts\python.exe -m pytest tests/test_aic_service_api.py -q          # 48 passed
.venv\Scripts\python.exe -m pytest tests/test_aic_official_submission.py -q  # 38 passed, 10 subtests
.venv\Scripts\python.exe -m pytest tests/test_aic_pack_submission.py -q      # 8 passed  (file mới)
.venv\Scripts\python.exe -m pytest tests/test_aic_embed_sharding.py -q       # 23 passed
.venv\Scripts\python.exe -m pytest tests/test_aic_query_embeddings.py -q     # 20 passed
cd frontend; npx tsc -b; npx eslint .; node --test "src/**/*.test.ts"        # 0, 0, 19 passed
```

Frontend giờ có test chạy được **không thêm dependency nào**: Node tự strip type
(`npm --prefix frontend run test`), kèm project `tsconfig.test.json` để `tsc -b` vẫn phủ.

### Runtime verification (bằng chứng thật, không phải mô tả)

```
gói 100/100  : [validate] OK VALID -- 10000 rows                                  exit 0
repack       : sha256 8db2da4526f5734b33d09af26b42ddfddc1466208397cebdda26a017b6a33ae3
               == hash diễn tập cũ · 60.986 byte   -> ZIP vẫn byte-reproducible
gói 90/100   : [validate] INVALID -- 1 errors  [coverage] 10 manifest query id(s) …  exit 1
               missing_queries: q191…q200 (đủ 10 tên)
packer 90/100: ERROR: refusing to pack an incomplete submission …                 exit 2 (không ghi gì)
Q&A rỗng     : ERROR: refusing to pack: q11: Q&A answer is empty …                exit 2
--plan-only  : không tạo thư mục nào; chạy được với -X utf8=0                     exit 0
artifact v1  : REJECTED (schema_version=1) -> nâng tại chỗ -> 100 x 1152 load OK
aic_verify_precompute --skip-online: cả hai pack thật                             exit 0
```

### E2E

`search → review/reorder → chuyển query → review query khác → quay lại → export →
pack → validate → inspect ZIP`: **PASS**

```
q104 engine   : [1000, 1075, 1150, 1225, 1300]
q104 reviewed : [1150, 1000, 1075, 1225, 1300]
xuất list q104 dưới danh tính q105 -> HTTP 422 · thư mục exports: KHÔNG được tạo
q105 snapshot khác q104: True
quay lại q104: thứ tự đã duyệt còn nguyên
assemble 2 query -> files=2 rows=10 official=True ranked=True coverage=True UPLOAD_READY=True
ZIP: ['submission/query-104-kis.csv', 'submission/query-105-kis.csv']
thứ tự xuất == thứ tự UI cho từng query: True
sha256 trả về == sha256 đọc lại từ đĩa: True
```

Phạm vi: chặng search chạy trên corpus tổng hợp 60 dòng với tower stub (như
`tests/test_aic_service_api.py`); chặng pack/validate/hash chạy trên **artifact 100 query
thật** của buổi diễn tập T4. Không nạp tower thật trong E2E này — fix pass không đụng
retrieval/ranking, nên không chạy lại benchmark ML (§18.6).

### Full regression

```powershell
.venv\Scripts\python.exe -m pytest -q
```

```
Python 3.14.2 (.venv, không dùng system Python)
587 passed, 1 skipped, 1 warning, 12 subtests passed in 149.52s
exit 0
```

Mốc trước fix pass: 529 passed / 1 skipped / 2 subtests. **+58 test** (regression test cho
từng finding đã sửa). Thời lượng dao động 70–203 s giữa các lần chạy trên máy này tuỳ tải
CPU; số ở trên là lần chạy cuối. Gate lint: `ruff check` exit 0, `ruff format --check`
162 files already formatted, `compileall` exit 0.

## 18.6 Regression status

| Vùng | Trạng thái | Căn cứ |
|---|---|---|
| Đường AIC hiện tại (3 nhánh, RRF k=3) | không đổi | không sửa `retrieval.py`/`fusion.py`/`densify.py`/`run_query`; test fusion + service pass |
| Generic `/search` (W1–W4) | không đổi | không file nào của stack generic bị sửa |
| UI/operator workflow | mở rộng, không phá | `tsc -b` + `eslint` sạch; thao tác phím cũ giữ nguyên, thêm `a` |
| KIS | không đổi | gói 100 query repack ra **đúng hash cũ** |
| Q&A | siết chặt | đáp án rỗng giờ bị từ chối (trước: lọt) |
| TRAKE | mở rộng | 19 test TRAKE cũ giữ nguyên hành vi CLI; thêm đường API/UI |
| Submission/packaging | siết chặt | deterministic ZIP giữ nguyên; coverage/type/Q&A fail-closed |
| Integrity (corpus/objects/artifact) | siết chặt | corpus/objects không đụng; query-embedding lên v2; embed resume kiểm nội dung |
| Fallback/degraded đã verify đúng | không đụng | banner DEGRADED, `FrameReviewPanel`, `load_errors`, §8 runbook cũ — giữ nguyên |

Benchmark ML **không chạy lại**: fix pass không thay đổi retrieval/ranking. Bằng chứng
gián tiếp mạnh nhất là ZIP 100 query pack lại ra đúng hash `8db2da45…` từ cùng đầu vào.

## 18.7 Findings Remaining

| Severity | Before Fix | Remaining |
|---|---:|---:|
| P0 | 3 (2 batch) | **0** |
| P1 | 5 | 0 |
| P2 | 5 | 1 phần (`R12`: dữ liệu keyframe — external) |
| P3 | 2 | 0 |

**No verified P0 remaining after Review Round 2 fix pass.**

> ⚠️ **Câu trên đúng với những finding của vòng 2, và SAI như một phát biểu về hệ
> thống.** Vòng review thứ ba (2026-08-10) tìm thêm **một P0 vẫn còn sống**: xoá ô
> manifest trên UI làm cổng coverage rỗng nghĩa và bỏ luôn validator nội bộ, nên một gói
> 1/100 query — kể cả gói chỉ chứa dòng `,-1` — vẫn trả `upload_ready: true`. Đã tái hiện
> và đã sửa; xem **§19**. Bảng này giữ nguyên vì nó ghi lại trạng thái tại thời điểm vòng
> 2, không phải trạng thái hiện tại.

`R12` chỉ còn phần **dữ liệu**: chưa có ảnh keyframe local nên mất mạng vẫn mất khả năng
duyệt bằng mắt. Phần code/tài liệu của nó đã xong (runbook §8 có chế độ suy giảm và cách
stage ảnh). Đây là cùng họ `BLOCKED_BY_KEYFRAMES` với T6.

## 18.8 External / Pending

| Hạng mục | Chặn gì | Cần gì |
|---|---|---|
| Không có máy 4 GB | Đóng T2 cross-machine (§5.6) | Máy 4 GB thật, sau Plan4GB U6 |
| Nguồn chính thức AIC 2026 chưa có | Xác nhận `query-<N>-<type>.csv`, layout ZIP, ánh xạ số query | Tài liệu 2026 hoặc phase nộp thử. **Không** nâng luật 2025 thành 2026 |
| Không có GPU / ảnh keyframe BTC | T5 (throughput, crash/restart), T6, và phần dữ liệu của `R12` | Một phiên GPU có ảnh keyframe |
| Portal BTC chưa mở | Mọi rehearsal upload thật | Phase mở **và** uỷ quyền rõ ràng |
| Diễn tập runbook bởi người khác | Nghiệm thu FIX-7 ("người không viết code đi hết KIS+Q&A+TRAKE") | Một người + một buổi; lưu transcript |
| Ground truth Q&A/TRAKE | Mọi số đo cho hai loại task này | Plan4GB U1/U2 (P0-2, không đổi) |

## 18.9 Plan32GB Verdict sau vòng 2 — **đã bị thay thế bởi §19.9**

> ⚠️ Verdict dưới đây được ghi sau vòng 2 và **không còn là verdict hiện hành**. Nó dựa
> trên câu "không còn P0/P1", mà vòng 3 đã bác bằng bằng chứng runtime. Giữ lại nguyên
> văn để thấy kết luận đã sai ở đâu; verdict hiện hành ở **§19.9**.

**`COMPLETE_WITH_RESIDUAL_RISKS`**

Mọi finding đã kiểm chứng đều đã sửa và verify bằng runtime evidence; không còn P0/P1.
Rủi ro còn lại **không phải lỗi code**: định dạng nộp bài 2026 chưa được BTC xác nhận,
chưa có ảnh keyframe (duyệt offline + OCR + T6), chưa có ground truth Q&A/TRAKE, chưa có
máy 4 GB để đóng T2, và runbook sau khi viết lại vẫn cần một buổi diễn tập bởi người
khác. Không upload thật trước khi có đủ uỷ quyền và một lượt diễn tập trên portal.

---

# 19. Post-Review Fixes — Review Round 3

## 19.1 Bối cảnh

Sau khi PR #58 được mở, một vòng review độc lập thứ ba chạy trên nhánh
`Cuong/vi-query-reembed-netcafe` và kết luận **chưa nên nghiệm thu**: còn 1 P0, nhiều P1,
và một số DoD của Plan32GB chưa hoàn thành. Điểm quan trọng nhất của vòng này không phải
số lượng finding mà là **nó bác một câu kết luận của chính báo cáo này** (§18.7:
"No verified P0 remaining").

Nguyên tắc xử lý giống hai vòng trước và giống convention của dự án: **không tin mô tả**.
Từng claim được dựng lại thành script chạy thật trước khi sửa một dòng nào. Kết quả: **mọi
claim tôi kiểm đều tái hiện được**. Không có false positive nào bị bác ở vòng này.

## 19.2 Trạng thái trước fix — bằng chứng tái hiện

Chạy trên code tại `3c51f02`, `.venv` Python 3.14.2:

```
CLAIM P0: xoá manifest_path -> coverage gate + ranked validator biến mất
HTTP 200
{ "upload_ready": true, "validator_valid": true, "ranked_valid": true,
  "coverage_ok": true, "manifest_queries": 0, "missing_queries": [], "files": 1 }
  'submission/query-1-kis.csv' -> b',-1\r\n'          <- video rỗng, frame âm
ranked_csv: q1,1,,-1,

CLAIM: validate_official_submission nhận video rỗng / frame âm
valid=True errors=[]

CLAIM: ZIP có hai member trùng tên vẫn hợp lệ
members on disk: ['submission/query-101-kis.csv', 'submission/query-101-kis.csv']
valid=True files=1 errors=[]

CLAIM: save_query_embeddings(extra=...) ghi đè được query_ids
loader accepted the artifact. query_ids = ['q3', 'q2', 'q1']
row for 'q1' = [0. 0. 1. 0.]   (đúng ra phải là [1. 0. 0. 0.])

CLAIM: --skip-hash-check không thể tắt
no flag           -> True
--skip-hash-check -> True

CLAIM: translate zip() cắt âm thầm
rows=5 english=3 written=3
```

Ba claim còn lại hiển nhiên từ code, không cần script: `answerText` là state toàn app
(không gắn `queryId`), kết quả NMT được ghi vào chính ô English của người dùng, và
`putReviewed`/effect persist bỏ qua giá trị trả về của `writeAll`/`writeSavedRanking`.

## 19.3 Fix batches

| Batch | Sev | Trạng thái | Kết quả chính |
|---|:--:|---|---|
| `R3-01` coverage bypass | **P0** | **FIXED** | `require_complete` **bắt buộc** phải có manifest (422, không tạo thư mục); `validate_aic_ranked_csv` chạy **vô điều kiện**; `coverage_ok` = "đã chứng minh đủ", không còn là "không ai phản đối"; `video_id`/`frame_id` chặn ở Pydantic; official validator từ chối video rỗng và frame âm |
| `R3-02` ảnh keyframe | P1 | **FIXED** | `GET /api/aic/keyframe/{video_id}/{n}` phục vụ JPEG (allow-list id + containment + 404); `keyframe_url` trong kết quả search và frame context; `SlotRow` render thumbnail, `FrameReviewPanel` render ảnh chính + filmstrip hàng xóm; `keyframe_available` giờ kiểm **từng file**, không phải thư mục video |
| `R3-03` rò state giữa query | P1 | **FIXED** | Đáp án Q&A khoá theo `queryId`; export lấy đáp án **của chủ sở hữu list**; English tự dịch mang theo `autoEnFor`, đổi VI thì bị bỏ thay vì gửi kèm; banner cảnh báo; logic gate tách ra `exportGate.ts` để test được |
| `R3-04` toàn vẹn artifact | P1 | **FIXED** | `extra` không được đụng key thuộc schema; `upgrade_v1_meta` **tái dựng** ánh xạ id từ file nguồn trước khi đóng dấu, có `--allow-unverified-mapping` ghi rõ vào metadata |
| `R3-05` resume theo model | P1 | **FIXED** | `embed_run.json` ghi model; resume khác model → từ chối; kiểm dim thực tế sau khi nạp model; `--adopt-existing` cho thư mục cũ |
| `R3-06` các cổng fail-open | P1/P2 | **FIXED** | ZIP trùng tên member → error; `--skip-hash-check` hết bị kẹt `True`; `aic_translate_queries` từ chối ghi file thiếu dòng; `aic_eval_matrix` exit 2 khi thiếu cột narrow-window |
| `R3-07` persistence giả | P2 | **FIXED** | `putReviewed`/`removeReviewed` trả `{queries, persisted}`; hook trả `persistFailed`; UI có banner **NOT SAVED TO THIS BROWSER** |
| `R3-08` chặn event loop | P2 | **FIXED** | `/search`, `/export`, `/warmup`, `/frame` chuyển sang `def` (threadpool); `/health`, `/status` giữ trên loop; `get_service()` thêm lock |

## 19.4 Các thay đổi hệ thống quan trọng

* **`coverage_ok` đổi nghĩa.** Trước: `not (require_complete and missing)` — đúng một cách
  vô nghĩa khi không có manifest. Sau: `bool(manifest_specs) and not missing`. Hệ quả cố
  ý: **một gói không đo được coverage thì không bao giờ `upload_ready`**, kể cả khi người
  vận hành tự tắt `require_complete`. `require_complete=false` là lối debug, không phải
  đường nộp bài.

  > ⚠️ **Câu trên là overclaim — xem §20.** Nó đúng cho gói *không đo được* coverage,
  > nhưng tôi đã viết nó như thể `require_complete=false` tự nó chặn `upload_ready`. Không
  > phải: `coverage_ok` không hề đọc `require_complete` nữa. Một gói 1 query đo với một
  > manifest debug 1 query thì coverage **đo được và đạt**, nên `upload_ready = true` —
  > với `require_complete` bật hay tắt đều thế (vòng 4, case B và D). Điều kiện đúng là
  > gói phải được đo bằng **đúng manifest chính thức**, và đó là thứ §20 thêm vào.
* **Validator nội bộ hết là mặc định.** `ranked = {"valid": True}` từng đứng làm giá trị
  mặc định khi không có manifest — tức là validator chặt hơn bị bỏ qua đúng trong cấu hình
  đã mất cổng coverage. Giờ nó chạy mọi lần; các kiểm tra không cần manifest (video rỗng,
  frame âm, rank liên tục, trần 100 dòng) là thứ bắt được dòng hỏng.
* **Màn duyệt có ảnh.** Plan32GB §2.2 nói người vận hành "duyệt 100 ô ảnh"; trước vòng này
  API chỉ trả **tên** file ảnh và UI duyệt bằng metadata + link YouTube. Ảnh BTC vẫn chưa
  có trên máy (external, §19.8) nên toàn bộ đường ảnh suy giảm trung thực: không có file →
  không có URL → UI vẽ placeholder ghi rõ đường dẫn cần tìm trong bản tải.
* **Ranh giới người/máy trong ô English.** Ô English vừa là nơi người gõ vừa là nơi NMT
  ghi kết quả, nên server không phân biệt được. `autoEnFor` giữ đúng câu tiếng Việt đã sinh
  ra bản dịch đó; sửa VI thì bản dịch cũ bị bỏ, không gửi kèm và không được cache như
  "người khẳng định".
* **Hai lớp bảo vệ cho resume embed.** Tên model (stamp) bắt được hai model cùng chiều;
  dim thực tế bắt được thư mục cũ chưa có stamp. Trước đó resume chỉ nhìn shape/dtype/dim,
  nên chạy mặc định `base/768` rồi chạy lại `so400m` sẽ **bỏ qua toàn bộ** file cũ và ghi
  manifest mang tên so400m lên vector base.

## 19.5 Verification sau fix

### Targeted tests

```
tests/test_aic_service_api.py         57 passed
tests/test_aic_official_submission.py 36 passed, 10 subtests
tests/test_aic_pack_submission.py      8 passed
tests/test_aic_embed_sharding.py      30 passed
tests/test_aic_query_embeddings.py    32 passed
frontend: tsc -b 0 · eslint 0 · 33 test (Node test runner, không thêm dependency)
```

### Test có tự chứng minh là bắt được lỗi không

Tạm hoàn nguyên `/search` về `async def` rồi chạy lại đúng hai test của `R3-08`:

```
AssertionError: aic_search would block the event loop
AssertionError: /status waited 1.03s behind a 1s search
```

### Runtime verification (E2E qua API, chạy thật)

```
1. gói đủ 3 loại task -> official=True ranked=True coverage=True UPLOAD_READY=True
   files=3 rows=5 · sha256 trả về == sha256 đọc lại từ đĩa: True
   ZIP: ['submission/query-101-kis.csv','submission/query-140-qa.csv','submission/query-160-trake.csv']
   q140: 'L21_V002,25,hai người\r\n'      q160: 'L26_V361,100,200,300\r\n'
2. thiếu 1 query      -> upload_ready=False missing=['q160'] + official error nêu tên
3. xoá ô manifest     -> HTTP 422 "require_complete=true needs a manifest_path"
                         số thư mục export bị tạo bởi lần từ chối này: 0
4. require_complete=false, không manifest -> official=True ranked=True
                         coverage=False upload_ready=False
5. đáp án Q&A rỗng    -> HTTP 422
6. list q101 xuất dưới danh tính q105 -> HTTP 422 (snapshot không khớp)
7. video rỗng / frame âm -> HTTP 422, 2 field error
8. /keyframe: có ảnh -> 200 image/jpeg · thiếu ảnh -> 404 · path traversal -> 404
```

### Hồi quy định dạng nộp bài

```
repack 100 query: sha256 8db2da4526f5734b33d09af26b42ddfddc1466208397cebdda26a017b6a33ae3
                  60.986 byte  ==  hash diễn tập T4 cũ                        exit 0
```

Hash không đổi ⇒ các cổng mới **chỉ từ chối cái vốn đã sai**, không đụng vào định dạng
hay thứ hạng.

### Artifact thật

```
so400m_en_off : 100 ids x 1152, mapping tái dựng từ data/eval/queries_btc_vi2en_vinai.jsonl -> OK
so400m_vi_mean: 100 ids x 1152, mapping tái dựng từ data/eval/queries_btc_vi.jsonl         -> OK
cả hai: bundle_mapping_verified=true (trước đây: không có trường này), require_source OK
```

Nghĩa là bản migration của vòng 2 **không** đóng dấu nhầm ánh xạ sai — nó đóng dấu một
ánh xạ đúng nhưng chưa được kiểm. Giờ đã kiểm và ghi lại kết quả.

### Full regression

```powershell
.venv\Scripts\python.exe -m pytest -q
```

```
Python 3.14.2 (.venv, không dùng system Python)
619 passed, 1 skipped, 1 warning, 12 subtests passed in 84.56s
exit 0
```

Mốc trước vòng 3: 587 passed → **+32 test**. Warning duy nhất là
`faster-whisper is not installed` của `pipelines/run_asr.py` (có từ trước, không liên quan).
Gate lint: `ruff check` exit 0 · `ruff format --check` 163 files already formatted ·
`compileall` exit 0.

## 19.6 Regression status

| Vùng | Trạng thái | Căn cứ |
|---|---|---|
| Retrieval / fusion (3 nhánh, RRF k=3) | không đổi | không sửa `retrieval.py`/`fusion.py`/`densify.py`/`run_query`; repack 100 query ra đúng hash cũ |
| Generic `/search` (W1–W4) | không đổi | không file nào của stack generic bị sửa |
| Định dạng ZIP nộp bài | không đổi | `8db2da45…`, 60.986 byte |
| `/export` | siết chặt | coverage phải đo được; ranked validator chạy mọi lần; dòng hỏng bị chặn ở edge |
| `/search`, `/frame`, `/warmup` | không đổi hành vi, đổi nơi chạy | cùng response; chạy trong threadpool nên `/status` không bị treo |
| UI operator | mở rộng | thêm ảnh, banner stale-English, banner not-saved; phím tắt cũ giữ nguyên |
| Q&A | siết chặt | đáp án gắn theo query; export lấy đáp án của chủ list |
| Embed pipeline | siết chặt | resume phải khớp model; `--adopt-existing` là lối thoát tường minh |
| Query-embedding artifact | siết chặt | `extra` không đụng schema; migration phải tái dựng được ánh xạ |
| Fallback/degraded đã verify đúng ở vòng 2 | không đụng | banner DEGRADED, `load_errors`, logic TRAKE, `validate_aic_ranked_csv` |

## 19.7 Findings Remaining — **đã bị thay thế bởi §20.7**

> ⚠️ Ô "P0 còn lại: **0**" dưới đây **sai**, và sai theo đúng kiểu §18.7 đã sai: nó nói về
> danh sách finding của vòng 3, không nói về hệ thống. Vòng 4 tìm được một P0 nữa ở đúng
> đường `upload_ready`, ngay dưới chỗ vòng 3 vừa vá. Giữ nguyên bảng để so sánh; con số
> hiện hành ở §20.7.

| Severity | Vòng 3 phát hiện | Còn lại (đã bị bác) |
|---|---:|---:|
| P0 | 1 | ~~0~~ → **1** (§20) |
| P1 | 5 | 0 |
| P2 | 3 | 0 |

Các hạng mục DoD mà vòng 3 xếp "Partial" và **vẫn Partial** sau fix pass này, vì lý do
không phải code:

| Task | Còn thiếu | Vì sao không đóng được ở đây |
|---|---|---|
| T2 | Nghiệm thu cross-machine trên máy 4 GB | Không có máy 4 GB |
| T3 | `runs/t3` chưa có trên remote | Artifact nặng, chưa quyết chỗ lưu; ma trận đã hết fail-open |
| T4 | Diễn tập trên portal BTC | Portal chưa mở |
| T5 | Lượt encode thật 569 ảnh | Chưa có phiên GPU; đường resume giờ đã an toàn |
| T6 | OCR | `BLOCKED_BY_KEYFRAMES` như cũ |

## 19.8 External / Pending

Giữ nguyên bảng §18.8, cộng hai mục vòng 3 làm rõ:

| Hạng mục | Chặn gì | Cần gì |
|---|---|---|
| Ảnh keyframe BTC (~200 GB) | Đường ảnh của T1 chạy được nhưng **chưa từng chạy với ảnh thật**; OCR/T6 | Một lượt tải, hoặc một tập con để duyệt |
| ~~Thư mục bằng chứng chưa có trên remote~~ | ~~Người thứ hai chưa tự xác minh được 0.5240, hash ZIP và latency~~ | **ĐÃ XONG ở §20.8** — commit thẳng vào repo, 347 file / ~11 MB, kèm `runs/EVIDENCE_SHA256.txt` |

Mục thứ hai là một phản hồi đúng của vòng 3 và **không sửa bằng code được**: mọi con số
trong báo cáo này hiện chỉ tái lập được trên máy đã sinh ra chúng. *(Vòng 4 đã đóng mục
này — xem §20.8.)*

## 19.9 Plan32GB Verdict sau vòng 3 — **đã bị thay thế bởi §20.9**

**`COMPLETE_WITH_RESIDUAL_RISKS` — nhưng chỉ về phần code, và với một sửa đổi về cách
đọc §18.**

Vòng 3 đã chứng minh rằng "không còn P0" ở §18.7 là một kết luận rút quá sớm: nó đúng với
danh sách finding của vòng 2 chứ không đúng với hệ thống. Bài học ghi lại ở đây để không
lặp: **một fix pass chỉ chứng minh được điều gì về những đường đi mà nó đã thử**, và
`upload_ready` là thứ phải được tấn công từ mọi cấu hình đầu vào chứ không chỉ từ cấu hình
mặc định của UI.

Sau vòng 3: mọi finding đã tái hiện đều đã sửa, có regression test, và các test đó đã được
kiểm chứng là **thật sự đỏ trên code cũ**. Rủi ro còn lại không phải lỗi code — chưa có
ảnh keyframe, chưa có GPU, chưa có ground truth Q&A/TRAKE, chưa có máy 4 GB, định dạng nộp
2026 chưa được BTC xác nhận, artifact bằng chứng chưa lên remote, và runbook vẫn cần một
lượt đi thật bởi người không viết code.

Không upload bài thật trước khi có uỷ quyền rõ ràng và một lượt diễn tập trên portal.

---

# 20. Post-Review Fixes — Review Round 4

## 20.1 Bối cảnh

Vòng 3 đóng lỗ "không có manifest thì coverage rỗng nên coi như đủ". Vòng 4 làm đúng việc
mà §19.9 vừa tự đề nghị — tấn công `upload_ready` từ các cấu hình ngoài đường mặc định —
và tìm thấy lỗ kế tiếp **ngay dưới chỗ vừa vá**:

> `coverage_ok` chứng minh "đủ so với cái manifest bạn gõ vào ô". Không có gì ghim ô đó
> vào manifest chính thức 100 query.

`manifest_path` là text tự do, chỉ bị kiểm ba thứ: nằm trong repo · đuôi `.jsonl` · tồn
tại. Không thứ nào nói về **nội dung**. Một manifest debug 1 query được một gói 1 query
phủ 100% — và đó là đúng nghĩa `coverage_ok = true`.

Đây là lần thứ ba liên tiếp một báo cáo trong file này viết "P0 còn lại: 0" rồi bị bác
(§18.7 → §19, §19.7 → §20). Cả ba lần cùng một cơ chế: kết luận đúng với **danh sách
finding** của vòng đó, và được viết ra như thể đúng với **hệ thống**.

## 20.2 Trạng thái trước fix — bằng chứng tái hiện

Năm cấu hình của người review, chạy lại trên code tại `b53942b`, `.venv` Python 3.14.2,
qua `TestClient` với corpus tổng hợp. Gói luôn là **1 query** (`q101`):

```
A  1-query pack vs OFFICIAL 100-query manifest -> upload_ready=FALSE coverage_ok=False manifest_queries=100
B  1-query pack vs DEBUG 1-query manifest      -> upload_ready=TRUE  coverage_ok=True   manifest_queries=  1
C  1-query pack vs EMPTY manifest              -> upload_ready=FALSE coverage_ok=False manifest_queries=  0
D  B but require_complete=FALSE                -> upload_ready=TRUE  coverage_ok=True   manifest_queries=  1
E  no manifest + require_complete=true         -> HTTP 422 "require_complete=true needs a manifest_path"
```

**B và D tái hiện đúng như mô tả.** Cả hai đều `validator_valid=True` và
`ranked_valid=True` — không validator nào sai, chúng chỉ đang được hỏi câu hỏi sai.

Và D bác thẳng một câu trong §19.4 của chính báo cáo này: `require_complete=false` **không**
tự chặn `upload_ready`. Sau vòng 3, `coverage_ok` không còn đọc `require_complete` nữa —
nên tắt nó chẳng thay đổi gì khi manifest đã nhỏ sẵn. Câu đó giờ có cảnh báo tại chỗ ở
§19.4, và §19.7 được đánh dấu bị thay thế thay vì sửa số cho đẹp.

## 20.3 Fix batches

| Batch | Sev | Trạng thái | Kết quả chính |
|---|:--:|---|---|
| `R4-01` manifest không được ghim | **P0** | **FIXED** | Thêm cổng **danh tính manifest**: `OFFICIAL_MANIFEST` + `EXPECTED_QUERY_COUNT` (env, không phải client). `upload_ready` cần **cả bốn** cổng + `debug_export=false`. Manifest không chính thức → **422, không tạo thư mục**, trừ khi bật cờ `debug_export` tường minh — và cờ đó ép `upload_ready=false` |
| `R4-02` sửa overclaim | P1 | **FIXED** | §19.7 đánh dấu bị thay thế (giữ nguyên bảng cũ), §19.4 có cảnh báo tại chỗ, §19.9 trỏ sang §20.9; commit message vòng 3 được đính chính trong commit message vòng 4 chứ không viết lại lịch sử đã push |
| `R4-03` runbook | P1 | **FIXED** | §4 đổi "ba cổng" → **bốn cổng** + `debug_export`; mục "ô manifest không được để trống" viết lại thành "phải là **đúng** manifest chính thức" kèm cả hai thông báo 422 thật; §8 thêm 3 chế độ suy giảm; §9 thêm 4 mục checklist, trong đó có đối chiếu `manifest_sha256` |
| `R4-04` regression test B/D | P1 | **FIXED** | 8 test mới ở `tests/test_aic_service_api.py` + 5 test gate ở frontend, gồm cả bản sao **byte-identical** của manifest chính thức dưới tên khác (vẫn bị từ chối) và test khoá cấu hình mặc định = `data/eval/query_manifest_btc.jsonl` / 100 |
| `R4-05` chỗ lưu artifact | P1 | **FIXED** | Chốt: **commit thẳng vào repo**. 347 file, ~11 MB, kèm `runs/EVIDENCE_SHA256.txt`. Xem §20.8 |

## 20.4 Các thay đổi hệ thống quan trọng

* **`upload_ready` giờ có đúng một đường đạt được.** Manifest chính thức, đủ số query, gói
  phủ hết, hai validator sạch, và không ai gắn cờ debug. Mọi cấu hình khác hoặc bị từ chối
  ở 422, hoặc xuất được nhưng vĩnh viễn không upload-ready.
* **Hai tín hiệu độc lập cho "đúng manifest".** Đường dẫn phải là manifest được cấu hình
  (một bản copy dưới tên khác **không** phải nó, dù byte giống hệt), **và** số query phải
  đúng `EXPECTED_QUERY_COUNT`. Tín hiệu thứ hai bắt trường hợp chính file chính thức bị
  ghi đè hoặc cắt cụt — tức là case B xảy ra do tai nạn chứ không do cố ý.
* **Từ chối, không phải "xuất kèm chú thích".** Manifest sai → 422 trước `mkdir` đầu tiên.
  Một ZIP nằm trên đĩa sống lâu hơn cái JSON giải thích nó, và "cái trong thư mục mới
  nhất" là cách một file sai được upload lúc 2 giờ sáng.
* **Cấu hình nằm ở environment, không ở request.** Nếu BTC phát bộ query khác 100 câu, đó
  là `$env:AIC_EXPECTED_QUERIES` trước khi khởi động server — một hành động của người vận
  hành, được ghi vào `export_manifest.json` của mọi lần xuất. Không phải sửa code giữa đêm
  thi, và cũng không phải một trường mà client tự đặt được (đặt được thì nó là lối lách,
  không phải cấu hình).
* **Verdict mang theo thước đo.** Response và `export_manifest.json` thêm `manifest_sha256`,
  `manifest_is_official`, `expected_queries`, `debug_export`. `upload_ready` chỉ đáng tin
  bằng đúng manifest đã sinh ra nó, nên manifest đó phải đi kèm nó tới lúc upload.
* **Cờ debug không được nhớ.** UI khởi động với `debug export` tắt, mỗi lần xuất debug phải
  tick lại. Trạng thái khiến bài nộp không an toàn thì không được là trạng thái mặc định.

## 20.5 Verification sau fix

### Targeted tests

```
tests/test_aic_service_api.py         65 passed   (57 trước vòng này, +8)
frontend: tsc -b 0 · eslint 0 · 38 test (33 trước vòng này, +5)
```

### Test có tự chứng minh là bắt được lỗi không

Tạm hoàn nguyên cổng về hành vi trước fix (`manifest_is_official = True` vô điều kiện) rồi
chạy lại đúng 6 test của `R4-01`:

```
5 failed, 1 passed
FAILED test_case_b_a_debug_manifest_is_refused_instead_of_blessed            assert 200 == 422
FAILED test_case_d_require_complete_false_does_not_rescue_a_debug_manifest   assert 200 == 422
FAILED test_a_debug_manifest_still_exports_when_asked_but_never_upload_ready assert True is False
FAILED test_a_truncated_official_manifest_is_not_the_official_manifest       assert 200 == 422
FAILED test_a_copy_of_the_official_manifest_under_another_name_is_not_it     assert 200 == 422
```

Cái **passed** là `test_debug_export_forces_not_upload_ready_on_an_otherwise_perfect_pack`,
và nó xanh là đúng: bản hoàn nguyên chỉ gỡ cổng danh tính, cờ `debug_export` vẫn nguyên.
Test đó canh cờ, không canh cổng. Ghi ra đây vì "6/6 đỏ" sẽ là một câu dễ viết hơn và sai.

### Năm cấu hình cũ, chạy lại — cộng ba cấu hình đối chứng

```
A  1-query  pack vs OFFICIAL 100-query manifest  -> upload_ready=FALSE coverage_ok=False official=True  100/100
B  1-query  pack vs DEBUG 1-query manifest       -> HTTP 422  dirs created: 0
C  1-query  pack vs EMPTY manifest               -> HTTP 422  dirs created: 0
D  B but require_complete=FALSE                  -> HTTP 422  dirs created: 0
E  no manifest + require_complete=true           -> HTTP 422  dirs created: 0
F  B with debug_export=TRUE (opt-in)             -> upload_ready=FALSE coverage_ok=False official=False   1/100
G  100-query pack vs OFFICIAL manifest           -> upload_ready=TRUE  coverage_ok=True  official=True  100/100
H  G with debug_export=TRUE                      -> upload_ready=FALSE coverage_ok=True  official=True  100/100
```

F, G, H là phần quan trọng không kém: F chứng minh đường debug vẫn dùng được, **G chứng
minh tôi không chỉ chặn tất cả** — gói thật vẫn đạt `upload_ready` — và H chứng minh cờ
debug thắng cả một gói hoàn hảo.

### Hồi quy định dạng nộp bài

```
runs/t4_rehearsal/submission.zip
  sha256 8db2da4526f5734b33d09af26b42ddfddc1466208397cebdda26a017b6a33ae3   60.986 byte
  == hash trong §19.5 và §18.5, không đổi
```

Cùng một ZIP, cùng một hash, giờ **nằm trong repo** để người khác tự chạy `sha256sum`.

### Full regression

```
Python 3.14.2 (.venv, không dùng system Python)
637 passed, 1 skipped, 1 warning, 12 subtests passed
exit 0
```

Tách con số cho rõ, vì nhánh có người khác đẩy commit lên trong lúc làm:

| Mốc | Test | Do đâu |
|---|---:|---|
| sau vòng 3 (`b53942b`) | 619 | |
| sau fix vòng 4, **trước** rebase | 627 | +8, phần của vòng này |
| sau rebase trên `5c280e9…3ea2b1e` | **637** | +10 nữa, của 4 commit Plan4GB/Plan50Query |

Cả ba con số đều đo thật; 637 là con số của trạng thái đang được push. Gate lint trên
trạng thái đã rebase: `ruff check` exit 0 · `ruff format --check` 164 files exit 0 ·
`compileall` exit 0 · `git diff --check origin/develop...HEAD` exit 0.

## 20.6 Regression status

| Vùng | Trạng thái | Căn cứ |
|---|---|---|
| Retrieval / fusion | không đổi | không sửa file nào của `backend/aic/{retrieval,fusion,densify}.py` |
| Định dạng ZIP nộp bài | không đổi | `8db2da45…`, 60.986 byte |
| `/export` | siết chặt | thêm cổng danh tính manifest; case G chứng minh đường nộp thật vẫn thông |
| Đường debug một query | vẫn còn, phải khai báo | case F |
| UI operator | thêm 1 checkbox + 1 dòng verdict | `debug export`, dòng `manifest: N/100 · official=…` |
| Test cũ dùng manifest tự chế | phải khai báo official | `_make_official()` trong test helper — không manifest nào là chính thức chỉ vì được truyền vào |
| Manifest 20 query của Plan50Query (`de50613`) | **cần `debug export`** | `data/eval/query_manifest_qa_trake.jsonl` không phải manifest chính thức, nên xuất qua UI với nó sẽ 422 trừ khi tick cờ debug — đúng ý (gói diễn tập 20 query không phải bài nộp), nhưng người chạy Plan50Query nên biết trước. Đường CLI `aic_pack_submission.py` **không** đi qua cổng này |

## 20.7 Findings Remaining — **đã bị thay thế bởi §21.7**

| Severity | Vòng 4 phát hiện | Còn lại |
|---|---:|---:|
| P0 | 1 | 0 *(xem cảnh báo dưới)* |
| P1 | 4 | 0 |

⚠️ **Đọc con số "0" đó cho đúng.** Nó có nghĩa: mọi finding của vòng 4 đã sửa và có test
đỏ-trước-xanh-sau. Nó **không** có nghĩa hệ thống không còn P0 — đúng câu này đã sai ở
§18.7 và §19.7. Ba vòng review vừa rồi, vòng nào cũng tìm được một P0 ở đường
`upload_ready` mà vòng trước vừa tuyên bố sạch. Giả định làm việc nên là **còn**, cho tới
khi có một vòng tấn công `upload_ready` mà không tìm ra gì.

DoD vẫn Partial vì lý do không phải code (T2 máy 4 GB, T4 portal, T5 phiên GPU, T6 OCR) —
giữ nguyên như §19.7. Riêng T3 đổi trạng thái: `runs/t3` **đã có trên remote** (§20.8).

## 20.8 Chốt chỗ lưu artifact bằng chứng (R4-05)

**Quyết định: commit thẳng vào repo.** Đã đo trước khi quyết:

| Thư mục | Dung lượng | File | Chứng minh cho |
|---|---:|---:|---|
| `runs/t1_regression` | 964 KB | 4 | arm1/arm2/arm3 + fused byte-identical với CLI |
| `runs/t1_service` | 597 KB | 13 | latency service (`latency_*.json`) |
| `runs/t2_verify` | 813 KB | 6 | tái sinh bản dịch + fusion từ cache |
| `runs/t3` | 6,2 MB | ~300 | ma trận fusion query-side (F0…F8) |
| `runs/t4_rehearsal` | 1,7 MB | 295 | gói 100 query + `submission.zip` hash `8db2da45…` |
| `data/query_embeddings` | 912 KB | 4 | 2 bundle so400m (100×1152), `bundle_mapping_verified` |
| **tổng** | **~11 MB** | **347** | file lớn nhất 242 KB |

Vì sao không phải LFS / release asset / máy chung:

* 11 MB không cần LFS. Thêm LFS là thêm một thứ phải cài đúng trên máy người thứ hai giữa
  đêm thi.
* Release asset **thay được mà không để lại diff**. Với một dự án từng dính overclaim, đó
  đúng là thuộc tính không nên có ở bằng chứng. Trong git, sửa một byte của
  `runs/t4_rehearsal/submission.zip` là một commit ai cũng thấy.
* Máy chung không giải quyết gì cho người review từ xa.

Repo là **private**, nên dữ liệu dẫn xuất từ gói BTC không bị phát tán ra ngoài đội.

`.gitignore` được mở đúng một lỗ có ghi lý do: `!data/query_embeddings/**` (đè `*.npy`),
vì hai file 460 KB đó là thứ duy nhất không tái tạo được nếu không có phiên GPU + tower
so400m. `*.log` vẫn bị bỏ qua.

Kèm theo là `runs/EVIDENCE_SHA256.txt` — sha256 của cả 347 file. Người nghiệm thu chạy:

```bash
sha256sum -c runs/EVIDENCE_SHA256.txt
```

Đã dry-run: **347/347 OK**, và dòng `runs/t4_rehearsal/submission.zip` trong file đó đúng
bằng `8db2da4526f5734b33d09af26b42ddfddc1466208397cebdda26a017b6a33ae3` — con số §18.5 đã
báo cáo từ vòng 1.

⚠️ Một cái bẫy suýt làm hỏng chính lệnh verify đó: repo đang chạy `core.autocrlf=true`, nên
mọi file text sẽ được đổi LF → CRLF **lúc checkout**, và mọi sha256 ở trên sẽ sai trên bản
clone mới — vì lý do không liên quan gì tới bằng chứng. Đã thêm `.gitattributes` đánh dấu
cả cây bằng chứng là `-text` (tắt chuyển đổi hai chiều). Kiểm lại bằng cách hash **blob đã
staged** chứ không phải file trên đĩa:

```
347 blob đã staged so với runs/EVIDENCE_SHA256.txt -> mismatches: 0
```

Điều này **không** làm 0.5240 tự nhiên thành đã-được-kiểm-độc-lập. Nó làm được đúng một
việc: người khác giờ có **cùng những byte** đã sinh ra con số đó, nên chênh lệch (nếu có)
sẽ chỉ ra máy hoặc pipeline chứ không còn là "không có gì để đối chiếu".

## 20.9 Plan32GB Verdict sau vòng 4 — **đã bị thay thế bởi §21.9**

**`COMPLETE_WITH_RESIDUAL_RISKS` về phần code — và một khuyến nghị rõ ràng về cách nghiệm
thu.**

Vòng 4 đóng lỗ P0 cuối cùng đã biết trên đường `upload_ready`, và lần này lỗ đó được đóng
bằng một bất biến chứ không bằng một điều kiện: **một gói hoặc được đo bằng manifest chính
thức, hoặc bị từ chối, hoặc tự khai là debug** — không còn trạng thái thứ tư.

Nhưng bài học ba vòng liền nên được viết vào chỗ dễ thấy, chứ không nằm trong bảng
findings: **đừng nghiệm thu dựa trên câu "P0 = 0" của người vừa sửa code.** Ba lần liên
tiếp câu đó sai, và cả ba lần nó sai theo cùng một cách — người sửa chỉ chứng minh được
điều gì đó về những đường đi mà họ đã thử. Cách nghiệm thu đúng cho phần này là tự dựng
một cấu hình `/export` chưa ai thử và xem `upload_ready` có giữ được không.

Rủi ro còn lại vẫn không phải lỗi code: chưa có ảnh keyframe BTC, chưa có phiên GPU, chưa
có ground truth Q&A/TRAKE, chưa có máy 4 GB, định dạng nộp 2026 chưa được BTC xác nhận, và
runbook vẫn cần một lượt đi thật bởi người không viết code.

Không upload bài thật trước khi có uỷ quyền rõ ràng và một lượt diễn tập trên portal.

---

## 21.1 Bối cảnh

Hai comment review round 3/4 trên PR #58 (dat532006) đóng lỗ P0 chính trên `/api/aic/export`:
manifest giờ phải là **đúng** file cấu hình, đủ số query, không thì 422 trước `mkdir` đầu
tiên. Cả hai comment đều tự nêu việc chưa làm — comment #1 §5: *"Tấn công lại chính cái P0
này ... từ mọi cấu hình đầu vào bạn nghĩ ra, không chỉ đường mặc định của UI"*; comment #2
§7: *"Đường CLI (`aic_pack_submission.py`) **không** đi qua cổng này"*, và §8: *"runbook vẫn
cần một lượt đi thật bởi người không viết code (chưa làm trong PR này)"*.

Vòng 5 làm đúng hai việc đó — tấn công `/export` **và** đường CLI từ các cấu hình chưa ai
thử, rồi đi một nửa runbook (nửa `/export`, máy này 3,8 GB không tải nổi so400m nên nửa
`/search` vẫn nợ) — và tìm được 6 điểm, đứng đầu là chính cái đường CLI dat đã tự nêu.

Không đụng file nào thuộc `docs/Reports/Plan50Query.md` (giao cho teammate máy 32 GB):
`aic_make_gt.py`, `aic_gt_variants.py`, `aic_search.py`, `queries_*.jsonl`, `Plan4GB.md`,
`HuongDanViet30Query.md`, `PlanCompetition.md` — không file nào trong số đó bị chạm.

## 21.2 Trạng thái trước fix — bằng chứng tái hiện

Năm cấu hình, chạy trên code tại `143b810` (đầu nhánh trước vòng 5) trước khi sửa dòng nào,
`.venv` Python 3.12:

```
[R5-01a] CLI pack 1 query vs manifest debug 1 query -> exit=0 zip_exists=True
[R5-01b] CLI pack 20 query vs query_manifest_qa_trake.jsonl (rehearsal, không phải official)
         -> exit=0 files_written=20
[R5-03] AIC_EXPECTED_QUERIES='one hundred' -> import backend.api.aic_routes crash,
        traceback thô "ValueError: invalid literal for int()", không nêu tên biến
[R5-04] /export debug_export=true -> HTTP 200 upload_ready=False
        dir='ui_export_20260810-150351' zip='submission.zip'   <- giống hệt tên thật
[R5-05] manifest cùng path, cùng count=100, nội dung ghi đè khác nhau
        -> real_sha=98d6e80ba4f3 debug_sha=40ac2993ae18 (khác nhau, nhưng code cũ không nhìn)

5 passed in 4.26s   (script tấn công, mỗi test PASS nghĩa là tái hiện được lỗ)
```

R5-01a/b là nặng nhất: **CLI packer không có khái niệm "official manifest" nào cả**. Không
validator, không `upload_ready`, in `wrote N file(s)` và `return 0` — đúng những gì cổng
R4-01 vừa vá ở `/export`. Và runbook §8 hàng "Không vào được UI" **chính là chỗ bảo operator
chuyển sang đường CLI này**, tức là cổng biến mất đúng lúc căng nhất.

## 21.3 Fix batches

| Batch | Sev | Trạng thái | Kết quả chính |
|---|:--:|---|---|
| `R5-01` CLI packer không có cổng | **P0** | **FIXED** | `backend/aic/official.py` mới: `load_official_config()` + `is_official_manifest()` thuần, dùng chung bởi `/export` **và** `aic_pack_submission.py`. Packer thêm `--debug-pack`, từ chối exit 2 trước khi ghi byte nào nếu manifest không official; pack xong tự chạy validator chính thức + ghi `pack_verdict.json` cạnh ZIP, cùng tên trường với `export_manifest.json` |
| `R5-02` UI/server bất đồng về manifest chính thức | P1 | **FIXED** | `GET /api/aic/config` (async, không đọc file, không gọi `get_service()`) trả `official_manifest`/`expected_queries`/pin; frontend fetch lúc mount, fallback hằng số + banner khi fetch lỗi; viền ô manifest đổi từ so sánh chuỗi thô sang `normalisePath` |
| `R5-03` env sai kiểu crash lúc import | P2 | **FIXED** | `load_official_config()` bắt `ValueError`, raise `RuntimeError` nêu tên biến + giá trị đọc được + ví dụ hợp lệ; chặn luôn `< 1` |
| `R5-04` ZIP debug/thật không phân biệt trên đĩa | P1 | **FIXED** | Debug export → thư mục `ui_export_DEBUG_<stamp>`, ZIP `submission_DEBUG_DO_NOT_UPLOAD.zip`, kèm `DO_NOT_UPLOAD.txt`. CLI debug pack tương tự. `zip_sha256` không đổi (đổi tên không đổi nội dung) |
| `R5-05` danh tính manifest chỉ nhìn path+count, chưa nhìn nội dung | P2 | **FIXED** | `AIC_OFFICIAL_MANIFEST_SHA256` tuỳ chọn; không đặt = hành vi cũ (không hồi quy), đặt rồi thì sha phải khớp. Dùng chung cho cả API lẫn CLI |
| `R5-06` CI không chạy test frontend / không canh cây bằng chứng | P2 | **FIXED** | 2 job CI mới: `aic-frontend` (`npm ci` · `tsc -b` · `eslint` · `npm run test`), `aic-evidence` (`sha256sum -c runs/EVIDENCE_SHA256.txt`) |
| `R5-07` runbook chưa ai đi thử (nửa) | P1 | **PARTIAL** | Đi §4→§6→§9 qua `TestClient` với gói 100 query tổng hợp (không phải kết quả search thật) — xem §21.8 về nửa còn thiếu |

## 21.4 Các thay đổi hệ thống quan trọng

* **Một luật, hai đường vào.** `backend/aic/official.py` là nơi duy nhất định nghĩa "manifest
  chính thức là gì" — hàm thuần, không đọc env bên trong, để `/export` (module-level
  `OFFICIAL_MANIFEST`/`EXPECTED_QUERY_COUNT` mà 65 test cũ monkeypatch trực tiếp) và CLI
  packer gọi cùng một logic mà không đứa nào phải đọc lại env theo cách của đứa kia.
* **Đường CLI giờ siết ngang `/export`.** Manifest không official → exit 2, không byte nào
  được ghi, trước cả `--dry-run`. `--allow-partial` không còn ngụ ý debug — pack thiếu câu
  trên manifest official vẫn pack được, chỉ là `upload_ready=false`.
* **`pack_verdict.json` — một trường để đọc, hai đường tạo ra nó.** Cùng tên trường với
  `export_manifest.json` (`manifest_sha256`, `manifest_is_official`, `debug_export`,
  `coverage_ok`, `upload_ready`), nên runbook §8 "chuyển sang CLI khi UI hỏng" không còn
  nghĩa là "đổi cách đọc phán quyết".
* **Debug và thật không còn giống nhau trên đĩa.** Tên thư mục, tên ZIP, và một
  `DO_NOT_UPLOAD.txt` — không chỉ `export_manifest.json`/`pack_verdict.json`, thứ không đi
  theo khi ZIP bị copy ra khỏi `runs/`.
* **UI đọc cấu hình từ server, không mang bản sao riêng.** `exportGate.ts` từng hardcode
  `OFFICIAL_MANIFEST` — đổi `AIC_OFFICIAL_MANIFEST` ngày thi (đúng cách runbook §4 bảo làm)
  sẽ khiến UI tự chặn theo giá trị cũ. Giờ UI fetch `/api/aic/config`, và nói rõ bằng banner
  khi đang dùng giá trị fallback vì fetch lỗi.
* **Danh tính có thể ghim tới nội dung, không chỉ path+count.** Tuỳ chọn — mặc định tắt,
  không hồi quy bất kỳ hành vi nào của vòng 3/4.
* **Một phát hiện phụ, không phải lỗi:** ZIP nộp bài **byte-reproducible trên cùng một máy**,
  nhưng **không** byte-reproducible **giữa hai máy khác nhau** — vì DEFLATE/zlib không cam
  kết cùng output nén cho cùng input giữa các bản build khác nhau. Repack
  `runs/t1_service/service_fused_typed_en.csv` trên máy này (chạy cả code cũ lẫn code mới,
  hai kết quả **giống hệt nhau**) ra `777f457f…`/60.609 byte — khác `8db2da45…`/60.986 byte
  đã commit. Per-file: CRC32 và nội dung CSV giải nén **khớp 100%** ở cả 100 file. Bất biến
  đúng là *nội dung từng file*, không phải *sha256 của cả ZIP* — điều này không được nêu rõ
  ở §18–§20 vì chưa ai repack trên máy thứ hai để thấy nó.

## 21.5 Verification sau fix

### Targeted tests

```
tests/test_aic_service_api.py       70 passed   (65 trước vòng này, +5)
tests/test_aic_pack_submission.py   11 passed   (8 trước vòng này,  +3)
tests/test_aic_official.py          17 passed   (file mới)
frontend: tsc -b 0 · eslint 0 · 42 test (38 trước vòng này, +4)
```

### Test có tự chứng minh là bắt được lỗi không — ba lần hoàn nguyên riêng

**(a) `backend/api/aic_routes.py` + `aic_models.py`** (`git stash` về `143b810`, chạy đúng 5
test mới liên quan tới `/config` và cổng R5-04/05):

```
5 failed, 1 passed, 64 deselected
FAILED test_debug_export_gets_a_distinguishable_directory_and_zip_name
FAILED test_a_content_swapped_official_manifest_is_refused_when_a_sha_pin_is_set
FAILED test_config_endpoint_reports_the_shipped_manifest_identity        404 != 200
FAILED test_config_endpoint_reflects_an_overridden_manifest              AttributeError
FAILED test_config_endpoint_does_not_touch_the_service                   404 != 200
```

**(b) `scripts/aic_pack_submission.py`** (hoàn nguyên về `143b810`, chạy cả file):

```
5 failed, 6 passed
FAILED PackCoverageTests::test_allow_partial_is_the_explicit_way_to_pack_a_subset
FAILED PackCoverageTests::test_complete_pack_exits_zero
FAILED PackOfficialManifestGateTests::test_a_non_official_manifest_is_refused_and_writes_nothing
FAILED PackOfficialManifestGateTests::test_debug_pack_writes_but_is_never_upload_ready
FAILED PackOfficialManifestGateTests::test_the_real_official_manifest_reaches_upload_ready
```

Đường CLI trước fix còn không nhận `--debug-pack` (`argparse: unrecognized arguments`) —
đúng nghĩa "cổng chưa từng tồn tại", không phải "cổng có bug".

**(c) `backend/aic/official.py` gỡ khỏi cây** (di chuyển ra ngoài, chạy `test_aic_official.py`):

```
ERROR collecting tests/test_aic_official.py
ModuleNotFoundError: No module named 'backend.aic.official'
```

**(d) `frontend/src/aic/exportGate.ts`** (`git stash`, chạy 4 test R5-02 mới):

```
3 failed, 1 passed
✖ blocks against the server-reported manifest, not the compiled default
✖ exportBlockedReason threads officialManifest through to the manifest check
✖ normalises the officialManifest side too (./ and backslash spellings)
✔ falls back to OFFICIAL_MANIFEST when no server value is given   <- đúng là phải xanh:
  test này canh hành vi tham số mặc định, không canh cổng bị hoàn nguyên
```

Cả bốn lần hoàn nguyên đều `git stash pop` lại ngay sau khi ghi số, cây làm việc không đổi.

### Đường thật vẫn thông (case G kiểu vòng 4)

```
CLI: 100-query pack vs OFFICIAL manifest, không cờ nào -> upload_ready=True
     (repack runs/t1_service/service_fused_typed_en.csv qua packer mới)
API: 100-query pack (tổng hợp) vs OFFICIAL manifest -> upload_ready=True
     (runs/t7_runbook_walkthrough — xem §21.8)
```

### Hồi quy định dạng nộp bài — có một khác biệt cần nói rõ

```
runs/t4_rehearsal/submission.zip (đã commit) : 8db2da4526f5…, 60.986 byte
repack trên máy này (code cũ VÀ code mới)    : 777f457f53a8…, 60.609 byte
```

Hai hash khác nhau, nhưng **không phải hồi quy**: nội dung 100 file CSV giải nén từ hai ZIP
**giống hệt nhau từng byte** (đối chiếu trực tiếp bằng `zipfile`, không suy từ CRC), và chạy
**đúng code cũ** (`143b810`, chưa sửa gì) trên máy này ra **cùng con số** `777f457f…` — tức
chênh lệch tới từ zlib/Python build khác nhau giữa máy này và máy sinh ra bằng chứng gốc, có
từ trước vòng 5, không phải do vòng 5 gây ra. Bất biến đúng để kiểm là nội dung từng file
(§21.4), không phải sha256 của cả ZIP khi so sánh **giữa hai máy** — trên **cùng một máy**
hash vẫn tái lập được (đã kiểm hai lần liên tiếp, khớp tuyệt đối).

### Full regression

```
pytest -q (toàn repo)
662 passed, 1 skipped, 1 warning, 12 subtests passed   exit 0
```

| Mốc | Test | Do đâu |
|---|---:|---|
| sau vòng 4 + rebase (`143b810`) | 637 | mốc §20.5 |
| sau vòng 5 | **662** | +25 = 17 (`test_aic_official.py` mới) + 3 (packer gate) + 5 (routes: config x3, R5-04, R5-05) |

Gate: `ruff check backend/ scripts/ pipelines/ tests/` exit 0 · `ruff format --check` 166
file exit 0 · `python -m compileall` exit 0 · `git diff --check` exit 0 · frontend `tsc -b`
exit 0 · `eslint .` exit 0.

## 21.6 Regression status

| Vùng | Trạng thái | Căn cứ |
|---|---|---|
| Retrieval / fusion | không đổi | không sửa file nào của `backend/aic/{retrieval,fusion,densify}.py` |
| Nội dung CSV/định dạng nộp bài | không đổi | 100/100 file giải nén khớp byte-cho-byte với bản đã commit |
| sha256 của cả ZIP | **không so sánh được giữa hai máy** | DEFLATE không cam kết output giống nhau cross-machine — xem §21.4/21.5 |
| `/export` | siết thêm 2 cổng | debug naming (R5-04), sha pin tuỳ chọn (R5-05) — cả hai đều không hồi quy đường mặc định |
| CLI packer | từ "không cổng" thành ngang hàng `/export` | R5-01, test case G-tương-đương chứng minh đường thật vẫn thông |
| UI operator | thêm 1 fetch lúc mount + 1 banner fallback | `/api/aic/config`, banner "USING BUILT-IN MANIFEST CONFIG" |
| CI | +2 job | `aic-frontend`, `aic-evidence` — trước đây 38 rồi 42 test frontend chỉ chạy tay |
| Test cũ `test_aic_pack_submission.py` | phải khai báo official | `_declare_official()` thêm vào mọi test trước đó pack được — hệt kiểu `_make_official()` bên `test_aic_service_api.py` |

## 21.7 Findings Remaining

| Severity | Vòng 5 phát hiện | Còn lại |
|---|---:|---:|
| P0 | 1 | 0 *(xem cảnh báo dưới — cùng một câu, lặp lần thứ tư)* |
| P1 | 3 | 0 |
| P2 | 3 | 0 |

⚠️ **Bốn vòng liên tiếp, cùng một cấu trúc.** §18.7, §19.7, §20.7 đều viết "P0 còn lại: 0"
rồi bị vòng sau bác — không phải vì người sửa gian dối, mà vì "P0 = 0" luôn chỉ đúng với
**danh sách finding của vòng đó**, và bị đọc nhầm thành đúng với **hệ thống**. Vòng 5 không
đổi được quy luật này chỉ bằng cách tự nói nó "đã tấn công đủ" — chỉ vòng sau, làm đúng việc
tấn công lại, mới trả lời được câu đó.

DoD vẫn Partial vì lý do không phải code (T2 máy 4 GB, T4 portal, T5 phiên GPU, T6 OCR) —
giữ nguyên như §20.7. T7 (runbook đi thật) đổi từ "chưa làm" thành **nửa đã đi** (§21.8).

## 21.8 Còn lại — không sửa bằng code được

| Hạng mục | Cần gì |
|---|---|
| T2/T4/T5/T6, định dạng nộp 2026 | Như §20.7/§18/§19 — chưa đổi |
| **T7 nửa `/search`** | Máy 32 GB thật: đi §1→§3 của runbook với một search thật, đối chiếu banner STALE REVIEW / NOT SAVED TO THIS BROWSER trên DOM thật (walkthrough này chỉ chứng minh được các banner đó *tồn tại trong code*, không phải *hiện đúng trên màn hình*), rồi nối vào đúng gói 100 query mà `runs/t7_runbook_walkthrough` đã đi hết nửa sau |
| Cross-machine ZIP hash | Nếu quy trình nghiệm thu cần so `submission.zip` sha256 **giữa hai máy khác nhau**, phải chuẩn hoá zlib/Python build trước, hoặc đổi bất biến kiểm sang per-file CRC32 (script đã có trong phiên làm việc này, chưa đóng gói thành lệnh) |
| `runs/ui_export_20260810-154433_t7_walkthrough/` | **Không phải bài nộp** — dữ liệu tổng hợp (`L21_V001`, `frame_id=1000+i` cho mọi query). Có `SYNTHETIC_DO_NOT_UPLOAD.txt` cạnh ZIP. Giữ lại làm bằng chứng cho §21.2/21.5, không dùng cho việc khác |

Không upload bài thật trước khi có uỷ quyền rõ ràng và một lượt diễn tập trên portal.

## 21.9 Plan32GB Verdict (hiện hành)

**`COMPLETE_WITH_RESIDUAL_RISKS` về phần code — đường CLI giờ ngang hàng `/export`, và nửa
runbook (`/export`) đã có người ngoài-viết-code-về-mặt-hình-thức (một script, không phải một
người) đi qua tới `upload_ready: true`.**

Vòng 5 đóng lỗ CLI packer — lỗ nặng nhất còn lại, vì nó nằm đúng ở đường lùi mà runbook §8
tự khai là an toàn. Nhưng giữ nguyên khuyến nghị của §20.9: **đừng nghiệm thu dựa trên câu
"P0 = 0"**. Bốn vòng liên tiếp câu đó sai theo cùng một cách; cách nghiệm thu đúng vẫn là tự
dựng một cấu hình `/export` **và** một lệnh CLI packer chưa ai thử, xem `upload_ready` /
exit code có giữ được không.

Một phát hiện nên đưa vào quy trình nghiệm thu kể từ vòng này: **đừng so sánh sha256 của cả
ZIP nộp bài giữa hai máy khác nhau** — DEFLATE không cam kết điều đó, và một cảnh báo sai về
"định dạng đã đổi" tốn thời gian điều tra hơn cả một finding thật. Trên cùng một máy, hash
vẫn là bằng chứng hợp lệ.

Rủi ro còn lại vẫn không phải lỗi code: chưa có ảnh keyframe BTC, chưa có phiên GPU, chưa có
ground truth Q&A/TRAKE, chưa có máy 4 GB, định dạng nộp 2026 chưa được BTC xác nhận, và nửa
`/search` của runbook vẫn cần một lượt đi thật trên máy 32 GB bởi người không viết code.

Không upload bài thật trước khi có uỷ quyền rõ ràng và một lượt diễn tập trên portal.
