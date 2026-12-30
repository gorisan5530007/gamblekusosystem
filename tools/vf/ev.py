import pickle,glob,numpy as np,colcl,sys,re
from sklearn.ensemble import ExtraTreesClassifier
src=open("colcl.py").read()
# colcl の __main__ 前半を使ってデータを作る
import os
if 0:
    S=pickle.load(open("lab_s.pkl","rb")); X,Xf,Y,G,Q=[],[],[],[],[]
    for i,(k,t,q) in enumerate(S):
        if colcl.L[i]=="x": continue
        im=colcl.img(k,t); X.append(colcl.feat(im,q)); Xf.append(colcl.feat(im,q,True)); Y.append(0 if colcl.L[i]=="n" else int(colcl.L[i])); G.append(k); Q.append((t,q))
    for f in sorted(glob.glob("det3_*.pkl")):
        F=pickle.load(open(f,"rb"))
        for t,(x,y,z),_ in F[len(F)//2::4]:
            im=colcl.img(f[5:10],t)
            for a in(.6,.8): q=(x-z*a,y-z*(.5+a),x+z*a,y-z*(.5-a)); X.append(colcl.feat(im,q)); Xf.append(colcl.feat(im,q,True)); Y.append(0); G.append(f[5:10]); Q.append(None)
    pickle.dump((np.array(X),np.array(Xf),np.array(Y),np.array(G),Q),open("lab_xy.pkl","wb"))
X,Xf,Y,G,Q=pickle.load(open("lab_xy2.pkl","rb"))
VERB=True; MC={}
def run(mod):
    ks=sorted(set(G)); ok=bad=miss=0; R={}; conf=np.zeros((7,7),int); byv={}
    for f in range(6):
        te=ks[f::6]; a=~np.isin(G,te); m=MC.get(f) or ExtraTreesClassifier(500,min_samples_leaf=2,class_weight="balanced",random_state=0,n_jobs=2).fit(np.r_[X[a],Xf[a]],np.r_[Y[a],Y[a]]); m.n_jobs=1; MC[f]=m; mod.ET=m
        for k in te:
            T,FR,lab=mod.solve(pickle.load(open(f"det3_{k}.pkl","rb")),k); R[k]=(T,FR,lab); ix={round(t,2):i for i,(t,_) in enumerate(FR)}
            for n in np.nonzero(G==k)[0]:
                if Q[n] is None or Y[n]==0: continue
                t,q=Q[n]; i=ix.get(round(t,2)); 
                if i is None: continue
                p=0
                for l,j in lab[i].items():
                    b=FR[i][1][j]["b"]
                    if abs((b[0]+b[2]-q[0]-q[2])/2)<.45*(q[2]-q[0]) and abs((b[1]+b[3]-q[1]-q[3])/2)<.5*(q[3]-q[1]): p=l; 
                    if p==Y[n]: break
                conf[Y[n],p]+=1; v=byv.setdefault(k[:2] if len(k)<6 else k[9:11]+"b",[0,0,0]); v[0 if p==Y[n] else 2 if p==0 else 1]+=1
    n=conf.sum(); global SC; SC=(round(np.trace(conf)/n,3),round((n-np.trace(conf)-conf[:,0].sum())/n,3)); VERB and print("正解",round(np.trace(conf)/n,3),"間違い",round((n-np.trace(conf)-conf[:,0].sum())/n,3),"番号なし",round(conf[:,0].sum()/n,3),"会場",byv); VERB and print(conf[1:]); return R
if __name__=="__main__":
    import importlib; run(importlib.import_module(sys.argv[1]))
