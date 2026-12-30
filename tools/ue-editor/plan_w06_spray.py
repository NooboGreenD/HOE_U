"""Generate two packed material maps in the local coordinates of a W06 frond.
Red = reflected light, green = cutout coverage, blue = twig vs. living tissue.
"""
from violet_sites import src
from math import *
import struct,random
import numpy as np
def spray(alder):
    rng=random.Random(13716+alder)
    n=1024
    rgb=np.zeros((n,n,3),'u1')
    rgb[:,:,:]=(120,0,127)
    def draw(x,y,a,l,w,value,leaf=False):
        c=cos(a);s=sin(a)
        u=x+l*c;v=y+l*s
        left,right=max(0,int(min(u,x)-w-2)),min(n,ceil(max(u,x)+w+2))
        top,bottom=max(0,int(min(v,y)-w-2)),min(n,ceil(max(v,y)+w+2))
        if left>=right or top>=bottom:return
        Y,X=np.mgrid[top:bottom,left:right]
        t=((X-x)*c+(Y-y)*s)/l
        r=((Y-y)*c-(X-x)*s)/w
        if leaf:
            bend=r-.14*np.sin(t*pi)
            width=np.sin(np.clip(t,0,1)*pi)**.71
            if not alder:width*=.76+.18*np.sin(t*31)+.17*t
            mask=abs(bend)<width
            rad=(value*(.68+.46*t+.11*r+.08*np.sin(t*42+abs(r)*7))+(abs(bend)<.063)*46).clip(13,255).astype('u1')
            rgb[top:bottom,left:right,2][mask]=rad[mask]
        else:
            mask=(abs(r)<1-.4*t)&(t>=0)&(t<=1)
            rgb[top:bottom,left:right,2][mask]=value
        rgb[top:bottom,left:right,1][mask]=255
        rgb[top:bottom,left:right,0][mask]=255 if leaf else 0
        return u,v
    def twig(x,y,a,l):
        draw(x,y,a,l,2.52,86)
        t=rng.uniform(.09,.27)
        sign=rng.choice([1,-1]);mul=rng.uniform(.68,1.08)
        while t<1.02:
            b=a+sign*rng.uniform(.47,1.46)*(1.33-.58*t)
            h=rng.uniform(29,60) if alder else rng.uniform(37,71)
            draw(x+t*l*cos(a),y+t*l*sin(a),b,h,h*rng.uniform(.28,.409),rng.randint(143,247)*mul,True)
            t+=rng.uniform(.079,.143)
            sign=-sign
    x,y=0,512
    a=.07 if alder else -.05
    for i in range(10):
        b=a+sin(2.14*i)*.16
        x,y=draw(x,y,b,83,9-i*.59,85)
        for side in (-1,1):
            if rng.random()<.19:continue
            t=side*rng.uniform(.69,1.37)
            l=(174+153*sin(i*.36))*rng.uniform(.64,1.06)
            draw(x,y,t,l,4.4,78)
            for j in range(4):
                z=l*(.25+.239*j)
                twig(x+cos(t)*z,y+sin(t)*z,t+(-1 if j%2 else 1)*rng.uniform(.52,1.19),rng.uniform(72,174))
    twig(x,y,-.09,128)
    rgb[:5,:,1]=rgb[-5:,:,1]=rgb[:,:5,1]=rgb[:,-5:,1]=0
    key='T_W06_'+('Alder' if alder else 'Quercus')
    (src/(key+'.tga')).write_bytes(struct.pack('<BBBHHBHHHHBB',0,0,2,0,0,0,0,0,n,n,24,32)+rgb.tobytes())
    print(key,rgb[:,:,1].mean()/255)
if __name__=='__main__':spray(False);spray(True)
