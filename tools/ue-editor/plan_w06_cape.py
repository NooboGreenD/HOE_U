"""Height, approach and plant survey for ref-47 only. Local coordinates in m."""
from plan_w06_wild import *
X,Y,H=-1356000,617600,-1260
def pos(x,y):return X+x*100,Y+y*100
def clamp(t):return max(0,min(1,t))
def smooth(a,b,t):
    t=clamp((t-a)/(b-a))
    return t*t*(3-2*t)
pts=[];delta=[]
for y in range(-144,177,8):
    for x in range(-64,193,8):
        u,v=pos(x,y)
        z=ground(u,v)
        pts.append([u,v,z])
        if not ok(u,v) or z<-4465:continue
        coast=smooth(-35,-21,x+1.6*sin(y/7))
        back=smooth(-71,-34,y+.35*min(x,0)-max(0,x-9)*.26)
        front=smooth(134,20,y+.013*max(0,x-43)**2)
        inland=smooth(163,34,x+.0026*(y+4)**2)
        mask0=coast*back*front*inland
        # The outer gate stands on the cliff lip. A ravine splits it from the landward spur.
        notch=smooth(7,23,y)*smooth(53,26,y)*smooth(22,-6,x)
        cliffs=sin(.22*x+.12*y)+.72*sin(.21*y-.1*x)+.7*cos(.085*y+.099*x)
        high=H-62+cliffs*(36+112*smooth(22,54,hypot(x,y)))
        high+=282*smooth(5,20,x)*smooth(21,-2,y)+185*smooth(-9,-32,y)
        high+=292*smooth(17,52,x)*smooth(43,15,y)
        high-=1130*notch
        high-=990*smooth(7,-12,x)*smooth(6,25,y)
        if -19<x<8 and -18<y<=8:high=min(high,H-40)
        target=z+(high-z)*mask0
        if target-z<4:continue
        assert -1361000<u<-1338000 and 608000<v<631300
        assert ((u+4132800)//403200,(v+4132800)//403200)==(6,11)
        delta.append([u,v,float(round(target,2)),float(z)])
store('cape_grade',dict(pts=pts,delta=delta))
for u,v,z,_ in delta:field[int((v-y0)/step),int((u-x0)/step)]=round((z-z0)/dz)
def h(x,y):return round((ground(*pos(x,y))-H)/100,4)
if __name__=='__main__':
    print('heights',len(delta),max(v-w for _,_,v,w in delta))
    for y in [-35,-24,-10,0,9,16,24,32,40,48,56,64,80]:
        print(y,[round(h(x,y),1) for x in [-40,-32,-24,-16,-8,0,8,16,24,32,48,64,80,104,144]])

