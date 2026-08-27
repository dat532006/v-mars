"""Acceptance probes for the OCR handoff artifact.

Two checks the handoff spec asks for by name, in one place so they can be re-run
unchanged when the artifact grows from a partial run to 873/873:

* ``--find`` -- does a string the questions depend on appear anywhere in the
  extracted text? Matching is diacritic-folded and digit-punctuation-insensitive
  on both sides, because the recognizer is inconsistent about both: the same
  on-screen banner comes out ``CANH BAO SAT LO`` on one keyframe and
  ``CẢNH BÁO SẠT LỞ`` on the next, and a price reads ``15.560`` or ``15 560``
  depending on the crop.
* ``--video``/``--range`` -- print the raw rows for a keyframe window, for the
  cases where the gate is "a human reads these four frames".

Exit code 1 when a ``--find`` term is missing, so this can be a gate.

Spec: docs/Reports/Round1/21-8-24GB_OCR_Rerank_Density.md section 3.6,
docs/Reports/Round1/PlanSauDot1.md section 7.4 (the q12 check on L22_V029 kf051-054).
"""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

#: q12 (mazut price on the L22_V029 ticker) plus ``CAPE SHARK``, which the
#: handoff spec calls stronger end-to-end evidence than any table. All four are
#: confirmed present in batch 1.
#:
#: The spec pairs ``CAPE SHARK`` with a second string, "Chương trình: Trao kinh
#: phí hỗ trợ", and cites both against ids ``p1-23``/``p1-17`` -- sample-package
#: ids, not batch-1 video ids (``L##_V###``). Searched across the finished
#: 177 321-row artifact: absent. That is a corpus fact, not a recognizer
#: failure -- "kinh phí" itself reads correctly 7 times in batch 1 (L21_V012
#: n=206, L22_V011 n=99...), it is only ever the *other* news item. Keeping it
#: in the defaults would leave this gate permanently red for a reason that has
#: nothing to do with the OCR, so it is recorded here instead.
DEFAULT_TERMS = ("mazut", "15.560", "15.562", "CAPE SHARK")


def fold(text):
    """Lowercase, strip diacritics, drop separators inside numbers and words."""
    stripped = "".join(
        c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c)
    )
    stripped = stripped.replace("đ", "d").replace("Đ", "D")
    return re.sub(r"[^a-z0-9]+", "", stripped.lower())


def load_rows(out_dir, video_id=None):
    path = Path(out_dir) / "ocr_keyframes.jsonl"
    if not path.exists():
        raise SystemExit(f"ERROR: {path} does not exist")

    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if video_id is None or row["video_id"] == video_id:
                rows.append(row)
    return rows


def main():
    ensure_utf8_console()

    ap = argparse.ArgumentParser(description="Acceptance probes over runs/ocr artifacts.")
    ap.add_argument("--out-dir", default="runs/ocr")
    ap.add_argument(
        "--find",
        default=",".join(DEFAULT_TERMS),
        help="comma-separated strings to look for (diacritic- and separator-insensitive)",
    )
    ap.add_argument("--video", default=None, help="print raw rows for this video id")
    ap.add_argument("--range", default=None, help="keyframe ordinals to print, e.g. 51-54")
    args = ap.parse_args()

    rows = load_rows(args.out_dir)
    videos = {r["video_id"] for r in rows}
    print(f"artifact: {len(rows)} rows, {len(videos)} videos, {args.out_dir}")
    print()

    missing = []
    terms = [t.strip() for t in args.find.split(",") if t.strip()]
    if terms:
        folded = [(t, fold(t)) for t in terms]
        hits = {t: [] for t, _ in folded}
        for r in rows:
            if not r["text"]:
                continue
            hay = fold(r["text"])
            for term, needle in folded:
                if needle and needle in hay:
                    hits[term].append(r)

        for term, _ in folded:
            found = hits[term]
            mark = "FOUND" if found else "MISS "
            where = ", ".join(f"{r['video_id']} n={r['n']}" for r in found[:3])
            print(f"[{mark}] {term:<14} {len(found):>4} hit(s)  {where}")
            for r in found[:2]:
                print(f"           {r['video_id']} n={r['n']} conf={r['conf']}: {r['text'][:110]}")
            if not found:
                missing.append(term)
        print()

    if args.video:
        lo, hi = 1, 10**9
        if args.range:
            parts = args.range.split("-")
            lo = int(parts[0])
            hi = int(parts[-1])
        window = [r for r in rows if r["video_id"] == args.video and lo <= r["n"] <= hi]
        if not window:
            print(f"[MISS ] {args.video} n={lo}..{hi}: no rows yet (video not processed)")
            missing.append(f"{args.video} n={lo}-{hi}")
        else:
            print(f"{args.video} keyframes {lo}..{hi}:")
            for r in window:
                print(
                    f"  n={r['n']:>3} frame={r['frame_idx']:>6} conf={r['conf']} "
                    f"boxes={r['n_boxes']}: {r['text']}"
                )
        print()

    if missing:
        print("GATE RED: " + ", ".join(missing))
        return 1
    print("GATE GREEN")
    return 0


if __name__ == "__main__":
    sys.exit(main())
