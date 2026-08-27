# Verified Fix Queue — Plan50Query

> 🔴 **Cảnh báo 2026-08-12.** Chỗ nào trong file này nói "50 GT thật" thì đọc là
> **GT tổng hợp chưa nghiệm thu**: 93% khoảnh khắc rơi trên lưới 5 giây và 4
> vector timestamp dùng lại giữa các video khác nhau. Dữ liệu đã cách ly sang
> `synthetic_*` ([SYNTHETIC_QUARANTINE.md](../../../data/eval/SYNTHETIC_QUARANTINE.md)).

> **File này là NGUỒN DUY NHẤT cho fix pass tiếp theo.**
> Dựng từ [Plan50Query_Codex_Review_Verification.md](Plan50Query_Codex_Review_Verification.md)
> (verdict `CODEX_REVIEW_MOSTLY_VALID`), trên HEAD `4aa1b7c`.
>
> Chỉ chứa hạng mục **đã được bằng chứng xác nhận**. Đã **loại bỏ**: false
> positive, `UNVERIFIED`, evidence gap, stale, duplicate, external blocker.
> Đừng lấy [Plan50Query_Codex_Review.md](Plan50Query_Codex_Review.md) làm queue —
> severity ở đó chưa hiệu chỉnh và hạng mục P1 thật thì không có ID.

**Tổng: 10 hạng mục — 1× P1, 6× P2, 3× P3.**
Không hạng mục nào đụng thuật toán retrieval/scoring ⇒ **không con số đo nào được
phép đổi** sau fix pass. Nếu một con số đổi, fix đã đi sai.

| # | ID | Sev | Loại | Đụng file |
|---|---|---|---|---|
| 1 | `NEW-01` | **P1** | REPORT_OVERCLAIM | Final Report §7 |
| 2 | `F-01` | P2 | REPORT_MISMATCH | Final Report §3, §7 |
| 3 | `F-02a` | P2 | GT_PROVENANCE | `gt_timestamps_*.jsonl`, Final Report §5 |
| 4 | `F-03` | P2 | GT_QUALITY | `queries_qa.jsonl` ×3 |
| 5 | `F-04` | P2 | DOC_MISMATCH | `Plan4GB.md`, `HuongDanViet30Query.md` |
| 6 | `F-05` | P2 | REPORT_PROVENANCE | Final Report §3.2 |
| 7 | `F-07` | P2 | REPORT_MISMATCH | Final Report §2, §2.1 |
| 8 | `F-06` | P3 | EVIDENCE_HYGIENE | Final Report §2 |
| 9 | `F-08` | P3 | TEST_GAP | `tests/` (file mới) |
| 10 | `F-09` | P3 | GT_QUALITY | `queries_qa.jsonl` |

---

## 1. `NEW-01` — P1 — DoD `9/9 PASS` không đúng

**Root cause.** [Plan50Query_Final_Report.md:230](Plan50Query_Final_Report.md:230)
kết luận **"DoD: 9/9 PASS"**. Soát độc lập cho **4 PASS · 2 PARTIAL · 1 FAIL ·
2 UNVERIFIED**. Thân report *đã* tự khai hạn chế ở §3/§8, nhưng **bảng tổng kết
xoá sạch các cảnh báo đó** — và bảng tổng kết mới là thứ Leader đọc để ký.

**Exact fix scope.** Chỉ sửa bảng §7 + dòng verdict §9 của Final Report:

| DoD | Sửa thành | Lý do |
|---|---|---|
| 1 | ⚠️ PARTIAL | F5 leakage 3/25 + F7/F8 docs stale |
| 2 | ⛔ UNVERIFIED | không ai (kể cả 2 lượt review) mở được video |
| 4 | ❌ FAIL | q311/q314/q325 |
| 7 | ⛔ UNVERIFIED | không lưu `youtube_duration` |
| 9 | ⚠️ PARTIAL | khoảng cách matcher không đo được + center mode không ghi |

DoD 3, 5, 6, 8 giữ nguyên ✅ PASS — đã verify lại và **đúng**.

**Acceptance criteria.**
- Không còn chuỗi `9/9 PASS` trong repo.
- Bảng §7 ghi đúng `4 PASS / 2 PARTIAL / 1 FAIL / 2 UNVERIFIED`.
- §9 nói rõ: bộ dữ liệu **chưa** được nghiệm thu độc lập ở DoD 2 và 7.

**Regression tests.** Không có (thuần tài liệu).

**KHÔNG được sửa nhầm:**
- ⛔ Đừng hạ DoD 3/5/6/8 — bốn ô đó đã verify PASS thật.
- ⛔ Đừng đổi bất kỳ con số điểm nào (0.0448 / 0.0000 / bảng sweep) — chúng đúng.
- ⛔ Đừng xoá §3, §8 — đó là phần report **đã trung thực**; lỗi nằm ở bảng tổng kết.

---

## 2. `F-01` — P2 — Hai số 0 của Q&A không phải phép so exact-vs-provisional

**Root cause.** [scoring.py:225-235](../../../backend/aic/scoring.py:225): `rscore_qa`
đòi **đúng video → đúng frame range → mới** gọi matcher. Đo trên chính run 50 câu:
`co slot dung video = 0/25`. Không query nào qua nổi cửa đầu ⇒ matcher **không bao
giờ được gọi** ⇒ `exact = provisional = 0` là tất yếu, **không đo được gì về
matcher**. Report §3 gọi đó là "bảng điểm cả hai matcher".

**Exact fix scope.** Final Report §3:
- Ghi rõ hai số 0 là **hệ quả retrieval + phiếu review rỗng**, không phải so sánh matcher.
- Ghi rõ `qa_final.csv` được sinh bằng `--no-require-complete` (đường mặc định
  `--require-complete` **cố tình** exit 1 — hành vi đúng).
- Ô DoD 9 → PARTIAL (đã gộp ở `NEW-01`).

**Acceptance criteria.** Người đọc §3 hiểu được rằng khoảng cách matcher **sẽ chỉ
đo được** khi có ≥1 query trả về frame đúng; không câu nào trong report ngụ ý đã đo.

**Regression tests.** Không có.

**KHÔNG được sửa nhầm:**
- ⛔ **Đừng "sửa" `aic_apply_answers.py`.** `exit 1` là cổng fail-closed đúng thiết
  kế, ghi ở [Plan50Query.md:92-96](Plan50Query.md:92). Codex liệt kê nó như triệu
  chứng lỗi — **sai**.
- ⛔ Đừng điền đáp án vào `qa_review_filled.csv` để "có số". Phiếu không chứa frame
  đúng; điền vào là đo một người vận hành biết trước đáp án (chính điều Final
  Report §8.6 từ chối làm — và từ chối **đúng**).
- ⛔ Đừng đổi encoder để "cứu" điểm Q&A — ngoài scope, cần Leader chốt.

---

## 3. `F-02a` — P2 — `_seen` / `_shots` không làm đúng công dụng truy vết

> ⚠️ Đây **chỉ** là phần verify được của F-02. Phần GT authenticity + cổng duration
> là `EVIDENCE_GAP`, **đã loại khỏi queue** — xem §5 của verification doc.

**Root cause.** `_seen` tồn tại để người review truy được đáp án đọc ra từ đâu.
Ba chỗ hỏng đúng công dụng đó:

1. [Plan50Query_Final_Report.md:201](Plan50Query_Final_Report.md:201): *"Mỗi dòng
   GT lưu thêm `_seen`"* — **sai**. Data: 25/50 dòng (0/25 TRAKE, 0/123 event).
2. `q323` (`answers: ['0.8 Km', ...]`) có `_seen` = *"ô cam ghi cự ly còn lại góc
   trên"* — ghi **vị trí** chữ, không ghi **giá trị**. `q324` (`NƯỚC MẮM 1/2M`)
   tương tự: *"dòng chữ trắng ghi tên gia vị kèm định lượng"*.
3. `q371`–`q375`: `_shots: "kiem bang shotcheck"` — placeholder, trong khi 20 dòng
   TRAKE còn lại có shot list cụ thể (vd `"10/22/38/53/65"`).

**Exact fix scope.**
- Sửa câu ở Final Report:201 thành đúng phạm vi thực tế (Q&A only).
- `q323`, `q324`: bổ sung giá trị đọc được vào `_seen`.
- `q371`–`q375`: thay placeholder bằng shot list thật (chạy cổng shot §4.4 và chép
  kết quả).

**Acceptance criteria.**
- Mỗi Q&A `_seen` chứa (hoặc ghi rõ) giá trị đáp án ⇒ tỉ lệ lên 22/25 trở lên.
- 0 dòng còn chuỗi `kiem bang shotcheck`.
- Câu mô tả `_seen` trong report khớp đúng số dòng thực có.

**Regression tests.** Không bắt buộc. Nếu muốn cổng hoá: một test đọc
`gt_timestamps_btc_qa_trake.jsonl` và assert không dòng nào có `_shots` dạng
placeholder.

**KHÔNG được sửa nhầm:**
- ⛔ **Đừng bịa `_seen` cho 25 dòng TRAKE.** Không ai còn mở được video (yt-dlp bị
  chặn); viết `_seen` bây giờ = ngụy tạo. Plan §3.4 **không** yêu cầu `_seen`.
- ⛔ Đừng đổi `t`/`answers` — không có bằng chứng nào cho thấy chúng sai.
- ⛔ Đừng coi placeholder `_shots` là "cổng shot trượt": tôi kiểm lại **25/25 query,
  0 duplicate shot trên 123 event**. Cổng PASS thật; chỉ ghi chép thiếu.

---

## 4. `F-03` — P2 — 3 query lộ đáp án

**Root cause.** [Plan50Query.md:450](Plan50Query.md:450) yêu cầu *"không câu nào lộ
đáp án"*, tự kiểm bằng *"che câu hỏi, đọc mô tả — có đoán ra đáp án không?"*.
Ba câu trượt:

| Query | Đáp án | Chỗ lộ |
|---|---|---|
| [q311](../../../data/eval/queries_qa.jsonl:11) | `dê` | *"lông trắng, tai dài, có sừng ngắn"* + bú bình + dãy chuồng |
| [q314](../../../data/eval/queries_qa.jsonl:14) | `lân` | *"con thú **múa** … dựng đứng bằng hai chân sau trên đỉnh hai cột"* + giám khảo (`múa lân` nằm trong `answers`) |
| [q325](../../../data/eval/queries_qa.jsonl:25) | `tre` | *"rỗng ruột, chia thành từng đốt … nan đã chẻ sẵn để đan"* = định nghĩa cây tre |

**Bằng chứng quy tắc này làm được:** [q315](../../../data/eval/queries_qa.jsonl:15)
(`tôm`) mô tả *"lột và phân loại hải sản"* — **không** lộ. Cùng loại `vat-the`,
cùng người viết. Nên đây là lỗi 3 câu, **không** phải giới hạn cố hữu của câu hỏi
nhận dạng vật thể.

**Exact fix scope.** Viết lại `query_vi` + `query_en` của **đúng 3 câu**: bỏ thuộc
tính định danh trực tiếp, giữ đủ bối cảnh thị giác để vẫn truy xuất được (nghề/khung
cảnh/bố cục/màu/vị trí trong khung).

**Acceptance criteria.**
- Che câu hỏi, đọc mô tả → không suy ra được đáp án. Nên nhờ **người thứ hai** đọc
  mù, đừng tự chấm.
- Vẫn giữ văn phong BTC 3–5 câu (kết hợp `F-09`).
- `aic_make_gt.py` chạy lại sạch; `answers` **không đổi**.

**Regression tests.** Không có (chất lượng nội dung, không tự động hoá được).

**KHÔNG được sửa nhầm:**
- ⛔ **Đừng sửa q315.** Đã kiểm, không lộ.
- ⛔ Đừng đổi `answers` hay `t` của 3 câu — chỉ đổi mô tả.
- ⛔ Đừng viết mô tả ngắn lại để tránh lộ: sẽ vướng chính lý do ở Final Report §2.2
  (query BTC thật median 65 từ) và tạo phép đo lạc quan giả.
  - 🔴 **Sửa 2026-08-12:** "median 65 từ" đo trên `queries_btc_kis.jsonl`, bộ
    **đội tự sinh**, không phải đề BTC. Đề 2025 thật: median **51** từ. Lý do
    "đừng viết ngắn" **không còn đứng vững**; lý do đúng để không sửa 3 câu này
    vẫn là *đừng đổi GT/đáp án cho đẹp điểm*.

---

## 5. `F-04` — P2 — Docs F7/F8 còn trạng thái cũ

**Root cause.** F7/F8 được sửa ở commit `8b6e101` (**trước** khi annotate), rồi
không ai cập nhật lại sau khi `4aa1b7c` giao đủ 50 GT thật.

| File:line | Đang ghi | Sự thật hiện tại |
|---|---|---|
| [Plan4GB.md:18](Plan4GB.md:18) | *"20 skeleton chờ annotate, 0 GT. Mọi `t` = `null`"* | 50 dòng có `t` thật, 0 null |
| [HuongDanViet30Query.md:3,9,16,18](../HuongDanViet30Query.md:9) | *"q301–q360 … 20 skeleton chưa annotate"* | q301–q325 + q351–q375 đã annotate |
| [Plan4GB.md:298](Plan4GB.md:298) | *"plan đang giả định 19g30"* | F8 chốt 19g30 đã được BTC công bố |
| [HuongDanViet30Query.md:157-160](../HuongDanViet30Query.md:157) | cổng `−1 ≤ diff < 15` là *"ngưỡng đúng"* | Plan §3.1 dùng cổng mạnh `\|duration − length\| < 1.0s` |

**Exact fix scope.** Cập nhật 4 chỗ trên.

**Acceptance criteria.** Người đọc mới, chỉ đọc `Plan4GB.md` + `HuongDanViet30Query.md`,
hiểu đúng: 50 GT đã có; 19g30 đã chốt; cổng duration là cổng mạnh.

**Regression tests.** Không có.

**KHÔNG được sửa nhầm:**
- ⛔ Ở `Plan4GB.md:298`, **đừng xoá cả mục**. Chỉ vế *"19g30 là giả định"* là sai.
  Phần **vẫn chưa biết** (mỗi đợt kéo dài bao lâu, bao nhiêu lượt, tính lượt cuối
  hay lượt tốt nhất) là câu hỏi **còn mở** cho BTC — F8 nói rõ đừng gộp hai vế.
- ⛔ Đừng xoá cổng `length − last_pts`; nó vẫn dùng được khi **không** mở được
  YouTube (đúng tình huống hiện tại). Hạ nó xuống fallback, đừng bỏ.

---

## 6. `F-05` — P2 — Bảng độ nhạy không ghi center mode

**Root cause.** `runs/q50/gt_trake_f4.jsonl` có `event_ranges` **trùng 25/25** với
`data/eval/aic_ground_truth_trake.jsonl` ⇒ bảng §3.2 chạy `--center keyframe`
(identity). Nhưng lệnh in trong [Plan50Query.md:413](Plan50Query.md:413) là
`--center midpoint`, và midpoint cho `w_frames=4` ra **0.0000** thay vì **0.0448**.
Report không ghi mình dùng mode nào ⇒ người đọc chạy theo lệnh Plan sẽ tưởng report sai.

**Exact fix scope.** Thêm vào Final Report §3.2: center mode đã dùng, lệnh đầy đủ,
và **một câu giải thích vì sao identity là đúng cho bộ GT này** (đo được: GT mới chỉ
**8%** tâm nằm trên keyframe, so với **86%** của GT nội bộ cũ — không có thiên vị
lưới để phá, nên midpoint sẽ đẩy tâm sang khoảnh khắc chưa ai xem).

**Acceptance criteria.** Từ report, người đọc dựng lại **đúng** lệnh và ra đúng
0.0448 / 0.1372 / 0.2236 / 0.3424 / 0.4320.

**Regression tests.** Không có.

**KHÔNG được sửa nhầm:**
- ⛔ **Đừng chạy lại bằng `--center midpoint` rồi thay số.** Codex hàm ý deviation
  là lỗi — **sai**. Xem §6.2 verification doc.
- ⛔ Đừng đổi mặc định `--center midpoint` trong `aic_gt_variants.py`; mặc định đó
  đúng cho GT KIS cũ.
- ⛔ Đừng bỏ bảng sweep — nó là output có giá trị nhất của cả PR.

---

## 7. `F-07` — P2 — Bảng ablation sai số và thiếu một arm

**Root cause.** Ba lỗi độc lập trong Final Report §2–§2.1:

1. **Arm A ghi sai độ dài.** Report: *"57–83 từ"*. Thực tế q301–q305 = **67, 78,
   85, 80, 83** (min 67, max 85). `git diff f093823 4aa1b7c -- queries_qa.jsonl`
   cho `20 insertions, 0 deletions` ⇒ 5 câu pilot **chưa từng đổi** ⇒ con số đó
   **chưa bao giờ đúng**.
2. **Arm E bị bỏ khỏi report.** `runs/pilot/qa_E.csv` tồn tại và **tốt hơn D**:

   | Arm | Query có slot đúng video | Trúng GT range |
   |---|---|---|
   | A (nguyên trạng) | 0/5 | 0/5 |
   | C (bỏ câu hỏi) | 0/5 | 0/5 |
   | D (rút ngắn) | 3/5 | 2/5 (rank 24, 37) |
   | **E (không báo cáo)** | **5/5** | **3/5** (rank 4, 12, 13) |

3. **`q351`/`q302` bị gọi là *"bằng chứng quyết định"*** (Final Report:51-53) — quá
   mạnh: hai query khác nhau cả loại task, nội dung lẫn cách chấm, nên không cô lập
   được biến "độ dài".

**Exact fix scope.**
- Sửa độ dài arm A thành 67–85.
- Thêm arm E vào bảng, kèm mô tả nó là gì.
- Hạ *"bằng chứng quyết định"* xuống đúng mức (bằng chứng thật là A/C vs D/E).
- Ghi rõ input query của D/E **không được lưu** ⇒ hai arm không chạy lại được.

**Acceptance criteria.** Mọi con số trong §2.1 tái lập được từ `runs/pilot/*.csv`;
không arm nào tồn tại trong artifact mà vắng trong report.

**Regression tests.** Không có.

**KHÔNG được sửa nhầm:**
- ⛔ **Đừng hạ kết luận "nguyên nhân là độ dài".** Hướng nhân quả được **củng cố**:
  cả hai arm ngắn (D, E) thắng cả hai arm dài (A=0, C=0). Codex nói *"chưa hoàn toàn
  reproducible"* — thiếu là **văn bản query**, không phải kết luận.
- ⛔ Đừng bịa lại query D/E rồi gọi là "input gốc". Chạy lại thì phải ghi là **arm
  mới**, số mới.
- ⛔ Đừng rút ngắn 25 query Q&A để điểm đẹp — nhưng **lý do đã đổi**: Final
  Report §2.2 (77/100 "query BTC thật" vượt ngưỡng) đo trên bộ tự sinh, và trên
  88 câu đề thật con số là **36/88 (41%)**. Lý do còn lại là đừng sửa input cho
  hợp kết quả, không phải "đề BTC vốn dài".

---

## 8. `F-06` — P3 — Pilot checkpoint không có bằng chứng đi kèm

**Root cause.** Commit `f093823` chứa data pilot nhưng không kèm điểm/report;
`runs/pilot/` untracked ⇒ Codex kết luận `UNVERIFIED`.

**Nhưng bằng chứng mạnh hơn Codex tưởng** — tái lập được:

```
scripts/aic_make_gt.py <f093823:gt_timestamps> --only-type trake -o <tmp>
   -> wrote ... (5 queries: trake=5)
scripts/aic_eval.py runs/pilot/trake.csv --gt <tmp>
   -> Coverage: 5/5 GT queries have a submission
   -> Mean Final Score: 0.0960          # khớp đúng Final Report §2
```

Cộng: cây commit `f093823` chỉ có 5+5 (40 câu vắng mặt); `runs/pilot/*.csv` đúng 5
query id đó; `0.0960 ≠ 0.0448` (nếu dựng ngược từ run 50 câu thì phải trùng); mốc
thời gian `22:48` commit → `22:50–23:02` artifact pilot → `23:45` artifact 50 →
`23:51` commit scale.

**Exact fix scope.** Thêm vào Final Report §2 đúng **lệnh tái lập trên** + ghi chú
`runs/pilot/` là untracked.

**Acceptance criteria.** Người review chạy 2 lệnh đó và tự thấy `0.0960`.

**Regression tests.** Không có.

**KHÔNG được sửa nhầm:**
- ⛔ **Đừng commit ngược một "biên bản checkpoint" đề ngày 2026-08-10.** Đó là ngụy
  tạo hồ sơ, tệ hơn hẳn khoảng trống nó vá.
- ⛔ Đừng commit `runs/pilot/` vào git chỉ để "có evidence" — chính sách artifact đã
  chốt ở R4-FIX-5.

---

## 9. `F-08` — P3 — F3/F4 không có test CLI

**Root cause.** `grep` toàn `tests/`: **0** match `--only-type`; `test_aic_search_query_embeddings.py`
có **0** match `translate`. Hai fix này chỉ được nghiệm thu bằng chạy tay ⇒ có thể
hồi quy âm thầm mà full suite vẫn xanh.

**Exact fix scope.** Thêm test (file mới, đừng sửa test cũ):
- `aic_make_gt --only-type qa|trake|kis`: đúng số dòng, lọc **trước** validation
  (dòng loại khác **không** làm fail), và `--only-type` + không cờ cho ra tổng khớp.
- `aic_search --query-embedding-file` + `--translate`: **exit 2**, thông điệp đúng,
  và **không** nạp corpus/NMT (bắt bằng thứ tự log hoặc mock).

**Acceptance criteria.** Revert thủ công `aic_make_gt.py:173-200` hoặc
`aic_search.py:236-253` ⇒ có test **đỏ**. `pytest -q` xanh sau khi thêm.

**Regression tests.** Chính hạng mục này.

**KHÔNG được sửa nhầm:**
- ⛔ Đừng đổi hành vi `--only-type` / guard F4 — cả hai đã verify đúng
  (`qa=25`, `trake=25`, gộp 50; guard chặn trước khi nạp model). Chỉ **thêm test**.

---

## 10. `F-09` — P3 — Độ dài query lệch guideline 60–80 từ

**Root cause.** [Plan50Query.md §4.3](Plan50Query.md:349) yêu cầu 60–80 từ.

- `query_en` ngoài range: **q303=85, q305=83, q309=58**
- `query_vi` ngoài range: **q301=88, q303=83, q304=86, q306=86, q323=59**

**Exact fix scope.** Chỉnh độ dài 8 câu trên — **gộp chung lượt sửa với `F-03`** để
chỉ phải kiểm lại query một lần.

**Acceptance criteria.** Mọi `query_en`/`query_vi` nằm trong 60–80 từ, hoặc report
ghi rõ lý do chấp nhận lệch.

**Regression tests.** Không bắt buộc.

**KHÔNG được sửa nhầm:**
- ⛔ Đừng dùng hạng mục này làm cớ rút toàn bộ query xuống 13–22 từ như arm D/E.
  Đó là **cách chắc chắn** tạo ra một phép đo lạc quan giả.

---

## Cổng bắt buộc sau khi fix

```powershell
$env:PYTHONUTF8="1"
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\ruff.exe check backend scripts tests pipelines
.\.venv\Scripts\ruff.exe format --check backend scripts tests pipelines
.\.venv\Scripts\python.exe scripts\aic_make_gt.py data\eval\gt_timestamps_btc_qa_trake.jsonl --map-dir data\map-keyframes-aic25-b1\map-keyframes --only-type qa -o data\eval\aic_ground_truth_qa.jsonl
```

Đường nền hiện tại (đo trên `4aa1b7c`, phải giữ nguyên):
`651 passed, 1 skipped, 18 subtests` · ruff check exit 0 · ruff format `164 files
already formatted` · `qa=25`, `trake=25`, 0 `t: null`.

**Cổng cuối, quan trọng nhất:** sau fix pass, chạy lại eval và xác nhận
**TRAKE = 0.0448** và **Q&A exact/provisional = 0.0000** *không đổi*. Toàn bộ queue
này là sửa tài liệu/annotation/test — **nếu một con số đo đổi, fix đã đi sai phạm vi
và phải dừng lại soát.**

---

## Ngoài queue — đọc trước khi ai đó "sửa thêm cho chắc"

| Hạng mục | Vì sao KHÔNG có trong queue |
|---|---|
| GT authenticity (DoD 2) | `UNVERIFIED` — 4 đường kiểm đều tắc, yt-dlp bị YouTube chặn. Không có evidence nào cho thấy GT sai. **Không phải bug.** |
| Cổng duration (DoD 7) | `EVIDENCE_GAP` — Plan §3.4 không yêu cầu lưu `youtube_duration`. Khuyến nghị hygiene cho lần annotate sau, không phải finding. |
| "Timestamp đáng ngờ" | **BÁC BỎ.** GT mới 8% trùng keyframe vs 86% của GT chép lưới cũ ⇒ bằng chứng ngược hướng cáo buộc. |
| Điểm TRAKE thấp (0.0448) | Đúng như [Plan50Query.md §5.3](Plan50Query.md:418) dự đoán. Không phải bug, **không sửa**. |
| `MultilingualClipTextEncoder` thiếu chunking | Capability gap có thật, nhưng **cố ý hoãn** ngoài scope Plan — Leader chốt, vì đổi encoder làm đổi điểm cả KIS. |
| Matcher ngữ nghĩa Q-06 / dung sai TRAKE | External blocker — chờ BTC trả lời. |

---

*Queue dựng bằng verification pass 2026-08-11 trên HEAD `4aa1b7c`. Mọi con số ở
đây là output chạy thật, không lấy từ mô tả. Agent không ký APPROVED — Leader ký
sau khi tự verify.*
