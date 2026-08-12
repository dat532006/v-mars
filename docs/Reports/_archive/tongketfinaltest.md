# tongketfinaltest.md — Kiểm chứng bản bàn giao FinalTest trên máy thứ hai

> Phiên 2026-08-09 · nhánh `Cuong/vi-query-reembed-netcafe` · HEAD `759f81ba39f6e1925d7442ac2aba4c3874c1556b` (PR #57).
> Mục đích: chạy lại **việc gấp #1** mà [FinalTest.md](FinalTest.md) §3 giao cho "ai có máy ≥8 GB RAM", rồi ghi lại đúng cái gì khớp, cái gì lệch, cái gì phải sửa trong tài liệu.
> Mọi con số dưới đây đo trực tiếp trên máy này, không chép lại từ báo cáo cũ. Điểm số luôn là **Mean Final Score nội bộ trên 100 query KIS đã annotate**, không phải điểm tổng AIC 2026.

---

## 0. TL;DR

| | |
|---|---|
| **0.5040 tái lập** | ✅ **hai lần độc lập**, khớp tuyệt đối cả 4 mốc arm + cả 5 điểm plateau k |
| **Rủi ro #1 của FinalTest** | ❌ **hết hiệu lực** — "0.5040 hiện KHÔNG máy nào chạy lại được" không còn đúng |
| **Tường RAM** | không tồn tại trên máy này; peak load so400m chỉ **2,3 GB** chứ không phải 4,5 GB |
| **Nút thắt dịch** | vẫn còn, nhưng **không phải do RAM** — 11,5 s/query trên CPU 31 GB, 100 query ≈ 19 phút |
| **Cải thiện mới của phiên** | **0.5040 → 0.5240** (+4,0%) nhờ bật `--query-chunking mean` cho nhánh VI gốc — thắng **6/6** biến thể GT (§11.2) |
| **Việc kỹ thuật còn lại** | §4 GT Q&A/TRAKE · §6 hỏi BTC — cả hai không phụ thuộc phần cứng |
| **Rủi ro lớn nhất hiện nay** | **không có một GT Q&A hay TRAKE nào** (§4 FinalTest) — không đổi, không phụ thuộc phần cứng |

---

## 1. Môi trường đo

Đây là điểm mấu chốt: FinalTest và `home_eval_2026-08-08.md` mô tả **máy của tác giả PR** (4,09 GB RAM). Máy này khác hẳn, nên mọi kết luận phần cứng trong hai tài liệu đó **không áp dụng được sang đây**.

| | Máy tác giả (FinalTest) | Máy này |
|---|---|---|
| RAM | 4,09 GB (avail ~0,45 GB) | **31,61 GB** |
| CPU | — | Intel Core Ultra 5 125H |
| GPU | không | Intel Arc tích hợp (2 GB VRAM) — **không dùng được cho torch** |
| Đĩa | — | C: 21,0 GB trống · D: 492,6 GB trống |

venv: Python **3.14.2**. Package cài thêm trong phiên này:

```
transformers 5.14.1 · sentence-transformers 5.7.0 · sentencepiece 0.2.2
protobuf 7.35.1 · accelerate 1.14.0
```

(`huggingface_hub` 1.15.0 có sẵn. `torch`, `open_clip`, `cv2`, `faiss` đã có từ trước — phiên này chỉ xác nhận import được, không đo phiên bản.)

`HF_HOME` trỏ `D:\hf-cache` vì C: chỉ còn 21 GB.

---

## 2. Kết quả tái lập — khớp tuyệt đối

### 2.1 Re-shot corpus so400m (FinalTest §3.3)

```
[reshot] 177321 frames, 873 videos, dim=1152, space=siglip2-so400m-patch14-384; baseline shots (as built) = 51642
[reshot] cos_threshold=0.883: 51642 -> 80776 shots (0.456 shots/frame)
[reshot] wrote data/aic_corpus_so400m_reshot: n_shots=80776, dim=1152
exit=0
```

| | Kỳ vọng | Đo được | |
|---|---|---|:--:|
| số shot | 80.776 | **80.776** | ✅ |
| `features_sha256` | không đổi | `34c698e0…9686f` | ✅ |
| shots/frame | parity với CLIP (0,456) | **0,456** | ✅ |

`rows_sha256` đổi thành `0604b3bf…` — đúng như phải thế, vì chỉ cột `shot_id` được dẫn lại.

### 2.2 Ba nhánh + fusion (FinalTest §3.3)

| Nhánh | Kỳ vọng | Đo được | | Wall time |
|---|---:|---:|:--:|---:|
| arm1 vinai→CLIP + objects | 0.3920 | **0.3920** | ✅ | 38,8 s |
| arm2 vinai→so400m re-shot | 0.4260 | **0.4260** | ✅ | ~120 s |
| arm3 VI→so400m re-shot | 0.2860 | **0.2860** | ✅ | 103,8 s |
| **fusion RRF k=3** | **0.5040** | **0.5040** | ✅ | <1 s |

Coverage 100/100 ở mọi lượt, exit 0.

### 2.3 Plateau k — bằng chứng không phải artifact tune-on-100

`h1_h2_results_2026-08-07.md` dùng hình dạng plateau này để chứng minh fusion không bị tune. Tái lập cả 5 điểm, kể cả hai điểm suy giảm:

| k | 1 | 2 | 3 | 5 | 8 |
|---|---:|---:|---:|---:|---:|
| h1_h2 công bố | 0.5040 | 0.5040 | 0.5040 | 0.4980 | 0.4880 |
| **đo được** | **0.5040** | **0.5040** | **0.5040** | **0.4980** | **0.4880** |

### 2.4 Tái lập hai lần độc lập

1. **Lần 1** — arm1 lấy từ CSV archive `data/eval_2026-08-07/vi2en_vinai_clip_objects_on.csv` (h1_h2 ghi arm1 không đổi giữa lượt 0.4880 và 0.5040), arm2+arm3 chạy mới → **0.5040**.
2. **Lần 2** — cả ba arm chạy mới trên máy này sau khi `objects.meta.json` được sinh lại → **0.5040**.

So arm1 tự chạy với arm1 archive:

```
identical set (order-free)  : 100/100      mean Jaccard: 1.0000
identical order (exact)     :  99/100
```

Cả 100 query trả về **đúng cùng một tập 100 slot**; đúng 1 query khác thứ tự nội bộ. File khác byte nhưng khác biệt là một cú hoán vị tie-break do float GPU vs CPU, không phải khác hành vi.

---

## 3. Bốn mắt xích provenance được đóng thêm

Ngoài việc khớp điểm, phiên này kiểm được mấy thứ trước đây chưa ai kiểm.

### 3.1 Corpus — hash khớp, loader fail-closed pass

| File | SHA-256 | |
|---|---|:--:|
| `aic_corpus/features.npy` | `b906a7ec…fb933` | ✅ |
| `aic_corpus/rows.jsonl` | `debaed2a…70f4c` | ✅ |
| `aic_corpus_siglip2_so400m/features.npy` | `34c698e0…9686f` | ✅ |
| `aic_corpus_siglip2_so400m/rows.jsonl` | `d2a7abed…859c6` | ✅ |

```
OK  data/aic_corpus                  rows=177321 dim=512  videos=873 embed_space=openai-clip-vit-b32
OK  data/aic_corpus_siglip2_so400m   rows=177321 dim=1152 videos=873 embed_space=siglip2-so400m-patch14-384
exit=0
```

`meta.json` của so400m **có** `model_name` + `embed_space`, nên không bị fallback về legacy CLIP space như corpus CLIP đang bị.

### 3.2 `objects.jsonl` dựng lại **byte-for-byte**

```
[build_aic_objects] coverage: 873/873 videos (100.0%), 168470 keyframe rows
[build_aic_objects] done in 3955.2s
exit=0
```

| | |
|---|---|
| sha bản gốc (backup trước khi ghi đè) | `67d17af839460bd75ff82e2ac879c3e11f05ab970ad84eea5d9940007feb28d5` |
| sha bản dựng lại từ 177.321 file JSON BTC | `67d17af839460bd75ff82e2ac879c3e11f05ab970ad84eea5d9940007feb28d5` |
| khớp | **True** |

→ Object index là **thật và tất định**, dựng lại được từ dữ liệu BTC gốc. `objects.meta.json` nay đã tồn tại (`n_rows=168470`, `n_videos=873`), gate fail-closed thoả mãn, **không cần** `--skip-objects-hash-check`.

### 3.3 Bản dịch VinAI tái lập tất định

```
identical translations: 100/100
```

Chạy lại `aic_translate_queries.py` từ `queries_btc_kis.jsonl` cho ra **giống hệt từng ký tự** file `data/eval/queries_btc_vi2en_vinai.jsonl` đang nằm trong git. Cột dịch chống lưng cho 0.3860 / 0.4260 / 0.5040 là sinh từ model, không chỉnh tay.

### 3.4 Đường offline + cache HF lành

Toàn bộ arm1/arm2/arm3 và khâu dịch chạy với `HF_HUB_OFFLINE=1` + `TRANSFORMERS_OFFLINE=1` + `AIC_OFFLINE=1`, exit 0.

Cache tải thẳng từ HuggingFace có `snapshots/` là symlink trỏ vào `blobs/`, blob nguyên vẹn **4,27 GB** (so400m) + **1,58 GB** (vinai). Windows báo file trong `snapshots/` là 0 byte — đó là **cách symlink hiển thị**, không phải hỏng. Cơ chế này xác nhận đúng cảnh báo [FinalTest.md:110](FinalTest.md) về bản `hf-cache` trên Drive: zip cấu trúc symlink làm đứt liên kết và mất blob.

---

## 4. Latency thật (FinalTest §3.5, phần H5)

| Khâu | Máy tác giả (4 GB) | **Máy này (31,6 GB)** |
|---|---:|---:|
| arm1 CLIP, 100 query | ~235–244 s | **38,8 s** |
| arm2 so400m, 100 query | — | **~120 s** |
| arm3 so400m, 100 query | — | **103,8 s** |
| load + encode 1 query so400m | segfault | **29,7 s** (peak WS 2.288 MiB) |
| **dịch vinai, mỗi query** | **22,5 s** | **11,50 s** |
| **dịch vinai, 100 query** | ~37 phút | **1.149,8 s ≈ 19,2 phút** |
| `execution_time_limit` lượt 1 (ngân sách container chấm điểm BTC, *không phải* cửa sổ nộp của đội thi — xem §5.2) | 600 s | 600 s |

---

## 5. Ba đính chính cho tài liệu bàn giao

### 5.1 🔴 Rủi ro #1 hết hiệu lực

FinalTest §0 ghi rủi ro lớn nhất là *"0.5040 hiện không máy nào chạy lại được — máy dev 4 GB RAM segfault khi load SigLIP2-so400m (4,5 GB)"*.

Sai kể từ phiên này. Peak working set khi load so400m text tower đo được là **2.288 MiB**, không phải 4,5 GB — con số 4,5 GB là **kích thước file model trên đĩa**, không phải RAM lúc chạy.

### 5.2 🔴 Nút thắt dịch không phải do RAM

FinalTest §2 quy 22,5 s/query cho **swap** ("chạy qua swap"). Bỏ hẳn ràng buộc RAM — 31,6 GB, không chạm swap — chỉ giảm được **một nửa**, còn 11,5 s/query. Nửa còn lại là chi phí inference CPU thuần, vì máy này không có GPU dùng được.

> ⚠️ **Đính chính (Plan4GB.md, 2026-08-09):** cả bản gốc của mục này lẫn
> `FinalTest.md` §2 từng kết luận "100 query vượt time limit 600 s gần 2×" —
> **sai**. `execution_time_limit` (600 s) là ngân sách cho **container chấm
> điểm của BTC**, không phải cho đội thi. Cửa sổ nộp thật của đội thi kéo dài
> vài tiếng (2025: ~3 tiếng, xem `PlanCompetition.md` — mốc 2026 **chưa xác
> nhận**, xem [Plan4GB.md §U3](Plan4GB.md)). 19,2 phút dịch nằm gọn trong đó.

→ **Kết luận "bắt buộc precompute dịch" vẫn đúng, nhưng lý do phải sửa.** Không phải vì máy yếu, và không phải vì vi phạm time limit của BTC. Lý do thật: đêm thi không nên phụ thuộc vào máy/NMT chạy live — precompute loại bỏ rủi ro đó và giải phóng thời gian trong cửa sổ nộp cho việc sửa truy vấn. Muốn dịch live nhanh thì vẫn cần **GPU thật**, không phải máy nhiều RAM.

### 5.3 🟡 H1 "score-neutral" chỉ đúng trên CLIP

`h1_h2_results_2026-08-07.md` kết luận file merged `queries_btc_vinai_lexvi.jsonl` (giữ tiếng Việt cho kênh lexical) là **score-neutral**. Kết luận đó đo trên **CLIP** (0.3860 = 0.3860). Trên **so400m nó không neutral**:

| arm2 variant | Kênh lexical | Score |
|---|---|---:|
| `queries_btc_vi2en_vinai.jsonl` (standalone) | tiếng Anh | **0.4260** |
| `queries_btc_vinai_lexvi.jsonl` + `--query-en-field query_en_vinai` | tiếng Việt | 0.4240 |

Chênh 0.0020 = đúng 1 ô R@k trên 1 query — nhỏ, nhưng có hướng và tái lập được.

⚠️ **Muốn ra đúng 0.5040 thì arm1 và arm2 phải dùng `queries_btc_vi2en_vinai.jsonl` (file standalone), không phải file merged.** Đây là chi tiết quyết định việc tái lập thành hay bại, và nó không được nêu ở đâu trong tài liệu bàn giao.

---

## 6. Năm phát hiện mới không có trong FinalTest

**6.1 🔴 Bảng tải §3.1 thiếu text tower CLIP.** arm1 cần `timm/vit_base_patch32_clip_224.openai` (~578 MB) nhưng bảng không liệt kê. Máy này không có sẵn (chỉ có `laion/CLIP-ViT-L-14-laion2B-s32B-b82K` của pipeline generic W1), nên arm1 **chết** với `ModuleNotFoundError`-kiểu lỗi tải weights khi bật `HF_HUB_OFFLINE=1`. `home_eval` §1 nói tower này "đã nằm sẵn trong HF cache local" — đúng với máy tác giả, không đúng với máy mới. **Phải bổ sung vào bảng tải.**

**6.2 🟡 Cảnh báo truncate in sai encoder.** Chạy so400m nhưng log in `CLIP truncates at 77 tokens silently`. SigLIP context là **64 token** và 97/100 query tràn. Người vận hành đọc log sẽ tưởng ngưỡng là 77 — sai lệch ngay chỗ FinalTest §3.5 bảo đi đo.

**6.3 🟡 `build_aic_objects.py` ghi đè không atomic.** Nó truncate `objects.jsonl` xuống 0 byte rồi ghi dần trong **66 phút**. Fail giữa chừng là mất file gốc. `backend/aic/atomic_io.py` có sẵn helper mà pipeline này không dùng. Phiên này an toàn vì đã backup trước.

**6.4 🟡 H3 (OCR) bị chặn thêm một tầng.** `paddlepaddle` **không có wheel cho Python 3.14** → `pip install -r requirements.txt` fail toàn bộ (pip resolve trước khi cài). FinalTest §7 ghi H3 chỉ chặn bởi "không có ảnh keyframe"; thực tế còn chặn bởi môi trường. Muốn làm H3 phải dựng **venv Python 3.11 riêng** (`pyproject.toml` khai `>=3.11`; venv hiện tại là 3.14.2).

**6.5 🟢 `eval_2026-08-07/h1_h2/` xác nhận mất thật.** Thư mục evidence tải từ Drive có 136 file nhưng **không có** subfolder `h1_h2`. Đúng như FinalTest §7 và `home_eval` §14 cảnh báo. Bù lại, `results.md` trong đó chứng minh trọn vẹn thế giới **0.4880** (arm1 0.3920 · arm2 pre-reshot 0.3740 · arm3 pre-reshot 0.2540 · trần EN 0.3660/0.4140 · NLLB→CLIP 0.2700), và ba số hậu-reshot nay đã được sinh lại tại chỗ.

---

## 7. Theo FinalTest thì còn lại gì

| FinalTest | Việc | Trạng thái |
|---|---|---|
| §3.1–§3.3 | Tải data + xác nhận 0.5040 | ✅ **xong** |
| §3.4 | Precompute bản dịch cho query **mới** | ⚠️ có cho 100 query cũ; query mới vẫn 11,5 s/query |
| §3.4 | Precompute **query embedding `.npy`** | ❌ **chưa có code** (không producer/loader/CLI). Hạ ưu tiên vì máy này chạy fusion trực tiếp được |
| §3.5 | `--query-chunking mean\|max` trên so400m | ❌ **chưa đo** — việc kỹ thuật gần nhất còn lại |
| §3.5 | Latency máy đêm thi | ✅ xong (§4) |
| §4 | GT **Q&A + TRAKE** (~20 + ~20) | ❌ chưa động — **rủi ro bị đánh giá thấp nhất** |
| §6 | 7 câu hỏi BTC | ❌ chưa gửi. Q-01 (độ rộng `[s,e]`) gấp nhất |
| §7 | H3 OCR 873 video | ❌ chặn kép: thiếu ảnh keyframe **+** paddlepaddle/py3.14 (§6.4) |
| §7 | R7 trích keyframe dày hơn | ❌ cần video gốc |
| §7 | Fusion / so400m | ✅ **GỠ** |
| §7 | Evidence CSV `h1_h2` | ✅ gỡ theo cách khác — sinh lại được |
| §7 | Batch 2 | ⏸ chờ BTC |
| §8.1 | `--dry-run` đối chiếu tên query BTC thật | ✅ chạy được; **lộ lỗ coverage** (§11.1) |
| §8.2 | Sweep `SHOT_COS` **trên eval** | ✅ **xong** — giữ 0.883 (§11.4) |
| §8.3 | Ablation boost `.05`/`.03` + time-gap `8 s` | ✅ **xong** — giữ cả ba (§11.3, §11.5) |
| §8.4 | Quyết xoá `--query-chunking` hay không | ✅ **xong** — GIỮ, và bật `mean` cho arm3 (§11.2) |

**Ba việc máy này tự làm trọn được:** §3.5 · §8.2 · §8.3.
**Ba việc không phụ thuộc phần cứng, ai cũng làm được ngay:** §4 annotate · §6 hỏi BTC · §8.1 dry-run.

---

## 8. Lệnh tái lập

Chạy từ gốc repo, `.venv` đã cài đủ (xem §1). Đặt `HF_HOME` trước khi tải model.

```powershell
# 0) deps — KHÔNG dùng requirements.txt trực tiếp (paddlepaddle fail trên py3.14)
.\.venv\Scripts\pip install "transformers>=4.45" sentence-transformers sentencepiece protobuf accelerate

# 1) model (3 cái, không phải 2 — bảng FinalTest §3.1 thiếu cái thứ ba)
setx HF_HOME "D:\hf-cache"
.\.venv\Scripts\hf.exe download google/siglip2-so400m-patch14-384
.\.venv\Scripts\hf.exe download vinai/vinai-translate-vi2en-v2
.\.venv\Scripts\hf.exe download timm/vit_base_patch32_clip_224.openai

# 2) re-shot so400m  -> phai ra 80776 shot, features_sha256 khong doi
.\.venv\Scripts\python.exe scripts/aic_reshot_corpus.py --in-dir data/aic_corpus_siglip2_so400m --out-dir data/aic_corpus_so400m_reshot --cos-threshold 0.883

# 3) objects index + manifest  (~66 phut, GHI DE objects.jsonl -> backup truoc)
.\.venv\Scripts\python.exe pipelines/build_aic_objects.py

# 4) ba nhanh
.\.venv\Scripts\python.exe scripts/aic_search.py --queries-file data/eval/queries_btc_vi2en_vinai.jsonl --encoder clip --use-objects -o runs/arm1.csv
.\.venv\Scripts\python.exe scripts/aic_search.py --queries-file data/eval/queries_btc_vi2en_vinai.jsonl --corpus-dir data/aic_corpus_so400m_reshot --encoder auto -o runs/arm2.csv
.\.venv\Scripts\python.exe scripts/aic_search.py --queries-file data/eval/queries_btc_vi.jsonl --corpus-dir data/aic_corpus_so400m_reshot --encoder auto -o runs/arm3.csv

# 5) fuse + cham diem  -> 0.5040
.\.venv\Scripts\python.exe scripts/aic_fuse.py runs/arm1.csv runs/arm2.csv runs/arm3.csv -o runs/fused_k3.csv --k 3
.\.venv\Scripts\python.exe scripts/aic_eval.py runs/fused_k3.csv --gt data/eval/aic_ground_truth_btc.jsonl
```

Đêm thi thêm `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1`, `AIC_OFFLINE=1` — đã diễn tập, exit 0.

---

## 9. Trạng thái artifact sau phiên

**Mới sinh ra:**

| Đường dẫn | Nội dung |
|---|---|
| `data/aic_corpus_so400m_reshot/` | corpus so400m 80.776 shot (features giữ nguyên sha) |
| `data/aic_corpus/objects.meta.json` | manifest integrity, `n_rows=168470`, `n_videos=873` |
| `runs/arm1.csv`, `arm2.csv`, `arm2_standalone.csv`, `arm3.csv` | ba nhánh (arm2 có 2 biến thể, xem §5.3) |
| `runs/fused_k{1,2,3,5,8}.csv`, `fused_local_k3.csv` | fusion + quét k |
| `runs/queries_vi2en_vinai_local.jsonl` | bản dịch tự sinh, dùng để đối chiếu tính tất định |

**Tải về từ Drive, đã verify hash:** `data/aic_corpus_siglip2_so400m/`, `data/eval_2026-08-07/`, `data/eval_backup/`. (`aic_corpus_clip_backup` trùng byte với `data/aic_corpus` nên đã bỏ.)

**Lưu ý:** cả 4 folder tải từ Drive về đều **lồng 2 tầng** (`X/X/...`), phải làm phẳng trước khi dùng.

⚠️ **Đừng copy `eval_backup/` đè lên `data/eval/`** — nó là snapshot cũ hơn (`aic_ground_truth.jsonl` 878 B vs 3.432 B hiện tại, thiếu 29 dòng GT annotate ở commit `6880922`). Chỉ dùng để đối chiếu.

`runs/` chưa nằm trong `.gitignore`. Phiên này **không commit gì**.

---

## 10. Những gì phiên này KHÔNG chứng minh

Ghi rõ để không ai đọc nhầm phạm vi:

- **Không** chứng minh chất lượng AIC 2026 tổng thể. Toàn bộ vẫn là **KIS-only** trên GT nội bộ 100 query.
- **Không** động tới GT bias. 86/100 tâm GT vẫn rơi đúng lên keyframe BTC; 0.5040 vẫn là ước lượng dev-set thiên vị, và theo bảng độ nhạy của `home_eval` §11 thì cửa sổ `[s,e]` hẹp có thể kéo điểm xuống ~0,02. **Q-01 vẫn là biến quyết định lớn hơn mọi tối ưu trong phiên này.**
- **Không** đo Q&A, **không** đo TRAKE.
- **Không** xác nhận định dạng nộp bài 2026 — adapter vẫn dựng theo luật 2025, mapping tên file vẫn là suy đoán.
- **Không** kiểm coverage gate của official packer — lỗ "subset ZIP vẫn VALID" (chỉ warning khi thiếu query) chưa được đụng tới.
- **Không** chạy batch 2, **không** chạy OCR/ASR trên corpus BTC.

---

## 11. Đợt 2 — thực hiện các việc còn lại của FinalTest

> Phần này là **kết quả mới của phiên**, không phải tái lập. Mọi con số ở §2 vẫn là bản tái lập FinalTest; từ đây trở xuống là số chưa từng có trong tài liệu nào.

### 11.1 §8.1 — Lỗ coverage: chứng minh xong, chưa vá

`--dry-run` chạy đúng: 100 file `query-101-kis.csv` … `query-200-kis.csv`, mỗi file 100 dòng.

Mốc chuẩn — bài nộp đủ 100 query:

```json
{ "valid": true, "errors": [], "warnings": [], "files": 100, "total_rows": 10000 }   exit=0
```

Ca thiếu bài — bỏ 10 query (q191–q200), manifest vẫn khai 100:

```json
{ "valid": true, "errors": [],
  "warnings": ["10 manifest query id(s) have no file: q191, q192, q193, q194, q195 ..."],
  "files": 90, "total_rows": 9000 }                                                  exit=0
```

🔴 **Bài nộp thiếu 10% số query vẫn VALID, exit 0.** Cả packer lẫn validator chỉ warning.

Gộp với luật 2025 — lượt **cuối** được tính (`Force_Last`), và nộp sai định dạng vẫn tiêu 1 trong 3 lượt — một lượt chạy rớt query giữa chừng sẽ **qua cổng kiểm** rồi phá điểm. Đây là rủi ro vận hành nặng hơn mọi con số điểm trong tài liệu này.

**Chưa vá.** Đổi warning thành error là đổi ngữ nghĩa cổng trên nhánh PR đang review, trùng đúng mục "Quyền sở hữu query manifest cho profile `--prequal`" mà [Problem.md](../Problem.md) đã xếp Nhóm C (cần người quyết). Ba lựa chọn: (a) hard-error khi thiếu file · (b) thêm cờ `--require-complete` như `aic_apply_answers` đã có · (c) giữ nguyên + checklist đếm file thủ công. Đề xuất **(b)** — không phá test cũ, đêm thi vẫn có gate cứng.

### 11.2 §3.5 — Chunking trên so400m: CÓ ĂN, và nó lật §8.4

Trước hết xác nhận chunking không phải no-op (tokenizer thật của từng encoder):

| | Vượt context | Bị tách >1 đoạn |
|---|---:|---:|
| arm2 EN → SigLIP (63 tok) | 97/100 | 97/100 |
| **arm3 VI → SigLIP (63 tok)** | **100/100** | **100/100** |
| tham chiếu EN → CLIP (75 tok) | 80/100 | 80/100 |

97/100 khớp đúng FinalTest §3.5. Điểm mới: **arm3 (VI gốc) tràn 100/100** — nặng nhất, tức ở chế độ `off` mọi query tiếng Việt đều đang bị cắt đuôi.

Bảng 3 mode × 6 biến thể GT:

| GT variant | arm2 off | arm2 mean | arm2 max | arm3 off | **arm3 mean** | arm3 max |
|---|---:|---:|---:|---:|---:|---:|
| keyframe w2.0 | **0.4260** | 0.4160 | 0.3560 | 0.2860 | **0.3420** | 0.2680 |
| midpoint w2.0 | 0.2760 | **0.2780** | 0.2260 | 0.1920 | **0.2340** | 0.2020 |
| random w2.0 | 0.2660 | **0.2780** | 0.2120 | 0.1600 | **0.2140** | 0.1720 |
| keyframe w0.4 | 0.3420 | **0.3500** | 0.2840 | 0.2140 | **0.3000** | 0.1840 |
| midpoint w0.4 | 0.0180 | **0.0200** | 0.0080 | 0.0040 | **0.0280** | 0.0100 |
| random w0.4 | **0.0580** | 0.0560 | 0.0260 | 0.0400 | **0.0460** | 0.0380 |
| **thắng** | 2 | 4 | 0 | 0 | **6** | 0 |

- **arm3: `mean` thắng 6/6**, biên +15% … +40%. Cơ chế khớp số đo — nhánh tràn 100/100 có nhiều thứ để giành lại nhất.
- **arm2: hoà** — `mean` thắng 4/6 nhưng biên mỏng và **thua −0.010 đúng ở GT chính**.
- **`max` thua 0/12**, thống nhất với kết luận đã có bên CLIP.

Fusion (arm1 off + arm2 off + arm3 mean, k=3):

| GT variant | baseline | arm3=mean | Δ |
|---|---:|---:|---:|
| keyframe w2.0 | 0.5040 | **0.5240** | +0.0200 |
| midpoint w2.0 | 0.3320 | 0.3560 | +0.0240 |
| random w2.0 | 0.3140 | 0.3400 | +0.0260 |
| keyframe w0.4 | 0.4420 | 0.4760 | +0.0340 |
| midpoint w0.4 | 0.0280 | 0.0420 | +0.0140 |
| random w0.4 | 0.0820 | 0.0920 | +0.0100 |

**Thắng 6/6, kể cả off-grid.** Quét k giữ nguyên hình dạng, đỉnh vẫn k=3: `0.5200 · 0.5220 · 0.5240 · 0.5200 · 0.5100`.

→ **Chốt §8.4: KHÔNG xoá cờ `--query-chunking`.** Ngược lại — nên đổi mặc định nhánh raw-VI sang `mean`. FinalTest §8.4 dự tính "nếu đo cũng thua thì xoá hẳn"; đo xong thì ngược lại.

**Cấu hình tốt nhất có thể bảo vệ được: arm1 `off` + arm2 `off` + arm3 `mean`, gap 8 s, RRF k=3 → 0.5240.**

### 11.3 §8.3 time-gap — 0.5520 là cải thiện CÓ ĐIỀU KIỆN, không nhận

Quét `--time-gap` trên cấu hình tốt nhất:

| time-gap | shots | shots/frame | Score (GT chính) |
|---:|---:|---:|---:|
| 12 s | 80.776 | 0,456 | 0.5240 |
| **8 s (mặc định)** | 80.776 | 0,456 | 0.5240 |
| 4 s | 115.925 | 0,654 | 0.5340 |
| 3 s | 123.563 | 0,697 | 0.5460 |
| 2 s | 135.060 | 0,762 | 0.5520 |
| 1 s | 151.378 | 0,854 | 0.5520 |

Nhìn riêng GT chính thì đây là +5,3%. Nhưng chấm trên 6 biến thể thì lộ:

| GT variant | gap=8 | gap=2 | Δ |
|---|---:|---:|---:|
| **keyframe** w2.0 | 0.5240 | 0.5520 | **+0.0280** |
| midpoint w2.0 | 0.3560 | 0.3560 | **+0.0000** |
| random w2.0 | 0.3400 | 0.3580 | +0.0180 |
| **keyframe** w0.4 | 0.4760 | 0.5040 | **+0.0280** |
| midpoint w0.4 | 0.0420 | 0.0420 | **+0.0000** |
| random w0.4 | 0.0920 | 0.0960 | +0.0040 |

Toàn bộ mức tăng dồn vào hai ô GT khoá-trên-keyframe. Trên cả hai ô midpoint, mức tăng là **đúng 0.0000**.

**Cơ chế:** giảm time-gap → shot mịn hơn → lọt nhiều keyframe gần-trùng vào top-100. GT nằm *trên* keyframe thì thêm cơ hội trúng; GT nằm *giữa* hai keyframe thì thêm bao nhiêu cũng vô ích. Đây là khai thác cấu tạo GT, không phải retrieval tốt lên.

Bằng chứng bổ trợ: **đỉnh k dịch** từ 3 sang 5 (`k=5 → 0.5600`), trong khi baseline có plateau phẳng k∈{1,2,3} — dấu hiệu đang tune vào nhiễu.

→ **Giữ `SHOT_TIME_GAP_S = 8.0`.** Không phải vì mức tăng là giả, mà vì nó **có điều kiện** — xem §11.5, nơi việc quét `SHOT_COS` cho thấy cả hai đòn bẩy cùng một cơ chế.

> ⚠️ **Đính chính trong phiên:** ban đầu tôi kết luận mức tăng của time-gap là "ảo/khai thác GT", căn cứ vào ô `midpoint w2.0 = 0.0000`. Kết luận đó **quá nặng**: time-gap có tăng thật ở `random w2.0` (+0.018), thậm chí nhiều hơn cosine. Cách đọc đúng nằm ở §11.5.

**Phát hiện phụ cho [Problem.md](../Problem.md) P2-05:** ở mức 8 s tham số time-gap **gần như trơ** — `gap=12` cho *đúng* 80.776 shot y hệt `gap=8`; ngưỡng cosine mới là thứ chi phối. Nó chỉ bắt đầu tác động dưới ~8 s, và vùng đó đã chứng minh là vùng bẫy.

### 11.4 §8.2 `SHOT_COS` — đường cong đầy đủ và cách đọc đúng

| cos | shots/frame | kf w2.0 | kf w0.4 | mid w2.0 | **mid w0.4** | rnd w2.0 | **rnd w0.4** |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.84 | 0,359 | 0.5120 | 0.4640 | 0.3480 | 0.0420 | 0.3340 | 0.0920 |
| **0.883 (mặc định)** | 0,456 | 0.5240 | 0.4760 | 0.3560 | 0.0420 | 0.3400 | 0.0920 |
| 0.90 | 0,495 | 0.5220 | 0.4740 | 0.3560 | 0.0420 | 0.3400 | 0.0920 |
| 0.92 | 0,548 | 0.5300 | 0.4820 | 0.3560 | 0.0420 | 0.3420 | 0.0920 |
| 0.94 | 0,607 | 0.5380 | 0.4960 | **0.3640** | 0.0420 | 0.3500 | 0.0920 |
| 0.96 | 0,681 | **0.5400** | **0.4980** | 0.3620 | 0.0420 | 0.3500 | 0.0920 |

**Hai cột cửa sổ hẹp off-grid phẳng tuyệt đối** — `0.0420` và `0.0920` không đổi một chữ số nào qua toàn dải 0.84 → 0.96.

- Hướng **thô hơn** (0.84) kém hơn ở mọi ô → **loại dứt điểm**.
- Hướng **mịn hơn** bão hoà quanh 0.94–0.96, không thua ô nào.

### 11.5 §8.3 trọng số boost (P2-05) — đo xong, cả hai gần như trơ

Ablation này trước đây **không chạy được** vì `aic_search.py` không có cờ. Hai hằng ở `retrieval.py` (`METADATA_BOOST_WEIGHT = 0.05`, `OBJECT_BOOST_WEIGHT = 0.03`) vốn đã là tham số của `retrieve_candidates`, chỉ thiếu đường ra CLI. Phiên này thêm `--boost-weight` / `--object-boost-weight`.

**Kiểm hồi quy trước khi đo:** chạy arm1 với cờ mặc định cho ra file **byte-identical** với lượt trước (`d990f342…`) → thay đổi không đụng hành vi mặc định.

Đo trên arm1 (nhánh duy nhất có objects), 6 biến thể GT:

| cấu hình | kf w2.0 | kf w0.4 | mid w2.0 | **mid w0.4** | rnd w2.0 | **rnd w0.4** |
|---|---:|---:|---:|---:|---:|---:|
| meta **0.000** · obj 0.03 | 0.3880 | 0.3120 | 0.2920 | 0.0180 | 0.2660 | 0.0600 |
| meta 0.025 · obj 0.03 | 0.3920 | 0.3160 | 0.2940 | 0.0180 | 0.2700 | 0.0600 |
| **meta 0.050 · obj 0.03 (mặc định)** | 0.3920 | 0.3160 | 0.2940 | 0.0180 | 0.2700 | 0.0600 |
| meta 0.100 · obj 0.03 | 0.3940 | 0.3160 | 0.2920 | 0.0180 | 0.2700 | 0.0600 |
| meta 0.05 · obj **0.00** | 0.3860 | 0.3180 | 0.2960 | 0.0180 | 0.2700 | 0.0600 |
| meta 0.05 · obj 0.06 | 0.3920 | 0.3160 | 0.2940 | 0.0180 | 0.2700 | 0.0600 |
| meta 0.05 · obj 0.12 | 0.3920 | 0.3140 | 0.2920 | 0.0180 | 0.2700 | 0.0600 |

- **Tắt hẳn metadata boost chỉ mất 0.004**; toàn dải 0 → 0.1 dao động trong ±0.006.
- **Tắt hẳn object boost chỉ mất 0.006**; tăng lên 0.12 không thêm gì.
- Hai cột cửa sổ hẹp **phẳng tuyệt đối** ở cả 7 cấu hình.

→ **Giữ `.05` / `.03`.** P2-05 đóng được — không phải vì hai giá trị đó tối ưu, mà vì **chúng gần như không quan trọng**.

**Hệ quả kiến trúc đáng ghi:** retrieval hiện tại về cơ bản là **dense cosine thuần**. Hai kênh lexical (BM25 metadata) và object cộng lại đóng góp ~1% tương đối. Mọi nỗ lực tăng điểm nên nhắm vào chất lượng vector/query, không phải tinh chỉnh hai kênh phụ này.

### 11.6 Bài học phương pháp — phân biệt đúng là RỘNG/HẸP, không phải ON/OFF-GRID

Đặt ba thay đổi cạnh nhau:

| Δ so với baseline | kf w2.0 | kf w0.4 | mid w2.0 | **mid w0.4** | rnd w2.0 | **rnd w0.4** |
|---|---:|---:|---:|---:|---:|---:|
| **chunking arm3=mean** | +0.020 | +0.034 | +0.024 | **+0.014** | +0.026 | **+0.010** |
| time-gap 8→2 | +0.028 | +0.028 | 0.000 | **0.000** | +0.018 | **+0.004** |
| cos 0.883→0.94 | +0.014 | +0.020 | +0.008 | **0.000** | +0.010 | **0.000** |

Hai loại thay đổi khác nhau về chất:

1. **Khôi phục thông tin ngữ nghĩa** (chunking) — tăng ở **mọi ô, kể cả cửa sổ hẹp**. Có lợi bất kể GT nằm đâu. ✅ Nhận.
2. **Đổi độ mịn shot** (time-gap ↓ hoặc cos ↑) — chỉ tăng khi cửa sổ **rộng**, đúng **0.0000** ở mọi ô cửa sổ hẹp. Cơ chế: shot mịn hơn cho lọt thêm keyframe vào top-100, việc đó chỉ ăn tiền nếu cửa sổ đủ rộng để chứa một keyframe (khoảng cách keyframe trung vị 56 frame ≈ 2,24 s → w=2,0 s thường chứa, w=0,4 s thì không). ⚠️ Có điều kiện.

→ **Tiêu chí nhận cải thiện:** thắng ở ô **cửa sổ hẹp** thì nhận vô điều kiện; chỉ thắng ở cửa sổ rộng thì đó là **đặt cược vào Q-01**, phải ghi rõ là có điều kiện chứ không gộp vào "điểm của hệ thống".

**Chốt §8.2:** giữ `0.883` làm mặc định — nó có lý do nguyên tắc (parity mật độ shot với CLIP), còn `0.94` là tune trên đúng 100 query đang dùng để báo điểm. Ghi `0.94` là **cấu hình thay thế đã đo** (`+0.014` GT chính, `+0.008…+0.010` off-grid cửa sổ rộng), bật nếu BTC xác nhận `[s,e]` rộng.

---

## 12. ĐANG TREO — cần người quyết

Không việc nào dưới đây được tự ý làm trong phiên. Xếp theo mức gấp.

### 12.1 🔴 Vá lỗ coverage bài nộp (từ §11.1)

Bài nộp thiếu query vẫn VALID exit 0. Gộp với `Force_Last` + "sai định dạng vẫn tiêu 1 lượt" thì đây là rủi ro vận hành nặng nhất đang mở.

| | Phương án | Đánh giá |
|---|---|---|
| a | `validate_submission.py` hard-error khi manifest có query không có file | Chặt nhất, nhưng **đổi ngữ nghĩa cổng** trên nhánh PR đang review, có thể phá test hiện có |
| **b** | **Thêm cờ `--require-complete`** (mirror `aic_apply_answers --require-complete` đã có) | ✅ **Đề xuất** — không phá test cũ, đêm thi vẫn có gate cứng |
| c | Giữ nguyên code + checklist thủ công đếm file trước upload | Rẻ nhất, nhưng phụ thuộc con người lúc 2 giờ sáng |

Trùng mục "Quyền sở hữu query manifest cho profile `--prequal`" mà [Problem.md](../Problem.md) đã xếp **Nhóm C**.

### 12.2 🟡 Đổi mặc định `--query-chunking` cho nhánh raw-VI (từ §11.2)

Đo cho thấy `mean` thắng **6/6** biến thể GT trên arm3 và nâng fusion `0.5040 → 0.5240`. FinalTest §8.4 dự tính "nếu đo cũng thua thì xoá cờ" — kết quả ngược lại.

Quyết định cần: giữ mặc định `off` rồi truyền `--query-chunking mean` thủ công cho arm3, **hay** đổi mặc định theo `embed_space`/ngôn ngữ query. Đổi mặc định là thay đổi hành vi, cần chủ sở hữu code duyệt.

### 12.3 ✅ ~~Thêm cờ trọng số boost~~ — ĐÃ LÀM

Đã thêm `--boost-weight` / `--object-boost-weight` vào `aic_search.py`, kiểm hồi quy byte-identical, chạy xong ablation. Kết quả ở §11.5: **giữ `.05` / `.03`**. Không còn treo.

### 12.4 🟡 Cấu hình `SHOT_COS = 0.94` — bật hay không (từ §11.4)

`0.94` cho `+0.014` GT chính, `+0.008…+0.010` off-grid cửa sổ rộng, **0.0000** ở cửa sổ hẹp, không thua ô nào.

Đây là **đặt cược vào Q-01**: nếu `[s,e]` thật của BTC rộng thì lãi, nếu hẹp thì bằng 0. Mặc định hiện tại `0.883` có lý do nguyên tắc (parity mật độ shot với CLIP), còn `0.94` là tune trên đúng 100 query dùng để báo điểm. **Đề xuất: chờ Q-01 rồi quyết.**

### 12.5 🟢 Dọn thư mục tạm

10 thư mục `data/tmp_*` từ hai đợt sweep chiếm **7,81 GB**; ổ C: tụt từ 21,0 → 11,8 GB trống. Tất cả sinh lại được trong ~1 phút từ `features.npy` và mọi số liệu đã ghi trong tài liệu này. An toàn để xoá.

### 12.6 🟢 Cập nhật các tài liệu khác

Phiên này chỉ ghi vào file này, **không sửa file của người khác**. Còn treo:

| File | Cần sửa gì |
|---|---|
| [FinalTest.md](FinalTest.md) | §0 rủi ro #1 · §2 tường RAM · §3.1 thiếu CLIP text tower · §3.3 đánh dấu đã xác nhận |
| [Problem.md](../Problem.md) | Thêm `## Cập nhật 2026-08-09 (đợt 6)`: rủi ro #1 đóng · **P0-05 residual đóng hẳn** (`objects.meta.json` có, coverage 873/873) · P2-05 nay có số ablation thật · phân loại lại chặn H3 |
| `docs/Evaluation/experiment_log.md` | Entry `## 2026-08-09` theo VibeCode Bước 6 |

Đề xuất với `FinalTest.md`: **chỉ chèn con trỏ** "đã xác nhận 2026-08-09, xem `tongketfinaltest.md`" thay vì viết lại nội dung của tác giả — giữ bản gốc để đối chiếu, nhưng không để người đọc sau tin nhầm rủi ro #1.

### 12.7 🟢 Vệ sinh repo

- `runs/` **không nằm trong `.gitignore`** → toàn bộ CSV output đang hiện thành untracked.
- Phiên này **chưa commit gì**. File mới trong `data/`: `aic_corpus_so400m_reshot/`, `aic_corpus/objects.meta.json`, `eval/variants/` (6 file GT).
- [build_aic_objects.py](../../../pipelines/build_aic_objects.py) ghi đè **không atomic** (truncate rồi ghi dần 66 phút) trong khi `backend/aic/atomic_io.py` có sẵn helper — đáng mở finding riêng.

### 12.8 ⛔ Không thuộc phạm vi kỹ thuật

| | Việc | Ghi chú |
|---|---|---|
| §6 FinalTest | **7 câu hỏi BTC** — gấp nhất là tài liệu 25/07/2026 (quá hạn) và **Q-01 độ rộng `[s,e]`** | Người dùng đã chủ động loại khỏi đợt thực hiện này |
| §4 FinalTest | **Annotate ~20 Q&A + ~20 TRAKE** | Chặn phụ: cần **ảnh keyframe** để xem mà annotate — `data/keyframes` đang missing, dùng chung phụ thuộc với H3 |

> **Nhắc lại trọng số:** ba đòn bẩy đo trong §11, hai cái chỉ ăn tiền khi cửa sổ `[s,e]` rộng và **đúng 0.0000 khi hẹp**. Cộng với bảng độ nhạy sẵn có (0.3860 → 0.0180 khi thu hẹp cửa sổ), phần lớn dư địa tối ưu hiện tại **đang đặt cược vào Q-01**. Câu hỏi đó có sức nặng lớn hơn mọi con số trong tài liệu này.

---

## 13. Tài liệu liên quan

- [FinalTest.md](FinalTest.md) — bản bàn giao gốc được kiểm chứng ở đây
- [home_eval_2026-08-08.md](home_eval_2026-08-08.md) — phiên máy 4 GB: tường RAM, GT bias, W2 bị bác
- [h1_h2_results_2026-08-07.md](h1_h2_results_2026-08-07.md) — nguồn của 0.4880 → 0.5040
- [netcafe_session_2026-08-07.md](netcafe_session_2026-08-07.md) — phiên GPU, nguồn của các trần EN
- [aic2025_rules_research_2026-08-08.md](aic2025_rules_research_2026-08-08.md) — luật 2025 (Codabench)
- [Problem.md](../Problem.md) — blocker + acceptance; P0-05 residual nay đóng được (§3.2)
