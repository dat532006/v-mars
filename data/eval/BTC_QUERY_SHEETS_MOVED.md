# Đề BTC 2025 (R1/R2/R3) — chỉ còn một bản, ở `docs/Competition/`

Commit `85e5fb2` từng thêm `data/eval/Đợt{1,2,3}-2025.txt`, nội dung **giống hệt**
`docs/Competition/btc_queries_2025/R{1,2,3}.txt` (khác line ending). Không script
hay doc nào đọc bản trong `data/eval/` — `scripts/aic_import_btc_real.py` đọc
đúng `docs/Competition/btc_queries_2025/`. Xoá bản trùng theo luật *"mỗi sự
thật có đúng một chủ sở hữu"* (`docs/Reports/README.md`).

Giữ `docs/Competition/` làm bản chính vì `.gitattributes` đặt `-text` cho path
đó — sha256 công bố trong
[`BTC_Real_88_Eval_Final_Report.md`](../../docs/Reports/Round1/BTC_Real_88_Eval_Final_Report.md)
(R1 `aa8fe36f`, R2 `0687d9a6`, R3 `f569b643`) verify được từ clone. Bản đã xoá
bị LF-normalise nên không có tính chất đó.

Cần đề gốc → `docs/Competition/btc_queries_2025/R{1,2,3}.txt`.
Cần dữ liệu đã import/dịch/triage → xem [`SYNTHETIC_QUARANTINE.md`](SYNTHETIC_QUARANTINE.md) §"Bộ thật dùng thay".
