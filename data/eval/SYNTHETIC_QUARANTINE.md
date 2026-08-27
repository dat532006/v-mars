# `synthetic_*` — cách ly, KHÔNG phải đề BTC, GT chưa nghiệm thu

Mọi file trong `data/eval/` mang tiền tố `synthetic_` là **bộ 50 câu do đội tự
viết** (`q301`–`q325` Q&A, `q351`–`q375` TRAKE), không phải đề BTC. Giữ lại để
**smoke-test đường ống**, không dùng làm bằng chứng đo lường.

| File | Tên cũ | Nội dung |
|---|---|---|
| `synthetic_queries_qa.jsonl` | `queries_qa.jsonl` | 25 câu Q&A tự viết |
| `synthetic_queries_trake.jsonl` | `queries_trake.jsonl` | 25 câu TRAKE tự viết |
| `synthetic_gt_timestamps_qa_trake.jsonl` | `gt_timestamps_btc_qa_trake.jsonl` | timestamp nguồn |
| `synthetic_aic_ground_truth_qa_trake.jsonl` | `aic_ground_truth_qa_trake.jsonl` | GT biên dịch |
| `synthetic_aic_ground_truth_qa.jsonl` | `aic_ground_truth_qa.jsonl` | GT chỉ Q&A |
| `synthetic_aic_ground_truth_trake.jsonl` | `aic_ground_truth_trake.jsonl` | GT chỉ TRAKE |
| `synthetic_query_manifest_qa_trake.jsonl` | `query_manifest_qa_trake.jsonl` | manifest 50 id |

## Vì sao cách ly

`synthetic_gt_timestamps_qa_trake.jsonl` phần lớn **không phải đo từ video**:

- 137/148 khoảnh khắc (93%) rơi đúng bội số 5 giây;
- ba video **khác nhau** — `q367` (`L21_V019`), `q368` (`L22_V030`), `q370`
  (`L22_V009`) — dùng chung vector `150, 350, 550, 750, 950`;
- `q369`/`q371` dùng chung `100, 300, 500, 700, 900`; `q361`/`q362` dùng chung
  `40, 140, 250, 350, 450`; `q363`/`q374` dùng chung `20, 70, 130, 190, 250`;
- `q366` và `q371` có danh sách sự kiện **trùng từng chữ** nhưng gán hai
  `video_id` khác nhau.

Tua video rồi ghi thời điểm không cho ra kết quả như vậy. Từ 2026-08-12,
`scripts/aic_make_gt.py` **fail cứng** khi hai query khác `video_id` dùng chung
một vector timestamp, nên file này **không build lại được** — cố tình:

```powershell
.\.venv\Scripts\python.exe scripts\aic_make_gt.py data\eval\synthetic_gt_timestamps_qa_trake.jsonl -o out.jsonl
# -> FAIL: 4 bad row(s); no output written   (exit 1)
```

Ba file `synthetic_aic_ground_truth_*.jsonl` là bản đã biên dịch **trước** khi
có cổng đó. Giữ nguyên để smoke-test chạy được; **mọi con số đo trên chúng phải
ghi rõ "measured on synthetic GT"**.

## Bộ thật dùng thay

| Mục đích | File |
|---|---|
| 88 câu đề BTC 2025 thật (R1/R2/R3) | `queries_btc_real_2025.jsonl` |
| Bản dịch máy VI→EN của 88 câu | `queries_btc_real_2025_vi2en_vinai.jsonl` |
| Triage batch-1 cho 88 câu | `btc_real_triage.jsonl` |
| Phiếu annotate GT thật (mọi `t` còn `null`) | `gt_timestamps_btc_real.jsonl` |

Nguồn gốc 88 câu: `docs/Competition/btc_queries_2025/R{1,2,3}.txt`.
Báo cáo: `docs/Reports/Round1/BTC_Real_88_Eval_Final_Report.md`.

> `queries_btc_kis.jsonl` (`q101`–`q200`) **cũng không phải đề BTC** — commit
> `38f6414` gọi đúng tên nó là "derived BTC-style". Đừng dùng nó làm chuẩn văn
> phong; dùng `queries_btc_real_2025.jsonl`.
