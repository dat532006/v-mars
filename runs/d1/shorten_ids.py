"""Lối A (SoiMat_24Cau §0): bản sao id ngắn cho UI: query-p1-5-kis -> q5.

UI export không chạy được với id kiểu 2026 (QUERY_ID_RE chỉ nhận chữ+số).
Bản này KHÔNG đụng file gốc -- chỉ tạo *_q.jsonl để UI/measurement dùng.
Đóng gói cuối vẫn phải đi qua aic_pack_submission.py --query-files <gói BTC>
để lấy đúng tên file BTC.
"""

import json
import pathlib
import re

src = pathlib.Path("runs/d1")
for name in ("queries", "manifest"):
    rows = [
        json.loads(line)
        for line in (src / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    for row in rows:
        key = "id" if "id" in row else "query_id"
        m = re.search(r"-(\d+)-(kis|qa|trake)$", row[key])
        if m is None:
            raise SystemExit(f"id không đọc được số: {row[key]!r}")
        row[key] = "q" + m.group(1)
    (src / f"{name}_q.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n",
        encoding="utf-8",
    )
    print(name, "->", len(rows), "câu")
