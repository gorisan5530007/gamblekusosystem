import pickle,numpy as np,collections
R=pickle.load(open("an6.pkl","rb")); VN={"02":"戸田","03":"江戸川","18":"徳山"}; X=collections.defaultdict(list)
for k,r in R.items():
    for l,m in r["m"].items():
        i=r["info"].get(l); 
        if m and i and i[0]: X[(k[:2],i[0])].append(m[0]); X[("全",i[0])].append(m[0]); X[("全勝" if i[2]==1 else "全他",i[0])].append(m[0])
for v in("02","03","18","全","全勝","全他"): print(VN.get(v,v)," ".join(f"{c}コース {np.median(X[(v,c)]):.1f}(平均{np.mean(X[(v,c)]):.1f}・{len(X[(v,c)])}艇)" if X[(v,c)] else f"{c}コース -" for c in range(1,7)))
