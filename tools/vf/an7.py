# 番号ごとに、色と動きの両方でいちばん自然な道すじを選ぶ(6艇ぶんを、取り合いの値段を付けながら同時に)
import pickle,glob,numpy as np,cv2
from colcl import feat,img
from an3 import meas,c,COL
ET=None; CACHE={}
P=dict(off=3.4,gap=.9,mot=.4,cap=4.0,skip=8,p0=.9,jump=15.0,lam=.25,it=40)
def cand(F,k):
    if k in CACHE: return CACHE[k]
    FR=[]; Z=np.array([f[1][2] for f in F]); TT=np.array([f[0] for f in F])
    for t,(x,y,z),bx in F:
        z=float(np.exp(np.average(np.log(Z),weights=np.exp(-((TT-t)/.4)**2)*np.where(np.abs(np.log(Z/np.median(Z[np.abs(TT-t)<=.8])))<.3,1,.05))))
        W=[b["b"][2]-b["b"][0] for b in bx]; L=np.median(sorted(W)[-5:]) if W else 1; o=[]
        for b in sorted(bx,key=lambda b:-b["c"]):
            q=b["b"]; w,h=q[2]-q[0],q[3]-q[1]; cx,cy=(q[0]+q[2])/2,(q[1]+q[3])/2
            if w<12 or w>5*h or w>L*3.2: continue
            if abs(cx-x)<z*.85 and abs(cy-(y-z/2))<z*.85 and w<z*1.7: continue
            o.append(dict(b=q,p=np.array([cx-x,q[3]-h*.25-y])/(4*z)))
        if o:
            im=img(k,t); X=np.array([feat(im,e["b"]) for e in o])
            for e,f in zip(o,X): e["f"]=f
        FR.append((t,o))
    CACHE[k]=FR; return FR
def solve(F,k):
    FR=cand(F,k); n=len(FR); A=[e for _,o in FR for e in o]
    if not A: return {l:[] for l in range(1,7)},FR,[{} for _ in FR]
    for e,p in zip(A,ET.predict_proba(np.array([e["f"] for e in A]))): e["pp"]=p; e["cost"]=-np.log(np.maximum(p[1:],.015))
    m=len(A); ti=np.array([i for i,(_,o) in enumerate(FR) for _ in o]); jj=np.array([j for _,o in FR for j in range(len(o))]); tt=np.array([FR[i][0] for i in ti]); pos=np.array([e["p"] for e in A]); em=np.array([e["cost"] for e in A])-P["off"]; em[np.array([e["pp"][0] for e in A])>P["p0"]]+=3
    # 移動の費用
    dt=tt[:,None]-tt[None]; di=ti[:,None]-ti[None]; D=np.linalg.norm(pos[:,None]-pos[None],axis=2); v=D/np.maximum(dt,1e-3)
    ok=(di>0)&(di<=P["skip"])&(v<P["jump"]); C=np.where(ok,P["mot"]*D+P["gap"]*(di-1)*.4,np.inf)
    # 同じ艇の箱が重なっている組: 同時に使えない
    B=np.array([e["b"] for e in A]); ia=np.maximum(0,np.minimum(B[:,None,2],B[None,:,2])-np.maximum(B[:,None,0],B[None,:,0]))*np.maximum(0,np.minimum(B[:,None,3],B[None,:,3])-np.maximum(B[:,None,1],B[None,:,1])); ar=(B[:,2]-B[:,0])*(B[:,3]-B[:,1]); ov=(ia>.55*np.minimum(ar[:,None],ar[None]))&(di==0)
    price=np.zeros((m,6)); 
    def path(l,pen):
        s=np.zeros(m); bk=-np.ones(m,int); e0=em[:,l]+pen
        for a in range(m):
            q=s+C[a]; b=int(q.argmin()); 
            if q[b]<P["cap"]: s[a]=q[b]+e0[a]; bk[a]=b
            else: s[a]=P["cap"]+e0[a]       # 途中で切れて新しく始める(前の道は捨てずに続ける)
            # 前の道の続きとして(大きく飛んだ)つなぐ
            pr=np.nonzero(ti<ti[a])[0]
            if len(pr):
                b2=pr[s[pr].argmin()]
                if s[b2]+P["cap"]+e0[a]<s[a]: s[a]=s[b2]+P["cap"]+e0[a]; bk[a]=b2
        a=int(s.argmin()); 
        if s[a]>=0: return []
        r=[]
        while a>=0: r.append(a); a=bk[a]
        return r[::-1]
    use={}
    for l in range(6): use[l]=path(l,np.zeros(m))
    for it in range(P["it"]):
        ch=False
        for l in range(6):
            occ=np.zeros(m)
            for q in range(6):
                if q!=l:
                    for a in use[q]: occ+=ov[a]
            occ=np.minimum(occ,1)
            nw=path(l,P["lam"]*(it+1)*occ)
            if nw!=use[l]: use[l]=nw; ch=True
        if not ch and it>8: break
    lab=[{} for _ in FR]; own={}
    for l in range(6):
        for a in use[l]:
            c0=[(q,b) for (q,b) in own.items() if ov[a,q]]
            if c0 and em[c0[0][0],c0[0][1]]<=em[a,l]: continue
            for q,b in c0: own.pop(q); lab[ti[q]].pop(b+1,None)
            own[a]=l; lab[ti[a]][l+1]=int(jj[a])
    T={l:[(FR[i][0],*FR[i][1][lab[i][l]]["p"]) for i in range(n) if l in lab[i]] for l in range(1,7)}
    for l in T:
        Q=T[l]; ok=[]
        for p in Q:
            nb=[q for q in Q if q is not p and abs(q[0]-p[0])<=.8]
            if nb and np.median([np.hypot(q[1]-p[1],q[2]-p[2])/abs(q[0]-p[0]) for q in nb])<6: ok.append(p)
        T[l]=ok
    return T,FR,lab

def cross(p):
    """ブイの真横(右の延長線)を通った瞬間: 艇長で何艇ぶん外か、いつか。写っていなければNone"""
    out=[]
    for a,b in zip(p,p[1:]):
        if a[2]>=0>b[2] and b[0]-a[0]<=1.01:
            u=a[2]/(a[2]-b[2]); x=a[1]+u*(b[1]-a[1]); t=a[0]+u*(b[0]-a[0])
            if x>-.15: out.append((x,t))
    return out[-1] if out else None
