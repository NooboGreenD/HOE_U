"""Layer of working harbour details and station stonework for W06 only."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from build_w06_approach import *
def coaster(i,moored=True):
    m=Mesh(7209+i)
    L=[1330,965,1160][i];w=[331,275,302][i]
    paint=['Wine','FadedBlue','Verdigris'][i]
    def pt(t,s,j):
        z=[-192,-57,34,132,203,233,269,282][j]
        half=w*(1-.45*t*t-.47*abs(t)**5)*(1-.19*t)
        return (L*t*(.91+.09*j/7),s*half*[.2,.72,.95,1.04,1,.98,.955,.97][j],z+82*t*t+18*t)
    for k in range(24):
        t=k/12-1;b=(k+1)/12-1
        for s in (-1,1):
            for j,c in enumerate(['Pitch','Bluestone',paint,'SaltOak','Pitch',paint,'gold']):
                a,d,e,f=pt(t,s,j),pt(b,s,j),pt(b,s,j+1),pt(t,s,j+1)
                m.face(c,[a,d,e],(0,0,50));m.face(c,[a,e,f],(0,0,50))
            for j in [3,5,7]:beam(m,'Pitch'if j!=7 else 'SaltOak',pt(t,s,j),pt(b,s,j),18,15)
            if 3<k<19 and k%2:
                p=pt(t,s,4)
                ring(m,'gold',p,24,5,16,'y')
                m.tube('Pitch',p,(p[0],p[1]+s*4,p[2]),21,21,12,'Pitch')
        m.face('oak',[pt(t,-1,7),pt(t,1,7),pt(b,1,7),pt(b,-1,7)],(0,0,0))
    for s in [-1,1]:
        for j in range(7):
            m.face('Pitch',[pt(s,-1,j),pt(s,1,j),pt(s,1,j+1),pt(s,-1,j+1)],(0,0,0))
        if moored:cable(m,pt(.68*s,-1,7),(s*678,-665,204),73,5,'wood')
        for j in range(3):
            a=pt((j-1)*.44,s,7)
            ring(m,'Pitch',(a[0],a[1]+s*24,a[2]-114),58,15,16,'y')
            beam(m,'wood',a,(a[0],a[1]+s*24,a[2]-58),8)
    x=-L*.54
    shoe(m,'SaltOak',(x,0,424),(442,351,234),32)
    shoe(m,'Verdigris',(x,0,555),(497,396,47),46)
    for s in [-1,1]:
        for j in range(5):m.box('light' if j%3 else 'teal',(x+(j-2)*72,s*178,456),(53,13,91))
        art.lantern(m,x+182,s*151,583)
    m.tube('iron',(x-105,0,555),(x-105,0,864),54,46,16,'Pitch')
    for z in (642,797,862):ring(m,'copper',(x-105,0,z),52,7,16)
    for u,h in [(.23,1904-i*112)]+([(-.33,1421)]if not i else []):
        x=u*L
        m.tube('oak',(x,0,275),(x,0,h),27,11,12)
        for z in (359,h-496,h-139):ring(m,'iron',(x,0,z),25,6,12)
        pennant(m,x,0,h,paint,269)
        for s in [-1,1]:
            cable(m,(x,0,h-146),pt(s*.9,1,7),53,4,'Pitch')
            for j in range(-2,3):cable(m,(x,0,h-425),pt(u+j*.09,s,7),16,3,'Pitch')
            for j in range(15):
                f=.07+j*.053
                def knot(a):
                    p=pt(u+a*.18,s,7)
                    return tuple(v*f+t*(1-f)for v,t in zip(p,(x,0,h-425)))
                beam(m,'wood',knot(-1),knot(1),4)
        for z,span in [(h-257,329),(h-596,469)]:
            m.tube('Pitch',(x,-span,z),(x,span,z),13,13,9)
            for j in range(12):
                def fold(t):return (x,span*(t/6-1),z-24-16*sin(t*pi/3)**2)
                m.tube('Shell',fold(j),fold(j+1),21,26,10)
                if j%2==0:ring(m,'Pitch',fold(j),26,5,12,'y')
            for s in (-1,1):cable(m,(x,s*span,z),(x,0,h-77),21,3)
    for j in range(3):butt(m,L*.51,(j-1)*89,305,38)
    beam(m,'SaltOak',(L*.82,0,335),(L+269,0,505),27)
    return m
def ships():
    for i,j in enumerate([0,3,5]):
        _,p,y,_=read('quays')['W06_Quay_'+str(j)]
        a=y*pi/180
        save('Coaster%d'%i,coaster(i),[p[0]-sin(a)*1560,p[1]+cos(a)*1560,-4500],y)

def terminus():
    m=Mesh(661)
    x,y,z=read('rail_before_pass')['H3_VokzalHarbour_01'][0]
    org=[a+b-c for a,b,c in zip([x,y,z],plan['station'],read('alignment')['old'])]
    # Open loggia, kept off the boarding edge. Freestanding rather than bricking over the doors.
    for s in [-1,1]:
        x=s*1798
        for d in (-1,1):
            m.box('Reef',(x,d*681,573),(89,92,1153))
            for h in range(63,1151,119):m.box('Ochre',(x,d*681,h),(108,111,53))
            curved_pipe(m,'copper',[(x-s*71,d*738,22),(x-s*71,d*738,989),(x-s*71,d*791,1143)],12)
        for h in (567,1094,1150):m.box('Bluestone',(x,0,h),(118,1456,42))
        for d in (-1,1):
            beam(m,'SaltOak',(s*1828,d*729,1113),(s*1828,0,1689),74,48)
            beam(m,'Verdigris',(s*1866,d*739,1136),(s*1866,0,1712),58,32)
        m.tube('Pitch',(s*1805,0,1325),(s*1877,0,1325),132,132,28,'FadedBlue')
        for r in (87,137):ring(m,'gold',(s*1882,0,1325),r,10,24,'x')
        for j in range(8):
            t=j*pi/4
            beam(m,'gold',(s*1887,0,1325),(s*1887,117*cos(t),1325+117*sin(t)),9)
        for h in (582,1075,1151):
            m.box('Bluestone',(0,s*715,h),(3621,64,32))
    for j in range(10):
        x=-1692+j*376
        shoe(m,'Bluestone',(x,-942,55),(85,94,149),10)
        m.tube('Reef',(x,-942,117),(x,-942,496),32,24,10)
        for h in (135,182,403,437):
            m.tube('Ochre',(x,-942,h),(x,-942,h+23),37,37,10)
        if j==9:break
        for i in range(13):
            def arch(t):
                a=t*pi/13
                return (x+188-186*cos(a),-942,369+161*sin(a))
            beam(m,'Reef' if i!=6 else 'Ochre',arch(i),arch(i+1),67,46)
        if j%2==0:art.lantern(m,x+188,-925,382)
    for d in (-1,1):
        m.box('Verdigris',(0,d*784,1121),(3792,172,26))
        for j in range(15):m.box('SaltOak',((j-7)*246,d*763,1051),(34,127,81))
    m.box('Pitch',(0,-943,559),(3520,87,46))
    for j in range(32):
        x=(j-15.5)*112
        beam(m,'Verdigris',(x,-693,659),(x,-1044,546),113,26)
        beam(m,'copper',(x-56,-693,674),(x-56,-1044,561),8)
    for x in [-923,909]:
        part=Mesh(642);cupola(part,1710,159,False);merge(m,part,(x,0,0),0)
    save('Portico',m,org,plan['angle'])
def market(i):
    m=Mesh(958+i);q=m.rng
    for s in [-1,1]:
        for d in [-1,1]:
            x,y=s*293,d*148
            art.post(m,x,y,359,-111,13)
            beam(m,'SaltOak',(x,y,224),(s*178,y,333),19)
            m.tube('iron',(x,y,332),(x,y,373),17,17,8)
        m.box('Pitch',(0,s*148,341),(719,32,28))
        m.box('SaltOak',(0,s*118,79),(563,67,13))
        for x in [-250,0,250]:m.box('Pitch',(x,s*118,21),(26,48,112))
        for j in range(8):
            x=-228+j*65
            m.box('oak',(x,s*118,93),(62,61,17))
            for d in [-1,1]:m.box('fir',(x+29*d,s*118,109),(5,63,22))
            for a in range(7):
                t=q.uniform(-19,19);u=q.uniform(-19,19)
                m.tube(['Clay','Ochre','Verdigris','Wine'][i],(x+t,s*118+u,101),(x+t,s*118+u,122+q.random()*19),10,6,7,'Shell')
    for j in range(13):
        x=(j-6)*55
        k=['Wine','FadedBlue','Verdigris','Ochre'][i] if j%4 else 'Shell'
        for d in [-1,1]:
            beam(m,k,(x,0,462),(x,d*221,304),55,11)
            m.box(k,(x,d*221,281),(55,12,52))
            m.tube('gold',(x,d*221,248),(x,d*221,262),4,7)
    m.box('Pitch',(0,0,461),(776,24,22))
    for d in [-1,1]:
        art.lantern(m,281*d,151,179)
        for j in range(2):butt(m,d*382,-99+j*109,0,34)
    return m
def lanes():
    for i in range(4):publish('RowStall%d'%i,market(i))
    beds=[]
    for j,a in enumerate((27,44,78,106,124,143)):
        for t,offset in enumerate((-22,15,28)):
            if (j,t)in [(2,0),(3,2),(4,1)]:continue
            r=297+(j*9+t*2)%6
            x,y=polar(r,a);dx,dy=polar(offset,a-90)
            x+=dx;y+=dy
            key='W06_Bazaar_%d_%d'%(j,t)
            records[key]=['W06_RowStall%d'%((j+t)%4),[*xy('harbour',x,y),height('harbour',x,y)],90-a+((j*7+t*16)%23-11),True]
        for offset in (-11,7):
            x,y=polar(298,a);dx,dy=polar(offset,a-90)
            x+=dx;y+=dy
            beds.append(([*xy('harbour',x,y),height('harbour',x,y)],90-a))
    return beds
def gardens(beds):
    import struct
    from build_w06_relief import plants
    m=Mesh(702);q=m.rng
    shoe(m,'Bluestone',(0,0,8),(519,193,118),44,6)
    shoe(m,'Reef',(0,0,55),(541,219,43),48,6)
    shoe(m,'Pitch',(0,0,76),(501,174,11),37,5)
    for x in (-198,198):ring(m,'copper',(x,0,84),48,6)
    publish('QuayBed',m)
    row=read('../WestSurface/platform_heights')['Station_harbour']['heights']
    t=math.radians(plan['angle'])
    for x,y in [(2220,-5980),(1090,-6090),(-330,-6050),(-7845,-5910),(-6610,-6010),(-5360,-5940)]:
        beds.append(([a+b for a,b in zip(plan['station'],[x*cos(t)-y*sin(t),x*sin(t)+y*cos(t),court(row,x,y)-3])],plan['angle']))
    pts=[]
    for i,(p,y)in enumerate(beds):
        records['W06_Planter%02d'%i]=['W06_QuayBed',p,y,True]
        t=math.radians(y)
        for j in range(21):
            x=(j%7-3)*64+q.uniform(-12,12);v=(j//7-1)*49+q.uniform(-9,9)
            pts.append([p[0]+x*cos(t)-v*sin(t),p[1]+x*sin(t)+v*cos(t),p[2]+76,q.uniform(0,360)])
    (src/'ShoreHeather.scroll').write_bytes(b''.join(struct.pack('<ffff',*p)for p in pts))
    limits=dict(count=len(pts),lo=[min(c)for c in list(zip(*pts))[:3]],hi=[max(c)for c in list(zip(*pts))[:3]])
    (src/'stationbeds.json').write_text(json.dumps(dict(ShoreHeather=limits)))
    plants('PCG_W06_StationBeds','stationbeds')
if __name__=='__main__':
    init();ships();terminus();gardens(lanes())
    (src/'harbourlife.json').write_text(json.dumps(records))
    print('VIOLET_PORT_READY',len(records))


