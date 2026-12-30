import pickle,numpy as np,glob,re
from colcl import feat,img
R="""2 2 1 1 x 1 x 3 0 1 1 3 1 1
2 2 1 3 2 x 2 3 x 1 x 1 2 x
1 2 x 3 x 2 x 5 2 2 0 2 1 0
3 1 0 2 4 4 x 3 3 2 1 2 2 x
1 2 x 2 2 1 1 x 4 2 1 2 3 5
2 4 4 0 1 2 x 2 1 x 3 1 3 3
2 0 2 1 x 5 1 2 2 1 x 1 1 1
x x 1 3 5 5 x 5 3 5 3 4 4 5
1 5 0 2 6 x 5 6 1 1 0 1 1 1
4 3 x 3 1 2 5 4 2 2 1 5 4 x
5 4 x 0 0 x x 3 2 1 x 1 4 x
x 1 2 6 x 2 1 1 1 1 x 1 x 2
1 4 x 3 3 6 4 4 3 2 1 2 1 1
1 2 2 x 2 4 2 5 1 x 1 2 1 1
0 x x 2 6 3 2 2 1 x 1 3 2 5
4 1 1 4 2 5 2 x 2 2 2 3 x x
2 1 1 x 1 1 4 2 x 3 5 2 3 5
0 5 x x 3 2 1 4 4 x 4 2 3 x
5 1 2 1 2 3 2 x x 1 2 x 3 x
1 1 1 2 0 x x 3 1 2 2 x 4 1
x 1 2 x x 3 x 1""".split()
S=pickle.load(open("lab_s2.pkl","rb")); assert len(R)==len(S)==288,len(R)
X,Xf,Y,G,Q=[list(a) for a in pickle.load(open("lab_xy.pkl","rb"))]
for c,(k,t,q) in zip(R,S):
    if c=="x": continue
    im=img(k,t); X.append(feat(im,q)); Xf.append(feat(im,q,True)); Y.append(int(c)); G.append(k); Q.append((t,q))
for f in sorted(glob.glob("det3_2*.pkl")):
    k=f[5:-4]; F=pickle.load(open(f,"rb"))
    for t,(x,y,z),_ in F[len(F)//2::5]:
        im=img(k,t); a=.7; q=(x-z*a,y-z*(.5+a),x+z*a,y-z*(.5-a)); X.append(feat(im,q)); Xf.append(feat(im,q,True)); Y.append(0); G.append(k); Q.append(None)
pickle.dump((np.array(X),np.array(Xf),np.array(Y),np.array(G),Q),open("lab_xy2.pkl","wb")); print(np.bincount(Y))
