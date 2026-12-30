"""Hand-shaped masonry, gneiss and living veins for the pre-Fall ruin on the western cape.
Local axes in metres: x inland, y along the causeway, z above the gateway threshold.
"""
from w06_fen import *
from math import *
from w06_watch import boot,forge,turn
import random
from violet_finishes import coat
from pathlib import Path
C=(-1356000,617600,-1260)
def cm(p):return tuple(100*t for t in p)
def init():
    boot()
    for k in ('SmokeLarch','WaterOak','SplitAlder','WaxShakes','LichenTiles','FenLoam'):
        art.pal[k]=u.load_asset(dest+'/M_W06_'+k)
    for k in ('Flight','Nightglass','Seam','CapeGris','CapeMarl','VeinBark'):
        if eal.does_asset_exist(dest+'/M_W06_'+k):art.pal[k]=u.load_asset(dest+'/M_W06_'+k)
stone=['PortDampStone','PortCinder','PortDampStone','Reef','PortLichen','PortPewter','Reef']
wet=['PortLichen','PortGalena','PortDampStone','PortSmoke','PortCinder','PortDampStone']
def box(m,k,p,d,yaw=0,pitch=0):m.box(k,cm(p),cm(d),yaw,pitch)
def line(m,k,a,b,r,t=None,n=9):m.tube(k,cm(a),cm(b),100*r,100*(t if t is not None else r),n,k)
def stick(m,k,a,b,w,h=None):beam(m,k,cm(a),cm(b),100*w,100*(h or w))
def at(p,x=0,y=0,z=0):return p[0]+x,p[1]+y,p[2]+z
def local(p,c,t):return (*[u+v for u,v in zip(turn(p[:2],t),c[:2])],p[2]+c[2])
def facet(m,k,pts,inside,tint=None):
    m.face(k,[cm(p)for p in pts],cm(inside),tint)
def chip(m,k,c,d,a=0,rough=.08,shade=None,tilt=0):
    # Jointed limestone with broken corners, a bevel on the exposed upper arris.
    q=m.rng
    x,y,z=[v*.5 for v in d]
    ch=min(x,y,z)*q.uniform(.16,.42)
    r=rough*min(x,y,z)
    contour=[(-x+ch,-y),(x-ch,-y),(x,-y+ch),(x,y-ch),(x-ch,y),(-x+ch,y),(-x,y-ch),(-x,-y+ch)]
    def corner(i,j):
        X,Y=contour[i];f=(.89 if j==2 else 1.)
        return local((f*X+q.uniform(-r,r),f*Y+q.uniform(-r,r),[-z,z-.44*ch,z][j]+q.uniform(-r,r)+tilt*X),c,a)
    rings=[[corner(i,j) for i in range(8)]for j in range(3)]
    facet(m,k,rings[0],c,shade);facet(m,k,rings[-1],c,shade)
    for low,high in zip(rings,rings[1:]):
        for i in range(8):facet(m,k,[low[i-1],low[i],high[i],high[i-1]],c,shade)
def bluff(m,c,w,d,h,tilt,phase,rug=.13,cap=True):
    # Fracture planes run up through multiple strata. Lean them back into the hill.
    x,y,z=c;q=m.rng;layers=[]
    n=q.randint(7,11)
    r=[q.uniform(.79,1.22)for i in range(n)]
    for j,(f,t) in enumerate([(0,1.14),(.35,1.04),(.61,1.08),(.81,.95),(.97,.84),(1,.59)]):
        row=[]
        for i in range(n):
            a=phase+i*2*pi/n+.11*sin(j*1.4)
            radius=r[i]*t*q.uniform(1-rug,1+rug)
            row.append((x+tilt*f+cos(a)*w*radius,y+sin(a)*d*radius,z+h*f+w*(.23*cos(a)+q.uniform(-rug,rug))))
        layers.append(row)
    mat=q.choice(wet)
    for j,(a,b) in enumerate(zip(layers,layers[1:])):
        inside=(x+tilt*(.19+j*.18),y,z+h*(.18+.18*j))
        for i in range(n):
            k=q.choice([mat,mat,'PortDampStone','PortLichen'] if j<4 or not cap else ['PortLichen','PortSmoke','FenLoam'])
            for tri in [[a[i-1],a[i],b[i]],[a[i-1],b[i],b[i-1]]]:
                facet(m,k,tri,inside,q.uniform(.52,.92))
    for i in range(n):
        facet(m,'FenLoam' if cap else mat,[(x+tilt,y,z+h+.08*w),layers[-1][i],layers[-1][i-1]],(x+tilt,y,z+h*.5))
def cliffs(tide_open=False):
    m=Mesh(471011);q=m.rng
    # Keep the random stream and the sheer upper rock unchanged when opening
    # the small tide pool outside the lower gate.
    def shore(c,w,d,*args):
        x,y,_=c
        if tide_open and x-w*1.6<-45.8 and abs(y+52.64)<2.06+1.5*d:
            spare=Mesh(1);spare.rng=q
            bluff(spare,c,w,d,*args)
        else:bluff(m,c,w,d,*args)
    # Splayed faces drop from the west curtain down to a submerged bench.
    for j in range(43):
        y=-51+j*1.69
        rim=-21.8+sin(y*.17)*1.6+cos(y*.44)*1.6
        top=-.68+q.uniform(-1.54,.34)-max(0,y-7)*.81-max(0,-y-24)*.67
        w=q.uniform(2.2,4.4)
        bluff(m,(rim-10,y,-36),w,q.uniform(2.15,4.55),36+top,10,y)
        for i in range(2):
            a=6*i+q.uniform(-2,3)
            shore((rim-15-a,y+q.uniform(-1.8,1.8),-36),q.uniform(2.1,4.2),q.uniform(1.7,3.8),36+top-6-a-q.uniform(0,6),10-a*.5,y+i)
    for j in range(101):
        x=q.uniform(-21,-3.4);y=q.uniform(5.8,22)
        top=-.39-.35*sin(.54*x)-max(0,y-7)*1.07
        bluff(m,(x-1.6,y,-30),q.uniform(.92,2.1),q.uniform(1.6,3.5),30+top,1.34,x)
    for j in range(170):
        x=q.uniform(-56,-36);y=q.uniform(-60,52);w=q.uniform(.42,3.7)
        shore((x,y,-36),w,w*.72,q.uniform(3.2,5.7)+(w*1.22 if j%7==0 else .03),1.2,y,.17,False)
    for j in range(5):
        x=-56-j*7.4;y=-54-j*9
        shore((x,y,-37),3.7,5.1,8+j*1.28,1.5,j,.25,False)
    return m


def splitface(m,c,w,d,h,yaw,heavy=False):
    q=m.rng
    r=min(w,d,h)
    if r<.06:return
    k='CapeLime' if q.random()<.93 else 'CapeMarl'
    # Local XZ is the exposed bed face. Cuts run through to the next joint.
    W=w*.5;Z=h*.5
    b=r*(.26 if heavy else .155)
    u,v,j,l=[q.uniform(.28,1.14)*b for _ in range(4)]
    front=[(-W+u,-Z),(W-v,-Z),(W,-Z+v),(W,Z-l),(W-l,Z),(-W+j,Z),(-W,Z-j),(-W,-Z+u)]
    def row(s):
        return [local((x+q.uniform(-.05,.05)*b,s*(d*.5+q.uniform(-.28,.21)*b),z+q.uniform(-.12,.12)*b),c,yaw)for x,z in front]
    a=row(-1);t=row(1)
    shade=q.uniform(.64,.94)
    for i in range(len(a)):
        facet(m,k,[a[i-1],a[i],t[i],t[i-1]],c,shade*.72)
    for points,s in [(a,-1),(t,1)]:
        p=local((q.uniform(-.19,.19)*w,s*(d*.5+.35*b),q.uniform(-.19,.19)*h),c,yaw)
        for i in range(8):
            facet(m,k,[points[i-1],points[i],p],c,shade*q.uniform(.92,1.04))
def ashlar(m,c,w,d,h,yaw=0,battered=False):
    if getattr(m,'dressed',False):
        splitface(m,c,w,d,h,yaw,battered)
        return
    k=m.rng.choice(stone)
    if battered:chip(m,k,c,(w,d,h),yaw,.14)
    else:box(m,k,c,(w,d,h),yaw)
def course(m,x0,x1,y,z,tall,depth,broken=False):
    q=m.rng;x=x0
    while x<x1-.04:
        w=q.uniform(.47,1.094) if getattr(m,'dressed',False) else q.uniform(.68,1.56)
        if x1-x<w+.36:w=x1-x
        ashlar(m,(x+w*.5,y+q.uniform(-.041,.041),z+tall*.5),w-.009,depth+q.uniform(-.044,.05),tall+.006,q.uniform(-1.6,1.6),broken)
        x+=w
def ogive(m,c,r,d,band,steps=9,yaw=0):
    # The two arcs cross above the centre of the passage.
    a=.34*r
    for s in [-1,1]:
        last=None
        for i in range(steps+1):
            t=acos(a/(a+r))*i/steps
            p=local((s*((r+a)*cos(t)-a),0,(r+a)*sin(t)),c,yaw)
            if last:
                # The outer arris runs further than the inner one.
                dx,dy,dz=[u-v for u,v in zip(p,last)]
                stick(m,m.rng.choice(stone),at(last,-.078*dx,-.078*dy,-.078*dz),at(p,.078*dx,.078*dy,.078*dz),d,band)
            last=p
def gate(dressed=False):
    m=Mesh(47012);q=m.rng
    m.dressed=dressed
    for s in [-1,1]:
        for j in range(22):
            z=-1.52+j*.505
            edge=5.84+.3*cos(j*.32)+q.uniform(-.17,.34)
            if j>16:edge-=.44*(j-16)
            start=2.46 if z<3.42 else max(0,sqrt(max(0,3.23**2-(z-3.42)**2))-.72)
            if j>=19:start=q.uniform(.07,1.48)
            if start+.1<edge:course(m,*sorted([s*edge,s*start]),0,z,.505,3.55,j>16 or j%6==1)
        for side in [-1,1]:
            for j in range(9):
                z=j*.43
                chip(m,q.choice(stone),(s*2.39,side*1.72,z+.209),(.78 if j in [0,1,8] else .59,.84,.427))
                if j<8:line(m,'PortPewter',(s*2.106,side*2.061,z),(s*2.106,side*2.061,z+.427),.118,n=8)
            for j in range(22 if s<0 else 15):
                chip(m,q.choice(stone),(s*4.86,1.66*side,j*.48-.51),(1.38,1.67-.025*j,.493),q.uniform(-2.2,2.2))
        for j in range(10):chip(m,q.choice(stone),(s*2.41,0,j*.427-.58),(.51,3.7,.436))
    ogive(m,(0,0,3.55),2.42,3.98,.61,12)
    for s in [-1,1]:
        ogive(m,(0,s*2.02,3.55),2.41,.4,.59,14)
        ogive(m,(0,s*2.17,3.55),2.77,.27,.15,18)
        chip(m,'PortPewter',(0,s*2.088,6.73),(.52,.61,.89),0,.05)
    for j in range(10):
        course(m,-11,-5.3,-.13,j*.5-1.42,.51,2.1,j>=6)
        course(m,5,10-j*.21,-.54,j*.5-1.22,.51,2.53,j>=5)
    for j in range(15):
        p=(6.55+.24*j,-1.7-j*.62,-.88)
        for i in range(9+int(5*sin(j*.44))+j//3):
            ashlar(m,at(p,z=i*.54),1.9,.78,.55,20,i>7)
    if dressed:
        for s in (-1,1):
            for i in range(12):
                for x in [3.62,5.48]:
                    splitface(m,(s*x,2.025,.258+i*.509),.62,.49,.5,q.uniform(-2,2),True)
            for i in range(4):
                splitface(m,(s*4.86,2.34,6.51+.213*i),1.6-.177*i,.921-i*.131,.237,0,True)
        for j in range(4):
            ogive(m,(0,2.12+j*.026,3.55),2.262+j*.151,.347,.153,13)
        for s in [-1,1]:
            for i in range(8):splitface(m,(s*2.822,2.113,.25+i*.422),.32,.366,.417,0)
    return m

def turret(m,x,y,r,base,rows,split=True):
    q=m.rng;n=32 if split else 23
    for j in range(rows):
        z=base+(j+.5)*.49
        ledge=j in (6,rows-7,rows-6)
        d=1.09+max(0,(6-j)*.12)+(.52 if ledge else 0)
        if not split:d*=.79
        for i in range(n):
            loop=split and (8<j<13 or 22<j<26)
            angle=(i+(.0 if loop else .5*(j%2)))*360/n;t=radians(angle)
            if split:
                torn=abs(angle-(62+13*sin(.31*j)))<max(0,24+7*cos(.62*j)+q.uniform(-6,6) -max(0,13-j)*2.8)
                if torn or (j>27 and 0<=angle<21):continue
            elif j>15+6*sin(3*t) and 25<angle<176:continue
            if j>rows-4 and i%3==0 or j>rows-3 and i%5==1:continue
            rad=r+q.uniform(-.035,.035)+max(0,5-j)*.07
            def site(arm,up=0):return (x+cos(t)*(rad+arm),y+sin(t)*(rad+arm),z+up)
            w=(rad+d*.47)*2*tan(pi/n)+.016
            if loop and i in (0,10,14,22,28):
                for s in (-1,1):
                    ashlar(m,local((s*(w*.25+.055),0,0),site(0),angle+90),w*.5-.103,d+.185,.491,angle+90,True)
                continue
            ashlar(m,site(0),w,d+q.uniform(-.043,.044),.49,angle+90,ledge or j>=rows-4 or i%7==2)
            if j==rows-8 and i%2==0:
                for l in (0,1,2):ashlar(m,site(.57-l*.115,.117-.299*l),.52,.62,.31,angle+90,True)
def highcourt(postern=False,dressed=False):
    m=Mesh(47199);q=m.rng
    m.dressed=dressed
    turret(m,-14.5,-.4,4.76,-3,46)
    turret(m,-10,-24,3.04,-3,35,False)
    for i in range(23):
        for j in range(11+int(6*cos(i*.38))):
            ashlar(m,(-17+i*.27,-3-i*.99,-1.44+j*.51),1.42,1.08,.51,15,j>12)
    # East hall, four open traceries, a stepped parapet and a torn gable.
    for i in range(4):
        x=10.4+i*4.36
        for j in range(27):
            z=.18+j*.516
            if 15<=j<=21:
                gap=.89 if j<20 else (.81 if j==20 else .41)
                course(m,x-2.18,x-gap,-10,z,.52,1.68,j in (15,21))
                course(m,x+gap,x+2.18,-10,z,.52,1.68,j in (15,21))
            else:course(m,x-2.18,x+2.18,-10,z,.52,2.03 if j in (13,24) else 1.68,j>=25)
        ogive(m,(x,-10,10.38),.98,2.04,.37,7)
        for s in [-1,1]:
            for j in range(6):ashlar(m,(x+s,-9.17,8+j*.441),.35,.47,.45,0,True)
            for j in range(2):ashlar(m,(x+s*1.49,-10,14.31+j*.47),1.32,1.65,.49,0,True)
        for j in range(23):
            ashlar(m,(x-2.12,-9.02,.37+j*.54),1.14,2.85-.073*j,.552,0,j%6==3)
    for i in range(21):
        for j in range(round(27+10*cos(i*.29)-.43*i+q.uniform(-2,1.7))):
            if 11<=j<=16 and i in [6,7,14,15]:continue
            ashlar(m,(8.53,-10-i*1.03,.22+j*.52),1.84,1.06,.53,q.uniform(-1,1),j>=24 or i==0)
    for i in range(16):
        for j in range(round(22-17*sin(pi*i/16)+q.uniform(-1.5,2.5))):
            ashlar(m,(26.09+i*.64,-10-i*.84,1.68+j*.52),1.48,1.09,.52,37,j>15)
    turret(m,37.14,-23,3.69,.55,28,False)
    for i in range(31):
        for j in range(max(4,round(10+5*cos(.7*i)+2*sin(i*.36)+q.uniform(-1.5,1.5)))):
            if postern and i in (8,9,10) and j<12:continue
            ashlar(m,(-11+i*1.18,-26+sin(.16*i)*1.14,.28+j*.52),1.26,1.81,.53,0,j>10)
    if postern:
        ogive(m,(-.38,-24.86,3.98),1.83,2.07,.54,9)
        for s in (-1,1):
            for j in range(11):
                ashlar(m,(-.38+2.01*s,-24.87,.57+j*.482),.539,2.14,.48,0,True)
            for i in range(8):
                ashlar(m,(s*(3.43+i*.51),-25.21,1.11),.81,1.4,1.78,4,True)
        for i in range(4):ashlar(m,(-.38,-24.87,6.43+.392*i),4.43-.71*i,1.76,.401,1,True)
    return m


def spline(knots,steps=9):
    for i in range(len(knots)-1):
        for j in range(steps):
            t=j/steps
            yield tuple(b+t*.5*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*b-3*c+d-a))) for a,b,c,d in zip(knots[max(0,i-1)],knots[i],knots[i+1],knots[min(i+2,len(knots)-1)]))
    yield knots[-1]
def cross(a,b):
    x,y,z=a;u,v,w=b
    p=y*w-z*v,z*u-x*w,x*v-y*u
    l=hypot(*p) or 1
    return tuple(e/l for e in p)
def frames3(path):
    v=(.86,-1,.3)
    for i,p in enumerate(path):
        axis=[b-a for a,b in zip(path[max(0,i-1)],path[min(i+1,len(path)-1)])]
        n=cross(axis,v);v=cross(n,axis)
        yield p,n,v
def radial(p,n,v,t,r):return tuple(x+r*(y*cos(t)+z*sin(t)) for x,y,z in zip(p,n,v))
def vein(m,knots,w,strands):
    q=m.rng
    sp=list(spline(knots,8))
    runs=list(frames3(sp))
    for j in range(strands):
        f=j*2*pi/strands
        path=[];radius=[]
        for i,(p,n,v) in enumerate(runs):
            t=i/(len(sp)-1)
            phase=f+.48*sin(.16*i+3*f)+.51*cos(.21*i+f)+.111*i+.14*sin(.74*i+f)
            r=w*(1-.46*t)*min(1.05,(1-t)*9+.035)
            path.append(radial(p,n,v,phase,r*(.58+.22*sin(f+.17*i)) if j else .017))
            radius.append(r*(.215+.071*sin(.26*i+f) if j else .49))
        last=None;N=9
        skin='VeinBark'if j%3!=1 else 'Nightglass'
        for i,(p,n,v) in enumerate(frames3(path)):
            ring=[radial(p,n,v,2*pi*l/N,radius[i]*(1+.19*sin(l*4.5+f)+.15*sin(i*1.83+l)))for l in range(N)]
            if last:
                for l in range(N):
                    facet(m,skin,[last[l-1],last[l],ring[l],ring[l-1]],p,q.uniform(.58,.98))
                if j:
                    l=(j*3+i//5)%N
                    veinrad=min(.062,radius[i]*.16)
                    if sin(i*1.26+f*3)>.21 or i%13==0:
                        mid=tuple(.5*(a+b)+q.uniform(-.058,.058)for a,b in zip(last[l],ring[l]))
                        line(m,'Seam',last[l],mid,veinrad*.13,veinrad,4)
                        line(m,'Seam',mid,ring[l],veinrad,veinrad*.37,4)
                        if i%4==0:line(m,'Seam',mid,ring[l-1],veinrad*.59,.003,4)
                    if i%3==0:
                        line(m,'Nightglass',last[l-1],ring[l],veinrad*1.52,veinrad*.27,5)
            last=ring
def tendrils():
    m=Mesh(47812)
    vein(m,[(-49,15,-36),(-42,14,-30),(-38,10,-23),(-33,12,-18),(-27.6,10,-13),(-24,9,-7),(-21.2,6,-3.3),(-18,4,0),(-15.4,4.55,2),(-12.2,4,4),(-11.8,3.8,7.3),(-13.1,4,11.5),(-12.1,3.8,14.4),(-12.9,3.2,18.3),(-12,2.1,20.05)],2.65,8)
    vein(m,[(-41,13,-29),(-34,17,-20),(-25,17,-11),(-20,14,-8),(-15,12,-5),(-11,9,-2),(-9,6,1),(-9.8,2,4),(-9.2,0,8),(-11.5,1.3,11.6)],1.59,6)
    vein(m,[(-51,-3,-34),(-41,-1,-30),(-36,1,-21),(-31,5,-12),(-25,1,-4),(-22,1,-.4),(-19,2,2),(-17.7,3.45,7)],1.35,5)
    vein(m,[(-12,4,6),(-10,3.5,4.1),(-7,1.34,3),(-5.3,-1.62,5),(-4,-2,7.46),(-.7,-1.4,8.35),(4,-2.16,7.63),(6,-3.7,8.2),(7.5,-7.5,9),(8,-8,12),(7.3,-10,15)],1.23,6)
    vein(m,[(18,-4,2),(14,-5,3.42),(11,-6.7,5.1),(8.44,-7.18,7.3),(7,-7,8),(7.5,-9,10),(8,-10,12)],1.32,6)
    return m
def flight():
    m=Mesh(47024);q=m.rng
    for j,(x,y,z,s) in enumerate([(-9,2,18.8,1.08),(-7.3,2,15.95,.95),(-5.05,3,17.4,1.16),(-6,2.7,13.3,.81),(-7.92,1.65,10.16,.64),(-8.99,2.31,7.57,.36),(6.21,-6,12.76,.49),(5.4,-5,9.78,.44)]):
        a=q.uniform(-52,64);slope=q.uniform(-.37,.43);shade=.46+.067*j
        for row in range(3 if s>=1 else 1):
            chip(m,'Flight',(x,y,z+s*row*.744),(1.24*s,1.33*s,.86*s),a,.24,shade,slope)
        for i in range(q.randint(4,8)):
            f=q.uniform(.057,.28)*s
            chip(m,'Flight',(x+q.uniform(-1.68,1.68),y+q.uniform(-1.08,1.82),z+q.uniform(-1.9,1.7)),(f*1.1,f,f*1.28),q.uniform(0,180),.44,q.uniform(.35,.91),q.uniform(-.7,.7))
    return m


def panel(m,k,a,b,c,d):
    for p,s,t in [(a,b,c),(c,d,a)]:
        mid=[(x+y+z)/3 for x,y,z in zip(p,s,t)]
        facet(m,k,[p,s,t],at(mid,z=-3))
def fieldskin(data):
    m=Mesh(470907);q=m.rng
    for quad in data['apron']:panel(m,'FenLoam',*quad)
    positions,normals,shades,_=m.parts['FenLoam']
    gradients={}
    for p,n in zip(positions,normals):
        s=gradients.setdefault(tuple(p),[0,0,0])
        for i in range(3):s[i]+=n[i]
    for i,p in enumerate(positions):
        s=gradients[tuple(p)]
        normals[i]=[v/hypot(*s)for v in s]
        shades[i]=.81
    if data.get('soilOnly'):return m
    for k in ('trail','foot'):
        for i,(a,b) in enumerate(zip(data[k],data[k][1:])):
            for j in range(4):panel(m,'Roadstone' if j in [1,2] else 'PortLichen',a[j],a[j+1],b[j+1],b[j])
            if i%2==1:
                s=q.choice([0,4]);p=a[s]
                for _ in range(q.choice([0,0,1,2,3])):
                    f=q.uniform(.07,.31)
                    chip(m,q.choice(wet),at(p,q.uniform(-.26,.26),q.uniform(-.34,.34),-.031),(f*1.35,f,f*.65),q.uniform(0,180),.45)
    return m
def walkway(data):
    m=Mesh(470291);q=m.rng
    # True open barrels, piers, key stones and low broken breastwork.
    for y in [15,24,33]:
        for j in range(9):
            zz=-6.66+j*.5
            w=sqrt(max(0,3.55**2-(zz+.52+6.6)**2))
            if w>0:
                for s in [-1,1]:box(m,q.choice(wet),(0,y+s*(4.51+w)/2,zz+.25),(4.5,4.52-w,.511))
            else:box(m,q.choice(wet),(0,y,zz+.25),(4.5,9.04,.512))
        for s in [-1,1]:
            last=None
            for i in range(20):
                a=pi*i/19
                p=(2.18*s,y+3.46*cos(a),-6.64+3.46*sin(a))
                if last:stick(m,q.choice(stone),last,p,.47,.61)
                last=p
    for y in (10.49,19.5,28.5,37.5):
        for j in range(21):
            z=-6.87-.491*j
            box(m,q.choice(stone),(0,y,z),(4.54,2.1+.043*j,.496))
            for s in [-1,1]:
                ashlar(m,(s*2.15,y,z),1.01+.028*j,1.66+.056*j,.49,0,j in [0,1,7,8])
        for s in (-1,1):
            for j in range(8):
                ashlar(m,(2.25*s,y,-6.32+j*.52),1.35-.13*j,1.69-j*.07,.54,0,True)
    box(m,'PortGalena',(0,7.56,-4.06),(4.54,5.93,6.42))
    walk=data['bridge'];rows=[]
    for i,(x,y,z) in enumerate(walk):
        a,b=walk[max(0,i-1)],walk[min(i+1,len(walk)-1)]
        t=degrees(atan2(b[1]-a[1],b[0]-a[0]))
        rows.append((x,y,z,t))
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        X,Y,Z,T=a
        def p(t,w,h=0):
            x1,y1=turn((0,w),a[3]);x2,y2=turn((0,w),b[3])
            return ((a[0]+x1)*(1-t)+(b[0]+x2)*t,(a[1]+y1)*(1-t)+(b[1]+y2)*t,h+a[2]*(1-t)+b[2]*t)
        if Y<4.2:
            stick(m,'PortGalena',p(-.01,0,-.644),p(1.02,0,-.644),4.35,1.08)
        else:
            top=Z-.13
            d=2.26+Z if Y<37.13 else max(1.05,11.38-X*.69)
            stick(m,'PortDampStone',p(-.19,0,-.135-d*.5),p(1.19,0,-.135-d*.5),4.56,d+.13)
        stick(m,'Roadstone',p(-.21,0,-.16),p(1.21,0,-.16),4.59,.27)
        if Y>5 and X<13.32:
            for s in (-1,1):
                for j in range(1+int(sin(.3*i+s)>.11)+int(i%11==0)):
                    z=.119+j*.254
                    chip(m,q.choice(stone),p(.5,2.057*s,z),(dist(p(0,2.057*s),p(1,2.057*s))+.018,.53,.27),T,.132)
                if i%10==0:chip(m,q.choice(stone),p(.42,s*2.11,-.26),(.92,.78,.62),T,.145)
        n=q.choice([4,5,6]);cuts=[-2.27]+[4.54*j/n-2.27+q.uniform(-.21,.21) for j in range(1,n)]+[2.27]
        for j,(v,w) in enumerate(zip(cuts,cuts[1:])):
            t=(v+w)/2
            k=q.choice(['PortDampStone','PortCinder','PortDampStone','PortLichen','Reef'])
            stick(m,k,p(.017,t,-.053),p(.974,t,-.053),w-v-.019,q.uniform(.097,.125))
    # A tarred brass-caged waylamp, on a pier off the usable deck.
    for y,s in [(31,1),(8,-1)]:
        def tip(z):return (s*2.09,y,z-y*.025)
        chip(m,'PortDampStone',tip(.31),(.68,.75,.98))
        line(m,'PortTarOak',tip(.61),tip(2.56),.152,.11,11)
        for z in [.77,1.16,1.72,2.31,2.49,2.98]:line(m,'gold',tip(z),tip(z+.076),.16 if z<2.34 else .228,n=12)
        line(m,'PortGlow1',tip(2.53),tip(2.976),.123,n=10)
        for j in range(7):
            x=.188*cos(j*2*pi/7);v=.188*sin(j*2*pi/7)
            line(m,'iron',at(tip(2.54),x,v),at(tip(3.03),x,v),.018,n=5)
        line(m,'PortGreenCopper',tip(3.05),tip(3.37),.287,.033,10)
    return m


def cottage():
    m=Mesh(473044);q=m.rng
    wood=['SmokeLarch','WaterOak','PortShipwood','SplitAlder','PortTarOak']
    for i in range(7):
        course(m,-3.96,3.96,0,-2.17+i*.296,.3,6.52,i>4)
    for i in range(27):
        box(m,q.choice(wood[1:4]),(-3.77+i*.29,0,-.076),(.288,6.63,.151))
    for s in [-1,1]:
        x=s*3.76
        for j in range(13):
            box(m,q.choice(wood),(x,0,.112+j*.217),(.171,6.42,.22))
        for y in [-3.15,-1.7,-.08,1.52,3.15]:
            box(m,'PortTarOak',(x,y,1.497),(.38,.244,3.08))
            stick(m,'SplitAlder',(x,y,2.4),(x,y+.56 if y<0 else y-.56,2.89),.185,.147)
        for z in [.21,2.76]:
            box(m,'PortTarOak',(x,0,z),(.32,6.92,.21))
        for y in [-1.,1.61]:
            box(m,'SmokeLarch',(s*3.91,y,1.58),(.17,.95,1.145))
            box(m,'PortGlow1',(s*4.,y,1.58),(.035,.78,.901))
            for u in [-.44,0,.44]:box(m,'PortTarOak',(s*4.04,y+u,1.58),(.114,.077,1.04))
            for z in [1.08,1.58,2.08]:box(m,'Pitch',(s*4.04,y,z),(.132,.98,.066))
        y=s*3.17
        for j in range(14):
            z=.1+j*.209
            if s==1 and j<=10:
                for e in [-1,1]:box(m,q.choice(['Marl','Putty','Marl']),(e*2.236,y,z),(3.1,.179,.214))
            else:box(m,'Marl',(0,y,z),(7.55,.18,.211))
        for u in [-3.66,-2.99,-1.35,-.69,.69,1.35,2.99,3.66]:
            box(m,'PortTarOak',(u,y,1.465),(.16,.33,2.99))
        for e in [-1,1]:
            stick(m,'SmokeLarch',(e*3.67,y,.26),(e*3.,y,2.37),.29,.165)
            box(m,'PortTarOak',(e*2.17,y,.173),(2.98,.319,.22))
            box(m,'WaterOak',(e*2.17,y*1.04,1.52),(1.41,.2,1.433))
            box(m,'PortGlow0',(e*2.17,y*1.079,1.56),(1.093,.052,1.06))
            for i in range(4):box(m,'Pitch',(e*2.17-.563+i*.375,y*1.099,1.56),(.064,.102,1.171))
            for z in [1.03,1.54,2.09]:
                box(m,'Pitch',(e*2.17,y*1.099,z),(1.26,.157,.093))
            box(m,'PortShipwood',(e*2.17,y*1.1,.923),(1.49,.403,.136))
        box(m,'Pitch',(0,y*1.034,2.46),(7.64,.225,.213))
        for j in range(-16,17):
            t=2.78-abs(j)*.162
            box(m,q.choice(wood),(j*.216,y,2.93+t*.5),(.213,.18,t))
        for i in [-2,-1,0,1,2]:
            t=2.82-abs(i)*.78
            box(m,'PortTarOak',(i*1.074,y*1.044,2.89+t*.5),(.171,.23,t))
        box(m,'SmokeLarch',(0,y,2.89),(8.2,.43,.27))
        for x in [-2.26,2.26]:
            stick(m,'WaterOak',(x,y*1.045,2.895),(x*.525,y*1.045,4.52),.17,.145)
    for e in (-1,1):
        for j in range(26):
            y=(j-12.5)*.303
            a=(0,y,5.931-.21*cos(y*.725));b=(e*4.43,y,2.64-.19*cos(y*.725))
            stick(m,'SmokeLarch',a,b,.307,.184)
            if j%5==0:stick(m,'PortTarOak',at(a,z=-.17),at(b,z=-.17),.23,.22)
            for i in range(9):
                t=i/9;f=t+q.uniform(.115,.151)
                def seat(d,z):return tuple(x+(u-x)*d for x,u in zip(a,b))[:2]+(a[2]+(b[2]-a[2])*d+z,)
                stick(m,q.choice(['WaxShakes','SmokeLarch','LichenTiles','LichenTiles']),seat(t,.132),seat(f,.207),.308,.119)
        for y in (-4.01,4.01):
            stick(m,'WaterOak',(-e*.33,y,6.54),(e*4.62,y,2.78),.21,.25)
    for j in range(24):
        y=j*.34-3.98
        line(m,'PortTarOak',(0,y,6.12-.21*cos(y*.725)),(0,y+.34,6.12-.21*cos((y+.34)*.725)),.196,n=9)
    for i in range(12):
        chip(m,q.choice(wet),(2.14,-1.16,4.11+i*.242),(.89,.82,.253) if i not in (9,10) else (1.07,1.03,.24),q.uniform(-2.2,3))
    for x in [1.92,2.37]:line(m,'HarbourBrick',(x,-1.16,6.97),(x,-1.16,7.44),.17,.145,10)
    for i in range(10):
        y=3.675+i*.36
        chip(m,q.choice(stone),(0,y,-.235-i*.158),(2.11,.442,.442),0,.05)
    for x in (-1.09,1.09):
        line(m,'Pitch',(x,4.65,-1.16),(x,4.65,2.526),.106,n=9)
        stick(m,'SmokeLarch',(x,3.24,2.8),(x,4.96,2.53),.14,.186)
        stick(m,'WaterOak',(x,4.65,1.75),(x,3.91,2.584),.12)
        for y in [4.1,5.33,6.89]:
            z=-(y-3.68)*.443
            line(m,'WaterOak',(x,y,z-.57),(x,y,z+.92),.093,n=7)
        stick(m,'WaterOak',(x,3.69,.93),(x,7.01,-.54),.137)
    for i in range(15):stick(m,q.choice(wood),((i-7)*.192,3.29,2.95),((i-7)*.192,5.08,2.622),.186,.104)
    # Table by the fire, open threshold and a turned-back door.
    for i in range(6):box(m,'SmokeLarch',(-.647,3.05-i*.211,1.117),(.094,.205,2.21))
    for z in [.29,1.77]:box(m,'iron',(-.588,2.511,z),(.063,1.29,.083))
    box(m,'SaltOak',(1.83,.23,.844),(1.82,.909,.126))
    for x in [1.17,2.48]:
        for y in [-.06,.54]:box(m,'PortTarOak',(x,y,.4),(.126,.126,.839))
    for z in [.2,.67,1.26]:
        for x in [1.38,2.86]:chip(m,'Reef',(x,-2.67,z),(.56,.91,.63))
    for i in range(10):ashlar(m,(2.12,-2.67,1.74+.321*i),1.81,1.01,.329,0,True)
    box(m,'PortTarOak',(-2.76,-.88,.302),(1.37,2.35,.513))
    box(m,'Sailcloth',(-2.76,-.88,.617),(1.281,2.14,.217))
    box(m,'Wine',(-2.76,-.57,.733),(1.315,1.267,.1))
    return m


def enclosure(data):
    m=Mesh(472300);q=m.rng
    for route in data['fence']:
        for j,(a,b) in enumerate(zip(route,route[1:])):
            u=degrees(atan2(b[1]-a[1],b[0]-a[0]))
            for i in range(5):
                p=tuple((x+y)*.5 for x,y in zip(a,b))
                x,y=turn((.142 if i%2 else -.11,0),u)
                chip(m,q.choice(['Reef','PortLichen','PortPewter','Marl','PortDampStone']),at(p,x,y,-.185+.258*i),(.866,.799-.071*i,.327),u+q.uniform(-5,5),.26,tilt=(b[2]-a[2])*.86)
        for a in [route[0],route[-1]]:
            line(m,'Pitch',at(a,z=-.35),at(a,z=1.36),.138,.108,n=8)
            for z in [1.01,1.22]:line(m,'iron',at(a,z=z),at(a,z=z+.06),.127,n=8)
    # The croft threshold has one last stone let into the bank.
    chip(m,'Reef',local((0,7.254,-1.815),(22,2,2.1),28),(2.14,.431,.41),28,.04)
    for x,y,base in [(28.78,4.52,2.042),(29.98,2.08,2.655),(28.79,1.42,2.517)]:
        for i in range(4):
            for j in range(4-i):
                z=base+i*.232
                line(m,'PortShipwood',(x+j*.25+i*.12,y,z),(x+j*.25+i*.12-.093,y+1.24,z),.141,.121,9)
    return m
def flock(data):
    m=Mesh(47735);q=m.rng
    for idx,(x,y,z,az) in enumerate(data['sheep']):
        sc=.72 if idx in [2,6]else q.uniform(.89,1.08)
        def p(a,b,c):return local((sc*a,sc*b,sc*c),(x,y,z),az)
        def ball(k,c,r,t=0,sides=10,rings=6,crimp=.045):
            origin=p(*c);prev=None
            for i in range(rings+1):
                a=pi*(i/rings-.5);row=[]
                for j in range(sides):
                    ph=2*pi*j/sides
                    u,v,w=[r[l]*f*q.uniform(1-crimp,1+crimp)for l,f in enumerate((cos(a)*cos(ph),cos(a)*sin(ph),sin(a)))]
                    row.append(p(*at(c,u*cos(t)-w*sin(t),v,w*cos(t)+u*sin(t))))
                if prev:
                    for j in range(sides):
                        facet(m,k,[prev[j],prev[j-1],row[j-1]],origin)
                        facet(m,k,[row[j],prev[j],row[j-1]],origin)
                prev=row
        wool=q.choice(['Sailcloth','Shell','Putty'])
        ball(wool,(0,0,.616),(.636,.31,.37),0,17,11,.106)
        down=idx in [1,3,5]
        for s in (-1,1):
            for j in (-1,1):
                r=.348*s+j*.051
                ball(wool,(r,j*.145,.439),(.139,.136,.24))
                line(m,'Pitch',p(r,j*.159,.416),p(r+.067*s,j*.167,.004),sc*.056,sc*.033,n=7)
                ball('PortTarOak',(r+.071*s,j*.167,.033),(.059,.046,.069))
        ball(wool,(-.573,0,.577),(.121,.135,.17))
        h=.31 if down else .931
        ball(wool,(.469,0,(h+.63)*.5),(.213,.225,.327),.55 if down else -.5)
        ball('PortUmber',(.683,0,h),(.238,.127,.148),-.88 if down else -.71)
        ball('Pitch',(.8,0,h-.136),(.105,.114,.082))
        for s in (-1,1):
            ball('PortTarOak',(.587,s*.129,h+.114),(.092,.127,.041))
            ball('iron',(.703,s*.118,h+.029),(.021,.012,.018),sides=6,rings=4)
    return m


def tide(path):
    m=Mesh(472938);q=m.rng
    # Weathered stairs turn around the north face. Stone steps bear on corbelled masonry.
    for i,(a,b) in enumerate(zip(path,path[1:])):
        ang=degrees(atan2(b[1]-a[1],b[0]-a[0]))
        x,y,z=a
        def p(t,w,d):
            return local((t,w,d),a,ang)
        h=1.48 if i<75 else 2.71+min(6.7,max(0,(i-81)*.142),max(0,(300-i)*.205))
        if i%2==0:
            box(m,q.choice(['PortDampStone','PortCinder','Reef']),p(.204,0,-h*.5-.324),(1.196,2.14,h+.352),ang)
        box(m,q.choice(['CapeGris','CapeMarl','Reef']),p(0,0,-.196),(.464,2.31,.397),ang)
        for s in (-1,1):
            if i>=49 and i<283 and i%2==0:
                chip(m,q.choice(['CapeMarl','PortPewter','Reef']),p(.08,s*1.087,.014),(.732,.369,.56),ang,.143)
                if i%16==0:
                    chip(m,'CapeMarl',p(0,s*1.064,.511),(.583,.547,.578),ang,.21)
                    chip(m,'CapeGris',p(0,s*1.064,.834),(.631,.589,.124),ang,.12)
        if i>92 and i<277 and i%8==0:
            for s in [-1,1]:
                box(m,'PortLichen',p(.14,1.095*s,-.6*h),(1.13,.661,h*1.056),ang)
                for j in range(3):chip(m,'PortPewter',p(.14,1.091*s,-.81-j*.42),(1.21,.832,.435),ang)
        if i in (68,121,174,227,269):
            s=-1 if i%2 else 1
            line(m,'Pitch',p(0,s*1.03,-.33),p(0,s*1.03,1.33),.086)
            line(m,'PortGlow0',p(0,s*1.03,1.37),p(0,s*1.03,1.648),.091,n=7)
            for d in [1.32,1.623]:line(m,'gold',p(0,s*1.03,d),p(0,s*1.03,d+.067),.136)
            line(m,'PortGreenCopper',p(0,s*1.03,1.681),p(0,s*1.03,1.883),.16,.02)
    # Sea postern and the two chalk-like marks of the tide journal entry.
    c=(-42.71,-52.64,-31.61)
    for s in [-1,1]:
        for j in range(15 if s==1 else 12):
            ashlar(m,at(c,0,2.37*s,.459*j-1.561),1.346,2.088,.464,90,True)
            if j<9:ashlar(m,at(c,.36,3.54*s,.456*j-1.83),1.161,1.81,.478,90,True)
        for j in range(8):
            ashlar(m,at(c,-.47,1.664*s,j*.371-.488),.611,1.26,.381,90,True)
    ogive(m,at(c,z=2.24),1.64,2.28,.51,10,90)
    for i in range(6):
        chip(m,q.choice(['CapeMarl','CapeGris']),at(c,-.44,0,4.52+i*.373),(4.34-i*.47,1.54,.39),90,.17)
    for j in range(6):
        for i in range(3):
            chip(m,q.choice(stone),at(c,-1.77-.458*j,(i-1)*1.12,-.273-j*.166),(.514,1.171,.418),0,.021)
    for j in range(10):
        for i in range(5+(j%2)):
            chip(m,q.choice(wet),at(c,-6.29+.17*cos(j),j*1.24-5.01,-2.62+.424*i),(1.25,1.29,.451),q.uniform(-5,5),.2)
    for s in [-1,1]:
        for j in range(6):
            chip(m,q.choice(wet),at(c,-2.276-j*.841,s*2.52,-1.61),(.922,1.16,1.54),0,.21)
    for j in range(2):
        line(m,'Shell',at(c,-3.22,-.54,-.54+j*.035),at(c,-3.27,-.07,-.54+j*.035),.027,n=6)
    return m


def talus(data):
    m=Mesh(471403);q=m.rng
    for x,y,z,w,v in data['rim']:
        bluff(m,(x,y-.31*w,z-2.85*w),w,.87*w,2.7*w+v,w*.18,x,.18,False)
    for x,y,z,w in data['stones']:
        chip(m,q.choice(['CapeMarl','Reef','PortLichen','CapeGris','PortCinder']),(x,y,z+.13*w),(w*1.3,w*.84,w*.86),q.uniform(-45,160),.53,tilt=q.uniform(-.42,.42))
    # A missing tooth, exposed jambs and old hinges left in the gatehouse.
    for s in (-1,1):
        for j in range(3):
            chip(m,'CapeMarl',(s*3.13,1.93,.221+j*.422),(1.54-j*.26,.97-j*.13,.47),q.uniform(-3,3),.146)
        for z in (.62,2.83):
            line(m,'iron',(s*2.15,1.244,z),(s*1.929,1.244,z),.086)
            line(m,'iron',(s*1.913,1.244,z-.09),(s*1.913,1.244,z+.206),.053)
        for j in range(5):
            chip(m,'CapeMarl',(s*(2.86+j*.31),1.81,7.37+.21*sin(j)),(.517,.819,.537),q.uniform(-14,14),.3,tilt=-.23*s)
        for j in range(6):
            chip(m,'CapeGris',(s*4.86,1.83,6.12+j*.393+(.97 if s==-1 else 0)),(1.33-j*.096,1.46-j*.075,.42),q.uniform(-3,3),.222)
    # Drop a snapped string course above the torn outer face.
    for i in range(43):
        a=.33+i*.126
        if a<1.53 or 2.85<a<3.41:continue
        for z in (5.217,11.02):
            chip(m,q.choice(['CapeMarl','PortPewter','CapeGris']),(-14.5+5.33*cos(a),-.4+5.33*sin(a),z),(.706,.42,.196),degrees(a)+90,.088)
    for j in range(13):
        x=-19.12+q.uniform(.26,1.63)
        for i in range(6):
            chip(m,q.choice(wet),(x+j*.47,3.44+.198*j,.37*i+.091),(.8,.744,.423),q.uniform(-5,12),.23)
    return m

