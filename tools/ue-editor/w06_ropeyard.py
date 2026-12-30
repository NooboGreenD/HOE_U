"""Short W06 cargo span alongside the toll road. The road follows local X."""
from w06_cliffkit import *
def floor(data,x,y):
    i,j=x*2+164,y*2+100
    a,b=int(i),int(j)
    def row(k):return (1-j+b)*data[k][b][0]+(j-b)*data[k][b+1][0]
    return (1-i+a)*row(a)+(i-a)*row(a+1)
def toll(data):
    m=Mesh(45050);q=m.rng
    def p(x,y,d=0):return (x,y,floor(data,x,y)+d)
    # The grain of each loose plank is transverse. Use two ramps and
    # stagger the fixings. Leave the living vein visible at the shoulders.
    wood=['WaterOak','SmokeLarch','SplitAlder','PortShipwood']
    for i in range(-10,11):
        x=14.85+i*.296
        rise=.183-.029*max(0,abs(i)-6)
        a,b=-4.44+q.uniform(-.24,.19),4.47+q.uniform(-.14,.28)
        start=p(x,a,rise-.129);end=p(x+q.uniform(-.049,.049),b,rise-.129)
        stick(m,q.choice(wood),start,end,.289,.235)
        for t in [-3.89,-1.47,1.49,3.98]:
            c=p(x,t,rise-.072)
            line(m,'iron',c,at(c,z=.073),.033,n=7)
    for s in [-1,1]:
        for y in [4.23,4.52]:
            stick(m,'PortTarOak',p(11.98,s*y,.097),p(17.79,s*y,.097),.156,.136)
        # Spur resting on the road shoulder to carry bales up to the winch.
        for j in range(21):
            x=3.12+j*1.953
            if (s==1 and 6<x<18)or (s==-1 and 10<x<19):continue
            y=s*(5.68+.46*sin(j*.81)+q.uniform(-.22,.31))
            for i in range(q.randint(2,5)):
                k=x+q.uniform(-.79,.88);r=y+s*q.uniform(.1,.77)
                chip(m,q.choice(stone),p(k,r,.065),(q.uniform(.44,1.35),q.uniform(.63,.94),q.uniform(.41,.91)),q.uniform(-55,55),.45,tilt=q.uniform(-.26,.24))
        for x in [9.44,20.49]:
            c=p(x,s*5.44)
            chip(m,'CapeGris',c,(.549,.655,1.94),s*18)
            line(m,'PortTarOak',at(c,z=.77),at(c,z=1.936),.143,.106)
            for z in [1.01,1.54,1.84]:line(m,'gold',at(c,z=z),at(c,z=z+.095),.139)
    for i in range(3):
        points=[]
        for j,y in enumerate([-13,-11.2,-9.41,-8,-6.8,-5.51,-4.2,-2.61,1.5,4.12,5.4,6.6,7.83,9.21,11.06]):
            x=13.45+1.04*i+.36*sin(y*.62+1.41*i)+q.uniform(-.23,.23)
            points.append(p(x,y,-.379 if j in (0,14) else (-.261 if abs(y)<4.4 else .06)))
        vein(m,points,.255-.057*i,3)
    for i in range(45):
        x=q.uniform(11,19);y=q.choice([-1,1])*q.uniform(5.3,10.38)
        chip(m,q.choice(wet),p(x,y,-.036),(q.uniform(.25,.68),.361,.237),q.uniform(-90,90),.43)
    return m
def haul(data):
    m=Mesh(45060);q=m.rng
    def p(x,y,d=0):return (x,y,floor(data,x,y)+d)
    def wheel(c,r):
        x,y,z=c
        def spoke(t):return x+r*cos(t),y,z+r*sin(t)
        for j in range(18):
            stick(m,'iron',spoke(pi*j/9),spoke(pi*(j+1)/9),.121,.168)
            if j%3==0:stick(m,'PortGreenCopper',c,spoke(pi*j/9),.088,.083)
        line(m,'gold',at(c,y=-.21),at(c,y=.21),.163,n=11)
    def crate(c,L):
        box(m,'SmokeLarch',c,(L,L,L))
        for s in (-1,1):
            for d in (-1,1):
                box(m,'PortTarOak',at(c,x=s*.49*L,y=d*.49*L),(.092,.092,L+.04))
                box(m,'WaterOak',at(c,y=d*.499*L,z=s*.46*L),(L,.087,.078))
            stick(m,'WaterOak',at(c,x=-L*.46,y=s*.515*L,z=-L*.46),at(c,x=L*.46,y=s*.515*L,z=L*.46),.077,.06)
    a,b,v=-51.,11.25,19.65
    for j,x in enumerate((a,-22.67,b)):
        mid=j==1;h=16.48 if mid else 10.74
        spread=1.48 if mid else 2.92
        base=p(x,v,.66)
        for s in (-1,1):
            for t in (-1,1):
                def foot(f,s=s,t=t):
                    return at(base,x=s*spread*(1-.65*f),y=t*(2.198-f*.95),z=f*h)
                fx,fy,_=foot(0)
                c=p(fx,fy,.044)
                for k in range(4):chip(m,'CapeMarl',at(c,z=.36*k-.36),(1.2-.13*k,1.2-.13*k,.394),0,.131)
                stick(m,'PortTarOak',at(foot(0),z=-.31),foot(1),.333,.331)
                for k in range(4):
                    f,g=k*.25,(k+1)*.25
                    if mid or t>0 or k>0:stick(m,'WaterOak',foot(f),foot(g,-s,t),.156,.138)
                    stick(m,'WaterOak',foot(f),foot(g,s,-t),.136,.129)
                    stick(m,'PortShipwood',foot(g),foot(g,s,-t),.176,.192)
                    box(m,'iron',foot(g),(.381,.379,.261))
        for t in (-1,1):
            stick(m,'PortTarOak',at(base,y=t*.86,x=-1.52,z=h),at(base,y=t*.86,x=1.52,z=h),.311,.31)
            wheel(at(base,y=t*.82,z=h+.59),.704)
        if mid:continue
        for i in range(20):
            box(m,'WaterOak',at(base,x=(i-9.5)*.352,z=.24),(.343,5.64,.234))
        for i in (-1,1):
            box(m,'SmokeLarch',at(base,x=i*1.83,y=-2.85,z=.684),(.19,.28,1.568))
        for k in range(7):
            box(m,'WaterOak',at(base,y=-2.98-.371*k,z=.074-.189*k),(3.43,.383,.212))
        for n in range(5):crate(at(base,x=(n%3-1)*1.13,y=1.638,z=.877+n//3*1.064),1.041)
        for s in [-1,1]:
            for i in range(17):
                xx=(i-8)*.466
                stick(m,q.choice(['WaxShakes','SmokeLarch','LichenTiles']),at(base,x=xx,z=5.8),at(base,x=xx,y=3.43*s,z=4.09),.472,.13)
            for t in [-1,1]:
                stick(m,'WaterOak',at(base,x=3*s,y=2.664*t),at(base,x=3*s,y=2.664*t,z=4.53),.211)
                stick(m,'WaterOak',at(base,x=3*s,y=2.664*t,z=4.37),at(base,x=3*s,z=5.748),.25)
        # Winding drum, bronze hoops and a vertical riveted steam receiver.
        line(m,'PortTarOak',at(base,x=2.18,y=-1.21,z=1.55),at(base,x=2.18,y=.86,z=1.55),.71,n=20)
        for i in range(10):
            y=-1.17+.213*i
            line(m,'gold'if i in (0,9)else 'PortDun',at(base,x=2.18,y=y,z=1.55),at(base,x=2.18,y=y+.159,z=1.55),.822,n=17)
        wheel(at(base,x=2.18,y=-1.427,z=1.55),.968)
        line(m,'iron',at(base,x=-2.24,y=-.75,z=.286),at(base,x=-2.24,y=-.75,z=3.72),.641,n=18)
        for z in [.53,1.53,2.7,3.546]:
            line(m,'gold',at(base,x=-2.24,y=-.75,z=z),at(base,x=-2.24,y=-.75,z=z+.082),.669,n=18)
        line(m,'PortTarOak',at(base,x=-2.24,y=-.75,z=3.7),at(base,x=-2.24,y=-.75,z=7.51),.253,.183)
        for s in (-1,1):
            c=at(base,x=3*s,y=-2.83,z=3.05)
            line(m,'PortGlow1',c,at(c,z=.49),.145,n=8)
            line(m,'iron',at(c,z=.49),at(c,z=.72),.277,.03)

    # Each cable follows its own sag and meets the sheaves at either end.
    for j,(left,right) in enumerate([(a,-22.67),(-22.67,b)]):
        h0,h1=([11.4,17.14] if j==0 else [17.14,11.4])
        z0=p(left,v,h0)[2]+1.31;z1=p(right,v,h1)[2]+1.31
        for sign in (-1,1):
            def rope(t):return left+(right-left)*t,v+sign*.82,z0+(z1-z0)*t-.617*4*t*(1-t)
            for i in range(24):line(m,'iron',rope(i/24),rope((i+1)/24),.046,n=7)
            if sign!=(-1 if j else 1):continue
            u=.568 if j==1 else .432
            c=at(rope(u),z=-4.41)
            stick(m,'iron',at(c,z=2.24),at(rope(u),z=.263),.14)
            for s in (-1,1):
                wheel(at(rope(u+.014*s),z=.147),.189)
                for t in (-1,1):
                    stick(m,'iron',at(c,x=s*1.35,y=t*.78,z=1.38),at(c,z=2.81),.091)
                    box(m,'iron',at(c,x=s*1.35,y=t*.78,z=.63),(.114,.112,1.543))
                for i in range(6):
                    box(m,'SplitAlder',at(c,y=.76*s,z=.146+i*.211),(2.64,.086,.188))
                    box(m,'WaterOak',at(c,x=1.31*s,z=.146+i*.211),(.081,1.51,.188))
                crate(at(c,x=s*.584,z=.651),1.105)
            box(m,'PortTarOak',c,(2.671,1.52,.146))
            for s in (-1,1):stick(m,'SmokeLarch',at(c,y=s*1.13,z=2.489),at(c,z=2.908),3.124,.092)
    # Service approaches from the outer ruts, not through the customs office.
    for sign,x in [(-1,a),(1,b)]:
        path=[]
        for i in range(25):
            t=i/24
            y=3.54+t*12.542
            cx=x+sign*(1-t)*(2.818+1.23*sin(4.67*t))
            row=[]
            for w in (-1.88,-1.34,-.81,-.44,.44,.81,1.34,1.88):
                z=.052 if abs(w)<1.86 else -.067
                row.append(p(cx+w,y,z-.029*(abs(w)==.81)))
            if path:
                for k,mat in enumerate(['FenLoam','Reef','PortDampStone','FenLoam','PortDampStone','Reef','FenLoam']):
                    panel(m,mat,path[-1][k],row[k],row[k+1],path[-1][k+1])
            path.append(row)
    return m

def ruts(data):
    m=Mesh(452);q=m.rng
    for side in (-1,1):
        prev=[]
        for i in range(261):
            x=-55.+i*.4
            if 11.6<x<18.22:
                prev=[];continue
            y=side*1.234+.163*sin(x*.553)+.227*cos(x*.218)
            a=1+.14*sin(x*.46)+q.random()*.17
            r=min(1.,i/13,(260-i)/14)
            end=[]
            for j,(d,h)in enumerate([(-.646,-.039),(-.443,.044),(-.237,.051),(-.141,.017),(.142,.017),(.261,.055),(.456,.042),(.646,-.036)]):
                v=y+d*a
                z=floor(data,x,v)
                # The hut has a projecting roof. No roof height in the ruts.
                if z>floor(data,x,0)+.204:z=floor(data,x,0)+.031*v
                end.append((x,v,z+h*r-.039*(1-r)))
            if prev:
                for j,k in enumerate(['FenLoam','Reef','PortLichen','PortDampStone','PortLichen','Reef','FenLoam']):
                    panel(m,k,prev[j],prev[j+1],end[j+1],end[j])
            prev=end
    return m
