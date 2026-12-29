import pickle,glob,cv2,numpy as np,random
random.seed(3); B=[]
for f in sorted(glob.glob("det3_*.pkl")):
    k=f[5:10]
    for t,(x,y,z),bx in pickle.load(open(f,"rb")):
        W=sorted(b["b"][2]-b["b"][0] for b in bx)[-5:]; L=np.median(W) if W else 1
        for b in bx:
            q=b["b"]; w=q[2]-q[0]
            if w>.55*L and w<L*2: B.append((k,t,q))
random.shuffle(B); S=B[:320]; pickle.dump(S,open("lab_s.pkl","wb"))
for n in(0,1):
    T=[]
    for i,(k,t,q) in enumerate(S[n*160:(n+1)*160]):
        im=cv2.imread(("data" if k[:2]=="18" else "d2")+f"/frames/20261213_{k}/{t:07.2f}.jpg"); cx,cy=(q[0]+q[2])/2,(q[1]+q[3])/2; r=max(q[2]-q[0],q[3]-q[1])*.55+3; M=np.float32([[120/(2*r),0,60-cx*60/r],[0,120/(2*r),60-cy*60/r]]); a=cv2.warpAffine(im,M,(120,120),flags=cv2.INTER_AREA); cv2.putText(a,str(n*160+i),(2,13),0,.45,(0,0,0),3); cv2.putText(a,str(n*160+i),(2,13),0,.45,(255,0,255),1); T.append(cv2.copyMakeBorder(a,1,1,1,1,cv2.BORDER_CONSTANT))
    cv2.imwrite(f"crop{n}.jpg",np.vstack([np.hstack(T[r*16:r*16+16]) for r in range(10)]),[1,92])
print(len(B))
