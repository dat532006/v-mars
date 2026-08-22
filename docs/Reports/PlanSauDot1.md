# Kế hoạch vá sau Đợt 1 — hai làn song song, nén còn 4 ngày việc + 2 ngày diễn tập

**Ngày:** 2026-08-22 · **Nhánh:** `Cuong/aic-prelim-r1` · **Mốc:** đợt 2 ngày **28/8**
· **Quỹ thời gian: 6 ngày, chia 2 làn chạy song song**

Nguồn đã xác minh:
- [`Dot1fix.md`](Dot1fix.md) — 74 khẳng định từ `lỗi đợt 1.txt` + `AIC_Round1_Search_Findings_and_SearchV2_Direction`
- [`21-8-24GB_OCR_Rerank_Density.md`](21-8-24GB_OCR_Rerank_Density.md) — đã xác minh ở §7.1
- [`SoiMat_24Cau_Dem_21_8_2026.md`](SoiMat_24Cau_Dem_21_8_2026.md) — sổ tay mắt đêm thi 21/8
- `AIC_BTC_Round1_Query_Forensics_2026-08-21.csv` + hai bản `ui_export_…ws_6-0db71d`

Kế hoạch này **chỉ chứa việc có bằng chứng đo được**. Mỗi task có: lý do (dẫn số),
làn, lệnh, cổng nghiệm thu, ước lượng công. Không có task nào kiểu "thêm reranker
cho tốt hơn".

> **Bản 22/8 chiều — ba thay đổi so với bản sáng:**
>
> 1. **Thêm T5a — ô chèn frame thủ công.** Đêm 21/8 đội soi video ra frame đúng
>    nhưng **không có đường nào đưa nó vào bài nộp**. Đã xác minh: chức năng này
>    không tồn tại ở bất kỳ mức nào (§4). Nó không phụ thuộc task nào và được kéo
>    từ cuối lịch lên **ngày đầu tiên**.
> 2. **Chia hai làn song song** theo năng lực máy (§2), nén việc thực chất còn
>    **4 ngày**, để 26–27/8 diễn tập chứ không code.
> 3. **Thêm T6 — bốn lỗ vận hành từ đợt 1** mà không báo cáo nào bắt (§9). Một
>    trong số đó làm chết 2/3 arm ở đúng phút đắt nhất của đêm thi.

---

## 0. Tình hình sau xác minh

### 0.1 Năm lỗi kỹ thuật đã chứng minh, xếp theo số câu bị ảnh hưởng

| # | Lỗi | Bằng chứng | Số câu dính |
|---|---|---|---:|
| **L1** | **Manifest validate chĩa nhầm bộ đề** | Repo chỉ có manifest của đề *thử nghiệm* (24 câu, q18/q4=trake, q16 `n_events=4`); q16 đợt 1 nộp 3 frame → `CONFIRMED_WRONG` | 1 (mất trắng) |
| **L2** | **Text tower cắt query ở 63 token** | 17/25 câu, trung vị mất 36%; arm1+arm2 chạy `query_chunking="off"` | **17** |
| **L3** | **Corpus so400m gộp shot 3.2× quá thô** | 51 642 shot ở ngưỡng 0.80 (CLIP: 80 760); cửa sổ đáp án q24 dài 31s gộp thành **1 shot** | ≥3 (q12, q18, q24) |
| **L4** | **TRAKE không dịch, không dùng metadata** | `trake_search` không gọi `event_texts()`; VI→EN đổi hạng frame đúng **161/185 → 1/185** | 1 (q16) |
| **L5** | **Không có kênh OCR** | 0 lần nhắc `ocr` trong toàn bộ `backend/aic/`; 7/25 câu bấu vào chữ trên hình, **4/4 câu Q&A** | **7** |

Cộng dồn (có chồng lấn): **ít nhất 19/25 câu** dính ≥1 lỗi.

### 0.2 Bốn lỗ vận hành — mới, chưa báo cáo nào bắt (chi tiết §9)

| # | Lỗ | Bằng chứng | Hậu quả đo được |
|---|---|---|---|
| **V1** | **Không có đường chèn frame tự tìm** | không một ô nhập `video_id`/frame/timestamp nào trong `frontend/src/aic/`; `pickFrame()` không đổi được `video_id`; filmstrip hardcode **±2s** | Công soi mắt của người **không ra khỏi trình duyệt**. Đêm 21/8 mất trắng một buổi |
| **V2** | **`query_en` rỗng khi import gói đề** | `aic_import_btc_package.py` chỉ ghi `query_vi`; **0/24 dòng có `query_en`** lúc 19g32 | arm1 + arm2 đều `query_source="en"` → **2/3 arm chết** cho tới khi có người gõ tay 24 bản dịch |
| **V3** | **10/25 câu chưa từng có người duyệt** | forensic: `reviewed=False` **10/25**; `SUBMITTED_BUT_UNVERIFIED` **21/25** | Phần A soi 6 câu trong nhóm đó → **4 câu sai**. Sửa retrieval cho câu không ai nhìn thì không ra điểm |
| **V4** | **Câu trùng không được nhận ra lúc thi** | q8 ≡ q14 **giống hệt từng byte** (SHA256 khớp, 406 ký tự) | Operator làm lại **toàn bộ** công việc trên cùng đề bài, ra **hai kết quả khác nhau** |

### 0.3 Ba việc P0 cũ — đã đóng, đừng làm lại

- **Query truncation end-to-end**: chuỗi đi qua production **nguyên vẹn**
  (`MAX_QUERY_CHARS=4000`, Pydantic reject chứ không cắt). Cap 150/200 chỉ ở
  exporter. → `Dot1fix.md` §10.1, §10.3.
- **Asset alignment**: invariant đúng, **873/873** video khớp JPG ↔ map-keyframes
  ↔ corpus row. → `Dot1fix.md` §10.2.
- **Export id kiểu 2026**: đã vá và đã merge — `BTC_QUERY_FILES_DIR`
  ([aic_routes.py:741](../../backend/api/aic_routes.py:741)) + `SAFE_QUERY_ID_RE`
  ([submission.py:172](../../backend/aic/submission.py:172)).
  ⚠️ **Nhưng nó chỉ chạy khi biến môi trường `AIC_BTC_QUERY_FILES` được set** —
  quên set là quay lại lỗi 422 cũ, mất sạch thứ tự người duyệt. Xem T6.4.

### 0.4 Thứ tự ưu tiên (điểm-thu-được / công-bỏ-ra)

```
T0   chặn máu            ~2 giờ    L1        chống mất trắng, không cần đo
T5a  chèn frame          ~4 giờ    V1        ★ KHÔNG phụ thuộc gì, KHÔNG cần đo
T6   vá lỗ vận hành      ~4 giờ    V2·V3·V4  rẻ, chạm mọi câu
T1   sửa retrieval       ~4 giờ    L2 + L3   chạm 17 + 3 câu, chỉ đổi tham số
T2   benchmark           ~6 giờ    (đo)      điều kiện cần cho mọi việc sau
T3   kênh OCR           ~10h GPU + 1 ngày code   L5, 7 câu
T4   TRAKE nối dây       ~3 giờ    L4        1 câu, nhưng đang 0 điểm
T5b  search-in-video     ~1 ngày   (kiến trúc)   cứu nhóm "đúng video sai moment"
```

**T5a lên hạng 2** vì nó là việc duy nhất thoả cả ba điều: không phụ thuộc task
nào, không cần benchmark để chứng minh có ích, và cứu được **mọi** lớp thất bại
còn lại — kể cả lớp không sửa được bằng code (q1: model thấy đủ dữ kiện mà vẫn
suy luận sai, `Dot1fix.md` §11.2).

---

## 1. Nguyên tắc

1. **Không đổi default production trước khi có số.** Mọi thay đổi `DEFAULT_ARMS`,
   `MAPPED_ONLY_DENSITY_PLAN`, corpus mặc định đều phải qua T2 và thắng baseline.
2. **Artifact mới → thư mục mới.** Không ghi đè `data/aic_corpus*` đang dùng.
3. **Checkpoint theo video** cho mọi job dài (bài học dense-1fps + OCR).
4. **Ghi số xấu.** Task nào không cải thiện thì ghi rõ và bỏ, không im lặng.
5. **Hai làn gặp nhau ở FILE, không ở màn hình.** Luật lấy nguyên từ
   `SoiMat_24Cau` §A, đã chứng minh dùng được trong đêm thi.
6. `git fetch` + `merge --ff-only` trước mỗi task. **Không `git stash`.**
7. Không đụng seal `runs/blind_r1/{key,manifest,worksheet,probe_commands}`.

---

## 2. Hai làn — ai làm gì, và vì sao chia như vậy

Chia theo **chỗ mỗi máy làm được mà máy kia không**, không chia theo "ai rảnh".
Luật gốc là §1 của [`18-8-24GB.md`](18-8-24GB.md): *máy 24 GB không ghi đè một
byte nào của `backend/` hay đường nộp bài*. Bản này giữ nguyên luật đó.

| | **LÀN A — máy 32 GB** | **LÀN B — máy 24 GB + RTX 5060** |
|---|---|---|
| **Sở hữu** | `backend/`, `frontend/`, `scripts/validate_*`, `DEFAULT_ARMS`, đường nộp bài | GPU, `runs/**` (thư mục mới), `data/eval/**`, `data/aic_corpus_*_parity` |
| **Được sửa** | code production | **không sửa `backend/`, không sửa đường nộp, không đổi default** |
| **Việc chính** | viết tính năng, nối dây, promote cấu hình thắng | chạy job nặng, đo, sinh nhãn, bàn giao **số + bảng** |
| **Đầu ra** | code + test xanh | `runs/<job>/` + bảng trước/sau + `meta.json` |
| **Không làm** | không chạy job GPU dài (chiếm máy đang code) | không quyết định bật/tắt gì |

### Hai làn giao nhau ở đúng bốn file

| File | Làn ghi | Làn đọc | Nội dung |
|---|---|---|---|
| `data/eval/manifest_r1.jsonl` | A (T0.1) | B (T2) | manifest sinh từ chính bộ đề đang thi |
| `data/eval/benchmark_r1.jsonl` + `silver_r1.jsonl` | B (T2.1, T2.2) | A | 25 dòng + nhãn silver |
| `runs/bench_<ts>/arm{1,2,3}_raw.jsonl` | B (T2.3) | A | raw top-N từng arm — không có thì không biết arm nào miss |
| `runs/bench_<ts>/REPORT.md` | B | **A quyết định** | bảng trước/sau. **Làn B đo, làn A promote.** Không ngoại lệ |

### Ba việc chỉ người làm được

1. **Gửi BTC câu hỏi `n_events`** (T0.3) — đang chặn T0.1, **chưa gửi**, xem §9.4.
2. **Chốt `n_events` q16 là 3 hay 4** sau khi BTC trả lời.
3. **Bấm nộp.** Máy khuyến nghị, người quyết.

---

## 3. T0 — Chặn máu · **LÀN A** · ~2 giờ · làm đầu tiên 22/8

Nhóm duy nhất chống **mất trắng điểm**. Rẻ, không cần đo.

### T0.1 · Sinh manifest từ chính bộ đề đang thi · Làn A

**Vì sao:** `Dot1fix.md` §12.1. Repo chỉ có manifest của đề thử nghiệm. Nó sai
kiểu ở 6/25 câu (q4, q9, q17, q18, q19, q22) và sai `n_events` ở q16.

**Việc:**
- `scripts/aic_make_manifest.py`: đọc thư mục `.txt` của đề → sinh
  `manifest.jsonl` với `{query_id, type, n_events?}`.
  - `type` lấy từ **hậu tố tên file** (`-kis` / `-qa` / `-trake`), không đoán.
  - `n_events` = số nhãn `E<n>` đếm được, **và in ra để người xác nhận**.
- Sinh cho `SOTUYEN1-bo-de-thi/` → `data/eval/manifest_r1.jsonl`.

**Cổng:** đúng 25 dòng; `type` khớp 25/25 với hậu tố tên file; mọi dòng `trake` có
`n_events`; script **raise** nếu thư mục rỗng hoặc có file không đọc được tên.

### T0.2 · Validator fail-closed khi thiếu / lệch manifest · Làn A

**Vì sao:** check `n_events` có sẵn ở `scripts/validate_submission.py:611-619` và
`:1133-1141`, nhưng gate sau `if manifest is not None and qid in manifest`. Không
manifest = im lặng cho qua. Đó là cách q16 lọt lưới.

**Việc — 3 thay đổi nhỏ:**
1. Cờ `--require-manifest` (bật mặc định ở đường pack chính thức): thiếu
   `--query-manifest` → **error**, không phải warning.
2. **Gate khớp bộ đề**: tập `query_id` trong manifest phải bằng đúng tập
   `query_id` của CSV trong pack. Lệch → error, in phần thừa/thiếu.
3. `trake` mà manifest **không có** `n_events` → error, không bỏ qua.

**Cổng:**
- Validator trên pack đợt 1 + `manifest_r1.jsonl` → báo đúng lỗi q16 (nếu
  `n_events`=4), hoặc pass sạch (nếu =3).
- Validator trên pack đợt 1 + `runs/d1/manifest.jsonl` → **fail ở gate khớp bộ đề**.
- Test hồi quy: pack hợp lệ + manifest đúng vẫn pass.

### T0.3 · 🔴 Chốt với BTC: `n_events` của q16 là 3 hay 4 · **NGƯỜI, gửi sáng 22/8**

**Trạng thái: CHƯA GỬI.** Đã kiểm `docs/Reports/btc_questions_2026-08-16.md` —
không một dòng nào nhắc `n_events`. Nó đang chặn T0.1 và plan tự đặt trigger là
"hết 24/8 chưa có". Hôm nay 22/8 → **gửi ngay sáng nay**, đừng để chạm trigger.

**Hỏi gì:** đề thật q16 có **3 nhãn** `E1/E2/E3` cộng một câu context mở đầu
(*"Đoạn video bắt đầu bằng ảnh cận đầu một con lân trắng, mũi đỏ…"*). Hỏi dứt
khoát: *câu mô tả mở đầu có được tính là một event không?* Ghi vào
`docs/Reports/btc_questions_2026-08-22.md`.

**Chặn:** trong lúc chờ, để `n_events: null` **và** validator báo lỗi *"n_events
chưa chốt"* — fail-closed, không đoán.

### T0.4 · Bỏ cap 150/200 trong forensic exporter · **Làn B**

**Vì sao:** `Dot1fix.md` §10.3. Đúng một cột báo cáo bị cắt đã khiến cả một tài
liệu dựng hai giả thuyết và xếp một P0 giả lên đầu lịch.

**Việc:** bỏ cap, hoặc giữ cap nhưng thêm cột `vi_chars_total`, `en_chars_total`,
`vi_tokens`, `truncated_by_tower` (bool, tính bằng `encoder.count_tokens`).

**Cổng:** q1 → `vi_chars_total = 173`, `truncated_by_tower = False`; q23 →
`vi_tokens = 146`, `truncated_by_tower = True`.

---

## 4. T5a — Ô chèn frame thủ công · **LÀN A** · ~4 giờ · **làm 22/8** ★

> Task được kéo từ cuối lịch lên ngày đầu. Lý do ở ngay dưới.

### 4.1 Vì sao — và vì sao nó không thể đợi tới 26/8

Đêm 21/8 đội ngồi soi video, **tìm ra frame đúng bằng mắt**, và không có cách nào
đưa nó vào bài nộp vì nó không nằm trong top-100. Đã xác minh chức năng này không
tồn tại ở **bất kỳ mức nào**:

| Kiểm tra | Kết quả |
|---|---|
| Ô nhập `video_id` / `frame_idx` / timestamp trong UI | **không một dòng nào** trong `frontend/src/aic/` |
| [`pickFrame()`](../../frontend/src/aic/framePick.ts) có đổi được `video_id`? | **Không** — chỉ trỏ lại slot sẵn có sang frame khác **cùng video** |
| Tầm với của filmstrip | [`FrameDrawer.tsx:31`](../../frontend/src/aic/components/FrameDrawer.tsx:31) `FILMSTRIP_RADIUS_S = 2.0` — hardcode **±2 giây** (backend cho tới 15s) |
| `search-in-video` | **chưa tồn tại** |

Hệ quả đúng như đêm qua:

- Video đúng **không** trong top-100 → **không có đường nào**.
- Video đúng **có** trong top-100 nhưng moment lệch > 2s → **cũng không có đường
  nào**. q19 lệch **+51s**, q18 lệch **~190s** — cả hai ngoài tầm với, dù video
  đã nằm sẵn trong list.

### 4.2 Tin tốt: backend đã sẵn sàng, chỉ thiếu ô nhập

[`_frame_provenance_verdict`](../../backend/api/aic_routes.py:744) chỉ hỏi
*"(video_id, frame_id) có phải mapped keyframe trong corpus không?"* — nó **không
bao giờ hỏi frame này có từ search ra không**. Một frame nhập tay đã hợp lệ với
cổng export ngay bây giờ.

Ba mảnh cần thiết đều đã viết xong:

| Mảnh | Ở đâu | Làm gì |
|---|---|---|
| `GET /api/aic/frame/{video_id}/{frame_idx}` | route đã có | **tự snap về mapped keyframe gần nhất** + trả hàng xóm ([service.py:1117-1123](../../backend/aic/service.py:1117)) |
| `video_fps()` | [frames.py:137](../../backend/aic/frames.py:137) | fps của video |
| `decoded_frame_idx()` | [keyframe_map.py:51](../../backend/aic/keyframe_map.py:51) | **timestamp → frame_idx** |

→ Không cần route mới. Đây là việc UI.

### 4.3 Việc

1. **Ô nhập** trên màn hình duyệt: `video_id` + một trong
   {**timestamp** (`mm:ss` hoặc giây), keyframe `n`, `frame_idx`}.
   **Timestamp là ưu tiên số một** — người ngồi soi video biết *"giây 209"*,
   không biết *"frame 6261"*. `video_fps()` + `decoded_frame_idx()` đã đổi sẵn.
2. **Bắt buộc xác nhận bằng mắt**: gọi route `/frame/...` sẵn có → hiện ảnh +
   hàng xóm + mapped keyframe gần nhất **trước khi** chèn. Đây là thứ chặn một cú
   gõ nhầm thành đáp án sai. Không được bỏ bước này cho nhanh.
3. **Chèn thành slot mới** ở rank tự chọn (mặc định 1), đẩy phần còn lại xuống,
   cắt ở 100.
4. **Thêm `ApprovalSource = "manual_injection"`** cạnh 4 nguồn hiện có ở
   [`reviewFrame.ts`](../../frontend/src/aic/reviewFrame.ts) — để ledger phân biệt
   với `decoded_manual`. Đừng dùng lại `decoded_manual`: hai thứ này cần phân
   biệt được lúc hậu kiểm.
5. **Guard mapped-only**: snap về mapped keyframe gần nhất và **hiện rõ khoảng
   cách snap** (bao nhiêu giây / bao nhiêu keyframe). Không có bước này thì cổng
   provenance đá ở phút cuối — đúng kiểu bẫy im lặng đã làm hỏng q16.
6. **Freebie 10 phút:** đổi `FILMSTRIP_RADIUS_S` từ hằng 2.0 thành nút chọn
   **2 / 5 / 15s**. Backend đã cho tới 15s rồi.

### 4.4 Cổng

- Chèn một frame **chứng minh được là không có trong top-100** của một câu, export
  → pack ra `upload_ready: true` với frame đó ở rank 1.
- Chèn bằng **timestamp** (không phải frame_idx) ra đúng frame mà
  `decoded_frame_idx()` tính.
- Chế độ mapped-only: chèn một frame giữa hai keyframe → UI hiện khoảng cách snap,
  và frame **đã snap** là thứ đi vào pack.
- Ledger phân biệt được `manual_injection` với `decoded_manual`.
- Cổng collision vẫn chạy trên slot chèn tay. *(Chưa xác minh — kiểm lúc build.)*

### 4.5 Không phụ thuộc gì

Chèn tay **đi vòng qua retrieval hoàn toàn** → không phụ thuộc T1.3 re-shot,
không phụ thuộc T2 benchmark, không cần đo để chứng minh có ích.

> ⚠️ **Đính chính bản plan sáng:** bản cũ ghi *"T1.3 là điều kiện cần của T5"*.
> Điều đó **đúng với T5b (search-in-video)** — search trong video trên corpus gộp
> 3.2× thô sẽ nghẽn đúng chỗ cũ. Nó **không đúng với T5a**. Đó là lý do T5a tách
> ra được và lên ngày đầu.

### 4.6 Rủi ro phải nói thẳng

Ô chèn tay làm việc đặt **nhầm** frame lên rank 1 trở nên dễ dàng lúc áp lực thời
gian. Ba thứ chống lại: bước xác nhận bằng mắt (2), ghi rõ nguồn (4), và cổng
collision vẫn chạy. Không bỏ bước nào trong ba.

---

## 5. T1 — Sửa retrieval · **Làn A code, Làn B đo** · ~4 giờ

Hai task này đều là **đổi tham số**, không viết thuật toán mới.

### T1.1 · Bật `query_chunking` cho arm1 + arm2 · A viết, B đo

**Vì sao:** L2. 17/25 câu mất trung vị 36% token. q23 mất 57%, q18 mất 45%,
q24 mất 42%, q7 mất 39% (mất đúng danh sách thuộc tính phân biệt), q12 mất 16%
(mất đúng câu về giá dầu mazut — một trong 4 tín hiệu của chính câu đó).

**Làn A:** `backend/aic/service.py:449-476` — thêm `query_chunking="mean"` vào
`arm1` và `arm2` **trong một ArmSpec biến thể**, không sửa `DEFAULT_ARMS` ngay.

**Làn B:** đo 4 cấu hình: `off/off/mean` (baseline), `mean/mean/mean`,
`max/max/mean`, `mean/off/mean`.

**Cổng:** cấu hình mới thắng baseline trên `Video@1/5/20` **và** `Moment@1/5/20`
của bộ 24 câu, không regression >1 câu ở bất kỳ metric nào. Thắng thì **làn A**
mới đổi `DEFAULT_ARMS`.

**Rủi ro:** chunking `mean` trên query 2 cảnh cho vector "lơ lửng giữa hai cảnh".
Nên **phải** đo cả `max`.

### T1.2 · Sửa `warn_long_query` đếm token thay vì đếm từ · Làn A

**Vì sao:** `Dot1fix.md` §6.4. `LONG_QUERY_WORD_WARN = 55` là ngưỡng **số từ**,
budget thật là **63 token**. q5 (52 từ, 64 token) bị cắt mà **không hề cảnh báo**.

**Việc:** trong `long_query_warning` (`service.py:138-157`), thay
`words <= LONG_QUERY_WORD_WARN` bằng `encoder.count_tokens(text) <= budget` khi có
`encoder`; giữ nhánh đếm từ làm fallback khi `encoder is None`.

**Cổng:** chạy trên 25 câu đề thật → cảnh báo bắn đúng **17/17** câu bị cắt, và
không bắn cho 8 câu còn lại.

### T1.3 · Re-shot corpus so400m về parity CLIP · **Làn B**

**Vì sao:** L3. Fix bị cả hai báo cáo đánh giá thấp nhất so với ảnh hưởng thật —
nguyên nhân gốc của **q24, q12, và một phần q18**.

**Không cần viết code, không cần tune.** Ngưỡng đã calibrate sẵn ở
`backend/aic/corpus.py:76-79`:

```python
SHOT_COS_BY_EMBED_SPACE = {
    "openai-clip-vit-b32": 0.80,
    "siglip2-so400m-patch14-384": 0.883,  # -> 80 776 shots; C' 0.2540 -> 0.2860
}
```

```bash
python scripts/aic_reshot_corpus.py --in-dir data/aic_corpus_so400m_reshot --out-dir data/aic_corpus_so400m_parity --cos-threshold 0.883
```

**Cổng:**
- `meta.json` corpus mới có `n_shots` ≈ **80 776** (CLIP: 80 760).
- Ba ca đã đo: q24 `L29_V001` kf220–235 ≥**6 shot** (hiện 2); q12 `L22_V029`
  kf53/54/55 **tách khỏi nhau** (hiện cùng shot 22); q18 `L26_V389` kf131–145
  ≥**10 shot** (hiện 6).
- Rồi mới đo trên benchmark T2.

**Làn B không đổi `DEFAULT_SO400M_CORPUS_DIR`** (`service.py:364`). Đó là việc của
làn A sau khi T2 xác nhận.

---

## 6. T2 — Benchmark + silver labels · **LÀN B** · ~6 giờ

Không có cái này thì T1/T3/T5b không chứng minh được gì.

### T2.1 · Bộ 24 câu + phát hiện trùng

**Vì sao:** `Dot1fix.md` §11.3. q8 và q14 **giống hệt nhau từng byte** (SHA256
khớp, cùng 406 ký tự). Operator đã review **cả hai** — làm lại toàn bộ công việc
trên cùng đề bài, ra hai kết quả khác nhau.

**Việc:** `scripts/aic_make_benchmark.py` → `data/eval/benchmark_r1.jsonl`, mỗi
dòng có `query_id`, `duplicate_group`, `capability` (tag nhiều nhãn), `type`.

**Cổng:** 25 dòng, đúng 1 `duplicate_group` gồm `{q8, q14}`, 24 nhóm riêng biệt.

### T2.2 · Silver labels — 5 nhãn đã có sẵn, không phải bắt đầu từ 0

Nạp thẳng vào `data/eval/silver_r1.jsonl`:

| query | expected_video | preferred frame | window | confidence | nguồn |
|---|---|---|---|---|---|
| q12 | `L22_V029` | **6261** (kf054, t=208.7s) | kf053–055 | **HIGH** | contact sheet + 4/4 tín hiệu đề |
| q18 | `L26_V389` | **6016** (kf136, t=240.6s) | t=229.3–256.0s, kf131–145 | **HIGH** | 8/8 ánh xạ keyframe khớp |
| q19 | `L24_V035` | **14732** (kf139, t=491.1s) | kf136–141 | **HIGH** | 6/6 ánh xạ keyframe khớp |
| q24 | `L29_V001` | kf226 (t=354.0s) | kf226/227/232 | **HIGH** | `q24_shot_collapse.py` |
| q13 | `L29_V021` | — | t=113–297s (nhịp 1–2) | **MEDIUM** | probe 0.4439 vs 0.4147; nhịp 3 chưa ground được |
| q3 | `L21_V023` | 25995 | t=866.9–868.6s | **LOW** | forensic: đáp án 5 nhưng frame nộp đọc ra 3; `NO_EXACT_MAPPED_FRAME` |
| q1, q2 | — | — | — | `NEEDS_MANUAL_LABEL` | forensic đánh `SUSPECTED_WRONG` |

**Luật:** không lấy `human_final` đợt 1 làm oracle — forensic ghi **21/25** câu là
`SUBMITTED_BUT_UNVERIFIED`. Mọi nhãn phải re-check trên **official keyframe JPG**.

**Cổng:** ≥6 nhãn `HIGH`/`MEDIUM`; phần còn lại đánh `NEEDS_MANUAL_LABEL`, không bịa.

### T2.3 · Metric + failure taxonomy

**Việc:** `scripts/aic_bench.py` in ra:
- `Video@{1,5,20,50,100}` và `Moment@{1,5,20,50,100}`
- Temporal error của top-1: trung vị, P90, `%≤1s / ≤2s / ≤5s / ≤10s / >10s`
- Failure class mỗi câu: `VIDEO_MISS_TOP100` · `VIDEO_RANKING_FAILURE` ·
  `MOMENT_MISS_TOP100` · `MOMENT_RANKING_FAILURE` · `NO_EXACT_MAPPED_FRAME` ·
  `OCR_TEXT_FAILURE` · `COUNT_ATTRIBUTE_FAILURE` · `TRAKE_EVENT_FAILURE`
- **Raw top-N từng arm riêng** (`runs/bench_<ts>/arm{1,2,3}_raw.jsonl`) — không có
  thì không biết arm nào miss.

**Cổng:** replay baseline đợt 1 và tái lập **đúng** thứ hạng đã biết — q12 rank 97,
q19 ranks 15/42/50/89/100. Không tái lập được ⇒ benchmark sai, **dừng**.

### T2.4 · Ba ca hồi quy bắt buộc · Làn A viết test

| Test | Nội dung |
|---|---|
| `test_no_silent_truncation` | mọi query trong benchmark có `count_tokens ≤ budget` **hoặc** arm bật chunking |
| `test_manifest_matches_pack` | tập `query_id` manifest == tập file CSV trong pack |
| `test_shot_granularity` | `n_shots / n_rows` của mọi corpus dùng cho arm chính ∈ [0.40, 0.50] |

---

## 7. T3 — Kênh OCR · **Làn B chạy GPU, Làn A nối dây** · ~10h GPU + ~1 ngày code

### 7.1 Xác minh `21-8-24GB_OCR_Rerank_Density.md`

| Khẳng định | Kết quả |
|---|---|
| Cờ density-plan có sẵn ở `scripts/aic_search.py:130` | ✅ đúng dòng, `--density-plan` default `MAPPED_ONLY_DENSITY_PLAN` |
| `MAPPED_ONLY_DENSITY_PLAN` = `(1,1,1,1,1)`; `INTERPOLATING` = `(1,1,1,2,3)` | ✅ `backend/aic/densify.py:44,51` |
| `validate_submission.py --mapped-only` reject id nội suy | ✅ có `mapped_only`, dòng 245/275/289 |
| Máy có 177k ảnh keyframe BTC không? | ✅ **CÓ** — 873 thư mục, khớp map-keyframes 873/873 |
| Khoá index ở cấp keyframe, không cấp video | ✅ schema thực tế: `video_id, n, frame_idx, text, conf, n_boxes` |
| Cổng đếm theo từng video, fail-closed | ✅ `ocr_meta.json`: `total_expected 5308 == total_got 5308`, `total_errors 0` |
| **"7/24 câu bấu vào chữ trên hình"** | ✅ **đúng 7** trên đề thật: q3, q4, q9, q12, q15, q17, q23 |
| **"3/3 câu Q&A"** | ⚠️ **phải là 4/4** — đề thật có 4 câu QA (q3, q9, q15, q17). Con số 3 lấy từ bộ đề thử nghiệm |

**Kết luận: tài liệu OCR đáng tin, và giá trị của nó bị ghi thấp hơn thực tế.**

### 7.2 Trạng thái thật của OCR

```
runs/ocr_checkpoint20/ocr_meta.json
  engine        : paddleocr+vietocr (cascade), cuda:0
  videos_completed : 20 / 873
  keyframes     : 5 308 (expected == got), 0 lỗi
  elapsed       : 1 074 s
```

Tốc độ thật: **4,94 keyframe/giây**. Còn lại 172 013 keyframe → **≈ 9,7 giờ GPU**.

> ⚠️ Tài liệu OCR dự toán "2–5 h GPU". Số đo thật là **~10 giờ** — gấp 2–5 lần.
> **Đường găng của cả kế hoạch.** Làn B phải khởi động **sáng 22/8**, chạy nền qua
> đêm, checkpoint theo video.

### 7.3 T3.1 · Chạy nốt OCR 853 video còn lại · **Làn B, khởi động đầu tiên**

**Cổng:** `videos_completed == 873`; mọi video `expected == got`; `total_errors == 0`.
Lệch một video → dừng và xử, **không cộng tổng rồi đi tiếp**.

**Gối việc:** trong lúc GPU chạy OCR, làn B làm T1.3 (CPU), T0.4, T2.1, T2.2 — đừng
xếp nối tiếp.

### 7.4 T3.2 · Xây kênh truy vấn OCR · **Làn A** — **chưa hề tồn tại**

`grep -il ocr backend/aic/*.py` → **không có file nào**. Việc trích xuất đã làm dở,
nhưng **phía truy vấn là số 0**. Đây mới là phần lớn công sức của T3.

**Việc:**
1. `backend/aic/ocr_index.py` — nạp `ocr_keyframes.jsonl` → BM25 ở **cấp keyframe**,
   khoá `(video_id, n)`. Dùng lại `BM25Index` có sẵn trong `backend/aic/media_info.py`.
2. Nối vào `retrieve_candidates` như **một kênh cộng điểm**, cùng dạng
   `metadata_boost` hiện có — không phải arm thứ tư (tránh đụng `DEFAULT_ARMS`).
3. Query analyzer tối giản: bật kênh OCR khi query khớp
   `tên|chữ|biển|bảng|số|bao nhiêu|hiển thị|ghi|địa danh|giá`. Đúng 7 câu khớp trên
   đề thật → **không cần LLM**, một regex là đủ ở quy mô này.

**Cổng:** trên 7 câu text-bearing, `Video@1` và `Moment@1` phải **tăng**; trên 18
câu còn lại **không được giảm** (kênh phải tắt). Kiểm riêng q12: OCR phải đọc được
`15.560` / `15.562` / `mazut` trên ticker `L22_V029` kf051–054.

> **q12 là ca minh hoạ đẹp nhất của việc phải làm cả ba lớp:** mất câu về giá mazut
> vì truncation (T1.1), bị gộp shot 22 trong so400m (T1.3), và cần OCR để đọc con
> số (T3.2). Sửa một lớp thôi thì không đủ.

### 7.5 T3.3 · OCR theo yêu cầu cho Q&A — **bỏ nếu thiếu giờ**

Quét raw video ±window quanh scene ứng viên (ca q3: cảnh cần `t=866.9–868.6s` chỉ
có **đúng 1** mapped keyframe). Nếu 25/8 mà T0–T2 chưa xanh thì **bỏ**.

> Ghi chú: T5a đã cứu phần lớn ca này rồi — người soi ra frame thì chèn thẳng vào,
> không cần OCR theo yêu cầu. Đây là lý do T3.3 tụt ưu tiên chứ không phải hết giá trị.

---

## 8. T4 — Nối dây TRAKE · **LÀN A** · ~3 giờ · 1 câu đang 0 điểm

**Vì sao:** L4. Đo được: cùng model, cùng corpus, cùng frame, chỉ đổi ngôn ngữ →
hạng frame đúng **161/185 → 1/185** (bền với 3 cách dịch khác nhau). Kênh BM25
metadata tách ứng viên đúng (hạng **12**/873) khỏi bài nộp (hạng ~560–585).

**Việc — cả hai đều là nối dây, machinery đã viết xong và đã test:**
1. `service.py:1024 trake_search` — gọi `event_texts()` (`query_lang.py:90`) để
   route ngôn ngữ theo `arm.query_source`, như `query_texts()` đang làm cho KIS/QA.
2. Truyền `media`, `lexical_text` (**văn bản VI gốc**), `prior_weight`, `fusion`
   xuống `run_trake_query` — bốn tham số đã có sẵn ở `scripts/aic_trake.py:388-391`,
   hiện đang để mặc định tắt.

**Cổng:**
- Frame kẻng đồng `L24_V037` kf140 lên **rank 1/185** qua đường UI (hiện 161).
- `L24_V031` vào top-8 stage-1 (hiện không có; metadata cho nó hạng 12/873).
- Không regression trên `tests/test_aic_trake*.py`.

---

## 9. T6 — Bốn lỗ vận hành · **LÀN A** · ~4 giờ

Nhóm này không sửa retrieval một chút nào. Nó sửa chỗ **công sức đã bỏ ra bị rơi
mất**. Rẻ nhất trên mỗi điểm thu được sau T5a.

### T6.1 · Tự dịch `query_en` lúc import gói đề · ~1 giờ · **V2**

**Vì sao:** `SoiMat` §3 19g32 — **0/24 dòng có `query_en`**.
`aic_import_btc_package.py` chỉ ghi `query_vi`. Nhưng arm1 **và** arm2 đều
`query_source="en"`, và `service.py:854/902` cho thấy không có text tiếng Anh thì
arm báo lỗi *"no English text for this query"*. Nghĩa là **ngay lúc gói đề vào,
2/3 arm đang chết**, tới khi có người gõ tay 24 bản dịch — đúng phút đắt nhất của
đêm thi.

**Máy dịch đã có sẵn và chưa ai nối:** `scripts/aic_translate_queries.py` +
`backend/aic/translate.py`, và `data/eval/queries_btc_vi2en_vinai.jsonl` chứng minh
đường VI→EN đã chạy được.

**Việc:** thêm cờ `--translate` vào `aic_import_btc_package.py` → gọi thẳng
translator, ghi `query_en` cùng lúc với `query_vi`. **Giữ nguyên `query_vi` từng
chữ** (arm3 đọc nó). Người vẫn sửa tay được sau.

**Cổng:** import gói đề 25 câu → **25/25 dòng có `query_en` không rỗng**; `query_vi`
khớp SHA256 với file `.txt` gốc.

### T6.2 · Badge câu trùng trong UI · ~30 phút · **V4**

**Vì sao:** q8 ≡ q14 từng byte. Operator làm lại toàn bộ, ra hai kết quả khác nhau.
Phát hiện trùng là **6 dòng Python** (`Dot1fix.md` §13) và đã có trong T2.1 — nhưng
nó nằm trong benchmark, **không đến được mắt người lúc thi**.

**Việc:** khi nạp bộ đề, hash SHA256 sau normalize khoảng trắng; câu nào trùng thì
hiện badge *"trùng q8 — dùng lại kết quả?"* kèm nút copy thứ tự đã duyệt sang.

**Cổng:** nạp đề đợt 1 → q8 và q14 cùng mang badge; copy sang cho ra hai list giống
hệt nhau.

### T6.3 · Thứ tự duyệt theo rủi ro, không theo số câu · ~1 giờ · **V3**

**Vì sao:** forensic — `reviewed=False` **10/25**. 40% số câu **chưa từng có người
nhìn**. Và Phần A soi 6 câu trong nhóm `SUBMITTED_BUT_UNVERIFIED` → **4 câu sai**.
Đây là lỗ to ngang bất kỳ lỗi retrieval nào: sửa retrieval cho một câu không ai
duyệt thì không chuyển thành điểm.

**Việc:** màn hình tổng sắp câu theo **rủi ro giảm dần**, không theo `q1…q25`:
- câu có cảnh báo truncation (T1.2 đã biết chính xác 17 câu nào)
- câu `trake` (mất cả câu nếu sai `n_events`)
- câu text-bearing (7 câu, kênh OCR mới, chưa ai tin)
- câu chưa duyệt
- câu đã duyệt, độ chắc thấp

Kèm **đồng hồ đếm ngược ngân sách/câu** = thời gian còn lại ÷ số câu chưa duyệt.

**Cổng:** mở bộ đề đợt 1 → thứ tự đầu danh sách chứa q16 (trake), q23/q18/q24 (mất
>40% token), q12 (cả ba lớp lỗi).

### T6.4 · Checklist khởi động fail-closed · ~1 giờ

**Vì sao:** ba bẫy im lặng đã biết, cả ba đều "chạy được cho tới lúc không":
1. `AIC_BTC_QUERY_FILES` **không set** → export ném 422 → **không
   `reviewed_ranked.csv` nào được ghi** (`aic_routes.py:895-896`) → mất sạch thứ tự
   người duyệt. Fix đã merge nhưng **phụ thuộc biến môi trường**.
2. `AIC_OFFICIAL_MANIFEST` trỏ nhầm bộ đề → chính là L1, đã mất q16 một lần.
3. `query_en` rỗng → 2/3 arm chết (T6.1).

**Việc:** `scripts/aic_preflight.py` chạy **trước** khi mở UI, in bảng xanh/đỏ và
**exit khác 0** nếu đỏ:

| Kiểm | Đỏ khi |
|---|---|
| `AIC_BTC_QUERY_FILES` | không set, hoặc thư mục không chứa `query-*.txt` |
| `AIC_OFFICIAL_MANIFEST` | không tồn tại, hoặc số dòng ≠ `AIC_EXPECTED_QUERIES` |
| Bộ đề ↔ manifest | tập `query_id` lệch nhau một phần tử |
| `query_en` | bất kỳ dòng nào rỗng |
| Keyframe root | `data/keyframes` thiếu video nào có trong corpus |
| Corpus | `n_shots / n_rows` ngoài [0.40, 0.50] |
| Export thử | 1 câu × 1 dòng giả đi hết đường pack → `upload_ready` |

**Cổng:** cố tình bỏ `AIC_BTC_QUERY_FILES` → preflight đỏ và exit 1, **trước** khi
ai kịp duyệt câu nào.

---

## 10. T5b — Within-video localization · **LÀN A** · ~1 ngày · sau cùng

**Vì sao:** q12 đúng video ở rank 4 nhưng đúng frame ở rank 97; q19 đúng video 5
lần, frame gần nhất lệch **+51s**; q18 rank 1 là title card cách đáp án ~190s.

**Cảnh báo phải đọc trước khi bắt đầu:** ở ít nhất ba câu, đây **không** phải vấn
đề ranking mà là vấn đề **cấu trúc**. Luật một-frame-mỗi-shot (`slots.py:67-75`)
cộng corpus gộp shot quá thô khiến frame đúng *không được phép* vào danh sách, bất
kể điểm. **Reranker mạnh hơn không sửa được điều đó.**

→ **T1.3 (re-shot) là điều kiện cần của T5b.** (Không phải của T5a — xem §4.5.)

**Việc:**
1. `POST /api/aic/search-in-video` — nhận `{video_id, query}`, trả **toàn bộ**
   official keyframe của video đó đã rerank. Không phụ thuộc global top-100.
2. UI: nút `Open/Search this video` trên mỗi kết quả → timeline official keyframe.
3. Cap slot per video ở đường global (q13 để `L29_V021` chiếm 14 slot).

**Cổng:** với 5 câu silver `HIGH`, mở đúng video rồi search trong video phải đưa
frame đúng lên **rank 1 trong video**.

---

## 11. Lịch 6 ngày, hai làn song song

**Đường găng: OCR (~10h GPU).** Phải khởi động sáng 22/8. Mọi thứ khác xếp quanh nó.

| Ngày | **LÀN A — 32 GB (code)** | **LÀN B — 24 GB (GPU + đo)** | Người |
|---|---|---|---|
| **22/8** | T0.1 manifest gen · T0.2 validator fail-closed · **T5a chèn frame ★** · T1.2 token warn | **🔴 khởi động OCR trước tiên** · rồi gối: T1.3 re-shot parity (CPU) · T0.4 exporter cap · T2.1 benchmark · T2.2 silver labels | **Gửi BTC câu hỏi `n_events` (T0.3)** |
| **23/8** | T1.1 ArmSpec biến thể (để B đo) · T4 TRAKE nối dây · T6.1 tự dịch `query_en` | OCR về đích **873/873** + verify · T2.3 metric harness · **replay baseline** · đo 4 cấu hình chunking | — |
| **24/8** | **Promote cấu hình thắng** vào `DEFAULT_ARMS` + corpus · T3.2 kênh truy vấn OCR | Đo corpus parity trên benchmark · bàn giao `REPORT.md` · đo lại sau promote | Chốt `n_events` nếu BTC đã trả lời |
| **25/8** | T5b search-in-video · T6.2 badge trùng · T6.3 thứ tự theo rủi ro · T6.4 preflight | Đo kênh OCR: 7 câu text-bearing tăng, 18 câu còn lại không giảm | — |
| **26/8** | **Hợp làn.** Regression đầy đủ · dedupe xuyên video · cap slot/video · E2E/restart/recovery | Đo tổng: bảng trước/sau đủ 24 câu, mọi thay đổi | — |
| **27/8** | **Diễn tập nộp bài bấm giờ, đủ 25 câu** — không code trừ blocking fix | Ngồi làn người duyệt thứ hai (`SoiMat` §A) | **Cả đội diễn tập** |
| **28/8** | **Code freeze.** Chỉ blocking fix đã regression đầy đủ | preflight xanh · pack dryrun sạch | **Thi** |

### Vì sao nén được xuống 4 ngày việc

Bản sáng xếp T5 vào 26–27/8 và code chạy tới sát ngày freeze. Ba thay đổi mở ra 2
ngày:

1. **T5a tách khỏi T5b** — nó không phụ thuộc T1.3, nên chạy được ngày đầu song song
   với OCR thay vì đợi cuối lịch.
2. **Hai làn không tranh tài nguyên** — làn B chiếm GPU 10 tiếng mà làn A không cần
   GPU một phút nào. Nối tiếp thì mất trọn một ngày; song song thì mất 0.
3. **Làn B đo trong lúc làn A viết** — T1.1 và T2 vốn là chuỗi tuần tự (viết → đo →
   promote); tách làn biến nó thành gối đầu.

**Kết quả: 26/8 và 27/8 dành cho regression + diễn tập**, không phải cho code. Đây
là thứ đợt 1 không có, và là lý do 10/25 câu không ai duyệt.

---

## 12. Cổng nghiệm thu tổng

Trước khi coi là xong, phải đúng **tất cả**:

1. Validator **fail** khi thiếu manifest, và **fail** khi manifest lệch bộ đề.
2. Cảnh báo truncation bắn đúng 17/17 câu bị cắt, 0 báo nhầm.
3. Corpus dùng cho arm chính có `n_shots / n_rows ∈ [0.40, 0.50]`.
4. Benchmark replay được baseline đợt 1 đúng thứ hạng đã biết.
5. Mọi thay đổi default đều có bảng trước/sau trên 24 câu, không regression >1 câu.
6. TRAKE: `L24_V037` kf140 rank 1/185 qua đường UI.
7. OCR: 873/873 video, `expected == got`, 0 lỗi.
8. **T5a: chèn được một frame ngoài top-100 và nó ra tới pack `upload_ready`.**
9. **`aic_preflight.py` xanh toàn bộ; cố tình bỏ một biến môi trường → đỏ + exit 1.**
10. **Import gói đề → 25/25 dòng có `query_en`.**
11. Pack dryrun sạch với manifest sinh từ chính bộ đề.

---

## 13. Không làm (trong 6 ngày này)

- **Thay retrieval model / thêm arm thứ tư.** Chưa có bằng chứng model là nút thắt;
  ba lỗi lớn nhất đều là tham số và dây nối.

- **Tune RRF.** Ba lý do độc lập, lý do thứ ba là lý do quyết định:
  1. Input của 17/25 câu đang thiếu 36% token — tune fusion trên input hỏng là tune nhiễu.
  2. `k` **đã nằm trên plateau đo được**: [fusion.py:34-37](../../backend/aic/fusion.py:34)
     ghi `k ∈ {1,2,3}`, đỉnh ở 3. Một cái núm, đã ở đỉnh của một mặt phẳng.
  3. **RRF không đẩy lên được thứ chưa từng tồn tại.** RRF merge trên
     `(video_id, frame_id)` rồi `pick_diverse` áp luật một-frame-mỗi-shot
     (`slots.py:67-75`). Với corpus gộp 51 642 shot, cửa sổ đáp án q24 dài 31s cho
     đúng **1 frame** được phép vào list, bất kể điểm số. `Dot1fix.md` §11.4 nói
     thẳng: *frame đúng chưa từng lọt vào tập ứng viên để mà rerank*.
  4. Và không đủ dữ liệu: GT thật cho đề round 1 là `gt_btc_real_kis.jsonl` **12
     dòng**, `blind_r1/blind_gt.jsonl` **6 dòng**. Tune một tham số fusion trên
     n=6–12 khi bug shot-collapse còn sống = overfit vào nhiễu.

  Mở lại **sau** T1.1 + T1.3 + T2, và chỉ khi benchmark cho thấy fusion là nút thắt.

- **VLM rerank top-20** (`21-8-24GB…` việc B). **Trần của một reranker là recall
  của tập nó rerank.** Rerank top-20 chỉ ăn tiền khi đáp án đã nằm trong top-20;
  thực tế đợt 1 đáp án ở rank **97, 91, 87, 80, 47, 45, 36** — không câu nào trong
  top-20 — và đêm 21/8 còn gặp ca không có trong 100. Thêm nữa **đội đã có reranker
  người**: operator soi 100 ô ảnh là bộ verify tốt hơn một VLM trả `yes/no/unsure`.
  n=6 cũng không tuyên bố thắng được, đúng như chính tài liệu đó tự ghi.
  Xếp sau T5b nếu còn giờ.

  *(Nói cho công bằng: rerank không đáng giá zero — mỗi bậc leo hạng ~0,4 điểm. Nhưng
  đó là lợi ích bị chặn trên trên những câu **đã** ăn điểm, đổi lấy nửa ngày; còn
  T5a là lợi ích **cả câu** trên những câu đang 0 điểm, cùng khoảng công sức.)*

- **`INTERPOLATING_DENSITY_PLAN`** (việc C). `--mapped-only` sẽ reject id nội suy,
  và Q-05 chưa được BTC xác nhận. Đo thì được, **bật thì không**.

- **Tối ưu latency.** Round 1 cho thấy runtime không phải nút thắt
  (`Accuracy > Reviewability > Latency`).

---

## 14. Rủi ro

| Rủi ro | Dấu hiệu sớm | Xử |
|---|---|---|
| **OCR chậm hơn 10 giờ** (đường găng) | 23/8 sáng chưa quá 400 video | Cắt phạm vi: chỉ OCR batch chứa 7 câu text-bearing (L21, L22, L26, L30) |
| BTC không trả lời `n_events` kịp | Hết 24/8 chưa có | Nộp **cả hai** biến thể nếu luật cho phép; nếu không, theo số nhãn `E` trong đề và ghi rõ giả định |
| `chunking=mean` làm tệ query 2 cảnh | q20/q21/q24 giảm trong T2 | Dùng `max` cho arm2, giữ `mean` cho arm3 — đã có sẵn cả hai chế độ |
| Re-shot làm regression chỗ khác | `Video@k` giảm trên câu không dính gộp shot | Corpus parity là **thư mục mới**; rollback = đổi lại một hằng số |
| **T5a bị dùng ẩu lúc áp lực** | slot `manual_injection` không có bước xác nhận ảnh | Ba chốt ở §4.6, không bỏ chốt nào cho nhanh |
| **Hai làn dẫm chân trong git** | Conflict lúc merge | Làn B **không chạm `backend/`**; `git fetch` + `merge --ff-only` trước mỗi task; artifact mới → thư mục mới |
| Làn B đo trên code làn A chưa merge | Số đo không tái lập được | Làn B ghi commit SHA vào `runs/<job>/meta.json`; số đo không có SHA là số vứt |
