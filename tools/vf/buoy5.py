import pickle,cv2,numpy as np
from buoy4 import *
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline; from sklearn.preprocessing import StandardScaler
if __name__=="__main__":
    cl=pickle.load(open("buoycl.pkl","rb")); BADT={"18_02","02_12"}
    for it in range(3):
        X,Y=[],[]
        for v in("02","03","18"):
            for d in dirs(v):
                fr=frames(d); T=[] if it==0 and d[-5:] in BADT else ctrack(fr,cl); P={t:(x,y,z) for t,x,y,z,q in T} if len(T)>=2 else {}
                t0,t1=(min(P),max(P)) if P else (0,0)
                for f in fr[::2]:
                    t=float(os.path.basename(f)[:-4])
                    if P and (t0-2<=t<t0 or t1<t<=t1+1.5): continue
                    if P and t0<=t<=t1 and t not in P: continue
                    im=cv2.imread(f); c=P.get(t)
                    if c:
                        for dz in(1,.85,1.18): X.append(patch(im,c[0],c[1],c[2]*dz)); Y.append(1)
                    for _,x2,y2,z2 in cands(im)[:12]:
                        if c and np.hypot(x2-c[0],y2-c[1])<=c[2]*1.5: continue
                        if not P and not d[-5:] in BADT: continue
                        X.append(patch(im,x2,y2,z2)); Y.append(0)
        cl=make_pipeline(StandardScaler(),LogisticRegression(C=.02,max_iter=3000,class_weight="balanced")).fit(np.array(X),Y); print("回",it,sum(Y),len(Y),flush=True)
    pickle.dump(cl,open("buoycl.pkl","wb")); rows=[]; R={}
    for v in("02","03","18"):
        for d in dirs(v):
            T=ctrack(frames(d),cl); R[d[-5:]]=T; print(d[-5:],len(T),(T[0][0],T[-1][0]) if T else None,flush=True); ims=[]
            for k in(np.linspace(0,len(T)-1,min(6,len(T))) if T else []):
                t,x,y,z,q=T[int(k)]; im=cv2.imread(f"{d}/{t:07.2f}.jpg"); cv2.circle(im,(int(x),int(y-z/2)),int(z*1.3)+8,(0,255,0),4); cv2.putText(im,f"{d[-5:]} {t}",(10,110),0,1.8,(0,255,255),4); ims.append(cv2.resize(im,(230,129)))
            while len(ims)<6: ims.append(np.zeros((129,230,3),np.uint8))
            rows.append(np.hstack(ims))
    pickle.dump(R,open("btrack.pkl","wb")); cv2.imwrite("b5.jpg",np.hstack([np.vstack(rows[i:i+12]) for i in(0,12,24)][:2]),[1,80]); cv2.imwrite("b5b.jpg",np.vstack(rows[24:]),[1,80])
