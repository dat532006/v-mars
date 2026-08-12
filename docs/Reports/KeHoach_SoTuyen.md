# Kế hoạch sơ tuyển — lịch, ngân sách, backlog mở

> Gộp 2026-08-12 từ `PlanCompetition.md` + `Plan4GB.md` (cả hai chuyển vào
> `_archive/`, xem `_archive/README.md`). Lịch chính thức và luật thuộc
> [`docs/Competition/aic2026_official_rules_digest.md`](../Competition/aic2026_official_rules_digest.md)
> §5 — file này chỉ giữ phần **kế hoạch của đội**: chuẩn bị, ngân sách, việc
> còn mở.

## 1. Lịch còn lại từ hôm nay (12/8)

| Mốc | Việc | Trạng thái |
|---|---|---|
| 13–18/8 | Test & dry-run: đo latency, kiểm chất lượng top-k, tập dượt thao tác nộp | Top-k đã đo sớm 7/8 (**0.5040**, xem BTC_Real_88 §10 cho phả hệ); latency **chưa đo đủ** |
| **21/8, 19g30** | 🎯 Đợt 1 — xem digest §5 cho luật đầy đủ | Chuẩn bị |
| 22–27/8 | Cải tiến giữa đợt 1–2: xem query miss, thêm kênh còn thiếu | Chưa tới |
| **28/8, 19g30** | 🎯 Đợt 2 | Chưa tới |
| 29/8–3/9 | Cải tiến giữa đợt 2–3 | Chưa tới |
| **4/9, 19g30** | 🎯 Đợt 3 — có thể là **35 câu** (xem digest §5 — cỡ pack 2025 tăng dần 25/30/35, chưa xác nhận 2026) | Chưa tới |

Nhánh A/B (chỉ retrieval vs. cần VLM local lúc thi) — **chưa chốt**, phụ thuộc
hai câu hỏi mở ở `TRANG_THAI_DOI.md` §4 (GPU 24 GB tại đội, quyền dùng quán
net). Nếu Nhánh B: cần dry-run spin-up GPU on-demand trước 21/8.

## 2. Ngân sách thuê máy (nếu cần cloud GPU — Nhánh B hoặc re-embed)

| Khoản | Nhánh A (chỉ retrieval) | Nhánh B (VLM lúc thi) |
|---|---|---|
| Prep spot (re-run) | ~$40–80 | ~$40–80 |
| Volume RunPod cả giải | ~$5–10 | ~$5–10 |
| GPU 3 tối thi | **$0** (máy 32 GB) | ~$6–15 (hoặc $0 nếu máy team đủ) |
| Dry-run on-demand | ~$1–2 | ~$3–5 |
| **Tổng cloud** | **~$46–92** | **~$54–110** |

Provider: **Vast.ai spot** cho prep (chịu gián đoạn được, rẻ nhất); **RunPod
on-demand** cho tối thi (ổn định, có persistent volume); **máy team** luôn ưu
tiên nếu đủ — $0, latency mạng = 0.

## 3. Trần điểm — đọc kỹ phần bác bỏ trước khi trích số

`Plan4GB.md` §1.1 (đã archive) suy luận cỡ pack 2025 từ chỗ đụng trần
leaderboard: *"pack 2 có 13 đội cùng 15.0 → 15 query; pack 3 có 7 đội cùng
19.0 → ~19 query"*, rồi quy đổi 0.5240 ≈ hạng ~87/127.

> 🔴 **Suy luận này bị bác bỏ (2026-08-12).** Đếm trực tiếp trên
> `docs/Competition/btc_queries_2025/R{1,2,3}.txt`: **R1 tối đa 25 câu (23 thu
> được, thiếu số 3 và 21), R2 = 30/30, R3 = 35/35.** Không phải 15/19. Ước
> lượng hạng ~87/127 dựng trên số sai — **không dùng lại** cho tới khi có suy
> luận mới từ cỡ pack đúng (25/30/35).

### 3.1 Điểm tuyệt đối đòi hỏi chính xác điều gì (2026-08-12)

`Final Score = 1,0 ⟺ R@1 = 1` cho **mọi** câu — đáp án đúng phải ở **hạng 1**,
không phải "có trong 100 slot".

| Loại | Điều kiện R@1 = 1 | Khả thi với hệ hiện tại? |
|---|---|---|
| KIS | đúng video **và** `frame_id ∈ [s,e]` | Có — **nếu** `[s,e]` rộng. Ví dụ KIS trong PDF BTC là `[500,510]` = 11 frame; nếu cửa sổ thật cũng hẹp thì KIS dính trần ~31% như TRAKE. Đây là **Q-01, vẫn hở** (`Problem.md`) |
| Q&A | thêm điều kiện answer khớp ngữ nghĩa | **Chưa** — `build_answers` hard-code `answer_text=""` (`backend/aic/service.py:300`); đáp án phải do người đọc frame rồi gõ. UI có ô đó, nhưng chưa ai đọc được frame |
| TRAKE | **cả N event** cùng nằm trong cửa sổ `<10 frame` | **Chưa** — 0,308^N nếu độc lập; N=4 là ~0,9% trên lưới keyframe |

→ **Điểm tuyệt đối không đạt được nếu không có frame thật.** Vấn đề độ phân giải
dữ liệu, không phải model — xem `Problem.md` "Cập nhật 2026-08-12 (đợt 6b)".
Mục tiêu thực tế: **tối đa hoá KIS (81% số câu)**, đưa **Q&A từ 0,0000 lên có
điểm**, coi **TRAKE là phần thưởng thêm**.

Phần còn đứng vững từ phân tích cũ: ba lớp cảnh báo kéo điểm thật xuống dưới
số đo nội bộ —
1. GT nội bộ thiên vị theo lưới keyframe (86/100 tâm GT rơi đúng keyframe BTC
   phát); biến thể chống thiên vị `midpoint w2.0` cho **0.3560**.
2. Toàn bộ 0.5240 là **KIS-only**; Q&A/TRAKE hiện đo bằng 0 (xem BTC_Real_88 §10).
3. So sánh 873 video (batch 1) với quy mô đầy đủ 2025 (1.478 video) chỉ là
   xấp xỉ.

## 4. Backlog mở (từ Plan4GB, PlanCompetition — trạng thái kiểm lại 2026-08-12)

| # | Việc | Trạng thái | Ghi chú |
|---|---|---|---|
| U1 (annotate GT Q&A/TRAKE bằng YouTube) | 🔴 **Superseded, không phải Done** | Annotate gốc (25 Q&A + 25 TRAKE) bị phát hiện là GT tổng hợp/không đo từ video thật, đã cách ly (`data/eval/SYNTHETIC_QUARANTINE.md`). Việc **thay thế** là BTC_Real_88 §5.2 — điền `t` cho 7 câu `found` thật, xem `Problem.md` mục hành động tiếp theo |
| U2 (chạy thật Q&A/TRAKE lần đầu) | 🔴 **Superseded** | Cùng lý do U1 — mọi số đo trên GT cũ vô hiệu |
| U3 (hỏi BTC) | 🟡 Mở — soạn xong **v4**, **chưa gửi** | `btc_email_questions_2026-08-09.md` |
| U4 (vá lỗ validator) | ✅ Done | `scripts/aic_pack_submission.py`, `scripts/validate_submission.py` fail-closed, `--allow-partial` opt-out |
| U5 (sửa 2 chỗ sai tài liệu bàn giao) | ✅ Done | 600s + GT blocker đã đính chính |
| U6 (loader phía consumer cho precompute) | ✅ Done | `aic_search.py --query-embedding-file` |
| U7 (thử lại so400m sau khi giải phóng RAM) | ✅ Done | Kết quả: vẫn segfault trên máy 4 GB, nguyên nhân nhiều khả năng ~0,45 GB khả dụng chứ không phải cỡ model — xem `TRANG_THAI_DOI.md` §3 |
| U8 (runbook đêm thi) | ✅ Done | `AIC_Operator_Runbook.md` |
| U9 (mở rộng lexicon parser) | 🟢 Mở, ưu tiên thấp | `backend/search/query_parser_lexicon.py` tồn tại, mức mở rộng chưa kiểm |
| F-04 (Plan50Query fix queue) | ✅ Đóng (do bối cảnh đổi, không phải do fix) | Mục tiêu gốc là cập nhật `HuongDanViet30Query.md` từ "20 skeleton chưa annotate" → "50 dòng có GT thật". Bản rewrite 2026-08-12 (từ 88 câu đề thật) đã vượt qua cả hai trạng thái đó — file hiện ghi đúng `q301`–`q375` là bộ tự viết **đã cách ly** `synthetic_*`. 9 mục còn lại của fix queue cũ chết theo báo cáo Plan50Query đã bị bác bỏ toàn bộ |
| **A2** (lắp SSD + tải 77,3 GB video batch 1) | 🔴 **Mở, long pole** | Chưa có video nào trên máy 32 GB; SSD đã về tay nhưng chưa gắn (`TRANG_THAI_DOI.md` §2). Mọi việc frame-exact chờ đúng cái này |
| **A3** (cổng parity `frame_id`) | 🔴 **UNVERIFIED**, chặn bởi A2 | `scripts\aic_frame_probe.py verify L21_V001 L25_V004 L24_V044 --keyframes 1,50,100` phải exit 0. Hiện exit **2 = BLOCKED**. Chạy trong 10 phút đầu sau khi có video — nếu FAIL thì mọi bài nộp từ trước tới nay lệch chỉ số |
| **C1** (Codabench 2026) | 🔴 Mở | Tìm link + mở **một** tài khoản đội (luật 2025: 1 tài khoản/đội). Chưa ai upload lên portal thật lần nào; `Force_Last` + "nộp sai vẫn tiêu 1 lượt" làm lần đầu rất đắt |
| **Diễn tập pack 2–3 máy** | 🟡 Mở, 18–19/8 | Code + test xong (`AIC_Operator_Runbook.md` §4.0), **chưa ai chạy thử với người thật** |
| **Dọn ổ `C:`** | 🔴 Mở | Còn 3,7 GB, `runs/` ghi ZIP lên đó |
| Checklist PlanCompetition §6 | Phần lớn còn mở | Đọc tài liệu BTC công bố (✅ đã có PDF 2026), xác minh giờ nộp (✅ xong), chốt Nhánh A/B (❌ mở), hỏi GPU team (❌ mở), mở tài khoản RunPod/Vast (chưa xác nhận), test script prep (chưa xác nhận), tạo volume RunPod (chưa xác nhận) |

## 5. Việc tiếp theo ưu tiên cao nhất

Xem `Problem.md` "Cập nhật 2026-08-12" và báo cáo trạng thái PR #61 — tóm tắt:
điền GT thật cho 7 câu `found` (BTC_Real_88 §5.2) là việc mở khoá nhiều thứ
nhất hiện nay, vì nó là số đo có nghĩa đầu tiên của cả dự án.
