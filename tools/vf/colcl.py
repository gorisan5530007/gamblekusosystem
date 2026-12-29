import pickle,cv2,numpy as np
A="4x3434565265556 5"; 
LAB="".join("""
4x34345652656535
3163365313n34361
65x134x5435 3x65
45x4x66n56666464
2412222x64125 6x15
235454 5x521222214
""".split())
rows=["4x34343456".replace("4x34343456","4x3434565"),]
L={}
def put(s,a):
    for i,ch in enumerate(s): L[a+i]=ch
put("4x34345626555635",0); put("31633651n1x34361"[:0],16)
R={0:"4x34345626556635",16:"3163365313",}
S="""0 4x34345626555635
16 316336531n334361
32 65x134x5x4353x65
48 45x4x66n56664464
64 241222x642x56x15
80 235454 5x521222 14
96 661353433132225 2
112 x54256632324653 1
128 4x1x2225554x54363
144 553142633x5533x1x1"""
if 1:
    L={}
    P={0:"4 x 3 4 3 4 5 6 2 5 6 5 5 6 3 5",16:"3 1 6 3 3 6 5 3 1 n 3 3 4 3 6 1",32:"6 5 x 1 3 4 x 5 x 4 3 5 3 x 6 5",48:"4 5 x 4 x 6 6 n 5 6 6 6 4 4 6 4",64:"2 4 1 2 2 2 x 6 4 1 2 5 6 x 1 5",80:"2 3 5 4 5 4 5 x 5 2 1 2 2 2 1 4",96:"6 6 1 3 5 3 4 3 3 1 3 2 2 2 5 2",112:"x 5 4 2 5 6 6 3 2 3 2 4 6 5 3 1",128:"4 x 1 x 2 2 2 5 5 4 x 5 4 3 6 3",144:"5 5 3 1 4 2 6 3 3 5 5 x 3 1 x 1",
    160:"4 2 x 3 3 1 4 1 5 3 5 3 4 x 5 6",176:"3 1 3 4 x 4 n 1 3 2 3 5 6 6 5 1",192:"1 3 x 5 2 4 1 5 5 3 3 4 3 5 5 5",208:"2 3 3 5 6 x 4 6 2 2 6 2 3 1 x 2",224:"2 n 4 1 1 5 3 1 3 3 6 1 6 6 6 2",240:"6 4 2 6 4 3 6 3 4 2 4 6 x 4 3 4",256:"4 3 3 x 6 1 1 6 2 2 4 1 4 4 4 3",272:"4 2 2 6 6 6 5 6 3 5 4 3 n 4 1 1",288:"6 2 5 1 1 6 x 2 6 5 5 6 4 5 3 3",304:"3 1 x 5 2 n 4 6 6 x 3 6 6 3 4 x"}
    for a,s in P.items():
        s=s.split(); assert len(s)==16,(a,len(s))
        for i,ch in enumerate(s): L[a+i]=ch
def feat(im,q,flip=False):
    x0,y0,x1,y1=q; w,h=x1-x0,y1-y0; cx,cy=(x0+x1)/2,(y0+y1)/2; r=max(w,h)*.55; M=np.float32([[48/(2*r),0,24-cx*24/r],[0,48/(2*r),24-cy*24/r]]); a=cv2.warpAffine(im,M,(48,48),flags=cv2.INTER_AREA,borderMode=cv2.BORDER_REPLICATE)
    if flip: a=a[:,::-1]
    hsv=cv2.cvtColor(a,cv2.COLOR_BGR2HSV).astype(float); H,S,V=hsv[...,0]*2,hsv[...,1]/255,hsv[...,2]/255
    ms=[(S>.42)&(V>.32)&((H<14)|(H>335)),(S>.35)&(V>.3)&(H>188)&(H<232),(S>.35)&(V>.4)&(H>42)&(H<68),(S>.13)&(V>.3)&(H>75)&(H<165),(V<.24),(S<.16)&(V>.72),(S>.2)&(S<=.42)&((H<14)|(H>335)),(S>.15)&(S<=.35)&(H>188)&(H<232),(H>165)&(H<=188)&(S>.2)]
    f=[]
    for m in ms:
        m=m.astype(np.float32); g=cv2.resize(m,(4,4),interpolation=cv2.INTER_AREA).ravel(); f+=list(np.sqrt(g)); f.append(np.sqrt(m[6:30,10:38].mean())); 
        # かたまり: 5x5で一番濃い所
        b=cv2.blur(m[4:36,6:42],(7,7)); f+=[b.max(),np.sqrt((b>.6).mean())]
    return np.array(f)
def img(k,t): return cv2.imread(("data" if k[:2]=="18" else "d2")+f"/frames/20261213_{k}/{t:07.2f}.jpg")
if __name__=="__main__":
    from sklearn.svm import SVC; from sklearn.pipeline import make_pipeline; from sklearn.preprocessing import StandardScaler; from sklearn.model_selection import GroupKFold; from sklearn.ensemble import ExtraTreesClassifier; from sklearn.linear_model import LogisticRegression
    S=pickle.load(open("lab_s.pkl","rb")); X,Xf,Y,G=[],[],[],[]
    for i,(k,t,q) in enumerate(S):
        if L[i]=="x": continue
        im=img(k,t); X.append(feat(im,q)); Xf.append(feat(im,q,True)); Y.append(0 if L[i]=="n" else int(L[i])); G.append(k)
    import glob
    for f in sorted(glob.glob("det3_*.pkl")):
        F=pickle.load(open(f,"rb"))
        for t,(x,y,z),_ in F[len(F)//2::4]:
            im=img(f[5:10],t)
            for a in(.6,.8): q=(x-z*a,y-z*(.5+a),x+z*a,y-z*(.5-a)); X.append(feat(im,q)); Xf.append(feat(im,q,True)); Y.append(0); G.append(f[5:10])
    X,Xf,Y,G=map(np.array,(X,Xf,Y,G)); print(len(Y),np.bincount(Y))
    for nm,mk in(("svm",lambda:make_pipeline(StandardScaler(),SVC(C=4,gamma=.004,probability=True,class_weight="balanced"))),("et",lambda:ExtraTreesClassifier(500,min_samples_leaf=2,class_weight="balanced",random_state=0)),("lr",lambda:make_pipeline(StandardScaler(),LogisticRegression(C=.05,max_iter=4000,class_weight="balanced")))):
        P=np.zeros((len(Y),7))
        for a,b in GroupKFold(6).split(X,Y,G): P[b]=mk().fit(np.r_[X[a],Xf[a]],np.r_[Y[a],Y[a]]).predict_proba(X[b])
        p=P.argmax(1); print(nm,"正解率",(p==Y).mean().round(3),"番号別",[(k,round((p[Y==k]==k).mean(),2)) for k in range(7)])
        if nm=="et": pickle.dump(mk().fit(np.r_[X,Xf],np.r_[Y,Y]),open("colcl.pkl","wb"))
