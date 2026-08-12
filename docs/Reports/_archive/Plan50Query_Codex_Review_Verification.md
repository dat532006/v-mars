# Independent Verification — Codex Review của `Plan50Query.md`

> Ngày verify: 2026-08-11 · Chế độ: **VERIFICATION-ONLY**
> Không sửa code/data/tests/docs hiện có. Không push, không merge.
> File cần xác minh: [Plan50Query_Codex_Review.md](Plan50Query_Codex_Review.md)

---

## 1. Verification verdict

**`CODEX_REVIEW_MOSTLY_VALID`**

Cả 9 finding của Codex đều **chỉ vào một thứ có thật** — không có finding nào bịa.
Chất lượng bằng chứng cao: Codex có đối chiếu SHA-256, chạy lại eval, trích đúng
`file:line`. Ba con số tôi thử bẻ đều đứng vững (D = 3/5 & 2/5 rank 24/37;
`_watch` 50/50; pytest 651).

Nhưng review cần **6 chỗ hiệu chỉnh**:

1. **2 finding bị thổi severity** (F-01, F-02 từ P1 → P2): cả hai là lỗi *độ chính
   xác của báo cáo*, không phải lỗi code/data, và bản thân Final Report đã tự
   khai hạn chế đó ở ba chỗ khác nhau.
2. **1 finding bị đánh giá quá dè dặt** (F-06 `UNVERIFIED` → `PARTIALLY_CONFIRMED`,
   P2 → P3): pilot **tái lập được**, Codex không thử phép tái lập đó.
3. **1 suy diễn bị bằng chứng phản bác** (tín hiệu timestamp "đáng ngờ" ở §7) —
   xem §4.
4. **2 finding sai root cause / phóng đại scope** (F-05, F-07).
5. **1 chỗ tôi sai và Codex đúng**: con số `_seen` 20/25 (xem §4.2).
6. **Hạng mục nghiêm trọng nhất không được cấp finding ID.** Codex viết ở §13
   rằng claim `DoD 9/9 PASS` không chấp nhận được, nhưng không biến nó thành
   finding — nên nó sẽ **rơi khỏi mọi fix queue** dựng từ danh sách finding.
   Tôi nâng thành `NEW-01`, P1 (§7).

Kết luận điều hành: **review dùng được**, nhưng đừng dùng nguyên severity của nó
để quyết. P1 thật sự chỉ có **một** (`NEW-01`), và nó không nằm trong danh sách
finding của Codex.

---

## 2. Reviewed HEAD / base / environment

| Item | Actual |
|---|---|
| HEAD | `4aa1b7cc3667a04fcb77aa1d73b8e750663a6bc2` |
| Base (remote) | `origin/Cuong/vi-query-reembed-netcafe` = `143b810c9d6ae149ad151659261e9f6cc6e25b4b` |
| Merge-base | `143b810c9d6ae149ad151659261e9f6cc6e25b4b` — khớp Codex |
| Local ref drift | `Cuong/vi-query-reembed-netcafe` (local) = `4aa1b7c` — **Codex ghi đúng**, không dùng làm base |
| Implementation commits | `8b6e101` → `f093823` → `4aa1b7c`, cả ba là ancestor của HEAD |
| Diff scope | 16 files, +906/−95 — khớp Codex |
| Commit times | `22:03:32` → `22:48:42` → `23:51:32` (+0700) |
| pytest | `651 passed, 1 skipped, 1 warning, 18 subtests passed in 65.97s` · exit 0 |
| ruff check | `All checks passed!` · exit 0 |
| ruff format --check | `164 files already formatted` · exit 0 |

Working tree: chỉ thêm file report này; không file nào của implementation bị sửa.

---

## 3. Matrix toàn bộ finding của Codex

| ID | Codex sev | Verification status | Final sev | Evidence | Fix? |
|---|---|---|---|---|---|
| **F-01** Q&A exact-vs-provisional | P1 | `PARTIALLY_CONFIRMED` | **P2** | `qa_review_filled.csv` 0/750, `qa_final.csv` 0/2500, apply mặc định `EXIT=1` — tôi chạy lại đúng vậy. Nhưng 0/25 query có slot đúng video ⇒ hai số 0 là **hệ quả cấu trúc**, không phải lỗi giấu | ✅ (thu hẹp) |
| **F-02** GT authenticity / duration gate | P1 | `PARTIALLY_CONFIRMED` (tách 3 phần) | **P2** phần verify được · phần còn lại `EVIDENCE_GAP` | Report:201 ghi "mỗi dòng GT lưu `_seen`" — data chỉ **25/50**. q323/q324 `_seen` ghi *vị trí* chữ chứ không ghi *giá trị* đáp án. 5 dòng `_shots: "kiem bang shotcheck"`. Duration/frame: **không kiểm được** (§5) | ✅ (chỉ phần verify được) |
| **F-03** Leakage q311/q314/q325 | P2 | `CONFIRMED` | **P2** | Đọc cả 4 câu `vat-the`. q311 (lông trắng/tai dài/sừng ngắn→dê), q314 ("múa"+cột+giám khảo→lân), q325 (rỗng ruột/chia đốt/chẻ nan→tre) đều đoán ra khi che câu hỏi. **q315 (tôm) KHÔNG lộ** — chứng minh quy tắc làm được | ✅ |
| **F-04** Docs F7/F8 stale | P2 | `CONFIRMED` | **P2** | `Plan4GB.md:18` vẫn "20 skeleton, 0 GT"; `HuongDanViet30Query.md:3,9,16,18` vẫn gọi q301–q360 là skeleton; `Plan4GB.md:298` vẫn coi 19g30 là giả định; `HuongDanViet30Query.md:157-160` vẫn dạy cổng yếu `−1 ≤ diff < 15` | ✅ |
| **F-05** Sensitivity center mode | P2 | `CONFIRMED_WITH_CORRECTION` | **P2** | `runs/q50/gt_trake_f4.jsonl` có `event_ranges` **trùng 25/25** với GT thật ⇒ chạy `--center keyframe`, không phải `--center midpoint` như lệnh Plan. **Nhưng deviation là ĐÚNG** — xem §6.2 | ✅ (chỉ ghi rõ provenance) |
| **F-06** Pilot checkpoint | P2 | `PARTIALLY_CONFIRMED` (mạnh hơn Codex nhiều) | **P3** | Tôi **tái lập được điểm pilot**: `Mean Final Score: 0.0960` từ GT commit `f093823` + `runs/pilot/trake.csv`. Cây commit `f093823` chỉ có 5+5, 40 câu vắng mặt | ✅ (chỉ ghi lệnh tái lập) |
| **F-07** Ablation D/E provenance | P2 | `CONFIRMED_WITH_CORRECTION` | **P2** | D khớp chính xác (3/5 video, 2/5 GT, rank 24 & 37). **E = 5/5 video, 3/5 GT, không có trong report.** Report ghi arm A "57–83 từ" nhưng thực tế **67–85**, và git chứng minh q301–q305 **không đổi** từ commit pilot | ✅ |
| **F-08** Test gap F3/F4 | P3 | `CONFIRMED` | **P3** | `grep` toàn `tests/`: 0 match `--only-type`; 0 match `translate` trong `test_aic_search_query_embeddings.py` | ✅ |
| **F-09** Độ dài query lệch 60–80 | P3 | `CONFIRMED` | **P3** | EN ngoài range: q303=85, q305=83, q309=58. VI ngoài range: q301=88, q303=83, q304=86, q306=86, q323=59 | ⬜ tùy chọn |

**Tổng: 9 finding — 3 CONFIRMED, 2 CONFIRMED_WITH_CORRECTION, 3 PARTIALLY_CONFIRMED,
1 CONFIRMED (P3, optional). 0 false positive ở cấp finding. 0 stale. 0 duplicate.**

---

## 4. Sub-claim bị bác / đính chính

### 4.1 ❌ BÁC — "tín hiệu timestamp đáng ngờ" (Codex §7, mục *Adversarial timestamp signal*)

Codex nêu: 123/123 timestamp TRAKE là số nguyên, 113/123 là bội số 10, "10 event
trùng chính xác keyframe", và gọi đó là *"tín hiệu cần evidence bổ sung vì Plan
yêu cầu không copy `pts_time`"*.

Codex **không đo đường nền**. Tôi đo:

```
=== qa: n=25 ===
  exactly on a keyframe (<1ms): 2/25   (8%)
  dist / half-gap ratio: p50=0.32
=== trake: n=123 ===
  exactly on a keyframe (<1ms): 10/123 (8%)
  dist / half-gap ratio: p50=0.25
```

Đối chiếu đường nền ghi trong chính docstring của
[aic_gt_variants.py:3-9](../../../scripts/aic_gt_variants.py:3): GT nội bộ cũ — bộ
**thật sự** được tạo bằng cách mở ảnh keyframe rồi chép timestamp — có
**86/100 trùng chính xác keyframe và 100/100 trong vòng 1 frame**.

GT mới: **8%**. Đó là tỉ lệ trùng **ngẫu nhiên**, không phải dấu vết chép lưới.
Nói cách khác, nếu ai đó ngụy tạo GT bằng cách rẻ nhất (chép `pts_time`), chữ ký
để lại là 86% — ta thấy 8%. **Bằng chứng chỉ ngược hướng với hàm ý của Codex.**

Còn việc timestamp toàn số nguyên thì giải thích lành tính: tua tới giây tròn rồi
đọc khung hình tại đó. Keyframe nằm ở `frame_idx/fps` (thời điểm lẻ), nên seek số
tròn **tự nhiên rơi ra ngoài lưới**. Hai Q&A có giá trị lẻ (`752.833`, `14.5`)
cho thấy bước tinh chỉnh §3.2(5) có được dùng khi cần.

Đính chính duy nhất còn lại: mẫu số nguyên gợi ý bước nhị phân §3.2(5) **không**
được áp cho event TRAKE. Điều đó không làm GT sai (khung hình tại giây đó là thật),
chỉ có nghĩa mốc là "giây tròn gần khoảnh khắc" chứ không phải "khoảnh khắc tinh
chỉnh". Không đủ để thành finding.

### 4.2 ⚠️ Codex ĐÚNG, tôi sai — `_seen` 20/25

Matcher đầu tiên của tôi ra 19/25 và tố thêm q302. Sai ở phía tôi: `_seen` của
q302 có ghi biển số `'47H / 028.59'`, chỉ khác dấu phân cách so với `answers`
(`47H-028.59`). **Con số 20/25 và danh sách q311/q314/q315/q323/q324 của Codex là
chuẩn.** Ghi lại đây vì một verification pass không được im lặng khi chính nó hụt.

### 4.3 ⚠️ Đính chính — "`aic_apply_answers` fail exit 1" không phải bằng chứng lỗi

Codex liệt kê `exit 1` như một triệu chứng. Thực ra đó là **cổng fail-closed chạy
đúng thiết kế**, và [Plan50Query.md:92-96](Plan50Query.md:92) ghi rõ
`--require-complete` mặc định **on**. Pipeline từ chối sinh submission có đáp án
rỗng là hành vi mong muốn. Điều đáng ghi nhận là `qa_final.csv` phải được sinh
bằng `--no-require-complete` mà report không nói — đó mới là khoảng trống.

### 4.4 ⚠️ Đính chính — q351/q302 "không cô lập được độ dài"

Codex nói đúng về mặt phương pháp, và tôi xác nhận: Final Report:51-53 gọi cặp
q351/q302 là *"bằng chứng quyết định"* — quá mạnh, vì hai query khác nhau cả loại
task lẫn nội dung lẫn cách chấm. Bằng chứng thật nằm ở arm A/C/D/E.

---

## 5. `UNVERIFIED` / `EVIDENCE_GAP` — **không đưa vào fix queue**

### 5.1 GT authenticity (DoD 2) — `UNVERIFIED`

Tôi thử **bốn** đường độc lập, tất cả đều tắc:

| Đường | Kết quả |
|---|---|
| Keyframe JPEG cục bộ | Không có. `keyframe_path` dạng `Keyframes/L25_V052/345.jpg` là đường dẫn submission, không có thư mục tương ứng trên đĩa |
| `data/frames/` | Là dataset W1 cũ (`video_001`–`video_015`), **0/25** video GT có mặt |
| `data/ocr/`, `data/asr/` | Cũng chỉ phủ `video_001`–`video_015` ⇒ không đối chứng OCR/ASR được |
| `yt-dlp` metadata-only | `ERROR: [youtube] VE8zB4YjGw4: Sign in to confirm you're not a bot` — **tôi tái lập đúng blocker của Codex** |

⇒ Không xem được khung hình thật ⇒ **không kết luận GT đúng hay sai**. Theo đúng
nguyên tắc: *không biến việc reviewer không xem được video thành bug.*

**Bằng chứng gián tiếp ủng hộ GT là thật** (đã nêu §4.1): phân bố lệch lưới
keyframe 8% vs 86%; `_watch` khớp `media-info` 50/50; timestamp cuối ≤ `length`
50/50; `_seen` nhiều dòng chi tiết tới mức không thể suy từ title/detector
(vd q303: *"chú thích đỏ 'Ông TRẦN HÙNG CƯỜNG / GIÁM ĐỐC HỢP TÁC XÃ TÂN LỘC
THÀNH...'; đồng hồ 18:35:41"*).

### 5.2 Cổng duration (DoD 7) — `UNVERIFIED`

Không field nào lưu `youtube_duration`; chỉ có `media-info.length`. Không tính lại
được `|duration − length| < 1.0s`. Claim loại `L26_V213` (106.861s vs 312s) chỉ
tồn tại trong report/commit message.

**Lưu ý phân định:** Plan §3.4 **không** yêu cầu lưu `youtube_duration`, nên đây
là *evidence gap*, **không phải vi phạm Plan** ⇒ không vào fix queue. Nhưng nó
khiến DoD 7 **vĩnh viễn không ai nghiệm thu được** — nêu ở §8 như khuyến nghị
hygiene, không phải finding.

### 5.3 Thứ tự thời gian của việc *chấm* pilot — `UNVERIFIED` phần dư

Git chứng minh được thứ tự **dữ liệu**; không chứng minh được thời điểm **chạy
chấm**. Xem §6.3 — phần chứng minh được lớn hơn Codex kết luận nhiều.

### 5.4 External

- Matcher ngữ nghĩa chính thức của BTC (Q-06): chưa có trả lời.
- Dung sai TRAKE thật của BTC (câu 1): chưa có trả lời. **Điểm thấp không phải bug.**
- Encoder long-query: capability gap là thật (xác nhận ở §6.4), nhưng sửa encoder
  đã được **cố ý hoãn** ngoài scope Plan ⇒ không tính là lỗi của PR này.

---

## 6. Hiệu chỉnh severity + root cause

### 6.1 F-01: P1 → **P2**

Codex xếp P1. Hạ vì:

- **Không có lỗi code.** `rscore_qa` ([scoring.py:225-235](../../../backend/aic/scoring.py:225))
  đòi đúng video → đúng frame range → mới gọi matcher. Tôi đo trên chính run 50 câu:
  `co slot dung video=0/25`. Không query nào qua nổi cửa đầu tiên ⇒ matcher **không
  bao giờ được gọi** ⇒ `exact = provisional = 0` là tất yếu toán học, không phải
  phép đo hỏng.
- **Không có số bịa.** Hai số 0 là thật.
- **Report tự khai hạn chế ở ba chỗ**: §3 (*"chưa đo được"*), §8.3, §9.
- Phiếu review rỗng là **hệ quả của phương pháp đã công bố** (§8.6: chỉ điền đáp án
  cho query mà phiếu thực sự chứa frame đúng) — và 0/25 nên không có gì để điền.

Phần còn thật: ô DoD 9 tick `✅ PASS` trong khi thân report nói chưa đo được, cộng
với việc không ghi `--no-require-complete`. Đó là P2 độ chính xác báo cáo.

### 6.2 F-05: `CONFIRMED_WITH_CORRECTION` — Codex sai root cause

Codex kết luận *"semantics/config không khớp Plan"*, hàm ý deviation là lỗi.
**Deviation mới là lựa chọn đúng.**

`--center midpoint` sinh ra để **phá thiên vị lưới keyframe** ở một GT *đang có*
thiên vị đó (GT cũ: 86% nằm trên keyframe). GT mới có **8%** — không có thiên vị
để phá. Áp midpoint sẽ đẩy tâm GT sang một thời điểm **không ai từng xem**, tức là
chấm hệ thống trên khoảnh khắc chưa được xác nhận có chứa sự kiện. Đó là phép đo
tệ hơn, không phải tốt hơn.

⇒ Lỗi thật **chỉ là**: report in bảng mà **không ghi center mode**, nên người đọc
cầm lệnh trong Plan (`--center midpoint`) chạy lại sẽ ra `0.0000` thay vì `0.0448`
và tưởng report sai. Fix là **một dòng provenance**, không phải chạy lại.

### 6.3 F-06: `UNVERIFIED` → `PARTIALLY_CONFIRMED`, P2 → **P3**

Codex nói *"commit `f093823` không có pilot score"* rồi dừng. Nhưng điểm pilot
**tái lập được** — tôi chạy:

```
scripts/aic_make_gt.py <f093823:gt_timestamps> --only-type trake -o <tmp>
  -> wrote ... (5 queries: trake=5)
scripts/aic_eval.py runs/pilot/trake.csv --gt <tmp>
  -> Coverage: 5/5 GT queries have a submission
  -> Mean Final Score: 0.0960
```

`0.0960` khớp **chính xác** Final Report §2. Cộng thêm:

- cây commit `f093823` chứa **đúng** 5 Q&A + 5 TRAKE; 40 câu còn lại **vắng mặt**;
- `runs/pilot/*.csv` chứa **đúng** 5 query id đó (`q301–q305`, `q351–q355`);
- điểm pilot `0.0960` **khác** điểm 50 câu `0.0448` — nếu pilot được dựng ngược từ
  run 50 câu thì hai số phải trùng;
- mốc thời gian nhất quán: commit pilot `22:48:42` → artifact pilot `22:50–23:02`
  → artifact 50 câu `23:45–23:46` → commit scale `23:51:32`.

Phần **không** chứng minh được chỉ còn: thời điểm *chấm* so với thời điểm *viết*
40 câu. Và cách "sửa" nó — commit ngược một biên bản checkpoint bây giờ — chính là
**ngụy tạo hồ sơ**. Vì vậy hạ xuống P3 và fix chỉ là ghi lệnh tái lập.

### 6.4 F-02: P1 → **P2** (phần verify được)

Phần `EVIDENCE_GAP` chiếm phần lớn F-02 và theo nguyên tắc **không** vào fix queue.
Phần verify được là lỗi báo cáo/dữ liệu ⇒ P2:

- `Plan50Query_Final_Report.md:201` — *"Mỗi dòng GT lưu thêm `_seen`"* — **sai**,
  data có 25/50 (0/25 TRAKE, 0/123 event).
- q323/q324: `_seen` ghi **vị trí** chữ (*"ô cam ghi cự ly còn lại góc trên"*)
  nhưng không ghi **giá trị** đáp án (`0.8 Km`) ⇒ đúng công dụng của `_seen` bị hỏng.
- q371–q375: `_shots: "kiem bang shotcheck"` — placeholder, trong khi 20 dòng anh em
  có shot list cụ thể.

Xác nhận riêng: cổng shot **thật sự PASS** — tôi kiểm lại 25/25 query, **0 duplicate
shot** trên 123 event. Placeholder là lỗi *ghi chép*, không phải cổng trượt.

### 6.5 F-07: `CONFIRMED_WITH_CORRECTION`, giữ **P2**

Xác nhận đúng: D khớp chính xác; input D/E không tồn tại; arm A ghi sai độ dài
(report "57–83", thực tế **67–85**, và `git diff f093823 4aa1b7c` cho
`20 insertions, 0 deletions` ⇒ q301–q305 **chưa từng đổi**, nên con số đó chưa từng
đúng); **arm E hoàn toàn vắng mặt trong report** dù kết quả tốt hơn D:

```
--- D (rut ngan)  [qa_D.csv] ---   3/5 video, 2/5 GT   (rank 24, 37)
--- E (khong bao cao) [qa_E.csv] --- 5/5 video, 3/5 GT (rank 4, 12, 13)
```

**Đính chính scope:** Codex viết *"causal claim ... chưa hoàn toàn reproducible"*.
Hướng nhân quả thì **được củng cố**, không suy yếu: tôi tái lập cả 4 arm từ artifact,
và **cả hai** arm query ngắn (D, E) đều thắng **cả hai** arm query dài (A=0, C=0).
E không phải bằng chứng bất lợi bị giấu — nó là bằng chứng **thuận** bị bỏ quên.
Thiếu là **văn bản query cụ thể**, không phải kết luận.

---

## 7. New finding

### `NEW-01` — **P1** — `REPORT_OVERCLAIM`

> Ghi nhận công bằng: Codex **có** nêu ý này ở §13 (*"Claim `9/9 PASS` ... không được
> chấp nhận"*) nhưng **không cấp finding ID**. Vì mọi fix queue đều dựng từ danh sách
> finding, hạng mục nghiêm trọng nhất sẽ rơi mất. Tôi nâng nó thành finding.

**Claim:** [Plan50Query_Final_Report.md:230](Plan50Query_Final_Report.md:230) —
**"DoD: 9/9 PASS."**

**DoD tôi tự soát độc lập:**

| DoD | Verdict | Bằng chứng của tôi |
|---|---|---|
| 1 F1–F8 + pytest + ruff | **PARTIAL** | F1/F2/F3/F4/F6 PASS thật; pytest 651 + ruff 0 PASS thật; nhưng F5 (leakage) hỏng 3/25, F7 + F8 docs còn stale (F-04) |
| 2 mỗi câu đã xem hình thật | **UNVERIFIED** | 4 đường kiểm đều tắc (§5.1) |
| 3 ≥20/25 OCR/số/giờ/tên riêng | **PASS** | `{gio:5, ocr:7, ocr-so:1, so:4, ten-rieng:4, vat-the:4}` ⇒ 21/25 |
| 4 không câu nào lộ đáp án | **FAIL** | q311/q314/q325 (F-03) |
| 5 TRAKE khác shot, `w_frames=4` | **PASS** | 123 event, cửa sổ `distinct sizes=[9]`, 0 duplicate shot |
| 6 ≥20 video, ≥12 video mới | **PASS** | 25 video; base `de50613` có 12; 24 ngoài base |
| 7 cổng duration | **UNVERIFIED** | không lưu `youtube_duration` (§5.2) |
| 8 `aic_make_gt` sạch, không `t:null` | **PASS** | regenerate `qa=25`, `trake=25`, gộp 50; 0 null |
| 9 bảng exact+provisional+sweep | **PARTIAL** | bảng có, nhưng khoảng cách matcher không đo được (F-01) và center mode không ghi (F-05) |

**Độc lập: 4 PASS · 2 PARTIAL · 1 FAIL · 2 UNVERIFIED.** Trùng khớp kết luận của
Codex §13.

**Vì sao P1:** dự án này **từng dính overclaim** (W2 P0-B "Full HD/UNBLOCKED" giả),
và convention review bắt buộc *default verdict = BLOCKED khi chưa đủ bằng chứng
runtime*. Một dòng `9/9 PASS` đặt ở cuối tài liệu bàn giao là **đúng cái tín hiệu**
mà Leader dùng để ký. Trong đó có **một ô FAIL** (DoD 4) và **hai ô không ai nghiệm
thu được**. Không phải lỗi kỹ thuật — là lỗi **cổng tin cậy**, và nó nghiêm trọng
hơn mọi finding còn lại cộng lại.

**Không phải P0** vì: không có số bịa, không có code sai, và thân report đã tự khai
hạn chế ở §3/§8 — mâu thuẫn nằm ở **bảng tổng kết**, không phải ở phần phân tích.

---

## 8. Final conclusion

**`CODEX_REVIEW_MOSTLY_VALID`** — review đọc được, dùng được, nhưng phải kèm hiệu
chỉnh ở §6 trước khi giao cho fix pass.

**Điều Codex làm tốt và cần được giữ nguyên:**

- Không quy điểm TRAKE thấp thành bug — đúng như phân tích §5.3 của Plan.
- Không tạo finding CODE_BUG cho encoder vì việc sửa đã được cố ý hoãn.
- Khoanh leakage chính xác 3 câu, **không** vơ cả 4 câu `vat-the` (q315 sạch).
- Giữ GT authenticity ở `UNVERIFIED` thay vì suy diễn thành cáo buộc.

**Điều phải bỏ đi:** hàm ý "timestamp đáng ngờ" ở §7 — bằng chứng đo được chỉ
ngược hướng (§4.1).

**Thực sự cần fix: 10 hạng mục** — 1× P1, 6× P2, 3× P3. Xem
[Plan50Query_Verified_Fix_Queue.md](Plan50Query_Verified_Fix_Queue.md).

**Nên chạy fix pass tiếp theo không: CÓ.** Toàn bộ 8 hạng mục là sửa
report/docs/data-annotation + 2 test CLI — **không hạng mục nào đụng thuật toán
retrieval hay scoring**, nên rủi ro hồi quy thấp và không làm thay đổi bất kỳ con
số đo nào.

**Khuyến nghị hygiene (không phải finding, không vào queue):** lần annotate sau,
lưu `youtube_duration` đo được ngay trong dòng GT. Chi phí một field; đổi lại DoD 7
từ *vĩnh viễn không nghiệm thu được* thành *kiểm bằng một lệnh*.

**Cảnh báo cho người đọc verdict này:** tôi **không** xác nhận GT đúng. Tôi xác nhận
GT **không mang chữ ký của cách ngụy tạo rẻ nhất**, và mọi kiểm tra tĩnh khả thi đều
PASS. Muốn nghiệm thu DoD 2 thật thì vẫn phải có người mở được video và đối chiếu
`_seen` — việc đó chưa ai làm được, kể cả Codex, kể cả tôi.

---

*Verification pass này không sửa code/data/tests/docs hiện có, không push, không
merge, và không ký APPROVED lên bất kỳ contract nào.*
