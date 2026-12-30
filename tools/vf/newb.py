import pickle,cv2,numpy as np,sys,glob,os
from multiprocessing import Pool
cv2.setNumThreads(1)
import buoy4; from buoy4 import ctrack,frames
def job(a):
    d,cf=a; cl=pickle.load(open(cf,"rb")); k=os.path.basename(d); T=ctrack(frames(d,114,133),cl); ims=[]
    for i in(np.linspace(0,len(T)-1,min(6,len(T))) if T else []):
        t,x,y,z,q=T[int(i)]; im=cv2.imread(f"{d}/{t:07.2f}.jpg"); cv2.circle(im,(int(x),int(y-z/2)),int(z*1.3)+8,(0,255,0),4); cv2.putText(im,f"{k[4:]} {t}",(10,110),0,1.7,(0,255,255),4); ims.append(cv2.resize(im,(230,129)))
    while len(ims)<6: ims.append(np.zeros((129,230,3),np.uint8))
    return k,T,np.hstack(ims)
if __name__=="__main__":
    cf=sys.argv[1]; D=sorted(glob.glob("d3/frames/*")); R={}; I={}
    with Pool(2) as p:
        for k,T,im in p.imap(job,[(d,cf) for d in D]): R[k]=T; I[k]=im
    pickle.dump(R,open("nb.pkl","wb")); ks=sorted(R)
    for g in range(0,84,24):
        a=ks[g:g+12]; b=ks[g+12:g+24]; cv2.imwrite(f"nb{g//24}.jpg",np.hstack([np.vstack([I[k] for k in q]) for q in(a,b) if q]),[1,80])
    v={}
    for k in ks: v.setdefault(k[:11],[]).append(len(R[k]))
    print(v)
