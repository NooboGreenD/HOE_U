"""Wind-driven grain mills and crofts of W06. Local metres, sails face +Y."""
from w06_cliffkit import Mesh,box,line,stick,facet,at,chip,cottage,init,art,cos,sin,pi,atan2,degrees
wood=['WaterOak','SmokeLarch','PortShipwood','SplitAlder','PortTarOak']
def ringpoint(t,r,z):return (r*cos(t),r*sin(t),z)
def windmill(variant):
    m=Mesh(49110+variant);q=m.rng
    R=ringpoint
    def band(z,h,r,t,k,n=24):line(m,k,(0,0,z),(0,0,z+h),r,t,n)
    # Footing and battered wall with alternating courses, heavy oak upper frame.
    band(-1.9,2.38,4.73,4.63,'PortDampStone')
    band(.42,6.15,4.55,3.98,'Marl')
    for j in range(19):
        n=27 if j%3 else 25;h=.47+.318*j;r=4.56-.091*h
        for i in range(n):
            if q.random()<.14:continue
            t=2*pi*(i+.48*(j%2))/n
            box(m,q.choice(['PortPewter','PortLimewash','Marl','Marl','PortLichen']),R(t,r-.131,h),(.279,6.21*r/n,.304+q.uniform(-.009,.008)),degrees(t))
    for z,r,k in [(.2,4.83,'Reef'),(2.98,4.44,'Marl'),(6.23,4.32,'PortTarOak'),(9.92,3.97,'PortTarOak'),(13.71,3.69,'PortTarOak'),(16.36,3.62,'PortTarOak')]:
        band(z,.23,r,r-.04,k)
    band(6.39,10.,3.983,3.139,'PortDun' if variant else 'PortLimewash',16)
    for i in range(16):
        t=i*pi/8
        stick(m,'Pitch',R(t,4.01,6.4),R(t,3.25,16.5),.23,.22)
        for j,(z,r,d) in enumerate([(6.43,4.,3.5),(10,3.71,3.68),(13.87,3.4,2.52)]):
            if (i+j)%3 and j<2:
                stick(m,'PortTarOak',R(t,r,z),R(t+pi/8,r-.08*d,z+d),.155)
            else:
                def fen(k,u,v,w,l):
                    c=R(t+pi/16,r-.08*d*.5+u-.026,z+d*.52+v)
                    box(m,k,c,(.143,w,l),degrees(t+pi/16))
                fen('Pitch',0,0,1.02,1.52)
                fen('PortGlow1' if (i+2*j)%5==0 else 'Woad',.065,0,.794,1.272)
                fen('Pitch',.141,.07,.87,.09)
                fen('Pitch',.141,.0,.08,1.33)
                fen('SplitAlder',.168,-.742,1.279,.13)
    # Loading gallery set behind the sweep plane, supported by knee braces.
    band(6.24,.23,5.74,5.74,'WaterOak',32)
    for i in range(32):
        t=i*pi/16
        stick(m,'SplitAlder',R(t,5.58,6.39),R(t,5.58,7.53),.127)
        if i%2==0:stick(m,'SmokeLarch',R(t,4.13,4.51),R(t,5.57,6.26),.246)
        for z in [6.82,7.49]:stick(m,'PortTarOak',R(t,5.58,z),R(t+pi/16,5.58,z),.128)
    for s in (-1,1):
        for j in range(14):
            box(m,q.choice(wood[:4]),(-1.23+.19*j,s*4.51,1.47),(.19,.21,2.86))
        for a in (-1,1):
            box(m,'Pitch',(1.365*a,4.57*s,1.59),(.26,.41,3.34))
            stick(m,'Pitch',(1.191*a,s*4.65,.35),(.079*a,s*4.65,2.57),.168)
            for z in [.48,2.63]:box(m,'iron',(.64*a,4.725*s,z),(1.175,.07,.091))
        box(m,'PortTarOak',(0,4.55*s,3.13),(3.36,.451,.325))
        box(m,'Reef',(0,4.86*s,.02),(2.93,1.36,.28))
        box(m,'PortGlow1',(1.92,4.30*s,2.45),(.26,.245,.47))
    # Eight-sided cap with stepped courses of shakes and a weather-vane.
    for j in range(8):
        a=j/8;b=(j+1)/8
        r=lambda a:4.15*(1-a**1.45)+.105
        band(16.54+4*a,.57,r(a)+.21,r(b),'PortFired' if variant else 'LichenTiles',16)
        band(16.51+4*a,.125,r(a)+.22,r(a)+.22,'SmokeLarch',16)
    line(m,'iron',(0,0,20.),(0,0,22.17),.132,.033)
    line(m,'PortGreenCopper',(-1,0,21.64),(1.71,0,21.64),.054)
    box(m,'PortGreenCopper',(-.76,0,21.64),(.73,.095,.513))
    # Iron gudgeon, four timber stocks and cambered, laced cloth sails.
    line(m,'PortTarOak',(0,-3.78,15.76),(0,7.46,15.76),.59,.48,16)
    for y,r in [(3.46,.82),(5.76,.66),(6.67,1.066),(7.22,.72),(7.58,.45)]:
        line(m,'iron' if y!=7.58 else 'PortGreenCopper',(0,y-.22,15.76),(0,y+.22,15.76),r,n=16)
    for i in range(4):
        t=pi*i*.5+(.57 if variant else .96)
        def P(a,b=0,w=0):
            return (a*cos(t)-b*sin(t),6.689+.16*b+.085*sin(b*1.39)+w,15.76+a*sin(t)+b*cos(t))
        stick(m,'WaterOak',P(.32),P(13.28),.316,.346)
        stick(m,'PortTarOak',P(3.43,2.13),P(13.2,2.53),.092)
        for j in range(14):
            r=3.41+j*.747;w=1.99+.0417*r
            stick(m,'PortShipwood',P(r,-.39,.102),P(r,w+.07,.102),.106,.094)
            if j==13:continue
            for b in range(3):
                pts=[P(u,(1.99+.0417*u)*v/3,.028) for u,v in [(r,b),(r+.75,b),(r+.75,b+1),(r,b+1)]]
                facet(m,'Sailcloth',pts,P(r,b,-.5),q.uniform(.79,.935))
                facet(m,'Sailcloth',[at(p,y=-.024) for p in pts],P(r,b,.5),.736)
            if j%3==0:line(m,'iron',P(r,-.21),P(r,.25),.177,n=8)
        line(m,'Pitch',P(.62,0,.48),P(9.61,.14,.21),.029,n=5)
    return m


def barn(variant):
    m=Mesh(7741+variant);q=m.rng
    # Long threshing barn, open double doors, ventilated loft and lean-to.
    box(m,'PortDampStone',(0,0,-.753),(13.8,8.29,1.52))
    for j in range(50):
        x=(j-24.5)*.274
        box(m,q.choice(wood[:3]),(x,0,.052),(.273,8.38,.096))
        for s in [-1,1]:
            if abs(x)>1.94 or s==-1:
                box(m,q.choice(wood),(x,s*4.046,1.94),(.277,.175,3.8))
            else:
                box(m,'PortShipwood',(x,s*4.046,3.67),(.277,.186,.39))
    for s in [-1,1]:
        for j in range(32):
            y=(j-15.5)*.25;h=7.21-abs(y)*.818
            box(m,q.choice(wood),(s*6.825,y,h/2),(.155,.239,h))
        for x in [-6.74,-4.41,-2,2,4.41,6.74]:
            box(m,'Pitch',(x,s*4.113,2.035),(.246,.258,4.08))
            if abs(x)<5:stick(m,'SmokeLarch',(x,s*4.22,2.56),(x+(-1.18 if x<0 else 1.18),s*4.22,3.85),.18)
        box(m,'Pitch',(0,s*4.12,3.816),(14.6,.33,.32))
        box(m,'WaterOak',(s*6.927,0,4.01),(.274,8.39,.257))
        box(m,'Pitch',(s*6.932,0,5.14),(.247,1.38,1.51))
        for j in range(5):box(m,'SmokeLarch',(s*7.055,0,4.57+.27*j),(.153,1.22,.115))
        for j in range(48):
            x=(j-23.5)*.306
            for i in range(7):
                a=i*.68;b=a+.724
                stick(m,q.choice(['WaxShakes','PortFired','PortUmber'] if not variant else ['SmokeLarch','LichenTiles','Shale']),(x,s*a,7.36-.807*a),(x,s*b,7.403-.807*b),.313,.156)
        for x in (-7.405,7.405):
            stick(m,'Pitch',(x,0,7.41),(x,s*4.91,3.54),.24)
        # Doors folded flat under the eaves.
        for j in range(10):box(m,'WaterOak',(s*(2.18+.19*j),4.37,1.79),(.186,.13,3.38))
        for z in [.41,3.16]:box(m,'PortTarOak',(s*3.04,4.47,z),(1.96,.14,.166))
        stick(m,'PortTarOak',(s*2.15,4.48,.46),(s*3.96,4.48,3.12),.145)
        line(m,'PortGlow1',(s*1.72,4.33,2.64),(s*1.72,4.33,3.),.135,n=6)
        for x in (3.15,4.19,5.23):
            for y in (-2.96,-1.89,-.82):
                line(m,'WaterOak',(s*x,y,.1),(s*x,y,1.381),.47,n=12)
                for z in [.26,.977,1.217]:line(m,'iron',(s*x,y,z),(s*x,y,z+.064),.491,n=12)
    box(m,'Pitch',(0,0,7.46),(15.14,.42,.242))
    for y in [-3.6,.0,3.6]:
        box(m,'PortTarOak',(-10.31,y,1.012),(.256,.256,3.356))
        stick(m,'SmokeLarch',(-10.31,y,2.59),(-6.76,y,3.77),.283)
    for j in range(29):
        y=(j-14)*.282
        stick(m,q.choice(wood),(-10.68,y,2.63),(-6.69,y,3.967),.286,.124)
    return m

def wagon():
    m=Mesh(5208)
    for s in [-1,1]:
        stick(m,'Pitch',(s*.494,-1.79,.776),(s*.494,3.54,.242),.159)
        for z in range(4):box(m,'SplitAlder',(s*.86,0,.925+z*.213),(.13,3.54,.168))
        for y in (-1.53,0.,1.53):box(m,'PortTarOak',(s*.924,y,1.123),(.098,.153,1.07))
        for j in range(3):box(m,'SmokeLarch',(0,1.697*s,.935+j*.219),(1.75,.132,.18))
        for y in (-1.016,1.016):
            line(m,'iron',(-1.236,y,.695),(1.236,y,.695),.105)
            def wheel(i,r):return (s*1.166,y+r*cos(i*pi/9),.686+r*sin(i*pi/9))
            for i in range(18):
                stick(m,'iron',wheel(i,.65),wheel(i+1,.65),.115,.091)
                if i%2==0:stick(m,'PortShipwood',wheel(i,0),wheel(i,.61),.065,.077)
    for j in range(10):box(m,'WaterOak',((j-4.5)*.17,0,.806),(.173,3.45,.14))
    for i in range(4):
        for j in range(2):
            x=.37*(-1)**j;y=-1.24+i*.74
            line(m,'Sailcloth',(x,y,.85),(x,y,1.45),.315,.338,9)
            line(m,'Sailcloth',(x,y,1.45),(x,y,1.66),.338,.101,9)
            line(m,'Pitch',(x,y,1.61),(x,y,1.665),.127,n=9)
    return m
def straw():
    m=Mesh(88102);q=m.rng
    for i in range(21):
        z=i*.162
        r=2.06-.63*max(0,z-1.144)
        line(m,q.choice(['Stubble','Wheat','Stubble']),(0,0,z-.316),(0,0,z+.19),r+.094,r-.122,n=17)
    for i in range(14):
        t=i*pi/7
        stick(m,'WaterOak',ringpoint(t,2.17,1.1),ringpoint(t,.71,3.42),.074)
    line(m,'Pitch',(0,0,3.276),(0,0,3.907),.127)
    return m

