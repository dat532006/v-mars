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

---

# Phiên 18/8/2026 — máy 32 GB · V1–V5 của `18-8-32GB.md`

> Mọi con số dưới đây đo trên **chính máy này** hôm 18/8, branch `Cuong/aic-prelim-r1`,
> HEAD nền `4c24d3d`. Artifact ở `runs/a1_rehearsal/`, bảng thời gian máy đọc được ở
> `runs/a1_rehearsal/stages.jsonl` (một dòng JSON mỗi chặng, do
> `scripts/aic_stage_timer.py` ghi). Số xấu ghi cùng số đẹp.
>
> **Nền máy lúc đo:** Zalo và Chrome vẫn chạy (không tắt app của người dùng). Sentinel
> `runs/latency/sentinel_a1_20260818.jsonl`, 1 660 mẫu. `b5_join.py` trên lượt bench:
> câu chậm **không** trùng lúc máy bận (−9,7 điểm phần trăm) → lần này tranh CPU
> **không** giải thích được đuôi; Zalo ăn 172,8 s CPU và Chrome 129,2 s trong cửa sổ đo,
> nhưng không tương quan với câu chậm.

## V1 — Cache offline · **PASS**

```
scripts/aic_warm_cache.py --check     exit 0
  arm1  ClipTextEncoder (ViT-B-32-quickgelu)           ok 96,5 s
  arm2  SiglipTextEncoder (siglip2-so400m-patch14-384) ok 14,4 s
  arm3  SiglipTextEncoder (siglip2-so400m-patch14-384) ok  7,0 s
  cache D:\hf-cache: 24,22 GB (+0,00 GB lượt này)  -> không thiếu gì, không tải gì
scripts/aic_env_check.py              exit 0 — 7 ok · 5 warn · 0 fail
```

Rút mạng ra thì **cả ba arm vẫn khởi động được**. 5 WARN đều đã biết và không chặn:
`AIC_OFFICIAL_MANIFEST` chưa trỏ gói BTC (chờ gói), chưa ghim sha manifest, chưa bật ba
cờ offline trong shell mặc định, `AIC_VIDEO_DIR` chưa đặt trong shell đó (video **có**
ở `D:/AIC_Videos/videos`), và offline-proof phải do `aic_warm_cache --check` trả lời —
nó đã trả lời.

## V2 — A0 canonical corpus + hash · **PASS (3/4 corpus; cái thứ tư không tồn tại)**

`load_corpus(..., verify_hash=True)` trên máy này:

| corpus | shape | dim | embed_space | videos | shots | hash |
|---|---|---:|---|---:|---:|---|
| `data/aic_corpus` | (177321, 512) | 512 | `openai-clip-vit-b32` *(loader gán)* | 873 | 80 760 | **PASS** |
| `data/aic_corpus_siglip2b` | — | — | — | — | — | **KHÔNG TỒN TẠI** |
| `data/aic_corpus_siglip2_so400m` | (177321, 1152) | 1152 | `siglip2-so400m-patch14-384` | 873 | 51 642 | **PASS** |
| `data/aic_corpus_so400m_reshot` | (177321, 1152) | 1152 | `siglip2-so400m-patch14-384` | 873 | 80 776 | **PASS** |

- **Đính chính plan:** `18-8-32GB.md` §V2 liệt kê 4 corpus, nhưng `aic_corpus_siglip2b`
  **không có trên máy này** (`CURRENT_SYSTEM_ARCHITECTURE.md` §3.2 cũng chỉ liệt kê 3).
  Không phải hỏng — chưa bao giờ được dựng ở đây. Việc "re-shot `siglip2b`" trong
  `Brief_May32GB_17_21_8_2026.md` vì thế chưa có đầu vào.
- Xác nhận suy luận của plan: `features_sha256` của `siglip2_so400m` và `so400m_reshot`
  **trùng byte** (`34c698e0…`), chỉ `rows_sha256` khác (`d2a7abed…` vs `0604b3bf…`) →
  reshot là **re-shot**, không phải re-embed.
- **Canonical = `data/aic_corpus_so400m_reshot`**, đúng như `DEFAULT_ARMS` arm2/arm3 đang
  trỏ. `aic_corpus_siglip2_so400m` **giữ nguyên**, không xoá.

## V3 — A1 diễn tập trọn đường trên baseline · **PASS, `upload_ready: true`**

Bộ query giả: `runs/btc_real/queries_kisqa.jsonl` (81 câu: 71 KIS + 10 Q&A).

**Phải đánh số lại query id, và đây là một phát hiện, không phải thủ tục.** Id thật
trong file là `r1q01…r3q35`; `backend/aic/submission.QUERY_ID_RE` chỉ nhận
`[A-Za-z]{0,4}[0-9]{1,4}` nên `query_number('r1q01')` **raise** — bộ 81 câu này
**không pack được nguyên trạng**. Đã ánh xạ `r1q01 -> q1 … r3q35 -> q81`
(`runs/a1_rehearsal/id_map.json`) để mô phỏng đúng hình dạng gói BTC. Nội dung truy vấn
không đổi một ký tự.

**Đồng thời diễn tập luôn cái bẫy §2.0 của runbook:** cả lượt chạy dùng
`AIC_OFFICIAL_MANIFEST=runs/a1_rehearsal/query_manifest.jsonl` + `AIC_EXPECTED_QUERIES=81`,
tức **cơ chế đổi thước đo đã được chạy thật với một số khác 100** — packer in
`official ruler: … @ 81 queries` và `/export` trả `expected_queries: 81`.

### Bảng thời gian từng chặng (81 câu)

| Chặng | Giây | exit | peak WS | peak commit |
|---|---:|---:|---:|---:|
| khởi động API + warmup -> `/status` 3/3 hot | **40,9** | — | — | — |
| arm1 (CLI, nguội) | 33,8 | 0 | 2,00 GB | 4,07 GB |
| arm2 (CLI, nguội) | 97,3 | 0 | 3,33 GB | 11,62 GB |
| arm3 (CLI, nguội) | 105,8 | 0 | 3,34 GB | 11,88 GB |
| fusion RRF k=3 | 0,3 | 0 | — | — |
| `aic_provenance_probe.py` | 3,8 | 0 | — | — |
| `aic_center_in_shot.py` | 0,8 | 0 | — | — |
| `aic_apply_answers.py` (10 câu Q&A) | 0,3 | 0 | — | — |
| prequal (`--expect-slots 100 --strict-slots`) | 3,0 | 0 | 1,46 GB | 2,24 GB |
| pack + `pack_verdict.json` | 3,3 | 0 | 1,55 GB | 2,24 GB |
| validator chính thức trên ZIP | 0,3 | 0 | — | — |
| **tổng E2E đường CLI (không tính API)** | **248,7 s** | | | |
| — đường UI: 81 lần `/search` | 162,0 | 0 | | |
| — đường UI: `/export` gói đã gộp | 2,5 | 0 | | |
| **tổng E2E đường UI (kể cả warmup)** | **205,4 s** | | | |

Riêng service nóng, 81 câu, 3 arm + fusion (`aic_service_bench.py`):
**p50 1 778,6 ms · p95 4 763,8 ms · max 17 510,5 ms · tổng 189,2 s · 0 degraded**.

`/api/aic/status` ngay sau warmup: **3/3 `encoder_loaded=true`, `load_error` rỗng cả ba**,
`corpora` có cả dim 512 (177 321 rows / 873 video) lẫn dim 1152 (177 321 / 873),
`objects_loaded` có `data\aic_corpus\objects.jsonl`, `media_videos: 873`.

> Ghi chú nhỏ trái với `CURRENT_SYSTEM_ARCHITECTURE.md` §9.2: `/health` **không** trả lời
> trong lúc nạp. Warmup nằm trong lifespan startup nên uvicorn chưa bind cổng; lần
> `/health` 200 đầu tiên và mốc 3/3 hot là **một**. Chỉ đúng khi `AIC_WARMUP=0`.

### Nghiệm thu

```
runs/a1_rehearsal/pack/pack_verdict.json
  upload_ready True · validator_valid True · coverage_ok True
  provenance_valid True · manifest_is_official True
  expected_queries 81 · manifest_queries 81 · decoded_frame_rows 0
  zip_sha256 62b4a3d440237270412ad586d5b86dbec60fbade17db8149375f90aad016e40b
```

- pack lại từ cùng đầu vào cho **đúng cùng `zip_sha256`** -> ZIP byte-reproducible.
- cổng đếm file thủ công (độc lập validator): `manifest=81 zip=81 -> PASS`.
- ZIP: 81 file, không header, 100 dòng/câu, **không BOM**, video id không `.mp4`,
  đáp án Q&A tiếng Việt có dấu qua UTF-8 nguyên vẹn (`L30_V072,1745,Hà Nội`).
- `aic_provenance_probe.py`: **6/6 case đúng chỗ phải đúng**, 3,8 s.
- `aic_center_in_shot.py`: **635/8 100 dòng** bị đẩy khỏi biên shot (<= 2,0 s), 0 dòng
  TRAKE bị đụng — khớp con số trong docstring của chính script.

### A. CLI hay UI — đã kiểm code **và** đã đo

**UI thật sự bỏ qua center-in-shot.** `backend/api/aic_routes.py` và
`backend/aic/submission.py` không có một call site nào tới `aic_center_in_shot`; `/export`
dựng byte thẳng từ thứ tự người duyệt. Trên bộ 81 câu, đó là **635 dòng nằm trên biên
shot** đi thẳng vào bài nộp — đúng loại frame BTC nói có thể loại dù đúng đoạn
(`1:05:20`).

**Và hai đường không cho cùng kết quả** — đo, không suy:

| so sánh UI (`/search`+`/export`) với CLI (`aic_search`+`aic_fuse`) | |
|---|---:|
| cùng tập 100 item mỗi câu | **0/81 câu** |
| trung bình số item khác nhau mỗi câu | **7,3 / 100** |
| trùng rank-1 | 68/81 |
| trùng tập top-5 | 47/81 |
| trùng tập top-20 | **10/81** |

Nguyên nhân nằm ở **kênh lexical, không phải kênh vector**: `ArmSpec.lexical_source` của
arm1/arm2 là `"vector"` nên service đưa **tiếng Anh** vào boost BM25 metadata
(`backend/aic/service.py:819-826`), trong khi CLI đi qua `query_lang.query_texts` vốn ưu
tiên `query_vi` cho kênh lexical (`backend/aic/query_lang.py:73`). Metadata của BTC là
**tiếng Việt**, và docstring của chính `query_texts` nói kênh lexical giữ `query_vi` là
có chủ đích.

> 🔴 **SỬA NGÀY 18/8 (chiều) — đoạn kết luận bên dưới của bản gốc đã sai chiều.**
> Bản gốc viết: *"mọi điểm số đã đo của đội (0,5040 / 0,5240, bộ 88 câu, blind r1 0,1760)
> đều là số của đường CLI; chất lượng đường UI chưa từng được chấm."* Đo lại bằng thí
> nghiệm một biến cho thấy **ngược lại** — xem khối "SỬA" ngay sau đây. Giữ nguyên câu cũ
> ở đây làm hồ sơ, không xoá.

**Không đổi `DEFAULT_ARMS`** (plan cấm, và đổi cấu hình retrieval trong tuần thi mà chưa
eval là đúng thứ plan cấm). Đường **từng được** coi là an toàn nhất cho đợt 1, diễn tập
xong sáng 18/8:

```
UI duyệt -> /api/aic/export  (sinh runs/ui_export_*/reviewed_ranked.csv, giữ thứ tự người)
         -> scripts/aic_center_in_shot.py trên chính file đó
         -> scripts/aic_pack_submission.py
```

Đo được: center 0,9 s (**576 dòng** được đẩy khỏi biên shot), pack 5,7 s,
`upload_ready: True`, `zip_sha256 f95a6e33…` (`runs/a1_rehearsal/pack_hybrid/`).

> 🔴 **ĐƯỜNG NÀY ĐÃ BỊ BÁC BỎ chiều 18/8.** `center_in_shot` chạy **sau** khi người duyệt
> phê duyệt sẽ ghi đè chính frame họ vừa duyệt. Đo trên bộ 81 câu:
> **634/8 100 frame đã được người phê duyệt bị ghi đè**, và cả 634 dòng đều là dòng người
> chủ động giữ frame máy (`runs/cli_pinned/afterward_verdict.json`).

### A-bis. SỬA 18/8 chiều — drift CLI/UI: nguyên nhân đúng và chiều đúng

Thí nghiệm một biến, `DEFAULT_ARMS` **không** bị sửa (chỉ `dataclasses.replace`), 12 câu:

| cấu hình | so với `runs/a1_rehearsal/fused.csv` |
|---|---|
| control = `DEFAULT_ARMS` (arm1/arm2 lexical = EN) | **0/12** trùng thứ tự · mean 93,2/100 |
| treatment = arm1/arm2 `lexical_source="vi"` | **12/12** trùng thứ tự · mean **100,0/100** |
| CLI chạy với **file query standalone** vs ranking UI đã lưu | **12/12** trùng thứ tự · mean **100,0/100** |

Cơ chế xác nhận đúng (`lexical_source` là toàn bộ drift), nhưng **chiều thì ngược**:

- Điểm 0,5040 / 0,5240 sinh từ file **standalone** (`queries_btc_vi2en_vinai.jsonl` chỉ có
  `query_en`, `queries_btc_vi.jsonl` chỉ có `query_vi` — `tongketfinaltest.md:266-268`).
  Không có `query_vi` thì `query_texts` **buộc** phải lấy EN cho kênh lexical.
- ⇒ **Đường UI/service mới là đường tái lập đúng lineage 0,5240.** `lexical_source="vector"`
  đúng như docstring của nó nói.
- ⇒ `runs/a1_rehearsal/fused.csv` (artifact "baseline READY" của A1) chạy trên
  `queries_pack.jsonl` **hai cột**, nên CLI tự chuyển lexical sang tiếng Việt — một cấu hình
  **chưa từng được chấm ở mức 3 arm**. Bằng chứng duy nhất: ablation 1 arm so400m
  **0,4240 (lexical VI) vs 0,4260 (lexical EN)** — hơi tệ hơn.

**Hệ quả vận hành:** đề BTC thật sẽ có tiếng Việt, và nếu ta tự dịch sang một file **hai
cột** rồi chạy CLI thì kênh lexical âm thầm đổi. Muốn tái lập lineage 0,5240 thì phải tách
thành **file standalone** cho arm1/arm2 (chỉ `query_en`) và arm3 (chỉ `query_vi`).

### A-ter. HƯỚNG MỚI — ĐANG KHẢO SÁT / ĐÃ CÓ PLAN, CHƯA TRIỂN KHAI

Không chạy `center_in_shot` sau khi người phê duyệt. Kiến trúc đích:

```
CLI retrieval (authority)
  -> center suggestion (KHÔNG phải transformation)
  -> người phê duyệt tường minh
  -> approved_frame_id bất biến
  -> reviewed_FINAL.csv đóng băng + sha256
  -> CLI pack
```

Seam ưu tiên: **register ranking CLI thành review snapshot của backend (`cli_pinned`)** để
giữ nguyên cổng snapshot/stale/provenance, thay vì frontend tự đọc CSV rồi bịa snapshot.

Đã prototype và đo hôm nay (`runs/cli_pinned/`, không chạm file production):

| thí nghiệm | kết quả |
|---|---|
| CLI → tầng review, exact top-100 | **81/81 câu · 0 dòng lệch · 13,56 s**, không chạy retrieval |
| nạp 635 gợi ý centring lên 8 100 slot | **0 dòng đổi ranking · 0 dòng đổi frame hoạt động** |
| 3 case phê duyệt (original / center / decoded_manual) → ZIP thật | `upload_ready: true`, **0/8 100 dòng bị đổi**, mapped 8100 / synthetic 0 |
| frame gõ tay chưa attest | bị chặn đúng: `synthetic 1`, `upload_ready false` |
| CLI packer vs `/export` trên cùng quyết định | **trùng byte** `zip_sha256 4e7de581…`; packer đã ghi `ranked_sha256` = hash freeze |
| chạy centring **sau** phê duyệt | **634 frame người đã duyệt bị ghi đè** |

Chi tiết + toàn bộ bằng chứng:
[`docs/Reports/CLI_Pinned_Human_Review_Investigation_2026-08-18.md`](CLI_Pinned_Human_Review_Investigation_2026-08-18.md)
Plan triển khai:
[`docs/Reports/CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md`](CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md)

```
IMPLEMENTATION: NOT STARTED
AWAITING PLAN REVIEW / LEADER APPROVAL
```

**Khuyến nghị cho đợt 1 không phải là triển khai kiến trúc trên.** Lỗ hổng 634 dòng đóng
được bằng **0 dòng code** — chỉ đổi thứ tự hai bước đã có:

```
SAI :  fused.csv -> người duyệt -> export -> center_in_shot -> pack
ĐÚNG:  fused.csv -> center_in_shot -> người duyệt -> pack
```

Đường CLI A1 vốn **đã** đúng thứ tự này; chỉ đường lai UI ở trên là sai. Centring cũng
**idempotent** (chạy lại trên file đã center: `0 nudged`), nên thứ tự mới tự bảo vệ.

Ba câu để Leader quyết: (1) chốt đổi thứ tự center/review cho đợt 1; (2) có thêm
`--expect-ranked-sha256` cho packer trước 21/8 không (rẻ, không đụng UI); (3) Phase 1
(pin + pinned mode) làm sau đợt 1 hay cố kịp 21/8.

### B. Gộp gói nhiều người duyệt — runbook §4.0 `PENDING_MANUAL` -> **đã chạy thật**

- `npm test` (frontend, `node --test`): **80 passed / 0 failed**, gồm cả suite `packFile`.
- Diễn tập thật: 81 câu chia cho **3 operator**, mỗi người một file pack, gộp bằng **chính
  `frontend/src/aic/packFile.ts`** (`node runs/a1_rehearsal/merge_packs.mjs`, Node 24 tự
  strip type — không viết lại logic merge bằng Python):

```
pack_op1.json: incoming=27 added=27 conflicts=0 replaced=0
pack_op2.json: incoming=27 added=27 conflicts=0 replaced=0
pack_op3.json: incoming=27 added=27 conflicts=0 replaced=0
merged pack: 81 query(ies)     deterministic bytes on reversed input: true
```

- Gói đã gộp đưa thẳng vào `/api/aic/export`: **`upload_ready: True`**, coverage 81/81,
  `missing_queries: []`, `zip_sha256 bd30150c…`, `decoded_frames_refused: []`.
  -> **cơ chế gộp gói không còn là giả định.** Vẫn chưa diễn tập với 3 người thật trên 3
  máy thật; phần chưa chạy còn lại chỉ là thao tác người.

**Một giới hạn cứng phát hiện khi đọc code, phải nói cho operator trước 21/8:**
`canonicalQuery` (`frontend/src/aic/packFile.ts:112`) **bỏ**
`picked_frame`/`picked_frame_ids`, nên frame người duyệt chọn qua filmstrip A4 **không
sống sót qua file pack**. Kể cả nếu nó sống sót, `DECODE_LEDGER` là ledger **trong RAM
của chính tiến trình** đang chạy (`backend/aic/provenance.py:138`), nên frame do máy B
giải mã không thể được máy A chứng thực. Kết luận vận hành: **người duyệt phụ không dùng
nút `load ±2s` (A4)**; nếu cần frame-exact thì máy giữ quyền nộp phải tự mở filmstrip lại
cho đúng frame đó.

## V4 — P2 thử tải 3,52× · **gate PASS, nhưng đọc kỹ phần nhiễu**

Corpus rác đo tải ở `D:\aic_scale_test\` (đã **xoá** sau khi đo, đúng plan):
tile `features.npy` của `so400m_reshot` lên **624 170 dòng** (3,52×), giữ nguyên 873
video id, mỗi vòng lặp được cấp block `frame_idx`/`shot_id`/`n` riêng để `load_corpus`
không từ chối trùng danh tính. `features` 2,88 GB float32, 281 217 shot,
`load_corpus(..., verify_hash=True)` **PASS**. arm1 **giữ nguyên** corpus CLIP thật —
đúng thiết kế candidate. `DEFAULT_ARMS` không bị đụng: service được dựng bằng tuple
`ArmSpec` riêng (`runs/a1_rehearsal/scale_test.py`).

| 30 câu, EN gõ sẵn | arm1 p50 | arm2 p50 | arm3 p50 | **fusion tổng p50** | p95 | peak WS | peak commit |
|---|---:|---:|---:|---:|---:|---:|---:|
| baseline 177 321 dòng | 152,2 ms | 650,7 ms | 1 231,8 ms | **2 339,2 ms** | 9 408,5 | 4,58 GB | 12,94 GB |
| 3,52× — lượt 1 | 187,4 ms | 971,8 ms | 1 767,7 ms | **2 986,4 ms** | 5 531,6 | 7,26 GB | 15,23 GB |
| 3,52× — lượt 2 | 138,5 ms | 684,5 ms | 1 255,4 ms | **2 117,8 ms** | 3 333,7 | 7,43 GB | 15,22 GB |

```
GATE p50 fusion <= 3 000 ms   PASS  (2 986,4 và 2 117,8 — cả hai lượt)
GATE peak       <= 20 GB      PASS  (7,4 GB working set; 15,2 GB commit)
```

**Đừng đọc 2 986 ms như một biên an toàn 14 ms.** Hai lượt trên **cùng một corpus** lệch
nhau **1,41×** — đúng dạng nhiễu theo đợt của B5, và biên độ nhiễu **lớn hơn hiệu ứng
đang đo**. Số end-to-end 30 câu không phân giải nổi chênh lệch 1,3×.

### Tách chi phí arm — đo trực tiếp, không suy từ end-to-end

`runs/a1_rehearsal/arm_decomposition.py`: encode văn bản qua đúng tower đó (không phụ
thuộc N) rồi gọi đúng `retrieve_candidates` với vector đã encode sẵn (phụ thuộc N),
30 câu × 3 lượt.

| kênh | encode p50 | retrieve @177k | retrieve @624k | tỉ lệ | **dịch** |
|---|---:|---:|---:|---:|---:|
| arm2 (EN, chunking off) | **409,6 ms** | 23,5 ms | 63,0 ms | 2,68× | **0 ms** |
| arm3 (VI, chunking mean) | **856,7 ms** | 23,4 ms | 58,9 ms | 2,52× | **0 ms** |

**Trả lời thẳng câu hỏi của plan §V4:** *không mili-giây nào* trong arm3 là dịch. arm3
khai `query_source="vi"` và đưa tiếng Việt thô vào tower Việt-được; service chỉ chạm NMT
cho arm **cần tiếng Anh mà không có** bản dịch gõ tay/precompute. Chi phí VinAI
~13,4 s/câu nằm **ngoài** cửa sổ nộp, không nằm trong arm.

Cái thật sự tốn là **encode text trên CPU**, và nó **không tăng theo N**. Tăng corpus
177k -> 624k tốn thêm khoảng **+36 ms/arm ~ +72 ms/câu**. Nói cách khác: **kích thước
corpus union gần như miễn phí; tower SigLIP2 trên CPU mới là toàn bộ hoá đơn.** Kết luận
cho Gate 2 ngày 20/8: **union 3,52× sẽ không làm vỡ gate latency**, và nếu cần nhanh hơn
thì chỗ phải tối ưu là encode/precompute vector truy vấn, không phải cắt corpus.

## V5 — Nền tảng / định dạng chính thức · **BLOCKED_EXTERNAL (chưa có artifact BTC)**

Đã soi filesystem + `git fetch`: **chưa có** tài khoản/nền tảng, sample submission,
validator của BTC, gói query thật, manifest chính thức, hay tên file thật.
`docs/Competition/` chỉ có đề 2025 (`btc_queries_2025/R1..R3.txt`) và biên bản tập huấn.
`origin/develop` không có commit mới mang artifact BTC.

Những gì **đã đóng được mà không cần BTC**:

| Cần từ công bố | Trạng thái hôm nay |
|---|---|
| `AIC_EXPECTED_QUERIES` không được để 100 | **Cơ chế đã chạy thật với 81** suốt lượt A1, cả CLI lẫn `/export`. Không phải sửa code, chỉ đặt env trước khi khởi động server |
| Quy ước tên file CSV | `OFFICIAL_NAME_RE` vẫn là guess 2025. Validator đã nhận tên BTC qua `--query-files` (commit `50e29ed`) — **nhưng packer chưa sinh được tên đó**. Đã vá hôm nay |
| Thư mục `submission/` trong ZIP | đúng, đã kiểm trên ZIP thật |
| Trần 100 dòng / không header | code đang ép; **chưa được BTC xác nhận cho 2026** (`btc_questions` P2-2) |
| Trần 100 ký tự đáp án Q&A | code đang ép; chưa xác nhận 2026 |
| UTF-8 / BOM | pack không BOM; validator cảnh báo nếu có BOM |
| video id không `.mp4` | exporter từ chối `.mp4`, đã kiểm |
| frame hay millisecond | **đóng** — BTC nói sơ tuyển chỉ frame, ±1 vẫn đúng (16/8) |
| số câu + cơ cấu | BTC nói đợt 1 **20–25 câu** (~15 KIS / 4 Q&A / 1 TRAKE) — lời nói, chưa có file |
| validator riêng của BTC | BTC nói **có phát** (`1:35:23`); **chưa thấy trên máy** -> chưa chạy đối chiếu được |

**Lỗ đã bịt hôm nay:** BTC nói tên file đáp án phải khớp tên file đề, **kể cả tiền tố
đợt** (`pack1_…`, `2:12:06`). Validator đã biết nhận tên đó; nhưng
`aic_pack_submission.py` **chỉ sinh được `query-<N>-<type>.csv`** — nghĩa là nếu gói BTC
có tiền tố thì đêm 21/8 phải **sửa code** mới nộp đúng tên. Đã thêm `--query-files` cho
packer (lấy tên từ chính file đề BTC) và diễn tập với 81 file đề giả mang tiền tố
`pack1_`:

```
wrote 81 file(s) -> submission/pack1_query-1-kis.csv …        upload_ready True
validator --query-files       : OK VALID -- 8100 rows
validator KHÔNG --query-files : INVALID -- 82 errors   <- vẫn fail-closed, đúng
```

## Cổng đã chạy trong phiên

| cổng | kết quả |
|---|---|
| `ruff check backend/ scripts/ pipelines/ tests/` | **All checks passed**, exit 0 |
| `ruff format --check` (cùng scope) | **192 files already formatted**, exit 0 |
| `python -m compileall backend scripts pipelines` | exit 0 |
| `pytest -q` | **905 passed, 1 skipped, 385 subtests**, 189,58 s, exit 0 |
| `sha256sum -c runs/EVIDENCE_SHA256.txt` | **520/520 OK** — không file nào tôi sửa nằm trong cây evidence |
| frontend `npm test` (`node --test`) | **80 passed, 0 failed** |

## Trạng thái Phase D/E (dense candidate)

`data/aic_corpus_dense1s`, `runs/dense1s/decode_manifest.jsonl`,
`runs/dense1s/reshot_sweep.json`, `data/map-keyframes-dense`: **cả bốn đều ABSENT**.

```
BLOCKED_EXTERNAL: waiting for dense artifact from 24GB machine
```

Baseline: **READY** — `upload_ready: true` đã đạt trên cả hai đường, trên chính máy nộp bài.

---

# Checkpoint 18/8/2026 — diễn tập cuối baseline Round 1 · **GO**

Chi tiết đầy đủ (plan + execution + evidence + finding) nằm trong **một** file:
[`docs/Reports/Round1_Baseline_Final_Rehearsal_2026-08-18.md`](Round1_Baseline_Final_Rehearsal_2026-08-18.md).
Mục dưới chỉ là checkpoint, không phải bản sao.

```
BASELINE ROUND 1 WORKFLOW = GO      (9/9 cổng P0 PASS bằng chạy thật)
```

**Lineage đã chạy lại cho đúng:** `0.5240-standalone` — arm1/arm2 đọc file
**chỉ có `query_en`**, arm3 đọc file **chỉ có `query_vi`** (+ `--query-chunking mean`),
RRF k=3, top=100. `DEFAULT_ARMS` **không** bị đụng.
Đây là điểm khác cốt lõi so với `runs/a1_rehearsal/fused.csv` cũ (chạy trên file
merged EN+VI): hai artifact lệch **6460/8100 dòng**, **0/81** câu trùng thứ tự.
Từ nay diễn tập nào cũng phải sinh ranking bằng layout standalone.

| artifact | path | sha256 |
|---|---|---|
| run manifest | `runs/r1_final_rehearsal/run_manifest.json` | `f65e3317…` |
| reviewed_FINAL | `runs/r1_final_rehearsal/reviewed_FINAL.csv` | `72b2f211…` |
| freeze | `runs/r1_final_rehearsal/freeze.json` | `fbe988bc…` |
| submission ZIP | `runs/r1_final_rehearsal/pack/submission.zip` | `d37b1ab7…` |
| pointer | `runs/r1_final_rehearsal/FINAL_SUBMISSION_POINTER.json` | `d6f3df12…` |

**Tóm tắt P0.** P0-1 lineage · P0-2 manifest/argv/SHA · P0-3 center **trước**
review (586/8100 nudged, idempotent) · P0-4 trace original→center (586/586) ·
P0-5 Q&A frame-first (10/10) · P0-6 freeze · P0-7 pack đúng artifact freeze
(`ranked_sha256` == freeze) · P0-8 `upload_ready: true`, official validator
0 error 0 warning · P0-9 ZIP so với quyết định người: **0 mismatch** trên 8100
dòng + 6 quyết định + 10 Q&A. Tổng thời gian máy: **263,8 s** cho 81 câu, đỉnh
RAM 3,3 GB.

**Center semantic audit** (30 case; máy không có ảnh keyframe/video BTC nên là
audit **cấu trúc + GT**, không phải thị giác): BETTER 14 / EQUIVALENT 14 /
WORSE 2 (cùng **một** move vật lý, đã revert). Quét GT toàn bộ 586 move:
**1 MISS→HIT** (q8 r1 `L30_V017` 2986→3010), **0 HIT→MISS**.

**Q&A:** 10/10 đúng thứ tự; sha `reviewed_frames.csv` không đổi trong lúc gõ đáp án.
**Restart:** repack từ tiến trình mới ra ZIP **trùng byte**, frozen sha không đổi.

**Multi-reviewer:** `NOT_RUN` — thuật toán merge đã có evidence từ trước, phần
thiếu là handoff của 3 người thật trên 3 máy thật.
**Dense (C-P0-1):** `BLOCKED_EXTERNAL`, `data/aic_corpus_dense1s` và `runs/dense1s`
vẫn ABSENT. **Decoded restart (C-P0-2):** `NOT_APPLICABLE` (mapped-only,
`decoded_frame_rows: 0`).

### Bốn việc phải làm trước đêm thi (từ finding của lượt này)

| # | Việc | Vì sao |
|---|---|---|
| F6 | Thêm vào runbook: đặt `AIC_OFFICIAL_MANIFEST` + `AIC_EXPECTED_QUERIES` + `AIC_OFFICIAL_MANIFEST_SHA256` trước khi pack | packer **từ chối chạy** (exit 2, không ghi byte nào) nếu manifest không phải manifest chính thức đang cấu hình |
| F3 | Sau prequal, đếm dòng `WARN: … duplicate (video_id, frame_id)` | `aic_center_in_shot.py` làm trùng slot: 0 trước centering → **44** sau (28 câu), còn **43** sau khi người duyệt thu lại 1. **P1, chưa fix production** — fix đề xuất nằm ở report §N |
| F4 | Kỷ luật "chốt frame → mới gõ đáp án", ghi `qa_review_log.csv` | đã kiểm nốt tầng CLI: đổi frame sau khi gõ đáp án ⇒ `aic_apply_answers.py` exit **0**, không cảnh báo, vẫn đóng gói đáp án cũ |
| F5 | `freeze.json` không được ghim hash của `run_manifest.json` (file này còn lớn lên) | hash lệch đọc y như "freeze hỏng" lúc 2h sáng; ghim bản chụp hoặc bỏ trường đó |

**F1 (giới hạn, không phải lỗi):** máy này không có ảnh keyframe/video BTC, và
deep link YouTube chỉ có độ phân giải **1 giây** — 212/586 cú dịch có hai link
trỏ cùng một giây. Truy ngược **frame** thì đủ (đã revert thật 3 lần), nhưng
*nhìn để phán xử* thì không. Muốn gỡ: cần video/keyframe cục bộ.

### EXACT NEXT ACTION

1. Leader chốt **F3**: có sửa `aic_center_in_shot.py` để khử trùng slot không
   (P1, đổi hành vi script production ⇒ cần chốt trước khi ai đó tự sửa).
2. Đưa **F6** và **F3-check** vào runbook đêm thi.
3. Khi BTC phát gói chính thức: trỏ lại ba biến `AIC_OFFICIAL_*`, chạy lại chuỗi
   trên query BTC thật, **sinh pointer mới** (`official_manifest_*` hiện là `null`).
4. Dense: vẫn chờ artifact máy 24 GB. Không có nó thì Round 1 chạy baseline.
5. Pinned UI Phase 1/2/3: **NOT STARTED**, vẫn chờ Leader duyệt plan.

---

# Checkpoint 18/8/2026 (tối) — Verification pass #2 · **GO giữ nguyên**

Chi tiết ở [`Round1_Baseline_Final_Rehearsal_2026-08-18.md` §R](Round1_Baseline_Final_Rehearsal_2026-08-18.md#r-verification-pass-2--1882026-1905-utc).
Mục này chỉ ghi những chỗ checkpoint bên trên **nói sai** và đã được đính chính.

```
BASELINE ROUND 1 WORKFLOW = GO          (không cổng P0 nào bị bác bỏ)
F3 = CLOSED_OPERATIONALLY_FOR_R1        (tail rehearsal 44 → 0 slot trùng)
F3 PRODUCTION BUG = OPEN_POST_R1        (center_in_shot vẫn vi phạm invariant)
CLI_PINNED_HUMAN_REVIEW_PLAN = READY_FOR_IMPLEMENTATION_AFTER_ROUND1
```

### Ba đính chính bắt buộc

**1. F3 — bản vá đề xuất ở checkpoint trên là SAI.** "Fix đề xuất nằm ở report §N"
(dùng tập `used`) đã bị runtime bác bỏ: nó hạ 44 → **24** slot trùng, **không về 0**.
Lý do có tính cấu trúc — tập `used` chỉ ràng buộc dòng **có dịch**, mà cả 43 nhóm va
chạm đều chứa ít nhất một dòng **đứng yên**. Đừng implement nguyên văn.
Bản vá đúng phải nhìn ở mức **nhóm** (đo: 0 trùng **và** giữ được cú dịch có lợi ở q8).

**2. F1 — máy NÀY CÓ media.** Câu "máy này không có ảnh keyframe/video BTC" ở
checkpoint trên **sai**: đó là đường dẫn mặc định của repo, không phải máy này.
Thực tế `D:/aic_keyframes/keyframes` **873/873** thư mục ảnh và
`D:/aic_videos/videos/video` **873/873** mp4. 586/586 cú dịch giải được ra hai ảnh
JPEG thật; **212/212** cú dịch "cùng một giây" có hai ảnh **khác byte** ⇒ phân biệt
được bằng mắt. F1 chuyển từ *thiếu media* thành *thiếu bước khai `AIC_KEYFRAME_DIR`
+ `AIC_VIDEO_DIR` trong runbook*.

**3. Bảng "4 việc trước đêm thi" — F3 đổi từ "đếm WARN" thành cổng cứng.**
Chỉ đếm dòng WARN là không đủ: người duyệt lượt trước đã xử nhóm đầu bảng của q8 và
**bỏ sót nhóm thứ hai của cùng câu đó** (rank 10/90). Quy trình đúng: liệt kê **mọi**
nhóm → người xử hết → `duplicate_count == 0` → mới freeze.

### Artifact của pass #2 — `runs/r1_duplicate_remediation/`

| | sha256 |
|---|---|
| `reviewed_FINAL_v2.csv` | `5b028211…` |
| `freeze_v2.json` | `857425d7…` (`run_manifest_sha256` cố ý `null` — sửa F5) |
| `pack/submission.zip` | `cee5bb1f…`, 50 718 byte, `upload_ready: true` |
| `run_manifest.json` | `361f8e09…` |
| `FINAL_SUBMISSION_POINTER.json` | `d67e3c94…` |

Kết quả: 44 → **0** slot trùng · 42 nhóm / 85 dòng quyết định · **0** dòng ngoài nhóm
bị thay · **0** trùng bên trong ZIP · ZIP so quyết định người **0 mismatch** (8100 dòng
+ 85 quyết định + 10 Q&A) · prequal **0** dòng WARN duplicate (trước: 43) · official
validator 0 error 0 warning · repack trùng byte · 12 câu GT **không câu nào thụt hạng**.
Đuôi quy trình: **7,7 s**.

Pointer cũ `runs/r1_final_rehearsal/FINAL_SUBMISSION_POINTER.json` (`d6f3df12…`) **vẫn
là** hồ sơ diễn tập 18/8; pointer mới ghi `supersedes_for_rehearsal_purposes` trỏ về nó.
Cả hai vẫn `official_manifest_* = null` — BTC chưa phát gói.

### Runbook đêm thi — **năm** biến, không phải ba

```powershell
$env:AIC_OFFICIAL_MANIFEST        = "<manifest BTC>"        # thiếu ⇒ packer exit 2
$env:AIC_EXPECTED_QUERIES         = "<số câu BTC>"
$env:AIC_OFFICIAL_MANIFEST_SHA256 = "<sha256 file đó>"
$env:AIC_KEYFRAME_DIR             = "D:/aic_keyframes/keyframes"   # thiếu ⇒ duyệt mù 36% cú dịch
$env:AIC_VIDEO_DIR                = "D:/aic_videos/videos/video"
```

### EXACT NEXT ACTION (thay mục cùng tên ở checkpoint trên)

1. **Leader chốt Phase 3**: 3a human-only rồi dừng, hay làm tiếp 3b auto-resolver?
   (Câu hỏi cũ "có sửa `aic_center_in_shot.py` không" đã hết nghĩa — bản vá đề xuất
   sai, và Round 1 không cần sửa production nữa.)
2. Đưa **5 biến env** + bước **liệt kê nhóm va chạm** vào runbook đêm thi.
3. BTC phát gói chính thức ⇒ trỏ lại 3 biến `AIC_OFFICIAL_*`, chạy lại chuỗi,
   **sinh pointer mới**.
4. Dense: vẫn `BLOCKED_EXTERNAL`, chờ máy 24 GB.
5. Pinned UI: plan đã `READY_FOR_IMPLEMENTATION_AFTER_ROUND1`, implementation
   **NOT STARTED** — không bật pha nào trước Round 1.

---

# Checkpoint 19/8/2026 — implementation session, cắt cuối ngày

Chi tiết đầy đủ ở
[`CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md` §N](CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md#n-implementation-execution--1982026).
Mục này chỉ ghi trạng thái để ngày 20/8 đọc là chạy được.

```
NEW REVIEW IMPLEMENTATION = PARTIAL_GO   (4/5 bước §M qua cổng, bước 5 hoãn)
BASELINE FALLBACK         = GO           (bytes trùng khi tắt hết cờ mới)
BASELINE ROUND 1 WORKFLOW = GO           (không bị đụng)
```

### Local commit (chưa push)

```
9c03a8b  feat(aic): gate unresolved collision groups        Phase 3a
efb4efd  feat(aic): pin cli ranking for review              Phase 1 backend
0c29bf7  feat(aic): add non-mutating center suggestions     center --suggest-only
4cf74c1  feat(aic): harden round1 submission gates          Phase 0
b86e032  (mốc trước phiên này)
```

### Đang bật cho Round 1

| Pha | Trạng thái | Tắt bằng cách |
|---|---|---|
| Phase 0 — `--expect-ranked-sha256`, ruler vào verdict, `aic_collision_report`, `--fail-on-duplicate-slots`, `aic_freeze`, `aic_center_audit`, media root trong `aic_env_check` | **ACTIVE** | không truyền flag mới |
| `aic_center_in_shot --suggest-only` + report giàu hơn + cảnh báo slot trùng | **ACTIVE** (cờ tắt mặc định) | không truyền cờ |
| Phase 1 backend `POST /api/aic/review/pin` | ~~ACTIVE nhưng Round 1 không gọi~~ → **ĐÃ GỠ 21/8/2026** (xem §Cleanup) | — |
| Phase 3a — cổng nhóm va chạm + `aic_apply_collision_decisions` | **ACTIVE** | quay về bảng CSV thủ công |

### Hoãn — **0 file frontend bị sửa, không có gì phải revert**

Phase 1-FE + Phase 2 (pinned UI, mô hình 3 giá trị, storage v3): cổng F1/F2/F3/F7/F8
là hành vi cấp component và repo **không có test stack cho component**
(`frontend/src/aic/exportGate.ts` tự ghi điều đó). Cộng thêm: Round 1 chạy CLI
từ đầu đến cuối nên đổi UI không cải thiện được gì cho Round 1, còn
`RANKING_STORAGE_VERSION` 2→3 lại là thay đổi duy nhất không tắt được bằng cờ.
Phase 3b / 4 / 5: hoãn như đã chốt.

### Lệnh Round 1 (đường đang bật)

```powershell
$env:PYTHONUTF8="1"
$env:AIC_OFFICIAL_MANIFEST        = "<manifest BTC phát>"
$env:AIC_EXPECTED_QUERIES         = "<số câu BTC phát>"
$env:AIC_OFFICIAL_MANIFEST_SHA256 = "<sha256 của chính file đó>"
$env:AIC_KEYFRAME_DIR             = "D:/aic_keyframes/keyframes"
$env:AIC_VIDEO_DIR                = "D:/aic_videos/videos/video"
.\.venv\Scripts\python.exe scripts\aic_env_check.py      # in ra media root đang active

# ... 3 arm standalone + aic_fuse + aic_center_in_shot như cũ ...

.\.venv\Scripts\python.exe scripts\aic_collision_report.py <ranked.csv> `
  --machine <fused.csv> --center-report <center_report.json> `
  --corpus-dir data\aic_corpus_so400m_reshot --csv <collisions.csv> --json <collisions.json>

.\.venv\Scripts\python.exe scripts\aic_apply_collision_decisions.py `
  --ranked <ranked.csv> --sheet <collisions.csv> --template <decisions.csv>
#   -> người điền action + final_frame_id, xem ảnh trong cột keyframe_image_*
.\.venv\Scripts\python.exe scripts\aic_apply_collision_decisions.py `
  --ranked <ranked.csv> --sheet <collisions.csv> --decisions <decisions.csv> `
  --out <reviewed.csv> --ledger <ledger.json>

# ... Q&A + aic_apply_answers như cũ ...

.\.venv\Scripts\python.exe scripts\aic_freeze.py --out <freeze.json> `
  --ranked <reviewed_FINAL.csv> --pin <ledger.json> --pin <collisions.csv> `
  --live <run_manifest.json>
#   -> in ra dòng "pack with: --expect-ranked-sha256 <hash>"
.\.venv\Scripts\python.exe scripts\aic_pack_submission.py <reviewed_FINAL.csv> `
  --manifest <manifest> --out-dir <pack> --zip <pack\submission.zip> `
  --expect-ranked-sha256 <hash trên>
.\.venv\Scripts\python.exe scripts\validate_submission.py <pack\submission.zip> `
  --format official_zip --query-manifest <manifest>
.\.venv\Scripts\python.exe scripts\aic_freeze.py --verify <freeze.json>
```

### EXACT NEXT ACTION — 20/8

1. **Chỉ diễn tập + runbook. Không thêm code.** Chạy trọn tuyến trên gói query
   nội bộ một lượt, bấm giờ, và tự tay điền `decisions.csv` để đo thời gian
   người thật mất bao lâu cho ~42 nhóm.
2. Đưa **hai lệnh mới** (`aic_collision_report`, `aic_apply_collision_decisions`)
   và **`aic_freeze`** vào runbook đêm thi, đúng thứ tự ở trên.
3. Quyết định push 4 commit local hay giữ tại máy — hiện **chưa push**.
4. BTC phát gói ⇒ trỏ lại 3 biến `AIC_OFFICIAL_*`, chạy lại chuỗi, sinh pointer mới.
5. Dense: vẫn `BLOCKED_EXTERNAL`, chờ máy 24 GB. Handoff 3 người: vẫn `NOT_RUN`.

---

# Checkpoint 19/8/2026 (tối) — frontend, cắt lần hai

Chi tiết đầy đủ ở
[`CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md` §O](CLI_Pinned_Human_Review_Implementation_Plan_2026-08-18.md#o-frontend-implementation-attempt--1982026-tối).
Mục 19/8 ở trên ghi "frontend hoãn" — **đã làm xong và đã cherry-pick**, mục này
là trạng thái thay thế.

```
FRONTEND                  = GO_FOR_R1
NEW REVIEW IMPLEMENTATION = GO_FOR_R1   (5/5 bước §M)
BASELINE FALLBACK         = GO          (bytes trùng khi tắt hết cờ mới)
```

### Local commit (vẫn CHƯA push)

```
41a4b2e  fix(aic): re-detect collisions on every approval, ...   frontend, cherry-pick
910a1af  feat(aic): pinned cli review on the operator screen     frontend, cherry-pick
d4cceb7  docs(aic): ghi kết quả cắt 19/8
9c03a8b  feat(aic): gate unresolved collision groups             Phase 3a
efb4efd  feat(aic): pin cli ranking for review                   Phase 1 backend
0c29bf7  feat(aic): add non-mutating center suggestions          center --suggest-only
4cf74c1  feat(aic): harden round1 submission gates               Phase 0
b86e032  (mốc trước ngày 19/8)
```

Experiment branch `experiment/pinned-frontend-r1` **giữ lại** để tra cứu
(`72a759c`, `501ead5` — nội dung y hệt hai commit đã cherry-pick).

### Frontend đang bật — dùng thế nào

Đường CLI ở mục trên **không đổi** và vẫn là đường chính. Frontend là đường thứ
hai, chỉ chạy khi bấm nút Pin:

```powershell
# 1. backend
$env:PYTHONUTF8="1"
$env:AIC_KEYFRAME_DIR = "D:/aic_keyframes/keyframes"
$env:AIC_VIDEO_DIR    = "D:/aic_videos/videos/video"
.\.venv\Scripts\python.exe -m uvicorn backend.aic_app:app --port 8010

# 2. UI  ->  http://localhost:5173/aic
npm run dev --prefix frontend
```

Trong màn hình `/aic`:

1. ô **manifest** = manifest BTC phát (hoặc manifest của gói đang duyệt);
2. ô **query id** = câu muốn duyệt;
3. dán đường dẫn `<ranked>.csv` (repo-relative) vào thanh **PIN A CLI RANKING** → **Pin**
   — retrieval **không** chạy, badge `PINNED` + 12 ký tự hash hiện ra, Search bị chặn cứng;
4. nạp `center_report.json` (từ `aic_center_in_shot --suggest-only --report`) — chỉ ghi
   gợi ý, **không** dòng nào đổi frame;
5. mỗi dòng có `m… s… a…` (machine / suggested / approved) + nút `keep` `sug`;
   nhóm va chạm hiện ở panel **COLLISION GROUPS** với ảnh cả hai frame;
6. còn nhóm chưa giải ⇒ **Export bị khoá**; giải hết ⇒ export như cũ;
7. muốn Search lại: bấm **Discard pinned ranking** (không có đường ngầm nào khác).

Reload trình duyệt an toàn: bấm **restore saved** để lấy lại đúng review đã pin
(namespace `vmars.aic.pinned.v3.*`, tách hẳn khỏi blob v2 cũ).

### Bằng chứng đã đo (19/8 tối)

```
frontend      158 test pass · tsc sạch · eslint exit 0 · build OK
python        1017 passed, 1 skipped, 389 subtests · ruff check + format sạch
pin parity    81/81 exact · 8100 rows · diff_rows 0 · retrieval không bị gọi
FE model gate 8100 dòng: gợi ý đổi 0 frame; va chạm khớp CLI 44/43/{2:42,3:1}/28;
              phát lại 85 quyết định người -> 0 trùng, KHÁC BIỆT vs CLI = 0/8100
E2E trình duyệt M1..M11 pass (Search bị chặn, q8 giải đúng, reload trùng khít)
submission    freeze 5b028211233a · upload_ready true · ZIP cee5bb1f04f0 trùng byte
baseline      aic_center_in_shot mặc định replay ra ddd885e10cd1 — trùng byte
```

### EXACT NEXT ACTION — 20/8

1. **Chỉ diễn tập + runbook. Không thêm code.** Chạy trọn tuyến CLI một lượt trên
   gói query nội bộ, bấm giờ, tự tay điền `decisions.csv` để đo thời gian thật
   cho ~42 nhóm.
2. Diễn tập **đường UI** một lượt trên vài câu: pin → nạp report → giải va chạm →
   export, để biết cái nào nhanh hơn cho người thật. Quyết định dùng đường nào
   làm chính trong đêm thi — **cả hai đều đã GO**, đây là chọn theo tốc độ người,
   không phải theo an toàn.
3. Đưa `aic_collision_report`, `aic_apply_collision_decisions`, `aic_freeze` vào
   runbook đêm thi, đúng thứ tự ở mục trên.
4. Quyết định push 7 commit local hay giữ tại máy — hiện **chưa push**.
5. BTC phát gói ⇒ trỏ lại 3 biến `AIC_OFFICIAL_*`, chạy lại chuỗi, sinh pointer mới.
6. Dense: vẫn `BLOCKED_EXTERNAL`, chờ máy 24 GB. Handoff 3 người: vẫn `NOT_RUN`.

---

# Checkpoint 19–20/8/2026 — diễn tập Round 1 trọn tuyến + đo người

Bằng chứng: [`.review/r1_final_rehearsal/`](../../.review/r1_final_rehearsal/).
Artifact: `runs/r1_rehearsal_final_19_8/`. Runbook đêm thi: [`AIC_Operator_Runbook.md` §10](AIC_Operator_Runbook.md).

```
FULL PIPELINE        = PASS
UI HUMAN REVIEW      = PASS_WITH_FINDINGS   (F8 P2, F9 P1 — không chặn)
CLI HUMAN TIMING     = NOT MEASURED         (người bàn lại cho agent điền)
PRIMARY REVIEW       = CLI
FALLBACK / SOÁT LẠI  = UI (/aic, theo từng câu)
ROUND 1 OPERATIONS   = GO   (nhãn REHEARSAL — NOT BTC-OFFICIAL READY)
```

HEAD `e4421b3`, nhánh `Cuong/aic-prelim-r1`. **Không commit code nào trong phiên này** —
code freeze, chỉ docs + `.review/` + `runs/`.

### Chạy lại từ arm1, không replay

| stage | giây | exit | RAM đỉnh |
|---|---:|---:|---:|
| arm1 / arm2 / arm3 | 98,1 / 104,1 / 112,7 | 0 | 3327 MB |
| fusion · center suggest · center overwrite · collision report | 0,3 · 1,4 · 2,3 · 1,3 | 0 | |
| apply collisions · apply answers · prequal · freeze | 1,0 · 0,3 · 3,4 · 0,3 | 0 | |
| pack · validator · repack | 5,0 · 0,3 · 3,3 | 0 | |

**Tổng máy 334,0 s cho 81 câu.** Bốn artifact retrieval **trùng byte** với lượt 18/8
(`d52e6f32` / `13a1f121` / `6b6ffd4f` / fused `98766f8f`), `fused_centered.csv` =
`ddd885e10cd1` cũng trùng byte ⇒ baseline fallback còn nguyên.

### Kết quả

```
va chạm       44 slot phí · 43 nhóm · {2:42, 3:1} · 28 câu · 87/87 dòng có 2 ảnh
              mỗi nhóm có ĐÚNG MỘT rank chưa dời (43 nhóm = 43 STAYER)
remediation   44 -> 0 · 87 dòng quyết · 44 dòng đổi · 0 dòng ngoài nhóm bị đụng
Q&A           0/10 rank-1 frame đổi ⇒ không phải reconfirm
freeze        reviewed_FINAL = 72bbff1f1a77 · 7 pinned + 1 live · --verify OK
pack          upload_ready true · 81 file / 8100 dòng · 0 error 0 warning
ZIP           9555e089b273 · repack TRÙNG BYTE
ZIP vs người  87 quyết định + 10 đáp án · 0 duplicate · 0 mismatch
drills        4/4 fail closed (nhóm dở, frame lạ, sai sha, sai thước đo)
regression    fe 158 pass · tsc/eslint/build sạch · py 1017 pass · ruff sạch
```

### Hai finding mới — CHƯA SỬA (code freeze)

- **F8 (P2)** ảnh keyframe render 96×64 px (`SlotRow.tsx:152,168`,
  `CollisionPanel.tsx:74`) trong khi server trả 1280×720. Đã chữa **ngoài code** bằng
  `runs/r1_rehearsal_final_19_8/build_collision_contact_sheet.py` → một trang 43 nhóm,
  ảnh 640 px, có sẵn đề bài.
- **F9 (P1)** ranking đã pin **không hiện đề bài**. `AicPinnedQuery` không có trường
  chữ; `setQueryEn` chỉ được gọi trong nhánh search (`AicOperatorApp.tsx:291`). Vá
  được phải đổi cả manifest contract lẫn API model ⇒ việc của phiên sau.

### Vì sao CLI là đường chính

Không phải vì nhanh hơn — **CLI chưa được bấm giờ**. Vì bốn sự thật cấu trúc:
UI **không sinh nổi** bài 81 câu (`upload_ready` đòi phủ toàn manifest, mà `/aic` duyệt
một câu một lần); riêng bộ va chạm đã tốn **28 chu kỳ pin**; F9; F8. CLI ghi cả
8100 dòng từ một sheet trong **1,0 s**.

UI vẫn GO cho việc soát lại một ranking đã pin, và cho quy mô 25–35 câu của BTC.
Chặn Search đo được **0 request `/api/aic/search`** suốt buổi.

### EXACT NEXT ACTION

1. **Bấm giờ CLI** — 6 dòng `runs/r1_rehearsal_final_19_8/decisions_CLI_BENCH.csv`,
   contact sheet đã dựng sẵn. ~5 phút, đóng nốt ô trống duy nhất của bảng so sánh.
2. Quyết định push 7 commit local hay giữ máy — **vẫn chưa push**.
3. BTC phát gói ⇒ §10.2 runbook: trỏ 3 biến `AIC_OFFICIAL_*`, chạy `aic_env_check.py`,
   rồi §10.3 trở đi.
4. Nếu có phiên code sau: F9 trước (P1), F8 sau (P2). Qua nhánh + cổng như thường.
5. Dense `BLOCKED_EXTERNAL`; handoff 3 người `NOT_RUN`.

---

# Checkpoint 20/8/2026 — E2E trên gói BTC thật, và F10

Lần đầu chạy trọn tuyến trên **gói đề thật của BTC**
(`THUNGHIEM-bo-de-thi`, 24 câu) thay vì bộ nội bộ 81 câu.
Artifact: `runs/thunghiem_e2e_20_8/`.

```
MACHINE PIPELINE  = PASS      312,7 s (dich 168,0 + may 144,7)
F10               = FIXED     P0, chan bai nop, tim ra o chinh luot nay
SUBMISSION FILE   = CHUA XUAT  — thieu 3 dap an Q&A (buoc nguoi)
```

### Gói thật khác bộ diễn tập ở đâu

```
bo dien tap 81 cau :  {kis: 71, qa: 10}            <- KHONG MOT DONG TRAKE
goi BTC that       :  {kis: 18, qa: 3, trake: 3}   id nhay coc: p1-2, p1-4, khong co 3
```

Thước đo chốt **trước** mọi thứ (runbook §10.2) ⇒ `aic_env_check.py` báo
`9 ok · 3 warn · 0 fail`, và **hai cảnh báo official biến mất** — đóng mục MUST
M-1/M-2 của [audit 20/8](AIC_UI_CLI_Round1_Operational_Audit_2026-08-20.md).

### Đường máy

| stage | giây |
|---|---:|
| import 24 câu · dịch VI→EN vinai offline | — · 168,0 (7,00/câu) |
| arm1 · arm2 · arm3 · fusion | 28,8 · 32,4 · 44,6 · 0,3 |
| trake (đường riêng — `aic_search` từ chối `type=trake`) | 33,7 |
| center suggest · overwrite · collision report | 1,4 · 1,3 · 2,2 |

`fused.csv` = **2400 dòng = 24 câu × 100 slot**, sha `24c3f7e8ac6e`.
Provenance `valid=True, 0 error` — cả 2400 frame là keyframe mapped.
`coverage_ok` · `manifest_is_official` · `validator_valid` đều true.
Packer ghi được 24 file / 2400 dòng và nhận đúng `--query-files` của BTC.

### F10 (P0) — tuple TRAKE bị đếm như từng frame rời

`aic_collision_report.py`, `aic_freeze.py` và `validate_submission.py` bung
`"1612,5456,14012,14632"` thành 4 identity rồi đếm từng cái. `aic_trake` đi bộ
moment cuối trong khi ba moment đầu giữ nguyên, nên **100 đáp án khác nhau bị
đếm thành hàng trăm lần trùng**.

```
truoc:  1156 slot trung / 81 nhom    trong do 1137 (98,4%) la TRAKE gia
        freeze exit 2 — ngay tren fused.csv CHUA qua centering,
        nen khong luong review nao go duoc
sau:      19 slot trung / 18 nhom / 10 cau   (dung bang loc tay)
        freeze fused.csv exit 0 -> pack with: --expect-ranked-sha256 24c3f7e8ac6e...
        freeze fused_centered.csv exit 2 — van chan DUNG 19 va cham that
```

Nó **lệch với hai nơi khác trong repo vốn đã đúng**: `/export`
(`aic_routes.py` — "KIS/Q&A only, a TRAKE answer's identity is its whole event
tuple") và `collision.ts` (`holdsOneIdentity` bỏ qua `frame_ids.length > 1`).

**Sửa:** identity của một dòng = `(video_id, cả tuple frame theo thứ tự)`.
KIS/Q&A là 1-tuple ⇒ **không đổi một byte**. Ba file cùng một luật, đúng như
docstring của chúng vốn yêu cầu.

**Hồi quy trên artifact 81 câu:** `44 / 43 / {2:42, 3:1} / 28` — **trùng khít**
trước khi sửa.

**Gate:** `1042 passed` (trước 1034, +8 test hồi quy), ruff check + format sạch.

### Chặn còn lại — bước người, không được làm thay

3 câu Q&A chưa có đáp án; packer từ chối đúng, `--debug-pack` cũng không lách.

**Và một chỗ phải sửa trong bằng chứng 19/8:** `qa_answers.csv` của lượt diễn tập
**không phải đáp án** — luân phiên `Hà Nội` và một số lẻ, gán cho cả câu hỏi
"hai câu thơ đó là gì" lẫn "tên virus là gì". `zip_vs_approvals.py` báo
`10 qa_answers_checked, 0 mismatch` vì nó kiểm **đáp án có gắn đúng frame không**,
chưa bao giờ kiểm **đáp án có đúng không**.

### 3 đáp án Q&A — đọc từ keyframe thật (20/8)

Đã điền `runs/thunghiem_e2e_20_8/qa_answers.csv` (giữ nguyên file
`qa_answers_TEMPLATE.csv` làm mẫu). Mỗi đáp án kèm cột `evidence` ghi frame đã
đọc được chữ; không câu nào suy từ trí nhớ.

| câu | đáp án | video / frame đọc được | rank-1 của máy |
|---|---|---|---|
| `query-p1-15-qa` | **Giang Ly** | `L30_V072` n=034 / frame **1745** — băng rôn FANA "Xã Giang Ly, huyện Khánh Vĩnh, tỉnh Khánh Hoà / 04.08.2024" | **đúng** (chính frame này) |
| `query-p1-19-qa` | **Hỏa hồng Nhật Tảo oanh thiên địa / Kiếm bạt Kiên Giang khấp quỷ thần** | `L27_V010` n=146 / frame **5535** — hai cột chữ vàng hai bên tượng bán thân trong đền thờ Rạch Giá | **sai video** — `L28_V008` frame 7695 (bài 4 câu của "Mê Kông ký sự") |
| `query-p1-22-qa` | **Nhân bánh cuốn** | `L30_V078` n=031 / frame **1848** — tờ công thức cầm trên tay: tiêu đề "Nhân bánh cuốn", nguyên liệu đầu "Nạc dăm xay 200 gr (ướp bột nêm)" | **sai video** — `L22_V011` frame 18071 (phóng sự lớp nấu ăn ở Úc, không ai cầm công thức) |

**2/3 rank-1 sai video.** Đừng tin rank-1 cho Q&A. Tệ hơn: cả hai video đúng đều
**có mặt trong top-100 nhưng thiếu đúng cái frame chứa đáp án** —
`L27_V010` 8 slot (rank 15/17/20/34/63/76/78/80, gần nhất 5400 ở rank 78);
`L30_V078` 4 slot (rank 10/16/26/62, gần nhất 1917 ở rank 10).

**Đo được, đáng để dùng lại:** truy vấn ad-hoc tiếng Anh mô tả *vật thể trong
khung hình* thay vì nguyên văn câu hỏi —

```
aic_search.py "a person holding a printed paper recipe card listing
  ingredients, cooking class kitchen" --corpus-dir data/aic_corpus_so400m_reshot
  --encoder auto
-> L30_V078 frame=1848   (hang 1, dung y frame chua dap an)
```

trong khi pipeline 3-arm fused xếp chính video đó ở rank 10 và **không** có frame
1848. Cùng cách đó tìm ra `L27_V010` (chấm media-info theo "Rạch Giá/Kiên Giang").
Q&A nên có một vòng truy vấn lại theo mô tả cảnh, không chỉ một lần theo đề bài.

`aic_apply_answers` chỉ ghi *chữ*, không đổi frame: khớp chính xác
`(query_id, video_id, frame_id)` thì lấy nguyên văn, còn lại rơi về đáp án phổ
biến nhất **theo query_id** (H1). Nên với 19/22, chữ vẫn phủ đủ 100 slot và
`--require-complete` vẫn qua — nhưng frame nộp thì **không phải** frame chứng minh.

### Đã đóng gói — `submission.zip`, `upload_ready=True` (20/8/2026)

Leader uỷ quyền trực tiếp cho Claude tự quyết trọn vòng review của lượt này.
Mọi quyết định ghi trong `decisions.csv` cột `reason` kèm đúng câu đó, **không
giả chữ ký người**.

**Va chạm — luật đã áp, thống nhất cả 18 nhóm:** *rank cao nhất trong nhóm giữ
frame giữa shot; các rank còn lại nhận lại một identity nhóm vốn đã phủ.* Frame
giữa shot là thứ duy nhất centering mua được, nên nó phải nằm ở slot đắt nhất —
không phải bị trả về chỉ vì nó là dòng bị kéo. Đã soi mắt 5 nhóm mà luật này giữ
frame bị kéo ở rank tốt (G001 r1, G081 r8, G003 r10, G050 r13, G051 r16): bản
giữa shot tốt hơn hoặc ngang, không nhóm nào xấu đi. G001 r1 rõ nhất — machine
2986 chủ thể **nhắm mắt**, 3010 mặt hướng máy.

```
duplicates_before 19 -> duplicates_after 0
collision_rows_decided 37 / 18 nhom      rows_changed 19
non_collision_rows_changed 0             manual_mapped 0
by_action: keep_current 18, restore_group_identity 19
```

**Q&A — phát hiện quyết định:** `rscore_qa` đòi frame nằm **trong khoảng
ground-truth**, sai khoảng là 0 tuyệt đối. Frame chứng minh của p1-19 (5535)
nằm **shot 82**, slot gần nhất máy xếp (5400) ở **shot 81**; p1-22 (1848) shot
20, slot gần nhất (1917) shot 21. Tức **cả hai câu chắc chắn 0 điểm** dù đáp án
chữ đúng. Không sửa tay vào ranking — cho chính `aic_search` truy vấn lại theo
mô tả cảnh, cả hai đều đưa đúng shot lên **rank 1**:

```
p1-19  "large gold letters ... beside a bronze bust statue ... temple memorial room"
       -> rank 1 = L27_V010:5474 (n=145, shot 82)  cung shot voi 5535
p1-22  "a person holding a printed paper recipe card ... cooking class kitchen"
       -> rank 1 = L30_V078:1848 (n=31,  shot 20)  dung y frame chung minh
```

Hai ranking đó thay trọn 100 slot của hai câu; phần còn lại của bản fused giữ
nguyên. Sau ghép: 2400 dòng / 24 câu / 100 slot mỗi câu / **0 trùng**.

**Chuỗi cổng, số thật:**

```
freeze          exit 0  -> 6 artifact, ranked b958d2e383e4...
pack            exit 0  -> upload_ready=True, provenance_valid=True,
                           manifest_is_official=True, debug_pack=False,
                           24 file / 2400 dong, khong co DO_NOT_UPLOAD.txt
validator zip   exit 0  -> 24 file, 2400 dong, missing_queries []
validator csv   exit 0  -> valid=true, 0 error, 0 warning (--mapped-only
                           --strict-slots --fail-on-duplicate-slots)
freeze --verify exit 0  -> 6/6 artifact khong doi
zip sha256      1d47b467a944fb8ca40047d028a2c333a1cd4f2cf2dd5a530d53a5182a1d53aa
```

Thước đo chính thức trỏ vào đúng gói đang trả lời: `AIC_OFFICIAL_MANIFEST` =
`runs/thunghiem_e2e_20_8/manifest.jsonl`, `AIC_EXPECTED_QUERIES=24`,
`AIC_OFFICIAL_MANIFEST_SHA256=b1b5f439f4c6…` (sha pin: on). **Trước khi nộp vòng
thật phải trỏ lại sang manifest BTC vòng đó** — nếu không `manifest_is_official`
sẽ bật cho nhầm gói.

### Lượt #3 được 6,6 điểm public → vòng soi mắt 18 câu KIS (21/8/2026)

Board public chấm trên ~50% số câu. Đề: **18 KIS / 3 Q&A / 3 TRAKE**. Công thức
`scoring.py`: điểm mỗi câu = trung bình `R@{1,5,20,50,100}`, nên rank 1 = 1,0;
rank 2–5 = 0,8; rank 6–20 = 0,6; rank 21–50 = 0,4; rank 51–100 = 0,2.

Dựng contact sheet **top-5 kèm đề bài** cho cả 18 câu KIS rồi đọc từng câu. Kết
quả: **14/18 rank-1 đúng**, 4 câu có vấn đề, sửa được 3.

| câu | chẩn đoán | sửa | điểm ước tính |
|---|---|---|---|
| `p1-23` | **trượt hẳn** — đề là thị trấn cá mập kiểu *Jaws*, không frame nào có cá mập | tìm ra `L22_V022` (Wellfleet, Cape Cod): banner "CHỦ CỬA HÀNG CAPE SHARK", "ĐỘI CỨU HỘ WELLFLEET, BANG MASSACHUSETTS, MỸ", n=156 có **poster JAWS + mô hình cá mập**. Thay trọn ranking, rank 1 = `18396` | 0 → 1,0 |
| `p1-17` | rank 1 sai video; frame đúng `L30_V092:2491` (n=44) nằm **rank 6** | đẩy lên rank 1 | 0,6 → 1,0 |
| `p1-5` | đúng video nhưng rank 1 là cảnh *đứng nói chuyện*, đề đòi *đang cho dê ăn* | đẩy `675` (rank 4, cả hai đang cho ăn, cùng cười) lên rank 1 | 0,8 → 1,0 |
| `p1-21` | **trượt hẳn** — đề: nghiên cứu cơ chế bay của bọ ở ĐH Lausanne | 9 truy vấn thị giác + quét metadata đều không ra video đúng. **Để nguyên** — đổi bừa không hơn gì | 0 |

**Một lần suýt sai:** `p1-9` tôi chấm là hỏng vì tưởng cô gái mặc áo tím trong
khi đề ghi áo hồng. Mở full-res thì frame rank-1 (`L27_V013:5050`) có **đủ** bà
cụ, cô gái áo hồng quàng khăn rằn, người đội nón lá phía sau *và* chiếc ghe
xanh — sai là do đọc thumbnail. Đã **không** đụng vào. Bài học: chỉ kết luận
trên full-res.

**Đòn bẩy vẫn là truy vấn lại bằng mô tả cảnh.** `p1-23` ra được nhờ mô tả *tấm
poster trên tường tiệm lướt sóng*, không phải nhờ nhắc "cá mập" — CLIP nhìn
thấy vật thể, không đọc được tên riêng như "Lausanne" hay "Wellfleet". Đó cũng
là lý do `p1-21` vẫn trượt: đề chỉ có tên riêng, không có vật thể đặc trưng.

**Chuỗi cổng lượt #4:**

```
apply_answers   exit 0   3/24 cau owe an answer
freeze          exit 0   6 artifact, ranked 0393e339df02...
pack            exit 0   upload_ready=True  provenance_valid=True  debug_pack=False
validator zip   exit 0   valid=True 24 file / 2400 dong, missing []
validator csv   exit 0   valid=true, 0 error, 0 warning
freeze --verify exit 0   6/6 khong doi
zip sha256      80880ecb5d66ff7c15fc752fa517515769c5f69747cf4c3027f6c468911d50b6
```

### EXACT NEXT ACTION

1. **Nộp** `runs/thunghiem_e2e_20_8/submission_v4.zip` (14 646 byte, sha
   `80880ecb5d66…`). Bản lượt #3 giữ nguyên tại `submission.zip`
   (sha `1d47b467a944…`, 6,6 điểm) để so sánh.
2. **11 commit local, vẫn chưa push.**
5. Audit 20/8 cần cập nhật mục E1: hình dạng gói 2026 giờ **đã biết**
   (một `.txt` phẳng mỗi câu, type nằm trong tên file, id có tiền tố phase).


---

## Cleanup 21/8/2026 — gỡ đường `CLI → /review/pin → UI pinned`

Phiên dọn kiến trúc trước khi dựng lại UI. **Không** thiết kế UI mới, **không** dựng
Round Workspace — chỉ đưa repo về một mental model duy nhất để phiên sau xây tiếp.

### Mốc rollback

| | |
|---|---|
| HEAD trước cleanup | `4b3d929` (merge `origin/Cuong/aic-prelim-r1` 4 commit mới vào 11 commit local) |
| Tag off-switch | `backup/pre-cleanup-2026-08-21` → `4b3d929` |
| Tag cũ vẫn giữ | `backup/pre-revert-2026-08-20` → `dd2fa82` |
| Cách quay lại | `git revert` các commit cleanup, hoặc `git checkout backup/pre-cleanup-2026-08-21 -- <path>` |

### Nguyên tắc đã áp

**Không mass-revert.** Cả 6 commit trong tầm ngắm đều nằm trong nhóm 12 commit chưa
push, nhưng ba trong số đó trộn logic dùng lâu dài với wiring chỉ phục vụ pin, nên
`git revert` nguyên commit sẽ kéo mất phần phải giữ. Cụ thể `910a1af` — bản ghi cũ
đoán là "isolated, SAFE_TO_REVERT" — thực ra tạo ra `reviewFrame.ts`, `collision.ts`,
`exportGate.ts`, `CollisionPanel.tsx` **trong cùng một commit** với `PinnedBar.tsx`.
Revert nó là xoá luôn mô hình 3 giá trị và cổng va chạm phía UI.

### Đã gỡ

| Lớp | Symbol |
|---|---|
| API | `POST /api/aic/review/pin` |
| Backend | `backend/aic/pinned.py` (toàn bộ: `build_pinned`, `PinRegistry`, `PIN_REGISTRY`, `resolve_source`, `PinnedSourceError`) |
| Backend | `snapshot.py`: `PINNED_MARKER`, `pinned_snapshot_id`, `is_pinned_snapshot` (đúng 36 dòng `efb4efd` thêm vào) |
| Backend | `/export`: nhánh tra `PIN_REGISTRY` + re-hash file nguồn |
| Model | `AicPinRequest`, `AicPinnedQuery`, `AicPinnedResponse` |
| FE | `pinnedSource.ts`, `pinnedStorage.ts`, `components/PinnedBar.tsx` |
| FE | `aicPin()`, `PinArgs`, type `AicPinnedResponse`/`AicPinnedQuery` |
| FE hook | `pinnedSource` state, `loadPinned`, `discardPin`, `restorePinned` |
| FE app | `runPin`, `discardPin`, `loadCenterReport`, cổng chặn Search, nhãn "Search (pinned)" |
| Storage | namespace `vmars.aic.pinned.v3.*` — code đọc/ghi đã bỏ; **không** viết migration, key cũ trên máy người dùng bị bỏ qua |
| Test | `tests/test_aic_pinned_ranking.py` (25 test), khối I1–I6 trong `test_aic_service_api.py` (10 test), `pinnedSource.test.ts` (6), `pinnedStorage.test.ts` (15) |

### Đã giữ nguyên semantics

`retrieval/service.py` · fusion · `--suggest-only` · mô hình 3 giá trị
`machine / centerSuggested / approved` · `exportFrameId = approved ?? machine` ·
`collision.ts` + `aic_collision_report.py` + `aic_apply_collision_decisions.py`
(`keep_current` / `restore_group_identity` / `manual_mapped`) · cổng `/export` từ chối
hai rank cùng `(video_id, frame_id)` · `aic_freeze` từ chối duplicate · ranked SHA ·
official ruler · provenance · validator · packer · `vmars.aic.ranking.*` v2 · **13/13
CLI script chạy `--help` OK**.

Một thay đổi hành vi có chủ đích: `commit()` trong `useOperatorRanking` giờ luôn gọi
`assignCollisionGroups`, trước kia chỉ gọi khi đang pin. Trạng thái cũ là trạng thái
không ai xử lý được — `collisionBlockedReason` tính cho *mọi* danh sách và sẽ chặn
export, còn panel giải va chạm thì không có group id để render. Retrieval không sinh
slot trùng nên trên đường Search đây là no-op.

### Cổng đã chạy

```text
pytest                1074 -> 1039 passed, 1 skipped, 392 subtests   (= 25+10 test pin, không mất test nào khác)
ruff check            All checks passed!
ruff format --check   109 files already formatted
compileall            exit 0
git diff --check      exit 0
frontend node --test  158 -> 137 pass, 0 fail                        (= 6+15 test pin)
tsc -b                exit 0
eslint                exit 0
vite build            exit 0
freeze --verify       6/6 artifact không đổi (thunghiem_e2e_20_8/freeze_v4.json)
validator official    valid=true, 24 file
collision report      2400 dòng, 0 duplicate, exit 0
route table           10 route /api/aic/*, không còn /review/pin
UI /aic (read_page)   nút "Search" (không phải "Search (pinned)"), không PinnedBar, exportGate còn nguyên
```

### Nợ để lại có chủ đích

- `loadMachineSlots` trong `reviewFrame.ts` **không còn call site production**. Giữ lại
  (có test phủ) vì nó là mối nối cho bước LOCK phiên sau: `Search → machine ranking →
  LOCK`. Xoá rồi dựng lại là cách đánh mất phân biệt "máy nói gì" với "người chọn gì".
- `AicExportQuery.source` / `source_sha256` còn trong request model nhưng **không code
  nào đọc**. Giữ làm ô lineage cho workspace (`aic_import_btc_package.py` đã ghi đúng
  hai tên này), đã sửa docstring để không mô tả đường pin đã chết.
- `runs/r1_impl_gate_19_8/pin_parity_gate.py` còn tham chiếu `/review/pin` — là artifact
  diễn tập untracked, giữ làm hồ sơ.
- Prettier báo lệch style trên 60 file (20 file trong `src/aic/`) — **có sẵn từ trước**
  cleanup, CI chỉ chạy `eslint`. Không sửa trong phiên này.
- Cảnh báo React dev "value prop without onChange" — có sẵn từ trước, quét tĩnh toàn
  bộ `frontend/src/**/*.tsx` không thấy element nào thiếu `onChange`; nguồn là prop
  spread hoặc thư viện bên thứ ba. Ngoài phạm vi.
