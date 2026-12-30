import cv2,json,os,sys,pickle,numpy as np,time
from buoy4 import dirs,patch
import rulecol; from turn import iou
from ultralytics import YOLO
cl=pickle.load(open("buoycl2.pkl","rb")); O=pickle.load(open("bext2.pkl","rb")); R0=pickle.load(open("nb.pkl","rb")); w=int(sys.argv[1]); M=YOLO("yolov8l.pt"); import torch; torch.set_num_threads(1)
import glob
BADR={"20261212_18_12","20261213_17_01"}
D=[d for d in sorted(glob.glob("d3/frames/*")) if os.path.basename(d) not in BADR][w::2]
for d in D:
    k=os.path.basename(d); fn=f"det3_{k}.pkl"
    if os.path.exists(fn): continue
    P=O[k]; pr={}
    for t,(x,y,z) in P.items(): pr[t]=cl.predict_proba([patch(cv2.imread(f"{d}/{t:07.2f}.jpg"),x,y,z)])[0,1]
    core=[t[0] for t in R0[k]]; a,b=min(core),max(core); good=[t for t in P if pr[t]>.3]
    ts=[t for t in sorted(P) if a-3.5<=t<=b+1 and (pr[t]>.15 or any(abs(t-g)<=.5 for g in good))]
    # 種のコマから続いている所だけ(場面の切り替わりより前は捨てる)
    keep=set(); core2=[t for t in ts if pr[t]>.3 and a-3.5<=t<=b+1]
    for sg in(1,-1):
        q=[t for t in ts if (t-a)*sg>=0][::sg]; miss=0
        for t in q:
            miss=0 if pr[t]>.25 else miss+1
            if miss>2: break
            keep.add(t)
    ts=sorted(keep); F=[]
    for t in ts:
        im=cv2.imread(f"{d}/{t:07.2f}.jpg"); r=M.predict(im,imgsz=1280,conf=.12,verbose=False,classes=[0,8,37])[0]; x,y,z=P[t]; B=np.array([x,y]); bx=[]
        for b,c in sorted(zip(r.boxes.xyxy.tolist(),r.boxes.conf.tolist()),key=lambda q:-q[1]):
            cxy=np.array([(b[0]+b[2])/2,(b[1]+b[3])/2])
            if np.linalg.norm(cxy-[x,y-z/2])<z*.9 and (b[2]-b[0])<z*2: continue
            if b[3]>640 and b[1]>600: continue
            if any(iou(b,q["b"])>.3 for q in bx): continue
            bx.append(dict(b=b,c=c,rv=rulecol.rvec(im,b)))
        F.append((t,(x,y,z),bx[:9]))
    pickle.dump(F,open(fn,"wb")); print(k,len(ts),ts[0] if ts else None,ts[-1] if ts else None,np.mean([len(f[2]) for f in F]).round(1),time.strftime("%H:%M:%S"),flush=True)
