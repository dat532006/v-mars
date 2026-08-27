# Nghiệm thu tuyến CLI Round 1

**Gói:** `THUNGHIEM-bo-de-thi` — 24 câu (18 KIS / 3 Q&A / 3 TRAKE)
**Ngày chạy:** 20–21/8/2026 · **Nhánh:** `Cuong/aic-prelim-r1` @ `d103285`
**Điểm public:** bản #1 = **6,6** → bản #2 = **7,4** (top 1 bảng: 12,2)

---

## 0. Kết luận trước, dẫn chứng sau

Tuyến CLI chạy được **trọn vẹn từ đề bài đến file nộp**, qua đủ 5 cổng, không
cổng nào phải bật cờ nới. Đó là phần **ĐẠT**.

Nhưng câu hỏi quan trọng nhất — *0,8 điểm tăng thêm có phải năng lực hệ thống
không* — câu trả lời là **không**.

Giữa bản #1 và bản #2, **model, index, corpus, trọng số fusion, mã nguồn
retrieval đều không đổi một byte**. Thứ duy nhất thay đổi là **thứ tự và nội
dung của 3 dòng trong file CSV**, do một con người mở keyframe ra xem rồi sửa
tay. Nếu chạy lại `run_machine.sh` từ đầu, hệ thống vẫn cho ra đúng bản #1.

Điểm tăng đo **giá trị của vòng soi bằng mắt**, không đo năng lực truy vấn.

---

## 1. Cấu hình đã chạy

| Thành phần | Giá trị |
|---|---|
| Corpus | `data/aic_corpus_so400m_reshot` |
| Encoder | `auto` → SigLIP2 `so400m-patch14-384` (xử lý được tiếng Việt) |
| Arm 1 | `data/aic_corpus` + `--encoder clip --use-objects`, truy vấn **EN** |
| Arm 2 | corpus so400m + `--encoder auto`, truy vấn **EN** |
| Arm 3 | corpus so400m + `--encoder auto --query-chunking mean`, truy vấn **VI** |
| Fusion | `aic_fuse.py --k 3 --top 100` |
| Centering | `aic_center_in_shot.py --max-shift 2.0` (chế độ overwrite) |
| Ngưỡng chấm | `RANK_THRESHOLDS = (1, 5, 20, 50, 100)` |

Điểm mỗi câu = trung bình `R@1, R@5, R@20, R@50, R@100`. Nên một câu chỉ rơi vào
6 mức: **rank 1 → 1,0 · rank 2–5 → 0,8 · rank 6–20 → 0,6 · rank 21–50 → 0,4 ·
rank 51–100 → 0,2 · ngoài top-100 → 0**.

Hệ quả cần nhớ: **đẩy một đáp án đúng từ rank 6 lên rank 1 đáng giá 0,4 điểm** —
bằng gần nửa một câu tìm đúng hoàn toàn.

---

## 2. Chuỗi cổng — exit code thật

Bản #2, chạy lại từ `reviewed_FINAL.csv`:

```
apply_answers    exit 0   3/24 query owe an answer, --require-complete pass
freeze           exit 0   6 artifact, ranked sha 0393e339df02...
pack             exit 0   upload_ready=True   provenance_valid=True
                          manifest_is_official=True   debug_pack=False
                          24 file / 2400 dòng, không có DO_NOT_UPLOAD.txt
validator (zip)  exit 0   valid=True, 24 file, 2400 dòng, missing_queries []
validator (csv)  exit 0   valid=true, 0 error, 0 warning
                          (--mapped-only --strict-slots --fail-on-duplicate-slots)
freeze --verify  exit 0   6/6 artifact không đổi
```

| Bản | zip sha256 | Điểm |
|---|---|---|
| #1 | `1d47b467a944fb8ca40047d028a2c333a1cd4f2cf2dd5a530d53a5182a1d53aa` | 6,6 |
| #2 | `80880ecb5d66ff7c15fc752fa517515769c5f69747cf4c3027f6c468911d50b6` | 7,4 |

**Thước đo chính thức** trỏ vào chính gói đang trả lời:
`AIC_OFFICIAL_MANIFEST=runs/thunghiem_e2e_20_8/manifest.jsonl`,
`AIC_EXPECTED_QUERIES=24`, `AIC_OFFICIAL_MANIFEST_SHA256=b1b5f439f4c6…`.
Vòng thi thật **phải trỏ lại sang manifest của vòng đó**, không thì
`manifest_is_official` bật cho nhầm gói — đúng cái bẫy mà cờ này sinh ra để chặn.

---

## 3. Bug phát hiện và đã sửa

### F10 — một đáp án TRAKE bị đếm thành N đáp án · **đã sửa**

**Triệu chứng:** `aic_freeze` từ chối đóng băng với **1156 slot trùng / 81
nhóm**. Trong đó **1137 (98,4%) là TRAKE**, và nó xảy ra ngay trên `fused.csv`
— tức **trước** mọi bước centering, nên **không vòng review nào gỡ được**.

**Nguyên nhân:** ba nơi (`aic_collision_report.py`, `aic_freeze.py`,
`validate_submission.py`) coi identity của một dòng là **từng frame một**. Với
TRAKE, một dòng là cả tuple `1612,5456,14012,14632`; hai đáp án khác nhau chỉ
lệch moment cuối bị đếm thành trùng nhau ở 3 moment đầu.

**Vì sao lọt:** bộ diễn tập 81 câu là `{kis: 71, qa: 10}` — **không có câu TRAKE
nào**. Gói BTC thật là lần đầu tiên có TRAKE.

**Sửa:** identity = `(video_id, cả tuple frame theo thứ tự)`. KIS/Q&A là 1-tuple
nên **không đổi một byte**. Hai nơi khác trong repo vốn đã đúng luật này —
`/export` trong `aic_routes.py` và `holdsOneIdentity` trong `collision.ts` — nên
đây là sửa cho ba file *về đúng* hợp đồng chung, không phải đổi hợp đồng.

```
trước:  1156 trùng / 81 nhóm   (1137 là TRAKE giả)   freeze exit 2
sau:      19 trùng / 18 nhóm   (đúng bằng lọc tay)   freeze fused.csv exit 0
hồi quy trên artifact 81 câu: 44 / 43 / {2:42, 3:1} / 28 — trùng khít trước sau
gate: 1042 passed (+8 test mới), ruff check + format sạch
```

Commit `d103285`, 6 file, +293 −57.

### F3 — centering tự tạo va chạm · **đã có cổng chặn, xử lý bằng quyết định người**

Không phải bug mới, nhưng lượt này đo được đầy đủ. Retrieval và fusion **sạch
tuyệt đối**:

```
arm1.csv  0 trùng    arm2.csv  0 trùng    arm3.csv  0 trùng    fused.csv  0 trùng
fused_centered.csv                                            19 trùng / 18 nhóm
```

`aic_center_in_shot.py` kéo 163 dòng về giữa shot, **mỗi lần một dòng**, trong
khi tính duy nhất của `(video_id, frame_id)` là thuộc tính của **cả câu**. Hai
rank cùng câu, cùng shot thì đổ về cùng frame giữa.

Báo cáo của chính nó tự khai `duplicate_slots_created: 19`.

**Cái giá so với cái được:** trong 163 dòng bị kéo, chỉ **1 dòng ở rank 1**, 13
dòng trong top-10, 150 dòng còn lại ở rank 11–100 nơi điểm đã chiết khấu nặng.
Nó tạo ra 19 va chạm — 8 nhóm bắt đầu trong top-10 — để đổi lấy gần như không gì.

### Ba phát hiện quy trình (không phải lỗi mã)

1. **`qa_answers.csv` của lượt diễn tập là placeholder**, không phải đáp án —
   luân phiên `Hà Nội` và một số lẻ, gán cho cả câu "hai câu thơ đó là gì".
   `zip_vs_approvals.py` báo `10 checked, 0 mismatch` vì nó kiểm **đáp án có gắn
   đúng frame không**, chưa bao giờ kiểm **đáp án có đúng không**.
2. **`query_number()` không đọc được id gói 2026** — id có tiền tố phase
   (`query-p1-5-kis`) và nhảy số. Đi đường `--query-files` để lấy tên file thẳng
   từ gói BTC.
3. **`rscore_qa` đòi frame nằm trong khoảng ground-truth** — sai khoảng là 0
   tuyệt đối, dù chữ đúng. Xem mục 4.

---

## 4. 6,6 → 7,4 tăng do đâu

Ba thay đổi giữa hai bản, tất cả đều là **sửa thứ tự/nội dung CSV bằng tay**:

| Câu | Trước | Sau | Δ lý thuyết |
|---|---|---|---|
| `p1-23` | trượt hẳn, không frame nào có cá mập | tìm ra `L22_V022` (Wellfleet, Cape Cod) — banner "CHỦ CỬA HÀNG CAPE SHARK", n=156 có poster JAWS + mô hình cá mập. Rank 1 = `18396` | 0 → 1,0 |
| `p1-17` | rank 1 sai video; frame đúng ở **rank 6** | `L30_V092:2491` lên rank 1 | 0,6 → 1,0 |
| `p1-5` | đúng video, rank 1 là cảnh *đứng nói chuyện*; đề đòi *đang cho dê ăn* | `675` lên rank 1 | 0,8 → 1,0 |

**Lý thuyết +1,6. Thực tế +0,8.** Khoảng một nửa hiện ra.

Không suy ra được chính xác vì không biết 50% câu nào nằm trong bảng public.
Hai cách phân rã khớp con số:

- **(a)** `p1-23` +1,0 · `p1-5` **−0,2** · `p1-17` không nằm trong nửa public.
- **(b)** `p1-23` chỉ được +0,8 (ground truth phủ frame `18290` ở rank 2 chứ
  không phủ `18396` ở rank 1) · hai câu kia không nằm trong nửa public.

### Một lập luận của tôi đã sai, cần ghi lại

Lúc đổi `p1-5` tôi nói đó là "cược không mất gì". **Sai.** Đẩy một frame lên
rank 1 thì đẩy frame đang giữ rank 1 xuống rank 2. Nếu frame cũ mới là đáp án
đúng, câu đó **tụt từ 1,0 xuống 0,8**. Cách (a) ở trên chính là kịch bản đó.

Đúng hơn: đổi thứ tự trong top-5 là cược **−0,2 / 0 / +0,2**, không phải cược
một chiều. Chỉ khi kéo một frame từ **ngoài top-5** lên (như `p1-17` từ rank 6)
thì mới không có mặt trái, vì frame bị đẩy xuống vẫn còn trong top-5.

**Quy tắc rút ra:** chỉ đổi rank 1 khi đã **đọc được bằng chứng trên full-res**
rằng frame đang giữ rank 1 sai, chứ không đổi vì "frame kia trông hợp hơn".

### Suýt phá một câu đang đúng

`p1-9` tôi chấm là hỏng vì tưởng cô gái mặc áo tím trong khi đề ghi áo hồng. Mở
full-res thì frame rank-1 (`L27_V013:5050`) có **đủ** bà cụ, cô gái áo hồng
quàng khăn rằn, người đội nón lá phía sau *và* chiếc ghe xanh — sai là do đọc
thumbnail. Đã không đụng vào.

**Không kết luận trên thumbnail.**

---

## 5. Chạy thủ công thì làm thế nào

Toàn tuyến, từ gói đề tới file nộp. Các bước 4 và 6 là **việc của người**, không
có lệnh nào thay được.

```bash
# 1. Nhập gói đề, tách theo ngôn ngữ (EN cho arm 1-2, VI cho arm 3)
py runs/thunghiem_e2e_20_8/make_query_files.py

# 2. Ba arm + fusion
bash runs/thunghiem_e2e_20_8/run_machine.sh        # -> fused.csv

# 3. Centering (cân nhắc bỏ, xem mục 8-D)
py scripts/aic_center_in_shot.py fused.csv --manifest manifest.jsonl \
   --out fused_centered.csv --report center_report_overwrite.json
```

**Bước 4 — người soi, đây là bước ăn điểm.** Dựng contact sheet **top-5 kèm đề
bài** cho từng câu, đọc từng câu một:

- Rank 1 có **đúng video** không? Sai → truy vấn lại (xem mục 8-A).
- Rank 1 có **đúng khoảnh khắc** không? Đề tả *hành động* (đang cho ăn, đang
  trao quà) thì frame phải bắt được hành động đó, không phải chỉ đúng bối cảnh.
- Nghi ngờ thì **mở full-res**, không quyết trên thumbnail.
- Với Q&A: frame phải **đọc được chữ**, và phải **cùng shot** với chỗ đọc được.

```bash
# 5. Liệt kê va chạm rồi dựng phiếu quyết định
py scripts/aic_collision_report.py fused_centered.csv \
   --corpus-dir data/aic_corpus_so400m_reshot --csv collision_sheet.csv
py scripts/aic_apply_collision_decisions.py --ranked fused_centered.csv \
   --sheet collision_sheet.csv --template decisions.csv
```

**Bước 6 — quyết từng nhóm va chạm.** Luật đã dùng, thống nhất cả 18 nhóm:
*rank cao nhất trong nhóm giữ frame giữa shot; các rank còn lại nhận lại một
identity nhóm vốn đã phủ.* Frame giữa shot là thứ duy nhất centering mua được,
nên nó phải nằm ở slot đắt nhất — không phải bị trả về chỉ vì nó là dòng bị kéo.

```bash
# 7. Áp quyết định — 5 cổng của tool sẽ từ chối nếu thiếu/sai
py scripts/aic_apply_collision_decisions.py --ranked fused_centered.csv \
   --sheet collision_sheet.csv --decisions decisions.csv \
   --out reviewed_FINAL.csv --ledger collision_ledger.json \
   --corpus-dir data/aic_corpus_so400m_reshot

# 8. Gộp đáp án Q&A (người điền qa_answers.csv sau khi ĐỌC ĐƯỢC chữ trên frame)
py scripts/aic_apply_answers.py reviewed_FINAL.csv qa_answers.csv \
   -o reviewed_FINAL_answered.csv --query-manifest manifest.jsonl --require-complete

# 9. Đóng băng
py scripts/aic_freeze.py --out freeze.json --ranked reviewed_FINAL_answered.csv \
   --pin decisions.csv --pin collision_ledger.json --pin qa_answers.csv \
   --pin collision_sheet.csv --pin manifest.jsonl --live stages.jsonl

# 10. Đóng gói + kiểm — thước đo phải trỏ đúng gói của vòng thi
export AIC_OFFICIAL_MANIFEST=.../manifest.jsonl
export AIC_EXPECTED_QUERIES=<số câu của vòng>
export AIC_OFFICIAL_MANIFEST_SHA256=<sha của manifest>
py scripts/aic_pack_submission.py reviewed_FINAL_answered.csv \
   --manifest manifest.jsonl --out-dir pack --zip submission.zip \
   --corpus-dir data/aic_corpus_so400m_reshot \
   --expect-ranked-sha256 <sha từ freeze> --query-files <thư mục gói đề>
py scripts/validate_submission.py submission.zip --format official_zip \
   --query-manifest manifest.jsonl --query-files <thư mục gói đề>
```

**Không bao giờ dùng `--debug-pack` cho bản nộp thật** — nó ép
`upload_ready=false` và thả `DO_NOT_UPLOAD.txt` cạnh zip.

---

## 6. 7,4 so với 12,2 — đọc con số thế nào

Không suy ra được mẫu số từ dữ liệu đang có, và không nên đoán bừa:

- Nếu bảng public = **tổng điểm từng câu** và mỗi câu tối đa 1,0, thì trần bằng
  **số câu public**. Nhưng top 1 = **12,2 > 12**, nên **hoặc** số câu public
  nhiều hơn 12, **hoặc** thang mỗi câu không phải tối đa 1,0.
- Vậy nên **không kết luận được "50% là max điểm"**. Cần hỏi BTC hoặc quan sát
  thêm một vòng nữa.

Cái **chắc chắn**: ta đang ở **7,4 / 12,2 ≈ 61%** của đội dẫn đầu. Nếu trần
đúng bằng số câu public (~12–13), thì top 1 đang đạt **~94%** — nghĩa là họ
**trúng rank 1 gần như mọi câu**, chứ không phải trúng lai rai ở rank 5–20.

Đó là thông tin quan trọng nhất từ bảng xếp hạng: khoảng cách **không** nằm ở
"tìm thấy hay không tìm thấy". Nó nằm ở **rank 1**.

---

## 7. Điểm nghẽn thật, đo được

Sáu câu có ground truth do đọc chữ trên keyframe (3 Q&A + 3 KIS đã sửa). Đo trên
**ranking máy**, trước khi người can thiệp:

| Câu | Số slot của video đúng | Rank đầu tiên của video đúng | Rank của **frame** đúng |
|---|---|---|---|
| `p1-15-qa` | 11 | **1** | **1** |
| `p1-19-qa` | 8 | 15 | *không có trong top-100* |
| `p1-22-qa` | 4 | 10 | *không có trong top-100* |
| `p1-5-kis` | **51** | **1** | 4 |
| `p1-17-kis` | 14 | 2 | 6 |
| `p1-23-kis` | 3 | 13 | *không có trong top-100* |

**6/6 câu, video đúng đã nằm trong top-100. Chỉ 1/6 có frame đúng ở rank 1.**

Dòng `p1-5` là dòng đắt nhất trong bảng: hệ thống tiêu **51 trên 100 slot** vào
đúng cái video đó — nó *biết chắc* video nào — mà vẫn không trỏ được vào đúng
khoảnh khắc, và đáp án đúng nằm ở rank 4.

Cộng thêm độ phân tán: trung vị **44 video khác nhau** trên 100 slot mỗi câu.

> **Bài toán của hệ thống không phải "tìm video". Là "chọn shot".**

Cả ba câu Q&A còn cho thấy một biến thể nặng hơn: video đúng có mặt, nhưng frame
chứa chữ **không có trong ranking**, và slot gần nhất rơi vào **shot bên cạnh** —
mà `rscore_qa` đòi frame nằm trong khoảng ground-truth, nên **sai shot là 0 tuyệt
đối** dù đáp án chữ hoàn toàn đúng.

---

## 8. Đề xuất cải thiện, xếp theo bằng chứng đã đo

### A. Viết lại truy vấn thành **mô tả cảnh** — *bằng chứng: 3/3 lần cứu được*

Đây là đòn bẩy mạnh nhất đo được trong cả phiên, và mới chỉ dùng thủ công cho
3/24 câu.

| Câu | Truy vấn nguyên văn đề | Truy vấn mô tả cảnh |
|---|---|---|
| `p1-22` | rank 1 sai video | `"a person holding a printed paper recipe card listing ingredients, cooking class kitchen"` → **rank 1 đúng y frame chứa đáp án** |
| `p1-19` | frame đúng ngoài top-100 | `"large gold letters mounted on a white wall beside a bronze bust statue…"` → **rank 1 đúng shot** |
| `p1-23` | trượt hẳn | `"a vintage shark movie poster on the wall of a surf shop next to a mounted shark model"` → **rank 1 + rank 2 đều trong đoạn** |

**Vì sao hiệu quả:** CLIP/SigLIP nhìn thấy **vật thể trong khung hình**. Đề bài
lại viết theo lối kể chuyện, chứa suy luận ("loài này nổi tiếng trong phim của
Spielberg 1975") và tên riêng. `p1-23` ra được là nhờ mô tả *tấm poster trên
tường tiệm lướt sóng* — **không** phải nhờ nhắc chữ "cá mập".

**Triển khai:** dùng LLM sinh 3–5 mô tả cảnh tiếng Anh từ mỗi câu hỏi, mỗi mô tả
tả **vật thể nhìn thấy được**, chạy như các arm bổ sung rồi fuse. Chi phí ~30 s
mỗi truy vấn trên cấu hình hiện tại.

### B. Kênh **thực thể riêng** tách khỏi kênh thị giác

CLIP không đọc được tên riêng. "Lausanne", "Wellfleet", "Nguyễn Trung Trực" là
chữ, không phải hình.

`p1-19` là ca mẫu: video đúng `L27_V010` có tiêu đề **"Rạch Giá — Phố biển cổ
xưa và nay"**, còn `L24_V011` có nguyên văn **"Đình Nguyễn Trung Trực – Kiên
Giang"**. Tôi tìm ra chúng bằng cách **chấm điểm `media-info` theo từ khoá** —
việc mà pipeline có sẵn cờ `--stage1-metadata-weight` để làm nhưng lượt này
không bật.

**Triển khai:** tách tên riêng khỏi câu hỏi (địa danh, nhân vật, tên chương
trình), BM25 trên `title + description` của `media-info`, boost các video trúng.
Rẻ, chạy trên CPU, không cần GPU.

**Giới hạn cần nói thẳng:** cách này sẽ **không** cứu được `p1-23` — "Wellfleet"
chỉ hiện trên banner trong hình, không có trong metadata. Và **không** cứu được
`p1-21` (Lausanne), câu duy nhất phiên này chịu thua sau 9 truy vấn.

### C. Gộp điểm theo **shot**, rồi mới chọn frame trong shot

Đây là cách trực tiếp tấn công mục 7. Hiện mỗi frame cạnh tranh độc lập, nên
100 slot bị tiêu vào nhiều frame của **cùng một shot**, hoặc nhiều shot của
**cùng một video**, thay vì phủ rộng.

- Cộng/max điểm các frame trong một shot → xếp hạng **shot**.
- Trong shot thắng, chọn frame **giữa shot** (đúng việc mà centering đang làm,
  nhưng làm ở chỗ không gây va chạm).
- Giới hạn số slot mỗi video (ví dụ ≤ 5) để 51/100 slot không dồn vào một video.

Với `p1-17`, frame đúng ở rank 6 trong khi 3 slot phía trên là **cùng video, sai
shot** — gộp theo shot gần như chắc chắn đưa nó lên rank 1 (**+0,4**).

### D. Bỏ centering ở chế độ overwrite

Đo được: mua 1 dòng ở rank 1, đổi lấy 19 va chạm (8 nhóm trong top-10) và một
vòng review thủ công 37 dòng. Nếu làm mục C thì việc chọn frame giữa shot đã nằm
sẵn trong đó. Nếu vẫn muốn giữ, dùng `--suggest-only` để nó không tự ghi đè.

### E. Truy vấn theo **hành động**, không chỉ bối cảnh

`p1-5` là ca mẫu: rank 1 đúng trại dê, đúng hai người phụ nữ, đúng trang phục —
nhưng họ **đang đứng nói chuyện**, còn đề đòi **đang cho dê ăn**. Điểm ảnh tĩnh
không phân biệt được hành động.

Hướng rẻ nhất: ghép cặp frame liền kề, hoặc dùng object detection có sẵn
(`data/aic_corpus/objects.jsonl`) để lọc theo vật thể mà hành động bắt buộc phải
có mặt (ở đây: bó lá xanh trong tay + dê chụm đầu vào máng).

### Thứ tự nên làm

| Ưu tiên | Việc | Bằng chứng | Chi phí |
|---|---|---|---|
| 1 | **A** — LLM viết lại truy vấn thành mô tả cảnh | 3/3 lần cứu được | thấp |
| 2 | **C** — gộp theo shot + giới hạn slot/video | 5/6 câu đúng video nhưng sai frame | trung bình |
| 3 | **B** — kênh thực thể qua `media-info` | cứu `p1-19`; cờ đã có sẵn | thấp |
| 4 | **D** — bỏ centering overwrite | mua 1 dòng, tạo 19 va chạm | thấp |
| 5 | **E** — tín hiệu hành động | `p1-5` | cao |

---

## 9. Chưa làm / rủi ro còn lại

- **`p1-21` chưa tìm ra** (ĐH Lausanne, cơ chế bay của bọ). 9 truy vấn thị giác
  + quét metadata đều trượt. Để nguyên thay vì đổi bừa.
- **3 câu TRAKE chưa soi bằng mắt.** Chúng chấm theo **tỉ lệ moment trúng** nên
  cách kiểm khác hẳn KIS. Đây là chỗ đào tiếp nếu bản #2 vẫn hụt.
- **`upload_ready` đang đúng cho gói thử nghiệm 24 câu.** Vòng thật phải trỏ lại
  `AIC_OFFICIAL_*`.
- **Trạng thái process-local:** `PIN_REGISTRY` và `DECODE_LEDGER` chỉ nằm trong
  RAM. Restart uvicorn là mất snapshot đã pin và thu hồi provenance đã giải mã.
- **11 commit local chưa push.**
- Quyết định 18 nhóm va chạm là **do Claude ra dưới uỷ quyền trực tiếp của
  Leader ngày 20/8/2026**, ghi trong `decisions.csv` cột `reason`. Không phải
  chữ ký người.

---

## 10. Nghiệm thu

| Hạng mục | Kết luận |
|---|---|
| Tuyến CLI chạy trọn từ đề tới zip | **ĐẠT** |
| 5 cổng chặn hoạt động đúng, không cờ nới | **ĐẠT** |
| Bug F10 phát hiện, sửa, có test hồi quy | **ĐẠT** |
| Sinh được bản nộp hợp lệ `upload_ready=True` | **ĐẠT** |
| Chất lượng truy vấn tự động | **CHƯA ĐẠT** — 1/6 câu có frame đúng ở rank 1 |
| Tự động hoá vòng review | **CHƯA CÓ** — toàn bộ phần ăn điểm là thủ công |
