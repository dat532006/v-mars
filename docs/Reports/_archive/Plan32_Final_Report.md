# Plan32 — Báo cáo thực thi

> Nguồn nhiệm vụ: [`Plan32.md`](Plan32.md). Báo cáo này ghi **cái đã chạy**, kể cả
> chỗ kế hoạch đoán sai. Ba giả thuyết lớn của Plan32 bị chính bộ công cụ mà Plan32
> chỉ định **bác bỏ** — chi tiết ở §3.

> 🔴 **CẢNH BÁO 2026-08-12.** Mọi con số **Q&A và TRAKE** trong báo cáo này
> (0,3200 tầng truy xuất; TRAKE 0,0448 → 0,0656; 0,4320 ở cửa sổ 301 frame) là
> `measured on synthetic GT` — bộ 50 câu tự viết, mà GT của nó phần lớn không
> phải đo từ video (93% khoảnh khắc rơi trên lưới 5 s; 4 vector timestamp dùng
> lại giữa các video khác nhau). Xem
> [SYNTHETIC_QUARANTINE.md](../../../data/eval/SYNTHETIC_QUARANTINE.md). Số **KIS
> 0,5240** đo trên `aic_ground_truth_btc.jsonl` (100 câu, lineage khác) nên
> không nằm trong cảnh báo này.

---

## 1. Base / HEAD / branch / PR

| | |
|---|---|
| Base | `develop` @ `3f3b584` (merge PR #58) |
| Branch | `Cuong/aic-prelim-r1` |
| HEAD | `008c24f` |
| PR cuối | **[#61](https://github.com/dat532006/v-mars/pull/61)** → `develop` |
| PR đã đóng | [#58 MERGED](https://github.com/dat532006/v-mars/pull/58) · [#59 CLOSED](https://github.com/dat532006/v-mars/pull/59) · [#60 CLOSED](https://github.com/dat532006/v-mars/pull/60) |

Commit trên nhánh: `4d354c1` (whitespace) · `0c006b7` (Track 1.3) · `04a606a` (Track 2.1/2.4)
· `2688739` (Track 2.2/2.3) · `008c24f` (docs).

---

## 2. Bước 0 — **PASS**

`.github/workflows/ci.yml:4-5` chỉ trigger `pull_request` vào `[develop, main]`; #59 và #60
nhắm nhánh của #58 nên **CI chưa từng chạy** trên chúng. PR #61 nhắm thẳng `develop` →
**CI xanh 5/5, lần đầu tiên nội dung #59/#60 được máy khác chấm.**

**Cây gộp = hợp chính xác của hai nhánh nguồn** (không rơi hunk nào):

```
git diff 143b810 origin/Cuong/plan50query-gt-50-query   ==  git diff origin/Cuong/r5-submission-gate-parity HEAD   -> 3039 dòng, IDENTICAL
git diff 143b810 origin/Cuong/r5-submission-gate-parity ==  git diff origin/Cuong/plan50query-gt-50-query HEAD     -> 3700 dòng, IDENTICAL
```

### Ba dự đoán xung đột của Plan32 đều SAI — thực tế **0 xung đột**

| Plan32 §Bước 0 | Thực tế |
|---|---|
| `scripts/aic_search.py`: "cả #59 lẫn #60 sửa (+15/−2 mỗi bên), giải bằng tay" | **#59 không đụng file này.** `git diff 143b810 origin/Cuong/r5-submission-gate-parity -- scripts/aic_search.py` rỗng |
| `runs/EVIDENCE_SHA256.txt` + `.gitattributes` xung đột từ #60 | **#60 không đụng.** Chúng đến từ `pr59-acceptance-round6`, merge-base `f802e30`, add-only |
| GitHub tự đổi base #59/#60 sau khi merge #58 | **Không xảy ra** (nhánh `vi-query-reembed-netcafe` chưa xoá). Không ảnh hưởng |

`merge-base(#59, #60)` = `143b810` = đỉnh #58 → hai PR là **anh em**, không chồng nhau.

**Một lỗi thật do thiếu CI:** `Plan50Query_Codex_Review.md:3-4` kết thúc bằng hard-break
hai dấu cách → `git diff --check` **exit 2**. Sửa tại nguồn (`4d354c1`), không thêm
`-whitespace` vào `.gitattributes` — lối thoát đó dành cho cây bằng chứng có byte bất biến.

Ba nhánh nguồn **vẫn còn trên remote**, không xoá.

---

## 3. Track 1 — điểm số

Tất cả số dưới đây do báo cáo này chạy lại trên máy này, `HF_HOME=D:\hf-cache`, offline.

### 3.1 KIS — baseline tái lập chính xác

```
scripts/aic_search.py x3 (arm1 clip+objects / arm2 so400m / arm3 so400m VI chunk=mean)
  -> aic_fuse --k 3 -> aic_eval --gt data/eval/aic_ground_truth_btc.jsonl

Mean Final Score: 0.5240      (Plan32 gate: ≥ 0.5240)  ✅ GIỮ NGUYÊN
```

### 3.2 Q&A — Plan32 đúng về chẩn đoán, sai về kết luận

Plan32 nói con số `0,0000` của #60 là "số đo của một arm bị suy giảm". **Đúng** — nhưng
chỉ ở tầng truy xuất. Điểm Q&A chính thức **vẫn 0,0000 sau khi sửa**, vì `rscore_qa`
([`scoring.py:225`](../../../backend/aic/scoring.py:225)) đòi **đúng video → đúng frame →
rồi mới khớp đáp án**, mà cột `answer_text` đang rỗng (phải có người điền).

Tách hai tầng ra thì mới thấy chuyện thật sự xảy ra — cùng GT, retype `kis` để bỏ kênh đáp án:

| Cấu hình | video-hit | video+frame-hit | Final (tầng truy xuất) |
|---|---:|---:|---:|
| `--encoder auto` (số của #60) | **0/25** | 0/25 | **0,0000** |
| arm1 (clip + objects) | 22/25 | 8/25 | 0,1840 |
| arm2 (so400m) | 22/25 | 10/25 | 0,2720 |
| arm3 (so400m VI, chunk mean) | 20/25 | 6/25 | 0,1600 |
| **fusion 3 arm** | **22/25** | **11/25** | **0,3200** |

**#60 kết luận "0/25 query có nổi một slot đúng video" là đúng với cấu hình của họ và
sai với cấu hình thi.** Cấu hình thi tìm đúng video 22/25.

> **Q&A before → after: 0,0000 → 0,0000** (điểm chính thức, chưa điền đáp án)
> **Tầng truy xuất: 0,0000 → 0,3200**; video-hit **0/25 → 22/25**.

Điền đáp án cần người mở ảnh keyframe → **PENDING_MANUAL**. Trước Plan32 việc đó *bất khả
thi* (0 frame đúng để nhìn); giờ có 11/25 query có ít nhất một frame đúng trong danh sách.

### 3.3 `query_chunking` cho Q&A — đo riêng, KHÔNG thừa hưởng từ KIS

Plan32 yêu cầu đo lại `off` cho arm1/arm2 thay vì kế thừa quyết định của bộ KIS:

| Cấu hình | Final |
|---|---:|
| **arm1 `off` + arm2 `off` + arm3 `mean` (mặc định hiện tại)** | **0,3200** |
| arm1 `mean` | 0,2880 |
| arm2 `mean` | 0,2960 |
| arm1+arm2 `mean` | 0,2560 |

**Giữ nguyên `DEFAULT_ARMS`.** Bật chunking cho arm1/arm2 làm Q&A **tệ đi** — quyết định
này nay có bằng chứng riêng của Q&A, không còn là suy diễn từ KIS.

### 3.4 Densify — **REJECTED**, trái hẳn kỳ vọng của Plan32

Plan32 gọi đây là "đòn bẩy điểm lớn nhất còn chưa dùng". Chạy qua đúng
`scripts/aic_eval_matrix.py` với đủ 7 biến thể GT:

**KIS (100 query):**

```
run                         canonical    kf w2.0    kf w0.4   mid w2.0   mid w0.4   rnd w2.0   rnd w0.4
mapped_only                    0.5240     0.5240     0.4760     0.3560     0.0420     0.3400     0.0920
densify_1_1_1_2_3              0.5200     0.5200     0.4700     0.3520     0.0440     0.3400     0.0920
densify_1_1_1_3_5              0.5200     0.5200     0.4700     0.3500     0.0480     0.3380     0.0920

densify_1_1_1_2_3             -0.0040    -0.0040    -0.0060    -0.0040    +0.0020    +0.0000    +0.0000   REJECT (narrow regression)
densify_1_1_1_3_5             -0.0040    -0.0040    -0.0060    -0.0060    +0.0060    -0.0020    +0.0000   REJECT (narrow regression)
```

**Q&A (25 query):** hỏng ở **mọi** cột, cả hai plan `−0,0160` canonical → REJECT.

**Vì sao:** lập luận "trần KIS ~0,147" giả định cửa sổ hẹp **lệch** khỏi keyframe. Cột
`kf w0.4` (cửa sổ tâm tại keyframe) cho thấy điều ngược lại — densify đổi slot keyframe
thật lấy frame nội suy và **mất** điểm ở đó (−0,0060), trong khi chỉ được +0,002…+0,006 ở
`mid w0.4`. Luật `min(narrow) < −0.0001 → REJECT` bắt đúng chuyện này.

> **Densify: REJECTED.** `MAPPED_ONLY_DENSITY_PLAN` giữ nguyên mặc định. KIS 0,5240 giữ
> nguyên — đổi sang densify là **tụt xuống 0,5200**, vi phạm gate cứng của Plan32.

### 3.5 TRAKE — chỗ duy nhất Track 1 thắng

`scripts/aic_trake.py:294` hardcode `ClipTextEncoder()`, nên TRAKE **chưa bao giờ** chạm
được so400m. Đã đưa về `service.build_encoder` (thêm `--encoder`), và thay cảnh báo tiếng
Việt bằng `require_vietnamese_capable` — cùng guard mà đường KIS đã dùng.

| run | canonical | kf f4 | mid f4 | rnd f4 | verdict |
|---|---:|---:|---:|---:|---|
| arm1 clip (cũ) | 0,0448 | 0,0448 | 0,0000 | 0,0352 | — |
| **arm2 so400m** | **0,0656** | 0,0656 | 0,0000 | 0,0352 | **ACCEPT (wins narrow)** |
| so400m `--density 3` | 0,0624 | 0,0624 | 0,0064 | 0,0400 | REJECT so với so400m |
| so400m `--density 5` | 0,0480 | 0,0480 | 0,0000 | 0,0224 | REJECT |
| clip `--density 3` | 0,0320 | 0,0320 | 0,0000 | 0,0336 | REJECT |

> **TRAKE before → after: 0,0448 → 0,0656.**
> **`--density`: REJECTED** — mọi mức density > 1 đều thua density 1 trên cùng tower.
> Plan32 §1.3(a) kỳ vọng đây là fix cho keyframe thưa; đo ra **tệ hơn**, nên không áp dụng.

`service.trake_search` chọn arm bằng `next(iter(self.arms))` — thứ tự chèn dict, tức arm1.
TRAKE chạy **một arm, không fusion**, nên thứ tự dict đó *chính là* tower TRAKE. Nay là
`DEFAULT_TRAKE_ARM = "arm2"`, có fallback về arm đầu khi thiếu arm2.

**Chứng minh không hồi quy:** chạy mặc định sau khi sửa cho ra file **giống từng byte** với
baseline trước khi sửa (`sha256 3595804700aa363b…` cả hai phía).

### 3.6 Cấu hình bị loại

| Bị loại | Lý do |
|---|---|
| `densify (1,1,1,2,3)` và `(1,1,1,3,5)` trên KIS | hồi quy cột hẹp `kf w0.4` −0,0060; KIS 0,5240→0,5200 |
| cùng hai plan trên Q&A | hồi quy **mọi** cột |
| `--query-chunking mean` cho arm1/arm2 (Q&A) | 0,3200 → 0,2880 / 0,2960 / 0,2560 |
| TRAKE `--density 3/5/9` | thua density 1 trên cả hai tower |
| Đổi `--encoder` mặc định của `aic_trake` sang `auto` | trên corpus CLIP, `auto` = tower multilingual — **khác tower, khác điểm**; giữ `clip` |

---

## 4. Track 2 — cổng nộp bài

**10/10 finding round 6 đã xử lý.**

| # | Nội dung | Cách xử |
|---|---|---|
| R6-01…R6-05 | tên ZIP phái sinh từ **cờ đầu vào**, trong khi `upload_ready` là **phán quyết** | một luật trong `backend/aic/official.py`: `submission_zip_name(upload_ready, debug)`. `/export` ghi `submission_PENDING_VERDICT.zip` rồi `rename()` sau khi có phán quyết |
| R6-02/04 | `DO_NOT_UPLOAD.txt` chỉ ghi cho gói debug, và chỉ khi có `--zip` | ghi cho **mọi** gói không upload-ready, liệt kê **cổng nào trượt**; có cả khi không `--zip` |
| R6-05 | `pack_verdict.json` ghi vào `--out-dir` chứ không cạnh ZIP | **sửa code**, không sửa doc — runbook mô tả hành vi đúng hơn hành vi thật |
| R6-06 | 422 bảo `set debug_export=true` nhưng guard không đọc cờ đó | sửa câu chữ. **Không** cho `debug_export` bỏ qua guard: `require_complete=true` là yêu cầu *chứng minh* coverage, không manifest thì không có chứng minh |
| R6-07 | `AIC_OFFICIAL_MANIFEST=""` → `Path("")` = thư mục gốc repo → **từ chối mọi gói hợp lệ** | rỗng = chưa đặt → về mặc định; `AIC_EXPECTED_QUERIES` rỗng cũng vậy (trước đó **chặn cả tiến trình khởi động**) |
| R6-08 | packer chỉ in thước đo khi lỗi | in `official ruler: <path> @ <n> queries (sha pin: on/off)` **mọi lần chạy** |
| R6-09 | `encoder_loaded` = "wrapper có trong cache chưa", không phải "trọng số vào RAM chưa" | `_model is not None`, ép `false` khi có `load_error`. UI hiện `load_error` (trước đó khai ở `types.ts:156` và **không component nào đọc**) |
| R6-10 | repo có **hai** giá trị `HF_HOME` | thống nhất `D:\hf-cache`; thêm `scripts/aic_warm_cache.py` |

### Acceptance §2.1 — cả hai chiều

```
gói 2/3 câu, KHÔNG debug, manifest chính thức
  -> upload_ready=False   zip = submission_NOT_READY_DO_NOT_UPLOAD.zip
     DO_NOT_UPLOAD.txt có, ghi rõ "q303"       submission.zip KHÔNG tồn tại
gói đủ, hợp lệ
  -> upload_ready=True    zip = submission.zip           không có sentinel
```

### Acceptance §2.2 — chạy trên route `/api/aic/status` thật, `DEFAULT_ARMS` thật

```
HF_HOME=<cache rỗng>, HF_HUB_OFFLINE=1
  -> 0/3 towers hot; arm1/arm2/arm3 đều có load_error     (round 6 đo được 3/3 true ở đúng trạng thái này)
HF_HOME=D:\hf-cache,  HF_HUB_OFFLINE=1
  -> 3/3 towers hot; load_error rỗng cả ba
```

### Encoder / offline gate — chạy thật

```
scripts/aic_warm_cache.py --check   HF_HOME=D:\hf-cache     -> 3/3 arm nạp được, exit 0
                                    HF_HOME=<cache rỗng>    -> 3/3 arm FAIL, nêu tên, exit 1
arm1 -> ClipTextEncoder (ViT-B-32-quickgelu / timm/vit_base_patch32_clip_224.openai)
arm2, arm3 -> SiglipTextEncoder (google/siglip2-so400m-patch14-384)
```

### Test cắn thật (mutation) — hoàn nguyên fix thì test đỏ

| Hoàn nguyên | Kết quả |
|---|---|
| tên ZIP quay lại phái sinh từ `debug_export` | `1 failed, 72 passed` |
| sentinel chỉ cho `--debug-pack and --zip` | `2 failed, 11 passed` |
| packer giữ tên ZIP của operator khi không ready | `2 failed, 11 passed` |
| `AIC_OFFICIAL_MANIFEST`/`EXPECTED_QUERIES` bỏ `.strip() or default` | `5 failed, 17 passed` |
| `DEFAULT_TRAKE_ARM` quay về `next(iter(self.arms))` | `1 failed, 6 passed` |

Mọi file khôi phục **trong tiến trình** (không `git checkout`, để không cuốn theo fix chưa
commit — bài học từ lần đầu làm hỏng ở phiên này). `git status --porcelain backend scripts tests`
sau cùng: **rỗng**.

### Bảng A 25 câu — CỐ Ý KHÔNG đổi mặc định

Plan32 §2.4 nêu `AIC_EXPECTED_QUERIES=100` sẽ từ chối bài nộp thật. Nhưng **25 câu/đợt là
sự thật lịch sử 2025, chưa được BTC xác nhận cho 2026** — chính Plan32 §Rủi ro cũng liệt
"định dạng 2026 chưa được BTC xác nhận". Hard-code 25 chỉ là **đổi một hằng số chưa kiểm
chứng lấy một hằng số chưa kiểm chứng khác**. Ba việc Plan32 liệt kê dưới §2.4 cũng **không**
gồm việc đổi hằng số.

Đã làm đúng ba việc đó: runbook §2.0 bắt buộc đặt `AIC_OFFICIAL_MANIFEST` +
`AIC_EXPECTED_QUERIES` theo manifest BTC phát, kèm bước đếm dòng đối chiếu trước khi nộp;
R6-08 in thước đo mọi lần chạy nên giá trị sót hiện ra ngay.

---

## 5. Track 3

| Mục | Trạng thái |
|---|---|
| 3.1 Burn-in trên phase nộp thử Codabench | **BLOCKED_EXTERNAL** — cần portal thật; cấu trúc phase 2026 chưa biết; chưa có uỷ quyền upload |
| 3.2 Người **không viết code** đi hết runbook | **PENDING_MANUAL** — theo định nghĩa không thể tự đóng |
| 3.3 Ba luật phòng thi in ra giấy | **DONE** — runbook §0 luật 1–3 đã có; bổ sung **luật 4** (public chỉ chấm 50%, Q&A không hiện điểm khi thi) |
| 3.3b Truy nguồn mốc 19g30 | **ĐÃ ĐÓNG TỪ TRƯỚC** — Plan32 nói "chưa truy được nguồn", thực tế đã chốt 2026-08-10, nguồn `btc_email_questions_2026-08-09.md:22`. Plan32 viết trên thông tin cũ; **không sửa** `PlanCompetition.md` |
| 1.4 Câu hỏi TRAKE gửi BTC | **soạn xong, chưa gửi** — đã thêm vào câu 1 của thư; gửi là việc của người |
| Điền đáp án Q&A | **PENDING_MANUAL** — cần người mở ảnh keyframe |
| Upload bài thật | **KHÔNG LÀM** — không có uỷ quyền |

---

## 6. Verification — toàn bộ gate

Môi trường: Windows 11, PowerShell, `.venv`, `PYTHONUTF8=1`, `HF_HOME=D:\hf-cache`,
`HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 AIC_OFFLINE=1`. HEAD `008c24f`.

| Gate | Lệnh | Kết quả | exit |
|---|---|---|---:|
| pytest | `python -m pytest -q` | **693 passed, 1 skipped, 18 subtests** | 0 |
| ruff check | `ruff check backend scripts tests pipelines` | All checks passed | 0 |
| ruff format | `ruff format --check backend scripts tests pipelines` | 168 files already formatted | 0 |
| frontend test | `npm --prefix frontend run test` | **42 pass, 0 fail** | 0 |
| frontend tsc | `npx tsc -b` | (không output) | 0 |
| frontend lint | `npm run lint` | (không output) | 0 |
| evidence | `sha256sum -c runs/EVIDENCE_SHA256.txt` | **456 OK, 0 FAILED** | 0 |
| whitespace | `git diff --check origin/develop...HEAD` | (không output) | 0 |
| harness R6 | `python runs/t8_acceptance_round6/probe_submission_gate.py` | 8 probe, xem dưới | 0 |
| CI thật | GitHub Actions trên PR #61 | **5/5 pass** | — |

Test count **không hard-code**: 682 (lúc gộp xong) → **693** sau khi thêm 11 test mới.

**Harness round 6 tự chứng minh các fix** — chính script mà vòng trước commit:

```
P5 (gói thiếu câu, KHÔNG debug):
   files: ['DO_NOT_UPLOAD.txt', 'pack_verdict.json', 'submission_NOT_READY_DO_NOT_UPLOAD.zip']
   (trước Plan32: 'submission.zip', không sentinel)
P8 (AIC_OFFICIAL_MANIFEST=''):
   official ruler: data/eval/query_manifest_btc.jsonl @ 100 queries
   upload_ready=True        (trước Plan32: R6-07 từ chối sạch)
mọi probe đều in dòng 'official ruler:', kể cả các probe pass  (R6-08)
```

---

## 7. Tài liệu đã cập nhật

| File | Thay đổi |
|---|---|
| `AIC_Operator_Runbook.md` | §0 luật 4 mới · §1.0 làm đầy cache offline · §1.1 nghĩa mới của `encoder_loaded` · §2.0 bắt buộc đặt manifest/số câu theo BTC · §5 bảng tên ZIP |
| `btc_email_questions_2026-08-09.md` | câu 1 thêm phần TRAKE: "dưới 10 frame" là điển hình hay trần, kèm số đo 0,0656 vs 0,4320 |
| `Plan50Query_Codex_Review.md` | bỏ hard-break gây `git diff --check` exit 2 |
| `docs/notes/w1_retrieval_demo_runbook.md` | `HF_HOME` → `D:\hf-cache`. ⚠️ **`.gitignore:67` bỏ qua `docs/notes/`** nên sửa này **chỉ có trên máy**, không vào được commit |
| `PlanCompetition.md` | **không sửa** — mốc 19g30 đã có nguồn, xem §5 |

---

## 8. Rủi ro còn lại / câu hỏi BTC chưa có lời

1. **Q-01 độ rộng `[s,e]` — vẫn hở.** Đây là biến quyết định. Densify bị loại *trên GT
   hiện có*; nếu BTC xác nhận cửa sổ thật sự hẹp **và lệch keyframe**, kết luận §3.4 phải
   đo lại. Luật "không hồi quy cột hẹp" là cách phòng, không phải câu trả lời.
2. **GT nội bộ là GT tự làm** (`w = 2,0 s` là giả định của đội). Mọi số **tuyệt đối** đều
   có điều kiện; chỉ so sánh **tương đối giữa các cấu hình trên cùng GT** mới đáng tin.
3. **Bảng A 25 câu chưa được xác nhận cho 2026** — xem §4. Đang xử bằng quy trình vận
   hành, không bằng hằng số trong code.
4. **Q&A chưa có đáp án** → điểm chính thức vẫn 0,0000 cho tới khi có người điền.
5. **Q&A `auto` trên corpus CLIP cho 0/25 đúng video** — thấp hơn cả mức ngẫu nhiên
   (~2–3/25 với 873 video). Chưa điều tra vì ngoài phạm vi Plan32; `MultilingualClipTextEncoder`
   vẫn là giá trị `make_text_encoder` trả về cho corpus CLIP, tức **đường `--encoder auto`
   mặc định của `aic_search.py` đang rất kém**. Đáng thành finding riêng.
6. **Batch 2 chưa có** (873/1478 video).
7. **Thể thức đợt** (số lượt, lượt cuối hay tốt nhất) vẫn đang chờ BTC.
8. Chưa ai **không viết code** đi runbook; chưa burn-in trên portal thật.

---

## 9. DoD

| Yêu cầu Plan32 | Trạng thái |
|---|---|
| Bước 0 gộp nhánh, 1 PR nhắm `develop`, CI thật | ✅ PASS — PR #61, CI 5/5 |
| Bảo toàn nhánh nguồn, không mất history/evidence | ✅ ba nhánh còn trên remote; hợp patch trùng khít hai chiều |
| `EVIDENCE_SHA256.txt` + line ending đúng rule | ✅ 456/456 OK, LF giữ nguyên |
| Track 1.1 đo lại Q&A/TRAKE đúng cấu hình | ✅ before/after song song |
| Track 1.2 densify sweep 7 GT variant + hard gate cột hẹp | ✅ REJECTED, default không đổi |
| KIS ≥ 0,5240 | ✅ **0,5240** |
| Track 1.3 TRAKE tower + density | ✅ tower ACCEPT (+0,0208); density REJECTED |
| Track 2: 10 finding R6 | ✅ 10/10 |
| Test bắt được hành vi cũ | ✅ 5 mutation, đều đỏ; tree sạch |
| Không upload bài thật | ✅ không upload |
| Không sửa GT/query để làm đẹp điểm | ✅ `data/eval/` không đổi một dòng |

---

## 10. Verdict

**Bước 0: PASS. Track 2: PASS (10/10). Track 1: PASS về quy trình, nhưng hai trong ba
đòn bẩy mà Plan32 đặt cược đã bị chính hard gate của Plan32 bác bỏ.**

Điểm ròng thu được: **TRAKE +0,0208** (0,0448 → 0,0656) và **tầng truy xuất Q&A
0,0000 → 0,3200**. KIS **không đổi** (0,5240) — đúng như gate yêu cầu, và densify
**không** phải đòn bẩy mà kế hoạch tưởng.

Giá trị lớn nhất của lượt này có lẽ không phải điểm số, mà là **ba lần đo bác bỏ một
giả thuyết trước khi nó kịp thành mặc định**: densify trên KIS, densify trên Q&A, và
`--density` trên TRAKE. Cộng thêm cổng nộp bài nay đặt tên artifact theo **phán quyết**
thay vì theo **cờ đầu vào** — thứ mà bốn vòng review trước đều không chạm tới.

**Chưa merge PR #61** — merge là quyết định của Leader (người), không phải của agent.
