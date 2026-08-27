# Làn B — vá findings trước T3.2, và kết luận bàn giao

**Ngày:** 2026-08-23 · **Làn B** · **Nhánh:** `codex/lane-b-t32-review-handoff` ·
**Base:** `e2a402b` · **Review nguồn:** [`AIC_LaneB_PreT32_Review_Fixes_2026-08-23.md`](AIC_LaneB_PreT32_Review_Fixes_2026-08-23.md)

File này là **chủ sở hữu duy nhất** của: trạng thái vá từng finding, kết luận cổng ra Làn B,
và **hợp đồng byte-equality 18 câu** giao cho Làn A.

---

## 1. Kết luận

```text
NO-GO FOR T3.2 OCR INTEGRATION
```

**Một** cổng còn đỏ, và nó đỏ vì chờ người chấm nhãn chứ không phải vì thiếu công cụ:
7 câu text-bearing chưa có nhãn độc lập. Toàn bộ hạ tầng đã sẵn — 7 sheet đã sinh, protocol
đã niêm phong, `check`/`build` fail-closed đã chạy được. Ước lượng ~7 × 10–20 phút của người.

Mười ba cổng còn lại **xanh**. Không artifact bất biến nào bị đụng: `backend/` có **0 dòng
diff**.

Trong lúc vá còn phát hiện **một defect thứ 15 review chưa bắt** — xem LB-P105 ở §4.

---

## 2. Cổng ra Làn B

Theo đúng 15 dòng §9 của review:

| # | Cổng | Kết quả |
|---|---|---|
| 1 | Sealed OCR source hashes vẫn khớp | **XANH** — `afee009c…` / `1a17c56a…`, khớp từng byte |
| 2 | 177 321 unique `(video_id,n)`, zero map mismatch | **XANH** — đo lại: 0 trùng, 0 mismatch, 0 unmapped |
| 3 | Canonical corpus identity + hashes locked | **XANH** — pin trong `RUN.json` và `control_lock_r1.json` |
| 4 | Producer code/config/input provenance locked hoặc `UNKNOWN`+blocked | **XANH** — input đã hash; 3 mục `UNKNOWN` đã vào `Problem.md` |
| 5 | Clean baseline SHA + mọi input/output hashes | **XANH** — `git_dirty=false` **thật**, `HASHES.txt` verify được |
| 6 | Raw-core **và** production-order baseline đều có | **XANH** — hai kênh, hai hash khác nhau |
| 7 | 7/7 text-bearing independently evaluable | **ĐỎ** — chờ người chấm (§5) |
| 8 | 18/18 non-text hoặc formal byte-equality amendment | **XANH** — cổng byte-equality, không cần nhãn |
| 9 | Exact 7/18 gate fixture handed off | **XANH** — `ocr_gate_groups_r1.json` |
| 10 | A2 resolved bằng amendment hoặc correct source | **XANH** — [amendment](AIC_OCR_A2_Amendment_2026-08-23.md), A2' chạy thật `GATE GREEN` |
| 11 | Missing query/rank coverage fails closed | **XANH** — `aic_bench.py --acceptance` |
| 12 | `DEFAULT_ARMS` unchanged | **XANH** — `backend/` diff 0 dòng |
| 13 | `DEFAULT_SO400M_CORPUS_DIR` unchanged | **XANH** — vẫn ở `service.py:423` |
| 14 | No immutable source artifact overwritten | **XANH** — kiểm từng file, §6 |
| 15 | Lane A exit gate cũng PASS | **ngoài phạm vi** — việc Làn A |

---

## 3. Baseline sạch — điều run cũ không có

`runs/pre_t32_baseline_lock_20260823/` · 25 câu · 3 arm · 64,5 s

```text
git_commit  7ca53eb5a1d77c4530f9fa5122b8fc5de07bf95b
git_dirty   false          <- bảo đảm, không phải ghi chú: --require-clean fail-closed
env         AIC_DIVERSIFY=None  AIC_OFFICIAL_CORPUS=None
            AIC_CENTER_MAX_RANK=None  AIC_MAPPED_ONLY=None
corpora     data/aic_corpus                 80 760 shots  meta_matches_bytes=true
            data/aic_corpus_so400m_reshot   51 642 shots  meta_matches_bytes=true
inputs      benchmark 045b1ae2…  english a0f8a1ef…  script 09e7995c…
```

**Kết quả đáng ghi:** replay sạch cho `ranked.csv` **trùng từng byte** với run lịch sử —
`9b4925e4…`, 87 029 byte, cả hai. Nên LB-02 vẫn đúng (run cũ **không tự chứng minh được** nó
tái lập: nó ghi commit `85c2d20` trong khi `argv` dùng `--chunking-profile`, option chỉ commit
ở `a336a73` sáu phút sau) — nhưng **bytes thì không sai**. Hồ sơ hỏng, kết quả đúng. Ghi cả hai.

### Cổng byte-equality giao cho Làn A

`data/eval/control_lock_r1.json`:

| kênh | control (18 câu) — **cổng** | text (7 câu) — ghi nhận, không gác |
|---|---|---|
| `raw_core` | `45f2dc412f5783f7…` | `e9dea8144685b0d5…` |
| `production_order` | `c9b68f79161cfea0…` | `3583b0d816d02c2b…` |

Hai giá trị control khác nhau **chính là** lý do phải khóa cả hai thứ tự: `aic_arm_raw.py` ghi
RRF thô, còn `aic_routes.py:400-406` áp lại `diversify_by_shot` theo mặc định — đo được lệch
**24/25 câu và 1954/2500 vị trí** trên default corpus.

Cách Làn A dùng:

```bash
.venv/Scripts/python.exe scripts/aic_control_lock.py verify --lock data/eval/control_lock_r1.json --ranked <run mới>/ranked.csv --channel raw_core --report <run mới>/CONTROL_GATE.md
```

Đọc kết quả: 18 câu **không đổi** *và* 7 câu **đổi** ⇒ kênh OCR đã chạy và đúng phạm vi. Cả
hai cùng không đổi ⇒ kênh tắt hoặc trơ — cũng là một kết quả phải báo. `text_sha256` tồn tại
để khẳng định được vế thứ hai, không phải để gác.

> `REPLAY_GATE` (`aic_bench.py:49`): giữ **bật** cho baseline; **tắt** (`--no-gate`) cho lần
> nghiệm thu của Làn A. q12 nằm trong 7 câu, nên một cải thiện OCR hợp lệ sẽ làm nó dịch và
> bắn một cổng vốn dựng để pin replay đợt 1. Ghi lý do, không chỉ ghi cờ.

---

## 4. Từng finding

| ID | Trạng thái | Đóng bằng |
|---|---|---|
| LB-01 | **hạ P0→P1, đã đóng** | Không có drift (§4.1). Pin identity trong `RUN.json` + lock |
| LB-02 | **đã đóng** | `--require-clean`; `RUN.json` ghi env + corpus identity + hash input; `HASHES.txt` |
| LB-03 | **đã đóng** | Hai kênh trong `control_lock_r1.json`; `production_order` dựng offline |
| LB-04 | **ĐỎ — chờ người** | Kit đã sẵn (§5); 18 câu chuyển sang byte-equality |
| LB-05 | **đã đóng** | `ocr_gate_groups_r1.json`, kèm negative test q13 |
| LB-06 | **đã đóng** | [Amendment A2](AIC_OCR_A2_Amendment_2026-08-23.md) |
| LB-07 | **đóng có `UNKNOWN`** | [Addenda](AIC_LaneB_Provenance_Addenda_2026-08-23.md) + `Problem.md` |
| LB-08 | **đã đóng** | Identity guard + 614 nhóm trùng frame |
| LB-P101 | **đã đóng (cơ chế)** | Cưỡng chế độc lập; q4 phải ground lại — thuộc phần chờ người |
| LB-P102 | **đã đóng** | `--acceptance` + `skipped.jsonl` + bảng "Nhãn không được chấm" |
| LB-P103 | **không cần vá** | Báo cáo triển khai **đã** ghi q12 "ĐỎ theo chữ" + "chưa promote" |
| LB-P104 | **chờ người** | q3 phải adjudicate lại — trong kit |
| LB-P201 | **đóng có `UNKNOWN`** | Addenda §2 |
| LB-P202 | **đóng có `UNKNOWN`** | Addenda §3 |
| **LB-P105** | **mới, đã đóng** | Xem dưới |

### 4.1 LB-01 gán nhầm thư mục

Review viết *"Current `data/aic_corpus_so400m_reshot/meta.json` có 80.776 shots"*. Đo lại:

| path | n_shots | rows_sha256 |
|---|---:|---|
| `data/aic_corpus_so400m_reshot` (default) | **51 642** | `d2a7abed…` |
| `data/aic_corpus_so400m_parity` | **80 776** | `0604b3bf…` |

Ba bằng chứng độc lập cho thấy default path **không** drift:
`sha256sum` file thật khớp `meta.json` ở cả hai thư mục; lệnh T1.3 ghi parity ra **thư mục
mới** và `runs/reshot_parity/REPORT.md` nói rõ *"không ghi đè gì"*; và các mốc tiền-T1.3 trong
plan khớp **chính xác** corpus reshot (q12 `L22_V029` kf53-55 cùng shot 22, q24 = 2 shot,
q18 = 6 shot) — nếu đã bị ghi đè thì ba số này không thể còn đúng.

Làm theo hướng sửa #2 của LB-01 sẽ **ghi đè production bằng parity bytes**, phạm chính §8 của
review. **Root cause vẫn đúng**: `data/*` gitignored, git chỉ khóa chuỗi path.

Kéo theo: `8c17b7a0…` mà LB-02 gọi là *"replay HEAD với current default corpus"* thực ra là
output đã lưu của `fused_parity_baseline` (corpus = parity).

### 4.2 LB-P105 — mới, review chưa bắt

`aic_make_silver.py:325` demote chỉ khi `failed and confidence in GRADED`. q3 là `LOW`, ngoài
`GRADED=("HIGH","MEDIUM")`, nên `window: FAIL: no mapped keyframe inside 866.9-868.6s`
**không** demote — dòng vẫn xuất, và vì `--graded-only` là opt-in nên **mặc định vẫn chấm nó**.
Một nhãn có check hỏng vẫn vào mẫu số.

Chạy `--acceptance` trên baseline sạch, đỏ đúng 3 nhãn:

```text
query-p1-1-kis   no expected_video
query-p1-2-kis   no expected_video
query-p1-3-qa    verification FAIL: ['window']
```

### 4.3 Số cần đính chính

| Finding | Review ghi | Đo lại |
|---|---|---|
| LB-03 | 23/25 câu, 1607/2500 vị trí | **24/25, 1954/2500** trên default corpus (số kia là của parity) |
| LB-04 | control "chỉ được score một phần" | **4/18** dùng được (q13, q18, q19, q24) |
| LB-05 | cần contract mới | Tagger **đã có** ở `aic_make_benchmark.py:63` |
| LB-07 | thiếu recognizer thresholds/config | **Đã có sẵn** (`min_confidence 0.3`, `upscale 2.0`, `cascade`) |

---

## 5. Việc còn lại của người — đường găng duy nhất

```bash
.venv/Scripts/python.exe scripts/aic_ocr_gate_labels.py check
```

Bảy sheet ở `runs/ocr_gate/sheets/`, mỗi tile đã in sẵn `video_id` / `n` / `pts_time` /
`frame_id`. Điền `data/eval/ocr_gate_adjudication.jsonl`, chạy `check` tới khi xanh, rồi
`build`.

**Hai câu cần cẩn thận:**
- **q4** phải ground lại **không mở `runs/ocr/`**. Nhãn cũ dựa vào `LONDON ZOO`/`ZSL` đọc từ
  chính artifact OCR — dùng nó để chấm OCR là vòng lặp. Bộ dò vòng lặp sẽ bắt nếu cửa sổ
  trùng khít cái mà một pass OCR-grounding ngây thơ cho ra.
- **q3** phải adjudicate lại: cửa sổ 866,9–868,6 s hiện **không có mapped keyframe nào**.

Ba verdict: `GROUNDED` · `NOT_IN_CORPUS` · `UNRESOLVABLE`. Hai cái sau bị loại khỏi cổng nhưng
**báo bằng mẫu số có tên** — cần thiết vì q9/q15/q17/q23 chưa ai nhìn, và LB-06 đã chứng minh
ít nhất một chuỗi vòng 1 không có trong corpus.

> Cưỡng chế độc lập bằng máy (schema từ chối `ocr_expect`, allowlist bằng chứng, bộ dò vòng
> lặp, seal ghi hash của thứ bị loại) làm việc **trích dẫn** OCR thành bất khả và bắt đúng chữ
> ký của q4. **Không cái nào chứng minh người chấm đã không liếc.** Phần còn lại là bảo đảm
> thủ tục: một người có tên, có giờ, trên protocol niêm phong trước.

---

## 6. Không đụng gì — kiểm từng file

`git diff e2a402b HEAD` trên từng artifact bất biến:

```text
unchanged  runs/ocr/ocr_keyframes.jsonl        unchanged  data/eval/benchmark_r1.jsonl
unchanged  runs/ocr/ocr_manifest.jsonl         unchanged  data/eval/silver_r1.jsonl
unchanged  runs/ocr/ocr_meta.json              unchanged  data/eval/queries_p1_vi2en_vinai.jsonl
unchanged  runs/ocr/README.md                  unchanged  docs/.../21-8-24GB_OCR_Rerank_Density.md
unchanged  runs/ocr/HANDOFF_SUMMARY.txt        unchanged  docs/.../AIC_LaneB_PreT32_Review_Fixes...md

backend/ diff: 0 dòng
```

Một bẫy đã tránh được: `core.autocrlf=true` trên máy này, và không khai `.gitattributes` thì
git lưu `ranked.csv` thành 84 528 byte LF thay vì 87 029 byte CRLF — đổi sha256 thành
`fce8f33b…` và làm trượt đúng lệnh `sha256sum -c` mà reviewer được yêu cầu chạy. Đã khai
**trước** commit đầu tiên. (Cổng byte-equality tự nó miễn nhiễm vì so bản chiếu canonical,
nhưng `ranked_sha256` trong lock thì không.)

---

## 7. File mới

| File | Nội dung |
|---|---|
| `data/eval/control_lock_r1.json` | **Hợp đồng byte-equality 18 câu**, hai kênh |
| `data/eval/ocr_gate_groups_r1.json` | Hợp đồng 7/18 + negative test q13 |
| `data/eval/ocr_gate_protocol.json` | Seal niêm phong trước, seed 20260823 |
| `data/eval/ocr_gate_adjudication.jsonl` | Khung chờ người chấm |
| `runs/pre_t32_baseline_lock_20260823/` | Baseline sạch + `RUN.json` + `HASHES.txt` |
| `runs/ocr_identity_20260823/` | 614 nhóm trùng frame, toàn bộ size 2 |
| `runs/ocr_gate/sheets/` | 7 sheet chấm nhãn |
| `scripts/aic_eval_common.py` | Provenance, predicate 7/18, chiếu canonical |
| `scripts/aic_control_lock.py` | Khóa và verify cổng byte-equality |
| `scripts/aic_ocr_gate_labels.py` | `plan` / `fixture` / `check` / `build` |
| `scripts/aic_ocr_identity_guard.py` | Guard hai tầng khoá |
| [Amendment A2](AIC_OCR_A2_Amendment_2026-08-23.md) · [Addenda provenance](AIC_LaneB_Provenance_Addenda_2026-08-23.md) | LB-06 · LB-07/P201/P202 |

Blocker chưa gỡ được: [`Problem.md`](Problem.md), mục *Cập nhật 2026-08-23 (Làn B)*.

---

## 8. Tái lập

```bash
.venv/Scripts/python.exe -m pytest -q tests/test_aic_*.py -p no:cacheprovider
```

```bash
sha256sum -c runs/EVIDENCE_SHA256.txt
```

```bash
.venv/Scripts/python.exe scripts/aic_ocr_identity_guard.py --report-dir runs/ocr_identity_check
```

```bash
.venv/Scripts/python.exe scripts/aic_control_lock.py verify --lock data/eval/control_lock_r1.json --ranked runs/pre_t32_baseline_lock_20260823/ranked.csv --channel production_order
```
