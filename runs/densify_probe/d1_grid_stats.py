import csv, glob, statistics, collections, json
files = sorted(glob.glob("data/map-keyframes-aic25-b1/map-keyframes/*.csv"))
gaps=[]; total_dur=0.0; nkf=0; fps_hist=collections.Counter()
per_video=[]
frame_gaps=[]
for f in files:
    rows=list(csv.DictReader(open(f)))
    if not rows: continue
    nkf+=len(rows)
    pts=[float(r["pts_time"]) for r in rows]
    fidx=[int(r["frame_idx"]) for r in rows]
    fps=float(rows[0]["fps"]); fps_hist[round(fps,2)]+=1
    dur=pts[-1]-pts[0]
    total_dur+=pts[-1]
    for a,b in zip(pts,pts[1:]): gaps.append(b-a)
    for a,b in zip(fidx,fidx[1:]): frame_gaps.append(b-a)
    per_video.append((f.split("\\")[-1].split("/")[-1][:-4], len(rows), pts[-1], fps))
gaps.sort(); frame_gaps.sort()
def pct(a,p): return a[min(len(a)-1,int(len(a)*p))]
print(f"videos={len(files)} keyframes={nkf}")
print(f"total_duration_s={total_dur:.0f}  ({total_dur/3600:.1f} h)")
print(f"mean kf/video={nkf/len(files):.1f}  mean dur/video={total_dur/len(files):.1f}s")
print(f"gap  s: mean={statistics.mean(gaps):.3f} median={statistics.median(gaps):.3f} p10={pct(gaps,0.10):.3f} p25={pct(gaps,.25):.3f} p75={pct(gaps,.75):.3f} p90={pct(gaps,.90):.3f} p95={pct(gaps,.95):.3f} p99={pct(gaps,.99):.3f} max={gaps[-1]:.2f}")
print(f"frac gaps > 1s: {sum(g>1.0 for g in gaps)/len(gaps):.4f}")
print(f"frac gaps > 2s: {sum(g>2.0 for g in gaps)/len(gaps):.4f}")
print(f"frac gaps > 3s: {sum(g>3.0 for g in gaps)/len(gaps):.4f}")
print(f"frac gaps > 5s: {sum(g>5.0 for g in gaps)/len(gaps):.4f}")
print(f"frac gaps >10s: {sum(g>10.0 for g in gaps)/len(gaps):.4f}")
print("time in gaps >2s (s):", sum(g for g in gaps if g>2.0))
print("time in gaps >5s (s):", sum(g for g in gaps if g>5.0))
print("fps hist:", fps_hist.most_common())
print("1fps frames est:", int(total_dur))
# distance from a random instant to nearest keyframe
half=[]
for g in gaps: half.append(g/2)
print(f"worst-case dist to nearest kf: median={statistics.median(half):.3f}s p90={pct(sorted(half),.9):.3f}s")
