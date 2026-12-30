"""Silhouettes for the Violet Coast. Centimetres, grounded trunk pivots."""
from build_w05_forest import Model,bough,bark,material,scaled,rgb,add,diff,unit,times,cos,sin,pi
def ray(p,a,l,h):
    return add(p,(l*cos(a),l*sin(a),h))
def foot(m,b,r,c,roots):
    q=m.r
    m.pole((0,0,-r*1.9-35),b,r*1.67,r*1.1,c,8)
    for i in range(roots):
        a=i*2.399+q.uniform(-.26,.26)
        k=ray((0,0,0),a,q.uniform(1.4,2.1)*r,.19*r)
        m.pole(b,k,r*q.uniform(.37,.54),r*.32,c,5)
        m.pole(k,ray(k,a+q.uniform(-.67,.67),r*q.uniform(1.2,2.76),-.96*r),r*.36,.059*r,c,4)
def spray(m,o,a,length,dip,col):
    # Offset two leafy fans and let outer growth sag away from the crown.
    # Consume the same two random draws as a conifer bough, keeping the forks.
    roll,twist=m.r.uniform(-.45,.62),m.r.uniform(-.57,.57)
    for i,angle in enumerate([roll-.54,roll+.81]):
        head=a+twist*(i-.5)
        side=(-sin(head),cos(head),0.)
        axis=add(times(side,cos(angle)),(0,0,sin(angle)))
        span=length*(1+.19*(i-.45)*twist)
        lift=.51*dip+.18*roll-.15*i
        mid=ray(o,head,span*.475,span*(.51*lift+.091+.08*twist))
        end=ray(mid,head+twist*.46,span*.513,span*(.49*lift-.125-.13*roll))
        def point(p,w):return add(p,times(axis,w*span*.414))
        for p,q,u,v,f in [(o,mid,0,.49,.79),(mid,end,.49,1,1.04)]:
            m.face([point(p,-.897),point(p,.897),point(q,.897),point(q,-.897)],
                   scaled(col,f),card=True,uv=[(u,0),(u,1),(v,1),(v,0)],
                   normal=unit((cos(head)*.41,sin(head)*.41,1.)))
def broad(seed,kind,h,w,col,swing):
    m=Model(seed);q=m.r
    oak=kind=='Oak'
    c=rgb(81,66,52) if oak else rgb(117,111,85)
    r=h*(.036 if oak else .017)
    bottom=(r*.31,r*-.16,r*1.7)
    foot(m,bottom,r,c,7 if oak else 4)
    for j in range(1 if oak else 3):
        a0=2.094*j+q.uniform(-.52,.52)
        lean=q.uniform(0.,.16)*w
        head=h*(1 if j==0 else q.uniform(.66,.91))
        def axis(f):
            return ray((w*swing*f**1.4+w*.028*sin(14*f),w*.069*sin(f*9.4),head*f),a0,(.07 if oak else .34)*w*f+lean*f,f)
        R=r if oak else r*.69
        last=bottom
        for f in [.17,.31,.435,.683,.847]:
            p=axis(f)
            m.pole(last,p,R,R*(1-.82*f),c,7 if oak else 5);R*=1-.754*f;last=p
        n=13 if oak else 5
        for i in range(n):
            f=(i+.39)/n
            a=i*2.39996+a0+q.uniform(-.251,.26)
            rise=q.uniform(.168,.295)
            org=axis(.261+f*.42)
            length=(.74 if oak else .37)*w*q.uniform(.69,1.18)*(1-.59*f**2)
            knee=ray(org,a+q.uniform(-.68,.66),length*.52,head*rise*.295)
            tip=ray(knee,a,length*.42,head*rise*.695)
            m.pole(org,knee,r*(.49-.31*f),r*.236,c,5)
            m.pole(knee,tip,r*.243,r*.087,c,4)
            toe=ray(knee,a+q.choice([-1.1,.94]),length*.49,rise*head*.412)
            m.pole(knee,toe,r*.194,r*.053,c,4)
            for base,axis0,count in [(tip,a,6 if oak else 4),(toe,a+.6,3)]:
                for t in range(count):
                    arm=axis0+t*2.39996+q.uniform(-.31,.31)
                    size=w*q.uniform(.292,.518)*(.92 if oak else .74)
                    color=scaled(col,q.uniform(.72,1.19)*(.65+.57*f))
                    spray(m,base,arm,size,q.uniform(-.479,.493)+.307*f,color)
            if i%4==1:
                twig=ray(org,a-1.11,length*.61,-head*.054)
                m.pole(org,twig,r*.21,2.8,c,4)
                m.pole(twig,ray(twig,a-.52,length*.235,head*.035),3,.66,c,3)
        for t in range(7):
            spray(m,last,t*2.4,w*.36,q.uniform(.23,.76),scaled(col,1.03))
    return m
def pine(seed,h,w,col,lean):
    m=Model(seed);q=m.r
    r=h*.014;b=(4,0,r*2.58);c=rgb(115,75,51)
    foot(m,b,r,c,5)
    def trunk(f):return (lean*w*f*f+sin(11*f)*w*.06,cos(7*f)*w*.047,h*f)
    last=b
    for j in range(1,7):
        f=j/6.
        tip=trunk(f)
        m.pole(last,tip,r*(1.164-f+.068),r*(1.04-f),c,7)
        last=tip
    for j in range(15):
        f=.127+.053*j
        a=j*2.4;org=trunk(f)
        p=ray(org,a,w*q.uniform(.136,.391),-h*q.uniform(.013,.065))
        m.pole(org,p,r*(1-f)*.374,1.47,bark,4)
    for j in range(9):
        f=.397+.061*j
        for k in range(3 if j<4 else 4):
            a=2*pi*k/(3 if j<4 else 4)+j*2.4+q.uniform(-.32,.32)
            p=trunk(f);size=w*(1-(f-.412)**2*2.56)*q.uniform(.51,.968)
            elbow=ray(p,a,size*.47,-size*.19)
            tip=ray(elbow,a+.137,size*.364,size*q.uniform(.08,.38))
            m.pole(p,elbow,r*.222,3.8,c,4)
            m.pole(elbow,tip,4.,1.4,bark,3)
            for t in [-.696,.07,.87]:
                bough(m,elbow,a+t,size*q.uniform(.474,.78),q.uniform(-.29,.49),scaled(col,q.uniform(.76,1.12)*(.53+.55*f)))
            bough(m,tip,a,size*.45,.45,scaled(col,1.13))
    for j in range(6):bough(m,trunk(.934),j*1.047,w*.206,.82,col)
    return m
def breakage(seed,fallen):
    m=Model(seed);q=m.r
    c=rgb(106,87,63);wood=rgb(154,118,73)
    b=(5,4,50);foot(m,b,32,c,6)
    d=(-18,11,151 if fallen else 354)
    e=(21,-14,195 if fallen else 664)
    m.pole(b,d,35,27,c,7);m.pole(d,e,28,21,c,7)
    for j in range(8):
        p=ray(e,pi*.25*j,14,-4)
        m.pole(p,ray(p,pi*.25*j,3,q.uniform(9,65)),9,1,wood,4)
    if fallen:
        m.pole((23,13,57),(221,91,36),24,21,c,7);m.pole((219,91,36),(505,39,22),22,14,c,6)
        for j in range(6):
            p=(50+j*74,61,31);m.pole(p,ray(p,1.57+j*pi,q.uniform(36,151),q.uniform(8,66)),7.,1.66,c,4)
    else:
        for j in range(6):
            a=j*2.4;h=216+63*j
            p=(-12,4,h);b1=ray(p,a,q.uniform(80,182),q.uniform(11,136))
            m.pole(p,b1,12,6,c,5);m.pole(b1,ray(b1,a-.629,58,98),6,1.6,c,4)
            m.pole(b1,ray(b1,a+.36,70,-32),6,1.6,c,4)
    return m
def coppice(seed,col,h):
    m=Model(seed);q=m.r
    for i in range(5):
        a=i*2.4;org=ray((0,0,-25),a,h*.11,0)
        bend=ray(org,a,h*q.uniform(.13,.21),h*q.uniform(.35,.52))
        tip=ray(bend,a-.27,h*q.uniform(.14,.29),h*q.uniform(.31,.53))
        m.pole(org,bend,h*.026,h*.013,bark,4);m.pole(bend,tip,h*.015,h*.006,bark,4)
        for j in range(4):spray(m,tip if j>1 else bend,a+q.uniform(-1.4,1.4),h*q.uniform(.372,.601),q.uniform(-.15,.88),scaled(col,q.uniform(.58,1.21)))
    return m
def clump(seed,col,h,wide):
    m=Model(seed);q=m.r
    for j in range(9):
        a=j*2.4
        p=ray((0,0,-3.3),a,q.uniform(.06,1.29)*h,q.uniform(-3,1))
        for i in range(5):
            b=2.4*i+a;H=h*q.uniform(.563,1.27)
            tip=ray(p,b,H*q.uniform(.31,.779),H*q.uniform(.47,1.))
            t=ray(p,b,.123*H,H*.623);width=H*wide
            A=ray(t,b+pi/2,width,0);B=ray(t,b-pi/2,width,0)
            m.face([p,A,tip,B],scaled(col,q.uniform(.56,1.21)),normal=(0,0,1))
            m.face([B,tip,A,p],scaled(col,q.uniform(.51,1.14)),normal=(0,0,1))
    return m
def models():
    for i,(h,w,t,c)in enumerate([(1540,866,.28,(108,132,71)),(1820,968,-.23,(88,114,57)),(1240,798,.46,(137,132,61))]):
        yield 'GaleOak'+str(i),broad(4131+i,'Oak',h,w,rgb(*c),t),'West_Oak'
    for i,(h,w,t,c)in enumerate([(971,546,.21,(122,143,72)),(1365,593,-.18,(83,121,86)),(686,414,.35,(158,137,68))]):
        yield 'Carr'+str(i),broad(884+i,'Carr',h,w,rgb(*c),t),'West_Oak'
    for i,(h,w,t,c)in enumerate([(2310,531,-.53,(59,87,58)),(1675,433,.21,(70,94,58))]):
        yield 'Scot'+str(i),pine(336+i,h,w,rgb(*c),t),'W05_Bough'
    for i in [0,1]:yield 'Snag'+str(i),breakage(571+i,i==0),None
    for i,c in enumerate([(99,115,53),(142,121,58),(72,101,58)]):
        yield 'Coppice'+str(i),coppice(502+i,rgb(*c),[253,179,311][i]),'West_Oak'
    for i,(c,h,w) in enumerate([((153,133,67),59,.031),((128,138,63),45,.028),((86,109,52),69,.072),((153,93,44),52,.078)]):
        yield 'Bent'+str(i),clump(44+i,rgb(*c),h,w),None



def nest(seed,moss):
    """Undergrowth following the ground plane. Model origin stays below the humus."""
    m=Model(seed);q=m.r
    for j in range(10):
        az=j*2.399+q.uniform(-.292,.292)
        radius=q.uniform(11,136)
        x,y=cos(az)*radius*1.35,sin(az)*radius*.75
        r=q.uniform(21,54)
        hue=q.choice([(63,73,35),(91,89,39),(67,75,38),(91,68,34)])if moss else q.choice([(73,59,39),(85,68,48),(64,56,38)])
        col=rgb(*hue)
        loop=[ray((x,y,-3),i*2*pi/7,r*q.uniform(.62,1.14),q.uniform(-4,7)) for i in range(7)]
        c=ray((x,y,1.),q.uniform(0,6.28),r*.27,r*(.35 if moss else .16))
        for i,p in enumerate(loop):
            b=loop[i-1]
            m.face([p,b,c],scaled(col,q.uniform(.63,1.19)),normal=(0,0,1))
            m.face([b,p,(p[0],p[1],-31),(b[0],b[1],-31)],scaled(col,.31),normal=(0,0,1))
        if j in (1,5,8):
            for i in range(4):
                ang=i*1.47+j
                p=ray(c,ang,r*.55,-1)
                m.pole(p,ray(p,ang,q.uniform(39,77),-r*.51),2.56,.86,bark,3)
        for i in range(9 if moss else 6):
            a=i*2.399+az
            b=ray((x,y,-14),a,r*.41,0)
            h=q.uniform(28,66)
            mid=ray(b,a,h*.32,h*.79)
            tip=ray(mid,a,h*.519,h*.122)
            w=h*(.069 if moss else .031)
            m.face([b,ray(mid,a+pi/2,w,0),tip,ray(mid,a-pi/2,w,0)],scaled(col,q.uniform(.92,1.79)),normal=(0,0,1))
            m.face([b,ray(mid,a-pi/2,w,0),tip,ray(mid,a+pi/2,w,0)],scaled(col,.82),normal=(0,0,1))
    return m

def bilberry(seed,foliage):
    m=Model(seed);q=m.r
    for j in range(10):
        a=j*2.3999+q.uniform(-.392,.392)
        radius=q.uniform(18,161)
        p=ray((0,0,-18),a,radius,0)
        h=q.uniform(41,104)
        for i in range(3):
            t=a+i*2.13
            top=ray(p,t,h*.42,h*.68)
            m.pole(p,top,2.1,1.2,bark,3)
            spray(m,top,t,h*q.uniform(.73,1.26),q.uniform(.18,1.06),scaled(foliage,q.uniform(.62,1.17)))
    return m

