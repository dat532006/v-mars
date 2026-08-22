# Soi mắt 24 câu — sổ tay người duyệt, đêm thi 21/8/2026

> Soạn sáng 21/8/2026. Mọi cơ chế dưới đây đọc thẳng từ code trong repo hôm nay;
> chỗ nào là suy đoán hoặc chưa đo thì ghi rõ `[SUY ĐOÁN]`.
>
> Sổ tay **máy** (lệnh, cổng, thời gian) là [`AIC_Operator_Runbook.md`](AIC_Operator_Runbook.md).
> File này là sổ tay **mắt**: nhìn cái gì, nhìn theo thứ tự nào, khi nào được kết luận,
> và mỗi cú kéo đáng bao nhiêu điểm.
> Nền: [`BanGiao_SauThuNghiem_21_8_2026.md`](BanGiao_SauThuNghiem_21_8_2026.md) §3.2.
>
> **Bản 21/8 chiều: viết cho HAI người duyệt** — một người và một Claude ngồi cùng máy.
> §A chia việc, §B là khối dán để Claude vào ca. Các mục 0–13 giữ nguyên số cũ; chỗ nào
> có làn máy thì có khối **`▸ Làn Claude`** ngay dưới.

---

## A. Hai làn — ai làm gì, và vì sao chia như vậy

Đêm nay có hai người duyệt với hai bộ giác quan khác nhau. Chia việc theo **chỗ mỗi bên
mạnh hơn hẳn bên kia**, không chia theo "ai rảnh".

| Việc | Ai | Vì sao |
|---|---|---|
| Đọc **chữ** trong khung hình (băng-rôn, lower-third, phụ đề, logo đài) | **Claude** | Đây là chỗ CLIP/SigLIP mù nhất, và ~7/24 câu + **3/3 Q&A** bấu vào chữ (§5). Claude đọc 20 ô một lần bằng một tấm sheet |
| **Nghe** — bấm `o`, nghe lời dẫn 10 giây | **Người, độc quyền** | Không kênh nào trong hệ thống đọc audio, **Claude cũng nằm trong "hệ thống" đó**. Đây là mẹo chốt video mạnh nhất còn lại (§5) |
| Phân biệt **đang trao** vs **đã trao xong** | **Người** chốt, Claude dựng bằng chứng | Claude chỉ thấy ảnh tĩnh; nó bù bằng contact sheet 30 khung trong 1 ảnh (§7), nhưng lời chốt cuối là của người |
| Bấm phím `t` `a` `x` `o` trong UI | **Người, độc quyền** | Một cú `t` của người là 0,2 giây; lái trình duyệt của Claude là ~15 giây. **Claude không mở UI, không bấm gì** |
| Đếm người, màu áo, trong/ngoài, chi tiết hiếm | Claude (tin cậy trung bình) → người xác nhận | Khách quan, kiểm được; nhưng ảnh nén nhỏ dễ nhầm |
| Viết lại truy vấn, nhất là **ô tiếng Anh** | **Claude** | §6 nấc 4. Xem §3 19g32: 24 câu đều **không có** `query_en` |
| Chạy CLI: import, probe, 3 arm, fuse, diagnostics, pack, validate | **Claude** | Máy làm việc của máy; người đừng rời UI |
| Bẫy F4 (đáp án lệch frame), `n_events`, `official ruler:`, sha256 | **Claude, bằng script** | Bẫy im lặng thì kiểm bằng mắt là hỏng — §8, §12 |
| **Chốt cuối mỗi câu, và bấm nộp** | **Người** | Claude khuyến nghị, người quyết. Không có ngoại lệ |

### Ba việc Claude **không** làm được — và cái bù cho từng cái

1. **Nghe.** Không xem/nghe YouTube được ⇒ bước `[4]` trong cây quyết định §6 là của người.
   Bù (yếu hơn, nhưng miễn phí): mỗi tấm sheet kèm file `.json` có `title` + `publish_date`
   của **từng video ứng viên** lấy từ `media-info`. Tin tức Việt Nam đặt tên bản tin theo
   ngày và chương trình — đủ để loại nhanh, **không đủ để chốt**.
2. **Chuyển động.** Chỉ thấy khung tĩnh. Bù: `aic_contact_sheet.py --center-frame … --radius …`
   trả **một** ảnh 30 khung liên tiếp có in sẵn `frame_idx` (§7) — một lần đọc ảnh thay vì
   mười. Vẫn không thay được mắt người về động tác.
3. **Bấm phím trong UI.** Đứng ngoài hoàn toàn.

### Hai làn gặp nhau ở **file**, không ở màn hình

Đây là luật quan trọng nhất của tối nay. Claude không nhìn được UI, người không nhìn được
stdout. Cả hai chỉ tin những gì nằm trong `runs/`:

| File | Ai ghi | Ai đọc | Nội dung |
|---|---|---|---|
| `runs/d1/queries_q.jsonl` | Claude (19g32) | 3 arm | thêm `query_en`, **giữ nguyên `query_vi`** |
| `runs/d1/fused.csv` | máy (19g40) | cả hai | thứ tự máy, 100 slot/câu |
| `runs/d1/sheets/qN.jpg` + `qN.json` | Claude | Claude | 20 ô ảnh + chỉ mục rank/video/n/frame/title |
| `runs/d1/notes.md` | Claude | **người** | mỗi câu 1 dòng: kết luận + độ chắc + căn cứ |
| `runs/d1/qa_lock.tsv` | Claude ghi theo lời người | script §8 | `query_id · video · frame · đáp án` lúc gõ |
| `runs/ui_export_*/reviewed_ranked.csv` | UI (người bấm) | Claude | thứ tự người duyệt — đầu vào mọi kiểm tra |

Người **không** đọc `sheets/`. Claude **không** ghi vào `runs/ui_export_*/`.

### Ngân sách của làn máy

* **≤3 lần đọc ảnh cho mỗi câu ở vòng 1** (1 tấm sheet top-20 + tối đa 2 lần phóng to).
  Vượt ngân sách là Claude chậm hơn người, tức là chia việc sai.
* Sheet để **triage** (câu nào, video nào): `--top 20 --cols 5`.
  Sheet để **đọc chữ**: `--top 6 --cols 3 --tile-width 640` — chữ lower-third ở ô 360 px
  thường không đọc nổi; ô 640 px thì đọc được `[SUY ĐOÁN]`, chưa đo trên ảnh BTC thật.
* Không đọc được thì ghi **"không đọc được"**. Đoán chữ mờ là cách nhanh nhất để làn máy
  phá một câu đang đúng.

### Công cụ mới, làm chiều 21/8: `scripts/aic_rank_sheet.py`

Ghép **top-K của một câu** thành một tấm ảnh, mỗi ô in `r03 L21_V024 n120 f14189`, kèm
file JSON có `title`/`youtube_url`/`pts_time` từng ô. Đây là thứ biến "Claude đọc chữ"
từ 20 lần đọc ảnh thành 1 lần.

```powershell
.venv\Scripts\python.exe scripts\aic_rank_sheet.py runs\d1\fused.csv --query q5 `
  --top 20 --cols 5 -o runs\d1\sheets\q5.jpg --json-out runs\d1\sheets\q5.json
```

Ô nào không có ảnh trên máy này thì **vẫn chiếm một ô**, in `MISSING`, và tên nó nằm
trong `missing_images` — sheet không bao giờ âm thầm bỏ hạng. Frame do dải phim giải mã
(không phải keyframe BTC) hiện dấu `~` trước `n`: ảnh đang xem là keyframe **gần nhất**,
không phải đúng khung đã chọn.

🔴 **Chưa từng chạy trên ảnh keyframe thật.** Máy soạn sổ tay này không có ổ keyframe;
10 test đơn vị xanh và một lần chạy end-to-end bằng ảnh giả (`runs/a1_rehearsal/fused.csv`,
map-keyframes thật 873 video) là tất cả bằng chứng đang có. **19g20 chạy thử đúng một câu**
trước khi giao việc cho nó; hỏng thì làn máy lùi về `curl` từng keyframe, chậm hơn chứ
không tắc.

---

## B. Khối dán cho Claude lúc 19g25

Dán nguyên khối này vào Claude trên máy thi (nó chưa từng đọc hội thoại nào của hôm nay):

```text
Bạn là LÀN MÁY của đội trong đêm thi AIC 21/8. Người ngồi cạnh giữ UI và chốt mọi câu.
Đọc docs/Reports/SoiMat_24Cau_Dem_21_8_2026.md — §A (chia việc) rồi §3 (đồng hồ). Sau đó
làm đúng việc của làn máy trong §3, không hỏi lại từng bước.

Luật cứng:
1. Không mở UI, không lái trình duyệt, không bấm phím thay người.
2. Không sửa bất cứ file nào trong runs/ui_export_*/ và không tự nộp bài.
3. Mỗi câu ghi đúng 1 dòng vào runs/d1/notes.md:
   qN · VIDEO=<id hoặc ?> · CHẮC=cao|vừa|thấp · CĂN CỨ=<thứ NHÌN THẤY trên ô nào>
   · ĐỀ NGHỊ=<hành động cho người: gom slot / viết lại / bỏ qua>
4. Chỉ nói cái nhìn thấy. Chữ mờ thì ghi "không đọc được" — cấm đoán.
5. Ngân sách vòng 1: 3 lần đọc ảnh mỗi câu. Quá 3 phút một câu thì ghi TREO, đi tiếp.
6. Mọi kết luận về audio, về động tác đang diễn ra, và mọi quyết định nộp: của người.
```

---

## 0. 🔴 Một cổng phải mở TRƯỚC 19g30, nếu không công soi mắt không ra khỏi trình duyệt

**Phát hiện hôm nay, chưa tài liệu nào trong repo ghi:** đường xuất của UI **không
chạy được với id kiểu 2026**.

```
py -c "from backend.aic.submission import official_filename; official_filename('query-p1-5-kis','kis')"
-> ValueError: query_id 'query-p1-5-kis' has no official query number
```

`QUERY_ID_RE` (`backend/aic/submission.py:151`) chỉ nhận `chữ + số` (`q5`, `140`).
`aic_import_btc_package.py` đặt `query_id` **bằng đúng stem file BTC**
(`query-p1-5-kis`) → `official_filename` ném lỗi → `/api/aic/export` bắt lại và trả
**HTTP 422**.

Nặng hơn: trong `backend/api/aic_routes.py:895-896`, bản official được ghi **trước**
`export_answers_aic_ranked_csv`. Lỗi ném ở dòng 895 ⇒ **không `reviewed_ranked.csv`
nào được ghi ra**. Toàn bộ thứ tự người duyệt nằm lại trong `localStorage`, không có
đường nào ra file.

Nghĩa là: soi cả 24 câu, bấm `a` cả 24 lần, bấm **Assemble all** → 422 → mất sạch buổi tối.

### Hai lối, chọn một, xong trước 19g30

**Lối A — không đụng code, ~5 phút.** Cho UI một manifest id ngắn, rồi đóng gói cuối
bằng CLI với tên thật của BTC.

```powershell
# 1) import gói BTC như bình thường (đây là bản gốc, giữ nguyên)
.venv\Scripts\python.exe scripts\aic_import_btc_package.py <thư mục gói BTC> `
  --out-queries runs\d1\queries.jsonl --out-manifest runs\d1\manifest.jsonl
```

```python
# 2) runs/d1/shorten_ids.py — bản sao id ngắn cho UI: query-p1-5-kis -> q5
import json, pathlib, re

src = pathlib.Path("runs/d1")
for name in ("queries", "manifest"):
    rows = [
        json.loads(line)
        for line in (src / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    for row in rows:
        key = "id" if "id" in row else "query_id"
        m = re.search(r"-(\d+)-(kis|qa|trake)$", row[key])
        if m is None:
            raise SystemExit(f"id không đọc được số: {row[key]!r}")
        row[key] = "q" + m.group(1)
    (src / f"{name}_q.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
        encoding="utf-8",
    )
    print(name, "->", len(rows), "câu")
```

```powershell
# 3) thước đo chính thức trỏ vào bản id ngắn (runbook §2.0)
$env:AIC_OFFICIAL_MANIFEST="runs\d1\manifest_q.jsonl"
$env:AIC_EXPECTED_QUERIES="24"     # đếm thật số dòng, đừng gõ theo trí nhớ
```

Đóng gói cuối **bắt buộc** đi qua CLI để lấy đúng tên file BTC:

```powershell
.venv\Scripts\python.exe scripts\aic_pack_submission.py runs\<export>\reviewed_ranked.csv `
  --manifest runs\d1\manifest_q.jsonl --query-files <thư mục gói BTC> `
  --out-dir runs\d1\pack --zip runs\d1\pack.zip
```

Vì sao ghép được: `load_btc_query_files` biến `query-p1-5-kis.txt` →
`query-p1-5-kis.csv`; `LENIENT_NAME_RE` đọc ra `("5","kis")`; `query_number("q5")` =
`"5"` → khớp (`scripts/aic_pack_submission.py:113-175`).
**ZIP do UI đẻ ra thì vứt** — tên trong đó là `query-5-kis.csv`, sai.

**Lối B — đã vá (21/8), trước hạn 28/8.** `/api/aic/export` giờ đọc biến môi trường
`AIC_BTC_QUERY_FILES` (`backend/api/aic_routes.py`, hằng `BTC_QUERY_FILES_DIR`): trỏ nó
vào thư mục gói đề BTC thật, route tự gọi `btc_filenames(...)` và truyền vào tham số
`filenames:` sẵn có của `export_answers_aic_official` — UI xuất thẳng ra
`query-p1-5-kis.csv`, không cần đi vòng qua CLI hay đổi id nữa. Trình duyệt tự vẫn dùng
id thật (`query-p1-5-kis`), không phải bản rút gọn `q5`.

Hai chỗ đi kèm cũng phải sửa mới an toàn, cả hai đã vá:

* **Gate ở edge** (`AicExportQuery._canonical_query_id`, `backend/api/aic_models.py`) trước
  đây dùng đúng `QUERY_ID_RE` hẹp — chặn luôn `query-p1-5-kis` trước khi route kịp chạy.
  Đổi sang `SAFE_QUERY_ID_RE` (chữ/số/`-`/`_`, không `.`/`/`/khoảng trắng) — vẫn chặn các
  payload path-traversal cũ (`"../../pwned"`, `"q104 "`), chỉ mở đúng phần cần cho id 2026.
* **`export_manifest.json`** từng gọi `official_filename()` để ghi tên file vào sidecar,
  bỏ qua `filenames:` — sẽ ghi sai tên (`query-5-kis.csv`) dù CSV thật đã đúng tên BTC.
  Đã sửa để đọc đúng tên đã dùng.

Test: [tests/test_aic_service_api.py](../../tests/test_aic_service_api.py) —
`test_export_rejects_a_2026_query_id_without_btc_query_files` (khoá lại lỗi gốc khi
**chưa** bật biến) và `test_export_uses_btc_shipped_filenames_when_configured` (xác nhận
đã bật thì ra đúng tên, `upload_ready: true`). `test_export_rejects_a_query_id_with_no_official_form`
(test cũ, R07) vẫn xanh — path-traversal vẫn bị chặn trước mkdir.

**Bật tối nay (tuỳ chọn):**

```powershell
$env:AIC_BTC_QUERY_FILES = "<thư mục gói BTC thật>"   # cùng thư mục dùng cho Lối A
```

Không bắt buộc — **Lối A vẫn chạy y nguyên**, không cần đổi thói quen tối nay nếu đã quen
tay với nó. B chỉ tắt hẳn nhu cầu bước `shorten_ids.py` + đóng gói qua CLI ở cuối; ai
muốn UI xuất thẳng ra ZIP nộp được thì bật biến này trước khi mở `/aic`.

---

## 1. Kinh tế học của việc soi — biết trước mỗi cú kéo đáng bao nhiêu

`RANK_THRESHOLDS = (1, 5, 20, 50, 100)`, điểm câu = trung bình `R@k` trên 5 mốc
(`backend/aic/scoring.py:34, 268-279`). Đúng 5 mốc ⇒ **mỗi mốc = 0,2 điểm** — khớp với
chuyện mọi điểm trên bảng xếp hạng đều là bội của 0,2.

| Đáp án đúng nằm ở hạng | Điểm câu đó |
|---|---:|
| 1 | **1,0** |
| 2 – 5 | 0,8 |
| 6 – 20 | 0,6 |
| 21 – 50 | 0,4 |
| 51 – 100 | 0,2 |
| ngoài 100 | **0** |

**Giá của từng cú kéo — soi theo đúng thứ tự này:**

| Ưu tiên | Tình huống | Được | Ghi chú |
|---|---|---:|---|
| 1 | Đáp án **ngoài 100** → kéo vào bất kỳ đâu | +0,2 … +1,0 | Chỉ sửa được bằng **viết lại truy vấn**, không sửa được bằng kéo thả |
| 2 | Hạng 21–100 → lên hạng 1 | +0,6 … +0,8 | Rẻ: một phím `t` |
| 3 | Hạng 6–20 → lên hạng 1 | +0,4 | Rẻ nhất trên mỗi giây bỏ ra |
| 4 | Đúng video, sai khoảnh khắc | +0,2 … +1,0 | Dải phim `load ±2s`, xem §7 |
| 5 | Đảo thứ tự **trong top-5** | **−0,2 / 0 / +0,2** | **Cược hai chiều** — đẩy một đáp án đúng từ hạng 1 xuống 2 là mất 0,2. Làm sau cùng, chỉ khi đã nhìn tận mắt |

**Ba loại câu, ba luật điểm khác nhau** (`backend/aic/scoring.py:218-252`):

* **KIS** — đúng video **và** frame trong khoảng GT thì 1,0, còn lại 0. Không có điểm lẻ.
* **Q&A** — cần **cả ba**: đúng video, frame trong khoảng, **và chuỗi đáp án khớp**.
  Đáp án chữ sai ⇒ cả 100 slot đều 0. Với 3 câu Q&A, **gõ đúng chữ đáng hơn mọi cú kéo hạng**.
* **TRAKE** — sai video là 0 ngay; đúng video thì ăn **tỉ lệ** `số event trúng / n_events`,
  khớp theo **thứ tự** (event j dùng frame j). Nên: dồn sức chốt **video** trước, mỗi
  event trúng thêm là điểm thật, không cần trúng hết.

**Số của chính đội:** vòng thử nghiệm soi tay **3/24 câu → +0,8 điểm**. Nếu 21 câu còn
lại có cùng suất thì là +5,6 — **đây là ngoại suy, không phải số đo** `[SUY ĐOÁN]`.
Nhưng cả hai đầu của phép ngoại suy đều nói cùng một điều: **thời gian bỏ vào mắt đáng
hơn thời gian bỏ vào mô hình.**

**Làn máy mua điểm ở đâu trong bảng trên:** ưu tiên 1 (đáp án ngoài 100) là chỗ duy nhất
kéo thả không cứu được, và nó chỉ chữa bằng **viết lại truy vấn** — việc Claude làm nhanh
hơn người nhiều lần (§6, và `query_en` ở §3). Ưu tiên 2–3 thì máy **chỉ tay**, người bấm
`t`. Ưu tiên 5 (đảo trong top-5) là cược hai chiều: **làn máy không được đề nghị**, vì nó
không có `o` để tự kiểm, mà một cú sai ở đây là −0,2 thật.

---

## 2. T-2h — dựng bàn soi. Thiếu bước này là soi mù

```powershell
$env:AIC_KEYFRAME_DIR = "D:/aic_keyframes/keyframes"   # 873/873 thư mục
$env:AIC_VIDEO_DIR    = "D:/AIC_Videos/videos"         # 873 mp4, 77,3 GiB
$env:PYTHONUTF8       = "1"
.venv\Scripts\python.exe scripts\aic_env_check.py       # phải exit 0
```

Thiếu `AIC_KEYFRAME_DIR` là **không có ảnh nào cả** — đúng lỗi cấu hình đã làm hỏng
buổi diễn tập 18/8 (F1). Kiểm bằng mắt, một lệnh:

```powershell
curl.exe -I http://localhost:8010/api/aic/keyframe/L21_V001/7    # 200 image/jpeg = có ảnh
```

`404` ⇒ **dừng lại sửa ngay**, đừng bắt đầu soi. Duyệt bằng link YouTube là đường lùi,
chậm hơn nhiều lần.

Dọn máy (có số đỡ lưng: ~1 s/câu — `B5_latency_1p9x_diagnosis.md`): tắt screensaver,
Zalo, Chrome thừa; chạy `scripts\aic_cpu_sentinel.ps1` ở cửa sổ riêng.

Bàn làm việc nên có **hai cửa sổ**: trái = UI `/aic`, phải = file đề gốc (24 file `.txt`).
Không nhớ đề trong đầu — đọc lại từng chữ mỗi lần.

**▸ Làn Claude — bàn riêng, dựng lúc 19g20, ba lệnh:**

```powershell
mkdir runs\d1\sheets -Force
New-Item runs\d1\notes.md -ItemType File -Force | Out-Null
# chạy thử sheet trên gói cũ để biết công cụ có sống trên MÁY NÀY không
.venv\Scripts\python.exe scripts\aic_rank_sheet.py runs\a1_rehearsal\fused.csv --query q1 `
  --top 10 --cols 5 -o runs\d1\sheets\_smoke.jpg
```

Cổng kiểm của làn máy: `_smoke.jpg` mở ra thấy ảnh thật và `missing_images` rỗng. Còn
`MISSING` khắp nơi ⇒ `AIC_KEYFRAME_DIR` sai — **cùng một lỗi F1** đã làm hỏng 18/8, chỉ
khác là lần này nó lộ ra ở sheet trước khi lộ ra trên UI.

Claude cũng phải tự kiểm đúng thứ người kiểm bằng mắt:

```powershell
curl.exe -s -o NUL -w "%{http_code} %{content_type}`n" http://localhost:8010/api/aic/keyframe/L21_V001/7
```

---

## 3. Đồng hồ đêm nay — 3 lượt, lượt cuối đè tất cả

Độ dài cửa sổ 2026 **chưa biết** (2025 lượt 1 là 4 giờ). Kế hoạch dưới giả định **3 giờ**
và tự co lại được.

| Giờ | NGƯỜI — UI, tai, tay | CLAUDE — CLI, chữ, kiểm | Cổng |
|---|---|---|---|
| 19g20 | dựng bàn §2, mở 2 cửa sổ | dựng bàn máy §2, chạy `_smoke.jpg` | `aic_env_check` exit 0 · sheet có ảnh thật |
| 19g30 | nhận gói; **gửi ngay 2 câu hỏi BTC** (§13) | `aic_import_btc_package.py` → (Lối A: `shorten_ids.py`; Lối B: đặt `AIC_BTC_QUERY_FILES`) → đếm dòng thật → đặt `AIC_EXPECTED_QUERIES` | số câu đếm được, không gõ theo trí nhớ |
| 19g31 | đọc lướt 24 đề, gắn nhãn mỗi câu: **CHỮ / ĐỘNG / TIẾNG / ĐẾM** (§6) | — | bảng nhãn đọc to cho Claude nghe |
| **19g32** | tiếp tục đọc đề, viết 3 predicate cho 6 câu đầu | **điền `query_en` cho cả 24 câu** — xem khối dưới | `add_en.py` in đủ 24, không thiếu câu nào |
| 19g35 | — | `aic_entity_probe.py <gói>` — câu nào metadata đã chỉ đúng video thì xử trong vài giây | |
| 19g40 | ngồi trước UI, chờ fuse xong | 3 arm → `aic_fuse --diversify` → `aic_slot_diagnostics` → `aic_center_in_shot --max-rank 5` | ~2–5 phút cho 24 câu |
| 19g47 | — | **dựng cả 24 sheet trong một vòng lặp**, rồi bắt đầu đọc từ câu 1 | 24 file trong `runs\d1\sheets\` |
| **19g55** | **NỘP LƯỢT 1 — bản an toàn, chưa soi** | kiểm §12 phần máy trước khi người bấm | `upload_ready: true` |
| 19g55–21g25 | **vòng soi chính**, đi theo `notes.md`; `o` + động tác là việc của người | **đi trước người 3–4 câu**, mỗi câu 1 dòng notes | 24 câu × ~3,5 phút |
| 21g25 | bấm Assemble → **NỘP LƯỢT 2** | chạy toàn bộ kiểm §12 trên `reviewed_ranked.csv` mới | |
| 21g25–22g10 | câu TREO + 3 Q&A + 3 TRAKE | dựng sheet `--top 6 --cols 3` cho câu treo; giữ `qa_lock.tsv` | |
| 22g10 | Pack cuối → **NỘP LƯỢT 3** | kiểm lần cuối, **báo rõ mục nào chưa kiểm được** | |
| **T−15 phút** | **Đóng băng. Không sửa gì nữa.** | dừng ghi file, chỉ đọc | |

**Vì sao Claude đi trước, không đi cùng:** người mất ~3,5 phút một câu, Claude mất ~1 phút
dựng + đọc một sheet. Đi cùng thì hai làn chờ nhau; đi trước 3–4 câu thì người mở câu nào
cũng đã có sẵn một dòng "video nào, vì thấy gì trên ô nào". Nếu Claude đuổi kịp người thì
nó **quay lại xây bằng chứng cho câu TREO**, không ngồi không.

### 19g32 — việc đáng giá nhất của làn máy trong cả tối: điền `query_en`

Đo lúc soạn bản này trên chính gói 24 câu đang có (`runs/d1/queries.jsonl`):
**0/24 dòng có `query_en`.** `aic_import_btc_package.py` chỉ ghi `query_vi` — nó cố tình
không dịch.

Hậu quả nằm ở `DEFAULT_ARMS` (`backend/aic/service.py:426`): arm1 (`CLIP + objects`) và
arm2 (`SigLIP2-so400m`) đều khai `query_source="en"`. Câu nào không có tiếng Anh thì **hai
arm đó bị bỏ qua cho riêng câu ấy**, kèm `skipped_reason: "no English text available"`
(`service.py:832`) — chỉ còn arm3 (VI thuần) trả lời một mình. Bảng suy giảm của runbook
§8 đặt giá cho tình huống đó: **≈0.3420 thay vì 0.5240**.

Nghĩa là: gõ tiếng Anh không phải làm đẹp truy vấn, nó là **bật lại 2 trong 3 arm**.
Và nó là việc Claude làm nhanh hơn người rất nhiều.

```python
# runs/d1/add_en.py — Claude điền, người liếc lại vài câu.
# Lối A: chạy SAU shorten_ids.py, khoá là id ngắn "q1".
# Lối B: chạy trên queries.jsonl, khoá là id thật "query-p1-1-kis".
import json, pathlib

EN = {
    "q1": "four astronauts in black suits standing before a private rocket launch",
    # ... đủ 24 câu, không được thiếu câu nào
}

p = pathlib.Path("runs/d1/queries_q.jsonl")   # Lối B: "runs/d1/queries.jsonl"
rows = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
missing = [r["id"] for r in rows if not EN.get(r["id"], "").strip()]
if missing:                      # thiếu một câu = câu đó âm thầm rơi về VI thuần
    raise SystemExit(f"chưa có tiếng Anh cho: {missing}")
for r in rows:
    r["query_en"] = EN[r["id"]]  # query_vi giữ NGUYÊN VĂN
p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
print("đã điền EN cho", len(rows), "câu")
```

Bốn luật khi viết, đúng thứ tự quan trọng:

1. **Không đụng `query_vi`.** Nó nuôi kênh lexical/BM25 và `aic_entity_probe` — tên riêng,
   địa danh nằm ở đó. Sửa nó là bóp kênh entity, đúng cái đã đo là đang yếu.
2. **Câu đầu của bản tiếng Anh phải là cảnh chính.** Mọi tower cắt đuôi: 80/100 câu BTC
   vượt ngưỡng 77 token của CLIP. Cắt đuôi thì phần bị mất phải là phần ít giá trị nhất.
3. **Đừng tự tay rút ngắn đề.** Đã đo và đã bác: cắt cụt thô trên CLIP làm **0.3860 → 0.3120**
   (W2). Cách chữa có số đỡ lưng là chunking, và arm3 đã bật sẵn `mean` (+0.0200).
4. **Tả cái nhìn thấy được, bỏ tên riêng khỏi ô EN.** CLIP không biết "Ninh Vân" là gì —
   §6 nấc 1–2. Tên riêng để dành cho `query_vi` và cho tai của người.

🔴 **Luật `Force_Last`:** lượt cuối là lượt được chấm, kể cả khi nó tệ hơn.
⇒ **Chỉ nộp lượt 3 nếu mọi thay đổi từ lượt 2 đều có bằng chứng nhìn tận mắt.** Không nộp
"cho chắc", không nộp bản đang sửa dở. Nộp sai định dạng **vẫn mất một lượt**.

---

## 4. Năm nguyên tắc — cái phân biệt soi giỏi với soi lâu

**NT1 — Đọc đề trước, nhìn ảnh sau. Luôn luôn.**
Trước khi nhìn khung hình đầu tiên, viết ra **3 bằng chứng nhìn thấy được**, mỗi cái
phải trả lời được **có/không** khi nhìn *một* khung hình.

> Đề: *"người đàn ông áo xanh trao phong bì cho một phụ nữ trước băng-rôn đỏ"*
> → P1: có băng-rôn đỏ · P2: có động tác trao/nhận vật · P3: nam mặc áo xanh

Nhìn ảnh trước rồi mới đọc đề thì mắt tự khớp. Đó là cách người ta phá một câu đang đúng.

**NT2 — Hai bằng chứng độc lập mới được chốt.**
Kho toàn tin tức Việt Nam: "băng-rôn đỏ", "hội trường", "người mặc vest" có ở hàng nghìn
shot. Một bằng chứng không phân biệt được gì. Chốt khi ≥2 trong 3 predicate cùng đúng.

**NT3 — "Đúng bối cảnh" ≠ "đúng khoảnh khắc".**
Động từ trong đề định nghĩa khoảnh khắc. *Đang trao quà* khác *đứng cạnh nhau sau khi
trao*. Lưới keyframe BTC trung vị **2,2 giây/ảnh** nên khoảnh khắc đúng **thường nằm giữa
hai ảnh** — chỉ dải phim `load ±2s` với tới được.

**NT4 — Không bao giờ kết luận trên thumbnail.**
Mọi quyết định đổi hạng 1 phải nhìn ở **khung ảnh lớn bên phải**, không phải ô nhỏ trong
lưới. Chữ, mặt người, vật cầm tay đều không đọc nổi ở cỡ thumbnail. Bằng chứng: báo cáo
nghiệm thu suýt phá `p1-9` vì đọc sai một thumbnail.

**NT5 — 3 phút/câu, có hàng đợi, không đào hang.**
Quá 3 phút chưa chốt: đánh dấu `TREO`, đi tiếp. Vòng hai rẻ hơn nhiều vì lúc đó mắt đã
quen kho. Một câu ăn 20 phút là 6 câu khác không ai nhìn.

---

## 5. Đường quét mắt trong một khung hình — 5 tầng, cố định thứ tự

Quét đúng thứ tự này để không bỏ sót. ~10–15 giây/khung.

1. **CHỮ** — băng-rôn, biển hiệu, lower-third, logo đài, thanh chạy chữ, phụ đề.
   *Đặt đầu tiên có chủ đích:* CLIP/SigLIP **đọc chữ rất kém**, nên đây vừa là chỗ máy mù
   vừa là chỗ đề hay dùng để định danh (~7/24 câu vòng trước bấu vào chữ trên hình, và
   **3/3 câu Q&A**). → **Claude dẫn**, người xác nhận trên khung lớn.
2. **NGƯỜI** — đếm số người, giới tính, màu áo, tư thế (đứng/ngồi/đi). Con số đếm được là
   bằng chứng mạnh nhất vì nó khách quan. → **Claude đếm được**, tin cậy vừa.
3. **HÀNH ĐỘNG + VẬT CẦM TAY** — tầng quyết định *khoảnh khắc*: tay đang đưa phong bì?
   đang cầm micro? đang đổ thức ăn cho vật nuôi? → **của người** (§7 nói cách Claude đỡ).
4. **BỐI CẢNH** — trong/ngoài, ngày/đêm, sân khấu / đường phố / ruộng / bếp / bệnh viện.
   → Claude làm được.
5. **CHI TIẾT HIẾM** — cờ, đồng phục, xe cứu thương, con vật, biển số, kiến trúc đặc thù.
   Một chi tiết hiếm khớp đáng bằng ba chi tiết phổ thông. → Claude làm được.

**Mẹo nhanh nhất để chốt *video*: bấm `o`.** Nó mở YouTube đúng giây của keyframe đó. Xem
10 giây **và nghe tiếng** — lời dẫn của phóng viên thường nói thẳng tên sự kiện, địa danh,
tên người. **Không kênh nào trong hệ thống đọc được audio**, nên đây là thông tin chỉ
người mới có. Với câu Q&A về địa danh/tên riêng, đây thường là đường ngắn nhất tới đáp án.

🔴 **Claude cũng nằm trong "hệ thống" đó.** Nó không nghe được, không mở YouTube được.
Cả tối nay chỉ có một người biết bấm `o` — nếu người bỏ phím này để đi làm việc mà Claude
làm được, đội mất hẳn một kênh thông tin.

**▸ Làn Claude — dựng cả 24 sheet một lần, rồi đọc dần:**

```powershell
foreach ($q in 1..25) {
  $csv = "runs\d1\fused.csv"
  if (Select-String -Path $csv -Pattern "^q$q," -Quiet) {
    .venv\Scripts\python.exe scripts\aic_rank_sheet.py $csv --query "q$q" `
      --top 20 --cols 5 -o "runs\d1\sheets\q$q.jpg" --json-out "runs\d1\sheets\q$q.json"
  }
}
```

(1..25 vì id BTC nhảy số — gói đang có chạy tới `query-p1-25-kis` mà chỉ có 24 câu.)

Đọc một câu, theo đúng thứ tự 5 tầng ở trên, rồi ghi **một dòng** vào `notes.md`:

```text
q5 · VIDEO=L21_V024 · CHẮC=vừa · CĂN CỨ=r01+r07 cùng băng-rôn đỏ chữ trắng "…HỘI NGHỊ…",
   r07 rõ chữ hơn · ĐỀ NGHỊ=gom mọi slot L21_V024 lên đầu, nghe `o` ở r01 để chốt
```

Ba thứ trong `qN.json` mà làn máy phải dùng, không được bỏ:

* **`title` + `pts_time`** — bản tin tiếng Việt đặt tên theo ngày/chương trình; hai video
  ứng viên khác ngày là một căn cứ loại trừ rẻ tiền. Đây là cái bù **yếu** cho việc không
  nghe được, không phải bằng chứng chốt.
* **`missing_images`** — ô nào không có ảnh thì Claude **chưa nhìn thấy hạng đó**. Nói
  thẳng trong notes, đừng để người tưởng đã soi hết 20 hạng.
* **`exact: false`** (ô có dấu `~`) — ảnh đang xem là keyframe *gần nhất*, không phải khung
  đã chọn. Cấm kết luận chi tiết nhỏ trên ô như vậy.

---

## 6. Cây quyết định cho một câu KIS (≈18/24 câu)

**Trước cây: gắn nhãn câu, 5 giây, quyết định làn nào đi trước.** Người làm lúc 19g31,
đọc to cho Claude ghi:

| Nhãn | Dấu hiệu trong đề | Ai đi trước | Vì sao |
|---|---|---|---|
| **CHỮ** | có băng-rôn, biển hiệu, chữ trên màn hình, tên chương trình | **Claude** | tầng 1 §5 — chỗ máy tìm kiếm mù nhất, chỗ Claude mạnh nhất |
| **ĐẾM** | "ba người", "áo trắng ngồi giữa hai áo đen", màu sắc, số lượng | **Claude** | predicate đếm được, kiểm trên sheet rất nhanh |
| **ĐỘNG** | động từ đang diễn ra: *đang trao*, *đang đổ*, *đang gõ* | **Người** | Claude chỉ thấy ảnh tĩnh |
| **TIẾNG** | tên người, địa danh, tên sự kiện mà hình không viết ra | **Người** | chỉ có `o` + tai trả lời được |

Câu vừa CHỮ vừa ĐỘNG (hay gặp) thì Claude chốt **video**, người chốt **khoảnh khắc** —
đúng chỗ mạnh của từng bên.

```
[1] Đọc đề, viết 3 predicate                                    (30 giây)
      |
[2] Nhìn 5 ô đầu ở KHUNG ẢNH LỚN — có ô nào khớp >= 2 predicate?
      |-- KHÔNG --> [3] còn video nào trong 100 slot đáng ngờ không?
      |                   |-- có     --> nhảy tới đó, xét như [4]
      |                   |-- không  --> [6] VIẾT LẠI TRUY VẤN
      |
      |-- CÓ ------> [4] bấm `o`, xem + NGHE 10 giây trên YouTube
                          |-- sai video    --> quay lại [3]
                          |-- ĐÚNG VIDEO   --> [5]

[5] GOM SLOT: đưa MỌI slot thuộc video đã chốt lên đầu (`t`),
    đặt khoảnh khắc giống nhất ở hạng 1
      |
[7] Hạng 1 có bắt đúng ĐỘNG TỪ trong đề không?
      |-- không --> `load ±2s`, chọn frame thật (§7)
      |-- có    --> `a` (add to pack). XONG.
```

**▸ Làn Claude — cùng cây, nhưng `[2]` và `[4]` khác:**

* `[2]` Claude nhìn **một tấm sheet top-20**, không phải 5 ô. Rẻ hơn cho nó, và bắt được
  cả trường hợp ứng viên đúng nằm ở hạng 12 — hạng người thường lười cuộn xuống.
* `[4]` **Claude không làm được bước này.** Thay bằng ba việc yếu hơn, làm cả ba rồi mới
  nói "chắc=vừa":
  1. tìm **ô thứ hai cùng video** trong top-20 khớp thêm predicate (hai ô độc lập = NT2);
  2. đọc `title` + `publish_date` của video đó trong `qN.json`;
  3. nếu đề có tên riêng: đối chiếu với `aic_entity_probe.py` — kênh BM25 metadata, kênh
    duy nhất trong hệ thống biết "Ninh Vân" là chữ gì.
  Xong ba việc đó, câu vẫn phải qua tai người trước khi gom slot.
* `[5]`, `[7]` là **của người** — Claude chỉ ghi vào notes "gom slot L21_V024" chứ không
  đụng thứ tự.

Một câu Claude được phép nói **"chắc=cao"** khi và chỉ khi: ≥2 predicate khớp trên ≥2 ô
khác nhau cùng một video, **và** có ít nhất một bằng chứng là **chữ đọc rõ**. Ngoài ra
đều là "vừa" hoặc "thấp". Đây là NT2 viết lại cho làn máy, chặt hơn một bậc — vì làn máy
không có `o` để tự sửa sai.

### [5] Chiến thuật rẻ nhất chưa dùng hết: **người chốt video, máy rải shot**

Tìm đúng *video* nhanh hơn tìm đúng *frame* rất nhiều, và **6/6 câu đo được đều đã có
video đúng trong top-100**. Khi mắt đã chốt video:

> Bấm `t` lần lượt cho **mọi** slot thuộc video đó (đi từ dưới lên để giữ thứ tự tương đối).
> Video chiếm 12 slot ⇒ hạng 1–12 giờ toàn là nó.

Vì điểm là **max trên top-k**, một khối 12 shot của đúng video ở hạng 1–12 gần như chắc
mốc `R@20` (0,6) và có cửa `R@5`/`R@1`. Đây đúng là cơ chế đã cứu `p1-5` một cách **tình
cờ** (51/100 slot rơi vào video đúng, frame đúng ở hạng 4) — làm có chủ đích thì nhanh hơn
soi từng frame rất nhiều.

⚠️ Chỉ làm **sau khi** đã chốt video bằng `o`. Chốt sai là vừa đẩy mọi ứng viên đúng xuống dưới.

### [6] Thang viết lại truy vấn — và một luật về thứ tự thao tác

🔴 **Search lại là XOÁ SẠCH thứ tự bạn vừa sắp** (`useOperatorRanking.load` thay toàn bộ
slot). ⇒ **Sửa truy vấn cho xong TRƯỚC, sắp xếp SAU.** Đừng bao giờ làm ngược.

Thang sửa, theo thứ tự (mỗi lần Search ~3 giây, cứ chạy 5 lần):

1. **Bỏ danh từ trừu tượng** → thay bằng thứ nhìn thấy được.
   *"chương trình hỗ trợ hộ nghèo"* → *"hai người cầm tấm bảng lớn trên sân khấu, phía sau có băng-rôn đỏ"*
2. **Bỏ tên riêng** khỏi ô truy vấn (CLIP không biết "Ninh Vân" là gì). Tên riêng để dành
   cho `aic_entity_probe.py` và cho việc nghe audio.
3. **Thêm bối cảnh vật lý**: trong nhà/ngoài trời, ban ngày/ban đêm, ruộng/phố/bếp.
4. **Gõ tay ô tiếng Anh** — nhanh nhất (p50 1.551 ms) và tốt hơn máy dịch. Sửa tiếng Việt
   mà quên sửa tiếng Anh thì UI gắn nhãn `stale auto-translation` và bỏ bản dịch cũ.
5. **Đừng** thêm cảm xúc, đánh giá, câu văn dài. Mô tả cảnh, không kể chuyện.

**▸ Làn Claude — đây là việc Claude làm tốt hơn người, nhưng phải giao đúng cách.**
Người **không** tự nghĩ câu mới trong lúc đang soi: đọc đề cho Claude, Claude trả về đúng
**hai dòng** để dán thẳng vào hai ô, không kèm giải thích:

```text
VI: <mô tả cảnh nhìn thấy được, giữ tên riêng>
EN: <same scene, no proper nouns, cảnh chính nằm ở câu đầu>
```

Rồi người dán → `Ctrl+Enter` → sắp xếp. **Không bao giờ ngược lại** (luật đỏ ngay trên:
Search lại xoá sạch thứ tự). Claude cũng phải nhắc luật này mỗi lần đề nghị viết lại — đó
là cái bẫy tốn nhiều công nhất trong file này mà không có cảnh báo nào trên màn hình.

---

## 7. Chọn frame thật — khi đúng video nhưng lệch khoảnh khắc

Khung bên phải → nút **`load ±2s`** (`/api/aic/filmstrip`): server mở **video gốc**, giải
mã dải frame quanh slot đang chọn, trả về từng frame kèm `frame_idx` nộp được.
**Bấm vào một thumbnail = ghi thẳng frame đó vào slot đang focus.**

Ba điều phải biết:

* **Đi xa hơn ±2 giây:** sau khi chọn, slot đã mang frame mới ⇒ `load ±2s` lần nữa sẽ tính
  quanh **frame mới**. Lặp lại là đi được cả video, mỗi bước 2 giây. Mỗi lần giải mã tốn
  vài giây thật (mở file trên ổ ngoài + seek) — đây là nút bấm, không tự chạy.
* **Chỉ với tới được video đã có ít nhất một slot.** UI `/aic` **không** có "tìm ảnh tương
  tự" và không gõ tay được `video_id`. Video không có slot nào ⇒ đường duy nhất là viết lại
  truy vấn cho nó xuất hiện.
* **Frame giải mã cần giấy tờ.** `--prequal` mặc định chỉ nhận keyframe BTC. Frame chọn qua
  dải phim là loại `decoded`: hợp lệ **nếu** có trong sidecar đã ký
  `<ranked>.decoded_frames.json`. Khi validate phải thêm
  `--allow-decoded-frames --decoded-frames-log <ranked>.decoded_frames.json`.
  Frame "khai mà không có trong sổ" nằm ở `decoded_frames_refused` trong
  `export_manifest.json` — **đọc dòng đó**, nó nghĩa là cú chọn của bạn không được tính.

BTC đã chốt **±1 frame vẫn chấp nhận** (tập huấn buổi 4, B4) và *"đáp án có thể nằm giữa
hai frame"* — nên đừng sợ chọn frame không phải keyframe. Hãy sợ chọn frame nằm **ngay chỗ
chuyển cảnh**: BTC nói rõ chỗ đó có thể bị loại.

**▸ Làn Claude — cách duy nhất Claude nhìn được chuyển động, và giới hạn cứng của nó**

Đọc 10 thumbnail của dải phim là 10 lần đọc ảnh — quá đắt, đúng như đã lường. Thay bằng
**một** ảnh 30 khung liên tiếp, `frame_idx` in sẵn trên từng ô:

```powershell
# ±50 frame quanh khung ứng viên ≈ ±2 giây ở 25 fps, 30 ô ⇒ mỗi ô cách nhau ~0,14 s
.venv\Scripts\python.exe scripts\aic_contact_sheet.py L21_V024 `
  --center-frame 19530 --radius 50 --cols 6 --rows 5 -o runs\d1\sheets\q5_motion.jpg
```

Đủ để trả lời *"đang trao"* hay *"đã trao xong"* trong một lần đọc ảnh. Cần cửa sổ rộng
hơn thì tăng `--radius`; JSON in ra có `stride_s` để biết mỗi ô cách nhau bao lâu.

🔴 **Nhưng số `frame_idx` Claude tìm được KHÔNG nộp thẳng được.** Provenance là thứ
**server tự chứng thực về chính nó**: `DECODE_LEDGER.attest` chỉ được gọi ngay tại chỗ
`backend/aic/frames` biến video thành pixel *trong tiến trình server*, và
`backend/aic/provenance.py` nói rõ — không request field nào, **không file nào trên đĩa**
đặt được một cặp vào sổ đó. `aic_contact_sheet.py` chạy ở tiến trình khác ⇒ khung nó giải
mã không có trong sổ ⇒ frame đó bị xếp `synthetic`, và rơi vào `decoded_frames_refused`.

Nên chia việc đúng như sau, không có đường tắt:

> **Claude nói hướng và khoảng cách** — *"khoảnh khắc trao nằm ~1,4 giây SAU khung r01,
> khoảng f19565"*. **Người bấm `load ±2s` trong UI rồi chọn ô đó.** Lúc ấy server mới là
> bên giải mã, và cú chọn mới có giấy tờ.

Cửa sổ `±2s` của UI thường đủ nếu Claude đã nói đúng hướng; lệch xa hơn thì chọn một lần
rồi `load ±2s` lại từ khung mới (mỗi bước 2 giây), như phần trên đã tả.

---

## 8. Q&A — 3 câu, luật khắt khe nhất, và một cái bẫy chưa được vá

Điểm chỉ tính khi **đúng video + frame trong khoảng + chuỗi đáp án khớp**.

🔴 **Bẫy F4 — đáp án KHÔNG được ràng buộc vào frame, ở bất kỳ tầng nào.** Đã kiểm cả UI
lẫn CLI: gõ đáp án ở frame A, đổi frame sang B, chạy `aic_apply_answers.py` → **exit 0,
không một cảnh báo nào**. (Phần vá `answer_for_frame_id` vẫn chưa có trong `exportGate.ts`.)

**Kỷ luật tay, bắt buộc, đúng thứ tự này:**

1. Chốt **video** trước.
2. Chốt **frame** trước — frame phải là frame **đọc được chữ trên đó**.
3. **Rồi mới gõ đáp án**, đọc thẳng từ khung hình đang nhìn.
4. **Ngay trước khi pack: mở lại từng câu Q&A, xác nhận hạng 1 vẫn là frame lúc gõ đáp án.**

**▸ Làn Claude — bẫy im lặng thì kiểm bằng máy, không kiểm bằng mắt lúc 22g00.**

Ngay khi người đọc đáp án ra miệng, Claude ghi **một dòng** (TAB, không phải khoảng trắng)
vào `runs/d1/qa_lock.tsv`:

```text
q15	L21_V030	4210	Ninh Vân
```

Rồi trước **mỗi** lần pack:

```powershell
.venv\Scripts\python.exe runs\d1\check_qa_lock.py runs\<export>\reviewed_ranked.csv
```

`exit 0` = đáp án còn dính đúng frame. `exit 1` = in ra câu nào lệch, lệch sang frame nào.
`exit 2` = thiếu file, tức là **chưa kiểm được gì cả** — đừng đọc nhầm thành "không sao".

Đã chạy thử cả ba nhánh (khớp / lệch frame / thiếu `qa_lock.tsv`) lúc soạn bản này.
Điều kiện để nó có ích: dòng lock phải được ghi **đúng lúc gõ đáp án**, không phải ghi lại
từ trí nhớ lúc 22g00 — ghi lại từ trí nhớ thì nó chỉ xác nhận trí nhớ, không xác nhận gì khác.

Thêm ba luật:

* **Frame phải cùng shot với chỗ đọc được chữ.** Chữ hiện 3 giây rồi tắt; frame đúng cảnh
  nhưng chữ đã tắt thì người chấm nhìn vào không thấy căn cứ.
* **≤100 ký tự**; đáp án rỗng ⇒ nút xuất bị khoá (đúng, không phải lỗi).
* **Chuỗi chính xác hay ngữ nghĩa — trang `/rules/` tự mâu thuẫn**, chưa có trả lời. Trong
  lúc chưa biết: gõ **đúng như chữ hiện trên hình**, dạng ngắn nhất còn đủ nghĩa
  (`"Ninh Vân"` chứ không phải `"Xã Ninh Vân, huyện Hoa Lư"`), không thêm chữ nào của mình.
  **Và hỏi BTC ở tab Hỏi đáp ngay 19g30** — miễn phí, và nó đổi cách gõ cả 3 câu.

---

## 9. TRAKE — 3 câu, điểm chia phần

Sai video = 0 ngay. Đúng video thì ăn `số event trúng / n_events`, khớp theo **thứ tự**.

* **Dồn công sức vào chốt video.** Đúng video + trúng 2/4 event = 0,5 R-score; sai video +
  "trúng cảm giác" = 0.
* **Số frame mỗi dòng phải bằng `n_events`** trong manifest; `/api/aic/export` trả 422 nếu lệch.
* Trong dải phim, **chọn `E1…En` trước** để nói đang thay khoảnh khắc nào; số frame trong
  bộ không đổi.
* Video đúng không vào nổi 100 slot: `--hedge-videos 4 --min-slots-per-video 15` (phải đặt
  **cùng lúc**). Đây là **đánh đổi**, không phải nâng cấp — video top bị chặn ở 55 slot.
  Chỉ dùng khi thật sự nghi video top là sai.

**▸ Làn Claude:** TRAKE là chỗ Claude đỡ được nhiều nhất sau khi người đã chốt video, vì
việc còn lại là **xếp n khoảnh khắc đúng thứ tự** — đọc một contact sheet của đúng video
(§7) là thấy cả chuỗi sự kiện trên một ảnh. Claude đề nghị thứ tự `E1…En` kèm khoảng cách
giây; người bấm và chọn frame trong UI (giấy tờ provenance, §7). Trước mỗi lần pack Claude
đếm lại số frame mỗi dòng so với `n_events` trong manifest — đây là lỗi 422 dễ tránh nhất
và cũng dễ quên nhất.

---

## 10. Bàn phím — thuộc lòng 6 phím này

| Phím | Tác dụng |
|---|---|
| `/` | nhảy vào ô truy vấn · `Ctrl+Enter` chạy Search |
| `j` / `k` | xuống / lên · `Shift+j/k` **nhích một hạng** |
| `t` | **đẩy ô đang chọn lên hạng 1** ← phím ăn điểm chính |
| `o` | **mở đúng giây đó trên YouTube** ← phím chốt video chính |
| `x` | loại bỏ / phục hồi · `r` trả về thứ tự gốc của máy |
| `a` | **add to pack** — làm sau mỗi câu; bấm lại là thay thế, không nhân đôi |

`g`/`G` = về đầu / cuối danh sách · `e` = xuất riêng một query (chỉ để thử nhanh; với
manifest 24 câu nó **không bao giờ** `upload_ready` — hành vi đúng) · `?` = bảng phím ·
`Esc` = thoát ô nhập.

**Banner `STALE REVIEW`**: gõ query id khác, sửa nội dung truy vấn, đổi arm hoặc đổi `k`
sau khi Search đều khoá nút xuất. Danh sách trên màn hình đang trả lời câu hỏi cũ — Search
lại. Đừng tìm cách lách (script/curl sẽ ăn 422 và không tạo file nào).

---

## 11. Cạm bẫy đã có bằng chứng — đọc lại lúc 22g00

| Bẫy | Dấu hiệu | Xử |
|---|---|---|
| Kết luận trên thumbnail | — | NT4. Mọi cú đổi hạng 1 nhìn ở khung lớn |
| Sắp xếp xong rồi Search lại | thứ tự biến mất | Sửa truy vấn **trước**, sắp xếp **sau** |
| Centering làm trùng slot | prequal in `duplicate (video_id, frame_id)` | Mỗi dòng WARN là một slot thu lại được bằng tay (lượt diễn tập: 43 slot) |
| Slot phí do fusion vứt bỏ gộp-shot | `aic_slot_diagnostics` báo top-20 > 0 | `aic_fuse --diversify`. Dòng **top-100 > 0 là bình thường**, không phải lỗi |
| Đáp án Q&A lệch frame | **không có cảnh báo nào** | §8, `check_qa_lock.py` trước mỗi lần pack |
| Frame decoded không có giấy tờ | `decoded_frames_refused` khác rỗng | `--allow-decoded-frames` + sidecar |
| Thước đo chính thức sai | packer in `official ruler: … @ 100 queries` | Phải là manifest đêm nay @ đúng số câu. **Đọc dòng này kể cả khi pass** |
| Nộp bản tệ hơn ở lượt cuối | — | `Force_Last`. Không nộp "cho vui" |

**Bốn bẫy riêng của làn máy** — mới, chưa có trong lượt diễn tập nào:

| Bẫy | Dấu hiệu | Xử |
|---|---|---|
| Claude **đoán chữ mờ** rồi người tin theo | câu chữ trong notes trơn tru quá so với ô ảnh 360 px | Chữ mờ ⇒ ghi "không đọc được". Muốn đọc thì dựng lại sheet `--cols 3 --tile-width 640` |
| Tin `title` của media-info như tin cái nhìn thấy | notes viết "đúng video vì title nói vậy" | `title` chỉ để **loại trừ**. Chốt vẫn cần hai bằng chứng nhìn thấy (NT2) |
| Kết luận trên ô có dấu `~` | `exact: false` trong `qN.json` | Ô đó là keyframe *gần nhất*, không phải khung đã chọn |
| Coi hạng thiếu ảnh là "đã soi" | `missing_images` khác rỗng mà notes không nhắc | Nói thẳng trong notes: hạng nào chưa nhìn thấy |

Và một bẫy về người, không về máy: **hai làn cùng chạy dễ sinh cảm giác đã kiểm kỹ hơn
thực tế.** Claude đọc sheet không thay được việc người nhìn khung lớn trước khi đổi hạng 1
(NT4), và không thay được `o`. Mỗi câu vẫn phải có **một** người chịu trách nhiệm.

---

## 12. Checklist 10 phút cuối, trước khi bấm Upload

Tám mục cũ, giờ chia theo làn. **Claude đọc to kết quả từng mục; người nghe rồi mới bấm.**
Mục nào Claude không chạy được thì phải nói *"chưa kiểm"*, không được im lặng bỏ qua.

**Máy kiểm — Claude chạy, in ra kết quả thật, không tóm tắt:**

1. `official ruler:` in ra **đúng** manifest đêm nay @ **đúng** số câu đã đếm.
2. `upload_ready: true` — không phải chỉ `valid: true` của `official_zip` (cái đó chỉ là
   cổng **định dạng**, đã thử thật: gói toàn frame nội suy vẫn `valid: true`).
3. Đếm file trong ZIP = số câu BTC phát. Tên file **giống hệt** tên file đề, chỉ khác đuôi `.csv`.
4. 3 câu Q&A: `check_qa_lock.py` exit 0; đáp án không rỗng, ≤100 ký tự.
5. 3 câu TRAKE: số frame mỗi dòng = `n_events`.
6. `duplicate (video_id, frame_id)`: liệt kê hết ra cho người xem, không tự quyết.
7. sha256 của ZIP — hash file **sắp upload**.

**Người kiểm — không giao cho máy được:**

8. Mở lại 3 câu Q&A trên UI: khung hình hạng 1 **đọc được chữ** làm căn cứ cho đáp án.
9. Upload **đúng file vừa hash** (Claude đọc hash, người so trên màn hình upload).
10. Còn ≥15 phút trước giờ đóng.
11. Mọi thay đổi từ lượt trước đều đã **nhìn tận mắt** — nếu không, đừng nộp lượt này
    (`Force_Last`, §3).

---

## 13. Hai câu hỏi BTC — gửi lúc 19g30, miễn phí, đổi được kế hoạch

1. **Q&A so khớp *ngữ nghĩa* hay *chuỗi chính xác*?** `/rules/` tự mâu thuẫn giữa hai
   dòng. Nếu là chuỗi chính xác thì `"Xã Ninh Vân"` vs `"Ninh Vân"` là 0 điểm — ảnh hưởng
   thẳng 3 câu.
2. **Công thức chấm + public leaderboard tính trên bao nhiêu câu?** `7,4/13 = 57%` khác rất
   xa `7,4/24 = 31%`; hai con số dẫn tới hai chiến lược khác nhau.
