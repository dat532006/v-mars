import csv
import json
from pathlib import Path
from collections import defaultdict

JUDGEMENTS = Path(r"runs/blind_r1/judgements.jsonl")

RUNS = {
    "arm2_baseline": Path(r"runs/btc_real/arm2.csv"),
    "arm2_dense": Path(r"runs/dense1s/ab/arm2_dense_btc_real.csv"),
    "arm3_baseline": Path(r"runs/btc_real/arm3.csv"),
    "arm3_dense": Path(r"runs/dense1s/ab/arm3_dense_btc_real.csv"),
}

OUT_JSON = Path(r"runs/dense1s/ab/gateB_hard_pool.json")
OUT_CSV = Path(r"runs/dense1s/ab/gateB_review.csv")

def load_judgements(path):
    out = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                x = json.loads(line)
                out[x["query_id"]] = x
    return out

def load_run(path):
    grouped = defaultdict(list)
    with path.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            grouped[row["query_id"]].append({
                "rank": int(row["rank"]),
                "video_id": row["video_id"],
                "frame_id": int(row["frame_id"]),
            })
    for qid in grouped:
        grouped[qid].sort(key=lambda x: x["rank"])
    return grouped

def top_videos(rows, k):
    return {x["video_id"] for x in rows if x["rank"] <= k}

def top_moments(rows, k):
    return {(x["video_id"], x["frame_id"]) for x in rows if x["rank"] <= k}

def rank_video(rows, video_id):
    if not video_id:
        return None
    r = [x["rank"] for x in rows if x["video_id"] == video_id]
    return min(r) if r else None

judgements = load_judgements(JUDGEMENTS)
runs = {k: load_run(v) for k, v in RUNS.items()}

summary = {
    "n_hard_queries": len(judgements),
    "statuses": {},
    "arms": {},
    "queries": {},
}

for j in judgements.values():
    s = j.get("status", "unknown")
    summary["statuses"][s] = summary["statuses"].get(s, 0) + 1

review_rows = []

for arm in ("arm2", "arm3"):
    base = runs[f"{arm}_baseline"]
    dense = runs[f"{arm}_dense"]

    stats = {
        "dense_only_videos_top20": 0,
        "dense_only_videos_top100": 0,
        "dense_only_moments_top20": 0,
        "dense_only_moments_top100": 0,
        "resolved_improved": 0,
        "resolved_same": 0,
        "resolved_worse": 0,
    }

    for qid, j in judgements.items():
        b = base.get(qid, [])
        d = dense.get(qid, [])

        bv20, dv20 = top_videos(b,20), top_videos(d,20)
        bv100, dv100 = top_videos(b,100), top_videos(d,100)
        bm20, dm20 = top_moments(b,20), top_moments(d,20)
        bm100, dm100 = top_moments(b,100), top_moments(d,100)

        new_v20 = sorted(dv20 - bv20)
        new_v100 = sorted(dv100 - bv100)
        new_m20 = sorted(dm20 - bm20)
        new_m100 = sorted(dm100 - bm100)

        stats["dense_only_videos_top20"] += len(new_v20)
        stats["dense_only_videos_top100"] += len(new_v100)
        stats["dense_only_moments_top20"] += len(new_m20)
        stats["dense_only_moments_top100"] += len(new_m100)

        target = j.get("video_id")
        br = rank_video(b, target)
        dr = rank_video(d, target)

        if j.get("resolved") and target:
            if dr is not None and (br is None or dr < br):
                stats["resolved_improved"] += 1
            elif dr == br:
                stats["resolved_same"] += 1
            else:
                stats["resolved_worse"] += 1

        summary["queries"].setdefault(qid,{})[arm] = {
            "status": j.get("status"),
            "target_video": target,
            "baseline_target_rank": br,
            "dense_target_rank": dr,
            "new_videos_top20": new_v20,
            "new_videos_top100": new_v100,
            "new_moments_top20_count": len(new_m20),
            "new_moments_top100_count": len(new_m100),
        }

        for vid in new_v20:
            review_rows.append({
                "query_id": qid,
                "status": j.get("status"),
                "arm": arm,
                "video_id": vid,
                "priority": "HIGH" if qid in {"r1q25","r3q29"} else "",
            })

    summary["arms"][arm] = stats

OUT_JSON.parent.mkdir(parents=True, exist_ok=True)

with OUT_JSON.open("w",encoding="utf-8") as f:
    json.dump(summary,f,ensure_ascii=False,indent=2)

with OUT_CSV.open("w",encoding="utf-8",newline="") as f:
    fields=["query_id","status","arm","video_id","priority"]
    w=csv.DictWriter(f,fieldnames=fields)
    w.writeheader()
    w.writerows(review_rows)

print("=== Gate B hard pool ===")
print("queries:", summary["n_hard_queries"])
print("statuses:", summary["statuses"])

for arm,x in summary["arms"].items():
    print(f"\n[{arm}]")
    for k,v in x.items():
        print(k,":",v)

print("\nPriority cases:")
for qid in ("r1q25","r3q29"):
    print("\n",qid)
    for arm in ("arm2","arm3"):
        x=summary["queries"][qid][arm]
        print(
            arm,
            "new_videos_top20=",x["new_videos_top20"],
            "new_videos_top100=",x["new_videos_top100"]
        )

print("\nwrote:",OUT_JSON)
print("wrote:",OUT_CSV)
