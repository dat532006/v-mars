# _archive — lịch sử, không phải nguồn sự thật

File trong thư mục này **đã thực thi xong**, **đã bị một báo cáo mới hơn bác
bỏ**, hoặc cả hai. Chúng được `git mv` vào đây nguyên vẹn — **không sửa nội
dung, không xoá** — để giữ được `git log --follow`/`git blame` và để truy vết
được vì sao một kết luận cũ từng đúng.

🔴 **Banner chung: mọi con số điểm trong các file này (0.4880 / 0.5040 /
0.5240 / 0.3200 / 0.0448 / 0.0656 / 0.4320…) đo trên GT nội bộ tự sinh hoặc GT
tổng hợp (synthetic), KHÔNG PHẢI đề BTC thật.** Phả hệ đầy đủ, chủ sở hữu duy
nhất:
[`../BTC_Real_88_Eval_Final_Report.md` §10](../BTC_Real_88_Eval_Final_Report.md#10-btc-real-evaluation--bảng-phả-hệ-canonical).
Đừng trích một con số từ file archive mà không đối chiếu lại bảng đó trước.

## Manifest — đường cũ → đường mới

Tất cả 21 file giữ nguyên tên, chỉ đổi thư mục cha (`docs/Reports/<tên>` →
`docs/Reports/_archive/<tên>`):

| File | Vì sao archive |
|---|---|
| `PlanCompetition.md` | Kế hoạch chuẩn bị/ngân sách — đã gộp phần còn sống vào `../KeHoach_SoTuyen.md` §1–2; lịch thuộc digest §5 |
| `Plan4GB.md` | Kế hoạch máy 4 GB — backlog còn sống đã gộp vào `../KeHoach_SoTuyen.md` §4; §1.1 chứa suy luận cỡ pack **đã bị bác bỏ** (xem bảng dưới) |
| `WorkFromHome.md` | H1/H2 đã xong, H3/H5 gộp vào `../KeHoach_SoTuyen.md`. Có 2 link nội bộ đã hỏng từ trước khi archive (dòng 55, 79 dùng đường tuyệt đối thay vì tương đối) |
| `Plan50Query_Verified_Fix_Queue.md` | 10 mục; chỉ F-04 còn sống và đã đóng ở `../HuongDanViet30Query.md` (bản rewrite 2026-08-12 vượt qua cả trạng thái F-04 nhắm sửa); F-08 đã đóng độc lập bởi `tests/test_aic_cli_gates.py`; 8 mục còn lại chết theo `Plan50Query_Final_Report.md` bị bác bỏ toàn bộ |
| `aic2025_rules_research_2026-08-08.md` | Luật 2025 nghiên cứu tay — nội dung đã nhập vào digest §5 với nguồn API trực tiếp thay vì suy luận |
| `Plan32.md` | Kế hoạch đã thực thi → PR #61, CI xanh. Mang khối tự sửa "keyframe 4,0 s" tại chỗ |
| `Plan32_Final_Report.md` | Báo cáo hoàn thành Plan32. Mang banner kiểm dịch cho số Q&A/TRAKE (KIS 0,5240 là phả hệ khác, không thuộc banner đó) |
| `Plan32GB.md` | Kế hoạch máy 32 GB đã thực thi |
| `Plan32GB_Final_Report.md` | 120 KB, 5 vòng review gộp. **Bị trích từ code** (`tests/test_aic_service_api.py:7`, `.gitattributes:25`, `runs/ui_export_.../SYNTHETIC_DO_NOT_UPLOAD.txt:11`) — các trích dẫn đó sửa path ở bước C.6, nội dung file không đổi |
| `Plan32GB_Verified_Fix_Queue.md` | Đã đóng, có báo cáo landing ở `Plan32GB_Final_Report.md` §18–21 |
| `Plan32GB_Codex_Findings_Verification.md` | Verdict `CODEX_REVIEW_MOSTLY_VALID`. Trích dẫn `Plan32GB_Review_Report.md` (dòng 3, 74) là artifact Codex **ngoài repo**, không phải link hỏng |
| `Plan50Query.md` | Kế hoạch đã thực thi rồi **bị chính đội bác bỏ toàn bộ** (GT phần lớn không đo từ video — xem bảng dưới) |
| `Plan50Query_Final_Report.md` | Báo cáo hoàn thành, mang banner kiểm dịch toàn bộ file |
| `Plan50Query_Codex_Review.md` | Verdict `REQUIRES_FIX`, đã có bản Verification thay thế |
| `Plan50Query_Codex_Review_Verification.md` | Verdict `CODEX_REVIEW_MOSTLY_VALID`. **Bị trích từ code** (`tests/test_aic_cli_gates.py:5`, finding F-08) — sửa path ở C.6 |
| `PR59_Nghiem_Thu_Round6.md` | Báo cáo nghiệm thu, verdict BLOCKED lúc đó, 10 finding đã fold vào runbook. **Bị trích** ở `.gitattributes:33` |
| `FinalTest.md` | Bản bàn giao gốc, superseded bởi `tongketfinaltest.md`. **§2 "tường RAM" đã bị rút** (xem bảng dưới) |
| `tongketfinaltest.md` | Nghiệm thu PR #57 trên máy 2. **Bị trích nhiều nhất trong code** (11 điểm — `backend/aic/service.py`, `fusion.py`, `translate.py`, `backend/api/aic_models.py`, `scripts/aic_precompute_queries.py`, `scripts/aic_shorten_queries.py`) — sửa path ở C.6, nội dung không đổi |
| `h1_h2_results_2026-08-07.md` | Session log ngày, đã DONE |
| `netcafe_session_2026-08-07.md` | Session log ngày, nguồn của 0.4880 gốc. **Bị trích** ở `scripts/aic_fuse.py:11` |
| `home_eval_2026-08-08.md` | Session log ngày, máy 4 GB. **Bị trích** ở `scripts/aic_gt_variants.py:3` |

## Các claim đã bị rút — không dùng lại

| Claim cũ | File nguồn | Đã rút bởi | Số đúng |
|---|---|---|---|
| "Khoảng cách keyframe trung vị 4,0 s" | `Plan32.md:23` (và chép lại ở `Plan50Query.md`, `Plan50Query_Final_Report.md`) | `../BTC_Real_88_Eval_Final_Report.md` §6.1 (2026-08-12) | **2,16 s** (median, 176.448 khoảng toàn bộ) |
| "Khoảng cách keyframe trung vị 4,1 s" | `Plan50Query.md:34,449` | cùng trên | 2,16 s (hoặc 2,24 s nếu chỉ tính khoảng dương, 175.834 mẫu — quần thể khác, không phải cùng số) |
| "so400m cần 4,5 GB RAM, segfault trên máy 4 GB vì model quá nặng" | `FinalTest.md` §2, §79 | `tongketfinaltest.md:14-15` + PR #57 (peak đo thật 2.288 MiB) | Peak RSS thật **~2,3 GB**; 4,5 GB là cỡ **file trên đĩa**. Máy 4 GB vẫn không load được, nhưng nhiều khả năng vì chỉ còn ~0,45 GB khả dụng, không phải vì model — xem `../TRANG_THAI_DOI.md` §3 |
| "`execution_time_limit` 600 s là ngân sách của đội, dịch 100 query vượt gần 2 lần" | `FinalTest.md` §2, `tongketfinaltest.md` §5.2 | `../AIC_Operator_Runbook.md` §7 + digest §5.1 (giới hạn tăng 600→1200→1600s trong khi cửa sổ nộp co lại 4h→3h→3h — hai chiều ngược nhau nên không thể là ngân sách đội) | 600 s là ngân sách **container chấm điểm BTC** |
| "`queries_btc_kis.jsonl` (q101–q200) là chính bộ query BTC thật" | `Plan50Query_Final_Report.md` §2.2, §8.1 | `../BTC_Real_88_Eval_Final_Report.md` §7 | File đó là **derived BTC-style** (đội tự sinh, commit `38f6414`), không phải đề BTC. Đề thật = `data/eval/queries_btc_real_2025.jsonl` (88/90 câu) |
| "Cỡ pack 2025: pack 2 ≈ 15 query, pack 3 ≈ 19 query" (suy từ chỗ đụng trần leaderboard) | `Plan4GB.md` §1.1 | Đếm trực tiếp `docs/Competition/btc_queries_2025/` (2026-08-12) | **R1 tối đa 25 (23 thu được), R2 = 30, R3 = 35** — tăng dần, không phải 15/19. Ước lượng hạng "~87/127" dựng trên số sai, không dùng lại |
| GT 50 câu Q&A/TRAKE tự viết (`Plan50Query.md`, annotate U1) | `Plan50Query_Final_Report.md`, `Plan4GB.md` (mục U1 "đã annotate") | `data/eval/SYNTHETIC_QUARANTINE.md` + `../BTC_Real_88_Eval_Final_Report.md` §2.1 | 93% khoảnh khắc rơi đúng bội số 5 giây; ≥4 vector timestamp bị dùng lại trên các video khác nhau → phần lớn **không đo từ video thật**. Đã cách ly `synthetic_*`, `aic_make_gt.py` nay hard-fail trên bộ này |

## Ba file không được sửa dù nằm trong vành đai `docs/Reports/`

`runs/t7_runbook_walkthrough/{transcript.txt,walkthrough.py}` và
`runs/ui_export_20260810-154433_t7_walkthrough/SYNTHETIC_DO_NOT_UPLOAD.txt`
mang chuỗi `docs/Reports/...` bên trong nhưng nằm trong vành đai
`runs/EVIDENCE_SHA256.txt` (CI job `aic-evidence` chấm sha256). Đường dẫn
trong ba file này **giữ nguyên như lúc ghi**, có chủ đích — chúng là bằng
chứng lịch sử của chính lúc chạy, sửa lại sẽ làm sha256 lệch và CI đỏ.
