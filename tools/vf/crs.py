import sys,json,sqlite3,numpy as np
c=sqlite3.connect('/home/claude/gb/m.db'); RK={}
for a,b,r,l,x,co in c.execute("select race_date,venue_code,race_no,lane,rank,course from results where race_date>='2026-11-01'"): RK.setdefault((a,b,r),{})[l]=(x,co)
base={tuple(r["k"]):r["o"] for f in("o0.jsonl","o1.jsonl") for r in map(json.loads,open(f)) if len(r["o"])==6}; b1={tuple(r["k"]):r for r in map(json.loads,open(sys.argv[1]))}
K=[k for k in b1 if k in base and k in RK]
for nm,f in(("実際",None),("今",lambda k:base[k]),("新",lambda k:b1[k]["o"])):
    M=np.zeros((6,6)); n=0
    for k in K:
        C={x["b"]:x["c"] for x in b1[k]["R"]}
        if f: 
            for i,ch in enumerate(f(k)): M[C[int(ch)]-1,i]+=1
        else:
            for l,(x,co) in RK[k].items():
                if x and x<=6 and l in C: M[C[l]-1,x-1]+=1
        n+=1
    print(nm,"コース別 1着/2着/3着/3着内%"); 
    for q in range(6): print("  ",q+1,(M[q,:3]/n*100).round(1),round(M[q,:3].sum()/n*100,1),"平均着",round((M[q]*np.arange(1,7)).sum()/M[q].sum(),2))
