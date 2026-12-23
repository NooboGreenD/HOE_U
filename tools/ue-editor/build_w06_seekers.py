"""Adventurers' hall. South portal, two open galleries, map room and lantern spire."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from build_w06_approach import *
org=[-499977,961104,-3830]
def build():
    m=Mesh(613)
    m.box('Bluestone',(0,0,-323),(4200,3220,605))
    for j in range(40):m.box('SaltOak' if j%5 else 'oak',((j-19.5)*104,0,-13),(103.6,3160,26))
    m.box('Reef',(0,1640,-211),(1120,285,421))
    for j in range(19):
        m.box('rock',(0,1794+34*j,-18*j-46),(888+9*j,36,90))
    for s in (-1,1):
        m.box('Reef',(s*1160,1540,581),(1760,90,1162))
        m.box('Bluestone',(s*1140,1594,119),(1700,48,238))
        m.box('SaltOak',(s*278,1556,274),(68,173,548))
        for j in range(7):
            def arch(t):return (s*273*cos(t*pi/14),1633,422+267*sin(t*pi/14))
            beam(m,'Ochre',arch(j),arch(j+1),103,63)
        for x in (357,738,1106,1487,1890):
            m.box('Pitch',(s*x,1597,589),(47,53,1179))
            if x!=1890:beam(m,'SaltOak',(s*x,1599,675),(s*(x+355),1599,1115),34)
        for x in (548,914,1301):
            m.box('Bluestone',(s*x,1602,452),(204,63,375))
            for d in (-1,1):
                m.box('light',(s*x+d*36,1639,451),(55,12,307))
                for h in (372,488,554):m.box('gold',(s*x+d*36,1649,h),(63,12,9))
        # Two long galleries with stone stair flights rising away from entrance.
        m.box('SaltOak',(s*1492,-548,518),(1035,1813,44))
        for j in range(30):
            m.box('oak',(s*1460,1328-j*32,18*j+9),(405,33,18))
            if j%4==0:m.box('Pitch',(s*1268,1328-j*32,18*j+52),(13,14,109))
        for x in (1268,1650):
            beam(m,'Pitch',(s*x,1360,0),(s*x,389,532),34,39)
            beam(m,'SaltOak',(s*x,1360,99),(s*x,389,638),14,17)
        # Clear the stairwell in the gallery by placing the flight above the inner hall floor.
        for j in range(6):
            y=j*500-1250
            for z in [80,504,629,1067]:m.box('Reef',(s*2015,y,z),(102,501,162))
            for z in [287,848]:
                m.box('Reef',(s*2015,y-162,z),(102,179,423))
                for d in (-1,1):m.box('Pitch',(s*2015,y+86+d*78,z),(127,11,410))
                m.box('Pitch',(s*2015,y+86,z),(123,305,15))
            m.box('Pitch',(s*1000,y,578),(55,63,1156))
            for t in [-1,1]:beam(m,'SaltOak',(s*1000,y,812),(s*1000,y+t*233,1081),34,33)
            art.lantern(m,s*954,y,327)
        for j in range(28):m.box('Pitch',(s*993,-1410+j*65,593),(13,11,103))
        m.box('SaltOak',(s*993,-519,643),(21,1888,17))
        m.box('SaltOak',(s*1000,0,1104),(82,3100,89))
        for y in (-1360,-760,-160,440,1040,1510):
            beam(m,'Pitch',(s*2020,y,1102),(0,y,2112),63,75)
            beam(m,'SaltOak',(s*1000,y,1094),(0,y,1690),42,53)
            m.box('SaltOak',(s*503,y,1103),(1006,51,53))
        for y in (-1500,1530):
            m.face('Reef',[(0,y,2141),(0,y,1130),(s*2070,y,1130)],(0,0,1081))
            m.face('SaltOak',[(s*2070,y,1130),(0,y,1130),(0,y,2141)],(0,2*y,1081))
        beam(m,'Pitch',(0,0,2152),(s*2200,0,1052),3420,54)
        for j in range(22):
            x=s*(j*100+61)
            beam(m,'Oxblood' if j%5==1 else 'Clay',(x-s*57,0,2187-abs(x)*.5+29),(x+s*58,0,2187-abs(x)*.5-26),3430,24)
        for j in range(13):
            y=(j-6)*280
            beam(m,'Verdigris',(0,y,2212),(s*2211,y,1106),28,32)
        m.box('Pitch',(s*1011,1630,1131),(2050,116,85))
        m.box('Wine',(s*783,1691,873),(223,16,513))
        m.box('gold',(s*783,1703,831),(32,13,367))
        ring(m,'gold',(s*783,1714,904),83,10,19,'y')
        for x in [316,520]:art.lantern(m,s*x,1685,218)
        x=s*1725;y=1384;h=1865 if s==1 else 1408
        m.tube('Reef',(x,y,-438),(x,y,h),361,329,12,'Pitch')
        for z in (180,551,1065,h-225):ring(m,'Bluestone',(x,y,z),351,41,12)
        top=Mesh(215);cupola(top,h,321,s==1);merge(m,top,(x,y,0),0)
        for j in range(6):
            t=pi*j/6
            m.box('Pitch',(x+342*cos(t),y+342*sin(t),827),(35,61,267),30*j)
            m.box('light',(x+361*cos(t),y+361*sin(t),827),(11,24,209),30*j)
    m.box('Reef',(0,-1510,580),(4100,90,1160))
    m.box('Reef',(0,1540,821),(570,91,689))
    m.box('Pitch',(0,0,2203),(81,3495,82))
    top=Mesh(114);cupola(top,2263,412,True);merge(m,top,(0,-265,0),0)
    # Compass rose and crossed blades on the great gable.
    for y,z,r in [(1583,1517,294),(1670,864,178)]:
        m.tube('FadedBlue',(0,y-57,z),(0,y,z),r,r,32,'FadedBlue')
        ring(m,'gold',(0,y+11,z),r,17,32,'y')
        for j in range(8):
            t=j*pi/4
            m.face('gold' if j%2==0 else 'Shell',[(65*sin(t),y+20,z-65*cos(t)),(-65*sin(t),y+20,z+65*cos(t)),(r*cos(t),y+24,z+r*sin(t))],(0,y-51,z))
    for s in (-1,1):
        beam(m,'iron',(-s*222,1698,667),(s*216,1698,1069),28,28)
        beam(m,'gold',(-s*211,1711,774),(-s*107,1711,663),25,22)
    save('AdventurersHall',m,org)
    m=Mesh(762)
    for x in (-658,658):
        for y in (-510,103,709):
            m.box('oak',(x,y,89),(241,463,19))
            for d in [-1,1]:
                for t in [-1,1]:
                    m.box('Pitch',(x+94*d,y+190*t,41),(17,19,84))
                    m.box('Pitch',(x+196*d,y+164*t,21),(18,20,42))
                m.box('SaltOak',(x+196*d,y,49),(67,391,14))
            art.lantern(m,x,y-153,101)
            for i in range(6):m.tube('gold',(x+(-1)**i*81,y+92*(i//2)-91,99),(x+(-1)**i*81,y+92*(i//2)-91,116),7,9,10,'Pitch')
    m.tube('Reef',(0,-644,0),(0,-644,89),91,73,16,'Pitch')
    m.tube('SaltOak',(0,-644,81),(0,-644,104),239,239,24,'SaltOak')
    ring(m,'gold',(0,-644,103),234,7,24)
    m.box('Shell',(0,-644,107),(273,187,4),16)
    for j in range(31):
        x=j*7-105;y=-644+39*sin(j*.44)
        m.box('FadedBlue',(x,y,111),(13,23,3))
        if j%5==0:m.tube('Wine',(x,y+21,109),(x,y+21,137),7,4,8,'gold')
    for s in (-1,1):
        for j in range(8):
            x=s*(370+j*145)
            m.box('Pitch',(x,-1330,233),(148,145,466))
            for z in range(0,440,74):
                m.box('SaltOak',(x,-1241,z),(147,57,9))
                for i in range(7):m.box(m.rng.choice(['Wine','SaltOak','FadedBlue','Ochre']),(x+18*i-58,-1249,z+29),(15,59,m.rng.randrange(39,59)))
        for j in range(5):butt(m,s*(1780-j*84),-1108,0)
    for z in (751,788):ring(m,'gold',(0,105,z),315,13,24)
    for j in range(10):
        x,y=315*cos(j*pi/5),105+315*sin(j*pi/5)
        art.lantern(m,x,y,786)
        if j%2==0:beam(m,'iron',(x,y,785),(0,105,1599),7)
    m.box('Pitch',(0,-1221,142),(487,35,284))
    for j in range(14):
        x=(j%7-3)*62
        if abs(x)>70:m.box('Shell',(x,-1198,115+88*(j//7)),(49,4,68),m.rng.uniform(-7,7))
    save('ExplorersLodge',m,org)
    (src/'seekers.json').write_text(json.dumps(records))
    print('VIOLET_LODGE_READY')
if __name__=='__main__':init();build()
