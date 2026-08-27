# Addenda provenance Làn B — producer OCR, phần cứng, bản dịch

**Ngày:** 2026-08-23 · **Làn B** · **Findings:** LB-07 (P0), LB-P201 (P2), LB-P202 (P2)

Đây là **chủ sở hữu duy nhất** của trạng thái provenance cho artifact bàn giao Làn B.
`runs/ocr/*` **không bị sửa một byte nào** — đúng luật
[`README.md`](README.md) §2 và luật bất biến của
[review](AIC_LaneB_PreT32_Review_Fixes_2026-08-23.md) §8.

Nguyên tắc xuyên suốt: **không suy diễn để lấp chỗ trống.** Cái gì đo được thì đo và ghi
hash; cái gì không recover được thì ghi thẳng `UNKNOWN` kèm lý do. Một field `UNKNOWN` trung
thực dùng được; một field đoán mò thì không.

---

## 1. LB-07 — provenance của producer OCR

### 1.1 Vấn đề

`runs/ocr/ocr_meta.json` ghi `git_commit 156e938…`, `git_dirty false`. Nhưng đó là trạng thái
của **finalizer**, không phải của producer:

| Mốc | Thời điểm | Nguồn |
|---|---|---|
| supervisor start, manifest 50/873 | `08-23 00:48:18` | `runs/ocr/supervisor_20260823.log` |
| producer kết thúc, manifest 873/873 | `08-23 09:45:25` | `runs/ocr/supervisor_20260823.log` |
| commit `156e938` | `08-23 10:23:19 +0700` | `git log` |
| `ocr_meta.json` sinh ra | `08-23 10:23:26 +0700` | `created_at`, `elapsed_this_run_sec: 0.0` |

Producer chạy xong **38 phút trước** commit mà metadata của nó viện dẫn. `--finalize-only`
không nạp model và không OCR gì (`elapsed_this_run_sec: 0.0`); nó chỉ tính lại hash. Nên
`git_dirty: false` mô tả cây lúc 10:23, không mô tả cây trong 9 giờ producer chạy — và
`156e938` có tiêu đề *"hai bản vá OCR đã mất"*, tức đúng khoảng đó có code chưa commit.

### 1.2 Đo được — không cần suy diễn

Input thật của lần chạy, hash lại từ bytes:

```text
data/map-keyframes-aic25-b1/map-keyframes
  files            873
  bytes            3 798 514
  combined_sha256  6de224c2677f3f475303b80a0fdf98d3e1658727b98a13795df3df907603bc0d

data/keyframes
  dirs             873
  files            177 321
  bytes            30 778 097 423  (28,66 GiB)
  combined_sha256  78953f9c94784269a086eaadc86d16818051915ad80e80ee4d78c6146440930b
```

`combined_sha256` = SHA-256 của chuỗi `(tên thư mục, tên file, sha256 nội dung)` theo thứ tự
sắp xếp — nên nó đổi khi bất kỳ file nào đổi, thêm, hoặc mất.

**Đối chiếu chéo đáng ghi:** `data/keyframes` có **177 321** file, khớp đúng **177 321** dòng
trong `ocr_keyframes.jsonl` và **177 321** `expected` trong manifest. Ba nguồn đếm độc lập ra
cùng một số.

### 1.3 Đã có sẵn — review nói thiếu là nói quá

`ocr_meta.json` **đã** ghi các field sau; LB-07 liệt chúng vào phần thiếu là không đúng:

| Field | Giá trị |
|---|---|
| `min_confidence` | `0.3` |
| `upscale` | `2.0` |
| `recognizer` / `recognizer_strategy` | `cascade` |
| `engine` | `paddleocr+vietocr` |
| `device` | `cuda:0` |
| `batch_size` | `16` |
| `versions` | python 3.11.9 · torch 2.11.0+cu128 · paddle 2.6.2 · paddleocr 2.10.0 · cv2 5.0.0 |

### 1.4 `UNKNOWN` — không recover được

| Mục | Trạng thái | Vì sao |
|---|---|---|
| Working-tree state của long run | **UNKNOWN** | Không ai chụp; `156e938` là trạng thái finalizer. Không có patch lưu lại. |
| Hash weight của model | **UNKNOWN** | `versions` ghi phiên bản thư viện, không ghi revision/hash của trọng số PaddleOCR/VietOCR. |
| Phiên bản VietOCR | **UNKNOWN** | `versions.vietocr` là `null` dù `engine` khai `paddleocr+vietocr` và `recognizer_strategy` là `cascade`. Mâu thuẫn thật, chưa giải được. |

**Không** regenerate và **không** backfill ba mục này bằng suy luận. Chúng vào sổ blocker
[`Problem.md`](Problem.md).

### 1.5 Lệnh tái lập hai digest

`combined_sha256` chỉ dùng được nếu người khác dựng lại được nó. Đây là **định nghĩa** của cả
hai con số ở §1.2 — đổi `data/keyframes` thành `data/map-keyframes-aic25-b1/map-keyframes`
cho digest còn lại:

```bash
.venv/Scripts/python.exe -c "import hashlib,pathlib; h=hashlib.sha256(); [ (h.update(d.name.encode()), h.update(f.name.encode()), h.update(hashlib.sha256(f.read_bytes()).digest())) for d in sorted(pathlib.Path('data/keyframes').iterdir()) if d.is_dir() for f in sorted(d.iterdir()) ]; print(h.hexdigest())"
```

Đo được: **1 665 s** (≈27,8 phút) cho 177 321 file / 28,66 GiB trên máy này — I/O trên file
nhỏ là nút thắt, không phải băng thông. Ai verify phải liệu trước nửa tiếng, đừng tưởng lệnh
treo.

Ranh giới của bằng chứng này: digest trả lời *chính xác những byte nào đã nằm trên đĩa lúc
2026-08-23*. Nó **không** chứng minh producer đã đọc đúng tập đó — cái chứng minh điều ấy là
`expected == got` trên cả 873 video, `total_errors 0`, và đối chiếu chéo 177 321 file ↔
177 321 dòng ↔ 177 321 `expected` ở §1.2, ba nguồn đếm độc lập ra cùng một số. Digest có giá
trị từ **hôm nay trở đi**: lần chạy sau lệch một byte thì biết ngay.

---

## 2. LB-P201 — phần cứng mâu thuẫn

| Nguồn | Khai |
|---|---|
| [`runs/ocr/README.md:5`](../../runs/ocr/README.md) | **RTX 4060 Laptop 8 GB** |
| [`AIC_LaneB_24GB_Implementation_2026-08-23.md:1`](AIC_LaneB_24GB_Implementation_2026-08-23.md) | **24GB + RTX5060** |
| [`21-8-24GB_OCR_Rerank_Density.md:1`](21-8-24GB_OCR_Rerank_Density.md) | **máy 24 GB + RTX 5060** |

Hai khai báo không thể cùng đúng. `ocr_meta.json` chỉ ghi `device: cuda:0` — không ghi tên
GPU hay VRAM, nên artifact **không tự phân xử được**.

**Trạng thái: `UNKNOWN`.** Không OCR lại chỉ để lấy metadata phần cứng. Điều này **không** ảnh
hưởng tới tính hợp lệ của payload — `expected == got` trên cả 873 video, 0 error — nhưng nó
ảnh hưởng tới việc ngoại suy thời gian chạy sang máy khác, nên phải ghi ra. Người giữ máy
xác nhận được thì cập nhật vào đây, không sửa hai file gốc.

Con số **duy nhất** đo được về hiệu năng: `ocr_seconds_all_runs: 35 557,41` (≈9,88 giờ) cho
177 321 keyframe, tức ≈0,20 s/keyframe — trên GPU nào thì `UNKNOWN`.

---

## 3. LB-P202 — bản dịch thiếu sidecar

`data/eval/queries_p1_vi2en_vinai.jsonl`
(`sha256 a0f8a1ef76b85c5a326e180d0285486e8252ce7f5813d3c3b6fea736b802ead4`, 25 dòng, 25/25 có
`query_en`).

**Có:** `source`, `source_sha256` từng câu, `provenance: btc_package_2026`. Nên nguồn *tiếng
Việt* truy được đầy đủ.

**Không có:** bất kỳ key nào về model dịch, config, hay human review — đã kiểm toàn bộ tập
key: `context_vi, event_labels, events_en, events_vi, id, provenance, query_en, query_vi,
raw, source, source_sha256, type`.

| Mục | Trạng thái |
|---|---|
| Tên model dịch | `vinai` **theo tên file**, không có field nào xác nhận |
| Revision/checkpoint | **UNKNOWN** |
| Config sinh (beam, max_len…) | **UNKNOWN** |
| Human review của `query_en` | **UNKNOWN** — không có field, không có ghi chú |

Ảnh hưởng: `query_en` là input của arm1 và arm2 trong mọi baseline. Một bản dịch không truy
được revision nghĩa là baseline không tái lập được **hết đường** — dừng ở ranh giới bản dịch.
Không dịch lại chỉ để backfill metadata; ai chạy bản dịch xác nhận được thì thêm vào đây.

---

## 4. Ảnh hưởng tới cổng ra của Làn B

| Cổng | Kết luận |
|---|---|
| Payload integrity | **Không ảnh hưởng** — 177 321/177 321, 0 error, hash khớp |
| Input provenance | **Đóng được** — map và keyframes đã hash |
| Producer code/config | **UNKNOWN có ghi nhận** — không recover được, đã vào `Problem.md` |
| Phần cứng | **UNKNOWN có ghi nhận** — P2, không chặn |
| Bản dịch | **UNKNOWN có ghi nhận** — P2, nhưng chặn tái lập hết đường |

Theo luật của review §9, một P0 còn `UNKNOWN` thì bàn giao phải nói rõ; xem
[báo cáo bàn giao](AIC_LaneB_PreT32_Remediation_2026-08-23.md) để biết kết luận GO/NO-GO.
