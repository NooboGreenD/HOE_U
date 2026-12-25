"""Narrow harbour tenements, local workshops, canted windows, Dutch gables and tower roofs."""
from pathlib import Path
import sys,time,struct
sys.path.insert(0,str(Path(__file__).parent))
from build_tide import *
from place_violet_detail import banks
from build_mole import shots
def tenement(i,rooms=None):
    m=Mesh(441+i);q=m.rng
    w=[344,322,369,338,365,333,349,354][i];d=[391,424,385,413,401,419,383,409][i]
    levels=[3,2,3,4,2,3,4,3][i];h=332*levels
    wall=['Sailcloth','HarbourBrick','Woad','Putty','Ochre','Shell','HarbourBrick','Putty'][i]
    roof=['Shale','Verdigris','Clay','Pitch','Oxblood','Shale','Verdigris','Clay'][i]
    trim=['Pitch','FadedBlue','SaltOak','Wine','Verdigris','Oxblood','Pitch','Woad'][i]
    shoe(m,'Reef',(0,0,-103),(w*2+30,d*2+30,209),39,4)
    for j in range(13):m.box('SaltOak',((j-6)*w/6.5,0,3),(2*w/13-1,2*d,10))
    for j in range(6):
        z=j*54+30
        for s in (-1,1):
            m.box('Marl',(s*(w-22),0,z),(44,2*d,53))
            m.box('Reef',(s*(w+102)/2,d-23,z),(w-102,45,53))
        m.box('Marl',(0,25-d,z),(2*w,47,53))
    for s in (-1,1):
        art.post(m,99*s,d,329,0,11)
        m.box('Pitch',(s*(w-31),0,326),(67,2*d,34))
        for j in range(5):m.box('Reef',(s*w,d,39+65*j),(63,79 if j%2 else 55,61))
        art.lantern(m,s*152,d+39,151)
        if rooms and s<0:continue
        m.box('SaltOak',(s*(w-68),0,100),(106,540,15))
        for v in [-220,0,220]:
            m.box('Pitch',(s*(w-68),v,52),(73,19,91))
            if (i+v//220)%3==0:butt(m,s*(w-65),v,108,33)
            else:
                for t in range(4):m.tube('copper' if i%2 else 'Verdigris',(s*(w-66),v+t*32,108),(s*(w-66),v+t*32,139+t*7),14,9,10,'Pitch')
    m.box('Pitch',(0,d,296),(229,64,58))
    if rooms:rooms.fit(m,i,w,d,levels,wall,trim)
    elif i%2:crate(m,-121,-d+151,9,'oak')
    else:butt(m,117,-d+123,9,49)
    def window(x,y,z,axis,side,size=100):
        def slab(k,t,b,c,l,r,v):
            if axis:m.box(k,(x+c*side,y+t,z+b),(r,l,v))
            else:m.box(k,(x+t,y+c*side,z+b),(l,r,v))
        if not rooms:slab('Pitch',0,0,9,size+23,22,166)
        if not rooms:slab('light' if q.random()<.54 else 'teal',0,0,23,size,12,146)
        for t in [-.25,.25]:slab(trim,t*size,0,32,5,11,149)
        for b in (-24,31):slab('Pitch',0,b,33,size,8,7)
        slab('Marl',0,-83,27,size+34,62,14)
        slab(trim,0,86,24,size+34,58,14)
    for j in range(1,levels):
        z=332*j;W=w+12*j;D=d+13*j
        if rooms:rooms.shell(m,i,j,W,D,wall,trim)
        else:m.box(wall,(0,0,z+166),(2*W,2*D,332))
        if not rooms:m.box('Pitch',(0,0,z+15),(2*W+59,2*D+59,32))
        for s in (-1,1):
            for x in ([-W,W] if rooms and s==1 and j==1 and i in (0,3,5) else [-W,0,W]):m.box(trim,(x,s*D,z+164),(19,29,318))
            for y in [-D,0,D]:m.box(trim,(s*W,y,z+164),(28,22,316))
            for t in (-1,1):
                window(t*W*.55,D*s,z+168,False,s,124 if i%2 else 102)
                window(s*W,D*t*.48,z+166,True,s,106)
                if i%3!=1:
                    beam(m,trim,(s*(W+10),t*(D-22),z+37),(s*(W+10),t*D*.68,z+243),16)
                    beam(m,trim,(t*(W-18),s*(D+8),z+44),(t*W*.67,s*(D+8),z+199),15)
        if i in (0,3,5) and j==1:
            m.box('SaltOak',(0,D+86,z+17),(566,179,26))
            for k in range(-7,8):art.post(m,k*38,D+166,z+117,z+28,5)
            m.box('copper',(0,D+166,z+117),(574,13,13))
            for s in (-1,1):beam(m,'Pitch',(s*221,D,221),(s*221,D+145,z+13),25)
    W+=28;D+=24
    rise=[350,265,388,323,295,390,332,414][i]
    m.box(trim,(0,0,h-2),(2*W,2*D,27))
    if i in (1,6):
        # Four-sided bell roof above a glazed vent.
        for j in range(10):
            def corner(t,k):
                f=.24+.76*(1-t)**1.37
                return (((1,-1,-1,1)[k])*W*f,((1,1,-1,-1)[k])*D*f,h+t*rise)
            for k in range(4):
                t=j/10;b=t+.1
                m.face(roof,[corner(t,k),corner(t,k-1),corner(b,k-1),corner(b,k)],(0,0,h-60))
                beam(m,'copper',corner(t,k),corner(b,k),12)
        shoe(m,'Pitch',(0,0,h+rise),(221,221,43),36)
        m.tube('teal',(0,0,h+rise),(0,0,h+rise+134),69,69,12)
        for j in range(8):art.post(m,70*cos(j*pi/4),70*sin(j*pi/4),h+rise+148,h+rise,8)
        m.tube('Verdigris',(0,0,h+rise+141),(0,0,h+rise+268),124,9,12)
        ring(m,'gold',(0,0,h+rise+144),118,7)
    else:
        for s in (-1,1):
            m.face(wall,[(-W,s*D,h),(W,s*D,h),(0,s*D,h+rise)],(0,0,h))
            ring(m,'copper',(0,s*(D+7),h+132),60,9,19,'y')
            m.tube('Pitch',(0,D*s,h+132),(0,s*(D+9),h+132),56,56,18,'teal')
            for t in (-1,1):
                beam(m,trim,(0,D*s,h+rise),(t*W,s*D,h),19,17)
                if i in (2,4,7):
                    for j in range(6):
                        z=h+rise*(1-(j+1)/6)
                        m.box('Reef',(t*(j+.5)*W/6,s*D,z+47),(W/6+1,59,136))
                        m.box('Marl',(t*(j+.5)*W/6,s*D,z+111),(W/6+5,73,11))
            for j in range(13):
                def tile(t):return (s*(W+39)*t,0,h+rise*(1-t)+12)
                beam(m,roof,tile(j/13),tile((j+1)/13),2*D+46,27)
                m.box('Pitch' if j==12 else roof,tile((j+1)/13),(14,2*D+48,25))
        m.tube('copper',(0,-D-49,h+rise+25),(0,D+49,h+rise+25),18,18,14)
    for s in [-1,1]:
        curved_pipe(m,'copper',[(s*(W+2),D-67,29),(s*(W+2),D-67,h-38),(s*(W+2),D-153,h+6)],9)
        for z in range(54,h-30,176):ring(m,'iron',(s*(W+2),D-67,z),12,5)
    x=-W*.56
    m.box('HarbourBrick',(x,-D*.53,h+rise*.47),(112,131,rise+167))
    for j in range(2):m.tube('Pitch',(x,-D*.53+j*59-33,h+rise),(x,-D*.53+j*59-33,h+rise+157),25,21,11,'copper')
    for j in range(11):beam(m,trim if j%3 else 'Sailcloth',((j-5)*43,d,307),((j-5)*43,d+130,246),42,11)
    beam(m,'iron',(w-91,d,278),(w-91,d+212,278),13)
    ring(m,'gold',(w-91,d+151,197),62,7,18,'x')
    for j in range(8):
        t=pi*j/4
        beam(m,'Verdigris',(w-91,d+151,197),(w-91,d+151+61*cos(t),197+61*sin(t)),7)
    publish(('LivedHouse%d' if rooms else 'CanalHouse%d')%i,m)

def build(cmd):
    if cmd=='beds':
        yield from beds();return
    init()
    for k in ('Marl','Shale','Sailcloth'):art.pal[k]=u.load_asset(dest+'/M_W06_'+k)
    for k,data in {
      'Putty':((.149,.116,.087),(.416,.334,.213),False,.88,0),
      'HarbourBrick':((.053,.026,.018),(.235,.083,.045),False,.81,0),
      'Woad':((.025,.056,.074),(.108,.211,.261),True,.75,0)}.items():art.pal[k]=coat(k,*data)
    for i in range(8):
        tenement(i)
        yield
    rows={};m=Mesh(627);pts=[]
    buildings=read('lofts')
    for j,(x,y,z,angle,a,b) in enumerate(buildings):
        i=(j*5+j//8*2)%8
        rows['W06_Infill%02d'%j]=['W06_CanalHouse%d'%i,[*xy('harbour',x,y),z],angle,True]
        d=hypot(a-x,b-y)
        pavement(m,[(x+(a-x)*3.79/d,y+(b-y)*3.79/d),(a,b)],2.97)
    publish('ShopAprons',m);rows['W06_ShopAprons']=['W06_ShopAprons',[-496877,995104,0],0,False]
    before=dirty();cur=current(set(rows))
    yield from apply_meshes(cur,before,rows,'infill')
    print('MOLE_HOUSES',len(rows)-1,dirty()-before)
    items=[]
    for j in (0,3,15):
        x,y,z,angle,a,b=buildings[j];t=math.radians(angle+76)
        items.append(('infill%d'%j,[*xy('harbour',x+20*cos(t),y+20*sin(t)),z+707],[-6,angle+256]))
    items.extend([('ferry_town',[-496820,986120,-1300],[-15,-68]),('ferry_wharf',[-508400,999560,-1040],[-29,148])])
    yield from shots(items)

def beds(graph_name='PCG_W06_RoomBeds'):
    import importlib,build_w06_relief
    init()
    rows={};pts=[];q=Random(235)
    for k in range(2):
        m=Mesh(683+k)
        shoe(m,'SaltOak',(0,0,0),(172,59,48),10,3)
        shoe(m,'Pitch',(0,0,24),(158,45,5),10,3)
        for t in [-1,1]:
            m.box('iron',(t*55,0,-12),(13,69,34))
            beam(m,'Verdigris',(t*55,-38,-92),(t*55,20,-21),12)
        for j in range(8):m.box(['FadedBlue','Wine'][k],(-70+20*j,31,0),(18,5,39))
        publish('BloomBox%d'%k,m)
    for j,(x,y,z,angle,a,b) in enumerate(read('lofts')):
        i=(j*5+j//8*2)%8
        if i in (0,3,5) or j%5==1:continue
        w=[344,322,369,338,365,333,349,354][i]+12
        d=[391,424,385,413,401,419,383,409][i]+13
        t=math.radians(angle)
        for s in [-1,1]:
            u0=w*.55*s;v=d+44
            X,Y=xy('harbour',x,y)
            X+=u0*cos(t)-v*sin(t);Y+=u0*sin(t)+v*cos(t)
            rows['W06_WindowBox%d_%d'%(j,s)]=['W06_BloomBox%d'%(j%2),[X,Y,z+387],angle,False]
            for k in range(6):
                f=(k-2.5)*24+q.uniform(-5,5)
                pts.append([X+cos(t)*f,Y+sin(t)*f,z+413,q.uniform(0,360)])
    (src/'WindowHeather.scroll').write_bytes(b''.join(struct.pack('<ffff',*p)for p in pts))
    limits=dict(count=len(pts),lo=[min(c)for c in list(zip(*pts))[:3]],hi=[max(c)for c in list(zip(*pts))[:3]])
    (src/'windowbed.json').write_text(json.dumps(dict(WindowHeather=limits)))
    importlib.reload(build_w06_relief).plants(graph_name,'windowbed')
    key='W06_PCG_WindowBeds';before=dirty()
    cur=current(set(rows)|{key})
    yield from apply_meshes(cur,before,rows,'windowboxes')
    yield from banks(cur,before,key,'windowbed',graph_name,2,'window_saved')
    print('MOLE_FLOWERS',len(rows),len(pts),dirty()-before)

