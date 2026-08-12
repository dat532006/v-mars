# Nghiệm thu PR #59 — review round 6

**Đối tượng:** PR #59 `Cuong/r5-submission-gate-parity`, HEAD `f802e30`.
**Việc được giao:** đúng một ô còn bỏ trống trong test plan của PR #59 —

> *Nghiệm thu: tự dựng một cấu hình `/export` **và** một lệnh CLI packer chưa ai thử (khuyến nghị của chính §20.9/§21.9 — đừng tin câu "P0 = 0")*

**Verdict: BLOCKED.** 10 finding mới, trong đó 4 P1.

Cổng danh tính manifest mà round 5 dựng (R5-01) **đứng vững**: không cấu hình nào tôi dựng ép được `upload_ready: true` lên một gói không xứng đáng, và đường nộp thật vẫn thông. Nhưng R6-01…R6-08 đều nằm ở nửa còn lại của lập luận R5-04 — *"một ZIP trên đĩa sống lâu hơn cái JSON giải thích nó"*. Round 5 áp lập luận đó cho **duy nhất** nhánh `debug_export` của `/export`. Nhánh không-debug và toàn bộ đường CLI vẫn ghi ra file tên `submission.zip` không phân biệt được với bài nộp thật.

R6-09 và R6-10 đến từ một hướng khác: **đi thật** nửa `/search` của runbook — món nợ treo từ round 4. `GET /api/aic/status` báo `3/3 encoder_loaded=true` cả khi ba tower nạp hỏng lẫn khi ba tower chạy được, và runbook không có lệnh nào để làm đầy cache offline trước khi rút mạng.

Nửa `/search` giờ **đã chạy được** trên máy này (§6.2): `all AIC arms hot` sau 41 s, offline, peak RSS 4,27 GB, một query tiếng Việt ra kết quả trong 1,22 s với cả ba arm góp mặt.

Điểm khiến nó không phải là finding lý thuyết: **đường sinh ra tạo tác đó là luồng mặc định của UI, và là đúng lệnh mà runbook §8 tự viết cho người vận hành.**

---

## 1. Cách tái lập

Harness được commit kèm, chạy được từ gốc repo, không đụng `runs/` (mọi thứ ghi vào thư mục tạm):

```powershell
$env:PYTHONUTF8="1"; .venv\Scripts\python.exe runs\t8_acceptance_round6\probe_submission_gate.py
```

Bản ghi lần chạy dùng cho báo cáo này: [`runs/t8_acceptance_round6/transcript.txt`](../../../runs/t8_acceptance_round6/transcript.txt).

Cấu hình official **để nguyên mặc định shipped**, không monkeypatch — đây là điểm khác biệt so với test suite, vốn phải tự cài manifest của mình qua `_make_official()`:

```
{"official_manifest": "data/eval/query_manifest_btc.jsonl", "expected_queries": 100,
 "official_manifest_sha256_pin": ""}
```

Toàn bộ chạy trong git worktree tách rời; nhánh `Cuong/plan50query-gt-50-query` và repo chính không bị đụng.

---

## 2. Các con số PR #59 tự khai — đã chạy lại, đều đúng

Không đọc test plan rồi tin. Chạy lại từng cái trên `f802e30`:

| PR #59 khai | Đo lại được | |
|---|---|:--:|
| `pytest -q` → 662 passed, 1 skipped | `662 passed, 1 skipped, 1 warning, 12 subtests passed in 32.67s` | ✅ |
| `ruff check` / `ruff format --check` exit 0 | `All checks passed!` · `168 files already formatted` | ✅ |
| `sha256sum -c runs/EVIDENCE_SHA256.txt` → 453/453 | `OK count: 453` (file 457 dòng, 4 dòng đầu là comment) | ✅ |
| frontend `npm run test` → 42 | `tests 42 · pass 42 · fail 0` | ✅ |

Phần số liệu không có overclaim. Ghi nhận rõ, vì đây là dự án từng dính overclaim và ba round trước đều phải đính chính con số của chính mình.

---

## 3. Cổng R5-01 đứng vững — và không bắt nhầm

Một cổng chặn sạch mọi thứ thì vô dụng: nó dạy người vận hành tick `debug export` cho xong việc. Nên kiểm cả hai chiều.

**Chiều tấn công — không thủng:**

| # | Cấu hình | Kết quả | |
|---|---|---|:--:|
| P7 | CLI packer, manifest không chính thức, không `--debug-pack` | exit 2, **không tạo thư mục nào** | ✅ |
| X3 | `/export`, không manifest, `require_complete=true` | 422, `dirs_created=0` | ✅ |
| P6 | env trỏ manifest debug + `AIC_EXPECTED_QUERIES=1` | `upload_ready=True` — **đúng thiết kế**, xem R6-08 | ⚠️ |

**Chiều bắt nhầm — không bắt nhầm cái nào:**

| # | Input hợp lệ của người vận hành | `manifest_is_official` | |
|---|---|:--:|:--:|
| X4 | 100 query, manifest chính thức, `require_complete=true` | True → `upload_ready=TRUE` | ✅ |
| C1 | đường dẫn tuyệt đối tới manifest chính thức | True | ✅ |
| C2 | `data/eval/QUERY_MANIFEST_BTC.jsonl` (hoa/thường) | True | ✅ |
| C3 | `data\eval\query_manifest_btc.jsonl` (dấu `\`) | True | ✅ |
| C4 | `data/eval/../eval/query_manifest_btc.jsonl` | True | ✅ |

**Không bác finding nào của round 5.** R5-01 làm đúng việc của nó.

---

## 4. Finding

### R6-01 · P1 · `/export` ghi gói KHÔNG upload-ready dưới đúng tên bài nộp thật

**Đường đi:** nút export-một-query của UI, **mọi ô để nguyên mặc định** (`require_complete=true`, manifest = file chính thức). Đây là thao tác thường ngày: duyệt xong query nào thì export query đó.

Chạy đúng chuỗi thao tác — export q101, q102, q103 lẻ, rồi export pack 100 query (`transcript.txt` §A):

```
UI1  HTTP 200  upload_ready=FALSE  dir=ui_export_20260811-002133_q101     zip=submission.zip  DO_NOT_UPLOAD.txt=False
UI1  HTTP 200  upload_ready=FALSE  dir=ui_export_20260811-002133_q102     zip=submission.zip  DO_NOT_UPLOAD.txt=False
UI1  HTTP 200  upload_ready=FALSE  dir=ui_export_20260811-002133_q103     zip=submission.zip  DO_NOT_UPLOAD.txt=False
UI2  HTTP 200  upload_ready=TRUE   dir=ui_export_20260811-002133_pack100  zip=submission.zip  DO_NOT_UPLOAD.txt=False
```

Trên đĩa sau đó:

```
ui_export_20260811-002133_pack100   submission.zip   15822B   queries=100   marker=-   uploadable=True
ui_export_20260811-002133_q101      submission.zip     180B   queries=  1   marker=-   uploadable=False
ui_export_20260811-002133_q102      submission.zip     180B   queries=  1   marker=-   uploadable=False
ui_export_20260811-002133_q103      submission.zip     180B   queries=  1   marker=-   uploadable=False
```

Bốn thư mục `ui_export_*`, bốn file tên **`submission.zip`**, **không file nào có marker**, đúng một file được phép nộp. Phân biệt chúng bắt buộc phải mở `export_manifest.json` — chính là thứ mà §20.7/R5-04 lập luận là **không** đi cùng ZIP khi người ta copy nó ra ngoài. Một phiên thi tạo ra hàng chục thư mục như vậy, và cái đúng không nhất thiết là cái mới nhất (export lại một query lẻ sau khi đã pack là chuyện bình thường).

Đối chứng — cùng gói 1 query đó nhưng tick `debug_export` (X2):

```
X2   dir=ui_export_DEBUG_...  zip=submission_DEBUG_DO_NOT_UPLOAD.zip  DO_NOT_UPLOAD.txt=True
```

Nghĩa là dự án **đã coi thuộc tính này là quan trọng** — chỉ gắn nó vào **cờ đầu vào** `debug_export` thay vì gắn vào **phán quyết** `upload_ready`. Người vận hành không bao giờ tick cờ đó trong luồng thường ngày, nên nhánh được bảo vệ đúng là nhánh hiếm dùng nhất.

> **Ghi nhận công bằng:** màn hình UI trung thực — `frontend/src/aic/AicOperatorApp.tsx:963` in đỏ lý do khi `upload_ready=false`, và response API trả đủ trường. Lỗ hổng nằm **hoàn toàn ở tạo tác trên đĩa**, không ở response và không ở giao diện.

**Cách sửa:** đặt tên theo phán quyết, không theo cờ. `manifest_is_official` và `missing` đều tính được **trước** `_new_export_dir` (`backend/api/aic_routes.py:686`); chỉ `validator_valid`/`ranked_valid` là sau — nên cách chắc nhất là ghi ZIP tên tạm rồi `rename()` trong cùng thư mục sau khi có `upload_ready`. `DO_NOT_UPLOAD.txt` phải ghi cho **mọi** gói không upload-ready, không riêng gói debug.

**Acceptance:** export 1/100 query với mọi tham số mặc định → file **không** mang tên `submission.zip` và **có** `DO_NOT_UPLOAD.txt`; X4 (đủ 100) vẫn ra đúng `submission.zip` không marker.

**Test hồi quy còn thiếu:** `tests/test_aic_service_api.py:1032-1052` đã assert bộ tên DEBUG cho nhánh `debug_export`; **không có** assert tương ứng cho nhánh không-debug-không-ready.

---

### R6-02 · P1 · CLI packer y hệt — và đây là lệnh runbook tự viết ra

`transcript.txt` §D:

```
P2   exit=0
     wrote 1 file(s), 3 row(s) -> ...\packs\p2\submission.zip
     verdict: upload_ready=False -> ...\packs\p2\pack_verdict.json
     WARNING: 99 manifest query id(s) have no answers and will produce no file: q102, q103, ...
     WARNING: pack is NOT upload-ready (validator_valid=True coverage_ok=False manifest_is_official=True debug_pack=False)
     files in p2: ['pack_verdict.json', 'submission', 'submission.zip']
```

Đây **không phải cấu hình bịa ra**. `docs/Reports/AIC_Operator_Runbook.md:331-332` dạy đúng lệnh này:

```powershell
.venv\Scripts\python.exe scripts/aic_pack_submission.py $ranked --manifest $manifest `
  --out-dir runs/subset --zip runs/subset/submission.zip --allow-partial
```

kèm cảnh báo `🔴 Không dùng --allow-partial cho bài nộp thật.` — một cảnh báo **trong tài liệu**, trong khi tạo tác nó sinh ra trên đĩa không mang dấu vết nào.

`exit=0` ở đây **không** phải lỗi: `--allow-partial` nghĩa là "tôi cố ý muốn tập con". Lỗi là **tên file**.

**Cách sửa / acceptance:** như R6-01, tại `scripts/aic_pack_submission.py`. Sau khi tính `upload_ready`, nếu false thì đổi tên ZIP đã ghi và in ra tên mới.

---

### R6-03 · P1 · `--debug-pack` không đổi tên ZIP — đúng lỗ R5-04, trên đúng đường R5-01 vừa vá

```
P3   exit=0
     files in p3: ['DO_NOT_UPLOAD.txt', 'pack_verdict.json', 'submission', 'submission.zip']
```

| | `/export` với `debug_export=true` | packer với `--debug-pack` |
|---|---|---|
| thư mục | `ui_export_DEBUG_<stamp>` | tên do `--out-dir`, không đổi |
| ZIP | `submission_DEBUG_DO_NOT_UPLOAD.zip` | **`submission.zip`** |
| sentinel | có | có (chỉ khi có `--zip`, xem R6-04) |

**Gói debug bên CLI được đánh dấu yếu hơn gói debug bên UI** — trong khi luận điểm mở đầu của `backend/aic/official.py` là *"one place the rule lives, so `/export` and the CLI packer can't drift from each other again"*. Luật **danh tính manifest** thì đã dùng chung; luật **đặt tên tạo tác** thì chưa.

**Test hồi quy còn thiếu:** `tests/test_aic_pack_submission.py:220` (`test_debug_pack_writes_but_is_never_upload_ready`) assert `DO_NOT_UPLOAD.txt` tồn tại nhưng **không assert tên ZIP** — vá xong vẫn phải thêm assert đó, không thì lần sau lại lệch.

---

### R6-04 · P2 · `--debug-pack` không kèm `--zip` → không có marker nào

```
P4   exit=0
     wrote 1 file(s), 3 row(s) -> ...\packs\p4\submission
     files in p4: ['pack_verdict.json', 'submission']
```

Sentinel bị chặn sau `if args.debug_pack and args.zip_path:` (`scripts/aic_pack_submission.py:286`). Thư mục `submission/` chứa toàn bộ CSV nằm trần, không dấu vết. Runbook §8 lại đúng là kịch bản người ta tự nén tay thư mục đó khi UI hỏng.

Runbook `:279` viết *"một `DO_NOT_UPLOAD.txt` nằm cạnh ZIP"* — ở trường hợp không có ZIP, câu này không mô tả hành vi nào cả.

**Cách sửa:** ghi sentinel vào `out_dir` khi không có `--zip`.

---

### R6-05 · P2 · `pack_verdict.json` không nằm cạnh ZIP, dù runbook nói hai lần là nằm cạnh

`--out-dir` và thư mục chứa `--zip` là hai tham số độc lập; verdict luôn ghi vào `--out-dir`.

```
P5   exit=0
     wrote 1 file(s), 3 row(s) -> ...\packs\p5_zip\submission.zip
     verdict: upload_ready=False -> ...\packs\p5_dir\pack_verdict.json
     files in p5_dir: ['pack_verdict.json', 'submission']
     files in p5_zip: ['submission.zip']
```

`p5_zip/` — thư mục người vận hành sẽ upload từ đó — chứa **đúng một file**: `submission.zip`, 180 byte, 1/100 query, không upload-ready. Không verdict, không marker, không gì hết.

Runbook `:282` — *"ghi **`pack_verdict.json`** cạnh ZIP"* — và `:405` — *"đọc `pack_verdict.json` cạnh ZIP"*. Ở cấu hình này, lời hướng dẫn trỏ vào một file không tồn tại.

**Cách sửa:** ghi verdict cạnh ZIP khi có `--zip` (giữ thêm bản trong `out_dir` nếu muốn). Sửa **code**, không sửa doc — doc đang mô tả hành vi *đúng hơn* hành vi thật.

---

### R6-06 · P2 · Thông báo 422 bảo người vận hành làm một việc không có tác dụng

```
X3   HTTP 422  dirs_created=0
     detail: require_complete=true needs a manifest_path: ... Give the official manifest,
     or set debug_export=true to export a deliberate debug pack (which can never be upload-ready).
```

X3 **đã** gửi `debug_export=true`. Guard tại `backend/api/aic_routes.py:563` chỉ đọc `request.require_complete and manifest_path is None`, không hề nhìn `debug_export`. Người vận hành làm đúng như thông báo bảo → nhận lại y nguyên thông báo đó. Đường thoát thật là bỏ tick `require_complete`, và câu thông báo không nói.

Không mất an toàn (vẫn 422, không ghi gì), nhưng lúc 2 giờ sáng thì đây là một vòng lặp.

**Cách sửa:** hoặc cho `debug_export` bỏ qua guard này (đúng như câu chữ đang hứa), hoặc sửa câu thành "bỏ tick `require_complete`". Chọn cái nào cũng được, miễn hai thứ khớp nhau.

---

### R6-07 · P3 · `AIC_OFFICIAL_MANIFEST` rỗng biến thư mục repo thành "manifest chính thức"

```
P8   exit=2  env={'AIC_OFFICIAL_MANIFEST': ''}
     ERROR: this pack is not being judged against the official manifest (.../wt_r5, 100 queries):
            got .../data/eval/query_manifest_btc.jsonl with 100 queries. ...
```

`os.environ.get(name, default)` trả `""` khi biến được set rỗng → `Path("")` → `Path(".")` → official path thành **thư mục gốc repo**. Gói 100 query hợp lệ bị từ chối, và thông báo nêu một thư mục ở đúng chỗ lẽ ra là tên file.

Fail-closed nên **không** mất an toàn — nhưng nó làm liệt công cụ đúng ngày thi bằng một thông báo không nói ra nguyên nhân thật. Và ngay trong cùng hàm `load_official_config`, biến `AIC_OFFICIAL_MANIFEST_SHA256` **đã** xử lý đúng ca này (`.strip()`, rỗng = coi như chưa set). Hai biến cạnh nhau, hai quy ước khác nhau.

**Cách sửa:** `source.get(...).strip() or "data/eval/query_manifest_btc.jsonl"`, cho đồng bộ với biến sha.

---

### R6-08 · P3 · Packer không in ra "cây thước" nó vừa dùng

```
P6   exit=0  env={'AIC_OFFICIAL_MANIFEST': '...debug_manifest.jsonl', 'AIC_EXPECTED_QUERIES': '1'}
     wrote 1 file(s), 3 row(s) -> ...\packs\p6\submission.zip
     verdict: upload_ready=True -> ...\packs\p6\pack_verdict.json
```

Gói 1 query đạt `upload_ready=True`, tên `submission.zip`, không marker.

**Đây là hành vi đúng theo thiết kế** — env là cấu hình vận hành, không phải trường của request, và `pack_verdict.json` có ghi `expected_queries: 1`. **Tôi không tính đây là lỗ hổng.** Nhưng có một bất đối xứng đáng nói: `/export` đọc env **lúc import** (đổi thước = phải restart server, ai cũng thấy), packer đọc env **mỗi lần chạy** — nên đúng cái kịch bản mà R5-03 tự nêu ("`AIC_EXPECTED_QUERIES=100` sót trong shell profile") sẽ âm thầm định nghĩa lại "chính thức" cho riêng lệnh đó. Packer hiện không in dòng nào cho biết nó đã dùng manifest/count nào.

**Đề xuất:** in `official ruler: <path> @ <n> queries (sha pin: on/off)` ở mọi lần chạy, kể cả khi pass.

---

### R6-09 · P1 · `encoder_loaded` báo `true` khi không tower nào nằm trong RAM

Finding này tìm được nhờ **đi thật** nửa `/search` của runbook — việc mà bản đầu của chính báo cáo này ghi nhầm là "không chạy được" (xem §6.1).

Chạy đúng lệnh §1 của runbook, sau đó gọi đúng cổng kiểm mà §1 chỉ định:

```
ERROR: arm arm1 unavailable: RuntimeError: Failed to download weights for tag 'openai' ...
ERROR: arm arm2 unavailable: OSError: We couldn't connect to 'https://huggingface.co' ...
ERROR: arm arm3 unavailable: OSError: We couldn't connect to 'https://huggingface.co' ...
INFO:     Application startup complete.

arm1   encoder_loaded=True   corpus_loaded=True   load_error=RuntimeError: Failed to download weights ...
arm2   encoder_loaded=True   corpus_loaded=True   load_error=OSError: We couldn't connect ...
arm3   encoder_loaded=True   corpus_loaded=True   load_error=OSError: We couldn't connect ...
```

**Ba tower chết, `encoder_loaded` báo `true` cả ba.** Nguyên nhân ở `backend/aic/service.py:691`:

```python
"encoder_loaded": (arm.encoder, arm.corpus_dir) in self._encoders,
```

Nó trả lời "đã có **đối tượng** encoder trong cache chưa", không phải "trọng số đã nằm trong RAM chưa". Vì `ClipTextEncoder`/`SiglipTextEncoder` nạp lười (`__init__` đặt `self._model = None`, trọng số chỉ nạp ở `_ensure_loaded`), cái wrapper vẫn vào `self._encoders` rồi mới nạp hỏng — nên cờ bật `true` còn `load_error` cũng có giá trị. Hai trường trong cùng một response nói ngược nhau.

Hai chỗ tiêu thụ nó đều là chỗ nguy hiểm:

1. **Cổng runbook §1** — dòng định nghĩa cổng ghi *"Xác nhận cả ba tower đã nằm sẵn trong RAM | `GET /api/aic/status` | 3/3 `encoder_loaded=true`"*. Trên máy này cổng đó **xanh** trong khi không arm nào chạy được. Câu sau đó ("có bất kỳ `load_error` nào → dừng") cứu được — nhưng chỉ khi người vận hành đọc **cả hai** trường, trong khi dòng định nghĩa cổng chỉ nêu một.
2. **Màn hình UI** — `frontend/src/aic/AicOperatorApp.tsx:489` hiển thị đúng con số đó:
   ```tsx
   {status.arms.filter((a) => a.encoder_loaded).length}/{status.arms.length} towers hot
   ```
   Trên máy này UI sẽ ghi **"3/3 towers hot"**. `load_error` có khai trong `frontend/src/aic/types.ts:141` nhưng **không được render ở đâu cả** — đèn xanh trên một cỗ máy đã chết.

Đây đúng họ lỗi mà dự án lặp lại nhiều vòng: một trường trạng thái trả lời **câu hỏi khác** với câu hỏi mà tên nó đặt ra. Và nó chỉ lộ ra khi có người thực sự đi runbook trên máy chưa có sẵn trọng số — tức đúng tình huống ngày thi ở phòng máy lạ.

**Cách sửa:** `encoder_loaded` phải phản ánh trọng số đã nạp (`enc._model is not None`), hoặc `False` khi `load_error` khác rỗng. UI phải hiện `load_error` — một arm chết là thông tin quan trọng hơn mọi thứ khác trên thanh trạng thái.

**Acceptance:** khởi động với `HF_HUB_OFFLINE=1` và cache trống → `/api/aic/status` báo `encoder_loaded=false` cho cả ba arm, UI ghi `0/3 towers hot` kèm lý do.

**Đo được cả hai phía** (sau khi tải trọng số về, §6.2 — cùng máy, cùng lệnh, cùng cờ offline):

| Trạng thái thật | `encoder_loaded` | `load_error` | arm dùng được |
|---|:--:|:--:|:--:|
| chưa có trọng số | `true` ×3 | có ×3 | **0/3** |
| đã có trọng số | `true` ×3 | rỗng ×3 | **3/3** |

Trường này **đọc `true` ở cả hai** — nó không phân biệt được hai trạng thái đối lập nhau. Đó là định nghĩa của một chỉ báo fail-open, và nó chính là thứ mà cổng runbook §1 lẫn dòng "N/3 towers hot" của UI đang đọc.

**Bằng chứng:** [`runbook_search_half.txt`](../../../runs/t8_acceptance_round6/runbook_search_half.txt) (phía hỏng) và [`runbook_search_half_part2.txt`](../../../runs/t8_acceptance_round6/runbook_search_half_part2.txt) (phía chạy được).

---

### R6-10 · P2 · Repo có **hai** giá trị `HF_HOME` khác nhau, và đặt sai không có triệu chứng nào

| Tài liệu | `HF_HOME` |
|---|---|
| `w1_retrieval_demo_runbook.md:223, 325, 348` | `$PWD\data\model_cache\hf` |
| `AIC_Operator_Runbook.md:43` · `Plan32GB.md:6` · `Plan32GB_Final_Report.md:69` · `tongketfinaltest.md:43, 254` | `D:\hf-cache` |

Đường thứ nhất là cache thời W1, còn lại đúng một model không arm nào dùng. Đường thứ hai là cache thật, 8,1 GB, đủ cả bốn repo. Cả hai đều nằm trong repo, đều là "runbook", và **không có gì cảnh báo khi bạn chọn nhầm**.

Tôi chọn nhầm — và đây là phần đáng chú ý: **chuỗi hậu quả kéo dài ba lượt chạy và một lần tải 5,57 GB, mà không lúc nào có triệu chứng ngoài một dòng log khởi động.**

1. Trỏ `HF_HOME` vào `data/model_cache/hf` → ba arm nạp hỏng.
2. `/api/aic/status` báo `3/3 encoder_loaded=true` (R6-09) → cổng runbook §1 **xanh**, UI ghi "3/3 towers hot".
3. Kết luận "thiếu trọng số", tải 5,57 GB — trong đó 0,55 GB là tower `MultilingualClipTextEncoder` mà **không arm mặc định nào dùng**, vì `make_text_encoder(corpus.embed_space)` (`service.py:260`, nhánh `kind="auto"`) trả về nó cho corpus CLIP, trong khi arm1 khai `encoder="clip"` nên đi nhánh `service.py:262` → `ClipTextEncoder` → `timm/vit_base_patch32_clip_224.openai`. Hai repo khác nhau — có chủ ý, docstring `encoder.py:316` giải thích, nhưng không tài liệu vận hành nào nhắc.
4. Chỉ khi kiểm `D:\hf-cache` mới thấy mọi thứ vốn đã có sẵn.

Một người vận hành ngày thi đi đúng con đường này sẽ mất thời gian tải lại thứ máy đã có, hoặc tệ hơn — nếu không có mạng thì dừng hẳn, trong khi cache đúng nằm cách đó một biến môi trường.

**Cách sửa:**
1. Chốt **một** `HF_HOME` cho đường AIC và ghi rõ ở §1 rằng `w1_retrieval_demo_runbook.md` dùng đường khác cho việc khác.
2. Runbook §1 thêm một bước kiểm cache **trước** khi khởi động: liệt kê repo cần có, so với `$env:HF_HOME`, báo thiếu cái nào — và một lệnh làm đầy cache lặp qua `DEFAULT_ARMS` theo `kind` của từng arm (không theo `embed_space` của corpus), in repo + dung lượng.
3. Sửa R6-09 thì bước 2 trên bớt quan trọng — nhưng bước 1 vẫn cần.

**Đã kiểm đường đúng:** chạy lại nguyên văn lệnh runbook §1 với `HF_HOME="D:\hf-cache"`, offline → `all AIC arms hot`, 0 ERROR, warmup 140 s (cold), peak RSS 4,26 GB, search 3,97 s, và **`snapshot_id` cùng top-5 trùng khít** bản chạy từ cache trên C: — nghĩa là kết quả truy xuất không phụ thuộc vị trí cache.

---

## 5. Tổng hợp

| ID | Sev | Đường | Vấn đề |
|---|:--:|---|---|
| R6-01 | **P1** | `/export` | gói không-ready (không debug) ghi ra `submission.zip`, không marker — luồng UI mặc định |
| R6-02 | **P1** | CLI packer | y hệt, và là lệnh runbook `:331-332` tự dạy |
| R6-03 | **P1** | CLI packer | `--debug-pack` không đổi tên ZIP — lệch R5-04 của `/export` |
| R6-04 | P2 | CLI packer | `--debug-pack` không `--zip` → không sentinel |
| R6-05 | P2 | CLI packer | `pack_verdict.json` không cạnh ZIP, trái runbook `:282`/`:405` |
| R6-06 | P2 | `/export` | 422 hướng dẫn `debug_export=true`, đặt vào vẫn 422 |
| R6-07 | P3 | config | env rỗng → repo root thành "official manifest" |
| R6-08 | P3 | CLI packer | không in ra manifest/count đã dùng |
| R6-09 | **P1** | status/UI | `encoder_loaded=true` khi 3/3 tower nạp hỏng **và** khi 3/3 chạy được — không phân biệt được; UI ghi "3/3 towers hot", `load_error` không render ở đâu |
| R6-10 | P2 | runbook/cache | repo có **hai** `HF_HOME` khác nhau; chọn nhầm thì không có triệu chứng nào ngoài một dòng log, vì `/status` vẫn xanh (R6-09) |

**Chủ đề chung của R6-01…R6-05:** `upload_ready` là một **phán quyết**, nhưng tên tạo tác trên đĩa lại phái sinh từ một **cờ đầu vào**. Vá từng ca một sẽ còn round 7. Luật nên là:

> **ZIP nào không upload-ready thì không được mang tên bài nộp — bất kể vì sao nó không upload-ready.**

Đặt luật đó vào `backend/aic/official.py` (chỗ R5 đã chọn để luật danh tính manifest không lệch giữa hai đường) thì R6-01…R6-05 đóng cùng lúc, và round 7 không phải kiểm lại chuyện này.

---

## 6. Chưa kiểm được

### 6.1 Đính chính bản đầu của chính báo cáo này

Bản đầu (commit `36cb573`) viết: *"Nửa `/search` của runbook — máy này 3,8 GB RAM, không tải nổi so400m — nợ máy 32 GB"*.

**Câu đó sai, và sai theo đúng kiểu mà convention của dự án cấm.** Tôi bê con số "3,8 GB" từ comment của PR #59 vào báo cáo của mình mà không đo — trong khi phần §2 của chính báo cáo này tự hào là đã chạy lại từng con số PR khai thay vì tin. Đo thật:

```
TotalPhysicalMemory : 31.61 GB      (2 x 16 GB)
FreePhysicalMemory  : 12.50 GB      (lúc bắt đầu)
```

Và corpus **đã nạp được** trên máy này: `data/aic_corpus` 177 321 hàng dim 512, `data/aic_corpus_so400m_reshot` 177 321 hàng dim 1152, 873 video. RAM chưa bao giờ là chặn.

**Công bằng với PR #59:** câu "3,8 GB không tải nổi so400m" của họ, xét như một **kết luận về máy của họ**, là đúng — đo trên máy này, service với đủ ba arm hot chiếm **peak RSS 4,26–4,27 GB**, tức máy 3,8 GB thật sự không giữ nổi. Lỗi là của tôi, ở chỗ bê một câu mô tả máy khác sang mô tả máy này mà không đo.

### 6.1b Đính chính lần hai: "thiếu trọng số" cũng sai

Bản `b6e242e` sửa con số RAM nhưng thay nó bằng một kết luận **cũng sai**: *"chặn thật là thiếu trọng số text tower trong cache cục bộ"*.

Trọng số **đã có sẵn trên máy này từ trước**, tại `D:\hf-cache` — 8,1 GB, đủ cả bốn repo:

```
models--timm--vit_base_patch32_clip_224.openai              (arm1)
models--google--siglip2-so400m-patch14-384                  (arm2, arm3)
models--sentence-transformers--clip-ViT-B-32-multilingual-v1
models--vinai--vinai-translate-vi2en-v2
```

Và đó chính là đường dẫn mà **bốn tài liệu** của dự án cùng chỉ định: `AIC_Operator_Runbook.md:43`, `Plan32GB.md:6`, `Plan32GB_Final_Report.md:69`, `tongketfinaltest.md:43`.

Cái sai là **`HF_HOME` tôi đặt**: tôi trỏ nó vào `data/model_cache/hf` vì thấy thư mục đó nằm trong repo, mà không đọc lệnh runbook §1 chỉ định. `data/model_cache/hf` là cache cũ từ thời W1 (`w1_retrieval_demo_runbook.md:223` dùng đúng đường đó), chỉ chứa `CLIP-ViT-L-14`.

Hệ quả: **5,57 GB tôi tải về là thừa hoàn toàn.** Xem R6-10 (đã viết lại) — và lưu ý rằng chuỗi sai này đi qua đúng cái lỗ mà R6-09 mô tả: suốt lúc tôi trỏ sai `HF_HOME`, `/api/aic/status` vẫn báo `3/3 encoder_loaded=true`.

### 6.2 Nửa `/search` — đã chạy được

Chạy lại **đúng lệnh runbook §1, đúng cờ offline**:

```
INFO: all AIC arms hot
INFO:     Application startup complete.

arm1   encoder_loaded=True   corpus_loaded=True   load_error=(none)
arm2   encoder_loaded=True   corpus_loaded=True   load_error=(none)
arm3   encoder_loaded=True   corpus_loaded=True   load_error=(none)
```

Đo hai lần, ở hai vị trí cache khác nhau:

| Đo được | `HF_HOME=D:\hf-cache` (đường tài liệu chốt) | `HF_HOME=…\data\model_cache\hf` |
|---|---|---|
| warmup tới `all AIC arms hot` | **140 s** (OS file cache nguội) | **41 s** (file vừa được đụng) |
| ERROR lúc warmup | **0** | **0** |
| peak RSS, 3 arm hot + 1 search | **4,26 GB** | **4,27 GB** |
| `/api/aic/search`, tiếng Việt, không NMT | **3,97 s** (query đầu, nguội) | **1,22 s** (đã ấm) |
| `snapshot_id` + top-5 | \|— **trùng khít nhau** —\| | |

Runbook §1 ghi ~90 s, nằm giữa hai số — tôi **không** coi đây là sai lệch của tài liệu, vì chưa làm phép so cold-start có kiểm soát.

```
rank  video_id      frame_id   arms                score
   1  L21_V024      17330      arm1,arm2,arm3      0.722222
   2  L21_V030      20385      arm1,arm2,arm3      0.377027
   3  L21_V002      11118      arm1,arm2,arm3      0.376623
   4  L22_V002      29555      arm1                0.333333
   5  L22_V027      13692      arm2,arm3           0.333333
```

Món nợ "nửa `/search` chưa ai đi" — treo từ round 4 — **đóng** ở mặt kỹ thuật. Toàn bộ chạy offline, đúng cấu hình ngày thi, và kết quả truy xuất **không phụ thuộc vị trí cache**.

Bằng chứng: [`runs/t8_acceptance_round6/runbook_search_half_part2.txt`](../../../runs/t8_acceptance_round6/runbook_search_half_part2.txt).

### 6.3 Còn lại

| Hạng mục | Vì sao |
|---|---|
| Upload thật lên portal BTC | chưa có uỷ quyền, và định dạng 2026 chưa được BTC xác nhận |
| Benchmark ML (đo lại 0.5240) | không finding nào đụng retrieval/scoring, nên **không** con số đo nào cần chạy lại — cố ý không chạy |
| Nửa `/search` với **người không viết code** | tôi đi được đường kỹ thuật; việc runbook có dễ theo với người khác hay không thì vẫn cần một người khác đi |

## 7. Ranh giới của lượt nghiệm thu này

Không sửa file nào thuộc PR #59, không commit lên nhánh của PR #59, không merge. Báo cáo và harness nằm trên nhánh riêng `Cuong/pr59-acceptance-round6`. Việc quyết định sửa/không sửa từng finding thuộc về người chủ PR; việc ký duyệt thuộc về Leader (người), không thuộc agent.
