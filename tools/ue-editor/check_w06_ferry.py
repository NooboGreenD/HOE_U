"""Swept hull/deck and paddle wheel clearance, coordinates in cm along the terminal."""
from violet_sites import *
from math import *
d=json.loads((src/'ferry_check.json').read_text())
x,y,yaw=d['eastbound'][0];a=radians(yaw)
def local(u,v):
    return ((u-x)*cos(a)+(v-y)*sin(a),(v-y)*cos(a)-(u-x)*sin(a))
def rect(x,y,l,w,t=0):
    c=cos(t);s=sin(t)
    return [(x+u*c-v*s,y+u*s+v*c)for u,v in [(-l,-w),(l,-w),(l,w),(-l,w)]]
def gap(A,B):
    best=-1e9
    for polygon in (A,B):
        for (u,v),(U,V) in zip(polygon,polygon[1:]+polygon[:1]):
            dx,dy=V-v,u-U
            lo,hi=zip(*[(min(P),max(P))for P in [[p*dx+q*dy for p,q in group]for group in [A,B]]])
            best=max(best,(max(lo)-min(hi))/hypot(dx,dy))
    return best
parts=json.loads((src/'wharf_parts.json').read_text())['L1_Mole']
solids={'wall':rect(1100,-1302,3040,501),'landing':rect(2455,-611,545,213),'elbow':rect(3510,-515,510,865)}
for i,(u,v,z),r,sc in parts:
    if i not in range(18,23):solids[str(i)]=rect(u,v,422,660,radians(r-yaw))
for j in range(8):
    b=172.5+23.5*(j+.5)/8
    solids['promenade'+str(j)]=rect(*local(*xy('harbour',*polar(177.8,b))),567,880,radians(90-b-yaw))
# Last section truncated at 196 degrees.

solids['freight']=rect(*local(*xy('harbour',*polar(168,184))),1350,1850,radians(90-184-yaw))
def check():
    out={}
    for direction in ['eastbound','westbound']:
        points=d[direction] if direction=='eastbound' else d[direction][::-1]
        low=(999999,);samples=0
        for i in range(14):
            for j in range(30):
                t=j/30
                X,Y,T=[b+(c-a)*t*.5+(2*a-5*b+4*c-e)*t*t*.5+(3*b-a-3*c+e)*t**3*.5 for a,b,c,e in zip(points[max(i-1,0)],points[i],points[i+1],points[i+2])]
                u,v=local(X,Y);ang=radians(T-yaw);samples+=1
                for unit,off,l,w in [('stern',-635,1670,490),('wheel',-540,540,713),('bow',1440,410,421),('stem',2075,235,268)]:
                    A=rect(u+off*cos(ang),v+off*sin(ang),l,w,ang)
                    for k,B in solids.items():
                        g=gap(A,B)
                        low=min(low,(round(g,2),unit,k,i,j))
        out[direction]=[samples,low]
    return out
if __name__=='__main__':print(check())

