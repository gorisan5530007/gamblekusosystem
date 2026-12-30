import pickle,glob,numpy as np,cv2,an7,ev
from an3 import c,COL
from colcl import img
m=ev.ExtraTreesClassifier(500,min_samples_leaf=2,class_weight="balanced",random_state=0,n_jobs=2).fit(np.r_[ev.X,ev.Xf],np.r_[ev.Y,ev.Y]); m.n_jobs=1; an7.ET=m
R={}
for f in sorted(glob.glob("det3_*.pkl")):
    k=f[5:-4]; T,FR,lab=an7.solve(pickle.load(open(f,"rb")),k); R[k]=dict(T=T,FR=FR,lab=lab)
pickle.dump(R,open("an7.pkl","wb"))
