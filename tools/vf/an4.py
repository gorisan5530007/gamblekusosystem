import pickle,glob,numpy as np,cv2,sys
from scipy.optimize import linear_sum_assignment,milp,LinearConstraint,Bounds
import rulecol
from an3 import meas,c,COL
def clean(F):
    FR=[]
    for t,(x,y,z),bx in F:
        W=[b["b"][2]-b["b"][0] for b in bx]; L=np.median(sorted(W)[-5:]) if W else 1; o=[]
        for b in sorted(bx,key=lambda b:-(b["b"][2]-b["b"][0])*(b["b"][3]-b["b"][1])):
            q=b["b"]; w,h=q[2]-q[0],q[3]-q[1]; cx,cy=(q[0]+q[2])/2,(q[1]+q[3])/2
            if w<12 or w>5*h or w>L*2.3: continue
            if abs(cx-x)<z*.8 and abs(cy-(y-z/2))<z*.8 and w<z*1.7: continue
            dup=None
            for e in o:
                g=e["b"]; ia=max(0,min(q[2],g[2])-max(q[0],g[0]))*max(0,min(q[3],g[3])-max(q[1],g[1]))
                if ia>.55*w*h: dup=e; break
            if dup is not None:
                if b["rv"] is not None: dup["rs"].append(b["rv"])
                continue
            o.append(dict(b=q,p=np.array([cx-x,q[3]-h*.25-y])/L,rs=[b["rv"]] if b["rv"] is not None else []))
        for e in o: e["cost"]=np.mean([rulecol.rcost(r) for r in e["rs"]],0) if e["rs"] else np.zeros(6); e["cost"]=e["cost"]-e["cost"].min(); e["cost"]=np.minimum(e["cost"],5)
        FR.append((t,o))
    return FR
def solve(F):
    FR=clean(F); TR=[]; live=[]
    for i,(t,o) in enumerate(FR):
        live=[a for a in live if i-a[-1][0]<=3]
        if live and o:
            C=np.full((len(live),len(o)),9.)
            for a,tr in enumerate(live):
                k,j=tr[-1]; p=FR[k][1][j]["p"]; dt=t-FR[k][0]; v=np.zeros(2)
                pr=[(kk,jj) for kk,jj in tr[-4:-1] if FR[k][0]-FR[kk][0]<=.8]
                if pr: kk,jj=pr[0]; v=(p-FR[kk][1][jj]["p"])/(FR[k][0]-FR[kk][0])
                for b,e in enumerate(o):
                    dd=np.linalg.norm(e["p"]-(p+v*dt)); cd=np.abs(np.mean([FR[x][1][y]["cost"] for x,y in tr[-5:]],0)-e["cost"]).mean()
                    if dd<(.75 if pr else 1.3)*(1+.4*(i-k-1)): C[a,b]=dd+.25*cd
            ri,ci=linear_sum_assignment(C); used=set()
            for a,b in zip(ri,ci):
                if C[a,b]<8: live[a].append((i,b)); used.add(b)
        else: used=set()
        for b in range(len(o)):
            if b not in used: n=[(i,b)]; TR.append(n); live.append(n)
    TR=[x for x in TR if len(x)>=2]; n=len(TR); lab=[{} for _ in FR]
    if n:
        cst=np.array([sum(FR[i][1][j]["cost"] for i,j in x) for x in TR]); w=np.array([len(x) for x in TR])[:,None]; obj=(cst-3.2*w).ravel(); A=[]
        for a in range(n): r=np.zeros((n,6)); r[a]=1; A.append(r.ravel())
        for i in range(len(FR)):
            S=[a for a in range(n) if TR[a][0][0]<=i<=TR[a][-1][0]]
            for l in range(6): r=np.zeros((n,6)); r[S,l]=1; A.append(r.ravel())
        s=milp(obj,constraints=LinearConstraint(np.array(A),-np.inf,1),integrality=np.ones(n*6),bounds=Bounds(0,1)); X=s.x.reshape(n,6)>.5
        for a in range(n):
            for l in np.nonzero(X[a])[0]:
                for i,j in TR[a]: lab[i][l+1]=j
    T={l:[(FR[i][0],*FR[i][1][lab[i][l]]["p"]) for i in range(len(FR)) if l in lab[i]] for l in range(1,7)}
    return T,FR,lab
if __name__=="__main__":
    RES={}; got=0
    for f in sorted(glob.glob("det3_*.pkl")):
        k=f[5:10]; T,FR,lab=solve(pickle.load(open(f,"rb"))); v,r=int(k[:2]),int(k[3:]); info={l:(co,st,rk) for l,co,st,rk in c.execute("select lane,course,st,rank from results where race_date='2026-12-13' and venue_code=? and race_no=?",(v,r))}; km=c.execute("select kimarite from races where race_date='2026-12-13' and venue_code=? and race_no=?",(v,r)).fetchone()
        m={l:meas(T[l]) for l in T}; got+=sum(x is not None for x in m.values()); RES[k]=dict(m=m,info=info,km=km and km[0],T=T,FR=FR,lab=lab); t0=min([x[1] for x in m.values() if x] or [0])
        print(k,RES[k]["km"]," ".join(f"{l}:{x[0]:.1f}/+{x[1]-t0:.1f}({info.get(l,('?',0,'?'))[2]})" if x else f"{l}:-({len(T[l])})" for l,x in m.items()))
    print("取れた",got,"/",36*6); pickle.dump(RES,open("an4.pkl","wb"))
    for nm,ks in(("an4a",("02_04","02_05","02_10","03_06","03_07","03_10")),("an4b",("18_04","18_05","18_07","18_09","18_10","18_12"))):
        tiles=[]
        for k in ks:
            d=("data" if k[:2]=="18" else "d2")+f"/frames/20261213_{k}"; FR,lab=RES[k]["FR"],RES[k]["lab"]; n=len(FR); row=[]
            for i in np.linspace(n*.2,n*.85,4).astype(int):
                t=FR[i][0]; im=cv2.imread(f"{d}/{t:07.2f}.jpg")
                for l,j in lab[i].items():
                    b=[int(q) for q in FR[i][1][j]["b"]]; cv2.rectangle(im,b[:2],b[2:],COL[l],3); cv2.putText(im,str(l),(b[0],b[1]-6),0,1.6,(0,0,0),8); cv2.putText(im,str(l),(b[0],b[1]-6),0,1.6,COL[l],3)
                row.append(cv2.resize(im,(560,315)))
            tiles.append(np.hstack(row))
        cv2.imwrite(nm+".jpg",np.vstack(tiles),[1,80])
