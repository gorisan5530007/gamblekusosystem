import cv2, numpy as np
def rvec(im, b):
    x0,y0,x1,y1=[int(v) for v in b]; x0=max(0,x0); y0=max(0,y0)
    s=cv2.cvtColor(im[y0:y0+(y1-y0)//2+5, x0:x1],cv2.COLOR_BGR2HSV).reshape(-1,3).astype(float)
    if len(s)<20: return None
    H=s[:,0]*2;S=s[:,1]/255;V=s[:,2]/255
    return np.array([np.mean((S<0.12)&(V>0.8)), np.mean(V<0.35),
        np.mean(((H<15)|(H>340))&(S>0.45)&(V>0.35)), np.mean((H>185)&(H<235)&(S>0.25)&(V>0.35)),
        np.mean((H>40)&(H<70)&(S>0.4)&(V>0.5)), np.mean((H>70)&(H<170)&(S>0.12)&(V>0.35))])
def rcost(v):
    if v is None: return np.zeros(6)
    w,dk,rd,bl,ye,gr=v; col=rd+bl+ye+gr
    return np.array([ (col*15+dk*8) - 0.3,      # 1 白: 色も黒もない
                      -dk*12 + col*6,            # 2 黒
                      -rd*25, -bl*22, -ye*25, -gr*25 ])
