"""Zasevye kit. All geometry is in metres relative to the gate axis."""
from w06_cliffkit import Mesh,art,init,box,line,stick,cm,facet,chip,local,at,merge
import unreal as u
from math import *
from pathlib import Path
import json, random
src=Path(__file__).resolve().parents[2]/'HOE/Saved/Zasevye'
def read(k):return json.loads((src/(k+'.json')).read_text(encoding='utf-8'))
def terrain(k):
    lo,f=read('floor_'+k)
    def height(x,y):
        a,b=x-lo,y-lo;i,j=int(a),int(b);c,d=a-i,b-j
        return (f[j][i]*(1-c)+f[j][i+1]*c)*(1-d)+(f[j+1][i]*(1-c)+f[j+1][i+1]*c)*d
    return height
def setup():
    init()
    art.pal['Rhythm']=u.load_asset('/Game/HOE/World/West/Zasevye/M_W04_Rhythm')
def mix(a,b,t):return tuple(x+(y-x)*t for x,y in zip(a,b))
def taper(m,key,pts,width,n=7):
    # Shared cross sections keep long roots closed around a bend.
    past=None
    for i,c in enumerate(pts):
        d=pts[min(i+1,len(pts)-1)];a=pts[max(i-1,0)]
        angle=atan2(d[1]-a[1],d[0]-a[0])
        r=width[i]
        row=[(c[0]-sin(angle)*r*cos(t*tau/n),c[1]+cos(angle)*r*cos(t*tau/n),c[2]+r*sin(t*tau/n))for t in range(n)]
        if past:
            for j in range(n):
                facet(m,key,[past[j-1],past[j],row[j],row[j-1]],mix(pts[i-1],c,.5))
        past=row

def shell(i):
    m=Mesh(1213+i);q=m.rng
    R,H,lean,twist=[(5.9,20.2,-1.7,-.31),(10.9,41.7,8.9,.7),(7.7,30.5,-4.1,.42)][i]
    # The hull passes below the soil and opens in layered faults toward the foot.
    def pos(j,v,outer=0):
        s=v*pi;g=j*tau/96+v*twist+.042*sin(j*.26+5*v)
        phi=j*tau/96
        a=R*max(.0001,sin(s))**.61*(1.17-.38*v)
        a*=1+.044*cos(3*phi+2*v)+.022*cos(8*phi-6*v)+.016*sin(19*phi+1.6*v)+.009*cos(34*phi-4*v)
        return (lean*(v**1.65)+(a+outer)*cos(g),-.17*lean*sin(s)+(.84*a+outer)*sin(g),v*(H+5)-5)
    layers=[(1-cos(pi*k/33))*.5 for k in range(34)]
    for j in range(96):
        for v,w in zip(layers,layers[1:]):
            inner=(lean*v**1.65,0,(H+5)*v-5)
            facet(m,'Nightglass',[pos(j,v),pos(j+1,v),pos(j+1,w),pos(j,w)],inner,.84+.072*sin(j*.41+v*6))
    # Interlocking plates taper out before the tip, with intermittent cyan in the clefts.
    for index in range(30):
        j=index*3.2+q.uniform(-.45,.45);top=q.uniform(.37,.97);bot=q.uniform(.02,.2)
        ridge=q.uniform(.09,.38);b=q.uniform(.68,1.52)
        steps=ceil((top-bot)*32)
        row=None
        for n in range(steps+1):
            t=n/steps;v=bot+(top-bot)*t
            g=j+1.1*sin(6*t+index)+.16*sin(t*21+index)
            h=sin(pi*t)**.63
            pts=[pos(g-b*h,v,-.055),pos(g-.27*b*h,v,ridge*h),pos(g+.64*b*h,v,.38*ridge*h),pos(g+b*h,v,-.06)]
            if row:
                for p in range(3):facet(m,['VeinBark','Nightglass','VeinBark'][p],[row[p],row[p+1],pts[p+1],pts[p]],(lean*v**1.65,0,v*(H+5)-5))
                if n>1 and v<.64 and (n+index*5)%11<6 and index%3!=0:
                    a=mix(row[0],row[1],.54);c=mix(pts[0],pts[1],.54)
                    line(m,'Rhythm',a,c,.021+(.64-v)*.057,.026,5)
            row=pts
    # Basal folds descending into the turf.
    for j in range(15):
        a=tau*(j+q.random()*.42)/15
        h=q.uniform(.18,.37)
        arr=[]
        for n in range(11):
            v=n/10
            x,y,z=pos(96*a/tau,h*(1-v)+v*.11,.91*v)
            arr.append((x+cos(a)*v*v*R*.94,y+sin(a)*v*v*R*.94,z-.87*v))
        taper(m,'VeinBark',arr,[.067+R*.104*sin(pi*n/12)**1.5 for n in range(11)],8)
    return m

def roots(i,k):
    m=Mesh(412+i);q=m.rng;z=terrain(k)
    paths=[]
    def sprig(points,rad,lit,skin):
        radii=[];centers=[]
        for j,(x,y) in enumerate(points):
            t=j/(len(points)-1)
            w=rad*((1-t)**1.46*.91+.09)*(.94+.11*sin(j*1.52))
            r=hypot(x,y)
            if r>18:w=min(w,.33 if r<43 else .24)
            y0=z(x,y)
            h=y0-.17*w-.04*max(0,(t-.82)/.18)
            if x>16 and abs(y)<3.15:h-=.57
            centers.append((x,y,h));radii.append(w)
        taper(m,skin,centers,radii,8 if rad>.65 else 5)
        if lit:
            for j in range(1,len(points)):
                if (j*7+lit)%19>15 or radii[j]<.047:continue
                a,b=[at(centers[l],z=radii[l]*.995)for l in (j-1,j)]
                r=min(.068,radii[j]*.14)
                line(m,'Rhythm',a,b,r,r*.79,4)
        paths.append(points)
    for n in range(8):
        a=radians(22.5+45*n)
        D=26 if n%2 else 33
        L=[q.uniform(87,151),q.uniform(101,193),q.uniform(95,154)][i]
        sign=q.choice([-1,1]);phase=q.uniform(0,tau)
        pts=[]
        steps=int((L-4)/1.82)
        for j in range(steps+1):
            r=4+(L-4)*j/steps
            b=(min(1,abs(r-D)/10))*(min(4.2,r*.18)*sin(phase+r*.184)+.51*sin(r*.7+phase)+max(0,r-42)*.15*sin(r*.061+phase))
            pts.append((r*cos(a)-sin(a)*b,r*sin(a)+cos(a)*b))
        sprig(pts,q.uniform(.89,1.49),n+1,'VeinBark')
        for u0 in range(q.randint(4,6)):
            j=int(q.uniform(2,min(22,len(pts)-2)))
            x,y=pts[j];g=a+sign*q.uniform(.27,1.16);sign=-sign
            child=[(x,y)]
            for l in range(q.randint(6,23)):
                g+=q.uniform(-.32,.32)
                x+=1.36*cos(g);y+=1.36*sin(g)
                child.append((x,y))
            sprig(child,q.uniform(.12,.33),u0%2,'Nightglass')
        for j in range(4):
            g=a+q.uniform(-.35,.35)
            p=[(r*cos(g+.072*sin(r*.23+j)),r*sin(g+.072*sin(r*.23+j))) for r in range(4,q.randint(16,37),1)]
            sprig(p,q.uniform(.19,.62),j%2,'Nightglass')
    (src/(k+'_veins.json')).write_text(json.dumps(paths))
    return m


def house(n):
    m=Mesh(14340+n);q=m.rng
    R=[4.28,4.35,3.98,4.52,4.12][n]
    B=[6.13,5.51,6.12,5.78,5.95][n]
    H=[5.55,4.1,5.38,4.5,6.07][n];peak=H+R*.795
    face=['PortDun','PortLimewash','Marl','PortDun','PortLimewash'][n]
    wall=['Reef','PortDampStone','PortPewter','Reef','PortCinder','PortLichen']
    timber='WaterOak'
    box(m,'PortDampStone',(0,0,-.856),(R*2+.6,B*2+.6,1.96))
    for j in range(13):
        box(m,q.choice(['SmokeLarch','WaterOak']),(0,(j-6)*B/6.5,.146),(R*2,B/6.5-.017,.093))
    # Stone bond at the corners, tall broken gables, open doorway facing the seed.
    for side in (-1,1):
        for gable in [True,False]:
            L=R if gable else B
            def pos(w,h,u=0):return (w,side*(B+u),h) if gable else (side*(R+u),w,h)
            def timberbox(k,w,h,l,b,d,off=0):
                box(m,k,pos(w,h,off),(l,d,b) if gable else (d,l,b))
            span=round(2*L/.72)
            for i in range(span):
                a=-L+2*L*(i+.5)/span
                door=not gable and side==1 and abs(a)<.89
                window=(abs(abs(a)-3.30)<.72 if not gable else abs(a)<.83)
                top=peak-.795*abs(a) if gable else H
                cut=((a+L)/(2*L) if (n+side)%3==0 else (L-a)/(2*L))
                if n==1 and side==1 or n==3 and gable and side==-1:top=min(top,1.1+cut*5.2+q.uniform(-.45,.62))
                elif cut<.30 and not gable and n!=4:top=min(top,H-1.6+cut*6+q.random()*.43)
                elif gable and n in (1,2):top-=q.random()*.84
                for lo,hi in ([(2.82,top)] if door else [(.09,1.17),(2.72,top)] if window else [(.09,top)]):
                    if hi<=lo+.01:continue
                    timberbox(face,a,(lo+hi)/2,2*L/span+.008,hi-lo,.36)
            for h in range(5):
                x=-L-.16
                while x<L+.15:
                    length=min(L+.16-x,q.uniform(.51,1.18))
                    w=x+.5*length
                    if not(side==1 and not gable and abs(w)<1.02+length*.43) and length>.08:
                        timberbox(q.choice(wall),w,.01+.233*h,length-.02,.222,q.uniform(.18,.26),.146)
                    x+=length
            for w in ([0] if gable else [-3.3,3.3]+([0]if side==1 else [])):
                door=w==0 and not gable
                for sign in (-1,1):
                    timberbox(timber,w+sign*(1.07 if door else .74),1.51 if door else 1.94,.18,2.77 if door else 1.78,.53)
                for z in ([2.83] if door else [1.13,2.78]):timberbox('SmokeLarch',w,z,2.61 if door else 1.94,.21,.56)
                if not door and q.random()<.66:
                    for jj in range(3):
                        stick(m,'Pitch',pos(w-.84,1.36+.45*jj,.269),pos(w+.81,1.72+.35*jj,.31),.075,.23)
            if gable:
                stick(m,timber,pos(-R,H),pos(0,peak),.245,.23)
                stick(m,timber,pos(R,H),pos(0,peak),.245,.23)
                timberbox('Pitch',0,H,2*R,.21,.42)
                timberbox(timber,0,H+1.49,.195,3.03,.44)
            else:
                for yy in [-B,-1.62,1.62,B]:
                    timberbox('Pitch',yy,H*.5,.23,H+.14,.51)
                timberbox(timber,0,H,2*B+.37,.19,.52)
                if H>5:
                    timberbox(timber,0,3.33,2*B,.18,.51)
                    for sg in (-1,1):
                        stick(m,'SmokeLarch',pos(sg*(B-.12),3.38,.22),pos(sg*3.13,H-.04,.22),.15,.151)
    # Individual courses stop at a different broken line on each slope.
    for side in [-1,1]:
        for j in range(13):
            y=(j-6)*B/6
            stick(m,'SmokeLarch',(0,y,peak+.03),(side*(R+.53),y,H-.38),.164,.19)
        for row in range(14):
            x=(R+.57)*(row+.52)/14
            f=(B+.53)/11
            for j in range(-11,11):
                y=f*(j+.5)
                breach=1.1*sin(1.43*y+n)+.63*cos(4.5*x)
                if (y-.75*(n-2))**2+(x-2.9)**2*.81 < [2.4,8.,4.7,6.,.95][n]+breach:continue
                if n==1 and side==1 and y<-2.6+.5*breach:continue
                k=q.choice(['PortFired','PortFired','PortFired','PortUmber','PortRedEarth'])if n!=2 else q.choice(['PortCinder','Shale','PortGalena'])
                box(m,k,(side*x,y,peak-.795*x+.224+q.uniform(-.017,.017)),((R+.57)*1.28/14+.124,f+.003,.108),0,-side*38.5)
    line(m,'Pitch',(0,-B-.67,peak+.22),(0,B+.67,peak+.22),.18,.17,7)
    if n!=3:
        for i in range(11):
            box(m,q.choice(wall+['PortFired']),(-1.61,B-1.06,peak-2.37+i*.326),(.87+q.uniform(-.02,.04),.91,.328))
    for j in range(26):
        y=q.uniform(-B,B);x=q.choice([-1,1])*(R+q.uniform(.31,1.31))
        if x>0 and abs(y)<1.65:continue
        chip(m,q.choice(wall),(x,y,.04),(q.uniform(.22,.75),q.uniform(.17,.61),q.uniform(.17,.44)),q.randrange(180),.16)
    for j in range(3):
        y=q.choice([-1,1])*q.uniform(2.4,4.85)
        root=[(R+2.52,y+.73,-.03),(R+.45,y,.33),(R+.22,y-.4,1.42),(R+.2,y+.04,2.36),(R+.3,y+.55,3.46),(R+.135,y+.65,4.13)]
        for idx,(p,b) in enumerate(zip(root,root[1:])):
            line(m,'VeinBark',p,b,.234-.04*idx,.207-.04*idx,7)
            if j==0:line(m,'Rhythm',at(p,x=.192-.035*idx),at(b,x=.168-.033*idx),.028,.013,4)
    return m

def airborne():
    m=Mesh(705)
    # One tint per fragment drives coherent bobbing across its vertices.
    for j in range(19):
        q=m.rng
        g=(j+1)*tau/21+.08
        r=q.uniform(38,48);x,y=r*cos(g),r*sin(g)
        z=q.uniform(10.3,17.8)
        shade=q.uniform(.07,.96)
        n0=len(m.parts.get('Flight',([],))[0])
        if j==5:
            for i in range(7):box(m,'Flight',(x,y+(i-3)*.286,z),(3.3,.27,.12),0,-8)
            for sign in (-1,1):
                for h in range(3):box(m,'Flight',(x,y+sign*.94,z+.21+h*.19),(3.2,.085,.157),0,-8)
                for o in (-1,1):
                    def rim(i):
                        return x+o*1.14+.62*cos(i*pi/10),y+sign*1.11,z-.32+.62*sin(i*pi/10)-o*.158
                    for i in range(20):
                        stick(m,'Flight',rim(i),rim(i+1),.115,.115)
                        if i%2==0:stick(m,'Flight',rim(i),rim(i+10),.049,.057)
        elif j%3==0:
            tilt=q.uniform(-40,50)
            for a in range(q.randint(4,8)):
                box(m,'Flight',(x,y+a*.32,z),(q.uniform(1.7,3.3),.295,.133),0,tilt)
        else:
            chip(m,'Flight',(x,y,z),(q.uniform(.52,1.85),q.uniform(.51,1.16),q.uniform(.28,.99)),q.randrange(180),.26,tilt=q.uniform(-.39,.38))
        sh=m.parts['Flight'][2]
        sh[n0:]=[shade]*(len(sh)-n0)
    return m


def enclosure():
    m=Mesh(1601)
    for x in (-3.15,0):
        line(m,'PortDampStone',(x,0,-.8),(x,0,.32),.34,.27,8)
        line(m,'Pitch',(x,0,.18),(x,0,1.96),.148,.125,8)
        for z in (.35,.78,1.56,1.94):line(m,'gold',(x,0,z-.071),(x,0,z+.055),.165,.156,9)
        line(m,'PortGreenCopper',(x,0,1.98),(x,0,2.38),.167,.02,6)
    for i in range(-8,9):
        x=i*.362
        if abs(x)<.14:continue
        z=1.28-.24*abs(sin(x))
        stick(m,'SmokeLarch',(x,0,.12),(x,0,z),.086,.1)
        line(m,'iron',(x,0,z),(x,0,z+.21),.085,.007,4)
    for h in (.28,.86):
        box(m,'Pitch',(0,0,h),(6.31,.102,.107))
    for sign in (-1,1):
        for i in range(10):
            def f(j):return (sign*3.15*j/10,0,1.73-.27*sin(j*pi/10))
            line(m,'copper',f(i),f(i+1),.029,.03,5)
    return m
def instrument():
    m=Mesh(409)
    for i in range(3):
        a=i*tau/3;x,y=cos(a),sin(a)
        end=(x*.112,y*.112,3.8)
        line(m,'WaterOak',(x*1.52,y*1.52,-.19),end,.114,.079,8)
        for f in (.1,.86,.92):
            line(m,'gold',mix((x*1.52,y*1.52,-.19),end,f),mix((x*1.52,y*1.52,-.19),end,f+.033),.134,.13,8)
    line(m,'PortGreenCopper',(0,0,3.46),(0,0,3.79),.24,.24,10)
    line(m,'gold',(0,0,3.79),(0,0,4.27),.19,.01,8)
    for j in (-1,1):
        line(m,'iron',(0,.112*j,1.16),(0,.111*j,3.63),.021,n=5)
        for i in range(18):
            def rim(t):return (.29*cos(t*tau/18),.1*j,3.11+.29*sin(t*tau/18))
            stick(m,'gold',rim(i),rim(i+1),.061)
            if i%3==0:stick(m,'gold',rim(i),(0,j*.1,3.11),.034)
    for h,d,r,k in [(1.52,1.68,.22,'gold'),(.97,1.51,.138,'Rhythm'),(.8,.98,.249,'gold')]:
        line(m,k,(0,0,h),(0,0,d),r,n=12)
    return m


def lane(k):
    m=Mesh(194+ord(k[1]));q=m.rng
    path=read('lane_'+k)
    last=None
    for i,(x,y,z,t,w,lo,l,r,hi)in enumerate(path):
        if k=='P2' and 991.8<x<1041:
            last=None
            continue
        raiseby=.062-max(0.,1-min(i,len(path)-1-i)/5)*.136
        def P(v,u):return (x-v*sin(t),y+v*cos(t),u)
        row=[P(-w-.205,lo-.186),P(-w,lo+raiseby-.024),P(-w*.657,l+raiseby-.019),P(-.47*w,l+raiseby-.017),
            P(0,z+raiseby+.013),P(.47*w,r+raiseby-.017),P(.657*w,r+raiseby-.019),P(w,hi+raiseby-.024),P(w+.205,hi-.186)]
        if last:
            for j in range(8):
                mat='FenLoam' if j in [0,7] else 'PortLichen' if j in [1,6] else 'PortDampStone' if j in [2,5] else 'Reef'
                if k=='J1':mat='FenLoam' if j in [2,3,4,5] else 'PortLichen'
                if k=='P3'and j in (3,4):mat='PortCobble'
                facet(m,mat,[last[j],last[j+1],row[j+1],row[j]],P(0,z-2.))
        if q.random()<.232:
            n=q.choice([1,7])
            for _ in range(q.randint(2,5)):
                s=q.uniform(.052,.172)
                box(m,q.choice(['Reef','PortLichen','PortDampStone']),at(row[n],q.uniform(-.31,.31),q.uniform(-.24,.24),-.013),(s,s*.75,s*.44),q.uniform(-80,80))
        last=row
    return m

# Midpoint of the existing river. Deck ends outside both cut banks.
def arch(x):return .082+.93*(1-(x/26.5)**2)
def footbridge():
    m=Mesh(1819);q=m.rng
    def top(x,y,h):return x,y,h+arch(x)
    for i in range(212):
        x=-26.5+.25*i
        sl=degrees(atan2(arch(x+.25)-arch(x),.25))
        mat=q.choice(['WaterOak','SmokeLarch','WaterOak','SplitAlder'])
        box(m,mat,top(x+.125,0,-.077),(.244,4.52+q.uniform(-.072,.09),.154),0,sl)
        for side in (-1,1):
            box(m,'iron',top(x+.125,side*1.751,.003),(.06,.063,.016),0,sl)
    for i in range(20):
        x=-26.5+2.65*i
        stick(m,'Pitch',top(x,0,-.235),top(x+2.65,0,-.235),4.39,.18)
        for side in (-1,1):
            y=side*2.087
            stick(m,'PortTarOak',top(x,y,-.374),top(x+2.65,y,-.374),.32,.435)
            for h,w in ((.41,.112),(1.096,.152)):
                stick(m,'SmokeLarch',top(x,y,h),top(x+2.65,y,h),w,.117)
            for j in range(2):
                start=x+1.325*j
                stick(m,'WaterOak',top(start,y,.41 if j else 1.075),top(start+1.325,y,1.075 if j else .41),.072,.084)
    for i in range(21):
        x=-26.5+2.65*i
        for side in (-1,1):
            y=side*2.087
            box(m,'PortTarOak',top(x,y,.391),(.22,.224,1.858))
            for z in (.08,1.184):box(m,'PortGreenCopper',top(x,y,z),(.254,.257,.102))
            if i in (0,10,20):
                line(m,'Pitch',top(x,y,1.28),top(x,y,2.38),.107,.079,8)
                for key,z,b,r,s in [('gold',2.318,2.438,.107,.194),('light',2.438,2.87,.154,.167),('PortGreenCopper',2.86,3.126,.238,.012)]:
                    line(m,key,top(x,y,z),top(x,y,b),r,s,8)
                for a in range(4):
                    p=top(x+.153*cos(a*pi/2),y+.153*sin(a*pi/2),2.431)
                    stick(m,'iron',p,at(p,z=.46),.029)
            if i%2:continue
            base=arch(x)-.53
            box(m,'WaterOak',(x,0,base),(.336,5.63,.304))
            line(m,'PortTarOak',(x,y,-5.911),(x,y,base),.251,.211,10)
            for z in (-1.,base-.24):line(m,'iron',(x,y,z-.087),(x,y,z+.065),.257,.244,10)
            stick(m,'SmokeLarch',(x,y,base-1.42),(x,.23*side,base),.203,.215)
            for end in (-1,1):
                if abs(x+2.284*end)<26.5:stick(m,'SmokeLarch',(x,y,base-1.62),top(x+2.284*end,y,-.419),.223,.19)
    for end in (-1,1):
        for j in range(5):
            box(m,'PortDampStone',(end*25.55,(j-2)*.97,-.593),(1.925,.959,1.012))
    return m

def lamp(m,o,h=.54):
    a=h/.54
    for key,z,b,r,s in [('PortGreenCopper',0,.072,.126,.159),('light',.072,.41,.119,.133),('gold',.41,.52,.176,.052),('Pitch',.52,.62,.064,.061)]:
        line(m,key,at(o,z=z*a),at(o,z=b*a),r*a,s*a,10)
    for i in range(4):
        p=at(o,.12*a*cos(i*pi*.5),.12*a*sin(i*pi*.5),.054*a)
        stick(m,'iron',p,at(p,z=.368*a),.019*a)

def keg(m,p,r,t,cap=True):
    for i in range(12):
        def stave(j,z):
            a=tau*(j+.023)/12;w=r*(.866+.134*sin(pi*z))
            return at(p,w*cos(a),w*sin(a),z*t)
        for z,h in ((0,.45),(.45,1.)):
            facet(m,'SmokeLarch'if i%3 else 'WaterOak',[stave(i,z),stave(i+1,z),stave(i+1,h),stave(i,h)],at(p,z=.51*t))
    for z in (.09,.77):
        line(m,'Pitch',at(p,z=z*t),at(p,z=(z+.09)*t),r*.974,r*.99,12)
    if cap:line(m,'SplitAlder',at(p,z=t*.958),at(p,z=t),r*.866,n=12)
    else:line(m,'Pitch',at(p,z=t*.65),at(p,z=t*.73),r*.894,n=12)

def counter(m,p,mode=0):
    q=m.rng
    def P(*v):return at(p,*v)
    for x in (-.323,.323):
        for y in (-.84,.84):
            stick(m,'PortTarOak',P(x,y,-.211),P(x,y,.788),.117)
            box(m,'gold',P(x,y,.734),(.146,.146,.067))
        box(m,'WaterOak',P(x,0,.678),(.081,1.833,.165))
    for i in range(5):box(m,'SmokeLarch'if i%3 else 'SplitAlder',P((i-2)*.173,0,.819),(.168,2.025,.091))
    for y in (-.83,.83):box(m,'WaterOak',P(0,y,.371),(.72,.106,.114))
    for i in range(7):
        box(m,'Sailcloth',P(.035,-.14,.875+i*.009),(.56,.408,.008),q.uniform(-12,16))
    for i in range(4):
        x,y=(-.2+i*.114,.27+i*.105)
        if mode==1:
            line(m,'gold',P(x,y,.867),P(x,y,.941),.057,.069,8)
            line(m,'Rhythm',P(x,y,.941),P(x,y,1.198),.034,.037,7)
            line(m,'gold',P(x,y,1.198),P(x,y,1.233),.053,n=7)
        else:
            line(m,'PortDun',P(x,y,.931),P(x+.14,y+.32,.936),.064,n=10)
            line(m,'Wine',P(x+.063,y+.144,.933),P(x+.079,y+.18,.933),.07,n=10)
    if mode==0:
        for i in range(3):box(m,'Wine'if i%2 else 'Woad',P(0,-.728,.917+i*.113),(.415,.403,.108),i*9)
        for i in range(7):
            box(m,'Sailcloth',P(.047,-.728,1.069),(.417,.347,.164),9)
            box(m,'Pitch',P(.047,-.902+.05*i,1.152),(.185,.008,.003),9)
        line(m,'gold',P(.273,.115,.868),P(.273,.115,.991),.069,.048,10)
        line(m,'Sailcloth',P(.273,.115,.991),P(.368,.22,1.301),.018,.006,6)
    else:
        lamp(m,P(0,-.79,.874),.393)
        for j in range(3):box(m,'Nightglass',P(.274,.631+j*.119,.954),(.075,.115,.183),j*27,19)
def writing():
    m=Mesh(733)
    counter(m,(0,0,-.45))
    return m

def seep():
    m=Mesh(623);q=m.rng
    for i in range(6):
        w=q.uniform(.092,.216)
        pts=[((i-2.5)*.117+.081*sin(i+.59*j),j*.25-2.125,-.206+.217*sin(pi*j/17)+.058*cos(.54*j+i))for j in range(18)]
        radii=[w*(.36+.7*sin(pi*j/17))for j in range(18)]
        taper(m,'VeinBark'if i%2 else 'Nightglass',pts,radii)
        for j in range(1,len(pts)):
            if (i+j*3)%11==0:continue
            line(m,'PortGreenCopper',at(pts[j-1],z=.99*radii[j-1]),at(pts[j],z=.99*radii[j]),.013,n=4)
    for y in (-1.24,1.24):
        for x in (-.43,.43):
            line(m,'Pitch',(x,y,-.45),(x,y,.27),.052,n=6)
            line(m,'gold',(x,y,.251),(x,y,.339),.069,n=6)
        for i in range(10):
            def P(t):return .43*cos(pi*t/10),y,.042+.348*sin(pi*t/10)
            stick(m,'PortGreenCopper',P(i),P(i+1),.072,.047)
    return m

def pavilion(kind):
    m=Mesh(1024+kind);q=m.rng
    R,B,H,T=[(3.21,4.12,2.11,4.34),(2.83,3.55,1.98,3.71),(3.12,3.84,2.07,4.08),(3.19,3.98,2.18,3.87)][kind]
    canvas=['Sailcloth','PortDun','PortLichen','PortSmoke'][kind]
    band=['Wine','PortUmber','PortGreenCopper','PortRedEarth'][kind]
    # Cut cloth panels. Battens pull up the edges, the fabric hangs between.
    def cloth(key,poly,inside):
        facet(m,key,poly,inside)
        outside=tuple(sum(p[i] for p in poly)*2/len(poly)-inside[i]for i in range(3))
        rev=[tuple(x+(inside[i]-x)*.005 for i,x in enumerate(p))for p in poly]
        facet(m,key,rev,outside)
    for side in range(4):
        reach,w=(R,B)if side%2==0 else (B,R)
        sign=1 if side<2 else -1
        def wall(f,z,r=0):return (sign*(reach+r),f*w,z) if not side%2 else (f*w,sign*(reach+r),z)
        def panel(i,t):
            f=i/12
            low=wall(f,H-.181*(1-(abs(f)))+.041*cos(i*pi*.5),.136)
            peak=(0,f*B*.36,T-.16*(1-abs(f)))if not side%2 else (0,sign*B*.36,T)
            P=mix(low,peak,t)
            return at(P,z=-.36*sin(t*pi)+.051*cos(i*.5*pi)*(1-t))
        for i in range(-12,12):
            for j in range(5):
                a=j*.2;b=a+.2
                poly=[panel(i,a),panel(i+1,a),panel(i+1,b)]
                if j<4 or not side%2:poly.append(panel(i,b))
                cloth(band if i in (-12,11) or j==4 else canvas,poly,(0,0,.7))
                if i%4==0:line(m,'WaterOak',panel(i,a),panel(i,b),.021,n=5)
            a,b=panel(i,0),panel(i+1,0)
            cloth(band,[a,b,at(b,z=-.161),at(a,z=-.162)],(0,0,.73))
            if kind==3 and side in (0,1,3):continue
            if side==0 and -4<=i<4:continue
            def flap(j,l):
                wave=cos(j*pi*.53+.33)
                return wall(j/12,[-.51,.27,1.14,H+.12][l],(.026+.038*wave)*(3.-l))
            for j in range(3):cloth(canvas if j else band,[flap(i,j),flap(i+1,j),flap(i+1,j+1),flap(i,j+1)],(0,0,1))
            if i%4==0:line(m,'PortUmber',flap(i,0),flap(i,3),.019,n=5)
        for f in (-.99,.99):
            p=wall(f,H+.07)
            line(m,'PortTarOak',wall(f,-.68),p,.084,.063,8)
            line(m,'gold',at(p,z=-.22),p,.086,n=8)
        line(m,'SmokeLarch',wall(-1,H-.14),wall(1,H-.14),.061,n=8)
    for side in (-1,1):
        p=(0,side*B*.36,T+.117)
        line(m,'WaterOak',(0,side*B*.36,-.22),p,.101,.076,8)
        line(m,'gold',p,at(p,z=.412),.122,.013,9)
        for sign in (-1,1):
            peg=(sign*(R+1.23),side*(B+.96),.24)
            stick(m,'Pitch',at(peg,z=-.71),peg,.103)
            line(m,'PortDun',peg,(sign*R,side*B,H),.027,n=6)
        stick(m,'WaterOak',(R,side*B/3,-.48),(R,side*B/3,H+.42),.095)
        if kind!=3:
            cloth(band,[(R+.182,side*B/3,H+.01),(R+.24,side*.88,H+.014),(R+.092,side*1.35,.806),(R+.189,side*1.41,.03),(R+.12,side*B/3,0)],(0,0,1.))
        if side==1:lamp(m,(R+.03,side*B/3,1.371))
    stick(m,'Pitch',(0,-B*.36,T-.065),(0,B*.36,T-.065),.14)
    if kind in (0,3):
        counter(m,(-1.59,.58,.013),1)
        for x in (-1.88,-1.34):
            for i in range(4):
                box(m,'SmokeLarch',(x,-2.14,.122+i*.139),(.51,.78,.135))
            for z in (.094,.476):box(m,'iron',(x,-2.14,z),(.549,.819,.047))
        keg(m,(1.198,-2.54,.01),.439,.913)
        keg(m,(2.153,-2.31,.01),.347,.76)
        for y in (1.79,2.52):
            box(m,'Pitch',(1.66,y,.384),(.924,.099,.78))
        box(m,'WaterOak',(1.66,2.14,.81),(1.061,1.362,.086))
        lamp(m,(1.929,2.52,.861),.431)
        for j in range(3):
            line(m,'gold',(1.62,1.69+j*.244,.856),(1.62,1.69+j*.244,1.128),.078,.046,8)
    else:
        for i in (-1,1):
            box(m,'PortTarOak',(0,i*2.35,.337),(3.96,1.32,.154))
            for x in (-1.62,1.62):
                box(m,'WaterOak',(x,i*2.35,.124),(.111,1.17,.54))
            box(m,'PortDun',(0,i*2.35,.497),(3.79,1.198,.183))
            box(m,band,(.71,i*2.35,.621),(2.196,1.232,.119))
            box(m,'Sailcloth',(-1.412,i*2.35,.676),(.614,.91,.184),-6)
        keg(m,(-1.84,.591,0),.416,.83)
    return m

def condenser():
    m=Mesh(3482)
    for mat,z,h,r,s in [('PortDampStone',-.31,.32,.708,.692),('Pitch',.32,.94,.658,.601),('copper',.94,1.26,.48,.584),('copper',1.26,1.68,.584,.577),('copper',1.68,1.943,.577,.21),('gold',1.943,2.41,.21,.172),('copper',2.41,2.48,.21,.191)]:
        line(m,mat,(0,0,z),(0,0,h),r,s,18)
    for z,r in [(.29,.728),(.819,.648),(1.28,.611),(1.654,.61),(2.29,.21)]:
        line(m,'gold',(0,0,z),(0,0,z+.061),r,n=18)
    box(m,'PortGlow1',(.656,0,.56),(.07,.559,.367))
    for j in (-2,-1,0,1,2):stick(m,'iron',(.71,j*.112,.33),(.71,j*.112,.827),.038)
    keg(m,(0,1.37,0),.453,.892,False)
    for j in range(144):
        def coil(i):return (.227*cos(i*pi/8),1.37+.227*sin(i*pi/8),2.22-.0096*i)
        line(m,'copper',coil(j),coil(j+1),.033,n=7)
    points=[(0,0,2.38),(0,0,2.74),(0,.22,2.84),(.227,1.17,2.84),(.227,1.37,2.68),(.227,1.37,2.22)]
    for a,b in zip(points,points[1:]):line(m,'gold',a,b,.057,n=9)
    line(m,'Pitch',(0,-.619,.18),(0,-.619,3.19),.124,.113,10)
    line(m,'gold',(0,-.619,3.16),(0,-.619,3.32),.253,.039,10)
    for y in (-1.189,-1.64):keg(m,(0,y,.003),.192,.43,False)
    return m

def expedition(k):
    m=Mesh(4404+int(k[1]));q=m.rng
    f=read('camps')[k]['floor']
    def floor0(x,y):
        a,b=x+45,y+45;i,j=int(a),int(b);c,d=a-i,b-j
        return (f[j][i]*(1-c)+f[j][i+1]*c)*(1-d)+(f[j+1][i]*(1-c)+f[j+1][i+1]*c)*d
    def P(x,y,z=0):return x,y,floor0(x,y)+z
    unit=[]
    def spot(typ,x,y,az):
        unit.append((typ,P(x,y),az))
    # Store, assay canopy and quarters face the common yard.
    for i,(x,y) in enumerate([(16,1),(14,-13),(11,14),(-3,-18),(-10,15),(-16,-11),(1,23),(24,13),(-17,25),(22,-24)]):
        if i>=7+int(k[1]):break
        x+=q.uniform(-.91,.91);y+=q.uniform(-1.06,1.06)
        t=degrees(atan2(-y,-x))+q.uniform(-9.,9.)
        spot('Bivouac'+str([0,2,1,1,3,2,1,2,1,0][i]),x,y,t)
    spot('Reel',5.38,4.91,12)
    spot('Reel',3.31,-8.16,-151)
    spot('Condenser',8.49,-4.51,31)
    spot('Condenser',-2.57,10.43,-83)
    for x,y,t in [(3.1,-4.4,151),(-5.3,-4.72,79),(2.43,8.17,-98)]:
        spot('Assay',x,y,t)
    lamps=[]
    for x,y in [(-12,-4.3),(-7,6.1),(8.3,1.96),(4.2,-11.65)]:
        stick(m,'PortTarOak',P(x,y,-.55),P(x,y,3.54),.147)
        stick(m,'SmokeLarch',P(x,y,3.25),P(x+.89,y,3.25),.112)
        stick(m,'WaterOak',P(x,y,2.54),P(x+.68,y,3.25),.068)
        line(m,'gold',P(x,y,3.53),P(x,y,3.81),.14,.026,8)
        line(m,'iron',P(x+.765,y,3.25),P(x+.765,y,2.894),.019,n=5)
        lamp(m,P(x+.765,y,2.24),.591)
        lamps.append(P(x+.765,y,2.39))
    # Keep a broad uninterrupted approach on the side without crates or ropes.
    for x,y in [(8,-13.1),(-7.3,20.23),(-14.97,-4.76),(11,7.58),(-8.1,-14.215)]:
        for i in range(3):
            keg(m,P(x+.922*(i%2),y+.873*(i//2),-.077),q.uniform(.341,.437),q.uniform(.688,.947),i%2==0)
        for i in range(2):
            c=P(x-1.397,y+.559,.314+i*.771)
            box(m,'SmokeLarch',c,(1.594,1.042,.763))
            for s in (-1,1):
                box(m,'Pitch',at(c,x=s*.584),(.076,1.066,.808))
                stick(m,'SplitAlder',at(c,-.737,s*.53,-.342),at(c,.735,s*.53,.341),.075,.129)
    # Work pit, a tripod and two low benches. Keep it out of the walking line.
    for j in range(13):
        t=tau*j/13
        box(m,'Reef',P(-.12+.89*cos(t),-6.2+.89*sin(t),.133),(.455,.331,q.uniform(.26,.401)),degrees(t)+90)
    line(m,'PortCinder',P(-.12,-6.2,.03),P(-.12,-6.2,.139),.71,n=12)
    for j in range(3):
        t=tau*j/3
        line(m,'PortTarOak',P(-.12+1.23*cos(t),-6.2+1.23*sin(t),-.126),P(-.12,-6.2,2.414),.057,.042,7)
        line(m,'PortGlow1',P(-.12,-6.2,.151),P(-.12+.26*cos(t),-6.2+.26*sin(t),.354),.207,.042,6)
    line(m,'Pitch',P(-.12,-6.2,2.32),P(-.12,-6.2,.97),.019,n=5)
    line(m,'iron',P(-.12,-6.2,.55),P(-.12,-6.2,.988),.22,.393,12)
    for x,y in [(-2.01,-7.2),(-.32,-8.582)]:
        box(m,'SplitAlder',P(x,y,.412),(1.766,.42,.122),12)
        for s in (-1,1):box(m,'SmokeLarch',P(x+.633*s,y+.136*s,.11),(.14,.376,.526),12)
    # Rutted path across the verge, then a trampled irregular yard.
    bend={'P1':-2,'P2':15,'P3':19}[k]
    controls=[(-39,bend),(-28,bend),(-18,10 if k!='P1'else 0),(-13,0),(0,0)]
    previous=None
    for (x,y),(a,b) in zip(controls,controls[1:]):
        n=ceil(hypot(a-x,b-y));t=atan2(b-y,a-x)
        for i in range(n):
            u,v=x+(a-x)*i/n,y+(b-y)*i/n
            w=(1.03 if u<-22 else 1.53)+.07*sin(i)
            row=[P(u-j*sin(t),v+j*cos(t),h)for j,h in [(-w-.2,-.18),(-w,.055),(0,.074),(w,.055),(w+.2,-.18)]]
            if previous:
                for j in range(4):facet(m,'FenLoam'if j in [0,3]else 'Reef',[previous[j],previous[j+1],row[j+1],row[j]],P(u,v,-.94))
            previous=row
    for j in range(64):
        def place(i,r):
            t=tau*(i%64)/64
            return P(r*(13+.8*sin(t*4)+.47*sin(t*8))*cos(t),r*(14+1.1*cos(t*5))*sin(t),.079+.01*sin(t*6)*r if r<1 else -.172)
        for ring in range(12):
            vs=[place(j,(ring+1)/12),place(j+1,(ring+1)/12),place(j+1,ring/12)]
            if ring:vs.append(place(j,ring/12))
            facet(m,'FenLoam',vs,(0,0,-1.3))
    return m,unit,lamps
def assay():
    m=Mesh(671)
    counter(m,(0,0,0),1)
    # A graduated sample rack, sighting tube and an alchemist's retort.
    for y in (.22,.84):stick(m,'gold',(-.34,y,.83),(-.34,y,1.52),.038)
    stick(m,'gold',(-.34,.22,1.44),(-.34,.84,1.44),.042)
    for j in range(4):
        y=.294+.143*j
        line(m,'PortGreenCopper',(-.34,y,1.017),(-.34,y,1.46),.054,.051,9)
        for i in range(5):line(m,'gold',(-.34,y,1.048+i*.087),(-.34,y,1.059+i*.087),.06,n=8)
    line(m,'Pitch',(-.29,-.39,.855),(-.29,-.39,1.251),.059,n=8)
    line(m,'gold',(-.29,-.39,1.25),(.28,-.48,1.54),.055,.084,12)
    line(m,'Woad',(.28,-.48,1.54),(.341,-.49,1.57),.086,n=12)
    return m
