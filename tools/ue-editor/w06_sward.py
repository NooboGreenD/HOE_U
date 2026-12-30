"""Lightweight grass geometry with rooted blades, bowed stems and seedheads."""
from w06_thicket import Model,ray,scaled,rgb,pi,sin,cos,unit,bough,bark
def herb(seed,h,r,color,head):
    m=Model(seed);q=m.r
    spin=q.uniform(-.57,.57)
    for i in range(9):
        a=i*2.39996;org=ray((0,0,-10),a,r*(i/9)**.66,0)
        high=h*q.uniform(.64,1.14)
        for j in range(5):
            phi=spin+j*2.39+a
            root=ray(org,phi,high*.149,-q.uniform(0,3))
            length=high*q.uniform(.68,1.18)
            bow=q.uniform(.1,.78)
            d=q.uniform(1.05,2.44)*min(1.2,h/41)
            p=ray(root,phi,bow*length*.42,10+length*.58)
            tip=ray(ray(p,phi,bow*length*.64,length*(.55-.48*bow)),spin,length*.16,0)
            n=unit((cos(phi)*.34,sin(phi)*.34,1))
            col=scaled(color,q.uniform(.51,1.15))
            points=[ray(root,phi+pi/2,d*.48,0),ray(p,phi+pi/2,d*.71,0),tip,ray(p,phi-pi/2,d*.71,0),ray(root,phi-pi/2,d*.48,0)]
            # Split the tapered blade at its knee for smooth colour falloff.
            m.face([points[0],points[1],points[3],points[4]],col,normal=n)
            m.parts[False][2][-4:]=[scaled(col,t)for t in (.23,.94,.94,.23)]
            m.face(points[1:4],col,normal=n)
            m.parts[False][2][-3:]=[scaled(col,t)for t in (.94,1.56,.94)]
            if j==2 and head and q.random()<.76:
                stem=ray(tip,spin,3.,.21*length)
                points=[tip,ray(stem,phi+pi/2,1.28,-length*.11),stem,ray(stem,phi-pi/2,1.28,-length*.11)]
                m.face(points,scaled(head,q.uniform(.6,1.17)),normal=n)
    return m

def ling(seed,h,r,tip):
    m=Model(seed);q=m.r
    for j in range(12):
        a=j*2.399
        pos=ray((0,0,-16.),a,q.uniform(.28,1.04)*r,0)
        h0=h*q.uniform(.51,1.09)
        for k in range(5):
            phi=k*2.4+a
            elbow=ray(pos,phi,h0*.309,h0*.611+10)
            end=ray(elbow,phi+.21,h0*.172,h0*q.uniform(.25,.62))
            n=unit((cos(phi)*.31,sin(phi)*.31,1))
            col=scaled(rgb(77,85,42),q.uniform(.6,1.53))
            width=h0*q.uniform(.074,.131)
            m.face([pos,ray(elbow,phi+pi/2,width,0),end,ray(elbow,phi-pi/2,width,0)],col,normal=n)
            m.parts[False][2][-4:]=[scaled(col,t)for t in (.19,.84,1.19,.84)]
            if k%2==0:
                flag=ray(end,phi,.083*h0,.18*h0)
                c=scaled(tip,q.uniform(.61,1.36))
                m.face([ray(elbow,phi,0,h0*.22),ray(end,phi+pi/2,width*.64,0),flag,ray(end,phi-pi/2,width*.64,0)],c,normal=n)
    return m
def meadow():
    for i,(h,w,c,s) in enumerate([(49,57,(142,142,68),(207,175,100)),(58,74,(100,123,58),(168,151,82)),(35,51,(83,107,56),None),
                    (64,72,(154,119,57),(188,158,105)),(47,65,(67,96,63),None),(38,59,(159,143,80),(237,226,182))]):
        yield 'Fescue'+str(i),herb(530+i,h,w,rgb(*c),rgb(*s)if s else None)
    for i,(h,w,c)in enumerate([(42,73,(133,72,97)),(68,96,(164,98,142)),(58,81,(123,93,56)),(55,106,(166,154,103))]):
        yield 'Bell'+str(i),ling(741+i,h,w,rgb(*c))
def larch(seed,col,h,r):
    m=Model(seed);q=m.r
    drift=q.uniform(-.026,.026)
    def stem(f):return (drift*h*f**2,11*sin(6.283*f),h*f)
    for i in range(4):m.pole(stem(i/4 if i else -.059),stem((i+1)/4),r*(1.06-.22*i),r*(.84-.229*i),bark,6)
    for i in range(11):
        t=i/11;f=.237+.753*t
        for j in range(5):
            a=1.2566*j+i*2.417+q.uniform(-.32,.32)
            p=stem(f+q.uniform(-.027,.023))
            size=h*q.uniform(.099,.182)*(1-.91*t)
            if j==3:m.pole(p,ray(p,a,size*.6,-.098*size),r*(1-t)*.212,1.3,bark,3)
            bough(m,p,a,size,q.uniform(-.39,.16)+.34*t,scaled(col,q.uniform(.69,1.18)*(.69+.44*t)))
    return m
def smallwood():
    for i,(h,r,c) in enumerate([(2880,44,(142,84,41)),(3420,51,(156,111,59)),(1730,29,(79,96,59)),(2230,35,(122,103,54))]):
        yield 'Mantle'+str(i),larch(4881+i,rgb(*c),h,r)


def distant(seed,far):
    # Small groups with shared wind exposure. A few broad crowns break the spires.
    m=Model(seed);q=m.r
    size=16000 if far else 4000
    count=q.randint(146,183) if far else q.randint(17,26)
    spin=q.random()*6.28
    for i in range(count):
        a=i*2.39996+spin+q.uniform(-.31,.31)
        f=(i/count)**.53
        radius=size*(.481+.089*sin(a*3+spin)+.039*sin(a*5-spin))*f
        x=cos(a)*radius+q.uniform(-103,103);y=sin(a)*radius+q.uniform(-112,112)
        broad=q.random()<.258
        h=q.uniform(1640,3300)*(1.12-.29*f)*(.758 if broad else 1)
        r=q.uniform(367,564)*(1.23 if far else 1)
        tint=q.choices([(170,86,42),(190,116,48),(70,91,55),(133,79,41)],weights=(33,29,25,13))[0]
        c=scaled(rgb(*tint),q.uniform(.71,1.14))
        if not far:m.pole((x,y,-470),(x,y,.62*h),36,17,bark,3)
        if broad:
            n=5 if far else 7
            rings=[]
            for w,z in ((.65,.32),(1,.67)):
                rings.append([ray((x,y,h*z),a+2*pi*j/n,w*r*q.uniform(1,1.55),q.uniform(-93,116))for j in range(n)])
            for j in range(n):
                b,t=rings
                m.face([b[j-1],b[j],t[j],t[j-1]],scaled(c,.62),(x,y,.5*h))
                m.face([t[j-1],t[j],(x,y,h)],scaled(c,q.uniform(.94,1.24)),(x,y,.5*h))
        else:
            for tier in range(1 if far else 2):
                n=5 if far else 6
                z=h*(.12 if far else .23+.309*tier)
                peak=(x+76*cos(a),y+46*sin(a),h*(1.0 if far else .714+tier*.286))
                rim=[ray((x,y,z),a+2*pi*j/n,r*(1-.293*tier)*q.uniform(.82,1.095),q.uniform(-99,102))for j in range(n)]
                for j in range(n):
                    m.face([rim[j-1],rim[j],peak],scaled(c,q.uniform(.68,1.12)+tier*.17),(x,y,z+92))
    return m

