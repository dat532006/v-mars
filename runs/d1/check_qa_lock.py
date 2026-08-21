"""Bẫy F4, kiểm bằng máy: đáp án Q&A có còn dính đúng frame lúc gõ không.

Không tầng nào trong hệ thống ràng đáp án vào frame (SoiMat §8): gõ đáp án ở
frame A, đổi hạng 1 sang frame B, mọi cổng vẫn xanh. Bẫy im lặng thì phải kiểm
bằng máy, vì kiểm bằng mắt lúc 22g00 là đúng lúc mắt kém nhất.

Đầu vào 1 — runs/d1/qa_lock.tsv, Claude ghi ngay lúc người đọc đáp án ra:

    query_id<TAB>video_id<TAB>frame_id<TAB>đáp án

Đầu vào 2 — reviewed_ranked.csv của lần xuất đang định nộp.

    py runs/d1/check_qa_lock.py runs/ui_export_.../reviewed_ranked.csv

exit 0 = khớp. exit 1 = có câu lệch, in ra lệch chỗ nào. exit 2 = thiếu file.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.aic.console import ensure_utf8_console  # noqa: E402

LOCK_PATH = Path(__file__).with_name("qa_lock.tsv")


def load_lock(path: Path) -> dict[str, tuple[str, str, str]]:
    lock: dict[str, tuple[str, str, str]] = {}
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) != 4:
            raise SystemExit(f"{path}:{lineno}: cần đúng 4 cột cách nhau TAB, thấy {len(parts)}")
        query_id, video_id, frame_id, answer = (p.strip() for p in parts)
        lock[query_id] = (video_id, frame_id, answer)
    return lock


def load_rank1(path: Path) -> dict[str, dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {row["query_id"]: row for row in csv.DictReader(handle) if row["rank"] == "1"}


def main(argv: list[str]) -> int:
    ensure_utf8_console()
    if len(argv) != 2:
        print(__doc__)
        return 2
    ranked_path = Path(argv[1])
    if not ranked_path.is_file():
        print(f"không thấy {ranked_path}")
        return 2
    if not LOCK_PATH.is_file():
        print(f"không thấy {LOCK_PATH} — chưa câu Q&A nào được chốt?")
        return 2

    lock = load_lock(LOCK_PATH)
    rank1 = load_rank1(ranked_path)

    problems = 0
    for query_id, (video_id, frame_id, answer) in sorted(lock.items()):
        row = rank1.get(query_id)
        if row is None:
            print(f"{query_id}: KHÔNG có trong bản xuất — câu này chưa được add to pack")
            problems += 1
            continue
        if (row["video_id"], row["frame_id"]) != (video_id, frame_id):
            print(
                f"{query_id}: hạng 1 bây giờ là {row['video_id']}/{row['frame_id']}, "
                f"lúc gõ đáp án là {video_id}/{frame_id} — ĐÁP ÁN ĐANG DÍNH NHẦM FRAME"
            )
            problems += 1
        exported = (row.get("answer_text") or "").strip()
        if exported != answer:
            print(f"{query_id}: đáp án trong bản xuất {exported!r} khác lúc gõ {answer!r}")
            problems += 1

    print(f"QA LOCK: {'HỎNG' if problems else 'khớp'} — {len(lock)} câu, {problems} vấn đề")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
