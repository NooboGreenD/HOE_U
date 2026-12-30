"""Cable inclines, 750 mm mine track and trucks, in local metres."""
from w04_works import *

def rails(m,p,start,end):
    for s in (-1,1):
        for z,width,height,key in ((.058,.114,.021,'Pitch'),(.083,.036,.056,'iron'),(.112,.064,.022,'PortPewter')):
            stick(m,key,p(start,.375*s,z),p(end,.375*s,z),width,height)
    N=ceil((end-start)/.63)
    for k in range(N):
        x=start+(end-start)*(k+.5)/N
        stick(m,'WaterOak',p(x,-.699,.016),p(x,.699,.016),.171,.071)
        for s in (-1,1):
            stick(m,'iron',p(x,.467*s,.042),p(x,.467*s,.084),.051)

def cage():
    m=Mesh(614)
    box(m,'PortTarOak',(0,0,-.224),(4.5,4.35,.265))
    for k in range(18):
        box(m,'SmokeLarch' if k%4 else 'WaterOak',(-2.125+.25*k,0,-.05),(.242,4.35,.104))
    rails(m,lambda *a:a,-2.241,2.241)
    for s in (-1,1):
        box(m,'Pitch',(0,s*2.08,-.28),(4.52,.184,.41))
        for x in (-2.09,0,2.09):
            box(m,'PortTarOak',(x,s*2.058,1.56),(.17,.18,3.54))
            for z in (.093,1.12,3.04):box(m,'iron',(x,s*2.056,z),(.211,.23,.135))
        for z in (.43,1.08,3.19):
            box(m,'WaterOak',(0,s*2.056,z),(4.46,.133,.153))
            box(m,'WaterOak',(-2.09,0,z),(.139,4.16,.148))
        for x in (-2.07,2.07):
            stick(m,'iron',(x,s*2.066,2.34),(.41*x,s*2.066,3.147),.128)
            stick(m,'PortTarOak',(x,s*2.06,3.19),(0,s*2.06,3.816),.182)
        lamp(m,(-1.91,s*1.912,1.116),.406)
    for x in (-2.09,0,2.09):box(m,'PortTarOak',(x,0,3.23),(.22,4.398,.241))
    box(m,'iron',(0,0,3.85),(.24,4.44,.221))
    return m

def axle():
    m=Mesh(671)
    line(m,'Pitch',(0,-.639,0),(0,.639,0),.086)
    for s in (1,-1):
        for y,r,w,k in ((.375,.23,.116,'iron'),(.304,.257,.027,'Pitch'),(.44,.114,.127,'PortGreenCopper'),(.515,.067,.067,'gold')):
            line(m,k,(0,s*(y-w/2),0),(0,s*(y+w/2),0),r,None,18)
        for j in range(6):
            a=j*pi/3
            stick(m,'Pitch',(.085*cos(a),s*.438,.085*sin(a)),(.21*cos(a),s*.438,.21*sin(a)),.044)
    return m

def truck():
    m=Mesh(665)
    box(m,'PortTarOak',(0,0,.574),(2.295,1.159,.163))
    for s in (1,-1):
        box(m,'iron',(0,s*.538,.472),(2.342,.127,.148))
        box(m,'Pitch',(1.13*s,0,.55),(.127,1.304,.206))
        for i in range(4):
            z=.733+.193*i
            box(m,'SmokeLarch' if i%2 else 'WaterOak',(0,s*(.528+.035*i),z),(2.18+.082*i,.073,.189))
            box(m,'SmokeLarch',(s*(1.053+.041*i),0,z),(.087,1.07+.07*i,.191))
        for x in (-1,0,1):
            stick(m,'PortGreenCopper',(x*1.069,.564*s,.64),(x*1.19,.727*s,1.464),.09)
            for z,y in ((.688,.621),(1.339,.756)):
                line(m,'gold',(x*z*.071+x*1.045,y*s,z),(x*z*.071+x*1.045,(y+.025)*s,z),.029)
        box(m,'iron',(0,s*.67,1.444),(2.503,.112,.103))
        box(m,'iron',(s*1.193,0,1.444),(.116,1.328,.103))
        line(m,'iron',(1.28*s,-.56,.566),(1.28*s,.56,.566),.064)
    return m

def ore():
    m=Mesh(664);q=m.rng
    box(m,'PortGalena',(0,0,1.288),(2.212,1.156,.22))
    for k in range(82):
        x,y=q.uniform(-.951,.951),q.uniform(-.432,.432)
        r=q.uniform(.092,.235)
        boulder(m,(x,y,1.383+.206*(1-x*x-2*y*y)),(r,r*.83,r*.71),q.randrange(180),q.choice(['PortGalena','PortCinder','PortDampStone','PortGreenCopper']))
    return m

def drum():
    m=Mesh(669)
    line(m,'Pitch',(0,-3.241,0),(0,3.241,0),.192,None,16)
    for s in (-1,1):
        for y,r,w,k in ((2.434,.78,.31,'iron'),(2.222,.897,.073,'PortGreenCopper'),(2.625,.898,.078,'PortGreenCopper'),(2.891,.297,.29,'gold')):
            line(m,k,(0,s*(y-w/2),0),(0,s*(y+w/2),0),r,None,24)
        for idx in range(10):
            a=idx*tau/10
            stick(m,'WaterOak',(.12*cos(a),s*2.687,.12*sin(a)),(.85*cos(a),s*2.687,.85*sin(a)),.131)
    return m


def stage(m,o,t,length,i,upper):
    def p(x,y,z):return local((x,y,z),o,t)
    lip=2.28 if upper else 2.58
    if not upper:
        # Thin transfer plate clears the rise of the deck while its leading edge leaves the landing.
        box(m,'iron',p(2.435,0,-.021),(.33,4.31,.038),t)
    r=length-lip
    box(m,'PortTarOak',p(lip+r/2,0,-.214),(r,4.59,.257),t)
    n=ceil(r/.301)
    for k in range(n):
        box(m,'SmokeLarch' if k%4 else 'WaterOak',p(lip+(k+.5)*r/n,0,-.048),(r/n-.011,4.58,.102),t)
    for s in (-1,1):
        for h in (.486,1.116):
            stick(m,'WaterOak',p(2.38 if upper else 4.12,s*2.186,h),p(length-.1,s*2.186,h),.126)
        stick(m,'Pitch',p(lip,s*2.147,-.32),p(length,s*2.147,-.32),.317)
        n=ceil(r/3.2)
        for k in range(n+1):
            x=2.411+(r-.222)*k/n if upper else 4.12+(length-4.24)*k/n
            stick(m,'PortTarOak',p(x,s*2.18,-.43),p(x,s*2.18,1.276),.194)
            if k%4==0:lamp(m,p(x,s*2.18,1.263),.514)
            if upper and k<n:
                stick(m,'WaterOak',p(x,2.11*s,-.391),p(x+r/n,2.11*s,-3.81),.293)
                stick(m,'WaterOak',p(x+r/n,2.11*s,-.354),p(x+r/n,2.11*s,-3.84),.33)
                stick(m,'WaterOak',p(x,2.11*s,-3.62),p(x+r/n,2.11*s,-3.62),.265)
    for s in ([1] if upper else [1,-1]):
        if not upper:
            stick(m,'iron',p(2.53,2.77*s,.238),p(4.44,2.247*s,.294),.226)
            stick(m,'WaterOak',p(2.53,2.77*s,.494),p(4.39,2.178*s,1.161),.155)
        y=1.72 if upper else 2.77
        box(m,'PortGreenCopper' if s>0 else 'iron',p(2.528,y*s,.467),(.348,.326,.941),t)
        line(m,'Pitch',p(2.53,y*s,.92),p(2.26,y*s,1.362),.048)
        line(m,'gold' if s>0 else 'PortGreenCopper',p(2.26,(y-.128)*s,1.362),p(2.26,(y+.128)*s,1.362),.091)
        box(m,'gold',p(2.519,s*y,.826),(.367,.356,.072),t)
    gate=3.42 if upper else 9.18
    # A tally board over the landing matches the adit's number of brass bars.
    for s in [-1,1]:
        stick(m,'WaterOak',p(gate,s*2.138,.32),p(gate,s*2.138,3.54),.217)
        stick(m,'WaterOak',p(gate,s*2.138,2.46),p(gate,s*1.344,3.313),.126)
    box(m,'PortTarOak',p(gate,0,3.425),(.294,4.812,.372),t)
    box(m,'Pitch',p(gate,0,3.521),(.38,1.689,.842),t)
    for k in range(i+1):
        box(m,'gold',p(gate,.258*(k-i/2),3.51),(.431,.085,.52),t)

def machinery():
    m=Mesh(34971)
    for i in range(5):
        bottom,top,t,reach,run,bridge=incline(i)
        def p(*xyz):return local(xyz,top,t)
        def q(*xyz):return local(xyz,bottom,t)
        stage(m,top,t,bridge+4,i,True)
        stage(m,bottom,t,6.45,i,False)
        rails(m,q,2.28,run+1.328)
        for s in (-1,1):
            # Paired guide cables entirely beyond the cage clearance.
            for x in (-1.84,1.84):
                line(m,'Pitch',q(x,2.36*s,-.57),p(x,2.36*s,4.56),.061,None,7)
                stick(m,'PortTarOak',p(x,3.12*s,-1.47),p(.21*x,3.12*s,8.48),.43)
                stick(m,'PortTarOak',p(x,3.12*s,-1.21),p(bridge+1.68,2.91*s,-4.43),.52)
                stick(m,'WaterOak',p(x,3.12*s,.06),p(-.22*x,3.12*s,6.18),.218)
                stick(m,'WaterOak',p(x,3.12*s,4.516),p(x,2.24*s,4.516),.26)
            for z in (-.68,2.96,4.51,6.29,8.41):
                stick(m,'WaterOak',p(-2.39,3.12*s,z),p(2.39,3.12*s,z),.38)
            stick(m,'PortTarOak',p(1.69,3.12*s,2.85),p(10,2.81*s,-2.628),.36)
            stick(m,'PortTarOak',p(-2.21,3.12*s,8.44),p(-2.21,-3.12*s,8.44),.34)
            stick(m,'PortTarOak',p(2.21,3.12*s,8.44),p(2.21,-3.12*s,8.44),.34)
            for k in range(16):
                x=-2.51+.332*k
                stick(m,'WaxShakes',p(x,0,9.98),p(x,3.88*s,8.47),.329,.164)
            lamp(m,p(2.04,3.11*s,4.732),.726)
            # Heavy timber facing and bronze stops at the ore chute.
            box(m,'iron',q(run+1.46,s*.375,.227),(.24,.194,.442),t)
            stick(m,'PortTarOak',q(run+1.859,s*1.247,0),q(run+1.859,s*1.247,4.631),.282)
            for k in range(5):
                x=run+1.73-k*.36;z=4.47-.351*k
                box(m,'SmokeLarch',q(x,s*.89,z),(.621,.112,.489),t)
                stick(m,'WaterOak',q(x,s*.88,z-.22),q(x,0,z-.22),.48,.146)
            stick(m,'Pitch',q(run+1.871,s*1.247,4.55),q(run+.19,s*.925,2.864),.116)
        stick(m,'PortTarOak',q(run+1.46,-1.291,.454),q(run+1.46,1.291,.454),.269)
    return m


def faultstone():
    # Fragmented beds run along each face. Avoid the mouths, the descending road and the guides.
    m=Mesh(44073);q=m.rng
    for j in range(18,1200,2):
        k,n=portal(j//N)
        if abs(k-j)<n+4:continue
        lo,hi=ring(j,6),roof(j)
        if hi[2]-lo[2]<4:continue
        for f in (.158,.325,.598,.783):
            if q.random()<.25:continue
            u=f+.045*sin(j*.137+f*3)+q.uniform(-.027,.027)
            l=min(8,int(u*9));a=mix(profile(j,l),profile(j,l+1),u*9-l)
            tangent=degrees(atan2(ring(j+1)[1]-ring(j-1)[1],ring(j+1)[0]-ring(j-1)[0]))
            r=dist(ring(j,6),ring(j+1,6))
            for w in range(q.choice([2,3,3,5])):
                tint=q.choice(['Reef','PortDampStone','CapeMarl','Reef','PortCinder','PortLichen','CapeGris']) if w else 'CapeGris'
                v=local((q.uniform(-r,r),q.uniform(-.32,.68),q.uniform(-.43,.39)),a,tangent)
                boulder(m,v,(q.uniform(.35,.99)*r+.22,q.uniform(.6,1.52),q.uniform(.262,1.29)),tangent+q.uniform(-17,15),tint,.376)
    return m

def bins():
    m=Mesh(17865);q=m.rng
    for i in range(5):
        bottom,top,t,reach,run,bridge=incline(i)
        def p(*xyz):return local(xyz,top,t)
        # Sorting table, divided bays, sloped grizzly and iron scales beside each headframe.
        y=5.56*(-1 if i in (0,1,3) else 1)
        x=bridge+6.53
        base=p(x,y,-.21)
        for k in (-1,0,1):
            o=local((k*1.854,0,0),base,t)
            for s in (-1,1):
                for v in (-1,1):
                    box(m,'PortTarOak',local((s*.902,v*1.411,.652),o,t),(.125,.152,1.647),t)
                for z in range(6):
                    box(m,'SmokeLarch',local((s*.88,0,.129+.21*z),o,t),(.131,2.88,.187),t)
                    if s==1:box(m,'WaterOak',local((0,copysign(1.33,y),.158+.21*z),o,t),(1.78,.125,.19),t)
            for n in range(43):
                d=q.uniform(-.622,.622);e=q.uniform(-1.16,1.16)
                z=.242+(.91-.62*abs(d)-.26*abs(e))*(.81+.21*k)
                boulder(m,local((d,e,z),o,t),(.31,.36,.38),t+q.randrange(70),['PortGalena','PortDampStone','Reef'][k])
            for n in range(7):
                dx=-.788+n*.26
                stick(m,'iron',local((dx,copysign(1.42,y),2.04),o,t),local((dx,copysign(.213,y),1.31),o,t),.067)
            for s in (-1,1):
                box(m,'PortTarOak',local((s*.75,copysign(1.42,y),1.516),o,t),(.117,.139,1.194),t)
            stick(m,'WaterOak',local((-.97,copysign(1.42,y),2.04),o,t),local((.97,copysign(1.42,y),2.04),o,t),.127)
        # Chalk-white ore flecks, broken stone and rubble at the foot of the loading chute.
        for n in range(63):
            r=q.uniform(.068,.262)
            d=q.uniform(run-3.54,run+1.37)
            e=q.choice([-1,1])*q.uniform(1.,1.97)
            boulder(m,local((d,e,.21*r),bottom,t),(r,r*.864,r*.732),q.randrange(360),'PortGalena')
    return m


def pastures(k,d):
    m=Mesh(1769+ord(k[1]));q=m.rng
    for run in d['fence']:
        for j,(a,b) in enumerate(zip(run,run[1:])):
            t=degrees(atan2(b[1]-a[1],b[0]-a[0]))
            # Core and a staggered pair of courses, with broad inclined coping.
            if k=='G2' and j%37<14:
                for z in (.47,.96):stick(m,'SmokeLarch',at(a,z=z),at(b,z=z),.108,.158)
                if j%2==0:stick(m,'PortTarOak',at(a,z=-.26),at(a,z=1.21),.183)
            else:
                stick(m,'Reef',at(a,z=.263),at(b,z=.263),.678,.812)
                for i in range(2):
                    for z in (.243,.562,.858):
                        c=mix(a,b,.241+.5*i+q.uniform(-.041,.041))
                        chip(m,q.choice(['Reef','PortDampStone','PortLichen','CapeGris']),at(c,z=z),(.681,.811 if z<.5 else .724,.39),t+q.uniform(-6,6),.105)
            if j in (0,len(run)-2):
                c=a if j==0 else b
                box(m,'PortTarOak',at(c,z=.611),(.259,.26,1.563),t)
                box(m,'iron',at(c,z=1.283),(.29,.29,.12),t)
    for x,y,z,t,key in d['stuff']:
        p=(x,y,z)
        if key=='rick':continue
        if key=='cart':handcart(m,at(p,z=-.073),t+q.uniform(-42,26));continue
        if key!='shed':continue
        # Open-fronted byre with a lean-to manger. A high side vent under the ridge.
        def pos(*v):return local(v,p,t)
        box(m,'PortDampStone',pos(0,0,-.685),(7.13,9.12,1.63),t)
        for side in (-1,1):
            for j in (-4.2,0,4.2):
                box(m,'PortTarOak',pos(side*3.13,j,1.831),(.315,.349,3.682),t)
            for i in range(10):
                height=.313+.293*i
                box(m,'SmokeLarch',pos(0,4.21*side,height),(6.45,.175,.273),t)
                if side==1:box(m,'WaterOak',pos(3.21,0,height),(.174,8.52,.282),t)
            for j in range(29):
                offset=-5.04+.36*j
                stick(m,'Wheat' if j%3 else 'Rye',pos(.02,offset,5.83),pos(side*4.184,offset,3.152+q.uniform(-.085,.085)),.37,.416)
            for j in (-4.22,0,4.22):
                stick(m,'PortTarOak',pos(0,j,5.693),pos(side*3.721,j,3.09),.298)
                stick(m,'WaterOak',pos(-3.16,j,2.369),pos(-1.734,j,3.47),.18)
            for i in range(7):
                box(m,'SmokeLarch',pos(.37,side*4.184,3.31+i*.301),(6.-i*.76,.18,.299),t)
            for v in (1.45,3.71):
                box(m,'WaterOak',pos(-3.412,side*v,.871),(.146,.159,1.477),t)
            for h in (.427,1.205):
                box(m,'PortTarOak',pos(-3.428,2.586*side,h),(.171,2.478,.135),t)
            for j in range(9):
                yoff=side*(1.5+j*.266)
                stick(m,'WaterOak',pos(-3.39,yoff,.427),pos(-3.798,yoff,1.15),.067)
            lamp(m,pos(-3.52,side*4.21,2.511),.449)
        box(m,'PortTarOak',pos(0,0,5.926),(.33,10.66,.301),t)
        box(m,'WaterOak',pos(-3.23,0,3.39),(.31,9.15,.292),t)
        for j in range(4):
            box(m,'SmokeLarch',pos(-3.94,0,.112-j*.128),(1.3,2.42,.156),t)
        for j in (-1,1):
            box(m,'SmokeLarch',pos(-5.83,j*2.83,.236),(.918,2.316,.432),t)
            box(m,'PortGreenCopper',pos(-5.83,j*2.83,.458),(.736,2.11,.041),t)
            for a in (-1,1):
                box(m,'WaterOak',pos(-5.83+.401*a,j*2.83,.376),(.115,2.39,.38),t)
                box(m,'WaterOak',pos(-5.83,j*2.83+1.11*a,.376),(.921,.129,.378),t)
    return m


def catchworks(index):
    m=Mesh(1835+index);q=m.rng
    def pole(x,y,z,h,r):line(m,'WaterOak',(x,y,z),(x,y,h),r,r*.83,8)
    def cask(x,y,r):
        for a,b,lo,hi in [(0,.47,.86,1),(.47,.95,1,.86)]:
            line(m,'SmokeLarch',(x,y,a),(x,y,b),r*lo,r*hi,14)
        for z,rad in [(.09,.93),(.31,.989),(.68,.982),(.85,.932)]:
            line(m,'iron',(x,y,z),(x,y,z+.05),r*rad,None,14)
        for i in range(-2,3):
            off=i*.286*r
            b=sqrt((r*.82)**2-off**2)
            stick(m,'WaterOak',(x-b,y+off,.96),(x+b,y+off,.96),.273*r,.018)
    def fillet(x,y,z,sc):
        for a,b,r,v,key in ((0,.164,.013,.081,'PortPewter'),(.164,.334,.081,.013,'PortGalena'),(.334,.426,.014,.068,'PortGreenCopper')):
            line(m,key,(x,y,z-a*sc),(x+.012,y,z-b*sc),r*sc,v*sc,6)
    if index==0:
        # A drying rack with sagging net, pine floats and sinkers.
        for x in (-2.72,0,2.72):
            pole(x,0,-.55,3.012,.133)
            stick(m,'SmokeLarch',(x,.882,-.21),(x,0,1.94),.101)
        stick(m,'PortTarOak',(-2.87,0,2.73),(2.87,0,2.73),.16)
        def net(i,j):
            x=-2.68+i*.19
            return x,.128*cos(.368*i)*sin(.28*j),2.64-.189*j-.331*abs(sin(i*pi/14))
        for i in range(29):
            for j in range(11):
                if i<28:line(m,'WaterOak',net(i,j),net(i+1,j),.012,None,4)
                if j<10:line(m,'SmokeLarch',net(i,j),net(i,j+1),.012,None,4)
            if i%2==0:
                for j in (0,10):line(m,'gold' if not j else 'Pitch',net(i,j),at(net(i,j),z=.111),.051,None,6)
        cask(1.71,-.682,.383);cask(2.53,-.757,.339)
    else:
        for x in (-2.63,2.63):
            for s in (-1,1):
                pole(x,1.55*s,-.69,3.828 if s>0 else 3.28,.152)
                stick(m,'PortTarOak',(x,s*1.55,2.21),(x,s*.59,3.189+.13*s),.17)
            stick(m,'SmokeLarch',(x,-2.14,3.02),(x,2.14,3.845),.286)
        for j in range(22):
            x=-3.142+j*.30
            stick(m,'WaxShakes' if index==1 else 'PortGreenCopper',(x,-2.233+q.uniform(-.067,.06),3.12),(x,2.27,3.986),.297,.113)
        for i in range(6):
            box(m,'SmokeLarch',(0,1.535,.17+.315*i),(5.32,.144,.289))
        for y in (-1.35,.49):
            stick(m,'PortTarOak',(-2.74,y,2.75),(2.74,y,2.75),.126)
            for i in range(21):
                x=-2.27+i*.224
                if -.79<x<.81 or q.random()<.17:continue
                fillet(x,y,2.73,q.uniform(.811,1.267))
        for x in (-1.146,1.146):
            for y in (-1.55,-.817):pole(x,y,-.4,.899,.102)
        for i in range(5):box(m,'SmokeLarch',(0,-1.621+i*.214,.919),(3.248,.207,.122))
        for x in (-1.229,-.422,.394,1.193):
            box(m,'WaterOak',(x,-1.18,1.064),(.732,.91,.162))
            for j in range(4):
                line(m,'PortPewter',(x-.249,-1.47+.179*j,1.179),(x+.24,-1.463+.18*j,1.188),.086,.026,7)
        lamp(m,(-2.65,-1.33,1.861),.466)
        for x,y in [(2.091,-.9),(1.942,-.08),(-2.127,1.021),(-1.373,.947)]:cask(x,y,.367)
    return m

