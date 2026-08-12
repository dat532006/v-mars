# Kế hoạch: gộp nhánh + tối ưu hệ thống theo đúng format thi (máy 32 GB)

## Context — vì sao làm cái này

Còn **10 ngày** tới đợt 1 (21/8). Hiện trạng có hai vấn đề tách biệt nhau:

**1. Repo đang loạn.** Ba PR mở chồng lên nhau (`#58 → #59 → #60`) cộng hai nhánh review
chỉ chứa báo cáo. Vì `.github/workflows/ci.yml:4-5` chỉ trigger `pull_request` vào
`[develop, main]`, mà #59/#60 lại nhắm vào nhánh của #58, nên **CI chưa từng chạy trên
#59 lẫn #60** — mọi con số trong hai PR đó đều là số chạy cục bộ, tự khai.

**2. Hệ thống đang được tối ưu theo một format chưa từng được đối chiếu với đề thi thật.**
Đọc lại luật gốc trên Codabench (`GET /api/competitions/10187/`, public, không cần login)
cùng file nhắc nhở đợt 1 năm ngoái cho ra ba sự thật **mâu thuẫn trực tiếp** với default
đang chạy trong code:

| Sự thật (đã xác minh) | Default hiện tại | Hệ quả |
|---|---|---|
| Chấm đúng khi `id_i ∈ [s,e]` — **so sánh số nguyên**, không đòi frame phải là keyframe BTC phát | `MAPPED_ONLY_DENSITY_PLAN = (1,1,1,1,1)` — chỉ nộp keyframe thật (`backend/aic/densify.py:51`) | `densify.py:5-9` tự đo: chỉ **14,7%** cửa sổ 11-frame chứa keyframe BTC phát → **trần KIS ~0,147 bất kể retrieval tốt cỡ nào** |
| Bảng A **25 câu/đợt**, chỉ dùng **Batch 1 (L21–L30)** | `AIC_EXPECTED_QUERIES` mặc định **100** (`backend/aic/official.py:77`) | Cổng official manifest sẽ **từ chối đúng bài nộp thật** ngày thi |
| **Lượt nộp cuối cùng được tính**, không phải lượt tốt nhất (`Force_Last`); nộp sai format vẫn tiêu 1 trong 3 lượt | Runbook không có quy tắc này ở chỗ người vận hành đọc | Nộp thêm sau bài tốt = mất điểm |

Corpus đang có **khớp đúng phạm vi đợt 1 năm ngoái**: 873 video L21–L30, 177.321 keyframe,
**khoảng cách keyframe trung vị 4,0 s** (đo lại từ `data/map-keyframes-aic25-b1`).

> 🔴 **Sửa 2026-08-12:** con số 4,0 s **sai**. Đo lại trên toàn bộ 176.448 khoảng
> của 873 video: **trung vị 2,16 s**, trung bình 2,65 s, tứ phân vị 1,04 / 2,16 /
> **4,40** s — 4,4 s là tứ phân vị 3, không phải trung vị. Khớp với ghi chú độc
> lập `tongketfinaltest.md:478` ("56 frame ≈ 2,24 s"). Lệnh kiểm ở
> [BTC_Real_88_Eval_Final_Report.md](../BTC_Real_88_Eval_Final_Report.md).

Kết quả mong muốn: **một nhánh duy nhất** nhắm `develop`, có CI chạy thật, và hệ thống
được chỉnh theo đúng format — trong đó việc bật densify là đòn bẩy điểm lớn nhất còn
chưa dùng.

---

## Sự thật về format — nguồn và độ chắc chắn

Nguồn gốc: Codabench comp. **10187** (`HCMC AI Challenge 2025 (Group A)`, owner `vnaic`).
Repo đã có bản khảo cứu tại `docs/Reports/aic2025_rules_research_2026-08-08.md` — plan này
**xác nhận lại và đóng Q-05**, không viết lại.

```
Final Score = (1/5) × Σ_{k ∈ {1,5,20,50,100}} max_{1≤i≤k} R-Score(r_i)
```

| Loại | R-Score | Code đối chiếu |
|---|---|---|
| KIS | `𝟙(video khớp ∧ id ∈ [s,e])` | `backend/aic/scoring.py:218` ✅ khớp |
| Q&A | thêm `∧ answer khớp` | `scoring.py:225` ✅ khớp |
| TRAKE | video sai → 0; đúng → `(1/N) Σ_j 𝟙(id_j ∈ [s_j,e_j])` | `scoring.py:238` ✅ khớp |

CSV: không header, rank = thứ tự dòng, ≤100 dòng, UTF-8, thư mục `submission/` rồi zip.
`backend/aic/submission.py` **đã đúng** — không cần đụng.

**Q-05 (frame nội suy có hợp lệ không) — nay coi như ĐÓNG 🟢.** Luật viết `id_i ∈ [s,e]`,
một khoảng số nguyên; không có câu nào đòi id phải trùng keyframe được phát. Đây là điều
kiện tiên quyết cho toàn bộ Track 1.

**Vẫn hở, phải hỏi BTC (không tự chốt):**
- **Q-01 — độ rộng `[s,e]`.** Chưa công bố. GT nội bộ đang giả định `w = 2.0 s` (≈100 frame).
  Đây là biến quyết định densify ăn hay lỗ → xử lý bằng cách **đo cả hai chiều**, xem Track 1.
- **Q-06 — matcher Q&A** exact hay ngữ nghĩa. Luật tự mâu thuẫn.
- **Giờ nộp.** 2025 là **09:00–13:00 sáng giờ VN** (02:00–06:00 UTC), trong khi
  `PlanCompetition.md` đang giả định **19g30 tối**. Mốc 19g30 chưa truy được nguồn.
- Q&A **không được chấm/hiển thị điểm** trong lúc thi (nhắc nhở 2025 §5) → đừng tune Q&A
  theo leaderboard.

---

## Bước 0 — Gộp nhánh (làm trước, chặn mọi thứ khác)

Thứ tự đã chốt: **merge #58 vào `develop` trước**, vì #58 đã qua 2 vòng review, base đã
đúng `develop`, và merge xong thì GitHub tự đổi base #59/#60 về `develop` → CI chạy ngay.

1. **Merge PR #58** (`Cuong/vi-query-reembed-netcafe` → `develop`).
2. Tạo **`Cuong/aic-prelim-r1`** từ `Cuong/r5-submission-gate-parity` (nhánh này đã chứa
   trọn 12 commit của #58) rồi `merge origin/develop` để hút merge-commit về.
3. Merge `Cuong/plan50query-gt-50-query` (#60) vào. **Xung đột dự kiến ở 4 chỗ:**
   - `scripts/aic_search.py` — cả #59 lẫn #60 sửa (+15/−2 mỗi bên). Giải bằng tay, giữ cả hai.
   - `runs/EVIDENCE_SHA256.txt` và `.gitattributes` — **tuyệt đối không merge tay**;
     nối hai phía rồi **sinh lại hash**, và hash phải tính trên **blob đã staged** chứ
     không phải file trên đĩa (bẫy `core.autocrlf` đã ghi trong repo). File này **phải
     giữ LF** — từng có sự cố `pathlib.write_text` đổi cả 456 dòng sang CRLF.
   - `docs/Reports/PlanCompetition.md` (#60) vs `AIC_Operator_Runbook.md` (#59) — tách file, ít rủi ro.
4. Cherry-pick nội dung nhánh `Cuong/pr59-acceptance-round6` (`PR59_Nghiem_Thu_Round6.md`
   + `runs/t8_acceptance_round6/`) — **giữ nguyên báo cáo**, kể cả hai lần tự đính chính
   trong đó, vì lịch sử đính chính chính là bằng chứng.
5. Mở **một PR duy nhất** `Cuong/aic-prelim-r1 → develop`. Đóng #59, #60 kèm link trỏ sang
   PR mới, ghi rõ commit gốc, để không có phần nào đã review bị rơi lặng lẽ.

**Cổng nghiệm thu bước 0** — nhánh gộp phải không thua bất kỳ nhánh nguồn nào:
`git diff` cây gộp với từng nhánh nguồn phải chỉ còn khác ở đúng phần của nhánh kia;
`pytest -q` ≥ **662 + 6 test CLI của #60**; `ruff check` / `ruff format --check` exit 0;
`npm --prefix frontend run test` 42 passed; `sha256sum -c runs/EVIDENCE_SHA256.txt` 100%;
`git diff --check` exit 0.

**Rollback:** `Cuong/aic-prelim-r1` là nhánh mới, ba nhánh nguồn giữ nguyên trên remote →
hỏng thì xoá nhánh gộp làm lại, không mất gì.

---

## Track 1 — Điểm số (ưu tiên cao nhất, đây là chỗ máy 32 GB có tác dụng)

Máy 32 GB đã tự chứng minh chạy được cấu hình thi: 3 arm hot sau 41 s, **peak RSS 4,27 GB**,
search 1,22 s, hoàn toàn offline. Chặn duy nhất là `HF_HOME` phải trỏ **`D:\hf-cache`**
(xem R6-10 ở Track 2).

### 1.1 — Sửa lại phép đo Q&A/TRAKE trước khi kết luận gì (nửa ngày)

PR #60 báo Q&A = **0,0000**, 0/25 câu đúng video, và quy nguyên nhân cho độ dài query.
**Phép đo đó chạy sai cấu hình.** `scripts/aic_search.py:190-192` mặc định `--encoder auto`,
mà `auto` trên corpus CLIP trả `MultilingualClipTextEncoder` (`service.py:259-260`) — tower
**không có** `max_content_tokens`/`count_tokens` nên `--query-chunking` bị từ chối
(`service.py:117-123`), và query dài bị cắt âm thầm ở 77 token.

Tức là **0,0000 là số đo của một arm bị suy giảm, không phải của cấu hình 0,5240**.
Cấu hình thi thật là fusion 3 arm (`DEFAULT_ARMS`, `service.py:426-453`): arm1 pin
`encoder="clip"`, arm3 chạy `query_chunking="mean"` — cả hai đường đều xử lý được query dài.

Việc phải làm: chạy lại `queries_qa.jsonl` và `queries_trake.jsonl` qua **đúng 3 arm rồi
`scripts/aic_fuse.py`** (đúng cách bộ KIS ra 0,5040/0,5240), rồi mới `aic_eval.py`.
Chỉ sau đó mới được kết luận Q&A hỏng hay không.

> Không sửa `PR #60`. Bộ 50 GT của nó vẫn dùng được nguyên vẹn — đây là sửa **phép đo**,
> không phải sửa dữ liệu.

**Kiểm lại kèm theo — `query_chunking` cho riêng Q&A.** `DEFAULT_ARMS` để arm1 và arm2 ở
`off`, chỉ arm3 `mean` (`service.py:426-453`). `backend/aic/query_chunk.py:5-10` đo được
**80/100 query BTC vượt trần 77 token của CLIP** → hai arm kia vẫn cắt đuôi âm thầm.
Cấu hình này **đã được đo và thắng** trên bộ KIS (docstring `service.py:423-425`), nên
**không đổi mặc định theo cảm tính**. Nhưng nó được chọn bằng bộ KIS; query Q&A dài hơn
và có thêm mệnh đề câu hỏi ở cuối, nên quyết định `off` cần được **đo lại riêng cho Q&A**
thay vì thừa hưởng từ KIS.

### 1.2 — Bật densify và đo bằng bộ công cụ đã có sẵn (đòn bẩy lớn nhất)

Q-05 đã đóng → `INTERPOLATING_DENSITY_PLAN = (1,1,1,2,3)` (`densify.py:44`) hết lý do
nằm im. Thiết kế hiện tại đã cố ý an toàn: **tier 1–3 (rank 1–20) giữ density 1** nên
R@1/R@5/R@20 không thể hồi quy; chỉ rank 21–100 densify.

Quyết định "bật hay không" **không đoán** — repo đã có sẵn đúng công cụ để phân xử:
`scripts/aic_eval_matrix.py` chấm mọi run trên **7 biến thể GT** (`DEFAULT_GTS`, `:50-58`)
với `NARROW_COLUMNS = ("kf w0.4","mid w0.4","rnd w0.4")` (`:61`) và luật verdict
(`:197-204`): **hồi quy ở cột hẹp → REJECT**. Đây chính là cách xử Q-01 mà không cần
BTC trả lời.

Sweep phải chạy: `MAPPED_ONLY` (đối chứng) · `(1,1,1,2,3)` · và ít nhất một plan mạnh hơn
ở đuôi, ví dụ `(1,1,1,3,5)` — trên cả 100 query KIS lẫn bộ 25 Q&A.

### 1.3 — TRAKE: hai chỗ hỏng, cả hai đều sửa được (ưu tiên ngay sau 1.2)

PR #60 đo TRAKE **0,0448**, nhưng bóc ra thì tìm video rất tốt — **20/25 đúng video ở
rank 1**, chỉ 7 event trúng. Nghĩa là mất điểm gần như toàn bộ ở khâu **chọn frame trong
cửa sổ**, đúng bài toán mà keyframe cách nhau 4,0 s không thể giải.

**(a) `--density` của TRAKE đang tắt.** `scripts/aic_trake.py:270-274` có sẵn, mặc định 1,
và cảnh báo dẫn đúng Q-05 — câu hỏi vừa đóng. `densify_candidates` (`densify.py:150`) giữ
nguyên row + score nên **thứ tự thời gian và stage-2 windowing vẫn chạy**. Đây là fix trực
tiếp cho khoảng cách 4,0 s vs cửa sổ hẹp.

**(b) TRAKE chạy sai tower.** `scripts/aic_trake.py:294` **hardcode `ClipTextEncoder()`** —
tower English-only, và với event tiếng Việt chỉ *cảnh báo* (`:349-354`) chứ không chặn như
`require_vietnamese_capable` (`service.py:280-294`) ở đường KIS. Đường service
(`service.trake_search`, `service.py:906-971`) thì chạy **đúng một arm theo thiết kế**.
Nên TRAKE **chưa bao giờ** được hưởng so400m lẫn fusion, trong khi KIS lên 0,5240 nhờ đúng
hai thứ đó. Việc phải làm: cho TRAKE chọn được tower/arm, đo arm1 vs so400m, rồi cân nhắc
fuse — theo đúng bậc thang `aic_eval_matrix` như 1.2.

### 1.4 — Câu hỏi TRAKE gửi BTC (chạy song song, không chặn)

Bảng độ nhạy của PR #60 cho thấy toàn bộ điểm TRAKE nằm ở độ rộng cửa sổ: **0,0448** ở
9 frame vs **0,4320** ở 301 frame. Gửi câu hỏi độ rộng `[s_j,e_j]` ngay; nhưng **không
chờ trả lời** — 1.3(a) làm cho điểm bớt phụ thuộc vào câu trả lời đó.

---

## Track 2 — Cổng nộp bài (10 finding R6 + cấu hình Bảng A)

Round 6 kết luận **BLOCKED, 10 finding, 4 P1**, và tự nêu R5-01 **đứng vững** — không
finding nào bác vòng 5. Tất cả nằm ở nửa còn lại của chính lập luận R5-04.

### 2.1 — Một luật thay cho 5 miếng vá (R6-01…R6-05, 3× P1)

Nguyên nhân chung: **`upload_ready` là một *phán quyết*, nhưng tên file trên đĩa lại phái
sinh từ một *cờ đầu vào* (`debug_export` / `--debug-pack`).** Vá từng ca sẽ đẻ ra round 7.

Luật: **ZIP nào không upload-ready thì không được mang tên bài nộp — bất kể vì sao.**
Đặt vào `backend/aic/official.py`, đúng chỗ vòng 5 đã chọn để hai đường không lệch nhau.

Về thứ tự thực thi ở `/export`: `manifest_is_official` và `missing` tính được **trước**
`_new_export_dir` (`aic_routes.py:686`), chỉ `validator_valid`/`ranked_valid` là sau → ghi
ZIP tên tạm rồi `rename()` trong cùng thư mục sau khi có phán quyết.

Kèm theo: `DO_NOT_UPLOAD.txt` ghi cho **mọi** gói không upload-ready (không riêng debug);
packer đổi tên ZIP khi `--debug-pack` (parity với `/export`); ghi sentinel cả khi không có
`--zip` (R6-04); `pack_verdict.json` ghi **cạnh ZIP** — sửa code chứ **không** sửa doc, vì
runbook `:282`/`:405` đang mô tả hành vi *đúng hơn* hành vi thật (R6-05).

**Hai test hồi quy còn thiếu, phải thêm cùng lúc** — không thì lần sau lệch lại:
`tests/test_aic_service_api.py:1032-1052` chưa có nhánh "không-debug-không-ready";
`tests/test_aic_pack_submission.py:220` assert `DO_NOT_UPLOAD.txt` nhưng **không assert tên ZIP**.

### 2.2 — `encoder_loaded` nói dối (R6-09, P1)

`service.py:691` trả `(arm.encoder, arm.corpus_dir) in self._encoders` — tức "đã có **đối
tượng** encoder trong cache chưa", không phải "trọng số đã vào RAM chưa". Vì encoder nạp
lười, wrapper vào cache **trước** rồi mới nạp hỏng.

Round 6 đo được **cả hai phía trên cùng một máy**: chưa có trọng số → `true` ×3, 0/3 arm
dùng được; đã có trọng số → `true` ×3, 3/3 dùng được. Trường này **không bao giờ mang
thông tin**. Mà đó đúng là thứ cổng runbook §1 (`AIC_Operator_Runbook.md:39`) và dòng
`N/3 towers hot` của UI (`AicOperatorApp.tsx:536`) đang đọc — đèn xanh trên máy đã chết.

Sửa: `encoder_loaded` phản ánh trọng số thật (`enc._model is not None`), hoặc `False` khi
`load_error` khác rỗng. **Và UI phải render `load_error`** — hiện `frontend/src/aic/types.ts:156`
khai nó nhưng grep toàn `frontend/src` cho thấy **không component nào đọc**.

### 2.3 — `HF_HOME` có hai giá trị trong repo (R6-10)

`w1_retrieval_demo_runbook.md:223,325,348` ghi `$PWD\data\model_cache\hf` (cache đời W1,
chỉ có `CLIP-ViT-L-14`); bốn tài liệu AIC (`AIC_Operator_Runbook.md:43`, `Plan32GB.md:6`,
`Plan32GB_Final_Report.md:69`, `tongketfinaltest.md:43,254`) ghi `D:\hf-cache`. Chọn nhầm →
ba arm nạp hỏng → nhưng cổng vẫn xanh vì R6-09 → round 6 đã tải thừa **5,57 GB** trước khi
phát hiện mọi thứ vốn đã có sẵn. Ngày thi mất mạng thì đây là dừng hẳn.

Sửa: thống nhất một đường trong tài liệu AIC, thêm vào runbook §1 một lệnh "làm đầy cache
offline" lặp qua `DEFAULT_ARMS` gọi **đúng nhánh encoder mỗi arm dùng thật** (theo `kind`
của arm, không theo `embed_space` của corpus — arm1 khai `encoder="clip"` nên cần
`timm/vit_base_patch32_clip_224.openai`, khác hẳn cái `make_text_encoder` trả về).

### 2.4 — Cấu hình Bảng A: 25 câu, không phải 100 ⚠️

Đây là **finding mới của plan này, chưa PR nào chạm tới**, và nó có thể làm hỏng đúng
ngày thi. `official.py:77` mặc định `AIC_EXPECTED_QUERIES=100`; Bảng A mỗi đợt **25 câu**.
Nếu không chỉnh, cổng official manifest sẽ **từ chối chính bài nộp thật**.

Ba việc, làm cùng nhau:
- Runbook có bước bắt buộc **đặt `AIC_EXPECTED_QUERIES` + `AIC_OFFICIAL_MANIFEST` theo
  manifest BTC phát đầu mỗi đợt**, và bước đối chiếu số câu trước khi nộp.
- **R6-07**: `AIC_OFFICIAL_MANIFEST=""` biến thư mục repo thành "manifest chính thức" và từ
  chối cả gói hợp lệ. Sửa thành `.strip() or <default>` cho đồng bộ với biến `..._SHA256`
  cạnh nó vốn **đã** xử đúng ca này (`official.py:91-93`).
- **R6-08**: packer in `official ruler: <path> @ <n> queries (sha pin: on/off)` **mọi lần
  chạy**, kể cả khi pass. Packer đọc env mỗi lần chạy (khác `/export` đọc lúc import) nên
  một biến sót trong shell profile sẽ âm thầm định nghĩa lại "chính thức".
- **R6-06** (P2): thông báo 422 bảo operator `set debug_export=true`, nhưng guard
  `aic_routes.py:563` không đọc cờ đó → làm đúng lời thông báo vẫn nhận lại y nguyên
  thông báo. Cho `debug_export` bỏ qua guard, **hoặc** sửa câu chữ — miễn hai thứ khớp nhau.

---

## Track 3 — Diễn tập vận hành (món nợ treo từ vòng 4)

### 3.1 — Dùng phase nộp thử nghiệm của Codabench để burn-in format **miễn phí**
2025 có hẳn một phase riêng trước lượt tính điểm (**10 lượt/ngày, ~1 tuần**). Đây là chỗ
duy nhất kiểm được định dạng thật mà không tốn lượt. Nếu 2026 giữ nguyên cấu trúc: nộp
sớm một gói hợp lệ, đọc `LOGS → Scoring Logs → stdout/stderr` (nhắc nhở 2025 §4 nói hệ
thống có báo đúng/sai format ở đó).

### 3.2 — Một người **không viết code** đi hết runbook
Đây là ô mà #58 §5, #59 §8 và round 6 §7 đều tự nêu là còn nợ. Đi trọn KIS + Q&A + TRAKE
tới `upload_ready: true`, lưu transcript. Chỉ tính là đóng khi người đi **không phải**
người viết code — cổng này tồn tại để bắt đúng loại lỗi mà người viết code không thấy.

### 3.3 — Ba quy tắc phòng thi, in ra giấy
1. **Lượt cuối được tính, không phải lượt tốt nhất.** Không nộp thêm sau bài tốt trừ khi chắc chắn hơn.
2. **Nộp sai format vẫn tiêu 1 trong 3 lượt.**
3. **Điểm public chỉ chấm 50% đáp án — đừng tune theo nó.** Và **Q&A không hiển thị điểm
   trong lúc thi**, nên im lặng ở Q&A không có nghĩa là hỏng.

Đồng thời **truy lại nguồn mốc 19g30** trong `PlanCompetition.md §0`: 2025 là buổi sáng
(09:00–13:00 giờ VN). Sai giờ thì cả runbook §2 sai theo.

---

## Thứ tự thực thi

| # | Việc | Chặn cái gì |
|---|---|---|
| 0 | Gộp nhánh, mở 1 PR, CI chạy thật | tất cả |
| 1 | **1.1** đo lại Q&A/TRAKE qua fusion 3 arm | mọi kết luận về chất lượng |
| 2 | **1.2** sweep densify qua `aic_eval_matrix` (7 GT variant) | quyết định default |
| 3 | **1.3** TRAKE: bật `--density` + gỡ hardcode tower | điểm TRAKE |
| 4 | **2.4** cấu hình Bảng A 25 câu + R6-07/R6-08 | ngày thi |
| 5 | **2.1** luật đặt tên theo phán quyết + 2 test còn thiếu | ngày thi |
| 6 | **2.2/2.3** `encoder_loaded` + `HF_HOME` + render `load_error` | ngày thi |
| 7 | **3.x** diễn tập + burn-in format | nghiệm thu |

1.4 (hỏi BTC) và 3.3 (truy nguồn giờ nộp) chạy song song ngay từ đầu, không chặn ai.

---

## Verification

**Cổng chung** (mọi bước phải giữ xanh):
```bash
$env:PYTHONUTF8="1"; .venv\Scripts\python.exe -m pytest -q
.venv\Scripts\ruff.exe check backend scripts tests pipelines
.venv\Scripts\ruff.exe format --check backend scripts tests pipelines
npm --prefix frontend run test
sha256sum -c runs/EVIDENCE_SHA256.txt
git diff --check
```

**Riêng Track 1 — không nghiệm thu bằng lời:**
- Mọi thay đổi default densify phải qua `aic_eval_matrix` và **không được hồi quy ở 3 cột
  hẹp** (`kf/mid/rnd w0.4`). Verdict `REJECT (narrow regression)` là chặn cứng.
- Bộ KIS 100 query phải **giữ hoặc vượt 0,5240**. Tụt = rollback, không thương lượng.
- Q&A/TRAKE: báo cáo song song *trước* (1 arm suy giảm) và *sau* (fusion 3 arm) để thấy
  rõ bao nhiêu phần của con số 0,0000 là do cấu hình đo.

**Riêng Track 2 — test phải cắn thật.** Theo đúng convention repo: hoàn nguyên từng fix rồi
xác nhận test tương ứng **đỏ**, `git checkout --` khôi phục, `git status` sạch.

**Acceptance cho 2.1:** export 1/25 query với **mọi tham số mặc định** → file **không**
mang tên `submission.zip` và **có** `DO_NOT_UPLOAD.txt`; gói đủ 25 câu vẫn ra đúng
`submission.zip` không marker.

**Acceptance cho 2.2:** khởi động với `HF_HUB_OFFLINE=1` và cache trống → `/api/aic/status`
báo `encoder_loaded=false` cả ba arm, UI ghi `0/3 towers hot` kèm lý do.

**Tái lập round 6** (harness đã commit sẵn, không đụng `runs/`):
```bash
$env:PYTHONUTF8="1"; .venv\Scripts\python.exe runs\t8_acceptance_round6\probe_submission_gate.py
```

---

## Rủi ro

1. **Q-01 chưa có lời giải.** Toàn bộ giá trị của densify phụ thuộc độ rộng `[s,e]`. Giảm
   thiểu bằng luật "không hồi quy cột hẹp" của `aic_eval_matrix`, chứ không bằng phỏng đoán.
2. **GT nội bộ là GT tự làm.** `w = 2.0 s` là giả định của mình. Mọi con số tuyệt đối đều
   có điều kiện; chỉ so sánh **tương đối giữa các cấu hình** trên cùng GT mới đáng tin.
3. **Batch 2 chưa có.** 2025 đủ bộ là 1.478 video (batch 1 hiện 873) → còn ~600 video nữa
   phải embed. Ảnh hưởng dung lượng và lịch thuê GPU.
4. **Định dạng 2026 chưa được BTC xác nhận** — `query-<N>-<type>.csv` vẫn là suy đoán từ
   luật 2025. Dùng `--dry-run` của packer đối chiếu tên query BTC phát thật trước lượt
   nộp đầu tiên.
5. **Không upload bài thật** trước khi có uỷ quyền rõ ràng và một lượt diễn tập trên portal.
