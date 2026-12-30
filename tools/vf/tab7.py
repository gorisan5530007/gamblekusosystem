import pickle,numpy as np,collections,sys,sqlite3
from an7 import cross
R=pickle.load(open(sys.argv[1] if len(sys.argv)>1 else "an7.pkl","rb")); c=sqlite3.connect('/home/claude/gb/m.db'); VN={2:"戸田",3:"江戸川",8:"常滑",14:"鳴門",16:"児島",17:"宮島",18:"徳山"}
X=collections.defaultdict(list); n=tot=0; ROW=[]
for k,r in R.items():
    if len(k)==5: d="2026-12-13"; v,rn=int(k[:2]),int(k[3:])
    else: d=f"{k[:4]}-{k[4:6]}-{k[6:8]}"; v,rn=int(k[9:11]),int(k[12:])
    info={l:(co,rk) for l,co,rk in c.execute("select lane,course,rank from results where race_date=? and venue_code=? and race_no=?",(d,v,rn))}; km=c.execute("select kimarite from races where race_date=? and venue_code=? and race_no=?",(d,v,rn)).fetchone(); C={l:cross(p) for l,p in r["T"].items()}; tot+=6
    got=[q[1] for q in C.values() if q]; t0=min(got) if got else 0
    for l,q in C.items():
        i=info.get(l)
        if q and i and i[0]: n+=1; ROW.append((k,v,l,i[0],i[1],km and km[0],q[0],q[1]-t0)); X[(VN.get(v,v),i[0])].append(q[0]); X[("全",i[0])].append(q[0]); X[(km and km[0],i[0])].append(q[0]); X[("1着" if i[1]==1 else "ほか",i[0])].append(q[0])
print("測れた",n,"/",tot)
for v in dict.fromkeys(a for a,_ in X): print(v," ".join(f"{q}:{np.median(X[(v,q)]):.1f}({len(X[(v,q)])})" if X[(v,q)] else f"{q}:-" for q in range(1,7)))
pickle.dump(ROW,open("rows7.pkl","wb"))
A=ROW; rng=np.random.default_rng(0)
print("コース 中央値(90%の幅) 1コースが勝ったとき / ほか")
for q in range(1,7):
    a=np.array([r[6] for r in A if r[3]==q]); ks=[r[0] for r in A if r[3]==q]; b=[np.median(rng.choice(a,len(a))) for _ in range(2000)]
    w={r[0] for r in A if r[5]=="逃げ"}; e=[r[6] for r in A if r[3]==q and r[0] in w]; o=[r[6] for r in A if r[3]==q and r[0] not in w]
    print(q,len(a),round(np.median(a),2),np.percentile(b,[5,95]).round(2),"四分位",np.percentile(a,[25,75]).round(1),"逃げ",round(np.median(e),1),len(e),"ほか",round(np.median(o),1),len(o),"時差",round(np.median([r[7] for r in A if r[3]==q]),2))
