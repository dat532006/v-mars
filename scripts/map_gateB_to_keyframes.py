import csv
from pathlib import Path

cands = [
    ("r1q25", "arm2", "L21_V013", 28590),
    ("r1q25", "arm3", "L23_V001", 4375),
    ("r1q25", "arm3", "L23_V004", 7650),
    ("r3q29", "arm2", "L22_V002", 4100),
    ("r3q29", "arm2", "L21_V031", 24975),
]

map_root = Path(r"data/map-keyframes-aic25-b1/map-keyframes")
kf_root = Path(r"data/keyframes")
out_dir = Path(r"runs/dense1s/review_keyframes")
out_dir.mkdir(parents=True, exist_ok=True)

for qid, arm, vid, target in cands:
    csv_path = map_root / f"{vid}.csv"

    if not csv_path.exists():
        print("MAP NOT FOUND", vid)
        continue

    rows = []
    with csv_path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            frame_idx = None

            for key in ("frame_idx", "frame_id", "frame"):
                if key in r and r[key] not in ("", None):
                    frame_idx = int(float(r[key]))
                    break

            if frame_idx is None:
                continue

            kf_id = None
            for key in ("n", "keyframe_id", "keyframe", "idx"):
                if key in r and r[key] not in ("", None):
                    kf_id = int(float(r[key]))
                    break

            rows.append((frame_idx, kf_id))

    if not rows:
        print("NO ROWS", vid)
        continue

    nearest = min(rows, key=lambda x: abs(x[0] - target))
    nearest_frame, kf_id = nearest

    print(
        qid,
        arm,
        vid,
        "target=", target,
        "nearest_frame=", nearest_frame,
        "delta=", nearest_frame - target,
        "keyframe_id=", kf_id
    )
