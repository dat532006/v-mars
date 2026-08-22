import csv, glob, random, bisect
random.seed(1234)
vids=[]
for f in sorted(glob.glob("data/map-keyframes-aic25-b1/map-keyframes/*.csv")):
    rows=list(csv.DictReader(open(f)))
    if not rows: continue
    vids.append(([float(r["pts_time"]) for r in rows], rows[-1] and float(rows[-1]["pts_time"])))
tot=sum(v[1] for v in vids)
cum=[]; s=0
for v in vids:
    s+=v[1]; cum.append(s)
def rand_point():
    x=random.random()*tot
    i=bisect.bisect_left(cum,x)
    v=vids[i]
    base=cum[i]-v[1]
    return v[0], x-base
N=200000
print(f"{'window':>10} {'BTC grid':>10} {'+1fps union':>12} {'1fps only':>10}")
for W in [0.4,1,2,3,4,5,8,10,20,60,300]:
    hitB=hit1=hitU=0
    for _ in range(N):
        pts,t=rand_point()
        a=t; b=t+W
        j=bisect.bisect_left(pts,a)
        okB = j<len(pts) and pts[j]<=b
        # 1fps grid = integer seconds 0,1,2,...
        import math
        ok1 = math.floor(b) >= math.ceil(a)
        hitB+=okB; hit1+=ok1; hitU+= (okB or ok1)
    print(f"{W:>10} {hitB/N:>10.4f} {hitU/N:>12.4f} {hit1/N:>10.4f}")
