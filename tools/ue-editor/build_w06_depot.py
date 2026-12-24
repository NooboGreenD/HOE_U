"""Station parcel yard and open waiting arcade. Local centimetres on the original forecourt survey."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from build_w06_approach import *
heights=json.loads((src.parent/'WestSurface/platform_heights.json').read_text())['Station_harbour']['heights']
def ground(x,y):return court(heights,x,y)-3
def post(m,x,y,h):
    z=ground(x,y)
    shoe(m,'Bluestone',(x,y,z+26),(76,76,108),8,3)
    m.tube('SaltOak',(x,y,z+76),(x,y,h),24,19,10,'Pitch')
    for t in (z+84,z+115,h-88,h-36):m.tube('iron',(x,y,t),(x,y,t+14),28,28,10)
def shelter(m,x,y,n,w,h,k):
    half=238*n
    for j in range(n+1):
        a=x-half+476*j
        for d in (-1,1):
            post(m,a,y+d*w,h)
            beam(m,'SaltOak',(a,y+d*w,h-141),(a,y+d*(w-144),h),23)
            if j:beam(m,'Pitch',(a,y+d*w,h-126),(a-125,y+d*w,h),19)
            if j<n:beam(m,'Pitch',(a,y+d*w,h-126),(a+125,y+d*w,h),19)
        m.box('SaltOak',(a,y,h),(26,w*2+78,33))
        beam(m,'iron',(a,y,h),(a,y,h+w*.47),21)
        if j%2:art.lantern(m,a,y,h-99)
    for d in (-1,1):
        m.box('Pitch',(x,y+d*w,h),(half*2+112,37,42))
        for j in range(9):
            def pos(t):return x,y+d*(w+79)*t,h+22+w*.52-(w+79)*(.73*t-.21*t*t)
            beam(m,k if j%4 else 'Bluestone',pos(j/9),pos((j+1.12)/9),half*2+167,24)
        for i in range(n*4+1):
            a=x-half+119*i
            for j in range(4):
                def rib(t):
                    _,b,z=pos(t);return a,b,z+15
                beam(m,'Verdigris',rib(j/4),rib((j+1)/4),7,8)
        m.tube('copper',(x-half-79,y+d*(w+76),h-26),(x+half+79,y+d*(w+76),h-26),13,13,9)
        for a in [x-half,x+half]:
            curved_pipe(m,'copper',[(a,y+d*(w+76),h-26),(a,y+d*(w+32),h-76),(a,y+d*(w+32),ground(a,y)+22)],9)
    m.tube('Verdigris',(x-half-123,y,h+w*.52+27),(x+half+123,y,h+w*.52+27),23,23,12,'gold')
    for d in (-1,1):
        a=x+d*(half+76)
        for e in (-1,1):beam(m,'SaltOak',(a,y,h+w*.52+7),(a,y+e*(w+70),h-12),28,31)
        m.tube('gold',(a,y,h+w*.52),(a,y,h+w*.52+129),14,4,9)
        ring(m,'gold',(a,y,h+w*.2),w*.14,7,18,'x')
def cart(m,x,y,yaw):
    a=Mesh(771);z=ground(x,y)
    for j in range(8):a.box('oak',((j-3.5)*34,0,85),(33,146,11))
    for d in (-1,1):
        a.box('Pitch',(65,d*53,71),(437,17,18))
        for t in [104,137,170]:a.box('SaltOak',(0,74*d,t),(278,9,24))
        for u0 in [-103,103]:a.box('iron',(u0,d*81,133),(11,6,104))
    for u0 in [-89,94]:
        a.tube('iron',(u0,-98,48),(u0,98,48),8,8,10)
        for d in (-1,1):
            ring(a,'Pitch',(u0,d*92,48),44,6,18,'y')
            for j in range(6):
                t=j*pi/6
                beam(a,'oak',(u0-43*cos(t),d*92,48-43*sin(t)),(u0+43*cos(t),d*92,48+43*sin(t)),5)
    for j in (-1,1):butt(a,52*j,0,91,36)
    merge(m,a,(x,y,z),yaw)
def build():
    init()
    m=Mesh(633)
    shelter(m,-8930,-3430,3,471,599,'Oxblood')
    for i in range(7):
        x=-9510+i*172
        y=-3690+m.rng.randrange(-42,52)
        crate(m,x,y,ground(x,y),'fir')
        if i in (0,1,4,6):crate(m,x,y,ground(x,y)+101,'oak')
        for d in range(1+i%3):butt(m,x,-3100-d*97,ground(x,-3100-d*97),38)
    # Steam winch and triangular lifting jib on the loading side.
    x,y=-8700,-2310;z=ground(x,y)
    for t,r,h,k in [(0,144,72,'Reef'),(72,113,37,'iron'),(109,83,29,'Verdigris'),(138,48,562,'Pitch')]:
        m.tube(k,(x,y,z+t),(x,y,z+t+h),r,r,16,'iron')
    for t in (203,564,687):ring(m,'copper',(x,y,z+t),54,11,16)
    beam(m,'SaltOak',(x-117,y,z+573),(x+504,y,z+573),48,54)
    beam(m,'SaltOak',(x,y,z+185),(x+337,y,z+564),35,38)
    for d in (-1,1):
        beam(m,'iron',(x,y+d*35,z+689),(x+486,y+d*19,z+600),6)
        ring(m,'gold',(x+476,y+d*13,z+566),31,7,18,'y')
    m.tube('iron',(x+488,y,z+539),(x+488,y,z+314),5,5)
    ring(m,'copper',(x+488,y,z+285),26,6,14,'y')
    cart(m,-8730,-4770,-13);cart(m,-9100,-1260,29)
    lamp(m,-8260,-4330,ground(-8260,-4330),1,'rust')
    save('FreightHouse',m,plan['station'],plan['angle'])
    m=Mesh(317)
    shelter(m,1150,-4630,6,322,478,'Verdigris')
    for i in range(6):
        x=-40+i*476;y=-4700;z=ground(x,y)
        for d in [-1,1]:
            m.box('Pitch',(x+114*d,y,z+24),(19,69,55))
            m.box('iron',(x+114*d,y-32,z+56),(12,14,106))
        for j in range(4):m.box('SaltOak',(x,y+(j-1.5)*16,z+51),(289,15,12))
        for j in range(3):m.box('oak',(x,y-33,z+73+17*j),(289,12,15))
        if i in (0,3,5):butt(m,x+182,y,z,31)
    for x,y in [(1750,-3010),(2420,-3200)]:
        awning(m,x,y,ground(x,y),'rust' if x<2000 else 'spruce')
    for x in [80,2600]:lamp(m,x,-5320,ground(x,-5320),1,'spruce')
    cart(m,159,-3650,157)
    save('PassengersArcade',m,plan['station'],plan['angle'])
    # Wide clear span above the coach road, station colours and brass clock.
    m=Mesh(218);x=-3850;y=-6310
    for d in (-1,1):
        a=x+d*584
        post(m,a,y,708)
        beam(m,'SaltOak',(a,y,483),(x+d*355,y,700),42,47)
        m.box('Wine',(a+d*113,y,467),(152,13,313))
        ring(m,'gold',(a+d*113,y-13,481),47,7,16,'y')
        art.lantern(m,a-d*61,y,326)
        beam(m,'iron',(a,y,621),(a+d*219,y,621),16)
        m.tube('gold',(a,y,712),(a,y,883),13,6)
        pennant(m,a,y,880,'Wine',162)
    m.box('SaltOak',(x,y,713),(1440,64,68))
    m.box('Verdigris',(x,y,764),(1484,95,34))
    m.tube('Pitch',(x,y-85,756),(x,y+85,756),138,138,32,'Pitch')
    for d in [-1,1]:
        t=y+d*89
        ring(m,'gold',(x,t,756),131,13,32,'y')
        for j in range(12):
            b=j*pi/6
            beam(m,'Shell',(x+98*cos(b),t,756+98*sin(b)),(x+116*cos(b),t,756+116*sin(b)),8)
        beam(m,'gold',(x,t+d*10,756),(x-46*d,t+d*10,799),11)
        beam(m,'gold',(x,t+d*10,756),(x+77*d,t+d*10,811),9)
    save('ClockArch',m,plan['station'],plan['angle'])
    (src/'depot.json').write_text(json.dumps(records))
    print('VIOLET_DEPOT_READY')
if __name__=='__main__':build()
