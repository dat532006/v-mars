# Working state — phiên máy 32GB (B3 → B7 → B5 → B4)

> Đây là **checkpoint làm việc**, không thay `Plan32GB_5Tasks_Final_Report.md` (báo cáo)
> cũng không thay plan. Mục đích duy nhất: sau `/compact` vẫn biết đang ở đâu và làm gì tiếp.
> Cập nhật sau **mỗi** mốc vật chất.

## 0. Git — trạng thái CUỐI phiên

| | |
|---|---|
| branch | `Cuong/aic-prelim-r1` |
| HEAD lúc bắt đầu phiên | `b9390fe` (local) — **đi sau remote 3 commit** |
| HEAD sau fast-forward | `4cae981` |
| **HEAD cuối phiên** | **`ac1c346`** |
| push | **PASS** (`4cae981..ac1c346`, không force) |
| CI trên `ac1c346` | **success, 5/5 job** — run [31772137713](https://github.com/dat532006/v-mars/actions/runs/31772137713) |
| PR #63 | **OPEN, chưa merge**, head `ac1c346`, title không đổi |
| comment PR | **POSTED** — [R9](https://github.com/dat532006/v-mars/pull/63#issuecomment-5287897245) + [đính chính B4](https://github.com/dat532006/v-mars/pull/63#issuecomment-5289741064) |
| attribution check | **PASS** — author/committer là `dat532006`, không có Claude/Anthropic/AI ở commit lẫn comment |
| merge / upload / gửi BTC | **KHÔNG làm cái nào** |

**Đính chính so với prompt phiên này:** prompt nói "nếu HEAD drift thì đối chiếu".
Thực tế không phải drift — local **thiếu** 3 commit (`3a23cb5`, `a9d3671`, `4cae981`) vì
chúng được đẩy từ máy khác. `git merge --ff-only` sạch (local là ancestor thật sự), không
mất commit nào, không rewrite.

## 1. Máy này có gì (quyết định việc nào chạy được)

| tài nguyên | trạng thái |
|---|---|
| RAM | 31,61 GB tổng · 15,28 GB trống |
| C: | **1,45 GB trống** ← chật, mọi artifact nặng phải ghi sang D: |
| D: | 280,4 GB trống |
| `D:/AIC_Videos` | **CÓ ĐỦ 873 video**, 77,28 GB → B7 chạy được |
| SigLIP2 so400m | **CÓ** tại `D:\hf-cache\hub\models--google--siglip2-so400m-patch14-384` (checkpoint 4,33 GB) → B3 `--with-vision` chạy được |
| corpus | `data/aic_corpus_so400m_reshot/features.npy` 779,2 MB |
| media-info | 873 file |

Đây đúng là "máy 32GB" mà hai báo cáo B3/B5 nói là chưa có. Cả hai việc bị chặn vì thiếu
máy nay **không còn bị chặn vì lý do đó**.

## 2. Trạng thái blocker (cập nhật liên tục)

| | trạng thái đầu phiên | trạng thái hiện tại |
|---|---|---|
| B1 | OPEN | OPEN (không có GT TRAKE — ngoài phạm vi phiên) |
| B2 | OPEN | OPEN (bị chặn bởi B1) |
| B3 | OPEN (vá xong, chưa đo) | **PARTIAL** — đo xong, hạng tốt nhất 6 ≠ 2 (§3) |
| B4 | BLOCKED_EXTERNAL | **FAIL** — kho có sẵn, đo được, và đỏ (§4b) |
| B5 | CLOSED (4cae981) | CLOSED — **không mở lại**, tooling verify PASS |
| B6 | PARTIAL | PARTIAL |
| B7 | OPEN (r1 đã niêm phong, chưa chấm) | **OPEN** — 321/321 sheet, 4/25 câu, chưa có điểm mù (§4) |
| B8 | RESOLVED | RESOLVED |
| B9 | OPEN | OPEN |

**Tổng: 7/9 mở.** Verdict tổng **`PARTIAL`**.

## 3. B3 — thí nghiệm đã chạy

### 3.1 `stage1_diag_b3.py --with-vision` — XONG, exit 0, 152,5 s

log `runs/b3_with_vision.txt` · started `2026-08-13T23:43:17Z` · finished `23:45:49Z`

| weight | r1q18 → L26_V012 | r1q04 → L26_V194 |
|---:|---:|---:|
| 0.0 (hôm nay) | 129 | 3 |
| 0.05 | 114 | 3 |
| 0.1 | 92 | 3 |
| 0.25 | 49 | 3 |
| 0.5 | 26 | **2 SERVED** |
| 1.0 | 16 | **2 SERVED** |
| 2.0 | **14** | **6 (hồi quy)** |

`prior[L26_V012]=0.0821`, `prior[L26_V194]=0.0575`, cả hai n_events=4.

**Kết luận: additive prior KHÔNG đủ.** Script tự in "NO swept weight puts L26_V012
inside the 2 served videos… try rank fusion". r1q04 thì lại **tốt lên** (3→2) ở
0,5–1,0 rồi **gãy** ở 2,0 — đúng dạng phải hợp nhất chứ không thay thế.

### 3.2 `stage1_rrf_b3.py` — XONG, exit 0, 72,2 s

log `runs/b3_rrf.txt`, json `runs/b3_rrf.json`

| | r1q04 | r1q18 |
|---|---:|---:|
| prefilter | 3 | 150 |
| DP | 3 | 129 |
| metadata (`query_vi`) | 29 | 15 |
| **`context_vi`** | — (không có) | **4** |
| RRF(vision,meta) k=10/20/30 | 2 / **1** / **1** | 28 / 25 / 25 |
| RRF(vision,meta,ctx) k=20/30 | — | **6 / 6** |

**Hai giả thuyết chuẩn hoá ở §6.3 của `B3_r1q18_stage1_diagnosis.md` — đã đo, cả hai
KHÔNG phải nguyên nhân:**
- **độ dài video: BÁC BỎ.** spearman(số keyframe, điểm prefilter) = **−0,0095** (r1q04)
  và **−0,0100** (r1q18) — bằng 0 trong sai số. `L26_V012` có 151 keyframe, phân vị 28,5.
- **event chi phối thang đo: YẾU.** 4 event của r1q18 có mean 0,116–0,142, std
  0,023–0,038 — không event nào áp đảo. z-per-event kéo 150→136, borda 150→127. Không
  đáng kể so với khoảng cách cần đi.

**Phát hiện thật nằm chỗ khác: `context_vi`.** Câu mô tả cấp video của BTC, được
`aic_import_btc_real.py` ghi và `aic_translate_btc_real.py` dịch, **không có nơi nào
đọc**. Một mình nó xếp `L26_V012` hạng **4/873**, và đưa RRF từ 25 → **6**.

### 3.3 `stage1_fusion_b3.py` — XONG, exit 0, 35,1 s

log `runs/b3_fusion.txt`, json `runs/b3_fusion.json`. 36 biến thể.

| biến thể | r1q04 | r1q18 | churn/5 |
|---|---:|---:|---:|
| baseline (hôm nay) | 3 | 129 | 0 |
| add_query_w1.0 | 2 | 16 | 5 |
| add_query_w2.0 | 6 | 14 | 5 |
| rrf_q_k20 | **1** | 25 | 4 |
| rrf_qc_k20 (v=1.0) | n/a | **6** | 5 |
| **rrf_qc_k10_v3.0** | n/a | **22** | **0** |
| rrf_qc_k20_v3.0 | n/a | 28 | 1 |

`r1q04` = n/a ở mọi biến thể dùng context vì **r1q04 không có `context_vi`** — nghĩa là
các biến thể tốt nhất cho r1q18 chỉ đo được trên **n=1**. Dòng "best" script tự in
(`add_context_w4.0`, hedge 6) tính từ một target duy nhất, **không được đọc là "phục vụ
được cả hai"**.

**KHÔNG biến thể nào đưa r1q18 vào top-2.** Tốt nhất là hạng **6** (từ 129), và biến thể
đó đổi top-2 của **5/5** câu còn lại. Đường đánh đổi rõ: giúp r1q18 càng nhiều thì càng
xáo các câu khác.

### 3.4 Đã implement (opt-in, mặc định TẮT)

`scripts/aic_trake.py`: `_rrf_fuse()`, `rank_candidate_videos(fusion=…, rrf_channels=…,
rrf_k=…, rrf_vision_weight=…)`, `run_trake_query(context_text=…)`, CLI
`--stage1-fusion {additive,rrf}` (mặc định `additive`), `--stage1-rrf-k` (20),
`--stage1-rrf-vision-weight` (**3.0** = đầu bảo thủ, churn 0/5).

`scripts/aic_contact_sheet.py`: thêm `--center-frame`/`--radius` (**xem §6**), tách
`build_parser()` + `centre_window()`.

Test: `tests/test_aic_trake_pipeline.py` +5 (2 test byte-identical),
`tests/test_aic_contact_sheet.py` mới. **33 passed + 321 subtests, exit 0, 2,8 s.**

## 6. Lỗi thật phát hiện trong tooling B7

`runs/blind_r1/probe_commands.txt` (commit `3a23cb5`) sinh 273/321 lệnh gọi
`--center-frame`/`--radius`, hai cờ **`aic_contact_sheet.py` chưa bao giờ có**. Tất cả
đều chết ở argparse (`rc=2`). Nghĩa là câu "chi phí annotate: 321 contact sheet… việc một
buổi" trong `B7_Blind_GT_Protocol.md` §4 được viết ra mà **chưa render nổi một tấm**.

Sửa ở phía **script**, không phải phía file đã niêm phong → `probe_commands.txt` giữ
nguyên byte, không phải regenerate, không đụng seal. Test mới nạp cả 321 dòng vào chính
parser đó (321 subtests) — đúng loại kiểm mà không ai làm.

## 4. B7 — tiến độ chấm

Niêm phong **KHÔNG ĐỔI**: seed `20260813`, 25 câu, 321 điểm vào, `key_sha256`
`86d1a8f5cdb28deb…`. `key.jsonl` / `worksheet.jsonl` / `manifest.json` không bị ghi lại
lần nào. `key.jsonl` **chưa từng được mở**.

Contact sheet ghi sang `D:\aic_sheets\` (C: chỉ còn 1,4 GB), `AIC_VIDEO_DIR=D:\AIC_Videos`.
Sheet đã render: **321/321** (xong).

**Đã chấm: 4/25 câu resolved, 2/25 xem dở, 19/25 chưa động. Điểm vào đã xem: 23/321.**

| câu | verdict | video | ranges | điểm vào đã xem |
|---|---|---|---|---|
| r1q05 | resolved (**nhiễm**) | L27_V014 | [[7296, 7383]] | 5/6 |
| r1q06 | resolved | L26_V056 | [[6296, 6620]] | 7/12 |
| r1q09 | resolved | L27_V013 | [[6152,6188],[6220,6278]] | 4/7 |
| r1q20 | resolved | L26_V004 | [[5393, 5520]] | 1/6 |
| r1q23 | **xem dở** | — | — | 3/16 |
| r2q25 | **xem dở** | — | — | 3/9 |

Chi tiết từng phán quyết: `runs/blind_r1/judgements.jsonl`.

**Hai điều phải nói ra, không được bỏ:**

1. **r1q05 bị nhiễm.** Đầu phiên tôi chạy `head -2` lên file GT cũ và nhìn thấy dòng
   `r1q05 -> L27_V014 [7290,7390]`. Khảo sát độc lập của tôi rơi đúng vào shot đó, nhưng
   câu này **không được tính là mù**.
2. **KHÔNG được tính điểm mù từ trạng thái này.** Giao thức cho phép câu không giải được
   ăn 0 *và vẫn nằm trong mẫu số* — nhưng luật đó giả định người chấm **đã cố và thất
   bại**. 19 câu chưa ai nhìn thì cho 0 là tính lỗi của người chấm thành lỗi của engine.
   Vì vậy phiên này **không xuất ra Final Score mù nào**, và B7 giữ **OPEN**.

## 4b. B4 và B5 — đã kiểm runtime

**B4 = `FAIL`. Kết luận `BLOCKED_EXTERNAL` ở trên là SAI — đính chính:**

Kho keyframe **có sẵn trên máy**: `D:\aic_videos\Key_Frame`, 14 zip, 28,01 GB. Hai lỗi
chồng nhau: (1) chưa giải nén; (2) `KEYFRAMES_ROOT` **hardcode** `data/keyframes`, không
env var, không cờ CLI — nên trên bất kỳ máy thật nào cổng chỉ có thể trả BLOCKED. Nó đo
một hằng số, không đo parity.

Đã sửa: `AIC_KEYFRAME_DIR` + `keyframes_root()` + cờ `--keyframes-root` + thông báo lỗi nói
ra chỗ vừa tìm. 8 test mới (`tests/test_aic_keyframes_root.py`).

Giải nén: `testzip()` sạch cả 14 zip → **873/873 video, 177 321 ảnh** (đúng bằng số dòng
corpus), 0 video thiếu keyframe dir.

Chạy thật 25 video / 4 mức fps, `--keyframes 1,25,50,100,150`:

| fps | kiểm | khớp | lệch | % |
|---:|---:|---:|---:|---:|
| 25,0 | 40 | 37 | 3 | 92,5 % |
| 26,44 | 2 | 2 | 0 | 100 % |
| **29,97** | 40 | **8** | **32** | **20,0 %** |
| 30,0 | 40 | 25 | 15 | 62,5 % |

`72/122 matched, FAIL: 50`, offset `0×72, +1×47, +2×2, +3×1` — **toàn dương**, không đối xứng.

**Nguyên nhân nằm ở dữ liệu BTC ship**, không phải pipeline ta: `frame_idx` trong
`map-keyframes` là `floor(pts_time × fps)`. Ở 25 fps tích ra số nguyên nên không lộ; ở
29,97 nó rơi `x,99…` và floor cắt mất 1 frame. Toàn kho: **29 845/177 321 dòng (16,8 %)**
có `frame_idx ≠ pts_time × fps` (29,97: 99,8 %; 30,0: 63,0 %; 25,0: 4,9 %).

**KHÔNG đổi quy ước `frame_id`.** Có mất điểm hay không phụ thuộc BTC chấm theo cột
`frame_idx` hay theo thời gian — chưa biết, không đoán. Đây là quyết định cấp Leader + cần
hỏi BTC. Log: `runs/b4_parity.txt`, `runs/b4_parity_wide.txt`.

**B5 = giữ `CLOSED`**, không mở lại. Chỉ verify tooling `4cae981`: sentinel ghi 5 mẫu thật
trong 12 s; `aic_service_bench.py` có `started_at` per-query (dòng 146) + cả run (178/181);
`b5_join.py` **từ chối** file latency cũ thiếu `started_at` (exit 2) thay vì đoán. Cả ba PASS.

## 5. Cổng đã chạy trong phiên

| cổng | kết quả |
|---|---|
| `pytest -q` | **850 passed, 1 skipped, 339 subtests**, 89,90 s, exit 0 |
| targeted (trake + blind gt + contact sheet) | **33 passed + 321 subtests**, 2,8 s, exit 0 |
| `ruff check backend/ scripts/ pipelines/ tests/` | All checks passed, exit 0 |
| `ruff format --check` (cùng scope) | 187 files already formatted, exit 0 |
| frontend | **không đụng** `frontend/` → không chạy, không ghi PASS |

## 6. NEXT EXACT ACTION

1. Chấm tiếp từ `r1q17` (sheet đã có đủ 321 tấm ở `D:\aic_sheets\`), theo thứ tự
   `worksheet.jsonl`, ghi từng câu vào `runs/blind_r1/judgements.jsonl` ngay sau khi quyết.
2. Khi **đủ 25/25** câu có verdict → dựng file GT mù rồi chạy
   `python scripts/aic_gt_blind.py score --manifest runs/blind_r1/manifest.json --gt <gt mù> --run-dir runs/btc_real --reveal`.
3. **Trước đó KHÔNG chạy `score`.** 19 câu chưa nhìn mà tính 0 là quy lỗi người chấm thành
   lỗi engine; con số in ra sẽ bị trích như thể nó đo được gì đó.
