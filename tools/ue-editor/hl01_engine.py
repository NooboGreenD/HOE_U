"""HL-01 pressure vessel, independent pilot house, engine walk and wheelhouse."""
from build_et20 import Mesh,kit,merge,cyl,pipe,lamp,boiler,ring,turret,rail,solid,slab,stair,seat,table,stroke,lampion,pi,sin,cos,S
def body_nose(m):
    # Firebox and banded pressure vessel with a recessed, armoured headlamp.
    for a,b,r,rr,k in [(430,655,496,433,'iron'),(650,2030,432,432,'iron'),(2026,2180,436,405,'copper'),(2178,2325,405,397,'coal'),(2320,2370,396,350,'iron')]:
        m.tube(k,(a,0,1054),(b,0,1054),r,rr,40)
    for x,r in [(632,445),(854,438),(1310,438),(1775,438),(2012,445),(2177,417),(2324,409)]:
        m.tube('coal',(x-28,0,1054),(x+28,0,1054),r+7,r+7,40)
        m.tube('copper',(x-12,0,1054),(x+12,0,1054),r+12,r+12,40)
        ring(m,'gold',(x+13,0,1054),r+13,5,40,'x')
    for j in range(32):
        a=j*pi/16
        y,z=382*cos(a),1054+382*sin(a)
        m.tube('gold',(2348,y,z),(2374,y,z),11,11,6)
        if j%4==0:
            stroke(m,'copper',(2371,.78*y,1054+.78*(z-1054)),(2371,y,z),21)
    lamp(m,2370,0,1054,238)
    for d in S:
        # Parallel pressure mains and inspection balconies leave the forward view clear.
        for z,y,r,k in [(998,461,33,'iron'),(1130,451,16,'copper'),(1243,414,16,'gold'),(834,445,38,'copper')]:
            pipe(m,k,[(486,y*d,z),(1801,y*d,z),(1971,d*(y+51),z-87),(2037,d*(y+144),z-292)],r)
            for x in (707,1287,1667):m.tube('gold',(x,y*d,z),(x+18,y*d,z),r+8,r+8,12)
        boiler(m,648,1910,d*631,870,92,'copper')
        m.box('iron',(1385,d*692,765),(1780,415,36))
        rail(m,542,2155,d*876,784)
        for x in (649,1262,1835):
            stroke(m,'iron',(x,d*834,737),(x+185,d*735,522),28)
        # Sloped armour and corner lamps.
        pipe(m,'iron',[(2341,d*730,286),(2339,d*694,681),(2093,d*388,1167)],93)
        pipe(m,'rust',[(2358,d*738,268),(2353,d*710,663),(2114,d*407,1155)],67)
        for z in (370,598):lamp(m,2417,d*702,z,73 if z>450 else 44)
        for y in (392,512,619):
            stroke(m,'copper',(2271,y*d,781),(2500,y*d,167),32)
            stroke(m,'gold',(2292,y*d,769),(2521,y*d,166),6)
        for h in (844,881):stroke(m,'gold',(2256,d*320,h),(2256,d*575,h),6)
    m.box('iron',(2380,0,531),(156,834,220))
    m.box('copper',(2464,0,532),(20,818,198))
    m.box('coal',(2481,0,531),(26,774,160))
    pl=Mesh()
    kit.sign(pl,'ВЕЧНЫЙ СОСТАВ',(0,0,0),58,1,'gold')
    merge(m,pl,(2501,0,532),-90)
    # Reinforced V-plough, angled cutting edge and central spine.
    for d in S:
        for i in range(9):
            ya,yb=93*i*d,93*(i+1)*d
            a,b=2586-28*i,2558-28*i
            for z,k,up in [(49,'coal',150),(150,'rust',290),(290,'iron',347)]:
                q=[(a-.67*z,ya,z),(b-.67*z,yb,z),(b-.67*up,yb,up),(a-.67*up,ya,up)]
                m.face(k,q,(2040,0,85))
            stroke(m,'iron',(a-37,ya,43),(a-225,ya,341),19)
            stroke(m,'gold',(a-25,ya,47),(a-208,ya,334),7)
            stroke(m,'Steel',(a-33,ya,45),(b-32,yb,45),26)
            stroke(m,'copper',(a-129,ya,166),(b-128,yb,166),14)
    stroke(m,'copper',(2584,0,45),(2380,0,353),41)
    m.box('iron',(2334,0,327),(175,1753,63))
    for y in range(-795,800,87):
        m.tube('gold',(2416,y,327),(2436,y,327),11,11,8)
    for d in S:
        boiler(m,-654,654,d*856,284,103,'copper')
        for x in (-720,720):
            m.box('iron',(x,d*834,278),(170,145,339))
            for z in (144,369):
                m.box('copper',(x,d*909,z),(139,28,40))
            m.tube('gold',(x,d*877,284),(x,d*944,284),59,41,20)
        for x in (-1510,1470):
            boiler(m,x-631,x+621,d*843,688,75,'copper')
            for j in range(10):
                m.tube('gold',(x-516+j*109,d*898,592),(x-516+j*109,d*922,592),9,9,6)
        for z,k in [(612,'iron'),(717,'gold')]:
            pipe(m,k,[(-2161,d*898,z+45),(-1990,d*909,z),(1843,d*909,z),(2116,d*898,z+55)],12)
        for x in (-2050,-1403,98,751,1960):lampion(m,x,d*916,722)
def aft(m,c):
    # Insulated rear bulkhead and captain's room at the first stair landing.
    for x in (-2248,471):solid(m,c,'iron',(x,0,1115),(35,1748,660))
    for d in S:
        solid(m,c,'wood',(-1616,d*535,1057),(28,658,531))
        solid(m,c,'iron',(-887,852*d,1135),(2750,52,686))
        m.box('rust',(-862,881*d,1102),(2666,13,582))
        for x in (-2154,-1644,-1134,-624,-114,396):
            m.box('iron',(x,d*891,1131),(42,28,639))
            for z in range(883,1430,89):
                m.tube('gold',(x,d*898,z),(x,d*913,z),8,8,7)
        for x in (-1890,-1380,-870,-360,150):
            for k,dy,r in [('iron',886,127),('copper',902,111),('coal',917,98),('light',923,81)]:
                m.tube(k,(x,d*dy,1150),(x,d*(dy+12),1150),r,r,18)
            for i in (-1,0,1):m.box('iron',(x+44*i,d*936,1150),(9,9,175))
            m.box('copper',(x,d*937,1150),(165,11,9))
        pipe(m,'gold',[(-2157,d*914,805),(-1343,d*914,805),(-1150,d*914,930),(395,d*914,930)],19)
        for x in (-1998,-822,177):lampion(m,x,d*775,1210)
        m.box('gold',(-845,806*d,897),(2749,9,11))
    solid(m,c,'dark',(-1920,-606,824),(414,245,68))
    m.box('cream',(-1920,-605,866),(400,221,22))
    m.box('cloth',(-1840,-608,883),(250,225,17))
    table(m,c,-1990,554,264,151)
    seat(m,c,-1830,372)
    for i in range(3):m.box('cream',(-1940+i*43,585,888),(35,52,16),i*9)
    for z in (985,1135):
        m.box('wood',(-2198,433,z),(49,563,12))
        for j in range(16):
            m.box(('teal','rust','cloth','wood')[j%4],(-2185,219+j*29,z+39),(45,24,65+j%4*5))
    for x in (-1820,-716,160):
        lampion(m,x,0,1331)
        cyl(m,'gold',x,0,1374,76,6)
    # Cabin door reveal and the captain's chart, framed prints and instruments.
    for d in S:
        solid(m,c,'wood',(-1616,d*147,1007),(34,117,432))
        cyl(m,'gold',-1590,d*95,790,411,8)
        m.box('gold',(-2216,d*325,1180),(23,338,217))
        m.box('cream',(-2198,d*325,1180),(18,315,200))
        for j in range(6):
            stroke(m,'paint',(-2184,d*(189+43*j),1176+46*sin(j)),(-2184,d*(232+43*j),1176+46*sin(j+1)),5)
    solid(m,c,'wood',(-1616,0,1316),(31,405,232))
    for j in range(4):lamp(m,-2216,-135+90*j,1168,28)
    # Continuous port staircase to the elevated pilot house.
    for a,b,y,v in [(-2280,-1302,-886,886),(-1302,-26,-886,-694),(-1302,-26,-392,886),(-26,504,-886,886)]:
        slab(m,'dark',a,b,y,v,1450,29)
        slab(c,'iron',a,b,y,v,1450,29)
    stair(m,c,-1302,-26,-543,302,790,1450,34)
def pilot(m,c):
    # Tall compact wheelhouse and glazed lookouts. Aft deck carries the auxiliaries.
    for x in (-1536,479):
        solid(m,c,'iron',(x,0,1495),(31,1651,90))
        m.box('glass',(x,0,1647),(5,1557,173))
        m.box('iron',(x,0,1794),(40,1656,115))
        m.box('rust',(x,0,1540),(44,1656,40))
        for d in S:
            m.box('iron',(x,d*526,1647),(39,496,183))
            m.box('gold',(x,d*281,1647),(49,24,183))
        m.box('copper',(x+(52 if x>0 else -52),0,1742),(175,738,25),0,6)
        c.box('iron',(x,0,1696),(22,1656,353))
        for y in (-790,-546,-278,-104,211,445,695,790):
            m.box('copper',(x,y,1699),(32,16,346))
        for z in (1541,1809,1846):m.box('gold',(x,0,z),(31,1672,13))
    for d in S:
        y=811*d
        solid(m,c,'iron',(-530,y,1502),(2045,34,104))
        m.box('glass',(-524,y,1645),(2012,6,151))
        for z,h in [(1558,42),(1788,141)]:m.box('iron',(-524,y,z),(2034,36,h))
        for x in (-1360,-798,-242,313):m.box('rust',(x,y,1646),(290,32,153))
        for x in (-1083,-522,36):m.box('gold',(x,y,1721),(281,47,10))
        c.box('iron',(-530,y,1706),(2045,21,385))
        for i in range(8):
            x=-1496+i*278
            m.box('copper',(x,y,1700),(25,32,325))
            if i<7:
                for k in S:m.box('gold',(x+139+k*88,y,1807),(123,24,14),0,k*36)
        for z in (1452,1549,1812,1858):m.box('gold',(-536,y,z),(2054,59,15))
        rail(m,-2240,-1600,828*d,1450)
        turret(m,-1920,447*d,1450,226,568,False)
        turret(m,-1355,678*d,1858,138,494)
        turret(m,322,673*d,1846,122,406)
        for x in (-1386,-882,-363,251):
            m.box('iron',(x,811*d,1886),(85,126,133))
        # Two flared iron stacks over the flanks, never through the centre sight line.
        x=1018
        y=528*d
        for z,h,r,r1,k in [(918,214,124,145,'coal'),(1132,239,149,108,'copper'),(1371,110,110,91,'iron'),(1481,639,91,110,'iron'),(2120,158,109,153,'copper'),(2278,103,145,127,'iron')]:
            cyl(m,k,x,y,z,h,r,r1,24)
        for z,r in [(1161,152),(1372,119),(1493,106),(1884,111),(2073,121),(2252,153),(2377,135)]:
            cyl(m,'gold',x,y,z,17,r,n=24)
        cyl(m,'coal',x,y,2394,3,118,n=24)
        turret(m,1710,534*d,958,104,550,False)
        for z in (1271,1304):stroke(m,'gold',(638,y,z),(1790,y,z),12)
        for xx in (-959,-690,-421):
            cyl(m,'copper',xx,d*551,1932,198,43)
            cyl(m,'gold',xx,d*551,2090,64,43,70)
    for z,sz,r,k in [(1870,38,1724,'iron'),(1912,54,1643,'copper'),(1953,35,1478,'coal'),(1980,21,1172,'iron')]:
        m.box(k,(-527,0,z),(2150,r,sz))
    for x in (-1321,-992,-628,-251,195):
        m.box('copper',(x,0,1990),(29,1189,25))
    turret(m,-560,0,1994,203,385)
    for d in S:rail(m,-1268,213,d*424,2006)
    # Guarded steam pipes, isolation switches and a brass signal bell.
    for d in S:
        for j in range(4):
            y=(315+j*41)*d
            pipe(m,'copper',[(391,y,1534),(446,y,1670+j*14),(446,d*622,1670+j*14),(451,d*622,1465)],6)
            m.box('iron',(374,y,1610),(28,32,94))
            stroke(m,'gold',(361,y,1592),(326,y,1624),4)
            cyl(m,'rust',327,y,1617,13,7)
    stroke(m,'iron',(258,-202,1855),(258,-202,1740),6)
    cyl(m,'gold',258,-202,1697,46,22,12,24)
    cyl(m,'gold',258,-202,1680,18,35,22,24)
    cyl(m,'copper',258,-202,1667,14,9)
    stroke(m,'cloth',(258,-202,1668),(235,-195,1550),2)
    # Curved instruments, pressure indicators, reversing lever and brass hand wheel.
    solid(m,c,'dark',(214,27,1479),(99,89,58))
    m.box('cloth',(214,27,1517),(105,94,18))
    solid(m,c,'wood',(163,27,1555),(13,101,135))
    for d in S:
        m.box('cloth',(170,27+d*38,1561),(11,12,104))
        m.box('wood',(217,27+d*52,1537),(108,11,11))
    for x,y,n in [(395,24,3),(379,-177,3),(379,225,3),(316,-364,2),(316,416,2)]:
        solid(m,c,'wood',(x,y,1494),(95,181,87))
        m.box('copper',(x,y,1538),(116,184,11),0,12)
        m.box('iron',(x-15,y,1546),(86,179,8),0,12)
        for i in range(n):
            yy=y+55*(i-(n-1)*.5)
            r=23 if n==2 else (19 if i==1 else 14)
            z=1552+r
            for k,a,b,rr in [('gold',18,-8,r+3),('iron',-8,-10,r),('cream',-10,-12,r-2)]:
                m.tube(k,(x+a,yy,z),(x+b,yy,z),rr,rr,22)
            for j in range(9):
                a=j*pi/6-.52
                stroke(m,'iron',(x-13,yy+.65*r*cos(a),z+.65*r*sin(a)),(x-13,yy+.8*r*cos(a),z+.8*r*sin(a)),.8)
            stroke(m,'rust',(x-14,yy,z),(x-14,yy+(i-1)*8,z+.53*r),1.2)
            cyl(m,'gold',x-39,yy,1539,9,5,n=8)
            cyl(m,'teal' if i%2 else 'rust',x-39,yy,1548,4,6,n=8)
    ring(m,'gold',(300,27,1559),34,4,24,'x')
    for j in range(6):
        a=j*pi/3
        stroke(m,'iron',(301,27,1559),(301,27+34*cos(a),1559+34*sin(a)),2)
    stroke(m,'copper',(298,27,1559),(393,27,1523),8)
    for d in S:
        stroke(m,'iron',(357,27+d*88,1516),(289,27+d*88,1574),4)
        stroke(m,'wood',(289,27+d*88,1574),(289,27+d*119,1574),8)
        lampion(m,365,605*d,1555)
        for x in (-1288,-925,-561):
            m.box('dark',(x,628,1508),(329,244,116))
            m.box('teal',(x,628,1568),(312,221,6))
    for x in (-1039,-267):
        cyl(m,'gold',x,0,1803,60,8)
        lampion(m,x,0,1750)
def traction(m,c):
    body_nose(m)
    aft(m,c)
    pilot(m,c)
