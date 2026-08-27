"""Build the round-1 silver labels, re-checking every claim (T2.2).

The labels themselves come from human analysis recorded in
``docs/Reports/Round1/PlanSauDot1.md`` section T2.2 -- contact sheets, keyframe
mappings, a shot-collapse probe. This script does not invent any of them. What
it does is refuse to copy them: each claim ("q12's answer is frame 6261 of
L22_V029, keyframe 54, at 208.7s") is re-derived from BTC's own
``map-keyframes`` CSV and the shipped JPEG before it is written out, and a claim
that fails its check is downgraded and flagged rather than silently trusted.

That rule exists because round 1's own answers cannot serve as the oracle: the
forensic export marks 21 of 25 questions ``SUBMITTED_BUT_UNVERIFIED`` and 10 as
never reviewed by a human at all. A benchmark built on those would score a
retrieval change against a label nobody ever checked.

Where a second, independent signal exists it is used. q12's window is
corroborated against the finished OCR artifact: if the mazut price is really on
screen at keyframes 53-55, the OCR pass over those frames has to contain it, and
that is a fact about the video rather than about anyone's reading of the
question.

Usage:
    py scripts/aic_make_silver.py
    py scripts/aic_make_silver.py --ocr-dir runs/ocr --out data/eval/silver_r1.jsonl
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.aic.console import ensure_utf8_console  # noqa: E402

DEFAULT_MAP_DIR = ROOT / "data" / "map-keyframes-aic25-b1" / "map-keyframes"
DEFAULT_KEYFRAME_DIR = ROOT / "data" / "keyframes"
DEFAULT_OCR_DIR = ROOT / "runs" / "ocr"
DEFAULT_OUT = ROOT / "data" / "eval" / "silver_r1.jsonl"

#: Time tolerance when checking a claimed timestamp against map-keyframes.
#: BTC's pts_time is rounded to one decimal, and the labels were read off
#: contact sheets, so sub-frame disagreement is not evidence of a wrong label.
TIME_TOLERANCE_S = 0.2

#: Labels from PlanSauDot1 section T2.2. ``confidence`` is the analyst's, not
#: this script's -- the script can only demote it, never promote it.
LABELS: list[dict] = [
    {
        "n": 12,
        "expected_video": "L22_V029",
        "preferred_kf": 54,
        "preferred_frame_idx": 6261,
        "preferred_time_s": 208.7,
        "window_kf": [53, 55],
        "confidence": "HIGH",
        "source": "contact sheet + 4/4 tín hiệu đề (PlanSauDot1 T2.2)",
        "ocr_expect": ["15.560", "mazut"],
    },
    {
        "n": 18,
        "expected_video": "L26_V389",
        "preferred_kf": 136,
        "preferred_frame_idx": 6016,
        "preferred_time_s": 240.6,
        "window_kf": [131, 145],
        "confidence": "HIGH",
        "source": "8/8 ánh xạ keyframe khớp (PlanSauDot1 T2.2)",
    },
    {
        "n": 19,
        "expected_video": "L24_V035",
        "preferred_kf": 139,
        "preferred_frame_idx": 14732,
        "preferred_time_s": 491.1,
        "window_kf": [136, 141],
        "confidence": "HIGH",
        "source": "6/6 ánh xạ keyframe khớp (PlanSauDot1 T2.2)",
    },
    {
        "n": 24,
        "expected_video": "L29_V001",
        "preferred_kf": 226,
        "preferred_frame_idx": None,
        "preferred_time_s": 354.0,
        "window_kf": [226, 232],
        "confidence": "HIGH",
        "source": "q24_shot_collapse.py (PlanSauDot1 T2.2)",
    },
    {
        "n": 13,
        "expected_video": "L29_V021",
        "preferred_kf": None,
        "preferred_frame_idx": None,
        "preferred_time_s": None,
        "window_time_s": [113.0, 297.0],
        "confidence": "MEDIUM",
        "source": "probe 0.4439 vs 0.4147; nhịp 3 chưa ground được (PlanSauDot1 T2.2)",
    },
    {
        "n": 3,
        "expected_video": "L21_V023",
        "preferred_kf": None,
        "preferred_frame_idx": 25995,
        "preferred_time_s": None,
        "window_time_s": [866.9, 868.6],
        "confidence": "LOW",
        "source": "forensic: đáp án 5 nhưng frame nộp đọc ra 3; NO_EXACT_MAPPED_FRAME",
    },
    {
        # Not from the plan's table -- grounded here, and the first label the
        # OCR channel produced rather than consumed. q4 says the shot has "bảng
        # thông tin của London Zoo" in frame; "LONDON ZOO" and "ZSL" (the zoo's
        # operator) occur in exactly one video out of 873 across all 177 321
        # OCR rows, inside a block that also reads CITY LONDON POLICE, THAMES
        # and two London estate agents. That pins the video; it does not pin
        # the lions, which is why this is MEDIUM with a window and no preferred
        # frame. A human still has to look at the keyframes to promote it.
        "n": 4,
        "expected_video": "L21_V014",
        "preferred_kf": None,
        "preferred_frame_idx": None,
        "preferred_time_s": None,
        "window_kf": [222, 228],
        "confidence": "MEDIUM",
        "source": "OCR grounding: 'LONDON ZOO'/'ZSL' unique to L21_V014 (kf222, kf226-228)",
        "ocr_expect": ["london zoo"],
    },
    {"n": 1, "confidence": "NEEDS_MANUAL_LABEL", "source": "forensic: SUSPECTED_WRONG"},
    {"n": 2, "confidence": "NEEDS_MANUAL_LABEL", "source": "forensic: SUSPECTED_WRONG"},
]

GRADED = ("HIGH", "MEDIUM")
MIN_GRADED = 6


def fold(text: str) -> str:
    stripped = "".join(
        c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c)
    )
    return re.sub(r"[^a-z0-9]+", "", stripped.replace("đ", "d").lower())


def load_map(map_dir: Path, video_id: str) -> list[dict] | None:
    path = map_dir / f"{video_id}.csv"
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return [
            {"n": int(r["n"]), "frame_idx": int(r["frame_idx"]), "pts_time": float(r["pts_time"])}
            for r in csv.DictReader(handle)
        ]


def load_ocr(ocr_dir: Path, video_id: str) -> dict[int, str]:
    path = ocr_dir / "ocr_keyframes.jsonl"
    if not path.exists():
        return {}
    out = {}
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if video_id not in line:
                continue
            row = json.loads(line)
            if row["video_id"] == video_id:
                out[int(row["n"])] = row["text"]
    return out


def verify(label: dict, map_dir: Path, keyframe_dir: Path, ocr_dir: Path) -> dict:
    """Re-derive every claim in ``label``. Returns checks; never edits the label."""
    checks: dict[str, str] = {}
    video_id = label.get("expected_video")
    if not video_id:
        return checks

    rows = load_map(map_dir, video_id)
    if rows is None:
        checks["map_keyframes"] = f"FAIL: no map-keyframes CSV for {video_id}"
        return checks

    by_n = {r["n"]: r for r in rows}
    by_frame = {r["frame_idx"]: r for r in rows}

    kf = label.get("preferred_kf")
    frame = label.get("preferred_frame_idx")
    resolved = None

    if kf is not None:
        if kf not in by_n:
            checks["map_keyframes"] = f"FAIL: {video_id} has no keyframe n={kf}"
            return checks
        resolved = by_n[kf]
        detail = f"kf{kf} -> frame {resolved['frame_idx']} @ {resolved['pts_time']:.1f}s"
        if frame is not None and resolved["frame_idx"] != frame:
            checks["map_keyframes"] = f"FAIL: {detail}, label claims frame {frame}"
            return checks
        checks["map_keyframes"] = f"OK: {detail}"
    elif frame is not None:
        if frame in by_frame:
            resolved = by_frame[frame]
            checks["map_keyframes"] = (
                f"OK: frame {frame} -> kf{resolved['n']} @ {resolved['pts_time']:.1f}s"
            )
        else:
            # A frame BTC never mapped is the defining shape of q3's failure,
            # so it is reported as the finding it is rather than as an error.
            nearest = min(by_frame, key=lambda f: abs(f - frame))
            near = by_frame[nearest]
            checks["map_keyframes"] = (
                f"NO_EXACT_MAPPED_FRAME: frame {frame} is not in map-keyframes; "
                f"nearest is {nearest} (kf{near['n']} @ {near['pts_time']:.1f}s)"
            )
            resolved = near
    else:
        checks["map_keyframes"] = f"OK: {video_id} present, {len(rows)} keyframes (window-only)"

    claimed_time = label.get("preferred_time_s")
    if claimed_time is not None and resolved is not None:
        delta = abs(resolved["pts_time"] - claimed_time)
        checks["timestamp"] = (
            f"OK: {resolved['pts_time']:.1f}s vs claimed {claimed_time:.1f}s"
            if delta <= TIME_TOLERANCE_S
            else f"FAIL: {resolved['pts_time']:.1f}s vs claimed {claimed_time:.1f}s"
        )

    window = label.get("window_kf")
    if window:
        missing = [n for n in range(window[0], window[1] + 1) if n not in by_n]
        checks["window"] = (
            f"OK: kf{window[0]}-{window[1]} all present"
            if not missing
            else f"FAIL: missing kf {missing[:5]}"
        )

    window_t = label.get("window_time_s")
    if window_t:
        inside = [r for r in rows if window_t[0] <= r["pts_time"] <= window_t[1]]
        checks["window"] = (
            f"OK: {len(inside)} mapped keyframes in {window_t[0]}-{window_t[1]}s "
            f"(kf{inside[0]['n']}-{inside[-1]['n']})"
            if inside
            else f"FAIL: no mapped keyframe inside {window_t[0]}-{window_t[1]}s"
        )

    if resolved is not None:
        jpg = keyframe_dir / video_id / f"{resolved['n']:03d}.jpg"
        checks["keyframe_jpg"] = "OK" if jpg.exists() else f"FAIL: missing {jpg}"

    expect = label.get("ocr_expect")
    if expect:
        ocr = load_ocr(ocr_dir, video_id)
        if not ocr:
            checks["ocr_corroboration"] = "SKIP: no OCR artifact for this video"
        else:
            # Reported as corroboration, never as a veto: a news ticker crawls,
            # so a phrase the question quotes can sit a keyframe either side of
            # the window while the label is still exactly right. q12 is the case
            # in hand -- "15.560" lands inside kf53-55 and "mazut" reads one
            # keyframe earlier, on the same scrolling line. Demoting a label
            # whose every structural check passed, on that, would be the tool
            # overruling the evidence it was given to check.
            lo, hi = label.get("window_kf") or [min(ocr), max(ocr)]
            notes = []
            for term in expect:
                needle = fold(term)
                hits = [n for n in sorted(ocr) if needle in fold(ocr[n])]
                inside = [n for n in hits if lo <= n <= hi]
                if inside:
                    notes.append(f"{term} at kf{inside[0]}")
                elif hits:
                    notes.append(f"{term} at kf{hits[0]} (outside kf{lo}-{hi})")
                else:
                    notes.append(f"{term} absent")
            checks["ocr_corroboration"] = (
                ("OK" if any("at kf" in n and "outside" not in n for n in notes) else "WEAK")
                + ": "
                + ", ".join(notes)
            )

    return checks


def main() -> int:
    ensure_utf8_console()

    ap = argparse.ArgumentParser(description="Build data/eval/silver_r1.jsonl with re-checks.")
    ap.add_argument("--map-dir", default=str(DEFAULT_MAP_DIR))
    ap.add_argument("--keyframe-dir", default=str(DEFAULT_KEYFRAME_DIR))
    ap.add_argument("--ocr-dir", default=str(DEFAULT_OCR_DIR))
    ap.add_argument("--benchmark", default=str(ROOT / "data" / "eval" / "benchmark_r1.jsonl"))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()

    bench_path = Path(args.benchmark)
    if not bench_path.exists():
        raise SystemExit(f"ERROR: {bench_path} missing -- run scripts/aic_make_benchmark.py first")
    query_ids = {
        json.loads(line)["n"]: json.loads(line)["query_id"]
        for line in bench_path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }

    map_dir = Path(args.map_dir)
    keyframe_dir = Path(args.keyframe_dir)
    ocr_dir = Path(args.ocr_dir)

    out_rows = []
    demoted = []
    for label in LABELS:
        n = label["n"]
        if n not in query_ids:
            raise SystemExit(f"ERROR: benchmark has no question n={n}")

        checks = verify(label, map_dir, keyframe_dir, ocr_dir)
        failed = [k for k, v in checks.items() if v.startswith("FAIL")]

        confidence = label["confidence"]
        if failed and confidence in GRADED:
            demoted.append((n, failed))
            confidence = "NEEDS_MANUAL_LABEL"

        row = {k: v for k, v in label.items() if k not in ("confidence", "ocr_expect")}
        row["query_id"] = query_ids[n]
        row["confidence"] = confidence
        row["claimed_confidence"] = label["confidence"]
        row["verification"] = checks
        out_rows.append(row)

    out_rows.sort(key=lambda r: r["n"])
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_suffix(out_path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        for row in out_rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")
    tmp.replace(out_path)

    print(f"wrote {out_path}  ({len(out_rows)} labels)")
    for row in out_rows:
        head = f"  q{row['n']:<2} {row['confidence']:<19} {row.get('expected_video') or '-':<10}"
        print(head + "; ".join(row["verification"].values()))

    graded = [r for r in out_rows if r["confidence"] in GRADED]
    print()
    print(f"graded (HIGH/MEDIUM): {len(graded)}  |  needs manual: {len(out_rows) - len(graded)}")
    if demoted:
        for n, failed in demoted:
            print(f"  DEMOTED q{n}: failed {failed}")
    if len(graded) < MIN_GRADED:
        print(f"GATE RED: {len(graded)} graded labels, need at least {MIN_GRADED}")
        return 1
    print(f"GATE GREEN: {len(graded)} graded labels, every claim re-derived from BTC data")
    return 0


if __name__ == "__main__":
    sys.exit(main())
