"""Special-purpose rooms. The L0 shaft service walk and its stair are common."""
from et_city import *
from build_et20 import well
from build_w05_yards import butt
def sit(m,c,x,y,z,k='cloth',w=218):
    solid(m,c,'dark',(x,y,z+22),(w,63,44))
    m.box(k,(x,y,z+49),(w,66,10))
    m.box('wood',(x,y+(29 if y>0 else -29),z+82),(w,9,83))
    for j in S:cyl(m,'gold',x+j*(w/2-9),y,z+51,25,5)
def room(m,c,x,d,z,rich):
    w=978 if rich else 641
    a=x-w/2
    b=x+w/2
    y0=329
    wall=814 if rich else 846
    for p in (a,b):
        solid(m,c,'wood',(p,d*582,z+249),(13,511,498))
        m.box('copper',(p,d*328,z+223),(27,27,453))
    solid(m,c,'dark',(x-89,d*y0,z+224),(w-178,16,448))
    solid(m,c,'wood',(x,d*y0,z+397),(w,22,171))
    m.box('gold',(x,d*y0,z+339),(w,25,11))
    for t in (a+82,b-225):lampion(m,t,d*299,z+217)
    # A small recessed window in economy. French doors lead to a private glazed balcony in luxury.
    if rich:
        for xx in (a+173,b-173):solid(m,c,'teal',(xx,d*wall,z+240),(343,30,480))
        solid(m,c,'teal',(x,d*wall,z+381),(w,30,141))
        for xx in (x-140,x+140):cyl(m,'gold',xx,d*wall,z,320,12)
        solid(m,c,'dark',(x,d*940,z-13),(w-26,357,26))
        solid(m,c,'glass',(x,d*1105,z+214),(w-25,10,428))
        m.box('copper',(x,d*937,z+429),(w,358,17))
        for h in (24,107,354,416):stroke(m,'gold',(a,d*1114,z+h),(b,d*1114,z+h),7)
        for t in range(7):
            xx=a+t*w/6
            cyl(m,'iron',xx,d*1103,z,428,7)
        for xx in (a+12,b-12):
            solid(m,c,'glass',(xx,d*961,z+214),(8,289,428))
            stroke(m,'copper',(xx,d*1101,z-19),(xx,d*878,z-128),19)
    else:
        for xx in (a+108,b-108):solid(m,c,'spruce',(xx,d*wall,z+240),(219,20,480))
        for h,l in [(56,112),(351,257)]:solid(m,c,'spruce',(x,d*wall,z+h),(w,24,l))
        solid(m,c,'glass',(x,d*wall,z+167),(212,5,116))
        m.box('gold',(x,d*(wall+12),z+162),(12,4,126))
    xx=a+112
    solid(m,c,'dark',(xx,d*592,z+30),(159,339,60))
    m.box('cream',(xx,d*594,z+70),(151,336,22))
    m.box('cloth' if rich else 'paint',(xx,d*542,z+88),(152,226,16))
    m.box('cream',(xx,d*703,z+97),(124,64,26))
    tx=x+(209 if rich else 37)
    table(m,c,tx,d*(620 if rich else 718),125,84,z)
    sit(m,c,tx,d*(472 if rich else 557),z,'cloth' if rich else 'teal',119)
    if rich:
        m.box('cloth',(x,d*580,z+1),(293,377,2))
        m.box('gold',(x,d*341,z+218),(166,12,124))
        m.box('paint',(x,d*351,z+218),(151,9,106))
        for t in (-1,1):cyl(m,'gold',x+t*90,d*368,z+70,257,4)
def roof(m,c,r,h,strip):
    k=paint(r)
    for d in S:
        solid(m,c,k,(d*2265,0,(790+h)/2),(29,1745,h-790))
        for z in (835,h-34):m.box('gold',(d*2281,0,z),(15,1756,19))
    for i in range(-10,10):
        y=i*89
        def z(p):return h+166*(1-(p/890)**2)
        pts=[(-2278,y,z(y)),(-2278,y+89,z(y+89)),(2278,y+89,z(y+89)),(2278,y,z(y))]
        mat='glass' if abs(i+.5)<strip else k
        m.face(mat,pts,(0,0,500))
        if mat!='glass':m.face('dark',[(x,y,h-4) for x,y,h in pts],(0,0,3000))
    for x in range(-2230,2231,446):
        pipe(m,'copper',[(x,j*89,h+166*(1-j*j/100)) for j in range(-10,11)],11)
    for d in S:
        for y in (890,max(strip*89,12)):
            stroke(m,'gold',(-2277,d*y,h+166*(1-(y/890)**2)),(2277,d*y,h+166*(1-(y/890)**2)),13)
def sleeper(m,c,r):
    rich=r=='Sleeper'
    well(m,c,129,1009,-516,248,1290)
    stair(m,c,129,1009,-516,248,790,1290,29)
    roof(m,c,r,1821 if rich else 1776,3 if rich else 0)
    for z in (790,1290):
        for d in S:
            xs=([-1620,-618,534,1536] if d==1 else [-1620,-618,1733]) if rich else ([-1910,-1254,-598,58,714,1370,2026] if d==1 else [-1910,-1254,-598,1723])
            if not rich and d==1:xs=xs[:-1]
            occupied=[]
            for x in xs:
                w=978 if rich else 641
                if d>0 and z==790 and -1760<x<333:continue
                room(m,c,x,d,z,rich)
                occupied.append((x-w/2,x+w/2))
            last=-2265
            for a,b in occupied+[(2265,2265)]:
                if a>last:solid(m,c,paint(r),((a+last)*.5,d*848,z+251),(a-last+4,33,503))
                last=b
            m.box('gold',(0,d*867,z+8),(4523,35,23))
        for x in (-1904,-918,0,1032,1912):
            lampion(m,x,0,z+348)
            cyl(m,'iron',x,0,z+409,131 if z==790 else 261,5)
    # Solid trim makes the landings legible, with over 2 m before the first cabin.
    for z in (790,1290):
        for d in S:
            for x in (-2210,2187):
                m.box('gold',(x,d*197,z+223),(18,14,446))
                lampion(m,x,d*182,z+188)
            m.box('copper',(0,d*161,z+1),(4460,7,2))
    for x in (-1791,1774):turret(m,x,0,1911,166,269,rich)
def reading(m,c,rolling=False):
    for d in S:
        for j in range(10):
            x=-1980+j*440
            solid(m,c,'dark',(x,d*726,1290),(433,203,1000))
            for z in range(796,1740,102):
                m.box('wood',(x,d*644,z),(441,169,14))
                m.box('gold',(x,d*554,z+2),(429,9,7))
                for i in range(14):
                    k=('teal','rust','cloth','spruce','cream','redwood')[(i+2*j+z)%6]
                    ht=51+(47*i+17*j+11*z)%36
                    m.box(k,(x-193+29*i,d*605,z+8+ht/2),(26,74,ht),0,(i%3-1)*3)
            for sign in S:m.box('copper',(x+217*sign,d*589,1290),(12,90,1000))
        stroke(m,'gold',(-2210,d*543,1596),(2210,d*543,1596),11)
        if rolling:
            for x in (-2110,-1320,-439,439,1320,2110):
                stroke(m,'copper',(x,d*543,1596),(x,d*670,1644),11)
            for x in (-2146,2146):
                m.tube('iron',(x-16,543*d,1596),(x+16,543*d,1596),31,31,16)
            continue
        for x in ([-1789,964] if d>0 else [-1335,1476]):
            for side in S:
                stroke(m,'wood',(x+side*57,d*323,793),(x+side*57,d*543,1600),8)
                for z,y in ((808,327),(1596,544)):
                    m.tube('gold',(x+side*57,y*d-10,z),(x+side*57,y*d+10,z),22,22,12)
            for j in range(19):m.box('grey',(x,d*(334+10.92*j),837+41*j),(122,23,10))
    # Reading room end wall, book return and an orrery in a brass sunburst.
    for x in (-2229,2229):
        for j in range(13):
            y=(j-6)*121
            m.box('wood',(x,y,1287),(12,113,989))
            m.box('gold',(x*.994,y+55,1297),(14,6,999))
        for h in (845,1090,1682,1742):m.box('copper',(x*.99,0,h),(17,1617,21))
        for radius in (117,164,203):ring(m,'gold',(x*.987,0,1395),radius,7,40,'x')
        m.tube('light',(x*.975,0,1395),(x*.981,0,1395),54,55,24)
        for j in range(24):
            a=pi*j/12
            stroke(m,'gold',(x*.98,66*cos(a),1395+66*sin(a)),(x*.98,(146 if j%2 else 243)*cos(a),1395+(146 if j%2 else 243)*sin(a)),4)
        for d in S:lampion(m,x*.965,405*d,1239)
    for x in (-1790,-716,384,1495):
        y=-158 if x<0 else 9
        table(m,c,x,y,262,153)
        for d in S:
            if x>0 or d<0:sit(m,c,x,y+d*148,790,'teal',171)
        m.box('cream',(x+71,y,886),(58,81,5),18)
        m.box('cloth',(x+66,y,893),(57,76,6),24)
def market(m,c,r):
    fit(m,c,r)
    # Continuous stalls behind the awnings and end-wall shutters. Leave the stair,
    # counter and the centre aisle clear for people carrying goods.
    for d in S:
        for i in range(11):
            x=-1980+396*i
            for z in (823,961,1124,1287):
                m.box('dark',(x,d*742,z),(382,116,14))
                m.box('gold',(x,d*682,z),(377,9,10))
            for j in (-1,1):m.box('wood',(x+188*j,d*736,1044),(19,124,499))
            for j in range(5):
                xx=x-139+j*69
                for level,z in enumerate((833,971,1134)):
                    h=54+((j*23+level*37+i*47)%87)
                    k=('teal','rust','wood','cream','spruce','cloth')[(i+2*j+level)%6]
                    if (level+i)%3:
                        m.box(k,(xx,734*d,z+h/2),(60,74,h))
                        m.box('canvas',(xx,695*d,z+h*.63),(33,4,19))
                    else:
                        cyl(m,k,xx,732*d,z,h*.78,25,21,9)
                        cyl(m,'gold',xx,732*d,z+h*.78,12,12,11,9)
        x=2221*d
        for j in range(17):
            y=(j-8)*96
            m.box('wood',(x,y,1011),(21,88,436))
            m.box('copper',(x-16*d,y+42,1011),(8,7,436))
        for j in range(6):m.box('dark',(x-24*d,0,843+j*74),(22,1601,14))
        for j in (-1,1):
            stroke(m,'gold',(x-44*d,0,811),(x-44*d,768*j,1212),14)
            lampion(m,x-58*d,489*j,1278)
        m.box('dark',(x-37*d,0,1345),(32,788,116))
        emblem=Mesh()
        kit.sign(emblem,names[r],(0,0,0),79,1,'cream')
        merge(m,emblem,(x-61*d,0,1345),90*d)
    for j in range(7):
        x=-2070+j*690
        pts=[(x,782*cos(k*pi/22),1208+463*sin(k*pi/22)) for k in range(23)]
        pipe(m,'iron',pts,30,8)
        pipe(m,'gold',[(a,b,z-25) for a,b,z in pts],8)
        for d in S:
            cyl(m,'copper',x,d*781,790,425,35,n=12)
            for h in (809,1188):cyl(m,'gold',x,d*781,h,38,53)
            if j%2==0:
                stroke(m,'gold',(x,d*382,1421),(x,d*382,1617),7)
                lampion(m,x,d*382,1363)
    if r=='Market':
        table(m,c,1277,359,422,132)
        for j in range(5):butt(m,-1712+214*j,-301,790,52)
    else:
        for x in (1556,1969,-2061):table(m,c,x,222,289,96)
def rooms(r,rolling=False):
    m,c=Mesh(841),Mesh(905)
    technical(m,c,r)
    if r in ('Sleeper','Habitat'):sleeper(m,c,r)
    else:
        h=1835 if r=='Library' else 1682 if r=='Rows' else 1772
        roof(m,c,r,h,1 if r=='Library' else 3)
        for d in S:
            solid(m,c,paint(r),(0,d*859,(h+790)/2),(4521,74,h-790))
            for x in range(-2160,2161,540):
                m.box('iron',(x,d*902,(790+h)/2),(71,46,h-790))
                for z in (861,1220,h-82):m.box('gold',(x,d*914,z),(114,53,24))
                if r=='Library':cyl(m,'copper',x,d*894,818,h-810,29)
                else:
                    for side in S:m.box('copper',(x+side*114,d*897,1350),(307,32,31),0,side*46)
            for z in (891,h-43):m.box('gold',(0,d*902,z),(4485,22,26))
        if r=='Library':reading(m,c,rolling)
        else:market(m,c,r)
    return m,c
def gallery(m,c,r):
    # Upper waiting room, exterior bridge and enclosed observation pod.
    for x in (-1810,-795,0,716):
        for d in S:
            if d<0 and x>=0:continue
            if d>0 and x<0 and x>-1580:continue
            sit(m,c,x,d*713,790,'cloth',257)
    if r=='Hall':
        table(m,c,1288,352,345,96)
        for x in (1151,1421):cyl(m,'copper',x,352,874,226,9)
        m.box('gold',(1288,352,1100),(365,80,23))
    x0=1431
    y0=635
    def p(i,r,dh=0):
        a=-pi/2+i*pi/16
        return (x0+r*cos(a),y0+r*sin(a),1300+864*i/64+dh)
    cyl(m,'copper',x0,y0,1297,1067,24)
    for i in range(64):
        q=[p(i,27),p(i,186),p(i+1,186),p(i+1,27)]
        m.face('wood',[(x,y,q[2][2]) for x,y,z in q],(x0,y0,0))
        m.face('iron',[q[0],q[1],(q[1][0],q[1][1],q[2][2]),(q[0][0],q[0][1],q[2][2])])
        c.face('iron',q,(0,0,0))
        c.face('iron',list(reversed(q)))
        stroke(m,'gold',p(i,186,98),p(i+1,186,98),6)
        if i%2==0:stroke(m,'iron',p(i,186),p(i,186,98),5)
        if i%4==0:
            stroke(m,'copper',p(i,28),p(i,186),4)
    for k in S:
        solid(m,c,'iron',(1200 if k<0 else 1662,635,1934),(15,474,437))
    # Top tread is at x=1431, y=500 and faces forward. Keep exit open.
    for a,b,y,v in [(1430,1702,396,612),(1702,2284,189,830),(2284,2660,215,789)]:
        for w,mat in ((m,'dark'),(c,'iron')):slab(w,mat,a,b,y,v,2164,26)
    for y in (196,815):
        solid(m,c,'glass',(2156,y,2348),(998,15,381))
        rail(m,1698,2657,y,2164)
        for x in (1706,1956,2206,2456,2650):cyl(m,'copper',x,y,2164,385,12)
        stroke(m,'iron',(1903,y,1820),(2606,y,2141),31)
    solid(m,c,'glass',(2652,506,2344),(17,632,381))
    m.box('copper',(2152,506,2541),(1066,693,43))
    m.box('iron',(2152,506,2574),(1016,657,31))
    for x in (1812,2434):turret(m,x,510,2585,127,162)
    for d in S:
        y=505+d*152
        cyl(m,'iron',2475,y,2164,128,22)
        m.tube('gold',(2401,y,2301),(2584,y+82*d,2310),19,36,14)
    for j in range(12):
        a=j*pi/6
        cyl(m,'iron',1431+209*cos(a),635+209*sin(a),1820,387,10)
