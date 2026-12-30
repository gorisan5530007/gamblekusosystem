import json,sys,sqlite3,glob,numpy as np
c=sqlite3.connect('/home/claude/gb/m.db'); pay={}
for a,b,r,cb,am in c.execute("select race_date,venue_code,race_no,combination,amount from payouts where race_date>='2026-11-01' and bet_type='３連単'"): pay.setdefault((a,b,r),{})[cb]=am
base={tuple(r["k"]):r["o"] for f in("o0.jsonl","o1.jsonl") for r in map(json.loads,open(f)) if len(r["o"])==6}
RK={}
for a,b,r,l,x in c.execute("select race_date,venue_code,race_no,lane,rank from results where race_date>='2026-11-01'"): RK.setdefault((a,b,r),{})[l]=x
N={fn:{tuple(r["k"]):r["o"] for r in map(json.loads,open(fn)) if len(r["o"])==6} for fn in sys.argv[1:]}
K=[k for k in base if k in pay and k in RK and all(k in d for d in N.values())]; print("同じレース",len(K))
F=lambda a,b,e:[(x,y,z) for x in range(a) for y in range(b) for z in range(e) if len({x,y,z})==3]
def st(D):
    o=[]; v={}
    for nm,S in(("2-3-5",F(2,3,5)),("2-4-4",F(2,4,4))):
        r=np.array([sum(pay[k].get(f"{D[k][x]}-{D[k][y]}-{D[k][z]}",0) for x,y,z in S) for k in K])/100; v[nm]=r; o.append(f"{nm} 的中{(r>0).mean():.1%} 回収{r.mean()/12:.1%}")
    t1=np.mean([RK[k].get(int(D[k][0]))==1 for k in K]); s3=np.mean([len({int(q) for q in D[k][:3]}&{l for l,x in RK[k].items() if x in(1,2,3)}) for k in K]); sp=np.mean([np.corrcoef([D[k].index(str(l)) for l in RK[k]],[x if x else 6 for x in RK[k].values()])[0,1] for k in K if len(RK[k])==6])
    print(" ".join(o),f"1着{t1:.1%} 3着内の一致{s3:.3f}艇 順位の相関{sp:.3f}"); return v
B=st(base); print("↑今")
for fn,D in N.items():
    print(fn,end=" "); v=st(D); d=(v["2-3-5"]-B["2-3-5"])/12; h=(v["2-3-5"]>0).astype(int)-(B["2-3-5"]>0); print("   差(2-3-5) 回収",f"{d.mean():+.1%}±{d.std()/len(d)**.5*1.65:.1%} 的中{h.mean():+.1%}±{h.std()/len(h)**.5*1.65:.1%}")
