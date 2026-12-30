"""W04 upper ward and industrial lift. All local dimensions in metres."""
from w04_hold import *
def wedge(m,mat,center,dx,dy,z,peak):
    x,y=center
    for s in (-1,1):
        a,b=(x-dx,y+dy*s,z),(x+dx,y+dy*s,z)
        p,q=(x-dx*.79,y,peak),(x+dx*.79,y,peak)
        facet(m,mat,[a,b,q,p],(x,y,z-1))
        stick(m,'gold',a,p,.14);stick(m,'gold',b,q,.14)
        facet(m,mat,[(x+s*dx,y-dy,z),(x+s*dx,y+dy,z),(x+dx*.79*s,y,peak)],(x,y,z-1))
    stick(m,'PortGreenCopper',(x-dx*.8,y,peak),(x+dx*.8,y,peak),.393)
def turret(m,x,y,h,r,steep=True,base=0):
    line(m,'PortDampStone',(x,y,base-8),(x,y,base+2.7),r*1.22,r,12)
    line(m,'Marl',(x,y,base+2.7),(x,y,base+h),r,r*.982,12)
    for k in range(12):
        t=tau*k/12
        def p(rr,z):return x+rr*cos(t),y+rr*sin(t),base+z
        stick(m,'Reef',p(r,2.1),p(r,h-.41),.41,.413)
        for z in range(5,int(h-2),6):
            a=t+pi/12
            def span(d,w,l,clr='Pitch'):
                box(m,clr,(x+d*cos(a),y+d*sin(a),base+z),(w,.98,l),degrees(a))
            span(.956*r,.212,2.901)
            if k%3!=1:span(.956*r+.14,.105,2.43,'PortGlow0')
            box(m,'PortTarOak',(x+(.956*r+.22)*cos(a),y+(.956*r+.22)*sin(a),base+z),(.17,.13,2.613),degrees(a))
        if not steep:box(m,'Reef',p(r,h+1.178),(.986,1.336,1.643),degrees(t))
    for z,b in [(2.1,.359),(h-1.6,.291),(h-.42,.788),(h*.63,.47)]:
        line(m,'Reef',(x,y,base+z),(x,y,base+z+b),1.062*r,1.08*r,12)
    if steep:
        for i in range(7):
            z=base+h+i*r*.363
            line(m,'PortGreenCopper'if i in (0,5) else 'Pitch',(x,y,z),(x,y,z+.367*r),(1.24-i*.159)*r,(1.-i*.157)*r,12)
        z=base+h+2.541*r
        line(m,'gold',(x,y,z-.99),(x,y,z+1.96),.172,.026,10)
        box(m,'Wine',(x,y+1.241,z+1.05),(.068,2.551,1.028))
def pane(m,x,y,z,tall,w,angle=0,rich=True):
    # Recessed mullions, sill dripstone and two pitched hood mouldings.
    def p(a,b,c):return local((a,b,c),(x,y,z),angle)
    def slab(mat,u,v,h,d,l,b):box(m,mat,p(u,v,h),(d,l,b),angle)
    slab('PortCinder',.21,0,0,.261,w+.374,tall+.49)
    slab('PortGlow0' if m.rng.random()<.54 else 'Woad',.368,0,0,.121,w,tall)
    for i in (-1,1):
        slab('Marl',.412,i*(w*.5+.192),0,.41,.279,tall+.49)
        slab('Reef',.39,0,i*(tall*.5+.159),.73,w+.974,.312)
    slab('Pitch',.451,0,tall*.14,.131,w,.123)
    slab('Pitch',.451,0,0,.125,.133,tall+.128)
    if rich:
        for i in (-1,1):
            stick(m,'PortDampStone',p(.473,i*(w*.5+.51),tall*.5+.164),p(.473,0,tall*.5+1.052),.272,.291)
            slab('gold',.626,i*w*.5,0,.054,.084,tall+.12)
def hall():
    m=Mesh(6801)
    # A double-height receiving hall with a horseshoe gallery and two stairs.
    cube(m,'Reef',-111,-67,-23,23,-2.31,.176)
    cube(m,'PortCobble',-110,-67.3,-22,22,.174,.234)
    cube(m,'Wine',-101,-66.9,-2.1,2.1,.228,.259)
    for sign in (-1,1):
        cube(m,'gold',-101,-67.,*sorted([1.98*sign,2.061*sign]),.241,.268)
        cube(m,'Marl',-68.1,-66.98,*sorted([3.62*sign,23*sign]),0,26.8)
        cube(m,'PortDampStone',-111,-67,*sorted([21.88*sign,23*sign]),0,27.)
        cube(m,'WaterOak',-109,-68.11,*sorted((sign*11.18,sign*21.88)),6.39,6.83)
        cube(m,'WaterOak',-110,-99.,*sorted((sign*.001,sign*11.21)),6.39,6.83)
        # Start at the doors and rise along the long axis.
        for j in range(37):
            x=-72-j*.468
            cube(m,'PortDampStone',x-.471,x,*sorted((7.02*sign,11.19*sign)),.176,.234+(j+1)*6.596/37)
        cube(m,'PortDampStone',-93,-89.315,*sorted((7.02*sign,11.19*sign)),6.39,6.83)
        rail(m,(-72,7.27*sign,.38),(-89.4,7.27*sign,6.83))
        rail(m,(-93,11.239*sign,6.83),(-99.2,11.239*sign,6.83))
        rail(m,(-88.91,11.239*sign,6.83),(-68.74,11.239*sign,6.83))
        for x in (-73,-81,-95,-103):
            y=sign*12.32
            for z,h,d,key in [(0,.783,.993,'Reef'),(.781,5.74,.61,'Marl'),(5.71,6.49,.918,'gold'),(6.81,14.4,.421,'Reef')]:
                line(m,key,(x,y,z),(x,y,h),d,n=12)
        for x in range(-107,-67,5):
            for z in (4,10,16,22):pane(m,x,sign*23,z,3.55,1.724,90*sign,False)
        for y in (6.2,11.2,16.3,20.56):
            for z in (4.,10.,16.,22.):
                pane(m,-66.94,y*sign,z,3.548,1.963)
        for y in (4.11,14.26,22.341):
            for z,b,w,key in [(1.2,23.91,1.21,'Reef'),(.15,2.4,1.836,'Marl'),(23.61,24.5,1.721,'gold')]:
                box(m,key,(-66.526,sign*y,(z+b)*.5),(.943,w,b-z))
        # Ridged roofed arcades either side of the door.
        for x in range(-108,-66,6):
            stick(m,'PortTarOak',(x,sign*21.9,11.39),(x,sign*13.9,14.553),.51,.624)
    cube(m,'Reef',-111,-109,-22.3,22.3,-.25,27)
    cube(m,'Marl',-68.1,-66.98,-3.62,3.62,8.4,27)
    cube(m,'PortTarOak',-110,-68,-22.3,22.3,14.52,14.92)
    for z in (1.19,7.45,13.7,19.58,26.17):
        for side in (-1,1):
            cube(m,'Reef',-67.48,-66.292,*sorted((side*(3.92 if z<8 else .001),side*23.5)),z,z+.373)
            box(m,'Marl',(-89.5,side*23,z),(44.48,1.38,.363))
    wedge(m,'PortCinder',(-89,0),23.31,23.708,26.82,37.18)
    facet(m,'PortDampStone',[(-66.23,-10,24.),(-66.23,10,24.),(-66.23,0,34.94)],(-70,0,28))
    wedge(m,'Pitch',(-73,0),6.65,10.38,24.,35.16)
    # Great rose and gilded sun device above the barrel arch.
    voussoir(m,-66.2,0,.23,3.617,4.87,2.115)
    for z,r,key,off in [(15.54,4.763,'Reef',.351),(15.54,4.216,'gold',.647),(15.54,3.987,'Woad',.945)]:
        line(m,key,(-67+off,0,z),(-66.6+off,0,z),r,n=24)
    for j in range(16):
        t=j*tau/16
        stick(m,'gold',(-65.532,0,15.54),(-65.532,cos(t)*3.94,15.54+sin(t)*3.94),.148,.159)
    line(m,'gold',(-65.871,0,15.54),(-65.16,0,15.54),1.161,n=12)
    for sign in (-1,1):
        stick(m,'gold',(-65.81,sign*10,24.1),(-65.81,0,34.94),.561)
        turret(m,-69,sign*21.4,30.212,3.84)
        turret(m,-104,sign*21.32,34.821,4.88,False)
        for z in (3.18,11.43,18.3):
            box(m,'Wine',(-65.54,sign*13.63,z+1.12),(.14,1.728,4.73))
            box(m,'gold',(-65.448,sign*13.63,z+1.42),(.18,.24,2.65))
    for i in range(3):
        x=-77-i*11
        line(m,'Pitch',(x,0,14.61),(x,0,10.451),.076,n=8)
        for j in range(12):
            def ring(a):return x+2.712*cos(a*tau/12),2.712*sin(a*tau/12),10.18
            if j%3==0:stick(m,'gold',(x,0,10.51),ring(j),.068)
            stick(m,'gold',ring(j),ring(j+1),.106)
            lamp(m,ring(j),.477)
    for i in range(4):box(m,'Marl',(-102-.37*i,0,.31+.149*i),(6.61-.76*i,10.53-.48*i,.169))
    box(m,'Wine',(-104,0,2.37),(.566,2.61,3.49))
    box(m,'PortTarOak',(-103,0,1.224),(2.09,2.383,.811))
    for y in (-1.184,1.184):box(m,'gold',(-103,y,1.681),(2.26,.227,.626))
    rail(m,(-99,11.196,6.83),(-99,-11.196,6.83))
    return m

def house(m,x,y,d,w,h,bearing,index):
    # Front is along local +X. Split front wall and a fully open ground floor.
    def p(a,b,c):return local((a,b,c),(x,y,0),bearing)
    def slab(mat,u,v,t,l,r,s):box(m,mat,p(u,v,t),(l,r,s),bearing)
    key=['PortDun','Marl','PortLimewash','Reef','PortLichen'][index]
    slab('PortDampStone',0,0,-.441,d*2.08,w*2.042,1.138)
    slab('WaterOak',0,0,.165,d*2,w*2,.112)
    slab('Reef',-d,0,h*.5,.74,w*2,h)
    slab('WaterOak',0,0,5.21,d*2,w*2,.353)
    slab(key,d,0,(h+4.37)*.5,.71,2*w,h-4.37)
    for sign in (-1,1):
        slab(key,0,w*sign,h*.5,d*2,.69,h)
        slab('Marl',d,sign*(w+1.81)*.5,2.18,.789,w-1.81,4.38)
        slab('Reef',d+.26,1.85*sign,2.39,.866,.514,4.871)
        slab('Pitch',d+.52,sign*(w-.392),h*.5,.38,.351,h)
        lamp(m,p(d+.811,2.67*sign,2.16),.674)
        for t in (3.17,7.53,12.436):
            if t>h-1:continue
            for j in range(max(1,round((w-2.01)/4.21))):
                off=sign*(4.149+4.16*j)
                if abs(off)<w-.63:pane(m,*p(d+.295,off,t),2.309,1.257,bearing,index>=3)
            for j in range(3):pane(m,*p((j-1)*d*.594,sign*(w+.272),t),2.412,1.458,bearing+90*sign,False)
        for z in [1.01,5.13,h-.32]:
            slab('Reef',0,w*sign,z,d*2+.991,1.163,.347)
            if z>=5:slab('PortTarOak',d+.423,0,z,.62,w*2+.846,.264)
    # Pitched natural slate with bargeboards, finials and ashlar chimneys.
    for sign in (-1,1):
        for j in range(8):
            def roof(i,t):return p(sign*(d+.84)*(1-i/8.),t*(w+.895),h+5.73*i/8.)
            facet(m,'PortCinder'if index%2 else 'Shale',[roof(j,-1),roof(j,1),roof(j+1,1),roof(j+1,-1)],p(0,0,h-4.))
            stick(m,'Pitch',roof(j,1),roof(j,-1),.115)
        facet(m,key,[p(-d,sign*w,h),p(d,sign*w,h),p(0,sign*w,h+5.731)],p(0,0,h-1))
        slab('HarbourBrick',-d*.651,w*.677*sign,h+1.831,1.312,1.626,9.33)
        slab('Marl',-d*.651,w*.677*sign,h+6.46,1.548,1.912,.529)
        for e in (-1,1):stick(m,'PortTarOak',p(e*(d+.9),sign*(w+.86),h),p(0,sign*(w+.86),h+5.88),.331)
    if index==0:
        # Servants' mess and bunks
        for sign in (-1,1):
            for j in range(4):
                t=sign*(3.073+j*2.121)
                slab('PortTarOak',-d+2.214,t,.578,3.187,1.631,.598)
                slab('Sailcloth',-d+2.214,t,.98,3.027,1.584,.254)
                slab('Wine',-d+2.844,t,1.194,1.716,1.59,.18)
            slab('WaterOak',d-3.85,sign*6.37,1.137,1.41,6.544,.147)
            for side in (-1,1):
                slab('PortTarOak',d-3.85,sign*6.37+side*2.84,.591,1.223,.13,1.066)
                slab('SmokeLarch',d-3.85+1.316*side,sign*6.37,.681,.395,5.81,.294)
    elif index==1:
        for i in range(-2,3):keg(m,p(-d+1.821,i*1.472,.221),.664,1.337)
    elif index==2:
        for j in range(7):
            slab('PortTarOak',-d+1.42,(j-3)*1.32,1.168,.171,.187,1.961)
            slab('Wine',-d+1.64,(j-3)*1.32,1.533,.412,.81,1.333)
    else:
        for sign in (-1,1):
            for j in range(3):
                slab('WaterOak',j*2.36-3.12,sign*5.36,.71,1.144,4.381,.284)
                slab('PortTarOak',j*2.36-3.12,sign*5.36,.397,.842,3.814,.427)
def bailey():
    m=Mesh(4321)
    # Grand front, side wings and the enclosed servants' yard.
    house(m,-73,-33,13.4,11.38,15.11,0,3)
    house(m,-73,33,13.4,11.38,15.11,0,4)
    house(m,-23,-29,9.39,11.94,9.713,0,1)
    house(m,-23,28.5,9.124,12.17,10.719,0,0)
    house(m,15,21,6.698,8.35,8.811,-90,2)
    for sign in (-1,1):
        turret(m,-60,sign*43.2,19.561,3.487)
        turret(m,-88,sign*39.68,25.44,4.086,False)
        # Roofed galleries frame the approach. At the rear a raised service stair.
        for j in range(7):
            a=-55+j*6.461
            y=sign*14.029
            line(m,'Reef',(a,y,-.55),(a,y,5.281),.432,.338,10)
            line(m,'Marl',(a,y,4.916),(a,y,5.426),.72,.87,10)
            if j<6:
                stick(m,'PortTarOak',(a,y,5.42),(a+6.49,y,5.42),.637,.623)
                stick(m,'PortGreenCopper',(a,y,5.89),(a+6.49,y,5.89),2.773,.37)
                for side in (-1,1):
                    stick(m,'WaterOak',(a+3.23-3.23*side,y,3.56),(a+3.23-1.174*side,y,5.38),.209,.271)
        for x in (-52,-31,-14):
            box(m,'PortDampStone',(x,sign*10.67,.391),(2.322,1.761,.966))
            line(m,'gold',(x,sign*10.67,.816),(x,sign*10.67,1.424),.462,.776,10)
            line(m,'PortGlow1',(x,sign*10.67,1.424),(x,sign*10.67,2.412),.582,.014,9)
    # Paving is set just above the original level and below all interaction pivots.
    cube(m,'Reef',-111,36,-61,62,-4.73,.062)
    cube(m,'PortCobble',-67.12,39,-6,6,.062,.105)
    for y in (-5.85,5.85):cube(m,'Marl',-67.15,39,y-.219,y+.219,.104,.144)
    cube(m,'PortCobble',-48,-37,-43,44,.062,.098)
    return m
def fortifications():
    m=Mesh(6246)
    walls=[(-119,-36),(-99,-63),(-36,-78),(14,-70),(35,-49),(36,-11),(36,11),(39,44),(15,68),(-53,76),(-97,61),(-119,33),(-119,-36)]
    for j,((x,y),(a,b)) in enumerate(zip(walls,walls[1:])):
        if j==5:continue
        L=hypot(a-x,b-y);t=degrees(atan2(b-y,a-x))
        h=10.14 if j<4 or j>7 else 8.846
        def p(v,z,off=0):return local((v,off,z),(x,y,0),t)
        for u,w,z,d in [('PortDampStone',4.24,-3.96,15.723),('Reef',3.31,h*.514,h),('Marl',3.913,h-.114,.662),('Reef',4.256,h+.427,.361)]:
            box(m,u,p(L*.5,z),(L+.338,w,d),t)
        n=ceil(L/2.43)
        for i in range(n):
            r=L*(i+.5)/n
            box(m,'Reef',p(r,h+1.42,-1.34),(1.353,1.51,1.96),t)
            box(m,'Marl',p(r,h+2.46,-1.34),(1.556,1.597,.224),t)
            box(m,'PortDampStone',p(r,h-1.24,-1.72),(.889,.941,2.136),t,5)
            if i%4==0:box(m,'Reef',p(r,2.51,-1.42),(1.491,2.21,12.91),t)
        turret(m,x,y,[16,18.3,15.51,16,15,15,17,14.4,16,16,17,16.9][j],4.22,j%3!=1)
    turret(m,36,-11,17,4.22)
    voussoir(m,36,0,0,5.23,5.81,6.04)
    for sign in (-1,1):
        cube(m,'Reef',33.41,38.52,*sorted((sign*6.29,sign*11)),0,12.)
        box(m,'Wine',(38.98,sign*7.24,6.371),(.203,1.811,6.771))
        box(m,'gold',(39.127,sign*7.24,6.811),(.168,.198,3.873))
        lamp(m,(39.15,sign*6.228,2.97),.861)
    cube(m,'PortDampStone',32.83,39.23,-10.51,10.51,11.9,14.751)
    for j in range(-6,7):
        box(m,'Marl',(38.26,j*1.464,15.344),(1.359,.894,1.315))
    return m
def practice():
    m=Mesh(39610)
    cube(m,'FenLoam',-49,19,44,60,.063,.151)
    for y in (44.27,59.58):
        for x in range(-47,18,3):
            if y<50 and (x<-37 or -12<x<1):continue
            line(m,'WaterOak',(x,y,-.38),(x,y,1.42),.14,.093,7)
            for h in (.48,1.04):stick(m,'SmokeLarch',(x,y,h),(x+3,y,h),.092)
    for j in range(6):
        x=-38+5.54*j
        y=55 if j%2==0 else 49
        line(m,'SmokeLarch',(x,y,0),(x,y,2.668),.175,.113,9)
        line(m,'Ochre',(x,y,.832),(x,y,1.969),.378,.469,9)
        line(m,'PortDun',(x,y,1.991),(x,y,2.564),.277,.296,8)
        stick(m,'SplitAlder',(x-1.453,y,1.704),(x+1.424,y,1.704),.143)
        for t in (1.14,1.642,2.207):line(m,'Wine',(x,y,t),(x,y,t+.12),.419 if t<2 else .309,n=9)
    for j in range(3):
        y=47+j*4.77
        for sign in (-1,1):stick(m,'PortTarOak',(14+sign*.94,y,.139),(14,y,2.16),.11)
        for i,clr in enumerate(['SplitAlder','Sailcloth','Wine','Sailcloth','Wine']):
            line(m,clr,(14-.057*i,y,1.76),(13.914-.057*i,y,1.76),1.18-i*.234,n=16)
    for x in (-3.81,3.62):
        for side in (-1,1):box(m,'SmokeLarch',(x,39.4+side*1.841,1.116),(.148,.157,2.171))
        for z in (.561,1.671):box(m,'Pitch',(x,39.4,z),(.277,4.282,.182))
        for i in range(7):
            y=37.91+i*.518
            stick(m,'WaterOak',(x+.204,y,.16),(x+.204,y,2.948),.073)
            line(m,'iron',(x+.204,y,2.91),(x+.204,y,3.414),.168,.017,5)
    return m

BASE=-33.15
def cage():
    m=Mesh(92735)
    box(m,'Pitch',(0,0,-.377),(6.44,5.94,.436))
    for j in range(24):box(m,'SmokeLarch' if j%3 else 'WaterOak',(0,(j-11.5)*.25,-.086),(6.421,.246,.161))
    for a in (-1,1):
        for b in (-1,1):
            box(m,'iron',(a*3.109,b*2.813,2.088),(.211,.224,5.28))
            for z in (.22,1.26,3.98,4.52):box(m,'gold',(a*3.109,b*2.813,z),(.294,.306,.162))
            line(m,'Pitch',(a*3.109,b*2.813,4.63),(a*2.76,b*2.47,6.1),.072,n=9)
            line(m,'iron',(a*2.76,b*2.47,6.09),(a*2.76,b*2.47,16.3),.06,n=7)
            lamp(m,(a*3.104,b*2.643,2.69),.542)
        box(m,'PortGreenCopper',(a*3.087,0,4.61),(.27,5.949,.455))
        box(m,'PortGreenCopper',(0,a*2.889,4.61),(6.407,.331,.455))
    for i in range(-5,6):
        box(m,'iron',(.548*i,0,4.75),(.064,5.98,.11))
    rail(m,(-3.091,-2.83,0),(-3.091,2.83,0))
    rail(m,(-3.091,2.83,0),(3.091,2.83,0))
    return m

def cavern():
    from w06_cliffkit import bluff
    m=Mesh(8042);q=m.rng
    cube(m,'PortDampStone',126,217,65.1,120,BASE-18,BASE-.25)
    cube(m,'Reef',126,217,65.1,120,BASE-.26,BASE)
    cube(m,'PortDampStone',125,129,65,123,BASE-2,-14.)
    cube(m,'PortDampStone',126,216,118,123,BASE-2,-14.)
    cube(m,'PortDampStone',191,217,65,69,BASE-2,-14.)
    cube(m,'PortDampStone',126,216,65,120,-19.09,-13.7)
    for x in (136,166,193):
        for y in (79,110):
            line(m,'PortLichen',(x,y,BASE),(x,y,-18.761),2.294,1.634,10)
            for z in (BASE+1,BASE+3.46,-21):
                line(m,'Marl',(x,y,z),(x,y,z+.461),2.471,2.388,10)
            for sign in (-1,1):stick(m,'SmokeLarch',(x,y,BASE+8.25),(x+6.6*sign,y,-19.424),.633,.753)
    for y,d in ((67,93.75),(106.25,120)):
        cube(m,'PortDampStone',210,216,y,d,BASE-3,-14)
    cube(m,'PortDampStone',210,216,93.75,106.25,-22.46,-14)
    for x in (215.13,198.7,172):voussoir(m,x,100,BASE,5.55,4.73,2.96)
    # The return balcony through the cliff wall lands directly in the casting aisle.
    cube(m,'PortDampStone',148.39,154.61,64.99,81.97,F-.91,F)
    for x in (148.64,154.36):rail(m,(x,67,F),(x,81.77,F))
    for x in (147.83,155.17):
        for y in (81.65,88.36):
            box(m,'Pitch',(x,y,BASE+7.019),(.513,.512,14.68))
            box(m,'gold',(x,y,BASE+8.733),(.657,.664,.341))
            for z in (-32.583,-26.91,-20.3):box(m,'iron',(x,y,z),(.817,.87,.577))
    for x in (147.28,155.72):
        for y in (81.65,88.36):
            line(m,'gold',(x-.288,y,-20.71),(x+.288,y,-20.71),.938,n=16)
            line(m,'Pitch',(x-.39,y,-20.71),(x+.39,y,-20.71),.281,n=8)
    for x in (134,162,183,203):
        for y in (72,114):
            for i in range(4):
                for j in range(2):
                    a=x+(i-1.5)*1.562;b=y+(j-.5)*2.1
                    for n in range(q.randint(2,5)):
                        p=(a,b,BASE+.731+n*1.467)
                        box(m,'WaterOak'if n%2 else 'SmokeLarch',p,(1.543,2.081,1.439))
                        for s in (-1,1):
                            box(m,'Pitch',at(p,x=.496*s),(.091,2.122,1.471))
                            stick(m,'SplitAlder',at(p,-.608,1.051*s,-.62),at(p,.608,1.051*s,.62),.09,.13)
    for y in (91.6,108.45):
        for j in range(11):
            a=134+j*6.876
            if y<100 and a<163:continue
            for z in range(3):keg(m,(a+1.415*z,y,BASE+.04),.661,1.543)
    for y in (95.92,104.08):
        for j in range(31):box(m,'PortLichen',(130+j*2.798,y,BASE+.008),(2.766,.442,.075))
    for x in range(134,211,9):
        stick(m,'Pitch',(x,67,-19.42),(x,118,-19.42),.762,.911)
        for y in (95,105):
            line(m,'iron',(x,y,-19.41),(x,y,-24.94),.041,n=6)
            lamp(m,(x,y,-25.9),.894)
    return m
def escarpment():
    from w06_cliffkit import bluff
    m=Mesh(7049);q=m.rng
    for j in range(64):
        x=68+j*2.834
        z=-.122*max(0,x-56)+q.uniform(-2.87,4.831)
        y=128+10.11*sin(x*.084)+q.uniform(-3,6)
        if x>127:y=max(y,131)
        if x>=211:z-=.708*(x-211)
        bluff(m,(x,y,z-55),q.uniform(5.36,9.87),q.uniform(4.32,7.77),55,-1.23,q.uniform(0,5),.167,False)
        if j%3==0:bluff(m,(x,y+11,z-57),9.74,8.33,46.6,-1.63,q.uniform(0,6),.151,False)
        if 125<x<216:
            for d in (77,93,110,121):
                bluff(m,(x,d,-18.067),6.85,10.431,18.79-.071*(x-126)+q.uniform(-2.04,4.19),-2.441,q.uniform(0,6),.131,False)
    for x in range(105,126,4):
        for y in range(79,125,7):bluff(m,(x,y,-43.),6.618,7.21,q.uniform(32.4,44),-1.828,.16*y,.151,False)
    for y in [71,75,79,83,86,114,117,121,125]:
        bluff(m,(216,y,-49.6),7.784,4.24,q.uniform(28,38),-4.348,q.uniform(0,6),.154,False)
    for j in range(22):
        y=q.uniform(90,110)
        bluff(m,(213.2,y,-21.76),4.116,5.67,9.7+q.random()*6.623,-.671,q.uniform(0,6),.15,False)
    for y in (92.52,107.48):
        line(m,'Pitch',(217,y,BASE-.12),(217,y,-24.23),.467,.334,9)
        for h in (BASE+.9,BASE+4.19,BASE+8.95):line(m,'gold',(217,y,h),(217,y,h+.378),.54,.48,10)
        lamp(m,(217.2,y,-24.32),1.061)
    return m

def lowerhouse(index):
    # Local +Y faces the street. Open shopfronts and lodgings on a common foundation.
    m=Mesh(5029+index);q=m.rng
    R=[4.12,3.98,4.52,4.04,3.71,4.26,4.31,4.52][index];B=4.78
    n=[2,2,1,2,3,1,2,3][index]
    cladding=['Marl','PortDun','PortLichen','Reef','PortLimewash','Ochre','PortDun','PortSmoke'][index]
    trim=['WaterOak','PortTarOak','Pitch','PortGreenCopper','Wine','PortTarOak','SmokeLarch','Pitch'][index]
    roof=['PortSmoke','PortRedEarth','Shale','Pitch','PortGreenCopper','Shale','PortSmoke','PortRedEarth'][index]
    cube(m,'Reef',-R,R,-B,B,-1.34,.067)
    for sign in (-1,1):
        cube(m,'PortDampStone',*sorted((sign*1.126,sign*R)),B-.317,B,.03,3.672)
        box(m,'Marl',(sign*1.16,B,1.377),(.239,.69,2.77))
        box(m,'Reef',(sign*(R-.21),0,1.842),(.421,B*2,3.66))
        pane(m,sign*R,0,1.89,1.434,1.477,0 if sign==1 else 180,False)
        pane(m,sign*R*.685,B,1.942,1.281,1.27,90,False)
        box(m,trim,(sign*R*.958,B-.08,1.889),(.236,.478,3.9))
    cube(m,'PortDampStone',-R,R,-B,-B+.343,.03,3.72)
    cube(m,trim,-1.181,1.181,B-.433,B+.21,2.813,3.73)
    cube(m,'SmokeLarch',-R,R,-B,B,3.565,3.769)
    for j in range(1,n):
        z=3.696+3.26*(j-1)
        w=R+.173*j;d=B+.183*j
        box(m,cladding,(0,0,z+1.63),(2*w,2*d,3.26))
        box(m,'SmokeLarch',(0,0,z),(2*w+.318,2*d+.271,.277))
        for sign in (-1,1):
            for i in (-1,0,1):
                box(m,trim,(w*sign,i*(d-.106),z+1.63),(.242,.194,3.22))
                box(m,trim,(i*(w-.066),d*sign,z+1.63),(.173,.238,3.22))
            for u in (-1,1):
                pane(m,w*sign,u*d*.547,z+1.56,1.814,1.268,0 if sign==1 else 180,False)
                pane(m,u*w*.49,d*sign,z+1.56,1.726,1.188,90 if sign==1 else -90,index==4)
                stick(m,trim,(u*(w-.151),sign*(d+.064),z+.32),(u*(w-1.071),sign*(d+.064),z+1.542),.148)
    h=3.69+3.26*(n-1)
    peak=h+[3.47,4.12,3.15,3.97,4.41,3.08,4.53,4.74][index]
    if index in (0,4,6):wedge(m,roof,(0,0),R+.689,B+.641,h,peak)
    else:
        for sign in (-1,1):
            def P(f,d):return (sign*(R+.558)*(1-f),d*(B+.685),h+f*(peak-h))
            for j in range(9):
                f=j/9
                facet(m,roof,[P(f,-1),P(f,1),P(f+1/9,1),P(f+1/9,-1)],(0,0,h-.01))
                stick(m,trim,P(f,-1),P(f,1),.072)
            y=(B+.123)*sign
            facet(m,cladding,[(-R-.283,y,h),(R+.283,y,h),(0,y,peak)],(0,0,h))
            for s in (-1,1):stick(m,trim,(s*(R+.58),sign*(B+.593),h),(0,sign*(B+.593),peak),.212)
        stick(m,'Pitch',(0,-B-.68,peak),(0,B+.68,peak),.183)
    for side in (-1,1):
        box(m,'Pitch',(side*(R+.069),0,h),(.396,B*2+.6,.271))
    for z,b,d,key in [(h-.33,peak+.18,.79,'HarbourBrick'),(peak+.18,peak+.57,1.096,'Reef'),(peak+.57,peak+.79,.764,'Pitch')]:
        box(m,key,(R*.53,-B*.486,.5*(z+b)),(d,d,b-z))
    lamp(m,(-1.379,B+.376,2.042),.433)
    if index%2:
        for i in range(-4,5):stick(m,trim if i%2 else 'PortDun',(i*.522,B,3.586),(i*.522,B+1.259,2.983),.513,.133)
    if index in (2,5,6):
        counter(m,(-2.39,-1,.063),1)
        for i in range(4):keg(m,(2.81,-3+i*1.36,.063),.563,1.191)
    else:
        counter(m,(2.37,0,.063),0)
        box(m,'PortTarOak',(-2.25,-2.681,.411),(1.862,3.08,.67))
        box(m,'PortDun',(-2.25,-2.681,.868),(1.732,2.988,.281))
        box(m,trim,(-2.25,-2.091,1.04),(1.759,1.806,.214))
    return m
def footings():
    m=Mesh(1168)
    for i,(typ,base,t,s,l,landing,low,x,y) in enumerate(read('blocks')):
        x0,y0,z0=base
        def slab(k,u,v,z,w,d,h):box(m,k,local((u,v,z),base,t),(w,d,h),t)
        d=z0-low+.34
        length=4.78*s
        slab('PortDampStone',0,0,-.5*d-.052,9.224*s,9.685*s,d+.016)
        slab('Reef',0,0,-.093,9.57*s,9.703*s,.186)
        n=max(1,ceil((z0-landing)/.192))
        for j in range(n):
            u=l*(j+.5)/n;z=(landing-z0)*j/n
            slab('Marl'if i%3 else 'SplitAlder',0,length+u,z-.219,2.661,l/n+.017,.486)
            for sign in (-1,1):slab('Reef',1.31*sign,length+u,(z-d)*.5,.251,l/n+.012,d+z+.033)
        if l>2.42:
            for side in (-1,1):
                a=local((side*1.248,length,.08),base,t)
                b=local((side*1.248,length+l,landing-z0+.092),base,t)
                rail(m,a,b)
        # Irregular short aprons between the front steps and the road.
        a=local((0,length+l,landing-z0+.062),base,t)
        if hypot(x-a[0],y-a[1])<.52:continue
        # The ground track retains terrain collision. Skirts disappear below the verges.
        path=read_walk()[i]
        old=None
        for u,v,h in path:
            row=[(u+w*cos(radians(t)),v+w*sin(radians(t)),h+(.052 if abs(w)<1.02 else -.198))for w in (-1.23,-.96,.96,1.23)]
            if old:
                for j in range(3):facet(m,'PortLichen' if j!=1 else 'Reef',[old[j],old[j+1],row[j+1],row[j]],(u,v,h-.73))
            old=row
    return m
from functools import lru_cache
@lru_cache(maxsize=1)
def read_walk():return read('aprons')

def avenues():
    m=Mesh(92314);q=m.rng
    for index,(name,pts) in enumerate(read('suburbways').items()):
        truck=name in ('ore','porters','supply','oakstreet')
        old=None
        for i,(x,y,t,w,l,z,r,ground)in enumerate(pts):
            def P(v,h):
                a=x-sin(t)*v;b=y+cos(t)*v
                u=z+(r-z if v>0 else l-z)*abs(v)/w
                return a,b,u+h
            def offset(j):return (.054+.0064*(index%6))*(.78 if abs(j)>.9 else 1.)
            row=[P(w*v,offset(v) if abs(v)<=1 else min(-.463,ground-z-.621)) for v in (-1.023,-1.,-.838,-.572,-.43,.43,.572,.838,1.,1.023)]
            if old:
                for j in range(9):
                    key='PortLichen' if j in (0,8) else 'Reef' if j in (1,7) else 'PortCobble' if truck else 'PortDampStone'if j in (3,5) else 'Reef'
                    facet(m,key,[old[j],old[j+1],row[j+1],row[j]],(x,y,z-1.42))
                if name=='ore' and 218<x<390 and not 321<x<337:
                    for side,j in [(-1,1),(1,8)]:
                        stick(m,'Reef',old[j],row[j],.558,.416)
                        stick(m,'WaterOak',at(old[j],z=.936),at(row[j],z=.936),.176)
                        if i%2==0:
                            stick(m,'Pitch',at(row[j],z=-.467),at(row[j],z=1.18),.193)
                            if i%12==0:lamp(m,at(row[j],z=1.18),.65)
            old=row
    return m
def gardens():
    m=Mesh(812);q=m.rng
    bank=read('orchard');old=None
    for i,coords in enumerate(bank):
        row=[v[:3]for v in coords]
        if old:
            for j in range(21):
                facet(m,'PortLichen',[old[j],old[j+1],row[j+1],row[j]],at(row[j],z=-1.42))
            for j in (0,21):
                a,b=old[j],row[j];x,y,z=a
                facet(m,'PortDampStone',[a,b,at(b,z=-36),at(a,z=-36)],at(a,y=-2 if j==0 else 2,z=-8))
                if j==21:
                    if x<349:curb(m,a,b)
                    if i%4==0 and x<349:
                        box(m,'Reef',at(a,z=-8),(1.442,1.49,17.74))
                        box(m,'Marl',at(a,z=.927),(1.66,1.682,.393))
                if j==0:
                    # Close the variable gap below the right-hand parapet.
                    for k,(lo,hi,top,width,street)in enumerate(rows):
                        if lo<=x<hi:
                            if width<65:
                                cube(m,'PortDampStone',x,b[0],-65.82,-width+.043,min(z,top)-24,min(z,top)-.01)
                            if abs(x-street)>5:
                                box(m,'Reef',((x+b[0])/2,-width+.24,min(z,top)-8.85),(b[0]-x+.026,1.1,18.272))
        old=row
    # Solid ramps cross the orchard wall at opened passages.
    for x,z,w in ((104,-5,68),(146,-10,64),(236,-34,61),(289,-43.7,64),(343,-53.5,53)):
        data=min(bank,key=lambda row:abs(x-row[0][0]))
        y,tail,h=garden_end(x,w,data)
        n=max(1,ceil(abs(h-z)/.158))
        for j in range(n):
            t=y+(tail-y)*j/n;b=y+(tail-y)*(j+1)/n
            top=z+(h-z)*j/n+.012
            cube(m,'Reef'if j%4 else 'Marl',x-1.912,x+1.912,b,t,top-5.3,top)
        for side in (-1,1):rail(m,(x+side*1.884,y,z),(x+side*1.884,tail+1.12,h+.34))
    return m
def gardenbase():
    from w06_cliffkit import bluff
    m=Mesh(73332);q=m.rng
    bank=read('orchard')
    for i in range(1,len(bank)-1):
        x,y,z,g=bank[i][-1]
        if z-g<1.6:continue
        for j in range(2 if i%4==0 else 1):
            bluff(m,(x,y-3.23-5.53*j,g-12.31),q.uniform(2.42,5.61),q.uniform(2.257,4.12),z-g+9.81-j*5.81,1.72,q.uniform(0,6),.142,True)
    return m

def garden_end(x,w,data):
    r=min(read('suburbways')['garden'],key=lambda v:abs(v[0]-x))
    tail=r[1]+3.816
    line=next((a,b)for a,b in zip(data,data[1:])if a[1]>=tail>=b[1])
    a,b=line
    h=a[2]+(b[2]-a[2])*(tail-a[1])/(b[1]-a[1])
    # The stone tread is wider than one terrain sample. Interpolate the landing on its own centreline.
    return -w+.032,tail,h-(.198 if x==289 else .078)

def revetments():
    from w06_cliffkit import bluff
    m=Mesh(113592);q=m.rng
    # The freight artery follows the exposed foot of the cliff. Each shoulder
    # has its own rock bench, kept away from the dry route to the river road.
    for j in range(52):
        x=223+j*2.83
        if x>363:break
        z=-34 if x<258 else -43.7 if x<310 else -53.5
        w=61 if x<258 else 64 if x<310 else 53
        loc=w+8.171+3.721*sin(x*.163)
        h=z+q.uniform(.41,5.219)+7.26*max(0,sin(.053*x+2.43))
        bluff(m,(x,loc,h-38),q.uniform(3.21,6.937),q.uniform(2.532,5.329),38,-1.7,q.uniform(0,6),.112,True)
        if j%2==0:
            bluff(m,(x,loc+7.13,h-41.6),6.02,5.32,34.2,-2.39,.17*x,.131,False)
        if j%3==0:
            step=(x-223)*.225
            bluff(m,(x,89,-72),5.68,3.55,max(6,37.22-step),-.516,x*.154,.176,True)
        if x<311:
            y=q.uniform(110.46,117.413)
            h=-35-(x-224)*.222
            bluff(m,(x,y,h-23),q.uniform(4.23,7.36),4.371,23.212,q.uniform(-1.5,2.1),q.random()*6,.208,True)
    # Broken rock and struts under the three side streets.
    for i,(l,r,z,w,c)in enumerate(rows[3:]):
        for sign in (-1,1):
            for y in range(10,w-2,4):
                if r==363 and sign>0 and y<13:continue
                if r==363 and sign<0:continue
                box(m,'PortLichen',(r,sign*y,z-3.694),(1.296,1.446,7.92))
                box(m,'Marl',(r,sign*y,z+.264),(1.451,1.697,.672))
    for j in range(10):
        y=114+j*2.39
        bluff(m,(228.51,y,-54.39),4.389,4.522,18.212+q.uniform(-2.39,4.11),-1.11,y,.141,False)
    return m
def frontages():
    m=Mesh(79204);q=m.rng
    # Gable fittings, kettle barrels, hinges and hanging trade emblems.
    for i,(typ,base,t,s,l,landing,low,x,y) in enumerate(read('blocks')):
        def P(a,b,c):return local((s*a,s*b,s*c),base,t)
        side=1 if i%2 else -1
        if i%3!=0 and typ>=8:
            stick(m,'Pitch',P(side*2.61,4.59,3.21),P(side*2.61,6.42,3.21),.151)
            stick(m,'WaterOak',P(side*2.61,4.71,2.69),P(side*2.61,5.46,3.21),.119)
            for y0 in (5.412,6.146):line(m,'gold',P(side*2.61,y0,2.782),P(side*2.61,y0,3.27),.027,n=5)
            box(m,'SmokeLarch',P(side*2.61,5.81,2.54),(.139,1.105,.743),t)
            for j in (-1,1):
                line(m,'gold',P(side*2.61+j*.061,5.81,2.53),P(side*2.61+j*.144,5.81,2.53),.252,.236,6 if i%2 else 4)
        if i%3==0:
            a,b=P(-side*2.22,5.44,.051),P(-side*3.554,5.44,.051)
            stick(m,'WaterOak',a,b,.854,.201)
            for p in (a,b):stick(m,'PortTarOak',at(p,z=-2.722),at(p,z=.07),.162)
            keg(m,P(-side*2.631,5.41,.181),.368,.878,False)
        if i%5==1:
            for a in range(3):
                p=P(side*(2.27+a*.63),5.443,.249)
                box(m,'SplitAlder',p,(.637,.721,.607),t)
                for j in (-1,1):box(m,'iron',local((.192*j,0,0),p,t),(.042,.761,.622),t)
        if i%6==0:
            line(m,'iron',P(3.57,-1,1.976),P(3.57,-1,15.219),.182,n=8)
            line(m,'PortGreenCopper',P(3.57,-1,15.171),P(3.57,-1,15.458),.34,.116,8)
    return m

def regalia():
    m=Mesh(2276)
    # Free the middle of the hall for audiences. Buffets and benches are mirrored.
    for sign in (-1,1):
        for j in range(3):
            x=-77.21-j*7.124;y=sign*5.438
            box(m,'PortTarOak',(x,y,1.199),(5.819,1.467,.204))
            for u in (-1,1):
                box(m,'SmokeLarch',(x+u*2.35,y,.712),(.224,1.113,1.028))
                for v in (-1,1):
                    box(m,'gold',(x+u*2.356,y+v*.419,1.094),(.243,.25,.082))
            box(m,'Wine',(x,y,1.31),(5.796,.449,.037))
            for v in (-1,1):box(m,'gold',(x,y+v*.188,1.333),(5.805,.032,.022))
            for i in range(-2,3):
                a=x+i*1.059
                line(m,'PortPewter',(a,y-sign*.399,1.309),(a,y-sign*.399,1.372),.227,.254,12)
                line(m,'gold',(a+.294,y-sign*.092,1.32),(a+.294,y-sign*.092,1.492),.043,.105,9)
                p=(a,y-1.11*sign,.751)
                box(m,'WaterOak',p,(.653,.611,.136))
                box(m,'Wine',at(p,y=-.252*sign,z=.416),(.638,.124,.863))
                for dx in (-.237,.237):stick(m,'SmokeLarch',at(p,dx,0,-.565),at(p,dx,0,.033),.107)
            for u in (-2.15,0,2.15):
                line(m,'gold',(x+u,y+.106,1.33),(x+u,y+.106,1.911),.117,.067,10)
                line(m,'Sailcloth',(x+u,y+.106,1.891),(x+u,y+.106,2.217),.053,n=9)
                line(m,'PortGlow1',(x+u,y+.106,2.21),(x+u,y+.106,2.35),.043,.006,6)
        for x in (-97,-88,-80,-72):
            y=sign*11.686
            box(m,'Wine',(x,y,10.629),(2.437,.121,6.37))
            for d in (-1,1):box(m,'gold',(x+d*1.102,y,10.688),(.125,.151,6.219))
            stick(m,'gold',(x-1.517,y,13.757),(x+1.516,y,13.757),.148)
            line(m,'gold',(x,y,10.876),(x,y-sign*.119,10.876),.849,n=6)
            line(m,'Woad',(x,y-sign*.133,10.876),(x,y-sign*.154,10.876),.711,n=6)
            box(m,'gold',(x,y-sign*.17,10.93),(.27,.118,1.107))
        for y in (sign*4.479,sign*8.331):
            box(m,'Reef',(-108.82,y,4.323),(.808,1.772,8.483))
            box(m,'Marl',(-108.67,y,8.348),(1.493,2.53,.624))
        for y in (sign*2.47,sign*6.37):
            box(m,'Wine',(-108.278,y,4.658),(.18,2.463,6.513))
            for j in (-1,1):box(m,'gold',(-108.141,y+j*1.14,4.657),(.156,.111,6.456))
        for k in range(6):
            y=sign*(3.25+k*.161)
            stick(m,'gold',(-102.64,y,5.28),(-102.64,y+sign*.993,6.931),.093)
    # Raised canopy over the baron's seat with bronze sunburst and a broken-key pattern.
    box(m,'PortTarOak',(-105,0,5.439),(5.347,8.16,.597))
    for sign in (-1,1):
        line(m,'PortGreenCopper',(-102.499,3.664*sign,.761),(-102.499,3.664*sign,5.546),.211,.154,12)
    line(m,'PortGreenCopper',(-103,0,6.988),(-102.59,0,6.988),1.904,n=20)
    for i in range(20):
        t=tau*i/20
        stick(m,'gold',(-102.499,.36*cos(t),6.988+.36*sin(t)),(-102.499,2.47*cos(t),6.988+2.47*sin(t)),.112)
    for j in range(18):
        x=-69.417-j*1.66
        for sign in (-1,1):
            box(m,'gold',(x,sign*1.778,.27),(.368,.368,.019),45)
            box(m,'Wine',(x,sign*1.778,.282),(.247,.247,.014),45)
    return m
