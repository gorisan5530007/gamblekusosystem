import pickle,glob,numpy as np,sqlite3,cv2,sys
from scipy.optimize import linear_sum_assignment
import rulecol
c=sqlite3.connect('/home/claude/gb/m.db'); COL={1:(255,255,255),2:(60,60,60),3:(0,0,255),4:(255,120,0),5:(0,255,255),6:(0,200,0)}
def solve(F):
    FR=[]
    for t,(x,y,z),bx in F:
        L=np.median([b["b"][2]-b["b"][0] for b in bx]) if bx else 1; o=[]
        for b in bx:
            q=b["b"]; w,h=q[2]-q[0],q[3]-q[1]
            if w<14 or w>5*h or w>L*2.6: continue
            l=max(w,h*1.3,L*.75); o.append(dict(b=q,p=np.array([(q[0]+q[2])/2-x,q[3]-h*.25-y])/L,cost=rulecol.rcost(b["rv"])))
        FR.append((t,o))
    lab=[{} for _ in FR]
    for it in range(7):
        new=[]
        for i,(t,o) in enumerate(FR):
            if not o: new.append({}); continue
            C=np.array([b["cost"]*1.0 for b in o]); 
            if it:
                for l in range(1,7):
                    nb=[(FR[j][0],FR[j][1][lab[j][l]]["p"]) for j in range(max(0,i-3),min(len(FR),i+4)) if j!=i and l in lab[j]]
                    if len(nb)>=2:
                        tt=np.array([a for a,_ in nb]); pp=np.array([b for _,b in nb]); A=np.stack([np.ones(len(tt)),tt-t],1); pred=np.median(pp,0) if len(nb)<3 else np.linalg.lstsq(A,pp,rcond=None)[0][0]
                        for k,b in enumerate(o): C[k,l-1]+=min(np.linalg.norm(b["p"]-pred),4)*(.25+.15*it)
            ri,ci=linear_sum_assignment(C); new.append({j+1:i2 for i2,j in zip(ri,ci)})
        lab=new
    T={l:[(FR[i][0],*FR[i][1][lab[i][l]]["p"]) for i in range(len(FR)) if l in lab[i]] for l in range(1,7)}
    for l in T:
        ok=[]
        for p in T[l]:
            nb=[q for q in T[l] if q is not p and abs(q[0]-p[0])<=.55]
            if nb and np.median([np.hypot(q[1]-p[1],q[2]-p[2])/abs(q[0]-p[0]) for q in nb])<9: ok.append(p)
        T[l]=ok
    return T,FR,lab
def meas(pts):
    if len(pts)<4: return None
    # 最接近: 折れ線とブイ(0,0)の距離
    best=(9e9,0,0)
    for a,b in zip(pts,pts[1:]):
        if b[0]-a[0]>.8: continue
        A,B=np.array(a[1:]),np.array(b[1:]); u=np.clip(-A@(B-A)/max((B-A)@(B-A),1e-9),0,1); q=A+u*(B-A); dd=np.hypot(*q)
        if dd<best[0]: best=(dd,a[0]+u*(b[0]-a[0]),q[1])
    if best[1]<=pts[0][0]+.1 or best[1]>=pts[-1][0]-.1: return None   # 端で一番近い=最接近が映っていない
    return best
if __name__=="__main__":
    RES={}
    for f in sorted(glob.glob("det3_*.pkl")):
        k=f[5:10]; F=pickle.load(open(f,"rb")); T,FR,lab=solve(F); v,r=int(k[:2]),int(k[3:]); info={l:(co,st,rk) for l,co,st,rk in c.execute("select lane,course,st,rank from results where race_date='2026-12-13' and venue_code=? and race_no=?",(v,r))}; km=c.execute("select kimarite from races where race_date='2026-12-13' and venue_code=? and race_no=?",(v,r)).fetchone()
        RES[k]=dict(m={l:meas(T[l]) for l in T},info=info,km=km and km[0],T=T,FR=FR,lab=lab)
        t0=min([x[1] for x in RES[k]["m"].values() if x] or [0]); print(k,km," ".join(f"{l}:{x[0]:.1f}艇身+{x[1]-t0:.1f}({info.get(l,('?',0,'?'))[2]}着)" if x else f"{l}:-" for l,x in RES[k]["m"].items()))
    pickle.dump(RES,open("an3.pkl","wb"))
    tiles=[]
    for k in("02_06","02_10","03_07","03_10","18_07","18_09"):
        d=("data" if k[:2]=="18" else "d2")+f"/frames/20261213_{k}"; FR,lab=RES[k]["FR"],RES[k]["lab"]; n=len(FR); row=[]
        for i in np.linspace(n*.25,n*.8,4).astype(int):
            t=FR[i][0]; im=cv2.imread(f"{d}/{t:07.2f}.jpg")
            for l,j in lab[i].items():
                b=[int(q) for q in FR[i][1][j]["b"]]; cv2.rectangle(im,b[:2],b[2:],COL[l],3); cv2.putText(im,str(l),(b[0],b[1]-6),0,1.6,(0,0,0),8); cv2.putText(im,str(l),(b[0],b[1]-6),0,1.6,COL[l],3)
            row.append(cv2.resize(im,(640,360)))
        tiles.append(np.hstack(row))
    cv2.imwrite("an3.jpg",np.vstack(tiles),[1,80])
