# Sổ tay vận hành AIC — trình tự đêm thi trên máy 32 GB

> Viết 2026-08-09 từ một **buổi diễn tập có bấm giờ trên chính máy này**, không lấy số
> của máy khác. Nhánh `Cuong/vi-query-reembed-netcafe`, HEAD `5d16efe` + cây làm việc
> T1–T6 của Plan32GB. Mọi con số dưới đây đều là đo thật; chỗ nào là ước lượng thì dòng
> đó ghi rõ.
>
> **Cập nhật 2026-08-10 sau fix pass Review Round 2.** Các cổng an toàn đã đổi hành vi:
> §0, §3, §4, §5, §6, §8, §9 được viết lại theo code hiện tại. Chi tiết finding và bằng
> chứng: [Plan32GB_Codex_Findings_Verification.md](_archive/Plan32GB_Codex_Findings_Verification.md)
> và [Plan32GB_Verified_Fix_Queue.md](_archive/Plan32GB_Verified_Fix_Queue.md).
>
> Phân chia phạm vi: file này là quy trình **máy** — lệnh, cổng kiểm, thời gian đo được.
> Sổ tay **người** (ai gõ gì, thang sửa truy vấn, chia vai theo phút trong cửa sổ 3–4 giờ)
> thuộc Plan4GB U8 và cố ý không lặp lại ở đây.

---

## 0. Bốn luật đứng trên mọi tối ưu

Nguồn đầy đủ + nhãn xác nhận cho từng luật:
[`docs/Competition/aic2026_official_rules_digest.md`](../Competition/aic2026_official_rules_digest.md)
§5. Bản rút gọn dưới đây là **bản sao có chủ đích duy nhất** trong repo — trang
này phải đọc được lúc 19g25 không cần mạng, không cần mở file khác.

1. 🔴 **Lượt nộp CUỐI được tính, không phải lượt tốt nhất** (`Force_Last`, luật
   leaderboard AIC 2025). Đã nộp một bài tốt rồi mà nộp thêm bài xấu là **mất điểm**.
   Dán câu này lên màn hình.
2. 🔴 **Nộp sai định dạng vẫn tiêu 1 trong 3 lượt.**
3. 🔴 **Cổng nào fail thì dừng ở đó.** Từ 2026-08-10, thiếu query / đáp án Q&A rỗng /
   sai `n_events` đều là **error**, không còn là warning: packer trả exit 2, validator
   chính thức trả exit 1, `/api/aic/export` trả `upload_ready: false`. Trước fix pass,
   gói 90/100 in `OK VALID` exit 0 ở cả hai đường (§5). Cổng đếm file thủ công vẫn giữ
   như một kiểm tra **độc lập** — nó không dùng chung code với validator.
4. 🔴 **Đừng tune theo điểm public.** Leaderboard trong lúc thi chỉ chấm **50% đáp
   án** (nhắc nhở BTC 2025 §5), nên chênh lệch nhỏ giữa hai lần nộp phần lớn là
   nhiễu lấy mẫu, không phải cải thiện thật. Nặng hơn: **Q&A không được chấm/hiển
   thị điểm trong lúc thi** — nhánh Q&A im lặng **không** có nghĩa là nó hỏng, và
   đuổi theo con số đó sẽ dẫn tới nộp thêm một lượt, tức đụng thẳng luật 1.
   *(Luật 2025 [Codabench]; chưa có xác nhận của BTC cho 2026 — xem digest §5.3.)*

---

## 1. Tiền kiểm (T-2h) — đã đo

| Bước | Lệnh | Đo được |
|---|---|---:|
| Kiểm tra toàn vẹn corpus, cả hai không gian | khởi động `aic_service_bench.py` / `load_corpus` | nằm trong warmup |
| Khởi động API vận hành **kèm warmup** | `uvicorn backend.aic_app:app --port 8010` | **~90 s** tới `all AIC arms hot` |
| Xác nhận cả ba tower đã nằm sẵn trong RAM | `GET /api/aic/status` | 3/3 `encoder_loaded=true` |
| Khởi động UI vận hành | `npm run dev` (frontend) | ~5 s |

### 1.0 — Cổng môi trường: **một lệnh, hỏi máy chứ không hỏi trí nhớ** (C3)

Chạy **đầu tiên**, và chạy lại ngay sau khi nhận gói query (§2.0):

```powershell
$env:PYTHONUTF8="1"; .venv\Scripts\python.exe scripts\aic_env_check.py
```

Nó kiểm 6 thứ và **đếm thật** thay vì tin biến môi trường: manifest chính thức +
số câu (so số dòng của chính file), ghim sha256 nếu có, `HF_HOME` và cache model,
ba cờ offline, corpus của từng arm, ổ đĩa còn trống, và video cho đường
frame-exact. `FAIL` nào cũng chặn; `WARN` là thứ nên biết trước, không phải trong
lúc thi. `--strict` biến WARN thành exit 1, `--json` cho bản máy đọc.

> **Vì sao là script chứ không phải một đoạn văn.** Hai bẫy trong danh sách này đã
> cắn thật: `AIC_EXPECTED_QUERIES` mặc định **100** (bộ query nội bộ) trong khi một
> đợt BTC là 25–35 câu — không sửa thì cổng export **từ chối chính bài nộp thật**;
> và `HF_HOME` từng được ghi vào sổ tay này dưới dạng một đường dẫn ổ đĩa cụ thể,
> đúng trên đúng một máy. Cổng nay đọc tất cả từ env và từ chính file, không
> hard-code máy nào.

Ba WARN nhìn thấy trên máy viết sổ tay này (2026-08-12, đo thật) — không phải lỗi,
nhưng phải xử trước 21/8: chưa đặt `AIC_OFFICIAL_MANIFEST` (chờ gói BTC), chưa bật
ba cờ offline, **và ổ `C:` chỉ còn 2,0 GB** trong khi `runs/` nằm trên đó.

> 🔴 **`C:` đang tụt, không đứng yên:** 3,7 GB → **2,0 GB** trong cùng ngày (đo lại
> 2026-08-12 sau khi chạy đủ 5 việc). `runs/` sinh artifact mỗi lần chạy. Dọn `runs/`
> hoặc chuyển nó sang `D:` (còn 310,1 GB) **trước** đêm thi — hết đĩa giữa lúc pack là
> mất lượt, không phải mất thời gian. Video Batch 1 đã nằm trên `D:` nên không phải
> thủ phạm.

> 🔴 **Tắt screensaver + app nền trước mọi phép đo và trước khi chạy thật, và bật sentinel.**
> Kiểm ngày 2026-08-12: `ssText3d.scr` đã ăn **491 s CPU**, Zalo **1067 s**. B5 (§3.2) đã
> chứng minh độ chậm 1,9× là **nhiễu theo đợt chứ không phải hệ thống chậm đi** — máy vẫn
> đạt đúng tốc độ nền cũ (0,98×). Giá của việc không dọn máy: **~1 s/câu**, tức một lượt
> chạy lại. *Tiến trình nào* thì vẫn chưa chỉ được đích danh; chạy
> `scripts\aic_cpu_sentinel.ps1` song song với bench để lần sau trả lời được.

### 1.0b — Làm đầy cache offline, **khi mạng còn chạy** (R6-10)

`HF_HOME` phải trỏ tới **cache mà chính máy này đã warm**; giá trị dùng khi viết sổ
tay là `D:\hf-cache` (16,10 GB, 4 repo model) nhưng đó là *máy đó*, không phải một
hằng số. `aic_env_check.py` in ra giá trị đang có hiệu lực — lấy theo nó.

Bước này chạy **trước** khi rút mạng: mọi bước sau đều `HF_HUB_OFFLINE=1`, thiếu
trọng số lúc đó là hỏng hẳn, không cứu được nếu không có mạng.

```powershell
$env:HF_HOME="<cache của máy này>"; $env:PYTHONUTF8="1"
.venv\Scripts\python.exe scripts\aic_warm_cache.py          # tải, nếu thiếu
.venv\Scripts\python.exe scripts\aic_warm_cache.py --check  # xác nhận offline, exit 0
```

`--check` tự bật `HF_HUB_OFFLINE=1` và trả lời đúng câu hỏi duy nhất quan trọng sáng
ngày thi: *rút mạng ra thì ba arm có khởi động được không?* **Exit 1 nếu không.**

> ⚠️ **Đừng tự làm đầy cache bằng cách "nạp một encoder cho mỗi corpus".** arm1 khai
> `encoder="clip"` → `timm/vit_base_patch32_clip_224.openai`, trong khi
> `make_text_encoder` trên **cùng corpus đó** trả `MultilingualClipTextEncoder`
> (`sentence-transformers/clip-ViT-B-32-multilingual-v1`) — repo khác hẳn. Làm theo
> corpus sẽ tải một tower **không arm mặc định nào dùng** và arm1 vẫn không khởi động
> được. `aic_warm_cache.py` lặp qua `DEFAULT_ARMS` và gọi đúng `build_encoder` mà
> service dùng, nên không thể lệch.

### 1.1 — Khởi động API

```powershell
$env:HF_HOME="<cache của máy này>"; $env:HF_HUB_OFFLINE="1"; $env:TRANSFORMERS_OFFLINE="1"; $env:AIC_OFFLINE="1"; $env:PYTHONUTF8="1"
.venv\Scripts\python.exe -m uvicorn backend.aic_app:app --host 127.0.0.1 --port 8010
```

Cổng kiểm: `/api/aic/status` phải báo `encoder_loaded: true` cho arm1, arm2, arm3 và
`corpora` liệt kê **cả hai** `openai-clip-vit-b32` (dim 512) lẫn
`siglip2-so400m-patch14-384` (dim 1152). Có bất kỳ `load_error` nào → dừng và sửa trước
khi query về; fusion thiếu nhánh **không phải** cấu hình 0.5240.

> Từ Plan32, `encoder_loaded` phản ánh **trọng số đã vào RAM thật** (`_model is not
> None`), và bị ép `false` khi arm có `load_error`. Trước đó nó chỉ nói "wrapper đã
> nằm trong cache chưa" — round 6 đo được `3/3 encoder_loaded=true` trên máy **không
> có một trọng số nào** và 0/3 arm chạy được, nên cổng này khi ấy vô nghĩa. UI cũng
> đã hiện `load_error` cạnh dòng `N/3 towers hot` thay vì nuốt im.

---

## 2. Khi nhận gói query

### 2.0 — ⚠️ BẮT BUỘC: chỉnh "thước đo chính thức" theo gói BTC vừa phát

Cổng danh tính manifest (`/api/aic/export` và `aic_pack_submission.py`) so **đường
dẫn + số câu**. Mặc định trong code là `data/eval/query_manifest_btc.jsonl` @ **100**
câu — con số của bộ 100 query nội bộ, **không** phải của đợt thi. Không chỉnh thì
cổng sẽ **từ chối chính bài nộp thật**.

```powershell
$env:AIC_OFFICIAL_MANIFEST="<đường dẫn manifest BTC vừa phát>"
$env:AIC_EXPECTED_QUERIES="<đếm số dòng của chính file đó>"
# tuỳ chọn nhưng nên có: ghim cả nội dung, không chỉ đường dẫn + số dòng
$env:AIC_OFFICIAL_MANIFEST_SHA256=(Get-FileHash $env:AIC_OFFICIAL_MANIFEST -Algorithm SHA256).Hash.ToLower()
```

Đối chiếu **trước khi nộp** — đếm thật, không tin trí nhớ. Một lệnh làm cả việc
đếm lẫn năm cổng còn lại (§1.0), và nó **exit 1** nếu số dòng không khớp:

```powershell
.venv\Scripts\python.exe scripts\aic_env_check.py
```

Bản thủ công tương đương, nếu muốn nhìn tận mắt:

```powershell
(Get-Content $env:AIC_OFFICIAL_MANIFEST | Measure-Object -Line).Lines   # phải == AIC_EXPECTED_QUERIES
```

Mỗi lần chạy, packer in ra thước đo nó đang dùng — đọc dòng này **kể cả khi pass**:

```
official ruler: data/eval/query_manifest_btc.jsonl @ 100 queries (sha pin: off)
```

> **Vì sao in cả khi pass (R6-08):** packer đọc biến môi trường **mỗi lần chạy**
> (khác `/export`, đọc một lần lúc import). Một biến sót trong shell profile sẽ âm
> thầm định nghĩa lại "chính thức", và nếu chỉ in khi lỗi thì đúng lần nguy hiểm
> nhất — lần **pass** với thước đo sai — lại là lần không nói gì.
>
> **Số câu mỗi đợt:** luật 2025 Bảng A **không phải 25 cố định — mà tăng dần
> 25 → 30 → 35** qua 3 đợt (đếm trực tiếp trên `docs/Competition/btc_queries_2025/`,
> xem digest §5.2). Đó là **sự thật lịch sử 2025, chưa được BTC xác nhận cho
> 2026** — nên nó *không* được hard-code làm mặc định trong code, và đợt 3 có
> thể cần xử lý **35 câu** chứ không phải 25. Lấy số câu từ chính file manifest
> BTC phát, đừng lấy từ tài liệu này.
>
> `AIC_OFFICIAL_MANIFEST=` để trống (một dòng thừa trong profile) từng biến thư mục
> gốc repo thành "manifest chính thức" và từ chối **mọi** gói hợp lệ; nay giá trị
> rỗng = chưa đặt, quay về mặc định (R6-07).

1. Lưu gói ở chế độ chỉ đọc và hash lại. Tuyệt đối không sửa bản gốc.
2. Dựng file JSONL làm việc, giữ nguyên từng chữ `query_vi`.

   Gói 2026 **không** giống ba file `R1.txt`/`R2.txt`/`R3.txt` của 2025 — BTC
   phát **một file `.txt` phẳng cho mỗi câu**, tên `query-<id>-<kis|qa|trake>.txt`
   (`<id>` không chắc là số trần: đợt 1 tự nó đã có tiền tố pha và bỏ số —
   `query-p1-5-kis.txt`, nhảy từ 2 sang 4, không có số 3). Dùng script mới,
   không phải `aic_import_btc_real.py` (script đó cắt câu ra khỏi 3 file gộp
   theo kiểu `"N/"` — không có gì để cắt ở đây, và type đọc thẳng từ tên file,
   không suy từ văn bản):

   ```powershell
   .venv\Scripts\python.exe scripts\aic_import_btc_package.py <thư mục hoặc .zip gói BTC> `
     --out-queries runs\<dem-thi>\queries.jsonl --out-manifest runs\<dem-thi>\manifest.jsonl
   ```

   In ra số câu **đo được** theo từng loại — dùng đúng con số đó cho
   `AIC_EXPECTED_QUERIES` ở §2.0 trên, đừng lấy 25/30/35 của 2025 làm mặc định.
   `--out-manifest` sinh thẳng ra file cần cho `--query-files` ở §4 dưới, vì
   `query_id` trong đó **chính là** stem file BTC — không qua số trung gian nào.
3. **Dịch.** Ba đường, rẻ dần — tất cả đều đo trên máy này:

| Đường | p50 | p95 | Khi nào dùng |
|---|---:|---:|---|
| Người tự gõ tiếng Anh | **1.551 ms** | 2.158 ms | Mặc định. Nhanh nhất và tốt nhất khi bị ép giờ. |
| Trúng cache bản dịch | **1.525 ms** | 1.792 ms | Chạy lại một truy vấn vừa sửa |
| NMT VinAI chạy sống | **7.154 ms** | 10.008 ms | Chỉ khi không ai viết nổi tiếng Anh |

*(n=100 cho đường gõ tay, n=6 cho cache/NMT; p95 của NMT đã gồm lần nạp model 1,7 GB
một lần duy nhất ở request đầu.)*

> ⚠ **Dòng "NMT chạy sống" vẫn là n=6 và chưa đo lại được.** Thử đo lại 2026-08-12 với
> `aic_service_bench --allow-nmt` trên 20 câu: cả 20 trả `translation_source: cache`, tức
> đo trúng đường cache chứ không phải đường NMT. Muốn đo thật phải xoá cache dịch trước.
> Đừng lấy `runs/latency/bench_livenmt/*` làm chi phí dịch live.

Dịch sẵn cả 100 query nếu muốn chờ một lần thay vì chờ nhiều lần:

```powershell
.venv\Scripts\python.exe scripts/aic_precompute_queries.py --emit translations `
  --queries-file <pack>.jsonl -o runs/<dem-thi>/queries_vi2en.jsonl
```

Đo được **2026-08-12**: **1.342,9 s (13,43 s/query)** cho 100 query (`rc=0`, artifact
`runs/latency/precompute_translate.json`). Vẫn nằm gọn trong mọi cửa sổ nộp bài hợp lý —
xem §7 về chuyện "600 s".

> ⚠ Số cũ ở dòng này là **1.071,7 s (10,72 s/query)**. Cùng lệnh, cùng 100 query, đo lại
> hôm nay chậm **1,25×**. Trước đây ghi là "không cùng nguyên nhân với 1,9× ở §3.2" —
> **đính chính**: B5 cho thấy hai con số **nhất quán** với **một** nguồn nhiễu theo đợt, vì
> lần chạy NMT dài gấp 4,9 lần nên pha loãng cùng lượng nhiễu thành tỉ lệ nhỏ hơn
> (`docs/Reports/B5_latency_1p9x_diagnosis.md` §T4). Đây là kiểm tra tính nhất quán, chưa
> phải bằng chứng — lần đo NMT không có dữ liệu per-query nên không tách sạch/nhiễm được.
> Vẫn lập kế hoạch theo số mới (số này là **trần**, đã gồm một lần nạp model VinAI).

**Vì sao vẫn precompute chứ không dịch live.** Dịch tốn **13,43 s/câu**, retrieval 3 arm +
fusion trên service nóng chỉ tốn **2,74 s/câu** → NMT đắt gấp ~4,9 lần toàn bộ retrieval.
Precompute đẩy chi phí đó ra **ngoài** cửa sổ nộp: mỗi lượt chạy lại 100 câu còn 4 ph 34
thay vì ~27 phút. Dịch live chỉ dùng cho câu sửa gấp giữa chừng, và khi dùng thì biết là
đang trả ~13 s cho riêng câu đó.

---

## 3. Tìm kiếm + người duyệt

Mỗi query, thao tác trong UI tại `http://localhost:5173/aic`:

| Phím | Tác dụng |
|---|---|
| `/` | nhảy vào ô truy vấn tiếng Việt |
| `Ctrl+Enter` | chạy tìm kiếm |
| `j` / `k` | xuống / lên trong danh sách |
| `t` | **đẩy ô đang chọn lên hạng 1** |
| `Shift+↑/↓` | nhích một hạng |
| `x` | loại bỏ / phục hồi |
| `o` | mở đúng khoảnh khắc đó trên YouTube |
| `a` | **đưa thứ tự đã duyệt vào gói** (pack) — bước bình thường cho mỗi query |
| `e` | xuất riêng query đang mở ra một ZIP |
| `r` | trả về thứ tự gốc của máy |

### 3.1 Ba loại task, ba cách nhập

| `type` | Ô nhập | Ràng buộc UI kiểm tại chỗ |
|---|---|---|
| `kis` | truy vấn VI (+ EN tuỳ chọn) | — |
| `qa` | như KIS, **cộng ô đáp án** (≤100 ký tự) | đáp án rỗng → nút xuất **bị khoá** |
| `trake` | một ô, **mỗi dòng một khoảnh khắc**, đúng thứ tự | cần ≥2 dòng; mỗi dòng ứng với một event |

**Ô đáp án Q&A gắn theo query id.** Chuyển từ `q140` sang `q141`, ô đáp án đổi theo —
quay lại `q140` thì đáp án cũ hiện lại. Cái được xuất luôn là đáp án của **query mà danh
sách trên màn hình thuộc về**, không phải chữ đang nằm trong ô. Trước fix pass đây là một
ô duy nhất dùng chung cả phiên, nên đáp án của query trước lặng lẽ đi theo query sau.

**Ô English có nhãn nguồn.** Khi máy dịch, ô English hiện nhãn `auto-translated`. Sửa
tiếng Việt mà không sửa English thì nhãn chuyển thành `stale auto-translation` kèm banner
— và lần Search kế tiếp **bỏ** bản dịch cũ để dịch lại, thay vì tìm câu mới bằng nghĩa của
câu cũ. Gõ tay vào ô English thì nhãn biến mất: từ đó nó là chữ của người, không bị bỏ.

TRAKE chạy đường hai chặng (chọn video → chọn frame cho từng event) của
`scripts/aic_trake.py`, giờ gọi được từ UI. Mỗi dòng kết quả là **một bộ frame**, hiện
dạng `frame·frame·frame`; số frame mỗi dòng phải bằng `n_events` trong manifest, và
`/api/aic/export` trả 422 nếu lệch.

**Khi video đúng không vào được 100 slot** (2026-08-12): mặc định chỉ **2** video được cấp
slot — video thắng và hedge hạng 2. Nếu stage-1 xếp video đúng ở hạng 3–4 thì nó **không bao
giờ** có một dòng nào, và tăng `--stage1-videos` **không cứu được** (đo thật: 50 → 200 cho ra
file giống hệt từng byte). Hai cờ mới:

```powershell
.venv\Scripts\python.exe scripts\aic_trake.py <queries.jsonl> --corpus-dir data\aic_corpus_so400m_reshot `
  --encoder auto --hedge-videos 4 --min-slots-per-video 15 -o runs\trake.csv
```

* `--hedge-videos N` (mặc định 2) — bao nhiêu video top được cấp slot.
* `--min-slots-per-video M` (mặc định 0) — slot giữ sẵn cho các video chưa tới lượt. **Bắt
  buộc phải đặt cùng lúc**: chỉ tăng `--hedge-videos` thì hai video đầu vẫn ăn hết 100 slot.
* Mặc định `2 / 0` cho ra output **giống hệt từng byte** bản cũ — đổi cờ mới đổi kết quả.
* **Không miễn phí — đây là đánh đổi, không phải nâng cấp.** Ngân sách nhỏ hơn làm
  `build_trake_answers` tính lại `depth_plan`, nên **cả số lượng lẫn thứ tự** tuple của video
  top đều đổi. Đo trên 7 câu TRAKE BTC ở `4 / 15`: video top bị chặn ở **55 slot**, câu nào
  trước đây lấy nhiều hơn thì mất phần dôi (81→55, 90→55, 95→55, và `r3q01` **100→55**).
  Slot 1–5 không đổi ở cả 7 câu (k=1, k=5 an toàn), nhưng hạng từ #6 trở đi bị xáo →
  k=20/k=50 xê dịch cả hai chiều. Bạn đang đổi **đuôi** của video top lấy **đầu** của các
  video khác — chỉ đáng khi thật sự nghi video top là sai.
* Cũng là cách duy nhất để `--density>1` không **xoá mất hedge**: ở `--density 3` video top
  ăn trọn 100 slot ở **cả 7/7 câu**, còn đúng một video trong bài. Thêm
  `--min-slots-per-video 20` thì hedge quay lại (80/20).

🔴 **Hai cờ này tự huỷ nhau, và từ R7 công cụ nói ra điều đó.** Bật `--density > 1` cùng
`--hedge-second-video --hedge-videos > 1` mà để `--min-slots-per-video 0` thì densify ăn
hết slot của video top và hedge biến mất **im lặng** — bạn tưởng đang chạy hai video, thực
tế còn một. `aic_trake.py` nay in cảnh báo ngay trước khi chạy:

```
WARNING: --density 3 with --hedge-videos 4 and no reserve deletes the hedge:
         the top video takes every slot. Add --min-slots-per-video 15.
```

và sau khi ghi file, in số **video phân biệt mỗi câu** kèm danh sách câu đã sụp về đúng
một video. Cảnh báo chỉ nổ đúng lúc xung đột: có `--min-slots-per-video` thì im.

⚠️ Chưa có TRAKE Final Score nào để nói `--density` "tốt hơn": không có GT TRAKE (blocker
B1/B2). Những gì đo được là **hình dạng gói** (số video, số slot), không phải điểm.

⚠️ **`--format official_zip` KHÔNG kiểm provenance frame.** Đã thử thật: một gói toàn
`frame_id` nội suy từ `--density 3` vẫn cho `valid: true`, 0 error, 0 warning. `official_zip`
là cổng **định dạng**. Cổng provenance là `--mapped-only` trên `aic_ranked_csv` — chính nó
loại đúng gói đó với 662 error `is not a mapped keyframe frame_id`. Từ R7 cổng đó **đã nằm
trong `upload_ready`** của cả `/api/aic/export` lẫn `aic_pack_submission.py` (§4), nên
không còn phải nhớ chạy tay — nhưng vẫn đừng lấy `official_zip` xanh làm bằng chứng BTC
sẽ nhận id nội suy.

### 3.2 🔴 Trạng thái duyệt thuộc về query nào

Mỗi lần Search, server cấp một `snapshot_id` gắn với `(query_id, type)` và danh sách
đang duyệt mang theo nó. Hệ quả vận hành:

* Gõ query id khác **không** biến danh sách đang có thành đáp án của query mới. UI hiện
  banner **STALE REVIEW** và khoá nút xuất cho tới khi Search lại.
* Sửa nội dung truy vấn / bật tắt arm / đổi `k` sau khi Search cũng khoá xuất — danh
  sách trên màn hình trả lời câu hỏi cũ.
* Chuyển qua query khác rồi quay lại: thứ tự đã duyệt của query cũ còn nguyên, và
  `localStorage` của mỗi query tách biệt.
* Nếu vẫn cố gửi (script, curl), server trả **422** và **không tạo thư mục hay ZIP nào**.

Trước fix pass: duyệt `q104`, gõ `q105`, bấm xuất → ZIP `query-105-kis.csv` chứa đáp án
của q104 và API trả `upload_ready: true`.

Độ trễ end-to-end đo được (ba nhánh, đã fuse, 100 slot, tiếng Anh gõ tay), **đo lại
2026-08-12 trên máy 32 GB, service đã báo `all AIC arms hot`, 100/100 query, 0 degraded**:

**p50 2.918 ms · p95 4.385 ms · max 6.231 ms · tổng 273,92 s**
(`runs/latency/bench_precomputed/`, `scripts/aic_service_bench.py`)

> ⚠️ Bản trước ghi **p50 1.551 ms · p95 2.158 ms · max 2.555 ms**; lần đo mới chậm ~**1,9×**
> với cùng đường. **Đã truy ra (2026-08-13, B5 — `docs/Reports/B5_latency_1p9x_diagnosis.md`):
> đây không phải hệ thống chậm đi, mà là trung vị bị nhiễm.** Tách 100 câu theo chính lần
> chạy đó: 18 câu chạy sạch đạt **0,64×** số cũ (tức *nhanh hơn*), 82 câu rơi vào đợt tranh
> CPU đạt 1,96×. Tốc độ **nền** hai lần đo bằng nhau — 1.382 ms so với 1.353 ms (**0,98×**).
>
> Nghĩa là **số cũ p50 1.551 ms vẫn là năng lực thật của máy**; 2.918 ms là số của một máy
> đang bị quấy. Đừng lập ngân sách theo p50 nào cả — đuôi (max 6.231 ms) do nhiễu chứ không
> do câu khó, nên nó **kiểm soát được bằng cách dọn máy**: ~106 s trên 100 câu ≈ 1 s/câu ≈
> thêm được một lượt chạy lại trong cửa sổ nộp.
>
> Mâu thuẫn "service 1,9× nhưng NMT chỉ 1,25×" **đã được hoá giải**: lập luận cũ ngầm giả
> định nhiễu chạy *liên tục*. Với nhiễu *theo đợt*, lần chạy dài hơn pha loãng cùng một đợt
> thành tỉ lệ nhỏ hơn — NMT dài gấp 4,9 lần. Hai tỉ lệ khác nhau là **dự đoán** của giả
> thuyết, không phải bằng chứng chống lại nó.
>
> **Còn mở:** *tiến trình nào* gây ra đợt nhiễu. Screensaver/Zalo vẫn chỉ là ứng viên —
> chưa tên nào bị buộc tội, và throttling nhiệt/điện năng chưa loại trừ được.
>
> 🔴 **Trước khi đo hoặc chạy thật: tắt screensaver và app nền (Zalo, Chrome), và bật
> sentinel.** Việc dọn máy nay có số đỡ lưng (~1 s/câu), không còn là mẹo vặt.
>
> ```
> powershell -File scripts\aic_cpu_sentinel.ps1 -OutFile runs\latency\sentinel_<dem-thi>.jsonl
> ```
>
> Chạy ở cửa sổ riêng **trước** bench. Xong thì ghép để biết đêm nay ai ăn CPU:
>
> ```
> python runs\latency\b5_join.py --latency <latency_*.json> --sentinel runs\latency\sentinel_<dem-thi>.jsonl
> ```
>
> Sentinel rẻ (2 s/mẫu) và biến "tối nay thấy chậm" thành một câu trả lời được. `bench` nay
> ghi `started_at` cho từng câu — không có nó thì không ghép được với bất kỳ mẫu nào.

Riêng arm 1 (CLIP, đường lùi khi hỏng) là **p50 134 ms** (chưa đo lại lần này).

Chi phí **nguội** khi chạy bằng script rời, cùng 100 câu (`runs/latency/cli_latency.json`):
arm1 30,40 s · arm2 129,84 s · arm3 217,78 s · fuse 0,35 s · eval 0,24 s · pack+zip 0,82 s ·
validate 0,23 s → **tổng 379,66 s**. Service nóng chỉ nhanh hơn ~28 %, vì nạp model chỉ
chiếm ~27 % chi phí nguội; phần còn lại là compute per-query thật.

Người lái để làm gì, nói bằng số của chính cấu hình hiện tại:

| | R@1 | R@5 | R@20 | R@50 | R@100 |
|---|---:|---:|---:|---:|---:|
| fusion, GT gốc | 0,25 | 0,40 | 0,59 | 0,67 | **0,71** |

71% số query có đáp án nằm đâu đó trong 100 ô; 25% có đáp án ở hạng 1. Khoảng cách 46
điểm đó là phần người có thể chuyển hoá — đó là **dư địa, không phải mức tăng điểm đã
đo**. Chưa có thí nghiệm nào trong repo này đo xem người lái thật sự lấy lại được bao nhiêu.

### 3.3 Ảnh keyframe

Màn duyệt hiển thị ảnh keyframe khi ảnh có trên máy:

* mỗi dòng kết quả có một thumbnail;
* khung bên phải hiện ảnh của ô đang chọn, cộng một dải phim các keyframe lân cận — bấm
  vào một ô trong dải là nhảy tới đó.

Ảnh lấy từ `data/keyframes/<video_id>/<n:03d>.jpg` qua
`GET /api/aic/keyframe/{video_id}/{n}` (`n` là **thứ tự keyframe** trong map-keyframes,
không phải `frame_id`). Kiểm nhanh một ảnh bất kỳ:

```powershell
curl.exe -I http://localhost:8010/api/aic/keyframe/L21_V001/7
```

`200 image/jpeg` = có ảnh · `404` = thiếu đúng file đó.

**Khi chưa tải ảnh về** (tình trạng hiện tại: `data/keyframes` không có trên máy này),
mọi ô hiện chữ `no image` và khung bên phải ghi rõ đường dẫn cần tìm trong bản tải BTC.
Duyệt lúc đó chạy trên link YouTube trỏ thẳng tới `pts_time` của keyframe — cả 873 video
đều có `watch_url`. Giao diện nói rõ điều này thay vì hiện ảnh vỡ.

Có thể tải **một phần**: chỉ những video đã có ảnh mới hiện ảnh, phần còn lại vẫn duyệt
được bằng link. Cổng kiểm là từng file, không phải thư mục video.

### 3.4 Frame-exact — chọn frame thật từ video (A4)

Mọi thứ ở §3.3 là **lưới keyframe của BTC**, trung vị 2,16 giây một ảnh. Cửa sổ đáp
án TRAKE "thường dưới 10 frame" = 0,40 giây ở 25 fps → khoảnh khắc đúng thường nằm
**giữa hai ảnh**, và không thao tác sắp xếp nào chạm tới được nó.

Trong khung bên phải, nút **`load ±2s`** gọi
`GET /api/aic/filmstrip/{video_id}?center=<frame_id>` — server mở **video gốc**, giải
mã dải frame quanh đó và trả về từng frame kèm `frame_idx` nộp được. Bấm vào một
thumbnail = ghi thẳng `frame_idx` đó vào ô đang chọn; header đổi thành
`… · N frame-exact` và ô đó hiện nhãn "decoded frame". Với TRAKE, chọn `E1…En`
trước để nói đang thay khoảnh khắc nào — **số frame trong bộ không đổi**.

Không tự động chạy: mỗi lần giải mã là mở file trên ổ ngoài và seek, tính bằng giây,
trong khi `j`/`k` được bấm liên tục. Đây là nút bấm.

**Khi chưa có video**, strip trả `available:false` kèm câu lý do và tên biến cần đặt —
không phải lỗi đỏ, vì "chưa tải 77,3 GB" khác hẳn "đã kiểm và không có gì".

✅ **Video Batch 1 đã có trên máy này từ 2026-08-12**: 873 file `.mp4`, 77,3 GiB, ở
`D:/AIC_Videos/videos`, đã verify từng entry của cả 15 zip (0 thiếu, 0 lệch kích thước —
`runs/download_verify.json`) và khớp 1:1 với corpus. Đặt `AIC_VIDEO_DIR="D:/AIC_Videos/videos"`.

```powershell
$env:AIC_VIDEO_DIR="D:/AIC_Videos/videos"   # layout: <vid>.mp4 · Videos_L21/video/<vid>.mp4 · …
.venv\Scripts\python.exe scripts\aic_frame_probe.py verify L21_V001 L25_V004 L24_V044 --keyframes 1,50,100
```

🔴 **Cổng vẫn chưa chạy được — nhưng đã đổi lý do.** Lệnh `verify` trên là bằng chứng duy
nhất rằng quy ước `frame_id` của đội **khớp** ảnh keyframe BTC phát. Chạy thật ngày
2026-08-12, sau khi video đã về:

```
[frame_probe] BLOCKED: L21_V001 n=1: no BTC keyframe image for L21_V001 n=1 —
              the ~200 GB keyframe archive is not in this checkout, so parity cannot be measured
[frame_probe] nothing could be measured — parity UNVERIFIED          (exit 2)
```

Thiếu **video** không còn là lý do; thiếu **kho ảnh keyframe ~200 GB** mới là lý do. Trạng
thái đúng để ghi vẫn là **UNVERIFIED**, không phải PASS. Chạy lại ngay khi có kho keyframe.

⚠️ **Frame-exact và cổng `--prequal`.** `--prequal` bật `mapped-only`, tức từ chối mọi
`frame_id` không phải keyframe BTC — luật viết từ thời cách duy nhất tạo ra id lạ là
`--density` (bịa). Một frame người đã giải mã và nhìn tận mắt thì khác.

**Ba loại `frame_id`, phải phân biệt được thì mới đọc được cổng này (R7).** Cả ba đều
là số nguyên, nhìn trong CSV giống hệt nhau:

| Loại | Nó là gì | Cổng xử lý sao |
|---|---|---|
| **mapped** | id của một keyframe BTC đã phát trong corpus | luôn hợp lệ |
| **decoded** | frame server **thật sự đã giải mã** từ video gốc khi bạn mở filmstrip A4 rồi bấm chọn | hợp lệ **nếu** có trong sidecar đã ký |
| **synthetic** | số nguyên nằm giữa hai keyframe do `--density` nội suy — **không ai từng nhìn thấy** | luôn bị từ chối |

`decoded` và `synthetic` **cùng khoảng, cùng hình dạng**: không có phép tính nào tách được
chúng. Thứ tách được là **bằng chứng server đã giải mã**: mỗi lần `/api/aic/filmstrip`
hoặc `/api/aic/frame` giải mã thật một frame, backend ghi cặp `(video_id, frame_id)` vào
sổ nội bộ; khi xuất, `/api/aic/export` chỉ ghi vào sidecar
`<ranked>.decoded_frames.json` những cặp **vừa được client khai** **vừa có trong sổ** —
và ký sidecar bằng HMAC. Sửa tay một dòng trong file đó là chữ ký hỏng, và **chữ ký hỏng
bị từ chối chứ không bị coi là "không có frame nào decode"**.

Vì vậy cờ `--allow-decoded-frames` **bắt buộc đi kèm sidecar**; thiếu nó thì CLI thoát
`exit 2` chứ không chạy tiếp:

```powershell
# id nào cũng phải là keyframe BTC — mặc định, dùng cho gói không có frame A4 nào
.venv\Scripts\python.exe scripts\validate_submission.py <ranked.csv> --format aic_ranked_csv `
  --prequal --query-manifest <manifest> --corpus-dir data/aic_corpus_so400m_reshot

# gói có frame operator đã decode qua A4: thêm sidecar do /api/aic/export ghi ra
.venv\Scripts\python.exe scripts\validate_submission.py <ranked.csv> --format aic_ranked_csv `
  --prequal --query-manifest <manifest> --corpus-dir data/aic_corpus_so400m_reshot `
  --allow-decoded-frames --decoded-frames-log <ranked>.decoded_frames.json
```

Cờ này **mặc định tắt**. Khi bật, một id không phải keyframe chỉ qua được khi thoả **cả
hai**: nằm trong khoảng frame của chính video đó **và** có tên trong sidecar đã ký. Mỗi
dòng như vậy thành một WARNING có tên — đếm được, không im lặng.

---

## 4. Gom gói và xuất bài — thứ tự người duyệt trở thành bài nộp

**Quy trình bình thường cho một gói 100 query:**

1. Duyệt xong một query → bấm `a` (**add to pack**). Query đó vào danh sách gói, hiện ở
   thanh dưới dạng `q104:kis·100`. Bấm lại sau khi duyệt lại sẽ **thay thế**, không nhân
   đôi. Gói sống sót qua reload trình duyệt (`localStorage`).
2. Lặp cho mọi query.
3. Bấm **Assemble all (N)** — một lời gọi `/api/aic/export` duy nhất cho toàn bộ gói.
4. Đọc `upload_ready`.

`e` (xuất một query) vẫn còn, dùng để thử nhanh — nhưng với manifest 100 query nó
**không bao giờ** đạt `upload_ready` vì cổng coverage sẽ thiếu 99 query. Đó là hành vi
đúng, không phải lỗi.

### 4.0 Hai–ba người duyệt, một người nộp (C2)

Gói nằm trong `localStorage` của **một** trình duyệt. Luật `Force_Last` nói lượt nộp
cuối là lượt được chấm, nên **chỉ một người giữ quyền nộp** — nhưng những người kia
vẫn phải chuyển được buổi tối của họ về máy đó.

1. Mỗi máy điền ô **`operator`** (cạnh nút xuất) — tên này đi kèm file chia sẻ.
2. Người duyệt phụ bấm **`↓ share pack`** → file `aic-pack_<thời-điểm>_<tên>.json`.
   Cùng một khối lượng công việc luôn cho **byte giống hệt nhau** bất kể duyệt theo
   thứ tự nào, nên hai gói so sánh được bằng `diff`.
3. Máy giữ quyền nộp bấm **`↑ import pack`** và chọn file đó.

Ba luật của bước nhập, đều là cố ý:

* **Hỏng một dòng thì không nhập gì cả.** Nhập một phần trông y hệt nhập đủ trên màn
  hình, mà thứ đang nhập một phần là bài nộp.
* **Không bao giờ ghi đè im lặng.** Query mà cả hai cùng duyệt được liệt kê ra
  (`… already reviewed here, kept mine: q104, q117`) và **giữ bản của máy nhận**.
  Muốn lấy bản của họ thì bấm thêm **`take theirs for the conflicts`** — một hành
  động riêng, có chủ ý.
* Nhập xong, gói hợp nhất vẫn đi qua đúng **Assemble all** và đúng bốn cổng ở §4.

> Cái này **chưa được diễn tập với người thật**. Đã kiểm bằng test (round-trip,
> deterministic bytes, 12 dạng file hỏng, hợp nhất 3 operator) nhưng chưa có buổi
> chạy thử 2–3 máy — xếp vào PENDING_MANUAL, nên làm trong buổi diễn tập 18–19/8.

UI **không bao giờ** tự dựng byte bài nộp: nó gửi thứ tự đã duyệt sang
`/api/aic/export`, endpoint này gọi đúng
`backend/aic/submission.export_answers_aic_official` mà CLI vẫn dùng.

Chỉ đọc đúng một trường: **`upload_ready`**. Nó là **AND của năm cổng**:

| Cổng | Trường | Bắt gì |
|---|---|---|
| validator chính thức | `validator_valid` | layout ZIP, tên file, UTF-8, ceiling, header, **video rỗng**, **frame âm**, **member trùng tên**, **Q&A rỗng**, **coverage** |
| validator nội bộ (ranked) | `ranked_valid` | rank liên tục, số frame theo type, Q&A rỗng, video rỗng, frame âm — bộ kiểm chặt hơn của repo. **Chạy mọi lần**, kể cả khi không có manifest |
| cổng coverage | `coverage_ok` | không query nào của manifest thiếu file (tên nằm trong `missing_queries`) |
| **cổng danh tính manifest** | `manifest_is_official` | manifest được đo **đúng là** `data/eval/query_manifest_btc.jsonl` **và** chứa đúng `expected_queries` (100) query |
| **cổng provenance frame (R7)** | `provenance_valid` | mọi `frame_id` trong **đúng những dòng sắp gói** là keyframe BTC, hoặc là frame server đã thật sự giải mã. Một id `--density` bịa ra làm cổng này FAIL |

Cộng thêm một điều kiện phủ định: `debug_export` phải là `false`. Bật cờ đó là tự nói
"gói này không nhằm để nộp", và nó ép `upload_ready = false` vĩnh viễn.

Không còn tình trạng validator nội bộ FAIL mà API vẫn `upload_ready: true`.

> 🔴 **Đừng lấy validator ZIP chính thức làm lời cuối.** Nó chỉ kiểm **định dạng**: với nó
> một `frame_id` "hợp lệ" nghĩa là "parse ra số nguyên ≥ 0". Trước R7, một gói 100 query
> đủ coverage, manifest đúng, ZIP hợp lệ mà có **một** frame bịa vẫn trả `upload_ready:
> true` — đúng những dòng đó `--mapped-only` từ chối. Cổng provenance nay chạy **trên
> chính byte sắp gói** và là một số hạng AND, nên **gói có provenance không hợp lệ không
> phải ứng viên nộp**, dù validator chính thức nói VALID.
>
> Không đọc được `provenance_valid` (thiếu corpus, sidecar hỏng, không đọc được file)
> cũng là **fail-closed**: `upload_ready=false`, chứ không phải "bỏ qua cổng".

Ba trường đi kèm để đọc khi cổng này FAIL:

| Trường | Ý nghĩa |
|---|---|
| `provenance_counts` | `{mapped, decoded, synthetic}` — bao nhiêu frame mỗi loại trong gói |
| `provenance_errors` | tối đa 20 lỗi đầu, mỗi lỗi nêu đúng `video_id:frame_id` |
| `decoded_frames_refused` | cặp mà **client khai là đã decode nhưng server không có trong sổ** — nếu danh sách này khác rỗng thì có ai đó đang khai khống, xem lại quy trình duyệt |

### 🔴 Ô manifest phải là **đúng** manifest chính thức, không phải "một manifest nào đó"

Hai lỗi khác nhau, cùng một hậu quả — một lời hứa không ai giữ được:

**a) Tick `require complete coverage` nhưng ô manifest trống.** `/api/aic/export` trả
**422 và không tạo thư mục nào**:

```
require_complete=true needs a manifest_path: coverage is measured against the manifest,
and without one every pack trivially covers everything.
```

**b) Ô manifest trỏ vào một manifest **không phải** manifest chính thức** — kể cả khi gói
phủ nó 100%. Cũng **422, không tạo thư mục**:

```
this pack is not being judged against the official manifest
(data/eval/query_manifest_btc.jsonl, 100 queries): got runs/debug_one.jsonl with 1 queries.
Coverage against a smaller manifest is not coverage — a one-query pack covers a one-query
manifest completely.
```

Cần xuất một gói debug thì tick ô **`debug export (never upload-ready)`**. Khi đó gói vẫn
xuất bình thường (để soi CSV, để thử một query), nhưng `manifest_is_official = false`,
`coverage_ok = false`, `upload_ready = false` — và ô manifest được đóng viền đỏ trong UI
mỗi khi nó khác đường dẫn chính thức.

Cờ này **không được nhớ** giữa các lần: mỗi lần xuất debug phải tick lại. Trạng thái
khiến bài nộp không an toàn thì không được là trạng thái công cụ khởi động cùng.

Hai vòng review, hai lỗ ở đúng chỗ này:

* Trước 2026-08-10 (R3-01): xoá ô manifest trong khi vẫn để tick khiến cả cổng coverage
  lẫn validator nội bộ biến mất, và một gói **1 trên 100 query** — kể cả gói chỉ có đúng
  một dòng `,-1` (không có video, frame âm) — trả về `upload_ready: true`.
* Trước 2026-08-11 (R4-01): fix trên chỉ bắt buộc **có** manifest, không bắt buộc **đúng**
  manifest. Một gói 1 query đo với một manifest debug 1 query vẫn ra `upload_ready: true`,
  và bỏ tick `require complete coverage` cũng không đổi gì — cổng cũ chỉ hỏi "có thiếu
  không", mà không thiếu thật.

⚠️ Nếu BTC phát một bộ query khác 100 câu, **không** sửa code: đặt biến môi trường trước
khi chạy server, và giá trị đó được ghi vào `export_manifest.json` của mọi lần xuất. Từ
review round 5, ba biến này được đọc bởi **cả** `/api/aic/export` **lẫn**
`aic_pack_submission.py` qua cùng một hàm (`backend/aic/official.py`), nên đặt một lần là
đủ cho cả hai đường:

```powershell
$env:AIC_OFFICIAL_MANIFEST = "data/eval/query_manifest_btc.jsonl"   # mặc định
$env:AIC_EXPECTED_QUERIES  = "100"                                  # mặc định
$env:AIC_OFFICIAL_MANIFEST_SHA256 = ""                               # tuỳ chọn, mặc định trống = không ghim nội dung
```

Đặt sai kiểu (`AIC_EXPECTED_QUERIES` không phải số) giờ báo lỗi rõ ràng thay vì traceback:
`RuntimeError: AIC_EXPECTED_QUERIES must be a positive integer ..., got 'x'`.

### 🔴 Đường CLI giờ chạy đúng cổng này, không còn là đường lùi không cổng

Trước review round 5, `aic_pack_submission.py` nhận `--manifest` bất kỳ, không chạy
validator, không có khái niệm `upload_ready`, và exit 0 ngay cả khi manifest là một file
debug 1 query. Đây chính là đường mà hàng "Không vào được UI" ở §8 bảo operator chuyển
sang — nghĩa là cổng danh tính biến mất đúng lúc căng nhất.

Giờ packer chạy **cùng cổng** với `/api/aic/export`:

* Manifest không phải `AIC_OFFICIAL_MANIFEST` ở đúng `AIC_EXPECTED_QUERIES` query → từ chối
  **exit 2, không ghi byte nào**, trước cả `--dry-run`.
* Cần pack một manifest không chính thức (thử nghiệm, không phải bài nộp) → thêm cờ
  `--debug-pack`. Gói vẫn được ghi ra để soi, nhưng `pack_verdict.json` ép
  `upload_ready: false` vĩnh viễn, và một `DO_NOT_UPLOAD.txt` nằm cạnh ZIP.
* **Tên file ZIP đi theo phán quyết, không theo cờ (R6-01…R6-05, Plan32).** Chỉ gói
  `upload_ready: true` mới được mang tên `submission.zip`:

  | Kết cục | Tên ZIP | `DO_NOT_UPLOAD.txt` |
  |---|---|:--:|
  | upload-ready | `submission.zip` | không |
  | `--debug-pack` | `submission_DEBUG_DO_NOT_UPLOAD.zip` | có |
  | hỏng vì lý do khác (thiếu câu, validator từ chối, sai manifest) | `submission_NOT_READY_DO_NOT_UPLOAD.zip` | có |

  Trước Plan32, chỉ `--debug-pack` đổi tên, nên **mọi cách hỏng khác** — kể cả gói
  `--allow-partial` thiếu 10/100 câu — vẫn ra một file tên `submission.zip` không có
  dấu hiệu gì. Với luật `Force_Last`, nộp nhầm file đó là **đè mất** bài tốt.
  `DO_NOT_UPLOAD.txt` nay ghi rõ **cổng nào trượt**, và được ghi cả khi không có `--zip`.
* Sau khi pack (có `--zip` hay không), packer tự chạy validator chính thức và ghi
  **`pack_verdict.json`** cạnh ZIP — cùng tên trường với `export_manifest.json`
  (`manifest_sha256`, `manifest_is_official`, `expected_queries`, `debug_pack`,
  `coverage_ok`, `upload_ready`). Chỉ đọc đúng một trường: `upload_ready`, giống hệt UI.
* **Cổng provenance chạy cả ở đường CLI (R7).** Packer tự chạy `--mapped-only` trên
  **đúng file ranked vừa gói** (nó hash file trước và sau khi gói; byte đổi giữa chừng
  thì phán quyết bị huỷ), và ghi thêm `ranked_path`, `ranked_sha256`,
  `provenance_checked`, `provenance_valid`, `provenance_errors`, `provenance_corpus`,
  `decoded_frame_rows` vào `pack_verdict.json`.

  ```powershell
  # gói toàn keyframe BTC (trường hợp thường gặp) — không cần cờ nào thêm
  .venv\Scripts\python.exe scripts\aic_pack_submission.py <ranked.csv> `
    --manifest data\eval\query_manifest_btc.jsonl --out-dir runs\pack --zip runs\pack\submission.zip

  # gói có frame A4 người đã decode: đưa sidecar đã ký vào, nếu không cổng sẽ từ chối
  .venv\Scripts\python.exe scripts\aic_pack_submission.py <ranked.csv> `
    --manifest data\eval\query_manifest_btc.jsonl --out-dir runs\pack --zip runs\pack\submission.zip `
    --allow-decoded-frames --decoded-frames-log <ranked>.decoded_frames.json
  ```

  🔴 **Đợt thi thật (2026) BẮT BUỘC thêm `--query-files`.** Không có cờ này,
  tên file CSV được *suy* từ `query_id` qua `official_filename()` — hàm đó chỉ
  sinh được `query-<N>-<type>.csv`, và không parse nổi id có tiền tố pha kiểu
  `query-p1-5-kis` (`query_number()` cần đúng dạng chữ cái + số, không chấp
  nhận `p1-5`). Gói vẫn đóng zip được, `pack_verdict.json` vẫn có thể ghi
  `upload_ready: true` — nhưng tên file sai 100%, và BTC ghép đáp án với đề
  **theo tên file**, nên cả gói ăn 0 điểm dù frame đúng. `--query-files` trỏ
  vào đúng thư mục (hoặc `.zip`) đề bài BTC vừa phát — cùng đầu vào đã đưa cho
  `aic_import_btc_package.py` ở §2.0 — để tên CSV lấy thẳng từ `query_id`
  (đã *bằng* stem file BTC, không qua số trung gian nào) và để `upload_ready`
  thật sự kiểm luôn phần tên file, không chỉ nội dung:

  ```powershell
  .venv\Scripts\python.exe scripts\aic_pack_submission.py <ranked.csv> `
    --manifest runs\<dem-thi>\manifest.jsonl --query-files runs\<dem-thi>\btc_pkg `
    --out-dir runs\pack --zip runs\pack\submission.zip
  ```

  Kiểm độc lập trước khi nộp — cùng cờ `--query-files`, vì packer tự chạy
  validator không có nghĩa là không đáng chạy lại tay:

  ```powershell
  .venv\Scripts\python.exe scripts\validate_submission.py runs\pack\submission.zip `
    --format official_zip --query-manifest runs\<dem-thi>\manifest.jsonl `
    --query-files runs\<dem-thi>\btc_pkg
  ```

  Corpus mặc định là `data/aic_corpus_so400m_reshot` (đổi bằng `--corpus-dir` hoặc
  `AIC_OFFICIAL_CORPUS`). Dòng in ra sau khi gói:
  `provenance: valid=True (0 row(s) rest on a server-attested decode, corpus …)`.

* **Tự kiểm cổng này trước buổi thi — 6 gói thật, ~5 giây:**

  ```powershell
  .venv\Scripts\python.exe scripts\aic_provenance_probe.py
  ```

  Chạy đúng packer trên sáu tình huống (toàn keyframe → READY; thêm một frame bịa →
  NOT READY; sidecar giả không chữ ký → NOT READY; sidecar ký rồi sửa → NOT READY;
  decode thật có chữ ký → READY; tuple TRAKE trộn một moment decode thật với một
  moment chưa ai nhìn → NOT READY). Exit 0 nghĩa là cổng còn nguyên. Nó làm việc
  trong thư mục tạm, không đụng bài nộp thật.

Tương đương bên CLI, kèm thời gian đo trên gói đủ 100 query:

| Chặng | Lệnh | Exit | Đo được |
|---|---|---:|---:|
| prequal nội bộ | `validate_submission.py … --prequal --expect-slots 100 --strict-slots` | 0 | 2,51 s |
| dry-run pack | `aic_pack_submission.py … --dry-run` | 0 | 0,36 s |
| pack thật (kèm cổng danh tính + `pack_verdict.json`) | `aic_pack_submission.py … --zip …` | 0 | 2,66 s |
| validator chính thức | `validate_submission.py … --format official_zip` | 0 | 0,36 s |
| **tổng pack→validate** | | | **5,89 s** |

Manifest không official mà quên `--debug-pack`:

```
ERROR: this pack is not being judged against the official manifest
(data/eval/query_manifest_btc.jsonl, 100 queries): got runs/debug_one.jsonl with 1 queries.
Coverage against a smaller manifest is not coverage — a one-query pack covers a one-query
manifest completely. Point --manifest at the official manifest, or pass --debug-pack to
pack a deliberate debug pack (which can never be upload-ready).
```

exit 2, không thư mục nào được tạo — cùng thông điệp gốc với 422 của `/api/aic/export`.

---

## 5. Cổng coverage — giờ nằm trong chính validator

Đo lại trên gói cố tình thiếu (90 trên 100 query), sau fix pass 2026-08-10:

```
packer            : ERROR: 10 manifest query id(s) have no answers …            exit 2
                    ERROR: refusing to pack an incomplete submission; pass --allow-partial
                    (không ghi thư mục nào)
official validator: [validate] INVALID -- 1 errors                              exit 1
                    Row 0: [coverage] 10 manifest query id(s) have no file: q191, q192, …
                    missing_queries: 10 tên đầy đủ trong JSON
```

Trước fix pass cả hai đều exit 0. Và trên một manifest dạng `q1…q100`, cảnh báo cũ chỉ
nêu **1** query thiếu trong số 10, vì nó khớp chuỗi (`"q91".endswith("1")` khớp file
`query-1-kis.csv`). Ánh xạ giờ là chính xác qua số query, nên `q1`/`q11`/`q91`/`q109`
không thể phủ cho nhau.

Cần pack một tập con có chủ đích (thử nghiệm, không phải bài nộp) thì phải nói rõ:

```powershell
.venv\Scripts\python.exe scripts/aic_pack_submission.py $ranked --manifest $manifest `
  --out-dir runs/subset --zip runs/subset/submission.zip --allow-partial
.venv\Scripts\python.exe scripts/validate_submission.py runs/subset/submission.zip `
  --format official_zip --query-manifest $manifest --allow-partial
```

🔴 **Không dùng `--allow-partial` cho bài nộp thật.** Nó tồn tại để debug.

Cổng đếm file thủ công vẫn chạy **mọi lần** — nó độc lập với validator, nên nó bắt được
cả trường hợp validator có bug:

```powershell
$expected = (Get-Content data/eval/query_manifest_btc.jsonl | Where-Object { $_.Trim() }).Count
$entries  = @(& tar -tf $zip | Where-Object { $_ -match '^submission/query-\d+-(kis|qa|trake)\.csv$' })
if ($entries.Count -ne $expected) { throw "STOP: $($entries.Count)/$expected query files" }
```

Đo trên gói tốt: `manifest=100 zip=100 → PASS`, và toàn bộ ánh xạ
`query_id → filename` đều khớp (0 cái lệch).

---

## 6. Hash, rồi upload đúng file đó

```powershell
Get-FileHash -Algorithm SHA256 $zip
```

Đo trên gói diễn tập: `8db2da4526f5734b33d09af26b42ddfddc1466208397cebdda26a017b6a33ae3`,
60.986 byte. Pack lại từ cùng đầu vào cho ra **đúng cùng hash** (kiểm lại 2026-08-10 sau
fix pass: khớp), nên file ZIP là byte-reproducible và hash dùng làm bằng chứng được.

Mỗi lần xuất từ UI giờ nhận **một thư mục riêng** dưới `runs/`; hai lần xuất trong cùng
một giây không còn dùng chung thư mục. Trước fix pass chúng dùng chung, và `zip_sha256`
trả về cho lần xuất đầu **không còn khớp** bytes tại `zip_path` của chính nó — đúng thứ
mà quy trình "hash rồi upload đúng file đó" dựa vào.

Không pack lại sau khi đã hash. Lưu trữ: ZIP, hash, argv chính xác, stdout, git HEAD,
manifest, `export_manifest.json` trong thư mục xuất, và biên nhận từ portal.

---

## 7. "Giới hạn 600 s" — cái gì thật sự đã được xác lập

`FinalTest.md` §2 và `tongketfinaltest.md` §5.2 hiểu `execution_time_limit` 600 s của
Codabench là ngân sách của **đội** để tạo ra đáp án, rồi kết luận dịch 100 query
(19,2 phút) "vượt giới hạn gần 2 lần". Plan32GB §5.1 và Plan4GB §1.2 đính chính chỗ này.
**Đính chính đó đúng, nhưng hai chi tiết chống lưng cho nó thì không** — xem bảng drift
trong [Plan32GB_Final_Report.md](_archive/Plan32GB_Final_Report.md) §13.

Phần đứng vững, nguồn đầy đủ và số liệu ở
[digest §5.1](../Competition/aic2026_official_rules_digest.md#51-lịch):

* vòng sơ tuyển là cuộc thi **nộp file kết quả** — ZIP chứa CSV theo từng query, không nộp code;
* giới hạn theo phase **tăng** dần qua các lượt (600 → 1.200 → 1.600 s) trong khi cửa sổ
  nộp **co lại** (4 h → 3 h → 3 h). Ngân sách cho phần tìm kiếm của đội không thể biến
  thiên như vậy; ngân sách cho container chấm điểm — tăng theo cỡ gói — thì hợp lý.

Hệ quả thực dụng, đằng nào cũng vậy: toàn bộ chuỗi local đo ở đây mất
**~2,8 phút cho 100 query** (167 s tìm kiếm + 5,9 s pack/validate) khi gõ sẵn tiếng Anh,
hoặc ~20 phút nếu mọi query đều chạy NMT sống. Cả hai đều vừa.

⚠️ Vẫn **chưa xác nhận cho 2026**. Kiểm lại ở phase nộp thử nghiệm.

---

## 8. Các chế độ suy giảm

| Triệu chứng | Làm gì |
|---|---|
| `/api/aic/status` báo một arm có `load_error` | Chạy với các arm còn sống. Banner UI hiện **DEGRADED** và nêu tên arm thiếu. Không được báo kết quả đó là 0.5240. |
| so400m không nạp được | Chỉ arm1: CLIP + objects, p50 134 ms, mốc tham chiếu **0.3920**. Gắn nhãn `FALLBACK_CLIP_ONLY`. |
| Object index fail integrity | Bỏ `--use-objects`; **không bao giờ** dùng `--skip-objects-hash-check`. Mốc không objects ≈ 0.3860. |
| Không có bản dịch và không ai gõ nổi tiếng Anh | arm3 (VI thuần) vẫn trả lời một mình, mốc **0.3420**. |
| Không vào được UI | Đường CLI đầy đủ trong [tongketfinaltest.md](_archive/tongketfinaltest.md) §8 tái lập 0.5240 không cần giao diện. ⚠️ Đường CLI sinh lại **thứ tự máy** — công người duyệt mất. Trước khi chuyển sang CLI, chụp/chép `runs/ui_export_*/reviewed_ranked.csv` gần nhất: nó là `aic_ranked_csv`, `aic_pack_submission.py` nhận trực tiếp. Từ review round 5, `aic_pack_submission.py` chạy **cùng cổng danh tính manifest** với `/api/aic/export` (§4) — không còn là đường lùi không kiểm; đọc `pack_verdict.json` cạnh ZIP đúng như đọc `export_manifest.json`. |
| CLI packer báo `not being judged against the official manifest`, exit 2 | Y hệt lỗi 422 của `/export` (§4), chỉ khác đường vào. `--manifest` không trỏ đúng `AIC_OFFICIAL_MANIFEST` ở đúng `AIC_EXPECTED_QUERIES` query. Sửa `--manifest`, hoặc thêm `--debug-pack` nếu **thật sự** đang debug — gói đó `pack_verdict.json` sẽ ép `upload_ready: false` vĩnh viễn. |
| **Mất mạng** | Ảnh keyframe BTC không có trong checkout này, nên khung duyệt sống bằng thumbnail + deep link YouTube — mất mạng là **mất khả năng nhìn khung hình**. Đường lùi: duyệt bằng metadata (`title`, `pts_time`, `shot_id`, arm consensus) và **giữ nguyên thứ tự máy** khi không đủ căn cứ. Chuẩn bị trước: stage một bộ keyframe/thumbnail local vào `data/keyframes/<video_id>/<n:03d>.jpg` thì UI tự dùng ảnh local (`keyframe_available`). Đây là **thiếu dữ liệu**, không phải lỗi code. |
| Banner **STALE REVIEW**, nút xuất bị khoá | Danh sách trên màn hình thuộc query/type khác với ô đang chọn (§3.2). Sửa lại query id/type cho khớp, hoặc bấm Search lại. Không có cách ép xuất — server cũng từ chối. |
| Xuất báo `empty answer` / nút xuất khoá ở query Q&A | Ô đáp án rỗng. Đáp án rỗng ăn 0 điểm dù frame đúng. Điền rồi bấm `a` lại. |
| Xuất TRAKE báo `requires exactly N` | Số frame mỗi dòng khác `n_events` trong manifest. Search lại đúng số dòng event, hoặc sửa manifest nếu manifest sai. |
| `missing_queries` còn tên khi Assemble all | Những query đó chưa bấm `a`. Quay lại duyệt, đừng upload. |
| Máy chính chết | ZIP + hash + `export_manifest.json` là toàn bộ thứ cần để upload từ máy khác — chúng không phụ thuộc vào service đang chạy. Gói query, manifest và `runs/ui_export_*` nên nằm trên ổ được đồng bộ/sao lưu ngay từ đầu buổi. |
| Artifact query-embedding báo `schema_version=1` | Pack cũ trước fix pass. Nâng metadata tại chỗ, **không** encode lại: `scripts/aic_precompute_queries.py --emit embeddings --out-dir <dir> --upgrade-schema` (kiểm `features_sha256`, rồi **tái dựng ánh xạ query id từ file nguồn**; ma trận không bị đụng). Nếu file query nguồn không còn trên máy, lệnh sẽ từ chối — thêm `--allow-unverified-mapping` để đóng dấu và ghi `bundle_mapping_verified: false` vào metadata. |
| Banner **NOT SAVED TO THIS BROWSER** | `localStorage` từ chối ghi (cửa sổ ẩn danh, hoặc hết dung lượng). Gói và thứ tự đã duyệt **chỉ nằm trong tab này**; reload là mất. Xuất hoặc Assemble ngay, đừng đóng tab. |
| Banner **ENGLISH IS FROM THE PREVIOUS QUERY** | Ô English là bản máy dịch của câu tiếng Việt cũ. Search lại là nó tự dịch lại; hoặc gõ tay tiếng Anh nếu muốn giữ quyền kiểm soát. |
| Ô ảnh hiện `no image` | Ảnh keyframe chưa có trên máy (§3.3). Duyệt bằng link YouTube; hoặc tải phần ảnh của những video đang cần vào `data/keyframes/<video_id>/`. |
| `/api/aic/status` không trả lời khi đang search | Không còn xảy ra từ 2026-08-10 (search chạy ở threadpool). Nếu vẫn thấy: đang chạy bản cũ — kiểm `git log -1`. |
| Pipeline embed báo `was built with --model …` | Thư mục output đã có block của model khác. Dùng `--out` khác, hoặc `--overwrite` để encode lại từ đầu. **Đừng** ép chạy tiếp: trộn hai không gian embedding cho ra corpus mà vector và nhãn không khớp nhau. |
| Xuất báo `not being judged against the official manifest` | Ô manifest không trỏ vào `data/eval/query_manifest_btc.jsonl`, hoặc file đó không còn đủ 100 dòng (bị ghi đè/cắt cụt), hoặc (nếu `AIC_OFFICIAL_MANIFEST_SHA256` đang đặt) nội dung file bị ghi đè dù path/số dòng vẫn đúng. Sửa ô manifest; nếu file sai thì lấy lại bản BTC. Chỉ tick `debug export` khi **thật sự** đang debug — gói đó không nộp được. Cùng lỗi, cùng cách sửa ở cả `/export` lẫn CLI packer. |
| Verdict hiện `NOT UPLOAD-READY` mà không có lỗi validator nào | Đọc dòng `manifest: N/100 queries · official=…` ngay dưới. `official=false` nghĩa là đo sai thước; `debug_export=true` nghĩa là chính bạn đã tự loại gói này. |
| BTC phát bộ query khác 100 câu | Đặt `$env:AIC_EXPECTED_QUERIES` (và `$env:AIC_OFFICIAL_MANIFEST` nếu đổi tên file) **trước** khi khởi động server, rồi kiểm lại `expected_queries` trong response (hoặc `GET /api/aic/config`). Không sửa code giữa đêm thi. Gõ sai kiểu (chữ thay vì số) giờ báo `RuntimeError` nêu rõ tên biến, thay vì làm API sập lúc khởi động với traceback không nói gì về nguyên nhân. |
| Pipeline embed báo `no embed_run.json` | Thư mục có block từ trước khi có run stamp, không biết model nào sinh ra. `--overwrite` để chắc chắn, hoặc `--adopt-existing` nếu chắc chắn chúng đến từ đúng `--model` đang truyền. |

---

## 9. Checklist trước khi upload

- [ ] `scripts\aic_env_check.py` **exit 0** (§1.0) — chạy lại sau khi đặt manifest BTC
- [ ] `/api/aic/status`: 3/3 tower nóng, không `load_error`
- [ ] Mọi query trong manifest đã được duyệt và đã bấm `a` — thanh pack đếm đủ N
- [ ] Nếu có người duyệt phụ: pack của họ đã **import** và mọi conflict đã được quyết
      (§4.0) — đọc dòng `imported N … kept mine: …`, đừng bỏ qua nó
- [ ] Không banner **STALE REVIEW** ở query nào khi bấm `a`
- [ ] Không banner **NOT SAVED TO THIS BROWSER** (nếu có: gói chỉ sống trong tab này)
- [ ] Ô manifest là **đúng** `data/eval/query_manifest_btc.jsonl` (không phải bản copy,
      không phải manifest debug), và `require complete coverage` đang bật
      — đường dẫn hiển thị từ `GET /api/aic/config`, không phải hằng số cứng trong UI
      *(nếu thấy banner "USING BUILT-IN MANIFEST CONFIG": fetch đó vừa lỗi — không tin viền
      ô manifest cho tới khi banner biến mất)*
- [ ] Ô **`debug export`** đang **tắt**
- [ ] Response trả về `manifest_queries: 100` và `manifest_is_official: true`
      — đọc thẳng từ response, không suy từ đường dẫn trong ô nhập
      *(nếu BTC phát khác 100 câu: `expected_queries` phải bằng đúng số đó và bằng
      `manifest_queries`)*
- [ ] `manifest_sha256` trong response khớp hash của file manifest BTC phát:
      `(Get-FileHash data/eval/query_manifest_btc.jsonl -Algorithm SHA256).Hash.ToLower()`
- [ ] **Assemble all** trả `upload_ready: true`, `missing_queries: []`,
      `validator_valid` + `ranked_valid` + `coverage_ok` + `manifest_is_official` cùng `true`
      *(một query lẻ với manifest 100 query sẽ không bao giờ đạt — xem §4)*
- [ ] Không dùng `--allow-partial` ở bất kỳ chặng nào
- [ ] Cổng đếm file thủ công (§5): số file query trong zip == số query trong manifest
- [ ] Ánh xạ `query_id → filename` đã đối chiếu với tên query BTC phát thật
- [ ] Hàng Q&A: đáp án không rỗng, ≤100 ký tự
- [ ] Hàng TRAKE: số frame mỗi dòng == `n_events`
- [ ] Đã hash ZIP; file upload đúng là file có hash đó, và không pack lại sau khi hash
- [ ] **Đây là lượt upload cuối cùng của vòng này** (`Force_Last`)

Đường CLI tương đương cho hai dòng đầu về cổng: `--prequal --expect-slots 100
--strict-slots` (validator nội bộ) rồi `--format official_zip --query-manifest …`
(validator chính thức) — **cả hai phải exit 0**, và giờ cả hai đều fail-closed về
coverage. Từ review round 5, `aic_pack_submission.py` tự chạy validator chính thức và
ghi `pack_verdict.json` — đọc đúng một trường `upload_ready` ở đó thay vì tự suy từ exit
code + validator riêng lẻ, giống hệt cách đọc response của `/export`.

---

# 10. Round 1 — trình tự chốt sau diễn tập 19–20/8/2026

> Viết sau một lượt diễn tập **chạy lại từ arm1**, không replay artifact, trên nhánh
> `Cuong/aic-prelim-r1` HEAD `e4421b3`. Bằng chứng đầy đủ:
> [`.review/r1_final_rehearsal/`](../../.review/r1_final_rehearsal/) — preflight,
> environment, timings.csv, automated_gates.md, human_ui_timing.md,
> human_cli_timing.md, comparison.md, findings.md, final_artifacts.txt.
>
> Mục §1–§9 ở trên **không đổi**. Mục này là trình tự đêm thi, viết để đọc-và-làm.
>
> 🔴 **Mặt duyệt chính = CLI.** Màn hình `/aic` là **đường phụ / soát lại**, không phải
> đường chính. Lý do đo được, không phải cảm tính — xem §10.5.

## 10.0 Thước đo đêm thi

Gói BTC **chưa phát** khi viết mục này. Mọi số dưới đây sinh từ thước đo diễn tập
`runs/a1_rehearsal/query_manifest.jsonl` @ 81 câu, và mọi artifact của lượt đó mang nhãn
**REHEARSAL — NOT BTC-OFFICIAL READY**. Không được gọi ZIP đó là bài nộp chính thức.

## 10.1 Tiền kiểm máy

```powershell
git branch --show-current            # phải đúng nhánh Round 1
git rev-parse HEAD                   # ghi lại, đối chiếu cuối buổi
$env:PYTHONUTF8="1"
$env:HF_HOME="D:\hf-cache"; $env:HF_HUB_OFFLINE="1"; $env:TRANSFORMERS_OFFLINE="1"
$env:AIC_KEYFRAME_DIR="D:/aic_keyframes/keyframes"
$env:AIC_VIDEO_DIR="D:/aic_videos/videos/video"
.venv\Scripts\python.exe scripts\aic_env_check.py
```

Đo 19/8: **9 ok · 4 warn · 0 fail** khi đã trỏ hai biến media (873 thư mục keyframe,
25/25 video mẫu). Bốn WARN còn lại đều là "chưa có gói BTC" + "chưa bật cờ offline".

🔴 **`C:` chỉ còn 6,2 GB** và `runs/` nằm trên đó. Dọn trước, hoặc chuyển `runs/` sang `D:`.

## 10.2 Khi BTC phát gói

```powershell
$env:AIC_OFFICIAL_MANIFEST="<manifest dựng từ gói BTC>"
$env:AIC_EXPECTED_QUERIES="<đếm số dòng chính file đó>"
$env:AIC_OFFICIAL_MANIFEST_SHA256=(Get-FileHash $env:AIC_OFFICIAL_MANIFEST -Algorithm SHA256).Hash.ToLower()
.venv\Scripts\python.exe scripts\aic_env_check.py     # exit 1 nếu số dòng lệch
```

Không bịa giá trị trước khi gói về. Xem §2.0 cho bẫy "thước đo mặc định 100 câu".

## 10.3 Retrieval — ba arm rồi RRF

Layout **standalone**, hai file query riêng. KHÔNG dùng file merged EN+VI.

```powershell
$R="runs/r1_<tên lượt>"
.venv\Scripts\python.exe scripts\aic_search.py --queries-file $R/queries_en_standalone.jsonl `
  --corpus-dir data/aic_corpus --encoder clip --use-objects `
  --density-plan 1,1,1,1,1 --top 100 -o $R/arm1.csv

.venv\Scripts\python.exe scripts\aic_search.py --queries-file $R/queries_en_standalone.jsonl `
  --corpus-dir data/aic_corpus_so400m_reshot --encoder auto `
  --density-plan 1,1,1,1,1 --top 100 -o $R/arm2.csv

.venv\Scripts\python.exe scripts\aic_search.py --queries-file $R/queries_vi_standalone.jsonl `
  --corpus-dir data/aic_corpus_so400m_reshot --encoder auto --query-chunking mean `
  --density-plan 1,1,1,1,1 --top 100 -o $R/arm3.csv

.venv\Scripts\python.exe scripts\aic_fuse.py $R/arm1.csv $R/arm2.csv $R/arm3.csv `
  --k 3 --top 100 -o $R/fused.csv
```

Bọc mỗi stage qua `scripts\aic_stage_timer.py --stage <tên> --out-json $R/stages.jsonl --`
để có argv + giây + RAM đỉnh.

**Đo 19/8 trên 81 câu:** arm1 98,1 s · arm2 104,1 s · arm3 112,7 s · fusion 0,3 s.
RAM đỉnh **3327 MB** — xa ngưỡng 20 GB. Cả bốn artifact **trùng byte** với lượt 18/8
(`d52e6f32` / `13a1f121` / `6b6ffd4f` / `98766f8f`): tuyến này deterministic.

Cổng: `fused.csv` phải có `<số câu> × 100` dòng.

## 10.4 Gợi ý căn giữa + báo cáo va chạm

```powershell
$M="<manifest>"; $C="data/aic_corpus_so400m_reshot"

# gợi ý — KHÔNG ghi ranking nào
.venv\Scripts\python.exe scripts\aic_center_in_shot.py $R/fused.csv --manifest $M `
  --corpus-dir $C --suggest-only --report $R/center_report.json

# nhận mọi gợi ý -> đây là file đường CLI đem đi duyệt
.venv\Scripts\python.exe scripts\aic_center_in_shot.py $R/fused.csv --manifest $M `
  --corpus-dir $C --out $R/fused_centered.csv --report $R/center_report_overwrite.json

# bề mặt va chạm
.venv\Scripts\python.exe scripts\aic_collision_report.py $R/fused_centered.csv `
  --machine $R/fused.csv --center-report $R/center_report.json `
  --corpus-dir $C --manifest $M --json $R/collisions.json --csv $R/collision_sheet.csv
```

**Đo 19/8:** 586 gợi ý / 8100 dòng → **44 slot phí · 43 nhóm · {2:42, 3:1} · 28 câu**,
87/87 dòng có đủ hai ảnh. Mỗi nhóm có **đúng một** rank chưa dời (`STAYER`).

Giữ một bản **bất biến** trước khi ai đó chạm vào:

```powershell
mkdir $R/PRE_REVIEW_SOURCE
copy $R/fused.csv,$R/center_report.json,$R/fused_centered.csv,$R/collisions.json,$R/collision_sheet.csv $R/PRE_REVIEW_SOURCE
```

## 10.5 Duyệt va chạm — **đường chính: CLI**

Vì sao CLI là chính (bằng chứng ở `comparison.md`, không phải cảm tính):

1. **UI không sinh nổi bài nộp.** `upload_ready` đòi pack phủ **mọi** câu trong manifest;
   `/aic` duyệt **một câu một lần** và mỗi câu phải `add to pack` riêng ⇒ 81 câu = 81 chu
   kỳ pin. CLI ghi cả 8100 dòng từ **một sheet, 1,0 s**.
2. Riêng bộ va chạm đã là **28 chu kỳ pin** (28 câu dính). Mỗi chu kỳ phải gõ lại query id,
   bấm Pin, **và chọn lại `center_report.json`** vì report không sống sót qua lần pin mới.
3. **F9** — ranking đã pin **không hiện đề bài**. Với nhóm va chạm thì thiệt hại nhỏ (các
   thành viên cách nhau <2 s trong cùng shot), nhưng làm review tổng quát thì không dùng được.
4. **F8** — ảnh render 96×64 px trong khi đĩa có 1280×720.

Dựng ảnh để nhìn (**bắt buộc**, cả hai đường đều cần):

```powershell
.venv\Scripts\python.exe runs\r1_rehearsal_final_19_8\build_collision_contact_sheet.py `
  --sheet $R/collision_sheet.csv --out $R/collision_contact_sheet.html
```

Một trang: mọi nhóm, đề bài VI+EN, hai ảnh 640 px mỗi thành viên, nhãn ghi sẵn action.

Rồi:

```powershell
# 1. sinh mẫu quyết định
.venv\Scripts\python.exe scripts\aic_apply_collision_decisions.py `
  --ranked $R/fused_centered.csv --sheet $R/collision_sheet.csv --template $R/decisions.csv

# 2. NGƯỜI điền 2 cột: action + final_frame_id   (mở bằng Notepad, không dùng Excel)
#      keep_current            -> final = frame đang nộp
#      restore_group_identity  -> final = frame gốc của chính rank đó
#      manual_mapped           -> final = keyframe khác, phải có thật trong corpus

# 3. áp
.venv\Scripts\python.exe scripts\aic_apply_collision_decisions.py `
  --ranked $R/fused_centered.csv --sheet $R/collision_sheet.csv `
  --decisions $R/decisions.csv --out $R/reviewed_frames.csv `
  --ledger $R/collision_ledger.json --corpus-dir $C

# 4. kiểm độc lập trên chính file kết quả
.venv\Scripts\python.exe scripts\aic_collision_report.py $R/reviewed_frames.csv `
  --corpus-dir $C --manifest $M --json $R/collisions_after.json --fail-on-collision
```

Cổng cứng: ledger phải ghi `duplicates_after = 0` và **`non_collision_rows_changed = 0`**.
Đo 19/8: 44 → 0, 87 dòng quyết, 43 nhóm, 44 dòng đổi, 0 dòng ngoài nhóm bị đụng.

## 10.6 Đường phụ — soát lại bằng UI

> **ĐÃ GỠ 21/8/2026.** Mục này mô tả đường `ranked CSV → POST /api/aic/review/pin →
> UI pinned`. Endpoint, `backend/aic/pinned.py`, `PinnedBar`, `pinnedSource.ts`,
> `pinnedStorage.ts` và namespace `vmars.aic.pinned.v3.*` **không còn trong repo**;
> bước 3, 4 và 7 dưới đây không thực hiện được nữa. Đường UI duy nhất hiện tại là
> **UI Search → `POST /api/aic/search`**. Giữ nguyên phần chữ làm hồ sơ vận hành của
> vòng 19–20/8 và làm đặc tả cho vòng LOCK sắp dựng lại. Đường CLI ở §10.1–10.5 và
> §10.7 trở đi **không đổi**.

Dùng để **nhìn lại** một ranking đã pin, không dùng để dựng bài nộp 81 câu.

```powershell
$env:AIC_KEYFRAME_DIR="D:/aic_keyframes/keyframes"; $env:AIC_VIDEO_DIR="D:/aic_videos/videos/video"
.venv\Scripts\python.exe -m uvicorn backend.aic_app:app --host 127.0.0.1 --port 8010
npm run dev --prefix frontend            # -> http://localhost:5173/aic
```

1. ô `manifest` (cuối trang) = manifest đang dùng;
2. ô `query id` = câu cần xem;
3. dán đường dẫn ranked CSV vào **PIN A CLI RANKING** → **Pin** — retrieval **không** chạy;
4. nạp `center_report.json`;
5. 🔴 **mở sẵn file query bên cạnh** — màn hình pin **không** hiện đề bài (F9). Bắt buộc,
   không phải lời khuyên;
6. 🔴 **zoom trình duyệt xuống 50–67 %** — nếu không, danh sách bị bóp còn một dòng và
   không với tới nút `keep` / `sug`;
7. muốn tìm kiếm lại: **Discard pinned ranking**. Không có lối ngầm nào khác — đo được
   **0 request `/api/aic/search`** suốt cả buổi diễn tập.

**Không** trộn tay quyết định UI vào ranking CLI. Không có cầu nối nào được hỗ trợ.

## 10.7 Q&A — frame trước, đáp án sau

Chốt frame xong mới gõ đáp án. Nếu frame rank 1 của một câu Q&A đổi **sau** khi đã gõ,
phải xác nhận lại đáp án.

```powershell
.venv\Scripts\python.exe scripts\aic_apply_answers.py $R/reviewed_frames.csv $R/qa_answers.csv `
  --query-manifest $M -o $R/reviewed_FINAL.csv
```

Kiểm bằng máy chứ đừng nhớ: so `(video_id, frame_id)` của rank 1 mỗi câu Q&A **trước và
sau** remediation. Đo 19/8: **0/10 đổi** ⇒ không phải reconfirm.

## 10.8 Freeze

```powershell
.venv\Scripts\python.exe scripts\aic_freeze.py --out $R/freeze.json `
  --ranked $R/reviewed_FINAL.csv `
  --pin $R/fused.csv --pin $R/center_report.json --pin $R/collision_sheet.csv `
  --pin $R/decisions.csv --pin $R/collision_ledger.json --pin $R/qa_answers.csv `
  --live $R/stages.jsonl
.venv\Scripts\python.exe scripts\aic_freeze.py --verify $R/freeze.json
```

`--live` cho file còn đang được ghi (F5). Đo 19/8: 7 pinned + 1 live, `--verify` OK.

## 10.9 Pack — hash lấy từ freeze, **không gõ tay**

```powershell
$SHA = (Get-Content $R/freeze.json -Raw | ConvertFrom-Json).reviewed_final_sha256
.venv\Scripts\python.exe scripts\aic_pack_submission.py $R/reviewed_FINAL.csv --manifest $M `
  --expect-ranked-sha256 $SHA --out-dir $R/pack --zip $R/pack/submission.zip
```

## 10.10 Validator

```powershell
.venv\Scripts\python.exe scripts\validate_submission.py $R/reviewed_FINAL.csv `
  --format aic_ranked_csv --prequal --query-manifest $M --corpus-dir $C --expect-slots 100 --strict-slots
.venv\Scripts\python.exe scripts\validate_submission.py $R/pack/submission.zip `
  --format official_zip --query-manifest $M
```

Đo 19/8: `upload_ready true`, `validator_valid true`, `coverage_ok true`,
81 file / 8100 dòng, **0 error 0 warning**, prequal **0 dòng duplicate**.

## 10.11 Kiểm cuối trước khi upload

```powershell
# nộp lại chính file đã freeze -> ZIP phải trùng byte
.venv\Scripts\python.exe scripts\aic_pack_submission.py $R/reviewed_FINAL.csv --manifest $M `
  --expect-ranked-sha256 $SHA --out-dir $R/pack_repack --zip $R/pack_repack/submission.zip

# ZIP có đúng những gì người đã duyệt không
.venv\Scripts\python.exe runs\r1_rehearsal_final_19_8\zip_vs_approvals.py $R/pack/submission.zip
```

Đo 19/8: repack **trùng byte** (`9555e089b273`), và `zip_vs_approvals` báo
**87 quyết định + 10 đáp án Q&A · 0 duplicate · 0 mismatch**.

> ZIP mới **không** cần trùng ZIP cũ. Quyết định người khác nhau thì ZIP khác nhau — đó là
> đúng. Cái bắt buộc là: **cùng file đã freeze ⇒ cùng bytes ZIP.**

## 10.12 STOP — DỪNG, KHÔNG NỘP

Bất kỳ dòng nào đúng:

```
sai nhánh / sai HEAD
chưa có manifest chính thức mà lượt chạy là lượt chính thức
sha256 manifest lệch
số câu lệch AIC_EXPECTED_QUERIES
sai lineage retrieval (dùng file query merged EN+VI)
pin sha256 lệch
pin parity lệch
unresolved collision > 0
duplicate_count > 0
non_collision_rows_changed > 0
frame rank 1 của câu Q&A đổi sau khi gõ đáp án mà chưa xác nhận lại
aic_freeze --verify fail
pack báo lệch --expect-ranked-sha256
validator INVALID
upload_ready != true
ZIP vs quyết định người: mismatch > 0
repack không trùng byte
```

**Không nới cổng để lấy màu xanh.** Bốn drill 19/8 chứng minh cổng fail closed:
nhóm quyết dở → exit 1 không ghi gì · frame không mapped → exit 1 không ghi gì ·
sai expected-sha → exit 2 không có ZIP · thước đo 100 vs manifest 81 → exit 2 không có ZIP.

## 10.13 Bảng cứu hộ

| Hỏng | Làm gì |
|---|---|
| một arm chết | chạy lại đúng arm đó; không fuse thiếu nhánh — fusion 2 arm **không** phải cấu hình đã chấm |
| UI không lên | bỏ UI. CLI là đường chính, không phụ thuộc UI |
| UI mất state | không cứu, không trộn tay. Quay về `PRE_REVIEW_SOURCE/`, duyệt bằng CLI |
| lỡ reload trình duyệt | `restore saved`; nếu không khớp thì coi như mất state (dòng trên) |
| thiếu ảnh keyframe | trỏ lại `AIC_KEYFRAME_DIR`, khởi động lại API; `aic_env_check.py` in gốc đang có hiệu lực |
| không thấy đề bài trên UI | mở file query bên cạnh (F9 — chưa sửa) |
| còn nhóm chưa giải | `aic_collision_report --fail-on-collision` chỉ đích danh; điền nốt sheet |
| điền sai quyết định | script bác và **không ghi gì**; sửa CSV rồi chạy lại |
| sheet cũ so với ranking | lỗi ghi "stale sheet"; sinh lại `collision_sheet.csv` rồi điền lại |
| freeze verify fail | dừng. Tìm file nào đã đổi; nếu là log đang ghi thì khai `--live`, không bỏ qua |
| pack lệch hash | dừng. Hoặc pack nhầm file, hoặc file đã đổi sau freeze |
| validator INVALID | dừng, đọc `validator_errors`; không nộp gói có error |
| ZIP lệch quyết định người | dừng. Đây là lỗi nặng nhất — bài nộp không phải cái người đã duyệt |
| hết đĩa giữa chừng | dọn `runs/` cũ; `C:` chỉ còn 6,2 GB |
