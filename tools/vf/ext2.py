import pickle,cv2,numpy as np,os,glob
from multiprocessing import Pool
cv2.setNumThreads(1)
import ext
ext.frames=lambda d,a,b:sorted(glob.glob(d+"/*.jpg"))
CL=pickle.load(open("buoycl2.pkl","rb"))
def job(a):
    d,T=a; k=os.path.basename(d); P=ext.extend(d,T,CL) if T else {}; ims=[]; ts=sorted(P)
    for i in(np.linspace(0,len(ts)-1,min(7,len(ts))) if ts else []):
        t=ts[int(i)]; x,y,z=P[t]; im=cv2.imread(f"{d}/{t:07.2f}.jpg"); cv2.circle(im,(int(x),int(y-z/2)),int(z*1.3)+8,(0,255,0),6); cv2.putText(im,f"{k[4:]} {t}",(10,110),0,2,(0,255,255),5); ims.append(cv2.resize(im,(190,107)))
    while len(ims)<7: ims.append(np.zeros((107,190,3),np.uint8))
    return k,P,np.hstack(ims)
if __name__=="__main__":
    R=pickle.load(open("nb.pkl","rb")); O={}; I={}
    with Pool(2) as p:
        for k,P,im in p.imap(job,[(f"d3/frames/{k}",R[k]) for k in sorted(R)]): O[k]=P; I[k]=im
    pickle.dump(O,open("bext2.pkl","wb")); ks=sorted(O); print({k:len(O[k]) for k in ks if len(O[k])<10})
    for g in range(0,84,42): 
        q=ks[g:g+42]; cv2.imwrite(f"ne{g//42}.jpg",np.hstack([np.vstack([I[k] for k in q[i:i+21]]) for i in(0,21)]),[1,82])
