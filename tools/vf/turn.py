import json, cv2, numpy as np, sys
from scipy.optimize import linear_sum_assignment
from colorid import lanes_by_course, water
import colorid2, colorid3
def iou(a,b):
    x0=max(a[0],b[0]);y0=max(a[1],b[1]);x1=min(a[2],b[2]);y1=min(a[3],b[3])
    i=max(0,x1-x0)*max(0,y1-y0); u=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-i
    return i/u if u>0 else 0
def redwhite(im,b):
    x0,y0,x1,y1=[int(v) for v in b]; s=cv2.cvtColor(im[max(0,y0):y1,max(0,x0):x1],cv2.COLOR_BGR2HSV).reshape(-1,3).astype(float)
    H=s[:,0]*2;S=s[:,1]/255;V=s[:,2]/255
    red=((H<15)|(H>340))&(S>0.45)&(V>0.4); wh=(S<0.15)&(V>0.8)
    return red.mean(), wh.mean()
def train(races):
    X,Y,M=colorid2.collect(races,120.8,123.6)
    return {l:(X[Y==l].mean(0),X[Y==l].std(0)+0.02) for l in range(1,7)}
def analyze(r, C, t0=124.4, t1=130.1):
    key=f"20261213_18_{r:02d}"; det=json.load(open(f"data/frames/{key}/det.json"))
    rows=[]
    for t,dd in sorted(det.items()):
        if not (t0<=float(t)<=t1): continue
        im=cv2.imread(f"data/frames/{key}/{t}.jpg"); wl=water(im)
        cand=sorted([x for x in dd if x['p']>0.15],key=lambda x:-x['p'])
        # ブイ: 赤白で縦横が近い
        buoy=None
        for x in cand:
            b=x['b']; w,h=b[2]-b[0],b[3]-b[1]
            rd,wh=redwhite(im,b)
            if rd>0.18 and wh>0.12 and 0.6<w/max(h,1)<2.2 and w<200: buoy=x; break
        boxes=[]
        for x in cand:
            if buoy is not None and iou(x['b'],buoy['b'])>0.2: continue
            if any(iou(x['b'],y)>0.3 for y in boxes): continue
            boxes.append(x['b'])
        boxes=boxes[:7]
        if buoy is None or len(boxes)<3: rows.append((t,None)); continue
        V=[colorid3.vec(im,b,wl) for b in boxes]
        cost=np.full((len(boxes),6),50.0)
        for i,v in enumerate(V):
            if v is None: continue
            for l in range(1,7): cost[i,l-1]=min(50,np.sum(((v-C[l][0])/C[l][1])**2)/len(v))
        ri,ci=linear_sum_assignment(cost)
        bc=np.array([(buoy['b'][0]+buoy['b'][2])/2, buoy['b'][3]])   # ブイの根元
        res={}
        for i,j in zip(ri,ci):
            if cost[i,j]>=12: continue
            b=boxes[i]; c=np.array([(b[0]+b[2])/2,(b[1]+b[3])*0.5+ (b[3]-b[1])*0.3]); L=max(b[2]-b[0],(b[3]-b[1])*1.2)
            res[j+1]=dict(d=float(np.linalg.norm(c-bc)/L), x=float((c[0]-bc[0])/L), y=float((c[1]-bc[1])/L), cost=round(float(cost[i,j]),1))
        rows.append((t,res))
    return rows
if __name__=="__main__":
    C=train([1,2,3])
    for r in map(int,sys.argv[1:]):
        lc=lanes_by_course(r); print(f"--- {r}R 進入(コース→艇):",lc)
        for t,res in analyze(r,C):
            if res is None: print(t,"ブイなし/艇少"); continue
            print(t," ".join(f"{l}:{res[l]['d']:.1f}" if l in res else f"{l}: - " for l in range(1,7)))
