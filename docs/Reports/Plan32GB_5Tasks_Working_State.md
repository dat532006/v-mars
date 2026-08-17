# Working state — phiên máy 32GB (B3 → B7 → B5 → B4)

> Đây là **checkpoint làm việc**, không thay `Plan32GB_5Tasks_Final_Report.md` (báo cáo)
> cũng không thay plan. Mục đích duy nhất: sau `/compact` vẫn biết đang ở đâu và làm gì tiếp.
> Cập nhật sau **mỗi** mốc vật chất.

## 0. Git — checkpoint hiện tại

| | |
|---|---|
| branch | `Cuong/aic-prelim-r1` |
| HEAD nền trước R10 | `5b4f79df3bed5fec676ea2b7be66e08e9157028d` |
| **commit R10 #1** | **`53329cc35b20a7a02462932e3cfabbbcda2ee7a6`** — 8 file: hai report, 4 artifact `runs/blind_r1/`, `scripts/aic_gt_blind.py`, `tests/test_aic_gt_blind.py` |
| **commit R10 #2** | **`b9630ead0522af63bbd88d1714c957265c3a5dea`** — vá hash evidence, đăng ký 3 artifact R10, thêm `runs/latency/b9_live_probe/*` |
| **CI trên `b9630ea`** | **success, 5/5 job** — run [31807446025](https://github.com/dat532006/v-mars/actions/runs/31807446025), gồm cả `AIC Evidence Tree Integrity` |
| comment PR #63 | **POSTED** — [issuecomment-5294193958](https://github.com/dat532006/v-mars/pull/63#issuecomment-5294193958), mô tả HEAD `b9630ea` |
| push | **PASS** — `5b4f79d..53329cc`, không force, không rewrite |
| **CI trên `53329cc`** | **FAILURE** — run [31807114935](https://github.com/dat532006/v-mars/actions/runs/31807114935): 4/5 job xanh, **`AIC Evidence Tree Integrity` đỏ** |
| nguyên nhân CI đỏ | `judgements.jsonl` **có** trong `EVIDENCE_SHA256.txt`, tôi commit bản 35 dòng mà không cập nhật hash → `sha256sum -c` báo `FAILED`. Bốn file seal vẫn `OK`. Đã sửa ở commit #2. |
| PR #63 | **OPEN, chưa merge**, base `develop`, head theo commit cuối |
| attribution check | **PASS** — author/committer `dat532006`; scan dòng thêm mới + commit message + PR comment: không có attribution AI dưới bất kỳ dạng nào |
| merge / upload / gửi BTC | **KHÔNG làm cái nào** |

**Bài học ghi lại, không giấu:** cổng `AIC Evidence Tree Integrity` tồn tại đúng để bắt
trường hợp này, và nó đã bắt được. Lỗi không nằm ở cổng mà ở chỗ tôi sửa một file đã được
hash mà quên hash lại. Quy tắc rút ra: **mọi file nằm trong `EVIDENCE_SHA256.txt` mà bị sửa
thì phải cập nhật hash trong cùng commit**, và chạy `sha256sum -c runs/EVIDENCE_SHA256.txt`
tại chỗ trước khi push chứ không đợi CI.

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
| B1 | OPEN | **OPEN / PENDING_MANUAL** — không có GT TRAKE; cần BTC/Leader làm rõ |
| B2 | OPEN | **BLOCKED bởi B1** — không có GT TRAKE để chấm |
| B3 | OPEN (vá xong, chưa đo) | **PARTIAL** — đo xong, hạng tốt nhất 6 ≠ 2 (§3) |
| B4 | BLOCKED_EXTERNAL | **CLOSED** (17/8) — đo được và đỏ (§4b), nhưng BTC chấm ±1 vẫn đúng → không mất điểm |
| B5 | CLOSED (4cae981) | CLOSED — **không mở lại**, tooling verify PASS |
| B6 | PARTIAL | PARTIAL |
| B7 | OPEN (r1 đã niêm phong, chưa chấm) | **CLOSED** — 321/321 sheet + điểm pool, 25/25 verdict, hard gate PASS, reveal/score hoàn tất; fused blind `0,1760`, clean sensitivity `0,1636` (§4) |
| B8 | RESOLVED | RESOLVED |
| B9 | OPEN | **CLOSED** — controlled cache miss trên service cô lập trả source `nmt`, n=1 cold end-to-end 3883 ms (§5b) |

**Tổng: 5/9 mở.** Verdict tổng **`PARTIAL`**.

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
lần nào. `key.jsonl` **không được mở trước hard gate**; scorer chỉ reveal sau khi gate PASS.

Contact sheet ghi sang `D:\aic_sheets\` (C: chỉ còn 1,4 GB), `AIC_VIDEO_DIR=D:\AIC_Videos`.
Sheet đã render: **321/321** (xong).

**Đã có verdict thực: 25/25 query. Điểm vào đã xem: 321/321.** Breakdown: 5 resolved clean,
1 resolved nhưng contaminated (`r1q05`), 18 `negative_verified` (trong đó `r2q25` và
`r3q35` contaminated), 1 `unresolved_after_review`; không còn query `unseen`. Tổng
contamination hiện tại: **3 query**. Không còn candidate point chưa xem; annotation hard
gate đã đạt. LAST-row state, seal/hash và candidate order đều đã được kiểm trước reveal.

**Hard gate trước reveal: PASS.** LAST-row state = 6 `resolved` + 18
`negative_verified` + 1 `unresolved_after_review`; 25 unique query, 321/321 reviewed,
không thiếu status, không incomplete. Worksheet order khớp manifest. `git diff` bốn file
seal so với commit `3a23cb5` trả exit 0. SHA256 trước reveal:

- key: `86d1a8f5cdb28debc077c4bfedaf63ea3560ea81adfeef6862c4fd4dff100a36`
- manifest: `f079d9a959b9141b36f75c0fa7969dca7fe81a000c9ce98e8d657604bc241e61`
- worksheet: `5f3a651494fe1817eb2a63011ddd375254d2c06ee8c4d9293de0ba41a07c7878`
- probe commands: `364f7fef8ad9fb39f5b4187aef54d1074f54153a4f5701acc2c70a16a23657a3`

Arm1/arm2/arm3/fused và query-file hash đều khớp exact giá trị trong manifest.

### 4.1 Reveal + blind score — XONG

GT mù gồm đúng 6 LAST row `resolved`; 18 `negative_verified` và 1
`unresolved_after_review` không được biến thành GT giả, nhưng vẫn nằm trong denominator và
ăn 0. `blind_gt.jsonl` SHA256:
`75ce30987e0c1260380cf500f24c4183826edfd76e8e3c14b276f90c004dabcd`.

Lệnh protocol chính:

```powershell
.\.venv\Scripts\python.exe scripts\aic_gt_blind.py score `
  --manifest runs\blind_r1\manifest.json `
  --gt runs\blind_r1\blind_gt.jsonl `
  --run-dir runs\btc_real `
  --reveal
```

| system | Final registered n=25 | 95% CI | resolved-only |
|---|---:|---:|---:|
| arm1 | 0,1120 | [0,016; 0,232] | 0,4667 |
| arm2 | 0,1680 | [0,040; 0,312] | 0,7000 |
| arm3 | 0,1360 | [0,024; 0,272] | 0,5667 |
| **fused** | **0,1760** | **[0,040; 0,328]** | **0,7333** |

Primary accounting: 6 resolved, **19 unresolved/negative ăn 0**, denominator 25. Key chỉ
được reveal sau hard gate. Pool provenance trên 6 resolved: arm1 26 item (18 unique), arm2
15 (5), arm3 19 (11), fused 21 (**0 unique**), metadata 9 (9).

Sensitivity clean-blind loại công khai cả ba contaminated query (`r1q05`, `r2q25`,
`r3q35`) bằng manifest **dẫn xuất**, không sửa manifest seal gốc: n=22, 5 resolved,
17 ăn 0; fused **0,1636**, CI [0,036; 0,327], resolved-only 0,7200. Đây là sensitivity
phụ; metric protocol chính vẫn là 0,1760/n=25.

Trong lúc chuẩn bị score, phát hiện scorer làm rơi `answer_text` của Q&A giữa CSV và
`rscore_qa`; đã nối lại field và thêm regression end-to-end, không đổi công thức scorer,
pool hay seal. Bốn run hiện tại đều có answer rỗng cho các QA trong mẫu, nên fix đúng về
contract nhưng không đổi số hiện tại. Targeted pytest: 15 test không dùng tmp PASS; bốn
test `tmp_path` bị ACL môi trường chặn trước khi chạy (sẽ chạy lại với full suite nếu môi
trường cho phép). Ruff targeted PASS sau format.

**Kết luận B7: CLOSED.** `0,7833` cũ chỉ còn là chẩn đoán có điều kiện trên 12 query được
engine tìm ra; metric blind đáng dùng hơn là fused **0,1760** (n=25), nhưng CI rộng và
chồng lấn nên không xếp hạng chắc chắn các system.

| câu | verdict | video | ranges | điểm vào đã xem |
|---|---|---|---|---|
| r1q05 | resolved (**nhiễm**) | L27_V014 | [[7296, 7383]] | 6/6 |
| r1q06 | resolved | L26_V056 | [[6300, 6629]] | 12/12 |
| r1q09 | resolved | L27_V013 | [[5050,5135]] | 7/7 |
| r1q17 | **negative_verified** | — | — | 11/11 |
| r1q19 | resolved (Q&A, full-resolution) | L27_V010 | [[5474,5596]] | 17/17 |
| r1q20 | resolved | L26_V004 | [[5393, 5520]] | 6/6 |
| r1q23 | **negative_verified** | — | — | 16/16 |
| r1q25 | **unresolved_after_review** | — (reject near-match L23_V018) | — | 15/15 |
| r2q04 | **negative_verified** (Q&A, không suy answer) | — | — | 14/14 |
| r2q06 | **negative_verified** | — | — | 14/14 |
| r2q13 | **negative_verified** | — | — | 13/13 |
| r2q17 | **negative_verified** | — | — | 17/17 |
| r2q21 | **negative_verified** (Q&A, không suy chữ số) | — | — | 16/16 |
| r2q25 | **negative_verified, contaminated** | — | — | 9/9 |
| r2q30 | **negative_verified** | — | — | 14/14 |
| r3q05 | resolved | L30_V044 | [[480,526],[527,607]] | 16/16 |
| r3q09 | **negative_verified** | — | — | 16/16 |
| r3q10 | **negative_verified** | — | — | 9/9 |
| r3q11 | **negative_verified** | — | — | 13/13 |
| r3q12 | **negative_verified** | — | — | 8/8 |
| r3q22 | **negative_verified** | — | — | 16/16 |
| r3q23 | **negative_verified** | — | — | 17/17 |
| r3q28 | **negative_verified** | — | — | 10/10 |
| r3q29 | **negative_verified** | — (reject near-match L30_V037) | — | 15/15 |
| r3q35 | **negative_verified, contaminated** (Q&A, không suy answer) | — | — | 14/14 |

Chi tiết từng phán quyết: `runs/blind_r1/judgements.jsonl`.

**Bốn điều phải nói ra, không được bỏ:**

1. **r1q05 bị nhiễm.** Đầu phiên tôi chạy `head -2` lên file GT cũ và nhìn thấy dòng
   `r1q05 -> L27_V014 [7290,7390]`. Khảo sát độc lập của tôi rơi đúng vào shot đó, nhưng
   câu này **không được tính là mù**.
2. **r2q25 cũng bị nhiễm cục bộ.** Trong lúc reconcile checkpoint 3/9, một lệnh tìm kiếm
   provenance quá rộng đã in các dòng của `runs/btc_real/fused.csv` cho đúng query này.
   Sealed key/old GT không bị mở; vẫn phải đánh dấu query contaminated và kiểm lại đủ 9/9.
3. **r3q35 bị nhiễm cục bộ.** Lệnh tìm metadata quá rộng đã in hai dòng triage/annotation
   lịch sử của đúng query, gồm tên ba candidate và engine rank; không có đáp án/GT và key
   vẫn chưa mở. Query vẫn phải mang cờ contaminated dù verdict được dựng lại từ video/audio.
4. **Annotation hard gate đạt trước reveal.** 25/25 query có verdict, 321/321 candidate
   point đã xem, không còn `unseen`; `unresolved_after_review` chỉ có r1q25 và đã exhaust
   15/15. Seal/hash/order được ghi ở trên; sau gate scorer mới reveal key và chạy score.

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

> **CẬP NHẬT 17/8/2026 — B4 `FAIL` → `CLOSED`. BTC đã trả lời.**
>
> Buổi tập huấn 4 (16/8), trích dẫn + mốc thời gian ở
> `docs/Competition/tap_huan_buoi4_2026-08-16_giai_dap.md` §P1-1:
>
> - Chấm **theo frame**, đếm **từ 1**, theo **presentation time** — không phải
>   thứ tự decoder (`50:03`, `51:11`). Sơ tuyển **chỉ** nhận frame, không nhận
>   millisecond (`1:06:45`).
> - Công thức `int(pts_time × fps)` được BTC xác nhận "đúng" (`1:17:31`).
> - Quyết định: **"sai lệch khoảng 1 thì vẫn cho các bạn đúng"** (`1:04:07`) và
>   **"các bạn nộp cả hai đều sẽ được cho là đúng"** (`1:18:50`).
>
> Nghĩa là 22.922 dòng lệch **không mất điểm**. Số đo ở §4b vẫn đúng nguyên —
> chỉ hệ quả điểm số bị vô hiệu hoá.
>
> Cộng thêm: cửa sổ đáp án KIS/Q&A ngắn nhất ~4 giây, chặn trên **5 phút**
> (`1:29:30`) — lệch 1 frame ở KIS/Q&A không thể chạm tới. Rủi ro frame chỉ còn
> ở TRAKE, mà TRAKE chiếm ~1/20 câu đợt 1.
>
> **Hành động:** `frame_index_mode` giữ mặc định `"btc"`; cờ `decoded` (commit
> `2ae73d3`) **không bật**, giữ làm đường thoát nếu văn bản chính thức 2026 nói
> khác. Câu hỏi còn hở: dung sai ±1 mô tả *"năm rồi"*, chưa có văn bản 2026 —
> đã đưa vào danh sách hỏi tiếp (`btc_questions_2026-08-16.md` §5.2, P1-1b).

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

## 5b. B9 — controlled live-NMT cache miss

Production service 8010 không chạy trước phép đo. Khởi động một service cô lập trên 8011
với `AIC_WARMUP=0`, offline HF cache tại `D:\hf-cache`; warm riêng arm1 trong 40,227 s.
Trạng thái ngay trước probe: `translations_cached=0`, `nmt_loaded=false`.

Query duy nhất, mới hoàn toàn:

```json
{"id":"b9_probe_20260814_001","query_vi":"Một người thợ làm chiếc diều hình cá voi trên bãi biển lúc hoàng hôn."}
```

Lệnh:

```powershell
.\.venv\Scripts\python.exe scripts\aic_service_bench.py `
  --base http://127.0.0.1:8011 `
  --queries .review\b9_live_probe_queries.jsonl `
  --out-dir runs\latency\b9_live_probe `
  --arms arm1 --k 3 --top 1 --limit 1 --allow-nmt --tag live_nmt
```

Hard proof trong artifact: `translation_source="nmt"`,
`by_translation_source.nmt.n=1`, client **3883 ms**, server **3863 ms**, degraded=false,
slots=1. Ngay sau probe: `translations_cached=1`, `nmt_loaded=true`. Service 8011 được
dừng sạch; kiểm listener sau cùng trả **không có 8010 hoặc 8011**, nên translation probe
chỉ từng tồn tại trong RAM của process cô lập, không xóa/chạm production cache.

Artifact/hash:

- `runs/latency/b9_live_probe/latency_live_nmt.json` —
  `699fb35d1e20887ce2b73c2a194c0d27630ad7e616b337d2bfeb8e0f866e69c0`
- `runs/latency/b9_live_probe/service_live_nmt.csv` —
  `8775908d4e7efd83f285c3f4cc40c030ffe0800cc25ea3ac9b4ee00e585dd0c8`

Đây là **n=1 cold live-NMT end-to-end**, gồm lần nạp NMT đầu tiên + dịch + retrieval arm1;
không được gọi là p50 steady-state và không dùng để thay số precompute n=100. Tiêu chí B9
“chứng minh source live thay vì cache bằng controlled miss” đã đạt → **B9 CLOSED**.

## 5c. Acceptance gate R10 hiện tại

- `ruff check backend scripts pipelines tests`: **PASS**, `All checks passed!`.
- `ruff format --check backend scripts pipelines tests`: **PASS**, 188 files formatted.
- Targeted B7 (`pytest -q tests/test_aic_gt_blind.py`): **PASS** — 19 passed, 0,52 s, rc=0.
- Full `pytest -q`: **PASS** — 859 passed, 1 skipped, 339 subtests, 144,91 s, rc=0.
- Frontend không đổi: **không chạy, không ghi PASS**.

**Đính chính hai nhãn `BLOCKED_LOCAL` ở trên.** Bản trước của mục này ghi targeted B7 là
"15 PASS + 4 `PermissionError [WinError 5]` tại `%TEMP%\pytest-of-Admin`" và full suite là
`NOT PASS / BLOCKED_LOCAL` (kẹt ~47%, ngắt sau hơn 8 phút). Ở phiên delivery, chạy lại đúng
hai lệnh đó trên cùng máy, cùng `.venv`: **không tái hiện** — targeted 19/19 trong 0,52 s,
full suite chạy trọn và thoát 0. Vậy ACL trên thư mục temp của pytest là sự cố nhất thời
của môi trường, không phải thuộc tính của repo. Giữ nguyên nhãn cũ lúc này sẽ là báo cáo
sai theo hướng bi quan; nhãn cũ được nêu lại chứ không xoá, để lịch sử đo còn nguyên.

Nhất quán số: mốc liền trước là 858 passed trên `ac1c346`; diff R10 thêm đúng một test
(`tests/test_aic_gt_blind.py` 18 → 19 case), 858 + 1 = 859, khớp.

- Git staging/commit/push: quyền ghi `.git` đã có lại ở phiên delivery. Whitelist thực tế
  là **8 file** (không phải 10 như bản ghi trước): hai report, bốn artifact
  `runs/blind_r1/`, `scripts/aic_gt_blind.py`, `tests/test_aic_gt_blind.py`. Seal
  `key.jsonl` / `manifest.json` / `worksheet.jsonl` / `probe_commands.txt` **không đụng**.

## 6. NEXT EXACT ACTION

**Delivery R10 đã xong.** `53329cc` (push PASS, CI đỏ đúng một job) → `b9630ea` (vá evidence,
CI **success 5/5 job**) → comment PR `issuecomment-5294193958`. PR #63 vẫn OPEN, base
`develop`, chưa merge.

Một điểm lệch cần biết khi đọc lại: comment PR mô tả HEAD `b9630ea`, còn commit đóng sổ
delivery này nằm **sau** nó. Đây là bài toán điểm bất động — hoặc doc không kịp nêu link
comment, hoặc comment không kịp nêu commit cuối. Chọn cách để doc chạy sau, vì mọi số kỹ
thuật trong comment (điểm, cổng, run ID) đều thuộc `b9630ea` và không đổi. Commit này
chỉ sửa doc.

Việc kỹ thuật còn nợ (ngoài delivery, không chặn PR):

- ~~**B4**~~ — **ĐÓNG 17/8.** BTC trả lời ở buổi tập huấn 16/8: chấm theo frame, và
  **±1 frame vẫn tính đúng**; cả hai quy ước đều được nhận (§4b, và
  `docs/Competition/tap_huan_buoi4_2026-08-16_giai_dap.md`). Quy ước `frame_id`
  giữ nguyên, `frame_index_mode="btc"`.
- **B3** — `context_vi` được hai importer ghi mà không nơi nào đọc, một mình nó xếp target
  4/873. Chưa wire vào ranking. **Hạ ưu tiên xuống sau đợt 1** (17/8): kênh này chỉ chạm
  TRAKE, mà cơ cấu đợt 1 BTC nói là ~1 câu TRAKE trong 20 (`58:31`).
- **B6** — coverage GT BTC-real vẫn thiếu; 18 `negative_verified` của B7 **không** được
  chuyển thành GT giả.

> **Giao việc từ 17/8 tới đợt 1 (21/8):** `docs/Reports/Brief_May32GB_17_21_8_2026.md`.
> Nó thay phần phân công máy 32GB trong `KeHoach_14_16_8_2026.md` §4 — kế hoạch đó soạn
> trước buổi tập huấn 4, và ba câu trả lời của BTC đã đổi thứ tự ưu tiên của chính nó.
> Thứ tự mới: chạy thử trọn đường đêm 21/8 trên chính máy 32GB (arm2/arm3 cần so400m,
> máy 4GB không nạp nổi) → kiểm giả thuyết "GT nằm ngoài lưới keyframe" (nó gating việc
> dựng arm thứ tư) → re-shot `siglip2b`. `context_vi` và blind r2 xuống sau đợt 1.
