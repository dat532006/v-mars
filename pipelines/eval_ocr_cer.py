"""CER/WER evaluation for OCR output vs ground truth.

Computes Character Error Rate and Word Error Rate using
self-implemented Levenshtein distance (no external deps).
"""

import json
import os
import sys
import unicodedata

# Support both `python pipelines/eval_ocr_cer.py` and `python -m pipelines.eval_ocr_cer`
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipelines.ocr_utils import _iou


def levenshtein(s1, s2):
    """Compute Levenshtein edit distance between two strings."""
    if len(s1) < len(s2):
        return levenshtein(s2, s1)
    if len(s2) == 0:
        return len(s1)
    prev = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        curr = [i + 1]
        for j, c2 in enumerate(s2):
            cost = 0 if c1 == c2 else 1
            curr.append(min(curr[j] + 1, prev[j + 1] + 1, prev[j] + cost))
        prev = curr
    return prev[-1]


def cer(ref, hyp):
    """Character Error Rate = edit_distance(ref, hyp) / len(ref)."""
    ref = unicodedata.normalize("NFC", ref.strip())
    hyp = unicodedata.normalize("NFC", hyp.strip())
    if len(ref) == 0:
        return 0.0 if len(hyp) == 0 else 1.0
    return levenshtein(ref, hyp) / len(ref)


def wer(ref, hyp):
    """Word Error Rate = word-level Levenshtein / word count."""
    ref_words = ref.strip().split()
    hyp_words = hyp.strip().split()
    if len(ref_words) == 0:
        return 0.0 if len(hyp_words) == 0 else 1.0
    return levenshtein(ref_words, hyp_words) / len(ref_words)


def load_ground_truth(gt_path):
    """Load ground truth JSONL file."""
    entries = []
    with open(gt_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def load_ocr_output(ocr_dir, video_id):
    """Load OCR JSON output for a video."""
    path = os.path.join(ocr_dir, f"{video_id}_ocr.json")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("ocr_details", [])


def find_ocr_text(ocr_records, frame_id, gt_bbox):
    """Lấy box OVERLAP nhất với bbox ground-truth (IoU>=0.5), KHÔNG cherry-pick CER."""
    cands = [r for r in ocr_records if r["frame_id"] == frame_id]
    best, best_iou = None, 0.5
    for r in cands:
        r_bbox = r.get("bbox")
        if not r_bbox or not gt_bbox:
            continue
        i = _iou(gt_bbox, r_bbox)
        if i >= best_iou:
            best, best_iou = r, i
    return best


def evaluate(gt_path, ocr_dir):
    """Run CER/WER evaluation comparing ground truth to OCR output."""
    gt_entries = load_ground_truth(gt_path)
    results = []
    total_cer, total_wer = 0.0, 0.0
    total_cer_raw = 0.0
    matched = 0

    # Cache OCR data by video_id
    ocr_cache = {}

    for entry in gt_entries:
        frame_id = entry["frame_id"]
        expected = entry["expected_text"]
        gt_bbox = entry.get("bbox", [0, 0, 0, 0])

        # Extract video_id from frame_id
        parts = frame_id.split("_f")
        video_id = parts[0] if len(parts) == 2 else frame_id.rsplit("_", 1)[0]

        if video_id not in ocr_cache:
            ocr_cache[video_id] = load_ocr_output(ocr_dir, video_id)

        ocr_record = find_ocr_text(ocr_cache[video_id], frame_id, gt_bbox)

        if ocr_record is None:
            hyp_text = ""
            hyp_corrected = ""
        else:
            hyp_text = ocr_record.get("text_raw", "")
            hyp_corrected = ocr_record.get("text_corrected", hyp_text)

        c = cer(expected, hyp_text)
        w = wer(expected, hyp_text)
        c_corr = cer(expected, hyp_corrected)
        w_corr = wer(expected, hyp_corrected)

        results.append(
            {
                "frame_id": frame_id,
                "expected": expected,
                "ocr_raw": hyp_text,
                "ocr_corrected": hyp_corrected,
                "cer_raw": round(c, 4),
                "wer_raw": round(w, 4),
                "cer_corrected": round(c_corr, 4),
                "wer_corrected": round(w_corr, 4),
            }
        )
        total_cer += c_corr
        total_wer += w_corr
        total_cer_raw += c
        matched += 1

    avg_cer = total_cer / matched if matched else 0
    avg_wer = total_wer / matched if matched else 0
    avg_cer_raw = total_cer_raw / matched if matched else 0

    # Re-review #5: return both raw and corrected CER
    return results, avg_cer, avg_wer, avg_cer_raw


def main():
    """CLI entry point for OCR CER/WER evaluation."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    gt_path = "data/eval/ocr_ground_truth.jsonl"
    ocr_dir = "data/ocr/"

    if len(sys.argv) > 1:
        gt_path = sys.argv[1]
    if len(sys.argv) > 2:
        ocr_dir = sys.argv[2]

    if not os.path.exists(gt_path):
        print(f"ERROR: Ground truth file not found: {gt_path}")
        sys.exit(1)

    results, avg_cer, avg_wer, avg_cer_raw = evaluate(gt_path, ocr_dir)

    print(f"\n{'=' * 80}")
    print(f"OCR CER/WER Evaluation — {len(results)} samples")
    print(f"{'=' * 80}")
    print(
        f"{'Frame ID':<25} {'Expected':<20} {'OCR Raw':<20} "
        f"{'CER raw':>8} {'CER corr':>9} {'WER':>6}"
    )
    print(f"{'-' * 25} {'-' * 20} {'-' * 20} {'-' * 8} {'-' * 9} {'-' * 6}")

    for r in results:
        exp = r["expected"][:18]
        raw = r["ocr_raw"][:18]
        print(
            f"{r['frame_id']:<25} {exp:<20} {raw:<20} "
            f"{r['cer_raw']:>7.1%} {r['cer_corrected']:>8.1%} "
            f"{r['wer_corrected']:>5.1%}"
        )

    print(f"\n{'=' * 80}")
    print(f"Average CER (raw):       {avg_cer_raw:.1%}")
    print(f"Average CER (corrected): {avg_cer:.1%}")
    print(f"Average WER (corrected): {avg_wer:.1%}")
    gap = avg_cer_raw - avg_cer
    if gap > 0.05:
        print(
            f"\n⚠️  Gazetteer CER gap: {gap:.1%} (raw {avg_cer_raw:.1%} vs corrected {avg_cer:.1%})"
        )
        print("   If corrected ≪ raw AND GT overlaps gazetteer → possible test leakage!")
    print(f"{'=' * 80}")


if __name__ == "__main__":
    main()
