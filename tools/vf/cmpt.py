import json,numpy as np,sys
for fn in sys.argv[1:]:
    R=[json.loads(l) for l in open(fn)]; print(fn,len(R)); 
    for nm,f in(("全",lambda r:1),("逃げ",lambda r:next(x["c"] for x in r["R"] if str(x["b"])==r["o"][0])==1)):
        S=[r for r in R if f(r)]; o=[]
        for c in range(1,7):
            x=[q["x"]/3 for r in S for q in r["R"] if q["c"]==c and q["x"] is not None]; t=[q["t"]-min(z["t"] for z in r["R"] if z["t"]) for r in S for q in r["R"] if q["c"]==c and q["t"]]; o.append(f"{c}:{np.median(x):.1f}[{np.percentile(x,25):.1f}-{np.percentile(x,75):.1f}] +{np.median(t):.2f}秒")
        print(nm,len(S)," ".join(o))
