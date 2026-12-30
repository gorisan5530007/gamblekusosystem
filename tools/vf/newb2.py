# 新しい会場でブイを学び直す: 目で確かめて間違っていたレースは、その場所を「ブイではない」に使う
import pickle,cv2,numpy as np,glob,os,sys
from multiprocessing import Pool
cv2.setNumThreads(1)
from buoy4 import *
BAD={"20261212_18_12","20261213_17_05","20261213_17_08","20261213_17_09"}
def data(a):
    d,T,bad=a; X,Y=[],[]; P={t:(x,y,z) for t,x,y,z,q in T}
    if not P: return X,Y
    t0,t1=min(P),max(P)
    for f in frames(d,114,133):
        t=float(os.path.basename(f)[:-4]); c=P.get(t)
        if t0-3<=t<t0 or t1<t<=t1+2: continue
        if t0<=t<=t1 and not c: continue
        if not c and int(t*4)%4: continue
        im=cv2.imread(f)
        if c and not bad:
            for dz in(1,.85,1.18): X.append(patch(im,c[0],c[1],c[2]*dz)); Y.append(1)
        elif c: X.append(patch(im,*c)); Y.append(0)
        if bad: continue
        for _,x2,y2,z2 in cands(im)[:10]:
            if c and np.hypot(x2-c[0],y2-c[1])<=c[2]*1.5: continue
            X.append(patch(im,x2,y2,z2)); Y.append(0)
    return X,Y
if __name__=="__main__":
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline; from sklearn.preprocessing import StandardScaler
    R=pickle.load(open("nb.pkl","rb")); O=pickle.load(open("btrack.pkl","rb"))
    J=[(f"d3/frames/{k}",T,k in BAD) for k,T in R.items()]+[(d,O[d[-5:]],False) for v in("02","03","18") for d in dirs(v)]
    with Pool(2) as p: Q=p.map(data,J,chunksize=4)
    X=np.array([x for a,_ in Q for x in a]); Y=np.array([y for _,b in Q for y in b]); print(len(Y),Y.sum())
    pickle.dump(make_pipeline(StandardScaler(),LogisticRegression(C=.02,max_iter=3000,class_weight="balanced")).fit(X,Y),open("buoycl2.pkl","wb"))
