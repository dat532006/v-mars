# Soi mắt 24 câu — sổ tay người duyệt, đêm thi 21/8/2026

> Soạn sáng 21/8/2026. Mọi cơ chế dưới đây đọc thẳng từ code trong repo hôm nay;
> chỗ nào là suy đoán hoặc chưa đo thì ghi rõ `[SUY ĐOÁN]`.
>
> Sổ tay **máy** (lệnh, cổng, thời gian) là [`AIC_Operator_Runbook.md`](AIC_Operator_Runbook.md).
> File này là sổ tay **mắt**: nhìn cái gì, nhìn theo thứ tự nào, khi nào được kết luận,
> và mỗi cú kéo đáng bao nhiêu điểm.
> Nền: [`BanGiao_SauThuNghiem_21_8_2026.md`](BanGiao_SauThuNghiem_21_8_2026.md) §3.2.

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

---

## 3. Đồng hồ đêm nay — 3 lượt, lượt cuối đè tất cả

Độ dài cửa sổ 2026 **chưa biết** (2025 lượt 1 là 4 giờ). Kế hoạch dưới giả định **3 giờ**
và tự co lại được.

| Giờ | Việc | Cổng |
|---|---|---|
| 19g30 | Nhận gói → `aic_import_btc_package.py` → đếm số câu thật → đặt `AIC_EXPECTED_QUERIES` | `aic_env_check` exit 0 |
| 19g30 | **Hỏi BTC ngay 2 câu** (§8, §13) — miễn phí, trả lời đến lúc nào cũng còn kịp dùng | |
| 19g35 | `aic_entity_probe.py <gói>` — câu nào metadata đã chỉ đúng video thì xử trong vài giây | |
| 19g40 | 3 arm → `aic_fuse --diversify` → `aic_slot_diagnostics` → `aic_center_in_shot --max-rank 5` | ~2–5 phút cho 24 câu |
| **19g55** | **NỘP LƯỢT 1 — bản an toàn, chưa soi.** Bảo hiểm mất điện/hết giờ | `upload_ready: true` |
| 19g55–21g25 | **Vòng soi chính: 24 câu × ~3,5 phút** | §5, §6 |
| 21g25 | Pack + validate → **NỘP LƯỢT 2** | |
| 21g25–22g10 | Vòng hai: các câu còn treo + 3 Q&A + 3 TRAKE | |
| 22g10 | Pack cuối → **NỘP LƯỢT 3** | |
| **T−15 phút** | **Đóng băng. Không sửa gì nữa.** | |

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
   **3/3 câu Q&A**).
2. **NGƯỜI** — đếm số người, giới tính, màu áo, tư thế (đứng/ngồi/đi). Con số đếm được là
   bằng chứng mạnh nhất vì nó khách quan.
3. **HÀNH ĐỘNG + VẬT CẦM TAY** — tầng quyết định *khoảnh khắc*: tay đang đưa phong bì?
   đang cầm micro? đang đổ thức ăn cho vật nuôi?
4. **BỐI CẢNH** — trong/ngoài, ngày/đêm, sân khấu / đường phố / ruộng / bếp / bệnh viện.
5. **CHI TIẾT HIẾM** — cờ, đồng phục, xe cứu thương, con vật, biển số, kiến trúc đặc thù.
   Một chi tiết hiếm khớp đáng bằng ba chi tiết phổ thông.

**Mẹo nhanh nhất để chốt *video*: bấm `o`.** Nó mở YouTube đúng giây của keyframe đó. Xem
10 giây **và nghe tiếng** — lời dẫn của phóng viên thường nói thẳng tên sự kiện, địa danh,
tên người. **Không kênh nào trong hệ thống đọc được audio**, nên đây là thông tin chỉ
người mới có. Với câu Q&A về địa danh/tên riêng, đây thường là đường ngắn nhất tới đáp án.

---

## 6. Cây quyết định cho một câu KIS (≈18/24 câu)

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
| Đáp án Q&A lệch frame | **không có cảnh báo nào** | §8, kiểm tay trước khi pack |
| Frame decoded không có giấy tờ | `decoded_frames_refused` khác rỗng | `--allow-decoded-frames` + sidecar |
| Thước đo chính thức sai | packer in `official ruler: … @ 100 queries` | Phải là manifest đêm nay @ đúng số câu. **Đọc dòng này kể cả khi pass** |
| Nộp bản tệ hơn ở lượt cuối | — | `Force_Last`. Không nộp "cho vui" |

---

## 12. Checklist 10 phút cuối, trước khi bấm Upload

1. `official ruler:` in ra **đúng** manifest đêm nay @ **đúng** số câu đã đếm.
2. `upload_ready: true` — không phải chỉ `valid: true` của `official_zip` (cái đó chỉ là
   cổng **định dạng**, đã thử thật: gói toàn frame nội suy vẫn `valid: true`).
3. Đếm file trong ZIP = số câu BTC phát. Tên file **giống hệt** tên file đề, chỉ khác đuôi `.csv`.
4. 3 câu Q&A: mở lại từng câu — hạng 1 vẫn là frame lúc gõ đáp án; đáp án không rỗng, ≤100 ký tự.
5. 3 câu TRAKE: số frame mỗi dòng = `n_events`.
6. `duplicate (video_id, frame_id)`: đã xem hết, thu lại được cái nào thì thu.
7. sha256 của ZIP — hash file **sắp upload**, rồi upload **đúng file đó**.
8. Còn ≥15 phút trước giờ đóng.

---

## 13. Hai câu hỏi BTC — gửi lúc 19g30, miễn phí, đổi được kế hoạch

1. **Q&A so khớp *ngữ nghĩa* hay *chuỗi chính xác*?** `/rules/` tự mâu thuẫn giữa hai
   dòng. Nếu là chuỗi chính xác thì `"Xã Ninh Vân"` vs `"Ninh Vân"` là 0 điểm — ảnh hưởng
   thẳng 3 câu.
2. **Công thức chấm + public leaderboard tính trên bao nhiêu câu?** `7,4/13 = 57%` khác rất
   xa `7,4/24 = 31%`; hai con số dẫn tới hai chiến lược khác nhau.
