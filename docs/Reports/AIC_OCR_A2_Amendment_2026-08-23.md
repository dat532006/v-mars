# Amendment cổng A2 — chuỗi thứ hai không nằm trong batch 1

**Ngày:** 2026-08-23 · **Làn B** · **Trạng thái:** amendment chính thức, thay cho cách đọc
theo chữ của A2 · **Finding:** LB-06

Đây là **chủ sở hữu duy nhất** của sự thật "cổng A2 đòi hai chuỗi nhưng chỉ một chuỗi tồn
tại". [`21-8-24GB_OCR_Rerank_Density.md`](21-8-24GB_OCR_Rerank_Density.md) §5 và
[`runs/ocr/README.md`](../../runs/ocr/README.md) **không bị sửa** — theo luật của
[`README.md`](README.md) §2, đính chính luôn là *thêm vào*.

---

## 1. Kết luận

Cổng A2 **không thể đạt theo chữ**, và đó **không phải lỗi OCR**. Chuỗi thứ hai không có
trong dữ liệu batch 1 để mà đọc. Amendment này định nghĩa lại A2 theo đúng thứ nó định đo —
bằng chứng end-to-end rằng OCR đọc được chữ trên hình đúng video — và chốt probe thay thế.

**Không** rewrite lịch sử để làm mất discrepancy: cả hai bản gốc giữ nguyên, và mục này tồn
tại chính là để discrepancy còn truy được.

## 2. Cổng gốc

[`21-8-24GB_OCR_Rerank_Density.md:265`](21-8-24GB_OCR_Rerank_Density.md):

| # | Việc | Cổng |
|---|---|---|
| A2 | OCR | bắt được `"CAPE SHARK"` và `"Trao kinh phí hỗ trợ"` đúng video |

Cùng file, dòng 218 dẫn hai chuỗi này theo id **`p1-23`** và **`p1-17`**.

## 3. Đo được

Quần thể đo: **toàn bộ 177 321 dòng** của `runs/ocr/ocr_keyframes.jsonl`
(`sha256 afee009ca0b5c8014a1942025eda52101ab5e5bb88d1850285cbc836f92e0b24`), quét hai lần —
một lần khớp chuỗi chính xác sau chuẩn hoá NFC, một lần sau khi **bỏ dấu** để loại trừ khả
năng OCR đọc sai dấu.

| chuỗi | khớp chính xác | khớp sau bỏ dấu | vị trí |
|---|---:|---:|---|
| `CAPE SHARK` | **1** | 1 | `L22_V022` n=149 |
| `Trao kinh phí hỗ trợ` | **0** | **0** | — |
| `kinh phí` (đối chứng) | — | **7** | `L21_V012` n=206 · `L22_V011` n=99, 100, 200, 201, 202 · `L22_V019` n=107 |

Lệnh tái lập:

```bash
.venv/Scripts/python.exe scripts/aic_ocr_probe.py --out-dir runs/ocr --find "CAPE SHARK,Trao kinh phí hỗ trợ"
```

Dòng đối chứng `kinh phí` là điểm quyết định: bản thân cụm từ đọc **đúng 7 lần**, nên bộ nhận
dạng không hỏng ở đây. Nó chỉ luôn thuộc một bản tin khác.

## 4. Nguyên nhân — lệch bộ dữ liệu, không phải lệch nhận dạng

`p1-23` và `p1-17` là id của **gói mẫu**, không phải id video batch 1 (dạng `L##_V###`). Hai
không gian id này không ánh xạ sang nhau. Chuỗi `CAPE SHARK` tình cờ cũng phát trong một bản
tin thuộc batch 1 nên tìm thấy; chuỗi kia thì không — nó nằm trong gói mẫu, và gói mẫu không
phải thứ đã được OCR.

Nói cách khác: A2 được viết dựa trên gói mẫu rồi đem áp lên artifact của batch 1. Chạy lại OCR
sẽ **không** đổi kết quả này; muốn đóng A2 theo chữ thì phải có dữ liệu gói mẫu, và nó không
có trong phạm vi bàn giao.

## 5. Cổng A2 sau amendment

A2 đo **một chuỗi có thật, đúng video, ở cấp keyframe** — đúng năng lực nó định chứng minh:

```text
A2' | OCR | probe mặc định XANH trên artifact bàn giao
```

Probe mặc định — [`scripts/aic_ocr_probe.py:46`](../../scripts/aic_ocr_probe.py):

```python
DEFAULT_TERMS = ("mazut", "15.560", "15.562", "CAPE SHARK")
```

Bốn chuỗi này thay một chuỗi không tồn tại bằng bốn chuỗi verify được, và ba trong số đó
(`mazut`, `15.560`, `15.562`) là tín hiệu q12 cần cho T3.2 — tức A2' đo thẳng vào câu mà kênh
OCR phải thắng, thay vì đo một chuỗi ngẫu nhiên.

Đo trên cùng quần thể 177 321 dòng. Probe khớp sau khi **fold** dấu và dấu phân cách, nên
`mazut` bắt được cả biến thể đọc sai `mozut`:

| chuỗi | hit toàn artifact | trong `L22_V029` (ticker của q12) |
|---|---:|---|
| `mazut` | 11 | n=51 (đọc ra `mozut`), n=52 |
| `15.562` | 5 | n=51, n=52 |
| `15.560` | 3 | n=54, n=55 |
| `CAPE SHARK` | 1 | — (`L22_V022` n=149) |

Số hit toàn artifact lớn hơn số hit trong `L22_V029` vì giá xăng dầu là bản tin lặp: `mazut`
còn xuất hiện ở `L22_V001` n=33, `L22_V008` n=77-78…; `15.560` còn ở `L26_V248` n=39. Cổng
chỉ đòi **đọc được đúng video**, không đòi duy nhất.

```bash
.venv/Scripts/python.exe scripts/aic_ocr_probe.py --out-dir runs/ocr
```

**A2' XANH** trên artifact hiện tại — `GATE GREEN`, exit 0, chạy lúc viết mục này.

## 6. Điều amendment này KHÔNG cho phép

- Không kết luận `Trao kinh phí hỗ trợ` "đã được đọc". Nó **không** được đọc, vì nó **không
  có** trong dữ liệu.
- Không dùng A2' để suy ra chất lượng OCR nói chung: n=4 chuỗi, không phải một mẫu.
- Không sửa hoặc xoá A2 gốc. Nếu sau này có dữ liệu gói mẫu, A2 theo chữ mở lại được, và
  phải chạy vào **một artifact path mới** — `runs/ocr/*` là bất biến.

## 7. Truy vết

| Nguồn | Nội dung |
|---|---|
| [`21-8-24GB_OCR_Rerank_Density.md:265`](21-8-24GB_OCR_Rerank_Density.md) | cổng A2 gốc, giữ nguyên |
| [`21-8-24GB_OCR_Rerank_Density.md:218`](21-8-24GB_OCR_Rerank_Density.md) | chỗ dẫn id `p1-23`/`p1-17` |
| [`runs/ocr/README.md:125-131`](../../runs/ocr/README.md) | ghi nhận đầu tiên của Làn B, giữ nguyên |
| [`scripts/aic_ocr_probe.py:34-46`](../../scripts/aic_ocr_probe.py) | probe thay thế + lý do trong comment |
| [`AIC_LaneB_PreT32_Review_Fixes_2026-08-23.md`](AIC_LaneB_PreT32_Review_Fixes_2026-08-23.md) | LB-06 |
