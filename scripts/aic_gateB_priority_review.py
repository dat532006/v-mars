import csv
from collections import defaultdict
from pathlib import Path

pairs = [
    ("arm2",
     Path(r"runs/btc_real/arm2.csv"),
     Path(r"runs/dense1s/ab/arm2_dense_btc_real.csv")),
    ("arm3",
     Path(r"runs/btc_real/arm3.csv"),
     Path(r"runs/dense1s/ab/arm3_dense_btc_real.csv")),
]

priority = {"r1q25", "r3q29"}
out = Path(r"runs/dense1s/ab/gateB_priority_review.csv")

def load(path):
    d = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            d[r["query_id"]].append({
                "rank": int(r["rank"]),
                "video_id": r["video_id"],
                "frame_id": int(r["frame_id"])
            })
    return d

rows = []

for arm, baseline_path, dense_path in pairs:
    b = load(baseline_path)
    d = load(dense_path)

    for qid in priority:
        base_videos = {
            x["video_id"]
            for x in b.get(qid, [])
            if x["rank"] <= 20
        }

        seen = set()

        for x in d.get(qid, []):
            if x["rank"] > 20:
                continue
            if x["video_id"] in base_videos:
                continue
            if x["video_id"] in seen:
                continue

            seen.add(x["video_id"])
            rows.append({
                "query_id": qid,
                "arm": arm,
                "dense_rank": x["rank"],
                "video_id": x["video_id"],
                "frame_id": x["frame_id"],
            })

rows.sort(key=lambda x: (
    0 if x["query_id"] == "r1q25" else 1,
    x["arm"],
    x["dense_rank"]
))

with out.open("w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(
        f,
        fieldnames=["query_id","arm","dense_rank","video_id","frame_id"]
    )
    w.writeheader()
    w.writerows(rows)

for r in rows:
    print(
        r["query_id"],
        r["arm"],
        "rank", r["dense_rank"],
        r["video_id"],
        "frame", r["frame_id"]
    )

print("\nwrote:", out)
