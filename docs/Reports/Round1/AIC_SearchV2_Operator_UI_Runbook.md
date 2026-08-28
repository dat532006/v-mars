# Runbook UI vận hành AIC Search V2 — KIS/Q&A

> **Phạm vi:** vận hành Search V2 trong AIC Operator tại
> `http://localhost:5173/aic`. Search V2 mặc định **OFF**; người vận hành bật theo
> từng lần search. TRAKE không dùng tuyến này và giữ nguyên hành vi hiện tại.
>
> **Nguồn sự thật:** Round Workspace phía server. Trình duyệt chỉ hiển thị và gửi
> thao tác; không tự tính lại RRF, temporal, localization, verifier hoặc thứ tự X3.

## 1. Luật dừng

Dừng Search V2 và chuyển về legacy nếu có một trong các dấu hiệu sau:

- `/api/aic/warmup` trả `success=false` hoặc `errors` không rỗng;
- một trong ba arm không có đồng thời `corpus_loaded=true` và
  `encoder_loaded=true`;
- `status.data.ocr.loaded` khác `true`, hoặc `ocr.load_error` không rỗng;
- đã bật checkbox Search V2 nhưng kết quả không có badge **Search V2 · X3**;
- không có đúng **100 slot**, rank không liên tục từ 1 đến 100, hoặc Video/frame
  bị trống;
- q17 trả `raw_only`, có OCR timeout, hoặc chỉ thành công sau một hot retry;
- UI treo, server crash/OOM, hoặc request không kết thúc.

Không Machine LOCK một kết quả rồi gọi nó là Search V2 nếu badge X3 không xuất
hiện. Trường hợp đó workspace đã fail-safe về legacy: kết quả vẫn dùng được,
nhưng phải được ghi nhận là legacy.

## 2. Khởi động fresh service và prewarm

Mở PowerShell tại gốc repo, xác nhận đúng nhánh và ghi lại HEAD:

```powershell
git branch --show-current    # phải là phase2-plus
git rev-parse HEAD
git status --porcelain=v2 --untracked-files=all
```

Không reset/clean/stash các artifact đang có. Không sửa
`runs/d1/manifest.jsonl` hoặc `runs/d1/queries.jsonl`.

Thiết lập runtime đã dùng trên máy thi hiện tại. `D:\AIC_Authority_Archive` là
read-only:

```powershell
$env:PYTHONUTF8="1"
$env:HF_HOME="D:\hf-cache"
$env:HF_HUB_OFFLINE="1"
$env:TRANSFORMERS_OFFLINE="1"
$env:AIC_WARMUP="0"

$env:AIC_ARM1_CORPUS_ROOT="D:\AIC_Authority_Archive\SearchV2_Phase2B_LockedInputs_2026-08-27\files\data\aic_corpus"
$env:AIC_ARM2_CORPUS_ROOT="D:\AIC_Authority_Archive\SearchV2_Phase2B_LockedInputs_2026-08-27\files\data\aic_corpus_so400m_reshot"
$env:AIC_ARM3_CORPUS_ROOT=$env:AIC_ARM2_CORPUS_ROOT
$env:AIC_ARM1_OBJECTS_INDEX="D:\AIC_Contest_Runtime_Staging_20260828\arm1_objects\objects.jsonl"
$env:AIC_MEDIA_INFO_ROOT="C:\Users\Admin\AppData\Local\Temp\aic_p2b_latency_gov_20260827\recovery\data\media-info-aic25-b1\media-info"

.\.venv\Scripts\python.exe -m uvicorn backend.aic_app:app --host 127.0.0.1 --port 8010
```

`AIC_WARMUP=0` làm lần prewarm bên dưới trở thành bước rõ ràng, đo được và
fail-visible. Trong PowerShell thứ hai, chạy đúng thứ tự:

```powershell
$health = Invoke-RestMethod http://127.0.0.1:8010/api/aic/health
$before = Invoke-RestMethod http://127.0.0.1:8010/api/aic/status

$timer = [Diagnostics.Stopwatch]::StartNew()
$warm = Invoke-RestMethod -Method Post http://127.0.0.1:8010/api/aic/warmup
$timer.Stop()

$status = Invoke-RestMethod http://127.0.0.1:8010/api/aic/status
$warmErrors = @($warm.data.errors.PSObject.Properties)
$badArms = @($status.data.arms | Where-Object {
  -not $_.corpus_loaded -or -not $_.encoder_loaded -or $_.load_error
})

if (-not $health.success) { throw "AIC health failed" }
if (-not $warm.success -or $warmErrors.Count -ne 0) {
  throw "AIC warmup failed: $($warm.data.errors | ConvertTo-Json -Compress)"
}
if ($badArms.Count -ne 0) {
  throw "Visual arm not ready: $($badArms | ConvertTo-Json -Compress)"
}
if (-not $status.data.ocr.loaded -or $status.data.ocr.load_error) {
  throw "OCR not ready: $($status.data.ocr | ConvertTo-Json -Compress)"
}
if ($status.data.media_videos -ne 873) {
  throw "Media authority mismatch: $($status.data.media_videos)/873"
}

"WARMUP PASS in $($timer.ElapsedMilliseconds) ms"
"Visual arms: 3/3; OCR: loaded; media: $($status.data.media_videos)/873"
```

Chỉ mở operator sau khi đoạn kiểm tra in `WARMUP PASS`. Warmup trực tiếp nạp OCR
index mà q17 dùng; nó không chạy một query ẩn.

## 3. Khởi động UI

Trong PowerShell thứ ba, tại gốc repo:

```powershell
npm run dev --prefix frontend
```

Mở `http://localhost:5173/aic`.

Kiểm nhanh:

- footer trỏ tới `http://localhost:8010`;
- không có banner mất kết nối;
- màn **Round** liệt kê được workspace phía server;
- ô tên người vận hành ở header đã được điền trước khi review.

## 4. Tạo Round Workspace và nhập query

1. Ở màn **Round**, bấm **Tạo round mới** hoặc **Mở** một round đang làm.
2. Nhập đúng `Query ID` và chọn đúng loại `KIS` hoặc `QA`.
3. Dán nguyên văn đề BTC vào **BTC source**. Sau khi lưu, đây là lineage bất biến.
4. **Search VI** mặc định bằng BTC source; chỉ sửa nếu có quyết định vận hành rõ ràng.
5. Điền **Search EN** bằng bản tiếng Anh đã được người vận hành chấp nhận. Để trống
   khi không có bản đáng tin; đừng bật live NMT ngầm.
6. Bấm **Lưu vào workspace**.
7. Chọn query trong bảng và chuyển sang màn **Review**.

Mỗi query có state riêng. Chuyển query không được mang ranking, checkbox, approval
hoặc review confirmation của query trước sang query mới.

## 5. Search V2 ON — nhận đúng X3 final slots

Trong màn **Review**:

1. Checkbox **Search V2 · X3 final slots** mặc định không được chọn.
2. Chọn checkbox này cho lần search cần Search V2.
3. Bấm **Search** hoặc **Search lại** và chờ request kết thúc. Không bấm lặp khi nút
   đang active.
4. Chỉ xác nhận Search V2 khi đồng thời thấy:
   - badge **Search V2 · X3** cạnh state của query;
   - nút **Machine LOCK · 100 slot**;
   - bảng có rank 1 → 100 theo đúng thứ tự nhận về;
   - mỗi dòng có Video/frame chính thức, ví dụ `L22_V008 / 7887`;
   - không có banner lỗi hoặc fallback.

Thứ tự đang thấy là thứ tự máy cuối cùng của X3. Không sort theo score,
`video_id`, `frame_idx` hoặc legacy rank. UI chỉ được phép đổi thứ tự sau Machine
LOCK bằng một thao tác người rõ ràng.

## 6. Search V2 OFF — rollback legacy

Khi cần quay về baseline:

1. Nếu query chưa LOCK, bỏ chọn **Search V2 · X3 final slots**.
2. Bấm **Search lại**.
3. Kết quả đúng phải:
   - không còn badge **Search V2 · X3**;
   - vẫn có 100 slot;
   - `machine_result_source` phía workspace là `legacy`;
   - thứ tự bằng legacy trước khi bật Search V2.

Nếu query đã Machine LOCK, không thể search đè. **Discard lock** là hành động có
mất dữ liệu review: nó xoá machine ranking, reorder, exclude, approval, Q&A
confirmation và review confirmation của query đó. Chỉ bấm khi thực sự muốn làm
lại từ đầu và đã đọc hộp xác nhận.

## 7. Machine LOCK và thao tác người

Sau khi đã xác minh badge X3 + 100 slot, bấm **Machine LOCK · 100 slot**. LOCK chỉ
đóng băng machine ranking; nó không tự REVIEWED, không tự thêm pack, không freeze
và không upload.

Các thao tác review hiện hành:

| Thao tác | Chuột / phím |
|---|---|
| Chọn dòng | click dòng, hoặc `j` / `k`, `↓` / `↑` |
| Đưa lên rank 1 | `t` |
| Nhích một hạng | `Shift+↑` / `Shift+↓` |
| Chuyển thẳng tới rank | click dòng, nhập rank ở ô rank, nhấn `Enter` |
| Loại / khôi phục | nút **loại/khôi phục** hoặc `x` |
| Duyệt frame máy M | `a` |
| Nhận centring suggestion S | `s` |
| Rút approval | `u` |
| Đầu / cuối danh sách | `g` / `G` |
| Query trước / sau | `[` / `]` |
| Mở bảng phím | `?` |

Reorder và exclude phải xuất hiện ngay trong workspace, đồng thời tạo dòng ở màn
**Sổ**. Không sửa gì vẫn có thể bấm **Đánh dấu REVIEWED** nếu người vận hành đã
thực sự kiểm kết quả.

Trình tự kết thúc một KIS:

1. kiểm tra hoặc chỉnh ranking;
2. xử lý va chạm nếu có;
3. bấm **Đánh dấu REVIEWED**;
4. bấm **+ Thêm vào pack**.

Với Q&A, chốt frame rank 1, nhập đáp án và xác nhận cặp
`(video_id, frame_id)` trước khi đánh dấu REVIEWED. Nếu rank 1 hoặc đáp án đổi,
phải xác nhận lại.

## 8. Smoke bắt buộc trước contest

Trên một fresh service đã warmup, chạy đúng thứ tự:

1. q12, Search V2 OFF — 100 legacy slot;
2. q12, Search V2 ON — badge X3, 100 slot;
3. q12, Search V2 OFF — thứ tự legacy quay lại;
4. q17, Search V2 ON — đây phải là query OCR đầu tiên sau warmup;
5. q22, Search V2 ON — `partial` do ASR unavailable là hợp lệ, vẫn phải có 100 X3 slot;
6. q24, Search V2 ON — `complete`, 100 X3 slot;
7. một KIS nhập hoàn toàn qua UI — Search V2 ON, LOCK, reorder, exclude/restore.

q17 chỉ PASS nếu request đầu tiên có OCR call, `timeouts=0`, không `raw_only`,
không fallback và workspace nhận đủ 100 X3 slot. Một hot retry thành công không
được dùng để thay cho cổng này.

## 9. Bảng cứu hộ

| Dấu hiệu | Hành động |
|---|---|
| `/health` fail | kiểm PID/port 8010; chưa mở UI search |
| Warmup có `errors.ocr` | dừng Search V2; đọc `ocr.load_error`; không dùng hot retry để tuyên bố ready |
| Một visual arm chưa hot | dừng; sửa đúng corpus/cache của arm đó rồi khởi động fresh service |
| Checkbox ON nhưng không có badge X3 | kết quả là legacy fallback; dùng như legacy hoặc sửa lỗi rồi search lại trước LOCK |
| Có badge X3 nhưng không đủ 100 slot | không LOCK; ghi lỗi và chuyển OFF |
| q17 `raw_only` hoặc timeout | dừng Search V2; quay OFF cho operator cho tới khi fresh warmup + first q17 PASS |
| Search bị khoá | query đã Machine LOCK; chỉ **Discard lock** nếu chấp nhận mất toàn bộ review của query |
| Reorder/exclude không giữ sau reload | dừng; workspace server không persist đúng, không tiếp tục review |
| TRAKE không thấy checkbox Search V2 | đúng thiết kế; TRAKE không được mở rộng trong tuyến này |

## 10. Checklist một trang

- [ ] Nhánh `phase2-plus`; HEAD đã được ghi lại.
- [ ] Fresh service; `/health` PASS.
- [ ] `/warmup`: `success=true`, `errors={}`.
- [ ] arm1/arm2/arm3: corpus + encoder hot, không `load_error`.
- [ ] OCR: `loaded=true`, không `load_error`.
- [ ] Media authority: 873/873.
- [ ] UI kết nối backend và mở đúng Round Workspace.
- [ ] Search V2 mặc định OFF.
- [ ] ON chỉ được công nhận khi có badge **Search V2 · X3** + 100 slot.
- [ ] Video/frame chính thức được giữ nguyên.
- [ ] OFF quay lại legacy, không còn badge X3.
- [ ] q17 đầu tiên sau warmup: OCR không timeout, không raw-only.
- [ ] LOCK xong vẫn reorder/exclude/restore được và reload không mất.
- [ ] Không tự REVIEWED, không tự pack, không freeze/upload ngoài quyết định người.
