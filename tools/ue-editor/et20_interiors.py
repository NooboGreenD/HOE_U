"""Fittings and silhouettes for the train districts. Reserved spaces at both stair landings."""
from build_et20 import Mesh,cyl,pipe,lampion,boiler,ring,turret,rail,solid,slab,stair,seat,table,stroke,pi,sin,cos,S,console,fit,technical,upper
from et20_roles import *
from build_w05_yards import butt
def exterior(m,r):
    for d in S:
        if r in works:
            rail(m,-2160,2160,d*654,1816)
            for x in (-1960,-630,644,1922):
                m.box('iron',(x,d*898,1261),(39,25,978))
                for z in (863,1261,1680):m.box('gold',(x,d*907,z),(84,24,44))
            boiler(m,-2010,2010,d*541,1869,72 if r in ('Post','Freight') else 142,'copper')
            for z in (708,768):
                stroke(m,'copper',(-2245,d*898,z),(2245,d*898,z),17)
        if r in ('Tender','Power'):
            for x in ([-1489,-505,510,1495] if r=='Tender' else [-1410,1410]):
                turret(m,x,d*320,1821,184,394 if r=='Tender' else 539,False)
            for x in (-1560,1550):
                pipe(m,'copper',[(x,d*462,1962),(x,d*765,1962),(x,d*892,1810),(x,d*892,739)],32)
        if r in ('Forge','Workshop'):
            for x in ((-1360,-700,1260) if r=='Forge' else (0,)):
                for z,h,rad,k in [(1821,207,147,'iron'),(2028,238,93,'copper'),(2266,56,112,'coal')]:
                    cyl(m,k,x,d*302,z,h,rad)
                for z in (2060,2242,2312):cyl(m,'gold',x,d*302,z,11,113)
        if r in ('Post','Library'):
            for x in (-1670,1680):
                cyl(m,'iron',x,d*367,1810,543,12,n=8)
                for i in range(4):
                    m.box('copper',(x,d*367,2181+47*i),(256-53*i,16,13))
        if r in care:
            m.box('cream',(0,d*494,1889),(3936,335,86))
            for x in range(-1750,1960,440):
                cyl(m,'teal',x,d*498,1920,86,86)
                cyl(m,'cream',x,d*498,1998,23,103)
            for x in (-1860,1840):
                for yy,zz in ((317,99),(99,317)):m.box('cream',(x,d*903,531),(yy,14,zz))
        if r in trade+civil:
            for j in range(6):
                x=-1850+740*j
                for i in range(6):
                    k='cream' if i%2 else ('cloth' if r in ('Market','Auction') else 'teal')
                    m.box(k,(x-279+i*112,d*879,1213),(111,107,13),90,-d*29)
                if j%2==0:lampion(m,x,d*906,953)
        if r in sleep:
            for x in (-1900,-910,0,910,1900):
                turret(m,x,d*399,1889,106,223,r in ('Sleeper','Dining'))
            for z in (836,1271,1651):m.box('gold',(0,d*899,z),(4523,13,16))
            for x in (-2200,-1103,1101,2200):
                for j in S:m.box('gold',(x+96*j,d*888,1567),(245,15,16),0,j*32)
    if r in ('Commons','Auction','Exchange','Library'):
        turret(m,0,0,2040,279 if r=='Auction' else 202,325)
    if r=='Tail':
        for y in (-655,655):
            m.box('cloth',(-2294,y,937),(33,201,246))
            lampion(m,-2314,y,953)
def stack(m,c,x,y,files=False):
    for i in range(4 if files else 3):
        h=796+88*i
        solid(m,c,'dark',(x,y,h),(331,93,12))
        if files:
            for j in range(17):
                k=('teal','redwood','wood','cream','spruce')[(i*3+j)%5]
                m.box(k,(x-151+19*j,y,h+38),(17,68,60+(j*13)%21))
                m.box('gold',(x-151+19*j,y-(36 if y>0 else -36),h+26),(14,3,4))
        else:
            for j in range(5):
                m.box('wood',(x-132+66*j,y,h+47),(61,86,76))
                m.box('gold',(x-132+66*j,y-(44 if y>0 else -44),h+47),(26,4,11))
    for k in S:m.box('iron',(x+k*166,y,961),(14,96,349))
def bunk(m,c,x,y,k):
    solid(m,c,'dark',(x,y,822),(326,168,64))
    m.box('cream',(x,y,870),(316,160,29))
    m.box(k,(x+51,y,885),(212,165,14))
    m.box('cream',(x-112,y,896),(64,119,20))
    for a in S:
        for b in S:cyl(m,'gold',x+a*158,y+b*81,790,135,6,n=7)
        stroke(m,'iron',(x+a*158,y-79,920),(x+a*158,y+79,920),6)
def plant(m,c,x,y,r):
    if r in ('Power','Tender'):
        solid(m,c,'coal',(x,y,831),(406,372,82))
        turret(m,x,y,873,148,365,r=='Power')
        for d in S:
            cyl(m,'copper',x+d*179,y,829,392,18)
            for z in (886,1110,1192):cyl(m,'gold',x+d*179,y,z,17,26)
    else:
        table(m,c,x,y,420,173)
        m.box('iron',(x,y,902),(350,133,44))
        for d in S:
            cyl(m,'copper',x+144*d,y,911,254,21)
            cyl(m,'gold',x+144*d,y,1102,19,30)
        m.box('rust',(x,y,1163),(387,121,49))
        cyl(m,'iron',x,y,1029,124,44)
        if r=='Forge':
            m.box('coal',(x,y,961),(189,107,91))
            m.box('light',(x,y,960),(107,110,33))
        else:
            ring(m,'gold',(x,y-77,1017),89,12,22,'y')
            for j in range(8):
                a=j*pi/4
                stroke(m,'iron',(x,y-77,1017),(x+89*cos(a),y-77,1017+89*sin(a)),7)
def district(r):
    m,c=Mesh(631),Mesh(50)
    technical(m,c,r)
    upper(m,c,r)
    exterior(m,r)
    if r in ('Hall','Market','Rows'):
        fit(m,c,r)
        if r=='Market':
            for j in range(6):
                butt(m,-1680+163*j,-278,790,48)
            table(m,c,1188,325,494,99)
        else:
            if r=='Rows':
                for i in range(4):table(m,c,-1549+i*387,-287,309,99)
    elif r in ('Auction','Exchange'):
        table(m,c,1767,0,317,488)
        for d in S:
            for j in range(4):
                if d>0 and j<2:continue
                x=-1145+640*j
                y=d*219
                solid(m,c,'wood',(x,y,821),(97,190,62))
                m.box('cloth',(x,y,861),(94,190,19))
                m.box('wood',(x-46,y,906),(12,190,101))
                if r=='Exchange':
                    table(m,c,x+184,y,144,191)
        if r=='Auction':
            for j in range(3):ring(m,'gold',(1793,0,1036+84*j),142-j*27,7,24)
            cyl(m,'gold',1793,0,878,366,11)
    elif r in care:
        for d in S:
            for x in ((-1717,1726) if r=='Clinic' else (-1828,1580,2014)):
                y=d*624
                bunk(m,c,x,y,'paint' if r=='Clinic' else 'cream')
                cyl(m,'iron',x-189,y-121*d,790,293,5)
                m.box('gold',(x-148,y-121*d,1079),(103,11,8))
                m.box('glass',(x-112,y-121*d,1022),(40,28,69))
                for z in (984,1058):m.box('cream',(x-112,y-121*d,z),(40,31,9))
                m.box('cream',(x-208,y,1020),(10,404,446))
        if r=='Clinic':
            table(m,c,-999,-526,343,190)
            cyl(m,'iron',-999,-526,1158,117,6)
            cyl(m,'light',-999,-526,1138,25,78)
            for x in (-688,-203):stack(m,c,x,-689)
        else:
            for x in (-1103,-555):bunk(m,c,x,-631,'teal')
        for x in (517,1095):stack(m,c,x,735)
    else:
        for d in S:
            # Leave a landing at the entrance to both stairs.
            xs=(-1860,571,1166,1836) if d>0 else (-1902,-1261,-623,1802)
            for j,x in enumerate(xs):
                y=619*d
                if r in ('Tender','Power','Workshop','Forge'):plant(m,c,x,y,r)
                elif r=='Freight':
                    for k in range(3):
                        xx=x+(k-1)*126
                        solid(m,c,'wood',(xx,y,866),(121,167,152))
                        for dx in S:m.box('iron',(xx+dx*41,y,868),(9,176,160))
                    for k in S:butt(m,x+81*k,y,945,59)
                elif r in ('Library','Post'):
                    stack(m,c,x,d*766,r=='Library')
                    table(m,c,x,d*513,262,103)
                    for i in range(4):m.box('cream',(x+57*i-64,d*513,885),(42,71,7),8*i)
                    if r=='Post':console(m,c,x+184,d*581)
                elif r in ('Habitat','Tail','Sleeper'):
                    bunk(m,c,x,d*665,'cloth' if r=='Sleeper' else 'spruce')
                    if r=='Sleeper':
                        solid(m,c,'redwood',(x-224,d*610,1024),(23,486,461))
                        for dy in (473,759):cyl(m,'gold',x-211,d*dy,790,456,7)
                        m.box('cloth',(x+79,d*819,1149),(254,12,181))
                        lampion(m,x-166,d*772,998)
                    elif r=='Habitat':
                        for k in S:cyl(m,'iron',x+k*149,y,795,401,8)
                        m.box('wood',(x,y,1100),(327,165,17))
                        m.box('cream',(x,y,1120),(310,162,20))
                else:
                    table(m,c,x,y,242,135)
                    for k in S:
                        seat(m,c,x+169*k,y)
                        if r=='Dining':
                            cyl(m,'cream',x+k*66,y,883,5,27)
                            cyl(m,'gold',x+k*73,y+49,882,25,9)
            if r=='Commons':table(m,c,805,d*207,553,111)
            if r=='Tail':table(m,c,1110,d*274,328,155)
        if r=='Sleeper':
            table(m,c,1388,268,262,112)
            seat(m,c,1620,265)
    # A distinct upper gallery, keeping both crossovers and stair heads open.
    for d in S:
        for x in ((-1382,-701,49,798,1416) if d>0 else (-1462,-767,-106)):
            if r in ('Commons','Hall') and d==1 and x>1045:continue
            if r in ('Post','Library','Workshop','Freight'):
                for j in range(4):m.box('wood',(x+j*68-97,d*781,1362),(61,99,124))
            elif r in care+sleep+('Auction','Exchange','Commons'):
                solid(m,c,'wood',(x,d*767,1326),(252,79,52))
                m.box('paint' if r in care else 'cloth',(x,d*767,1358),(244,80,14))
                m.box('wood',(x,d*808,1399),(252,11,96))
            elif r in ('Power','Tender','Forge'):
                m.box('iron',(x,d*766,1354),(287,86,108))
                for j in range(6):cyl(m,'copper',x+42*j-111,d*763,1410,31,15)
    return m,c
