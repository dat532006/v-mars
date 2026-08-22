import json, numpy as np
CORP="data/aic_corpus"
rows=[json.loads(l) for l in open(f"{CORP}/rows.jsonl",encoding="utf-8")]
F=np.load(f"{CORP}/features.npy", mmap_mode="r")
CH=20000; cos=[]; gap=[]
for s in range(0,len(rows),CH):
    blk=np.array(F[s:s+CH],dtype=np.float32,copy=True)
    blk/= (np.linalg.norm(blk,axis=1,keepdims=True)+1e-12)
    for i in range(blk.shape[0]):
        g=s+i
        if g==0: continue
        r,p=rows[g],rows[g-1]
        if r["video_id"]!=p["video_id"]: continue
        d=r["pts_time"]-p["pts_time"]
        if d<=0: continue
        if i:
            pv=blk[i-1]
        else:
            pv=np.array(F[g-1],dtype=np.float32,copy=True); pv=pv/(np.linalg.norm(pv)+1e-12)
        cos.append(float(blk[i]@pv)); gap.append(d)
cos=np.array(cos); gap=np.array(gap)
tot_t=gap.sum()
print("total inter-keyframe time %.0f s (%.1f h)"%(tot_t,tot_t/3600))
edges=[0,1,2,3,4,5,6,7,8.01]
add=np.floor(gap).astype(int)
print(f"{'gap (s)':>10}{'%pairs':>8}{'%TIME':>8}{'med cos':>9}{'1fps adds':>11}{'% of adds':>10}")
for a,b in zip(edges,edges[1:]):
    m=(gap>=a)&(gap<b)
    if not m.sum(): continue
    print(f"{f'{a}-{b}':>10}{m.mean():>8.1%}{gap[m].sum()/tot_t:>8.1%}{np.median(cos[m]):>9.3f}{add[m].sum():>11}{add[m].sum()/add.sum():>10.1%}")
print("\nblanket 1 fps inserts", add.sum(), "frames inside gaps")
for th in (0.95,0.90,0.85,0.80):
    m=cos<th
    print("  gate adjacent-cos < %.2f: %5.1f%% of gaps, inserts %7d (%.1f%% of blanket), covers %.1f%% of time"
          %(th,100*m.mean(),add[m].sum(),100*add[m].sum()/add.sum(),100*gap[m].sum()/tot_t))
