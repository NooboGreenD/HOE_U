"""C1. Local metres. Origin at the old upper gate, +X faces the toll road."""
from w04_craft import *
F=-26.5
upper=[(25,.091),(72,.091),(95,-5.),(114,-5.),(136,-10.),(157,-10.),(179,-14.),(192,-14.)]
lower=[(115,F),(196,F),(228,-34.),(245,-34.),(282,-43.7),(296,-43.7),(335,-53.5),(352,-53.5),(421,-68.93)]
# Limits along the road, deck, terrace width, centre of cross street.
rows=[(49,83,.091,61,64),(83,124,-5.,68,104),(124,170,-10.,64,146),(207,258,-34.,61,236),(258,310,-43.7,64,289),(310,363,-53.5,53,343)]
def cube(m,key,x,b,y,d,z,h):
    if b-x<.001 or d-y<.001 or h-z<.001:return
    box(m,key,((x+b)*.5,(y+d)*.5,(z+h)*.5),(b-x,d-y,h-z))
def curb(m,a,b,cap=True):
    stick(m,'PortDampStone',at(a,z=.342),at(b,z=.342),.65,.91)
    if cap:stick(m,'Marl',at(a,z=.842),at(b,z=.842),.773,.164)
def road(m,pts,w,level):
    for (x,z),(b,h) in zip(pts,pts[1:]):
        # Multi-metre timbers and ramp slabs share the same end plane.
        for r,s,mat in [(-w,-w+.48,'Reef'),(-w+.48,w-.48,'PortCobble'),(w-.48,w,'Reef')]:
            a,c,d,e=(x,r,z),(b,r,h),(b,s,h),(x,s,z)
            center=((b+x)*.5,(r+s)*.5,(z+h)*.5-.32)
            facet(m,mat,[a,c,d,e],center)
            for p,q in [(a,c),(c,d),(d,e),(e,a)]:
                facet(m,'PortDampStone',[p,q,at(q,z=-.74),at(p,z=-.74)],center)
            facet(m,'PortDampStone',[at(p,z=-.74)for p in (a,c,d,e)],center)
        for side in (-1,1):
            y=side*(w-.29)
            if z!=h:
                if x==352:
                    for low,high in ([(352,361),(375,406)] if side<0 else [(352,378),(394,421)]):
                        if high>low:curb(m,(low,y,z+(low-x)*(h-z)/(b-x)),(high,y,z+(high-x)*(h-z)/(b-x)))
                else:curb(m,(x,y,z),(b,y,h))
            if level==0 and x>=196:
                for i in range(ceil((b-x)/6)):
                    t=x+(b-x)*(i+.5)/ceil((b-x)/6)
                    top=z+(h-z)*(t-x)/(b-x)
                    cube(m,'PortDampStone',t-1,t+1,y-.62,y+.62,top-23,top-.24)
                    for sign in (-1,1):stick(m,'PortLichen',(t,y,top-4.1),(t+sign*min(3.,(b-x)*.49),y,top-1.42),1.08,1.22)
def rail(m,a,b):
    n=ceil(dist(a,b)/2.77)
    for i in range(n+1):
        p=mix(a,b,i/n)
        stick(m,'Pitch',at(p,z=-.18),at(p,z=1.171),.146)
        line(m,'gold',at(p,z=1.094),at(p,z=1.242),.121,n=7)
    for h in (.46,1.047):stick(m,'WaterOak',at(a,z=h),at(b,z=h),.14,.134)
def terrace():
    m=Mesh(1439)
    # Beneath the upper town the roof of the cavern is hollow.
    cube(m,'PortDampStone',111,196,-65,65,F-31,F-.26)
    cube(m,'PortCobble',111,196,-65,-5.5,F-.27,F)
    cube(m,'PortCobble',111,196,5.5,65,F-.27,F)
    cube(m,'PortCobble',111,115,-5.5,5.5,F-.27,F)
    cube(m,'PortDampStone',107,112,-66,66,F-5,-5.33)
    cube(m,'PortDampStone',107,194,-67,-63,F-1,-12.97)
    for a,d in [(107,148.38),(154.62,194)]:cube(m,'PortDampStone',a,d,63,67,F-1,-12.97)
    cube(m,'PortDampStone',148.38,154.62,63,67,F+6.32,-12.97)
    road(m,lower,5.5,0)
    road(m,upper,4.55,1)
    for i,(x,b,z,w,c)in enumerate(rows):
        inner=4.55 if i<3 else 5.5
        for sign in (-1,1):
            # Leave a gallery open for the returning flight of the stairway.
            parts=[(x,b,inner,w)] if sign>0 or i!=2 else [(x,b,inner,9.3),(x,b,17.4,w)]
            for a,d,y0,y1 in parts:
                y,t=sorted((sign*y0,sign*y1))
                cube(m,'Reef',a,d,y,t,z-.48,z-.21)
                cube(m,'PortCobble',a,d,y,t,z-.224,z)
                low=z-22 if i!=1 and i!=2 else z-2.53
                cube(m,'PortDampStone',a,d,y,t,low,z-.416)
                if i==1:cube(m,'PortDampStone',a,111,y,t,z-29,z-.4)
                if i==2 and (y1==9.3 or y0==17.4):
                    edge=-9.17 if y1==9.3 else -17.53
                    for start,finish in [(a,142.2),(149.8,d)]:rail(m,(start,edge,z),(finish,edge,z))
                    if y1==9.3:
                        cube(m,'Reef',142.2,149.8,-17.4,-9.3,z-.83,z)
                        for x0 in [142.45,149.55]:rail(m,(x0,-9.3,z),(x0,-17.4,z))
            if sign<0 and i>0:
                curb(m,(x,-w+.42,z),(c-2.41,-w+.42,z))
                curb(m,(c+2.41,-w+.42,z),(b,-w+.42,z))
            else:curb(m,(x,sign*(w-.42),z),(b,sign*(w-.42),z))
            curb(m,(b-.48,sign*(17.62 if sign<0 and i==2 else inner+.13),z),(b-.48,sign*(w-.37),z))
            # The ends at the lower end of each ramp can be above the cross street.
            if i>0:
                u=upper if i<3 else lower
                for (u0,z0),(u1,z1)in zip(u,u[1:]):
                    if u0<b and u1>x and z0!=z1:
                        for xx in range(max(x,u0),min(b,u1)):
                            zz=z0+(z1-z0)*(xx-u0)/(u1-u0)
                            cube(m,'PortDampStone',xx,xx+1,sign*inner-.16,sign*inner+.16,min(z,zz)-.95,max(z,zz)-.09)
        if i>=3:
            # Solid breasting of the road, with gaps for drainage.
            for xx in range(x,b,3):
                cube(m,'PortDampStone',xx,xx+2.94,-5.46,5.46,z-19,z-5.7)
    # Upper return landing and the descending, internal military stair.
    cube(m,'PortDampStone',170,192,4.55,64,-15.86,-14.)
    cube(m,'PortDampStone',170,192,-64,-17.4,-15.86,-14.)
    cube(m,'PortDampStone',170,182,-9.3,-4.55,-15.86,-14.)
    cube(m,'PortDampStone',182,192,-17.4,-4.55,-15.86,-14.)
    curb(m,(191.38,-63,-14.),(191.38,63,-14.))
    # Walk across to -13.35 at x=185 then descend inwards.
    for j in range(80):
        a,b=128+j*.675,128+(j+1)*.675
        z=F+(j+1)*12.5/80
        cube(m,'Marl' if j%5==0 else 'Reef',a,b,-17.41,-9.29,z-.94,z)
        if j%10==5:cube(m,'PortLichen',a-.31,a+.29,-17.4,-9.3,F-.28,z-.36)
    for y in (-17.09,-9.61):rail(m,(128,y,F+.12),(182,y,-14.))
    for sign in (-1,1):
        rail(m,(170,sign*4.74,-14.),(179,sign*4.74,-14.))
    # Curved sweep into the provincial road. Keep the two wheel tracks level across each section.
    old=None
    for x,y,l,z,r in read('axis'):
        if x<420:continue
        row=[]
        for i,v in enumerate([-5.34,-5,-4.25,-2.14,-1.47,0,1.47,2.14,4.25,5,5.34]):
            h=z+(l-z if v<0 else r-z)*abs(v)*.2
            alpha=min(1.,(x-420)/15.)
            h=(-68.93-.11*(x-421))*(1-alpha)+h*alpha
            row.append((x,y*min(1,(x-420)/66.)+v,h+(.095 if i not in (0,10)else -.74)))
        if old:
            for j in range(10):
                facet(m,'PortCobble'if j in [2,3,6,7]else 'Reef'if j in (4,5)else 'PortLichen',[old[j],old[j+1],row[j+1],row[j]],(x,y,z-2))
        old=row
    return m


def voussoir(m,x,y,z,r,h,depth=1.6,axis=False):
    # The clear opening is a half circle sprung from two imposts.
    def p(i,v,d):
        a=i*pi/17;u=r*cos(a)+v*cos(a)
        return (x+u,y+d,z+h+(r+v)*sin(a))if axis else(x+d,y+u,z+h+(r+v)*sin(a))
    for sign in (-1,1):
        a=(x+sign*(r+.535),y,z+h*.5)if axis else (x,y+sign*(r+.535),z+h*.5)
        box(m,'PortDampStone',a,(1.06,depth,h)if axis else(depth,1.06,h))
        box(m,'Marl',at(a,z=h*.5-.09),(1.386,depth+.34,.453) if axis else (depth+.34,1.386,.453))
    for i in range(17):
        d=depth*.5+(.21 if i==8 else 0)
        q=[p(t,v,a)for a in (-d,d)for t,v in ((i,.0),(i+1,0),(i+1,1.07),(i,1.07))]
        center=mix(q[0],q[6],.5)
        for f in [(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]:
            facet(m,'Marl'if i%3==2 else 'Reef',[q[j]for j in f],center)
def portal():
    m=Mesh(7931);q=m.rng
    for sign in (-1,1):
        y,b=sorted((sign*7,sign*65))
        cube(m,'PortDampStone',190.4,194,y,b,F-16,-14.13)
        for i in range(11):
            for j in range(9):
                x=194.1+.08*q.random()
                box(m,'PortLichen'if (i+j)%7==0 else 'Reef',(x,sign*(8.47+3.06*j),F+.583+i*1.164),(.36,3.027,1.139))
        y=sign*14.75
        line(m,'PortDampStone',(194,y,F-23),(194,y,-8.7),5.41,4.59,14)
        for z,r in [(-23,5.31),(-15,5.08),(-9.01,5.19)]:
            line(m,'Marl',(194,y,z),(194,y,z+.59),r,r+.11,14)
        for i in range(14):
            a=tau*i/14
            box(m,'Reef',(194+4.71*cos(a),y+4.71*sin(a),-7.66),(.86,1.25,1.72),degrees(a))
            if i%2==0:
                for t in (-19.4,-12.97):
                    box(m,'Pitch',(194+4.93*cos(a),y+4.93*sin(a),t),(.31,.381,1.87),degrees(a))
        for t in (-8.4,-21.6):
            yy=sign*abs(t)
            box(m,'Pitch',(195.2,yy,F+4.1),(1.26,.68,.682))
            line(m,'gold',(195.65,yy,F+4.03),(195.65,yy,F+4.58),.41,.664,9)
            line(m,'PortGlow1',(195.65,yy,F+4.58),(195.65,yy,F+5.73),.518,.14,9)
    cube(m,'PortDampStone',190.4,194,-7,7,-15.1,-13.93)
    voussoir(m,194.36,0,F,6.19,4.92,2.38)
    for i in range(13):
        y=i-6;length=4.98+sqrt(6.11**2-y*y)
        if length<11.38:cube(m,'PortDampStone',191.,193.51,y-.5,y+.5,F+length,-14.28)
    for x in (186,163,142):
        voussoir(m,x,0,F,6.44,4.92,1.38)
    # Haulage arcade, with clear cross aisles to the warehouse and casting floor.
    for sign in (-1,1):
        for x in [125,143,161,179]:
            for y in [22,44]:
                roof=-9.34 if x<131 else -13.25 if x<169 else -15.67
                u=sign*y
                cube(m,'PortDampStone',x-1.11,x+1.11,u-1.11,u+1.11,F,roof)
                for z in [F+.3,F+1.32,roof-1.89]:
                    box(m,'Marl',(x,u,z),(2.81,2.81,.587))
                for n in (-1,1):stick(m,'PortTarOak',(x,u,roof-4.9),(x+5*n,u,roof-.18),.643,.779)
        for i in range(4):voussoir(m,134+18*i,sign*22,F,7.88,3.11,1.57,True)
        for x in [137,156,176]:
            for y in (sign*22,sign*44):
                stick(m,'Pitch',(x-12,y,-16.13),(x+12,y,-16.13),.71,.829)
    for x in range(121,191,9):
        for sign in (-1,1):
            t=sign*31
            stick(m,'PortTarOak',(x,t-12,-16.95),(x,t+12,-16.95),.456,.618)
    return m
def warehouses():
    m=Mesh(3722);q=m.rng
    for i in range(4):
        # Weighbridge and counters face the central road. Stock goes in the vaulted rear bays.
        x=126+i*17
        counter(m,(x,-31,F),i%2)
        for j in range(2):
            box(m,'WaterOak',(x-3.63+5.21*j,-31,F+1.51),(.164,.176,3.34))
        for j in range(9):box(m,'Wine'if (j+i)%2 else 'Sailcloth',(x-3.86+j*.712,-31,F+3.25),(.71,4.63,.151),0,-3.1)
        for u in (-1,1):
            for j in range(4):
                keg(m,(x+u*2.52,-36.96-j*1.4,F),.632,1.23)
            for y in (-51,-58):
                for v in range(3):
                    a=x+u*(1.53+v*1.624)
                    for j in range(q.randint(2,5)):
                        p=(a,y,F+.581+1.162*j)
                        box(m,'SmokeLarch'if j%3 else 'WaterOak',p,(1.603,2.28,1.151))
                        for s in (-1,1):
                            box(m,'Pitch',at(p,x=.496*s),(.108,2.296,1.158))
                            stick(m,'SplitAlder',at(p,-.709,1.17*s,-.491),at(p,.709,1.17*s,.491),.08,.121)
        for j in range(3):
            y=-54.7
            box(m,'PortTarOak',(x,y,F+.71+j*1.684),(11.11,1.61,.183))
            for k in range(7):
                box(m,'PortDun',(x+1.51*(k-3),y,F+1.24+j*1.684),(1.438,1.39,.855))
        for u in (-1,1):box(m,'Pitch',(x+u*5.13,-54.7,F+2.55),(.39,1.91,5.32))
    for x,y in [(152,-14),(165,-14),(176,-14),(164,14),(179,15)]:
        for i in range(-2,3):box(m,'WaterOak',(x+.244*i,y,F+.091),(.233,5.42,.156))
        for i in range(5):keg(m,(x,y+(i-2)*.97,F+.154),.467,.911)
    return m
def smelting():
    m=Mesh(8834);q=m.rng
    # Copper cupolas feed refractory channels and the mould tables. Brass has a separate line.
    for i,x in enumerate((126,143,160,177)):
        mat='copper'if i%2==0 else 'gold'
        def p(a,b,z):return x+a,54+b,F+z
        for key,h,b,r,s in [('PortDampStone',0,1.9,5.1,4.7),('HarbourBrick',1.9,6.2,4.51,4.54),('Pitch',6.2,7.33,4.84,4.18),('HarbourBrick',7.33,9.138,4.16,2.33),('iron',9.138,11.38,2.31,1.91),('PortCinder',11.38,18.64,1.84,1.69)]:
            line(m,key,p(0,0,h),p(0,0,b),r,s,18)
        for z,r in [(1.69,4.877),(2.23,4.661),(4.1,4.662),(5.96,4.681),(9.622,2.32),(10.573,2.26)]:
            line(m,'iron',p(0,0,z),p(0,0,z+.242),r,n=18)
        for j in range(10):
            a=tau*j/10
            line(m,mat,p(4.529*cos(a),4.529*sin(a),2.19),p(4.529*cos(a),4.529*sin(a),6.246),.169,n=8)
        box(m,'Pitch',p(0,-4.526,3.44),(3.46,.86,3.184))
        box(m,'PortGlow1',p(0,-4.99,3.31),(2.867,.121,2.54))
        for j in range(-3,4):box(m,'iron',p(j*.424,-5.1,3.36),(.142,.116,2.829))
        stick(m,'PortCinder',p(0,-4.52,1.86),p(0,-13,.82),1.436,.732)
        stick(m,'PortGlow1',p(0,-4.57,2.261),p(0,-13,1.222),.613,.069)
        for j in (-1,1):
            stick(m,'Reef',p(.611*j,-4.52,2.091),p(.611*j,-13,1.051),.33,.719)
            line(m,'iron',p(4.217*j,0,4.281),p(6.71*j,0,4.281),.379,n=8)
            line(m,mat,p(6.71*j,0,4.281),p(6.71*j,0,9.513),.366,n=9)
            line(m,'iron',p(6.71*j,0,9.513),p(6.71*j,-9,9.513),.294,n=8)
            for h in range(5):line(m,'gold',p(6.71*j,0,4.56+h),p(6.71*j,0,4.75+h),.405,n=9)
            a=x+4.75*j
            box(m,'iron',(a,35,F+.46),(3.,6.25,.931))
            for n in range(6):
                for v in range(3):box(m,mat,(a+(v-1)*.92,32.6+n*.954,F+1.123),(.78,.771,.364),n*.73)
        box(m,'PortCinder',p(0,-14,.521),(3.881,2.973,1.061))
        box(m,'PortGlow1',p(0,-14,1.071),(3.456,2.627,.093))
        for j in range(6):
            box(m,'iron',p(-1.61+j*.63,-14,1.162),(.075,2.944,.231))
        for j in (-1,1):
            a=x+j*2.49
            line(m,'Pitch',(a,28,F),(a,28,F+8.8),.254,n=9)
            stick(m,'Pitch',(a,28,F+8.8),(a,41,F+8.8),.349,.473)
            stick(m,'PortTarOak',(a,28,F+6.6),(a,32,F+8.8),.273,.354)
            stick(m,'iron',(a,36,F+8.819),(a,36,F+6.791),.071)
        stick(m,'Pitch',p(-2.51,-18,6.81),p(2.51,-18,6.81),.284)
        line(m,'iron',p(0,-18,5.43),p(0,-18,6.919),.968,1.127,12)
        line(m,'gold',p(0,-18,6.634),p(0,-18,6.788),1.16,n=12)
    return m

def basalt():
    from w06_cliffkit import bluff
    m=Mesh(77681);q=m.rng
    # Inward faces stay behind the load-bearing stone walls. The upper strata step
    # back from the portcullis and break the straight profile of the retaining walls.
    for sign in (-1,1):
        for i in range(63):
            x=-156+8.41*i+q.uniform(-2.11,2.38)
            if x<44:
                y=103.2-.00189*(x+48)**2
                top=5.56+6.6*sin(.08*x+sign)
                if x<-107:top-=(-107-x)*.64
                if x>21:top-=(x-21)*.21
            elif x<198:
                y=74+2.25*sin(x*.084)
                top=1-(x-44)*.109
            else:
                y=72 if x<309 else 63
                top=-34 if x<258 else -43.7 if x<310 else -53.5
            if 189<x<212:top=-31
            if x>350:top-=.43*(x-350)
            for j in range(3):
                w=q.uniform(6,14);d=q.uniform(4.5,8.2)if x>47 else q.uniform(9,18)
                face=y+j*11+q.uniform(1,5)+6.65*sin(.071*x+sign)*j
                z=top-q.uniform(.76,7.23)-j*q.uniform(8.17,15.41)
                if x>210 and j>0 and q.random()<.54:continue
                if x<48 and x>-112:
                    face+=6.5;z+=q.uniform(1.3,9.1)
                if sign==1 and 104<x<243:continue
                if sign<0 and 80<x<353:continue
                bluff(m,(x+q.uniform(-3,3),sign*face,z-53),w,d,53,q.uniform(-4,3),q.uniform(-1,1),.124,False)
        for j in range(11):
            a=23+j*4.05
            x=198+q.uniform(0.,2.3);y=sign*a
            top=-12.51+q.uniform(-2.61,1.31)
            bluff(m,(x,y,-63),4.07,5.24,top+63,-1.92,q.uniform(-1,1),.108,False)
            for i in range(2):
                bluff(m,(x+2.58+i*2.7,y+q.uniform(-1,1),-61),3.35,3.349,34+q.uniform(-4,4)-i*6,-.6,q.uniform(-1,1),.13,False)
        for x,z,w in ((83,0,61),(124,-5,65),(170,-10,64),(258,-34,61),(310,-43.7,64),(363,-53.5,53)):
            for u in range(8,w,4):
                if z>=-10:continue
                bluff(m,(x+2,sign*(u+1),z-27),2.7,2.36,25+q.uniform(-.951,.452),-1.11,q.uniform(0,6),.121,False)
    for y in range(-88,89,6):
        x=-149+.00225*y*y+q.uniform(-2.3,4.76)
        bluff(m,(x,y,-58),q.uniform(7,11),q.uniform(6.11,10.14),q.uniform(51,63),6,.01*y,.145,False)
    return m

def strains():
    m=Mesh(8741);q=m.rng
    # Dense branching veins at the cliff, fine intermittent cyan strands in the cracks.
    for sign in (-1,1):
        for j in range(5):
            cy=sign*(26+8.42*j)
            for i in range(5):
                p=[];r=[]
                for l in range(31):
                    t=l/30
                    x=193.5+10.47*min(1.0,2.68*t)+sin(4*t+i*.61)*1.69
                    y=cy+sign*(.758*(i-2)+2.17*sin(8*t+i*.4+j)+t*t*(i-2)*1.89)
                    z=-14.01-24.48*t+(i-2)*.34
                    p.append((x,y,z))
                    r.append((1+.23*sin(15*t+i))*(.31 if i else .86)*(.69+.31*sin(t*pi)))
                taper(m,'VeinBark'if i else 'Nightglass',p,r)
                for l in range(2,30):
                    if (l+5*i)%13<5:continue
                    line(m,'Rhythm',at(p[l-1],r[l-1]),at(p[l],r[l]),.062 if i else .102,n=4)
    for j in range(6):
        a=23+j*25
        for i in range(3):
            p=[];r=[]
            for l in range(42):
                t=l/41
                p.append((a+2.3*i+5.89*sin(t*4.6+i*.3),(78 if a<110 else 131)+18*t+2.74*sin(t*6.37+i*.34),3-.091*a-46*t))
                r.append((.7+.23*cos(i+t*13))*(1.12-.69*t))
            taper(m,'Nightglass',p,r)
            for l in range(1,len(p)):
                if l%10>3:line(m,'Rhythm',at(p[l-1],y=r[l-1]),at(p[l],y=r[l]),.071,n=5)
    return m

def battlement(m,x,y,h,z,r,roof=False):
    for mat,t,b,w,d in [('PortDampStone',-11,1.69,1.21,1.05),('Reef',1.68,h-2,1.05,.973),('PortLichen',h-2,h-.86,.98,1.079),('Marl',h-.877,h,1.079,1.087)]:
        line(m,mat,(x,y,z+t),(x,y,z+b),r*w,r*d,16)
    for j in range(16):
        t=tau*j/16
        def P(radius,d):return x+radius*cos(t),y+radius*sin(t),z+d
        box(m,'PortDampStone',P(r,h+.732),(.86,r*.222,1.622),degrees(t))
        box(m,'Marl',P(r,h+1.546),(.937,r*.23,.158),degrees(t))
        box(m,'Reef',P(r*.986,h-1.95),(.84,r*.19,1.447),degrees(t),17)
        if j%2==0:
            for d in range(4,int(h)-2,5):
                box(m,'Pitch',P(r*1.019,d),(.257,.413,1.815),degrees(t))
                box(m,'PortGlow0',P(r*1.026,d),(.246,.219,1.528),degrees(t))
    for f in (2.,h-3.16,h*.47):
        line(m,'Marl',(x,y,z+f),(x,y,z+f+.286),1.068*r,1.066*r,16)
    if roof:
        line(m,'PortCinder',(x,y,z+h),(x,y,z+h+2.42),r*.818,r*.808,16)
        for i in range(6):
            w=r*(1.-i*.16);b=r*(.84-i*.16)
            line(m,'Pitch'if i%3 else 'PortSmoke',(x,y,z+h+2.36+i*r*.313),(x,y,z+h+2.375+(i+1)*r*.313),w,b*.9,16)
        peak=z+h+2.374+r*1.88
        line(m,'gold',(x,y,peak-.61),(x,y,peak+1.72),.191,.046,8)
        box(m,'Wine',(x,y+1.23,peak+.97),(.092,2.413,1.37))
def flues():
    m=Mesh(412371)
    for sign in (-1,1):
        for x,y,z in [(76,64,.09),(116,69,-5),(164,65,-10),(229,63,-34),(305,65,-43.7),(355,55,-53.5)]:
            battlement(m,x,y*sign,10.5 if x<180 else 8.3,z-1,4.313,x in [76,164,355])
    chimneys(m)
    return m

def crown():
    return flues()

def chimneys(m):
    # Lined high flues above the blast chambers. The street plan keeps this strip vacant.
    for i,x in enumerate((126,143,160,177)):
        y=54
        line(m,'HarbourBrick',(x,y,-9.538),(x,y,10.5-i*2),1.973,1.391,14)
        for j in range(5):
            z=10.14-i*2-j*3.32
            line(m,'iron',(x,y,z),(x,y,z+.45),1.577+.118*j,n=14)
        line(m,'Pitch',(x,y,10.55-i*2),(x,y,10.68-i*2),1.173,n=14)
    return m

def soffit():
    m=Mesh(91284)
    # Piers close the ends of the rock-cut passages, not the mouths of the stairs.
    for sign in (-1,1):
        for x,z,h in [(124,-13.,-5.31),(170,-16.3,-10.28)]:
            for a,b in ([(4.55,9.3),(17.4,64)] if sign<0 else [(4.55,64)]):
                y,r=sorted((a*sign,b*sign))
                cube(m,'PortDampStone',x-.49,x+.14,y,r,z,h)
        for x,b,z in [(111,124,-7.),(124,170,-12.),(170,192,-15.31)]:
            cube(m,'PortCinder',x,b,*sorted((sign*62.9,sign*64.8)),-17.46,z+.06)
        # A continuous barrel plate over the cart aisle. Short return under the stair head.
        cube(m,'PortCinder',111,191,*sorted((sign*.001,sign*4.85)),-15.63,-15.27)
        cube(m,'PortDampStone',110,191,*sorted((sign*4.41,sign*4.65)),-15.63,-14.56)
    cube(m,'Reef',111,143,-17.55,-8.91,-15.75,-15.27)
    for x in range(117,190,7):
        stick(m,'Pitch',(x,-5,-15.94),(x,5,-15.94),.46,.399)
        for side in (-1,1):
            stick(m,'iron',(x,side*3.59,-15.75),(x,side*3.59,-18.14),.064)
            lamp(m,(x,side*3.59,-18.994),.856)
    # Reinforce the loading wall and add three numbered bays in brass tally marks.
    for i,y in enumerate((-32.,0.,32.)):
        box(m,'Pitch',(112.4,y,-22.46),(.689,14.,8.21))
        for j in range(21):
            box(m,'WaterOak'if j%3 else 'PortTarOak',(112.796,y+(j-10)*.598,-22.939),(.313,.578,7.17))
        for j in (-1,1):
            stick(m,'iron',(113.,y+j*5.91,-26.35),(113.,y+j*.26,-19.67),.251,.261)
        for h in (-20.7,-25.1):
            box(m,'Pitch',(113.16,y,h),(.261,12.41,.331))
        for j in range(i+1):
            box(m,'gold',(112.809,y+(j-.5*i)*.445,-18.811),(.307,.205,1.08))
        voussoir(m,112.641,y,-26.5,6.967,6.94,1.61)
    return m

def yards():
    m=Mesh(3217);q=m.rng
    for i,(l,r,z,w,c) in enumerate(rows):
        for side in (-1,1):
            # Leave a clear central footway. Alternate drain stones, spill aprons and wall lights.
            for j in range(10 if i!=5 else 8):
                y=side*(8.566+j*4.62)
                if i==2 and side<0 and y>-21:continue
                for flank in (-1,1):
                    box(m,'Marl'if j%4 else 'PortLichen',(c+flank*1.758,y,z+.016),(.393,4.608,.059))
                    if j%3==0:
                        box(m,'Pitch',(c+flank*1.754,y,z+.058),(.312,.619,.033))
                        for u in (-2,-1,0,1,2):box(m,'iron',(c+flank*1.754,y+u*.098,z+.077),(.271,.041,.018))
                if j%4==0:
                    x=c+2.598*(-1 if j%8==0 else 1)
                    line(m,'Pitch',(x,y,z-.03),(x,y,z+2.968),.128,.074,7)
                    line(m,'Marl',(x,y,z),(x,y,z+.51),.253,.202,8)
                    line(m,'gold',(x,y,z+2.706),(x,y,z+2.934),.125,.178,8)
                    lamp(m,(x,y,z+2.935),.626)
                if j in (3,7):
                    y=side*(8.566+j*4.62);x=c+side*2.489
                    if i%2==1:
                        for e in (-.726,.726):box(m,'PortTarOak',(x,y+e,z+.212),(.677,.123,.446))
                        box(m,'SplitAlder',(x,y,z+.454),(.701,1.825,.122))
                    else:
                        keg(m,(x,y,z+.017),.351,.792)
                        keg(m,(x+.099,y+.713,z+.014),.278,.651,False)
            # Cloister stalls on the back of the houses, with a service alley to the store.
            if i>=3:
                for j in range(4):
                    x=l+(7.23 if i!=5 else 7.112);y=side*(13.9+j*10.79)
                    col=q.choice(['Wine','PortLichen','PortRedEarth','Woad','Ochre'])
                    for u in (-1,1):
                        for d in (-1,1):
                            stick(m,'Pitch',(x+u*1.849,y+d*2.925,z),(x+u*1.849,y+d*2.925,z+3.457),.143)
                        stick(m,'WaterOak',(x-1.97,y+u*2.92,z+3.371),(x,y+u*2.92,z+4.691),.17)
                        stick(m,'WaterOak',(x,y+u*2.92,z+4.691),(x+1.97,y+u*2.92,z+3.371),.17)
                        for n in range(9):
                            stick(m,col if n%2==0 else 'Sailcloth',(x+u*2.216,y+(n-4)*.714,z+3.278),(x,y+(n-4)*.714,z+4.741),.718,.121)
                    box(m,'PortTarOak',(x+.793,y,z+.484),(1.276,4.71,.96))
                    box(m,'SplitAlder',(x+.793,y,z+1.016),(1.36,5.044,.141))
                    for f in range(5):
                        if (j+i)%2==0:
                            box(m,'SmokeLarch',(x+.793,y+(f-2)*.924,z+1.179),(.981,.862,.222))
                            for b in range(3):box(m,'gold'if j%2 else 'copper',(x+.469+b*.32,y+(f-2)*.924,z+1.367),(.281,.756,.178))
                        else:keg(m,(x-.866,y+.921*(f-2),z),.433,1.066)
            if i in (0,1,3,4):
                x=c+(-1 if i%2 else 1)*2.21;y=side*(w-5.217)
                line(m,'PortDampStone',(x,y,z),(x,y,z+.624),.997,.841,10)
                line(m,'PortGreenCopper',(x,y,z+.624),(x,y,z+.916),.793,1.023,10)
                line(m,'Pitch',(x,y,z+.916),(x,y,z+.97),.861,.854,10)
                line(m,'gold',(x,y,z+.963),(x,y,z+2.441),.117,.067,9)
    # Large wagon scale at the rear of the cart aisle.
    for sign in (-1,1):
        for x in (132,158,174):
            for j in range(-2,3):
                y=6.9*sign
                box(m,'PortTarOak',(x+j*.648,y,F+.08),(.626,2.52,.146))
            for u in (-1,1):
                line(m,'iron',(x+1.72*u,y-.02,F),(x+1.72*u,y-.02,F+3.46),.136,n=8)
            stick(m,'Pitch',(x-1.92,y,F+3.42),(x+1.92,y,F+3.42),.223,.247)
            line(m,'gold',(x,y,F+3.1),(x,y,F+2.86),.24,.33,9)
            for u in (-1,1):
                v=y+.9*sign
                for i in range(-1,2):
                    a=x+.834*u
                    stick(m,'iron',(a,v-.92*sign,F+2.77),(a+i*.361,v-.92*sign,F+1.63),.028)
                line(m,'copper',(a,v-.92*sign,F+1.52),(a,v-.92*sign,F+1.631),.276,.411,9)
            stick(m,'gold',(x-1.18,y,F+2.813),(x+1.18,y,F+2.813),.071)
    return m
def scarp():
    from w06_cliffkit import bluff
    m=Mesh(668);q=m.rng
    # Short, fractured shelves tie the dark buttresses to the grassy hillside.
    for sign in (-1,1):
        for i in range(198):
            x=q.uniform(-107,363)
            if x<45:
                y=sign*q.uniform(71,106)
                high=1.5+3.42*sin(x*.153+sign)
            elif x<198:
                y=sign*q.uniform(71,106);high=-6.1-.12*(x-70)-.413*(abs(y)-71)
            else:
                y=sign*q.uniform(69 if x<309 else 59,90)
                high=-34.-.149*(x-205)-.43*(abs(y)-62)
            w=q.uniform(2.27,8.235)
            if sign==1 and 111<x<243:continue
            if sign<0 and 72<x<360:continue
            bluff(m,(x,y,high-31),w,w*.54,30.23-q.uniform(0,8),q.uniform(-2.41,1.23),q.random()*6,.216,False)
        for i in range(82):
            x=q.uniform(-133,47);y=sign*q.uniform(98,132)
            h=-15.-abs(y-96*sign)*.43+8*sin(x*.052)
            bluff(m,(x,y,h-41),q.uniform(4.4,11.1),q.uniform(4.1,10.43),42,q.uniform(-3.11,4.12),q.random()*6,.151,True)
    return m


