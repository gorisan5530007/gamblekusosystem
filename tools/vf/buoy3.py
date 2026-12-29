"""赤白のブイを、コマをまたいだ滑らかな動きで追う(2026-12-29)。各コマで候補を最大10個出し、つながりが一番良い1本を選ぶ"""
import cv2, numpy as np, glob, os, sys
def cands(im):
    h,w=im.shape[:2]; hsv=cv2.cvtColor(im,cv2.COLOR_BGR2HSV); H=hsv[...,0].astype(int)*2; S=hsv[...,1]/255.; V=hsv[...,2]/255.
    red=(((H<16)|(H>338))&(S>.42)&(V>.38)); wh=((S<.28)&(V>.62))
    for m in(red,wh): m[:int(h*.115)]=0; m[int(h*.885):]=0
    red[:, :int(w*.012)]=0; red[int(h*.2):int(h*.85), int(w*.03):int(w*.09)]&=~(S[int(h*.2):int(h*.85), int(w*.03):int(w*.09)]>.95)
    r=red.astype(np.uint8); m=cv2.morphologyEx(r,cv2.MORPH_CLOSE,np.ones((3,9),np.uint8)); n,_,st,_=cv2.connectedComponentsWithStats(m); out=[]
    for x,y,bw,bh,a in st[1:]:
        if a<35 or bh<8 or bh>75 or bw>80 or bw<6 or bw>bh*1.9 or bh>bw*2.6: continue
        x0,x1=max(0,x-3),min(w,x+bw+3); R=red[y:y+bh,x0:x1]; Wh=wh[y:y+bh,x0:x1]; fr=R.mean(); fw=Wh.mean()
        if fr<.18: continue
        # 円すい: 下へ行くほど幅が広い
        t=max(1,bh//3); wt=m[y:y+t,x:x+bw].any(0).sum(); wb=m[y+bh-t:y+bh,x:x+bw].any(0).sum(); cone=np.clip((wb-wt)/max(bw,1),-.5,1)
        # 中央から左右に色が切り替わる回数(縦じま)
        row=R[int(bh*.45):int(bh*.95)]; sw=np.median(np.abs(np.diff(row.astype(int),axis=1)).sum(1)) if row.size else 0
        sc=1.2*min(fw,.35)/.35+1.6*cone+.35*min(sw,5)/2+.4*min(bh,30)/30-1.0
        if sc>.3: out.append((sc,x+bw/2.,y+bh+0.,max(bw,bh)+0.))
    return sorted(out,reverse=True)[:10]
def track(fr):
    C=[cands(cv2.imread(f)) for f in fr]; ts=[float(os.path.basename(f)[:-4]) for f in fr]; best={}; bk={}
    for i,cs in enumerate(C):
        for j,(s,x,y,z) in enumerate(cs):
            b=(s,None)
            for g in(1,2):                              # 1コマ抜けまで
                if i-g<0: continue
                for k,(s2,x2,y2,z2) in enumerate(C[i-g]):
                    p,l,_v=best[(i-g,k)]; dx,dy=(x-x2)/g,(y-y2)/g; v=np.array([dx,dy])
                    if np.hypot(dx,dy)>190 or not .62<z/z2<1.6: continue
                    pen=np.hypot(*(v-_v))/60 if _v is not None else np.hypot(dx,dy)/220
                    if pen>1.8: continue
                    q=p+s-.9*pen-.5*(g-1)-2*abs(np.log(z/z2))
                    if q>b[0]: b=(q,(i-g,k),v)
            best[(i,j)]=(b[0],0,b[2] if len(b)>2 else None); bk[(i,j)]=b[1]
    if not best: return []
    e=max(best,key=lambda k:best[k][0]); P=[]
    while e: P.append(e); e=bk[e]
    return [(ts[i],)+C[i][j][1:]+(C[i][j][0],) for i,j in P[::-1]]
if __name__=="__main__":
    for v in sys.argv[1:]:
        base="data/frames" if v=="18" else "d2/frames"; rows=[]
        for d in sorted(glob.glob(f"{base}/20261213_{v}_*")):
            fr=[f for f in sorted(glob.glob(d+"/*.jpg")) if 113<=float(os.path.basename(f)[:-4])<=131]; T=track(fr); print(d[-5:],len(T),(T[0][0],T[-1][0]) if T else None)
            pick=[T[int(k)] for k in np.linspace(0,len(T)-1,min(8,len(T)))] if T else []; ims=[]
            for t,x,y,z,s in pick:
                im=cv2.imread(f"{d}/{t:07.2f}.jpg"); cv2.circle(im,(int(x),int(y-z/2)),int(z*1.3)+8,(0,255,0),4); cv2.putText(im,f"{d[-2:]} {t}",(10,80),0,1.8,(0,255,255),4); ims.append(cv2.resize(im,(320,180)))
            while len(ims)<8: ims.append(np.zeros((180,320,3),np.uint8))
            rows.append(np.hstack(ims))
        cv2.imwrite(f"b3_{v}.jpg",np.vstack(rows),[1,80])
