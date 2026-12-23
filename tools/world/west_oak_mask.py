"""Generate the game's packed broadleaf shader inputs. R luminance, G coverage."""
import math,random,struct
from math import cos,sin,pi
from pathlib import Path
import numpy as np
rng=random.Random(16129)
n=1024
tex=np.zeros((n,n,3),'u1')
tex[:,:,2]=147
def blade(x,y,theta,l,r,lum,leaf):
    s,c=sin(theta),cos(theta)
    y0,y1=max(0,int(y-l-r)),min(n,int(y+l+r+2))
    x0,x1=max(0,int(x-l-r)),min(n,int(x+l+r+2))
    if x0>=x1 or y0>=y1:return
    q,p=np.mgrid[y0:y1,x0:x1]
    u=((p-x)*c+(q-y)*s)/l
    v=((q-y)*c-(p-x)*s)/r
    if leaf:
        width=np.sqrt(np.clip(1.-u*u,0,1))*(.88+.106*np.sin(u*19+.36)+.18*u)
        ok=(np.abs(v)<width)
        value=np.clip(lum*(.92+.19*u+.11*v+.12*np.cos(v*5-15*u))+(np.abs(v)<.065)*41,42,255)
    else:
        ok=(abs(u)<1)&(abs(v)<1)
        value=np.full_like(u,lum)
    cut=tex[y0:y1,x0:x1]
    cut[:,:,1][ok]=255
    cut[:,:,2][ok]=value[ok].astype('u1')
def stem(a,b,r):
    x,y=a
    dx,dy=b[0]-x,b[1]-y
    blade(x+dx*.5,y+dy*.5,math.atan2(dy,dx),math.hypot(dx,dy)*.51,r,85,False)
def spray(x,y,a,l,weight):
    end=x+l*cos(a),y+l*sin(a)
    stem((x,y),end,2.4)
    for i in range(10):
        f=(i+.45)/10.
        b=a+(-1 if i%2 else 1)*rng.uniform(.43,1.3)*(1.27-.8*f)
        X,Y=x+(end[0]-x)*f,y+(end[1]-y)*f
        t=rng.uniform(21,46)
        blade(X+t*cos(b)*.79,Y+t*sin(b)*.79,b,t,t*rng.uniform(.36,.69),rng.randint(124,253)*weight,True)
def grow():
    prev=(0,512)
    for i in range(14):
        x,y=54+64*i,516+18*sin(i*.7)
        stem(prev,(x,y),12-i*.68)
        prev=(x,y)
        for side in (-1,1):
            a=side*rng.uniform(.65,1.34)
            l=(284+124*sin(i*.26)-max(0,i-8)*38)*rng.uniform(.7,1.04)
            b=x+cos(a)*l,y+sin(a)*l
            stem((x,y),b,4.7)
            for j in range(6):
                f=.16+j*.156
                t=a+(-1 if j%2 else 1)*rng.uniform(.31,1.24)
                spray(x+f*l*cos(a),y+f*l*sin(a),t,rng.uniform(76,176),rng.uniform(.76,1.13))
    spray(837,516,0,121,1.)
grow()
tex[:4,:,1]=tex[:,:4,1]=tex[-4:,:,1]=tex[:,-4:,1]=0
out=Path(__file__).resolve().parents[2]/'HOE/Saved/W05Detail/T_West_Oak.tga'
out.write_bytes(struct.pack('<BBBHHBHHHHBB',0,0,2,0,0,0,0,0,n,n,24,32)+tex.tobytes())
print('WEST_LEAF_OCCUPANCY',tex[:,:,1].mean()/255.)
