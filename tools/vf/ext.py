import cv2,numpy as np,pickle,os
from buoy4 import *
def extend(d,T,cl,miss=2):
    """追えた所の絵を手本に、前後のコマへ延ばす・間を埋める"""
    P={t:(x,y,z) for t,x,y,z,*_ in T}; G={float(os.path.basename(f)[:-4]):f for f in frames(d,112,134)}; ts=sorted(G)
    im=lambda t:cv2.imread(G[t])
    def tp(I,x,y,z):
        r=int(max(z*.75,12)); cx,cy=int(x),int(y-z/2); a=I[max(0,cy-r):cy+r,max(0,cx-r):cx+r]; return a,(cx-max(0,cx-r),cy-max(0,cy-r))
    for sgn in(1,-1):
        cur=sorted(P)[::-1 if sgn<0 else 1]; i=0; lost=0; t=cur[0]; last=t
        while True:
            t=round(t+.25*sgn,2)
            if t not in G: break
            if t in P: last=t; lost=0; continue
            x,y,z=P[last]; prev=[q for q in P if (last-q)*sgn>0 and abs(last-q)<=.8]; k=round(abs(t-last)/.25)
            v=np.array([0.,0.]); 
            if prev: q=max(prev,key=lambda a:a*sgn); v=(np.array([x,y])-np.array(P[q][:2]))/(abs(last-q)/.25)
            I0,I=im(last),im(t); A,(ox,oy)=tp(I0,x,y,z); best=None; px,py=x+v[0]*k,y-z/2+v[1]*k; R=90 if prev else 190
            x0,y0=int(max(0,px-R-A.shape[1])),int(max(80,py-R*.6-A.shape[0])); W_=I[y0:int(min(640,py+R*.6+A.shape[0])),x0:int(min(1280,px+R+A.shape[1]))]
            for s in(.88,1,1.13):
                B=cv2.resize(A,None,fx=s,fy=s)
                if W_.shape[0]<=B.shape[0] or W_.shape[1]<=B.shape[1] or min(B.shape[:2])<8: continue
                m=cv2.matchTemplate(W_,B,cv2.TM_CCOEFF_NORMED); _,mx,_,loc=cv2.minMaxLoc(m); cx,cy=x0+loc[0]+ox*s,y0+loc[1]+oy*s; pr=cl.predict_proba([patch(I,cx,cy+z*s/2,z*s)])[0,1]
                if best is None or mx+.3*pr>best[0]: best=(mx+.3*pr,mx,pr,cx,cy+z*s/2,z*s)
            if best and ((best[1]>.62 and best[2]>.02) or (best[1]>.5 and best[2]>.35)): P[t]=best[3:]; last=t; lost=0
            else:
                lost+=1
                if lost>miss and not any((q-t)*sgn>0 for q in P): break
                if lost>8: break
    return P
if __name__=="__main__":
    cl=pickle.load(open("buoycl.pkl","rb")); R=pickle.load(open("btrack.pkl","rb")); O={}; rows=[]
    for v in("02","03","18"):
        for d in dirs(v):
            P=extend(d,R[d[-5:]],cl); O[d[-5:]]=P; ts=sorted(P); print(d[-5:],len(R[d[-5:]]),"→",len(P),ts[0],ts[-1],flush=True); ims=[]
            for k in np.linspace(0,len(ts)-1,min(10,len(ts))):
                t=ts[int(k)]; x,y,z=P[t]; im=cv2.imread(f"{d}/{t:07.2f}.jpg"); cv2.circle(im,(int(x),int(y-z/2)),int(z*1.3)+8,(0,255,0),5); cv2.putText(im,f"{d[-5:]} {t}",(10,110),0,2,(0,255,255),5); ims.append(cv2.resize(im,(200,112)))
            while len(ims)<10: ims.append(np.zeros((112,200,3),np.uint8))
            rows.append(np.hstack(ims))
    pickle.dump(O,open("bext.pkl","wb")); cv2.imwrite("b6.jpg",np.vstack(rows),[1,80])
