"""PCG groups follow the roadside and leave the winding house access lanes open."""
from plan_w06_moor import *
from random import Random
q=Random(4509)
D=read('moor_toll')
def point(x,y):
    c=cos(radians(52));t=sin(radians(52))
    return 19.7+x*c-y*t,.4+x*t+y*c
def terrain(x,y):
    i,j=x*2+164,y*2+100;a,b=int(i),int(j)
    def row(k):return (1-j+b)*D[k][b][0]+(j-b)*D[k][b+1][0]
    return (1-i+a)*row(a)+(i-a)*row(a+1)
def exclusion(x,y,r):
    if abs(y)<5.51+r:return True
    if -24-r<x<1+r and 2-r<y<21+r:return True
    if 8-r<x<21.5+r and -14-r<y<14+r:return True
    if 1-r<x<45+r and abs(y)<7.46+r:return True
    if any(abs(x-u)<5.94+r and 3.5-r<y<24+r for u in (-51,11.25)):return True
    if abs(x+22.67)<3.47+r and 15.74-r<y<23+r:return True
    return False
out=defaultdict(list)
for i in range(620):
    a=q.uniform(-62,54);b=q.choice([-1,1])*q.uniform(5.96,32)
    if .34*sin(.14*a)+.24*cos(b*.43)+q.random()<.409:continue
    for _ in range(q.randint(4,14)):
        x=a+q.gauss(0,1.71);y=b+q.gauss(0,1.626)
        k=q.choices(['Heath','Tuft','Gorse','Thorn','Pine'],[5,7,5,.65,.38])[0]
        s=round(q.uniform(.34,.94),3)
        r=s*{'Heath':3.58,'Tuft':1.51,'Gorse':1.54,'Thorn':3.11,'Pine':4.64}[k]
        if exclusion(x,y,r+.23)or k=='Pine' and (y>-17 or x>-8):continue
        X,Y=point(x,y)
        if blocked('weigh',X,Y,r):continue
        wx,wy=xy('weigh',X,Y)
        if g.contains_xy(mask,wx,wy)or not inside(wx,wy):continue
        z=terrain(x,y)-.042
        out[k].append([round(wx,2),round(wy,2),round(height('weigh',0,0)+100*z,2),q.randint(0,359),s])
print({k:len(v)for k,v in out.items()})
store('moor_brush',out)
