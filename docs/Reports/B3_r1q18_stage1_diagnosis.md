# B3 — vì sao stage 1 đánh mất `r1q18`, và sửa ở đâu

**Ngày:** 2026-08-13 · **Nhánh:** `Cuong/aic-prelim-r1` · **Trạng thái:** chẩn đoán
xong, bản vá đã có nhưng **chưa đo được hiệu quả** (xem §6).

Câu hỏi: `r1q18` → `L26_V012`, engine xếp video đúng ở hạng **150/873** trong
prefilter và **129** sau DP. TRAKE sai video = 0 điểm tuyệt đối, nên đây là lỗi
nặng nhất còn mở.

---

## 1. Giả thuyết bị loại ngay

**"Do dịch sai 'củ năng' → 'radish'."** Bản dịch máy **đúng là sai** (củ năng là
*water chestnut*, không phải củ cải; "mở lửa" → "opens the fire"). Nhưng số đo cũ
trong `Plan32GB_5Tasks_Final_Report.md` §… đã loại giả thuyết này:

| kênh | hạng prefilter | hạng sau DP |
|---|---|---|
| `events_en` (bản dịch sai) | 150/873 | 129 |
| `events_vi` (tiếng Việt gốc) | **178/873** | 146 |

Tiếng Việt gốc **tệ hơn**. Sửa bản dịch không cứu được câu này.

**"Do prefilter cắt top-50, nới ra là được."** Cũng loại: `--stage1-videos 873`
(tức không cắt gì cả) chỉ đưa được 150 → 129. Không có giá trị `--stage1-videos`
nào cứu được, vì bản thân thứ hạng đã sai.

---

## 2. Nguyên nhân: stage 1 của TRAKE là **thuần thị giác**

`run_trake_query` chỉ làm đúng một phép:

```python
scores_all = corpus.features @ event_vecs.T      # scripts/aic_trake.py
```

Không có kênh nào khác. Trong khi đó BTC ship `media-info` đủ **873/873 video**,
và repo **đã có** `retrieval.metadata_boost` (BM25, IDF, chuẩn hoá độ dài —
`backend/aic/lexical.py`). **KIS gọi nó. TRAKE không.**

Đây không phải chi tiết nhỏ: đúng cái kênh đó là thứ con người dùng để xác định
`L26_V012` ngay từ đầu — title **"CỦ NĂNG OM NẤM CHAY"**, cụm "củ năng" khớp
**1/873** title. Thông tin định danh video một cách duy nhất đang nằm sẵn trên
đĩa và stage 1 không đọc.

### Số đo (chạy được ở máy 4GB, không cần encoder)

`runs/stage1_diag_b3.py`:

```
=== r1q18 -> L26_V012 ===   title: CỦ NĂNG OM NẤM CHAY  MÓN NGON MỖI NGÀY  VIVU TV
    [query_vi]    rank 15/873
    [context_vi]  rank  4/873
    [events_vi]   rank 22/873
    [events_en]   rank 328/873   <-- sai ngôn ngữ
```

**4/873 so với 150/873.** Kênh metadata một mình, không có thị giác, xếp đúng
video vào top 4.

---

## 3. Cái bẫy: nối metadata bằng `events_en` sẽ làm **tệ hơn**

`media-info` của BTC là **tiếng Việt**. Chấm bản dịch tiếng Anh vào đó không chỉ
vô ích mà phản tác dụng — token duy nhất sống sót sau dịch là loại `the`,
`moment`, và chúng khớp với boilerplate bản tin L21:

| câu | `events_en` | `events_vi` |
|---|---|---|
| `r1q18` → `L26_V012` | **328**/873 | 22/873 |
| `r1q04` → `L26_V194` | **794**/873 | 29/873 |

794/873 tệ hơn ngẫu nhiên. Vì vậy bản vá nhận `lexical_text` **tách rời** khỏi
`events`, và lấy tiếng Việt theo đúng quy tắc KIS đang dùng
(`query_lang.query_texts(...).lexical_text`).

---

## 4. Phát hiện phụ: `context_vi` / `context_en` bị vứt đi

Câu TRAKE của BTC có một câu mô tả **cấp video** — `r1q18`: *"Trong đoạn video
nấu ăn một món ăn về nấm"* — được `aic_import_btc_real.py` tách ra và
`aic_translate_btc_real.py` dịch. Sau đó:

```
$ grep -rn "context_vi\|context_en" --include=*.py backend/ scripts/ tests/
scripts/aic_import_btc_real.py:179     row["context_vi"] = context
scripts/aic_translate_btc_real.py:50   ...
scripts/aic_translate_btc_real.py:122  ...
```

Chỉ có nơi **ghi**, không có nơi **đọc**. `query_lang.event_texts()` chỉ lấy
`events_*`. Câu mô tả cấp video — đúng thứ mà stage 1 (chọn video) cần — chưa
bao giờ tới được retrieval. Và trên `r1q18` nó là trường **mạnh nhất** (4/873).

---

## 5. Đã sửa gì

`scripts/aic_trake.py`:

- `metadata_prior()` — BM25 media-info theo từng video, dùng lại
  `retrieval.metadata_boost` của KIS.
- `rank_candidate_videos(..., prior, prior_weight)` — cộng
  `n_events * prior_weight * prior[video]` vào **cả** prefilter **và** DP.
  Chỉ boost prefilter thì vô nghĩa (video nổi lên rồi DP lại dìm xuống); nhân
  `n_events` để `prior_weight` cùng thang đo mỗi-event với `METADATA_BOOST_WEIGHT`
  của KIS; prior là hằng số theo video nên nó đổi thứ tự **video**, không đổi
  đường đi frame mà DP chọn.
- CLI `--stage1-metadata-weight` (**mặc định 0.0 = tắt**) và `--media-info-dir`.
  `--lexical-text` cho đường ad-hoc, kèm `parser.error` nếu bật weight mà không
  có text tiếng Việt — nếu không nó sẽ im lặng thành no-op.

`tests/test_aic_trake_pipeline.py` — 6 test mới, gồm test khẳng định
`prior_weight=0.0` cho kết quả **y hệt** đường cũ.

`runs/stage1_diag_b3.py` — diag mới. (`runs/stage1_diag.py` cũ hardcode
`C:/Users/Admin/Code/AI Challenge` nên không chạy được ở máy nào khác; bản mới
suy ra repo root từ chính file.)

---

## 6. Cái **chưa** chứng minh được — đọc kỹ phần này

**Chưa biết bản vá có cứu được `r1q18` hay không.** Để biết hạng *sau khi hợp
nhất*, phải có vector thị giác của cả 873 video. Máy này không chạy được:

- Weight SigLIP2 **không có trên đĩa** — `data/models--google--siglip2-so400m-*/blobs/`
  chỉ có config + tokenizer, blob lớn nhất 34 MB, không có checkpoint.
- RAM trống 240 MB / 3,9 GB (đây là bức tường RAM đã biết của máy nhà).

Ba điều cần cảnh giác:

1. **Prior cộng thêm có thể quá yếu.** Ở thang KIS (0.05), boost tổng cộng cỡ
   `4 × 0.05 × 0.15 ≈ 0.03`. Khoảng cách điểm prefilter giữa hạng 1 và hạng 150
   nhiều khả năng lớn hơn thế. Nếu vậy phải chuyển sang **rank fusion (RRF)**,
   vốn không phụ thuộc thang điểm. `stage1_diag_b3.py --with-vision` quét
   weight và in thẳng "không weight nào đủ" nếu đúng vậy.
2. **n = 2.** Chỉ có hai câu TRAKE biết video đúng, và metadata **không** thắng
   đều: `r1q04` thị giác hạng 3, metadata hạng 29 — ở câu đó metadata là tín
   hiệu *tệ hơn*. Nên đây bắt buộc là **hợp nhất**, không phải thay thế. Không
   có TRAKE GT (B1/B2) thì không weight nào được coi là đã kiểm chứng.
3. **Giả thuyết chưa đo:** prefilter là `Σ_j max_i` — không chuẩn hoá theo
   event. Mỗi event có thang cosine tuyệt đối khác nhau, nên tổng bị chi phối
   bởi event nào có thang cao nhất, bất kể event đó phân biệt được hay không.
   Với `r1q18`, ba trong bốn event ("cắt nấm", "cắt đậu hủ", "chảo lên bếp
   bật lửa") là động tác chung của cả **498 video nấu ăn L26**; chỉ "cắt củ
   năng" phân biệt được. Cũng chưa chuẩn hoá theo độ dài video: video dài có
   nhiều keyframe hơn → `max` kỳ vọng cao hơn (`L26_V012` có 151 keyframe,
   hạng 617/873 về độ dài). Cả hai đều **chưa lượng hoá được** ở máy này.

### Lệnh cần chạy ở máy 32GB

```bash
py runs/stage1_diag_b3.py --with-vision
```

In ra hạng stage-1 hợp nhất của `L26_V012` và `L26_V194` ở từng weight
`0 / 0.05 / 0.1 / 0.25 / 0.5 / 1.0 / 2.0`, và weight nhỏ nhất đưa được video
đúng vào số video thực sự được phục vụ. Nếu không weight nào đủ → chuyển hướng
sang RRF, đừng tăng weight bừa.

---

## 7. Trạng thái kiểm thử

- `tests/test_aic_trake*.py` — 50 pass.
- Toàn bộ `tests/` — 819 pass, 2 fail **có sẵn từ trước**
  (`test_aic_env_check.py`, do ổ đĩa còn 0,2 GB ở đường model cache; đã xác nhận
  fail y hệt trên cây sạch `git stash`).
- `ruff check` + `ruff format --check` sạch trên cả ba file đã đụng.
