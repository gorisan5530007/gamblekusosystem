import cv2, numpy as np, glob, os, sys, pickle
import buoy3
SRC=open("buoy3.py").read().replace("if sc>.3:","if sc>-1.2:").replace("[:10]","[:30]").replace("a<35 or bh<8","a<25 or bh<7"); ns={"__name__":"x"}; exec(SRC,ns); cands=ns["cands"]
def patch(im,x,y,z):
    r=max(z*.8,9); cy=y-z*.5; M=np.float32([[32/(2*r),0,16-x*32/(2*r)],[0,32/(2*r),16-cy*32/(2*r)]]); p=cv2.warpAffine(im,M,(32,32),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE)
    hsv=cv2.cvtColor(p,cv2.COLOR_BGR2HSV).astype(float); H=hsv[...,0]*2; red=(((H<16)|(H>338))&(hsv[...,1]>100)).astype(float); wh=((hsv[...,1]<75)&(hsv[...,2]>155)).astype(float); b=lambda a:cv2.resize(a,(8,8),interpolation=cv2.INTER_AREA).ravel()
    g=cv2.cvtColor(p,cv2.COLOR_BGR2GRAY).astype(np.float32); gx=cv2.Sobel(g,5,1,0); gy=cv2.Sobel(g,5,0,1); m=np.hypot(gx,gy); a=(np.arctan2(gy,gx)%np.pi)/np.pi*6; hog=np.concatenate([cv2.resize(m*(a.astype(int)==k),(4,4),interpolation=cv2.INTER_AREA).ravel() for k in range(6)]); hog/=np.linalg.norm(hog)+1e-6
    return np.concatenate([b(red),b(wh),hog*3])
def dirs(v): return sorted(glob.glob(("data" if v=="18" else "d2")+f"/frames/20261213_{v}_*"))
def frames(d,a=113,b=131): return [f for f in sorted(glob.glob(d+"/*.jpg")) if a<=float(os.path.basename(f)[:-4])<=b]
CL=None
def ctrack(fr,cl,keep=False):
    C=[]
    for f in fr:
        im=cv2.imread(f); cs=cands(im)
        if cs: p=cl.predict_proba(np.array([patch(im,x,y,z) for _,x,y,z in cs]))[:,1]; cs=[(float(np.log((q+.01)/(1-q+.01)))/2.2-.4,x,y,z,q) for q,(_,x,y,z) in zip(p,cs) if q>.12]
        C.append(cs)
    ts=[float(os.path.basename(f)[:-4]) for f in fr]; best={}; bk={}
    for i,cs in enumerate(C):
        for j,(s,x,y,z,q) in enumerate(cs):
            b=(s,None,None)
            for g in(1,2,3):
                if i-g<0: continue
                for k,(s2,x2,y2,z2,_) in enumerate(C[i-g]):
                    p,v0=best[(i-g,k)]; v=np.array([(x-x2)/g,(y-y2)/g])
                    if np.hypot(*v)>200 or not .6<z/z2<1.65: continue
                    pen=np.hypot(*(v-v0))/70 if v0 is not None else np.hypot(*v)/300
                    if pen>1.8: continue
                    w=p+s-.7*pen-.3*(g-1)-abs(np.log(z/z2))
                    if w>b[0]: b=(w,(i-g,k),v)
            best[(i,j)]=(b[0],b[2]); bk[(i,j)]=b[1]
    if not best: return []
    e=max(best,key=lambda k:best[k][0]); P=[]
    while e: P.append(e); e=bk[e]
    return [(ts[i],)+C[i][j][1:] for i,j in P[::-1]]
if __name__=="__main__":
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline; from sklearn.preprocessing import StandardScaler
    good={"02_10":(0,999),"02_06":(116.2,999),"03_07":(0,999),"03_08":(0,999),"03_10":(0,999),"18_07":(0,999),"18_09":(0,999),"18_12":(0,999),"18_04":(125.4,999)}; bad=["02_01","02_02","02_03","02_04","02_05","02_08","02_09","02_11","02_12","03_01","03_02","03_03","03_05","03_06","18_02","18_03","18_05","18_06","18_08","18_10","18_11"]
    X,Y=[],[]
    for v in("02","03","18"):
        for d in dirs(v):
            k=d[-5:]; T=buoy3.track(frames(d)) if k in good or k in bad else []
            for t,x,y,z,s in T:
                im=cv2.imread(f"{d}/{t:07.2f}.jpg")
                if k in good and good[k][0]<=t: 
                    X.append(patch(im,x,y,z)); Y.append(1); 
                    for dz in(.85,1.18): X.append(patch(im,x+1,y,z*dz)); Y.append(1)
                    for _,x2,y2,z2 in cands(im):
                        if np.hypot(x2-x,y2-y)>z*1.5: X.append(patch(im,x2,y2,z2)); Y.append(0)
                elif k in bad: X.append(patch(im,x,y,z)); Y.append(0)
    print(sum(Y),len(Y)); cl=make_pipeline(StandardScaler(),LogisticRegression(C=.02,max_iter=3000,class_weight="balanced")).fit(np.array(X),Y); pickle.dump(cl,open("buoycl.pkl","wb"))
    for v in("02","03","18"):
        rows=[]
        for d in dirs(v):
            T=ctrack(frames(d),cl); print(d[-5:],len(T),(T[0][0],T[-1][0]) if T else None); ims=[]
            for k in(np.linspace(0,len(T)-1,min(7,len(T))) if T else []):
                t,x,y,z,q=T[int(k)]; im=cv2.imread(f"{d}/{t:07.2f}.jpg"); cv2.circle(im,(int(x),int(y-z/2)),int(z*1.3)+8,(0,255,0),4); cv2.putText(im,f"{d[-2:]} {t}",(10,80),0,1.8,(0,255,255),4); ims.append(cv2.resize(im,(300,169)))
            while len(ims)<7: ims.append(np.zeros((169,300,3),np.uint8))
            rows.append(np.hstack(ims))
        cv2.imwrite(f"b4_{v}.jpg",np.vstack(rows),[1,78])
