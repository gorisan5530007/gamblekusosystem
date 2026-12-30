# 新しい会場の手本用: 会場ごとに同じ数、色の判定がはっきりしない箱を多めに
import pickle,glob,cv2,numpy as np,random,ev
from colcl import feat,img
random.seed(5); m=ev.ExtraTreesClassifier(400,min_samples_leaf=2,class_weight="balanced",random_state=0,n_jobs=1).fit(np.r_[ev.X,ev.Xf],np.r_[ev.Y,ev.Y])
by={}
for f in sorted(glob.glob("det3_2*.pkl")):
    k=f[5:-4]
    for t,(x,y,z),bx in pickle.load(open(f,"rb")):
        for b in bx:
            q=b["b"]; w=q[2]-q[0]
            if w>2*z and w<8*z and w>24: by.setdefault(k[:11],[]).append((k,t,q))
S=[]
for v,B in by.items():
    random.shuffle(B); n=54 if v[-2:]!="18" else 24; A=B[:n*5]; P=m.predict_proba(np.array([feat(img(k,t),q) for k,t,q in A])); c=np.sort(P,1); o=np.argsort(c[:,-1]-c[:,-2]); S+= [A[i] for i in list(o[:n*2//3])+random.sample(list(o[n*2//3:]),n-n*2//3)]
random.shuffle(S); pickle.dump(S,open("lab_s2.pkl","wb")); print(len(S),{v:len(b) for v,b in by.items()})
T=[]
for i,(k,t,q) in enumerate(S):
    im=img(k,t); cx,cy=(q[0]+q[2])/2,(q[1]+q[3])/2; r=max(q[2]-q[0],q[3]-q[1])*.55+3; M=np.float32([[130/(2*r),0,65-cx*130/r],[0,130/(2*r),65-cy*130/r]]); M=np.float32([[65/r,0,65-cx*65/r],[0,65/r,65-cy*65/r]]); a=cv2.warpAffine(im,M,(130,130),flags=cv2.INTER_AREA); cv2.putText(a,str(i),(2,14),0,.5,(0,0,0),3); cv2.putText(a,str(i),(2,14),0,.5,(255,0,255),1); T.append(cv2.copyMakeBorder(a,1,1,1,1,cv2.BORDER_CONSTANT))
while len(T)%14: T.append(np.zeros((132,132,3),np.uint8))
n=len(T)//14; R=[np.hstack(T[r*14:r*14+14]) for r in range(n)]; h=(n+1)//2
cv2.imwrite("cq0.jpg",np.vstack(R[:h]),[1,93]); cv2.imwrite("cq1.jpg",np.vstack(R[h:]),[1,93])
