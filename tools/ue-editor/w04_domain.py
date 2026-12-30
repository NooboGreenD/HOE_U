"""Baron's demesne. Horizontal plan in metres relative to the old gate axis."""
from math import *
CX,CY,ROT,ASPECT=906.,-252.,.286,1.805
def radial(x,y):
    u,v=x-CX,y-CY
    i,j=u*cos(ROT)+v*sin(ROT),(v*cos(ROT)-u*sin(ROT))/ASPECT
    return hypot(i,j),atan2(j,i)
def outline(r,a):
    return r*(1.+.037*cos(3*a+.76)+.032*sin(5*a+.224)+.015*sin(9*a-.82)+.011*cos(14*a))
def polar(r,a,z):
    r=outline(r,a)
    i,j=r*cos(a),r*sin(a)*ASPECT
    return (CX+i*cos(ROT)-j*sin(ROT),CY+i*sin(ROT)+j*cos(ROT),z)
def heightmap(d):
    def height(x,y):
        X,Y,Z,t=d['origin'];c=cos(radians(t));s=sin(radians(t))
        i,a=divmod((X+100*(x*c-y*s)-d['x'])/800.,1)
        j,b=divmod((Y+100*(y*c+x*s)-d['y'])/800.,1)
        q=d['grid'];i=int(i);j=int(j)
        assert 0<=i<len(q[0])-1 and 0<=j<len(q)-1
        return (q[j][i]*(1-max(a,b))+q[j+1][i+1]*min(a,b)+q[j][i+1]*max(a-b,0)+q[j+1][i]*max(b-a,0)-Z)*.01
    return height


N=240

turns=5
def tval(j):return pi+.078+j*tau/N
def depth(j):
    if j<=0:return -98.
    if j>=N*turns:return -298.
    i,k=divmod(j,N);idx=int(i)
    a=[116,86,158,109,66][idx]
    start,end=9,229
    q=max(start,min(k,end))
    return -98.-40*(i+(q-start-min(20,max(0,q-a+10)))/(end-start-20))
def ring(j,d=0,h=0):
    return polar(126.-20*j/N+d,tval(j),depth(j)+h)
def portal(i):
    j=N*i+[116,86,158,109,66][i]
    n=max(1,ceil(3.21/dist(ring(j,6),ring(j+1,6))))
    return j,n
def lanes():
    path=[ring(0,d)for d in [12,7]]
    path+=[ring(j)for j in range(N*turns+1)]
    path.extend([ring(N*turns,-11),(CX,CY,-298.)])
    paths={'Ramp':path}
    for i in range(5):
        j,n=portal(i)
        paths['Adit_%d'%i]=[ring(j,d) for d in (0,5,11,15,18)]
    return paths


def loading_surface(index,count):
    # Centreline grade of the raised, crowned apron at the upper end of the spiral.
    return .113+.194*sin(pi*index/(count-1))


# The cage axis follows the centreline of each excavation, in metres.
def incline(i):
    j,n=portal(i)
    a,b=ring(j,-6),ring(j,-5)
    t=degrees(atan2(b[1]-a[1],b[0]-a[0]))
    scale=dist(a,b)
    def p(d,z):return polar(126.-20*j/N-6+d/scale,tval(j),z)
    bottom=p(-4.65,depth(j))
    reach=max(0,20*i-5.8)*scale
    top=p(-4.65+reach,-97.947)
    return bottom,top,t,reach,4.65+23.8*scale,4.65+20*(i+1)*scale-reach

def machine_point(o,t,x,y,z):
    return o[0]+x*cos(radians(t))-y*sin(radians(t)),o[1]+x*sin(radians(t))+y*cos(radians(t)),o[2]+z

